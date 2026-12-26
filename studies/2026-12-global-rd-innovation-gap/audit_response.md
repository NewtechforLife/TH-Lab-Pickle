# 독립검증 결함 정정 대응서 — Study 33 (S33)

**대상**: `TH-Lab/studies/2026-12-global-rd-innovation-gap` (Study 33, `S33`)
**대응 대상 보고서**: `independent_verification_report.md` (2026-12-26, SHA-256 `60a25b21b057b88ddb698b64c4ef4296e6e9af839ae53dced5691623306ba4fa`, 무수정)
**작성일**: 2026-12-26 (KST)
**성격**: 저자 측 정정·보강 기록. 재검증은 별도 독립 에이전트의 2차 재감사로 수행한다(TH-Lab 규칙 5; 저자 측 자가 재감사 아님).

---

## 1. 요약

라운드 1 독립검증은 **8.0/10, 조건부 보류**로 치명 0건, 중대 1건(M1), 경미 4건(m1–m4)을 지적했다.
다섯 건 모두를 정정하거나 보강했고, 데이터·분석·추정치·영문 원고의 수치는 바꾸지 않았다
(`results/analysis_results.json` SHA-256 `ce1abccc…` 불변, `src/analysis.py`·`data/raw/` 무수정).
현재 상태: **라운드 1 결함 정정·게이트 보강 완료, 2차 재감사 대기**. `TH-Lab/docs/` 수정과 `git commit`/`push`는 하지 않았다.

| 결함 | 내용 | 조치 | 상태 |
|---|---|---|---|
| M1 (중대) | `manuscript_kr.md` 37–39행 중복 문장과 "음의 연관(-0.014)이 관측되지 않습니다" 오서술 | 중복 문장 삭제, 저장 결과와 일치하는 문장으로 정비 | 완료 |
| m1 (경미) | fig1(b) 하단 범례가 `GDP per capita` 막대와 겹침 | 범례를 축 밖(아래)으로 이동, 재생성·PDF 재컴파일 | 완료 |
| m2 (경미) | fig6(a) `+0.64` 라벨의 `+`가 막대 밖 흰 배경에서 사라짐 | 짧은 막대는 라벨을 막대 바깥 검은 글씨로 이동, 재생성·PDF 재컴파일 | 완료 |
| m3 (경미) | `RESEARCH_INDEX.json` S33 검증란 ZIP 해시 불일치 | ZIP 재빌드 후 실제 SHA-256으로 갱신(PDF 해시도 함께 갱신, analysis 해시 대조) | 완료 |
| m4 (경미·게이트 공백) | 밀봉 변조 7건 중 핵심 유형 미탐지 | G4 셀 의미 pin, README 방향어 결속, 인과 린트 어휘 확장, main.tex 산문 매크로 문맥 pin + 음성 대조 5건 | 완료 |

---

## 2. 결함별 조치 내역

### M1 — `manuscript_kr.md` 결론의 중복 문장·오서술 (중대)

- **지적**: 34–36행 결론이 37–39행에 거의 그대로 반복되고, 뒤 문장이 "10년 1인당 성장률과는 음의 연관(-0.014)이 관측되지 않습니다"라고 적어 저장 결과(점추정 −0.014, p=0.937로 0과 구분되지 않음)와 어긋남.
- **조치** (`manuscript_kr.md` §3 결론 셋째 문단):
  - 중복 문장("2022년 횡단면에서 R&D/GDP가 높을수록 … 관측되지 않습니다.")을 **삭제**.
  - 앞 문장을 저장 결과와 정확히 맞춘 문장으로 정비:
    "… R&D/GDP는 다섯 통제 후 첨단기술 수출 비중과 양의 연관(0.277 SD(95% CI 0.063~0.490, p=0.012, N=70))을 보입니다(단변량 0.320 SD). … 10년 1인당 실질 GDP 성장률은 단변량 0.062(p=0.425), 통제 후 -0.014(p=0.937)로, 점추정은 음수이지만 0과 구분되지 않습니다."
  - 방향어–부호 결속("양의 연관(0.277…")과 필수 문구 pin(`0.277 SD(95% CI 0.063~0.490, p=0.012, N=70)`)은 유지.
