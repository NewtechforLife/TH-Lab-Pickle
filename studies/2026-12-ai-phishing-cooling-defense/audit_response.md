# 제3자 독립검증 대응 기록 — Study 22 (2026-12-ai-phishing-cooling-defense)

**대응일**: 2026-12-23 (KST)
**대상 보고서**: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-22 Round 1: 종합 **8.0/10**, **조건부 보류** — 치명 0건, 중대 1건 M-1, 경미 5건 m-1~m-5; 2026-12-23 Round 2 재감사: **9.4/10**, **공개 가능** — 치명 0·중대 0·미해소 0, 신규 경미 N-1·N-2). 이 보고서 파일 원문은 **수정하지 않고 그대로 보존**했으며, 이 문서는 그에 대한 수정 내역과 재검증 증거만 기록한다.
**범위**: Round 1의 M-1, m-1~m-5 전건 수정·로컬 재검증 완료(§1–7). 별도 독립검증 에이전트의 Round 2 재감사에서 전건 해소가 확인되고 **9.4/10, 공개 가능** 판정을 받았다. Round 2의 신규 경미 N-1·N-2를 마감하고 Round 2 상태를 전 문서·색인에 동기화했으며(§8), 이후 `docs/` 게시와 `git commit`/`git push`로 Study 22를 라이브 배포했다. 마감본에 대한 3차 재감사는 하지 않았다(`TH-Lab/AGENTS.md` 규칙 5).

## 1. 한 눈에 보는 해소 현황

| 항목 | 내용 | 상태 | 주요 수정 위치·증거 |
|---|---|---|---|
| **M-1** (중대) | P4 절감 비율 "약 15%"와 잔여 피해 기준 25.9%의 혼동, `ratio 1.1509` 미정의 | **해소** | `manuscript_kr.md` 85행·결론 넷째, `paper/main.tex` 초록·P4 결과 단락, `README.md`·`README.ko.md`; 새 매크로 `\CoolRedResidPct`(25.9)·`\CoolRedRatioPct`(15.1), `\CoolRedRatio`=1.1509의 정의 명시. 수치는 변경 없음 |
| **m-1** (경미) | `verify_theory.py`의 벽시계 `seconds` 저장이 재현 순서에 따라 ZIP 게이트를 깨뜨림 | **해소** | `src/verify_theory.py`에서 `seconds` 저장 제거(콘솔 출력만 유지) → 재실행 2회 `results/theory_verification.json` 바이트 동일. `README.md`·`README.ko.md` 재현 순서를 `build_package.py` → `check_numbers.py`로 통일 |
| **m-2** (경미) | `p1_ca100` 부동소수점 동률(`3.55e-15`)로 `enters=True`, 비진입 행 `z*` 열 표기 | **해소** | `src/theory.py` `ENTRY_TOL = 1e-9`·`attack_enters > ENTRY_TOL`; `src/experiments.py` `_attack_theory`가 `enters`/`z_star`(비진입 0)·`z_cond` 반영; 표 캡션 각주. 80개 part `--force` 재실행·재병합, `verify_theory.py` 동률 회귀 검사 +13 |
| **m-3** (경미) | `θ≥1` 선언과 `θ=0.6`(p3_theta06)·`θ=0.9`(ALT2) 평가점 불일치 | **해소** | `paper/main.tex`·`manuscript_kr.md`·`src/theory.py` 정의역을 `θ>0`(1이 기준, >1 취약, <1 저취약)으로 일반화; `src/formula_claims.py` ALT2 `theta=0.9→1.1`(모든 평가점 `θ≥1`) |
| **m-4** (경미) | 국문 결론 P2 단정("급박함이 빨리 식을수록 짧다")·`c` 용어("사회적 비용") | **해소** | `manuscript_kr.md` 결론 둘째: `ln(Ap0κ/c)>1`(τ*>1/κ) 조건과 `κ<0.1359` 반대 방향 명시, `c`를 "단위 시간당 마찰 비용"으로 정정(`c/κ`) |
| **m-5** (경미) | "at $c_a$ just above $c_a^{\rm crit}$ profit is −1.333"(실제 `c_a=120`), `z*=0.33` 자릿수 | **해소** | `paper/main.tex` 모형·결과 P1 단락을 `c_a=120`으로 명시하고 비진입(`z*=0`, 조건부 최대화 `0.3333`) 표현; `build_tables.py` `CoolZstarHigh` `f2→f4`(0.3333) |
| **N-1** (Round 2 신규·경미) | 비진입 조건의 "maximised profit" 용어·`attack_profit` docstring 불일치 | **해소** | `src/theory.py` `attack_profit` docstring을 "conditional maximised attacker profit ... before the option to stay out"으로 정정; `paper/main.tex` 모형·결과 P1 단락을 "conditional maximised profit (before the option to stay out)"으로 명시하고 `c_a=120`의 선택 이익이 `0`임을 밝힘; P1 표 각주에 `\Pi^\star` th. 열이 선택 이익 `\max\{0,\Pi^\star(c_a)\}`이며 조건부 최댓값이 음수일 수 있음을 명시. 수치·결과 변경 없음 |
| **N-2** (Round 2 신규·경미) | `audit_response.md`의 "바뀐 조건은 `p1_ca100` 하나뿐" 서술이 m-2의 표시 `z*` 변경 범위를 축소 | **해소** | §2 m-2 영향 확인과 §7 문구를 "측정값·핵심 이론값이 바뀐 조건은 `p1_ca100` 하나이며, 비진입 7개 행(ca105·ca120·ca160·ca240·L400·cap25·cf55)의 표시 `z*`도 조건부 해에서 `0.0000`으로 정정됨"으로 정교화 |

