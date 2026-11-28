import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.reminder_service import ReminderService

logger = logging.getLogger("lilly.scheduler")

_scheduler: BackgroundScheduler | None = None


def run_reminder_poll() -> None:
    db = SessionLocal()
    try:
        dispatched = ReminderService(db).evaluate_all_users()
        if dispatched:
            logger.info("Reminder poll dispatched %d reminder(s)", dispatched)
    except Exception:
        logger.exception("Error during scheduled reminder poll")
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.scheduler_enabled:
        return
    if _scheduler is not None and _scheduler.running:
        return
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        run_reminder_poll,
        trigger="interval",
        seconds=settings.reminder_poll_interval_seconds,
        id="lilly_reminder_poll",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Background reminder scheduler started (interval=%ss)", settings.reminder_poll_interval_seconds)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Background reminder scheduler stopped")
