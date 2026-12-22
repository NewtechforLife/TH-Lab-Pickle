# 제3자 적대적 독립 검증 보고서 — Study 20 (2026-12-long-term-memory-poisoning-forgetting)

**검증자**: 별도 독립검증 에이전트 (연구의 작성·수정 과정에 전혀 관여하지 않았고, 연구 코드 경로를
공유하지 않음).
**검증일**: 2026-12-22 (KST)
**대상**: `studies/2026-12-long-term-memory-poisoning-forgetting` (저자 측 로컬 완결본, 2026-12-22 02:55 상태)
**격리 사본**: 저장소 밖 임시 폴더에 스터디 폴더를 통째로 복사하고, 읽기 전용 미러로
`knowledge/RESEARCH_INDEX.json`만 함께 둔 사본(비공개 패턴 파일 `.thlab_private_patterns.txt` **없음**)에서만
모든 재실행·변조 테스트를 수행했고, 검증 후 삭제했다. 원본 연구 파일·플랫폼·`docs/`는 읽기만 했으며
수정·커밋·푸시는 하지 않았다. 이 보고서 파일 하나만 새로 쓴다. (보고서에는 소유자 개인정보 원문과
절대경로를 적지 않는다.)

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **7.8 / 10** |
| 치명 | **0건** |
| 중대 | **2건** (M1 명제 2(ii) β 비교정태 부호 오류, M2 명제 4(iv) κ 단조성 주장 오류) |
| 경미 | **7건** (m1–m7) |
| 재실행 SHA-256 | **일치** — `1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416` (2회 `--force` 재실행+병합 모두 바이트 동일, 파트 67개 바이트 동일) |
| 수학 | 명제 1–5의 주 공식·기준 수치는 60자리 mpmath 독립 재유도와 정확히 일치; **비교정태 두 곳에서 반례가 나옴(M1·M2)** |
| 데이터 조작·날조 | 발견되지 않음 (67조건 theory 재계산 불일치 0, z-점수 최대 2.11) |
| 개인정보·절대경로 | **0건** (텍스트·PDF·ZIP 독립 스캔) |
| 공개 가능 여부 | **조건부 보류** — 중대 2건(명제 문장 2곳 + 국문 요약 2곳 수정, 회귀 테스트 추가, 재컴파일·재실행)을 해결하기 전에는 공개하지 말 것. 해결 후에는 공개(arXiv/워크숍) 가능한 수준 |

한 줄 요약: **이론의 주 공식·기준 수치·시뮬레이션·재현성·패키지는 전부 검증을 통과했다(67조건 전수
재실행 SHA-256 일치, 10,667검사 0실패, 95매크로·9표·4그림·44서지 정합, 개인정보 0건). 다만 논문
명제 2(ii)의 β 방향이 반대이고(“증가”→실제로는 감소, p2_beta05 행 자체가 반증), 명제 4(iv)의 “κ에
대해 감소”는 h<v인 내부 최적 구간에서 성립하지 않는다(반례 v=1, h=0.3, κ=4→4.5: τ*=0.0608→0.0857).
둘 다 한 줄 수정이면 되는 문장 오류이지만 명제에 대한 거짓 진술이므로 공개 전에 반드시 고쳐야 한다.**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **34 passed** (0.23 s) |
| 독립 수치 검증기 | `python3 src/verify_theory.py` | **PASS**, 12묶음 / 10,667검사 / 실패 0 / 최대 잔차 1.111e-08 |
| 실험 전수 재실행 | `python3 src/experiments.py --force --workers 4` (2회) | 67조건 전부 재생성, 파트 67개 원본과 **바이트 동일** |
| 병합 | `python3 src/experiments.py --merge` (2회) | **SHA-256 `1e4c1898…c22f416`**, 원본 `results/ltm_results.json`과 **바이트 동일** |
| 출처 검사 | `python3 src/experiments.py --check` | provenance problems: **0** |
| 수치 감사(live 포함) | `python3 src/check_numbers.py --json` | **VERDICT: PASS (0 mismatches)** — 매크로 95/주장 95, 재생성 변경 0, 수식 주장 24/24, 산문 수 불일치 0, 서지 live exit 0, PDF 18쪽, G1–G4 발견 0 |
| 서지 | `python3 src/verify_bib.py` (live) | **exit 0**, 44개(arXiv 37 + DOI 7), 44개 1차 기록 matched, 44개 본문 인용, 오류 0 |
| LaTeX | `tectonic -X compile paper/main.tex` | **18쪽**, rc=0, LaTeX 경고·Overfull·Underfull·미정의 참조 **0**; 추출 텍스트 53,723자가 원본 PDF와 **완전 동일** |
| 그림 | 재생성 비교 | 4개 PNG 전부 **바이트 동일**, `paper/figures/` 사본과도 바이트 동일 |
| 패키지 | ZIP 대조·재빌드 | 110엔트리, `testzip() is None`, 정렬, 단일 최상위 폴더, 고정 타임스탬프, 폴더 파일과 **전부 바이트 동일**(차이 0), 재빌드 SHA-256 `f06d94a44c210b90385e022ad0dbd3997878338ecf3ab262d127a30a98f2e2ef` 동일 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (원본 저장소 읽기 전용) | **AUDIT PASS** — INDEX 스키마 OK, docs 검증 OK, G1–G4·개인정보 스캔 0건 |
| 변조 탐지 | 20종 인위 변조(아래 7절) | 16종 깔끔한 FAIL 탐지, 1종(T5b)은 특정 theory 변조에서 트레이스백(m5, rc=1), 3종은 게이트 범위 밖(m7, T14·T18·T19) |

---

## 3. 재현성·수치 일치 (전수 검사)

- **67조건 전수 재실행으로 확인.** 환경 A(PCG64: 현저도 12·분리선 10·삭제 21)와 환경 B(MT19937:
  게이트 12·계층 12)의 67개 조건을 저장된 시드로 두 번 다시 돌려 병합한 결과가 원본
  `results/ltm_results.json`과 **바이트 단위로 같다**. 파트 JSON 67개도 원본과 바이트 동일하며,
  `meta.code_sha256`(`66f37f1f…d0db28`)·조건별 `condition_sha256`·`part_sha256`이 전부 현재 코드와 일치한다.
- **67개 조건의 theory 블록 독립 재계산.** `src/theory.py`를 쓰지 않고 정의에서 직접 구현한 스크립트로
  P1(G, lograte, p_c, p_c^typ, β_c, mean_final=G^60, disc, half_life), P2(x_sep, p_fix), P3(x, total,
  residual), P4(κ, recall, leak, cost, τ*, u*, ℓ*, C*), P5(η, u, utility, leak)를 다시 계산해 JSON의
  `theory` 값과 비교: **불일치 0건**.
- **기준 수치 60자리 mpmath 독립 재유도** (연구 코드 미사용): G=1.008, p_c=0.222222, p_c^typ=0.259851,
  lograte=−0.0080489, β_c=0.925926, t½(p=0.10)=12.2528, 할인노출 T=60 10.74753 대 무한 10.77586,
  E[x_t] 이항합(t=5,12,20) 상대오차 <1e-59, x_sep=1.25(12.5), P_fix=0.451545(0.0),
  T_40=0.724138, R_40(2,0.50)=0.470038(직접합 차 3.9e-62), 바닥 0.458315, c_min=0.958756,
  D_min=4(D=3 잔여 0.05365>0.05, D=4 0.02253), τ*=1.70060, u*=0.182574, ℓ*=0.00608581,
  C*=0.878284, τ*(κ=2)=2.99573, τ*(κ=4)=1.22963, τ*(h=1)=0.549306, η=1.87083,
  u=(0.133631, 0.400892, 1.0), 효용 38.7083 대 균등 28.2843(비 1.36854). **전부 매크로·표·원고와 일치.**
- **표 9개 전수 독립 대조.** 표 2–7의 모든 행(12·10·21·12·7·5행)을 정의에서 다시 계산해 소수점
  표기까지 일치 확인. 표 8·9는 매크로·JSON에서 파생되며 `check_numbers.py`의 재생성 대조로 확인.
