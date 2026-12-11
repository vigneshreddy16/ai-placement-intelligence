from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "claude_configured": settings.has_anthropic_key,
        "telegram_configured": settings.has_telegram_bot,
        "gmail_oauth_configured": settings.has_google_oauth,
    }
