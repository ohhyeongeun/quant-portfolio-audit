# 퀀트 포트폴리오 최적화의 학술적 분석: "최적해"는 무엇을 최적화하는가

[한국어](analysis.md) | [English](analysis.en.md) | [简体中文](analysis.zh.md)

> 이 문서는 교육·연구 목적의 분석이며 투자 조언이 아닙니다. 과거 성과는
> 미래 수익을 보장하지 않습니다.

## 1. 문제의 구조: 최적화는 조건부 명제다

포트폴리오 최적화는 본질적으로 다음 형태의 수학 문제다.

$$
\max_{w \in \mathcal{C}} \; U(w; \theta), \qquad
\theta = (\mu, \Sigma, \text{제약, 비용, 목적함수})
$$

여기서 $w$는 자산 비중, $\mathcal{C}$는 실행 가능 집합(예: $w_i \ge 0$,
$\sum w_i = 1$, $w_i \le \bar w$), $\mu$는 기대수익률 벡터, $\Sigma$는
공분산 행렬이다. 핵심 통찰은 단순하다. **최적해 $w^*$는 $\theta$에 대한
조건부 최적해일 뿐이다.** 실제 시장의 참 파라미터 $\theta^{\text{true}}$는
관측할 수 없고, 우리는 표본에서 추정한 $\hat\theta$를 대입한다. 따라서
퀀트 기법의 학술적 쟁점은 "어떻게 최적화하는가"보다 "**추정 오차 아래에서
최적화가 어떻게 붕괴하고, 그 붕괴를 어떻게 완화하는가**"에 있다.

이 프로그램이 제공하는 검수 지표(수익률·변동성·Sharpe·Sortino·MDD·
VaR/CVaR·베타·HHI·분산비율)와 최적화 대안(최소분산·최대샤프·리스크
패리티·균등비중)은 이 조건부 구조를 드러내기 위한 도구다. 어느 하나의
숫자도 단독으로 "좋은 포트폴리오"를 증명하지 않는다.

## 2. Markowitz 평균-분산 모형 (1952)

Markowitz는 자산을 개별적으로 평가하는 대신 포트폴리오 전체의 기대수익
$E = w^\top \mu$와 분산 $V = w^\top \Sigma w$의 상충관계를 분석했다.
주어진 기대수익에서 분산을 최소화하는 포트폴리오들의 집합이 효율적
프론티어다 [1]. 분산이 개별 자산 분산의 가중평균이 아니라 공분산을
포함한다는 점이 분산투자의 수학적 근거다. 상관이 완벽하지 않은 자산을
결합하면 같은 기대수익에서 분산을 낮출 수 있다.

세 가지 동등한 정식화가 있다.

1. 목표수익 제약 하 분산 최소화: $\min \frac12 w^\top\Sigma w$ s.t.
   $w^\top\mu = \bar r$, $\mathbf 1^\top w = 1$
2. 위험 상한 하 수익 최대화
3. 위험회피도 $\lambda$를 둔 효용 최대화:
   $\max w^\top\mu - \frac{\lambda}{2} w^\top\Sigma w$

이 프로그램의 프론티어는 (3)의 $\lambda$ 스윕으로 그린다. 볼록 문제이므로
전역 최적해가 존재하고 수치적으로 안정적이지만, 그 안정성은 **주어진
입력에 대해서만** 성립한다.

### 2.1 왜 평균 추정이 치명적인가

표본 평균의 표준오차는 $\sigma/\sqrt{T}$다. 연 변동성 20%인 자산의
기대수익률을 표준오차 2%p로 추정하려면 약 100년이 필요하다. 반면
공분산은 상대적으로 빠르게 수렴한다. 최적화기는 이 비대칭을 악용한다.
추정 오차로 우연히 높게 나온 $\hat\mu_i$에 자본을 집중하는 것이다.
Michaud가 이를 "오차 극대화(error maximization)"라 불렀다. 제약
(long-only, 비중 상한)은 이 극단화를 완화하는 정규화 장치로 기능한다.

DeMiguel, Garlappi, Uppal(2009)은 14개 최적화 모형과 7개 데이터셋에서
어느 모형도 표본 외(out-of-sample)로 단순 균등비중(1/N)을 일관되게
이기지 못함을 보였다. 25개 자산에서 평균-분산이 1/N을 이기려면 약
3,000개월의 추정 기간이 필요하다는 계산도 제시했다 [2]. 이 결과는
최적화가 무의미하다는 뜻이 아니라, **추정 오차를 통제하지 않은 최적화의
표본 내 우위가 표본 외에서 사라진다**는 뜻이다. 그래서 이 프로그램은
균등비중을 항상 비교 기준으로 함께 제시한다.

