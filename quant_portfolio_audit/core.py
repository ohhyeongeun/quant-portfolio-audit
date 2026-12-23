"""Core calculations for quant-portfolio-audit.

Only NumPy is required.  All returns are simple (arithmetic) returns unless a
function explicitly says otherwise.  Annualisation uses ``periods_per_year``
(252 for daily data by default).
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

TRADING_DAYS = 252


# --------------------------------------------------------------------------- IO
def read_prices(path: str | Path) -> tuple[list[str], list[str], np.ndarray]:
    """Read a wide price CSV: first column date, remaining columns tickers."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.reader(fh) if r and any(c.strip() for c in r)]
    if len(rows) < 3:
        raise ValueError("price CSV needs a header and at least two data rows")
    tickers = [c.strip() for c in rows[0][1:]]
    if not tickers or len(set(tickers)) != len(tickers):
        raise ValueError("price CSV ticker columns must be non-empty and unique")
    dates: list[str] = []
    values: list[list[float]] = []
    for row in rows[1:]:
        if len(row) != len(tickers) + 1:
            raise ValueError(f"price row has wrong width: {row!r}")
        dates.append(row[0].strip())
        vals = [float(x) for x in row[1:]]
        if any((not math.isfinite(v)) or v <= 0 for v in vals):
            raise ValueError("prices must be positive finite numbers")
        values.append(vals)
    return dates, tickers, np.asarray(values, dtype=float)


def read_holdings(path: str | Path, tickers: Sequence[str]) -> np.ndarray:
    """Read holdings CSV and return normalised weights aligned to ``tickers``.

    Accepted columns: ``ticker`` plus one of ``weight``, ``value``, or
    ``shares`` together with ``price``.  Tickers absent from the file get 0.
    """
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("holdings CSV is empty")
        fields = {f.strip().lower(): f for f in reader.fieldnames}
        if "ticker" not in fields:
            raise ValueError("holdings CSV needs a 'ticker' column")
        raw: dict[str, float] = {}
        for row in reader:
            ticker = str(row[fields["ticker"]]).strip()
            if not ticker:
                continue
            if "weight" in fields and str(row[fields["weight"]]).strip():
                amount = float(row[fields["weight"]])
            elif "value" in fields and str(row[fields["value"]]).strip():
                amount = float(row[fields["value"]])
            elif "shares" in fields and "price" in fields:
                amount = float(row[fields["shares"]]) * float(row[fields["price"]])
            else:
                raise ValueError("holdings need weight, value, or shares+price")
            if not math.isfinite(amount) or amount < 0:
                raise ValueError("holding amounts must be finite and non-negative")
            raw[ticker] = raw.get(ticker, 0.0) + amount
    unknown = set(raw) - set(tickers)
    if unknown:
        raise ValueError(f"holdings tickers missing from prices: {sorted(unknown)}")
    w = np.array([raw.get(t, 0.0) for t in tickers], dtype=float)
    if w.sum() <= 0:
        raise ValueError("holdings must sum to a positive amount")
    return w / w.sum()


# ---------------------------------------------------------------------- returns
def simple_returns(prices: np.ndarray) -> np.ndarray:
    prices = np.asarray(prices, dtype=float)
    if prices.ndim != 2 or prices.shape[0] < 2:
        raise ValueError("prices must be a 2-D array with at least two rows")
    return prices[1:] / prices[:-1] - 1.0


def portfolio_returns(returns: np.ndarray, weights: np.ndarray) -> np.ndarray:
    return np.asarray(returns, dtype=float) @ np.asarray(weights, dtype=float)


def annualised_mean(returns: np.ndarray, periods: int = TRADING_DAYS) -> np.ndarray:
    return np.mean(returns, axis=0) * periods


