from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class PositionAnalytics(BaseModel):
    instrument_uid: str
    ticker: str = ""
    name: str = ""
    quantity: int
    avg_cost: float
    current_price: float
    position_value: float
    pnl: float
    pnl_percent: float
    weight: float  # % of portfolio


class AllocationByType(BaseModel):
    shares: float = 0.0
    bonds: float = 0.0
    etf: float = 0.0
    futures: float = 0.0
    currency: float = 0.0
    other: float = 0.0


class PortfolioAnalytics(BaseModel):
    portfolio_id: int
    total_value: float
    total_cost: float
    total_pnl: float
    total_pnl_percent: float
    positions: list[PositionAnalytics]
    allocation: dict
    cached: bool = False
    calculated_at: datetime


class RiskMetrics(BaseModel):
    portfolio_id: int
    weighted_beta: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    sortino_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None
    cached: bool = False
    calculated_at: datetime


class CandleData(BaseModel):
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    is_complete: bool = True


class PortfolioChartData(BaseModel):
    portfolio_id: int
    dates: list[str]
    values: list[float]
