import math
from typing import Optional
import numpy as np


def calculate_sharpe_ratio(
    returns: list[float],
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252,
) -> Optional[float]:
    """
    Calculate annualized Sharpe ratio.
    returns: list of periodic returns (e.g. daily)
    risk_free_rate: annualized risk-free rate
    """
    if len(returns) < 2:
        return None
    arr = np.array(returns)
    excess = arr - risk_free_rate / periods_per_year
    std = np.std(excess, ddof=1)
    if std == 0:
        return None
    return float(np.mean(excess) / std * math.sqrt(periods_per_year))


def calculate_sortino_ratio(
    returns: list[float],
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252,
) -> Optional[float]:
    """Sortino ratio — penalizes only downside volatility."""
    if len(returns) < 2:
        return None
    arr = np.array(returns)
    excess = arr - risk_free_rate / periods_per_year
    downside = excess[excess < 0]
    if len(downside) == 0:
        return None
    downside_std = math.sqrt(np.mean(downside ** 2))
    if downside_std == 0:
        return None
    return float(np.mean(excess) / downside_std * math.sqrt(periods_per_year))


def calculate_max_drawdown(returns: list[float]) -> Optional[float]:
    """Calculate maximum drawdown as a fraction (e.g. -0.25 = -25%)."""
    if len(returns) < 2:
        return None
    cumulative = np.cumprod(1 + np.array(returns))
    peak = np.maximum.accumulate(cumulative)
    drawdowns = (cumulative - peak) / peak
    return float(np.min(drawdowns))


def interpret_sharpe(value: float) -> str:
    if value >= 2.0:
        return "Отличный показатель риск-adjusted доходности"
    elif value >= 1.0:
        return "Хороший показатель риск-adjusted доходности"
    elif value >= 0.5:
        return "Приемлемый показатель риск-adjusted доходности"
    else:
        return "Низкий показатель риск-adjusted доходности"


def interpret_max_drawdown(value: float) -> str:
    pct = abs(value * 100)
    if pct < 5:
        return "Минимальные просадки — низкий риск"
    elif pct < 15:
        return "Умеренные просадки — средний риск"
    elif pct < 30:
        return "Значительные просадки — высокий риск"
    else:
        return "Экстремальные просадки — очень высокий риск"
