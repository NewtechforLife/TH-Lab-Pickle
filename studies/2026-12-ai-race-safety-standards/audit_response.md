# 제3자 독립검증 대응 기록 — Study 24 (2026-12-ai-race-safety-standards)

**대응일**: 2026-12-23 (KST)
**대상 보고서**: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-23 1차 감사: 종합 **8.0/10**, **조건부 보류** — 치명 0건, 중대 1건 M-1, 경미 12건 m-1~m-12; 같은 보고서 끝에 append된 **Round 2 재감사**: 종합 **9.2/10**, **공개 가능** — 치명 0·중대 0·미해소 0, 신규 경미 4건 N-1~N-4). 이 보고서 파일 원문은 **수정하지 않고 그대로 보존**했으며, 이 문서는 그에 대한 수정 내역과 재검증 증거만 기록한다.
**범위**: M-1과 m-1~m-12 전건 수정·로컬 재검증 완료(§1–4). Round 2 재감사가 별도 독립검증 에이전트에 의해 2026-12-23 완료되었고(9.2/10, 공개 가능), 그 신규 경미 4건(N-1~N-4)과 Round 2 상태 동기화를 §6에 기록했다. `theory.py`·`env_continuous.py`·`env_market.py`·`experiments.py`의 AST 정규화 코드 해시(`code_sha256 = 753cf289…58bef`)는 바꾸지 않았으므로(문서화용 docstring만 수정) 104개 조건의 part와 병합 JSON, ZIP의 실험 산출물은 바이트 동일하게 유지된다(병합 JSON SHA-256 `782c004df6b3dabfb6b86ce41ed0874f03a9473dfac13e02399def0c02d6a5e6`).

## 1. 한 눈에 보는 해소 현황

