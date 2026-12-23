# 제3자 적대적 독립 검증 보고서 — Study 26 (2026-12-clinical-triage-fairness)

**검증자**: 별도 독립검증 에이전트 (연구의 작성·수정 과정에 전혀 관여하지 않았고, 연구 코드를
공유하지 않음).
**검증일**: 2026-12-23 (KST)
**대상**: `studies/2026-12-clinical-triage-fairness` (Study 26, `S26`; 저자 측 2026-12-23 상태)
**격리 사본**: 저장소 밖 임시 폴더에 통째로 복사한 사본(비공개 패턴 파일 없음)에서만 모든
재실행·재유도·변조 시험을 수행했다. 원본 연구 파일·`RESEARCH_INDEX.json`·`LESSONS_LEARNED.md`·
`platform/`·`docs/`·Git은 읽기만 했으며 수정·커밋·푸시는 하지 않았다. 이 보고서 파일 하나만
새로 쓴다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **7.0 / 10** |
| 판정 | **조건부 보류** — 중대 4건을 고치고 PDF·ZIP을 재빌드한 뒤 공개할 것 |
| 치명 | **0건** |
| 중대 | **4건** (M1 P3(d) 비교정태 부호 오류, M2 P3(b) "if and only if" 반례, M3 p=0.20 문장의 `t*` 매크로 오배선, M4 L=200 "두 집단 모두 모서리" 서술 오류) |
| 경미 | **11건** (m1–m11) |
| 재실행 재현성 | **일치** — `--force` 2회 모두 108개 part 파일이 원본과 바이트 동일, 병합 JSON SHA-256 `6cf34509908768f85744b837a9202b1350a68ede0a23a6cd8fef70302f35301d` |
| 이론 검증 | 2회 동일 SHA-256 `a307b16c3109f0d4aa737d981a7070565c5a1419bb313d3b202fea447d3b5243` (11묶음·3493검사·실패 0·최대잔차 1.556e-07) |
| 수학(구현) | P1–P5 닫힌 해를 연구 코드 없이 재유도해 **108조건·2649개 theory 수치 필드를 전수 대조, 불일치 0** (최대 상대차 2.2e-14) |
| 데이터 조작·날조 | 발견되지 않음 |
| 공개 가능 여부 | **조건부 보류** — 아래 중대 4건(특히 인쇄된 명제 P3(b)·P3(d)와 P1 예시 수치)을 수정하고 `tectonic` 재컴파일·`build_package.py` 재빌드 후 `check_numbers.py`를 다시 통과시켜야 한다. 수정 후에는 공개 가능한 수준 |

한 줄 요약: **재현성·수치·패키지·위생 게이트는 전부 격리 사본에서 그대로 재현됐고(108조건 바이트
동일, 3493검사 0실패, 414매크로·9표·4그림·42서지 정합, ZIP 153파일 바이트 동일, 개인정보 0건),
닫힌 해 구현도 독립 재유도와 2e-14 수준으로 일치한다. 다만 인쇄된 원고에 사실 오류 4건이
남아 있다: 명제 P3(d)의 비교정태 부호 하나(`r12`는 `c_n`에 대해 오히려 내려간다), 명제
P3(b)의 "if and only if"(바깥 도구가 중간 도구를 건너뛰는 반례 존재), p=0.20 예시에서 `t*`로
잘못 배선된 매크로(1.8971이 인쇄됨; 참값 0), L=200 문장의 "두 집단 모두 모서리" 서술.**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **44 passed** (6.7 s) |
| 독립 경로 수치 검증기 (2회) | `python3 src/verify_theory.py` | **PASS**, 11묶음 / 3493검사 / 실패 0 / 최대 잔차 1.556e-07; 2회 기록 SHA-256 동일 `a307b16c…5243`; 기록 필드는 `groups·n_checks·n_fail·worst_residual·verdict`뿐(벽시계 필드 없음) |
| 실험 전수 재실행 (2회) | `python3 src/experiments.py --force --workers 4` (각 7.5 s) | 108개 조건 전부 재생성; **part 파일 108개 모두 원본과 바이트 동일**(차이 0) |
| 병합·출처 | `--merge` 2회 / `--check` | 병합 SHA-256 `6cf34509…301d` (원본과 동일); provenance problems **0**; `code_sha256` `a2ee40ce…fe8` 일치; 시드 108개 고유 |
| 시드 창 비겹침 | 코드 검사 | `SEED_BASE 2026122601`, `SEED_STRIDE 1000`, `N_SEEDS 30`; 기본 창 `1000i..1000i+29` 상호 비겹침. P2 두 번째 스트림 `seed+100000+s`도 전 조건 창과 비겹침(최대 기본 시드 2026229601 < 첫 P2 보조 시드 2026244601) |
| 서지 live | `python3 src/verify_bib.py` | **PASS 42/42** (arXiv 18, DOI 24), 42 cited, uncited 0, errors 0; 재실행 후 `results/bib_verification.json` SHA-256 `b83007af…1fc` 원본과 동일 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 414 = 주장 414, 미해결 0, 값 불일치 0, 미사용 0, PDF 누락 0, 산문 불일치 0, 제어어+숫자 오타 0, 수식 주장 23/23, 재생성 불일치 0, 표 9/9, 그림 4/4, ZIP 바이트 동일 0건, G1–G4 발견 0, PDF 18쪽 |
| LaTeX | `tectonic -X compile main.tex` (Tectonic 0.17.0) | **18쪽**, 경고·Overfull·Underfull·미정의 참조 **0**; 원본 PDF와 크기 동일(642,279 B; 메타데이터 시각만 상이), PDF 텍스트에 `??`·`(?)`·`[?]` 0 |
| 그림 재생성 | `make_figures.py` (check_numbers.regen) | 4개 PNG 모두 재생성 결과와 바이트 동일, `figures/`와 `paper/figures/` 바이트 동일 |
| 패키지 ZIP | 직접 재개방 + `check_zip()` | **153개 엔트리**, 정렬됨, 단일 접두 폴더, `testzip()` None, 원본 폴더 파일과 **전 엔트리 바이트 동일**, 캐시·로그·검증보고서 없음 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (격리 사본, 비공개 패턴 파일 없음) | **AUDIT PASS** — docs 검증 OK, 5a–5e 0건, 개인정보/절대경로 스캔 0건 (text 4664, pdf 94, zip entries 9469) |
| 소유자 전용 패턴 스캔 | 격리 사본 + 비공개 패턴 파일 12종 로드(읽기 전용) | **0건** |

정적 사전 게이트 G1–G4는 원본 검사에서도 0건이며, 격리 사본에서도 동일했다. ZIP은
`independent_verification_report.md`를 설계상 제외하므로 이 보고서를 추가해도 ZIP·바이트
동일성 게이트는 변하지 않는다.

---

## 3. 독립 재유도(P1–P5)와 108조건 전수 대조 (연구 코드 미사용)

방법: `src/theory.py`를 import하지 않고, 원고에 인쇄된 정의에서 직접 구현한 별도 스크립트로
108개 조건의 `theory` 블록을 다시 계산해 전 필드를 대조했다. 경계·모서리 상한은 정의에서 직접
확인했고, 구현 일반성은 무작위 3000개 P3 사다리(브루트포스 포락선 대조, 불일치 0)와
P1/P2/P4/P5 무작위 표본(수치 최적화·이분법 대조)로 스트레스 시험했다.

| 명제 | 직접 재유도한 내용 | 대조 결과 |
|---|---|---|
| P1 | $C(t)=Lp(1-e^{-\beta t})+c(1-p)e^{-t}$, $C'=e^{-t}[Lp\beta e^{(1-\beta)t}-c(1-p)]$, $z=\frac{Lp\beta}{c(1-p)}$, $t^\star=0\,(z\ge1)$ / $-\ln z/(1-\beta)\,(z<1)$; $C(t^\star)=Lp[1-(1-\beta)z^{\beta/(1-\beta)}]$; $t_{\rm cap}=\max\{0,\ln((1-p)/\kappa)\}$, $t_o=\max\{t^\star,t_{\rm cap}\}$, $\kappa_s=(1-p)e^{-t^\star}$; 구속 영역 $\mathrm{NB}=Lp(\kappa/(1-p))^\beta-c\kappa$; $\partial t^\star/\partial\beta=(t^\star-1/\beta)/(1-\beta)$; $z=1$에서 연속 | 22조건 전 필드 일치. $t^\star$·$t_{\rm cap}$·$t_o$·$C(t^\star)$·$C(t_o)$·NB·$\kappa_s$·TPR/FNR/FPR 상한($\le1$, $t=0$ 모서리) 옳음 |
| P2 | $\kappa_V=e^{-\beta\Delta}$; $C_g=C_g(t)$와 $z_g=Lp_g\beta\kappa_g/[c(1-p_g)]$; $G(t)=e^{-\beta t}(1-\kappa_V)$; $P_{\rm eff}=\pi_Mp_M+\pi_Vp_V\kappa_V$, $\bar p=\pi_Mp_M+\pi_Vp_V$, $z_{\rm bar}=L\beta P_{\rm eff}/[c(1-\bar p)]$; $C_{\rm com}(\bar t^\star)=L\bar p-(1-\beta)LP_{\rm eff}z_{\rm bar}^{\beta/(1-\beta)}$; $t_V=\max\{0,t_M-\Delta\}$, 잔여 격차 $\max\{0,e^{-\beta t_M}-e^{-\beta\Delta}\}$; $t_{{\rm be},V}=\max\{0,\ln[c(1-p_V)/(Lp_V\kappa_V)]/(1-\beta)\}$; NB$_V(t)>0\iff t>t_{{\rm be},V}$; $\partial t_V^\star/\partial\beta$ 부호 $=\operatorname{sgn}(t_V^\star+\Delta-1/\beta)$ | 20조건 전 필드 일치. $\Delta C\ge0$ (조건 20개·무작위 5000개 모두 음수 0) |
| P3 | 선형 비용 4개의 하부 포락선; $r_{01},r_{12},r_{23}=\rho_i/L$; 균등 혼합 $C_{\rm pop}=\sum_k[a_k(h_{k+1}-h_k)+\frac{b_k}{2}(h_{k+1}^2-h_k^2)]$; `p3_ladder` 포락선 절차는 무작위 3000개에서 브루트포스 argmin과 100% 일치 | 22조건 전 필드 일치(활성 집합·cuts·점유율·$C_{\rm pop}$ 포함). 단, 명제 문장의 **"if and only if" 주장은 반례가 있어 거짓**(M2) |
| P4 | $H_i=n_ip_iLv_i$, $x_i=\gamma H_i$; KKT $e_i^\star=\max\{0,\frac1\gamma\ln(x_i/\mu)\}$; $\mu=(\prod_{i\in A}x_i)^{1/|A|}e^{-\gamma B/|A|}$ (독립 이분법 해와 일치); $R_{\rm wf}=\sum_{A}\mu/\gamma+\sum_{\bar A}H_i$; 벤치마크 3종; $\partial R_{\rm wf}/\partial B=-\mu$; $L$에 1차 동차; $R_{\rm wf}\le R_{\rm eq},R_{\rm prio},R_{\rm prop}$ | 23조건 전 필드 일치 (최대차 2.2e-14). 무작위 500개 KKT·예산·최적성 위반 0 |
| P5 | $\theta(\alpha)=\min\{1,\alpha/\delta\}$, $J(\alpha)$ 선형구간 [0,δ]·상승구간 [δ,1], $\delta_{\max}=(pL-k)/[(1-p)W]$, $k<pL$; $G(q)=pL-hq-(1-p)We^{-\kappa q}$, $q^\star=\frac1\kappa\ln[\kappa(1-p)W/h]$, $G(q^\star)=pL-(1-p)W(1+\ln y)/y$, $(1+\ln y)/y$가 $y>1$에서 순감소 → $y_2$ 유일, $h_{\rm col}=\kappa(1-p)W/y_2$, 경계 $q^\star=\ln y_2/\kappa$ 유한·연속, $h\to0$에서 $\sim\frac1\kappa\ln(1/h)$ 로그 발산; $\delta_{\max}^b(\rho)$, 과신 승격의 진짜 순편익 $=k(\delta_c/\delta_{\max}-1)<0$ | 21조건 전 필드 일치. 무작위 500개 $q^\star$ 최적성·$h_{\rm col}$ 방정식·경계값 위반 0 |

