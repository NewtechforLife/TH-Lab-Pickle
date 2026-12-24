# Round 1 독립검증 결함 수정·재검증 기록 — Study 27 (2026-12-dp-budget-minority-protection)

- 대상: `studies/2026-12-dp-budget-minority-protection/` (Study 27, `S27`)
- 근거 보고서: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-24,
  격리 사본 적대적 감사, **7.0/10, 조건부 보류**, 치명 0 · 중대 4건 M1–M4 · 경미 14건 m1–m14 ·
  정합 변조 미탐지 10종). 보고서 원문은 수정하지 않았다.
- 수정·재검증: 2026-12-24. 저자 측 수정 기록이며, 독립 재감사는 규칙 5에 따라 수정에 관여하지
  않은 별도 독립검증 에이전트가 수행했다(`independent_verification_report.md`의 Round 2 섹션,
  원문 무수정).
- 상태: **1차 독립검증 7.0/10(조건부 보류) 결함 18건 전건 수정 → 2차 독립 재감사 8.7/10(공개 가능:
  치명 0·중대 0, 경미 R2-N1–R2-N6·잔여 한계 R2-N7) → R2-N1–R2-N6 마감·전 문서 동기화·배포
  (2026-12-24, §7)**. 마감본 3차 재감사·인간 동료심사·실제 의료·인구 데이터·LLM 실험·사람 대상
  실험은 수행하지 않았다.

## 1. 해소 요약표 (M1–M4, m1–m14)

