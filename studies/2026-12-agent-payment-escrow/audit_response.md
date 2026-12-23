# 제3자 독립검증 대응 기록 — Study 25 (2026-12-agent-payment-escrow)

**대응일**: 2026-12-23 (KST)
**대상 보고서**: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-23 Round 1: 종합 **6.0/10**, **조건부 보류** — 치명 1건 C-1, 중대 6건 M-1~M-6, 경미 5건 m-1~m-5). 이 보고서 파일 원문은 **수정하지 않고 그대로 보존**했으며, 이 문서는 수정 내역과 재검증 증거만 기록한다.
**범위**: C-1·M-1~M-6·m-1~m-5 전건(12건) 수정과 로컬 재검증 완료. 규칙 5에 따른 2차 독립 재감사는 2026-12-23 별도 독립검증 에이전트가 격리 사본에서 수행해 **9.2/10, 공개 가능**(치명 0·중대 0·미해소 0)으로 판정했고, 신규 경미 2건(R2-N1·R2-N2)을 이 개정본에서 마감했다(§6).

---

## 1. 한눈에 보는 해소 현황

| 항목 | 내용 | 상태 | 주요 수정 위치·증거 |
|---|---|---|---|
| **C-1** (치명) | 명제 2(c) 참여(붕괴) 조건의 "if and only if"가 거짓: 단독 진입 편익 `σH>θ`(기준 `H>2θ=40`) 누락 | **해소** | `paper/main.tex` 명제 2(c)·부록 증명·초록·기여·Discussion·결론, `manuscript_kr.md` §2.2·§3, `src/theory.py` P2 docstring·`p2_equilibrium`·`p2_single_entry`, `src/experiments.py` P2 theory 블록(`regime`/`a_eq`/`u_eq`/`J_eq`), `src/verify_theory.py` `g2_split_routes`. 테스트 `test_audit_c1_p2_three_regimes_numerically`·`test_audit_c1_printed_three_regimes_and_domain`·`test_audit_c1_printed_inequality_pinned_with_negative_control` |
| **M-1** (중대) | γ=0.2 예시(내부해 0.1935/42.768)를 붕괴 균형처럼 제시·"above the collapse threshold, not below it" 모순 | **해소** | `paper/main.tex` 명제 2 뒤 문단, `manuscript_kr.md` §2.2, `src/build_tables.py` 매크로 `ApTwoTheta`·`ApGamKa`·`ApGamGain`·`ApGamOtherGain`·`ApAGamEq`·`ApJGamEq`·`ApEqSthreeU`·`ApEqSsevenA`·`ApEqAsymA`·`ApEqHfortyJ`·`ApEqHfiftyAlone`. 테스트 `test_audit_m1_gamma02_example_is_single_entry` |
| **M-2** (중대) | P1 결과 문단 "The delay falls with the bad rate or the friction" 방향 역전 | **해소** | `paper/main.tex` P1 결과 문단("rises with the bad rate and falls with the friction and the dispute cost"). 테스트 `test_audit_m2_delay_direction_phrase` |
| **M-3** (중대) | 명제 2(c) 정의역 `θ=√(2kφ)<√2k` → `θ<k` | **해소** | `paper/main.tex` 식 (10), `src/formula_claims.py` SNIP `eq:hcol` 동기화(+정의역·`2θ<H_col` 주장 추가). 테스트 `test_audit_m3_theta_domain_is_less_than_k`, `test_audit_c1_printed_inequality_pinned_with_negative_control` |
| **M-4** (중대) | P4(a) 격차 "falls to 0.5200" → 실제 0.36→0.52 상승 | **해소** | `paper/main.tex` P4(a) 문단("rises from 0.3600 to 0.5200, more slowly than the uncapped extrapolation"), `manuscript_kr.md` §2.4. 테스트 `test_audit_m4_gap_rises_in_capped_regime` |
| **M-5** (중대) | P5 `q*`가 `V_b`에서 발산한다는 거짓 서술 | **해소** | `paper/main.tex` P5 결과 문단("rises continuously from zero at the zero-review boundary … maximum 0.1964 near V=38.4"), `src/build_tables.py` 매크로 `ApQstarPeak`·`ApQstarPeakV`, `src/make_figures.py` fig4(b) 곡선을 `V_b`에서 시작. 테스트 `test_audit_m5_qstar_rises_continuously_from_vb` |
| **M-6** (경미) | 국문 결론 부정 누락 "비싸지다" | **해소** | `manuscript_kr.md` §3 첫째 문단("상한이 걸려도 에스크로 비용은 즉시 결제보다 비싸지 않는다"). 테스트 `test_audit_m6_korean_negation` |
| **m-1** (경미) | `ratio_leader_last` = `aN[0]/aN[-1]`(등급 1/등급 5) 오계산(12조건 중 10건) | **해소** | `src/experiments.py` `aN[leader]/aN[-1]`; `p4a_base` 1.2→**1.50**, equalvol/highrisk/uniform/asymk 1.0. `--force` 2회·재병합·`--check` 0. 테스트 `test_audit_m1_ratio_leader_last_uses_the_leader` |
| **m-2** (경미) | fig4(a) "class 5" 라벨 x축 잘림, 캡션 "five agent classes" vs 원 4개 | **해소** | `src/make_figures.py` `offs[4]=(4,12)`, `paper/main.tex` fig4 캡션("classes 1 and 2 share x_i=36"). 재생성 후 육안 확인. 테스트 `test_audit_m2_m3_figure_label_regressions` |
| **m-3** (경미) | fig3(a) 전환값 라벨 `V*, V_ES, V_SB` 곡선 충돌·가독성 | **해소** | `src/make_figures.py` 수평 8.5pt·흰 바탕 상자·좌우 오프셋(`V*`는 y=15, `V_ES` y=82, `V_SB` y=74). 재생성 후 육안 확인. 테스트 `test_audit_m2_m3_figure_label_regressions` |
| **m-4** (경미) | 붕괴(`active=N`) 행에 참여조건 위반 내부해 `a^N, J`를 그대로 표기 | **해소** | `src/build_tables.py` `tab_p2_split`을 균형 케어(`a^eq,u^eq`), 균형 비용(`J^eq`), `regime`(both/asym/zero, `*`는 경계) 열로 재구성·캡션 각주; `src/experiments.py` P2 시뮬레이션을 균형 케어에서 평가; `src/make_figures.py` fig2(b) `J^eq`; `paper/main.tex` P2 결과 문단·fig2 캡션; `manuscript_kr.md` §2.2. 테스트 `test_audit_m4_p2_table_reports_equilibrium_care` |
| **m-5** (경미) | 방향·부등호·정성 산문 및 수식 부등호 게이트 공백(T05·T06·T20) | **해소** | `tests/test_payment_escrow.py` 감사 회귀 테스트 15개(방향 어구·부등호·정성 어구 고유 리터럴 고정 + 변조 음성 대조), `src/formula_claims.py` SNIP·`eq:hcol` 주장 갱신, `src/verify_theory.py` `g2_split_routes`(단독 진입 경계 양방향). 테스트 `test_audit_m5_qualitative_phrase_pinned_with_negative_control`·`test_audit_m5_verifier_checks_three_regimes`·`test_audit_c1_printed_inequality_pinned_with_negative_control` |

