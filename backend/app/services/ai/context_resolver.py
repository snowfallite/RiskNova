from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.client import Client
from backend.app.db.models.instrument import FinancialInstrument
from backend.app.db.models.issuer import Issuer
from backend.app.db.models.portfolio import Portfolio, PortfolioPosition


async def resolve_context(session: AsyncSession, page_context: dict) -> str | None:
    ctx_type = page_context.get("type")
    obj_id = page_context.get("object_id")

    if not ctx_type or not obj_id:
        return None

    if ctx_type == "client":
        return await _resolve_client_context(session, obj_id)
    elif ctx_type == "issuer":
        return await _resolve_issuer_context(session, obj_id)
    elif ctx_type == "security":
        return await _resolve_security_context(session, obj_id)

    return None


async def _resolve_client_context(session: AsyncSession, client_id) -> str:
    client = await session.get(Client, UUID(str(client_id)))
    if not client:
        return ""

    portfolios_result = await session.execute(
        select(Portfolio).where(Portfolio.client_id == client.id)
    )
    portfolios = portfolios_result.scalars().all()

    output = f"Текущий клиент: {client.first_name} {client.last_name}\n"
    if client.risk_profile:
        output += f"Риск-профиль: {client.risk_profile.name}\n"
    output += f"Портфелей: {len(portfolios)}\n"

    for p in portfolios:
        positions_result = await session.execute(
            select(PortfolioPosition).where(PortfolioPosition.portfolio_id == p.id)
        )
        positions = positions_result.scalars().all()
        output += f"\n{p.name}: {len(positions)} позиций\n"

    return output


async def _resolve_issuer_context(session: AsyncSession, issuer_id) -> str:
    issuer = await session.get(Issuer, UUID(str(issuer_id)))
    if not issuer:
        return ""

    return (
        f"Текущий эмитент: {issuer.full_name}\n"
        f"Тикер: {issuer.ticker} | Сектор: {issuer.sector.name if issuer.sector else 'N/A'}\n"
        f"Страна: {issuer.country}\n"
    )


async def _resolve_security_context(session: AsyncSession, instrument_id) -> str:
    inst = await session.get(FinancialInstrument, UUID(str(instrument_id)))
    if not inst:
        return ""

    output = f"Текущий инструмент: {inst.name}\nFIGI: {inst.figi}\n"
    if inst.equity:
        output += f"Тикер: {inst.equity.ticker}\n"
    return output
