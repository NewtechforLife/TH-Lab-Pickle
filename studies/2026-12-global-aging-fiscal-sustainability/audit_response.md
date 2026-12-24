# 저자 대응서 — Study 29 (2026-12-global-aging-fiscal-sustainability) 독립 검증 대응 (Round 1·Round 2)

**대상**: `independent_verification_report.md` (2026-12-24, Round 1 7.5/10 조건부 보류 → Round 2 **8.5/10 공개 가능**) — 원문은 수정하지 않았다(SHA-256 `e5f004bbe1f27fb8afbd1d85e1fc6981a7615b334db83c3fa23cb6555d30e07a`).
**대응일**: 2026-12-24 (KST)
**경계 준수**: `independent_verification_report.md` 원문 불변, `data/raw/` 미수정, 자가 재감사 없음(공개 게시는 별도 단계).
**Round 2**: §7에 Round 2 결과(8.5/10, 공개 가능)와 신규 경미 n-m1–n-m3의 마감을 append했다.

## 0. 요약

| 구분 | 건수 | 상태 |
|---|---|---|
| 중대 결함 M1–M4 | 4 | 전건 수정·재검증 |
| 경미 결함 m1–m14 | 14 | 전건 해소 |
| 적대적 변조 미탐지 5종(C3·C4·C7·C8·C10) | 5 | 회귀 테스트 + 음성 대조 추가 |
| 공통 교훈 | 6 (L-216–L-221) | `TH-Lab/knowledge/LESSONS_LEARNED.md` 추가 |
| 전 게이트 | — | `pytest` 80 passed, `check_numbers.py --json` PASS(0), `verify_bib.py` live 21/21, `audit_repo.py --skip-tests` AUDIT PASS |

`results/analysis_results.json`는 **재빌드되었다**(SHA-256 `20b528b7ae1140320976d0d842c9b15111abec5a33615c83d14fea06c55e2610`, 398,393 B; 이전 `728dbf04…3c18`). 변경은 분석 수치가 아니라 인벤토리 메타데이터 3곳뿐이다(이전 파일과 구조 비교: `data_inventory_summary.coverage.cross_section.lag_definition`·`n_with_lag_gt_2` 추가, `data_quality_flags` 중복 정리·원자료 연도 기록 — m11·M2 수정용). 모든 추정치·CI·검정 통계량은 이전과 동일하다. 새 해시는 `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`, `knowledge/RESEARCH_INDEX.json`에 동기화했다.
그 밖의 재빌드 결과: 매크로 **403개**(392→403: `AgSpeedMaf` +1, `AgNlFeQFourLo/Hi` +2, `AgPanPooledMin/Max`·`AgPanWithinMin/Max` +4, `AgHeAdjN`·`AgGrAdjN`·`AgDbAdjN`·`AgRvAdjN`·`AgTxAdjN` +5, `AgHealthModelN` −1), 표 15개, 그림 6개, PDF **20쪽**(19→20), ZIP 96개 엔트리.

## 1. 중대 결함 M1–M4