회귀 테스트는 `tests/test_payment_escrow.py`에 감사 회귀 테스트 15개를 추가해 31 → **46개**가 되었고 전부 통과한다.
공통 교훈은 `TH-Lab/knowledge/LESSONS_LEARNED.md`에 **L-164~L-168**으로 선별 반영했다(§4). 일회성 문구·수치 수정은 교훈에서 제외했다.

---

## 2. 항목별 상세

### C-1 (치명) — 명제 2(c) 참여(붕괴) 조건의 "if and only if"가 성립하지 않음

- **사실 확인(보고서와 일치)**: 참여 규칙 `σ_i H(1−v) > θ_i`에서 상대가 0(`v=0`)일 때 단독 진입 편익은 `(σH)²/(2k) > φ`, 즉 `σH > θ`이고, 대칭 `s=1/2`, `σ=(1−γ)/2`, `H_p=(1−γ)H`이면 `H_p > 2θ`(기준 `k=100, φ=2`: `2θ=40`)다. 대칭 내부해 `a^N=u^N=H_p/(2k+H_p)`의 참여 조건 `ka^N > θ`는 `H_p > H_col = 2kθ/(k−θ)=50`이다. 따라서 `40 < H_p ≤ 50`에서는 한쪽만 케어 `H_p/(2k)`를 택하고 다른 쪽은 0인 비대칭 균형이 존재한다(예: `γ=0.2, H=60 → H_p=48`, `a=0.24, u=0`, 단독 진입 이득 `2.88 > φ=2`, 상대 잠재 이득 `1.663 < φ`, `J=48.48`).
- **수정(세 구간으로 재정식화)**:
  1. `paper/main.tex` 명제 2(c): `H_p>H_col=2kθ/(k−θ)`, `θ=√(2kφ)<k`(식 10)으로 대칭 내부 균형의 참여조건을 한정하고, `2θ<H_col`임을 명시. 단독 진입 조건 `σH>θ ⇔ H_p>2θ`를 적고 세 구간을 명시 — (i) `H_p≤2θ`: 양측 0(`a=u=0, J=H`), (ii) `2θ<H_p≤H_col`: 대칭 내부해는 참여 위반(`ka^N≤θ`), 비대칭 단독 진입 균형 `a=H_p/(2k), u=0`, `J=H_p²/(8k)+H(1−H_p/(2k))`, (iii) `H_p>H_col`: 대칭 내부 균형. 아울러 `H_col` 위에서 단독 진입 균형이 공존할 수 있는 조정 다중성 구간(`θ<k/4`이면 `H_p≤k−√(k²−4kθ)` 또는 `H_p≥k+√(k²−4kθ)`, `θ≥k/4`이면 모든 `H_p>2θ`)을 명시해 두 임계가 움직이지 않음을 밝혔다.
  2. 부록 A 명제 2 증명: 단독 진입자의 최적 케어 `σH/k=H_p/(2k)`, 상대 비참여 조건 `h(H_p)=(H_p/2)(1−H_p/(2k))≤θ`를 유도하고 `h`의 단조성과 `h(H_col)=kθ(k−2θ)/(k−θ)²<θ`(또는 `H_col>k`이면 `θ>k/3 ⇒ k/4<θ`)으로 `(2θ,H_col]` 전 구간에서 비대칭 균형이 성립함을 보였으며, `H_p>2k`에서는 진입자 케어가 1이고 상대 이득이 0임을 적었다.
  3. 초록·기여 목록·Discussion·결론·`manuscript_kr.md`(§2.2, §3 둘째 문단)를 세 구간 서술로 정렬했다. 초록의 "care collapses to zero below H_col" 문장 삭제.
  4. `src/theory.py`: P2 docstring을 세 구간으로 갱신, `p2_single_entry`·`p2_equilibrium`(후보 4개를 내쉬 조건으로 검사하고 both → zero → asym 순으로 선택, `boundary` 표시), `p2_active` docstring을 "내부 공식의 참여 지표"로 한정. `p2_H_col`은 `θ<k`에서만 유한·양수임을 명시.
  5. `src/verify_theory.py` `g2_split_routes`: `H_p=2θ` 양방향(아래 zero·위 asym, 단독 진입 이득의 부호), `H_p=H_col` 양방향(asym → both), `γ=0.2` 비대칭 균형 `(0.24,0)`, `J=H_p²/(8k)+H(1−H_p/(2k))=48.48`, 단독 진입 이득 지배 부등식, 그리고 옛 주장 "both inactive below H_col"을 제거·대체. 1482 → **1536검사**(+54), 실패 0.
  6. `src/experiments.py`: P2 theory 블록에 `regime`, `boundary`, `a_eq`, `u_eq`, `J_eq`, `part_A/U`, `entry_A/U`, `a_alone`, `u_alone` 추가. P2 시뮬레이션은 균형 케어 `(a_eq,u_eq)`에서 평가하도록 변경(`J_eq` 측정, `PtwoDev`는 `J_eq` 기준).
