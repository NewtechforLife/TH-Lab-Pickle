# 제3자 독립검증 대응 기록 — Study 21 (2026-12-ai-deskilling-error-transfer)

**대응일**: 2026-12-22 (KST)
**대상 보고서**: `independent_verification_report.md` (제3자 적대적 독립검증: Round 1 종합 6.5/10 — 치명 1·중대 2·경미 7; **Round 2 재감사 종합 9.1/10 — 치명 0·중대 0, 기존 경미 m1–m7 전건 해소, 신규 경미 2건 N1·N2**). 이 보고서 파일의 Round 1·Round 2 원문은 **그대로 보존**했으며, 이 문서는 그에 대한 수정 내역과 재검증 증거만 기록한다.
**범위**: 치명 C1, 중대 M1·M2, 경미 m1–m7 전건 수정, 로컬 재검증 완결, Round 2 재감사(9.1/10) 반영과 신규 경미 N1·N2 마감, Study 21 라이브 게시 완료(§8).

## 1. 한 눈에 보는 해소 현황

| 항목 | 내용 | 상태 | 주요 증거 |
|---|---|---|---|
| C1 | 오류율 방향 역전·내부 모순 | 해소 | `paper/main.tex` 서론·4절·결론, `manuscript_kr.md` 연구목적 2·일상어 결론의 방향을 명제 2(iv)·초록·8절과 동일하게 통일. "정확도 함정"은 `a=a(e), a'(e)<0` 추가 행동 가정의 라벨임을 명시 |
| M1 | 부록 명제 2 증명 `∂K/∂v1` 식·근거 오류 | 해소 | `paper/main.tex` 식을 `(1−v0−q0/e)/(v1−v0)² > 0`으로 정정. `verify_theory.py`에 K의 4개 편미분 유한차분 검사·기준점 고정 회귀 추가 |
| M2 | 명제 5(iii) 실행 가능 조건 누락 | 해소 | `τ ≥ e(1−v(s0))^k`로 조건 정정(명제 3(ii)·부록 포함). `verify_theory.py`에 반례(k=1, τ=0.0073125; k=2, τ=0.00183984) 회귀 추가 |
| m1 | ZIP 내 `paper/main.pdf` 바이트 불일치 | 해소 | 최종 컴파일 후 `build_package.py` 재빌드. ZIP 전 엔트리(141개)가 폴더 파일과 바이트 동일 |
| m2 | 명제 5(ii) 자기모순 | 해소 | "`s_start` 이하 바닥은 0라운드에서 이미 충족(`t_reach=0`)"으로 문장 정정 |
| m3 | cap 경계 `≥`/`>`·부록 부등호 | 해소 | cap 조건 `r ≥ 1−q_safe(k)`로 통일, 경계에서 `E_T(1−r)=τ`·초과 시 `<τ`, 부록 `q=1−r ≤ q_safe`(경계 등호)로 정정 |
| m4 | 명제 1 경계·정의역 | 해소 | `λ<d`와 `λ=d, a=0` 경계 분리, `γ`에 대한 strict는 `a>0` 한정, 부록에 `0<λ(1−a_c)<1`과 `ρ(a_c)≤0` 1스텝 소멸 명시 |
| m5 | 명제 3 strict 단조성·`s_min≤0` | 해소 | 정의역 `0<s_min≤s0`, `s_min≤0`이면 `r_min=0`, strict는 내부(`0<r_min<1`, `0<s_min<s0`)·절단 경계에서 평탄 명시 |
| m6 | 명제 5 가설 `0<ρ1<1` 누락 | 해소 | 가설에 `0<λ(1−a1)<1` 추가 |
| m7 | 서론 "four measurable quantities"·표 머리글·그림 2 ID | 해소 | 서론을 `v0, v1, q0, λ, d, γ`와 `e`로 정정, `tab_params` 머리글 `Parameter 1/2/3`, `make_figures.py`의 `p2_a040`→`p2_e030` |

