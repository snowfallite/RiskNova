from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.app.db.models.ai import AIChat, AIMessage, AIPromptHistory
from backend.app.db.repositories.base import BaseRepository


class AIChatRepository(BaseRepository[AIChat]):
    def __init__(self, session: AsyncSession):
        super().__init__(AIChat, session)

    async def get_by_user(self, user_id: UUID) -> list[AIChat]:
        result = await self._session.execute(
            select(AIChat)
            .where(AIChat.user_id == user_id)
            .order_by(AIChat.updated_at.desc())
        )
        return list(result.scalars().all())

    async def get_with_messages(self, chat_id: UUID) -> AIChat | None:
        result = await self._session.execute(
            select(AIChat)
            .options(joinedload(AIChat.messages))
            .where(AIChat.id == chat_id)
        )
        return result.unique().scalar_one_or_none()


class AIMessageRepository(BaseRepository[AIMessage]):
    def __init__(self, session: AsyncSession):
        super().__init__(AIMessage, session)

    async def get_by_chat(self, chat_id: UUID, limit: int | None = None) -> list[AIMessage]:
        query = (
            select(AIMessage)
            .where(AIMessage.chat_id == chat_id)
            .order_by(AIMessage.created_at.asc())
        )
        if limit:
            query = query.limit(limit)
        result = await self._session.execute(query)
        return list(result.scalars().all())


class AIPromptHistoryRepository(BaseRepository[AIPromptHistory]):
    def __init__(self, session: AsyncSession):
        super().__init__(AIPromptHistory, session)

    async def get_latest(self) -> AIPromptHistory | None:
        result = await self._session.execute(
            select(AIPromptHistory).order_by(AIPromptHistory.created_at.desc()).limit(1)
        )
        return result.scalar_one_or_none()