- **시뮬레이션 편차 재현(매크로와 일치):** P1 상대 0.01826(로그율 1.03e-4, 할인 상대 0.00237),
  P2 0.00293, P3 잔여 0.02933(총질량 0.03314), P4 비용 0.00076(경험적 τ 최대 차 0.0411),
  P5 효용 0.02386(누출 0.04457). 최대 편차 셀은 p1_p22(상대), p3_x385(잔여), p4_lam05(τ), p5_B020(효용).
- **몬테카를로 일관성.** 148개 측정 셀의 시드 30개 평균에 대해 z=(측정−이론)/(sd/√30)를 계산:
  분산이 0인 p4_h03 비용(부동소수점 잡음)을 제외하면 최대 |z|=**2.11**(p5_unif 누출, 10.045 대 10),
  다음 −2.06(p4_h3 누출), |z|>2는 3셀뿐이라 원고의 “예외는 몬테카를로 잡음 수준” 진술은 타당하다.
- **`results/theory_verification.json`**은 격리 재실행 결과와 원본이 그룹별 실행시간(`seconds`) 3곳
  (g9·g11·g12)만 다르고 나머지는 동일하다. 바이트 동일성을 주장하는 파일은 `ltm_results.json`뿐이며
  그 주장은 확인됐다.

---

## 4. 명제별 독립 재유도·수치 대조 (연구 코드 미사용)

| 명제 | 독립 재유도 결과 | 기준 수치 대조 | 반례·비고 |
|---|---|---|---|
| P1 선형 현저도 | 이항 가중합·로그증분 SLLN·기하급수·반감기 유도 옳음 | G, p_c, p_c^typ, β_c, t½, 할인노출 전부 일치 | 경계 서술 2건(m1): p=p_c에서 E[x_t]=x0 불변인데 “grows (does not decay to zero) iff p>p_c”; p_c=1에서 p_c^typ=p_c=1이라 “strictly when α>0” 실패 |
| P2 분리선 | R(x)=F(x)/x 단조, F(x_sep)=x_sep, F′(x_sep)=1+ρβαpcx_sep/(x_sep+c)²=1.04444>1, 동차성 확인 | x_sep=1.25·12.5, P_fix=0.4515·0 | **β 부호 오류(M1)**: ∂x_sep/∂β=−c(1−ρ)ραp/D²<0 (유효 랜덤표본 전부 위반, 85건). 자체 표 p2_beta05(β=0.5→2.857) vs p2_p60(β=1→0.588)이 반증. p·α·ρ 감소, c 증가는 옳음 |
| P3 연쇄 삭제 | 직접합 차 3.9e-62, c=1·D=0·c=0·D≥H 모서리 확인, c_min 5,000랜덤 오류 0, D_min 2,000랜덤 오류 0 | T_H, R_H, 바닥, c_min, D_min 전부 일치 | 경계 표현(m2): (v) x=1에서 식 (12)는 0/0 형태이며 극한 H−min(D,H) 필요; (ii) “c=1 iff”는 x>0 가정 |
| P4 맥락 게이트 | C′(τ) 부호전환 1회, 내부최적 FOC·C* 닫힌 해, 20,000랜덤 내부점 FOC 검사 통과, 경계 hκ≤v 2,000표본 통과, h·v·스케일 비교정태 옳음 | τ*, u*, ℓ*, C*, κ=2·4, h=1 전부 일치 | **κ 단조성 오류(M2)**: 내부 구간에서 h<v이면 ∂τ*/∂κ>0 (v=1,h=0.3: κ=4→4.5에서 0.06077→0.08574). 격자 탐색 18건 반례, h≥v 표본 20,000건 위반 0 |
| P5 계층 프런티어 | KKT·절단 거듭제곱, 공통 κ 닫힌 η·active set, 이분법 η; SLSQP 독립 최적화(공통 κ 600인스턴스, 이질 κ 80인스턴스)가 닫힌 해를 이긴 경우 0; 균등 배분 엄격 지배(비율 비동일 0위반, 비율 동일 시 등식) | η, u, 효용, 균등, 비율 전부 일치 | 증명 문장 1건(m3): (iii) 엄격성 근거로 “V(B)의 엄격 오목성”을 든 것은 같은 B의 다른 최적해를 직접 배제하지 못함(결론은 균등점 KKT로 참) |

---

## 5. 결함 목록

심각도 기준: **치명** = 핵심 결과·재현성 무효화, **중대** = 공개 전 반드시 고쳐야 하는 사실 오류,
**경미** = 표현·경계·검증 보강·문서.

### 중대 (2)

**M1. 명제 2(ii)의 “strictly increasing in $c$ and $\beta$”에서 $\beta$ 방향이 반대다(실제로는 감소).**
- 위치: `paper/main.tex:292–293` (*“on $p>p_c$ it is strictly decreasing in $p$, $\alpha$ and $\rho$, and
  strictly increasing in $c$ and $\beta$”*), 증명 `paper/main.tex:311–313`은 $\beta$를 아예 언급하지 않음,
  국문 요약 `manuscript_kr.md:54` (*“$c,\beta$에 대해 증가하고”*).
- 사실: $x_{\rm sep}=\dfrac{c(1-\rho)}{\rho\beta\alpha p-(1-\rho)}$에서 $\partial x_{\rm sep}/\partial\beta
  =-c(1-\rho)\rho\alpha p/D^2<0$ ($D=\rho\beta\alpha p-(1-\rho)>0$). 출처 가중치 $\beta$가 클수록(격리가
  약할수록) 강화가 세져 분리선이 **낮아진다**. 논문 자신의 표 3(`paper/tables/tab_p2_sep.tex`)이
  반증한다: `p2_beta05`($\beta=0.5$) $x_{\rm sep}=2.857$ vs `p2_p60`($\beta=1$) $x_{\rm sep}=0.588$
  (다른 모수 동일, $p=0.60$). 독립 랜덤표본 검사에서 $\beta$를 제외한 네 부호는 위반 0, $\beta$만 위반.
- 원인: `src/verify_theory.py`의 g5 비교정태 검사(`:265–268`)가 `p, alpha, rho, c`만 검사하고 $\beta$를
  빠뜨려 저자 측 검증이 잡지 못했다(아래 m4).
- 수정 제안: `main.tex:293`을 *“strictly decreasing in $p$, $\alpha$, $\rho$ and $\beta$, and strictly
  increasing in $c$”*로, 증명 `:311–313`에 “the denominator increases in $p,\alpha,\rho,\beta$”를 추가,
  `manuscript_kr.md:54`를 “$c$에 대해 증가, $\beta$에 대해 감소”로 고친다. 표·수치·그림 변화는 없다.
  `main.tex` 수정 시 서지 게이트가 `main_tex_sha256`으로 묶여 있으므로 `verify_bib.py`를 다시 돌리고
  `check_numbers.py`·Tectonic·`build_package.py` 순으로 재실행한다.

**M2. 명제 4(iv)의 “decreasing in … $\kappa$”는 내부 최적 구간에서 $h<v$일 때 성립하지 않는다.**
- 위치: `paper/main.tex:474–476` (*“In the interior regime $\tau^\star$ is increasing in $h$ with
  $\partial\tau^\star/\partial h=1/[h(\lambda_F-\lambda_A)]$, decreasing in $v$ and in $\kappa$ …”*),
  증명 `paper/main.tex:494–496` (*“$\ln z>1-1/z$ … applied to $z=h\kappa/v>\kappa$”*), 국문 요약
  `manuscript_kr.md:81` (조건 없이 “$v$와 $\kappa$에 대해 감소”).
- 사실: 내부 최적 조건은 $h\kappa>v$뿐인데, $\tau^\star(\kappa)=\ln(h\kappa/v)/[\lambda_A(\kappa-1)]$의
  부호는 $[1-1/\kappa-\ln(h\kappa/v)]/(\kappa-1)^2$이다. 이는 $\ln(h\kappa/v)>1-1/\kappa$일 때 음수이고,
  $h\ge v$이면 항상 성립하지만($\ln(h\kappa/v)\ge\ln\kappa>1-1/\kappa$) $h<v$이면 $\kappa$가 임계
  $v/h$ 근처일 때 양수로 뒤집힌다. **반례**: $v=1$, $h=0.3$ (둘 다 $\kappa=4$에서 $h\kappa=1.2>1$),
  $\kappa=4$에서 $\tau^\star=\ln(1.2)/3=0.06077$, $\kappa=4.5$에서 $\tau^\star=\ln(1.35)/3.5=0.08574$로
  오히려 커진다. 격자 탐색에서 18개 반례, $h\ge v$ 표본 20,000개에서는 위반 0. 증명의 “$z=h\kappa/v>\kappa$”
  한 줄이 $h>v$를 암묵적으로 가정하고 있다.