**전수 대조 집계**: 108조건, 2649개 theory 수치 필드 비교, **불일치 0건**, 최대 상대차
2.2e-14 (`p4_B48`의 $e$; 이분법 반올림). `experiments`·`env_triage`·`env_clinic`의 두 CPU
환경 구현도 정의와 일치(P2의 집단별 임계에서 FPR은 $e^{-t_V}$, P5의 TPR $\min\{1,\alpha/\delta\}$
상한 포함).

---

## 4. 결함 목록

심각도 기준: **치명** = 핵심 결과·재현성 무효화, **중대** = 공개 전 반드시 고쳐야 하는 사실
오류, **경미** = 표현·표기·게이트 보강·위생.

### 중대 (4)

**M1. `paper/main.tex:434–436`, 명제 P3(d)의 비교정태 부호 오류 — $r_{12}$는 $c_n$에 대해 "오른다"가 아니라 "내려간다".**
- 원문: `\emph{(d)} $r_{01}$ falls in $L$ and $s_n$ and rises in $c_n$; $r_{12}$ falls in $L$ and $s_p$ and rises in $c_n$ and $s_n$; $r_{23}$ falls in $L$ and $c_p$ and rises in $s_p$ and $c_d$.`
- 수식: $r_{12}=(c_p-c_n)/[(s_p-s_n)L]$이므로 $\partial r_{12}/\partial c_n=-1/[(s_p-s_n)L]<0$ — **내려간다**. (같은 문장에서 $c_p$에 대한 상승이 빠져 있다: $\partial r_{12}/\partial c_p=+1/[(s_p-s_n)L]>0$.)
- 근거 수치: 저자 측 `src/verify_theory.py`의 `g3_statics`는 정확히 `{"L": -1, "cn": -1, "sn": 1, "cp": 1, "sp": -1}`을 기대해 통과한다(즉 **코드와 원고 문장이 서로 모순**). 표 `paper/tables/tab_p3_ladder.tex`에서도 `base`($c_n=16$) $r_{12}=0.4000$ → `cn24` $r_{12}=0.2667$로 내려간다.
- 왜 게이트가 못 잡았나: 방향 어구는 5개 고정 문구만 pin 테스트가 있고(`test_prose_pins_with_negative_controls`), 이 문장은 pin되어 있지 않다. `check_numbers.py`는 방향 어구를 검사하지 않는다.
- 권고 수정안: `$r_{12}$ falls in $L$, $c_n$ and $s_p$ and rises in $c_p$ and $s_n$;`로 고치고, 이 문장 전체를 음성 대조가 있는 pin 테스트(또는 `verify_theory.py`의 기대 부호 표를 읽어 원고 문장과 대조하는 검사)로 묶는다.

**M2. `paper/main.tex:424–428`(명제 P3(b))과 `:860–862`(부록 증명)의 "if and only if" 주장은 조건이 빠져 거짓이다.**
- 원문: `\emph{(b)} The nurse instrument is on the lower envelope if and only if $c_n/s_n<c_p/s_p$ (equivalently $r_{01}<r_{12}$); the physician instrument if and only if $\rho_2<\rho_3$ (equivalently $r_{12}<r_{23}$); otherwise the middle instrument is skipped.`
- 부록 원문: `the middle instrument is on the envelope iff its crossing with the previous instrument precedes its crossing with the next, i.e. $\rho_1<\rho_2<\rho_3$.`
- 반례(연구 자체의 `theory.p3_ladder`로 확인):
  1. 간호사: $(L,c_n,s_n,c_p,s_p,c_d)=(200,16,0.6,40,0.9,20)$ → $c_n/s_n=26.67<44.44=c_p/s_p$이고 $r_{01}=0.1333<r_{12}=0.4$인데도 `active=[0,3]`, `cuts=[0,0.1,1.0]` — 간호사가 포락선에 없다(간호사–정밀검사 교차 $r_{13}=(c_d-c_n)/[(1-s_n)L]=0.05<r_{01}$이라 정밀 검사가 간호사를 건너뛴다).
  2. 전문의: $(L,c_n,s_n,c_p,s_p,c_d)=(200,60,0.6,50,0.9,52)$ → $\rho_2=-33.33<20=\rho_3$이고 $r_{12}=-0.1667<r_{23}=0.1$인데도 `active=[0,3]`, `cuts=[0,0.26,1.0]` — 전문의가 포락선에 없다(자동통과 교차 $r_{02}=c_p/(s_pL)=0.2778>r_{23}$).
- 범위: 무작위 3만 개 매개변수에서 간호사 조건의 "if" 실패율 약 17%, 전문의 약 11%(임계값이 모두 $[0,1]$ 안인 경우로 한정해도 각각 약 6%·4%). 단, "only if" 방향(포락선에 있으면 ICER 조건 성립)은 반례 0건으로 참이다.
- 영향: 108조건의 수치·표·그림은 `p3_ladder`가 **정확한 포락선 알고리즘**으로 계산돼 전부 옳다(브루트포스 대조 3000건 불일치 0). 오직 인쇄된 명제 문장과 증명 한 줄이 거짓이다. 다만 `theory.py`의 `nurse_active`/`phys_active` 플래그(=`rho1<rho2`, `rho2<rho3`)도 이름과 달리 포락선 포함 여부가 아니라 ICER 순서 지표이므로 함께 정리해야 한다.
- 권고 수정안: 명제를 정확한 조건으로 고치거나 "provided $\rho_1<\rho_2<\rho_3$"(또는 바깥 도구 조건 $c_d>\rho_1$, $c_p/s_p<\rho_3$)을 명시한다. 정확한 식: 간호사 활성 $\iff \max(r_{01},0)<\min(r_{12},r_{13},1)$ (즉 $c_n/s_n<c_p/s_p$, $c_d>\rho_1$, $r_{01}<1$); 전문의 활성 $\iff \max(r_{12},r_{02},0)<\min(r_{23},1)$, $r_{02}=c_p/(s_pL)$. 부록 증명 문장과 플래그 이름·테스트도 같이 고치고, 위 두 반례를 음성 대조로 추가한다.

**M3. `paper/main.tex:278–280`, P1 예시에서 `t^{\star}`에 `t_o` 매크로가 배선되어 인쇄된 값이 틀렸다(컴파일된 PDF에도 그대로).**
- 원문: `at $p=0.20$ we have $z=\ClZedPtwenty>1$ and the corner $t^{\star}=\ClTauPtwenty$ (alert all), which the capacity raises to $t_o=\ClTauPtwenty$ only implicitly through $t_{\rm cap}$: the reported constrained optimum is $t_o=\ClTauPtwenty$.`
- 매크로: `\ClTauPtwenty=1.8971`은 `p1_p020`의 **`t_opt`**(= $t_{\rm cap}=\ln(0.8/0.12)=1.8971$)에 묶여 있다(`build_tables.py`의 `d["TauPtwenty"] = _tv(res,"p1_p020","t_opt")`). PDF 텍스트 실측: "the corner t⋆= 1.8971 (alert all)".
- 참값: $z=2.0833>1$이면 모서리 $t^\star=0$ — 같은 명제 P1(a)와 국문 요약의 "$p=0.20$에서 $z=2.0833>1$이라 모서리 $t^{\star}=0$"은 맞다. 표 `tab_p1_alert.tex`의 `p020` 행도 $t^\star=0.0000$, $t_o=1.8971$이다. 문장은 같은 매크로를 세 번 반복해 의미도 어색하다.
- 왜 게이트가 못 잡았나: 매크로 주장은 스스로 해석(`t_opt`)에 대해 재평가되어 통과하고, PDF 텍스트 검사는 값의 **존재 여부**만 본다(1.8971은 PDF에 다른 곳으로 존재). `test_macro_bound_to_table_row`는 `ClMu`·`ClTauOpt` 두 개만 고정한다.
- 권고 수정안: 문장을 `at $p=0.20$ we have $z=\ClZedPtwenty>1$ and the corner $t^{\star}=0$ (alert all), so the constrained optimum is $t_o=t_{\rm cap}=\ClTauPtwenty$.`로 고치고, 예시 매크로(`ClTauPtwo`, `ClTauPten`, `ClTauPtwenty` 등)를 해당 조건의 JSON 필드(`t_star`/`t_opt`)와 표 행에 묶는 의미 고정 테스트를 추가한다.

