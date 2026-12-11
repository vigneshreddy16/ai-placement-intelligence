import logging

from app.core.database import SessionLocal
from app.models.integration import Integration
from app.models.user import User
from app.services.gmail_service import sync_gmail_placement_emails
from app.services.reminder_service import process_due_reminders
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.tasks.scan_and_dispatch_reminders_task")
def scan_and_dispatch_reminders_task() -> int:
    db = SessionLocal()
    try:
        count = process_due_reminders(db)
        logger.info("Processed %s due reminders", count)
        return count
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.sync_all_connected_gmails_task")
def sync_all_connected_gmails_task() -> int:
    db = SessionLocal()
    synced_users = 0
    try:
        integrations = (
            db.query(Integration)
            .filter(Integration.provider == "gmail", Integration.is_connected.is_(True))
            .all()
        )
        for integ in integrations:
            user = db.query(User).filter(User.id == integ.user_id, User.is_active.is_(True)).first()
            if not user:
                continue
            try:
                sync_gmail_placement_emails(db, user)
                synced_users += 1
            except Exception as exc:
                logger.warning("Gmail sync failed for user %s: %s", user.id, exc)
        return synced_users
    finally:
        db.close()
