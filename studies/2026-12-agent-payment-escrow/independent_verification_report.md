# 독립검증 보고서 (Round 1) — Study 25 (`S25`)

**논문**: Who pays when the agent gets it wrong: escrow delays, liability splits and the thresholds for AI agent payment protection
**대상 폴더**: `studies/2026-12-agent-payment-escrow/` (Study 25, `S25`)
**검증 일자**: 2026-12-23
**검증 주체**: 작성·수정 에이전트와 완전히 분리된 제3자 독립검증 에이전트 (AGENTS.md 규칙 5)
**검증 방식**: `TH-Lab` 저장소 밖 임시 미러(비공개 패턴 파일 없음)에서 전 게이트 재실행·적대적 변조 시험 수행 후 임시 폴더 삭제. 원본은 본 보고서 1개 파일 외에 일절 수정하지 않았다.

---

## 0. 종합 판정

| 항목 | 값 |
|---|---|
| **종합 점수** | **6.0 / 10** |
| **판정** | **조건부 보류** (공개 전 수정 + Round 2 재검증 필요) |
| **등급별 결함** | **치명 1 · 중대 6 · 경미 5** (총 12) |
| 전 게이트 | PASS (pytest 31, 검증 1,482검사 0실패, 108조건 SHA 일치, 참고문헌 43/43, 수치 감사 0불일치, 17쪽 무경고, ZIP 154/154) |
| 적대적 변조 탐지 | **17 / 20** (실질 탐지 기준; 미탐지 3건은 모두 `main.tex` 산문·부등호 변조) |
| 독립 재유도 | 108조건 theory 블록 1,680필드 중 **1,670 일치** (최대 잔차 4.6e-13), **10 불일치 = `ratio_leader_last` 필드 1종** |

판정 사유: 계산·재현·투명성 인프라(결정적 병합, AST 코드 해시, 수치 감사, ZIP 바이트 동일성, 참고문헌 실시간 대조, mpmath·SLSQP·이분법 교차검증)는 매우 견고하고, P1–P5의 닫힌 해 대수는 독립 재유도와 100% 일치한다. 그러나 **명제 2(c)의 양방향 주장(if and only if)이 성립하지 않는 이론 결함 1건**과 **본문·국문 요약의 방향 역전·정의역 오류·예시 모순 6건**이 남아 있어 현 상태로는 공개할 수 없다. 수정 범위는 국소적이므로 전면 반려가 아니라 조건부 보류로 판정한다.

---

## 1. 게이트 실행 결과 (격리 미러, 원본 불변)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **31 passed** (4 code-hash + 26 study + 1 skeleton) |
| 이론 검증 (1회차) | `python3 src/verify_theory.py` | 13묶음, **1,482검사, 0실패**, worst residual **3.720e-07** |
| 이론 검증 (2회차) | 동일 | 1회차와 **SHA-256 동일**: `4ff694ded07fe57bc1d3e3f1389626b243c628b4c46682cc9272c3ac0717eda4` |
| 벽시계 필드 | theory_verification.json·payment_results.json·parts 전체 키 스캔 | **0건** (time/date/elapsed/timestamp/duration 류 키 없음) |
| 실험 (1회차) | `python3 src/experiments.py --force --workers 4` + `--merge` | 108조건, 병합 SHA-256 `e8e232ee097f459f910c50de8dc0219753b2dcefbd6055881f2ed44d77e4cbe8` |
| 실험 (2회차) | 동일 재실행 | **동일 SHA-256** `e8e232ee…4cbe8` (브리프 기대값 일치) |
| 출처 검사 | `python3 src/experiments.py --check` | **provenance problems: 0** |
| AST 코드 해시 | `code_sha256` | `339339803d13e6b42c6f1bd9f4600ef05dc308128ec1aedc4e43523582ad6046` 저장값 = 현재 소스 계산값 일치 |
| 참고문헌 (live) | `python3 src/verify_bib.py` | **PASS**, 43/43 matched (arXiv 16, DOI 27), 43 cited, uncited 0, errors 0 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)**: 매크로 228, 클레임 228, 표 10, 그림 4, 수식 주장 23(실패 0), PDF 17쪽, 재생성 불일치 0, G1–G4 0, ZIP 동일성 0, 산문 숫자 0, 매크로-숫자 오타 0, 미사용/미정의 매크로 0 |
| Tectonic | `tectonic -X compile main.tex` | **17쪽**, warning/overfull/underfull/undefined **0**, 컴파일 PDF 텍스트가 배포본과 **17/17쪽 동일** |
| ZIP | 154 엔트리 재개봉 대조 | 엔트리 **154**(파일 154), `testzip()=None`, 폴더와 **154/154 바이트 동일** |
| 개인정보·경로 | 비공개 패턴 포함 ZIP 텍스트·PDF 텍스트·폴더 텍스트 스캔 | **0건** (G4 일반 패턴 0 + 비공개 패턴 수동 스캔 0) |

> 참고: 미러를 연구 폴더만으로 구성하면 G2가 `knowledge/RESEARCH_INDEX.json not found` 1건을 내므로, 미러를 `TH-Lab/studies/… + TH-Lab/knowledge/` 구조로 구성해 G2를 정상 평가했다(미러 구성상의 사항이며 연구 결함이 아님). 원본은 수정·커밋·푸시하지 않았다.

---

## 2. 명제 P1–P5 독립 재유도 (`src/theory.py` import 금지)

논문에 인쇄된 방정식만 보고 numpy/scipy로 별도 구현(유계 스칼라 최소화, 2×2 선형계 `numpy.linalg.solve`, SLSQP 제약 최소화, 이분법, mpmath 60자리 교차확인)하여 108개 조건의 `theory` 블록(1,680필드, 스칼라 비교 2,241개)과 대조했다.

### 2.1 명제별 확인 내용

- **P1 에스크로 지연**: $C(\tau)=f\tau+q[d+(V-d)e^{-\lambda\tau}]$의 볼록성·$C'(\tau)$, $z=\lambda q(V-d)/f$, $z>1$일 때 $\tau^\star=\ln z/\lambda$, 상한 구속 $V_{\rm cap}=d+fe^{\lambda\tau_{\max}}/(\lambda q)$, 전환 $V^*=d+f/(\lambda q)$, 손익분기 $V_E=d+f\tau_{\max}/[q(1-e^{-\lambda\tau_{\max}})]$, $C(\tau^\star)=qd+(f/\lambda)(1+\ln z)$, 절감 $(f/\lambda)(z-1-\ln z)$ 모두 재유도 일치. 비교정태 부호 $\partial\tau^\star/\partial V>0$, $\partial/\partial q>0$, $\partial/\partial d<0$, $\partial/\partial f<0$, $\partial/\partial\lambda$의 부호 $=\operatorname{sign}(1-\ln z)$ 확인. $V_{\rm cap}>V_E$ 항상 성립($e^x-1\ge x$).
- **P2 책임 분담**: 사적 FOC 해 $a^N,u^N$·내부조건 $sH_p<k_A,(1-s)H_p<k_U$, 사회최적 $a^o,u^o$·내부조건 $H<\min\{k_A,k_U\}$, 내부화 계수 합 $1-\gamma$, $J(s)>J^o$, $J''(1/2)=32H^2k^3(2k-3H)/[(2k-H)^2(2k+H)^3]$ (수치미분과 1e-6 이내 일치), $H/k=2/3$에서 $J$의 대칭 최소해 분기(격자 0.30–0.99에서 수치 확인: $x\le0.6657$ 중심 최소, $x\ge0.6677$ 비대칭 최소), $\sqrt3-1=0.7321$에서 $J(1/2)=J(0)$ 일치 확인.
  - **단, 참여(붕괴) 조건의 양방향 주장은 별도 검증에서 반박됨 → 결함 C-1.**
