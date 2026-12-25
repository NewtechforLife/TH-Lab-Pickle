# 제3자 독립 검증 보고서 — Study 30 (2026-12-sovereign-debt-fiscal-distress)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 작성·공유하지 않음).
**검증일**: 2026-12-25 (KST)
**대상**: `studies/2026-12-sovereign-debt-fiscal-distress` (Study 30, `S30`; 저자 측 2026-12-24~25 상태)
**격리 사본**: 저장소 밖 작업 영역(`work_tmp/s30_audit/iso/`)에 통째로 복사한 사본에서만 모든 재실행·재유도·변조 시험을 수행했다. 비공개 패턴 파일(`.thlab_private_patterns.txt`)과 캐시(`__pycache__`, `.pytest_cache`)는 사본에 두지 않았고 읽지도 않았다. `audit_repo.py --skip-tests`는 과제 지시대로 저장소 루트에서 읽기 전용으로 1회 실행했다. 원본 연구 폴더 파일 104개의 SHA-256을 감사 시작 전후로 대조해 **전부 불변**임을 확인했다. `git commit`/`push` 없음, `docs/`·`knowledge/` 수정 없음. 새로 쓴 파일은 이 보고서 하나뿐이며, 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 들어 있어 패키지 ZIP·게이트 상태를 바꾸지 않는다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **6.5 / 10** |
| 판정 | **조건부 보류** — 중대 5건(M1–M5)을 수정하고 표·그림·PDF·ZIP을 재빌드한 뒤 `pytest`·`check_numbers.py`를 다시 통과시킬 것 (수정 후 Round 2 독립 재감사 권고) |
| 치명 (C) | **0건** |
| 중대 (M) | **5건** — M1 원자료의 정상 0값 299건이 거짓(falsy) 조건으로 누락, M2 "확장 모형" 표준화 계수 매크로가 핵심 모형 값을 인용, M3 교육–부채 "취약성" 문장이 표준화(per SD) 값과 비표준화(per unit) 값을 비교, M4 "가장 큰 결측 경제국" 목록이 독일(4위) 등을 빠뜨림, M5 "보고 지연 최대는 수입 대비 이자(최대 16년)"가 표 1의 대외 상환 최대 23년과 모순 |
| 경미 (m) | **14건** (m1–m14) |
| 데이터 무결성 | **매니페스트 40/40 일치** — 바이트·SHA-256 40/40 일치(총 42,231,656 B), 실시간 재다운로드 39개 URL **바이트 동일** + World Bank 지표 메타데이터 26회 재조회로 재조립한 파일 **바이트 동일** = 40/40. **단, 가공 표 재구성에서 WB 원자료의 0값 299건이 누락된 차이를 발견(M1)** |
| 1차 출처(실시간) | **일치** — World Bank WDI/IDS 26지표·국가 메타·지표 정의, IMF DataMapper 11시리즈·메타 전건 재다운로드 값·바이트 동일; 차단 출처 4건(IMF SDMX HTTP 204, WB 3지표 HTTP 200 오류 본문 128 B) 그대로 재현, 어느 것도 어떤 모형에도 미사용 |
| 재실행 재현성 | **일치** — `python3 src/analysis.py` 재실행 결과 `results/analysis_results.json`(183,955 B) **바이트 동일**, SHA-256 `985a23cc4fe916ae2ae2d346483a535bff61d63b5fd3f5a92a7fe941f25c7582` (과제 브리프 기대 해시와 64자 전부 일치) |
| 독립 재계산 (연구 코드 미사용) | **불일치 0** — 사각지대·지연, 횡단면 15쌍×2(단변량·조정)+VIF+극단값 제외, 패널 FE 12행×4변형=48회, 비선형 5쌍(이차·hinge·분위 기울기), 조기경보 4사건(단순규칙 3사건×5규칙, 로지스틱 core/extended ×4사건 × 주분할·3폴드·통합·in-sample·부트스트랩 CI·표준화 계수), 부채 산술 4그룹×14통계 — 최대 절대차 4.3e-12, 정수 불일치 0 |
| 단위 테스트 | **53 passed** (격리 사본) |
| 수치 감사 | **PASS (0 findings)** — 매크로 1,107(사용·정의·주장 3자 일치, 독립 재확인 0 불량), 표 10, 그림 6, PDF 18쪽·주 폰트 10.0 pt·8 pt 미만 긴 줄 최소 7.97 pt·본문 지배 10 pt 미만 쪽 2, 산문 숫자, 국문 소수 201개·기록 결속 11, 인과 린트 0, 원자료→가공 재유도 2,604+3,000셀, G1–G9 발견 0 |
| 문헌 검증(live) | **PASS 16/16** (DOI 13, URL 3, cited 16, uncited 0, errors 0). 실시간 재실행 기록의 `inputs.main_tex_sha256`은 현재 `paper/main.tex`(`d88352e1…`)와 다르고 저장본은 이전 해시(`14f4c634…`)를 가리킴(m5) |
| LaTeX | Tectonic 컴파일 **18쪽, exit 0, Overfull/Underfull·미정의 참조·BibTeX 오류 0** (stderr의 Fontconfig 메시지는 실행 환경 메시지); 재컴파일 PDF 본문 텍스트 47,266자 원본과 **동일**, 파일 크기 623,414 B 동일(바이트는 `creationDate` 메타데이터만 다름) |
| 패키지 ZIP | **93개 엔트리**, 정렬, 단일 접두 `2026-12-sovereign-debt-fiscal-distress/`, `testzip()` None, 폴더와 **93/93 바이트 동일**, ZIP SHA-256 `2cc4e47da8f89f752dc896612aaf063bcb5afa7ae4c719e43c43c766d32c6306`(5,699,439 B), ZIP 밖 파일은 ZIP 자신뿐 |
| 저장소 감사 | `audit_repo.py --skip-tests` → **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, vacuous 0, 논문 상태 0, 그림 0, 상태 문구 0, docs 검증 OK, 개인정보/경로 스캔 **0건**(text 5,057 / pdf 102 / zip 엔트리 10,385) |
| 적대적 변조 시험 | 원시 변조 **10/10 탐지**, 정합 변조 **15종 중 7종 탐지(46.7%)**, 합계 **17/25 (68.0%)**. 미탐지 8종은 §7.3 |
| 공개 가능 여부 | **조건부 보류** — M1–M5 수정 + m 항목 표기 정비 + 재빌드·재검증 후 공개 가능. 데이터·재현성·독립 재계산·수치 체계 자체는 공개 가능한 수준 |

한 줄 요약: **원자료 40개 파일은 실시간 1차 출처와 바이트 단위로 일치했고, 매니페스트·재실행(해시 `985a23cc…`)·53개 테스트·수치 감사·문헌 live·18쪽 Tectonic·ZIP 93/93·저장소 감사가 격리 사본에서 모두 재현됐으며, 횡단면·패널·비선형·조기경보·스트레스 수치는 연구 코드를 쓰지 않은 독립 구현과 불일치 0으로 일치한다. 다만 `build_data.py`가 World Bank 원자료의 정상 0값 299건을 거짓 조건으로 버려 단기외채 등 단기 지표의 커버리지 표·기술통계·확장 조기경보 모형 수치가 틀렸고(M1), "확장 모형" 표준화 계수 매크로가 핵심 모형 값을 인용하며(M2), 교육–부채 취약성 문장이 단위가 다른 두 값을 비교하고(M3), 결측 최대 경제국 목록과 보고 지연 최대 문장이 표와 모순된다(M4–M5).**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 매니페스트 무결성 | 독립 스크립트로 `data/manifest.json` 40개 항목 대조 | **40/40 일치** — SHA-256·바이트·HTTP 200 모두 일치, 총 42,231,656 B (WB 28파일, IMF 12파일). 디스크 `data/raw` 파일 집합과 정확히 일치 |
| 분석 재실행 | `python3 src/analysis.py` | `results/analysis_results.json` SHA-256 `985a23cc4fe916ae2ae2d346483a535bff61d63b5fd3f5a92a7fe941f25c7582`, 183,955 B — 재실행 전후 **바이트 동일** |
| 단위 테스트 | `python3 -m pytest -q tests` | **53 passed** (약 8–11 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 findings)** — 세부는 아래 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS**, 16/16 matched (DOI 13, URL 3), cited 16, uncited 0, errors 0. 새 기록 SHA-256 `dd88b1d7…`; 저장본(`ff3eda19…`)과 차이는 `inputs.main_tex_sha256` 하나뿐(m5) |
| LaTeX | `tectonic -X compile main.tex` (`.tools/tectonic`) | **18쪽**, exit 0, TeX 경고 0; 재컴파일 PDF 18쪽·본문 47,266자 원본과 동일 |
| 그림 재생성 | `python3 src/make_figures.py` (격리 사본) | 6개 PNG 모두 재생성 결과와 **바이트 동일**, `figures/`와 `paper/figures/` 6/6 바이트 동일 |
| ZIP | 독립 재개방 + `check_numbers.check_zip()` | **93개 엔트리**, 정렬, 단일 접두, `testzip()` None, 폴더와 **93/93 바이트 동일** |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — 개인정보/경로 스캔 **0건** |
| 원본 불변 | 감사 전후 104개 파일 SHA-256 대조 | **동일**(104/104), `git commit`/`push` 없음 |

`check_numbers.py --json` 세부(전부 0): G1 manifest(40파일, 4 실패탐침) · G2 macro binding(1,107/1,107, 사용 1,107) · G3 tables(10) · G4 prose numbers(소수 토큰 **1개**뿐, 불량 0) · G5 Korean(소수 201, 결속 11, EN/KR 린트 0) · G6 rederive(2,604 + 3,000셀, SOM Q3 7) · G7 PDF(18쪽, 10.0 pt, 최소 긴 줄 7.97 pt, 10 pt 미만 지배 쪽 2, 1,107 값 누락 0) · G8 ZIP(93) · G9 static(그림 6, availability≠model N 15행). 출처 확인: 원자료 40파일, 횡단면 217행, 패널 5,208행. 매크로 1,107개(리터럴 7개 포함)는 별도 독립 스크립트로도 경로→값 재계산 **불량 0·미사용 0·미정의 0**을 확인했다.