- **테스트**: `test_audit_c1_p2_three_regimes_numerically`(H=30/40/48/49.999/50/50.001, γ=0.2), `test_audit_c1_printed_three_regimes_and_domain`(인쇄 문구·금지 문구), `test_audit_c1_printed_inequality_pinned_with_negative_control`(고유 리터럴 + 부등호·정의역 변조 음성 대조), `test_audit_m5_verifier_checks_three_regimes`.
- **미수행**: 일반(비대칭 `k_A≠k_U`, `s≠1/2`) 경우의 세 구간 해석해는 명제로 전개하지 않고 `p2_equilibrium`의 수치적 내쉬 검사(레지스트리 18조건)로만 다뤘다. 보고서 C-1 수정 제안의 "필요하면 비대칭 균형도 정리"는 대칭 경우만 명제로 정리했다.

### M-1 (중대) — γ=0.2 예시의 모순과 비균형 내부해 제시

- **사실 확인**: `H_p=0.8×60=48.0`은 `2θ=40 < H_p ≤ H_col=50`의 단독 진입 구간이다. 대칭 내부 공식값 `a^N=0.1935`는 `ka^N=19.35<θ=20`으로 참여 위반(이득 `1.873<φ=2`), `J=42.768`도 내부 공식값이다. 균형은 비대칭 `(a,u)=(0.2400,0)`, `J=0.5×100×0.24²+60×0.76=48.4800`이다.
- **수정**: `paper/main.tex` 해당 문단에서 괄호 "above the collapse threshold, not below it"를 삭제하고 "lies in 2θ=40.0 < H_p ≤ H_col, the single-entry regime"로 서술. 내부 공식값 `a^N=0.1935`, `J=42.768`은 "symmetric interior formula … but violates participation (ka^N=19.35<θ=20)"으로 명시해 균형이 아님을 분명히 했다. 균형값 `0.2400`, `48.4800`, 단독 진입 이득 `2.88 > φ`, 상대 잠재 이득 `1.663 < φ`를 매크로로 배선했다. `manuscript_kr.md` §2.2도 같은 내용으로 재작성.
- **테스트**: `test_audit_m1_gamma02_example_is_single_entry`(매크로 값·금지 문구·국문 요약 확인).
- **미수행**: 없음.

### M-2 (중대) — P1 결과 문단 방향 역전

- **사실 확인**: `q=0.02→τ*=1.3898`, `q=0.10→3.4016`(증가), `f=1→3.4016`, `f=4→1.6688`(감소). 명제 1(c)의 "increases in V and q and decreases in d and f"와 일치.
- **수정**: `paper/main.tex` P1 결과 문단을 "The delay rises with the bad rate and falls with the friction and the dispute cost"로 정정.
- **테스트**: `test_audit_m2_delay_direction_phrase`(문구 고정 + `q`·`f` 조건 값 방향 확인), `test_audit_m5_qualitative_phrase_pinned_with_negative_control`(고유 출현 횟수 1 확인).
- **미수행**: 없음.

