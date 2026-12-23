# Round 1 독립검증 결함 수정·재검증 기록 — Study 26 (2026-12-clinical-triage-fairness)

- 대상: `studies/2026-12-clinical-triage-fairness/` (Study 26, `S26`)
- 근거 보고서: `independent_verification_report.md` (제3자 독립검증 에이전트, 2026-12-23,
  격리 사본 적대적 감사, **7.0/10, 조건부 보류**, 중대 4건 M1–M4 · 경미 11건 m1–m11).
  이 보고서 원문은 수정하지 않았다.
- 수정·재검증: 2026-12-23. Round 2 재감사는 수정에 관여하지 않은 별도 독립검증 에이전트가
  수행해 **9.0/10, 공개 가능**(치명 0·중대 0; 경미 R2-N1~R2-N3)으로 판정했다(규칙 5). 이 문서
  §1–5는 Round 1 수정 기록이고, §6이 Round 2 마감 기록이다.
- 상태: **Round 2 독립 재감사 9.0/10(공개 가능; 치명 0·중대 0), 경미 R2-N1~R2-N3 마감본 동기화 완료**.

## 1. 해소 요약표

| # | 결함 (보고서) | 수정 내용 (파일) | 재검증 근거 |
|---|---|---|---|
| **M1** | P3(d) 비교정태 부호 오류: `r12`가 `c_n`에 대해 "오른다"로 인쇄, `c_p` 상승 항 누락 | `paper/main.tex` P3(d)를 "`r12` falls in `L`, `c_n` and `s_p` and rises in `c_p` and `s_n`"으로 정정. 부록 P3 증명에 `r12` 부호 문장 추가. `manuscript_kr.md` P3 항목에 비교정태 3줄 추가 | `tests/test_clinical_triage.py::test_p3d_printed_signs_match_finite_differences`(문장을 파싱해 `theory.p3_thresholds`의 중심 유한차분 부호와 전 변수 대조, 옛 문장 치환 음성 대조), `test_prose_pins`·`test_inequality_pins` 고유 리터럴 pin. `verify_theory.g3_statics`의 기대 부호 표(`r12`: L −1, cn −1, sn +1, cp +1, sp −1)와 일치 |
| **M2** | P3(b)·부록의 "if and only if" (ICER 순서만으로 포락선 포함) 반례 존재 | P3(b)를 정확 조건으로 재식화: 간호사 `max(r01,0)<min(r12,r13,1)` (`r13=(c_d−c_n)/[(1−s_n)L]`, 동치 `c_n/s_n<c_p/s_p`, `c_d>r01*L=ρ1`, `r01<1`), 전문의 `max(r12,r02,0)<min(r23,1)` (`r02=c_p/(s_pL)`, 동치 `ρ2<ρ3`, `c_p/s_p<c_d`, `max(r12,r02)<1`). "ICER 순서만으로는 충분하지 않다"고 명시. 부록 증명을 승리 구간 `(max_{j<i} r_{ji}, min_{j>i} r_{ij})∩(0,1)`에서 재작성. 초록·토론·국문 요약 동기화. `theory.py`에 `p3_envelope_conditions` 추가, `experiments._p3_theory`에 `r02, r13, nurse_on_envelope, phys_on_envelope, icer_order_nurse, icer_order_phys` 저장 | `verify_theory.g3_ladder_routes`: 정확 조건 ↔ hull 알고리즘 ↔ 독립 승리구간 경로(`_p3_interval_envelope`) 3자 대조(전 22개 P3 조건 + 결정론적 무작위 2000개 사다리), 반례 2건과 바깥 경계 `c_d=ρ1`·`c_d=c_p/s_p` 양쪽(ε=1e-6,1e-4,1e-2) 검사, `only if` 방향 검사. `tests/test_p3_envelope_counterexamples_and_boundaries`, `test_p3_envelope_conditions_match_all_results`(결과 JSON 필드 전수) |
| **M3** | P1 `p=0.20` 문장에 `t*` 자리에 `t_o` 매크로(`ClTauPtwenty=1.8971`) 오배선 | `paper/main.tex`: "the corner `t*=0` (alert all), so the capacity threshold `t_cap` fixes the constrained optimum, `t_o=t_cap=\ClTauPtwenty`"으로 재작성(참값 0은 모서리 값, 1.8971은 `t_cap=t_o`) | `test_p1_p020_corner_sentence_and_example_bindings`(p1_p020 `t_star=0`, `t_opt=1.8971`, `ClTauPtwenty`↔`t_opt`·표 `p020` 행 일치, 옛 문구 부재, 예시 매크로 `ClTauPtwo`/`ClTauPten`/`ClTauPtwenty` 등 ↔ 조건 필드 고정), `tests/pins/macro_bindings.json`(419 매크로 전수 배선 pin), 표 행 183개 대조(`test_macro_pinned_to_table_rows`) |
| **M4** | P2 `L=200` "both groups' corners bind" 서술 오류 | `paper/main.tex`: "only the majority corner binds (`t_M*=0`), while the vulnerable group and the pooled optimum are interior (`t_V*=1.3762`, `t̄*=0.0993`)"로 정정. 국문 요약·README·INDEX의 "corners tM=0" 표기도 동기화 | `test_p2_L200_corner_sentence_matches_results`(zM=1.0638>1, zV=0.5025<1, z̄=0.9516<1, tM=0, tV>0, t̄>0, 매크로↔JSON, "both groups' corners bind" 부재, "only the majority corner" 고유 문구 pin) |
| **m1** | 초록의 경계 `q*=3.1676`(기준값)이 경계값 `2.9257` 대신 인쇄 | 경계값 매크로 `ClQStarCol=ln(y2)/κ=2.9257` 추가(`build_tables.derived`), 초록을 `q*=\ClQStarCol`로 수정. 국문 요약·README에 `2.9257` 명기 | `test_p5...`/문서 수치 게이트의 필수 토큰, `macro_bindings.json` pin. 경계값이 기준 `ClQStar=3.1676`과 다름을 `derived`에서 계산(ln(18.6470)/1=2.9257) |
| **m2** | README·국문·INDEX의 "C(t*)=3.9035 (saving 1.0570)" 라벨 오류 | 절감을 `Lp−C(t*)=1.0965`(`ClNBUncon`)로, 구속 해 `NB=1.0570`과 분리 표기. `README.md`, `README.ko.md`, `manuscript_kr.md`, `RESEARCH_INDEX.json` 모두 정정 | `check_numbers.check_documents`: 필수 토큰 `1.0965`(derived `NBUncon`), "saving 1.0570"/"절감 1.0570" 부재 테스트, 문서 수치 풀 스캔 |
| **m3** | `t_M*−Δ=0.0000`으로 등식 인쇄(원래 −0.2375, `max{0,·}`=0) | 새 매크로 `ClTMDiffDelta=−0.2375` 추가, 본문을 "`t_M*−Δ=−0.2375`(음수), 바닥 `t_V=max{0,t_M*−Δ}=0.0000`이 걸림"으로 정정. 국문("−0.2375<0, 바닥 0.0000"), README/README.ko("−0.2375<0 … floor t_V=0"), INDEX 동기화 | 문서 수치 게이트 필수 토큰 `-0.2375`, `macro_bindings.json` pin |
| **m4** | "minimum separation" 용어가 부호 방향(δ<δ_max)과 불일치 | main.tex 소개·P5 서술, README, README.ko, manuscript_kr, `theory.py` 문서화를 "largest admissible evidence spread / 최대 허용 퍼짐(δ<δ_max)"으로 정정 | 문구 검색(옛 표현 0건), 문서 수치·prose pin |
| **m5** | 문장 잔재 4곳 | ① "a loss of −1.375" → 양수 손실 매크로 `ClOverconfLoss=1.3750` 추가해 "a loss of \ClOverconfLoss"로 수정. ② P4 예시의 "and residual \ClResidual is not assumed:" 조각 삭제하고 문장 연결. ③ 초록 `\tau_o` → `t_o`. ④ 국문 요약 "색인 3" → "색인 2"(1-기반 등급 3 = 0-기반 색인 2, `leader=2`) | `test_macro_bindings`, prose 수치 감사 0 불일치, PDF 텍스트 검사(`1.3750` 2회, 미정의 매크로 0) |
| **m6** | P5 표 "eff." 열이 내생 붕괴 행(`h13`, `gam05`)에도 Y | `build_tables.build_tables` P5 표에 정책 생존 열 `surv.` 추가(내생 행: `h<h_col` & `G(q*)>0`; 고정 δ 행: `α>0`). 캡션에 두 열의 의미와 붕괴 행 예시 명시. `h13`·`gam05`는 eff. Y / surv. N / cost 5.0000 | `test_p5_table_survives_column_marks_collapsed_rows`(열 헤더, 붕괴 행 `Y & N`, 전 21개 P5 조건의 eff/surv 셀이 JSON `effective_true`/`survives`와 일치) |
| **m7** | `nurse_active`/`phys_active` 플래그가 순환적(같은 ICER 조건을 검사) | `theory.p3_ladder`에서 제거하고 `icer_order_nurse`/`icer_order_phys`(ICER 순서 지표)와 `nurse_on_envelope`/`phys_on_envelope`(hull 포락선 포함)로 분리. `experiments._p3_theory`·`verify_theory`·tests 갱신, 결과 JSON에서 옛 필드 제거 | `verify_theory.g3_ladder_routes`에서 플래그를 독립 경로(정확 조건, 승리구간, brute force)와 대조. `test_p3_envelope_conditions_match_all_results`가 옛 필드 부재 확인 |
| **m8** | 3493 "독립 경로 검사" 중 정의상 항등식이 섞여 있음 | `verify_theory.Group.identity()` 도입: 정의상 항등식(예: `t_opt=max(t*,t_cap)`, `nb=Lp−C(t_opt)`, `sep cost=weighted optima`, `r01·L=ρ1`, `order_valid`, `kappa_s`, `kappa_V`, `survives` 플래그, `h_col` 정의 등)을 별도 집계. 기록에 `n_identities=424`, `n_independent=3316`, `n_checks=3740` 저장. 논문 5절에 "이 중 424개는 정의상 항등식(별도 집계, 독립 증거로 주장하지 않음), 3316개가 독립 경로 검사" 문장과 매크로 `ClVerifIdentities`·`ClVerifIndependent` 추가. README·국문·INDEX 동기화 | `test_verification_record_counts_identities_separately`(n_checks=n_identities+n_independent, 그룹별 합), `test_verification_record_has_no_wall_clock_fields` 유지 |
| **m9** | 시드 창 테스트가 P2 보조 스트림 `seed+100000+s`를 미검사 | `tests/test_clinical_triage.py::test_seed_windows_include_p2_auxiliary_stream`으로 P2 20개 조건의 보조 창이 모든 기본 창·서로와 겹치지 않고 `max(base) < min(aux)`임을 검사 | 테스트 통과(보조 스트림 20개 창 포함) |
| **m10** | `verify_bib.py`의 `"checked": "2026-12-23"` 하드코딩 | `verify_bib.py`에서 날짜 필드 제거(기록은 입력 해시 `refs_bib_sha256`·`main_tex_sha256`로 재현 가능하며 생성 날짜 없음) | live 재실행 PASS 42/42, `test_bibliography_record_has_no_checked_date`(필드 부재, 입력 해시 일치, 42/42) |
| **m11** | 정합 변조 미탐지 7층 (방향 어구, 수식 모드 숫자, 매크로 배선, 파생 지표 분모, 국문 수치, README 수치, 부등호) | 아래 2절 참조: 의미 pin 층 신설 | 아래 2절의 음성 대조 테스트 전부 통과, `check_numbers.py --json` 판정 조건에 편입 |