def covariance(returns: np.ndarray, periods: int = TRADING_DAYS,
               shrinkage: float = 0.0) -> np.ndarray:
    """Annualised covariance, optionally shrunk toward scaled identity.

    ``shrinkage`` in [0, 1] is a simple Ledoit-Wolf-style convex blend with
    ``trace(S)/n * I``; it is not the data-driven Ledoit-Wolf intensity.
    """
    if not 0.0 <= shrinkage <= 1.0:
        raise ValueError("shrinkage must be in [0, 1]")
    r = np.asarray(returns, dtype=float)
    if r.shape[0] < 2:
        raise ValueError("need at least two return observations")
    cov = np.cov(r, rowvar=False, ddof=1) * periods
    cov = np.atleast_2d(cov)
    if shrinkage:
        target = np.eye(cov.shape[0]) * (np.trace(cov) / cov.shape[0])
        cov = (1.0 - shrinkage) * cov + shrinkage * target
    return (cov + cov.T) / 2.0


def correlation(returns: np.ndarray) -> np.ndarray:
    cov = covariance(returns, periods=1)
    d = np.sqrt(np.diag(cov))
    if np.any(d == 0):
        raise ValueError("zero-variance asset: correlation undefined")
    return cov / np.outer(d, d)


# ---------------------------------------------------------------------- metrics
def max_drawdown(returns: Sequence[float]) -> float:
    wealth = np.cumprod(1.0 + np.asarray(returns, dtype=float))
    wealth = np.concatenate([[1.0], wealth])
    peak = np.maximum.accumulate(wealth)
    return float(np.min(wealth / peak - 1.0))


def var_cvar(returns: Sequence[float], level: float = 0.95) -> tuple[float, float]:
    """Historical VaR/CVaR as positive loss fractions at ``level`` confidence."""
    if not 0.0 < level < 1.0:
        raise ValueError("level must be in (0, 1)")
    r = np.asarray(returns, dtype=float)
    cutoff = np.quantile(r, 1.0 - level)
    tail = r[r <= cutoff]
    return float(-cutoff), float(-tail.mean()) if tail.size else float(-cutoff)


@dataclass
class Metrics:
    total_return: float
    annual_return: float
    annual_volatility: float
    sharpe: float
    sortino: float
    max_drawdown: float
    var_95: float
    cvar_95: float
    var_99: float
    cvar_99: float
    beta: float | None = None
    alpha_annual: float | None = None
    tracking_error: float | None = None
    information_ratio: float | None = None


def performance_metrics(returns: Sequence[float], risk_free_annual: float = 0.0,
                        periods: int = TRADING_DAYS,
                        benchmark: Sequence[float] | None = None) -> Metrics:
    r = np.asarray(returns, dtype=float)
    if r.size < 2:
        raise ValueError("need at least two returns")
    rf_period = (1.0 + risk_free_annual) ** (1.0 / periods) - 1.0
    excess = r - rf_period
    vol = float(np.std(r, ddof=1) * math.sqrt(periods))
    downside = np.minimum(excess, 0.0)
    downside_dev = float(np.sqrt(np.mean(downside ** 2)) * math.sqrt(periods))
    total = float(np.prod(1.0 + r) - 1.0)
    annual = float((1.0 + total) ** (periods / r.size) - 1.0) if total > -1 else -1.0
    sharpe = float(np.mean(excess) * periods / vol) if vol > 0 else float("nan")
    sortino = (float(np.mean(excess) * periods / downside_dev)
               if downside_dev > 0 else float("nan"))
    v95, c95 = var_cvar(r, 0.95)
    v99, c99 = var_cvar(r, 0.99)
    beta = alpha = te = ir = None
    if benchmark is not None:
        b = np.asarray(benchmark, dtype=float)
        if b.shape != r.shape:
            raise ValueError("benchmark length must match returns")
        var_b = np.var(b, ddof=1)
        if var_b <= 0:
            raise ValueError("benchmark variance is zero")
        beta = float(np.cov(r, b, ddof=1)[0, 1] / var_b)
        alpha = float((np.mean(r) - rf_period - beta * (np.mean(b) - rf_period)) * periods)
        active = r - b
        te = float(np.std(active, ddof=1) * math.sqrt(periods))
        ir = float(np.mean(active) * periods / te) if te > 0 else float("nan")
    return Metrics(total, annual, vol, sharpe, sortino, max_drawdown(r),
                   v95, c95, v99, c99, beta, alpha, te, ir)


