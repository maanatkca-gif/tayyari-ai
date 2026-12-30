"""News Radar agent: scheduled feed fetch, dedup, and <=40-word batch summaries."""

import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.prompts import NEWS_RADAR_PROMPT, with_schema
from app.llm.router import QuotaExhausted, complete
from app.models.tables import Document, NewsItem, Topic
from app.schemas.agents import NewsSummaryBatchOutput
from app.scraping.fetcher import ALLOWLISTED_FEEDS, content_hash, fetch_rss_entries, sanitize_text


def _trim_words(text: str, max_words: int = 40) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip(".,;:") + "..."


async def run_news_radar_cycle(db: AsyncSession) -> int:
    """Fetch allow-listed feeds, dedup, summarize in batches of 5, and store NewsItems."""
    topics = (await db.execute(select(Topic))).scalars().all()
    if not topics:
        return 0
    default_topic = topics[0]

    new_docs: list[tuple[Document, str]] = []
    for feed in ALLOWLISTED_FEEDS:
        entries = await fetch_rss_entries(feed["url"], limit=5)
        for entry in entries:
            url = entry["url"]
            exists = (await db.execute(select(Document).where(Document.url == url))).scalar_one_or_none()
            if exists:
                continue
            body = entry.get("summary") or entry["title"]
            c_hash = content_hash(body)
            dup = (await db.execute(select(Document).where(Document.content_hash == c_hash))).scalar_one_or_none()
            if dup:
                continue
            doc = Document(
                url=url,
                title=entry["title"][:250],
                source=feed["name"],
                published_at=datetime.now(UTC),
                content_hash=c_hash,
            )
            db.add(doc)
            await db.flush()
            new_docs.append((doc, sanitize_text(body)[:500]))

    if not new_docs:
        return 0

    created = 0
    for i in range(0, len(new_docs), 5):
        batch = new_docs[i : i + 5]
        summaries: dict[int, str] = {}
        try:
            payload = [{"document_id": d.id, "title": d.title, "excerpt": text} for d, text in batch]
            messages = [
                {"role": "system", "content": with_schema(NEWS_RADAR_PROMPT, NewsSummaryBatchOutput)},
                {"role": "user", "content": f"<articles>\n{json.dumps(payload)}\n</articles>"},
            ]
            out = await complete("news_summary", messages, NewsSummaryBatchOutput)
            summaries = {item.document_id: _trim_words(item.summary, 40) for item in out.items}
        except QuotaExhausted:
            summaries = {d.id: _trim_words(text or d.title, 40) for d, text in batch}

        for d, text in batch:
            db.add(
                NewsItem(
                    document_id=d.id,
                    topic_id=default_topic.id,
                    summary=summaries.get(d.id, _trim_words(text or d.title, 40)),
                )
            )
            created += 1

    await db.commit()
    return created