## 2. 정합 변조 미탐지 7층 보강 (m11)

보고서 5.2절의 정합(reconciled) 변조 10종 중 미탐지 7건을 층별로 막았다. 모든 pin은
`build_tables.py`의 자체 claim과 독립으로 감사 시점의 릴리스에서 채취했고, 각각 음성 대조
(변조 후 실패) 테스트를 붙였다.

| 보고서 변조 | 보강한 게이트/테스트 (파일) | 음성 대조 |
|---|---|---|
| 10r P1(d) 등 pin 없는 방향 어구 반전 | `test_prose_pins_with_negative_controls`(5개 고유 문구), `test_inequality_pins_with_negative_controls`(부등호·동치 괄호·초록 ICER 순서·상태 문구 10개), `test_p3d_printed_signs_match_finite_differences` 및 `test_p1_p2_p5_direction_sentences_match_finite_differences`(P1(d)·P2(e)·P3(d)·P5(d) 문장을 파싱해 유한차분 부호 표와 대조), `test_abstract_audit_status_phrase_pinned` | 문구의 `<`→`>` 치환, 방향 어구 맞바꿈, 상태 문구 변조 시 파싱·pin 불일치·실패 |
| 11r 수식 모드 산문 숫자 교체(`\phi=1.10`→`0.4386`) | `check_numbers.math_literal_inventory()`: `main.tex` 수식 모드의 모든 수치 리터럴 멀티셋을 `tests/pins/math_literals.json`(52종·273개)에 pin, `check_numbers.py` 판정 조건에 편입 | `test_math_literal_pin_and_negative_control`: 치환 후 `1.10` 2→1, `0.4386` 0→1로 pin 불일치 |
| 13r 매크로 배선(`ClTauStar`→`TauOpt`) | `tests/pins/macro_bindings.json`: 419개 전 매크로를 원천(조건 id+필드 318, derived 45, param 47, bib 5, verif 4 = 419)에 고정. `check_numbers.check_macro_bindings()`가 결과 JSON에서 직접 값을 계산해 대조. 표에 인쇄되는 183개 조건 필드는 해당 표 행과도 대조(`test_macro_pinned_to_table_rows`) | `test_macro_binding_pin_and_negative_control`: `ClTauStar`에 `ClTauOpt` 값 주입 시 실패; `ClRedEq`에 `ClGainEqBase` 값 주입 시 실패 |
| 14r 파생 지표 분모(`RedEq`: `/R_eq`→`/H_tot`) | 위 pin에서 `RedEq`, `GainEqBase`처럼 결과 JSON 조건 필드에 대응하는 파생 매크로는 `cond` 원천(p4_base `red_vs_equal`, `gain_vs_equal_base` 등)으로 직접 고정(종전 `derived()` 경유 아님), 나머지 45개 derived 전용 값은 §6에 한계를 명시하고 독립 재계산 pin을 추가 | 같은 테스트: `ClRedEq`에 `ClGainEqBase` 값 주입 시 실패 |
| 31r 국문 요약 본문 수치(`7.56%`→`9.99%`) | `check_numbers.check_documents()`: `README.md`, `README.ko.md`, `manuscript_kr.md`의 모든 수치 토큰을 결과·검증·서지·파생 값 풀(백분율은 헤드라인 파생 값만)과 대조 + 필수 토큰 목록(`1.0965`, `2.9257`, `-0.2375`, `0.1684`, `1.2737`, `7.56%`, `12.43%`, `419`, `3740`, `424`, `3316` 등) | `test_document_numbers_and_negative_controls`: `7.56\%`→`9.99\%` 치환 시 실패(토큰 스캔 + 필수 토큰); `0.1684`→`1.2737` 치환 시 필수 토큰 누락으로 실패(R2-N3) |
| 32r README 핵심 수치(`1.5152`→`2.5152`) | 같은 `check_documents()` | 같은 테스트: README `1.5152`→`2.5152` 치환 시 실패; `1.0965`→`1.0570` 치환 시 필수 토큰 누락으로 실패 |
| 33r pin 없는 부등호(`\phi<NB`→`\phi>NB`) | `test_inequality_pins_with_negative_controls` 확장: `\phi<\mathrm{NB}(\kappa)`, P3(b)의 두 `max<min` 조건, `\delta<\delta_{\max}`, `r01<r12` 등 고유 문구 pin | 각 문구의 `<`→`>` 치환 시 pin 소멸 |

