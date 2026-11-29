"""FastAPI dependency providers. Everything lives on app.state, built in the lifespan."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from app.agent.service import AgentService
from app.campaigns.models import CampaignCatalog
from app.config import Settings
from app.knowledge.clinic_loader import ClinicKnowledge
from app.middleware import RateLimiter
from app.sessions.store import SessionStore


@dataclass
class AppContainer:
    settings: Settings
    knowledge: ClinicKnowledge
    catalog: CampaignCatalog
    store: SessionStore
    agent: AgentService
    limiter: RateLimiter


def get_container(request: Request) -> AppContainer:
    container: AppContainer = request.app.state.container
    return container
