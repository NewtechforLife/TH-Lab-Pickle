# 독립검증 보고서 — Study 23 (S23) 「편집을 살아남는 것: 딥페이크 워터마크 제거 공격·스푸핑과 출처 인증 임계」

- **대상**: `TH-Lab/studies/2026-12-deepfake-watermark-provenance/` (Study 23, `S23`, 2026-12-23 로컬 완결본)
- **감사자**: 제3자 독립검증 에이전트 (작성·수정 에이전트와 분리, TH-Lab `AGENTS.md` 규칙 5)
- **감사일**: 2026-12-23 (KST)
- **감사 중 작성한 파일**: 이 보고서(`independent_verification_report.md`) 1개뿐이다. 연구 코드·원고·그림·표·ZIP·`knowledge/`·`docs/`는 수정하지 않았고 `git commit`/`git push`도 하지 않았다.
- **격리 방법**: 이 환경은 명령마다 `/tmp`가 초기화되므로, 저장소(`TH-Lab`) 밖의 작업공간 임시 폴더에 `TH-Lab` 전체(`.git`과 비공개 패턴 파일 `.thlab_private_patterns.txt`는 제외)를 그대로 복사한 미러를 만들어 그 안에서 모든 게이트를 실행했다. 변조 시험은 스터디 폴더와 `knowledge/RESEARCH_INDEX.json`만 둔 별도 사본에서 수행했고, 시험마다 원본 사본으로 되돌렸다. 소유자 전용 패턴 검사는 패턴 파일을 사본 안에 두지 않고 환경변수 `THLAB_PRIVATE_PATTERNS`로 경로만 넘겨 읽기 전용으로 적용했다. 감사 종료 후 두 임시 폴더를 모두 삭제했다. 이 보고서에는 소유자 개인정보 원문과 절대경로를 적지 않는다.

---

## 0. 종합 판정

| 항목 | 결과 |
|---|---|
| **종합 점수** | **7.0 / 10** |
| **판정** | **조건부 보류 (공개 전 중대 결함 4건 수정 필요)** |
| 치명(C) | **0건** |
| 중대(M) | **4건** — M-1 명제 5 비교정태 부호 오류 2개($\bar q$, $C_E$), M-2 P3 결과 서술의 생존율 수치 오배정(0.3650 vs 0.3468), M-3 P2 결과 서술 방향 오류("lowers" $\pi_c$), M-4 P1 결과 서술 비교 역전("exceeds" $c_a=200$) |
| 경미(m) | **12건** — 국문 결론 P1 문장, 명제 2의 무조건 부호 1개, P1 경계 등호·$s_b$ 정의역, P4(b) docstring 부호, 반올림 불일치 2곳, `RESEARCH_INDEX` S23 수치 1건, 시드 재사용, 그림 표현 2건, P2 문구, `verify_theory` 공허 검사 10개 |

핵심 요약: **다섯 명제의 닫힌 해 공식·기준 수치·경계·상한·시뮬레이션은 독립 재유도(정의에서 직접 구현, 연구 코드 미사용)와 전수 대조에서 모두 정확했고, 108조건의 이론값·시뮬레이션 편차·표·매크로·PDF·ZIP 수치도 전부 재현되었다.** 격리 사본의 게이트(테스트 33, 이론 검증 14묶음 4598검사 0실패, `--force` 2회 병합 JSON SHA-256 일치, 참고문헌 45건 실시간 대조, 수치 감사 0불일치·G1–G4 0, Tectonic 17쪽 무경고, ZIP 151엔트리 바이트 동일, 개인정보 0건)는 출하 상태 그대로 모두 통과했고, 적대적 변조 16종도 전부 탐지했다. 결함은 수식·수치 계산이 아니라 **인쇄된 명제 5의 비교정태 문장(부호 2개)과 결과 서술 문단의 수치·방향 오류 3건**이다. 수정량은 작고(문장·매크로 배선 몇 곳), 이론·코드·실험·패키지는 그대로 쓸 수 있다.

---

## 1. 격리 사본 게이트 재실행 결과

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 33 passed** (0.47s) |
| 이론 독립경로 검증 (2회) | `python3 src/verify_theory.py` ×2 | **PASS — 14묶음, 4598검사, 실패 0, 최대 잔차 1.516e-07**; 두 실행 모두 `results/theory_verification.json` SHA-256 `ad256e04426e9f0ea54e4f6774719da8d4aa1843efdc684c6813671f8b03654a`로 출하본과 바이트 동일. 저장 JSON에 `seconds`/`time` 필드 없음(그룹 키는 `checks, fails, max_residual, n_fail, name`뿐; 시각은 콘솔 출력에만 있음) |
| 실험 강제 재실행 1회 | `python3 src/experiments.py --workers 4 --force && python3 src/experiments.py --merge` | **PASS — 108조건**(약 5초). 병합 JSON SHA-256 `0f6ee34c0825a6f042a0fc7a1ff991d3be5d92573f4e37a2f9eb93fb11049068` = 견적 기대값과 바이트 일치 |
| 실험 강제 재실행 2회 | 동일 | **PASS — SHA-256 동일**. `python3 src/experiments.py --check` → `provenance problems: 0`; 파트 108개 |
| 참고문헌 실시간 검증 | `python3 src/verify_bib.py` (live) | **PASS — 45/45 일치(arXiv 40·DOI 5), 인용 45, 오류 0**(약 16초). `results/bib_verification.json` SHA-256 `a05d5d31b1b70ebbf1b9afd075724a2a058bc5331c5b4e30a676ae147e9bf345` = 출하본과 바이트 동일 |
| 수치 감사 (live) | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 220=주장 220, 재생성 불일치 0, 수식 주장 26개 실패 0, 산문 수 불일치 0, PDF 누락 매크로 0, 매크로-숫자 오타 0, 표 10/10, 그림 4/4, PDF 17쪽, 서지 live exit 0, part provenance 0, **G1–G4 0/0/0/0**, ZIP 동일성 0. 실행 후에도 결과 JSON·매크로·그림 해시 불변 |
| Tectonic 빌드 | `tectonic -X compile main.tex` (paper/에서) | **PASS — 17쪽, exit 0**. 로그에 LaTeX 경고·Overfull/Underfull·미정의 참조 **0**(실행 환경 Fontconfig 안내 1줄만). 17쪽 추출 텍스트가 출하 `paper/main.pdf`와 **완전 동일**; 바이트는 PDF 생성시각 메타데이터만 다름(정상). 중간 파일(`.aux`/`.log`) 잔여 0 |
| ZIP 바이트 동일성 | 151엔트리 직접 대조 | **PASS — 151/151 바이트 동일**, `zipfile.testzip() is None`, 엔트리 정렬, 단일 최상위 폴더, 고정 시각 2026-12-23 00:00:00, `__pycache__`/`.pytest_cache`/로그 없음. `independent_verification_report.md`·`.thlab_private_patterns.txt` 미포함. 폴더에서 ZIP에 없는 파일은 ZIP 자신(`deepfake_watermark_package.zip`) 하나뿐. ZIP SHA-256 `652c99c0816157883ee634641440cd80d1b28b5670cd0840d9085b502bc8927f`, `paper/main.pdf` SHA-256 `b4e477a1a6813c86ed1ca77dc27f1df10e7098f8e72329533c77967ccfb9bbd8` |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (미러) | **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, 플랫폼 문서 OK, G1(45개 테스트 파일) 0, G2(22개 스터디) 0, G3(23개 스터디) 0, G4 0, 5e 0, `docs/validate_site.py --strict` OK, 개인정보 스캔 0건(텍스트 4226·PDF 88·ZIP 엔트리 8553). 소유자 전용 패턴을 환경변수로 적용한 별도 실행도 **0건** |
| 루트 허브 동기화 테스트 | `python3 -m pytest -q tests` (미러 루트) | 4 failed / 31 passed — README·`AUDIT_CHECKLIST.md`가 밝힌 대로 S23이 색인에는 있고 `docs/`는 이 핸드오프에서 수정하지 않아 허브 동기화 테스트 4개만 실패하는 **예상 상태**임을 확인(L-148) |

> 참고: `check_numbers.py`의 G2 게이트는 부모 저장소의 `knowledge/RESEARCH_INDEX.json`을 읽으므로, 미러가 저장소 구조를 그대로 흉내 내도록 만들어 실행했다. 원본 저장소에서는 아무것도 다시 쓰지 않았다.

---

## 2. 수학·이론 독립 재유도 (연구 코드 미사용)

`src/theory.py`를 import하지 않고 정의에서 직접 구현한 스크립트로 (a) 다섯 명제의 닫힌 해를 손 유도와 대조하고, (b) 108조건의 `results/watermark_results.json` `theory` 블록 전부를 다시 계산해 비교했으며(불일치 **0건**, 최대 절대차 8.9e-16), (c) 인쇄된 모든 비교정태를 중앙 유한차분으로 재검사하고, (d) 모든 경계를 양쪽에서 교차 시험했다.

