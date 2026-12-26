"""Unit tests for the Visual WriterKit backend."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from book_store import (
    WRITERKIT_PROJECT_DIRS,
    ArchivedBookReadOnlyError,
    BookNotFoundError,
    BookStore,
)
from demo_simulator import DemoSimulator
from events import EventBus
from orchestrator import (
    WriterKitOrchestrator,
    build_atomic_correction_plan,
    build_initial_memory,
    build_main_tex_from_template,
    extract_balanced_blocks,
    extract_clean_main_tex,
    extract_latex_dna_from_files,
    load_writerkit_skills,
    sanitize_chapter_latex,
    split_latex_chapters,
    stage_template_in_project,
    validate_latex_structure,
    validate_memory_schema,
)
from server import EditorialController


class TestBookStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name)
        self.store = BookStore(workspace_dir=self.workspace)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_create_zip_and_archive_book(self) -> None:
        files = {
            "main.tex": "\\documentclass{book}\\begin{document}Oi\\end{document}",
            "chapters/cap01.tex": "\\chapter{Intro}",
            "memory/memory.json": json.dumps({"title": "Livro Teste"}),
            "references.bib": "@book{ref1, title={Ref}, year={2026}}",
        }
        book = self.store.create_book_package(
            title="Livro de Teste",
            summary="Resumo inicial",
            files_dict=files,
        )

        book_id = book["bookId"]
        self.assertEqual(book["status"], "ON_DESK")
        self.assertEqual(book["version"], 1)
        self.assertIsNotNone(self.store.desk_book)

        zip_path = self.store.get_zip_path(book_id)
        self.assertIsNotNone(zip_path)
        assert zip_path is not None
        self.assertTrue(zip_path.exists())

        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            self.assertIn("main.tex", names)
            self.assertIn("chapters/cap01.tex", names)
            self.assertIn("memory/memory.json", names)
            self.assertIn("references.bib", names)

        # Archive to shelf
        archived = self.store.archive_desk_book(book_id)
        self.assertEqual(archived["status"], "ARCHIVED")
        self.assertIsNone(self.store.desk_book)
        self.assertTrue(self.store.is_archived(book_id))

        # Archived index persisted to disk
        index_path = self.workspace / "archive" / "index.json"
        self.assertTrue(index_path.exists())
        reloaded = BookStore(workspace_dir=self.workspace)
        self.assertIsNone(reloaded.desk_book)
        self.assertEqual(len(reloaded.archived_books), 1)
        self.assertEqual(reloaded.archived_books[0]["bookId"], book_id)

        # Download still works for archived book
        archived_zip = reloaded.get_zip_path(book_id)
        self.assertIsNotNone(archived_zip)
        assert archived_zip is not None
        self.assertTrue(archived_zip.exists())

    def test_refuse_feedback_on_archived_book(self) -> None:
        book = self.store.create_book_package(
            title="Livro Arquivado",
            summary="Resumo",
            files_dict={"main.tex": "% tex"},
        )
        book_id = book["bookId"]
        self.store.archive_desk_book(book_id)

        with self.assertRaises(ArchivedBookReadOnlyError):
            self.store.assert_feedback_allowed(book_id)

        with self.assertRaises(ArchivedBookReadOnlyError):
            self.store.create_book_package(
                title="Tentativa de Edição",
                summary="Não permitido",
                files_dict={"main.tex": "% edit"},
                book_id=book_id,
            )

    def test_archive_when_desk_empty_raises(self) -> None:
        with self.assertRaises(BookNotFoundError):
            self.store.archive_desk_book()

    def test_book_saved_in_workspace_named_folder_with_writerkit_structure(self) -> None:
        book = self.store.create_book_package(
            title="Aprendizado de Máquina I",
            summary="Livro completo",
            files_dict={
                "main.tex": "\\documentclass{book}\n\\begin{document}\n\\input{chapters/cap01}\n\\end{document}\n",
                "chapters/cap01.tex": "\\chapter{Introdução}\nConteúdo real.\n",
                "memory/memory.json": json.dumps({"project": {"title": "Aprendizado de Máquina I"}}),
                "references.bib": "@book{ref1, title={ML}, year={2026}}\n",
            },
        )

        expected_dir = self.workspace / "Aprendizado de Máquina I"
        self.assertTrue(expected_dir.is_dir())
        self.assertEqual(book["folderName"], "Aprendizado de Máquina I")
        self.assertEqual(Path(book["projectDir"]), expected_dir)

        for folder in WRITERKIT_PROJECT_DIRS:
            self.assertTrue((expected_dir / folder).is_dir(), f"Pasta obrigatória ausente: {folder}")

    def test_template_isolation_faithful_main_tex_and_no_logs(self) -> None:
        project_dir = self.store.init_project_workspace("Aprendizado de Máquina I")
        lapec_template = {
            "LapecBook/lapecbook.cls": (
                "\\NeedsTeXFormat{LaTeX2e}\n"
                "\\ProvidesClass{lapecbook}\n"
                "\\LoadClass{book}\n"
                "\\input{colors.tex}\n"
                "\\newcommand{\\tsbook}[8]{\\title{#1}}\n"
            ),
            "LapecBook/colors.tex": "\\definecolor{primaryMC}{HTML}{182848}\n",
            "LapecBook/apt.tex": (
                "\\documentclass{lapecbook}\n"
                "\\begin{document}\n"
                "\\tsbook{Titulo Antigo}{Autor}{Autor}{2024}{x}{y}{0.0}{IFPI}\n"
                "\\input{Capitulos/01_intro}\n"
                "\\input{Capitulos/02_outro}\n"
                "\\printbibliography{}\n"
                "\\printindex\n"
                "\\end{document}\n"
            ),
            "LapecBook/Capitulos/01_intro.tex": "\\chapter{Exemplo do Template}\n",
            "LapecBook/Old/velho.tex": "% arquivo antigo do template\n",
        }

        info = stage_template_in_project(project_dir, lapec_template)
        self.assertEqual(info["document_class"], "lapecbook")

        # Template files stay strictly under templates/, NEVER mixed at project root or chapters/
        self.assertTrue((project_dir / "templates" / "LapecBook" / "lapecbook.cls").exists())
        self.assertTrue((project_dir / "templates" / "LapecBook" / "Capitulos" / "01_intro.tex").exists())
        self.assertFalse((project_dir / "LapecBook").exists())
        self.assertFalse((project_dir / "Capitulos").exists())
        self.assertFalse((project_dir / "apt.tex").exists())
        self.assertFalse((project_dir / "chapters" / "01_intro.tex").exists())

        # Only .cls/.sty and referenced style helpers (colors.tex) are placed in configs/
        self.assertTrue((project_dir / "configs" / "lapecbook.cls").exists())
        self.assertTrue((project_dir / "configs" / "colors.tex").exists())
        self.assertFalse((project_dir / "configs" / "01_intro.tex").exists())

        # Agent Markdown audit log is NEVER turned into a chapter or embedded in main.tex
        fake_log = (
            "A auto-correção do **Ciclo 2** foi concluída.\n\n"
            "### Correções Aplicadas\n"
            "- Referências validadas em [memory.json](file:///tmp/memory.json) (`UPDATE_CHAPTER_STATE`).\n"
            "- Reference Checker (`scripts/reference_checker.py`): VERIFICADA_E_VALIDA.\n"
        )
        self.assertEqual(split_latex_chapters(fake_log, "Aprendizado de Máquina I"), {})

        bus = EventBus()
        orch = WriterKitOrchestrator(bus, self.store)
        chapters = {
            "chapters/chapter01.tex": "\\chapter{Fundamentos de ML}\nTexto real do capítulo 1.\n",
            "chapters/chapter02.tex": "\\chapter{Regressão}\nTexto real do capítulo 2.\n",
        }
        files = orch._build_latex_files(
            title="Aprendizado de Máquina I",
            chapters_dict=chapters,
            references_bib="@book{bishop2006, title={PRML}, year={2006}}\n",
            memory={"project": {"title": "Aprendizado de Máquina I"}},
            template_files=lapec_template,
            template_info=info,
        )

        # main.tex faithfully follows lapecbook template and has ZERO logs
        main_tex = files["main.tex"]
        self.assertIn("\\documentclass{lapecbook}", main_tex)
        self.assertIn("\\tsbook{Aprendizado de Máquina I}", main_tex)
        self.assertIn("\\input{chapters/chapter01}", main_tex)
        self.assertIn("\\input{chapters/chapter02}", main_tex)
        self.assertNotIn("Capitulos/01_intro", main_tex)
        self.assertIn("\\printbibliography{}", main_tex)
        self.assertIn("\\printindex", main_tex)
        self.assertNotIn("Correções Aplicadas", main_tex)
        self.assertNotIn("STATUS:", main_tex)

        # Root of files dict does NOT contain LapecBook/ mixed in
        self.assertFalse(any(k.startswith("LapecBook/") for k in files.keys()))
        self.assertTrue(any(k.startswith("templates/LapecBook/") for k in files.keys()))

        # extract_clean_main_tex strips leading/trailing log chatter
        noisy_main = f"### Relatório Final\nTudo pronto!\n```latex\n{main_tex}```\nSTATUS: PASSED"
        cleaned = extract_clean_main_tex(noisy_main)
        self.assertIsNotNone(cleaned)
        assert cleaned is not None
        self.assertTrue(cleaned.startswith("\\documentclass{lapecbook}"))
        self.assertTrue(cleaned.endswith("\\end{document}\n"))
        self.assertNotIn("Relatório Final", cleaned)
        self.assertNotIn("STATUS: PASSED", cleaned)

        # build_main_tex_from_template helper check
        rebuilt = build_main_tex_from_template(
            lapec_template["LapecBook/apt.tex"],
            "Aprendizado de Máquina I",
            ["chapters/cap01.tex"],
        )
        self.assertIn("\\documentclass{lapecbook}", rebuilt)
        self.assertIn("\\input{chapters/cap01}", rebuilt)

    def test_revision_sync_fixes_text_only_provider_and_template_gate(self) -> None:
        project_dir = self.store.init_project_workspace("Como instalar Ollama + Llama")
        lapec_template = {
            "LapecBook/lapecbook.cls": (
                "\\ProvidesClass{lapecbook}\n"
                "\\newenvironment{summary}{}{}\n"
                "\\newenvironment{definition}{}{}\n"
            ),
            "LapecBook/Old/tstextbook_old.cls": "\\ProvidesClass{tstextbook_old}\n",
            "LapecBook/apt.tex": "\\documentclass{lapecbook}\n\\begin{document}\n\\input{Capitulos/01_intro}\n\\end{document}\n",
            "LapecBook/Capitulos/01_intro.tex": "\\chapter{Intro}\n\\begin{summary}Exemplo.\\end{summary}\n",
        }
        info = stage_template_in_project(project_dir, lapec_template)
        # Old/ .cls must NOT pollute configs/
        self.assertTrue((project_dir / "configs" / "lapecbook.cls").exists())
        self.assertFalse((project_dir / "configs" / "tstextbook_old.cls").exists())
        self.assertIn("\\begin{summary}", info["sample_chapter_excerpt"])

        # Seed broken chapter & bib on disk (simulating pre-revision state from Ollama)
        broken_chap = (
            "\\chapter{Introdução}\n"
            "\\INPUTCODE{ollama-install}\n"
            "Veja \\cite{fake_key}.\n"
            "\\end{document}\n"
        )
        broken_bib = "@misc{other, title={X}, year={2024}}\n"
        (project_dir / "chapters" / "cap01.tex").write_text(broken_chap, encoding="utf-8")
        (project_dir / "references.bib").write_text(broken_bib, encoding="utf-8")

        ok_before, issues_before = validate_latex_structure(
            {"chapters/cap01.tex": broken_chap},
            template_info=info,
            bib_content=broken_bib,
        )
        self.assertFalse(ok_before)
        joined_issues = "\n".join(issues_before)
        self.assertIn("placeholders não substituídos", joined_issues)
        self.assertIn("\\end{document}", joined_issues)
        self.assertIn("fake_key", joined_issues)
        self.assertIn("Template não seguido", joined_issues)

        # Simulate text-only Revision response (does NOT touch disk directly)
        before_mtimes = WriterKitOrchestrator._snapshot_project_mtimes(project_dir)
        revision_reply = (
            "=== FILE: chapters/cap01.tex ===\n"
            "\\chapter{Introdução ao Ollama}\n"
            "\\begin{summary}\nResumo do capítulo seguindo o template.\n\\end{summary}\n"
            "\\begin{lstlisting}[language=Python]\nprint('ok')\n\\end{lstlisting}\n"
            "Referência verificada \\cite{touvron2023llama}.\n"
            "=== FILE: references.bib ===\n"
            "@article{touvron2023llama,\n"
            "  title={LLaMA: Open and Efficient Foundation Language Models},\n"
            "  author={Touvron, Hugo},\n"
            "  year={2023},\n"
            "  url={https://arxiv.org/abs/2302.13971}\n"
            "}\n"
        )
        updated_chaps, updated_bib = WriterKitOrchestrator._sync_chapters_after_agent(
            project_dir,
            before_mtimes,
            revision_reply,
            {"chapters/cap01.tex": broken_chap},
            broken_bib,
            "Como instalar Ollama + Llama",
        )

        # Disk AND memory must now contain the corrected files!
        self.assertIn("\\begin{summary}", updated_chaps["chapters/cap01.tex"])
        self.assertNotIn("\\INPUTCODE", updated_chaps["chapters/cap01.tex"])
        self.assertNotIn("\\end{document}", updated_chaps["chapters/cap01.tex"])
        self.assertIn("touvron2023llama", updated_bib)
        self.assertEqual(
            (project_dir / "chapters" / "cap01.tex").read_text(encoding="utf-8"),
            updated_chaps["chapters/cap01.tex"],
        )

        # Validation gate now PASSES 100%
        ok_after, issues_after = validate_latex_structure(
            updated_chaps,
            template_info=info,
            bib_content=updated_bib,
        )
        self.assertTrue(ok_after, f"Esperava validação aprovada, mas retornou: {issues_after}")

        # sanitize_chapter_latex strips stray document wrappers
        self.assertEqual(
            sanitize_chapter_latex("\\documentclass{lapecbook}\n\\begin{document}\n\\chapter{A}\n\\end{document}\n"),
            "\\chapter{A}\n",
        )

    def test_sync_works_identically_for_sdk_agy_disk_and_hybrid_modes(self) -> None:
        project_dir = self.store.init_project_workspace("Livro Multi Provedor")
        cap1 = project_dir / "chapters" / "cap01.tex"
        cap2 = project_dir / "chapters" / "cap02.tex"
        bib = project_dir / "references.bib"
        cap1.write_text("\\chapter{Velho 1}\n", encoding="utf-8")
        cap2.write_text("\\chapter{Velho 2}\n", encoding="utf-8")
        bib.write_text("@book{old, title={Old}, year={2020}}\n", encoding="utf-8")

        before = WriterKitOrchestrator._snapshot_project_mtimes(project_dir)

        # Simulate Antigravity SDK / agy CLI hybrid turn:
        # - cap01.tex is edited directly on disk (with a newer mtime)
        # - cap02.tex and references.bib are returned in text
        # - agent chat reply also includes a Markdown summary log that must be ignored for cap01
        cap1.write_text("\\documentclass{lapecbook}\n\\begin{document}\n\\chapter{Novo 1 no Disco}\n\\end{document}\n", encoding="utf-8")
        os.utime(cap1, ns=(before["chapters/cap01.tex"] + 10_000_000, before["chapters/cap01.tex"] + 10_000_000))

        hybrid_reply = (
            "### Correções Aplicadas\n"
            "Editei `chapters/cap01.tex` no disco.\n\n"
            "=== FILE: chapters/cap02.tex ===\n"
            "\\chapter{Novo 2 em Texto}\nConteúdo atualizado.\n"
            "=== FILE: references.bib ===\n"
            "@book{newref, title={New Ref}, year={2025}}\n"
        )
        chaps, out_bib = WriterKitOrchestrator._sync_chapters_after_agent(
            project_dir,
            before,
            hybrid_reply,
            {"chapters/cap01.tex": "\\chapter{Velho 1}\n", "chapters/cap02.tex": "\\chapter{Velho 2}\n"},
            "@book{old, title={Old}, year={2020}}\n",
            "Livro Multi Provedor",
        )

        # cap01 came from disk AND had illegal \documentclass/\begin/\end{document} sanitized
        self.assertEqual(chaps["chapters/cap01.tex"], "\\chapter{Novo 1 no Disco}\n")
        self.assertEqual(cap1.read_text(encoding="utf-8"), "\\chapter{Novo 1 no Disco}\n")
        # cap02 came from text AND was persisted to disk
        self.assertIn("Novo 2 em Texto", chaps["chapters/cap02.tex"])
        self.assertIn("Novo 2 em Texto", cap2.read_text(encoding="utf-8"))
        # references.bib came from text AND was persisted to disk
        self.assertIn("newref", out_bib)
        self.assertIn("newref", bib.read_text(encoding="utf-8"))

    def test_full_writerkit_parity_gates_and_schema(self) -> None:
        # 1. Balanced \lstset extraction + doc-comment guidelines parity with src/templateProcessor.js
        sty = (
            "% Comentário explicando o comando destaque\n"
            "\\newcommand{\\destaque}[1]{\\textbf{#1}}\n"
            "\\lstset{\n"
            "  basicstyle=\\ttfamily,\n"
            "  literate={á}{{\\'a}}1 {ç}{{\\c{c}}}1\n"
            "}\n"
        )
        blocks = extract_balanced_blocks(sty, "lstset")
        self.assertEqual(len(blocks), 1)
        self.assertIn("literate={á}{{\\'a}}1", blocks[0])
        dna = extract_latex_dna_from_files({"configs/style.sty": sty})
        self.assertTrue(any("Referente a \\destaque:" in g for g in dna["guidelines"]))
        self.assertIn("basicstyle=\\ttfamily", dna["listings_config"])

        # 2. Strict memory.schema.json validation (additionalProperties: false)
        mem = build_initial_memory(
            "Livro Rigoroso",
            "Livro Rigoroso",
            config={
                "hasCode": False,
                "bibliographyTypes": ["Livros", "Artigos Científicos"],
                "writingDensity": "Denso (entre 10 e 15 páginas por capítulo)",
            },
        )
        ok_mem, mem_issues = validate_memory_schema(mem)
        self.assertTrue(ok_mem, f"memory inicial inválido: {mem_issues}")

        bad_mem = {**mem, "extra_forbidden": 123}
        ok_bad, _ = validate_memory_schema(bad_mem)
        self.assertFalse(ok_bad)

        # 3. Guardrails: bibliography_types, code_language == Nenhum, broken \ref, writing_density
        chapters = {
            "chapters/cap01.tex": (
                "\\chapter{Teste}\n"
                "Veja a Figura \\ref{fig:inexistente} e \\cite{site_proibido}.\n"
                "\\begin{lstlisting}\nprint(1)\n\\end{lstlisting}\n"
            )
        }
        bib = "@online{site_proibido, title={Blog}, year={2025}, url={https://example.com}}\n"
        ok_gates, gate_issues = validate_latex_structure(chapters, bib_content=bib, memory=mem)
        self.assertFalse(ok_gates)
        joined = "\n".join(gate_issues)
        self.assertIn("Referências cruzadas quebradas", joined)
        self.assertIn("bibliography_types violado", joined)
        self.assertIn("code_language definido como 'Nenhum'", joined)
        self.assertIn("densidade abaixo do esperado", joined)

    def test_tex_missing_notice_audit_report_and_atomic_plan(self) -> None:
        # 1. When no TeX engine is installed, BookStore reports texInstalled=False with install notice
        with patch.object(
            BookStore,
            "detect_tex_environment",
            return_value={k: None for k in ("make", "latexmk", "pdflatex", "xelatex", "lualatex", "biber", "bibtex", "makeindex")},
        ):
            book = self.store.create_book_package(
                title="Livro Sem TeX",
                summary="Teste",
                files_dict={
                    "main.tex": "\\documentclass{book}\n\\begin{document}\nOi\n\\end{document}\n",
                    "chapters/cap01.tex": "\\chapter{Intro}\nTexto.\n",
                    "memory/memory.json": json.dumps(build_initial_memory("Livro Sem TeX", "Teste")),
                },
            )
            self.assertFalse(book["hasPdf"])
            self.assertFalse(book["texInstalled"])
            self.assertIn("TeX", book["pdfCompileNotice"])

        # 2. Archiving generates a full chronological audit_report.md (on disk and inside .zip)
        sample_events = [
            {"timestamp": "2026-12-26T19:00:00+00:00", "type": "AGENT_STATE", "agentId": "planning", "task": "Planejando ementa"},
            {"timestamp": "2026-12-26T19:01:00+00:00", "type": "AGENT_MESSAGE", "from": "planning", "to": "boss", "summary": "Ementa pronta", "fullText": "Ementa completa."},
            {"timestamp": "2026-12-26T19:02:00+00:00", "type": "USER_REPLY_ACK", "text": "Aprovado!"},
        ]
        archived = self.store.archive_desk_book(book["bookId"], audit_events=sample_events)
        self.assertTrue(archived["hasAuditReport"])
        report_path = self.store.get_audit_report_path(book["bookId"])
        self.assertIsNotNone(report_path)
        assert report_path is not None
        report_text = report_path.read_text(encoding="utf-8")
        self.assertIn("Relatório de Auditoria Editorial", report_text)
        self.assertIn("Ementa pronta", report_text)
        self.assertIn("Aprovado!", report_text)

        zip_path = self.store.get_zip_path(book["bookId"])
        assert zip_path is not None
        with zipfile.ZipFile(zip_path, "r") as zf:
            self.assertIn("output/audit_report.md", zf.namelist())

        # 3. Atomic correction plan builder generates direct FIX-XX instructions
        plan = build_atomic_correction_plan(
            [
                "chapters/cap01.tex: placeholders não substituídos encontrados (\\INPUTCODE{demo}).",
                "chapters/cap02.tex: contém \\documentclass, \\begin{document} ou \\end{document} (proibido).",
            ],
            "[ref_fake] FALHA_NA_VERIFICACAO",
        )
        self.assertIn("FIX-01", plan)
        self.assertIn("FIX-02", plan)
        self.assertIn("FIX-03", plan)
        self.assertIn("chapters/cap01.tex", plan)
        self.assertIn("references.bib", plan)


class TestEventBusAndDemoSimulator(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name)
        self.event_bus = EventBus()
        self.book_store = BookStore(workspace_dir=self.workspace)
        self.events: list[dict] = []

        async def _capture(ev: dict) -> None:
            self.events.append(ev)

        self.event_bus.subscribe(_capture)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    async def test_event_bus_ask_user_and_reply(self) -> None:
        async def _reply_soon() -> None:
            await asyncio.sleep(0.01)
            ok = self.event_bus.resolve_user_reply("Aprovado!")
            self.assertTrue(ok)

        replier = asyncio.create_task(_reply_soon())
        answer = await self.event_bus.ask_user("Aprova a ementa?", context="3 capítulos")
        await replier

        self.assertEqual(answer, "Aprovado!")
        self.assertIsNone(self.event_bus.pending_question)
        types = [e["type"] for e in self.events]
        self.assertIn("BOSS_ASK_USER", types)

    async def test_demo_workflow_and_feedback_cycle(self) -> None:
        sim = DemoSimulator(self.event_bus, self.book_store, delay_scale=0.0)

        # Auto-reply as soon as BOSS_ASK_USER is emitted
        async def _auto_reply(ev: dict) -> None:
            if ev.get("type") == "BOSS_ASK_USER":
                self.event_bus.resolve_user_reply(
                    "Sim, pode seguir e incluir exemplos práticos!",
                    ev.get("questionId"),
                )

        self.event_bus.subscribe(_auto_reply)

        book = await sim.run_demo_workflow(topic="Agentes Python em Produção")
        self.assertEqual(book["version"], 1)
        self.assertEqual(book["status"], "ON_DESK")

        # Verify waiting scenario messages occurred
        agent_messages = [
            (e["from"], e["to"]) for e in self.events if e.get("type") == "AGENT_MESSAGE"
        ]
        self.assertIn(("drafting", "code"), agent_messages)
        self.assertIn(("planning", "drafting"), agent_messages)
        self.assertIn(("publication", "boss"), agent_messages)

        # Verify BOOK_READY was emitted
        event_types = [e["type"] for e in self.events]
        self.assertIn("BOSS_ASK_USER", event_types)
        self.assertIn("BOOK_READY", event_types)

        # Verify zip contents
        zip_path = self.book_store.get_zip_path(book["bookId"])
        self.assertIsNotNone(zip_path)
        assert zip_path is not None
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            self.assertIn("main.tex", names)
            self.assertIn("chapters/cap01.tex", names)
            self.assertIn("memory/memory.json", names)
            self.assertIn("references.bib", names)

        # Apply feedback while on desk
        updated = await sim.handle_demo_feedback(
            book["bookId"], "Adicionar seção sobre observabilidade."
        )
        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertEqual(updated["version"], 2)

        files = self.book_store.read_desk_book_files()
        self.assertIn("observabilidade", files["chapters/cap01.tex"])
        memory = json.loads(files["memory/memory.json"])
        schema_ok, schema_issues = validate_memory_schema(memory)
        self.assertTrue(schema_ok, f"memory.json fora do schema: {schema_issues}")
        self.assertTrue(
            any("observabilidade" in str(e.get("notes", "")) for e in memory["decision_log"])
        )

        # Archive book and verify feedback is rejected
        self.book_store.archive_desk_book(book["bookId"])
        rejected = await sim.handle_demo_feedback(book["bookId"], "Tentar editar arquivado")
        self.assertIsNone(rejected)
        notices = [e for e in self.events if e.get("type") == "SYSTEM_NOTICE"]
        self.assertTrue(any("somente leitura" in n["message"] for n in notices))


class TestOrchestratorAndController(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    async def test_loads_real_skills_and_handles_missing_sdk_gracefully(self) -> None:
        skills = load_writerkit_skills()
        self.assertEqual(len(skills), 11)
        self.assertIn("init", skills)
        self.assertIn("chapter", skills)
        self.assertIn("setup", skills)
        self.assertIn("publication", skills)
        self.assertIn("WriterKit", skills["setup"])

        bus = EventBus()
        store = BookStore(workspace_dir=self.workspace)
        captured: list[dict] = []

        async def _cap(ev: dict) -> None:
            captured.append(ev)

        bus.subscribe(_cap)
        orch = WriterKitOrchestrator(bus, store)
        self.assertIn("Technical Accuracy", orch._build_system_instruction("review"))
        self.assertIn("Technical Accuracy", orch._build_system_instruction("validation"))
        self.assertTrue(orch.reference_checker_path.exists())

        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            ready = await orch.verify_sdk_ready()
            self.assertFalse(ready)
            notices = [e for e in captured if e.get("type") == "SYSTEM_NOTICE"]
            self.assertTrue(len(notices) >= 1)
            self.assertIn("GEMINI_API_KEY", notices[-1]["message"])

    async def test_controller_snapshot_and_mode_switch(self) -> None:
        ctrl = EditorialController(workspace_dir=self.workspace, demo_delay_scale=0.0)
        snap = ctrl.snapshot_payload()
        self.assertEqual(snap["type"], "STATE_SNAPSHOT")
        self.assertEqual(snap["mode"], "demo")
        self.assertEqual(len(snap["agents"]), 10)

        health = ctrl.health_payload()
        self.assertEqual(health["status"], "ok")
        self.assertIn("sdkAvailable", health)
        self.assertIn("hasApiKey", health)


if __name__ == "__main__":
    unittest.main()