**M4. `paper/main.tex:394–395`, P2 예시의 "both groups' corners bind"가 거짓이다.**
- 원문: `at $L=200$ both groups' corners bind, $t_M^{\star}=\ClTMLtwohundred$, $t_V^{\star}=\ClTVLtwohundred$ and $\bar t^{\star}=\ClTBarLtwohundred$.`
- 인쇄값: $t_M^\star=0.0000$, $t_V^\star=1.3762$, $\bar t^\star=0.0993$. $L=200$에서 $z_M=1.0638>1$이라 다수집단만 모서리이고, $z_V=0.5025<1$이라 $t_V^\star=1.3762$는 **내부해**, $z_{\rm bar}=0.9516$이라 $\bar t^\star=0.0993$도 내부해다. 바로 옆에 인쇄된 두 수가 문장과 모순된다. 국문 요약("모서리 $t_M^{\star}=0$, $t_V^{\star}=1.3762$")은 맞다.
- 권고 수정안: `at $L=200$ the majority corner binds ($t_M^{\star}=\ClTMLtwohundred$) while $t_V^{\star}=\ClTVLtwohundred$ and $\bar t^{\star}=\ClTBarLtwohundred$ are interior.` 등으로 고친다.

### 경미 (11)

**m1. `paper/main.tex:66–67`(초록): "collapse boundary is $h_{\rm col}=\ClHCol$ (continuous, with $q^{\star}=\ClQStar$ finite there)" — 경계에서의 $q^\star$는 2.9257인데 초록은 기준값 $q^\star=3.1676$을 "there"에 붙여 인쇄한다.**
- $q^\star(h_{\rm col})=\ln(y_2)/\kappa=\ln(18.647)=2.9257$(= `ln(y2)`; 본문 `:886`의 식과 일치). 기준값 $h=1$의 $q^\star=3.1676$과 다른 값이다. 본문 `:886`은 수치 없이 "유한(연속)"만 말해 옳다.
- 수정안: 경계값 매크로(`q*(h_col)=2.9257`)를 추가해 쓰거나 초록의 숫자를 뺀다.

**m2. `README.md:67`, `README.ko.md:57`, `manuscript_kr.md:47–48`, `knowledge/RESEARCH_INDEX.json`(S26 key_numbers)의 "C(t*)=3.9035 (saving/절감 1.0570)"은 라벨 오류.**
- $Lp-C(t^\star)=5-3.9035=1.0965$(`ClNBUncon`, 표 `kappa025` 행의 NB)이고, 1.0570은 구속 해 $t_o$에서의 `NB` $=5-3.9430$이다. 논문 본문은 `saving $Lp-C(t^{\star})=\ClNBUncon$`(1.0965)으로 맞다.
- 수정안: "saving 1.0965"로 고치거나 "(constrained NB 1.0570)"으로 분리 표기.

**m3. `paper/main.tex:362–363`: `$t_M^{\star}-\Delta=\ClTEqV$` — 날 차이 $1.2625-1.5=-0.2375$인데 $\max\{0,\cdot\}=0.0000$을 등식으로 인쇄.** (국문 `manuscript_kr.md:82` "바닥 $t_M^{\star}-\Delta=0$ 걸림", `RESEARCH_INDEX` "t_M*-Delta=0 floor binds"도 같은 혼동.) 수정안: `$t_V=\max\{0,t_M^{\star}-\Delta\}=\ClTEqV$`로 표기.

**m4. "minimum separation for effective review"라는 용어(`README.md`, `manuscript_kr.md:30`, `main.tex` P5 서술)가 부호 방향과 어긋난다.** $\delta$는 "작은 값이 더 좋은 분리"인데 유효 조건은 $\delta<\delta_{\max}$이므로 $\delta_{\max}$는 **허용 가능한 최대 퍼짐**이다. 수정안: "최대 허용 퍼짐(분리도 하한 $\delta<\delta_{\max}$)"으로 표현.

**m5. 표현·문장 잔재 몇 곳.** ① `main.tex` P5 말미 "a loss of $\ClOverconfBenefit$ against no review"는 "a loss of −1.375"로 인쇄된다(손실 1.375로 써야). ② P4 예시 `:576` "and residual $\ClResidual$ is not assumed:"가 문장 조각으로 남아 있다(`residual`이 가정값이 아니라는 뜻이면 문장을 완성). ③ 초록 `:45`의 `$\tau_o$`는 본문의 $t_o$와 표기 불일치. ④ `manuscript_kr.md:137` "3번째 등급(색인 3)" — 1-기반 등급 3은 0-기반 색인 2(`leader=2`)다.

**m6. 표 `tab_p5_rereview.tex`의 "eff." 열은 내생 조건(`h05`,`h12`,`h13`,`gam05`,`gam20`)에서 고정 $\delta$ 기준 유효성(`effective_true`)을 보여준다.** 붕괴 행(`h13`: $G^\star=-0.0768$, cost 5.0; `gam05`: cost 5.0)도 `Y`로 표시되어, "eff."만 읽으면 붕괴가 유효로 오해될 수 있다. 캡션("whether review is effective at $\delta$")은 문자상 맞지만, 내생 행의 실제 정책 생존(`survives`)을 별도 열로 두거나 캡션에 명시하는 편이 안전하다.

**m7. `theory.py`의 `nurse_active`/`phys_active` 플래그와 `verify_theory.py`의 해당 검사는 순환적이다.** 플래그는 `rho1<rho2`, `rho2<rho3`로 정의되고 검사는 같은 ICER 조건과 비교하므로, 명제 P3(b)의 "포락선 포함 여부"를 검증하지 않는다(실제 포락선은 `active` 목록으로 브루트포스 대조되어 옳음 — M2 참조). 플래그를 포락선 포함 여부로 계산하거나 이름을 `icer_order_nurse` 등으로 바꿀 것.

**m8. `verify_theory.py`의 3493검사 가운데 몇 개는 정의상 항등식이라 독립 증거력이 없다.** 예: "P1 t_opt = max(t*, t_cap)"(`p1_t_opt`가 문자 그대로 그 max), "P1 NB = Lp − C(t_opt)"(`p1_nb`가 `L*p − p1_cost_opt`), "P2 sep cost = weighted group optima"(`p2_sep_cost_star` 정의), "P3 r01·L=rho1"·"order_valid". 상수 `True`형 공허 검사(AST)는 0건이고, 대부분의 하중 검사는 수치 최적화·이분법·구적·유한차분·mpmath로 독립적이므로 치명적이지 않다. 다만 3493이라는 수를 "독립 경로 검사"로 요약할 때는 정의상 항등식 수를 빼고 세는 편이 정직하다.

**m9. `tests/test_clinical_triage.py`의 `test_seed_windows_disjoint`는 기준 창 `(seed, seed+29)`만 검사하고 P2 보조 스트림 `seed+100000+s`를 포함하지 않는다.** 실제로는 겹침이 없음을 본 감사에서 확인했다(섹션 2). 테스트에 보조 스트림을 포함할 것을 권고.

**m10. `src/verify_bib.py:171`이 `"checked": "2026-12-23"`을 하드코딩한다.** 오늘 날짜와 맞아 문제는 없지만 다른 날 재실행해도 같은 날짜가 기록되어 **오래된 기록처럼 보일 수 있다**(레코드 재현성에는 유리). 생성 시각을 기록하지 않기로 한 규칙과 맞추려면 날짜 필드를 빼거나 릴리스 날짜로 명시적으로 관리할 것.

**m11. 변조 시험에서 드러난 게이트 결손(상세는 5절).** 저자 일관성 있는 후속 작업(표 재생성·서지 해시 갱신·ZIP 재빌드)을 마친 상태에서 10개 의미 변조 중 7개가 미탐지됐다: ① pin되지 않은 방향 어구(`P1(d)`), ② 수식 모드 산문 숫자를 다른 매크로 값으로 바꾸기(`φ=1.10→0.4386`), ③ 매크로 배선 변경(`ClTauStar→TauOpt`), ④ 파생 지표 분모 바꾸기(`RedEq`를 `/H_tot`로), ⑤ 국문 요약 본문 숫자, ⑥ README 핵심 수치, ⑦ pin되지 않은 부등호(`φ<NB→φ>NB`). **이 결손은 가상이 아니라 M1·M3라는 실제 오류가 바로 그 층을 통과했다는 사실로 확인된다.** 보강안: (a) 원고의 모든 방향 어구·부등호를 조건부 pin 표로 고정(문장별 음성 대조), (b) 수식 모드 숫자까지 포함해 각 숫자가 *어느* 매크로/조건 필드에서 왔는지 명시하는 주석·표 기반 검사, (c) 모든 기준값 매크로를 표 행·JSON 필드에 묶는 전수 바인딩 테스트, (d) 국문 요약·README 핵심 수치 표를 `check_numbers.py` 대상에 추가.

---

## 5. 적대적 변조 시험 (Mutation Testing)

격리 사본에서 33종의 변조를 적용해 `pytest`, `check_numbers.py --skip-bib-live --json`,
`verify_theory.py`, `experiments.py --check`로 탐지 여부를 측정했다. **원시(raw) 모드**(변이만
적용, 후속 재빌드 없음) 30종과 **정합(reconciled) 모드**(저자가 흔히 하는 후속 작업까지 수행:
`build_tables.py` 재실행, `bib_verification.json` 입력 해시 갱신, `build_package.py` 재빌드) 10종.

### 5.1 원시 변조 30종 — 탐지 30/30 (100%)