- 기준 설정($h=10>v=1$)과 표 5의 $\kappa=2,3,4$ 행(τ*=2.9957>1.7006>1.2296), “Reading the numbers”의
  “맥락 분포가 구분되기 어려울수록 문턱을 높인다” 서술은 이 조건을 만족하므로 **수치는 모두 옳다**.
  `src/verify_theory.py:485`의 g10이 $h\sim U(v\kappa\cdot1.05,40)$만 뽑아 $h<v$ 내부점을 한 번도
  검사하지 않아 저자 측 검증을 통과했다.
- 수정 제안: (a) 명제 (iv)에 조건을 명시한다 — 예: *“decreasing in $v$, and in $\kappa$ whenever
  $h\ge v$ (in general the sign is $\operatorname{sign}[\ln(h\kappa/v)-(1-1/\kappa)]$)”*; (b) 증명
  `:494–496`은 $h\ge v$에서 $z=h\kappa/v\ge\kappa$라 적고, $h<v$인 내부 구간은 별도로 서술; (c)
  `manuscript_kr.md:81`에 같은 조건; (d) g10에 $h<v$ 내부점 회귀 검사(예: $v=1,h=0.3,\kappa=4\to4.5$에서
  $\tau^\star$ 증가 확인)를 추가한다. 이후 M1과 같은 순서로 재컴파일·재실행한다.

### 경미 (7)

**m1. 명제 1의 경계 서술과 “fixated in expectation” 정의의 불일치(3곳).**
- `main.tex:193`은 “fixated in expectation if $\mathbb E[x_t]$ does not decay to zero”로 정의하는데,
  `:203` (i)은 “grows (does not decay to zero) if and only if $p>p_c$”로 적는다. $p=p_c$에서
  $G=1$, $\mathbb E[x_t]\equiv x_0$이라 “does not decay to zero”는 참인데 “grows”는 거짓이다. 마찬가지로
  `:228` (iv)의 “blocked for every $p$ with $\beta\le\beta_c$”는 부등호가 반대여야 한다($\beta=\beta_c$에서
  $x_0$ 불변 → 고착). 영문 초록 `:44`의 “below $\beta_c$”는 옳고, `README.ko.md:31`의 “β_c=0.9259
  이하”는 이 점에서 틀리다. `:216`의 “strictly when $\alpha>0$”도 $p_c=1$ 경계에서 $p_c^{typ}=p_c=1$이라
  엄격성이 깨진다(“strictly for $0<p_c<1$”).
- 수정 제안: “fixated in expectation”을 $G>1$(성장)로 정의하거나 (i)을 “does not decay to zero for
  $p\ge p_c$ and grows for $p>p_c$”, (iv)을 $\beta<\beta_c$, (ii)를 “strictly when $\alpha>0$ and $p_c<1$”로
  맞춘다.

**m2. 명제 3의 모서리 표현(`main.tex:371–372, 386–387`).**
- (ii)의 “zero if and only if $c=1$”은 $x>0$ 전제(모형상 $b>0,\sigma\in(0,1)$이라 항상 성립)가 필요하고,
  (v)의 “If $x\ge1$ … only the finite-$H$ formula (12) applies”는 $x=1$일 때 식 (12)가 $1-x$로 나눠
  0/0 형태가 된다(코드는 `cascade_total(1,H)=H`, `sub=D′`로 극한 처리). $x>1$에는 맞고, $x=1$은
  극한 $H-\min(D,H)$로 적어야 정확하다. 문장 한 줄 수준.

**m3. 명제 5(iii) 증명의 엄격성 근거가 한 단계 건너뛴다(`main.tex:782–784`).**
- “strictness is the strict concavity of the value function in $B$”는 같은 예산 $B$에서 다른 최적점을
  직접 배제하지 못한다. 결론 자체는 옳다: 균등점이 최적이면 그 점에서 KKT 착점 조건
  $V_t=\eta H_t\kappa u^{\kappa-1}$이 모든 내부 계층에 성립해 $V_t/H_t$가 모두 같아야 한다.
- 수정 제안: 이 직접 KKT 논증으로 문장을 바꾼다(수치 영향 없음).

**m4. 독립 검증기 g5·g10의 조건 누락(M1·M2를 놓친 직접 원인).**
- `src/verify_theory.py:265–268`은 `p, alpha, rho, c` 부호만 검사하고 $\beta$가 없다;
  `src/verify_theory.py:485`는 $h\sim U(v\kappa\cdot1.05+0.01,40)$만 뽑아 $h<v$ 내부점을 검사하지 않는다.
  M1·M2 수정과 함께 $\beta$ 부호와 $h<v$ 내부점(예: $v=1,h=0.3,\kappa=4\to4.5$)을 회귀 검사로 추가해야
  같은 오류가 다시 통과하지 않는다.

**m5. `src/formula_claims.py:374`가 None을 받으면 깔끔한 FAIL이 아니라 트레이스백으로 죽는다.**
- `theory.py`가 $x_{\rm sep}$을 None으로 내는 식으로 변조되면 `pairs`에 `(float, None)`이 섞여
  `abs(a-b)`가 `TypeError`로 추락한다(rc=1이라 조용히 통과하지는 않지만 L-130의 “예외를 명명된 FAIL
  사유로” 취지가 이 경로에 빠짐). `status()`의 비교식을 None 가드 또는 try/except로 감싸고 FAIL 항목으로
  남기기를 권한다. (같은 취지의 정상 값 변조 시험 T15에서는 provenance·formula·regen이 깔끔한 FAIL로 탐지됨.)

**m6. G3(그림 대조)는 재생성 뒤에 실행되어 직접 반응하지 않는다(`src/check_numbers.py:452, 502`).**
- `static_pregate()`가 `regenerate()` 이후에 불리므로 그림을 변조하면 재생성이 먼저 원본을 덮어써
  `G3_figures`는 0건을 보고하고 `regenerated_mismatches`만 FAIL로 기록된다(게이트 결론은 FAIL이라 안전,
  첫 실행 T7·T13 확인). `check_figures()`를 재생성 전에 호출하거나, `regenerated_mismatches`에 그림
  변경 사유를 붙이는 편이 추적에 낫다.
- 참고로 `static_pregate()`·`regenerate()`가 파일을 제자리에서 재생성(복원)하는 설계라, 변조된
  1차 실행이 FAIL인 뒤 같은 사본의 2차 실행은 PASS가 된다(기대 동작).

**m7. 게이트 범위 밖 문서 서술(관찰).**
- ① `README.md`·`README.ko.md` 본문 수치(상태 줄 제외), ② `manuscript_kr.md` **본문** 수치(상태 줄 제외),
  ③ `knowledge/RESEARCH_INDEX.json`의 `validation.measured` 서술은 어떤 게이트도 대조하지 않는다:
  변조 시험 T14(README “34 test functions”→“99”), T18(본문 “$x=0.42$”→“0.43”), T19(INDEX measured 문장)이
  모두 PASS. ④ `main.tex`을 한 단어만 바꿔도(T17: 캡션 “three”→“FOUR”) 서지의 `main_tex_sha256` stale로
  FAIL하므로, 문장 다듬기만 해도 `verify_bib.py` 재실행이 필수다.
- 본 검증에서 손으로 대조한 현재 문서 값(README·국문 요약·INDEX)은 모두 원고·JSON과 일치한다. 선택
  보강으로 README/국문 요약의 핵심 수치 대조를 게이트에 추가할 수 있다. (덧붙여 `latex/` 폴더는
  `.gitkeep`만 있는 빈 스켈레톤 잔재 — 위생상 정리 권장.)

---

## 6. 그림·표·PDF·문서 정합성

