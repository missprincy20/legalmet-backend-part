
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import require_roles
from app.models.user import User

from app.modules.inspections.schemas import (
    InspectionCreate,
    InspectionUpdate,
    InspectionResponse,
    InspectionListResponse
)

from app.modules.inspections.service import (
    create_inspection,
    get_all_inspections,
    get_inspection_by_id,
    update_inspection
)


router = APIRouter(
    prefix="/inspections",
    tags=["Inspections"]
)


@router.post(
    "",
    response_model=InspectionResponse,
    status_code=status.HTTP_201_CREATED
)

def create_new_inspection(
    data: InspectionCreate,
    request: Request,
    current_user: User = Depends(
        require_roles("admin", "officer")
    ),
    db: Session = Depends(get_db)
):
    return create_inspection(
        db,
        current_user,
        data,
        request.client.host if request.client else None
    )


@router.get(
    "",
    response_model=InspectionListResponse
)
def list_inspections(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    return get_all_inspections(
        db,
        current_user,
        skip,
        limit
    )


@router.get(
    "/{inspection_id}",
    response_model=InspectionResponse
)
def inspection_details(
    inspection_id: int,
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    inspection = get_inspection_by_id(
        db,
        current_user,
        inspection_id
    )

    if not inspection:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    return inspection


@router.patch(
    "/{inspection_id}",
    response_model=InspectionResponse
)
def edit_inspection(
    inspection_id: int,
    data: InspectionUpdate,
    request: Request,
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    inspection = get_inspection_by_id(
        db, current_user, inspection_id
    )

    if not inspection:
        raise HTTPException(404, "Inspection not found")

    return update_inspection(
        db,
        inspection,
        data,
        current_user,
        request.client.host if request.client else None
    )