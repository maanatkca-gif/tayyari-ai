"""SSRF-safe web fetching, RSS/API adapters, and content extraction."""

import asyncio
import hashlib
import html
import re
import time
from collections import defaultdict
from urllib.parse import urljoin, urlparse

import feedparser
import httpx
import trafilatura

from app.core.config import get_settings
from app.core.security import SSRFBlockedError, validate_public_url

_domain_last_request: dict[str, float] = defaultdict(float)

ALLOWLISTED_FEEDS: list[dict[str, str]] = [
    {"name": "MDN Blog", "url": "https://developer.mozilla.org/en-US/blog/rss.xml", "topic": "Web Development"},
    {"name": "DEV Community", "url": "https://dev.to/feed/tag/webdev", "topic": "Web Development"},
    {"name": "web.dev", "url": "https://web.dev/feed.xml", "topic": "Web Development"},
]


def content_hash(text: str) -> str:
    """Compute SHA-256 hex digest for deduplication."""
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def sanitize_text(raw: str) -> str:
    """Strip HTML tags and unescape entities safely before storing or rendering."""
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    cleaned = html.unescape(no_tags)
    return re.sub(r"\s+", " ", cleaned).strip()


async def _respect_domain_rate_limit(url: str) -> None:
    host = urlparse(url).hostname or ""
    now = time.monotonic()
    elapsed = now - _domain_last_request[host]
    if elapsed < 1.0:
        await asyncio.sleep(1.0 - elapsed)
    _domain_last_request[host] = time.monotonic()


async def safe_fetch_text(url: str) -> str:
    """Fetch a public URL with SSRF checks on initial URL and redirects, 2MB cap, and 10s timeout."""
    settings = get_settings()
    current_url = validate_public_url(url)

    async with httpx.AsyncClient(
        timeout=settings.scrape_timeout_seconds,
        follow_redirects=False,
        headers={"User-Agent": "TayyariAI-StudyBot/1.0 (+https://tayyari.local)"},
    ) as client:
        for _ in range(4):
            await _respect_domain_rate_limit(current_url)
            resp = await client.get(current_url)
            if resp.is_redirect and "location" in resp.headers:
                next_url = urljoin(current_url, resp.headers["location"])
                current_url = validate_public_url(next_url)
                continue
            resp.raise_for_status()
            if len(resp.content) > settings.scrape_max_bytes:
                raise ValueError("Response exceeds 2 MB cap")
            return resp.text
    raise SSRFBlockedError("Too many redirects")


def extract_clean_article(raw_html: str, url: str) -> str:
    """Extract main readable text using trafilatura, falling back to tag stripping."""
    extracted = trafilatura.extract(raw_html, url=url, include_comments=False, include_tables=False)
    if extracted:
        return extracted.strip()
    return sanitize_text(raw_html)


async def fetch_rss_entries(feed_url: str, limit: int = 8) -> list[dict[str, str]]:
    """Fetch and parse an allow-listed RSS feed safely."""
    try:
        xml_text = await safe_fetch_text(feed_url)
    except Exception:
        return []
    parsed = feedparser.parse(xml_text)
    items: list[dict[str, str]] = []
    for entry in parsed.entries[:limit]:
        link = str(getattr(entry, "link", "") or "")
        title = sanitize_text(str(getattr(entry, "title", "") or ""))
        summary = sanitize_text(str(getattr(entry, "summary", "") or ""))
        if link and title:
            items.append({"url": link, "title": title, "summary": summary[:600]})
    return items


async def search_hn_algolia(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Query Hacker News Algolia official public API."""
    url = "https://hn.algolia.com/api/v1/search"
    try:
        validate_public_url(url)
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params={"query": query, "tags": "story", "hitsPerPage": limit})
            resp.raise_for_status()
            hits = resp.json().get("hits", [])
            results: list[dict[str, str]] = []
            for h in hits:
                hit_url = h.get("url")
                title = h.get("title")
                if hit_url and title:
                    results.append({"url": str(hit_url), "title": sanitize_text(str(title)), "summary": ""})
            return results
    except Exception:
        return []
