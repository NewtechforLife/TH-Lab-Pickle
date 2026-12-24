# Round 1 독립검증 대응표 — Study 28 (S28, 2026-12-global-amr-intervention-empirical)

- **기준 보고서**: `independent_verification_report.md` (2026-12-24, 별도 독립검증 에이전트; **원문 무수정**)
- **대응일**: 2026-12-24 (KST)
- **Round 1 판정**: 7.0/10, 조건부 보류 — 중대 4건(M1–M4), 경미 14건(m1–m14), 정합 변조 미탐지 3종(A02·A03·A05)
- **이 문서의 조치**: 결함 18건 전수 수정 + 미탐지 3종 게이트/테스트 보강 + 전체 재빌드 + 전 게이트 재검증. **Round 2 재감사는 별도 독립 에이전트가 수행 예정**(자가검증 없음). → 2026-12-24 Round 2 완료: **8.6/10, 공개 가능**(Round 2 보고는 `independent_verification_report.md` 하단, 무수정 보존). 이 문서에는 Round 2 대응·마감을 **§6**으로 append했다.
- 이 문서는 패키지 ZIP에서 설계상 제외(`build_package.py`의 `EXCLUDE_NAME`)된다.

## 0. 요약 (전후)

| 항목 | Round 1 (수정 전) | 수정 후 (실측) |
|---|---|---|
| 중대 결함 | 4 (M1–M4) | 4건 모두 수정·테스트 고정 |
| 경미 결함 | 14 (m1–m14) | 14건 모두 수정 |
| 변조 미탐지 | 3 (A02, A03, A05) | 3종 모두 탐지되도록 보강 |
| 단위 테스트 | 64 passed | **74 passed** |
| 수치 감사 | PASS (0 mismatches, 521 macros) | **PASS (0 mismatches, 534 macros)** |
| 국문 요약 수치 대조 | 없음(상단 토큰 12개만) | 소수 토큰 전수 pool 게이트 + §4.7/§4.4 문장 결속 테스트 |
| 인과 어휘 린트 | 없음 | `check_causal_language()` (main.tex·manuscript_kr.md, 부정문 예외) |
| `analysis_results.json` SHA-256 | `e2b88a5c…94b1` | **`e2b88a5c…94b1` 불변** (분석 재실행·원자료 무변경) |
| 그림 | fig1 x축 128, fig3 절단, fig2/4 여유 없음 | fig1 xlim 110(눈금 0–100), fig3 전 관측점 표시, fig2/4 여유 확보, fig5 라벨 정리 |
| PDF | 18쪽, 10 pt | **18쪽, 경고 0, 주 폰트 10.0 pt** (9 pt 미만 지배 쪽 0, 최소 8.0 pt) |
| 패키지 ZIP | 83 entries | **83 entries, 폴더와 83/83 바이트 동일** |

---

## 1. 중대 결함 (M1–M4)