| # | 지적 | 수정(파일·행) | 수정 내용 | 검증 |
|---|---|---|---|---|
| **M1** | 그림 6 표준화 계수가 `estimate × pooled_sd / y_sd`로 pooled SD(≈8.5)배 과대 | `src/make_figures.py:306-318` (`fig6_point`), `:319-337` (`fig6`); `paper/main.tex:603-606` (캡션) | 표준화 좌표를 `estimate / y_sd`, `ci_low / y_sd`, `ci_high / y_sd`로 교정(`sd_x` 제거). 정부부채 양방향 FE **+0.41 [0.09, 0.73]**, 국가FE만 +0.81; 의료비 +0.04; 정부의료비 +0.23; 성장 +0.14; 조세 −0.33; 여성참가 +0.21 — 보고서 §8 참값표와 일치. 캡션을 "standardised units (SD of the outcome per 1 pooled SD … coefficient divided by the outcome SD)"로 명확히 하고 원·사각 표식을 설명. PNG 재생성 + `paper/figures/` 동기화 + 육안 확인(축 −0.6–1.0에 전 CI 포함, 범례 축 밖). | `tests/test_semantic_pins.py::test_m1_fig6_standardised_points_divide_by_outcome_sd_only` — 모든 결과×2모형의 그림 좌표 = `est/y_sd`(1e-12), 음성 대조 `est*pooled_sd/y_sd`는 3개 결과에서 0.05 이상 차이, 소스에 `sd_x` 부재 |
| **M2** | 조세수입 "2년 초과 지연" 44개국 → 실제 26개국 | `src/build_data.py:598-600` (`n_with_lag_gt_2`), `src/build_tables.py:148-150`, `paper/main.tex:199-202`, `README.md:82`, `README.ko.md:113-114`, `manuscript_kr.md:235-236` | 인벤토리 `coverage.cross_section.n_with_lag_gt_2` 추가(지연>2 = **26**, 지연>0 = 44, 최대 16) 후 `\AgTaxLagGtTwo`를 `n_with_lag_gt_2`에 결속(44→**26**). 4개 문서 동기화: main.tex는 매크로로 자동 반영, README 2종·국문 요약은 "2년 초과 지연 26개국(지연>0인 나라는 44개국, 최대 16년)"으로 수정. | `test_m2_m3_m4_m5_m9_macro_bindings_and_negative_controls` — `cross_section.csv`에서 재계산한 지연 분포(>2=26, >0=44)와 매크로·인벤토리 일치, 4개 문서 문구 pin. `semantic_pins()`의 M2 재계산 |
| **M3** | 생마르탱 7%→14% 전환 "15년" → 실제 4년 (`\AgSpeedBih` 재사용) | `src/build_tables.py:184` (`AgSpeedMaf`), `paper/main.tex:334-336` | 최속 목록에 MAF 전용 매크로 `\AgSpeedMaf{4}` 추가, 문장을 "St Martin in \AgSpeedMaf{} years; Bosnia and Herzegovina in \AgSpeedBih{} years"로 수정. `results.transition.speed_7_14.fastest[2]`(MAF, speed 4, 2015→2019)와 일치. | `semantic_pins()`의 M3 + `check_st_martin_binding()`; 음성 대조로 `\AgSpeedBih` 치환 시 실패 확인 |
| **M4** | 세계 65+ 비중 문장이 연도 자리에 비중(6.83) 인쇄 | `paper/main.tex:344-346` | `with a 65+ share of \AgWorldShareNow\% in \AgWorldShareStart{}` → `... in \AgRefYear{} (up from \AgWorldShareStart\% in 2000; ...)`로 교정(2023년 9.99%, 2000년 6.83%). 재컴파일 PDF에서 "9.99% in 2023 (up from 6.83% in 2000)" 확인. | `semantic_pins()`의 M4 + `check_world_share_binding()`; 음성 대조로 `\AgWorldShareStart`를 연도 자리에 되돌리면 실패 |

## 2. 경미 결함 m1–m14