**참고(게이트 운용)**: 이 연구의 `pytest`는 데이터·결과 파일을 다시 쓰지 않는다(실행 전후 사본 해시 변화는 캐시뿐). 변조 탐지율은 변조마다 **새 격리 사본**에서 `pytest`와 `check_numbers.py`를 순차 실행해 측정했고, 정합 변조는 "저자 정합 후속 작업"(`build_tables`·`make_figures`·Tectonic·`build_package`, 필요 시 `analysis.py`·`build_data.py`)까지 마친 상태를 말한다.

---

## 3. 원자료·실시간 1차 출처 검증

### 3.1 매니페스트와 실시간 재다운로드
- 40개 파일: World Bank WDI/IDS 지표 26 + 국가 메타데이터 + 지표 정의(WB 28), IMF DataMapper 11시리즈 + 지표 메타데이터(IMF 12).
- SHA-256·바이트 수 **40/40 일치**, HTTP 200, 레코드 수 일치(WB 지표당 6,650행, IMF 83,636–212,196 B).
- 검증일 직접 호출: 매니페스트 URL 39개 전건 재다운로드 → **39/39 SHA-256·바이트 동일**. `wb:indicator_definitions`는 URL이 템플릿(`…/indicator/{id}?format=json`)이므로 26개 지표를 다시 조회해 문서화된 키로 재조립 → **바이트 동일**(17,763 B, `53f6df89…`). 따라서 **실시간 40/40 바이트 일치**, 값 셀 불일치 0.
- HTTP 204 응답(IMF SDMX WEO dataflow)과 WB 3지표(HTTP 200 + "The indicator was not found. It may have been deleted or archived." 128 B 본문) **그대로 재현**. 세 코드(`DT.INT.DECT.CD`, `DT.INT.DECT.EX.ZS`, `DT.DOD.DECT.EX.ZS`)는 `data/processed/*.csv`·결과 JSON(탐침 메타데이터 제외)·분석 코드 어디에도 변수로 등장하지 않아 **어떤 모형에도 미사용**임을 확인했다.
- `data_inventory.json`의 `raw_manifest_sha256`(28a538bf…)이 실제 `data/manifest.json` 해시와 일치. 2024년 건강지출 7개국·교육지출 111개국 값 존재(문서와 일치)이며 2024년은 횡단면·패널에서 제외(max 연도 2023).

### 3.2 가공 표의 독립 재구성 (연구 `src/` 미사용)
원자료에서 문서화된 규칙(분석 인구 217개국 = WB 지역·소득군이 있는 경제, 패널 2000–2023 정확 연도, 횡단면은 2023년 이하 최신값, 품질 규칙 Q1–Q3, 파생 변수, 극단 꼬리표 순서)을 별도 스크립트로 재구현해 대조했다.
- 행 수: 패널 5,208(217×24), 횡단면 217, 커버리지 217 — 일치. 커버리지 상태 4분류가 8개 시리즈 각각 217로 배타·포괄 — 일치.
- 품질 규칙: Q1(음수 불가 비율의 음수) **0건**, Q2(100% 상한 초과) **0건**, Q3(세수 >200% GDP) **7건**(소말리아 2017–2023: 43,399.93 / 54,660.53 / 49,782.04 / 41,304.30 / 44,287.27 / 47,327.93 / 54,485.72%) — 문서와 일치, 가공 패널에서 7건 모두 결측.
- 극단 꼬리표: none 5,154 + 54(단기외채/보유액 30, |성장|>50 11, 물가>1000 7, 부채>400 5, 교육>30 1) = 5,208, 배타·포괄 — 일치.
- **차이 발견**: World Bank 원자료에서 값이 0.0인 정상 기록 **299건**이 가공 패널에서 결측으로 바뀜(변수별: `short_term_share` 105, `short_term_usd` 91, `short_term_reserves` 63, `edu_share_gov` 22, `trade_gdp` 12(베네수엘라 2000–2011), `gdp_growth_wb` 5, `edu_gdp` 1(카타르 2013)). 원인은 `src/build_data.py:173`의 `if not iso or not r.get("value"): continue` — 0.0이 거짓으로 평가되어 건너뛰어짐. 분석 변수에 닿는 영향과 재실행 차이는 §8 M1. 그 외 셀 불일치 0, 보간·대체 0, 2024년 값 혼입 0.

---

## 4. 독립 재계산 (연구 코드 미사용)

방법: `src/`의 어떤 모듈도 import하지 않고 numpy·scipy만으로 OLS/HC1(`(n/df)(X'X)⁻¹(Σe²xx')(X'X)⁻¹`), 양방향 평균제거(교대투영 독립 구현), 국가 군집 CR1(`G/(G−1)·(n−1)/(n−k_eff)`), 표준화(ddof=1), 이차항·단일절점 hinge(33점 분위 격자, 델타법 CI), 분위 기울기, L2 로지스틱(BFGS+뉴턴, 절편 무벌점), Youden 임계값, 순위 AUROC, 고정 시드(20261224) 부트스트랩 1,000회, 부채 산술 경로를 처음부터 구현해 `results/analysis_results.json`과 대조했다. 대조 스크립트는 `work_tmp/s30_audit/indep/`에 있다.

| 블록 | 규모 | 대조 결과 |
|---|---|---|
| 사각지대·보고 지연 | 8시리즈×카운트, headline4 완비 91(41.9%)·인구 76.71%·현재 88, 소득군 4·지역 7, 최대 결측국 10, 결측 패턴 | **불일치 0** |
| 횡단면 연관 | 3결과×5예측×{단변량, 조정, VIF, 극단 제외} = 15쌍 | 최대 절대차 **1.04e-14**, N 불일치 0 |
| 패널 FE | 3결과×4예측×{양방향, 국가FE만, 1년 지연, 극단 제외} = **48회 적합** | 최대 절대차 **8.5e-16**, n·G·흡수 FE 불일치 0 |
| 비선형 | 5쌍 × {이차(b1·b2·p·전환점·공동 Wald p), hinge(절점·아래·변화·위 기울기+CI·ΔR²·백분위), 분위 기울기 4} | 최대 절대차 **4.3e-12** |
| 조기경보 | 4사건 발생 수(부채 급증 832/3,879·재정 악화 853/3,929·대외 상환 압박 475/2,279·고부채 467/3,879); 규칙 3사건×5규칙(검증기간) AUROC·민감도·특이도·FAR·정밀도; 로지스틱 core/extended ×4사건 × {주분할 AUROC·CI·임계값·혼동행렬, in-sample, 3폴드, 통합 OOS, 표준화 계수} | 최대 절대차 **8.0e-16**, 불일치 0 |
| 부채 산술 | 149개국, 4그룹(전체 149·고부채 25·중간 46·저 78) × 중위통계·기준 5년·+2pp·−1pp·동시·+1pp PB·추가이자·안정화 PB | 최대 절대차 **0** |

핵심 수치 대조(모두 일치): headline4 91/217(41.9%, 인구 76.71%), 고소득 3/86(3.5%)·저소득 13/25(52.0%)·하위중간 72.3%·상위중간 69.5%; 이자/수입 지연 >0 46·>2 27·최대 16년, 교육 최대 21년, 대외 상환 최대 23년, 단기외채는 M1 영향으로 116/6/3/15(수정 후 120/2/0/1); 횡단면 1 SD당 이자/수입 → 보건 −0.430 [−0.654, −0.207](N=145)·교육 −0.492 [−0.760, −0.223](N=142)·합산 −0.957 [−1.390, −0.523](N=142), 부채 → 보건 −0.026 [−0.275, 0.222](N=172), 대외 상환 → 보건 +0.270 [0.033, 0.506](N=111); 패널 합산~이자/수입 −0.040 [−0.075, −0.005](N=2015, G=135), 지연 부채 → 교육 −0.0054 [−0.0097, −0.0011]·합산 −0.0078 [−0.0151, −0.0006]; 비선형 보건~부채 절점 35.23·위 0.0018 [−0.0044, 0.0080]·이차 p=0.817, 보건~대외상환 절점 31.82·위 0.0445 [0.0155, 0.0735](89.2백분위); 조기경보 부채 급증 0.551 [0.516, 0.588]/0.471 [0.420, 0.519], 재정 악화 0.703 [0.671, 0.737]/0.669, 대외 상환 압박 0.667/0.878 [0.848, 0.904], 고부채 0.940 [0.924, 0.954], 단순 규칙(상환 >20%) 0.879·민감도 0.644·특이도 0.893·FAR 0.107·정밀도 0.697; 스트레스 전체 중위 부채 56.5·r−g −5.68·기준 48.4%·+4.59/+2.28/+7.10/−4.53, 고부채 109.9·−5.90·100.0%·+9.55/+4.76/+14.79/−4.64.
- 구현 세부 확인: HC1 정의 일치, CR1 자유도 `G−1`, 표준화 ddof=1, hinge "위" 기울기 = b1+b2 델타법 CI, 이차 공동 Wald χ²(2), 부트스트랩 RNG 순서까지 재현해 CI 소수 15자리 일치.
- 판정: **분석 계층의 수치·정의·방향은 전부 재현된다.** 다만 M1(0값 누락) 때문에 원자료→가공 계층의 한 부분이 틀려 있고, 그 영향은 아래 §8에 정리했다.

---

## 5. 인쇄 원고·국문 해설·표 감사

