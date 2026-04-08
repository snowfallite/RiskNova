"""
AnalyticsService — computes portfolio metrics using broker market data.
Results are cached in Redis for 10 minutes.
"""
import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.repositories.portfolio import PortfolioRepository, PortfolioPositionRepository
from src.repositories.instrument import InstrumentRepository
from src.services.broker_api_service import BrokerApiService
from src.services.cache_service import CacheService
from src.schemas.analytics import (
    PortfolioAnalytics,
    PositionAnalytics,
    RiskMetrics,
)
from src.core.exceptions import NotFoundException


def _label_type(raw: str) -> str:
    """Normalize Tinkoff instrument_type enum string to Russian label."""
    u = raw.upper()
    if "SHARE" in u: return "Акции"
    if "BOND" in u: return "Облигации"
    if "ETF" in u: return "ETF"
    if "CURRENCY" in u: return "Валюта"
    if "FUTURE" in u: return "Фьючерсы"
    if "OPTION" in u: return "Опционы"
    return "Прочие"


# Fallback sector mapping for well-known Russian tickers when broker returns empty sector
_TICKER_SECTOR: dict[str, str] = {
    # Нефть и газ
    "LKOH": "Нефть и газ", "GAZP": "Нефть и газ", "NVTK": "Нефть и газ",
    "ROSN": "Нефть и газ", "SNGS": "Нефть и газ", "SNGSP": "Нефть и газ",
    "TATN": "Нефть и газ", "TATNP": "Нефть и газ", "BANE": "Нефть и газ",
    "BANEP": "Нефть и газ",
    # Финансы
    "SBER": "Финансы", "SBERP": "Финансы", "VTBR": "Финансы",
    "SFIN": "Финансы", "MOEX": "Финансы", "TCSG": "Финансы",
    "BSPB": "Финансы", "BSPBP": "Финансы", "AFKS": "Финансы",
    # Металлы и добыча
    "NLMK": "Металлы и добыча", "CHMF": "Металлы и добыча", "MAGN": "Металлы и добыча",
    "GMKN": "Металлы и добыча", "PLZL": "Металлы и добыча", "POLY": "Металлы и добыча",
    "ALRS": "Металлы и добыча", "RUAL": "Металлы и добыча", "MTLR": "Металлы и добыча",
    "MTLRP": "Металлы и добыча",
    # Технологии
    "YNDX": "Технологии", "VKCO": "Технологии", "OZON": "Технологии",
    "POSI": "Технологии", "ASTR": "Технологии", "DIAS": "Технологии",
    # Телекоммуникации
    "MTSS": "Телекоммуникации", "RTKM": "Телекоммуникации", "RTKMP": "Телекоммуникации",
    # Потребительский
    "MGNT": "Потребительский", "FIVE": "Потребительский", "LENT": "Потребительский",
    "FIXP": "Потребительский",
    # Транспорт
    "AFLT": "Транспорт", "FLOT": "Транспорт", "GLTR": "Транспорт",
    # Электроэнергетика
    "IRAO": "Электроэнергетика", "FEES": "Электроэнергетика", "HYDR": "Электроэнергетика",
    "MSNG": "Электроэнергетика", "UPRO": "Электроэнергетика",
    # Недвижимость
    "PIKK": "Недвижимость", "SMLT": "Недвижимость", "LSRG": "Недвижимость",
    # Химия
    "PHOR": "Химия", "KAZT": "Химия",
    # Ритейл/Здравоохранение
    "MDMG": "Здравоохранение", "GEMC": "Здравоохранение",
}


