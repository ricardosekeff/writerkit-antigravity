"""Real Antigravity SDK orchestrator adhering to the full WriterKit protocol."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import inspect
import json
import logging
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple
import urllib.error
import urllib.request

try:
    import google.antigravity as antigravity  # type: ignore[import-not-found]

    Agent = getattr(antigravity, "Agent", None)
    LocalAgentConfig = getattr(antigravity, "LocalAgentConfig", None)
    CapabilitiesConfig = getattr(antigravity, "CapabilitiesConfig", None)
    SDK_AVAILABLE = Agent is not None
except ImportError:
    antigravity = None
    Agent = None
    LocalAgentConfig = None
    CapabilitiesConfig = None
    SDK_AVAILABLE = False

from book_store import ArchivedBookReadOnlyError, BookNotFoundError, BookStore
from events import EventBus


SKILL_DIR_MAP: Dict[str, str] = {
    "init": "writerkit-init",
    "chapter": "writerkit-chapter",
    "setup": "writerkit-setup",
    "planning": "writerkit-planning",
    "drafting": "writerkit-drafting",
    "code": "writerkit-code",
    "integration": "writerkit-integration",
    "review": "writerkit-review",
    "validation": "writerkit-validation",
    "revision": "writerkit-revision",
    "publication": "writerkit-publication",
}

DEFAULT_LISTINGS_LITERATE = (
    "{á}{{\\'a}}1 {é}{{\\'e}}1 {í}{{\\'i}}1 {ó}{{\\'o}}1 {ú}{{\\'u}}1 "
    "{Á}{{\\'A}}1 {É}{{\\'E}}1 {Í}{{\\'I}}1 {Ó}{{\\'O}}1 {Ú}{{\\'U}}1 "
    "{à}{{\\`a}}1 {â}{{\\^a}}1 {ê}{{\\^e}}1 {ô}{{\\^o}}1 "
    "{ã}{{\\~a}}1 {õ}{{\\~o}}1 {ç}{{\\c{c}}}1 {Ç}{{\\c{C}}}1"
)

MAX_AUTO_CORRECTIONS = 3


def _is_archived_template_subpath(rel_path: str) -> bool:
    parts_lower = [p.lower() for p in Path(rel_path).parts]
    return any(p in {"old", "backup", "bak", "tmp", "deprecated"} for p in parts_lower)


def find_template_sample_chapter(files_dict: Dict[str, str]) -> Tuple[Optional[str], Optional[str]]:
    """Locate a representative sample chapter .tex file inside the user's template (skipping Old/)."""
    candidates: List[Tuple[int, str, str]] = []
    for rel_path, content in sorted(files_dict.items()):
        if not rel_path.lower().endswith(".tex"):
            continue
        if _is_archived_template_subpath(rel_path):
            continue
        if r"\documentclass" in content:
            continue
        if r"\chapter" not in content:
            continue
        candidates.append((len(Path(rel_path).parts), rel_path, content))
    if not candidates:
        return None, None
    candidates.sort(key=lambda item: (item[0], item[1]))
    _, best_path, best_content = candidates[0]
    return best_path, best_content


def sanitize_chapter_latex(content: str) -> str:
    """Remove illegal document-level wrappers (\\documentclass, \\begin/\\end{document}) from a chapter .tex file."""
    if not content:
        return ""
    lines: List[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if re.match(r"^\\(?:documentclass\b|begin\{document\}|end\{document\}|maketitle\b|tableofcontents\b)", stripped):
            continue
        lines.append(line)
    cleaned = "\n".join(lines).strip()
    return (cleaned + "\n") if cleaned else ""


def extract_balanced_blocks(content: str, macro_name: str) -> List[str]:
    """Extract balanced-brace blocks for a LaTeX macro (e.g. \\lstset{...}), mirroring src/templateProcessor.js."""
    normalized = macro_name if macro_name.startswith("\\") else f"\\{macro_name}"
    blocks: List[str] = []
    i = 0
    n = len(content)

    while i < n:
        ch = content[i]
        if ch == "%":
            while i < n and content[i] != "\n":
                i += 1
            continue
        if ch == "\\":
            if content.startswith(normalized, i):
                j = i + len(normalized)
                if j < n and not content[j].isalpha():
                    while j < n and content[j].isspace():
                        j += 1
                    if j < n and content[j] == "{":
                        block_start = j + 1
                        depth = 1
                        j += 1
                        while j < n and depth > 0:
                            inner = content[j]
                            if inner == "\\":
                                j += 2
                                continue
                            if inner == "%":
                                while j < n and content[j] != "\n":
                                    j += 1
                                continue
                            if inner == "{":
                                depth += 1
                            elif inner == "}":
                                depth -= 1
                                if depth == 0:
                                    blocks.append(content[block_start:j])
                                    break
                            j += 1
                        i = j + 1
                        continue
            if i + 1 < n and not content[i + 1].isalpha():
                i += 2
                continue
        i += 1

    return blocks


def extract_latex_dna_from_files(files_dict: Dict[str, str]) -> Dict[str, Any]:
    """Extract LaTeX commands, environments, colors, doc-comments, \\lstset, and % REGRA guidelines (100% parity with src/templateProcessor.js)."""
    commands: set[str] = set()
    environments: set[str] = set()
    colors: set[str] = set()
    guidelines: set[str] = set()
    doc_classes: List[str] = []
    lstset_parts: List[str] = []

    active_files = {
        k: v for k, v in files_dict.items() if not _is_archived_template_subpath(k)
    } or files_dict

    for rel_path, content in active_files.items():
        if not rel_path.lower().endswith((".tex", ".cls", ".sty")):
            continue
        for m in re.finditer(r"\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}", content):
            cls_name = m.group(1).strip()
            if cls_name and cls_name not in doc_classes:
                doc_classes.append(cls_name)
        for m in re.finditer(r"^[ \t]*%[ \t]*(REGRA|USO|ATEN[ÇC][ÃA]O|NOTA|IMPORTANTE):\s*(.*)$", content, re.MULTILINE | re.IGNORECASE):
            guidelines.add(f"{m.group(1).upper()}: {m.group(2).strip()}")
        # Doc-comments directly above definitions (matching src/templateProcessor.js)
        for m in re.finditer(
            r"((?:^[ \t]*%.*\r?\n)+)[ \t]*\\(?:newcommand|renewcommand|def|newenvironment|definecolor)\[?\{?\\?([a-zA-Z0-9_]+)",
            content,
            re.MULTILINE,
        ):
            clean_doc = re.sub(r"^[ \t]*%", "", m.group(1), flags=re.MULTILINE)
            clean_doc = re.sub(r"\s+", " ", clean_doc).strip()
            if len(clean_doc) > 5:
                guidelines.add(f"Referente a \\{m.group(2)}: {clean_doc}")
        for m in re.finditer(r"\\(?:re)?newcommand(?:\[\d+\])?(?:\[.*?\])?\{\\([a-zA-Z0-9_]+)\}", content):
            commands.add(f"\\{m.group(1)}")
        for m in re.finditer(r"\\def\\([a-zA-Z0-9_]+)", content):
            commands.add(f"\\{m.group(1)}")
        for m in re.finditer(r"\\newenvironment\{([a-zA-Z0-9_]+)\}", content):
            environments.add(m.group(1))
        for m in re.finditer(r"\\definecolor\{([a-zA-Z0-9_]+)\}", content):
            colors.add(m.group(1))
        for block in extract_balanced_blocks(content, "lstset"):
            trimmed = block.strip()
            if trimmed:
                lstset_parts.append(trimmed)

    return {
        "document_class": doc_classes[0] if doc_classes else "",
        "allowed_commands": sorted(commands) or ["\\chapter", "\\section", "\\subsection", "\\cite", "\\ref", "\\label"],
        "allowed_environments": sorted(environments) or ["lstlisting", "tikzpicture", "figure", "table", "itemize"],
        "official_colors": sorted(colors) or ["navy", "gold", "slate"],
        "guidelines": sorted(guidelines),
        "listings_config": "\n".join(lstset_parts).strip(),
    }


def validate_memory_schema(memory: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate memory.json strictly against memory/memory.schema.json (required fields & additionalProperties: false)."""
    issues: List[str] = []
    if not isinstance(memory, dict):
        return False, ["memory.json deve ser um objeto JSON."]

    root_keys = {"project", "template_dna", "latex_config", "chapters", "decision_log"}
    missing_root = root_keys - set(memory.keys())
    extra_root = set(memory.keys()) - root_keys
    if missing_root:
        issues.append(f"memory.json: campos obrigatórios ausentes na raiz ({', '.join(sorted(missing_root))}).")
    if extra_root:
        issues.append(f"memory.json: campos não permitidos na raiz ({', '.join(sorted(extra_root))}).")

    project_keys = {
        "title", "type", "tone", "language", "code_language",
        "bibliography_types", "bibliography_standard", "writing_density",
        "visual_style", "status", "latex_template",
    }
    proj = memory.get("project")
    if isinstance(proj, dict):
        miss = project_keys - set(proj.keys())
        extra = set(proj.keys()) - project_keys
        if miss:
            issues.append(f"memory.json[project]: campos ausentes ({', '.join(sorted(miss))}).")
        if extra:
            issues.append(f"memory.json[project]: campos extras proibidos ({', '.join(sorted(extra))}).")
        if not isinstance(proj.get("bibliography_types"), list):
            issues.append("memory.json[project.bibliography_types] deve ser uma lista.")
    else:
        issues.append("memory.json[project] deve ser um objeto.")

    dna_keys = {"allowed_commands", "allowed_environments", "official_colors"}
    dna = memory.get("template_dna")
    if isinstance(dna, dict):
        miss = dna_keys - set(dna.keys())
        extra = set(dna.keys()) - dna_keys
        if miss:
            issues.append(f"memory.json[template_dna]: campos ausentes ({', '.join(sorted(miss))}).")
        if extra:
            issues.append(f"memory.json[template_dna]: campos extras proibidos ({', '.join(sorted(extra))}).")
    else:
        issues.append("memory.json[template_dna] deve ser um objeto.")

    lc_keys = {"listings_literate", "listings_setup"}
    lc = memory.get("latex_config")
    if isinstance(lc, dict):
        miss = lc_keys - set(lc.keys())
        extra = set(lc.keys()) - lc_keys
        if miss:
            issues.append(f"memory.json[latex_config]: campos ausentes ({', '.join(sorted(miss))}).")
        if extra:
            issues.append(f"memory.json[latex_config]: campos extras proibidos ({', '.join(sorted(extra))}).")
    else:
        issues.append("memory.json[latex_config] deve ser um objeto.")

    chap_allowed = {"number", "title", "status", "validation", "outline"}
    chaps = memory.get("chapters")
    if isinstance(chaps, list):
        for idx, ch in enumerate(chaps):
            if not isinstance(ch, dict):
                issues.append(f"memory.json[chapters[{idx}]] deve ser um objeto.")
                continue
            if "title" not in ch or "status" not in ch:
                issues.append(f"memory.json[chapters[{idx}]]: 'title' e 'status' são obrigatórios.")
            extra = set(ch.keys()) - chap_allowed
            if extra:
                issues.append(f"memory.json[chapters[{idx}]]: campos extras proibidos ({', '.join(sorted(extra))}).")
    else:
        issues.append("memory.json[chapters] deve ser uma lista.")

    log_allowed = {"timestamp", "phase", "status", "notes", "topic", "error_log"}
    dlog = memory.get("decision_log")
    if isinstance(dlog, list):
        for idx, entry in enumerate(dlog):
            if not isinstance(entry, dict):
                issues.append(f"memory.json[decision_log[{idx}]] deve ser um objeto.")
                continue
            if "timestamp" not in entry or "phase" not in entry:
                issues.append(f"memory.json[decision_log[{idx}]]: 'timestamp' e 'phase' são obrigatórios.")
            extra = set(entry.keys()) - log_allowed
            if extra:
                issues.append(f"memory.json[decision_log[{idx}]]: campos extras proibidos ({', '.join(sorted(extra))}).")
    else:
        issues.append("memory.json[decision_log] deve ser uma lista.")

    return len(issues) == 0, issues


def find_template_main_tex(files_dict: Dict[str, str]) -> Tuple[Optional[str], Optional[str]]:
    """Locate the main root .tex file inside a user template (containing \\documentclass and \\begin{document})."""
    candidates: List[Tuple[int, int, str, str]] = []
    for rel_path, content in sorted(files_dict.items()):
        if not rel_path.lower().endswith(".tex"):
            continue
        if r"\documentclass" not in content or r"\begin{document}" not in content:
            continue
        parts_lower = [p.lower() for p in Path(rel_path).parts]
        in_old = any(p in {"old", "backup", "bak", "tmp"} for p in parts_lower)
        is_main = Path(rel_path).name.lower() == "main.tex"
        priority = (1 if in_old else 0, 0 if is_main else 1, len(parts_lower))
        candidates.append((priority[0] * 100 + priority[1] * 10 + priority[2], len(rel_path), rel_path, content))

    if not candidates:
        return None, None
    candidates.sort(key=lambda item: (item[0], item[1]))
    _, _, best_path, best_content = candidates[0]
    return best_path, best_content


def stage_template_in_project(
    project_dir: Path,
    template_files: Dict[str, str],
    template_local_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Copy user template strictly into project_dir/templates/ and ONLY .cls/.sty/style helpers into configs/.

    Never mixes template sample chapters into project_dir/chapters/ or project_dir root,
    and never modifies the user's original template directory.
    """
    templates_dir = project_dir / "templates"
    configs_dir = project_dir / "configs"
    fonts_dir = project_dir / "fonts"
    templates_dir.mkdir(parents=True, exist_ok=True)
    configs_dir.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)

    # 1. Save text template files strictly inside templates/
    for rel_path, content in template_files.items():
        clean_rel = rel_path.lstrip("./")
        if not clean_rel or ".." in Path(clean_rel).parts:
            continue
        dest = templates_dir / clean_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")

    # 2. If a local template directory was provided, also copy binary assets (fonts, template logos) into templates/
    #    and template fonts into project_dir/fonts/ without touching the source directory.
    if template_local_path:
        src_root = Path(template_local_path).expanduser().resolve()
        if src_root.exists() and src_root.is_dir():
            asset_exts = {".ttf", ".otf", ".woff", ".woff2", ".png", ".jpg", ".jpeg", ".svg", ".eps", ".cls", ".sty"}
            for p in sorted(src_root.rglob("*")):
                if not p.is_file():
                    continue
                if p.suffix.lower() not in asset_exts and p.name.lower() != "makefile":
                    continue
                rel = p.relative_to(src_root)
                dest_tpl = templates_dir / src_root.name / rel
                if not dest_tpl.exists():
                    dest_tpl.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dest_tpl)
                if p.suffix.lower() in {".ttf", ".otf", ".woff", ".woff2"}:
                    dest_font = fonts_dir / p.name
                    if not dest_font.exists():
                        shutil.copy2(p, dest_font)

    # 3. Copy ONLY active class/style files (.cls, .sty) — skipping Old/backup — and helper .tex referenced by them into configs/
    class_files: List[str] = []
    style_files: List[str] = []
    helper_tex_refs: set[str] = set()

    active_tpl_files = {
        k: v for k, v in template_files.items() if not _is_archived_template_subpath(k)
    } or template_files

    for rel_path, content in sorted(active_tpl_files.items()):
        lower = rel_path.lower()
        name = Path(rel_path).name
        if lower.endswith(".cls"):
            (configs_dir / name).write_text(content, encoding="utf-8")
            class_files.append(f"configs/{name}")
            for m in re.finditer(r"\\(?:input|include)\{([^}]+)\}", content):
                ref = m.group(1).strip()
                helper_tex_refs.add(Path(ref).name)
                if not ref.endswith(".tex"):
                    helper_tex_refs.add(Path(ref).name + ".tex")
        elif lower.endswith(".sty"):
            (configs_dir / name).write_text(content, encoding="utf-8")
            style_files.append(f"configs/{name}")
            for m in re.finditer(r"\\(?:input|include)\{([^}]+)\}", content):
                ref = m.group(1).strip()
                helper_tex_refs.add(Path(ref).name)
                if not ref.endswith(".tex"):
                    helper_tex_refs.add(Path(ref).name + ".tex")

    for rel_path, content in sorted(active_tpl_files.items()):
        name = Path(rel_path).name
        if name in helper_tex_refs and not (configs_dir / name).exists():
            (configs_dir / name).write_text(content, encoding="utf-8")
            style_files.append(f"configs/{name}")

    main_path, main_content = find_template_main_tex(template_files)
    sample_chap_path, sample_chap_content = find_template_sample_chapter(template_files)
    dna = extract_latex_dna_from_files(template_files)

    return {
        "main_tex_path": main_path,
        "main_tex_content": main_content,
        "sample_chapter_path": sample_chap_path,
        "sample_chapter_excerpt": (sample_chap_content[:1800] if sample_chap_content else ""),
        "document_class": dna.get("document_class", ""),
        "class_files": sorted(set(class_files)),
        "style_files": sorted(set(style_files)),
        "dna": dna,
    }