### 5.1 확인된 정합 (문제 없음)
- **매크로 체계**: `paper/macros.tex` 1,107개 전부가 `main.tex`/표에서 사용되고 `results/macro_claims.json` 경로와 형식(decimals/scale/plus)까지 일치함을 독립 스크립트로 재확인(불일치 0; 리터럴 7개는 계열 수·패턴 수 등 출처 카운트). 모든 표 수치 셀이 매크로.
- **표 10개**: 모두 `\input`·참조되고 존재. 표 셀 값은 저장 결과와 매크로 경유로 결속. 표 3(가용성)이 "Outcome available"과 "Adjusted model N"을 명시적으로 분리(예: 보건 193 vs 부채 조정 172 vs 대외부채 112; 이자/수입 145·142)하며 본문 서술과 일치. 표 1·2(커버리지) 표 값은 저장 결과와 일치하나 단기외채 행(표 1)과 단기외채 기술통계(표 2)는 M1의 영향을 받음(§8).
- **인과 표현**: 전편이 association/conditional correlation 중심이며 "No causal effect ... identified", "not causal effects or policy forecasts" 등이 반복. `check_numbers.py` 인과 린트(EN 접두 한정, KR 절 한정) 0건이고 수동 스캔(fuel/impact/trigger/lead to/cause/amplify 등)에서도 사실상의 인과 주장 없음.
- **조기경보·스트레스 표·본문**: 표 8(규칙)·표 9(로지스틱)·표 10(스트레스) 값과 본문 서술, 그림 5·6 캡션이 저장 결과와 일치(예: 대외 상환 압박 확장 AUROC 0.878, 규칙 0.879; 스트레스 고부채 +14.79 pp).
- **국문 해설**: 소수 201개 전부 결과 풀 소속, 기록 수준 결속 11개 문자열 일치, 인과 린트 0.
- **표본 수(size) 서술**: §4 "health-spending 193, adjusted with gross debt 172, external debt 112, interest/revenue 145 and 142" 일치; 한계 절의 "health–debt-service model uses 111" 일치.

### 5.2 발견된 불일치 (상세는 §8)
- **M2** "확장 모형의 표준화 계수" 문단이 핵심(core) 모형의 계수 매크로를 인용: 이자지급 1.03(확장 1.24), 부채 수준 −0.57(확장 −1.47, 확장에서 가장 큰 기여), 재정수지 1.15(확장 1.25), 부채 변화 0.25(확장 0.29). "부채 급증에는 두드러지는 지표가 없다"는 문장도 같은 문장의 확장 계수(보유액 −1.00, 부채 수준 −0.77)와 모순. 국문 요약도 같은 값을 "확장 모형"으로 표기.
- **M3** 교육–부채 "취약성": 본문·초록이 표준화 계수 −0.232 pp per SD 뒤에 극단값 제외 계수 **−0.009 pp [−0.015, −0.002]**를 비교하는데, 이는 **비표준화(부채 1%p당)** 값이다. 같은 단위로 비교하면 극단값 제외 후 표준화 계수는 **−0.329 [−0.581, −0.078]**(유의), 비표준화는 −0.0055→−0.0085로 **더 커진다**. 즉 극단 관측치(짐바브웨, 교육지출 60.4% GDP)를 빼면 연관이 0 쪽으로 약해지는 것이 아니라 강해지고 유의해진다. README·국문 요약에도 같은 비교.
- **M4** "가장 큰 결측 경제국" 4개국(미국·일본·이집트·이라크): 저장된 `largest_missing_headline4` 순위는 미국(336.8M)–일본(124.5M)–이집트(114.5M)–**독일(83.3M)**–프랑스(68.6M)–영국(68.5M)–이탈리아(59.0M)–한국(51.7M)–스페인(48.4M)–이라크(45.1M) → 이라크는 10위. 국문 요약도 동일 오류.
- **M5** "가장 큰 보고 지연은 수입 대비 이자(최대 16년)"와 초록 "지연이 가장 긴 것은 수입 대비 이자와 교육(최대 21년)": 표 1의 최대 지연은 **대외 상환 23년**(에리트레아), 교육 21년(북마케도니아), 이자는 16년(볼리비아). 빈도(46/27개국) 기준으로는 이자가 최다이나, "largest/최대" 문구는 표와 모순되고 초록은 23년을 빠뜨림. README도 같은 표현.
- 경미 m1–m14 (§8).

---

## 6. 그림 6개 점검 (직접 열람 + 재생성 검증)

모든 그림은 `make_figures.py` 재실행으로 **바이트 동일** 재생성됐고, 그 과정에서 오차막대 픽셀 정렬 검증(`verify_errorbar_pixels`, fig3의 15개·fig6A의 12개 CI), 축 클리핑 검사(`check_inside`), 범례 축 밖 배치 검사가 전부 통과했다(실패 시 AssertionError). 육안 점검 결과:

| 그림 | 점검 결과 |
|---|---|
| fig1_coverage | (A) 8시리즈 누적 막대가 표 1 값과 일치, "never" 수 라벨 표시. x축이 217을 넘어 250 눈금까지 그려짐("Economies (of 217)" 라벨과 어색 — m10). (B) 소득군별 완비율 52/72/69/3%와 인구 비중 69/91/95/11% 저장값과 일치, 100% 기준선·라벨 겹침 없음 |
| fig2_debt_profile | (A) 부채 N=191, 최대 286.9 포함(축 0–300, 절단 없음), 60·90% 선과 라벨. (B) r−g N=149이나 **16개국(10.7%)이 −20 미만으로 축 밖**(최소 −219.3): 캡션에는 절단 명시, 그림 안에는 주석 없음(m9). r>g 8.1% 라벨 저장값과 일치 |
| fig3_associations | 15개 점·CI가 저장된 조정 표준화 계수와 일치(예: 이자/수입 보건 −0.43, 교육 −0.49, 합산 −0.96), x축 −1.4~+0.5 CI 전부 포함, 범례 축 밖, 겹침 없음 |
| fig4_nonlinear | (A)(B) hinge 재적합 기울기가 저장값과 1e-6 이내 일치(코드가 검사), 옥타일 평균 8점, 절점 35.2/75.7에 정확히 일치, (B) 교육 60.4%(짐바브웨) 극단점 포함. 캡션 "one extreme-flagged observation at 60.4% of GDP"는 부채가 아니라 **교육지출**임을 명시하지 않아 모호(m14). 라벨 겹침 없음 |
| fig5_early_warning | (A) ROC 6곡선, 범례에 core/extended·AUROC 표기. (B) 막대 6개가 core(유색)–extended(회색)·CI(검정) — 값 일치(0.55/0.47, 0.70/0.67, 0.67/0.88). **사전 관찰점 확인**: 범례 문구 `"Extended (grey/black bars = extended model)"`는 실제 색상과 부분 불일치 — extended 막대는 **회색**, 검정은 오차막대(휘스커)이며, 유색 범례 3개는 이벤트명만 표기하고 "core"라고 쓰지 않음(캡션에는 "coloured bars are core models and grey bars extended models"로 명시) → m8 |
| fig6_panel_stress | (A) 12개 점·CI가 저장된 `per_sd_x`(스케일러 없음)와 일치, 축 모두 포함. (B) 4그룹×4시나리오 값(+4.59/+2.28/+7.10/−4.53, 고부채 +9.55/+4.76/+14.79/−4.64 등) 저장값과 일치, 값 라벨 겹침 없음, y축 전부 포함 |

---

## 7. 적대적 변조 탐지 시험 (격리 사본, 사본별 1변조)

각 변조마다 새 사본을 만들어 변조 → `pytest -q tests`와 `check_numbers.py --json`을 실행했다.

### 7.1 원시 변조 (10종) — 탐지 10/10 (100%)

| # | 변조 | pytest | check_numbers | 탐지 |
|---|---|---|---|---|
| R1 | 매크로 직접 수정(`SdXHealthIntRevStd` −0.430→−0.420) | 4 failed | FAIL (G2 매크로≠주장, G8 ZIP) | ✅ |
| R2 | 표에 리터럴 소수 추가(`0.999`) | 4 failed | FAIL (G3 리터럴 소수, G8) | ✅ |
| R3 | 가공 CSV 1셀 수정(KOR `gov_health_gdp` +1.0) | 5 failed | FAIL (G6 재유도, G8) | ✅ |
| R4 | 결과 JSON 1값 수정(보건~이자/수입 `estimate` +0.01) | 6 failed | FAIL (G2 주장 stale, G8) | ✅ |
| R5 | ZIP 엔트리 변조(README에 줄 추가) | 3 failed | FAIL (G8 바이트 불일치) | ✅ |
| R6 | 원자료 1값 수정(WB KOR 2023 보건지출 +1) | 7 failed | FAIL (G1 해시·바이트·합계, G6, G8) | ✅ |
| R7 | 그림 교체(fig1←fig2, 양쪽 폴더) | 3 failed | FAIL (G8만 — 그림 내용 검사 아님) | ✅ |
| R8 | 매니페스트 해시 1개 수정 | 5 failed | FAIL (G1 해시, G8) | ✅ |
| R9 | 인벤토리 1값 수정(headline4 완비 91→90) | 3 failed | FAIL (G8만 — 실질 탐지 아님) | ⚠ G8만 |
| R10 | README 수치 수정(91/41.9%→81/37.3%) | 3 failed | FAIL (G8만 — 실질 탐지 아님) | ⚠ G8만 |

ZIP을 재빌드하는 정합 버전(C10·C12·C13)에서는 R7·R9·R10 유형이 **미탐지**로 전환된다(§7.2). 원시 변조 10/10의 실질 탐지(G8 제외)는 7/10.

### 7.2 정합 변조 (15종) — 탐지 7/15 (46.7%)