| 항목 | 내용 | 상태 | 주요 수정 위치·증거 |
|---|---|---|---|
| **M-1** (중대) | `paper/main.tex` 472·632행 $\alpha=0.2$ 예시에 `p5_c40` 값(0.3704) 오배선 → `p5_alpha02`(0.1818, $x^{\star}=0.6098$)로 교체 | **해소** | `src/build_tables.py`: `QstarCforty`/`RsQstarCforty` 제거, `QstarAlphaZeroTwo`·`XstarAlphaZeroTwo` 신설(`p5_alpha02`의 `q_star`·`x_star`); `paper/main.tex` 472·632행 문장 교체. 회귀 테스트 `test_audit_M1_alpha02_example_uses_p5_alpha02_macro`, `test_audit_m12_condition_macros_are_bound_to_the_matching_condition_and_sentence` |
| **m-1** (경미) | README 2곳·색인 S24의 낡은 최대 편차 P4(a) 0.26330→**0.26333**, P5 0.14393→**0.14985** | **해소** | `README.md`·`README.ko.md`·`knowledge/RESEARCH_INDEX.json` S24 `key_numbers`/`validation.measured`. 회귀 테스트 `test_audit_m1_readme_and_index_deviations_match_results` |
| **m-2** (경미) | P4(a) 격차·비율·"선두 격차 최대" 서술에 내부영역 $H_i/k_i\le1$ 조건 명시 | **해소** | `paper/main.tex` Proposition 4(a) 뒤 문장, `src/theory.py` P4(a) docstring, `manuscript_kr.md` §2.4(a). 테스트 `test_audit_m2_p4a_interior_condition_printed_and_witness`, `test_audit_m2_follower_gap_can_exceed_leader_gap_outside_interior`; `verify_theory.py` `g4a_asym_routes`에 포화 코너 조건 집합 추가 |
| **m-3** (경미) | P5 "$G\le0$이면 준수 우세"에 $\theta(S+G)\ge\alpha F$ 조건 명시 | **해소** | `paper/main.tex` Proposition 5·부록 P5, `src/theory.py` P5 docstring·`p5_qstar` docstring, `manuscript_kr.md` §2.5. 테스트 `test_audit_m3_p5_compliance_dominance_condition`; `verify_theory.py` `g5_wash_routes`에 겹침 구간($G\le0,\ T<0$) 양쪽 표본 추가 |
| **m-4** (경미) | P3 $H_{TM}$ 정의역($H_{TM}\le k\bar m$, $D_M=0$ 분기) 명시 + 부록 "볼록 이차식·단일 교차" 서술 정정 | **해소** | `paper/main.tex` Proposition 3·부록 P3, `src/theory.py` P3 docstring, `manuscript_kr.md` §2.3. 테스트 `test_audit_m4_htm_domain_and_appendix_correction`; `verify_theory.py` `g3_instrument_routes`에 분기·두 번째 교차 검사 추가 |
| **m-5** (경미) | P4(b) $p_i^{\star},e_i^{\star}$ 비교정태에 $|\mathcal A|\ge2$ 조건(및 $|\mathcal A|=1$ 예외) 명시 | **해소** | `paper/main.tex` Proposition 4(b), `src/theory.py` P4(b) docstring. 테스트 `test_audit_m5_p4b_active_set_condition_printed_and_single_firm_witness`; `verify_theory.py` `g4b_kkt_routes`에 $|\mathcal A|=1$ 검사 추가 |
| **m-6** (경미) | P2 표 `delta07`($\delta=\delta^{\star}$) 부동소수점 경계행 `−0.000 / N` → `0.000 / Y` | **해소** | `src/build_tables.py` `BOUNDARY_TOL = 1e-12`로 표의 잔여·유지 플래그 판정(캡션에 허용오차 명시). 테스트 `test_audit_m6_p2_boundary_uses_tolerance` |
| **m-7** (경미) | fig3 라벨 가림·fig3(b) 내부영역 범위·fig4(a) 주석 겹침·표식 범례·fig4(b) $x^{\star}$ 범례 | **해소** | `src/make_figures.py`: fig3(a) 범례를 `lower right`로 이동, fig3(b) 표본을 $H\le k/(1+\lambda)=86.96$로 절단·제목 `interior regimes a_z<1`, fig4(a) 기업별 오프셋·기업 표식 2종 범례 추가, fig4(b) $x^{\star}$ 사각형 조건점 범례 추가; `paper/main.tex` fig3 캡션 갱신. 테스트 `test_audit_m7_figures_labels_legend_and_interior_range` |
| **m-8** (경미) | 초록 "exceeds $\delta^{\star}$" → "is at least $\delta^{\star}$" (명제 2의 $\delta\ge\delta^{\star}$와 통일) | **해소** | `paper/main.tex` 초록·결론("only at or above a discount threshold"). 테스트 `test_audit_m8_abstract_operator_matches_proposition` |
| **m-9** (경미) | P1 문단 "a lower liability share"에 $\beta=0.9$가 섞인 표현 정리 | **해소** | `paper/main.tex` P1 결과 문단: "a lower liability share gives … at $\beta=0.2$ and … at $\beta=0.1$, while a higher share gives … at $\beta=0.9$". 테스트 `test_audit_m9_beta_share_wording_and_m10_deviation_gains` |
| **m-10** (경미) | P1 "The best deviation is a downward one" 근거 문장 보강 | **해소** | `paper/main.tex` P1 문단: 위쪽(+\$0.1\$) 이득 $\RsDevgain=-0.273$, 아래쪽(−0.1) 이득 $\RsDevgainDown=-0.270$을 둘 다 제시("every unilateral deviation lowers the payoff"). `src/build_tables.py`에 `DevgainDown` 파생 매크로 추가. 테스트 `test_audit_m9_beta_share_wording_and_m10_deviation_gains` |
| **m-11** (경미) | `verify_theory.py` 사실상 공허한 검사·집행 경계 양쪽 표본 미구현·G1 범위 | **해소** | `src/verify_theory.py`: 634행 "defined" 검사를 집행 경계 $q^{\star}(A+\alpha C_F)=\Delta D$의 $A$ 해법 $A_e=\Delta D/q^{\star}-\alpha C_F$의 양쪽 부호 반전·항등식 검사로 교체; `g4a`의 `… else True` 삼항 제거(포화 코너는 별도 조건 검사); `g4b`·`g5`에 코너·겹침 검사 추가; 모듈 docstring의 경계 목록을 구현과 일치. `src/check_numbers.py` G1을 `src/*.py`까지 확장(`g.check(True …)`, `… if … else True`, `x > 0 or x < 0` 자리표시 패턴). 검사 수 979→**1103**(실질 검사만). 테스트 `test_audit_m11_verify_theory_has_no_placeholder_and_samples_enforcement_boundary`, `test_verify_theory_has_no_self_cancelling_check` |
| **m-12** (경미) | `check_numbers.py` 산문 수 게이트의 의미 한계 검토·M-1 유형 배선 불일치 차단 | **부분 해소(한계 명시)** | 산문 수 게이트("임의의 매크로 값과 일치하면 통과")의 의미는 바꾸지 않았다(§4 참조). 대신 Study 24 안에서 조건 파생 매크로 16개의 **조건–매개변수–문장** 교차 점검 테스트 `test_audit_m12_condition_macros_are_bound_to_the_matching_condition_and_sentence`(매크로 이름·spec·결과 JSON 조건 hyper·표 셀·`main.tex` 절의 매개변수 표기까지 대조)와 `test_audit_M1_…`를 추가해 M-1 유형 오배선을 차단한다. 공통 `platform/` 수준의 문장-매개변수 게이트는 미구현 — 교훈 L-157로 기록 |