### M-3 (중대) — 명제 2(c) 정의역 오류

- **사실 확인**: `H_col=2kθ/(k−θ)`가 양수·유한이려면 `θ<k`가 필요·충분이다(`k≤θ<√2k`이면 `H_col≤0` 또는 ∞). `theory.py`는 이미 `θ≥k`에서 `inf` 처리.
- **수정**: `paper/main.tex` 식 (10)을 `θ=√(2kφ)<k`로 정정(식 전체를 `H_p>H_col=…, θ=√(2kφ)<k,`로 재작성), `src/formula_claims.py` SNIP `eq:hcol`을 새 인쇄 식으로 동기화하고 주장에 `θ<k`, `2θ<H_col` 검사를 추가. `src/verify_theory.py`의 `z=1`·경계 목록 docstring도 `H_p=2θ`, `H_p=H_col`로 갱신. `manuscript_kr.md` §2.2는 이미 `<k`를 쓰고 있으며 새 서술과 일치.
- **테스트**: `test_audit_m3_theta_domain_is_less_than_k`(SNIP·formula status 23/0·`H_col(100,50)=inf`), `test_printed_comparative_statics_and_domains`, `test_printed_boundary_operators_match_definitions` 갱신.
- **미수행**: 없음.

### M-4 (중대) — P4(a) 격차 방향 오류

- **사실 확인**: `D=100` 선두 격차 `(1−β)H/k=0.6×0.6=0.3600`, `D=200` 상한 구간 `H/k=1.20`에서 `1−βH/k=1−0.48=0.5200`으로 **증가**. 상한 없는 외삽은 `0.6×1.2=0.72`.
- **수정**: `paper/main.tex` P4(a) 문단을 "enters the capped-social regime … its gap rises from 0.3600 to 0.5200, more slowly than the uncapped extrapolation (1−β)H/k because the social audit is capped at one"으로 정정. `manuscript_kr.md` §2.4도 "0.3600에서 0.5200으로 늘어난다(기울기가 0.6에서 0.4로 줄어드는 만큼 상한 없는 외삽 0.72보다 작다)"로 정정.
- **테스트**: `test_audit_m4_gap_rises_in_capped_regime`(매크로 `ApLeadGap=0.3600`, `ApLeadGapSat=0.5200`, 조건 값 비교, 국문 문구).
- **미수행**: 없음.

### M-5 (중대) — P5 `q*`의 경계 발산 서술

- **사실 확인**: `θ_req(V_b)=α_F`에서 로그 인수가 1이므로 `q*(V_b)=0`이고 `V↓V_b+`에서 0으로 연속, `V=20`에서 0.0992, 최대 `0.1964`(`V≈38.4`), 이후 감소(`V=100` 0.1344, `V=200` 0.0804).
- **수정**: `paper/main.tex` P5 결과 문단을 "rises continuously from zero at the zero-review boundary V_b=16.49 (and is zero below it), reaches a maximum of 0.1964 near V=38.4, and then falls"로 정정. `src/build_tables.py`에서 `q*(V)`의 내부 최대를 황금분할 탐색으로 계산해 매크로 `ApQstarPeak=0.1964`, `ApQstarPeakV=38.4`로 배선. `src/make_figures.py` fig4(b) 곡선을 `V_b`에서 시작하도록 바꿔 "0에서 연속 출발"이 그림에서도 보이게 했다.
- **테스트**: `test_audit_m5_qstar_rises_continuously_from_vb`(금지 문구 "diverges" 부재, `V=16`의 `q*=0`, `V_b` 바로 위 >0, 매크로 값·최대 위치).
- **미수행**: 없음.

### M-6 (경미) — 국문 결론 부정 누락

- **사실 확인**: `V_cap≥V_E`(임의 `τ`에서 `e^x−1≥x`)이므로 상한이 구속되는 거래는 이미 손익분기 이상이어서 고정 상한 지연의 에스크로 비용은 즉시 결제 이하.
- **수정**: `manuscript_kr.md` §3 첫째 문단을 "상한이 걸려도 에스크로 비용은 즉시 결제보다 비싸지 않는다"로 정정.
- **테스트**: `test_audit_m6_korean_negation`.
- **미수행**: 없음.

### m-1 (경미) — `ratio_leader_last` 오계산

- **사실 확인**: `experiments.py`가 `aN[0]/aN[-1]`(등급 1/등급 5)을 계산. 지도 등급은 `leader=argmax H_i/k_i`(기준 등급 2). `p4a_base` 정답 `0.24/0.16=1.50`(저장값 1.2), `equalvol`·`highrisk`·`uniform`·`asymk`는 1.0.
- **수정**: `aN[leader]/aN[-1]`로 변경. 코드 변경 후 `experiments.py --force --workers 4`를 **2회** 재실행하고 `--merge`·`--check`를 수행했다(§3). 새 병합 JSON SHA-256은 아래와 같고 2회의 SHA가 일치한다.
- **테스트**: `test_audit_m1_ratio_leader_last_uses_the_leader`(12조건 전건 `a_N[leader]/a_N[-1]` 일치, 기준 1.50, 매크로 `ApRatioLeadLast=1.50`).
- **미수행**: 없음.