공통 교훈은 `TH-Lab/knowledge/LESSONS_LEARNED.md`의 **L-137–L-141**로 선별 반영했다(일회성 문구 오타·특정 수치 수정은 제외).

## 2. 항목별 상세

### C1 (치명) — 오류율 방향 역전·내부 모순
- **사실 확인**: `e`는 AI 중대 오류율이며 기준값 `v0=0.10, v1=0.80, q0=0.02, λ=0.40, d=0.05, γ=0.15`에서 `e=0.025→a_rev=0.5942`, `0.03→0.520`, `0.04→0.3778`, `0.05→0.2432`다. 즉 `e` 상승(정확도 하락) → `a_rev` 하락, `e` 하락(정확도 상승) → `a_rev` 상승이며 `e≤e_low=0.0222`면 어떤 의존율도 역전되지 않는다(`∂a_rev/∂e<0`, 명제 2(iv); `verify_theory.py`가 `e`에 대해 음의 부호를 유한차분으로 확인).
- **고친 위치**:
  1. `paper/main.tex` 서론: "the more accurate the assistant, the lower the human skill equilibrium it induces…"를 "as the AI becomes **more** accurate (a smaller error rate e), a_rev moves toward the collapse threshold a_c — at fixed reliance s*(a) does not depend on e — until… no reliance level is strictly worse again"으로 정정. 이어서 "assistant's accuracy buys reliance"에는 "an extra behavioural assumption outside the model, where reliance a is exogenous"라는 한정을 붙였다.
  2. `paper/main.tex` 4절 *The accuracy trap*: "Raising the AI accuracy to e=0.04 lowers…"를 "Raising the error rate (less accurate) to e=0.04 lowers the threshold… lowering the error rate to e=0.025 pushes it…"로 정정. 실용 문장은 "while e>e_low a more accurate assistant does not make high reliance safe, it only moves the threshold toward a_c"로 한정하고 `e≤e_low`에서 역전 소멸은 앞 문장과 함께 명시.
  3. `paper/main.tex` 결론: "the more accurate… the lower the reliance"를 "the less accurate the assistant is (higher e), the lower the reliance at which this happens; more accuracy moves a_rev toward a_c (Proposition 2(iv)), and below e_low no reliance is worse than the human alone"으로 정정.
  4. `manuscript_kr.md` 연구목적 2: "오류율이 높아지면(덜 정확해지면) e=0.04에서 0.3778, e=0.05에서 0.2432로 내려가고, 오류율이 낮아지면(더 정확해지면) e=0.025에서 0.5942로 붕괴 임계에 가까워진다(명제 2(iv))"로 정정하고, `e_low` 아래로 내려가기 전에는 역전 구간이 남는다는 한계와 모형의 `a` 외생성·`a(e)` 추가 가정을 명시.
  5. `manuscript_kr.md` 일상어 결론 둘째: "AI가 아주 정확할수록 오히려 위험해지는 구간"을 "AI가 대체로 정확해도, 사람이 그 오류를 잡아낼 실력을 잃으면 위험이 역전됩니다"로 다시 쓰고, 더 정확해질수록 선이 붕괴 임계 64% 쪽으로 **올라가고** `2.2%` 아래면 역전이 사라지며, 조금 덜 정확해지면(4%, 5%) 38%, 24%로 **내려온다**고 정정. "정확도↑→신뢰↑→위험↑" 서사는 신뢰가 정확도에 따라 움직인다는 가정을 따로 넣어야 함을 괄호로 명시.
- **"정확도 함정" 용어**: 모형에서 `a`는 외생이므로 정확도 변화는 `a_rev`만 움직인다. 이 라벨은 "더 정확한 보조가 신뢰를 키워 의존율을 높인다"는 모형 밖 행동 가정(`a=a(e)`, `a'(e)<0`)을 뜻하는 준말로만 쓰도록 본문에 명시했다.
- **내부 일치 확인**: 초록("as the AI becomes more accurate, a_rev moves toward a_c"), 8절("The more accurate the assistant, the closer a_rev moves to a_c"), 명제 2(iv), 검증기 `g2_comparative_statics`(`e` 부호 −1)와 모두 같은 방향이다. `paper/main.tex`의 산문 수치 감사(prose numbers)와 매크로 대조 불일치 0.

