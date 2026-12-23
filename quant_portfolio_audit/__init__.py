"""Quantitative portfolio audit toolkit (not investment advice)."""
from .core import (  # noqa: F401
    backtest_fixed_weights, concentration, correlation, covariance,
    diversification_ratio, efficient_frontier, kelly_fraction, max_drawdown,
    max_sharpe, min_variance, performance_metrics, read_holdings, read_prices,
    risk_contributions, risk_parity, simple_returns, var_cvar, walk_forward,
)
__version__ = "0.1.0"
