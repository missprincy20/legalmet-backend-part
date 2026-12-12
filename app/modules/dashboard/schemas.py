
from pydantic import BaseModel


class DashboardStatsResponse(BaseModel):
    role: str

    total_users: int
    total_inspections: int
    pending_inspections: int
    completed_inspections: int
    rejected_inspections: int
    total_products: int