추가로, 보고서가 미탐지의 근원으로 지목한 "값 집합 소속" 논리는 그대로 두되, 수치 풀의
백분율 형식을 헤드라인 파생 값으로 한정해 우연 일치(예: 원시 시드 값 0.0999의 `9.99%`)를
줄였다.

## 3. 변경 파일·해시·재실행

- **코드(AST 변경 → 재실행 필요)**: `src/theory.py`(`p3_envelope_conditions` 추가,
  `p3_ladder` 플래그 개명·분리, docstring 정리), `src/experiments.py`(`_p3_theory` 필드
  추가·개명). `env_triage.py`, `env_clinic.py`는 변경 없음.
  - `code_sha256`(AST 정규화 번들):
    `b7559e74c0341da21bdeb57afdab5d41b82496e207ccf8fe825cef90679d5a09`
    (이전 `a2ee40ce…cfe8`).
    파일별: theory.py `0836196182fa55f8c447a34e4c3ab0aec043219b3d7fbdd372515cf352ffb187`,
    experiments.py `d9fa8b8558f41fe790a3c5192cbe459974ef7951b653af98ff309adb52b7a1c8`,
    env_triage.py `6696f37e…2f06`(불변), env_clinic.py `1a32d105…154c`(불변).
  - `python3 src/experiments.py --force --workers 4` **2회** 실행·재병합: 병합 JSON
    SHA-256 `82841fbe00e1ace9c943e4e9ea6e693f0afb505ca3031f7f3e0f2cc75e9ddd72`
    2회 동일(108개 part 전부 재생성). `--check` provenance 문제 0.