| ID | 조치 | 근거·검증 |
|---|---|---|
| **M1** | `manuscript_kr.md` §4.7의 스플라인 시나리오 4개(12개 숫자)를 저장 결과·영문 표 12 실측치로 정정: WASH→중위 E. coli `+3.67 [-8.76, 16.11]`(구 +3.73 [-8.67, 16.14]), DTP3→중위 `+6.46 [-0.96, 13.89]`(구 +6.15 [-1.54, 13.84]), DTP3→75백분위 `+10.55 [2.82, 18.28]`(구 +10.16 [2.34, 17.98]), AWaRe Access→중위 `-4.08 [-10.49, 2.33]`(구 -5.05 [-11.48, 1.38]). | ① `check_numbers.py`에 **P4 국문 소수 토큰 게이트** `check_manuscript_kr_numbers()` 신설: `manuscript_kr.md`의 모든 소수 토큰이 `analysis_results.json`·`literature_values.json`의 수치 잎(1–3자리, 1e-6·1e-9 스케일 포함) 또는 매크로 값 pool에 있어야 함(수정 전 5개 토큰 탐지, 수정 후 0). ② `tests/test_semantic_pins.py::test_korean_summary_decimal_gate_and_scenario_bindings`가 §4.7의 17개 시나리오 기록을 `estimate [lo, hi]` 문자열로 정확 결속하고, 구 값 재주입 음성 대조(`+3.73 [-8.67, 16.14]`)가 실패함을 확인. ③ `test_korean_summary_sensitivity_and_panel_bindings`가 §4.4·§4.6 수치 결속. |
| **M2** | `paper/main.tex` MRSA 민감도 문단 재작성: 나열한 11개 중 **6개만 95% CI가 0을 벗어남**(음의 방향 4: 식수+지역FE `-9.34 [-17.25, -1.43]`, DTP3 저·하위중간 `-9.10 [-16.20, -2.01]`, Access 인구가중 `-4.74 [-8.27, -1.21]`, Access 상위중간·고 `-7.23 [-12.06, -2.40]`; 양의 방향 2: DTP3 상위중간·고 `+7.30 [2.14, 12.46]`, Access 저·하위중간 `+21.80 [7.81, 35.79]`)과 **나머지 5개 0 포함**(WASH 지역FE `-8.55 [-18.38, 1.28]`, 저·하위중간 `-9.20 [-21.97, 3.57]`, 상위중간·고 `+5.54 [-2.02, 13.10]`, 소비 건강지출제외 `4.58 [-1.81, 10.97]`, Access 지역FE `-3.28 [-9.81, 3.25]`)을 정확히 구분. “mostly in directions that do not support a protective role of WASH” 삭제, “low-income/upper-income” 라벨을 표 8과 일치하게 “low and lower-middle / upper-middle and high”로 정정. | `tests/test_semantic_pins.py::test_m2_mrsa_sensitivity_classification_from_confidence_intervals`: 저장 CI에서 11/6/5 분할과 방향(음 4·양 2)을 재계산, 문구 “six”·“four”·“two”·“five”를 `pin_literal_with_negative_control`로 고정, CI 한 개를 0 포함으로 바꾸는 변조 음성 대조. |
| **M3** | `src/make_figures.py`에 `fig3_ylim(nl)` 추가: y한계를 **CI 띠 ∪ 관측점**의 합집합으로 계산. 패널별 한계 (a),(b) `-2.53..101.18`, (c),(d) `-5.00..104.97` — 잘린 관측점 **59/51/36/40 → 0/0/0/0**, 눈금 0–100. rug는 축 하단 내부에 배치. `figures/fig3_nonlinear.png`·`paper/figures/fig3_nonlinear.png` 재생성·육안 확인(고내성 국가 점 모두 표시). | `test_fig3_limits_include_every_observed_country_and_figure_axis_fixes`: 4개 패널 전 관측점이 축 안에 있음(0 잘림), 음성 대조로 띠만 사용한 구 한계가 ≥30개를 자름을 확인. |
| **M4** | `main.tex`·`manuscript_kr.md` 문장 정정: E. coli 손씻기는 양의 부호 유지(`+3.39`→`+5.72 [0.12, 11.32]`, 완전사례 N=57→지시변수 N=100), 3요소 WASH 복합은 두 결과 모두 부호 유지(E. coli `+1.34`→`+4.29 [-1.45, 10.03]`, MRSA `-7.18`→`-1.76 [-11.14, 7.61]`), **MRSA 손씻기는 완전사례 `-3.43`(음)에서 지시변수 `+0.89 [-8.15, 9.92]`(양)로 부호 반전**(두 구간 모두 0 포함)임을 명시. “recovers the complete-case signs for handwashing” 문구 삭제. | `test_m4_missing_indicator_sign_claim_matches_stored_estimates`(문구 pin + 부호 일치/반전 단언 + 구 문구 부재 단언), `tests/test_analysis.py::test_stored_direction_pins`의 MRSA 반전·3요소 부호 유지 단언. |

---

## 2. 경미 결함 (m1–m14)

