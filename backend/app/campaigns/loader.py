"""Parse campaigns.md into a CampaignCatalog (R9). Bad campaigns are skipped; structural
problems fail fast."""

from __future__ import annotations

import logging
import re
from datetime import date
from pathlib import Path

from app.campaigns.models import (
    BUTTON_ACTIONS,
    CAMPAIGN_ID_RE,
    EXPECTED_DATA_STATUS,
    KNOWN_TYPES,
    Campaign,
    CampaignCatalog,
    ReplyButton,
)
from app.knowledge.clinic_loader import KnowledgeLoadError
from app.knowledge.markdown_sections import (
    Section,
    extract_bullets,
    normalize_newlines,
    parse_sections,
)

logger = logging.getLogger("app.campaigns")

_TITLE_RE = re.compile(r"^Campaign\s+\d+\.\s*(?P<title>.+)$")
_BUTTON_RE = re.compile(
    r"^\s*-\s+\*\*(?P<label>.+?)\*\*\s+\(`(?P<id>[a-z_]+)`\)\.?\s*Action:\s*`(?P<action>[a-z_]+)`"
)
_HEADER_FIELD_RE = r"\*\*{label}:\*\*\s*(?P<value>[^\n]+?)\s*$"


def _header_field(text: str, label: str) -> str:
    match = re.search(_HEADER_FIELD_RE.format(label=re.escape(label)), text, re.MULTILINE)
    return match.group("value").strip() if match else ""


def _parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value.strip()) if value.strip() else None
    except ValueError:
        return None


def _display_date(value: date) -> str:
    return f"{value.day} {value.strftime('%B %Y')}"


def _opening_message(body: str) -> str:
    """First paragraph after the metadata bullets."""
    paragraph: list[str] = []
    for line in body.split("\n"):
        stripped = line.strip()
        if stripped.startswith("-") or stripped.startswith(">"):
            if paragraph:
                break
            continue
        if not stripped:
            if paragraph:
                break
            continue
        paragraph.append(stripped)
    return " ".join(paragraph).strip()


def _parse_buttons(section: Section | None) -> tuple[ReplyButton, ...]:
    if section is None:
        return ()
    buttons: list[ReplyButton] = []
    for line in section.body.split("\n"):
        match = _BUTTON_RE.match(line)
        if match:
            buttons.append(
                ReplyButton(
                    id=match.group("id"),
                    label=match.group("label").strip(),
                    action=match.group("action"),
                )
            )
    return tuple(buttons)


def _parse_campaign(section: Section, order: int, path: Path) -> Campaign | None:
    title_match = _TITLE_RE.match(section.title)
    title = title_match.group("title").strip() if title_match else section.title
    meta = extract_bullets(section.body)
    campaign_id = meta.get("Campaign ID", "")
    message_text = _opening_message(section.body)
    buttons = _parse_buttons(section.find("Interactive buttons"))
    validity_section = section.find("Validity")
    validity = extract_bullets(validity_section.body) if validity_section else {}

    problems: list[str] = []
    if not CAMPAIGN_ID_RE.match(campaign_id):
        problems.append(f"invalid or missing Campaign ID {campaign_id!r}")
    if not message_text:
        problems.append("missing opening message")
    ids = sorted(b.id for b in buttons)
    if ids != ["interested", "not_interested"] or any(
        BUTTON_ACTIONS.get(b.id) != b.action for b in buttons
    ):
        problems.append("must define exactly the 'interested' and 'not_interested' buttons")
    if problems:
        logger.warning(
            "campaign_skipped", extra={"file": path.name, "title": title, "problems": problems}
        )
        return None

    campaign_type = meta.get("Type", "")
    if campaign_type not in KNOWN_TYPES:
        logger.warning("campaign_unknown_type", extra={"id": campaign_id, "type": campaign_type})

    start, end = (
        _parse_date(validity.get("Start date", "")),
        _parse_date(validity.get("End date", "")),
    )
    display = validity.get("Display text") or (
        f"{_display_date(start)} to {_display_date(end)}" if start and end else None
    )
    ordered = tuple(sorted(buttons, key=lambda b: 0 if b.id == "interested" else 1))
    return Campaign(
        id=campaign_id,
        order=order,
        title=title,
        type=campaign_type,
        status=meta.get("Status", ""),
        message_text=message_text,
        buttons=ordered,
        validity_start=start,
        validity_end=end,
        validity_display=display,
        raw_markdown=section.raw,
        is_demo=True,
    )


def load_campaign_catalog(path: Path) -> CampaignCatalog:
    if not path.is_file():
        raise KnowledgeLoadError(f"Campaign file not found: {path}")
    text = normalize_newlines(path.read_text(encoding="utf-8"))
    if not text.strip():
        raise KnowledgeLoadError(f"Campaign file is empty: {path}")

    root = parse_sections(text)
    data_status = _header_field(text, "Data status")
    if data_status != EXPECTED_DATA_STATUS:
        logger.warning(
            "campaign_data_status_unexpected",
            extra={"data_status": data_status, "expected": EXPECTED_DATA_STATUS},
        )

    campaigns: dict[str, Campaign] = {}
    order = 0
    for section in root.walk():
        if section.level != 2 or not _TITLE_RE.match(section.title):
            continue
        order += 1
        campaign = _parse_campaign(section, order, path)
        if campaign is None:
            continue
        if campaign.id in campaigns:
            raise KnowledgeLoadError(f"{path.name}: duplicate campaign ID {campaign.id!r}")
        campaigns[campaign.id] = campaign

    if not campaigns:
        raise KnowledgeLoadError(f"{path.name}: no valid campaigns found")
    if len(campaigns) != 3:
        logger.warning("campaign_count_unexpected", extra={"count": len(campaigns)})

    shared = root.find("Shared Agent Rules", level=2)
    return CampaignCatalog(
        data_status=data_status or "UNKNOWN",
        currency=_header_field(text, "Currency") or "INR",
        timezone=_header_field(text, "Timezone") or "Asia/Kolkata",
        shared_rules_markdown=shared.raw if shared else "",
        campaigns=campaigns,
    )