회귀 테스트는 `tests/test_race_safety.py`에 14개를 추가해 36 → **50개**가 되었고 전부 통과한다. 공통 적용 교훈은 `TH-Lab/knowledge/LESSONS_LEARNED.md`에 **L-157~L-160**으로 선별 반영했다(§5). 일회성 문구·숫자·그림 수정은 교훈에서 제외했다.

## 2. 항목별 상세

### M-1 (중대) — $\alpha=0.2$ 예시 수치 오배선(0.3704 vs 0.1818)

- **사실 확인**(보고서와 일치): 조건 `p5_alpha02`($c=32,c_w=2,\beta=0.5,D=1000,q_H=0.01,q_L=0.06,\theta=0.7,\alpha=0.2,S=40,F=20,A=10,C_F=30$)에서 $G=5$, $T=\theta(S+G)-\alpha F=0.7\times45-0.2\times20=27.5$, $q^{\star}=5/27.5=\mathbf{0.1818}$, $x^{\star}=(35-10)/(35+0.2\times30)=\mathbf{0.6098}$. 기존 매크로 `RsQstarCforty`는 `p5_c40`($c=40$, $G=13$)에 배선되어 0.3704를 출력했다. 표 `tab_p5_wash.tex`에는 `alpha02` 행 0.1818·`c40` 행 0.3704가 따로 찍혀 있었다.
- **수정**:
  1. `src/build_tables.py`: `d["QstarCforty"]`와 `add("RsQstarCforty", …)` 제거; `d["QstarAlphaZeroTwo"] = _cond(res, "p5_alpha02")["theory"]["q_star"]`, `d["XstarAlphaZeroTwo"] = _cond(res, "p5_alpha02")["theory"]["x_star"]` 추가; 매크로 `RsQstarAlphaZeroTwo`(0.1818), `RsXstarAlphaZeroTwo`(0.6098) 신설. 매크로 수 225 → **227**(제거 1 + 추가 3: 위 2개와 m-10의 `RsDevgainDown`).
  2. `paper/main.tex` P5 결과 문단: "raising $\alpha$ to $0.2$ gives $q^{\star}=\RsQstarAlphaZeroTwo$ and lowers $x^{\star}$ to $\RsXstarAlphaZeroTwo$".
  3. `paper/main.tex` 토론 문단: "a higher $\alpha$ raises $q^{\star}$ too (to $\RsQstarAlphaZeroTwo$ at $\alpha=0.2$) and lowers $x^{\star}$ (to $\RsXstarAlphaZeroTwo$)".
- **회귀 테스트**: `test_audit_M1_alpha02_example_uses_p5_alpha02_macro` — 결과 JSON의 `p5_alpha02` `q_star=0.1818`·`x_star=0.6098`, `p5_c40` 0.3704, 매크로 값, `macro_claims.json` spec, `main.tex` 두 문장, `tab_p5_wash.tex` `alpha02` 행 일치, `RsQstarCforty` 부재를 확인.
- 수치·이론·실험 변경 없음.

### m-1 (경미) — README·색인의 낡은 시뮬레이션 편차

- 결과 JSON에서 재계산한 최대 편차: P4(a) **0.263333** (`p4a_equal` `harm_2`: 9.8633 vs 9.6), P5 **0.149855** (`p5_base` `cost_wash`: 37.4888 vs 37.3390). 생성 표 `tab_sim_summary.tex`와 매크로 `RsPfourADev=0.263`, `RsPfiveDev=0.150`은 원래 올바르다.
- `README.md`·`README.ko.md` 핵심 수치 문단과 `knowledge/RESEARCH_INDEX.json` S24의 `key_numbers`(P4(a)·P5)·`validation.measured`를 0.26333 / 0.14985로 정정. 회귀 테스트가 `build_tables.derived()`와 세 문서의 문자열을 대조한다.

### m-2 (경미) — P4(a) 내부영역 조건