- **이론 검증기**: `src/verify_theory.py` — `Group.identity()`(정의상 항등식 별도 집계),
  M2 정확 조건·반례·바운더리·무작위 2000개 사다리 검사 추가, 플래그 개명 반영.
  2회 실행 기록 SHA-256
  `0371f865ba0f773b5650dabc7ff8d167542b4f7d81aa8167bf53c0e7baeada49` 동일
  (11묶음 · 3740검사 = 정의상 항등식 424 + 독립 경로 3316 · 실패 0 · 최대 잔차 1.556e-07).
- **원고·표·매크로**: `paper/main.tex`(M1–M4, m1, m3–m5, m8 문장),
  `src/build_tables.py`(신규 매크로 `ClTMDiffDelta`, `ClQStarCol`, `ClOverconfLoss`,
  `ClVerifIdentities`, `ClVerifIndependent`; P5 표 `surv.` 열·캡션), `paper/macros.tex`
  (419개), `paper/tables/*.tex`(9개), `paper/main.pdf`(18쪽, tectonic 경고·Overfull·
  Underfull·미정의 참조 0, 647,133 B). `paper/refs.bib` 변경 없음. 초록·한계절의 상태
  문장(“1차 제3자 독립검증에서 적출된 결함 수정 완료·2차 재감사 대기”)도 갱신해 본문
  전체가 같은 상태를 말하도록 동기화했다.