공통 교훈은 `TH-Lab/knowledge/LESSONS_LEARNED.md`에 **L-145**(결정적 산출물에 벽시계 필드 저장 금지), **L-146**(상대 절감률의 기준 명시·요약 결론에 정리 조건 승계), **L-147**(밖 선택지 포함 이익과 조건부 최댓값을 구분해 표기·docstring에 반영)로 선별 반영했다. 일회성 문구·숫자 수정은 교훈에서 제외했다.

## 2. 항목별 상세

### M-1 (중대) — P4 절감 비율 표현 불일치·미정의

- **사실 확인** (mpmath·직접 계산, 독립검증 보고서와 일치):
  - 기준 피해 `237.0`, 물 채우기 잔여 피해 `R*=64.582882`, 균등 배분 잔여 피해 `R_unif=87.187428`.
  - **잔여 피해 기준 감소율**: `1 − 64.5829/87.1874 = 25.926%` → 잔여 피해가 25.9% 더 적음.
  - **기준 피해 대비 절감량 기준**: `172.417118` 대 `149.812572`, 비 `1.150886` → 절감량이 15.1% 더 큼.
- **고친 위치**:
  1. `manuscript_kr.md` 연구목적 4(85행 부근): "잔여 피해 기준으로 25.9% 더 적고, 기준 피해 237.0 대비 절감량 기준으로 172.4171 대 149.8126으로 15.1%(1.1509배) 더 크다"로 두 기준을 분리.
  2. `manuscript_kr.md` 결론 넷째: "남는 피해가 25.9% 더 적었습니다(64.6 대 87.2). 기준 피해 237.0 대비 줄인 양은 172.4 대 149.8로 15.1% 더 컸습니다."로 정정("약 15% 더 줄였다" 삭제).
  3. `paper/main.tex` 초록: "`reduction ratio 1.1509`" → "기준 피해 $\CoolBaseline$ 대비 절감량 $\CoolRedTier$ 대 $\CoolRedUnif$ (절감량 비 $\CoolRedRatio$, 즉 $\CoolRedRatioPct\%$ 더 절감), 잔여 피해는 균등 배분보다 $\CoolRedResidPct\%$ 적음"으로 정의.
  4. `paper/main.tex` P4 결과 단락: "a reduction of … (ratio …)" → "Relative to the baseline harm …, the harm saved is … a saving ratio of … (…% more harm saved than uniform); equivalently, the residual harm is …% lower than R_unif"로 정의.
  5. `README.md`·`README.ko.md` 핵심 수치 P4 행: 잔여 피해 25.9% 감소와 절감량 비 1.1509(15.1% 더 큼)를 함께 표기.
  6. `src/build_tables.py`: `derived()`에 `RedResidPct = 100(1−R*/R_unif)`, `RedRatioPct = 100(RedRatio−1)` 추가, 매크로 `\CoolRedResidPct`(f1 → 25.9)·`\CoolRedRatioPct`(f1 → 15.1) 방출.