- 수정 문장(Proposition 4(a)): "The last expression is the interior-regime form and requires $H_i/k_i\le 1$ (which holds for all baseline conditions); when $H_i/k_i>1$ the social audit is capped at $1$ and the gap is $1-\beta H_i/k_i< (1-\beta)H_i/k_i$. In the interior regime the leader (largest $H_i/k_i$) audits most and carries the largest absolute gap, and the ratio of two firms' audit levels is $(H_i/k_i)/(H_j/k_j)$." 초록도 "the absolute audit gap in the interior regime $H_i/k_i\le 1$ is $(1-\beta)H_i/k_i$"로 맞췄다. `src/theory.py` P4(a) docstring, `manuscript_kr.md` §2.4(a) 동기화.
- 반례 확인: $\beta=0.4$, $H_i/k_i=2$이면 $a_i^o=1$, $a_i^N=0.8$, 실제 격차 0.2 vs 공식 1.2. 같은 집합에서 후발 $H/k=1.5$의 격차 0.4가 선두 격차 0.2보다 크다(`verify_theory.py` `P4A_SETS`의 포화 코너 집합으로 회귀 고정). 12개 기준 조건 전부 $H_i/k_i\le0.5$로 내부(테스트로 확인).

### m-3 (경미) — P5 "$G\le0$이면 준수 우세"의 조건

- 수정: "If $G\le 0$ and $\theta(S+G)\ge\alpha F$ compliance is weakly dominant (autonomous compliance); if $G>0$ and $\theta(S+G)\le\alpha F$ auditing cannot deter; in the remaining case $G\le 0$ and $\theta(S+G)<\alpha F$ washing is cheaper above $q=G/[\theta(S+G)-\alpha F]$." 부록·`theory.py` docstring·`manuscript_kr.md` §2.5 동기화. `p5_qstar` docstring에 겹침 구간($G\le0,\ T<0$)은 함수 범위 밖이며 `p5_gap`으로 판정한다고 명시(코드 동작은 바꾸지 않음: 기준 매개변수에서 $G\le0$이면 항상 $T>0$).
- 반례 확인(보고서와 동일): $c=26.9$, 나머지 기준 → $G=-0.1$, $\theta=0.7,S=40,\alpha=0.5,F=60$ → $T=-2.07$; $q=1$에서 `p5_gap` $=-1.97<0$으로 위장이 더 싸다. 겹침 교차점 $q=G/T=0.0483$ 양쪽 부호 반전을 `verify_theory.py` `g5_wash_routes`에서 검사.

### m-4 (경미) — P3 $H_{TM}$ 정의역과 부록 서술

- Proposition 3 식 뒤에 "where $H_{TM}$ is the root on the mandate branch $D_M=0$ and is valid when $H_{TM}\le k\bar m$" 추가. 기준값 $H_{TM}=46.48\le k\bar m=80$, $D_M(H_{TM})=0$.
- 부록 P3의 "each $J_z$ is the sum of convex quadratics and constants … at most one crossing each" 문장을 정정: $H\le k$에서 $N,S,T$는 $H^2$ 계수 $[(1-\beta)^2-1]/(2k)<0$, $I$는 $-(2\lambda+\lambda^2)/(2k)-1/(2k)<0$인 **오목** 이차식이고, $J_M$은 $k\bar m$까지 $J^o$의 곡률을 공유하고 그 위에서는 선형이다. $N,S,T$ 사이의 쌍별 차이는 $H$에 대해 선형이라 한 번만 교차한다. $J_T=J_M$은 $D_M=0$ 분기에서 \eqref{eq:switchTM}의 양의 근(정의역 $H_{TM}\le k\bar m$)을 주고, 천장 분기($H>k\bar m$)에서 한 번 더 교차한다(기준 보정 $H\approx170.7>k=100$; 이 지점에서 $a_I=1$로 보험이 가장 싸다: $J_I=50.50 < J_T=J_M\approx68.18$). 이 두 번째 교차는 내부영역 $H\le k$ 밖이라 사다리에 들어오지 않는다. `verify_theory.py` `g3_instrument_routes`가 $H_{TM}\le k\bar m$, $D_M(H_{TM})=0$, 두 번째 교차 존재·$H>k$·$J_I<J_T$를 검사한다.

### m-5 (경미) — P4(b) 비교정태의 $|\mathcal A|$ 조건

- 수정: "On a fixed active set with $|\mathcal A|\ge2$, $p_i^{\star}$ increases in $B$, $\gamma$ and its own $H_i$ and decreases in $k_i$; … and, on the same active set, $e_i^{\star}$ increases in $B$ and its own $H_i$ and decreases in $k_i$ and, for a firm above the geometric mean of $x$, in $\gamma$ (when $|\mathcal A|=1$ the single active firm has $p_i^{\star}=1-e^{-\gamma B}$ and $e_i^{\star}=B$, independent of $H_i$ and $k_i$)."
- `theory.py` P4(b) docstring 동기화. `verify_theory.py` `g4b_kkt_routes`에 $B=0.05$로 $|\mathcal A|=1$인 경우를 추가해 $p=1-e^{-\gamma B}$, $e=B$, $H_i$ 무관을 검사. 기준 5기업 집합은 활성 4개($|\mathcal A|=4$)로 영향 없음.

