from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Sequence

from src.models.client import Client
from src.repositories.base import BaseRepository


class ClientRepository(BaseRepository[Client]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Client, session)

    async def get_active_clients(self, skip: int = 0, limit: int = 100) -> Sequence[Client]:
        result = await self.session.execute(
            select(Client)
            .where(Client.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def count_active(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Client).where(Client.is_active == True)
        )
        return result.scalar_one()

    async def search_by_name(self, name: str) -> Sequence[Client]:
        result = await self.session.execute(
            select(Client)
            .where(Client.full_name.ilike(f"%{name}%"))
            .where(Client.is_active == True)
            .order_by(Client.full_name)
            .limit(10)
        )
        return result.scalars().all()
