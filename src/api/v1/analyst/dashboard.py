"""
Dashboard endpoints:
- GET /dashboard/stats  — total counts + AUM (cost-basis)
- GET /dashboard/aum-history — monthly AUM aggregation
- GET /dashboard/imoex  — IMOEX daily candles (MOEX ISS proxy)
"""
import httpx
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.user import Employee
from src.models.client import Client
from src.models.portfolio import Portfolio, PortfolioPosition
from src.models.ai_chat import AiChatSession
from src.api.deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

MOEX_ISS_URL = (
    "https://iss.moex.com/iss/engines/stock/markets/index/securities"
    "/IMOEX/candles.json"
)

# ── Market symbols config ─────────────────────────────────────────────────────
_MARKET_CFG: dict[str, dict] = {
    "RGBI": {
        "url": "https://iss.moex.com/iss/engines/stock/markets/index/securities/RGBI/candles.json",
        "label": "RGBI",
        "desc": "Индекс государственных облигаций",
    },
    "GLDRUB_TOM": {
        "url": "https://iss.moex.com/iss/engines/currency/markets/selt/securities/GLDRUB_TOM/candles.json",
        "label": "Золото (GLDRUB_TOM)",
        "desc": "Золото в рублях",
    },
    "BRENT": {
        "futures_prefix": "BR",
        "label": "Brent",
        "desc": "Нефть марки Brent",
    },
    "NG": {
        "futures_prefix": "NG",
        "label": "Природный газ",
        "desc": "Природный газ",
    },
}

_FUTURES_SECURITIES_URL = (
    "https://iss.moex.com/iss/engines/futures/markets/forts/securities.json"
)
_FUTURES_CANDLES_URL = (
    "https://iss.moex.com/iss/engines/futures/markets/forts"
    "/boards/RFUD/securities/{symbol}/candles.json"
)


async def _find_active_futures(client: httpx.AsyncClient, prefix: str) -> str | None:
    """Return the nearest active futures contract SECID for given prefix (BR, NG)."""
    today = datetime.now(timezone.utc).date()
    try:
        resp = await client.get(
            _FUTURES_SECURITIES_URL,
            params={"securities.columns": "SECID,LASTTRADEDATE", "limit": 500, "iss.meta": "off"},
        )
        resp.raise_for_status()
        block = resp.json().get("securities", {})
        cols = block.get("columns", [])
        rows = block.get("data", [])
        si, di = cols.index("SECID"), cols.index("LASTTRADEDATE")

        candidates: list[tuple[object, str]] = []
        for row in rows:
            secid, last_str = row[si], row[di]
            if secid and str(secid).startswith(prefix) and last_str:
                try:
                    last = datetime.strptime(last_str, "%Y-%m-%d").date()
                    if last >= today:
                        candidates.append((last, secid))
                except ValueError:
                    pass

        if not candidates:
            return None
        candidates.sort()
        return candidates[0][1]
    except Exception:
        return None


def _parse_candles(raw: dict, prev_close: float | None = None) -> list[dict]:
    block = raw.get("candles", {})
    cols: list[str] = block.get("columns", [])
    data: list[list] = block.get("data", [])
    if not cols or not data:
        return []
    ci = {n: i for i, n in enumerate(cols)}
    result = []
    for row in data:
        try:
            open_v = float(row[ci["open"]])
            close_v = float(row[ci["close"]])
            high_v = float(row[ci["high"]])
            low_v = float(row[ci["low"]])
            date_str = str(row[ci["begin"]])[:10]
            change_pct = None
            if prev_close and prev_close != 0:
                change_pct = round((close_v - prev_close) / prev_close * 100, 2)
            prev_close = close_v
            result.append({
                "date": date_str,
                "open": round(open_v, 4),
                "close": round(close_v, 4),
                "high": round(high_v, 4),
                "low": round(low_v, 4),
                "change_pct": change_pct,
            })
        except (IndexError, KeyError, TypeError, ValueError):
            continue
    return result


@router.get("/stats")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """Return total clients, portfolios, AUM (cost-basis) and AI sessions."""
    client_count = (await db.execute(select(func.count(Client.id)))).scalar() or 0
    portfolio_count = (await db.execute(select(func.count(Portfolio.id)))).scalar() or 0
    ai_session_count = (await db.execute(select(func.count(AiChatSession.id)))).scalar() or 0

    # AUM = sum(quantity * avg_cost) across all positions
    res = await db.execute(
        select(
            func.coalesce(func.sum(PortfolioPosition.quantity * PortfolioPosition.avg_cost), 0)
        )
    )
    aum = float(res.scalar() or 0)

    return {
        "clients": client_count,
        "portfolios": portfolio_count,
        "ai_sessions": ai_session_count,
        "aum": aum,
    }


