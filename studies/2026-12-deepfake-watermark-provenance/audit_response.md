# 제3자 독립검증 대응 기록 — Study 23 (2026-12-deepfake-watermark-provenance)

**대응일**: 2026-12-23 (KST)
**대상 보고서**: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-23 1차 감사: 종합 **7.0/10**, **조건부 보류** — 치명 0건, 중대 4건 M-1~M-4, 경미 12건 m-1~m-12). 이 보고서 파일 원문은 **수정하지 않고 그대로 보존**했으며, 이 문서는 그에 대한 수정 내역과 재검증 증거만 기록한다.
**범위**: M-1~M-4와 m-1~m-12 전건 수정·로컬 재검증 완료(§1–7). 규칙 5에 따른 2차 독립 재감사는 별도 독립검증 에이전트가 완료했다(2026-12-23, **9.4/10, 공개 가능**, 치명·중대 0, Round 1 결함 미해소 0, 신규 경미 N-1·N-2, 잔여 경미 R-1; 보고서 `independent_verification_report.md`의 `## Round 2 독립 재감사` 절). 2차 감사가 남긴 경미 3건의 마감과 Round 2 상태 동기화(O-1)는 §8에 기록한다. 마감본에 대한 3차 재감사는 아직 수행하지 않았다.

## 1. 한 눈에 보는 해소 현황

| 항목 | 내용 | 상태 | 주요 수정 위치·증거 |
|---|---|---|---|
| **M-1** (중대) | 명제 5 비교정태 부호 2개(`a_min`은 `q̄`에 증가, `a_switch`는 `C_E`에 증가; 조건 `L(1-φ)>c_v`·`πL(1-φ)>c_v` 분리) | **해소** | `paper/main.tex` 명제 5 문장, `manuscript_kr.md` §2.5, `src/theory.py` P5 docstring, `src/verify_theory.py` docstring 조건 목록. 회귀 테스트 `test_audit_m1_p5_signs_match_printed_proposition_and_code`·`test_audit_m1_korean_conclusion_s_direction_is_corrected` |
| **M-2** (중대) | P3 `c_q=400` 생존율 수치 오배정(0.3650 → 0.3468)과 `build_tables.py` 배선 | **해소** | `src/build_tables.py` `SurvstarCqFourHundred` → `SurvoptCqFourHundred`(`theory["survival_opt"]`), 매크로 `\WmSurvoptCqFourHundred`=0.3468, `paper/main.tex` P3 결과 문장. 회귀 테스트 `test_audit_m2_survival_macro_is_survival_opt_at_cq400` |
| **M-3** (중대) | P2 `d=0.60`에서 `π_c` 방향 `"lowers"` → `"raises"`(0.0359→0.0473 상승, `σ_c`는 0.0324→0.0218 하락) | **해소** | `paper/main.tex` P2 결과 문단. 회귀 테스트 `test_audit_m3_weaker_detector_raises_collapse_prior` |
| **M-4** (중대) | P1 `c_a^crit=148.2 < 200` 비교 역전 정정 및 `π=0.10`의 `x_min`↑/`c_a^crit`↓ 기준 명확화 | **해소** | `paper/main.tex` P1 결과 문단("which lies below the baseline $c_a=200$, so the baseline attacker stays out ($c_a>c_a^{\rm crit}$)"; "raises the evasion intensity required to strip the mark (the critical per-unit cost falls)"). 회귀 테스트 `test_audit_m4_critical_cost_lies_below_baseline_ca` |
| **m-1** (경미) | 국문 결론 P1 문장 `s` 방향·지칭 모호 | **해소** | `manuscript_kr.md` §3 첫째 단락: `x_min`↑·기준 공격 비용 진입 불가·`c_a^crit`↓·`t*`는 `t*<s`일 때만 증가로 분리. 회귀 테스트 `test_audit_m1_korean_conclusion_s_direction_is_corrected` |
| **m-2** (경미) | 명제 2 `σ_c`의 `α` 단조성 조건(`π<1/(1+d)`) 누락 | **해소** | `paper/main.tex` 명제 2("decreases in $\alpha$ (for $\pi<1/(1+d)$; otherwise it increases in $\alpha$)"), `manuscript_kr.md` §2.2, `src/theory.py` P2 docstring. 회귀 테스트 `test_audit_m2_sigma_c_alpha_condition` |
| **m-3** (경미) | P1 편집 상한 경계의 등호 처리(`x_min ≥ x_b` → `x_min > x_b`, 등호면 공격 성공) | **해소** | `paper/main.tex` 명제 1·부록 증명, `manuscript_kr.md` §2.1, `src/theory.py` docstring·`p1_protected`를 엄격 부등호 `>`로 변경(격자 조건에 등호 사례 없어 수치 불변). 회귀 테스트 `test_audit_m3_p1_protected_is_strict_at_equality` |
| **m-4** (경미) | P1 `s_b=√(2 ln odds)` 정의역 `odds>1` 미표기 | **해소** | `paper/main.tex` 명제 1("when $(1-\pi)C_A/(\pi C_M)>1$ (otherwise there is no boundary and $t^\star<s$ for every $s>0$)"), `manuscript_kr.md` §2.1. 회귀 테스트 `test_audit_m4_sb_domain_requires_odds_above_one` |
| **m-5** (경미) | `theory.py` P4(b) docstring 가중치 몫 부호 오류 | **해소** | `src/theory.py` P4(b) docstring을 "increases in b (if t_i* > 0) and in every weight share that raises K, and decreases in A_cap, H_i, pi_i"로 정정하고 비제약 `t_i^0`의 `b` 조건부 부호도 병기. 회귀 테스트 `test_audit_m5_p4b_weight_share_sign_in_docstring` |
| **m-6** (경미) | 반올림 불일치 2곳(`606.3`→`606.2`, `pi035` 행 `π` 열 `0.04`→`0.035`) | **해소** | `manuscript_kr.md` §2.4 `L_NW=606.2`, `src/build_tables.py` P1 표 `π` 열 `%.3f`(pi035 행 0.035), `RESEARCH_INDEX.json` S23의 `L_NW=606.2`. 회귀 테스트 `test_audit_m6_rounding_pi035_and_LNW` |
| **m-7** (경미) | `RESEARCH_INDEX.json` S23 P1 수치(`0.830/120.5`→`0.8710/114.8`)·한계 서술 정합 | **해소** | `knowledge/RESEARCH_INDEX.json` S23 P1 key number를 `x_min=0.8710 and c_a^crit=114.8 at pi=0.10`으로, P4(a) `L_NW=606.2`로 정정. P4(b) 명제에 비제약 `t_i^0`의 `b` 조건부 부호(`t_i^0>s/2`일 때 증가)를 추가해 "각 명제에 조건이 적혀 있다"는 한계 서술을 실제 표기와 일치시킴. 회귀 테스트 `test_audit_m7_index_p1_pi10_numbers_match_manuscript`·`test_audit_m7_p4b_slack_b_condition_printed` |
| **m-8** (경미) | 인접 조건 복제 시드 29개 겹침 | **해소** | `src/experiments.py` `SEED_STRIDE = 1000`, `seed = SEED_BASE + 1000*i`, `CONSTANTS`·`run_constants()`에 stride 기록. `test_registry_unique_ids_and_seeds`에 복제 구간 `[seed, seed+N_SEEDS-1]` 비겹침 단언 추가. 전 108 part `--force` 재실행·재병합(§5) |
| **m-9** (경미) | 그림의 "시뮬레이션 점" 표현 2곳 | **해소** | `src/make_figures.py` fig4(b)의 이론값 점·"simulated threshold point" 범례 제거; fig3(a)는 기저와 같은 매개변수(`c_q,rho,p,s0,t,D_max`) 조건만 "grid condition optimum"으로 표시하고 `paper/main.tex` 그림 3 캡션에 명시. 회귀 테스트 `test_audit_m9_figures_do_not_label_theory_points_as_simulated` |
| **m-10** (경미) | P2 자격증명 "lose to the prior" 표현 | **해소** | `paper/main.tex` P2 결과 문단: "does the credential turn more likely wrong than right ($q_{\rm cred}=0.55>1/2=\pi_c^{\rm cred}$)". 회귀 테스트 `test_audit_m10_credential_wording` |
| **m-11** (경미) | `verify_theory.py:147` 공허 검사 10개 | **해소** | `src/verify_theory.py`의 항등적으로 0인 `"fpr triv"` 검사를 실제 정규 대칭·이동 항등식 `fpr(-t)+fpr(t)=1` 및 `miss(t,s)=fpr(s-t)` 검사로 교체(검사 수 4598 유지, 전부 실질 검사). 회귀 테스트 `test_audit_m11_verify_theory_has_no_vacuous_identity_check` |
| **m-12** (경미) | 상태 문구 동기화(1차 감사 7.0/10 · 수정 완료 · 2차 재감사 대기) | **해소** | `README.md`·`README.ko.md` 상태 줄·검증표·한계·폴더 표, `manuscript_kr.md` 상단·결론 마지막 문단, `AUDIT_CHECKLIST.md` 독립검증 절, `knowledge/RESEARCH_INDEX.json` S23 `validation`/`not_run`/`limitations`/`open_gaps`/`artefacts`. 회귀 테스트 `test_audit_m12_status_sync_first_round_and_reaudit_pending` |