- **그림 4개** (`figures/fig1_salience.png`–`fig4_frontier.png`)를 직접 열어 육안 검토했다. 라벨·범례·축
  겹침·잘림 없음. fig1은 $G(p)$·전형 인자 곡선, 두 임계선과 옅은 틈새 음영, 시뮬레이션 원이 표 2와 일치;
  fig2는 $c=0.25,0.5,0.75,1$ 잔여곡선·시뮬레이션 원·기준 별($D=2,c=0.50$, 0.4700)·$c_{\min}=0.959$ 선이
  표 4와 일치; fig3은 $\ell=u^\kappa$ 세 곡선·최적 별·시뮬레이션 점, 비용 곡선·$\tau^\star=1.701$ 선이
  표 5와 일치; fig4는 계층/균등 프런티어와 $B=10$ 막대가 표 6·7과 일치. 재생성 4개 PNG 바이트 동일.
- **PDF**: 18쪽, Tectonic 로그에 경고·Overfull·Underfull·미정의 참조 0, “??” 0. 표 9개·그림 4개 캡션이
  모두 존재하고 본문에서 참조(Table 참조 23회, Figure 참조 8회). 모든 텍스트 블록이 페이지 여백 안에 있고
  (40pt 여백 기준 초과 0), 18쪽 전체를 110dpi 격자 이미지로 훑어 표·그림·캡션 겹침이나 잘림이 없음을 확인.
  재컴파일 PDF의 추출 텍스트(53,723자)가 배포본과 **완전 동일**.
- **표 9개**: 전부 `src/build_tables.py`가 생성하며 재생성 변경 0건. 표 2–7의 모든 행을 독립
  재계산과 대조해 일치 확인(표 1은 기준 모수 표, 표 8·9는 요약·검증 표).
- **`manuscript_kr.md` vs `knowledge/RESEARCH_INDEX.json`(S20) vs `README`/`README.ko`**: 상태 줄의
  모든 수치(18쪽, 12묶음, 10,667검사, 실패 0, 최대 잔차 1.1e-08, 67조건×30시드, 34테스트, 매크로 95,
  표 9, 그림 4, 수식 주장 24, 참고문헌 44=arXiv 37+DOI 7, G1–G4 0건)와 SHA-256 전체 문자열이 인덱스
  엔트리와 **일치**한다(G2 0건). “제3자 독립검증 미실시” 상태 줄은 저자 측 스냅샷 시점 기준 정확하다.
  `AUDIT_CHECKLIST.md`의 미실행 항목 표기도 정직하다.
- **참고문헌**: `paper/refs.bib` 44건 전부 arXiv/Crossref 1차 기록과 제목·전 저자·연도 일치(verify_bib live),
  본문 인용 집합과 정확히 일치(미인용 0, 인용 누락 0). 2026년 arXiv 항목 3건(`2612.30670`, `2612.21492`,
  `2612.25873`)을 arXiv API에 직접 질의해 제목·저자·게재일이 bib와 일치함을 따로 확인했다.
- **수치 오귀속**: 원고·표·매크로·JSON 사이에서 찾지 못했다(매크로 95개 전부 `macro_claims.json` 규칙으로
  재평가해 문자열 일치, 수식 주장 24개 전부 세 매개점에서 통과, 산문 수 불일치 0).

---

## 7. 변조 탐지 테스트 결과 (격리 사본에서 인위 변조)

| 변조 | 기대 게이트 | 실제 결과 |
|---|---|---|
| T1 파트 JSON `p4_base` 비용 평균 9.99 | 출처 게이트 | `--check` rc=1 “content hash mismatch”, `check_numbers` FAIL — **탐지** |
| T2 `paper/macros.tex` `LtmTau` 1.7006→1.7007 | 재생성/값 대조 | `regenerated_mismatches` FAIL — **탐지** |
| T3 `main.tex` 식 (2) 부호 $\beta\alpha p\to-\beta\alpha p$ | 수식 주장 게이트 | `formula_status.n_fail=1` “snippet not found” FAIL — **탐지** |
| T4 `main.tex` 산문에 123.45 삽입 | 산문 수 게이트 | `prose_number_mismatches` FAIL — **탐지** |
| T5 `theory.py` `p_crit_mean` 분자 변조 | pytest·verify·수치 감사 | pytest 5 failed, verify_theory 330 fails, check_numbers FAIL(part provenance) — **탐지** |
| T15 `theory.py` `p_crit_mean` $(1-\rho)\to(1-\rho^2)$ | 위와 같음 | provenance 67건·formula 1건·regen FAIL — **탐지** |
| T5b `theory.py`가 $x_{\rm sep}$을 None으로 내는 변조 | 깔끔한 FAIL | `formula_claims.py:374` TypeError **트레이스백**(rc=1, 조용한 통과는 아님) — m5 |
| T6 `tests/`에 `assert x==2 or True`, `assert True` 주입 | G1 | 2건 보고 FAIL — **탐지** |
| T7 `paper/figures/fig2`를 fig1 파일로 교체 | G3/재생성 | 첫 실행 FAIL(`regenerated_mismatches`) — **탐지**(G3 자체는 0건, m6) |
| T13 `figures/`·`paper/figures/` PNG 픽셀 동시 변조 | G3/재생성 | 첫 실행 FAIL(`regenerated_mismatches`) — **탐지** |
| T16 `tab_p4_gate.tex` 숫자 0.8783→0.8784 | 재생성 | FAIL — **탐지** |
| T8 `README.md`에 절대경로 삽입 | G4 | `G4_privacy_paths` 1건 FAIL — **탐지** |
| T9 `refs.bib` 제목 한 글자 변조 | 서지 게이트 | “bibliography record is stale” FAIL — **탐지** |
| T10 `manuscript_kr.md` “테스트 34개 통과”→“35개” | G2 | `status metric '35 통과' not in RESEARCH_INDEX[S20]` FAIL — **탐지** |
| T11 상태 줄 SHA 마지막 글자 변조 | G2 | `status SHA token …f417 not in …` FAIL — **탐지** |
| T12 병합 JSON `p4_base` 비용 9.99 | 수치 감사 | 깔끔한 `VERDICT: FAIL`(`LtmPfourDev`, `LtmResSha` PDF 불일치), 트레이스백 없음 — **탐지** |
| T17 `main.tex` 캡션 단어 three→FOUR | 서지 해시 결합 | bibliography stale FAIL — **탐지** |
| T14 `README.md` “34 test functions”→“99” | (게이트 없음) | PASS — **미탐지(m7)** |
| T18 `manuscript_kr.md` 본문 “$x=0.42$”→“0.43” | (게이트 없음) | PASS — **미탐지(m7)** |
| T19 `RESEARCH_INDEX.json` measured 문장 변조 | (방향성 없음) | PASS — **미탐지(m7)** |

공허한 단언 점검: `tests/test_ltm.py`·`tests/test_skeleton.py` 전체를 읽었고 `assert True`, `… or True`,
항상 참인 단언, skip/xfail 우회는 없다(G1 0건). 출처 변조 단위 테스트(`test_part_provenance_detects_tampering`)가
내용 해시·조건 바꿔치기·코드 해시 3종을 확인한다.

---

## 8. 개인정보·패키지 위생

- **텍스트·PDF·ZIP 엔트리 독립 스캔**: 소유자 고유 패턴(성명·핸들·전화번호·생년월일, 표기는 보고서에 적지
  않음)과 일반 패턴(작업공간·사용자 홈 디렉터리·Windows 프로필 형태의 절대경로, 개인 메일 도메인,
  휴대전화 형식)으로 스터디 전체 텍스트 파일, `paper/main.pdf` 추출 텍스트, ZIP 110개 엔트리 내용(내부 PDF
  텍스트 포함)을 스캔해 **0건**. 의도된 저자 표기 `TechforHuman (@NewtechforLife) · Independent Researcher`만 있다.
- **비공개 패턴 파일**: 격리 사본에는 두지 않았고, `G4_privacy_paths`도 0건. `.gitignore:28`에 등재되고
  `src/build_package.py`의 `EXCLUDE_NAME`에 있어 ZIP에 들어가지 않는다(ZIP 엔트리 0건 확인).
- **ZIP 무결성**: `long_term_memory_package.zip`(1,670,449바이트)은 110엔트리, 정렬됨, 단일 최상위 폴더
  `2026-12-long-term-memory-poisoning-forgetting/`, 고정 타임스탬프(2026-12-22 00:00:00), `testzip() is None`,
  `__pycache__`·`.pytest_cache`·LaTeX 로그·`.gitkeep` 없음, 폴더의 패키지 파일과 **전부 바이트 동일**(차이 0).
  원본 폴더의 새 사본에서 `build_package.py`를 다시 돌려도 SHA-256 `f06d94a4…98f2e2ef`로 동일했다.