| # | 지적 | 처리(파일·행) | 검증 |
|---|---|---|---|
| m1 | 국문 요약 매크로 수 392 vs 391 불일치 | `manuscript_kr.md:13,224` 403개(재빌드 후 실제 수)로 통일; `README.md:55`, `README.ko.md:85`, `AUDIT_CHECKLIST.md:30`, `RESEARCH_INDEX.json` 동기화 | `check_claims` 0, `n_macros=403`, `claims["n_macros"]==len(MACROS)` |
| m2 | 그림 1(a) "7%" 라벨이 미국 선(7.97%)과 겹침 | `src/make_figures.py:95-100` — 7% 라벨을 오른쪽 끝(`x=2049`, 선 위)으로 이동(그 구간에 7% 근처 계열 없음), 14%·20%는 왼쪽 유지 | `fig1_transition.png` 재생성·육안 확인(라벨 겹침 없음), 그림 1·6 직접 열람 |
| m3 | 그림 5 캡션이 (a)만 설명 | `paper/main.tex:728-731` — (a) 노년부양비(점), (b) 정부 총부채(% GDP) 패널 설명 추가 | PDF 텍스트 확인 |
| m4 | "fades to 0.24"가 부정확(0.15→0.24, 둘 다 0 포함) | `paper/main.tex:628-630` — "small positive point estimate in the lowest … (0.15 [-0.70, 1.01]) and in the highest (0.24 [-0.15, 0.63]), both intervals including zero"로 수정; `AgNlFeQFourLo/Hi` 매크로 추가 | `test_m2_m3…`: Q4 CI 포함 0, 매크로 = 저장값 |
| m5 | 여성참가 CI 하한 0.00(실제 0.0029·0.004) | `src/build_tables.py:413-414` — `AgLevLfpOdAdjLo`·`AgLevLfpOdScAdjLo`를 3자리로(**0.003**·**0.004**); `README.md:45`, `README.ko.md:73`, `manuscript_kr.md:193,199` 동기화; `_kr_binding_problems` 3자리 포맷 | `test_m2_m3…`, `test_korean_summary_bound_to_stored_records_with_same_pool_swaps`, PDF 0.003/0.004 확인 |
| m6 | "-4.88 fewer old-age dependency points" 이중 부정 | `paper/main.tex:672-673` — "a change of \AgLevLifOdScAdj{} old-age dependency points" | `pin_literal_with_negative_control`(a change of/an increase of), "-4.88 fewer" 부재 |
| m7 | "5-th", "2-nd" | `paper/main.tex:50,336` — `\AgSpeedKoreaRank{}th`, `\AgSpeedKoreaRankBig{}nd` | PDF "5th/2nd fastest" 확인 |
| m8 | 모형 표본 수 문장이 결과 보유 수(단변량)를 조정 모형 수로 서술 | `paper/main.tex:193-197` — 조정 모형 N(`\AgHeAdjN` 186, `\AgGrAdjN` 199, `\AgDbAdjN` 188, `\AgRvAdjN` 149, `\AgTxAdjN` 154)과 결과 보유 수(`\AgHealthN` 193, `\AgGrowthN` 214, `\AgDebtN` 191, `\AgRevN` 151, `\AgTaxN` 154)를 분리 서술 | 표 3 N열·저장값과 일치; 매크로 resolve 0 |
| m9 | within-SD 문장이 부채 모형 값만 인용 | `paper/main.tex:277-281,587-590` — 부채 모형 1.04 대 8.57 명시 + 12개 결과 범위(within 0.98–1.10, pooled 8.49–8.90) 추가; `AgPanPooledMin/Max`, `AgPanWithinMin/Max` 파생 매크로; `manuscript_kr.md:183-184` 동기화 | `test_m2_m3…`가 `analysis_results.json`에서 재계산해 대조 |
| m10 | 국문 §4.1 인도·고소득 집계(및 중국·세계) 전망 표기 누락 | `manuscript_kr.md:105-112` — 인도 7% 2024년 전망·14% 2049년 전망·2050년 14.67% 전망, 세계 14% 2039년 전망·전환 연수 전망, 고소득 20% 2025년 전망 등 표기 | 국문 소수 토큰 게이트 PASS, 문서 육안 확인 |
| m11 | `data_quality_flags` 연도·중복·문서 정의 불일치 | `src/build_data.py:309-333` — `sanitize`가 **원자료 연도**를 기록(소말리아 중앙정부 부채는 2022년), 레코드별 1회·`scopes` 병기(횡단면 2 / 패널 12, 고유 12), `data_quality_flag_counts` 추가; 인벤토리 변수 주석 `gov_debt_wb` "86개국 최신값(2023년 정확값 40개국)"로 수정; `paper/main.tex`·표 1 각주를 "latest value on or before 2023"로 정비(m12와 함께); `manuscript_kr.md:216-219`에 횡단면 2·패널 12 명시 | `tests/test_data.py::test_inventory_manifest_verified_and_no_imputation` 갱신(12 고유·연도 [2017..2023]/[2021,2022]·scopes), `data_inventory.json` 재생성 |
| m12 | "2023년 값"과 "latest on or before 2023" 혼용 | `paper/main.tex:169-175,190-191,401-402,435-436,452`; `src/build_tables.py:445,488` (표 1·표 6 각주); `src/build_data.py:111` (인벤토리 주석); 그림 2 캡션 | 표 1 "191 / 151 / 151 (latest on or before 2023)", 표 6·캡션 "latest value on or before 2023", 인벤토리 "86 of 217 … (40 in 2023 exactly)" |
| m13 | "only four small economies"에 보스니아(3.19백만) 포함 | `paper/main.tex:334` — "only four economies" | `check_st_martin_binding`가 "four small economies" 부재 확인 |
| m14 | 브리프 기대 해시 문자열이 잘린 오기(검증 항목은 통과) | 조치 불요 — 실제 파일·문서 해시는 64자이며 당시 값과 일치함을 확인. 이번 재빌드로 새 SHA-256(`20b528b7…2610`)을 문서·인덱스에 반영 | `sha256sum results/analysis_results.json` |

