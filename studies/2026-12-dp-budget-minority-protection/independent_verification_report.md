# 제3자 적대적 독립 검증 보고서 — Study 27 (2026-12-dp-budget-minority-protection)

**검증자**: 별도 독립검증 에이전트(연구의 작성·수정 과정에 관여하지 않았고, 연구 코드를 공유하지 않음).
**검증일**: 2026-12-24 (KST)
**대상**: `studies/2026-12-dp-budget-minority-protection` (Study 27, `S27`; 저자 측 2026-12-24 상태)
**격리 사본**: 저장소 밖 임시 폴더에 비공개 패턴 파일 없이 통째로 복사한 사본(`studies/…`, `knowledge/`, `platform/`만 포함; `audit_repo.py` 확인용 별도 전체 사본에도 비공개 패턴 파일 없음)에서만 모든 재실행·재유도·변조 시험을 수행했다. 원본 연구 파일 155개의 SHA-256을 감사 전후로 대조해 **전부 불변**임을 확인했다. `git commit`/`push`는 하지 않았고, `knowledge/`·`docs/`·`platform/` 원본도 수정하지 않았다. 새로 쓴 파일은 이 보고서 하나뿐이다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **7.0 / 10** |
| 판정 | **조건부 보류** — 중대 4건(M1–M4)을 고치고 PDF·ZIP을 재빌드한 뒤 `check_numbers.py`·`pytest`를 다시 통과시킬 것 |
| 치명 | **0건** |
| 중대 | **4건** (M1 P2(f) 거짓 비교정태, M2 그림 1(a) `n_max` 마커 오배치, M3 부록 P5 증명의 거짓 동치, M4 P4 비상한 벤치마크의 상한 위반 미명시) |
| 경미 | **14건** (m1–m14) |
| 재실행 재현성 | **일치** — `--force` 2회 모두 104개 part 파일 전부 원본과 바이트 동일, 병합 JSON SHA-256 `60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4` |
| 이론 검증 | 2회 동일 SHA-256 `0b24f0248662632c6c7fb220a93226b83fcb543202a5f90e1d95af9224721ba2` (298검사 = 정의상 항등식 15 + 독립 경로 283, 실패 0, 최대 잔차 2.5128e-07) |
| 문헌 검증(live) | PASS 27/27 (arXiv 19, DOI 8), 27 cited, 0 errors, 기록 SHA-256 `11f4905e7a691bfdd93f42bab47d7204a6959003d16481fe2cdca1c49096dc47`, checked 날짜 필드 없음 |
| 수학(구현) | `src/theory.py`를 import하지 않은 독립 재유도로 **104조건·`theory` 필드 2,984개(리스트 원소까지 3,554개 값) 전수 대조, 불일치 0** (최대 상대차 1.45e-15) |
| 데이터 조작·날조 | 발견되지 않음 (104/104 part, 병합 JSON, 이론 검증 기록, 문헌 기록 모두 재실행 결과와 바이트 동일) |
| 적대적 변조 시험 | 57종 주입: 원시 변조 **28/28 탐지**, 정합 변조 **19/29 탐지(65.5%)**, 합계 47/57(82.5%). 미탐지 10종은 §5 참조 |
| 공개 가능 여부 | **조건부 보류** — M1–M4를 수정하고 `tectonic` 재컴파일·`build_package.py` 재빌드 후 `check_numbers.py`·`pytest`를 다시 통과시켜야 한다. 수정 후에는 공개 가능한 수준 |

한 줄 요약: **재현성·수치·패키지·위생 게이트는 격리 사본에서 전부 그대로 재현됐고(104조건 바이트 동일, 298검사 0실패, 462매크로·9표·4그림·27서지 정합, ZIP 151파일 바이트 동일, 개인정보 0건), 닫힌 해 구현도 독립 재유도와 1.5e-15 수준으로 일치한다. 다만 인쇄 원고에 사실 오류 4건이 남아 있다: 명제 P2(f)의 거짓 비교정태(ε_tot^crit은 ε_tot에 의존하지 않는다), 그림 1(a)의 `n_max` 마커 오배치(ε(n_max)≈3.995 대신 ε(n*)≈1.063 위치), 부록 P5 증명의 거짓 동치("같은 부등식"), P4의 비례·위험우선 벤치마크가 등급 상한을 무시해 실행 불가능한데도 그 사실을 밝히지 않은 점.**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **53 passed** (7.8 s) |
| 독립 경로 수치 검증기 (2회) | `python3 src/verify_theory.py` | **PASS**, 298검사(정의상 항등식 15, 독립 283), 실패 0, 최대 잔차 2.512788e-07; 2회 기록 SHA-256 동일 `0b24f024…21ba2`; 기록 키는 `fails·groups·n_checks·n_fail·n_identities·n_independent·verdict·worst_residual`뿐(벽시계 필드 없음). 그룹별: P1 53/5/48, P2 71/4/67, P3 56/2/54, P4 30/2/28, P5 88/2/86 |
| 실험 전수 재실행 (2회) | `python3 src/experiments.py --force --workers 4` (약 3.5 s) | 104개 part 전부 재생성; **part 파일 104/104가 원본과 바이트 동일**; 부분 파일 104개 |
| 병합·출처 | `--merge` 2회 / `--check` | 병합 SHA-256 `60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4` (2회 동일, 원본과 동일); provenance problems **0**; `code_sha256` `819580618b6db167622365af29d35664ad072b7446cb5786a4c1f8499bbafa1c` 일치(파일별: theory `03f64168…`, env_dp `18eb7e24…`, env_audit `95e89437…`, experiments `c0b141df…`) |
| 시드 창 비겹침 | 코드 검사 | `SEED_BASE 2026122701`, `SEED_STRIDE 1000`, `N_SEEDS 30`; 시드 104개 고유, 기본 창 `1000i..1000i+29` 상호 비겹침(겹침 0); **보조 시드 스트림은 없음**(P5는 같은 RandomState를 두 번 순차 사용, 부트스트랩은 고정 `boot_seed=7`로 조건 공통) |
| 서지 live | `python3 src/verify_bib.py` | **PASS 27/27** (arXiv 19, DOI 8), 27 cited, uncited 0, errors 0; 재실행 후 기록 SHA-256 `11f4905e7a691bfdd93f42bab47d7204a6959003d16481fe2cdca1c49096dc47` 원본과 동일; `checked` 필드 없음 |
| 수치 감사 (live bib 포함) | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 462 = 주장 462, 미해결 0, 값 불일치 0, 미사용 0, 미정의 0, PDF 누락 0, 제어어+숫자 오타 0, 산문 수치 불일치 0, 수식 주장 24/24, 재생성 불일치 0, 표 9/9 입력, 그림 4/4 입력, ZIP 바이트 동일 0건, provenance 0, G1–G4 발견 0, PDF 17쪽; 의미 pin: 수식 리터럴 49종(254회), 매크로 배선 462, 문서 수치 0 |
| LaTeX | `tectonic -X compile main.tex` (Tectonic 0.17.0, 작업 공간의 로컬 실행 파일) | **17쪽**, 경고·Overfull·Underfull·미정의 참조 0; 재컴파일 PDF의 텍스트가 원본과 **완전 동일**(56,501자, `??`·`(?)`·`[?]` 0); 크기만 611,131 B → 611,133 B(2 B, 메타데이터 차이). 빌드 환경의 Fontconfig 경고는 Tectonic 실행 환경 메시지이며 LaTeX 경고가 아님 |
| 그림 재생성 | `make_figures.py` (check_numbers.regen) | 4개 PNG 모두 재생성 결과와 바이트 동일, `figures/`와 `paper/figures/` 바이트 동일 |
| 패키지 ZIP | 직접 재개방 + `check_zip()` | **151개 엔트리**, 정렬됨, 단일 접두 폴더, `testzip()` None, 원본 폴더 파일과 **151/151 바이트 동일**, 캐시·로그·보고서 없음(제외 4개: `author_checks.md`, `figures/.gitkeep`, `results/.gitkeep`, ZIP 자신) |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (전체 격리 사본, 비공개 패턴 파일 없음) | **PASS**, 오류 0·경고 0 — vacuous 검사 56파일 0, 논문 상태 26건 0, 그림 27건 0, 상태 문구 동기화 13연구·52파일 0, 사이트 검증 0/0, 개인정보 스캔(text 4,812 / pdf 96 / zip 엔트리 9,779) **0건** |
| 소유자 전용 패턴 스캔 | 비공개 패턴 파일 9종을 환경변수로 읽기 전용 로드해 격리 사본에 적용 | **0건** |

정적 사전 게이트 G1–G4는 원본 검사에서도 0건이고 격리 사본에서도 동일했다. ZIP은 `independent_verification_report.md`를 설계상 제외하므로 이 보고서를 추가해도 ZIP·바이트 동일성 게이트는 변하지 않는다.

---

## 3. 독립 재유도(P1–P5)와 104조건 전수 대조 (연구 코드 미사용)

방법: `src/theory.py`를 import하지 않고, 원고에 인쇄된 정의에서 직접 구현한 별도 스크립트(`math`·`statistics.NormalDist`·`math.erfc`만 사용, 격자 탐색에만 numpy)로 104개 조건의 `theory` 블록을 다시 계산해 전 필드를 대조했다. 반올림·정수 절단(`floor`), 경계·모서리 조건은 정의에서 직접 확인했다.

| 명제 | 직접 재유도한 내용 | 대조 결과 |
|---|---|---|
| P1 | $c=\ln(1/\delta)$, $\varepsilon_{\rm q}=\rho+2\sqrt{\rho c}$, $n_{\max}=\lfloor(\sqrt{\varepsilon_{\rm tot}+c}-\sqrt c)^2/\rho\rfloor$, $n_{\rm simple}=\lfloor\varepsilon_{\rm tot}/\varepsilon_{\rm q}\rfloor$, $\varepsilon^\star=\max\{0,\ln(u\alpha/w)/(1+\alpha)\}$, $\varepsilon_o=\min\{\varepsilon^\star,\varepsilon_{\rm tot}\}$, $n^\star=n_{\max}(\varepsilon_o)$, $\varepsilon(n^\star)$, 꼬리 $\bar\Phi((\varepsilon(n^\star)+n^\star\rho)/\sqrt{2n^\star\rho})$ (erfc 직접 계산), q95 $=-n\rho+\sqrt{2n\rho}\,\Phi^{-1}(0.95)$, MSE $=1/(2\rho n^\star)$, 한계 손실 $\varepsilon(n_{\max})-\varepsilon(n_{\max}-1)$, $W(\varepsilon_o)$, $W(\varepsilon_{\rm tot})$, 분산 $2n^\star\rho$, 평균 $-n^\star\rho$ | 18조건·324값 전 필드 일치. 기준점 $n_{\max}=454$, $n_{\rm simple}=23$, $\varepsilon^\star=1.0730$, $n^\star=38$, 꼬리 $3.27e{-5}\le\delta$, $W=2.2279$, $W(4)=-44.9515$ |
| P2 | $N_V=\pi N$, $N_M=(1-\pi)N$, $r=(\pi/(1-\pi))^{2/3}$, $\varepsilon_V^\star=\varepsilon_{\rm tot}/(1+r)$, $\varepsilon_M^\star=\varepsilon_{\rm tot}-\varepsilon_V^\star$, $E_g=1/(N_g\varepsilon_g)$, 균등분할 비·격차, $R_g=e^\varepsilon/(N_g-1+e^\varepsilon)$, $\varepsilon_g^{\rm safe}=\ln(R^\star(N_g-1)/(1-R^\star))$, $\varepsilon_{\rm tot}^{\rm crit}=\varepsilon_V^{\rm safe}(1+r)$, $N_V^{\rm crit}=1+\frac{1-R^\star}{R^\star}e^{\varepsilon_V^\star}$, 적응 배분 $\min\{\varepsilon_V^{\rm safe},\max\{\varepsilon_V^\star,\varepsilon_V^{\rm floor}\}\}$, 하한·최소 예산·몫 $1-\pi$, 실행가능성, q90 $=b\ln 10$, 꼬리 $e^{-\tau N_g\varepsilon}$ | 22조건·858값 전 필드 일치. 기준점 $\varepsilon_V^\star=3.8860$, $\varepsilon_V^{\rm safe}=1.6175$, $\varepsilon_{\rm tot}^{\rm crit}=1.664940$, $N_V^{\rm crit}=4823.812$, $R_V^\star=0.08894>0.01$, $R_{\rm pop}=5.46e{-4}$ |
| P3 | $\rho_i$와 $r_{ij}=(a_j-a_i)/((s_j-s_i)L)$, 하한 포락선 구간 $(\max_{j<i}r_{ji},\min_{j>i}r_{ij})\cap(0,1)$의 세 max–min 조건, 모든 쌍 교차점으로 만든 정확 포락선(구간 중점 argmin)·대역 점유율·$C_{\rm pop}$, 두 반례 | 22조건·660필드(리스트 포함 908값) 일치. 기준점 $r_{01}=0.2667$, $r_{12}=0.4000$, $r_{23}=0.7200$, $C_{\rm pop}=34.6533$ |
| P4 | $H_i=Ln_ip_iv_i$, $x_i=\gamma H_i$, 상한 KKT 해를 독립 이분법($\mu$)으로 계산, $\varepsilon_i=\mathrm{clip}(\frac1\gamma\ln(x_i/\mu),0,\bar c_i)$, 잔여 $H_ie^{-\gamma\varepsilon_i}$, 실행가능 균등수위 $\tau$ 이분법($R_{\rm eq}$), 비례 $BH_i/H_{\rm tot}$($R_{\rm prop}$), 위험우선 $R_{\rm prio}$, 감소·증분 지표, leader·최소 $x$ 비, 사용 예산·상한 합 | 17조건·442필드(리스트 포함 764값) 일치. 기준점 $\mu=804.398$, $R_{\rm wf}=8964.77$, $R_{\rm eq}=9554.67$, 상한 1개(등급 5, 4.5) |
| P5 | $\delta_{\max}=(pL-k)/((1-p)W)$, worth 조건, $\alpha$·$\theta$·비용 정책, $f^\star$, $J_{\min}$, $\delta_{\rm sw}=(pL^2/(4\ell)-k)/((1-p)W)$, $q^\star=\ln(\kappa(1-p)W/h)/\kappa$, $H_{\min}$, $J_{\rm effort}=2\sqrt{p\ell H_{\min}}$, $h_{\rm col}$ 독립 이분법, $\delta_{\max}^b$, 과신 비용·이득·손실, 비율 | 25조건·700값 전 필드 일치. 기준점 $\delta_{\max}=0.217391$, $\delta_{\rm sw}=0.652174$, $f^\star=0.3610$, $q^\star=3.4168$, $H_{\min}=31.08$, $h_{\rm col}=8.075389$, $q^\star(h_{\rm col})=2.4580$ |

