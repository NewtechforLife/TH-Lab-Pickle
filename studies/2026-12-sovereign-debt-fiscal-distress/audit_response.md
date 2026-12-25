# Study 30 (S30) — Round 1 독립검증 대응서 (audit_response.md)

- **검증 보고서**: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-25; Round 1 판정 6.5/10, 조건부 보류)
- **보고서 원문 불변 확인**: SHA-256 `60074d56a1d16e47ec5d74c376e3017b4fadbfd01411610d029c67a988492c70` — 이 파일은 수정하지 않았다.
- **조치일**: 2026-12-25 (KST). 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 있어 공개 패키지 ZIP·게이트 상태를 바꾸지 않는다.
- **경계**: `TH-Lab/docs/`·`git commit`/`push` 없음. Round 2 재감사는 별도 제3자 에이전트가 수행(자가 감사 아님).

---

## 1. 조치 요약

| 구분 | 항목 | 결과 |
|---|---|---|
| 중대(M) | M1–M5 | **5/5 수정·전 계층 재빌드** |
| 경미(m) | m1–m14 | **14/14 수정** |
| 정합 변조 미탐지 8종 | §7.3 (C4b·C6b·C8·C9·C7·C10·C12·C13·C1b) | **게이트 신설(G10–G13)+음성 대조 테스트**, 재현 시 전건 탐지 |
| 대응서·교훈 | `audit_response.md`, `knowledge/LESSONS_LEARNED.md` | 신규 작성 / 재사용 교훈 L-224–L-226 추가 |
| 전체 게이트 | G1–G13, pytest, bib live, Tectonic, ZIP, audit_repo | **전건 PASS** |

### 해시 전/후

| 산출물 | 조치 전 | 조치 후 |
|---|---|---|
| `results/analysis_results.json` | `985a23cc…f25c7582` (183,955 B) | `6e44e22eeab45bfbb0259b358835c20e99512d5daac51d3dc929680d89065a37` (184,401 B) |
| `results/macro_claims.json` | 1,107 매크로 | 1,121 매크로 (값 변경 78개, 신규 28개, 이름 교체로 제거 14개) |
| `paper/main.tex` | `d88352e1…` | `53603c177eda32e98a3a57e1f999f5d8db4de9ff16164082d9e6e491a1f63fa3` |
| `paper/macros.tex` | `8242db6a…` | `83ad92e50bc3aeffa0fa33cc6d9f89230666b136ae41269a25a859daf91ef920` |
| `paper/main.pdf` | `6c2f57dd…` (623,414 B) | `d1147aae9f465d626a3958c02698ad45abf47924d161643b736fed142043a1e5` (631,631 B, 18쪽) |
| `results/bib_verification.json` | `ff3eda19…` | `8235989c84ab4dd9e35ffb39c1d75c42f2ae7599a7e052d4120b1d81da21d992` (`inputs.main_tex_sha256` = 현행 `main.tex`) |
| `data/data_inventory.json` | 37,076 B | `072dab8f03b38a3955b71b9476b49fdeb775286742abd8d7b5ca04229130a987` |
| `data/processed/panel.csv` | — | `0f340a5371673b7484943c1b095e6ed516dc9015c9aee7d9d859172fa4b7ff88` |
| `data/processed/cross_section.csv` | — | `8164a2dc2638b91370f3b463f5dc2942de30aae484a34b25d471d59e1a9e3de4` |
| `data/processed/coverage.csv` | — | `69a5f1f785088cd13f67fc1ebf9278fa983bfc085ef1d1a70dfdd8264a0fb038` |
| `sovereign_debt_package.zip` | `2cc4e47d…` 93개 항목 5,699,439 B | `f89754f7a3c30e8f2902bb3f23e3a3f15ed792d87e57176f118b2b95b5ee4906` 94개 항목 5,742,534 B, `testzip()` None |

재실행 결정성: `build_data.py` → `analysis.py` 2회 실행 결과 `analysis_results.json` 바이트 동일. 게이트 G12가 임시 복사본에서 `analysis.py`를 다시 실행해 저장본과 바이트 비교한다.

---

## 2. 중대 결함 M1–M5

