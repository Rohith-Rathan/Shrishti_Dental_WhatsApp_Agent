"""T-KN-01..06."""

from collections.abc import Callable
from pathlib import Path

import pytest

from app.knowledge.clinic_loader import ClinicKnowledge, KnowledgeLoadError, load_clinic_knowledge

MINIMAL = """# Clinic
## 1. Business Overview
- **Name:** Test Clinic
## 2. Location and Contact
- **Address:** 1 Road, Madhapur
- **WhatsApp:** +91 00000 00000
## 3. Opening Hours
| Day | Hours |
|---|---|
| Monday | Closed |
| Tuesday | 09:00–20:00 |
| Wednesday | 09:00–20:00 |
| Thursday | 09:00–20:00 |
| Friday | 09:00–20:00 |
| Saturday | 09:00–20:00 |
| Sunday | 11:00–17:00 |
"""


def test_profile_fields_from_real_file(knowledge: ClinicKnowledge) -> None:
    p = knowledge.profile
    assert p.name == "Srishti Dental Clinic"
    assert p.founded == 2015
    assert "Madhapur, Hyderabad" in p.address
    assert p.whatsapp == "+91 73861 02171"
    assert p.phones == ("73861 02171", "73861 02124", "040 484 431 46")
    assert len(p.taglines) == 3
    assert p.doctor_name == "Dr. A. Manasa"
    assert p.doctor_role == "Founder and lead dentist"
    assert len(p.booking_methods) == 3
    assert p.website_highlights == ("6000+ smiles transformed", "7400+ teeth saved")
    assert p.timezone == "Asia/Kolkata"
    assert knowledge.char_count > 1000


def test_hours_table_has_seven_rows(knowledge: ClinicKnowledge) -> None:
    hours = {h.day: h for h in knowledge.profile.hours}
    assert len(hours) == 7
    assert hours["Monday"].closed and hours["Monday"].open is None
    assert (hours["Tuesday"].open, hours["Tuesday"].close) == ("09:00", "20:00")
    assert (hours["Sunday"].open, hours["Sunday"].close) == ("11:00", "17:00")


def test_service_categories(knowledge: ClinicKnowledge) -> None:
    cats = {c.name: c.treatments for c in knowledge.profile.service_categories}
    assert list(cats) == [
        "Pain Relief",
        "Cosmetic Dentistry",
        "Teeth Replacement",
        "Preventive Dentistry",
        "Emergency and Painless Dentistry",
    ]
    assert "Root Canal Treatment (RCT)" in cats["Pain Relief"]
    assert "Invisalign / Invisible Braces" in cats["Cosmetic Dentistry"]


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(KnowledgeLoadError, match="not found"):
        load_clinic_knowledge(tmp_path / "missing.md")


def test_empty_file_raises(write_md: Callable[[str, str], Path]) -> None:
    with pytest.raises(KnowledgeLoadError, match="empty"):
        load_clinic_knowledge(write_md("k.md", "  \n\n"))


def test_missing_hours_row_raises(write_md: Callable[[str, str], Path]) -> None:
    text = MINIMAL.replace("| Sunday | 11:00–17:00 |\n", "")
    with pytest.raises(KnowledgeLoadError, match="Sunday"):
        load_clinic_knowledge(write_md("k.md", text))


def test_bad_hours_cell_raises(write_md: Callable[[str, str], Path]) -> None:
    text = MINIMAL.replace("| Friday | 09:00–20:00 |", "| Friday | mornings |")
    with pytest.raises(KnowledgeLoadError, match="cannot parse"):
        load_clinic_knowledge(write_md("k.md", text))


def test_missing_address_raises(write_md: Callable[[str, str], Path]) -> None:
    text = MINIMAL.replace("- **Address:** 1 Road, Madhapur\n", "")
    with pytest.raises(KnowledgeLoadError, match="Address"):
        load_clinic_knowledge(write_md("k.md", text))


def test_missing_section_raises(write_md: Callable[[str, str], Path]) -> None:
    text = MINIMAL.replace("## 3. Opening Hours", "## 3. Timings")
    with pytest.raises(KnowledgeLoadError, match="Opening Hours"):
        load_clinic_knowledge(write_md("k.md", text))


def test_optional_fields_are_empty_not_inferred(write_md: Callable[[str, str], Path]) -> None:
    k = load_clinic_knowledge(write_md("k.md", MINIMAL))
    p = k.profile
    assert p.taglines == () and p.phones == () and p.booking_methods == ()
    assert p.service_categories == () and p.founded is None and p.doctor_name == ""