**전수 대조 집계**: 104조건, 최상위 `theory` 수치 필드 **2,984개**(리스트 원소까지 펼치면 3,554개 값) 비교, **불일치 0건**, 최대 상대차 **1.45e-15**(`p4_gam02`의 $\varepsilon_2$; 절대차 4.5e-12 이하).

**반례·경계 재확인** (모두 독립 계산):
- **P3 스킵 반례 2개**: ① $(L,a_1,s_1,a_2,s_2,a_3,s_3)=(100,8,0.10,22,0.65,30,0.90)$ → $\rho_2=25.4545<\rho_3=32.00$이고 $r_{12}=0.2545<r_{23}=0.3200$이지만 $r_{02}=0.3385>r_{23}=0.3200$이라 200,001점 균일 격자 argmin 활성 집합이 $\{0,3\}$ — 가운데(집단 적응형) 도구가 건너뛰어짐. ② $(100,20,0.40,34,0.60,35,0.80)$ → $\rho_1=50<\rho_2=70$이지만 $r_{13}=0.3750<r_{01}=0.5000$이라 역시 활성 집합 $\{0,3\}$ — 가운데 두 도구가 모두 건너뛰어짐. 두 반례 모두 성립.
- **P2 다수/소수 경계**: $\varepsilon_{\rm tot}^{\rm crit}=1.664940$ 양쪽($1\pm10^{-6},10^{-4},10^{-2}$)에서 초과 시 침해 참, 미만 시 거짓; $N_V^{\rm crit}=4823.812$에서도 아래 침해 참·위 거짓; 기준점에서 소수 집단 위험 $0.08894>R^\star=0.01$이지만 인구 전체 위험 $5.46e{-4}\le R^\star$; $\varepsilon_{\rm pop}^{\rm safe}=6.9178$.
- **P1 경계**: $u\alpha=w$ 모서리($0.999999$배에서 $\varepsilon^\star=0$, $1.000001$배에서 $>0$), 상한 구속 $\varepsilon_{\rm tot}<\varepsilon^\star$ 양쪽, $n_{\max}$ 정의( $\varepsilon(n_{\max})\le\varepsilon_{\rm tot}<\varepsilon(n_{\max}+1)$ ) 확인.
- **P4 상한 모서리**: `p4_base` 4개 활성+등급 5 상한(4.5, 합 20.0), `p4_cap5_2` 등급 5 상한 2.0, `p4_nocap` 5개 활성($\mu=880.60$); 17조건 전부 KKT(활성 $x_ie^{-\gamma\varepsilon_i}=\mu$, 상한 $x_ie^{-\gamma\bar c_i}\ge\mu$, 비활성 $x_i\le\mu$)를 독립 이분법 해로 확인, 위반 0.
- **P5 중단/반복 빈도 경계**: $\delta_{\max}$ 양쪽에서 단일 감사 이득 참/거짓, $\delta_{\rm sw}$ 양쪽에서 최적 빈도 이득 참/거짓, $\ell=L/4=50$에서 두 경계 일치($0.217391=0.217391$), $h_{\rm col}=8.075389$ 양쪽에서 $2\sqrt{p\ell H_{\min}}<pL$ 참/거짓, 경계에서 $q^\star$ 유한(2.4580), 과신 증인 $\theta=0.40$, 비용 20.224, 손실 4.224.

---

## 4. 결함 목록

심각도 기준: **치명** = 핵심 결과·재현성 무효화, **중대** = 공개 전 반드시 고쳐야 하는 사실·정의 오류, **경미** = 표현·표기·게이트 보강·위생.

### 중대 (4)

**M1. `paper/main.tex:360–362`, 명제 P2(f)의 비교정태가 거짓 — $\varepsilon_{\rm tot}^{\rm crit}$은 $\varepsilon_{\rm tot}$에 의존하지 않는다.**
- 원문: `\emph{(f)} … $\varepsilon_{\rm tot}^{\rm crit}$ and $N_V^{\rm crit}$ rise in $\varepsilon_{\rm tot}$.`
- 수식: $\varepsilon_{\rm tot}^{\rm crit}=\varepsilon_V^{\rm safe}\big(1+(\pi/(1-\pi))^{2/3}\big)$이고 $\varepsilon_V^{\rm safe}=\ln\frac{R^\star(N_V-1)}{1-R^\star}$이므로 $\varepsilon_{\rm tot}$이 식에 없다. 실제로 `p2_eps1/eps2/base/eps6/eps8`의 $\varepsilon_{\rm tot}=1,2,4,6,8$에서 $\varepsilon_{\rm tot}^{\rm crit}$은 모두 **1.664940**으로 불변인 반면 $N_V^{\rm crit}$은 262.55, 691.98, 4823.81, 33662.45, 234945.58로 증가한다. $\varepsilon_{\rm tot}^{\rm crit}$이 실제로 증가하는 변수는 $N$, $\pi$, $R^\star$이고($R^\star$에 대해서는 $N_V^{\rm crit}$과 부호가 반대), $\varepsilon_{\rm tot}$에 대해서는 편미분이 0이다.
- 왜 게이트가 못 잡았나: `src/verify_theory.py`의 `check_param_signs`는 P2에서 `eps_star_V(pi)`, `ratio_common(pi)`, `eps_safe(NV,Rstar)`, `eps_min(N,pi,tau)`, `gap_common(pi,eps_tot)`, `NV_crit(eps_tot,Rstar)`만 검사하고 `eps_tot_crit`의 부호 검사가 없다. `AUDIT_CHECKLIST.md`의 "EVERY parameter appearing in a proposition has a finite-difference sign check"는 이 항목 때문에 사실이 아니다(m13). 원고 문장을 파싱하는 테스트도 없다.
- 권고 수정안: 문장을 "$\varepsilon_{\rm tot}^{\rm crit}$ rises in $N$, $\pi$ and $R^\star$ (it does not depend on $\varepsilon_{\rm tot}$), and $N_V^{\rm crit}$ rises in $\varepsilon_{\rm tot}$ and falls in $R^\star$"로 고치고, `check_param_signs`에 $\varepsilon_{\rm tot}^{\rm crit}$의 $(N,\pi,R^\star)$ 부호 검사와 P2(f) 인쇄 문장 대조 테스트(음성 대조 포함)를 추가한다.

**M2. 그림 1(a)(`figures/fig1_budget.png`, `src/make_figures.py:44–45`)의 `n_max` 마커가 곡선 밖에 찍혀 있다 — 세로좌표에 $\varepsilon(n_{\max})$ 대신 $\varepsilon(n^\star)$(`eps_used`=1.0627)를 썼다.**
- 코드: `ax.plot([t["n_max"]], [t["eps_used"]], "o", color="C2")` 및 같은 좌표로의 주석 화살표.
- 사실: `p1_base`에서 $n_{\max}=454$이고 예산선과의 교차는 $\varepsilon(454)=454\cdot0.001+2\sqrt{454\cdot0.001\cdot6.9078}=3.9954\approx\varepsilon_{\rm tot}=4.0$이다. `eps_used`는 최적 예산 $\varepsilon_o=1.0730$이 사는 질의 수 $n^\star=38$에서의 누적 손실 1.0627이다. 그림에서 초록 점은 (454, 1.06)에 찍혀 $n=454$의 파란 곡선(3.995)보다 2.93 아래에 떠 있고, "n_max=454" 화살표가 그 오프곡선 점을 가리킨다. 육안으로도 곡선과 어긋난 것이 보인다. 또한 `n_simple=23` 화살표는 (23, $\varepsilon_{\rm tot}$=4.0) 예산선 위를 가리켜 곡선 위의 점이 아니지만, 이는 "예산선과의 위치 비교"로 의도한 표기로 보인다.
- 왜 게이트가 못 잡았나: 그림은 바이트 동일성·재생성만 검사하고 좌표의 의미는 검사하지 않는다.
- 권고 수정안: 마커를 `(n_max, eps( n_max ))` 또는 `(n_max, eps_tot)`(예산선 교차점)에 찍고, 별도로 $n^\star$ 마커가 필요하면 `(n_star, eps_used)`로 따로 표시한다. `figures/`·`paper/figures/` 양쪽을 재생성하고 ZIP을 재빌드한다.

**M3. `paper/main.tex:998–1001`, 부록 P5(a) 증명의 "which is the same inequality"가 거짓이다.**
- 원문: `Hence $\alpha=\delta$ is optimal iff $pL/\delta>(1-p)W$ and it beats no audit ($pL$) iff $(1-p)W\delta+k<pL$, which is the same inequality, giving \eqref{eq:p5dmax}.`
- 수식: 기울기 조건 $pL/\delta>(1-p)W\iff pL>(1-p)W\delta$와 무감사 대비 조건 $pL>k+(1-p)W\delta$는 $k$만큼 다르다. 반례: $p=0.08$, $L=200$, $W=60$, $k=5$, $\delta=0.2$이면 $pL/\delta=80>55.2=(1-p)W$로 기울기 조건은 성립하지만 $J(\delta)=0.92\cdot0.2\cdot60+5=16.04>pL=16$이라 $\alpha=\delta$는 최적이 아니고, $\delta_{\max}=(16-5)/55.2=0.1993<\delta$이다. 명제 P5(a)의 최종 조건 $\delta<\delta_{\max}$ 및 $k<pL$ 자체는 옳고 수치도 모두 옳다. 잘못된 것은 증명 문장이다.
- 권고 수정안: "$\alpha=\delta$ minimises $J$ on $[0,\delta]$ iff $pL/\delta>(1-p)W$; it beats no audit ($\alpha=0$, cost $pL$) iff $(1-p)W\delta+k<pL\iff\delta<\delta_{\max}(k)$ and $k<pL$, and this is the binding condition."로 고친다.