- **회귀 테스트**: `tests/test_cooling.py::test_m1_relative_reduction_measures_are_distinct` (두 지표가 25.926/15.089로 구분됨, 매크로 값과 국문 요약 표기 확인).
- 수치는 바꾸지 않았고 문구·정의만 정정했다.

### m-1 (경미) — 재현 순서에 따라 ZIP 바이트 동일성 게이트 실패

- **원인**: `src/verify_theory.py`가 묶음별 벽시계 `seconds`를 `results/theory_verification.json`에 저장했다. 이 파일은 결정적 배포물 ZIP에 들어가 바이트 비교되므로, `verify_theory.py`를 다시 돌리면 타이밍 값이 바뀌어 ZIP 게이트가 실패했다.
- **근본 수정**: `src/verify_theory.py` `main()`에서 최상위·묶음별 `seconds` 키를 **저장하지 않도록** 변경(경과 시간은 콘솔에만 출력). 이제 재실행이 파일을 같은 바이트로 다시 쓴다.
  - 확인: `verify_theory.py` 2회 연속 실행 후 `results/theory_verification.json` SHA-256 동일 `b9561574377327d2292afc1b50e0037c7c3d40e28ec8c802f1af7bfe39a9b594`.
  - 문서 통일: `README.md` 재현 순서를 `README.ko.md`와 같이 `… → build_package.py → check_numbers.py`로 통일(패키징이 마지막 변경 단계).
- **회귀 테스트**: `tests/test_cooling.py::test_m1_theory_verification_json_has_no_wall_clock_field` (`seconds` 키 부재 확인).

### m-2 (경미) — `p1_ca100` 부동소수점 동률 처리와 비진입 행 `z*` 표기

- **원인**: `ca=100.0`(정확히 `ca_crit`)에서 `Π*`는 수학적으로 0이지만 부동소수점 반올림으로 `raw_profit=3.5527e-15`가 나와 `raw_profit > 0.0`이 `enters=True`가 되었다.
- **수정**:
  1. `src/theory.py`: `ENTRY_TOL = 1e-9` 도입, `attack_enters(...)`를 `attack_profit(...) > ENTRY_TOL`로 변경(명제 1 "`c_a<c_a^{crit}`일 때만 진입"과 일치). `attack_profit`은 조건부 이익식 값을 그대로 반환(음수·0 표시용).
  2. `src/experiments.py` `_attack_theory`: `enters = th.attack_enters(...)` 사용. `z_star`는 비진입 시 `0.0`, 조건부 최대화 해를 별도 `z_cond`로 저장. `hyper.enters`·`hyper.z_used`도 0.
  3. `src/build_tables.py` P1 표: 비진입 행은 `z*=0.0000`으로 표시하고 캡션 아래 각주에 "비진입 행 `z*=0`, 정확히 `c_a=c_a^{crit}`인 동률은 비진입이며 조건부 최대화 `min{1,ηL/c_a}`는 선택되지 않음"을 명시. `p1_ca100` 행은 `entry no`, 이론·모의 성공률·이익 모두 `0.0000`.
  4. `src/verify_theory.py`: `g1_attack_routes`의 진입 플래그 검사를 `raw > th.ENTRY_TOL`로 동기화. `g1_entry_boundaries`에 내부 임계 5세트(동률 profit<ENTRY_TOL·`attack_enters=False` 2검사씩)와 상한 영역 3세트(동률 비진입 1검사씩) 회귀 검사 추가 → **1280→1293검사**.
  5. 80개 part 전부 `--force`로 재실행·재병합(코드 해시 변경 반영). 병합 JSON SHA-256은 `02e9d90a…e483d7` → **`820cd77f2d92711a559fe6ab0f314053cd6536a78052052a6b5a53c2fafa20d7`**로 바뀌었고, `--force` 2회 재실행 바이트 동일, `--check` provenance problems 0.
- **영향 확인**: 측정값·핵심 이론값이 바뀐 조건은 `p1_ca100` 하나(비진입 처리)이며, 비진입 7개 행(ca105·ca120·ca160·ca240·L400·cap25·cf55)의 표시 `z*`도 조건부 해에서 `0.0000`으로 정정됨(Round 2 N-2 반영). P1 최대 편차 `0.00030`(이익 `0.151`)는 `p1_cap15`에서 나오므로 불변.
- **회귀 테스트**: `test_m2_tie_at_entry_threshold_stays_out`, `test_m2_nonentry_rows_show_zero_intensity` (결과 JSON·표 행까지 확인).

