
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class InspectionCreate(BaseModel):
    location: str | None = Field(default=None, max_length=255)
    remarks: str | None = None


class InspectionUpdate(BaseModel):
    location: str | None = Field(default=None, max_length=255)
    remarks: str | None = None
    status: str | None = Field(
        default=None,
        pattern="^(pending|in_progress|completed|rejected)$"
    )


class InspectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inspection_number: str | None
    officer_id: int
    location: str | None
    remarks: str | None
    status: str
    compliance_status: str | None
    compliance_score: float | None
    created_at: datetime
    updated_at: datetime


class InspectionListResponse(BaseModel):
    total: int
    inspections: list[InspectionResponse]
