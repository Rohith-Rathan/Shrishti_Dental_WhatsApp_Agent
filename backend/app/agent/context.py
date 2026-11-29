"""Prompt assembly with cache-aware ordering (R3): static rules, cached clinic knowledge, then
per-turn context after the breakpoint."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.agent.prompts import CLASSIFIER_RULES, CORE_RULES, DEMO_DISCLOSURE_TEXT, mode_instructions
from app.campaigns.models import Campaign, CampaignCatalog
from app.knowledge.clinic_loader import ClinicKnowledge
from app.sessions.models import SessionMessage

PATIENT_OPENED = "(The patient opened the WhatsApp chat.)"


def campaign_timing(campaign: Campaign, today: date) -> str:
    display = campaign.validity_display or "not specified"
    start, end = campaign.validity_start, campaign.validity_end
    if start and today < start:
        status = (
            f"NOT STARTED YET: the sample offer runs {display} and has not started. "
            "Do not present it as available today."
        )
    elif end and today > end:
        status = (
            f"ENDED: the sample offer period ({display}) is over. Do not present it as available."
        )
    elif start or end:
        status = f"CURRENT DEMO OFFER: within its sample validity period ({display})."
    else:
        status = "Validity period not specified."
    return (
        f'<campaign_timing campaign="{campaign.id}">Today is {today.day} '
        f"{today.strftime('%B %Y')} (IST). {status}</campaign_timing>"
    )


def per_turn_block(
    *,
    now_local: str,
    today: date,
    mode: str,
    campaigns: list[Campaign],
    catalog: CampaignCatalog,
    do_not_promote: list[Campaign],
    language_note: bool = False,
) -> str:
    parts = [
        f'<current_datetime timezone="Asia/Kolkata">{now_local}</current_datetime>',
        f"<conversation_mode>{mode_instructions(mode)}</conversation_mode>",
    ]
    if campaigns:
        for campaign in campaigns:
            parts.append(
                f'<active_campaign id="{campaign.id}" status="{catalog.data_status}">\n'
                f"{campaign.raw_markdown}\n</active_campaign>"
            )
            parts.append(campaign_timing(campaign, today))
        if catalog.shared_rules_markdown:
            parts.append(
                f"<shared_campaign_rules>\n{catalog.shared_rules_markdown}\n</shared_campaign_rules>"
            )
        parts.append(
            "<disclosure_requirement>Whenever you state a campaign figure, end with exactly: "
            f"{DEMO_DISCLOSURE_TEXT}</disclosure_requirement>"
        )
    else:
        parts.append(
            "<campaign_context>No campaign applies to this question. Do not mention, reveal or "
            "invent any campaign, offer, discount or promotional price. If the patient asks about "
            "offers, say you have no offer details to share in this chat and answer from "
            "<clinic_knowledge>.</campaign_context>"
        )
    if do_not_promote:
        titles = "; ".join(c.title for c in do_not_promote)
        parts.append(
            f"<do_not_promote>{titles}</do_not_promote>"
            "\n(The patient declined these. Do not mention or promote them unless the patient "
            "explicitly asks about them.)"
        )
    if language_note:
        parts.append(
            "<language>The patient wrote in a language other than English. Reply in English; "
            "if you could not understand the question, ask them to rephrase in English.</language>"
        )
    return "\n\n".join(parts)


def build_system_blocks(knowledge: ClinicKnowledge, per_turn: str) -> list[dict[str, Any]]:
    return [
        {"type": "text", "text": CORE_RULES},
        {
            "type": "text",
            "text": f"<clinic_knowledge>\n{knowledge.raw_markdown}\n</clinic_knowledge>",
            "cache_control": {"type": "ephemeral"},
        },
        {"type": "text", "text": per_turn},
    ]


def _history_text(message: SessionMessage, titles: dict[str, str]) -> tuple[str, str]:
    if message.role == "patient":
        if message.kind == "campaign_reply":
            title = titles.get(message.campaign_id or "", "the campaign")
            return "user", f'[Patient tapped the "{message.text}" button on: {title}]'
        return "user", message.text
    if message.kind == "campaign":
        title = titles.get(message.campaign_id or "", "campaign")
        return "assistant", f"[Demo campaign sent: {title}] {message.text}"
    return "assistant", message.text


def build_messages(
    history: list[SessionMessage], current: str, titles: dict[str, str]
) -> list[dict[str, Any]]:
    """Alternating user/assistant turns, starting with the user, ending with the current turn."""
    turns: list[dict[str, Any]] = []
    for message in history:
        role, text = _history_text(message, titles)
        if turns and turns[-1]["role"] == role:
            turns[-1]["content"] += "\n\n" + text
        else:
            turns.append({"role": role, "content": text})
    if not turns or turns[0]["role"] != "user":
        turns.insert(0, {"role": "user", "content": PATIENT_OPENED})
    current_turn = f"<patient_message>{current}</patient_message>"
    if turns[-1]["role"] == "user":
        turns[-1]["content"] += "\n\n" + current_turn
    else:
        turns.append({"role": "user", "content": current_turn})
    return turns


def classifier_request(
    *,
    message: str,
    history: list[SessionMessage],
    titles: dict[str, str],
    active: Campaign | None,
    sent: list[Campaign],
    declined: list[Campaign],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    recent = history[-4:]
    lines = []
    for item in recent:
        role, text = _history_text(item, titles)
        lines.append(f"{'Patient' if role == 'user' else 'Clinic'}: {text[:300]}")

    def fmt(campaigns: list[Campaign]) -> str:
        return ", ".join(f"{c.title} ({c.id})" for c in campaigns) or "none"

    content = (
        f"ACTIVE campaign: {fmt([active] if active else [])}\n"
        f"SENT campaigns: {fmt(sent)}\n"
        f"DECLINED campaigns: {fmt(declined)}\n\n"
        "Recent conversation:\n" + ("\n".join(lines) or "(none)") + "\n\n"
        f"Message to classify:\n<patient_message>{message}</patient_message>"
    )
    return [{"type": "text", "text": CLASSIFIER_RULES}], [{"role": "user", "content": content}]
