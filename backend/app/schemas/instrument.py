from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class InstrumentResponse(OrmBase):
    id: str
    issuer_id: str | None = None
    type_id: int
    type_name: str | None = None
    figi: str | None = None
    isin: str | None = None
    tinvest_uid: str | None = None
    name: str
    currency: str
    lot_size: int
    exchange: str | None = None
    class_code: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class EquityDetail(OrmBase):
    instrument_id: str
    ticker: str
    lot: int
    dividend_policy: str | None = None
    pe_ratio: Decimal | None = None
    pb_ratio: Decimal | None = None
    ps_ratio: Decimal | None = None
    ev_ebitda: Decimal | None = None
    beta: Decimal | None = None
    market_cap: Decimal | None = None


class BondDetail(OrmBase):
    instrument_id: str
    bond_security_type_id: int
    coupon_type_id: int | None = None
    face_value: Decimal | None = None
    maturity_date: date | None = None
    has_amortization: bool
    coupon_rate: Decimal | None = None
    coupon_frequency: int | None = None
    duration_years: Decimal | None = None
    ytm: Decimal | None = None
    accrued_interest: Decimal | None = None


class InstrumentFullResponse(InstrumentResponse):
    equity: EquityDetail | None = None
    bond: BondDetail | None = None


class CandleResponse(BaseModel):
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    time: datetime


class DividendResponse(OrmBase):
    id: str
    amount: Decimal
    currency: str
    payment_date: date
    record_date: date | None = None
    dividend_type: str | None = None


class CouponResponse(OrmBase):
    id: str
    payment_date: date
    amount: Decimal | None = None
    rate: Decimal | None = None


class InstrumentSearchRequest(BaseModel):
    query: str