회귀 테스트는 `tests/test_watermark.py`에 16개를 추가해 33 → **49개**가 되었고, 전부 통과한다. 공통 교훈은 `TH-Lab/knowledge/LESSONS_LEARNED.md`에 **L-149~L-152**로 선별 반영했다(§4). 일회성 문구·숫자 수정은 교훈에서 제외했다.

## 2. 항목별 상세

### M-1 (중대) — 명제 5 인쇄 비교정태 부호 2개 오류

- **사실 확인**(직접 계산·유한차분, 보고서와 일치):
  - $\partial a_{\min}/\partial\bar q=+[\pi(1-\phi)/(1-\pi)]/\bar q^2>0$: $\bar q=0.5\to0.8$에서 $a_{\min}=0.95\to0.9875$ (증가).
  - $\partial a_{\rm switch}/\partial C_E=[\pi L(1-\phi)-c_v]/[(1-\pi)C_E^2]>0$: $C_E=100\to200$에서 $0.5105\to0.7553$ (증가). 조건은 $\pi L(1-\phi)>c_v$.
  - $\partial a_{\rm switch}/\partial\pi=-[L(1-\phi)-c_v]/[(1-\pi)^2C_E]<0$: 조건은 $L(1-\phi)>c_v$.
  - 조건 반대편에서 부호가 뒤집힘을 회귀 테스트로 고정($L=10,c_v=20$에서 $C_E$ 부호 음, $\pi$ 부호 양).