**M4. `paper/main.tex:567–573`, P4(b)의 비례·위험우선 "벤치마크"가 등급별 상한을 무시해 상한이 걸리는 조건에서 실행 불가능한데, 그 사실을 밝히지 않는다.**
- 정의: $R_{\rm prop}$은 $\varepsilon_i=BH_i/H_{\rm tot}$, $R_{\rm prio}$는 최대 $H$ 등급에 $B$ 전부를 주는 규칙으로 상한 $\bar c_i$를 전혀 보지 않는다(`src/theory.py`의 `p4_rprop`, `p4_rprio`). 기준점에서 등급 5 예산이 각각 6.80, 20.0으로 상한 $\bar c_5=4.5$를 넘고, 17개 P4 조건 중 13개에서 비례 규칙, 16개에서 위험우선 규칙이 상한을 위반한다.
- 영향: 원고는 균등수위 분할만 "feasible"이라 부르고 나머지 둘을 그냥 벤치마크로 제시하며, 기준점 문장에서 "water-filling is 0.0553 lower than the proportional rule and 0.8076 lower than the risk-first rule"이라고 비교한다. 그런데 4개 조건(`p4_B30`: $R_{\rm prop}=4195.6<R_{\rm wf}=4373.3$; `p4_gam02`: 29404.7<30336.9; `p4_flatn`: 29505.4<32395.4; `p4_cap5_2`: 9489.1<13537.2)에서는 **실행 불가능한 비례 규칙의 잔여위험이 실행 가능한 물 채우기보다 더 낮다**. 즉 이 비교는 상한이 걸리면 방향이 뒤집히는데도 조건 누락으로 그대로 인쇄된다.
- 왜 게이트가 못 잡았나: `p4_rprop`·`p4_rprio`는 정의상 상한을 쓰지 않고, 테스트는 "무작위 실행가능 배분을 이긴다"만 검사한다. 상한 위반 여부를 검사하는 테스트가 없다.
- 권고 수정안: P4(b)에 "the proportional and risk-first rules ignore the per-class ceilings (they are uncapped and may be infeasible when a ceiling binds)"를 명시하고, 기준점 문장의 비교에도 같은 한정을 붙이거나, 상한을 적용한 실행가능 비례 규칙(예: 상한 도달 등급은 고정하고 나머지에 비례 배분)을 벤치마크로 추가한다. 상한 위반 조건 목록을 테스트로 고정한다.

### 경미 (14)

**m1. `eq:p3env`(3줄 max–min 표시식, `paper/main.tex:445–451`)만 25개 번호 표시식 중 `formula_claims.py`(24개)에서 빠져 있다.** 나머지 24개는 수식 스니펫 + 세 지점 수치 대조가 있지만 이 식은 `tests/test_dp_budget.py`의 부등호 pin에만 걸려 있다. 수치 재평가 주장(부등호 세 쌍을 세 지점에서 확인)을 추가한다.

**m2. `paper/tables/tab_p1_compose.tex`의 `epsT1` 행이 비구속 $\varepsilon^\star=1.0730$과 구속 해의 복지 $W^\star=2.2164$를 나란히 인쇄한다.** 이 행은 $\varepsilon_{\rm tot}=1.0<1.0730$이라 상한이 걸려 $W^\star=W(\varepsilon_o=1.0)=2.2164$인데, $W(1.0730)=2.2279$이다(`src/build_tables.py:540,548` — 열 이름 "$W^\star$", 주장 소스 `net_star`). 구속 행에서는 열을 $\varepsilon_o$로 표기하거나 각주를 단다.

**m3. P3 예시 산문의 "(on envelope $=0$)" 표기가 모호하다.** 예: `paper/main.tex:481–484` "the global-DP instrument is skipped (on envelope $=0$)", `:510–511` "both middle instruments are skipped (on envelope $=0$ and $0$)". `instrument*_on_envelope` 불리언 플래그(0/1)를 그대로 찍는 것이라 "노출 $r=0$에서 포락선 위"로 오독될 수 있다. "not on the envelope" 같은 문장으로 바꾼다.

**m4. P5(e)(`paper/main.tex:702–705`)의 $p$에 대한 부호는 경계가 양수인 영역에서만 성립한다.** $\partial\delta_{\max}/\partial p=(L-k)/((1-p)^2W)$는 $k<L$이 필요하고, $\partial\delta_{\rm sw}/\partial p=(L^2/(4\ell)-k)/((1-p)^2W)$는 $k<L^2/(4\ell)$이 필요하다. $k<pL$ 또는 $k<pL^2/(4\ell)$($\delta>0$ 영역)에서는 자동으로 성립하므로 계산은 맞지만, 문장에 그 영역을 명시하는 편이 안전하다.

**m5. 부록 P5 증명(`paper/main.tex:1011`)의 $\delta_0$가 정의되지 않았다.** "$1+\ln y=\delta_0y$ has a finite root $y>1$"에서 $\delta_0=\delta_{\rm sw}$이며, $y>1$ 근의 존재에는 $\delta_{\rm sw}<1$이 필요하다($h_{\rm col}$이 내부해일 때 $k+(1-p)W>pL^2/(4\ell)$이라 자동). 기호를 $\delta_{\rm sw}$로 쓰고 조건을 적는다.

**m6. `manuscript_kr.md:26` "이득과 위험이 같아지는 지점(1.0730)"은 총량 기준으로는 거짓이다.** $\varepsilon^\star=1.0730$에서 효용 $u(1-e^{-\alpha\varepsilon})=4.154$, 위험 비용 $w(e^\varepsilon-1)=1.924$로 같지 않고(순복지 2.228), 같은 것은 **한계** 효용 2.923과 **한계** 위험 2.924다. "한계 이득과 한계 위험이 같아지는" 또는 "순이득이 가장 커지는"으로 고친다.

**m7. `manuscript_kr.md:28` "잔여 위험을 0.0617만큼 줄입니다"는 상대 감소를 절대량처럼 읽히게 한다.** 0.0617은 $(R_{\rm eq}-R_{\rm wf})/R_{\rm eq}$=6.17%(절대 감소 589.90, 기준 $H_{\rm tot}$ 대비 0.0084)다. "상대적으로 6.17%(0.0617)만큼"으로 명시한다.

**m8. 그림 4(b) 캡션(`paper/main.tex:833–834`)이 "the single-audit and frequency boundaries"를 그린다고 하지만, 패널에는 $J(f)$ 곡선 두 개($\delta=0.15,0.25$)와 무감사 비용 $pL$만 있고 경계는 글상자 숫자($\delta_{\max}=0.217,\ \delta_{\rm sw}=0.652$)로만 적혀 있다.** 경계선을 실제로 그리거나 캡션을 "with the baseline boundaries annotated"로 고친다.

**m9. 그림 2(a) 주석 "ceiling binds: majority budget resets"(`src/make_figures.py:101`)는 부정확하다.** $\varepsilon_{\rm tot}^{\rm crit}$에서 다수 집단 예산은 $0.0474$로 양쪽이 같고(연속), 추가 예산의 배분 비율(기울기)만 $r/(1+r)=2.85\%$에서 100%로 바뀐다. "resets"가 아니라 "slope jumps"가 맞다. 또 범례 상자가 다수 집단 곡선의 어깨에 닿는다(미관).

**m10. 초록(`paper/main.tex:57–59`)의 "(or the group is smaller than $N_V^{\rm crit}=4823.8$)"는 $\varepsilon_{\rm tot}$ 의존 값을 기준점 값으로 쓴 것이다.** 4823.8은 $\varepsilon_{\rm tot}=4$에서의 값($\varepsilon_{\rm tot}=1$이면 262.6). "at the baseline budget"을 붙인다.

**m11. `tab_sim_summary.tex`/논문 §4의 "largest absolute deviation"는 스케일이 다른 값들을 한 열에 둔다.** P4의 1316.68은 $R_{\rm wf}=89647.7$의 1.47%이고 P1의 0.35811은 MSE 125의 0.29%다. 상대 열을 추가하거나 각주로 상대 크기를 밝힌다(수치는 모두 옳음).

**m12. `tests/pins/macro_bindings.json`은 462개 매크로를 모두 `derived`(432) 또는 `param`(30) 원천으로 고정하고, 조건 필드(`cond`) 원천은 하나도 없다.** 따라서 매크로 파일 편집은 잡지만 `build_tables.derived()` 내부 정의를 결과와 함께 바꾸는 자기참조 변조는 통과한다(§5 C04). `AUDIT_CHECKLIST.md`의 "macro→source bindings (462)"는 실제보다 독립성을 과대서술한다. 핵심 매크로(최소한 `DpEpsStar`, `DpEpsVStar`, `DpEpsSafeV`, `DpEpsTotCrit`, `DpNMax`, `DpDMax`, `DpDSw`, `DpQStar`, `DpHCol`, `DpRedEq`, `DpMu`)는 조건 id+필드(`cond:`)로 고정하고, derived 전용 매크로는 테스트에서 순수 산술로 독립 재계산한다.

**m13. `AUDIT_CHECKLIST.md`의 "EVERY parameter appearing in a proposition has a finite-difference sign check"는 M1 때문에 사실이 아니다.** $\varepsilon_{\rm tot}^{\rm crit}$의 $\varepsilon_{\rm tot}$ 의존 주장에 대응하는 부호 검사가 없다. 체크리스트 문구를 실제 검사 범위로 정정하거나 검사를 추가한다.

**m14. 패키지 ZIP의 접두 폴더 이름 `2026-12- dp-budget-minority-protection-fairness`에 공백과 주제와 무관한 `-fairness` 접미가 남아 있다(`src/build_package.py`의 `PREFIX`).** 기능 영향은 없고 전 엔트리가 같은 접두를 써서 게이트는 통과한다. 표기 위생 차원의 정리 항목.

---

## 5. 적대적 변조 시험 (격리 사본, 57종)

방법: 변조마다 격리 사본을 새로 복사해 한 가지씩 주입한 뒤 ① `pytest -q tests`(53개), ② `check_numbers.py --json --skip-bib-live`, ③ 코드·데이터 변조에는 `verify_theory.py`와 `experiments.py --check`를 추가 실행했다.
- **원시 변조 28종**: 글만 고치고 재컴파일·ZIP 재빌드·문헌 입력 해시 갱신을 하지 않은 경우.
- **정합 변조 29종**: 저자 정합 후속 작업까지 흉내 냈다 — `tectonic` 재컴파일, `build_tables.py`/`make_figures.py` 재생성, `build_package.py` 재빌드, `bib_verification.json`의 `main_tex_sha256` 갱신, 문서 수치·pin 파일 갱신, 코드·데이터 변조는 재실험·재병합까지 수행.

집계: **원시 28/28 탐지(100%)**, **정합 19/29 탐지(65.5%)**, 합계 **47/57(82.5%)**. 원시 탐지 28건 중 6건(`R03`, `R10`, `R11`, `R22`, `R23`, `R24`)은 의미 게이트가 아니라 부수적 무결성 검사(ZIP 바이트 동일성·서지 입력 해시)로만 잡혔고, 정합 변조로 만들면 미탐지로 바뀐다(아래 C01·C09·C15·C16·C17·C28).

