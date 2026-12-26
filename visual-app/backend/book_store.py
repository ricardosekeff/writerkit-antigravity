"""Book storage, LaTeX optional compilation, ZIP packaging, and bookshelf archive."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Set
import uuid
import zipfile


WRITERKIT_PROJECT_DIRS: tuple[str, ...] = (
    "chapters",
    "codes",
    "images",
    "configs",
    "fonts",
    "templates",
    "output",
    "memory",
)

_LATEX_BUILD_JUNK_SUFFIXES: Set[str] = {
    ".aux",
    ".log",
    ".out",
    ".toc",
    ".fls",
    ".fdb_latexmk",
    ".bbl",
    ".blg",
    ".bcf",
    ".xml",
    ".idx",
    ".ilg",
    ".ind",
    ".lof",
    ".lot",
    ".lol",
    ".nav",
    ".snm",
    ".vrb",
    ".gz",
    ".dvi",
    ".xdv",
}

_BINARY_SKIP_SUFFIXES: Set[str] = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".zip",
    ".tar",
    ".gz",
    ".pyc",
}


class BookStoreError(Exception):
    """Base error for BookStore operations."""


class ArchivedBookReadOnlyError(BookStoreError):
    """Raised when attempting to modify or send feedback to an archived book."""


class BookNotFoundError(BookStoreError):
    """Raised when a requested book cannot be found."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return cleaned[:40] or "writerkit-book"