### M1 — `build_data.py` 거짓 조건으로 World Bank 정상 0값 299건 누락
- **조치**: `src/build_data.py:173` `if not iso or not r.get("value"): continue` → `if not iso or r.get("value") is None: continue`. 이후 `build_data.py` → `analysis.py` → `build_tables.py` → `make_figures.py` → Tectonic → `build_package.py` 전 계층 재빌드.
- **복구 규모**: WB 0.0 기록 299건(`short_term_share` 105, `short_term_usd` 91, `short_term_reserves` 63, `edu_share_gov` 22, `trade_gdp` 12, `gdp_growth_wb` 5, `edu_gdp` 1). 가공 패널·횡단면에 0.0이 남고, 부르키나파소·적도기니·투르크메니스탄·통가의 `short_term_share`가 2023년 실제 0.0으로 돌아옴.
- **주요 전/후**:

| 항목 | 전 | 후 |
|---|---:|---:|
| 단기외채 현재(2023) | 116 | **120** |
| 단기외채 지연 >0 / >2 / 최대 | 6 / 3 / 15 | **2 / 0 / 1** |
| 단기외채 기술통계 평균 / SD / 최소 | 11.75 / 10.97 / 0.0008 | **11.72 / 11.01 / 0.0** |
| 확장 조기경보 완전사례 (급증·재정·고부채 / 대외 상환) | 1,369 / 1,364 | **1,381 / 1,376** |
| 확장 검증 N (주분할) | 633 / 629 | **640 / 636** |
| 대외 상환 압박 확장 AUROC [CI] | 0.878 [0.848, 0.904] | **0.876 [0.847, 0.906]** |
| 대외 상환 압박 확장 민감도 / 특이도 / FAR | 0.826 / 0.744 / 0.256 | **0.801 / 0.775 / 0.225** |
| 대외 상환 압박 확장 통합 OOS / 폴드0·1·2 | 0.888 / 0.894·0.892·0.879 | **0.887 / 0.896·0.893·0.874** |
| 재정 악화 확장 AUROC / 민감도 / 특이도 / FAR | 0.669 / 0.383 / 0.838 / 0.162 | **0.666 / 0.331 / 0.894 / 0.106** |
| 고부채 확장 AUROC / 민감도 / 특이도 / FAR | 0.923 / 0.750 / 0.892 / 0.108 | **0.922 / 0.814 / 0.844 / 0.156** |
| 부채 급증 확장 AUROC [CI] | 0.471 [0.420, 0.519] | **0.472 [0.424, 0.521]** |
| 패널 FE N (교육~부채 / 교육~이자 / 합산~부채 / 합산~이자) | 2810 / 2327 / 2732 / 2289 | **2811 / 2328 / 2733 / 2290** |
| 패널 FE per SD 예 (교육~부채 / 합산~부채 / 합산~이자) | −0.114 / −0.096 / −0.047 | **−0.115 / −0.097 / −0.046** |

- **결론 방향·유의성**: 유지. 인쇄 매크로 78개 값이 바뀌었고 표 2·3·6·7(로지스틱)·9(커버리지)와 국문 요약 표·확장 수치를 동기화했다.
- **회귀 방지**: `tests/test_data.py::test_zero_values_preserved_in_processed_tables`(BFA 2023 `short_term_share`=0.0, QAT 2013 `edu_gdp`=0.0, VEN 2000 `trade_gdp`=0.0, BFA 횡단면 연도 2023 확인) + `test_rederivation_negative_control_zero_cell_turned_missing`(0.0을 결측으로 되돌리면 G6 실패). G6 재유도에 `short_term_share`를 추가(2,821 횡단면 셀 + 3,500 패널 셀).

### M2 — "확장 모형" 표준화 계수 문단이 핵심 모형 값을 인용
- **조치**: `src/build_tables.py`의 계수 매크로를 모형별 패밀리로 분리 — `SdEw{tok}CoreCoef{ft}`(`core.primary_split.beta_std.*`, 6핵심 특징)와 `SdEw{tok}ExtCoef{ft}`(`extended.primary_split.beta_std.*`, 10특징). `paper/main.tex` 확장 문단은 전부 `…ExtCoef…`만 인용하고, 확장 값 순서대로 재작성:
  - 대외 상환 압박: 부채 수준 −1.47, 이자지급 1.24, 외환보유액/대외부채 −1.08, 대외 상환 0.85, 대외부채/GNI 0.80
  - 재정 악화: 재정수지 1.26, 이자지급 0.32, 부채 수준 −0.31, 대외 상환 −0.20, 보유액 0.19
  - 부채 급증: 보유액 −1.01, 부채 수준 −0.75, 대외부채/GNI 0.46, 대외 상환 −0.44, 3년 부채변화 0.29(작음). "두드러지는 지표 없음" 모순 문장을 확장 계수 사실에 맞게 수정하고, 확장 세트가 핵심 모형보다 표본 밖 판별을 개선하지 못한다는 사실도 함께 적었다.