### m-2 (경미) — fig4(a) "class 5" 라벨 잘림·캡션

- **사실 확인**: 등급 5 점 `(x,e)=(12,0)`이 x축 위인데 오프셋이 `(4,−14)`pt라 축 아래로 내려가 잘림. 등급 1·2가 `x=36`으로 겹쳐 원은 4개만 보임.
- **수정**: `src/make_figures.py` `offs[4]=(4,12)`로 점 위쪽에 배치; `paper/main.tex` fig4 캡션을 "circles mark the agent classes (classes 1 and 2 share x_i=36)"로 수정. `figures/fig4_kkt_mediation.png` 재생성 후 이미지를 직접 열어 class 1,2 / 3 / 4 / 5 라벨이 모두 잘림·충돌 없이 보임을 확인.
- **테스트**: `test_audit_m2_m3_figure_label_regressions`(소스 오프셋·캡션 문구), 재생성 일치는 `check_numbers.py` G3·재생성 게이트.
- **미수행**: 없음(육안 확인 완료).

### m-3 (경미) — fig3(a) 전환값 라벨 가독성

- **사실 확인**: 세 라벨이 7pt 세로 회전·`y=3`으로 `V*`가 곡선과 충돌, 축 근처에서 빽빽함.
- **수정**: `src/make_figures.py`에서 세 라벨을 수평 8.5pt, 흰 바탕 둥근 상자, `V*`는 `y=15`(곡선이 비어 있는 아래쪽·점선 오른쪽), `V_ES`는 `y=82` 점선 왼쪽, `V_SB`는 `y=74` 점선 오른쪽에 배치(`rotation=90` 제거). `figures/fig3_ladder.png` 재생성 후 이미지를 열어 세 라벨 모두 판독 가능하고 곡선·범례와 겹치지 않음을 확인(범례가 `V*` 자리를 가려 처음 배치를 `y=15`로 옮겼다).
- **테스트**: `test_audit_m2_m3_figure_label_regressions`(`rotation=90` 부재, 8.5pt, 오프셋).
- **미수행**: 없음(육안 확인 완료).

### m-4 (경미) — 붕괴 행에 참여 위반 내부해 표기

- **사실 확인**: 기존 `tab_p2_split`은 `active` 열이 `N`인 행에도 내부 공식 `a^N,J`를 실었다(`g02` 0.1935/42.77, `H40` 0.1667/30.56 등 8개 행). P2 시뮬레이션도 내부 공식점을 평가했고, fig2(a)는 참여를 무시한 내부 공식 곡선을 표기 없이 그렸다.
- **수정**:
  1. `src/build_tables.py`: `tab_p2_split`을 `a^{eq}, u^{eq}, a^o, J^{eq}, J^o, regime` 열로 재구성. `regime`은 `both`/`asym`/`zero`이며 `*`는 참여 경계(무차별). 캡션에 세 구간의 정의, `J^eq`가 셋업 비용 φ를 제외함, `both`가 아닌 행에서는 내부 공식해가 참여 조건을 위반해 균형이 아님을 명시. 이제 표에 `0.1935`(g02), `42.77`, `0.1667`(H40) 같은 위반 내부해가 나타나지 않는다.
  2. `src/experiments.py`: P2 `hyper`에 `a_eq,u_eq`를 추가하고 P2 시뮬레이션을 균형 케어에서 평가(`meas["J_eq"]`), `PtwoDev`는 `J_eq` 대비.
  3. `src/make_figures.py`: fig2(b)가 `J_eq`를 플롯. fig2(a)는 내부 공식 `J(s)` 곡선임을 `paper/main.tex` P2 결과 문단과 fig2 캡션에 명시("Where the interior solution violates a participation constraint (e.g. H=40) the curve is not an equilibrium, and Table 4 reports the equilibrium instead").
  4. `manuscript_kr.md` §2.2: 붕괴 행 `0.1667(붕괴)`·`임계 아래가 되어 0.1935` 표기를 세 구간 균형 값으로 재작성.
- **참고**: 결과 JSON의 theory 블록에는 내부 공식 객체를 `a_N, u_N, J`로, 균형 객체를 `a_eq, u_eq, J_eq`로 함께 보존한다(투명성 목적; 표와 시뮬레이션·그림은 균형 객체 사용).
- **테스트**: `test_audit_m4_p2_table_reports_equilibrium_care`(표 헤더·행 값·금지 값 부재·`meas["J_eq"]` 근사 확인).
- **미수행**: fig2(a) 자체를 참여 인식 곡선으로 다시 그리지는 않았다(비연속·다중균형 때문에 곡선이 톱니처럼 되어 가독성이 나빠짐). 대신 캡션·본문에서 내부 공식 곡선임을 명시하고 표가 균형을 보고한다.