## 3. 적대적 변조 미탐지 5종 보강

| 원 보고 | 미탐지 유형 | 구현 | 회귀 테스트 · 음성 대조 |
|---|---|---|---|
| **C3** | 가공 CSV 악의 수정 + 전 계층 재생성 | `src/check_numbers.py:356-548` — `rederive_processed()`가 원자료(World Bank/IMF JSON)에서 문서화된 규칙으로 `cross_section.csv`(217×28+연도·라벨)·`panel.csv`(5,208행)를 독립 재유도(round 6·품질 상한·공적 의료비 비중·로그·보간 없음)하고 셀 단위 대조; `data_provenance()`가 게이트에 포함 | `tests/test_data.py::test_processed_tables_are_rederived_from_raw_with_negative_controls` — 기준 0 불일치; ① 가공 `cross_section.csv` KOR 의료비 +1.0 ② 가공 `panel.csv` KOR 2010 +0.5 ③ 원자료 WB JSON KOR 2023 의료비 +1.0 각각 즉시 불일치 검출 |
| **C4** | 인과 과장 우회("raises current health spending", 다른 절의 associations로 면제) | `src/check_numbers.py:760-815` — 동사–결과 명사 사이 수식어 0–4개 허용(전치사구·"pp lower"/"indicate lower" 서술 제외), `_clause_window()`가 문장 끝·세미콜론·대조 접속사에서 절 단위로 부정 예외 적용, `causal_lint_hits()` 공용 | `test_causal_language_lint_blocks_overclaim_and_allows_negation` — 수식어 삽입 문장, 다른 절 "associations" 문장, 관찰 서술 뒤 문장 모두 검출; 부정 절·연관 서술·"pp lower real GDP growth"·그림 캡션 reading note는 통과. main.tex/manuscript_kr 린트 0 |
| **C7** | 전망→실측 오표기("passed 20% in 2025") | `src/check_numbers.py:817-884` — `check_projection_qualifiers()`: 인용·참조 명령 제거, 표·그림 환경은 캡션만 남긴 문장에서 2025–2100 연도 또는 전망 매크로(`*Fc`, `Never*`, `(Kor|Chn)YearTwenty`, `WorldYearFourteen`, `(Kor|Jpn|Deu|Chn)SpeedFourteenTwenty`, `WorldSpeedSevenFourteen`)가 있으면 같은 문장에 `project` 필요; `tab_transition.tex`의 "projections"·`$^{p}$`, `tab_transition_income.tex`의 "projected" 확인 | `test_projection_qualifiers_pinned_with_negative_controls` — "is projected to pass"→"passed", "is projected to cross 14%…"→"crossed", "medium-variant projection holds"→다른 말 세 경우 모두 검출. 본문의 세계 문장을 "is projected to cross 14% in 2039"로, 방법 절·초록의 2100 범위 서술에 "projection"을 보강 |
| **C8** | 매크로 의미 치환(`\AgHeAdj`↔`\AgGhAdj`) | `src/check_numbers.py:887-975` — `check_macro_context()`: 매크로 가족(Gh/He/Gr/Tx/Rv/Ex/Db/Ps/Oo/Flfp/Lf/Er/Lif/Frt/Maf/Bih/Wsh)→결과 키워드 사전. 문장 내 매크로 가족의 첫 등장 순서 = 키워드 가족 첫 등장 순서(여러 결과를 나열한 문장에서 치환 검출); `\AgLev<Lever><Outcome>`·`\AgLevStd<Lever>`는 문장에 그 lever와 outcome 키워드가 함께 있어야 함 | `test_macro_context_pin_detects_semantic_macro_swap` — 초록 `\AgHeAdj`→`\AgGhAdj`(+CI), 본문 결과 문장 치환, `\AgGhAdj`→`\AgHeAdj`, `\AgLevLfpOdMi`→`\AgLevLifOdMi`, `\AgLevStdLif`→`\AgLevStdFrt`, 다른 결과 문장으로 이동 등 6종 음성 대조 모두 검출. 본문 0 위반 |
| **C10** | 영문 산문 동값 교체("0.05"→"0.10") | `src/check_numbers.py:977-997` — `PROSE_LITERAL_PINS`(문구-리터럴 쌍) + `check_prose_literal_pins()`; `semantic_pins()`에 포함 | `test_prose_literal_context_pin_detects_same_value_swap` — "p-value just below 0.05"→0.10, 문구 삭제 모두 검출 |

