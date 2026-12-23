# 독립검증 보고서 — Study 24 (S24) 「바닥으로의 경쟁인가 공동 기준인가: AI 조기 배포 경쟁, 감사 붕괴와 공동 안전 기준의 임계」

- **대상**: `TH-Lab/studies/2026-12-ai-race-safety-standards/` (Study 24, `S24`, 2026-12-23 로컬 완결본)
- **감사자**: 제3자 독립검증 에이전트 (작성·수정 에이전트와 분리, TH-Lab `AGENTS.md` 규칙 5)
- **감사일**: 2026-12-23 (KST)
- **감사 중 작성한 파일**: 이 보고서(`independent_verification_report.md`) 1개뿐이다. 연구 코드·원고·PDF·ZIP·`knowledge/`·`docs/`는 수정하지 않았고 `git commit`/`git push`도 하지 않았다.
- **격리 방법**: 이 환경은 셸 호출마다 `/tmp`가 초기화되어(한 호출에서 만든 폴더가 다음 호출에서 사라짐을 확인) `/tmp` 아래에 지속 사본을 둘 수 없었다. 그래서 저장소(`TH-Lab`) 밖 작업공간의 임시 폴더에 `TH-Lab/studies/2026-12-ai-race-safety-standards/`와 `TH-Lab/knowledge/RESEARCH_INDEX.json`만으로 된 미러를 만들어 모든 게이트를 그 안에서 실행했다. 비공개 패턴 파일(`.thlab_private_patterns.txt`)은 사본에 복사하지 않았고, 소유자 전용 개인정보 검사에만 환경변수 `THLAB_PRIVATE_PATTERNS`로 원본 경로를 읽기 전용으로 넘겼다. 변조 시험은 별도의 임시 사본에서 시험마다 새로 복사해 수행했고, 감사 종료 후 임시 폴더를 모두 삭제했다. 이 보고서에는 소유자 개인정보 원문과 절대경로를 적지 않는다.

---

## 0. 종합 판정

| 항목 | 결과 |
|---|---|
| **종합 점수** | **8.0 / 10** |
| **판정** | **조건부 보류 (공개 전 중대 결함 1건 수정 필요)** |
| 치명(C) | **0건** |
| 중대(M) | **1건** — M-1 `paper/main.tex` 472·632행의 $\alpha=0.2$ 예시 수치 오배선(0.3704 vs 실제 0.1818, 자기 표 `alpha02` 행 0.1818과 모순) |
| 경미(m) | **12건** — README·색인의 낡은 시뮬레이션 편차 2개(P5 0.14393→0.14985, P4a 0.26330→0.26333), P4(a) 식 (14)의 내부영역 조건 누락, P5 "$G\le0$이면 준수 우세"의 $\theta(S+G)\ge\alpha F$ 조건 누락, P3 $H_{TM}$ 정의역 조건 및 부록의 "볼록 이차식·단일 교차" 서술 부정확, P4(b) $|A|=1$에서의 비교정태 엄밀성, P2 표 `delta07` 경계행 부동소수점 `N`, 그림 3·4 라벨 가림·겹침, 초록 "exceeds" vs 명제2 "$\ge$", P1 문단 "lower liability share"에 $\beta=0.9$ 포함, P1 "best deviation is a downward one" 문장, `verify_theory.py`의 사실상 공허 검사·집행 경계 양쪽 표본 미구현·G1 범위, `check_numbers.py` 산문 수 게이트의 한계 |

핵심 요약: **다섯 명제의 닫힌 해·경계·비교정태·정의역은 독립 재유도(연구 코드를 import하지 않고 정의에서 직접 구현)와 전수 대조에서 모두 옳았고, 104개 조건의 이론 블록·표·매크로·PDF 수치·시뮬레이션·참고문헌·ZIP·개인정보 스캔도 격리 사본에서 전부 재현되었다.** 게이트(테스트 36, 이론 검증 13묶음 979검사 0실패, `--force` 2회 병합 JSON SHA-256 일치, 참고문헌 31건 실시간 대조, 수치 감사 0불일치·G1–G4 0, Tectonic 16쪽 무경고, ZIP 149엔트리 바이트 동일, 개인정보 0건)는 출하 상태 그대로 통과했고, 적대적 변조 24종 중 결과를 바꾸는 23종은 모두 탐지됐다. 유일한 중대 결함은 계산이 아니라 **본문 예시 하나의 매크로 배선 오류**($\alpha=0.2$ 예시에 $c=40$ 조건 값 0.3704를 붙임; 실제 $\alpha=0.2$ 조건 값은 0.1818이며 이미 표에는 0.1818로 찍힘)다. 수정량은 작고(매크로 배선 1줄·문장 2곳), 이론·코드·실험·패키지는 그대로 쓸 수 있다.

---

## 1. 격리 사본 게이트 재실행 결과

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 36 passed** (7.54s) |
| 이론 독립경로 검증 (2회) | `python3 src/verify_theory.py` ×2 | **PASS — 13묶음, 979검사, 실패 0, 최대 잔차 1.269e-08**. 두 실행 모두 `results/theory_verification.json` SHA-256 `d0eceebdbf9f25a8d0e5472dbc42505823d930c3bbf97d5c1cc772a1cb6e4134`로 출하본과 바이트 동일. 저장 JSON에 `seconds`/`time` 필드 없음(그룹 키는 `name, checks, fails, n_fail, max_residual`뿐; 시각은 콘솔에만 출력). |
| 실험 강제 재실행 1회차 | `python3 src/experiments.py --workers 4 --force && python3 src/experiments.py --merge` | **PASS — 104조건** (약 104초). 병합 JSON SHA-256 `782c004df6b3dabfb6b86ce41ed0874f03a9473dfac13e02399def0c02d6a5e6` = 브리프 기대값과 일치 |
| 실험 강제 재실행 2회차 | 동일 | **PASS — SHA-256 동일** `782c004d…`; `python3 src/experiments.py --check` → `provenance problems: 0`; 파트 104개 |
| 참고문헌 실시간 대조 | `python3 src/verify_bib.py` | **PASS — 31/31 일치(arXiv 10·DOI 21), 인용 31, 오류 0**. `results/bib_verification.json` SHA-256 `fa148891d6e5bda9a06de4682c15df31818a65d775b65d7f5643690316372848` = 출하본과 바이트 동일 |
| 수치 감사 (live) | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 225 = 주장 225, 재생성 불일치 0, 수식 주장 18개 실패 0, 산문 수 불일치 0, PDF 누락 매크로 0, 매크로-숫자 오타 0, 표 10/10, 그림 4/4, PDF 16쪽, 서지 live exit 0, part provenance 0, **G1–G4 0/0/0/0**, ZIP 동일성 0. 실행 후에도 병합 JSON·ZIP 해시 불변 |
| Tectonic 빌드 | `tectonic -X compile main.tex` (`paper/`에서) | **PASS — exit 0, 16쪽**. 로그에 LaTeX 경고·Overfull/Underfull·미정의 참조 **0**(환경 안내 Fontconfig 1줄뿐). 추출 텍스트 54,162자가 출하 `paper/main.pdf`와 **완전 동일**; 바이트는 PDF 생성시각 메타데이터만 다름(정상). 중간 파일 잔여 0 |
| ZIP 바이트 동일성 | 149엔트리 직접 대조 | **PASS — 149/149 바이트 동일**, `zipfile.testzip() is None`, 정렬됨, 단일 최상위 폴더 `2026-12-ai-race-safety-standards/`, 고정 시각 2026-12-23 00:00:00, `__pycache__`/`.pytest_cache`/로그 없음, `independent_verification_report.md` 미포함. ZIP의 `paper/main.pdf` 해시 `3fbb25f8d704cb865930b76f5d40f5ad59406999a5e099b785f81b22e8da4ec9` = 출하 PDF. ZIP SHA-256 `1edf5098e00cb89f97488babd2b292cd673550f8efc3fa322afba4a96c536f1b` (재컴파일한 사본 PDF만 폴더와 달라짐—감사 중 생성된 차이이며 ZIP은 불변) |
| 개인정보·절대경로 스캔 | `check_numbers.py` G4 + 독립 스캔(폴더 텍스트, PDF 텍스트, ZIP 엔트리 텍스트·이름) | **0건** (일반 패턴 + 소유자 전용 패턴을 환경변수로 읽기 전용 적용) |

> 참고: `check_numbers.py`의 G2 게이트는 부모 저장소의 `knowledge/RESEARCH_INDEX.json`을 읽으므로, 미러가 저장소 구조를 그대로 갖도록 `TH-Lab/knowledge/RESEARCH_INDEX.json` 사본을 두고 실행했다. 원본 저장소에서는 아무것도 다시 쓰지 않았다.

---

## 2. 수학·이론 독립 재유도 (연구 코드 미사용)

`src/theory.py`를 import하지 않고 정의에서 직접 구현한 스크립트로 (a) 다섯 명제의 닫힌 해를 손 유도와 대조하고, (b) 104개 조건의 `results/race_results.json` `theory` 블록 84개 필드를 전부 다시 계산해 비교했으며(불일치 **0건**, 최대 절대차 8.0e-08 — 이는 유일하게 수치 최적화인 SLSQP 물 채우기 해와의 차이이고, 해석식 경로는 모두 1e-9 이하), (c) 인쇄된 모든 비교정태를 중앙 유한차분으로 재검사하고, (d) 모든 경계를 양쪽에서 교차 시험했다.

