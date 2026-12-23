"""Command-line interface: audit / optimize / backtest."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from .core import (annualised_mean, backtest_fixed_weights, covariance,
                   max_sharpe, min_variance, read_holdings, read_prices,
                   risk_parity, simple_returns, walk_forward)
from .report import build_audit, render_html, render_markdown, save_charts


def _load(args):
    dates, tickers, prices = read_prices(args.prices)
    benchmark = None
    bench_name = getattr(args, "benchmark", None)
    if bench_name:
        if bench_name not in tickers:
            raise SystemExit(f"benchmark column not found: {bench_name}")
        idx = tickers.index(bench_name)
        bench_prices = prices[:, idx]
        keep = [i for i in range(len(tickers)) if i != idx]
        tickers = [tickers[i] for i in keep]
        prices = prices[:, keep]
        benchmark = simple_returns(bench_prices.reshape(-1, 1)).ravel()
    returns = simple_returns(prices)
    weights = read_holdings(args.holdings, tickers) if args.holdings else \
        np.full(len(tickers), 1.0 / len(tickers))
    return dates, tickers, returns, weights, benchmark, bench_name


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--prices", required=True, help="wide price CSV (date,ticker,...)")
    p.add_argument("--holdings", help="holdings CSV (ticker,weight|value|shares+price)")
    p.add_argument("--benchmark", help="benchmark column name inside the price CSV")
    p.add_argument("--risk-free", type=float, default=0.0, help="annual risk-free rate")
    p.add_argument("--periods", type=int, default=252, help="periods per year")
    p.add_argument("--max-weight", type=float, default=1.0, help="per-asset cap (0,1]")
    p.add_argument("--shrinkage", type=float, default=0.1,
                   help="covariance shrinkage toward scaled identity [0,1]")


def cmd_audit(args) -> int:
    dates, tickers, returns, weights, benchmark, bench_name = _load(args)
    audit = build_audit(dates, tickers, returns, weights, benchmark, bench_name,
                        args.risk_free, args.periods, args.max_weight,
                        args.shrinkage)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(render_markdown(audit), encoding="utf-8")
    (out / "report.html").write_text(render_html(audit), encoding="utf-8")
    charts = save_charts(audit, out) if args.charts else []
    m = audit["metrics"]
    print(f"period {dates[0]}..{dates[-1]}  assets={len(tickers)}")
    print(f"CAGR {m.annual_return:.2%}  vol {m.annual_volatility:.2%}  "
          f"Sharpe {m.sharpe:.3f}  Sortino {m.sortino:.3f}  "
          f"MDD {m.max_drawdown:.2%}  CVaR95 {m.cvar_95:.2%}")
    print(f"wrote {out / 'report.md'}, {out / 'report.html'}"
          + (f", {len(charts)} charts" if charts else ""))
    return 0


def cmd_optimize(args) -> int:
    dates, tickers, returns, weights, benchmark, _ = _load(args)
    mu = annualised_mean(returns, args.periods)
    cov = covariance(returns, args.periods, shrinkage=args.shrinkage)
    result = {
        "current": dict(zip(tickers, weights.round(6))),
        "min_variance": dict(zip(tickers, min_variance(cov, args.max_weight).round(6))),
        "max_sharpe": dict(zip(tickers, max_sharpe(mu, cov, args.risk_free,
                                                   args.max_weight).round(6))),
        "risk_parity": dict(zip(tickers, risk_parity(cov, args.max_weight).round(6))),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_backtest(args) -> int:
    dates, tickers, returns, weights, benchmark, _ = _load(args)
    if args.strategy == "current":
        result = backtest_fixed_weights(returns, weights, args.rebalance,
                                        args.cost, args.risk_free, args.periods)
        label = "current weights"
    else:
        result = walk_forward(returns, args.strategy, args.lookback,
                              args.rebalance, args.cost, args.risk_free,
                              args.periods, args.max_weight, args.shrinkage)
        label = f"walk-forward {args.strategy} (lookback {args.lookback})"
    m = result.metrics
    print(f"{label}: obs={len(result.returns)} rebalances={len(result.weights_history)}")
    print(f"CAGR {m.annual_return:.2%}  vol {m.annual_volatility:.2%}  "
          f"Sharpe {m.sharpe:.3f}  MDD {m.max_drawdown:.2%}")
    print(f"total one-way turnover {result.turnover:.2f}  "
          f"cost drag {result.costs:.4%} (rate {args.cost:.4%} per unit traded)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="quant-portfolio-audit",
        description="Quantitative portfolio audit: metrics, optimisation, "
                    "backtest. Not investment advice.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("audit", help="full audit report (md/html)")
    _common(p)
    p.add_argument("--out", default="report", help="output directory")
    p.add_argument("--charts", action="store_true", help="also save PNG charts")
    p.set_defaults(func=cmd_audit)
    p = sub.add_parser("optimize", help="optimised weights as JSON")
    _common(p)
    p.set_defaults(func=cmd_optimize)
    p = sub.add_parser("backtest", help="rebalancing / walk-forward backtest")
    _common(p)
    p.add_argument("--strategy", default="current",
                   choices=["current", "equal", "min_variance", "max_sharpe",
                            "risk_parity"])
    p.add_argument("--lookback", type=int, default=252)
    p.add_argument("--rebalance", type=int, default=21,
                   help="rebalance every N periods")
    p.add_argument("--cost", type=float, default=0.001,
                   help="transaction cost rate per unit traded")
    p.set_defaults(func=cmd_backtest)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