## 4. 공통 교훈 (다른 연구에도 적용되는 것만)

`TH-Lab/knowledge/LESSONS_LEARNED.md`에 L-216–L-221 추가(일회성 오타·개별 표기 수정은 제외).

- **L-216**: 그림에 파생한 수치는 저장 계수와 같은 단위여야 한다 — 이미 pooled SD로 표준화된 계수는 결과 SD로만 나누고, 그림 좌표를 헬퍼로 내보내 저장값 대비 테스트 + 음성 대조 (M1).
- **L-217**: 해시·재실행 게이트는 정합 재생성된 가공 표를 볼 수 없다 — 원자료→가공 CSV 재유도를 감사 게이트·테스트에 넣는다 (C3).
- **L-218**: "모든 매크로 사용·PDF 존재"는 문장–수치 결속이 아니다 — 매크로 가족–문맥 키워드 pin(다중 결과 문장은 순서 비교)과 산문 리터럴 문구 pin (C8·C10·M4).
- **L-219**: 임계값 주장은 같은 임계값으로 계산한 수에 결속한다 — "2년 초과"는 `n_with_lag_gt_0`이 아니라 `n_with_lag_gt_2` (M2).
- **L-220**: 전망 한정어는 주장 내용이다 — 기준연도 이후 연도·전망값이 있는 문장에 "projected/projection" 필수, 표 각주·캡션도 검사 (C7).
- **L-221**: 인과 린트는 동사–결과 사이 수식어를 허용하고 부정 예외는 같은 절로 한정한다 (C4).

## 5. 재빌드 순서와 전 게이트 결과

순서: `build_data.py`(가공 CSV 6개는 바이트 불변, `data_inventory.json` 갱신) → `analysis.py` → `build_tables.py` → `make_figures.py` → Tectonic compile → `verify_bib.py`(live) → `build_package.py` → `pytest -q tests` → `check_numbers.py --json` → `platform/audit_repo.py --skip-tests`.