def concentration(weights: Sequence[float]) -> dict[str, float]:
    w = np.asarray(weights, dtype=float)
    hhi = float(np.sum(w ** 2))
    return {
        "hhi": hhi,
        "effective_assets": float(1.0 / hhi) if hhi > 0 else float("nan"),
        "max_weight": float(np.max(w)) if w.size else float("nan"),
        "top3_weight": float(np.sum(np.sort(w)[-3:])),
    }


def diversification_ratio(weights: Sequence[float], cov: np.ndarray) -> float:
    """Weighted average asset volatility / portfolio volatility (>= 1)."""
    w = np.asarray(weights, dtype=float)
    asset_vol = np.sqrt(np.diag(cov))
    port_vol = math.sqrt(max(float(w @ cov @ w), 0.0))
    return float(w @ asset_vol / port_vol) if port_vol > 0 else float("nan")


def risk_contributions(weights: Sequence[float], cov: np.ndarray) -> np.ndarray:
    """Fractional contribution of each asset to portfolio volatility."""
    w = np.asarray(weights, dtype=float)
    marginal = cov @ w
    total = float(w @ marginal)
    if total <= 0:
        raise ValueError("portfolio variance must be positive")
    return w * marginal / total


# ------------------------------------------------------------------ optimisation
def project_capped_simplex(v: np.ndarray, upper: np.ndarray) -> np.ndarray:
    """Euclidean projection onto {0 <= w <= upper, sum(w) = 1}."""
    v = np.asarray(v, dtype=float)
    upper = np.asarray(upper, dtype=float)
    if np.sum(upper) < 1.0 - 1e-12:
        raise ValueError("upper bounds are infeasible: they sum to less than 1")
    lo, hi = np.min(v - upper) - 1.0, np.max(v)
    for _ in range(200):
        mid = (lo + hi) / 2.0
        w = np.clip(v - mid, 0.0, upper)
        if w.sum() > 1.0:
            lo = mid
        else:
            hi = mid
    w = np.clip(v - (lo + hi) / 2.0, 0.0, upper)
    # Repair residual on the coordinate with most slack / weight.
    resid = 1.0 - w.sum()
    if abs(resid) > 1e-12:
        idx = int(np.argmax(upper - w)) if resid > 0 else int(np.argmax(w))
        w[idx] = np.clip(w[idx] + resid, 0.0, upper[idx])
    return w / w.sum() if abs(w.sum() - 1.0) > 1e-9 else w


def _minimise(objective_grad, starts: Iterable[np.ndarray], upper: np.ndarray,
              iterations: int = 4000) -> np.ndarray:
    """Projected-gradient minimisation with backtracking (deterministic)."""
    best_w, best_f = None, math.inf
    for start in starts:
        w = project_capped_simplex(np.asarray(start, dtype=float), upper)
        f, g = objective_grad(w)
        step = 1.0
        for _ in range(iterations):
            improved = False
            trial_step = step
            for _bt in range(60):
                cand = project_capped_simplex(w - trial_step * g, upper)
                f_cand, g_cand = objective_grad(cand)
                if f_cand <= f - 1e-14:
                    improved = True
                    break
                trial_step *= 0.5
            if not improved:
                break
            move = np.linalg.norm(cand - w)
            w, f, g = cand, f_cand, g_cand
            step = min(trial_step * 1.5, 1e6)
            if move < 1e-12:
                break
        if f < best_f:
            best_w, best_f = w.copy(), f
    assert best_w is not None
    return best_w


def _starts(n: int, upper: np.ndarray, extra: Sequence[np.ndarray] = ()) -> list[np.ndarray]:
    starts = [np.full(n, 1.0 / n)]
    starts.extend(extra)
    return [project_capped_simplex(s, upper) for s in starts]


def _bounds(n: int, max_weight: float | Sequence[float]) -> np.ndarray:
    upper = (np.full(n, float(max_weight)) if np.isscalar(max_weight)
             else np.asarray(max_weight, dtype=float))
    if upper.shape != (n,) or np.any(upper <= 0) or np.any(upper > 1):
        raise ValueError("max_weight must be in (0, 1] per asset")
    return upper