| 명제 | 독립 재유도 결과 | 판정 |
|---|---|---|
| **P1 탐지 임계·제거 공격** | $C(t)=(1-\pi)C_A\Phi(-t)+\pi C_M\Phi(t-s)$, $C'(t)=\phi(t)[-(1-\pi)C_A+\pi C_M e^{st-s^2/2}]$이므로 $t^\star=s/2+\ln\big((1-\pi)C_A/(\pi C_M)\big)/s$가 전역 유일 최소($s>0$); $C''(t)=(1-\pi)C_A t\phi(t)+\pi C_M(s-t)\phi(t-s)>0$ ($t\in(0,s)$). $t^\star<s\iff$ odds$<e^{s^2/2}\iff s>s_b=\sqrt{2\ln\text{odds}}$ 또는 $\pi>\pi_b=C_A/(C_A+e^{s^2/2}C_M)$; $\partial t^\star/\partial s=1/2-s^{-2}\ln\text{odds}$의 부호 $=$ $s-t^\star$의 부호. $x_{\min}=\ln(s/t^\star)/\theta$ ($s>t^\star$, 아니면 0), $c_a^{\rm crit}=V\theta/\ln(s/t^\star)$ ($t^\star\ge s$면 $\infty$), 진입 $\iff c_a x_{\min}<V$. 기준값 $t^\star=1.6675$, $\alpha^\star=0.0477$, 검출력 $0.6302$, 놓침 $0.3698$, $s_b=1.634$, $\pi_b=0.0264$, $x_{\min}=0.3636$, $c_a^{\rm crit}=275.0$, 이익 $27.27$ — 전부 일치. | **옳음** (경계 등호·$s_b$ 정의역은 m-3·m-4) |
| **P2 스푸핑·붕괴** | $f=\alpha+(1-\alpha)\sigma$, $q=\pi d/(\pi d+(1-\pi)f)$; $q\ge1/2\iff\pi\ge\pi_c=f/(d+f)$; $\sigma$에 대해 풀면 $\sigma_c=(\pi d/(1-\pi)-\alpha)/(1-\alpha)$. $r=(1-\pi)(1-f)/[(1-\pi)(1-f)+\pi(1-d)]$, $r>1/2\iff\pi<\pi_u=(1-f)/(2-d-f)$. $q_{\rm cred}=\pi\phi/(\pi\phi+(1-\pi)v)\le1/2\iff\pi\le v/(v+\phi)$. 기준값 $f=0.0298$, $q=0.5856$, $\pi_c=0.0359$, $\sigma_c=0.0324$, $r=0.9893$, $\pi_u=0.8291$, $q_{\rm cred}=0.0029$, $\pi_c^{\rm cred}=0.9474$ — 일치. $\pi=0.03/0.02/0.04$에서 $q=0.4536/0.3540/0.5280$, $\sigma=0/0.05/0.10$에서 $0.8081/0.4144/0.2786$ — 일치. $\partial\sigma_c/\partial\alpha$는 $\pi<1/(1+d)$에서만 음(반례는 m-2) | **옳음** (조건 1개 누락 m-2) |
| **P3 삽입 강도** | $S(\beta)=1-(\beta_{\min}/\beta)^\rho$, $\beta_{\min}=t/s_0$; $C'(\beta)=0\Rightarrow\beta^{\star\,p+\rho}=\rho H\beta_{\min}^\rho/(pc_q)$; $C''(\beta^\star)=pc_q\beta^{\star\,p-2}(\rho+p)>0$ (모든 $p>0$). $M^\star=(\beta_{\min}/\beta^\star)^\rho$; FOC로 $C(\beta^\star)=HM^\star(1+\rho/p)$이므로 채택 $\iff M^\star<p/(p+\rho)\iff c_q\beta_{\min}^p<H\frac{\rho}{p+\rho}(\frac{p}{p+\rho})^{p/\rho}\iff H>H_{\rm adopt}$. $\ln\beta^\star=[\ln\rho+\ln H+\rho\ln\beta_{\min}-\ln p-\ln c_q]/(p+\rho)$에서 $\partial\ln\beta^\star/\partial\rho=(1/\rho+\ln\beta_{\min}-\ln\beta^\star)/(p+\rho)$, $\partial\ln\beta^\star/\partial p=-(1/p+\ln\beta^\star)/(p+\rho)$ — 인쇄된 조건식과 정확히 일치. 기준값 $\beta_{\min}=0.8$, $\beta^\star=1.4736$, $M^\star=0.5429$, 생존율 $0.4571$, $C^\star=1628.65$, $\beta_q=1.5492$, $H_{\rm adopt}=1080.0$, $c_q^{\rm crit}=463.0$; $H=1000$ 미채택·$H=1200$ $\beta^\star=1.2429$ 채택; $D_{\max}=400$ $\beta_{\rm opt}=1.2649$, 생존율 $0.3675$; $\rho=0.5/3$에서 $1.2619/1.4378$(부호 경계 $\rho_b=1.5633$), $p=1.5/3$에서 $1.7866/1.2086$(경계 $p_b=18.37$), $s_0=1.0$ 상한 묶임 $1.5492$, $c_q=400$ $\beta_{\rm opt}=1.2247$·생존율 $\mathbf{0.3468}$($\beta^\star=1.2599$에서의 생존율은 $0.3650$) — 전부 일치(산문 오배정은 M-2) | **옳음** (산문 M-2) |
| **P4(a) 정책 메뉴** | $J_N=\pi L$, $J_W=\pi L(1-d)+k_W$, $J_C=\pi L\phi+k_C$; 교차점 $L_{NW}=k_W/(\pi d)$, $L_{NC}=k_C/(\pi(1-\phi))$, $L_{WC}=(k_C-k_W)/(\pi(1-d-\phi))$. 일관성 $k_W(1-\phi)<dk_C\iff L_{NW}<L_{WC}$; 불일치이면 $W$는 결코 최적이 아니고 $L_{NC}$에서 $N\to C$. $d+\phi\ge1$이면 $J_C-J_W$의 기울기 $\pi(\phi-1+d)\ge0$이라 $k_C\ge k_W$이면 $C$가 $W$를 앞지를 수 없음. 기준값 $k_W=2.4$, $k_C=25.75$, $2.28<20.60$, $L_{NW}=60.0$, $L_{NC}=542.1$, $L_{WC}=3113.3$, $L=1000$에서 $50.0/12.4/28.25$(W), $L=10000$에서 C; $\phi=0.15$ $L_{WC}=9340.0$, $\phi=0.25$ W 유지; $\alpha=0.03$ $155.0/2606.7$; $\pi=0.10$ $28.7/1480.0$; $C_F=2500$ 불일치($2229.9$ 경계 양쪽 확인, $L_{NW}=606.25>L_{NC}=542.1$) $L=1000$ C — 전부 일치 | **옳음** |
| **P4(b) 계층별 임계** | 라플라스 꼬리 $\alpha(t)=\frac12e^{-t/b}$($t\ge0$), $\beta(t)=\frac12e^{-(s-t)/b}$($t\le s$) — 수치 구분적분과 일치. FOC $(1-\pi_i)C_Ae^{-t_i/b}=H_i\pi_ie^{-(s-t_i)/b}$ → $t_i^0=s/2+(b/2)\ln[C_A(1-\pi_i)/(H_i\pi_i)]$. KKT $(1+\lambda)C_A(1-\pi_i)e^{-t_i/b}=H_i\pi_ie^{-(s-t_i)/b}$ → $t_i^\star=t_i^0+(b/2)\ln(1+\lambda)$; $S(\lambda)=(1+\lambda)^{-1/2}S_0$, $S_0=\frac12e^{-s/(2b)}Z$, $Z=\sum w_i\sqrt{(1-\pi_i)H_i\pi_i/C_A}$; 묶임 $\iff S_0>A_{\rm cap}$, $(1+\lambda)=(S_0/A_{\rm cap})^2$; 대입하면 $t_i^\star=b\ln[(Z/(2A_{\rm cap}))\sqrt{C_A(1-\pi_i)/(H_i\pi_i)}]=b\ln[(K/(2A_{\rm cap}))\sqrt{(1-\pi_i)/(H_i\pi_i)}]$, $K=\sum_jw_j\sqrt{(1-\pi_j)H_j\pi_j}$ — $s,C_A$ 무관. 기준값 $Z=0.6429$, $K=9.0920$, $S_0=0.1183$, 묶임, 이동량 $0.3908$, $t^0=(0.8628,0.9473,1.2402,1.5207)\to t^\star=(1.2536,1.3381,1.6310,1.9115)$, 총비용 $50.9608$, 부피 $0.0800=A_{\rm cap}$ — 일치. 10개 조건 전부 $t_i\in(0,s)$(in_domain=1); $A_{\rm cap}=0.20$ 비묶임(이동 0), $0.075$ 이동 $0.4554$, $b=2,s=5$ 이동 $0.5487$·$t_1^\star=2.7743$, $C_A=100$ 이동 $0.7374$·임계 불변 — 일치 | **옳음** (docstring 부호 m-5) |
| **P5 부분 채택** | $q_u=\pi(1-\phi)/[\pi(1-\phi)+(1-\pi)(1-a)]$, $q_s=(1-\pi)a/[(1-\pi)a+\pi\phi]$; $q_u\ge\bar q\iff a\ge a_{\min}=1-\frac{1-\bar q}{\bar q}\frac{\pi(1-\phi)}{1-\pi}$(0 아래로 자름), $q_s\ge1-\varepsilon\iff a\ge a_{\rm bad}=\frac{\pi\phi}{1-\pi}\frac{1-\varepsilon}{\varepsilon}$; 엄격 정책 우위 $\iff a>a_{\rm switch}=1-[\pi L(1-\phi)-c_v]/[(1-\pi)C_E]$. 기준값 $q_u=0.0909$, $q_s=0.9948$, $a_{\min}=0.95$, $a_{\rm bad}=0.05$, $a_{\rm switch}=0.5105$, $a=0.5$에서 엄격 $51.0$ vs 무가정 $50.0$; $a=0.95/0.99/0.05$에서 $q_u=0.5/0.8333/0.05$; $\pi=0.10$ $a_{\min}=0.8944$·$a_{\rm bad}=0.1056$·$a_{\rm switch}=-0.0444$; $L=300$ $a_{\rm switch}=0.8605$; $\bar q=0.8$ $a_{\min}=0.9875$; $\varepsilon=0.01$ $a_{\rm bad}=0.2605$ — 수치 전부 일치. **단 인쇄된 비교정태 2개의 부호가 반대(M-1)**: $\partial a_{\min}/\partial\bar q=+k/\bar q^2>0$이고($\bar q=0.5\to0.8$에서 $0.95\to0.9875$), $\partial a_{\rm switch}/\partial C_E=[\pi L(1-\phi)-c_v]/[(1-\pi)C_E^2]>0$이다($C_E=100\to200$에서 $0.5105\to0.7553$) | **공식·수치 옳음, 인쇄 문장 부호 오류(M-1)** |

**경계 양쪽 교차 시험(독립)**: $t^\star=s_b$ 양쪽에서 $t^\star<s$/$>s$ 뒤집힘 ✓; $c_a=c_a^{\rm crit}\pm0.1\%$에서 이익 $+0.1/-0.1$(진입/비진입) ✓; $\pi=\pi_c\pm$, $\sigma=\sigma_c\pm$, $\pi=\pi_u\pm$, $\pi=\pi_c^{\rm cred}\pm$에서 사후확률 $1/2$ 통과 ✓; $c_q=c_q^{\rm crit}\pm0.1\%$에서 $C(\beta^\star)<H$/$>H$ ✓; $D_{\rm max}=c_q\beta^{\star2}\pm$, $c_q\beta_{\min}^2\pm$에서 상한 묶임/풀림·실현불가 0 ✓; $C_F=2229.9/2230.0$에서 메뉴 일관성 참/거짓 ✓; $d+\phi=1$ 양쪽에서 기울기 차이 부호 반전 ✓; $A_{\rm cap}=0.99S_0/1.01S_0$에서 묶임/안 묶임 ✓; $a_{\min},a_{\rm bad},a_{\rm switch}$ 양쪽에서 판정 반전 ✓.

**시뮬레이션 재현·몬테카를로 일관성**: 조건 수 $21/20/18/20/10/19=108$, 시드 30, 부트스트랩 2000. 측정 평균과 닫힌 해의 최대 편차를 결과 JSON에서 직접 재계산: P1 $0.000355$(0.00036), P2 $0.000808$(0.00081), P3 $0.000250$(0.00025), P4(a) $0.4402$(0.440), P4(b) $0.0871$(0.087), P5 $0.1932$(0.193) — README·원고·표와 일치. 324개 측정 셀의 시드 표준오차 기준 $|z|$ 최대는 2.83(`p4t_base` total_cost)이고 $|z|>4$는 0건 — 통상적 몬테카를로 잡음 범위. 두 환경의 코드가 원고 모형 정의와 일치함도 코드 읽기로 확인(포함-배제 스푸핑 채널, 지수 변환 생존, 라플라스 비용, 서명/위조 생태계).

---

## 3. 산문·결론 정합성 전수 대조

`paper/main.tex`(초록·서론·명제·결과·부록), `manuscript_kr.md`(§2 연구목적·§3 결론), `README.md`/`README.ko.md`의 수치·방향·조건을 하나씩 공식과 대조했다. **수식·표·매크로·PDF 수치는 check_numbers가 0불일치로 확인했고 필자도 재계산해 일치를 확인했으나, 아래 6곳은 원고·국문 요약의 *문장*이 공식·자기 표와 어긋난다.**