| # | 결함 (보고서) | 수정 내용 (파일·줄) | 재검증 근거 (테스트) |
|---|---|---|---|
| **M1** | P2(f) 거짓 비교정태: `ε_tot^crit`은 `ε_tot`에 의존하지 않는데 `ε_tot`에 대해 상승한다고 인쇄 | `paper/main.tex:365–368`을 "$\\varepsilon_{\\rm tot}^{\\rm crit}$ rises in $N$, $\\pi$ and $R^{\\star}$ and does not depend on $\\varepsilon_{\\rm tot}$; $N_V^{\\rm crit}$ rises in $\\varepsilon_{\\rm tot}$ and falls in $R^{\\star}$ and $\\pi$"로 정정. `src/verify_theory.py` `check_p2`에 `eps_tot_crit(N,pi,R*)` 부호 검사(+,+,+), `eps_tot_crit(eps_tot)` 0-도함수 검사, `NV_crit(pi)` 부호 검사(−) 추가 | `tests/test_dp_budget.py::test_m1_p2f_printed_signs_match_finite_differences` — 인쇄 문장 리터럴 고유 pin, 중앙 유한차분 부호 표(`N:+1, pi:+1, R*:+1, eps_tot:0`; `NV_crit: eps_tot:+1, R*:−1, pi:−1`)와 대조, 동사 반전 음성 대조, 옛 문장 부재, `verify_theory` P2 그룹 82검사 0실패. 조건 5개(`p2_eps1..eps8`)에서 `eps_tot_crit` 완전 불변·`NV_crit` 증가도 테스트(`test_c04…`) |
| **M2** | 그림 1(a) `n_max` 마커가 `(454, ε_used=1.0627)`에 찍혀 곡선(3.995) 밖 | `src/make_figures.py`에 `fig1_markers(res)` 추가 — `n_max` 마커를 `(n_max, ε(n_max))`에, `n*` 마커를 `(n*, ε_used)`에 따로 표시하고 주석 화살표도 새 좌표로. `figures/`·`paper/figures/`·PDF·ZIP 재생성 | `test_m2_fig1_nmax_marker_on_curve` — `fig1_markers`가 `ε(n_max)=3.9954`(예산선 4.0 근처)를 가리키고 `ε_used`와 2 이상 차이 남을 확인, 옛 좌표 음성 대조, 생성기 소스 pin. 신규 PNG 육안 확인 완료 |
| **M3** | 부록 P5(a) 증명의 "which is the same inequality"가 거짓(기울기 조건과 무감사 대비 조건이 `k`만큼 다름) | `paper/main.tex:1018–1022`: "α=δ minimises J on [0,δ] iff pL/δ>(1−p)W; it beats no audit (α=0, cost pL) iff (1−p)Wδ+k<pL ⇔ δ<δ_max(k) and k<pL, and this is the binding condition"으로 정정(명제 P5(a) 결론·수치는 불변) | `test_m3_p5a_proof_slope_vs_nonaudit_conditions` — 옛 문구 부재, 정정 문장 고유 pin, 보고서 반례(`p=0.08,L=200,W=60,k=5,δ=0.2`: 기울기 조건 성립·비용 16.04>16·δ_max=0.1993<δ)와 δ_max 양쪽 `audit_worth` 참/거짓 확인 |
| **M4** | P4(b) 비례·위험우선 "벤치마크"가 등급 상한을 무시해 실행 불가능한데 미명시 | `paper/main.tex:576–581` P4(b)에 "both ignore the per-class ceilings (they are uncapped and may be infeasible when a ceiling binds) … uncapped reference rules" 명시. `paper/main.tex:612–619` 기준점 문장에 상한 위반 수(`13`, `16`), 비교 역전 조건 수(`4`) 명시. `src/build_tables.py` `derived()`에 `NCapViolProp/NCapViolPrio/NPropBeats` 및 매크로 `DpNCapViolProp=13`, `DpNCapViolPrio=16`, `DpNPropBeats=4` 추가. P4 표(`tab_p4_waterfill.tex`)에 비상한 두 열 `R_prop†`, `R_prio†`와 행별 상한 위반 표시(`*`)·캡션 카운트 추가. `README.md`, `README.ko.md`, `manuscript_kr.md`에 동일 주기. **실행 가능 상한-투영 벤치마크 추가는 하지 않고**, 기존 실행 가능 비교대상(상한 적용 균등수위 분할)을 유지하며 비상한 규칙의 위반·역전을 정량 표기하는 쪽으로 정리 | `test_m4_uncapped_benchmarks_caveat_and_counts` — 17개 P4 조건에서 위반 조건 집합(비례 13개·위험우선 16개)과 역전 4개(`p4_B30`,`p4_gam02`,`p4_flatn`,`p4_cap5_2`)를 고정 목록으로 pin, 매크로 값·원고 문구·표 열·`*` 표시·README/국문 문구를 대조; `check_documents` labeled phrase로 3문서 문구 pin. `src/theory.py`의 `p4_rprop`·`p4_rprio` 정의는 변경하지 않음(재실험 불필요) |
| **m1** | `eq:p3env`만 `formula_claims` 24개에서 누락 | `src/formula_claims.py`에 `eq:p3env` SNIP·수치 주장 추가(세 max–min 부등식의 좌변 전사 vs `p3_envelope_conditions` 구간 폭·플래그, 3지점) | `test_formula_claims_pass` 25/25 통과 |
| **m2** | `tab_p1_compose.tex` `epsT1` 행이 비구속 `ε*=1.0730`과 구속 복지 `W*=2.2164`를 나란히 인쇄 | `src/build_tables.py` `tab_p1`을 `ε_o=min{ε*, ε_tot}`·`W(ε_o)` 열로 변경(캡션에 정의), `epsT1` 행 1.0000·2.2164로 정정 | `test_m2_tab_p1_spent_budget_and_m14_zip_prefix` — `epsT1` 행에 1.0000·2.2164, 1.0730 부재; base 행 1.0730·2.2279; 일반 산수 `W(1.0)=2.2164` 확인 |
| **m3** | P3 예시의 "(on envelope =0)" 표기가 모호 | `paper/main.tex:485–537` 11곳을 "not on the envelope: flag $=\Dp…$" / "flags $=\Dp…$ and $\Dp…$"로 수정 | 생성 문장 pin 14개 유지(`check_sentence_macro_pins` 0건), `test_prose_pins…` 통과, 모호한 "(on envelope" 표현 잔존 0건("not on the envelope" 11곳으로 교체) |
| **m4** | P5(e) `p` 부호가 경계 양수 영역에서만 성립 | `paper/main.tex:716–717`에 "On the region where the boundaries are positive ($k<pL$ for $\delta_{\max}$ and $k<pL^2/(4\ell)$ for $\delta_{\rm sw}$)" 조건구 추가(방향 문장 리터럴은 유지) | `test_direction_sentences_match_finite_differences` P5(e) pin 유지, `check_numbers` 문장 pin 0건 |
| **m5** | 부록 P5 증명의 `δ_0` 미정의 | `paper/main.tex:1031–1033`: `δ_0`를 `δ_sw`로 바꾸고 "with $\delta_{\rm sw}<1$, which holds when $h_{\rm col}$ is interior because $k+(1-p)W>pL^2/(4\ell)$" 조건 명시 | `test_m5_p5_proof_delta_sw_at_hcol` — 문장 고유 pin, `y(h_col)>1`, `δ_sw∈(0,1)`, `(1+ln y)/y=δ_sw` 수치 확인, `verify_theory` P5에 동일 검사 3건 추가 |
| **m6** | 국문 요약 "이득과 위험이 같아지는 지점(1.0730)"이 총량 기준 거짓 | `manuscript_kr.md:22`을 "한계 이득과 한계 위험이 같아지는 지점(1.0730)"으로 정정 | `test_m6_m7_korean_conclusion_and_relative_reduction`(옛 문구 부재 + 고유 문구 pin) |
| **m7** | 국문 요약 "잔여 위험을 0.0617만큼 줄입니다"가 상대 감소를 절대량처럼 표기 | `manuscript_kr.md:28`을 "상대적으로 6.17%(0.0617)만큼"으로 정정 | 같은 테스트 + `check_documents` labeled phrase `상대적으로 6.17%(0.0617)만큼` |
| **m8** | 그림 4(b) 캡션이 그리지 않은 경계선을 "plots"라고 주장 | `paper/main.tex:850–852` 캡션을 "…the optimum $f^{\star}$, the no-audit cost $pL$, and the single-audit and frequency boundaries annotated in the panel"으로 수정 | `test_m8_fig4_caption_and_m9_fig2_annotation` — 새 문구 pin, 옛 문구 부재 |
| **m9** | 그림 2(a) "majority budget resets" 부정확 + 범례가 곡선 어깨에 접촉 | `src/make_figures.py:122–128` 문구를 "majority budget slope jumps"로 수정, 범례를 `upper right`(bbox `(1.0,0.90)`)로 이동 | 같은 테스트 + 신규 `fig2_equity.png` 육안 확인. **정정(R2-N2)**: 이때 적은 "범례·주석·곡선 비충돌"은 사실과 달랐다 — Round 2 확대 육안에서 범례 상자가 minority 적응형(파랑)·균등분할(빨강) 곡선과 겹쳤다. 마감 개정에서 범례를 그래프 바깥 하단으로 옮기고 `fig2_legend_clearance` 측정(곡선 점 0개·축 밖) + 육안 확인으로 대체했다(§7 R2-N2) |
| **m10** | 초록 "(or the group is smaller than $N_V^{\rm crit}=4823.8$)"가 `ε_tot` 의존 값을 기준점 값으로 사용 | `paper/main.tex:57–59`을 "(or, at the baseline budget, $N_V<N_V^{\rm crit}=\DpNVCrit$)"로 수정 | `test_m10_abstract_nvcrit_baseline_qualifier` — 고유 pin, `NV_crit(ε_tot=1)=262.55` vs 기준점 `4823.81` 대조, 한정어 제거 음성 대조 |
| **m11** | `tab_sim_summary.tex` "largest absolute deviation"가 스케일 다른 값을 한 열에 둠 | `src/build_tables.py` `derived()`에 `DevRelP*` 추가, `tab_sim_summary`에 "relative at max" 열(P1 0.29%, P2 0.64%, P3 0.09%, P4 1.47%, P5 0.80%)·캡션 보강, `paper/main.tex:804–812` §4 문장에 상대 열 안내 | `test_m11_sim_summary_relative_column` — 원시 JSON에서 최대 절대편차 지점의 상대값을 재계산해 표 행과 대조 |
| **m12** | `macro_bindings.json`이 전부 derived/param라 derived 자기참조 변조(C04)를 통과; 체크리스트 과대서술 | `tests/pins/macro_bindings.json`을 465개로 갱신하고 핵심 79개 매크로를 **cond(조건 id+필드) 원천**으로 전환(11개 필수 목록 포함). `AUDIT_CHECKLIST.md`에 정확한 출처별 카운트(cond 79, derived 356, param 30 = 465) 기록 | `test_c04_derived_macros_recomputed_plain_arithmetic`(순수 산수·이분법 재계산 + `cond>=79`·핵심 11개 cond 원천 확인), `test_macro_binding_pin_and_negative_control` 0건 |
| **m13** | 체크리스트 "EVERY parameter appearing in a proposition has a finite-difference sign check"가 M1 때문에 거짓 | `AUDIT_CHECKLIST.md` 문구를 실제 검사 범위(P1–P5 항목별 명시)로 정정하고, M1의 `eps_tot_crit`·`NV_crit` 부호·0-도함수 검사를 `verify_theory.py`에 추가해 범위 자체도 보강 | `verify_theory` P2 82검사 0실패, `test_m1…` |
| **m14** | ZIP 접두 폴더 `2026-12- dp-budget-minority-protection-fairness`(공백·`-fairness`) | `src/build_package.py` `PREFIX="2026-12-dp-budget-minority-protection"`로 수정, ZIP 재빌드 | `test_m2_tab_p1_spent_budget_and_m14_zip_prefix`, `check_zip()` 0건 |

