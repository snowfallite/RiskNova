from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.instrument import FinancialInstrument
from backend.app.db.models.issuer import Issuer
from backend.app.db.repositories.base import BaseRepository


class IssuerRepository(BaseRepository[Issuer]):
    def __init__(self, session: AsyncSession):
        super().__init__(Issuer, session)

    async def get_all(self, **kwargs) -> tuple[list[Issuer], int]:
        kwargs.setdefault("search_fields", ["full_name", "short_name", "ticker"])
        return await super().get_all(**kwargs)

    async def get_instrument_count(self, issuer_id) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(FinancialInstrument).where(
                FinancialInstrument.issuer_id == issuer_id
            )
        )
        return result.scalar() or 0