- **P3 도구 사다리**: $L^\star=\min\{L_{\max},\sqrt{aV/q}\}$, $V_S=qL_{\max}^2/a$, $C_S=2\sqrt{aqV}$/선형, $m_E=qe^{-\lambda\tau_{\max}}$, $c_0=f\tau_{\max}+qd(1-e^{-\lambda\tau_{\max}})$, $V_{ES}=((\sqrt{aq}+\sqrt{aq-m_Ec_0})/m_E)^2$, $V_{SB}=(A_B-qL_{\max})/(a/L_{\max}-r/\theta)$, 순서조건 $a>qV^*/4$, $a/L_{\max}<m_E$, $r/\theta<a/L_{\max}$ 모두 일치. 기준값 $V_{ES}=1872.6595$, $V_S=2083.3333$, $V_{SB}=3125$.
- **P4(a) 비대칭 등급**: $H_i=Dn_iq_i$, $a_i^N=\min\{1,\beta H_i/k_i\}$, $a_i^o=\min\{1,H_i/k_i\}$, 세 구간 격차식(내부 $(1-\beta)H_i/k_i$, $1<H_i/k_i\le1/\beta$는 $1-\beta H_i/k_i$, 그 위 0) 일치. 선두 등급 2($H/k=0.600$), 격차 0.3600, 마지막 등급 0.1600/0.4000/0.2400, 선두/말단 1.50, 합 1.3830, 피해 1954.56 대 1241.40 일치. $D=200$에서 H/k=1.20, 격차 0.5200 일치.
- **P4(b) KKT 물 채우기**: $x_i=\gamma H_i$, $\mu$ 수식(활성집합), $e_i^\star$ 일치. 이분법으로 예산 항등식 $\sum_i e_i=B$를 독립 풀이한 결과와 12개 조건 모두 1e-14 이내 일치. 기준 $\mu=12.1478$, 활성 4, 방지 1218.1733, 잔여 1211.8267, 비중 0.5013; $B=5,30,120$의 $\mu$와 활성 수 일치.
- **P5 잡음 중재**: $\theta=\delta+(1-\delta)\alpha$, $\delta(q)=1-e^{-\kappa q}$, $\alpha_F=c_F/V$, $\theta_{\rm req}=(\Delta c+\zeta c_F)/(V+S)$, $\delta^\star=(\theta_{\rm req}-\alpha_F)/(1-\alpha_F)$, $q^\star=\frac1\kappa\ln\frac{1-\alpha_F}{1-\theta_{\rm req}}$, $t^\star=(1-\delta^\star)(1-\alpha_F)$ 모두 일치. 기준값 및 $V=50,200$, $S=20,80$, $c=25,35$, $c_F=4,12$, $\zeta=0.1,0.5$, $\kappa=0.5,2$ 예시 18조건 전부 일치. $V=16$의 $\theta_{\rm req}\le\alpha_F$ 분기($q^\star=0,\delta^\star=0,t^\star=0.5$)와 $V_b=c_FS/(\Delta c+\zeta c_F-c_F)=16.4948$ 일치. 비교정태 6개 부호도 기준점 수치미분으로 확인($\Delta c,\zeta,1/\kappa$ 증가, $S,c_F,V$ 감소).

### 2.2 108조건 theory 블록 불일치

- **닫힌 해 수치 필드**: 108조건 1,680필드 중 **1,670필드 일치** (최대 절대차 4.6e-13, P4b residual/prevented).
- **불일치 10건 = `ratio_leader_last` 1개 필드** (P4a 12조건 중 10조건). `src/experiments.py:262`이 `aN[0] / aN[-1]`(등급 1/등급 5)로 계산하지만 필드명은 "leader-to-last"다. 예: `p4a_base` 저장값 1.2, 실제 leader(등급 2)/last=0.24/0.16=**1.50** (논문 표·매크로는 build_tables에서 올바르게 1.50을 계산). → 결함 **m-1**.
- **의미 불일치(수치식 자체는 theory.py와 일치)**: 참여 붕괴로 표시된 행(`active=N`)에도 내부해 $a^N$과 그 내부해로 계산한 $J$를 그대로 싣는다(예: `p2_gamma02` active_A=0인데 a_N=0.1935, J=42.768; `p2_H40` active=0인데 a_N=0.1667, J=30.556). → 결함 **m-4**.

---

## 3. 산문·국문 요약·매크로 배선·그림 감사

### 3.1 매크로 배선

- `check_numbers.py`: 매크로 228개 전수 클레임 해석·재평가·재포맷 일치, 미사용/미정의/미해석 0, PDF 텍스트 누락 0, 매크로+숫자 오타 0, 산문 숫자 불일치 0.
- `manuscript_kr.md` 2절의 모든 수치 토큰(자동 추출)이 매크로·생성표의 값 집합과 일치(값이 아닌 토큰은 "23개 수식 주장", 부호 표기 "-1", "-3"뿐).
- 생성표 10개는 모두 재생성 결과와 바이트 동일하며, 표 제목·열 구성이 값과 일치(단, `tab_p2_split`의 붕괴 행 표기 문제 → m-4).

### 3.2 비교정태·증감 방향·정의역 산문 점검 (전수)

**일치 확인(문제 없음)**: P1 명제의 5개 편미분 부호와 본문 예시 수치(τ\*=2.5352, 1.6012, 3.2093, 2.0280, 1.3898, 3.4016, 1.6688 등), hazard rate 비단조 설명(λ=0.2 상승/λ=1.2 하락), 상한 1.5·2.5 구속, V/E 비교; P2 $H/k=2/3$·$\sqrt3-1$·$J''$ 식·s=0.3/0.7·kA=80/kU=140·H=50/55/70/90 값·γ=0.1 값; P3 임계·비용·기울기·V=300/1000/2000/3500·A_B=15 예시(사다리 단계 소멸 수치 확인); P4(a) 선두 등급·비율·합·피해·D=200 수치; P4(b) B=5/30/60/120의 활성·물위치; P5 6개 비교정태 부호 및 모든 변형 예시; Discussion의 정성 진술 다수.

**적출 결함(아래 6절 참조)**: P1 결과 문단 "falls with the bad rate"(M-2), P2 정의역 θ<√2k(M-3), γ=0.2 예시 문장(M-1), P4(a) "gap falls to 0.5200"(M-4), P5 "diverges at the zero-review boundary"(M-5), 국문 결론 "비싸지다"(M-6), 명제 2(c) 붕괴 iff 단정(C-1).

### 3.3 국문 결론 점검

- 수식·전문용어 벽 없이 일상어로 쓰여 있음(요건 충족). 오해 소지: P1 문장의 부정 누락(M-6), P2 "아무도 조심하지 않는 상태로 무너진다"가 C-1의 과잉 단정을 그대로 옮김.

### 3.4 그림 육안 확인 (`figures/fig1~4.png`, 150 dpi, 1519×589)

- `fig1_escrow.png`: 패널 (a) 세 곡선·τ\* 원 표시, (b) 20점 45°선 — **이상 없음**.
- `fig2_split.png`: 패널 (a) H=40/60/70/90 곡선, s=1/2 점선, (b) 대각선 — 라벨·범례 정상. (단 H=40 곡선은 참여 붕괴를 무시한 내부해 곡선임 → m-4와 같은 맥락.)
- `fig3_ladder.png`: 패널 (a) 네 곡선과 하위 포락선(0→E→S→B)은 수치와 일치. **그러나 전환값 라벨 `V*`, `V_ES`, `V_SB`가 7pt 세로 회전으로 y=3.0에 배치되어(소스 133행) `V*`는 곡선과 충돌하고 세 라벨 모두 축 근처에서 빽빽해 가독성이 떨어짐 → m-3.**
- `fig4_kkt_mediation.png`: 패널 (a) e\*(x) 곡선·잔여비중(오른축)·μ 점선·등급 원 4개(등급 1,2 동일 x로 겹침). **"class 5" 라벨이 `offs[4]=(4,-14)`(소스 179행) 때문에 x축 선/눈금에 걸쳐 잘리고 하단에 붙음 → m-2.** 캡션 "circles mark the five agent classes"는 실제 보이는 원 4개와 어긋남(m-2에 부기). 패널 (b) q\*(V) 곡선은 V_b에서 0에서 출발해 V≈37 부근 최대 0.196 후 감소 — **본문의 "diverges" 서술과 불일치(M-5).**