- **어긋남 1 (M-1)**: `paper/main.tex` 527–529행 명제 5 "$a_{\min}$ increases in $\phi$ and decreases in $\pi$ and $\bar q$; … $a_{\rm switch}$ increases in $c_v$ and $\phi$ and decreases in $L$, $C_E$ and $\pi$" — $\bar q$는 **증가**, $C_E$는 **증가**가 맞다. 같은 원고 543행 "asking for confidence $\bar q=0.8$ raises $a_{\min}$ to …"과 국문 요약 218행 "요구 신뢰도를 0.8로 높이면 문턱은 98.75%로 올라가고"가 이미 올바른 방향을 예시로 적어 자기모순이다. `manuscript_kr.md` 138–140행, `src/theory.py` 148–150행 docstring도 같은 오류를 반복한다. 반면 `src/verify_theory.py` `g5_statics`는 올바른 부호(`qbar:+1`, `C_E:+1`)를 기대값으로 검사해 PASS한다 — 즉 저자 측 수치 검증과 인쇄 문장이 서로 반대다(자동 게이트는 산문 부호를 검사하지 않는다).
- **어긋남 2 (M-2)**: `paper/main.tex` 396행 "At $c_q=400$ the quality ceiling $\beta_q$ binds and $\beta_{\rm opt}=1.2247$ with survival $0.3650$" — $\beta_{\rm opt}=1.2247$에서의 생존율은 $1-0.8/1.2247=0.3468$이고(같은 원고 표 `tab_p3_strength.tex` `cq400` 행 $S_{\rm opt}=0.3468$), 0.3650은 채택되지 않은 비제약 정상점 $\beta^\star=1.2599$에서의 생존율이다. `src/build_tables.py` 203행이 `survival_star`를 `WmSurvstarCqFourHundred`에 배선한 것이 원인.
- **어긋남 3 (M-3)**: `paper/main.tex` 331–332행 "A weaker detector ($d=0.60$) lowers the collapse prior to $0.0473$ and the critical spoofing rate to $0.0218$" — $\sigma_c$는 내려가지만 $\pi_c$는 $0.0359\to0.0473$으로 **올라간다**. 명제 2 자체가 "$\pi_c$ … decreases in $d$"라고 적고 있고 표 `tab_p2_spoofing.tex` `d06` 행도 $\pi_c=0.0473$이다. "lowers"가 틀렸다.
- **어긋남 4 (M-4)**: `paper/main.tex` 277–279행 "At $s=2.5$ … $c_a^{\rm crit}=148.2$, which exceeds the baseline $c_a=200$ so the baseline attacker stays out" — $148.2<200$이므로 "exceeds"가 반대다. 공격자가 빠지는 이유는 $c_a=200$이 $c_a^{\rm crit}=148.2$보다 크기 때문이다(진입 조건 $c_a<c_a^{\rm crit}$; 200으로는 $200\times0.6749=135>V=100$). 같은 문단 "Raising prevalence to $\pi=0.10$ … makes removal costlier: … $c_a^{\rm crit}=114.8$"도 $x_{\min}$은 $0.364\to0.871$로 커지지만 $c_a^{\rm crit}$는 $275\to114.8$로 작아지므로 "costlier"가 어느 양인지 불명확하다(의도한 "요구 강도가 커진다"는 맞음).
- **어긋남 5 (m-1)**: `manuscript_kr.md` 170–171행 "반대로 워터마크가 더 강하거나($s$가 클수록) 공격 비용이 비쌀수록 이 문턱은 높아집니다" — 앞 문장의 "문턱"($c_a^{\rm crit}=275$)을 가리킨다면 $s$에 대해 **감소**한다($s=2.5$에서 $148.2$; 명제 1 "decreases in $s$"). $x_{\min}$을 가리킨다면 $x_{\min}$은 공격 비용 $c_a$와 무관하다. 지칭이 모호하고 한쪽 해석에서는 부호가 반대다.
- **어긋남 6 (m-6)**: `manuscript_kr.md` 109행 "$L_{NW}=606.3>L_{NC}=542.1$" vs 매크로·표 `606.2`(정확값 $606.25$의 반올림: Python `%.1f`는 짝수 반올림으로 606.2). 표 `tab_p1_threshold.tex` `pi035` 행은 조건명은 035인데 $\pi$ 열이 `%.2f` 반올림으로 `0.04`로 찍힌다.

그 밖의 문장(초록 전체, P1–P5 결과 문단의 나머지 수치·방향, 국문 요약 §2·§3, README 핵심 수치표)은 공식·표·매크로와 일치했다. 특히 초록의 "independent of signal strength and false-accusation cost"($S_0>A_{\rm cap}$ 묶임 영역에서 $s,C_A$ 불변 ✓), "$a_{\min}$ vs $a_{\rm bad}$" 서술, "$\pi_b$"·"$s_b$" 방향, 국문 결론 다섯 문단의 수치·방향($\bar q=0.8\to98.75\%$ 상승, $\pi=0.10\to a_{\min}$ 89.4% 하락, $L=300\to86.1\%$ 상승 등)은 모두 옳다.

---

## 4. 발견 결함

### 치명(C) — 0건

### 중대(M) — 4건

#### M-1. 명제 5 인쇄 비교정태 부호 2개 오류 ($\bar q$, $C_E$)
- **위치**: `paper/main.tex` 527–529행(Proposition 5), `manuscript_kr.md` 138–140행, `src/theory.py` 148–150행 docstring.
- **반례(직접 계산)**: $a_{\min}(\bar q)=1-\frac{1-\bar q}{\bar q}\frac{\pi(1-\phi)}{1-\pi}$에서 $\partial a_{\min}/\partial\bar q=+\frac{\pi(1-\phi)}{(1-\pi)\bar q^2}>0$. 기저 $\bar q=0.5$에서 $0.95$, $\bar q=0.8$에서 $0.9875$로 **증가**. $a_{\rm switch}=1-\frac{\pi L(1-\phi)-c_v}{(1-\pi)C_E}$에서 $\partial a_{\rm switch}/\partial C_E=\frac{\pi L(1-\phi)-c_v}{(1-\pi)C_E^2}>0$. 기저 $C_E=100$에서 $0.5105$, $C_E=200$에서 $0.7553$로 **증가**.
- **내부 모순**: 원고 543행 "asking for confidence $\bar q=0.8$ raises $a_{\min}$ to 0.9875", 국문 요약 218행 "요구 신뢰도를 0.8로 높이면 문턱은 98.75%로 올라가고"는 올바른 방향을 적고 있다. `src/verify_theory.py` `g5_statics`도 `{"qbar": +1, "pi": -1, "phi": +1}`과 `{"C_E": +1, …}`를 검사해 PASS한다 — 인쇄 문장만 반대다.
- **원인**: `verify_theory`는 코드 함수의 부호를 검사할 뿐 인쇄된 산문·명제 문장의 부호를 검사하는 게이트가 없다.
- **권고**: 원고 527–529행을 "$a_{\min}$ increases in $\phi$ and $\bar q$ and decreases in $\pi$; … $a_{\rm switch}$ increases in $c_v$, $\phi$ and $C_E$ and decreases in $L$ and $\pi$ (for $\pi$ when $L(1-\phi)>c_v$; for $C_E$ when $\pi L(1-\phi)>c_v$)"로, 국문 요약 138–140행과 `theory.py` docstring을 같은 내용으로 고친다. `verify_theory.py` docstring의 괄호 조건도 $C_E$ 항·$\pi$ 항에 맞게 분리해 적는다(수치·공식 변경 없음).

#### M-2. P3 결과 서술의 생존율 수치 오배정 — 0.3650 vs 0.3468
- **위치**: `paper/main.tex` 395–396행 "At $c_q=400$ the quality ceiling $\beta_q$ binds and $\beta_{\rm opt}=\WmBetaoptCqFourHundred$ with survival $\WmSurvstarCqFourHundred$"; `src/build_tables.py` 203행(`SurvstarCqFourHundred = theory["survival_star"]`), 471행.
- **사실**: `p3_cq400`에서 $\beta^\star=1.2599$, $\beta_q=\beta_{\rm opt}=1.2247$; $\beta_{\rm opt}$에서의 생존율 $S_{\rm opt}=1-0.8/1.2247=\mathbf{0.3468}$(표 `tab_p3_strength.tex` `cq400` 행 $S_{\rm opt}=0.3468$, $C_{\rm opt}=1906.4$), $\beta^\star$에서의 생존율 $S^\star=1-0.8/1.2599=\mathbf{0.3650}$(매크로 값). 원고는 채택 강도 $\beta_{\rm opt}$ 옆에 $\beta^\star$의 생존율을 붙여 자기 표와 어긋난다. (같은 문단의 $D_{\max}=400$ 서술은 `SurvoptCapFourHundred`=0.3675로 올바르게 배선되어 있다.)
- **권고**: `build_tables.py`에서 `SurvstarCqFourHundred`를 `survival_opt`로 바꾸거나(0.3468) 문장을 "with survival $S(\beta^\star)=0.3650$ at the unconstrained optimum and $0.3468$ at $\beta_{\rm opt}$"처럼 분리한다. 수치는 이미 정확하므로 배선·문구만 고치면 된다.

#### M-3. P2 결과 서술 방향 오류 — 약한 탐지기가 붕괴 사전확률을 "낮춘다"
- **위치**: `paper/main.tex` 331–333행 "A weaker detector ($d=0.60$) lowers the collapse prior to $\WmPicDzeroSix$ and the critical spoofing rate to $\WmSigmacDzeroSix$".
- **사실**: $\pi_c=f/(d+f)$는 $d$에 대해 감소하므로 $d$를 $0.80\to0.60$으로 낮추면 $\pi_c=0.0298/0.6298=\mathbf{0.0473}$으로 **올라간다**(기저 $0.0359$). 표 `tab_p2_spoofing.tex` `d06` 행도 $\pi_c=0.0473$. $\sigma_c$는 $0.0324\to0.0218$로 내려가므로 후반 절만 맞다. 명제 2의 "$\pi_c$ … decreases in $d$"와도 정면으로 어긋난다.
- **권고**: "raises the collapse prior to 0.0473 and lowers the critical spoofing rate to 0.0218"로 분리해 고친다.

#### M-4. P1 결과 서술 비교 역전 — $c_a^{\rm crit}=148.2$가 "$c_a=200$을 초과한다"고 씀
- **위치**: `paper/main.tex` 277–279행 "At $s=2.5$ the signal is strong enough that $x_{\min}=0.6749$ and $c_a^{\rm crit}=148.2$, which exceeds the baseline $c_a=200$ so the baseline attacker stays out".
- **사실**: $148.2<200$이다. 공격자가 빠지는 이유는 $c_a=200$이 $c_a^{\rm crit}=148.2$보다 **크기** 때문이다(진입은 $c_a<c_a^{\rm crit}$일 때만; $200\times0.6749=134.98>V=100$, 이익 $-34.98$). "which exceeds"의 주어가 $c_a^{\rm crit}$이므로 문장이 반대다. 같은 문단 272–276행 "Raising prevalence to $\pi=0.10$ … makes removal costlier"도 $x_{\min}$은 $0.364\to0.871$로 커지지만 $c_a^{\rm crit}$는 $275\to114.8$로 작아지므로 "costlier"의 기준을 밝히지 않으면 모순처럼 읽힌다(명제 1은 "$c_a^{\rm crit}$ decreases in $s$"이며 $\pi$에 대해 합성한 편미분도 음이다).
- **권고**: "which lies below the baseline $c_a=200$, so the baseline attacker stays out ($c_a>c_a^{\rm crit}$)"로 고치고, "makes removal costlier"는 "requires a larger evasion intensity $x_{\min}$ (the critical per-unit cost falls)"로 명확히 쓴다.

### 경미(m) — 12건

#### m-1. 국문 결론 P1 문장의 지칭 모호·방향 오류
- **위치**: `manuscript_kr.md` 170–171행 "반대로 워터마크가 더 강하거나($s$가 클수록) 공격 비용이 비쌀수록 이 문턱은 높아집니다."
- **사실**: 앞 문장의 문턱($c_a^{\rm crit}=275$)은 $s$가 커지면 $275\to148.2$(s=2.5)로 **내려간다**. $x_{\min}$은 $0.364\to0.675$로 올라가지만 $c_a$와 무관하다. 뒤 문장이 최적 임계값 $t^\star$를 말하므로 "이 문턱"이 $t^\star$를 뜻한다 해도 $t^\star$는 $c_a$와 무관하다. **권고**: "워터마크가 더 강할수록($s$가 클수록) 지우는 데 더 많은 강도($x_{\min}$)가 필요해 기준 공격 비용으로는 진입하지 못하고, 단위 비용 문턱($c_a^{\rm crit}$)은 오히려 낮아집니다. 최적 임계값 $t^\star$는 $s$에 대해 $t^\star<s$일 때만 올라갑니다"처럼 분리.

