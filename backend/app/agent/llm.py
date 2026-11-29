"""LLM client protocol, the Anthropic implementation (R1, R2) and a deterministic FakeLLM."""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

import anthropic
from pydantic import BaseModel, Field

from app.config import Settings

logger = logging.getLogger("app.llm")

Intent = Literal[
    "clinic_question",
    "campaign_followup",
    "campaign_comparison",
    "medical_advice",
    "booking_request",
    "greeting",
    "out_of_scope",
]


class IntentResult(BaseModel):
    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0)


@dataclass
class LLMResult:
    text: str
    stop_reason: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)


class LLMUnavailable(RuntimeError):
    """Timeout, API error, refusal or empty output. Callers fall back to safe text."""


SystemBlocks = list[dict[str, Any]]
Messages = list[dict[str, Any]]


class LLMClient(Protocol):
    async def classify(self, *, system: SystemBlocks, messages: Messages) -> IntentResult: ...

    async def complete(self, *, system: SystemBlocks, messages: Messages) -> LLMResult: ...


class AnthropicLLM:
    """Claude Haiku 5.5 via the official SDK. No sampling params, no prefill (R2)."""

    def __init__(self, settings: Settings, client: anthropic.AsyncAnthropic | None = None) -> None:
        if client is None:
            key = (
                settings.anthropic_api_key.get_secret_value()
                if settings.anthropic_api_key
                else None
            )
            client = anthropic.AsyncAnthropic(api_key=key)
        self._model = settings.anthropic_model
        self._max_tokens = settings.llm_max_tokens
        self._effort = settings.llm_effort
        self._classify_client = client.with_options(
            timeout=settings.llm_classify_timeout_seconds, max_retries=0
        )
        self._answer_client = client.with_options(
            timeout=settings.llm_answer_timeout_seconds, max_retries=settings.llm_answer_max_retries
        )

    async def classify(self, *, system: SystemBlocks, messages: Messages) -> IntentResult:
        started = time.perf_counter()
        try:
            message = await self._classify_client.messages.parse(
                model=self._model,
                max_tokens=1024,
                system=system,  # type: ignore[arg-type]
                messages=messages,  # type: ignore[arg-type]
                thinking={"type": "disabled"},
                output_config={"effort": "low"},
                output_format=IntentResult,
            )
        except anthropic.APIError as exc:
            logger.warning("llm_classify_error", extra={"error": type(exc).__name__})
            raise LLMUnavailable(type(exc).__name__) from exc
        if message.stop_reason == "refusal" or message.parsed_output is None:
            raise LLMUnavailable(f"classify:{message.stop_reason}")
        logger.info(
            "llm_classify",
            extra={
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "intent": message.parsed_output.intent,
            },
        )
        return message.parsed_output

    async def complete(self, *, system: SystemBlocks, messages: Messages) -> LLMResult:
        started = time.perf_counter()
        try:
            message = await self._answer_client.messages.create(  # type: ignore[call-overload]
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=messages,
                output_config={"effort": self._effort},
            )
        except anthropic.APIError as exc:
            logger.warning("llm_answer_error", extra={"error": type(exc).__name__})
            raise LLMUnavailable(type(exc).__name__) from exc
        if message.stop_reason == "refusal":
            raise LLMUnavailable("refusal")
        text = "".join(b.text for b in message.content if b.type == "text").strip()
        if not text:
            raise LLMUnavailable(f"empty:{message.stop_reason}")
        usage = {
            "input_tokens": message.usage.input_tokens,
            "output_tokens": message.usage.output_tokens,
            "cache_read_input_tokens": message.usage.cache_read_input_tokens,
            "cache_creation_input_tokens": message.usage.cache_creation_input_tokens,
        }
        logger.info(
            "llm_answer",
            extra={
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "stop_reason": message.stop_reason,
                **usage,
            },
        )
        return LLMResult(text=text, stop_reason=message.stop_reason, usage=usage)


# --------------------------------------------------------------------------------------------
# FakeLLM: scripted in unit tests, rule-based for LLM_PROVIDER=fake (offline dev and E2E).
# --------------------------------------------------------------------------------------------

_TAG_RE = re.compile(r"<(?P<tag>[a-z_]+)(?P<attrs>[^>]*)>\n?(?P<body>.*?)\n?</(?P=tag)>", re.DOTALL)


def _blocks_text(system: SystemBlocks) -> str:
    return "\n".join(str(b.get("text", "")) for b in system)


def _last_user_text(messages: Messages) -> str:
    for message in reversed(messages):
        if message.get("role") == "user":
            content = message.get("content")
            text = (
                content
                if isinstance(content, str)
                else " ".join(str(c.get("text", "")) for c in content or [] if isinstance(c, dict))
            )
            match = re.search(r"<patient_message>(.*?)</patient_message>", text, re.DOTALL)
            return (match.group(1) if match else text).strip()
    return ""