| # | 변조 | 탐지 게이트 |
|---|---|---|
| 1 | `theory.p1_z` 분모 $(1-p)\to(1+p)$ | pytest, verify_theory, experiments --check, check_numbers(재생성·ZIP·PDF·수식·provenance) |
| 2 | `p1_t_cap` 로그 $(1-p)\to(1+p)$ | 동일 |
| 3 | `p2_kappa_V` 지수 $-\beta\Delta\to+\beta\Delta$ | 동일 |
| 4 | `p3` $\rho_2$ 분모 $(s_p-s_n)\to(s_p+s_n)$ | 동일 |
| 5 | `p4_mu` 닫힌 해 $\ln\mu$ 부호 | pytest, verify_theory, experiments, check_numbers(재생성·ZIP·미해결·수식·provenance) |
| 6 | `p5_delta_max` 분자 $pL-k\to pL+k$ | 동일 |
| 7 | `p5_tpr` $\min(1,\alpha/\delta)\to\min(1,\alpha\delta)$ | pytest, verify_theory, experiments, check_numbers(ZIP·수식·provenance) |
| 8 | `verify_theory` 검사 조건에 `or True` | pytest, check_numbers(G1) |
| 9 | `main.tex` pin된 부등호 $r_{01}<r_{12}\to>$ | pytest(pin), check_numbers(ZIP·서지 해시) |
| 10 | `main.tex` P1(d) 방향 어구 반전 | pytest, check_numbers(ZIP·서지 해시) — 모두 범용 검사 |
| 11 | `main.tex` `φ=1.10→0.4386`(다른 매크로 값) | pytest, check_numbers(ZIP·서지 해시) — 산문 숫자 검사 아님 |
| 12 | `main.tex` 표시 수식 $1-\beta\to1+\beta$ | pytest(수식 주장), check_numbers(수식·ZIP·서지) |
| 13 | `build_tables` 매크로 배선 `ClTauStar→TauOpt` | pytest(ZIP), check_numbers(재생성·ZIP) |
| 14 | `build_tables` 파생 `RedEq` 분모 `/R_eq→/H_tot` | 같은 방식 |
| 15 | 병합 JSON `p1_base.t_opt→2.5` | pytest, check_numbers(재생성·ZIP·PDF) |
| 16 | part 파일 `meas` 값 변조 | pytest, experiments --check, check_numbers(provenance·ZIP) |
| 17 | `figures/fig1…png` 1바이트 추가 | pytest, check_numbers(G3) |
| 18 | 두 그림 사본을 똑같이 변조 | pytest(ZIP), check_numbers(재생성) |
| 19 | 국문 요약 상단 상태 지표 44→45 | pytest, check_numbers(G2) |
| 20 | 국문 요약 상단 상태 SHA 마지막 자리 변조 | pytest, check_numbers(G2) |
| 21 | README에 전화번호 형식 삽입 | pytest, check_numbers(G4) |
| 22 | README에 절대 경로 삽입 | pytest, check_numbers(G4) |
| 23 | 테스트 `assert len(conds)==108`→`assert True` | pytest, check_numbers(G1) |
| 24 | `experiments.SEED_STRIDE 1000→10` | pytest(시드 창), check_numbers(ZIP) |
| 25 | `refs.bib` 첫 제목 변조 | pytest, check_numbers(서지 해시·ZIP) |
| 26 | 생성 표 셀 변조 | pytest, check_numbers(재생성·ZIP) |
| 27 | `formula_claims` 리터럴 $(1-p)\to(1+p)$ | pytest(수식 주장), check_numbers(수식) |
| 28 | `main.tex` pin된 산문 "falls…rises"→"rises" | pytest(pin) |
| 29 | `theory_verification.json` `n_checks→1` | pytest, check_numbers(재생성·ZIP·PDF) |
| 30 | `theory.Params.p1 0.05→0.06` | pytest, verify_theory, experiments, check_numbers(재생성·ZIP·PDF·provenance) |

참고: 주석 한 줄 추가는 AST 정규화 해시를 바꾸지 않아 `experiments --check` 0을 유지함을 별도로
확인했다(의도된 동작).

### 5.2 정합(reconciled) 변조 10종 — 탐지 3/10, **미탐지 7건**

| # | 변조 | 결과 | 비고 |
|---|---|---|---|
| 9r | pin된 부등호 $r_{01}<r_{12}\to>$ | 탐지(pytest) | |
| 12r | 표시 수식 $1-\beta\to1+\beta$ | 탐지(pytest + 수식 주장) | |
| 28r | pin된 산문 "falls…rises" | 탐지(pytest) | |
| 10r | **P1(d) 방향 어구 반전** | **미탐지** | 44 passed, check_numbers PASS, verify_theory PASS |
| 11r | **`φ=1.10→0.4386`(다른 매크로 값)** | **미탐지** | 수식 모드 숫자는 `prose_numbers`가 검사하지 않고, 값 집합 소속 검사도 통과 |
| 13r | **매크로 배선 `ClTauStar→TauOpt`** | **미탐지** | 새 값 2.0690이 PDF 다른 곳에 존재해 PDF 검사 통과, 표 행과 묶는 테스트 없음 |
| 14r | **`RedEq` 분모 `/R_eq→/H_tot`** | **미탐지** | 새 값 0.0594가 PDF에 존재(`GainEqBase`), 테스트는 JSON만 봄 |
| 31r | **국문 요약 본문 7.56%→9.99%** | **미탐지** | G2는 상단 상태 블록만 검사 |
| 32r | **README 핵심 수치 1.5152→2.5152** | **미탐지** | README 수치 검사 없음 |
| 33r | **pin 없는 부등호 $\phi<\mathrm{NB}\to\phi>\mathrm{NB}$** | **미탐지** | |

해석: 원시 탐지율은 100%지만 상당 부분은 "ZIP/서지 해시가 안 맞는다"는 범용 신호다. 저자가
정상적으로 표·서지·ZIP을 다시 맞춘 뒤에는 **의미 검사층의 탐지율이 30%**이고, M1·M3 같은
실제 오류가 바로 이 미탐지 층에 속한다.

---

## 6. 산문·국문·표·그림 정합성 점검 내역

- **수치 교차 검증(통과)**: 초록·본문·국문 요약·README의 거의 모든 예시 수치를 `results/triage_results.json`과
  표에서 독립 재계산해 대조했다. P1(22조건 예시·혼합·κ/β/φ 예시), P2(잡음·유병률·비중·혼합),
  P3(L·c_n·s_n·c_p·s_p·c_d·혼합 예시, 경계 c_p=24/46), P4(H·x·μ·e·R_wf·벤치마크 3종·분모가 다른
  두 상대 지표 7.56% vs 0.0594·`ratio_leader_last=1.5152`가 지도 색인 2(클래스 3)의 $x_2/x_5$에서
  계산됨·B=470 12.43%·등급 5 진입 41.55·v=1의 $e_5=0.00$·비율 3.788), P5(δmax·q\*·G\*·h_col·
  y2·과신 경계 0.0615/0.125·과신 승격 비용 6.375·편익 −1.375) 모두 일치했다. 불일치는 M1–M4와
  m1–m3뿐.
- **분모 기준(P4)**: $(R_{\rm eq}-R_{\rm wf})/R_{\rm eq}=129.29/1710.92=0.0756$,
  $(R_{\rm eq}-R_{\rm wf})/H_{\rm tot}=129.29/2175=0.0594$로 두 기저가 명명되어 있고 서로 다름을
  테스트가 확인한다. `ratio_leader_last`도 지도 색인에서 계산되며 고정 위치 비율(첫/끝=0.303)과
  구별된다.
- **P2 참여 붕괴 구간**: $\bar t^\star<t_{{\rm be},V}$에서 NB$_V<0$ (Δ=2: 1.5329<1.8762→−0.1921;
  Δ=2.5: 1.5705<2.3762→−0.3889; π_V=0.1: 1.3710<1.3762→−0.0038; β=0.7: →−0.5645; p_M=0.10: →−1.2581)
  모두 재계산 일치. 기준값은 1.4856>1.3762로 참여.
- **P5 연속/발산**: 경계 $q^\star=\ln(y_2)/\kappa=2.9257$ 유한, $h_{\rm col}(1-10^{-9})$ 극한에서
  연속, $h=10^{-6}$ 대 $10^{-3}$의 $q^\star$ 차이가 $\ln(1000)/\kappa$와 일치(로그 발산). 본문 서술
  옳음(초록의 m1 숫자만 예외).
- **그림 4장 육안 검사**: `fig1_fatigue`(a) 곡선 4개·원 4개($p=0.10$ 원은 교차점 근처에서 선에
  부분 가림, 판독 가능)·$t_{\rm cap}$ 점선·범례 여백, (b) 45°선과 22점. `fig2_equity`(a) FNR 두
  곡선·$t_M^\star,\bar t^\star,t_V^\star$ 표기·범례, (b) 40점. `fig3_ladder`(a) 네 직선·$r_{01},r_{12},r_{23}$
  라벨 모두 축 안, 잘림·겹침 없음, (b) 22점. `fig4_review`(a) 물 채우기 곡선·$\mu$·등급 1–5 라벨
  (class 4/5 원이 가깝지만 라벨 비겹침), (b) 순편익 직선·음영 띠·$\delta_{\max}^b,\delta_{\max}$.
  네 그림 모두 캡션·축 이름·단위가 본문과 일치하고 잘린 라벨은 없다. (미세: fig4(a) 범례의
  "class $e_i^\star$ (closed form)" 문구는 다듬을 수 있음.)
- **표 9개**: 열 수·행 길이·캡션·라벨 모두 본문 `\input`과 일치, `tab_verify`의 묶음별 검사 수
  합 3493·최대 잔차 1.56e-07이 기록 JSON과 일치, `tab_sim_summary`의 최대 편차(P1 0.02686, P2
  0.01518, P3 0.02373, P4 8.75921, P5 0.01015)가 재계산과 일치.

---

## 7. 남은 한계와 검증 불가 항목

- 본 감사는 **격리 사본 + CPU 코드/문서 검증**이다. 실제 임상 데이터, 환자 대상 실험, LLM 에이전트
  실험, 사람 동료심사는 수행·검증하지 못했다(원고도 미수행으로 표기하고 있음 — 정직한 상태 표기).