### m-6 (경미) — P2 표 `delta07` 경계행

- `delta07`($\delta=\delta^{\star}=0.7$)의 이론 잉여는 수학적으로 0이지만 부동소수점 $-4.44\times10^{-16}$로 `sustained` 플래그(`>= 0`)가 0이 되어 표가 "−0.000 / N"을 찍었다.
- `src/build_tables.py`에 `BOUNDARY_TOL = 1e-12`를 도입해 표 생성 시 $|\text{surplus}|\le$ tol이면 잔여를 `0.000`으로, `sust.`를 `Y`로 표시하고 캡션에 허용오차를 명시했다. 실험 코드(`experiments.py`)와 결과 JSON의 원시 `sustained` 값은 바꾸지 않았다(코드 해시·재실행 불변을 우선; 이론값 자체와 `verify_theory.py`의 $\delta^{\star}$ 양쪽 부호 반전 검사는 원래 옳다). 회귀 테스트가 `delta07` 행의 `0.000 & Y`, `delta06` N, `delta09` Y를 고정한다.

### m-7 (경미) — 그림 3·4 가독성

- fig3(a): 전환선 라벨 $H_{NS},H_{ST},H_{TM}$을 가리던 범례를 빈 공간인 오른쪽 아래(`lower right`)로 옮겨 네 라벨 모두 보인다(재생성된 PNG 육안 확인).
- fig3(b): 제목과 달리 $D_I$ 곡선이 내부영역 경계 $a_I=1$($H=k/(1+\lambda)=86.96$) 너머 $H=92$까지 그려지던 문제를 고쳐 표본 구간을 $[2,86.96]$로 자르고 경계선을 표시, 제목을 "(b) distortions (interior regimes $a_z<1$)"로 바꿨다. 캡션에도 내부영역 범위·$D_M$ 정의를 명시.
- fig4(a): 기업 1~5 주석에 기업별 오프셋을 주어 점·곡선과 겹치지 않게 하고, 기업 표식(원 $p_i^{\star}$, 사각형 $e_i^{\star}$)을 범례에 추가.
- fig4(b): $x^{\star}$ 사각형 조건점의 범례 항목 추가.
- 회귀 테스트는 `make_figures.py` 소스의 범례·오프셋·내부영역 절단과 `main.tex` 캡션을 검사하고, $H=92$에서 $a_I=\min\{1,1.15\times92/100\}=1$(포화)임을 수치로 확인한다.

### m-8 (경미) — 초록의 "exceeds $\delta^{\star}$"

- 초록: "if and only if the discount factor is at least $\delta^{\star}=\RsDeltastar$" (명제 2의 $\delta\ge\delta^{\star}$와 통일). 결론의 "only above a discount threshold"도 "only at or above a discount threshold"로 맞췄다. `manuscript_kr.md`는 원래 $\delta\ge\delta^{\star}$였다.

### m-9 (경미) — P1 문단의 "lower liability share"

- "a lower liability share gives $a^{\star}=\RsAstarBetatwenty$ at $\beta=0.2$ and $\RsAstarBetaten$ at $\beta=0.1$, while a higher share gives $\RsAstarBetaninety$ at $\beta=0.9$"로 분리. `manuscript_kr.md`는 $\beta$ 값을 중립적으로 나열해 수정 불필요.

### m-10 (경미) — P1 "best deviation is a downward one"

- 균형이 내부 최적이므로 어느 방향 이탈도 손실이다. 기준 잡음 없는 값: 위쪽 $a+0.1$ 이득 **−0.27283**, 아래쪽 $a-0.1$ 이득 **−0.27003**(아래쪽 손실이 0.0028 작음). 문장을 "At the baseline every unilateral deviation lowers the payoff: the deviation gain from raising $a$ by $0.1$ is $\RsDevgain<0$ and the gain from lowering it by $0.1$ is $\RsDevgainDown<0$."로 바꾸고 ` DevgainDown` 파생 매크로($-0.270$, f3)를 추가했다. 시뮬레이션 `dev_gain`은 위쪽 이탈($a_d=\min(0.99,a+0.1)$) 정의 그대로 둔다.

### m-11 (경미) — `verify_theory.py` 공허 검사·집행 경계 양쪽 표본·G1 범위