| ID | 조치 | 검증 |
|---|---|---|
| **m1** | `fig1` 오른쪽 패널 `ax2.set_xlim(0, 110)`, 눈금 `np.arange(0, 101, 20)`(100% 초과 눈금 제거). 값 라벨(최대 89% (n=3))이 축 안에 들어옴을 육안 확인. | test가 소스의 `ax2.set_xlim(0, 110)` 확인; PNG 육안. |
| **m2** | `fig1` 왼쪽 x라벨 `2016--2024` → 엔대시 `2016–2024`(U+2013). | test가 소스에 `2016--2024` 부재·엔대시 존재 확인; PNG 육안. |
| **m3** | `fig2` `xlim(-19, 15)` → `(-22, 15)` — MRSA “WASH (3 components)” 조정 CI 하한 `-18.87`이 왼쪽 축에 닿지 않음. | test가 소스 `ax.set_xlim(-22, 15)` 확인; PNG 육안. |
| **m4** | `fig4` `xlim(-40, 30)` → `(-40, 35)` — MRSA “WASH → 75th pct” 스플라인 CI 상한 `29.85`가 경계에서 떨어짐. | test가 소스 `ax.set_xlim(-40, 35)` 확인; PNG 육안. |
| **m5** | `build_tables.py` 표 12 행 종결자 `\\\\`(4개)→`\\`(2개). 재생성 후 `tab_scenarios.tex`의 모든 행이 정확히 2개 백슬래시로 끝나 빈 줄 제거. | `tests/test_tables.py::test_scenario_table_rows_have_single_row_break`(15개 행 종결자 길이 2 검사). |
| **m6** | 표 1: WDI 행 `217 (6,650 each)` → `217 analysed (6,650 raw rows each)`, OWID 행 `197 / 186` → `197 / 186 (197 incl. Kosovo)`, 표 각주에 “6,650 records per indicator (266 economies incl. aggregates, 25 years)… OWID enrolment 197 rows incl. Kosovo (OWID_KOS)” 추가. | `test_vif_missingness_sources_tables`에 두 셀 단언 추가; PDF 컴파일 경고 0. |
| **m7** | `main.tex` 두 곳 정정: 방법론에 WASH 매듭 3개(`\AmNlEcWashKnotTen`=50.9, `\AmNlEcWashKnot`=95.7, `\AmNlEcWashKnotNinety`=99.9)와 상위 두 사분위 폭(`\AmNlEcWashQThreeWidth`=3.6, `\AmNlEcWashQFourWidth`=0.7 pp) 명시, “far apart in the upper tail” 삭제·“upper WASH knots sit close together”로 교체. 매크로 5개 신설(`build_tables.py`), 수치 대조 테스트. | `test_knot_width_and_lag_macros_match_data`가 `results`·CSV에서 독립 재계산해 매크로와 일치 확인. |
| **m8** | 방법론·국문 §5에 최대 시차 명시: GDP 11년(1개국), WASH 구성요소 8년(식수 1개국·위생 3개국·손씻기 7개국 >2년), 보건지출 3년, 소비·AWaRe 4년, 최대 시차 제한 없음. 매크로 7개 신설(`\AmLagMaxGdp`, `\AmLagMaxWash`, `\AmLagWatGtTwo`, `\AmLagSanGtTwo`, `\AmLagHwGtTwo`, `\AmLagMaxHealth`, `\AmLagMaxAmc`). | `test_knot_width_and_lag_macros_match_data`가 `cross_section.csv`에서 시차를 독립 재계산. |
| **m9** | `stats_utils.studentized_residuals` 독스트링 “Deleted (externally) studentised” → “Internally studentised residuals r / sqrt(sigma^2 (1 - h))”. | `tests/test_stats.py` 74 passed; docstring grep. |
| **m10** | `manuscript_kr.md` §4.1 고소득군 괄호 해석 앞에 `[해석]` 라벨 추가. | 국문 문서 육안·수치 게이트. |
| **m11** | `check_numbers.normalize`가 `$<$`→`<`, `$>$`→`>`로 정규화(매크로 `pv`의 `$<$0.001`과 PDF 텍스트 `<0.001` 매칭). | 전체 매크로 PDF 대조 0 누락; 기존 521→534 매크로 전수 통과. |
| **m12** | `main.tex`: “Only the upper-income stratum…” → “Among the seven adjusted sensitivity specifications, only the upper-middle and high-income stratum has an interval excluding zero, and it is positive; the unadjusted bivariate row in the same table is negative and also excludes zero.” 국문 §4.4도 같은 한정 추가. | PDF 대조·국문 토큰 게이트 통과. |
| **m13** | 상태 문구 동기화: `README.md`·`README.ko.md`(Round 1 완료·Round 2 대기, 74 tests/534 macros), `manuscript_kr.md` 상단 상태 블록, `AUDIT_CHECKLIST.md`(Round 1 완료·수정 완료·Round 2 PENDING), `knowledge/RESEARCH_INDEX.json`(status_note·method·key_numbers·validation.measured/not_run). `independent_verification_report.md` 원문은 무수정. | `check_numbers` G2(국문 상단 상태 수치 vs RESEARCH_INDEX) 0건; `platform/audit_repo.py` 상태 문구·논문 상태 검사 통과. |
| **m14** | `analysis.py:291` 죽은 코드 `q[1] if False else q[4]` → `q[4]`. `make_figures.py` fig5 루프 내부 import를 모듈 최상위로 이동. fig5(b) DEU 라벨(`-7,-12 pt`)·ZWE 라벨(`-22,+10 pt`) 재배치로 마커·적합선 겹침 해소(패널 a는 유지). | `fig5_consumption.png` 확대 육안 확인(라벨·선 비겹침); 74 tests·재생성 바이트 동일. |

