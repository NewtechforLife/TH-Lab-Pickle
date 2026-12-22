# 감사 응답 — Study 20 (2026-12-long-term-memory-poisoning-forgetting)

**대응 대상**: `independent_verification_report.md` — Round 1(별도 제3자 적대적 독립검증 에이전트, 2026-12-22, 종합 **7.8/10** — 치명 0·중대 2·경미 7) 및 Round 2(별도 독립검증 에이전트의 2차 재감사, 2026-12-22, 종합 **9.0/10** — 치명 0·중대 0·미해소 0, 공개 가능, 신규 경미 1건 N1)
**수정일**: 2026-12-22
**결과 요약**: 1차 독립검증 7.8/10 적출 결함(M1·M2, m1–m7) 전건 수정 → 2차 독립 재감사 **9.0/10**(치명 0·중대 0·미해소 0, 공개 가능 판정) → 신규 경미 **N1**(국문 요약 3절의 낡은 문장) 수정·문서·PDF·ZIP 동기화 완료.
**N1 수정분에 대한 3차 재감사, 인간 동료심사, 실제 어시스턴트·LLM·사용자 로그 실험은 실시하지 않았다.**
시뮬레이션 코드(`theory.py`·`env_memory.py`·`env_context.py`·`experiments.py`)는 수정하지 않았으므로
조건 재실행 없이 기존 출처 해시와 병합 JSON SHA-256을 유지했다.

---

## 1. 결함별 수정 내역