| 명제 | 독립 재유도 결과 | 판정 |
|---|---|---|
| **P1 배포 속도 경쟁·감사 붕괴** | $\pi_i=R\frac{w_i}{w_i+w_j}-\frac{k}{2}a_i^2-B[(1-a_i)+(1-a_j)]$, $w=1-a$. $\partial p_i/\partial a_i=-w_j/(w_i+w_j)^2$이므로 대칭 1계조건 $-\frac{R}{4(1-a)}-ka+B=0$ → $4ka^2-4(k+B)a+4B-R=0$ → $a^\star=\frac{(k+B)-\sqrt{(k-B)^2+kR}}{2k}$. $a=0$에서 도함수 $B-R/4$이므로 $B\le R/4\iff R\ge4\beta H$일 때 코너 $a^\star=0$, 이 경계는 $k$ 무관. $f(1)=-R<0$이라 근은 항상 $(0,1)$. $W=R-ka^2-2H(1-a)$ → $a^o=\min\{1,H/k\}$; $\Delta W=\int_{a^\star}^{a^o}2(H-ka)\,da=k(a^o-a^\star)^2$; 격차 $=\frac{(2-\beta)H-k+\sqrt{(k-\beta H)^2+kR}}{2k}$ ($H\le k$, $\beta H>R/4$에서 양수: $\sqrt{\cdot}>k-(2-\beta)H$). $R=0$이면 $(1-\beta)H/k$. FD 부호: $a^\star$는 $R,k$ 감소·$\beta,D,q_0$ 증가; $a^o$는 $D,q_0$ 증가·$k$ 감소; 격차는 $R,D,q_0$ 증가·$\beta$ 감소 — 인쇄와 일치. 20조건 전부 일치(최대차 1e-12 이하). | **옳음** |
| **P2 반복 게임·공동 기준** | $u_{AA}=V-c,\ u_{CA}=V-pL,\ u_{AC}=V-c-pF,\ u_{CC}=V-p(L+F)$. $c>pL$이면 $C$가 $A$를 엄밀히 우세(둘 다 비교: $c-pL>0$), $c<p(L+F)$이면 $u_{AA}>u_{CC}$. 그리피 트리거: 이탈이득 $c-pL$, 협력이득 $p(L+F)-c$, 조건 $c-pL\le\frac{\delta}{1-\delta}[p(L+F)-c]\iff \delta\ge\frac{c-pL}{pF}$. 동치 $p\ge\frac{c}{L+\delta F}$, $F\ge\frac{c-pL}{p\delta}$, $L\ge\frac{c}{p}-\delta F$, $c\le p(L+\delta F)$. $c\le pL$이면 $\delta^\star\le0$(감사 우세), $c\ge p(L+F)$이면 $\delta^\star\ge1$. FD 부호 일치. 18조건 전부 일치. | **옳음** (표 경계행 m-6) |
| **P3 규제 도구 사다리** | $a^o=\min\{1,H/k\}$, $a_N=\min\{1,\beta H/k\}$, $D_N=(1-\beta)^2H^2/(2k)$. $a_M=\bar m$($H>k\bar m$, $\bar m>a_N$)에서 $D_M=(H-k\bar m)^2/(2k)$; $D_S=\frac{((1-\beta)H-c_s)^2}{2k}$; $D_I=\lambda H-\frac{(2\lambda+\lambda^2)H^2}{2k}$; $D_T=\frac{((1-\beta)H-c_T)^2}{2k}$ — 모두 $J_z-J^o-A_z$와 대조. 교차: $H_{NS}=\frac{2kA_S+c_s^2}{2(1-\beta)c_s}$, $H_{ST}=\frac{c_s+c_T+2k(A_T-A_S)/(c_T-c_s)}{2(1-\beta)}$, $H_{TM}=\frac{c_T+\sqrt{2k(A_M-A_T)}}{1-\beta}$ ($D_M=0$ 분기), $H_{MI}=\frac{k(\bar m+\lambda)+\sqrt{k^2(\bar m+\lambda)^2-(1+\lambda)^2(k^2\bar m^2+2k(A_M-A_I))}}{(1+\lambda)^2}$ (이차식 $(1+\lambda)^2H^2-2k(\bar m+\lambda)H+k^2\bar m^2+2k(A_M-A_I)=0$의 큰 근). 기준값 $J^o=42.00$, $J_N=48.48$, $J_S=46.12$, $J_T=45.78$, $J_M=44.00$, $J_I=45.70$; $H_{NS}=10.833$, $H_{ST}=31.667$, $H_{TM}=46.481$, $H_{MI}=81.524$; $D_N=6.48,D_S=3.92,D_T=3.38,D_I=3.195,D_M=0$. FD 부호는 인쇄된 모든 비교정태와 일치($H_{NS}$의 $c_s$ 증가는 $c_s^2>2kA_S$에서만 성립—기준 $64>40$). 24조건 전부 일치. 격자 탐색 $H\in(0,86.96)$에서 도구 순서 $N\to S(10.84)\to T(31.67)\to M(46.49)\to I(81.53)$ 확인, $I$는 $a_I=1$ 포화 이후 $H\le224.8$까지 최선(그 이상은 내부영역 밖). | **옳음** (조건 누락·증명 문장 m-4) |
| **P4(a) 비대칭 기업** | 기업별 목적함수가 분리된다: $a_i^N=\min\{1,\beta H_i/k_i\}$, $a_i^o=\min\{1,H_i/k_i\}$. 내부영역 격차 $(1-\beta)H_i/k_i$, 비율 $(H_i/k_i)/(H_j/k_j)$. 기준값 $a_1^N=0.1000=a_1^o$ 아님($a_1^o=0.2500$), 격차 0.1500; $a_5^N=0.0160$, $a_5^o=0.0400$, 격차 0.0240; 비율 6.25; 총격차 0.09174; 총피해 46.942 vs 42.355; 동일 몫 격차 0.0750; 지배적 선두 비율 7.50; 꼬리 몫 총격차 0.19089 — 전부 일치. 12조건 일치(모두 $H_i/k_i\le0.5$로 내부). | **옳음** (내부 조건 누락 m-2) |
| **P4(b) KKT 물 채우기** | $\max\sum H_iS(1-e^{-\gamma e_i})/k_i$ s.t. $\sum e_i\le B$; 라그랑주조건 $\gamma SH_ie^{-\gamma e_i}/k_i=\mu$ → $e_i^\star=\frac1\gamma\ln(x_i/\mu)$, $p_i^\star=1-\mu/x_i$, $x_i=\gamma SH_i/k_i$; 예산에서 $\mu=(\prod_A x_i)^{1/|A|}e^{-\gamma B/|A|}$. 목적함수는 $e$에 대해 오목(대각 헤시안 음), 선형 제약 → KKT가 전역 최적. 기준 $x=(7.5,3.75,2.25,1.8,1.2)$, $\mu=1.5432$, 활성 $\{1,2,3,4\}$, $\psi=0.0514$, $p=(0.7942,0.5885,0.3141,0.1427,0)$, $e=(1.5811,0.8879,0.3771,0.1539,0)$, 방지피해 9.1273; 독립 SLSQP 해와 최대차 8.0e-08. $B=1$: 활성 2, $\mu=3.2166$; $B=5$: 활성 5, $\mu=0.9837$. 12조건 일치. FD 부호 일치($|A|=1$ 예외는 m-5). | **옳음** |
| **P5 잡음 감사·안전 위장** | $C$ 비용 $c+\beta Dq_H+q\alpha F$; $W$ 비용 $c_w+q\theta(S+\Delta c)+\beta D[q\theta q_H+(1-q\theta)q_L]$ → $W-C=-G+q[\theta(S+G)-\alpha F]$, $G=\Delta c-\beta D(q_L-q_H)$. $G>0,\ T>0$에서 $q\ge q^\star=G/T$. $J(q,x)=qA+Dq_L-x\Delta D-q(1-x)\theta\Delta D+xq\alpha C_F$ → $\partial J/\partial q=A+x\alpha C_F-(1-x)\theta\Delta D=0$ → $x^\star=\frac{\theta\Delta D-A}{\theta\Delta D+\alpha C_F}$ ($\theta\Delta D>A$). 커밋: $J(q^\star,1)-J(0,0)=q^\star(A+\alpha C_F)-\Delta D$. 기준 $G=5.0$, $T=29.5$, $\Delta D=50$, $q^\star=0.16949$, $x^\star=0.65789$, 두 전략 비용 37.339, $J=27.105$, 여유 47.796; $\theta=0.5$: $0.2439/0.5357$; $\theta=0.9$: $0.1299/0.7292$; $\alpha=0.2$: $q^\star=0.1818,\ x^\star=0.6098$; $A=20$: $x^\star=0.3947$; $A=5$: $0.7895$; $q_L=0.04$: $0.4110/0.4583$; $\beta=0.2$: $0.5$; $F=40$: $0.1818$; $S=60$: $0.1149$; $c=28$: $0.0375$; mixB $0.5134/0.5455$; $\theta=0.5$에서 $q^\star$·$x^\star$ FD 부호 일치. 18조건 일치. | **옳음** (경계 문장 m-3) |

**경계 양쪽 교차 시험(독립)**: P1 $R=4\beta H\pm0.1\%$와 $H=H_{\rm col}\pm0.1\%$에서 $a^\star$의 0/양수 뒤집힘 ✓; P2 $\delta=\delta^\star\pm10^{-4}$에서 잉여 부호 반전 ✓, $c=pL\pm$·$c=p(L+F)\pm$에서 $\delta^\star$의 0/1 통과 ✓; P3 $H_{NS},H_{ST},H_{TM},H_{MI}\pm0.01\%$에서 인접 도구 우열 반전 ✓, $H=k\bar m\pm0.1\%$에서 $D_M$ 0/양수 ✓; P4b $x_5=\mu\pm0.1\%$에서 활성/비활성 반전 ✓; P5 $q^\star\pm10^{-4}$에서 준수 우세 반전 ✓, $G=0$·$T=0$·$q^\star=1$·$\theta\Delta D=A\pm$에서 각각의 판정 반전 ✓.

