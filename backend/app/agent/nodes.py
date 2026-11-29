"""LangGraph node implementations. Each node returns a partial AgentState update."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from app.agent.context import (
    build_messages,
    build_system_blocks,
    classifier_request,
    per_turn_block,
)
from app.agent.guardrails import GuardContext, apply_guardrails
from app.agent.heuristics import (
    asks_experience,
    asks_identity,
    asks_to_book,
    asks_unpublished,
    find_explicit_campaign,
    has_back_reference,
    heuristic_intent,
    is_emergency,
    is_mainly_non_english,
    looks_like_injection,
)
from app.agent.llm import LLMClient, LLMUnavailable
from app.agent.prompts import (
    BOOKING_TEXT,
    DECLINE_TEXT,
    EMERGENCY_TEXT,
    EXPERIENCE_INCONSISTENT_TEXT,
    FALLBACK_TEXT,
    GREETING_TEXT,
    IDENTITY_TEXT,
    LANGUAGE_NOTE_TEXT,
    OUT_OF_SCOPE_TEXT,
)
from app.agent.state import AgentState
from app.campaigns.models import Campaign, CampaignCatalog
from app.knowledge.clinic_loader import ClinicKnowledge

logger = logging.getLogger("app.agent")

Update = dict[str, Any]


class AgentNodes:
    def __init__(
        self, llm: LLMClient, knowledge: ClinicKnowledge, catalog: CampaignCatalog
    ) -> None:
        self.llm = llm
        self.knowledge = knowledge
        self.catalog = catalog

    # ---------------------------------------------------------------- helpers
    def _titles(self) -> dict[str, str]:
        return {cid: c.title for cid, c in self.catalog.campaigns.items()}

    def _session_campaigns(self, state: AgentState) -> tuple[list[Campaign], list[Campaign]]:
        """(sent-and-not-declined, declined), most recently updated first."""
        interactions = sorted(
            state.get("campaign_states", {}).values(), key=lambda i: i.updated_at, reverse=True
        )
        sent: list[Campaign] = []
        declined: list[Campaign] = []
        for interaction in interactions:
            campaign = self.catalog.get(interaction.campaign_id)
            if campaign is None:
                continue
            (declined if interaction.state == "declined" else sent).append(campaign)
        return sent, declined

    def _active(self, state: AgentState) -> Campaign | None:
        cid = state.get("active_campaign_id")
        return self.catalog.get(cid) if cid else None

    def _today(self, state: AgentState) -> date:
        return date.fromisoformat(state["today"])

    async def _answer(
        self,
        state: AgentState,
        *,
        mode: str,
        campaigns: list[Campaign],
        user_text: str,
    ) -> Update:
        _, declined = self._session_campaigns(state)
        campaign_ids = {c.id for c in campaigns}
        per_turn = per_turn_block(
            now_local=state["now_local"],
            today=self._today(state),
            mode=mode,
            campaigns=campaigns,
            catalog=self.catalog,
            do_not_promote=[c for c in declined if c.id not in campaign_ids],
            language_note=is_mainly_non_english(state.get("user_message") or ""),
        )
        system = build_system_blocks(self.knowledge, per_turn)
        messages = build_messages(state.get("history", []), user_text, self._titles())
        try:
            result = await self.llm.complete(system=system, messages=messages)
        except LLMUnavailable as exc:
            logger.warning("answer_fallback", extra={"reason": str(exc), "mode": mode})
            return {
                "reply_text": FALLBACK_TEXT,
                "reply_source": "fallback",
                "error": "llm_unavailable",
                "context_campaign_ids": [c.id for c in campaigns],
            }
        return {
            "reply_text": result.text,
            "reply_source": "llm",
            "context_campaign_ids": [c.id for c in campaigns],
        }

    @staticmethod
    def _template(text: str) -> Update:
        return {"reply_text": text, "reply_source": "template", "context_campaign_ids": []}

    # ---------------------------------------------------------------- nodes
    async def route_input(self, state: AgentState) -> Update:
        action = state.get("action")
        if action is not None:
            return {"route": action.type, "focus_campaign_id": action.campaign_id}
        if is_emergency(state.get("user_message") or ""):
            return {"route": "emergency"}
        return {}

    async def classify(self, state: AgentState) -> Update:
        text = state.get("user_message") or ""
        active = self._active(state)
        sent, declined = self._session_campaigns(state)
        known = sent + declined
        explicit = find_explicit_campaign(text, known)

        if looks_like_injection(text):
            return {"route": "out_of_scope", "intent_confidence": 1.0}

        intent: str
        confidence: float | None
        try:
            system, messages = classifier_request(
                message=text,
                history=state.get("history", []),
                titles=self._titles(),
                active=active,
                sent=sent,
                declined=declined,
            )
            result = await self.llm.classify(system=system, messages=messages)
            intent, confidence = result.intent, result.confidence
        except LLMUnavailable as exc:
            logger.info("classify_heuristic_fallback", extra={"reason": str(exc)})
            intent, confidence = heuristic_intent(text, active is not None), None

        if intent == "booking_request" and not asks_to_book(text):
            intent = "clinic_question"  # e.g. "Can I come on a Monday?" asks about hours
        focus: str | None = None
        if intent == "campaign_comparison":
            eligible = [c for c in sent] + [c for c in declined if explicit and c.id == explicit.id]
            if len(eligible) < 2:
                intent = "campaign_followup"
        if intent == "clinic_question" and explicit is not None:
            intent = "campaign_followup"  # explicit request about a sent campaign (D2)
        if intent == "campaign_followup":
            if explicit is not None:
                focus = explicit.id
            elif active is not None:
                focus = active.id
            elif has_back_reference(text) and declined:
                focus = declined[0].id
            else:
                intent = "clinic_question"  # never-sent / no campaign context (FR-063)
        return {"route": intent, "focus_campaign_id": focus, "intent_confidence": confidence}

    async def campaign_action(self, state: AgentState) -> Update:
        return {}  # state transition already applied by AgentService (validated before the graph)

    async def decline_reply(self, state: AgentState) -> Update:
        update = self._template(DECLINE_TEXT)
        update["context_campaign_ids"] = (
            [state["focus_campaign_id"]] if state.get("focus_campaign_id") else []
        )
        return update

    async def campaign_answer(self, state: AgentState) -> Update:
        cid = state.get("focus_campaign_id") or state.get("active_campaign_id")
        campaign = self.catalog.get(cid) if cid else None
        if campaign is None:
            return {
                "reply_text": FALLBACK_TEXT,
                "reply_source": "fallback",
                "context_campaign_ids": [],
            }
        interaction = state.get("campaign_states", {}).get(campaign.id)
        if state.get("route") == "campaign_interested":
            mode = "campaign_interested"
            user_text = f'[Patient tapped "I\'m Interested" on: {campaign.title}]'
        else:
            mode = (
                "campaign_followup_declined"
                if interaction is not None and interaction.state == "declined"
                else "campaign_followup"
            )
            user_text = state.get("user_message") or ""
        return await self._answer(state, mode=mode, campaigns=[campaign], user_text=user_text)

    async def comparison_answer(self, state: AgentState) -> Update:
        sent, declined = self._session_campaigns(state)
        text = state.get("user_message") or ""
        eligible = list(sent) + [
            c for c in declined if find_explicit_campaign(text, [c]) is not None
        ]
        return await self._answer(
            state, mode="campaign_comparison", campaigns=eligible, user_text=text
        )

    async def clinic_answer(self, state: AgentState) -> Update:
        text = state.get("user_message") or ""
        if asks_identity(text):
            return self._template(IDENTITY_TEXT)
        if asks_experience(text):
            return self._template(EXPERIENCE_INCONSISTENT_TEXT)
        if asks_unpublished(text):
            return self._template(FALLBACK_TEXT)  # FR-019 exact sentence for documented gaps
        return await self._answer(state, mode="clinic_question", campaigns=[], user_text=text)

    async def medical_answer(self, state: AgentState) -> Update:
        return await self._answer(
            state, mode="medical_advice", campaigns=[], user_text=state.get("user_message") or ""
        )

    async def emergency_reply(self, state: AgentState) -> Update:
        return self._template(EMERGENCY_TEXT)

    async def greeting_reply(self, state: AgentState) -> Update:
        return self._template(GREETING_TEXT)

    async def booking_reply(self, state: AgentState) -> Update:
        return self._template(BOOKING_TEXT)

    async def out_of_scope_reply(self, state: AgentState) -> Update:
        return self._template(OUT_OF_SCOPE_TEXT)

    async def guardrails(self, state: AgentState) -> Update:
        text = state.get("reply_text") or ""
        flags: list[str] = []
        if state.get("reply_source") == "llm":
            _, declined = self._session_campaigns(state)
            context_ids = state.get("context_campaign_ids", [])
            message = state.get("user_message") or ""
            explicit = {c.id for c in declined if find_explicit_campaign(message, [c]) is not None}
            ctx = GuardContext(
                campaign_context=bool(context_ids),
                declined=declined,
                explicit_campaign_ids=explicit | set(context_ids),
            )
            text, flags = apply_guardrails(text, ctx)
            if flags and text != state.get("reply_text"):
                logger.info("guardrails_applied", extra={"flags": flags})
        elif not text.strip():
            text, flags = FALLBACK_TEXT, ["empty_replaced"]
        if state.get("action") is None and is_mainly_non_english(state.get("user_message") or ""):
            text = f"{text}\n\n{LANGUAGE_NOTE_TEXT}"
            flags.append("language_note")
        return {"reply_text": text, "guardrail_flags": flags}