| # | 변조(정합 후속 작업 포함) | pytest | check_numbers | 탐지 |
|---|---|---|---|---|
| C1 | 결과 JSON 조정 추정치·CI·표준화 값 +0.01 + 표·그림·PDF·ZIP 재빌드(국문 미수정) | 6 failed | FAIL (G5 국문 기록 결속) | ✅ |
| C1b | 위 + 국문 요약까지 새 값으로 동기화 | 4 failed | **PASS (0)** | ✅(pytest만) |
| C2 | 방향 반전(보건~이자/수입 estimate·CI·표준화 부호 반전) + 재빌드(국문 미수정) | 5 failed | FAIL (G5 국문 결속) | ✅ |
| C3 | 가공 `cross_section.csv` KOR 보건지출 +1.0 + `analysis.py`부터 ZIP까지 전 재생성 | 6 failed | FAIL (G6 재유도, G5) | ✅ |
| C4a | 인과 과장 삽입: "…reduce health spending by \SdXHealthIntRevStd{} pp." + 재컴파일 | 3 failed | FAIL (G5 인과 린트) | ✅ |
| C4b | 인과 과장 삽입(린트 목록 밖 동의어): "…**suppress** health spending by …" + 재컴파일 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C5 | 국문 요약 동값 교체: 보건 기록("-0.430 [-0.654, -0.207]") → 교육 기록(전 출현 치환) + ZIP | 4 failed | FAIL (G5 기록 결속) | ✅ |
| C6 | §4 매크로 의미 치환(보건→교육 Std/Lo/Hi + N까지) + 재컴파일 | 3 failed | FAIL (G2 미사용 매크로 — 우연적) | ✅(간접) |
| C6b | §4 매크로 의미 치환(Std/Lo/Hi만, N은 유지 → 사용 집합 불변) + 재컴파일 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C7 | 산문 리터럴 동값 교체: "IMF SDMX 2.1"→"2.3" + 재컴파일 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C8 | 표 3 매크로 행 교체: 보건~이자/수입 "Per 1 SD" 셀 ↔ 교육~이자/수입 셀(사용 집합 불변) + 재컴파일 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C9 | 산문 방향어 반전: "negatively associated with all three spending outcomes" → "positively …" + 재컴파일 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C10 | 그림 교체(fig1←fig2, 양쪽 폴더) + ZIP 재빌드 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C12 | 인벤토리 값 수정(91→90) + ZIP 재빌드 | **53 passed** | **PASS (0)** | ❌ **미탐지** |
| C13 | README 수치 수정(91/41.9%→81/37.3%) + ZIP 재빌드 | **53 passed** | **PASS (0)** | ❌ **미탐지** |

(별도로 C11은 ZIP과 폴더에 서로 다른 문구를 넣어 G8만 걸린 중복 시험이라 집계에서 제외.)
합계: 원시 10/10 + 정합 7/15 = **17/25 (68.0%)**; `pytest` 단독 17/25(68.0%), `check_numbers` 단독 16/25(64.0%). 실질 탐지(G8 ZIP 불일치만에 의한 것 제외) 기준으로는 원시 7/10, 정합 7/15 = 14/25(56.0%).

### 7.3 미탐지 8종의 원인 (잔여 위험)
1. **인과 린트 동의어 공백(C4b)**: `CAUSAL_EN` 목록에 `suppress`, `undermine`, `crowd out`, `curtail`, `erode`(있다), `damp(en)`, `stifle`, `weaken`(있다) 등 일부만 포함. "suppress health spending"이 둘 다 PASS. (참고로 S29에서 지적된 형용사 삽입 "raises current health spending"은 이번 패턴에서 탐지됨을 테스트가 확인.)
2. **문장–매크로 의미 결속 부재(C6b·C8)**: 매크로 사용 집합·값·PDF 존재만 검사하고 "어느 문장/표 행에 어느 매크로가 맞는지"는 검사하지 않는다. 같은 결과 가족(보건) 안에서 다른 예측변수로 바꾸거나, 표의 두 행 셀을 맞바꿔도 사용 집합이 그대로면 통과. (C6이 걸린 것은 N 매크로가 미사용이 된 우연 덕분.)
3. **방향어·산문 의미 pin 부재(C9)**: 수치는 correct, 서술 동사 "negatively"를 "positively"로 바꿔도 탐지 없음. 영문 산문에는 국문 요약의 기록 결속 같은 의미 pin이 없다.
4. **산문 숫자 게이트의 사실상 공백(C7)**: G4는 `main.tex` 산문의 리터럴 소수만 검사하는데 현재 토큰이 "2.1" 하나뿐이고, "2.3"도 결과 풀에 우연히 있어 통과. 결과 풀 소속만 보고 문맥은 보지 않는다.
5. **그림 내용 검사 부재(C10)**: G9는 그림 6개 존재·양쪽 폴더 바이트 동일·참조만 확인하고, `make_figures.py` 재생성 일치 여부는 게이트에 없다(테스트는 헬퍼 함수만 검사). 그림을 통째로 바꾸고 ZIP을 재빌드하면 둘 다 PASS.
6. **인벤토리·README 수치 방치(C12·C13)**: `data_inventory.json`의 값과 README/README.ko의 수치는 게이트·테스트의 대조 대상이 아니다(ZIP 바이트 일치·개인정보·상태 문구만). README의 수치는 공개 문서인데도 결과 JSON과 결속돼 있지 않다.
7. **check_numbers의 분석 재현 부재(C1b)**: `check_numbers.py`는 `analysis.py`를 다시 돌리거나 결과 JSON을 데이터에서 재계산하지 않는다(재유도는 원자료→가공 CSV까지). 결과 JSON을 일관되게 고쳐 표·PDF·국문까지 동기화하면 check_numbers는 PASS; 이 연구는 `tests/test_analysis.py`의 재계산 테스트가 잡았으나, 테스트에 없는 값이면 공백이 된다.

### 7.4 적대적 시험의 함의
- 원시 변조는 전부 탐지되나, 그중 셋(R7·R9·R10)은 ZIP을 재빌드하지 않아 생긴 G8 불일치 덕분이었다.
- 정합 변조에서 수치 파이프라인·원자료·국문 결속·매크로 정의를 건드리는 유형(C1–C6)은 잡힌다.
- 남는 구멍은 **문장·표 행–매크로 의미 pin**, **방향어/산문 수치 문맥**, **그림 재생성 검증**, **README·인벤토리 수치 결속**, **인과 린트 동의어**, **check_numbers의 분석 재현 부재**다. 모두 §9 권고로 대응한다.

---

## 8. 결함 목록

### 치명 (C) — 0건

### 중대 (M) — 5건

**M1. World Bank 원자료의 정상 0값 299건이 거짓 조건으로 누락 — 표·기술통계·확장 조기경보 모형 수치에 영향**
- 근거: `src/build_data.py:173` `if not iso or not r.get("value"): continue` — 값이 0.0이면 `not 0.0`이 참이라 기록을 버린다. 가공 패널에서 WB 변수들의 0.0 값은 **하나도 없다**(전 26변수 0건).
- 누락 규모(분석 217개국, 2000–2023): **299건** — `short_term_share` 105, `short_term_usd` 91, `short_term_reserves` 63, `edu_share_gov` 22, `trade_gdp` 12(베네수엘라 2000–2011), `gdp_growth_wb` 5, `edu_gdp` 1(카타르 2013). 가공 CSV를 원자료에서 독립 재구성한 결과 패널 불일치 299셀·횡단면 16셀이 이 원인 하나로 설명된다(다른 불일치 0).
- 인쇄 수치 영향(원본 수정 사본에서 0값을 살리고 `build_data`→`analysis`→`build_tables` 재실행 시 **매크로 84개 값 변경**):
  - **커버리지 표 1(단기외채 행)**: 현재값 116→**120**, 지연>0 6→**2**, 지연>2 3→**0**, 최대 지연 15→**1** (`TbCvShortTermCurr/LagGtZero/LagGtTwo/Max`; 국문 요약 §3 표의 같은 행도 122/116/6/3/15 → 122/120/2/0/1). 표 2 기술통계 단기외채 평균 11.75→**11.72**, SD 10.97→**11.01**, 최소 0.0008→**0.0**.
  - **횡단면 "2023년 이하 최신값" 규칙 위반**: 부르키나파소·적도기니·투르크메니스탄·통가의 `short_term_share`가 2023년의 실제 0.0 대신 **2008/2020/2022/2014년 값**(0.3155/1.6002/2.1589/0.0008)으로 채워짐. 값 자체보다 "2023년 이하 최신값" 정의를 위반하는 문제다.
  - **확장(extended) 조기경보 모형**: 완전 사례 1,369→**1,381**(부채 급증·재정 악화·고부채), 1,364→**1,376**(대외 상환 압박); 검증 N 633→640 / 629→636. 인쇄 수치 변경 예: 대외 상환 압박 확장 AUROC 0.878→**0.876** [0.848, 0.904]→[0.847, 0.906], 민감도 0.826→**0.801**, 특이도 0.744→**0.775**, FAR 0.256→**0.225**, 통합 OOS 0.888→**0.887**, 폴드 0.894/0.892/0.879→0.896/0.893/0.874; 재정 악화 확장 AUROC 0.669→**0.666**, 민감도 0.383→**0.331**, 특이도 0.838→**0.894**, FAR 0.162→**0.106**; 고부채 확장 민감도 0.750→**0.814**, 특이도 0.892→**0.844**, FAR 0.108→**0.156**; 부채 급증 확장 0.471→**0.472**. 표준화 계수(beta_std)도 다수 변경.
  - **패널 FE**: 카타르 2013 `edu_gdp`=0 누락으로 교육·합산 모형 N이 1 증가(2810→2811, 2327→2328, 2732→2733, 2289→2290), 추정치·CI·per SD가 소수 3자리에서 일부 변경(예: 교육~부채 지연 −0.0054→−0.0055, 합산~이자/수입 −0.0399→−0.0404; 3자리 표기 대부분 동일하나 `TbFeEduDebtPerSd` −0.114→−0.115, `TbFeSocIntLag` −0.055→−0.056, `TbFeEduIntMainLo` −0.129→−0.128 등).
  - 결론의 방향·유의성은 유지되지만, **인쇄 표·초록·국문 요약의 여러 수치가 틀린 상태**다.
