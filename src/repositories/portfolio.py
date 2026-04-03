from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Sequence

from src.models.portfolio import Portfolio, PortfolioPosition
from src.repositories.base import BaseRepository


class PortfolioRepository(BaseRepository[Portfolio]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Portfolio, session)

    async def get_by_client(self, client_id: int) -> Sequence[Portfolio]:
        result = await self.session.execute(
            select(Portfolio).where(Portfolio.client_id == client_id)
        )
        return result.scalars().all()


class PortfolioPositionRepository(BaseRepository[PortfolioPosition]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(PortfolioPosition, session)

    async def get_by_portfolio(self, portfolio_id: int) -> Sequence[PortfolioPosition]:
        result = await self.session.execute(
            select(PortfolioPosition).where(
                PortfolioPosition.portfolio_id == portfolio_id
            )
        )
        return result.scalars().all()

    async def get_by_uid(
        self, portfolio_id: int, instrument_uid: str
    ) -> Optional[PortfolioPosition]:
        result = await self.session.execute(
            select(PortfolioPosition).where(
                PortfolioPosition.portfolio_id == portfolio_id,
                PortfolioPosition.instrument_uid == instrument_uid,
            )
        )
        return result.scalar_one_or_none()
