
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import require_roles
from app.models.user import User

from app.modules.activity_logs.schemas import (
    ActivityLogResponse,
    ActivityLogListResponse
)

from app.modules.activity_logs.service import (
    get_all_activity_logs,
    get_activity_log_by_id
)


router = APIRouter(
    prefix="/activity-logs",
    tags=["Activity Logs"]
)


@router.get(
    "",
    response_model=ActivityLogListResponse
)
def list_activity_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    return get_all_activity_logs(
        db,
        current_user,
        skip,
        limit
    )


@router.get(
    "/{log_id}",
    response_model=ActivityLogResponse
)
def activity_log_details(
    log_id: int,
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    log = get_activity_log_by_id(
        db,
        current_user,
        log_id
    )

    if not log:
        raise HTTPException(
            status_code=404,
            detail="Activity log not found"
        )

    return log
