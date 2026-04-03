from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone, timedelta
from typing import Optional

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.repositories.instrument import InstrumentRepository
from src.schemas.instrument import (
    InstrumentSearchResponse, InstrumentSearchResult,
    FundamentalsResponse, PriceResponse, InstrumentResponse,
    CandleItem, CandlesResponse, LogoResponse,
    BondDetailsResponse, CouponItem, DividendsResponse, DividendItem,
)
from src.api.deps import get_current_user, get_broker, get_cache
from src.services.broker_api_service import BrokerApiService
from src.services.cache_service import CacheService

_CANDLE_WINDOWS: dict[str, timedelta] = {
    "1m":    timedelta(hours=3),
    "5m":    timedelta(days=2),
    "15m":   timedelta(days=7),
    "1h":    timedelta(days=7),
    "1d":    timedelta(days=90),
    "1w":    timedelta(days=730),
    "month": timedelta(days=1825),
}

router = APIRouter(prefix="/instruments", tags=["Instruments"])


@router.get("", response_model=list[InstrumentResponse])
async def list_instruments(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """List financial instruments stored in the local database."""
    repo = InstrumentRepository(db)
    instruments = await repo.get_all(skip=skip, limit=limit)
    return [InstrumentResponse.model_validate(i) for i in instruments]


@router.get("/search", response_model=InstrumentSearchResponse)
async def search_instruments(
    q: str = Query(..., min_length=1, description="Ticker, ISIN or name"),
    only_tradeable: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    results = await broker.search_instruments(q, only_tradeable=only_tradeable)
    # Cache found instruments to DB
    repo = InstrumentRepository(db)
    for r in results:
        try:
            await repo.upsert({
                "uid": r["uid"],
                "figi": r.get("figi"),
                "isin": r.get("isin"),
                "ticker": r.get("ticker"),
                "name": r.get("name"),
                "instrument_type": r.get("instrument_type", ""),
            })
        except Exception:
            pass
    items = [InstrumentSearchResult(**r) for r in results]
    return InstrumentSearchResponse(items=items, total=len(items))


@router.get("/{uid}/fundamentals", response_model=FundamentalsResponse)
async def get_fundamentals(
    uid: str,
    force_refresh: bool = Query(default=False),
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    data = await broker.get_fundamentals(uid, force_refresh=force_refresh)
    if not data:
        raise NotFoundException(detail=f"Fundamentals not found for {uid}")
    updated_at = data.get("updated_at")
    if updated_at and isinstance(updated_at, str):
        from dateutil.parser import parse as parse_dt
        updated_at = parse_dt(updated_at)
    return FundamentalsResponse(**{k: v for k, v in data.items() if k != "updated_at"}, updated_at=updated_at)


@router.get("/{uid}/price", response_model=PriceResponse)
async def get_price(
    uid: str,
    force_refresh: bool = Query(default=False),
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    data = await broker.get_price(uid, force_refresh=force_refresh)
    return PriceResponse(**data)


@router.post("/{uid}/refresh", status_code=204)
async def refresh_instrument(
    uid: str,
    cache: CacheService = Depends(get_cache),
    _: Employee = Depends(get_current_user),
):
    """Invalidate all cache entries for this instrument."""
    await cache.delete_pattern(f"instrument:{uid}:*")


@router.get("/{uid}/candles", response_model=CandlesResponse)
async def get_candles(
    uid: str,
    interval: str = Query(default="1d"),
    from_date: Optional[datetime] = Query(default=None),
    to_date: Optional[datetime] = Query(default=None),
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    """Get OHLCV candles for an instrument by UID."""
    now = datetime.now(timezone.utc)
    window = _CANDLE_WINDOWS.get(interval, timedelta(days=90))
    resolved_from = from_date or (now - window)
    resolved_to = to_date or now

    candles_raw = await broker.get_candles_by_uid(uid, resolved_from, resolved_to, interval)
    return CandlesResponse(
        uid=uid,
        interval=interval,
        candles=[CandleItem(**c) for c in candles_raw],
    )


@router.get("/{uid}/bond-details", response_model=BondDetailsResponse)
async def get_bond_details(
    uid: str,
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    """Full bond parameters: nominal, НКД, coupons, yield metrics."""
    data = await broker.get_bond_details(uid)
    coupons = [CouponItem(**c) for c in data.pop("coupons", [])]
    return BondDetailsResponse(**data, coupons=coupons)


@router.get("/{uid}/dividends", response_model=DividendsResponse)
async def get_dividends(
    uid: str,
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    """Dividend history for a share (up to 10 years)."""
    data = await broker.get_share_dividends(uid)
    divs = [DividendItem(**d) for d in data.pop("dividends", [])]
    return DividendsResponse(**data, dividends=divs)


@router.get("/{uid}/logo", response_model=LogoResponse)
async def get_logo(
    uid: str,
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    """Return the CDN logo URL for an instrument (cached 24 h)."""
    url = await broker.get_logo_url(uid)
    return LogoResponse(uid=uid, url=url)


@router.get("/{uid}", response_model=InstrumentResponse)
async def get_instrument(
    uid: str,
    db: AsyncSession = Depends(get_db),
    broker: BrokerApiService = Depends(get_broker),
    _: Employee = Depends(get_current_user),
):
    repo = InstrumentRepository(db)
    instr = await repo.get_by_uid(uid)
    if instr:
        return InstrumentResponse.model_validate(instr)
    # Fallback: fetch from broker API and save to DB
    info = await broker.get_instrument_info(uid)
    saved = await repo.upsert({
        "uid": info["uid"],
        "figi": info.get("figi"),
        "isin": info.get("isin"),
        "ticker": info.get("ticker"),
        "name": info.get("name"),
        "instrument_type": str(info.get("instrument_type", "")),
        "currency": info.get("currency"),
        "lot_size": info.get("lot"),
        "sector": info.get("sector"),
    })
    return InstrumentResponse.model_validate(saved)