### m-5 (경미) — 방향·부등호·정성 산문 게이트 공백

- **사실 확인**: T05(결과 문단 방향 역전), T06("single hump"→"trough"), T20(`H>H_col`→`H<H_col`)이 미탐지됐던 이유는 (i) 수치·매크로 게이트가 문장의 방향 어휘를 보지 않고, (ii) `"H>H_col" in main.tex` 같은 부분문자열 검사가 다른 위치의 같은 문자열 때문에 통과했기 때문이다.
- **수정**:
  1. `src/formula_claims.py`: SNIP `eq:hcol`을 새 인쇄 식(`H_p>H_{\rm col}=…, θ=√(2kφ)<k,`)으로 동기화하고 `θ<k`·`2θ<H_col` 검사를 추가(총 23주장 유지, 실패 0).
  2. `tests/test_payment_escrow.py`: 감사 회귀 테스트 15개 추가 — 문장 고유 리터럴 고정과 변조 음성 대조(`single hump at the centre`, `H_p>H_{\rm col}` 식, `if 2θ<H_p≤H_col`), 방향 어구 고유 출현 횟수 1 단언(P1 결과·P2 격차·P5 경계), 대체 불가능한 금지 문구(`falls with the bad rate`, `diverges at the`, `gap falls to`, `<√2k`) 부재 단언, `verify_theory.py` 세 구간 검사 고정, SNIP 동기화 검사.
  3. `src/verify_theory.py`: `H_p=2θ`·`H_p=H_col` 양방향 검사 추가(§3 검사 수 반영).
- **테스트**: 위 감사 회귀 테스트들(`test_audit_c1_printed_inequality_pinned_with_negative_control`, `test_audit_m5_qualitative_phrase_pinned_with_negative_control`, `test_audit_m5_verifier_checks_three_regimes` 등).
- **미수행**: 보고서 §4의 적대적 변조 20건을 별도 미러에서 재실행하지는 않았다(2차 감사 에이전트 몫). 대신 T05·T06·T20에 해당하는 문구·부등호를 고유 리터럴과 변조 음성 대조 테스트로 고정했다.

---

## 3. 전 게이트 재실행 결과

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **46 passed** (4 code-hash + 41 study + 1 skeleton; 감사 회귀 15 포함) |
| 이론 검증 | `python3 src/verify_theory.py` ×2 | 13묶음, **1536검사, 0실패**, worst residual **3.720e-07**; 2회 `results/theory_verification.json` 바이트 동일(SHA-256 `bd0d36c3274c1806123f2897c5206f9e5881040ca8902e54207a8bd2a05cb80f`), 벽시계 필드 없음 |
| 실험 | `python3 src/experiments.py --force --workers 4` ×2 + `--merge` | 108조건, 병합 JSON SHA-256 **`855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e`** (2회 동일) |
| 출처 | `python3 src/experiments.py --check` | **provenance problems: 0**; `code_sha256` = `8e6000eb3d5980fee7a7e67fefc7905a7aeadb11083b90cca1b45e92762f05a1` |
| 참고문헌 (live) | `python3 src/verify_bib.py` | **PASS**, 43/43 (arXiv 16, DOI 27), 43 cited, uncited 0, errors 0 |
| Tectonic | `tectonic -X compile main.tex` | **18쪽**, warning/overfull/underfull/undefined **0** |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)**: 매크로 241, 클레임 241, 표 10, 그림 4, 수식 주장 23(실패 0), PDF 18쪽, 재생성 불일치 0, G1–G4 0, ZIP 동일성 0, 산문 숫자 0, 매크로-숫자 오타 0 |
| ZIP | `python3 src/build_package.py` 후 `check_numbers.py` 재개봉 대조 | 155 엔트리, `testzip()=None`, 폴더와 바이트 동일, ZIP 게이트 0 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS**, 개인정보·경로 0건 |

PDF SHA-256: `4361850a031b3f022c594e358ef35a77cd37fb5ebf1d9118aa7fe6f3d31f844d` (18쪽).
이론 검증 기록: `results/theory_verification.json` SHA-256 `bd0d36c3274c1806123f2897c5206f9e5881040ca8902e54207a8bd2a05cb80f`.
병합 결과 JSON: `results/payment_results.json` SHA-256 `855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e`.

> 코드 변경(`theory.py`, `experiments.py`, `build_tables.py`, `make_figures.py`, `formula_claims.py`)으로 `code_sha256`과 병합 SHA가 바뀌었고, 108개 part 전부를 `--force`로 다시 만들었다. 문서·표·그림·ZIP·해시 토큰은 이 새 값으로 일괄 갱신했다.

---

## 4. 교훈 반영 (`TH-Lab/knowledge/LESSONS_LEARNED.md`)

