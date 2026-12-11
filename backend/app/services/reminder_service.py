import logging
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.integration import Integration
from app.models.notification import Notification, Reminder
from app.models.opportunity import Opportunity
from app.models.profile import StudentProfile
from app.models.user import User

logger = logging.getLogger(__name__)


def ensure_default_reminders_for_user(db: Session, user: User, opportunity: Opportunity) -> int:
    """Create 48h and 6h deadline reminders for a user if deadline is in the future and prefs allow."""
    if not opportunity.application_deadline or opportunity.is_archived:
        return 0

    deadline = opportunity.application_deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if deadline <= now:
        return 0

    profile: Optional[StudentProfile] = user.profile
    created = 0
    windows = []
    if not profile or profile.remind_48h:
        windows.append(("48h", deadline - timedelta(hours=48)))
    if not profile or profile.remind_6h:
        windows.append(("6h", deadline - timedelta(hours=6)))

    for reminder_type, trigger_at in windows:
        if trigger_at <= now:
            continue
        dedup_key = f"{user.id}:{opportunity.id}:{reminder_type}:{int(deadline.timestamp())}"
        exists = db.query(Reminder).filter(Reminder.dedup_key == dedup_key).first()
        if exists:
            continue
        db.add(
            Reminder(
                user_id=user.id,
                opportunity_id=opportunity.id,
                reminder_type=reminder_type,
                trigger_at=trigger_at,
                status="pending",
                dedup_key=dedup_key,
            )
        )
        db.flush()
        created += 1
    return created


def create_custom_reminder(
    db: Session,
    user: User,
    opportunity: Opportunity,
    trigger_at: datetime,
    custom_note: Optional[str] = None,
) -> Reminder:
    if trigger_at.tzinfo is None:
        trigger_at = trigger_at.replace(tzinfo=timezone.utc)
    dedup_key = f"{user.id}:{opportunity.id}:custom:{int(trigger_at.timestamp())}"
    existing = db.query(Reminder).filter(Reminder.dedup_key == dedup_key).first()
    if existing:
        return existing

    reminder = Reminder(
        user_id=user.id,
        opportunity_id=opportunity.id,
        reminder_type="custom",
        trigger_at=trigger_at,
        status="pending",
        custom_note=custom_note,
        dedup_key=dedup_key,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


def _send_email_smtp(to_email: str, subject: str, body: str) -> bool:
    if not settings.SMTP_HOST:
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("SMTP email dispatch failed for %s: %s", to_email, exc)
        return False


def dispatch_notification_channels(
    db: Session,
    user: User,
    title: str,
    message: str,
    opportunity_id: Optional[str] = None,
    category: str = "deadline_reminder",
    dedup_prefix: Optional[str] = None,
) -> None:
    """Create in-app notification and optionally dispatch to Telegram / Email respecting user preferences."""
    profile = user.profile
    allow_web = profile.notify_web if profile else True
    allow_telegram = profile.notify_telegram if profile else True
    allow_email = profile.notify_email if profile else True

    if allow_web:
        web_key = f"{dedup_prefix}:web" if dedup_prefix else None
        if not web_key or not db.query(Notification).filter(Notification.dedup_key == web_key).first():
            db.add(
                Notification(
                    user_id=user.id,
                    opportunity_id=opportunity_id,
                    title=title,
                    message=message,
                    channel="web",
                    category=category,
                    delivery_status="delivered",
                    dedup_key=web_key,
                )
            )

    if allow_telegram:
        tg = (
            db.query(Integration)
            .filter(Integration.user_id == user.id, Integration.provider == "telegram", Integration.is_connected.is_(True))
            .first()
        )
        if tg and tg.external_id:
            from app.services.telegram_service import send_telegram_message

            sent = send_telegram_message(tg.external_id, f"*{title}*\n{message}")
            tg_key = f"{dedup_prefix}:telegram" if dedup_prefix else None
            if not tg_key or not db.query(Notification).filter(Notification.dedup_key == tg_key).first():
                db.add(
                    Notification(
                        user_id=user.id,
                        opportunity_id=opportunity_id,
                        title=title,
                        message=message,
                        channel="telegram",
                        category=category,
                        delivery_status="delivered" if sent else "queued_demo",
                        dedup_key=tg_key,
                    )
                )

    if allow_email and settings.SMTP_HOST:
        sent = _send_email_smtp(user.email, title, message)
        email_key = f"{dedup_prefix}:email" if dedup_prefix else None
        if not email_key or not db.query(Notification).filter(Notification.dedup_key == email_key).first():
            db.add(
                Notification(
                    user_id=user.id,
                    opportunity_id=opportunity_id,
                    title=title,
                    message=message,
                    channel="email",
                    category=category,
                    delivery_status="delivered" if sent else "failed",
                    dedup_key=email_key,
                )
            )


def process_due_reminders(db: Session, now: Optional[datetime] = None) -> int:
    """Find all pending reminders due up to `now`, dispatch notifications once, and mark sent."""
    current = now or datetime.now(timezone.utc)
    due = (
        db.query(Reminder)
        .filter(Reminder.status == "pending", Reminder.trigger_at <= current)
        .all()
    )
    dispatched = 0
    for rem in due:
        opp = db.query(Opportunity).filter(Opportunity.id == rem.opportunity_id).first()
        user = db.query(User).filter(User.id == rem.user_id).first()
        if not opp or not user or opp.is_archived:
            rem.status = "cancelled"
            continue

        deadline_str = (
            opp.application_deadline.strftime("%d %b %Y %H:%M UTC")
            if opp.application_deadline
            else "Upcoming"
        )
        label = "48 hours" if rem.reminder_type == "48h" else ("6 hours" if rem.reminder_type == "6h" else "Custom")
        title = f"Deadline Reminder ({label}): {opp.company_name} — {opp.job_role}"
        note_part = f"\nNote: {rem.custom_note}" if rem.custom_note else ""
        link_part = f"\nApply: {opp.application_link}" if opp.application_link else ""
        msg = f"Application closes on {deadline_str}.{note_part}{link_part}"

        dispatch_notification_channels(
            db=db,
            user=user,
            title=title,
            message=msg,
            opportunity_id=opp.id,
            category="deadline_reminder",
            dedup_prefix=f"rem:{rem.id}",
        )
        rem.status = "sent"
        rem.sent_at = current
        dispatched += 1

    db.commit()
    return dispatched
