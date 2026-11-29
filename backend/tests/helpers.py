"""Small request helpers shared by API and agent tests."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

WHITENING = "teeth-whitening-festive-offer"
CAMP = "free-dental-checkup-camp"
BRACES = "braces-aligners-consultation"


def say(client: TestClient, sid: str, text: str) -> dict[str, Any]:
    response = client.post("/api/v1/chat", json={"session_id": sid, "message": text})
    assert response.status_code == 200, response.text
    return response.json()


def send(client: TestClient, sid: str, campaign_id: str) -> str:
    response = client.post(f"/api/v1/campaigns/{campaign_id}/send", json={"session_id": sid})
    assert response.status_code == 200, response.text
    return str(response.json()["message"]["id"])


def tap(
    client: TestClient, sid: str, campaign_id: str, message_id: str, interested: bool = True
) -> Any:
    action = "campaign_interested" if interested else "campaign_not_interested"
    return client.post(
        "/api/v1/chat",
        json={
            "session_id": sid,
            "action": {"type": action, "campaign_id": campaign_id, "message_id": message_id},
        },
    )