- **수치 감사기**: `src/check_numbers.py`에 의미 pin 3종(수식 리터럴 목록, 매크로 배선,
  문서 수치)을 추가해 통과 조건에 편입. `src/verify_bib.py`의 날짜 필드 제거(m10),
  live 재실행 PASS 42/42(arXiv 18, DOI 24), 42 cited, uncited 0.
- **문서**: `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`,
  `RESEARCH_INDEX.json`(S26), `knowledge/LESSONS_LEARNED.md`(L-172..L-178).
  `independent_verification_report.md` 무수정. `docs/` 무수정. 커밋·푸시 없음.
- **신규 파일**: `tests/pins/macro_bindings.json`, `tests/pins/math_literals.json`,
  `tests/test_clinical_triage.py`에 회귀 테스트 14개 추가(총 58개: 본 연구 52, 코드 해시 4,
  스켈레톤 2).
- **패키지**: `clinical_triage_package.zip` 재빌드(156개 엔트리, 폴더 파일과 전 엔트리
  바이트 동일, `testzip()` None; `audit_response.md` 포함, `independent_verification_report.md`
  는 설계상 제외).
- **공통 교훈**: 일회성 항목은 제외하고 재사용 가능한 7건만 `LESSONS_LEARNED.md`에 추가
  — **L-172**(포락선 iff는 인접 교차가 아니라 전체 대안의 max–min 조건), **L-173**(비교정태
  방향 어구를 부호 표와 파싱 대조), **L-174**(정성 문구·경계값은 플래그와 경계 평가값으로),
  **L-175**(요약 문서 수치 표면 감사), **L-176**(순환 플래그와 정의상 항등식 분리 집계),
  **L-177**(보조 시드 스트림 창 검사, 기록의 날짜 필드 제거), **L-178**(정합 변조 대비 의미
  pin 층).