| 게이트 | 결과 |
|---|---|
| `results/analysis_results.json` | 재실행 바이트 동일, SHA-256 `20b528b7ae1140320976d0d842c9b15111abec5a33615c83d14fea06c55e2610` (398,393 B). 이전 파일과 diff: 인벤토리 메타 3경로뿐, 분석 수치 0건 변경 |
| `python3 -m pytest -q tests` | **80 passed** (기존 74 + 신규 6) |
| `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 403, 표 15, 그림 6, PDF 20쪽, 폰트 최소 9.0·주 10.0 pt, 재생성 0, 주장 0, 산문 숫자 0, 의미 pin 0(원자료 재유도·M2–M5·전망·매크로 문맥·산문 리터럴 포함), 국문 토큰 0, 인과 린트 0, ZIP 동일성 0, 출처 0 |
| `python3 src/verify_bib.py` (live) | **PASS 21/21** (DOI 21, cited 21, uncited 0, errors 0); `results/bib_verification.json`이 새 `main.tex` 해시에 결속 |
| `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, vacuous 0, 논문 상태 0, 그림 0, 상태 문구 0, docs 검증 OK, 개인정보/경로 0 |
| 그림 | `figures/fig1_transition.png`·`figures/fig6_panel_fe.png` 재생성·`paper/figures/` 동기화, 직접 열어 육안 확인(7% 라벨 겹침 해소, 그림 6 표준화 값 정상 범위) |
| 패키지 | `aging_fiscal_package.zip` 96개 엔트리, 폴더와 96/96 바이트 동일(이 대응서와 `independent_verification_report.md`는 ZIP 제외) |

## 6. 남은 사항 (Round 1 대응 시점)

- **Round 2 독립 재감사**는 이 문서 작성 시점에 수행하지 않았다(이 문서는 작성·수정 에이전트의 대응이며 자가 재감사가 아니다). → **2026-12-24 Round 2 완료: 8.5/10, 공개 가능. 결과와 마감은 §7.**
- 공개 전 사람에 의한 최종 승인은 별도로 필요하다.

## 7. Round 2 독립 재감사 결과 및 마감 — n-m1–n-m3 (2026-12-24)

- **Round 2 판정**: **8.5/10, 공개 가능** — 치명 0·중대 0, Round 1 중대 4건(M1–M4)과 경미 14건(m1–m14) 전건 해소 확인(14/14), Round 1 미탐지 변조 5종 5/5 탐지 전환(19/19), 신규 경미 **3건(n-m1–n-m3)**, 신규 적대적 탐침 5종 게이트 탐지 0/5(잔여 공백, 비차단 권고). 재감사자는 수정에 관여하지 않은 별도 독립검증 에이전트(격리 사본). Round 2 보고 원문은 `independent_verification_report.md` 하단에 무수정 보존. 데이터·추정치 불변: `results/analysis_results.json` SHA-256 `20b528b7ae1140320976d0d842c9b15111abec5a33615c83d14fea06c55e2610`(398,393 B), `src/analysis.py` 재실행 바이트 동일.
- **조치**: n-m1–n-m3을 아래와 같이 마감하고 표·PDF·문헌 기록·ZIP을 재빌드해 전 게이트를 재통과시킨 뒤 Study 29로 사이트에 게시했다. Round 2 잔여 권고(R2.6: 매크로–역할 결속 pin, 인과 린트 면제 범위, 전망 한정어, manifest 자기해시 한계, 테스트 앵커 취약성)는 비차단 권고로 기록하고 이번 마감 범위에 넣지 않았다.

