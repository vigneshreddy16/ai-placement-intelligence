from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict


class IntegrationStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    is_connected: bool
    external_id: Optional[str] = None
    external_username: Optional[str] = None
    link_code: Optional[str] = None
    link_code_expires_at: Optional[datetime] = None
    last_synced_at: Optional[datetime] = None
    configured_on_server: bool = False
    bot_username: Optional[str] = None
    metadata_json: Dict[str, Any] = {}


class TelegramSimulatedForwardRequest(BaseModel):
    text: str
    forwarded_from: Optional[str] = "Placement WhatsApp Group"