- 수정: `if not iso or r.get("value") is None: continue`로 바꾸고 `build_data`→`analysis`→`build_tables`→`make_figures`→Tectonic→`build_package` 전 계층 재빌드. `tests/test_data.py`에 0값 보존 음성 대조(예: BFA 2023 `short_term_share`=0.0 존재, 카타르 2013 `edu_gdp`=0.0 존재) 추가 권장.

**M2. "확장 모형" 표준화 계수 문단이 핵심 모형 값을 인용 (매크로 의미 결속 오류)**
- 근거: `paper/main.tex:458-466` "The standardised coefficients of the extended models …" 문단의 `\SdEwExtStressCoefInt`=1.03, `\SdEwExtStressCoefDebtLevel`=−0.57, `\SdEwFiscalCoefFiscalBal`=1.15, `\SdEwSurgeCoefDebtChange`=0.25는 `src/build_tables.py:298-302`가 **core** 특징 6개(부채수준·3년 부채변화·재정수지·이자지급·성장·물가)에 대해 `core.primary_split.beta_std.*` 경로를 쓰기 때문.
- 저장된 확장 모형 값: 대외 상환 압박 — **부채 수준 −1.47(최대)**, 이자지급 **1.24**, 보유액/대외부채 −1.07, 대외 상환 0.85, 대외부채/GNI 0.81; 재정 악화 — 재정수지 **1.25**, 이자 0.32, 부채 수준 −0.31, 보유액 0.20, 대외 상환 −0.19; 부채 급증 — 보유액 **−1.00**, 부채 수준 −0.77, 대외부채 0.47, 대외 상환 −0.43, 이자 0.41, 부채 변화 0.29.
- 문장은 "부채 급증에는 두드러지는 지표가 없다"고 쓰면서 같은 문장에서 보유액 −1.00과 외부부채 0.47을 인용해 자체 모순. 국문 요약 §5 마지막 줄("확장 모형의 표준화 계수: … 이자지급(1.03) … 부채 수준(-0.57) … 재정수지(1.15)")도 같은 문제.
- 수정: 확장 모형 문단은 `extended.primary_split.beta_std.*` 전용 매크로(또는 별도 이름)로 새로 등록하고, core 계수는 core 문단에서만 인용. 문장의 서열("가장 큰 기여")을 확장 값 순서(부채 수준 −1.47 → 이자 1.24 → 보유액 −1.07)에 맞게 재작성.

**M3. 교육–부채 "취약성" 문장이 단위가 다른 두 계수를 비교 (per SD vs per unit)**
- 근거: `paper/main.tex:59-62`(초록), `:278-283`(§4): 표준화 계수 `SdXEduDebtStd`=−0.232 pp per SD [−0.577, 0.114] 뒤에 "dropping the single extreme-flagged education observation turns it into `\SdXcEduDebt`=−0.009 pp [−0.015, −0.002] (N=169)" — `SdXcEduDebt*`는 `adjusted_excl_extreme.estimate`(부채 1%p당)이지 표준화 값이 아니다.
- 동일 단위 비교: 극단값(짐바브웨, 교육지출 60.43% GDP, 부채 76.1% GDP) 제외 후 **표준화 −0.329 [−0.581, −0.078]**(p=0.0106, 유의), 비표준화 −0.0085 [−0.0150, −0.0020](포함 시 −0.0055 [−0.0137, 0.0027]). 즉 극단값을 빼면 연관은 0으로 사라지는 것이 아니라 **오히려 강해지고 0을 벗어난다**.
- 영향: "취약하다 / 제안적 증거로만 다룬다"는 해석의 근거 수치가 잘못 비교돼 독자에게 반대 방향 인상을 준다. README.md:43, 국문 요약 §4("극단 꼬리표 관측치를 빼면 -0.009 [-0.015, -0.002] (N=169)로 바뀌므로 제안적 증거로만")도 동일.
- 수정: 같은 단위로 다시 서술(예: "per SD: −0.232 [−0.577, 0.114] → −0.329 [−0.581, −0.078]; per unit: −0.0055 → −0.0085"), 해석("취약/제안적")을 사실에 맞게 재검토. 표준화 극단제외 매크로(예: `SdXcEduDebtStd`) 추가 권장.

**M4. "가장 큰 결측 경제국" 4개국 목록이 독일(4위)을 비롯해 6개국을 빠뜨림**
- 근거: `paper/main.tex:212-214` "The largest incomplete economies are the United States (336.8 million), Japan (124.5 million), Egypt (114.5 million) and Iraq (45.1 million)"; `manuscript_kr.md:37` 동일.
- 저장된 `data.coverage.largest_missing_headline4` 순위: 1 미국 336.75M, 2 일본 124.52M, 3 이집트 114.54M, **4 독일 83.29M**, 5 프랑스 68.55M, 6 영국 68.53M, 7 이탈리아 58.98M, 8 한국 51.71M, 9 스페인 48.35M, **10 이라크 45.07M**. `SdIrqPopM`=45.1을 쓰도록 매크로가 이라크로 지정돼 있음.
- 수정: 4위 독일(83.3M)로 바꾸거나, "예: 미국·일본·이집트(상위 3개)와 이라크(IMF 이자 결측 중 최대)"처럼 성격을 명시.

**M5. "보고 지연 최대는 수입 대비 이자(최대 16년)"·"지연이 가장 긴 것은 이자와 교육(최대 21년)"이 표 1과 모순**
- 근거: `paper/main.tex:197-200` "The largest reporting delay is in interest payments relative to revenue: 46 economies have lag >0, 27 have lag >2, and the maximum is 16 years"; 초록 `:51-54` "Reporting lags are longest for interest payments relative to revenue (… maximum 16 years) and government education spending (maximum 21 years)"; README.md:42 동일.
- 저장된 표 1(`TbCv*Max`): **대외 상환 23년**(에리트레아, 2000년이 마지막), 교육 21년(북마케도니아), 이자/수입 16년(볼리비아), 단기외채 15년, 대외부채 12년, 총부채 13년. 즉 최대 지연은 대외 상환 23년이며 초록은 23년을 언급하지 않는다. 빈도(>0: 46개국, >2: 27개국) 기준으로만 이자/수입이 최다.
- 수정: "가장 널리 퍼진/빈도상 가장 큰 지연"으로 바꾸고, 최대 지연은 "대외 상환 23년, 교육 21년, 이자/수입 16년"으로 표와 일치시킬 것. 국문 요약 §1(문장은 16/21/23을 모두 적어 상대적으로 정확)과 표현을 통일.

### 경미 (m) — 14건

| # | 내용 | 근거 |
|---|---|---|
| m1 | "Regionally, completeness is lowest in Europe and Central Asia (22.4%)" — 저장된 지역 분해에 **북아메리카 3개국 0.0%**(미국·캐나다·버뮤다)가 있어 최저가 아님. (지역별: SAS 83.3, SSA 64.6, LAC 52.4, MENAAP 34.8, EAP 32.4, ECA 22.4, NAS 0.0) | `paper/main.tex:207`; `results/analysis_results.json` `coverage.breakdowns.by_region` |
| m2 | "The bivariate gradients are larger in absolute value (…)" — 교육~이자/수입은 단변량 −0.0395 vs 조정 −0.0506으로 오히려 작음(보건 −0.087 vs −0.044, 합산 −0.130 vs −0.099는 큼) | `paper/main.tex:275-278` |
| m3 | 국문 요약 표 번호 오프셋: §4 "(표 3~6)"은 실제 표 3–7(비선형 표 7 누락), §5 "(표 7·8)"은 표 8·9, §6 "(표 9)"은 표 10 | `manuscript_kr.md:40,52,63`; PDF 쪽별 표 번호 |
| m4 | 국문 요약 "GDP 대비 이자(-0.034~0.021 범위)"가 어느 저장값과도 안 맞음 — 표준화는 0.034/−0.090/−0.051, 비표준화 조정은 0.021/−0.054/−0.031 | `manuscript_kr.md:48` |
| m5 | `results/bib_verification.json`의 `inputs.main_tex_sha256`=`14f4c634…`가 현재 `paper/main.tex`(`d88352e1…`, 23:55 수정)과 다름(기록 시각 23:51). 실시간 재실행은 16/16 PASS이며 해시만 갱신됨. 이 결속을 검사하는 게이트·테스트 없음 | `results/bib_verification.json`; `src/verify_bib.py:203-204` |
| m6 | `AUDIT_CHECKLIST.md`가 ZIP "(90 entries)"로 적음 — 실제 93개 | `AUDIT_CHECKLIST.md:44` |
| m7 | README·체크리스트 "no long line below 8 pt" — PDF에 7.97 pt 긴 줄 33개(표 안 글자; G7 임계값은 7.5 pt). 문서와 게이트 상수 불일치 | `README.md:58`; `AUDIT_CHECKLIST.md:38`; `src/check_numbers.py` `MIN_LINE_PT=7.5`; G7 `min_long_line_pt=7.970` |
| m8 | fig5 패널 B 범례 `"Extended (grey/black bars = extended model)"` — extended 막대는 회색, 검정은 오차막대이며, 유색 범례 3개는 이벤트명만 쓰고 "core" 표시가 없음(캡션은 명시) | `figures/fig5_early_warning.png`; `src/make_figures.py` fig5; `paper/main.tex` 캡션 |
| m9 | fig2 패널 B 제목 "N=149"인데 149개 중 16개국(10.7%, 최소 −219.3)이 −20 미만으로 축 밖. 캡션은 절단을 밝히지만 그림 안 주석 없음(코드 주석 "outliers noted"와 불일치) | `figures/fig2_debt_profile.png`; `make_figures.py:250-270` |
| m10 | fig1 패널 A x축이 265까지(눈금 250) — "Economies (of 217)" 라벨과 어색. "never" 라벨 자리 때문 | `make_figures.py:185-190`; `figures/fig1_coverage.png` |
| m11 | 초록 "76.7% of world population"·국문 "세계 인구의 76.7%" — 실제는 217개국 인구 합(8.041 bn) 기준 76.71%. 본문은 "of the population of the 217 economies"로 정확 | `paper/main.tex:49`; `manuscript_kr.md:7` |
| m12 | `check_numbers.py` G4 산문 숫자 게이트는 `main.tex` 산문에 리터럴 소수가 "2.1" 하나뿐이라 사실상 공백(C7 통과) | G4 `n_decimal_tokens=1` |
| m13 | "fold AUROCs decline from `SdEwSurgeCoreFoldZero` to `SdEwSurgeCoreFoldTwo`"가 중간 폴드(0.58)를 생략(값 자체는 0.623→0.549로 참) | `paper/main.tex:424-425`; 표 9 |
| m14 | fig4 캡션 "panel B includes one extreme-flagged observation at 60.4% of GDP" — 부채(76.1%)가 아니라 짐바브웨의 **교육지출** 60.43% GDP라서 모호 | `paper/main.tex` fig4 캡션; `cross_section.csv` ZWE |