**시뮬레이션 재현·몬테카를로 일관성**: 조건 수 $20/18/24/12/12/18=104$, 시드 30, 부트스트랩 2000. 측정 평균과 닫힌 해의 최대 편차를 결과 JSON에서 직접 재계산: P1 $0.15527$(0.15527), P2 $0.02236$(0.02236), P3 $0.37567$(0.376), P4(a) $\mathbf{0.26333}$(표·매크로 0.263), P4(b) $0.00054$(0.00054), P5 $\mathbf{0.14985}$(표·매크로 0.150) — 표·매크로와 일치하며 README의 두 값은 낡음(m-1). 439개 측정 셀의 시드 표준오차 기준 $|z|$ 최대는 3.51(`p3_H28` cost_I)이고 $|z|>4$는 0건 — 통상적 몬테카를로 잡음 범위. 두 환경의 코드가 모형 정의와 일치함도 코드 읽기로 확인(대칭 경쟁에서 $p_i=1/2$, 이탈 감사 $a_d$의 상대 확률, 반복 게임의 기하 간격 할인합 $E=\sum_{t\ge1}\delta^tp$으로 계산한 잉여가 닫힌 해와 동일, 도구별 사회비용의 부하 배수, P5 혼합 횡단면의 $J$·`audit_net` 기댓값이 닫힌 해와 동일).

---

## 3. 산문·결론·표·그림 정합성 전수 대조

`paper/main.tex`(초록·서론·명제·결과·부록), `manuscript_kr.md`(§2 연구목적·§3 결론), `README.md`/`README.ko.md`, `AUDIT_CHECKLIST.md`, `knowledge/RESEARCH_INDEX.json`(S24)의 수치·방향·조건을 공식과 하나씩 대조했다. **수식·표·매크로·PDF 수치는 check_numbers가 0불일치로 확인했고 필자도 재계산해 일치를 확인했다. 다만 아래 1곳은 원고 *문장*이 공식·자기 표와 어긋난다.**

- **어긋남 1 (M-1)**: `paper/main.tex` 472행 "raising $\alpha$ to $0.2$ gives $\RsQstarCforty$"와 632행 "(to $\RsQstarCforty$ at $\alpha=0.2$)" — `RsQstarCforty`는 `src/build_tables.py` 295행에서 조건 `p5_c40`($c=40$)에 배선되어 0.3704를 출력한다. 실제 $\alpha=0.2$ 조건(`p5_alpha02`)의 $q^\star=0.1818$이고, 같은 원고의 표 `tab_p5_wash.tex` `alpha02` 행에도 $q^\star=0.1818$이 찍힌다(표에는 조건 `c40` 행이 따로 있어 0.3704를 올바르게 보여준다). 정답 0.1818은 이미 다른 매크로 `RsQstarFforty`($F=40$)와 같은 값이다($\alpha F=0.2\times20=0.1\times40=4$). $\alpha=0.2$일 때 $x^\star=0.6098$로 내려가는 방향 서술은 옳다. `knowledge/RESEARCH_INDEX.json` S24의 "$c=40$일 때 $q^\star=0.3704$"는 올바르게 적혀 있어 원고만 틀리다.
- 그 밖의 문장·예시(초록 전체, P1–P5 결과 문단의 나머지 수치와 방향, 국문 요약 §2·§3, README 핵심 수치표, 표 10종 행 값, 표 `tab_p5_wash`의 `alpha02`=0.1818·`F40`=0.1818·`c40`=0.3704 등)는 공식·JSON·매크로와 일치했다. 특히 P3 사다리 예시(H=8 N, 12 S, 35 T, 50 M, 82 I, 86 $J_M$), P4(b)의 $x,\mu,\psi,p,e,$ 방지피해·$B=1,5$, P2의 모든 $\delta^\star$/정책임계 예시, P1의 모든 $R,k,\beta,D$ 예시가 일치한다. 다만 문장 표현상 m-8·m-9·m-10의 어색함이 있다.

**그림 검토**(`figures/fig1_race.png`~`fig4_kkt_wash.png`, `paper/figures/`와 바이트 동일):
- fig1: (a) 세 $\beta$ 곡선과 붕괴 삼각형($\beta=0.2$:24, $0.5$:60; $\beta=0.9$:108>60이라 미표시)이 이론과 일치; 조건점(주황 원) 표기는 범례에 "closed form"으로 명시. (b) 45도선과 시뮬 평균 일치. 가독성 양호.
- fig2: (a) $F=15,20,30$ 곡선의 PD 구간 경계($c=pL=2.5$, $c=p(L+F)$)와 절단이 맞음; 조건점은 PD 영역만 표시. (b) 45도선 일치. 가독성 양호.
- fig3: (a) 다섯 도구 비용곡선과 전환선은 맞으나 **상단 세로선 라벨 $H_{NS},H_{ST},H_{TM}$이 좌상단 범례 상자 뒤에 가려 읽히지 않는다**($H_{MI}$만 보임). (b) 제목이 "(interior regimes)"인데 $D_I$ 곡선을 내부영역 경계($a_I<1\iff H<k/(1+\lambda)=86.96$) 너머인 $H=92$까지 그린다(그 구간에서도 $D_I>0$이라 그림이 음수로 내려가지는 않음).
- fig4: (a) 물 채우기 곡선·물높이·기업별 점은 맞으나 **"firm 3", "firm 4", "firm 5" 주석이 점·곡선과 겹친다**(firm 4는 점 위, firm 3은 빨간 점선 위, firm 5는 0 근처 점에 붙음). firm 점(원·사각형)이 범례에 없다. (b) $q^\star$·$x^\star$ 곡선과 조건점이 맞고, $x^\star$ 사각형 조건점은 범례에 없다.

---

## 4. 발견 결함

### 치명(C) — 0건

### 중대(M) — 1건

#### M-1. $\alpha=0.2$ 예시 수치 오배선 — 0.3704는 $c=40$ 조건의 값, 실제 $\alpha=0.2$는 0.1818
- **위치**: `paper/main.tex` 472행, 632행; `src/build_tables.py` 295행(`d["QstarCforty"] = _cond(res, "p5_c40")["theory"]["q_star"]`); 배선표 511행 부근 `add("RsQstarCforty", ...)`.
- **사실**: $\alpha=0.2$($c=32,c_w=2,\beta=0.5,D=1000,q_H=0.01,q_L=0.06,\theta=0.7,S=40,F=20,A=10,C_F=30$)이면 $G=5$, $T=\theta(S+G)-\alpha F=0.7\times45-0.2\times20=27.5$, $q^\star=5/27.5=\mathbf{0.1818}$, $x^\star=(35-10)/(35+0.2\times30)=\mathbf{0.6098}$. 등록 조건 `p5_alpha02`의 결과 JSON도 `q_star=0.1818`, `x_star=0.6098`이다. 매크로가 참조하는 `p5_c40`은 $c=40$ 조건으로 $G=13$, $T=35.1$, $q^\star=\mathbf{0.3704}$ — 표 `tab_p5_wash.tex` 10행(`c40 & 40 & … & 0.3704`)과 5행(`alpha02 & … & 0.20 & … & 0.1818`)에 둘 다 찍혀 있어 원고 문장이 자기 표와 모순된다. 등록 조건 `p5_alpha02`는 표에만 쓰이고 어떤 매크로·파생값에도 연결되지 않았다.
- **원인**: 매크로 이름(`QstarCforty`)과 배선(`p5_c40`)을 $\alpha=0.2$ 예시 자리에 잘못 사용. `check_numbers.py`의 산문 수 검사는 "그 수가 어느 매크로 값이든 있으면 통과"하는 방식이라(557–560행 `if normalize(lit) in values: continue`) 이 오배선을 잡지 못했다(m-12).
- **권고**: `build_tables.py`에서 `d["QstarAlphaZeroTwo"] = _cond(res, "p5_alpha02")["theory"]["q_star"]`(0.1818)를 추가해 `main.tex` 472·632행에 연결하거나, 올바른 값(0.1818)을 이미 가진 `RsQstarFforty`를 쓰거나 문장을 "raising $\alpha$ to $0.2$ gives $q^\star=0.1818$ (and lowers $x^\star$ to $0.6098$)"로 고친다. `QstarCforty`는 `c=40`을 가리키는 이름 그대로 쓰지 않거나 삭제한다. 수치·이론 변경 없음(매크로 배선·문장 2곳).

### 경미(m) — 12건

#### m-1. README·색인의 낡은 시뮬레이션 편차 2개
- **위치**: `README.md` 70행, `README.ko.md` 64행, `knowledge/RESEARCH_INDEX.json` S24 `key_numbers`(P4(a) 2번째·P5 5번째 항목) 및 `validation.measured` 3번째 항목.
- **사실**: 결과 JSON에서 직접 재계산한 최대 편차는 P5 $\mathbf{0.149855}$(`p5_base` `cost_wash`: 측정 37.4888 vs 이론 37.3390), P4(a) $\mathbf{0.263333}$(`p4a_equal` `harm_2`: 9.8633 vs 9.6). 문서의 0.14393은 P5의 **2번째** 큰 값(`p5_A20` `J`: 0.143929), 0.26330은 0.26333의 끝자리 오기. 생성 표 `tab_sim_summary.tex`와 매크로 `RsPfiveDev=0.150`, `RsPfourADev=0.263`은 올바르다(원고 본문·초록은 매크로를 쓰므로 영향 없음).
- **권고**: 두 README와 색인 문장을 "P4(a) 0.26333, P5 0.14985"로 맞춘다.

