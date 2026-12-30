"""Background job progress tracker with SSE event streaming."""

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_factory
from app.models.tables import Job


async def create_job(db: AsyncSession, user_id: str, job_type: str, initial_msg: str = "Shuru ho raha hai...") -> Job:
    """Create and persist a new background job."""
    job = Job(
        id=str(uuid.uuid4()),
        user_id=user_id,
        type=job_type,
        status="running",
        progress=initial_msg,
        percent=10,
    )
    db.add(job)
    await db.commit()
    return job


async def update_job(job_id: str, progress: str, percent: int, status: str = "running", result_json: dict | None = None, error: str | None = None) -> None:
    """Update job progress in the database."""
    async with async_session_factory() as db:
        job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
        if job is None:
            return
        job.progress = progress
        job.percent = percent
        job.status = status
        if result_json is not None:
            job.result_json = result_json
        if error is not None:
            job.error = error
        await db.commit()


async def stream_job_events(job_id: str, user_id: str) -> AsyncGenerator[str, None]:
    """Yield SSE events for a job until it completes or fails."""
    last_payload = ""
    for _ in range(60):
        async with async_session_factory() as db:
            job = (
                await db.execute(select(Job).where(Job.id == job_id, Job.user_id == user_id))
            ).scalar_one_or_none()
            if job is None:
                yield f"data: {json.dumps({'status': 'error', 'progress': 'Job not found'})}\n\n"
                return
            payload = json.dumps(
                {
                    "id": job.id,
                    "status": job.status,
                    "progress": job.progress,
                    "percent": job.percent,
                    "result": job.result_json,
                    "error": job.error,
                }
            )
            if payload != last_payload:
                yield f"data: {payload}\n\n"
                last_payload = payload
            if job.status in {"completed", "failed"}:
                return
        await asyncio.sleep(0.5)
