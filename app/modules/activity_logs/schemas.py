
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    action: str
    entity_type: str | None
    entity_id: str | None
    description: str | None
    details: dict[str, Any] | None
    ip_address: str | None
    created_at: datetime


class ActivityLogListResponse(BaseModel):
    total: int
    logs: list[ActivityLogResponse]