- **검증**: G6 한국어 감사 0 findings, G11 문서 레코드 32건/95검사 0 findings, G11 방향어(국문 2절) 0 findings. 국문 소수 토큰 77 → 73개(중복 문장 삭제 5개, 상태 줄 "8.0" 1개 추가).

### m1 — fig1(b) 범례 겹침 (경미)

- **조치** (`src/make_figures.py` `fig1()`): `ax2.legend(loc="lower center", ncol=2, …)` → `ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=4, frameon=False, fontsize=7)`로 축 아래 바깥에 배치.
- **재생성**: `python3 src/make_figures.py` → `figures/fig1_coverage.png`·`paper/figures/fig1_coverage.png` 동일 바이트, SHA-256 `ab6fc267d59625de3eafd7273df69f79667ca5531da49f0be3c820196466aaf3`(이전 `b042084e…`).
- **검증**: 육안 확인(하단 `GDP per capita` 막대와 분리), 재컴파일 PDF 6쪽 Figure 1에서도 겹침 없음. 나머지 그림 4개 바이트 불변.

### m2 — fig6(a) `+0.64` 라벨 잘림 (경미)

- **조치** (`src/make_figures.py` `fig6()`): `|v| ≥ 1.0`인 막대는 기존대로 막대 안 흰 글씨, `|v| < 1.0`인 짧은 막대는 부호를 포함한 라벨을 막대 끝 바깥 검은 글씨(`ha="left"`/`"right"`)로 배치.
- **재생성**: `figures/fig6_decomposition.png`·`paper/figures/fig6_decomposition.png` SHA-256 `24d223c14da06264582529aa6f3bb55a46e3a0a5e3c96a17a1a68fc2dffde6b3`(이전 `bc923578…`).
- **검증**: 육안 확인(`+0.64` 전체 표시, `+1.09`는 막대 안 유지), 재컴파일 PDF 15쪽 Figure 6에서도 확인.

### m3 — `RESEARCH_INDEX.json` ZIP 해시 불일치 (경미)

- **조치**: 최종 확정 파일로 `python3 src/build_package.py` 재실행(93엔트리) 후 실제 SHA-256을 `knowledge/RESEARCH_INDEX.json` S33 `validation.measured` 검증란에 기록.
  - ZIP: `90727d60db7807a57da4cd2db89b3d2e8d5255cf73d1edadc6b772e92cbe3570` (4,891,300 B, 93엔트리) — 이전 기록 `f6b1039f…` 대체.
  - PDF: `873ee18223d48529cf2a6183634e15c2c4d143392af83466cc9d1a6be2a7e167` (689,943 B, 17쪽) — 그림 수정으로 바뀐 값; `analysis_results.json` `ce1abccc…`·`bib_verification.json` `ab4868d3…`·`main.tex` `4f45f7c5…`·`macros.tex` `09e89a59…`·`refs.bib` `39aaea3d…`는 불변 확인.

### m4 — 게이트 변조 공백 보강 (경미, §7.3의 7건 중 핵심 항목)

