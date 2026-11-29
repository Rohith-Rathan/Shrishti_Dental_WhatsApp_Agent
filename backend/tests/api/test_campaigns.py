"""GET /campaigns and POST /campaigns/{id}/send."""

from fastapi.testclient import TestClient

from tests.helpers import CAMP, WHITENING


def test_list_campaigns_has_no_prices(client: TestClient) -> None:
    body = client.get("/api/v1/campaigns").json()
    assert body["data_status"] == "DEMO_ONLY_NOT_VERIFIED"
    assert "simulated demo data" in body["disclaimer"]
    assert [c["title"] for c in body["campaigns"]] == [
        "Free Dental Check-up Camp",
        "Teeth Whitening Festive Offer",
        "Braces and Aligners Consultation",
    ]
    for campaign in body["campaigns"]:
        assert campaign["is_demo"] is True and len(campaign["buttons"]) == 2
        assert campaign["buttons"][0] == {
            "id": "interested",
            "label": "I'm Interested",
            "action": "campaign_interested",
        }
    text = str(body)
    assert "3000" not in text and "4000" not in text and "Agent instructions" not in text


def test_send_campaign(client: TestClient, sid: str) -> None:
    response = client.post(f"/api/v1/campaigns/{WHITENING}/send", json={"session_id": sid})
    body = response.json()
    assert response.status_code == 200 and body["active_campaign_id"] == WHITENING
    assert body["session_created"] is True
    message = body["message"]
    assert message["role"] == "clinic" and message["kind"] == "campaign"
    assert message["text"].startswith("Get ready for a brighter smile")
    assert message["campaign"]["id"] == WHITENING and message["campaign"]["is_demo"] is True
    again = client.post(f"/campaigns/{CAMP}/send", json={"session_id": sid}).json()
    assert again["session_created"] is False and again["active_campaign_id"] == CAMP


def test_send_errors(client: TestClient, sid: str) -> None:
    unknown = client.post("/api/v1/campaigns/no-such-campaign/send", json={"session_id": sid})
    assert unknown.status_code == 404 and unknown.json()["error"]["code"] == "CAMPAIGN_NOT_FOUND"
    bad_session = client.post(f"/api/v1/campaigns/{CAMP}/send", json={"session_id": "x"})
    assert bad_session.status_code == 422
    bad_id = client.post("/api/v1/campaigns/Bad_ID/send", json={"session_id": sid})
    assert bad_id.status_code == 422
