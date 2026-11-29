"""DM §2 state machine: send, interested, declined, re-send, duplicate detection."""

import pytest

from app.agent.state import CampaignAction
from app.campaigns.models import CampaignCatalog
from app.campaigns.service import apply_action, send_campaign
from app.errors import AlreadyResponded, CampaignMismatch, CampaignNotFound, CampaignNotSent
from app.sessions.models import Session

CAMP, WHITE = "free-dental-checkup-camp", "teeth-whitening-festive-offer"


def act(kind: str, cid: str, mid: str) -> CampaignAction:
    return CampaignAction(type=f"campaign_{kind}", campaign_id=cid, message_id=mid)  # type: ignore[arg-type]


def test_send_sets_active_and_sent_state(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    msg = send_campaign(s, catalog.campaigns[CAMP])
    assert s.active_campaign_id == CAMP
    assert s.campaign_states[CAMP].state == "sent"
    assert s.campaign_states[CAMP].campaign_message_id == msg.id
    assert s.messages[-1].kind == "campaign" and s.messages[-1].campaign_id == CAMP


def test_interested_then_duplicate_tap(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    mid = send_campaign(s, catalog.campaigns[CAMP]).id
    button = apply_action(s, act("interested", CAMP, mid), catalog)
    assert button.label == "I'm Interested"
    assert s.campaign_states[CAMP].state == "interested" and s.active_campaign_id == CAMP
    with pytest.raises(AlreadyResponded) as err:
        apply_action(s, act("not_interested", CAMP, mid), catalog)
    assert err.value.details == [{"field": "selected_button_id", "issue": "interested"}]


def test_decline_falls_back_to_other_active_campaign(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    send_campaign(s, catalog.campaigns[WHITE])
    camp_mid = send_campaign(s, catalog.campaigns[CAMP]).id
    apply_action(s, act("not_interested", CAMP, camp_mid), catalog)
    assert s.campaign_states[CAMP].state == "declined"
    assert s.active_campaign_id == WHITE


def test_decline_only_campaign_clears_active(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    mid = send_campaign(s, catalog.campaigns[CAMP]).id
    apply_action(s, act("not_interested", CAMP, mid), catalog)
    assert s.active_campaign_id is None


def test_decline_non_active_keeps_active(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    camp_mid = send_campaign(s, catalog.campaigns[CAMP]).id
    send_campaign(s, catalog.campaigns[WHITE])
    apply_action(s, act("not_interested", CAMP, camp_mid), catalog)  # older message
    assert s.active_campaign_id == WHITE


def test_resend_after_decline_lifts_decline(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    old = send_campaign(s, catalog.campaigns[CAMP]).id
    apply_action(s, act("not_interested", CAMP, old), catalog)
    new = send_campaign(s, catalog.campaigns[CAMP]).id
    assert s.campaign_states[CAMP].state == "sent" and s.active_campaign_id == CAMP
    with pytest.raises(AlreadyResponded):
        apply_action(s, act("interested", CAMP, old), catalog)
    apply_action(s, act("interested", CAMP, new), catalog)
    assert s.campaign_states[CAMP].state == "interested"


def test_errors(catalog: CampaignCatalog) -> None:
    s = Session(id="s")
    with pytest.raises(CampaignNotFound):
        apply_action(s, act("interested", "nope", "m"), catalog)
    with pytest.raises(CampaignNotSent):
        apply_action(s, act("interested", CAMP, "msg_unknown"), catalog)
    mid = send_campaign(s, catalog.campaigns[CAMP]).id
    with pytest.raises(CampaignMismatch):
        apply_action(s, act("interested", WHITE, mid), catalog)
