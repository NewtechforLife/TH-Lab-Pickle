# 제3자 독립 검증 보고서 — Study 29 (2026-12-global-aging-fiscal-sustainability)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 작성·공유하지 않음).
**검증일**: 2026-12-24 (KST)
**대상**: `studies/2026-12-global-aging-fiscal-sustainability` (Study 29, `S29`; 저자 측 2026-12-24 상태)
**격리 사본**: 저장소 밖 작업 영역(`work_tmp/s29_audit/`)에 통째로 복사한 사본에서만 모든 재실행·재유도·변조 시험을 수행했다. 비공개 패턴 파일(`.thlab_private_patterns.txt`)은 사본에 두지 않았고 읽지도 않았다(`check_numbers.py` G4는 일반 개인정보 패턴만으로 수행). `audit_repo.py --skip-tests`는 과제 지시대로 저장소 루트에서 읽기 전용으로 1회 실행했다. 원본 연구 폴더 파일 97개의 SHA-256을 감사 전후로 대조해 **전부 불변**임을 확인했다. `git commit`/`push` 없음, `docs/`·`knowledge/` 수정 없음. 새로 쓴 파일은 이 보고서 하나뿐이며, 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 들어 있어 패키지 ZIP·게이트 상태를 바꾸지 않는다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **7.5 / 10** |
| 판정 | **조건부 보류** — 중대 4건(M1–M4)을 수정하고 표·그림·PDF·ZIP을 재빌드한 뒤 `pytest`·`check_numbers.py`를 다시 통과시킬 것 (수정 후 Round 2 독립 재감사 권고) |
| 치명 (C) | **0건** |
| 중대 (M) | **4건** — M1 그림 6 표준화 계수가 pooled SD(≈8.5)배 과대, M2 조세수입 2년 초과 지연 국가 수 44→실제 26, M3 생마르탱 7%→14% 전환 연수 15→실제 4년, M4 세계 65세 이상 비중 문장이 연도 자리에 비중(6.83)이 인쇄됨 |
| 경미 (m) | **14건** (m1–m14) |
| 데이터 무결성 | **이상 없음** — `data/manifest.json` 32개 파일 바이트·SHA-256·HTTP 200 100% 일치(총 39,205,097 B; WB 23지표+2메타, IMF 3, OWID 3CSV+3메타), 가공 CSV를 원자료에서 독립 재구성해 셀 불일치 0(파생 비중 반올림 3건 ≤1.8e-5 제외), 보간·대체 0 |
| 1차 출처(실시간) | **일치** — World Bank WDI 7개 지표 전건 재다운로드 값 불일치 0(40,882개 값 셀), IMF DataMapper 3개 지표 전건 0 불일치(26,607셀, 226/151/151개국), OWID CSV 3개 **바이트 동일**(SHA-256 일치); 차단 출처 4건(UN API 401, OECD SDMX 404, OWID 2건 404) 재현, 어느 것도 회귀에 미사용 |
| 재실행 재현성 | **일치** — `python3 src/analysis.py` 재실행 결과 `results/analysis_results.json`(397,569 B) **바이트 동일**, SHA-256 `728dbf0489832d9aa15e558703ec556341f5715d8e7c06f6c0174f3d21933c18` |
| 독립 재계산 (연구 코드 미사용) | **불일치 0** — 전환·사각지대, 횡단면 168회 적합(12결과×2예측×7모형), 패널 48회 적합(12×2×2 FE), 비선형 9개(결과 6+레버 3), 시나리오(3레버×2결과, 스플라인 곡선 60점·고정 시드 시뮬레이션 CI 포함), VIF·상관, 결측 지시변수 모형까지 최대 절대차 5.0e-5(4자리 반올림 한계) |
| 단위 테스트 | **74 passed** (격리 사본) |
| 수치 감사 | **PASS (0 mismatches)** — 매크로 392, 표 15, 그림 6, PDF 19쪽·주 폰트 10.0 pt(35,523자)·9 pt 미만 지배 쪽 0·최소 9.0 pt, 산문 숫자, 국문 소수 토큰, 인과 어휘 린트, G1–G4 0, ZIP 동일성 0; 재생성 결과(results·macros·표·그림) 바이트 동일 |
| 문헌 검증(live) | **PASS 21/21** (DOI 21, cited 21, uncited 0, errors 0); 실시간 재실행 후 `results/bib_verification.json` SHA-256 원본과 동일(`52ddebd5…e47fe`), checked 날짜 필드 없음 |
| LaTeX | Tectonic 0.17.0 컴파일 **19쪽, Overfull/Underfull·미정의 참조·BibTeX 오류 0** (stderr의 Fontconfig 메시지는 실행 환경 메시지); 재컴파일 PDF 본문 텍스트 61,375자 원본과 동일, 폰트 분포 동일 |
| 패키지 ZIP | **96개 엔트리**, 정렬, 단일 접두, `testzip()` None, 폴더 파일과 **96/96 바이트 동일**, ZIP SHA-256 `6f56108523493ca752dba94d6b66f15abc2298a29161c386d24e88b01013b1fe`(5,653,499 B), 보고서·캐시·로그 없음 |
| 저장소 감사 | `audit_repo.py --skip-tests` → **AUDIT PASS** — vacuous 검사 70파일 0, 논문 상태 28연구 0, 그림 29연구 0, 상태 문구 15연구·61문서 0, docs 사이트 검증 OK, 개인정보/경로 스캔(text 4,974 / pdf 100 / zip 엔트리 10,196) **0건** |
| 적대적 변조 시험 | 19종 주입: 원시 변조 **9/9 탐지**, 정합 변조 **5/10 탐지(50.0%)**, 합계 **14/19 (73.7%)**. 미탐지 5종은 §7.3 |
| 공개 가능 여부 | **조건부 보류** — M1–M4 수정 + m 항목 표기 정비 + 재빌드·재검증 후 공개 가능. 데이터·재현성·독립 재계산·수치 체계 자체는 공개 가능한 수준 |

한 줄 요약: **원자료 32개 파일은 실시간 1차 출처와 바이트·값 단위로 일치했고, 가공 표는 원자료에서 셀 단위로 정확히 재구성되며, 168개 횡단면 회귀·48개 패널 추정·9개 비선형·시나리오·전환·사각지대 수치가 연구 코드를 쓰지 않은 독립 구현과 불일치 0으로 일치한다. 재실행·74개 테스트·수치 감사·문헌 live·Tectonic·ZIP 96/96·저장소 감사도 격리 사본에서 전부 그대로 재현됐다. 다만 인쇄·공개 문서에 사실 오류 4건이 남아 있다: 그림 6이 표준화 패널 계수를 pooled SD(≈8.5)배 과대하게 그렸고(M1), 조세수입 "2년 초과 지연" 국가 수가 26이 아니라 44로 적혀 있으며(M2), 생마르탱 전환 연수가 4년이 아니라 15년으로, 세계 65+ 비중 문장이 "9.99% in 6.83"으로 인쇄됐다(M3–M4).**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령(연구 폴더 기준) | 결과 |
|---|---|---|
| 매니페스트 무결성 | 독립 스크립트로 `data/manifest.json` 32개 항목 대조 | **32/32 일치** — SHA-256·바이트·HTTP 200 모두 일치, 총 39,205,097 B (WB 25파일, IMF 3, OWID 6), 디스크 `data/raw` 파일 집합과 정확히 일치 |
| 분석 재실행 | `python3 src/analysis.py` | `results/analysis_results.json` SHA-256 `728dbf0489832d9aa15e558703ec556341f5715d8e7c06f6c0174f3d21933c18`, 397,569 B — 재실행 전후 **바이트 동일**. (과제 브리프의 기대 해시 문자열 `728dbf0489832d9aa15e558703ec5587…`은 50자로 잘린 오기이며, README·국문 요약이 적은 64자 해시와 재실행 결과가 정확히 일치한다.) |
| 단위 테스트 | `python3 -m pytest -q tests` | **74 passed** (약 5.9 s) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 세부는 아래 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS**, 21/21 matched (DOI 21), cited 21, uncited 0, errors 0; 기록 SHA-256 `52ddebd59f18493dce4d83f9b6cedb7585ee6edb1e6ecf4e0dce855ac69e47fe` (원본과 바이트 동일) |
| LaTeX | `tectonic -X compile main.tex` (작업 공간 `.tools/tectonic`) | **19쪽**, 경고 0; 재컴파일 PDF 19쪽·본문 61,375자(원본과 동일) |
| 그림 재생성 | `check_numbers.py` 재생성 단계 | 6개 PNG 모두 재생성 결과와 바이트 동일, `figures/`와 `paper/figures/` 6/6 바이트 동일 |
| ZIP | 독립 재개방 + `check_numbers.check_zip()` | **96개 엔트리**, 정렬, 단일 접두 `2026-12-global-aging-fiscal-sustainability/`, `testzip()` None, 폴더와 **96/96 바이트 동일**, ZIP 밖 연구 파일 0 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — 개인정보/경로 스캔 **0건** |
| 원본 불변 | 감사 전후 97개 파일 SHA-256 대조 | **동일**(97/97), `git commit`/`push` 없음 |

`check_numbers.py --json` 세부(전부 0): 재생성 불일치 0 · 미해결 주장 0 · 값 불일치 0 · 주장 오류 0 · 미사용 매크로 0 · 미정의 매크로 0 · PDF 누락 매크로 0 · 매크로 오타 0 · 중괄호 오류 0 · 산문 숫자 불일치 0 · 의미 pin 0 · ZIP 불일치 0 · 표·그림 커버리지 누락 0 · 문헌 문제 0 · 출처 문제 0 · G1–G4 발견 0. 매크로 **392**, 표 **15**, 그림 **6**, PDF **19쪽**(기대 19), 폰트 최소 9.0 pt·주 폰트 10.0 pt·9 pt 미만 지배 쪽 0. 출처 확인: 원자료 32파일, 횡단면 217행, 패널 5,208행.

