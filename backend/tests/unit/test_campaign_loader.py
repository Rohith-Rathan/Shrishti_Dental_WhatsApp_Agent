"""T-CP-01..07."""

import logging
from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest

from app.campaigns.loader import load_campaign_catalog
from app.campaigns.models import CampaignCatalog
from app.knowledge.clinic_loader import KnowledgeLoadError

BUTTONS = """### Interactive buttons

- **I'm Interested** (`interested`). Action: `campaign_interested`
- **Not Interested** (`not_interested`). Action: `campaign_not_interested`
"""


def campaign(n: int, cid: str, buttons: str = BUTTONS) -> str:
    return f"""## Campaign {n}. Offer {n}

- **Campaign ID:** `{cid}`
- **Type:** event
- **Status:** demo_active

Message for {cid}.

### Validity

- **Start date:** 2026-12-01
- **End date:** 2026-12-05

{buttons}
"""


HEADER = "# Campaigns\n\n> **Data status:** DEMO_ONLY_NOT_VERIFIED  \n> **Currency:** INR\n\n"


def test_real_file_has_three_campaigns(catalog: CampaignCatalog) -> None:
    assert list(catalog.campaigns) == [
        "free-dental-checkup-camp",
        "teeth-whitening-festive-offer",
        "braces-aligners-consultation",
    ]
    assert catalog.data_status == "DEMO_ONLY_NOT_VERIFIED"
    assert catalog.currency == "INR" and catalog.timezone == "Asia/Kolkata"
    assert "Shared Agent Rules" in catalog.shared_rules_markdown


def test_campaign_fields(catalog: CampaignCatalog) -> None:
    camp = catalog.campaigns["free-dental-checkup-camp"]
    assert camp.title == "Free Dental Check-up Camp"
    assert camp.type == "event" and camp.status == "demo_active" and camp.is_active
    assert camp.message_text.startswith(
        "Srishti Dental Clinic is hosting a Free Dental Check-up Camp"
    )
    assert [b.id for b in camp.buttons] == ["interested", "not_interested"]
    assert [b.label for b in camp.buttons] == ["I'm Interested", "Not Interested"]
    assert camp.validity_start == date(2026, 12, 1) and camp.validity_end == date(2026, 12, 12)
    assert camp.validity_display == "1 December 2026 to 12 December 2026"
    whitening = catalog.campaigns["teeth-whitening-festive-offer"]
    assert whitening.validity_display == "1 December 2026 to 31 December 2026"


def test_raw_markdown_is_per_campaign(catalog: CampaignCatalog) -> None:
    raw = catalog.campaigns["teeth-whitening-festive-offer"].raw_markdown
    assert "Sample offer price:** 3000" in raw
    assert "free-dental-checkup-camp" not in raw and "Shared Agent Rules" not in raw


def test_all_campaigns_are_demo(catalog: CampaignCatalog) -> None:
    assert all(c.is_demo for c in catalog.campaigns.values())


def test_campaign_without_buttons_is_skipped(
    write_md: Callable[[str, str], Path], caplog: pytest.LogCaptureFixture
) -> None:
    text = HEADER + campaign(1, "good-one") + campaign(2, "bad-one", buttons="")
    with caplog.at_level(logging.WARNING):
        cat = load_campaign_catalog(write_md("c.md", text))
    assert list(cat.campaigns) == ["good-one"]
    assert any(r.msg == "campaign_skipped" for r in caplog.records)


def test_duplicate_ids_fail(write_md: Callable[[str, str], Path]) -> None:
    text = HEADER + campaign(1, "same") + campaign(2, "same")
    with pytest.raises(KnowledgeLoadError, match="duplicate"):
        load_campaign_catalog(write_md("c.md", text))


def test_zero_valid_campaigns_fail(write_md: Callable[[str, str], Path]) -> None:
    with pytest.raises(KnowledgeLoadError, match="no valid campaigns"):
        load_campaign_catalog(write_md("c.md", HEADER + campaign(1, "BAD ID")))


def test_missing_and_empty_file_fail(tmp_path: Path, write_md: Callable[[str, str], Path]) -> None:
    with pytest.raises(KnowledgeLoadError, match="not found"):
        load_campaign_catalog(tmp_path / "nope.md")
    with pytest.raises(KnowledgeLoadError, match="empty"):
        load_campaign_catalog(write_md("c.md", "\n"))


def test_unexpected_data_status_warns_but_stays_demo(
    write_md: Callable[[str, str], Path], caplog: pytest.LogCaptureFixture
) -> None:
    text = "# Campaigns\n\n> **Data status:** VERIFIED\n\n" + campaign(1, "x-one")
    with caplog.at_level(logging.WARNING):
        cat = load_campaign_catalog(write_md("c.md", text))
    assert cat.data_status == "VERIFIED"
    assert cat.campaigns["x-one"].is_demo is True
    assert any(r.msg == "campaign_data_status_unexpected" for r in caplog.records)
    assert cat.campaigns["x-one"].validity_display == "1 December 2026 to 5 December 2026"
