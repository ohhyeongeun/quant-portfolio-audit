# quant-portfolio-audit

[한국어](README.md) | [English](README.en.md) | [简体中文](README.zh.md)

用量化方法审查投资组合的 Python CLI 工具:计算业绩/风险指标、优化替代
方案与回测,并生成 Markdown/HTML 报告。

> ⚠️ 仅供教育与审查目的,**不是投资建议。**过去业绩不保证未来收益。
> 优化权重只是给定输入假设下的模型内最优解。背景理论见
> [学术分析](docs/analysis.zh.md)。

## 功能

- **指标**:总收益、CAGR、波动率、Sharpe、Sortino、最大回撤、历史
  VaR/CVaR(95/99%)、相对基准的贝塔/阿尔法/跟踪误差/信息比率、相关矩阵、
  集中度(HHI、有效资产数)、分散化比率、各资产风险贡献
- **优化**:最小方差、最大 Sharpe、风险平价、等权重、有效前沿——只做多、
  单资产权重上限、协方差收缩
- **回测**:固定权重再平衡(权重漂移、交易成本、换手率)与 walk-forward
  样本外评估(equal/min_variance/max_sharpe/risk_parity)
- **报告**:Markdown + HTML,可选 matplotlib 图表
- 仅依赖 NumPy;优化器为手写的投影梯度求解器。

## 快速开始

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

样本数据为确定性种子生成的**合成数据**,不是真实市场数据
(`examples/generate_sample.py`)。

## 输入格式

宽格式价格 CSV(首列日期,其后每列一个代码)与持仓 CSV(`ticker` 加
`weight`/`value`/`shares`+`price` 之一)。基准是价格 CSV 中的命名列
(`--benchmark`)。建议使用复权价格(股息/拆股)。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 局限与路线图

- 基于样本均值的最大 Sharpe 权重对估计误差高度敏感;务必与等权重、最小
  方差、风险平价对照。
- 收缩强度由用户指定;未实现数据驱动的 Ledoit-Wolf 估计。
- Black-Litterman、因子协方差、稳健优化、税费/汇率/流动性约束为路线图
  项目。
- 历史 VaR/CVaR 无法说明样本中不存在的尾部事件。

## 许可证

Apache-2.0