#### m-2. P4(a) 식 (14)과 뒤 문장의 내부영역 조건 누락
- **위치**: `paper/main.tex` 368–374행(`eq:asym`), `src/theory.py` 100–103행 docstring.
- **사실**: $\min\{1,\cdot\}$를 쓴 직후 격차 $a_i^o-a_i^N=\frac{(1-\beta)H_i}{k_i}$, 비율 $(H_i/k_i)/(H_j/k_j)$, "선두가 절대 격차도 가장 크다"를 조건 없이 적었다. 이는 $H_i/k_i\le1$(내부영역)에서만 참이다. 반례: $\beta=0.4$, $H_i/k_i=2$이면 $a_i^o=1$, $a_i^N=0.8$, 실제 격차 $0.2$ vs 공식 $1.2$; 선두 $H/k=2$(격차 $0.2$)보다 후발 $H/k=1.5$(격차 $0.4$)가 더 크다. 12개 조건 모두 $H_i/k_i\le0.5$로 내부라 수치 영향 없음(`p4_gap` 코드는 `min` 차이로 올바르게 계산).
- **권고**: "in the interior regime $H_i/k_i\le1$ (all baseline conditions)" 또는 "while both audits are interior" 단서를 붙인다.

#### m-3. 명제 5 "$G\le0$이면 준수 우세"의 조건 누락
- **위치**: `paper/main.tex` 445행, `src/theory.py` 137–140행(`p5_qstar` docstring), `manuscript_kr.md` 120행.
- **사실**: $G\le0$이어도 $T=\theta(S+G)-\alpha F<0$이면 $q$가 클 때 위장이 더 싸다($W-C=-G+qT$). 반례(모형 안): $c=26.9,c_w=2,\beta=0.5,D=1000,q_H=0.01,q_L=0.06$($G=-0.1$), $\theta=0.7,S=40,\alpha=0.5,F=60$ → $T=-2.07$; 코드 `p5_qstar`는 0.0을 돌려주지만 `p5_gap(q=1)=-1.97<0`으로 위장이 싸다. 즉 "$G\le0$ 준수 우세"는 $\theta(S+G)\ge\alpha F$일 때만 참이다(기준 매개변수에서는 $G\le0$ 구간에서 항상 $T>0$이라 영향 없음).
- **권고**: "If $G\le0$ and $\theta(S+G)\ge\alpha F$ compliance is dominant; if $\theta(S+G)\le\alpha F$ auditing cannot deter; the two cases overlap when $G\le0$ and $\theta(S+G)<\alpha F$, where compliance holds only for $q<-G/T$"처럼 조건을 분리.

#### m-4. P3 $H_{TM}$ 정의역 조건 누락과 부록의 "볼록·단일 교차" 서술 부정확
- **위치**: `paper/main.tex` 328행, 717–718행; `src/theory.py` 88–95행.
- **사실**: $H_{TM}=[c_T+\sqrt{2k(A_M-A_T)}]/(1-\beta)$는 $D_M=0$ 분기($H\le k\bar m$)에서 $J_T=J_M$을 푼 해이므로 $H_{TM}\le k\bar m$일 때만 유효하다(기준 46.48≤80 ✓; 코드 docstring은 $c_T>c_s$, $A_M>A_T$, "$H_{MI}$ above the mandate ceiling"만 적음). 또 부록 717행 "each $J_z$ is the sum of convex quadratics and constants, the transitions … are at most one crossing each"는 정확하지 않다: $H\le k$에서 $J_N,J_S,J_T$는 $H$에 대해 **오목**($H^2$ 계수 $\frac{(1-\beta)^2-1}{2k}<0$), $J_I$도 오목이며, $J_T$와 $J_M$은 전역 $H$에서 두 번 교차한다($H_{TM}=46.48$과 $H\approx170.6$; 후자는 $a_T>1$ 포화 구간이며 $I$가 더 싸서 사다리에 영향 없음). 기준 내부영역에서 사다리 순서는 격자 탐색으로 확인됨.
- **권고**: $H_{TM}$ 공식에 "when $H_{TM}\le k\bar m$"를 명시하고, 부록 문장을 "pairwise differences between $N,S,T$ are linear in $H$; $J_M$ is piecewise and its crossing with $T$/$I$ is the larger root in the stated branch" 정도로 고친다.

#### m-5. P4(b) 비교정태 문장이 $|A|=1$에서 엄밀하지 않음
- **위치**: `paper/main.tex` 384–390행.
- **사실**: "p_i* increases in … its own $H_i$ and decreases in $k_i$"와 "$e_i^\star$ increases in $B$ and its own $H_i$ and decreases in $k_i$"는 활성 집합이 1개 기업이면 $p_i^\star=1-e^{-\gamma B}$, $e_i^\star=B$가 되어 $H_i,k_i$에 무관하다(약단조). 기준 활성 4개라 수치 영향 없음.
- **권고**: "on a fixed active set with $|A|\ge2$" 단서.

#### m-6. P2 표 `delta07` 경계행이 부동소수점 때문에 `N`으로 찍힘
- **위치**: `paper/tables/tab_p2_repeat.tex` 11행(`delta07 … -0.000 & N`), `results/race_results.json` `p2_delta07`(이론 잉여 $-4.44\times10^{-16}$, `sustained=0.0`).
- **사실**: $\delta=\delta^\star=0.7$에서 명제 2는 $\delta\ge\delta^\star$이므로 유지 가능(잉여 0)인데, `surplus >= 0.0` 비교가 부동소수점 $-\!4.4\times10^{-16}$ 때문에 0으로 떨어져 표가 "−0.000, N"을 보여 준다. 본문에 이 행을 인용하지는 않음.
- **권고**: 영(0) 허용오차(예: $\ge-10^{-12}$)로 `sustained`를 판정하거나 표에서 경계행을 `weakly sustained`로 표시.

#### m-7. 그림 라벨 가림·겹침과 내부영역 표기
- **위치**: `src/make_figures.py` 149행(`ax.text(thr, ax.get_ylim()[1], …)`), 207행(`annotate("firm %d" …)`), 167–184행(fig3(b) $D_I$ 곡선·제목); 그림 `fig3_instruments.png`, `fig4_kkt_wash.png`.
- **사실**: fig3(a) 좌상단 범례가 $H_{NS},H_{ST},H_{TM}$ 라벨을 가려 읽히지 않는다($H_{MI}$만 보임). fig4(a) "firm 3/4/5" 주석이 점·곡선과 겹치고 firm 표식이 범례에 없다. fig3(b) 제목은 "(interior regimes)"지만 $D_I$ 곡선이 $a_I<1$ 경계($H=86.96$) 너머까지 그려진다($H\le92$ 구간에서 값은 양수). fig4(b) $x^\star$ 사각형 조건점은 범례에 없다.
- **권고**: fig3(a) 라벨을 전환선 위·범례 밖(또는 축 상단 별도 y)에 두거나 범례를 아래로 옮긴다; fig4(a) 주석에 오프셋을 더 주거나 firm 4·5를 다른 방향으로 밀고 firm 표식을 범례에 추가; fig3(b)는 표본 구간을 내부영역으로 자르거나 제목에 "(formula beyond $a_I=1$ extrapolated)" 명시.

#### m-8. 초록 "exceeds $\delta^\star$" vs 명제 2 "$\delta\ge\delta^\star$"
- **위치**: `paper/main.tex` 46–47행 vs 265행.
- **사실**: 명제 2와 부록은 $\delta\ge\delta^\star$가 필요충분(등호에서 잉여 0, 유지)이라 하는데 초록은 "exceeds"($>$)로 적어 등호를 배제한다.
- **권고**: "reaches" 또는 "is at least"로 수정.

#### m-9. P1 문단의 "a lower liability share"에 $\beta=0.9$ 포함
- **위치**: `paper/main.tex` 234–237행.
- **사실**: "a lower liability share gives $a^\star=0.0664$ at $\beta=0.2$, $0.0095$ at $\beta=0.1$ and $0.4492$ at $\beta=0.9$" — $\beta=0.9$는 더 높은 책임 비중이다(값 자체는 맞음).
- **권고**: "a different liability share" 또는 "a lower share gives … at $\beta=0.2,0.1$; a higher share gives $0.4492$ at $\beta=0.9$"로 분리.

#### m-10. P1 "The best deviation is a downward one" 문장의 근거 부족
- **위치**: `paper/main.tex` 230–231행.
- **사실**: 균형이 내부 최적이므로 위·아래 어느 방향 이탈도 손실이다. 기준에서 $a-0.1$ 이탈 이득 $-0.27003$, $a+0.1$ 이탈 이득 $-0.27283$으로 아래쪽 손실이 0.0028만 작아 "더 낫다"는 주장은 참에 가깝지만, 원고는 위쪽 이득($\RsDevgain=-0.273$)만 보여 준다. 시뮬레이션의 `dev_gain`도 위쪽 이탈($a_d=\min(0.99,a+0.1)$)로 정의된다.
- **권고**: "any unilateral deviation lowers the payoff (raising $a$ by 0.1 gives $-0.273$)"로 쓰거나, 아래·위 두 이득을 함께 제시.

