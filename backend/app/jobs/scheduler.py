"""APScheduler setup for periodic News Radar updates."""

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.agents.news_radar import run_news_radar_cycle
from app.db.session import async_session_factory

scheduler = AsyncIOScheduler()


async def _scheduled_news_job() -> None:
    async with async_session_factory() as db:
        await run_news_radar_cycle(db)


def start_scheduler() -> None:
    """Start background scheduler if not already running."""
    if not scheduler.running:
        scheduler.add_job(_scheduled_news_job, "interval", hours=6, id="news_radar_job", replace_existing=True)
        scheduler.start()


def stop_scheduler() -> None:
    """Shut down background scheduler cleanly."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