- **L-164** 대칭 내부해에서만 유도한 "if and only if 붕괴 임계"는 단독 진입 편익(`σH>θ`)을 검토하지 않으면 거짓 — 고정비·진입 결정이 있는 모형은 상대 극단 이탈(혼자 진입)을 먼저 써 보고 세 구간으로 정리.
- **L-165** 표·그림·시뮬레이션이 "붕괴" 플래그 옆에 내부 공식값을 실으면 자기모순 — 균형 객체를 저장·인쇄·시뮬레이션하고 공식값은 이름으로 구분.
- **L-166** 결과 문단의 방향 어휘·부등호·정성 어구는 수치 게이트를 빠져나간다 — 고유 리터럴 + 변조 음성 대조로 고정하고 표시 부등호는 SNIP에 넣는다.
- **L-167** 역할 이름(`leader`)이 붙은 파생 필드는 고정 위치가 아니라 선택된 역할 인덱스로 계산하고 역할 기준으로 테스트한다.
- **L-168** 축 끝 설명·경계 라벨은 수치 게이트에 보이지 않으니 축 안쪽·흰 바탕 상자·수평 배치로 두고 렌더링 이미지를 직접 확인한다.

일회성 오타·숫자·문장 수정(부호 방향 문장 등)은 교훈에 넣지 않고 이 연구의 파일에서만 고쳤다.

---

## 5. 상태 동기화와 남은 일

- `README.md`, `README.ko.md`, `AUDIT_CHECKLIST.md`, `manuscript_kr.md`(상단 상태·§3 말미), `knowledge/RESEARCH_INDEX.json`(S25)에 **1차 독립검증 6.0/10·조건부 보류 → 결함 12건 수정 완료 → 2차 독립 재감사 대기**를 반영했다. `paper/main.tex` 초록·§6·한계절의 "independent verification has not been performed" 문장도 1차 감사·수정 완료·2차 대기로 정정했다.
- `independent_verification_report.md`는 수정하지 않았다.
- **미수행(남은 일)**:
  1. **2차 독립 재감사(규칙 5)**: 별도 독립검증 에이전트가 격리 사본에서 개정본을 재감사해야 한다(이 문서 작성자는 수정 담당이므로 자가 재감사 금지).
  2. `docs/` 사이트 카드·논문 페이지 게시와 `git commit`/`push`: 이번 브리프에서 금지되어 수행하지 않았다(메인 에이전트의 승인 단계).
  3. 사람 동료심사, 실제 결제 데이터·현장 실험, LLM 에이전트 실험은 범위 밖으로 수행하지 않았다.
  4. 보고서 §4의 적대적 변조 20건 전체 재실행은 2차 감사에서 확인할 항목으로 남긴다(이번에는 해당 유형의 회귀 테스트로 탐지 기제를 보강).

---

## 6. Round 2 독립 재감사 결과와 경미 2건(R2-N1·R2-N2) 마감

**Round 2 판정(2026-12-23)**: 별도 독립검증 에이전트(작성·수정 에이전트와 분리, 규칙 5), 격리 사본 — **9.2/10, 공개 가능**. 치명 0·중대 0·미해소 0, Round 1 결함 12건 전건 해소 확인, 전 게이트 격리 재실행 PASS, 독립 재유도 108조건 theory 블록 1,878필드 100% 일치(불일치 0), 적대적 변조 21건 중 실질 탐지 19건(ZIP 게이트 포함 20/21). 보고서는 `independent_verification_report.md` 본문을 보존한 채 하단에 append했으며 원문은 수정하지 않았다. 남은 결함은 이번 수정 과정에서 새로 생긴 경미 2건(R2-N1, R2-N2)뿐이었고, 둘 다 이 마감 개정본에서 수정했다.

### 6.1 항목별 마감

| 항목 | 내용 | 수정 위치·증거 |
|---|---|---|
| **R2-N1** (경미) | 명제 2(c)(ii) 인쇄식이 케어 상한 `min{1, H_p/(2k)}`을 빠뜨려 정의역 모서리(`θ>k/2, H_p>2k`)에서 케어가 1을 넘고 비용이 음수가 됨(부록 증명은 이미 상한을 인정) | `paper/main.tex` 명제 2(c)(ii)를 `a=min{1,H_p/(2k)}`, `J=(k/2)a²+H(1−a)`로 고치고 `H_p≤2k`면 `a=H_p/(2k)`, `J=H_p²/(8k)+H(1−H_p/(2k))`, `2k<H_p≤H_col`이면 `a=1`, `J=k/2` 분기를 병기; 부록 A 명제 2 증명 요약(803행)·`manuscript_kr.md` §2.2·`README.md`/`README.ko.md` P2 행·`RESEARCH_INDEX.json` S25 P2 행 동기화. `src/verify_theory.py`에 모서리 검사 4개 추가(k=100, φ=30 → θ=77.46<k, H_col=687.30; H_p=250 → a=1, u=0, J=50; H_p=300 → a=1, J=50 — 옛 인쇄식은 −37.5). 회귀 테스트 `test_audit_r2_n1_care_cap_formula_and_corner`(고유 리터럴 + 상한 제거 음성 대조 + 모서리 수치). 1536 → **1540검사**(0실패) |
| **R2-N2** (경미) | 상태 블록 회귀 테스트가 `manuscript_kr.md` 전체에서 부분문자열을 찾아, 상단 상태 블록만 바꾼 변조 A15(`6.0/10`→`6.0점`)를 놓침 | `tests/test_payment_escrow.py`의 상태 블록 테스트를 `test_round2_status_block_states_reaudit_and_has_negative_control`로 재작성: 첫 `## ` 이전 블록만 잘라 Round 2 문구(9.2/10, 공개 가능, R2-N1, R2-N2, 3차 재감사)를 검사하고, 상단 블록의 `9.2/10`만 `9.2점`으로 바꾸는 A15형 음성 대조(바꾼 문서 전체 검색에는 `9.2/10`이 남지만 상단 블록 검사는 실패)를 추가. `src/check_numbers.py` G2 `STATUS_METRIC_RE`에 점수 표기(`/10`)를 추가해 상태 블록의 `9.2/10`을 색인과 대조. 문서 동기화 회귀 `test_round2_status_synced_across_documents` 추가. 46 → **48테스트** |