## 2. 정합 변조 미탐지 10종 보강 (§5)

| 변조 ID | 내용 | 보강한 층 | 음성 대조 |
|---|---|---|---|
| **C01** | P1 예시 매크로 `ε*`↔`n*` 오배선(정합) | `check_numbers.SENTENCE_MACRO_PINS` `p1 example wiring`: `$u=5$ gives $\varepsilon^{\star}=\DpPoneUFiveEpsStar$ and $n^{\star}=\DpPoneUFiveNStar$` 고유 리터럴 pin(매크로 이름 포함) | `test_c01_c28_sentence_macro_pins_and_mutation_controls`: 매크로 이름 맞바꿈 시 pin 실패 |
| **C28** | 초록 `ε_V*` 자리에 `DpEpsSafeV` 오배선(정합) | 같은 pin 목록의 초록 헤드라인 8구절(최적·소수·상한·인구·δ_max·δ_sw·q*·h_col) | 같은 테스트의 `abstract minority` 등 8개 변이 |
| **C04** | `derived()` 자기참조(`RedEq` 분모 `/R_eq`→`/H_tot` + 문서·PDF·ZIP) | `tests/pins/macro_bindings.json` 핵심 79개 cond 원천 전환 + `test_c04_derived_macros_recomputed_plain_arithmetic`: `DpRedEq`·`DpRedProp`·`DpRedPrio`·`DpGainEq`·`DpEpsTotCrit`·`DpEpsSafeV`·`DpEpsVStar`·`DpNVCrit`·`DpDMax`·`DpDSw`·`DpQStar`·`DpBiasWidth`·`DpHCol`·`DpQStarCol`을 결과 JSON 원시값에서 순수 산수·독립 이분법으로 재계산 | `RedEq≠GainEq` 확인, 매크로 pin·조건 필드 대조 실패 |
| **C05** | 세 문서 헤드라인 수치 `0.2174`↔`0.6522` 맞바꿈(정합) | `check_numbers.labeled_document_phrases`: README/README.ko/manuscript_kr의 P1–P5 행과 국문 헤드라인 목록을 라벨=값 쌍 리터럴로 고정(derived에서 생성), `check_documents` 통과 조건에 편입 | `test_c05_c15_c16_c17_document_phrase_negative_controls`: 세 문서 각각 값 맞바꿈 후 `labeled phrase missing` 실패 |
| **C09** | P1(b) `cap binds … ε_tot<ε*` → `>` | `SENTENCE_MACRO_PINS` `p1 cap binds` 고유 pin + 저장 플래그 `cap_binds == (ε*>ε_tot)` 전 18조건 대조 | `<`→`>` 변이 시 pin 실패 |
| **C15** | P2 기준점 "the floor is feasible"→"infeasible" | `SENTENCE_MACRO_PINS` `p2 floor feasible` pin + `p2_base feasible=1`, `p2_tau001 feasible=0`·`TauTinyFeasible=0` 의미 대조 | "feasible"→"infeasible" 변이 시 pin 실패 |
| **C16** | P2(c) "if and only if"→"if" | `SENTENCE_MACRO_PINS` `p2 if and only if`, `p2 floor iff` pin + `eq:p2crit` 수식 주장 유지 | "if and only if"→"if" 변이 시 pin 실패 |
| **C17** | 국문 결론 "작을 때만"→"클 때만" | 국문 문장 pin 6종(감사 문턱 방향·빈도 문턱 방향·과신 방향 + m6·m7·M4 구절)을 `labeled_document_phrases`·테스트에 고정 | 작을↔클, 넓어↔좁아, 이득↔손해 변이 시 pin 실패 |
| **C27** | part `meas` 변조 + `part_sha256` 재계산·재병합(정합) | `test_c27_part_replay_and_merged_part_consistency`: 5명제 대표 조건 1개씩 `experiments._run_condition` 재실행 결과 `meas` 전체 일치 + 104조건 전부 병합 JSON↔part 파일 `meas·theory·hyper` 일치. *한계*: 정적 게이트로는 잡을 수 없고(해시가 페이로드에서 재계산 가능), **재실행 바이트 대조**(`--force` 2회)와 이 재실행 테스트가 방어층 | 병합본만/part만 변조 시 불일치; 재실행 결과와 변조 payload 불일치 |
| **C29** | 수식 리터럴 변조 + pin 갱신 | `test_c29_example_literals_bound_to_conditions`: P5 예시 12구절의 리터럴(δ=0.05/0.25/0.45/0.70, κ=0.25, h=2/12, p=0.02, L=100, W=30, k=1, ℓ=5)을 각 조건 id·hyper 필드·출력 매크로·theory 필드와 묶어 대조; `tests/pins/math_literals.json`은 현행 main.tex 멀티셋(50종·266개)으로 갱신 | `δ=0.25`→`0.75` 변이 시 pin 소멸·대응 조건 없음 확인 |

