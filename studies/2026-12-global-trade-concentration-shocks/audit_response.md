# Study 32 (S32) — Round 1 독립검증 대응서 (audit_response.md)

- **검증 보고서**: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-25; Round 1 판정 8.0/10, 조건부 보류 — 중대 1건 M1, 경미 4건 m1–m4)
- **보고서 원문 불변 확인**: SHA-256 `0c38cd47686030893adcb52b39cef8945a1bf9c36fbf46e192367b46b8c079b3` — 원문을 수정하지 않았다.
- **조치일**: 2026-12-25 (KST). 이 파일은 `build_package.py`의 `EXCLUDE_NAME`에 있어 공개 패키지 ZIP·게이트 상태를 바꾸지 않는다.
- **경계**: `TH-Lab/docs/`·`git commit`/`push` 없음. Round 2 재감사는 별도 제3자 에이전트가 수행(자가 재감사 없음).

---

## 1. 조치 요약

| 구분 | 항목 | 결과 |
|---|---|---|
| 중대(M) | M1 | **1/1 수정** (요약 문서 4곳 + RESEARCH_INDEX) |
| 경미(m) | m1, m2, m3 | **3/3 수정** |
| 게이트 보강 | m4 (§7.3 국소 공백) | G4 표 행–매크로 패밀리, G7 `has_core_complete_2022` 재유도, G3/G8 `p < 0.001` 조판, G11 문서 수치 레코드·방향어–부호 결속 + 음성 대조 테스트 6건 |
| 상태 문구 | README·README.ko·manuscript_kr·AUDIT_CHECKLIST·RESEARCH_INDEX S32 | Round 1(8.0/10, 조건부 보류 → 수정 완료, 2차 재감사 대기) 기준으로 갱신 |
| 공통 교훈 | `knowledge/LESSONS_LEARNED.md` | **L-230–L-232** 3건 추가 |
| 전체 게이트 | build_tables → Tectonic → verify_bib → build_package → pytest → check_numbers → audit_repo | **전건 PASS** |

### 해시 전/후

| 산출물 | 조치 전 | 조치 후 |
|---|---|---|
| `results/analysis_results.json` | `87657ceac92012de5a7f72cf2ccbd18d128a204436d99939a9afc13acd558af4` | **불변** (같은 해시) |
| `independent_verification_report.md` | `0c38cd47686030893adcb52b39cef8945a1bf9c36fbf46e192367b46b8c079b3` | **불변** |
| `data/raw/` 26파일, `data/manifest.json` | — | **불변** |
| `src/analysis.py` | — | **불변** |
| `paper/macros.tex` | `bb7a04e8…` (1,278 매크로) | **불변** (`build_tables.py` 재실행 바이트 동일) |
| `results/macro_claims.json` | `8d18e36a…` | **불변** |
| `paper/main.tex` | `b72603a7…` | `72f6660eff75fc5c8444f194bc303ff14b831ff80776b5f7c92b864e65196e47` |
| `paper/main.pdf` | `039538e0…` (701,620 B, 16쪽) | `eccb9af6aa7229704daff08b6f369b68addea89a67db5ca279f0f2046db1ffca` (701,623 B, 16쪽, 경고 0) |
| `results/bib_verification.json` | `cab26399…` | `81d32ca69bebcb7776068a3bb1eda3971f861df2fd59b2bf00de768c8bec7ce7` (`inputs.main_tex_sha256` = 현행 `main.tex`) |
| `global_trade_concentration_package.zip` | `24fe185e…` (5,639,732 B, 90엔트리) | `0c0f404bf0fbc381dbd4510589387354928e4fe79f72d6d897c97ba6ab972755` (5,649,880 B, 90엔트리, `testzip()` None) |
| `src/check_numbers.py` | — | `f06f9de300275dbff46c3e11f948f202b688ec15d4920e4d76a9fde9567863d9` |
| `tests/test_semantic_pins.py` | 5 테스트 | 11 테스트 (음성 대조 6건 추가; 전체 스위트 36 → 42) |

---

## 2. 중대 결함 M1

**내용**: README.md(39–40행)·README.ko.md(35행)·manuscript_kr.md(40–41행)·`RESEARCH_INDEX.json` S32가 패널 식량수입→성장의 균형패널 계수를 **−0.181**, 극단값 제외 계수를 **−0.095**로 적고 있었다(저장 −0.2366 / −0.1249, 원고 PDF 정확).