def _looks_like_agent_log(text: str) -> bool:
    """Detect Markdown audit logs, status summaries, or chat prose that must NEVER enter .tex files."""
    if not text or not text.strip():
        return True
    sample = text.strip()
    # Strong Markdown / agent report indicators
    log_markers = (
        r"^#{1,4}\s+(?:Correções|Auditoria|Resumo|Relatório|Status|Revisão|Validação)",
        r"file:///",
        r"UPDATE_CHAPTER_STATE",
        r"VERIFICADA_E_VALIDA",
        r"A auto-corre[çc][ãa]o do\s+\*\*Ciclo",
        r"^STATUS:\s*(?:PASSED|FAILED)",
        r"===\s*FILE:",
        r"Reference Checker\s*\(`?scripts/reference_checker\.py`?\)",
    )
    hits = sum(1 for pat in log_markers if re.search(pat, sample, re.MULTILINE | re.IGNORECASE))
    if hits >= 1:
        return True
    # Markdown headings / bullet lists with bold syntax and no real LaTeX sectioning
    has_md_headings = bool(re.search(r"^#{1,3}\s+\S+", sample, re.MULTILINE))
    has_latex_struct = bool(re.search(r"\\(?:documentclass|chapter|section|begin\{document\})", sample))
    if has_md_headings and not has_latex_struct:
        return True
    return False


def extract_clean_main_tex(raw_text: str) -> Optional[str]:
    """Extract ONLY the pure LaTeX document from \\documentclass to \\end{document}, stripping any logs."""
    if not raw_text:
        return None
    cleaned = _strip_code_fences(raw_text)
    start_m = re.search(r"\\documentclass(?:\[[^\]]*\])?\{[^}]+\}", cleaned)
    end_m = re.search(r"\\end\{document\}", cleaned)
    if not start_m or not end_m or end_m.start() <= start_m.start():
        return None
    doc = cleaned[start_m.start():end_m.end()].strip() + "\n"
    if _looks_like_agent_log(doc):
        return None
    return doc


def build_main_tex_from_template(
    template_main_tex: str,
    title: str,
    chapter_files: List[str],
    bib_file: str = "references.bib",
) -> str:
    """Build main.tex faithfully from the user's template main .tex, preserving class, preamble, and macros."""
    base = extract_clean_main_tex(template_main_tex) or template_main_tex.strip()
    safe_title = _escape_latex_title(title)

    # 1. Update book title in \title{...} or first argument of \tsbook{...}
    if re.search(r"\\title\{", base):
        base = re.sub(r"\\title\{[^{}]*\}", lambda _: f"\\title{{{safe_title}}}", base, count=1)
    elif re.search(r"\\tsbook\{", base):
        base = re.sub(r"\\tsbook\{[^{}]*\}", lambda _: f"\\tsbook{{{safe_title}}}", base, count=1)

    # 2. Prepare sorted chapter \input / \include lines
    sorted_chaps = sorted(chapter_files)
    # Detect whether template prefers \include or \input for chapters
    doc_start = base.find(r"\begin{document}")
    body = base[doc_start:] if doc_start != -1 else base
    preamble = base[:doc_start] if doc_start != -1 else ""

    # Identify sample chapter input/include lines in body (ignore style/config/preface helpers)
    non_chapter_names = {"colors", "preamble", "config", "configs", "style", "macros", "preface", "dedication", "abstract"}
    chap_line_pattern = re.compile(r"^[ \t]*\\(input|include)\{([^}]+)\}[ \t]*(?:%.*)?$", re.MULTILINE)
    matched_lines: List[re.Match[str]] = []
    for m in chap_line_pattern.finditer(body):
        target = m.group(2).strip()
        stem = Path(target).stem.lower()
        if stem in non_chapter_names:
            continue
        matched_lines.append(m)

    use_cmd = matched_lines[0].group(1) if matched_lines else "input"
    chapter_block = "\n".join(
        f"\\{use_cmd}{{{c[:-4] if c.endswith('.tex') else c}}}" for c in sorted_chaps
    )

    if matched_lines:
        first_m = matched_lines[0]
        last_m = matched_lines[-1]
        # Replace the span from first sample chapter line to last sample chapter line
        body = body[:first_m.start()] + chapter_block + body[last_m.end():]
    else:
        # Insert chapters before bibliography/index/\end{document}
        insert_anchor = re.search(
            r"\\(?:backmatter|printbibliography|bibliography|bibliographystyle|printindex|end\{document\})",
            body,
        )
        if insert_anchor:
            body = (
                body[:insert_anchor.start()]
                + chapter_block
                + "\n\n"
                + body[insert_anchor.start():]
            )
        else:
            body = body + "\n" + chapter_block + "\n"

    # 3. Point bibliography resource to references.bib if template used a sample bib file
    bib_stem = Path(bib_file).stem
    preamble = re.sub(
        r"\\addbibresource\{[^}]+\}",
        f"\\addbibresource{{{bib_file}}}",
        preamble,
    )
    body = re.sub(
        r"\\bibliography\{[^}]+\}",
        f"\\bibliography{{{bib_stem}}}",
        body,
    )

    result = (preamble + body).strip() + "\n"
    return result


def load_template_from_local_path(path_str: str) -> Dict[str, str]:
    """Read .tex/.cls/.sty/.bib and Makefile files from a local file or directory path."""
    target = Path(path_str).expanduser().resolve()
    if not target.exists():
        return {}
    allowed_exts = {".tex", ".cls", ".sty", ".bib"}
    allowed_names = {"makefile"}
    loaded: Dict[str, str] = {}
    if target.is_file():
        if target.suffix.lower() in allowed_exts or target.name.lower() in allowed_names:
            loaded[target.name] = target.read_text(encoding="utf-8", errors="replace")
        return loaded

    for p in sorted(target.rglob("*")):
        if p.is_file() and (p.suffix.lower() in allowed_exts or p.name.lower() in allowed_names):
            rel = p.relative_to(target).as_posix()
            try:
                loaded[rel] = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
    return loaded


def build_default_custom_template(title: str, memory: Dict[str, Any]) -> Dict[str, str]:
    """Build a clean, compilable WriterKit LaTeX template from scratch tailored to memory.json."""
    proj = memory.get("project", {})
    safe_title = _escape_latex_title(title)
    tone = proj.get("tone", "Didático")
    lang = proj.get("language", "pt-BR")
    babel_opt = "brazil" if lang.lower().startswith("pt") else ("spanish" if lang.lower().startswith("es") else "english")
    code_lang = proj.get("code_language", "Python")

    style_sty = (
        "% REGRA: Use \\destaque{...} para conceitos-chave e \\dica{...} para notas pedagógicas.\n"
        "% IMPORTANTE: Toda listagem de código deve possuir caption e label descritivo.\n"
        "\\NeedsTeXFormat{LaTeX2e}\n"
        "\\ProvidesPackage{configs/writerkit-style}[2026/12/23 Estilo Oficial WriterKit]\n\n"
        "\\RequirePackage[utf8]{inputenc}\n"
        "\\RequirePackage[T1]{fontenc}\n"
        f"\\RequirePackage[{babel_opt}]{{babel}}\n"
        "\\RequirePackage{xcolor}\n"
        "\\RequirePackage{geometry}\n"
        "\\RequirePackage{hyperref}\n"
        "\\RequirePackage{listings}\n"
        "\\RequirePackage{tikz}\n"
        "\\RequirePackage{fancyhdr}\n\n"
        "\\geometry{a4paper, margin=2.5cm}\n"
        "\\definecolor{wkNavy}{HTML}{182848}\n"
        "\\definecolor{wkGold}{HTML}{B88B4A}\n"
        "\\definecolor{wkBgCode}{HTML}{F5F7FA}\n\n"
        "\\newcommand{\\destaque}[1]{\\textbf{\\textcolor{wkNavy}{#1}}}\n"
        "\\newcommand{\\dica}[1]{\\begin{quote}\\textbf{\\textcolor{wkGold}{Dica:}} #1\\end{quote}}\n\n"
        "\\newenvironment{resumocapitulo}{%\n"
        "  \\section*{Resumo do Capítulo}\\itshape\n"
        "}{\\par}\n\n"
        "\\lstset{\n"
        f"  language={code_lang if code_lang != 'Nenhum' else 'Python'},\n"
        "  backgroundcolor=\\color{wkBgCode},\n"
        "  basicstyle=\\ttfamily\\small,\n"
        "  keywordstyle=\\color{wkNavy}\\bfseries,\n"
        "  breaklines=true,\n"
        "  frame=single,\n"
        "  rulecolor=\\color{wkGold},\n"
        f"  literate={DEFAULT_LISTINGS_LITERATE}\n"
        "}\n"
    )

    main_tex = (
        f"% Template LaTeX criado do zero pelo WriterKit (Tom: {tone})\n"
        "\\documentclass[12pt,a4paper]{book}\n"
        "\\usepackage{configs/writerkit-style}\n\n"
        f"\\title{{{safe_title}}}\n"
        "\\author{Editora Visual WriterKit}\n"
        "\\date{\\today}\n\n"
        "\\begin{document}\n"
        "\\maketitle\n"
        "\\tableofcontents\n\n"
        "% Capítulos serão inseridos aqui automaticamente\n"
        "\\input{chapters/cap01}\n\n"
        "\\bibliographystyle{plain}\n"
        "\\bibliography{references}\n"
        "\\end{document}\n"
    )

    return {
        "main.tex": main_tex,
        "configs/writerkit-style.sty": style_sty,
    }


def _is_template_rejected(reply: str) -> bool:
    low = reply.strip().lower()
    if any(w in low for w in ("aprov", "aceit", "ok", "sim", "pode seguir", "perfeito", "ótimo", "otimo")):
        return False
    return any(w in low for w in ("rejeit", "não", "nao", "ajust", "alter", "mud", "refaz", "corrig", "trocar"))


def _allowed_bib_entry_types(bibliography_types: List[str]) -> set[str]:
    """Map WriterKit bibliography_types (pt/en) to allowed BibTeX @entry types."""
    allowed: set[str] = set()
    for raw in bibliography_types:
        low = str(raw).strip().lower()
        if any(w in low for w in ("livro", "book", "obra")):
            allowed.update({"book", "inbook", "incollection", "booklet"})
        if any(w in low for w in ("artigo", "cient", "paper", "journal", "confer", "anais")):
            allowed.update({"article", "inproceedings", "proceedings", "conference", "phdthesis", "mastersthesis", "techreport"})
        if any(w in low for w in ("revista", "magazine", "periódico", "periodico")):
            allowed.update({"article", "misc"})
        if any(w in low for w in ("site", "web", "online", "documenta", "url", "blog")):
            allowed.update({"online", "misc", "webpage", "manual", "electronic"})
    return allowed


