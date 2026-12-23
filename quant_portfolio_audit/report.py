"""Markdown / HTML audit reports and optional matplotlib charts."""
from __future__ import annotations

import html
import math
from pathlib import Path

import numpy as np

from .core import (Metrics, concentration, correlation, covariance,
                   diversification_ratio, efficient_frontier, max_sharpe,
                   min_variance, performance_metrics, portfolio_returns,
                   risk_contributions, risk_parity, annualised_mean)

DISCLAIMER = ("이 보고서는 교육·검수 목적의 분석이며 투자 조언이 아닙니다. "
              "과거 성과는 미래 수익을 보장하지 않습니다.")


def _pct(x: float | None) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.2f}%"


def _num(x: float | None) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.3f}"


def build_audit(dates, tickers, returns, weights, benchmark=None,
                benchmark_name=None, risk_free=0.0, periods=252,
                max_weight=1.0, shrinkage=0.1) -> dict:
    mu = annualised_mean(returns, periods)
    cov = covariance(returns, periods, shrinkage=shrinkage)
    port = portfolio_returns(returns, weights)
    metrics = performance_metrics(port, risk_free, periods, benchmark)
    optimised = {
        "min_variance": min_variance(cov, max_weight),
        "max_sharpe": max_sharpe(mu, cov, risk_free, max_weight),
        "risk_parity": risk_parity(cov, max_weight),
        "equal_weight": np.full(len(tickers), 1.0 / len(tickers)),
    }
    frontier = efficient_frontier(mu, cov, points=12, risk_free=risk_free,
                                  max_weight=max_weight)
    return {
        "dates": dates, "tickers": list(tickers), "weights": weights,
        "mu": mu, "cov": cov, "correlation": correlation(returns),
        "portfolio_returns": port, "metrics": metrics,
        "concentration": concentration(weights),
        "diversification_ratio": diversification_ratio(weights, cov),
        "risk_contributions": risk_contributions(weights, cov),
        "optimised": optimised, "frontier": frontier,
        "benchmark_name": benchmark_name, "risk_free": risk_free,
        "shrinkage": shrinkage, "max_weight": max_weight,
    }


def _weights_table(audit: dict) -> list[list[str]]:
    rows = [["자산", "현재 비중", "연 기대수익(표본)", "연 변동성", "리스크 기여",
             "최소분산", "최대샤프", "리스크패리티", "균등"]]
    vols = np.sqrt(np.diag(audit["cov"]))
    for i, t in enumerate(audit["tickers"]):
        rows.append([t, _pct(audit["weights"][i]), _pct(audit["mu"][i]),
                     _pct(vols[i]), _pct(audit["risk_contributions"][i]),
                     _pct(audit["optimised"]["min_variance"][i]),
                     _pct(audit["optimised"]["max_sharpe"][i]),
                     _pct(audit["optimised"]["risk_parity"][i]),
                     _pct(audit["optimised"]["equal_weight"][i])])
    return rows


def _metrics_rows(m: Metrics, benchmark_name) -> list[list[str]]:
    rows = [
        ["총수익률", _pct(m.total_return)],
        ["연환산 수익률(CAGR)", _pct(m.annual_return)],
        ["연 변동성", _pct(m.annual_volatility)],
        ["Sharpe", _num(m.sharpe)],
        ["Sortino", _num(m.sortino)],
        ["최대 낙폭(MDD)", _pct(m.max_drawdown)],
        ["VaR 95% (1일, 역사적)", _pct(m.var_95)],
        ["CVaR 95% (1일, 역사적)", _pct(m.cvar_95)],
        ["VaR 99% (1일, 역사적)", _pct(m.var_99)],
        ["CVaR 99% (1일, 역사적)", _pct(m.cvar_99)],
    ]
    if benchmark_name:
        rows += [[f"베타 (vs {benchmark_name})", _num(m.beta)],
                 ["알파 (연환산)", _pct(m.alpha_annual)],
                 ["추적오차 (연환산)", _pct(m.tracking_error)],
                 ["정보비율", _num(m.information_ratio)]]
    return rows


def _md_table(rows: list[list[str]]) -> str:
    head = "| " + " | ".join(rows[0]) + " |"
    sep = "|" + "---|" * len(rows[0])
    body = ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join([head, sep, *body])


