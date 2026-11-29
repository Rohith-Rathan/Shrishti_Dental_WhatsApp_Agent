import pytest
from pydantic import SecretStr, ValidationError

from app.config import Settings


def make(**kw: object) -> Settings:
    return Settings(_env_file=None, **kw)  # type: ignore[call-arg, arg-type]


def test_origins_are_exact_and_trailing_slash_trimmed() -> None:
    s = make(allowed_origins="https://a.example.com/, http://localhost:5173")
    assert s.allowed_origin_list == ["https://a.example.com", "http://localhost:5173"]


@pytest.mark.parametrize("origins", ["*", "https://*.vercel.app", "ftp://x.example"])
def test_wildcards_and_bad_schemes_rejected(origins: str) -> None:
    with pytest.raises(ValidationError):
        make(allowed_origins=origins)


def test_production_refuses_fake_llm_and_message_logging() -> None:
    with pytest.raises(ValidationError, match="LLM_PROVIDER=fake"):
        make(app_env="production", llm_provider="fake")
    with pytest.raises(ValidationError, match="LOG_MESSAGE_CONTENT"):
        make(app_env="production", log_message_content=True, anthropic_api_key="sk-ant-x")


def test_llm_configured() -> None:
    assert make(llm_provider="fake").llm_configured
    assert not make(llm_provider="anthropic", anthropic_api_key=None).llm_configured
    assert make(llm_provider="anthropic", anthropic_api_key=SecretStr("sk-ant-abc")).llm_configured


def test_relative_knowledge_dir_resolves_to_backend() -> None:
    s = make(knowledge_dir="./data")
    assert s.knowledge_dir.is_absolute() and s.knowledge_dir.name == "data"
