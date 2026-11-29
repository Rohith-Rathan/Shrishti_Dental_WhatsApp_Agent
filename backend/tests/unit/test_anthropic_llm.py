"""AnthropicLLM request shape and error mapping, using a stub SDK client (no network)."""

from types import SimpleNamespace
from typing import Any

import anthropic
import httpx
import pytest

from app.agent.llm import AnthropicLLM, FakeLLM, IntentResult, LLMUnavailable, build_llm
from app.config import Settings


class StubMessages:
    def __init__(
        self, parse_result: Any = None, create_result: Any = None, error: Exception | None = None
    ):
        self.parse_result, self.create_result, self.error = parse_result, create_result, error
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def parse(self, **kwargs: Any) -> Any:
        self.calls.append(("parse", kwargs))
        if self.error:
            raise self.error
        return self.parse_result

    async def create(self, **kwargs: Any) -> Any:
        self.calls.append(("create", kwargs))
        if self.error:
            raise self.error
        return self.create_result


class StubClient:
    def __init__(self, messages: StubMessages):
        self.messages = messages
        self.options: list[dict[str, Any]] = []

    def with_options(self, **kwargs: Any) -> "StubClient":
        self.options.append(kwargs)
        return self


def settings() -> Settings:
    return Settings(_env_file=None, anthropic_api_key="sk-ant-test")  # type: ignore[call-arg, arg-type]


def usage() -> SimpleNamespace:
    return SimpleNamespace(
        input_tokens=10,
        output_tokens=5,
        cache_read_input_tokens=7000,
        cache_creation_input_tokens=0,
    )


def text_message(text: str, stop: str = "end_turn") -> SimpleNamespace:
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)], stop_reason=stop, usage=usage()
    )


async def test_complete_request_shape_and_timeouts() -> None:
    messages = StubMessages(create_result=text_message("Hello"))
    client = StubClient(messages)
    llm = AnthropicLLM(settings(), client=client)  # type: ignore[arg-type]
    result = await llm.complete(
        system=[{"type": "text", "text": "s"}], messages=[{"role": "user", "content": "hi"}]
    )
    assert result.text == "Hello" and result.usage["cache_read_input_tokens"] == 7000
    assert client.options == [
        {"timeout": 3.0, "max_retries": 0},
        {"timeout": 6.0, "max_retries": 1},
    ]
    _, kwargs = messages.calls[0]
    assert kwargs["model"] == "claude-haiku-5-5" and kwargs["output_config"] == {"effort": "low"}
    assert "temperature" not in kwargs and "top_p" not in kwargs


async def test_classify_uses_structured_output_without_thinking() -> None:
    parsed = SimpleNamespace(
        parsed_output=IntentResult(intent="greeting", confidence=0.9), stop_reason="end_turn"
    )
    messages = StubMessages(parse_result=parsed)
    llm = AnthropicLLM(settings(), client=StubClient(messages))  # type: ignore[arg-type]
    result = await llm.classify(system=[], messages=[{"role": "user", "content": "hi"}])
    assert result.intent == "greeting"
    _, kwargs = messages.calls[0]
    assert kwargs["output_format"] is IntentResult and kwargs["thinking"] == {"type": "disabled"}


@pytest.mark.parametrize(
    "message",
    [text_message("", "max_tokens"), text_message("x", "refusal")],
)
async def test_empty_or_refused_answers_raise(message: SimpleNamespace) -> None:
    llm = AnthropicLLM(settings(), client=StubClient(StubMessages(create_result=message)))  # type: ignore[arg-type]
    with pytest.raises(LLMUnavailable):
        await llm.complete(system=[], messages=[])


async def test_classify_refusal_or_unparsed_raises() -> None:
    parsed = SimpleNamespace(parsed_output=None, stop_reason="refusal")
    llm = AnthropicLLM(settings(), client=StubClient(StubMessages(parse_result=parsed)))  # type: ignore[arg-type]
    with pytest.raises(LLMUnavailable):
        await llm.classify(system=[], messages=[])


async def test_api_errors_become_llm_unavailable() -> None:
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    error = anthropic.APIConnectionError(request=request)  # type: ignore[arg-type]
    llm = AnthropicLLM(settings(), client=StubClient(StubMessages(error=error)))  # type: ignore[arg-type]
    with pytest.raises(LLMUnavailable):
        await llm.complete(system=[], messages=[])
    with pytest.raises(LLMUnavailable):
        await llm.classify(system=[], messages=[])


def test_build_llm_selects_provider() -> None:
    assert isinstance(build_llm(Settings(_env_file=None, llm_provider="fake")), FakeLLM)  # type: ignore[call-arg]
    assert isinstance(build_llm(settings()), AnthropicLLM)