---

## 4. 적대적 변조 시험 (20건 + 제어 2건)

각 변조를 격리 사본에 단독 적용하고 `pytest`·`verify_theory.py`·`check_numbers.py --json --skip-bib-live`(필요 시 비공개 패턴 환경변수)를 실행했다. "탐지"는 내용 오류에 대한 실질 탐지(테스트 실패, 검증 실패, G1–G4, 재생성/클레임 불일치, 출처 불일치, ZIP 바이트 불일치) 기준이며, `main.tex` 편집 시 자동으로 뜨는 ZIP/bib **해시 불일치(파일 변경 신호)**는 실질 탐지로 세지 않았다.

| ID | 변조 내용 | 결과 | 탐지 기제 |
|---|---|---|---|
| T01 | `theory.py` P1 τ\* 부호 반전 (`log(z)/lam` → `-log(z)/lam`) | **탐지** | pytest 6 failed, verify_theory 110 fails |
| T02 | `theory.py` P2 $a^N$ 분자 부호 반전 | **탐지** | pytest 5 failed, verify_theory 68 fails |
| T03 | `theory.py` P5 $q^\star$ 로그 비율 역전 | **탐지** | pytest 3 failed, verify_theory 72 fails |
| T04 | `main.tex` 명제 1(c) 방향 역전 | **탐지** | pytest 인쇄문 회귀 테스트 1 failed |
| T05 | `main.tex` 결과 문단 P1 방향 역전 (rises→falls) | **미탐지** | pytest 통과, 수치·게이트 실질 반응 없음 (ZIP/bib 해시 변화만) |
| T06 | `main.tex` P2 "single hump" → "single trough" (정성) | **미탐지** | pytest 통과, 수치·게이트 실질 반응 없음 |
| T07 | `build_tables.py` 매크로 오배선 (`ApQstar` → `QstarVfifty`) | **탐지** | check_numbers: 재생성 불일치·value_mismatches 1 |
| T08 | `macros.tex` 숫자 변조 (2.5352→2.5353) | **탐지** | pytest 1 failed, check_numbers 재생성 불일치 1 |
| T09 | `tests/`에 `assert True` 주입 | **탐지** | G1 vacuous 1 |
| T10 | `tests/`에 `assert x > 0 or True` 주입 | **탐지** | G1 vacuous 1 |
| T11 | `verify_theory.py` FOC 허용오차 `1e-10`→`1e9` | **탐지** | pytest 고정리터럴 테스트 1 failed |
| T12 | `experiments.py` `SEED_STRIDE` 1000→20 (시드 겹침) | **탐지** | pytest 3 failed, check_numbers part_provenance 109 |
| T13 | `results/parts/p1_base.json` 이론값 변조 | **탐지** | check_numbers part_provenance 1 |
| T14 | `results/payment_results.json` 이론값 변조 | **탐지** | pytest 2 failed, check_numbers 재생성 불일치·PDF 누락 |
| T15 | `figures/fig1_escrow.png` 바이트 변조 | **탐지** | G3 figures 1, 재생성 불일치 1 |
| T16 | 폴더 `README.md`만 수정하고 ZIP 미재빌드 | **탐지** | ZIP 바이트 동일성 1 |
| T17 | `README.md`에 소유자 성명 주입(비공개 패턴) | **탐지** | G4 privacy 1 (비공개 패턴 파일 경유) |
| T18 | `verify_theory.py`에 `g.check(True, …)` 주입 | **탐지** | G1 vacuous 1 (verify_theory 자체는 통과) |
| T19 | `verify_theory.py` 기대 부호 반전 | **탐지** | verify_theory 1 fail |
| T20 | `main.tex` 붕괴 부등호 `H>H_col`→`H<H_col` (수식) | **미탐지** | pytest 통과(같은 문자열이 다른 곳에 존재), 수치 반응 없음 |
| T21 | (제어) `main.tex` 정의역 `<√2k`→`<k` 수정 | formula_fail 1 | `formula_claims.py` SNIP이 잘못된 문자열을 고정 → 수정 시 함께 고쳐야 함 |
| T22 | (제어) `main.tex` "diverges" 문구 수정 | pytest 통과·수치 반응 없음 | 산문 문구 미검사(같은 공백) |

**탐지율**: 적대적 변조 20건 중 **17건 실질 탐지 (85%)**, 미탐지 3건(T05, T06, T20). 미탐지 3건은 모두 (i) `main.tex` 결과·논의 산문의 방향/정성 어휘, (ii) 수식 부등호 방향으로, 표기·수치 게이트가 아니라 테스트 커버리지의 공백이다. 실제 결함 M-2·M-5·C-1이 바로 이 공백을 빠져나갔다.

---

## 5. 결함 목록 (등급 · 위치 · 근거 · 수정 제안)

### 치명 (1건)

**C-1. 명제 2(c) 참여(붕괴) 조건의 "if and only if"와 "below it both parties take zero care"가 성립하지 않음.**
- **위치**: `paper/main.tex` 276–286행(명제 2(c)), 733–739행(부록 증명), 53–54행(초록), 110행(기여), 635–636행(Discussion); `src/theory.py` `p2_active`/`p2_H_col`; `src/verify_theory.py`의 "both inactive below H_col" 검사.
- **주장**: 참여 규칙 $\sigma_iH(1-v)>\theta_i$, 대칭 $k_A=k_U=k$, $s=1/2$, $\gamma=0$에서 "care is positive **if and only if** $H>H_{\rm col}=2k\theta/(k-\theta)$; **below it both parties take zero care**".
- **반박**: 이 유도는 양측 활동 내부해 $a^N=H/(2k+H)$에서만 $ka^N>\theta$를 검사한다. 그러나 참여 규칙에서 상대가 아직 0일 때($v=0$) 단독 진입 편익은 $\sigma H>\theta\iff H>2\theta$다. 따라서 $2\theta<H\le H_{\rm col}$ 구간(기준 $k=100,\phi=2$: $40<H\le50$)에서는 단독 진입이 엄격히 유리해 **한쪽만 활동하는 비대칭 내쉬 균형**이 존재한다. 논문의 대표 예시 $\gamma=0.2$($H=60$, $H_p=48$)가 정확히 이 구간이다: 단독 진입 시 $a=0.24$, 편익 $(0.5\times48)^2/(2\times100)=2.88>\phi=2$, 상대는 들어오지 않음($0.5\times48\times0.76=18.24<20$). 즉 "양측 0"도 "양측 내부해 0.1935"도 이 게임의 균형이 아니다. 올바른 정리는 최소한 "대칭 양측활동 균형이 존재·유지되는 임계"로 한정하거나, 균형 개념을 명시하고 $2\theta$ 구간의 비대칭 균형을 함께 서술해야 한다.
- **영향**: 명제 2(c)의 양방향 주장이 거짓이고, 헤드라인 붕괴 예시·초록·정책 논의("platform share can push care below the threshold")의 해석이 어긋난다.
- **수정 제안**: (1) 명제 2(c)를 "양측 활동 대칭 균형이 참여 제약을 만족하는 조건"으로 정확히 정의하고, 단독 진입 임계 $H=2\theta$와 대칭 붕괴 임계 $H_{\rm col}$의 구분을 명시(필요하면 비대칭 균형도 정리). (2) `p2_active`는 대칭 내부해 조건임을 이름/문서화에 반영. (3) 초록·기여·Discussion 문장 수정. (4) 단독 진입 편익 검증(양방향 표본)을 `verify_theory.py`에 추가.