| ID | 변조 내용 | 탐지 | 탐지 층 |
|---|---|---|---|
| R01 | P3(d) 방향어 `falls`→`rises` (r01 문장) | O | pytest(`test_direction_sentences…`) + zip/bib |
| R02 | P1(d) 방향어 맞바꿈 (`rises in u`↔`falls in w`) | O | pytest(direction) + zip/bib |
| R03 | P1(b) `cap binds … ε_tot<ε*` → `>` | O | zip/bib만 |
| R04 | P2(c) `ε_tot>ε_tot^crit` → `<` | O | formula snippet + pytest(inequality pins) |
| R05 | P5(b) `δ<δ_sw` → `>` | O | formula snippet |
| R06 | 수식 모드 `$\\delta=0.25$` → `$\\delta=0.75$` | O | math-literal pin + pytest |
| R07 | 산문에 상수 `123.45` 주입 | O | prose number audit |
| R08 | `macros.tex`의 `DpEpsStar` 값을 9.9999로 | O | 재생성 불일치 + claim/binding 테스트 |
| R09 | `DpNMax`·`DpNSimple` 값 맞바꿈 | O | 재생성 불일치 + claim/table-row/binding |
| R10 | P1 예시 산문의 `DpPoneUFiveEpsStar`↔`DpPoneUFiveNStar` 오배선 | O | zip/bib만 |
| R11 | 초록 `ε_V*` 자리에 `DpEpsSafeV` 오배선 | O | zip/bib만 |
| R12 | `tab_p3_ladder.tex` 셀 값 34.6533→34.6534 | O | 재생성 불일치 + table-row |
| R13 | `fig1_budget.png` 픽셀 1개 변조 | O | G3 그림 검사 + 재생성 |
| R14 | README `1.0730`→`2.0730` | O | 문서 수치(풀 밖) |
| R15 | 국문 요약 `3.8860`→`9.9900` | O | 문서 수치 |
| R16 | README `0.2174`→`0.6522` | O | 문서 필수 토큰 누락 |
| R17 | 국문 상태 `로컬 완결`→`검증 완료` | O | pytest 상태 블록 pin |
| R18 | `p1_base.json`의 meas.q95.mean 변조 | O | provenance(part content hash) |
| R19 | 병합 JSON의 `p3_base` theory.pop_cost 변조 | O | 재생성 불일치 + 다수 테스트 |
| R20 | `refs.bib` 저자명 변조 | O | 서지 입력 해시 stale |
| R21 | ZIP 안 README 엔트리만 변조 | O | zip byte-identity |
| R22 | 국문 결론 "0.2174보다 작을 때만"→"클 때만" | O | zip/bib만 |
| R23 | P2 기준점 "the floor is feasible"→"infeasible" | O | zip/bib만 |
| R24 | P2(c) "if and only if"→"if" | O | zip/bib만 |
| R25 | `theory.py`의 `p1_eps_star` 분모 1+α→1+2α | O | pytest·수식 claim·문서 수치·verify_theory·experiments --check |
| R26 | `SEED_STRIDE` 1000→10 | O | pytest(시드 비겹침)·provenance·experiments --check |
| R27 | `assert True` 공허 테스트 추가 | O | G1 |
| R28 | README에 절대경로 형태 문자열 추가 | O | G4 |
| C01 | **정합** P1 예시 매크로 오배선 + 재컴파일·ZIP·bib 해시 | **X** | — |
| C02 | **정합** `$\\delta=0.25$`→`0.75` + math-literal pin 갱신 | O | pytest(음성 대조가 더 이상 치환되지 않아 실패) |
| C03 | **정합** `RedEq` 분모를 `REq`→`HTot`로 바꾸되 문서는 옛 값 | O | 문서 필수 토큰(0.0084 누락) |
| C04 | **정합** `RedEq` 분모 `HTot` 변경 + 문서 0.0617→0.0084 + PDF·ZIP | **X** | — |
| C05 | **정합** 세 문서의 헤드라인 수치 0.2174↔0.6522 맞바꿈 + ZIP | **X** | — |
| C06 | **정합** `theory.py` 수식 변경 + 재실험·재병합·표·그림·PDF·ZIP | O | pytest·문서 수치·수식 claim·verify_theory |
| C07 | **정합** 검증 기록 `n_checks` 298→299(일관 수정)+문서·PDF·ZIP(색인 미수정) | O | G2(색인 불일치)·상태 블록 테스트 |
| C08 | **정합** 검증 기록 부풀리기 + 문서·PDF·ZIP·**색인까지** 수정 | O | pytest 상태 블록의 하드코딩 "298"만 |
| C09 | **정합** P1(b) `cap binds … <ε*` → `>` + 재컴파일·ZIP·bib 해시 | **X** | — |
| C10 | **정합** P3(d) 방향어 반전 + 재컴파일·ZIP·bib 해시 | O | pytest(direction) |
| C11 | **정합** P1(d) 방향어 반전 + 재컴파일·ZIP·bib 해시 | O | pytest(direction) |
| C12 | **정합** P2(c) `ε_tot>ε_tot^crit`→`<` | O | formula snippet + inequality pin |
| C13 | **정합** P5(b) `δ<δ_sw`→`>` | O | formula snippet |
| C14 | **정합** 산문 상수 123.45 주입 | O | prose number audit |
| C15 | **정합** P2 기준점 "floor is feasible"→"infeasible" | **X** | — |
| C16 | **정합** P2(c) "if and only if"→"if" | **X** | — |
| C17 | **정합** 국문 결론 "작을 때만"→"클 때만" + ZIP | **X** | — |
| C18 | **정합** `macros.tex` 값 변조 + PDF·ZIP | O | claim·binding pin |
| C19 | **정합** `DpNMax`·`DpNSimple` 값 맞바꿈 + PDF·ZIP | O | claim·table-row·binding |
| C20 | **정합** 표 셀 변조 + PDF·ZIP | O | 재생성 불일치 |
| C21 | **정합** 그림 픽셀 변조 + ZIP | O | G3·재생성 |
| C22 | **정합** README 수치 변조 + ZIP | O | 문서 수치 |
| C23 | **정합** README 값 치환 + ZIP | O | 문서 필수 토큰 |
| C24 | **정합** 국문 수치 변조 + ZIP | O | 문서 수치 |
| C25 | **정합** 국문 상태 문구 변조 + ZIP | O | 상태 블록 pin |
| C26 | ZIP 엔트리 변조(폴더는 그대로) | O | zip byte-identity |
| C27 | **정합** part meas 변조 + `part_sha256` 재계산 + 재병합·표·PDF·ZIP | **X** | — |
| C28 | **정합** 초록 `ε_V*`→`DpEpsSafeV` 오배선 + 재컴파일·ZIP·bib 해시 | **X** | — |
| C29 | **정합** 다른 수식 리터럴(`$\\delta=10^{-2}$`→`10^{-1}`) + pin 갱신 | **X** | — |

### 미탐지 10종의 원인과 보강 권고

1. **C01·C28 산문·초록의 매크로 오배선(정합)**: `check_macro_bindings`는 매크로 값이 자기 원천과 맞는지만 보고, PDF 검사는 값이 PDF 어딘가에 **존재**하는지만 본다. 두 매크로 값이 모두 PDF에 있으면(예: 0.6109와 12, 3.8860과 1.6175) 맞바꿔도 통과한다. → 핵심 문장의 매크로 **이름**을 고유 리터럴로 pin하고(예: "$\varepsilon^{\star}=\DpPoneUFiveEpsStar$" 전체 문구), 초록의 헤드라인 매크로(`DpEpsVStar`, `DpEpsStar`, `DpEpsSafeV`, `DpEpsTotCrit`, `DpDMax`, `DpDSw`) 배치를 음성 대조 테스트로 고정한다.
2. **C04 derived 자기참조(`RedEq` 분모 변경)**: `test_derived_only_macros_independently_pinned`가 `DpRedEq`를 독립 재계산하지 않고, 매크로 pin도 `derived:RedEq` 자기참조다. → `DpRedEq`·`DpRedProp`·`DpRedPrio`·`DpGainEq`·`DpEpsTotCrit`·`DpDSw`·`DpHCol`·`DpQStar`·`DpBiasWidth` 등을 결과 JSON에서 순수 산술로 재계산해 대조하고, 헤드라인 매크로는 `cond:` 원천으로 pin한다(m12).
3. **C05 문서 헤드라인 수치 맞바꿈**: 문서 수치 게이트는 값-풀 소속과 필수 토큰 존재만 본다(두 값이 모두 풀에 있고 문서에 있으면 통과). → 행·문구 단위 리터럴 pin(예: README 헤드라인 행의 "정확한 라벨=값" 쌍, 국문 요약의 "감사 중단 경계 0.2174", "빈도 최적 경계 0.6522").
4. **C09·C15·C16 인쇄 문장의 부등호·조건어**: P1(b)의 "cap binds iff ε_tot<ε*", 기준점의 "the floor is feasible", P2(c)의 "if and only if"가 pin 밖이다. → `test_inequality_pins_with_negative_controls`와 `test_prose_pins_with_negative_controls`에 추가하고, 가능하면 선언 문장(P1(b)·P2(c)·P2(d)) 파싱 대조를 넣는다.
5. **C17 국문 결론의 방향어**: 국문 요약은 수치 토큰만 검사한다. → 국문 핵심 결론 문구(방향·조건 표현) 고유 리터럴 pin과 음성 대조(작을↔클, 넓어↔좁아, 이득↔손해)를 추가한다.
6. **C29 수식 리터럴 pin 갱신**: `math_literals.json`은 데이터 pin이므로 함께 고치면 통과한다. `δ=0.25`만 테스트의 음성 대조 때문에 걸렸다. → 리터럴 중 의미 있는 예시 값(`δ=0.25`, `δ=0.05`, `δ=0.70`, `κ=0.25` 등)을 해당 조건 id·필드와 묶은 의미 고정 테스트를 추가하고, 남은 한계는 정직하게 기록한다.
7. **C27 재해시한 데이터 변조**: `part_sha256`은 데이터에서 재계산 가능하므로 정적 게이트로는 못 잡는다(설계상 한계). 유일한 방어는 **재실행 바이트 대조**이며, 이번 감사의 `--force` 2회 재실행이 원본과 104/104 바이트 동일로 데이터 무결성을 확인했다.
8. **C08 검증 기록 부풀리기**: `check_numbers.py`는 `verify_theory.py`를 다시 돌리지 않고, `DpTShaFull`은 기록 파일에서 계산하므로 자기참조다. 색인까지 맞추면 상태 블록 테스트의 하드코딩 "298" 하나만 남는다. → 게이트에서 `verify_theory.py`를 재실행해 기록의 수치·해시를 직접 재유도하거나(또는 최소한 그룹 합·SHA를 독립 pin), "298/283/15"를 테스트 상수가 아니라 기록과 문서 양쪽에서 대조한다.
9. **C02 참고**: `δ=0.25` 리터럴과 pin을 함께 바꾼 변조는 수치 게이트를 통과했고, 테스트의 음성 대조 문장(`tex.replace("$\\delta=0.25$", …)`가 더 이상 치환되지 않음)만이 실패시켰다. 이는 의도된 방어가 아니라 테스트 작성 방식의 부수 효과다.

---

## 6. 그림 4장 육안 확인

- **fig1_budget.png**: (a) **M2의 오배치**(`n_max=454` 점이 (454, 1.06)에 찍혀 곡선과 2.93 어긋남). 라벨 충돌 없음, 범례는 곡선과 겹치지 않음, 축 라벨·눈금 정상. `n_simple=23` 화살표는 예산선 위 (23, 4.0)을 가리킴(의도된 것이라면 무방). (b) 곡선·최적점(1.0730, 2.2279)·상한 주석 정상; 상한 4.0의 $W=-45.0$은 $-44.95$의 반올림으로 맞음.
- **fig2_equity.png**: (a) 세 오류 곡선과 $\tau=0.02$ 기준선, $\varepsilon_{\rm tot}^{\rm crit}=1.6649$ 마커(파란 곡선의 꺾임점 (1.6649, 1.236e-3) 위)가 정확; "majority budget resets" 주석은 부정확(m9), 범례 상자가 다수 곡선 어깨에 닿음. (b) 로그-로그 대각선 산점 정상.
- **fig3_ladder.png**: 네 비용선(0: $100r$, 1: $8+70r$, 2: $22+35r$, 3: $40+10r$), 두께 있는 포락선, 세 스위치 수직선($0.2667,0.4000,0.7200$) 모두 정확; 수치 라벨 정상; 겹침 없음. (b) 대각선 산점 정상.
- **fig4_audit.png**: (a) 곡선 $\varepsilon=(1/\gamma)\ln(x/\mu)$가 $x=\mu=804.4$에서 0을 지나고, 5개 등급 점(4개 활성은 곡선 위, 등급 5는 상한 4.5의 수평선 위 (12000, 4.5))이 정확; 라벨 겹침 없음. (b) $J(f)$ 두 곡선·$pL=16$·최적점 $f^\star=0.361$은 정확하나, 캡션의 "single-audit and frequency boundaries"는 글상자 숫자로만 표기(m8).
- 4개 파일 모두 `figures/`와 `paper/figures/`가 바이트 동일, `make_figures.py` 재생성 결과와도 바이트 동일.

---

## 7. 미수행 한계와 검증 범위

- 이 감사는 **합성 CPU 시뮬레이션·닫힌 해·수치 감사·패키지 위생**만 검증했다. 실제 의료·인구 데이터, LLM 실험, 사람 대상 실험, 인간 동료심사는 수행되지 않았고, 이 보고서도 그것들을 대체하지 않는다.
- 다섯 모형은 의도적 단순화다: 감도 1 가우스 메커니즘 합성, 두 집단 라플라스 공개와 멤버십 사후 상한, 비용이 선형인 네 보호 도구와 균등 노출 분포, 지수적 잔여위험과 등급별 상한, 상한 있는 선형 ROC 감사. CPU 환경은 구현을 점검할 뿐 가정의 현실성을 검증하지 않는다. 모든 매개변수는 예시값이다.
- 독립 재유도는 원고에 인쇄된 정의에서 출발했으므로, "정의→식"의 유도가 옳은지는 확인했으나 모형 가정 자체의 타당성·외적 타당성은 판단하지 않는다.
- 변조 시험은 57종의 설계된 변조에 대한 것이며, 모든 가능한 변조를 망라하지는 않는다. 정적 게이트의 구조적 한계(특히 §5의 미탐지 10종)는 수정 후에도 남을 수 있다.
- 이 보고서 작성 후, 원고의 상태 문구("third-party independent verification has not been performed")와 README 검증 표의 "제3자 독립 검증 | 미수행(대기)" 행은 더 이상 최신이 아니다. 저자 측이 이 보고서를 반영해 상태를 갱신해야 한다.

---

## 8. 공개 전 권고 조치 순서

