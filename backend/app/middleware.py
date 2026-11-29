"""Request context (request ID, body limit, access log, safe 500s) and per-session rate limiting."""

from __future__ import annotations

import logging
import math
import re
import time
import uuid
from collections import deque
from typing import Any

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.errors import AppError, PayloadTooLarge, RateLimited, error_response
from app.logging_config import request_id_var

logger = logging.getLogger("app.access")

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")


class RequestContextMiddleware:
    """Pure ASGI middleware. Sits inside CORS so every response (including 413/500) gets CORS
    headers, an X-Request-ID header and an access-log line."""

    def __init__(self, app: ASGIApp, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        incoming = headers.get("x-request-id", "")
        request_id = incoming if _REQUEST_ID_RE.match(incoming) else str(uuid.uuid4())
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        state: dict[str, Any] = {"status": 500, "started": False}

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                state["status"] = message["status"]
                state["started"] = True
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        received = 0

        async def receive_wrapper() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body_bytes:
                    raise PayloadTooLarge()
            return message

        try:
            content_length = headers.get("content-length")
            if (
                content_length
                and content_length.isdigit()
                and int(content_length) > self.max_body_bytes
            ):
                await error_response(PayloadTooLarge())(scope, receive, send_wrapper)
                return
            await self.app(scope, receive_wrapper, send_wrapper)
        except AppError as err:
            if not state["started"]:
                await error_response(err)(scope, receive, send_wrapper)
        except Exception:
            logger.exception("unhandled_error", extra={"path": scope.get("path")})
            if not state["started"]:
                await error_response(AppError())(scope, receive, send_wrapper)
        finally:
            logger.info(
                "request",
                extra={
                    "method": scope.get("method"),
                    "path": scope.get("path"),
                    "status": state["status"],
                    "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
            request_id_var.reset(token)


class RateLimiter:
    """Sliding one-minute window per session ID (FR-049). In-memory, single worker."""

    def __init__(self, limit_per_minute: int, window_seconds: float = 60.0) -> None:
        self.limit = limit_per_minute
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = {}

    def check(self, session_id: str, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        hits = self._hits.setdefault(session_id, deque())
        while hits and now - hits[0] >= self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            retry_after = max(1, math.ceil(self.window - (now - hits[0])))
            raise RateLimited(retry_after)
        hits.append(now)
        if len(self._hits) > 5000:  # bound memory: drop idle keys
            for key in [k for k, v in self._hits.items() if not v][:1000]:
                self._hits.pop(key, None)