- 모형 가정(전력 ROC, 단일 잡음 이동, 선형 비용 사다리, 지수 잔여 피해, 상한 선형 ROC)의 타당성은
  수학·구현 문제가 아니므로 이 감사의 범위 밖이다. 두 CPU 환경의 일치는 구현 검증일 뿐 가정의
  독립 증거가 아니라는 원고의 한계 서술에 동의한다.
- 서지는 live 대조(arXiv/Crossref 제목·전 저자·연도, 42/42)로 확인했으나, 개별 인용의 **문맥 적합성**
  (인용한 주장을 그 논문이 실제로 뒷받침하는지)은 원문 전체를 읽는 수준까지 감사하지 않았다.
- 소유자 전용 개인정보 패턴 스캔은 비공개 패턴 파일을 읽기 전용으로 로드해 0건을 확인했으나,
  이름·연락처의 새로운 변형(예: 초성·분리 표기)은 패턴에 없으면 잡히지 않는다.
- 변조 시험은 정의한 33종에 대한 측정이며 모든 가능한 변조를 망라하지는 않는다. 특히 실험 코드의
  난수 스트림 미세 변경(같은 통계량을 내지만 다른 시드 소비)이나 수치적 허용오차 조작은 별도로
  시험하지 않았다.
- 감사 중 원본 폴더의 파일 170개를 SHA-256으로 다시 대조해 **변경 0건**을 확인했다. 이 보고서
  파일 하나만 새로 추가됐다.

---

## 8. 공개 전 조치 권고(우선순위)

1. (M1) P3(d) 문장의 $r_{12}$ 부호를 고치고 $c_p$ 항을 넣는다: "$r_{12}$ falls in $L$, $c_n$ and
   $s_p$ and rises in $c_p$ and $s_n$".
2. (M2) P3(b)와 부록 증명에 바깥 도구 조건($c_d>\rho_1$; $c_p/s_p<\rho_3$)을 명시하거나 정확한
   $\max/\min$ 조건식으로 바꾸고, 두 반례를 회귀 테스트에 넣는다. `nurse_active`/`phys_active`
   플래그 정의·이름도 정리.
3. (M3) p=0.20 문장을 "$t^\star=0$, $t_o=t_{\rm cap}=\ClTauPtwenty$"로 고치고, 예시 매크로를 JSON
   필드·표 행에 묶는 의미 고정 테스트를 추가.
4. (M4) L=200 문장을 "다수집단만 모서리, 취약·통합은 내부해"로 고친다.
5. (m1–m5) 초록 $q^\star$ 경계값, README/국문/INDEX의 "saving 1.0570" 라벨, $t_M^\star-\Delta$
   표기, "minimum separation" 용어, 문장 잔재를 다듬는다.
6. (m11) 방향 어구·부등호·수식 숫자·매크로 배선·국문/README 수치를 묶는 의미 검사층을 보강한다.
7. 수정 후 `tectonic` 재컴파일 → `build_tables.py`/`make_figures.py` → `verify_bib.py` →
   `build_package.py` → `check_numbers.py --json`(PASS 0) → `platform/audit_repo.py`(AUDIT PASS)를
   다시 실행하고, 가능하면 수정본을 별도 독립 에이전트가 재감사한다.

---

## Round 2 독립 재감사 (2026-12-23)

**대상**: Study 26 (`S26`, `studies/2026-12-clinical-triage-fairness/`) 수정본 — Round 1 결함 M1–M4·m1–m11 수정 후(`audit_response.md`, 2026-12-23).
**검증 주체**: 작성·수정 과정에 전혀 관여하지 않은 별도 독립검증 에이전트(규칙 5). Round 1 검증 실행과도 별개의 실행이다.
**검증 방식**: 저장소 밖 격리 사본 두 곳(① `TH-Lab` 전체 복사본, ② 최소 미러 `studies/2026-12-clinical-triage-fairness` + `knowledge/RESEARCH_INDEX.json` + `platform/`; 둘 다 비공개 패턴 파일 없음)에서 전 게이트를 재실행하고, 연구 코드를 import하지 않은 독립 재유도와 적대적 변조 시험을 수행했다. 원본은 이 보고서 하단 append 1건 외 무수정(검증 전후 이 보고서를 제외한 원본 연구 폴더 159개 파일 SHA-256 전건 일치; `independent_verification_report.md`만 변경). 커밋·푸시 없음.

### R2-0. 종합 판정

| 항목 | Round 2 값 | Round 1 대비 |
|---|---|---|
| 종합 점수 | **9.0 / 10** | 7.0 → **+2.0** |
| 판정 | **공개 가능** (경미 잔여·신규 항목은 다음 개정에서 권장 수정) | 조건부 보류 → 공개 가능 |
| 등급별 결함 | **치명 0 · 중대 0 · 기존 미해소 1(경미: m11 잔여 = R2-N1) · 신규 경미 2(R2-N2·R2-N3)** | 치명 0 · 중대 4 · 경미 11 → 중대 전건 해소 |
| 전 게이트 (격리 재실행) | 전건 PASS — pytest **58 passed**, verify_theory **3740검사(424 항등식 + 3316 독립) 0실패** 2회 SHA 동일, experiments `--force` 2회·병합 SHA 동일·`--check` provenance 0, verify_bib **live 42/42**, check_numbers **PASS 0 mismatches**(419 매크로, G1–G4 0, 의미 pin 0), Tectonic **18쪽 무경고**, ZIP **156파일 바이트 동일**, audit_repo `--skip-tests` **AUDIT PASS**(개인정보 0건) | — |
| 독립 재유도 (연구 코드 미사용) | 108조건 theory **2,737필드(스칼라 비교 3,308개) 불일치 0**, 최대 상대차 9.8e-14; P3 정확 조건 동치 22/22 | Round 1 2,649필드 불일치 0 → P3 신규 필드 포함 전 필드 재확인 |
| 정합 변조 재시험 (Round 1 미탐지 7종) | **6 / 7 탐지** (10r P1(d) 방향 어구만 미탐지) | 0/7 → 6/7 |
| 신규 변조 탐침 (14종) | 7종 탐지 · 7종 미탐지(동일 계열: 미고정 방향·부등호 어구, 초록 상태 문구, 문서 값-풀 치환, derived pin 자기참조) | — |

판정 사유: Round 1의 중대 4건(M1–M4)은 모두 실질적으로 해소됐다. P3(d)는 문장 자체가 옳게 고쳐지고 부호 파싱 대조로 고정됐으며, P3(b)는 'ICER 순서만으로는 충분하지 않다'는 정확한 max–min 조건으로 재식화돼 반례 2건·바깥 경계 양쪽·무작위 2000개 사다리에서 독립 경로와 일치한다. p=0.20 예시는 `t*=0`, `t_o=t_cap=1.8971`로, L=200 예시는 "다수집단만 모서리, 취약·통합은 내부해"로 정정됐다. m1–m10도 전건 확인됐다(문서·표·매크로·코드·JSON 동기화 포함). m11의 의미 pin 층은 Round 1에서 미탐지였던 7개 층 가운데 6개를 차단한다. 남은 결함은 경미 3건(R2-N1~N3; 기존 미해소 1건 R2-N1에는 m11 잔여와 수정 기록 메뉴얼 과대서술이 함께 묶여 있고, R2-N2·R2-N3은 신규)으로, 어느 것도 원고·결과의 사실 오류나 재현성 문제가 아니라 자동 탐지층의 범위·문서 문구 문제다. 그래서 공개를 막지 않는다.

### R2-1. Round 1 결함 15건 해소 확인

