
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class InspectionImageResponse(BaseModel):
    id: int
    inspection_id: int
    uploaded_by: int
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256: str | None = None
    image_role: str | None = None
    width_px: int | None = None
    height_px: int | None = None
    upload_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ImageUploadResponse(BaseModel):
    message: str
    total_uploaded: int
    images: list[InspectionImageResponse]