| ID | 심각도 | 결함 | 수정 | 검증 |
|---|---|---|---|---|
| M1 | 중대 | 명제 2(ii)가 $x_{\rm sep}$을 $\beta$에 대해 "증가"로 적음(실제로는 감소). 증명은 $\beta$를 언급하지 않고 국문 요약도 "$c,\beta$에 대해 증가"로 잘못 기술 | 명제 2(ii)를 "$p,\alpha,\rho,\beta$에 대해 엄격히 감소, $c$에 대해 엄격히 증가"로 정정. 증명에 분모가 $p,\alpha,\rho,\beta$에 대해 증가함과 $\partial x_{\rm sep}/\partial\beta=-c(1-\rho)\rho\alpha p/[\rho\beta\alpha p-(1-\rho)]^2<0$을 명시. 국문 요약도 "$p,\alpha,\rho,\beta$에 대해 감소, $c$에 대해 증가"로 정정 | g5에 $\beta$ 유한차분 부호 검사와 회귀값 3건 추가(표 3 `p2_beta05` $2.857$ vs `p2_p60` $0.588$). 전체 **123검사 0실패** |
| M2 | 중대 | 명제 4(iv)가 내부 최적에서 $\tau^\star$가 $\kappa$에 대해 항상 감소한다고 적음. $h<v$이면 $\kappa$가 임계 $v/h$ 근처일 때 증가(반례 $v=1,h=0.3,\kappa=4\to4.5$: $0.0608\to0.0857$). 증명의 $z=h\kappa/v>\kappa$는 $h>v$를 암묵 가정 | 명제 4(iv)를 "$h\ge v$일 때 $\kappa$에 대해 감소"로 조건 명시하고 일반 미분 $\partial\tau^\star/\partial\kappa=[1-1/\kappa-\ln(h\kappa/v)]/[\lambda_A(\kappa-1)^2]$, 부호 $-\operatorname{sign}[\ln(h\kappa/v)-(1-1/\kappa)]$를 병기. 증명·부록에 $h\ge v$의 $z\ge\kappa$ 논증과 $h<v$ 반례를 별도 서술. 국문 요약에도 같은 조건·일반 부호 반영 | g10에 반례 회귀 검사 3건과 일반 부호 격자 검사 60건(양의 미분 47·음의 미분 13) 추가. 전체 **463검사 0실패** |
| m1 | 경미 | 명제 1 경계 서술 불일치: $p=p_c$에서 $G=1$(기대 불변)인데 "grows"라 적음, (iv) $\beta\le\beta_c$는 경계에서 상수라 "blocked"와 어긋남, (ii) "strictly when $\alpha>0$"은 $p_c=1$에서 성립 안 함, `README.ko.md`의 "β_c 이하" | (i) "기대가 0으로 감쇠하지 않음 iff $p\ge p_c$($p=p_c$에서 $x_0$로 일정, $G=1$), 무한 성장 iff $p>p_c$"로 분리. (ii) "$p_c\le1$일 때 $p_c^{\rm typ}\ge p_c$, $\alpha>0$이고 $p_c<1$일 때 엄밀"로 정정. (iv) $\beta<\beta_c$에서 평균 고착 차단, $\beta=\beta_c$는 $G=1$로 기대 일정임을 명시. 정의 문장에 상수 경계 $G=1$ 포함을 밝힘. 국문 요약·`README.ko.md`도 $\beta_c$ 미만으로 정정 | 명제 문장·증명·국문 요약·README.ko 수동 대조, 수치·표 변화 없음 |
| m2 | 경미 | 명제 3 표현: (ii) "zero iff $c=1$"에 $x>0$ 전제 누락, (v) $x\ge1$로 묶어 $x=1$에서 식 (12)가 $0/0$ 형태가 됨 | (ii) "for $x>0$, zero iff $c=1$"로 전제 명시. (v) $x>1$과 $x=1$을 분리해 $x=1$에서의 직접 합 극한 $H-\sum_{d=1}^{\min\{D,H\}}c^d$($c=1$이면 $H-\min(D,H)$)를 명시하고 무한 합은 여전히 발산함을 서술. 증명도 같은 극한 반영. 국문 요약도 $x>1$·$x=1$ 분리 서술 | 수동 대조·수치 변화 없음 |
| m3 | 경미 | 명제 5(iii) 증명이 엄격성 근거로 "$V(B)$의 엄격 오목성"을 들어 한 단계 건너뜀 | 균등점이 최적이면 모든 내부 계층에서 KKT 정착 조건 $V_t=\eta H_t\kappa_t u^{\kappa_t-1}$이 같은 승수 $\eta$로 성립하고, 공통 지수에서 $V_t/H_t=\eta\kappa u^{\kappa-1}$이라 모든 $V_t/H_t$가 같아야 함을 직접 논증. 비율이 모두 같지 않으면 균등점은 최적이 아니므로 부등호가 엄격 | 수동 검토, 수치 영향 없음 |
| m4 | 경미 | `src/verify_theory.py` g5는 $\beta$를, g10은 $h<v$ 내부점을 검사하지 않아 M1·M2를 놓침 | g5 비교정태 목록에 $\beta$ 유한차분 부호 추가 + 표 3 반증값($2.857$ vs $0.588$) 회귀 검사 3건. g10에 반례 $v=1,h=0.3,\kappa=4\to4.5$ 값·증가 검사 3건 + $h<v$ 격자 일반 부호 검사 60건 추가(난수 스트림 미소비, 결정론적) | g5 **123검사**, g10 **463검사**, 전체 **12묶음 10753검사 0실패**, 최대 잔차 `1.111e-08`(불변) |
| m5 | 경미 | `src/formula_claims.py` `status()`가 `None`을 받으면 `abs(a-b)`에서 `TypeError` 트레이스백 | 비교 루프에서 `None`·비유한값을 먼저 검출해 명명된 `FAIL` 항목으로 기록하고, `TypeError`/`ValueError`도 잡아 `comparison failed` 사유로 남김 | 변조 시험: `theory.x_separatrix`를 `None` 반환으로 바꿔 `formula_claims.status()` 호출 → 예외 없이 `n_fail=1`, `eq:xsep` / `None value from claim or theory` 기록 |
| m6 | 경미 | G3(그림 대조)가 `regenerate()` 이후에 실행되어 변조 그림이 이미 원본으로 덮어써진 뒤 0건 보고 | `src/check_numbers.py`에서 `static_pregate()`(G1–G4)를 `regenerate()`보다 먼저 실행하도록 순서 변경. 재생성 변경 목록(`regenerated_mismatches`)은 종전대로 유지 | 격리 사본에서 `figures/fig2_erasure.png`를 `fig1` 바이트로 바꾸고 1회 실행 → `G3_figures`가 `figures/fig2_erasure.png differs byte-wise from paper/figures/fig2_erasure.png`를 직접 보고, `regenerated_mismatches`에도 같은 파일 기록, `VERDICT: FAIL` |
| m7 | 경미 | 게이트 밖 문서 수치 정합·문서 위생: 빈 `latex/` 스켈레톤 잔재, README/국문 요약/INDEX 상태 문구의 독립검증 미실시 표기 | 빈 `latex/` 폴더(`.gitkeep`만 존재) 제거, `AUDIT_CHECKLIST.md`의 G3 경로 표기 정정, README·README.ko·manuscript_kr·AUDIT_CHECKLIST·`knowledge/RESEARCH_INDEX.json`(S20) 상태 문구를 "1차 독립검증 7.8/10 적출 결함(M1·M2, m1–m7) 수정·자체 게이트 재검증 완료, 2차 독립 재감사 미수행"으로 동기화. 핵심 수치(10753검사, 95매크로, 9표, 4그림, 24수식 주장, 44서지, 34테스트, 18쪽, SHA-256) 전 항목 수동 대조 | `check_numbers.py` G2 0건, `platform/audit_repo.py --skip-tests` PASS |

