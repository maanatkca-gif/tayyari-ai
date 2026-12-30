"""Per-model quota tracking (RPM, RPD, TPM, TPD) with cooldown support for Groq."""

import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import async_session_factory
from app.models.tables import LLMUsage


@dataclass(frozen=True)
class ModelRoute:
    """A concrete Groq model + output token cap."""

    provider: str
    model: str
    max_tokens: int


class QuotaTracker:
    """Tracks per-model request and token usage per minute and per day."""

    def __init__(self) -> None:
        self._minute_requests: dict[str, list[float]] = defaultdict(list)
        self._minute_tokens: dict[str, list[tuple[float, int]]] = defaultdict(list)
        self._day_requests: dict[tuple[str, str], int] = defaultdict(int)
        self._day_tokens: dict[tuple[str, str], int] = defaultdict(int)
        self._cooldown_until: dict[str, float] = {}

    def _today_key(self) -> str:
        return datetime.now(UTC).strftime("%Y-%m-%d")

    def _limits(self) -> tuple[int, int, int, int]:
        settings = get_settings()
        return (
            settings.groq_rpm_limit,
            settings.groq_rpd_limit,
            settings.groq_tpm_limit,
            settings.groq_tpd_limit,
        )

    def _prune_minute(self, key: str, now: float) -> None:
        cutoff = now - 60.0
        self._minute_requests[key] = [t for t in self._minute_requests[key] if t > cutoff]
        self._minute_tokens[key] = [(t, tok) for t, tok in self._minute_tokens[key] if t > cutoff]

    async def available(self, route: ModelRoute) -> bool:
        """Return True if Groq key is set, route has remaining quota, and is not cooling down."""
        settings = get_settings()
        if route.provider != "groq" or not settings.groq_api_key:
            return False

        key = f"{route.provider}:{route.model}"
        now = time.monotonic()
        if self._cooldown_until.get(key, 0.0) > now:
            return False

        self._prune_minute(key, now)
        rpm_lim, rpd_lim, tpm_lim, tpd_lim = self._limits()
        day = self._today_key()

        if len(self._minute_requests[key]) >= rpm_lim:
            return False
        if sum(tok for _, tok in self._minute_tokens[key]) >= tpm_lim:
            return False
        if self._day_requests[(day, key)] >= rpd_lim:
            return False
        return self._day_tokens[(day, key)] < tpd_lim

    async def record(self, route: ModelRoute, usage: object | None) -> None:
        """Record a completed request's token usage in memory and database."""
        total_tokens = int(getattr(usage, "total_tokens", 0) or 0)
        key = f"{route.provider}:{route.model}"
        now = time.monotonic()
        day = self._today_key()

        self._minute_requests[key].append(now)
        self._minute_tokens[key].append((now, total_tokens))
        self._day_requests[(day, key)] += 1
        self._day_tokens[(day, key)] += total_tokens

        try:
            async with async_session_factory() as session:
                stmt = select(LLMUsage).where(
                    LLMUsage.day == day,
                    LLMUsage.provider == route.provider,
                    LLMUsage.model == route.model,
                )
                row = (await session.execute(stmt)).scalar_one_or_none()
                if row is None:
                    row = LLMUsage(
                        day=day,
                        provider=route.provider,
                        model=route.model,
                        requests=1,
                        tokens=total_tokens,
                    )
                    session.add(row)
                else:
                    row.requests += 1
                    row.tokens += total_tokens
                await session.commit()
        except Exception:
            pass

    async def cool_down(self, route: ModelRoute, exc: Exception) -> None:
        """Apply a cooldown period honoring retry-after header if available."""
        retry_after = 60.0
        response = getattr(exc, "response", None)
        if response is not None:
            headers = getattr(response, "headers", {}) or {}
            raw = headers.get("retry-after") or headers.get("Retry-After")
            if raw:
                try:
                    retry_after = max(1.0, float(raw))
                except ValueError:
                    retry_after = 60.0
        key = f"{route.provider}:{route.model}"
        self._cooldown_until[key] = time.monotonic() + retry_after

    def reset(self) -> None:
        """Reset in-memory counters (used by tests)."""
        self._minute_requests.clear()
        self._minute_tokens.clear()
        self._day_requests.clear()
        self._day_tokens.clear()
        self._cooldown_until.clear()


quota = QuotaTracker()
