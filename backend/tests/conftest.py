"""Shared fixtures: test settings, FakeLLM, app clients, data paths."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.agent.llm import FakeLLM
from app.campaigns.loader import load_campaign_catalog
from app.campaigns.models import CampaignCatalog
from app.config import Settings
from app.knowledge.clinic_loader import ClinicKnowledge, load_clinic_knowledge
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
DOCS_DIR = BACKEND_DIR.parent / "docs"

ALLOWED_ORIGIN = "http://localhost:5173"


def new_session_id() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def settings() -> Settings:
    return Settings(  # type: ignore[call-arg]
        _env_file=None,
        app_env="test",
        llm_provider="fake",
        allowed_origins=f"{ALLOWED_ORIGIN},https://app.example.com",
        log_level="WARNING",
        knowledge_dir=DATA_DIR,
    )


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def make_client(settings: Settings) -> Iterator[Callable[..., TestClient]]:
    clients: list[TestClient] = []

    def _make(llm: Any = None, **overrides: Any) -> TestClient:
        s = settings.model_copy(update=overrides) if overrides else settings
        client = TestClient(create_app(s, llm=llm))
        client.__enter__()
        clients.append(client)
        return client

    yield _make
    for client in clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(make_client: Callable[..., TestClient], fake_llm: FakeLLM) -> TestClient:
    return make_client(fake_llm)


@pytest.fixture
def sid() -> str:
    return new_session_id()


@pytest.fixture(scope="session")
def knowledge() -> ClinicKnowledge:
    return load_clinic_knowledge(DATA_DIR / "clinic_knowledge.md")


@pytest.fixture(scope="session")
def catalog() -> CampaignCatalog:
    return load_campaign_catalog(DATA_DIR / "campaigns.md")


@pytest.fixture
def write_md(tmp_path: Path) -> Callable[[str, str], Path]:
    def _write(name: str, content: str) -> Path:
        path = tmp_path / name
        path.write_text(content, encoding="utf-8")
        return path

    return _write
