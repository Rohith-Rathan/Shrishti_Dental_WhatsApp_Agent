"""Per-session conversation state (DM §2)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field
from ulid import ULID

Role = Literal["patient", "clinic"]
MessageKind = Literal["text", "campaign", "campaign_reply"]
InteractionState = Literal["sent", "interested", "declined"]


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_message_id() -> str:
    return f"msg_{ULID()}"


class SessionMessage(BaseModel):
    id: str = Field(default_factory=new_message_id)
    role: Role
    kind: MessageKind = "text"
    text: str
    campaign_id: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    route: str | None = None
    client_message_id: str | None = None


class CampaignInteraction(BaseModel):
    campaign_id: str
    state: InteractionState = "sent"
    campaign_message_id: str
    # Every campaign message ID ever delivered for this campaign in this session.
    sent_message_ids: list[str] = Field(default_factory=list)
    # Campaign message ID -> selected button ID (duplicate-tap detection, FR-048).
    responded_message_ids: dict[str, str] = Field(default_factory=dict)
    updated_at: datetime = Field(default_factory=utcnow)


class Session(BaseModel):
    id: str
    created_at: datetime = Field(default_factory=utcnow)
    last_active_at: datetime = Field(default_factory=utcnow)
    messages: list[SessionMessage] = Field(default_factory=list)
    active_campaign_id: str | None = None
    campaign_states: dict[str, CampaignInteraction] = Field(default_factory=dict)

    def touch(self) -> None:
        self.last_active_at = utcnow()

    def declined_campaign_ids(self) -> list[str]:
        return [cid for cid, s in self.campaign_states.items() if s.state == "declined"]

    def state_map(self) -> dict[str, str]:
        return {cid: s.state for cid, s in self.campaign_states.items()}