| §7.3 # | 미탐지 유형 | 보강 내용 | 변경 파일 |
|---|---|---|---|
| 3, 4 | C5b 같은 패밀리 명세 치환, C27b 표 행 통째 스왑 | **G4 셀 의미 pin** `check_table_cell_pins`: 행 라벨과 열 위치로부터 각 셀에 있어야 할 정확한 매크로 집합을 유도하고, 각 매크로의 claim 경로가 라벨이 가리키는 모형의 결과 부분트리에 속하는지 확인. 모형 표 8종은 저장 모형 순서와 행 순서가 일치하는지도 pin. 16표 **173행·1,232셀** 전건 pin(미해결 행 0) | `src/check_numbers.py`, `tests/test_semantic_pins.py` |
| 2 | C24b `README.ko.md` 방향어 반전 | **방향어–부호 결속 확장**: `check_direction_words(..., docs=…)`가 `README.ko.md`(한국어 방향어–인접 부호 수)와 `README.md`(영어 방향어–인접 수)까지 검사. main.tex 4절 + `manuscript_kr.md` 2절 + `README.ko.md` 1절 + `README.md` 1절 | `src/check_numbers.py`, `tests/test_semantic_pins.py` |
| 5, 7 | C10b 국문·C9b 영문 인과 주장(수출·특허·논문) | **인과 린트 결과명사 확장**: `CAUSAL_EN` 결과명사에 `exports|patents|articles`, `OUTCOME_KR`에 `수출|특허|논문` 추가. 현재 원고·요약문 0 findings 유지 | `src/empirical_checks.py`, `tests/test_empirical_checks.py` |
| 6 | C16b `main.tex` 산문 매크로 의미 치환 | **산문 핵심 매크로 문맥 pin** `MAIN_TEX_CONTEXT_PINS`: 초록 6문장·§3 2문장·§4 2문장·§5 2문장·§7 5문장, 총 **17문장**의 매크로 순서 목록을 저장 결과 설명과 1:1로 고정 | `src/check_numbers.py`, `tests/test_semantic_pins.py` |

- **음성 대조 테스트 5건**(`pytest -q tests`에 포함): 같은 패밀리 bivariate↔main 셀 교환 및 단일 매크로 치환 검출, `tab_cs_main`·`tab_panel_fe` 행 통째 스왑 검출, README.ko·README.md·manuscript_kr 방향어 반전 검출, 인과 린트 `exports/patents/articles`·`수출/특허/논문` 양성/음성 대조, 초록 패널 문장 `\SfPFHtRdMain{}\,pp`→`\SfPFHtPatMain{}\,pp` 치환 검출.
- **남은 잔여 위험(정직 기록)**: §7.3-1 C14b(풀 소속 국문 소수 0.253→0.254 문맥 치환)와 전 파이프라인을 문서까지 정합하게 다시 쓰는 원자료 변조(§7.3 참고)는 이번 보강 범위 밖의 잔여 위험으로 남는다. 전자는 저장값 0.253 반올림 0.2539…를 0.254로 바꾸는 변조로 G6/G11 소수 풀 검사만으로는 막을 수 없다.

---

## 3. 상태 동기화

- `README.md`·`README.ko.md`: 상태 문단과 검증 상태표의 독립검증 행을 "라운드 1 완료 — 8.0/10, 조건부 보류, M1·m1–m4 정정·보강 완료, 2차 재감사 대기"로 갱신(기준일 2026-12-25 → 2026-12-26).
- `manuscript_kr.md`: 상단 상태 줄 동기화(`analysis_results.json` SHA-256 토큰과 게이트 지표 줄은 유지).
- `AUDIT_CHECKLIST.md`: 독립검증 절을 라운드 1 완료·정정 완료·2차 재감사 대기로 갱신, 교훈 참조 범위 L-203~L-236, 보강 게이트 항목 추가.
- `knowledge/LESSONS_LEARNED.md`: 공통 적용 교훈 2건 추가 — **L-235**(방향어 게이트는 부호만 보므로 부정어·중복 결론 문장을 놓침; 부정 술어 거부·결론 pin·요약문 방향 결속), **L-236**(행 패밀리 접두사만으로는 같은 패밀리 명세 치환·행 통째 스왑을 못 봄; 셀별 정확한 매크로 집합·경로 부분트리·정준 행 순서 pin).
- `knowledge/RESEARCH_INDEX.json` S33 항목: ZIP·PDF 해시 갱신, 라운드 1 검증 보고서·대응서 기록, `validation.measured`/`not_run`/`open_gaps`/`artefacts`/`updated`(2026-12-26·2026-12-26) 갱신, `status_note`의 검증 상태 문구 갱신, 국문 소수 수 77→73 반영.