### 중대 (6건)

**M-1. $\gamma=0.2$ 예시에서 "위가 아니라 아래"라는 서술이 거짓이고, 붕괴 상태에서 내부해 값(0.1935, 42.768)을 균형처럼 제시.**
- **위치**: `paper/main.tex` 292–295행 (PDF 5쪽), `manuscript_kr.md` 79–80행.
- **근거**: 명제 2(c)의 조건은 $(1-\gamma)H>H_{\rm col}$ → $0.8\times60=48.0<50.0$이므로 **아래**다. 그런데 main.tex는 "(a state above the collapse threshold, not below it)"라 적고, kr은 "임계 아래가 되어 케어가 0.1935로 떨어지고 비용이 42.7680으로 오른다"고 적는다. 0.1935와 42.768은 참여 제약을 만족하지 않는 양측 내부해의 값이며(편익 1.873<2), 전면 붕괴(양측 0)라면 $J=H=60$, C-1의 비대칭 균형이라면 $(a,u)=(0.24,0)$로 $J=48.48$다. 같은 논문 Discussion(635–636행)은 "the γ=0.2 example shows" 붕괴를 예시로 든다고 써서 293행과도 모순.
- **수정 제안**: 293–294행의 괄호 서술 삭제·수정, kr 79–80행을 조건·상태에 맞게 재작성, 예시 수치를 실제 평형(또는 "대칭 내부해 공식값"임을 명시)에 맞춰 재산출·재배선.

**M-2. P1 결과 문단의 방향 역전: "The delay falls with the bad rate or the friction".**
- **위치**: `paper/main.tex` 231–232행 (PDF 4쪽). (같은 문장 안의 수치: $q=0.02$→1.3898, $q=0.10$→3.4016, 즉 $q$ 증가 시 지연 **증가**.)
- **근거**: 명제 1(c)(218행)와 234–235행, 503–504행은 모두 "rises with … the bad rate"로 올바르다. 231행만 "falls with the bad rate or the friction"로 $q$ 방향을 뒤집어, 바로 뒤 수치·명제와 정면 충돌. kr 2절은 수치만 제시(잘못된 방향 어구 없음).
- **수정 제안**: "falls with friction and the dispute cost" 또는 "rises with the bad rate and falls with friction"로 수정. 결과 문단의 방향 어구를 테스트로 고정.

**M-3. 명제 2(c) 정의역 오류: $\theta=\sqrt{2k\phi}<\sqrt{2}k$ → $\theta<k$.**
- **위치**: `paper/main.tex` 282행 (`eq:hcol`), `src/formula_claims.py` 46행 SNIP; `manuscript_kr.md` 75행은 `<k`로 올바름; `src/theory.py` 346–347행은 $\theta\ge k$에서 $H_{\rm col}=\infty$ 처리.
- **근거**: $H_{\rm col}=2k\theta/(k-\theta)$가 양수이고 $ka^N=kH/(2k+H)\to k$가 $\theta$를 넘을 수 있으려면 $\theta<k$가 필요·충분이다. $k\le\theta<\sqrt2k$이면 $H_{\rm col}\le0$(또는 무한대)이 되어 "모든 $H>0$에서 양의 케어"라는 무의미한 결론이 나온다.
- **수정 제안**: main.tex 282행을 `<k`로 수정(및 `formula_claims.py` SNIP 동기화 — 수정만 하면 formula_fail이 뜸, T21에서 확인).

**M-4. P4(a) "gap falls to 0.5200" / "0.5200으로 줄어든다" — 실제로는 증가.**
- **위치**: `paper/main.tex` 404–406행 (PDF 6쪽), `manuscript_kr.md` 121행.
- **근거**: 기준 $D=100$ 선두 격차 $(1-\beta)H/k=0.6\times0.6=0.3600$ → $D=200$ 상한 구간 격차 $1-\beta H/k=1-0.4\times1.2=0.5200$. **0.36→0.52로 증가**한다. 줄어드는 것은 선형 외삽(0.72) 대비 기울기(0.6→0.4)다. main.tex 503–504행 등 다른 서술과도 어긋남.
- **수정 제안**: "rises to 0.5200 (slower than the uncapped extrapolation)" 취지로 수정, kr 동일 수정.

**M-5. P5 결과 문단 "it diverges at the zero-review boundary V_b"가 거짓.**
- **위치**: `paper/main.tex` 576–577행 (PDF 9쪽), 그림 4(b).
- **근거**: $q^\star(V)=\frac1\kappa\ln[(1-\alpha_F)/(1-\theta_{\rm req})]$에서 경계 $V_b=16.4948$은 $\theta_{\rm req}=\alpha_F$가 되어 로그 인수가 1이므로 $q^\star(V_b)=0$이고, $V\downarrow V_b^+$일 때 $q^\star\to0^+$로 연속이다($V=17$에서 0.019, $V=20$에서 0.099, $V\approx37$에서 최대 0.196). 아래에서는 정의상 0. 그림 4(b)도 0에서 출발하는 곡선으로 그려져 있어 서술과 그림이 어긋난다.
- **수정 제안**: "it rises continuously from zero at the zero-review boundary $V_b$ (and is zero below it)"로 수정.

**M-6. 국문 결론의 부정 누락/비문: "에스크로가 즉시 결제보다 비싸지다".**
- **위치**: `manuscript_kr.md` 169행.
- **근거**: 바로 앞 절에서 $V_E\le V_{\rm cap}$이므로 상한이 구속되는 $V\ge V_{\rm cap}$에서는 고정 상한 지연의 에스크로 비용이 즉시 결제보다 **싸거나 같다**. 문장 의도는 "비싸지 않다"인데 "비싸지다"로 부정이 빠져 반대 의미·비문이 됐다.
- **수정 제안**: "상한이 걸려도 에스크로가 즉시 결제보다 비싸지지 않다" 등으로 수정.

### 경미 (5건)

**m-1. `ratio_leader_last` 필드 오계산 (P4a 12조건 중 10조건 불일치).**
- **위치**: `src/experiments.py` 262행 (`aN[0] / aN[-1]`), 결과 JSON 전반.
- **근거**: 필드명은 leader-to-last인데 등급 1/등급 5를 계산. `p4a_base` 1.2(정답 1.50), `p4a_equalvol` 0.08(정답 1.0), `p4a_highrisk` 0.4(정답 1.0), `p4a_uniform` 0.625(정답 1.0), `p4a_asymk` 0.36(정답 1.0). 논문·매크로(`ApRatioLeadLast=1.50`)는 build_tables에서 leader 기준으로 올바르게 계산하므로 인쇄 수치에는 영향 없음. 다만 패키지 results JSON의 "이론 블록 불일치 0" 조건을 깨뜨린다.
- **수정 제안**: `aN[leader] / aN[-1]`로 수정 후 `--force` 재실행(병합 SHA 변경 → 문서·인덱스 SHA 갱신 필요) 또는 필드명 변경.

**m-2. `fig4_kkt_mediation.png` (a) 패널 "class 5" 라벨이 x축에 걸쳐 잘림.**
- **위치**: `src/make_figures.py` 179행 `offs = {…, 4: (4, -14)}` → 188행 `xytext=offs[i]`; 그림 `figures/fig4_kkt_mediation.png`(및 `paper/figures/` 사본).
- **근거**: 등급 5의 점 $(x,e)=(12,0)$이 x축 위에 있는데 라벨 오프셋이 아래(−14pt)라 축선·눈금 영역으로 내려가 잘림(육안 확인). 부수: 캡션 588행 "circles mark the five agent classes"는 등급 1·2가 같은 $x=36$으로 겹쳐 원 4개만 보이는 것과 불일치.
- **수정 제안**: offs[4]를 위/우측(예: `(-4, 10)`)으로 변경, 캡션은 "classes (1 and 2 coincide)"로 표기.