- **고친 위치**:
  1. `paper/main.tex` Proposition 5: "$a_{\min}$ increases in $\phi$ and $\bar q$ and decreases in $\pi$; … $a_{\rm switch}$ increases in $c_v$ and $\phi$ and decreases in $L$ and $\pi$ (for $\pi$ when $L(1-\phi)>c_v$) and increases in $C_E$ (when $\pi L(1-\phi)>c_v$)."
  2. `manuscript_kr.md` §2.5: "$a_{\min}$은 $\phi,\bar q$에 대해 증가하고 $\pi$에 대해 감소하며 … $a_{\rm switch}$는 $c_v,\phi$에 대해 증가하고 $L$과 $\pi$에 대해 감소하며($\pi$는 $L(1-\phi)>c_v$일 때), $C_E$에 대해서는 $\pi L(1-\phi)>c_v$일 때 증가한다."
  3. `src/theory.py` P5 docstring을 같은 내용·조건으로 정정.
  4. `src/verify_theory.py` module docstring의 조건부 부호 목록에 P2(`σ_c` in `α`), P4(b)(`t_i^0` in `b`), P5(`a_switch` in `C_E`, `π`)를 반영.
- 수식·수치·코드 계산은 바꾸지 않았다(`g5_statics`의 기대 부호는 원래 옳았음).

### M-2 (중대) — P3 생존율 수치 오배정(0.3650 vs 0.3468)

- **사실 확인**: `p3_cq400`에서 $\beta^\star=1.2599$, $\beta_q=\beta_{\rm opt}=1.2247$. $S_{\rm opt}=1-0.8/1.2247=\mathbf{0.3468}$(표 `tab_p3_strength.tex` `cq400` 행과 일치), $S^\star=0.3650$은 채택되지 않은 정상점의 생존율.
- **수정**:
  1. `src/build_tables.py`: `d["SurvoptCqFourHundred"] = _cond(res, "p3_cq400")["theory"]["survival_opt"]`, 매크로 `\WmSurvoptCqFourHundred`(f4 → **0.3468**). 기존 `SurvstarCqFourHundred`/`\WmSurvstarCqFourHundred` 배선 제거(매크로 수 220 유지).
  2. `paper/main.tex` P3 결과 문단: "At $c_q=400$ the quality ceiling $\beta_q$ binds and $\beta_{\rm opt}=\WmBetaoptCqFourHundred$ with survival $\WmSurvoptCqFourHundred$".
- **회귀 테스트**: `test_audit_m2_survival_macro_is_survival_opt_at_cq400` — 결과 JSON의 `survival_opt=0.3468`·`survival_star=0.3650`, 항등식 $S(\beta_{\rm opt})=1-\beta_{\min}/\beta_{\rm opt}$, 매크로 값, `main.tex` 문장까지 확인.

### M-3 (중대) — P2 결과 서술 방향 오류(`d=0.60`에서 `π_c`)

- **사실 확인**: $\pi_c=f/(d+f)$는 $d$에 대해 감소하므로 $d=0.80\to0.60$이면 $\pi_c=0.0359\to\mathbf{0.0473}$으로 **상승**하고 $\sigma_c=0.0324\to\mathbf{0.0218}$로 하락한다. 명제 2의 "$\pi_c$ … decreases in $d$" 및 표 `d06` 행과 일치.
- **수정**: `paper/main.tex` P2 결과 문단을 "raises the collapse prior to $\WmPicDzeroSix$ and lowers the critical spoofing rate to $\WmSigmacDzeroSix$"로 분리.
- **회귀 테스트**: `test_audit_m3_weaker_detector_raises_collapse_prior` — 결과 JSON 값 비교와 문장 확인.

### M-4 (중대) — P1 결과 비교 역전(`c_a^crit=148.2 < 200`)

- **사실 확인**: $s=2.5$에서 $x_{\min}=0.6749$, $c_a^{\rm crit}=V\theta/\ln(s/t^\star)=148.2<200$. 공격자는 $c_a<c_a^{\rm crit}$일 때만 진입하므로 기준 $c_a=200$은 진입하지 않는다($200\times0.6749=134.98>V=100$, 이익 $-34.98$). $\pi=0.10$에서는 $x_{\min}$은 $0.3636\to0.8710$으로 커지지만 $c_a^{\rm crit}$는 $275.0\to114.8$로 작아진다.
- **수정**: `paper/main.tex` P1 결과 문단을 "which lies below the baseline $c_a=\WmCa$, so the baseline attacker stays out ($c_a>c_a^{\rm crit}$)"로, 앞 문장을 "lowers the threshold and raises the evasion intensity required to strip the mark (the critical per-unit cost falls)"로 정정.
- **회귀 테스트**: `test_audit_m4_critical_cost_lies_below_baseline_ca` — $c_a^{\rm crit}=148.2<200$, $x_{\min}$ 증가, 문장 확인.

### m-1 (경미) — 국문 결론 P1 문장의 `s` 방향·지칭 모호

