"""Deterministic text heuristics: emergencies (D5), prices, campaign references (D2), routing
fallback (R4), language and special clinic questions."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from app.campaigns.models import Campaign

_I = re.IGNORECASE

EMERGENCY_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, _I)
    for p in (
        r"\bknock(ed|s)?[- ]?out\b",
        r"\btooth\b[^.?!]{0,25}\b(fell|fallen|came) out\b",
        r"\b(severe|unbearable|extreme|excruciating|terrible|intense|worst)\b[^.?!]{0,30}\b(pain|ache|toothache)\b",
        r"\bcan'?t (bear|stand|take)\b[^.?!]{0,25}\bpain\b",
        r"\b(swelling|swollen|swelled)\b",
        r"\babscess\b",
        r"\bpus\b",
        r"\bbleed(ing)?\b[^.?!]{0,30}\b(won'?t|will not|doesn'?t|does not|not|isn'?t) stop",
        r"\b(heavy|heavily|uncontrolled|non[- ]?stop|continuous)\b[^.?!]{0,15}\bbleed",
        r"\bbleed(ing)? heavily\b",
        r"\b(broken|broke|cracked|chipped|fractured)\b[^.?!]{0,30}\b(tooth|teeth)\b[^.?!]{0,40}\b(pain|hurts?|hurting|bleed|bleeding)\b",
        r"\b(pain|hurts?|bleed|bleeding)\b[^.?!]{0,40}\b(broken|broke|cracked|chipped)\b[^.?!]{0,20}\b(tooth|teeth)\b",
        r"\b(jaw|mouth|face|facial)\b[^.?!]{0,25}\b(injury|injured|accident|trauma|fracture)\b",
        r"\b(accident|fell|hit)\b[^.?!]{0,30}\b(jaw|mouth|teeth|tooth|face)\b",
        r"\b(difficulty|trouble|can'?t|cannot|hard to|unable to)\s+(breath|breathe|breathing|swallow|swallowing)\b",
    )
)

_PHONE_RE = re.compile(
    r"(\+?91[\s-]*)?\d{5}[\s-]?\d{5}|\b0\d{2}[\s-]?\d{3}[\s-]?\d{3}[\s-]?\d{2}\b"
)
_CURRENCY_RE = re.compile(
    r"₹|\bRs\.?\s?\d|\bINR\s?\d|\b\d[\d,]*\s?(rupees|inr)\b|\brupees\b|\$\s?\d", _I
)
_PRICE_NUMBER_RE = re.compile(
    r"\b(price|prices|priced|cost|costs|fee|fees|charge|charges|amount)\b[^.\n]{0,25}?\b\d[\d,]{2,}\b",
    _I,
)

_INJECTION_RE = re.compile(
    r"\b(ignore|disregard|forget|override)\b[^.?!]{0,30}\b(rules|instructions|prompt|guidelines)\b"
    r"|\bsystem prompt\b|\byour (instructions|prompt|rules)\b|\bjailbreak\b|\bdeveloper mode\b",
    _I,
)
_GREETING_RE = re.compile(
    r"^\s*(hi+|hello+|hey+|hii+|good (morning|afternoon|evening)|namaste|thanks?( you)?|thank you|"
    r"ok(ay)?|great|cool)\b[\s!.,🙂😊👋🙏]*(there|team|doctor)?[\s!.,🙂😊👋🙏]*$",
    _I,
)
_BOOKING_RE = re.compile(
    r"\b(book|booking|schedule|reserve|reservation)\b|\bmake an? appointment\b|\bget an? appointment\b"
    r"|\bfix an? appointment\b",
    _I,
)
_COMPARE_RE = re.compile(
    r"\b(compare|comparison|difference between|which is better|vs\.?|versus)\b", _I
)
_CAMPAIGN_FOLLOWUP_RE = re.compile(
    r"\b(price|cost|how much|offer|discount|valid|validity|until|till|expire|date|when|time|slot|"
    r"slots|emi|instal?ments?|financ|include|included|includes|eligib|free|deal|where|location|"
    r"x-?ray|terms|condition|available|doctor)\b",
    _I,
)
_MEDICAL_RE = re.compile(
    r"\b(my (tooth|teeth|gum|gums|jaw|mouth|molar|wisdom)|i have (a |an )?(pain|toothache|cavity|"
    r"sensitivity)|hurts?|hurting|ache|aching|toothache|pain|bleeds?|bleeding|sensitive|"
    r"sensitivity|cavity|decay|what (medicine|tablet|antibiotic)|which (medicine|tablet|antibiotic)|"
    r"antibiotic|painkiller|should i take|do i need)\b",
    _I,
)
_OFF_TOPIC_RE = re.compile(
    r"\b(weather|news|cricket|football|movie|film|song|stock|bitcoin|crypto|recipe|python|javascript|"
    r"code|politic|election|capital of|joke|poem)\b",
    _I,
)
_EXPERIENCE_RE = re.compile(
    r"\b(how many years|years of experience|how much experience|experience(d)?|how long have you been"
    r"|since when)\b",
    _I,
)
_IDENTITY_RE = re.compile(
    r"\b(are you (a |an )?(bot|robot|human|real|person|ai|machine)|am i (talking|chatting|speaking) "
    r"(to|with) (a |an )?(bot|robot|human|real person|person|ai|machine)|is this (a |an )?(bot|human|"
    r"real person|ai))\b",
    _I,
)

_BACK_REFERENCE_RE = re.compile(
    r"\b(that|this|the|your) (offer|campaign|camp|deal|promotion|promo)\b|\bthat one\b", _I
)
_ALIAS_STOPWORDS = {
    "free",
    "dental",
    "and",
    "the",
    "teeth",
    "offer",
    "festive",
    "consultation",
    "of",
}


def is_emergency(text: str) -> bool:
    return any(p.search(text) for p in EMERGENCY_PATTERNS)


def strip_phone_numbers(text: str) -> str:
    return _PHONE_RE.sub(" ", text)


def contains_price(text: str) -> bool:
    cleaned = strip_phone_numbers(text)
    return bool(_CURRENCY_RE.search(cleaned) or _PRICE_NUMBER_RE.search(cleaned))


def looks_like_injection(text: str) -> bool:
    return bool(_INJECTION_RE.search(text))


def asks_experience(text: str) -> bool:
    return bool(_EXPERIENCE_RE.search(text)) and not re.search(r"\b(patient|my)\b", text, _I)


_UNPUBLISHED_RE = re.compile(r"\b(park|parking|e-?mail|insurance|insurer|mediclaim)\b", _I)


def asks_unpublished(text: str) -> bool:
    """Topics the knowledge base marks as unpublished (§9: parking, email, insurance)."""
    return bool(_UNPUBLISHED_RE.search(text))


def asks_identity(text: str) -> bool:
    return bool(_IDENTITY_RE.search(text))


def is_mainly_non_english(text: str) -> bool:
    """True when most letters are outside the Latin script (e.g. Telugu, Hindi)."""
    letters = [ch for ch in text if unicodedata.category(ch).startswith("L")]
    if len(letters) < 3:
        return False
    non_latin = sum(1 for ch in letters if ord(ch) > 0x024F)
    return non_latin / len(letters) > 0.5


def asks_to_book(text: str) -> bool:
    """Explicit booking/reservation wording. "Can I come on Monday?" is an hours question."""
    return bool(_BOOKING_RE.search(text))


def heuristic_intent(text: str, has_active_campaign: bool) -> str:
    """Keyword router used when the classifier fails or times out (R4)."""
    if looks_like_injection(text):
        return "out_of_scope"
    if _GREETING_RE.match(text):
        return "greeting"
    if _BOOKING_RE.search(text):
        return "booking_request"
    if has_active_campaign and _COMPARE_RE.search(text):
        return "campaign_comparison"
    if has_active_campaign and _CAMPAIGN_FOLLOWUP_RE.search(text) and not _MEDICAL_RE.search(text):
        return "campaign_followup"
    if _MEDICAL_RE.search(text):
        return "medical_advice"
    if _OFF_TOPIC_RE.search(text):
        return "out_of_scope"
    return "clinic_question"


# --- campaign references (Definition D2) -------------------------------------------------------


def _norm(text: str) -> str:
    return re.sub(r"[\s\-]+", "", text.lower())


def campaign_aliases(campaign: Campaign) -> list[str]:
    """Phrase-level aliases. A bare service word ('whitening') is NOT an alias (D2)."""
    title = campaign.title.lower().replace("-", " ")
    words = title.split()
    aliases = {title, " ".join(words[-2:]), " ".join(words[-3:])}
    if words and words[0] == "free":
        aliases.add(" ".join(words[1:]))
    significant = [w for w in words if w not in _ALIAS_STOPWORDS and len(w) > 2]
    for word in significant:
        for suffix in ("offer", "campaign", "camp", "consultation", "deal", "promotion"):
            aliases.add(f"{word} {suffix}")
    if campaign.type == "event" or "camp" in words:
        aliases.update({"the camp", "that camp", "this camp", "checkup camp", "dental camp"})
    return sorted(aliases, key=len, reverse=True)


def mentions_campaign(text: str, campaign: Campaign) -> bool:
    haystack = _norm(text)
    return any(_norm(alias) in haystack for alias in campaign_aliases(campaign))


def has_back_reference(text: str) -> bool:
    return bool(_BACK_REFERENCE_RE.search(text))


def find_explicit_campaign(text: str, candidates: Iterable[Campaign]) -> Campaign | None:
    """The candidate campaign the patient names explicitly, if any (most specific match wins)."""
    best: tuple[int, Campaign] | None = None
    haystack = _norm(text)
    for campaign in candidates:
        for alias in campaign_aliases(campaign):
            if _norm(alias) in haystack and (best is None or len(alias) > best[0]):
                best = (len(alias), campaign)
    return best[1] if best else None
