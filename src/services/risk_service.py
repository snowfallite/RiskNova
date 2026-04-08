"""
RiskService — computes advanced portfolio risk metrics.

Metrics computed:
- Beta (vs IMOEX benchmark, historical regression)
- Historical VaR 95%/99%, Parametric VaR 95%, CVaR 95%
- Sharpe ratio, Sortino ratio, Max Drawdown
- Correlation matrix
- Efficient frontier (Monte Carlo, 500 portfolios)
- Concentration risk (positions > 15% weight)

All heavy calculations are cached in Redis for 24 h.
"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx
import numpy as np

from src.services.broker_api_service import BrokerApiService
from src.services.analytics_service import AnalyticsService
from src.services.cache_service import CacheService
from src.schemas.analytics import (
    FullRiskMetrics,
    ConcentrationItem,
    CorrelationMatrix,
    FrontierPoint,
)

# ── Constants ────────────────────────────────────────────────────────────────
TRADING_DAYS_YEAR = 252
CONCENTRATION_WARN_PCT = 15.0    # warn if single position weight > 15%
HISTORY_DAYS = 365               # look-back window
FRONTIER_N = 500                 # Monte Carlo portfolio count
CACHE_TTL = 86_400               # 24 h cache for heavy calculations
CBR_RATE_CACHE_TTL = 21_600      # 6 h cache for CBR key rate
_CBR_FALLBACK = 0.21             # fallback if CBR unreachable


async def _fetch_cbr_key_rate(cache: CacheService) -> float:
    """
    Fetch current CBR key rate from cbr.ru/hd_base/KeyRate/.
    Result is cached in Redis for 6 hours.
    Returns decimal form, e.g. 0.21 for 21%.
    """
    cache_key = "cbr:key_rate"
    cached = await cache.get_json(cache_key)
    if cached is not None:
        return float(cached)

    rate = _CBR_FALLBACK
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://www.cbr.ru/hd_base/KeyRate/",
                headers={"User-Agent": "Mozilla/5.0"},
            )
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, "html.parser")
        table = soup.select_one("table.data")
        if table:
            for row in table.select("tr")[1:4]:
                cells = row.find_all("td")
                if len(cells) >= 2:
                    raw = (
                        cells[1].text.strip()
                        .replace("\xa0", "")
                        .replace("\u00a0", "")
                        .replace(" ", "")
                        .replace(",", ".")
                    )
                    try:
                        val = float(raw)
                        if 1.0 < val < 50.0:
                            rate = val / 100.0
                            break
                    except ValueError:
                        continue
    except Exception:
        pass

    await cache.set_json(cache_key, rate, CBR_RATE_CACHE_TTL)
    return rate

# MOEX ISS IMOEX benchmark URL
_IMOEX_URL = (
    "https://iss.moex.com/iss/engines/stock/markets/index/securities"
    "/IMOEX/candles.json"
)


class RiskService:
    def __init__(
        self,
        broker: BrokerApiService,
        analytics: AnalyticsService,
        cache: CacheService,
    ) -> None:
        self._broker = broker
        self._analytics = analytics
        self._cache = cache

    # ── Public entry point ───────────────────────────────────────────────────

    async def get_full_risk_metrics(
        self, portfolio_id: int, force_refresh: bool = False
    ) -> FullRiskMetrics:
        cache_key = f"portfolio:{portfolio_id}:full_risk"

        if not force_refresh:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                cached["cached"] = True
                return FullRiskMetrics(**cached)

        result = await self._compute(portfolio_id)
        await self._cache.set_json(
            cache_key, result.model_dump(mode="json"), CACHE_TTL
        )
        return result

    # ── Core computation ─────────────────────────────────────────────────────

    async def _compute(self, portfolio_id: int) -> FullRiskMetrics:
        now = datetime.now(timezone.utc)
        from_dt = now - timedelta(days=HISTORY_DAYS + 30)  # extra buffer

        # 0. Fetch CBR key rate (cached 6h)
        risk_free_annual = await _fetch_cbr_key_rate(self._cache)
        risk_free_daily = risk_free_annual / TRADING_DAYS_YEAR

        # 1. Get current portfolio analytics (positions + weights)
        pa = await self._analytics.get_portfolio_analytics(portfolio_id)
        positions = pa.positions
        if not positions:
            return FullRiskMetrics(
                portfolio_id=portfolio_id,
                cached=False,
                calculated_at=now,
                risk_free_rate=risk_free_annual,
            )

        weights = np.array([p.weight / 100.0 for p in positions])
        tickers = [p.ticker or p.instrument_uid[:8] for p in positions]
        names = [p.name for p in positions]

        # 2. Concentration risk (simple — based on current weights)
        concentration = [
            ConcentrationItem(
                ticker=tickers[i],
                name=names[i],
                weight=round(float(weights[i] * 100), 2),
                warning=weights[i] * 100 > CONCENTRATION_WARN_PCT,
            )
            for i in np.argsort(-weights)  # descending
        ]

        # 3. Fetch historical returns for each position
        returns_list: list[np.ndarray] = []
        valid_indices: list[int] = []

        candle_tasks = [
            self._fetch_returns(p.instrument_uid, from_dt, now)
            for p in positions
        ]
        raw_returns = await asyncio.gather(*candle_tasks, return_exceptions=True)

        for i, r in enumerate(raw_returns):
            if isinstance(r, Exception) or r is None or len(r) < 20:
                continue
            returns_list.append(r)
            valid_indices.append(i)

        if not returns_list:
            return FullRiskMetrics(
                portfolio_id=portfolio_id,
                concentration=concentration,
                cached=False,
                calculated_at=now,
                risk_free_rate=risk_free_annual,
            )

        # 4. Align time series to common length (minimum)
        min_len = min(len(r) for r in returns_list)
        aligned = np.column_stack([r[-min_len:] for r in returns_list])  # (T, N)
        valid_weights = weights[valid_indices]
        valid_weights = valid_weights / valid_weights.sum()  # re-normalize

        # 5. Portfolio returns
        port_returns = aligned @ valid_weights  # (T,)

        # 6. Fetch benchmark (IMOEX)
        bench_returns = await self._fetch_imoex_returns(from_dt, now)

        # 7. Calculate metrics
        beta = self._calc_beta(port_returns, bench_returns, min_len)
        var95, var99, cvar95 = self._calc_var(port_returns)
        pvar95 = self._calc_parametric_var(port_returns, 0.95)
        sharpe = self._calc_sharpe(port_returns, risk_free_daily)
        sortino = self._calc_sortino(port_returns, risk_free_daily)
        mdd = self._calc_max_drawdown(port_returns)
        ann_ret = float(np.mean(port_returns)) * TRADING_DAYS_YEAR * 100
        ann_vol = float(np.std(port_returns, ddof=1)) * np.sqrt(TRADING_DAYS_YEAR) * 100

        # 8. Correlation matrix (only if ≥2 valid positions)
        correlation: Optional[CorrelationMatrix] = None
        if aligned.shape[1] >= 2:
            corr = np.corrcoef(aligned.T)
            valid_tickers = [tickers[i] for i in valid_indices]
            correlation = CorrelationMatrix(
                tickers=valid_tickers,
                matrix=[[round(float(v), 3) for v in row] for row in corr],
            )

        # 9. Efficient frontier (Monte Carlo)
        frontier_points, current_point, best_sharpe_point = self._calc_frontier(
            aligned, valid_weights, risk_free_annual
        )

        return FullRiskMetrics(
            portfolio_id=portfolio_id,
            portfolio_beta=beta,
            var_95=var95,
            var_99=var99,
            var_parametric_95=pvar95,
            cvar_95=cvar95,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            max_drawdown=mdd,
            annual_return=round(ann_ret, 2),
            annual_volatility=round(ann_vol, 2),
            concentration=concentration,
            correlation=correlation,
            frontier_points=frontier_points,
            current_point=current_point,
            best_sharpe_point=best_sharpe_point,
            cached=False,
            calculated_at=now,
            data_days=min_len,
            risk_free_rate=risk_free_annual,
        )

    # ── Data fetchers ─────────────────────────────────────────────────────────

    async def _fetch_returns(
        self, uid: str, from_dt: datetime, to_dt: datetime
    ) -> Optional[np.ndarray]:
        """Fetch daily close prices via T-Invest API and return log returns."""
        try:
            candles = await self._broker.get_candles_by_uid(
                uid, from_dt, to_dt, interval="1d"
            )
            closes = np.array(
                [c["close"] for c in candles if c.get("close", 0) > 0],
                dtype=np.float64,
            )
            if len(closes) < 21:
                return None
            return np.diff(np.log(closes))
        except Exception:
            return None

    async def _fetch_imoex_returns(
        self, from_dt: datetime, to_dt: datetime
    ) -> Optional[np.ndarray]:
        """Fetch IMOEX daily candles from MOEX ISS."""
        try:
            params = {
                "from": from_dt.strftime("%Y-%m-%d"),
                "till": to_dt.strftime("%Y-%m-%d"),
                "interval": 24,
                "iss.meta": "off",
                "candles.columns": "close",
            }
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(_IMOEX_URL, params=params)
                resp.raise_for_status()
                data = resp.json()

            rows = data.get("candles", {}).get("data", [])
            closes = np.array([r[0] for r in rows if r[0]], dtype=np.float64)
            if len(closes) < 21:
                return None
            return np.diff(np.log(closes))
        except Exception:
            return None

    # ── Math helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _calc_beta(
        port_ret: np.ndarray,
        bench_ret: Optional[np.ndarray],
        n: int,
    ) -> Optional[float]:
        if bench_ret is None or len(bench_ret) < 20:
            return None
        # Align lengths
        mn = min(len(port_ret), len(bench_ret))
        p = port_ret[-mn:]
        b = bench_ret[-mn:]
        var_b = np.var(b, ddof=1)
        if var_b < 1e-12:
            return None
        cov = np.cov(p, b, ddof=1)[0, 1]
        return round(float(cov / var_b), 4)

    @staticmethod
    def _calc_var(
        returns: np.ndarray,
    ) -> tuple[Optional[float], Optional[float], Optional[float]]:
        """Historical VaR 95%, 99%, CVaR 95% as % of portfolio value."""
        if len(returns) < 20:
            return None, None, None
        sorted_r = np.sort(returns)
        n = len(sorted_r)
        idx95 = max(0, int(np.floor((1 - 0.95) * n)) - 1)
        idx99 = max(0, int(np.floor((1 - 0.99) * n)) - 1)
        var95 = round(float(sorted_r[idx95]) * 100, 3)
        var99 = round(float(sorted_r[idx99]) * 100, 3)
        # CVaR = mean of all returns worse than VaR95
        tail = sorted_r[:idx95 + 1]
        cvar95 = round(float(np.mean(tail)) * 100, 3) if len(tail) > 0 else var95
        return var95, var99, cvar95

    @staticmethod
    def _calc_parametric_var(returns: np.ndarray, confidence: float) -> Optional[float]:
        """Parametric (normal) VaR at given confidence level, as % of portfolio."""
        if len(returns) < 20:
            return None
        mu = np.mean(returns)
        sigma = np.std(returns, ddof=1)
        # Z-score for confidence level
        z_map = {0.95: 1.645, 0.99: 2.326}
        z = z_map.get(confidence, 1.645)
        var = -(mu - z * sigma)
        return round(float(var) * 100, 3)

    @staticmethod
    def _calc_sharpe(returns: np.ndarray, rfr_daily: float) -> Optional[float]:
        if len(returns) < 20:
            return None
        excess = returns - rfr_daily
        sigma = np.std(excess, ddof=1)
        if sigma < 1e-12:
            return None
        sharpe_daily = np.mean(excess) / sigma
        return round(float(sharpe_daily * np.sqrt(TRADING_DAYS_YEAR)), 4)

    @staticmethod
    def _calc_sortino(returns: np.ndarray, rfr_daily: float) -> Optional[float]:
        if len(returns) < 20:
            return None
        excess = returns - rfr_daily
        downside = excess[excess < 0]
        if len(downside) == 0:
            return None
        sigma_down = np.sqrt(np.mean(downside ** 2))
        if sigma_down < 1e-12:
            return None
        sortino_daily = np.mean(excess) / sigma_down
        return round(float(sortino_daily * np.sqrt(TRADING_DAYS_YEAR)), 4)

    @staticmethod
    def _calc_max_drawdown(returns: np.ndarray) -> Optional[float]:
        if len(returns) < 5:
            return None
        equity = np.exp(np.cumsum(returns))
        peak = np.maximum.accumulate(equity)
        drawdown = (equity - peak) / peak
        mdd = float(np.min(drawdown)) * 100
        return round(mdd, 3)

    @staticmethod
    def _calc_frontier(
        aligned: np.ndarray,
        current_weights: np.ndarray,
        risk_free_annual: float,
    ) -> tuple[list[FrontierPoint], Optional[FrontierPoint], Optional[FrontierPoint]]:
        """Monte Carlo efficient frontier: FRONTIER_N random portfolios.
        Returns (frontier_points, current_point, best_sharpe_point).
        """
        rf_ann_pct = risk_free_annual * 100
        T, N = aligned.shape
        if N < 2 or T < 20:
            ann_ret = float(np.mean(aligned[:, 0])) * TRADING_DAYS_YEAR * 100
            ann_vol = float(np.std(aligned[:, 0], ddof=1)) * np.sqrt(TRADING_DAYS_YEAR) * 100
            rfr_daily = risk_free_annual / TRADING_DAYS_YEAR
            excess_daily = aligned[:, 0] - rfr_daily
            sr = (float(np.mean(excess_daily)) / float(np.std(excess_daily, ddof=1)) * np.sqrt(TRADING_DAYS_YEAR)) if np.std(excess_daily) > 1e-12 else 0
            cp = FrontierPoint(risk=round(ann_vol, 2), ret=round(ann_ret, 2), sharpe=round(sr, 4))
            return [], cp, None

        rng = np.random.default_rng(42)
        points: list[FrontierPoint] = []

        mean_daily = np.mean(aligned, axis=0)   # (N,)
        cov_daily = np.cov(aligned.T, ddof=1)   # (N,N)

        for _ in range(FRONTIER_N):
            w = rng.dirichlet(np.ones(N))
            p_ret = float(w @ mean_daily) * TRADING_DAYS_YEAR * 100
            p_vol = float(np.sqrt(w @ cov_daily @ w)) * np.sqrt(TRADING_DAYS_YEAR) * 100
            sr = (p_ret - rf_ann_pct) / p_vol if p_vol > 0 else 0.0
            points.append(FrontierPoint(risk=round(p_vol, 2), ret=round(p_ret, 2), sharpe=round(sr, 4)))

        # Best Sharpe among random portfolios
        best_sharpe_point: Optional[FrontierPoint] = max(points, key=lambda p: p.sharpe) if points else None

        # Current portfolio point
        cp_ret = float(current_weights @ mean_daily) * TRADING_DAYS_YEAR * 100
        cp_vol = float(np.sqrt(current_weights @ cov_daily @ current_weights)) * np.sqrt(TRADING_DAYS_YEAR) * 100
        cp_sr = (cp_ret - rf_ann_pct) / cp_vol if cp_vol > 0 else 0.0
        current_point = FrontierPoint(
            risk=round(cp_vol, 2),
            ret=round(cp_ret, 2),
            sharpe=round(cp_sr, 4),
        )

        return points, current_point, best_sharpe_point