참고(G08/C08 수준): 상태 문구·검증 기록 수치는 `test_status_block_is_sliced_and_pinned`·`test_status_sync_across_docs_and_index` 및 G2로 동기화했고, 1차 보고서 원문은 무수정이다.

## 3. 변경 파일·해시·재실행

- **코드(AST 변경 → 재실행 필요 여부)**: `src/theory.py`, `src/env_dp.py`, `src/env_audit.py`, `src/experiments.py`는 **변경 없음**.
  `code_sha256`(AST 정규화 번들)은 `819580618b6db167622365af29d35664ad072b7446cb5786a4c1f8499bbafa1c`
  그대로이며(파일별 theory `03f64168…`, env_dp `18eb7e24…`, env_audit `95e89437…`, experiments `c0b141df…`),
  `experiments.py --check` provenance 문제 0. 따라서 **`--force` 재실행·재병합은 불필요하여 생략**했다
  (실험 조건·시뮬레이션 로직·저장 데이터가 바뀌지 않았고, 병합 JSON·part 104개 파일 바이트 불변).
  `results/dp_results.json` SHA-256 `60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4`(불변).
- **이론 검증기**: `src/verify_theory.py` — M1 부호·0-도함수 검사 3건 + m5 `δ_sw(h_col)` 검사 3건 추가
  (verify_theory는 code_sha256 대상이 아님). 2회 실행 기록 동일 SHA-256
  `3159f7d1ef1c04d874e9e323ce5c199bee192f8f8a1e454675dba41fcd51f490` (312검사 = 정의상 항등식 15 + 독립 경로 297, 실패 0, 최대 잔차 2.512788e-07; 그룹 P1 53/5/48, P2 82/4/78, P3 56/2/54, P4 30/2/28, P5 91/2/89).