#### m-11. `verify_theory.py`의 사실상 공허한 검사·집행 경계 양쪽 표본 미구현·G1 범위
- **위치**: `src/verify_theory.py` 441–442행(`… if (ao < 1.0 and aN < 1.0) else True`), 629–634행(집행 경계), 모듈 docstring 13–17행; `src/check_numbers.py` `check_vacuous_tests`(tests/만 스캔); `tests/test_race_safety.py` `test_verify_theory_has_no_self_cancelling_check`(문자열 "* 0.0"/"0.0 *"만 검사).
- **사실**: (i) 634행 `g.check(emargin(A) > 0.0 or emargin(A) < 0.0, "P5 enforcement margin defined")`은 정확히 0/NaN일 때만 실패하는 사실상 공허 검사다. 바로 위 주석 "solve numerically and sample both sides"와 모듈 docstring·README 검증표·`AUDIT_CHECKLIST.md` 37–40행이 약속한 **집행 경계 $q^\star(A+\alpha C_F)=\Delta D$의 양쪽 표본은 구현되어 있지 않다**(다른 경계들은 모두 구현됨). (ii) 441–442행의 삼항 조건은 내부영역이 아닐 때 검사를 통과시킨다(현 P4A_SETS 4개는 모두 내부라 실행되지 않음). (iii) G1은 `tests/*.py`만 AST 스캔하므로 `verify_theory.py`의 공허 검사는 잡지 못한다 — 변조 M24(검사 조건을 `True or …`로 바꿈)가 어떤 게이트에도 걸리지 않았다.
- **권고**: 집행 경계를 $A$에 대해 풀어 $\pm$ 양쪽에서 `enforce_margin` 부호 반전을 검사하고, "defined" 검사를 실제 값 비교로 바꾸며, docstring/README 표의 경계 목록을 실제 구현과 일치시킨다. G1 스캔을 `src/verify_theory.py`의 `g.check(True …)`·`or True` 패턴까지 확장.

#### m-12. `check_numbers.py` 산문 수 게이트의 의미 한계(오배선 M-1을 통과시킴)
- **위치**: `src/check_numbers.py` 551–558행(`values = {normalize(v) for v in mac.values()}` … `if normalize(lit) in values: continue`).
- **사실**: 산문 번호 검사는 수치 리터럴이 "어떤 매크로 값이든" 있으면 통과시키므로, 잘못된 조건에 배선된 매크로(0.3704가 다른 매크로 `RsQstarCforty`로 존재)는 잡지 못한다. 이번 M-1이 게이트 0불일치로 통과한 이유다.
- **권고**: 문장에 매크로가 있으면 그 매크로 이름→주장 스펙 대조까지 확인하거나, 파생 키(예: `derived:QstarCforty` ← `p5_c40`)와 문장에 적힌 매개변수 표기를 사람·정규식으로 교차 점검하는 표를 만든다.

---

## 5. 적대적 변조 시험 (격리 사본, 24종)

각 변조는 원본 사본을 새로 복사한 별도 임시 폴더에서 적용했고(원본·검증 미러 불변), 시험마다 게이트/테스트를 실행해 탐지 여부를 기록했다.

| # | 변조 | 실행 게이트 | 탐지 | 주요 근거 |
|---|---|---|---|---|
| M01 | `theory.py` $R_{\rm col}$ 4→5 | pytest | ✅ | `test_p1_foc_soc_and_collapse_boundary` 등 실패 |
| M02 | `theory.py` 붕괴 조건 $B\le R/4\to B\le R/3$ | pytest | ✅ | 실패 |
| M03 | `theory.py` $\delta^\star$ 분모 $pF\to p(F+L)$ | pytest | ✅ | 실패 |
| M04 | `theory.py` $H_{NS}$ $c_s^2\to2c_s^2$ | pytest | ✅ | 실패 |
| M05 | `theory.py` $D_S$ 부호 $(1-\beta)H-c_s\to+c_s$ | pytest | ✅ | 실패 |
| M06 | `theory.py` $\mu$ 닫힌 해 지수 $-2\gamma B/k$ | pytest | ✅ | 실패 |
| M07 | `theory.py` $q^\star=G/(T+1)$ | pytest | ✅ | 실패 |
| M08 | `build_tables.py` 매크로 배선 `RsGap`←`Wloss` | check_numbers | ✅ | value_mismatches 1(`RsGap: macro 6.6733 vs json 0.3653`), regenerated 1, PDF 누락 1, zip 2 |
| M09 | 병합 JSON `p1_base` meas.mean +0.5 | check_numbers | ✅ | regenerated 4, PDF 누락 3, zip 5 |
| M10 | 파트 JSON `p1_base` meas.mean +1e-9 | pytest | ✅ | `test_part_hash_tamper_detection`/`test_merged_results_integrity` 실패 |
| M11 | `experiments.py` `SEED_STRIDE=1000→10` | pytest | ✅ | 1차 변조는 docstring 문자열을 바꿔 미탐지(시험 스크립트 오류); 할당문만 바꾼 재시험에서 `assert 10 > 30` 실패로 탐지 |
| M12 | `figures/fig1_race.png`에 1바이트 추가 | check_numbers | ✅ | G3 `differs byte-wise from paper/figures`, regenerated 1, zip 1 |
| M13 | `main.tex` 식 `eq:astar` $kR\to2kR$ | check_numbers | ✅ | formula fails 1(`eq:astar snippet not found`), bib stale(main_tex 해시), zip 1 |
| M14 | `main.tex` 산문에 "123.456" 추가 | check_numbers | ✅ | prose_number_mismatches 1(`line 659: 123.456`) |
| M15 | 테스트 파일에 `assert True` 추가 | check_numbers | ✅ | G1 `tests/test_race_safety.py:433: vacuous assertion` |
| M16 | `README.md`에 개인 이메일(소유자 로컬파트) 추가 | check_numbers | ✅ | G4 `personal email`, `personal email local part` 2건 |
| M17 | `manuscript_kr.md` "979검사"→"980검사" | check_numbers | ✅ | G2 `status metric '980 검사' not in RESEARCH_INDEX[S24]` |
| M18 | `paper/refs.bib` 제목 필드 추가 | check_numbers | ✅ | bibliography `record is stale: refs_bib_sha256 does not match refs.bib` |
| M19 | `tables/tab_p1_race.tex` 셀 0.2347→0.9999 | check_numbers | ✅ | regenerated 1, zip 1 |
| M20 | `main.tex` 인쇄 연산자 $R\ge4B\to R>4B$ | pytest | ✅ | `test_printed_collapse_operator_is_strict` 실패 |
| M21 | `theory.py` P1 보수 부호 $-\beta\to+\beta$ | pytest | ✅ | 실패 |
| M23 | `theory.py` $x^\star$ 분자 $\theta\Delta D-A\to+A$ | pytest | ✅ | 실패 |
| M24 | `verify_theory.py` 검사 조건을 `True or …`로 | verify_theory | ❌ | 통과(rc 0) — G1의 스캔 범위 밖(→ m-11) |
| M25 | `results/macro_claims.json` 스펙 `derived:Astar→Aopt` | check_numbers | ✅ | FAIL(zip identity; 재생성으로 `macro_claims.json` 복원) |

집계: 24종 중 **23종 탐지**, 1종(M24: 검사 자체를 공허하게 바꾸는 변조 — 결과 수치는 불변) 미탐지. M11은 시험 스크립트가 docstring을 바꾼 1차 시도를 고친 뒤 탐지.

---

## 6. 수정 권고 우선순위

1. **M-1(필수)**: `paper/main.tex` 472·632행의 $\alpha=0.2$ 예시에 `p5_alpha02` 값(0.1818)을 배선하거나 `RsQstarFforty`로 대체. `build_tables.py` 295행 부근에 `p5_alpha02` 파생 키 추가. 수정 후 `python3 src/build_tables.py && cd paper && tectonic -X compile main.tex && cd .. && python3 src/build_package.py && python3 src/check_numbers.py --json`(live bib 포함) 재실행. 이때 `paper/main.tex`가 바뀌므로 `verify_bib.py` 재실행(또는 check_numbers의 live 서지 게이트가 자동 갱신)·ZIP 재빌드 순서를 지킬 것(L-155).
2. **m-1**: README 두 곳·`RESEARCH_INDEX.json`의 P4(a)/P5 최대 편차를 0.26333/0.14985로 정정(색인 G2 토큰과 충돌하지 않게).
3. **m-2~m-5**: 명제 문장의 정의역·조건 단서 보강(P4a 내부영역, P5 $G\le0$의 $T\ge0$, $H_{TM}\le k\bar m$, $|A|\ge2$, 부록 "볼록·단일교차" 문장).
4. **m-6~m-8**: 표 경계행 부동소수점 처리, 그림 라벨·범례·내부영역 표기, 초록 "exceeds" 수정, P1 문단 표현(m-9·m-10), `verify_theory` 공허 검사·집행 경계 양쪽 표본(m-11), 산문 수 게이트 보강(m-12).

---

## 7. 재현 명령 (격리 사본 기준)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py                      # -> results/theory_verification.json
python3 src/experiments.py --workers 4 --force
python3 src/experiments.py --merge
python3 src/verify_bib.py                         # live arXiv/Crossref
python3 src/check_numbers.py --json               # live bib 포함
cd paper && tectonic -X compile main.tex && cd ..
python3 src/experiments.py --check
```

**감사 종료 상태**: 위 재실행으로 사본의 산출물은 출하본과 동일한 해시를 유지했다(병합 JSON `782c004d…`, 이론 검증 `d0eceebd…`, 서지 검증 `fa148891…`, ZIP `1edf5098…`). 사본의 `paper/main.pdf`만 재컴파일로 메타데이터가 달라졌고 텍스트는 동일하다. 모든 임시 폴더는 삭제했으며, 원본 `TH-Lab`에는 이 보고서 1개만 추가했다.

---

## Round 2 — 수정본 2차 독립 재감사 (2026-12-23)

- **대상**: Round 1 결함 13건(M-1, m-1~m-12) 수정본 `TH-Lab/studies/2026-12-ai-race-safety-standards/` (Study 24, `S24`). Round 1 원문(위 `## 0`~`## 7` 전체)은 한 글자도 수정하지 않고 그대로 보존했으며, 이 `## Round 2` 섹션만 파일 끝에 append했다.
- **감사자**: 제3자 독립검증 에이전트(작성·수정 에이전트와 분리, `AGENTS.md` 규칙 5). 이번 재감사에서 수정한 파일도 이 보고서 1개뿐이다. 코드·원고·PDF·ZIP·`audit_response.md`·`docs/`·`knowledge/`·Git은 건드리지 않았다.
- **격리 방법**: 저장소(`TH-Lab`) 밖 임시 작업 폴더에 `studies/2026-12-ai-race-safety-standards/`와 `knowledge/RESEARCH_INDEX.json`만으로 된 미러를 만들어 모든 게이트를 그 안에서 실행했다. 비공개 패턴 파일은 미러에 복사하지 않았고, 소유자 전용 패턴 검사에만 환경변수 `THLAB_PRIVATE_PATTERNS`로 원본 파일을 읽기 전용으로 넘겼다. 적대적 변조는 시험마다 새 격리 사본(변조→게이트 실행)에서 수행했고, 감사 종료 후 임시 폴더를 모두 삭제했다. 이 섹션에는 소유자 개인정보 원문과 절대경로를 적지 않는다.

