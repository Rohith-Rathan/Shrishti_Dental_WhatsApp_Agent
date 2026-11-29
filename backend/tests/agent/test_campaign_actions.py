"""T-AG-02..04, T-GR-02: reply-button handling is deterministic and campaign-scoped."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.agent.llm import FakeLLM
from app.agent.prompts import DECLINE_TEXT, DEMO_DISCLOSURE_TEXT
from tests.helpers import BRACES, CAMP, WHITENING, send, tap

Make = Callable[..., TestClient]


def test_interested_injects_only_that_campaign(make_client: Make, sid: str) -> None:
    llm = FakeLLM(reply="Thanks! The demo whitening offer is 25% off: ₹3,000 instead of ₹4,000.")
    client = make_client(llm)
    send(client, sid, CAMP)
    mid = send(client, sid, WHITENING)
    body = tap(client, sid, WHITENING, mid).json()
    assert body["route"] == "campaign_interested"
    assert body["reply"]["campaign_id"] == WHITENING
    assert body["reply"]["text"].endswith(DEMO_DISCLOSURE_TEXT)  # disclosure guard
    system = llm.last_system_text
    assert f'<active_campaign id="{WHITENING}"' in system
    assert (
        f'<active_campaign id="{CAMP}"' not in system
        and "Free Dental Check-up Camp\n" not in system
    )
    assert (
        "<campaign_timing" in system
        and "I'm Interested" in llm.complete_calls[0]["messages"][-1]["content"]
    )
    assert llm.classify_calls == []


def test_not_interested_is_a_template_with_no_llm_call(make_client: Make, sid: str) -> None:
    llm = FakeLLM()
    client = make_client(llm)
    mid = send(client, sid, CAMP)
    body = tap(client, sid, CAMP, mid, interested=False).json()
    assert body["route"] == "campaign_not_interested"
    assert body["reply"]["text"] == DECLINE_TEXT and body["reply"]["source"] == "template"
    assert body["campaign_states"] == {CAMP: "declined"} and body["active_campaign_id"] is None
    assert llm.classify_calls == [] and llm.complete_calls == []


def test_compliant_braces_reply_passes_untouched(make_client: Make, sid: str) -> None:
    reply = (
        "Thanks for your interest! The demo campaign offers a free initial consultation with "
        "Dr. A. Manasa. Treatment itself is not free, and EMI terms must be confirmed with the "
        f"clinic.\n\n{DEMO_DISCLOSURE_TEXT}"
    )
    client = make_client(FakeLLM(reply=reply))
    mid = send(client, sid, BRACES)
    assert tap(client, sid, BRACES, mid).json()["reply"]["text"] == reply


def test_same_action_always_same_route(make_client: Make) -> None:
    from tests.conftest import new_session_id

    client = make_client(FakeLLM())
    routes = set()
    for _ in range(3):
        s = new_session_id()
        mid = send(client, s, CAMP)
        routes.add(tap(client, s, CAMP, mid, interested=False).json()["route"])
    assert routes == {"campaign_not_interested"}


def test_llm_failure_on_interested_still_records_interest(make_client: Make, sid: str) -> None:
    client = make_client(FakeLLM(fail_complete=True))
    mid = send(client, sid, WHITENING)
    body = tap(client, sid, WHITENING, mid).json()
    assert body["reply"]["source"] == "fallback"
    assert body["campaign_states"] == {WHITENING: "interested"}