def min_variance(cov: np.ndarray, max_weight: float | Sequence[float] = 1.0) -> np.ndarray:
    cov = np.asarray(cov, dtype=float)
    upper = _bounds(cov.shape[0], max_weight)
    scale = max(float(np.mean(np.diag(cov))), 1e-12)
    return _minimise(lambda w: (float(w @ cov @ w) / scale, 2.0 * cov @ w / scale),
                     _starts(cov.shape[0], upper), upper)


def max_sharpe(mu: np.ndarray, cov: np.ndarray, risk_free: float = 0.0,
               max_weight: float | Sequence[float] = 1.0) -> np.ndarray:
    mu = np.asarray(mu, dtype=float)
    cov = np.asarray(cov, dtype=float)
    upper = _bounds(mu.size, max_weight)
    excess = mu - risk_free

    def neg_sharpe(w: np.ndarray):
        var = float(w @ cov @ w)
        vol = math.sqrt(max(var, 1e-18))
        num = float(excess @ w)
        grad = -(excess * vol - num * (cov @ w) / vol) / var
        return -num / vol, grad

    extra = [min_variance(cov, upper)]
    return _minimise(neg_sharpe, _starts(mu.size, upper, extra), upper)


def risk_parity(cov: np.ndarray, max_weight: float | Sequence[float] = 1.0) -> np.ndarray:
    """Equal fractional risk contributions (long-only, box constraints).

    Damped fixed-point iteration w_i <- w_i * (b_i / RC_i)^eta with
    projection back onto the capped simplex; converges to equal risk
    contributions when the box constraints do not bind.
    """
    cov = np.asarray(cov, dtype=float)
    n = cov.shape[0]
    upper = _bounds(n, max_weight)
    budget = np.full(n, 1.0 / n)
    inv_vol = 1.0 / np.sqrt(np.diag(cov))
    w = project_capped_simplex(inv_vol / inv_vol.sum(), upper)
    for _ in range(5000):
        rc = risk_contributions(w, cov)
        ratio = np.where(rc > 1e-12, budget / np.maximum(rc, 1e-12), 1.0)
        cand = project_capped_simplex(w * ratio ** 0.5, upper)
        if np.linalg.norm(cand - w) < 1e-13:
            w = cand
            break
        w = cand
    return w


def efficient_frontier(mu: np.ndarray, cov: np.ndarray, points: int = 15,
                       risk_free: float = 0.0,
                       max_weight: float | Sequence[float] = 1.0) -> list[dict]:
    """Trace the frontier via risk-aversion sweep of quadratic utility."""
    mu = np.asarray(mu, dtype=float)
    cov = np.asarray(cov, dtype=float)
    upper = _bounds(mu.size, max_weight)
    excess = mu - risk_free
    out: list[dict] = []
    seen: list[np.ndarray] = []
    for lam in np.concatenate([[0.0], np.logspace(-2, 3, max(points - 1, 1))]):
        def utility(w: np.ndarray, lam: float = float(lam)):
            return (0.5 * lam * float(w @ cov @ w) - float(excess @ w),
                    lam * cov @ w - excess)
        w = _minimise(utility, _starts(mu.size, upper, seen[-1:]), upper,
                      iterations=2000)
        if any(np.linalg.norm(w - s) < 1e-6 for s in seen):
            continue
        seen.append(w)
        out.append({
            "risk_aversion": float(lam),
            "weights": w,
            "expected_return": float(mu @ w),
            "volatility": float(math.sqrt(max(float(w @ cov @ w), 0.0))),
        })
    return sorted(out, key=lambda d: d["volatility"])


def kelly_fraction(mu_excess: float, variance: float, fraction: float = 0.5) -> float:
    """Single-asset / portfolio-level Kelly weight, scaled by ``fraction``.

    f* = mu / sigma^2 for log-wealth growth under a normal approximation.
    Full Kelly is extremely sensitive to mu estimation error; fractional
    Kelly (e.g. 0.5) is the usual practical compromise.
    """
    if variance <= 0:
        raise ValueError("variance must be positive")
    return float(fraction * mu_excess / variance)


# ---------------------------------------------------------------------- backtest
@dataclass
class BacktestResult:
    returns: np.ndarray          # net of transaction costs
    gross_returns: np.ndarray
    weights_history: list[np.ndarray]
    turnover: float              # total one-way turnover
    costs: float                 # total cost drag (sum of per-period costs)
    metrics: Metrics