## 4. 전 게이트 실측 (수정 후)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위·회귀 테스트 | `python3 -m pytest -q tests` | **62 passed** |
| 이론 검증기 2회 | `python3 src/verify_theory.py` | PASS, 3740 checks(424 identities + 3316 independent), 0 failures, worst residual 1.556e-07; 2회 SHA-256 `0371f865…ada49` 동일 |
| 실험 전수 재실행 2회 | `python3 src/experiments.py --force --workers 4` / `--merge` / `--check` | 108개 part 재생성, 병합 SHA-256 `82841fbe…ddd72` 2회 동일, provenance 문제 0 |
| 서지 live | `python3 src/verify_bib.py` | PASS 42/42 (arXiv 18, DOI 24), 42 cited, uncited 0 |
| LaTeX | `tectonic -X compile main.tex --keep-logs` | 18쪽, 경고·Overfull·Underfull·미정의 참조 0, PDF 텍스트 `??`·`(?)`·`[?]` 0 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 419/주장 419, 미해결 0, 값 불일치 0, 미사용 0, PDF 누락 0, 산문 불일치 0, 제어어+숫자 오타 0, 수식 주장 23/23, 표 9/9, 그림 4/4, 수식 리터럴 pin 0, 매크로 배선 pin 0, 문서 수치 0, ZIP 바이트 동일 0, G1–G4 0, PDF 18쪽 |
| 패키지 ZIP | `python3 src/build_package.py` + 게이트 재개방 | 156개 엔트리, 정렬, 단일 접두 폴더, `testzip()` None, 전 엔트리 바이트 동일 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** |

## 5. 남은 한계

- **Round 2 재감사는 수행됨(§6), 3차 재감사는 미수행**: 규칙 5에 따라 수정에 관여하지 않은
  별도 독립 검증 에이전트가 격리 사본에서 Round 2를 수행해 9.0/10·공개 가능으로 판정했다.
  이 마감본에 대한 3차 재감사는 수행하지 않았다.
- 1차 보고서 7절의 한계(실제 임상 데이터·LLM 실험·사람 동료심사 미수행, 모형 가정의
  타당성, 인용의 문맥 적합성, 소유자 전용 패턴의 변형)는 그대로 남는다.
- 변조 시험은 1차 보고서가 정의한 33종과 미탐지 7층에 대한 것이며 모든 가능한 변조를
  망라하지 않는다. 새 의미 pin 층의 한계: 수치 풀 스캔은 풀에 우연히 같은 값이 있는
  치환은 값 스캔만으로 놓일 수 있어 필수 토큰 목록과 문장 pin으로 보완했고, 수식 리터럴
  pin은 `main.tex`만 대상으로 하며 표(`tables/*.tex`)는 생성 재현 게이트가 담당한다.

