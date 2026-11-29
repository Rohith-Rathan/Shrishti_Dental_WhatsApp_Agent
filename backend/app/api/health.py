"""GET /health: liveness + readiness detail, never calls the LLM (FR-032)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from app.dependencies import AppContainer, get_container
from app.schemas.health import HealthResponse, KnowledgeStatus, LLMStatus, SessionStoreStatus

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health(c: AppContainer = Depends(get_container)) -> HealthResponse:
    clinic_loaded = bool(c.knowledge.raw_markdown)
    campaign_count = len(c.catalog.campaigns)
    configured = c.settings.llm_configured
    ok = clinic_loaded and campaign_count > 0 and configured
    return HealthResponse(
        status="ok" if ok else "degraded",
        version=c.settings.app_version,
        environment=c.settings.app_env,
        knowledge=KnowledgeStatus(
            clinic_loaded=clinic_loaded,
            campaign_count=campaign_count,
            data_status=c.catalog.data_status,
        ),
        llm=LLMStatus(
            provider=c.settings.llm_provider,
            model=c.settings.anthropic_model,
            configured=configured,
        ),
        session_store=SessionStoreStatus(
            active_sessions=c.store.count(), ttl_minutes=c.settings.session_ttl_minutes
        ),
        time=datetime.now(UTC),
    )
