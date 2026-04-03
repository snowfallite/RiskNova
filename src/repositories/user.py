from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from src.models.user import Employee
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[Employee]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Employee, session)

    async def get_by_login(self, login: str) -> Optional[Employee]:
        result = await self.session.execute(
            select(Employee).where(Employee.login == login)
        )
        return result.scalar_one_or_none()

    async def get_active_users(self) -> list[Employee]:
        result = await self.session.execute(
            select(Employee).where(Employee.is_active == True)
        )
        return list(result.scalars().all())
