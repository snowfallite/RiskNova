from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class PortfolioBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    risk_profile: str = Field(
        default="moderate", pattern="^(conservative|moderate|aggressive)$"
    )
    currency: str = Field(default="RUB", max_length=10)
    description: Optional[str] = None


class PortfolioCreate(PortfolioBase):
    client_id: int


class PortfolioUpdate(BaseModel):
    name: Optional[str] = None
    risk_profile: Optional[str] = Field(
        default=None, pattern="^(conservative|moderate|aggressive)$"
    )
    description: Optional[str] = None


class PortfolioResponse(PortfolioBase):
    id: int
    client_id: int
    created_date: datetime
    updated_date: datetime

    model_config = {"from_attributes": True}


class PositionBase(BaseModel):
    instrument_uid: str = Field(..., min_length=1)
    quantity: int = Field(..., gt=0)
    avg_cost: float = Field(..., gt=0)


class PositionCreate(PositionBase):
    pass


class PositionUpdate(BaseModel):
    quantity: Optional[int] = Field(default=None, gt=0)
    avg_cost: Optional[float] = Field(default=None, gt=0)


class PositionResponse(PositionBase):
    id: int
    portfolio_id: int
    last_updated: datetime

    model_config = {"from_attributes": True}