@router.get("/aum-history")
async def get_aum_history(
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """
    Build a monthly AUM history from portfolio creation dates.
    For each month a new portfolio was created, we add its cost basis
    to a running total. Returns list of {month, aum} going back 24 months max.
    """
    # Load all portfolios with their positions
    res = await db.execute(select(Portfolio))
    portfolios = res.scalars().all()

    if not portfolios:
        return {"history": []}

    portfolio_ids = [p.id for p in portfolios]
    portfolio_cost: dict[int, float] = defaultdict(float)

    if portfolio_ids:
        res = await db.execute(
            select(PortfolioPosition).where(
                PortfolioPosition.portfolio_id.in_(portfolio_ids)
            )
        )
        for pos in res.scalars().all():
            portfolio_cost[pos.portfolio_id] += pos.quantity * pos.avg_cost

    # Group portfolio cost additions by month
    month_additions: dict[str, float] = defaultdict(float)
    earliest = datetime.now(timezone.utc)

    for p in portfolios:
        created = p.created_date
        if created:
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            if created < earliest:
                earliest = created
            month_key = created.strftime("%Y-%m")
            month_additions[month_key] += portfolio_cost.get(p.id, 0.0)

    # Generate months from earliest portfolio to now
    now = datetime.now(timezone.utc)
    months = []
    cur = earliest.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    while cur <= now:
        months.append(cur.strftime("%Y-%m"))
        # Next month
        if cur.month == 12:
            cur = cur.replace(year=cur.year + 1, month=1)
        else:
            cur = cur.replace(month=cur.month + 1)

    # Build cumulative AUM
    history = []
    running = 0.0
    for m in months[-24:]:  # last 24 months
        running += month_additions.get(m, 0.0)
        history.append({
            "month": m,
            "label": _month_label(m),
            "aum": round(running, 2),
        })

    return {"history": history}


@router.get("/market")
async def get_market_candles(
    symbol: str = Query(..., description="RGBI | GLDRUB_TOM | BRENT | NG"),
    days: int = Query(default=90, ge=7, le=365),
    _: Employee = Depends(get_current_user),
):
    """
    Return daily OHLC candles for a given market symbol from MOEX ISS.
    Brent and NG use dynamic active-contract lookup.
    """
    cfg = _MARKET_CFG.get(symbol.upper())
    if cfg is None:
        raise HTTPException(status_code=400, detail=f"Unknown symbol: {symbol}")

    till = datetime.now(timezone.utc).date()
    frm = till - timedelta(days=days)
    params = {"from": str(frm), "till": str(till), "interval": 24, "iss.meta": "off"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if "futures_prefix" in cfg:
                contract = await _find_active_futures(client, cfg["futures_prefix"])
                if not contract:
                    raise HTTPException(status_code=502, detail=f"No active {symbol} futures found on MOEX")
                url = _FUTURES_CANDLES_URL.format(symbol=contract)
            else:
                url = cfg["url"]

            resp = await client.get(url, params=params)
            resp.raise_for_status()
            candles = _parse_candles(resp.json())

    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="MOEX ISS timeout")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MOEX ISS error: {e}")

    return {
        "symbol": symbol,
        "label": cfg["label"],
        "desc": cfg["desc"],
        "candles": candles,
    }


def _month_label(ym: str) -> str:
    MONTHS_RU = [
        "", "Янв", "Фев", "Мар", "Апр", "Май", "Июн",
        "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек",
    ]
    try:
        y, m = ym.split("-")
        return f"{MONTHS_RU[int(m)]} {y[2:]}"
    except Exception:
        return ym


@router.get("/imoex")
async def get_imoex(
    days: int = Query(default=90, ge=7, le=365),
    _: Employee = Depends(get_current_user),
):
    """
    Proxy MOEX ISS API for IMOEX index daily candles.
    Returns list of {date, open, close, high, low, change_pct}.
    """
    till = datetime.now(timezone.utc).date()
    frm = till - timedelta(days=days)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                MOEX_ISS_URL,
                params={
                    "from": str(frm),
                    "till": str(till),
                    "interval": 24,
                    "iss.meta": "off",
                    "lang": "ru",
                },
            )
            resp.raise_for_status()
            raw = resp.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="MOEX ISS API timeout")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MOEX ISS API error: {e}")

    candles_block = raw.get("candles", {})
    columns: list[str] = candles_block.get("columns", [])
    data: list[list] = candles_block.get("data", [])

    if not columns or not data:
        return {"candles": []}

    col_idx = {name: i for i, name in enumerate(columns)}

    result = []
    prev_close: float | None = None
    for row in data:
        try:
            open_v = row[col_idx["open"]]
            close_v = row[col_idx["close"]]
            high_v = row[col_idx["high"]]
            low_v = row[col_idx["low"]]
            begin: str = row[col_idx["begin"]]  # "2025-01-03 10:00:00"
            date_str = begin[:10]

            change_pct = None
            if prev_close and prev_close != 0:
                change_pct = round((close_v - prev_close) / prev_close * 100, 2)
            prev_close = close_v

            result.append({
                "date": date_str,
                "open": round(open_v, 2),
                "close": round(close_v, 2),
                "high": round(high_v, 2),
                "low": round(low_v, 2),
                "change_pct": change_pct,
            })
        except (IndexError, KeyError, TypeError):
            continue

    return {"candles": result}
