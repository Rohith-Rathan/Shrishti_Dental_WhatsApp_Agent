"""SessionStore protocol: the only interface agent and route code depend on (Constitution VI)."""

from __future__ import annotations

import asyncio
from typing import Protocol

from app.sessions.models import Session


class SessionStore(Protocol):
    def get(self, session_id: str) -> Session | None:
        """Return a deep copy of a live session, or None if unknown/expired."""

    def get_or_create(self, session_id: str) -> tuple[Session, bool]:
        """Return (copy of session, created) where created=True if it did not exist."""

    def save(self, session: Session) -> None:
        """Persist the session (history is capped by the store)."""

    def delete(self, session_id: str) -> None: ...

    def lock(self, session_id: str) -> asyncio.Lock: ...

    def purge_expired(self) -> int: ...

    def count(self) -> int: ...