---

## 3. 정합 변조 미탐지 3종 (A02·A03·A05)

| ID | 보강 내용 | 부정 통제·실행 증거 |
|---|---|---|
| **A02** 비고정 산문 방향 반전 | `tests/test_semantic_pins.py`에 방향 어구 pin 5개 추가: Abstract “the unadjusted scenario is large and negative”(negative↔positive), “the adjusted WASH scenario is near zero”, “largely disappears once income, health spending, urbanisation and population are controlled”, §4.5 “negative in the lowest quartile”, “turns positive thereafter”. `test_a02_direction_phrases_agree_with_stored_estimates`가 각 어구를 저장 추정치의 부호·CI와 대조(유의성·부호 불일치 시 실패)하고 반전 변조를 거부. | `pin_literal_with_negative_control`의 단어 교체 음성 대조 내장(교체 후 어구가 1회도 없으면 실패). |
| **A03** 인과 과장 어휘 | `check_numbers.py`에 `check_causal_language()` 신설: `main.tex`·`manuscript_kr.md`에서 “causes an increase/decrease”, “causes resistance”, “leads to a/lower…”, “reduces (by X) (causally) resistance”, “causally reduces”, “causal effect(s)”, “effect(s) of WASH/water/… on resistance”, “lowers/decreases resistance”, “will lower resistance” 및 국문 대응 어휘를 탐지. 같은 문장에 부정어(`not`, `cannot`, `no`, `never`, `아님`, `않`, `주장` 등)가 있으면 허용. `check_numbers` PASS 조건과 `mismatch_count`에 포함. | `test_causal_language_lint_blocks_overclaim_and_allows_negation`: “causes an increase…” 탐지, “cannot claim … causes an increase…” 허용, 국문 “내성이 줄어든다” 탐지·“내성이 준다는 주장은 … 확인되지 않았다” 허용. 현재 문서 0건. |
| **A05** 힌지 매듭 중위수 | `tests/test_analysis.py::test_hinge_knot_is_sample_median_and_slopes_recomputed`: 4개 결과×예측 조합에서 `hinge.knot == round(np.quantile(x, 0.50), 2)`(CSV에서 독립 재계산), 75백분위와는 >0.5 차이(음성 대조), 힌지 기울기 below/above를 손 OLS(HC1)로 재계산해 0.02 이내 일치. | 75백분위 매듭(q[3]) 변조 시 첫 단언이 실패함을 음성 대조로 확인. |

