"""FastAPI + WebSocket orchestration server for Visual WriterKit."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import asyncio
import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from book_store import ArchivedBookReadOnlyError, BookNotFoundError, BookStore
from demo_simulator import DemoSimulator
from events import EventBus, utc_now_iso
from orchestrator import WriterKitOrchestrator


class EditorialController:
    """Coordinates mode selection, active async workflow tasks, EventBus, and BookStore."""

    def __init__(
        self,
        workspace_dir: Optional[Path] = None,
        demo_delay_scale: float = 1.0,
    ) -> None:
        self.event_bus = EventBus()
        self.book_store = BookStore(workspace_dir=workspace_dir)
        self.orchestrator = WriterKitOrchestrator(self.event_bus, self.book_store)
        self.demo_simulator = DemoSimulator(
            self.event_bus, self.book_store, delay_scale=demo_delay_scale
        )
        self.mode: str = "demo"
        self._active_task: Optional[asyncio.Task[Any]] = None

    @property
    def is_busy(self) -> bool:
        return self._active_task is not None and not self._active_task.done()

    def health_payload(self) -> Dict[str, Any]:
        ollama_models = self.orchestrator.get_ollama_models()
        return {
            "status": "ok",
            "mode": self.mode,
            "sdkAvailable": self.orchestrator.sdk_available,
            "agyAvailable": self.orchestrator.agy_available,
            "ollamaAvailable": len(ollama_models) > 0,
            "ollamaModels": ollama_models,
            "ollamaModel": self.orchestrator.ollama_model,
            "hasApiKey": self.orchestrator.has_api_key,
        }

    def snapshot_payload(self) -> Dict[str, Any]:
        ollama_models = self.orchestrator.get_ollama_models()
        return {
            "type": "STATE_SNAPSHOT",
            "timestamp": utc_now_iso(),
            "mode": self.mode,
            "sdkAvailable": self.orchestrator.sdk_available,
            "agyAvailable": self.orchestrator.agy_available,
            "ollamaAvailable": len(ollama_models) > 0,
            "ollamaModels": ollama_models,
            "ollamaModel": self.orchestrator.ollama_model,
            "hasApiKey": self.orchestrator.has_api_key,
            "busy": self.is_busy,
            "agents": self.event_bus.agents,
            "pendingQuestion": self.event_bus.pending_question,
            "coffeeBreak": self.event_bus.coffee_break,
            "deskBook": self.book_store.desk_book,
            "archivedBooks": self.book_store.archived_books,
            "logs": self.event_bus.logs,
        }

    def _launch_task(self, coro: Any) -> bool:
        if self.is_busy:
            return False
        self._active_task = asyncio.create_task(coro)
        return True

    async def _run_simulated_coffee_break(self, pause_seconds: int) -> None:
        resume_dt = datetime.now(timezone.utc) + timedelta(seconds=pause_seconds)
        raw_error = f"429 RESOURCE_EXHAUSTED: Quota exceeded for Antigravity model. Please retry in {pause_seconds}s."
        msg = (
            f"### ☕ Limite de tokens / cota exaurido (`RESOURCE_EXHAUSTED`)\n\n"
            f"Simulação de limite de cota acionada para teste da Cafeteria.\n\n"
            f"> **Retorno do Antigravity:** `{raw_error}`\n\n"
            f"Toda a equipe foi para a **Cafeteria** por **{pause_seconds} segundos**."
        )
        await self.event_bus.start_coffee_break(
            pause_seconds=pause_seconds,
            resume_at=resume_dt.isoformat(),
            raw_error=raw_error,
            message=msg,
            agent_id="boss",
        )
        await asyncio.sleep(pause_seconds)
        await self.event_bus.end_coffee_break(
            "☕ Pausa na Cafeteria concluída! A equipe está voltando às mesas."
        )

    async def handle_ws_message(self, data: Dict[str, Any]) -> None:
        msg_type = data.get("type")

        if msg_type == "SET_MODE":
            requested_mode = str(data.get("mode", "")).strip().lower()
            if requested_mode not in {"demo", "sdk", "agy", "ollama"}:
                await self.event_bus.system_notice(
                    f"Modo inválido '{requested_mode}'. Use 'demo', 'sdk', 'agy' ou 'ollama'.",
                    level="warning",
                )
                return
            self.mode = requested_mode
            if self.mode in {"sdk", "agy", "ollama"}:
                self.orchestrator.provider = self.mode
            ollama_models = (
                await asyncio.to_thread(self.orchestrator.get_ollama_models)
                if self.mode == "ollama"
                else []
            )
            await self.event_bus.emit(
                {
                    "type": "MODE_CHANGED",
                    "mode": self.mode,
                    "sdkAvailable": self.orchestrator.sdk_available,
                    "agyAvailable": self.orchestrator.agy_available,
                    "ollamaAvailable": len(ollama_models) > 0,
                    "ollamaModels": ollama_models,
                    "ollamaModel": self.orchestrator.ollama_model,
                    "hasApiKey": self.orchestrator.has_api_key,
                }
            )
            if self.mode in {"sdk", "agy", "ollama"}:
                await self.orchestrator.verify_provider_ready(self.mode)
            return

        if msg_type == "SET_OLLAMA_MODEL":
            model = str(data.get("model") or "").strip()
            url = str(data.get("url") or "").strip()
            if url:
                self.orchestrator.ollama_url = url.rstrip("/")
            if model:
                self.orchestrator.ollama_model = model
                await self.event_bus.system_notice(
                    f"🦙 Modelo Ollama definido para: `{model}`.", level="info"
                )
            return

        if msg_type == "USER_REPLY":
            reply_text = str(
                data.get("text") or data.get("reply") or data.get("message") or ""
            ).strip()
            question_id = data.get("questionId")
            if not reply_text:
                await self.event_bus.system_notice(
                    "Resposta vazia ignorada.", level="warning"
                )
                return
            resolved = self.event_bus.resolve_user_reply(reply_text, question_id)
            if resolved:
                await self.event_bus.emit(
                    {
                        "type": "USER_REPLY_ACK",
                        "questionId": question_id,
                        "text": reply_text,
                    }
                )
            else:
                await self.event_bus.system_notice(
                    "Não há pergunta pendente do Chefe no momento.", level="info"
                )
            return

        if msg_type == "TRIGGER_COFFEE_BREAK":
            pause_seconds = max(5, min(300, int(data.get("pauseSeconds", 20))))
            asyncio.create_task(self._run_simulated_coffee_break(pause_seconds))
            return

        if msg_type == "TRIGGER_DEMO":
            config = data.get("config") if isinstance(data.get("config"), dict) else None
            topic = str(
                data.get("topic")
                or (config.get("bookTitle") if config else "")
                or data.get("text")
                or data.get("prompt")
                or ""
            ).strip() or None
            if not self._launch_task(
                self.demo_simulator.run_demo_workflow(topic=topic, config=config)
            ):
                await self.event_bus.system_notice(
                    "A editora já está executando um fluxo. Aguarde a conclusão ou responda ao Chefe.",
                    level="warning",
                )
            return

        if msg_type == "USER_COMMAND":
            config = data.get("config") if isinstance(data.get("config"), dict) else None
            text = str(
                data.get("text")
                or (config.get("bookTitle") if config else "")
                or data.get("prompt")
                or data.get("message")
                or ""
            ).strip()
            if not text:
                await self.event_bus.system_notice(
                    "Envie um pedido de livro não vazio.", level="warning"
                )
                return

            if self.mode in {"sdk", "agy", "ollama"}:
                self.orchestrator.provider = self.mode
                if not await self.orchestrator.verify_provider_ready(self.mode):
                    return
                started = self._launch_task(
                    self.orchestrator.run_book_workflow(text, config=config)
                )
            else:
                started = self._launch_task(
                    self.demo_simulator.run_demo_workflow(topic=text, config=config)
                )

            if not started:
                await self.event_bus.system_notice(
                    "A editora já está trabalhando em um livro. Aguarde a conclusão atual.",
                    level="warning",
                )
            return

        if msg_type == "USER_BOOK_FEEDBACK":
            book_id = str(data.get("bookId") or "").strip()
            if not book_id and self.book_store.desk_book:
                book_id = self.book_store.desk_book["bookId"]
            comment = str(
                data.get("comment") or data.get("text") or data.get("feedback") or ""
            ).strip()
            if not comment:
                await self.event_bus.system_notice(
                    "Escreva um comentário para solicitar revisão no livro da mesa.",
                    level="warning",
                )
                return

            try:
                self.book_store.assert_feedback_allowed(book_id)
            except (ArchivedBookReadOnlyError, BookNotFoundError) as exc:
                await self.event_bus.system_notice(str(exc), level="warning")
                return

            if self.mode in {"sdk", "agy", "ollama"}:
                self.orchestrator.provider = self.mode
                if not await self.orchestrator.verify_provider_ready(self.mode):
                    return
                started = self._launch_task(
                    self.orchestrator.handle_book_feedback(book_id, comment)
                )
            else:
                started = self._launch_task(
                    self.demo_simulator.handle_demo_feedback(book_id, comment)
                )

            if not started:
                await self.event_bus.system_notice(
                    "A editora já está processando uma tarefa no momento.",
                    level="warning",
                )
            return

        if msg_type == "USER_APPROVE_ARCHIVE":
            book_id = data.get("bookId")
            try:
                archived = self.book_store.archive_desk_book(
                    book_id=book_id,
                    audit_events=list(self.event_bus.audit_timeline),
                )
            except (ArchivedBookReadOnlyError, BookNotFoundError) as exc:
                await self.event_bus.system_notice(str(exc), level="warning")
                return

            await self.event_bus.emit(
                {
                    "type": "BOOK_ARCHIVED",
                    "book": archived,
                    "archivedBooks": self.book_store.archived_books,
                }
            )
            return

        await self.event_bus.system_notice(
            f"Evento WebSocket desconhecido: {msg_type}", level="warning"
        )


def create_app(
    workspace_dir: Optional[Path] = None,
    demo_delay_scale: float = 1.0,
) -> FastAPI:
    app = FastAPI(title="Visual WriterKit Backend", version="1.0.0")
    controller = EditorialController(
        workspace_dir=workspace_dir, demo_delay_scale=demo_delay_scale
    )
    app.state.controller = controller

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8765",
            "http://127.0.0.1:8765",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    async def get_health() -> Dict[str, Any]:
        return controller.health_payload()

    @app.get("/api/ollama/models")
    async def get_ollama_models() -> Dict[str, Any]:
        models = await asyncio.to_thread(controller.orchestrator.get_ollama_models)
        return {
            "available": len(models) > 0,
            "url": controller.orchestrator.ollama_url,
            "models": models,
            "selectedModel": controller.orchestrator.ollama_model,
        }

    @app.get("/api/books/{book_id}/download")
    async def download_book(book_id: str) -> FileResponse:
        zip_path = controller.book_store.get_zip_path(book_id)
        if zip_path is None or not zip_path.exists():
            raise HTTPException(
                status_code=404, detail=f"Pacote do livro '{book_id}' não encontrado."
            )
        return FileResponse(
            path=str(zip_path),
            media_type="application/zip",
            filename=f"{book_id}.zip",
        )

    @app.get("/api/books/{book_id}/pdf")
    async def view_book_pdf(book_id: str) -> FileResponse:
        pdf_path = controller.book_store.get_pdf_path(book_id)
        if pdf_path is None or not pdf_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"PDF compilado do livro '{book_id}' não disponível. Instale um ambiente TeX (TeX Live / MiKTeX) para compilar.",
            )
        return FileResponse(
            path=str(pdf_path),
            media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{book_id}.pdf"'},
        )

    @app.get("/api/books/{book_id}/audit-report")
    async def get_audit_report(book_id: str, download: int = 0) -> Any:
        report_path = controller.book_store.get_audit_report_path(book_id)
        if report_path is None or not report_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Relatório de auditoria do livro '{book_id}' não encontrado.",
            )
        if download:
            return FileResponse(
                path=str(report_path),
                media_type="text/markdown; charset=utf-8",
                filename=f"{book_id}-audit-report.md",
            )
        return {
            "bookId": book_id,
            "markdown": report_path.read_text(encoding="utf-8", errors="replace"),
            "downloadUrl": f"/api/books/{book_id}/audit-report?download=1",
        }

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()

        async def _send_event(event: Dict[str, Any]) -> None:
            await websocket.send_json(event)

        controller.event_bus.subscribe(_send_event)
        try:
            await websocket.send_json(controller.snapshot_payload())
            while True:
                payload = await websocket.receive_json()
                if isinstance(payload, dict):
                    await controller.handle_ws_message(payload)
        except WebSocketDisconnect:
            pass
        finally:
            controller.event_bus.unsubscribe(_send_event)

    frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if frontend_dist.exists() and frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("WRITERKIT_PORT", "8765"))
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=False)