---

## 2. M1 — 명제 2(ii) $\beta$ 비교정태 부호 정정

- **위치**: `paper/main.tex` 명제 2(ii) 및 그 증명, `manuscript_kr.md` §2 항목 2, `src/verify_theory.py` g5.
- **잘못**: "$x_{\rm sep}$은 $p,\alpha,\rho$에 대해 감소, $c,\beta$에 대해 증가". 실제
  $x_{\rm sep}=\dfrac{c(1-\rho)}{\rho\beta\alpha p-(1-\rho)}$에서
  $\partial x_{\rm sep}/\partial\beta=-\dfrac{c(1-\rho)\rho\alpha p}{[\rho\beta\alpha p-(1-\rho)]^2}<0$.
  논문 표 3의 `p2_beta05`($\beta=0.50$, $p=0.60$) $x_{\rm sep}=2.857$과 `p2_p60`($\beta=1.00$, $p=0.60$)
  $x_{\rm sep}=0.588$이 그대로 반증한다.
- **수정**: 명제 2(ii)를 "$p,\alpha,\rho,\beta$에 대해 엄격히 감소, $c$에 대해 엄격히 증가"로 바꾸고,
  증명에 분모가 $p,\alpha,\rho,\beta$에 대해 증가함과 $\partial x_{\rm sep}/\partial\beta<0$의 명시식을
  넣었다. 국문 요약도 같은 방향으로 고쳤다.
- **회귀 검사**: g5의 유한차분 부호 목록에 `beta`를 추가했고(표본 60회 중 경계 통과 표본에서 부호 검사),
  $p=0.60$에서 $\beta=0.5$ 값 $2.857142857$과 $\beta=1$ 값 $0.588235294$를 고정 회귀값으로 확인한다.
  표·수치·그림은 변하지 않았다.

## 3. M2 — 명제 4(iv) $\kappa$ 단조성 조건 명시

- **위치**: `paper/main.tex` 명제 4(iv), 그 증명, 부록 증명, "Reading the numbers" $\kappa$ 해설,
  `manuscript_kr.md` §2 항목 4, `src/verify_theory.py` g10.
- **잘못**: 내부 최적 조건은 $h\kappa>v$뿐인데 $\tau^\star$가 $\kappa$에 대해 항상 감소한다고 적었다.
  $\partial\tau^\star/\partial\kappa=[1-1/\kappa-\ln(h\kappa/v)]/[\lambda_A(\kappa-1)^2]$이므로
  $h<v$이고 $\kappa$가 $v/h$ 근처면 양수가 된다(반례 $v=1,h=0.3$에서
  $\tau^\star(4)=\ln(1.2)/3\approx0.0608$, $\tau^\star(4.5)=\ln(1.35)/3.5\approx0.0857$).