---

## 4. 재빌드 및 전 게이트 실측치 (수정 후)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 분석 재실행 | `python3 src/analysis.py` | `results/analysis_results.json` SHA-256 **`e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1`** (불변, 258,529 B) |
| 표·매크로 재생성 | `python3 src/build_tables.py` | macros **534**, tables **12**; `results/macro_claims.json` SHA-256 `54388b0e…e2db` |
| 그림 재생성 | `python3 src/make_figures.py` | 5개 PNG 재생성, `figures/`↔`paper/figures/` 바이트 동일. fig1 `19f67da0…b003`, fig2 `73dbf107…0d3e`, fig3 `be3a2c18…3100`, fig4 `f1d59781…4893`, fig5 `193c6d9b…66f7` |
| LaTeX | `tectonic -X compile main.tex` | **18쪽, 경고 0**(Fontconfig 환경 메시지 제외), 주 폰트 10.0 pt(37,773자), 9 pt 미만 지배 쪽 0, 최소 라인 8.0 pt. `paper/main.pdf` SHA-256 `3ff9daac…dca7` |
| 문헌 live | `python3 src/verify_bib.py` | **PASS 20/20**(DOI 20, 협력저자 2), cited 20, errors 0; `results/bib_verification.json` SHA-256 `88b4d3f8…703b`(main.tex 해시 갱신 포함) |
| 단위 테스트 | `python3 -m pytest -q tests` | **74 passed** (6.27 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)**: 재생성 불일치 0, 미해결 주장 0, 값 불일치 0, 미사용 매크로 0, PDF 누락 매크로 0, 산문 숫자 불일치 0, 의미 pin 0, **국문 소수 토큰 0**, **인과 어휘 0**, ZIP 불일치 0, 정적 게이트 G1–G4 0, 표·그림 커버리지 누락 0. PDF 18쪽(기대 18), 주 폰트 10.0 pt |
| 패키지 ZIP | `python3 src/build_package.py` | `amr_empirical_package.zip` **83 entries**, 2,425,905 B, SHA-256 `379fe359…b958`, 폴더와 83/83 바이트 동일, `testzip()` None, `independent_verification_report.md`·`audit_response.md`·캐시 미포함 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | (실행 결과는 아래 “실행 기록” 참조) |

### 실행 기록
- `analysis_results.json` SHA-256 유지 확인: 수정 전후 모두 `e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1`. 분석 로직·원자료(`data/raw/` 26파일)는 수정하지 않았고(`--force` 재실행 불필요), 죽은 코드 제거(`analysis.py:291`)는 계산 결과를 바꾸지 않음(재실행 바이트 동일).
- `platform/audit_repo.py --skip-tests`: **AUDIT PASS** (오류 0·경고 0; `docs/` 무수정, `git commit`/`push` 없음).

## 5. 산출물 경로

- 원고 PDF: `TH-Lab/studies/2026-12-global-amr-intervention-empirical/paper/main.pdf`
- 국문 요약: `TH-Lab/studies/2026-12-global-amr-intervention-empirical/manuscript_kr.md`
- 대응표: `TH-Lab/studies/2026-12-global-amr-intervention-empirical/audit_response.md` (이 문서)
- 패키지: `TH-Lab/studies/2026-12-global-amr-intervention-empirical/amr_empirical_package.zip`
- 재생성 그림: `figures/fig1_surveillance_gap.png`, `figures/fig2_associations.png`, `figures/fig3_nonlinear.png` (및 `fig4`, `fig5`, `paper/figures/` 동일 사본)

---

## 6. Round 2 독립 재감사 결과 및 마감 — R2-N1–R2-N5 (2026-12-24)

