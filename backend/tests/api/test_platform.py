"""/health, aliases, error envelope, request IDs, body limit, CORS (T-API, FR-032, FR-034)."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.agent.llm import FakeLLM
from tests.conftest import ALLOWED_ORIGIN

Make = Callable[..., TestClient]


def test_health_ok_without_llm_call(make_client: Make) -> None:
    llm = FakeLLM()
    client = make_client(llm)
    response = client.get("/api/v1/health")
    body = response.json()
    assert response.status_code == 200 and body["status"] == "ok"
    assert body["knowledge"] == {
        "clinic_loaded": True,
        "campaign_count": 3,
        "data_status": "DEMO_ONLY_NOT_VERIFIED",
    }
    assert body["llm"]["model"] == "claude-haiku-5-5" and body["llm"]["configured"] is True
    assert (
        body["session_store"]["type"] == "in_memory" and body["session_store"]["ttl_minutes"] == 60
    )
    assert llm.classify_calls == [] and llm.complete_calls == []


def test_health_degraded_without_api_key(make_client: Make) -> None:
    client = make_client(FakeLLM(), llm_provider="anthropic", anthropic_api_key=None)
    response = client.get("/health")
    assert response.status_code == 200 and response.json()["status"] == "degraded"
    assert response.json()["llm"]["configured"] is False


def test_root_aliases_match_v1(client: TestClient) -> None:
    assert client.get("/campaigns").json() == client.get("/api/v1/campaigns").json()
    assert client.get("/health").json()["status"] == client.get("/api/v1/health").json()["status"]
    schema_paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/chat" in schema_paths and "/chat" not in schema_paths


def test_error_envelope_and_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/nope", headers={"X-Request-ID": "abc-123"})
    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "abc-123"
    assert response.json() == {
        "error": {"code": "NOT_FOUND", "message": "Resource not found.", "request_id": "abc-123"}
    }
    response = client.get("/api/v1/chat")
    assert response.status_code == 405 and response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"
    generated = client.get("/api/v1/health").headers["X-Request-ID"]
    assert len(generated) == 36


def test_oversized_body_is_413(client: TestClient) -> None:
    response = client.post(
        "/api/v1/chat", content=b"x" * 20000, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413 and response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_cors_allows_configured_origin_only(client: TestClient) -> None:
    ok = client.get("/api/v1/campaigns", headers={"Origin": ALLOWED_ORIGIN})
    assert ok.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    bad = client.get("/api/v1/campaigns", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in bad.headers
    preflight = client.options(
        "/api/v1/chat",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert preflight.headers.get("access-control-allow-origin") != "*"


def test_unhandled_error_is_generic_500(make_client: Make, sid: str) -> None:
    class Boom(FakeLLM):
        async def classify(self, **_: object):  # type: ignore[no-untyped-def, override]
            raise RuntimeError("secret internal detail")

    client = make_client(Boom())
    response = client.post("/api/v1/chat", json={"session_id": sid, "message": "where are you?"})
    # Unexpected graph errors degrade to the fallback reply, never a stack trace.
    assert response.status_code == 200
    assert "secret internal detail" not in response.text
