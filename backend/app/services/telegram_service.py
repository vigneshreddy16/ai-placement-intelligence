import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.integration import Integration
from app.models.user import User

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id: str, text: str) -> bool:
    """Send a message via Telegram Bot API if TELEGRAM_BOT_TOKEN is configured."""
    if not settings.has_telegram_bot:
        logger.info("TELEGRAM_BOT_TOKEN not configured; skipping live Telegram send to %s", chat_id)
        return False
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                url,
                json={
                    "chat_id": chat_id,
                    "text": text,
                    "parse_mode": "Markdown",
                    "disable_web_page_preview": True,
                },
            )
            return resp.status_code == 200
    except Exception as exc:
        logger.warning("Failed to send Telegram message: %s", exc)
        return False


def generate_telegram_link_code(db: Session, user: User) -> Integration:
    integration = (
        db.query(Integration)
        .filter(Integration.user_id == user.id, Integration.provider == "telegram")
        .first()
    )
    if not integration:
        integration = Integration(user_id=user.id, provider="telegram", is_connected=False)
        db.add(integration)

    code = f"LINK-{secrets.token_hex(4).upper()}"
    integration.link_code = code
    integration.link_code_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    db.commit()
    db.refresh(integration)
    return integration


def handle_telegram_update(db: Session, update: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process an incoming Telegram Bot webhook update:
    - `/start LINK-XXXX` links the Telegram chat_id to the student's account.
    - Forwarded or direct placement messages are ingested through the AI pipeline.
    """
    message = update.get("message") or update.get("edited_message")
    if not message:
        return {"status": "ignored", "reason": "No message payload"}

    chat = message.get("chat") or {}
    chat_id = str(chat.get("id", ""))
    username = (message.get("from") or {}).get("username") or chat.get("username")
    text = (message.get("text") or message.get("caption") or "").strip()

    if not chat_id or not text:
        return {"status": "ignored", "reason": "Empty chat_id or text"}

    # Handle /start <link_code>
    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            send_telegram_message(
                chat_id,
                "Welcome to *AI Placement Intelligence*!\n"
                "Open Settings -> Integrations in the web app, generate a link code, and send:\n"
                "`/start LINK-XXXXXXXX`",
            )
            return {"status": "prompted_link_code"}

        code = parts[1].strip().upper()
        now = datetime.now(timezone.utc)
        integration = (
            db.query(Integration)
            .filter(Integration.provider == "telegram", Integration.link_code == code)
            .first()
        )
        if not integration:
            send_telegram_message(chat_id, "Invalid link code. Please generate a new code in the web app.")
            return {"status": "invalid_code"}

        exp = integration.link_code_expires_at
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp and exp < now:
            send_telegram_message(chat_id, "This link code has expired. Please generate a new one.")
            return {"status": "expired_code"}

        integration.is_connected = True
        integration.external_id = chat_id
        integration.external_username = f"@{username}" if username else chat_id
        integration.link_code = None
        integration.link_code_expires_at = None
        integration.last_synced_at = now
        db.commit()

        send_telegram_message(
            chat_id,
            "Your Telegram is now linked! Forward any placement message from WhatsApp or Telegram here, "
            "and I will extract details, check your eligibility, and schedule deadline reminders.",
        )
        return {"status": "linked", "user_id": integration.user_id}

    # Find linked user
    integration = (
        db.query(Integration)
        .filter(
            Integration.provider == "telegram",
            Integration.external_id == chat_id,
            Integration.is_connected.is_(True),
        )
        .first()
    )
    if not integration:
        send_telegram_message(
            chat_id,
            "Your Telegram account is not linked yet. Generate a code in the web app and send `/start LINK-XXXX`.",
        )
        return {"status": "unlinked"}

    user = db.query(User).filter(User.id == integration.user_id).first()
    if not user:
        return {"status": "user_not_found"}

    # Determine forward source label
    forward_chat = message.get("forward_from_chat") or {}
    forward_from = message.get("forward_from") or {}
    forward_origin = message.get("forward_origin") or {}
    source_label = (
        forward_chat.get("title")
        or message.get("forward_sender_name")
        or forward_from.get("first_name")
        or (forward_origin.get("chat") or {}).get("title")
        or "Telegram Forward"
    )

    from app.services.ingestion import ingest_submission

    result = ingest_submission(
        db=db,
        user=user,
        source_type="telegram",
        raw_text=text,
        source_url=None,
        source_label=source_label,
        source_identifier=f"tg:{chat_id}:{message.get('message_id', '')}",
    )
    integration.last_synced_at = datetime.now(timezone.utc)
    db.commit()

    opp = result["opportunity"]
    elig = result["eligibility"]
    dl_text = opp.application_deadline.strftime("%d %b %Y %H:%M UTC") if opp.application_deadline else "Not specified"
    reply = (
        f"*Saved:* {opp.company_name} — {opp.job_role}\n"
        f"*Eligibility:* {elig.status}\n"
        f"*Deadline:* {dl_text}\n"
        f"*Reason:* {elig.summary}"
    )
    if result["deduplicated"]:
        reply += "\n_Merged with an existing opportunity record._"
    if result["deadline_conflict"]:
        reply += "\n*Warning:* Conflicting deadline detected vs another source!"

    send_telegram_message(chat_id, reply)
    return {
        "status": "ingested",
        "opportunity_id": opp.id,
        "eligibility": elig.status,
        "deduplicated": result["deduplicated"],
    }
