from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.core.exceptions import NotFoundException
from backend.app.db.models.user import User
from backend.app.db.repositories.portfolio_repo import PortfolioRepository, PositionRepository
from backend.app.db.session import get_db
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, SingleResponse
from backend.app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioResponse,
    PortfolioUpdate,
    PositionCreate,
    PositionResponse,
    PositionUpdate,
)

router = APIRouter()


async def _map_portfolio(p, repo: PortfolioRepository) -> PortfolioResponse:
    count = await repo.get_position_count(p.id)
    return PortfolioResponse(
        id=str(p.id),
        client_id=str(p.client_id),
        name=p.name,
        description=p.description,
        currency=p.currency,
        risk_profile_id=p.risk_profile_id,
        position_count=count,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


def _map_position(pos) -> PositionResponse:
    inst = pos.instrument
    return PositionResponse(
        id=str(pos.id),
        portfolio_id=str(pos.portfolio_id),
        instrument_id=str(pos.instrument_id),
        instrument_name=inst.name if inst else None,
        instrument_ticker=inst.equity.ticker if inst and inst.equity else None,
        instrument_figi=inst.figi if inst else None,
        quantity=pos.quantity,
        avg_buy_price=pos.avg_buy_price,
        currency=pos.currency,
        opened_at=pos.opened_at,
        updated_at=pos.updated_at,
    )


@router.get("/", response_model=PaginatedResponse[PortfolioResponse])
async def list_portfolios(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    client_id: str | None = None,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    filters = {}
    if client_id:
        filters["client_id"] = UUID(client_id)

    portfolios, total = await repo.get_all(
        page=page, per_page=per_page, search=search,
        sort_by=sort_by, sort_order=sort_order, filters=filters,
    )
    data = [await _map_portfolio(p, repo) for p in portfolios]
    return PaginatedResponse(
        data=data,
        meta=PaginationMeta(page=page, per_page=per_page, total=total),
    )


@router.post("/", response_model=SingleResponse[PortfolioResponse], status_code=201)
async def create_portfolio(
    data: PortfolioCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    portfolio = await repo.create(
        client_id=UUID(data.client_id),
        name=data.name,
        description=data.description,
        currency=data.currency,
        risk_profile_id=data.risk_profile_id,
    )
    return SingleResponse(data=await _map_portfolio(portfolio, repo))


@router.get("/{portfolio_id}", response_model=SingleResponse[PortfolioResponse])
async def get_portfolio(
    portfolio_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    portfolio = await repo.get_by_id(portfolio_id)
    if not portfolio:
        raise NotFoundException("Portfolio", portfolio_id)
    return SingleResponse(data=await _map_portfolio(portfolio, repo))


@router.put("/{portfolio_id}", response_model=SingleResponse[PortfolioResponse])
async def update_portfolio(
    portfolio_id: UUID,
    data: PortfolioUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    portfolio = await repo.get_by_id(portfolio_id)
    if not portfolio:
        raise NotFoundException("Portfolio", portfolio_id)
    portfolio = await repo.update(portfolio, **data.model_dump(exclude_unset=True))
    return SingleResponse(data=await _map_portfolio(portfolio, repo))


@router.delete("/{portfolio_id}")
async def delete_portfolio(
    portfolio_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = PortfolioRepository(db)
    portfolio = await repo.get_by_id(portfolio_id)
    if not portfolio:
        raise NotFoundException("Portfolio", portfolio_id)
    await repo.delete(portfolio)
    return SingleResponse(data={"message": "Portfolio deleted"})


@router.get("/{portfolio_id}/positions", response_model=SingleResponse[list[PositionResponse]])
async def list_positions(
    portfolio_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pos_repo = PositionRepository(db)
    positions = await pos_repo.get_by_portfolio(portfolio_id)
    return SingleResponse(data=[_map_position(p) for p in positions])


@router.post("/{portfolio_id}/positions", response_model=SingleResponse[PositionResponse], status_code=201)
async def create_position(
    portfolio_id: UUID,
    data: PositionCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pos_repo = PositionRepository(db)
    position = await pos_repo.create(
        portfolio_id=portfolio_id,
        instrument_id=UUID(data.instrument_id),
        quantity=data.quantity,
        avg_buy_price=data.avg_buy_price,
        currency=data.currency,
    )
    await db.refresh(position, ["instrument"])
    return SingleResponse(data=_map_position(position))


@router.put("/{portfolio_id}/positions/{pos_id}", response_model=SingleResponse[PositionResponse])
async def update_position(
    portfolio_id: UUID,
    pos_id: UUID,
    data: PositionUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pos_repo = PositionRepository(db)
    position = await pos_repo.get_by_id(pos_id)
    if not position or position.portfolio_id != portfolio_id:
        raise NotFoundException("Position", pos_id)
    position = await pos_repo.update(position, **data.model_dump(exclude_unset=True))
    await db.refresh(position, ["instrument"])
    return SingleResponse(data=_map_position(position))


@router.delete("/{portfolio_id}/positions/{pos_id}")
async def delete_position(
    portfolio_id: UUID,
    pos_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pos_repo = PositionRepository(db)
    position = await pos_repo.get_by_id(pos_id)
    if not position or position.portfolio_id != portfolio_id:
        raise NotFoundException("Position", pos_id)
    await pos_repo.delete(position)
    return SingleResponse(data={"message": "Position deleted"})
