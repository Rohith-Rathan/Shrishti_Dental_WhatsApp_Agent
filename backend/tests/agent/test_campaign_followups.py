"""T-AG-05..07, T-AG-18, T-AG-20: follow-ups, switching, comparison, validity, re-send."""

from collections.abc import Callable
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.agent.llm import FakeLLM
from app.agent.service import AgentService
from app.campaigns.models import CampaignCatalog
from app.campaigns.service import send_campaign
from app.config import Settings
from app.knowledge.clinic_loader import ClinicKnowledge
from app.sessions.memory_store import InMemorySessionStore
from tests.helpers import BRACES, CAMP, WHITENING, say, send, tap

Make = Callable[..., TestClient]
IST = ZoneInfo("Asia/Kolkata")


def test_followup_uses_active_campaign_only(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="campaign_followup", reply="The sample offer price is ₹3,000.")
    client = make_client(llm)
    send(client, sid, WHITENING)
    body = say(client, sid, "What's the price?")
    assert body["route"] == "campaign_followup" and body["reply"]["campaign_id"] == WHITENING
    assert "simulated demo offer" in body["reply"]["text"]
    assert llm.last_system_text.count("<active_campaign ") == 1


def test_switching_campaigns_replaces_context(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="campaign_followup", reply="It is on 12 December 2026.")
    client = make_client(llm)
    send(client, sid, WHITENING)
    send(client, sid, CAMP)
    body = say(client, sid, "What's the date?")
    assert body["reply"]["campaign_id"] == CAMP
    assert (
        f'id="{CAMP}"' in llm.last_system_text and f'id="{WHITENING}"' not in llm.last_system_text
    )


def test_comparison_with_two_sent_campaigns(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="campaign_comparison", reply="Both are demo offers.")
    client = make_client(llm)
    send(client, sid, WHITENING)
    send(client, sid, BRACES)
    body = say(client, sid, "Compare the two offers")
    assert body["route"] == "campaign_comparison"
    assert llm.last_system_text.count("<active_campaign ") == 2


def test_comparison_with_one_campaign_becomes_followup(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="campaign_comparison", reply="This demo offer is the only one here.")
    client = make_client(llm)
    send(client, sid, WHITENING)
    body = say(client, sid, "Compare it with other offers")
    assert body["route"] == "campaign_followup" and body["reply"]["campaign_id"] == WHITENING


def test_comparison_excludes_declined_unless_named(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="campaign_comparison", reply="Compared.")
    client = make_client(llm)
    camp_mid = send(client, sid, CAMP)
    tap(client, sid, CAMP, camp_mid, interested=False)
    send(client, sid, WHITENING)
    send(client, sid, BRACES)
    say(client, sid, "compare the offers")
    assert f'id="{CAMP}"' not in llm.last_system_text
    say(client, sid, "compare the check-up camp with the whitening offer")
    assert f'id="{CAMP}"' in llm.last_system_text


def test_declined_campaign_explicit_question_is_neutral(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="clinic_question", reply="The sample camp date is 12 December 2026.")
    client = make_client(llm)
    mid = send(client, sid, CAMP)
    tap(client, sid, CAMP, mid, interested=False)
    body = say(client, sid, "When was the check-up camp again?")
    assert body["route"] == "campaign_followup" and body["reply"]["campaign_id"] == CAMP
    assert "previously declined" in llm.last_system_text
    assert "12 December 2026" in body["reply"]["text"]


def test_declined_campaign_listed_as_do_not_promote(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="clinic_question", reply="We offer teeth cleaning.")
    client = make_client(llm)
    mid = send(client, sid, CAMP)
    tap(client, sid, CAMP, mid, interested=False)
    say(client, sid, "Do you offer cleaning?")
    assert "<do_not_promote>Free Dental Check-up Camp</do_not_promote>" in llm.last_system_text


def test_resend_after_decline_allows_campaign_answers(make_client: Make, sid: str) -> None:
    llm = FakeLLM(intent="campaign_followup", reply="It runs 10:00–16:00.")
    client = make_client(llm)
    mid = send(client, sid, CAMP)
    tap(client, sid, CAMP, mid, interested=False)
    send(client, sid, CAMP)
    body = say(client, sid, "What time is it?")
    assert body["campaign_states"][CAMP] == "sent" and body["active_campaign_id"] == CAMP
    assert "previously declined" not in llm.last_system_text


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2026, 11, 29, 10, 0, tzinfo=IST), "NOT STARTED YET"),
        (datetime(2026, 12, 5, 10, 0, tzinfo=IST), "CURRENT DEMO OFFER"),
        (datetime(2027, 1, 2, 10, 0, tzinfo=IST), "ENDED"),
    ],
)
async def test_validity_timing(
    now: datetime, expected: str, knowledge: ClinicKnowledge, catalog: CampaignCatalog
) -> None:
    llm = FakeLLM(intent="campaign_followup", reply="Here are the dates.")
    store = InMemorySessionStore()
    service = AgentService(
        settings=Settings(_env_file=None, llm_provider="fake"),  # type: ignore[call-arg]
        store=store,
        knowledge=knowledge,
        catalog=catalog,
        llm=llm,
        clock=lambda: now,
    )
    session, _ = store.get_or_create("s1")
    send_campaign(session, catalog.campaigns[WHITENING])
    store.save(session)
    result = await service.handle_turn(session_id="s1", message="Is this offer available now?")
    assert result.route == "campaign_followup"
    assert expected in llm.last_system_text


def test_followup_date_questions_refer_to_campaign_dates(make_client: Make, sid: str) -> None:
    """Live-eval regression (camp-switch): 'What's the date?' means the campaign date."""
    llm = FakeLLM(intent="campaign_followup", reply="The sample camp is on 12 December 2026.")
    client = make_client(llm)
    send(client, sid, CAMP)
    say(client, sid, "What's the date?")
    assert "refer to the campaign's own dates and times, not today's date" in llm.last_system_text