- **국문 요약 §5** 동일 값으로 동기화.
- **회귀 방지**: `tests/test_tables.py`에서 `SdEw*ExtCoef*` 경로가 모두 `.extended.primary_split.beta_std.`임을 검사. `check_numbers.py` G13 문장 pin이 확장 문단 3문장의 매크로 순서를 고정.

### M3 — 교육–부채 "취약성" 문장의 단위 혼용(per SD vs per unit)
- **조치**: 극단값 제외 표준화 매크로 신설(`SdXcEduDebtStd/Lo/Hi` → `adjusted_excl_extreme.standardized_per_sd_x/…`). 초록·§4·README·국문 요약을 같은 단위 비교로 재작성:
  - per SD: −0.232 [−0.577, 0.114] (N=172) → **−0.329 [−0.581, −0.078]** (N=169, p=0.0106, 0을 벗어남)
  - per unit: −0.005 [−0.014, 0.003] → **−0.009 [−0.015, −0.002]**
  - 해석: 극단 관측치(짐바브웨, 교육지출 60.4% GDP)를 빼면 연관은 0으로 사라지는 것이 아니라 **더 강해지고 유의**해진다. "제안적 증거로만/취약" 서술을 폐기하고 "크기는 한 관측치에 민감하나 부호는 같고, 조건부 관찰 연관"으로 수정. 한계 절도 같은 표현으로 정비.
- **회귀 방지**: `test_tables.py`가 `SdXcEduDebtStd` 경로·값을 pin; G13 문장 pin이 초록 2문장과 §4 2문장의 매크로 순서를 고정.

### M4 — "가장 큰 결측 경제국" 4개국 목록이 독일(4위) 등 누락
- **조치**: `build_tables.py`가 저장된 `largest_missing_headline4` 상위 4개 ISO를 assert(USA, JPN, EGY, DEU)하고 `SdDeuPopM`(idx 3) 매크로 생성. 본문·국문 요약을 "미국(336.8M, 외채만), 일본(124.5M, 외채만), 이집트(114.5M, IMF 이자만), 독일(83.3M, 외채만)"으로 수정(이라크는 10위라 삭제).
- **회귀 방지**: `test_tables.py`가 `SdDeuPopM == "83.3"` 및 경로 `largest_missing_headline4.3.population`을 pin; G13 문장 pin.

### M5 — "보고 지연 최대/최장" 문구가 표 1과 모순
- **조치**: 빈도와 최대 지연을 분리 —
  - 가장 널리 퍼진(빈도) 지연: 수입 대비 이자 46개국 lag>0, 27개국 lag>2 (최대 16년)
  - 가장 긴(최대) 지연: 대외 상환 23년, 교육 21년, 수입 대비 이자 16년
- 초록·§3·결론·README·국문 요약을 같은 구분으로 수정. `SdDsMaxLag`·`SdEduMaxLag`·`SdIntRevMaxLag`를 문장에 명시적으로 배치.
- **회귀 방지**: G13 문장 pin(초록 1문장, §3 2문장의 매크로 순서) + `test_tables.py`의 `TbCv*Max` pin(23/21/16 유지).

---

## 3. 경미 결함 m1–m14