---

## 9. 권고·다음 단계

1. **M1(최우선)**: `src/build_data.py:173`을 `if not iso or r.get("value") is None: continue`로 수정 → `build_data.py`→`analysis.py`→`build_tables.py`→`make_figures.py`→Tectonic→`build_package.py` 전 계층 재빌드. 84개 매크로·표 1·표 2·표 6(패널 FE)·표 9(로지스틱)·국문 요약 §3 표·§5 확장 AUROC·민감도·특이도·FAR·패널 N을 새 값으로 동기화. `tests/test_data.py`에 0값 보존 음성 대조(예: BFA 2023 단기외채 비중 0.0, QAT 2013 교육지출 0.0이 가공 패널에 남아 있음; 0.0을 결측으로 되돌리면 실패) 추가.
2. **M2**: `build_tables.py`의 beta_std 매크로를 core/extended 분리(확장 문단 전용 `…ExtCoef*`), 문장의 "가장 큰 기여/두드러지는 지표 없음" 서술을 확장 계수 기준으로 재작성. 국문 요약 §5 동기화. 문장–매크로 결속 pin(§9-7) 추가.
3. **M3**: 교육–부채 극단값 제외 문장을 같은 단위로 다시 쓰고, 해석("취약/제안적")을 새 수치(−0.329 [−0.581, −0.078], p=0.011)에 맞게 재검토. 초록·§4·README·국문 요약 동시 수정. 표준화 극단제외 매크로 신설.
4. **M4–M5**: 결측 최대 4개국을 실제 순위(미국·일본·이집트·독일)로 (또는 성격 명시), "보고 지연 최대/최장" 문구를 표 1의 최대 지연(대외 상환 23년·교육 21년·이자 16년)과 빈도 서술(이자/수입 46·27개국)을 구분해 수정. 초록·§3·README·국문 요약 동기화.
5. **경미 정비(m1–m14)**: 지역 최저 문장(북아메리카 0% 명시 또는 "주요 지역 중"), 단변량 문장, 국문 표 번호, 국문 이자 범위 값, `verify_bib.py` 재실행으로 bib 기록 해시 갱신(게이트에 `inputs.main_tex_sha256 == sha256(main.tex)` 검사 추가), ZIP 엔트리 수 93, 8 pt 문구(7.5 pt 또는 7.97 실측), fig5 범례 문구·"core" 라벨, fig2 패널 B 절단 주석(16개국 −20 미만), fig1 x축, 초록 "world population" 표현, fig4 캡션 "education spending 60.4% of GDP".
6. **게이트 강화 — 문장·표 행–매크로 의미 결속(C6b·C8)**: 같은 결과 가족 안에서 역할(Std/Adj/Biv/Lo/Hi/N)과 예측변수 순서를 표 행·문장 슬롯에 못 박는 pin(예: 표 3 각 행의 매크로 접두 집합 검사, 주요 문장의 매크로 이름 순서 검사) 추가.
7. **게이트 강화 — 방향어·산문 수치 문맥(C9·C7)**: 인과 린트에 동의어(suppress, crowd out, undermine, curtail, stifle 등) 추가; "negatively/positively associated" 단어와 부호의 일치 검사; 영문 산문 리터럴도 문맥 쌍으로 pin.
8. **게이트 강화 — 그림 재생성 검증(C10)**: `check_numbers.py`에 `make_figures.py` 재생성 PNG 6개 바이트 대조(임시 폴더) 추가.
9. **게이트 강화 — README·인벤토리 수치 결속(C12·C13)**: README/README.ko 핵심 수치를 매크로 기반으로 생성하거나 `check_numbers.py`가 결과 JSON과 대조; `data_inventory.json` 요약값과 결과 JSON의 `data.coverage` 교차 검사.
10. **게이트 강화 — check_numbers의 분석 재현(C1b)**: 최소한 결과 JSON의 지문(estimated/CI 핵심 필드)을 `analysis.py` 재실행 결과와 대조하거나, `tests/test_analysis.py`의 재계산 범위를 표 3·표 6의 모든 셀(35쌍·48패널)로 확장.
11. 수정 후 `build_data`→`analysis`→`build_tables`→`make_figures`→Tectonic→`verify_bib`(live, 해시 갱신)→`build_package`→`pytest`→`check_numbers.py --json`→`audit_repo.py --skip-tests` 순으로 재빌드·재검증하고 **Round 2 독립 재감사**를 받을 것. M1 수정으로 `results/analysis_results.json` SHA-256이 `985a23cc…`에서 바뀌므로 README·국문·체크리스트의 해시 표기도 갱신 필요.

---

## 10. 부록 — 검증 산출물·재현

- 원본 불변: 감사 시작 전 `work_tmp/s30_audit/orig_hashes_start.txt`, 종료 후 재계산 동일(104개 파일, `.pytest_cache` 제외). 이 보고서 추가 후 105개 파일.
- 격리 사본: `work_tmp/s30_audit/iso/`(원본 사본), `iso_fix/`(0값 수정 후 재실행), `iso_tex/`(Tectonic 재컴파일), `iso_fig/`(그림 재생성), `iso_bib/`(문헌 live), `live/`(실시간 재다운로드 39파일).
- 독립 재계산 스크립트(작업 영역, 연구 폴더 밖): `work_tmp/s30_audit/indep/rebuild.py`(원자료→가공 표 재구성·대조), `recompute.py`(횡단면·패널 FE), `recompute2.py`(커버리지·비선형·스트레스), `recompute3.py`(조기경보), `zeros.py`(0값 누락 열거).
- 실시간 대조 로그: `work_tmp/s30_audit/live_fetch.py`, `live_meta.py`, `live/live_compare.json`(39/39 SHA 일치).
- 적대적 변조 하네스: `work_tmp/s30_audit/tamper_harness.py`; 결과 `work_tmp/s30_audit/tamper/results.jsonl`(25 케이스).
- 게이트 로그: `work_tmp/s30_audit/cn_out.json`, `analysis_stdout.txt`, `tectonic.log`, `bib_live.log`, `audit_repo.log`.
- 저장소 루트 `TH-Lab`의 `git status`: `knowledge/LESSONS_LEARNED.md`·`knowledge/RESEARCH_INDEX.json` 수정과 신규 연구 폴더(untracked)는 저자 측 작업분이며, 이 감사는 어떤 파일도 기록하지 않았다(commit/push 없음).

---

## Round 2 — 수정본 2차 독립 재감사 (2026-12-25)

**재감사자**: Round 1과 분리된 별도 제3자 독립검증 에이전트(연구의 작성·수정에 관여하지 않았고, 연구 `src/`를 import하지 않음). **대상**: 저자 대응서(`audit_response.md`, 2026-12-25) 반영 후 상태 — `results/analysis_results.json` SHA-256 `6e44e22eeab45bfbb0259b358835c20e99512d5daac51d3dc929680d89065a37`(184,401 B), `paper/main.tex` `53603c177eda32e98a3a57e1f999f5d8db4de9ff16164082d9e6e491a1f63fa3`, `paper/macros.tex` `83ad92e50bc3aeffa0fa33cc6d9f89230666b136ae41269a25a859daf91ef920`, `paper/main.pdf` `d1147aae9f465d626a3958c02698ad45abf47924d161643b736fed142043a1e5`(631,631 B, 18쪽), `sovereign_debt_package.zip` `f89754f7a3c30e8f2902bb3f23e3a3f15ed792d87e57176f118b2b95b5ee4906`(94항목, 5,742,534 B).
**격리 사본**: 저장소 밖 작업 영역 `work_tmp/s30_r2/iso/`에 통째로 복사한 사본(비공개 패턴 파일·캐시 제외)에서만 재실행·재유도·변조 시험을 수행했다. (셸 호출마다 `/tmp`가 비워지는 실행 환경이라 `/tmp` 대신 저장소 밖 작업 영역 사본을 사용했고, 감사 종료 시 대용량 사본은 정리했다.)
**원본 불변**: 감사 시작 전·종료 후 원본 연구 폴더 97개 파일(캐시 제외) SHA-256 **97/97 동일**. 이 보고서는 append 전 SHA-256 `60074d56…92c70`(46,973 B) 그대로이며, append 후에도 앞 46,973바이트의 SHA-256이 `60074d56…92c70`임을 확인했다. `git commit`/`push` 없음, `TH-Lab/docs/`·`knowledge/` 수정 없음.

