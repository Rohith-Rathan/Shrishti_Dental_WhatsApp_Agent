"""GET /health response (OAS HealthResponse)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class KnowledgeStatus(BaseModel):
    clinic_loaded: bool
    campaign_count: int
    data_status: str


class LLMStatus(BaseModel):
    provider: Literal["anthropic", "fake"]
    model: str
    configured: bool


class SessionStoreStatus(BaseModel):
    type: Literal["in_memory"] = "in_memory"
    active_sessions: int
    ttl_minutes: int


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    environment: str
    knowledge: KnowledgeStatus
    llm: LLMStatus
    session_store: SessionStoreStatus
    time: datetime