| # | 검증 지적 | 조치 | 회귀 방지 |
|---|---|---|---|
| m1 | 지역 최저가 유럽·중앙아시아(22.4%)라 했으나 북아메리카 3개국 0.0% | `SdNaCompPct`(0.0)·`SdNaN`(3) 매크로 추가, 본문·국문을 "북아메리카 0.0%(3개국) 최저, 큰 지역 중 유럽·중앙아시아 22.4%"로 수정 | G13 문장 pin |
| m2 | "단변량 기울기가 절댓값으로 더 크다"가 교육~이자/수입(−0.040 vs −0.051)에서 거짓 | "보건(−0.087 vs −0.044)·합산(−0.130 vs −0.099)은 더 크고 교육(−0.040 vs −0.051)은 약간 작다"로 수정(매크로 사용) | G13 문장 pin |
| m3 | 국문 요약 표 번호 오프셋(§4 3~6, §5 7·8, §6 9) | §4 "표 3~7", §5 "표 8·9", §6 "표 10"으로 수정 | — |
| m4 | 국문 요약 "GDP 대비 이자(−0.034~0.021)"가 저장값과 불일치 | 1SD당 표준화 값(보건 0.034, 교육 −0.090, 합산 −0.051)과 대외부채/GNI(0.037/−0.146/−0.138)로 수정 | G5 소수 풀 |
| m5 | `bib_verification.json`의 `inputs.main_tex_sha256`이 현행 `main.tex`과 불일치, 게이트 없음 | `verify_bib.py` live 재실행(16/16 PASS)으로 기록 갱신; `check_numbers.check_bib_binding()`(G9) 추가로 `refs_bib_sha256`·`main_tex_sha256`을 현행 파일과 대조 | `test_tamper_hardening.py::test_bib_hash_binding_passes_and_detects_stale_hash` |
| m6 | `AUDIT_CHECKLIST.md` ZIP "90 entries" | 실제 94개 항목으로 수정(재빌드 후) | G8·`check_zip` |
| m7 | "no long line below 8 pt" vs 실측 7.97 pt·게이트 7.5 pt | README·README.ko·체크리스트를 "minimum long-line font 7.97 pt (gate threshold 7.5 pt)"으로 수정 | G7 |
| m8 | fig5 패널B 범례 "grey/black bars" 부정확·"core" 미표기 | 범례를 `Debt surge (core)` 등 3개 + `Extended model (grey bar)` + `95% CI (whisker)`로 수정, fig5 재생성 | G10 바이트 검증·육안 |
| m9 | fig2 패널B 축 밖 16개국(최소 −219.3) 주석 없음 | 패널B 좌상단에 "16 economies below −20 pp not shown (minimum −219.3 pp)" 주석 추가, 캡션도 주석 언급 | G10·육안 |
| m10 | fig1 패널A x축이 250 눈금까지 연장 | x축 0–217 고정, "N never" 라벨을 회색(Never) 막대 안에 우측 정렬로 표기, 캡션 수정 | G10·육안 |
| m11 | 초록 "76.7% of world population" (실제 217개국 인구 기준) | "of the population of the 217 economies"로 수정(초록·국문·README) | G11 문서 결속 |
| m12 | G4 산문 숫자 게이트가 사실상 공백("2.1"만 토큰) | G4에 문맥 pin(`PROSE_LITERAL_PINS`: "IMF SDMX 2.1 dataflow", "education spending 60.4% of GDP") 추가 — pin 밖 소수는 전부 finding | `test_prose_literal_context_swap_detected`, `test_prose_literal_zimbabwe_swap_detected` |
| m13 | "fold AUROCs decline from FoldZero to FoldTwo"가 중간 폴드 생략 | "fold AUROCs are 0.623, 0.585 and 0.549 (training through 2008, 2012 and 2016)"로 3개 폴드 모두 표기 | G13 문장 pin(3개 Fold 매크로) |
| m14 | fig4 캡션 "one extreme-flagged observation at 60.4% of GDP"가 부채인지 교육지출인지 모호 | "(Zimbabwe) with education spending at 60.4% of GDP"로 수정 | G4 문맥 pin·육안 |

---

## 4. 정합 변조 미탐지 8종 보강 (§7.3)

