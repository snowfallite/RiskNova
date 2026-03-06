from datetime import datetime

from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class IssuerCreate(BaseModel):
    full_name: str
    short_name: str
    ticker: str | None = None
    isin: str | None = None
    sector_id: int | None = None
    country: str = "Россия"
    description: str | None = None
    website: str | None = None


class IssuerUpdate(BaseModel):
    full_name: str | None = None
    short_name: str | None = None
    ticker: str | None = None
    isin: str | None = None
    sector_id: int | None = None
    country: str | None = None
    description: str | None = None
    website: str | None = None


class IssuerResponse(OrmBase):
    id: str
    full_name: str
    short_name: str
    ticker: str | None = None
    isin: str | None = None
    sector_id: int | None = None
    sector_name: str | None = None
    country: str
    description: str | None = None
    website: str | None = None
    instrument_count: int = 0
    created_at: datetime
    updated_at: datetime