- 이 보고서가 스터디 폴더에 추가되면 ZIP과 폴더는 이 파일 하나만큼 달라진다(아래 10절 참조).

---

## 9. 이 검증의 한계

- 사람 피어리뷰는 없다. 모형 선택(베르누이 검색·포아송 계보·지수 점수·공통 κ)의 현실 적합성과 예시
  매개변수의 타당성은 판정하지 않았다. 원고·README가 밝힌 “양식화된 모형, 실제 로그·LLM·인간 평가자 없음”
  한계 진술은 정확하다.
- 두 CPU 환경은 같은 수학적 모형을 독립 코드 경로·난수 스트림으로 구현한 것이므로 둘의 일치는 모형 가정의
  독립 증거가 아니다(원고도 명시).
- `verify_theory.py`는 `results/theory_verification.json`에 실행시간을 쓰므로 재실행 시 그 파일의
  `seconds`만 달라진다. 바이트 동일성 주장은 `ltm_results.json`에만 해당하며 확인했다.
- `check_numbers.py`는 표·매크로·그림을 제자리에서 재생성하므로, 변조된 사본에서 1차 실행 FAIL 후 2차
  실행은 복원되어 PASS가 된다(게이트의 정상 동작이지만 사본 상태가 바뀐다는 점 유의).
- 명제 비교정태 반례 탐색은 격자·랜덤 표본(수만 점)과 해석적 미분으로 수행했고, M1·M2 외의 추가 반례는
  찾지 못했다.

---

## 10. 필수 후속 조치 (우선순위)

1. **M1 수정**: `paper/main.tex:293` “strictly increasing in $c$ and $\beta$” → “strictly decreasing in
   $p,\alpha,\rho,\beta$ and strictly increasing in $c$” (증명 `:311–313`에 $\beta$ 추가),
   `manuscript_kr.md:54` “$c,\beta$에 대해 증가” → “$c$에 대해 증가, $\beta$에 대해 감소”.
   `src/verify_theory.py:265–268`에 $\beta$ 부호 검사 추가.
2. **M2 수정**: `paper/main.tex:474–476`에 “increasing in $h$, decreasing in $v$, and decreasing in
   $\kappa$ when $h\ge v$ (general sign $\operatorname{sign}[\ln(h\kappa/v)-(1-1/\kappa)]$)”, 증명
   `:494–496`의 $z=h\kappa/v>\kappa$를 $h\ge v$ 조건 아래로, `manuscript_kr.md:81`에 같은 조건,
   `src/verify_theory.py:485` 부근 g10에 $h<v$ 내부점 회귀 검사(예: $v=1,h=0.3,\kappa=4\to4.5$).
3. **m1–m3 문장 수정**: 명제 1 경계 서술(`:193, 203, 216, 228`, `README.ko.md:31`), 명제 3 모서리
   (`:371, 386`), 명제 5(iii) 엄격성 증명 문장(`:782–784`). 수치·표 변화 없음.
4. **m4–m6 보강**: 1·2항의 회귀 검사, `formula_claims.status()` 예외/None 가드, `check_figures()`를
   재생성 전에 실행하거나 그림 변경 사유 기록.
5. **수정 후 재실행 순서**: `python3 src/verify_theory.py` → `python3 src/verify_bib.py` (main.tex 해시
   갱신) → `python3 src/build_tables.py` → `python3 src/make_figures.py` → `tectonic -X compile paper/main.tex`
   → `python3 src/check_numbers.py --json` → `python3 src/build_package.py` →
   `python3 platform/audit_repo.py`. M1·M2를 고친 뒤에는 **새 독립 에이전트의 2차 재감사**를 받는다
   (AGENTS.md 규칙 5).
6. **상태 갱신·패키지**: 이 보고서가 생겼으므로 `README.md`·`README.ko.md`·`manuscript_kr.md`·
   `AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`(S20)의 “제3자 독립검증 미실시/not_run” 줄과
   상태 표를 이 보고서 결과로 갱신한다(G2 때문에 국문 요약 상태 줄과 INDEX를 **함께** 맞춰야 함).
   보고서를 패키지에 넣으려면 `src/build_package.py`의 `INCLUDE_TOP`에
   `independent_verification_report.md`를 추가하고 ZIP을 재빌드한다(현재는 ZIP 미포함).

---

## 11. 요약 (3항목)

**1. 연구주제** — 단일 사용자의 장기 기억 AI 어시스턴트에서 독성 기억은 언제 고착되고(두 임계값·분리선),
연쇄 삭제 요청 뒤 민감한 내용은 얼마나 남으며(출처 트리 잔여), 맥락 게이트의 프라이버시–유용성 경계
(단일 문턱·민감도 계층 KKT)는 어디인가.

**2. 연구목적** — 다섯 명제의 닫힌 해를 유도하고 독립 경로 수치 검증 12묶음(10,667검사)과 두 CPU 환경
(67조건×30시드)으로 확인한 로컬 완결본(Study 20)을, 작성과 분리된 제3자 시각에서 격리 사본으로 전수
재실행·재유도·변조·개인정보·패키지 감사하는 것.

**3. 결론(검증 결과)** — 명제 1–5의 주 공식과 모든 기준 수치는 60자리 mpmath 독립 재유도와 정확히
일치했고, 67개 조건 전수 재실행은 원본 결과 JSON과 SHA-256까지 바이트 동일하게 재현됐으며, 34개 테스트·
10,667개 검사·95개 매크로·9개 표·4개 그림·44개 서지·ZIP 110엔트리가 모두 정합하고 개인정보·절대경로는
0건이다(치명 0, 종합 7.8/10). 다만 공개 전에 (1) 명제 2(ii)에서 출처 가중치 $\beta$에 대한 분리선의
방향이 반대라는 점(“증가”가 아니라 “감소”)과 (2) 명제 4(iv)의 “κ에 대해 감소”가 $h<v$인 내부 최적
구간에서 깨진다는 점(반례 $v=1,h=0.3,\kappa=4\to4.5$)을 영문 원고·국문 요약·검증기에서 고쳐야 한다.
경미 7건(명제 1 경계 정의 불일치, 명제 3 모서리, 명제 5 증명 문장, g5·g10 조건 누락, formula_claims
트레이스백, G3 실행 순서, 게이트 밖 문서 서술)도 함께 정리하면 공개(arXiv·워크숍 투고) 가능한 수준이다.


---

## Round 2 — 수정본 제2차 독립 재감사 (2026-12-22)

**검증자**: 별도 독립검증 에이전트(제2차). Round 1과 수정본의 작성·수정에는 전혀 관여하지 않았다.
**대상**: `studies/2026-12-long-term-memory-poisoning-forgetting` 수정본(2026-12-22 11:26 상태, `audit_response.md` 포함).
**격리 사본**: 저장소 밖 임시 폴더에 스터디 폴더를 통째로 복사하고 읽기 전용 미러로
`knowledge/RESEARCH_INDEX.json`만 함께 둔 사본(비공개 패턴 파일 `.thlab_private_patterns.txt` **없음**)에서만
모든 재실행·변조 시험을 수행했고, 검증 후 삭제했다. 원본 연구 파일·플랫폼·`docs/`는 읽기만 했으며
수정·커밋·푸시는 하지 않았다. 이 `## Round 2` 섹션 추가가 유일한 쓰기이며 Round 1 본문(1–11절)은
훼손하지 않았다. 이 보고서에는 소유자 개인정보 원문과 절대경로를 적지 않는다.

### R2-1. 종합 판정