def _rule_based_intent(text: str, system_text: str) -> IntentResult:
    from app.agent.heuristics import heuristic_intent

    has_active = "ACTIVE campaign:" in system_text and "ACTIVE campaign: none" not in system_text
    return IntentResult(intent=heuristic_intent(text, has_active), confidence=0.6)


def _rule_based_reply(system: SystemBlocks, messages: Messages) -> str:
    """Deterministic, knowledge-derived replies so the offline demo and E2E tests are realistic."""
    text = _blocks_text(system)
    question = _last_user_text(messages).lower()
    campaigns = [m for m in _TAG_RE.finditer(text) if m.group("tag") == "active_campaign"]
    if campaigns:
        parts = []
        for match in campaigns:
            body = match.group("body")
            title = re.search(r"^## Campaign \d+\.\s*(.+)$", body, re.MULTILINE)
            name = title.group(1).strip() if title else "this campaign"
            facts = [
                line.strip().lstrip("- ").replace("**", "*").replace("*Display text:*", "*Valid:*")
                for line in body.split("\n")
                if re.match(
                    r"^\s*- \*\*(Title|Display date|Start time|End time|Discount percentage|"
                    r"Sample offer price|Sample regular price|Display text|Doctor|"
                    r"Description)",
                    line,
                )
            ]
            parts.append(f"*{name}* (demo):\n" + "\n".join(f"• {f}" for f in facts[:6]))
        lead = "Thanks for your interest! " if "tapped" in question else ""
        return lead + "\n\n".join(parts) + "\n\nPlease contact the clinic to confirm."
    if any(k in question for k in ("hour", "open", "timing", "time", "sunday", "monday")):
        return (
            "We're closed on Mondays, open Tuesday to Saturday from 9:00 AM to 8:00 PM, and "
            "Sunday from 11:00 AM to 5:00 PM (IST)."
        )
    if any(k in question for k in ("where", "address", "location", "located")):
        return (
            "We're at 1st Floor, K.R.B. House, H. No. 1-65/29, Road No. 9, Kakatiya Hills, "
            "Madhapur, Hyderabad - 500 081."
        )
    if any(k in question for k in ("price", "cost", "fee", "charge", "how much")):
        from app.agent.prompts import PRICING_POLICY_TEXT

        return PRICING_POLICY_TEXT
    if any(k in question for k in ("doctor", "dentist", "manasa")):
        return "Dr. A. Manasa is the founder and lead dentist. She completed her BDS in 2011."
    if any(k in question for k in ("invisalign", "braces", "aligner")):
        return (
            "Yes, we offer both braces and Invisalign. A consultation is required, "
            "and cost is discussed there."
        )
    from app.agent.prompts import FALLBACK_TEXT

    return FALLBACK_TEXT


IntentSpec = str | Callable[[SystemBlocks, Messages], str] | None
ReplySpec = str | Callable[[SystemBlocks, Messages], str] | None


class FakeLLM:
    """Records every call. `intent`/`reply` may be fixed values or callables; when omitted the
    rule-based behaviour is used. `fail_classify`/`fail_complete` raise LLMUnavailable."""

    def __init__(
        self,
        *,
        intent: IntentSpec = None,
        reply: ReplySpec = None,
        fail_classify: bool = False,
        fail_complete: bool = False,
        delay_seconds: float = 0.0,
    ) -> None:
        self.intent = intent
        self.reply = reply
        self.fail_classify = fail_classify
        self.fail_complete = fail_complete
        self.delay_seconds = delay_seconds
        self.classify_calls: list[dict[str, Any]] = []
        self.complete_calls: list[dict[str, Any]] = []

    async def _maybe_delay(self) -> None:
        if self.delay_seconds:
            import asyncio

            await asyncio.sleep(self.delay_seconds)

    async def classify(self, *, system: SystemBlocks, messages: Messages) -> IntentResult:
        self.classify_calls.append({"system": system, "messages": messages})
        await self._maybe_delay()
        if self.fail_classify:
            raise LLMUnavailable("fake-classify-failure")
        if self.intent is None:
            return _rule_based_intent(
                _last_user_text(messages), _blocks_text(system) + str(messages)
            )
        value = self.intent(system, messages) if callable(self.intent) else self.intent
        return IntentResult(intent=value, confidence=0.9)

    async def complete(self, *, system: SystemBlocks, messages: Messages) -> LLMResult:
        self.complete_calls.append({"system": system, "messages": messages})
        await self._maybe_delay()
        if self.fail_complete:
            raise LLMUnavailable("fake-complete-failure")
        if self.reply is None:
            return LLMResult(text=_rule_based_reply(system, messages), stop_reason="end_turn")
        value = self.reply(system, messages) if callable(self.reply) else self.reply
        return LLMResult(text=value, stop_reason="end_turn")

    @property
    def last_system_text(self) -> str:
        return _blocks_text(self.complete_calls[-1]["system"]) if self.complete_calls else ""


def build_llm(settings: Settings) -> LLMClient:
    if settings.llm_provider == "fake":
        return FakeLLM()
    return AnthropicLLM(settings)
