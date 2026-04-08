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


class ConcentrationItem(BaseModel):
    ticker: str
    name: str
    weight: float
    warning: bool  # True if weight > 15%


class CorrelationMatrix(BaseModel):
    tickers: list[str]
    matrix: list[list[float]]  # NxN


class FrontierPoint(BaseModel):
    risk: float     # annualized std, %
    ret: float      # annualized return, %
    sharpe: float


class FullRiskMetrics(BaseModel):
    portfolio_id: int

    # Market risk
    portfolio_beta: Optional[float] = None

    # VaR / CVaR (expressed as % of portfolio value, negative = loss)
    var_95: Optional[float] = None          # Historical VaR 95%
    var_99: Optional[float] = None          # Historical VaR 99%
    var_parametric_95: Optional[float] = None  # Parametric VaR 95%
    cvar_95: Optional[float] = None         # Expected Shortfall 95%

    # Return/risk ratios
    sharpe_ratio: Optional[float] = None
    sortino_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None    # negative %

    # Annualized portfolio stats
    annual_return: Optional[float] = None   # %
    annual_volatility: Optional[float] = None  # %

    # Concentration risk
    concentration: list[ConcentrationItem] = []

    # Correlation matrix between positions
    correlation: Optional[CorrelationMatrix] = None

    # Efficient frontier (Monte Carlo)
    frontier_points: list[FrontierPoint] = []
    current_point: Optional[FrontierPoint] = None
    best_sharpe_point: Optional[FrontierPoint] = None  # max-Sharpe random portfolio

    # Meta
    cached: bool = False
    calculated_at: datetime
    data_days: int = 0  # actual days of historical data used
    risk_free_rate: float = 0.21  # annualized, e.g. 0.21 = 21%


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
