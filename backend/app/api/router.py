"""Canonical /api/v1 routes plus hidden root aliases for the assignment's literal paths (R10)."""

from __future__ import annotations

from fastapi import APIRouter, FastAPI

from app.api import campaigns, chat, clinic, health, sessions


def include_routes(app: FastAPI) -> None:
    v1 = APIRouter(prefix="/api/v1")
    for module in (health, clinic, campaigns, chat, sessions):
        v1.include_router(module.router)
    app.include_router(v1)

    aliases = APIRouter(include_in_schema=False)
    for module in (health, campaigns, chat):
        aliases.include_router(module.router)
    app.include_router(aliases)