- **사실 확인**: 앞 문장의 문턱($c_a^{\rm crit}=275$)은 $s=2.5$에서 $148.2$로 **내려간다**($s$에 대해 감소). $x_{\min}$은 $0.3636\to0.6749$로 올라가지만 $c_a$와 무관하다. $t^\star$도 $c_a$와 무관하다.
- **수정**: `manuscript_kr.md` §3 첫째 단락을 "워터마크가 더 강할수록($s$가 클수록) 지우는 데 더 많은 강도($x_{\min}$)가 필요해 기준 공격 비용($c_a=200$)으로는 진입하지 못하고, 단위 비용 문턱($c_a^{\rm crit}$)은 오히려 낮아집니다. 최적 임계값 $t^\star$는 $s$에 대해 $t^\star<s$일 때만 올라가고, 신호가 임계값보다 약한 상태($t^\star>s$)에서는 방향이 뒤집힙니다…"로 분리.
- **회귀 테스트**: `test_audit_m1_korean_conclusion_s_direction_is_corrected`.

### m-2 (경미) — 명제 2 `σ_c`의 `α` 단조성 조건 누락

- **사실 확인**: $\partial\sigma_c/\partial\alpha=[\pi d/(1-\pi)-1]/(1-\alpha)^2$는 $\pi<1/(1+d)$일 때만 음이고, $\pi=0.7,d=0.8$($\pi d/(1-\pi)=1.867$)에서는 양이다.
- **수정**: `paper/main.tex` 명제 2에 "(for $\pi<1/(1+d)$; otherwise it increases in $\alpha$)" 병기. `manuscript_kr.md` §2.2와 `src/theory.py` P2 docstring에도 같은 조건 추가. (Round 2 신규 경미 N-2로 경계점 $\pi=1/(1+d)$의 미분 0을 분리해 문구를 다듬었다 — §8.2)
- **회귀 테스트**: `test_audit_m2_sigma_c_alpha_condition` — 기준점 음, $\pi=0.7$ 양, 문장 확인.

### m-3 (경미) — P1 편집 상한 경계의 등호 처리

- **사실 확인**: 원고 자신이 "공격은 $s(x)\le t^\star$가 되면 성공"이라 정의하므로 $x_b=x_{\min}$에서는 $s(x_b)=t^\star$로 공격이 성공한다. 보호 조건은 엄밀히 $x_{\min}>x_b$다.
- **수정**:
  1. `paper/main.tex` 명제 1: "$x_{\min}>x_b$ (at equality the attack succeeds), i.e.\ $\ln(s/t^\star)>\theta x_b$". 부록 증명도 "$x_{\min}>x_b$ is $\ln(s/t)>\theta x_b$ (at equality the attack succeeds)"로 동기화.
  2. `manuscript_kr.md` §2.1: "$\ln(s/t^\star)>\theta x_b$이다(등호면 공격이 성공)".
  3. `src/theory.py` P1 docstring과 `p1_protected`를 `>=` → `>`로 변경. 격자 조건에는 등호 사례가 없어 수치·표는 불변(재실행 결과로 확인).
- **회귀 테스트**: `test_audit_m3_p1_protected_is_strict_at_equality` — $x_b=x_{\min}$에서 `False`, 양쪽 $0.999\times$/ $1.001\times$에서 참/거짓.

### m-4 (경미) — P1 `s_b` 정의역(`odds>1`)

- **사실 확인**: odds$\le1$이면 $\ln$이 음수라 $\sqrt{2\ln\text{odds}}$가 실수가 아니다. 그 경우 $t^\star<s$가 모든 $s>0$에서 성립해 경계가 없다(`p1_signal_boundary`는 0.0 반환).
- **수정**: `paper/main.tex` 명제 1에 "when $(1-\pi)C_A/(\pi C_M)>1$ (otherwise there is no boundary and $t^\star<s$ for every $s>0$)" 병기, `manuscript_kr.md` §2.1에 "단 $s_b$는 odds$>1$일 때만 정의되고 그 밖에는 경계 없이 모든 $s>0$에서 $t^\star<s$이다" 추가. `src/theory.py` `p1_signal_boundary` docstring은 이미 "0 if odds <= 1"을 명시.
- **회귀 테스트**: `test_audit_m4_sb_domain_requires_odds_above_one` — odds$\le1$에서 0.0, 격자 `s`에서 $t^\star<s$, 문장 확인.

### m-5 (경미) — `theory.py` P4(b) docstring 가중치 몫 부호 오류

- **사실 확인**: 묶임 영역 $t_i^\star=b\ln[(K/(2A_{\rm cap}))\sqrt{(1-\pi_i)/(H_i\pi_i)}]$는 $K$에 대해 증가하므로 $K$를 올리는 가중치 몫 $w_j$에 대해 증가한다(`verify_theory` `g4_tier_statics`의 $dt_1^\star/dw_j>0$ 검사와 일치). 원고 명제 4(b)에는 오류가 없었다.
- **수정**: `src/theory.py` P4(b) docstring을 "The binding-cap threshold increases in b (if t_i* > 0) and in every weight share that raises K, and decreases in A_cap, H_i and pi_i; in the slack regime t_i^0 increases in s and C_A, decreases in pi_i and H_i, and increases in b when t_i^0 > s/2 (decreases when t_i^0 < s/2)."로 정정.
- **회귀 테스트**: `test_audit_m5_p4b_weight_share_sign_in_docstring` — docstring 문구와 $w_0$ 증가 시 $t_1^\star$ 증가 확인.

### m-6 (경미) — 반올림·표기 불일치 2곳