- **수정**: 명제 4(iv)를 "$h\ge v$일 때 $\kappa$에 대해 감소"로 조건부로 적고, 일반 미분과 부호
  $-\operatorname{sign}[\ln(h\kappa/v)-(1-1/\kappa)]$를 병기했다. 증명은 $h\ge v$이면
  $z=h\kappa/v\ge\kappa>1$이라 $\ln z\ge\ln\kappa>1-1/\kappa$로 미분이 음이고, $h<v$이면 내부 구간
  $\kappa>v/h$의 경계 근처에서 증가한다는 것과 위 반례를 별도 서술한다. 부록 증명과 $\kappa$ 해설에도
  $h\ge v$ 조건을 반영했다. 기준 설정($h=10>v=1$)과 표 5의 $\kappa=2,3,4$ 값은 조건을 만족하므로
  수치·표·그림 변화는 없다.
- **회귀 검사**: g10에 반례 값 일치·증가 검사 3건과 $h<v$ 격자($v\in\{1,2,3\}$, $h\in\{0.1,0.3,0.5,0.8\}$,
  $\kappa=(v/h)\times\{1.01,1.1,1.5,2,3\}$) 일반 부호 검사 60건을 추가했다. 격자에서 유한차분 미분이
  양인 점 47개·음인 점 13개로 양쪽 부호를 모두 포함한다. 난수 생성기를 새로 쓰지 않아 다른 묶음의
  표본 스트림은 변하지 않았다.

## 4. m1–m3 — 명제 문장·증명 문구 정정

- **m1**: `paper/main.tex` 명제 1 앞 정의에 상수 경계 $G=1$ 포함을 명시, (i)을 "$p\ge p_c$에서
  0으로 감쇠하지 않음(단, $p=p_c$이면 $x_0$로 일정, $G=1$), $p>p_c$에서 무한 성장"으로 분리, (ii)에
  $\alpha>0$과 $p_c<1$ 조건을 명시, (iv)를 $\beta<\beta_c$에서 평균 고착 차단·$\beta=\beta_c$에서
  $G=1$ 상수로 정정하고 전형 경로도 $\beta<\beta_c^{\rm typ}$에서 감쇠함을 적었다. 증명의 엄격성 문장에도
  같은 조건을 반영했다. `README.ko.md`의 "β_c 이하"를 "β_c 미만"으로, `manuscript_kr.md`의
  $\beta\le\beta_c$도 같은 내용으로 정정했다.
- **m2**: `paper/main.tex` 명제 3(ii)에 "for $x>0$" 전제를 명시하고, (v)를 $x>1$과 $x=1$로 분리해
  $x=1$에서 식 (12)의 직접 합 극한 $H-\sum_{d=1}^{\min\{D,H\}}c^d$($c=1$이면 $H-\min(D,H)$)를 적었다.
  증명 (v)에도 같은 극한을 추가하고 국문 요약을 맞췄다.
- **m3**: `paper/main.tex` 부록 명제 5 증명의 "strict concavity of the value function" 문장을 제거하고,
  균등점이 최적이면 모든 계층에서 KKT 정착 조건 $V_t=\eta H_t\kappa_t u^{\kappa_t-1}$이 성립해
  공통 지수에서는 모든 $V_t/H_t$가 같아야 한다는 직접 논증으로 바꿨다.

## 5. m4–m6 — 검증기 보강과 변조 시험

- **m4**는 §2·§3의 회귀 검사로 반영했다. `verify_theory.py` 전체 검사 수는 10,667 → **10,753**
  (g5 100→123, g10 400→463, 나머지 묶음 불변), 실패 0, 최대 잔차 `1.111e-08`(불변).
- **m5**: `src/formula_claims.py` `status()`의 비교를 안전 루프로 바꿔 `None`·비유한값·비수치를
  명명된 `FAIL` 항목으로 기록한다. 격리 시험에서 `theory.x_separatrix`가 `None`을 내도록 바꿨을 때
  `n_fail=1`, `{'label': 'eq:xsep', 'detail': 'point 0: None value from claim or theory [...]'}`로
  깔끔하게 실패하고 트레이스백이 사라졌다.
- **m6**: `src/check_numbers.py`에서 `static_pregate()`(G1–G4)를 `regenerate()` 앞으로 옮겼다.
  격리 사본에서 `figures/fig2_erasure.png`를 다른 그림 바이트로 변조하고 1회 실행했을 때
  `G3_figures`가 바이트 불일치를 직접 보고하고 `regenerated_mismatches`에도 같은 파일이 남았다.

