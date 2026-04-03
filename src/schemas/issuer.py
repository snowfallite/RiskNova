from pydantic import BaseModel
from typing import Optional
from src.schemas.instrument import InstrumentResponse


class IssuerBase(BaseModel):
    name: str
    sector: Optional[str] = None
    country: Optional[str] = None
    description: Optional[str] = None


class IssuerCreate(IssuerBase):
    pass


class IssuerUpdate(BaseModel):
    name: Optional[str] = None
    sector: Optional[str] = None
    country: Optional[str] = None
    description: Optional[str] = None


class IssuerResponse(IssuerBase):
    id: int
    instrument_count: int = 0
    model_config = {"from_attributes": True}


class IssuerDetailResponse(IssuerResponse):
    instruments: list[InstrumentResponse] = []