## 6. Round 2 독립 재감사 결과와 경미 3건 마감·상태 동기화 (2026-12-23)

- **Round 2 판정**: 수정에 관여하지 않은 별도 독립검증 에이전트가 격리 사본에서 재감사해
  **9.0/10, 공개 가능** (치명 0·중대 0; 기존 미해소 경미 1건 R2-N1(구 m11 잔여+문서 과대서술),
  신규 경미 R2-N2·R2-N3). Round 1 중대 4건과 경미 m1–m10 전건 해소 확인. 보고서 원문은
  `independent_verification_report.md` 하단에 append되었으며 수정하지 않았다.

### 6.1 R2-N1 — 방향·부등호·상태 문구 pin 보강과 문서 범위 서술 정정
- `tests/test_clinical_triage.py`:
  - `test_p1_p2_p5_direction_sentences_match_finite_differences` 신설: P1(d)·P2(e)·P5(d) 문장을
    파싱해 `theory.py`의 중심 유한차분 부호와 전 변수 대조(P3(d)와 같은 방식, β·κ의 조건부
    부호는 양쪽 표본). 방향 어구를 맞바꾸는 부정 대조 포함.
  - `test_inequality_pins_with_negative_controls`에 P3(b) 동치 괄호(`c_n/s_n<c_p/s_p`, `c_d>ρ1`,
    `r01<1`; `ρ2<ρ3`, `c_p/s_p<c_d`, `max{r12,r02}<1`), 초록 ICER 순서(`ρ1<ρ2<ρ3 are ordered`),
    "ICER order alone is not sufficient" 문구를 고유 리터럴 pin으로 추가(음성 대조 포함).
  - `test_abstract_audit_status_phrase_pinned` 신설: 초록의 Round 2 감사 상태 문장과 한계절의
    3차 재감사 미수행 문장을 고유 리터럴 pin으로 고정, "has been passed" 변조 음성 대조.
  - `test_theory_docstring_spread_terminology` 신설(R2-N2): `theory.py`에서 "minimum separation"
    0건, "largest admissible evidence spread" 2건 이상, AST 정규화 `code_sha256` 일치 확인.
- `audit_response.md`(이 문서)·`AUDIT_CHECKLIST.md`의 과대서술("모든 방향 어구·부등호를 pin")을
  실제 pin 범위(고유 리터럴 목록 + 파싱 대조 4문장 + 수식 리터럴·매크로 배선·문서 수치 게이트)로
  정정. 매크로 원천 수를 실제 파일과 일치시킴: **cond 318 · derived 45 · param 47 · bib 5 ·
  verif 4 = 419** (종전 316/47/47/5/4, 222/139/… 기재는 오류).

### 6.2 R2-N2 — `src/theory.py` docstring 두 곳 용어 정정 (AST 해시 불변)
- 147–148행 모듈 머리말과 751행 `p5_delta_max` docstring의 "minimum separation"을
  "largest admissible evidence spread"로 통일(문서·원고의 m4 정정과 일치).
- docstring/주석 수정은 AST 정규화 해시가 제거하므로 `code_sha256`은
  `b7559e74c0341da21bdeb57afdab5d41b82496e207ccf8fe825cef90679d5a09`로 **불변**임을 확인했고,
  프로젝트 규칙에 따라 108조건 재실행은 하지 않았다(병합 JSON SHA-256 `82841fbe…` 유지).