### M1 (중대) — 부록 명제 2 증명의 `∂K/∂v1` 식·근거
- **정정**: `∂K/∂v1 = [q0/e−1+v0]/(v1−v0)² > 0 (because q0/e > 1−v0)` →
  `∂K/∂v1 = (1−v0−q0/e)/(v1−v0)² > 0 in the threshold regime (because e>e_low implies q0/e < 1−v0)`.
  기준점 수치: 올바른 식 `+0.476190`, 인쇄식 `−0.476190`이었음.
- **회귀 검사 추가** (`src/verify_theory.py`, `g2_comparative_statics`): 6개 threshold 영역 표본에서 K의 `e, q0, v0, v1` 편미분에 대해 `check_param_signs`(부호 e −1, q0 +1, v0 +1, v1 +1)와 4개 해석식 대비 중심 유한차분 잔차(<1e-5) 검사, 그리고 기준점(`e=0.03,q0=0.02,v0=0.10,v1=0.80`)의 `∂K/∂v1`이 인쇄식과 일치하고 양수임을 고정 확인. 이번에 새로 68개 검사가 추가되어 총 3,867개가 되었다(`g2_comparative_statics` 60→115 = +55, `g5_ceiling` 140→153 = +13).

### M2 (중대) — 명제 5(iii) 실행 가능 조건
- **정정 위치**:
  - `paper/main.tex` 식 (18) 직후: "`a_max(r,k)` is defined iff `τ ≥ e(1−v(s0))^k` (required skill at most s0), stronger than the bound `τ ≥ e(1−v1)^k` for some s≤1 (Proposition 3(ii))".
  - 명제 5(iii): "For `τ ≥ e(1−v(s0))^k` (undefined below this bound) …".
  - 명제 3(ii): "the ceiling is infeasible for every `s∈[0,1]` iff `τ<e(1−v1)^k`" 및 "`r_req(k)` is defined iff `s_req(k)≤s0` (for `s_req(k)>0`, iff `τ≥e(1−v(s0))^k`)".
  - 부록 명제 3 증명: "Implementability needs `s_req(k)≤s0`, i.e. (for `s_req(k)>0`) `τ≥e(1−v(s0))^k`, stronger than `τ≥e(1−v1)^k`".
- **회귀 검사 추가** (`src/verify_theory.py`, `g5_ceiling_routes`): 반례 `e=0.03, k=1, τ=0.0073125`와 `k=2, τ=0.00183984`에 대해 (i) `τ ≥ e(1−v1)^k`, (ii) `τ < e(1−v(s0))^k`, (iii) `s_req(k) > s0=0.875`, (iv) `q_safe is None`, (v) `a_max is None`을 확인하고, `τ = e(1−v(s0))^k + 1e-5` 바로 위에서는 `a_max`가 다시 정의됨을 확인. `s0` 경계가 `v1` 경계보다 강하다는 부등식도 확인.

### m1 — ZIP 내 `paper/main.pdf` 바이트 불일치
- 최종 `main.tex`·표·그림·PDF를 확정한 **뒤 마지막으로** `python3 src/build_package.py`를 실행했다(패키징이 마지막 쓰기 단계). ZIP의 모든 엔트리가 폴더 파일과 바이트 동일함을 `build_package.py`의 단언과 별도 `zipfile` 대조로 확인했다.
- ZIP 엔트리 141개(기존 140개 + 이 `audit_response.md`; `independent_verification_report.md`는 보고서 지침대로 ZIP에 넣지 않음). `zipfile.testzip() is None`, 정렬, 단일 최상위 폴더 `2026-12-ai-deskilling-error-transfer/`.
- 최종 `paper/main.pdf` SHA-256 = `dc1226c2819dbc55af3a6843329c61b26808144a2e4b4d7fc71b57175a3a9823`, 18쪽. ZIP 내 동일 경로 엔트리의 바이트가 이 값과 같다.