### m-3 (경미) — 취약성 배수 θ 정의역 불일치

- **수정**:
  1. `paper/main.tex` 모형 절: "$\theta\ge 1$ a vulnerability multiplier" → "$\theta>0$ a vulnerability multiplier ($\theta=1$ the baseline group, $\theta>1$ more vulnerable and $0<\theta<1$ less vulnerable)".
  2. `manuscript_kr.md` 연구목적 3: "$\theta$($\theta\ge1$)" → "$\theta>0$(1이 기준 계층, 1보다 크면 더 취약, 1보다 작으면 저취약)".
  3. `src/theory.py`: 모듈 docstring·`Params.theta` 주석을 `θ>0` 정의역으로 정정(대수는 변경 없음).
  4. `src/formula_claims.py`: ALT2의 `theta=0.9` → `1.1`(세 평가점 모두 `θ≥1`, 정의역 `θ>0` 안). 문서 문자열에 정의역 명시.
  5. `p3_theta06`(θ=0.6)은 정의역 `θ>0` 안의 "저취약 계층" 평가점으로 유지.
- **회귀 테스트**: `test_m3_theta_domain_declaration_matches_evaluation_points` (기준·formula claim 평가점 `θ≥1`, `0<θ<1`에서 전환 금액 `∝1/θ` 확인).

### m-4 (경미) — 국문 결론 P2 방향 단정·‘사회적 비용’ 용어

- `manuscript_kr.md` 결론 둘째 단락을 다시 썼다:
  - "최적 기다림이 감쇠율의 역수($1/\kappa$)보다 길 때, 즉 $\ln(Ap_0\kappa/c)>1$일 때에는 급박함이 빨리 식을수록($\kappa$가 클수록) 기다리는 시간이 짧아집니다. 기준 설정($\kappa=1.2$)이 그 경우입니다. 다만 감쇠가 아주 느려 $\kappa<0.1359$이면 방향이 반대로 바뀌어, 급박함이 빨리 식을수록 기다림이 오히려 길어집니다." — 명제 2의 비단조 조건과 부호 경계를 결론에 명시.
  - "확인할 시간이 쌓이는 비율($\beta$)이 클수록도 $\kappa$가 커져 같은 조건에서 기다림이 짧아집니다."
  - "그때 남는 피해는 단위 시간당 마찰 비용 $c$를 감쇠율 $\kappa$로 나눈 값($c/\kappa$)입니다." — `c`를 총 사회비용 `C(τ)`와 혼동하지 않도록 정정(`H*=c/κ`는 그대로 옳음).
- **회귀 테스트**: `test_m4_korean_conclusion_carries_the_p2_condition_and_c_definition`.

### m-5 (경미) — 사소한 문구·반올림

- `paper/main.tex` 모형 P1 문단: "$c_a$ just above $c_a^{\rm crit}$ profit is $\CoolProfitHigh$" → "at $c_a=120$ (just above $c_a^{\rm crit}=\CoolCacrit$) the maximised profit is $\CoolProfitHigh$ and the attacker stays out".
- `paper/main.tex` 결과 P1 문단: "at $c_a=120$ the maximised profit is $\CoolProfitHigh$, so the attacker stays out with $z^{\star}=0$ (the conditional maximiser $\eta L/c_a$ is $\CoolZstarHigh$)." — m-2의 비진입 `z*=0` 표기와 일치.
- `src/build_tables.py`: `CoolZstarHigh` 형식 `f2` → `f4` → **0.3333**(다른 곳의 4자리 표기와 일치).
- **회귀 테스트**: `test_m5_profit_high_is_stated_at_ca_120_with_four_decimals`.

## 3. 함께 갱신한 상태 기록(정직성 유지)