#### m-2. 명제 2 "$\sigma_c$ decreases in $\alpha$"의 조건 누락
- **위치**: `paper/main.tex` 318–319행, `manuscript_kr.md` 48행 부근(§2.2 서술 없음), `src/theory.py` docstring P2.
- **반례**: $\partial\sigma_c/\partial\alpha=[\pi d/(1-\pi)-1]/(1-\alpha)^2$. $\pi=0.7,d=0.8$이면 $\pi d/(1-\pi)=1.867>1$이라 부호가 **양**이다. $\pi<1/(1+d)$일 때만 감소한다(기저 $\pi=0.05$는 참). **권고**: "decreases in $\alpha$ (for $\pi<1/(1+d)$)"로 조건을 붙인다.

#### m-3. P1 편집 상한 경계의 등호 처리
- **위치**: `paper/main.tex` 246–247행 "protects … if and only if $x_{\min}\ge x_b$", `src/theory.py` `p1_protected`(`>=`), 같은 파일 21–32행 docstring("evaded iff $x_{\min}<x_b$").
- **사실**: 원고 자신이 "공격은 $s(x)\le t^\star$가 되면 성공"이라 정의하므로 $x_b=x_{\min}$에서는 공격이 성공한다. 보호 조건은 엄밀히 $x_{\min}>x_b$다. 측정 조건에는 등호 사례가 없어 수치 영향 없음. **권고**: "$x_{\min}>x_b$ (at equality the attack succeeds)"로 고치거나 경계 규약을 명시.

#### m-4. P1 $s_b=\sqrt{2\ln\text{odds}}$는 odds$>1$에서만 정의됨
- **위치**: `paper/main.tex` 236–240행, `manuscript_kr.md` 37–38행.
- **사실**: odds$\le1$이면 $\ln$이 음수라 제곱근이 실수가 아니다(그 경우 $t^\star<s$가 모든 $s>0$에서 성립해 "경계 없음"). 코드 `p1_signal_boundary`는 odds$\le1$이면 0.0을 반환하지만 원고는 이 경우를 언급하지 않는다. **권고**: 괄호로 "odds$>1$일 때; 아니면 경계가 없다"를 병기.

#### m-5. `theory.py` P4(b) docstring의 가중치 몫 부호 오류
- **위치**: `src/theory.py` 120–121행 "decreases in $A_{\rm cap}, H_i, \pi_i$ and every weight share that raises $K$".
- **사실**: 묶임 영역 $t_i^\star=b\ln[(K/(2A_{\rm cap}))\sqrt{(1-\pi_i)/(H_i\pi_i)}]$는 $K$에 대해 **증가**하므로, $K$를 올리는 가중치 몫 $w_j$에 대해 증가한다(`verify_theory.py` `g4_tier_statics`가 $d t_1^\star/dw_j>0$을 검사). 원고 명제 4(b) 문장에는 이 오류가 없다(문서만의 오류). **권고**: "increases in b (when $t_i^\star>0$) and in every weight share that raises $K$, and decreases in $A_{\rm cap}, H_i, \pi_i$".

#### m-6. 반올림·표기 불일치 2곳
- `manuscript_kr.md` 109행 $L_{NW}=606.3$ vs 매크로 `\WmLNWTwoFive`=606.2·표 `incons` 행 606.2 (정확값 606.25의 Python 짝수 반올림).
- `paper/tables/tab_p1_threshold.tex` `pi035` 행: 조건명은 $\pi=0.035$인데 `%.2f`가 부동소수점 표현 때문에 `0.04`로 찍힘(실제 0.035). 표만 봐도 조건 id와 값이 어긋나 보인다. **권고**: 표의 $\pi$ 열을 3자리로, 국문은 606.25 또는 606.2로 통일.

#### m-7. `knowledge/RESEARCH_INDEX.json` S23 항목의 P1 수치 오류·한계 서술 과장
- **위치**: S23 `key_numbers` P1 값 "x_min=0.830 and c_crit=120.5 at pi=0.10"; `limitations` 3번째 항목 "the conditions are stated in each proposition".
- **사실**: $\pi=0.10$에서 $x_{\min}=\mathbf{0.8710}$, $c_a^{\rm crit}=\mathbf{114.8}$(원고 274–275행·표 `pi10` 행). 0.830/120.5는 $C_A=100$ 또는 $C_M=2000$ 조건(odds 1.9)의 값이다. 또 P5의 $\pi$·$C_E$ 부호 조건은 명제 본문에 적혀 있지 않으므로 "각 명제에 조건이 적혀 있다"는 서술은 사실과 다르다(색인은 이 핸드오프에서 수정 금지 대상이라 보고만 함). **권고**: 색인 수치를 0.8710/114.8로, 한계 서술을 실제 조건 표기와 맞춘다.

#### m-8. 복제 시드가 인접 조건 사이에서 겹침
- **위치**: `src/experiments.py` `SEED_BASE = 2026122301`, 조건 $i$ 시드 `SEED_BASE+i`, 복제 시드 `seed+s` ($s=0..29$).
- **사실**: 조건 $i$의 복제 시드 구간 $[B+i, B+i+29]$와 조건 $i+1$의 구간 $[B+i+1, B+i+30]$이 29개 겹친다. 결정성·재현성은 유지되지만 인접 조건의 몬테카를로 오차가 같은 난수 스트림을 공유해 서로 상관된다(평균에는 편향 없음; $|z|$ 최대 2.83으로 관측상 문제 없음). **권고**: `SeedSequence(SEED_BASE).spawn(len(conds))`나 `SEED_BASE + 1000*i + s`처럼 조건 간 비겹침 시드로 바꾸면 좋다(바꾸면 결과 JSON이 달라지므로 재실행·ZIP 재빌드 필요).

#### m-9. 그림의 "시뮬레이션 점" 표현 2곳
- `src/make_figures.py` 209–211행: fig4(b)의 주황색 점 "simulated threshold point"는 `meas.cost_i.mean*0.0 + ts[i]`로 **이론 임계값 자체**에 찍힌다(시뮬레이션에서 추정한 값이 아님). 범례가 오해를 부른다.
- 같은 파일 143–145행: fig3(a)의 "condition optimum" 점은 $H=5000$·$c_q=400$·$D_{\max}=400$ 등 **다른 조건**의 $(\beta_{\rm opt}, C_{\rm opt})$를 기저 $H$ 곡선들 위에 찍는다. 캡션에도 언급이 없다.
- **권고**: fig4(b)의 점·범례를 빼거나 실제 시뮬레이션 추정량(예: 측정 $\hat\alpha,\hat\beta$로 계산한 임계)으로 바꾸고, fig3(a)는 기저와 같은 조건만 찍거나 캡션에 주석을 단다(수치·결과 영향 없음).

#### m-10. P2 자격증명 "lose to the prior" 표현
- **위치**: `paper/main.tex` 338–340행 "only at a very high prior ($\pi=0.55$ with $\phi=v=0.9$) does the credential lose to the prior ($q_{\rm cred}=0.5500$)".
- **사실**: $\phi=v$이면 $q_{\rm cred}=\pi$로 정확히 같아 정보량이 0이고, $\pi_c^{\rm cred}=0.5$를 넘어 "자격증명이 붕괴($q_{\rm cred}>1/2$)"하는 것이 맞다. "lose to the prior"는 부정확한 표현. **권고**: "the credential turns more likely wrong than right ($q_{\rm cred}=0.55>\pi_c^{\rm cred}=0.5$)"로.

#### m-11. `verify_theory.py`의 공허 검사 10개
- **위치**: `src/verify_theory.py` 147행 `g.check(abs(th.p1_fpr(t) + th.p1_power(t, s) * 0.0 + th.p1_miss(t, s) * 0.0 - th.p1_fpr(t)) < 1e-15, "fpr triv")`.
- **사실**: 항등적으로 0인 식이라 $P1\_SETS$ 10개에서 절대 실패하지 않는 공허 검사다(전체 4598검사 중 실질 4588개). G1은 `tests/*.py`만 AST로 검사하므로 잡히지 않는다. **권고**: 삭제하거나 `p1_fpr(t) == 1 - p1_power(t,s) - ...` 같은 실제 항등식으로 교체.

#### m-12. `README.md`/`README.ko.md`·검증표의 상태 문구는 이 감사 이후 낡음 (상태 동기화 필요)
- 이 보고서가 생기면 "Third-party independent adversarial verification: not run", 국문 요약 상단 "독립검증 에이전트의 적대적 검증은 아직 하지 않았다", `AUDIT_CHECKLIST.md`의 독립검증 미실행 항목, `RESEARCH_INDEX.json` S23의 validation/updated가 낡는다. 수정 에이전트가 감사 결과(1차 독립검증 완료, 7.0/10, 조건부 보류, M 4·m 12)를 반영하고 2차 재감사를 받아야 한다(G2 게이트가 국문 요약 상단과 색인을 함께 검사하므로 함께 수정).

---

## 5. 변조 탐지 시험 (적대 테스트)

스터디 폴더와 `knowledge/RESEARCH_INDEX.json`만 둔 격리 사본을 한 곳씩 고의로 변조한 뒤 `check_numbers.py --json --skip-bib-live`(서지 관련은 live), `pytest`, `verify_theory.py`, `experiments --check/--merge`를 실행하고 시험마다 원본 사본으로 되돌렸다. **16종 변조 전부 탐지(FAIL, exit 1)** 되었다.

| # | 변조 내용 | 탐지한 게이트·출력 |
|---|---|---|
| T1 | `paper/macros.tex` `\WmTstar` 1.6675→1.6685 | FAIL `regenerated_mismatches: ["paper/macros.tex"]` |
| T2 | `paper/tables/tab_p1_threshold.tex` 셀 `1.7&0.0477`→`1.8&0.0477` | FAIL `regenerated_mismatches: ["paper/tables/tab_p1_threshold.tex"]` |
| T3 | `figures/fig1_threshold.png`(+사본) 마지막에 1바이트 추가 | FAIL `regenerated_mismatches`(그림 2개) |
| T4 | `paper/main.tex` `eq:threshold`의 `s/2`→`s/3` | FAIL `formula_status` `eq:threshold: snippet not found in main.tex` |
| T5 | `src/theory.py` `p1_threshold`의 `+ln(odds)/s`→`-` | FAIL `pytest` exit 1, `verify_theory.py` exit 1, `check_numbers` exit 1(재생성·수치 불일치) |
| T5b | `src/theory.py`에 주석 한 줄만 추가(코드 해시 변경) | FAIL `experiments --check`: `provenance problems: 108` (`part … was produced by different code`), `check_numbers` `part_provenance` 109건 |
| T6 | `tests/test_watermark.py`에 `assert True` 함수 추가 | FAIL G1 `tests/test_watermark.py:377: vacuous assertion assert <truthy constant>` |
| T7 | `manuscript_kr.md` 상단 "4598검사"→"4599검사" | FAIL G2 `status metric '4599 검사' not in RESEARCH_INDEX[S23]` |
| T7b | `manuscript_kr.md` 상단 SHA-256 한 글자 변경 | FAIL G2 `status SHA token '…49069' not in RESEARCH_INDEX[S23]` |
| T8 | `README.md`에 절대경로 형태 문자열 삽입 | FAIL G4 `README.md:30: absolute local path` |
| T8b | `manuscript_kr.md`에 휴대전화 형식 번호 삽입 | FAIL G4 `manuscript_kr.md:1: Korean phone number` |
| T9 | `results/parts/p1_base.json`의 `meas.fpr.mean` 미세 변조(1e-6) | FAIL `check_numbers` `part … content hash mismatch`; `experiments --check` exit 1; `--merge` 거부(SystemExit); `pytest` exit 1 |
| T10 | `paper/refs.bib` 제목 필드 변조 | FAIL bibliography `record is stale: refs_bib_sha256 does not match refs.bib` |
| T11 | `results/watermark_results.json`의 `p1_base.theory.t_star` +0.001 | FAIL `regenerated_mismatches: ["paper/macros.tex"]`(결과 SHA 매크로 변경) |
| T12 | `src/verify_theory.py` `a_min` 기대 부호 `qbar:1`→`-1` | FAIL `verify_theory.py` exit 1 `FAIL: a_min d/dqbar = +0.2 (sign +1) expected -1` |
| T13 | ZIP 엔트리 `README.md`만 1바이트 추가해 재작성 | FAIL `zip_identity: ["zip entry differs byte-wise: README.md"]` |
| T14 | `src/experiments.py` 조건 등록부 `p1_base`의 s 2.0→2.1 | FAIL `experiments --check` exit 1(코드·조건 해시 불일치), `check_numbers` exit 1 |