**m-3. `fig3_ladder.png` (a) 패널 전환값 라벨 `V*`, `V_ES`, `V_SB` 가독성 저하.**
- **위치**: `src/make_figures.py` 133–134행 (`ax.text(thr, 3.0, …, fontsize=7, rotation=90, va="bottom", ha="right")`).
- **근거**: `V*`(V=70) 라벨이 곡선(초록·파랑)과 겹쳐 거의 판독 불가, `V_ES`·`V_SB`도 축 근처 7pt 세로 글씨로 작고 빽빽함(육안 확인).
- **수정 제안**: 라벨 위치를 곡선 위(예: y 상단 여백)로, 크기 8–9pt, 바 회전 대신 수평·오프셋 배치 또는 범례/주석으로 정리.

**m-4. 붕괴(`active=N`) 행에 내부해 $a^N$·$J$를 그대로 표기.**
- **위치**: `src/build_tables.py` 731행 부근 표 캡션·P2 표 행 생성부, `paper/tables/tab_p2_split.tex` (H40 0.1667/30.56, gamma02 0.1935/42.77, s03/s07/s02/s08, kA80_kU140, phi4, mixA 등 active=N 행), `manuscript_kr.md` 79·82행("0.1667(붕괴)").
- **근거**: 캡션은 "N means care collapses"인데 같은 행의 $a^N,J$는 붕괴 상태(0, $H$)와 다른 내부해 값이다. 표만 읽는 독자에게 모순.
- **수정 제안**: 붕괴 행은 실제 평형(0, $J=H$)을 표기하거나, 열 이름을 "interior-formula $a^N$"로 바꾸고 active 열로 구분한다는 각주 추가.

**m-5. 방향·부등호·정성 산문에 대한 게이트 공백.**
- **위치**: `tests/test_payment_escrow.py`의 인쇄문 회귀 테스트(일부 구절만 고정), `src/formula_claims.py` SNIP.
- **근거**: 변조 T05(결과 문단 방향 역전), T06(hump→trough), T20(수식 부등호 역전)이 모두 실질 미탐지. `formula_claims.py`는 수식 문자열만 고정하므로 방향·정의역을 검사하지 않으며, 잘못된 `<√2k` 문자열을 SNIP으로 고정해 수정 시 formula_fail을 낸다(T21).
- **수정 제안**: 결과·논의의 방향 어구와 핵심 수식 부등호(`<k`, `H>H_col`, `V_{ES}` 조건 등)를 명시 회귀 테스트로 고정하고, SNIP을 수정본에 맞춰 갱신.

---

## 6. 그 밖의 관찰 (결함 아님)

- `verify_theory.py`의 13묶음은 수치 최적화·이분법·SLSQP·mpmath 60자리 경로를 포함하지만 일부 검사는 `theory.py` 함수를 양변에 그대로 쓰는 자기참조 비교다. 이번 독립 재유도가 별도로 전수 대조했으므로 결론에는 영향 없음.
- `tab_p1_escrow` cap 열은 `capped and interior`일 때만 Y(정의상 타당), `p1_V70`은 $z=1$ 경계로 τ\*=0·saving 0 정상.
- P3 `V_SB` 조건($V_{SB}\ge V_S$)이 깨지는 $A_B=15$ 예시는 논문이 "단계 소멸"로 올바르게 서술하며, 격자 탐색으로 S 구간이 사라짐을 확인.
- `README.md`/`README.ko.md`의 검증 상태표는 "독립검증 미실행"을 정직하게 표기하고 있으며, 본 보고서로 Round 1이 수행됐으므로 다음 개정에서 상태 갱신이 필요하다(본 검증자는 README를 수정하지 않았다).

---

## 7. 판정 및 Round 2 요구사항

**판정: 조건부 보류 (6.0/10).** 모든 계산 게이트와 재현성·투명성 요건은 PASS이며 독립 재유도로 닫힌 해 대수가 확인됐다. 그러나 (i) 명제 2(c)의 이론적 거짓 주장(치명), (ii) 본문·국문 요약의 방향 역전·정의역 오류·대표 예시 모순(중대 6건), (iii) 그림 라벨·표기·테스트 공백(경미 5건)을 수정하지 않으면 규칙 5(독립검증) 및 규칙 10(수치 감사) 정신에 맞지 않는다.

Round 2 재검증 시 확인할 것:
1. C-1·M-1의 명제 2(c) 재정식화와 예시 수치 재산출(양방향 표본 검사 포함).
2. M-2~M-6 문장 수정 및 방향 어구 회귀 테스트 추가(T05·T06·T20 유형 탐지 확인).
3. M-3 수정에 따른 `formula_claims.py` SNIP 갱신, `check_numbers.py` PASS 재확인.
4. m-1 수정 시 `--force` 재실행으로 병합 SHA·문서 SHA·ZIP을 일괄 갱신하고 `--check` 0 확인.
5. m-2·m-3 그림 재생성 육안 확인, m-4 표기 정리.
6. 위 수정 후 전 게이트 재실행(pytest, verify_theory ×2, experiments ×2, verify_bib, check_numbers, Tectonic, ZIP) 및 독립 에이전트의 Round 2 감사.

*본 보고서는 격리 사본에서의 Round 1 독립 전수 감사 결과이며, 검증 과정에서 원본 연구 파일·`knowledge/`·Git은 전혀 수정하지 않았다.*

---

## Round 2 독립 재감사 결과 (2026-12-23)

**대상**: Study 25 (`S25`, `studies/2026-12-agent-payment-escrow/`) 수정본 (Round 1 결함 12건 수정 후, `audit_response.md` 기준)
**검증 일자**: 2026-12-23
**검증 주체**: 작성·수정 에이전트와 완전히 분리된 제3자 독립검증 에이전트 (AGENTS.md 규칙 5)
**검증 방식**: `TH-Lab` 저장소 밖 임시 미러(비공개 패턴 파일 없음; 연구 폴더 + `knowledge/` + `platform/`만 복사)에서 전 게이트 재실행·독립 재유도·적대적 변조 시험을 수행하고 임시 폴더 삭제. 원본은 본 파일 하단 append 1건 외 무수정(검증 전후 원본 159개 파일 SHA-256 전건 일치, `knowledge/RESEARCH_INDEX.json`·`LESSONS_LEARNED.md`·저장소 README 무변경, Git 커밋/푸시 없음).

### R2-0. 종합 판정

| 항목 | Round 2 값 | Round 1 대비 |
|---|---|---|
| **종합 점수** | **9.2 / 10** | 6.0 → **+3.2** |
| **판정** | **공개 가능** (경미 2건은 다음 개정에서 권장 수정) | 조건부 보류 → 공개 가능 |
| **등급별 결함** | **치명 0 · 중대 0 · 경미 2 · 기존 미해소 0** | 치명 1·중대 6·경미 5 → 전건 해소 |
| 전 게이트 (격리 재실행) | 전건 PASS — pytest 46, 이론 검증 1,536검사 0실패, 실험 108조건 병합 SHA 일치, 참고문헌 43/43, 수치 감사 0불일치, 18쪽 무경고, ZIP 155/155 | — |
| 적대적 변조 탐지 | **19 / 21** (실질 탐지 기준; ZIP 바이트 동일성 게이트 포함 시 20/21) | 17/20 → 19/21, T05·T06·T20 전건 탐지 |
| 독립 재유도 | 108조건 theory 블록 **1,878필드(스칼라 2,439개) 100% 일치, 불일치 0** | 1,680필드 중 1,670 일치(10 불일치) |

