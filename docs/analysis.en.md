# Academic Analysis of Quantitative Portfolio Optimisation: What Does the "Optimum" Optimise?

[한국어](analysis.md) | [English](analysis.en.md) | [简体中文](analysis.zh.md)

> Educational/research analysis only — not investment advice. Past performance
> does not guarantee future returns.

## 1. Optimisation is a conditional statement

Portfolio optimisation solves $\max_{w \in \mathcal{C}} U(w; \theta)$ where
$\theta = (\mu, \Sigma, \text{constraints, costs, objective})$. The optimum
$w^*$ is conditional on $\theta$, but the true parameters are unobservable;
we plug in estimates $\hat\theta$. The academic question is therefore not only
how to optimise, but how optimisation breaks down under estimation error and
how that breakdown is mitigated. This tool's metrics (return, volatility,
Sharpe, Sortino, MDD, VaR/CVaR, beta, HHI, diversification ratio) and
alternatives (minimum variance, maximum Sharpe, risk parity, equal weight)
exist to expose that conditionality.

## 2. Markowitz mean-variance (1952)

Markowitz analysed the trade-off between portfolio expected return
$E = w^\top\mu$ and variance $V = w^\top\Sigma w$; portfolios minimising
variance for each expected return form the efficient frontier [1]. Because
variance includes covariances, combining imperfectly correlated assets lowers
risk at the same expected return — the mathematical basis of diversification.
Equivalent forms: minimise variance subject to a return target, maximise
return subject to a risk cap, or maximise utility
$w^\top\mu - \frac{\lambda}{2}w^\top\Sigma w$ (this tool sweeps $\lambda$).

The fragility is mean estimation: the standard error of the sample mean is
$\sigma/\sqrt{T}$, so estimating a 20%-volatility asset's expected return to
within 2pp takes roughly a century. The optimiser exploits this asymmetry,
concentrating capital wherever $\hat\mu$ is accidentally high — Michaud's
"error maximisation". Long-only and box constraints act as regularisation.
DeMiguel, Garlappi & Uppal (2009) found none of 14 optimised models
consistently beat naive 1/N out of sample across seven datasets; for 25 assets
mean-variance would need about 3,000 months of estimation data [2]. Hence this
tool always shows equal weight as a benchmark.

## 3. CAPM and beta (Sharpe, 1964)

If everyone optimises mean-variance and can borrow/lend at the risk-free rate,
equilibrium expected excess returns are proportional to beta,
$\beta_i = \mathrm{Cov}(R_i,R_M)/\mathrm{Var}(R_M)$ [3]. Beta, alpha, tracking
error and information ratio decompose benchmark-relative risk, but CAPM's
assumptions (homogeneous expectations, frictionless markets, observable market
portfolio) fail in practice; beta is one risk lens, not a measurement of truth.

## 4. Black-Litterman (1992)

Instead of raw sample means, Black-Litterman reverse-engineers equilibrium
returns $\Pi = \delta\Sigma w_{\text{mkt}}$ from market weights and blends
investor views Bayesianly [4]. With no views the result is the market
portfolio, so optimisation starts from "we know nothing". Subjectivity is not
removed — $\tau$ and view confidence $\Omega$ matter — but made explicit.
Not yet implemented here; it is a roadmap item.

## 5. Risk parity

Risk parity equalises risk contributions
$RC_i = w_i(\Sigma w)_i/(w^\top\Sigma w)$ without estimating $\mu$ at all,
blocking the main error-maximisation channel. The cost: capital concentrates
in low-volatility assets and expected return may be low without leverage.
Together with minimum variance it is the representative $\mu$-free method.

## 6. Kelly criterion (1956)

Kelly maximises expected log-wealth growth [5]; under a normal approximation
$f^* = \mu_{\text{excess}}/\sigma^2$ (multi-asset: $\Sigma^{-1}\mu$).
Because $f^*$ is linear in $\mu$, overestimating $\mu$ twofold doubles the
bet, and over-betting destroys growth far faster than under-betting (double
Kelly gives zero expected growth). Fractional Kelly (e.g. half) is the
standard compromise; this tool defaults to 0.5.

## 7. Covariance shrinkage and robustness

When assets $N$ are many relative to observations $T$, the sample covariance
is ill-conditioned and the optimiser exploits its smallest eigenvalues.
Ledoit-Wolf shrinkage blends it toward a structured target,
$\hat\Sigma = (1-\delta)S + \delta F$ [6]. This tool offers simple shrinkage
toward scaled identity with user-chosen $\delta$ (data-driven intensity is not
implemented). Robust optimisation goes further, optimising the worst case over
an uncertainty set — explicit insurance against estimation error.

## 8. Backtest pitfalls

- In-sample optimisation is not validation; this tool's walk-forward fits only
  on trailing windows and holds out of sample.
- Optimised weights churn; ignoring transaction costs fabricates performance.
  Costs proportional to turnover are deducted here.
- Trying many strategies and picking the best is multiple-testing overfitting;
  compare against simple benchmarks (equal weight, current weights).
- Correlations spike in crises, so calm-period diversification can vanish when
  needed most; VaR/CVaR and MDD reveal tail risk only partially.
- Survivorship bias, look-ahead, dividend/adjusted-price handling inflate
  results; auditing input data provenance is step one.

## 9. Conclusion

1. The optimisation mathematics is exact; the input estimates are not,
   especially $\mu$.
2. A good quant audit shows how much the answer moves when assumptions change,
   rather than presenting a single "optimal" weight.
3. Constraints, shrinkage, equilibrium priors, $\mu$-free methods, fractional
   Kelly and out-of-sample testing are all robustness devices against
   estimation error.
4. A complex model that cannot beat simple benchmarks has weak grounds for
   adoption.

## References

1. Markowitz, H. (1952). Portfolio Selection. *Journal of Finance* 7(1), 77–91.
   https://ceopedia.org/index.php/Theory_of_portfolio
2. DeMiguel, V., Garlappi, L., & Uppal, R. (2009). Optimal Versus Naive
   Diversification. *Review of Financial Studies* 22(5), 1915–1953.
   https://www.convexpi.ai/papers/74a985f5-b8d2-4d8b-8a21-23096588bd40
3. Sharpe, W. F. (1964). Capital Asset Prices. *Journal of Finance* 19(3),
   425–442. https://sigmasquared.co/education/capm
4. Black, F., & Litterman, R. (1992). Global Portfolio Optimization.
   *Financial Analysts Journal* 48(5), 28–43.
   https://docs.mosek.com/portfolio-cookbook/estimationerror.html#improve-the-optimization
5. Kelly, J. L. (1956). A New Interpretation of Information Rate.
   *Bell System Technical Journal* 35(4), 917–926.
   https://sigmasquared.co/education/kelly-criterion
6. Ledoit, O., & Wolf, M. (2004). A Well-Conditioned Estimator for
   Large-Dimensional Covariance Matrices. *Journal of Multivariate Analysis*
   88(2), 365–411. https://cpoli.github.io/financialkit/history/portfolio_breakthroughs.html