**교훈**: 공통 적용 가치가 있는 두 건만 `TH-Lab/knowledge/LESSONS_LEARNED.md`에 추가 — **L-169**(명제 인쇄식의 정의역 모서리까지 계산·검증: 증명이 인정한 상한을 명제 문장이 빠뜨림), **L-170**(상태 블록 테스트는 첫 `## ` 이전으로 자르고 상단 블록만 변조하는 음성 대조). 일회성 문구·수치 수정은 교훈에서 제외했다.

### 6.2 마감본 게이트 재실행

| 게이트 | 결과 |
|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` → **48 passed** (46 + R2-N1 1 + 문서 동기화 1; 상태 블록 테스트는 재작성으로 개수 불변) |
| 이론 검증 ×2 | `python3 src/verify_theory.py` → 13묶음, **1540검사, 0실패**, worst residual **3.720e-07**; 2회 바이트 동일 SHA-256 `668630b6a27515d3598f1131ea550d202dc4cceaf911c13c90d96a246077df8f` |
| 출처 | `python3 src/experiments.py --check` → provenance problems **0**; `code_sha256` **`8e6000eb3d5980fee7a7e67fefc7905a7aeadb11083b90cca1b45e92762f05a1` 불변**(`theory.py`·`env_*.py`·`experiments.py` 무수정) → 108조건 재실행 불필요, 병합 SHA-256 `855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e` 유지 |
| 참고문헌 (live) | `python3 src/verify_bib.py` → **PASS**, 43/43 (arXiv 16·DOI 27), cited 43, uncited 0, errors 0 |
| Tectonic | `tectonic -X compile main.tex` → **18쪽**, warning/overfull/underfull/undefined **0** |
| 수치 감사 | `python3 src/check_numbers.py --json` → **PASS (0 mismatches)**: 매크로 241, 클레임 241, 표 10, 그림 4, 수식 주장 23(실패 0), PDF 18쪽, 재생성 불일치 0, 값 불일치 0, G1–G4 0, ZIP 동일성 0, 산문 숫자 0, 매크로-숫자 오타 0 |
| ZIP | `python3 src/build_package.py` → **155 엔트리**, `testzip()=None`, 폴더와 바이트 동일 (ZIP 게이트 0) |
| 저장소 감사 | `python3 platform/audit_repo.py` → **AUDIT PASS**, 개인정보·경로 0건 |

PDF SHA-256: `b3bd4d04b0f5a56b69e842488553eb0f1c1c623e856a6760575fc7e0c6172c07` (18쪽). 이론 검증 기록 SHA-256 `668630b6a27515d3598f1131ea550d202dc4cceaf911c13c90d96a246077df8f`. 병합 결과 JSON SHA-256 `855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e`(불변).

### 6.3 상태 동기화와 남은 일

- `paper/main.tex`(초록·§6 검증과 감사·§8 한계), `README.md`, `README.ko.md`, `AUDIT_CHECKLIST.md`, `manuscript_kr.md`(상단 상태·§3 결론), `knowledge/RESEARCH_INDEX.json`(S25)을 모두 **Round 2 9.2/10, 공개 가능, 신규 경미 R2-N1·R2-N2 마감, 마감본 3차 재감사·인간 동료심사·실제 결제 데이터/현장·LLM 실험 미수행**으로 일치시켰다. `independent_verification_report.md`는 수정하지 않았다.
- `docs/papers/agent-payment-escrow.html` 논문 페이지와 허브 카드·통계·요약·검증 상태표를 추가하고 `platform/publish_study.py --id S25`로 25번째 연구(Study 25)를 `docs/`에 배포했다(`docs/validate_site.py --strict` 0오류·0경고, Studies 드롭다운 26개).
- **남은 일(미수행)**: R2-N1·R2-N2 마감본의 3차 독립 재감사(규칙 5 — 별도 독립검증 에이전트 몫), 사람 동료심사, 실제 결제 데이터·현장 실험, LLM 에이전트 실험.
