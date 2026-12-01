from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers import (
    auth_router,
    care_router,
    dashboard_router,
    feeding_router,
    health_router,
    medication_router,
    pet_router,
    reference_router,
    reminder_router,
    vet_router,
)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.scheduler import start_scheduler, stop_scheduler
import app.models  # noqa: F401 - register all ORM models with Base.metadata
from app.services.pet_service import seed_reference_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("lilly.app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    start_scheduler()
    logger.info("Lilly Pet Tracker API started")
    try:
        yield
    finally:
        stop_scheduler()
        logger.info("Lilly Pet Tracker API stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Species-aware pet care tracker API for dogs and cats.",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/health", tags=["Observability"])
    def health_check() -> dict:
        return {
            "status": "ok",
            "app": settings.app_name,
            "version": settings.app_version,
        }

    api_prefix = "/api/v1"
    for router in (
        auth_router,
        reference_router,
        pet_router,
        feeding_router,
        medication_router,
        health_router,
        care_router,
        reminder_router,
        dashboard_router,
        vet_router,
    ):
        application.include_router(router, prefix=api_prefix)

    return application


app = create_app()