- `paper/main.tex` 초록·§6 Honest status: "제3자 독립검증 미수행" → "1차 독립검증 수행·지적 사항 수정·대응 기록, 2차 재감사와 인간 동료심사는 미수행".
- `manuscript_kr.md` 상단 상태·검증 수치: 1차 독립검증 8.0/10(조건부 보류, M-1·m-1~m-5) → 전건 수정·`audit_response.md` 기록, 2차 재감사 대기; 검증 수치 `14묶음·1293검사`, `테스트 49개 통과`, `매크로 173개`, 새 병합 JSON SHA `820cd77f…fafa20d7`로 갱신; 결론 마지막 문단도 같은 상태로 정정.
- `README.md`·`README.ko.md`: 상태 줄·검증 상태 표(1차 독립검증 8.0/10 행, 2차 재감사 대기)·핵심 수치 P4·재현 순서·한계절·폴더 구성(`independent_verification_report.md`, `audit_response.md`) 갱신.
- `AUDIT_CHECKLIST.md`: Independent verification 항목을 1차 완료·전건 수정·2차 대기로 갱신, 테스트 49개, 교훈 L-145–L-146·다음 번호 L-147 반영.
- `TH-Lab/knowledge/RESEARCH_INDEX.json` S22: 검증 수치(1293검사·49 tests·173 macros·새 SHA), 한계절, `validation.measured`에 1차 독립검증 항목 추가, `validation.not_run`·`open_gaps`를 "수정본 2차 재감사 대기"로 갱신, `artefacts`에 `independent_verification_report.md`·`audit_response.md` 추가, `updated` 2026-12-23.
- `paper/main.tex` 수정으로 `results/bib_verification.json`의 `main_tex_sha256`을 `src/verify_bib.py`(live) 재실행으로 갱신.
- `independent_verification_report.md` 원문, `TH-Lab/docs/`, git 히스토리는 건드리지 않았다.

## 4. 공통 교훈 (`TH-Lab/knowledge/LESSONS_LEARNED.md`)

일회성 문구·수치 수정은 제외하고 다른 연구에도 적용되는 두 가지를 추가했다(마지막 번호 L-144 → **L-146**).

- **L-145** — 해시·패키지·바이트 비교에 들어가는 결과 파일에는 결정적 필드만 저장한다. 벽시계 시간(`seconds`)은 콘솔에만 출력하고 JSON에 쓰지 않으며, 재현 순서 문서는 패키징을 마지막 변경 단계로 통일한다.
- **L-146** — 상대 절감률은 기준(분모)을 함께 밝힌다. 같은 비교가 "잔여 피해 25.9% 감소"와 "기준 대비 절감량 15.1% 증대"처럼 두 기준에서 다른 백분율이 되므로 둘을 라벨과 함께 병기해 매크로로 방출하고, 쉬운 말 결론은 명제의 조건·부호 경계·기호 정의를 그대로 승계한다.

## 5. 재검증 파이프라인 결과 (로컬 완결)

| 단계 | 명령 | 결과 |
|---|---|---|
| 실험 강제 재실행 1·2회 | `python3 src/experiments.py --force --workers 4 && python3 src/experiments.py --merge` ×2 | **PASS — 80조건**, 바이트 동일. 병합 JSON SHA-256 `820cd77f2d92711a559fe6ab0f314053cd6536a78052052a6b5a53c2fafa20d7`; `--check` → `provenance problems: 0` (이후 N-1 docstring 정정으로 코드 해시가 바뀌어 마감본에서 다시 2회 재실행 → `b71a92e2…b5e3fe9e9`, §8) |
| 이론 독립경로 검증 | `python3 src/verify_theory.py` | **PASS — 14묶음, 1293검사, 실패 0, 최대 잔차 8.333e-07** (동률 회귀 +13검사). 2회 연속 실행 `results/theory_verification.json` SHA-256 `b9561574…39a9b594` 동일(벽시계 필드 없음) |
| 참고문헌 실시간 검증 | `python3 src/verify_bib.py` (live) | **PASS — 36/36 일치(arXiv 28·DOI 8), 인용 36, 오류 0**; `main_tex_sha256` 갱신 |
| 표·그림 재생성 | `python3 src/build_tables.py && python3 src/make_figures.py` | 매크로 **173개**(+`\CoolRedResidPct`, `\CoolRedRatioPct`), 표 10개, 그림 4개 |
| Tectonic 빌드 | `.tools/tectonic -X compile main.tex` (paper/) | **PASS — 17쪽, 경고 0, Overfull/Underfull 0** (환경 Fontconfig 안내만). `paper/main.pdf` SHA-256 `5f54204d8d01569875d0aff2d22fbf88639b32a978afc311384e5036bcd243af` |
| 수치 감사 | `python3 src/check_numbers.py --json` (live) | **PASS (0 mismatches)** — 매크로 173/주장 173, 재생성 변경 0, 수식 주장 23/23, 산문 수 불일치 0, PDF 17쪽, 표 10/10, 그림 4/4, G1–G4 발견 0, part provenance 0, ZIP 바이트 동일성 0 |
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 49 passed** (기존 42 + 감사 회귀 7) |
| 패키지 | `python3 src/build_package.py` | ZIP 재빌드 — **125 엔트리**(기존 124 + `audit_response.md`; `independent_verification_report.md`는 제외), `zipfile.testzip() is None`, 정렬·고정 시각, 전 엔트리 폴더 파일과 바이트 동일 |
| 저장소 감사 | `python3 platform/audit_repo.py` | **AUDIT PASS** — 전 스터디 테스트 PASS, INDEX 스키마 OK, docs 검증 OK, G1–G4 0, 개인정보·절대경로 스캔 0 |
| 2차 독립 재감사 | 별도 독립검증 에이전트, 2026-12-23, 격리 사본 | **Round 2 완료 — 9.4/10, 공개 가능**(치명 0·중대 0·미해소 0, 기존 m-1~m-5 전건 해소 확인, 신규 경미 N-1·N-2 → §8에서 마감) |

