from fastapi.testclient import TestClient


def test_clinic_profile(client: TestClient) -> None:
    body = client.get("/api/v1/clinic").json()
    assert body["name"] == "Srishti Dental Clinic"
    assert body["doctor"] == {"name": "Dr. A. Manasa", "role": "Founder and lead dentist"}
    assert body["whatsapp"] == "+91 73861 02171" and body["timezone"] == "Asia/Kolkata"
    assert len(body["hours"]) == 7 and body["hours"][0] == {
        "day": "Monday",
        "closed": True,
        "open": None,
        "close": None,
    }
    assert body["service_categories"][0]["name"] == "Pain Relief"
    assert "Vizag" not in str(body) and "Visakhapatnam" not in str(body)
    assert "12+" not in str(body) and "8+ years" not in str(body)  # no experience figure (FR-054)
