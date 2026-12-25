# 제3자 독립 검증 보고서 — Study 32 (2026-12-global-trade-concentration-shocks)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 작성·공유하지 않음).
**검증일**: 2026-12-25 (KST)
**대상**: `TH-Lab/studies/2026-12-global-trade-concentration-shocks` (Study 32, `S32`; 저자 측 2026-12-25 상태)
**격리 사본**: 저장소 밖 작업 영역(`.audit-s32/`)에 연구 폴더와 저장소 골격(`knowledge/`·`platform/`·`docs/`·`tests/`)을 복사한 격리 사본에서만 재실행·재유도·적대적 변조 시험을 수행했다. 비공개 패턴 파일(`.thlab_private_patterns.txt`)과 `.git`은 사본에 복사하지 않았고(개인정보 스캔은 환경변수로 원본 패턴 파일 **경로만** 읽기 전용으로 참조), 데이터·분석의 독립 재계산에는 연구 `src/`의 어떤 모듈도 import하지 않았다(연구 `src/`는 게이트 재실행에만 그대로 실행). 원본 연구 폴더 파일 96개의 SHA-256을 감사 전·후로 대조해 **전부 불변**임을 확인했다(보고서 작성 후 97개 = 원본 96 + 이 보고서 1). `git commit`/`push` 없음, `docs/`·`knowledge/`(`RESEARCH_INDEX.json`·`LESSONS_LEARNED.md`)·`platform/` 수정 없음. TH-Lab 안에 새로 쓴 파일은 이 보고서 하나뿐이며, 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 들어 있어 패키지 ZIP·게이트 상태를 바꾸지 않는다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.0 / 10** |
| 판정 | **조건부 보류** — 아래 **M1**(README.md·README.ko.md·manuscript_kr.md·`knowledge/RESEARCH_INDEX.json`의 패널 민감도 수치 2개가 저장 결과와 다름)과 경미 m1–m4를 정정한 뒤 공개 가능. 영문 원고(PDF)의 수치 자체는 정확하다 |
| 치명 (C) | **0건** |
| 중대 (M) | **1건** (M1, §8) |
| 경미 (m) | **4건** (m1–m4, §8) |
| 데이터 무결성 | **매니페스트 26/26 일치**(SHA-256·바이트, 42,112,826 B). 실시간 재조회: World Bank WDI 20지표 + 국가 메타데이터 + 지표 정의 **22/22 응답 바이트 동일**, UN Comtrade 보고국 목록 바이트 동일, Comtrade HS2 2008·2019·2022 3개년 132배치 재조회 **행 불일치 0**(14,308 / 15,018 / 14,675행). 실패·미사용 출처 3건 그대로 재현, 코드·자료 어디에도 미사용. 가공 표 독립 재구성 **셀 불일치 0** |
| 1차 출처(실시간) | **일치** — 26개 원자료 전건이 manifest와 1차 출처 양쪽에 맞음 |
| 재실행 재현성 | **일치** — `build_data.py` → `data/processed/*.csv` 5개 + `data_inventory.json`, `analysis.py` → `results/analysis_results.json`(SHA-256 `87657cea…`), `build_tables.py` → `macros.tex`·표 14개·`macro_claims.json`, `make_figures.py` → PNG 6개, **전부 바이트 동일**. Tectonic(`SOURCE_DATE_EPOCH=1798156800`) 재컴파일 PDF **바이트 동일**(`039538e0…`, 701,620 B, 16쪽, 경고 0), ZIP 재빌드 **바이트 동일**(`24fe185e…`, 5,639,732 B) |
| 독립 재계산 (연구 코드 미사용) | **불일치 0** — 횡단면 38모형×6사양(HC1) 14,295항목, 패널 8 + HHI 2모형(bivariate·main·balanced·excl_extreme) 2,047항목, 비선형 12쌍(이차·hinge·사분위) 3,052항목, 식량vs연료 8모형 1,453항목, 유형 195항목, 격차 분해 4종 288항목 = **21,330항목** + 커버리지·기술통계 **1,484항목**, 합계 22,814항목 (허용 상대오차 1e-7) |
| 단위 테스트 | **36 passed** (2.70 s, 격리 사본) |
| 수치 감사 | **PASS (0 mismatches, 0 findings)** — G1–G11 전부 0. 매크로 **1,278**(정의·주장·사용 3자 일치), 표 14, 그림 6, PDF 16쪽·주 폰트 10.0 pt·8 pt 미만 긴 줄 최소 7.97 pt·표 지배 쪽 3·로그 경고 0, 국문 소수 31개 풀 소속, 원자료→가공 재유도 151,032+6,293+2,515+4,557+1,302셀, ZIP 90엔트리 |
| 문헌 검증(live) | **PASS 25/25** (Crossref DOI 20 + URL 5, cited 25, uncited 0, errors 0). 실시간 재실행 기록이 저장본과 **완전 동일** |
| LaTeX | Tectonic 0.17.0 **16쪽**, exit 0, Overfull/Underfull·LaTeX Warning·미정의 참조 0. `SOURCE_DATE_EPOCH=1798156800`에서 원본과 **바이트 동일** |
| 패키지 ZIP | **90개 엔트리**, 정렬, 단일 접두, `testzip()` None, 폴더와 **90/90 바이트 동일**, 캐시·비공개 파일·로그 없음, SHA-256 `24fe185e…` |
| 저장소 감사 | `audit_repo.py --skip-tests`(격리 사본, 비공개 패턴 포함) → S32 관련 오류 **0**, vacuous 0, 논문 상태 0, 그림 0, 상태 문구 0, docs 검증 OK, 개인정보/경로 스캔 **0건**(text 133 / pdf 33 / zip 엔트리 5,416). 격리 사본에 타 연구가 없어 RESEARCH_INDEX의 타 연구 경로 오류만 남음(S32 오류 0) |
| 적대적 변조 시험 | 합계 **47건 중 37건 탐지(78.7%)**, 미탐지 10건. **비밀봉(파일만 변조) 35/35 탐지(100%)**이나 그중 9건은 ZIP 바이트 대조(G9)에만 걸림. **밀봉(변조 후 ZIP/PDF 재빌드·해시 갱신) 12건 중 2건 탐지(16.7%)** — 미탐지 10건은 §7.3 |
| 공개 가능 여부 | **조건부 보류** — 데이터·분석·PDF·패키지는 전 계층에서 독립 재현됐으나, 요약 문서 3개와 `RESEARCH_INDEX.json`이 저장 결과와 다른 패널 수치(-0.181/-0.095)를 싣고 있다(M1). 영문 원고는 -0.2366/-0.1249로 정확하므로 정정은 문장 수정 + ZIP 재빌드로 끝난다 |