- **표·매크로·수식 주장**: `src/build_tables.py`(매크로 465 = 기존 462 + `DpNCapViolProp`·`DpNCapViolPrio`·`DpNPropBeats`; `DevRelP*`; P1 표 `ε_o`; P4 표 비상한 열·`*`; sim 표 상대 열), `src/formula_claims.py`(`eq:p3env` 추가 → 25개), `paper/macros.tex`(465), `paper/tables/*.tex`(9개), `paper/main.tex`(M1·M3·M4·m3·m4·m5·m8·m10·m11 문장 + R2-N1 그룹·괄호), `paper/main.pdf`(18쪽, Tectonic 경고·Overfull·Underfull·미정의 참조 0; R2-N1 수정으로 17→18쪽).
- **수치 감사기·패키지**: `src/check_numbers.py`(`labeled_document_phrases`, `SENTENCE_MACRO_PINS` 14개, sentence pin 보고·판정 편입), `src/build_package.py`(`PREFIX` 정정).
- **문서**: `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`, `author_checks.md`, `knowledge/RESEARCH_INDEX.json`(S27), `knowledge/LESSONS_LEARNED.md`(L-185–L-194). `independent_verification_report.md` 무수정. `TH-Lab/docs/` 무수정. 커밋·푸시 없음.
- **신규 파일**: `audit_response.md`. (테스트 pin은 기존 `tests/pins/macro_bindings.json`·`math_literals.json` 갱신.)
- **패키지**: `dp_budget_package.zip` 재빌드(접두 폴더 `2026-12-dp-budget-minority-protection/`, 152개 엔트리, 정렬, `testzip()` None, 폴더 파일과 전 엔트리 바이트 동일; `audit_response.md` 포함, `independent_verification_report.md` 제외).

