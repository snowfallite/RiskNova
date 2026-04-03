from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Sequence

from src.models.instrument import FinancialInstrument, Issuer
from src.repositories.base import BaseRepository


class InstrumentRepository(BaseRepository[FinancialInstrument]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(FinancialInstrument, session)

    async def get_by_uid(self, uid: str) -> Optional[FinancialInstrument]:
        result = await self.session.execute(
            select(FinancialInstrument).where(FinancialInstrument.uid == uid)
        )
        return result.scalar_one_or_none()

    async def get_by_ticker(self, ticker: str) -> Optional[FinancialInstrument]:
        result = await self.session.execute(
            select(FinancialInstrument).where(FinancialInstrument.ticker == ticker)
        )
        return result.scalar_one_or_none()

    async def upsert(self, data: dict) -> FinancialInstrument:
        """Create or update instrument by uid."""
        existing = await self.get_by_uid(data["uid"])
        if existing:
            return await self.update(existing, data)
        obj = FinancialInstrument(**data)
        return await self.create(obj)


class IssuerRepository(BaseRepository[Issuer]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Issuer, session)