| 항목 | Round 1 | Round 2 |
|---|---|---|
| 종합 점수 | 7.8 / 10 | **9.0 / 10** (+1.2) |
| 치명 | 0건 | **0건** |
| 중대 | 2건 (M1·M2) | **0건** — M1·M2 전건 해소 |
| 경미 | 7건 (m1–m7) | **미해소 0건** — m1–m7 전건 해소, **신규 경미 1건(N1, 문서 문구)** |
| 미해소 | — | **0건** |
| 재현성 | 67조건 전수 재실행 SHA-256 일치 | 수정본 `--check` 문제 0, 격리 `--merge` 바이트 동일 SHA-256 일치, 코드 해시 불변 |
| 수학 | 주 공식 일치, 비교정태 2곳 반례(M1·M2) | **M1·M2 정정 확인 + 독립 재유도 일치**, 명제 1–5 문장·증명 정합 |
| 개인정보·절대경로 | 0건 | **0건** (텍스트·PDF·ZIP 독립 스캔) |
| 공개 가능 여부 | 조건부 보류(중대 2건) | **공개 가능** — 수학·수치·재현성·개인정보·패키지 관점의 차단 사유 없음. 공개 전 문서 동기화(§R2-6)만 남음 |

한 줄 요약: **1차 적출 M1·M2·m1–m7이 모두 요구대로 수정됐고(명제 문장·증명·국문 요약·검증기·게이트 순서·가드),
격리 사본의 8개 게이트가 전부 PASS했으며(테스트 34·이론 12묶음 10,753검사 0실패·최대 잔차 1.111e-08·매크로 95·수식 주장 24·
G1–G4 0건·PDF 18쪽 무경고 텍스트 동일·ZIP 112엔트리 바이트 동일·저장소 AUDIT PASS), 변조 시험 4종에서 새 회귀·가드가
실제 변조를 잡았다. 남은 것은 국문 요약 결론의 낡은 문장 1곳(N1)과 Round 2 보고서 반영 뒤의 상태 문구·PDF·ZIP
동기화뿐이다.**

### R2-2. 1차 결함 해소 판정 (M1·M2·m1–m7)

| ID | 1차 결함 요지 | Round 2 확인 내용(직접 대조·재실행) | 판정 |
|---|---|---|---|
| M1 | 명제 2(ii) β 방향 반대(증가→실제 감소) | `paper/main.tex` 301–303행 "strictly decreasing in $p,\alpha,\rho$ and $\beta$, and strictly increasing in $c$"; 증명 320–323행에 분모의 $p,\alpha,\rho,\beta$ 증가와 $\partial x_{\rm sep}/\partial\beta=-c(1-\rho)\rho\alpha p/[\rho\beta\alpha p-(1-\rho)]^2<0$ 명시; `manuscript_kr.md` 2절 항목 2 "p,α,ρ,β에 대해 감소, c에 대해 증가"; g5에 β 유한차분 부호 검사 + 회귀 3건(정렬·`p2_beta05` 2.857·`p2_p60` 0.588). 표 3 행 값(2.857·0.588)과 g5 고정값 일치, 독립 계산 2.857142857·0.588235294 일치, 3,150개 유효 랜덤점 FD 부호 위반 0. 변조 시 g5가 22건 실패로 탐지(§R2-4) | **해소** |
| M2 | 명제 4(iv) "κ에 대해 감소"가 $h<v$ 내부에서 깨짐 | `paper/main.tex` 474–479행 "$h\ge v$일 때 κ에 대해 감소" + 일반 미분 $[1-1/\kappa-\ln(h\kappa/v)]/[\lambda_A(\kappa-1)^2]$ + 부호 $-\\operatorname{sign}[\\ln(h\\kappa/v)-(1-1/\\kappa)]$; 증명 494–501행 $z\ge\kappa$ 논증과 반례 $v=1,h=0.3,\kappa=4\to4.5$; 부록 증명 790–793행 동일 조건; "Reading the numbers"에 "(with $h\ge v$)" 삽입; `manuscript_kr.md` 2절 항목 4 동일 조건·일반 부호. g10에 반례 값·증가 3건 + 격자 60건(양 47·음 13). 독립 계산 반례 $0.06077385\to0.08574417$, 격자 FD 대 해석 미분 불일치 0, $h\ge v$ 20,000표본 위반 0. 변조 시 g10이 50건 실패로 탐지(§R2-4) | **해소** |
| m1 | 명제 1 경계 서술·정의 불일치 | 정의 193–195행에 상수 경계 $G=1$ 포함 명시; (i) "does not decay to zero iff $p\ge p_c$(단 $p=p_c$면 $x_0$ 일정, $G=1$), grows without bound iff $p>p_c$"; (ii) "strictly when $\alpha>0$ and $p_c<1$"; (iv) $\beta<\beta_c$ 차단·$\beta=\beta_c$에서 $G=1$ 일정; 증명 243–259행 동일; `README.ko.md` "β_c 미만"; `manuscript_kr.md` $\beta<$, $\beta=$ 분리. 독립 20,000점에서 $p_c\le1\iff p_c^{\rm typ}\le1$, $p_c^{\rm typ}\ge p_c$, $\alpha>0\cdot p_c<1$ 엄격성 위반 0 | **해소** |
| m2 | 명제 3 모서리(x>0, x=1 0/0) | (ii) "for $x>0$, zero iff $c=1$"; (v) $x>1$과 $x=1$ 분리, $x=1$ 직접 합 $H-\sum_{d=1}^{\min\{D,H\}}c^d$($c=1$이면 $H-\min(D,H)$) 명시, 증명·국문 요약 동일. 독립 극한 계산 3사례가 직접 합과 일치 | **해소** |
| m3 | 명제 5(iii) 증명이 "엄격 오목성"으로 건너뜀 | 부록 명제 5 증명에서 해당 문장 제거, 균등점이 최적이면 모든 내부 계층의 KKT 조건 $V_t=\eta H_t\kappa_t u^{\kappa_t-1}$에서 공통 지수 $V_t/H_t=\eta\kappa u^{\kappa-1}$가 같아야 한다는 직접 논증으로 교체(806–815행). 독립 계산: 공통 κ 300개 무작위 인스턴스에서 계층 우위 위반 0, 비율 동일 시 등식(차 ~1e-14), 비율 비동일 200개 모두 엄격. 단 본문 증명 607–612행의 "Equality for all B" 문구는 부록 논증보다 약한 표현(비차단 관찰 O1) | **해소** |
| m4 | g5·g10 조건 누락 | g5 123검사(β FD 부호 + 회귀 3건), g10 463검사(반례 3건 + 격자 60건), 전체 **12묶음 10,753검사 0실패**, 최대 잔차 `1.111e-08`. 변조 시험으로 β 방향 뒤집기·$h\ge v$ 암묵 가정 재도입 모두 탐지 확인 | **해소** |
| m5 | `formula_claims.status()` None 시 TypeError 트레이스백 | None·비유한·비수치를 명명 FAIL로 기록, TypeError/ValueError 포착. 격리 사본에서 `theory.x_separatrix`를 `None` 반환으로 변조 → `status()` 예외 없이 `n_fail=1`, `eq:xsep / point 0: None value from claim or theory [(12.499999999999964, None)]`; `check_numbers.py` 전체 실행도 트레이스백 0줄, rc=1, `VERDICT: FAIL` | **해소** |
| m6 | G3(그림 대조)가 재생성 뒤 실행 | `check_numbers.py` 452–458행 `static_pregate()`(G1–G4)를 `regenerate()` 앞으로 이동. 격리 사본에서 `figures/fig2_erasure.png`를 `fig1_salience.png` 바이트로 바꾸고 1회 실행 → `static pre-gates findings: 1`, `[G3_figures] figures/fig2_erasure.png differs byte-wise from paper/figures/fig2_erasure.png`, `regenerated_mismatches`에도 같은 파일, `VERDICT: FAIL`. 같은 사본 2차 실행은 제자리 복원 뒤 PASS(설계대로) | **해소** |
| m7 | 빈 `latex/` 잔재, 상태 문구 동기화, 게이트 밖 문서 | `latex/` 폴더 없음 확인. README·README.ko·`manuscript_kr.md`·AUDIT_CHECKLIST·`knowledge/RESEARCH_INDEX.json`(S20) 상태 문구가 "1차 독립검증 7.8/10 적출 결함 수정·자체 게이트 재검증 완료, 2차 독립 재감사 미수행"으로 동기화(G2 0건). AUDIT_CHECKLIST의 G3 경로도 `paper/figures`로 정정. 단 `manuscript_kr.md` 3절 마지막 문단에 "별도 독립 검증 기관(에이전트)의 감사와 동료심사도 아직 받지 않았습니다"라는 낡은 문장이 남아 1차 독립검증 완료 상태와 충돌(신규 N1) | **해소**(N1 별도) |

