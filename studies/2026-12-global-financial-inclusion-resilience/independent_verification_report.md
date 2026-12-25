# 제3자 독립 검증 보고서 — Study 31 (2026-12-global-financial-inclusion-resilience)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 작성·공유하지 않음).
**검증일**: 2026-12-25 (KST)
**대상**: `studies/2026-12-global-financial-inclusion-resilience` (Study 31, `S31`; 저자 측 2026-12-25 상태)
**격리 사본**: 저장소 밖 작업 영역(`scratch/s31-audit-work/`)에 저장소와 연구 폴더를 통째로 복사한 사본에서만 모든 재실행·재유도·변조 시험을 수행했다. 비공개 패턴 파일(`.thlab_private_patterns.txt`)과 `.git`은 사본에 두지 않았고 읽지도 않았다. 원본 연구 폴더 파일 111개의 SHA-256을 감사 시작 전후로 대조해 **전부 불변**임을 확인했다(보고서 작성 후 112개 = 원본 111 + 이 보고서 1). `git commit`/`push` 없음, `docs/`·`knowledge/`·`platform/` 수정 없음. 새로 쓴 파일은 이 보고서 하나뿐이며, 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 들어 있어 패키지 ZIP·게이트 상태를 바꾸지 않는다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.5 / 10** |
| 판정 | **공개 가능** (경미 10건 정정 권고 — 특히 국문 요약 소수 2건과 `AUDIT_CHECKLIST.md` 수치 2건) |
| 치명 (C) | **0건** |
| 중대 (M) | **0건** — 보고된 수치·정의·방향에 오류를 만드는 결함 없음 |
| 경미 (m) | **10건** (m1–m10, §8) |
| 데이터 무결성 | **매니페스트 21/21 일치**(SHA-256·바이트, 33,426,492 B). 실시간 재다운로드: Findex CSV·용어집·설문지·Little Data Book·국가 메타데이터 **5/5 바이트 동일**, WDI 15지표 API **15/15 바이트·값 동일**, 지표 정의 16/16 일치. 실패 출처 3건(`FX.SAV/BOR/EMER.TOTL.ZS`) "Invalid value" HTTP 200(102 B) **그대로 재현**, 코드·가공자료·원고 어디에도 미사용. 가공 표 독립 재구성 **셀 불일치 0** |
| 1차 출처(실시간) | **일치** — 21개 파일 전건이 manifest와 1차 출처 양쪽에 맞고, WDI 값 셀 불일치 0 |
| 재실행 재현성 | **일치** — `analysis.py` 재실행 `results/analysis_results.json` **바이트 동일**(SHA-256 `ecc7ce4f0917266e92e223c6223357c962d23c363a6d6acf62bf413f14bd4b29`), `build_data.py`·`build_tables.py`·`make_figures.py` 재실행 **전부 바이트 동일**. Tectonic 재컴파일 PDF는 텍스트 동일(76,402자), `SOURCE_DATE_EPOCH`를 원 빌드 시각으로 주면 PDF·로그·ZIP까지 **바이트 동일** (`88c946c0…`, ZIP `0fd4dfed…`) |
| 독립 재계산 (연구 코드 미사용) | **불일치 0** — 원자료에서 직접 재구성한 데이터로 횡단면 24모형×5사양(HC1), 패널 2원 FE 28모형(CR1), 비선형 10쌍(이차·hinge), 모바일 vs 은행 6결과, 격차 분해 3종(오아사카·성별 2종), 커버리지·격차 6계열 — 대조항목 **2,702개**, 최대 상대차 **5.1e-15** |
| 단위 테스트 | **41 passed** (격리 사본) |
| 수치 감사 | **PASS (0 findings)** — G1–G11 전부 0. 매크로 1,180(정의·주장·사용 3자 일치), 표 14, 그림 6, PDF 21쪽·주 폰트 10.0 pt·8 pt 미만 긴 줄 최소 7.97 pt·표 지배 쪽 3, 국문 소수 352개 풀 소속, 원자료→가공 재유도 14,952+10,680+8,425셀, ZIP 86엔트리 |
| 문헌 검증(live) | **PASS 23/23** (Crossref DOI 17 + World Bank URL 6, cited 23, uncited 0, errors 0). 실시간 재실행 기록이 저장본과 **바이트 동일**(SHA-256 `d6839a41…`) |
| LaTeX | Tectonic 0.17.0 **21쪽, exit 0, Overfull/Underfull·미정의 참조·BibTeX 경고 0**. 재컴파일 PDF 본문 텍스트 원본과 동일. 바이트는 `creationDate`만 달라 기본 재컴파일 시 ZIP 대조 실패 → `SOURCE_DATE_EPOCH` 지정 시 원본과 바이트 동일(m7) |
| 패키지 ZIP | **86개 엔트리**, 정렬, 단일 접두, `testzip()` None, 폴더와 **86/86 바이트 동일**, SHA-256 `0fd4dfed88cf6448d6a76298f1940132d07332d428979d193b9e8d85e63cfffb` |
| 저장소 감사 | `audit_repo.py --skip-tests` → **AUDIT PASS**, 개인정보/경로 스캔 **0건** (text 5,132 / pdf 106 / zip 10,566) |
| 적대적 변조 시험 | 원시(비밀봉) **9/9 탐지(100%)**, 정합(밀봉·재빌드 포함) **13/28 탐지(46.4%)**, 합계 **22/37 (59.5%)**. 미탐지 15종은 §7.3 (게이트 공백 — 수치 오류 아님) |
| 공개 가능 여부 | **공개 가능** — 수치·정의·방향·재현성·출처·패키지가 전 계층에서 독립 재현됐다. 경미 m1–m10 정정과 게이트 공백 보강(§9)을 권고하나 차단 사유는 아니다 |