def backtest_fixed_weights(returns: np.ndarray, target: np.ndarray,
                           rebalance_every: int = 21, cost_rate: float = 0.001,
                           risk_free_annual: float = 0.0,
                           periods: int = TRADING_DAYS) -> BacktestResult:
    """Hold ``target`` weights, rebalancing every ``rebalance_every`` periods.

    Weights drift with asset returns between rebalances.  Transaction cost is
    ``cost_rate`` times one-way turnover at each rebalance (including the
    initial purchase from cash).
    """
    r = np.asarray(returns, dtype=float)
    target = np.asarray(target, dtype=float)
    target = target / target.sum()
    w = np.zeros_like(target)
    net, gross = [], []
    history: list[np.ndarray] = []
    total_turnover = 0.0
    total_cost = 0.0
    for t in range(r.shape[0]):
        cost = 0.0
        if t % rebalance_every == 0:
            turnover = 0.5 * float(np.sum(np.abs(target - w))) if t else 1.0
            # Initial purchase from cash trades the full amount.
            traded = float(np.sum(np.abs(target - w))) / (1.0 if t == 0 else 2.0)
            cost = cost_rate * traded
            total_turnover += turnover
            total_cost += cost
            w = target.copy()
            history.append(w.copy())
        g = float(w @ r[t])
        gross.append(g)
        net.append((1.0 + g) * (1.0 - cost) - 1.0)
        grown = w * (1.0 + r[t])
        w = grown / grown.sum() if grown.sum() > 0 else target.copy()
    net_arr = np.asarray(net)
    return BacktestResult(net_arr, np.asarray(gross), history, total_turnover,
                          total_cost,
                          performance_metrics(net_arr, risk_free_annual, periods))


def walk_forward(returns: np.ndarray, strategy: str = "min_variance",
                 lookback: int = 252, rebalance_every: int = 21,
                 cost_rate: float = 0.001, risk_free_annual: float = 0.0,
                 periods: int = TRADING_DAYS, max_weight: float = 1.0,
                 shrinkage: float = 0.1) -> BacktestResult:
    """Out-of-sample walk-forward: fit on trailing window, hold, repeat.

    The first ``lookback`` observations are used only for estimation, so the
    returned return series starts after them.  No future data enters a fit.
    """
    r = np.asarray(returns, dtype=float)
    if lookback < 10 or r.shape[0] <= lookback:
        raise ValueError("need more observations than the lookback window")
    n = r.shape[1]
    w = np.zeros(n)
    net, gross = [], []
    history: list[np.ndarray] = []
    total_turnover = 0.0
    total_cost = 0.0
    for t in range(lookback, r.shape[0]):
        cost = 0.0
        if (t - lookback) % rebalance_every == 0:
            window = r[t - lookback:t]
            mu = annualised_mean(window, periods)
            cov = covariance(window, periods, shrinkage=shrinkage)
            if strategy == "min_variance":
                target = min_variance(cov, max_weight)
            elif strategy == "max_sharpe":
                target = max_sharpe(mu, cov, risk_free_annual, max_weight)
            elif strategy == "risk_parity":
                target = risk_parity(cov, max_weight)
            elif strategy == "equal":
                target = np.full(n, 1.0 / n)
            else:
                raise ValueError(f"unknown strategy: {strategy}")
            traded = float(np.sum(np.abs(target - w))) / (1.0 if not history else 2.0)
            turnover = 1.0 if not history else traded
            cost = cost_rate * traded
            total_turnover += turnover
            total_cost += cost
            w = target
            history.append(w.copy())
        g = float(w @ r[t])
        gross.append(g)
        net.append((1.0 + g) * (1.0 - cost) - 1.0)
        grown = w * (1.0 + r[t])
        w = grown / grown.sum() if grown.sum() > 0 else w
    net_arr = np.asarray(net)
    return BacktestResult(net_arr, np.asarray(gross), history, total_turnover,
                          total_cost,
                          performance_metrics(net_arr, risk_free_annual, periods))
