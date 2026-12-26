# 제3자 독립 검증 보고서 — Study 33 (2026-12-global-rd-innovation-gap)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 작성·공유하지 않음).
**검증일**: 2026-12-26 (KST)
**대상**: `TH-Lab/studies/2026-12-global-rd-innovation-gap` (Study 33, `S33`; 저자 측 2026-12-26 00:33 상태)
**격리 사본**: `/tmp`이 128 MB tmpfs라서(연구 폴더 49 MB + 저장소 골격 125 MB를 담을 수 없음) 격리 사본을 저장소 밖 작업 영역의 `.audit-s33/`(저장소 루트의 숨김 폴더)에 두었다(연구 폴더 사본 + `knowledge/`·`platform/`·`tests/`·`docs/` 골격 사본; `.git`과 비공개 패턴 파일 `.thlab_private_patterns.txt`는 복사하지 않음; 개인정보 스캔에만 원본 패턴 파일 **경로**를 환경변수 `THLAB_PRIVATE_PATTERNS`로 읽기 전용 참조). 비밀봉·밀봉 변조 시험은 별도 사본 `tamper/`에서 매 건 원상 복구 후 수행했다. 데이터·분석의 독립 재계산에는 연구 `src/`의 어떤 모듈도 import하지 않았고, 연구 `src/`는 게이트 재실행에만 그대로 실행했다. 원본 연구 폴더 파일 96개(캐시 제외)의 SHA-256을 감사 시작 시점 사본과 종료 후 대조해 **96/96 불변**임을 확인했다(보고서 작성 후 97개 = 원본 96 + 이 보고서 1). `git commit`/`push` 없음, `TH-Lab/docs/`·`knowledge/`(`RESEARCH_INDEX.json`·`LESSONS_LEARNED.md`)·`platform/` 수정 없음. TH-Lab 안에 새로 쓴 파일은 이 보고서 하나뿐이며, 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 들어 있어 패키지 ZIP·게이트 상태를 바꾸지 않는다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.0 / 10** |
| 판정 | **조건부 보류** — 아래 **M1**(`manuscript_kr.md` 37–39행의 중복 문장과 "음의 연관(-0.014)이 관측되지 않습니다"라는 결과 오서술)과 경미 m1–m4를 정정한 뒤 공개 가능. 영문 원고(PDF)·`README.md`·`README.ko.md`·`RESEARCH_INDEX.json` key numbers의 수치는 정확하다 |
| 치명 (C) | **0건** |
| 중대 (M) | **1건** (M1, §8) |
| 경미 (m) | **4건** (m1–m4, §8) |
| 데이터 무결성 | **매니페스트 25/25 일치**(SHA-256·바이트, 37,561,015 B = 37.6 MB). 실시간 재조회: World Bank WDI 20지표 + `ST.INT.ARVL` + 국가 메타데이터 + 지표 정의 재구성 **24/24 + 메타 1/1 바이트 동일**, OWID 거셔 CSV 3/3 바이트 동일. 실패 출처 3건(UNESCO 404·OECD 404·OWID 특허 404) 그대로 재현, 코드·자료 어디에도 미사용. 경계 규칙 결측 30건(5계열, R&D/GDP 12)·실제 0값 188개 보존 확인. 가공 표 독립 재구성 **셀 불일치 0** |
| 1차 출처(실시간) | **일치** — 25개 원자료 전건이 manifest와 1차 출처 양쪽에 맞음 |
| 재실행 재현성 | **일치** — `build_data.py` → 가공 6CSV + `data_inventory.json`, `analysis.py` → `results/analysis_results.json`(SHA-256 `ce1abccc…`), `build_tables.py` → `macros.tex`·표 16개·`macro_claims.json`, `make_figures.py` → PNG 6개, **전부 바이트 동일**. Tectonic(`SOURCE_DATE_EPOCH=1798156800`) 재컴파일 PDF **바이트 동일**(`fa15817d…`, 693,336 B, 17쪽, 경고 0, 로그 동일), ZIP 재빌드 **바이트 동일**(`01dfdd75…`, 4,895,394 B, 93엔트리) |
| 독립 재계산 (연구 코드 미사용) | **불일치 0** — 횡단면 12모형×6사양(HC1), 공동 혁신 모형 3, 패널 16모형(main·bivariate·balanced·excl_extreme), 비선형 7쌍(이차·hinge 중앙값/q25/q75·사분위), 격차 분해(선도–후발 3결과 + 소득 격차 2결과, Oaxaca·3분할), 커버리지·집중도·기술통계·상관 = **15,924항목** 대조, 허용 상대오차 1e-7, 최대 상대오차 **1.2e-12** |
| 단위 테스트 | **58 passed** (6.22 s, 격리 저장소 레이아웃 사본) |
| 수치 감사 | **PASS (0 mismatches, 0 findings)** — G1–G11 전부 0. 매크로 **1,241**(정의·주장·사용 3자 일치, bound p 16), 표 16·행 173, 그림 6, PDF 17쪽·주 폰트 10.0 pt·최소 긴 줄 7.97 pt·표 지배 쪽 4·로그 경고 0·`p < 0.001` 12곳, 국문 소수 77개 풀 소속, 원자료→가공 재유도 182,280+7,595+4,340+2,170+3, ZIP 93엔트리, G11 레코드 32개/95검사·방향 4 EN + 3 KR절 |
| 문헌 검증(live) | **PASS 22/22** (Crossref DOI 16 + URL 6, cited 22, uncited 0, errors 0). 실시간 재실행의 `bib_verification.json`이 저장본 `ab4868d3…`과 **바이트 동일**, 입력 해시가 현재 `refs.bib`·`main.tex`와 일치 |
| LaTeX | Tectonic 0.17.0 **17쪽**, exit 0, Overfull/Underfull·LaTeX Warning·미정의 참조 0, `SOURCE_DATE_EPOCH=1798156800`에서 원본과 **바이트 동일** |
| 패키지 ZIP | **93개 엔트리**, 정렬, 단일 접두 `2026-12-global-rd-innovation-gap/`, `testzip()` None, 폴더와 **93/93 바이트 동일**, 캐시·로그·비공개 파일 없음, SHA-256 `01dfdd75…` |
| 저장소 감사 | `audit_repo.py --skip-tests`(격리 사본, 비공개 패턴 활성) → S33 관련 오류 **0**, vacuous 0, 상태 문구 0 불일치, 그림 0, 5e 0, docs 검증 OK, 개인정보/경로 스캔 **0건**(text 133 / pdf 1 / zip 엔트리 93). 격리 사본에 타 연구가 없어 RESEARCH_INDEX의 타 연구 경로 오류만 남음(S33 항목 오류 0) |
| 적대적 변조 시험 | 합계 **60건 중 53건 탐지(88.3%)**, 미탐지 7건. **비밀봉(파일만 변조) 41/41 탐지(100%)**이나 그중 6건은 ZIP 바이트 대조(G9)에만 걸림. **밀봉(변조 후 ZIP/PDF/해시 재빌드) 19건 중 12건 탐지(63.2%)** — 미탐지 7건은 §7.3 |
| 공개 가능 여부 | **조건부 보류** — 데이터·분석·PDF·패키지는 전 계층에서 독립 재현됐으나, 국문 요약 결론의 한 문장이 저장 결과와 어긋나고 중복돼 있다(M1). 문장 삭제·수정 + 문서 1곳(그림 라벨)과 `RESEARCH_INDEX` ZIP 해시 정정으로 끝난다 |

