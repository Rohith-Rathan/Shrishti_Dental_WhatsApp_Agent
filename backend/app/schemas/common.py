"""Shared wire models (contracts/openapi.yaml)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.campaigns.models import Campaign
from app.campaigns.models import ReplyButton as ReplyButtonRecord
from app.sessions.models import SessionMessage


class ReplyButton(BaseModel):
    id: Literal["interested", "not_interested"]
    label: str
    action: Literal["campaign_interested", "campaign_not_interested"]

    @classmethod
    def from_record(cls, button: ReplyButtonRecord) -> ReplyButton:
        return cls(id=button.id, label=button.label, action=button.action)


class MessageCampaign(BaseModel):
    id: str
    title: str
    is_demo: bool = True
    buttons: list[ReplyButton]


class Message(BaseModel):
    id: str
    role: Literal["patient", "clinic"]
    kind: Literal["text", "campaign", "campaign_reply"]
    text: str
    created_at: datetime
    client_message_id: str | None = None
    campaign: MessageCampaign | None = None

    @classmethod
    def from_session(cls, message: SessionMessage, campaign: Campaign | None = None) -> Message:
        return cls(
            id=message.id,
            role=message.role,
            kind=message.kind,
            text=message.text,
            created_at=message.created_at,
            client_message_id=message.client_message_id,
            campaign=(
                MessageCampaign(
                    id=campaign.id,
                    title=campaign.title,
                    is_demo=True,
                    buttons=[ReplyButton.from_record(b) for b in campaign.buttons],
                )
                if campaign is not None and message.kind == "campaign"
                else None
            ),
        )