def _label_sector(raw: str, ticker: str = "") -> str:
    """Normalize Tinkoff sector string to Russian label.

    T-Invest returns sector either as lowercase snake_case keys or
    as Russian text already — we handle both.
    Falls back to ticker-based mapping if broker returns no sector.
    """
    if not raw:
        # Try ticker-based fallback
        if ticker and ticker.upper() in _TICKER_SECTOR:
            return _TICKER_SECTOR[ticker.upper()]
        return "Прочие"
    # Already in Russian — return as-is (check for Cyrillic)
    if any("\u0400" <= c <= "\u04FF" for c in raw):
        return raw
    u = raw.lower().replace("-", "_").replace(" ", "_")
    _MAP = {
        "oil_gas":          "Нефть и газ",
        "energy":           "Нефть и газ",
        "financials":       "Финансы",
        "financial":        "Финансы",
        "banks":            "Финансы",
        "it":               "Технологии",
        "information_technology": "Технологии",
        "telecom":          "Телекоммуникации",
        "telecommunication":"Телекоммуникации",
        "metals_mining":    "Металлы и добыча",
        "metals":           "Металлы и добыча",
        "mining":           "Металлы и добыча",
        "consumer":         "Потребительский",
        "consumer_staples": "Потребительский",
        "consumer_discretionary": "Потребительский",
        "retail":           "Потребительский",
        "real_estate":      "Недвижимость",
        "industrials":      "Промышленность",
        "materials":        "Материалы",
        "utilities":        "Коммунальные услуги",
        "health_care":      "Здравоохранение",
        "healthcare":       "Здравоохранение",
        "pharma":           "Здравоохранение",
        "transportation":   "Транспорт",
        "agriculture":      "Сельское хозяйство",
        "chemicals":        "Химия",
        "food":             "Потребительский",
        "media":            "Медиа",
        "government":       "Государственные",
        "municipal":        "Муниципальные",
        "other":            "Прочие",
    }
    # Try exact match first
    if u in _MAP:
        return _MAP[u]
    # Try partial match
    for key, label in _MAP.items():
        if key in u:
            return label
    # Return cleaned-up raw value rather than "Прочие"
    return raw.replace("_", " ").title() if raw else "Прочие"