### R2.0 종합 판정

| 항목 | Round 1 | Round 2 |
|---|---|---|
| **종합 점수** | 8.0 / 10 | **9.2 / 10** (Round 1 대비 **+1.2**) |
| **판정** | 조건부 보류 | **공개 가능** (권고: N-3·N-4 문구 정밀화, N-1·N-2 테스트 보강 — 모두 비차단) |
| 치명(C) | 0건 | **0건** |
| 중대(M) | 1건 (M-1) | **0건** |
| 기존 미해소 | — | **0건** — Round 1 결함 13건(M-1, m-1~m-12) 전건 해소 확인 |
| 신규 경미(N) | — | **4건** — N-1·N-2(회귀 테스트 강도), N-3(새 코너 문장의 정의역), N-4(부록 보험 내부영역 표기) |

핵심 요약: **Round 1 지적 13건은 전부 실제로 해소됐다.** M-1은 `paper/main.tex`의 $\alpha=0.2$ 예시 두 곳이 `p5_alpha02`의 값(0.1818 / 0.6098)으로 배선됐고 자기 표 `tab_p5_wash`의 `alpha02` 행과 일치하며 `RsQstarCforty` 잔존은 0건이다. 게이트는 격리 사본에서 전부 PASS했다(단위 테스트 50 passed, 이론 검증 13묶음 1,103검사 0실패·2회 동일 해시·벽시계 필드 없음, `experiments --check` provenance 0·AST `code_sha256` 불변·병합 JSON SHA-256 `782c004d…` 일치, 참고문헌 live 31/31, 수치 감사 227매크로 0불일치·G1–G4 0·ZIP 동일성 0, Tectonic 17쪽 무경고·텍스트 동일, ZIP 150엔트리 바이트 동일·개인정보 0). 적대적 변조 22건 중 의미 게이트가 탐지한 것은 20건이고, 미탐지 2건은 새 회귀 테스트의 검사 강도 문제(N-1·N-2)로 원고·수치·패키지에는 영향이 없다. 새로 쓴 P4(a) 코너 문장(N-3)과 부록 P3 보험 내부영역 문구(N-4)는 수학적 정밀화가 필요하지만, 기준 조건과 인쇄된 수치·결론에는 영향이 없다.

### R2.1 Round 1 결함 13건 해소 확인

| 항목 | 확인 내용(수정본 기준) | 판정 |
|---|---|---|
| **M-1** (중대) | `paper/main.tex`의 $\alpha=0.2$ 예시 두 곳(문장 삽입으로 Round 1의 472·632행 → **482–483·646–647행**으로 이동)이 `\RsQstarAlphaZeroTwo`(0.1818)·`\RsXstarAlphaZeroTwo`(0.6098)를 출력. `results/race_results.json` `p5_alpha02`(q*=0.181818, x*=0.609756)와 `tab_p5_wash.tex` `alpha02` 행(0.1818 / 0.6098) 일치. `QstarCforty`/`RsQstarCforty`는 `main.tex`·`macros.tex`·`build_tables.py`·`macro_claims.json`에 0건(남은 문자열은 `audit_response.md` 설명과 재발을 막는 테스트의 부재 단언뿐). `c40` 행 0.3704는 그대로. 직접 계산 5/27.5=0.181818, (35−10)/(35+0.2·30)=0.609756. | **해소** |
| **m-1** | `README.md` 72행·`README.ko.md` 66행·`knowledge/RESEARCH_INDEX.json` S24 `key_numbers`(P4(a)·P5)·`validation.measured`가 0.26333 / 0.14985. 결과 JSON에서 직접 재계산한 최대 편차도 P4(a) **0.263333**(`p4a_equal` `harm_2`)·P5 **0.149855**(`p5_base` `cost_wash`)로 일치. 옛 값 0.26330·0.14393은 문서·색인에 0건. | **해소** |
| **m-2** | `paper/main.tex` 376–380행 P4(a)에 내부영역 $H_i/k_i\le1$ 조건과 포화 코너 서술, 초록 52행, `manuscript_kr.md` 95–99행, `theory.py` P4(a) docstring, 색인 S24에 동기화. 반례 테스트 2종과 `verify_theory.py` `P4A_SETS` 포화 코너($H_1/k_1=1.1$, 후발 격차>선두 격차) 추가. | **해소** (코너 공식 정의역 → N-3) |
| **m-3** | `paper/main.tex` 명제 5(453–456행)·부록 P5·`manuscript_kr.md` 122–126행·`theory.py` docstring에 "G≤0 **그리고** θ(S+G)≥αF이면 약우세 / G>0 그리고 θ(S+G)≤αF이면 억제 불가 / 겹침 G≤0, T<0은 q>G/T에서 위장 우세"로 분리. `verify_theory.py` `g5_wash_routes`에 겹침 구간 양쪽 표본(q=G/T=0.0483 전후 부호 반전)과 G≤0, T≥0 준수 우세 검사 추가. | **해소** |
| **m-4** | 명제 3 335–336행 "where $H_{TM}$ is the root on the mandate branch $D_M=0$ and is valid when $H_{TM}\le k\bar m$", 부록 P3 731–741행에 오목 이차식($H^2$ 계수 음)·N/S/T 쌍별 선형·천장 분기 두 번째 교차(H≈170.7>k, 그 지점 $J_I<J_T$) 서술 정정. `verify_theory.py` `g3_instrument_routes`가 분기·$D_M(H_{TM})=0$·두 번째 교차를 검사. | **해소** (보험 내부영역 표기 → N-4) |
| **m-5** | 명제 4(b) 400–407행 "On a fixed active set with $|\mathcal A|\ge2$ … (when $|\mathcal A|=1$ the single active firm has $p_i^\star=1-e^{-\gamma B}$ and $e_i^\star=B$, independent of $H_i,k_i$)", `theory.py` docstring 동기화. `verify_theory.py` `g4b_kkt_routes`에 $B=0.05$의 $|\mathcal A|=1$ 검사 추가. | **해소** |
| **m-6** | `tab_p2_repeat.tex` `delta07` 행이 **`0.000 & Y`**, `delta06` N·`delta09` Y 유지, 캡션에 $10^{-12}$ 허용오차 명시. `build_tables.py` `BOUNDARY_TOL=1e-12`, 실험 JSON 원시값·코드 해시는 불변. 직접 계산 잉여 −4.44e−16. | **해소** |
| **m-7** | `fig3_instruments.png`·`fig4_kkt_wash.png` 재생성본 **육안 확인**: fig3(a) 범례가 오른쪽 아래로 가서 $H_{NS},H_{ST},H_{TM},H_{MI}$ 라벨 모두 읽힘; fig3(b) 제목 "(interior regimes $a_z<1$)"·표본이 $H\le k/(1+\lambda)=86.96$에서 절단·경계선 표시·캡션(552–556행) 갱신; fig4(a) firm 1~5 주석이 점·곡선과 겹치지 않고 원($p_i^\star$)·사각형($e_i^\star$) 범례 추가; fig4(b) $x^\star$ 사각형 조건점 범례 추가. 재생성본이 `figures/`와 `paper/figures/`에 바이트 동일. | **해소** (테스트 비고유성 → N-2) |
| **m-8** | 초록 47행 "if and only if the discount factor is at least $\delta^\star$", 결론 677행 "only at or above a discount threshold"; "exceeds $\delta^\star$" 0건. | **해소** |
| **m-9** | `paper/main.tex` 236–239행 "a lower liability share gives … at $\beta=0.2$ and … at $\beta=0.1$, while a higher share gives … at $\beta=0.9$". | **해소** |
| **m-10** | `paper/main.tex` 230–232행 "every unilateral deviation lowers the payoff: … raising $a$ by 0.1 is $\RsDevgain=-0.273<0$ and … lowering it by 0.1 is $\RsDevgainDown=-0.270<0$". "The best deviation is a downward one" 0건. 테스트가 부호·차이 0.0028을 확인. | **해소** |
| **m-11** | `verify_theory.py` 676–691행: 집행 경계를 $A_e=\Delta D/q^\star-\alpha C_F$로 풀어 잔차 $<10^{-10}$·양쪽 표본(±1e−4) 부호 반전·커밋 항등식 $J(q^\star,1)-J(0,0)=q^\star(A+\alpha C_F)-\Delta D=-\mathrm{emargin}$을 각 P5 집합에서 검사. 구 "emargin>0 or <0" 삭제. `g4a` `else True` 삼항 제거·포화 코너 별도 검사. docstring 경계 목록이 구현과 일치. `check_numbers.py` G1이 `src/*.py`까지 AST 스캔(진리 상수·`or True`·`else True`·`x>0 or x<0`·메시지 인자). 검사 979→**1,103**, 공허 검사 0건. | **해소** (허용오차 완화 내성 → N-1) |
| **m-12** | `test_audit_m12_condition_macros_are_bound_to_the_matching_condition_and_sentence`가 P5 조건 파생 매크로 **16개**의 `macro_claims` spec(`derived:` 키)·조건 hyper의 변경 매개변수 집합·결과 JSON 값·`main.tex` 절의 매개변수 표기까지 대조. 배선을 `p5_theta09`로 바꾸고 재생성·재패키징한 변조(T08b)에서 이 테스트가 실패함을 확인. 산문 수 게이트의 일반 한계는 `audit_response.md`에 명시. | **해소** |