| 항목 | 판정 | Round 2 확인 근거 |
|---|---|---|
| **M1** | **해소** | `paper/main.tex` 444–446행 P3(d): "$r_{12}$ falls in $L$, $c_n$ and $s_p$ and rises in $c_p$ and $s_n$". 부록 P3 증명에 같은 `r12` 부호 문장 추가, `manuscript_kr.md` P3 항목에 비교정태 3줄 추가. 독립 재계산: $r_{12}=(c_p-c_n)/[(s_p-s_n)L]$에서 $\partial r_{12}/\partial c_n=-1/[(s_p-s_n)L]<0$, $\partial r_{12}/\partial c_p=+1/[(s_p-s_n)L]>0$, $\partial r_{12}/\partial s_p<0$, $\partial r_{12}/\partial s_n>0$, $\partial r_{12}/\partial L<0$; 기준점 중심 유한차분 부호 일치. `test_p3d_printed_signs_match_finite_differences` 통과, 변조 N11(방향 어구 맞바꿈) 탐지. |
| **M2** | **해소** | `main.tex` 430–441행 P3(b)가 정확 조건 $\max\{r_{01},0\}<\min\{r_{12},r_{13},1\}$(간호사, $r_{13}=(c_d-c_n)/[(1-s_n)L]$; 동치 $c_n/s_n<c_p/s_p$, $c_d>\rho_1$, $r_{01}<1$)과 $\max\{r_{12},r_{02},0\}<\min\{r_{23},1\}$(전문의, $r_{02}=c_p/(s_pL)$; 동치 $\rho_2<\rho_3$, $c_p/s_p<c_d$, $\max\{r_{12},r_{02}\}<1$)로 재식화되고 "ICER 순서만으로는 충분하지 않다"를 명시. 부록 증명을 승리 구간 $(\max_{j<i}r_{ji},\min_{j>i}r_{ij})\cap(0,1)$에서 재작성, 초록·토론·국문 요약 동기화. 독립 확인(연구 코드 미사용, 구간 교집합 직접 구현): 반례 2건 모두 `active=[0,3]` — (200,16,0.6,40,0.9,20)은 $r_{13}=0.05<r_{01}=0.1333$, (200,60,0.6,50,0.9,52)는 $r_{02}=0.2778>r_{23}=0.1$; 경계 $c_d=\rho_1$·$c_d=c_p/s_p$에서 $\varepsilon=10^{-6},10^{-4},10^{-2}$ 양쪽 모두 위에서 활성([0,1,3]/[0,2,3]), 아래에서 건너뜀([0,3]); 22개 P3 조건 전건에서 max–min 조건 ≡ 축약 동치 조건 ≡ 포락선 포함; 옛 `nurse_active`/`phys_active` 필드 소멸, `icer_order_*`와 `*_on_envelope` 분리 확인. `verify_theory.g3_ladder_routes`가 결정론적 무작위 2000개 사다리에서 정확 조건=hull=구간 경로 3자 일치를 검사(실행 PASS). |
| **M3** | **해소** | `main.tex` 281–284행: "at $p=0.20$ we have $z=\ClZedPtwenty>1$ and the corner $t^{\star}=0$ (alert all), so the capacity threshold $t_{\rm cap}$ fixes the constrained optimum, $t_o=t_{\rm cap}=\ClTauPtwenty$." 인쇄값 $z=2.0833$, 모서리 $t^\star=0$, $t_o=t_{\rm cap}=1.8971$; JSON `p1_p020`(`t_star=0`, `t_opt=1.8971`)·표 `p020` 행과 일치, 독립 재계산 일치. `test_p1_p020_corner_sentence_and_example_bindings`, `ClTauPtwenty`↔`p1_p020.t_opt` 매크로 배선 pin, 옛 문구 부재 음성 대조. |
| **M4** | **해소** | `main.tex` 399–402행: "at $L=200$ only the majority corner binds ($t_M^{\star}=\ClTMLtwohundred$), while the vulnerable group and the pooled optimum are interior ($t_V^{\star}=\ClTVLtwohundred$ and $\bar t^{\star}=\ClTBarLtwohundred$)." 독립 재계산: $z_M=1.0638>1$, $z_V=0.5025<1$, $z_{\rm bar}=0.9516<1$, $t_M=0$, $t_V=1.3762$, $\bar t=0.0993$. 국문·README·INDEX 동기화, `test_p2_L200_corner_sentence_matches_results`, "both groups' corners bind" 부재 pin. |
| **m1** | **해소** | 새 매크로 `ClQStarCol=2.9257`($=\ln y_2/\kappa=\ln(18.6470)/1$; 독립 계산 2.925685, 경계에서 $G(q^\star)\approx 0$ 확인)로 초록 68행 "with $q^{\star}=\ClQStarCol$ finite there", 기준값 $q^\star=3.1676$과 분리. README·README.ko·국문 2.9257 명기, `derived:QStarCol` pin. |
| **m2** | **해소** | README.md·README.ko.md·manuscript_kr.md·RESEARCH_INDEX `S26` key_numbers 모두 "saving $Lp-C(t^\star)=1.0965$"와 구속 해 NB $1.0570$을 분리 표기(독립 계산 $5-3.9035=1.0965$, $5-3.9430=1.0570$). `check_documents` 필수 토큰 1.0965 및 "saving 1.0570"·"절감 1.0570" 부재 테스트(음성 대조: 1.0965→1.0570 실패). |
| **m3** | **해소** | 새 매크로 `ClTMDiffDelta=-0.2375`($1.2625-1.5$), `main.tex` 367–369행 "$t_M^{\star}-\Delta=\ClTMDiffDelta$, which is negative, so the floor $t_V=\max\{0,t_M^{\star}-\Delta\}=\ClTEqV$ binds". 국문·README·INDEX 동기화, 문서 수치 필수 토큰 `-0.2375`. |
| **m4** | **해소(부분)** | `main.tex` 128행 "the largest admissible evidence spread $\delta_{\max}(k)$", P5 문단·README·README.ko·국문 요약을 "최대 허용 퍼짐($\delta<\delta_{\max}$)"으로 정정, 옛 표현 검색 0건. 단 `src/theory.py` docstring 두 곳(147–148행, 751행)에 "minimum separation"이 남음 → **R2-N2**. |
| **m5** | **해소** | ① `ClOverconfLoss=1.3750` 신설, 685행 "a loss of $\ClOverconfLoss$ against no review"(PDF에 1.3750 2회). ② P4 예시 문장 조각 삭제. ③ 초록 `\tau_o` 소멸($t_o$로 통일). ④ 국문 "3번째 등급(색인 2, 최대 내원량 등급이 아님)" — `leader=2`(0-기반), 매크로 `ClLeader=3`(1-기반)과 일치. |
| **m6** | **해소** | `tab_p5_rereview.tex`에 `eff.` 옆 `surv.` 열 추가, 캡션에 두 열의 의미와 붕괴 행 예시 명시. `h13`·`gam05` 행 `Y & N` 및 cost 5.0000, `base` `Y & Y`. `test_p5_table_survives_column_marks_collapsed_rows`가 21개 P5 조건 전건을 JSON `effective_true`/`survives`와 대조. |
| **m7** | **해소** | `theory.py`·결과 JSON에서 `nurse_active`/`phys_active` 제거, `icer_order_nurse/phys`(ICER 순서)와 `nurse_on_envelope`/`phys_on_envelope`(포락선 포함) 분리. `verify_theory`가 독립 경로(정확 조건·구간 경로·brute force)와 대조, 테스트가 옛 필드 부재 확인. |
| **m8** | **해소** | `Group.identity()`로 정의상 항등식 별도 집계: `n_checks=3740`, `n_identities=424`, `n_independent=3316`(그룹별 합 일치, 직접 재검산). 원고 5절 문장·매크로 `ClVerifIdentities=424`·`ClVerifIndependent=3316`·`ClVerifChecks=3740`, README·국문·INDEX 동기화. `test_verification_record_counts_identities_separately` 통과. |
| **m9** | **해소** | `test_seed_windows_include_p2_auxiliary_stream`: P2 20개 조건의 보조 창 $seed+100000+s$가 기본 창 108개·서로와 겹치지 않고 $\max$ 기본(2026229601) $<$ $\min$ 보조(2026244601)임을 검사(통과). |
| **m10** | **해소** | `verify_bib.py`에서 `checked` 날짜 필드 제거(기록 키: verdict·n_*·cited_keys·inputs의 두 SHA-256뿐). live 재실행 PASS 42/42(arXiv 18, DOI 24), 42 cited, uncited 0, 기록 SHA-256 `fde666ef…33d3`가 원본 기록과 동일. `test_bibliography_record_has_no_checked_date` 통과. |
| **m11** | **부분 해소** | 새 의미 pin 층이 Round 1 미탐지 7종 중 6종을 차단(아래 R2-4): 11r 수식 리터럴, 13r 매크로 배선, 14r 파생 분모, 31r 국문 수치, 32r README 수치, 33r 부등호. **10r P1(d) 방향 어구 반전은 여전히 미탐지**이며, 같은 계열의 P2(e)·P5(d) 방향 어구, P3(b) 동치 괄호 부등호, 초록 ICER 순서 어구, 초록 상태 문구도 pin 밖이다. `audit_response.md` m11 행과 `AUDIT_CHECKLIST.md` 67행의 "모든 방향 어구·부등호를 pin"·"P1(d)·P2(e)·P5(d) 문장 pin" 서술은 실제 테스트와 다르다 → **R2-N1**. |

### R2-2. 전 게이트 격리 사본 실측 결과

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위·회귀 테스트 | `python3 -m pytest -q tests` | **58 passed** (52 연구 + 4 코드 해시 + 2 스켈레톤, 10.8 s) |
| 이론 검증기 (2회) | `python3 src/verify_theory.py` | **PASS** — 11묶음, **3740검사 = 424 정의상 항등식 + 3316 독립 경로**, 실패 0, 최대 잔차 1.556e-07; 2회 `results/theory_verification.json` SHA-256 **`0371f865ba0f773b5650dabc7ff8d167542b4f7d81aa8167bf53c0e7baeada49`** 동일(벽시계 필드 없음) |
| 실험 전수 재실행 (2회) | `python3 src/experiments.py --force --workers 4` | 108개 part 전부 재생성, 2회 모두 원본 part 108개와 **바이트 동일**; 병합 JSON SHA-256 **`82841fbe00e1ace9c943e4e9ea6e693f0afb505ca3031f7f3e0f2cc75e9ddd72`** 2회 동일(원본과 동일) |
| 출처·시드 | `python3 src/experiments.py --check` | **provenance problems: 0**; `SEED_BASE 2026122601`, `SEED_STRIDE 1000`, `N_SEEDS 30`, `code_sha256` `b7559e74…5a09` 일치 |
| 서지 (live) | `python3 src/verify_bib.py` | **PASS 42/42** (arXiv 18, DOI 24), 42 cited, uncited 0, errors 0; `checked` 필드 없음; 기록 SHA-256 `fde666eff3201290782d2f03d7a693a52394f5c6e4e5e48324c55fe3a27b33d3` (원본과 동일) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 419/주장 419, 미해결 0, 값 불일치 0, 미사용 0, PDF 누락 0, 산문 불일치 0, 제어어+숫자 0, 수식 주장 23/23, 표 9/9, 그림 4/4, 재생성 0, ZIP 동일 0, provenance 0, G1–G4 0, **math_literal_pin 0 · macro_binding_pin 0 · document_numbers 0**, PDF 18쪽 |
| LaTeX | `tectonic -X compile main.tex --keep-logs` (Tectonic 0.17.0) | **18쪽**, 경고·Overfull·Underfull·미정의 참조 **0**; PDF 텍스트에 `??`·`(?)`·`[?]` 0; 재컴파일 PDF의 18쪽 텍스트가 배포본 `paper/main.pdf`와 **쪽별 완전 동일**(파일 크기 647,133 B → 647,136 B, 메타데이터 시각만 상이) |
| meaning pin 파일 | `tests/pins/*.json` 육안·프로그램 대조 | `macro_bindings.json` 419개(원천: cond 318·derived 45·param 47·bib 5·verif 4, macros.tex 419개와 이름 집합 일치), `math_literals.json` 52종·총 273회; 표 행 183개 대조 테스트 통과 |
| 패키지 ZIP | 직접 재개방 + `check_zip()` | **156 엔트리**, 정렬, 단일 접두 폴더, `testzip()` None, 원본 폴더 파일과 **전 엔트리 바이트 동일**; 제외는 설계대로 `independent_verification_report.md`·`.gitkeep` 2개뿐; 캐시·로그 없음. 이 보고서에 Round 2 섹션을 append해도 ZIP 게이트가 변하지 않음(격리 사본에서 확인) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (격리 사본) | **AUDIT PASS** — docs 검증 OK, 5a–5e 0건, 개인정보/절대경로 0건 (text 4668, pdf 94, zip entries 9472) |
| 소유자 전용 패턴 스캔 | 같은 감사 + 비공개 패턴 파일 6줄을 읽기 전용으로 로드(`THLAB_PRIVATE_PATTERNS`) | **0건**, AUDIT PASS |

