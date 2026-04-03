from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class InstrumentBase(BaseModel):
    uid: str
    figi: Optional[str] = None
    isin: Optional[str] = None
    ticker: Optional[str] = None
    name: Optional[str] = None
    instrument_type: Optional[str] = None
    currency: Optional[str] = None
    lot_size: Optional[int] = None
    sector: Optional[str] = None


class InstrumentCreate(InstrumentBase):
    pass


class InstrumentResponse(InstrumentBase):
    id: int = 0
    created_date: Optional[datetime] = None

    model_config = {"from_attributes": True}


class InstrumentSearchResult(BaseModel):
    uid: str
    figi: str = ""
    ticker: str = ""
    isin: str = ""
    name: str = ""
    instrument_type: str = ""
    api_trade_available: bool = True


class InstrumentSearchResponse(BaseModel):
    items: list[InstrumentSearchResult]
    total: int
    cached: bool = False


class FundamentalsResponse(BaseModel):
    uid: str
    asset_uid: Optional[str] = None
    currency: Optional[str] = None
    market_capitalization: Optional[float] = None
    price_to_sales_ttm: Optional[float] = None
    dividend_yield_daily_ttm: Optional[float] = None
    dividend_rate_ttm: Optional[float] = None
    beta: Optional[float] = None
    high_price_last_52_weeks: Optional[float] = None
    low_price_last_52_weeks: Optional[float] = None
    free_float: Optional[float] = None
    average_daily_volume_last_10_days: Optional[float] = None
    cached: bool = False
    updated_at: Optional[datetime] = None


class PriceResponse(BaseModel):
    uid: str
    figi: str = ""
    price: float
    currency: str = "RUB"
    change_percent: Optional[float] = None
    cached: bool = False
    updated_at: Optional[datetime] = None


class CandleItem(BaseModel):
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    is_complete: bool = True


class CandlesResponse(BaseModel):
    uid: str
    interval: str
    candles: list[CandleItem]


class LogoResponse(BaseModel):
    uid: str
    url: Optional[str] = None


# ── Bond details ────────────────────────────────────────────────────────────

class CouponItem(BaseModel):
    coupon_number: int
    coupon_date: datetime
    pay_one_bond: float
    coupon_type: str
    is_paid: bool


class BondDetailsResponse(BaseModel):
    uid: str
    nominal: float
    aci: float                          # НКД в рублях
    aci_percent: float                  # НКД в % от номинала
    amortization: bool
    coupon_qty_per_year: int
    coupon_rate: float                  # Ставка купона, % годовых
    pay_one_bond: float                 # Сумма одного купона, руб.
    current_yield: Optional[float] = None   # Текущая доходность, %
    simple_ytm: Optional[float] = None     # Простая доходность к погашению, %
    maturity_date: Optional[datetime] = None
    coupon_type: str
    floating_coupon: bool
    paid_coupons_count: int
    total_coupons: int
    coupons: list[CouponItem]
    cached: bool = False


# ── Dividends ───────────────────────────────────────────────────────────────

class DividendItem(BaseModel):
    record_date: Optional[datetime] = None
    payment_date: Optional[datetime] = None
    declared_date: Optional[datetime] = None
    last_buy_date: Optional[datetime] = None
    dividend_net: float
    yield_value: float


class DividendsResponse(BaseModel):
    uid: str
    dividends: list[DividendItem]
    cached: bool = False