### m2 — 명제 5(ii) 문장 자기모순
- "no finite time reaches a floor at or above `s*(a1)` or below `s_start` (the latter needs zero rounds)" →
  "no finite time reaches a floor at or above `s*(a1)`, while a floor at or below `s_start` is already met at round `0` (`t_reach=0`)".
- 부록·코드(`recovery_time_cont`가 `s_floor ≤ s_start`에서 0.0 반환)와 일치.

### m3 — cap 경계 부등호·부록 `q=1−r` 부등호
- 명제 5(iii) 문장: "When `a_max=1` the cap binds, i.e. `r≥1−q_safe(k)`: for `s_req(k)>0` the error equals `τ` at `r=1−q_safe(k)` and is strictly below `τ` for `r>1−q_safe(k)`."
- 부록 명제 5: "if the cap binds (`r≥1−q_safe`) then `q=1−r≤q_safe` (equal at `r=1−q_safe`), so the error is at most `τ`, and strictly below `τ` when `s_req>0` and `r>1−q_safe`." (종전 `q=1−r>q_safe` 부등호 반대를 정정)
- 본문 사례 문장: "The cap binds for `r≥1−q_safe(2)=0.5470`" 및 "the cap binds for `r≥0.5470`"으로 통일. `manuscript_kr.md`·`RESEARCH_INDEX.json`의 "cap binds from r = 0.5470"도 경계 등호를 포함하는 표현으로 정리.

### m4 — 명제 1 경계·정의역
- 명제 1(i): "For `a>a_c` (or `λ≤d`) every starting skill reaches zero in finite time" →
  "For `a>a_c`, and for `λ<d` at any `a≥0`, every starting skill reaches zero in finite time; at `a=a_c` (including `λ=d, a=0`) it converges to zero." (`λ=d, a=0`에서 `ρ=1−λ`의 기하 감소/1스텝 소멸은 부록에 명시)
- 명제 1(ii): `γ`에 대한 strict는 "strictly in `γ` for `a>0` (at `a=0` independent of `γ`)"로 한정.
- 부록 명제 1: "at `a=a_c` the drift vanishes: for `0<λ(1−a_c)<1` the unclamped map `s_{t+1}=ρ(a_c)s_t` converges to zero, while for `ρ(a_c)≤0` the floor sends any `s>0` to zero in one step. If `λ<d`, `a_c<0`…; if `λ=d`, `a_c=0` and `a=0` is the boundary case just described." — 보고서 반례 `λ=2, d=1.5, γ=0.1`(`ρ(a_c)=−0.5238`)를 포함해 비바닥 수렴 조건을 명시.

### m5 — 명제 3 strict 단조성·`s_min≤0` 정의역
- 명제 3(i): 정의역을 `0<s_min≤s0`로 하고 "`s_min≤0`: vacuous, `r_min=0`" 별도 처리. `q_max`·`r_min`의 단조성은 "strictly where interior (`0<s_min<s0`, `0<r_min<1`) and flat where clipped"로 한정.
- 부록 명제 3: "for `s_min≤0`, `r_min=0`" 및 "the signs are strict on the interior and flat where clipped" 추가. 코드 `blind_fraction`이 `s_floor≤0`에 0.0을 반환하는 동작과 일치.
- `manuscript_kr.md` 연구목적 3도 `0<s_min≤s0` 조건을 명시.

### m6 — 명제 5 가설 `0<ρ1<1`
- 가설에 `0<λ(1−a1)<1` 추가(예시 `0<λ≤1`는 생략해 간결화). `t_{1/2}=ln(1/2)/ln ρ1`과 과도기 식이 실수·양수이기 위한 조건이며, 코드 `recovery_halflife`의 ValueError 가드와 일치.