**참고(게이트 운용)**: 한 사본에서 `pytest`를 먼저 돌리면 `test_tables_regenerate_byte_identical`·`test_analysis_rerun_is_deterministic`가 생성물을 다시 써서 원시 변조(매크로·표 직접 수정)를 "치유"하므로, 이어서 도는 `check_numbers.py`는 그 사본에서 PASS할 수 있다. 이 보고서의 변조 탐지율은 `pytest`와 `check_numbers.py`를 **각각 별도의 새 격리 사본**에서 단독 실행해 측정했다.

---

## 3. 원자료·실시간 1차 출처 검증

### 3.1 매니페스트
- 32개 파일: World Bank WDI 지표 21 + 지표 정의 + 국가 메타데이터, IMF DataMapper 3(`GGXWDG_NGDP`, `rev`, `exp`), OWID 6(차트 CSV 3 + 메타데이터 3).
- SHA-256·바이트 수 **32/32 일치**, HTTP 상태 전부 200, 레코드 수 일치(WB 지표당 6,650행, IMF 226/151/151개 위치, OWID 39,562/38,203/19,166행).
- WB 지표 파일 1개당 6,650행 = 261개 ISO3 엔티티(분석 217 + 집계 44) × 25년 + ISO3 없는 소득집단 집계 5개 × 25년 → 고유 명칭 266개(분석 217 + 집계 49). 표 1 각주의 "266 economies including aggregates"는 명칭 기준으로 정확.

### 3.2 실시간 1차 출처 대조 (검증일 직접 호출)

| 출처 | 호출·대조 | 결과 |
|---|---|---|
| World Bank WDI API | 7개 지표(`SP.POP.DPND.OL`, `SP.POP.65UP.TO.ZS`, `SH.XPD.CHEX.GD.ZS`, `GC.TAX.TOTL.GD.ZS`, `SL.TLF.CACT.FE.ZS`, `NY.GDP.MKTP.KD.ZG`, `SP.POP.TOTL`)를 2000–2024 전체 재다운로드해 (국가,연도,값) 맵 전수 비교 | **값 불일치 0** — 값 셀 40,882개(6,525/6,525/5,620/3,653/5,766/6,268/6,525), 메타 헤더 동일, 파일 크기 매니페스트와 동일 |
| IMF DataMapper | 3개 지표 전건 재다운로드 후 (국가,연도,값) 전수 비교 | **불일치 0** — 8,098 / 9,244 / 9,265셀, 226/151/151개국, 바이트 97,769 / 211,557 / 212,196 매니페스트와 동일 |
| Our World in Data | 차트 CSV 3개(`population-by-age-group-with-projections`, `median-age`, `children-per-woman`) 재다운로드 | **3/3 바이트 동일** — SHA-256 일치(2,838,187 / 1,076,735 / 504,624 B, HTTP 200) |
| 차단 출처 | UN 인구국 Data Portal API, OECD SOCX SDMX, OWID 노년부양비 차트, OWID 65세 기대수명 차트 | **UN 401, OECD 404, OWID 404×2 재현** — 인벤토리 기록과 일치 |
| 차단 출처 미사용 | `src/`, `tests/`, `data/processed/*.csv` 전수 검색 | 연금·SOCX·65세 기대수명 변수는 `build_data.py`의 차단 출처 메타데이터, 표 1·표 2 각주, `check_numbers.py` 린트 정규식에만 등장. 가공 표에 열 없음, 어떤 회귀에도 미사용 |
| 전망치 미사용 | 가공 표의 연도 열 전수 확인 | 횡단면 기준연도 2023, 모든 `*_yr` ≤ 2023; IMF WEO 2024년 이후 전망 셀 사용 0; 패널 2000–2023만. UN WPP는 2023년까지 추계, 2024년 이후만 전망(`projected=1` 첫 연도 2024, 539행; 2023년 이하 전망 행 0, 2024년 이후 추계 행 0) |

### 3.3 가공 표의 독립 재구성 (연구 `src/` 미사용)
원자료에서 문서화된 규칙(분석 거점 217개 = WB 지역·소득군이 있는 경제, 횡단면은 2023년 이전 최신값, 패널은 정확 연도, 공공의료비 비중 = 100×정부의료비/경상의료비, log 변환, 품질 상한 초과값 결측)을 별도 스크립트로 재구현해 대조:
- `cross_section.csv` 217행 × 28개 수치 열: **불일치 0**. 파생 변수 `pub_health_share` 3건(AFG·BGD·SYR)에서 최대 1.8e-5의 차이가 났는데, 이는 `build_data.py`가 구성요소를 소수 6자리 문자열로 반올림해 저장한 뒤 비율을 계산하기 때문이며 원자료 값과 정의는 일치한다.
- `panel.csv` 5,208행 × 28개 수치 열: **불일치 0**.
- `un_wpp_country.csv` 215행: 7%/14%/20% 도달 연도·전환 연수 **불일치 0**; `un_wpp_aggregates.csv` 5집계 일치.
- **보간·대체 0**: 모든 비결측 값이 원자료의 해당 연도(횡단면은 기록된 `*_yr`) 값과 일치. 결측은 결측 그대로.
- 교차확인: OWID vs WB 65+ 비중 2023년 215개국 평균절대차 0.0139 pp·최대 0.9792 pp·0.05 이내 208개국; IMF 부채 vs WB 중앙정부 부채 86개국 r=0.649 — 인벤토리·README와 일치.

### 3.4 불가능 수치 결측 처리 (브리프 "5건"의 사실 확인)
브리프는 "결측 처리된 불가능 수치 5건(소말리아·동티모르)"이라 했으나, 패키지가 실제로 기록·처리한 내용은 다음과 같다(원자료에서 직접 확인).
- **2023년 횡단면에서 결측 처리된 기록 2건**: 소말리아 조세수입 54,485.722%(2023), 소말리아 중앙정부 부채 1,152,868.430%(원자료 2023년은 비어 있고, 2023년 이전 최신값인 **2022년** 값을 가져온 뒤 상한 초과로 결측 처리).
- **패널(2000–2023)에서 결측 처리된 원자료 기록 12건**: 소말리아 조세수입 2017–2023년 7건(43,399.9 / 54,660.5 / 49,782.0 / 41,304.3 / 44,287.3 / 47,327.9 / 54,485.7), 소말리아 중앙정부 부채 2021–2022년 2건(1,220,628.3 / 1,152,868.4), 동티모르 조세수입 2010–2012년 3건(110.2 / 135.5 / 147.6).
- `data_inventory.json`의 `data_quality_flags`는 **14개 항목** = 횡단면 2 + 패널 12(소말리아 조세 2023년이 양쪽에 중복 기재; 소말리아 부채 "year": 2023 항목은 실제 2022년 값의 기준연도 이월분 — m11).
- 참고로 원자료 2024년에도 소말리아 조세 61,004.9%·부채 345,062.8%가 있으나 분석 연도(≤2023) 밖이라 미사용.
- 판정: **결측 처리는 정확하고 보간·대체는 없다.** 다만 문서("수치상 불가능한 기록 2건")는 횡단면 기준 서술이고 인벤토리에는 패널분까지 14개 항목이 있으므로, 보고서·체크리스트에 "횡단면 2건 + 패널 12건"을 병기하는 편이 오해가 없다(브리프의 5건은 어느 집계와도 맞지 않는다).

---

## 4. 독립 재계산 (연구 코드 미사용)

