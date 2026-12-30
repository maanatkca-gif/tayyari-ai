"""Authentication, rate limiting, and SSRF protection utilities."""

import ipaddress
import socket
import time
from collections import defaultdict
from urllib.parse import urlparse

import jwt
from fastapi import Depends, Header, HTTPException, Request, status

from app.core.config import Settings, get_settings


class SSRFBlockedError(ValueError):
    """Raised when a URL targets a disallowed scheme or private/loopback address."""


def validate_public_url(url: str) -> str:
    """Validate that a URL uses http/https and resolves only to public IP addresses."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise SSRFBlockedError(f"Disallowed URL scheme: {parsed.scheme}")
    hostname = parsed.hostname
    if not hostname:
        raise SSRFBlockedError("URL missing hostname")
    if hostname.lower() in {"localhost", "127.0.0.1", "::1", "0.0.0.0"}:
        raise SSRFBlockedError("Loopback hostname blocked")

    try:
        addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"Could not resolve hostname: {hostname}") from exc

    for info in addr_info:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise SSRFBlockedError(f"Non-public IP blocked: {ip_str}")
    return url


class InMemoryRateLimiter:
    """Simple per-user sliding-window rate limiter."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        timestamps = [t for t in self._hits[key] if t > cutoff]
        if len(timestamps) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please slow down.",
            )
        timestamps.append(now)
        self._hits[key] = timestamps


rate_limiter = InMemoryRateLimiter(max_requests=120, window_seconds=60)


async def get_current_user_id(
    request: Request,
    authorization: str | None = Header(default=None),
    x_demo_user: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    """Extract authenticated user ID from Supabase JWT or local dev bypass."""
    user_id: str | None = None

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        if settings.supabase_jwt_secret:
            try:
                payload = jwt.decode(
                    token,
                    settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                )
                user_id = str(payload.get("sub") or "")
            except jwt.PyJWTError as exc:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication token",
                ) from exc
        elif settings.dev_auth_bypass:
            user_id = token or "demo-user"

    if not user_id and settings.dev_auth_bypass:
        user_id = (x_demo_user or "demo-user").strip() or "demo-user"

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    rate_limiter.check(f"{user_id}:{request.client.host if request.client else 'unknown'}")
    return user_id
