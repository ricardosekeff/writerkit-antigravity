"""Book storage, LaTeX optional compilation, ZIP packaging, and bookshelf archive."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Dict, List, Optional
import uuid
import zipfile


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


class BookStore:
    """Manages active desk book and permanently archived shelf books."""

    def __init__(self, workspace_dir: Optional[Path] = None, latex_timeout: int = 20) -> None:
        env_ws = os.environ.get("WRITERKIT_WORKSPACE_DIR", "").strip()
        if workspace_dir is not None:
            base = Path(workspace_dir)
        elif env_ws:
            base = Path(env_ws).expanduser()
        else:
            base = Path(__file__).resolve().parent / "workspace"
        self.workspace_dir: Path = base
        self.active_dir: Path = self.workspace_dir / "active"
        self.archive_dir: Path = self.workspace_dir / "archive"
        self.archive_index_path: Path = self.archive_dir / "index.json"
        self.active_meta_path: Path = self.active_dir / "metadata.json"
        self.latex_timeout: int = latex_timeout

        self.active_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

        self.desk_book: Optional[Dict[str, Any]] = self._load_active_metadata()
        self.archived_books: List[Dict[str, Any]] = self._load_archive_index()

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
        self.active_dir.mkdir(parents=True, exist_ok=True)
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

    def _try_compile_latex(self, book_dir: Path) -> bool:
        """Attempt to compile main.tex if latexmk or pdflatex is installed."""
        main_tex = book_dir / "main.tex"
        if not main_tex.exists():
            return False

        latexmk = shutil.which("latexmk")
        pdflatex = shutil.which("pdflatex")
        if not latexmk and not pdflatex:
            return False

        if latexmk:
            cmd = [latexmk, "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
        else:
            cmd = [pdflatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"]

        try:
            subprocess.run(
                cmd,
                cwd=str(book_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.latex_timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False

        return (book_dir / "main.pdf").exists()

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
        # Remove common LaTeX inline formatting commands while keeping their text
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
        """Generate a clean formatted book PDF via fpdf2 when LaTeX is not installed."""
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

        # Gather chapters in deterministic order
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

                chap_m = re.match(r"\\chapter\{(.+?)\}", stripped)
                if chap_m:
                    heading = self._pdf_safe_text(self._strip_latex_inline(chap_m.group(1)))
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "B", 18)
                    pdf.set_text_color(24, 40, 72)
                    pdf.multi_cell(pdf.epw, 10, heading, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(4)
                    continue

                sec_m = re.match(r"\\section\{(.+?)\}", stripped)
                if sec_m:
                    heading = self._pdf_safe_text(self._strip_latex_inline(sec_m.group(1)))
                    pdf.ln(3)
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "B", 13)
                    pdf.set_text_color(40, 62, 102)
                    pdf.multi_cell(pdf.epw, 8, heading, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(2)
                    continue

                sub_m = re.match(r"\\subsection\{(.+?)\}", stripped)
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
                    (r"\documentclass", r"\usepackage", r"\begin{document}", r"\end{document}", r"\maketitle", r"\tableofcontents", r"\input", r"\bibliography", r"\bibliographystyle", r"\lstset", r"\title", r"\author", r"\date")
                ):
                    continue

                body = self._pdf_safe_text(self._strip_latex_inline(stripped))
                if body:
                    pdf.set_x(pdf.l_margin)
                    pdf.set_font("Helvetica", "", 11)
                    pdf.set_text_color(30, 30, 35)
                    pdf.multi_cell(pdf.epw, 6, body, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(2)

        output_pdf = book_dir / "main.pdf"
        try:
            pdf.output(str(output_pdf))
        except Exception:
            return False
        return output_pdf.exists() and output_pdf.stat().st_size > 0

    def _safe_rel_path(self, rel_path: str) -> Path:
        candidate = Path(rel_path)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise BookStoreError(f"Caminho de arquivo inválido no pacote do livro: {rel_path}")
        return candidate

    def create_book_package(
        self,
        title: str,
        summary: str,
        files_dict: Dict[str, str],
        book_id: Optional[str] = None,
        version: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Save book files to workspace/active, optionally compile PDF, and package into <bookId>.zip."""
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

        # Clean previous active book folder if switching to a brand new book
        if not is_update and self.desk_book is not None:
            old_id = self.desk_book.get("bookId")
            if old_id and old_id != book_id:
                old_dir = self.active_dir / old_id
                old_zip = self.active_dir / f"{old_id}.zip"
                if old_dir.exists():
                    shutil.rmtree(old_dir, ignore_errors=True)
                if old_zip.exists():
                    old_zip.unlink(missing_ok=True)

        book_dir = self.active_dir / book_id
        book_dir.mkdir(parents=True, exist_ok=True)

        saved_files: List[str] = []
        for rel_path, content in files_dict.items():
            safe_rel = self._safe_rel_path(rel_path)
            target_path = book_dir / safe_rel
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(content, encoding="utf-8")
            saved_files.append(safe_rel.as_posix())

        has_pdf = self._try_compile_latex(book_dir)
        if not has_pdf:
            has_pdf = self._generate_fallback_pdf(book_dir, title, summary, files_dict)
        if has_pdf and "main.pdf" not in saved_files:
            saved_files.append("main.pdf")

        zip_path = self.active_dir / f"{book_id}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rel_str in sorted(saved_files):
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
            "summary": summary,
            "version": version,
            "status": "ON_DESK",
            "hasPdf": has_pdf,
            "files": sorted(saved_files),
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
        book_id = self.desk_book["bookId"]
        book_dir = self.active_dir / book_id
        if not book_dir.exists():
            return {}
        result: Dict[str, str] = {}
        for rel in self.desk_book.get("files", []):
            if rel.endswith(".pdf"):
                continue
            path = book_dir / rel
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

    def archive_desk_book(self, book_id: Optional[str] = None) -> Dict[str, Any]:
        """Permanently move the active desk book to workspace/archive and clear desk_book."""
        if not self.desk_book:
            raise BookNotFoundError("Não há nenhum livro sobre a mesa do Chefe para arquivar.")

        active_id = self.desk_book["bookId"]
        if book_id and book_id != active_id:
            if self.is_archived(book_id):
                raise ArchivedBookReadOnlyError(f"O livro '{book_id}' já está arquivado.")
            raise BookNotFoundError(
                f"O livro '{book_id}' não corresponde ao livro atual na mesa ('{active_id}')."
            )

        src_dir = self.active_dir / active_id
        src_zip = self.active_dir / f"{active_id}.zip"
        dst_dir = self.archive_dir / active_id
        dst_zip = self.archive_dir / f"{active_id}.zip"

        if dst_dir.exists():
            shutil.rmtree(dst_dir, ignore_errors=True)
        if src_dir.exists():
            shutil.move(str(src_dir), str(dst_dir))
        if src_zip.exists():
            shutil.move(str(src_zip), str(dst_zip))

        archived_meta = {
            **self.desk_book,
            "status": "ARCHIVED",
            "archivedAt": _utc_now(),
        }
        self.archived_books.append(archived_meta)
        self._save_archive_index()

        self.desk_book = None
        self._save_active_metadata(None)
        return archived_meta

    def get_zip_path(self, book_id: str) -> Optional[Path]:
        """Locate the downloadable .zip for either the desk book or an archived book."""
        if self.desk_book and self.desk_book.get("bookId") == book_id:
            candidate = self.active_dir / f"{book_id}.zip"
            if candidate.exists():
                return candidate

        if self.is_archived(book_id):
            candidate = self.archive_dir / f"{book_id}.zip"
            if candidate.exists():
                return candidate

        return None
