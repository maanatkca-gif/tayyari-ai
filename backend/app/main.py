"""FastAPI application entrypoint with lifespan initialization and CORS."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.db.session import async_session_factory, init_db
from app.jobs.scheduler import start_scheduler, stop_scheduler
from app.services.seed import seed_initial_data


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    async with async_session_factory() as db:
        await seed_initial_data(db)
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()


settings = get_settings()
app = FastAPI(
    title="Tayyari AI",
    description="Multi-agent study partner and adaptive quiz tutor",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