## 4. 전 게이트 실측 (수정 후)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위·회귀 테스트 | `python3 -m pytest -q tests` | **74 passed** (Round 1 수정 단계 68 + R2-N1–R2-N6 신규 6; 이 표의 나머지 행은 Round 1 수정 단계 실측이고, 마감 후 실측은 §7 표) |
| 이론 검증기 2회 | `python3 src/verify_theory.py` | PASS, 312 checks(15 identities + 297 independent), 0 failures, worst residual 2.512788e-07; 2회 SHA-256 `3159f7d1…f490` 동일 |
| 실험 재실행 | `python3 src/experiments.py --check` | provenance 문제 0, AST `code_sha256` 불변 → `--force` 불필요(병합 JSON `60c42003…` 불변) |
| 서지 live | `python3 src/verify_bib.py` | PASS 27/27 (arXiv 19, DOI 8), 27 cited, 0 errors, `checked` 날짜 없음; `main_tex_sha256` 갱신 |
| LaTeX | `tectonic -X compile main.tex` | 18쪽(R2-N1 수정 후), 경고·Overfull·Underfull·미정의 참조 0, PDF 텍스트 `??`·`(?)`·`[?]` 0 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 465/주장 465, 미해결 0, 값 불일치 0, 미사용 0, PDF 누락 0, 산문 불일치 0, 수식 주장 25/25, 표 9/9, 그림 4/4, 재생성 불일치 0, provenance 0, ZIP 바이트 동일 0, G1–G4 0, PDF 18쪽; 의미 pin: 수식 리터럴 50종(266회) 0건, 매크로 배선 465(cond 79/derived 356/param 30) 0건, 문서 수치·라벨 구문 0건, 문장 pin 14 0건 |
| 패키지 ZIP | `python3 src/build_package.py` + 게이트 재개방 | 152개 엔트리, 단일 접두 폴더, `testzip()` None, 전 엔트리 바이트 동일 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** (개인정보 0건) |
| 그림 육안 확인 | `fig1_budget.png`, `fig2_equity.png`, `fig4_audit.png` | fig1(a) `n_max` 마커 곡선 위(454, 3.995)·`n*` 별도 표시; fig2(a) 주석 "slope jumps"·범례 `upper right` 비충돌; fig4(b) 캡션과 패널 일치 |

## 5. 공통 교훈 (LESSONS_LEARNED.md)

일회성 항목(typo·개별 수치)은 제외하고 재사용 가능한 10건을 추가했다:
**L-185** 비교정태 문장은 공식 인수 목록 전체의 부호·0-도함수로 검사,
**L-186** 그림 마커 좌표를 헬퍼로 내보내 폐쇄해와 pin,
**L-187** 증명의 동치 주장은 버린 항 포함·반례 증인으로 검증,
**L-188** 제약 무시 비교대상은 비상한 참조 규칙으로 라벨·위반 수·역전 조건 pin,
**L-189** 레짐 의존 표 열은 레짐 객체(`ε_o`) + 혼합 스케일 편차 표엔 상대 열,
**L-190** PDF 값 검사는 매크로 맞바꿈을 못 봄 → 문장 내 매크로 이름 pin·문서 라벨=값 구문 pin,
**L-191** 수식 리터럴 멀티셋은 갱신 가능 → 예시 리터럴을 조건 id·필드에 결속,
**L-192** 재계산 가능한 해시는 데이터 변조 방어 아님 → 명제별 재실행 대조·병합↔part 일치,
**L-193** pin 출처 커버리지 정확히 카운트하고 핵심 매크로를 cond 원천으로,
**L-194** "feasible/if and only if/binds" 조건어는 저장 플래그로 검증·캡션은 실제 그림과 일치.
Round 2 마감에서 공통 적용 교훈 6건(**L-195–L-200**: LaTeX 미닫힘 그룹·괄호와 렌더 본문 크기 검사, 범례 상자 실측 비겹침,
표 전 행 JSON 재계산·행 다이제스트 pin, 캡션 한정구·행별 별표 전수 대조, P1–P4 예시 리터럴 결속,
문서 인용 쪽수 실측 동기화)을 추가했다.

## 6. 남은 한계 (Round 2 마감 후)

- **마감본 3차 재감사 미수행**: Round 2 재감사(8.7/10·공개 가능, `independent_verification_report.md`
  Round 2 섹션)는 R2-N1–R2-N6 마감 이전 개정본을 대상으로 했다. 마감본은 규칙 5에 따라 별도
  독립검증 에이전트의 3차 재감사가 필요하다. 저자 측이 자가 재감사하지 않았다.
- **R2-N7(잔여 한계, 결함 아님)**: `test_c27_part_replay_and_merged_part_consistency`의 재실행 대조는
  P1–P5 각 첫 조건 1개씩(5/104)만 표본이다. 비표본 part를 변조하고 `part_sha256`을 재계산·재병합하면
  정적 게이트로는 잡지 못한다(변조 N1). 방어는 전체 `--force` 2회 바이트 대조(104/104 동일 실측)와
  이 재실행 테스트다. 표본 확대는 선택 사항으로 남긴다. 이 잔여 한계는 결함이 아니라 설계상 한계로
  문서화한다.