## 6. 산출물 경로

- 개정 원고(영문): `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/paper/main.tex`
- 개정 PDF(17쪽): `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/paper/main.pdf`
- 국문 요약: `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/manuscript_kr.md`
- 대응 기록(이 문서): `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/audit_response.md`
- 패키지 ZIP: `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/phishing_cooling_package.zip`
- 보존된 검증 보고서(원문 무수정): `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/independent_verification_report.md`
- 갱신된 교훈: `TH-Lab/knowledge/LESSONS_LEARNED.md` (L-145–L-146)
- 갱신된 색인: `TH-Lab/knowledge/RESEARCH_INDEX.json` (S22 항목)

## 7. 남은 사항·검증 한계

- **2차 독립 재감사(Round 2)**: 2026-12-23 별도 독립검증 에이전트가 격리 사본에서 수정본을 재감사해 **9.4/10, 공개 가능**(치명 0·중대 0·미해소 0, 신규 경미 N-1·N-2)으로 판정했다. N-1·N-2를 마감하고 상태를 동기화했다(§8).
- **N-1·N-2 마감본에 대한 3차 재감사는 미수행**이다(별도 독립검증 에이전트 몫, 규칙 5).
- 사람 동료심사, 실제 금융·피싱 현장 로그 실험, LLM·인간 피험자 실험은 여전히 미수행이며 모든 수치 검사는 저자 측 검증이다.
- 실험 결과 JSON(`results/cooling_results.json`)과 파트 80개는 m-2 수정(동률 처리)과 코드 해시 변경으로 `--force` 재실행·재병합했고, 측정값·핵심 이론값이 바뀐 조건은 `p1_ca100` 하나이며, 비진입 7개 행(ca105·ca120·ca160·ca240·L400·cap25·cf55)의 표시 `z*`도 조건부 해에서 `0.0000`으로 정정됐다. N-1 docstring 정정으로 코드 해시가 다시 바뀌어 마감본에서 `--force` 2회 재실행·재병합했고, 병합 JSON SHA-256은 `b71a92e2d62ce580796a6911e7f4c88cf9f6c2f98db4e4ed54287c5b5e3fe9e9`이다(§8).
- `TH-Lab/docs/` 게시와 `git commit`/`git push`로 Study 22를 라이브 배포했다(§8).

## 8. Round 2 — 2차 독립 재감사 결과 반영과 N-1·N-2 마감 (2026-12-23)

**대응 대상**: `independent_verification_report.md`의 `## Round 2 — 수정본 제2차 독립 재감사 (2026-12-23)` 절(별도 독립검증 에이전트, 종합 **9.4/10** — 치명 0·중대 0·미해소 0, **공개 가능**, 신규 경미 2건 N-1·N-2).

