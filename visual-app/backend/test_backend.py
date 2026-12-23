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

from book_store import ArchivedBookReadOnlyError, BookNotFoundError, BookStore
from demo_simulator import DemoSimulator
from events import EventBus
from orchestrator import WriterKitOrchestrator, load_writerkit_skills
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
        self.assertEqual(memory["version"], 2)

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