---

## 6. 개인정보·절대경로·패키지 위생

- 텍스트 파일 전체(미러의 4226개), `paper/main.pdf` 추출 텍스트(88개 PDF), PDF 메타데이터(제목·작성자 비어 있음, creator `LaTeX with hyperref`, producer `xdvipdfmx`), ZIP 8553엔트리를 일반 패턴(작업공간·사용자 홈·Windows 프로필 절대경로, 개인 메일 도메인, 휴대전화 형식)과 소유자 전용 패턴(성명·로마자명·전화 숫자·생일·메일 로컬파트, 환경변수 경로로만 로드)으로 스캔 → **0건**. 스터디 폴더 단독 검사(`check_numbers` G4)도 0건.
- 저자 표기 `TechforHuman (@NewtechforLife) · Independent Researcher`만 사용됨.
- ZIP: 엔트리 151개, 정렬, 단일 최상위 폴더 `2026-12-deepfake-watermark-provenance/`, 고정 시각 2026-12-23 00:00:00, `testzip() is None`, 캐시·로그·`.thlab_private_patterns.txt`·`independent_verification_report.md` 없음, 151/151 엔트리 폴더 파일과 바이트 동일. `build_package.py`의 `EXCLUDE_NAME`에 `independent_verification_report.md`가 있어 이 보고서를 추가해도 ZIP은 변하지 않는다.

---

## 7. 감사 후 저자 측에서 해야 할 일 (감사자는 수정 금지로 미이행)

1. **M-1~M-4 수정(필수)**:
   - M-1: 원고 527–529행·국문 요약 138–140행·`theory.py` 148–150행의 부호를 고친다($\bar q$: 증가, $C_E$: 증가; 조건 $L(1-\phi)>c_v$ / $\pi L(1-\phi)>c_v$ 분리).
   - M-2: `build_tables.py` 203행을 `survival_opt`로 바꾸거나 원고 396행 문장을 $\beta^\star$ 기준으로 분리한다(0.3468 vs 0.3650).
   - M-3: 원고 332행 "lowers"를 "raises"로($\pi_c$ 0.0359→0.0473).
   - M-4: 원고 279행 "exceeds"를 "lies below"로(148.2<200), 272행 "costlier"의 기준을 명확히.
2. **m-1~m-11 정리(권장, 공개 전 처리)**: 특히 m-1(국문 결론 P1 문장)·m-2(명제 2 조건)·m-7(색인 수치)은 공개 문서의 정확성에 직결된다.
3. **자동 게이트 보강(선택)**: `verify_theory.py`의 기대 부호 표를 산문과 교차 확인하는 테스트(예: 명제 5의 인쇄 문장 문자열·부호를 단언하는 테스트)를 추가하면 M-1 같은 "코드와 인쇄 문장의 괴리"를 잡을 수 있다. 공허 검사(m-11)도 정리한다.
4. **상태 동기화(m-12)**: 이 감사 보고서가 생겼으므로 `README.md`·`README.ko.md` 검증 상태표, `manuscript_kr.md` 상단·결론 마지막 문단, `AUDIT_CHECKLIST.md`의 독립검증 항목, `knowledge/RESEARCH_INDEX.json` S23의 validation/updated를 1차 독립검증 결과(7.0/10, 조건부 보류, M 4·m 12)로 갱신한다. 수정 후에는 별도 독립검증 에이전트가 재감사해야 한다(규칙 5).
5. 수정·재빌드 순서: `build_tables.py` → `make_figures.py` → Tectonic 재컴파일 → `verify_bib.py`(live; `main.tex` 변경 시 `main_tex_sha256` 갱신) → `check_numbers.py --json`(PASS) → `build_package.py`(ZIP 재빌드, 마지막 변경) → `check_numbers.py --json` 재확인 → `platform/audit_repo.py`. `docs/` 게시와 `git commit`/`git push`는 사용자 승인 몫이다.

---

## 8. 점수 산정 근거

- **감점 없음**: 다섯 명제의 닫힌 해 공식·경계·상한·비교정태(수치)의 독립 재유도, 108조건 이론값 재계산(불일치 0), 시뮬레이션 편차·$z$-점수, 33 테스트, 14묶음 4598검사, 병합 JSON SHA-256 2회 일치·`--check` 0, 서지 45건 live 대조, 수치 감사 0불일치·G1–G4 0, Tectonic 17쪽 무경고·텍스트 동일, ZIP 151/151 바이트 동일, 개인정보 0건, 변조 16/16 탐지.
- **감점(중대 4건)**: M-1 인쇄된 명제 5의 부호 오류 2개(3개 파일에 반복, 자기 예시·자기 `verify_theory`와 모순) −1.0; M-2 P3 생존율 수치 오배정(자기 표와 모순) −0.5; M-3 P2 방향 오류 −0.3; M-4 P1 비교 역전 −0.3.
- **감점(경미 12건)**: m-1 결론 문장 −0.2; m-2 조건 누락 −0.2; m-3·m-4 경계/정의역 −0.1; m-5 docstring 부호 −0.1; m-6 반올림 −0.1; m-7 색인 수치 −0.1; m-8~m-11 −0.1 → 소계 −0.9.
- 합계: $10-1.0-0.5-0.3-0.3-0.9=\mathbf{7.0/10}$.
- **판정**: 치명 0건이나 중대 4건(인쇄된 명제의 부호 오류 + 결과 서술의 수치·방향 오류 3건)이 있어 **조건부 보류**. M-1~M-4 문구·배선 수정과 상태 동기화, 재컴파일·재패키징 후에는 수학·수치·재현성·개인정보·패키지 관점의 공개 차단 사유가 없으므로 **공개 가능**으로 판단한다.

**검증 한계**: 이 감사는 계산적·문서적 검증이다. 실제 딥페이크 사건 로그, 플랫폼 측정, 언어모델·사람 피험자 실험, 인간 동료심사는 수행하지 않았으며(연구 자체가 예시 매개변수임을 명시), 격리 사본 시뮬레이션도 제시된 모형의 구현 확인일 뿐 모형 가정의 독립 증거가 아니다.

---

## Round 2 독립 재감사 — 수정본 제2차 독립 재감사 (2026-12-23)

**검증자**: Round 1과 분리된 별도 제3자 독립검증 에이전트. Study 23의 작성·수정에 전혀 관여하지 않았고 이번 수정 작업에도 참여하지 않았다.
**검증일**: 2026-12-23 (KST)
**대상**: `TH-Lab/studies/2026-12-deepfake-watermark-provenance/` 개정본(`audit_response.md` 기록 후, 테스트 49개·매크로 220개·ZIP 152엔트리)
**격리 사본**: 저장소(`TH-Lab`) 밖의 작업공간 임시 폴더에 `TH-Lab` 전체를 그대로 복사한 미러(`.git`, 비공개 패턴 파일 `.thlab_private_patterns.txt`, `__pycache__`·`.pytest_cache` 제외)에서 모든 게이트와 변조 시험을 실행하고 감사 후 삭제했다. 소유자 전용 패턴 검사는 비공개 패턴 파일을 사본 안에 두지 않고 환경변수 `THLAB_PRIVATE_PATTERNS`로 경로만 넘겨 읽기 전용으로 적용해 별도 수행했다. 원본 연구 파일·`docs/`·`knowledge/`·Round 1 본문은 수정하지 않았고 `git commit`/`git push`도 하지 않았다. 이 보고서 하단에 이 `## Round 2 독립 재감사` 섹션을 덧붙인 것만이 유일한 쓰기이며 Round 1 본문(1–8절)은 무수정 보존했다(덧붙이기 전 SHA-256 `ab3bb762…3aaf70`). 이 섹션에도 소유자 개인정보 원문과 절대경로는 적지 않는다.

### R2-1. 종합 판정

| 항목 | Round 1 | Round 2 |
|---|---|---|
| **종합 점수** | 7.0 / 10 | **9.4 / 10** (+2.4) |
| **판정** | 조건부 보류 (중대 M-1~M-4 4건) | **공개 가능** — 기술·수학·수치·재현성·개인정보·패키지 관점의 공개 차단 사유 **0건**. 공개 전 Round 2 반영 상태 동기화(§R2-6)와 경미 문구 정리 권장 |
| **치명(C)** | 0건 | **0건** |
| **중대(M)** | 4건 (M-1~M-4) | **0건** — M-1~M-4 전건 해소 |
| **경미(m)** | 12건 (m-1~m-12) | **미해소 0건** — m-1~m-12 전건 해소, **신규 경미 2건**(N-1·N-2)과 기존 잔여 경미 1건(R-1) |
| **재현성** | 병합 JSON SHA `0f6ee34c…049068` | **SHA-256 `3799fb1ec17de91dde7abdca2115c0284a33a295e0531d0aa32351d75dfaa885` 바이트 일치** — `--force --workers 4` 2회 재실행 후 `--merge`; `--check` provenance problems 0; 파트 108개 출하본과 바이트 동일 |
| **개인정보·절대경로** | 0건 | **0건** — 텍스트 4228·PDF 88·ZIP 엔트리 8554, 일반 + 소유자 전용 패턴 |
| **변조 탐지** | 16종 전부 탐지 | 회귀 16개 + m-8 레지스트리 테스트 대상 **변조 18종 전부 탐지** |

한 줄 요약: **Round 1의 중대 4건(M-1~M-4)과 경미 12건(m-1~m-12)이 모두 실질적으로 해소됐다.** 명제 5의 부호 2개와 조건이 원고·국문 요약·`theory.py` docstring·`verify_theory.py` docstring에서 바로잡혔고, P3의 `c_q=400` 생존율은 `survival_opt`(0.3468)로 재배선됐으며, P2·P1 결과 문단의 방향·비교가 고쳐졌다. 국문 결론 P1 문장, 명제 2의 조건, P1 경계의 엄격 부등호($x_{\min}>x_b$)와 `odds>1` 정의역, P4(b) docstring·slack 조건, 반올림 두 곳, 색인 수치, 시드 간격(`SEED_STRIDE=1000`), 그림 2곳, 자격증명 문구, `verify_theory`의 공허 검사 10개, 상태 동기화까지 확인됐다. 격리 사본에서 전 게이트가 PASS했고(49 테스트, 14묶음 4598검사 0실패, 병합 JSON SHA 일치, 서지 45/45 live, 수치 감사 0불일치·G1–G4 0·220매크로, Tectonic 17쪽 무경고·텍스트 동일, ZIP 152/152 바이트 동일, 개인정보 0), 독립 재유도로 108조건의 이론 블록을 전부 다시 계산해 불일치 0건을 확인했으며, 변조 18종을 모두 잡았다. 남은 것은 문서 정합성 신규 경미 2건·잔여 1건과 Round 2 결과를 반영하는 공개 전 상태 동기화뿐이다.