| 미탐지 유형(보고서) | 신설·강화 내용 | 게이트 | 음성 대조 테스트 |
|---|---|---|---|
| C4b 인과 린트 동의어 공백 | `CAUSAL_EN`에 suppress, undermine, curtail, stifle, hamper, impede, obstruct, diminish, squeeze, hurt, harm, drag down, hold down, pull down, crowd out, slash, cut back, shave 추가; 관사(the/a/an)가 동사–결과 사이에 와도 잡히도록 수정 | G5 | `test_causal_lint_synonym_variants_flagged` (8개 동의어 문장 + 부정문 통과) |
| C6b 문장–매크로 의미 결속 부재 | 핵심 문장 36개에 대해 "문장에 등장하는 Sd 매크로 순서 == 기대 목록"을 검사 | G13 `check_sentence_pins` | `test_sentence_macro_swap_detected` (§4 문장에서 Health→Edu 매크로 교체) |
| C8 표 행–매크로 의미 결속 부재 | 10개 표 108행에 대해 "행 라벨 ↔ 매크로 접두 패밀리 ↔ 접미사 순서"를 검사(교차표 블록 헤더 순서 포함) | G13 `check_table_row_pins` | `test_table_row_macro_swap_detected` (표 3 두 행 셀 맞바꿈, 사용 집합 불변) |
| C9 방향어 반전 | "negatively/positively associated" 문장의 모든 추정 매크로 부호를 일반 검사 + 8개 문장 방향 pin(neg/pos/CI 0 포함) | G13 `check_direction_pins` | `test_direction_word_reversal_detected`, `test_direction_pin_second_sentence_reversal_detected` |
| C7 산문 숫자 문맥 공백 | `PROSE_LITERAL_PINS` 문맥 쌍 + pin 밖 소수 금지 | G4 `check_prose_literals` | `test_prose_literal_context_swap_detected` ("2.1"→"2.3"), `test_prose_literal_zimbabwe_swap_detected` ("60.4"→"60.5") |
| C10 그림 재생성 검증 부재 | `make_figures.py`를 임시 폴더에서 재실행해 6개 PNG 바이트를 보관본과 대조 | G10 `check_figure_regeneration` | `test_figure_regeneration_detects_swapped_figure` (fig1←fig2) |
| C12/C13 인벤토리·README 수치 방치 | `data_inventory.coverage`==`results.data.coverage`, `coverage.csv`에서 headline4 n_have·시리즈별 current/never/lag>2 재계산 대조; README.md·README.ko.md 17개 (추정, CI) 레코드 + 21개 문맥값을 결과 JSON에서 생성해 대조 | G11 `check_docs_binding` | `test_docs_binding_detects_readme_swap`, `test_docs_binding_detects_korean_readme_swap`, `test_docs_binding_detects_inventory_tamper` |
| C1b 결과 JSON 정합 변조 | 임시 복사본에서 `analysis.py`를 재실행해 저장 `analysis_results.json`과 바이트 비교(전체 파이프라인 재현) | G12 `check_analysis_repro` | `test_analysis_reproduction_detects_result_tamper` (결과 JSON 1값 +0.01 후 재실행 불일치) |

부가: `check_rederive`에 `short_term_share`를 추가(0값 셀 포함)하고, G9에 bib 입력 해시 결속(m5)을 추가했다. G10–G13은 모두 `check_numbers.py --json`의 `run_all`에 포함되어 `test_full_gate_passes_on_repo`가 전건 PASS를 요구한다.

---

## 5. 최종 게이트 결과 (조치 후, 원본 폴더)