## 3. CAPM과 베타 (Sharpe, 1964)

모든 투자자가 평균-분산 최적화를 하고 무위험자산으로 차입·대출할 수
있다면, 균형에서 모두가 시장 포트폴리오를 보유하고 자산의 기대 초과수익은
시장과의 공분산, 즉 베타 $\beta_i = \mathrm{Cov}(R_i,R_M)/\mathrm{Var}(R_M)$에
비례한다 [3].

$$
E[R_i] - r_f = \beta_i \,(E[R_M] - r_f)
$$

검수 관점에서 베타·알파·추적오차·정보비율은 "벤치마크 대비 어떤 위험을
지고 있는가"를 분해한다. 다만 CAPM의 가정(동일한 기대, 마찰 없는 시장,
관측 가능한 시장 포트폴리오)은 현실에서 성립하지 않으며, 실증적으로도
베타만으로 횡단면 수익률을 설명하기 어렵다는 비판이 축적돼 있다. 베타는
진실의 측정치가 아니라 하나의 위험 렌즈다.

## 4. Black-Litterman: 균형을 사전분포로 (1992)

Black과 Litterman은 표본 평균을 그대로 쓰지 않고, 시장 비중 $w_{\text{mkt}}$가
최적이라는 가정에서 역산한 균형 기대수익 $\Pi = \delta \Sigma w_{\text{mkt}}$를
사전분포로 삼은 뒤 투자자의 견해(view)를 베이지안 방식으로 결합한다 [4].

$$
\mu_{BL} = \left[(\tau\Sigma)^{-1} + P^\top \Omega^{-1} P\right]^{-1}
\left[(\tau\Sigma)^{-1}\Pi + P^\top \Omega^{-1} q\right]
$$

견해가 없으면 결과는 시장 비중으로 수렴하므로, 최적화의 출발점이
"아무것도 모른다"는 균형 상태가 된다. 이는 추정 오차 문제에 대한
구조적 답변이다. 단, $\tau$와 $\Omega$(견해의 확신도) 설정이 결과를
좌우하므로 주관성이 사라지는 것이 아니라 명시적으로 드러날 뿐이다.
이 프로그램은 아직 Black-Litterman을 구현하지 않았으며, 로드맵 항목이다.

## 5. 리스크 패리티: 수익 예측을 포기하는 최적화

리스크 패리티는 기대수익을 추정하지 않고 각 자산의 리스크 기여
$RC_i = w_i (\Sigma w)_i / (w^\top \Sigma w)$를 균등하게 만든다.
$\mu$ 추정을 회피하므로 오차 극대화의 주요 경로를 차단하지만, 대가로
저변동 자산(채권)에 자본이 집중되고 레버리지 없이는 기대수익이 낮아질
수 있다. "수익을 예측할 수 없다면 위험 배분이라도 균형 있게"라는
철학이며, 최소분산과 함께 $\mu$-free 최적화의 대표 예다. 이 프로그램은
감쇠 고정점 반복으로 리스크 기여를 균등화한다.

## 6. Kelly 기준: 성장률 최적화와 그 위험 (1956)

Kelly는 반복 베팅에서 로그 자산의 기대 성장률을 최대화하는 비중을
도출했다 [5]. 정규 근사에서 단일 자산 Kelly 비중은
$f^* = \mu_{\text{excess}} / \sigma^2$이며, 다자산으로는
$f^* = \Sigma^{-1}\mu$로 확장된다. 이는 평균-분산 효용에서 위험회피도
$\lambda = 1$인 경우와 연결된다.

문제는 $f^*$가 $\mu$에 선형으로 민감하다는 점이다. $\mu$를 두 배로
과대추정하면 비중도 두 배가 되고, 과대 베팅은 과소 베팅보다 성장률을
훨씬 빠르게 파괴한다(2배 Kelly에서는 기대 성장률이 0이 된다).
그래서 실무에서는 half-Kelly 같은 분수 Kelly가 표준적 절충이다.
이 프로그램의 `kelly_fraction`은 기본값으로 0.5 분수를 적용한다.

## 7. 공분산 추정: 수축(shrinkage)과 강건 최적화

자산 수 $N$이 관측 수 $T$에 비해 크면 표본 공분산은 악조건(ill-conditioned)이
되고, 최적화기는 가장 작은 고유값 방향의 추정 오차를 파고든다.
Ledoit-Wolf 수축은 표본 공분산을 구조화된 목표 행렬 $F$ 쪽으로 끌어당긴다 [6].