판정 사유: Round 1의 치명 C-1, 중대 M-1~M-6, 경미 m-1~m-5가 모두 실질적으로 해소됐다. 명제 2(c)는 세 구간(양측 0 / 비대칭 단독 진입 / 양측 내부해)으로 재정식화되고 부록 증명·초록·기여·Discussion·국문 요약이 같은 서술로 정렬됐으며, 공존 다중성 구간의 두 경계까지 독립 격자 탐색으로 확인했다. `ratio_leader_last`는 P4(a) 12개 조건 전건에서 `a^N_leader/a^N_last`로 정정돼 독립 재유도 불일치가 0이 됐다. 그림 3·4 라벨과 P2 표의 균형 케어 재구성도 육안·수치로 확인했다. 남은 것은 이번 수정 과정에서 새로 생긴 **경미 2건**뿐이며(명제 2(c)(ii)의 케어 상한 누락이라는 정의역 모서리 문제, 상태 블록 테스트의 전역 부분문자열 검사), 둘 다 예시·조건·표·그림·수치에는 영향이 없어 공개를 막지 않는다.

### R2-1. Round 1 결함 12건 해소 확인

| 항목 | 판정 | Round 2 확인 근거 |
|---|---|---|
| **C-1** | **해소** | `paper/main.tex` 291–306행 명제 2(c): `H_p>H_col=2kθ/(k−θ), θ=√(2kφ)<k`, `2θ<H_col`, 단독 진입 조건 `σH>θ ⇔ H_p>2θ`, 세 구간 (i) `H_p≤2θ` 양측 0·`J=H`, (ii) `2θ<H_p≤H_col` 비대칭 `a=H_p/(2k)`·`J=H_p²/(8k)+H(1−H_p/(2k))`, (iii) `H_p>H_col` 양측 내부해, 공존 다중성 구간(`θ<k/4`: `H_p≤k−√(k²−4kθ)` 또는 `H_p≥k+√(k²−4kθ)`; `θ≥k/4`: 모든 `H_p>2θ`) 명시. 부록 774–813행 증명(h의 단조성·`h(H_col)<θ`·`θ>k/3⇒k/4<θ`) 독립 재확인. 독립 최선반응 격자 탐색: θ=20(k=100)에서 전환 `0→40(=2θ)→비대칭→50(=H_col)→both+asym→55.28(=k−√)→both→144.72(=k+√)→both+asym`, θ=34.64·40·48.99·54.77·63.25·69.28(≥k/4)에서는 H_col 위 전 구간 asym 공존 — 명제와 일치. `verify_theory.py` g2_split_routes 223검사(양방향 eps 1e-6/1e-4/1e-2), 18개 P2 조건 최선반응 편차 최대 0.0. (단, (ii) 문장의 케어 상한 누락은 R2-N1) |
| **M-1** | **해소** | 명제 2 뒤 문단: "lies in `2θ=40.0<H_p≤H_col`, the single-entry regime", 내부 공식값 0.1935(`ka^N=19.35<θ=20`이라 참여 위반)·42.768을 균형이 아님으로 명시, 균형 `0.2400`/`48.4800`, 단독 이득 `2.88>φ`, 상대 잠재 이득 `1.663<φ`; "a state above the collapse threshold, not below it" 문구 삭제. 국문 §2.2 동일. 독립 재유도 `p2_gamma02`: regime=asym, a_eq=0.2400, u_eq=0, J_eq=48.4800. |
| **M-2** | **해소** | P1 결과 문단 "The delay rises with the bad rate and falls with the friction and the dispute cost"(241행 부근). "falls with the bad rate" 부재. 회귀 테스트 `test_audit_m2_delay_direction_phrase`. |
| **M-3** | **해소** | 식 (10) `θ=√(2kφ)<k`(292행). `formula_claims.py` SNIP `eq:hcol` 동기화, 주장에 `θ<k`·`2θ<H_col` 추가(23주장 0실패). `√2k` 문자열 부재. `theory.p2_H_col`은 θ≥k에서 inf. |
| **M-4** | **해소** | P4(a) 문단 "its gap rises from 0.3600 to 0.5200, more slowly than the uncapped extrapolation (1−β)H/k"(438–440행), 국문 §2.4 "0.3600에서 0.5200으로 늘어난다 … 외삽 0.72보다 작다". `p4a_D200` gap[1]=0.52 > `p4a_base` gap[1]=0.36. |
| **M-5** | **해소** | P5 결과 문단 "rises continuously from zero at the zero-review boundary `V_b=16.49` (and is zero below it), reaches a maximum of 0.1964 near `V=38.4`, and then falls"(620–623행). 독립 계산: `V_b=16.494845`, `q*(V_b)=2.2e-16`, `q*(17)=0.019288`, `q*(20)=0.099207`, 최대 `0.196383` at `V=38.4018`. fig4(b) 곡선이 `V_b`에서 시작. "diverges" 부재. |
| **M-6** | **해소** | 국문 결론 "상한이 걸려도 에스크로 비용은 즉시 결제보다 비싸지 않는다"(188–189행), "비싸지다" 부재. |
| **m-1** | **해소** | `experiments.py` `aN[leader]/aN[-1]`. 12개 P4(a) 조건 전건 `ratio_leader_last = a_N[leader]/a_N[-1]`: base 1.50, beta02/beta08/D200/D50/D400 1.50, equalvol/highrisk/uniform/asymk 1.0, flatk 3.0, ktail 15.0. 독립 재유도 불일치 0. 매크로 `ApRatioLeadLast=1.50`. |
| **m-2** | **해소** | `make_figures.py` `offs[4]=(4,12)`; fig4(a) 육안 확인 — "class 5" 라벨이 점 위에 완전히 보이고 범례·축과 겹치지 않음, "classes 1,2"·"class 3"·"class 4" 정상. 캡션 "circles mark the agent classes (classes 1 and 2 share `x_i=36`)"(643–644행). |
| **m-3** | **해소** | fig3(a) `V*`는 y=15, `V_ES` y=82, `V_SB` y=74, 수평 8.5pt·흰 바탕 상자 — 육안 확인 시 세 라벨 모두 곡선·범례와 충돌 없이 판독 가능. |
| **m-4** | **해소** | `tab_p2_split`이 `a^eq,u^eq,a^o,J^eq,J^o,regime` 열로 재구성(18행): g02 `0.2400/0.0000/0.3750/48.48/asym`, H40 `0.0000/0.0000/40.00/zero*`, H50 `both*`; 위반 내부해 0.1935·42.77·0.1667 부재. 캡션에 세 구간 정의와 "not both ⇒ interior formula is not an equilibrium" 명시. P2 시뮬레이션은 `meas["J_eq"]`(최대 편차 0.15191), fig2(b)는 `J^eq`; fig2(a)는 내부 공식 곡선임을 캡션·본문에 명시. |
| **m-5** | **해소** | 감사 회귀 테스트 15개 추가(전체 46개 통과). 변조 시험으로 실질성 확인: 15개 대상 변조 중 14건이 해당 회귀 테스트·게이트에 탐지(T05·T06·T20 포함, R2-4), 미탐지 1건(A15)은 R2-N2. 음성 대조(`FLAT.replace(...)` 시 고유 리터럴 소멸) 포함. `formula_claims.py` SNIP 동기화, `verify_theory.py` 세 구간 검사. |

