"""Load clinic_knowledge.md: full raw text for the LLM plus a landing-page profile (DM §1)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from app.knowledge.markdown_sections import (
    Section,
    extract_bullets,
    normalize_newlines,
    parse_sections,
    parse_table,
)

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_TIME_RANGE_RE = re.compile(r"^(\d{2}:\d{2})\s*[–—-]\s*(\d{2}:\d{2})$")


class KnowledgeLoadError(RuntimeError):
    """Raised when a knowledge file is missing, empty or structurally invalid (fail fast)."""


@dataclass(frozen=True)
class OpeningHours:
    day: str
    closed: bool
    open: str | None
    close: str | None


@dataclass(frozen=True)
class ServiceCategory:
    name: str
    treatments: tuple[str, ...]


@dataclass(frozen=True)
class ClinicProfile:
    name: str
    taglines: tuple[str, ...]
    founded: int | None
    doctor_name: str
    doctor_role: str
    address: str
    phones: tuple[str, ...]
    whatsapp: str
    hours: tuple[OpeningHours, ...]
    timezone: str
    service_categories: tuple[ServiceCategory, ...]
    booking_methods: tuple[str, ...]
    website_highlights: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ClinicKnowledge:
    raw_markdown: str
    profile: ClinicProfile
    source_path: str

    @property
    def char_count(self) -> int:
        return len(self.raw_markdown)


def _read(path: Path) -> str:
    if not path.is_file():
        raise KnowledgeLoadError(f"Knowledge file not found: {path}")
    try:
        text = normalize_newlines(path.read_text(encoding="utf-8"))
    except OSError as exc:  # pragma: no cover - permissions etc.
        raise KnowledgeLoadError(f"Knowledge file unreadable: {path}: {exc}") from exc
    if not text.strip():
        raise KnowledgeLoadError(f"Knowledge file is empty: {path}")
    return text


def _split(value: str, sep: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(sep) if part.strip())


def _require_section(root: Section, contains: str, path: Path) -> Section:
    section = root.find(contains, level=2)
    if section is None:
        raise KnowledgeLoadError(f"{path.name}: required section '{contains}' is missing")
    return section


def _parse_hours(section: Section, path: Path) -> tuple[OpeningHours, ...]:
    by_day: dict[str, OpeningHours] = {}
    for row in parse_table(section.body):
        if len(row) < 2 or row[0] not in DAYS:
            continue
        day, cell = row[0], row[1]
        if cell.lower() == "closed":
            by_day[day] = OpeningHours(day, True, None, None)
            continue
        match = _TIME_RANGE_RE.match(cell)
        if not match:
            raise KnowledgeLoadError(f"{path.name}: cannot parse hours {cell!r} for {day}")
        by_day[day] = OpeningHours(day, False, match.group(1), match.group(2))
    missing = [d for d in DAYS if d not in by_day]
    if missing:
        raise KnowledgeLoadError(f"{path.name}: opening hours missing for {', '.join(missing)}")
    return tuple(by_day[d] for d in DAYS)


def _parse_services(section: Section | None) -> tuple[ServiceCategory, ...]:
    if section is None:
        return ()
    return tuple(
        ServiceCategory(
            name=cat.title, treatments=tuple(t.title for t in cat.children if t.level == 4)
        )
        for cat in section.children
        if cat.level == 3
    )


def load_clinic_knowledge(path: Path) -> ClinicKnowledge:
    text = _read(path)
    root = parse_sections(text)

    overview = extract_bullets(_require_section(root, "Business Overview", path).body)
    contact = extract_bullets(_require_section(root, "Location and Contact", path).body)
    hours = _parse_hours(_require_section(root, "Opening Hours", path), path)
    doctor_section = root.find("Doctor", level=2)
    doctor = extract_bullets(doctor_section.body) if doctor_section else {}
    booking_section = root.find("Appointment Booking", level=2)
    booking = extract_bullets(booking_section.body) if booking_section else {}

    name = overview.get("Name", "").strip()
    address = contact.get("Address", "").strip()
    whatsapp = contact.get("WhatsApp", "").strip()
    for label, value in (("Name", name), ("Address", address), ("WhatsApp", whatsapp)):
        if not value:
            raise KnowledgeLoadError(f"{path.name}: required field '{label}' is missing")

    founded_raw = overview.get("Founded", "")
    profile = ClinicProfile(
        name=name,
        taglines=_split(overview.get("Taglines", ""), ";"),
        founded=int(founded_raw) if founded_raw.isdigit() else None,
        doctor_name=doctor.get("Name", ""),
        doctor_role=doctor.get("Role", ""),
        address=address,
        phones=_split(contact.get("Phone", ""), ","),
        whatsapp=whatsapp,
        hours=hours,
        timezone="Asia/Kolkata",
        service_categories=_parse_services(root.find("Services and Treatments", level=2)),
        booking_methods=_split(booking.get("Booking methods", ""), ","),
        website_highlights=tuple(
            h.rstrip(".") for h in _split(overview.get("Website highlights", ""), ";")
        ),
    )
    return ClinicKnowledge(raw_markdown=text, profile=profile, source_path=str(path))