### R2-3. 독립 재유도 (연구 코드 미사용)

`src/theory.py`를 import하지 않고 원고에 인쇄된 정의만으로 P1–P5를 다시 구현해(격리 사본 옆 독립 스크립트, 저장소 밖) 108개 조건의 `theory` 블록 전 필드를 대조했다: P1 22필드×22조건, P2 31×20, P3 23×22(신규 필드 `r02`, `r13`, `nurse_on_envelope`, `phys_on_envelope`, `icer_order_nurse`, `icer_order_phys` 포함), P4 28×23, P5 23×21 = **2,737필드(스칼라 비교 3,308개, 리스트 원소 774개 포함), 불일치 0**, 최대 상대차 9.8e-14(`p4_B42.e_leader_last`, 이분법 반올림). P4 물 높이는 닫힌 해와 별개로 예산 항등식 $\sum_i\max\{0,\ln(x_i/\mu)/\gamma\}=B$의 이분법으로 풀었고, P3 포락선은 쌍별 부등식 구간 교집합으로 직접 구했다. P3의 정확 조건–축약 동치–포락선 포함 3자 일치는 22조건 + 반례 2건 + 바깥 경계 6쌍에서 모두 일치했다. P5 경계값 $\ln(18.6470)=2.925685$, $G(q^\star)\approx-1.1\times10^{-4}$(반올림), $p=0.20$의 $z=2.083333$·$t_{\rm cap}=1.897120$, $L=200$의 $z_M=1.063830$·$z_V=0.502518$·$t_V=1.376249$도 별도 계산으로 확인했다.

### R2-4. 적대적 변조 시험

격리 미러를 매 시험마다 스냅샷에서 복원하고 변조 1건을 단독 적용한 뒤, **정합(reconciled) 후속 작업**까지 수행했다: `build_tables.py` 재실행(매크로·표·주장 재생성), `bib_verification.json` 입력 해시 갱신(작성자가 `verify_bib.py`를 다시 돌린 것과 같음 — live 재실행 출력에서 달라지는 필드는 `inputs` 두 해시뿐임을 확인), `build_package.py` ZIP 재빌드. 판정은 `pytest`(58개) · `check_numbers.py --skip-bib-live --json` · `verify_theory.py` · `experiments --check` 네 게이트다.

**A. Round 1 미탐지 7종 재시험(정합)**

| # | 변조 | 결과 | 탐지 기제 |
|---|---|---|---|
| 10r | `main.tex` P1(d) "decreases in $p$ and $L$, increases in $c$" → "increases in $p$ and $L$, decreases in $c$" | **미탐지** | pytest 58 passed, check_numbers PASS(0 mismatches), verify_theory PASS, experiments --check 0 — P1(d) 문장 pin이 실제로는 없음 |
| 11r | `main.tex` `\phi=1.10` → `\phi=0.4386` | **탐지** | pytest `test_math_literal_pin_and_negative_control` + check_numbers `math_literal_pin`(0.4386: 1 vs 0; 1.10: 1 vs 2) |
| 13r | `build_tables.py` `ClTauStar` 배선 `d["TauStar"]`→`d["TauOpt"]` + 표·매크로 재생성 | **탐지** | pytest `test_macro_binding_pin_and_negative_control` + check_numbers `macro_binding_pin`(2.0690 vs pin 1.6484) |
| 14r | `build_tables.derived` `RedEq` 분모 `/R_eq`→`/H_tot` | **탐지** | pytest 3 failed(macro pin·table row·document numbers) + check_numbers `macro_binding_pin`(0.0594 vs pin 0.0756) |
| 31r | `manuscript_kr.md` `7.56\%`→`9.99\%` | **탐지** | pytest `test_document_numbers_and_negative_controls` + check_numbers `document_numbers` |
| 32r | `README.md` `1.5152`→`2.5152` | **탐지** | pytest + check_numbers `document_numbers` |
| 33r | `main.tex` `\phi<\mathrm{NB}(\kappa)`→`\phi>\mathrm{NB}(\kappa)` | **탐지** | pytest `test_inequality_pins_with_negative_controls`(check_numbers는 반응 없음) |

→ **6/7 탐지(85.7%)**. Round 1에서 0/7이던 정합 변조 7층 중 6층이 차단된다.

**B. 신규 탐침 14종(정합, 13종 + 전면 정합 1종)**

| ID | 변조 | 결과 | 탐지 기제 / 비고 |
|---|---|---|---|
| N1 | `main.tex` P2(e) "falls in $L$ and $p_g$, rises in $c$" → 반전 | **미탐지** | 방향 어구 pin 없음 |
| N2 | `main.tex` P5(d) "$q^\star$ falls in $p$ and $h$ and rises in $W$" → 반전 | **미탐지** | 방향 어구 pin 없음 |
| N3 | `main.tex` P3(b) 동치 괄호 `$c_d>\rho_1$` → `$c_d<\rho_1$` | **미탐지** | max–min 본식만 pin, 동치 괄호는 pin 밖 |
| N4 | `main.tex` 초록 `$\rho_1<\rho_2<\rho_3$ are ordered` → `$\rho_1>\rho_2>\rho_3$` | **미탐지** | 초록 순서 어구 pin 없음 |
| N5 | `main.tex` `$\delta\in(0,1]$` → `(0,2]` | **탐지** | `math_literal_pin`('1' 122 vs 123, '2' 8 vs 7) + pytest |
| N6 | `main.tex` 예시 `$\ClTauPtwo$` → `$\ClTauPten$` | **탐지** | `unused_macros`(ClTauPtwo) + pytest `test_macros_all_used_and_no_undefined` |
| N7 | `build_tables.derived` `TMDiffDelta = TM − Δ` → `−Δ` | **탐지** | check_numbers `macros_missing_from_pdf`(ClTMDiffDelta=−1.5000)·`document_numbers` + pytest(derived pin 자체는 반응 없음) |
| N8 | `README.md` `\delta_{\max}=0.1684` → `1.2737`(풀에 있는 다른 정규 값) | **미탐지** | 값-풀 치환; 필수 토큰 아님 |
| N9 | `manuscript_kr.md` `7.56\%` → `12.43\%`(풀 값) | **탐지** | `key token 7.56% missing` + pytest |
| N10 | `tests/pins/macro_bindings.json`의 `ClTauStar` 항목을 `t_opt`로 바꾸고 `build_tables` 배선도 함께 변경 | **탐지** | pytest `test_macro_binding_pin_and_negative_control`(핵심 매크로 기대값 하드코딩); check_numbers는 통과 |
| N11 | `main.tex` P3(d) 방향 어구 맞바꿈 | **탐지** | pytest `test_p3d_printed_signs_match_finite_differences` |
| N12 | `tab_p1_alert.tex` base 행 `1.6484`→`2.6484` | **탐지** | `regenerated_mismatches`·`zip_identity` + pytest `test_macro_pinned_to_table_rows` |
| N13 | `main.tex` 초록 "a second-round re-audit is awaited" → "has been passed" | **미탐지** | 상태 문장 pin 없음 |
| N14 | **전면 정합** `build_tables.derived` `QStarCol = ln(y2)/κ` → `log10(y2)/κ`(1.2706) + build_tables + 세 문서 수치(2.9257→1.2706) 수정 + Tectonic 재컴파일 + ZIP 재빌드 | **미탐지** | pytest 58 passed, check_numbers PASS(0 mismatches), verify_theory PASS — derived 원천 pin은 `derived()`를 다시 불러 비교하므로 자기참조적 |

→ 신규 탐침 14종 중 **7종 탐지 · 7종 미탐지**. 미탐지 7종은 모두 (a) pin이 없는 방향·부등호·상태 문구(N1–N4, N13), (b) 값-풀 치환(N8), (c) derived 원천 pin의 자기참조(N14)라는 세 계열이며, 어느 것도 현재 원고·결과의 사실 오류는 아니다. 다만 (a)는 Round 1 m11이 겨냥한 바로 그 계열이므로 R2-N1로 기록한다.

### R2-5. 신규·잔여 결함

**R2-N1 (경미, m11 잔여) — 방향·부등호·상태 문구의 의미 pin이 일부 빠져 있고, 수정 기록 문서가 그 범위를 실제보다 크게 서술한다.**
- **위치**: `tests/test_clinical_triage.py` 559–592행(`test_prose_pins_with_negative_controls` 5개 문구, `test_inequality_pins_with_negative_controls` 6개 문구), 문장 파싱 대조는 `test_p3d_printed_signs_match_finite_differences`(P3(d)만)뿐; `audit_response.md` 40행(m11 표의 10r 행), `AUDIT_CHECKLIST.md` 66–68행·69–72행.
- **근거**: 10r(P1(d) 방향 어구 반전, `main.tex` 259–260행)은 정합 상태에서 네 게이트 전부 통과(미탐지). 같은 계열로 `main.tex` P2(e) 347–348행 "falls in $L$ and $p_g$, rises in $c$", P5(d) 641–642행 "$q^\star$ falls in $p$ and $h$ and rises in $W$", P3(b) 432–435행 동치 괄호 "$c_d>\rho_1$"·"$c_p/s_p<c_d$", 초록 58–59행 "$\rho_1<\rho_2<\rho_3$ are ordered", 초록 76행 "a second-round re-audit is awaited"가 pin 밖이어서 각각 반전·상태 변경이 미탐지(N1–N4, N13). 문서 불일치: `audit_response.md` 40행은 "`paper/main.tex`의 모든 방향 어구를 고유 리터럴 pin(문장 단위) + P3(d)·P1(d)·P2(e)·P5(d) 문장 pin"이라 적고, `AUDIT_CHECKLIST.md` 67행은 "every direction phrase and inequality in the paper is pinned as a unique literal"이라 적지만 P1(d)·P2(e)·P5(d) 문장 pin은 없다. 또한 pin 원천 분류 수가 두 문서 모두 실제 파일과 다르다(실제: cond 318 · derived 45 · param 47 · bib 5 · verif 4 = 419; `audit_response.md` 42행 "316, param 47, derived 47, bib 5, verif 4", `AUDIT_CHECKLIST.md` 71–72행 "222 condition fields, 139 derived, 47 params, 5 bib, 4 verif + 2 derived count macros").
- **영향**: 현재 인쇄 내용은 독립 재유도·직접 대조로 옳다. 다만 향후 개정에서 P1(d)·P2(e)·P5(d)의 방향 어구나 초록 순서·상태 문구가 잘못 바뀌어도 자동 게이트가 잡지 못한다. `audit_response.md`는 ZIP에 포함되는 공개 문서라 범위 서술 오류는 정직성 측면에서 바로잡을 가치가 있다.
- **수정 제안**: (i) P1(d)·P2(e)·P5(d) 문장을 P3(d)처럼 파싱해 `verify_theory.g*_statics`의 기대 부호 표와 대조(또는 문장 고유 리터럴 pin + 음성 대조)하고 P3(b) 동치 괄호·초록 ICER 순서·초록/한계절 상태 문구 pin 추가; (ii) `audit_response.md`·`AUDIT_CHECKLIST.md`의 pin 범위 문장과 원천 수를 실제 `tests/pins/macro_bindings.json`(318/45/47/5/4)에 맞게 정정.