- `manuscript_kr.md` §2.4: $L_{NW}=606.3$ → **606.2**(매크로 `\WmLNWTwoFive`=606.2, 표 `incons` 행 606.2, 정확값 606.25의 Python 짝수 반올림). `RESEARCH_INDEX.json` S23 P4(a) 값의 `L_NW=606.3`도 606.2로 동기화.
- `src/build_tables.py` P1 표(§`tab_p1_threshold.tex`): $\pi$ 열을 `%.2f` → **`%.3f`**로 바꿔 `pi035` 행이 `0.035`로 찍히게 함(다른 행은 0.050·0.020·0.100·0.250으로 같은 3자리 형식).
- **회귀 테스트**: `test_audit_m6_rounding_pi035_and_LNW` — 표 `pi035` 행의 `0.035`, 국문 요약의 `606.2` 및 `606.3` 부재 확인.

### m-7 (경미) — `RESEARCH_INDEX.json` S23 P1 수치 오류·한계 서술

- **사실 확인**: $\pi=0.10$에서 $x_{\min}=\mathbf{0.8710}$, $c_a^{\rm crit}=\mathbf{114.8}$(원고·표 `pi10` 행). `0.830/120.5`는 $C_A=100$ 또는 $C_M=2000$ 조건값이다.
- **수정**:
  1. S23 P1 key number를 "x_min=0.8710 and c_a^crit=114.8 at pi=0.10"로 정정하고, $s=2.5$의 $c_a^{\rm crit}=148.2<200$ 사실, $s_b$ 정의역을 함께 반영.
  2. S23 `limitations[2]`를 실제 조건 표기와 맞춤: 조건부 부호 목록에 P2 `σ_c`의 `α`(π<1/(1+d)), P4(b) `t_i^0`의 `b`(t_i^0−s/2 부호), P5 `a_switch`의 `C_E`·`π`를 명시. 이를 위해 `paper/main.tex` 명제 4(b)에 비제약 `t_i^0`의 `b` 조건부 부호를 추가하고 `manuscript_kr.md` §2.4·`src/theory.py` docstring에도 같은 문장을 넣어 "각 명제에 조건이 적혀 있다"는 서술을 사실로 만듦.
  3. P4(a) key number의 `L_NW=606.2`(m-6), 시뮬레이션 최대 편차(§5), 검사·테스트 수(49)와 새 SHA, 1차 독립검증 결과·2차 재감사 대기를 반영(§3).
- **회귀 테스트**: `test_audit_m7_index_p1_pi10_numbers_match_manuscript`, `test_audit_m7_p4b_slack_b_condition_printed`.

### m-8 (경미) — 인접 조건 복제 시드 겹침

- **원인**: 조건 $i$ 시드 `SEED_BASE+i`, 복제 `seed+s`($s=0..29$)이면 조건 $i$와 $i+1$이 `[B+i+1, B+i+29]`의 29개 스트림을 공유했다. 평균에는 편향이 없지만 인접 조건 오차가 상관된다.
- **수정**: `src/experiments.py`에 `SEED_STRIDE = 1000`을 도입하고 `c["seed"] = SEED_BASE + SEED_STRIDE*i`로 변경. `CONSTANTS`와 `run_constants()`에 stride를 기록(조건 해시·part provenance에 포함). module docstring·`paper/main.tex` §4("SEED_BASE plus a thousand times its index, so replicate streams never overlap between conditions") 동기화.
- **파급**: 시드가 바뀌어 모든 측정값이 달라지며(이론값·표·핵심 임계는 불변), 전 108 part를 `--force`로 2회 재실행·재병합했다(§5). 새 병합 JSON SHA-256 **`7a2ad6b045f7e73861ea5dbf21c77d4919858e40f2e833345f076658782334da`**(2회 바이트 동일). 시뮬레이션 평균과 닫힌 해의 최대 편차는 P1 0.00051, P2 0.00135, P3 0.00048, P4(a) 1.278, P4(b) 0.085, P5 0.242로 갱신했고(`README.md`·`README.ko.md`·`RESEARCH_INDEX.json`), 새 결과의 시드 표준오차 기준 $|z|$는 최대 3.42(`p4_L61 cost_N`), $|z|>4$는 0건(324셀, 중앙값 0.678)으로 통상적 몬테카를로 잡음 범위다.
- **회귀 테스트**: `test_registry_unique_ids_and_seeds`에 `SEED_STRIDE > N_SEEDS` 및 복제 구간 비겹침 단언 추가.

### m-9 (경미) — 그림의 "시뮬레이션 점" 표현 2곳

- `src/make_figures.py` fig4(b): `ts[i]`(이론 임계값)에 찍던 주황 점과 "simulated threshold point" 범례를 **제거**. 시뮬레이션은 임계값 추정치를 내놓지 않으므로 이론값 점을 시뮬레이션으로 부르지 않는다.
- 같은 파일 fig3(a): 다른 조건($H=5000$·$c_q=400$·$D_{\max}=400$ 등)의 최적점을 기저 $H$ 곡선 위에 찍던 코드를 **기저와 같은 매개변수**(`c_q, rho, p, s0, t, D_max`) 조건만으로 한정하고 범례를 "grid condition optimum"으로 변경. `paper/main.tex` 그림 3 캡션에 "the optima of the baseline-parameter grid conditions (open circles)"를 추가.
- **회귀 테스트**: `test_audit_m9_figures_do_not_label_theory_points_as_simulated`. 수치·결과 영향 없음(그림 4개 재생성, `paper/figures/`와 바이트 동일).

