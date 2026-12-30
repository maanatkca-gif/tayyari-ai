"""Central LLM router — Groq-only, the ONLY module allowed to import provider SDKs."""

import json
from typing import TypeVar

import structlog
from openai import APIError, AsyncOpenAI, RateLimitError
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.llm.quota import ModelRoute, quota

log = structlog.get_logger()

T = TypeVar("T", bound=BaseModel)

BASE_URLS = {
    "groq": "https://api.groq.com/openai/v1",
}


class QuotaExhausted(RuntimeError):
    """Raised when no Groq route is available or all routes fail."""

    def __init__(self, task: str) -> None:
        super().__init__(f"Quota exhausted for task: {task}")
        self.task = task


def build_routes(task: str) -> list[ModelRoute]:
    """Return ordered Groq model routes for a given task."""
    settings = get_settings()
    smart = ModelRoute("groq", settings.model_smart, 1800)
    fast = ModelRoute("groq", settings.model_fast, 800)
    verify = ModelRoute("groq", settings.model_verify, 1000)

    table: dict[str, list[ModelRoute]] = {
        "plan": [smart, fast],
        "lesson": [smart, fast],
        "quiz_generate": [
            ModelRoute("groq", settings.model_smart, 2500),
            ModelRoute("groq", settings.model_fast, 2500),
        ],
        "quiz_verify": [
            verify,
            ModelRoute("groq", settings.model_fast, 1000),
        ],
        "grade": [fast, smart],
        "profile": [fast, smart],
        "news_summary": [fast, smart],
    }
    return list(table.get(task, [fast, smart]))


def get_client(provider: str = "groq") -> AsyncOpenAI:
    """Instantiate an OpenAI-compatible async client for Groq."""
    settings = get_settings()
    return AsyncOpenAI(api_key=settings.groq_api_key, base_url=BASE_URLS[provider])


async def complete(task: str, messages: list[dict[str, str]], schema: type[T]) -> T:
    """Execute a Groq LLM completion with routing, quota tracking, and 1 JSON validation retry."""
    for route in build_routes(task):
        if not await quota.available(route):
            continue
        client = get_client(route.provider)
        attempt_messages = list(messages)
        for attempt in range(2):
            try:
                res = await client.chat.completions.create(
                    model=route.model,
                    messages=attempt_messages,  # type: ignore[arg-type]
                    max_tokens=route.max_tokens,
                    response_format={"type": "json_object"},
                )
                await quota.record(route, getattr(res, "usage", None))
                content = res.choices[0].message.content or "{}"
                return schema.model_validate_json(content)
            except RateLimitError as exc:
                await quota.cool_down(route, exc)
                log.warning("llm_rate_limited", task=task, model=route.model)
                break
            except ValidationError as exc:
                log.warning(
                    "llm_validation_failed",
                    task=task,
                    model=route.model,
                    attempt=attempt + 1,
                    error=str(exc),
                )
                if attempt == 0:
                    schema_str = json.dumps(schema.model_json_schema())
                    attempt_messages = attempt_messages + [
                        {
                            "role": "user",
                            "content": f"Your previous JSON was invalid. Reply with one valid JSON object matching: {schema_str}",
                        }
                    ]
                    continue
                break
            except APIError as exc:
                log.warning("llm_api_error", task=task, model=route.model, error=str(exc))
                break

    raise QuotaExhausted(task)
