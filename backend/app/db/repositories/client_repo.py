from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.client import Client
from backend.app.db.models.portfolio import Portfolio
from backend.app.db.repositories.base import BaseRepository


class ClientRepository(BaseRepository[Client]):
    def __init__(self, session: AsyncSession):
        super().__init__(Client, session)

    async def get_all(self, **kwargs) -> tuple[list[Client], int]:
        kwargs.setdefault("search_fields", ["first_name", "last_name", "email"])
        return await super().get_all(**kwargs)

    async def get_portfolio_count(self, client_id) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(Portfolio).where(
                Portfolio.client_id == client_id
            )
        )
        return result.scalar() or 0