### m-10 (경미) — P2 자격증명 "lose to the prior" 표현

- **사실 확인**: $\phi=v$이면 $q_{\rm cred}=\pi$로 정보량이 0이고, $\pi=0.55>1/2=\pi_c^{\rm cred}$이면 자격증명이 "맞을 확률보다 틀릴 확률이 크다"(붕괴)는 뜻이다.
- **수정**: `paper/main.tex` P2 결과 문단을 "only at a very high prior ($\pi=0.55$ with $\phi=v=0.9$) does the credential turn more likely wrong than right ($q_{\rm cred}=\WmQCredHi>1/2=\pi_c^{\rm cred}$)"로 정정.
- **회귀 테스트**: `test_audit_m10_credential_wording` — 새 문구 존재·"lose to the prior" 부재 확인.

### m-11 (경미) — `verify_theory.py:147` 공허 검사 10개

- **원인**: `abs(p1_fpr(t) + p1_power(t,s)*0.0 + p1_miss(t,s)*0.0 - p1_fpr(t)) < 1e-15`("fpr triv")는 항등적으로 0이라 `P1_SETS` 10개에서 절대 실패하지 않았다. G1은 `tests/*.py`만 AST 검사하므로 탐지하지 못했다.
- **수정**: 각 P1 세트에서 이 검사를 실제 항등식 검사 `abs(p1_fpr(-t)+p1_fpr(t)-1) < 1e-15` 및 `abs(p1_miss(t,s)-p1_fpr(s-t)) < 1e-15`("fpr symmetry fpr(-t)+fpr(t)=1 and miss(t,s)=fpr(s-t)")로 교체. 검사 수는 4598 그대로이며 전부 실질 검사다(묶음별: g1_threshold_routes 111검사 0실패, `results/theory_verification.json` SHA-256 `ad256e04426e9f0ea54e4f6774719da8d4aa1843efdc684c6813671f8b03654a` 불변·벽시계 필드 없음).
- **회귀 테스트**: `test_audit_m11_verify_theory_has_no_vacuous_identity_check`.

### m-12 (경미) — 상태 문구 동기화

- `paper/main.tex` 초록·§6 Verification·§7 Limitations: 1차 독립검증 완료($7.0/10$, 조건부 보류, 중대 4·경미 12) → 16건 전건 수정·`audit_response.md` 기록, 2차 독립 재감사·인간 동료심사·현장 실험 미수행.
- `manuscript_kr.md`: 상단 상태·수치(테스트 49개, 새 SHA, 1차 독립검증 7.0/10)와 결론 마지막 문단을 같은 상태로 갱신.
- `README.md`·`README.ko.md`: 상태 줄, 폴더 표(`independent_verification_report.md`, `audit_response.md`), 핵심 수치 줄(새 SHA·새 편차), 검증 상태 표(1차 독립검증 완료·감사 대응 완료·2차 재감사 대기 행), 한계 절 갱신.
- `AUDIT_CHECKLIST.md`: Independent verification 절을 1차 완료·전건 수정(49 테스트)·2차 대기로 갱신, SHA·테스트 수·교훈 번호 갱신.
- `knowledge/RESEARCH_INDEX.json` S23: `key_numbers`(P1·P2·P3·P4a·P4b·P5·검증), `limitations`, `validation.measured`(1차 독립검증 항목 추가, 편차·SHA·49 테스트), `validation.not_run`(2차 재감사 대기), `open_gaps`, `artefacts`(`independent_verification_report.md`, `audit_response.md` 추가), `updated` 2026-12-23.
- `independent_verification_report.md` 원문과 `TH-Lab/docs/`, git 히스토리는 건드리지 않았다.
- **회귀 테스트**: `test_audit_m12_status_sync_first_round_and_reaudit_pending`.

## 3. 함께 갱신한 코드·산출물 요약

- `src/theory.py`: P1 docstring·`p1_protected`(엄격 부등호), P2/P4(b)/P5 docstring 부호·조건. (코드 해시 변경 → 전 part 재실행)
- `src/experiments.py`: `SEED_STRIDE = 1000`, 조건 시드식, `CONSTANTS`·`run_constants()`에 stride. (코드 해시 변경)
- `src/build_tables.py`: `SurvoptCqFourHundred` 배선·매크로, P1 표 $\pi$ 열 3자리.
- `src/verify_theory.py`: 공허 검사 교체, 조건부 부호 목록 docstring.
- `src/make_figures.py`: fig3(a) 동일 매개변수 조건만 표시, fig4(b) 이론값 점 제거.
- `src/build_package.py`: `INCLUDE_TOP`에 `audit_response.md` 추가(`independent_verification_report.md`는 기존대로 제외).
- `paper/main.tex`·`manuscript_kr.md`·`README.md`·`README.ko.md`·`AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`·`tests/test_watermark.py` 갱신.

## 4. 공통 교훈 (`TH-Lab/knowledge/LESSONS_LEARNED.md`)

일회성 문구·수치 수정은 제외하고 다른 연구에도 적용되는 네 가지를 추가했다(마지막 번호 L-148 → **L-152**).

