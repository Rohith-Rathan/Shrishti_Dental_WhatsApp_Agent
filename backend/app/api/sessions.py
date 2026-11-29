"""DELETE /sessions/{session_id}: "New chat" (FR-010). Idempotent."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import UUID4

from app.dependencies import AppContainer, get_container

router = APIRouter(tags=["sessions"])


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: UUID4, c: AppContainer = Depends(get_container)) -> Response:
    sid = str(session_id)
    async with c.store.lock(sid):
        c.store.delete(sid)
    return Response(status_code=204)