- (i) 집행 경계 $q^{\star}(A+\alpha C_F)=\Delta D$를 $A$에 대해 풀어 $A_e=\Delta D/q^{\star}-\alpha C_F$를 구하고, $|\text{emargin}(A_e)|<10^{-10}$과 $A_e(1\pm10^{-4})$ 양쪽 부호 반전, 커밋 비교 항등식 $J(q^{\star},1)-J(0,0)=q^{\star}(A+\alpha C_F)-\Delta D=-\text{emargin}(A)$을 각 P5 집합(5개)에서 검사한다. 기존 `emargin(A) > 0 or emargin(A) < 0` "defined" 검사는 삭제했다.
- (ii) `g4a_asym_routes`의 `… if (ao < 1 and aN < 1) else True` 삼항을 제거: 항상 `gap == a_opt − a_N`을 검사하고, 내부에서는 폐형과 일치, 포화 코너 집합에서는 폐형이 격차를 **엄격히 과대평가**함과 코너 항등식 $1-\min(1,\beta H_i/k_i)$을 검사한다. 포화 코너에서는 후발 격차가 선두보다 클 수 있음을 확인.
- (iii) 추가 검사: P3 $H_{TM}$ 분기·두 번째 교차, P4(b) $|\mathcal A|=1$, P5 겹침($G\le0, T<0$) 교차 양쪽·$G\le0,T\ge0$ 준수 우세. 검사 수 979 → **1103** (13묶음, 실패 0, 최대 잔차 1.269e-08).
- (iv) `src/check_numbers.py` G1을 `tests/*.py`와 `src/*.py` 모두 AST 스캔하도록 확장: `assert`/`g.check`/`assertTrue`의 상수 참·`… or True`·`… if … else True` 삼항, 그리고 `x > 0 or x < 0` 자리표시 비교(BoolOp 양쪽이 같은 좌변의 0 비교)를 잡는다. `g.check` 호출에 메시지 인자가 없으면 결함으로 본다. 모듈 docstring의 경계 목록도 구현과 일치시켰다.

### m-12 (경미) — 산문 수 게이트의 한계

- 보고서 지적대로 `check_numbers.py`의 산문 수 검사는 수치 리터럴이 **어떤** 매크로 값과 같으면 통과한다. 이 게이트를 문장–매크로 이름 대조로 바꾸는 일반 해법은 `platform/` 수준의 공통 설계가 필요하므로 이번 수정 범위에서는 의미를 바꾸지 않았다(한계 명시).
- 대신 Study 24 안에서 M-1 유형 오배선을 차단하는 회귀 테스트를 추가했다:
  - `test_audit_m12_condition_macros_are_bound_to_the_matching_condition_and_sentence`: P5 예시 매크로 16개에 대해 `macro_claims.json` spec(`derived:<key>`) → 결과 JSON의 해당 조건·필드, 조건의 hyper가 기준 조건과 다른 매개변수 집합, 매크로 값, 그리고 `main.tex`에서 그 매크로를 포함한 절에 해당 매개변수 표기($\theta=0.5$, $\alpha$ to $0.2$, $A=20$, $q_L=0.04$, $\beta=0.2$, $F=40$, $S=60$, $c=28$ 등)가 함께 인쇄되었는지를 대조한다.
  - `test_audit_M1_alpha02_example_uses_p5_alpha02_macro`가 $\alpha=0.2$ 예시를 표 행·결과 JSON·매크로와 함께 고정한다.
- 공통 적용 교훈은 L-157(매크로 이름·조건·문장 매개변수 교차 점검)로 기록했다.

## 3. 재검증·게이트 결과 (수정 반영 후)

수정 순서: `verify_theory.py` → `build_tables.py` → `make_figures.py` → `tectonic -X compile main.tex` → `verify_bib.py` → `build_package.py` → `check_numbers.py --json` → `pytest -q tests` → `platform/audit_repo.py --skip-tests`.