def sanitize_book_folder_name(title: str) -> str:
    """Turn the user's book title into a safe, human-readable directory name inside workspace/."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", str(title or ""))
    cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".")
    if not cleaned or cleaned.lower() in {"active", "archive", ".meta", ".", ".."}:
        return "writerkit-book"
    return cleaned[:80].strip().strip(".") or "writerkit-book"


class BookStore:
    """Manages active book workspace (workspace/<Book Title>/) and archived shelf books."""

    def __init__(self, workspace_dir: Optional[Path] = None, latex_timeout: int = 45) -> None:
        env_ws = os.environ.get("WRITERKIT_WORKSPACE_DIR", "").strip()
        if workspace_dir is not None:
            base = Path(workspace_dir)
        elif env_ws:
            base = Path(env_ws).expanduser()
        else:
            base = Path(__file__).resolve().parent / "workspace"
        self.workspace_dir: Path = base
        self.meta_dir: Path = self.workspace_dir / ".meta"
        self.archive_dir: Path = self.workspace_dir / "archive"
        self.archive_index_path: Path = self.archive_dir / "index.json"
        self.active_meta_path: Path = self.meta_dir / "active.json"
        self.latex_timeout: int = latex_timeout

        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.meta_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

        self.desk_book: Optional[Dict[str, Any]] = self._load_active_metadata()
        self.archived_books: List[Dict[str, Any]] = self._load_archive_index()
        self._active_project_dir: Optional[Path] = self._resolve_desk_book_dir()

    @property
    def active_dir(self) -> Path:
        """Current active book directory (workspace/<Book Name>) or workspace root if none."""
        if self._active_project_dir is not None:
            return self._active_project_dir
        resolved = self._resolve_desk_book_dir()
        if resolved is not None:
            return resolved
        return self.workspace_dir

    def _resolve_desk_book_dir(self) -> Optional[Path]:
        if not self.desk_book:
            return None
        folder_name = self.desk_book.get("folderName")
        if folder_name:
            candidate = self.workspace_dir / str(folder_name)
            if candidate.exists():
                return candidate
        project_dir_str = self.desk_book.get("projectDir")
        if project_dir_str:
            candidate = Path(project_dir_str)
            if candidate.exists():
                return candidate
        return None

    def ensure_writerkit_structure(self, project_dir: Path) -> None:
        """Guarantee the exact official WriterKit directory tree inside project_dir."""
        project_dir.mkdir(parents=True, exist_ok=True)
        for folder in WRITERKIT_PROJECT_DIRS:
            (project_dir / folder).mkdir(parents=True, exist_ok=True)

    def _choose_project_dir(self, title: str, reuse_existing: Optional[Path] = None) -> Path:
        if reuse_existing is not None:
            return reuse_existing
        base_name = sanitize_book_folder_name(title)
        candidate = self.workspace_dir / base_name
        if not candidate.exists():
            return candidate
        # If an existing folder with the exact same name exists (from an older unfinished run),
        # append a numeric suffix to avoid clobbering unrelated projects.
        for idx in range(2, 100):
            alt = self.workspace_dir / f"{base_name} ({idx})"
            if not alt.exists():
                return alt
        return self.workspace_dir / f"{base_name}-{uuid.uuid4().hex[:6]}"

    def init_project_workspace(self, title: str) -> Path:
        """Create workspace/<Book Title>/ with the strict WriterKit folder layout before agents run."""
        project_dir = self._choose_project_dir(title)
        self.ensure_writerkit_structure(project_dir)
        self._active_project_dir = project_dir
        return project_dir

    def get_active_project_dir(self) -> Optional[Path]:
        """Return the Path to the currently active book directory inside workspace/."""
        if self._active_project_dir is not None and self._active_project_dir.exists():
            return self._active_project_dir
        return self._resolve_desk_book_dir()

    def _load_active_metadata(self) -> Optional[Dict[str, Any]]:
        if not self.active_meta_path.exists():
            return None
        try:
            data = json.loads(self.active_meta_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("bookId"):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return None

    def _save_active_metadata(self, meta: Optional[Dict[str, Any]]) -> None:
        if meta is None:
            if self.active_meta_path.exists():
                self.active_meta_path.unlink()
            return
        self.meta_dir.mkdir(parents=True, exist_ok=True)
        self.active_meta_path.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _load_archive_index(self) -> List[Dict[str, Any]]:
        if not self.archive_index_path.exists():
            return []
        try:
            data = json.loads(self.archive_index_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return []

    def _save_archive_index(self) -> None:
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        self.archive_index_path.write_text(
            json.dumps(self.archived_books, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _build_tex_env(self, book_dir: Path) -> Dict[str, str]:
        """Build environment with TEXINPUTS pointing to book root, configs/, and templates/."""
        env = os.environ.copy()
        search_dirs: List[str] = [str(book_dir), str(book_dir / "configs")]
        templates_dir = book_dir / "templates"
        if templates_dir.exists():
            search_dirs.append(str(templates_dir))
            for sub in sorted(templates_dir.rglob("*")):
                if sub.is_dir():
                    search_dirs.append(str(sub))
        existing_texinputs = env.get("TEXINPUTS", "")
        env["TEXINPUTS"] = os.pathsep.join(search_dirs) + os.pathsep + existing_texinputs
        return env

    @staticmethod
    def detect_tex_environment() -> Dict[str, Optional[str]]:
        """Detect available TeX/Make tools on the user's machine."""
        return {
            "make": shutil.which("make"),
            "latexmk": shutil.which("latexmk"),
            "pdflatex": shutil.which("pdflatex"),
            "xelatex": shutil.which("xelatex"),
            "lualatex": shutil.which("lualatex"),
            "biber": shutil.which("biber"),
            "bibtex": shutil.which("bibtex"),
            "makeindex": shutil.which("makeindex"),
        }

    def _find_template_makefile(self, book_dir: Path) -> Optional[Path]:
        templates_dir = book_dir / "templates"
        if not templates_dir.exists():
            return None
        for p in sorted(templates_dir.rglob("*")):
            if p.is_file() and p.name in {"Makefile", "makefile"}:
                if any(part.lower() in {"old", "backup", "bak"} for part in p.parts):
                    continue
                return p
        return None

    def _try_compile_via_makefile(self, book_dir: Path, makefile_path: Path, env: Dict[str, str]) -> bool:
        """Compile main.tex using the template's Makefile adapted to target main.tex."""
        make_bin = shutil.which("make")
        if not make_bin:
            return False
        try:
            raw = makefile_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return False

        # Adapt sample .tex stem (e.g. apt.tex -> main.tex, apt -> main) inside a temporary Makefile
        adapted = re.sub(r"\b([a-zA-Z0-9_-]+)\.tex\b", "main.tex", raw)
        adapted = re.sub(r"\b([a-zA-Z0-9_-]+)\.pdf\b", "main.pdf", adapted)
        tmp_makefile = book_dir / ".Makefile.writerkit"
        try:
            tmp_makefile.write_text(adapted, encoding="utf-8")
            subprocess.run(
                [make_bin, "-f", tmp_makefile.name],
                cwd=str(book_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.latex_timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        finally:
            tmp_makefile.unlink(missing_ok=True)

        root_pdf = book_dir / "main.pdf"
        return root_pdf.exists() and root_pdf.stat().st_size > 0

    def _compile_latex_pdf(self, book_dir: Path) -> Dict[str, Any]:
        """Compile main.tex via template Makefile (if present) or local TeX engine.

        Never fakes a template PDF if no TeX environment is installed — instead reports
        texInstalled=False with clear installation instructions.
        """
        main_tex = book_dir / "main.tex"
        if not main_tex.exists():
            return {
                "hasPdf": False,
                "texInstalled": True,
                "method": "none",
                "notice": "Arquivo main.tex não encontrado para compilação.",
            }

        tools = self.detect_tex_environment()
        has_tex_engine = any(tools.get(k) for k in ("latexmk", "pdflatex", "xelatex", "lualatex"))
        if not has_tex_engine:
            return {
                "hasPdf": False,
                "texInstalled": False,
                "method": "none",
                "notice": (
                    "Nenhum ambiente TeX (TeX Live / MiKTeX / latexmk / pdflatex / xelatex) foi encontrado na máquina. "
                    "Por favor, instale um ambiente LaTeX (ex.: `sudo apt install texlive-full latexmk` no Linux, "
                    "`MacTeX` no macOS ou `MiKTeX` no Windows) para compilar o PDF fiel ao template."
                ),
            }

        env = self._build_tex_env(book_dir)
        out_dir = book_dir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
        root_pdf = book_dir / "main.pdf"

        # 1. Prefer template's Makefile if present
        tpl_makefile = self._find_template_makefile(book_dir)
        if tpl_makefile is not None and tools.get("make"):
            if self._try_compile_via_makefile(book_dir, tpl_makefile, env):
                shutil.copy2(root_pdf, out_dir / "main.pdf")
                return {
                    "hasPdf": True,
                    "texInstalled": True,
                    "method": "makefile",
                    "notice": f"PDF compilado com sucesso via Makefile do template ({tpl_makefile.name}).",
                }

        # 2. Fallback to available LaTeX tool on user's machine
        method = ""
        try:
            if tools.get("latexmk"):
                method = "latexmk"
                subprocess.run(
                    [tools["latexmk"], "-pdf", "-interaction=nonstopmode", "main.tex"],
                    cwd=str(book_dir),
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=self.latex_timeout,
                    check=False,
                )
            else:
                engine_name = next(
                    k for k in ("pdflatex", "xelatex", "lualatex") if tools.get(k)
                )
                engine_bin = tools[engine_name]
                assert engine_bin is not None
                method = engine_name
                cmd = [engine_bin, "-interaction=nonstopmode", "main.tex"]
                subprocess.run(cmd, cwd=str(book_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=self.latex_timeout, check=False)
                if (book_dir / "main.bcf").exists() and tools.get("biber"):
                    subprocess.run([tools["biber"], "main"], cwd=str(book_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=self.latex_timeout, check=False)
                elif (book_dir / "main.aux").exists() and tools.get("bibtex"):
                    subprocess.run([tools["bibtex"], "main"], cwd=str(book_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=self.latex_timeout, check=False)
                if (book_dir / "main.idx").exists() and tools.get("makeindex"):
                    subprocess.run([tools["makeindex"], "main.idx"], cwd=str(book_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=self.latex_timeout, check=False)
                subprocess.run(cmd, cwd=str(book_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=self.latex_timeout, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return {
                "hasPdf": False,
                "texInstalled": True,
                "method": method or "latex",
                "notice": "Tempo limite ou erro de execução ao compilar main.tex com o ambiente TeX local.",
            }

        if root_pdf.exists() and root_pdf.stat().st_size > 0:
            shutil.copy2(root_pdf, out_dir / "main.pdf")
            return {
                "hasPdf": True,
                "texInstalled": True,
                "method": method,
                "notice": f"PDF compilado com sucesso via `{method}`.",
            }

        return {
            "hasPdf": False,
            "texInstalled": True,
            "method": method or "latex",
            "notice": f"O compilador `{method or 'latex'}` está instalado, mas a compilação de `main.tex` falhou. Verifique os pacotes LaTeX requeridos pelo template.",
        }

    def _try_compile_latex(self, book_dir: Path) -> bool:
        """Backwards-compatible boolean wrapper around _compile_latex_pdf."""
        return bool(self._compile_latex_pdf(book_dir).get("hasPdf"))

    @staticmethod
    def _pdf_safe_text(text: str) -> str:
        replacements = {
            "—": "-",
            "–": "-",
            "“": '"',
            "”": '"',
            "‘": "'",
            "’": "'",
            "•": "-",
            "…": "...",
            "\t": "    ",
        }
        out = text
        for old, new in replacements.items():
            out = out.replace(old, new)
        return out.encode("latin-1", "replace").decode("latin-1")

    @staticmethod
    def _strip_latex_inline(text: str) -> str:
        cleaned = re.sub(r"\\(?:textbf|textit|emph|texttt|cite|ref|label)\{([^}]*)\}", r"\1", text)
        cleaned = re.sub(r"\\textbackslash\{\}", "\\\\", cleaned)
        cleaned = cleaned.replace(r"\&", "&").replace(r"\%", "%").replace(r"\$", "$")
        cleaned = cleaned.replace(r"\#", "#").replace(r"\_", "_").replace(r"\{", "{").replace(r"\}", "}")
        cleaned = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", cleaned)
        cleaned = cleaned.replace("{", "").replace("}", "")
        return re.sub(r"\s+", " ", cleaned).strip()

    def _generate_fallback_pdf(
        self,
        book_dir: Path,
        title: str,
        summary: str,
        files_dict: Dict[str, str],
    ) -> bool:
        """Generate a clean formatted book PDF via fpdf2 when LaTeX is not installed or fails."""
        try:
            from fpdf import FPDF
        except ImportError:
            return False

        class WriterKitPDF(FPDF):
            def __init__(self, book_title: str) -> None:
                super().__init__()
                self._book_title = book_title

            def header(self) -> None:
                if self.page_no() == 1:
                    return
                self.set_font("Helvetica", "I", 8)
                self.set_text_color(110, 110, 120)
                self.cell(0, 8, self._book_title[:80], align="R", new_x="LMARGIN", new_y="NEXT")
                self.ln(2)

            def footer(self) -> None:
                if self.page_no() == 1:
                    return
                self.set_y(-15)
                self.set_font("Helvetica", "I", 8)
                self.set_text_color(110, 110, 120)
                self.cell(0, 10, f"Pagina {self.page_no()}", align="C")

        safe_title = self._pdf_safe_text(title)
        safe_summary = self._pdf_safe_text(summary)

        pdf = WriterKitPDF(safe_title)
        pdf.set_auto_page_break(auto=True, margin=18)

        # Cover page
        pdf.add_page()
        pdf.ln(36)
        pdf.set_font("Helvetica", "B", 24)
        pdf.set_text_color(24, 40, 72)
        pdf.multi_cell(pdf.epw, 12, safe_title, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(8)
        pdf.set_draw_color(184, 139, 74)
        pdf.set_line_width(0.8)
        pdf.line(40, pdf.get_y(), 170, pdf.get_y())
        pdf.ln(10)
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(60, 60, 70)
        pdf.multi_cell(pdf.epw, 7, safe_summary, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(22)
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(95, 95, 105)
        pdf.cell(0, 8, "Gerado pelo Visual WriterKit", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(
            0,
            6,
            datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            align="C",
            new_x="LMARGIN",
            new_y="NEXT",
        )

        # Gather chapters in deterministic order (from files_dict or disk)
        chapter_keys = sorted(
            k for k in files_dict.keys() if k.startswith("chapters/") and k.endswith(".tex")
        )
        if not chapter_keys and "main.tex" in files_dict:
            chapter_keys = ["main.tex"]

        for key in chapter_keys:
            raw = files_dict.get(key, "")
            pdf.add_page()
            in_code = False
            code_lines: List[str] = []

            for line in raw.splitlines():
                stripped = line.strip()
                if stripped.startswith("%"):
                    continue
                if r"\begin{lstlisting}" in stripped or r"\begin{verbatim}" in stripped:
                    in_code = True
                    code_lines = []
                    continue
                if r"\end{lstlisting}" in stripped or r"\end{verbatim}" in stripped:
                    in_code = False
                    if code_lines:
                        pdf.ln(2)
                        pdf.set_fill_color(242, 244, 248)
                        pdf.set_font("Courier", "", 9)
                        pdf.set_text_color(30, 35, 45)
                        for cl in code_lines:
                            pdf.set_x(pdf.l_margin)
                            pdf.multi_cell(
                                pdf.epw,
                                5,
                                self._pdf_safe_text(cl) or " ",
                                fill=True,
                                new_x="LMARGIN",
                                new_y="NEXT",
                            )
                        pdf.ln(3)
                    continue
                if in_code:
                    code_lines.append(line)
                    continue

                chap_m = re.match(r"\\chapter\*?\{(.+?)\}", stripped)
                if chap_m:
                    heading = self._pdf_safe_text(self._strip_latex_inline(chap_m.group(1)))
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "B", 18)
                    pdf.set_text_color(24, 40, 72)
                    pdf.multi_cell(pdf.epw, 10, heading, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(4)
                    continue

                sec_m = re.match(r"\\section\*?\{(.+?)\}", stripped)
                if sec_m:
                    heading = self._pdf_safe_text(self._strip_latex_inline(sec_m.group(1)))
                    pdf.ln(3)
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "B", 13)
                    pdf.set_text_color(40, 62, 102)
                    pdf.multi_cell(pdf.epw, 8, heading, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(2)
                    continue

                sub_m = re.match(r"\\subsection\*?\{(.+?)\}", stripped)
                if sub_m:
                    heading = self._pdf_safe_text(self._strip_latex_inline(sub_m.group(1)))
                    pdf.ln(2)
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "B", 11)
                    pdf.set_text_color(55, 75, 110)
                    pdf.multi_cell(pdf.epw, 7, heading, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(1)
                    continue

                if not stripped or stripped.startswith(
                    (
                        r"\documentclass",
                        r"\usepackage",
                        r"\begin{document}",
                        r"\end{document}",
                        r"\maketitle",
                        r"\tableofcontents",
                        r"\input",
                        r"\include",
                        r"\bibliography",
                        r"\bibliographystyle",
                        r"\printbibliography",
                        r"\addbibresource",
                        r"\lstset",
                        r"\title",
                        r"\author",
                        r"\date",
                        r"\tsbook",
                    )
                ):
                    continue

                body = self._pdf_safe_text(self._strip_latex_inline(stripped))
                if body:
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "", 11)
                    pdf.set_text_color(30, 30, 35)
                    pdf.multi_cell(pdf.epw, 6, body, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(2)

        out_dir = book_dir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
        output_pdf = out_dir / "main.pdf"
        root_pdf = book_dir / "main.pdf"
        try:
            pdf.output(str(output_pdf))
            if output_pdf.exists() and output_pdf.stat().st_size > 0:
                shutil.copy2(output_pdf, root_pdf)
                return True
        except Exception:
            return False
        return False

    def _safe_rel_path(self, rel_path: str) -> Path:
        candidate = Path(rel_path)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise BookStoreError(f"Caminho de arquivo inválido no pacote do livro: {rel_path}")
        return candidate

    def _collect_project_files(self, book_dir: Path) -> List[str]:
        """List all clean project files inside book_dir (excluding LaTeX build junk)."""
        collected: List[str] = []
        for path in sorted(book_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(book_dir)
            if any(part == "__pycache__" or part.startswith(".git") for part in rel.parts):
                continue
            if path.suffix.lower() in _LATEX_BUILD_JUNK_SUFFIXES:
                continue
            collected.append(rel.as_posix())
        return collected

    def create_book_package(
        self,
        title: str,
        summary: str,
        files_dict: Dict[str, str],
        book_id: Optional[str] = None,
        version: Optional[int] = None,
        project_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Save book files to workspace/<Book Title>/, compile PDF, and package into <bookId>.zip."""
        now = _utc_now()
        is_update = (
            book_id is not None
            and self.desk_book is not None
            and self.desk_book.get("bookId") == book_id
        )

        if book_id and self.is_archived(book_id):
            raise ArchivedBookReadOnlyError(
                f"O livro '{book_id}' já está arquivado na prateleira e é somente leitura."
            )

        if not book_id:
            book_id = f"{_slugify(title)}-{uuid.uuid4().hex[:6]}"

        if version is None:
            if is_update and self.desk_book is not None:
                version = int(self.desk_book.get("version", 1)) + 1
            else:
                version = 1

        # Determine target project directory inside workspace/<Book Title>/
        if project_dir is not None:
            book_dir = Path(project_dir)
        elif is_update:
            existing_dir = self._resolve_desk_book_dir()
            book_dir = existing_dir if existing_dir is not None else self._choose_project_dir(title)
        elif self._active_project_dir is not None and self._active_project_dir.exists():
            book_dir = self._active_project_dir
        else:
            book_dir = self._choose_project_dir(title)

        # Clean previous active book zip (keep previous folder only if it's the same book_dir)
        if not is_update and self.desk_book is not None:
            old_id = self.desk_book.get("bookId")
            if old_id and old_id != book_id:
                old_zip = self.meta_dir / f"{old_id}.zip"
                if old_zip.exists():
                    old_zip.unlink(missing_ok=True)

        self.ensure_writerkit_structure(book_dir)
        self._active_project_dir = book_dir

        for rel_path, content in files_dict.items():
            safe_rel = self._safe_rel_path(rel_path)
            target_path = book_dir / safe_rel
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(content, encoding="utf-8")

        compile_info = self._compile_latex_pdf(book_dir)
        has_pdf = bool(compile_info.get("hasPdf"))

        all_files = self._collect_project_files(book_dir)
        zip_path = self.meta_dir / f"{book_id}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rel_str in all_files:
                full_path = book_dir / rel_str
                if full_path.exists() and full_path.is_file():
                    zf.write(full_path, arcname=rel_str)

        created_at = (
            self.desk_book.get("createdAt", now)
            if is_update and self.desk_book is not None
            else now
        )
        metadata: Dict[str, Any] = {
            "bookId": book_id,
            "title": title,
            "folderName": book_dir.name,
            "projectDir": str(book_dir),
            "summary": summary,
            "version": version,
            "status": "ON_DESK",
            "hasPdf": has_pdf,
            "texInstalled": bool(compile_info.get("texInstalled", False)),
            "pdfCompileMethod": str(compile_info.get("method", "none")),
            "pdfCompileNotice": str(compile_info.get("notice", "")),
            "pdfUrl": f"/api/books/{book_id}/pdf" if has_pdf else None,
            "files": all_files,
            "createdAt": created_at,
            "updatedAt": now,
            "downloadUrl": f"/api/books/{book_id}/download",
        }
        self.desk_book = metadata
        self._save_active_metadata(metadata)
        return metadata

    def read_desk_book_files(self) -> Dict[str, str]:
        """Return text contents of all text files in the active desk book."""
        if not self.desk_book:
            return {}
        book_dir = self._resolve_desk_book_dir()
        if book_dir is None or not book_dir.exists():
            return {}
        result: Dict[str, str] = {}
        for rel in self.desk_book.get("files", []):
            path = book_dir / rel
            if path.suffix.lower() in _BINARY_SKIP_SUFFIXES:
                continue
            if path.exists() and path.is_file():
                try:
                    result[rel] = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
        return result

    def is_archived(self, book_id: str) -> bool:
        return any(b.get("bookId") == book_id for b in self.archived_books)

    def assert_feedback_allowed(self, book_id: str) -> Dict[str, Any]:
        """Verify book_id is the active desk book; reject archived or unknown books."""
        if self.is_archived(book_id):
            raise ArchivedBookReadOnlyError(
                f"O livro '{book_id}' já foi arquivado na prateleira e não aceita mais alterações (somente leitura / download)."
            )
        if not self.desk_book or self.desk_book.get("bookId") != book_id:
            raise BookNotFoundError(
                f"O livro '{book_id}' não está sobre a mesa do Chefe para revisão."
            )
        return self.desk_book

    def generate_audit_report(
        self,
        book_meta: Dict[str, Any],
        book_dir: Path,
        audit_events: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """Build a complete chronological Markdown audit report covering all agents and decisions."""
        title = book_meta.get("title") or book_meta.get("bookId") or "Livro WriterKit"
        archived_at = _utc_now()
        events = list(audit_events or [])

        # Load memory.json if available
        memory_data: Dict[str, Any] = {}
        mem_path = book_dir / "memory" / "memory.json"
        if mem_path.exists():
            try:
                memory_data = json.loads(mem_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                memory_data = {}

        # Count actions per agent
        agent_counts: Dict[str, int] = {}
        for ev in events:
            aid = ev.get("from") or ev.get("agentId") or ("boss" if ev.get("type") == "BOSS_ASK_USER" else None)
            if aid:
                agent_counts[str(aid)] = agent_counts.get(str(aid), 0) + 1

        lines: List[str] = [
            f"# 📋 Relatório de Auditoria Editorial — {title}",
            "",
            "## 1. Identificação da Obra",
            f"- **ID do Livro:** `{book_meta.get('bookId', '')}`",
            f"- **Versão Final Aprovada:** `v{book_meta.get('version', 1)}`",
            f"- **Criado em:** `{book_meta.get('createdAt', '')}`",
            f"- **Aprovado e Arquivado em:** `{archived_at}`",
            f"- **Compilação PDF:** {'Sim' if book_meta.get('hasPdf') else 'Não'} (`{book_meta.get('pdfCompileMethod', 'none')}` — {book_meta.get('pdfCompileNotice', '')})",
            f"- **Pasta do Projeto:** `{book_dir.name}`",
            "",
        ]

        proj = memory_data.get("project") if isinstance(memory_data.get("project"), dict) else {}
        if proj:
            lines.extend([
                "## 2. Parâmetros Editoriais (`memory.json`)",
                f"- **Tipo:** {proj.get('type', '-')}",
                f"- **Tom:** {proj.get('tone', '-')}",
                f"- **Idioma:** {proj.get('language', '-')}",
                f"- **Linguagem de Código:** {proj.get('code_language', '-')}",
                f"- **Densidade:** {proj.get('writing_density', '-')}",
                f"- **Bibliografia:** {', '.join(proj.get('bibliography_types', []))} ({proj.get('bibliography_standard', '-')})",
                f"- **Template LaTeX:** {proj.get('latex_template', '-')}",
                f"- **Status Final:** {proj.get('status', '-')}",
                "",
            ])

        chapters = memory_data.get("chapters") if isinstance(memory_data.get("chapters"), list) else []
        if chapters:
            lines.append("## 3. Capítulos Produzidos")
            lines.append("| # | Título | Status | Validação |")
            lines.append("| :---: | :--- | :---: | :---: |")
            for idx, ch in enumerate(chapters, start=1):
                if isinstance(ch, dict):
                    lines.append(
                        f"| {ch.get('number', idx)} | {ch.get('title', f'Capítulo {idx}')} | {ch.get('status', '-')} | {ch.get('validation', '-')} |"
                    )
            lines.append("")

        if agent_counts:
            lines.append("## 4. Resumo de Atuação por Agente")
            lines.append("| Agente | Eventos / Atividades Registradas |")
            lines.append("| :--- | :---: |")
            for aid, cnt in sorted(agent_counts.items()):
                lines.append(f"| `{aid}` | {cnt} |")
            lines.append("")

        lines.append("## 5. Linha do Tempo Completa dos Agentes")
        if events:
            for idx, ev in enumerate(events, start=1):
                ts = str(ev.get("timestamp") or "")[:19].replace("T", " ")
                etype = ev.get("type", "EVENT")
                if etype == "AGENT_MESSAGE":
                    sender = ev.get("from", "?")
                    recipient = ev.get("to", "?")
                    summary = ev.get("summary", "")
                    full = str(ev.get("fullText") or summary).strip()
                    snippet = full[:400] + ("..." if len(full) > 400 else "")
                    lines.append(f"{idx}. **`[{ts}]`** `{sender}` → `{recipient}`: **{summary}**")
                    if snippet and snippet != summary:
                        lines.append(f"   > {snippet.replace(chr(10), ' ')}")
                elif etype == "AGENT_STATE":
                    lines.append(f"{idx}. **`[{ts}]`** `{ev.get('agentId', '?')}` iniciou atividade: _{ev.get('task', '')}_")
                elif etype == "BOSS_ASK_USER":
                    lines.append(f"{idx}. **`[{ts}]`** `boss` consultou o autor: {str(ev.get('context') or ev.get('question', ''))[:240]}")
                elif etype == "USER_REPLY_ACK":
                    lines.append(f"{idx}. **`[{ts}]`** **Autor respondeu:** {str(ev.get('text', ''))[:300]}")
                elif etype == "SYSTEM_NOTICE":
                    lines.append(f"{idx}. **`[{ts}]`** **Sistema ({ev.get('level', 'info')}):** {ev.get('message', '')}")
                elif etype == "COFFEE_BREAK_START":
                    lines.append(f"{idx}. **`[{ts}]`** ☕ **Pausa na Cafeteria (cota):** {ev.get('rawError', '')[:200]}")
                elif etype == "COFFEE_BREAK_END":
                    lines.append(f"{idx}. **`[{ts}]`** ☕ **Retomada após pausa:** {ev.get('message', '')}")
                elif etype == "BOOK_READY":
                    lines.append(f"{idx}. **`[{ts}]`** 📘 **Livro entregue na mesa do Chefe** (`v{book_meta.get('version', 1)}`).")
        else:
            lines.append("_Nenhum evento de tempo real registrado nesta sessão (consulte o decision_log abaixo)._")
        lines.append("")

        dlog = memory_data.get("decision_log") if isinstance(memory_data.get("decision_log"), list) else []
        if dlog:
            lines.append("## 6. Registro Oficial de Decisões (`decision_log`)")
            for idx, entry in enumerate(dlog, start=1):
                if not isinstance(entry, dict):
                    continue
                ts = str(entry.get("timestamp") or "")[:19].replace("T", " ")
                phase = entry.get("phase", "-")
                status = entry.get("status", "-")
                notes = str(entry.get("notes", "")).strip().replace("\n", " ")
                lines.append(f"{idx}. **`[{ts}]`** **{phase}** (`{status}`): {notes[:500]}")
            lines.append("")

        return "\n".join(lines).strip() + "\n"

    def archive_desk_book(
        self,
        book_id: Optional[str] = None,
        audit_events: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Permanently move the active desk book to workspace/archive, generate audit_report.md, and clear desk_book."""
        if not self.desk_book:
            raise BookNotFoundError("Não há nenhum livro sobre a mesa do Chefe para arquivar.")

        active_id = self.desk_book["bookId"]
        if book_id and book_id != active_id:
            if self.is_archived(book_id):
                raise ArchivedBookReadOnlyError(f"O livro '{book_id}' já está arquivado.")
            raise BookNotFoundError(
                f"O livro '{book_id}' não corresponde ao livro atual na mesa ('{active_id}')."
            )

        src_dir = self._resolve_desk_book_dir()
        src_zip = self.meta_dir / f"{active_id}.zip"
        folder_name = self.desk_book.get("folderName") or active_id
        dst_dir = self.archive_dir / str(folder_name)
        if dst_dir.exists():
            dst_dir = self.archive_dir / active_id
        dst_zip = self.archive_dir / f"{active_id}.zip"

        if dst_dir.exists():
            shutil.rmtree(dst_dir, ignore_errors=True)
        if src_dir is not None and src_dir.exists():
            shutil.move(str(src_dir), str(dst_dir))
        if src_zip.exists():
            shutil.move(str(src_zip), str(dst_zip))

        # Gera o relatório de auditoria completo na pasta arquivada e inclui no .zip
        dst_dir.mkdir(parents=True, exist_ok=True)
        report_md = self.generate_audit_report(self.desk_book, dst_dir, audit_events=audit_events)
        report_path = dst_dir / "output" / "audit_report.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_md, encoding="utf-8")
        if dst_zip.exists():
            try:
                with zipfile.ZipFile(dst_zip, "a", compression=zipfile.ZIP_DEFLATED) as zf:
                    if "output/audit_report.md" not in zf.namelist():
                        zf.write(report_path, arcname="output/audit_report.md")
            except OSError:
                pass

        archived_meta = {
            **self.desk_book,
            "status": "ARCHIVED",
            "projectDir": str(dst_dir),
            "archivedAt": _utc_now(),
            "hasAuditReport": True,
            "auditReportUrl": f"/api/books/{active_id}/audit-report",
        }
        self.archived_books.append(archived_meta)
        self._save_archive_index()

        self.desk_book = None
        self._active_project_dir = None
        self._save_active_metadata(None)
        return archived_meta

    def _find_book_dir(self, book_id: str) -> Optional[Path]:
        if self.desk_book and self.desk_book.get("bookId") == book_id:
            return self._resolve_desk_book_dir()
        for b in self.archived_books:
            if b.get("bookId") == book_id:
                p = Path(str(b.get("projectDir", "")))
                if p.exists():
                    return p
        return None

    def get_pdf_path(self, book_id: str) -> Optional[Path]:
        """Locate the compiled main.pdf for inline preview in the book-simulator modal."""
        bdir = self._find_book_dir(book_id)
        if bdir is None:
            return None
        for rel in ("output/main.pdf", "main.pdf"):
            candidate = bdir / rel
            if candidate.exists() and candidate.is_file():
                return candidate
        return None

    def get_audit_report_path(self, book_id: str) -> Optional[Path]:
        """Locate the generated audit_report.md for an archived book."""
        bdir = self._find_book_dir(book_id)
        if bdir is None:
            return None
        candidate = bdir / "output" / "audit_report.md"
        if candidate.exists() and candidate.is_file():
            return candidate
        return None

    def get_zip_path(self, book_id: str) -> Optional[Path]:
        """Locate the downloadable .zip for either the desk book or an archived book."""
        if self.desk_book and self.desk_book.get("bookId") == book_id:
            candidate = self.meta_dir / f"{book_id}.zip"
            if candidate.exists():
                return candidate

        if self.is_archived(book_id):
            candidate = self.archive_dir / f"{book_id}.zip"
            if candidate.exists():
                return candidate

        return None