def validate_latex_structure(
    chapters_dict: Dict[str, str],
    template_info: Optional[Dict[str, Any]] = None,
    bib_content: str = "",
    memory: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, List[str]]:
    """Deterministic structural, cross-reference, bibliography-type, density, code, schema, and template-compliance check."""
    issues: List[str] = []
    if not chapters_dict:
        return False, ["Nenhum arquivo de capítulo (.tex) foi gerado."]

    env_pattern = re.compile(r"\\(begin|end)\{([a-zA-Z0-9_*]+)\}")
    placeholder_pattern = re.compile(r"\\INPUT(?:CODE|IMG)\{[^}]*\}")
    illegal_doc_pattern = re.compile(r"\\(?:documentclass\b|begin\{document\}|end\{document\})")

    bib_entries = re.findall(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", bib_content or "")
    bib_keys = {key for _, key in bib_entries}
    all_chapters_text = ""
    all_labels: set[str] = set()
    all_refs: List[Tuple[str, str]] = []

    for filename, content in sorted(chapters_dict.items()):
        if not content.strip():
            issues.append(f"{filename}: arquivo vazio.")
            continue
        all_chapters_text += "\n" + content

        for lm in re.finditer(r"\\label\{([^}]+)\}", content):
            all_labels.add(lm.group(1).strip())
        for rm in re.finditer(r"\\(?:eq)?ref\{([^}]+)\}", content):
            all_refs.append((filename, rm.group(1).strip()))

        if _looks_like_agent_log(content):
            issues.append(f"{filename}: contém texto de log/relatório Markdown em vez de LaTeX puro.")

        # Check illegal document-level commands inside chapter files
        if illegal_doc_pattern.search(content):
            issues.append(
                f"{filename}: contém \\documentclass, \\begin{{document}} ou \\end{{document}} (proibido em arquivos de capítulo; pertence apenas ao main.tex)."
            )

        # Check leftover placeholders
        leftovers = placeholder_pattern.findall(content)
        if leftovers:
            issues.append(f"{filename}: placeholders não substituídos encontrados ({', '.join(leftovers[:4])}).")

        # Check citations exist in references.bib (if bib is present)
        if bib_keys:
            cited_keys: List[str] = []
            for cm in re.finditer(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}", content):
                for raw_key in cm.group(1).split(","):
                    k = raw_key.strip()
                    if k and k not in bib_keys and k not in cited_keys:
                        cited_keys.append(k)
            if cited_keys:
                issues.append(
                    f"{filename}: citações ausentes em references.bib ({', '.join(cited_keys[:4])})."
                )

        # Stack-based \begin{...} / \end{...} check (ignoring comment lines)
        stack: List[str] = []
        for line_no, line in enumerate(content.splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith("%"):
                continue
            code_part = re.split(r"(?<!\\)%", line, maxsplit=1)[0]
            for m in env_pattern.finditer(code_part):
                kind, env_name = m.group(1), m.group(2)
                if kind == "begin":
                    stack.append(env_name)
                else:
                    if not stack:
                        issues.append(f"{filename}:{line_no}: \\end{{{env_name}}} sem \\begin correspondente.")
                    elif stack[-1] != env_name:
                        issues.append(
                            f"{filename}:{line_no}: esperado \\end{{{stack[-1]}}}, encontrado \\end{{{env_name}}}."
                        )
                        stack.pop()
                    else:
                        stack.pop()
        if stack:
            issues.append(f"{filename}: ambientes não fechados ({', '.join(stack)}).")

    # Cross-reference gate: verify every \ref{...} / \eqref{...} points to an existing \label{...}
    broken_refs = sorted({f"{fn}:\\ref{{{lbl}}}" for fn, lbl in all_refs if lbl not in all_labels})
    if broken_refs:
        issues.append(
            f"Referências cruzadas quebradas (\\ref sem \\label correspondente): {', '.join(broken_refs[:5])}."
        )

    # Template compliance check: if the user's template defines custom pedagogical environments,
    # ensure the chapters actually follow the template instead of ignoring it completely.
    if template_info:
        dna = template_info.get("dna") or {}
        standard_envs = {"lstlisting", "tikzpicture", "figure", "table", "itemize", "enumerate", "verbatim", "quote", "equation", "align"}
        custom_envs = [e for e in (dna.get("allowed_environments") or []) if e not in standard_envs]
        if custom_envs:
            used_custom = any(
                re.search(rf"\\begin\{{{re.escape(env)}\}}", all_chapters_text)
                for env in custom_envs
            )
            if not used_custom:
                issues.append(
                    f"Template não seguido nos capítulos: nenhum ambiente do template ({', '.join(custom_envs[:8])}) foi utilizado."
                )

    # Official WriterKit memory constraints gate (writerkit-validation/SKILL.md rule #4)
    if memory and isinstance(memory, dict):
        schema_ok, schema_issues = validate_memory_schema(memory)
        if not schema_ok:
            issues.extend(schema_issues[:4])

        proj = memory.get("project") or {}
        # 1. bibliography_types enforcement
        bib_types = proj.get("bibliography_types") or []
        if bib_types and bib_entries:
            allowed_entry_types = _allowed_bib_entry_types(bib_types)
            if allowed_entry_types:
                disallowed = [
                    f"@{etype}{{{key}}}"
                    for etype, key in bib_entries
                    if etype.lower() not in allowed_entry_types
                ]
                if disallowed:
                    issues.append(
                        f"bibliography_types violado (permitido: {', '.join(bib_types)}): entradas proibidas em references.bib ({', '.join(disallowed[:4])})."
                    )

        # 2. code_language == 'Nenhum' enforcement
        code_lang = str(proj.get("code_language") or "").strip().lower()
        if code_lang in {"nenhum", "none", "não", "nao"}:
            if re.search(r"\\begin\{(?:lstlisting|coding|boxcoding|boxprogramming)\}", all_chapters_text):
                issues.append(
                    "code_language definido como 'Nenhum', mas foram encontrados blocos de código nos capítulos."
                )

        # 3. writing_density guardrails (avoids empty/stub chapters on dense books)
        density_low = str(proj.get("writing_density") or "").lower()
        if "muito denso" in density_low or ("denso" in density_low and "superficial" not in density_low):
            min_words = 250 if "muito denso" in density_low else 150
            for fn, content in sorted(chapters_dict.items()):
                plain_words = len(re.findall(r"\b\w+\b", re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", " ", content)))
                if plain_words < min_words:
                    issues.append(
                        f"{fn}: densidade abaixo do esperado para '{proj.get('writing_density')}' ({plain_words} palavras; mínimo estrutural: {min_words})."
                    )

    return len(issues) == 0, issues


def build_atomic_correction_plan(
    latex_issues: List[str],
    ref_report: str,
) -> str:
    """Build a direct, numbered atomic correction plan (FIX-01, FIX-02, ...) for writerkit-revision."""
    items: List[str] = []
    idx = 1

    for issue in latex_issues:
        target_file = "chapters/*.tex"
        m = re.match(r"^(chapters/[^:\s]+\.tex)(?::(\d+))?:\s*(.+)$", issue)
        if m:
            target_file = m.group(1)
            line_hint = f" (linha {m.group(2)})" if m.group(2) else ""
            detail = m.group(3)
        else:
            line_hint = ""
            detail = issue

        if "placeholders não substituídos" in detail:
            action = "Substituir cada \\INPUTCODE{...} por código real em \\begin{lstlisting}...\\end{lstlisting} e cada \\INPUTIMG{...} por figura/diagrama \\begin{tikzpicture}...\\end{tikzpicture}."
        elif "\\documentclass" in detail or "\\end{document}" in detail:
            action = "Remover imediatamente \\documentclass, \\begin{document} e \\end{document} deste arquivo de capítulo."
        elif "citações ausentes" in detail:
            action = "Adicionar as chaves citadas em references.bib (com obras reais e DOI/URL) ou alinhar \\cite{...} com chaves válidas de references.bib."
        elif "bibliography_types violado" in detail:
            target_file = "references.bib"
            action = "Substituir as entradas BibTeX proibidas por entradas do tipo autorizado em memory.json (ex.: @book ou @article com DOI/URL real)."
        elif "Template não seguido" in detail:
            action = "Envolver resumos, definições, notas e exemplos nos ambientes pedagógicos do template do autor (ex.: \\begin{summary}, \\begin{definition}, \\begin{remark}, \\begin{example})."
        elif "Referências cruzadas quebradas" in detail:
            action = "Criar os \\label{...} ausentes ou corrigir cada \\ref{...} quebrado para apontar a um \\label existente."
        elif "ambientes não fechados" in detail or "sem \\begin correspondente" in detail or "esperado \\end" in detail:
            action = "Balancear e fechar exatamente cada par \\begin{...} / \\end{...} no local indicado."
        else:
            action = f"Corrigir pontualmente: {detail}"

        items.append(
            f"- **FIX-{idx:02d}** | **Arquivo:** `{target_file}{line_hint}` | **Erro:** {detail} | **Ação Atômica:** {action}"
        )
        idx += 1

    if ref_report and "FALHA_NA_VERIFICACAO" in ref_report:
        failed_keys = re.findall(r"\[([^\]]+)\].*FALHA_NA_VERIFICACAO|([a-zA-Z0-9_:-]+).*FALHA_NA_VERIFICACAO", ref_report)
        flat_keys = [a or b for a, b in failed_keys if (a or b)]
        if flat_keys:
            for fk in flat_keys[:8]:
                items.append(
                    f"- **FIX-{idx:02d}** | **Arquivo:** `references.bib` | **Erro:** Referência `{fk}` retornou FALHA_NA_VERIFICACAO | "
                    f"**Ação Atômica:** Substituir `{fk}` por referência real verificável (DOI CrossRef ou URL oficial válida) e atualizar citações correspondentes."
                )
                idx += 1
        else:
            items.append(
                f"- **FIX-{idx:02d}** | **Arquivo:** `references.bib` | **Erro:** Falha no Reference Checker | "
                "**Ação Atômica:** Corrigir entradas BibTeX inválidas com autor, título, ano e DOI/URL verificáveis."
            )

    if not items:
        return "- Nenhum erro determinístico pendente."
    return "\n".join(items)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def is_resource_exhausted_error(exc: Any) -> bool:
    """Detect RESOURCE_EXHAUSTED / HTTP 429 / quota / rate-limit errors from Antigravity or Gemini."""
    text = (
        f"{type(exc).__name__}: {exc}".lower()
        if isinstance(exc, BaseException)
        else str(exc).lower()
    )
    markers = (
        "resource_exhausted",
        "resource exhausted",
        "http 429",
        "error 429",
        "429",
        "quota",
        "rate limit",
        "rate-limited",
        "rate_limit",
        "spending cap",
        "too many requests",
        "exhausted",
    )
    return any(m in text for m in markers)


class _AntigravityRateLimitLogHandler(logging.Handler):
    """Intercepts root/SDK WARNING logs like `System step error (HTTP 429)... RESOURCE_EXHAUSTED`."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        on_rate_limit: Any,
    ) -> None:
        super().__init__(level=logging.WARNING)
        self._loop = loop
        self._on_rate_limit = on_rate_limit
        self.triggered_error: Optional[str] = None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = record.getMessage()
        except Exception:
            return
        if is_resource_exhausted_error(msg):
            self.triggered_error = msg
            try:
                self._loop.call_soon_threadsafe(self._on_rate_limit, msg)
            except RuntimeError:
                pass


def _format_duration_pt(total_seconds: int) -> str:
    secs = max(0, int(total_seconds))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    parts: List[str] = []
    if h:
        parts.append(f"{h}h")
    if m:
        parts.append(f"{m}m")
    if s or not parts:
        parts.append(f"{s}s")
    return " ".join(parts)


def extract_retry_info(exc: Any) -> Tuple[Optional[int], bool, str]:
    """Extract exact retry delay in seconds from Antigravity/Gemini error text.

    Returns (seconds_or_None, is_exact, human_label). Never fabricates a fixed 60s
    when the provider does not specify a reset time.
    """
    text = str(exc or "")

    # 1. Explicit ISO-8601 reset timestamp (e.g., 2026-12-23T22:00:00Z or +00:00)
    iso_m = re.search(
        r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))",
        text,
    )
    if iso_m:
        raw_ts = iso_m.group(1).replace("Z", "+00:00")
        try:
            target_dt = datetime.fromisoformat(raw_ts)
            if target_dt.tzinfo is None:
                target_dt = target_dt.replace(tzinfo=timezone.utc)
            delta = int(round((target_dt - datetime.now(timezone.utc)).total_seconds()))
            if delta > 0:
                return delta, True, _format_duration_pt(delta)
        except ValueError:
            pass

    # 2. Compound durations (e.g., "2h 15m 30s", "1h30m", "4m 12s", "5m")
    comp_m = re.search(
        r"(?:(?:in|after|em|ap[oó]s|reset[^0-9]{0,20})?\s*)"
        r"(?:(\d+)\s*(?:h|hr|hrs|hour|hours|hora|horas)\s*)?"
        r"(?:(\d+)\s*(?:m|min|mins|minute|minutes|minuto|minutos)\s*)?"
        r"(?:(\d+(?:\.\d+)?)\s*(?:s|sec|secs|second|seconds|segundo|segundos))?",
        text,
        re.IGNORECASE,
    )
    # Match explicit h/m/s token sequences reliably
    hms_m = re.search(
        r"\b(?:(\d+)\s*h(?:ours?|oras?|rs?)?)[\s,]*(?:(\d+)\s*m(?:in(?:utes?|utos?)?)?)?[\s,]*(?:(\d+(?:\.\d+)?)\s*s(?:ec(?:onds?|undos?)?)?)?\b",
        text,
        re.IGNORECASE,
    )
    if hms_m and hms_m.group(1):
        h = int(hms_m.group(1) or 0)
        m = int(hms_m.group(2) or 0)
        s = int(round(float(hms_m.group(3) or 0)))
        total = h * 3600 + m * 60 + s
        if total > 0:
            return total, True, _format_duration_pt(total)

    ms_m = re.search(
        r"\b(\d+)\s*m(?:in(?:utes?|utos?)?)[\s,]*(?:(\d+(?:\.\d+)?)\s*s(?:ec(?:onds?|undos?)?)?)?\b",
        text,
        re.IGNORECASE,
    )
    if ms_m and ms_m.group(1):
        m = int(ms_m.group(1) or 0)
        s = int(round(float(ms_m.group(2) or 0)))
        total = m * 60 + s
        if total > 0:
            return total, True, _format_duration_pt(total)

    # 3. Direct seconds fields (retry in 42.3s, retryDelay: "45s", Retry-After: 120, seconds: 90)
    sec_patterns = (
        r"retry\s+(?:in|after)\s+(\d+(?:\.\d+)?)\s*s",
        r"retry[-_]?after\s*[:=]\s*\"?(\d+(?:\.\d+)?)",
        r"retry_?delay[^0-9]{0,20}(\d+(?:\.\d+)?)\s*s?",
        r"seconds\s*[:=]\s*(\d+)",
        r"\b(\d+(?:\.\d+)?)\s*(?:seconds|segundos)\b",
    )
    for pat in sec_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = int(round(float(m.group(1))))
            if val > 0:
                return val, True, _format_duration_pt(val)

    return None, False, "Tempo não informado pelo Antigravity"


def extract_retry_seconds(exc: Exception, default_seconds: int = 60) -> int:
    """Backwards-compatible wrapper returning extracted seconds or fallback."""
    secs, _, _ = extract_retry_info(exc)
    return secs if secs is not None else default_seconds


def _extract_requested_chapters(
    cfg: Dict[str, Any], user_request: str, extra_notes: str
) -> Optional[int]:
    """Detect the exact number of chapters requested by the user (form field or text)."""
    raw_num = cfg.get("numChapters")
    if raw_num is not None and str(raw_num).strip().isdigit():
        n = int(str(raw_num).strip())
        if 1 <= n <= 50:
            return n
    combined = f"{user_request}\n{extra_notes}"
    m = re.search(r"\b(\d{1,2})\s*(?:cap[ií]tulos?|chapters?)\b", combined, re.IGNORECASE)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 50:
            return n
    return None


def _classify_gate_reply(reply: str) -> str:
    """Classify user's reply at an approval gate: 'APPROVED', 'QUESTION', or 'REVISION'.

    Never assumes approval if the user asked a question or requested changes!
    """
    text = reply.strip()
    low = text.lower()
    if not text:
        return "QUESTION"

    # Any question mark or interrogative phrasing is treated as a QUESTION to answer first
    question_markers = (
        "por que", "porque", "por quê", "por que?", "qual ", "quais ",
        "como ", "quantos ", "quantas ", "pode explicar", "o que ",
        "onde ", "quando ", "será que", "sera que", "poderia explicar",
        "dúvida", "duvida", "me explique",
    )
    if "?" in text or any(low.startswith(q) or f" {q}" in low for q in question_markers):
        return "QUESTION"

    # Explicit change/revision requests
    revision_markers = (
        "adicione", "adiciona", "inclua", "incluir", "remova", "remover",
        "altere", "alterar", "mude", "mudar", "troque", "trocar", "ajuste",
        "ajustar", "refaça", "refaca", "corrija", "corrigir", "rejeit",
        "quero ", "prefiro ", "coloque ", "aumente ", "diminua ", "não ", "nao ",
    )
    if any(r in low for r in revision_markers):
        return "REVISION"

    # Explicit approval markers
    approval_markers = (
        "aprov", "aceit", "pode seguir", "pode começar", "pode comecar",
        "pode continuar", "pode iniciar", "perfeito", "ótimo", "otimo",
        "excelente", "fechado", "tudo certo", "concordo", "de acordo",
        "sim", "ok", "beleza",
    )
    if any(a in low for a in approval_markers):
        return "APPROVED"

    # Safe default: engage in dialogue instead of assuming approval
    return "QUESTION"


def has_gemini_api_key() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY", "").strip())


def is_agy_cli_available() -> bool:
    return shutil.which("agy") is not None


def list_ollama_models(base_url: Optional[str] = None, timeout: float = 2.0) -> List[str]:
    """Return installed model names from a local Ollama server (/api/tags)."""
    url = (base_url or os.environ.get("OLLAMA_URL") or "http://localhost:11434").rstrip("/")
    try:
        req = urllib.request.Request(f"{url}/api/tags", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = data.get("models", [])
            return [str(m.get("name") or m.get("model")) for m in models if m.get("name") or m.get("model")]
    except Exception:
        return []


def _repo_root(skills_root: Optional[Path] = None) -> Path:
    if skills_root is not None:
        return Path(skills_root).resolve().parent
    return Path(__file__).resolve().parents[2]


def load_writerkit_skills(skills_root: Optional[Path] = None) -> Dict[str, str]:
    """Load all 11 WriterKit SKILL.md instructions from ../../skills/writerkit-*/SKILL.md."""
    root = (
        Path(skills_root)
        if skills_root is not None
        else Path(__file__).resolve().parents[2] / "skills"
    )
    loaded: Dict[str, str] = {}
    for agent_id, folder_name in SKILL_DIR_MAP.items():
        skill_file = root / folder_name / "SKILL.md"
        if skill_file.exists():
            try:
                loaded[agent_id] = skill_file.read_text(encoding="utf-8")
            except OSError:
                loaded[agent_id] = f"Especialista WriterKit: {agent_id}"
        else:
            loaded[agent_id] = f"Especialista WriterKit: {agent_id}"
    return loaded


def load_writerkit_checklist(skills_root: Optional[Path] = None) -> str:
    """Load the official production checklist from standards/checklists.md."""
    checklist_path = _repo_root(skills_root) / "standards" / "checklists.md"
    if checklist_path.exists():
        try:
            return checklist_path.read_text(encoding="utf-8")
        except OSError:
            pass
    return ""


def load_workflow_orchestrator(skills_root: Optional[Path] = None) -> str:
    """Load workflow/orchestrator.md."""
    wf_path = _repo_root(skills_root) / "workflow" / "orchestrator.md"
    if wf_path.exists():
        try:
            return wf_path.read_text(encoding="utf-8")
        except OSError:
            pass
    return ""


def _escape_latex_title(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    out = text
    for old, new in replacements.items():
        out = out.replace(old, new)
    return out


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n", "", cleaned)
    cleaned = re.sub(r"\n```\s*$", "", cleaned)
    return cleaned.strip()


def parse_delimited_files(raw_text: str) -> Dict[str, str]:
    """Parse `=== FILE: path ===` sections produced by WriterKit agents."""
    pattern = re.compile(r"^===\s*FILE:\s*([^\s=]+)\s*===\s*$", re.MULTILINE)
    matches = list(pattern.finditer(raw_text))
    if not matches:
        return {}

    extracted: Dict[str, str] = {}
    for idx, match in enumerate(matches):
        rel_path = match.group(1).strip().lstrip("./")
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_text)
        body = _strip_code_fences(raw_text[start:end])
        if rel_path and body:
            extracted[rel_path] = body
    return extracted


def extract_bibtex_block(raw_text: str) -> Optional[str]:
    """Extract a ```bibtex ... ``` block or raw @entry{...} content if present."""
    fenced = re.search(r"```(?:bibtex|bib)\s*\n([\s\S]*?)\n```", raw_text, re.IGNORECASE)
    if fenced and "@" in fenced.group(1):
        return fenced.group(1).strip()
    at_match = re.search(r"(@(?:article|book|inproceedings|online|misc|incollection)\s*\{[\s\S]+)", raw_text, re.IGNORECASE)
    if at_match:
        return at_match.group(1).strip()
    return None


def split_latex_chapters(raw_text: str, default_title: str) -> Dict[str, str]:
    """Split LaTeX output into chapters/cap01.tex, cap02.tex, ... preserving LaTeX commands.

    Never wraps Markdown audit/status logs into a chapter file, and strips illegal
    document-level wrappers (\\documentclass, \\begin/\\end{document}) from chapters.
    """
    # 1. Prefer explicit === FILE: chapters/... === blocks
    delimited = parse_delimited_files(raw_text)
    chapters: Dict[str, str] = {}
    for k, v in delimited.items():
        if k.startswith("chapters/") and k.endswith(".tex") and not _looks_like_agent_log(v):
            cleaned_chap = sanitize_chapter_latex(v)
            if cleaned_chap:
                chapters[k] = cleaned_chap
    if chapters:
        return chapters

    cleaned = _strip_code_fences(raw_text)

    # 2. Split by \chapter{...} if the agent wrote raw LaTeX chapters
    chap_starts = list(re.finditer(r"\\chapter\*?\{", cleaned))
    if chap_starts:
        out: Dict[str, str] = {}
        for idx, m in enumerate(chap_starts):
            start = m.start()
            end = chap_starts[idx + 1].start() if idx + 1 < len(chap_starts) else len(cleaned)
            body = sanitize_chapter_latex(cleaned[start:end].strip())
            if body and not _looks_like_agent_log(body):
                out[f"chapters/cap{idx + 1:02d}.tex"] = body
        if out:
            return out

    # 3. Never turn an agent chat/audit log into a LaTeX chapter!
    if _looks_like_agent_log(cleaned):
        return {}

    # 4. Fallback only for genuine LaTeX prose
    if not re.search(r"\\(?:section|subsection|paragraph|begin\{)", cleaned):
        return {}
    safe_heading = _escape_latex_title(default_title)
    body = sanitize_chapter_latex(cleaned)
    return {
        "chapters/cap01.tex": f"\\chapter{{{safe_heading}}}\n\n{body}"
    }


def build_initial_memory(
    title: str,
    user_request: str,
    config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build memory.json strictly conforming to memory/memory.schema.json using user-provided config."""
    cfg = config or {}
    has_code = cfg.get("hasCode", True)
    code_lang = str(cfg.get("codeLanguage") or "Python").strip() if has_code else "Nenhum"
    bib_types = cfg.get("bibliographyTypes")
    if not isinstance(bib_types, list) or not bib_types:
        bib_types = ["Livros", "Artigos Científicos"]

    return {
        "project": {
            "title": str(cfg.get("bookTitle") or title).strip(),
            "type": str(cfg.get("bookType") or "Livro-texto (Didático)").strip(),
            "tone": str(cfg.get("writingTone") or "Didático / Acessível").strip(),
            "language": str(cfg.get("language") or "pt-BR").strip(),
            "code_language": code_lang,
            "bibliography_types": [str(b) for b in bib_types],
            "bibliography_standard": str(cfg.get("bibliographyStandard") or "ABNT").strip(),
            "writing_density": str(
                cfg.get("writingDensity") or "Denso (entre 10 e 15 páginas por capítulo)"
            ).strip(),
            "visual_style": str(cfg.get("visualStyle") or "TikZ / Padrão do template").strip(),
            "status": "Em produção (Antigravity SDK)",
            "latex_template": str(cfg.get("latexTemplate") or "Padrão do sistema (WriterKit)").strip(),
        },
        "template_dna": {
            "allowed_commands": ["\\chapter", "\\section", "\\subsection", "\\cite", "\\ref", "\\label"],
            "allowed_environments": ["lstlisting", "tikzpicture", "figure", "table", "itemize", "enumerate"],
            "official_colors": ["navy", "gold", "slate"],
        },
        "latex_config": {
            "listings_literate": DEFAULT_LISTINGS_LITERATE if has_code else "N/A",
            "listings_setup": "basicstyle=\\ttfamily\\small, breaklines=true, frame=single",
        },
        "chapters": [],
        "decision_log": [
            {
                "timestamp": _utc_now(),
                "phase": "Initialization (writerkit-init)",
                "status": "STARTED",
                "notes": f"Projeto iniciado via Visual WriterKit com parâmetros definidos pelo usuário: {user_request}",
            }
        ],
    }


class WriterKitOrchestrator:
    """Orchestrates Boss + 9 specialist agents using google.antigravity + full WriterKit protocol."""

    def __init__(
        self,
        event_bus: EventBus,
        book_store: BookStore,
        skills_root: Optional[Path] = None,
    ) -> None:
        self.event_bus = event_bus
        self.book_store = book_store
        self.skills_root = skills_root
        self.skills: Dict[str, str] = load_writerkit_skills(skills_root)
        self.checklist_md: str = load_writerkit_checklist(skills_root)
        self.workflow_md: str = load_workflow_orchestrator(skills_root)
        self.reference_checker_path: Path = (
            _repo_root(skills_root) / "scripts" / "reference_checker.py"
        )
        self.provider: str = "sdk"  # "sdk" | "agy" | "ollama"
        self.ollama_url: str = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
        self.ollama_model: str = os.environ.get("OLLAMA_MODEL", "").strip()
        self._active_project_dir: Optional[Path] = None
        self._request_timestamps: List[float] = []
        self.pace_enabled: bool = os.environ.get("WRITERKIT_PACE_ENABLED", "1").strip() != "0"
        self.max_requests_per_5min: int = max(3, int(os.environ.get("WRITERKIT_MAX_REQ_PER_5MIN", "18")))
        self.min_jitter_seconds: float = max(0.0, float(os.environ.get("WRITERKIT_MIN_DELAY_SEC", "2.5")))
        self.max_jitter_seconds: float = max(self.min_jitter_seconds, float(os.environ.get("WRITERKIT_MAX_DELAY_SEC", "6.5")))

    async def _pace_agent_request(self, agent_id: str) -> None:
        """Prevent bursting past 5-minute request limits by adding random jitter and enforcing a 300s sliding window."""
        if not self.pace_enabled:
            return
        now = time.monotonic()
        window = 300.0
        self._request_timestamps = [ts for ts in self._request_timestamps if (now - ts) < window]

        wait_seconds = 0.0
        reason = ""
        if len(self._request_timestamps) >= self.max_requests_per_5min:
            oldest = self._request_timestamps[0]
            wait_seconds = max(0.0, (oldest + window) - now) + random.uniform(1.0, 3.0)
            reason = f"limite preventivo de {self.max_requests_per_5min} requisições / 5 min"
        elif self._request_timestamps:
            wait_seconds = random.uniform(self.min_jitter_seconds, self.max_jitter_seconds)
            reason = "intervalo aleatório anti-rate-limit"

        if wait_seconds > 0.05:
            await self.event_bus.send_agent_thought(
                agent_id,
                f"⏳ Pausa preventiva de {wait_seconds:.1f}s ({reason})...",
                kind="thought",
            )
            await asyncio.sleep(wait_seconds)

        self._request_timestamps.append(time.monotonic())

    def _current_work_dir(self) -> Path:
        if self._active_project_dir is not None:
            self._active_project_dir.mkdir(parents=True, exist_ok=True)
            return self._active_project_dir
        return self.book_store.active_dir

    @staticmethod
    def _read_project_chapters_from_disk(project_dir: Path) -> Dict[str, str]:
        """Read real LaTeX chapter files written to project_dir/chapters/*.tex (ignoring logs)."""
        chapters_dir = project_dir / "chapters"
        if not chapters_dir.exists():
            return {}
        found: Dict[str, str] = {}
        for p in sorted(chapters_dir.glob("*.tex")):
            if not p.is_file():
                continue
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if content.strip() and not _looks_like_agent_log(content):
                found[f"chapters/{p.name}"] = content
        return found

    @staticmethod
    def _read_project_bib_from_disk(project_dir: Path) -> str:
        bib_path = project_dir / "references.bib"
        if bib_path.exists() and bib_path.is_file():
            try:
                content = bib_path.read_text(encoding="utf-8", errors="replace").strip()
                if "@" in content:
                    return content + "\n"
            except OSError:
                pass
        return ""

    @staticmethod
    def _read_project_main_tex_from_disk(project_dir: Path) -> Optional[str]:
        main_path = project_dir / "main.tex"
        if main_path.exists() and main_path.is_file():
            try:
                raw = main_path.read_text(encoding="utf-8", errors="replace")
                return extract_clean_main_tex(raw)
            except OSError:
                pass
        return None

    @staticmethod
    def _snapshot_project_mtimes(project_dir: Path) -> Dict[str, int]:
        """Record mtime_ns of chapters/*.tex and references.bib to detect real disk edits by tool agents."""
        snap: Dict[str, int] = {}
        chapters_dir = project_dir / "chapters"
        if chapters_dir.exists():
            for p in sorted(chapters_dir.glob("*.tex")):
                if p.is_file():
                    try:
                        snap[f"chapters/{p.name}"] = p.stat().st_mtime_ns
                    except OSError:
                        pass
        bib_path = project_dir / "references.bib"
        if bib_path.exists() and bib_path.is_file():
            try:
                snap["references.bib"] = bib_path.stat().st_mtime_ns
            except OSError:
                pass
        return snap

    @staticmethod
    def _sync_chapters_after_agent(
        project_dir: Path,
        before_mtimes: Dict[str, int],
        agent_output: str,
        current_chapters: Dict[str, str],
        current_bib: str,
        title: str,
    ) -> Tuple[Dict[str, str], str]:
        """Merge agent edits identically across Ollama (text-only), Antigravity SDK, and agy CLI (disk or hybrid)."""
        after_mtimes = WriterKitOrchestrator._snapshot_project_mtimes(project_dir)
        modified_disk_chapters = {
            k
            for k in after_mtimes.keys()
            if k.startswith("chapters/") and after_mtimes.get(k) != before_mtimes.get(k)
        }
        disk_bib_changed = after_mtimes.get("references.bib") != before_mtimes.get("references.bib")

        updated_chapters = dict(current_chapters)
        updated_bib = current_bib

        # 1. Apply any chapter files genuinely written/modified on disk (Antigravity SDK / agy CLI)
        if modified_disk_chapters:
            disk_chaps = WriterKitOrchestrator._read_project_chapters_from_disk(project_dir)
            for rel in sorted(modified_disk_chapters):
                body = disk_chaps.get(rel)
                if not body:
                    continue
                clean_body = sanitize_chapter_latex(body)
                if clean_body:
                    updated_chapters[rel] = clean_body
                    if clean_body != body:
                        (project_dir / rel).write_text(clean_body, encoding="utf-8")

        # 2. Apply any chapter files returned in text (Ollama, or SDK/agy text/hybrid replies)
        #    for files NOT already modified on disk during this turn, and persist them to disk.
        delimited = parse_delimited_files(agent_output)
        parsed_chaps = {
            k: sanitize_chapter_latex(v)
            for k, v in delimited.items()
            if k.startswith("chapters/") and k.endswith(".tex") and not _looks_like_agent_log(v)
        }
        if not parsed_chaps and not modified_disk_chapters:
            parsed_chaps = split_latex_chapters(agent_output, title)
        for rel, body in parsed_chaps.items():
            if body and rel not in modified_disk_chapters:
                updated_chapters[rel] = body
                dest = project_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(body, encoding="utf-8")

        # 3. Sync references.bib (disk edit takes precedence; otherwise text block written to disk)
        if disk_bib_changed:
            disk_bib = WriterKitOrchestrator._read_project_bib_from_disk(project_dir)
            if disk_bib:
                updated_bib = disk_bib
        else:
            text_bib = delimited.get("references.bib") or extract_bibtex_block(agent_output)
            if text_bib and "@" in text_bib:
                updated_bib = text_bib.strip() + "\n"
                (project_dir / "references.bib").write_text(updated_bib, encoding="utf-8")

        return updated_chapters, updated_bib

    @staticmethod
    def _format_template_brief(
        template_info: Dict[str, Any],
        template_files: Dict[str, str],
        project_dir: Path,
    ) -> str:
        """Create a concise, actionable prompt block forcing agents to follow the user's template faithfully."""
        doc_cls = template_info.get("document_class") or "book"
        dna = template_info.get("dna") or {}
        main_content = template_info.get("main_tex_content") or ""
        sample_chap_path = template_info.get("sample_chapter_path") or ""
        sample_chap_excerpt = template_info.get("sample_chapter_excerpt") or ""
        cls_files = template_info.get("class_files") or []
        sty_files = template_info.get("style_files") or []
        rules = dna.get("guidelines") or []

        standard_envs = {"lstlisting", "tikzpicture", "figure", "table", "itemize", "enumerate", "verbatim", "quote", "equation", "align"}
        custom_envs = [e for e in (dna.get("allowed_environments") or []) if e not in standard_envs]

        lines = [
            "=== REGRAS OBRIGATÓRIAS DE ESTRUTURA E TEMPLATE (WRITERKIT) ===",
            f"- Diretório exclusivo do projeto: `{project_dir}`",
            "- Estrutura obrigatória de pastas: `chapters/`, `codes/`, `images/`, `configs/`, `fonts/`, `templates/`, `output/`, `memory/`.",
            "- NUNCA misture arquivos do template (`templates/`) com os capítulos/imagens/códigos do livro. `templates/` é somente leitura.",
            "- NUNCA coloque `\\documentclass`, `\\begin{document}` ou `\\end{document}` dentro de `chapters/*.tex` — esses comandos pertencem EXCLUSIVAMENTE ao `main.tex`.",
            "- NUNCA grave logs, relatórios Markdown, `STATUS:` ou resumos de conversa dentro de `main.tex` ou `chapters/*.tex`.",
            f"- Classe LaTeX obrigatória do template: `\\documentclass{{{doc_cls}}}`.",
        ]
        if cls_files:
            lines.append(f"- Arquivos de classe disponíveis em `configs/`: {', '.join(cls_files)}")
        if sty_files:
            lines.append(f"- Arquivos de estilo disponíveis em `configs/`: {', '.join(sty_files)}")
        if custom_envs:
            lines.append(
                f"- Ambientes pedagógicos OBRIGATÓRIOS do template (USE-OS nos capítulos!): {', '.join(custom_envs[:18])}"
            )
        elif dna.get("allowed_environments"):
            lines.append(f"- Ambientes do template: {', '.join(dna['allowed_environments'][:20])}")
        if dna.get("allowed_commands"):
            lines.append(f"- Comandos do template: {', '.join(dna['allowed_commands'][:25])}")
        if dna.get("official_colors"):
            lines.append(f"- Cores oficiais do template: {', '.join(dna['official_colors'][:20])}")
        if rules:
            lines.append("- Diretrizes do template:\n  " + "\n  ".join(rules[:12]))
        if main_content:
            lines.append(
                f"- Arquivo raiz de referência do template ({template_info.get('main_tex_path') or 'main.tex'}):\n"
                f"```latex\n{main_content[:1400]}\n```"
            )
        if sample_chap_excerpt:
            lines.append(
                f"- Exemplo REAL de capítulo do template ({sample_chap_path}) — SIGA ESTE ESTILO E AMBIENTES:\n"
                f"```latex\n{sample_chap_excerpt[:1400]}\n```"
            )
        return "\n".join(lines)

    @property
    def sdk_available(self) -> bool:
        return SDK_AVAILABLE

    @property
    def agy_available(self) -> bool:
        return is_agy_cli_available()

    @property
    def has_api_key(self) -> bool:
        return has_gemini_api_key()

    def get_ollama_models(self) -> List[str]:
        models = list_ollama_models(self.ollama_url)
        if models and (not self.ollama_model or self.ollama_model not in models):
            # Prefer a general reasoning/chat model if present, else first available
            self.ollama_model = models[0]
        return models

    async def verify_provider_ready(self, provider: Optional[str] = None) -> bool:
        """Verify that the selected provider ('sdk', 'agy', or 'ollama') is ready."""
        active = (provider or self.provider or "sdk").lower()
        if active == "agy":
            if not self.agy_available:
                await self.event_bus.system_notice(
                    "Modo Antigravity CLI (`agy`) indisponível: binário `agy` não encontrado no PATH.",
                    level="warning",
                )
                return False
            return True

        if active == "ollama":
            models = await asyncio.to_thread(self.get_ollama_models)
            if not models:
                await self.event_bus.system_notice(
                    (
                        f"Modo Ollama (IA Local) indisponível em `{self.ollama_url}`. "
                        "Inicie o servidor (`ollama serve`) e garanta ao menos um modelo instalado (ex.: `ollama pull llama3.1:8b`)."
                    ),
                    level="warning",
                )
                return False
            return True

        return await self.verify_sdk_ready()

    async def verify_sdk_ready(self) -> bool:
        """Emit a clear SYSTEM_NOTICE instead of crashing if SDK or GEMINI_API_KEY is missing."""
        missing: List[str] = []
        if not self.sdk_available:
            missing.append("pacote `google-antigravity` não instalado (`pip install google-antigravity`)")
        if not self.has_api_key:
            missing.append("variável `GEMINI_API_KEY` não configurada (`export GEMINI_API_KEY=sua_chave`)")

        if missing:
            details = " e ".join(missing)
            await self.event_bus.system_notice(
                (
                    f"Modo SDK indisponível no momento: {details}. "
                    "Configure o ambiente e reinicie, ou alterne para o Modo Demo para visualizar a editora imediatamente."
                ),
                level="warning",
            )
            return False
        return True

    def _build_system_instruction(self, agent_id: str) -> str:
        """Assemble full WriterKit system prompt including SKILL.md, checklist, and orchestrator rules."""
        skill_text = self.skills.get(agent_id, "")
        parts = [
            f"Você é o agente especialista `{agent_id}` da editora WriterKit.",
            "Siga rigorosamente o protocolo da sua skill oficial abaixo:",
            skill_text,
        ]
        if agent_id in ("review", "validation") and self.checklist_md:
            parts.append("\n## Checklist Oficial de Produção (standards/checklists.md)\n" + self.checklist_md)
        if agent_id == "setup" and self.skills.get("init"):
            parts.append("\n## Regras de Inicialização (writerkit-init)\n" + self.skills["init"])
        if agent_id in ("planning", "publication") and self.workflow_md:
            parts.append("\n## Workflow Oficial (workflow/orchestrator.md)\n" + self.workflow_md)
        return "\n\n".join(p for p in parts if p)

    def _build_sdk_agent(self, agent_id: str, system_instruction: str) -> Any:
        """Instantiate an Antigravity Agent with LocalAgentConfig and CapabilitiesConfig."""
        if not SDK_AVAILABLE or Agent is None:
            return None

        if LocalAgentConfig is not None:
            caps = CapabilitiesConfig() if CapabilitiesConfig is not None else None
            work_dir = self._current_work_dir()
            config = LocalAgentConfig(
                system_instructions=system_instruction,
                capabilities=caps,
                workspaces=[str(work_dir)],
                api_key=os.environ.get("GEMINI_API_KEY"),
            )
            return Agent(config=config)

        return Agent(name=f"writerkit-{agent_id}", instructions=system_instruction)

    @staticmethod
    async def _extract_response_text(result: Any) -> str:
        """Extract final string text from ChatResponse (sync/async .text(), .output, or async iterator)."""
        if isinstance(result, str):
            return result

        for attr_name in ("text", "output", "content"):
            attr = getattr(result, attr_name, None)
            if attr is None:
                continue
            if callable(attr):
                value = attr()
                if inspect.isawaitable(value):
                    value = await value
            else:
                value = attr
            if value is not None:
                return str(value)

        if hasattr(result, "__aiter__"):
            chunks: List[str] = []
            async for chunk in result:
                chunks.append(str(chunk))
            return "".join(chunks)

        return str(result)

    async def _stream_response_telemetry(self, agent_id: str, result: Any) -> None:
        """Concurrently stream response.thoughts and response.tool_calls to the frontend while awaiting text."""
        tasks: List[asyncio.Task[Any]] = []

        thoughts_iter = getattr(result, "thoughts", None)
        if thoughts_iter is not None and hasattr(thoughts_iter, "__aiter__"):
            async def _pump_thoughts() -> None:
                buffer: List[str] = []
                last_flush = asyncio.get_running_loop().time()
                try:
                    async for chunk in thoughts_iter:
                        piece = str(chunk or "")
                        if not piece:
                            continue
                        buffer.append(piece)
                        now = asyncio.get_running_loop().time()
                        joined = "".join(buffer)
                        if (now - last_flush) >= 0.35 or len(joined) >= 120 or "\n" in piece:
                            await self.event_bus.send_agent_thought(
                                agent_id, joined.strip()[-320:], kind="thought"
                            )
                            last_flush = now
                    if buffer:
                        await self.event_bus.send_agent_thought(
                            agent_id, "".join(buffer).strip()[-320:], kind="thought"
                        )
                except Exception:
                    pass

            tasks.append(asyncio.create_task(_pump_thoughts()))

        tool_calls_iter = getattr(result, "tool_calls", None)
        if tool_calls_iter is not None and hasattr(tool_calls_iter, "__aiter__"):
            async def _pump_tools() -> None:
                try:
                    async for call in tool_calls_iter:
                        name = getattr(call, "name", str(call))
                        await self.event_bus.send_agent_thought(
                            agent_id, f"🔧 Executando ferramenta: `{name}`", kind="tool_call"
                        )
                except Exception:
                    pass

            tasks.append(asyncio.create_task(_pump_tools()))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _invoke_via_agy_cli(
        self, agent_id: str, system_instruction: str, full_prompt: str
    ) -> str:
        """Invoke the local `agy` CLI in non-interactive stream-json mode with live thought streaming."""
        agy_bin = shutil.which("agy")
        if not agy_bin:
            raise RuntimeError("Binário `agy` não encontrado no PATH.")

        combined_prompt = (
            f"=== INSTRUÇÕES DO SISTEMA (AGENTE {agent_id.upper()}) ===\n"
            f"{system_instruction}\n\n"
            f"=== TAREFA ATUAL ===\n"
            f"{full_prompt}"
        )

        work_dir = self._current_work_dir()
        proc = await asyncio.create_subprocess_exec(
            agy_bin,
            "--output-format",
            "stream-json",
            "--disable-slash-commands",
            f"--print={combined_prompt}",
            cwd=str(work_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        final_response = ""
        text_chunks: List[str] = []
        stderr_lines: List[str] = []
        error_text = ""

        async def _read_stderr() -> None:
            if not proc.stderr:
                return
            while True:
                line = await proc.stderr.readline()
                if not line:
                    break
                decoded = line.decode("utf-8", errors="replace").strip()
                if decoded:
                    stderr_lines.append(decoded)
                    if is_resource_exhausted_error(decoded):
                        logging.getLogger().warning(decoded)

        stderr_task = asyncio.create_task(_read_stderr())

        if proc.stdout:
            while True:
                raw_line = await proc.stdout.readline()
                if not raw_line:
                    break
                line_str = raw_line.decode("utf-8", errors="replace").strip()
                if not line_str:
                    continue
                try:
                    ev = json.loads(line_str)
                except json.JSONDecodeError:
                    if is_resource_exhausted_error(line_str):
                        logging.getLogger().warning(line_str)
                    continue

                ev_type = ev.get("event")
                if ev_type == "step_update":
                    su = ev.get("step_update") or {}
                    step_type = su.get("step_type", "")
                    delta = su.get("text_delta") or ""
                    thought_delta = su.get("thinking_delta") or su.get("thought_delta") or ""
                    if thought_delta:
                        await self.event_bus.send_agent_thought(
                            agent_id, thought_delta.strip()[:300], kind="thought"
                        )
                    elif step_type and step_type not in ("user_input", "agent_response"):
                        await self.event_bus.send_agent_thought(
                            agent_id, f"🔧 agy CLI: `{step_type}`", kind="tool_call"
                        )
                    if delta:
                        text_chunks.append(delta)
                elif ev_type == "result":
                    res = ev.get("result") or {}
                    status = str(res.get("status") or "").upper()
                    if res.get("response"):
                        final_response = str(res["response"])
                    if status and status != "SUCCESS":
                        error_text = str(res.get("error") or res.get("message") or status)
                elif ev_type == "error":
                    error_text = str(ev.get("error") or ev.get("message") or line_str)

        await proc.wait()
        await stderr_task

        if error_text:
            raise RuntimeError(error_text)
        if proc.returncode != 0:
            err_msg = "\n".join(stderr_lines[-5:]) or f"agy CLI retornou código {proc.returncode}"
            raise RuntimeError(err_msg)

        return (final_response or "".join(text_chunks)).strip()

    async def _invoke_via_ollama(
        self, agent_id: str, system_instruction: str, full_prompt: str
    ) -> str:
        """Invoke local Ollama (/api/chat with stream=True), streaming thinking tokens live."""
        models = await asyncio.to_thread(self.get_ollama_models)
        if not models:
            raise RuntimeError(f"Ollama indisponível ou sem modelos em {self.ollama_url}.")
        model = self.ollama_model if self.ollama_model in models else models[0]
        await self.event_bus.send_agent_thought(
            agent_id, f"🦙 Consultando modelo local Ollama `{model}`...", kind="tool_call"
        )

        loop = asyncio.get_running_loop()
        payload = json.dumps(
            {
                "model": model,
                "stream": True,
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": full_prompt},
                ],
            }
        ).encode("utf-8")

        def _stream_sync() -> str:
            req = urllib.request.Request(
                f"{self.ollama_url}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            content_parts: List[str] = []
            thought_parts: List[str] = []
            last_push = 0.0
            with urllib.request.urlopen(req, timeout=300) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    msg = chunk.get("message") or {}
                    thinking = msg.get("thinking") or ""
                    if thinking:
                        thought_parts.append(thinking)
                        now = loop.time()
                        joined = "".join(thought_parts).strip()
                        if (now - last_push) >= 0.4 or "\n" in thinking:
                            asyncio.run_coroutine_threadsafe(
                                self.event_bus.send_agent_thought(
                                    agent_id, joined[-320:], kind="thought"
                                ),
                                loop,
                            )
                            last_push = now
                    text = msg.get("content") or ""
                    if text:
                        content_parts.append(text)
                    if chunk.get("done"):
                        break
            return "".join(content_parts).strip()

        return await asyncio.to_thread(_stream_sync)

    async def _invoke_agent_once(self, agent_id: str, prompt: str) -> str:
        """Execute a single prompt against the active provider (sdk, agy CLI, or Ollama local)."""
        system_instruction = self._build_system_instruction(agent_id)
        full_prompt = f"{prompt}\n\nResponda em português (pt-BR) de forma objetiva e estruturada."

        if self.provider == "agy":
            return await self._invoke_via_agy_cli(agent_id, system_instruction, full_prompt)

        if self.provider == "ollama":
            return await self._invoke_via_ollama(agent_id, system_instruction, full_prompt)

        agent = self._build_sdk_agent(agent_id, system_instruction)
        if agent is None:
            raise RuntimeError("Antigravity SDK não disponível.")

        if hasattr(agent, "__aenter__") and callable(getattr(agent, "chat", None)):
            async with agent as session:
                result = session.chat(full_prompt)
                if inspect.isawaitable(result):
                    result = await result
                telemetry_task = asyncio.create_task(
                    self._stream_response_telemetry(agent_id, result)
                )
                try:
                    text = await self._extract_response_text(result)
                finally:
                    if not telemetry_task.done():
                        telemetry_task.cancel()
                        await asyncio.gather(telemetry_task, return_exceptions=True)
                return text

        for method_name in ("chat", "run_async", "arun", "run", "generate", "ask"):
            method = getattr(agent, method_name, None)
            if callable(method):
                result = method(full_prompt)
                if inspect.isawaitable(result):
                    result = await result
                return await self._extract_response_text(result)

        raise RuntimeError(
            f"Objeto Agent do google-antigravity não expõe método de execução compatível ({type(agent).__name__})."
        )

    async def _trigger_coffee_break_notice(
        self,
        agent_id: str,
        raw_error: str,
        pause_seconds: Optional[int],
        is_exact: bool = True,
        human_duration: str = "",
        attempt: int = 1,
        max_retries: int = 3,
    ) -> None:
        if self.event_bus.coffee_break and self.event_bus.coffee_break.get("active"):
            return
        resume_iso = (
            (datetime.now(timezone.utc) + timedelta(seconds=pause_seconds)).isoformat()
            if (is_exact and pause_seconds is not None)
            else None
        )
        clipped_err = str(raw_error).strip()[:500]
        if is_exact and pause_seconds is not None:
            pause_text = f"uma pausa exata de **{human_duration or _format_duration_pt(pause_seconds)}**"
        else:
            pause_text = (
                "uma pausa na **Cafeteria** *(o Antigravity não informou o horário exato de liberação; "
                "nova verificação automática será tentada em breve)*"
            )
        friendly_msg = (
            f"### ☕ Limite de tokens / cota exaurido (`RESOURCE_EXHAUSTED`)\n\n"
            f"O agente **`{agent_id}`** atingiu o limite de requisições/gastos do Antigravity.\n\n"
            f"> **Retorno do Antigravity:** `{clipped_err}`\n\n"
            f"Toda a equipe foi para a **Cafeteria** para {pause_text} "
            f"(tentativa {attempt}/{max_retries})."
        )
        await self.event_bus.start_coffee_break(
            pause_seconds=pause_seconds if is_exact else None,
            resume_at=resume_iso,
            raw_error=clipped_err,
            message=friendly_msg,
            agent_id=agent_id,
            is_exact=is_exact,
        )

    async def _invoke_agent(self, agent_id: str, prompt: str, max_retries: int = 3) -> str:
        """Run a prompt with 5-min rate-limit pacing + automatic Cafeteria coffee-break pause on RESOURCE_EXHAUSTED."""
        loop = asyncio.get_running_loop()
        root_logger = logging.getLogger()

        for attempt in range(max_retries + 1):
            await self._pace_agent_request(agent_id)
            log_triggered_pause = False

            def _on_sdk_rate_limit_log(log_msg: str) -> None:
                nonlocal log_triggered_pause
                if log_triggered_pause:
                    return
                log_triggered_pause = True
                pause_s, is_exact, human_dur = extract_retry_info(log_msg)
                asyncio.create_task(
                    self._trigger_coffee_break_notice(
                        agent_id=agent_id,
                        raw_error=log_msg,
                        pause_seconds=pause_s,
                        is_exact=is_exact,
                        human_duration=human_dur,
                        attempt=attempt + 1,
                        max_retries=max_retries,
                    )
                )

            handler = _AntigravityRateLimitLogHandler(loop, _on_sdk_rate_limit_log)
            root_logger.addHandler(handler)
            try:
                response_text = await self._invoke_agent_once(agent_id, prompt)
                if is_resource_exhausted_error(response_text) or (
                    handler.triggered_error and not response_text.strip()
                ):
                    raise RuntimeError(handler.triggered_error or response_text)
                if self.event_bus.coffee_break and self.event_bus.coffee_break.get("active"):
                    await self.event_bus.end_coffee_break(
                        "☕ Pausa na Cafeteria concluída! A equipe voltou às mesas."
                    )
                return response_text
            except Exception as exc:
                raw_err = handler.triggered_error or str(exc)
                if (
                    not (is_resource_exhausted_error(exc) or handler.triggered_error)
                    or attempt >= max_retries
                ):
                    if self.event_bus.coffee_break and self.event_bus.coffee_break.get("active"):
                        await self.event_bus.end_coffee_break()
                    raise

                pause_seconds, is_exact, human_dur = extract_retry_info(raw_err)
                await self._trigger_coffee_break_notice(
                    agent_id=agent_id,
                    raw_error=raw_err,
                    pause_seconds=pause_seconds,
                    is_exact=is_exact,
                    human_duration=human_dur,
                    attempt=attempt + 1,
                    max_retries=max_retries,
                )
                # Se o provedor informou o tempo exato, respeita-o; caso contrário usa backoff progressivo (30s, 60s, 120s)
                sleep_seconds = pause_seconds if (is_exact and pause_seconds is not None) else (30 * (2 ** attempt))
                try:
                    await asyncio.sleep(sleep_seconds)
                finally:
                    await self.event_bus.end_coffee_break(
                        "☕ Pausa na Cafeteria concluída! A equipe está voltando às mesas para retomar o trabalho."
                    )
            finally:
                root_logger.removeHandler(handler)

        raise RuntimeError("Falha ao invocar agente após tentativas de pausa.")

    def run_reference_checker(self, bibtex_content: str) -> Tuple[bool, str]:
        """Run scripts/reference_checker.py against a temporary .bib file as a real validation gate."""
        if not bibtex_content.strip():
            return True, "Nenhuma referência BibTeX fornecida para validação."
        if not self.reference_checker_path.exists():
            return True, "Script reference_checker.py não encontrado no repositório."

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".bib", encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(bibtex_content)
            tmp_path = Path(tmp.name)

        try:
            proc = subprocess.run(
                [sys.executable, str(self.reference_checker_path), str(tmp_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=25,
                check=False,
            )
            output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
            return proc.returncode == 0, output.strip()
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, f"Erro/timeout ao executar reference_checker.py: {exc}"
        finally:
            tmp_path.unlink(missing_ok=True)

    @staticmethod
    def _log_decision(
        memory: Dict[str, Any],
        phase: str,
        notes: str,
        status: str = "COMPLETED",
    ) -> None:
        memory.setdefault("decision_log", []).append(
            {
                "timestamp": _utc_now(),
                "phase": phase,
                "status": status,
                "notes": notes[:500],
            }
        )

    async def _handoff_and_run(
        self,
        sender: str,
        specialist_id: str,
        handoff_summary: str,
        prompt: str,
        task_label: str,
        reply_to: Optional[str] = None,
    ) -> str:
        """Send a peer-to-peer or boss-to-specialist message, run the specialist, and optionally reply."""
        await self.event_bus.send_agent_message(sender, specialist_id, handoff_summary, prompt)
        await self.event_bus.set_agent_state(specialist_id, "WORKING_AT_DESK", task_label)
        try:
            response = await self._invoke_agent(specialist_id, prompt)
        finally:
            await self.event_bus.set_agent_state(specialist_id, "IDLE_AT_DESK", "")

        if reply_to:
            short_resp = response.strip().splitlines()[0][:140] if response.strip() else "Etapa concluída."
            await self.event_bus.send_agent_message(specialist_id, reply_to, short_resp, response)
        return response

    async def run_book_workflow(
        self,
        user_request: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Execute full WriterKit editorial pipeline via Antigravity SDK."""
        if not await self.verify_provider_ready():
            return None

        self.event_bus.clear_audit_timeline()
        cfg = dict(config) if isinstance(config, dict) else {}

        # Se o usuário não enviou o formulário completo do WriterKit, o Chefe pergunta tudo antes de iniciar!
        required_cfg_keys = ("bookType", "writingTone", "writingDensity", "bibliographyTypes", "templateMode")
        if not all(cfg.get(k) for k in required_cfg_keys):
            setup_reply = await self.event_bus.ask_user(
                question=(
                    "Antes de acionar a equipe, preciso confirmar os parâmetros oficiais do **WriterKit**:\n\n"
                    "1. **Tipo de obra** (Livro-texto, Manual Técnico, Tese, TCC ou Artigo)\n"
                    "2. **Tom de escrita** (Científico Rigoroso, Acadêmico, Técnico/Pragmático ou Didático)\n"
                    "3. **Template LaTeX:** você já possui um template próprio (envie o caminho/arquivos) ou deseja **criar um template do zero**?\n"
                    "4. **Idioma e Padrão bibliográfico** (ex.: `pt-BR`, `ABNT` / `IEEE`)\n"
                    "5. **Terá exemplos de código?** Qual linguagem principal?\n"
                    "6. **Tipos de bibliografia** (Livros, Artigos Científicos, Revistas, Sites)\n"
                    "7. **Densidade dos capítulos** (Muito superficial, Superficial, Denso ou Muito Denso)"
                ),
                context=f"Pedido recebido: {user_request}",
            )
            cfg["extraNotes"] = f"{cfg.get('extraNotes', '')}\nRespostas de configuração: {setup_reply}".strip()
            cfg.setdefault("templateMode", "create")

        title = str(cfg.get("bookTitle") or user_request).strip()
        if len(title) > 72:
            title = f"{title[:69]}..."

        template_mode = str(cfg.get("templateMode") or "create").strip().lower()
        extra_notes = str(cfg.get("extraNotes") or "").strip()
        memory = build_initial_memory(title, user_request, config=cfg)
        template_files: Dict[str, str] = {}
        template_local_path: Optional[str] = None
        template_info: Dict[str, Any] = {}

        # Inicializa a pasta exclusiva do livro dentro de workspace/<Nome do Livro>/ seguindo à risca a estrutura WriterKit
        project_dir = self.book_store.init_project_workspace(title)
        self._active_project_dir = project_dir

        # Stage I — Template Collection (Existing vs Create from Scratch with Preview & Approval)
        if template_mode == "existing":
            raw_uploaded = cfg.get("templateFiles")
            if isinstance(raw_uploaded, dict):
                for k, v in raw_uploaded.items():
                    if isinstance(k, str) and isinstance(v, str):
                        template_files[k.lstrip("./")] = v
            t_path = str(cfg.get("templatePath") or "").strip()
            if t_path:
                template_local_path = t_path
            if not template_files and t_path:
                template_files.update(load_template_from_local_path(t_path))
            if not template_files:
                path_reply = await self.event_bus.ask_user(
                    question=(
                        "Você indicou que **já possui um template LaTeX**.\n\n"
                        "Por favor, informe o **caminho local do arquivo ou diretório** do template "
                        "(ex.: `/home/usuario/meu-template`) para eu extrair o DNA."
                    ),
                    context="Coleta de template LaTeX existente (Fase I)",
                )
                template_local_path = path_reply.strip()
                template_files.update(load_template_from_local_path(template_local_path))

            if template_files:
                # Isola o template integralmente em templates/ e copia APENAS .cls/.sty/auxiliares de estilo em configs/
                template_info = stage_template_in_project(
                    project_dir, template_files, template_local_path=template_local_path
                )
                dna = template_info["dna"]
                memory["template_dna"] = {
                    "allowed_commands": dna["allowed_commands"],
                    "allowed_environments": dna["allowed_environments"],
                    "official_colors": dna["official_colors"],
                }
                if dna.get("listings_config"):
                    memory["latex_config"]["listings_setup"] = dna["listings_config"]
                memory["project"]["latex_template"] = (
                    f"Template importado ({len(template_files)} arquivo(s): {', '.join(sorted(template_files.keys())[:4])})"
                )
                for rule in dna.get("guidelines", []):
                    self._log_decision(memory, "Template Guidelines", rule, status="MANDATORY RULE")
            else:
                await self.event_bus.system_notice(
                    "Nenhum arquivo .tex/.cls/.sty válido encontrado no caminho informado; usando template padrão do WriterKit.",
                    level="warning",
                )
                template_files = build_default_custom_template(title, memory)
                template_info = stage_template_in_project(project_dir, template_files)

        # Persiste memory.json inicial na pasta do livro antes de acionar os agentes
        (project_dir / "memory" / "memory.json").write_text(
            json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        template_brief = self._format_template_brief(template_info, template_files, project_dir)
        project_spec_json = json.dumps(memory["project"], ensure_ascii=False, indent=2)
        await self.event_bus.set_agent_state(
            "boss", "WORKING_AT_DESK", f"Orquestrando: {title[:55]}"
        )

        try:
            # Stage I — Step 1: Setup (boss -> setup -> boss)
            setup_feedback = ""
            setup_out = ""
            for tpl_round in range(3):
                setup_prompt = (
                    f"Pedido do livro: {user_request}\n"
                    f"Observações adicionais do autor: {extra_notes or 'Nenhuma'}\n"
                    f"Modo de template: {'Template existente importado (SIGA FIELMENTE!)' if template_mode == 'existing' else 'Criar template LaTeX do zero'}\n"
                    f"Parâmetros OBRIGATÓRIOS definidos pelo autor:\n{project_spec_json}\n\n"
                    f"{template_brief}\n"
                    + (f"\nAjustes solicitados pelo autor no template:\n{setup_feedback}\n" if setup_feedback else "")
                    + (
                        "\nCrie um template LaTeX completo do zero usando delimitadores:\n"
                        "=== FILE: configs/writerkit-style.sty ===\n(...)\n"
                        "=== FILE: main.tex ===\n(...)\n"
                        if template_mode == "create"
                        else (
                            "\nConfirme o DNA do template importado já salvo em `templates/` e `configs/`. "
                            "NÃO substitua a classe do template por `book` genérico nem crie um estilo alternativo; "
                            "siga fielmente a classe, macros, cores e ambientes do template do autor."
                        )
                    )
                )
                setup_out = await self._handoff_and_run(
                    sender="boss",
                    specialist_id="setup",
                    handoff_summary=(
                        "Crie um template LaTeX do zero e configure os pilares editoriais."
                        if template_mode == "create"
                        else "Analise o template enviado, extraia o DNA e configure os pilares."
                    ),
                    prompt=setup_prompt,
                    task_label="Criando/configurando template LaTeX (writerkit-setup)",
                    reply_to="boss",
                )
                self._log_decision(memory, f"Setup (writerkit-setup · rodada {tpl_round + 1})", setup_out)

                if template_mode == "create":
                    parsed_tpl = parse_delimited_files(setup_out)
                    candidate_tpl = {
                        k: v for k, v in parsed_tpl.items() if k.endswith((".tex", ".sty", ".cls"))
                    }
                    if not candidate_tpl:
                        candidate_tpl = build_default_custom_template(title, memory)
                    template_files = candidate_tpl
                    template_info = stage_template_in_project(project_dir, template_files)
                    dna = template_info["dna"]
                    memory["template_dna"] = {
                        "allowed_commands": dna["allowed_commands"],
                        "allowed_environments": dna["allowed_environments"],
                        "official_colors": dna["official_colors"],
                    }
                    if dna.get("listings_config"):
                        memory["latex_config"]["listings_setup"] = dna["listings_config"]
                    memory["project"]["latex_template"] = "Template criado do zero pelo WriterKit"
                    template_brief = self._format_template_brief(template_info, template_files, project_dir)

                    preview_payload = {
                        "title": f"Template LaTeX criado do zero — {title}",
                        "files": [
                            {"path": k, "content": v}
                            for k, v in sorted(template_files.items())
                        ],
                        "dna": dna,
                    }
                    tpl_reply = await self.event_bus.ask_user(
                        question=(
                            "### 🎨 Template LaTeX criado do zero!\n\n"
                            "O agente de **Setup** preparou o template inicial com estilos, cores e `listings` configurados.\n\n"
                            "Clique em **👁️ Visualizar Template Criado** abaixo para inspecionar os arquivos (`main.tex` e `.sty`) "
                            "e confirme se você **aceita** ou deseja **solicitar ajustes**."
                        ),
                        context=f"Arquivos gerados: {', '.join(sorted(template_files.keys()))}",
                        template_preview=preview_payload,
                    )
                    self._log_decision(
                        memory,
                        "Template Approval Gate",
                        f"Resposta do autor sobre o template: {tpl_reply}",
                        status="REJECTED" if _is_template_rejected(tpl_reply) else "APPROVED",
                    )
                    if not _is_template_rejected(tpl_reply) or tpl_round >= 2:
                        break
                    setup_feedback = tpl_reply
                else:
                    break

            # Stage I — Step 2: Planning (respeitando exatamente o número de capítulos pedido pelo autor!)
            requested_chapters = _extract_requested_chapters(cfg, user_request, extra_notes)
            chapter_req_line = (
                f"QUANTIDADE OBRIGATÓRIA DE CAPÍTULOS: exatamente **{requested_chapters} capítulos** (do Capítulo 1 ao Capítulo {requested_chapters})."
                if requested_chapters
                else "Defina a quantidade ideal de capítulos conforme o escopo e a densidade da obra (sem limitar artificialmente a 3)."
            )

            plan_out = await self._handoff_and_run(
                sender="boss",
                specialist_id="planning",
                handoff_summary=(
                    f"Elabore a ementa completa (TOC) com {requested_chapters} capítulos."
                    if requested_chapters
                    else "Elabore a ementa completa (TOC) respeitando escopo, densidade e bibliografia."
                ),
                prompt=(
                    f"Pedido do livro: {user_request}\n"
                    f"Observações do autor: {extra_notes or 'Nenhuma'}\n"
                    f"{chapter_req_line}\n"
                    f"Parâmetros do projeto (`memory.json`):\n{project_spec_json}\n"
                    f"Pilares do Setup:\n{setup_out[:1500]}\n\n"
                    "Elabore uma ementa clara e completa em Markdown respeitando EXATAMENTE a quantidade de capítulos "
                    "solicitada pelo autor (título de cada capítulo, objetivos de aprendizagem, seções, "
                    "densidade compatível com `writing_density` e referências restritas a `bibliography_types`)."
                ),
                task_label="Planejando ementa do livro (writerkit-planning)",
                reply_to="boss",
            )
            self._log_decision(memory, "Planning (writerkit-planning)", plan_out)

            # Stage I — Step 3: Mandatory User Approval Gate WITH FULL DIALOGUE SUPPORT & INTEGRAL DISPLAY
            # O Chefe exibe a ementa INTEGRALMENTE (sem truncar!) e oferece modal de inspeção completo.
            user_approval = ""
            gate_intro = (
                f"A ementa completa para **{title}** foi elaborada pelo Planejamento:\n\n"
                f"{plan_out}\n\n"
                "**Você aprova esta ementa para iniciarmos a produção, tem alguma pergunta ou deseja algum ajuste?**"
            )
            while True:
                reply = await self.event_bus.ask_user(
                    question=gate_intro,
                    context="Portão de Aprovação Obrigatório — inspecione integralmente, pergunte, peça ajustes ou aprove.",
                    inspection={
                        "title": f"📑 Ementário Completo — {title}",
                        "kind": "syllabus",
                        "markdown": plan_out,
                    },
                )
                intent = _classify_gate_reply(reply)

                if intent == "APPROVED":
                    user_approval = reply
                    self._log_decision(
                        memory,
                        "User Approval Gate",
                        f"Aprovação explícita do usuário: {user_approval}",
                        status="APPROVED",
                    )
                    break

                if intent == "QUESTION":
                    self._log_decision(
                        memory,
                        "User Approval Dialogue",
                        f"Pergunta do autor antes da aprovação: {reply}",
                        status="DIALOGUE",
                    )
                    await self.event_bus.set_agent_state(
                        "boss", "WORKING_AT_DESK", "Respondendo dúvida do autor sobre a ementa"
                    )
                    boss_answer = await self._invoke_agent(
                        "init",
                        (
                            f"Você é o Editor-Chefe da editora WriterKit dialogando com o autor ANTES da aprovação da ementa.\n"
                            f"Pedido original: {user_request}\n"
                            f"Parâmetros do livro:\n{project_spec_json}\n"
                            f"Ementa atual:\n{plan_out[:2500]}\n\n"
                            f"Pergunta do autor: {reply}\n\n"
                            "Responda de forma clara, prestativa e direta em Markdown, sem iniciar a produção ainda."
                        ),
                    )
                    await self.event_bus.set_agent_state("boss", "IDLE_AT_DESK", "")
                    gate_intro = (
                        f"{boss_answer}\n\n"
                        "---\n"
                        "**Você aprova seguir com a ementa, tem outra pergunta ou deseja ajustar algo?**"
                    )
                    continue

                # intent == "REVISION": atualiza número de capítulos se mencionado e pede ao Planejamento revisar
                updated_count = _extract_requested_chapters(cfg, reply, "")
                if updated_count:
                    requested_chapters = updated_count
                    chapter_req_line = (
                        f"QUANTIDADE OBRIGATÓRIA DE CAPÍTULOS: exatamente **{requested_chapters} capítulos** "
                        f"(do Capítulo 1 ao Capítulo {requested_chapters})."
                    )
                self._log_decision(
                    memory,
                    "User Approval Revision Request",
                    f"Ajuste solicitado na ementa: {reply}",
                    status="REVISION_REQUESTED",
                )
                plan_out = await self._handoff_and_run(
                    sender="boss",
                    specialist_id="planning",
                    handoff_summary="O autor solicitou ajustes na ementa. Atualize o plano!",
                    prompt=(
                        f"Ementa anterior:\n{plan_out[:2500]}\n\n"
                        f"Solicitação de ajuste do autor: {reply}\n"
                        f"{chapter_req_line}\n"
                        f"Parâmetros do projeto:\n{project_spec_json}\n\n"
                        "Reescreva a ementa completa em Markdown incorporando integralmente o pedido do autor."
                    ),
                    task_label="Ajustando ementa conforme pedido do autor (writerkit-planning)",
                    reply_to="boss",
                )
                self._log_decision(memory, "Planning Revision (writerkit-planning)", plan_out)
                gate_intro = (
                    f"### ✏️ Ementa atualizada conforme sua solicitação!\n\n"
                    f"{plan_out}\n\n"
                    "**Agora você aprova esta ementa, tem alguma pergunta ou deseja outro ajuste?**"
                )

            # Stage II — Peer-to-peer collaborative pipeline respeitando TODOS os capítulos da ementa aprovada:
            effective_chapters = requested_chapters or max(
                3, len(re.findall(r"(?:^|\n)\s*(?:#{1,3}\s*)?(?:Cap[ií]tulo|Chapter)\s+\d+", plan_out, re.IGNORECASE))
            )
            file_delimiters_example = "\n".join(
                f"=== FILE: chapters/cap{i:02d}.tex ===\n(conteúdo LaTeX do capítulo {i})"
                for i in range(1, effective_chapters + 1)
            )

            # Registra plano de capítulos no memory.json (WRITE_CHAPTER_PLAN)
            planned_titles = re.findall(
                r"(?:^|\n)\s*(?:#{1,3}\s*)?(?:Cap[ií]tulo|Chapter)\s+\d+[:.\-\s]+([^\n]+)",
                plan_out,
                re.IGNORECASE,
            )
            memory["chapters"] = [
                {
                    "number": i,
                    "title": (planned_titles[i - 1].strip("*# ") if i - 1 < len(planned_titles) else f"Capítulo {i}"),
                    "status": "Planned",
                    "validation": "Pending",
                }
                for i in range(1, effective_chapters + 1)
            ]
            (project_dir / "memory" / "memory.json").write_text(
                json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            draft_before = self._snapshot_project_mtimes(project_dir)
            draft_out = await self._handoff_and_run(
                sender="boss",
                specialist_id="drafting",
                handoff_summary=f"Ementa aprovada! Redija todos os {effective_chapters} capítulos em LaTeX.",
                prompt=(
                    f"Parâmetros do projeto (`memory.json`):\n{project_spec_json}\n\n"
                    f"{template_brief}\n\n"
                    f"Ementa aprovada ({effective_chapters} capítulos):\n{plan_out}\n"
                    f"Observação do usuário: {user_approval}\n\n"
                    f"REGRAS OBRIGATÓRIAS DE REDAÇÃO (writerkit-drafting):\n"
                    f"1. Redija TODOS os {effective_chapters} capítulos seguindo FIELMENTE o estilo e os ambientes do template do autor "
                    "(ex.: `\\begin{summary}`, `\\begin{definition}`, `\\begin{remark}`, `\\begin{example}` se existirem no template).\n"
                    "2. NUNCA coloque `\\documentclass`, `\\begin{document}` ou `\\end{document}` nos capítulos — apenas `\\chapter{...}`, `\\label{...}`, `\\section{...}` e o conteúdo.\n"
                    "3. Use placeholders `\\INPUTCODE{id}` (se `code_language` != 'Nenhum') e `\\INPUTIMG{id}` para diagramas TikZ/figuras.\n"
                    "4. Cite APENAS fontes compatíveis com `bibliography_types` usando `\\cite{chave}`.\n"
                    "5. Use os delimitadores exatos abaixo (ou grave diretamente em `chapters/`):\n"
                    f"{file_delimiters_example}"
                ),
                task_label=f"Redigindo {effective_chapters} capítulos em LaTeX (writerkit-drafting)",
            )
            self._log_decision(memory, "Drafting (writerkit-drafting)", f"Rascunhos dos {effective_chapters} capítulos gerados.")
            drafted_chapters, _ = self._sync_chapters_after_agent(
                project_dir, draft_before, draft_out, {}, "", title
            )
            draft_combined = "\n\n".join(
                f"=== FILE: {k} ===\n{v}" for k, v in sorted(drafted_chapters.items())
            ) or draft_out

            # Extrai todos os placeholders \INPUTCODE{id} para o agente writerkit-code implementar 100% deles
            code_placeholders = sorted(set(re.findall(r"\\INPUTCODE\{([^}]+)\}", draft_combined)))
            code_lang = memory["project"]["code_language"]
            code_out = await self._handoff_and_run(
                sender="drafting",
                specialist_id="code",
                handoff_summary=(
                    f"Rascunhos prontos! Crie exemplos em {code_lang}."
                    if code_lang != "Nenhum"
                    else "Rascunhos prontos! Livro sem código — valide ausência de listagens."
                ),
                prompt=(
                    f"Linguagem principal definida pelo autor: {code_lang}\n"
                    f"Configuração literate obrigatória: `{memory['latex_config']['listings_literate']}`\n"
                    f"{template_brief}\n\n"
                    + (
                        f"Placeholders `\\INPUTCODE{{id}}` encontrados nos capítulos que DEVEM ser implementados:\n"
                        + "\n".join(f"- `{pid}`" for pid in code_placeholders)
                        + "\n\n"
                        if code_placeholders
                        else ""
                    )
                    + f"Rascunho dos capítulos:\n{draft_combined[:6000]}\n\n"
                    + (
                        f"Desenvolva exemplos de código limpos, funcionais e comentados em **{code_lang}** para TODOS os "
                        "placeholders acima, compatíveis com o ambiente de código do template (`coding`/`lstlisting`) e o mapeamento `literate`. "
                        "Se possível, salve os scripts em `codes/` ou use `=== FILE: codes/nome.py ===`."
                        if code_lang != "Nenhum"
                        else "O autor escolheu NÃO incluir exemplos de código. Confirme que não há blocos de código e retorne apenas observações de formatação."
                    )
                ),
                task_label=f"Desenvolvendo código ({code_lang}) (writerkit-code)",
            )
            self._log_decision(memory, "Code Development (writerkit-code)", f"Etapa de código ({code_lang}) concluída.")
            # Persiste arquivos codes/* gerados em texto pelo agente writerkit-code
            for rel_code, code_body in parse_delimited_files(code_out).items():
                if rel_code.startswith("codes/"):
                    dest_code = project_dir / rel_code
                    dest_code.parent.mkdir(parents=True, exist_ok=True)
                    dest_code.write_text(code_body + "\n", encoding="utf-8")

            integration_before = self._snapshot_project_mtimes(project_dir)
            integrated_out = await self._handoff_and_run(
                sender="code",
                specialist_id="integration",
                handoff_summary=f"Códigos prontos! Integre todos os {effective_chapters} capítulos e BibTeX.",
                prompt=(
                    f"{template_brief}\n\n"
                    f"REGRAS OBRIGATÓRIAS DE INTEGRAÇÃO (writerkit-integration):\n"
                    f"1. Integre rascunhos e códigos em TODOS os {effective_chapters} arquivos LaTeX prontos para compilação.\n"
                    "2. SUBSTITUA 100% dos placeholders `\\INPUTCODE{...}` por blocos reais de código (`\\begin{lstlisting}...\\end{lstlisting}` ou ambiente de código do template) "
                    "e 100% dos `\\INPUTIMG{...}` por figuras com `\\begin{tikzpicture}...\\end{tikzpicture}` — NÃO PODE SOBRAR NENHUM `\\INPUTCODE` OU `\\INPUTIMG`!\n"
                    "3. SIGA FIELMENTE o template do autor usando seus ambientes pedagógicos (`summary`, `definition`, `remark`, `example`, etc. conforme definido no template).\n"
                    "4. NUNCA inclua `\\documentclass`, `\\begin{document}` ou `\\end{document}` nos capítulos.\n"
                    "5. Crie `references.bib` APENAS com obras/artigos REAIS e verificáveis (autor real, título real, ano real, DOI ou URL oficial) compatíveis com `bibliography_types` "
                    f"({', '.join(memory['project']['bibliography_types'])}). NUNCA invente chaves fictícias.\n\n"
                    f"RASCUNHO:\n{draft_combined[:8000]}\n\n"
                    f"CÓDIGOS:\n{code_out[:5000]}\n\n"
                    "FORMATO OBRIGATÓRIO DE SAÍDA (ou grave diretamente em `chapters/` e `references.bib`):\n"
                    f"{file_delimiters_example}\n"
                    "=== FILE: references.bib ===\n(entradas BibTeX reais com autor/título/ano e DOI/URL válidos)"
                ),
                task_label=f"Integrando {effective_chapters} capítulos e TikZ (writerkit-integration)",
            )
            self._log_decision(memory, "Integration (writerkit-integration)", "Capítulos e código integrados.")

            current_chapters, current_bib = self._sync_chapters_after_agent(
                project_dir,
                integration_before,
                integrated_out,
                drafted_chapters,
                "",
                title,
            )
            if not current_chapters:
                current_chapters = split_latex_chapters(draft_out, title)
                for rel_chap, chap_body in current_chapters.items():
                    chap_path = project_dir / rel_chap
                    chap_path.parent.mkdir(parents=True, exist_ok=True)
                    chap_path.write_text(chap_body, encoding="utf-8")

            review_manuscript_preview = "\n\n".join(
                f"=== FILE: {k} ===\n{v}" for k, v in sorted(current_chapters.items())
            )
            review_out = await self._handoff_and_run(
                sender="integration",
                specialist_id="review",
                handoff_summary="Manuscrito integrado pronto para revisão pelo checklist.",
                prompt=(
                    f"{template_brief}\n\n"
                    f"Revise o manuscrito integrado aplicando rigorosamente todos os 5 blocos do "
                    f"checklist oficial (Precisão Técnica, Consistência, Legibilidade, Completude e Referências) "
                    f"E a aderência fiel ao template do autor:\n\n"
                    f"{review_manuscript_preview[:7000]}"
                ),
                task_label="Revisando com checklist oficial (writerkit-review)",
            )
            self._log_decision(memory, "Review (writerkit-review)", review_out)

            # Self-Correction Loop: Validation <-> Revision (up to MAX_AUTO_CORRECTIONS = 3 cycles)
            ref_ok = True
            latex_ok = True
            latex_issues: List[str] = []
            ref_report = ""
            validation_passed = False
            correction_cycle = 0
            validation_sender = "review"
            validation_handoff = "Revisão concluída! Valide sintaxe LaTeX, template e referências."

            for attempt in range(MAX_AUTO_CORRECTIONS + 1):
                await self.event_bus.send_agent_thought(
                    "validation",
                    f"🔍 Rodando validação estrutural LaTeX, aderência ao template e reference_checker.py (verificação {attempt + 1}/{MAX_AUTO_CORRECTIONS + 1})...",
                    kind="tool_call",
                )
                latex_ok, latex_issues = validate_latex_structure(
                    current_chapters,
                    template_info=template_info,
                    bib_content=current_bib,
                    memory=memory,
                )
                ref_ok, ref_report = await asyncio.to_thread(self.run_reference_checker, current_bib)

                gate_summary = (
                    f"- Estrutura LaTeX, Placeholders e Aderência ao Template: {'APROVADO' if latex_ok else 'FALHOU'}\n"
                    + (
                        "  Problemas:\n  * " + "\n  * ".join(latex_issues) + "\n"
                        if latex_issues
                        else ""
                    )
                    + f"- Reference Checker (scripts/reference_checker.py): {'APROVADO' if ref_ok else 'FALHOU'}\n"
                    + f"  Saída:\n{ref_report[:1200]}"
                )
                self._log_decision(
                    memory,
                    f"Validation Gates (ciclo {attempt})",
                    gate_summary,
                    status="PASSED" if (latex_ok and ref_ok) else "FAILED",
                )

                atomic_plan_deterministic = build_atomic_correction_plan(latex_issues, ref_report)
                validation_out = await self._handoff_and_run(
                    sender=validation_sender,
                    specialist_id="validation",
                    handoff_summary=validation_handoff,
                    prompt=(
                        f"{template_brief}\n\n"
                        f"Verificação #{attempt + 1} (limite de auto-correção: {MAX_AUTO_CORRECTIONS}).\n"
                        f"Resultados REAIS dos portões determinísticos:\n{gate_summary}\n\n"
                        f"Itens atômicos detectados automaticamente:\n{atomic_plan_deterministic}\n\n"
                        f"Parecer da revisão:\n{review_out[:1600]}\n\n"
                        "INSTRUÇÃO OBRIGATÓRIA:\n"
                        "- Comece sua resposta com `STATUS: PASSED` se TODOS os portões determinísticos estiverem APROVADOS.\n"
                        "- Caso contrário, comece com `STATUS: FAILED` e elabore um **PLANO_ATOMICO_DE_CORRECAO** direto e pontual, "
                        "numerado (`FIX-01`, `FIX-02`, ...), onde CADA item especifique exatamente: "
                        "`Arquivo | Erro exato | Ação atômica única` para o agente de Refinamento executar item por item sem ambiguidade."
                    ),
                    task_label=f"Validando LaTeX, template e referências (ciclo {attempt + 1})",
                )

                llm_failed = "STATUS: FAILED" in validation_out.upper()
                validation_passed = latex_ok and ref_ok and not llm_failed

                self._log_decision(
                    memory,
                    f"Validation (writerkit-validation · ciclo {attempt + 1})",
                    validation_out,
                    status="PASSED" if validation_passed else "FAILED",
                )

                if validation_passed:
                    await self.event_bus.send_agent_thought(
                        "validation",
                        "✅ Validação 100% aprovada (LaTeX + Template + Referências)! Encaminhando para Publicação.",
                        kind="thought",
                    )
                    break

                if correction_cycle >= MAX_AUTO_CORRECTIONS:
                    await self.event_bus.system_notice(
                        f"⚠️ Limite máximo de auto-correções atingido ({MAX_AUTO_CORRECTIONS}/{MAX_AUTO_CORRECTIONS}). "
                        f"Pendências restantes registradas no memory.json: {'; '.join(latex_issues[:3]) or 'verifique o Reference Checker'}.",
                        level="warning",
                    )
                    self._log_decision(
                        memory,
                        "Auto-Correction Loop",
                        f"Limite de {MAX_AUTO_CORRECTIONS} ciclos de auto-correção atingido com pendências.",
                        status="MAX_RETRIES_REACHED",
                    )
                    break

                correction_cycle += 1
                await self.event_bus.system_notice(
                    f"🔄 Loop de auto-correção: ciclo {correction_cycle}/{MAX_AUTO_CORRECTIONS} (Validação → Refinamento → Validação).",
                    level="info",
                )
                await self.event_bus.send_agent_thought(
                    "revision",
                    f"🛠️ Aplicando auto-correção #{correction_cycle}/{MAX_AUTO_CORRECTIONS}...",
                    kind="thought",
                )

                # Monta delimitadores dinâmicos para TODOS os capítulos reais (não apenas cap01..cap03!)
                all_chap_keys = sorted(current_chapters.keys())
                dynamic_delimiters = "\n".join(
                    f"=== FILE: {k} ===\n(LaTeX corrigido e completo de {k})" for k in all_chap_keys
                )
                full_manuscript_for_revision = "\n\n".join(
                    f"=== FILE: {k} ===\n{current_chapters[k]}" for k in all_chap_keys
                )

                revision_before = self._snapshot_project_mtimes(project_dir)
                revision_out = await self._handoff_and_run(
                    sender="validation",
                    specialist_id="revision",
                    handoff_summary=f"Plano atômico de correção ({correction_cycle}/{MAX_AUTO_CORRECTIONS}): execute cada FIX-XX pontualmente.",
                    prompt=(
                        f"EXECUÇÃO ATÔMICA DE CORREÇÕES — CICLO {correction_cycle} DE {MAX_AUTO_CORRECTIONS}.\n"
                        f"{template_brief}\n\n"
                        f"=== PLANO ATÔMICO DETERMINÍSTICO (EXECUTE CADA FIX-XX NA ORDEM) ===\n{atomic_plan_deterministic}\n\n"
                        f"=== PLANO ATÔMICO DO VALIDADOR ===\n{validation_out[:2400]}\n\n"
                        "REGRAS DE EXECUÇÃO ATÔMICA:\n"
                        "1. Execute CADA item `FIX-01`, `FIX-02`, ... de forma pontual, direta e completa — não pule nenhum item.\n"
                        "2. Remova TODOS os placeholders `\\INPUTCODE{...}` e `\\INPUTIMG{...}`.\n"
                        "3. Remova qualquer `\\documentclass`, `\\begin{document}` ou `\\end{document}` de dentro de `chapters/*.tex`.\n"
                        "4. Utilize os ambientes pedagógicos do template do autor e substitua referências que falharam no Reference Checker.\n\n"
                        f"CAPÍTULOS ATUAIS:\n{full_manuscript_for_revision[:14000]}\n\n"
                        f"REFERENCES.BIB ATUAL:\n```bibtex\n{current_bib[:4000]}\n```\n\n"
                        "RETORNE TODOS OS ARQUIVOS CORRIGIDOS (ou grave diretamente no disco) usando EXATAMENTE estes delimitadores:\n"
                        f"{dynamic_delimiters}\n"
                        "=== FILE: references.bib ===\n(BibTeX corrigido e verificável)"
                    ),
                    task_label=f"Executando plano atômico {correction_cycle}/{MAX_AUTO_CORRECTIONS} (writerkit-revision)",
                )
                self._log_decision(
                    memory,
                    f"Auto-Correction Revision (ciclo {correction_cycle}/{MAX_AUTO_CORRECTIONS})",
                    "Correções aplicadas automaticamente para revalidação.",
                )

                # Sincroniza corretamente: se o agente editou arquivos no disco (SDK/agy), lê do disco;
                # se respondeu em texto (Ollama), extrai do texto e SOBRESCREVE no disco!
                current_chapters, current_bib = self._sync_chapters_after_agent(
                    project_dir,
                    revision_before,
                    revision_out,
                    current_chapters,
                    current_bib,
                    title,
                )

                validation_sender = "revision"
                validation_handoff = f"Correções do ciclo {correction_cycle}/{MAX_AUTO_CORRECTIONS} aplicadas! Revalide."

            pub_sender = "validation" if validation_passed or correction_cycle == 0 else "revision"
            pub_out = await self._handoff_and_run(
                sender=pub_sender,
                specialist_id="publication",
                handoff_summary=(
                    "Validação 100% aprovada! Finalize e empacote o livro."
                    if validation_passed
                    else "Limite de correções atingido. Empacote o manuscrito indicando as pendências."
                ),
                prompt=(
                    f"{template_brief}\n\n"
                    f"Finalize a publicação do livro '{title}' (status da validação: {'APROVADO' if validation_passed else 'COM PENDÊNCIAS'}) "
                    "e produza um resumo editorial conciso (2 a 4 linhas) descrevendo os capítulos entregues. "
                    "NÃO escreva logs, relatórios ou Markdown dentro de `main.tex`."
                ),
                task_label="Empacotando livro LaTeX e PDF (writerkit-publication)",
            )
            self._log_decision(memory, "Publication (writerkit-publication)", pub_out)

            # Leitura final do disco para garantir que todos os capítulos reais sejam empacotados
            final_disk_chapters = self._read_project_chapters_from_disk(project_dir)
            chapters_dict = final_disk_chapters or current_chapters
            final_disk_bib = self._read_project_bib_from_disk(project_dir)
            final_bib = (
                final_disk_bib
                or current_bib
                or (
                    "@online{writerkit_docs,\n"
                    f"  title = {{{title}}},\n"
                    "  author = {WriterKit Editorial},\n"
                    "  year = {2026},\n"
                    "  url = {https://github.com/ricardosekeff/writerkit-antigravity}\n"
                    "}\n"
                )
            )

            memory["project"]["status"] = (
                "Concluído (na mesa do Chefe)"
                if validation_passed
                else "Concluído com pendências de validação (revisão manual recomendada)"
            )
            existing_titles_by_num = {
                int(c.get("number")): c.get("title")
                for c in memory.get("chapters", [])
                if isinstance(c, dict) and str(c.get("number", "")).isdigit()
            }
            memory["chapters"] = [
                {
                    "number": idx + 1,
                    "title": existing_titles_by_num.get(idx + 1) or f"Capítulo {idx + 1}",
                    "status": "Published" if validation_passed else "Needs Attention",
                    "validation": "Approved" if validation_passed else "FAILED",
                }
                for idx, _fname in enumerate(sorted(chapters_dict.keys()))
            ]

            disk_main_tex = self._read_project_main_tex_from_disk(project_dir)
            files_dict = self._build_latex_files(
                title=title,
                chapters_dict=chapters_dict,
                references_bib=final_bib,
                memory=memory,
                template_files=template_files,
                template_info=template_info,
                disk_main_tex=disk_main_tex,
            )

            summary_line = pub_out.strip().splitlines()[0][:180] if pub_out.strip() else f"Livro '{title}' finalizado."
            if not validation_passed:
                summary_line = f"[Atenção: pendências de validação] {summary_line}"
            book = self.book_store.create_book_package(
                title=title,
                summary=summary_line,
                files_dict=files_dict,
                project_dir=project_dir,
            )
            if not book.get("texInstalled"):
                await self.event_bus.system_notice(
                    f"⚠️ **Ambiente TeX não detectado:** {book.get('pdfCompileNotice')}",
                    level="warning",
                )

            await self.event_bus.send_agent_message(
                "publication",
                "boss",
                (
                    "Livro finalizado e entregue na sua mesa!"
                    if validation_passed
                    else "Manuscrito entregue na mesa COM PENDÊNCIAS de validação!"
                ),
                (
                    f"Publicação entregou '{title}' ({len(chapters_dict)} capítulos, PDF + fontes LaTeX + memory.json)."
                    if validation_passed
                    else (
                        f"Publicação empacotou '{title}' após {MAX_AUTO_CORRECTIONS} ciclos de auto-correção, "
                        f"mas ainda restam pendências: {'; '.join(latex_issues[:4]) or 'verifique o Reference Checker em memory.json'}."
                    )
                ),
            )
            await self.event_bus.reset_all_agents_idle()
            await self.event_bus.emit({"type": "BOOK_READY", "book": book})
            return book
        except asyncio.CancelledError:
            await self.event_bus.system_notice("Orquestração SDK cancelada.", level="info")
            raise
        except Exception as exc:
            await self.event_bus.system_notice(
                f"Erro durante a orquestração SDK: {exc}", level="error"
            )
            return None
        finally:
            await self.event_bus.reset_all_agents_idle()

    async def handle_book_feedback(
        self, book_id: str, comment: str
    ) -> Optional[Dict[str, Any]]:
        """Process user feedback on the active desk book: boss -> review -> revision -> validation -> publication -> boss."""
        try:
            desk_book = self.book_store.assert_feedback_allowed(book_id)
        except (ArchivedBookReadOnlyError, BookNotFoundError) as exc:
            await self.event_bus.system_notice(str(exc), level="warning")
            return None

        if not await self.verify_provider_ready():
            return None

        project_dir = self.book_store.get_active_project_dir()
        if project_dir is not None:
            self._active_project_dir = project_dir

        await self.event_bus.set_agent_state(
            "boss", "WORKING_AT_DESK", f"Aplicando feedback no livro {book_id}"
        )
        try:
            files_dict = self.book_store.read_desk_book_files()
            current_chapters = {
                k: v
                for k, v in sorted(files_dict.items())
                if k.startswith("chapters/") and k.endswith(".tex")
            }
            current_bib = files_dict.get("references.bib", "")

            # Reconstruct template_info from templates/ inside the active book project
            tpl_files_map = {
                k[len("templates/"):]: v
                for k, v in files_dict.items()
                if k.startswith("templates/")
            }
            fb_template_info: Dict[str, Any] = {}
            if tpl_files_map:
                main_path, main_content = find_template_main_tex(tpl_files_map)
                sample_path, sample_content = find_template_sample_chapter(tpl_files_map)
                fb_template_info = {
                    "main_tex_path": main_path,
                    "main_tex_content": main_content,
                    "sample_chapter_path": sample_path,
                    "sample_chapter_excerpt": (sample_content[:1800] if sample_content else ""),
                    "document_class": extract_latex_dna_from_files(tpl_files_map).get("document_class", ""),
                    "dna": extract_latex_dna_from_files(tpl_files_map),
                }
            template_brief = (
                self._format_template_brief(fb_template_info, tpl_files_map, project_dir)
                if project_dir is not None
                else ""
            )

            existing_chapters = "\n\n".join(
                f"=== FILE: {k} ===\n{v}" for k, v in sorted(current_chapters.items())
            )
            chap_delimiters = "\n".join(
                f"=== FILE: {k} ===\n(LaTeX atualizado)" for k in sorted(current_chapters.keys())
            )

            review_out = await self._handoff_and_run(
                sender="boss",
                specialist_id="review",
                handoff_summary="O usuário enviou feedback para o livro na mesa.",
                prompt=(
                    f"{template_brief}\n\n"
                    f"Livro: {desk_book['title']}\n"
                    f"Comentário do usuário: {comment}\n\n"
                    f"Capítulos atuais:\n{existing_chapters[:8000]}\n\n"
                    "Indique exatamente quais ajustes devem ser feitos usando o checklist oficial e mantendo fidelidade ao template."
                ),
                task_label="Analisando feedback do usuário (writerkit-review)",
            )

            fb_before = (
                self._snapshot_project_mtimes(project_dir)
                if project_dir is not None
                else {}
            )
            revision_out = await self._handoff_and_run(
                sender="review",
                specialist_id="revision",
                handoff_summary="Aplique o ajuste solicitado pelo usuário nos capítulos.",
                prompt=(
                    f"{template_brief}\n\n"
                    f"Comentário do usuário: {comment}\n"
                    f"Diretrizes da revisão:\n{review_out[:1800]}\n\n"
                    f"Capítulos atuais:\n{existing_chapters[:12000]}\n\n"
                    f"REFERENCES.BIB ATUAL:\n```bibtex\n{current_bib[:3000]}\n```\n\n"
                    "Retorne os arquivos atualizados (ou grave diretamente no disco) usando:\n"
                    f"{chap_delimiters}\n"
                    "=== FILE: references.bib ===\n(se houver novas citações)"
                ),
                task_label="Aplicando feedback no LaTeX (writerkit-revision)",
            )

            if project_dir is not None:
                current_chapters, current_bib = self._sync_chapters_after_agent(
                    project_dir,
                    fb_before,
                    revision_out,
                    current_chapters,
                    current_bib,
                    desk_book["title"],
                )
            for k, v in current_chapters.items():
                files_dict[k] = v
            if current_bib:
                files_dict["references.bib"] = current_bib

            fb_memory: Optional[Dict[str, Any]] = None
            if "memory/memory.json" in files_dict:
                try:
                    fb_memory = json.loads(files_dict["memory/memory.json"])
                except json.JSONDecodeError:
                    fb_memory = None

            latex_ok, latex_issues = validate_latex_structure(
                current_chapters,
                template_info=fb_template_info or None,
                bib_content=current_bib,
                memory=fb_memory,
            )
            ref_ok, ref_report = await asyncio.to_thread(self.run_reference_checker, current_bib)

            await self._handoff_and_run(
                sender="revision",
                specialist_id="validation",
                handoff_summary="Valide a nova versão revisada, o template e as referências.",
                prompt=(
                    f"{template_brief}\n\n"
                    f"Estrutura LaTeX e Template: {'APROVADO' if latex_ok else 'FALHOU'}\n"
                    + (f"Problemas: {'; '.join(latex_issues)}\n" if latex_issues else "")
                    + f"Resultado do reference_checker.py: {'APROVADO' if ref_ok else 'FALHA'}\n"
                    f"{ref_report[:800]}\n\n"
                    f"Alterações aplicadas:\n{revision_out[:1500]}"
                ),
                task_label="Validando nova versão (writerkit-validation)",
            )

            await self._handoff_and_run(
                sender="validation",
                specialist_id="publication",
                handoff_summary="Validação concluída! Reempacote a nova edição do livro.",
                prompt=f"Confirme a finalização da nova edição de '{desk_book['title']}'.",
                task_label="Empacotando nova edição (writerkit-publication)",
            )

            # Garante que main.tex continue limpo (sem logs) e fiel ao template
            if "main.tex" in files_dict:
                clean_main = extract_clean_main_tex(files_dict["main.tex"])
                if clean_main:
                    files_dict["main.tex"] = clean_main

            # Update decision_log in memory/memory.json
            if "memory/memory.json" in files_dict:
                try:
                    mem = json.loads(files_dict["memory/memory.json"])
                    self._log_decision(
                        mem,
                        "User Feedback Revision",
                        f"Comentário aplicado: {comment}",
                        status="COMPLETED",
                    )
                    files_dict["memory/memory.json"] = json.dumps(mem, ensure_ascii=False, indent=2)
                except json.JSONDecodeError:
                    pass

            updated_book = self.book_store.create_book_package(
                title=desk_book["title"],
                summary=f"{desk_book['summary']} | Revisado: {comment[:80]}",
                files_dict=files_dict,
                book_id=book_id,
            )

            await self.event_bus.send_agent_message(
                "publication",
                "boss",
                f"Nova versão v{updated_book['version']} entregue na sua mesa!",
                f"Publicação atualizou '{desk_book['title']}' incorporando o comentário do usuário.",
            )
            await self.event_bus.reset_all_agents_idle()
            await self.event_bus.emit({"type": "BOOK_READY", "book": updated_book})
            return updated_book
        except Exception as exc:
            await self.event_bus.system_notice(
                f"Erro ao aplicar feedback via SDK: {exc}", level="error"
            )
            return None
        finally:
            await self.event_bus.reset_all_agents_idle()

    def _build_latex_files(
        self,
        title: str,
        chapters_dict: Dict[str, str],
        references_bib: str,
        memory: Dict[str, Any],
        template_files: Optional[Dict[str, str]] = None,
        template_info: Optional[Dict[str, Any]] = None,
        disk_main_tex: Optional[str] = None,
    ) -> Dict[str, str]:
        """Assemble clean WriterKit project files:
        - Templates remain isolated in templates/ (and ONLY .cls/.sty/style helpers in configs/).
        - main.tex faithfully follows the user's template and NEVER embeds output logs.
        - chapters/*.tex contain only valid LaTeX chapters.
        """
        safe_title = _escape_latex_title(title)
        sorted_chapters = sorted(chapters_dict.keys())
        info = template_info or {}
        if template_files and not info:
            main_path, main_content = find_template_main_tex(template_files)
            dna = extract_latex_dna_from_files(template_files)
            info = {
                "main_tex_path": main_path,
                "main_tex_content": main_content,
                "document_class": dna.get("document_class", ""),
                "dna": dna,
            }

        expected_cls = str(info.get("document_class") or "").strip()
        tpl_main_content = info.get("main_tex_content")

        # 1. Decide main.tex faithfully following the user's template
        main_tex: Optional[str] = None
        if tpl_main_content:
            # If an agent wrote a clean main.tex on disk that ALREADY uses the exact template documentclass
            # and references all generated chapters, keep it; otherwise build faithfully from the template!
            if (
                disk_main_tex
                and (not expected_cls or re.search(rf"\\documentclass(?:\[[^\]]*\])?\{{{re.escape(expected_cls)}\}}", disk_main_tex))
                and all(Path(c).stem in disk_main_tex for c in sorted_chapters)
            ):
                main_tex = disk_main_tex
            else:
                main_tex = build_main_tex_from_template(
                    tpl_main_content,
                    title=title,
                    chapter_files=sorted_chapters,
                    bib_file="references.bib",
                )
        elif disk_main_tex and all(Path(c).stem in disk_main_tex for c in sorted_chapters):
            main_tex = disk_main_tex

        if not main_tex:
            chapter_inputs = "\n".join(
                f"\\input{{{k[:-4]}}}" for k in sorted_chapters
            )
            has_custom_style = bool(template_files and "configs/writerkit-style.sty" in template_files)
            doc_class_line = (
                f"\\documentclass{{{expected_cls}}}\n"
                if expected_cls and expected_cls not in {"book", "article", "report"}
                else "\\documentclass[12pt,a4paper]{book}\n"
            )
            main_tex = (
                doc_class_line
                + ("\\usepackage{configs/writerkit-style}\n" if has_custom_style else (
                    "\\usepackage[utf8]{inputenc}\n"
                    "\\usepackage[T1]{fontenc}\n"
                    "\\usepackage[brazil]{babel}\n"
                    "\\usepackage{hyperref}\n"
                    "\\usepackage{listings}\n"
                    "\\usepackage{tikz}\n"
                    "\\lstset{\n"
                    "  basicstyle=\\ttfamily\\small,\n"
                    "  breaklines=true,\n"
                    "  frame=single,\n"
                    f"  literate={DEFAULT_LISTINGS_LITERATE}\n"
                    "}\n"
                ))
                + f"\\title{{{safe_title}}}\n"
                "\\author{Editora Visual WriterKit (Antigravity SDK)}\n"
                "\\date{\\today}\n"
                "\\begin{document}\n"
                "\\maketitle\n"
                "\\tableofcontents\n"
                f"{chapter_inputs}\n"
                "\\bibliographystyle{plain}\n"
                "\\bibliography{references}\n"
                "\\end{document}\n"
            )

        # Strip any accidental log text outside \documentclass...\end{document}
        clean_main = extract_clean_main_tex(main_tex)
        if clean_main:
            main_tex = clean_main

        result: Dict[str, str] = {}
        # Keep templates strictly isolated in templates/ (NEVER copy sample template files to project root!)
        if template_files:
            helper_refs: set[str] = set()
            for k, v in template_files.items():
                clean_k = k.lstrip("./")
                result[f"templates/{clean_k}"] = v
                if _is_archived_template_subpath(clean_k):
                    continue
                lower = clean_k.lower()
                if lower.endswith((".cls", ".sty")):
                    result[f"configs/{Path(clean_k).name}"] = v
                    for m in re.finditer(r"\\(?:input|include)\{([^}]+)\}", v):
                        ref = m.group(1).strip()
                        helper_refs.add(Path(ref).name)
                        if not ref.endswith(".tex"):
                            helper_refs.add(Path(ref).name + ".tex")
            for k, v in template_files.items():
                if _is_archived_template_subpath(k):
                    continue
                name = Path(k).name
                if name in helper_refs and f"configs/{name}" not in result:
                    result[f"configs/{name}"] = v

        result["main.tex"] = main_tex
        result["memory/memory.json"] = json.dumps(memory, ensure_ascii=False, indent=2)
        result["references.bib"] = references_bib
        for rel_chap, chap_content in chapters_dict.items():
            if not _looks_like_agent_log(chap_content):
                result[rel_chap] = chap_content
        return result
