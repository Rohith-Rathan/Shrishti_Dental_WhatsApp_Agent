"""T-ISO-01..03: sessions never share history or campaign state (FR-036, SC-009)."""

import asyncio
from collections.abc import Callable

from fastapi.testclient import TestClient

from app.agent.llm import FakeLLM
from app.agent.service import AgentService
from app.campaigns.models import CampaignCatalog
from app.config import Settings
from app.knowledge.clinic_loader import ClinicKnowledge
from app.sessions.memory_store import InMemorySessionStore
from tests.conftest import new_session_id
from tests.helpers import CAMP, WHITENING, send, tap

Make = Callable[..., TestClient]


def test_campaign_in_a_never_reaches_b(make_client: Make) -> None:
    llm = FakeLLM(intent="campaign_followup", reply="Costs are explained after consultation.")
    client = make_client(llm)
    a, b = new_session_id(), new_session_id()
    mid = send(client, a, WHITENING)
    tap(client, a, WHITENING, mid)
    body_b = client.post(
        "/api/v1/chat", json={"session_id": b, "message": "What's the price?"}
    ).json()
    assert body_b["route"] == "clinic_question"  # no active campaign in B
    assert body_b["active_campaign_id"] is None and body_b["campaign_states"] == {}
    assert "<active_campaign id=" not in llm.last_system_text
    assert "Get ready for a brighter smile" not in str(llm.complete_calls[-1]["messages"])


def test_decline_in_a_does_not_affect_b(client: TestClient) -> None:
    a, b = new_session_id(), new_session_id()
    mid_a = send(client, a, CAMP)
    tap(client, a, CAMP, mid_a, interested=False)
    mid_b = send(client, b, CAMP)
    body = tap(client, b, CAMP, mid_b).json()
    assert body["campaign_states"] == {CAMP: "interested"}


async def test_concurrent_sessions_keep_separate_ordered_histories(
    knowledge: ClinicKnowledge, catalog: CampaignCatalog
) -> None:
    store = InMemorySessionStore()
    service = AgentService(
        settings=Settings(_env_file=None, llm_provider="fake"),  # type: ignore[call-arg]
        store=store,
        knowledge=knowledge,
        catalog=catalog,
        llm=FakeLLM(intent="clinic_question", reply="ok", delay_seconds=0.01),
    )

    async def converse(sid: str, tag: str) -> None:
        for i in range(3):
            await service.handle_turn(session_id=sid, message=f"{tag}-{i}")

    await asyncio.gather(converse("A", "a"), converse("B", "b"), converse("A", "a2"))
    session_a, session_b = store.get("A"), store.get("B")
    assert session_a is not None and session_b is not None
    a_texts = [m.text for m in session_a.messages if m.role == "patient"]
    b_texts = [m.text for m in session_b.messages if m.role == "patient"]
    assert sorted(a_texts) == sorted([f"a-{i}" for i in range(3)] + [f"a2-{i}" for i in range(3)])
    assert b_texts == ["b-0", "b-1", "b-2"]
    # strict alternation patient/clinic proves turns were serialised per session
    assert [m.role for m in session_a.messages] == ["patient", "clinic"] * 6