class AnalyticsService:
    def __init__(
        self,
        session: AsyncSession,
        broker: BrokerApiService,
        cache: CacheService,
    ) -> None:
        self._portfolio_repo = PortfolioRepository(session)
        self._position_repo = PortfolioPositionRepository(session)
        self._instrument_repo = InstrumentRepository(session)
        self._broker = broker
        self._cache = cache

    async def get_portfolio_analytics(
        self, portfolio_id: int, force_refresh: bool = False
    ) -> PortfolioAnalytics:
        cache_key = f"portfolio:{portfolio_id}:analytics"

        if not force_refresh:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                cached["cached"] = True
                return PortfolioAnalytics(**cached)

        portfolio = await self._portfolio_repo.get_by_id(portfolio_id)
        if not portfolio:
            raise NotFoundException(detail=f"Portfolio {portfolio_id} not found")

        positions = await self._position_repo.get_by_portfolio(portfolio_id)
        if not positions:
            return PortfolioAnalytics(
                portfolio_id=portfolio_id,
                total_value=0.0,
                total_cost=0.0,
                total_pnl=0.0,
                total_pnl_percent=0.0,
                positions=[],
                allocation={"by_type": {}, "by_sector": {}},
                cached=False,
                calculated_at=datetime.now(timezone.utc),
            )

        # Fetch prices for all positions concurrently
        import asyncio
        price_tasks = [
            self._broker.get_price(pos.instrument_uid) for pos in positions
        ]
        prices_raw = await asyncio.gather(*price_tasks, return_exceptions=True)
        prices: dict[str, float] = {}
        for pos, result in zip(positions, prices_raw):
            if isinstance(result, Exception):
                prices[pos.instrument_uid] = pos.avg_cost  # fallback
            else:
                prices[pos.instrument_uid] = result.get("price", pos.avg_cost)

        # Fetch instrument metadata (for ticker/name/type/sector)
        instr_meta: dict[str, dict] = {}
        for pos in positions:
            db_instr = await self._instrument_repo.get_by_uid(pos.instrument_uid)
            # If instrument is in DB but sector is missing, refresh from broker
            if db_instr and not db_instr.sector:
                try:
                    info = await self._broker.get_instrument_info(pos.instrument_uid)
                    fresh_sector = info.get("sector") or ""
                    if fresh_sector:
                        await self._instrument_repo.upsert({
                            "uid": pos.instrument_uid,
                            "sector": fresh_sector,
                        })
                        db_instr.sector = fresh_sector
                except Exception:
                    pass

            if db_instr:
                ticker = db_instr.ticker or ""
                instr_meta[pos.instrument_uid] = {
                    "ticker": ticker,
                    "name": db_instr.name or "",
                    "instrument_type": _label_type(db_instr.instrument_type or ""),
                    "sector": _label_sector(db_instr.sector or "", ticker),
                }
            else:
                # Fetch from broker API and save to DB so future calls are faster
                try:
                    info = await self._broker.get_instrument_info(pos.instrument_uid)
                    await self._instrument_repo.upsert({
                        "uid": info["uid"],
                        "figi": info.get("figi"),
                        "isin": info.get("isin"),
                        "ticker": info.get("ticker"),
                        "name": info.get("name"),
                        "instrument_type": str(info.get("instrument_type", "")),
                        "currency": info.get("currency"),
                        "lot_size": info.get("lot"),
                        "sector": info.get("sector"),
                    })
                    ticker = info.get("ticker") or pos.instrument_uid[:8]
                    instr_meta[pos.instrument_uid] = {
                        "ticker": ticker,
                        "name": info.get("name") or pos.instrument_uid,
                        "instrument_type": _label_type(str(info.get("instrument_type", ""))),
                        "sector": _label_sector(info.get("sector") or "", ticker),
                    }
                except Exception:
                    instr_meta[pos.instrument_uid] = {
                        "ticker": pos.instrument_uid[:8],
                        "name": pos.instrument_uid,
                        "instrument_type": "Прочие",
                        "sector": _label_sector(""),
                    }

        # Calculate metrics
        position_analytics: list[PositionAnalytics] = []
        total_value = 0.0
        total_cost = 0.0

        for pos in positions:
            current_price = prices.get(pos.instrument_uid, pos.avg_cost)
            position_value = current_price * pos.quantity
            cost_basis = pos.avg_cost * pos.quantity
            pnl = position_value - cost_basis
            pnl_pct = (pnl / cost_basis * 100) if cost_basis > 0 else 0.0
            meta = instr_meta[pos.instrument_uid]

            total_value += position_value
            total_cost += cost_basis

            position_analytics.append(
                PositionAnalytics(
                    instrument_uid=pos.instrument_uid,
                    ticker=meta["ticker"],
                    name=meta["name"],
                    quantity=pos.quantity,
                    avg_cost=pos.avg_cost,
                    current_price=current_price,
                    position_value=position_value,
                    pnl=pnl,
                    pnl_percent=pnl_pct,
                    weight=0.0,  # filled below
                )
            )

        # Fill weights
        for pa in position_analytics:
            pa.weight = (pa.position_value / total_value * 100) if total_value > 0 else 0.0

        total_pnl = total_value - total_cost
        total_pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0.0

        # Allocation
        by_type: dict[str, float] = {}
        by_sector: dict[str, float] = {}
        for pa in position_analytics:
            meta = instr_meta[pa.instrument_uid]
            t = meta["instrument_type"]
            s = meta["sector"]
            by_type[t] = by_type.get(t, 0.0) + pa.weight
            by_sector[s] = by_sector.get(s, 0.0) + pa.weight

        analytics = PortfolioAnalytics(
            portfolio_id=portfolio_id,
            total_value=round(total_value, 2),
            total_cost=round(total_cost, 2),
            total_pnl=round(total_pnl, 2),
            total_pnl_percent=round(total_pnl_pct, 4),
            positions=position_analytics,
            allocation={"by_type": by_type, "by_sector": by_sector},
            cached=False,
            calculated_at=datetime.now(timezone.utc),
        )

        await self._cache.set_json(
            cache_key, analytics.model_dump(mode="json"), settings.cache_ttl_analytics
        )
        return analytics

    async def get_risk_metrics(
        self, portfolio_id: int, force_refresh: bool = False
    ) -> RiskMetrics:
        cache_key = f"portfolio:{portfolio_id}:risk"

        if not force_refresh:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                cached["cached"] = True
                return RiskMetrics(**cached)

        analytics = await self.get_portfolio_analytics(portfolio_id)

        # Weighted beta
        weighted_beta: Optional[float] = None
        beta_sum = 0.0
        weight_sum = 0.0
        for pos in analytics.positions:
            try:
                fund = await self._broker.get_fundamentals(pos.instrument_uid)
                beta = fund.get("beta")
                if beta is not None:
                    beta_sum += beta * pos.weight
                    weight_sum += pos.weight
            except Exception:
                pass
        if weight_sum > 0:
            weighted_beta = round(beta_sum / weight_sum, 4)

        risk = RiskMetrics(
            portfolio_id=portfolio_id,
            weighted_beta=weighted_beta,
            sharpe_ratio=None,
            sortino_ratio=None,
            max_drawdown=None,
            cached=False,
            calculated_at=datetime.now(timezone.utc),
        )

        await self._cache.set_json(
            cache_key, risk.model_dump(mode="json"), settings.cache_ttl_analytics
        )
        return risk
