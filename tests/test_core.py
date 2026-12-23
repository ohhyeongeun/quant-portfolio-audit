import math
import unittest
from pathlib import Path

import numpy as np

from quant_portfolio_audit.core import (
    backtest_fixed_weights, concentration, covariance, diversification_ratio,
    efficient_frontier, kelly_fraction, max_drawdown, max_sharpe,
    min_variance, performance_metrics, project_capped_simplex, read_holdings,
    read_prices, risk_contributions, risk_parity, simple_returns, var_cvar,
    walk_forward,
)

DATA = Path(__file__).resolve().parent.parent / "data"
rng = np.random.default_rng(7)
RETURNS = rng.normal(0.0004, 0.01, size=(500, 4))
RETURNS[:, 3] = RETURNS[:, 0] * 0.5 + rng.normal(0, 0.002, 500)
COV = covariance(RETURNS, shrinkage=0.1)
MU = RETURNS.mean(axis=0) * 252


class TestIO(unittest.TestCase):
    def test_sample_files(self):
        dates, tickers, prices = read_prices(DATA / "sample_prices.csv")
        self.assertEqual(tickers[-1], "BENCH")
        self.assertGreater(len(dates), 700)
        w = read_holdings(DATA / "sample_holdings.csv", tickers[:-1])
        self.assertAlmostEqual(w.sum(), 1.0)
        self.assertAlmostEqual(w[0], 0.35)


class TestMetrics(unittest.TestCase):
    def test_max_drawdown(self):
        self.assertAlmostEqual(max_drawdown([0.10, -0.50, 0.10]), -0.50)

    def test_var_cvar_ordering(self):
        r = rng.normal(0, 0.01, 5000)
        v95, c95 = var_cvar(r, 0.95)
        v99, c99 = var_cvar(r, 0.99)
        self.assertGreater(c95, v95)
        self.assertGreater(v99, v95)
        self.assertGreater(c99, c95)

    def test_metrics_and_beta(self):
        bench = rng.normal(0.0003, 0.01, 500)
        port = 0.001 + 1.5 * bench  # alpha + beta, no idiosyncratic noise
        m = performance_metrics(port, benchmark=bench)
        self.assertAlmostEqual(m.beta, 1.5, places=6)
        self.assertAlmostEqual(m.alpha_annual, 0.001 * 252, places=4)
        self.assertGreater(m.sharpe, 0)

    def test_concentration(self):
        c = concentration([0.5, 0.5])
        self.assertAlmostEqual(c["hhi"], 0.5)
        self.assertAlmostEqual(c["effective_assets"], 2.0)

    def test_diversification_and_risk_contributions(self):
        w = np.full(4, 0.25)
        self.assertGreaterEqual(diversification_ratio(w, COV), 1.0)
        rc = risk_contributions(w, COV)
        self.assertAlmostEqual(rc.sum(), 1.0)


class TestOptimisation(unittest.TestCase):
    def assert_feasible(self, w, cap=1.0):
        self.assertAlmostEqual(w.sum(), 1.0, places=6)
        self.assertTrue(np.all(w >= -1e-9))
        self.assertTrue(np.all(w <= cap + 1e-9))

    def test_projection(self):
        w = project_capped_simplex(np.array([2.0, -1.0, 0.5]), np.array([0.6, 0.6, 0.6]))
        self.assert_feasible(w, 0.6)

    def test_min_variance_beats_equal(self):
        w = min_variance(COV)
        self.assert_feasible(w)
        equal = np.full(4, 0.25)
        self.assertLessEqual(w @ COV @ w, equal @ COV @ equal + 1e-12)

    def test_min_variance_cap(self):
        self.assert_feasible(min_variance(COV, max_weight=0.4), 0.4)

    def test_max_sharpe_beats_equal(self):
        w = max_sharpe(MU, COV)
        self.assert_feasible(w)
        sharpe = lambda x: MU @ x / math.sqrt(x @ COV @ x)
        self.assertGreaterEqual(sharpe(w), sharpe(np.full(4, 0.25)) - 1e-9)

    def test_risk_parity_equalises_contributions(self):
        w = risk_parity(COV)
        self.assert_feasible(w)
        rc = risk_contributions(w, COV)
        self.assertLess(rc.max() - rc.min(), 0.05)

    def test_frontier_monotone_vol(self):
        frontier = efficient_frontier(MU, COV, points=8)
        vols = [p["volatility"] for p in frontier]
        self.assertEqual(vols, sorted(vols))
        self.assertGreaterEqual(len(frontier), 3)

    def test_kelly(self):
        self.assertAlmostEqual(kelly_fraction(0.08, 0.04, fraction=1.0), 2.0)
        self.assertAlmostEqual(kelly_fraction(0.08, 0.04, fraction=0.5), 1.0)


class TestBacktest(unittest.TestCase):
    def test_costs_reduce_return(self):
        target = np.full(4, 0.25)
        free = backtest_fixed_weights(RETURNS, target, cost_rate=0.0)
        costly = backtest_fixed_weights(RETURNS, target, cost_rate=0.01)
        self.assertGreater(free.metrics.total_return, costly.metrics.total_return)
        self.assertGreater(costly.turnover, 1.0)

    def test_walk_forward_no_lookahead_shape(self):
        result = walk_forward(RETURNS, "min_variance", lookback=252,
                              rebalance_every=21)
        self.assertEqual(len(result.returns), len(RETURNS) - 252)
        for w in result.weights_history:
            self.assertAlmostEqual(w.sum(), 1.0, places=6)

    def test_simple_returns(self):
        r = simple_returns(np.array([[100.0], [110.0], [99.0]]))
        self.assertAlmostEqual(r[0, 0], 0.10)
        self.assertAlmostEqual(r[1, 0], -0.10)


if __name__ == "__main__":
    unittest.main()
