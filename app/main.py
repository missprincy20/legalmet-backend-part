
from fastapi import FastAPI

from app.core.config import settings
from app.api.v1.api import api_router


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Legal Metrology Inspection and Compliance Platform",
    version="1.0.0",
    debug=settings.DEBUG
)


app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX
)


@app.get("/")
def root():
    return {
        "message": "Welcome to LegalMet AI API",
        "status": "running"
    }