- **L-149** — 조건 시드는 복제 블록(`N_SEEDS`개)보다 큰 간격으로 배분한다(`SEED_BASE + SEED_STRIDE*i`, 예: 1000). 레지스트리 테스트가 복제 구간의 비겹침을 단언하고, stride를 바꾸면 전 part 재실행·재병합과 SHA 동기화까지 한다.
- **L-150** — 명제에 인쇄된 비교정태 문장·경계 부등호·정의역 가설은 수치 부호 표와 별개의 주장이다. 인쇄 문장을 중앙 유한차분 부호·정의와 대조하는 회귀 테스트를 명제마다 두고, 조건부 부호의 양쪽 표본과 등호 규약을 명시한다.
- **L-151** — 매크로는 이름이 가리키는 정확한 필드(예: `Survopt` vs `Survstar`)에 배선하고, 같은 조건의 표 행과 항등식($S(\beta_{\rm opt})=1-\beta_{\min}/\beta_{\rm opt}$)으로 교차 확인한다.
- **L-152** — 수치 검증 스크립트의 항등적으로 참인 검사는 검사 수만 부풀리고 실패할 수 없다. 실제 교차 항등식으로 교체하고, 공허 검사 AST 게이트를 `tests/*.py` 밖 검증 스크립트까지 넓힌다.

## 5. 재검증 파이프라인 결과 (로컬)

| 단계 | 명령 | 결과 |
|---|---|---|
| 실험 강제 재실행 1·2회 | `python3 src/experiments.py --workers 4 --force && python3 src/experiments.py --merge` ×2 | **PASS — 108조건**, 두 실행 바이트 동일. 병합 JSON SHA-256 `3799fb1ec17de91dde7abdca2115c0284a33a295e0531d0aa32351d75dfaa885`(Round 1 수정본; N-2·R-1 docstring 마감 후에는 `7a2ad6b0…782334da`, §8); `--check` → `provenance problems: 0`; part 108개 |
| 이론 독립경로 검증 (2회) | `python3 src/verify_theory.py` ×2 | **PASS — 14묶음, 4598검사, 실패 0, 최대 잔차 1.516e-07**(10개 공허 검사를 실제 항등식으로 교체, 검사 수 유지). 두 실행 `results/theory_verification.json` SHA-256 `ad256e04426e9f0ea54e4f6774719da8d4aa1843efdc684c6813671f8b03654a` 동일, 벽시계 필드 없음 |
| 표·그림 재생성 | `python3 src/build_tables.py && python3 src/make_figures.py` | 매크로 **220개**(`\WmSurvoptCqFourHundred`=0.3468, `\WmSurvstarCqFourHundred` 제거), 표 10개, 그림 4개(`figures/`와 `paper/figures/` 바이트 동일) |
| 참고문헌 실시간 검증 | `python3 src/verify_bib.py` (live) | **PASS — 45/45 일치(arXiv 40·DOI 5), 인용 45, 오류 0**; Round 1 수정본 기준 `main_tex_sha256` `893adc98…a4dc48a461a` → Round 2 마감본 재실행 후 `77490f9a…5fa48919`, `refs_bib_sha256` `191f0e09…e0b0c252` |
| Tectonic 빌드 | `tectonic -X compile main.tex` (paper/) | **PASS — 17쪽, exit 0**, LaTeX 경고·Overfull/Underfull·미정의 참조 0(환경 Fontconfig 안내 1줄만). Round 1 수정본 `paper/main.pdf` SHA-256 `ee1f9ba0…d19872d` → Round 2 마감본 `f7540d6211090c52246211fe65c7612e35b8bd7d32317f8b1de369c92cd530cf`; 중간 파일 잔여 0 |
| 패키지 ZIP | `python3 src/build_package.py` | ZIP 재빌드 — **152 엔트리**(기존 151 + `audit_response.md`; `independent_verification_report.md`는 제외), `zipfile.testzip() is None`, 정렬·고정 시각, 전 엔트리 폴더 파일과 바이트 동일 (ZIP 자체 해시는 이 문서를 포함하므로 값은 적지 않는다) |
| 수치 감사 (live) | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 220/주장 220, 재생성 불일치 0, 수식 주장 26/26, 산문 수 불일치 0, PDF 17쪽, 표 10/10, 그림 4/4, G1–G4 발견 0, part provenance 0, ZIP 바이트 동일성 0 |
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 53 passed** (기존 33 + 감사 회귀 16 + Round 2 회귀 4) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — 색인 스키마 OK, G1–G5 0건, 사이트 검증기 OK, 개인정보·절대경로 0건. (전체 루트 테스트의 허브 동기화 4건은 `docs/` 미수정 교훈 L-148의 예상 상태) |
| 2차 독립 재감사 | 별도 독립검증 에이전트 | **완료(2026-12-23) — 9.4/10, 공개 가능**, Round 1 결함 미해소 0건, 신규 경미 N-1·N-2·잔여 R-1은 §8에서 마감 |

## 6. 산출물 경로

- 개정 원고(영문): `TH-Lab/studies/2026-12-deepfake-watermark-provenance/paper/main.tex`
- 개정 PDF(17쪽): `TH-Lab/studies/2026-12-deepfake-watermark-provenance/paper/main.pdf`
- 국문 요약: `TH-Lab/studies/2026-12-deepfake-watermark-provenance/manuscript_kr.md`
- 대응 기록(이 문서): `TH-Lab/studies/2026-12-deepfake-watermark-provenance/audit_response.md`
- 패키지 ZIP: `TH-Lab/studies/2026-12-deepfake-watermark-provenance/deepfake_watermark_package.zip`
- 보존된 검증 보고서(원문 무수정): `TH-Lab/studies/2026-12-deepfake-watermark-provenance/independent_verification_report.md`
- 갱신된 교훈: `TH-Lab/knowledge/LESSONS_LEARNED.md` (L-149~L-152)
- 갱신된 색인: `TH-Lab/knowledge/RESEARCH_INDEX.json` (S23 항목)

