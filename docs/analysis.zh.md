# 量化投资组合优化的学术分析:"最优解"究竟在优化什么

[한국어](analysis.md) | [English](analysis.en.md) | [简体中文](analysis.zh.md)

> 本文仅供教育与研究,不是投资建议。过去业绩不保证未来收益。

## 1. 优化是一个条件命题

投资组合优化求解 $\max_{w \in \mathcal{C}} U(w; \theta)$,其中
$\theta = (\mu, \Sigma, \text{约束、成本、目标函数})$。最优解 $w^*$ 以
$\theta$ 为条件,但真实参数不可观测,我们只能代入估计值 $\hat\theta$。
因此学术问题不仅是"如何优化",更是"优化在估计误差下如何崩溃、又如何
缓解"。本工具的指标(收益、波动率、Sharpe、Sortino、最大回撤、VaR/CVaR、
贝塔、HHI、分散化比率)与替代方案(最小方差、最大 Sharpe、风险平价、
等权重)正是为了揭示这种条件性。

## 2. Markowitz 均值-方差模型(1952)

Markowitz 分析投资组合期望收益 $E = w^\top\mu$ 与方差
$V = w^\top\Sigma w$ 的权衡;在每个期望收益下使方差最小的组合构成有效
前沿 [1]。由于方差包含协方差,组合不完全相关的资产可在相同期望收益下
降低风险——这是分散化的数学基础。等价形式包括:在收益目标下最小化方差、
在风险上限下最大化收益、或最大化效用
$w^\top\mu - \frac{\lambda}{2}w^\top\Sigma w$(本工具扫描 $\lambda$)。

脆弱性在于均值估计:样本均值的标准误为 $\sigma/\sqrt{T}$,把年波动率
20% 资产的期望收益估计到 2 个百分点以内约需一个世纪。优化器会利用这种
不对称性,把资本集中到 $\hat\mu$ 偶然偏高的资产上——即 Michaud 所说的
"误差最大化"。只做多与权重上限约束起到正则化作用。DeMiguel、Garlappi
与 Uppal(2009)发现,在七个数据集上 14 种优化模型无一能在样本外持续
击败朴素的 1/N 等权重;25 个资产时均值-方差约需 3,000 个月估计数据
[2]。因此本工具始终把等权重作为对照基准。

## 3. CAPM 与贝塔(Sharpe, 1964)

若所有人都做均值-方差优化且能以无风险利率借贷,均衡期望超额收益与贝塔
$\beta_i = \mathrm{Cov}(R_i,R_M)/\mathrm{Var}(R_M)$ 成正比 [3]。贝塔、
阿尔法、跟踪误差与信息比率分解了相对基准的风险,但 CAPM 的假设(同质
预期、无摩擦市场、可观测的市场组合)在现实中不成立;贝塔只是一种风险
视角,而非真理的度量。

## 4. Black-Litterman(1992)

Black-Litterman 不直接使用样本均值,而是从市值权重反推均衡收益
$\Pi = \delta\Sigma w_{\text{mkt}}$ 作为先验,再以贝叶斯方式融合投资者
观点 [4]。没有观点时结果即市场组合,优化从"一无所知"出发。主观性并未
消失——$\tau$ 与观点置信度 $\Omega$ 仍起作用——但被显式化。本工具尚未
实现该模型,列入路线图。

## 5. 风险平价

风险平价使各资产风险贡献 $RC_i = w_i(\Sigma w)_i/(w^\top\Sigma w)$
相等,完全不估计 $\mu$,从而阻断误差最大化的主要通道。代价是资本集中于
低波动资产,无杠杆时期望收益可能偏低。它与最小方差同为 $\mu$-free 方法
的代表。

## 6. Kelly 准则(1956)

Kelly 最大化对数财富的期望增长率 [5];正态近似下
$f^* = \mu_{\text{excess}}/\sigma^2$(多资产为 $\Sigma^{-1}\mu$)。
由于 $f^*$ 对 $\mu$ 线性敏感,高估 $\mu$ 一倍就会使仓位翻倍,而过度
下注对增长率的破坏远快于不足下注(双倍 Kelly 的期望增长为零)。分数
Kelly(如一半)是标准折中;本工具默认 0.5。

## 7. 协方差收缩与稳健性

当资产数 $N$ 相对观测数 $T$ 较大时,样本协方差病态,优化器会利用其最小
特征值方向。Ledoit-Wolf 收缩将其拉向结构化目标:
$\hat\Sigma = (1-\delta)S + \delta F$ [6]。本工具提供向缩放单位阵的
简单收缩,$\delta$ 由用户指定(未实现数据驱动强度)。稳健优化更进一步,
在不确定集内优化最坏情形——为估计误差支付显性保险费。

## 8. 回测陷阱

- 样本内优化不是验证;本工具的 walk-forward 只用历史窗口拟合、样本外持有。
- 优化权重换手率高;忽略交易成本会虚构业绩。本工具按换手率扣减成本。
- 尝试许多策略再挑最好的是多重检验过拟合;应与简单基准(等权重、当前
  权重)比较。
- 危机时相关性飙升,平静期的分散化可能在最需要时消失;VaR/CVaR 与最大
  回撤只能部分揭示尾部风险。
- 生存者偏差、前视偏差、股息/复权处理会夸大结果;审查输入数据来源是
  第一步。

## 9. 结论

1. 优化的数学是精确的,不精确的是输入估计,尤其是 $\mu$。
2. 好的量化审查应展示假设改变时答案如何变动,而非给出单一"最优"权重。
3. 约束、收缩、均衡先验、$\mu$-free 方法、分数 Kelly 与样本外检验都是
   对抗估计误差的稳健性装置。
4. 无法击败简单基准的复杂模型缺乏采用依据。

## 参考文献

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