| 게이트 | 결과 |
|---|---|
| `build_data.py` → `analysis.py` 2회 | `analysis_results.json` SHA-256 `6e44e22e…65a37` (184,401 B) 바이트 동일 |
| `python3 -m pytest -q tests` | **69 passed** (기존 53 + 신규 16: 0값·음성 대조 2, 동의어 1, 강화 게이트 대조 10, 테이블 pin 확장 등) |
| `python3 src/check_numbers.py --json` | **PASS, 0 findings (G1–G13)** — 매크로 1,121/1,121, 표 10, 산문 소수 2(pin 2), 국문 소수 221·기록 결속 11·린트 0, 재유도 2,821+3,500셀, PDF 18쪽·10.0pt·최소 긴 줄 7.97pt·누락 0, ZIP 94항목, 그림 재생성 6/6 바이트 일치, 문서 결속 17+21, 분석 재현 1, 의미 pin 표 108행·문장 36·방향 8 |
| `python3 src/verify_bib.py` (live) | **PASS 16/16** (DOI 13, URL 3), cited 16, uncited 0, errors 0; `inputs.main_tex_sha256` = 현행 `main.tex` |
| Tectonic (`main.tex`) | **18쪽**, exit 0, Overfull/Underfull·미정의 참조 0, 10pt 지배 |
| ZIP 재빌드 | 94개 항목 정렬, 단일 접두, `testzip()` None, 폴더와 94/94 바이트 동일, 5,742,534 B |
| `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS**, 개인정보·경로 0건 |
| `independent_verification_report.md` | SHA-256 `60074d56…92c70` 불변 |

---

## 6. 남은 한계·미수행

- **Round 2 독립 재감사는 수행하지 않았다** (규칙상 저자 측 자가 재감사 금지; 별도 제3자 에이전트가 수행해야 함). 이 대응서의 "PASS"는 저자 측 게이트 재실행 결과일 뿐 독립 재검증이 아니다.
- 검증 보고서 §7.4가 지적한 "check_numbers의 분석 재현 부재"는 G12(전체 `analysis.py` 재실행 바이트 비교)로 닫았으나, G12는 같은 `analysis.py` 코드를 돌리므로 코드 자체의 결함은 여전히 독립 구현과의 대조가 필요하다(보고서 §4의 독립 재계산이 그 역할).
- 변조 탐지 시험은 이번 조치에서 정합 변조 8종에 대한 음성 대조 테스트로 재현했으며, 보고서 §7.2의 전체 25케이스 하네스를 그대로 재실행하지는 않았다(테스트 16개가 해당 8종 + m5를 직접 재현).
- 외채 통계의 보고 편향, 겹치는 3년 조기경보 창, 단일 데이터 빈티지, 학습 임계값 비전이 등 방법론적 한계는 그대로 남아 있다(보고서와 동일).
- `TH-Lab/docs/` 사이트 반영과 `git commit`/`push`는 하지 않았다(과제 경계).

---

## 7. Round 2 재감사 대응 — 비차단 경미 R2-N1~R2-N4 (2026-12-25)

Round 2 독립 재감사(별도 제3자 에이전트, 2026-12-25)는 **8.0/10, 공개 가능**(치명 0·중대 0, Round 1 지적 19/19 해소, Round 1 미탐지 변조 9/9 탐지 전환)으로 판정하고, 비차단 신규 경미 4건(R2-N1~R2-N4)을 남겼다. 이 마감 개정에서 R2-N1~R2-N3을 정비하고 R2-N4는 코드 변경 없이 잔여 한계로 기록한다.

| # | 지적 | 조치 | 확인 |
|---|---|---|---|
| R2-N1 | README.md:23 / README.ko.md:23 "게이트 G1–G9" 서술이 실제 G1–G13과 불일치 | 두 README 행을 "게이트 G1–G13" + 실제 게이트 목록(참고문헌 해시 결속, 그림 재생성, README·인벤토리 결속, 분석 재현, 의미 pin)으로 정정 | 문서 grep |
| R2-N2 | AUDIT_CHECKLIST.md:65 무관 잔존 문장("Exposure in the assumed linkage …") | 해당 문장 삭제, Open gaps를 Round 2 이후 기준으로 갱신 | 문서 grep |
| R2-N3 | manuscript_kr.md:49 편집 메모("따라서 '극단값을 빼면 사라진다'는 취약성 서술은 잘못이며…")가 공개 요약에 잔존, 30행 표 "2 \|2" 오식 | 마지막 문장을 자연스러운 공개 요약 문장("같은 표준화 단위에서 극단 관측치를 빼도 연관은 약해지지 않고 오히려 커지므로, 이 결과는 조건부 관찰 연관으로만 해석합니다.")으로 교체, 표 공백 정정 | G5 국문 게이트(소수 221개·기록 결속 11개·린트 0) PASS |
| R2-N4 | 게이트 잔여 공백 5종(우회 탐침 P1–P5: README 비결속 수치, 비고정 문장 매크로 교체, 인과 린트 목록 밖 동의어, "smaller/larger" 방향 산문, 국문 정수) | 이번 배포에서는 코드 변경 없이 **비차단 잔여 한계**로만 기록 (현행 파일 수치는 모두 정확) | `independent_verification_report.md` R2.4·R2.5 |

### 마감 개정 게이트 결과 (원본 폴더)

| 게이트 | 결과 |
|---|---|
| `python3 -m pytest -q tests` | 69 passed |
| `python3 src/check_numbers.py --json` | **PASS, 0 findings (G1–G13)** — 매크로 1,121, 표 10, 그림 6, PDF 18쪽, ZIP 94항목, 국문 소수 221·결속 11·린트 0 |
| `python3 src/verify_bib.py` | PASS 16/16 live, 저장 기록이 현행 `main.tex` 해시와 결속 |
| `sovereign_debt_package.zip` 재빌드 | 94개 항목 정렬, 단일 접두, `testzip()` None, 폴더와 94/94 바이트 동일 |
| `python3 platform/audit_repo.py --skip-tests` | AUDIT PASS (개인정보·경로 0건) |
| 불변 확인 | `results/analysis_results.json` SHA-256 `6e44e22e…65a37`, `src/build_data.py`·`src/analysis.py`·`data/raw/` 불변, `independent_verification_report.md` Round 1 본문(`60074d56…92c70`) 불변 |
| 상태 동기화 | README.md·README.ko.md·AUDIT_CHECKLIST.md·`knowledge/RESEARCH_INDEX.json` S30에 Round 2 8.0/10(공개 가능) 및 잔여 한계 명시 |