### R2-2. Round 1 결함 전건 해소 검증

| ID | Round 1 결함 요지 | Round 2 확인 내용(직접 대조·재실행) | 판정 |
|---|---|---|---|
| **M-1** (중대) | 명제 5 비교정태 부호 2개($\bar q$, $C_E$)가 반대 | `paper/main.tex` 534–539행: "$a_{\min}$ increases in $\phi$ and $\bar q$ and decreases in $\pi$; … $a_{\rm switch}$ increases in $c_v$ and $\phi$ and decreases in $L$ and $\pi$ (for $\pi$ when $L(1-\phi)>c_v$) and increases in $C_E$ (when $\pi L(1-\phi)>c_v$)". `manuscript_kr.md` 139–142행·`src/theory.py` 153–156행 docstring·`src/verify_theory.py` 11–13행 docstring도 같은 내용·조건. 독립 중앙 유한차분: $\partial a_{\min}/\partial\bar q=[\pi(1-\phi)/(1-\pi)]/\bar q^2>0$(구간 $\bar q=0.5\to0.8$에서 $0.95\to0.9875$), $\partial a_{\rm switch}/\partial C_E=[\pi L(1-\phi)-c_v]/[(1-\pi)C_E^2]>0$(기준 $\pi L(1-\phi)>c_v$; $C_E=100\to200$에서 $0.5105\to0.7553$), 반대편 $L=10,c_v=20$에서는 $C_E$ 부호 음·$\pi$ 부호 양. "decreases in …$\bar q$" 옛 문구는 원고·국문·docstring에 0건. 회귀 테스트 `test_audit_m1_p5_signs_match_printed_proposition_and_code` PASS, 변조 T1 탐지 | **해소** |
| **M-2** (중대) | P3 `c_q=400` 생존율 오배정(0.3650 vs 0.3468) | `src/build_tables.py` 203행 `SurvoptCqFourHundred = …["survival_opt"]`, 471행 매크로 배선; `paper/macros.tex` 183행 `\WmSurvoptCqFourHundred`=0.3468, `\WmSurvstarCqFourHundred` 부재; `paper/main.tex` 402–403행 "with survival $\WmSurvoptCqFourHundred$"; 표 `tab_p3_strength.tex` `cq400` 행 $S_{\rm opt}=0.3468$. 결과 JSON `p3_cq400`: `survival_opt`=0.3468027, `survival_star`=0.3650396, `beta_opt`=1.2247449, 항등식 $1-0.8/1.2247=0.3468$ 재계산 일치. 회귀 테스트 `test_audit_m2_survival_macro_is_survival_opt_at_cq400` PASS, 변조 T3 탐지 | **해소** |
| **M-3** (중대) | P2 `d=0.60`에서 $\pi_c$ 방향을 "lowers"로 서술 | `paper/main.tex` 337–339행 "raises the collapse prior to $\WmPicDzeroSix$ and lowers the critical spoofing rate to $\WmSigmacDzeroSix$"; 결과 JSON `p2_d06` $\pi_c=0.0473166$(기저 0.0359에서 상승), $\sigma_c=0.0217969$(기저 0.0324에서 하락). "lowers the collapse prior" 0건. 회귀 테스트 `test_audit_m3_weaker_detector_raises_collapse_prior` PASS, 변조 T4 탐지 | **해소** |
| **M-4** (중대) | P1 $c_a^{\rm crit}=148.2$가 "$c_a=200$을 초과"("exceeds")로 서술 | `paper/main.tex` 277–284행 "lowers the threshold and raises the evasion intensity required to strip the mark (the critical per-unit cost falls)" 및 "which lies below the baseline $c_a=\WmCa$, so the baseline attacker stays out ($c_a>c_a^{\rm crit}$)"; 결과 JSON `p1_s25` $x_{\min}=0.6748649$, $c_a^{\rm crit}=148.1778<200$; `p1_pi10` $x_{\min}=0.8709828$, $c_a^{\rm crit}=114.8128$; `p1_base` $x_{\min}=0.3636427$, $c_a^{\rm crit}=274.9952$. "which exceeds the baseline $c_a" 0건. 회귀 테스트 `test_audit_m4_critical_cost_lies_below_baseline_ca` PASS, 변조 T5 탐지 | **해소** |
| **m-1** (경미) | 국문 결론 P1 문장의 $s$ 방향·지칭 오류 | `manuscript_kr.md` 172–178행: "워터마크가 더 강할수록($s$가 클수록) 지우는 데 더 많은 강도($x_{\min}$)가 필요해 기준 공격 비용($c_a=200$)으로는 진입하지 못하고, 단위 비용 문턱($c_a^{\rm crit}$)은 오히려 낮아집니다. 최적 임계값 $t^{\star}$는 $s$에 대해 $t^{\star}<s$일 때만 올라가고, 신호가 임계값보다 약한 상태($t^{\star}>s$)에서는 방향이 뒤집힙니다…". 옛 문장("공격 비용이 비쌀수록 이 문턱은 높아집니다") 0건. 독립 확인: $c_a^{\rm crit}(s=2.5)=148.18<275.0$, $x_{\min}$ $0.3636\to0.6749$. 회귀 테스트 `test_audit_m1_korean_conclusion_s_direction_is_corrected` PASS, 변조 T6 탐지 | **해소** |
| **m-2** (경미) | 명제 2 $\sigma_c$의 $\alpha$ 단조 조건 누락 | `paper/main.tex` 323–324행 "(for $\pi<1/(1+d)$; otherwise it increases in $\alpha$)", `manuscript_kr.md` 54행, `src/theory.py` 54–55행 docstring. 독립 확인: $\partial\sigma_c/\partial\alpha=[\pi d/(1-\pi)-1]/(1-\alpha)^2$, $\pi=0.05,d=0.8$ 음, $\pi=0.7,d=0.8$ 양. 회귀 테스트 `test_audit_m2_sigma_c_alpha_condition` PASS, 변조 T7 탐지. 경계점 문구는 신규 N-2 참조 | **해소** |
| **m-3** (경미) | P1 편집 상한 경계 등호 처리($\ge$→$>$) | `paper/main.tex` 259–261행 명제 1·693–694행 부록 증명 "$x_{\min}>x_b$ (at equality the attack succeeds)", `manuscript_kr.md` 44–45행, `src/theory.py` 33행 docstring·314–317행 `p1_protected`가 `math.log(s / t) > theta * x_b`. P1 21조건의 $x_b$(0.3·0.5·1.0)와 $x_{\min}$ 값 사이에 등호 사례 0건(수치 불변). 회귀 테스트 `test_audit_m3_p1_protected_is_strict_at_equality` PASS, 변조 T8 탐지 | **해소** |
| **m-4** (경미) | P1 $s_b=\sqrt{2\ln\text{odds}}$ 정의역 `odds>1` 누락 | `paper/main.tex` 246–248행 "…when $(1-\pi)C_A/(\pi C_M)>1$ (otherwise there is no boundary and $t^{\star}<s$ for every $s>0$)", `manuscript_kr.md` 37행 "단 $s_b$는 odds$>1$일 때만 정의되고 그 밖에는 경계 없이 모든 $s>0$에서 $t^{\star}<s$이다". 회귀 테스트 `test_audit_m4_sb_domain_requires_odds_above_one` PASS, 변조 T9 탐지 | **해소** |
| **m-5** (경미) | `theory.py` P4(b) docstring 가중치 몫 부호 오류 | `src/theory.py` 123–127행: "binding-cap threshold increases in b (if t_i* > 0) and in every weight share that raises K, and decreases in A_cap, H_i and pi_i; in the slack regime t_i^0 increases in s and C_A, decreases in pi_i and H_i, and increases in b when t_i^0 > s/2 (decreases when t_i^0 < s/2)". 옛 문구("decreases in A_cap, H_i, pi_i and every weight share") 0건. 독립 확인: $\partial t_i^\star/\partial w_0>0$, $\partial t_i^0/\partial b=(t_i^0-s/2)/b$. 회귀 테스트 `test_audit_m5_p4b_weight_share_sign_in_docstring` PASS, 변조 T10 탐지 | **해소** |
| **m-6** (경미) | 반올림 불일치 2곳(606.3→606.2, `pi035` 행 π=0.04→0.035) | `manuscript_kr.md` 108행 "$L_{NW}=606.2>L_{NC}=542.1$"(606.3 0건), `paper/macros.tex` 93행 `\WmLNWTwoFive`=606.2, 표 `tab_p4_menu.tex` `incons` 행 $L_{NW}=606.2$. `src/build_tables.py` 649행 P1 표 π 열 "%.3f": `tab_p1_threshold.tex` `pi035` 행 `0.035`(다른 행 0.050·0.020·0.100·0.250). $k_W=24.25$, $L_{NW}=24.25/(0.05\times0.8)=606.25$ 재계산 일치. 회귀 테스트 `test_audit_m6_rounding_pi035_and_LNW` PASS, 변조 T2 탐지 | **해소** |
| **m-7** (경미) | `RESEARCH_INDEX.json` S23 P1 수치(0.830/120.5→0.8710/114.8)·한계 서술 | `knowledge/RESEARCH_INDEX.json` S23 `key_numbers` P1: "x_min=0.8710 and c_a^crit=114.8 at pi=0.10", "at s=2.5 c_a^crit=148.2 < baseline c_a=200", "signal boundary s_b = 1.634 (defined for odds>1; none otherwise)"; P3: "c_q=400 gives beta_opt=1.2247 and survival_opt 0.3468 (survival_star 0.3650 at the unconstrained beta*=1.2599)"; P4(a): "L_NW=606.2 > L_NC=542.1". `limitations[2]`가 조건부 부호 목록(P1 $s$, P2 $\sigma_c$의 $\alpha$($\pi<1/(1+d)$), P3 $\beta^\star$의 $\rho$·$p$, P4(b) $t_i^0$의 $b$($t_i^0-s/2$ 부호), P5 $a_{\rm switch}$의 $C_E$·$\pi$)을 실제 명제 표기와 일치시켰고, 그 근거로 `paper/main.tex` 460–463행·`manuscript_kr.md` 120–122행·`src/theory.py` 126–127행에 P4(b) 비제약 $b$ 조건부 부호가 인쇄돼 있다. 회귀 테스트 `test_audit_m7_index_p1_pi10_numbers_match_manuscript`·`test_audit_m7_p4b_slack_b_condition_printed` PASS, 변조 T11·T15 탐지 | **해소** |
| **m-8** (경미) | 인접 조건 복제 시드 29개 겹침 | `src/experiments.py` 49–50행 `SEED_BASE = 2026122301`, `SEED_STRIDE = 1000`; 475행 `seed = SEED_BASE + SEED_STRIDE * i`; 54·76행 `CONSTANTS`·`run_constants()`에 stride 기록(병합 JSON `meta.constants.SEED_STRIDE=1000`). 결과 JSON 108조건 시드가 모두 `base+1000*i`, 간격 1000, 복제 구간 $[seed, seed+29]$ 쌍별 비겹침(겹침 0쌍), 파트 108개 시드 일치. `test_registry_unique_ids_and_seeds`가 `SEED_STRIDE > N_SEEDS`와 구간 비겹침을 단언. 재실행 최대 편차 재계산: P1 0.000508(→0.00051), P2 0.001350, P3 0.000483, P4(a) 1.278333, P4(b) 0.085380, P5 0.242333으로 README·색인과 일치; $|z|$ 최대 3.419(`p4_L61` `cost_N`), 324셀 중앙값 0.678, $|z|>4$ 0건. 변조 T17 탐지 | **해소** |
| **m-9** (경미) | 그림의 "시뮬레이션 점" 표현 2곳 | `src/make_figures.py` 140–150행: fig3(a)는 기저와 같은 매개변수($c_q,\rho,p,s_0,t,D_{max}$) 조건만 "grid condition optimum"으로 표시; fig4(b) 202–219행은 막대그래프만 그려 이론 임계값 점·"simulated threshold point" 범례가 없다(소스에 문구 0건). `paper/main.tex` 613–615행 그림 3 캡션에 "the optima of the baseline-parameter grid conditions (open circles)" 명시. 그림 4개 `figures/`와 `paper/figures/` 바이트 동일(G3 0). 회귀 테스트 `test_audit_m9_figures_do_not_label_theory_points_as_simulated` PASS, 변조 T14 탐지. 배치 관찰은 O-2 참조 | **해소** |
| **m-10** (경미) | P2 자격증명 "lose to the prior" 표현 | `paper/main.tex` 344–346행 "does the credential turn more likely wrong than right ($q_{\rm cred}=\WmQCredHi>1/2=\pi_c^{\rm cred}$)"; "lose to the prior" 0건. $\phi=v$이면 $q_{\rm cred}=\pi=0.55>1/2$. 회귀 테스트 `test_audit_m10_credential_wording` PASS, 변조 T13·T18 탐지 | **해소** |
| **m-11** (경미) | `verify_theory.py` 공허 검사 10개 | `src/verify_theory.py` 149–151행이 항등적으로 0인 "fpr triv"를 실제 항등식 `abs(p1_fpr(-t)+p1_fpr(t)-1)<1e-15`와 `abs(p1_miss(t,s)-p1_fpr(s-t))<1e-15`로 교체(검사 수 4598 유지, `g1_threshold_routes` 111검사). `verify_theory.py` AST 자체 스캔에서 `×0.0` 자기상쇄·`X-X` 검사 0건. 실행 2회 모두 14묶음 4598검사 0실패, 최대 잔차 1.516e-07, `results/theory_verification.json` SHA-256 `ad256e04426e9f0ea54e4f6774719da8d4aa1843efdc684c6813671f8b03654a` 동일·출하본과 바이트 동일, 최상위·묶음별 벽시계 필드 없음(묶음 키는 `name, checks, fails, n_fail, max_residual`뿐). 회귀 테스트 `test_audit_m11_verify_theory_has_no_vacuous_identity_check` PASS, 변조 T12 탐지 | **해소** |
| **m-12** (경미) | 1차 감사 결과 상태 문구 동기화 | `README.md` 9행·검증표·한계, `README.ko.md` 9·74·105–106행, `manuscript_kr.md` 11–13·228–230행, `AUDIT_CHECKLIST.md` Independent verification 절(1차 완료·전건 수정·2차 대기), `paper/main.tex` 71–74·649·662–665행, `knowledge/RESEARCH_INDEX.json` S23 `validation.measured`·`not_run`·`open_gaps`·`limitations`·`artefacts`·`updated`가 1차 7.0/10·조건부 보류·16건 수정·2차 대기 상태로 일치. 회귀 테스트 `test_audit_m12_status_sync_first_round_and_reaudit_pending` PASS, 변조 T16 탐지. `AUDIT_CHECKLIST.md` 42행 교훈 범위 표기는 신규 N-1 참조 | **해소** |

