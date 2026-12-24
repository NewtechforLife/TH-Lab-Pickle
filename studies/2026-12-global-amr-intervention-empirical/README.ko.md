[English](README.md) | 한국어

# 2026-12 — 감시의 사각지대는 어디이며 무엇이 내성을 움직이는가: WHO GLASS·상하수도·예방접종·항생제 사용의 횡단면·패널 실증 분석 (Study 28, S28)

**연구 질문(한 문장)**: 국가 간에 식수·위생 보급률, 소아 예방접종, 보건지출, 항생제 사용은 측정된 혈류감염 항생제 내성과 얼마나 강하게 연관되어 있으며, 감시의 사각지대는 어디이고, 관찰 기반 연관 시나리오로 보급 격차를 메울 때 내성은 얼마나 달라질 수 있는가?

- 저자: TechforHuman (@NewtechforLife) · Independent Researcher
- 연구 폴더: `studies/2026-12-global-amr-intervention-empirical/`
- 연구 유형: **실증(empirical)** 연구 — 공개 1차 데이터(WHO GLASS, World Bank WDI, Our World in Data 미러)
- 상태: **독립 적대적 검증(Round 1)** 종합 7.0/10, 조건부 보류(중대 M1–M4·경미 m1–m14) → 결함 18건 수정과 정합 변조 미탐지 3종(A02·A03·A05) 보강(`audit_response.md`) → **Round 2 독립 재감사 8.6/10, 공개 가능**(치명 0·중대 0; 기존 결함 18건 전건 해소, 신규 경미 R2-N1–R2-N5는 마감본에서 종결, `audit_response.md` §6). 마감본에 대한 3차 재감사·인간 동료심사·출처 차단된 IHME 사망률 자료(HTTP 403)는 미수행

## 폴더 구성

| 경로 | 역할 |
|---|---|
| `src/fetch_data.py` | 공개 원자료 26개 파일 다운로드(WHO GHO OData, World Bank API, OWID CSV), `data/manifest.json`(URL·HTTP 상태·바이트·SHA-256) 작성 |
| `src/build_data.py` | 원자료를 `data/processed/cross_section.csv`, `panel.csv`, `country_coverage.csv`, `data/data_inventory.json`으로 병합(보간·대체 없음) |
| `src/stats_utils.py` | OLS/WLS, HC1/HC3 강건 공분산, VIF, 군집 강건 공분산, 이원 고정효과 제거(within 변환), 제한 3차 스플라인 |
| `src/analysis.py` | 전체 분석 → `results/analysis_results.json` (결정적, 약 2초) |
| `src/build_tables.py` | `paper/macros.tex`, 표 12개, `results/macro_claims.json` 생성 |
| `src/make_figures.py` | 그림 5개(`figures/`, `paper/figures/`에 바이트 동일 사본) |
| `src/verify_bib.py` | 참고문헌 20개 Crossref/Europe PMC 실시간 검증 |
| `src/check_numbers.py` | 수치 감사·주장 해석·PDF 검사·데이터 출처·정적 게이트 G1–G4·ZIP 동일성 |
| `paper/` | 영문 원고(`main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` 18쪽) |
| `tests/` | pytest 시험(저장 수치 독립 재계산, 표 전 셀 검증, 의미 pin) |
| `data/` | 원자료, 매니페스트, 인벤토리, 가공 횡단면·패널·감시 커버리지 표 |
| `manuscript_kr.md` | 국문 요약(쉬운 일상어 결론 포함) |
| `AUDIT_CHECKLIST.md` | 배포 체크리스트 |
| `audit_response.md` | 감사 대응표: Round 1 M1–M4·m1–m14·A02/A03/A05의 조치와 게이트 1:1 매핑, Round 2 결과와 R2-N1–R2-N5 마감(§6)(공개 패키지에서 제외) |
| `independent_verification_report.md` | Round 1·Round 2 독립 적대적 검증 보고서 원문 그대로(공개 패키지에서 제외) |
| `amr_empirical_package.zip` | 공개 패키지(폴더와 바이트 동일) |

## 데이터(공개 1차 자료, 비용 0원)