### m7 — 부수 문서·표·그림·문장
- 서론 "four measurable quantities…" → "catch-probability intercept and slope `v0,v1`, human-alone error `q0`, restoration rate `λ`, depreciation `d`, erosion rate `γ` and AI error rate `e`"로 정정(`v0, d` 포함).
- `src/build_tables.py`의 `tab_params` 머리글을 `Block & Parameter 1 & Parameter 2 & Parameter 3`로 수정 → `paper/tables/tab_params.tex` 재생성.
- `src/make_figures.py:93`의 시뮬레이션 원 목록 `p2_a040` → `p2_e030`(기준점 `a=0.40, e=0.03`)으로 수정 → 그림 2 재생성. 존재하지 않는 조건 ID 제거.

## 3. 함께 갱신한 상태 기록(정직성 유지)

- `paper/main.tex` 초록·한계절: "이전 개정본에 대한 제3자 독립검증이 있고 그 대응은 audit response에 있으며, **이 개정본은 독립 재검증을 받지 않았다**"로 표현을 정정.
- `manuscript_kr.md` 상단 상태·검증 수치: 독립검증 1회 수행과 치명 1·중대 2·경미 7 적출→전건 수정, 개정본 재검증 미실행을 명시. 검증 수치를 `12묶음·3867검사, 최대 잔차 1.6e-09`로 갱신.
- `README.md`·`README.ko.md`·`AUDIT_CHECKLIST.md`: 검증 상태 표·폴더 구성·한계절을 갱신(독립검증 1회, 재검증 미실행 명시; `audit_response.md` 추가).
- `knowledge/RESEARCH_INDEX.json` S21: 검증 수치 3867·1.6e-09, `validation.not_run`에 "1차 독립검증 완료·개정본 재검증 미실행", 한계절·artefacts(`independent_verification_report.md`, `audit_response.md`) 갱신.
- `paper/main.tex` preamble에 float 배치 비율(`\topfraction` 등)을 조정해 개정 후에도 18쪽을 유지했다(표·그림 부동체가 별도 페이지로 밀리며 20쪽으로 늘던 것을 방지; 내용 변화 아님).
- `TH-Lab/docs/`는 수정하지 않았다.

## 4. 공통 교훈 (`TH-Lab/knowledge/LESSONS_LEARNED.md`)

일회성 문구·수치 수정은 제외하고, 앞으로 다른 연구에도 적용할 수 있는 것만 5건 추가했다. 마지막 번호는 **L-141**이다.

- **L-137** — "더 정확"처럼 방향 단어는 매크로 값이 아니라 매개변수의 극성(오류율 `e`: 클수록 덜 정확)과 미분 부호로 검사해야 한다. 매크로 감사는 통과하면서 서술이 정리를 반대로 쓰는 역전을 잡지 못함.
- **L-138** — 전체 상태공간의 실행 가능 경계(`τ≥e(1−v1)^k`)와 모형의 도달 가능 정의역 경계(`τ≥e(1−v(s0))^k`)는 다르며, 후자를 정의 문장과 이를 쓰는 모든 명제에 반복해야 한다.
- **L-139** — 부록 증명의 중간 편미분·"because" 부등식도 최종 명제식과 같이 유한차분·부등식 방향으로 검사해야 한다(L-120의 부등식 버전).
- **L-140** — "ZIP이 폴더와 바이트 동일" 주장은 패키징을 마지막 쓰기 단계로 하고, 읽기 전용 감사 게이트가 ZIP 엔트리를 폴더와 다시 비교해야만 유지된다.
- **L-141** — strict 단조성·cap 경계 등호·정의역 가설(`0<ρ<1` 등)은 코드의 분기·절단 경계와 글자 그대로 일치시켜야 한다(경계점 자체를 both-sides 검사에 포함).

## 5. 재검증 파이프라인 결과 (로컬 완결)

