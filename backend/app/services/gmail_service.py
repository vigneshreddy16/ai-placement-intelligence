import base64
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_signed_state, decode_token, decrypt_secret, encrypt_secret
from app.models.integration import Integration
from app.models.user import User

logger = logging.getLogger(__name__)

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GMAIL_MESSAGES_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
GMAIL_PROFILE_URL = "https://gmail.googleapis.com/gmail/v1/users/me/profile"
GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"


def build_gmail_auth_url(user: User) -> str:
    state = create_signed_state({"user_id": user.id, "provider": "gmail"})
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": GMAIL_SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def complete_gmail_oauth_callback(db: Session, code: str, state: str) -> Integration:
    payload = decode_token(state)
    if payload.get("type") != "oauth_state" or payload.get("provider") != "gmail":
        raise ValueError("Invalid OAuth state")
    user_id = payload.get("user_id")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError("User not found for OAuth state")

    with httpx.Client(timeout=15.0) as client:
        token_resp = client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
        token_resp.raise_for_status()
        tokens = token_resp.json()

        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        expires_in = int(tokens.get("expires_in", 3600))

        email_address = user.email
        prof_resp = client.get(
            GMAIL_PROFILE_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if prof_resp.status_code == 200:
            email_address = prof_resp.json().get("emailAddress", email_address)

    integration = (
        db.query(Integration)
        .filter(Integration.user_id == user.id, Integration.provider == "gmail")
        .first()
    )
    if not integration:
        integration = Integration(user_id=user.id, provider="gmail")
        db.add(integration)

    integration.is_connected = True
    integration.external_id = email_address
    integration.external_username = email_address
    integration.encrypted_access_token = encrypt_secret(access_token)
    if refresh_token:
        integration.encrypted_refresh_token = encrypt_secret(refresh_token)
    integration.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    integration.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(integration)
    return integration


def _refresh_access_token_if_needed(db: Session, integration: Integration) -> Optional[str]:
    access_token = decrypt_secret(integration.encrypted_access_token)
    exp = integration.token_expires_at
    if exp and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    if access_token and exp and exp > datetime.now(timezone.utc) + timedelta(minutes=2):
        return access_token

    refresh_token = decrypt_secret(integration.encrypted_refresh_token)
    if not refresh_token or not settings.has_google_oauth:
        return access_token

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            new_access = data.get("access_token")
            if new_access:
                integration.encrypted_access_token = encrypt_secret(new_access)
                integration.token_expires_at = datetime.now(timezone.utc) + timedelta(
                    seconds=int(data.get("expires_in", 3600))
                )
                db.commit()
                return new_access
    except Exception as exc:
        logger.warning("Failed to refresh Gmail access token: %s", exc)
    return access_token


def _decode_gmail_body(payload: Dict[str, Any]) -> str:
    body_data = (payload.get("body") or {}).get("data")
    mime_type = (payload.get("mimeType") or "").lower()
    if body_data:
        padded = body_data + "=" * (-len(body_data) % 4)
        try:
            decoded = base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8", errors="ignore")
            if "html" in mime_type or "<html" in decoded.lower() or "<body" in decoded.lower():
                soup = BeautifulSoup(decoded, "html.parser")
                for tag in soup(["script", "style", "noscript"]):
                    tag.decompose()
                return soup.get_text(separator="\n", strip=True)
            return decoded
        except Exception:
            pass
    parts: List[str] = []
    for part in payload.get("parts") or []:
        mime = part.get("mimeType", "")
        if mime in {"text/plain", "text/html"} or part.get("parts"):
            decoded = _decode_gmail_body(part)
            if decoded:
                parts.append(decoded)
    return "\n".join(parts)


def sync_gmail_placement_emails(db: Session, user: User) -> Dict[str, Any]:
    """
    Fetch recent placement/internship emails from connected Gmail account and ingest them.
    If Gmail OAuth is not configured on the server, returns an explicit error or demo-labeled sample sync if requested.
    """
    integration = (
        db.query(Integration)
        .filter(Integration.user_id == user.id, Integration.provider == "gmail", Integration.is_connected.is_(True))
        .first()
    )
    if not integration:
        return {"synced": 0, "mode": "not_connected", "detail": "Gmail integration is not connected."}

    access_token = _refresh_access_token_if_needed(db, integration)
    if not access_token:
        return {"synced": 0, "mode": "token_missing", "detail": "No valid Gmail access token available."}

    from app.services.ingestion import ingest_submission

    query = "(placement OR internship OR recruitment OR hiring OR campus drive OR apply before)"
    ingested_ids: List[str] = []
    with httpx.Client(timeout=20.0) as client:
        list_resp = client.get(
            GMAIL_MESSAGES_URL,
            params={"q": query, "maxResults": 10},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        list_resp.raise_for_status()
        messages = list_resp.json().get("messages") or []

        for msg_ref in messages:
            msg_id = msg_ref.get("id")
            if not msg_id:
                continue
            detail_resp = client.get(
                f"{GMAIL_MESSAGES_URL}/{msg_id}",
                params={"format": "full"},
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if detail_resp.status_code != 200:
                continue
            msg_data = detail_resp.json()
            headers = {h["name"].lower(): h["value"] for h in (msg_data.get("payload") or {}).get("headers") or []}
            subject = headers.get("subject", "Placement Email")
            sender = headers.get("from", "Gmail")
            body = _decode_gmail_body(msg_data.get("payload") or {}) or msg_data.get("snippet", "")
            full_text = f"Subject: {subject}\nFrom: {sender}\n\n{body}".strip()
            if len(full_text) < 25:
                continue
            res = ingest_submission(
                db=db,
                user=user,
                source_type="gmail",
                raw_text=full_text,
                source_url=None,
                source_label=f"Gmail: {subject[:80]}",
                source_identifier=f"gmail:{msg_id}",
            )
            ingested_ids.append(res["opportunity"].id)

    integration.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    return {"synced": len(ingested_ids), "mode": "gmail_live", "opportunity_ids": ingested_ids}
