import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, applications, auth, health, integrations, opportunities, profile, reminders
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.rate_limit import rate_limit_dependency
import app.models  # noqa: F401
from app.services.demo_seed import seed_demo_data_if_empty
from app.services.reminder_service import process_due_reminders

logger = logging.getLogger(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


async def _reminder_background_loop() -> None:
    while True:
        try:
            db = SessionLocal()
            try:
                count = process_due_reminders(db)
                if count:
                    logger.info("In-app scheduler dispatched %s due reminder(s)", count)
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.warning("In-app reminder loop error: %s", exc)
        await asyncio.sleep(300)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.DEMO_SEED_ON_STARTUP:
        db = SessionLocal()
        try:
            seed_demo_data_if_empty(db)
        finally:
            db.close()
    bg_task = None
    if settings.ENABLE_IN_APP_REMINDER_LOOP:
        bg_task = asyncio.create_task(_reminder_background_loop())
    try:
        yield
    finally:
        if bg_task:
            bg_task.cancel()
            try:
                await bg_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Placement Intelligence — Forward-and-Forget placement extraction, eligibility, deduplication, and deadline reminders.",
    lifespan=lifespan,
    dependencies=[Depends(rate_limit_dependency)],
)

cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=(cors_origins != ["*"]),
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api"
app.include_router(health.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(profile.router, prefix=API_PREFIX)
app.include_router(opportunities.router, prefix=API_PREFIX)
app.include_router(applications.router, prefix=API_PREFIX)
app.include_router(reminders.router, prefix=API_PREFIX)
app.include_router(integrations.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