## 7. 남은 사항·검증 한계

- **2차 독립 재감사는 완료**(2026-12-23, 별도 독립검증 에이전트, 격리 사본, **9.4/10, 공개 가능**)됐다. Round 1 결함 미해소 0건, 신규 경미 N-1·N-2와 잔여 경미 R-1은 이 마감본에서 정리했다(§8). 마감본에 대한 3차 독립 재감사는 아직 수행하지 않았다.
- 사람 동료심사, 실제 딥페이크 사건 로그·플랫폼 측정, LLM·인간 피험자 실험은 여전히 미수행이며 모든 매개변수는 예시 설정이다.
- m-8 시드 간격 변경으로 측정값과 최대 편차·병합 JSON SHA가 바뀌었다(이론값·핵심 임계·표 셀은 불변). 새 결과의 최대 편차는 P1 0.00051, P2 0.00135, P3 0.00048, P4(a) 1.278, P4(b) 0.085, P5 0.242이며 $|z|>4$는 0건이다.
- `TH-Lab/docs/` 게시와 `git commit`/`git push`는 2026-12-23 배포 핸드오프에서 수행했다(`publish_study.py --id S23`, 커밋 `study(deepfake-watermark-provenance): ...`).

## 8. Round 2 독립 재감사 대응 — 경미 N-1·N-2·R-1 마감과 상태 동기화 (O-1)

Round 2 재감사(2026-12-23, 9.4/10, 공개 가능)는 치명·중대 0건, Round 1 결함 미해소 0건을 확인하고, 문서 정합성 경미 3건(N-1, N-2, R-1)과 공개 전 상태 동기화(O-1)를 남겼다. 수치·수식·결과 변경은 없다.

| ID | 요지 | 마감 내용 | 상태 |
|---|---|---|---|
| **N-1** (경미·문서) | `AUDIT_CHECKLIST.md` 42행 교훈 범위 `L-149–L-150` 누락(L-151 매크로 배선) | 범위를 `L-149–L-152`로 고치고 괄호에 macro field wiring을 추가 | **해소** |
| **N-2** (경미·문구) | 명제 2 `σ_c`의 `α` 단조성에서 경계점 `π=1/(1+d)`가 "otherwise increases"로 뭉뚱그려짐 | `paper/main.tex` "is constant at $\pi=1/(1+d)$ (where $\sigma_c=1$)", `manuscript_kr.md` "경계점 $\pi=1/(1+d)$에서는 미분이 $0$($\sigma_c=1$)", `src/theory.py` "is constant at pi = 1/(1 + d) (there sigma_c = 1)"로 등호점 분리 | **해소** |
| **R-1** (경미·문서) | `src/theory.py` 52·365행 docstring이 `pi < pi_c^cred`·"below which"인데 명제 2는 `≤` | docstring을 `pi <= pi_c^cred`(등호에서 $q_{\rm cred}=1/2$)·"at or below which"로 통일 | **해소** |
| **O-1** (상태 동기화) | Round 2 9.4/10 결과가 문서에 미반영 | `paper/main.tex`(초록·§6·§7), `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`, 이 문서, `knowledge/RESEARCH_INDEX.json` S23에 Round 2 9.4/10(공개 가능), N-1·N-2·R-1 마감본, 마감본 3차 재감사·인간 동료심사·현장/LLM 실험 미수행을 일관되게 반영 | **해소** |

- **코드 해시**: `src/theory.py` docstring 두 줄이 바뀌어 `code_sha256`이 달라졌다 → `experiments.py --workers 4 --force` 2회 + `--merge`로 108 part 재생성·재병합. 결과 JSON의 `meta.code_sha256`이 코드 해시를 담으므로 병합 JSON SHA-256도 Round 1 수정본의 `3799fb1e…dfaa885`에서 `7a2ad6b045f7e73861ea5dbf21c77d4919858e40f2e833345f076658782334da`로 바뀌었고(두 실행 바이트 동일, 측정값·최대 편차는 불변), `--check` provenance problems 0.
- **회귀 테스트 갱신**: `test_audit_m2_sigma_c_alpha_condition`을 새 경계점 문구로 갱신하고, N-1(`test_audit_r2_n1_checklist_lesson_range`), N-2(`test_audit_r2_n2_sigma_c_boundary_constant`: `π=1/(1+d)`에서 유한차분 0·`σ_c=1`), R-1(`test_audit_r2_r1_cred_docstring_nonstrict`), Round 2 상태 동기화(`test_audit_r2_status_sync_round2_publishable`) 회귀 테스트를 추가.
- **재게이트**: `verify_theory.py` → `build_tables.py` → `make_figures.py` → `verify_bib.py`(live) → Tectonic 17쪽 무경고 → `build_package.py` → `check_numbers.py --json` PASS → `pytest -q tests` → `docs/` 게시 → `validate_site.py --strict` → 루트 `pytest -q TH-Lab/tests` → `platform/audit_repo.py` AUDIT PASS 순서로 전 게이트를 다시 통과했다.
