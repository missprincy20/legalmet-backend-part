
from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.auth.router import router as auth_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.users.router import router as users_router
from app.modules.inspections.router import router as inspections_router
from app.modules.activity_logs.router import router as activity_logs_router
from app.modules.ocr.router import router as ocr_router


api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(users_router)
api_router.include_router(inspections_router)
api_router.include_router(activity_logs_router)
api_router.include_router(ocr_router)