한 줄 요약: **원자료 26개 파일이 실시간 1차 출처와 바이트·행 단위로 일치했고(실패·미사용 3건 그대로 재현), 가공 표 재구성·독립 재계산 22,814항목 불일치 0·36개 테스트·수치 감사 0 findings·문헌 live 25/25·16쪽 Tectonic·ZIP 90/90·저장소 감사 개인정보 0이 격리 사본에서 모두 재현됐다. 다만 README.md·README.ko.md·manuscript_kr.md·RESEARCH_INDEX.json의 균형패널/극단값 제외 계수가 저장 결과(-0.2366/-0.1249)가 아닌 -0.181/-0.095로 남아 있어(M1) 정정이 필요하고, 게이트는 밀봉된 의미 변조(방향 반전·표 행 매크로 치환·동값 경로 치환 등) 10건을 놓쳤다(§7.3).**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 매니페스트 무결성 | 독립 스크립트로 `data/manifest.json` 26개 항목 대조 + 디스크 파일 목록 대조 | **26/26 일치** — SHA-256·바이트, 총 42,112,826 B(42.1 MB); 목록 밖 파일·누락 파일 0; 타임스탬프 없음 |
| 가공 재생성 | `python3 src/build_data.py` | `panel.csv`·`cross_section.csv`·`hhi.csv`·`coverage_lag.csv`·`economy_coverage.csv` + `data_inventory.json` **바이트 동일** |
| 분석 재실행 | `python3 src/analysis.py` | SHA-256 `87657ceac92012de5a7f72cf2ccbd18d128a204436d99939a9afc13acd558af4`, 재실행 전후 **바이트 동일** |
| 표 생성 | `python3 src/build_tables.py` | `paper/macros.tex`(1,278 매크로)·표 14개·`results/macro_claims.json` **바이트 동일** |
| 그림 재생성 | `python3 src/make_figures.py` | PNG 6개 **바이트 동일**, `figures/`↔`paper/figures/` 6/6 동일 |
| 단위 테스트 | `python3 -m pytest -q tests` | **36 passed** (2.70 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — G1 vacuous 0 / index 0 / figures 0 / privacy 0 / falsy-zero 0 / causal lint EN 0 / KR decimal 0; G2 26파일 / G3 1,278 매크로·주장·사용 / G4 14표 / G5 산문 소수 0 / G6 국문 소수 31 / G7 151,032+6,293+2,515+4,557+1,302셀 / G8 16쪽·10.0 pt·최소 긴 줄 7.97 pt·표 지배 3·로그 경고 0 / G9 90엔트리 / G10 분석 재실행 동일·그림 재생성 동일·bib 해시 결속 / G11 문서 4·토큰 20쌍 전부 covered |
| 문헌 live | `python3 src/verify_bib.py` | **PASS**, 25/25 matched (DOI 20, URL 5), cited 25, uncited 0, errors 0; 재생성 `bib_verification.json`이 저장본과 **완전 동일**, `inputs` 해시가 현재 `refs.bib`·`main.tex`와 일치 |
| LaTeX | `SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` (`paper/`) | **16쪽**, exit 0, 경고 0; 본문 56,822자; 재컴파일 PDF **바이트 동일**(`039538e0…`) |
| ZIP | 독립 재개방 + `build_package.py` 재빌드 | **90엔트리**, 정렬, 단일 접두 `2026-12-global-trade-concentration-shocks/`, `testzip()` None, 폴더와 **90/90 바이트 동일**, 재빌드 ZIP **바이트 동일**(`24fe185e…`) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (격리 사본, 비공개 패턴 활성) | S32 관련 오류 0; vacuous 0 / 상태 0 / 그림 0 / 상태 문구 0 / docs 검증 OK / 개인정보·경로 스캔 **0건**(text 133, pdf 33, zip 엔트리 5,416). 격리 사본에 없는 타 연구 경로만 RESEARCH_INDEX 오류로 남음(S32 항목 오류 0) |
| 원본 불변 | 감사 전후 96개 파일 SHA-256 대조 | **동일(96/96)**, `git commit`/`push` 없음 |

**참고(변조 시험 운용)**: 변조는 매번 원본 상태로 되돌린 격리 사본에서 `check_numbers.py --json`만 실행해 탐지 여부를 측정했다. "비밀봉"은 파일만 바꾼 상태, "밀봉"은 변조 뒤 `build_package.py`(및 필요 시 Tectonic 재컴파일·`bib_verification.json` 입력 해시·manifest 해시 갱신)까지 마쳐 G9(ZIP)·G10(bib 해시)·G2(manifest) 같은 바이트 지문을 일부러 해제한 상태다.

---

## 3. 원자료·실시간 1차 출처 검증

### 3.1 매니페스트와 실시간 재조회
- `data/manifest.json` **26개 항목 26/26 SHA-256·바이트 일치**, 총 **42,112,826 B**. 디스크의 `data/raw/` 파일 26개와 목록이 정확히 같고, 목록 밖·누락 파일 0. 레코드 수(WDI 지표별 7,980, Comtrade 14,308/15,018/14,675, reporters 256, 국가 296, 지표 정의 20)도 원자료와 일치.
- **World Bank WDI 20지표**: `api.worldbank.org/v2/country/all/indicator/{code}?format=json&date=1995:2024&per_page=20000`을 검증일에 다시 호출 — **20/20 HTTP 200 + 응답 바이트가 원자료 JSON과 완전 동일**(예: `NE.TRD.GNFS.ZS` 1,669,538 B, `TM.VAL.FOOD.ZS.UN` 1,874,808 B, `FP.CPI.TOTL.ZG` 1,842,238 B). `country?format=json&per_page=400`(113,954 B, `c9acf393…`), `/indicator/{id}` 20개로 재구성한 `indicator_definitions.json`(16,759 B, `19a01fb5…`)도 **바이트 동일**.
- **UN Comtrade**: 공개 보고국 목록 `Reporters.json`(81,182 B, `e4e1114a…`) **바이트 동일**. HS2 수출(2008·2019·2022)은 원자료와 같은 방식(보고국 5개씩 44배치, `partnerCode=0&cmdCode=AG2&flowCode=X`, 배치 간 1 s 간격)으로 3개년 **132배치 전부 재조회(HTTP 200)** — 2008 **14,308행**, 2019 **15,018행**, 2022 **14,675행**이 저장 원자료와 **행 단위로 완전 동일**(보고국·HS2 장·primaryValue 불일치 0, 배치별 행 수 불일치 0).
- 원자료 26개는 20 WDI + 지표 정의 + 국가 메타데이터 + Comtrade 보고국 + Comtrade 3개년으로 구성되어 있고 실패·미사용 출처 파일은 없다.

### 3.2 실패·미사용 출처 3건 재현·미사용 확인
| ID | 기록 | 검증일 실시간 재현 |
|---|---|---|
| `wits:API:V1` | HTTP 403, 빈 본문 | **HTTP 403, 본문 0 B** — 그대로 재현 |
| `imf:DataMapper:NGDP_RPCH` | 첫 시도 403, 후속 200(미사용) | **HTTP 200**, 유효 JSON(`{"values":{"NGDP_RPCH":{"SDN":…}}`) — "후속 200"과 일치. 첫 시도 403은 과거 기록으로 독립 재현 불가 |
| `wb:TX.CONC.IND.XQ` | HTTP 200, 1,080레코드, 217개 실경제 관측치 없음 | **HTTP 200**, `total:1080`, `lastupdated:2013-02-22`; 217개 실경제 비결측 **0건**(비결측 935건은 모두 국가코드가 빈 집계 항목) |

세 출처는 `src/fetch_data.py`의 탐침 정의와 `check_numbers.py`의 기록 검사 문구에만 등장하고, `src/build_data.py`·`analysis.py`·`data/processed/`·`paper/` 어디에서도 값으로 쓰이지 않는다(코드 검색 확인, `data/raw/`에 해당 파일 없음). 어떤 값도 대체·보간되지 않았다.

### 3.3 가공 표의 독립 재구성 (연구 `src/` 미사용)
원자료에서 문서화된 규칙(실경제 = 지역 보유 217개, 경계 규칙은 불가능 값만 결측, HHI = HS2 01–97장, 99장 제외, xr_depr = 100·Δln fx, 보고 지연 = 2024 − 최신 연도)을 별도 스크립트로 다시 구현해 `data/processed/`와 대조했다.

- **실경제 217**, 패널 **5,208행**(2000–2023), 횡단면 **217행**, HHI **503행**(2008 167 / 2019 170 / 2022 166), 지연표 **4,557행**(217×21), 경제 커버리지 **217행** — 행 수 전부 일치.
- **패널 셀 151,032개**(5,208행 × [WDI 20 + log 2 + xr_depr + 합성 2 + HHI 파생 4]) **불일치 0**; **횡단면 6,293셀 불일치 0**이며 패널 2022 부분집합과 완전 동일; **HHI 2,515셀 불일치 0**(상위 장 포함); **지연표 4,557행 불일치 0**; **커버리지 핵심 완비 플래그 불일치 0**(완비 123/217 = 56.7%; 고소득 53/86 = 61.6%, 중상위 39/59 = 66.1%, 중하위 25/47 = 53.2%, 저소득 6/25 = 24.0%; 2022 HHI 보유 166/217 = 76.5%, 인구 가중 91.3%; HHI 오래됨/없음 51).
- **HHI 정의 확인**: 2022 원자료에서 99장 행 341개를 제외(01–97장만), 음수·결측 0, 보고국 코드가 중복 매핑된 ISO 11쌍(USA 841/842 등) 중 **실제 자료가 있는 코드는 ISO당 1개**여서 "큰 총액 유지" 규칙이 최종 자료를 바꾸지 않는다는 원고 서술과 일치.
- **정상 0값**: 경계 규칙으로 제거된 레코드는 원고대로 8건(식량 수출 2, 공제 수출 1, 투자 5). 원자료의 0값은 패널(2000–2023)에 **221셀 보존**(무역개방도 12, 수출/수입·GDP 12×2, GDP 성장 5, 연료 수출 155, 투자 23, 공제 수출 1, 식량 수출 1)이고, 연구가 보고한 0값 셀 169개(6개 변수)와 정확히 같다. `if not v`류 falsy-0 누락 패턴은 G5 AST 게이트 0건이며 수동 확인에서도 모든 필터가 `is None` 비교를 쓴다.

---

## 4. 독립 재계산 (연구 코드 미사용)

방법: `src/`의 어떤 모듈도 import하지 않고 numpy·scipy만으로 OLS/HC1(`(n/df)(X'X)⁻¹(Σe²xx')(X'X)⁻¹`), 양방향 평균제거(교대투영 자체 구현), 국가 군집 CR1(`G/(G−1)·(n−1)/(n−k_eff)`, `k_eff=k+흡수 FE`, df=G−1), z-표준화(ddof=1), 이차항·중앙값 hinge(그래디언트 델타법 CI), 오아사카–블라인더를 처음부터 구현해 `results/analysis_results.json`과 대조했다. 대조 스크립트는 `.audit-s32/indep_data.py`(가공 재구성), `indep_analysis.py`(핵심 분석), `indep_cov2.py`(커버리지·기술통계)에 있다.

| 블록 | 규모 | 대조 결과 |
|---|---|---|
| 횡단면 연관(HC1) | 38모형 × 6사양(bivariate·income·exchange·main·main_excl_extreme·fiscal) × {n·df·r2·estimate·se·t·p·CI·raw·pp/10pp·VIF·계수·extreme_info} = **14,295항목** | **불일치 0** |
| 패널 2원 FE(CR1) | 8 연간 모형 + 2 HHI 웨이브 모형 × {main·bivariate·balanced·excl_extreme·n·국가수·연수·흡수 FE·within R²·SD·SD당} = **2,047항목** | **불일치 0** |
| 비선형(이차·hinge·사분위) | 12쌍 × {b1·b2·전환점·SE·CI·p·범위 여부·기울기·격자 41점, knot·below·change·above, 사분위 4개} = **3,052항목** | **불일치 0** |
| 식량 vs 연료 | 8모형 × {food·fuel·difference의 estimate·se·t·p·CI, 단독 조정 모형, n·df·r2} = **1,453항목** | **불일치 0** |
| 유형(타이포로지) | 4집단 × 요약 5변수 + 문턱값 3 + 대비 2 = **195항목** | **불일치 0** |
| 격차 분해 | 오아사카 4종(소득/취약 × 물가/성장) × {gap·explained·unexplained·CI·p·share·구성 7개} = **288항목** | **불일치 0** |
| 커버리지·기술통계 | 21계열 지연·HHI 커버리지·세계/소득군/지역 2022 요약·패널 요약 = **1,484항목** | **불일치 0**(내 부분 dict에 없는 19키는 비교 생략, 실제 불일치 아님) |

핵심 수치 재계산 결과(모두 저장값과 일치): 2022 식량·물가 main −0.0511 [−0.161, +0.058] p 0.353 N 124; 2022 무역개방도·물가 bivariate −0.1643 p 0.037 → main +0.0082 p 0.915; 재정 확장 1차산품 수출 +0.2257 p 0.0067, 연료 −0.1314 p 0.0671 (N 91); 2008 물가 1차산품 수출 +0.2189 p 0.0260, HHI +0.2751 p 0.0109, 성장·식량 소득 통제 −0.2294 p 0.0016 (main −0.1304 p 0.0738); 2009 물가 식량 −0.1855 p 0.0613 (재정 −0.2442 p 0.0451), 1차산품 +0.2368 p 0.0336; 2019 HHI 물가 p 0.161, 성장 p 0.571; 2020 8모형 p 0.187–0.870. 패널: 무역개방도→물가 +0.0553 [0.0060, 0.1046] p 0.0281(SD당 3.16 pp), →성장 +0.0356 [0.0212, 0.0500] p<0.001(SD당 2.02 pp); 식량→성장 bivariate −0.1582 p<0.001, main −0.0681 p 0.179, **balanced −0.2366 p 0.001 (n 2,160, 90개국)**, **excl_extreme −0.1249 p 0.008 (n 2,891)**; HHI 패널 물가 −0.00043 p 0.694(N 379), 성장 +0.00077 p 0.194(N 387). 비선형: 2008 식량·물가 전환점 14.64%, knot 10.58, 변화 −0.6882 p 0.022; 2009 연료·물가 전환점 14.83, knot 13.23, 변화 +0.5838 p 0.001; 2020 무역개방도·성장 knot 71.92, 아래 −0.1323 p<0.001, 변화 +0.1394 p 0.0005. 식량vs연료 2009 물가 차이 −0.2348 p 0.071 (식량 −0.170, 연료 +0.064). 유형: both 11개국 7.88%/6.28%, neither 93개국 12.20%/3.77%, fuel-only 30개국 16.06%. 격차 분해: 소득 물가 격차 −11.83, 설명 −9.63(81.4%, p 0.0042, 경상수지 −6.37=53.9%), 취약 물가 격차 +7.49, 설명 +2.77(37.0%, p 0.4458), 미설명 +4.72 [−2.45, 11.88].

구현 세부도 일치: HC1은 `n/(n−k)` 배율, CR1은 `G/(G−1)·(n−1)/(n−k_eff)`(흡수 FE = 국가수+연도수−1), hinge "위" 기울기 = b1+b2 델타법 CI, 전환점 SE는 그래디언트법, 표준화는 ddof=1. **판정: 분석 계층의 수치·정의·방향은 전부 재현된다. 불일치 0.**

---

## 5. 인쇄 원고·국문 요약·표 감사

### 5.1 확인된 정합 (문제 없음)
- **PDF 16쪽, 56,822자**. 표 14개 전부 `\input`·참조되고 렌더링됨. 매크로 **1,278개 전부**가 `main.tex`/표에서 사용되고 `macro_claims.json`과 이름·값이 일치; 1,251개 경로 주장은 결과 경로를 독립 재계산해 **불일치 0**, 리터럴 주장 27개(`literal:…`)도 전수 확인 — 순위 이름 7개(`coverage.rankings`: food_stale_top=Low income, food/fuel/HHI median top, inflation top/bottom 등 모두 일치), 2022 제외 수 6/7/11/14/14(`extreme_info.n_excluded`), `p<0.001` 8건(실제 p 최대 0.00051), 경계 제거 8건, 0값 6건 등 **전부 정확**했다.
- **표 값 대조**: Table 1(출처·레코드), 2(보고 상태), 3(소득군 커버리지), 4(2022 중앙값), 6(2022 횡단면), 7(단계 통제), 8(충격연도 횡단면)을 결과 JSON과 대조해 표 행·열·부호·단위(pp/pp, pp per 10 pp, SD) **불일치 0**. 2008 식량·물가 역U자, 2009 연료·물가 U자, 2020 무역개방도 71.9% 꺾임, 2022 이차·hinge 비유의(최소 p 0.0507, 원고의 "marginal" 서술과 부합) 모두 저장값과 일치.
- **방향어·인과 어휘**: 영문 원고의 "positively/negatively associated", "negative … after controls", "attenuates", "strengthens in the balanced panel", "flattens above", "highest/lowest" 등 방향 서술을 저장 부호·순위와 대조해 **일치**. 인과 어휘는 영·한 린트 0건이고 수동 스캔에서도 "no causal effect is identified", "not causal mediation", "descriptive" 같은 부정·한정 문장 외에 인과 동사가 없다. "강한 연관은 2008–09에 집중"도 유의 모형 분포(2008 12, 2009 11, 2020 1, 2022 2)와 부합.
- **초록·본문 핵심 수치**: 217·26파일 42.1 MB·503·80.2%(174)·94.4%·67.3%(146)·76.5%(166)·91.3%·14/25(56.0%)·73.3%·85.1%·123(56.7%)·61.6%·24.0%·−0.051 [−0.161, 0.058] p 0.353·−0.164→+0.008·+0.226/−0.131·+0.219/+0.275/−0.229·−0.185/−0.244/+0.237·0.055/0.036·−0.158/−0.068/−0.2366/−0.1249·14.6/10.6/−0.6882·14.8/13.2/+0.5838·71.92/−0.132/+0.1394·−0.235 p 0.071·7.88/6.28·12.20/3.77·16.06·−11.83(−9.63, 81.4%, p 0.004)·+7.49(37.0%, p 0.446, 미설명 4.72) — **전부 결과 JSON과 일치**.
- **국문 요약**: 상태 SHA 토큰 `87657cea…`가 실제 `results/analysis_results.json` 해시와 일치. 핵심 소수·단위·방향 서술(80.2/67.3/76.5/91.3/56.7/24.0/61.6/66.1, 0.055/0.036, 14.6/14.8/71.9, 7.9/6.3/12.2/3.8/16.1, 11.8/81.4/7.5/37.0/4.7) 전부 일치. 인과 린트 0, "0이 아니라 가려진 사실" 취지의 문장은 한정 표현으로 유지.
- **한계·투명성 서술**: 관찰적 연관·비인과, Comtrade HS2·2년 지연, 38모형 다중검정, 재정 표본 축소, 저소득국 표본 취약, 정책 반사실 미실행, 제3자 검증 미실행(작성 시점 기준) 어느 것도 과장·누락 없음.

### 5.2 발견된 불일치 (상세는 §8)
- **M1**: README.md(39–40행), README.ko.md(35행), manuscript_kr.md(40–41행), `knowledge/RESEARCH_INDEX.json`(S32 `key_numbers`의 "Panel two-way fixed effects" 항목)이 패널 식량수입→성장의 **균형패널 계수를 −0.181**, **극단값 제외 계수를 −0.095**로 적고 있다. 저장 결과(`panel_fe.models[4].balanced.estimate` = **−0.2366**, `excl_extreme.estimate` = **−0.1249**)와 원고 PDF("balanced panel (−0.2366, p = 0.001) … excluded (−0.1249, p = 0.008)")는 정확하다. 독립 재계산도 −0.2366(p 0.001, n 2,160, 90개국)·−0.1249(p 0.008, n 2,891)로 저장값을 확인했다. p값(0.001, 0.008)과 부호·결론은 같지만 계수 크기가 약 23%·24% 어긋난다.
- **m1**: manuscript_kr.md 5행 "게이트: **1300** 매크로" — 실제 매크로는 **1,278개**(`macros.tex` `\newcommand` 1,278, G3_info `n_macros`=1,278). `RESEARCH_INDEX.json` S32 `method`의 "1,300 bound macros"도 같은 반올림 표기.
- **m2**: PDF에 "**p =< 0.001**"이 **10곳** 인쇄됨(초록 2곳 포함). `$p=\Sf…P$`에 매크로 값 `<0.001`이 들어가 "=<"로 조판된다("p < 0.001"이 맞음).
- **m3**: README.md 54행 "only 37.0% is accounted for (**0.446**, p=0.446)" — 설명량 2.77 pp가 아니라 p값 0.446을 한 번 더 적은 중복 오기(PDF·국문 요약은 정상).

---

## 6. 그림 6개 점검 (직접 열람 + 재생성 검증)

그림 6개는 `make_figures.py` 재실행으로 **바이트 동일** 재생성됐고(6/6), `figures/`↔`paper/figures/` 6/6 동일하며, 모든 좌표가 결과 JSON 필드에서 파생된다(하드코딩 없음). 육안 점검:

- **fig1**: (a) 8개 계열 누적 막대(207→217 범위), (b) 2022 HHI 보유율 63/86·49/59·40/47·14/25, (c) 핵심 완비 53/86·39/59·25/47·6/25 — 모두 결과와 일치; 제목 잘림 없음(원 제목 전체 표시 확인).
- **fig2**: (a) 75백분위 점선(19.2, 23.2), (b) 소득군 HHI 상자, (c) 소득군 중앙값 10.7/14.9, 14.6/17.7, 16.9/19.3, 15.2/20.8 — 결과와 일치.
- **fig3**: (a) 2022 10모형 main, (b) 2008·2009·2020 10개 추정치 — 점·CI가 결과와 일치, 색 구분 정상.
- **fig4**: 2008 식량(역U, 전환점 14.6·knot 10.6)·2009 연료(U, 전환점 14.8·knot 13.2) 곡선과 사분위 평균 4점 — 결과와 일치.
- **fig5**: (a) 식량−연료 차이 8개(2009 물가 −0.235, 2022 물가 −0.047·성장 +0.122 등), (b) 유형별 평균 7.9/6.3·10.3/5.7·16.1/6.4·12.2/3.8 — 결과와 일치.
- **fig6**: (a) 소득군 격차 −11.8 pp, 설명 −9.6(81%), (b) 수입 노출 격차 +7.5 pp, 설명 +2.8(37%). 막대 라벨(예: Current account −6.4, Unexplained −2.2 / +4.7)과 하단 요약 텍스트가 겹치거나 잘리지 않았고, **Unexplained** 막대는 양 패널 모두 맨 아래 행에 적절한 간격으로 놓였다(캡션의 "shown at the bottom of each panel" 서술과 일치).

---

## 7. 적대적 변조 탐지 시험

### 7.1 설계
격리 사본을 매 건 원상 복구한 뒤 변조 → `check_numbers.py --json` 실행으로 탐지 여부를 측정했다(47건). 범주: 원시 수치(A), 가공 자료(B), 결과·주장·매크로·표·PDF·ZIP·문헌(C), 산문·국문·문서(C13–C23), 밀봉 재빌드 변형(C*b·D), 전체 파이프라인 정합 변조(D1·D2).

### 7.2 결과 요약
- **합계 37/47 탐지(78.7%)**, 미탐지 10건.
- **비밀봉 35/35 탐지(100%)**: 값을 바꾸면 G2(manifest)·G7(재유도)·G3(주장 값)·G8(PDF 주장 값)·G10(분석 재실행·bib 해시)·G4(표 리터럴)·G1(그림·vacuous·privacy·상태 SHA)·G5/G6(인과 린트)·G11(헤드라인 토큰) 중 하나 이상이 잡는다. 단 그중 **9건(B5, C4, C6, C9, C13, C16*, C17, C19, C20)은 ZIP 바이트 대조(G9)에만** 걸렸다(*C16은 0.097이 우연히 결과 풀에 있어 G6을 통과).
- **밀봉(변조 후 ZIP/PDF 재빌드·해시 갱신) 12건 중 2건 탐지(16.7%)**: 국문 소수 풀 밖 값(C16b, G6)과 cross_section 정합 재빌드(D2, G7)만 잡혔고, 10건이 미탐지.

### 7.3 미탐지 10건과 게이트 공백
| # | 변조 | 왜 통과했나 |
|---|---|---|
| 1 | **C4b** 주장 경로를 같은 값의 다른 필드로 치환(`blind_spot_summary.food_current_n`→`fuel_current_n`, 둘 다 146) + ZIP 재빌드 | G3은 "주장 값 = 경로 재계산 값"만 비교하고 의미 라벨을 보지 않는다; G10 계열 라우팅은 `SfX`·`SfPF`·`SfHP`·`SfNl`·`SfFf`만 확인 |
| 2 | **C5b** `main.tex`의 매크로를 다른 값의 매크로로 치환 + bib 해시 재동기화 + ZIP 재빌드 | G3은 매크로 "사용/정의 집합"만 봐서 양쪽 모두 다른 문장에서 사용 중이면 통과; 문장–매크로 문맥 pin 없음 |
| 3 | **C6b·C6c** `tab_cs_main` 식량 행의 main 매크로를 연료 main 매크로로 치환(+PDF·ZIP 재빌드) | G4는 리터럴 소수만, G3·G10은 값 결속만 봐서 표 행–매크로 패밀리 대조가 없다; 모든 주장 값이 PDF 다른 곳에 남아 G8도 통과 |
| 4 | **C13b** "positively associated with inflation"(2008 1차산품)을 "negatively"로 반전 + bib 해시·PDF·ZIP 재빌드 | 방향어–부호 일치 검사가 없다(영문 필수 문구 pin 5개와 테스트 pin 범위 밖) |
| 5 | **C17b** 국문 요약 "0.055pp"→"0.036pp"(다른 유효 결과, 풀 소속) + ZIP 재빌드 | G6는 소수 토큰의 "풀 소속"만 본다 |
| 6 | **C19b** README 비헤드라인 수치 "−0.068"→"−0.069" + ZIP 재빌드 | G11은 5개 헤드라인 토큰(80.2·67.3·76.5·56.7·24.0)만 pin — **M1의 −0.181/−0.095가 지금까지 통과해 온 직접적 이유** |
| 7 | **C20b** `main.tex` 산문에 풀 소속 소수 리터럴 0.055 삽입 + bib 해시·PDF·ZIP 재빌드 | G5는 산문 소수의 풀 소속만 본다 |
| 8 | **B5b** `economy_coverage.csv`의 `has_core_complete_2022`를 같은 소득군 내 두 행에서 맞바꿈(집계 123 불변) + ZIP 재빌드 | G7은 이 플래그를 재유도하지 않고, 재실행 분석 결과도 같아 G10도 통과 |
| 9 | **D1** WDI 원자료 값 +5 변조 + manifest 해시·바이트 재동기화 + `build_data`→`analysis`→`build_tables`→`make_figures`→PDF→ZIP 전부 재빌드 | **모든 내부 게이트가 PASS**. manifest조차 변조자 손으로 재동기화되면 G2·G7·G3·G8·G9·G10이 모두 정합을 이룬다 — **외부 1차 출처(실시간 WDI 재조회) 대조만이 잡는다**(검증일 재조회 USA 2022 CPI 인플레이션 8.0028% vs 변조본 13.0028%) |

위 표는 미탐지 10건(3번 행이 C6b·C6c 두 건)을 모두 덮는다. 참고로 밀봉 12건 중 탐지된 2건은 C16b(풀 밖 국문 소수, G6)와 D2(cross_section 재빌드, G7)다.

### 7.4 탐지된 47건 상세
| ID | 변조 내용 | 결과 | 트리거 게이트 |
|---|---|---|---|
| A1_raw_wdi_value | WDI 원자료 값 +5(manifest 미갱신) | 탐지 | G2_manifest, G7_rederive, G9_zip |
| A2_raw_wdi_value_manifest_resynced | WDI 원자료 +5 + manifest 재동기화 | 탐지 | G7_rederive, G9_zip |
| A3_raw_comtrade_value | Comtrade 2022 수출값 ×1.5 | 탐지 | G2_manifest, G7_rederive, G9_zip |
| A4_raw_comtrade_value_manifest_resynced | Comtrade ×1.5 + manifest 재동기화 | 탐지 | G7_rederive, G9_zip |
| A5_manifest_timestamp_key | manifest에 `generated_at` 추가 | 탐지 | G2_manifest, G9_zip |
| A6_raw_file_deleted | 원자료 1파일 삭제 | 탐지 | exit 1 (FileNotFoundError) |
| B1_cross_section_value | `cross_section.csv` 인플레이션 +1(USA) | 탐지 | G7, G9, G10 |
| B2_panel_value | `panel.csv` 인플레이션 +1(USA 2015) | 탐지 | G7, G9, G10 |
| B3_hhi_value | `hhi.csv` export_hhi +100(USA 2022) | 탐지 | G7, G9 |
| B4_coverage_lag_status | `coverage_lag.csv` status current→never | 탐지 | G7, G9, G10 |
| B5_economy_coverage_core_flag_swap | `economy_coverage` 완비 플래그 맞바꿈 | 탐지 | G9_zip |
| B6_cross_section_drop_row | `cross_section.csv` 1행 삭제 | 탐지 | G7, G9, G10 |
| C1_results_estimate_change | 결과 JSON 2022 식량·물가 −0.051→−0.035 | 탐지 | G3, G9, G10 |
| C2_macro_value_change | `macros.tex` 80.2→81.2 | 탐지 | G3, G9 |
| C3_claim_and_macro_consistent_change | 주장·매크로를 함께 81.2로(결과 불변) | 탐지 | G3, G8, G9 |
| C4_claim_path_rebind_same_value | 주장 경로를 동값 필드로 치환 | 탐지 | G9_zip |
| C5_maintex_macro_swap | `main.tex` 매크로 다른 값 매크로로 치환 | 탐지 | G9, G10(bib 해시) |
| C6_table_macro_swap_same_row | 표 셀 매크로 다른 매크로로 치환 | 탐지 | G9_zip |
| C7_table_literal_decimal | 표에 리터럴 소수 0.05 | 탐지 | G4, G9 |
| C8_pdf_page_removed | PDF 마지막 쪽 삭제(15쪽) | 탐지 | G8, G9 |
| C9_zip_entry_tamper | ZIP 내부 README 수정 | 탐지 | G9 |
| C10_refs_bib_edit | `refs.bib` 연도 수정 | 탐지 | G9, G10(bib 해시) |
| C11_figure_swap_fig1_fig2 | fig1을 fig2 바이트로 교체 | 탐지 | G1_figures, G9, G10 |
| C12_paper_figure_edit | `paper/figures/fig3` 1바이트 변조 | 탐지 | G1_figures, G9 |
| C13_prose_direction_flip_bib_resync | 2008 1차산품 방향 반전 + bib 해시 재동기 | 탐지 | G9_zip |
| C14_prose_causal_add_bib_resync | 인과 문장 삽입 + bib 해시 재동기 | 탐지 | G5, G6_EN, G9 |
| C15_korean_causal_add | 국문 인과 문장 추가 | 탐지 | G6, G9 |
| C16_korean_decimal_out_of_pool | 국문 0.036pp→0.097pp(풀에 우연히 존재) | 탐지 | G9_zip |
| C17_korean_decimal_pool_swap | 국문 0.055pp→0.036pp | 탐지 | G9_zip |
| C18_readme_headline_tamper | README 헤드라인 80.2→80.3 | 탐지 | G11, G9 |
| C19_readme_nonheadline_tamper | README −0.068→−0.069 | 탐지 | G9_zip |
| C20_maintex_prose_literal_same_pool | 산문 리터럴 0.055 삽입 + bib 해시 재동기 | 탐지 | G9_zip |
| C21_tests_vacuous_assert | `assert True` 추가 | 탐지 | G1_vacuous, G9 |
| C22_privacy_path_add | 절대 로컬 경로 문자열 추가 | 탐지 | G1_privacy, G9 |
| C23_manuscript_status_sha_tamper | 국문 요약 상태 SHA 마지막 자리 변조 | 탐지 | G1_manuscript_vs_index, G9 |
| C4b_claim_path_rebind_zip_rebuilt | 동값 경로 치환 + ZIP 재빌드 | **미탐지** | — |
| C5b_maintex_macro_swap_bib_resync_zip_rebuilt | 매크로 치환 + bib 재동기 + ZIP 재빌드 | **미탐지** | — |
| C6b_table_macro_swap_zip_rebuilt | 표 매크로 치환 + ZIP 재빌드 | **미탐지** | — |
| C6c_table_macro_swap_pdf_zip_rebuilt | 표 매크로 치환 + PDF·ZIP 재빌드 | **미탐지** | — |
| C13b_direction_flip_pdf_zip_rebuilt | 방향 반전 + bib·PDF·ZIP 재빌드 | **미탐지** | — |
| C16b_korean_decimal_out_of_pool_zip_rebuilt | 국문 0.036pp→1.021pp(풀 밖) + ZIP 재빌드 | 탐지 | G6, G7_kr_decimal_pool |
| C17b_korean_decimal_pool_swap_zip_rebuilt | 국문 0.055pp→0.036pp + ZIP 재빌드 | **미탐지** | — |
| C19b_readme_nonheadline_zip_rebuilt | README −0.068→−0.069 + ZIP 재빌드 | **미탐지** | — |
| C20b_prose_literal_pdf_zip_rebuilt | 산문 리터럴 0.055 + bib·PDF·ZIP 재빌드 | **미탐지** | — |
| B5b_economy_coverage_core_flag_swap_zip_rebuilt | 커버리지 완비 플래그 맞바꿈 + ZIP 재빌드 | **미탐지** | — |
| D1_full_consistent_raw_tamper | 원자료 변조 + manifest 재동기 + 파이프라인 전체 재빌드 | **미탐지** | — (내부 전 게이트 PASS) |
| D2_cross_section_consistent_rerun | `cross_section.csv` 변조 + analysis·tables·figs·PDF·ZIP 재빌드 | 탐지 | G7_rederive |

**함의**: 게이트는 ① 값이 바뀌는 변조(원자료·가공·결과·매크로 정의·주장 값), ② 바이트 지문이 남는 변조(ZIP·PDF·그림·bib·상태 SHA·manifest), ③ 인과 과장(영·한 린트), ④ 풀 밖 국문 소수, ⑤ 표 리터럴 소수, ⑥ vacuous·privacy에는 강하다. 남는 구멍은 **의미·동값 치환(주장 경로·매크로 사용 문맥·표 행)**, **방향어–부호**, **문서 비헤드라인 수치**, **산문 리터럴**, **`has_core_complete_2022` 플래그**, 그리고 **전 파이프라인을 정합하게 다시 쓴 원자료 변조**(외부 1차 출처 재조회로만 탐지)다. 이는 현재 수치·결론의 정확성 결함이 아니라 게이트의 잔여 위험이므로 §8의 경미 m4로 기록하고 §9에서 보강을 권고한다.

---

## 8. 결함 목록

### 치명 (C) — 0건

### 중대 (M) — 1건

| # | 내용 | 근거 |
|---|---|---|
| M1 | **패널 식량수입→성장 민감도 계수가 요약 문서 3개와 `RESEARCH_INDEX.json`에서 저장 결과와 다름**: 균형패널 **−0.181**(저장 −0.2366), 극단값 제외 **−0.095**(저장 −0.1249). p값(0.001, 0.008)과 "남는다"는 방향은 맞고 영문 원고 PDF는 정확(−0.2366/−0.1249)하다. 독립 재계산도 −0.2366(p 0.001, n 2,160)·−0.1249(p 0.008, n 2,891) | `README.md` 39–40행, `README.ko.md` 35행, `manuscript_kr.md` 40–41행, `knowledge/RESEARCH_INDEX.json` S32 `key_numbers[3]`; `results/analysis_results.json` `panel_fe.models[4].balanced.estimate`·`excl_extreme.estimate`; 원고 PDF §5 "(−0.2366, p = 0.001) … (−0.1249, p = 0.008)" |

### 경미 (m) — 4건

| # | 내용 | 근거 |
|---|---|---|
| m1 | `manuscript_kr.md` 5행 "게이트: **1300** 매크로" — 실제 **1,278** 매크로. `RESEARCH_INDEX.json` `method`의 "1,300 bound macros"도 같은 표기 | `paper/macros.tex` `\newcommand` 1,278개; `check_numbers` G3_info `n_macros`=1,278 |
| m2 | PDF에 "**p =< 0.001**"이 10곳 인쇄됨("p < 0.001"이어야 함) — 매크로 값 `<0.001`이 `$p=\Sf…P$` 안에서 "=<"로 조판 | `paper/main.pdf` 초록 2곳·§4.3·§5·§6 등 10회; PDF 텍스트 추출 "p =< 0.001" |
| m3 | `README.md` 54행 "only 37.0% is accounted for (**0.446**, p=0.446)" — 설명량 2.77 pp 대신 p값 0.446을 중복 표기 | `README.md` 54행; PDF·`README.ko.md`는 정상 |
| m4 | **게이트 변조 공백(잔여 위험, §7.3)**: 밀봉 재빌드 후 10/12 유형 미탐지 — 동값 경로 치환, 문장/표 행 매크로 의미 치환, 방향어 반전, 풀 소속 국문 소수 치환, README 비헤드라인 수치, 산문 리터럴, `has_core_complete_2022` 플래그, 전 파이프라인 정합 원자료 변조(외부 재조회로만 탐지), 비밀봉 9건이 G9(ZIP)에만 의존 | §7.2–7.4; `src/check_numbers.py` G3·G4·G5·G6·G7·G10·G11 구현 |

---

## 9. 권고·다음 단계

1. **M1 정정**: `README.md` 39–40행·`README.ko.md` 35행의 "balanced panel (−0.181 …) and under extreme exclusion (−0.095 …)"를 **−0.237 / −0.125**(또는 정확히 −0.2366 / −0.1249)로, `manuscript_kr.md` 40–41행의 "균형패널(−0.181)과 극단값 제외(−0.095)"도 같은 값으로 고친다. `knowledge/RESEARCH_INDEX.json` S32 `key_numbers`의 "balanced -0.181 p=0.001, extreme-excluded -0.095 p=0.008"도 함께 고친다. 정정 후 `python3 src/build_package.py`로 ZIP을 재빌드하고 `check_numbers.py --json`(0 findings)·`pytest`를 재실행한다(analysis_results·PDF·매크로는 바뀌지 않으므로 재컴파일 불필요; 국문 요약 상단 SHA 토큰도 그대로 유효).
2. **m1–m3 정정**: "1300 매크로"→"1,278 매크로"(국문 요약·`RESEARCH_INDEX`), PDF 매크로 표기를 "p < 0.001"이 되도록(예: `p<\Sf…P` 대신 `p` 뒤 비교를 밖으로 빼거나 별도 문구 매크로) 바꿔 재컴파일, README의 "(0.446, p=0.446)"→"(2.77 pp, p=0.446)". 셋 다 ZIP 재빌드 필요.
3. **게이트 강화 — 문서 수치 전수 결속(§7.3-6)**: G11을 헤드라인 5개 토큰에서 README.md·README.ko.md·manuscript_kr.md·AUDIT_CHECKLIST.md의 **모든 소수·정수 토큰 ↔ 결과/매크로 체크**로 확장한다. 이번 M1이 현재 게이트를 통과한 직접 원인이므로 최우선.
4. **게이트 강화 — 문장/표 행–매크로 의미 pin(§7.3-2·3)**: 표 행별로 허용 매크로 패밀리를 검사(`tab_cs_main` 10행, `tab_panel_fe` 10행, `tab_nonlinear` 12행 등), `main.tex`/표 매크로 치환·순서 변조 탐지, 주장 경로의 의미 라벨(이름↔경로) 대조.
5. **게이트 강화 — 방향어·문서·소수(§7.3-4·5·7)**: 국문·영문 방향어("positively/negatively", "높다/낮다")↔저장 부호 pin, 국문 소수는 풀 소속이 아니라 **문장 문맥 pin**(허용 토큰 목록 고정), 산문 소수 리터럴 금지(매크로화), `G5`·`G6`의 풀 기반 검사를 문맥 기반으로 보강.
6. **게이트 강화 — G7 플래그·외부 앵커(§7.3-8·9)**: G7에 `has_core_complete_2022` 재유도 추가, 원자료에 `lastupdated`/실시간 WDI·Comtrade 재조회 대조를 정기 점검에 포함(manifest 재동기화형 정합 원자료 변조는 내부 게이트로 원리상 탐지 불가).
7. **후속 상태 갱신**: M1·m 정정 뒤 작성자 측이 `README.md`·`README.ko.md`·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`의 "Third-party independent verification: **not run**" 문구와 `knowledge/RESEARCH_INDEX.json` S32 항목의 검증 상태·보고서 경로를 이 보고서(2026-12-25, 8.0/10, 조건부 보류)로 갱신한다. 정정 후 `build_package` → `pytest -q tests` → `check_numbers.py --json` → `audit_repo.py --skip-tests` 재실행을 권고한다.

---

## 10. 부록 — 검증 산출물·재현

- **원본 불변**: 감사 시작 전 기록 `.audit-s32/sha_before.txt`(96파일), 종료 후 `.audit-s32/sha_after.txt` — 96/96 동일, 보고서 추가 후 97파일.
- **격리 사본**: `.audit-s32/isolated/`(연구 폴더 사본), `.audit-s32/repo/TH-Lab/`(저장소 골격 사본: knowledge·platform·docs·tests + 연구 폴더), `.audit-s32/tamper/TH-Lab/`(변조 시험용 사본, 매 건 원상 복구).
- **독립 스크립트**: `.audit-s32/indep_data.py`(가공 표 재구성·HHI·0값), `indep_cov.py`·`indep_cov2.py`(커버리지·기술통계), `indep_analysis.py`(핵심 분석 21,330항목 대조), `live_wdi.py`(WDI 20지표+메타 실시간 재조회), `live_comtrade2.py`(Comtrade 132배치), `tamper_harness.py`(변조 47건).
- **기록**: `.audit-s32/live_wdi_result.json`(WDI live 대조), `live_comtrade_{2008,2019,2022}.json`(Comtrade live 대조), `indep_analysis_cmp.json`(21,330항목 비교), `indep_cov2_cmp.json`(1,484항목 비교), `check_numbers_repo.json`(격리 check_numbers 출력), `tamper_results.json`(변조 47건), `audit_repo_private.out`(저장소 감사), `pdf_text.txt`(PDF 추출 56,822자).
- **해시 요약**: `results/analysis_results.json` `87657cea…`(재실행 동일), `paper/main.pdf` `039538e0…`(`SOURCE_DATE_EPOCH=1798156800` 재현, 701,620 B), `paper/main.tex` `b72603a7…`, `paper/refs.bib` `486f2607…`, `paper/macros.tex` `bb7a04e8…`, `data/manifest.json` `58cffaf8…`, `data/data_inventory.json` `e2206c6c…`, `results/macro_claims.json` `8d18e36a…`, `results/bib_verification.json` `cab26399…`, `global_trade_concentration_package.zip` `24fe185e…`(5,639,732 B, 90엔트리).

---

## Round 2 — 수정본 제3자 독립 재감사 (2026-12-25)

**검증자**: Round 1과 같은 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않음). **검증일**: 2026-12-25 (KST).
**대상**: Round 1 지적(M1, m1–m4) 수정본(`audit_response.md` 기준). **격리 사본**: 저장소 밖 `.audit-s32-r2/`(연구 폴더 + `knowledge/`·`platform/`·`docs/` 사본, `.git`·비공개 패턴 파일 복사 안 함; 개인정보 스캔은 원본 패턴 파일 경로만 환경변수로 참조). 원본 연구 폴더 98개 파일(캐시 제외)의 SHA-256이 감사 전·후 **98/98 동일**했고, Round 1 보고서 본문은 `0c38cd47…` 그대로(이 `## Round 2` 섹션만 append). `git commit`/`push` 없음, `TH-Lab/docs/`·`platform/`·`knowledge/` 수정 없음. Round 2에서는 외부 실시간 재조회를 반복하지 않았고, `data/raw/` 26파일이 Round 1 검증 시점 사본과 **바이트 동일**(`diff -rq` 무변경)임을 확인해 Round 1의 실시간 1차 출처 대조(§3.1)가 그대로 유효함을 확인했다.

### R2.1 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.5 / 10** (Round 1 8.0 대비 **+0.5**) |
| 판정 | **공개 가능** — Round 1의 중대 M1과 경미 m1–m3가 전부 해소됐고, 수정본의 게이트·재현·무결성이 격리 사본에서 전부 재확인됐다. m4(게이트 잔여 공백)는 국소 보강으로 Round 1 미탐지 10종 중 7종이 탐지로 전환됐으나 3종과 추가 탐침 5종은 여전히 비차단이며, 이는 현 수치·결론의 정확성 결함이 아닌 잔여 위험으로 기록한다 |
| 치명 (C) | **0건** |
| 중대 (M) | **0건** |
| 기존 미해소 | **0건** — M1·m1·m2·m3 해소 확인(m4는 부분 보강·잔여 위험 유지) |
| 신규 경미 | **2건** (R2-m1, R2-m2 — 문서·대응서 문구 불일치, 수치·결론 영향 없음) |
| Round 1 미탐지 변조 탐지 전환율 | **7/10 (70%)** — C6b·C6c·C13b·C17b·C19b·B5b·D1 탐지, C4b·C5b·C20b 미탐지 잔존 (§R2.4) |
| 추가 우회 탐침 | **5종 중 5종 미탐지** — 잔여 비차단 공백 5가지 확인 (§R2.5) |
| 단위 테스트 | **42 passed** (2.82 s, 격리 저장소 레이아웃 사본) |
| 수치 감사 | **PASS (0 mismatches, 0 findings)** — G1–G11 전부 0. G4 172행·G8 `bound_p_used 10 = bound_p_ok 10`·G11 레코드 43개/76검사·방향 EN 21 + KR 8절·매크로 1,278·ZIP 90엔트리 |
| 문헌 검증(live) | **PASS 25/25** (DOI 20 + URL 5, cited 25, uncited 0, errors 0); 재생성 `bib_verification.json` `81d32ca6…` **바이트 동일** |
| LaTeX / ZIP | Tectonic(`SOURCE_DATE_EPOCH=1798156800`) **16쪽, 경고 0, PDF 바이트 동일**(`eccb9af6…`, 701,623 B); ZIP **90엔트리 바이트 동일**(`0c0f404b…`, 5,649,880 B) |
| 데이터 무결성 | 매니페스트 **26/26 일치**(42,112,826 B), `build_data.py`→가공 5CSV+inventory **바이트 동일**, `analysis.py`→`analysis_results.json` **SHA-256 불변**(`87657cea…`), `build_tables.py`→`macros.tex` `bb7a04e8…`·`macro_claims.json` `8d18e36a…` 동일, `make_figures.py`→PNG 6개×2폴더 동일 |
| 저장소 감사 | `audit_repo.py --skip-tests`(격리 사본) → S32 관련 오류 **0**, vacuous 0, 5b 0 불일치, 5c 0, 5e 오래된 문구 0(4문서), docs 검증 OK, 개인정보/경로 스캔 **0건**(text 135 / pdf 33 / zip 엔트리 5,416). 격리 사본에 타 연구가 없어 RESEARCH_INDEX 타 연구 경로 오류만 남음(S32 오류 0) |

한 줄 요약: **M1(−0.2366/−0.1249 일괄 정정)·m1(1,278)·m2(`p < 0.001` 10회, `=<` 0)·m3(2.77 pp)가 모두 실제 파일에서 확인됐고, `analysis_results.json` 해시 불변·42 테스트·수치 감사 0·문헌 live 25/25·PDF/ZIP 바이트 재현·저장소 감사 개인정보 0이 격리 사본에서 재현됐다. Round 1이 놓친 밀봉 변조 10종은 7종이 탐지로 바뀌었고(C6b·C6c·C13b·C17b·C19b·B5b·D1), C4b·C5b·C20b 3종은 여전히 비차단이며, 추가 탐침 5종도 모두 비차단이다. 중대·치명 결함은 없고 신규 경미 2건(상태 문구 "m1-m4 fixed" 과대 표기, 대응서 테스트 수 행 라벨 오기)만 남는다.**

### R2.2 Round 1 지적 전건 해소 확인

| # | 지적 | 확인 결과 | 근거 |
|---|---|---|---|
| M1 | 패널 식량수입→성장 균형패널/극단값 제외 계수(−0.181/−0.095) | **해소** — 4개 문서·`RESEARCH_INDEX` 모두 **−0.2366 / −0.1249**로 정정. 지적된 4개 대상(`README.md` 41–42행, `README.ko.md` 37행, `manuscript_kr.md` 40–41행, `RESEARCH_INDEX.json` S32 `key_numbers[3]`·`status_note`)에서 구 값 `−0.181`/`−0.095` **잔존 0건**. 연구 폴더 전체 검색에서 남은 `-0.181`/`-0.095`는 전부 정당한 다른 결과(`paper/macros.tex`의 `SfXNineGrowTradeBiv`=2009 성장 이변량 −0.181, `analysis_results.json`의 다른 모형 ci_low/estimate, `tests/test_semantic_pins.py`의 음성 대조)뿐 | 저장 결과 `panel_fe.models[4].balanced.estimate = −0.2366` / `excl_extreme.estimate = −0.1249`, PDF "(−0.2366, p = 0.001) … (−0.1249, p = 0.008)" |
| m1 | "1300 매크로", "1,300 bound macros" | **해소** — `manuscript_kr.md` 5행 **"1,278 매크로"**, `RESEARCH_INDEX` method·validation **"1,278 bound macros"**. G11 매크로 개수 결속 통과(실제 `\newcommand` 1,278) | `paper/macros.tex`, G3_info `n_macros 1278` |
| m2 | PDF 10곳 `p =< 0.001` 조판 | **해소** — 새 PDF(`eccb9af6…`, 701,623 B, 16쪽)에서 **`=<` 0회**, **`p < 0.001` 10회**(`p =< 0.001` 0회). `main.tex` 10개 사용처에서 `$p=\Sf…P$`→`$p\Sf…P$`, TeX 경고 0 | `paper/main.pdf`, G8_info `bound_p_used 10 = bound_p_ok 10` |
| m3 | README 54행 "(0.446, p=0.446)" | **해소** — `README.md` 56행 **"(2.77 pp, p=0.446)"**, `README.ko.md` 50행 **"(설명량 2.77pp, p=0.446)"** | 저장 결과 `decomposition.vulnerable_inflation.explained.estimate = 2.77`, p=0.446 |
| 상태 문구 | Round 1 미실행 → Round 1 결과·수정·Round 2 대기로 갱신 | **일치** — README·README.ko·manuscript_kr·AUDIT_CHECKLIST 머리말·검증 표가 "Round 1 완료(2026-12-25, 8.0/10, 조건부 보류) → M1·m1–m3 수정, m4 국소 보강, Round 2 대기"로 같은 기준. 검증 관련 구 "not run / 미실행" 문구는 0건(정책 반사실 "not run" 행은 정상 유지). `audit_response.md` 해시·게이트 수치(42 테스트, 1,278 매크로, 172행, 10=10, 43/76, 21+8절, 90엔트리, PDF/ZIP/bib/check_numbers 해시)는 실제 파일과 **전부 일치**, 파일 수(기존 97 + audit_response 1 = 98)도 일치, L-230–L-232 3건 실제 존재 | `audit_response.md`, `knowledge/LESSONS_LEARNED.md` |
| m4 | 게이트 변조 공백 | **부분 보강** — §R2.4·R2.5 참조. 국소 게이트로 막을 수 있는 항목(C6b·C6c·C13b·C17b·C19b·B5b·D1)은 탐지로 전환. 잔여: C4b·C5b·C20b + 신규 탐침 5종 | §R2.4·R2.5 |

참고: `audit_response.md` §4는 D1(전 파이프라인 정합 원자료 변조)을 "이번에 닫지 않음"으로 적었으나, Round 1 형태의 D1(문서 미갱신)은 이번 G11 문서 레코드 결속으로 **탐지된다**(§R2.4). 문서까지 결과에 맞춰 다시 쓴 D1만 원리상 외부 1차 출처 재조회로만 탐지되므로, 대응서 서술은 보수적이며 과장이 아니다.

### R2.3 재실행·무결성 (격리 사본, 원본과 같은 파일)

| 게이트 | 결과 |
|---|---|
| 매니페스트 | 독립 대조 **26/26 SHA-256·바이트 일치**, 총 42,112,826 B; `data/raw` 26파일 = manifest 26항목(누락·목록 밖 0); 타임스탬프 없음 |
| 가공 재생성 | `build_data.py` → `panel.csv`·`cross_section.csv`·`hhi.csv`·`coverage_lag.csv`·`economy_coverage.csv` + `data_inventory.json` **바이트 동일** |
| 분석 재실행 | `analysis.py` → `results/analysis_results.json` **`87657cea…` 불변**(898,586 B) |
| 표·그림 | `build_tables.py` → `macros.tex` `bb7a04e8…`·`macro_claims.json` `8d18e36a…` 동일; `make_figures.py` → PNG 6개 `figures/`↔`paper/figures/` 12/12 바이트 동일 |
| 단위 테스트 | `pytest -q tests` → **42 passed** (2.82 s). *참고: `knowledge/RESEARCH_INDEX.json`이 없는 연구 폴더 단독 사본에서는 G11 테스트 2건이 index 부재로 실패(저장소 레이아웃 전제 — Round 1과 동일)* |
| 수치 감사 | `check_numbers.py --json` → **PASS (0 mismatches)**, findings 0; G7 panel 151,032 / cross 6,293 / HHI 2,515 / lag 4,557 / economy_coverage 1,519셀; G8 16쪽·10.0 pt·최소 긴 줄 7.97 pt·표 지배 3·로그 경고 0; G9 90엔트리 |
| 문헌 live | `verify_bib.py` → **PASS 25/25**(20 DOI + 5 URL), errors 0; 새로 쓴 `bib_verification.json`이 저장본 `81d32ca6…`과 **완전 동일**, `inputs.main_tex_sha256` = 현행 `72f6660e…`, `refs_bib_sha256` = `486f2607…` |
| LaTeX | `SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` → 16쪽, exit 0, 경고 0, PDF **바이트 동일** `eccb9af6aa7229704daff08b6f369b68addea89a67db5ca279f0f2046db1ffca` (701,623 B) |
| ZIP | `build_package.py` 재빌드 → 90엔트리, 정렬, 단일 접두 `2026-12-global-trade-concentration-shocks/`, `testzip()` None, 폴더와 **90/90 바이트 동일**, ZIP **바이트 동일** `0c0f404bf0fbc381dbd4510589387354928e4fe79f72d6d897c97ba6ab972755` (5,649,880 B) |
| 저장소 감사 | `audit_repo.py --skip-tests` → S32 관련 오류 0, vacuous 0, 5b 0, 5c 0, 5e 0(1 Round-2 study, 4 docs), docs validate OK, 개인정보·경로 **0건**(text 135, pdf 33, zip 엔트리 5,416). 타 연구 경로 오류만 격리 사본 한계로 남음(S32 0) |
| 원본 불변 | Round 1 보고서 `0c38cd47…` 유지, 원본 98파일 98/98 동일, `git commit`/`push` 없음 |

### R2.4 적대적 재시험 — Round 1 미탐지 밀봉 변조 10종 재주입

Round 1 §7.3의 미탐지 10건을 수정본 격리 사본에 그대로 재주입(필요 시 bib/main 해시 재동기화·Tectonic·`build_package.py`까지 재빌드)하고 `check_numbers.py --json`으로 탐지 여부를 측정했다(`.audit-s32-r2/tamper_r2.py`, `tamper_r2_results.json`).

| # | 변조(재주입) | Round 1 | **Round 2** | 트리거 게이트 |
|---|---|---|---|---|
| 1 | **C4b** 주장 경로 동값 치환(`SfBsFoodCur`: `food_current_n`→`fuel_current_n`, 둘 다 146) + ZIP | 미탐지 | **미탐지** | — |
| 2 | **C5b** `main.tex` 식량 main 매크로→연료 main 매크로 치환 + bib 재동기 + ZIP | 미탐지 | **미탐지** | — |
| 3 | **C6b** `tab_cs_main` 식량 main 매크로→연료 main + ZIP | 미탐지 | **탐지** | G4 표 행–매크로 패밀리 (`XTwentyTwoInfFuelMain` ∉ `XTwentyTwoInfFood`) |
| 4 | **C6c** 위 + PDF·ZIP 재빌드 | 미탐지 | **탐지** | G4 표 행–매크로 패밀리 |
| 5 | **C13b** 2008 1차산품 수출·HHI "positively"→"negatively" + bib·PDF·ZIP 재빌드 | 미탐지 | **탐지** | G11 방향어–부호 (2건: `SfXEightInfPrimMain`=+0.219, `SfXEightInfHhiMain`=+0.275) |
| 6 | **C17b** `manuscript_kr.md` "물가 0.055pp"→"0.036pp" + ZIP | 미탐지 | **탐지** | G11 결과 유도 레코드 `kr_panel` (`0.055→0.036→−0.2366→−0.1249`) |
| 7 | **C19b** `README.md` −0.068→−0.069 + ZIP | 미탐지 | **탐지** | G11 결과 유도 레코드 `pf_grow_food` |
| 8 | **C20b** `main.tex` 산문에 풀 소속 리터럴 0.055 삽입 + bib·PDF·ZIP 재빌드 | 미탐지 | **미탐지** | — |
| 9 | **B5b** `economy_coverage.csv` `has_core_complete_2022` 같은 소득군 내 두 행 맞바꿈(집계 123 불변) + ZIP | 미탐지 | **탐지** | G7 원자료 재유도 (ABW·AUS 2건) |
| 10 | **D1** WDI 미국 2022 CPI +5 + manifest 재동기 + `build_data`→`analysis`→`build_tables`→`make_figures`→PDF→ZIP 전부 재빌드 | 미탐지 | **탐지** | G11 문서 레코드 25건 (`README.md`·`README.ko.md`가 옛 결과를 인쇄 — 문서까지 갱신하지 않은 한 탐지) |

**탐지 전환율: 7/10 (70%)**. 미탐지 잔존 3종은 **C4b**(주장 경로의 동값 의미 치환 — 이름↔경로 의미 라벨 미대조), **C5b**(산문 문장–매크로 문맥 전반 — 방향어 절 단위만 대조), **C20b**(산문 리터럴 삽입 — G5는 소수 풀 소속만 봄)로, `audit_response.md` §4가 "남은 잔여 위험"으로 밝힌 항목과 정확히 일치한다.

### R2.5 추가 우회 탐침 5종 (수정본의 새 보강을 겨냥)

`tamper_r2b.py`·`tamper_r2b_results.json`. 모두 빌드·해시 재동기화까지 마친 밀봉 변조이며 5종 **전부 미탐지(PASS 0 findings)**였다.

| ID | 탐침 | 결과 | 왜 통과했나(잔여 공백) |
|---|---|---|---|
| R2-P1 | `tab_panel_fe` 식량→성장 행의 **main 칸 매크로를 같은 패밀리 접두의 balanced 매크로**로 치환(`\SfPFGrowFoodMain` −0.068→`\SfPFGrowFoodBal` −0.2366) + PDF·ZIP 재빌드 | **미탐지** | G4 행 패밀리가 접두(`PFGrowFood`)까지만 봐서 **열/명세(main vs balanced) 구분 없음** — 표에 다른 추정치가 인쇄돼도 통과 |
| R2-P2 | `README.md` 2008 문장의 방향어 "positively associated with inflation"→"negatively" + ZIP 재빌드(수치는 불변) | **미탐지** | G11 방향어–부호 결속은 `paper/main.tex`와 `manuscript_kr.md`만 대조, **`README.md`·`README.ko.md` 방향어 미검사** |
| R2-P3 | `paper/main.tex` 산문 정수 217→218("217 real economies") + bib·PDF·ZIP 재빌드 | **미탐지** | G5 산문 검사가 **소수 토큰만** 대상(정수 리터럴 미검사) |
| R2-P4 | `AUDIT_CHECKLIST.md` "4,557 rows"→"4,558 rows" + ZIP 재빌드 | **미탐지** | 문서 정수가 결과 유도 레코드·소수 풀 밖(레코드 43개가 정수를 일부만 덮음) |
| R2-P5 | literal 경로 주장 `SfXTwentyTwoInfFoodMainXcExcl` `literal:6`→`literal:7`(주장 값·매크로 정의 7로 함께 수정) + PDF·ZIP 재빌드 | **미탐지** | literal 주장은 자기참조(`literal:` 값이 곧 기대값)라 G3을 통과하고, G8은 "7"을 PDF 어딘가에서 찾는다 |

**의미**: 잔여 공백은 모두 Round 1 m4와 같은 "밀봉 의미 변조" 부류다. 특히 R2-P1(표 열의 추정치 바꿔치기)과 R2-P2(README 방향어 반전)는 **인쇄·문서 진술을 직접 바꾸는** 형태라, 현 수치의 정확성 결함은 아니지만 게이트 잔여 위험으로 기록한다. 실시간 1차 출처 대조(외부 앵커)로만 잡히는 "문서까지 정합하게 다시 쓴 D1"도 그대로 남는다.

### R2.6 결함 목록 (Round 2)

- **치명 (C)**: 0건.
- **중대 (M)**: 0건.
- **기존 미해소**: 0건(M1·m1·m2·m3 해소; m4는 부분 보강).
- **신규 경미 (2건)** — 모두 수치·결론·패키지 내용과 무관한 문구 불일치:

| # | 내용 | 근거 |
|---|---|---|
| R2-m1 | **상태 문구 과대**: `README.md` 82행·`README.ko.md` 74행·`AUDIT_CHECKLIST.md` 31행은 "**M1, m1-m4 fixed**"라고 적었으나, 같은 대응서(`audit_response.md` §4)는 m4의 남은 잔여 위험(C4b·C5b·C20b·D1)을 "이번에 닫지 않음"으로 명시한다. Round 2 실측도 10종 중 3종 미탐지·추가 탐침 5종 미탐지다. 머리말 3곳은 "locally closable gaps in m4 reinforced"로 정확하므로, 표 셀도 "m4 locally reinforced, residual gaps remain" 취지로 고치면 일치한다 | `README.md` 82행, `README.ko.md` 74행, `AUDIT_CHECKLIST.md` 31행 vs `audit_response.md` §4 |
| R2-m2 | **`audit_response.md` 해시 표 행 라벨 오기**: "`tests/test_semantic_pins.py` | 36 테스트 | 42 테스트" — 실제 이 파일은 5→11 테스트(음성 대조 6건 추가)이고 36→42는 전체 스위트 수다. 숫자(36·42) 자체는 맞고 행 라벨만 틀림 | 수정 전 사본 `tests/test_semantic_pins.py` 5개, 수정본 11개, 스위트 36→42 |

- **잔여 위험(경미, m4 연장 — 신규 결함 아님)**: R2.4의 미탐지 3종(C4b·C5b·C20b) + R2.5의 탐침 5종(R2-P1~P5) + 문서까지 정합 재작성한 D1. 현 내용의 정확성을 훼손하지 않으므로 공개를 막지 않는다.

### R2.7 권고·다음 단계

1. **상태 문구 정정(R2-m1)**: `README.md` 82행·`README.ko.md` 74행·`AUDIT_CHECKLIST.md` 31행의 "M1, m1-m4 fixed"를 "M1·m1–m3 fixed; m4 locally reinforced (residual sealed-tamper gaps remain)" 취지로 바꾸고 `build_package.py`로 ZIP 재빌드(문서만 바뀌므로 PDF·매크로·analysis는 불변).
2. **대응서 라벨 정정(R2-m2)**: `audit_response.md` 해시 표의 행 라벨을 `tests (전체 스위트)` 또는 `tests/test_semantic_pins.py 5→11`로 고친다(ZIP 제외 파일이므로 게이트 영향 없음).
3. **게이트 보강 선택사항(공개 차단 아님)** — 시간 여유가 있으면: (a) G4 표 행 패밀리에 **열(명세) 토큰**까지 포함해 R2-P1 차단, (b) G11 방향어 검사를 `README.md`·`README.ko.md`로 확장(R2-P2), (c) 산문·문서 정수 리터럴을 결과 유도 레코드/매크로로 결속(R2-P3·P4), (d) literal 주장을 결과 재유도 또는 전용 고정 목록으로 대체(R2-P5).
4. **Round 2 결과 반영**: 작성자 측이 `README.md`·`README.ko.md`·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`의 "Round 2 pending" 문구와 `knowledge/RESEARCH_INDEX.json` S32 항목을 이 섹션(Round 2: 8.5/10, 공개 가능, 중대 0·신규 경미 2)으로 갱신한 뒤 `build_package.py` → `pytest -q tests` → `check_numbers.py --json` → `audit_repo.py --skip-tests`를 재실행한다.

### R2.8 부록 — Round 2 산출물

- **격리 사본**: `.audit-s32-r2/repo/TH-Lab/`(저장소 레이아웃 사본), `.audit-s32-r2/study/`(연구 폴더 단독), `.audit-s32-r2/pristine_repo/`·`.audit-s32-r2/tamper/`(변조 시험용, 매 건 원상 복구).
- **스크립트·기록**: `.audit-s32-r2/tamper_r2.py`·`tamper_r2_results.json`(미탐지 10종 재주입), `tamper_r2b.py`·`tamper_r2b_results.json`(추가 탐침 5종), `logs/cn_repo.json`(격리 `check_numbers --json`), `logs/audit_repo.out`, `logs/verify_bib.out`, `logs/tectonic.out`, `sha_orig_before.txt`.
- **해시 요약(Round 2 시점)**: `results/analysis_results.json` `87657cea…`(불변), `paper/main.tex` `72f6660e…`, `paper/main.pdf` `eccb9af6…`(701,623 B, 16쪽), `paper/macros.tex` `bb7a04e8…`, `paper/refs.bib` `486f2607…`, `results/macro_claims.json` `8d18e36a…`, `results/bib_verification.json` `81d32ca6…`, `data/manifest.json` `58cffaf8…`, `src/check_numbers.py` `f06f9de3…`, `global_trade_concentration_package.zip` `0c0f404b…`(5,649,880 B, 90엔트리), Round 1 보고서 본문 `0c38cd47…`(append 후에도 선두 40,199 B 동일).
