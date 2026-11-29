"""T-GR-03, T-GR-09: declined-campaign guard (D1, D2)."""

from app.agent.guardrails import GuardContext, apply_guardrails
from app.agent.prompts import FALLBACK_TEXT
from app.campaigns.models import CampaignCatalog


def test_unprompted_mention_of_declined_campaign_removed(catalog: CampaignCatalog) -> None:
    camp = catalog.campaigns["free-dental-checkup-camp"]
    reply = (
        "We're open Tuesday to Saturday from 9 AM to 8 PM. "
        "Also, don't forget our Free Dental Check-up Camp on 12 December!"
    )
    text, flags = apply_guardrails(reply, GuardContext(declined=[camp]))
    assert "Check-up Camp" not in text and "open Tuesday" in text
    assert "declined_promotion_removed" in flags


def test_promotion_wording_removed(catalog: CampaignCatalog) -> None:
    camp = catalog.campaigns["free-dental-checkup-camp"]
    reply = "We offer teeth cleaning for adults and children. Book now, limited slots!"
    text, _ = apply_guardrails(reply, GuardContext(declined=[camp]))
    assert text == "We offer teeth cleaning for adults and children."


def test_neutral_answer_to_explicit_request_kept(catalog: CampaignCatalog) -> None:
    camp = catalog.campaigns["free-dental-checkup-camp"]
    reply = "The sample check-up camp date is 12 December 2026."
    text, flags = apply_guardrails(
        reply, GuardContext(campaign_context=True, declined=[camp], explicit_campaign_ids={camp.id})
    )
    assert "12 December 2026" in text and "declined_promotion_removed" not in flags


def test_fallback_when_nothing_left(catalog: CampaignCatalog) -> None:
    camp = catalog.campaigns["free-dental-checkup-camp"]
    text, flags = apply_guardrails("Join the check-up camp!", GuardContext(declined=[camp]))
    assert text == FALLBACK_TEXT and "fallback_after_removal" in flags