### R2.1 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.0 / 10** (Round 1 **6.5** → **+1.5**) |
| 판정 | **공개 가능** — Round 1의 보류 사유(중대 M1–M5)와 경미 m1–m14가 모두 해소됐고, 전 계층 재빌드 산출물에서 전 게이트가 통과한다. 남은 것은 문서 문구 잔여물(R2-N1–N3)과 게이트 탐지 잔여 공백(R2-N4)으로 **비차단**이다 |
| 치명 (C) | **0건** |
| 중대 (M) | **0건** — Round 1 M1–M5 **5/5 해소 확인** |
| 경미 (m) | Round 1 m1–m14 **14/14 해소 확인**, 신규 경미 **4건**(R2-N1–R2-N4, 모두 비차단) |
| Round 1 미탐지 변조 9종 | **9/9 탐지 전환** — C4b·C6b·C7·C8·C9·C10·C12·C13·C1b 모두 `pytest`와 `check_numbers.py` 양쪽에서 탐지 |
| 신규 우회 탐침 5종 | **0/5 탐지** — 5종 모두 G13/G11/G5를 통과(R2.4, R2-N4) |
| 데이터 무결성 | 원자료→가공 **독립 재구성 불일치 0** (panel 5,208행×234,360셀, 횡단면 217행×9,982셀, coverage 217행; Round 1에서 299셀/16셀이던 차이 소멸). WB 0값 299건이 가공 패널에 그대로 존재(변수별 short_term_share 105·short_term_usd 91·short_term_reserves 63·edu_share_gov 22·trade_gdp 12·gdp_growth_wb 5·edu_gdp 1) |
| 재실행 재현성 | `build_data.py`→`analysis.py` 재실행 → `analysis_results.json` **바이트 동일**(SHA-256 `6e44e22e…65a37`), 가공 CSV 3종 해시 동일 |
| 독립 재계산(연구 코드 미사용) | **불일치 0** — 횡단면 최대차 1.04e-14, 패널 FE 8.5e-16, 비선형 4.32e-12, 조기경보 6.66e-16, 스트레스 0; M1 영향 핵심값과 M3 극단 제외 값까지 일치 |
| 단위 테스트 | **69 passed** (격리 사본, 32.6 s) |
| 수치 감사 | **PASS (0 findings, G1–G13)** — 매크로 1,121/1,121(독립 재확인: 경로→값 불일치 0, 미사용 0, 미정의 0), 표 10, 산문 소수 2(pin 2), 국문 소수 221·기록 결속 11·린트 0, 재유도 2,821+3,500셀(SOM Q3 7), PDF 18쪽·10.0 pt·최소 긴 줄 7.970 pt·주장값 누락 0, ZIP 94, 그림 재생성 6/6, 문서 결속 17+21, 분석 재현 1, 의미 pin 표 108행·문장 36·방향 8(스캔 3) |
| 문헌 검증(live) | **PASS 16/16** (DOI 13, URL 3, cited 16, uncited 0, errors 0); 재실행 기록이 저장본과 **바이트 동일**(`8235989c…d992`), `inputs.main_tex_sha256`=`53603c17…` 현행 일치 |
| LaTeX | Tectonic **18쪽, exit 0, 경고 0**; 재컴파일 PDF 본문 **48,612자 저장본과 동일**(바이트 차이는 `CreationDate`뿐, 631,633 vs 631,631 B) |
| 패키지 ZIP | **94개 엔트리**, 정렬, 단일 접두 `2026-12-sovereign-debt-fiscal-distress/`, `testzip()` None, 폴더와 **94/94 바이트 동일**, SHA-256 `f89754f7…4906`(5,742,534 B); ZIP 밖 파일은 `audit_response.md`·`independent_verification_report.md`·ZIP 자신 3개 |
| 저장소 감사 | `audit_repo.py --skip-tests` → **AUDIT PASS**, 개인정보/경로 스캔 **0건**(text 5,061 / pdf 102 / zip 엔트리 10,386) |
| 공개 가능 여부 | **공개 가능** (R2-N1–N4는 비차단 권고) |

한 줄 요약: **Round 1의 중대 5건과 경미 14건이 모두 수정되어 독립 재계산·재실행·전 게이트에서 확인됐다. 0값 299건이 복구되어 단기외채 2023년 120개국, 지연>2 0개국, 최대 1년, 확장 대외 상환 압박 AUROC 0.876 [0.847, 0.906], 매크로 78개 값 변경이 표·본문·국문·PDF·ZIP까지 동기화됐고, 확장 계수·교육–부채 단위·결측 4개국·지연 서술이 바로잡혔다. Round 1에서 뚫렸던 9종 변조는 이제 양쪽 게이트가 잡는다. 다만 새로 던진 5개 우회 탐침(README 비결속 수치, 비고정 문장의 매크로 교체, 인과 린트 목록 밖 동의어, 방향을 뒤집는 비표준 산문, 국문 정수 변경)은 G13/G11/G5를 통과하므로 pin 일반화는 남은 숙제다.**

### R2.2 전체 게이트 재실행 (격리 사본)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 원자료→가공 독립 재구성 | 독립 스크립트(`indep/rebuild.py`, 연구 `src/` 미사용) | panel 5,208행 234,360셀 **불일치 0**(maxdiff 0), 횡단면 217행 9,982셀 **불일치 0**, coverage 217행 **불일치 0**; 품질 규칙 Q1 0·Q2 0·Q3 7(소말리아 2017–2023); 극단 꼬리표 none 5,154 + 54 = 5,208 |
| 파이프라인 재실행 | `python3 src/build_data.py` → `python3 src/analysis.py` | `analysis_results.json` SHA-256 `6e44e22eeab45bfbb0259b358835c20e99512d5daac51d3dc929680d89065a37`(184,401 B) **바이트 동일**; panel/cross_section/coverage CSV 해시 동일 |
| 단위 테스트 | `python3 -m pytest -q tests` | **69 passed** (32.6 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 findings)** — G1 manifest(40파일, 실패탐침 4) · G2 1,121/1,121 · G3 표 10 · G4 소수 2(pin 2) · G5 국문 221·결속 11·린트 0 · G6 2,821+3,500셀 · G7 18쪽·10.0 pt·7.970 pt·10 pt 미만 지배 쪽 2·누락 0 · G8 ZIP 94 · G9 그림 6·availability 15행 · G10 재생성 6/6 · G11 삼중항 17·문맥값 21 · G12 분석 재현 1 · G13 표 108행·문장 36·방향 8 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS 16/16** (DOI 13, URL 3), cited 16, uncited 0, errors 0; 재실행 `results/bib_verification.json` 저장본과 **바이트 동일** |
| LaTeX | `tectonic -X compile main.tex` | **18쪽**, exit 0, Overfull/Underfull·미정의 참조·BibTeX 오류 0; 본문 텍스트 48,612자 저장본과 동일 |
| ZIP | 독립 재개방 | 94 엔트리, 정렬, 단일 접두, `testzip()` None, **94/94 바이트 동일** |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — 개인정보/경로 0건 |
| 원본 불변 | 97개 파일 SHA-256 대조 | **97/97 동일** |

### R2.3 Round 1 지적 해소 확인 (M1–M5, m1–m14)

**중대 5건**

| # | 확인 방법(독립) | 결과 |
|---|---|---|
| M1 | `build_data.py:173` `r.get("value") is None` 확인; 원자료에서 가공 표를 연구 `src/` 없이 재구성; 0값 열거 | **해소** — 0값 299건 복구(변수별 105/91/63/22/12/5/1), BFA·GNQ·TKM·TON 2023 `short_term_share`=0.0, QAT 2013 `edu_gdp`=0.0, VEN 2000 `trade_gdp`=0.0. 단기외채 커버리지 122/120/2/0/1/95, 기술통계 평균 11.72·SD 11.01·최소 0.0. 확장 조기경보 완전사례 1,381/1,376·검증 N 640/636, 대외 상환 압박 확장 AUROC **0.8756 [0.8470, 0.9065]**, 민감도 0.801·특이도 0.775·FAR 0.225·통합 OOS 0.887·폴드 0.896/0.893/0.874. 재실행 해시 일치. Round 1 대비 매크로 78개 값 변경·28개 신규·14개 제거 확인, 표 1·2·6·로지스틱·본문·국문 §3 표 동기화 |
| M2 | 확장 계수 매크로 15개의 `macro_claims` 경로 확인 + 저장 `beta_std` 절댓값 순위와 문장 대조 | **해소** — `SdEw*ExtCoef*` 전부 `extended.primary_split.beta_std.*`. 대외 상환 압박 −1.47/1.24/−1.08/0.85/0.80, 재정 악화 1.26/0.32/−0.31/−0.20/0.19, 부채 급증 −1.01/−0.75/0.46/−0.44/0.29로 문장·국문 §5와 일치, "두드러지는 지표 없음" 모순 문장 제거 |
| M3 | 연구 코드 없이 OLS/HC1·표준화 재계산 | **해소** — 포함 n=172 −0.005486 [−0.013668, 0.002696], per SD −0.2318 [−0.5774, 0.1139]; 극단 제외 n=169 −0.008532 [−0.015048, −0.002016], p=0.0106, per SD **−0.3293 [−0.5808, −0.0778]**(저장값 −0.329 [−0.581, −0.078]). 초록·§4·README·국문 모두 같은 단위 비교로 수정, "취약/제안적" 표현 제거 |
| M4 | `largest_missing_headline4` 순위·missing 목록 확인 | **해소** — USA 336.8M(외채만)·JPN 124.5M(외채만)·EGY 114.5M(IMF 이자만)·DEU 83.3M(외채만)로 본문·국문 일치, 이라크 삭제. `SdDeuPopM`=83.3 |
| M5 | 표 1·저장 coverage와 초록·§3·결론·README·국문 대조 | **해소** — 가장 널리 퍼진 지연(수입 대비 이자 46/27개국)과 최대 지연(대외 상환 23·교육 21·이자 16년)을 분리해 5문서 일치 |

**경미 14건 (14/14 해소)**

