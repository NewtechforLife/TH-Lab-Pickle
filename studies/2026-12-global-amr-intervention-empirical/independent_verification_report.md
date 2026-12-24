# 제3자 적대적 독립 검증 보고서 — Study 28 (2026-12-global-amr-intervention-empirical)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 공유하지 않음).
**검증일**: 2026-12-24 (KST)
**대상**: `studies/2026-12-global-amr-intervention-empirical` (Study 28, `S28`; 저자 측 2026-12-24 상태)
**격리 사본**: 저장소 밖 임시 폴더에 **비공개 패턴 파일 없이** 통째로 복사한 사본(연구 폴더 + `knowledge/`·`platform/`·`docs/`의 전체 사본, `__pycache__`·`.pytest_cache`·`.git` 제외)에서만 모든 재실행·재유도·변조 시험을 수행했다. 원본 연구 파일 87개(캐시 제외)의 SHA-256을 감사 전후로 대조해 **전부 불변**임을 확인했고, 저장소 전체 파일(5,492개) 해시도 동일했다. `git commit`/`push`는 하지 않았고 `docs/`·`knowledge/`·`platform/` 원본도 수정하지 않았다. 새로 쓴 파일은 이 보고서 하나뿐이며, 이 보고서는 패키지 ZIP에서 설계상 제외(`build_package.py`의 `EXCLUDE_NAME`)되므로 ZIP·게이트 상태를 바꾸지 않는다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **7.0 / 10** |
| 판정 | **조건부 보류** — 중대 4건(M1–M4)을 수정하고 표·그림·PDF·ZIP을 재빌드한 뒤 `pytest`·`check_numbers.py`를 다시 통과시킬 것 (수정 후 Round 2 독립 재감사 권고) |
| 치명 (C) | **0건** |
| 중대 (M) | **4건** (M1 한국어 요약의 스플라인 시나리오 4개 추정치(12개 숫자)가 저장 결과와 불일치, M2 MRSA 민감도 문단의 유의성·방향 오서술, M3 그림 3 y축 절단으로 관측점 대부분 미표시, M4 결측 지시변수 모형의 부호 회복 주장이 MRSA에서 거짓) |
| 경미 (m) | **14건** (m1–m14) |
| 데이터 무결성 | **이상 없음** — `data/manifest.json` 26개 파일 SHA-256·바이트 100% 일치(총 17,301,197 B, HTTP 200), 원자료 실시간 재호출 대조 일치, 가공 CSV 독립 재구성 셀 불일치 0, 합성·보간 없음 |
| 1차 출처(실시간) | **일치** — WHO GHO 4개 지표 전건(617/614/600/2,400행) 값 집합 완전 일치, World Bank WDI 9개 지표×6개국×25년=1,350셀 0 불일치, OWID CSV 5개+메타데이터 5개 **바이트 동일**; 차단 2건(HTTP 403) 재현, IHME 국별 자료는 어떤 회귀에도 미사용 |
| 재실행 재현성 | **일치** — `analysis.py` 재실행 결과 SHA-256 `e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1` (원본·과제 기대값과 동일), `check_numbers.py` 재생성 불일치 0 |
| 독립 재계산 (연구 코드 미사용) | **불일치 0** — 수치 잎 8,425개(문자열 포함 노드 10,864개) 전수 대조, 최대 반올림 오차 내 일치 |
| 단위 테스트 | **64 passed** (격리 사본) |
| 수치 감사 | **PASS (0 mismatches)** — 매크로 521, 표 12, 그림 5, PDF 본문·쪽수 18·폰트, 산문 숫자, 인용·표·그림 커버리지, ZIP 동일성, G1–G4 발견 0 |
| 문헌 검증(live) | **PASS 20/20** (DOI 20, 협력저자 2건 Europe PMC 대조), 20 cited, 0 errors; 재실행 기록 SHA-256 원본과 바이트 동일(`a85ade16…6c19`), checked 날짜 필드 없음 |
| LaTeX | Tectonic 컴파일 **18쪽, 경고 0**; 재컴파일 PDF 텍스트가 원본과 **완전 동일**(56,621자, `??`·`(?)`·`[?]` 0); 폰트 분포 동일(주 폰트 10.0 pt, 최소 라인 8.0 pt, 9 pt 미만 지배 쪽 0) |
| 패키지 ZIP | **83개 엔트리**, 정렬·단일 접두, `testzip()` None, 폴더 파일과 **83/83 바이트 동일**, 캐시·보고서·로그 없음 |
| 저장소 감사 | `audit_repo.py --skip-tests` (전체 격리 사본, 비공개 패턴 파일 없음) **AUDIT PASS**, 오류 0·경고 0 (개인정보 스캔 text 4,888 / pdf 98 / zip 엔트리 10,017 → 0건) |
| 적대적 변조 시험 | 20종 주입: 원시 변조 **9/9 탐지**, 정합 변조 **8/11 탐지(72.7%)**, 합계 **17/20 (85.0%)**. 미탐지 3종은 §7 참조 |
| 공개 가능 여부 | **조건부 보류** — M1–M4 수정 + m1–m4·m7·m12 등 표기 수정 + 재빌드·재검증 후 공개 가능. 데이터·재현성·수치 체계 자체는 공개 가능한 수준 |

