from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.core.exceptions import NotFoundException
from backend.app.db.models.user import User
from backend.app.db.repositories.instrument_repo import InstrumentRepository
from backend.app.db.session import get_db
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, SingleResponse
from backend.app.schemas.instrument import (
    CouponResponse,
    DividendResponse,
    InstrumentFullResponse,
    InstrumentResponse,
    InstrumentSearchRequest,
    EquityDetail,
    BondDetail,
)

router = APIRouter()


def _map_instrument(inst) -> InstrumentResponse:
    return InstrumentResponse(
        id=str(inst.id),
        issuer_id=str(inst.issuer_id) if inst.issuer_id else None,
        type_id=inst.type_id,
        type_name=inst.instrument_type.name if inst.instrument_type else None,
        figi=inst.figi,
        isin=inst.isin,
        tinvest_uid=inst.tinvest_uid,
        name=inst.name,
        currency=inst.currency,
        lot_size=inst.lot_size,
        exchange=inst.exchange,
        class_code=inst.class_code,
        is_active=inst.is_active,
        created_at=inst.created_at,
        updated_at=inst.updated_at,
    )


def _map_instrument_full(inst) -> InstrumentFullResponse:
    base = _map_instrument(inst)
    equity = None
    bond = None

    if inst.equity:
        e = inst.equity
        equity = EquityDetail(
            instrument_id=str(e.instrument_id),
            ticker=e.ticker,
            lot=e.lot,
            dividend_policy=e.dividend_policy,
            pe_ratio=e.pe_ratio,
            pb_ratio=e.pb_ratio,
            ps_ratio=e.ps_ratio,
            ev_ebitda=e.ev_ebitda,
            beta=e.beta,
            market_cap=e.market_cap,
        )

    if inst.bond:
        b = inst.bond
        bond = BondDetail(
            instrument_id=str(b.instrument_id),
            bond_security_type_id=b.bond_security_type_id,
            coupon_type_id=b.coupon_type_id,
            face_value=b.face_value,
            maturity_date=b.maturity_date,
            has_amortization=b.has_amortization,
            coupon_rate=b.coupon_rate,
            coupon_frequency=b.coupon_frequency,
            duration_years=b.duration_years,
            ytm=b.ytm,
            accrued_interest=b.accrued_interest,
        )

    return InstrumentFullResponse(
        **base.model_dump(),
        equity=equity,
        bond=bond,
    )


@router.get("/", response_model=PaginatedResponse[InstrumentResponse])
async def list_instruments(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    type_id: int | None = None,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = InstrumentRepository(db)
    filters = {}
    if type_id is not None:
        filters["type_id"] = type_id

    instruments, total = await repo.get_all(
        page=page, per_page=per_page, search=search,
        sort_by=sort_by, sort_order=sort_order, filters=filters,
    )
    return PaginatedResponse(
        data=[_map_instrument(i) for i in instruments],
        meta=PaginationMeta(page=page, per_page=per_page, total=total),
    )


@router.get("/{figi}", response_model=SingleResponse[InstrumentFullResponse])
async def get_instrument(
    figi: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = InstrumentRepository(db)
    inst = await repo.get_by_figi(figi)
    if not inst:
        raise NotFoundException("Instrument", figi)
    return SingleResponse(data=_map_instrument_full(inst))


@router.get("/{figi}/dividends", response_model=SingleResponse[list[DividendResponse]])
async def get_dividends(
    figi: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = InstrumentRepository(db)
    inst = await repo.get_by_figi(figi)
    if not inst:
        raise NotFoundException("Instrument", figi)
    if not inst.equity:
        raise NotFoundException("Equity data for instrument", figi)

    divs = await repo.get_dividends(inst.equity.instrument_id)
    return SingleResponse(
        data=[
            DividendResponse(
                id=str(d.id),
                amount=d.amount,
                currency=d.currency,
                payment_date=d.payment_date,
                record_date=d.record_date,
                dividend_type=d.dividend_type,
            )
            for d in divs
        ]
    )


@router.get("/{figi}/coupons", response_model=SingleResponse[list[CouponResponse]])
async def get_coupons(
    figi: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = InstrumentRepository(db)
    inst = await repo.get_by_figi(figi)
    if not inst:
        raise NotFoundException("Instrument", figi)
    if not inst.bond:
        raise NotFoundException("Bond data for instrument", figi)

    coupons = await repo.get_coupons(inst.bond.instrument_id)
    return SingleResponse(
        data=[
            CouponResponse(
                id=str(c.id),
                payment_date=c.payment_date,
                amount=c.amount,
                rate=c.rate,
            )
            for c in coupons
        ]
    )


@router.post("/search", response_model=SingleResponse[list[InstrumentResponse]])
async def search_instruments(
    data: InstrumentSearchRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = InstrumentRepository(db)
    instruments, _ = await repo.get_all(search=data.query, per_page=50)
    return SingleResponse(data=[_map_instrument(i) for i in instruments])