$$
\hat\Sigma = (1-\delta) S + \delta F
$$

이 프로그램은 $F = \frac{\mathrm{tr}(S)}{N} I$인 단순 수축을 제공하며,
$\delta$는 사용자가 지정한다(데이터 기반 최적 강도 추정은 미구현).
강건 최적화(robust optimization)는 한 걸음 더 나아가 $\mu$와 $\Sigma$의
불확실성 집합 안에서 최악의 경우를 최적화한다. 보수적이지만 추정 오차에
대한 명시적 보험료를 지불하는 셈이다.

## 8. 백테스트의 함정: 과적합과 체제 변화

- **표본 내 최적화 ≠ 검증.** 전체 기간으로 최적화한 비중을 같은 기간에
  적용한 성과는 낙관 편향을 가진다. 이 프로그램의 walk-forward는
  과거 구간으로만 추정하고 다음 구간을 보유하는 표본 외 평가를 강제한다.
- **거래비용·회전율.** 최적 비중은 입력 변화에 민감해 회전율이 높다.
  비용을 무시한 백테스트는 실현 불가능한 성과를 보여준다. 이 프로그램은
  리밸런싱마다 회전율에 비례한 비용을 차감한다.
- **다중 검정 과적합.** 많은 전략·파라미터를 시도해 가장 좋은 것을
  고르면 우연히 좋은 결과가 선택된다. 시도 횟수를 기록하고, 단순한
  기준(균등비중, 현재 비중)과 비교해야 한다.
- **체제(regime) 변화.** 상관관계는 위기 시 급등하는 경향이 있어 평시의
  공분산으로 계산한 분산 효과는 정작 필요할 때 사라질 수 있다.
  VaR/CVaR와 MDD는 이 꼬리 위험을 부분적으로 드러내지만, 역사적
  VaR은 표본에 없는 사건을 말해주지 않는다.
- **생존 편향·룩어헤드.** 상장폐지 종목을 제외한 가격 데이터, 수정주가
  처리, 배당 누락은 성과를 부풀린다. 입력 데이터의 출처와 정의를
  확인하는 것이 검수의 첫 단계다.

## 9. 결론: 최적해는 답이 아니라 질문이다

학술 문헌이 공통으로 가리키는 결론은 다음과 같다.

1. 최적화의 수학은 정확하지만, 입력 추정이 부정확하다. 특히 $\mu$.
2. 따라서 좋은 퀀트 검수는 단일 최적 비중을 제시하는 것이 아니라,
   **가정을 바꿨을 때 답이 얼마나 흔들리는지**를 보여주는 것이다.
3. 제약, 수축, 균형 사전분포, $\mu$-free 방법, 분수 Kelly, 표본 외
   검증은 모두 같은 목적, 즉 추정 오차에 대한 강건성을 위한 장치다.
4. 균등비중 같은 단순 기준을 이기지 못하는 복잡한 모형은 채택 근거가
   약하다.

이 프로그램은 그 검수 과정을 재현 가능하게 만드는 도구이며, 어떤 비중이
"최적"인지는 사용자의 목적함수·제약·견해가 정한다.

## 참고문헌

1. Markowitz, H. (1952). Portfolio Selection. *Journal of Finance* 7(1),
   77–91. 해설: https://ceopedia.org/index.php/Theory_of_portfolio
2. DeMiguel, V., Garlappi, L., & Uppal, R. (2009). Optimal Versus Naive
   Diversification. *Review of Financial Studies* 22(5), 1915–1953.
   https://www.convexpi.ai/papers/74a985f5-b8d2-4d8b-8a21-23096588bd40
3. Sharpe, W. F. (1964). Capital Asset Prices. *Journal of Finance* 19(3),
   425–442. 해설: https://sigmasquared.co/education/capm
4. Black, F., & Litterman, R. (1992). Global Portfolio Optimization.
   *Financial Analysts Journal* 48(5), 28–43.
   해설: https://docs.mosek.com/portfolio-cookbook/estimationerror.html#improve-the-optimization
5. Kelly, J. L. (1956). A New Interpretation of Information Rate.
   *Bell System Technical Journal* 35(4), 917–926.
   해설: https://sigmasquared.co/education/kelly-criterion
6. Ledoit, O., & Wolf, M. (2004). A Well-Conditioned Estimator for
   Large-Dimensional Covariance Matrices. *Journal of Multivariate
   Analysis* 88(2), 365–411; Honey, I Shrunk the Sample Covariance
   Matrix. *Journal of Portfolio Management* 30(4), 110–119.
   해설: https://cpoli.github.io/financialkit/history/portfolio_breakthroughs.html
