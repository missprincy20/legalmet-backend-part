
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: str | None = None
    designation: str | None = None
    department: str | None = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    roles: list[str]


class UserListResponse(BaseModel):
    total: int
    users: list[AdminUserResponse]


class UserStatusUpdate(BaseModel):
    is_active: bool


class UserRolesUpdate(BaseModel):
    roles: list[str] = Field(min_length=1)
