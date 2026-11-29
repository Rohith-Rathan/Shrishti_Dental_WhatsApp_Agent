"""DELETE /sessions and context-loss handling (FR-010, FR-047)."""

from fastapi.testclient import TestClient

from tests.helpers import CAMP, send, tap


def test_delete_session_is_idempotent(client: TestClient, sid: str) -> None:
    send(client, sid, CAMP)
    assert client.delete(f"/api/v1/sessions/{sid}").status_code == 204
    assert client.delete(f"/api/v1/sessions/{sid}").status_code == 204
    assert client.delete("/api/v1/sessions/not-a-uuid").status_code == 422


def test_action_on_unknown_session_is_session_expired(client: TestClient, sid: str) -> None:
    mid = send(client, sid, CAMP)
    client.delete(f"/api/v1/sessions/{sid}")
    response = tap(client, sid, CAMP, mid)
    assert response.status_code == 409 and response.json()["error"]["code"] == "SESSION_EXPIRED"
    # The stale tap must not have created a session.
    first_text = client.post("/api/v1/chat", json={"session_id": sid, "message": "hi"}).json()
    assert first_text["session_created"] is True


def test_text_after_reset_starts_fresh_context(client: TestClient, sid: str) -> None:
    send(client, sid, CAMP)
    client.delete(f"/api/v1/sessions/{sid}")
    body = client.post(
        "/api/v1/chat", json={"session_id": sid, "message": "What's the price?"}
    ).json()
    assert body["session_created"] is True and body["active_campaign_id"] is None
    assert body["route"] == "clinic_question"
