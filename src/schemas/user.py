from pydantic import BaseModel, Field, EmailStr
from datetime import datetime
from typing import Optional


class EmployeeBase(BaseModel):
    login: str = Field(..., min_length=3, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=255)
    email: Optional[str] = None
    role: str = Field(default="analyst", pattern="^(admin|analyst)$")
    is_active: bool = True


class EmployeeCreate(EmployeeBase):
    password: str = Field(..., min_length=6)


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = Field(default=None, pattern="^(admin|analyst)$")
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6)


class EmployeeResponse(EmployeeBase):
    id: int
    created_date: datetime
    last_login: Optional[datetime] = None

    model_config = {"from_attributes": True}


class CurrentUserResponse(EmployeeResponse):
    pass
