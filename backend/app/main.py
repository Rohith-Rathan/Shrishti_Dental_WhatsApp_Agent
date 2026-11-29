"""FastAPI app factory: lifespan (fail-fast knowledge load, session sweeper), CORS, middleware."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.llm import LLMClient, build_llm
from app.agent.service import AgentService
from app.api.router import include_routes
from app.campaigns.loader import load_campaign_catalog
from app.config import Settings, get_settings
from app.dependencies import AppContainer
from app.errors import install_error_handlers
from app.knowledge.clinic_loader import load_clinic_knowledge
from app.logging_config import configure_logging
from app.middleware import RateLimiter, RequestContextMiddleware
from app.sessions.memory_store import InMemorySessionStore

logger = logging.getLogger("app")
SWEEP_INTERVAL_SECONDS = 300


def build_container(settings: Settings, llm: LLMClient | None = None) -> AppContainer:
    knowledge = load_clinic_knowledge(settings.knowledge_dir / "clinic_knowledge.md")
    catalog = load_campaign_catalog(settings.knowledge_dir / "campaigns.md")
    store = InMemorySessionStore(
        ttl_minutes=settings.session_ttl_minutes,
        max_messages=settings.session_max_messages,
        max_count=settings.session_max_count,
    )
    agent = AgentService(
        settings=settings,
        store=store,
        knowledge=knowledge,
        catalog=catalog,
        llm=llm or build_llm(settings),
    )
    return AppContainer(
        settings=settings,
        knowledge=knowledge,
        catalog=catalog,
        store=store,
        agent=agent,
        limiter=RateLimiter(settings.rate_limit_per_minute),
    )


async def _sweep(container: AppContainer) -> None:
    while True:
        await asyncio.sleep(SWEEP_INTERVAL_SECONDS)
        purged = container.store.purge_expired()
        if purged:
            logger.info("sessions_purged", extra={"count": purged})


def create_app(settings: Settings | None = None, llm: LLMClient | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = build_container(settings, llm)  # raises KnowledgeLoadError -> fail fast
        app.state.container = container
        logger.info(
            "startup",
            extra={
                "env": settings.app_env,
                "model": settings.anthropic_model,
                "provider": settings.llm_provider,
                "llm_configured": settings.llm_configured,
                "campaigns": len(container.catalog.campaigns),
                "allowed_origins": settings.allowed_origin_list,
            },
        )
        sweeper = asyncio.create_task(_sweep(container))
        try:
            yield
        finally:
            sweeper.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await sweeper

    app = FastAPI(
        title="Srishti Dental WhatsApp Agent API",
        version=settings.app_version,
        description="Simulated WhatsApp agent for Srishti Dental Clinic. Campaigns are demo data.",
        lifespan=lifespan,
    )
    install_error_handlers(app)
    include_routes(app)
    app.add_middleware(RequestContextMiddleware, max_body_bytes=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
        max_age=600,
    )
    return app


app = create_app()
