"""T-ST: session store basics, TTL, LRU, sweeping."""

import asyncio
from datetime import UTC, datetime, timedelta

from app.sessions.memory_store import InMemorySessionStore
from app.sessions.models import SessionMessage


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 11, 29, 10, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, minutes: float) -> None:
        self.now += timedelta(minutes=minutes)


def test_get_or_create_reports_created_flag() -> None:
    store = InMemorySessionStore()
    s1, created1 = store.get_or_create("a")
    s2, created2 = store.get_or_create("a")
    assert created1 and not created2 and s1.id == s2.id == "a"
    assert store.get("missing") is None


def test_history_is_capped_on_save() -> None:
    store = InMemorySessionStore(max_messages=5)
    session, _ = store.get_or_create("a")
    session.messages = [SessionMessage(role="patient", text=str(i)) for i in range(8)]
    store.save(session)
    stored = store.get("a")
    assert stored is not None and [m.text for m in stored.messages] == ["3", "4", "5", "6", "7"]


def test_snapshots_share_no_objects() -> None:
    store = InMemorySessionStore()
    a, _ = store.get_or_create("a")
    a.messages.append(SessionMessage(role="patient", text="hello"))
    assert store.get("a").messages == []  # type: ignore[union-attr]
    b, _ = store.get_or_create("b")
    assert b.messages is not a.messages


def test_lock_is_per_session() -> None:
    store = InMemorySessionStore()
    assert store.lock("a") is store.lock("a")
    assert store.lock("a") is not store.lock("b")


async def test_lock_serialises_access() -> None:
    store = InMemorySessionStore()
    order: list[str] = []

    async def worker(name: str) -> None:
        async with store.lock("a"):
            order.append(f"{name}-start")
            await asyncio.sleep(0.01)
            order.append(f"{name}-end")

    await asyncio.gather(worker("x"), worker("y"))
    assert order in (
        ["x-start", "x-end", "y-start", "y-end"],
        ["y-start", "y-end", "x-start", "x-end"],
    )


def test_ttl_expiry() -> None:
    clock = Clock()
    store = InMemorySessionStore(ttl_minutes=60, clock=clock)
    store.get_or_create("a")
    clock.advance(59)
    assert store.get("a") is not None  # access refreshes LRU position, not TTL
    session = store.get("a")
    assert session is not None
    store.save(session)  # save refreshes last_active_at
    clock.advance(59)
    assert store.get("a") is not None
    clock.advance(61)
    assert store.get("a") is None
    _, created = store.get_or_create("a")
    assert created


def test_lru_eviction_at_capacity() -> None:
    store = InMemorySessionStore(max_count=2)
    store.get_or_create("a")
    store.get_or_create("b")
    store.get("a")  # a becomes most recently used
    store.get_or_create("c")
    assert store.get("b") is None
    assert store.get("a") is not None and store.get("c") is not None
    assert store.count() == 2


def test_purge_expired_and_delete() -> None:
    clock = Clock()
    store = InMemorySessionStore(ttl_minutes=10, clock=clock)
    store.get_or_create("old")
    store.lock("old")
    clock.advance(11)
    store.get_or_create("new")
    assert store.purge_expired() == 1
    assert store.count() == 1
    store.delete("new")
    store.delete("new")  # idempotent
    assert store.count() == 0