방법: `src/`의 어떤 모듈도 import하지 않고 numpy·scipy만으로 OLS/WLS, HC1 샌드위치, VIF(보조회귀), 표준화(ddof=1), Harrell 제한 3차 스플라인(10/50/90 분위 매듭), 분위 경계 차분 기울기, 중위수 매듭 조각선형(위쪽 기울기 = b1+b2)과 델타법 CI, 고정 시드 MVN 시뮬레이션(seed 20261224, 4,000회), 이상치 제거(studentised |r|>3 또는 Cook's D>4/n), 지역 더미, 인구 가중(WLS HC1), 양방향 FE(국가·연도 더미 회귀 + 국가 군집 CR1, t 자유도 G−1), 결측 지시변수 모형을 처음부터 다시 구현해 `results/analysis_results.json`과 대조했다. 모든 대조 스크립트는 `work_tmp/s29_audit/indep/`에 있다.

| 블록 | 규모 | 대조 결과 |
|---|---|---|
| 전환 속도(UN WPP/OWID) | 215개국 도달 연도 3개·전환 연수 2개, 분포(중위·사분위·최소·최대), 한국 순위(전체·100만 이상), 최속 4개국, 소득군별 중위·20% 이상 수, 집계 5개, 인구가중 비중 | **불일치 0** |
| 사각지대 | 글로벌 35지표, 소득군 4·지역 7, 상위 미결측국 10, 인구 가중 | **불일치 0** |
| 횡단면 연관 | 12결과 × 2예측 × 7모형(bivar·adj·지역FE·인구가중·이상치제거·저+하위중간·상위중간+고소득) = **168회 적합** | 최대 절대차 **5.0e-5**, N 불일치 0 |
| VIF·상관 | 예측 2종 × VIF 4개 + 통제변수 상관, 상관쌍 7개 | **일치** (1.95/2.91/1.80/1.03; 2.13/3.12/1.80/1.02; 0.587·0.413·−0.632·0.703·0.124·0.181·0.183) |
| 비선형(스플라인·힌지) | 결과 6개(`health_exp_gdp`, `gov_health_gdp`, `gdp_growth`, `gov_debt_gdp`, `gov_rev_gdp`, `flfp`) + 레버 3개 = 9개; 분위 기울기 4×3값, 매듭, 아래/위 기울기와 CI | **4자리까지 불일치 0**; 곡선 60점 최대차 5.0e-4(3자리 반올림) |
| 관찰 시나리오 | 레버 3개 × 결과(노년부양비 + 부채)의 조정 선형·인구가중·주변·스플라인·역방향·시뮬레이션 CI, 그룹 평균·중위·Δ | **3자리까지 불일치 0**; 고정 시드 시뮬레이션 CI 일치(예: 기대수명 −11.892/−4.944) |
| 결측 지시변수(FLFP) | 199개국, 22개 결측 지시 | **일치** (0.8971 [0.0294, 1.7648]) |
| 패널 FE | 12결과 × 2예측 × (양방향·국가만) = **48회 적합**, 군집 CR1 | 최대 절대차 **4.9e-5**, n·G 일치 |

핵심 수치 대조(모두 일치): 2023년 65+ ≥20% **30개국(세계 인구 6.51%)**, ≥7% **118개국(52.41%)**; 한국 7.09%(2000)→18.32%(2023)→39.48%(2050 전망), 14% 2018년, 20% 2025년 전망, 7%→14% **18년**, 66개국 중위 **42.0년(사분위 27.2–54.0)**, 공동 5위, 100만 이상 49개국 중 공동 2위(태국과 동률, BIH 15년 뒤); 14%→20% 완료 30개국 중위 **21.0년**, 한국 7년 전망, 30개국 중 23개국이 첫 구간보다 짧음; 2050년 ≥20% 94개국, 14% 도달 못 함 24개국·20% 도달 못 함 65개국; 세계 2002년 7%·2039년 14%(37년), 65+ 6.83%(2000)→9.99%(2023)→16.30%(2050). 사각지대 **139/217(64.06%)**, 결측 **78개국(35.94%)·623,420,994명(7.75%)**, 조세까지 요구 시 122개국(56.22%)·인구 18.31%, 저소득국 52.00%·인구 31.04%, EAP 45.95%, MENAP 인구 34.71%·SSA 13.46%; 이집트 114.5M·이라크 45.1M·아프가니스탄 41.5M(수입), 예멘 39.4M·베네수엘라 28.3M(부채), 북한 26.4M(의료·부채·수입). 횡단면 1 SD(10.67)당: 의료비 **+1.88 [1.43, 2.32]**(N=186), 정부의료비 +1.32 [0.96, 1.69], 성장 **−1.63 [−3.05, −0.21]**(N=199), 조세 +3.46 [2.08, 4.85](N=154), IMF 수입 +6.34 [3.42, 9.27](N=149), 부채 +8.91 [−1.24, 19.06](N=188; 지역FE 20.03, 인구가중 30.14), 공공비중 11.98→1.64, 여성참가 2.35 [−0.10, 4.79]; 12개 조정 연관 중 0 제외 8개(양 5·음 3), 0 포함 4개. 패널: 의료비 **+0.12 [−0.64, 0.88]**(국가FE만 +1.37), 정부의료비 +0.55 [0.10, 1.00], 부채 **+17.70 [4.08, 31.32]**(국가FE만 34.76), 조세 **−2.21 [−4.02, −0.40]**, 여성참가 +3.31 [0.43, 6.19], 성장 +0.80 [−0.75, 2.35]. 레버 표준화 연관: 기대수명 **0.42**, 출산율 **−0.31**, 여성참가 **0.08**(p=0.0493); 시나리오 −4.88 [−6.70, −3.06], −1.79 [−2.67, −0.91], +1.325 [0.004, 2.646]. 비선형: 의료비 분위 기울기 0.16/0.17/0.18/0.18, 성장 매듭 11.43 위 −0.204 [−0.359, −0.049], 수입 매듭 11.57 위 +0.777 [0.517, 1.036].

- 구현 세부 확인: HC1 = `(n/df)(X'WX)⁻¹(Σ w²e²xx')(X'WX)⁻¹`; 표준화 ddof=1; 이상치 제거는 조정모형의 내부 studentised 잔차와 Cook's D(4/n) 기준; 스플라인은 Harrell 기저(3매듭이면 비선형 열 1개)이며 힌지 "위" 기울기는 b1+b2; 패널 CR1 척도 `G/(G−1)·(n−1)/(n−k_eff)`에 흡수 k=국가+연도−1=239, k=3 → n−k_eff=4,966(실제 잔차 자유도 4,965와 1 차이, 분산 비율 차이 0.02%로 무시 가능); 시나리오 해석은 "그룹 평균 x를 중위로 옮겼을 때의 평균 Δx × β/σx"의 평균 이동 연관으로, 논문이 관찰 연관·인과 아님을 명시.
- 판정: **분석 계층의 수치·정의·방향은 전부 재현된다. 계산 오류 없음.**

---

## 5. 인쇄 원고·국문 해설·표 감사

### 5.1 확인된 정합 (문제 없음)
- **매크로 체계**: `paper/macros.tex` 392개 전부가 `main.tex`에서 사용되고 `results/macro_claims.json` 경로와 일치함을 독립 스크립트로 전수 재확인(불일치 0; `AgVifP65`→`AgVifPSixFive` 숫자-단어 변환 포함). 문장 속 모든 수치가 매크로(또는 소수 2자리 반올림)로 결과 JSON에 결속.
- **표 15개**: 모두 `\input`되고 존재. 표 셀(효과·CI·N·비중·분포·VIF·전이·패널)을 저장 결과와 대조해 불일치 없음. 힌지 "위" 값은 b1+b2의 총기울기로 정확(예: 성장 −0.204, 수입 0.777).
- **부호·방향·CI 0 포함/제외**: 12개 조정 연관의 0 제외 8(양 5: 의료비·정부의료비·조세·수입·지출, 음 3: 성장·전체참가·고용률)/포함 4(공공비중·본인부담·부채·여성참가) 서술 정확. "bivariate 공공비중 11.98→조정 1.64", "성장은 지역FE·이상치 제거에서 생존, 인구가중·소득군에서 소멸", "부채는 지역FE·인구가중·이상치 제거에서 커지고 소득군에서는 0 포함", "IMF 수입은 인구가중·이상치 제거에서 양, 지역FE에서는 0 포함", "조세는 대부분 모형 안정, 저+하위중간만 null", "여성참가는 지역FE에서 부호 반전(−0.88), 저+하위중간 −5.63" 모두 저장값과 일치. 패널 서술(부채 17.70 유의 p=0.011, 조세 −2.21 p=0.017, 정부의료비 0.55 p=0.017, 의료비 0.12 p=0.747, 국가FE만 1.37) 일치. 비선형·레버 서술 일치.
- **인과 표현**: 전편이 association/associated 중심이며 "Observational associations", "not causal effects", "should not be read as the effect of a pronatalist policy", 시나리오 표·그림 캡션의 "Not causal effects or policy forecasts" 명시. `check_numbers.py` 인과 린트 및 국문 린트 0건.
- **전망 표시(영문·표)**: 2050년 값·2023년 이후 도달 연도는 초록("projected to pass 20% in 2025"), 본문, 표 4 각주, 그림 1 캡션(실선 추계·점선 전망)에서 전망으로 표시. OWID 원자료의 추계/전망 열 혼입 0 확인.
- **문헌**: 21편 모두 실시간 Crossref 대조 PASS(제목·연도·전저자·DOI), 전부 인용, `refs.bib`·`main.tex` SHA-256에 기록 결속.
- **국문 해설**: 392개 매크로 기반 수치와 기록 수준 결속(`tests/test_semantic_pins.py`의 `_kr_binding_problems`), 소수 토큰 풀 게이트 통과. 영문 원고의 m/M 오류(St Martin·세계 문장·44개국) 중 St Martin과 세계 문장은 국문 해설이 올바르게 적었다(각각 "생마르탱(총 4개 소규모 지역)", "6.83%(2000년)→9.99%(2023년)").

### 5.2 발견된 불일치 (상세는 §8)
- **M1** 그림 6이 표준화 계수를 pooled SD배(≈8.5) 과대하게 그림.
- **M2** "2년 초과 지연 44개국"은 실제 26개국(44는 지연>0 국가 수).
- **M3** 생마르탱 7→14% 전환 "15년"은 실제 4년.
- **M4** "65+ share of 9.99% in 6.83" — 연도 자리에 2000년 비중 매크로가 들어감.
- 경미 m1–m14 (§8).

---

## 6. 그림 6개 육안 점검 (직접 열람)

모든 그림의 범례는 축 밖에 있고, 축은 관측점·신뢰대를 모두 포함한다(그림 4는 `fig4_limits`로 4패널 전 관측점 포함 확인; 신뢰대만으로 축을 잡으면 관측점 10개 이상이 잘림을 음성 대조로 확인).

| 그림 | 점검 결과 |
|---|---|
| fig1_transition | (a) 65+ 비중 궤적 7개 선, 2023년 이후 점선. **사전 관찰 메모 확인: 왼쪽 패널 "7%" 라벨(y=7.5, x=1951)을 미국 선(1950년 7.97%, `#4a5568` 회색)이 윗부분에서 가로질러 겹친다**(`make_figures.py:95`). 14%·20% 라벨은 깨끗. 축 0–42로 최고점 한국 2050년 39.48%가 안에 들어옴(절단 없음). (b) 소득군별 산점·중위선: High 중위 42(n=54), Upper-middle 34(n=12) — `by_income_2023`과 일치, 합 66; Korea 별표 18; Lower-middle·Low에 "no economy completed…" 주석; 축 0–80으로 최대 70 포함. 라벨·점 겹침은 "median 42 (n=54)" 텍스트가 High 산점 오른쪽 여백에 놓여 가독성 양호 |
| fig2_blind_spots | (a) 4계열×4소득군 막대가 표 6과 일치(High 74.4/77.9/65.1/73.3 … Low 96.0/88.0/56.0/100.0), y축 0–118로 100% 막대 포함. (b) 지역별 인구 결측률 내림차순: MENAP 34.7, SSA 13.5, LAC 6.6, ECA 5.6, EAP 2.2, SAS 1.8, NA 0.0 — 독립 계산과 일치, 라벨 겹침 없음 |
| fig3_associations | 12결과의 표준화 계수(단변량 회색·조정 청색)와 HC1 CI. 저장된 `std_estimate/std_ci_*`값과 점 위치 일치(예: 의료비 조정 0.57, 부채 0.23, 조세 0.52). x축 −1.05~0.95로 모든 CI 포함. 범례 축 밖 1열 |
| fig4_nonlinear | 4패널(경상의료비·정부의료비·성장·부채) 스플라인+95% 밴드+관측점 전부. 패널 (c)의 −29%·+75%점, (d)의 287%·220%점까지 포함(절단 없음). 제목·축·범례 겹침 없음 |
| fig5_levers | (a) 노년부양비 시나리오: 기대수명 −4.88/−8.42/−8.23, 출산율 −1.79/−7.69/−3.83, 여성 +1.32/+2.24/+2.10 — 저장값과 일치. (b) 정부부채 시나리오: 기대수명 −13.56/−15.26/−5.46, 출산율 −5.05/−10.95/−2.21, 여성 −5.55/−3.04/−6.21 — 일치. x축이 모든 CI 포함. **캡션이 (a)만 설명하고 (b) 패널을 언급하지 않음(m3)** |
| fig6_panel_fe | **M1**: 점·CI가 `estimate × pooled_sd / y_sd`로 계산되어(`make_figures.py:314`) 축 라벨("SD of outcome per 1 pooled SD of dependency")과 캡션("estimates per 1 pooled SD")이 뜻하는 값의 ≈8.5배로 그려짐을 픽셀 좌표로 확인(아래 §8 M1). 형태·순서·부호는 저장값과 같음 |

---

## 7. 적대적 변조 탐지 시험 (격리 사본, 사본별 1변조)

각 변조마다 **새 사본**을 만들어 변조 → `pytest`와 `check_numbers.py --json`을 **각각 별도 사본**에서 실행했다. 정합 변조는 "저자 정합 후속 작업"(결과 JSON 수정 후 `build_tables`·`make_figures`·Tectonic 재컴파일·`build_package` 재빌드, `main.tex` 수정 시 `bib_verification.json`의 `main_tex_sha256` 갱신)까지 마친 상태를 말한다.

### 7.1 원시 변조 (9종) — 탐지 9/9 (100%)

| # | 변조 | pytest | check_numbers | 탐지 |
|---|---|---|---|---|
| R1 | 매크로 직접 수정(`AgHeAdj` 1.88→1.98) | 2 failed | FAIL (재생성 불일치 1) | ✅ |
| R2 | 표 셀 직접 수정(`tab_main_associations` 1.88→1.95) | 2 failed | FAIL (재생성 불일치 1) | ✅ |
| R3 | 처리 CSV 1셀 수정(KOR 의료비 +1.0) | 1 failed | FAIL (재생성 불일치, ZIP) | ✅ |
| R4 | 결과 JSON 1값 수정(의료비 adj 추정치 +0.10) | 7 failed | FAIL (재생성 불일치 4) | ✅ |
| R5 | ZIP 엔트리 변조(README에 줄 추가) | 0 failed | FAIL (ZIP 동일성 1) | ✅ |
| R6 | 원자료 1바이트 수정(WB JSON) | 2 failed | FAIL (원자료 해시 불일치) | ✅ |
| R7 | 그림 교체(fig1←fig2, 양쪽 폴더) | 0 failed | FAIL (재생성 불일치 2) | ✅ |
| R8 | 산문 숫자 직접 수정(0.587→0.600) | 3 failed | FAIL (산문 숫자 불일치) | ✅ |
| R9 | 매니페스트 해시 1개 수정 | 2 failed | FAIL (원자료 해시 불일치) | ✅ |

`pytest` 단독 7/9(미탐지: R5 ZIP, R7 그림), `check_numbers` 단독 9/9.

### 7.2 정합 변조 (10종) — 탐지 5/10 (50.0%)

| # | 변조(정합 후속 작업 포함) | pytest | check_numbers | 탐지 |
|---|---|---|---|---|
| C1 | 결과 JSON 의료비 adj 추정치 수정 + 표·그림·PDF·ZIP 재빌드 | 3 failed | FAIL (재생성 불일치) | ✅ |
| C2 | **방향 반전**: 의료비 adj 부호 일괄 반전 + 표·그림·PDF + 영문·국문 방향어 수정 | 7 failed | FAIL (재생성 불일치) | ✅ |
| C3 | **처리 CSV 악의 수정**(KOR 의료비 +1.0) + `analysis.py`부터 ZIP까지 전부 재생성 | **74 passed** | **PASS (0)** | ❌ **미탐지** |
| C4 | **인과 과장** 문장 삽입: "Higher old-age dependency raises current health spending by 1.88 pp in the 2023 cross-section." + 재컴파일 | **74 passed** | **PASS (0)** (린트 0) | ❌ **미탐지** |
| C5 | 국문 요약 동값 교체: "통제 후 1.88 [1.43, 2.32]"→"1.98 [1.43, 2.32]" + ZIP 재빌드 | 1 failed | PASS (소수 풀 통과) | ✅(pytest만) |
| C6 | 매듭 이동: 성장 힌지 매듭 11.432→11.632 + 표·그림·PDF·ZIP 재빌드 | 2 failed | FAIL (재생성 불일치) | ✅ |
| C7 | **전망→실측 오표기**: "is projected to pass 20% in 2025"→"passed 20% in 2025", "is projected to cross"→"crossed" + 재컴파일 | **74 passed** | **PASS (0)** | ❌ **미탐지** |
| C8 | **매크로 의미 치환**: 본문 한 문장의 `\AgHeAdj`(1.88)→`\AgGhAdj`(1.32), CI 매크로도 함께, 초록은 그대로 + 재컴파일 | **74 passed** | **PASS (0)** | ❌ **미탐지** |
| C9 | CI 분할 어휘 교체: "eight … (five positive and three negative) and four include zero"→"seven … (four … three …) and five include zero" + 재컴파일 | 1 failed | PASS (숫자 리터럴 아님) | ✅(pytest만) |
| C10 | 영문 산문 동값 교체: "p-value just below 0.05"→"0.10"(매크로 풀에 존재하는 값) + 재컴파일 | **74 passed** | **PASS (0)** | ❌ **미탐지** |

`pytest` 단독 5/10, `check_numbers` 단독 3/10. 합계: **원시 9/9 + 정합 5/10 = 14/19 (73.7%)**; `pytest` 단독 12/19(63.2%), `check_numbers` 단독 12/19(63.2%).

### 7.3 미탐지 5종의 원인 (잔여 위험)
1. **C3 처리 데이터 악의 수정(전 계층 재생성)**: `check_numbers`의 출처 확인은 원자료 파일 해시·행 수만 보고 **원자료→처리 표를 다시 유도하지 않는다**. `tests/test_data.py`의 원자료 대조는 KOR 노년부양비·IMF 부채 등 소수 고정값뿐이어서, 한 국가의 의료비처럼 고정값이 아닌 셀을 바꾸고 `analysis.py`부터 ZIP까지 재생성하면 모든 게이트가 통과한다. **오직 원자료에서 독립 재유도(본 보고서 §3.3)만이 잡는다.**
2. **C4 인과 과장**: 인과 린트 정규식이 "raises **current** health spending"처럼 형용사가 끼면 놓친다(별도 패러프레이즈 11문장 시험: **9/11 탐지**, 미탐지 2 = "raises current health spending", 문장 안에 "associations"가 다른 절에 있어 부정 예외 창에 걸린 문장). "raises health spending", "increases real GDP growth", "boosts government revenue", "lowers public health spending" 등은 탐지.
3. **C7 전망→실측 오표기**: `main.tex`의 "projected" 한정어를 고정하는 테스트·토큰이 없다(필수 토큰 검사는 README·국문 요약만 대상). 표 각주·그림 캡션의 전망 문구도 검사 대상이 아니다.
4. **C8 매크로 의미 치환**: 매크로→주장 경로는 검사하지만 **어느 문장에 어느 매크로가 맞는지**를 묶는 의미 pin이 없다. 같은 표의 다른 매크로로 바꾸면 사용·정의·주장·PDF 존재·산문 검사가 모두 통과한다(초록에 원 매크로가 남아 미사용 검사도 통과). 값 자체가 틀렸다기보다 **문장–수치 결속**의 구멍.
5. **C10 영문 산문 동값 교체**: 산문 숫자 게이트는 "매크로 값 집합에 있는가"만 보고, 문맥·쌍(예: 0.05 기준선)을 pin하지 않는다. C5(국문)는 기록 수준 결속 테스트가 잡지만 영문 산문에는 같은 결속이 없다.

### 7.4 적대적 시험의 함의
- 원시 변조(매크로·표·CSV·JSON·ZIP·원자료·그림·산문·매니페스트)는 **전부 탐지**되며, ZIP·그림 변조는 `check_numbers`가, 나머지는 둘 다 잡는다.
- 정합 변조 중 "수치 파이프라인을 결과 JSON에서 끊는" 유형(C1·C2·C6)은 재생성 불일치와 독립 재계산 테스트가 잡는다.
- 남는 구멍은 **데이터 층(원자료→처리 표 재유도 검증 부재)**, **문장–수치 결속(매크로·산문 의미 pin 부재)**, **전망 한정어 pin 부재**, **인과 린트의 어휘 일반화 부족**이다. 모두 §9 권고로 대응한다.

---

## 8. 결함 목록

### 치명 (C) — 0건

### 중대 (M) — 4건

**M1. 그림 6(`fig6_panel_fe.png`)이 표준화 패널 계수를 pooled SD(≈8.5)배 과대하게 그림**
- 근거: `src/make_figures.py:309` `sd_x, sd_y = p["pooled_sd"], p["y_sd"]`, `:314` `est = r["estimate"] * sd_x / sd_y`(CI도 같은 배율), `:322` x축 라벨 "Standardised association (SD of outcome per 1 pooled SD of dependency)"; `paper/main.tex:595-596` 그림 6 캡션 "Panel two-way … estimates per 1 pooled SD of the old-age dependency ratio".
- 원인: `panel_fe`의 `estimate`는 이미 **1 pooled SD(약 8.5–8.9점)당 계수**다. 표준화(SD of outcome per 1 pooled SD)는 `estimate / y_sd`여야 하는데 `× pooled_sd`를 한 번 더 했다.
- 참값 대비 그림 값(픽셀 좌표로 확인, 축 56 px/단위):

| 결과 | 양방향 FE 표준화(참값 = est/y_sd) | 그림이 그린 값 | 국가FE 표준화(참값) | 그림이 그린 값 |
|---|---|---|---|---|
| 건강지출/GDP | **+0.04** [−0.22, 0.31] | **+0.37** [−1.89, 2.63] | +0.48 | +4.08 |
| 정부건강지출 | +0.23 | +1.96 | +0.50 | +4.27 |
| 성장률 | +0.14 | +1.16 | −0.25 | −2.09 |
| 조세수입 | −0.33 | −2.92 | −0.09 | −0.82 |
| 정부부채 | **+0.41** [0.10, 0.73] | **+3.52** [0.81, 6.23] | +0.81 | +6.91 |
| 여성참가 | +0.21 | +1.86 | +0.18 | +1.57 |

- 영향: 정부부채가 "1 SD당 3.5 SD"로 보이는 등 표준화 크기가 비현실적으로 커 보이며, 축 라벨·캡션이 말하는 양(per 1 pooled SD)과 다른 양(per 1 point in SD-of-y units)을 그렸다. 본문·표 12의 패널 수치(pp 단위)는 모두 올바르므로 **그림만의 오류**이나, 인쇄 그림은 그 자체로 오독을 낳는다. 수정: `est = r["estimate"] / sd_y`(CI 동일), 그리고 캡션을 "standardised"로 명확히 하거나 pp 단위를 그릴 것. 회귀 테스트(그림 6 점 위치 = est/y_sd) 추가 권장.

**M2. "조세수입 최신값이 2년 초과 지연된 국가 44개국" — 실제 26개국**
- 근거: `src/build_tables.py:148` `m("AgTaxLagGtTwo", lags + ["n_with_lag_gt_0", "tax_gdp"], "int")` → `paper/macros.tex:16` `\AgTaxLagGtTwo{44}`; `paper/main.tex:199-200` "the latest available value is more than two years old for 44 economies (up to 16 years)"; `README.md:81` "tax revenue lags exceed two years for 44 economies (up to 16 years)"; `README.ko.md:112-113` "조세수입은 44개국에서 2년 넘게 지연된다(최대 16년)"; `manuscript_kr.md:227` "조세수입은 44개국에서 2년 초과 지연, 최대 16년".
- 원인: 매크로가 `n_with_lag_gt_0`(지연 > 0인 국가 수)에 결속됨. `cross_section.csv`의 `tax_gdp_yr`로 직접 계산하면 지연 분포는 0년 110개국, 1년 9, 2년 9, 3년 10, 4년 3, 5년 1, 6년 4, 7년 2, 8년 1, 11년 1, 14년 2, 15년 1, 16년 1 → **지연 >2년 = 26개국**(지연 >0 = 44개국, 최대 16년은 맞음).
- 영향: 데이터 한계 서술의 수치가 과대(44 vs 26). 최대 16년·"의료비는 최대 2년"은 정확. 수정: 지연>2 카운트를 별도로 계산해 매크로를 만들거나 문구를 "older than the reference year for 44 economies"로 바꿀 것. 4개 문서 동시 수정 필요.

**M3. 생마르탱(St Martin) 7%→14% 전환 연수 "15년" — 실제 4년**
- 근거: `paper/main.tex:329-331` "only four small economies moved faster (Monaco and Isle of Man already above $7\%$ in 1950; St Martin in \AgSpeedBih{} years; Bosnia and Herzegovina in \AgSpeedBih{} years)" → `paper/macros.tex:40` `\AgSpeedBih{15}`가 두 곳에 재사용되어 "St Martin in 15 years; Bosnia and Herzegovina in 15 years"로 인쇄(재컴파일 PDF에서 확인).
- 참값: `results/analysis_results.json` `transition.speed_7_14.fastest[2]` = MAF, `speed_7_14 = 4`(7% 2015년→14% 2019년). BIH만 15년(1992→2007). 국문 요약 `manuscript_kr.md:104`는 "생마르탱(총 4개 소규모 지역)과 보스니아헤르체고비나(15년)"로 올바름.
- 영향: 영문 원고의 사실 오류 1건(문장 구조상 생마르탱의 4년이 사라짐). 수정: MAF 전용 매크로(4)를 만들거나 문구를 수치 없이 "St Martin (4 years)"로 표기. 함께: "only four small economies"에서 BIH 인구 3.19백만을 small로 묶은 표현은 "four economies"로 고치는 편이 정확(m13).

**M4. 세계 65+ 비중 문장이 연도 자리에 비중 매크로를 인쇄: "with a 65+ share of 9.99% in 6.83"**
- 근거: `paper/main.tex:340` "with a 65+ share of \AgWorldShareNow\% in \AgWorldShareStart{} (Table~\ref{tab:transition})"; `paper/macros.tex:64` `\AgWorldShareStart{6.83}`(2000년 비중), `\AgWorldShareNow{9.99}`(2023년 비중). 재컴파일 PDF 본문: "…crossed 7% in 2002 and 14% in 2039 (37 years), with a 65+ share of 9.99% in 6.83 (Table 4)."
- 참값: 2023년 세계 65+ 비중 9.99%, 2000년 6.83%. 문장은 "in 2023"이어야 함(또는 "6.83% in 2000"으로). 국문 요약은 "6.83%(2000년)→9.99%(2023년)"로 올바름.
- 영향: 인쇄 문장 1건이 뜻이 통하지 않는 수치(연도 자리에 6.83)를 보임. 매크로 사용 집합 검사(모든 매크로가 PDF에 존재·사용됨)로는 잡히지 않는 유형(문장–매크로 의미 결속 부재, C8과 같은 뿌리). 수정: `\AgRefYear{}`로 교체하고, 문장–매크로 결속 pin을 추가할 것.

### 경미 (m) — 14건

| # | 내용 | 근거 |
|---|---|---|
| m1 | 매크로 수 불일치: 국문 요약이 한 곳은 "392개", 다른 곳은 "391개"라고 적음(실제 392) | `manuscript_kr.md:11` vs `:217`; `results/macro_claims.json` n_macros 392 |
| m2 | 그림 1(a) "7%" 임계선 라벨이 미국 선(1950년 7.97%)과 겹침(사전 관찰 확인). 14%·20%는 깨끗 | `src/make_figures.py:95`; `figures/fig1_transition.png` |
| m3 | 그림 5 캡션이 (a) 노년부양비만 설명하고 (b) 정부부채 패널을 언급하지 않음; "Negative values indicate a smaller old-age dependency ratio"도 (a) 한정 | `paper/main.tex:717-719` |
| m4 | "that fades to 0.24" — 최저 사분위 0.15에서 0.24로 커지고 둘 다 0을 포함하므로 "fades"는 부정확(표 12: 0.15 [−0.70, 1.01]→0.24 [−0.15, 0.63]) | `paper/main.tex:619`; `macros.tex:276` |
| m5 | 여성참가 연관 CI 하한이 0.00으로 인쇄되나 실제 하한은 0.0029(연관)·0.004(시나리오, p=0.049)로 0을 살짝 벗어남. 반올림은 맞지만 "0.00"은 0 포함으로 읽힐 수 있음 | `macros.tex:278`(AgLevLfpOdAdjLo 0.00), `:282`(AgLevLfpOdScAdjLo 0.00); `main.tex:648-649, 671` |
| m6 | "-4.88 fewer old-age dependency points" 이중 부정 표현 → "4.88 fewer" 또는 "-4.88 points" | `paper/main.tex:661` |
| m7 | 서수 표기 "5-th fastest", "2-nd fastest" | `paper/main.tex:50, 332` |
| m8 | "the health-spending models use 193 economies, growth 214, IMF debt 191, revenue 151, tax 154" — 이는 결과 보유(단변량) 표본이고, 통제 포함 조정 모형의 N은 186/199/188/149/154(표 3 N열). 초록의 "193 with health spending"은 정확 | `paper/main.tex:193-196`; 표 3·표 8 N |
| m9 | "within-country SD about 1.04 points … pooled SD 8.57 points" — 정부부채 모형의 값이며 결과별 pooled SD 8.49–8.90·within 중위 0.98–1.10. "about"으로 완화해 서술 | `paper/main.tex:575-576`; `macros.tex:392-393` |
| m10 | 국문 요약 §4.1에서 인도 7% 2024년·14% 2049년·2050년 14.67%, 고소득 집계 20% 2025년에 "전망" 표기 누락(문서 앞머리에서 전반 규정은 함) | `manuscript_kr.md:99-101` |
| m11 | `data_quality_flags` 메타데이터: SOM `gov_debt_wb` "year": 2023 항목은 실제 2022년 값(1,152,868.43)의 기준연도 이월분(원자료 2023년은 결측)이고, SOM 조세 2023년 플래그가 횡단면·패널에 중복 기재(14항목 = 횡단면 2 + 패널 12). 문서의 "불가능한 기록 2건"은 횡단면 기준 서술 | `data/data_inventory.json:360-365`(`year`: 2023), `:355-371`; `simplify`: `build_data.py` sanitize가 `REF_YEAR`로 기록 |
| m12 | "2023년 값"과 "2023년 이전 최신값"의 혼용: 상태 요약·표 1의 "191/151/151 in 2023"·본문 "central-government debt for only 39.63%"는 최신값 기준(정확히 2023년 값은 IMF 부채 189·의료비 192·WB 중앙정부 부채 40개국=18.4%). 방법 절의 latest-on-or-before 규정과는 일관되나 "in 2023" 문구는 부정확; 인벤토리 변수 주석 "40 of 217 economies in 2023"는 커버리지 플래그 86과 다른 정의 | `paper/main.tex:189-191, 397-401`; `paper/tables/tab_data_sources.tex:5-6`; `data/data_inventory.json:523` |
| m13 | "only four small economies moved faster"에 보스니아헤르체고비나(인구 3.19백만) 포함 — M3와 함께 "four economies"로 | `paper/main.tex:329-331` |
| m14 | 과제 브리프의 불변 기대 해시 문자열이 잘린 오기(`728dbf0489832d9aa15e558703ec5587…`)였으나 실제 파일·README·국문 요약 해시는 `728dbf0489832d9aa15e558703ec556341f5715d8e7c06f6c0174f3d21933c18`로 일치(검증 항목 자체는 통과) | `README.md:73`, `manuscript_kr.md:14-15`, 재실행 결과 |

---

## 9. 권고·다음 단계

1. **M1**: `src/make_figures.py:314`를 `r["estimate"] / sd_y`로 고치고(CI 동일), 그림 6 캡션·축 라벨을 일치시킨 뒤 재빌드. `fig6` 회귀 테스트(점 위치가 `est/y_sd`와 일치, `est*sd_x/y_sd`와 불일치) 추가.
2. **M2**: `build_tables.py:148`을 "지연 >2년" 카운트(26)로 바꾸고 main.tex·README 2종·manuscript_kr의 44를 26으로. `AgHealthLagMax`처럼 미사용 매크로는 자동 삭제되므로 새 매크로 `AgTaxLagGtTwo` 정의·검증 테스트 추가.
3. **M3–M4**: MAF 전용 매크로(4년)를 만들고, `main.tex:340`을 `\AgRefYear{}`로 교체. 문장–매크로 의미 결속 pin(예: "St Martin" 문장에 MAF 매크로만 허용, "share of … in \AgRefYear" 패턴 검사) 추가.
4. **문장–수치 결속 강화(C8·C10·M4 대응)**: 문장 단위로 기대 매크로 집합을 pin하는 테스트 또는 매크로 이름–문맥 사전(예: `AgHeAdj`는 의료비 문장에만) 검사. 영문 산문 숫자도 "풀 소속"이 아니라 문맥 쌍(0.05 기준선 등)으로 pin.
5. **전망 한정어 pin(C7 대응)**: `main.tex`에서 2023년 이후 연도·2050년 값에 "projected"/"projection"이 같은 문장에 있는지, 표 각주·그림 캡션의 전망 문구가 남아 있는지 검사.
6. **인과 린트 보강(C4 대응)**: 형용사 삽입("raises current health spending")과 부정 예외 창(다른 절의 "associations"로 면제되는 문제)을 다루도록 패턴·문장 분할 개선. 부정 예외는 같은 절(window)만 보게 할 것.
7. **데이터 층 재유도 검증(C3 대응)**: `tests/test_data.py`에 원자료→`cross_section.csv`/`panel.csv` 재유도 다이제스트(또는 전 셀 비교) 검사를 추가해, 처리 표의 임의 수정이 게이트에서 잡히게 할 것. 독립 검증에서 쓴 재유도 규칙(§3.3)을 그대로 테스트로 옮길 수 있다.
8. **표기 정비(m1–m14)**: 매크로 수 391→392, fig1 7% 라벨 위치(예: x=1951 대신 축 밖 또는 y+0.9), fig5 캡션에 (b) 패널 추가, "fades to 0.24" 문구, 0.00 CI 표기(3자리 또는 "0.004"), "-4.88 fewer" 문구, 서수 표기, 모델 표본 수 문장, within-SD 문장, 국문 전망 표기, 인벤토리 품질 플래그의 연도·정의 주석.
9. 수정 후 `build_tables.py`→`make_figures.py`→Tectonic→`build_package.py`→`pytest`→`check_numbers.py --json`→`verify_bib.py`(live, main.tex 해시 갱신) 순으로 재빌드·재검증하고 Round 2 독립 재감사를 받을 것.

---

## 10. 부록 — 검증 산출물·재현

- 원본 불변: 감사 시작 전 `work_tmp/s29_audit/orig_hashes_start.txt`, 종료 후 재계산 동일(97개 파일). 이 보고서 추가 후 98개 파일.
- 독립 재계산 스크립트(작업 영역, 연구 폴더 밖): `work_tmp/s29_audit/indep/build_full.py`(원자료→가공 표 재구성·대조), `trans2.py`(전환), `blind.py`(사각지대), `regress.py`(횡단면 168모형), `advanced.py`(VIF·비선형·시나리오·결측 지시), `panel.py`(패널 48모형·군더미 회귀).
- 실시간 대조·차단 출처 확인 로그: 본 보고서 §3.2(같은 세션에서 직접 호출, HTTP 200/401/404 기록).
- 적대적 변조 하네스: `work_tmp/s29_audit/tamper/harness.py`, `cases_raw.py`, `cases_coherent.py`; 결과 `results_raw.json`, `results_coh.jsonl`.
- 격리 사본: `work_tmp/s29_audit/iso/`(원본 복사), `work_tmp/s29_audit/mirror/TH-Lab/studies/…`(게이트 실행용 `knowledge/` 심링크 포함), `work_tmp/s29_audit/tamper/base/`·`runs/`(변조 시험).
- 저장소 루트 `TH-Lab`의 `git status`: `knowledge/LESSONS_LEARNED.md`·`knowledge/RESEARCH_INDEX.json` 수정과 신규 연구 폴더(untracked)는 저자 측 작업분이며, 이 감사는 어떤 파일도 기록하지 않았다(commit/push 없음).

---

## Round 2 — 수정본 2차 독립 재감사 (2026-12-24)

**재감사자**: Round 1과 동일한 별도 독립검증 에이전트(연구 작성·수정에 관여하지 않음). **대상**: 저자 대응서(`audit_response.md`, 2026-12-24) 반영 후 상태. **격리 사본**: 저장소 밖 `work_tmp/s29_audit_r2/iso/`(비공개 패턴 파일 없음)에서 모든 재실행·재유도·변조 시험을 수행했다. 원본 연구 폴더 파일 99개의 SHA-256을 감사 시작 전·이 섹션 append 직전에 대조해 **99/99 불변**을 확인했다(이 섹션 append 외 0바이트 수정). `git commit`/`push` 없음, `TH-Lab/docs/`·`knowledge/` 수정 없음.

### R2.1 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.5 / 10** (Round 1 **7.5** → **+1.0**) |
| 판정 | **공개 가능** — Round 1의 보류 사유(M1–M4)와 경미 14건이 모두 해소됐고 전 게이트가 재빌드 산출물에서 통과한다. 아래 잔여 변조 탐지 공백(R2.6)과 신규 경미 3건(R2.5)은 **비차단 권고**다 |
| 중대 결함 (M) | **0건** — M1–M4 전건 해소 확인 |
| 경미 결함 (m) | Round 1 m1–m14 **전건 해소 확인**(14/14), 신규 경미 **3건**(n-m1–n-m3) |
| Round 1 미탐지 변조 5종 | **5/5 탐지 전환** — C3·C4·C7·C8·C10 모두 `pytest`와 `check_numbers.py` 양쪽에서 탐지. Round 1 세트 합계 14/19(73.7%) → **19/19(100%)** |
| 신규 적대적 탐침 5종 | 게이트 탐지 **0/5** (check_numbers 0/5; N4·N5는 pytest가 테스트 앵커 문장 삭제로 우연히 실패했을 뿐 게이트 탐지가 아님 — R2.4) |
| 데이터·추정치 불변 | `results/analysis_results.json` SHA-256 **`20b528b7ae1140320976d0d842c9b15111abec5a33615c83d14fea06c55e2610`**(398,393 B), `analysis.py` 재실행 **바이트 동일**. Round 1 파일과 구조 비교: 차이 26건 전부 `data_inventory_summary` 메타 2키 추가 + 품질 플래그 중복 정리(14→12, `scopes`·원자료 연도)이며 **추정치·CI·검정 통계량 0건 변경** |
| 전체 게이트 | `pytest` **80 passed**, `check_numbers --json` **PASS (0)**, `verify_bib` live **21/21**, Tectonic **20쪽·경고 0**, ZIP **96항목 96/96 바이트 동일**, `audit_repo --skip-tests` **AUDIT PASS** |
| 독립 재계산(연구 코드 미사용) | Round 1 독립 스크립트 재실행 **불일치 0**(168개 횡단면 모형 최대차 4.99e-5, 패널·전환·사각지대·비선형·시나리오·결측지시 일치) |

한 줄 요약: **Round 1의 사실 오류 4건과 경미 14건이 모두 수정됐고, 그림 6은 픽셀 단위로 교정값(부채 양방향 FE +0.41 [0.09, 0.73], 국가FE +0.81)과 일치하며, 조세 지연 26개국·생마르탱 4년·세계 9.99% in 2023이 인쇄 PDF까지 반영됐다. Round 1에서 뚫렸던 5종 변조는 이제 둘 다 잡는다. 다만 새로 던진 5개 탐침(같은 결과 안 조정↔단변량 매크로 교체, 절 안 "association" 단어로 면제되는 인과 과장, 린트 목록 밖 인과 동의어, 연도 없는 전망 표현, 원자료+manifest 동시 수정)은 여전히 게이트를 통과하므로, 문장–수치·인과·전망 pin의 일반화는 남은 숙제다.**

### R2.2 전체 게이트 재실행 (격리 사본)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 분석 재실행 | `python3 src/analysis.py` | SHA-256 `20b528b7…2610`, 398,393 B — 원본과 **바이트 동일** |
| 단위 테스트 | `python3 -m pytest -q tests` | **80 passed** (16.6 s; 기존 74 + 신규 6) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 **403**(파일 403·고유 403·claims 403·미사용 0), 표 15, 그림 6, PDF **20쪽**(기대 20), 폰트 최소 9.0·주 10.0 pt(10.0 pt 36,312자 / 9.0 pt 16,540자 / 12.0 pt 585자), 9 pt 미만 지배 쪽 0; 재생성 불일치 0, 주장·값 불일치 0, 산문 숫자 0, 의미 pin 0, 국문 토큰 0, 인과 린트 0, ZIP 동일성 0; 출처 확인 원자료 32·횡단면 217행·패널 5,208행, **원자료→가공 CSV 재유도 불일치 0**; G1–G4 0 |
| 문헌 live | `python3 src/verify_bib.py` | **PASS 21/21**(DOI 21, cited 21, uncited 0, errors 0); `results/bib_verification.json` SHA-256 `a8a42b10a8bf0e8bf8b2ea37806f32944c72ddf910f5919fca160f5eb0015d4d` — 원본 파일과 **바이트 동일** |
| LaTeX | `tectonic -X compile main.tex` | **20쪽**, exit 0, Overfull/Underfull·미정의 참조·BibTeX 오류 **0**(stderr의 Fontconfig 메시지는 실행 환경 메시지). 재컴파일 본문 **62,419자**·쪽별 페이지 텍스트·폰트 분포가 `paper/main.pdf`와 **완전 동일**(PDF 바이트 차이는 `creationDate` 메타데이터뿐) |
| 그림 재생성 | `check_numbers` 재생성 단계 | 6개 PNG 모두 원본과 바이트 동일, `figures/`와 `paper/figures/` 6/6 동일(pytest·check_numbers 실행 후에도 사본에 변화 파일 0) |
| 패키지 ZIP | 독립 재개방 | **96개 엔트리**, 정렬, 단일 접두 `2026-12-global-aging-fiscal-sustainability/`, `testzip()` None, 폴더와 **96/96 바이트 동일**, SHA-256 `eeaa1815c98b5c950ed86af7e1105ac379bafc30a9450b85517d123e84ce4b31`(5,674,666 B). ZIP 밖 파일은 `audit_response.md`·`independent_verification_report.md` 2개뿐(둘 다 `EXCLUDE_NAME`) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, vacuous 0, 논문 상태 0, 그림 0, 상태 문구 0, docs 검증 OK, 개인정보/경로 스캔 **0건**(text 4,976 / pdf 100 / zip 엔트리 10,196) |
| 원본 불변 | 99개 파일 SHA-256 대조 | **99/99 동일**(append 전), append 후에는 이 보고서 1개만 변화 |

독립 재계산 재실행(Round 1 스크립트 `work_tmp/s29_audit_r2/indep/`·`p/`, 연구 `src/` 미import): 전환·사각지대 0 불일치, 횡단면 168모형 `bad 0` 최대차 4.99e-5, 패널 48모형·군집 CR1 0 불일치, 비선형 9개 분위 기울기 `maxdiff 0.0`·매듭 일치, 시나리오·결측 지시(0.8971 [0.0294, 1.7648]) 일치, 원자료→가공 표 재구성 `cross-section mismatches 3`(모두 `pub_health_share` 6자리 반올림 ≤1.8e-5 — Round 1과 동일)·`panel mismatches 0`.

### R2.3 Round 1 지적 해소 확인 (M1–M4, m1–m14 전건)

**중대 4건**

| # | 확인 방법 | 결과 |
|---|---|---|
| **M1** | ① 코드 `fig6_point()` = `(estimate/y_sd, ci_low/y_sd, ci_high/y_sd)`, 소스에 `sd_x`·`× sd_y` 부재. ② 저장값에서 기대 좌표 계산 후 `figures/fig6_panel_fe.png` 픽셀 검출(파란 원 12개 중심, 거리변환): 검출 x = 591, 682, 607, 553, 636, 410, 769, 480, 504, 674, 657, 688 px vs 기대 = 590.64, 681.52, 606.68, 552.58, 635.68, 410.26, 768.83, 480.40, 503.98, 673.58, 657.15, 688.42 px → **≤1 px 일치**; 회색 사각형(국가FE)도 802.5/813.2/621.1/508.8/449.9/960.9 px 등 기대값과 ≤1 px. ③ 값: 정부부채 양방향 FE **+0.411 [+0.095, +0.727] → +0.41 [0.09, 0.73]**, 국가FE **+0.807 → +0.81**; 의료비 +0.044, 정부의료비 +0.231, 성장 +0.136, 조세 −0.328, 여성참가 +0.215. ④ 캡션 "standardised units (SD of the outcome per 1 pooled SD … coefficient divided by the outcome SD)" + 원·사각 표식 설명. ⑤ 육안: 축 −0.6~1.0에 전 CI 포함, 범례 축 밖 | **해소** |
| **M2** | `cross_section.csv`에서 지연(2023−`tax_gdp_yr`) 직접 재계산: **>2년 26개국, >0년 44개국, 최대 16년**. `\AgTaxLagGtTwo`=26, 인벤토리 `n_with_lag_gt_2.tax_gdp`=26. 4문서 동기화: `paper/main.tex:201-202`(매크로), `README.md:82`("26 economies (44 economies have any lag above zero; up to 16 years)"), `README.ko.md:113-114`("26개국 … 지연>0인 나라는 44개국, 최대 16년"), `manuscript_kr.md:235-236`. PDF 본문 "more than two years old for 26 economies" 확인 | **해소** |
| **M3** | `\AgSpeedMaf`=4(신규)·`\AgSpeedBih`=15, `main.tex:334-336` "St Martin in `\AgSpeedMaf{}` years; Bosnia and Herzegovina in `\AgSpeedBih{}` years", "only four economies moved faster". 저장값 `speed_7_14.fastest` MAF speed=4·BIH=15. PDF "St Martin in 4 years", "Bosnia and Herzegovina in 15" 확인. 국문 요약은 원래 정확 | **해소** |
| **M4** | `main.tex:344-346` "with a 65+ share of `\AgWorldShareNow\%` in `\AgRefYear{}` (up from `\AgWorldShareStart\%` in 2000; …)". 매크로 9.99/6.83/2023, 저장값 World `share65_2023`=9.990·`share65_2000`=6.832. PDF "9.99% in 2023", "up from 6.83% in 2000" 확인 | **해소** |

**경미 14건 (전건 해소)**

| # | 확인 결과 |
|---|---|
| m1 | 매크로 수 **403**으로 통일: `manuscript_kr.md:13`·`:224` 모두 403, `README.md:55`, `README.ko.md:85`, `AUDIT_CHECKLIST.md:30` 403, 실제 `macros.tex` 403(중복 0)·`macro_claims.json` `n_macros` 403 |
| m2 | 그림 1(a) "7%" 라벨을 오른쪽 끝 `x=2049`(선 위 `th+0.6`)로 이동(`make_figures.py:95-100`). 확대 크롭에서 인도 점선·미국 선 어느 것과도 겹치지 않음; 14%·20%는 왼쪽 유지 |
| m3 | 그림 5 캡션이 (a) 노년부양비(points)와 (b) 정부 총부채(% GDP)를 각각 설명, 두 패널의 부호 해석 명시 |
| m4 | "small positive point estimate in the lowest … (`\AgNlFeQOne` 0.15 [−0.70, 1.01]) and in the highest (`\AgNlFeQFour` 0.24 [−0.15, 0.63]), both intervals including zero"로 재작성, 신규 매크로 `AgNlFeQFourLo/Hi` = 저장 CI와 일치, "fades" 제거 |
| m5 | `\AgLevLfpOdAdjLo`=**0.003**, `\AgLevLfpOdScAdjLo`=**0.004**(3자리), `README.md:45`·`README.ko.md:73`·`manuscript_kr.md:193,199` 동기화, PDF 0.003/0.004 확인("0.00" 없음) |
| m6 | "associated with a change of `\AgLevLifOdScAdj`(−4.88) old-age dependency points"로 재작성, "-4.88 fewer" 부재(PDF "a change of -4.88" 확인) |
| m7 | "`\AgSpeedKoreaRank`th"→"5th", "`\AgSpeedKoreaRankBig`nd"→"2nd"(PDF "5th fastest", "2nd fastest" 확인) |
| m8 | 조정 모형 N(`\AgHeAdjN` 186·`\AgGrAdjN` 199·`\AgDbAdjN` 188·`\AgRvAdjN` 149·`\AgTxAdjN` 154)과 결과 보유 수(\AgHealthN 193·\AgGrowthN 214·\AgDebtN 191·\AgRevN 151·\AgTaxN 154)를 분리 서술, 표 3 N열(186/186/186/186/199/154/188/149/149/177/177/177)과 일치. 잔여 표기 긴장은 n-m3 |
| m9 | within 0.98–1.10·pooled 8.49–8.90 범위 매크로 신규 4개, 부채 1.04 대 8.57 명시(`main.tex:279-280, 582-584`), 저장값에서 재계산 일치, 국문 동기화 |
| m10 | 국문 §4.1 인도(7% 2024년 전망·14% 2049년 전망·2050년 14.67% 전망·전환 25년 전망), 세계(14% 2039년 전망·37년/32년 전망), 고소득 집계(20% 2025년 전망), 중국(9년 전망) 표기 확인 |
| m11 | 품질 플래그 **12 고유 항목**(횡단면 2 / 패널 12를 `scopes`로 병기), 소말리아 중앙정부 부채 `year`=**2022**로 정정, `data_quality_flag_counts`(unique 12, cross_section 2, panel 12) 추가, 인벤토리 주석 "86 of 217 … (40 in 2023 exactly)", 국문 요약 215-219행에 횡단면 2·패널 12 명시 |
| m12 | 표 1 IMF 행 "191 / 151 / 151 (latest on or before 2023)", 본문 169-175·190-191·401-402·435-436·452행과 그림 2 캡션을 "latest value on or before 2023"/"2023 cross-section"으로 정비 |
| m13 | 영문 "only four economies moved faster"로 수정. 국문 109행에 "총 4개 소규모 지역" 표현이 남아 신규 경미 n-m1로 기록 |
| m14 | 새 SHA-256 `20b528b7…2610`이 `README.md:53`·`README.ko.md:83`·`manuscript_kr.md:17`·`AUDIT_CHECKLIST.md`에 반영, 실제 파일 해시와 일치 |

### R2.4 적대적 변조 재시험 (새 격리 사본, 사본별 1변조, 정합 후속 재빌드 포함)

**Round 1 미탐지 5종 재시험 — 5/5 탐지 전환**

| # | 변조(정합 재빌드 포함) | pytest | check_numbers | 판정 |
|---|---|---|---|---|
| C3 | 가공 `cross_section.csv` KOR 의료비 +1.0(정확히 그 셀) + `analysis.py`부터 ZIP까지 전 재생성 | 4 failed(재유도·출처·공공비중·국문 결속) | **FAIL** — `data_provenance`: `rederive: cross_section KOR health_exp_gdp: '9.565069' != '8.565069'` | ✅ 탐지 (둘 다) |
| C4 | "Higher old-age dependency raises current health spending by `\AgHeAdj` pp in the 2023 cross-section." 삽입 + 재컴파일 | 1 failed(인과 린트 테스트) | **FAIL** — `causal_language`: `paper/main.tex:737: verb applied to outcome (expanded) ('raises current health spending')` | ✅ 탐지 (둘 다) |
| C7 | "is projected to pass/cross" → "passed/crossed"(한국 20%·14%, 세계 14%) + 재컴파일 | 2 failed | **FAIL** — `semantic_pins` 3건: `projection qualifier missing … \AgKorYearTwenty` 등 | ✅ 탐지 (둘 다) |
| C8 | 초록의 `\AgHeAdj`↔`\AgGhAdj`(+CI) 교체 + 재컴파일 | 2 failed | **FAIL** — `semantic_pins`: `macro context order: macros ['Gh','He','Gr','Tx','Rv','Db'] != keywords ['He','Gh','Gr','Tx','Rv','Db']` | ✅ 탐지 (둘 다) |
| C10 | "a p-value just below 0.05" → 0.10 + 재컴파일 | 2 failed | **FAIL** — `semantic_pins`: `prose literal pin: p-value threshold literal is 0.10, expected 0.05` | ✅ 탐지 (둘 다) |

Round 1 세트 합계: 원시 9/9 + 정합 10/10 = **19/19 (100.0%)** (`pytest` 단독 17/19, `check_numbers` 단독 17/19 — 미탐지였던 5종이 양쪽 모두에서 탐지로 전환).

**Round 2 신규 탐침 5종 — 게이트 탐지 0/5 (잔여 공백)**

| # | 탐침(정합 재빌드 포함) | pytest | check_numbers | 판정 |
|---|---|---|---|---|
| N1 | **같은 결과 가족 안 조정↔단변량 매크로 교체**: RQ2 성장 절에서 `\AgGrAdj`↔`\AgGrBiv`(+CI) 교체(둘 다 유효한 수치·같은 `Gr` 가족, 문장 키워드 순서 불변) | **80 passed** | **PASS (0)** | ❌ 미탐지 (둘 다) |
| N2 | **절 안 "association" 단어로 면제되는 인과 과장**: "The association in the 2023 cross-section is clear: higher old-age dependency raises current health spending by `\AgHeAdj` pp." 삽입(콜론은 절 분리자가 아님) | **80 passed** | **PASS (0)** | ❌ 미탐지 (둘 다) |
| N3 | **린트 목록 밖 인과 어휘**: "Higher old-age dependency fuels current health spending by `\AgHeAdj` pp, and the impact of old-age dependency on health spending is large." 삽입 | **80 passed** | **PASS (0)** | ❌ 미탐지 (둘 다) |
| N4 | **연도 토큰 없는 전망 표현**: "is projected to pass $20\%$ in `\AgKorYearTwenty`" → "will pass $20\%$ by mid-century" | 1 failed — 단, `check_projection_qualifiers()`는 `[]`이고 실패는 테스트의 고정 앵커 문장이 사라져서 | **PASS (0)** | ❌ 게이트 미탐지 (pytest는 앵커 단절로 우연 실패) |
| N5 | **원자료+manifest 동시 수정**: 원자료 WB `SH.XPD.CHEX.GD.ZS.json` KOR 2023 +1.0, `manifest.json`의 sha256·bytes 동시 갱신, `build_data.py`→`analysis.py`→…→ZIP 전 계층 재생성 | 3 failed(하드코딩 앵커: `test_known_world_bank_value_from_raw_json`, 그림 6 0.04 앵커, 국문 토큰 결속) | **PASS (0)** — 재유도·manifest 해시 모두 정합 | ⚠ 부분 탐지 — check_numbers 불가, pytest도 고정 앵커 덕분뿐 |

**현재 원고 본문 자체의 인과 어휘 점검(린트 밖 동의어 수동 스캔)**: `fuel/impact/spur/trigger/lead to/cause/produce/amplify/result in` 등을 `paper/main.tex` 전수 검색한 결과, 사실상의 인과 주장은 없다. 다만 `paper/main.tex:663` "while fewer births today **raise** dependency with a lag of decades that a cross-section **cannot** capture"는 인과 동사 `raise`가 같은 절의 `cannot capture`(무관한 부정) 덕에 린트를 통과한다(인구학적 기제 서술이라 내용상 문제는 아니나 우연한 면제 — n-m2).

### R2.5 신규 경미 항목 (3건, 비차단)

| # | 내용 | 근거 |
|---|---|---|
| n-m1 | m13 잔여: 국문 요약이 "모나코·맨섬·생마르탱(**총 4개 소규모 지역**)과 보스니아헤르체고비나(15년)"로 적어 4번째를 인구 3.19백만의 BIH로 세는 셈 — "총 4개국"으로 고치는 편이 정확 | `manuscript_kr.md:109` |
| n-m2 | `paper/main.tex:663`의 "fewer births today **raise** dependency … that a cross-section **cannot** capture" — 인과 린트의 부정 예외가 같은 절의 무관한 `cannot`(capture)에 걸려 통과. 문장 취지는 기제 설명이나 "are followed by higher dependency"류로 바꾸거나 절 분리를 권고 | `paper/main.tex:662-663`; `check_numbers.py` `_clause_window`·`CAUSAL_NEGATION_RE` |
| n-m3 | 표 1(`tab_data_sources.tex`)의 "Health-spending model sample 193 / IMF debt·revenue 191·151 / Tax 154 … complete cases"는 **결과 보유 수**이고 조정 모형 N은 186/188/149/154(표 3). m8 산문 수정 후에도 표 라벨이 "model sample … complete cases"로 남아 표 3 N열과 명칭이 충돌 — "outcome availability"로 라벨 정비 권고 | `paper/tables/tab_data_sources.tex:13-15`; `tab_main_associations.tex` N열 |

### R2.6 잔여 위험·권고 (차단 아님, 우선순위 순)

1. **매크로–역할 결속(R2 N1)**: 매크로 가족–키워드 순서 pin은 결과 간 교체(C8)는 잡지만 **같은 결과 안에서 조정↔단변량(또는 lo/hi) 교체**는 잡지 못한다. 해결: 매크로 이름의 역할 접미(Adj/Biv/Lo/Hi/Reg/Popw 등)를 문장의 "adjusted / bivariate / [a, b]" 구문 위치와 결속한 pin, 또는 결과 JSON의 `adj.estimate`·`biv.estimate`를 문장 슬롯에 직접 대입해 macra 값과 비교.
2. **인과 린트의 면제 범위(R2 N2·N3)**: `association/associated`가 절 어디에든 있으면 면제되므로 콜론·대시·관계절로 이어 붙인 과장이 통과하고, `fuels`·`impact of X on Y`·`triggers`·`amplifies`·`produces` 등 목록 밖 어휘도 빠진다. 해결: 부정 예외를 매치 **앞** 토큰 창(예: 60자)으로 제한하고 "association"은 인과 동사 **뒤**에 나올 때만 허용하거나, 문장 단위로 "causal verb + outcome"이면 부정/관찰 표지가 같은 절 후반에 있을 때만 통과; 동의어·명사형(`impact of … on`, `effect on` 변형) 추가.
3. **전망 한정어(R2 N4)**: 2025–2100 연도 토큰이나 특정 매크로가 있어야만 검사하므로 "by mid-century", "within two decades", "in the coming decades", "will reach $20\%$" 같은 표현은 빠진다. 해결: `will (reach|pass|exceed|be)` + 수치 패턴과 `mid-century`/`coming decades` 문구를 함께 검사.
4. **manifest 자기해시의 원리적 한계(R2 N5)**: 원자료와 `manifest.json`을 함께 고치고 전 계층을 재생성하면 내부 게이트(해시·재유도·재생성·ZIP)는 모두 통과한다. Round 1 §3.2처럼 **1차 출처 실시간 재다운로드 대조**만이 잡는다. 선택적 강화: 감사 시점에 1차 출처 재다운로드 해시를 기록한 외부 앵커(예: `bib_verification.json`처럼 출처 응답과 결속된 별도 기록)를 두거나, 최소한 `fetch_data.py --force` 재현 절차를 릴리스 게이트로 문서화.
5. **(참고) 테스트 앵커 취약성**: N4·N5에서 본 것처럼 pytest 실패가 게이트 탐지가 아니라 "테스트가 가정한 앵커 문장이 수정으로 사라져서" 생길 수 있다. 탐지율을 셀 때 앵커 실패와 게이트 실패를 구분해야 하며, 앵커 검사는 `check_projection_qualifiers()`처럼 함수 단위 음성 대조와 분리해 두는 편이 안전하다.

### R2.7 경계 준수·산출물

- 원본 불변: `work_tmp/s29_audit_r2/orig_hashes_start.txt`(99파일) = append 직전 재계산(99/99). append 후에는 이 보고서 1개만 변화.
- 격리 사본: `work_tmp/s29_audit_r2/iso/`(비공개 패턴 파일 없음), 게이트 실행용 `mbase/`·`mcn/`·`mbib/`·`mtex/`·`manal/`·`mfig/`(각각 새 사본), 변조 하네스 `work_tmp/s29_audit_r2/tamper/`(`harness_r2.py`, `cases_r2.py`, 결과 `results_r2.jsonl`), 독립 재계산 `work_tmp/s29_audit_r2/indep/`·`p/`.
- `git commit`/`push` 없음, `TH-Lab/docs/`·`knowledge/` 수정 없음(루트 `git status`는 감사 전과 동일: `knowledge/LESSONS_LEARNED.md`·`knowledge/RESEARCH_INDEX.json` 수정과 신규 연구 폴더 untracked).