- **Round 2 판정**: 8.6/10, **공개 가능** — 치명 0·중대 0, 기존 18건(중대 4·경미 14) 전건 해소, 신규 경미 5건(R2-N1–R2-N5), 정합 변조 탐지 8/12(원시 1/1 포함 9/13). 재감사자는 수정에 관여하지 않은 별도 독립검증 에이전트(격리 사본). Round 2 보고 원문은 `independent_verification_report.md` 하단에 그대로 보존(무수정, SHA-256 `b96190c8e89c0a47dc784b0c426da695426f35cb55116b451f0657de6cd1f29f`).
- **조치**: R2-N1–R2-N5를 아래와 같이 마감하고, 문헌·수치·재현성 게이트를 전부 재통과시킨 후 Study 28로 사이트에 게시했다.

| ID | 조치 | 검증·부정 통제 |
|---|---|---|
| **R2-N1** Fig. 3 범례 문구 | `src/make_figures.py`의 범례 라벨을 `Observed countries (rug on top)` → `Observed countries (rug at axis bottom)`으로 수정(rug는 `y_lo+0.02–0.05 span`, 축 하단 내부에 그려짐). `figures/fig3_nonlinear.png`·`paper/figures/fig3_nonlinear.png` 재생성(양쪽 바이트 동일, SHA-256 `ab6ec3852be65e4634464250baf61151a8aa83080dc52be78eb351e8b88a9bf4`), 다른 그림 4개는 바이트 불변. PNG 육안 확인: 범례 문구와 하단 rug 눈금 일치. `test_fig3_limits_include_every_observed_country_and_figure_axis_fixes`가 소스에 `rug on top` 부재·새 문구 존재를 단언. |
| **R2-N2** 국문 §4.4 부호 반전 서술 pin | `tests/test_semantic_pins.py::test_r2n2_korean_sign_reversal_sentence_pinned`: 저장 레코드에서 `완전사례 -3.43(음)에서 +0.89 [-8.15, 9.92](양)로 부호가 뒤집혔고 두 구간 모두 0을 포함한다` 토큰을 조립해 `manuscript_kr.md`에 1회 등장 확인, `pin_literal_with_negative_control`로 `뒤집혔`→`유지됐` 치환 음성 대조. `3요소 WASH도 두 결과 모두 완전사례 부호를 유지했다`도 pin(`유지했다`→`뒤집혔다`). T07 변조(‘부호가 유지됐고’)는 결속 토큰이 사라져 거부됨을 단언. |
| **R2-N3** 국문 §4.2·§4.3·§4.5 인쇄 수치 문장 결속 | `tests/test_semantic_pins.py::_kr_section_binding_problems`가 ① §4.2 기술통계 3구절(결과·예측변수·중위값) ② §4.3 대장균 10쌍·MRSA 6쌍(단변량 → 통제 후, CI 유무·n 표기·공백 변형 포함)과 통합 결과 문단 ③ §4.5 사분위 기울기·경계·매듭/힌지 기울기 4구절을 `results/analysis_results.json`에서 그대로 재조립해 평탄화 본문에 정확 일치를 요구. `test_r2n3_korean_sections_bound_to_stored_records`가 현재 본문 0건과 함께 T08 동값 교체(`+9.08`→`+9.86`), §4.3 동값 교체(`+2.22`→`+2.60`), §4.2 동값 교체(`48.51`→`48.47`)를 거부함을 확인(세 변조 모두 기존 풀 게이트 `check_manuscript_kr_numbers`는 PASS함도 명시). |
| **R2-N4** 인과 린트 어휘 목록 확장 | `src/check_numbers.py`: `CAUSAL_LINT_PATTERNS`에 일반 동사+resistance 패턴 `verb applied to resistance (expanded)` 추가(raise/increase/drive/boost/elevate/curb/bring down/combat/suppress/slash/cut/lower/decrease/reduce … resistance\|AMR\|antimicrobial resistance), `reduces resistance` 패턴도 `antimicrobial resistance`를 포함하도록 확장. `KR_CAUSAL_LINT_PATTERNS`에 `내성 동사 확장`(높인다·올린다·줄여준다·낮춰준다·억제한다 등, 수치 토큰 사이 허용)·`내성 효과 표현` 추가. 문장 부정어 예외(`CAUSAL_NEGATION_RE`·`KR_CAUSAL_NEGATION_RE`)는 유지. `test_r2n4_causal_lint_expanded_verbs_and_negation`이 영문 5·국문 5 양성(“raises resistance by”, “brings down resistance”, “curbs antimicrobial resistance”, “reduces antimicrobial resistance”, “내성을 높인다/줄여준다/낮춰준다/증가시킨다/줄이는 효과가 있다”)과 부정문 예외 4종을 확인, 현재 문서 0건. |
| **R2-N5** 방향 pin 범위 확장 | `tests/test_semantic_pins.py::test_r2n5_direction_pins_expanded_and_agree_with_estimates`: §4.3 첫 문단 T10 문장(`Without controls the associations are large and negative for WASH and vaccination and positive for consumption`, negative→positive 음성 대조), `the WASH and vaccination associations shrink to small values whose intervals include zero, and several change sign`, Abstract의 `total antibiotic use and its composition remain associated with resistance`·`these data do not identify WASH or vaccination as independent levers once income is held fixed`·`the steep unadjusted gradient of resistance with water and sanitation (WASH) and with childhood vaccination largely disappears once …`, Conclusion의 `cleaner water, sanitation and childhood vaccination go together with lower resistance, but that pattern is largely the income gradient`·`Antibiotic volume and composition are the factors that keep their association with resistance after adjustment, and the AWaRe Access share also tracks resistance within countries over time for MRSA`·`while treating claims that water, sanitation or vaccination alone will lower resistance as untested in cross-country data`를 각각 단어 치환 음성 대조로 pin하고, 저장 추정치의 부호·CI(대장균 WASH·DTP3·항생제 소비·Access, MRSA 단변량 3종, 패널 MRSA Access −7.22 [-13.55, -0.90])와 대조. |

