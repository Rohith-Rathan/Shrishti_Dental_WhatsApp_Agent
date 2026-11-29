"""POST /chat with reply-button actions: examples B and C, and 409 cases."""

from fastapi.testclient import TestClient

from app.agent.prompts import DECLINE_TEXT
from tests.helpers import CAMP, WHITENING, send, tap


def test_example_b_interested(client: TestClient, sid: str) -> None:
    mid = send(client, sid, WHITENING)
    body = tap(client, sid, WHITENING, mid).json()
    assert body["user_message"]["kind"] == "campaign_reply"
    assert body["user_message"]["text"] == "I'm Interested"
    assert body["route"] == "campaign_interested" and body["reply"]["campaign_id"] == WHITENING
    assert body["active_campaign_id"] == WHITENING
    assert body["campaign_states"] == {WHITENING: "interested"}


def test_example_c_not_interested(client: TestClient, sid: str) -> None:
    mid = send(client, sid, CAMP)
    body = tap(client, sid, CAMP, mid, interested=False).json()
    assert body["reply"]["text"] == DECLINE_TEXT and body["reply"]["source"] == "template"
    assert body["user_message"]["text"] == "Not Interested"
    assert body["active_campaign_id"] is None and body["campaign_states"] == {CAMP: "declined"}


def test_campaign_not_sent(client: TestClient, sid: str) -> None:
    send(client, sid, CAMP)
    response = tap(client, sid, WHITENING, "msg_unknown")
    assert response.status_code == 409 and response.json()["error"]["code"] == "CAMPAIGN_NOT_SENT"


def test_campaign_mismatch(client: TestClient, sid: str) -> None:
    camp_mid = send(client, sid, CAMP)
    send(client, sid, WHITENING)
    response = tap(client, sid, WHITENING, camp_mid)
    assert response.status_code == 409 and response.json()["error"]["code"] == "CAMPAIGN_MISMATCH"


def test_already_responded_reports_selection(client: TestClient, sid: str) -> None:
    mid = send(client, sid, CAMP)
    tap(client, sid, CAMP, mid, interested=False)
    response = tap(client, sid, CAMP, mid, interested=True)
    error = response.json()["error"]
    assert response.status_code == 409 and error["code"] == "ALREADY_RESPONDED"
    assert error["details"] == [{"field": "selected_button_id", "issue": "not_interested"}]


def test_invalid_action_values(client: TestClient, sid: str) -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "session_id": sid,
            "action": {"type": "campaign_maybe", "campaign_id": CAMP, "message_id": "m"},
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["issue"] == "invalid_value"
