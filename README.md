# quant-portfolio-audit

[한국어](README.md) | [English](README.en.md) | [简体中文](README.zh.md)

현재 투자 포트폴리오를 퀀트 기법으로 검수하는 Python CLI 도구입니다.
성과·리스크 지표, 최적화 대안, 백테스트를 한 번에 계산해 Markdown/HTML
보고서를 만듭니다.

> ⚠️ 이 도구는 교육·검수 목적이며 **투자 조언이 아닙니다.** 과거 성과는
> 미래 수익을 보장하지 않습니다. 최적화 결과는 입력 가정에 조건부인
> 모형 내 최적해일 뿐입니다. 배경 이론은
> [학술 분석 문서](docs/analysis.md)를 보세요.

## 기능

- **지표**: 총수익률, CAGR, 변동성, Sharpe, Sortino, 최대 낙폭(MDD),
  역사적 VaR/CVaR(95/99%), 벤치마크 대비 베타·알파·추적오차·정보비율,
  상관행렬, 집중도(HHI·유효 자산 수), 분산비율, 자산별 리스크 기여
- **최적화**: 최소분산, 최대샤프, 리스크 패리티, 균등비중, 효율적
  프론티어 — long-only, 자산당 비중 상한(box) 제약, 공분산 수축 지원
- **백테스트**: 고정 비중 리밸런싱(비중 표류·거래비용·회전율 반영),
  walk-forward 표본 외 검증(전략: equal/min_variance/max_sharpe/risk_parity)
- **보고서**: Markdown + HTML, 선택적 matplotlib 차트(자산곡선·낙폭·프론티어)
- 의존성은 NumPy만 필수입니다. 최적화기는 투영 경사법으로 직접 구현했습니다.

## 빠른 시작

```bash
pip install .            # 또는 저장소 루트에서 python3 -m quant_portfolio_audit
python3 -m quant_portfolio_audit audit \
  --prices data/sample_prices.csv \
  --holdings data/sample_holdings.csv \
  --benchmark BENCH --max-weight 0.5 --out report --charts

python3 -m quant_portfolio_audit optimize \
  --prices data/sample_prices.csv --holdings data/sample_holdings.csv \
  --benchmark BENCH --max-weight 0.5

python3 -m quant_portfolio_audit backtest \
  --prices data/sample_prices.csv --holdings data/sample_holdings.csv \
  --benchmark BENCH --strategy risk_parity --lookback 252 --cost 0.001
```

샘플 데이터는 결정적 시드로 생성한 **합성 데이터**이며 실제 시장 데이터가
아닙니다 (`examples/generate_sample.py`).

## 입력 형식

가격 CSV (넓은 형식, 첫 열은 날짜):

```csv
date,KR_STOCK,US_STOCK,BOND,BENCH
2023-01-02,100.0,100.0,100.0,100.0
```

보유 CSV (`ticker` + `weight` / `value` / `shares`+`price` 중 하나):

```csv
ticker,weight
KR_STOCK,0.35
US_STOCK,0.30
BOND,0.20
```

벤치마크는 가격 CSV의 열 이름으로 `--benchmark`에 지정합니다.
배당·분할이 반영된 수정주가를 쓰는 것을 권장합니다.

## 주요 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--risk-free` | 0.0 | 연 무위험수익률 |
| `--periods` | 252 | 연 환산 기간 수 (일별=252) |
| `--max-weight` | 1.0 | 자산당 비중 상한 |
| `--shrinkage` | 0.1 | 공분산 수축 강도 [0,1] |
| `--rebalance` | 21 | 리밸런싱 주기(기간) |
| `--cost` | 0.001 | 거래 단위당 거래비용률 |
| `--lookback` | 252 | walk-forward 추정 구간 |

## 테스트

```bash
python3 -m unittest discover -s tests -v
```

## 한계와 로드맵

- 표본 평균 기반 최대샤프는 추정 오차에 매우 민감합니다. 균등비중·최소분산·
  리스크 패리티와 반드시 함께 비교하세요.
- 수축 강도는 사용자 지정이며 Ledoit-Wolf 데이터 기반 추정은 미구현입니다.
- Black-Litterman, 팩터 모형 공분산, 강건 최적화, 세금·환율·유동성 제약은
  로드맵 항목입니다.
- 역사적 VaR/CVaR은 표본에 없는 꼬리 사건을 말해주지 않습니다.

## 라이선스

Apache-2.0
