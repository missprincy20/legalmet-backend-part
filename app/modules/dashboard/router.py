
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import require_roles
from app.models.user import User

from app.modules.dashboard.schemas import DashboardStatsResponse
from app.modules.dashboard.service import get_dashboard_stats


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get(
    "/stats",
    response_model=DashboardStatsResponse
)
def dashboard_stats(
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):

    try:
        return get_dashboard_stats(db, current_user)

    except ValueError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error)
        )
