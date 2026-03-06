from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.app.db.models.instrument import (
    Bond,
    Coupon,
    Dividend,
    Equity,
    FinancialInstrument,
)
from backend.app.db.repositories.base import BaseRepository


class InstrumentRepository(BaseRepository[FinancialInstrument]):
    def __init__(self, session: AsyncSession):
        super().__init__(FinancialInstrument, session)

    async def get_all(self, **kwargs) -> tuple[list[FinancialInstrument], int]:
        kwargs.setdefault("search_fields", ["name", "figi", "isin"])
        return await super().get_all(**kwargs)

    async def get_by_figi(self, figi: str) -> FinancialInstrument | None:
        result = await self._session.execute(
            select(FinancialInstrument)
            .options(joinedload(FinancialInstrument.equity), joinedload(FinancialInstrument.bond))
            .where(FinancialInstrument.figi == figi)
        )
        return result.unique().scalar_one_or_none()

    async def get_by_uid(self, uid: str) -> FinancialInstrument | None:
        result = await self._session.execute(
            select(FinancialInstrument).where(FinancialInstrument.tinvest_uid == uid)
        )
        return result.scalar_one_or_none()

    async def get_with_details(self, id: UUID) -> FinancialInstrument | None:
        result = await self._session.execute(
            select(FinancialInstrument)
            .options(joinedload(FinancialInstrument.equity), joinedload(FinancialInstrument.bond))
            .where(FinancialInstrument.id == id)
        )
        return result.unique().scalar_one_or_none()

    async def get_dividends(self, equity_id: UUID) -> list[Dividend]:
        result = await self._session.execute(
            select(Dividend).where(Dividend.equity_id == equity_id).order_by(Dividend.payment_date.desc())
        )
        return list(result.scalars().all())

    async def get_coupons(self, bond_id: UUID) -> list[Coupon]:
        result = await self._session.execute(
            select(Coupon).where(Coupon.bond_id == bond_id).order_by(Coupon.payment_date.desc())
        )
        return list(result.scalars().all())
