"""POST /chat with text: contract examples A, E, F; validation; session_created; rate limit."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.agent.llm import FakeLLM
from app.agent.prompts import FALLBACK_TEXT

Make = Callable[..., TestClient]


def test_example_a_shape(client: TestClient, sid: str) -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "session_id": sid,
            "message": "What are your timings on Sunday?",
            "client_message_id": "local_7d1e",
        },
    )
    body = response.json()
    assert response.status_code == 200
    assert set(body) == {
        "session_id",
        "user_message",
        "reply",
        "route",
        "active_campaign_id",
        "campaign_states",
        "session_created",
    }
    assert body["user_message"]["role"] == "patient" and body["user_message"]["kind"] == "text"
    assert body["user_message"]["client_message_id"] == "local_7d1e"
    assert body["reply"]["role"] == "clinic" and body["reply"]["kind"] == "text"
    assert body["reply"]["id"].startswith("msg_") and body["route"] == "clinic_question"
    assert body["active_campaign_id"] is None and body["campaign_states"] == {}


def test_example_e_unknown_gets_fallback(make_client: Make, sid: str) -> None:
    client = make_client(FakeLLM(intent="clinic_question", reply=FALLBACK_TEXT))
    body = client.post("/chat", json={"session_id": sid, "message": "Do you have parking?"}).json()
    assert body["reply"]["text"] == FALLBACK_TEXT


def test_example_f_validation_details(client: TestClient) -> None:
    response = client.post("/api/v1/chat", json={"session_id": "not-a-uuid", "message": ""})
    error = response.json()["error"]
    assert response.status_code == 422 and error["code"] == "VALIDATION_ERROR"
    assert {"field": "session_id", "issue": "invalid_uuid"} in error["details"]
    assert {"field": "message", "issue": "too_short"} in error["details"]


def test_exactly_one_of_message_or_action(client: TestClient, sid: str) -> None:
    neither = client.post("/api/v1/chat", json={"session_id": sid})
    both = client.post(
        "/api/v1/chat",
        json={
            "session_id": sid,
            "message": "hi",
            "action": {"type": "campaign_interested", "campaign_id": "x", "message_id": "m"},
        },
    )
    for response in (neither, both):
        assert response.status_code == 400 and response.json()["error"]["code"] == "INVALID_REQUEST"


def test_malformed_json_is_400(client: TestClient) -> None:
    response = client.post(
        "/api/v1/chat", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 400 and response.json()["error"]["code"] == "INVALID_REQUEST"


def test_length_limits_and_whitespace(client: TestClient, sid: str) -> None:
    too_long = client.post("/api/v1/chat", json={"session_id": sid, "message": "a" * 2001})
    assert too_long.status_code == 422
    assert too_long.json()["error"]["message"] == "message must be between 1 and 2000 characters."
    blank = client.post("/api/v1/chat", json={"session_id": sid, "message": "   \n "})
    assert blank.status_code == 422
    ok = client.post("/api/v1/chat", json={"session_id": sid, "message": "a" * 2000})
    assert ok.status_code == 200


def test_control_characters_are_stripped(client: TestClient, sid: str) -> None:
    body = client.post(
        "/api/v1/chat", json={"session_id": sid, "message": "Hel\x00lo\x07 there"}
    ).json()
    assert body["user_message"]["text"] == "Hello there"


def test_session_created_flag(client: TestClient, sid: str) -> None:
    first = client.post("/api/v1/chat", json={"session_id": sid, "message": "hi"}).json()
    second = client.post("/api/v1/chat", json={"session_id": sid, "message": "hi"}).json()
    assert first["session_created"] is True and second["session_created"] is False


def test_rate_limit_429_with_retry_after(make_client: Make, sid: str) -> None:
    client = make_client(FakeLLM(), rate_limit_per_minute=2)
    for _ in range(2):
        assert (
            client.post("/api/v1/chat", json={"session_id": sid, "message": "hi"}).status_code
            == 200
        )
    response = client.post("/api/v1/chat", json={"session_id": sid, "message": "hi"})
    assert response.status_code == 429
    error = response.json()["error"]
    assert error["code"] == "RATE_LIMITED" and int(response.headers["Retry-After"]) >= 1
    assert error["details"][0]["field"] == "retry_after_seconds"