**조치**: 4개 문서 5곳을 영문 PDF 표기(4자리)와 같은 값으로 전수 정정.
- `README.md`: `balanced panel (-0.181, p=0.001) and under extreme exclusion (-0.095, p=0.008)` → `(-0.2366, p=0.001) … (-0.1249, p=0.008)`
- `README.ko.md`: `균형패널(-0.181, p=0.001)과 극단값 제외(-0.095, p=0.008)` → `(-0.2366 …) / (-0.1249 …)`
- `manuscript_kr.md`: `균형패널(-0.181)과 극단값 제외(-0.095)` → `(-0.2366) / (-0.1249)`
- `RESEARCH_INDEX.json` S32 `key_numbers[3]`: `balanced -0.181 … extreme-excluded -0.095` → `-0.2366 / -0.1249`; `status_note`의 `균형패널 -0.181 p=0.001, 극단 제외 -0.095 p=0.008` → `-0.2366 / -0.1249`

**근거**: `results/analysis_results.json` `panel_fe.models[4].balanced.estimate = -0.236629…` (p=0.001039, n=2,160, 90개국), `excl_extreme.estimate = -0.124934…` (p=0.008111, n=2,891). 보고서 §4 독립 재계산(−0.2366 p 0.001 / −0.1249 p 0.008)과 일치. p값·부호·결론은 그대로.

**재발 방지**: G11이 결과 JSON에서 포매팅한 수치 시퀀스(추정치→CI→p→N)를 요약 문서·RESEARCH_INDEX에 결속한다(null→`pf_grow_food`: `-0.158 → 0.001 → -0.068 → 0.179 → -0.2366 → 0.001 → -0.1249 → 0.008`, `-0.181`로 되돌리면 실패).

---

## 3. 경미 결함 m1–m3

| # | 내용 | 조치 | 근거 |
|---|---|---|---|
| m1 | `manuscript_kr.md` 5행 "1300 매크로", `RESEARCH_INDEX.json` "1,300 bound macros" | → **`1,278` 매크로** / **`1,278 bound macros`** (method·validation.measured) | `paper/macros.tex` `\newcommand` 1,278; G3_info `n_macros`=1,278. G11이 문서에 적힌 매크로 개수(영·한·index)가 실제 총계와 같은지 검사 |
| m2 | PDF 10곳 `p =< 0.001` 조판 | `paper/main.tex`의 8개 `<0.001` 매크로 10개 사용처에서 `$p=\Sf…P$` → `$p\Sf…P$` (관계 기호 `<`가 수식 간격으로 조판) | 재컴파일 PDF에서 `=<` **0회**, `p < 0.001` **10회** (사용 10 = 인쇄 10), 16쪽, 경고 0. G3가 `=` 뒤 비교연산자 매크로를 금지, G8이 PDF 텍스트 `=<` 부재·횟수 일치를 검사 |
| m3 | `README.md` 54행 "(0.446, p=0.446)" 중복 | → **"(2.77 pp, p=0.446)"** (README.ko도 같은 취지로 "(설명량 2.77pp, p=0.446)") | `decomposition.vulnerable_inflation.explained.estimate = 2.7679` (p=0.4458); G11 `dec_vuln` 시퀀스가 `7.49 → 18.80 → 11.31 → 37.0 → 2.77 → 0.446 → 4.72` 순서를 결속 |

---

## 4. m4 — 게이트 보강 (§7.3 밀봉 변조 공백 중 국소 게이트로 막을 수 있는 항목)