| 게이트 | 결과 |
|---|---|
| `verify_theory.py` | **PASS** — 13묶음, **1103검사**, 실패 0, 최대 잔차 1.269e-08 |
| 실험 재실행 필요 여부 | 불필요 — `code_sha256` 불변(753cf289…58bef), 104 part provenance 문제 0, 병합 JSON SHA-256 `782c004df6b3dabfb6b86ce41ed0874f03a9473dfac13e02399def0c02d6a5e6` 불변 |
| `build_tables.py` | 매크로 **227**개, 표 10개, 매크로 주장 227건 |
| `make_figures.py` | 그림 4종 재생성, `figures/`와 `paper/figures/` 바이트 동일 |
| Tectonic | `paper/main.pdf` 재컴파일 PASS (17쪽, 경고 0) |
| `verify_bib.py` | 31/31 일치(arXiv 10·DOI 21), 인용 31, 오류 0 (main.tex 해시 갱신 반영) |
| `build_package.py` | ZIP 재빌드, `audit_response.md` 포함 |
| `check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 227=주장 227, 값 불일치 0, 재생성 불일치 0, PDF 누락 0, 산문 수 불일치 0, 수식 주장 18 실패 0, 표 10/10, 그림 4/4, G1–G4 발견 0, ZIP 동일성 0 |
| `pytest -q tests` | **50 passed** (기존 36 + 감사 회귀 14) |
| `platform/audit_repo.py --skip-tests` | 결과는 최종 보고 참조(색인이 `docs/`보다 앞선 상태의 L-148 hub-sync 실패는 예상대로 남음; 그 외 전 항목 PASS) |

## 4. 남겨 둔 한계 (Round 1 시점 기록)

- 산문 수 게이트(m-12)는 여전히 "임의 매크로 값 일치" 규칙이다. Study 24는 조건–매개변수–문장 교차 테스트로 보완했으나, 다른 연구에 공통으로 적용할 문장 수준 게이트는 `platform/` 공통 작업이 필요하다(L-157).
- `experiments.py`의 `_p2_theory["sustained"]`는 부동소수점 경계에서 0을 반환한다. 표 표시(m-6)는 허용오차로 고쳤고 실험 코드·part 해시·병합 JSON은 불변을 위해 그대로 두었다.
- 이 기록(§1–5)은 Round 1 수정 단계의 기록이다. 그 단계에서 경계 밖이었던 `docs/` 편집·커밋·푸시·공개는 이후 승인된 배포 단계에서 수행했다(§6).
- 수정본에 대한 **2차 독립 재감사는 2026-12-23 완료**되었다(9.2/10, 공개 가능). 결과와 N-1~N-4 마감은 §6에, Round 2 시점에 아직 수행하지 않은 것은 마감본 3차 재감사·인간 동료심사·실제 기업 데이터/현장 실험이다.

## 5. 교훈 반영

`TH-Lab/knowledge/LESSONS_LEARNED.md`에 L-157~L-160을 추가했다(§ 참조: L-157 매크로–조건–문장 매개변수 교차 점검; L-158 검증기가 약속한 경계 목록과 구현·공허 검사; L-159 폐형 명제의 내부영역·포화 조건 표기와 영역 밖 반례 고정; L-160 경계 정확히 위의 행을 부동소수점으로 판정하지 않기). Round 2 재감사에서 나온 일반화 항목은 L-161~L-162로 추가했다(§6.3).

## 6. Round 2 재감사(N-1~N-4) 마감과 상태 동기화 (2026-12-23)

### 6.1 Round 2 재감사 결과(요약)

- 별도 독립검증 에이전트(수정 에이전트와 분리, 규칙 5)가 2026-12-23 격리 사본에서 수정본을 재감사해 `independent_verification_report.md` 끝에 `## Round 2`를 append했다(Round 1 원문 무수정). 종합 **9.2/10**(Round 1 8.0/10 대비 +1.2), **공개 가능** — 치명 0·중대 0·미해소 0. Round 1 결함 13건(M-1, m-1~m-12) 전건 해소 확인.
- 격리 사본 게이트: pytest 50 passed, `verify_theory.py` 13묶음 1,103검사 0실패(최대 잔차 1.269e-08), `experiments.py --check` provenance 0·AST `code_sha256 753cf289…58bef` 불변, `verify_bib.py` live 31/31, `check_numbers.py` 227매크로 0불일치·G1–G4 0, Tectonic 17쪽 무경고, ZIP 150엔트리 바이트 동일·개인정보 0.
- 적대적 변조 22건 중 의미 게이트 탐지 20건. 미탐지 2건(T05 집행 경계 허용오차 `1e-10→1e9`, T15b fig3(a) 범례 되돌림+재패키징)은 원고·수치·패키지에는 영향이 없고 회귀 테스트 강도 문제로 **N-1·N-2**에 분류됐다.
- 신규 경미 4건: **N-1**(집행 경계 허용오차 완화 미탐지), **N-2**(fig3(a) 범례 호출 비고유 단언), **N-3**(P4(a) 포화 코너 식 $1-\beta H_i/k_i$의 정의역 — $H_i/k_i>1/\beta$에서 격차 0), **N-4**(부록 P3 "$H\le k$에서 각 $J_z$는 오목 이차식"의 보험 내부영역 $a_I<1$ 경계 누락).

### 6.2 N-1~N-4 마감

