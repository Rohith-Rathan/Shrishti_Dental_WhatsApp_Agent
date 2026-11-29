"""AgentService: lock session -> build state -> run graph under a deadline -> persist (plan)."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.agent.graph import build_graph
from app.agent.llm import LLMClient
from app.agent.nodes import AgentNodes
from app.agent.prompts import FALLBACK_TEXT
from app.agent.state import AgentState, CampaignAction
from app.campaigns.models import CampaignCatalog
from app.campaigns.service import apply_action
from app.config import Settings
from app.errors import SessionExpired
from app.knowledge.clinic_loader import ClinicKnowledge
from app.logging_config import session_prefix
from app.sessions.models import SessionMessage
from app.sessions.store import SessionStore

logger = logging.getLogger("app.agent.service")
IST = ZoneInfo("Asia/Kolkata")


@dataclass
class TurnResult:
    session_id: str
    user_message: SessionMessage
    reply: SessionMessage
    reply_source: str
    route: str
    active_campaign_id: str | None
    campaign_states: dict[str, str]
    session_created: bool
    guardrail_flags: list[str] = field(default_factory=list)


class AgentService:
    def __init__(
        self,
        *,
        settings: Settings,
        store: SessionStore,
        knowledge: ClinicKnowledge,
        catalog: CampaignCatalog,
        llm: LLMClient,
        clock: Any = None,
    ) -> None:
        self.settings = settings
        self.store = store
        self.catalog = catalog
        self.graph = build_graph(AgentNodes(llm, knowledge, catalog))
        self._clock = clock or (lambda: datetime.now(IST))

    async def handle_turn(
        self,
        *,
        session_id: str,
        message: str | None = None,
        action: CampaignAction | None = None,
        client_message_id: str | None = None,
    ) -> TurnResult:
        started = time.perf_counter()
        async with self.store.lock(session_id):
            existing = self.store.get(session_id)
            if action is not None and existing is None:
                raise SessionExpired()  # FR-047: never create a session from a stale button
            if existing is not None:
                session, created = existing, False
            else:
                session, created = self.store.get_or_create(session_id)

            history = list(session.messages[-self.settings.llm_history_turns :])
            if action is not None:
                button = apply_action(session, action, self.catalog)
                user_msg = SessionMessage(
                    role="patient",
                    kind="campaign_reply",
                    text=button.label,
                    campaign_id=action.campaign_id,
                    client_message_id=client_message_id,
                )
            else:
                user_msg = SessionMessage(
                    role="patient",
                    kind="text",
                    text=message or "",
                    client_message_id=client_message_id,
                )

            now = self._clock()
            state: AgentState = {
                "session_id": session_id,
                "now_local": now.strftime("%A %d %B %Y, %I:%M %p IST"),
                "today": now.date().isoformat(),
                "user_message": message,
                "action": action,
                "history": history,
                "active_campaign_id": session.active_campaign_id,
                "campaign_states": session.campaign_states,
                "context_campaign_ids": [],
                "guardrail_flags": [],
                "error": None,
            }
            try:
                result: dict[str, Any] = await asyncio.wait_for(
                    self.graph.ainvoke(state), timeout=self.settings.turn_deadline_seconds
                )
            except TimeoutError:
                logger.warning(
                    "turn_deadline_exceeded", extra={"session": session_prefix(session_id)}
                )
                result = {
                    **state,
                    "reply_text": FALLBACK_TEXT,
                    "reply_source": "fallback",
                    "route": state.get("route", "clinic_question"),
                    "error": "deadline",
                }
            except Exception:
                logger.exception("turn_failed", extra={"session": session_prefix(session_id)})
                result = {
                    **state,
                    "reply_text": FALLBACK_TEXT,
                    "reply_source": "fallback",
                    "route": "clinic_question",
                    "error": "internal",
                }

            route = str(result.get("route") or "clinic_question")
            context_ids = result.get("context_campaign_ids") or []
            reply = SessionMessage(
                role="clinic",
                kind="text",
                text=result.get("reply_text") or FALLBACK_TEXT,
                campaign_id=context_ids[0] if len(context_ids) == 1 else None,
                route=route,
            )
            session.messages.extend([user_msg, reply])
            session.touch()
            self.store.save(session)

            logger.info(
                "turn",
                extra={
                    "session": session_prefix(session_id),
                    "route": route,
                    "source": result.get("reply_source"),
                    "flags": result.get("guardrail_flags"),
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    **({"message": message} if self.settings.log_message_content else {}),
                },
            )
            return TurnResult(
                session_id=session_id,
                user_message=user_msg,
                reply=reply,
                reply_source=str(result.get("reply_source") or "fallback"),
                route=route,
                active_campaign_id=session.active_campaign_id,
                campaign_states=session.state_map(),
                session_created=created,
                guardrail_flags=list(result.get("guardrail_flags") or []),
            )