| §7.3 # | 변조 유형 | 보강한 게이트 | 음성 대조 테스트 |
|---|---|---|---|
| 3 (C6b·C6c) | 표 행 안 매크로를 다른 매크로로 치환 | **G4 `check_table_row_families`**: 행 라벨(Outcome·Predictor·연도·유형·성분 등)에서 기대 매크로 패밀리 접두를 유도해 그 행의 모든 `\Sf…` 매크로가 패밀리에 속하는지 검사 — 14개 표 **172행** | `test_g4_table_row_macro_family_catches_row_swap` (tab_cs_main·tab_panel_fe·tab_nonlinear 3종 치환) |
| 4 (C13b) | 방향어 반전 | **G11 `check_direction_words`**: `paper/main.tex` 문장을 절로 나눠 `positively/negatively associated`, `positive/negative … association/coefficient`의 방향어와 같은 절의 부호 있는 매크로 부호를 대조(CI 경계 Lo·Hi, Change·Above·Turn·Knot 제외; 21절), `manuscript_kr.md`의 `양의/음의 … 연관`과 절 안/직후 괄호의 부호 있는 소수 대조(8절) | `test_g11_direction_words_bound_to_stored_signs` (영문 abstract 방향 반전, 국문 +0.237 방향 반전) |
| 5 (C17b) | 풀 소속 국문 소수 치환 | **G11 결과 유도 레코드** 43개·76검사 (요약 문서 4개 + RESEARCH_INDEX S32): 결과 JSON에서 포매팅한 수치 순서를 문서별·언어별로 요구 | `test_g11_doc_records_bind_results_and_catch_same_pool_edits` (같은 풀 값 −0.068→−0.069, −0.2366→−0.181, 국문 −0.2366→−0.181, index 되돌림, 2.77→0.446) |
| 6 (C19b) | README 비헤드라인 수치 변조 | 위 레코드 + **4개 요약 문서 전체 소수 토큰 결과 풀 검사** + **문서별 핀 문구 확장**(94.4·91.3·61.6·66.1·16.06·16.1 등) + 매크로 개수 결속 | `test_g11_doc_decimal_pool_and_macro_count` (풀 밖 12345.678, 1,300 매크로) |
| 8 (B5b) | `has_core_complete_2022` 행 맞바꿈(집계 123 불변) | **G7 `core_complete_flag_findings`**: 2022 핵심 10필드를 원자료에서 재유도해 `economy_coverage.csv`의 행별 플래그와 대조 (217행) | `test_g7_core_complete_flag_rederived_from_raw` (완비↔미완비 두 행 맞바꿈 → 2건 검출) |
| m2 관련 | `p =<` 조판 | **G3 `check_bound_p_formatting`** + **G8** `=<` 부재·`p < 0.001` 횟수 일치(first-class 값 매크로 8개, 사용 10) | `test_g3_bound_p_macro_never_printed_after_equals` |

**남은 잔여 위험(이번에 닫지 않음 — 보고서 §7.3 중 내부 게이트로 원리상 막기 어려운 항목)**:
- **D1** 전 파이프라인 정합 재작성형 원자료 변조(manifest까지 재동기화) — 실시간 1차 출처 재조회(World Bank WDI·UN Comtrade)만이 탐지. 보고서 §3.1의 검증일 재조회 기록이 외부 앵커.
- **C4b** 주장 경로의 동값 의미 치환, **C5b** 산문 문장–매크로 문맥 전반(방향어 절을 넘어선 문장 pin), **C20b** 산문 리터럴 삽입은 이번에도 부분적(방향어 절·레코드 시퀀스 범위)만 덮는다.

---

## 5. 상태 문구 갱신

- `README.md` 머리말: Round 1 독립검증 완료(2026-12-25, 별도 에이전트, 격리 사본, **8.0/10, 조건부 보류**), M1·m1–m4 수정 완료(`audit_response.md`), Round 2 재감사 대기.
- `README.md` 검증 표의 "Third-party independent adversarial verification" 행, `README.ko.md` 머리말·표, `AUDIT_CHECKLIST.md` 머리말·검증 표·한계 절, `manuscript_kr.md` 4행을 같은 기준으로 갱신.
- `RESEARCH_INDEX.json` S32: `status_note` 말미, `validation.measured`(Round 1 독립검증 항목 추가·게이트 수치 갱신), `validation.not_run`(Round 2 재감사 대기로 교체), `open_gaps`, `updated` 2026-12-25.
- `AUDIT_CHECKLIST.md` 게이트 표 G3·G4·G7·G8·G11 설명을 보강 내용에 맞게 갱신.

---

## 6. 재검증 결과 (지시 순서)