### R2-3. 전 게이트 격리 사본 재실행 결과

모든 명령은 저장소 밖 격리 사본(비공개 패턴 파일 없음)에서 실행했다.

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 49 passed** (첫 실행 0.86 s, 재실행 0.45 s) |
| 이론 독립경로 검증 (2회) | `python3 src/verify_theory.py` ×2 | **PASS — 14묶음, 4598검사, 실패 0, 최대 잔차 1.516e-07**; 두 실행 모두 `results/theory_verification.json` SHA-256 `ad256e04426e9f0ea54e4f6774719da8d4aa1843efdc684c6813671f8b03654a`로 출하본·Round 1 값과 바이트 동일. 벽시계 필드(`seconds`/`time` 등) 없음, 공허 검사 0건 |
| 실험 강제 재실행 (2회) | `python3 src/experiments.py --workers 4 --force && python3 src/experiments.py --merge` ×2 | **PASS — 108조건**(21 P1·20 P2·18 P3·20 P4(a)·10 P4(b)·19 P5). 병합 JSON SHA-256 **`3799fb1ec17de91dde7abdca2115c0284a33a295e0531d0aa32351d75dfaa885`**(기대값과 바이트 일치, 2회 동일). 108개 파트 출하본과 바이트 동일 |
| 출처 검사 | `python3 src/experiments.py --check` | `provenance problems: 0` (exit 0) |
| 참고문헌 실시간 검증 | `python3 src/verify_bib.py` (live) | **PASS — 45/45 일치(arXiv 40·DOI 5), 인용 45, 오류 0**; `results/bib_verification.json` SHA-256 `ce5e8b5171f0e8ffaf1a7af478459ccf7427c7fcb48fbb8bcf53bd05582e27ec`(출하본과 바이트 동일), `inputs.main_tex_sha256` `893adc985b2f34cdad94e5febdece6e577ba129f903a7d4c1c849a4dc48a461a` = 현재 `paper/main.tex`, `refs_bib_sha256` `191f0e09b1b9476ad8a814bb4815b4562039c53a241f5897421651dde0b0c252` = 현재 `paper/refs.bib` |
| 수치 감사 (live) | `python3 src/check_numbers.py --json` | **VERDICT: PASS (0 mismatches)** — 매크로 220/주장 220, 재생성 불일치 0, 수식 주장 26/26 실패 0, 산문 수 불일치 0, 매크로-숫자 오타 0, PDF 17쪽, 표 10/10, 그림 4/4, 서지 live exit 0 PASS, **G1–G4 0/0/0/0**, part provenance 0, **ZIP 바이트 동일성 0** |
| Tectonic 빌드 | `tectonic -X compile main.tex` (paper/에서) | **exit 0, 17쪽**, LaTeX 경고·Overfull/Underfull·미정의 참조 **0**(환경 Fontconfig 안내 1줄만). 17쪽 추출 텍스트(55,419자)가 출하 `paper/main.pdf`와 **완전 동일**; 바이트는 PDF 생성시각 메타데이터만 다름(정상). 중간 파일 잔여 0 |
| ZIP 바이트 동일성 | `deepfake_watermark_package.zip` 152엔트리 직접 대조 | **PASS — 152/152 바이트 동일**, `zipfile.testzip() is None`, 엔트리 정렬, 단일 최상위 폴더 `2026-12-deepfake-watermark-provenance/`, 고정 시각 2026-12-23 00:00:00, 캐시·로그 없음. `independent_verification_report.md`·`.thlab_private_patterns.txt` **미포함**, `audit_response.md` 포함. 폴더에서 ZIP에 없는 파일은 이 보고서와 ZIP 자신뿐. ZIP SHA-256 `75de4641cef98f3d2ad7efb0b4550dd1d611d4e2e68aab6f3c57409c02126787`, `paper/main.pdf` SHA-256 `ee1f9ba006c87cc1c9aabc65d6088d16aa2906905769fd77aed95a7d4d19872d` |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` (미러) | **AUDIT PASS** — RESEARCH_INDEX 스키마 OK, 플랫폼 문서 OK, G1(45개 테스트 파일) 0, G2(22개 스터디) 0, G3(23개 스터디) 0, G4 0, 5e(9개 Round-2 스터디·36개 문서) 0, `docs/validate_site.py --strict` OK, 개인정보 스캔 0건(텍스트 4228·PDF 88·ZIP 엔트리 8554). 소유자 전용 패턴을 환경변수 경로로 적용한 별도 실행도 0건 |
| 루트 허브 동기화 테스트 | `python3 -m pytest -q tests` (미러 루트) | 4 failed / 31 passed — README·`AUDIT_CHECKLIST.md`가 밝힌 대로 S23이 색인에는 있고 `docs/`는 이 핸드오프에서 수정하지 않아 허브 동기화 테스트 4개만 실패하는 **예상 상태**(L-148) |

> **독립 재유도**: `src/theory.py`를 import하지 않고 명제 1–5의 닫힌 해를 정의에서 직접 구현한 스크립트로 결과 JSON 108조건의 `theory` 블록 전부를 조건 매개변수에서 다시 계산했다. **불일치 0건**, 최대 상대차 1.506e-15. 시뮬레이션 편차·$|z|$·시드 비겹침·파트-병합 일치도 이 스크립트로 재계산해 위 수치와 일치를 확인했다.
> **실행 순서**: `verify_theory.py` ×2 → `experiments --force/--merge` ×2 → `--check` → `verify_bib.py` live → Tectonic → `check_numbers.py --json` 순으로 돌려 ZIP 게이트가 끝까지 PASS함을 확인했다. `independent_verification_report.md`는 ZIP 제외 대상이므로 이 Round 2 섹션을 덧붙여도 ZIP 152엔트리와 그 바이트는 변하지 않는다.

### R2-4. 변조 탐지 시험 (격리 사본, 회귀 16개 + m-8 레지스트리 테스트)

격리 사본에서 파일을 한 곳씩 고의로 변조하고 `python3 -m pytest -q tests`를 실행한 뒤 원본 사본으로 되돌렸다. **18종 변조 전부 해당 회귀 테스트가 FAIL(exit 1)**했다.

| 시험 | 변조 내용 | 기대 탐지(실제 FAIL 테스트) | 결과 |
|---|---|---|---|
| T1 | `paper/main.tex` 명제 5를 옛 부호($\bar q$ 감소)로 원복 | `test_audit_m1_p5_signs_match_printed_proposition_and_code` | **FAIL** (1 failed, 48 passed) |
| T2 | `paper/tables/tab_p1_threshold.tex` `pi035` 행 π `0.035`→`0.04` | `test_audit_m6_rounding_pi035_and_LNW` | **FAIL** (1 failed, 48 passed) |
| T3 | `paper/macros.tex` `\WmSurvoptCqFourHundred` `0.3468`→`0.3650` | `test_audit_m2_survival_macro_is_survival_opt_at_cq400` | **FAIL** (1 failed, 48 passed) |
| T4 | `paper/main.tex` P2 "raises the collapse prior"→"lowers" | `test_audit_m3_weaker_detector_raises_collapse_prior` | **FAIL** (1 failed, 48 passed) |
| T5 | `paper/main.tex` P1 "lies below the baseline"→"exceeds" | `test_audit_m4_critical_cost_lies_below_baseline_ca` | **FAIL** (1 failed, 48 passed) |
| T6 | `manuscript_kr.md` 결론 P1을 옛 문장("공격 비용이 비쌀수록 이 문턱은 높아집니다")으로 원복 | `test_audit_m1_korean_conclusion_s_direction_is_corrected` | **FAIL** (1 failed, 48 passed) |
| T7 | `paper/main.tex` 명제 2의 $\alpha$ 조건구 삭제 | `test_audit_m2_sigma_c_alpha_condition` | **FAIL** (1 failed, 48 passed) |
| T8 | `src/theory.py` `p1_protected`의 `>`를 `>=`로 원복 | `test_audit_m3_p1_protected_is_strict_at_equality` (+ 코드 해시 `test_merged_results_integrity`) | **FAIL** (2 failed, 47 passed) |
| T9 | `paper/main.tex` 명제 1의 `odds>1` 정의역 문구 삭제 | `test_audit_m4_sb_domain_requires_odds_above_one` | **FAIL** (1 failed, 48 passed) |
| T10 | `src/theory.py` P4(b) docstring을 옛 잘못된 가중치 몫 문장으로 원복 | `test_audit_m5_p4b_weight_share_sign_in_docstring` (+ 코드 해시) | **FAIL** (2 failed, 47 passed) |
| T11 | `knowledge/RESEARCH_INDEX.json` S23 P1 `0.8710/114.8`→`0.830/120.5` | `test_audit_m7_index_p1_pi10_numbers_match_manuscript` | **FAIL** (1 failed, 48 passed) |
| T12 | `src/verify_theory.py` 새 항등식 메시지를 "fpr triv"로 원복 | `test_audit_m11_verify_theory_has_no_vacuous_identity_check` | **FAIL** (1 failed, 48 passed) |
| T13 | `paper/main.tex` "turn more likely wrong than right"→"lose to the prior" | `test_audit_m10_credential_wording` | **FAIL** (1 failed, 48 passed) |
| T14 | `src/make_figures.py` 범례를 "simulated threshold point"로 원복 | `test_audit_m9_figures_do_not_label_theory_points_as_simulated` | **FAIL** (1 failed, 48 passed) |
| T15 | `paper/main.tex` 명제 4(b)의 slack $b$ 조건부 부호 문구 삭제 | `test_audit_m7_p4b_slack_b_condition_printed` | **FAIL** (1 failed, 48 passed) |
| T16 | `README.md`의 `7.0/10` 전부를 `8.0/10`으로 변조 | `test_audit_m12_status_sync_first_round_and_reaudit_pending` | **FAIL** (1 failed, 48 passed) |
| T17 | `src/experiments.py` `SEED_STRIDE = 1000`→`1` | `test_registry_unique_ids_and_seeds` (+ 코드 해시) | **FAIL** (2 failed, 47 passed) |
| T18 | `paper/main.tex`에 "lose to the prior" 문구 삽입 | `test_audit_m10_credential_wording` | **FAIL** (1 failed, 48 passed) |

회귀 16개는 모두 공허하지 않으며(G1 0), 변조가 들어오면 실제로 FAIL한다. 무변조 사본은 49 passed이고 변조 시험 후 전 파일이 원본 사본과 바이트 동일하게 복원됐다(전체 트리 `diff` 차이 0).

### R2-5. 신규·잔여 항목

**신규 경미 (2건, 수치·수학 무관)**

- **N-1 (경미·문서)**: `AUDIT_CHECKLIST.md` 42행이 1차 감사 뒤 추가한 교훈 범위를 "L-149–L-150"으로 적었으나 실제로는 L-149(시드 간격)·L-150(인쇄 문장·경계·정의역)·L-151(매크로 필드 배선)·L-152(공허 검사) 네 건이 반영돼 있다(`knowledge/LESSONS_LEARNED.md` 2395·2412·2434·2452행). 같은 폴더 `audit_response.md` 28·191행은 "L-149~L-152"로 올바르다. 괄호 목록도 "printed proposition signs/boundary words and vacuous verifier identities"로 세 주제만 들어 L-151이 빠져 있다. 권고: "L-149–L-152"로 범위를 고치고 괄호에 매크로 배선을 추가한다(수치·게이트 영향 없음).
- **N-2 (경미·문구)**: m-2를 고치며 명제 2에 넣은 "(for $\pi<1/(1+d)$; otherwise it increases in $\alpha$)"(`paper/main.tex` 324행)와 같은 내용의 `manuscript_kr.md` 54행("그 밖에는 증가한다"), `src/theory.py` 54–55행 docstring("(otherwise sigma_c increases in alpha)")은 경계점 $\pi=1/(1+d)$에서 $\partial\sigma_c/\partial\alpha=[\pi d/(1-\pi)-1]/(1-\alpha)^2=0$(그 점에서 $\sigma_c\equiv1$)이므로 그 한 점에서는 "증가"가 아니다. 권고: "decreases for $\pi<1/(1+d)$, is constant at $\pi=1/(1+d)$, and increases for $\pi>1/(1+d)$"처럼 등호점을 분리한다(수치·결과 영향 없음).

**기존 잔여 경미 (1건, Round 1 미지적, 수치 영향 없음)**

- **R-1 (경미·문서)**: `src/theory.py` 52행 docstring은 "credible iff pi < pi_c^cred = v/(v + phi)", 365행 docstring은 "below which a verified credential is credible"로 엄격 부등호를 쓰지만, 원고 명제 2(`paper/main.tex` 320행 "$q_{\rm cred}\le 1/2$ iff $\pi\le\pi_c^{\rm cred}$")와 국문 요약 59행은 $\le$다. 등호에서 $q_{\rm cred}=1/2$이므로(예: $\phi=0.05,v=0.90$에서 $\pi_c^{\rm cred}=0.9474$, 그 점의 $q_{\rm cred}=0.5$) 명제 쪽 $\le$가 맞다. docstring을 $\le$·"at or below"로 맞추면 된다. Round 1 결함 목록에 없던 기존 문구다.

**비차단 관찰**

- **O-1**: 이 Round 2 섹션이 추가되면 "2차 재감사 대기/미실행" 상태 문구가 낡는다. 현 시점 문서들(`paper/main.tex` 초록 71–74행·649행·662–665행, `README.md` 9행·검증표·한계, `README.ko.md` 9·74·105–106행, `manuscript_kr.md` 11–13·228–230행, `AUDIT_CHECKLIST.md` Independent verification 체크박스, `audit_response.md` 머리·5·7절, `knowledge/RESEARCH_INDEX.json` S23 `validation.not_run`·`open_gaps`·`limitations`·검증 key number)은 Round 1 시점 기준으로는 정확했지만, Round 2 결과(9.4/10, 공개 가능, 미해소 0, 신규 경미 N-1·N-2·잔여 R-1)를 반영해 동기화하는 것이 공개 전 필요하다(G2가 국문 요약 상단과 색인을 함께 검사하므로 함께 수정).
- **O-2**: fig3(a)의 주황색 원은 `p3_base`(H=2000)·`p3_H1200`(H=1200)·`p3_H5000`(H=5000) 세 조건의 최적점인데, 그려진 곡선은 H=1000·2000·5000 세 개뿐이라 H=1200 점(β≈1.243, C≈1158.6)이 어떤 곡선 위에도 놓이지 않고 곡선 사이에 떠 있다. 캡션 문구 "optima of the baseline-parameter grid conditions"는 각 점이 자기 H의 곡선 위에 있다는 뜻으로는 읽히지만 그려진 곡선과 짝이 맞지 않는다. H=1200 곡선을 추가하거나 H∈{1000,2000,5000} 조건만 표시하면 시각적 혼동이 사라진다(수치·결과 영향 없음).
- **O-3**: 자동 게이트는 산문·주석·체크리스트의 의미 정합성(예: N-1의 교훈 번호, N-2·R-1의 등호 규약)을 감시하지 않는다. 수치·재현성·ZIP·개인정보 게이트는 이번에도 전부 작동했고, 명제 인쇄 문장의 부호·경계는 1차 감사 뒤 추가된 회귀 테스트가 잡는다.
- **O-4**: 검증 한계는 Round 1과 같다. 수학·코드·수치·서지·개인정보·패키지의 계산적 검증이며, 실제 딥페이크 사건 로그·플랫폼 측정·언어모델·사람 피험자 실험과 인간 동료심사는 수행하지 않았다(연구 자체도 하지 않았다고 명시). 모든 매개변수는 예시값이다.

### R2-6. 공개 전 남은 단계 (감사자는 수정 금지로 미이행)

1. **경미 문구 정리(권장, 차단 아님)**: N-1(`AUDIT_CHECKLIST.md` 42행 L-149–L-150→L-149–L-152에 L-151 추가), N-2(명제 2의 $\pi=1/(1+d)$ 등호점을 "constant"로 분리; 원고·국문·docstring), R-1(`theory.py` 52·365행 docstring의 `<`→`\le`). 수치·수식·결과 변경은 없다.
2. **Round 2 반영 상태 동기화(필수, 공개 전)**: 위 O-1 위치들에 Round 2 결과를 반영한다. `paper/main.tex`을 고치면 `verify_bib.py`(live)로 `main_tex_sha256`을 갱신하고, `build_tables.py`·`make_figures.py` → Tectonic 재컴파일 → `check_numbers.py --json` → `build_package.py`(ZIP 재빌드, 마지막 변경 단계) → `platform/audit_repo.py` 순으로 다시 돌려 ZIP 바이트 동일·G1–G4 0·개인정보 0을 재확인한다. `independent_verification_report.md`는 ZIP 제외이므로 이 Round 2 기록 자체는 ZIP 152엔트리와 그 바이트를 바꾸지 않는다.
3. **게시·커밋은 사용자 승인 몫**: `docs/` 게시와 `git commit`/`git push`는 이 감사 범위 밖이며 수행하지 않았다.

### R2-7. 점수 산정 근거와 검증 한계

- **가점(강점)**: Round 1의 중대 M-1~M-4와 경미 m-1~m-12가 모두 요구대로, 때로는 요구 범위를 넘어 해소됐다. 명제 5의 부호·조건이 네 곳에서 일치하고 독립 유한차분으로 확인됐으며, P3 생존율은 매크로·표·결과 JSON 항등식이 모두 0.3468로 맞고, P2·P1 결과 문단의 방향·비교와 국문 결론 P1 문장이 정확하다. P1 경계는 엄격 부등호와 `odds>1` 정의역이 명제·증명·국문·코드에 통일되고, P4(b) slack $b$ 조건이 명제에 인쇄돼 "각 명제에 조건이 적혀 있다"는 한계 서술이 사실이 됐다. 시드 간격 변경 뒤에도 병합 JSON SHA-256 `3799fb1e…dfaa885`가 기대값과 바이트 일치하고 $|z|$ 최대 3.42·$|z|>4$ 0건으로 몬테카를로 일관성이 유지된다. 격리 사본 게이트 전부 PASS(49 테스트, 14묶음 4598검사 0실패·최대 잔차 1.516e-07, 220매크로·26수식 주장·10표·4그림, G1–G4 0, 서지 45/45 live, Tectonic 17쪽 무경고·텍스트 동일, ZIP 152/152 바이트 동일, 개인정보 0), 독립 재유도 108조건 불일치 0, 변조 18종 전부 탐지.
- **감점(약점)**: (1) 문서·문구 정합성 신규 경미 2건(N-1 교훈 번호 범위, N-2 명제 2 경계점 "otherwise increases")과 기존 잔여 경미 1건(R-1 docstring `<` vs 명제 `\le`) — −0.3. (2) Round 2 반영 상태 동기화가 아직 필요하고(O-1), 자동 게이트가 산문·주석·체크리스트의 의미 정합성을 감시하지 않는 구조적 공백(O-3) — −0.3. (3) 검증 한계는 Round 1과 동일하게 실제 현장 로그·피험자·언어모델 실험과 인간 동료심사가 없다는 점이며, 이는 연구가 스스로 밝힌 범위 한계다.
- **점수**: 위 감점을 반영해 **9.4 / 10**(Round 1 7.0 대비 +2.4).
- **판정**: **공개 가능**. 치명·중대 0건, Round 1 결함 미해소 0건. 공개 전 Round 2 반영 상태 동기화(§R2-6)와 경미 문구 3건 정리를 권장하며, 이는 연구의 수학·수치·재현성·개인정보·패키지 무결성을 막는 결함이 아니다.