한 줄 요약: **원자료 21개 파일은 실시간 1차 출처와 바이트·값 단위로 일치했고(실패 3건 그대로 재현·미사용), 가공 표 재구성·독립 재계산 2,702개 대조항목 불일치 0(최대 상대차 5.1e-15)·41개 테스트·수치 감사 0 findings·문헌 live 23/23·21쪽 Tectonic·ZIP 86/86·저장소 감사 PASS가 격리 사본에서 모두 재현됐다. 다만 국문 요약의 신뢰구간 소수 2건(0.294→0.293, 0.600→0.602)과 `AUDIT_CHECKLIST.md` 수치 2건(712×23→×21, 정상 0값 3→4)에 경미한 오기가 있고, 게이트는 정합 변조의 15/28을 놓친다(§7.3).**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 매니페스트 무결성 | 독립 스크립트로 `data/manifest.json` 21개 항목 대조 | **21/21 일치** — SHA-256·바이트, 총 33,426,492 B; 실패탐침 3건 기록, 타임스탬프 없음 |
| 분석 재실행 | `python3 src/analysis.py` | SHA-256 `ecc7ce4f…d4b29`, 재실행 전후 **바이트 동일** |
| 가공 재생성 | `python3 src/build_data.py` | `data/processed/*.csv` 5개 + `data/data_inventory.json` **바이트 동일** |
| 표 생성 | `python3 src/build_tables.py` | `paper/macros.tex`·표 14개·`results/macro_claims.json` **바이트 동일** |
| 단위 테스트 | `python3 -m pytest -q tests` | **41 passed** (약 2 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — G2 21파일 / G3 1,180 매크로·주장·사용 / G4 14표 / G5 산문 소수 1·풀 밖 0 / G6 국문 소수 352 / G7 14,952+10,680+8,425셀 / G8 21쪽·10.0 pt·최소 긴 줄 7.97 pt·표 지배 3·로그 경고 0 / G9 86엔트리 / G10 분석 재실행 동일 / G11 문서 4 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS**, 23/23 matched (DOI 17, URL 6), cited 23, uncited 0; 결과 파일 저장본과 **바이트 동일** |
| LaTeX | `.tools/tectonic --keep-logs main.tex` (연구 `paper/` 폴더) | **21쪽**, exit 0, TeX 경고 0; 본문 텍스트 76,402자 원본과 동일. 기본 재컴파일 PDF 바이트는 `creationDate`만 다름(`b5bcc807…`); `SOURCE_DATE_EPOCH=1798169877`이면 원본 `88c946c0…`과 **바이트 동일**, 이어서 `build_package.py` 실행 시 ZIP도 원본 `0fd4dfed…`과 **바이트 동일** |
| 그림 재생성 | `python3 src/make_figures.py` (격리 사본) | 6개 PNG **바이트 동일** 재생성, `figures/`↔`paper/figures/` 6/6 동일 |
| ZIP | 독립 재개방 + `check_numbers.check_zip()` | **86개 엔트리**, 정렬, 단일 접두 `2026-12-global-financial-inclusion-resilience/`, `testzip()` None, 폴더와 **86/86 바이트 동일**, 캐시·비공개파일 없음 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (격리 사본, 비공개 패턴 파일 없음) | **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, vacuous 0, 논문 상태 0, 그림 0, 상태 문구 0, docs 검증 OK, 개인정보/경로 스캔 **0건** |
| 원본 불변 | 감사 전후 111개 파일 SHA-256 대조 | **동일(111/111)**, `git commit`/`push` 없음 |

**참고(게이트 운용)**: 변조 탐지율은 변조마다 **새 격리 사본**에서 `pytest`와 `check_numbers.py --json`을 순차 실행해 측정했다. "정합(밀봉) 변조"는 변조 뒤 저자 정합 후속 작업(`build_package.py`, 필요 시 `analysis.py`·`build_tables.py`·`make_figures.py`·Tectonic 재컴파일·`bib_verification.json` 입력 해시 갱신·manifest 해시 갱신)까지 마쳐 G9(ZIP)·G10(bib 해시 결속) 같은 바이트 지문을 일부러 해제한 상태를 말한다. "원시(비밀봉) 변조"는 파일만 바꾼 상태다.

---

## 3. 원자료·실시간 1차 출처 검증

### 3.1 매니페스트와 실시간 재조회
- `data/manifest.json` 21개 항목(World Bank Global Findex 2025 파일 4 + WDI 지표 15 + 국가 메타데이터 + 지표 정의) **21/21 SHA-256·바이트 일치**, 총 33,426,492 B. 레코드 수 표기(Findex CSV 8,577행, WDI 지표별 3,990레코드 등)도 원자료와 일치.
- 검증일 직접 호출: Findex CSV(17,643,094 B) `dce89f60…` **바이트 동일**, 설문지 `0986a0c7…`, 용어집 `8eb99754…`, Little Data Book `5441820f…`, 국가 메타데이터 `c9acf393…` **전부 바이트 동일**. WDI 15지표 API(`date=2010:2024`, `per_page=20000`) 재조회 결과 **15/15 응답 바이트가 원자료 JSON과 동일**하고 값 셀 불일치 0, `lastupdated` 2026-12-16 동일. 지표 정의 파일은 16개 지표를 `/indicator/{id}`에서 재조회해 id·name·sourceNote **16/16 일치**.
- 실패 출처 재현: `FX.SAV.TOTL.ZS`·`FX.BOR.TOTL.ZS`·`FX.EMER.TOTL.ZS` 모두 **HTTP 200 + 본문 102 B `[{"message":[{"id":"120","key":"Invalid value",…}]}]`** — manifest·data_inventory 기록과 같다. 이 세 코드는 `src/`·`data/processed/`·`paper/`·결과 JSON 어디에도 변수로 등장하지 않고(문서·탐침 기록에만 존재) **어떤 모형에도 미사용**임을 확인했다.
- Little Data Book 2025의 세계 계좌 보유율 78.7%(2024)·73.8%(2021)·50.6%(2011), 성인 인구 6,042.7백만, "about 145,000 adults in 141 economies" 문구를 원문 PDF에서 확인.
- 2022년 조사 16개 경제(2021 웨이브와 중복 0), 5개 웨이브(2011·2014·2017·2021·2024) 구조 확인.

### 3.2 가공 표의 독립 재구성 (연구 `src/` 미사용)
원자료(Global Findex CSV, country_metadata, WDI 15지표 JSON)에서 문서화된 규칙(실경제 = WB 지역 보유국 ∪ TWN, 웨이브 매핑, ×100, Q1 센티널 0 규칙, [0,100]·양수 경계, WDI 2/5년 지연창 최신값, 로그 파생)을 별도 스크립트로 다시 구현해 `data/processed/`와 대조했다.
- 행 수: 실경제 **162**, 패널 **712**(2011:144·2014:142·2017:146·2021:139·2024:141), 2024 횡단면 **141**, 상세모듈 **98**, 2024 모바일머니 **81**, 그룹행 **1,685**, 커버리지 **162**, 지연행 **2,754** — 전부 일치.
- 패널 셀 **27,768개**(Findex 21필드 + WDI 15 + pop_adult + 로그 2 = 39열 × 712) **불일치 0**; 그룹 5개 변수 **불일치 0**; 지연표 2,754행(최신연도·지연·상태) **불일치 0**; 횡단면 행·키 동일. 지연표·경제 커버리지 파티션까지 재유도 일치.
- **센티널 0(정상 0값) 검증**: 2024년 `save_any_t_d` 결측 + `fin24aP == fin24aN == 0`인 실경제가 **정확히 43개**이고, 그 43개의 `emergency_possible/not_possible`이 가공 패널에서 결측으로 바뀌었으며 그 밖의 경우(98개 상세모듈 보유국)는 `fin24aP+fin24aN=100` 유지. 원자료의 실제 0값은 **4개**다: 모바일머니 0 3개(AFG 2021, PER 2014, TJK 2014) + **AFG 2021 `digital_merchant_payment`=0** — 4개 모두 가공 패널에 보존돼 있다(`analysis.zero_value_cells`는 5개 변수만 세어 3으로 기록; m4 참조). `if not v`류 falsy 0 누락 패턴은 `build_data.py`·`analysis.py`·`stats_utils.py` 어디에도 없음(G5 AST 게이트 0건 + 수동 확인: `_num`은 문자열 `"0"`→0.0, 모든 필터는 `is None` 비교).
- 경계 규칙(Q2·Q3)으로 제거된 레코드 0건(`data_inventory.json` 기록과 일치), 보간·외삽 0건, `extremes` 임계값 dict가 `analysis.py` 상수와 동일.

---

## 4. 독립 재계산 (연구 코드 미사용)

방법: `src/`의 어떤 모듈도 import하지 않고 numpy·scipy만으로 OLS/HC1(`(n/df)(X'X)⁻¹(Σe²xx')(X'X)⁻¹`), 양방향 평균제거(교대투영 독립 구현), 국가 군집 CR1(`G/(G−1)·(n−1)/(n−k_eff)`, `k_eff=k+흡수 FE`), 표준화(ddof=1), 이차항·중앙값 hinge(델타법 CI), 오아사카–블라인더, 성별 격차 분해를 처음부터 구현해 `results/analysis_results.json`과 대조했다. 대조 스크립트는 `scratch/s31-audit-work/audit_rebuild.py`·`audit_recompute.py`에 있다.

| 블록 | 규모 | 대조 결과 |
|---|---|---|
| 횡단면 연관(HC1) | 24쌍 × {단변량, 소득, 조정, 확장, 빈곤+지니} + 극단값 제외 = **1,416 대조항목**(n·df·r2·estimate·se·t·p·CI·raw·excl) | **불일치 0**, 최대 상대차 **5.06e-16** |
| 패널 2원 FE(CR1) | 28모형 × {main, bivariate, balanced, excl_extreme, n_countries·excl 수} = **504 대조항목** | **불일치 0**, 최대 상대차 **1.50e-15** |
| 비선형(이차·hinge) | 10쌍 × {b1·b2·전환점·SE·CI·p, knot·below·change·above·CI, r2, n} = **360 대조항목** | **불일치 0**, 최대 상대차 **2.47e-15** |
| 모바일 vs 은행 | 6결과 × {mobile·bank·difference의 estimate·se·p·CI, n} = **96 대조항목**; 6개 결과 표본이 **완전히 같은 76개국**임을 확인 | **불일치 0**, 최대 상대차 **2.78e-16** |
| 격차 분해 | 오아사카(고소득−저소득) + 성별 계좌/비상금 × {main, simple} = **101 대조항목**(gap·explained·SE·CI·unexplained·share·구성요소) | **불일치 0**, 최대 상대차 **4.96e-15** |
| 커버리지·격차 | 계좌 보유·소득군/지역 분해·웨이브·상세모듈·Findex/WDI 지연·모바일만·국가 내 격차 6차원 = **225 대조항목** | **불일치 0** |

핵심 수치 대조(모두 일치): 계좌 가중 78.02%(1dp 78.0), 국가 평균 70.57(70.6), 계좌 없는 성인 1,269.01백만, 미보유국 21·지연>2 20(12.3%)·2024 커버리지 141/162(87.0%)·성인 인구 96.8%, 상세모듈 98/141·고소득 6/48(12.5%)·저소득 16/16·중하위 40/40·모바일머니 결측 60; 횡단면 모바일머니→저축 0.670·공식저축 0.777, 디지털계좌 0.717·0.803, 상인결제→비상금 여유 0.303 [0.101, 0.505], 모바일 −0.028·디지털 0.113; 패널 디지털결제→비상금 가능 0.214 [0.050, 0.378]·SD당 6.05·저축 0.371, 모바일→저축 0.355·공식저축 0.471; 비선형 공식차입~디지털계좌 b2=0.00401(p<0.001)·전환점 10.8·절점 47.5·변화 0.3161(p=0.002)·위 0.4575; 모바일−은행 차이 저축 0.502(p<0.001)·공식저축 0.326(p=0.004)·공식차입 −0.067(p=0.667); 고소득−저소득 격차 46.11, 설명 45.86(99.5%)·GDP 43.96(95.3%); 성별 계좌 6.24·비상금 8.14, 설명률 33.7%/62.6%·56.4%/37.9%; 국가 내 계좌 격차 교육 18.44·노동 15.21·소득 11.62·연령 9.12·도농 6.62·성별 6.24.
- 구현 세부 확인: HC1은 `n/(n−k)` 배율, CR1은 `G/(G−1)·(n−1)/(n−k_eff)`(흡수 FE = 국가수+웨이브수−1), 패널 `r2_within`은 양방향 평균제거 후 TSS 기준, hinge "위" 기울기 = b1+b2 델타법 CI, 전환점 SE는 그래디언트법 — 모두 연구 구현과 정의가 같다.
- 판정: **분석 계층의 수치·정의·방향은 전부 재현된다. 불일치 0.**

---

## 5. 인쇄 원고·국문 해설·표 감사

### 5.1 확인된 정합 (문제 없음)
- **매크로 체계**: `paper/macros.tex` 1,180개 전부가 `main.tex`/표에서 사용되고 `results/macro_claims.json` 경로·형식(decimals/scale/plus)과 일치. 독립 스크립트로 경로→값을 다시 계산해 **불일치 0**. `macro_claims.json`의 횡단면 280개·패널 200개 매크로는 이름 계열(결과×예측변수)과 경로의 모형 인덱스가 **480/480 일치**.
- **표 14개**: 모두 `\input`·참조되며 표 셀 수치는 예외 없이 매크로다. 행-매크로 계열 대조: `tab_cs_main` **24/24**, `tab_panel_fe` **28/28**, `tab_nonlinear` **10/10**, `tab_mobile_vs_bank` **6/6** 행이 표 라벨과 같은 결과·예측변수 매크로만 사용.
- **인과·방향 표현**: 전편이 association/conditional association 중심이며 "Every estimate is observational; no causal effect is identified", "Associations only; no causal effect is identified.", "Not a causal decomposition." 등이 반복. EN/KR 인과 린트 0건, 수동 스캔에서도 인과 주장 없음. 방향어도 저장 부호와 일치(예: "stronger … than a bank account" ↔ 차이 +0.502; "flat at low … steepens above roughly half" ↔ hinge 아래 0.1414·위 0.4575; "not distinguishable from zero" ↔ 모바일 −0.028 CI가 0 포함).
- **초록·본문 핵심 수치**: 78.0%·1,269.0백만·141/162(87.0%)·96.8%·98/141·6/48(12.5%)·16/16·40/40·60결측·56.1%·21.5%·6.24/11.62/18.44·0.670/0.777/0.717/0.803·0.303 [0.101, 0.505]·−0.028/0.113·0.214 [0.050, 0.378]·6.05·0.371·0.355/0.471·0.0040(p<0.001)·0.3161(p=0.002)·47.5%·0.4575·76개국·0.502(p<0.001)·0.326(p=0.004)·−0.067(p=0.667)·46.11/43.96(95.3%)/45.86(99.5%)·6.24/8.14·33.7%/62.6%·56.4%/37.9% — 전부 결과 JSON과 일치.
- **국문 요약**: 283개 고유 소수 토큰이 결과 풀 소속, 인과 린트 0, 방향어·단위 대체로 일치. 52개 신뢰구간 쌍 중 50개가 결과의 CI 쌍과 정확히 일치(나머지 2개는 m1·m2). 5.x 소절의 세부 수치(패널·비선형·모바일vs은행·분해)도 매크로 값과 일치.
- **표본 수·단위 서술**: "141 economies"/"162 real economies"/"98"/"81"/"21 of 162" 등 한계 절 수치 일치, 2022년 조사 16개국·5웨이브·24쌍·28쌍·10쌍·76개국 표본 수 일치. WDI 15지표 "3,990 records each" 일치, 33.4MB·21파일 일치, "about 145,000 adults in 141 economies" 원문 확인.
- **영문 산문의 소수 리터럴은 "$3.00 a day" 하나뿐**(매크로 밖) — G5 통과.

### 5.2 발견된 불일치 (상세는 §8)
- **m1**: 국문 요약 §5.3 "'공식 저축': … 디지털 결제 +0.408(0.294~0.523)" — 패널 디지털결제 공식저축 CI 하한 저장값 `SfPFormalSaveDigPayMainLo` = **0.293**(0.2933)인데 0.294로 적음.
- **m2**: 국문 요약 §5.5 "'지난해 차입함': 모바일 0.381 vs 은행 0.084, 차이 0.297(-0.007~0.600, p=0.055)" — 저장값 `SfMbBorrowedDiffHi` = **0.602**(0.6018)인데 0.600으로 적음. G6 소수 풀이 다른 결과의 "0.600"을 포함해 미탐지.
- **m3**: `AUDIT_CHECKLIST.md` "Findex panel cells (712 × 23 fields)" — G7이 실제 재유도하는 Findex 필드는 **21개**(712×21=14,952; `G7_info.findex_cells_checked`).
- **m4**: `AUDIT_CHECKLIST.md` "legitimate zero cells kept 3 (AFG 2021, PER 2014, TJK 2014)" — 정상 0은 **4개**(+AFG 2021 `digital_merchant_payment`=0, 가공 패널에 보존). 원고 본문은 "three genuine zero mobile-money cells"로 정확.
- **m5**: 초록·도입·결론 "between one-third and three-fifths of the gap" — 최대값 **62.6%**가 3/5(60%)를 넘는다.
- **m6**: 결론 "every number in the paper is bound to a stored result" — `main.tex` 산문에 매크로 밖 정수 리터럴이 다수(16·43·76·28·141·162·98·81·21·42·48 등) 있다. AUDIT_CHECKLIST §6의 단서("일부 산문 수는 개별 매크로 결속 아님")와도 어긋난다.
- **m10**: 국문 요약의 성별 격차 문장이 6.24%(covariates-only 표본, 141개국) 기준 격차를 머리말에 쓰고 33.7%는 같은 나라 통제 표본(138개국, 격차 6.32, 13개국 탈락) 기준이다 — 33.7%를 6.24로 나누면 34.1%가 되어 미세하게 안 맞는다. 영문 원고는 `\SfGenAccMainGap`=6.32를 써서 정확하다.
- m7–m9(SOURCE_DATE_EPOCH·죽은 코드·G11 토큰 존재 검사)는 §8 표 참조.

---

## 6. 그림 6개 점검 (직접 열람 + 재생성 검증)

모든 그림은 `make_figures.py` 재실행으로 **바이트 동일** 재생성됐고(6/6), 모든 좌표가 결과 JSON 필드에서 파생된다(하드코딩 좌표 없음). 육안 점검 결과 축·범례·라벨·잘림 모두 정상.

| 그림 | 점검 결과 |
|---|---|
| fig1_coverage | (a) 소득군별 최신 웨이브 누적 막대가 `latest_year_by_income`와 일치(고소득 2024=48 등), 6색 범례 2행. (b) 상세모듈 비율 6/48·36/37·40/40·16/16 라벨과 막대(고소득 빨강)가 `module_2024.by_income`과 일치. (c) stale+never %: 2.5·4.9·1.2·49.4·49.4 저장값과 일치. 축 라벨·눈금 잘림 없음 |
| fig2_gaps | (a) 그룹 13개 평균(계좌·비상금 여유) 막대가 `gaps.group_levels`와 일치. (b) 6개 차원 × 3변수(계좌·비상금·모바일머니) 격차가 `within_country_gaps`와 일치(교육 18.44·20.50·24.27; 연령 −0.61의 미세 음수 막대 포함). 0 기준선 표시, 범례 겹침 없음 |
| fig3_associations | 6결과 × 4예측변수 조정 표준화 계수·95% CI가 `cross_section.models[].adjusted.std`와 일치(저축 모바일 0.670, 상인결제 비상금 0.303 등). 0선·범례·축 라벨 정상, 잘림 없음 |
| fig4_nonlinear | (a) 비상금 여유~디지털계좌(U자, 전환점 39.1%), (b) 공식차입~디지털계좌(볼록, 전환점 10.8%) — 분위평균 점 4개와 이차·hinge 곡선(절점 점선 47.5%)이 `nonlinear.pairs`의 grid·quartile_means와 일치. y축 여유 확보, 범례 3항목 하단 배치 정상 |
| fig5_mobile_vs_bank | (a) 6결과 × 모바일·은행 결합모형 계수·CI가 `mobile_vs_bank.models`와 일치, 제목 "same 76 economies"도 6모형 n=76과 일치. (b) 소득군별 모바일만 프록시 국가평균(24.5·11.6·3.9)·가중평균(20.7·5.4·1.0·0.1)이 `mobile_only_proxy`와 일치. 라벨 겹침 없음 |
| fig6_decomposition | (a) 지역별 계좌 미보유 성인(m)과 괄호 비중(304.2m 24.0% … 8.8m 0.7%)이 `by_region`과 일치. (b) 성별 격차 분해(같은 나라 통제) 스택과 총격차 외곽선(계좌 6.32, 비상금 8.14)이 `decomposition.gender_*.main`와 일치(인터넷·휴대폰·계좌·미설명). 범례 4항목 2행, 축 잘림 없음 |

---

## 7. 적대적 변조 탐지 시험 (격리 사본, 변조마다 새 사본)

각 변조마다 새 사본을 만들어 변조 → `pytest -q tests`와 `check_numbers.py --json`을 실행했다.

### 7.1 원시(비밀봉) 변조 — 탐지 9/9 (100%)

| # | 변조 | pytest | check_numbers | 탐지 |
|---|---|---|---|---|
| A1 | 매크로 정의만 수정(`SfAccPopW` 78.0→79.0) | 1 failed | FAIL (G3 매크로≠주장, G9 ZIP) | ✅ |
| A2 | 주장 값만 수정(`macro_claims.json` `SfAccPopW`→79.0) | 3 failed | FAIL (G3 stale, G8 PDF, G9) | ✅ |
| A3 | 결과 JSON 1값 수정(`pop_weighted` 78.02→79.0) | 41 passed | FAIL (G3 stale, G9, G10 재실행 불일치) | ✅ |
| A4 | 결과+주장+매크로 **정합** 수정 | 3 failed | FAIL (G8 PDF, G9, G10) | ✅ |
| A5 | 가공 `cross_section.csv` KOR `account` +1.0 | 1 failed | FAIL (G9, G10) | ✅ |
| A6 | 원자료 WDI JSON 1값 수정(USA 2023 +10) | 41 passed | FAIL (G2 해시·바이트, G9) | ✅ |
| B2-R | 국문 요약 방향어 반전(비밀봉) | — | FAIL (**G9 ZIP만**) | ✅(간접) |
| D1-R | 매크로 경로 동값 교체(비밀봉) | — | FAIL (**G9만**) | ✅(간접) |
| C1-R | `main.tex` 표본 수 76→86(비밀봉) | — | FAIL (G9, G10 bib 해시) | ✅(간접) |

비밀봉 상태에서는 모든 변조가 ZIP 스냅샷 대조(G9)로 잡힌다. 실질 탐지(지문이 아닌 의미 게이트)는 아래 7.2에서 따로 측정한다.

### 7.2 정합(밀봉) 변조 — 탐지 13/28 (46.4%)

| # | 변조 (정합 후속 작업 포함) | pytest | check_numbers | 탐지 |
|---|---|---|---|---|
| A4-S | 결과+주장+매크로 정합 수정 + 표·PDF 재컴파일·ZIP | 3 failed | FAIL (G10 분석 재실행 불일치) | ✅ |
| A5-S | `cross_section.csv` 1셀 + ZIP 재빌드 | 1 failed | FAIL (G10만 — G7은 미탐지) | ✅ |
| A6-S | 원자료 1값 + manifest 해시 갱신 + ZIP (**패널에 안 쓰이는 셀**) | 41 passed | **PASS** | ❌ 미탐지 |
| A6b-S | 원자료 1값(실제 병합에 쓰이는 셀) + manifest 갱신 + ZIP | 41 passed | FAIL (G7 재유도) | ✅ |
| B1 | 영문 방향어 반전("stronger"→"weaker") + 재컴파일·ZIP | 2 failed | FAIL (G5 필수 문구) | ✅ |
| B2 | 국문 방향어 반전("더 강하게"→"더 약하게") + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| B3 | 영문 인과 과장("Mobile money raises saving any money…") + 재컴파일·ZIP | 41 passed | FAIL (G5 인과 린트) | ✅ |
| B4 | 영문 인과 과장(린트 목록 밖: "has a causal effect on household saving") + 재컴파일·ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| B5 | 국문 인과 과장("가계 지출을 높인다") + ZIP | 41 passed | FAIL (G6 인과 린트) | ✅ |
| B6 | 국문 인과 과장("가계 저축을 높인다" — 결과 명사 목록 밖) + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| C1 | `main.tex` "same 76 economies"→86 + 재컴파일·ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| C2 | README "same 76 economies"→86 + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| C3 | 국문 "같은 76개 나라"→86 + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| D1 | 매크로 경로 동값 교체(`SfEconN`↔`SfWdiFaccN`, 둘 다 162) + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| D2 | 매크로 사용 동값 교체(`\SfAccHighPopW`↔`\SfDescDMerchantMax`, 둘 다 94.9) + 재컴파일·ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| D3 | 표 행 페이로드 교체(비고정 행: "Emergency easy & Bank account" ↔ "…Digital merchant payment") + 재컴파일·ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| D4 | 표 행 페이로드 교체(고정 행: "Saved any & Mobile money" ↔ "…Digital account") + 재컴파일·ZIP | 1 failed | PASS | ✅(pytest만) |
| E1 | 그림 교체(fig1←fig2 양쪽 폴더) + ZIP | 41 passed | FAIL (G10 그림 재생성 불일치) | ✅ |
| E2 | README 핵심 수치 1269.0→1296.0(전 출현) + ZIP | 1 failed | FAIL (G11 토큰, pytest) | ✅ |
| E3 | README 비핵심 수치 "42 of 48"→"24 of 48" + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| E4 | 국문 소수 동값 교체("비상금 여유 8.14"→"6.24", 풀 소속) + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| E4b | 국문 핵심 수치 1269.0→1296.0 + ZIP | 1 failed | FAIL (G6·G7 소수 풀, G11) | ✅ |
| E5 | `AUDIT_CHECKLIST.md` "21 files"→"31 files" + ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| F1 | 국문 상단 결과 SHA 토큰 1글자 변경 + ZIP | 41 passed | FAIL (G1 인덱스 결속) | ✅ |
| F2 | 표 필수 캐비앳 문구 삭제 + ZIP | 2 failed | FAIL (G4 필수 문구) | ✅ |
| F3 | `main.tex` 산문 리터럴 "43 economies"→"34" + 재컴파일·ZIP | 41 passed | **PASS** | ❌ 미탐지 |
| G1 | `cross_section.csv` IND +5 + analysis·tables·PDF·ZIP 전 재생성 | 41 passed | FAIL (G6 국문 소수 풀·G10 그림 — 국문·그림 미동기화 덕) | ✅(간접) |
| G1b | `cross_section.csv` BLZ +1 + **analysis·figures·tables·PDF·ZIP 전부 재동기화** | 41 passed | **PASS (0 findings)** | ❌ 미탐지 |

합계: 원시 9/9 + 정합 13/28 = **22/37 (59.5%)**. 정합(밀봉) 변조만 보면 13/28(46.4%).

### 7.3 미탐지 15종의 원인 (잔여 위험)

1. **`cross_section.csv`가 G7 독립 재유도 대상이 아니다 (G1b, A5-S의 G7 침묵)**: G7은 `panel.csv`·`group_gaps.csv`·`economy_coverage.csv`·`coverage_lag.csv`를 원자료에서 다시 유도하지만 `cross_section.csv`(2024 횡단면 141행)는 검사하지 않는다(횡단면은 `panel.csv`의 2024 부분집합임에도). G1b처럼 변조 후 analysis→figures→tables→PDF→ZIP을 전부 재동기화하면 `check_numbers` PASS(0 findings)·pytest 41 passed로 완전히 통과했다(횡단면 가중 계좌 78.01559로 미세 변동, `SfMoMean` 7.1→7.2로 바뀐 매크로·PDF도 생성). A5-S가 걸린 것은 G10의 "analysis 재실행 결과 달라짐"이었고 G7이 아니다.
2. **문장–매크로 의미 결속 부재 (D1·D2·D3)**: G3는 매크로 정의=주장=결과 경로의 **값** 일치와 사용 집합만 본다. 같은 값(162, 94.9 등)을 내는 다른 경로로 바꿔치기하거나(D1·D2), 사용 집합을 유지한 채 표 두 행의 매크로 셀을 맞바꿔도(D3) 통과한다. 패밀리 라우팅(G10)은 `SfX` 횡단면 계열만 확인한다. 고정 행 pin이 있는 D4만 pytest가 잡았다.
3. **방향어·인과 어휘의 의미 pin 공백 (B2·B4·B6)**: 영문은 필수 문구(`REQUIRED_PROSE_PHRASES`)로 일부 방향만 pin했고(B1은 탐지), 국문 요약에는 방향어-부호 일치 검사가 없다(B2 통과). 인과 린트는 영어 동사 목록(`CAUSAL_EN`)과 한국어 결과 명사 목록(`OUTCOME_KR`: 지출·부채·재정·수입·성장·물가·위기·적자·교육·보건·의료·세수·투자)에만 의존해, "has a causal effect on"(B4)이나 이 연구의 실제 결과 명사 "저축"(B6)은 목록 밖이라 통과한다.
4. **산문 정수 미결속 (C1·C2·C3·F3)**: 소수만 풀 검사(G5·G6) 대상이고, 정수 리터럴은 어느 게이트에도 결속되지 않는다. "76 economies"(본문 3회·README·국문), "43 economies"(본문 2회), "16 economies surveyed in 2022", "28 outcome–predictor pairs" 등이 포함된다. 매크로 밖 정수 한 곳을 바꾸고 재컴파일하면 G8(주장 값 PDF 존재)도 통과한다.
5. **문서 수치 결속 공백 (E3·E4·E5)**: README/README.ko·`AUDIT_CHECKLIST.md`의 수치는 G11의 헤드라인 토큰 존재 검사와 국문 소수 풀(G6)만 거친다. 풀에 우연히 있는 다른 수(0.600, 6.24 등)나 비핵심 정수(42→24, 21→31)는 통과한다. G11도 토큰 "존재"만 보므로 README에 두 번 나오는 1269.0 중 한 곳만 바꾸면 통과한다(관측).
6. **패널에 안 쓰이는 원자료 셀 (A6-S)**: 원자료 1값을 바꾸고 manifest 해시·바이트까지 갱신하면 G2는 통과하고, G7은 "병합에 실제로 쓰이는 셀"만 대조하므로 미사용 셀 변경은 잡히지 않는다(결과 영향 없음, 위험은 낮음).

### 7.4 적대적 시험의 함의
- 비밀봉 변조는 전부 탐지되나 대부분 ZIP 스냅샷(G9)·bib 해시(G10)·manifest(G2) 같은 **바이트 지문** 덕분이다.
- 정합 변조 중 수치 파이프라인·결과·매크로 정의·필수 문구·그림 재생성·상태 해시를 건드리는 유형은 잡힌다.
- 남는 구멍은 **`cross_section.csv` 재유도**, **문장/표 행–매크로 의미 pin**, **국문 방향어·한영 인과 린트 어휘**, **산문 정수·문서 수치 결속**이다(§9 권고).

---

## 8. 결함 목록

### 치명 (C) — 0건

### 중대 (M) — 0건

보고된 수치·정의·방향·재현성을 훼손하는 결함은 발견되지 않았다. 적대적 변조 시험에서 나온 게이트 공백은 §7.3의 잔여 위험으로 기록하고 §9에서 보강을 권고한다(현재 수치·결론의 정확성에는 영향 없음).

### 경미 (m) — 10건

| # | 내용 | 근거 |
|---|---|---|
| m1 | 국문 요약 §5.3 "디지털 결제 +0.408(0.294~0.523)" — 패널 공식저축 CI 하한 저장값은 **0.293**(`SfPFormalSaveDigPayMainLo`=0.2933). 0.294는 풀의 다른 값 덕에 G6 미탐지 | `manuscript_kr.md` §5.3; `results/analysis_results.json` `panel_fe.models[17].main.ci_low` |
| m2 | 국문 요약 §5.5 "차이 0.297(-0.007~0.600, p=0.055)" — 저장값 상한은 **0.602**(`SfMbBorrowedDiffHi`=0.6018) | `manuscript_kr.md` §5.5; `mobile_vs_bank.models[4].difference_mobile_minus_bank.ci_high` |
| m3 | `AUDIT_CHECKLIST.md` "Findex panel cells (712 × 23 fields)" — G7이 재유도하는 Findex 필드는 **21개**(712×21=14,952) | `AUDIT_CHECKLIST.md` §2 G7; `check_numbers.py` `G7_info.findex_cells_checked`=14,952 |
| m4 | `AUDIT_CHECKLIST.md` "legitimate zero cells kept 3 (AFG 2021, PER 2014, TJK 2014)" — 정상 0은 **4개**(+AFG 2021 `digital_merchant_payment`=0, 보존됨). 원고 본문은 "three genuine zero mobile-money cells"로 정확 | `AUDIT_CHECKLIST.md` §1; `data/processed/panel.csv`; `paper/main.tex:253` |
| m5 | 초록·도입·결론 "between one-third and three-fifths of the gap" — 최대 62.6%가 3/5(60%)를 초과 | `paper/main.tex`; `SfGenAccSimpleShare`=62.6 |
| m6 | 결론 "every number in the paper is bound to a stored result" 과장 — `main.tex` 산문에 매크로 밖 정수 리터럴 다수(16·43·76·28·141·162·98·81·21·42·48). AUDIT §6 단서와도 불일치 | `paper/main.tex` 결론; `AUDIT_CHECKLIST.md` §6 |
| m7 | Tectonic 재컴파일은 `creationDate` 때문에 비바이트동일(`b5bcc807…` vs 기록 `88c946c0…`). `SOURCE_DATE_EPOCH` 미지정 시 ZIP 대조(G9) 실패. `SOURCE_DATE_EPOCH=1798169877`로 PDF·log·blg·ZIP까지 바이트 동일 재현 — 문서에 안내 없음 | `paper/main.pdf`; `src/check_numbers.py` G9; `paper/main.log` |
| m8 | 죽은 코드: `src/analysis.py`의 `panel_waves_for()`(281행)와 `wsd_x`(308행) 미사용 | `src/analysis.py` |
| m9 | G11 문서 토큰 검사가 "존재 여부"만 봄 — README의 1269.0 두 출현 중 한 곳만 바꾸면 통과(관측). README·AUDIT 비핵심 수치는 어떤 게이트와도 결속되지 않음(E3·E5) | `check_numbers.py` `check_docs_binding`; §7.2 |
| m10 | 국문 요약 성별 격차 문장이 머리말 격차 6.24(141개국 표본)와 설명률 33.7%(138개국 표본, 격차 6.32)를 섞어 씀 — 2.13/6.24=34.1%로 미세 불일치. 영문은 6.32 기준으로 정확 | `manuscript_kr.md` §5.6; `decomposition.gender_account.main.gap`=6.3166 |

---

## 9. 권고·다음 단계

1. **국문 요약 오기 정정(m1·m2·m10)**: 0.294→0.293, 0.600→0.602, 성별 격차 문장에 "같은 나라 통제 표본 138개국, 격차 6.32" 기준임을 명시(또는 33.7% 대신 2.13/6.24 문맥 정리). 수정 후 `manuscript_kr.md` 상단 SHA·토큰은 그대로이므로 ZIP 재빌드만.
2. **AUDIT_CHECKLIST 정정(m3·m4)**: "712 × 23" → "712 × 21", "zero cells kept 3" → "4 (3 mobile-money + AFG 2021 digital merchant payment)".
3. **문구 정정(m5·m6)**: "three-fifths"를 "nearly two-thirds"(62.6%)로 바꾸거나 "roughly three-fifths to two-thirds"로; 결론의 "every number … bound"를 "every reported estimate and headline token is bound; a few prose integers (e.g. sample counts) are narrative"로 정확히.
4. **재현 안내 보강(m7)**: README 재현 절에 `SOURCE_DATE_EPOCH`(원 빌드 시각) 지정을 추가하거나, PDF를 재컴파일할 때 G9 ZIP 재빌드를 함께 안내. 죽은 코드 정리(m8, 선택).
5. **게이트 강화 — G7에 `cross_section.csv` 재유도 추가(§7.3-1)**: `panel.csv`의 2024 웨이브 부분집합과 `cross_section.csv`를 셀 단위로 대조(또는 원자료에서 직접 재구성). G1b 유형(정합 재봉) 차단.
6. **게이트 강화 — 문장·표 행–매크로 의미 pin(§7.3-2)**: 표 행별 매크로 계열 검사(`tab_cs_main`·`tab_panel_fe`·`tab_nonlinear`·`tab_mobile_vs_bank` 전 행, 고정 행뿐 아니라), 동값 경로 치환 탐지(주장 경로의 의미 라벨을 이름과 대조), 주요 문장의 매크로 순서 pin.
7. **게이트 강화 — 방향어·인과 린트(§7.3-3)**: 국문 요약에 방향어–부호 pin 추가("더 강하게/약하게", "볼록/오목", "높다/낮다"); `CAUSAL_EN`에 "has a causal effect", "fuels", "drives up" 등 구문 보강; `OUTCOME_KR`에 "저축·비상금·차입·계좌" 등 이 연구의 결과 명사 추가.
8. **게이트 강화 — 산문·문서 정수 결속(§7.3-4,5)**: 정수 리터럴도 결과 풀(정수 포함)로 검사하거나 매크로화(76·43·28 등); README/README.ko·AUDIT 핵심 수치를 결과 JSON과 대조; G11 토큰 검사에 "전 출현 일치" 또는 값 주변 문맥 pin 추가.
9. **후속 상태 갱신**: 이 보고서를 받은 작성자 측이 README.md·README.ko.md·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`의 "Third-party independent verification: **not run**" 문구를 이 보고서(2026-12-25, 8.5/10, 공개 가능)로 갱신하고, `knowledge/RESEARCH_INDEX.json`의 S31 항목에 검증 상태와 보고서 경로를 반영할 것. 수정 후 `build_package`→`pytest`→`check_numbers --json`→`audit_repo --skip-tests` 재실행을 권고한다.

---

## 10. 부록 — 검증 산출물·재현

- 원본 불변: 감사 시작 전 기록 `scratch/s31-audit-work/baseline_sha256.txt`(111파일), 종료 후 `sha256sum -c` **111/111 OK**(보고서 추가 후 112파일).
- 격리 사본: `scratch/s31-audit-work/repo/`(저장소 전체 사본, `.git`·비공개 패턴 파일 제외), `pristine-base/`(연구 폴더 원본 사본), `tamper_runs/`(변조 37건 사본), `pdf_det/`(Tectonic·build_data·build_tables 재현 시험).
- 독립 스크립트: `scratch/s31-audit-work/audit_rebuild.py`(원자료→가공 재구성), `audit_recompute.py`(독립 재계산), `live_wdi_check.py`(WDI live 재조회), `tamper_runner.py`(변조 시험).
- 기록: `check_numbers_copy.json`(격리 check_numbers 출력), `live_wdi_result.json`(WDI live 대조), `tamper_results.json`(변조 37건 결과), `audit_repo_copy.txt`(저장소 감사), `integrity_check.txt`(원본 해시 대조).
- 해시 요약: `results/analysis_results.json` `ecc7ce4f…`(재실행 동일), `paper/main.pdf` `88c946c0…`(`SOURCE_DATE_EPOCH` 재현), `paper/main.tex` `7e1e297d…`, `paper/refs.bib` `be82360b…`, `paper/macros.tex` `112ef2de…`, `global_financial_inclusion_package.zip` `0fd4dfed…`, `results/bib_verification.json` `d6839a41…`.
