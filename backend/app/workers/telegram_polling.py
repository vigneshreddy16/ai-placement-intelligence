"""
Standalone long-polling runner for the Telegram Bot API.
Useful in local development when a public HTTPS webhook URL is unavailable.

Usage:
    python -m app.workers.telegram_polling
"""
import logging
import time

import httpx

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.telegram_service import handle_telegram_update

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger(__name__)


def run_polling() -> None:
    if not settings.has_telegram_bot:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured in .env")

    base_url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"
    offset = 0
    logger.info("Starting Telegram Bot long-polling...")

    while True:
        try:
            with httpx.Client(timeout=35.0) as client:
                resp = client.get(
                    f"{base_url}/getUpdates",
                    params={"offset": offset, "timeout": 30},
                )
                resp.raise_for_status()
                updates = resp.json().get("result") or []

            for upd in updates:
                offset = max(offset, int(upd["update_id"]) + 1)
                db = SessionLocal()
                try:
                    handle_telegram_update(db, upd)
                finally:
                    db.close()
        except KeyboardInterrupt:
            logger.info("Stopping Telegram polling.")
            break
        except Exception as exc:
            logger.warning("Telegram polling error: %s", exc)
            time.sleep(5)


if __name__ == "__main__":
    run_polling()