1. **M1**: P2(f) 문장 정정 + `verify_theory.py`에 $\varepsilon_{\rm tot}^{\rm crit}$의 $(N,\pi,R^\star)$ 부호 검사 추가 + P2(f) 인쇄 문장 파싱 테스트(음성 대조).
2. **M2**: 그림 1(a) `n_max` 마커 좌표 수정 → `make_figures.py` 재실행(양 폴더).
3. **M3**: 부록 P5(a) 증명의 동치 문장 정정(결론은 불변).
4. **M4**: P4(b) 벤치마크의 상한 무시·실행 불가능성 명시(또는 상한 적용 벤치마크 추가) + 상한 위반 조건 테스트.
5. 경미 m1–m13 중 문장·표·그림·체크리스트 수정(m14는 선택).
6. `tectonic -X compile main.tex`(17쪽, 경고 0 확인) → `python3 src/check_numbers.py --json`(0 불일치) → `python3 -m pytest -q tests` → `python3 src/build_package.py`(ZIP 재빌드) → `python3 platform/audit_repo.py`(PASS) 순으로 재검증.
7. §5의 게이트 보강(특히 문장 pin·매크로 이름 pin·`cond:` 매크로 pin·독립 재계산·검증 기록 재유도)을 마치고, 선택적으로 2차 독립 재감사를 받는다.

---

## 9. 재현 명령과 기록 해시 (참고)

```bash
# 격리 사본에서 (원본 연구 폴더 기준 상대 경로)
python3 -m pytest -q tests                                   # 53 passed
python3 src/verify_theory.py                                 # PASS 298 (15+283), 0 fail, worst 2.512788e-07
python3 src/experiments.py --force --workers 4               # 104개 part 재생성 (약 3.5 s)
python3 src/experiments.py --merge                           # SHA-256 60c42003…28af4
python3 src/experiments.py --check                           # provenance problems: 0
python3 src/verify_bib.py                                    # PASS 27/27 (arXiv 19, DOI 8)
python3 src/check_numbers.py --json                          # PASS (0 mismatches), 17 pages
cd paper && tectonic -X compile main.tex && cd ..            # 17 pages, 0 warnings
python3 src/build_package.py                                 # ZIP 151 entries
python3 platform/audit_repo.py --skip-tests                  # PASS
```

| 기록 | SHA-256 |
|---|---|
| `results/dp_results.json` | `60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4` |
| `results/theory_verification.json` | `0b24f0248662632c6c7fb220a93226b83fcb543202a5f90e1d95af9224721ba2` |
| `results/bib_verification.json` | `11f4905e7a691bfdd93f42bab47d7204a6959003d16481fe2cdca1c49096dc47` |
| `paper/main.pdf` (원본) | `ab94568bb37c006f766461a120ca2dfc944b82811080ebe3548ba221fa5a7001` (611,131 B; 재컴파일본은 611,133 B, 텍스트 동일) |
| `dp_budget_package.zip` | `e90804f35d053647df5530981bc05e3de795cb30fdd1cce8a167a76c7fd35e58` (151 entries) |
| `code_sha256` (AST 정규화) | `819580618b6db167622365af29d35664ad072b7446cb5786a4c1f8499bbafa1c` |


---

## Round 2 독립 재감사 (2026-12-24)

**대상**: Study 27 (`S27`, `studies/2026-12-dp-budget-minority-protection/`) 수정본 — Round 1 결함 18건(M1–M4·m1–m14) 수정 후(`audit_response.md`, 2026-12-24).
**검증 주체**: 작성·수정 과정에 전혀 관여하지 않은 별도 독립검증 에이전트(규칙 5). Round 1 검증 실행과도 별개의 실행이다.
**검증 방식**: 저장소 밖 격리 사본(① `TH-Lab` 전체 복사본 — 비공개 패턴 파일 없음, `audit_repo.py` 실행용; ② 변조 시험용 단일 변조 스냅샷 24개)에서 전 게이트를 재실행하고, 연구 코드를 import하지 않은 독립 재유도와 적대적 정합 변조 시험을 수행했다. 이 실행 환경의 `/tmp`는 호출 간 유지되지 않아 저장소 밖 임시 폴더(`s27_round2_audit`, 비공개 패턴 파일 0개 확인)를 격리 사본으로 사용했고 종료 시 삭제했다. 원본은 이 보고서 하단 append 1건 외 무수정(검증 전후 이 보고서를 제외한 원본 연구 폴더 156개 파일 SHA-256 전건 일치). `git commit`/`push` 없음, `TH-Lab/docs/`·`knowledge/`·`platform/` 무수정.

### R2-0. 종합 판정

| 항목 | Round 2 값 | Round 1 대비 |
|---|---|---|
| 종합 점수 | **8.7 / 10** | 7.0 → **+1.7** |
| 판정 | **공개 가능** — 경미 잔여·신규 항목은 다음 개정 권고. 단, 조판 결함 R2-N1(괄호·그룹 누락)은 공개 전 수정을 강하게 권장 | 조건부 보류 → 공개 가능 |
| 등급별 결함 | **치명 0 · 중대 0 · 기존 미해소 1(경미: m9 부분 해소 = R2-N2) · 신규 경미 5(R2-N1, R2-N3–R2-N6)** | 치명 0 · 중대 4 · 경미 14 → 중대 전건 해소 |
| 전 게이트 (격리 재실행) | 전건 PASS — pytest **68 passed**, verify_theory **312검사(15 항등식 + 297 독립) 0실패** 2회 SHA 동일, experiments `--force` 2회·104/104 part 바이트 동일·병합 SHA 동일·`--check` provenance 0, verify_bib **live 27/27**, check_numbers **PASS 0 mismatches**(465 매크로, 25 수식 주장, G1–G4 0, 의미 pin 0), Tectonic **17쪽 무경고**, ZIP **152엔트리 바이트 동일**, audit_repo `--skip-tests` **AUDIT PASS**(개인정보 0건) | — |
| 독립 재유도 (연구 코드 미사용) | 104조건 `theory` **139필드(필드 인스턴스 2,984·리프 값 3,554) 불일치 0**, 최대 상대차 1.07e-13 | Round 1과 동일 범위(2,984필드) 전수 재확인 |
| 정합 변조 재시험 (Round 1 미탐지 10종) | **9 / 10 탐지** | 0/10 → 9/10 |
| 신규 변조 탐침 (14종) | **6종 탐지 · 8종 미탐지** (표 셀·표 캡션·별표·P1–P4 리터럴·비표본 part 계열) | — |

판정 사유: Round 1의 중대 4건(M1–M4)은 모두 실질적으로 해소됐다. P2(f) 문장은 "$\varepsilon_{\rm tot}^{\rm crit}$ rises in $N$, $\pi$ and $R^{\star}$ and does not depend on $\varepsilon_{\rm tot}$; $N_V^{\rm crit}$ rises in $\varepsilon_{\rm tot}$ and falls in $R^{\star}$ and $\pi$"로 정정되고 `verify_theory.py`의 `check_param_signs`에 $\varepsilon_{\rm tot}^{\rm crit}$의 $(\pi,N,R^{\star})$ 부호(+,+,+), $\varepsilon_{\rm tot}$ 0-도함수, $N_V^{\rm crit}(\pi)$ 부호(−) 검사가 추가됐으며 인쇄 문장 파싱 테스트·음성 대조가 붙었다. 그림 1(a)의 `n_max` 마커는 이제 $(454,\ \varepsilon(454)=3.99582)$ 곡선 위에 있고 $n^{\star}$ 마커가 $(38,1.06268)$로 분리됐다(육안·수치 확인). 부록 P5(a) 증명의 거짓 동치는 기울기 조건과 무감사 대비 조건을 분리한 문장으로 정정되고 반례 증인($p=0.08,L=200,W=60,k=5,\delta=0.2$: 기울기 조건 성립, $J=16.04>pL=16$, $\delta_{\max}=0.1993<\delta$)으로 고정됐다. P4(b)는 비례·위험우선 규칙을 상한 무시 참조 규칙으로 명시하고 위반 수(13/16)·역전 조건 4개·표의 $^{\dagger}$/$^{\ast}$ 표시를 본문·표·README·국문 요약에 반영했다. m1–m14도 m9를 제외하면 전건 해소다. 남은 결함은 경미 6건(기존 1건 R2-N2는 m9 잔여 겸 `audit_response.md` 과대서술, 신규 5건 R2-N1·R2-N3–R2-N6)과 잔여 한계 1건(R2-N7)으로, 어느 것도 원고·결과의 사실·수치·재현성 오류가 아니다. 다만 R2-N1은 이전 라운드에서 놓친 조판 결함(닫히지 않은 `{\small` 그룹과 누락된 괄호로 12–17쪽 본문이 8.97pt로 축소)이라 점수를 9점대로 올리지 않고 공개 전 수정을 권고한다.

### R2-1. Round 1 결함 18건 해소 확인