- 1차 및 2차 보고서의 한계(합성 CPU 시뮬레이션만 수행, 모형 가정의 타당성·외적 타당성 미검증, 예시
  매개변수, 변조 시험의 비망라성, 인간 동료심사·실제 의료·인구 데이터·LLM 실험·사람 대상 실험 미수행)는
  그대로 남는다.
- C27형(페이로드+해시 재계산) 변조는 정적 게이트로 원리상 잡을 수 없다. 방어는 명제별 재실행
  테스트와 전체 `--force` 바이트 대조이며, 마감 단계에서는 실험 데이터가 불변임을 `--check`와
  code_sha256 불변으로 확인했다(마감 수정은 조판·그림·테스트·문서만 변경).
- M4의 상한-투영 비례 벤치마크(상한 도달 등급 고정 후 잔여 비례 배분)는 추가하지 않았다. 기존 두
  비상한 규칙을 비실행 참조 규칙으로 명시·정량화하는 방향으로 해소했으며, 이 선택은 §1 M4에 기록했다.
- 수식 리터럴 멀티셋 pin은 `main.tex`만 대상으로 하며(표는 생성 재현 게이트 담당), 예시 리터럴
  조건 결속 테스트는 P5 12구절 + P1–P4 48구절(전 명제)로 확대됐다(§7 R2-N6). 나머지 수식
  리터럴은 멀티셋 pin과 매크로 claim이 담당한다.

## 7. Round 2 마감 — R2-N1–R2-N6 (2026-12-24)

Round 2 독립 재감사(`independent_verification_report.md` Round 2 섹션, 원문 무수정)는 이전 개정본을
**8.7/10 · 공개 가능(치명 0 · 중대 0 · 경미 6건 R2-N1–R2-N6 · 잔여 한계 R2-N7)**으로 판정하고 Tectonic
17쪽 축소 조판(R2-N1)의 공개 전 수정을 강하게 권고했다. 이 마감 개정에서 경미 6건을 모두 닫고
R2-N7은 한계로 문서화했다. 원고의 사실·수치·재현성은 변경하지 않았고, 실험 코드(AST `code_sha256`
`81958061…afa1c`)·병합 JSON(`60c42003…8af4`)은 불변이다.

| # | 결함 | 수정 내용 | 재검증 근거(테스트 포함) |
|---|---|---|---|
| **R2-N1** | `main.tex` 803–806행의 닫히지 않은 `{\small` 그룹과 `(` 누락으로 12–17쪽 본문이 8.97pt로 축소 조판, 괄호 누락 인쇄 | `{\small\texttt{\DpResShaFull}}`로 그룹을 닫고 `the provenance check reports no problem).`로 괄호를 닫음. Tectonic 재컴파일 | PDF **18쪽**(17→18), 경고·Overfull·Underfull·미정의 참조 0, 12·17·18쪽 본문 주 크기 9.96pt 복귀, 12쪽 문장에 닫는 괄호 인쇄 확인. `test_r2n1_latex_group_and_paren_closed_with_18_pages`(문장 pin·중괄호 균형·쪽수·spans 크기), `AUDIT_CHECKLIST.md`·`author_checks.md`·`audit_response.md` 쪽수 인용 18쪽으로 갱신 |
| **R2-N2** | 그림 2(a) 범례가 minority 파랑·빨강 곡선과 겹침(m9 부분 해소) + `audit_response.md` m9 "비충돌" 과대서술 | `make_figures.py`의 fig2(a)를 `fig2_panel_a()`로 분리하고 범례를 `loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2`로 그래프 **바깥 하단**에 배치. `fig2_legend_clearance()` 추가. m9 행에 과대서술 정정 주석 | `test_r2n2_fig2_legend_outside_axes_no_overlap`: 렌더 범례 상자 vs 곡선 점 **0개**, 범례 상자 축 밖(아래) 확인; 재생성 PNG(`figures/`·`paper/figures/`) 육안 확인(곡선·주석·범례 비겹침) |
| **R2-N3** | 5개 생성 표의 비기준 행 셀이 어떤 게이트에도 미고정(변조 N7–N11 미탐지) | `test_r2n3_five_tables_every_row_cell_recomputed_and_pinned`: 5개 표 **전 104행**(P1 18·P2 22·P3 22·P4 17·P5 25)의 모든 셀을 `dp_results.json`에서 시험 코드가 직접 재계산해 표 문장과 완전 일치 확인, 표별 행 다이제스트 pin(`tests/pins/table_rows.json`) | 음성 대조 5종: `rho0002` n_max 2274→2275(N7), `N50000` ε_V* 3.8860→3.8960(N8), `a1_14` C_pop 34.7969→34.6969(N9), `B30` R_wf 4373.29→4374.29(N10), `p002` δ_sw 0.1020→0.1030(N11) 모두 불일치로 탐지 |
| **R2-N4** | `tab_p4_waterfill` 캡션의 핵심 한정 문장이 pin 밖(N5 미탐지) | `test_r2n4_p4_caption_limiting_sentence_pinned`: `which ignore the per-class ceilings and are not feasible allocations` 고유 pin(1회), 카운트 문구·참조 규칙 라벨 pin | 음성 대조: `which account for the per-class ceilings and are feasible allocations` 변이 시 pin 소멸 |
| **R2-N5** | P4 표 행별 `$^\ast$` 표시가 base·nocap 행만 고정(N6 미탐지) | `test_r2n5_p4_star_marks_all_17_rows`: 17개 P4 조건 전 행에서 비례·위험우선 별표 집합을 JSON 위반 집합과 대조(전건 17×2), 별표 제거 값도 재계산 대조 | 음성 대조: B30 `4195.63$^\ast$` 별표 제거 변이 탐지 |
| **R2-N6** | P1–P4 예시 리터럴이 조건에 미결속(C29 잔여, `δ=10^{-2}`→`10^{-1}` 미탐지) | `test_r2n6_p1_p4_example_literals_bound_to_conditions`: P1 11·P2 13·P3 17·P4 7 = **48구절**을 `(조건 id, hyper 필드, 리터럴 값, 매크로, theory 필드, 포맷)`에 결속(문구 1회 확인·hyper 값 일치·매크로=포맷(theory 값)) | 음성 대조(C29): `$\delta=10^{-2}$ gives $\DpPoneDelBigNMax$ with tail $\DpPoneDelBigTail$`의 `10^{-2}`→`10^{-1}` 변이 시 pin 소멸, P1에 δ=0.1 조건 없음 확인 |

