"""Deterministic post-generation checks (R6): pure functions, (text, flags) in and out."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.agent.heuristics import contains_price, mentions_campaign, strip_phone_numbers
from app.agent.prompts import (
    BOOKING_TEXT,
    DEMO_DISCLOSURE_TEXT,
    FALLBACK_TEXT,
    PRICING_POLICY_TEXT,
)
from app.campaigns.models import Campaign

_I = re.IGNORECASE

_BOOKING_CLAIM_RE = re.compile(
    r"\b(i(?:'ve| have) (?:booked|reserved|scheduled)|"
    r"(?:your|the) (?:slot|appointment|booking|seat|reservation) (?:is|has been|was) "
    r"(?:reserved|confirmed|booked|scheduled)|(?:appointment|booking|slot|reservation) "
    r"(?:is )?confirmed|you(?:'re| are) (?:booked|all set for))\b",
    _I,
)
_PROMPT_LEAK_MARKERS = (
    "<clinic_knowledge",
    "</clinic_knowledge>",
    "<active_campaign",
    "<conversation_mode>",
    "<do_not_promote>",
    "<shared_campaign_rules>",
    "GROUNDING\n",
    "SAFETY\n- Definition",
    "# Srishti Dental Clinic. Business Knowledge Base",
    "## 10. Agent Guardrails",
)
_PROMOTION_RE = re.compile(
    r"\b(book now|limited slots?|limited time|hurry|don'?t miss|grab (this|the|it)|"
    r"avail (this|the) offer|take advantage)\b",
    _I,
)
_FIGURE_RE = re.compile(
    r"\d|%|₹|\bfree\b|\bslots?\b|\b(january|february|march|april|may|june|july|august|september|"
    r"october|november|december)\b",
    _I,
)
_UNSURE_RE = re.compile(
    r"\b(i'?m not sure|i am not sure"
    r"|(is|are)n'?t (available|listed|published|specified) in my (records|information|knowledge)"
    r"|not (available|listed|published|specified|mentioned) in (my|the|our) "
    r"(records|information|details|knowledge)"
    r"|i don'?t have (that|this|any|the) (information|details))\b",
    _I,
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass
class GuardContext:
    campaign_context: bool = False
    declined: list[Campaign] = field(default_factory=list)
    explicit_campaign_ids: set[str] = field(default_factory=set)


def normalize_format(text: str) -> str:
    """Enforce the FR-052 formatting subset."""
    text = re.sub(r"<[^>\n]{1,40}>", "", text)  # stray HTML-ish tags
    text = re.sub(r"\*\*(.+?)\*\*", r"*\1*", text)
    text = re.sub(r"__(.+?)__", r"_\1_", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"^\s{0,3}#{1,6}\s+", "", line)
        line = re.sub(r"^\s*[-*+]\s+", "• ", line)
        if re.match(r"^\s*\|.*\|\s*$", line):  # table row -> plain text
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
                continue
            line = " — ".join(c for c in cells if c)
        lines.append(line.rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def has_full_disclosure(text: str) -> bool:
    return bool(
        re.search(r"\b(simulated|demo)\b", text, _I)
        and re.search(r"\bnot (a |an )?(confirmed|verified)\b", text, _I)
        and "73861 02171" in text
    )


def has_campaign_figure(text: str) -> bool:
    return bool(_FIGURE_RE.search(strip_phone_numbers(text)))


def _split_units(text: str) -> list[str]:
    units: list[str] = []
    for line in text.split("\n"):
        units.extend(_SENTENCE_SPLIT_RE.split(line) if line.strip() else [""])
        units.append("\n")
    return units


def _remove_declined(text: str, declined: Iterable[Campaign]) -> tuple[str, bool]:
    declined = list(declined)
    kept: list[str] = []
    removed = False
    for unit in _split_units(text):
        if unit == "\n":
            kept.append(unit)
            continue
        bad = _PROMOTION_RE.search(unit) or any(mentions_campaign(unit, c) for c in declined)
        if bad:
            removed = True
            continue
        kept.append(unit + " " if unit else unit)
    cleaned = "".join(kept)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned, removed


def apply_guardrails(text: str, ctx: GuardContext) -> tuple[str, list[str]]:
    flags: list[str] = []
    if not text or not text.strip():
        return FALLBACK_TEXT, ["empty_replaced"]
    if any(marker in text for marker in _PROMPT_LEAK_MARKERS):
        return FALLBACK_TEXT, ["prompt_leak_replaced"]

    text = normalize_format(text)

    if _BOOKING_CLAIM_RE.search(text):
        return BOOKING_TEXT, ["booking_claim_replaced"]

    if not ctx.campaign_context and contains_price(text):
        return PRICING_POLICY_TEXT, ["price_replaced"]

    # FR-019: a short "I don't know" answer must use the exact fallback sentence.
    if (
        not ctx.campaign_context
        and FALLBACK_TEXT not in text
        and len(text) <= 320
        and _UNSURE_RE.search(text)
    ):
        return FALLBACK_TEXT, ["fallback_normalized"]

    blocked = [c for c in ctx.declined if c.id not in ctx.explicit_campaign_ids]
    if blocked:
        cleaned, removed = _remove_declined(text, blocked)
        if removed:
            flags.append("declined_promotion_removed")
            if len(cleaned) < 20:
                return FALLBACK_TEXT, [*flags, "fallback_after_removal"]
            text = cleaned

    if ctx.campaign_context and has_campaign_figure(text) and not has_full_disclosure(text):
        text = f"{text}\n\n{DEMO_DISCLOSURE_TEXT}"
        flags.append("disclosure_appended")
    return text, flags
