"""Campaign wire models. Prices and agent instructions are deliberately NOT exposed."""

from __future__ import annotations

from datetime import date

from pydantic import UUID4, BaseModel, ConfigDict

from app.campaigns.models import Campaign
from app.schemas.common import Message, ReplyButton

DISCLAIMER = "All campaigns are simulated demo data, not confirmed Srishti Dental Clinic offers."


class Validity(BaseModel):
    start: date | None
    end: date | None
    display: str | None


class CampaignSummary(BaseModel):
    id: str
    title: str
    type: str
    status: str
    message_text: str
    validity: Validity
    buttons: list[ReplyButton]
    is_demo: bool = True

    @classmethod
    def from_campaign(cls, campaign: Campaign) -> CampaignSummary:
        return cls(
            id=campaign.id,
            title=campaign.title,
            type=campaign.type,
            status=campaign.status,
            message_text=campaign.message_text,
            validity=Validity(
                start=campaign.validity_start,
                end=campaign.validity_end,
                display=campaign.validity_display,
            ),
            buttons=[ReplyButton.from_record(b) for b in campaign.buttons],
        )


class CampaignListResponse(BaseModel):
    data_status: str
    disclaimer: str = DISCLAIMER
    campaigns: list[CampaignSummary]


class SendCampaignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID4


class SendCampaignResponse(BaseModel):
    session_id: str
    message: Message
    active_campaign_id: str
    session_created: bool