**R2-N7**은 결함이 아니라 잔여 한계로 문서화했다(§6).

### 7.1 마감 후 전 게이트 실측

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위·회귀 테스트 | `python3 -m pytest -q tests` | **74 passed** (Round 1 수정 68 + R2-N1–R2-N6 6) |
| 이론 검증기 | `python3 src/verify_theory.py` | PASS, 312검사(15 항등식 + 297 독립), 실패 0, 기록 SHA-256 `3159f7d1…f490` 불변 |
| 실험·provenance | `python3 src/experiments.py --check` | provenance 0, `code_sha256` `81958061…afa1c`·병합 JSON `60c42003…8af4` 불변(재실행 불필요) |
| 표·그림 재생성 | `python3 src/build_tables.py` → `python3 src/make_figures.py` | 매크로 465개·표 9개, `DpNTests` 68→74(새 테스트 6개), 그림 4개 재생성(`fig2_equity.png`만 변경·`figures/`↔`paper/figures/` 바이트 동일) |
| 서지 live | `python3 src/verify_bib.py` | PASS 27/27 (arXiv 19, DOI 8), 27 cited, errors 0 |
| LaTeX | `tectonic -X compile main.tex` | **18쪽**, 경고·Overfull·Underfull·미정의 참조 0, `??`·`(?)`·`[?]` 0, 본문 9.96pt |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 465/주장 465, 수식 주장 25/25, 표 9/9, 그림 4/4, PDF 18쪽, 의미 pin 0건(수식 리터럴 50종·266회, 매크로 배선 465, 문서 수치·라벨 구문, 문장 pin 14) |
| 패키지 ZIP | `python3 src/build_package.py` + 재빌드 비교 | **153 엔트리**(R2-N3 pin 파일 `tests/pins/table_rows.json` 추가로 152→153), 단일 접두 폴더, `testzip()` None, 전 엔트리 바이트 동일, 결정적 재빌드 SHA-256 동일 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** (오류 0·경고 0, 개인정보 0건) |
| 공개 사이트 | `platform/publish_study.py --id S27` → `docs/validate_site.py --strict` → 루트 `pytest` | 27번째 연구 게시, `validate_site --strict` 0오류·0경고, 루트 테스트 전건 통과 |

*이 §7은 Round 1 보고서와 `independent_verification_report.md` 원문을 수정하지 않은 채 추가한 저자 측 마감 기록이다.*
