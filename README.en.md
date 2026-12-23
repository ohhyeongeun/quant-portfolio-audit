# quant-portfolio-audit

[한국어](README.md) | [English](README.en.md) | [简体中文](README.zh.md)

A Python CLI that audits an investment portfolio with quantitative methods:
performance/risk metrics, optimisation alternatives and backtests, rendered as
Markdown/HTML reports.

> ⚠️ For education and audit purposes — **not investment advice.** Past
> performance does not guarantee future returns. Optimised weights are optima
> conditional on input assumptions. See the
> [academic analysis](docs/analysis.en.md).

## Features

- **Metrics**: total return, CAGR, volatility, Sharpe, Sortino, max drawdown,
  historical VaR/CVaR (95/99%), beta/alpha/tracking error/information ratio vs
  a benchmark, correlation, concentration (HHI, effective assets),
  diversification ratio, per-asset risk contributions
- **Optimisation**: minimum variance, maximum Sharpe, risk parity, equal
  weight, efficient frontier — long-only, per-asset box caps, covariance
  shrinkage
- **Backtest**: fixed-weight rebalancing (weight drift, transaction costs,
  turnover) and walk-forward out-of-sample evaluation
  (equal/min_variance/max_sharpe/risk_parity)
- **Reports**: Markdown + HTML, optional matplotlib charts
- Only NumPy is required; the optimiser is a hand-written projected-gradient
  solver.

## Quick start

```bash
pip install .
python3 -m quant_portfolio_audit audit \
  --prices data/sample_prices.csv \
  --holdings data/sample_holdings.csv \
  --benchmark BENCH --max-weight 0.5 --out report --charts
python3 -m quant_portfolio_audit backtest \
  --prices data/sample_prices.csv --holdings data/sample_holdings.csv \
  --benchmark BENCH --strategy risk_parity --lookback 252 --cost 0.001
```

Sample data is deterministic **synthetic data**, not real market data
(`examples/generate_sample.py`).

## Input formats

Wide price CSV (first column date, then one column per ticker) and a holdings
CSV with `ticker` plus one of `weight`, `value`, or `shares`+`price`. The
benchmark is a named column of the price CSV (`--benchmark`). Adjusted prices
(dividends/splits) are recommended.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Limitations & roadmap

- Sample-mean maximum-Sharpe weights are highly sensitive to estimation error;
  always compare against equal weight, minimum variance and risk parity.
- Shrinkage intensity is user-specified; data-driven Ledoit-Wolf is not
  implemented.
- Black-Litterman, factor covariance, robust optimisation, tax/FX/liquidity
  constraints are roadmap items.
- Historical VaR/CVaR says nothing about tail events absent from the sample.

## License

Apache-2.0