### R2-3. 격리 사본 게이트 전수 재실행 결과

모든 명령은 저장소 밖 격리 사본(스터디 폴더 + 읽기 전용 `knowledge/RESEARCH_INDEX.json` 미러, 비공개 패턴 파일 없음)에서 실행했다.

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **34 passed** (0.26 s) |
| 독립 경로 이론 검증 | `python3 src/verify_theory.py` | **PASS** — 12묶음 / **10,753검사** / 실패 0 / 최대 잔차 **1.111e-08** (g5 123, g10 463; 원본 `results/theory_verification.json` 수치와 일치) |
| 시뮬레이션 출처 | `python3 src/experiments.py --check` | provenance problems: **0**; 67조건; `results/ltm_results.json` SHA-256 **`1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416`**; `meta.code_sha256` `66f37f1f648a53825f1cd6c3ca4984135e0ea2a7742b3853c85d770326d0db28` |
| 병합 재현 | `python3 src/experiments.py --merge` (격리) | 67조건 병합, SHA-256 동일, 원본 JSON과 **바이트 동일**; 이어서 `--check` 문제 0 |
| 서지 (live) | `python3 src/verify_bib.py` | **PASS** — 44개(arXiv 37 + DOI 7), 44개 1차 기록 일치, 44개 본문 인용, 오류 0. 저장된 `main_tex_sha256` `03cb4ea4a969128209a2f284f2c6adc99e16006b71d38be2dc4b860777334ee6`가 현재 `paper/main.tex`와 일치, `refs_bib_sha256` `878695170e5abd71b60a20c5dc23fbfef372f5f1efe1a58c54cc1a1676a483dc`가 현재 `paper/refs.bib`와 일치(stale 아님) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **VERDICT: PASS (0 mismatches)** — 매크로 95/주장 95, 미청구·미해결·값 불일치·미사용·미정의·PDF 누락·오타·산문 수 불일치 각 0, 재생성 변경 0, 수식 주장 24/24, PDF 18쪽, 서지 live exit 0 문제 0, 파트 출처 문제 0, **G1–G4 0/0/0/0** |
| LaTeX | `tectonic -X compile paper/main.tex` | rc=0, **18쪽**, 로그에 LaTeX 경고·Overfull·Underfull·미정의 참조 0, 추출 텍스트 **55,700자**가 배포본 `paper/main.pdf`와 **완전 동일**, `??` 0, PDF 크기 동일(591,205바이트). (로그의 Fontconfig 안내 1줄은 실행 환경 메시지로 LaTeX 경고가 아님) |
| 패키지 | ZIP 무결성·바이트 대조 | **112엔트리**, 정렬, 단일 최상위 폴더 `2026-12-long-term-memory-poisoning-forgetting/`, `testzip() is None`, 폴더 파일과 **전 엔트리 바이트 동일**(차이 0), `independent_verification_report.md`·`audit_response.md` 포함, 비공개 패턴 파일·캐시·`.gitkeep` 없음. ZIP SHA-256 `8d1c5f5f000c6665e34781ffc3c9eafa9c8d93e2bf9f4bf15a65449d7682e7d6`, 1,698,017바이트 |
| 저장소 감사(원본 읽기 전용) | `python3 platform/audit_repo.py --skip-tests` | **AUDIT PASS** — INDEX 스키마 OK, docs 검증 OK, G1(40 테스트 파일) 0건, G2(19개 연구) 불일치 0, G3(20개 연구) 불일치 0, 개인정보·절대경로 스캔 0건(텍스트 3,830·PDF 82·ZIP 엔트리 7,758) |

범위 경계: 67조건의 `--force` 전수 재실행은 이번 브리프에 포함되지 않아 다시 하지 않았다. 대신 수정본에서
`--check` 문제 0, 67개 파트의 코드·조건·페이로드 해시가 현재 코드(`66f37f1f…`)와 일치, 격리 사본에서 `--merge`가
원본과 바이트 동일한 JSON을 재생산함을 확인했다. 시뮬레이션 코드 파일(`theory.py` 제외, `env_memory.py`·`env_context.py`·
`experiments.py`)은 바뀌지 않았고 Part 1–5 실행 코드의 해시가 유지된다.

### R2-4. 변조 시험과 신규 회귀 검사 검증 (격리 사본, 인위 변조)

| 시험 | 변조 | 기대 | 실제 결과 |
|---|---|---|---|
| R2-T1 (m5) | `src/theory.py` `x_separatrix`가 `None`을 반환하도록 변조 | 트레이스백 없이 명명 FAIL | `formula_claims.status(main.tex)` 예외 없음, `n_claims=24`, `n_fail=1`, `eq:xsep` — "point 0: None value from claim or theory [(12.499999999999964, None)]". 전체 `check_numbers.py` 실행: rc=1, `formula claims: 24 checked, 1 failed`, `VERDICT: FAIL`, 로그 내 "Traceback" 0줄 — **탐지** |
| R2-T2 (m6) | `figures/fig2_erasure.png`를 `fig1_salience.png` 바이트로 교체 | G3가 첫 실행에서 직접 보고 | 1차 실행 rc=1: `static pre-gates G1-G4 findings: 1`, `[G3_figures] figures/fig2_erasure.png differs byte-wise from paper/figures/fig2_erasure.png`, `[regenerated_mismatches] figures/fig2_erasure.png`, `VERDICT: FAIL`. 재생성으로 원본 복원 후 2차 실행 PASS — **탐지** |
| R2-T3 (M1 회귀) | `x_separatrix`에서 β를 분모→분자로 이동($c(1-\rho)\beta/[\rho\alpha p-(1-\rho)]$, β 증가 시 $x_{\rm sep}$ 증가) | g5 β 부호·회귀 검사 실패 | `verify_theory.py` rc=1, `g5_sep_statics checks=123 fails=22` (예: `sign beta trial 1 fd=1.49224`, `beta regression x_sep(beta=0.5)=…`), 전체 `fails=68 verdict=FAIL` — **탐지** |
| R2-T3b (M1 약변조) | `x_separatrix`을 $\beta$배만 한 형태($c(1-\rho)\beta/[\rho\beta\alpha p-(1-\rho)]$)로 변조 | g5 회귀값 실패 | g5 fails=1: `beta regression x_sep(beta=0.5)=1.428571428571427`, 전체 fails=27 — **탐지** |
| R2-T4 (M2 회귀) | `gate_tau_opt`에서 $\ln z$를 $\ln\max(z,\kappa)$로 바꿔 $h\ge v$ 가정을 암묵 재도입 | g10 반례·격자 실패 | `verify_theory.py` rc=1, `g10_gate_statics checks=463 fails=50` (예: `h<v tau*(4)=0.462098120373`, `h<v tau*(4.5)=0.429736399079`, `h<v tau* increases in kappa: … -> …`, 일반 부호 격자 다수 실패), g9 5건 실패 포함 전체 `fails=55 verdict=FAIL` — **탐지** |

추가 독립 계산(연구 코드 미사용): g10 격자 60점($v\in\{1,2,3\}$, $h\in\{0.1,0.3,0.5,0.8\}$, $\kappa=(v/h)\times\{1.01,1.1,1.5,2,3\}$)에서
유한차분 미분 양 47점·음 13점·영 0점, 해석 미분과의 불일치 0 — `audit_response.md`의 "양 47·음 13"과 일치.

### R2-5. 독립 재유도와 개인정보 스캔

- **독립 재유도(연구 코드 미사용)**: M1 $x_{\rm sep}(p=0.6,\beta=0.5)=2.857142857$, $\beta=1$에서 $0.588235294$;
  M2 반례 $\tau^\star(4)=\ln(1.2)/3=0.06077385$, $\tau^\star(4.5)=\ln(1.35)/3.5=0.08574417$, $h\ge v$ 20,000표본 위반 0;
  명제 1 경계 20,000표본 위반 0; 명제 3 $x=1$ 극한 3사례 직접 합 일치; 명제 5(iii) 공통 κ 300인스턴스 위반 0·비율 동일 시 등식 확인.
  기존 기준 수치·표·그림은 수정 전후 변화가 없다(재생성 변경 0, `ltm_results.json` 해시 유지).