### R2.2 전 게이트 격리 사본 재실행

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 50 passed** (9.14s; 기존 36 + 감사 회귀 14) |
| 이론 독립경로 검증 ×2 | `python3 src/verify_theory.py` ×2 | **PASS — 13묶음, 1,103검사, 실패 0, 최대 잔차 1.269e−08**. 두 실행 모두 `results/theory_verification.json` SHA-256 `f93ccc1948d442252cbe2d7078b4852be896e844f10927aa08e6593fc26f872a`로 출하본과 바이트 동일. 구성: g1_race_routes 102, g1_statics 15, g2_repeat_routes 175, g2_statics 25, g3_instrument_routes 99, g3_statics 35, g4a_asym_routes 200, g4a_statics 11, g4b_kkt_routes 246, g4b_statics 18, g5_wash_routes 148, g5_statics 20, g_high_precision 9. 저장 JSON 키는 `groups, n_checks, n_fail, worst_residual, verdict`와 그룹별 `name, checks, fails, n_fail, max_residual`뿐이고 `seconds`/`time` 등 벽시계 필드 없음(시각은 콘솔에만 출력). |
| 실험 provenance | `python3 src/experiments.py --check` | **PASS — `provenance problems: 0`**, 파트 104개. 독립 구현한 AST 정규화 해시(문서화용 docstring 제거 후 `ast.unparse`)가 `theory.py 84e9bb5b…`, `env_continuous.py 0c86cede…`, `env_market.py d1542adf…`, `experiments.py d47cfe31…`, 번들 **`code_sha256 = 753cf289ebe20c3e6fe4c95ea60af6159a860ad51a8c28b1edd3257ca1358bef`**로 병합 JSON `meta`·104개 part `provenance`와 모두 일치. 병합 JSON SHA-256 **`782c004df6b3dabfb6b86ce41ed0874f03a9473dfac13e02399def0c02d6a5e6`** = 브리프 기대값. |
| 참고문헌 실시간 대조 | `python3 src/verify_bib.py` | **PASS — 31/31 일치(arXiv 10·DOI 21), 인용 31, 오류 0**. `results/bib_verification.json` SHA-256 `bc09cde6662d25c843c6949096ac3cd20867abb97016def56985cc51f59322fd`로 출하본과 바이트 동일. |
| 수치 감사 (live) | `python3 src/check_numbers.py --json` | **PASS (0 mismatches)** — 매크로 **227** = 주장 **227**, `value_mismatches` 0, 재생성 불일치 0, 미사용·미정의 0, 표 10/10, 그림 4/4, PDF **17쪽**, PDF 누락 매크로 0, 산문 수 불일치 0, 매크로-숫자 오타 0, 수식 주장 18개 실패 0, `part_provenance` 0, **G1–G4 0/0/0/0**, ZIP 동일성 0, 서지 live exit 0. 실행 후에도 병합 JSON·이론 검증·서지 JSON·ZIP·PDF·`main.tex`·`macros.tex` 해시 불변. |
| Tectonic 빌드 | `tectonic -X compile main.tex` (`paper/`에서) | **PASS — exit 0, 17쪽**, LaTeX 경고·Overfull/Underfull·미정의 참조 0(환경 안내 Fontconfig 1줄뿐). 추출 텍스트 **55,930자**가 출하 `paper/main.pdf`와 **완전 동일**(바이트 차이는 생성시각 메타데이터뿐). 중간 파일 잔여 0. |
| ZIP 바이트 동일성 | 150파일 직접 대조 | **PASS — 150/150 바이트 동일**, `zipfile.testzip() is None`, 정렬됨, 단일 최상위 폴더 `2026-12-ai-race-safety-standards/`, 고정 시각 2026-12-23 00:00:00, `__pycache__`/`.pytest_cache`/로그 없음, `independent_verification_report.md` 미포함. ZIP 내 `paper/main.pdf` 해시 `e454bd8c…` = 출하 PDF. ZIP SHA-256 `2c8364dd81048f5e1736d660e967eba1420a49d4c2528c19f9271232c8e53e0b`. |
| 개인정보·절대경로 스캔 | G4 일반 패턴 + 소유자 전용 9패턴(환경변수로 읽기 전용) | **0건** (폴더 텍스트, PDF 텍스트, ZIP 엔트리 텍스트·이름 모두) |

### R2.3 적대적 변조 시험 (22건)

1차 시험 18건은 격리 사본에 변조만 적용해 게이트를 실행했고(재패키징 없음), "일관 변조" 4건(T06b·T07b·T08b·T15b)은 변조 뒤 생성 파일 재생성·`build_package.py` 재빌드까지 해 공격자가 패키지를 맞춘 경우를 시험했다.

| # | 변조 | 실행 게이트 | 탐지 | 주요 근거 |
|---|---|---|---|---|
| T01 | `verify_theory.py` `g.check` 조건을 `True or (…)`로 | pytest + check_numbers | ✅ | pytest `test_verify_theory_has_no_self_cancelling_check`·`test_audit_m11_…` FAIL; G1 `src/verify_theory.py:649: vacuous check call (... or <truthy constant>)` |
| T02 | `verify_theory.py` `(…) if qs < 2.0 else True` 자리표시 분기 | pytest + check_numbers | ✅ | 같은 2개 테스트 FAIL; G1 `… if <cond> else True placeholder branch` |
| T03 | `verify_theory.py`에 구 `emargin(A) > 0.0 or emargin(A) < 0.0` 재삽입 | pytest + check_numbers | ✅ | 같은 2개 테스트 FAIL; G1 `tautological placeholder comparison (x > 0 or x < 0)` (681행) |
| T04 | `verify_theory.py` `g.check` 메시지 인자 제거 | pytest + check_numbers | ✅ | pytest `test_audit_m11_…` FAIL (G1은 인자가 2개 남아 미검출, ZIP 동일성은 걸림) |
| T05 | `verify_theory.py` 집행 경계 허용오차 `1e-10` → `1e9` (**probe**) | pytest + check_numbers + 재패키징 | ❌ | 재패키징 전에는 ZIP 동일성만 걸림. 재패키징 후 pytest 50 passed·check_numbers PASS·verify_theory PASS(1,103검사 0실패) — 어느 의미 게이트도 미탐지 → **N-1** |
| T06 | `build_tables.py` M-1 재발: `QstarAlphaZeroTwo` ← `p5_c40`(0.3704) | pytest + check_numbers | ✅ | `regenerated_mismatches: paper/macros.tex`; 일관 변조 T06b에서는 pytest `test_audit_M1_…`·`test_audit_m12_condition_…` 2개 FAIL |
| T07 | `build_tables.py` m-6 재발: `BOUNDARY_TOL = 0.0` | pytest + check_numbers | ✅ | `regenerated_mismatches: paper/tables/tab_p2_repeat.tex`; T07b에서 pytest `test_audit_m6_…` FAIL |
| T08 | `build_tables.py` m-12 배선: `QstarTheta` ← `p5_theta09`(0.1299) | pytest + check_numbers | ✅ | `regenerated_mismatches: paper/macros.tex`; T08b에서 pytest `test_audit_m12_condition_…` FAIL |
| T09 | `main.tex` m-3 재발: P5 $G\le0$ 문장에서 $\theta(S+G)\ge\alpha F$ 삭제 | pytest + check_numbers | ✅ | pytest `test_audit_m3_…` FAIL (+서지 stale·ZIP) |
| T10 | `main.tex` m-2 재발: P4(a) 내부영역 조건 삭제 | pytest + check_numbers | ✅ | pytest `test_audit_m2_…` FAIL |
| T11 | `main.tex` m-4 재발: $H_{TM}$ 분기 조건 삭제 | pytest + check_numbers | ✅ | pytest `test_audit_m4_…` FAIL |
| T12 | `main.tex` m-5 재발: $|\mathcal A|\ge2$ 자격 삭제 | pytest + check_numbers | ✅ | pytest `test_audit_m5_…` FAIL |
| T13 | `main.tex` m-8 재발: 초록 "is at least" → "exceeds" | pytest + check_numbers | ✅ | pytest `test_audit_m8_…` FAIL |
| T14 | `main.tex` m-9 재발: $\beta=0.9$를 "lower share" 문장에 병합 | pytest + check_numbers | ✅ | pytest `test_audit_m9_…m10_…` FAIL |
| T15 | `make_figures.py` m-7 재발: fig3(a) 범례 `lower right` → `upper left` | pytest + check_numbers | ✅ | `regenerated_mismatches: figures/fig3_instruments.png, paper/figures/fig3_instruments.png`; 단 T15b(재생성+재패키징)는 **미탐지** → **N-2** |
| T16 | `tests/test_race_safety.py`에 `assert True` 삽입 | pytest + check_numbers | ✅ | G1 `tests/test_race_safety.py:33: vacuous assertion (truthy constant)`; pytest 2개 FAIL |
| T17 | `theory.py` $q^\star=G/(T+1)$ (대조군) | pytest + verify_theory + check_numbers | ✅ | verify_theory `TOTAL checks=1103 fails=21 verdict=FAIL`; pytest 4개 FAIL; `formula_fails: eq:qstar`; 재생성 5파일; PDF 누락 3 |
| T18 | `README.md` m-1 재발: `P4(a) 0.26333` → `0.26330` | pytest + check_numbers | ✅ | pytest `test_audit_m1_readme_…` FAIL |
| T06b | T06 + `build_tables.py` 재실행 + ZIP 재빌드 | pytest + check_numbers | ✅ | pytest `test_audit_M1_…`·`test_audit_m12_condition_…` FAIL (check_numbers는 PASS — 회귀 테스트가 실제 차단) |
| T07b | T07 + `build_tables.py` 재실행 + ZIP 재빌드 | pytest + check_numbers | ✅ | pytest `test_audit_m6_…` FAIL |
| T08b | T08 + `build_tables.py` 재실행 + ZIP 재빌드 | pytest + check_numbers | ✅ | pytest `test_audit_m12_condition_…` FAIL |
| T15b | T15 + `make_figures.py` 재실행 + ZIP 재빌드 | pytest + check_numbers | ❌ | pytest 50 passed·check_numbers PASS(재생성 불일치 0) — fig3(a) 라벨 가림 재발을 어떤 게이트도 못 잡음 → **N-2** |