| 항목 | 내용 |
|---|---|
| 재감사 판정 | **9.4/10**(Round 1 8.0/10 대비 +1.4), 치명 0·중대 0, m-1~m-5 전건 해소 확인, 신규 경미 2건(N-1·N-2, 문서·주석 정합성, 수치·수학 무관) — 공개 차단 사유 0 |
| N-1 마감 | `src/theory.py` `attack_profit` docstring을 "Maximised attacker profit per target Pi*(ca) (0 if the attacker stays out)" → "Conditional maximised attacker profit per target Pi*(ca) before the option to stay out ... The chosen payoff is max(0, Pi*(ca)) (0 if the attacker stays out)"로 정정하고 `attack_enters` docstring도 조건부 최댓값 기준으로 맞춤. `paper/main.tex` 모형·결과 P1 단락을 "conditional maximised profit (before the option to stay out)"으로 명시하고 `c_a=120`에서 선택 이익이 `0`임을 밝힘. `src/build_tables.py`의 P1 표 각주에 `\Pi^\star` th. 열이 선택 이익 `\max\{0,\Pi^\star(c_a)\}`이며 조건부 최댓값이 음수일 수 있음(`-1.333`, `c_a=120`)을 명시. 수치·결과 변경 없음 |
| N-2 마감 | m-2 영향 확인(§2)과 §7 문구를 "측정값·핵심 이론값이 바뀐 조건은 `p1_ca100` 하나이며, 비진입 7개 행(ca105·ca120·ca160·ca240·L400·cap25·cf55)의 표시 `z*`도 조건부 해에서 `0.0000`으로 정정됨"으로 정교화 |
| O-1 상태 동기화 | `paper/main.tex` 초록·§6 Honest status(P1 관련 문구 포함), `README.md`, `README.ko.md`, `manuscript_kr.md` 상단·결론 마지막 문단, `AUDIT_CHECKLIST.md`, `audit_response.md`, `knowledge/RESEARCH_INDEX.json` S22에 "Round 1 8.0/10 조건부 보류→전건 수정, Round 2 9.4/10 공개 가능(N-1·N-2 마감), 마감본 3차 재감사·인간 동료심사·현장 로그/LLM 실험 미수행"을 일관되게 반영 |
| 코드 해시·실험 | N-1의 docstring 정정으로 `src/theory.py` 해시가 바뀌어(코드 해시 `bfcff001b18859e3dac66dae87f8aee9772a346fb2162c686bb4795a1ba1a98f`) 80개 part를 `--force --workers 4`로 2회 재실행·재병합 → 병합 JSON SHA-256 **`b71a92e2d62ce580796a6911e7f4c88cf9f6c2f98db4e4ed54287c5b5e3fe9e9`**(2회 바이트 동일, `--check` provenance problems 0). 측정값·핵심 이론값은 m-2 이후 값과 동일 |
| 재빌드·재검증 | `src/verify_theory.py` 14묶음 1293검사 0실패(최대 잔차 8.333e-07, `theory_verification.json` SHA-256 `b9561574…39a9b594` 불변) → `src/build_tables.py`(매크로 173, 표 10)·`src/make_figures.py`(그림 4) → `src/verify_bib.py` live 36/36 일치·인용 36·오류 0, `main_tex_sha256` `c416e14a…98e6dcd0` 갱신 → Tectonic 17쪽 무경고(`paper/main.pdf` SHA-256 `f0d51e8afc0b243ecaf6186b78e6ee1ca09d7f552dfc207a37f4c39ca899fbae`) → `src/build_package.py` ZIP 125 엔트리 재빌드 → `src/check_numbers.py --json` PASS(불일치 0, G1–G4 0, ZIP 바이트 동일성 0) → `python3 -m pytest -q tests` 49 passed |
| 라이브 배포 | `platform/publish_study.py --id S22 --nav-ko "피싱 냉각" --nav-en "Phishing" --footer-label "Phishing"`으로 `docs/papers/ai-phishing-cooling-defense.html`·`docs/index.html`·`docs/sitemap.xml`·`docs/assets/` 게시, `docs/validate_site.py --strict` 오류 0·경고 0, `platform/audit_repo.py` AUDIT PASS, `NewtechforLife/TH-Lab-Pickle` `main` 커밋·푸시 및 GitHub Pages `built` 확인 |
| 남은 한계(정직 표기) | N-1·N-2 마감본에 대한 3차 재감사, 인간 동료심사, 실제 금융·피싱 현장 로그·LLM·인간 피험자 실험 미수행 |