## 6. m7 — 문서 위생·수치 정합성 대조

- 빈 `latex/` 폴더(`.gitkeep`만 있는 잔재)를 제거했다.
- `README.md`·`README.ko.md`·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`(S20)의
  상태 문구를 "**1차 독립검증 7.8/10 적출 결함(M1·M2, m1–m7) 수정·자체 게이트 재검증 완료, 2차 독립 재감사
  미수행**"으로 동기화했다.
- 핵심 수치를 최종 대조했다: 이론 검증 12묶음 10,753검사·실패 0·최대 잔차 1.1e-08, 67조건×30시드,
  pytest 34개 통과, 매크로 95, 표 9, 그림 4, 수식 주장 24, 참고문헌 44개(arXiv 37·DOI 7),
  PDF 18쪽, 병합 JSON SHA-256 `1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416`,
  정적 사전 게이트 G1–G4 0건. 모든 문서에서 일치함을 확인했다.
- `src/build_package.py`의 `INCLUDE_TOP`에 `independent_verification_report.md`와 `audit_response.md`를
  추가해 ZIP에 두 보고서가 들어가게 했다.

---

## 7. 최종 재검증 결과 (2026-12-22, 수정 후)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **34 passed** (0.18 s) |
| 독립 경로 이론 검증 | `python3 src/verify_theory.py` | **PASS** — 12묶음 / **10,753검사** / 실패 0 / 최대 잔차 1.111e-08 (g5 123, g10 463) |
| 서지 검증(live) | `python3 src/verify_bib.py` | **PASS** — 44개(arXiv 37·DOI 7), 44개 1차 기록 일치, 44개 본문 인용, 오류 0; `main_tex_sha256` `03cb4ea4a969128209a2f284f2c6adc99e16006b71d38be2dc4b860777334ee6`(수정된 `main.tex`)로 갱신, `refs_bib_sha256` `878695170e5abd71b60a20c5dc23fbfef372f5f1efe1a58c54cc1a1676a483dc` |
| 수치 감사(live 포함) | `python3 src/check_numbers.py --json` | **VERDICT: PASS (0 mismatches)** — 매크로 95/주장 95, 재생성 변경 0, 수식 주장 24/24, 산문 수 불일치 0, PDF 18쪽, G1–G4 0건(G1 0, G2 0, G3 0, G4 0), 서지 live `exit 0`, 파트 출처 문제 0 |
| 시뮬레이션 출처 | `python3 src/experiments.py --check` | provenance problems: **0**; 병합 JSON SHA-256 `1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416` 유지; `code_sha256` `66f37f1f648a53825f1cd6c3ca4984135e0ea2a7742b3853c85d770326d0db28` 유지(시뮬레이션 코드 미변경) |
| LaTeX | `tectonic -X compile paper/main.tex` | **18쪽**, rc=0, LaTeX 경고·Overfull·Underfull·미정의 참조 0, `??` 0 |
| 패키지 | `python3 src/build_package.py` | `long_term_memory_package.zip` **112개 엔트리** 재빌드, 정렬, 단일 최상위 폴더, `testzip() is None`, 폴더 파일과 전부 바이트 동일, 두 보고서(`independent_verification_report.md`·`audit_response.md`) 포함 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS**, INDEX 스키마·경로 OK, docs 검증 OK, 공통 패턴·개인정보·절대경로 0건 |

**변조·가드 회귀 시험(격리 사본)**: (1) `theory.x_separatrix` → `None` 반환 시 `formula_claims.status()`가
트레이스백 없이 `eq:xsep` 명명 `FAIL`을 기록, (2) 그림 PNG 바이트 변조 시 1회 실행에서 `G3_figures`가
직접 불일치를 보고하고 `VERDICT: FAIL`, (3) $\beta$ 부호 회귀와 $h<v$ 일반 부호 격자 회귀가
`verify_theory.py`에서 통과.

---

## 8. 교훈 반영과 남은 항목

- **`knowledge/LESSONS_LEARNED.md`**(공통 적용 대상만 선별, 사용자 2026-12-18 원칙):
  - **L-133 (신규)**: 비교정태 검사는 닫힌 해에 인쇄된 모든 파라미터를 빠짐없이 검사하고, 각 영역 경계
    (`h≥v`, `κ>v/h` 등) 양쪽을 표본으로 채우며 반례를 회귀 검사로 고정하라(M1·M2·m4).
  - **L-134 (신규)**: 디스크 산출물을 비교하는 정적 게이트는 제자리 재생성 단계보다 먼저 실행하라.
    순서가 뒤바뀌면 변조 증거가 먼저 복원되어 G3가 0건을 보고한다(m6).
  - **L-130 (확장)**: 수치 비교도 `None`·비유한값(특히 NaN)·비수치 값을 명명된 `FAIL` 행으로
    처리해 트레이스백이나 조용한 통과를 막아라(m5).
  - 다음 번호 포인터는 `*Next id: L-135.*`로 갱신했다.
- **미수행(정직 표기)**: 2차 독립 재감사(별도 독립검증 에이전트 몫, AGENTS.md 규칙 5), 인간 동료심사,
  실제 어시스턴트·LLM·사용자 로그 실험, `docs/` 배포·커밋·푸시(이번 작업 경계상 금지).

---

## 9. Round 2 — 2차 독립 재감사 결과 반영과 N1 마감 (2026-12-22)

**대응 대상**: `independent_verification_report.md` 의 `## Round 2` 절 (별도 독립검증 에이전트, 2026-12-22,
종합 **9.0/10** — 치명 0·중대 0·미해소 0, 공개 가능 판정).