| 단계 | 명령 | 결과 |
|---|---|---|
| 이론 검증 | `python3 src/verify_theory.py` | **PASS** — 12묶음 / **3,867검사** / 실패 0 / 최대 잔차 1.602e-09 (K 편미분·M2 반례 회귀 포함) |
| 서지 | `python3 src/verify_bib.py` (live) | **exit 0** — 33/33(arXiv 27·DOI 6) 1차 기록 대조·본문 인용, 오류 0. `main_tex_sha256` 갱신 |
| 표·그림 | `python3 src/build_tables.py` → `python3 src/make_figures.py` | 매크로 134·표 10개, 그림 4개 재생성(그림 2에 `p2_e030` 시뮬레이션 원 포함) |
| LaTeX | `tectonic -X compile paper/main.tex` | rc=0, **18쪽**, Overfull/Underfull/정의 안 된 참조 0 (유일한 메시지는 환경의 Fontconfig 안내) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 134/주장 134, 재생성 변경 0, 수식 주장 18/18, 산문 수 불일치 0, PDF 18쪽, 표 10/10·그림 4/4, 서지 live exit 0, G1–G4 발견 0 |
| 실험 출처 | `python3 src/experiments.py --check` | provenance problems: **0** — 병합 JSON SHA-256 `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f` 불변(실험 재실행·파트 수정 없음) |
| 단위 테스트 | `python3 -m pytest -q tests` (스터디) | **35 passed** |
| 루트 테스트 | `python3 -m pytest -q tests` (TH-Lab 루트) | **25 passed** |
| 패키지 | `python3 src/build_package.py` | `ai_deskilling_package.zip` 재빌드, 141파일, `zipfile.testzip() is None`, 전 엔트리 폴더와 바이트 동일(특히 `paper/main.pdf` SHA-256 `dc1226c2…a9823` 일치) |
| 저장소 감사 | `python3 platform/audit_repo.py` | **AUDIT PASS** — 전 스터디 테스트 PASS, INDEX 스키마 OK, docs 검증 OK, G1–G4 0, 개인정보·절대경로 스캔 0 |
| 독립 재감사(Round 2) | 별도 제3자 독립검증 에이전트(Round 1과 동일), 2026-12-22, 격리 사본 | **9.1/10** — 치명 0·중대 0, 기존 경미 m1–m7 전건 해소 확인, 신규 경미 2건(N1 증가분 표기 65→68, N2 국문 결론 낡은 문장) → 둘 다 마감, 상태 문구 N5 동기화 후 공개 가능. 전 게이트 독립 재실행 PASS |

## 6. 산출물 경로

- 개정 원고(영문): `TH-Lab/studies/2026-12-ai-deskilling-error-transfer/paper/main.tex`
- 개정 PDF(18쪽): `TH-Lab/studies/2026-12-ai-deskilling-error-transfer/paper/main.pdf`
- 국문 요약: `TH-Lab/studies/2026-12-ai-deskilling-error-transfer/manuscript_kr.md`
- 대응 기록(이 문서): `TH-Lab/studies/2026-12-ai-deskilling-error-transfer/audit_response.md`
- 패키지 ZIP: `TH-Lab/studies/2026-12-ai-deskilling-error-transfer/ai_deskilling_package.zip`
- 보존된 검증 보고서(원문 무수정): `TH-Lab/studies/2026-12-ai-deskilling-error-transfer/independent_verification_report.md`
- 갱신된 교훈: `TH-Lab/knowledge/LESSONS_LEARNED.md` (L-137–L-141)
- 갱신된 색인: `TH-Lab/knowledge/RESEARCH_INDEX.json` (S21 항목)

## 7. 남은 사항·검증 한계