**R2-N2 (경미) — m4 용어 정정이 `src/theory.py` docstring 두 곳에 남았다.**
- **위치**: `src/theory.py` 147–148행 모듈 머리말 "P5 ...: minimum separation for effective review.", 751행 `p5_delta_max` docstring "Minimum separation for effective review: (pL - k)/[(1-p)W]."
- **근거**: 같은 파일 169–171행은 "largest admissible evidence spread (weakest separation)"로 고쳐져 있어 파일 안에서 두 용어가 충돌한다. 인쇄물·게이트에는 영향 없음(주석). `audit_response.md` m4 행은 "`theory.py` 문서화를 … 정정"이라 기록했다.
- **수정 제안**: 두 docstring을 "largest admissible evidence spread …"로 통일(코드 해시는 AST 정규화라 주석·docstring 수정은 `code_sha256`을 바꾸지 않지만, 결과 재실행 없이 가능한지 여부는 프로젝트 규칙대로 확인).

**R2-N3 (경미, 잔여 한계) — 의미 pin 층의 구조적 사각지대 세 가지.**
- **(a) derived 원천 pin의 자기참조**: `tests/pins/macro_bindings.json`의 derived 원천 45개는 `check_numbers._pin_value()`가 `build_tables.derived()`를 다시 불러 비교하므로, `derived()` 내부 수식 변경을 잡지 못한다. Round 1의 14r(RedEq)은 JSON 조건 필드(`p4_base.red_vs_equal`)를 가리키는 cond pin으로 바꿔 막았으나, JSON 필드에 없는 파생 전용 값(`ClQStarCol`, `ClTMDiffDelta`, `ClOverconfLoss`, `ClLeader*`, `ClCpNurseBound`, `ClCpPhysBound`, `ClFNRStar`/`ClTPRStar`/`ClFPRStar`, `ClHarmOne..Five`, `ClNcond*`, `ClNTests` 등)은 같은 보호를 받지 못한다. 실험 N14: `QStarCol=ln(y2)/κ → log10(y2)/κ`로 바꾸고 build_tables·세 문서 수치·PDF 재컴파일·ZIP까지 **전면 정합**하면 pytest 58 passed, check_numbers PASS, verify_theory PASS — 전 게이트 미탐지. (현재 값 2.9257은 독립 재계산 $\ln(18.6470)=2.925685$로 옳다.)
- **(b) 문서 값-풀 치환**: `check_documents`는 각 수치 토큰이 결과·파생·매크로 풀에 속하는지만 보므로, README의 $\delta_{\max}=0.1684$를 풀에 있는 다른 정규 값 1.2737로 바꾸는 치환(N8)은 미탐지다(필수 토큰 1.0965·2.9257·−0.2375·1.5152·7.56%·419·3740과 국문 필수 토큰은 탐지 — N9). `audit_response.md` 5절이 이 한계를 일부 인정하고 있다.
- **(c) 초록 상태 문장**: "a second-round re-audit is awaited"에 pin이 없어 "has been passed"로 바꿔도 미탐지(N13). `platform/audit_repo.py` 5e는 Round 2를 통과한 연구의 낡은 대기 문구만 검사하므로 역방향(대기 중인데 통과로 바꾸는 것)은 잡지 못한다.
- **수정 제안**: (i) derived 전용 값 가운데 JSON·검증 기록에서 독립 계산되는 것은 cond/verif pin 또는 테스트 상수로 고정(예: `ClQStarCol`↔`p5_base`의 `y2`·`kappa`에서 계산, `ClTMDiffDelta`↔`p2_base.TM−Δ`, `ClOverconfLoss`↔`p5_overclaim`의 `-overconf_benefit`); (ii) README·국문 핵심 수치 표를 행 단위 리터럴 pin으로 고정하거나 필수 토큰을 표의 모든 헤드라인 값으로 확장; (iii) 초록·한계절의 감사 상태 문장 고유 리터럴 pin 추가.

### R2-6. 그 밖의 관찰 (결함 아님)

- **README/README.ko P1 핵심 수치 행의 L=300 표기**: "$L=50,200,300$: $3.0346,0.2621,2.0690$"에서 $L=300$의 2.0690은 $t^\star=0$이 아니라 $t_o=t_{\rm cap}$이다(본문 286–288행과 국문 요약은 "$z=1.3158>1$이라 $t_o=t_{\rm cap}=2.0690$"으로 정확). "$t^\star$" 목록에 이어 붙은 형태라 오해 소지가 있다. Round 1에서 지적되지 않은 기존 항목이며 새로 생긴 것이 아니므로 다음 개정에서 "L=300: $t_o=2.0690$"으로 분리 표기 권장.
- **표·그림·수식 주장**: 표 9개·수식 주장 23개·매크로 419개가 재생성과 일치, 그림 4장은 재생성 결과·`paper/figures/` 사본·ZIP과 모두 바이트 동일(수정 라운드에서 그림은 바뀌지 않음). `tab_verify`의 묶음별 검사 수 합 3740·최대 잔차 1.56e-07이 기록 JSON과 일치, `tab_sim_summary` 편차(0.02686/0.01518/0.02373/8.75921/0.01015)가 `results/triage_results.json`과 일치.
- **상태 블록**: `manuscript_kr.md` 상단·README·README.ko·AUDIT_CHECKLIST·`RESEARCH_INDEX.json` S26 `status_note`가 모두 같은 상태("1차 독립검증 7.0/10(M1–M4, m1–m11) 수정 완료·2차 재감사 대기")를 말하며 G2·5e 불일치 0건. 본 Round 2 섹션이 append되면 이 상태 문구(2차 재감사 완료 9.0/10·공개 가능)를 후속 배포 단계에서 동기화해야 한다(본 검증자는 보고서 append 외 무수정).
- **m8 분류의 정직성**: `n_identities=424`·`n_independent=3316`의 그룹별 합이 기록과 일치(직접 재검산)하며, `Group.identity()`로 표시된 검사들이 정의상 항등식이라는 분류도 타당하다. `verify_theory.py`의 하중 검사(수치 최소화·이분법·구적·유한차분·mpmath, 무작위 2000개 사다리)는 독립 코드로 재확인했다.
- **격리 사본**: 검증에 쓴 격리 사본(비공개 패턴 파일 없음)은 저장소 밖 임시 폴더였고 검증 후 삭제했다. 독립 재유도 스크립트와 변조 시험 기록·해시 대조표만 저장소 밖 작업공간 scratch 폴더에 작은 크기(수백 KB)로 남겼으며, 공개 패키지·ZIP과 무관하다.

### R2-7. 판정 및 후속 요구사항

**판정: 공개 가능 (9.0/10).** Round 1의 중대 4건(M1–M4)과 경미 m1–m10 전건이 해소됐고, m11의 7개 층 가운데 6개 층이 새 의미 pin 층으로 차단된다. 격리 사본의 전 게이트가 실측으로 PASS하며(재현성·이론 검증·서지 live·수치 감사·조판·ZIP·저장소 감사), 108조건 theory 전 필드(2,737필드)가 연구 코드를 쓰지 않은 독립 재유도와 불일치 0이다. 남은 것은 경미 3건(R2-N1 m11 잔여·문서 범위 서술, R2-N2 theory.py docstring, R2-N3 pin 층 사각지대)이며 원고의 사실·수치·재현성에는 영향이 없어 공개를 막지 않는다.

다음 개정 권고(우선순위): (1) P1(d)·P2(e)·P5(d) 방향 문장과 P3(b) 동치 부등호·초록 ICER 순서·초록/한계절 상태 문구 pin 보강, `audit_response.md`·`AUDIT_CHECKLIST.md`의 pin 범위·원천 수 정정(R2-N1); (2) `theory.py` docstring 두 곳 정정(R2-N2); (3) derived 전용 값의 독립 고정과 문서 행 pin 확장(R2-N3); (4) Round 2 완료 상태(9.0/10·공개 가능)를 README·README.ko·manuscript_kr 상태 블록·AUDIT_CHECKLIST·RESEARCH_INDEX에 동기화한 뒤, `build_tables.py` → `make_figures.py` → Tectonic → `verify_bib.py` → `build_package.py` → `check_numbers.py --json` → `platform/audit_repo.py` 순으로 다시 돌려 ZIP을 재빌드.

*본 Round 2 섹션은 Round 1 보고서 본문을 보존한 채 하단에 append한 것이며, 검증 과정에서 원본 연구 파일·`knowledge/`·`docs/`·Git은 전혀 수정하지 않았다(이 보고서를 제외한 원본 연구 폴더 159개 파일 SHA-256 전건 일치).*