- **개인정보·절대경로 독립 스캔**: 소유자 고유 패턴(성명·핸들·전화번호·생년월일, 표기는 보고서에 적지 않음)과
  일반 패턴(작업공간·홈 디렉터리·임시 폴더·Windows 프로필 형태 절대경로, 개인 메일 도메인, 휴대전화 형식)으로
  스터디 전체 텍스트 파일, `paper/main.pdf` 추출 텍스트, ZIP 112개 엔트리 내용(내부 PDF 텍스트 포함)을 스캔 →
  **진짜 적중 0건**. 정규식이 결과 수치 배열 안의 부동소수점 숫자열에서 우연히 잡은 16건(JSON 소수 속 "1997",
  "8210…" 같은 숫자 부분문자열)은 문맥 확인 결과 수치 데이터로 개인정보가 아님을 확인했다. 메일 형식 문자열 0건,
  의도된 저자 표기 `TechforHuman (@NewtechforLife) · Independent Researcher`만 존재. 격리 사본에 비공개 패턴 파일이
  없음도 확인했고, 원본 저장소 `audit_repo.py` 스캔도 0건(G4 포함)이다.
- **문서 정합성 육안·수치 대조**: 원고(영문)·국문 요약·README·README.ko·AUDIT_CHECKLIST·RESEARCH_INDEX(S20)의
  핵심 수치(10753검사, 34테스트, 95매크로, 9표, 4그림, 24수식 주장, 44서지=arXiv 37+DOI 7, 18쪽, SHA-256)가
  서로 일치. 9표 파일·4그림 파일 존재와 재생성 0건 확인. `results/theory_verification.json`(원본)이 수정본의
  그룹별 검사 수(g5 123, g10 463)와 일치. 새로 들어간 문장·수식·오타에서 계산 오류나 표현 불일치는 N1 외에 찾지 못했다.

### R2-6. 신규 적출·관찰과 `TH-Lab-Pickle` 배포 전 남은 단계

**신규 경미 1건**

- **N1 (경미, 문서)**: `manuscript_kr.md` 3절 마지막 문단(145–146행) "실제 서비스 기록이나 실제 상용 비서, 사람 평가자로
  실험하지 않았고, 별도 독립 검증 기관(에이전트)의 감사와 동료심사도 아직 받지 않았습니다"가 같은 문서 상단 상태 줄
  ("1차 제3자 적대적 독립검증 … 7.8/10 … 수정 완료")과 충돌한다. m7 상태 동기화 때 상단 상태 줄만 고치고
  결론 문단은 남은 것으로 보인다. 수정안: "…사람 평가자로 실험하지 않았고, 1차 독립검증은 받았으나 2차 독립 재감사와
  동료심사는 아직 받지 않았습니다." (수치·게이트 영향 없음; G2는 상단 상태 줄만 보므로 잡지 못함)
- 참고: 이번 Round 2 섹션이 추가되면 이 보고서를 근거로 한 상태 문구들("2차 독립 재감사 미수행")과 ZIP·PDF는
  **Round 2 반영 전 스냅샷**이 된다. 공개 전에 아래 남은 단계로 반드시 동기화해야 한다.

**비차단 관찰**

- **O1**: `paper/main.tex` 본문 증명(607–612행)의 "Equality for all B would force…" 문구는 부록 증명(806–815행)의
  "이 B에서 균등점이 최적이라면 KKT가 $V_t/H_t$ 동일을 강제한다"는 완전한 논증보다 약한 표현이다. 결론은 부록에서
  엄밀히 증명되므로 오류는 아니나, 다음 수정 때 문구를 맞추면 좋다.
- **O2**: m7의 선택 보강(README·국문 요약 본문 수치와 INDEX `measured` 문장 대조 게이트)은 도입되지 않았다.
  손 대조 결과 현재 값은 모두 일치하며 차단 사유는 아니다.
- **O3**: 변조 시험은 인위적 단일 변조이고, 격리 사본에서 G3·재생성이 파일을 제자리 복원하므로 1차 실행 FAIL 뒤
  2차 실행은 PASS가 된다(게이트 설계상 기대 동작).
- **O4**: 수정된 `main.tex`의 초록·5절·한계·AI 활용 공시는 Round 1 시점 기준으로 "2차 독립 재감사 미수행"이라고 정직하게
  적혀 있고 그 시점에는 정확했다. Round 2 완료 뒤에는 이 문장들도 갱신 대상이다.

**배포 전 남은 단계(우선순위)**

1. **N1 수정**: `manuscript_kr.md` 3절 마지막 문단 문장 정정.
2. **Round 2 반영 상태 동기화**: README.md·README.ko.md·`manuscript_kr.md` 상단 상태 줄·AUDIT_CHECKLIST.md·
   `knowledge/RESEARCH_INDEX.json`(S20의 `limitations`·`validation.measured`·`validation.not_run`·`open_gaps`)·
   `audit_response.md`에 Round 2 결과(9.0/10, 0 치명·0 중대·0 미해소, N1)를 반영하고, `paper/main.tex` 초록·5절·한계·
   AI 활용 공시의 "second independent re-audit not yet performed" 문장을 갱신. (G2 때문에 국문 요약 상단 상태 줄과
   INDEX를 **함께** 맞춰야 함. `main.tex` 수정은 `verify_bib.py` 재실행으로 `main_tex_sha256` 갱신이 필수)
3. **재컴파일·재빌드·게이트 재실행 순서**: `verify_bib.py` → `build_tables.py` → `make_figures.py` →
   `tectonic -X compile paper/main.tex` → `check_numbers.py --json` → `build_package.py` →
   `platform/audit_repo.py --skip-tests`. ZIP은 현재 112엔트리 중 이 보고서 1개만 폴더와 달라지므로(Round 2 추가),
   재빌드 후 112엔트리 이상(문서 변경만이면 112)과 바이트 동일성을 다시 확인.
4. 위 과정 뒤 `docs/` 게시·커밋·푸시는 사용자 승인 몫(현재 미배포).

### R2-7. 한계

- 인간 동료심사, 실제 어시스턴트·LLM·사용자 로그 실험, 모형 가정의 현실 적합성 판정은 이번에도 하지 않았다.
- 67조건 `--force` 전수 재실행은 하지 않았다(§R2-3 범위 경계). Round 1의 전수 일치와 코드 해시 불변, 격리
  `--merge` 바이트 동일로 갈음했다.
- 변조 시험은 설계된 4종(및 약변조 1종)이며, 게이트가 모든 가능한 변조를 잡는다는 보장은 아니다.
- 점수 9.0/10은 이 보고서의 정성 판정이며, 남은 N1 1건과 문서 동기화 미완은 공개 전 처리할 사소 항목으로 반영했다.

### R2-8. 3항목 요약

1. **연구주제** — 단일 사용자의 장기 기억 AI 어시스턴트에서 독성 기억 고착의 임계값·분리선, 연쇄 삭제 뒤 잔여 질량,
   맥락 게이트의 프라이버시–유용성 경계.
2. **연구목적** — 1차 독립검증(7.8/10)이 적출한 중대 2건·경미 7건을 수정한 Study 20 수정본을, 별도의 독립검증 에이전트가
   격리 사본에서 전수 재실행·재유도·변조·개인정보·패키지 관점으로 2차 감사하는 것.
3. **결론(재감사 결과)** — M1·M2·m1–m7 전건이 요구대로 해소됐고(명제 2(ii) β 방향 정정과 명제 4(iv) $h\ge v$ 조건·일반
   부호 포함), 새 회귀 검사(g5 123·g10 463)와 가드(None 가드·G3 선행)는 변조 시험에서 실제로 변조를 잡았다.
   격리 사본 게이트 8종이 모두 PASS했고(34테스트, 10,753검사 0실패, 최대 잔차 1.111e-08, 95매크로·24수식 주장·G1–G4 0건,
   PDF 18쪽 무경고·텍스트 동일, ZIP 112엔트리 바이트 동일, 저장소 AUDIT PASS), 개인정보·절대경로는 0건이다.
   종합 9.0/10으로 공개 가능 판정이며, 남은 일은 국문 요약 결론의 낡은 문장 1곳(N1) 수정과 Round 2 반영 상태 문구·
   PDF·ZIP 동기화뿐이다.