- **N-1 (해소)** — `tests/test_race_safety.py` `test_audit_m11_…`와 신규 `test_audit_r2_n1_tolerance_literal_pinned_and_negative_control`이 `g.check(abs(emargin(A_e)) < 1e-10, "P5 enforcement boundary emargin(A_e) = 0",` 리터럴을 고정한다. `1e-10→1e9` 변조 사본은 이 단언을 통과하지 못한다. 음성 대조: `p5_base`에서 $A_e$와 $A_e(1+10^{-4})$의 `p5_enforce_margin`을 계산해 경계에서 $|\text{margin}|<10^{-10}$, 경계 밖에서 $|\text{margin}|>10^{-10}$이지만 $<10^{9}$(허용오차 완화 시 삼켜짐)임을 확인한다.
- **N-2 (해소)** — `test_audit_m7_…`와 신규 `test_audit_r2_n2_fig3_legend_call_is_unique_in_make_figures`가 fig3(a) 고유 호출 `ax.legend(fontsize=7.0, loc="lower right")`(fig2(a)는 `fontsize=7.2, loc="lower right"`)을 단언하고, `make_figures.py` 안에서 정확히 1회·`def fig3(`~`def fig4(` 본문 안에 있음을 확인한다. 되돌림(`upper left`) 사본은 단언을 통과하지 못한다.
- **N-3 (해소)** — `paper/main.tex` P4(a) 문장을 "for $1<H_i/k_i\le1/\beta$ the social audit is capped at $1$ and the gap is $1-\beta H_i/k_i<(1-\beta)H_i/k_i$, while for $H_i/k_i\ge1/\beta$ both audits are capped at $1$ and the gap is $0$ (in general $a_i^{o}-a_i^{N}=1-\min\{1,\beta H_i/k_i\}$)"로 정정하고 `manuscript_kr.md` §2.4(a), `src/theory.py` P4(a) docstring·`p4_gap` docstring, `knowledge/RESEARCH_INDEX.json` S24 `key_numbers` P4(a)에 동기화했다. 반례 고정: $\beta=0.4$, $H_i/k_i=3$($>1/\beta=2.5$)에서 `p4_gap=0`(이전 식이면 $-0.2$), $H_i/k_i=2$에서 $1-\beta\cdot2=0.2$.
- **N-4 (해소)** — `paper/main.tex` 부록 P3 문장을 "On the range where every instrument is in its own interior regime $a_z<1$ — $H\le k$ for $N$, $S$, $T$ and the social optimum, and $H<k/(1+\lambda)$ ($=86.96$ at the baseline) for insurance $I$ — each $J_z$ is a concave quadratic in $H$ …"로 정밀화하고, 뒤의 "interior region $H\le k$"도 "$a_I=1$ binds already at $H=k/(1+\lambda)=86.96<k$"로 고쳤다. `src/theory.py` P3 docstring도 "each instrument's own interior audit level a_z < 1 (for insurance H < k/(1 + lambda))"로 동기화. 검증: $H=95$에서 $a_I=1$, $J_I-J^{o}=0.625$ vs 이차식 $D_I=-0.30281$(보고서 반올림 $-0.301$).

### 6.3 문서·색인 상태 동기화와 회귀 테스트

- `paper/main.tex`(초록·§Verification and audit·Limitations), `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`, `knowledge/RESEARCH_INDEX.json` S24에 "Round 1 8.0/10 조건부 보류 → 13건 수정 → Round 2 재감사 **9.2/10 공개 가능**(치명 0·중대 0·미해소 0; 신규 경미 N-1~N-4 마감) → 마감본 3차 재감사·인간 동료심사·실제 기업 데이터/현장·LLM 실험 미수행"을 반영했다. `independent_verification_report.md`는 무수정(그대로 커밋).
- 회귀 테스트 4개 추가(50→54): `test_audit_r2_n1_…`, `test_audit_r2_n2_…`, `test_audit_r2_n3_…`, `test_audit_r2_n4_…`; 기존 `test_audit_m12_status_sync_first_round_fixed_reaudit_pending`은 `test_audit_r2_status_sync_round2_publishable`로 갱신. `build_tables.py`의 `RsNTests`가 54로 재생성된다. `code_sha256`은 docstring 편지만이라 불변(`753cf289…58bef`) → 104조건 재실행 없음(`experiments.py --check` 0).
- 교훈: Round 2에서 나온 일반화 가능 항목 2건을 `knowledge/LESSONS_LEARNED.md`에 **L-161**(민감도 있는 검증 단언은 허용오차 리터럴을 고유 호출 자리에서 고정하고 음성 대조/변이 시험을 붙인다), **L-162**(기기별 내부영역 경계는 다르다 — 공통 $H\le k$ 대신 각 기기의 $a_z<1$ 중 가장 이른 경계를 쓰고, 포화 공식은 $\min\{\cdot\}$로 전 범위를 쓴다)로 추가했다.
