"""POST /chat: one patient turn (text or reply-button action) -> clinic reply."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import AppContainer, get_container
from app.schemas.chat import ChatRequest, ChatResponse, Reply
from app.schemas.common import Message

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, c: AppContainer = Depends(get_container)) -> ChatResponse:
    session_id = str(body.session_id)
    c.limiter.check(session_id)
    result = await c.agent.handle_turn(
        session_id=session_id,
        message=body.message,
        action=body.action,
        client_message_id=body.client_message_id,
    )
    return ChatResponse(
        session_id=session_id,
        user_message=Message.from_session(result.user_message),
        reply=Reply(
            id=result.reply.id,
            text=result.reply.text,
            created_at=result.reply.created_at,
            source=result.reply_source,
            campaign_id=result.reply.campaign_id,
        ),
        route=result.route,
        active_campaign_id=result.active_campaign_id,
        campaign_states=result.campaign_states,
        session_created=result.session_created,
    )