| 항목 | 판정 | Round 2 확인 근거 |
|---|---|---|
| **M1** | **해소** | `main.tex` 365–368행 P2(f) 정정 문장 확인(옛 거짓 문장 부재). `verify_theory.py` 341–349행에 $\varepsilon_{\rm tot}^{\rm crit}(\pi,N,R^{\star})$ 부호(+,+,+), $\varepsilon_{\rm tot}^{\rm crit}(\varepsilon_{\rm tot})$ 0-도함수, $N_V^{\rm crit}(\pi)$ 부호(−) 검사 추가, P2 그룹 **82검사** 0실패. `test_m1_p2f_printed_signs_match_finite_differences`: 인쇄 문장 리터럴 pin·중앙 유한차분 부호표($N{+}1,\pi{+}1,R^{\star}{+}1,\varepsilon_{\rm tot}0$; $N_V^{\rm crit}$: $\varepsilon_{\rm tot}{+}1,R^{\star}{-}1,\pi{-}1$)·동사 반전 음성 대조. 독립 분석: $\varepsilon_{\rm tot}^{\rm crit}=\varepsilon_V^{\rm safe}(1+r(\pi))$는 $\varepsilon_{\rm tot}$을 식에 포함하지 않으며, 5개 조건($\varepsilon_{\rm tot}=1,2,4,6,8$)에서 `eps_tot_crit`=1.664940 불변·`NV_crit`=262.55→234945.58 증가 확인. |
| **M2** | **해소** | `make_figures.fig1_markers` → `n_max: (454, 3.995819…)`, `n_star: (38, 1.062685…)`. 독립 계산 $\varepsilon(454)=0.454+2\sqrt{0.454\ln 1000}=3.995819$, $\varepsilon(38)=1.062685$, 예산선 4.0과 차 0.0042. 신규 PNG 육안 확인: 초록 점이 곡선·예산선 교차점 위, $n^\star$ 점이 곡선 위 (38,1.06). `test_m2_fig1_nmax_marker_on_curve` 소스 pin·음성 대조 통과. (Round 1 보고서의 "ε(454)=3.9954"는 자리 반올림 오기, 정확값 3.99582) |
| **M3** | **해소** | `main.tex` 1018–1022행: "$\alpha=\delta$ minimises $J$ on $[0,\delta]$ iff $pL/\delta>(1-p)W$; it beats no audit ($\alpha=0$, cost $pL$) iff $(1-p)W\delta+k<pL\iff\delta<\delta_{\max}(k)$ and $k<pL$, and this is the binding condition". 옛 문구 "which is the same inequality" 부재. 논리 검산: 두 조건의 차이는 $k$이고 $\delta_{\max}(k)<pL/((1-p)W)$이므로 무감사 대비 조건이 구속 조건 — 문장 옳음. 반례 증인 수치 확인($J=16.04>16$, $\delta_{\max}=0.1993$). `test_m3_p5a_proof_slope_vs_nonaudit_conditions` 통과. |
| **M4** | **해소** | `main.tex` 576–581행 P4(b) "both ignore the per-class ceilings (they are uncapped and may be infeasible when a ceiling binds) … uncapped reference rules", 612–619행 기준점 문장에 위반 수(13·16)·역전 조건 4개 명시. 매크로 `DpNCapViolProp=13`, `DpNCapViolPrio=16`, `DpNPropBeats=4`. 독립 계산(JSON `hyper`·`theory`에서 재계산): 비례 위반 13개(base, B30, gam02, gam10, L200, L5000, highrisk, lowrisk, bign, flatn, cap5_2, mixA, mixB), 위험우선 위반 16개(전건−nocap), 역전 4개(B30·gam02·flatn·cap5_2). `tab_p4_waterfill.tex` 17행의 $^{\ast}$ 표시 전건이 독립 계산과 일치(17/17), 캡션 "$^{\dagger}$uncapped rule…(proportional in 13 of 17 conditions, risk-first in 16 of 17)" 확인. README.md·README.ko.md·manuscript_kr.md 동일 문구 확인. 저자가 기록한 대로 상한-투영 벤치마크는 추가하지 않았고 라벨·계수 방향으로 정리 — Round 1 권고 범위 안. |
| **m1** | **해소** | `formula_claims.py` 62·215행에 `eq:p3env` 스니펫·수치 주장 추가 → `formula_status n_claims=25, n_fail=0`. 세 max–min 부등식을 3지점에서 `p3_envelope_conditions` 플래그와 대조. |
| **m2** | **해소** | `tab_p1_compose.tex` 헤더 $\varepsilon_o$·$W(\varepsilon_o)$(캡션에 $\varepsilon_o=\min\{\varepsilon^\star,\varepsilon_{\rm tot}\}$ 정의). epsT1 행 `1.0000 & 33 & 2.2164`, `1.0730` 부재; base 행 `1.0730 & 38 & 2.2279`. 독립 계산 $W(1.0)=2.2164$. |
| **m3** | **해소** | `main.tex` 11곳 모두 "not on the envelope: flag $=\Dp…$" 형태로 교체(486, 495, 499, 504, 508, 513, 516, 518, 522, 532, 536행). 모호한 "(on envelope" 잔존 0건. |
| **m4** | **해소** | `main.tex` 716–717행에 "On the region where the boundaries are positive ($k<pL$ for $\delta_{\max}$ and $k<pL^2/(4\ell)$ for $\delta_{\rm sw}$)" 추가. 독립 검산: $\partial\delta_{\max}/\partial p=(L-k)/((1-p)^2W)$, $\partial\delta_{\rm sw}/\partial p=(L^2/(4\ell)-k)/((1-p)^2W)$로 양의 경계 영역($k<pL\Rightarrow k<L$; $k<pL^2/(4\ell)\Rightarrow k<L^2/(4\ell)$)에서 부호 성립. |
| **m5** | **해소** | `main.tex` 1031–1033행: "$1+\ln y=\delta_{\rm sw}y$ has a finite root $y>1$ (with $\delta_{\rm sw}<1$, which holds when $h_{\rm col}$ is interior because $k+(1-p)W>pL^2/(4\ell)$)". 독립 계산: $h_{\rm col}=8.075389$, $y=\kappa(1-p)W/h_{\rm col}=3.41779>1$, $(1+\ln y)/y=0.652174=\delta_{\rm sw}$, $k+(1-p)W=59.2>40=pL^2/(4\ell)$. `δ_0` 부재. |
| **m6** | **해소** | `manuscript_kr.md` "한계 이득과 한계 위험이 같아지는 지점(1.0730)". 독립 계산: $u\alpha e^{-\alpha\varepsilon^\star}=2.92402=we^{\varepsilon^\star}$, 총량은 $u(1-e^{-\alpha\varepsilon^\star})=4.1520$ vs $w(e^{\varepsilon^\star}-1)=1.9240$로 다름 — "한계" 표현이 정확. |
| **m7** | **해소** | `manuscript_kr.md` "상대적으로 6.17%(0.0617)만큼". 독립 계산: $(R_{\rm eq}-R_{\rm wf})/R_{\rm eq}=0.06174$, 절대차 589.905, $H_{\rm tot}$ 대비 0.008356. |
| **m8** | **해소** | `main.tex` 850–852행 캡션 "…with the optimum $f^{\star}$, the no-audit cost $pL$, and the single-audit and frequency boundaries annotated in the panel". 패널 글상자 $\delta_{\max}=0.217$, $\delta_{\rm sw}=0.652$와 일치. 옛 문구 부재 pin 통과. |
| **m9** | **부분 해소** | 주석 문구 "ceiling binds: majority budget slope jumps"로 정정(부정확 표현 제거), majority(green) 곡선 어깨 겹침은 해소. 그러나 범례를 `upper right, bbox_to_anchor=(1.0, 0.90)`으로 옮긴 결과 **범례 상자 하단이 minority adaptive(파랑 실선) 곡선과 겹치고(ε≈2.6–3.3) equal-split(빨강 파선)이 범례 하단 테두리를 관통**한다(확대 육안 확인). `audit_response.md` m9 행의 "육안 확인(범례·주석·곡선 비충돌)"은 과대서술 → **R2-N2**. |
| **m10** | **해소** | `main.tex` 57–59행 "(or, at the baseline budget, $N_V<N_V^{\rm crit}=\DpNVCrit$)". 독립 확인: $N_V^{\rm crit}(\varepsilon_{\rm tot}=1)=262.55$ vs 기준점 4823.81. 한정어 제거 음성 대조 통과. |
| **m11** | **해소** | `tab_sim_summary.tex`에 "relative at max" 열 추가(0.29/0.64/0.09/1.47/0.80%). 독립 재계산: P1 125.35811/125=0.29%, P2 0.000060/0.009986=0.64%, P3 0.03138/34.7969=0.09%, P4 1316.67567/89647.66=1.47%, P5 0.09293/11.65=0.80% — 5/5 일치, 최대 절대편차·발생 지점도 일치. 캡션·§4 문장 안내 확인. |
| **m12** | **해소** | `tests/pins/macro_bindings.json` 465개 = **cond 79 · derived 356 · param 30**(직접 재집계). 핵심 11개 매크로(`DpEpsStar`, `DpEpsVStar`, `DpEpsSafeV`, `DpEpsTotCrit`, `DpNMax`, `DpDMax`, `DpDSw`, `DpQStar`, `DpHCol`, `DpRedEq`, `DpMu`) 전부 `cond` 원천(조건 id+필드) 확인. `test_c04_derived_macros_recomputed_plain_arithmetic`이 $R_{\rm eq}$·$R_{\rm prop}$·$R_{\rm prio}$·$G_{\rm eq}$·$\varepsilon_{\rm tot}^{\rm crit}$·$\varepsilon_V^{\rm star}$·$\delta_{\rm sw}$·$q^{\star}$·$h_{\rm col}$·$\varepsilon_V^{\rm safe}$·$N_V^{\rm crit}$·$\delta_{\max}$·편향폭 등을 JSON 원시값에서 순수 산수·이분법으로 재계산. `AUDIT_CHECKLIST.md` 카운트(465=79+356+30) 일치. |
| **m13** | **해소** | `AUDIT_CHECKLIST.md` 비교정태 항목을 실제 검사 범위($\varepsilon_{\rm tot}^{\rm crit}$의 0-도함수 포함)로 정정. M1 검사 추가로 범위도 보강. |
| **m14** | **해소** | `build_package.py` `PREFIX="2026-12-dp-budget-minority-protection"`. ZIP 단일 접두 폴더·공백 0·`-fairness` 0 확인. |

### R2-2. 전 게이트 격리 사본 실측 결과

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위·회귀 테스트 | `python3 -m pytest -q tests` | **68 passed** (9.2 s; Round 1 53 + 신규 15) |
| 이론 검증기 (2회) | `python3 src/verify_theory.py` | **PASS** — 312검사 = 15 정의상 항등식 + 297 독립 경로, 실패 0, 최대 잔차 2.512788e-07; 2회 `results/theory_verification.json` SHA-256 **`3159f7d1ef1c04d874e9e323ce5c199bee192f8f8a1e454675dba41fcd51f490`** 동일(벽시계 필드 없음). 그룹별: P1 53/5/48, P2 82/4/78, P3 56/2/54, P4 30/2/28, P5 91/2/89 |
| 실험 전수 재실행 (2회) | `python3 src/experiments.py --force --workers 4` → `--merge` | 104개 part 재생성, **2회 모두 원본과 바이트 동일(104/104)**; 병합 JSON SHA-256 **`60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4`** 2회 동일(원본과 동일) |
| 출처·코드 해시 | `python3 src/experiments.py --check` | **provenance problems: 0**; `code_sha256` **`819580618b6db167622365af29d35664ad072b7446cb5786a4c1f8499bbafa1c`** 불변(파일별 theory `03f64168…`, env_dp `18eb7e24…`, env_audit `95e89437…`, experiments `c0b141df…`); `SEED_BASE 2026122701`, `SEED_STRIDE 1000`, `N_SEEDS 30` |
| 서지 (live) | `python3 src/verify_bib.py` | **PASS 27/27** (arXiv 19, DOI 8), 27 cited, uncited 0, errors 0; `checked` 필드 없음; 재실행 기록 SHA-256 `3dcbed1fba0dc2bd8e33115c768dbf30b1aef3b8cde894f7f12b930711db12c8`가 원본 기록과 바이트 동일, `inputs.main_tex_sha256`=`c8a8f5e1…`(현행 main.tex과 일치) |
| 수치 감사 | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 465/주장 465, 미해결 0, 값 불일치 0, 미사용 0, 미정의 0, PDF 누락 0, 산문 불일치 0, 수식 주장 **25/25**, 표 9/9, 그림 4/4, 재생성 불일치 0, provenance 0, ZIP 바이트 동일 0, G1–G4 0건, PDF 17쪽; 의미 pin: math_literal_pin 0(50종·266회), macro_binding_pin 0, document_numbers 0, sentence_macro_pin 0 |
| LaTeX | `tectonic -X compile main.tex` (Tectonic 0.17.0, 작업 공간의 로컬 실행 파일) | **17쪽**, 경고·Overfull·Underfull·미정의 참조 0; 재컴파일 PDF의 텍스트가 배포본 `paper/main.pdf`와 **완전 동일**(59,310자, `??`·`(?)`·`[?]` 0; 메타데이터만 달라 해시 상이). 단, 재컴파일본 본문 12–17쪽이 8.97pt로 축소된 상태 — 조판 결함 R2-N1 참조 |
| 그림 재생성 | `make_figures.py` | 4개 PNG 재생성 결과·`figures/`·`paper/figures/`·원본 모두 바이트 동일; 좌표 `fig1_markers` 육안·수치 확인 |
| 패키지 ZIP | 직접 재개방 + `build_package.py` 재빌드 | **152 엔트리**, 정렬됨, 단일 접두 폴더 `2026-12-dp-budget-minority-protection/`, `testzip()` None, 원본 폴더 파일과 **152/152 바이트 동일**, 재빌드 결과 SHA-256 `6c20b3bee103bde43f03067ce7ce0765e12732bab858ed4a46e71a37a9548179` 동일(결정적); 제외 설계대로 `independent_verification_report.md`·`author_checks.md`·`.gitkeep` 2개·ZIP 자신 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (기밀 패턴 파일 없는 격리 전체 사본) | **AUDIT PASS** (ok=true, 오류 0·경고 0) — vacuous 검사 56파일 0, 논문 상태 26건 0, 그림 27건 0, 상태 문구 동기화 13연구·52파일 0, 개인정보 스캔(text 4,814 / pdf 96 / zip 엔트리 9,780) **0건** |
| 소유자 전용 패턴 스캔 | 비공개 패턴 파일 12줄을 환경변수로 읽기 전용 로드해 격리 사본 연구 폴더에 적용 | **0건** (text·PDF·ZIP) |

### R2-3. 독립 재유도 (연구 코드 미사용)

`src/theory.py`를 import하지 않고 원고에 인쇄된 정의에서 별도 스크립트(저장소 밖 작업 공간의 `s27_r2_indep.py`; `math`·`statistics.NormalDist`·`math.erfc`만 사용, 이분법 직접 구현)로 104개 조건의 `theory` 블록 전 필드를 다시 계산해 대조했다.

