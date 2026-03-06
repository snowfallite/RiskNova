from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.app.db.models.portfolio import Portfolio, PortfolioPosition
from backend.app.db.repositories.base import BaseRepository


class PortfolioRepository(BaseRepository[Portfolio]):
    def __init__(self, session: AsyncSession):
        super().__init__(Portfolio, session)

    async def get_all(self, **kwargs) -> tuple[list[Portfolio], int]:
        kwargs.setdefault("search_fields", ["name"])
        return await super().get_all(**kwargs)

    async def get_position_count(self, portfolio_id: UUID) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(PortfolioPosition).where(
                PortfolioPosition.portfolio_id == portfolio_id
            )
        )
        return result.scalar() or 0

    async def get_with_positions(self, portfolio_id: UUID) -> Portfolio | None:
        result = await self._session.execute(
            select(Portfolio)
            .options(joinedload(Portfolio.positions))
            .where(Portfolio.id == portfolio_id)
        )
        return result.unique().scalar_one_or_none()


class PositionRepository(BaseRepository[PortfolioPosition]):
    def __init__(self, session: AsyncSession):
        super().__init__(PortfolioPosition, session)

    async def get_by_portfolio(self, portfolio_id: UUID) -> list[PortfolioPosition]:
        result = await self._session.execute(
            select(PortfolioPosition)
            .options(joinedload(PortfolioPosition.instrument))
            .where(PortfolioPosition.portfolio_id == portfolio_id)
        )
        return list(result.unique().scalars().all())

    async def get_by_portfolio_and_instrument(
        self, portfolio_id: UUID, instrument_id: UUID
    ) -> PortfolioPosition | None:
        result = await self._session.execute(
            select(PortfolioPosition).where(
                PortfolioPosition.portfolio_id == portfolio_id,
                PortfolioPosition.instrument_id == instrument_id,
            )
        )
        return result.scalar_one_or_none()