| # | 지적 | 마감 조치(파일·행) | 검증 |
|---|---|---|---|
| **n-m1** 국문 요약 "총 4개 소규모 지역" | `manuscript_kr.md:108-109` — "더 빨랐던 곳은 모나코·맨섬·생마르탱과 보스니아헤르체고비나(15년) 등 총 4개국뿐이다"로 수정(4번째는 인구 약 3.19백만의 BIH) | `tests/test_semantic_pins.py::test_r2_minor_nm1_nm2_nm3_closed`가 저장값 `transition.speed_7_14.fastest`에서 앞선 4개국(MCO·IMN·MAF·BIH)의 속도와 BIH 인구>100만·15년을 재계산해 대조, 구 문구 부재 단언 + 구 문구 주입 음성 대조 |
| **n-m2** 인과 린트 부정 예외의 우연 면제 | ① `paper/main.tex:662-663` — "fewer births today **are followed, with a lag of decades, by higher dependency** that a cross-section cannot capture"로 수정(인과 동사 `raise` 제거, 인구학적 기제 서술 유지). ② `src/check_numbers.py` — 영어 부정·한정 예외를 `_clause_prefix()`로 **동사구 끝 이전**으로 한정(`_causal_negation_exempts`); 한국어는 주장·연관 한정어가 동사 뒤에 오므로 절 창 유지 | 새 테스트가 수정 전 문장("… raise dependency … that a cross-section cannot capture")을 양성으로 검출해 우연 면제가 닫혔음을 확인; "These data cannot show that ageing raises government debt."·"Ageing does not raise government debt."·"One SD is associated with 1.63 pp lower real GDP growth."는 계속 통과, `check_causal_language()` 0건 |
| **n-m3** 표 1 "model sample … complete cases" 라벨과 주 연관표 N열 명칭 충돌 | `src/build_tables.py::table_data_sources` — 세 행을 `Outcome availability: health spending (adjusted model N=186)` / `IMF debt / revenue (adjusted model N=188 / 149)` / `tax revenue (adjusted model N=154)`로 생성(결과 보유 수 193·191/151·154 유지, 조정 모형 N은 `associations.*.old_dep.adj.n`에서 직접), 표 각주에 "outcome-availability 행은 결과 보유 수, 괄호의 조정 모형 N은 통제변수를 요구하며 `tab:main`(PDF Table 8)의 N 열과 같다"를 추가. `paper/main.tex:207-211` 캡션에도 같은 구분 명시 | `tab_data_sources.tex` 재생성·`check_numbers` 재생성 불일치 0, PDF 본문 "Outcome availability: … (adjusted model N=186)"·각주 확인; 새 테스트가 `model sample`·`complete cases` 부재와 조정 N 186/188/149/154 = 저장값을 단언(구 라벨 음성 대조) |

**재빌드·게이트 결과(마감본)**

| 게이트 | 결과 |
|---|---|
| `python3 -m pytest -q tests` | **81 passed** (80 + n-m1–n-m3 pin 1개) |
| `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 403, 표 15, 그림 6, PDF **20쪽**, 폰트 최소 9.0·주 10.0 pt(10.0 pt 36,458자 / 9.0 pt 16,881자 / 12.0 pt 585자), 재생성 0, 주장·값 0, 산문 숫자 0, 의미 pin 0, 국문 토큰 0, 인과 린트 0, ZIP 동일성 0, 원자료→가공 CSV 재유도 불일치 0, G1–G4 0 |
| `python3 src/verify_bib.py` (live) | **PASS 21/21**(DOI 21, cited 21, uncited 0, errors 0); `results/bib_verification.json` SHA-256 `82069c4322cd1fd31fbb6a362928eb50c0e589db275fb64a6d4011975adf8436`이 새 `main.tex`(SHA-256 `ca651d883f8b191f6884e73f6a61fe3547cfc85b1e0cda196445d540c228f184`)에 결속 |
| Tectonic | `tectonic -X compile main.tex` → **20쪽**, 경고 0; `paper/main.pdf` SHA-256 `f09256f48f16d128f4fd49a33e9901cc810bfb1176768f491586d8862919ccc1` |
| ZIP | `aging_fiscal_package.zip` **96개 엔트리**, 5,678,500 B, SHA-256 `3cadf9c643d7e7fadfa049fa49e1d7dd43e3d07009c8444db7848e3a07b6e676`, 재빌드 바이트 동일, `testzip()` None, 폴더와 96/96 동일 |
| 원본 불변 | `results/analysis_results.json` `20b528b7…2610`·`src/analysis.py` `55587c5b…84df`·`independent_verification_report.md` `e5f004bb…07a` 모두 불변 |
| 공통 교훈 | **L-222** 1건 추가(`TH-Lab/knowledge/LESSONS_LEARNED.md`): 인과 린트 부정 예외는 매치된 동사 앞(동사구 끝 이전)으로 한정 |

**남은 사항**: 마감본에 대한 3차 독립 재감사, 인간 동료심사, 공공연금·장기요양 지출 자료(OECD SDMX HTTP 404, UN API HTTP 401)는 수행하지 않았거나 수집하지 못했다.
