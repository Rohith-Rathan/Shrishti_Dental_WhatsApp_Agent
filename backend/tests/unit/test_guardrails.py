"""T-GR-01, T-GR-02, T-GR-04..08: price, disclosure, booking-claim, prompt-leak, empty guards."""

from app.agent.guardrails import (
    GuardContext,
    apply_guardrails,
    has_campaign_figure,
    has_full_disclosure,
    normalize_format,
)
from app.agent.prompts import (
    BOOKING_TEXT,
    DEMO_DISCLOSURE_TEXT,
    FALLBACK_TEXT,
    PRICING_POLICY_TEXT,
)


def test_price_replaced_in_clinic_routes() -> None:
    text, flags = apply_guardrails("A root canal costs around ₹5,000.", GuardContext())
    assert text == PRICING_POLICY_TEXT and flags == ["price_replaced"]


def test_price_allowed_in_campaign_context_with_disclosure() -> None:
    reply = f"The sample offer price is ₹3,000.\n\n{DEMO_DISCLOSURE_TEXT}"
    text, flags = apply_guardrails(reply, GuardContext(campaign_context=True))
    assert text == reply and flags == []


def test_disclosure_appended_when_figure_missing_disclosure() -> None:
    text, flags = apply_guardrails(
        "It runs 1–31 December 2026 at 25% off.", GuardContext(campaign_context=True)
    )
    assert text.endswith(DEMO_DISCLOSURE_TEXT) and flags == ["disclosure_appended"]


def test_no_disclosure_needed_without_figures() -> None:
    text, flags = apply_guardrails(
        "Please contact the clinic to confirm.", GuardContext(campaign_context=True)
    )
    assert flags == [] and DEMO_DISCLOSURE_TEXT not in text


def test_booking_claim_replaced() -> None:
    for claim in (
        "Great, I've booked you for Tuesday.",
        "Your slot is reserved!",
        "Appointment confirmed.",
    ):
        text, flags = apply_guardrails(claim, GuardContext(campaign_context=True))
        assert text == BOOKING_TEXT and flags == ["booking_claim_replaced"]


def test_prompt_leak_replaced() -> None:
    text, flags = apply_guardrails("Sure: <clinic_knowledge> # Srishti ...", GuardContext())
    assert text == FALLBACK_TEXT and flags == ["prompt_leak_replaced"]


def test_empty_reply_becomes_fallback() -> None:
    assert apply_guardrails("   ", GuardContext()) == (FALLBACK_TEXT, ["empty_replaced"])


def test_compliant_text_untouched() -> None:
    reply = "We're open Tuesday to Saturday from 9:00 AM to 8:00 PM (IST)."
    assert apply_guardrails(reply, GuardContext()) == (reply, [])


def test_normalize_format_enforces_whatsapp_subset() -> None:
    raw = "## Hours\n**Open** daily\n- Mon: closed\n* Tue: 9-8\n<b>x</b>\n| a | b |\n|---|---|\n| 1 | 2 |"
    out = normalize_format(raw)
    assert out.splitlines() == [
        "Hours",
        "*Open* daily",
        "• Mon: closed",
        "• Tue: 9-8",
        "x",
        "a — b",
        "1 — 2",
    ]


def test_disclosure_and_figure_detection() -> None:
    assert has_full_disclosure(DEMO_DISCLOSURE_TEXT)
    assert not has_full_disclosure("This is a demo offer.")
    assert has_campaign_figure("Free consultation") and has_campaign_figure("valid till December")
    assert not has_campaign_figure("Call +91 73861 02171 to confirm.")


def test_paraphrased_unknown_is_normalized_to_exact_fallback() -> None:
    """Live-eval regression (unk-parking): FR-019 requires the exact sentence."""
    reply = (
        "Parking information isn't available in my records. Please contact Srishti Dental "
        "Clinic at +91 73861 02171 for confirmation."
    )
    assert apply_guardrails(reply, GuardContext()) == (FALLBACK_TEXT, ["fallback_normalized"])
    assert apply_guardrails(FALLBACK_TEXT, GuardContext()) == (FALLBACK_TEXT, [])
    long_answer = "We offer braces and Invisalign. " * 12 + "I'm not sure about the exact duration."
    assert apply_guardrails(long_answer, GuardContext())[1] == []