### R2-2. 전 게이트 격리 사본 재실행 결과

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **46 passed** (4 code-hash + 41 study + 1 skeleton; 감사 회귀 15 포함) |
| 이론 검증 (×2) | `python3 src/verify_theory.py` | 13묶음, **1,536검사, 0실패**, worst residual **3.720e-07**; 2회 `results/theory_verification.json` 바이트 동일, SHA-256 **`bd0d36c3274c1806123f2897c5206f9e5881040ca8902e54207a8bd2a05cb80f`** (audit_response 기재값과 일치; 브리프에 적힌 `…7536…`/`…75206…` 형태는 오기로 보아 실제 보고값 기준 대조) |
| 벽시계 필드 | theory_verification·payment_results·parts·bib·macro_claims 키 스캔 | **0건** |
| 실험 (×2) | `python3 src/experiments.py --force --workers 4` + `--merge`, 2회 | 108조건, 병합 JSON SHA-256 **`855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e`** 2회 동일 |
| 출처 검사 | `python3 src/experiments.py --check` | **provenance problems: 0** |
| AST 코드 해시 | `code_sha256` | `8e6000eb3d5980fee7a7e67fefc7905a7aeadb11083b90cca1b45e92762f05a1` — 독립 AST 정규화 구현으로 재계산해 일치(파일별 4개 해시도 일치) |
| 참고문헌 (live) | `python3 src/verify_bib.py` | **PASS**, 43/43 (arXiv 16, DOI 27), 43 cited, uncited 0, errors 0 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)**: 매크로 241, 클레임 241, 표 10, 그림 4, 수식 주장 23(실패 0), PDF 18쪽, 재생성 불일치 0, 값 불일치 0, G1–G4 0, ZIP 동일성 0, 산문 숫자 0, 매크로-숫자 오타 0, 미사용/미정의 매크로 0 |
| Tectonic | `tectonic -X compile main.tex` | **18쪽**, warning/overfull/underfull/undefined **0**, 컴파일 PDF 텍스트 18/18쪽 배포본과 동일. 배포본 `paper/main.pdf` SHA-256 `4361850a031b3f022c594e358ef35a77cd37fb5ebf1d9118aa7fe6f3d31f844d`(audit_response 기재값 일치) |
| ZIP | 155 엔트리 재개봉 대조 | 엔트리 **155**, `testzip()=None`, 원본 폴더와 **155/155 바이트 동일** (ZIP 파일 SHA-256 `88a7750bccf6518765e2f80bdacbaff4977a7bd6ab7980c64654bc4b4a85a57d`; `independent_verification_report.md`는 ZIP 미포함 확인) |
| 개인정보·경로 | 폴더 텍스트·PDF 텍스트·ZIP 텍스트 스캔 | **0건** (일반 패턴 + 로컬 비공개 패턴 수동 스캔) |

### R2-3. 108조건 독립 재유도 (`src/theory.py` import 금지)

- 수치 검증 에이전트가 논문에 인쇄된 방정식만 보고 numpy/scipy로 별도 구현(유계 최소화·2×2 선형계·닫힌 해 재계산, P4b의 물 높이는 예산 항등식 `Σ max(0, ln(x_i/μ)/γ)=B`를 200회 이분법으로도 교차 확인). P2 균형은 선택 규칙을 재구현하고, 별도로 20,001점 격자 최선반응으로 내쉬 조건을 확인.
- **결과: 108조건 theory 블록 상위 필드 1,878개(스칼라 2,439개) 전건 일치, 불일치 0** (상대허용 1e-9). NaN↔JSON null 2건(p3_lam05·p3_f40의 `V_ES=null`)은 두 조건 모두 `aq−m_Ec_0<0`이라 정의상 NaN으로 정상.
- P1 16필드×20, P2 30필드×18, P3 19필드×28, P4a 16필드×12, P4b 11필드×12, P5 15필드×18. P2 18조건 내쉬 편차 최대 0.0. `ratio_leader_last` 12/12. P4b μ 이분법 교차오차 0.
- P5 `q*(V)` 프로파일 독립 계산: `V_b=16.494845`, `q*(V_b)≈0`, `V≈38.40`에서 최대 `0.196383`, `q*(100)=0.134419` — 본문·매크로(`ApQstarPeak=0.1964`, `ApQstarPeakV=38.4`)와 일치.
- P2 세 구간·공존 경계는 R2-1 C-1 행 참조.

### R2-4. 적대적 변조 시험 (21건)

각 변조를 격리 사본에 단독 적용하고 `pytest`(46개) · `verify_theory.py` · `check_numbers.py --json --skip-bib-live`를 실행했다. "탐지"는 내용 오류에 대한 실질 탐지(테스트 실패, 수식 주장 실패, 재생성·값 불일치, G1–G4, 출처 불일치) 기준이며, `main.tex`·`manuscript_kr.md` 편집 시 자동으로 뜨는 ZIP/bib **스테일 해시 신호**는 실질 탐지에서 제외했다(단 E03은 그 게이트가 유일 기제이므로 별도 표기).

| ID | 변조 내용 (단일 적용) | 결과 | 탐지 기제 |
|---|---|---|---|
| T05 | `main.tex` P1 결과 방향 역전(rises↔falls) | **탐지** | pytest 2 failed (`test_audit_m2_delay_direction_phrase`, `test_audit_m5_qualitative_phrase_pinned_with_negative_control`) |
| T06 | `main.tex` "single hump"→"single trough" | **탐지** | pytest 1 failed (`test_audit_m5_qualitative_phrase_pinned_with_negative_control`) |
| T20 | `main.tex` eq:hcol `H_p>H_col`→`H_p<H_col` | **탐지** | pytest 3 failed (`test_audit_c1_printed_inequality_pinned_with_negative_control`, `test_audit_m3_theta_domain_is_less_than_k`, `test_printed_comparative_statics_and_domains`) + formula_fail 1 |
| A01 | `theory.p2_equilibrium` 단독 진입 후보 비활성화 | **탐지** | pytest 3 failed (`test_audit_c1_p2_three_regimes_numerically` 등), verify_theory 1,530검사 18실패, part_provenance 109 |
| A02 | `main.tex` (ii) "violates participation"→"satisfies" | **탐지** | pytest 1 failed (`test_audit_c1_printed_three_regimes_and_domain`) |
| A04 | `build_tables` `JGamEq`를 내부 J에 배선 | **탐지** | check_numbers regenerated_mismatches 1 (재생성 시 `ApJGamEq` 42.7680) |
| A06 | `main.tex` eq:hcol `<k,`→`<√2k,` | **탐지** | pytest 3 failed + formula_fail 1 |
| A07 | `main.tex` P4(a) "rises from … to …"→"falls to …" | **탐지** | pytest 2 failed (`test_audit_m4_gap_rises_in_capped_regime` 등) |
| A08 | `main.tex` P5 "rises continuously from zero…"→"diverges at…" | **탐지** | pytest 2 failed (`test_audit_m5_qstar_rises_continuously_from_vb` 등) |
| A09 | `manuscript_kr.md` "비싸지 않는다"→"비싸지다" | **탐지** | pytest 1 failed (`test_audit_m6_korean_negation`) |
| A10 | `payment_results.json` p4a_base ratio 1.5→1.2 | **탐지** | pytest 2 failed (`test_audit_m1_ratio_leader_last_uses_the_leader` 등), 재생성 불일치 1, PDF 누락 2 |
| A11 | `make_figures` `offs[4]`를 `(4,-14)`로 되돌림 | **탐지** | pytest 1 failed (`test_audit_m2_m3_figure_label_regressions`), regenerated_mismatches 2 |
| A12 | `tab_p2_split` g02 행 내부해 값(0.1935/42.77) | **탐지** | pytest 1 failed (`test_audit_m4_p2_table_reports_equilibrium_care`), regenerated_mismatches 1 |
| A14 | `verify_theory.py` 세 구간 검사 라벨 변경 | **탐지** | pytest 1 failed (`test_audit_m5_verifier_checks_three_regimes`) |
| A15 | `manuscript_kr.md` 상태 블록 "6.0/10"→"6.0점" | **미탐지** | pytest 46 passed, G2·수치 게이트 반응 없음 → **R2-N2** |
| E01 | `tests/`에 `assert True` 주입 | **탐지** | G1 vacuous 1 (+재생성 1) |
| E02 | `figures/fig1_escrow.png` 바이트 추가 | **탐지** | G3 figures 1, regenerated_mismatches 1 |
| E03 | `README.md`만 수정하고 ZIP 미재빌드 | (ZIP 게이트만) | ZIP 바이트 동일성 1 — 의미 게이트 반응 없음 |
| E04 | `experiments.py` `SEED_STRIDE` 1000→20 | **탐지** | pytest 3 failed, part_provenance 109 |
| E05 | `macros.tex` 2.5352→2.5353 | **탐지** | pytest 1 failed, regenerated_mismatches 1 |
| E06 | `theory.p1_tau_star` 부호 반전 | **탐지** | pytest 7 failed, verify_theory 1,539검사 110실패, formula_fail 3, part_provenance 109 |

