"""POST /chat request/response (contracts/api.md)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

from app.agent.state import CampaignAction
from app.schemas.common import Message

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID4
    message: Annotated[str, Field(min_length=1, max_length=2000)] | None = None
    action: CampaignAction | None = None
    client_message_id: Annotated[str, Field(max_length=64)] | None = None

    @field_validator("message", mode="before")
    @classmethod
    def _clean_message(cls, value: object) -> object:
        if isinstance(value, str):
            return _CONTROL_CHARS.sub("", value).strip()
        return value

    @model_validator(mode="after")
    def _exactly_one(self) -> ChatRequest:
        if (self.message is None) == (self.action is None):
            raise PydanticCustomError(
                "exactly_one_of", "Provide exactly one of 'message' or 'action'."
            )
        return self


class Reply(BaseModel):
    id: str
    role: Literal["clinic"] = "clinic"
    kind: Literal["text"] = "text"
    text: str
    created_at: datetime
    source: Literal["llm", "template", "fallback"]
    campaign_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    user_message: Message
    reply: Reply
    route: str
    active_campaign_id: str | None
    campaign_states: dict[str, Literal["sent", "interested", "declined"]]
    session_created: bool
