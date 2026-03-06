from langchain_core.tools import tool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.client import Client
from backend.app.db.models.instrument import FinancialInstrument, Equity, Dividend
from backend.app.db.models.issuer import Issuer
from backend.app.db.models.portfolio import Portfolio, PortfolioPosition
from backend.app.db.models.settings import FinancialReport, FinancialMetric


def get_platform_tools(session: AsyncSession, web_enabled: bool = True, tavily_key: str | None = None) -> list:
    tools = []

    @tool
    async def portfolio_tool(client_name: str) -> str:
        """Получить информацию о портфеле клиента по имени. Используй для анализа портфеля."""
        result = await session.execute(
            select(Client).where(
                (Client.first_name.ilike(f"%{client_name}%")) |
                (Client.last_name.ilike(f"%{client_name}%"))
            )
        )
        client = result.scalar_one_or_none()
        if not client:
            return f"Клиент '{client_name}' не найден"

        portfolios_result = await session.execute(
            select(Portfolio).where(Portfolio.client_id == client.id)
        )
        portfolios = portfolios_result.scalars().all()

        if not portfolios:
            return f"У клиента {client.first_name} {client.last_name} нет портфелей"

        output = f"[PORTFOLIO CONTEXT — {client.first_name} {client.last_name}]\n"
        for p in portfolios:
            positions_result = await session.execute(
                select(PortfolioPosition).where(PortfolioPosition.portfolio_id == p.id)
            )
            positions = positions_result.scalars().all()
            output += f"\nПортфель: {p.name} | Позиций: {len(positions)}\n"
            for pos in positions:
                await session.refresh(pos, ["instrument"])
                inst = pos.instrument
                output += f"- {inst.name} | Кол-во: {pos.quantity} | Ср. цена: {pos.avg_buy_price}\n"

        return output

    @tool
    async def security_tool(query: str) -> str:
        """Получить данные по ценной бумаге (по тикеру, FIGI или названию)."""
        result = await session.execute(
            select(FinancialInstrument).where(
                (FinancialInstrument.figi.ilike(f"%{query}%")) |
                (FinancialInstrument.name.ilike(f"%{query}%"))
            ).limit(5)
        )
        instruments = result.scalars().all()

        if not instruments:
            return f"Инструмент '{query}' не найден"

        output = ""
        for inst in instruments:
            output += f"[SECURITY — {inst.name}]\nFIGI: {inst.figi} | ISIN: {inst.isin}\n"
            if inst.equity:
                e = inst.equity
                output += f"Тикер: {e.ticker} | P/E: {e.pe_ratio} | P/B: {e.pb_ratio} | EV/EBITDA: {e.ev_ebitda}\n"
            if inst.bond:
                b = inst.bond
                output += f"Номинал: {b.face_value} | Купон: {b.coupon_rate}% | YTM: {b.ytm}%\n"
            output += "\n"

        return output

    @tool
    async def issuer_tool(query: str) -> str:
        """Получить данные по эмитенту (по названию или тикеру)."""
        result = await session.execute(
            select(Issuer).where(
                (Issuer.full_name.ilike(f"%{query}%")) |
                (Issuer.short_name.ilike(f"%{query}%")) |
                (Issuer.ticker.ilike(f"%{query}%"))
            ).limit(3)
        )
        issuers = result.scalars().all()

        if not issuers:
            return f"Эмитент '{query}' не найден"

        output = ""
        for iss in issuers:
            output += f"[ISSUER — {iss.full_name}]\n"
            output += f"Тикер: {iss.ticker} | Сектор: {iss.sector.name if iss.sector else 'N/A'} | Страна: {iss.country}\n"

            reports_result = await session.execute(
                select(FinancialReport).where(FinancialReport.issuer_id == iss.id).order_by(
                    FinancialReport.period_end_date.desc()
                ).limit(1)
            )
            report = reports_result.scalar_one_or_none()
            if report:
                output += f"Выручка: {report.revenue} | EBITDA: {report.ebitda} | Чистая прибыль: {report.net_income}\n"

            metrics_result = await session.execute(
                select(FinancialMetric).where(FinancialMetric.issuer_id == iss.id).order_by(
                    FinancialMetric.calculation_date.desc()
                ).limit(1)
            )
            metric = metrics_result.scalar_one_or_none()
            if metric:
                output += f"ROE: {metric.roe} | D/E: {metric.debt_to_equity} | Div Yield: {metric.dividend_yield}\n"
            output += "\n"

        return output

    tools.extend([portfolio_tool, security_tool, issuer_tool])

    if web_enabled and tavily_key:
        try:
            from langchain_community.tools.tavily_search import TavilySearchResults
            import os
            os.environ["TAVILY_API_KEY"] = tavily_key
            web_search_tool = TavilySearchResults(
                max_results=5,
                search_depth="advanced",
                include_domains=[
                    "reuters.com", "bloomberg.com", "investing.com",
                    "interfax.ru", "rbc.ru", "kommersant.ru", "tinkoff.ru",
                ],
                include_answer=True,
                include_raw_content=False,
            )
            tools.append(web_search_tool)
        except Exception:
            pass

    return tools