- **제3자 독립 재감사(Round 2)**: 별도 독립검증 에이전트가 2026-12-22 개정본을 격리 사본에서 재감사해 **9.1/10**(치명 0·중대 0, 기존 경미 m1–m7 전건 해소, 신규 경미 2건 N1·N2)로 판정했다. N1·N2를 마감하고 N5 상태 문구를 전 문서·색인에 동기화한 뒤 재컴파일·재패키징·ZIP 바이트 재확인을 마쳤다(§8).
- **N1·N2·N5 마감본에 대한 3차 재감사는 미수행**이다(별도 독립검증 에이전트 몫, AGENTS.md 규칙 5).
- 사람 동료심사, 실제 임상·재난·항공·금융 업무 로그 실험, LLM·인간 피험자 실험은 여전히 미수행이며 모든 수치 검사는 저자 측 검증이다.
- 실험 결과 JSON(`results/deskilling_results.json`)과 파트 96개는 수정하지 않았고 SHA-256이 그대로임을 `--check`로 확인했다.
- Git 커밋·푸시와 사이트 게시는 이 마감 작업에서 수행해 Study 21로 라이브 배포했다(§8).

## 8. Round 2 — 2차 독립 재감사 결과 반영과 N1·N2 마감 (2026-12-22)

**대응 대상**: `independent_verification_report.md`의 `## Round 2 — 수정본 재감사 (2026-12-22)` 절(별도 독립검증 에이전트, 종합 **9.1/10** — 치명 0·중대 0, 기존 경미 m1–m7 전건 해소, 신규 경미 2건 N1·N2, 공개 조건부 보류 → 문서 상태 동기화 후 공개 가능).

| 항목 | 내용 |
|---|---|
| 재감사 판정 | **9.1/10**(Round 1 6.5/10 대비 +2.6), 치명 0·중대 0, 기존 m1–m7 전건 해소 확인, 신규 경미 2건(N1·N2) — 내용·수학·수치·재현성·개인정보 차단 사유 0 |
| N1 마감 | 신규 검사 증가분 표기 "65개"를 실제 **+68**(`g2_comparative_statics` 60→115 = +55, `g5_ceiling` 140→153 = +13)로 정정 |
| N2 마감 | `manuscript_kr.md` 결론 마지막 문단의 "독립검증과 동료심사도 아직 받지 않았습니다"를 "제3자 독립검증 1차(6.5/10)와 별도 독립검증 에이전트의 재감사(Round 2, 9.1/10)를 받았고, N1·N2·N5 마감본에 대한 3차 재감사와 인간 동료심사는 아직 받지 않았습니다"로 정정 |
| N5 동기화 | `paper/main.tex` 초록·한계절, `README.md`, `README.ko.md`, `manuscript_kr.md` 상단, `AUDIT_CHECKLIST.md`, `audit_response.md` 5·7절, `knowledge/RESEARCH_INDEX.json` S21에 "제3자 독립 재감사(Round 2) 9.1/10(치명 0·중대 0, 기존 경미 m1–m7 해소, N1·N2 마감; N1·N2·N5 마감본 3차 재감사·인간 동료심사·실제 로그/LLM 실험 미수행)" 상태를 일관되게 반영 |
| 재빌드·재검증 | `src/verify_bib.py`(live)로 `main_tex_sha256` 갱신 → Tectonic 18쪽 무경고 → `src/check_numbers.py --json` PASS(불일치 0, G1–G4 0건) → `src/verify_theory.py` 3,867검사 0실패 → `src/experiments.py --check` 0 → `python3 -m pytest -q tests` 35 passed → `src/build_package.py` ZIP 재빌드(141파일, 전 엔트리 폴더와 바이트 동일) |
| 라이브 배포 | `platform/publish_study.py --id S21`으로 `docs/papers/ai-deskilling-error-transfer.html`·`docs/index.html`·`docs/sitemap.xml`·`docs/assets/` 게시, `docs/validate_site.py --strict` 오류 0·경고 0, `platform/audit_repo.py` AUDIT PASS, `NewtechforLife/TH-Lab-Pickle` `main` 커밋·푸시 및 GitHub Pages `built` 확인 |
| 남은 한계(정직 표기) | N1·N2·N5 마감본에 대한 3차 재감사, 인간 동료심사, 실제 현장 로그·LLM·인간 피험자 실험 미수행 |