def render_markdown(audit: dict) -> str:
    m: Metrics = audit["metrics"]
    c = audit["concentration"]
    lines = [
        "# 포트폴리오 퀀트 검수 보고서",
        "",
        f"- 기간: {audit['dates'][0]} ~ {audit['dates'][-1]} "
        f"({len(audit['dates'])}개 가격 관측)",
        f"- 자산 수: {len(audit['tickers'])}",
        f"- 공분산 수축(shrinkage): {audit['shrinkage']:.2f}, "
        f"자산당 상한: {_pct(audit['max_weight'])}",
        "",
        "## 성과·리스크 지표",
        "",
        _md_table([["지표", "값"], *_metrics_rows(m, audit["benchmark_name"])]),
        "",
        "## 집중도·분산",
        "",
        _md_table([["지표", "값"],
                   ["HHI", _num(c["hhi"])],
                   ["유효 자산 수 (1/HHI)", _num(c["effective_assets"])],
                   ["최대 비중", _pct(c["max_weight"])],
                   ["상위 3개 비중", _pct(c["top3_weight"])],
                   ["분산비율 (diversification ratio)",
                    _num(audit["diversification_ratio"])]]),
        "",
        "## 자산별 비중과 최적화 대안",
        "",
        _md_table(_weights_table(audit)),
        "",
        "## 효율적 프론티어 (위험회피도 스윕)",
        "",
        _md_table([["연 변동성", "연 기대수익(표본)"]] +
                  [[_pct(p["volatility"]), _pct(p["expected_return"])]
                   for p in audit["frontier"]]),
        "",
        "## 해석 주의",
        "",
        "- 표본 평균수익률은 추정 오차가 매우 커서 최대샤프 비중은 불안정합니다.",
        "- 최적화 결과는 입력(기간·수축·제약)에 조건부인 '모형 내 최적해'이며 "
        "미래 최적해를 보장하지 않습니다.",
        f"- {DISCLAIMER}",
        "",
    ]
    return "\n".join(lines)


def render_html(audit: dict) -> str:
    md = render_markdown(audit)
    # Minimal, dependency-free Markdown-to-HTML for our own generated tables.
    out = ["<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>",
           "<title>포트폴리오 퀀트 검수 보고서</title>",
           "<style>body{font-family:sans-serif;max-width:960px;margin:2em auto;"
           "padding:0 1em;line-height:1.6}table{border-collapse:collapse;margin:1em 0}"
           "td,th{border:1px solid #ccc;padding:.3em .7em;text-align:right}"
           "td:first-child,th:first-child{text-align:left}</style></head><body>"]
    in_table = False
    for line in md.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= {"-", " "} for c in cells):
                continue
            if not in_table:
                out.append("<table>")
                in_table = True
                tag = "th"
            else:
                tag = "td"
            out.append("<tr>" + "".join(
                f"<{tag}>{html.escape(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            out.append(f"<p>• {html.escape(line[2:])}</p>")
        elif line.strip():
            out.append(f"<p>{html.escape(line)}</p>")
    if in_table:
        out.append("</table>")
    out.append("</body></html>")
    return "\n".join(out)


def save_charts(audit: dict, out_dir: str | Path) -> list[Path]:
    """Save wealth/drawdown and frontier charts if matplotlib is available."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    wealth = np.cumprod(1.0 + audit["portfolio_returns"])
    peak = np.maximum.accumulate(np.concatenate([[1.0], wealth]))[1:]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(9, 6))
    axes[0].plot(wealth)
    axes[0].set_ylabel("wealth (start=1)")
    axes[1].fill_between(range(len(wealth)), wealth / peak - 1.0, 0)
    axes[1].set_ylabel("drawdown")
    fig.tight_layout()
    p = out_dir / "wealth_drawdown.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(p)
    fig, ax = plt.subplots(figsize=(7, 5))
    vols = [p_["volatility"] for p_ in audit["frontier"]]
    rets = [p_["expected_return"] for p_ in audit["frontier"]]
    ax.plot(vols, rets, "o-")
    ax.set_xlabel("annual volatility")
    ax.set_ylabel("expected return (sample)")
    ax.set_title("Efficient frontier")
    fig.tight_layout()
    p = out_dir / "efficient_frontier.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(p)
    return paths
