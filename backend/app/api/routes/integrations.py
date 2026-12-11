from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.deps import build_opportunity_response, get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.integration import Integration
from app.models.user import User
from app.schemas.integration import IntegrationStatusResponse, TelegramSimulatedForwardRequest
from app.schemas.opportunity import SubmissionResultResponse
from app.services.gmail_service import (
    build_gmail_auth_url,
    complete_gmail_oauth_callback,
    sync_gmail_placement_emails,
)
from app.services.ingestion import ingest_submission
from app.services.telegram_service import generate_telegram_link_code, handle_telegram_update

router = APIRouter(prefix="/integrations", tags=["Integrations"])


def _to_status_response(provider: str, integ: Optional[Integration]) -> IntegrationStatusResponse:
    configured = settings.has_telegram_bot if provider == "telegram" else settings.has_google_oauth
    if not integ:
        return IntegrationStatusResponse(
            provider=provider,
            is_connected=False,
            configured_on_server=configured,
            bot_username=settings.TELEGRAM_BOT_USERNAME or None if provider == "telegram" else None,
        )
    return IntegrationStatusResponse(
        provider=provider,
        is_connected=integ.is_connected,
        external_id=integ.external_id,
        external_username=integ.external_username,
        link_code=integ.link_code,
        link_code_expires_at=integ.link_code_expires_at,
        last_synced_at=integ.last_synced_at,
        configured_on_server=configured,
        bot_username=settings.TELEGRAM_BOT_USERNAME or None if provider == "telegram" else None,
        metadata_json=integ.metadata_json or {},
    )


@router.get("", response_model=List[IntegrationStatusResponse])
def list_integrations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Integration).filter(Integration.user_id == current_user.id).all()
    by_provider = {r.provider: r for r in rows}
    return [
        _to_status_response("telegram", by_provider.get("telegram")),
        _to_status_response("gmail", by_provider.get("gmail")),
    ]


@router.post("/telegram/link-code", response_model=IntegrationStatusResponse)
def create_telegram_link_code(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    integ = generate_telegram_link_code(db, current_user)
    return _to_status_response("telegram", integ)


@router.post("/telegram/webhook")
def telegram_webhook(
    update: Dict[str, Any],
    x_telegram_bot_api_secret_token: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    if settings.TELEGRAM_WEBHOOK_SECRET and x_telegram_bot_api_secret_token != settings.TELEGRAM_WEBHOOK_SECRET:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid Telegram webhook secret")
    return handle_telegram_update(db, update)


@router.post("/telegram/simulate-forward", response_model=SubmissionResultResponse)
def simulate_telegram_forward(
    payload: TelegramSimulatedForwardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ingest a forwarded message via the Telegram ingestion path for testing/demo without a live bot."""
    res = ingest_submission(
        db=db,
        user=current_user,
        source_type="telegram",
        raw_text=payload.text,
        source_label=payload.forwarded_from or "Telegram Forward",
        is_private=True,
    )
    opp_resp = build_opportunity_response(db, res["opportunity"], current_user, include_sources=True)
    return SubmissionResultResponse(
        opportunity=opp_resp,
        deduplicated=res["deduplicated"],
        matched_existing_id=res["matched_existing_id"],
        deadline_conflict_detected=res["deadline_conflict"],
        extraction_mode=res["extraction_mode"],
        message="Forwarded Telegram message processed.",
    )


@router.delete("/telegram", status_code=status.HTTP_200_OK)
def disconnect_telegram(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    integ = (
        db.query(Integration)
        .filter(Integration.user_id == current_user.id, Integration.provider == "telegram")
        .first()
    )
    if integ:
        integ.is_connected = False
        integ.external_id = None
        integ.external_username = None
        integ.link_code = None
        db.commit()
    return {"disconnected": True}


@router.get("/gmail/connect")
def connect_gmail(current_user: User = Depends(get_current_user)):
    if not settings.has_google_oauth:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gmail OAuth is not configured on the server (set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env).",
        )
    return {"auth_url": build_gmail_auth_url(current_user)}


@router.get("/gmail/callback")
def gmail_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
):
    try:
        complete_gmail_oauth_callback(db, code=code, state=state)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Gmail OAuth callback failed: {exc}") from exc
    return RedirectResponse(url=f"{settings.FRONTEND_URL}/settings?gmail=connected")


@router.post("/gmail/sync")
def trigger_gmail_sync(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = sync_gmail_placement_emails(db, current_user)
    if res.get("mode") == "not_connected":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=res["detail"])
    return res


@router.post("/gmail/simulate-sync", response_model=SubmissionResultResponse)
def simulate_gmail_sync(
    payload: TelegramSimulatedForwardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Simulate ingesting a placement email when Google OAuth credentials are unavailable locally."""
    res = ingest_submission(
        db=db,
        user=current_user,
        source_type="gmail",
        raw_text=payload.text,
        source_label=payload.forwarded_from or "Demo Gmail Placement Alert",
        is_private=True,
    )
    opp_resp = build_opportunity_response(db, res["opportunity"], current_user, include_sources=True)
    return SubmissionResultResponse(
        opportunity=opp_resp,
        deduplicated=res["deduplicated"],
        matched_existing_id=res["matched_existing_id"],
        deadline_conflict_detected=res["deadline_conflict"],
        extraction_mode=res["extraction_mode"],
        message="Placement email processed via Gmail ingestion pipeline.",
    )


@router.delete("/gmail", status_code=status.HTTP_200_OK)
def disconnect_gmail(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    integ = (
        db.query(Integration)
        .filter(Integration.user_id == current_user.id, Integration.provider == "gmail")
        .first()
    )
    if integ:
        integ.is_connected = False
        integ.encrypted_access_token = None
        integ.encrypted_refresh_token = None
        db.commit()
    return {"disconnected": True}