집계: **의미 게이트 탐지 20/22 (90.9%)**, 미탐지 2건(T05, T15b). 1차 18건은 모두 게이트 `rc≠0`이었으나 T05는 ZIP 바이트 동일성만 걸렸다. ZIP 재빌드까지 한 공격자 조건에서도 T01–T04·T16은 G1/회귀 테스트가 소스에서 잡고 T06b–T08b는 회귀 테스트가 잡지만, T05·T15b는 통과한다.

### R2.4 신규 경미 결함 (N-1~N-4)

#### N-1 (경미, 회귀 테스트 강도 — m-11 보강의 잔여). `verify_theory.py` 집행 경계 허용오차 완화가 어떤 게이트에도 안 걸림
- **위치**: `src/verify_theory.py` 681행 `g.check(abs(emargin(A_e)) < 1e-10, "P5 enforcement boundary emargin(A_e) = 0", emargin(A_e))`; `tests/test_race_safety.py` `test_audit_m11_…`(문자열 존재 검사).
- **사실**: 허용오차를 `1e-10`에서 `1e9`로 바꾸면(변조 T05) `verify_theory.py`는 1,103검사 0실패 PASS, `pytest` 50 passed, `check_numbers` PASS(재패키징 후). 회귀 테스트가 출처 문자열("P5 enforcement boundary emargin(A_e) = 0" 등)과 `check_vacuous_tests()==[]`만 확인하고 경계 검사가 실제로 실패할 수 있는지(음성 대조)나 허용오차 수준은 보지 않기 때문이다. G1은 상수 참·`or True`·`else True`·`x>0 or x<0`만 잡는다.
- **영향**: 원고·수치·표·ZIP에는 영향 없음(현 코드는 정상). 독립검증 스크립트의 변조 내성에 관한 것.
- **권고**: 회귀 테스트에 ① 허용오차 리터럴 고정(예: `abs(emargin(A_e)) < 1e-10` 문자열), ② 음성 대조(가짜로 어긋난 `emargin` 값을 넣은 복사본에서 그 검사가 실패함) 또는 ③ `verify_theory.py`가 경계 잔차 상한을 JSON에 기록하고 `check_numbers`가 그 상한을 검사하는 방법 중 하나를 추가.

#### N-2 (경미, 회귀 테스트 비고유 단언 — m-7 보강의 잔여). fig3(a) 범례 되돌림이 재생성·재패키징 조건에서 미탐지
- **위치**: `tests/test_race_safety.py` `test_audit_m7_…`의 `assert 'loc="lower right"' in src`; `src/make_figures.py` 111행(fig2(a) 범례에도 같은 문자열 `loc="lower right"`가 있고 fig3(a)는 163행 `ax.legend(fontsize=7.0, loc="lower right")`).
- **사실**: fig3(a)의 범례를 `loc="upper left"`로 되돌리고 `make_figures.py`를 재실행해 PNG를 재생성한 뒤 ZIP까지 재빌드하면(변조 T15b) pytest 50 passed, `check_numbers` PASS. 여전히 111행의 `loc="lower right"`가 남아 부분문자열 단언을 통과하기 때문이다. (재패키징 전에는 `regenerated_mismatches`가 fig3 PNG 2개를 잡는다.)
- **영향**: 그림 가독성 회귀가 다시 조용히 들어올 수 있음. 수치·표에는 영향 없음.
- **권고**: `assert 'ax.legend(fontsize=7.0, loc="lower right")' in src`처럼 fig3(a) 고유 호출을 단언하거나, 해당 대입이 소스에서 정확히 2회(또는 fig 대응 함수 안에서 1회)인지 확인.

#### N-3 (경미, 수학 문장 — m-2 보강에서 새로 쓴 코너 공식의 정의역 누락). P4(a) "H_i/k_i>1이면 격차는 1−βH_i/k_i"는 1<H_i/k_i≤1/β에서만 참
- **위치**: `paper/main.tex` 377–378행("when $H_i/k_i>1$ the social audit is capped at $1$ and the gap is $1-\beta H_i/k_i<(1-\beta)H_i/k_i$"), `manuscript_kr.md` 96–97행, `src/theory.py` P4(a) docstring, `knowledge/RESEARCH_INDEX.json` S24 `key_numbers` P4(a).
- **사실**: 정확한 격차는 $a_i^o-a_i^N=\min\{1,H_i/k_i\}-\min\{1,\beta H_i/k_i\}$. $1<H_i/k_i$이면 사회적 감사가 1로 포화되지만 민간 감사 $a_i^N$은 $H_i/k_i\ge1/\beta$에서야 포화된다. 따라서 $H_i/k_i>1/\beta$에서는 격차가 **0**인데 인쇄된 식 $1-\beta H_i/k_i$는 음수다(반례: $\beta=0.4$, $H_i/k_i=3$ → 실제 `p4_gap=0`, 식 $1-1.2=-0.2$; 경계 $1/\beta=2.5$). `verify_theory.py` `P4A_SETS` 포화 코너는 $H_1/k_1=1.1$($\beta H_1/k_1=0.44$)만 검사하고 코너 항등식도 `1 - min(1, beta H_i/k_i)`로 올바르게 쓰므로 이 구간은 시험되지 않는다.
- **영향**: 기준 조건 12개는 모두 내부($H_i/k_i\le0.5$), 코너 예시도 1.1≤2.5라 인쇄된 수치·결과·결론에는 영향 없음.
- **권고**: "for $1<H_i/k_i\le1/\beta$ the gap is $1-\beta H_i/k_i$, and for $H_i/k_i\ge1/\beta$ both audits are capped at 1 and the gap is 0 (in general $1-\min\{1,\beta H_i/k_i\}$)"로 고치고, `verify_theory.py` 포화 코너에 $H_i/k_i=3$ 사례(격차 0)를 추가.

#### N-4 (경미, 부록 문장 — m-4 보강 문장의 보험 내부영역 누락). "H≤k에서 각 J_z는 오목 이차식"은 보험에서 $a_I<1$ 경계(86.96)를 넘는 구간에 성립하지 않음
- **위치**: `paper/main.tex` 731–733행("On the interior region $H\le k$ (where $a^{o}=H/k\le1$) each $J_z$ is a concave quadratic in $H$ … and $-(2\lambda+\lambda^2)/(2k)-1/(2k)<0$ for $I$").
- **사실**: 보험의 이차식 $D_I=\lambda H-(2\lambda+\lambda^2)H^2/(2k)$와 $a_I=(1+\lambda)H/k$는 $a_I<1$, 곧 $H<k/(1+\lambda)=86.96$에서만 참이다. $H\in(86.96,100]$에서는 $a_I=1$로 포화되어 실제 $J_I$는 상수 $k/2+A_I$가 된다(예: $H=95$에서 실제 $D_I=0.625$ vs 이차식 $−0.301$). 논문 자신의 명제 3(321행 "in the interior regimes $a_S<1$, $a_I<1$ and $a_T<1$")과 그림 3(b) 절단($a_I=1$ 경계)과 표현이 어긋난다.
- **영향**: 기준 전환 임계 $H_{MI}=81.52<86.96$이라 사다리·수치·결론에는 영향 없음.
- **권고**: "On $H\le k$ with each instrument's own interior ($a_z<1$; for insurance $H<k/(1+\lambda)$)"처럼 $a_z<1$을 명시하거나, 부등호 범위를 $H\le k/(1+\lambda)$로 좁혀 서술.

### R2.5 Round 2 재현 명령·종료 상태

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py                      # ×2, SHA-256 동일 확인
python3 src/experiments.py --check
python3 src/verify_bib.py                         # live arXiv/Crossref
python3 src/check_numbers.py --json               # live bib 포함
cd paper && tectonic -X compile main.tex && cd ..
```

**감사 종료 상태**: 격리 사본에서 위 게이트를 재실행한 뒤에도 산출물 해시는 출하본과 동일했다(병합 JSON `782c004d…`, 이론 검증 `f93ccc19…`, 서지 검증 `bc09cde6…`, ZIP `2c8364dd…`, `paper/main.tex` `528d8146…`, `paper/macros.tex` `b68cb702…`; 사본의 `paper/main.pdf`만 재컴파일로 생성시각 메타데이터가 달라졌고 텍스트는 완전 동일). 모든 임시 폴더(미러·변조 사본 22개)는 삭제했다. 원본 `TH-Lab`에는 이 `## Round 2` 섹션 1개만 추가했으며, 다른 파일과 Git 상태는 그대로다. 참고로 `README.md`·`README.ko.md`·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`의 "2차 재감사 대기" 문구는 이 재감사 이전 상태를 적은 것으로, 발행 전에 메인 에이전트/사용자가 Round 2 결과에 맞춰 갱신할 필요가 있다(감사자는 원본 수정 금지 원칙에 따라 건드리지 않았다).
