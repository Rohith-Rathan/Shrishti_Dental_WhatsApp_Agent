"""Per-request LangGraph state (DM §3). The graph keeps no memory between requests."""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field

from app.sessions.models import CampaignInteraction, SessionMessage

Route = Literal[
    "campaign_interested",
    "campaign_not_interested",
    "campaign_followup",
    "campaign_comparison",
    "clinic_question",
    "medical_advice",
    "emergency",
    "booking_request",
    "greeting",
    "out_of_scope",
]
ROUTES: tuple[str, ...] = Route.__args__  # type: ignore[attr-defined]

ReplySource = Literal["llm", "template", "fallback"]


class CampaignAction(BaseModel):
    type: Literal["campaign_interested", "campaign_not_interested"]
    campaign_id: str = Field(min_length=1, max_length=64)
    message_id: str = Field(min_length=1, max_length=64)

    model_config = {"extra": "forbid"}


class AgentState(TypedDict, total=False):
    session_id: str
    now_local: str
    today: str  # ISO date in Asia/Kolkata
    user_message: str | None
    action: CampaignAction | None
    history: list[SessionMessage]
    active_campaign_id: str | None
    campaign_states: dict[str, CampaignInteraction]
    route: Route
    intent_confidence: float | None
    focus_campaign_id: str | None  # campaign explicitly referenced by the patient (D2)
    context_campaign_ids: list[str]
    reply_text: str
    reply_source: ReplySource
    guardrail_flags: list[str]
    error: str | None