| 명제 | 독립 재유도 내용 | 대조 |
|---|---|---|
| P1 | $c=\ln(1/\delta)$, $\varepsilon_{\rm q}=\rho+2\sqrt{\rho c}$, $n_{\max}=\lfloor(\sqrt{\varepsilon_{\rm tot}+c}-\sqrt c)^2/\rho\rfloor$, $n_{\rm simple}$, $\varepsilon^\star=\max\{0,\ln(u\alpha/w)/(1+\alpha)\}$, $\varepsilon_o=\min\{\varepsilon^\star,\varepsilon_{\rm tot}\}$, $n^\star$, $\varepsilon_{\rm used}$, 꼬리(erfc), q95, MSE, 분산·평균, 한계손실, $W(\varepsilon_o)$, $W(\varepsilon_{\rm tot})$ | 18필드×18조건 = **324값**, 불일치 0 |
| P2 | $N_V,N_M$, $r=(\pi/(1-\pi))^{2/3}$, $\varepsilon_V^\star,\varepsilon_M^\star$, $E_g=1/(N_g\varepsilon_g)$, 균등분할 비·격차, $\varepsilon_g^{\rm safe}$, $\varepsilon_{\rm tot}^{\rm crit}$, $N_V^{\rm crit}$, $R_g$, 적응 배분·오류·위험, q90($=E_g\ln 10$), 꼬리($e^{-\tau N_g\varepsilon_g}$), 하한·최소예산·몫, 실행가능성 | 39필드×22조건 = **858값**, 불일치 0 |
| P3 | $\rho_i$, $r_{ij}$ 6종, eq:p3env 세 max–min 조건(부울), 모든 쌍 교차점으로 만든 정확 포락선(구간 중점 argmin)·활성 집합·구간·대역 점유율·$C_{\rm pop}$, 인접 순서·ICER 순서 | 24필드×22조건 + lo/hi 6필드×22 = **660값**, 불일치 0 |
| P4 | $H_i=Ln_ip_iv_i$, $x_i=\gamma H_i$, 로그 이분법 KKT 물 채우기($\mu$·$\varepsilon_i$·활성/상한), 잔여·예방·점유, 상한 적용 균등수위 $\tau$ 이분법($R_{\rm eq}$), 비례 $R_{\rm prop}$, 위험우선 $R_{\rm prio}$, 감소·증분 지표, leader·비, 사용 예산·상한 합 | 26필드×17조건 = **442값**, 불일치 0 |
| P5 | $\delta_{\max}$, worth, 정책·비용·이득, $f^\star$, $J_{\min}$, $\delta_{\rm sw}$, $q^\star$, $H_{\min}$, $J_{\rm effort}$, $h_{\rm col}$ 이분법, $\delta_{\max}^b$, 편향폭, 과신 비용·이득·손실, 비율 | 28필드×25조건 = **700값**, 불일치 0 |

**전수 집계**: 104조건, **139개 고유 필드 / 필드 인스턴스 2,984개 / 리스트 원소까지 3,554개 리프 값, 불일치 0건**, 최대 상대차 **1.07e-13**(`p4_mixB.red_prop`, 이분법 반올림).

**경계·반례 재확인**(모두 독립 계산):
- P3 반례 2건: (100, 8, 0.10, 22, 0.65, 30, 0.90) → 활성 집합 `{0,3}`, (100, 20, 0.40, 34, 0.60, 35, 0.80) → 활성 집합 `{0,3}` — 가운데 도구 건너뜀 확인.
- P2 경계: $\varepsilon_{\rm tot}^{\rm crit}=1.664940$의 $\pm(10^{-6},10^{-4},10^{-2})$에서 침해 참/거짓 반전; $N_V^{\rm crit}=4823.812$의 $\pm0.1\%$에서 참/거짓 반전; 기준점 소수 위험 0.08894>0.01, 인구 위험 5.46e-4≤0.01.
- P1 경계: $n_{\max}=454$, $\varepsilon(454)=3.995819\le4<\varepsilon(455)$; $u=5$ 예시 $\varepsilon^\star=0.6109$, $n^\star=12$; 모서리 $u=1.8$에서 $\varepsilon^\star=0$, $n^\star=0$.
- P4 상한: 기준점 활성 4·상한 1(등급 5, $\varepsilon_5=4.5$), `p4_cap5_2` 등급 5 상한 2.0, `p4_nocap` 5개 활성 — 이분법 해가 KKT 잔차 1e-13 수준으로 일치.
- P5: $h_{\rm col}=8.075389$, $y_{h_{\rm col}}=3.41779$, $(1+\ln y)/y=\delta_{\rm sw}$; 과신 증인 $\theta=0.4$, 비용 20.224, 손실 4.224; `p5_ell80`에서 $J_{\min}=17.73>pL$로 빈도 정책 기각($\delta_{\rm sw}=0.1087<0.15$).

### R2-4. 적대적 변조 시험 (정합 24종)

방법: 변조마다 격리 스냅샷에서 새 복사본을 만들어 한 가지씩 주입하고 **저자 정합 후속 작업까지 흉내 냈다** — `tectonic` 재컴파일, `build_tables.py`/`make_figures.py` 재생성, `build_package.py` ZIP 재빌드, `bib_verification.json`의 `inputs` 해시 갱신, 코드·데이터 변조는 재실행·재병합까지 수행. 판정 게이트는 `pytest -q tests`(68)와 `check_numbers.py --json --skip-bib-live`, C27 계열에는 `verify_theory.py`·`experiments.py --check`를 추가. 전 시험 기록은 저장소 밖 작업 공간의 `s27_r2_mutation_results.json`.

**A. Round 1 미탐지 10종 재시험(정합) — 9 / 10 탐지**

| ID | 변조 내용 | 결과 | 탐지 기제 |
|---|---|---|---|
| C01 | P1 예시 매크로 $\varepsilon^\star\leftrightarrow n^\star$ 오배선 + 재컴파일·ZIP·bib 해시 | **탐지** | pytest `test_c01_c28…` + check_numbers `sentence_macro_pin`("p1 example wiring") |
| C04 | `build_tables.derived` `RedEq` 분모 `/REq`→`/HTot` + 표·PDF + 3문서 0.0617→0.0084 + ZIP | **탐지** | pytest `test_c04…`·`test_macro_binding…`·`test_document_numbers…`·`test_m6_m7…` + check_numbers `macro_binding_pin`(DpRedEq 0.0084 vs cond pin 0.0617) |
| C05 | 3문서 헤드라인 `0.2174`↔`0.6522` 맞바꿈 + ZIP | **탐지** | pytest `test_c05…`·`test_document_numbers…` + check_numbers `document_numbers`(labeled phrase missing 5건) |
| C09 | P1(b) cap binds `ε_tot<ε*`→`>` + 정합 | **탐지** | pytest + check_numbers `sentence_macro_pin`("p1 cap binds") |
| C15 | P2 기준점 "the floor is feasible"→"infeasible" + 정합 | **탐지** | pytest + check_numbers `sentence_macro_pin`("p2 floor feasible") |
| C16 | P2(c) "if and only if"→"if" + 정합 | **탐지** | pytest + check_numbers `sentence_macro_pin`("p2 if and only if") |
| C17 | 국문 결론 "0.2174보다 작을 때만"→"클 때만" + ZIP | **탐지** | pytest + check_numbers `document_numbers`(KR audit threshold direction) |
| C27 | part(`p1_base`) `meas.q95.mean` 변조 + `part_sha256` 재계산 + 재병합·표·PDF·ZIP | **탐지** | pytest `test_c27_part_replay_and_merged_part_consistency`(재실행 대조); check_numbers는 통과(설계상 정적 게이트로는 불가) |
| C28 | 초록 $\varepsilon_V^{\star}=\DpEpsVStar$→`\DpEpsSafeV` 오배선 + 정합 | **탐지** | pytest + check_numbers `sentence_macro_pin`("abstract minority") |
| C29 | P1 예시 리터럴 `$\delta=10^{-2}$`→`$\delta=10^{-1}$` + `math_literals.json` 갱신 + 정합 | **미탐지** | pytest 68 passed, check_numbers PASS — P1–P4 예시 리터럴이 조건에 미결속 → **R2-N6** |

→ Round 1에서 0/10이던 정합 변조 10종 중 **9종**이 차단된다. 남은 1종은 P5 예시에만 적용한 조건 결속을 P1–P4로 확장하면 닫힌다(같은 라운드에서 `$\delta=0.25$`→0.75 변조는 탐지됨, 아래 N13).

**B. 신규 변조 탐침 14종(정합) — 6종 탐지 · 8종 미탐지**

| ID | 변조 내용 | 결과 | 탐지 기제 / 비고 |
|---|---|---|---|
| N1 | **C27b** 비표본 조건 `p4_B30` part의 `meas.harm_total.mean` +1.0 + `part_sha256` 재계산 + 재병합·표·PDF·ZIP | **미탐지** | 재실행 대조가 5개 첫 조건만 표본 → R2-N7(설계상 잔여 한계, `--force` 2회가 방어) |
| N2 | `make_figures` fig1(a) 마커를 옛 좌표 `eps_used`로 되돌림(소스만) + 그림·PDF·ZIP | **탐지** | pytest `test_m2_fig1_nmax_marker_on_curve`(소스 pin) |
| N3 | `make_figures` fig2 주석 "majority budget slope jumps"→"resets" + 그림·PDF·ZIP | **탐지** | pytest `test_m8_fig4_caption_and_m9_fig2_annotation` |
| N4 | `main.tex` fig4 캡션을 옛 문구로 되돌림 + 정합 | **탐지** | pytest `test_m8…` |
| N5 | `build_tables` P4 표 캡션 "which ignore the per-class ceilings and are not feasible allocations"→"account … are feasible" + 재생성·PDF·ZIP | **미탐지** | 캡션 한정 문장 미고정 → **R2-N4** |
| N6 | `build_tables` P4 표 B30 행 $R_{\rm prop}$의 $^{\ast}$만 제거(카운트 13 유지) + 재생성·PDF·ZIP | **미탐지** | 별표 전건 대조 없음(base·nocap만) → **R2-N5** |
| N7 | `build_tables` P1 표 `rho0002` 행 $n_{\max}$ 2274→2275 + 재생성·PDF·ZIP | **미탐지** | 비기준 행 셀 미고정 → **R2-N3** |
| N8 | P2 표 `N50000` 행 $\varepsilon_V^\star$ 3.8860→3.8960 + 재생성·PDF·ZIP | **미탐지** | 〃 |
| N9 | P3 표 `a1_14` 행 $C_{\rm pop}$ 34.7969→34.6969 + 재생성·PDF·ZIP | **미탐지** | 〃 |
| N10 | P4 표 `B30` 행 $R_{\rm wf}$ 4373.29→4374.29 + 재생성·PDF·ZIP | **미탐지** | 〃 |
| N11 | P5 표 `p002` 행 $\delta_{\rm sw}$ 0.1020→0.1030 + 재생성·PDF·ZIP | **미탐지** | 〃 |
| N12 | sim 표 상대 열 `0.64%`→`0.54%` + 재생성·PDF·ZIP | **탐지** | pytest `test_m11_sim_summary_relative_column`(JSON 재계산) |
| N13 | `main.tex` P5 예시 `$\delta=0.25$`→`0.75` + `math_literals.json` 갱신 + 정합 | **탐지** | pytest `test_math_literal_pin…`·`test_c29_example_literals_bound_to_conditions` |
| N14 | `macro_bindings.json` `DpRedEq`를 `cond`→`derived`로 되돌리고 `derived()` 분모 변경 + 3문서·PDF·ZIP | **탐지** | pytest `test_c04…`(순수 산수 하드코딩)·`test_macro_binding…`·`test_document_numbers…` + check_numbers `macro_binding_pin` |

집계: Round 1 미탐지 10종 **9/10**, 신규 탐침 14종 **6/14**, 전체 24종 **15/24(62.5%)**. 미탐지 9종 가운데 8종은 (i) 표 셀·캡션·별표의 행 단위 pin 부재(R2-N3–N5), (ii) P1–P4 예시 리터럴 결속 부재(R2-N6), (iii) 비표본 part 재해시(R2-N7)라는 세 계열이다. 어느 것도 현재 원고·결과의 사실·수치 오류가 아니다.

### R2-5. 신규·잔여 결함

**R2-N1 (경미, 조판 — Round 1 누락분) — §4 문단의 `{\small` 그룹과 괄호가 닫히지 않아 12–17쪽 본문이 축소 조판되고 괄호가 누락되어 인쇄된다.**
- **위치**: `paper/main.tex` 803–806행. "...with SHA-256 digest `{\small\texttt{\DpResShaFull}` (first eight hex digits `\texttt{\DpResSha}`, a $\DpShabits$-bit hash; the provenance check reports no problem. The largest absolute…" — 여는 `{`와 `(` 뒤에 닫는 `}`와 `)`가 없다(파일 전체 중괄호 916/915, 산문 문단 괄호 불균형은 이 문단 1곳뿐임을 스크립트로 확인).
- **근거(실측)**: 배포본 PDF 12쪽 텍스트에 "…reports no problem. The largest absolute…"로 닫는 괄호 없이 인쇄. 같은 `\small` 선언이 문서 끝까지 유효해 12–17쪽 본문(§4 뒷부분·§5·§6·부록·참고문헌)의 본문 글자가 9.96pt 대신 8.97pt로 조판된다(pymupdf span 크기 분포: 13쪽 8.97pt 1,167자/9.96pt 511자, 15쪽 본문 전부 8.97pt, 17쪽 3,051자 8.97pt). 괄호와 그룹을 닫아 재컴파일하면 본문이 9.96pt로 돌아오고 쪽수가 **17→18쪽**으로 늘었다(격리 사본 실험). 같은 결함이 Round 1 감사 때 확보된 원본 PDF 사본(611,131 B)에도 동일하게 존재 — Round 1이 놓친 기존 결함이며 이번 개정에서 새로 생긴 것이 아니다.
- **영향**: 사실·수치·재현성에는 영향 없음. 다만 독자에게 보이는 인쇄 품질 결함(괄호 누락, 후반부 글자 크기 불일치)이며, 쪽수를 바꾸므로 수정 시 17쪽을 인용한 `AUDIT_CHECKLIST.md` 28행·`author_checks.md` 16행·`audit_response.md` 64·78·79행 문구를 함께 갱신하고 PDF·ZIP을 재빌드해야 한다.
- **수정 제안**: `{\small` 제거(또는 `{\small\texttt{\DpResShaFull}}`로 닫고) + "no problem)."로 괄호를 닫은 뒤 `tectonic` 재컴파일 → 18쪽 확인 → `check_numbers.py --json`·`pytest` → `build_package.py`.