### 6.3 R2-N3 — 의미 pin 층 사각지대: 보강과 정직한 한계
- **(a) derived 전용 값 자기참조**: `test_derived_only_macros_independently_pinned` 신설.
  `build_tables.derived()`를 다시 부르지 않고 결과 JSON·검증 기록에서 순수 산술로 재계산해
  매크로와 대조한다: `ClTMDiffDelta`(=tM−Δ), `ClQStarCol`(=ln(y₂)/κ), `ClOverconfLoss`
  (=−overconf_benefit), `ClLeader`/`ClLeaderFlatn`/`ClLeaderMixB`, `ClCpNurseBound`/`ClCpPhysBound`,
  `ClHarmOne..Five`, `ClTPRStar`/`ClFNRStar`/`ClFPRStar`, 시뮬레이션 편차 5종, 그룹별 조건 수
  5종, `ClNCond`·`ClNSeeds`·`ClSeedStride`·`ClBboot`·`ClShabits`·`ClNTables`·`ClNFigs`,
  `ClVerifIdentities`/`ClVerifIndependent`, 결과·검증 파일 SHA-256, `ClNTests`.
  - 남은 한계: 이 pin 목록 밖의 derived 전용 값은 아직 `derived()` 재평가에 의존한다. 또한
    `build_tables.derived()` 내부 수식과 테스트 재계산을 **동시에** 같은 방식으로 바꾸는 전면
    정합 변조(예: N14형)는 여전히 잡지 못할 수 있다. 이는 값 집합·재계산 테스트의 구조적
    한계로 남는다.
- **(b) 문서 값-풀 치환**: `check_numbers.check_documents`의 필수 토큰에 `0.1684`(δ_max)와
  `1.2737`(h_col)을 README.md·README.ko.md·manuscript_kr.md에 추가하고, `README.md`의
  `0.1684`→`1.2737` 치환(N8형)과 국문의 `1.2737`→`0.1684` 치환을 부정 대조로 넣었다.
  - 남은 한계: 필수 토큰 목록에 없는 문서 수치를 풀 안의 다른 정규 값으로 바꾸는 치환은
    여전히 값-풀 스캔을 통과할 수 있다(모든 헤드라인 수치를 행 단위 리터럴로 고정하지는 않았다).
- **(c) 초록 상태 문구**: §6.1의 `test_abstract_audit_status_phrase_pinned`로 고정.
  - 남은 한계: 상태 문구의 변형문(다른 표현)은 리터럴 pin 밖이므로 잡지 못한다.
- `AUDIT_CHECKLIST.md`와 위 테스트 주석에 이 범위·한계를 정직하게 기록했다.

### 6.4 관찰 사항 — README/README.ko P1 행의 L=300 표기
- `README.md`·`README.ko.md` P1 핵심 수치 행에서 `L=50,200,300: 3.0346,0.2621,2.0690`으로
  이어 붙인 `2.0690`이 `t*`가 아니라 `t_o = t_cap`임을 명시하도록
  `L=50,200: t*=3.0346,0.2621; L=300: t*=0, t_o=2.0690`으로 분리 표기했다(본문·국문 요약의
  기존 표기와 일치).

### 6.5 상태 동기화·재검증
- Round 2 9.0/10(공개 가능; 치명 0·중대 0)과 "마감본 3차 재감사·실제 임상 데이터·LLM 실험·
  인간 동료심사 미수행"을 `paper/main.tex`(초록·한계절), `manuscript_kr.md`, `README.md`,
  `README.ko.md`, `AUDIT_CHECKLIST.md`, `knowledge/RESEARCH_INDEX.json`(S26)에 동기화했다.
- 전 게이트 재실행: `verify_theory.py` PASS(3740검사 = 424 정의상 항등식 + 3316 독립 경로,
  실패 0), `verify_bib.py` live PASS 42/42, `check_numbers.py --json` PASS(0 mismatches, 419 매크로,
  G1–G4 0), Tectonic 18쪽 무경고, `pytest` 62 passed, ZIP 재빌드 156파일 바이트 동일.
- `code_sha256`·병합 JSON SHA-256·이론 검증 기록 SHA-256은 불변(108조건 재실행 없음).
- `paper/main.tex`에 `$7.0/10$`·`$9.0/10$` 점수 표기를 추가함에 따라 `tests/pins/math_literals.json`을
  새 수식 리터럴 목록(52종 → 54종·281회)으로 갱신했다.
