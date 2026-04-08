import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import NotFoundException, ForbiddenException
from src.models.user import Employee
from src.models.portfolio import Portfolio, PortfolioPosition
from src.repositories.portfolio import PortfolioRepository, PortfolioPositionRepository
from src.repositories.client import ClientRepository
from src.schemas.portfolio import (
    PortfolioCreate, PortfolioUpdate, PortfolioResponse,
    PositionCreate, PositionUpdate, PositionResponse,
)
from src.schemas.common import PaginatedResponse
from src.schemas.analytics import PortfolioAnalytics, RiskMetrics, FullRiskMetrics
from src.api.deps import get_current_user, require_admin, get_analytics_service, get_risk_service, get_cache
from src.services.analytics_service import AnalyticsService
from src.services.risk_service import RiskService
from src.services.cache_service import CacheService

router = APIRouter(prefix="/portfolios", tags=["Portfolios"])


@router.get("", response_model=PaginatedResponse[PortfolioResponse])
async def list_portfolios(
    client_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    skip = (page - 1) * page_size
    if client_id:
        items = await repo.get_by_client(client_id)
        total = len(items)
        items = list(items)[skip: skip + page_size]
    else:
        items = await repo.get_all(skip=skip, limit=page_size)
        total = await repo.count()
    return PaginatedResponse(
        items=[PortfolioResponse.model_validate(p) for p in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.post("", response_model=PortfolioResponse, status_code=201)
async def create_portfolio(
    data: PortfolioCreate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    # Verify client exists
    client_repo = ClientRepository(db)
    client = await client_repo.get_by_id(data.client_id)
    if not client:
        raise NotFoundException(detail=f"Client {data.client_id} not found")

    repo = PortfolioRepository(db)
    portfolio = Portfolio(**data.model_dump())
    created = await repo.create(portfolio)
    return PortfolioResponse.model_validate(created)


@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio(
    portfolio_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    p = await repo.get_by_id(portfolio_id)
    if not p:
        raise NotFoundException(detail=f"Portfolio {portfolio_id} not found")
    return PortfolioResponse.model_validate(p)


@router.put("/{portfolio_id}", response_model=PortfolioResponse)
async def update_portfolio(
    portfolio_id: int,
    data: PortfolioUpdate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = PortfolioRepository(db)
    p = await repo.get_by_id(portfolio_id)
    if not p:
        raise NotFoundException(detail=f"Portfolio {portfolio_id} not found")
    await repo.update(p, data.model_dump(exclude_unset=True))
    return PortfolioResponse.model_validate(p)


@router.delete("/{portfolio_id}", status_code=204)
async def delete_portfolio(
    portfolio_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
    cache: CacheService = Depends(get_cache),
):
    repo = PortfolioRepository(db)
    p = await repo.get_by_id(portfolio_id)
    if not p:
        raise NotFoundException(detail=f"Portfolio {portfolio_id} not found")
    await repo.delete(p)
    await cache.delete_pattern(f"portfolio:{portfolio_id}:*")


# --- Positions ---

@router.get("/{portfolio_id}/positions", response_model=list[PositionResponse])
async def list_positions(
    portfolio_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = PortfolioPositionRepository(db)
    positions = await repo.get_by_portfolio(portfolio_id)
    return [PositionResponse.model_validate(pos) for pos in positions]


@router.post("/{portfolio_id}/positions", response_model=PositionResponse, status_code=201)
async def add_position(
    portfolio_id: int,
    data: PositionCreate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
    cache: CacheService = Depends(get_cache),
):
    repo = PortfolioPositionRepository(db)
    existing = await repo.get_by_uid(portfolio_id, data.instrument_uid)
    if existing:
        # Update existing
        new_qty = existing.quantity + data.quantity
        new_avg = (
            (existing.avg_cost * existing.quantity + data.avg_cost * data.quantity)
            / new_qty
        )
        await repo.update(existing, {"quantity": new_qty, "avg_cost": round(new_avg, 6)})
        await cache.delete_pattern(f"portfolio:{portfolio_id}:*")
        return PositionResponse.model_validate(existing)

    pos = PortfolioPosition(
        portfolio_id=portfolio_id,
        instrument_uid=data.instrument_uid,
        quantity=data.quantity,
        avg_cost=data.avg_cost,
    )
    created = await repo.create(pos)
    await cache.delete_pattern(f"portfolio:{portfolio_id}:*")
    return PositionResponse.model_validate(created)


@router.put("/{portfolio_id}/positions/{pos_id}", response_model=PositionResponse)
async def update_position(
    portfolio_id: int,
    pos_id: int,
    data: PositionUpdate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
    cache: CacheService = Depends(get_cache),
):
    repo = PortfolioPositionRepository(db)
    pos = await repo.get_by_id(pos_id)
    if not pos or pos.portfolio_id != portfolio_id:
        raise NotFoundException(detail=f"Position {pos_id} not found in portfolio {portfolio_id}")
    await repo.update(pos, data.model_dump(exclude_none=True))
    await cache.delete_pattern(f"portfolio:{portfolio_id}:*")
    return PositionResponse.model_validate(pos)


@router.delete("/{portfolio_id}/positions/{pos_id}", status_code=204)
async def delete_position(
    portfolio_id: int,
    pos_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
    cache: CacheService = Depends(get_cache),
):
    repo = PortfolioPositionRepository(db)
    pos = await repo.get_by_id(pos_id)
    if not pos or pos.portfolio_id != portfolio_id:
        raise NotFoundException(detail=f"Position {pos_id} not found in portfolio {portfolio_id}")
    await repo.delete(pos)
    await cache.delete_pattern(f"portfolio:{portfolio_id}:*")


# --- Analytics ---

@router.get("/{portfolio_id}/analytics", response_model=PortfolioAnalytics)
async def get_analytics(
    portfolio_id: int,
    force_refresh: bool = Query(default=False),
    analytics: AnalyticsService = Depends(get_analytics_service),
    _: Employee = Depends(get_current_user),
):
    return await analytics.get_portfolio_analytics(portfolio_id, force_refresh=force_refresh)


@router.get("/{portfolio_id}/risk", response_model=RiskMetrics)
async def get_risk_metrics(
    portfolio_id: int,
    force_refresh: bool = Query(default=False),
    analytics: AnalyticsService = Depends(get_analytics_service),
    _: Employee = Depends(get_current_user),
):
    return await analytics.get_risk_metrics(portfolio_id, force_refresh=force_refresh)


@router.get("/{portfolio_id}/risk-full", response_model=FullRiskMetrics)
async def get_full_risk_metrics(
    portfolio_id: int,
    force_refresh: bool = Query(default=False),
    risk: RiskService = Depends(get_risk_service),
    _: Employee = Depends(get_current_user),
):
    return await risk.get_full_risk_metrics(portfolio_id, force_refresh=force_refresh)