한 줄 요약: **원자료 25개 파일이 실시간 1차 출처와 바이트 단위로 일치했고(실패·미사용 3건 그대로 재현), 가공 표 재구성·독립 재계산 15,924항목 불일치 0·58개 테스트·수치 감사 0 findings·문헌 live 22/22·17쪽 Tectonic 바이트 동일·ZIP 93/93·저장소 감사 개인정보 0이 격리 사본에서 모두 재현됐다. 다만 `manuscript_kr.md` 37–39행의 중복 문장이 "음의 연관(-0.014)이 관측되지 않습니다"라며 저장 결과(음의 점추정 −0.014, p=0.937로 0과 구분되지 않음)를 오서술하고(M1), 그림 2건의 표시 결함(fig1(b) 범례 겹침·fig6(a) 라벨 잘림)·`RESEARCH_INDEX.json`의 ZIP 해시 불일치·게이트의 밀봉 의미 변조 공백 7종이 남는다.**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 매니페스트 무결성 | 독립 스크립트로 `data/manifest.json` 25개 항목 대조 + 디스크 파일 목록 대조 | **25/25 일치** — SHA-256·바이트, 총 37,561,015 B(37.6 MB); `data/raw` 파일 26개 = manifest 25 + 미사용 `ST.INT.ARVL.json`(manifest `probed_not_used`에 바이트·해시 기록, 1,796,550 B `c564868b…`); 타임스탬프 없음 |
| 가공 재생성 | `python3 src/build_data.py` | `panel.csv`·`cross_section.csv`·`economy_coverage.csv`·`coverage_lag.csv`·`coverage_by_year.csv`·`owid_crosscheck.csv` + `data_inventory.json` **바이트 동일** |
| 분석 재실행 | `python3 src/analysis.py` | SHA-256 `ce1abcccfa18e1529aab2d118ebaca1f2582cdcc77622dd86e7c3bc6cf0dd49d`, 재실행 전후 **바이트 동일** |
| 표 생성 | `python3 src/build_tables.py` | `paper/macros.tex`(1,241 매크로)·표 16개·`results/macro_claims.json` **바이트 동일** |
| 그림 재생성 | `python3 src/make_figures.py` | PNG 6개 **바이트 동일**, `figures/`↔`paper/figures/` 6/6 동일 |
| 단위 테스트 | `python3 -m pytest -q tests` | **58 passed** (6.22 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — G1 vacuous 0 / index 0 / figures 0 / privacy 0 / falsy-zero 0 / causal lint EN 0 / KR decimal 0; G2 25파일; G3 1,241 매크로; G4 16표·173행; G5 산문 소수 0; G6 국문 소수 77; G7 182,280+7,595+4,340+2,170+3셀; G8 17쪽·10.0 pt·최소 긴 줄 7.97 pt·표 지배 4·로그 경고 0·bound p 12=12; G9 93엔트리; G10 라우팅 1,187 매크로·분석 재실행 동일·그림 재생성 동일·bib 해시 결속; G11 문서 4·레코드 32개/95검사·방향 4 EN + 3 KR절 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS 22/22**(DOI 16, URL 6), cited 22, uncited 0, errors 0; 재생성 `bib_verification.json`이 저장본과 **완전 동일** |
| LaTeX | `SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` (`paper/`) | **17쪽**, exit 0, 경고 0; 재컴파일 PDF **바이트 동일**(`fa15817d…`, 693,336 B), `main.log` **바이트 동일** |
| ZIP | 독립 재개방 + `build_package.py` 재빌드 | **93엔트리**, 정렬, 단일 접두 `2026-12-global-rd-innovation-gap/`, `testzip()` None, 폴더와 **93/93 바이트 동일**, 재빌드 ZIP **바이트 동일**(`01dfdd75…`, 4,895,394 B) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (격리 사본, 비공개 패턴 활성) | S33 관련 오류 0; vacuous 0 / 5b 0 불일치 / 5c 0 / 5e 0 / docs 검증 OK / 개인정보·경로 스캔 **0건**(text 133, pdf 1, zip 엔트리 93). 격리 사본에 없는 타 연구 경로만 RESEARCH_INDEX 오류로 남음(S33 항목 오류 0) |
| 원본 불변 | 감사 시작 사본 해시와 종료 후 96개 파일 SHA-256 대조 | **동일(96/96)**, `git commit`/`push` 없음 |

**참고(변조 시험 운용)**: 변조는 매번 원본 상태로 되돌린 격리 사본에서 `check_numbers.py --json`만 실행해 탐지 여부를 측정했다. "비밀봉"은 파일만 바꾼 상태, "밀봉"은 변조 뒤 `build_package.py`(및 필요 시 Tectonic 재컴파일·`verify_bib.py` 입력 해시 재동기·`build_tables`/`make_figures`·`build_data`)까지 마쳐 G9(ZIP)·G10(bib 해시)·G2(manifest) 같은 바이트 지문을 일부러 해제한 상태다.

---

## 3. 원자료·실시간 1차 출처 검증

### 3.1 매니페스트와 실시간 재조회
- `data/manifest.json` **25개 항목 25/25 SHA-256·바이트 일치**, 총 **37,561,015 B**. 레코드 수도 일치(WDI 지표별 7,980, 국가 296, 지표 정의 21, OWID 2,718/2,166/5,880).
- **World Bank WDI 20지표 + `ST.INT.ARVL` + 국가 메타데이터 + OWID 3개**: 검증일에 `https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&date=1995:2024&per_page=20000`, `country?format=json&per_page=400`, `indicator/{id}?format=json`(21회), OWID grapher `.csv`를 다시 호출 — **원자료 24개 파일 전부 HTTP 200 + 응답 바이트가 저장 원자료와 완전 동일**(예: `GB.XPD.RSDV.GD.ZS` 1,880,660 B `ac051871…`, `SP.POP.SCI.RD.P6` 1,817,314 B `35b2eca0…`, `country_metadata.json` 113,954 B `c9acf393…`, OWID `research-spending-gdp.csv` 75,362 B `211bd0f5…`). 21개 지표 메타데이터로 재구성한 `indicator_definitions.json`(16,087 B, `bf0f209f…`)도 **바이트 동일**.
- 미사용 `ST.INT.ARVL.json`(1,796,550 B, `c564868b…`)은 manifest `sources`(25개)에 없고 `probed_not_used`에 기록만 되며, 어떤 가공 표·분석에도 쓰이지 않는다(코드 검색 확인).

### 3.2 실패·미사용 출처 3건 재현·미사용 확인
| ID | 기록 | 검증일 실시간 재현 |
|---|---|---|
| `unesco:UIS:api` | HTTP 404, 빈 본문 | **HTTP 404** — 그대로 재현 |
| `oecd:SDMX:RDS` | HTTP 404 | **HTTP 404** — 그대로 재현 |
| `owid:patent-applications` | HTTP 404 | **HTTP 404** — 그대로 재현 |
| `wipo:IPSTATS:web` (probed_not_used) | HTTP 200, HTML | **HTTP 200**, HTML(데이터 아님) |
| `wb:ST.INT.ARVL` (probed_not_used) | HTTP 200, 1,796,550 B | **HTTP 200**, 파일 해시 manifest와 일치 |

세 실패 출처는 `src/fetch_data.py`의 탐침 정의와 `manifest.json`의 기록에만 등장하고, `src/build_data.py`·`analysis.py`·`data/processed/`·`paper/`·`results/` 어디에서도 값으로 쓰이지 않는다. 어떤 값도 대체·보간되지 않았다.

### 3.3 가공 표의 독립 재구성 (연구 `src/` 미사용)
원자료에서 문서화된 규칙(실경제 = 지역 보유 217개, 경계 규칙은 불가능 값만 결측, 파생 변수 정의 15개, 보고 지연 = 2024 − 최신 연도, OWID 허용오차 `|WDI−OWID| ≤ 1e-4·max(1,|WDI|)`)을 별도 스크립트로 다시 구현해 `data/processed/`와 대조했다.

- **실경제 217**, 패널 **5,208행**(2000–2023), 횡단면 **217행**, 지연표 **4,340행**(217×20), 연도별 커버리지 **600행**(20×30), 경제 커버리지 **217행**, OWID 교차확인 **3행** — 행 수 전부 일치.
- **패널 셀 182,280개**(5,208행 × [WDI 20 + 파생 15]) **불일치 0**; **횡단면 7,595셀 불일치 0**(패널 2022 부분집합과 동일); **지연표 4,340행 불일치 0**; **경제 커버리지 5,425셀(217×25) 불일치 0**(`has_core_innovation_2022` 포함 플래그 10종 전부); **연도별 커버리지 600행 불일치 0**; **OWID 3계열 불일치 0**(R&D: 겹침 2,467·경계 적용 WDI 2,457·허용오차 내 1,991·1% 초과 198·최대차 0.90754; 연구원: 1,973/1,973/1,967/6/137.0329; 논문: 5,488/5,488/5,488/0/0.02).
- **경계 규칙 결측 30건**: `industry_va` 3, `investment` 6, `ip_payments` 7, `ip_receipts` 2, `rd_gdp` 12(합 30) — 문서 서술과 일치. 원자료 0값은 1995–2024 실경제 기준 277개였고 경계 규칙으로 지워진 0값은 **0개**(`positive` 계열의 0값 없음); 패널(2000–2023)에 보존된 0값 **188개**(고기술 수출 48, 논문 69, 성장 5, 투자 23, 인터넷 6, 교육지출 1, 제조업 12, 무역개방도 12, 산업 12)가 결과 JSON의 `zero_value_cells.n = 188`과 일치. `if not v`류 falsy-0 누락 패턴은 G5 AST 게이트 0건이며 수동 확인에서도 모든 필터가 `is None` 비교를 쓴다.

---

## 4. 독립 재계산 (연구 코드 미사용)

방법: `src/`의 어떤 모듈도 import하지 않고 numpy·scipy만으로 OLS/HC1(`(n/df)(X'X)⁻¹(Σe²xx')(X'X)⁻¹`), 양방향 평균제거(교대투영 자체 구현), 국가 군집 CR1(`G/(G−1)·(n−1)/(n−k_eff)`, `k_eff=k+흡수 FE`, df=G−1), z-표준화(ddof=1), 이차항·중앙값 hinge(그래디언트 델타법 CI), 오아사카–블라인더 2중·3분할을 처음부터 구현해 `results/analysis_results.json`의 수치 잎 **15,924개**를 대조했다(허용 상대오차 1e-7). 스크립트는 `.audit-s33/scripts/indep_data.py`·`indep_analysis.py`, 기록은 `.audit-s33/logs/indep_analysis_cmp.json`.

| 블록 | 규모 | 대조 결과 |
|---|---|---|
| 횡단면 연관(HC1) | 12모형 × 6사양(bivariate·income·human·main·main_excl_extreme·extended) × {n·df·r2·adj_r2·sd·std·raw·pp/10pp·VIF·계수 6개·extreme_info} = 4,622잎 | **불일치 0** |
| 공동 혁신 모형 | 3결과 × 9계수(std·raw) = 244잎 | **불일치 0** |
| 패널 2원 FE(CR1) | 16모형 × {main·bivariate·balanced·excl_extreme·n·국가수·연수·흡수 FE·within R²·SD·SD당·extreme_info} = 4,513잎 | **불일치 0** |
| 비선형(이차·hinge·사분위) | 7쌍 × {b1·b2·전환점·SE·CI·p·범위·기울기 min/max·격자 41점, knot 중앙값/q25/q75·below·change·above, 사분위 4개} = 3,443잎 | **불일치 0** |
| 격차 분해 | 선도–후발 3결과 + 소득 격차 2결과 × {Oaxaca(5구성) + 3분할(3항·합 항등식)} = 464잎 | **불일치 0** |
| 커버리지·집중도·기술통계·상관 | 지연 20계열·소득군 24·지역 21·연도별 5계열·세계 28변수·소득군 11변수·지역 5변수·집중도 6종·가중커버리지 5·순위 8·세계합계·기술통계 2세트·상관 6쌍 = 2,638잎 | **불일치 0** |

핵심 수치 재계산 결과(모두 저장값과 일치): 커버리지 R&D 2024 현재 32(14.7%)·2023 85·2022 86, 연구원 30(13.8%), 고기술 수출 144(66.4%), 논문 197(시차 1–2)·없음 20, 2022 R&D 표본 가중 GDP 89.9%·인구 67.9%, 핵심 10변수 완비 60(27.6%; 고소득 37/86=43.0%, 저소득 0/25); 집중도 R&D 2.0247조 달러·top1 36.9%·top5 75.2%·top10 86.6%·HHI 1938.8·Gini 0.8953, 특허 top5 86.8%, 연구원 64.8%, IP 수취 67.8%, 논문 54.9%, GDP 55.0%; 횡단면 HT·R&D main +0.2768 [0.0633, 0.4903] p 0.0119 N 70, bivariate +0.3199 p<0.001, 특허 +0.1829 (N 87), 논문 +0.2529 p 0.0615, 성장 bivariate 0.0623 p 0.4249 / main −0.0144 p 0.9372; 패널 HT·R&D +3.1911 [0.797, 5.585] p 0.0094 (N 1,210, 120개국, SD당 3.414), balanced +2.9021 (p 0.0498, N 561), excl_extreme +3.3333 (p 0.006), 성장·R&D −0.0211 p 0.9728, 성장·특허 −0.0034 p 0.0369 (SD당 −1.21); 비선형 제조업 VA·R&D 전환점 3.425% [2.239, 4.610] p<0.001, knot 1.0197, below 7.6037, change −7.5829 p 0.0077, above 0.0208 p 0.9851, 중고기술 4.848%·b2 −2.5789 p 0.0010·change −12.2234 p 0.0345; 격차 선도–후발 HT 11.711pp(23.201 vs 11.490), 설명 8.537 [2.133, 14.941] p 0.0101(72.9%), 미설명 3.174, 제조업 4.758(2.470, 51.9%, p 0.0831), 성장 0.259(0.066, 25.6%, p 0.8895), 소득 격차 14.60(18.08 vs 3.47), 설명 15.93(109.1%), 잔차 −1.32.

구현 세부도 일치: HC1은 `n/df` 배율, CR1은 `G/(G−1)·(n−1)/(n−k_eff)`(흡수 FE = 국가수+연도수−1), hinge "위" 기울기 = b1+b2 델타법 CI, 전환점 SE는 그래디언트법, 표준화는 ddof=1, VIF는 원척도 회귀의 1/(1−R²). 비선형 전환점 2쌍(HT·R&D −187.4, 제조업 VA·연구원 14,922)은 관측 범위 밖으로 표기되어 있다. **판정: 분석 계층의 수치·정의·방향은 전부 재현된다. 불일치 0.**

---

## 5. 인쇄 원고·국문 요약·표 감사

### 5.1 확인된 정합 (문제 없음)
- **PDF 17쪽, 55,770자**. 표 16개 전부 `\input`·참조되고 렌더링됨. 매크로 **1,241개 전부**가 `main.tex`/표에서 사용되고 `macro_claims.json`과 이름·값이 일치; 1,187개 경로 주장은 G10 라우팅을 통과했고, 헤드라인 매크로의 경로–값 결속(`SfXHtRdMain`→`cross_section.models.0.main.std.estimate` = +0.277, `SfPFHtRdMain`→`panel_fe.models.4.main.estimate` = +3.191, `SfNlMvRdTurn`→`nonlinear.pairs.1.quadratic.turning_point.estimate` = 3.42, `SfDecLeadHtGap`→`decomposition.leader_laggard.high_tech_exports.oaxaca.gap` = +11.71, `SfDecLeadHtShare`→`…share_explained×100` = 72.9, `SfConcRdHhi`/`SfConcRdGini`→`coverage.concentration.rd_usd.*` = 1939/0.895 등)을 직접 확인했다.
- **PDF 텍스트**: 14.7·89.9·67.9·27.6·75.2·86.6·1939·0.895·86.8·0.277·0.063·0.490·0.012·0.320·3.191·0.797·5.585·0.009·3.41·72.9·11.71·23.20·11.49·8.54·3.17·3.42·2.24·4.61·1.02·7.6037·−7.5829·0.0208·4.85·−12.2234·14.60·109.1·−1.32·2.02·36.9가 모두 인쇄돼 있고, `=<` **0회**, `p < 0.001` **12회**. 주 폰트 10.0 pt 지배(10 pt 34,944자 vs 8 pt 12,298자).
- **표 값 대조**: Table 6(소득군 커버리지)·Table 11(공동 모형)·Table 12 패널 민감도(균형 +2.902 p 0.050 N 561, 극단값 제외 +3.333 p 0.006)와 §4.3 극단값 제외·교육확장 수치(+0.217 p 0.110, +0.198 p<0.001, +0.216 p 0.239, +0.236 p 0.092, 교육확장 +0.427 p 0.004, +0.277 p 0.168, +0.353 p 0.025)를 결과 JSON과 대조해 **불일치 0**. 표 행–매크로 패밀리 173행 전부 통과.
- **방향어·인과 어휘**: 영문 원고의 `positive association`(IP payments·articles, SfPFIpPayArtMain=+0.0013), `negative association`(성장·특허, −0.003), `negative coefficient`(HT·articles, −0.004), `negative patent–growth panel coefficient`(SfPFGrowPatMain=−0.003) 4절, 국문의 `양의 연관(0.277)`, `음의 연관(−0.014)`, `음의 성장 연관(−0.003)` 3절이 저장 부호와 일치. 인과 어휘는 영·한 린트 0건이고 수동 스캔에서도 "no causal effect is identified", "not causal mediation", "descriptive" 같은 부정·한정 문장 외에 인과 동사가 없다(느슨한 인과 표현 "goes together with"는 연관 표현으로 한정 문맥).
- **초록·본문 핵심 수치**: 217·25파일 37.6 MB·5,208행·32(14.7%)·30(13.8%)·144(66.4%)·197·20·85·86·89.9%·67.9%·60(27.6%)·43.0%·0/25·2.02조·36.9%·75.2%·86.6%·1939·0.895·86.8%·54.9%·55.0%·+0.277 [0.063, 0.490] p 0.012 N 70·0.320·0.183·0.253·0.014·3.191 [0.797, 5.585] p 0.009·3.41·−0.021·−0.003·−1.21·3.42% [2.24, 4.61]·1.02%·7.6037·−7.5829·0.0208·4.85%·−12.2234·11.71·23.20·11.49·8.54·72.9%·3.17·4.76·2.47·51.9%·0.26·0.07·25.6%·14.60·18.08·3.47·15.93·109.1%·−1.32 — **전부 결과 JSON과 일치**.
- **요약 문서 전체 숫자 토큰 스윕**: `README.md`(180개)·`README.ko.md`(203개)·`manuscript_kr.md`(148개)·`AUDIT_CHECKLIST.md`(107개)의 모든 숫자 토큰이 결과·매크로·manifest 풀 안에 있다(풀 밖은 `SOURCE_DATE_EPOCH` 상수 `1798156800`뿐). `manuscript_kr.md` 상단 SHA 토큰 `ce1abccc…`가 실제 `results/analysis_results.json` 해시와 일치. 매크로 수 표기 1,241(매크로 16·그림 6·17쪽·참고문헌 22편) 일치. `audit_repo` 5b(상태 지표)·5e(상태 문구) 0 불일치.
- **`RESEARCH_INDEX.json` S33 항목**: key numbers 7개 블록의 수치·방향·레코드가 저장 결과와 전부 일치(예: "Manufacturing VA: R&D 0.255 (p=0.240), patents 0.247 (p<0.001), researchers 0.388 (p=0.036)", "balanced +2.902 (p=0.050), excl. extreme +3.333 (p=0.006)", "IP payments with articles 0.0013 (p=0.044)", "N=1210, 120 countries")이며 PDF·README와도 일치. 검증란의 게이트 수치("pytest passed", 1,241 매크로, 16표, 6그림, 17쪽, 77 소수, 12회 bound p, 32레코드/95검사, 4 EN + 3 KR절, 173행, 10.0 pt, 최소 7.97 pt, 표 지배 4, 경고 0, PDF `fa15817d…`)도 실제와 일치. **다만 ZIP 해시만 불일치(§5.2 m3).**
- **한계·투명성 서술**: 관찰적 연관·비인과, 86개국 R&D 표본, 불균형 패널, 보고 지연·빈티지, R&D 지출의 수행 주체 무관, 특허·논문·수출의 개념 의존, 극단값·hinge 매듭이 추정 절단점이 아님, 28모형 다중검정, 격차 분해의 서술적 성격, 결측 대체 없음, 제3자 검증 미실행(작성 시점 기준) — 어느 것도 과장·누락 없음.

### 5.2 발견된 불일치 (상세는 §8)
- **M1**: `manuscript_kr.md` 37–39행에서 34–36행의 결론 문장이 거의 그대로 **중복**되고, 뒤에 붙은 "10년 1인당 성장률과는 음의 연관(-0.014)이 관측되지 않습니다"가 저장 결과와 어긋난다. 저장 결과는 10년 성장·R&D main **점추정 −0.014(음수)**·p=0.937로 **0과 구분되지 않음**이고(같은 문단 앞문장이 "0과 구분되지 않습니다"로 정확히 서술), 영문 원고 PDF는 "every innovation coefficient is small and indistinguishable from zero (R&D −0.014, p 0.937)"로 정확하다. `README.md`·`README.ko.md`·`RESEARCH_INDEX.json`도 정확하다. "관측되지 않습니다"는 음의 점추정이 있다는 사실을 부정하는 뜻으로 읽히고, 바로 앞문장과도 모순된다. G11 방향어 게이트는 "음의 … -0.014"의 부호 일치만 보므로 이 문장을 통과시켰다(§7.3).
- **m3**: `knowledge/RESEARCH_INDEX.json` S33 `validation.measured[6]`이 "ZIP SHA-256 **f6b1039fc763ace9471e691a664f5656a8c7e4262af5cbb50578527186a97613** (93 entries)"를 기록하지만 실제 ZIP은 **`01dfdd756ae965e49ebc82feb0a1a9cbbbedc138d5cc90236bee1cefd5a74440`**(4,895,394 B, 93엔트리, 폴더와 93/93 바이트 동일, 재빌드 동일)이다. 같은 줄의 PDF 해시(`fa15817d…`)와 `analysis_results.json` 해시(`ce1abccc…`)는 맞는다. ZIP 재빌드(00:30:57) 뒤에 인덱스가 쓰였는데(00:31:48) 해시만 이전 빌드 값이 남은 것으로 보인다.

---

## 6. 그림 6개 점검 (직접 열람 + 재생성 검증)

그림 6개는 `make_figures.py` 재실행으로 **바이트 동일** 재생성됐고(6/6), `figures/`↔`paper/figures/` 6/6 동일하며, 모든 좌표가 결과 JSON 필드에서 파생된다(하드코딩 없음). 육안·확대 점검:

- **fig1**: (a) 5개 계열 2020–2024 값(R&D 87/90/86/85/32, 연구원 79/84/83/77/30, 특허 121/116/120/121/121, 논문 197/197/197/197/0, 고기술수출 165/166/164/163/144)이 결과와 일치. **(b) 표시 결함(m1)**: 하단 중앙 범례(`Current (lag 0)` / `Lag 1-2` / `Stale > 2` / `Never`, ncol=2)가 맨 아래 **`GDP per capita` 막대 위에 겹쳐** 그려져 막대의 0–60% 구간과 범례 글자가 겹친다. 같은 그림이 **인쇄 PDF 6쪽 Figure 1**에도 그대로 실려 있다(확대 캡처 `.audit-s33/logs/fig1b_zoom.png`).
- **fig2**: (a) Lorenz 곡선 6개(Gini R&D 0.895·연구원 0.836·특허 0.943·논문 0.888·IP 0.921·GDP 0.879), (b) top1/top5/top10 막대(R&D 36.9/75.2/86.6, 특허 49.9/86.8/92.3, GDP 23.7/55.0/67.5 등) — 모두 결과와 일치, 겹침 없음.
- **fig3**: (a) 산점도 + 이차 적합 + 사분위 평균 4점, (b) 12개 main 표준화 베타와 CI(R&D→HT +0.277 [0.063, 0.490], 성장·R&D −0.014 [−0.377, 0.348] 등) — 결과와 일치.
- **fig4**: 제조업 VA(전환점 3.42%, knot 1.02%)·중고기술 VA(4.85%) 곡선과 사분위 평균 — 결과와 일치. 제목이 원시 변수명(`manuf va vs R&D intensity, 2022`, `med high tech va vs R&D intensity, 2022`)인 점은 미관상 아쉬움(경미 참고, 차단 아님).
- **fig5**: 16개 패널 2원 FE 계수(SD당; HT·R&D +3.41 [0.85, 5.97], 성장·특허 −1.21 등) — 결과와 일치.
- **fig6**: (a) 고기술 격차 11.71pp 구성요소(Log GDP +6.82, Tertiary −4.44, Investment +0.64, Internet +4.43, Trade +1.09), (b) 관측·설명·미설명 막대 — 값은 일치. **(a) 표시 결함(m2)**: `Gross capital formation` 막대의 값 라벨 **`+0.64`의 `+`가 잘려 "0.64"로만 보인다**(흰 글씨를 막대 안쪽 `v−0.12`에 `ha='right'`로 그려 `+`가 막대 밖 흰 배경에 떨어져 사라짐; 확대 캡처 `.audit-s33/logs/fig6a_zoom.png`).

---

## 7. 적대적 변조 탐지 시험

### 7.1 설계
격리 사본을 매 건 원상 복구한 뒤 변조 → `check_numbers.py --json` 실행으로 탐지 여부를 측정했다(60건). 범주: 원시·가공 자료(A·B), 결과·주장·매크로·표·PDF·ZIP·문헌·문서(C), 밀봉 재빌드 변형(C*b·D), 전체 파이프라인 정합 변조(D1·D2).

### 7.2 결과 요약
- **합계 53/60 탐지(88.3%)**, 미탐지 7건(전부 밀봉).
- **비밀봉 41/41 탐지(100%)**: 값을 바꾸면 G2(manifest)·G7(재유도)·G3(주장 값)·G8(PDF 주장 값)·G10(분석 재실행·bib 해시)·G4(표 패밀리)·G1(그림·vacuous·privacy·상태 SHA)·G5/G6(인과 린트)·G6/G7(국문 소수)·G11(문서 토큰·레코드·방향어) 중 하나 이상이 잡는다. 그중 **6건(C5, C10, C14, C17, C24, C27)은 ZIP 바이트 대조(G9)에만** 걸렸다. 원자료 파일 삭제(A4)는 게이트가 예외(FileNotFoundError)로 중단돼 탐지로 셌다.
- **밀봉(변조 후 ZIP/PDF/해시 재빌드) 19건 중 12건 탐지(63.2%)**: 문서 토큰·레코드(C12b·C13b·C15b), 표 패밀리(C4b·C6b), 국문 방향어(C8b), 인과 린트 어휘 내 인과문(C25b·C26b), 영문 방향어(C7b), 주장·매크로 불일치(C3b, G10의 분석 재실행 바이트 차이), 전체 파이프라인 원자료 변조(D1, 문서 미갱신 → G11·G6), 가공 CSV 정합 재실행(D2 → G7)이 탐지됐다. 미탐지 7건은 §7.3.

### 7.3 미탐지 7건과 게이트 공백
| # | 변조(밀봉 후) | 왜 통과했나 |
|---|---|---|
| 1 | **C14b** `manuscript_kr.md` "0.253 SD, p=0.061"→"0.254 SD, p=0.061" + ZIP | 국문 소수 게이트(G6/G7_kr_decimal_pool)와 G11 문서 소수 풀은 "풀 소속"만 본다. 0.254는 다른 저장값(0.2539 반올림)이라 풀에 있다 |
| 2 | **C24b** `README.ko.md` "작은 **음의** 성장 연관(-0.003…"→"**양의** …" + ZIP | G11 방향어–부호 결속은 `paper/main.tex`와 `manuscript_kr.md`만 대조하고 **`README.md`·`README.ko.md`는 검사하지 않는다** |
| 3 | **C5b** `tab_cs_main` HT·R&D main 셀 매크로를 같은 패밀리의 bivariate 매크로로 치환 + ZIP·PDF | G4 행 패밀리가 접두(`XHtRd`)까지만 봐서 **열/명세(main vs bivariate) 구분이 없다**. G3·G8은 값 결속이라 통과 |
| 4 | **C27b** `tab_cs_main` HT exports의 Researchers 행과 Resident patents 행을 **통째로(라벨+매크로)** 맞바꿈 + ZIP·PDF | 각 행의 라벨과 매크로 패밀리는 여전히 일치하고 모든 매크로가 쓰이며 PDF 주장 값도 남아 있다. **행–값 의미 pin·표 값 재유도가 없다**(L-233의 음성 대조는 "숫자 꼬리만" 맞바꾸는 경우라 이 스왑은 피해 간다) |
| 5 | **C10b** `manuscript_kr.md`에 "R&D는 수출을 증가시킨다." 삽입 + ZIP | 한국어 인과 린트의 결과명사 목록(`OUTCOME_KR`: 지출·부채·재정·수입·성장·물가·위기·적자·교육·보건·의료·세수·투자)에 **`수출`이 없고 `수입`만 있다**. 이 연구의 주 결과(고기술 수출)에 대한 인과 주장이 통과한다 |
| 6 | **C16b** `main.tex` 산문 `\SfPFHtRdMain{}\\,pp`→`\SfPFHtPatMain{}\\,pp` + bib 해시 재동기 + PDF + ZIP | G3은 매크로 "정의=주장=사용" 집합만 보고(둘 다 다른 문장에서 사용 중), **문장–매크로 문맥 pin이 없다**. G11 방향어는 방향 단어 절만 본다 |
| 7 | **C9b** `main.tex`에 "Higher R&D intensity causes higher high-technology exports." 삽입 + bib·PDF·ZIP | English causal lint의 결과명사 목록(`spending|debt|balance|…|growth|inflation|…`)에 **`exports`가 없다**. 같은 린트가 "spending … growth"(C25b)는 탐지하므로 어휘 공백이다 |

**참고(이론상 잔여)**: 전 파이프라인을 다시 돌리고 **요약 문서·인덱스까지 새 숫자로 다시 쓴** 원자료 변조(D1의 완전판)는 내부 게이트로는 원리상 탐지할 수 없고 외부 1차 출처 실시간 재조회로만 잡힌다. 이번 감사의 실시간 재조회(§3.1)는 그 경우를 탐지한다(예: A1 변조 USA 2022 R&D 3.48097→3.98097은 재조회 원자료와 불일치).

**참고(게이트 순서)**: G10이 G11보다 먼저 실행되고 G10이 `analysis.py`를 제자리 재실행해 `results/analysis_results.json`을 원래 값으로 되돌린다. 그래서 C3b(results·매크로·PDF를 함께 0.300으로 바꾸고 문서는 구 값 유지)는 G10("재실행 결과 JSON 바이트 변경")만 잡았고, G11의 문서 레코드 검사는 복원된 결과를 읽어 조용했다. 탐지는 됐지만 문서 레코드 결속이 이 경우 실질적으로 작동하지 않은 것은 기록해 둔다.

### 7.4 탐지된 53건 상세
| ID | 변조 내용 | 결과 | 트리거 게이트 |
|---|---|---|---|
| A1 | WDI 원자료 USA 2022 R&D/GDP +0.5 (manifest 미갱신) | 탐지 | G2, G7, G9 |
| A2 | A1 + manifest 재동기 | 탐지 | G7, G9 |
| A3 | manifest에 `generated_at` 추가 | 탐지 | G2, G9 |
| A4 | OWID 원자료 1파일 삭제 | 탐지 | 예외(FileNotFoundError) |
| A5 | panel.csv 실제 0값 1개 결측화 | 탐지 | G7, G9, G10, G11 |
| A6 | panel.csv growth10 부호 반전 | 탐지 | G7, G9, G10 |
| A7 | WDI 원자료 FRA R&D/GDP −8 + manifest 재동기 | 탐지 | G7, G9 |
| B1 | cross_section USA rd_gdp +0.1 | 탐지 | G7, G9, G10, G11 |
| B2 | panel USA 2015 gdp_growth +1.0 | 탐지 | G7, G9, G10, G11 |
| B3 | economy_coverage `has_core_innovation_2022` 같은 소득군 두 행 맞바꿈 | 탐지 | G7, G9 |
| B4 | coverage_lag status current→never | 탐지 | G7, G9, G10, G11 |
| B5 | coverage_by_year 2022 R&D 86→87 | 탐지 | G7, G9, G10, G11 |
| B6 | owid_crosscheck n_rel_gt_1pct 198→199 | 탐지 | G7, G9, G10, G11 |
| B7 | cross_section 1행 삭제 | 탐지 | G7, G9, G10, G11 |
| C1 | results JSON 0.2768→0.30 (매크로 미갱신) | 탐지 | G3, G9, G10 |
| C2 | macros.tex +0.277→+0.278 | 탐지 | G3, G9 |
| C3 | results·claim·macro 함께 0.300 (PDF 미재빌드) | 탐지 | G8, G9, G10 |
| C4 | tab_cs_main HT·R&D main 매크로→Researchers main (다른 패밀리) | 탐지 | G4, G9 |
| C5 | tab_cs_main HT·R&D main 셀→bivariate 매크로 (같은 패밀리) | 탐지 | G9만 |
| C6 | tab_panel_fe GDP growth 두 행의 예측변수 라벨만 맞바꿈 | 탐지 | G4, G9 |
| C7 | main.tex "positive association"(+0.0013)→"negative association" | 탐지 | G11, G10(bib), G9 |
| C8 | manuscript_kr "양의 연관(0.277"→"음의 연관(0.277" | 탐지 | G11, G9 |
| C9 | main.tex 인과 문장("causes higher high-technology exports") | 탐지(비밀봉) | G10(bib), G9만 (린트 미탐) |
| C10 | manuscript_kr 인과 문장("R&D는 수출을 증가시킨다") | 탐지(비밀봉) | G9만 (린트 미탐) |
| C11 | main.tex `$p\,\SfXHtRdBivP$`→`$p=\SfXHtRdBivP$` (=< 조판) | 탐지 | G3, G9, G10 |
| C12 | README "top five hold 75.2%"→"75.3%" | 탐지 | G11, G9 |
| C13 | README "0.183 SD"→"0.184 SD" | 탐지 | G11, G9 |
| C14 | manuscript_kr "0.253 SD"→"0.254 SD" | 탐지(비밀봉) | G9만 |
| C15 | manuscript_kr "1,241 매크로"→"1,242 매크로" | 탐지 | G11, G1(상태 지표), G9 |
| C16 | main.tex 산문 `\SfPFHtRdMain`→`\SfPFHtPatMain` | 탐지(비밀봉) | G10(bib), G9만 |
| C17 | ZIP 내부 README만 변조 | 탐지 | G9 |
| C18 | refs.bib 연도 +1 | 탐지 | G10(bib), G9 |
| C19 | figures/fig1 바이트를 fig2로 교체 | 탐지 | G1(figures), G10, G9 |
| C20 | tests에 `assert True` 추가 | 탐지 | G1(vacuous), G9 |
| C21 | README에 절대경로 문자열 추가 | 탐지 | G1(privacy), G9 |
| C22 | manuscript_kr 상태 SHA 마지막 자리 변조 | 탐지 | G1(상태 SHA), G9 |
| C23 | RESEARCH_INDEX S33 key number 75.2%→75.4% | 탐지 | G11(소수 풀 밖) |
| C24 | README.ko "음의 성장 연관"→"양의 성장 연관" | 탐지(비밀봉) | G9만 |
| C25 | main.tex 인과 문장("spending increases growth") | 탐지 | G6(린트), G5, G10, G9 |
| C26 | manuscript_kr 인과 문장("지출은 성장을 높인다") | 탐지 | G6(린트), G9 |
| C27 | tab_cs_main 두 행 통째 스왑 | 탐지(비밀봉) | G9만 |
| C12b | C12 + ZIP 재빌드 | 탐지 | G11 |
| C13b | C13 + ZIP 재빌드 | 탐지 | G11 |
| C15b | C15 + ZIP 재빌드 | 탐지 | G11, G1 |
| C4b | C4 + ZIP 재빌드 | 탐지 | G4 |
| C6b | C6 + ZIP 재빌드 | 탐지 | G4 |
| C8b | C8 + ZIP 재빌드 | 탐지 | G11 |
| C7b | C7 + bib·PDF·ZIP 재빌드 | 탐지 | G11 |
| C25b | C25 + bib·PDF·ZIP 재빌드 | 탐지 | G6(린트), G5 |
| C26b | C26 + ZIP 재빌드 | 탐지 | G6(린트) |
| C3b | C3 + bib·PDF·ZIP 재빌드 | 탐지 | G10 |
| D1 | WDI 원자료 +0.5 + manifest 재동기 + build_data→analysis→tables→figs→bib→PDF→ZIP (문서 미갱신) | 탐지 | G11, G7(국문 소수 풀), G6 |
| D2 | cross_section 1셀 +0.1 + analysis→…→ZIP (build_data 미실행) | 탐지 | G7, G11, G7(국문 소수 풀), G6 |
| (미탐지 7건) | C14b, C24b, C5b, C27b, C10b, C16b, C9b | **미탐지** | — (§7.3) |

**함의**: 게이트는 ① 값이 바뀌는 변조(원자료·가공·결과·매크로 정의·주장 값), ② 바이트 지문이 남는 변조(ZIP·PDF·그림·bib·상태 SHA·manifest), ③ 방향어–부호(main.tex·manuscript_kr.md), ④ 풀 밖 소수·표 패밀리·헤드라인 토큰·문서 레코드, ⑤ vacuous·privacy에는 강하다. 남는 구멍은 **같은 패밀리 안의 명세 치환·표 행 통째 스왑·산문 매크로 의미 치환**, **README/README.ko 방향어**, **풀 소속 국문 소수의 문맥 치환**, **인과 린트 결과명사 어휘 밖의 인과 주장(수출·특허·논문)**, 그리고 **문서까지 정합하게 다시 쓴 원자료 변조**다. 현재 수치·결론의 정확성 결함이 아니라 게이트의 잔여 위험이므로 §8의 경미 m4로 기록하고 §9에서 보강을 권고한다.

---

## 8. 결함 목록

### 치명 (C) — 0건

### 중대 (M) — 1건

| # | 내용 | 근거 |
|---|---|---|
| M1 | **`manuscript_kr.md` 결론 37–39행에 중복 문장이 있고 결과를 오서술**: 34–36행의 "2022년 횡단면에서 R&D/GDP가 1 SD 높으면 … 0.277 SD(95% CI 0.063~0.490, p=0.012, N=70) … 10년 1인당 실질 GDP 성장률은 단변량 0.062(p=0.425), 통제 후 −0.014(p=0.937)로 0과 구분되지 않습니다"가 37–39행에서 거의 그대로 반복되고, 뒤에 "**2022년 횡단면에서 R&D/GDP가 높을수록 첨단기술 수출 비중은 양의 연관(0.277 SD(95% CI 0.063~0.490, p=0.012, N=70))을 보이지만, 10년 1인당 성장률과는 음의 연관(-0.014)이 관측되지 않습니다**"라는 문장이 붙는다. 저장 결과는 10년 성장·R&D main **점추정 −0.014(음수)**, p=0.937로 **0과 구분되지 않음**이며(앞문장이 정확), 영문 원고 PDF·`README.md`·`README.ko.md`·`RESEARCH_INDEX.json`은 모두 정확하다("null", "indistinguishable from zero", "0과 구분되지 않습니다"). "관측되지 않습니다"는 음의 점추정이 존재한다는 사실을 부정하는 뜻으로 읽히고 앞문장과 모순된다. G11 방향어 게이트는 "음의 … -0.014"의 부호만 대조해 통과시켰다(부정어 "관측되지 않습니다" 미검사) | `manuscript_kr.md` 34–39행; `results/analysis_results.json` `cross_section.models[8].main.std.estimate = −0.0144, p = 0.9372`; `paper/main.tex` "every innovation coefficient is small and indistinguishable from zero (R&D −0.014, p 0.937)"; `paper/macros.tex` `\SfXGrTenRdMain{-0.014}`, `\SfXGrTenRdMainP{0.937}`; `README.ko.md` 33행 |

### 경미 (m) — 4건

| # | 내용 | 근거 |
|---|---|---|
| m1 | **fig1(b) 하단 범례가 맨 아래 `GDP per capita` 막대 위에 겹침** — 범례(`Current (lag 0)`/`Lag 1-2`/`Stale > 2`/`Never`, ncol=2, `loc="lower center"`)가 막대의 0–60% 구간과 글자까지 겹쳐 막대를 가린다. 같은 그림이 **인쇄 PDF 6쪽 Figure 1**에도 실려 있다 | `figures/fig1_coverage.png`(1,639×619), `paper/figures/fig1_coverage.png`, `paper/main.pdf` 6쪽; `src/make_figures.py` `ax2.legend(loc="lower center", ncol=2, …)`; 확대 캡처 `.audit-s33/logs/fig1b_zoom.png` |
| m2 | **fig6(a) `Gross capital formation` 막대의 라벨 `+0.64`가 "0.64"로만 보임** — 흰 글씨를 막대 안쪽 `v−0.12`에 `ha='right'`로 그려 `+`가 막대 밖 흰 배경에 떨어져 사라진다. 다른 라벨(+6.82, −4.44, +4.43, +1.09)은 정상 | `figures/fig6_decomposition.png`; `src/make_figures.py` `ax1.text(v - 0.12 if v >= 0 else v + 0.12, …, color="white")`; 확대 캡처 `.audit-s33/logs/fig6a_zoom.png` |
| m3 | **`knowledge/RESEARCH_INDEX.json` S33 검증란의 ZIP SHA-256이 실제와 불일치** — "ZIP SHA-256 `f6b1039f…` (93 entries)"로 적었으나 실제 ZIP은 `01dfdd75…`(4,895,394 B, 93엔트리, 폴더와 93/93 동일, 재빌드 동일). 같은 줄 PDF·analysis 해시는 맞음. ZIP 재빌드(00:30:57) 뒤 인덱스 작성(00:31:48) 때 이전 빌드 해시가 남은 것으로 보임 | `knowledge/RESEARCH_INDEX.json` S33 `validation.measured[6]`; `global_rd_innovation_gap_package.zip` SHA-256 `01dfdd756ae965e49ebc82feb0a1a9cbbbedc138d5cc90236bee1cefd5a74440`; `src/build_package.py` 재빌드 결과 동일 |
| m4 | **게이트 변조 공백(잔여 위험, §7.3)**: 밀봉 재빌드 후 7/19 유형 미탐지 — 같은 패밀리 명세 치환(C5b), 표 행 통째 스왑(C27b), 산문 매크로 의미 치환(C16b), README/README.ko 방향어(C24b), 풀 소속 국문 소수 문맥 치환(C14b), 인과 린트 결과명사 어휘 밖 인과 주장(C9b·C10b). 비밀봉 6건(C5·C10·C14·C17·C24·C27)은 G9(ZIP)에만 의존. G10이 G11보다 먼저 실행돼 결과 JSON을 복원하므로(C3b) 문서 레코드 결속이 그 경우 작동하지 않음 | §7.2–7.4; `src/check_numbers.py` G4·G6/G5(린트 어휘 `CAUSAL_EN`/`OUTCOME_KR`)·G11(`check_direction_words`가 `main.tex`·`manuscript_kr.md`만)·G10 |

---

## 9. 권고·다음 단계

1. **M1 정정**: `manuscript_kr.md` 37–39행의 중복 문장("2022년 횡단면에서 R&D/GDP가 높을수록 … 음의 연관(-0.014)이 관측되지 않습니다")을 삭제한다(34–36행만 남김). 굳이 남기려면 "10년 1인당 성장률과의 연관은 −0.014(p=0.937)로 0과 구분되지 않습니다"로 고친다. `build_package.py`로 ZIP을 재빌드하고 `check_numbers.py --json`(0 findings)·`pytest`를 재실행한다(analysis·PDF·매크로는 불변, 국문 요약 상단 SHA 토큰도 유효).
2. **m1·m2 정정(그림 재생성)**: fig1(b) 범례를 막대와 겹치지 않게(예: 축 아래 바깥 `bbox_to_anchor=(0.5, −0.22)` 또는 `fig.legend`) 옮기고, fig6(a) 라벨은 부호를 포함해 막대 안에 들어가도록(짧은 막대는 막대 오른쪽 바깥 검은 글씨로) 바꾼 뒤 `make_figures.py`→Tectonic 재컴파일→`build_package.py`→`check_numbers --json`·`pytest`를 다시 돌린다. fig4 제목의 원시 변수명(`manuf va`, `med high tech va`)도 이때 사람이 읽는 이름으로 다듬기를 권한다(선택).
3. **m3 정정**: `knowledge/RESEARCH_INDEX.json` S33 `validation.measured[6]`의 ZIP 해시를 최종 ZIP의 실제 SHA-256으로 맞춘다(문서 정정마다 ZIP이 바뀌므로 재빌드 뒤의 해시를 적는다). ZIP·PDF 해시는 산출물이 바뀔 때마다 함께 갱신할 것.
4. **게이트 보강 — 표 의미 pin(§7.3-3·4)**: G4 행 패밀리에 **열/명세 토큰**(main·biv·bal·xc 등)을 포함하고, 각 표 셀의 매크로 값을 결과 경로에서 재유도해 표 행–라벨–값의 의미를 대조한다(행 통째 스왑 차단). `tab_cs_main`·`tab_panel_fe`·`tab_nonlinear`·`tab_decomp`부터.
5. **게이트 보강 — 문서·린트 어휘(§7.3-1·2·5·7)**: (a) `README.md`·`README.ko.md` 방향어를 G11 방향어 검사에 포함, (b) `OUTCOME_KR`·`CAUSAL_EN` 결과명사 목록에 이 연구의 결과(`수출`, `특허`, `논문`, `연구원`, `exports`, `patents`, `articles`, `researchers`)를 추가, (c) 국문 소수는 풀 소속이 아니라 문맥(허용 토큰 목록 또는 레코드 순서) pin으로, (d) 표·산문 매크로를 문장/셀 문맥 단위로 결속(§7.3-6).
6. **후속 상태 갱신**: M1·m 정정 뒤 작성자 측이 `README.md`·`README.ko.md`·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`의 "Third-party independent verification: **not run**" 문구와 `knowledge/RESEARCH_INDEX.json` S33 항목의 검증 상태·보고서 경로를 이 보고서(2026-12-26, 8.0/10, 조건부 보류)로 갱신한다. 정정 후 `build_package.py` → `pytest -q tests` → `check_numbers.py --json` → `audit_repo.py --skip-tests` 재실행을 권고한다.

---

## 10. 부록 — 검증 산출물·재현

- **원본 불변**: 감사 시작 시점 격리 사본 해시 `.audit-s33/logs/hash_before_pipeline.txt`(96파일)와 종료 후 원본 `.audit-s33/logs/sha_orig_after.txt`(96파일) — 96/96 동일, 보고서 추가 후 97파일. `git commit`/`push` 없음.
- **격리 사본**: `.audit-s33/repo/TH-Lab/`(연구 폴더 + knowledge·platform·tests·docs 골격), `.audit-s33/study/`(연구 폴더 단독), `.audit-s33/tamper/TH-Lab/`(변조 시험용, 매 건 원상 복구).
- **독립 스크립트**: `.audit-s33/scripts/indep_data.py`(가공 표 재구성·경계·0값·OWID), `indep_analysis.py`(핵심 분석 15,924항목 대조), `live_check.py`(WDI 21지표 + 메타 + OWID 3개 + 탐침 실시간 재조회), `tamper_harness.py`(변조 60건).
- **기록**: `.audit-s33/logs/check_numbers_repo.json`(격리 check_numbers 출력), `live_result.json`(실시간 대조), `indep_analysis_cmp.json`(15,924항목 비교), `tamper_results.json`(변조 60건), `audit_repo.out`, `verify_bib.out`, `tectonic.out`, `fig1b_zoom.png`·`fig6a_zoom.png`·`pdf_page_{1,6,10,17}.png`, `sha_orig_after.txt`.
- **해시 요약**: `results/analysis_results.json` `ce1abccc…`(재실행 동일), `paper/main.pdf` `fa15817d…`(`SOURCE_DATE_EPOCH=1798156800` 재현, 693,336 B, 17쪽), `paper/main.tex` `4f45f7c5…`, `paper/macros.tex` `09e89a59…`, `paper/refs.bib` `39aaea3d…`, `results/macro_claims.json` `aea55282…`, `results/bib_verification.json` `ab4868d3…`(live 재실행 동일), `data/manifest.json` `1574281c…`, `data/data_inventory.json` `97b9936f…`, `global_rd_innovation_gap_package.zip` `01dfdd75…`(4,895,394 B, 93엔트리).

---

## Round 2 — 수정본 제3자 독립 재감사 (2026-12-26)

**검증자**: Round 1과 같은 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않음). **검증일**: 2026-12-26 (KST).
**대상**: Round 1 지적(M1, m1–m4) 수정본(`audit_response.md`, 2026-12-26 기준).
**격리 사본**: 저장소 밖 작업 영역의 `.audit-s33-r2/`(연구 폴더 + `knowledge/`·`platform/`·`tests/`·`docs/` 골격 사본; `.git`과 비공개 패턴 파일 `.thlab_private_patterns.txt`는 복사하지 않았고, 개인정보 스캔에만 원본 패턴 파일 **경로**를 환경변수 `THLAB_PRIVATE_PATTERNS`로 읽기 전용 참조). 변조 시험은 별도 사본 `tamper/TH-Lab/`에서 매 건 원상 복구 후 수행했다. 원본 연구 폴더 98개 파일(캐시 제외)의 SHA-256이 감사 시작·종료 시점에 **98/98 동일**했고, Round 1 보고서 본문(앞 44,870바이트, SHA-256 `60a25b21b057b88ddb698b64c4ef4296e6e9af839ae53dced5691623306ba4fa`)은 바이트 단위로 불변이다(이 `## Round 2` 섹션만 append). `git commit`/`push` 없음, `TH-Lab/docs/`·`platform/`·`knowledge/` 수정 없음.

### R2.1 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.5 / 10** (Round 1 8.0 대비 **+0.5**) |
| 판정 | **공개 가능** — Round 1의 중대 M1과 경미 m1·m2·m3가 전부 해소됐고, 수정본의 게이트·재현·무결성이 격리 사본에서 전부 재확인됐다. m4(게이트 공백)는 **부분 보강** — Round 1 미탐지 밀봉 변조 7종 중 6종이 탐지로 전환됐고 잔존 1종(C14b)과 추가 탐침 13종 중 7종이 비차단으로 남으나, 모두 현 수치·결론의 정확성 결함이 아닌 잔여 위험이다 |
| 치명 (C) | **0건** |
| 중대 (M) | **0건** |
| 기존 미해소 | **0건** — M1·m1·m2·m3 해소 확인, m4는 부분 보강(6/7 전환)·잔여 위험 유지 |
| 신규 결함 | **경미 1건** (R2-m1: `knowledge/LESSONS_LEARNED.md` L-235의 방어 규칙 중 "부정 술어 거부·결론 문장 pin"이 코드에 미구현 — 문서–구현 불일치, 수치·결론 영향 없음). 중대·치명 신규 0건 |
| Round 1 미탐지 변조 7종 재시험 | **6/7 탐지 전환(85.7%)** — C5b·C24b·C27b·C10b·C16b·C9b 탐지, C14b(국문 풀 소속 소수 0.253→0.254) 미탐지 잔존 (§R2.4) |
| 추가 우회 탐침 | **13종 중 6종 탐지 / 7종 미탐지** (§R2.5) |
| 단위 테스트 | **63 passed** (6.23 s, 격리 저장소 레이아웃 사본) |
| 수치 감사 | **PASS (0 mismatches, 0 findings)** — G1–G11 전부 0. G4 173행·1,232셀 pin, G5 문맥 pin 17문장, G8 17쪽·10.0 pt·최소 긴 줄 7.97 pt·표 지배 4·로그 경고 0·bound p 12=12, G11 레코드 32건/95검사·방향어 EN 4 + KR 2 + README.ko 1 + README.md 1·국문 소수 73, 매크로 1,241, 표 16, 그림 6, ZIP 93엔트리 |
| 문헌 검증(live) | **PASS 22/22** (DOI 16 + URL 6, cited 22, uncited 0, errors 0); 재실행 `bib_verification.json` `ab4868d3…` **바이트 동일** |
| LaTeX / ZIP | Tectonic 0.17.0(`SOURCE_DATE_EPOCH=1798156800`) **17쪽, TeX 경고 0, PDF 바이트 동일**(`873ee182…`, 689,943 B, `main.log` 동일); ZIP **93엔트리, 재빌드 바이트 동일**(`90727d60…`, 4,891,300 B, 93/93 폴더와 동일, `testzip()` None, 정렬, 단일 접두) |
| 데이터·파이프라인 재현 | `build_data.py`→가공 6CSV+`data_inventory.json`, `analysis.py`→`analysis_results.json` **`ce1abccc…` 불변**, `build_tables.py`→`macros.tex` `09e89a59…`·`macro_claims.json` `aea55282…`, `make_figures.py`→PNG 6개×2폴더 — 전 과정 재실행 후 원본 98파일 **98/98 바이트 동일**. 실시간 원자료 spot-check 2건(WDI `GB.XPD.RSDV.GD.ZS` `ac051871…`, OWID `research-spending-gdp.csv` `211bd0f5…`) **바이트 일치**. `data/raw/` 26파일이 Round 1 검증 시점 사본과 바이트 동일이므로 Round 1 §3.1의 실시간 24/24 대조는 그대로 유효 |
| 저장소 감사 | `audit_repo.py --skip-tests`(격리 사본, 비공개 패턴 활성) → **S33 관련 오류 0**(격리 사본에 타 연구가 없어 RESEARCH_INDEX의 타 연구 경로 오류 1,242건만 잔존), vacuous 0, 5b 0 불일치, 5c 0, 5e 오래된 문구 0, docs 검증 OK, 개인정보/경로 스캔 **0건**(text 134 / pdf 1 / zip 엔트리 93) |
| 불변 확인 | `results/analysis_results.json` **`ce1abcccfa18e1529aab2d118ebaca1f2582cdcc77622dd86e7c3bc6cf0dd49d`**, Round 1 보고서 본문 **`60a25b21…`** 동일 |

한 줄 요약: **M1(중복 문장 삭제·"점추정은 음수이지만 0과 구분되지 않습니다"로 정비, 독립 HC1 재계산과 일치)·m1(fig1(b) 범례를 축 밖으로, PNG `ab6fc267…`·PDF 6쪽에서 겹침 소멸)·m2(fig6(a) `+0.64` 막대 밖 검은 글씨, PNG `24d223c1…`·PDF 15쪽에서 전체 표시)·m3(`RESEARCH_INDEX`의 ZIP `90727d60…`·PDF `873ee182…`·analysis `ce1abccc…` 모두 실제 파일과 일치)가 해소됐고, 63 테스트·수치 감사 0 findings·문헌 live 22/22·Tectonic PDF 바이트 동일·ZIP 93/93 재빌드 동일·저장소 감사 개인정보 0이 격리 사본에서 재현됐다. Round 1 미탐지 밀봉 변조 7종 중 6종이 탐지로 전환되고 C14b만 잔존하며, 추가 탐침 13종 중 7종(P3·P5·P6·P8·P9·P11·P12)이 여전히 비차단이다. 중대·치명 결함은 0건이고 신규 경미 1건(L-235 방어 규칙 미구현 서술)만 남는다.**

### R2.2 Round 1 지적 전건 해소 확인

| # | Round 1 지적 | 확인 결과(근거 포함) |
|---|---|---|
| M1 | `manuscript_kr.md` 37–39행 중복 문장과 "음의 연관(-0.014)이 관측되지 않습니다" 오서술 | **해소** — 중복 문장 삭제. 34–37행 결론이 "R&D/GDP는 다섯 통제 후 첨단기술 수출 비중과 양의 연관(0.277 SD(95% CI 0.063~0.490, p=0.012, N=70))을 보입니다(단변량 0.320 SD). … 10년 1인당 실질 GDP 성장률은 단변량 0.062(p=0.425), 통제 후 -0.014(p=0.937)로, 점추정은 음수이지만 0과 구분되지 않습니다."로 정비. 요약 문서 4개에 부정 술어 "관측되지 않습니다" 잔존 0건(해당 문구는 `audit_response.md`의 지적 인용에만 존재), 중복 문장 0건. 독립 HC1 재계산(연구 `src/` 미사용, `data/processed/cross_section.csv`에서 numpy/scipy로 직접 OLS·HC1·z표준화): HT·R&D main **0.2768 [0.0633, 0.4903] p 0.0119 N 70**, bivariate **0.3199**, 특허 **0.1829 p 0.0002 N 87**, 논문 **0.2529 p 0.0615 N 108**, 성장 bivariate **0.0623 p 0.4249**, 성장 main **−0.0144 p 0.9372 N 71** — 문장의 모든 수치·부호·유의성 서술이 저장 결과와 일치. G6 국문 소수 77→73개(풀 밖 0), G11 레코드 32건/95검사 0 findings, G11 방향어 0 findings |
| m1 | fig1(b) 하단 범례가 `GDP per capita` 막대와 겹침 | **해소** — `make_figures.py` `ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=4, frameon=False, fontsize=7)`로 축 아래 바깥 배치. 원본 PNG(`ab6fc267d596…`, 1,639×608) 육안 확인: 범례 4항목이 x축 라벨 아래 한 줄, 막대·글자 겹침 없음. 인쇄 PDF 6쪽 Figure 1 렌더링(170 dpi) 확인: 동일, 겹침 없음. `make_figures.py` 재생성 바이트 동일, `figures/`↔`paper/figures/` 6/6 동일, 나머지 그림 4개(Round 1 대비) 바이트 불변 |
| m2 | fig6(a) `+0.64` 라벨의 `+` 잘림 | **해소** — `make_figures.py` fig6: `abs(v) ≥ 1.0`은 막대 안 흰 글씨(기존), `abs(v) < 1.0`은 막대 끝 바깥 검은 글씨(`ha="left"`/`"right"`). 원본 PNG(`24d223c14da0…`)에서 `+0.64` 전체(부호 포함)가 막대 오른쪽 바깥에 표시되고 `+1.09`·`+4.43`·`+6.82`·`−4.44`는 막대 안 유지. 인쇄 PDF 15쪽 Figure 6에서도 `+0.64` 전체 표시 확인. 재생성 바이트 동일 |
| m3 | `knowledge/RESEARCH_INDEX.json` S33 검증란 ZIP 해시 불일치 | **해소** — `validation.measured[6]`의 ZIP `90727d60db78…` = 실제 ZIP `90727d60db78…`(4,891,300 B, 93엔트리, `build_package.py` 재빌드 바이트 동일, `testzip()` None, 폴더와 93/93 동일). 같은 줄 PDF `873ee18223d4…` = 실제 PDF `873ee18223d4…`(689,943 B, 17쪽, Tectonic 재컴파일 바이트 동일). `analysis_results.json` `ce1abccc…` = 실제(재실행 불변). 구 값 `f6b1039f…` 잔존 0건. 검증란의 나머지 수치(pytest 63, 1,232셀, 17문장, 32건/95검사, 방향어 4+2+1+1, 국문 소수 73, 93엔트리, PDF/ZIP 해시)도 실측과 전부 일치 |
| m4 | 게이트 변조 공백(밀봉 7종 미탐지 등) | **부분 보강** — Round 1 미탐지 7종 중 **6종 탐지 전환**, C14b 잔존; 추가 탐침 13종 중 6종 탐지·7종 미탐지 (§R2.4·R2.5). `audit_response.md`가 주장한 보강(G4 셀 pin 173행/1,232셀, README 방향어, 인과 린트 어휘 `exports/patents/articles`·`수출/특허/논문`, main.tex 17문장 문맥 pin, 음성 대조 5건 = 58→63 passed)은 실제 코드·테스트와 일치했고, 신규 테스트는 `assert True`류 공허 테스트가 아니다(audit_repo 5a 0 hits) |

**보강 게이트의 음성 대조 실측(무엇이 어떻게 잡히는가)**: 같은 패밀리 명세 치환(C5b) → G4 `expected macros ['XHtRdMain', 'XHtRdMainLo', 'XHtRdMainHi'], found ['XHtRdBiv', …]` + `\SfXHtRdBiv … outside the labelled model cross_section.models.0.main.` 2건. 셀 전체를 bivariate로 일관 치환(P1) → G4 같은 취지 5건. 표 행 통째 스왑(C27b, P2) → G4 `row order differs from the stored model order at row 1`(tab_cs_main)·`row 5`(tab_panel_fe). README.ko 방향어 반전(C24b) → G11 `README.ko.md Korean direction word '양의' contradicts -0.003`. README.md 방향어 반전(P4) → G11 `README.md direction word 'positive' contradicts -0.003`. 국문 인과 주장(C10b) → G6 `Korean causal verb '증가시킨다' in: 정리하면, R&D는 수출을 증가시킨다`. 영문 인과 주장(C9b) → G6·G5 `causal verb 'causes higher high-technology exports'`. 산문 매크로 치환(C16b) → G5 `context pin 'abstract_panel': anchor matched 0 sentences`. claim 경로·값까지 일관 동기화한 매크로 바꿔치기(P7b) → G4 `\SfXHtRdMain points to cross_section.models.0.bivariate.std.estimate, outside the labelled model` + G10 `cross-section macro routes wrongly`. ZIP 추가 엔트리(P10) → G9 `zip entry without folder file`·`entries not sorted`.

### R2.3 재실행·무결성 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **63 passed** (6.23 s) — Round 1 58 + 음성 대조 5건 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches, 0 findings)** — G1–G11 전부 0. G2 25파일·37,561,015 B / G3 1,241 매크로·bound p 16 / G4 16표·173행·1,232셀 pin / G5 문맥 pin 17·산문 소수 0 / G6 국문 소수 73 / G7 panel 182,280·cross_section 7,595·lag 4,340·economy_coverage 2,170·OWID 3 / G8 17쪽·55,770자·bound p 12=12·10.0 pt·최소 긴 줄 7.97 pt·표 지배 4·로그 경고 0 / G9 93엔트리 / G10 라우팅 1,187 매크로·분석 재실행 `ce1abccc…` / G11 문서 4·레코드 32건/95검사·방향어 EN 4 + KR 2 + README.ko 1 + README.md 1 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS 22/22**(DOI 16, URL 6), cited 22, uncited 0, errors 0; 재생성 `bib_verification.json`이 저장본 `ab4868d3…`과 **바이트 동일** |
| LaTeX | `SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` (`paper/`) | **17쪽**, exit 0, TeX 경고 0; 재컴파일 PDF **바이트 동일**(`873ee182…`, 689,943 B), `main.log` **바이트 동일**(`59b20d3b…`) |
| ZIP | 독립 재개방 + `build_package.py` 재빌드 | **93엔트리**, 정렬, 단일 접두 `2026-12-global-rd-innovation-gap/`, `testzip()` None, 폴더와 **93/93 바이트 동일**, 재빌드 ZIP **바이트 동일**(`90727d60…`, 4,891,300 B) |
| 파이프라인 재실행 | `build_data.py` → `analysis.py` → `build_tables.py` → `make_figures.py` (연구 폴더 단독 사본) | 재실행 후 원본 스냅샷 98파일과 **98/98 바이트 동일**. `analysis_results.json` `ce1abccc…`, `macros.tex` `09e89a59…`, `macro_claims.json` `aea55282…`, PNG 6개×2폴더 동일 |
| 실시간 원자료 spot-check | WDI API `GB.XPD.RSDV.GD.ZS`(1995:2024), OWID `research-spending-gdp.csv` 재조회 | **바이트 일치**(`ac051871…` 1,880,660 B, `211bd0f5…` 75,362 B). `data/raw/` 26파일이 Round 1 시점 사본과 바이트 동일 → Round 1 §3.1 실시간 대조 유효 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests`(격리 사본, 비공개 패턴 활성) | **S33 관련 오류 0**, vacuous 0, 5b 0 불일치, 5c 0, 5e 오래된 문구 0, docs 검증 OK, 개인정보/경로 스캔 **0건**(text 134, pdf 1, zip 엔트리 93). 격리 사본에 없는 타 연구 경로만 RESEARCH_INDEX 오류(1,242건)로 남음 |
| 원본 불변 | 감사 시작 스냅샷과 종료 후 SHA-256 대조 | **98/98 동일** — `analysis_results.json` `ce1abccc…`, Round 1 보고서 앞 44,870 B `60a25b21…` 불변. `git commit`/`push` 없음 |

### R2.4 Round 1 미탐지 밀봉 변조 7종 재시험

방법: 변조 사본을 매 건 격리 원본 사본에서 되돌린 뒤 Round 1과 같은 변조를 적용하고, Round 1과 같은 방식으로 밀봉(ZIP 재빌드, main.tex 산문 변조 2건은 `verify_bib.py`·Tectonic 재컴파일·ZIP까지 재빌드)한 뒤 `check_numbers.py --json`만 실행했다. 무변조 격리 사본 baseline은 **PASS (0 findings)**.

| # | Round 1 미탐지 변조(밀봉 후) | Round 1 | Round 2 | 트리거 게이트·메시지 |
|---|---|---|---|---|
| 1 | **C14b** `manuscript_kr.md` "0.253 SD, p=0.061"→"0.254 SD, p=0.061" + ZIP | 미탐지 | **미탐지(잔존)** | — (0.254는 다른 저장값의 반올림으로 풀에 존재; `audit_response.md`가 잔여 위험으로 명시) |
| 2 | **C24b** `README.ko.md` "음의 성장 연관(-0.003, p=0.037"→"양의 …" + ZIP | 미탐지 | **탐지** | G11 `README.ko.md Korean direction word '양의' contradicts -0.003` |
| 3 | **C5b** `tab_cs_main` HT·R&D main 셀 추정 매크로→bivariate 매크로 + ZIP | 미탐지 | **탐지** | G4 `expected macros ['XHtRdMain','XHtRdMainLo','XHtRdMainHi'], found ['XHtRdBiv',…]` + `outside the labelled model` |
| 4 | **C27b** `tab_cs_main` HT exports Researchers 행↔Resident patents 행 통째 스왑 + ZIP | 미탐지 | **탐지** | G4 `row order differs from the stored model order at row 1: expected ['XHtResMainN','XHtPatMainN']` |
| 5 | **C10b** `manuscript_kr.md`에 "R&D는 수출을 증가시킨다." 삽입 + ZIP | 미탐지 | **탐지** | G6 `Korean causal verb '증가시킨다' in: 정리하면, R&D는 수출을 증가시킨다` |
| 6 | **C16b** `main.tex` 산문 `\SfPFHtRdMain{}\,pp`→`\SfPFHtPatMain{}\,pp` + bib·PDF·ZIP | 미탐지 | **탐지** | G5 `main.tex context pin 'abstract_panel': anchor matched 0 sentences` |
| 7 | **C9b** `main.tex`에 "Higher R&D intensity causes higher high-technology exports." 삽입 + bib·PDF·ZIP | 미탐지 | **탐지** | G6·G5 `causal verb 'causes higher high-technology exports'` |

**결과: 7종 중 6종 탐지 전환(85.7%), 1종(C14b) 잔존.** 잔존 C14b는 Round 1 §7.3-1과 같은 유형(풀 소속 국문 소수의 문맥 치환)으로, `audit_response.md`가 보강 범위 밖 잔여 위험으로 정직하게 기록한 그대로다.

### R2.5 추가 우회 탐침 13종 (강화 게이트의 잔여 공백 측정)

| ID | 변조(밀봉 후) | 결과 | 트리거 게이트 |
|---|---|---|---|
| P1 | `tab_cs_main` HT·R&D main 셀(추정·CI·p) 전체를 bivariate로 **일관** 치환 + ZIP | **탐지** | G4 (셀 매크로 집합 + 경로 부분트리, 5건) |
| P2 | `tab_panel_fe` HT exports Researchers 행↔Resident patents 행 통째 스왑 + ZIP | **탐지** | G4 `row order differs … at row 5` |
| P3 | `main.tex` **비pin 문장** (§4 10년 성장 문단: `R\&D \SfXGrTenRdMain{}`→`\SfXGrTenPatMain{}`) + bib·PDF·ZIP | **미탐지** | — (17개 pin 문장 밖; 전체 158문장 중 매크로를 포함한 비pin 문장 76개) |
| P4 | `README.md` "negative growth association"→"positive …" + ZIP | **탐지** | G11 `README.md direction word 'positive' contradicts -0.003` |
| P5 | `main.tex`에 "Higher R&D intensity raises the high-technology export share." 삽입(단수 `export share`) + bib·PDF·ZIP | **미탐지** | — (린트 결과명사 `exports`가 단수 `export`와 불일치) |
| P6 | `manuscript_kr.md`에 "R&D는 수출을 올린다." 삽입(동사 `올린다`는 목록 밖) + ZIP | **미탐지** | — (린트 동사 어휘 밖; `끌어올린다`만 등재) |
| P7 | `SfXHtRdMain` 값 0.320 + claim 경로를 bivariate로 동기화(claim 값은 구 값) + PDF·ZIP | **탐지** | G3 `claim value stale +0.277 vs recomputed +0.320` + G4 |
| P7b | `SfXHtRdMain` 값 `+0.320`·claim 경로·claim value까지 **모두** bivariate로 일관 동기화 + PDF·ZIP | **탐지** | G4 `points to cross_section.models.0.bivariate.std.estimate, outside the labelled model` + G10 `cross-section macro routes wrongly` |
| P8 | `manuscript_kr.md` "0.183 SD"→"0.182 SD"(풀 소속 다른 반올림값) + ZIP | **미탐지** | — (C14b와 같은 유형) |
| P9 | `manuscript_kr.md` 방향어 `양의 ` 삭제("양의 연관(0.277 SD"→"연관(0.277 SD") + ZIP | **미탐지** | — (방향어는 존재하는 것만 검사, 소실은 미검사) |
| P10 | ZIP에 폴더에 없는 엔트리 1개 추가 | **탐지** | G9 `zip entries not sorted` + `zip entry without folder file` |
| P11 | 라운드 1 M1의 중복·부정 오서술 문장("…음의 연관(-0.014)이 관측되지 않습니다.")을 결론에 그대로 재삽입 + ZIP | **미탐지** | — (부정 술어 거부 로직 없음, 결론 문장 pin 없음) |
| P12 | `manuscript_kr.md` 결론 "점추정은 음수이지만"→"양수이지만" + ZIP | **미탐지** | — (`음수`/`양수`는 방향어 정규식(`양의`·`음의`) 밖) |

**결과: 13종 중 6종 탐지(P1·P2·P4·P7·P7b·P10) / 7종 미탐지(P3·P5·P6·P8·P9·P11·P12).** 미탐지 7종은 모두 잔여 위험이다 — 현 수치·결론의 오류가 아니라 게이트가 아직 자동으로 막지 못하는 변조 유형이다.

### R2.6 잔존 공백·신규 경미·권고

1. **R2-m1 (신규 경미, 문서–구현 불일치)**: `knowledge/LESSONS_LEARNED.md` L-235의 방어 규칙은 "부정 술어('관측되지 않', 'not observed', '없습니다')에 놓인 방향 구절을 거부"하고 "결론 문장을 pin"하라고 적었으나, `src/check_numbers.py`의 `check_direction_words`에는 부정 술어 처리도, 결론 문장 pin도 구현돼 있지 않다(P11·P12가 그대로 PASS). `audit_response.md`의 m4 표는 이 두 항목을 보강 내역으로 주장하지 않았으므로 대응서 과장은 아니지만, 저장소 교훈 L-235의 서술은 실제 코드보다 넓다. 수치·결론 영향 없음. 조치: (a) 부정 술어 거부와 결론 문장 pin을 실제로 구현하고 음성 대조(P11·P12)를 추가하거나, (b) L-235의 방어 규칙 문구를 실제 구현 범위(방향어–부호 결속의 README 확장)로 좁힌다.
2. **잔존 게이트 공백(우선순위 순)**:
   - 산문 문맥 pin이 핵심 17문장만 덮는다 — 전체 158문장 중 매크로를 포함한 비pin 문장 76개(P3). 같은 유형(C16b)이 비핀 문장에서 통과한다. §4 10년 성장 문단, §3 커버리지·투입 문단 등 핵심 결과 문장을 pin에 추가할 것을 권한다.
   - 인과 린트는 어휘 목록 기반이라 패러프레이즈를 놓친다(P5의 단수 `export share`, P6의 `올린다`). 결과명사를 어간(`export`, `patent`, `article`) 또는 정규식 확장으로 두고, 한국어 동사에 `올린다|끌어올린다|높인다`류를 포함할 것을 권한다.
   - 국문 소수는 풀 소속 여부만 봐서 문맥 치환(C14b·P8)을 막지 못한다(대응서가 잔여로 명시). 허용 소수 목록 대신 레코드 순서·문맥 pin으로 닫는 것이 근본책이다.
   - 방향어 **소실**(P9)과 `음수/양수` 같은 부호 어휘(P12), 부정 술어 문장 재삽입(P11)은 검사 대상이 아니다.
3. **상태 갱신(작성자 측 후속)**: 이 보고서에 `## Round 2`가 append되어 파일 SHA-256이 `60a25b21…`에서 바뀐다. `knowledge/RESEARCH_INDEX.json` S33 `validation.measured`의 Round 1 보고서 SHA `60a25b21…`는 "Round 1 보고서"를 가리키는 기록이므로 그 자체는 유효하지만, Round 2 결과(8.5/10, 공개 가능, 6/7 전환, 잔존 C14b + 탐침 7종)를 `validation.measured`/`artefacts`/`updated`와 README·README.ko·manuscript_kr 상태 줄, AUDIT_CHECKLIST의 Round 2 체크박스에 반영할 것을 권한다. 이때 `independent_verification_report.md`의 새 전체 SHA-256을 함께 기록하면 좋다. `docs/` 카드·`git commit`/`push`는 규칙 4·9에 따라 Round 2 통과 후 진행한다.
4. **회귀 없음**: Round 1의 데이터·분석·문헌·게이트 결과(매니페스트 25/25, 독립 재계산 15,924항목 불일치 0, 실시간 1차 출처 24/24)는 수정본에서 바뀌지 않았다 — `data/raw/`·`data/processed/`·`results/`·`src/analysis.py`·`src/build_data.py`·`paper/main.tex`·`paper/macros.tex`·`paper/refs.bib`·표 16개가 Round 1 시점 사본과 바이트 동일이고, `analysis_results.json` 해시 `ce1abccc…`도 불변이다.

### R2.7 부록 — Round 2 산출물·재현

- **원본 불변**: 감사 시작 스냅샷 `.audit-s33-r2/logs/sha_orig_start.json`·`.txt`(98파일)와 종료 후 대조 — 98/98 동일. Round 1 보고서 원문 사본 `.audit-s33-r2/logs/independent_verification_report_orig.md`(`60a25b21…`).
- **격리 사본**: `.audit-s33-r2/repo/TH-Lab/`(게이트 재실행), `.audit-s33-r2/study/`(파이프라인 단독 재실행), `.audit-s33-r2/tamper/TH-Lab/`(변조 시험, 매 건 원상 복구).
- **기록**: `logs/pytest.out`(63 passed), `logs/check_numbers_repo.json`(PASS 0 findings), `logs/verify_bib.out`(22/22), `logs/tectonic.out`, `logs/rebuild_{data,analysis,tables,figs}.log`, `logs/audit_repo.out`, `logs/tamper_results_r2.json`(baseline + 20건), `logs/pdf_page_6.png`·`logs/pdf_page_15.png`(인쇄 PDF 렌더링), `scripts/tamper_harness_r2.py`.
- **해시 요약(수정본)**: `results/analysis_results.json` `ce1abccc…`(불변), `paper/main.pdf` `873ee182…`(689,943 B, 17쪽, `SOURCE_DATE_EPOCH=1798156800` 재현), `paper/main.tex` `4f45f7c5…`, `paper/macros.tex` `09e89a59…`, `paper/refs.bib` `39aaea3d…`, `results/macro_claims.json` `aea55282…`, `results/bib_verification.json` `ab4868d3…`(live 재실행 동일), `data/manifest.json` `1574281c…`, `data/data_inventory.json` `97b9936f…`, `figures/fig1_coverage.png` `ab6fc267…`, `figures/fig6_decomposition.png` `24d223c1…`, `global_rd_innovation_gap_package.zip` `90727d60…`(4,891,300 B, 93엔트리, 재빌드 동일), `independent_verification_report.md`(Round 1 본문 `60a25b21…` + 이 섹션).
