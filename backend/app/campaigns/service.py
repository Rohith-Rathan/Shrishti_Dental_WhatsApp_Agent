"""Campaign delivery and reply-button transitions on a Session (DM §2 state machine)."""

from __future__ import annotations

from app.agent.state import CampaignAction
from app.campaigns.models import Campaign, CampaignCatalog, ReplyButton
from app.errors import AlreadyResponded, CampaignMismatch, CampaignNotFound, CampaignNotSent
from app.sessions.models import CampaignInteraction, Session, SessionMessage, utcnow


def send_campaign(session: Session, campaign: Campaign) -> SessionMessage:
    """Deliver a campaign message. Re-sending a declined campaign lifts the decline (FR-024)."""
    message = SessionMessage(
        role="clinic", kind="campaign", text=campaign.message_text, campaign_id=campaign.id
    )
    existing = session.campaign_states.get(campaign.id)
    if existing is None:
        session.campaign_states[campaign.id] = CampaignInteraction(
            campaign_id=campaign.id,
            state="sent",
            campaign_message_id=message.id,
            sent_message_ids=[message.id],
        )
    else:
        existing.state = "sent"
        existing.campaign_message_id = message.id
        existing.sent_message_ids.append(message.id)
        existing.updated_at = utcnow()
    session.active_campaign_id = campaign.id
    session.messages.append(message)
    session.touch()
    return message


def _fallback_active(session: Session, excluding: str) -> str | None:
    candidates = [
        i
        for cid, i in session.campaign_states.items()
        if cid != excluding and i.state in ("sent", "interested")
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda i: i.updated_at).campaign_id


def apply_action(session: Session, action: CampaignAction, catalog: CampaignCatalog) -> ReplyButton:
    """Validate a reply-button tap and apply its state transition. Raises 404/409 AppErrors."""
    campaign = catalog.get(action.campaign_id)
    if campaign is None:
        raise CampaignNotFound()

    owner = next(
        (
            cid
            for cid, i in session.campaign_states.items()
            if action.message_id in i.sent_message_ids
        ),
        None,
    )
    if owner is None:
        raise CampaignNotSent()
    if owner != campaign.id:
        raise CampaignMismatch()

    interaction = session.campaign_states[campaign.id]
    selected = interaction.responded_message_ids.get(action.message_id)
    if selected is not None:
        raise AlreadyResponded(details=[{"field": "selected_button_id", "issue": selected}])

    button = campaign.button_for_action(action.type)
    if button is None:  # pragma: no cover - loader guarantees both buttons
        raise CampaignNotFound("That campaign has no such button.")

    interaction.responded_message_ids[action.message_id] = button.id
    interaction.updated_at = utcnow()
    if action.type == "campaign_interested":
        interaction.state = "interested"
        session.active_campaign_id = campaign.id
    else:
        interaction.state = "declined"
        if session.active_campaign_id == campaign.id:
            session.active_campaign_id = _fallback_active(session, campaign.id)
    session.touch()
    return button