**R2-N2 (경미, m9 부분 해소 + 수정 기록 과대서술) — 그림 2(a) 범례가 여전히 minority 곡선 두 개와 겹친다.**
- **위치**: `src/make_figures.py` 122–128행(`loc="upper right", bbox_to_anchor=(1.0, 0.90)`), `audit_response.md` m9 행("신규 `fig2_equity.png` 육안 확인(범례·주석·곡선 비충돌)").
- **근거**: 확대 육안 확인 결과 범례 상자 하단 테두리가 파랑 실선(minority, adaptive)과 ε≈2.6–3.3에서 겹치고, 빨강 파선(minority, equal split)이 ε≈3.5–4.5 구간에서 범례 하단을 관통한다. 주석 문구 정정("majority budget slope jumps")과 majority(green) 곡선 어깨 겹침 해소는 확인됨. 수정 기록의 "비충돌" 서술은 실제와 다르다.
- **수정 제안**: 범례를 패널 상단 여백/바깥(`bbox_to_anchor=(1.0, 1.0)` 또는 `ncol=1` + `ylim` 상향)으로 옮겨 곡선과 분리하고, 수정 기록 문구를 실제에 맞게 정정.

**R2-N3 (경미, 게이트 사각지대) — 5개 생성 표의 비기준(non-base) 행 셀이 어떤 게이트에도 묶여 있지 않다.**
- **위치**: `src/build_tables.py`의 `tab_p1`·`tab_p2`·`tab_p3`·`tab_p4`·`tab_p5`, `tests/test_dp_budget.py` 554–577행 `test_macro_bound_to_table_rows`(각 표의 base 행 1개만 대조), `src/check_numbers.py`의 표 대조는 `build_tables.py` 재실행 자기 일치뿐.
- **근거(실측)**: `build_tables.py`에서 비기준 행 셀 1개를 바꾸고 표·PDF·ZIP을 재생성하면(정합) `pytest` 68 passed, `check_numbers` PASS로 미탐지 — 5/5 재현: N7 `rho0002` $n_{\max}$ 2274→2275(산문 매크로 `DpPoneRhoSmallNMax=2274`와 모순), N8 `N50000` $\varepsilon_V^\star$, N9 `a1_14` $C_{\rm pop}$, N10 `B30` $R_{\rm wf}$, N11 `p002` $\delta_{\rm sw}$.
- **영향**: 현재 표 값은 JSON·독립 재유도와 전건 일치(사실 오류 없음). 향후 표 개정 시 자동 방어가 없는 것이 문제.
- **수정 제안**: `build_tables`가 표를 만들 때 셀 값마다 해당 JSON 필드·매크로 claim과 자동 대조하거나, 전 표의 행 셀 텍스트 해시를 pin 파일로 고정(음성 대조 포함).

**R2-N4 (경미, 게이트 사각지대) — `tab_p4_waterfill.tex` 캡션의 핵심 한정 문장이 pin 밖이다.**
- **위치**: `src/build_tables.py` 651–652행(캡션), `tests/test_dp_budget.py` 1013–1017행(표 텍스트로 "uncapped reference rules"·"13 of 17 conditions"·"16 of 17"만 확인).
- **근거**: 캡션의 "which ignore the per-class ceilings and are not feasible allocations"를 "which account for the per-class ceilings and are feasible allocations"로 바꾸고 재생성·PDF·ZIP → 미탐지(N5; pytest 68 passed, check_numbers PASS). 본문 `main.tex`의 같은 취지 문장은 pin되어 있어 N1 검사로 잡힘.
- **수정 제안**: 캡션의 한정 문장을 고유 리터럴 pin·음성 대조에 추가.

**R2-N5 (경미, 게이트 사각지대) — `tab_p4_waterfill.tex`의 행별 상한 위반 $^{\ast}$ 표시가 base·nocap 행만 고정되어 있다.**
- **위치**: `tests/test_dp_budget.py` 1013–1021행.
- **근거**: `build_tables`에서 B30 행 $R_{\rm prop}$의 $^{\ast}$만 제거(캡션 카운트 13 유지)하고 재생성·PDF·ZIP → 미탐지(N6; pytest 68 passed). test_m4는 JSON에서 위반 집합은 계산하지만 표 텍스트 대조는 base/nocap 행만 한다.
- **수정 제안**: 17개 P4 조건의 (비례 위반, 위험우선 위반) 별표 집합을 표 17행과 전건 대조.

**R2-N6 (경미, C29 잔여) — P1–P4 예시 리터럴이 조건 hyper 필드에 결속되어 있지 않다.**
- **위치**: `paper/main.tex` 295행 등 예시 구절, `tests/test_dp_budget.py` `test_c29_example_literals_bound_to_conditions`(P5 예시 12구절만).
- **근거**: `$\delta=10^{-2}$ gives $\DpPoneDelBigNMax$`를 `$\delta=10^{-1}$`로 바꾸고 `math_literals.json` 갱신·재컴파일·ZIP → 미탐지(C29; pytest 68 passed, check_numbers PASS). P5의 `$\delta=0.25$` 변조는 탐지됨(N13).
- **수정 제안**: P1–P4 예시 구절도 `(조건 id, hyper 필드, 매크로, theory 필드)` 튜플로 결속하는 테스트 추가.

**R2-N7 (잔여 한계, 결함 아님) — C27 계열: part 재실행 대조가 5개 명제의 첫 조건만 표본이다.**
- **근거**: `test_c27_part_replay_and_merged_part_consistency`는 P1–P5 각 첫 조건만 `_run_condition`으로 재실행한다. 비표본 조건 `p4_B30` part를 변조하고 `part_sha256`을 재계산·재병합·표·PDF·ZIP까지 정합하면 정적 게이트 전건 통과(N1, C27b 미탐지). 저자 문서가 "정적 게이트로는 원리상 못 잡고 `--force` 바이트 대조가 방어"라고 이미 기록했으며, 이번 감사의 `--force` 2회에서 **104/104 part 바이트 동일**로 현재 데이터 무결성을 실측했다. 선택 보강: 조건별 최소 1개(예: 대표+최댓값 편차 조건)로 표본 확대.

### R2-6. 그 밖의 관찰 (결함 아님)

- **fig4 육안 확인**: (a) 곡선·5등급 점(활성 4개 곡선 위, 등급 5는 상한 4.5 수평선 위)·수위 $\mu=804.40$·상한선 정확; "class-5 ceiling $\bar c_5=4.5$" 글자가 점선과 미세하게 겹침(미관, 다음 개정 선택 사항). (b) $J(f)$ 두 곡선·$pL$·$f^\star=0.361$·$\delta_{\max}/\delta_{\rm sw}$ 글상자·캡션 모두 일치. fig3(a) 네 비용선·포락선·스위치 수직선(0.2667/0.4000/0.7200) 정확.
- **P4 표 별표 전건 대조**: 비례 13개(base, B30, gam02, gam10, L200, L5000, highrisk, lowrisk, bign, flatn, cap5_2, mixA, mixB), 위험우선 16개(전건−nocap), 역전 4개(B30, gam02, flatn, cap5_2) — 독립 계산과 표 17행 전건 일치.
- **m11 상대 열**: 0.29/0.64/0.09/1.47/0.80% 독립 재계산 일치(발생 지점: p1_w3.mse, p2_N50000.adap_q90_V, p3_a1_14.pop_cost, p4_bign.harm_total, p5_p015.cost).
- **수식 주장·매크로**: 25개 수식 주장 3지점 대조 통과, 매크로 465/주장 465, `math_literals.json` 50종·266회, `macro_bindings.json` 465=cond 79/derived 356/param 30 — `audit_response.md`·`AUDIT_CHECKLIST.md`의 카운트 서술과 일치.
- **상태 블록**: `manuscript_kr.md` 상단·README·README.ko·AUDIT_CHECKLIST·`RESEARCH_INDEX.json` S27 항목이 모두 "1차 독립검증 7.0/10 수정 완료·2차 독립 재감사 대기(draft)"로 일치(G2·5e 0건). 이 Round 2 섹션이 append되면 후속 배포 단계에서 상태(2차 재감사 완료 8.7/10·조건부 아님 공개 가능, R2-N1 권고)를 동기화하고 ZIP을 재빌드해야 한다(본 검증자는 append 외 무수정).
- **격리 사본·산출물**: 격리 사본(261 MB)과 24개 변조 스냅샷은 검증 후 삭제했다. 독립 재유도 스크립트(`s27_r2_indep.py`)·변조 하네스(`s27_r2_mutate.py`)·결과 JSON(`s27_r2_mutation_results.json`)·해시 대조표만 저장소 밖 소형 파일로 남겼으며 공개 패키지·ZIP과 무관하다.

### R2-7. 판정 및 후속 요구사항

**판정: 공개 가능 (8.7/10).** Round 1의 중대 4건(M1–M4)과 경미 m1–m8·m10–m14가 해소됐고 m9는 주석 정정·곡선 분리(부분)이며, 격리 사본의 전 게이트가 실측 PASS한다(pytest 68, verify_theory 312검사 2회 동일, 실험 `--force` 2회 104/104 바이트 동일, 서지 live 27/27, 수치 감사 0 불일치, Tectonic 17쪽 무경고, ZIP 152 엔트리 바이트 동일, audit_repo AUDIT PASS·개인정보 0건). 104조건 `theory` 전 필드(2,984필드·3,554값)가 연구 코드를 쓰지 않은 독립 재유도와 불일치 0이며, Round 1 미탐지 정합 변조 10종 중 9종이 차단된다. 남은 것은 경미 6건(R2-N1 조판, R2-N2 m9 잔여·과대서술, R2-N3–N6 게이트 사각지대)과 잔여 한계 1건(R2-N7)으로, 어느 것도 원고의 사실·수치·재현성 오류가 아니므로 공개를 막지 않는다. 다만 R2-N1(닫히지 않은 그룹·괄호 누락으로 12–17쪽 축소 조판)은 독자가 바로 보는 인쇄 결함이므로 공개 전 수정을 강하게 권장한다.

다음 개정 권고(우선순위):
1. **R2-N1**: `main.tex` 803–806행의 괄호·`{\small` 그룹을 닫고 재컴파일(18쪽 확인) → 17쪽 인용 문구(`AUDIT_CHECKLIST.md`·`author_checks.md`·`audit_response.md`) 갱신 → `check_numbers.py --json`·`pytest` → `build_package.py` 재빌드.
2. **R2-N2**: 그림 2(a) 범례를 곡선과 분리되도록 재배치하고 `audit_response.md` m9 서술을 실제에 맞게 정정.
3. **R2-N3–R2-N5**: 표 게이트 보강 — 5개 표 전 행 셀을 JSON/매크로 claim과 대조(또는 전 행 셀 해시 pin), P4 표 캡션 한정 문장 pin, 17개 P4 조건 별표 전건 대조.
4. **R2-N6**: P1–P4 예시 리터럴을 조건 hyper 필드·매크로와 결속(선택: R2-N7 재실행 표본 확대).
5. Round 2 완료 상태(8.7/10·공개 가능)를 README·README.ko·manuscript_kr 상태 블록·AUDIT_CHECKLIST·RESEARCH_INDEX에 동기화한 뒤 `build_tables.py` → `make_figures.py` → Tectonic → `verify_bib.py` → `build_package.py` → `check_numbers.py --json` → `platform/audit_repo.py` 순으로 재검증.

*본 Round 2 섹션은 Round 1 보고서 본문을 보존한 채 하단에 append한 것이며, 검증 과정에서 원본 연구 파일(이 보고서 제외)·`knowledge/`·`docs/`·Git은 전혀 수정하지 않았다(이 보고서를 제외한 원본 연구 폴더 156개 파일 SHA-256 전건 일치).*
