from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class PortfolioCreate(BaseModel):
    client_id: str
    name: str
    description: str | None = None
    currency: str = "RUB"
    risk_profile_id: int | None = None


class PortfolioUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    currency: str | None = None
    risk_profile_id: int | None = None


class PortfolioResponse(OrmBase):
    id: str
    client_id: str
    name: str
    description: str | None = None
    currency: str
    risk_profile_id: int | None = None
    position_count: int = 0
    created_at: datetime
    updated_at: datetime


class PositionCreate(BaseModel):
    instrument_id: str
    quantity: Decimal
    avg_buy_price: Decimal
    currency: str = "RUB"


class PositionUpdate(BaseModel):
    quantity: Decimal | None = None
    avg_buy_price: Decimal | None = None
    currency: str | None = None


class PositionResponse(OrmBase):
    id: str
    portfolio_id: str
    instrument_id: str
    instrument_name: str | None = None
    instrument_ticker: str | None = None
    instrument_figi: str | None = None
    quantity: Decimal
    avg_buy_price: Decimal
    currency: str
    opened_at: datetime
    updated_at: datetime
