"""Researcher agent (mostly code): DB cache -> free HN Algolia & allow-listed RSS -> extract & store."""

import hashlib
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tables import Chunk, Document
from app.schemas.agents import SourceExcerpt
from app.scraping.fetcher import (
    ALLOWLISTED_FEEDS,
    content_hash,
    extract_clean_article,
    fetch_rss_entries,
    safe_fetch_text,
    search_hn_algolia,
)


def lightweight_embed(text: str, dims: int = 384) -> list[float]:
    """Deterministic local feature-hash embedding (zero API quota)."""
    vec = [0.0] * dims
    for token in text.lower().split():
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=4).digest()
        idx = int.from_bytes(digest, "big") % dims
        vec[idx] += 1.0
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [round(v / norm, 4) for v in vec]


def chunk_text(text: str, chunk_size: int = 600) -> list[str]:
    """Split text into bounded chunks."""
    words = text.split()
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for word in words:
        if length + len(word) + 1 > chunk_size and current:
            chunks.append(" ".join(current))
            current = [word]
            length = len(word)
        else:
            current.append(word)
            length += len(word) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks[:8]


async def research_sources(
    db: AsyncSession,
    query: str,
    limit: int = 4,
) -> list[SourceExcerpt]:
    """Find fresh documents in DB first; if thin, query free HN Algolia API and allow-listed RSS feeds."""
    stmt = select(Document).order_by(Document.id.desc()).limit(12)
    docs: Sequence[Document] = (await db.execute(stmt)).scalars().all()

    matched: list[SourceExcerpt] = []
    query_terms = {t.lower() for t in query.split() if len(t) > 2}

    for doc in docs:
        chunk_row = (
            await db.execute(select(Chunk).where(Chunk.document_id == doc.id).limit(1))
        ).scalar_one_or_none()
        excerpt = chunk_row.text if chunk_row else doc.title
        haystack = f"{doc.title} {excerpt}".lower()
        if not query_terms or any(term in haystack for term in query_terms):
            matched.append(
                SourceExcerpt(
                    id=doc.id,
                    url=doc.url,
                    title=doc.title,
                    published_at=doc.published_at.isoformat() if doc.published_at else None,
                    excerpt=excerpt[:500],
                )
            )
        if len(matched) >= limit:
            return matched

    candidates = await search_hn_algolia(query, limit=3)
    if len(candidates) < 2:
        for feed in ALLOWLISTED_FEEDS[:2]:
            candidates.extend(await fetch_rss_entries(feed["url"], limit=3))

    for item in candidates:
        if len(matched) >= limit:
            break
        url = item["url"]
        existing = (await db.execute(select(Document).where(Document.url == url))).scalar_one_or_none()
        if existing:
            continue

        body = item.get("summary", "")
        if len(body) < 120:
            try:
                raw_html = await safe_fetch_text(url)
                body = extract_clean_article(raw_html, url)
            except Exception:
                body = item.get("summary") or item["title"]

        if not body:
            continue
        c_hash = content_hash(body)
        dup_hash = (await db.execute(select(Document).where(Document.content_hash == c_hash))).scalar_one_or_none()
        if dup_hash:
            continue

        doc = Document(
            url=url,
            title=item["title"][:250],
            source="Web Reference",
            content_hash=c_hash,
        )
        db.add(doc)
        await db.flush()

        chunks = chunk_text(body)
        for ch in chunks:
            db.add(Chunk(document_id=doc.id, text=ch, embedding=lightweight_embed(ch)))

        matched.append(
            SourceExcerpt(
                id=doc.id,
                url=doc.url,
                title=doc.title,
                published_at=None,
                excerpt=(chunks[0] if chunks else body)[:500],
            )
        )

    await db.commit()
    return matched[:limit]
