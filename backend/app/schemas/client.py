from datetime import date, datetime

from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class ClientCreate(BaseModel):
    first_name: str
    last_name: str
    middle_name: str | None = None
    email: str | None = None
    phone: str | None = None
    birth_date: date | None = None
    risk_profile_id: int | None = None
    notes: str | None = None


class ClientUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    email: str | None = None
    phone: str | None = None
    birth_date: date | None = None
    risk_profile_id: int | None = None
    notes: str | None = None


class ClientResponse(OrmBase):
    id: str
    first_name: str
    last_name: str
    middle_name: str | None = None
    email: str | None = None
    phone: str | None = None
    birth_date: date | None = None
    risk_profile_id: int | None = None
    risk_profile_name: str | None = None
    notes: str | None = None
    portfolio_count: int = 0
    created_at: datetime
    updated_at: datetime
