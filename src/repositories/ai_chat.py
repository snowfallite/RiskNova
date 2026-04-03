from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Sequence

from src.models.ai_chat import AiChatSession, AiChatMessage, AiConfiguration
from src.repositories.base import BaseRepository


class AiSessionRepository(BaseRepository[AiChatSession]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AiChatSession, session)

    async def get_by_employee(self, employee_id: int) -> Sequence[AiChatSession]:
        result = await self.session.execute(
            select(AiChatSession)
            .where(AiChatSession.employee_id == employee_id)
            .order_by(AiChatSession.updated_date.desc())
        )
        return result.scalars().all()


class AiMessageRepository(BaseRepository[AiChatMessage]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AiChatMessage, session)

    async def get_by_session(self, session_id: int) -> Sequence[AiChatMessage]:
        result = await self.session.execute(
            select(AiChatMessage)
            .where(AiChatMessage.session_id == session_id)
            .order_by(AiChatMessage.created_date.asc())
        )
        return result.scalars().all()


class AiConfigRepository(BaseRepository[AiConfiguration]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AiConfiguration, session)

    async def get_active(self) -> Optional[AiConfiguration]:
        result = await self.session.execute(
            select(AiConfiguration).where(AiConfiguration.is_active == True)
        )
        return result.scalar_one_or_none()
