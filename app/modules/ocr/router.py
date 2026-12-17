
from fastapi import (
    APIRouter,
    Depends,
    File,
    Request,
    UploadFile,
    status
)

from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import require_roles
from app.models.user import User

from app.modules.ocr.schemas import ImageUploadResponse
from app.modules.ocr.service import upload_inspection_images


router = APIRouter(
    prefix="/inspections",
    tags=["OCR Image Processing"]
)


@router.post(
    "/{inspection_id}/images",
    response_model=ImageUploadResponse,
    status_code=status.HTTP_201_CREATED
)
def upload_images(
    inspection_id: int,
    request: Request,
    files: list[UploadFile] = File(...),
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    uploaded_images = upload_inspection_images(
        db=db,
        current_user=current_user,
        inspection_id=inspection_id,
        files=files,
        ip_address=(
            request.client.host
            if request.client
            else None
        )
    )

    return {
        "message": "Images uploaded successfully",
        "total_uploaded": len(uploaded_images),
        "images": uploaded_images
    }
