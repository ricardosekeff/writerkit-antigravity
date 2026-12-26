"""Event bus and shared state primitives for Visual WriterKit."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional, Set
import uuid

AGENT_IDS: List[str] = [
    "boss",
    "setup",
    "planning",
    "drafting",
    "code",
    "integration",
    "review",
    "validation",
    "revision",
    "publication",
]

SPECIALIST_IDS: List[str] = [aid for aid in AGENT_IDS if aid != "boss"]

AGENT_LABELS: Dict[str, str] = {
    "boss": "Heitor (Chefe)",
    "setup": "Carlos (Setup)",
    "planning": "Mariana (Planejamento)",
    "drafting": "Rafael (Redação)",
    "code": "Larissa (Código)",
    "integration": "Beatriz (Integração)",
    "review": "Camila (Revisão)",
    "validation": "Gabriel (Validação)",
    "revision": "Tiago (Refinamento)",
    "publication": "Helena (Publicação)",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EventBus:
    """Broadcasts structured orchestration events to WebSocket subscribers and tracks live state."""

    def __init__(self, max_logs: int = 120) -> None:
        self._subscribers: Set[Callable[[Dict[str, Any]], Coroutine[Any, Any, None]]] = set()
        self._max_logs = max_logs
        self.logs: List[Dict[str, Any]] = []
        self.audit_timeline: List[Dict[str, Any]] = []
        self.agents: Dict[str, Dict[str, Any]] = {
            aid: {
                "id": aid,
                "label": AGENT_LABELS.get(aid, aid),
                "state": "IDLE_AT_DESK",
                "task": "",
                "thought": "",
            }
            for aid in AGENT_IDS
        }
        self.pending_question: Optional[Dict[str, Any]] = None
        self.coffee_break: Optional[Dict[str, Any]] = None
        self._pending_future: Optional[asyncio.Future[str]] = None

    def subscribe(
        self, callback: Callable[[Dict[str, Any]], Coroutine[Any, Any, None]]
    ) -> None:
        self._subscribers.add(callback)

    def unsubscribe(
        self, callback: Callable[[Dict[str, Any]], Coroutine[Any, Any, None]]
    ) -> None:
        self._subscribers.discard(callback)

    async def emit(self, event: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"timestamp": utc_now_iso(), **event}
        event_type = payload.get("type")

        if event_type == "AGENT_STATE":
            agent_id = payload.get("agentId")
            if agent_id in self.agents:
                self.agents[agent_id]["state"] = payload.get("state", "IDLE_AT_DESK")
                self.agents[agent_id]["task"] = payload.get("task", "")
                if payload.get("state") == "IDLE_AT_DESK":
                    self.agents[agent_id]["thought"] = ""
        elif event_type == "AGENT_THOUGHT":
            agent_id = payload.get("agentId")
            if agent_id in self.agents:
                self.agents[agent_id]["thought"] = payload.get("thought", "")

        if event_type in {
            "AGENT_MESSAGE",
            "BOSS_ASK_USER",
            "BOOK_READY",
            "BOOK_ARCHIVED",
            "SYSTEM_NOTICE",
            "USER_REPLY_ACK",
            "COFFEE_BREAK_START",
            "COFFEE_BREAK_END",
        }:
            self.logs.append(payload)
            if len(self.logs) > self._max_logs:
                self.logs = self.logs[-self._max_logs :]
            self.audit_timeline.append(payload)
        elif event_type == "AGENT_STATE" and payload.get("task"):
            self.audit_timeline.append(payload)

        dead: List[Callable[[Dict[str, Any]], Coroutine[Any, Any, None]]] = []
        for sub in list(self._subscribers):
            try:
                await sub(payload)
            except Exception:
                dead.append(sub)
        for sub in dead:
            self._subscribers.discard(sub)
        return payload

    async def set_agent_state(
        self, agent_id: str, state: str, task: str = ""
    ) -> Dict[str, Any]:
        return await self.emit(
            {
                "type": "AGENT_STATE",
                "agentId": agent_id,
                "state": state,
                "task": task,
            }
        )

    async def send_agent_thought(
        self,
        agent_id: str,
        thought: str,
        kind: str = "thought",
    ) -> Dict[str, Any]:
        """Stream live reasoning or tool-call progress for an agent while working."""
        return await self.emit(
            {
                "type": "AGENT_THOUGHT",
                "agentId": agent_id,
                "thought": thought,
                "kind": kind,
            }
        )

    async def send_agent_message(
        self,
        sender: str,
        recipient: str,
        summary: str,
        full_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        return await self.emit(
            {
                "type": "AGENT_MESSAGE",
                "from": sender,
                "to": recipient,
                "summary": summary,
                "fullText": full_text if full_text is not None else summary,
            }
        )

    async def system_notice(
        self, message: str, level: str = "info"
    ) -> Dict[str, Any]:
        return await self.emit(
            {
                "type": "SYSTEM_NOTICE",
                "level": level,
                "message": message,
            }
        )

    def clear_audit_timeline(self) -> None:
        self.audit_timeline.clear()

    async def ask_user(
        self,
        question: str,
        context: str = "",
        template_preview: Optional[Dict[str, Any]] = None,
        inspection: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Pause orchestration until the user sends a USER_REPLY."""
        loop = asyncio.get_running_loop()
        if self._pending_future is not None and not self._pending_future.done():
            self._pending_future.cancel()

        question_id = f"q-{uuid.uuid4().hex[:8]}"
        future: asyncio.Future[str] = loop.create_future()
        self._pending_future = future
        self.pending_question = {
            "questionId": question_id,
            "question": question,
            "context": context,
            "templatePreview": template_preview,
            "inspection": inspection,
        }

        await self.emit(
            {
                "type": "BOSS_ASK_USER",
                "questionId": question_id,
                "question": question,
                "context": context,
                "templatePreview": template_preview,
                "inspection": inspection,
            }
        )

        try:
            answer = await future
            return answer
        finally:
            if self._pending_future is future:
                self._pending_future = None
                self.pending_question = None

    def resolve_user_reply(
        self, reply_text: str, question_id: Optional[str] = None
    ) -> bool:
        """Resolve an active BOSS_ASK_USER future with the user's reply."""
        if self._pending_future is None or self._pending_future.done():
            return False
        if (
            question_id
            and self.pending_question
            and self.pending_question.get("questionId") != question_id
        ):
            return False
        self._pending_future.set_result(reply_text)
        return True

    def cancel_pending_question(self) -> None:
        if self._pending_future is not None and not self._pending_future.done():
            self._pending_future.cancel()
        self._pending_future = None
        self.pending_question = None

    async def start_coffee_break(
        self,
        pause_seconds: Optional[int],
        resume_at: Optional[str],
        raw_error: str,
        message: str,
        agent_id: str = "boss",
        is_exact: bool = True,
    ) -> Dict[str, Any]:
        self.coffee_break = {
            "active": True,
            "reason": "RESOURCE_EXHAUSTED",
            "agentId": agent_id,
            "pauseSeconds": pause_seconds,
            "resumeAt": resume_at,
            "isExact": is_exact,
            "rawError": raw_error,
            "message": message,
        }
        return await self.emit(
            {
                "type": "COFFEE_BREAK_START",
                **self.coffee_break,
            }
        )

    async def end_coffee_break(
        self, message: str = "Pausa encerrada! A equipe voltou às mesas."
    ) -> Dict[str, Any]:
        self.coffee_break = None
        return await self.emit(
            {
                "type": "COFFEE_BREAK_END",
                "message": message,
            }
        )

    async def reset_all_agents_idle(self) -> None:
        for aid in AGENT_IDS:
            await self.set_agent_state(aid, "IDLE_AT_DESK", "")