- **WHO 세계보건관측소(GHO) GLASS**: `AMR_INFECT_ECOLI`(617개 국가-연도, 105개국, 2016–2024), `AMR_INFECT_MRSA`(614, 107개국), `GLASSAMC_TC`(600, 98개국), `GLASSAMC_AWARE`(2,400행, 98개국) — 국가 감시 보고 실측값과 보고된 소비량.
- **World Bank WDI API**(2000–2024, 217개 경제): 기본 식수·기본 위생·기본 손씻기 시설, DTP3·홍역 예방접종, 1인당 보건지출, 1인당 GDP(PPP), 도시화율, 인구, 지역·소득군 메타데이터 — JMP/WUENIC/GHED/국가 통계 기반 추정치.
- **Our World in Data** 그래퍼 CSV: 2024년 GLASS 등록 현황(197개 경제), 국가 AMR 감시체계 유형(186개 경제).
- **수집 실패(인벤토리에 기록)**: IHME GHDx GBD 2019 AMR 부담 국가 CSV(HTTP 403), OWID의 IHME/옥스퍼드 글로벌 AMR 사망 차트(HTTP 403, 재배포 불가). 국가별 사망 추정치는 어떤 회귀에도 쓰지 않았고, 논문에 인용한 글로벌 모델 추정치는 모델 산출물로 명시했다.

## 핵심 발견(모두 저장 결과 기준)

1. **감시 사각지대 [A: 측정된 커버리지]**: 217개 경제 중 110개국(50.69%)만 2016–2024년 WHO GLASS AMR 관측치를 보고하며, 세계 인구의 **30.62%**(24.9억 명, 중국·미국·멕시코 포함)가 보고하지 않는 나라에 산다. 라틴아메리카·카리브해는 42개국 중 11.90%만 보고하고, GLASS-AMC 소비 보고는 유럽·중앙아시아(74.1%)에 집중돼 있다. GLASS 등록률(58.99%)은 실제 보고율보다 훨씬 높다.
2. **통제 전 기울기는 가파르지만, 소득을 통제하면 WASH·예방접종의 독립 연관은 사라진다 [A: 관찰 연관]**: 대장균 3세대 세팔로스포린 내성에 대해 WASH 복합지표 1 SD는 단변량에서 **-12.70** pp이지만, 1인당 GDP·보건지출·도시화·인구를 통제하면 **+2.22** pp가 된다. DTP3는 -6.18 pp에서 +3.93 pp로 바뀐다. 통제 후 계수는 모든 민감도 모형에서 0 근처이거나 양수이며, 조정 스플라인에서도 저보급 구간의 임계는 보이지 않는다. 큰 단변량 기울기는 대부분 소득 기울기다.
3. **항생제 사용량과 구성은 통제 후에도 연관이 남는다 [A: 관찰 연관]**: 총 항생제 소비 1 SD는 +4.42 pp, AWaRe Access 비중 1 SD는 **-4.44** pp의 대장균 3GC 내성과 연관된다(통제 후). 국가·연도 고정효과 패널에서도 MRSA에 대한 Access 비중 연관이 음수로 유지된다(-7.22 pp [−13.55, −0.90]).
4. **관찰 기반 시나리오(인과 아님) [estimate]**: AWaRe Access 최하위 사분위를 중위값으로 올리면 대장균 내성이 -6.32 pp [−11.14, −1.50]와 연관되고, 소비 최상위 사분위를 중위값으로 낮추면 -6.25 pp [−10.88, −1.61]다. 통제된 WASH 시나리오는 0 근처(+4.68 [−6.87, 16.23])지만, 통제하지 않은 시나리오는 -26.68 [−35.17, −18.19]다.
5. **패널(2016–2024, 588개 국가-연도, 102개국)**: 대장균 내성은 어떤 예측변수도 0과 구별되지 않는다. MRSA는 Access 비중만 음수(-7.22 pp)이고, WASH 계수는 양수지만 취약하다(식수 보급의 국가 내 SD 중앙값 0.16 pp).

## 검증 상태 (2026-12-24 기준)