| 단계 | 명령 | 결과 |
|---|---|---|
| 표 생성 | `python3 src/build_tables.py` | 매크로 1,278·표 14·`macro_claims.json` **바이트 동일** (`bb7a04e8…`, `8d18e36a…`) |
| LaTeX | `cd paper && SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` | **16쪽**, exit 0, 경고 0, `eccb9af6…` (701,623 B), PDF 텍스트 `p < 0.001` 10회·`=<` 0회 |
| 문헌 | `python3 src/verify_bib.py` | **PASS 25/25** (DOI 20 + URL 5), cited 25, uncited 0, errors 0; `bib_verification.json` `81d32ca6…`, `inputs.main_tex_sha256` 현행 일치 |
| 패키지 | `python3 src/build_package.py` | **90엔트리**, `0c0f404b…`, 5,649,880 B, `testzip()` None, 폴더와 90/90 바이트 동일 |
| 단위 테스트 | `python3 -m pytest -q tests` | **42 passed** (기존 36 + 음성 대조 6) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — G1–G11 전부 0; G4 172행, G8 `bound_p_used 10 = bound_p_ok 10`, G11 레코드 43개·76검사·방향 21+8절, 매크로 1,278, ZIP 90엔트리, G10 분석 재실행·그림 재생성 바이트 동일 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, 5b 상태 0 불일치, 5e 오래된 문구 0, docs 검증 OK, 개인정보/경로 스캔 0건 |

**불변 확인**: `results/analysis_results.json` `87657cea…`, `independent_verification_report.md` `0c38cd47…`, `data/raw/`·`data/manifest.json`, `src/analysis.py` 모두 조치 전후 동일. `TH-Lab/docs/` 수정·`git commit`/`push` 없음. 조치 후 연구 폴더 파일 목록 = 기존 97 + `audit_response.md` 1.

---

## 7. 공통 교훈 (`knowledge/LESSONS_LEARNED.md`)

- **L-230** — 비교연산자를 값에 담은 p 매크로가 `p=` 뒤에서 `p =< 0.001`로 조판된다: `=` 앞 비교연산자 매크로 금지 + PDF 텍스트 `=<` 부재·횟수 일치 검사.
- **L-231** — 요약 문서 수치는 결과 유도 레코드 시퀀스와 절 단위 방향어–부호 결속으로: 헤드라인 토큰 핀·풀 소속만으로는 다른 저장 결과와 같은 값의 낡은 수치(M1)를 놓친다.
- **L-232** — 가공 불리언 플래그는 행끼리 맞바꿔도 집계가 불변: 원자료에서 행별 재유도 + 두 행 맞바꿈 음성 대조.

---

## 8. Round 2 재감사 대응 (2026-12-25)

별도 독립검증 에이전트가 격리 사본에서 수정본을 다시 감사해 **8.5/10, 공개 가능**으로 판정했습니다(치명 0·중대 0·기존 미해소 0; 신규 경미 2건 R2-m1·R2-m2). 결과는 `independent_verification_report.md`의 `## Round 2` 섹션에 append되었고 Round 1 본문은 불변(`0c38cd47…`)입니다. 이 파일은 ZIP 제외 대상입니다.

| # | 지적 | 조치 |
|---|---|---|
| R2-m1 | 상태 문구 과대("M1, m1-m4 fixed") — `README.md`·`README.ko.md`·`AUDIT_CHECKLIST.md` 표 셀 | Round 2 기준으로 동기화하며 "M1 and m1-m3 fixed; m4 locally reinforced with residual non-blocking gaps remaining (C4b, C5b, C20b, R2-P1..P5)"로 정정 |
| R2-m2 | 이 파일 해시 표 `tests/test_semantic_pins.py` 행 라벨 오기 | `5 테스트 → 11 테스트 (음성 대조 6건 추가; 전체 스위트 36 → 42)`로 정정 |

- 잔여 비차단 공백(m4 연장): C4b, C5b, C20b, R2-P1–P5, 문서까지 정합 재작성한 D1 — 현 수치·결론의 정확성 결함이 아닌 게이트 잔여 위험으로 기록.
- 3차 재감사·인간 동료심사는 수행하지 않았습니다.
- 문서만 바뀌므로 `paper/main.pdf`(`eccb9af6…`), `paper/macros.tex`(`bb7a04e8…`), `results/analysis_results.json`(`87657cea…`)은 불변이며, `src/build_package.py`로 ZIP만 재빌드했습니다: **90엔트리, `0df39215f6ca40e70fc49dc87c3e742ba34bea948109caa59100a4fab03af351` (5,651,066 B, testzip None, 폴더와 90/90 바이트 동일)**.
