"""GET /campaigns and POST /campaigns/{campaign_id}/send."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path

from app.campaigns.service import send_campaign
from app.dependencies import AppContainer, get_container
from app.errors import CampaignNotFound
from app.schemas.campaigns import (
    CampaignListResponse,
    CampaignSummary,
    SendCampaignRequest,
    SendCampaignResponse,
)
from app.schemas.common import Message

router = APIRouter(tags=["campaigns"])


@router.get("/campaigns", response_model=CampaignListResponse)
async def list_campaigns(c: AppContainer = Depends(get_container)) -> CampaignListResponse:
    campaigns = sorted(c.catalog.active(), key=lambda x: x.order)
    return CampaignListResponse(
        data_status=c.catalog.data_status,
        campaigns=[CampaignSummary.from_campaign(x) for x in campaigns],
    )


@router.post("/campaigns/{campaign_id}/send", response_model=SendCampaignResponse)
async def send(
    body: SendCampaignRequest,
    campaign_id: str = Path(max_length=64, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$"),
    c: AppContainer = Depends(get_container),
) -> SendCampaignResponse:
    session_id = str(body.session_id)
    c.limiter.check(session_id)
    campaign = c.catalog.get(campaign_id)
    if campaign is None or not campaign.is_active:
        raise CampaignNotFound()
    async with c.store.lock(session_id):
        session, created = c.store.get_or_create(session_id)
        message = send_campaign(session, campaign)
        c.store.save(session)
    return SendCampaignResponse(
        session_id=session_id,
        message=Message.from_session(message, campaign),
        active_campaign_id=campaign.id,
        session_created=created,
    )
