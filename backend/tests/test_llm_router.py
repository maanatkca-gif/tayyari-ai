"""Mocked tests for Groq-only LLM router: primary routing, fallback across Groq models, retry, cooldown, QuotaExhausted."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from openai import RateLimitError
from pydantic import BaseModel

from app.llm.quota import quota
from app.llm.router import QuotaExhausted, complete


class SampleSchema(BaseModel):
    answer: str


def _make_response(content: str, tokens: int = 42):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(total_tokens=tokens),
    )


@pytest.fixture(autouse=True)
def reset_quota_and_env(monkeypatch):
    quota.reset()
    monkeypatch.setenv("GROQ_API_KEY", "test-groq")
    from app.core.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


async def test_router_succeeds_on_primary_and_retries_invalid_json():
    create_mock = AsyncMock(
        side_effect=[
            _make_response("not json"),
            _make_response('{"answer": "ok"}'),
        ]
    )
    fake_client = MagicMock()
    fake_client.chat.completions.create = create_mock

    with patch("app.llm.router.get_client", return_value=fake_client):
        res = await complete("grade", [{"role": "user", "content": "hi"}], SampleSchema)

    assert res.answer == "ok"
    assert create_mock.await_count == 2


async def test_router_falls_back_to_second_groq_model_on_rate_limit():
    rate_err = RateLimitError(
        message="rate limited",
        response=MagicMock(headers={"retry-after": "30"}, status_code=429),
        body=None,
    )
    fake_client = MagicMock()
    fake_client.chat.completions.create = AsyncMock(
        side_effect=[rate_err, _make_response('{"answer": "groq-fallback"}')]
    )

    with patch("app.llm.router.get_client", return_value=fake_client):
        res = await complete("grade", [{"role": "user", "content": "hi"}], SampleSchema)

    assert res.answer == "groq-fallback"


async def test_router_raises_quota_exhausted_when_no_keys(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    with pytest.raises(QuotaExhausted):
        await complete("grade", [{"role": "user", "content": "hi"}], SampleSchema)