---

## 4. 변경 파일 목록

| 파일 | 성격 |
|---|---|
| `manuscript_kr.md` | M1 정정, 상태 줄 동기화 |
| `src/make_figures.py` | m1·m2 그림 코드 |
| `figures/fig1_coverage.png`, `paper/figures/fig1_coverage.png` | m1 재생성 |
| `figures/fig6_decomposition.png`, `paper/figures/fig6_decomposition.png` | m2 재생성 |
| `paper/main.pdf` | 그림 반영 재컴파일(TeX 경고 0, 17쪽) |
| `paper/main.log` | 재컴파일 로그(G8용, ZIP 제외) |
| `src/check_numbers.py` | G4 셀 pin·행 순서 pin, 문서 방향어 확장, main.tex 문맥 pin, docstring |
| `src/empirical_checks.py` | 인과 린트 결과명사 어휘 확장(연구 로컬 사본만; platform 사본 무수정) |
| `tests/test_semantic_pins.py`, `tests/test_empirical_checks.py` | 음성 대조 5건 추가(58→63 passed) |
| `README.md`, `README.ko.md`, `AUDIT_CHECKLIST.md` | 상태 동기화 |
| `global_rd_innovation_gap_package.zip` | 최종 재빌드(93엔트리) |
| `audit_response.md` | 본 문서(신규, ZIP·패키지 제외) |
| `knowledge/RESEARCH_INDEX.json` (S33), `knowledge/LESSONS_LEARNED.md` (L-235, L-236) | 저장소 지식 갱신 |

무수정 확인: `data/raw/` 전체, `data/processed/` 전체, `src/analysis.py`, `src/build_data.py`, `src/build_tables.py`, `paper/main.tex`, `paper/macros.tex`, `paper/refs.bib`, `paper/tables/`, `results/analysis_results.json`, `results/macro_claims.json`, `results/bib_verification.json`, `independent_verification_report.md`.

---

## 5. 재검증 게이트 결과 (정정본, 2026-12-26)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 그림 재생성 | `python3 src/make_figures.py` | 6개 PNG, `figures/`↔`paper/figures/` 6/6 바이트 동일 |
| PDF | `SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` (`paper/`) | **17쪽**, exit 0, Overfull/Underfull·LaTeX Warning 0, SHA-256 `873ee182…` (689,943 B) |
| 패키지 | `python3 src/build_package.py` | 93파일, 4,891,300 B, SHA-256 `90727d60…`, `testzip()` None, 폴더와 93/93 바이트 동일 |
| 단위 테스트 | `python3 -m pytest -q tests` | **63 passed** (58 + 음성 대조 5) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches, 0 findings)** — G1–G11 전부 0. G4 173행·1,232셀 pin, G5 문맥 pin 17문장, G11 레코드 32건/95검사, 방향어 EN 4 + KR 2 + README.ko 1 + README.md 1, 매크로 1,241·표 16·그림 6·PDF 17쪽·10.0 pt·최소 긴 줄 7.97 pt·G9 93엔트리 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS 22/22**(DOI 16, URL 6), errors 0; `bib_verification.json` `ab4868d3…` 불변 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **PASS** — vacuous 0, 상태 문구 0 불일치, 그림 0, 개인정보/경로 스캔 0건 |
| 불변 확인 | SHA-256 | `results/analysis_results.json` `ce1abccc…`(동일), `independent_verification_report.md` `60a25b21…`(동일) |

---

## 6. 다음 단계

1. 정정본 전체(`90727d60…` ZIP 기준)에 대한 **2차 독립 재감사**(작성·수정에 관여하지 않은 별도 에이전트, 격리 사본) — M1·m1–m4 조치 확인과 보강 게이트의 적대적 재시험, 잔여 위험(C14b·완전 정합 변조)의 처리 결정.
2. 2차 재감사 통과 후에만 `docs/` 카드·논문 페이지 갱신과 `git commit`/`push`(규칙 4·9).