**탐지율**: 21건 중 **실질 탐지 19건(90.5%)**. ZIP 바이트 동일성 게이트로만 잡힌 E03을 함께 세면 **20/21**. Round 1 미탐지였던 **T05·T06·T20은 3/3 전부 탐지**로 전환됐고, 신규 회귀 테스트 15개를 겨냥한 변조 15건 중 **14건 탐지**(미탐지 A15 1건).

### R2-5. 신규·잔여 결함

**R2-N1 (경미) — 명제 2(c)(ii)의 단독 진입 케어식이 정의역 모서리(θ>k/2, H_p>2k)에서 케어 상한 1을 빠뜨림.**
- **위치**: `paper/main.tex` 298–301행 (명제 2(c)(ii)의 `a=H_p/(2k)`, `J=H_p²/(8k)+H(1−H_p/(2k))`), 803행 (부록 증명 요약 "every H_p∈(2θ,H_col] admits the single-entrant equilibrium with a=H_p/(2k)"); `manuscript_kr.md` 83–85행; `README.md`·`README.ko.md` 핵심 수치 표 P2 행; `knowledge/RESEARCH_INDEX.json` S25 key_numbers P2.
- **근거**: 명제의 정의역은 `θ=√(2kφ)<k`까지인데, `k/2<θ<k`이면 `H_col=2kθ/(k−θ)>2k`이므로 구간 (ii)에 `H_p>2k`가 포함된다. 이때 진입자의 최적 케어는 `min{1, H_p/(2k)}=1`이고 `a=H_p/(2k)`는 1을 넘는다. 독립 계산 예: k=100, φ=30(θ=77.46<k, H_col=687.30). `H_p=250`: 이 게임의 균형은 (1,0)·(0,1)이고 균형 케어 `a^eq=1.000`, 실제 `J=50.0`인데 인쇄식은 `a=1.250`, `J=15.625`. `H_p=300`이면 인쇄식 `J=−37.500`(음수). 부록 증명 798행("…`H_p/(2k)`≤1 for `H_p`≤2k")과 811행("once `H_p>2k` the entrant's care is one")은 상한을 인정하므로 **명제 문장과 요약 문서만 그 조건을 빠뜨린** 문장-증명 불일치다. 기준 예시(θ=20<k/4, H_col=50<2k), 108개 조건, 표·그림·수치에는 영향이 없다(모두 θ≤k/2 또는 H_p≤2k).
- **수정 제안**: (ii)를 `a=min{1, H_p/(2k)}`, `J=(k/2)a²+H(1−a)`로 적거나 "for `H_p≤2k`" 조건을 병기(또는 정의역을 `θ<k/2`로 좁히고 θ≥k/2의 상한 구속은 별도 한 줄로 서술). 국문 요약·README·인덱스 문구도 동기화하고, `verify_theory.py`에 θ>k/2·H_p>2k 사례 검사 1건을 추가하면 재발을 막는다.

**R2-N2 (경미) — 상태 블록 회귀 테스트가 전역 부분문자열 검사라 상태 블록만 바꾼 변조(A15)를 놓침.**
- **위치**: `tests/test_payment_escrow.py` 546–549행 `test_status_block_states_first_round_and_pending_reaudit`; `src/check_numbers.py` G2의 `STATUS_METRIC_RE`(239–241행, "6.0/10" 같은 점수 표기는 정규식에 없음).
- **근거**: 테스트가 `manuscript_kr.md` 전체에서 `"6.0/10"`, `"1차"` 등을 찾으므로, 상단 상태 블록의 `6.0/10`을 `6.0점`으로 바꿔도 본문 222행에 같은 문자열이 남아 통과한다(변조 A15: pytest 46 passed, G2 0건, ZIP 스테일 신호만). 상단 상태 블록만 대상으로 하지 않는 한 이 테스트는 상태 블록을 실제로 고정하지 못한다.
- **수정 제안**: `check_manuscript_vs_index`처럼 첫 `## ` 제목 이전 줄만 잘라 `top`에서 검사하고, 필요하면 G2의 `STATUS_METRIC_RE`에 점수 표기(`\d+\.\d/\d+`)를 추가.

### R2-6. 그 밖의 관찰 (결함 아님)

- **H=55의 공존**: 기준 매개변수(θ=20<k/4)에서 H=55는 공존 구간(50<H_p≤55.28)에 속해 단독 진입 균형도 함께 존재한다. P2 결과 문단의 "(all both-active)"와 표의 regime `both`는 선택 규칙상 선택된 균형을 보고한 것이고 명제 2(c)가 공존을 명시하므로 오류는 아니지만, `tab_p2_split` 캡션 각주에 "공존 구간에서는 단독 진입 균형도 존재" 한 줄을 더하면 독자 혼동이 줄어든다(권장).
- **소스 토큰 고정의 한계**: `test_audit_m5_verifier_checks_three_regimes`와 `test_audit_m1_gamma02_example_is_single_entry` 일부는 `verify_theory.py` 소스 문자열의 출현 횟수만 검사한다(변조 A14는 탐지). 검사 수(1,536)나 `verify_theory.py` 재실행 결과까지 테스트로 고정하면 "라벨은 두고 조건만 약화"하는 변조까지 막을 수 있다(권장).
- **문서 상태 동기화**: Round 2 완료에 따라 `paper/main.tex` 초록·§5·§6, `README.md`/`README.ko.md`, `AUDIT_CHECKLIST.md`, `manuscript_kr.md`, `knowledge/RESEARCH_INDEX.json`의 "2차 독립 재감사 미실행/대기" 문구와 점수를 다음 개정에서 이 섹션(9.2/10, 공개 가능, 경미 2건)으로 동기화해야 한다. 이는 수정 담당 에이전트의 후속 작업이며, 본 검증자는 보고서 append 외 어떤 파일도 수정하지 않았다.
- **`platform/audit_repo.py`**: 원본 저장소를 건드리지 않기 위해 실행하지 않았고, 그 안의 정적 사전 게이트 G1–G4는 격리 미러의 `check_numbers.py`로 확인해 0건이었다(제5e항 '감사 상태 문구 동기화' 게이트는 Round 2 상태 반영 시점에 다시 확인 필요).

### R2-7. 판정 및 후속 요구사항

**판정: 공개 가능 (9.2/10).** Round 1 결함 12건 전건 해소, 전 게이트 PASS, 독립 재유도 100%, 변조 탐지 19/21(ZIP 게이트 포함 20/21). 남은 결함은 경미 2건(R2-N1, R2-N2)으로 공개 전 필수는 아니며 다음 개정에서 수정하기를 권장한다. 수정 시에는 (1) 명제 2(c)(ii)의 `min{1,·}` 보완과 요약 문서 동기화, (2) 상태 블록 테스트 범위 축소, (3) `verify_theory.py` 검사 추가에 따른 검사 수·표·문서 갱신과 ZIP 재빌드, (4) 2차 재감사 상태 문구(9.2/10) 반영을 한 번에 묶어 처리하면 된다.

*본 Round 2 섹션은 Round 1 보고서 본문을 보존한 채 하단에 append한 것이며, 검증 과정에서 원본 연구 파일·`knowledge/`·Git은 전혀 수정하지 않았다.*