| 항목 | 상태 | 근거 |
|---|---|---|
| 데이터 수집·매니페스트 | **측정 완료(measured)** | 원자료 26개 파일 SHA-256 검증 |
| 분석 파이프라인 | **측정 완료(결정적)** | `python3 src/analysis.py` 재실행 시 `results/analysis_results.json` 바이트 동일(SHA-256 `e2b88a5c…94b1`) |
| 단위 테스트 | **측정 완료** | `python3 -m pytest -q tests` → 78개 통과 |
| 수치 감사 | **측정 완료** | `python3 src/check_numbers.py --json` → PASS(불일치 0): 매크로 534개, 표 12개, 그림 5개, PDF 본문, 산문 숫자, 국문 요약 소수 대조 게이트와 §4.2·§4.3·§4.5 레코드 결속, 인과 어휘 린트, 방향 pin, ZIP 동일성 |
| 참고문헌 | **측정 완료** | 20/20 항목 Crossref·Europe PMC 실시간 대조(`results/bib_verification.json`, checked 날짜 필드 없음) |
| 정적 사전 게이트 G1–G4 | **측정 완료** | 발견 0건 |
| 독립 적대적 검증 | **Round 1·Round 2 완료** | 별도 독립 에이전트가 격리 사본에서 Round 1 수행: 7.0/10, 조건부 보류, 중대 4건·경미 14건, 변조 탐지 17/20 → 전건 수정. 수정에 관여하지 않은 별도 독립검증 에이전트의 Round 2 재감사: **8.6/10, 공개 가능**(치명 0·중대 0, 결함 18/18 해소, 신규 경미 R2-N1–R2-N5 마감), 정합 변조 탐지 8/12. 마감본 3차 재감사 미수행 |
| 사망률 결과(IHME/GRAM 국가별 추정치) | **미실행(출처 차단, HTTP 403)** | 어떤 회귀에도 미사용 |
| 인과효과 | 설계상 **식별 불가** | 모든 추정치는 연관이며 시나리오는 관찰 기반 |

근거 등급: [A] 1차 자료·저장 결과에서 검증, [estimate] 모델 기반 해석, [해석] 해석, 미확인.

## 재현 (이 폴더에서)

```bash
python3 src/fetch_data.py --force        # 원자료 재다운로드(네트워크, 비용 0)
python3 src/build_data.py                # 가공 표·인벤토리
python3 src/analysis.py                  # results/analysis_results.json
python3 src/build_tables.py              # 매크로 + 표 12개
python3 src/make_figures.py              # 그림 5개
cd paper && tectonic -X compile main.tex && cd ..
python3 src/verify_bib.py                # 참고문헌 실시간 검증(네트워크)
python3 src/build_package.py             # amr_empirical_package.zip
python3 -m pytest -q tests               # 시험 78개
python3 src/check_numbers.py --json      # PASS (0 mismatches)
```

## 알려진 한계

- 관찰 연구다: 역인과와 누락 변수(병원 감염관리, 진단 역량, 민간 항생제 판매, 축산 사용, 국가 내 불평등)를 배제할 수 없다.
- 결과는 일상 감시 보고이며, 혈액배양 검사·보고 강도가 국가마다 달라 소득·지역과 상관된다. 횡단면은 보고 국가만의 선택 표본이다.
- 1인당 GDP와 보건지출의 상관이 매우 높다(r = 0.93, VIF 9.78·8.13). 두 통제변수의 개별 계수는 해석할 수 없다.
- GLASS-AMC 표본은 유럽·중앙아시아에 치우쳐 있다(73개국 중 29개국).
- WASH 보급의 국가 내 변동이 매우 작아 패널은 WASH를 제대로 검정할 힘이 없다.
- 국가별 AMR 사망 결과는 분석하지 못했다(출처 접근 차단, HTTP 403).
- 시나리오는 연관이 국가 내 변화에도 성립하고 선형/스플라인 형태가 맞다고 가정한다. 정책 예측이 아니다.
- 예측변수 9개·결과 3개에 걸친 다중비교 보정을 하지 않았으므로 경계선 구간의 유의성은 약한 근거다.

## AI 활용 공시

이 연구는 저자의 지시 아래 AI 에이전트의 보조로 수행되었습니다(데이터 수집, 구현, 분석, 그림, 표, 초안 작성, 수치 검증). 저자는 결과와 한계를 검토하고 내용에 전적으로 책임을 집니다.