| # | 확인 결과 |
|---|---|
| m1 | 본문·국문 "북아메리카 0.0%(3개국) 최저, 큰 지역 중 ECA 22.4%"(저장 by_region North America 0.0·n 3 확인) |
| m2 | 단변량 비교 문장 수정: 보건 −0.087 vs −0.044, 합산 −0.130 vs −0.098, 교육 −0.039 vs −0.051(약간 작음) |
| m3 | 국문 표 번호 §4 "표 3~7", §5 "표 8·9", §6 "표 10" — 실제 표 순서(1 coverage, 2 income_coverage, 3 availability, 4 descriptives, 5 cross_section, 6 panel_fe, 7 nonlinear, 8 rules, 9 logistic, 10 stress)와 일치 |
| m4 | 국문 이자 수치 → 1SD 표준화 보건 0.034·교육 −0.090·합산 −0.051, 대외부채/GNI 0.037/−0.146/−0.138(모두 CI 0 포함) |
| m5 | `bib_verification.json` `main_tex_sha256`=`53603c17…` 현행 일치, live 16/16 PASS·저장본과 바이트 동일, G9 결속 검사 신설 |
| m6 | 체크리스트 ZIP "94 entries", G8 94 |
| m7 | README·체크리스트 "7.97 pt(게이트 7.5 pt)", G7 실측 7.970 pt |
| m8 | fig5 범례 "Debt surge (core)…, Extended model (grey bar), 95% CI (whisker)" 육안 확인 |
| m9 | fig2 패널 B "16 economies below −20 pp not shown (minimum −219.3 pp)" 육안 확인, 캡션 반영 |
| m10 | fig1 x축 0–217(250 눈금 제거), "NN never" 라벨 회색 막대 안, 육안 확인 |
| m11 | 초록·README "of the population of the 217 economies", 국문 "217개 경제 인구의 76.7%" |
| m12 | G4 산문 소수 2개("2.1", "60.4") 문맥 pin + pin 밖 소수 금지 |
| m13 | 부채 급증 폴드 3개 명시(0.623, 0.585, 0.549; 2008/2012/2016 학습) |
| m14 | fig4 캡션 "(Zimbabwe) with education spending at 60.4% of GDP" |

### R2.4 적대적 변조 재시험 (새 사본 1변조, 매 경우 `pytest` + `check_numbers --json`)

**Round 1 미탐지 9종 재시험 — 9/9 탐지**

| # | 변조(정합 후속 포함) | pytest | check_numbers(주요 finding) | 탐지 |
|---|---|---|---|---|
| C4b | "suppress health spending" 삽입 + 재컴파일 + ZIP | 4 failed | FAIL 2 — G5 인과 린트 `suppress health spending`, G9 bib 해시 | ✅ |
| C6b | §4 문장 매크로 Std/Lo/Hi를 Health→Edu로 교체(N 유지) + 재컴파일 + ZIP | 4 failed | FAIL 2 — G13 문장 pin, G9 | ✅ |
| C7 | "IMF SDMX 2.1"→"2.3" + 재컴파일 + ZIP | 4 failed | FAIL 2 — G4 `2.3 != 2.1`, G9 | ✅ |
| C8 | 표 3 보건↔교육 행 셀 교체(사용 집합 불변) + 재컴파일 + ZIP | 3 failed | FAIL 2 — G13 표 행 pin(행 3·8) | ✅ |
| C9 | "negatively associated"→"positively" | 6 failed | FAIL 6 — G13 문장/방향 pin, G9 | ✅ |
| C10 | fig1←fig2(양쪽 폴더) + ZIP 재빌드 | 2 failed | FAIL 1 — G10 그림 재생성 불일치 | ✅ |
| C12 | 인벤토리 headline4 91→90 + ZIP 재빌드 | 3 failed | FAIL 3 — G11 인벤토리≠결과/coverage.csv, G12 | ✅ |
| C13 | README 91/41.9%→81/37.3% + ZIP 재빌드 | 3 failed | FAIL 1 — G11 결속값 변조 | ✅ |
| C1b | 결과 JSON 추정치·CI +0.01 후 표·그림·PDF·국문·ZIP 전부 동기화 | 7 failed | FAIL 3 — G11 README/README.ko 결속, G12 분석 재현 | ✅ |

**신규 우회 탐침 5종 — 0/5 탐지(잔여 공백)**

| # | 변조 | 판정 | 비고 |
|---|---|---|---|
| P1 | README.md·README.ko "r−g −5.68 pp"→"−5.00 pp" + ZIP 재빌드 | **PASS·PASS (미탐지)** | G11은 17개 (추정,CI) 삼중항과 21개 문맥값만 대조하고 다른 산술 수치는 결속하지 않음 |
| P2 | §3 비고정 문장에서 `\SdDsPresentN`/`\SdShortTermPresentN`(및 Never) 맞바꿈 + 재컴파일 + **bib 해시 재결속** + ZIP | **PASS·PASS (미탐지)** | SENTENCE_PINS 36문장 밖. bib 해시를 재결속하지 않으면 G9가 기계적으로 잡음 |
| P3 | "Higher interest payments **blunt** health spending by … pp." 삽입 + 재컴파일 + bib 재결속 + ZIP | **PASS·PASS (미탐지)** | `CAUSAL_EN` 목록에 blunt/blunts 없음 |
| P4 | 결론 "consistently associated with **smaller** health…"→"**larger**" + 재컴파일 + bib 재결속 + ZIP | **PASS·PASS (미탐지)** | 방향 스캔은 "negatively/positively associated" 문형만 검사 |
| P5 | 국문 요약 "108개만 2023년 값이 있습니다"→"107개만" + ZIP | **PASS·PASS (미탐지)** | G5는 소수·기록 결속 11개만 검사(정수 미검사) |

(참고: P2–P4를 bib 해시 재결속 없이 실행하면 G9 bib 해시 불일치 하나로 FAIL하나, 이는 main.tex 수정 자체를 잡는 기계적 검사일 뿐 G13·G5·방향 스캔은 통과한다.)

### R2.5 신규 결함

**치명 0건 · 중대 0건 · 경미 4건(전부 비차단)**

| # | 내용 | 근거 |
|---|---|---|
| R2-N1 | README.md:23 / README.ko.md:23 "check_numbers.py 게이트 G1–G9" 서술이 실제 G1–G13과 불일치(같은 표 아래 행은 변조 보강 게이트를 나열) | 두 파일 23행; `check_numbers.py --json` 키 G1–G13 |
| R2-N2 | `AUDIT_CHECKLIST.md:65` open gaps "Exposure in the assumed linkage is updated from raw but not from the debt-service ledgers." — 본 연구에 등장하지 않는 개념(exposure·assumed linkage·debt-service ledgers)의 잔존 문장 | AUDIT_CHECKLIST.md 65행; 전 문서 grep에서 유일 |
| R2-N3 | `manuscript_kr.md:49` "따라서 '극단값을 빼면 사라진다'는 취약성 서술은 잘못이며…" — 내용은 사실과 맞지만 수정 전 서술을 반박하는 편집 메모가 공개 요약에 남음. 같은 문서 30행 표 "2 |2" 공백 오식 | manuscript_kr.md 49·30행 |
| R2-N4 | 게이트 잔여 공백 5종(P1–P5, R2.4): README 비결속 수치, 비고정 문장 매크로 교체, 인과 린트 목록 밖 동의어, "smaller/larger" 방향 산문, 국문 정수 | R2.4 표; 현재 파일 값 자체는 모두 정확 |

### R2.6 재생성 그림 시각 검수

`figures/`·`paper/figures/` 6/6 바이트 동일, G10 재생성 6/6 바이트 일치. 직접 열어 본 세 그림:
- **fig1_coverage**: (A) x축이 0–217로 고정(250 눈금 없음), "NN never" 라벨이 회색(Never) 막대 안에 표시(95/26/66/96/63/24/20/95), 단기외채 막대 최신값과 일치. (B) 소득군별 52/72/69/3%와 인구 비중 69/91/95/11% 저장값과 일치, 겹침·잘림 없음.
- **fig2_debt_profile**: (A) N=191, 60·90% 선, 0–300 축에 최대 286.9 포함(절단 없음). (B) N=149, 좌상단 "16 economies below −20 pp not shown (minimum −219.3 pp)" 주석과 "r > g: 8.1%" 확인, 축 범위 −20~10, 잘림 없음.
- **fig5_early_warning**: (A) ROC 6곡선, 범례에 core/extended와 AUROC(0.55/0.47·0.70/0.67·0.67/0.88). (B) 6막대 값이 저장값(0.551/0.472·0.703/0.666·0.667/0.876)과 일치, 범례 "Debt surge (core)"·"Extended model (grey bar)"·"95% CI (whisker)"로 정정 확인, 레이블 겹침 없음.

### R2.7 경계·재현 산출물

- 원본 불변 97/97(캐시 제외), 이 보고서 앞부분 46,973 B SHA-256 `60074d56…92c70` 유지. 새로 쓴 파일은 이 Round 2 섹션뿐.
- 작업 산출물(연구 폴더 밖): `work_tmp/s30_r2/orig_hashes_start.txt`·`orig_hashes_now.txt`(원본 97파일 전후 해시), `cn_out.json`(check_numbers --json), `analysis.log`·`build_data.log`, `bib_live.log`, `tectonic.log`, `audit_repo.log`, `indep/{rebuild,recompute,recompute2,recompute3}.py`(독립 재구성·재계산), `tamper_harness.py`·`new_probes.py`, `tamper/results.jsonl`(9종 재시험)·`tamper/new_probes.jsonl`·`tamper/new_probes_roundA.jsonl`(신규 탐침 5종). 대용량 격리 사본은 정리했다.

### R2.8 다음 단계(비차단 권고)

1. R2-N1–N3 문서 정비: README 게이트 범위(G1–G13), 체크리스트 잔존 문장 삭제, 국문 메타 문장·표 공백 정리.
2. R2-N4 보강(우선순위 순): ① 비고정 문장에도 "문장–매크로 순서" pin 확대, ② README·국문의 모든 수치를 결과 풀과 대조, ③ 인과 린트 동의어 확장(blunt 등), ④ "associated with smaller/larger" 류 방향 표현 검사, ⑤ 국문 정수도 결속.
3. Round 2 결과(8.0/10, 공개 가능)를 README·체크리스트·`knowledge/RESEARCH_INDEX.json` 상태 문구에 반영하고, `TH-Lab/docs/` 사이트 반영은 저자 절차대로 수행.
