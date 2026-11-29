"""Immutable campaign records parsed from campaigns.md (DM §1). Always demo data."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

ButtonId = Literal["interested", "not_interested"]
ButtonAction = Literal["campaign_interested", "campaign_not_interested"]

BUTTON_ACTIONS: dict[str, str] = {
    "interested": "campaign_interested",
    "not_interested": "campaign_not_interested",
}
KNOWN_TYPES = {"event", "discount_offer", "consultation_offer"}
CAMPAIGN_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
EXPECTED_DATA_STATUS = "DEMO_ONLY_NOT_VERIFIED"


@dataclass(frozen=True)
class ReplyButton:
    id: str
    label: str
    action: str


@dataclass(frozen=True)
class Campaign:
    id: str
    order: int
    title: str
    type: str
    status: str
    message_text: str
    buttons: tuple[ReplyButton, ...]
    validity_start: date | None
    validity_end: date | None
    validity_display: str | None
    raw_markdown: str
    is_demo: bool = True

    def button_for_action(self, action: str) -> ReplyButton | None:
        return next((b for b in self.buttons if b.action == action), None)

    @property
    def is_active(self) -> bool:
        return self.status == "demo_active"


@dataclass(frozen=True)
class CampaignCatalog:
    data_status: str
    currency: str
    timezone: str
    shared_rules_markdown: str
    campaigns: dict[str, Campaign] = field(default_factory=dict)

    def get(self, campaign_id: str) -> Campaign | None:
        return self.campaigns.get(campaign_id)

    def active(self) -> list[Campaign]:
        return [c for c in self.campaigns.values() if c.is_active]
