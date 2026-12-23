"""Deterministic synthetic sample data (NOT real market data)."""
import csv
from datetime import date, timedelta
from pathlib import Path
import numpy as np

rng = np.random.default_rng(20261223)
tickers = ["KR_STOCK", "US_STOCK", "BOND", "GOLD", "REIT", "BENCH"]
mu = np.array([0.00035, 0.00045, 0.00008, 0.00020, 0.00025, 0.00038])
vol = np.array([0.013, 0.011, 0.003, 0.008, 0.010, 0.011])
corr = np.array([
    [1.00, 0.55, -0.10, 0.05, 0.45, 0.80],
    [0.55, 1.00, -0.15, 0.00, 0.40, 0.85],
    [-0.10, -0.15, 1.00, 0.20, 0.05, -0.10],
    [0.05, 0.00, 0.20, 1.00, 0.10, 0.02],
    [0.45, 0.40, 0.05, 0.10, 1.00, 0.50],
    [0.80, 0.85, -0.10, 0.02, 0.50, 1.00],
])
cov = np.outer(vol, vol) * corr
days = 756
rets = rng.multivariate_normal(mu, cov, size=days)
prices = 100 * np.cumprod(1 + rets, axis=0)
prices = np.vstack([np.full(len(tickers), 100.0), prices])
start = date(2023, 1, 2)
dates, d = [], start
while len(dates) < len(prices):
    if d.weekday() < 5:
        dates.append(d.isoformat())
    d += timedelta(days=1)
out = Path(__file__).resolve().parent.parent / "data"
out.mkdir(exist_ok=True)
with open(out / "sample_prices.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["date", *tickers])
    for dt, row in zip(dates, prices):
        w.writerow([dt, *[f"{x:.4f}" for x in row]])
with open(out / "sample_holdings.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ticker", "weight"])
    for t, wt in zip(tickers[:-1], [0.35, 0.30, 0.20, 0.05, 0.10]):
        w.writerow([t, wt])
print("wrote", out / "sample_prices.csv", out / "sample_holdings.csv")