### 6.1 상태 동기화 및 재빌드 실측(마감본)

- 문서 동기화: `README.md`·`README.ko.md`·`manuscript_kr.md` 상단 상태 블록(8.6/10 공개 가능, 78 테스트, 미수행 한계: 3차 재감사·인간 동료심사·IHME 403), `AUDIT_CHECKLIST.md`(Round 2 완료·R2 마감·3차 재감사 PENDING), `knowledge/RESEARCH_INDEX.json` S28(`status: measured`, `status_note`·`method`·`key_numbers`·`limitations`·`validation.measured/not_run`). `independent_verification_report.md`는 무수정.
- Tectonic 재컴파일: **18쪽**, 경고 0, Overfull/Underfull/정의 안 된 참조 0, 주 폰트 10.0 pt(37,773자), 9 pt 미만 지배 쪽 0. `paper/main.pdf` SHA-256 `e8f0918134bc4943c0b0bb2c4bc94904c86c472398651f8da96acb8891ea8a36`(547,658 B).
- 문헌 live: `python3 src/verify_bib.py` → PASS 20/20(DOI 20, 협력저자 2, cited 20, errors 0), `results/bib_verification.json` SHA-256 `88b4d3f8…703b`(바이트 불변).
- 패키지 ZIP: `python3 src/build_package.py` → **83 entries**, 2,432,554 B, SHA-256 `a847dc854b486ba446715f6549acde1f3e0473871520a55ca73b0e2345929591`, 폴더와 83/83 바이트 동일, `testzip()` None.
- 단위 테스트: `python3 -m pytest -q tests` → **78 passed**(기존 74 + R2-N2·R2-N3·R2-N4·R2-N5 4개).
- 수치 감사: `python3 src/check_numbers.py --json` → **PASS(0 mismatches)**, 매크로 534, 표 12, 그림 5, PDF 18쪽, 의미 pin 0, 국문 소수 토큰 0, 인과 어휘 0, ZIP 불일치 0, G1–G4 0, 재생성 불일치 0. `results/analysis_results.json` SHA-256 `e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1` 불변(분석 로직·원자료 무수정).