| 항목 | 내용 |
|---|---|
| 재감사 판정 | **9.0/10** (+1.2), 치명 0·중대 0·미해소 0, **공개 가능**. M1·M2·m1–m7 전건 해소 확인, 변조 시험 4종(및 약변조 1종) 탐지 확인, 격리 사본 게이트 8종 PASS(34테스트·10,753검사 0실패·최대 잔차 1.111e-08·매크로 95·수식 주장 24·G1–G4 0건·PDF 18쪽 무경고·ZIP 112엔트리 바이트 동일·AUDIT PASS) |
| 신규 경미 N1 | `manuscript_kr.md` 3절 마지막 문단의 낡은 문장("별도 독립 검증 기관(에이전트)의 감사와 동료심사도 아직 받지 않았습니다")을 "1차·2차 독립검증은 받았으나 N1 수정분에 대한 3차 재감사와 동료심사는 아직 받지 않았습니다"로 정정 (수치·게이트 영향 없음) |
| Round 2 반영 동기화 | `manuscript_kr.md` 상단 상태 줄·3절, `README.md`, `README.ko.md`, `AUDIT_CHECKLIST.md`, `knowledge/RESEARCH_INDEX.json`(S20 `limitations`·`validation.measured`·`validation.not_run`·`open_gaps`), `paper/main.tex` 초록·5절·한계·AI 활용 공시의 "second independent re-audit" 문구를 9.0/10·0치명·0중대·0미해소·N1 수정·3차 재감사 미수행으로 갱신 |
| 재빌드·재검증 | `src/verify_bib.py`(live)로 `main_tex_sha256` 갱신 → `src/build_tables.py` → `src/make_figures.py` → Tectonic 18쪽 무경고 → `src/check_numbers.py --json` PASS(불일치 0, G1–G4 0건) → `src/build_package.py` ZIP 재빌드(112엔트리, 비공개 패턴 파일 미포함) → `pytest -q tests` → `src/verify_theory.py` → `src/experiments.py --check` |
| 라이브 배포 | `platform/publish_study.py --id S20`으로 `docs/papers/long-term-memory-poisoning-forgetting.html`·`docs/index.html`·`docs/sitemap.xml`·`docs/assets/` 게시, `docs/validate_site.py --strict` 오류 0·경고 0, `platform/audit_repo.py` AUDIT PASS, `NewtechforLife/TH-Lab-Pickle` `main` 푸시 및 GitHub Pages `built` 확인 |
| 남은 한계(정직 표기) | N1 수정분에 대한 3차 재감사, 인간 동료심사, 실제 어시스턴트·LLM·사용자 로그 실험은 미수행 |
