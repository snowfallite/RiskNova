from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.report import Report
from backend.app.db.repositories.base import BaseRepository


class ReportRepository(BaseRepository[Report]):
    def __init__(self, session: AsyncSession):
        super().__init__(Report, session)

    async def get_all(self, **kwargs) -> tuple[list[Report], int]:
        kwargs.setdefault("search_fields", ["title"])
        kwargs.setdefault("sort_by", "created_at")
        kwargs.setdefault("sort_order", "desc")
        return await super().get_all(**kwargs)

    async def get_by_portfolio(self, portfolio_id: UUID) -> list[Report]:
        result = await self._session.execute(
            select(Report)
            .where(Report.portfolio_id == portfolio_id)
            .order_by(Report.created_at.desc())
        )
        return list(result.scalars().all())
