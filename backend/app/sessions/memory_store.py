"""In-process session store with TTL, LRU cap, history cap and per-session locks (R7).

Single Uvicorn worker only; all data is lost on restart (documented limitation).
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from collections.abc import Callable
from datetime import datetime, timedelta

from app.sessions.models import Session, utcnow


class InMemorySessionStore:
    def __init__(
        self,
        *,
        ttl_minutes: int = 60,
        max_messages: int = 30,
        max_count: int = 1000,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self.ttl = timedelta(minutes=ttl_minutes)
        self.max_messages = max_messages
        self.max_count = max_count
        self._clock = clock
        self._sessions: OrderedDict[str, Session] = OrderedDict()
        self._locks: dict[str, asyncio.Lock] = {}

    # -- internals -------------------------------------------------------
    def _expired(self, session: Session) -> bool:
        return self._clock() - session.last_active_at >= self.ttl

    def _live(self, session_id: str) -> Session | None:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if self._expired(session):
            self._sessions.pop(session_id, None)
            return None
        self._sessions.move_to_end(session_id)
        return session

    def _evict_if_full(self) -> None:
        while len(self._sessions) >= self.max_count:
            oldest_id, _ = next(iter(self._sessions.items()))
            self._sessions.pop(oldest_id)
            lock = self._locks.get(oldest_id)
            if lock is not None and not lock.locked():
                self._locks.pop(oldest_id, None)

    # -- protocol --------------------------------------------------------
    def get(self, session_id: str) -> Session | None:
        session = self._live(session_id)
        return session.model_copy(deep=True) if session else None

    def get_or_create(self, session_id: str) -> tuple[Session, bool]:
        existing = self._live(session_id)
        if existing is not None:
            return existing.model_copy(deep=True), False
        self._evict_if_full()
        now = self._clock()
        session = Session(id=session_id, created_at=now, last_active_at=now)
        self._sessions[session_id] = session
        return session.model_copy(deep=True), True

    def save(self, session: Session) -> None:
        stored = session.model_copy(deep=True)
        stored.last_active_at = self._clock()
        if len(stored.messages) > self.max_messages:
            stored.messages = stored.messages[-self.max_messages :]
        if session.id not in self._sessions:
            self._evict_if_full()
        self._sessions[session.id] = stored
        self._sessions.move_to_end(session.id)

    def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def lock(self, session_id: str) -> asyncio.Lock:
        lock = self._locks.get(session_id)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[session_id] = lock
        return lock

    def purge_expired(self) -> int:
        expired = [sid for sid, s in self._sessions.items() if self._expired(s)]
        for sid in expired:
            self._sessions.pop(sid, None)
        for sid in [sid for sid, lock in self._locks.items() if sid not in self._sessions]:
            if not self._locks[sid].locked():
                self._locks.pop(sid, None)
        return len(expired)

    def count(self) -> int:
        return len(self._sessions)