한 줄 요약: **원자료(26개 파일)는 공개 1차 출처와 실시간 대조로 일치했고, 가공 표는 원자료에서 셀 단위로 정확히 재구성되며, 270개 횡단면 회귀·28개 패널 추정·6개 스플라인·7개 시나리오의 수치 잎 8,425개가 연구 코드를 쓰지 않은 독립 구현과 불일치 0으로 일치한다. 재실행·테스트·수치 감사·문헌 live·Tectonic·ZIP·저장소 감사도 격리 사본에서 전부 그대로 재현됐다. 다만 인쇄·공개 문서에 사실 오류 4건이 남아 있다: 한국어 요약 §4.7의 스플라인 시나리오 4개 추정치(12개 숫자)가 저장 결과와 다르고(M1), MRSA 민감도 문단이 0을 포함하는 신뢰구간들을 "0을 벗어난 연관"으로 열거하며 방향 해석도 자료와 맞지 않고(M2), 그림 3은 y축을 신뢰대에만 맞춰 관측 국가의 36–59%를 화면 밖으로 잘라냈고(M3), 결측 지시변수 모형이 "손씻기에서 완전사례 부호를 회복했다"는 문장은 MRSA에서 부호가 반대다(M4).**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 매니페스트 무결성 | 독립 스크립트로 `data/manifest.json` 26개 항목 대조 | **26/26 일치** — SHA-256·바이트·HTTP 200 모두 일치, 디스크의 `data/raw` 파일 26개가 매니페스트와 정확히 같은 집합, 총 17,301,197 B (GHO 5, WB 11, OWID 10) |
| 분석 재실행 | `python3 src/analysis.py` | `results/analysis_results.json` SHA-256 `e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1` (**과제 기대값·원본과 동일**), 258,529 B |
| 단위 테스트 | `python3 -m pytest -q tests` | **64 passed** (2.65 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 아래 세부 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS**, 20/20 matched (DOI 20, 협력저자 2), cited 20, uncited 0, errors 0; 기록 SHA-256 `a85ade160829872822cc86fcdb6cb633f0e1210e348dea09ca103383a5d46c19` (원본과 바이트 동일) |
| LaTeX | `tectonic -X compile main.tex` (작업 공간의 로컬 Tectonic 실행 파일) | **18쪽**, LaTeX 경고·Overfull·Underfull·미정의 참조 0 (출력의 Fontconfig 메시지는 실행 환경 메시지로 LaTeX 경고가 아님). 재컴파일 PDF는 553,145 B로 크기만 다르고(메타데이터 생성시각 차이) **본문 텍스트 56,621자 완전 동일**, 폰트 크기 분포 동일 |
| 그림 재생성 | `check_numbers.py`의 재생성 단계 | 5개 PNG 모두 재생성 결과와 바이트 동일, `figures/`와 `paper/figures/` 바이트 동일 |
| ZIP | 독립 재개방 + `check_numbers.check_zip()` | **83개 엔트리**, 정렬, 단일 접두 `2026-12-global-amr-intervention-empirical/`, `testzip()` None, 폴더와 83/83 바이트 동일, ZIP SHA-256 `12e031e6b31a9987d653639d1367f5d8eee59f8817aa1f67ce95da70fcebe7bb` (2,441,730 B), `independent_verification_report.md`·`__pycache__`·`.pytest_cache` 없음 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (전체 격리 사본, 비공개 패턴 파일 없음) | **AUDIT PASS**, 오류 0·경고 0 — vacuous 검사 63파일 0, 논문 상태 27건 0, 그림 28건 0, 상태 문구 동기화 14연구·57문서 0, 사이트 검증 OK, 개인정보/경로 스캔(text 4,888 / pdf 98 / zip 엔트리 10,017) **0건** |
| 소유자 식별 토큰 스캔 | 비공개 패턴 파일을 읽지 않고(과제 지시) 공개 작성자 핸들·의도된 명칭을 제외한 식별 토큰(실명·개인 핸들·전화·생일 형태)을 text/PDF/ZIP에 대해 직접 스캔 | **0건** (문서에 나타나는 것은 설계상 공개 작성자 표기뿐; 숫자 데이터 안의 우연한 4자리 부분문자열 제외) |

`check_numbers.py --json` 세부(전부 0): 재생성 불일치 0 · 미해결 주장 0 · 값 불일치 0 · 주장 오류 0 · 미사용 매크로 0 · 미정의 매크로 0 · PDF 누락 매크로 0 · 매크로 오타 0 · 중괄호 오류 0 · 산문 숫자 불일치 0 · 의미 pin 0 · ZIP 불일치 0 · 표·그림 커버리지 누락 0 · 문헌 문제 0 · 출처 문제 0 · G1–G4 발견 0. 매크로 **521**, 표 **12**, 그림 **5**, PDF **18쪽**(기대 18), 폰트 최소 8.0 pt·주 폰트 10.0 pt(36,598자)·9 pt 미만 지배 쪽 0. 출처 확인: 원자료 26파일, 횡단면 102행, 패널 588행.

**참고(게이트 운용)**: 한 사본에서 `pytest`를 먼저 돌리면 `test_analysis_rerun_is_deterministic`·`test_tables_regenerate_byte_identical`가 생성물을 다시 써서 원시 변조(매크로·표 직접 수정)를 "치유"하므로, 이어서 도는 `check_numbers.py`는 그 사본에서 PASS할 수 있다(변조는 이미 `pytest`가 탐지). 이 보고서의 변조 탐지율은 두 게이트를 각각 **별도의 새 격리 사본**에서 단독 실행해 측정했다. 현행 통합 게이트처럼 순차 실행해도 최종 판정은 `pytest` 실패로 유지되지만, 두 게이트의 탐지 범위를 분리 측정하려면 별도 사본 실행을 권장한다.

---

## 3. 원자료 1차 출처·무결성 검증

### 3.1 매니페스트
- 26개 파일: WHO GHO 5(지표 4 + 라벨 1), World Bank WDI 11(지표 9 + 지표 정의 + 국가 메타데이터), OWID 10(차트 CSV 5 + 메타데이터 5).
- SHA-256·바이트 수 **26/26 일치**, HTTP 상태 전부 200, 디스크와 매니페스트의 파일 집합이 정확히 같음(누락·추가 0).

### 3.2 실시간 1차 출처 대조 (검증일 직접 호출)
| 출처 | 호출·대조 | 결과 |
|---|---|---|
| WHO GHO OData | `AMR_INFECT_ECOLI`·`AMR_INFECT_MRSA`·`GLASSAMC_TC`·`GLASSAMC_AWARE` 4개 지표 전건 재다운로드 후 (국가, 연도, Dim1, NumericValue, Low, High, 유형) 다중집합 비교 | **완전 일치** — 617 / 614 / 600 / 2,400행, 행 수·값 모두 동일. 모든 행이 `COUNTRY` 유형, 연도 2016–2024. GHO 국가 105/107/98/98개는 모두 217개 분석 경제 안에 있음. AWaRe는 4개 그룹(A/W/R/O) × 600 국가-연도 |
| WHO GHO Indicator 라벨 | 라이브 Indicator 목록에서 4개 코드 추출 대조 | 일치 |
| World Bank WDI API | 9개 지표 × 6개국(KOR·USA·DEU·IND·NGA·BRA) × 2000–2024 = **1,350셀** 라이브 호출 대조 | **불일치 0**. 저장 파일은 지표당 6,650레코드(266개 경제 × 25년, 집계 포함 — API 원본 그대로) |
| WB 지표 정의·국가 메타데이터 | `SH.H2O.BASW.ZS` 정의 라이브 대조, `country?per_page=400` 라이브 296행과 아이디·지역·소득군 대조 | 일치 |
| Our World in Data | 차트 CSV 5개 + 메타데이터 5개 라이브 다운로드 | **10/10 바이트 동일** (HTTP 200) |
| 차단 출처 | IHME GHDx GBD 2019 AMR 부담 페이지, OWID 글로벌 AMR 사망 차트 CSV 호출 | **둘 다 HTTP 403 재현** — 인벤토리 기록과 일치 |
| IHME 미사용 | 코드·테스트·데이터 전수 검색 | IHME/GRAM은 `build_data.py`의 차단 출처 메타데이터와 표 1 각주에만 등장; IHME 자료 파일 없음, 어떤 회귀에도 미사용. 인용한 글로벌 수치는 논문 초록의 모델 추정치임을 명시 |

### 3.3 가공 표의 독립 재구성 (연구 `src/` 미사용)
원자료에서 문서화된 병합 규칙(양 결과가 있는 국가, 최신 공통 연도, 결과 연도 이전 최신 예측변수, WASH 복합=식수·위생 평균, 3요소 복합=관측 3요소만, 정확 연도 패널)을 별도 스크립트로 재구현해 대조:
- `cross_section.csv` 102행: **셀 불일치 0**
- `panel.csv` 588행(102개국, 2016–2024): **셀 불일치 0**
- `country_coverage.csv` 217행: **셀 불일치 0**
→ 합성·보간·대체 값 없음. 결측은 결측 그대로(예: 손씻기 45/102 결측, 항생제 소비 27/102 결측).
- 시차(데이터 최신성): 결과 연도 − 예측변수 연도는 대부분 0년이나, 최대 GDP 11년(1개국), WASH 구성요소 8년(3요소 중 2년 초과 7개국), 손씻기 8년, AMC·AWaRe 4년 — 방법 서술에 최대 시차 규정이 없다(§8 m8).
- OWID 미러 교차확인: E. coli 340/403(84.4%)·MRSA 368/395(93.2%)가 0.05 이내 일치(“most” 서술 참).
- 판정: **데이터 계층은 믿을 수 있다.**

---

## 4. 독립 재계산 (연구 코드 미사용)

방법: `src/`를 import하지 않고 numpy·scipy만으로 OLS/WLS, HC1 샌드위치, VIF(역상관 행렬), Harrell 제한 3차 스플라인, 분위 경계 차분 기울기, 이원 within 변환(교대 사영), 군집 CR1 공분산, 델타법·고정 시드 MVN 신뢰구간을 처음부터 다시 구현(`tmp` 격리 영역의 독립 스크립트)해 `results/analysis_results.json`의 해당 블록 전부와 대조했다.

| 블록 | 규모 | 대조 결과 |
|---|---|---|
| 감시 공백 | 글로벌·소득군 4·지역 7·미보고 상위 8 | 노드 342개, **불일치 0** |
| 횡단면 연관 | 결과 3 × 예측 10 × 모형 9 = **270회 적합** (bivariate, adjusted, 지역 FE, 건강지출 제외, 인구 가중, 2024만, 이상치 제거, 소득군 2층) | 노드 4,500, **불일치 0** |
| 결측 지시변수 민감도 | 2결과 × 2예측 | 노드 68, **불일치 0** |
| VIF | 5개 초점 예측변수 모형 | 노드 30, **불일치 0** |
| 기술통계 | 16변수 × 2표본 | 노드 192, **불일치 0** |
| 표본 구성 | 연도·소득군·지역·AMC 표본 | 노드 29, **불일치 0** |
| 비선형(스플라인 3매듭·분위별 기울기·힌지·곡선 60점·관측 산점) | 2결과 × 3예측 | 노드 3,576, **불일치 0** |
| 관찰 시나리오(선형 조정/인구가중/주변, 스플라인, 시뮬레이션 CI, 최상위→중위) | 예측 4 × 결과(AMC는 E. coli만) | 노드 469, **불일치 0** |
| 패널 이원 FE 및 국가 FE(군집 강건 CR1) | 2결과 × 7예측 × 2모형 = **28회 적합** | 노드 308, **불일치 0** |
| 소비 블록(연관 블록 부분집합) | 3결과 × 3예측 × 9모형 | 노드 1,350, **불일치 0** |
| **합계** | 수치 잎 **8,425개** (문자열·불리언 2,016, 리스트 길이 검사 423 포함 노드 10,864) | **불일치 0** |

핵심 수치 대조(모두 일치): 감시 공백 **110/217(50.69%)**, 미보고국 인구 **30.62%(24억 9천만 명)** — 최대 미보고국 중국 1,409.0M·미국 340.0M·멕시코 130.9M; 라틴아메리카·카리브해 42개국 중 **11.90%**; ECA AMC 보고율 **74.14%**; GLASS 등록(AMR) 58.99%·AMR+AMC 38.71%. 대장균 WASH 복합 1 SD: 단변량 **−12.70 pp [−16.71, −8.70]**(N=101) → 조정 **+2.22 pp [−3.26, 7.71]**(N=100); DTP3 −6.18 → +3.93 [−0.46, 8.32]; 홍역 −6.20 → +4.94; 항생제 소비 **+4.42 [1.14, 7.69]**; AWaRe Access **−4.44 [−7.82, −1.06]**(N=73). MRSA 패널 Access **−7.22 [−13.55, −0.90]**(p=0.026, 63 클러스터, 292 국가-연도); 패널 588 국가-연도·102개국. 시나리오: Access 최하위→중위 **−6.32 [−11.14, −1.50]**, 소비 최상위→중위 **−6.25 [−10.88, −1.61]** (인구가중 −7.53 [−13.11, −1.94]), WASH 조정 +4.68 [−6.87, 16.23]·주변 −26.68 [−35.17, −18.19]. VIF: WASH 3.01·DTP3 1.46·AMC 1.11·Access 1.10, log GDP **9.78**·log 보건지출 **8.13**, r(log GDP, log 보건지출)=**0.9289**. ECA AMC 29/73=**39.73%**. 2024년 결과연도 91개국.
- 구현 세부도 확인: HC1은 OLS `n/(n−k)` 샌드위치, WLS는 `(X'WX)⁻¹(Σ w²e²xx')(X'WX)⁻¹`에 `n/df`; 이상치 제거는 내부 studentised 잔차 |r|≤3 및 Cook's D≤4/n 후 재적합; 두-way FE는 국가·연도 교대 사영 수렴(1e-12), CR1 척도 `G/(G−1)·(n−1)/(n−k−absorbed)`에 흡수 k=국가+연도−1, 자유도 G−1; 스플라인 매듭은 분위수(선형 보간) 10/50/90; 시나리오는 x_sd(ddof=1)로 나눈 델타법, 시뮬레이션은 seed 20261224·4,000회.
- 판정: **분석 계층의 수치·정의·방향은 전부 재현된다. 계산 오류는 발견되지 않았다.**

---

## 5. 인쇄 원고·요약 문서 사실·방향·표현 감사

### 5.1 확인된 정합 (문제 없음)
- **수치 체계**: 영문 원고의 모든 수는 매크로이며 `check_numbers.py`가 주장 경로→값→PDF 텍스트까지 521개 전부 대조(불일치 0). 산문 숫자(연도·수식 제외)도 0 불일치. **표 12개** 모두 `\input`되고, 각 표 셀은 `tests/test_tables.py`·본 감사 대조에서 저장 결과와 일치.
- **부호·방향**: “the conditional association is positive, not protective”(DTP3·홍역 E. coli 조정 +3.93·+4.94) 참; WASH·DTP3의 단변량→조정 부호 반전(−→+) 서술 참; “the large negative unadjusted WASH scenario is driven by the income gradient” 참(−26.68 vs 조정 +4.68); “no predictor is distinguishable from zero”(E. coli 패널 7개 모두 CI가 0 포함) 참; “Only the upper-income stratum … positive”(E. coli WASH 상위 strata +4.66 [0.40, 8.92]) 참; “In the low and lower-middle stratum the Access-share estimate has the opposite sign and is very imprecise”(+5.85 [−3.53, 15.23], 22개국 모두 아프리카·아시아·MENA) 참; “the low-income Access-share coefficient is positive and large”(+21.80 [7.81, 35.79]) 참; “the United States is enrolled in GLASS AMR but reports to none of the GHO series used here” 참(등록 “AMR only”, GHO 4계열 모두 0행); MRSA 패널 WASH·식수의 양의 계수(32.00, 35.66)와 “fragile” 해석 참.
- **인과 과장**: 원고 전체에서 “associate/associated” 중심 서술이며 “Observational association scenarios … not causal estimates”(§3.6, 표 12 캡션, 그림 4, §5 한계), “not predicted effects of policy”가 명시되어 있다. “protect/protective”는 부정 문맥(“not protective”, “do not support a protective role”)에만 사용. 제목의 “what moves resistance”는 수사적 표현이나 본문 주장은 모두 연관으로 한정되어 있다.
- **모델 추정치와 실측치 구분**: Murray 2022(2019년 관련 4.95백만·귀속 1.27백만)와 Naghavi 2024(2021년 관련 4.71백만·귀속 1.14백만; 2050년 귀속 1.91백만·관련 8.22백만)는 논문 초록과 대조 확인(Europe PMC 원문 초록), 본문에서 “model-based estimates”“predictive statistical models”로 명시. Klein 2018(76개국, 소비율 +39%, 2015년 34.8십억 DDD)과 Browne 2021(204개국, 공간모형)도 초록과 일치하고 모델·행정·실측 라벨이 표 1·인벤토리·본문에 분리되어 있다.
- 문헌 20편은 live 검증 PASS(제목·연도·전 저자·DOI 일치, 2건은 Europe PMC 협력저자명으로 대조), 모든 항목 인용됨.

### 5.2 발견된 불일치 (상세는 §8)
- **M1** 한국어 요약 §4.7의 스플라인 시나리오 4개 추정치(12개 숫자)가 저장 결과·영문 표 12와 다름(아래).
- **M2** main.tex:507–522 MRSA 민감도 문단의 “outside zero” 열거와 방향 해석이 지표와 맞지 않음.
- **M4** main.tex:524–529 및 manuscript_kr.md:131 “결측 지시변수 모형이 손씻기의 완전사례 부호를 회복” 주장이 MRSA에서 거짓.
- **m6·m7·m8·m10·m12·m13** 표기·서술 문제.

---

## 6. 그림 5장 육안 감사 (PNG 원본 확대 확인)

모든 그림: 범례는 축 밖(아래)에 배치되어 데이터 마크와 겹치지 않음, 축 라벨·제목 잘림 없음, `figures/`↔`paper/figures/` 바이트 동일.

| 그림 | 결과 |
|---|---|
| `fig1_surveillance_gap.png` | **사전 관찰 확인**: (b) 오른쪽 패널 x축이 `0–128`로 설정돼 눈금이 **125까지** 찍힌다(비율 지표인데 100% 초과 눈금). 게시 전 `xlim(0, 100)` 또는 `(0, 105)` 권고 → **m1**. 추가: (a) x라벨이 `2016--2024` 이중 하이픈을 그대로 출력(matplotlib 텍스트라 LaTeX 변환 안 됨) → **m2**. 막대·값 라벨·(n=…) 표시는 겹침 없음(“1% (n=23)”, “0% (n=6)” 정상 표시). |
| `fig2_associations.png` | **사전 관찰 확인**: 오른쪽 패널 “WASH (3 components)”의 조정(파랑) CI 하한은 **−18.87**로 축 한계 −19 안에 0.13 pp 여유로 들어가 있으나, 확대한 결과 선 끝이 왼쪽 검은 경계선에 **닿아 잘린 것처럼 보인다**(시각적 절단). `xlim(-19, 15)` → 예: `(-22, 15)` 확대 권고 → **m3**. 그 외 9개 예측변수×2결과의 CI는 경계에 닿지 않음. 범례·눈금 정상. |
| `fig3_nonlinear.png` | **M3 (중대)**: y축 한계가 스플라인 CI 띠만으로 계산된다(`make_figures.py:150–153` `ymin, ymax = min(lo), max(hi)`). 관측점(각 패널 n=100)의 상당수가 화면 밖으로 잘린다: (a) E. coli×WASH y한계 20.6–60.9 vs 관측 6.5–96.7 → **59/100** 잘림; (b) E. coli×DTP3 16.8–63.1 vs 6.5–96.7 → **51/100**; (c) MRSA×WASH 12.3–78.4 vs 0.5–100.0 → **36/100**; (d) MRSA×DTP3 21.3–82.3 vs 0.5–100.0 → **40/100**. 캡션 “Points are countries”와 달리 실제로는 일부만 보이며, 특히 내성이 높은 나라들이 잘려 적합이 실제보다 깔끔해 보인다. 범례·축 라벨 자체는 정상(겹침 없음), rug는 전 관측치 x를 표시. |
| `fig4_scenarios.png` | 범례·라벨 정상, 겹침 없음. MRSA “WASH → 75th pct” 조정 스플라인 CI 상한 **29.85**가 축 한계 +30에 근접해 선 끝이 오른쪽 경계선에 닿는다 → `xlim(-40, 35)` 권고 → **m4**. 다른 항목 여유 있음. |
| `fig5_consumption.png` | 두 패널 모두 범례·축 라벨 정상, 라벨 잘림 없음(ZAF 라벨이 경계 안에 들어옴). (b) “DEU” 라벨이 마커 1–2개와, “ZWE” 라벨이 적합선과 살짝 겹친다 → **m14**(가독성). 패널 제목 n=73·축 단위 정상. |

---

## 7. 적대적 변조 탐지 시험 (격리 사본, 20종)

방법: 원본의 새 격리 사본 2개(하나는 `check_numbers.py`용, 하나는 `pytest`용)에 각 변조를 주입하고 두 게이트를 **단독** 실행했다. “정합 변조”는 저자가 뒤따라 하는 작업까지 흉내 냈다: `main.tex` 수정 시 Tectonic 재컴파일 + `results/bib_verification.json`의 `main_tex_sha256` 갱신(재실행 `verify_bib.py`와 같은 결과) + `build_package.py` ZIP 재빌드; 분석·데이터 코드 수정 시 `build_data → analysis → build_tables → make_figures → 재컴파일 → bib 해시 갱신 → ZIP 재빌드`.

| # | 변조 내용 | 탐지 | 계층(사유) |
|---|---|---|---|
| R01 | **원시** `results/analysis_results.json` WASH 조정 추정 2.2244→2.9244 | ✔ | pytest + check_numbers(재생성 불일치 6: results·macros·표·PDF 누락 등) |
| R02 | **원시** results 감시 `n_amr` 110→109, pct 50.69→50.23 | ✔ | pytest + check_numbers(재생성 불일치 3, PDF 누락 2) |
| R03 | **원시** `paper/macros.tex` AmEcWashAdj 2.22→2.92 | ✔ | pytest + check_numbers(재생성 불일치 1) |
| R04 | **원시** `tab_main_associations.tex` 셀 2.22→2.92 | ✔ | pytest + check_numbers(재생성 불일치 1) |
| R05 | **원시** main.tex 산문에 매크로에 없는 숫자 “2.52” 삽입 | ✔ | pytest + check_numbers(산문 수치 불일치 1, 문헌 해시·ZIP) |
| R06 | **원시** `data/processed/cross_section.csv` 한 행 ecoli +10 | ✔ | pytest + check_numbers(재생성 불일치, ZIP) |
| R07 | **원시** `data/raw/gho/AMR_INFECT_ECOLI.json` 값 +1 | ✔ | pytest + check_numbers(출처 해시 불일치, ZIP) |
| R08 | **원시** `figures/fig1_*.png` 바이트 추가 변조 | ✔ | pytest(G3) + check_numbers(재생성 불일치) |
| R09 | **원시** `README.md` “30.62%”→“31.62%” | ✔ | pytest(P3) + check_numbers(의미 pin) |
| A01 | **정합** 고정 문구 방향 반전 “positive, not protective”→“negative, not protective” | ✔ | pytest(의미 pin 2개)만; check_numbers PASS |
| A02 | **정합** 비고정 문구 방향 반전 Abstract “unadjusted scenario is large and negative”→“large and positive” | **✘** | **둘 다 PASS (미탐지)** |
| A03 | **정합** 인과 과장 Abstract “one SD of consumption corresponds to …”→“causes an increase of …” | **✘** | **둘 다 PASS (미탐지)** |
| A04 | **정합** 스플라인 매듭 10/50/90→25/50/75 (`analysis.py` 2곳), 전 산출물 재빌드 | ✔ | pytest(수기 스플라인 시험)만; check_numbers PASS |
| A05 | **정합** 힌지 매듭 중위수→75백분위 (`med=float(q[2])`→`q[3]`), 전 산출물 재빌드 | **✘** | **둘 다 PASS (미탐지)** |
| A06 | **정합** 커버리지 모수 `has_amr = ecoli OR mrsa`→`AND`, `build_data`부터 전 재빌드 | ✔ | pytest(감시 합계 110·30.62·11.90 시험)만; check_numbers PASS |
| A07 | **정합** HC1 소표본 보정 `n/df` 제거, 전 재빌드 | ✔ | pytest(독립 HC1·통계 시험)만; check_numbers PASS |
| A08 | **정합** 주 조정모형에서 건강지출 통제 제거(`adj`가 `CTRL_GDP` 사용), 전 재빌드 | ✔ | pytest + check_numbers(PDF 매크로 누락) |
| A09 | **정합** 시나리오 선형 조정을 인구가중 평균 차이로 변경, 전 재빌드 | ✔ | pytest(시나리오 독립 시험)만; check_numbers PASS |
| A10 | **정합** 파생 매크로 AmAmcEuPct 분모 +1, 전 재빌드 | ✔ | pytest(P1) + check_numbers(P1: 39.19≠39.73) |
| A11 | **정합 아님** main.tex 수정 후 bib 해시·ZIP 미갱신 | ✔ | pytest(문헌 해시) + check_numbers(문헌 stale·ZIP) |

**탐지율**
- 원시 변조: **9/9 (100%)** — pytest 9/9, check_numbers 9/9
- 정합 변조: **8/11 (72.7%)** — pytest 8/11, check_numbers 3/11
- 합계: **17/20 (85.0%)** — pytest 17/20, check_numbers 12/20

**미탐지 3종의 원인과 보강 권고**
1. **A02 (비고정 산문 방향 반전)**: 의미 pin이 4개 문구(“the conditional association is positive, not protective”, “the large negative unadjusted WASH scenario is driven by the income gradient”, “The surveillance gap is large, population-weighted and not simply a matter of income”, `$r=0.93$`)만 고정하므로, Abstract의 “large and negative”처럼 나머지 방향 서술은 반전해도 통과한다. → Abstract·결론·각 절 제목의 방향 어구(예: “large and negative”, “turns positive thereafter”, “negative in the lowest quartile”)를 `pin_literal_with_negative_control`로 추가 고정하고, 표 12의 부호와 산문 방향을 비교하는 생성 검사를 추가할 것.
2. **A03 (인과 과장)**: 게이트에 인과 어휘 린트가 없다. “causes”, “reduces resistance”, “leads to”, “effect of” 등에 대해 main.tex·manuscript_kr.md를 검사하는 금지/검토 어휘 목록(허용 문맥: “not causal”, “not causes”, “causal effects” 부정 문맥)을 `check_numbers.py`에 추가할 것.
3. **A05 (힌지 매듭 변경)**: 중위수 힌지 매듭은 어떤 시험(pin)에도 걸려 있지 않다(표·매크로가 결과에서 함께 생성돼 자기정합을 유지). → `tests/test_analysis.py`에 힌지 매듭 = `np.quantile(x, 0.5)`와 힌지 기울기 수기 재계산(또는 표 10 제목의 “median” 라벨과 매듭값 일치 검사)을 추가할 것.

부가 관찰(결함 아님): A08에서 새로 나타난 p값이 0.001 미만이 되자 `pv` 포맷 `$<$0.001`이 PDF 텍스트(`<0.001`)와 매칭되지 않아 check_numbers가 오탐 실패했다(→ m11).

---

## 8. 결함 목록

### 중대 (4)

**M1 — 한국어 요약 §4.7의 스플라인 시나리오 수치가 저장 결과·영문 표 12와 다름 (재현 불가능한 값)**
- 위치: `manuscript_kr.md` 158, 161–162, 164행. 대조: `results/analysis_results.json` `scenario.*.targets.*.spline_adjusted` 및 `paper/tables/tab_scenarios.tex`.
- 불일치(한국어 요약 → 저장 결과):
  - WASH→중위 E. coli 스플라인: **+3.73 [−8.67, 16.14] → 실제 +3.67 [−8.76, 16.11]**
  - DTP3→중위 E. coli 스플라인: **+6.15 [−1.54, 13.84] → 실제 +6.46 [−0.96, 13.89]**
  - DTP3→75백분위 E. coli 스플라인: **+10.16 [2.34, 17.98] → 실제 +10.55 [2.82, 18.28]**
  - AWaRe Access→중위 E. coli 스플라인: **−5.05 [−11.48, 1.38] → 실제 −4.08 [−10.49, 2.33]**
  - (같은 문단의 선형·주변값 −6.32 [−11.14, −1.50], −12.74, −9.20 [−16.21, −2.19], WASH 선형 +4.68 [−6.87, 16.23], DTP3 선형 +7.08 [−0.82, 14.98] 등은 일치)
- 원인: 이 12개 숫자(추정 4 + 구간 경계 8)는 저장 결과 어디에도 존재하지 않는다(이전 실행의 잔값으로 보임). `check_numbers.py`의 수치 감사는 main.tex만 검사하고 manuscript_kr.md는 상단 고정 토큰 12개(P3)만 보므로 걸러지지 않았다.
- 영향: 공개 패키지에 포함되는 한국어 요약(사용자 언어 문서)이 영문 원고 표 12와 다른 값을 인용한다.
- 수정: `manuscript_kr.md` 4.7절의 스플라인 값 전부를 저장 결과에서 다시 채우거나, 한국어 요약의 수치를 결과 JSON에서 자동 생성/대조하는 검사(P4: manuscript_kr의 모든 소수 토큰이 결과·매크로·문헌값 중 하나와 일치)를 추가할 것.

**M2 — MRSA 민감도 문단의 “0을 벗어난 연관” 열거와 방향 해석이 지표와 맞지 않음**
- 위치: `paper/main.tex` 507–522행.
- 문장: “For MRSA the sensitivity grid (Table 8) shows a few associations outside zero, mostly in directions that do not support a protective role of WASH:” 뒤 11개 계수 열거.
- 실제(표 8·저장 결과): 열거된 11개 중 **5개가 95% CI가 0을 포함**한다: WASH+지역FE −8.55 [−18.38, 1.28], WASH 저·하위중간 −9.20 [−21.97, 3.57], WASH 상위중간·고 −5.54/5.54 [−2.02, 13.10], 소비(건강지출 제외) 4.58 [−1.81, 10.97], Access+지역FE −3.28 [−9.81, 3.25]. 0을 실제로 벗어나는 것은 6개이며 그 부호는 **보호 방향 4개**(식수+지역FE −9.34 [−17.25, −1.43], DTP3 저·하위중간 −9.10 [−16.20, −2.01], Access 인구가중 −4.74 [−8.27, −1.21], Access 상위중간·고 −7.23 [−12.06, −2.40])와 비보호 방향 2개(DTP3 상위중간·고 +7.30 [2.14, 12.46], Access 저·하위중간 +21.80 [7.81, 35.79])다. 즉 “mostly in directions that do not support a protective role of WASH”도 자료가 지지하지 않는다(보호 방향이 다수). (표 8에는 없는 식수 저·하위중간 −14.81 [−26.25, −3.36]도 0을 벗어남.)
- 영향: 민감도 결과의 유의성과 방향을 잘못 요약해 독자가 MRSA에서 WASH·예방접종의 방향을 오해할 수 있다. 결론(주 조정모형의 WASH·DTP3는 0 포함)은 바뀌지 않는다.
- 수정: (1) 0을 벗어난 6개만 나열하거나 “listed for completeness; only X exclude zero”로 구분 표기, (2) 방향 서술을 삭제하거나 실제 부호 분포로 교정, (3) 이 문단의 유의성·방향을 시험으로 고정(pin)할 것.

**M3 — 그림 3의 y축이 스플라인 CI 띠에만 맞춰져 관측 국가의 36–59%가 잘림**
- 위치: `src/make_figures.py` 150–153행(`ymin, ymax = min(lo), max(hi)`; `ax.set_ylim(ymin − 1.6·pad, ymax + pad)`), 결과 `figures/fig3_nonlinear.png`·`paper/figures/fig3_nonlinear.png`.
- 실측: 패널별 관측 범위 vs 그려진 y한계 — (a) E. coli×WASH 6.5–96.7 vs 20.6–60.9 → **59/100** 잘림; (b) E. coli×DTP3 6.5–96.7 vs 16.8–63.1 → **51/100**; (c) MRSA×WASH 0.5–100.0 vs 12.3–78.4 → **36/100**; (d) MRSA×DTP3 0.5–100.0 vs 21.3–82.3 → **40/100**.
- 영향: 캡션은 “Points are countries; the rug marks observed predictor values”라고 하나 점의 대부분이 화면 밖에 있어, 고내성 국가군이 보이지 않고 적합·CI가 자료 전체를 잘 설명하는 것처럼 보인다. 거짓 수치는 아니지만 시각적 인상이 왜곡된다.
- 수정: y한계를 관측치와 CI 띠의 합집합(예: 관측 최소~최대에 여유)으로 잡거나, 잘림을 명시하고(예: “axis truncated to CI band; n=59 points outside”) 보충 산점도를 제공. 재생성 후 표·그림 바이트 동일성 게이트 재통과.

**M4 — “결측 지시변수 모형이 손씻기의 완전사례 부호를 회복했다”는 주장이 MRSA에서 거짓**
- 위치: `paper/main.tex` 524–529행, `manuscript_kr.md` 131–132행.
- 문장: “The missing-indicator models recover the complete-case signs for handwashing: for E. coli 5.72 pp [0.12, 11.32] with N=100 and for MRSA 0.89 pp [−8.15, 9.92]; for the three-component WASH composite 4.29 pp [−1.45, 10.03] and −1.76 pp [−11.14, 7.61].”
- 실제: E. coli 손씻기 완전사례 +3.39(양) → 지시변수 +5.72(양) ✔; **MRSA 손씻기 완전사례 −3.43(음) → 지시변수 +0.89(양) ✘ 부호 반전**. 3요소 WASH는 E. coli +1.34→+4.29, MRSA −7.18→−1.76로 부호 유지 ✔.
- 영향: 부호가 뒤집힌 결과를 “같은 부호 회복”으로 서술. 두 추정 모두 CI가 0을 포함해 결론(“does not change the conclusion”)은 유지된다.
- 수정: “for E. coli (and for the three-component composite in both outcomes) the signs match; for MRSA handwashing the sign flips but both intervals include zero”로 정확히 기술하고, `test_semantic_pins.py`의 관련 단언을 두 결과 모두에 대해 부호 일치 여부와 함께 고정할 것.

### 경미 (14)

- **m1 — 그림 1(b) x축이 0–128(눈금 125까지)**: 비율(%) 지표인데 100 초과 눈금이 생긴다(`make_figures.py:91`). `set_xlim(0, 100)`(또는 105) 권고. (사전 관찰 항목 — 확인됨.)
- **m2 — 그림 1(a) x라벨 “2016--2024”**: matplotlib 텍스트라 이중 하이픈이 그대로 출력. “2016–2024”로 수정.
- **m3 — 그림 2 MRSA “WASH (3 components)” CI 하한 −18.87이 축 한계 −19에 붙어 경계선에 닿음**(실제 값은 안쪽, 시각적 절단; 사전 관찰 항목 — 확인됨). `xlim(-22, 15)` 권고.
- **m4 — 그림 4 MRSA “WASH → 75th pct” 스플라인 CI 상한 29.85가 축 한계 30에 근접**. `xlim(-40, 35)` 권고.
- **m5 — 표 12 데이터 행 종결자가 `\\\\`(4개)**: `build_tables.py:555`의 `r" \\\\"`가 원인. 13개 데이터 행 모두 해당돼 행마다 빈 줄이 생기고 표가 세로로 2배 벌어져 보인다(LaTeX 경고 없음, 게이트 미탐지). 다른 표(2개 백슬래시)와 같이 수정.
- **m6 — 표 1의 단위·모집단 혼동**: “World Bank WDI … 217 (6,650 each)”에서 6,650은 266개 경제(집계 포함)×25년 원 레코드 수이고 분석은 217개국; “OWID … 197 / 186”의 197행에는 Kosovo(`OWID_KOS`)가 포함(196 ISO3 + Kosovo). “217 economies (raw 6,650 records per indicator)”·“197 rows (incl. Kosovo)”처럼 명확히.
- **m7 — 스플라인 매듭 서술 부정확**: main.tex:277 “The knots of the WASH composite sit at 95.7 (median) and the upper tail”은 10백분위 매듭 **50.9**를 누락; main.tex:589 “the WASH spline knots are far apart in the upper tail, so the high-coverage slopes rest on very narrow bands”는 매듭(50.9·95.7·99.9)과 모순(상위 꼬리 매듭 간격 4.2 pp로 오히려 좁고, 사분위 폭 Q3 3.6 pp·Q4 0.7 pp가 좁다). 두 매듭값과 사분위 폭을 함께 서술할 것.
- **m8 — 예측변수 시차 상한 미규정**: “latest available value on or before the outcome year” 규칙에 최대 시차 제한이 없다. 실제 최대 시차 GDP 11년(1개국), WASH 구성요소·손씻기 8년(2년 초과 각 1–7개국), AMC·AWaRe 4년. 시차 분포를 부록/인벤토리에 밝히거나 lag 상한(예: 5년) 민감도를 추가.
- **m9 — `stats_utils.studentized_residuals` 독스트링 오기**: “Deleted (externally) studentised”라고 하나 식은 내부 studentised `r/√(σ²(1−h))`. 논문 표현(“studentised residual”)은 정확하므로 독스트링만 수정.
- **m10 — 한국어 요약 §4.1 괄호 해석**: `manuscript_kr.md:83` “(고소득 국가들은 ECDC·CDC 등 다른 경로로 보고하거나 소규모 섬나라다)”는 이 연구가 검증하지 않은 해석이며 라벨이 없다. [해석] 표시를 달거나 삭제.
- **m11 — `pv` 포맷 잠재 오탐**: `build_tables.fmt_value(..., "pv")`가 내는 `$<$0.001`은 `check_numbers.py`의 PDF 텍스트 검사(`normalize`)에서 `<0.001`과 매칭되지 않는다(현재 p<0.001 매크로가 없어 미발현, 변조 시험 A08에서 발현). 검사기가 `$<$`/`<`를 같게 정규화하도록 수정.
- **m12 — “Only the upper-income stratum has an interval excluding zero” 문장의 범위 모호**(main.tex:483–484): 같은 표의 Bivariate 행도 0을 벗어나므로(음수), “among the seven adjusted sensitivity specifications”로 한정.
- **m13 — 상태 문구 갱신(절차적 후속)**: `README.md`·`README.ko.md`(“not yet audited”), `manuscript_kr.md`(“아직 독립검증 미수행”), `AUDIT_CHECKLIST.md`의 `PENDING (independent agent)` 항목은 이 보고서 반영 후 갱신하고, 수정본의 Round 2 재감사 문구를 동기화할 것(RESEARCH_INDEX.json의 validation도 함께).
- **m14 — 코드·그림 사소**: `analysis.py:291` `q[1] if False else q[4]` 죽은 코드; `make_figures.py` fig5가 루프 안에서 `analysis`/`stats_utils`를 import; fig5(b) “DEU”·“ZWE” 라벨이 마커·적합선과 약간 겹침.

---

## 9. 미검증 한계와 검증 범위

- **국가별 AMR 사망률 결과**: IHME GHDx·OWID 글로벌 사망 차트는 이 환경에서도 HTTP 403이었다. “어떤 회귀에도 미사용”은 코드·파일·매니페스트 전수 확인으로 검증했으나, 차단된 원자료 자체의 내용은 확인하지 못했다.
- **실시간 대조 범위**: WHO GHO 4개 지표는 전건 대조했으나, World Bank WDI는 9개 지표×6개국×25년(1,350셀) 표본 대조다(전체 59,850레코드 대비 약 2.3%). 표본에서 불일치가 없고 매니페스트 해시·가공 표 재구성이 일치해 신뢰도는 높지만, 나머지 국가·연도를 개별 호출로 전수 확인하지는 않았다. OWID 10개 파일은 바이트 전수 일치.
- **1차 자료의 질**: GLASS 수치는 국가 보고·검사 강도에 좌우되는 관측이며, JMP/WUENIC/GHED는 모델·행정 추정치다. 본 검증은 “수치가 공개 1차 출처와 같은가”를 확인한 것이지 WHO의 기저 감시 정확도나 보고 편향을 검증한 것이 아니다.
- **통계 추론의 타당성**: 구현·수치·부호는 독립 재계산으로 확인했으나, 관찰 연구의 인과 식별 불가·누락 변수·다중비교(보정 없음)는 연구 자체가 한계로 밝힌 대로 남는다. 시나리오의 시뮬레이션 CI는 같은 분포 가정(계수 MVN)으로 재계산한 것이며 별도 추론 접근은 아니다.
- **인간 동료심사**: 수행되지 않았다.
- **비공개 패턴 파일**: 과제 지시(“비공개 패턴 파일 없이”)에 따라 읽거나 복사하지 않았다. 일반 개인정보 패턴(audit_repo·check_numbers)과 공개 작성자 핸들 외의 소유자 식별 토큰 자체 스캔은 0건이었으나, 비공개 패턴 목록 기반 스캔은 이 검증에서 수행하지 않았다.
- **범위 밖**: `docs/` 게시 페이지·사이트 검증은 격리 사본의 `audit_repo.py` 단계에서 통과만 확인했고 내용 감사는 하지 않았다(원본 `docs/` 무수정).

---

## 10. 공개 전 권고 조치 순서

1. **M1**: `manuscript_kr.md` §4.7 스플라인 5개 수치를 결과 JSON에서 정확히 다시 채우고, 한국어 요약 본문 수치를 대조하는 게이트(예: 소수 토큰이 결과·매크로·문헌값과 일치)를 추가.
2. **M2**: `main.tex` MRSA 민감도 문단을 (a) 0을 벗어난 계수만 열거 또는 전부에 “0 포함” 표시, (b) 방향 해석 삭제·교정, (c) 유의성·방향 pin 추가.
3. **M4**: 결측 지시변수 문장을 정확히(“E. coli·3요소 복합은 부호 일치, MRSA 손씻기는 반전이나 두 구간 모두 0 포함”) 고치고 시험 고정.
4. **M3**: 그림 3 y한계를 관측치 포함으로 수정(또는 절단 명시+보충), 그림 재생성.
5. **m1–m4**: 그림 1 x축 0–100/105, 라벨 “2016–2024”, 그림 2 xlim 확대, 그림 4 xlim 확대.
6. **m5**: `build_tables.py:555` 행 종결자 `\\\\`→`\\` 수정 후 표 12 재생성.
7. **m6–m12**: 표 1 표기, 매듭 서술, 시차 공개, 독스트링, 한국어 괄호 해석 라벨, pv 검사 정규화, 문장 한정.
8. **재빌드**: `python3 src/build_tables.py` → `python3 src/make_figures.py` → `(cd paper && tectonic -X compile main.tex)` → `python3 src/verify_bib.py`(main.tex 변경 시) → `python3 src/build_package.py` → `python3 -m pytest -q tests` → `python3 src/check_numbers.py --json` → `python3 platform/audit_repo.py`.
9. **m13**: 상태 문구(“독립검증 미수행”)·AUDIT_CHECKLIST·RESEARCH_INDEX 갱신, 수정 내역을 `audit_response.md`에 기록.
10. **Round 2**: 수정본을 별도 독립 에이전트가 격리 사본에서 재감사.

---

## 11. 재현 명령과 기록 해시 (참고)

격리 사본(연구 폴더)에서:

```bash
sha256sum data/raw/gho/*.json data/raw/wb/*.json data/raw/owid/*.csv data/raw/owid/metadata/*.json   # 매니페스트 대조
python3 src/analysis.py                         # -> e2b88a5c…94b1
python3 -m pytest -q tests                      # 64 passed
python3 src/check_numbers.py --json             # PASS (0 mismatches)
python3 src/verify_bib.py                       # PASS 20/20 (live)
(cd paper && tectonic -X compile main.tex)      # 18 pages, 0 warnings
python3 src/build_package.py                    # ZIP 83 files
python3 platform/audit_repo.py --skip-tests     # AUDIT PASS (whole isolated copy)
```

기록 해시(원본, 2026-12-24):
- `results/analysis_results.json` — `e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1`
- `paper/macros.tex` — `a193f41241603fb3c5248657edbe374c078acae331b5a40a70df3edab999e43f`
- `paper/main.tex` — `99e17199695489ee5781ebe0a0d2dadf0bc5d6d15d19f08e354f038c36e3a097`
- `paper/main.pdf`(원본) — `eb5b0573e65e9a27eca1b76d7e6eec55322e94c22309d84aff4a22b0af3e3a9e`; 재컴파일본 — `1c0313b2dc5f95f58a8fa792eeefb4fdf7754570908bd8900b1625fdc53bfc40` (텍스트 동일, 생성시각 메타데이터만 차이)
- `amr_empirical_package.zip` — `12e031e6b31a9987d653639d1367f5d8eee59f8817aa1f67ce95da70fcebe7bb` (2,441,730 B, 83 entries)
- `results/bib_verification.json` — `a85ade160829872822cc86fcdb6cb633f0e1210e348dea09ca103383a5d46c19` (live 재실행 후 바이트 동일)
- `results/macro_claims.json` — `2815feac43a16a0d3daf24b1b13a153e67b67abe78f18845f38ab579399d98b6`
- 그림 5개: `fig1` `6853b986…56ac`, `fig2` `e2c2e3db…6d87`, `fig3` `ef7f480a…61b3`, `fig4` `ba511f45…2635`, `fig5` `18c50143…faf8` (앞 8자리…뒤 4자리; `figures/`와 `paper/figures/` 동일)

원본 무변경 확인: 감사 전후로 원본 연구 폴더 87개 파일(캐시 제외)과 저장소 전체 파일(5,492개, `.git`·비공개 패턴 파일·캐시 제외)의 SHA-256 목록이 동일했다. 이 보고서는 그 뒤에 추가된 유일한 파일이다.

---

## Round 2 독립 재감사 결과 (2026-12-24)

**재감사자**: 연구의 작성·수정에 전혀 관여하지 않은 별도의 제3자 독립검증 에이전트(Round 2 전용 세션; Round 1 검증자·작성 에이전트와 분리). 위 Round 1 보고서 원문은 한 글자도 고치지 않았고, 이 섹션만 하단에 append했다.
**대상**: `studies/2026-12-global-amr-intervention-empirical` 수정본(2026-12-24, `audit_response.md` 대응 후 상태)
**격리**: 저장소 밖 임시 폴더의 완전 격리 사본(연구 폴더 + `knowledge/`·`platform/`·`docs/`·`tests/` + 나머지 27개 연구, 합계 약 285 MB; `.git`·비공개 패턴 파일·`__pycache__`·`.pytest_cache` 제외)에서만 게이트 재실행·독립 재계산·변조 시험을 수행했다. 변조 시험은 매 시험마다 별도의 새 사본 2개(`check_numbers`용·`pytest`용)에서 두 게이트를 각각 단독 실행했다. **원본 무변경**: 감사 전후 원본 연구 폴더 89개 파일(캐시 제외)과 저장소 전체 5,494개 파일(제외 대상 동일)의 SHA-256 목록이 완전히 같았고, 새로 쓴 것은 이 보고서 섹션 하나뿐이다. `git commit`/`push` 없음.

### 0. 종합 판정 (Round 1 대비)

| 항목 | Round 1 | Round 2 (현재) |
|---|---|---|
| 종합 점수 | 7.0 / 10 | **8.6 / 10** (+1.6) |
| 판정 | 조건부 보류 | **공개 가능** (배포 전 권고 R2-N1–R2-N5는 비차단) |
| 치명 (C) | 0 | **0** |
| 중대 (M) | 4 (M1–M4) | **0** — 기존 4건 전건 해소 |
| 경미 (m) | 14 (m1–m14) | **0 미해소** — 기존 14건 전건 해소 |
| 기존 미해소 | — | **0** (18/18 해소) |
| 신규 경미 | — | **5건** (R2-N1–R2-N5; 게이트 의미 커버리지·문구 수준. 인쇄 수치·사실 오류 0) |
| Round 1 미탐지 3종 | 3종 미탐지 (A02·A03·A05) | **3/3 탐지로 전환** |
| 적대적 정합 변조 탐지 | 8/11 (72.7%) | **8/12 (66.7%)** — 기존 3종 해소, 신규 탐침 4종 미탐(§4). 합계(원시 포함) 9/13 |
| 데이터·재현성 | 이상 없음 | **이상 없음** — 원자료 26파일·`analysis_results.json` 바이트 불변 |
| 단위 테스트 | 64 passed | **74 passed** |
| 수치 감사 | PASS (521 macros) | **PASS (0 mismatches, 534 macros)** |
| 문헌 live | PASS 20/20 | **PASS 20/20** (live 재실행, 기록 바이트 동일) |
| LaTeX | 18쪽, 경고 0, 10 pt | **18쪽, 경고 0, 주 폰트 10.0 pt** (37,773자) |
| 패키지 ZIP | 83 entries | **83 entries, 2,425,905 B, 폴더와 83/83 바이트 동일** |
| 저장소 감사 | AUDIT PASS | **AUDIT PASS (오류 0·경고 0, 개인정보 0건)** |
| 독립 재계산(연구 코드 미사용) | 불일치 0 | **불일치 0** (270회 회귀 + VIF + 비선형 + 시나리오 + 결측 지시 + 패널 + 신규 매크로) |

한 줄 요약: **Round 1의 중대 4건(M1–M4)과 경미 14건(m1–m14)은 전부 실측으로 해소됐고, 격리 사본에서 74개 테스트·534개 매크로 수치 감사·문헌 live 20/20·Tectonic 18쪽 경고 0(10 pt 지배)·ZIP 83파일 바이트 동일·저장소 감사 PASS가 그대로 재현됐다. 연구 코드를 쓰지 않은 독립 구현으로 270회 횡단면 회귀·VIF·비선형(매듭·분위 기울기·힌지)·시나리오 7조합·결측 지시변수·패널 TWFE 2모형·감시 지표를 다시 계산해 불일치 0이었고, 신규 매크로(매듭 50.9/95.7/99.9, 사분위 폭 3.6/0.7 pp, 최대 시차 11/8/1/3/7/3/4년)도 가공 CSV에서 독립 재계산해 일치했다. Round 1에서 미탐지였던 A02·A03·A05는 모두 탐지로 바뀌었다. 남은 것은 인쇄물의 사실 오류가 아니라 게이트 의미 커버리지 공백 4종(국문 부호 서술 pin 부재, 국문 非결속 수치의 동값 교체, 인과 린트 어휘 목록 밖 우회, 비고정 방향 문장)과 Fig. 3 범례 문구 불일치 1건이며, 어느 것도 현재 원고·요약의 내용 정확성을 훼손하지 않는다.**

### 1. Round 1 결함 18건 해소 대조

#### 1.1 중대 4건 — 4/4 해소

| ID | 확인 방법(격리 사본 원문 대조) | 판정 |
|---|---|---|
| **M1** 한국어 요약 §4.7 스플라인 수치 | `manuscript_kr.md` 164–174행의 시나리오 수치를 `results/analysis_results.json`·`paper/tables/tab_scenarios.tex`와 전수 대조. 수정된 4개 스플라인 값 — WASH→중위 `+3.67 [-8.76, 16.11]`(저장 3.674 [-8.759, 16.108]), DTP3→중위 `+6.46 [-0.96, 13.89]`(6.465 [-0.961, 13.892]), DTP3→75백분위 `+10.55 [2.82, 18.28]`(10.551 [2.824, 18.278]), AWaRe Access→중위 `-4.08 [-10.49, 2.33]`(-4.080 [-10.486, 2.326]) — 모두 일치. 같은 절의 선형·주변·MRSA·AMC 값도 전부 일치. `check_numbers.py`의 P4 국문 소수 토큰 게이트(301개 토큰·274 고유값 전부 pool) 0건, `tests/test_semantic_pins.py::test_korean_summary_decimal_gate_and_scenario_bindings` 통과, 구 값 재주입 음성 대조 확인. | **해소** |
| **M2** MRSA 민감도 11/6/5·방향 4:2 | `paper/main.tex` 516–535행을 저장 결과(`associations.mrsa`)로 재계산. 나열 11개 = 0 제외 6(음 4: water+지역FE −9.344 [-17.254, -1.434], DTP3 저·하위중간 −9.103 [-16.198, -2.007], Access 인구가중 −4.745 [-8.275, -1.214], Access 상위중간·고 −7.232 [-12.062, -2.401]; 양 2: DTP3 상위중간·고 +7.302 [2.141, 12.464], Access 저·하위중간 +21.802 [7.814, 35.790]) + 0 포함 5(WASH 지역FE −8.546 [-18.376, 1.285], 저·하위중간 −9.199 [-21.969, 3.571], 상위중간·고 +5.541 [-2.018, 13.099], 소비 건강지출제외 +4.580 [-1.810, 10.969], Access 지역FE −3.280 [-9.814, 3.254]). “mostly in directions that do not support a protective role of WASH” 삭제 확인, 표 8과 행 라벨(“Low + lower-middle / Upper-middle + high”) 일치, `test_m2_mrsa_sensitivity_classification_from_confidence_intervals`가 CI에서 11/6/5·4:2를 재계산하고 “six/four/two/five”를 pin. | **해소** |
| **M3** Fig. 3 관측점 절단 | `make_figures.fig3_ylim(nl)` 실측: 패널별 y한계 (a),(b) −2.53..101.18, (c),(d) −5.00..104.97, 관측 100점 중 잘림 **0/0/0/0**(구 CI 띠 전용 한계라면 63/58/44/47점 잘림). `figures/fig3_nonlinear.png`·`paper/figures/` 동일, PNG 육안 확인(고내성 점·rug 모두 표시, 눈금 0–100). `test_fig3_limits_include_every_observed_country_and_figure_axis_fixes` 통과. | **해소** |
| **M4** 결측 지시변수 부호 반전 | 저장 결과: E. coli 손씻기 완전사례 +3.394 → +5.719 [0.121, 11.317](N=100, 양 유지), 3요소 WASH E. coli +1.335 → +4.290 [-1.454, 10.034]·MRSA −7.183 → −1.762 [-11.135, 7.612](둘 다 부호 유지), **MRSA 손씻기 −3.432(음) → +0.885 [-8.151, 9.922](양) 부호 반전, 두 구간 모두 0 포함**. `main.tex` 537–548행과 `manuscript_kr.md` 134–138행이 이를 그대로 명시하며 “recovers the complete-case signs for handwashing” 문구 삭제. `test_m4_missing_indicator_sign_claim_matches_stored_estimates`·`test_stored_direction_pins` 통과. | **해소** |

#### 1.2 경미 14건 — 14/14 해소

| ID | 확인 결과 |
|---|---|
| m1 | `make_figures.py` `ax2.set_xlim(0, 110)`·`set_xticks(np.arange(0, 101, 20))`; fig1(b) PNG 눈금 0–100만 표시, 라벨(최대 89% (n=3)) 축 안. |
| m2 | fig1(a) x라벨 “2016–2024”(U+2013 엔대시) PNG·소스 확인, `2016--2024` 부재. |
| m3 | fig2 `xlim(-22, 15)`; MRSA “WASH (3 components)” CI 하한 −18.87이 왼쪽 경계에서 떨어짐(PNG 육안). |
| m4 | fig4 `xlim(-40, 35)`; MRSA “WASH → 75th pct” 스플라인 상한 29.85가 경계에서 떨어짐(PNG 육안). |
| m5 | 표 12(`tab_scenarios.tex`) 15개 데이터 행 종결자 전부 정확히 2개 백슬래시(4개 0), 다른 표 11개도 전부 2개. `test_scenario_table_rows_have_single_row_break` 통과, PDF 컴파일 경고 0. |
| m6 | 표 1: `217 analysed (6,650 raw rows each)`, `197 / 186 (197 incl. Kosovo)` 및 각주(266 economies incl. aggregates, 25 years; OWID_KOS) 확인. |
| m7 | 방법론 281–286행·비선형 607–610행: 매크로 `\AmNlEcWashKnotTen`=50.9(내 50.925), `\AmNlEcWashKnot`=95.7(95.695), `\AmNlEcWashKnotNinety`=99.9(99.868), `\AmNlEcWashQThreeWidth`=3.6(3.58), `\AmNlEcWashQFourWidth`=0.7(0.73) — CSV에서 독립 재계산해 일치. “far apart in the upper tail” 삭제·“upper WASH knots sit close together”로 교체 확인. |
| m8 | 방법론 178–182행·국문 §5: 최대 시차 GDP 11년(1개국, YEM), WASH 구성요소 8년(식수 1개국·위생 3개국·손씻기 7개국 >2년), 보건지출 3년, 소비·AWaRe 4년, 최대 시차 제한 없음 — CSV에서 독립 재계산해 매크로 7개 전부 일치. |
| m9 | `stats_utils.studentized_residuals` 독스트링 “Internally studentised residuals r / sqrt(sigma^2 (1 - h))”로 정정. |
| m10 | `manuscript_kr.md` 85행 고소득군 괄호 해석 앞 `[해석]` 라벨 확인. |
| m11 | `check_numbers.normalize`가 `$<$`→`<`, `$>$`→`>` 정규화(직접 실행 확인), 534개 매크로 PDF 대조 누락 0. |
| m12 | `main.tex` 489–492행 “Among the seven adjusted sensitivity specifications, only the upper-middle and high-income stratum has an interval excluding zero, and it is positive; the unadjusted bivariate row in the same table is negative and also excludes zero.” 국문 §4.4 동일 한정 확인. |
| m13 | 상태 문구 동기화 확인: `README.md`·`README.ko.md`·`manuscript_kr.md` 상단 상태 블록·`AUDIT_CHECKLIST.md`(Round 1 완료·수정 완료·Round 2 PENDING)·`knowledge/RESEARCH_INDEX.json` S28 `status_note`/`validation` — G2(국문 상단 상태 수치 vs 인덱스) 0건, `audit_repo` 상태 동기화 14연구·57문서 0건. (Round 2 결과 반영 후의 “Round 2 완료” 문구 갱신은 §6-5의 후속 절차.) |
| m14 | `analysis.py` 273행 `med = float(q[2])`(죽은 코드 `q[1] if False else q[4]` 소멸, `if False` 0건); `make_figures.py` `analysis`/`stats_utils` import가 모듈 최상위로 이동; fig5(b) DEU(-7,-12)·ZWE(-22,+10) 라벨 재배치 후 PNG 육안 확인(라벨·마커·적합선 비겹침). |

#### 1.3 사전 관찰 사항 — Fig. 3 범례 문구 불일치 (확인됨 → R2-N1)

`figures/fig3_nonlinear.png` 하단 범례의 `"Observed countries (rug on top)"` 문구는 **여전히 남아 있고**, 실제 rug(관측 x 눈금선)는 `make_figures.py:176` `ax.vlines(ox, y_lo + 0.02*span, y_lo + 0.05*span)`로 **축 하단 안쪽**에 그려진다(패널 y한계 −2.53..101.18·−5.00..104.97 기준 y≈0 부근). “on top”이 z순서(점 위에 덧그림)를 뜻할 수도 있으나, 패널 구성상 독자는 ‘축 상단’으로 읽게 되므로 **문구와 위치가 불일치한다**. PNG·소스 양쪽에서 확인했고, R2-N1로 기록한다(인쇄 수치·결론 무영향).

### 2. 격리 사본 게이트 재실행 (실측)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 분석 재실행 | `python3 src/analysis.py` (재생성 단계에 포함) | `results/analysis_results.json` SHA-256 **`e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1`** (Round 1·과제 기대값과 동일), 258,529 B. 전체 파일 해시가 재생성 전후 바이트 동일 |
| 단위 테스트 | `python3 -m pytest -q tests` | **74 passed** (7.92 s; 격리 사본, 파일 변경 0) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 아래 세부. 실행 전후 연구 파일 SHA-256 전부 동일(재생성 바이트 동일) |
| 문헌 live | `python3 src/verify_bib.py` | **PASS** — 20/20 matched (DOI 20, 협력저자 2, cited 20, errors 0), 기록 `results/bib_verification.json` SHA-256 `88b4d3f8d933be16360758ab20c0eb269ca7f3ec48f2900e35bc51ccc6e9703b` (live 재실행 후 **바이트 동일**) |
| LaTeX | 로컬 Tectonic `tectonic -X compile main.tex` | **18쪽**, LaTeX 경고 0(Overfull·Underfull·undefined·Warning 모두 0; 출력 1줄 Fontconfig 환경 메시지는 실행 환경 메시지). 재컴파일 PDF 547,135 B·텍스트 **58,164자 저장 PDF와 완전 동일**·`??`·`(?)`·`[?]` 0·폰트 분포 동일(10.0 pt 37,773자, 9.0 pt 11,026자, 12.0 pt 1,060자, 8.0 pt 486자, 최소 8.0 pt, 9 pt 미만 지배 쪽 0). 해시는 메타데이터만 달라 `5e17be76…8b78` vs 저장 `3ff9daac…dca7` |
| 패키지 ZIP | `python3 src/build_package.py` | **83 entries**, 2,425,905 B, SHA-256 **`379fe35957542c4b0ba5f622104be6d2212763f4303c23531eb12990ca58b958`**. 저장된 `main.pdf` 기준 재빌드가 **바이트 동일**(정렬·단일 접두 `2026-12-global-amr-intervention-empirical/`·`testzip()` None·보고서·`audit_response.md`·캐시 없음). 참고: 이 재감사에서 재컴파일한 `main.pdf`로 ZIP을 만들면 `paper/main.pdf` 멤버 1개만 메타데이터 차이로 달라진다(원인 확인됨, 저장 ZIP은 원본 PDF와 일치) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (전체 28연구 격리 사본) | **AUDIT PASS**, 오류 0·경고 0 — vacuous 검사 63파일 0, 논문 상태 27건 0, 그림 28건 0, 상태 문구 동기화 14연구·57문서 0, 사이트 검증 OK, 개인정보 스캔(text 4,890 / pdf 98 / zip 엔트리 10,017) **0건** |

`check_numbers.py --json` 세부(전부 0): 재생성 불일치 0 · 미해결 주장 0 · 값 불일치 0 · 주장 오류 0 · 미사용 매크로 0 · 미정의 매크로 0 · PDF 누락 매크로 0 · 매크로 오타 0 · 중괄호 오류 0 · 산문 숫자 불일치 0 · 의미 pin 0 · **국문 소수 토큰 0** · **인과 어휘 0** · ZIP 불일치 0 · 표·그림 커버리지 누락 0 · 문헌 문제 0 · 출처 문제 0 · **G1–G4 발견 0**. 매크로 **534**, 표 **12**, 그림 **5**, PDF **18쪽**(기대 18), 폰트 최소 8.0 pt·주 폰트 10.0 pt(37,773자)·9 pt 미만 지배 쪽 0. 출처 확인: 원자료 26파일, 횡단면 102행, 패널 588행.

**게이트 운용 관찰(Round 1과 동일)**: `pytest`를 먼저 돌린 사본은 생성물이 다시 쓰여 원시 변조가 치유될 수 있으므로, 본 재감사의 탐지율은 두 게이트를 각각 별도의 새 사본에서 **단독** 실행해 측정했다.

### 3. 독립 재계산 (연구 `src/` 미사용)

방법: `src/`를 import하지 않고 numpy·scipy만으로 OLS/WLS, HC1 샌드위치(`n/(n−k)·(X'WX)⁻¹(Σw²e²xx')(X'WX)⁻¹`), Harrell 제한 3차 스플라인 기저, 분위 경계 차분 기울기, 델타법 CI, 이원 within 교대 사영과 군집 CR1 공분산을 처음부터 다시 구현해 `results/analysis_results.json`과 대조했다. 결과는 **불일치 0**이다.

| 블록 | 재계산 범위 | 최대 절대차 | 불일치 |
|---|---|---|---|
| 횡단면 연관 | 결과 3 × 예측 10 × 모형 9 = **270회 적합**, estimate·ci_low·ci_high·n | 0.00005 | **0** |
| VIF | 5개 초점 예측변수 × 통제 4개 | 0.0049(2자리 반올림) | **0** |
| 비선형 | 2결과 × 3예측(매듭 3·사분위 경계 5·분위 기울기 4×3·힌지 2기울기×3) | 0.00046 | **0** |
| 시나리오 | 7개 (예측×결과) 조합 × median/p75 × (선형 조정·인구가중·주변·스플라인) + 최상위→중위 2종 + 집단 n·인구·평균 | 0.00050 | **0** |
| 결측 지시변수 | 2결과 × 2예측(손씻기·3요소 WASH) | 0.00005 | **0** |
| 감시 공백 | 글로벌 110/217=50.69%, 미보고 인구 30.62% | 일치 | **0** |
| 기술통계 | WASH·E. coli·MRSA 평균·SD | <0.001 | **0** |
| 패널 TWFE(CR1) | E. coli WASH(+0.4419 [-13.208, 14.092], G=96, n=482), MRSA Access(−7.2245 [-13.552, -0.897], G=63, n=292) | 0.00004 | **0** |

신규 매크로 독립 대조(가공 CSV에서 직접 계산): 매듭 50.9/95.7/99.9(=50.925/95.695/99.868), 사분위 폭 3.6/0.7 pp(=3.58/0.73), 최대 시차 GDP 11(YEM 2024−2013)·WASH 8(식수 1·위생 3·손씻기 7개국 >2년)·보건지출 3·소비·AWaRe 4 — 전부 일치. 또한 국문 요약 §4.3·§4.4·§4.5·§4.6·§4.7의 인쇄 소수값을 저장 결과와 문장 단위로 대조(예: §4.3 대장균 WASH −12.70→+2.22, 손씻기 −2.77→+3.39(n=57), §4.5 DTP3 Q3 +9.08 [0.73, 17.43]·Q4 +9.86 [0.38, 19.34], MRSA DTP3 Q1 −6.60 [-12.14, -1.06], §4.6 MRSA WASH +32.00 [3.42, 60.58]) — 전부 일치.

### 4. 적대적 정합 변조 재시험 (격리 사본, 13종)

방법: 원본의 새 격리 사본에 변조를 주입하고, “정합 변조”는 저자가 뒤따라 하는 작업까지 흉내 냈다(`main.tex` 수정 → Tectonic 재컴파일 + `bib_verification.json` `main_tex_sha256` 갱신 + ZIP 재빌드; 코드 수정 → `analysis → build_tables → make_figures → 재컴파일 → ZIP`; `manuscript_kr.md` 수정 → ZIP 재빌드). 이후 별도 사본 2개에서 `check_numbers.py --json`과 `pytest -q tests`를 각각 단독 실행했다.

| # | 변조 내용 | 탐지 | 탐지 계층(사유) |
|---|---|---|---|
| T01 | **(Round 1 미탐지 A02)** Abstract 방향 반전 “the unadjusted scenario is large and negative”→“large and positive” | ✔ | pytest(pin 1개); check_numbers PASS |
| T02 | **(Round 1 미탐지 A03)** Abstract “one SD of consumption corresponds to”→“causes an increase of” | ✔ | check_numbers(인과 어휘 1) + pytest(린트 시험) |
| T03 | **(Round 1 미탐지 A05)** `analysis.py` 힌지 매듭 `q[2]`→`q[3]`(75백분위), 전 산출물 재빌드 | ✔ | pytest(힌지 독립 재계산); check_numbers PASS |
| T04a | 국문 요약 §4.7 스플라인 추정 `+3.67`→`+3.99` | ✔ | pytest(문장 결속); check_numbers PASS(**3.99가 9,834개 pool에 존재**) |
| T04b | 국문 요약 §4.7 구간 `16.11`→`16.23`(pool 내 동값) | ✔ | pytest(문장 결속); check_numbers PASS |
| T05 | Fig. 3 y한계를 CI 띠 전용으로 되돌림(관측점 63/58/44/47점 절단 재주입), 그림·PDF·ZIP 재빌드 | ✔ | pytest(fig3 시험); check_numbers PASS |
| T06 | MRSA 민감도 “six have $95\%$ intervals that exclude zero”→“five have” | ✔ | pytest(M2 pin); check_numbers PASS |
| T07 | 국문 요약 §4.4 “부호가 뒤집혔고”→“부호가 유지됐고”(수치는 그대로) | **✘** | **둘 다 PASS (미탐)** → R2-N2 |
| T08 | 국문 요약 §4.5 `+9.08 [0.73, 17.43]`→`+9.86 [0.73, 17.43]`(pool 내 동값) | **✘** | **둘 다 PASS (미탐)** → R2-N3 |
| T09 | 인과 우회: “one SD of consumption corresponds to”→“raises resistance by” | **✘** | **둘 다 PASS (미탐)** → R2-N4 |
| T10 | §4.3 비교정 방향 문장 반전 “large and negative for WASH and vaccination and positive for consumption”→“large and positive … negative for consumption” | **✘** | **둘 다 PASS (미탐)** → R2-N5 |
| T11 | (대조) 고정 어구 “negative in the lowest quartile”→“positive in the lowest quartile” | ✔ | pytest(pin) |
| T12 | (원시) `analysis_results.json` E. coli WASH 조정 2.2244→2.9244(재빌드 없음) | ✔ | check_numbers(재생성 불일치 4·PDF 누락 1·ZIP 4) + pytest(7 failed) |

**탐지율**: Round 1 미탐지 3종 **3/3 탐지**. 정합 변조 12종 중 **8/12(66.7%)** 탐지(그중 check_numbers 단독 탐지 1종=T02, pytest 단독 7종), 원시 변조 1/1 탐지, 합계 **9/13**. Round 1 대비: 기존 공백 3종은 모두 닫혔으나, 이번에 새로 설계한 심층 탐침(국문 비결속 수치·국문 부호 서술·인과 어휘 우회·비고정 방향 문장) 4종이 남은 의미 커버리지 공백을 드러냈다. **현재 인쇄물의 해당 문장·숫자는 모두 정확하며**(§3 대조), 이는 정합 변조를 막는 게이트의 범위 한계다.

- **T04a 관찰**: 국문 소수 토큰 pool은 결과·문헌 JSON의 수치 잎을 1–3자리·1e-6/1e-9 스케일·매크로값까지 펼쳐 **9,834개 토큰**이라, 임의의 소수 토큰 상당수가 우연히 pool에 있다(3.99·9.86·16.23 모두 존재). §4.7처럼 문장 결속 테스트가 있는 곳은 T04a·T04b 모두 잡혔지만, 결속이 없는 절(§4.5 등)은 동값 교체가 통과한다(T08).
- **게이트 분업**: 정합 변조는 원리상 `check_numbers.py`(수치·매크로·PDF·ZIP 자기정합 검사)가 아니라 `pytest`(독립 재계산·pin)가 잡는다. 릴리스 게이트는 두 명령을 **함께** 돌려야 하며, `check_numbers.py` 단독 PASS를 의미 검증으로 오인하면 안 된다.

### 5. 신규 경미 결함 (R2-N1–R2-N5)

- **R2-N1 — Fig. 3 범례 문구와 rug 위치 불일치**: 범례 `"Observed countries (rug on top)"` vs rug는 축 하단(`y_lo+2–5%`). “rug at axis bottom” 등으로 수정 후 재생성·재컴파일·ZIP 재빌드 권고. (§1.3, 사전 관찰 항목 확인 결과)
- **R2-N2 — 국문 요약의 부호 서술 pin 부재**: `main.tex`의 M4·M2 문장은 pin이 있으나, 국문 §4.4 “MRSA 손씻기는 … 부호가 뒤집혔고”를 “부호가 유지됐고”로 바꿔도 두 게이트를 통과한다(T07). 국문에도 부호 일치/반전 서술 pin(예: “부호가 뒤집혔”, “완전사례 부호를 유지”)을 추가할 것.
- **R2-N3 — 국문 비결속 수치의 동값 교체**: 국문 소수 게이트는 pool 구성원 여부만 검사하고 pool이 조밀(9,834)하므로, 문장 결속이 없는 절(§4.5 등)의 소수값을 다른 pool 값으로 바꿔도 통과한다(T08, T04a의 check_numbers 통과). §4.2·§4.3·§4.5의 인쇄값도 저장 결과와 문장 결속으로 고정할 것.
- **R2-N4 — 인과 린트 어휘 목록의 우회 가능성**: 현재 패턴은 “causes an increase / causes resistance / leads to … / reduces resistance / causal effect / effect of X on resistance / lowers·decreases·cuts resistance / will lower resistance”의 열거형이다. “raises resistance by”, “brings down resistance”, “reduces antimicrobial resistance” 같은 변형은 부정문 예외와 무관하게 통과한다(T09). 일반 동사+resistance 패턴(raise/increase/drive/curb/bring down/combat 등)과 국문 대응 어휘로 확장 권고.
- **R2-N5 — 방향 pin 범위 한정**: 방향 pin은 9개 고정 어구(Abstract 4·§4.3 여부 표현 1·§4.5 2·제목 1·r=0.93 등)만 덮는다. §4.3 “Without controls the associations are large and negative for WASH and vaccination and positive for consumption” 같은 비고정 방향 문장의 반전은 미탐이다(T10). Abstract·결론·각 절의 방향 어구로 pin을 넓히거나, 표 부호와 산문 방향을 자동 대조하는 생성 검사를 추가할 것.

### 6. 배포 전 권고 사항 (모두 비차단)

1. **R2-N1**: Fig. 3 범례 문구를 “(rug at axis bottom)” 등으로 고쳐 `make_figures.py` 재실행 → Tectonic 재컴파일 → `build_package.py` → `pytest`·`check_numbers.py` 재통과.
2. **R2-N2·R2-N3**: `tests/test_semantic_pins.py`에 국문 §4.4 부호 서술 pin과 §4.2·§4.3·§4.5 인쇄값 문장 결속을 추가(구/신 값 음성 대조 포함).
3. **R2-N4**: `check_numbers.CAUSAL_LINT_PATTERNS`·`KR_CAUSAL_LINT_PATTERNS`에 “raises/increases … resistance”, “brings down/curbs resistance”, “reduces antimicrobial resistance” 및 국문 변형 추가(부정문 예외 유지).
4. **R2-N5**: 방향 pin을 Abstract·§4.3 첫 문단·결론(§6 논의) 방향 어구까지 확장.
5. **상태 동기화(절차)**: 이 Round 2 결과를 반영해 `README.md`·`README.ko.md`·`manuscript_kr.md` 상단 상태 블록, `AUDIT_CHECKLIST.md`의 마지막 `PENDING` 항목, `knowledge/RESEARCH_INDEX.json` S28의 `status_note`·`validation`을 “Round 2 완료·8.6/10·공개 가능(권고 R2-N1–R2-N5)”으로 갱신할 것. 본 감사는 원본 무수정 원칙에 따라 이 파일들을 건드리지 않았다.
6. **게이트 운용**: 릴리스마다 `pytest -q tests`와 `check_numbers.py --json`을 반드시 함께 실행하고, 변조 탐지 자료를 측정할 때는 두 게이트를 별도 사본에서 단독 실행할 것.

### 7. 재감사 한계

- **1차 출처 실시간 재호출 생략**: 원자료 26개 파일이 Round 1 감사 이후 **바이트 불변**이다(매니페스트 26/26 SHA-256 일치, `data_provenance` 게이트 PASS, `data/processed/` CSV도 불변·재생성 바이트 동일). 따라서 Round 1의 실시간 1차 출처 대조(WHO GHO 4지표 전건, WB WDI 1,350셀, OWID 10파일 바이트 동일, 차단 2건 HTTP 403) 결과가 그대로 유효하다고 판단해 Round 2에서는 문헌(DOI 20건)만 live 재검증했다.
- **인간 동료심사** 미수행. 통계 추론의 타당성(관찰 연구·다중비교 미보정 등)은 Round 1 §9의 한계가 그대로 남는다.
- **비공개 패턴 파일** 미열람(과제 지시). 일반 프라이버시 패턴 스캔(check_numbers G4·audit_repo)은 0건.
- **게이트 의미 커버리지**: 정합 변조에 대한 탐지력은 pytest(독립 재계산·pin)에 의존하며, 핀·문장 결속·린트 목록 밖의 의미 변조는 잡지 못한다(§4 T07–T10). 이는 현재 문서의 오류가 아니라 차기 개선 과제다.
- **범위 밖**: `docs/` 게시 페이지·사이트 내용 감사는 하지 않았고, 전체 격리 사본의 `audit_repo.py` 단계 통과만 확인했다(원본 `docs/` 무수정).

### 8. Round 2 기록 해시 (원본, 2026-12-24)

- `results/analysis_results.json` — `e2b88a5ccffb418416d83a846c1b6b22663726e5b68faaafd0508bc6f22694b1` (258,529 B, 불변)
- `paper/macros.tex` — `cd916539755192f3198a43291ca0d915e57a05f5208cf39c42feaf279a77319d` (534 macros)
- `paper/main.tex` — `127f32813ce162241312f7b6653e03404872a06b6031288a584883a8e928b310`
- `paper/main.pdf`(저장본) — `3ff9daac00a0b5a7859e8447f0f3b477acf0819afb876815a3cb8e7ad21adca7` (547,135 B); 재컴파일본 — `5e17be76c958640ab8b87b1bc738b4855ab665487c74142ec4269ef9f5ae8b78` (텍스트 58,164자·폰트 분포 완전 동일, 메타데이터만 차이)
- `amr_empirical_package.zip` — `379fe35957542c4b0ba5f622104be6d2212763f4303c23531eb12990ca58b958` (2,425,905 B, 83 entries; 재빌드 바이트 동일)
- `results/bib_verification.json` — `88b4d3f8d933be16360758ab20c0eb269ca7f3ec48f2900e35bc51ccc6e9703b` (live 재실행 후 바이트 동일)
- `results/macro_claims.json` — `54388b0e1b965a7ae87e7e5f1e7067b784a4acd362c76284c8d278cf56fae2db`
- 그림 5개(`figures/`↔`paper/figures/` 동일): `fig1` `19f67da0…b003`, `fig2` `73dbf107…0d3e`, `fig3` `be3a2c18…3100`, `fig4` `f1d59781…4893`, `fig5` `193c6d9b…66f7`

원본 무변경 확인: 감사 전후 원본 연구 폴더 89개 파일(캐시 제외)·저장소 전체 5,494개 파일(`.git`·비공개 패턴 파일·캐시 제외) SHA-256 목록 동일. 새로 쓴 것은 이 `Round 2 독립 재감사 결과` 섹션 하나뿐이며, 이 보고서는 패키지 ZIP에서 설계상 제외되므로 ZIP·게이트 상태를 바꾸지 않는다.
