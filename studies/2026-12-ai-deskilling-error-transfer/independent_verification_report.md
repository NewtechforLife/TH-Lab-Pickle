# 제3자 적대적 독립 검증 보고서 — Study 21 (2026-12-ai-deskilling-error-transfer)

**검증자**: 별도 독립검증 에이전트 (연구의 작성·수정 과정에 전혀 관여하지 않았고, 연구 코드 경로를 공유하지 않음. `src/theory.py`를 import하지 않고 정의에서 직접 구현한 스크립트로 재유도).
**검증일**: 2026-12-22 (KST)
**대상**: `studies/2026-12-ai-deskilling-error-transfer` (저자 측 로컬 완결본, 2026-12-22 상태)
**격리 사본**: 저장소 밖 임시 폴더에 스터디 폴더를 통째로 복사하고, 읽기 전용 미러로 `knowledge/RESEARCH_INDEX.json`만 함께 둔 사본(비공개 패턴 파일 `.thlab_private_patterns.txt` **없음**)에서만 모든 재실행·변조 시험을 수행했고, 검증 후 임시 폴더를 삭제했다. 원본 연구 파일·플랫폼·`docs/`·`knowledge/`는 읽기만 했으며 수정·커밋·푸시는 하지 않았다. 새로 쓴 파일은 이 보고서 하나뿐이다. (이 보고서에는 소유자 개인정보 원문과 절대경로를 적지 않는다.)

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **6.5 / 10** |
| 치명 | **1건** (C1: 오류율 $e$ 방향 역전 — 논문 결론·서론·4절과 국문 요약 결론이 명제 2(iv)와 정반대) |
| 중대 | **2건** (M1 부록 명제 2 증명의 $\partial K/\partial v_1$ 부호·근거 오류, M2 명제 5(iii)의 실행 가능 조건 누락) |
| 경미 | **7건** (m1–m7: ZIP 내 PDF 바이트 불일치, 명제 5(ii)(iii)·명제 1·명제 3·명제 5(i)의 경계/정의역 서술, 부수 문서·표·그림) |
| 재실행 SHA-256 | **일치** — `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f` (96조건 `--force` 2회 재실행+병합 모두 바이트 동일, 파트 96개 바이트 동일) |
| 게이트 재실행 | pytest 35 passed · verify_theory 12묶음/3799검사/실패 0 · `--check` 0 · check_numbers `--json` PASS(불일치 0, G1–G4 0) · verify_bib live 33/33 · Tectonic 18쪽 무경고 · PDF 텍스트 원본과 완전 동일 |
| 수학 | 명제 1–5의 주 공식·기준 수치는 독립 재유도와 정확히 일치(96조건 theory 재계산 불일치 0, 4,000표본 무작위 검사 위반 0, KKT 60표본 SLSQP 위반 0). 단, 명제 5(iii) 문장의 실행 가능 조건이 틀렸고(M2) 부록 편미분 한 줄이 틀렸으며(M1) 경계 서술 여러 곳이 부정확 |
| 데이터 조작·날조 | 발견되지 않음 (시드 z-점수: 최대 15.64는 문서화된 `p1_a068`의 유한잡음 번짐, 그 외 122셀 최대 2.78) |
| 개인정보·절대경로 | **0건** (텍스트 133파일·PDF 1개·ZIP 140엔트리 독립 스캔, 소유자 식별자 패턴 포함) |
| 공개 가능 여부 | **조건부 보류** — C1(치명)과 M1·M2(중대), m1을 고치고 재컴파일·재패키징·독립 재검증을 거치기 전에는 공개하지 말 것. 수정 작업량은 작고, 이론·코드·수치·재현성은 그대로 쓸 수 있다 |

한 줄 요약: **재현성·수치·서지·개인정보·패키지 무결성 게이트는 전부 깨끗하게 통과했다. 그러나 이 논문의 핵심 서사("정확도 함정")가 명제 2(iv)와 반대 방향으로 쓰여 있다. $e=0.04\to0.05$는 오류율이 커지는 것(= 덜 정확해지는 것)이고, 그때 $a_{\rm rev}$가 $0.3778\to0.2432$로 내려가는 것은 수학적으로 맞다. 잘못된 것은 이를 "AI가 더 정확해져도"라고 쓴 논문 4절·결론·서론과 국문 요약(48–50행, 105–112행)이며, 국문 결론의 "AI가 더 똑똑해졌으니 더 맡겨도 된다는 판단이 이 때문에 틀릴 수 있다"는 모형의 결론과 정반대다. 모형 안에서 AI가 더 정확해지면($e$ 감소) $a_{\rm rev}$는 붕괴 임계 $a_c=0.6364$ 쪽으로 올라가고, $e\le e_{\rm low}=0.0222$에서는 어떤 의존율도 역전되지 않는다(논문 초록·8절·명제 2(iv)가 그렇게 쓴다 — 즉 논문 내부 모순이다). 여기에 부록의 편미분 부호 오류(M1)와 명제 5(iii) 실행 조건 누락(M2), ZIP 내 `paper/main.pdf` 스테일(m1)이 더해진다.**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **35 passed** (0.31 s) |
| 독립 수치 검증기 | `python3 src/verify_theory.py` | **PASS**, 12묶음 / 3,799검사 / 실패 0 / 최대 잔차 3.931e-10 |
| 실험 출처 검사 | `python3 src/experiments.py --check` | provenance problems: **0** |
| 실험 전수 재실행 | `python3 src/experiments.py --force --workers 4` (2회) + `--merge` | 96조건 재생성, 파트 96개 **2회 사이 바이트 동일**, 병합 JSON **SHA-256 `5061f6b3…c1506f`** = 원본과 일치 |
| 수치 감사(live 포함) | `python3 src/check_numbers.py --json` | **VERDICT: PASS (0 mismatches)** — 매크로 134/주장 134, 재생성 변경 0, 수식 주장 18/18, 산문 수 불일치 0, 서지 live exit 0, PDF 18쪽, 표 10/10·그림 4/4, G1–G4 발견 0 |
| 서지 | `python3 src/verify_bib.py` (live) | **exit 0** — 33개(arXiv 27 + DOI 6), 33개 1차 기록 matched, 33개 본문 인용, 오류 0. 재실행 후 `results/bib_verification.json` 해시 그대로(스테일 아님) |
| LaTeX | `tectonic -X compile paper/main.tex` (로그 보존 옵션) | **18쪽**, rc=0, Overfull/Underfull/정의 안 된 참조 **0**(유일한 “warning” 문자열은 `infwarerr` 패키지 안내). 추출 텍스트 61,416자가 원본 PDF와 **완전 동일** |
| 그림 | 재생성 비교 | 4개 PNG 전부 바이트 동일, `paper/figures/` 사본과도 바이트 동일 |
| 패키지 | ZIP 대조 | 140엔트리, `testzip() is None`, 정렬, 단일 최상위 폴더, 캐시·비공개 패턴 파일 없음. **139/140엔트리는 폴더 파일과 바이트 동일, `paper/main.pdf` 1개만 불일치(m1)** |
| 저장소 감사 | `python3 platform/audit_repo.py` (원본 읽기 전용) | **AUDIT PASS** — 전 스터디 테스트 PASS, INDEX 스키마 OK, docs 검증 OK, G1–G4 0, 개인정보 스캔 0(소유자 패턴 포함) |
| 변조 탐지 | 7종 인위 변조(7절) | **7/7 모두 깔끔한 FAIL 탐지** |

---

## 3. 재현성·수치 일치 (전수 검사)

- **96조건 전수 재실행.** 환경 A(PCG64: P1 16·P3a 13·P5a 11)와 환경 B(MT19937: P2 20·P3b 12·P4 12·P5b 12)의 96개 조건을 저장된 시드로 두 번 다시 돌려 병합한 결과가 원본 `results/deskilling_results.json`과 **바이트 단위로 같다**(SHA-256 `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f`). 파트 JSON 96개도 두 재실행 사이에 바이트 동일하며, `meta.code_sha256`·조건별 `condition_sha256`·`part_sha256`이 현재 코드와 일치한다.
- **96개 조건의 theory 블록 독립 재계산.** `src/theory.py`를 쓰지 않고 정의에서 직접 구현한 스크립트로 P1(`s_star`,`rho`), P2(`E_T`,`v`,`regime`,`a_rev`), P3a(`r_min`,`q_eff`,`s_star_eff`), P3b(`v`,`error`,`v_req`,`s_req`), P4(`h_cut`,`x`,`residual`,`uniform_residual`), P5a(`s_T`,`t_half`,`t_reach`), P5b(`a_max`,`s_eff`,`error`)를 다시 계산해 JSON의 `theory` 값과 비교: **불일치 0건**.
- **무작위 반례 탐색.** (a) 4,000개 무작위 모수 표본에서 P1 고정점·$a_c$·P2 $E_T$ 항등식·$e_{\rm low}<e_{\rm high}$·역전근 양쪽 부호·P3 $r_{\min}$ 고정점·천장 등식 위반 **0건**. (b) P4 60개 무작위 프로필($n=2..5$, $B\in[0,8]$)에서 이분법 물 채우기 해 vs 독립 SLSQP 최적화: 예산·KKT·목적값 위반 **0건**.
- **기준 수치 독립 재유도(전부 원고·매크로와 일치):** $a_c=0.636364$, $s_0=0.875$, $s^\star(0.40)=0.541667$, $s^\star(0.50)=0.375$, $s^\star(0.60)=0.125$, $\rho=0.76$; $e_{\rm low}=0.022222$, $e_{\rm high}=0.069565$, $a_{\rm rev}(0.03)=0.52$, $a_{\rm rev}(0.04)=0.377778$, $a_{\rm rev}(0.05)=0.243243$, $a_{\rm rev}(0.025)=0.594203$; $E_T(0.40)=0.015625$, $E_T(0.60)=0.024375$, $E_T(a\ge a_c)=0.027$; $q_{\max}(0.60)=0.354839$, $r_{\min}(0.60)=0.112903$, $r_{\min}(0.70)=0.351852$, $r_{\min}(0.80)=0.673913$, $v_{\rm req}(1)=0.666667$, $s_{\rm req}(1)=0.809524$, $r_{\rm req}(1)=0.710526$, $v_{\rm req}(2)=0.422650$, $s_{\rm req}(2)=0.460928$, $r_{\rm req}(2)=0$, $c_k^\star=0.710526$, $s_{\rm req}(2;\tau=0.005)=0.702502$, $s_{\rm req}(1;e=0.04)=0.928571$; $h_{\rm cut}=14.883264$, $x^\star=(1.904933,1.394107,0.700960,0)$, $R^\star=54.649793$, $R_{\rm unif}=73.575888$, 절감비 $1.149703$, $\eta=14.883264$, $B_1=0.510826$, $B_2=1.897120$, $B_3=5.192957$; $t_{1/2}(0.40)=2.525707$, $t_{1/2}(0)=1.356915$, 바닥 0.50 도달 라운드 $a_1=0,0.2,0.3,0.4$에서 $2,3,4,9$; $q_{\rm safe}(2)=0.452997$, $r_{\rm cap}=0.547003$, $a_{\max}(0,1)=0.115789$, $a_{\max}(0,2)=0.452997$, $a_{\max}(0.2,2)=0.566246$, $a_{\max}(0.2,3)=0.671190$, $a_{\max}(0.2,4)=0.717979$, $a_{\max}(0.2,1)=0.144737$.
- **시뮬레이션 편차 재현(매크로와 일치):** P1 0.000220, P2 0.000255(인간 단독 0.000263), P3a 0.000198, P3b 0.000253, P4 절대 0.040053·상대 0.000733(균등 0.057253), P5a 0.000090(교차 라운드 차 0), P5b 0.000192. 문서화된 잡음 번짐도 확인: `a=0.64` 30시드 평균 $s=0.0110$, `a=0.68` 0.00016.
- **몬테카를로 일관성.** 123개 측정 셀(분산 0인 27셀 제외)의 z-점수 최대는 `p1_a068` $s_{\rm final}$의 15.64인데 이는 논문 한계절에 명시된 유한잡음 번짐(이론 0, 평균 0.00016)이고, 나머지 122셀의 최대 $|z|=2.78$(p3a_f55)로 정상 범위다.
- **`results/theory_verification.json`**은 격리 재실행 결과와 원본이 그룹별 실행시간 1곳(`g4_waterfilling`의 `seconds` 0.27 vs 0.35)만 다르고 나머지는 동일하다. 바이트 동일성을 주장하는 파일은 `deskilling_results.json`뿐이며 그 주장은 확인됐다.

---

## 4. 명제별 독립 재유도·수치 대조 (연구 코드 미사용)

| 명제 | 독립 재유도 결과 | 기준 수치 대조 | 반례·비고 |
|---|---|---|---|
| P1 역량 동역학 | 고정점·$a_c$·$\rho$·네 부호 유도 옳음. 영역 $a\ge a_c$에서 바닥이 있는 사상은 유한 시간에 0 도달 | $a_c$, $s_0$, $s^\star(0.4/0.5/0.6)$, $\rho$ 전부 일치 | 경계 서술(m4): ($\lambda=d,a=0$)은 $a=a_c=0$이라 “유한 시간 0 도달”이 거짓(기하 감소); $a=0$에서 $\partial s^\star/\partial\gamma=0$이라 “strictly decreasing in $\gamma$” 거짓; 부록 769행의 비바닥 사상 수렴은 $0<\lambda(1-a_c)<1$ 조건 필요(반례 $\lambda=2,d=1.5,\gamma=0.1$: $\rho(a_c)=-0.5238$) |
| P2 오판 전이 역전 | $E_T$ 항등식, $e_{\rm low}<e_{\rm high}$, 세 영역, $a_{\rm rev}$ 공식·유일근·양쪽 부호, $\lim$ 확인. 7개 모수 부호 전부 확인($\partial a_{\rm rev}/\partial e<0$) | $e_{\rm low}=0.0222$, $e_{\rm high}=0.0696$, $a_{\rm rev}=0.520$, $E_T$들, $e=0.025/0.04/0.05$의 $a_{\rm rev}$ 전부 일치 | **본문 서술 방향 역전(C1)** — 명제 2(iv)와 초록·8절은 옳지만 서론·4절·결론·국문 요약이 반대로 씀. 부록 편미분 한 줄 오류(M1): $\partial K/\partial v_1$ |
| P3 복원 프로토콜 | $q_{\max}$, $r_{\min}$, $v_{\rm req}$, $s_{\rm req}$, $r_{\rm req}$, $c_k^\star$의 정의·양쪽 경계·부호 옳음. $s_{\min}=s_0$에서 $r_{\min}=1$ 확인 | $q_{\max}=0.3548$, $r_{\min}$ 세 값, $v_{\rm req},s_{\rm req},r_{\rm req},c_k^\star$, $\tau=0.005$와 $e=0.04$ 결과 전부 일치 | 경계 표현(m5): “strictly”가 절단 경계($r_{\rm req}=0$, $s_{\rm req}=0$, $s_{\min}=s_0$)에서 성립 안 함; $s_{\min}\le0$ 정의역에서 식(18)과 코드의 0 반환이 불일치 |
| P4 계층 배분 | KKT 조건·물 채우기 닫힌 해·$R^\star$·$R_{\rm unif}$·포락 정리·활성화 예산·$x_i^\star$ 단조 유도 옳음. 무작위 60프로필 SLSQP 대조 위반 0 | $h_{\rm cut}$, $x^\star$, $R^\star$, $R_{\rm unif}$, 절감비, $\eta$, $B_1$–$B_3$ 전부 일치 | 수학 결함 없음(표 머리글 불일치는 m7) |
| P5 회복 과도기·의존 상한 | 과도기 닫힌 해·반감기·바닥 도달·$t_{\rm reach}$ 부호·상한 공식·상한 경계 확인. $k=1,\tau=q_0$이면 $a_{\max}=a_{\rm rev}/(1-r)$ 확인 | $t_{1/2}$, 도달 라운드 4종, $a_{\max}$ 5종, $q_{\rm safe}(2)$, $r_{\rm cap}$ 전부 일치 | **명제 5(iii) 실행 가능 조건 누락(M2)**: $\tau\ge e(1-v(s_0))^k$ 필요(반례 $\tau=0.0073125$/$k=1$). (ii) 문장 자기모순(m2), cap 경계 서술 불일치(m3), $0<\rho_1<1$ 정의역 누락(m6) |

---

## 5. 결함 목록

심각도 기준: **치명** = 핵심 결과·해석 무효화, **중대** = 공개 전 반드시 고쳐야 하는 사실·수학 오류, **경미** = 표현·경계·검증 보강·패키지.

### 치명 (1)

**C1. “정확도 함정” 서사의 방향이 명제 2(iv)와 정반대이고, 논문 내부가 서로 모순이다.**
- 위치(잘못된 곳):
  - `paper/main.tex:327–330` (4절 *The accuracy trap*): “**Raising the AI accuracy to $e=0.04$ lowers the threshold** to $a_{\rm rev}=\DeskArEfour$ … and to $e=0.05$ lowers it to $\DeskArEfive$; lowering it to $e=0.025$ pushes it to $\DeskArEtwofive$”. $e$는 오류율이므로 $0.03\to0.04\to0.05$는 정확도 **하락**이다. “lowering it to $e=0.025$”의 ‘it’도 오류율로 읽어야 맞다.
  - `paper/main.tex:732–733` (결론): “**the more accurate the assistant is, the lower the reliance at which this happens**, because reliance grows faster than catch probability.” 방향이 반대다.
  - `paper/main.tex:117–119` (서론): “the **more accurate** the assistant, the **lower the human skill equilibrium** it induces, so the reliance at which … moves toward the collapse threshold”. 균형 역량 $s^\star(a)$에는 $e$가 들어가지 않는다($a$는 외생, 논문 706행 한계절이 명시). $a_{\rm rev}$가 $a_c$ 쪽으로 움직인다는 결론은 맞지만 그 인과 문장은 모형 밖 가정이다.
  - `manuscript_kr.md:48–50` (연구목적 2): “**AI가 더 정확해지면($e=0.04$)** $a_{\rm rev}=0.3778$, $e=0.05$면 $0.2432$로 내려가고, $e=0.025$면 $0.5942$로 붕괴 임계에 가까워진다. 즉 “AI가 더 정확하다”는 것은 “더 의존해도 안전하다”는 뜻이 아니다.” 한 문장 안에서 $e=0.04$(덜 정확)를 ‘더 정확’이라 하고 $e=0.025$(더 정확)를 뒤에 두어 자기모순이다.
  - `manuscript_kr.md:105–112` (일상어 결론 둘째): “**AI가 아주 정확할수록 오히려 위험해지는 구간이 있습니다.** … 무서운 점은 **AI가 더 정확해져도(오류율 4%, 5%) 이 선이 38%, 24%로 내려온다**는 것입니다. “AI가 더 똑똑해졌으니 더 맡겨도 된다”는 판단이 바로 이 때문에 틀릴 수 있습니다.” — 오류율 4%·5%는 기준 3%보다 **덜** 정확하고, 모형 안에서 더 정확해지는 것($e$ 감소)은 위험이 아니라 안전 한계를 **올린다**.
- 사실(명제 2(iv), `paper/main.tex:305–307`): $a_{\rm rev}$는 $e$에 대해 **엄밀 감소**한다.
  $$\frac{\partial a_{\rm rev}}{\partial e}=\frac{\lambda(\gamma+d)}{(\gamma+K\lambda)^2}\cdot\left(-\frac{q_0}{e^2(v_1-v_0)}\right)<0 .$$
  기준값($v_0=0.10,v_1=0.80,q_0=0.02,\lambda=0.40,d=0.05,\gamma=0.15$): $e=0.025\to a_{\rm rev}=0.5942$, $e=0.03\to0.520$, $e=0.04\to0.3778$, $e=0.05\to0.2432$. 즉 **더 정확($e$ 감소) → $a_{\rm rev}$ 상승 → $a_c=0.6364$에 접근; $e\le e_{\rm low}=0.0222$이면 모든 의존율에서 역전 없음**. $e\ge e_{\rm high}=0.0696$이면 양의 의존율 전부 역전. ($e=0.04\to0.05$에서 $a_{\rm rev}$ 감소 자체는 수학적으로 맞고, 잘못된 것은 이를 “더 정확해져도”라고 부른 서술이다.)
- 자기모순 증거: 논문 초록 41행(“as the AI becomes more accurate, $a_{\rm rev}$ moves toward $a_c$”), 8절 667행(“The more accurate the assistant, the closer $a_{\rm rev}$ moves to $a_c$”), 명제 2(iv) 305–307행은 **모두 올바른 방향**이다. 같은 스터디의 `src/verify_theory.py:311`(`expected = {"e": -1, …}`)과 `tests/test_deskilling.py`의 P2 비교정태 테스트(부호 `[-1, 1, 1, 1, 1, -1, -1]`)도 $e$에 대해 음의 부호를 검증한다. 즉 저자 측 검증기와 논문 결론이 서로 반대다.
- 원인: “AI 정확도가 오르면 신뢰(의존율 $a$)가 오르고 그래서 역량이 준다”는 모형 밖 행동 가정을 모형 결과처럼 서술하면서 $e$의 증감 방향을 뒤집었다. 모형은 $a$를 외생으로 두므로, $e$ 변화의 정확한 결과는 $a_{\rm rev}$ 이동뿐이다.
- 재현:
  ```
  python3 - <<'PY'
  lam,d,gam,e,v0,v1,q0 = 0.40,0.05,0.15,0.03,0.10,0.80,0.02
  s0 = 1-d/lam
  arev = lambda e: (((q0/e-(1-v1))/(v1-v0))*lam-d)/(gam+((q0/e-(1-v1))/(v1-v0))*lam)
  print([round(arev(x),4) for x in (0.025,0.03,0.04,0.05)])   # [0.5942, 0.52, 0.3778, 0.2432]
  print(q0/(1-v0), q0/(1-(v0+(v1-v0)*s0)))                      # e_low 0.02222, e_high 0.06957
  PY
  ```
- 수정안(대체 문안):
  - `paper/main.tex:117–119`: “The counter-intuitive part is the direction of the comparison in accuracy: as the AI becomes **more** accurate (smaller $e$), the reliance at which the assisted team becomes worse than the unassisted human, $a_{\rm rev}$, moves **toward the collapse threshold** $a_c$ (at a fixed reliance the skill equilibrium $s^\star(a)$ does not depend on $e$; $a$ is exogenous), until, at a low enough AI error rate, no reliance level is strictly worse again.”
  - `paper/main.tex:327–330`: “**Raising the AI error rate** to $e=0.04$ lowers the threshold to $a_{\rm rev}=\DeskArEfour$ … and **raising it** to $e=0.05$ lowers it to $\DeskArEfive$; **lowering the error rate** to $e=0.025$ pushes it to $\DeskArEtwofive$, close to the collapse threshold …”
  - `paper/main.tex:338`: “… a more accurate assistant does not make high reliance safe [while $e>e_{\rm low}$], it only moves the threshold toward $a_c$; at $e\le e_{\rm low}$ the reversal disappears.”
  - `paper/main.tex:732–733`: “… and the **less** accurate the assistant is (higher $e$), the lower the reliance at which this happens; as the AI becomes **more** accurate, $a_{\rm rev}$ moves toward $a_c$ (Proposition 2(iv)), and below $e_{\rm low}$ no reliance level is worse than the human alone.”
  - `manuscript_kr.md:48–50`: “오류율이 높아지면(덜 정확해지면) $e=0.04$에서 $a_{\rm rev}=0.3778$, $e=0.05$에서 $0.2432$로 내려가고, 오류율이 낮아지면(더 정확해지면) $e=0.025$에서 $0.5942$로 붕괴 임계 $a_c=0.6364$에 가까워진다(명제 2(iv): $\partial a_{\rm rev}/\partial e<0$). 다만 $e_{\rm low}=0.0222$ 아래로 내려가기 전까지는 $a_{\rm rev}<a_c$인 역전 구간이 남으므로, “AI가 더 정확하다”는 것이 곧 “어떤 의존율도 안전하다”는 뜻은 아니다.”
  - `manuscript_kr.md:105–112`: “둘째, **AI가 대체로 정확해도, 사람이 그 오류를 잡아낼 실력을 잃으면 위험이 역전됩니다.** AI가 3% 확률로 중대한 실수를 한다고 할 때, 맡기는 비율이 약 52%를 넘으면 AI와 일하는 팀의 오류가 혼자 일하는 사람보다 커집니다. 실력이 완전히 바닥나기 전에 이미 역전이 일어납니다. 이 선은 AI가 더 정확해질수록(오류율이 낮아질수록) 붕괴 임계 64% 쪽으로 올라가고, 오류율이 약 2.2% 아래로 내려가면 어느 의존율에서도 역전이 사라집니다. 반대로 AI가 조금 덜 정확해지면(오류율 4%, 5%) 이 선은 38%, 24%로 급격히 내려옵니다. 7%를 넘으면 조금만 맡겨도 더 나빠집니다. 그래서 안전한 의존 한계는 ‘AI가 더 똑똑해졌는지’만으로 정해지지 않고, AI 오류율 대비 사람이 잡아낼 확률로 정해집니다.”
  - 만약 “정확도↑ → 신뢰↑ → 의존율↑ → 역량↓” 이야기를 살리고 싶다면, 그것은 정리(명제)가 아니라 **추가 행동 가정**임을 명시하고(예: $a=a(e)$, $a'(e)<0$), 그 가정을 넣었을 때만 “정확도 함정”이라는 표현을 쓰거나 아예 빼야 한다. 현 모형에서는 그 문장이 틀린다.

### 중대 (2)

**M1. 부록 명제 2 증명의 $\partial K/\partial v_1$ 식과 근거가 틀렸다(부호 반대).**
- 위치: `paper/main.tex:792–793` — “$\partial K/\partial v_1=[q_0/e-1+v_0]/(v_1-v_0)^2>0$ in the threshold regime (because $q_0/e>1-v_0$) …”
- 사실: $K=(q_0/e-1+v_1)/(v_1-v_0)$이므로
  $$\frac{\partial K}{\partial v_1}=\frac{(v_1-v_0)-(q_0/e-1+v_1)}{(v_1-v_0)^2}=\frac{1-v_0-q_0/e}{(v_1-v_0)^2}.$$
  적도 영역($e_{\rm low}<e<e_{\rm high}$)에서는 $q_0/e<1-v_0$이므로 이 값은 **양수**다. 논문이 인쇄한 식 $[q_0/e-1+v_0]/(v_1-v_0)^2$는 정확히 그 **음수**이고(적도 영역에서 음수), 근거로 든 “$q_0/e>1-v_0$”은 $e<e_{\rm low}$에서나 성립하는 반대 부등식이다. 기준값에서 수치미분 $+0.476190$ vs 인쇄식 $-0.476190$.
- 영향: 결론($a_{\rm rev}$가 $v_1$에 증가)은 맞고 수치 검증도 통과하지만, 증명에 거짓 식이 인쇄되어 있다. 자체 검증기(`verify_theory.py`)는 $a_{\rm rev}$ 전체 부호만 유한차분으로 보고 중간 편미분 $K$는 검사하지 않아 못 잡았다.
- 재현: `K=(q0/e-1+v1)/(v1-v0)`의 $v_1=0.8$ 중심차분 $+0.476190$; 인쇄식 $[q_0/e-1+v_0]/(v_1-v_0)^2=-0.476190$.
- 수정안: 792–793행을 “$\partial K/\partial v_1=(1-v_0-q_0/e)/(v_1-v_0)^2>0$ in the threshold regime (because $e>e_{\rm low}$ implies $q_0/e<1-v_0$)”로 고치고, `src/verify_theory.py`의 g2 비교정태에 $K$의 $e,q_0,v_0,v_1$ 편미분 유한차분 검사를 추가한다.

**M2. 명제 5(iii)의 실행 가능 조건이 틀렸다 — $\tau\ge e(1-v_1)^k$만으로는 $a_{\max}$가 정의되지 않는다.**
- 위치: `paper/main.tex:543–544`(“$a_{\max}$ is undefined when the ceiling is infeasible (Proposition 3(ii))”)와 `paper/main.tex:559–560`(“For $\tau\ge e(1-v_1)^k$ the largest reliance … is $a_{\max}(r,k)$”).
- 사실: $q_{\rm safe}(k)=q_{\max}(s_{\rm req}(k))$는 $s_{\rm req}(k)$가 무보조 정상상태 $s_0=1-d/\lambda$를 넘으면 정의되지 않는다(코드 `src/theory.py:382–398`의 `q_safe`가 정확히 그렇게 `None`을 반환한다). $s_{\rm req}(k)>0$일 때 $s_{\rm req}(k)\le s_0\iff v_{\rm req}(k)\le v(s_0)\iff \tau\ge e(1-v(s_0))^k$. 따라서 $a_{\max}$의 정의 조건은 $\tau\ge e(1-v(s_0))^k$이지 $\tau\ge e(1-v_1)^k$가 아니다($v(s_0)<v_1$이므로 후자는 더 약한 조건). 명제 3(ii)의 “천장 불가능 iff $\tau<e(1-v_1)^k$”는 “$s\le1$인 어떤 역량에서도 못 이룸”이라는 뜻으로는 맞지만, “프로토콜($r<1$)로 이룰 수 있음”은 $\tau\ge e(1-v(s_0))^k$가 필요하다.
- 반례(기준: $e=0.03,v_0=0.10,v_1=0.80,\lambda=0.40,d=0.05,\gamma=0.15,k=1$): $e(1-v_1)=0.006$, $e(1-v(s_0))=0.008625$. $\tau=0.0073125$이면 $\tau\ge e(1-v_1)$이지만 $s_{\rm req}=0.9375>s_0=0.875$, $q_{\rm safe}=$ None, $a_{\max}=$ None. $k=2$에서도 $\tau=0.00183984$이면 $s_{\rm req}=0.9319>0.875$로 정의되지 않는다.
- 참고: 코드와 `verify_theory.py:703`의 양쪽 경계 검사($\tau=e(1-v(s_0))^k$)는 **올바르게** 구현되어 있다. 틀린 것은 명제 문장과 543–544행의 요약뿐이다.
- 재현:
  ```
  python3 - <<'PY'
  e,v0,v1,lam,d,gam,tau = 0.03,0.10,0.80,0.40,0.05,0.15,0.0073125
  s0=1-d/lam; vr=1-tau/e; sr=(vr-v0)/(v1-v0)
  print("e(1-v1)=",e*(1-v1), "tau=",tau, "e(1-v(s0))=",e*(1-(v0+(v1-v0)*s0)), "s_req=",sr, "s0=",s0)
  # e(1-v1)=0.006 <= tau=0.0073125 < 0.008625, s_req=0.9375 > 0.875 -> a_max undefined
  PY
  ```
- 수정안: 543–544행을 “$a_{\max}$ is defined iff $\tau\ge e(1-v(s_0))^k$ (the required skill does not exceed the unassisted steady state $s_0$); this is stronger than the condition $\tau\ge e(1-v_1)^k$ for the existence of some $s\le1$ meeting the ceiling.”로, 559행을 “For $\tau\ge e(1-v(s_0))^k$ …”로 고친다. 필요하면 명제 3(ii)에 “ceiling feasible at some $s\in[0,1]$ iff $\tau\ge e(1-v_1)^k$, but implementable by reliance with skill $\le s_0$ iff $\tau\ge e(1-v(s_0))^k$” 한 문장을 덧붙인다.

### 경미 (7)

**m1. ZIP 안의 `paper/main.pdf`가 폴더의 `paper/main.pdf`와 바이트 불일치(내용은 동일) — “byte-identical” 주장이 현재 거짓.**
- 사실: `ai_deskilling_package.zip` 140엔트리 중 139개는 폴더 파일과 바이트 동일하지만 `paper/main.pdf` 하나만 다르다. ZIP 쪽 SHA-256 `26b03984…5ec15b5` vs 폴더 쪽 `a03725e0…8ac36f62`, 둘 다 18쪽·61,416자·추출 텍스트 완전 동일, PDF 메타데이터 `creationDate`만 07:12:53Z vs 07:17:58Z로 5분 차이. ZIP을 만든 뒤 PDF를 한 번 더 컴파일하고 ZIP을 다시 빌드하지 않은 상태다.
- 근거: `README.md` “the package ZIP is byte-identical to it”, `paper/main.tex` Declarations “the package ZIP is byte-identical to it”, `AUDIT_CHECKLIST.md` “ZIP rebuilt after final fixes; entry bytes equal folder files”—모두 현재 상태와 불일치.
- 수정: `python3 src/build_package.py`로 ZIP 재빌드 후 엔트리 바이트 대조 재확인. (이 보고서 파일은 ZIP에 넣지 않는다.)

**m2. 명제 5(ii) 문장이 자기모순이다.**
- 위치: `paper/main.tex:555–556` — “no finite time reaches a floor at or above $s^\star(a_1)$ or below $s_{\rm start}$ (the latter needs zero rounds).”
- 사실: $s_{\rm floor}\le s_{\rm start}$이면 라운드 0에 이미 충족되는 것이지 “어떤 유한 시간에도 못 닿는다”가 아니다(`theory.recovery_time_cont`는 0.0 반환).
- 수정: “no finite time reaches a floor at or above $s^\star(a_1)$; a floor at or below $s_{\rm start}$ is already met at round 0 ($t_{\rm reach}=0$).”

**m3. 명제 5(iii)와 부록의 cap 경계 서술 불일치·부등호 오류.**
- 위치: `paper/main.tex:562–565` (“when $a_{\max}=1$ the cap binds and the error is strictly below $\tau$ … the cap binds iff $r>1-q_{\rm safe}(k)$”) 및 `paper/main.tex:881–887` (“if the cap binds the error is at most that at $q=1-r>q_{\rm safe}$, hence strictly below $\tau$ … the cap binds iff … $r\ge1-q_{\rm safe}$”).
- 사실: cap이 걸리는 조건은 $r\ge1-q_{\rm safe}(k)$이고 그때 $q=1-r\le q_{\rm safe}$다. 등호 $r=1-q_{\rm safe}$에서는 $a_{\max}=1$이고 $E_T(1-r)=\tau$이므로 “strictly below”가 거짓이며, 부록의 “$q=1-r>q_{\rm safe}$”는 부등호가 반대다. 명제 본문은 “$r>$”, 부록은 “$r\ge$”로 서로 다르고, 본문 591행·697행은 “from $r=\DeskRcapTwo$”라고 한다.
- 수정: cap 조건을 “$r\ge1-q_{\rm safe}(k)$”로 통일하고, “when $a_{\max}=1$ and $r>1-q_{\rm safe}(k)$, $E_T(1-r)<\tau$; at the boundary $r=1-q_{\rm safe}(k)$, $E_T(1-r)=\tau$”; 부록 882행 “$q=1-r<q_{\rm safe}$ (equal at $r=1-q_{\rm safe}$)”.

**m4. 명제 1의 경계·정의역 서술 3곳.**
- `paper/main.tex:231–232`: “For $a>a_c$ (or $\lambda\le d$) every starting skill reaches zero in finite time; at $a=a_c$ it converges to zero.” — $\lambda=d$, $a=0$인 단일 경계점에서는 $a=a_c=0$이고 $s_{t+1}=(1-\lambda)s_t$로 기하 감소해 유한 시간에 0이 되지 않는다(수렴은 yes). “(or $\lambda<d$)”로 고치거나 “at $a=a_c$ (including $\lambda=d,a=0$) it converges to zero”로 분리.
- `paper/main.tex:222–223, 233–235` (ii): $\partial s^\star/\partial\gamma=-a/[\lambda(1-a)]$는 $a=0$에서 0이므로 “strictly decreasing in $\gamma$”는 $a>0$에서만 참. “strictly for $a>0$ (at $a=0$ independent of $\gamma$)”.
- `paper/main.tex:768–770` (부록 P1): “at $a=a_c$ it vanishes and $s_{t+1}=\rho(a_c)s_t$ converges to zero” — 이는 비바닥 사상 서술이라 $0<\lambda(1-a_c)<1$이 필요하다. 반례 $\lambda=2,d=1.5,\gamma=0.1$: $a_c=0.2381$, $\rho(a_c)=-0.5238$로 비바닥 수열은 진동·발산한다(바닥 사상은 1스텝에 0). “if $0<\lambda(1-a_c)<1$ …; if $\rho(a_c)\le0$ the floor sends any $s>0$ to zero in one step.”로 명시.

**m5. 명제 3의 “strictly” 단조성은 절단 경계에서 거짓이고, $s_{\min}\le0$ 정의역에서 식(18)과 코드가 불일치.**
- 위치: `paper/main.tex:388–390` (“$r_{\rm req}(k)$ … strictly decreasing in $k,\tau,v_0,v_1$ and $\lambda$ and increasing in $e,a,d,\gamma$”), `paper/main.tex:383–385` ($q_{\max}$·$r_{\min}$ 단조성), `paper/main.tex:381–383` (“For $s_{\min}\le s_0$”).
- 사실: $r_{\rm req}=0$인 절단 구간(예: 기준 $\tau=0.02,k=1$이면 $s_{\rm req}=0.333$, $r_{\rm req}=0$)에서는 $k,\tau$를 바꿔도 $r_{\rm req}$가 0 그대로라 엄밀 감소가 아니다. $s_{\min}=s_0$에서 $\partial q_{\max}/\partial\gamma=0$. 또 $s_{\min}<0$ (또는 $s_{\min}=0$, $a>a_c$)이면 내부해 식 $q_{\max}$와의 “iff”가 깨지고, 코드 `theory.blind_fraction`은 $s_{\rm floor}\le0$에 대해 0을 반환한다.
- 수정: 단조성 문장에 “strictly where the argument is interior ($0<s_{\rm req}<s_0$, $0<r_{\rm req}<1$, $0<s_{\min}<s_0$)”를 붙이고, 명제 3(i) 정의역을 $0<s_{\min}\le s_0$로 명시(또는 $s_{\min}\le0$의 별도 처리 명문화).

**m6. 명제 5의 가설에 $0<\rho_1<1$ 조건이 없다.**
- 위치: `paper/main.tex:547` (“Let $\lambda>d>0$, $\gamma>0$, $0<a_1<a_c$, $s_{\rm start}<s^\star(a_1)$.”), 5(i) 549–553행.
- 사실: $t_{1/2}=\ln(1/2)/\ln\rho_1$, 과도기 식은 $0<\rho_1=1-\lambda(1-a_1)<1$일 때만 실수·양수다. 예: $\lambda=2,\gamma=0.15,d=0.05$이면 $a_c=0.907$, $a_1=0.2<a_c$지만 $\rho_1=-0.6$으로 공식이 무의미(코드 `recovery_halflife`는 ValueError로 막음).
- 수정: 가설에 “$0<\lambda(1-a_1)<1$ (e.g. $0<\lambda\le1$)”를 추가.

**m7. 부수 문서·표·그림·문장 정확도.**
- `paper/main.tex:121–123`: “computed from four measurable quantities (the catch-probability slope, the human-alone error, the restoration rate and the erosion rate)” — $a_{\rm rev}$에는 $e$ 외에 $q_0,v_0,v_1,\lambda,d,\gamma$ 6개가 필요하다(포착확률 절편 $v_0$와 감가 $d$ 누락). “six measurable quantities (intercept and slope $v_0,v_1$; human-alone error $q_0$; restoration rate $\lambda$; depreciation $d$; erosion rate $\gamma$) plus the AI error rate $e$”로 수정.
- `paper/tables/tab_params.tex` 머리글 `Parameter & Value & Derived`가 내용(세 모수 나열)과 안 맞음(`src/build_tables.py:472`의 머리글을 `Parameter 1 & Parameter 2 & Parameter 3`로 수정).
- `src/make_figures.py:93`: 그림 2(a) 시뮬레이션 원 목록에 존재하지 않는 `p2_a040`이 있고 기준점 `p2_e030`($a=0.40,e=0.03$)이 빠져 $a=0.40$에서 시뮬레이션 원이 없다. `p2_a040` → `p2_e030`.
- `paper/main.tex:338`: “a more accurate assistant does not make high reliance safe, it only moves the threshold” — $e\le e_{\rm low}$에서는 역전이 아예 사라지므로 “(while $e>e_{\rm low}$)” 한정이 필요(위 C1 수정안에 포함).

---

## 6. 개인정보·절대경로 독립 스캔

- 대상: 스터디 폴더의 텍스트 파일 133개, PDF 1개(`paper/main.pdf`), ZIP 140엔트리(이름·텍스트·내부 PDF 텍스트 포함).
- 패턴: ① 소유자 식별자(성명, 핸들, 전화번호 숫자열, 생년월일) ② 절대경로 형태(저장소 경로, 매킨토시 사용자 경로, 리눅스 홈 경로, 윈도 사용자 경로) ③ 개인 메일 도메인·일반 이메일 ④ 전화번호 형식 ⑤ 로컬 주소/임시 경로 표식.
- 결과: **전 항목 0건.** 논문·PDF·ZIP의 저자 표기는 논문에 명시된 공개 저자 표기 그대로이며, 그 외 신원 정보는 없다. 원본 저장소 전역 `platform/audit_repo.py`(소유자 패턴 포함)도 **AUDIT PASS, 개인정보 0건**이었다.
- 참고: `src/check_numbers.py`의 G4 게이트는 비공개 패턴 파일이 없는 격리 사본에서도 일반 패턴으로 0건을 보고했고, 위 독립 스캔은 소유자 식별자 패턴을 별도로 적용해 0건을 확인한 것이다.

---

## 7. 변조 탐지 시험 (격리 사본에서만 수행, 7종)

| 시험 | 변조 내용 | 탐지 결과 |
|---|---|---|
| T1 파트 변조 | `results/parts/p1_a040.json`의 `meas.s_final.mean`을 0.99로 변경 | `experiments.py --check`: “part p1_a040 content hash mismatch” rc=1; `--merge`: “merge refused” rc=1 |
| T2 매크로 변조 | `paper/macros.tex`의 `\DeskAcrit` 값을 0.9999로 변경 | `check_numbers.py`: FAIL, regenerated mismatch `paper/macros.tex` (재생성이 덮어씀) rc=1 |
| T3 그림 변조 | `figures/fig1_skill.png` 끝에 1바이트 추가 | FAIL, G3 “differs byte-wise from paper/figures/fig1_skill.png” + regeneration mismatch rc=1 |
| T4 국문 상태 변조 | `manuscript_kr.md` “테스트 35개 통과” → “36개 통과” | FAIL, G2 “status metric '36 통과' not in RESEARCH_INDEX[S21]” rc=1 |
| T5 공허 테스트 | `tests/test_skeleton.py`에 `assert True` 테스트 추가 | FAIL, G1 “vacuous assertion assert <truthy constant>” rc=1 |
| T6 경로 노출 | `README.md`에 절대경로 형태 문자열 추가 | FAIL, G4 “absolute local path” rc=1 |
| T7 결과 JSON 변조 | `results/deskilling_results.json`의 `p1_a040.theory.s_star`를 0.8로 변경 | FAIL, regenerated mismatches 2 rc=1 |

모든 게이트가 조용히 통과하지 않고 구체적 이름으로 실패를 보고했다. T7은 `part_provenance`가 아니라 재생성 불일치로 잡혔는데(병합 JSON은 파트 해시를 직접 들고 있지 않음), 탐지 자체는 정상이다.

---

## 8. ZIP 패키지 검증 상세

- `zipfile.testzip() is None`, 엔트리 140개, 전 엔트리가 단일 최상위 폴더 접두사 아래 정렬되어 있고, `__pycache__`/`.pytest_cache`/`.thlab_private_patterns.txt` 없음. 폴더에 있으나 ZIP에 없는 파일은 `.gitkeep` 2개뿐(의도적 제외).
- 139/140엔트리가 폴더 파일과 바이트 동일. 유일한 불일치 `paper/main.pdf`는 m1(내용·텍스트·쪽수 동일, 생성 시각 메타데이터만 다름).
- ZIP 내부 PDF 텍스트에도 개인정보·절대경로 0건.

---

## 9. 공개 전 수정 체크리스트 및 재검증 조건

**필수(P0, 공개 차단):**
1. C1의 다섯 위치(`paper/main.tex` 117–119, 327–330, 338, 732–733; `manuscript_kr.md` 48–50, 105–112)를 수정하고, 초록·8절·명제 2(iv)와 방향이 일치하는지 교차 확인. “정확도 함정” 표현을 쓰려면 추가 행동 가정임을 명시하거나 삭제.
2. M1: `paper/main.tex:792–793` 식·근거 수정 + `verify_theory.py`에 $K$ 편미분 검사 추가.
3. M2: `paper/main.tex:543–544`, `559`의 조건을 $\tau\ge e(1-v(s_0))^k$로 수정.
4. m1: `python3 src/build_package.py`로 ZIP 재빌드, 엔트리 바이트 일치 재확인.

**권장(P1):** m2–m7 수정(명제 5(ii)(iii) 문장, cap 부등호, 명제 1 경계, 명제 3 정의역·strict, 명제 5(i) $\rho_1$ 조건, 표 머리글, 그림 2 ID, 서론 ‘four measurable quantities’).

**수정 후 절차:**
- `paper/main.tex`을 고치면 `results/bib_verification.json`의 `main_tex_sha256`이 스테일이 되므로 반드시 `python3 src/verify_bib.py`(live)를 다시 실행한다.
- `python3 src/build_tables.py` → `python3 src/make_figures.py` → Tectonic 재컴파일 → `python3 src/check_numbers.py --json` → `python3 src/build_package.py`.
- `manuscript_kr.md` 상태 문구와 `README.md`/`README.ko.md`·`AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`의 validation 표를 이 독립검증 결과에 맞게 갱신.
- 수정 후 **별도의 독립검증 에이전트**가 재검증(AGENTS.md 규칙 5). 재검증 시 C1의 방향 일치, M1·M2 반례, ZIP 바이트 일치를 회귀 항목으로 확인할 것.

---

## 10. 점수 산정 근거와 검증 한계

- **가점(강점):** 96조건 × 30시드 전수 재실행이 2회 모두 바이트 동일(재현성 최상급), 12묶음 3,799검사·18 수식주장·134 매크로·10표·4그림·33서지 live·35테스트·G1–G4 전부 PASS, 96개 theory 값의 독립 재계산 불일치 0, 무작위 4,000표본·SLSQP 60표본 위반 0, 개인정보·절대경로 0, 변조 탐지 7/7. 수학 핵심(다섯 명제의 주 공식과 기준 수치)은 정확하다.
- **감점(약점):** (1) 논문의 핵심 해석(“정확도 함정”)이 서론·4절·결론·국문 요약에서 명제 2(iv)와 반대 방향이고, $e=0.04/0.05$를 “더 정확”이라 부르는 명백한 오류가 일상어 결론에까지 들어가 있다(치명, −2.5 수준). (2) 부록 편미분 부호 오류(M1)와 명제 5(iii) 실행 조건 누락(M2)(중대, −0.7). (3) 경계·정의역 서술 6건과 표·그림·ZIP 스테일(경미, −0.3).
- **검증 한계:** 이 검증은 수학·코드·수치·서지·개인정보·패키지에 대한 계산적 검증이다. 실제 임상·재난·항공·금융 업무 데이터나 사람 평가자 실험, 인간 동료심사는 수행하지 않았고(연구 자체가 하지 않았다고 명시), 모형 가정의 현실 타당성은 이 보고서의 판단 범위 밖이다. 또한 “정확도 함정”을 모형 안에서 정말 말하려면 의존율을 내생화($a(e)$)한 별도 모형·분석이 필요하며, 이 보고서는 그 확장을 하지 않았다.


---

## Round 2 — 수정본 재감사 (2026-12-22)

**검증자**: Round 1과 동일한 별도 제3자 독립검증 에이전트(연구의 작성·수정에 전혀 관여하지 않았고, 이번 수정 작업에도 참여하지 않음. Round 1과 마찬가지로 `src/theory.py`를 import하지 않고 정의에서 직접 구현한 스크립트로 기준값을 재유도).
**검증일**: 2026-12-22 (KST)
**대상**: `studies/2026-12-ai-deskilling-error-transfer` 개정본(2026-12-22, `audit_response.md` 기록 후 상태)
**격리 사본**: 저장소 밖 임시 폴더에 스터디 폴더와 `knowledge/RESEARCH_INDEX.json` 읽기 전용 미러만 둔 사본(비공개 패턴 파일 없음)에서 모든 재실행·변조 시험을 수행했고, 검증 후 임시 폴더를 삭제했다. 원본 연구 파일·플랫폼·`docs/`·`knowledge/`는 읽기만 했으며 수정·커밋·푸시는 하지 않았다. 원본에서 바꾼 것은 이 보고서 하단에 Round 2 섹션을 덧붙인 것뿐이고 Round 1 본문은 무수정 보존했다. (이 섹션에도 소유자 개인정보 원문과 절대경로는 적지 않는다.)

### R2-1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **9.1 / 10** (Round 1 6.5/10 → +2.6) |
| 치명 | **0건** (C1 해소) |
| 중대 | **0건** (M1·M2 해소) |
| 경미 | 기존 m1–m7 **전건 해소**, 신규 **2건**(문서 정합성, 내용·수학과 무관) |
| 재실행 SHA-256 | **일치** — `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f` (96조건 파트 96개, `experiments.py --check` 불일치 0) |
| 게이트 재실행 | pytest 35 passed · verify_theory 12묶음/3867검사/실패 0/최대 잔차 1.602e-09 · `--check` 0 · check_numbers `--json` PASS(불일치 0, G1–G4 0) · verify_bib live 33/33 · Tectonic 18쪽 무경고·추출 텍스트 원본과 완전 동일 · ZIP 141/141 엔트리 폴더와 바이트 동일 · audit_repo AUDIT PASS · 개인정보·절대경로 0 |
| 변조 탐지 | 14종 중 **10종 직접 탐지**, 3종은 bib 해시 스테일만 1차 차단(의미 탐지 아님), 1종(ZIP 스테일)은 자동 게이트 공백 — 현재 내용은 직접 대조로 정확 확인 |
| 공개 가능 여부 | **조건부 보류** — 내용·수학·수치·재현성·개인정보를 막는 결함은 **0건**. 조건은 문서 상태 동기화 하나다: Round 2 기록으로 “개정본 재검증 미실행” 문구가 낡으므로(논문 초록·한계절, `README.md`/`README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`, `audit_response.md`, `knowledge/RESEARCH_INDEX.json`) 이를 동기화하고 재컴파일·재패키징·ZIP 바이트 재확인을 마친 뒤 공개할 것(R2-7 N5). |

한 줄 요약: **Round 1의 치명 1건·중대 2건·경미 7건은 전부 실제로 해소됐다. $e$의 극성(오류율: 클수록 덜 정확)과 명제 2(iv)의 부호가 초록·서론·4절·결정절·결론·부록과 국문 요약 전체에서 100% 같은 방향이고 역전 문장은 남아 있지 않다. 부록 $\partial K/\partial v_1$ 식·근거와 명제 5(iii)의 실행 가능 조건 $\tau\ge e(1-v(s_0))^k$도 본문·부록·코드·회귀 검사가 일치하며, 신규 회귀 검사(증가분 +68)는 옛 잘못된 식·완화된 경계를 넣는 변조를 실제 FAIL로 잡는다. ZIP은 141개 엔트리 전부가 폴더 파일과 바이트 동일하다(특히 `paper/main.pdf` SHA-256 `dc1226c2…a9823`). 모든 게이트가 격리 사본에서 독립 재실행으로 통과했다. 남은 것은 경미한 문서 정합성 2건(검사 증가분 “65” 표기 vs 실제 +68, 국문 결론의 “독립검증도 아직 받지 않았습니다” 문구)과, 산문 방향·부록 인라인 식·ZIP-폴더 일치를 자동으로 감시하는 게이트가 없다는 구조적 공백이다. 둘 다 공개 전 짧은 문서 수정으로 마감 가능하다.**

### R2-2. Round 1 결함 10건 해소 검증

| 항목 | 검증 방법 | 결과 | 판정 |
|---|---|---|---|
| **C1** (치명) 오류율 방향 역전·내부 모순 | `paper/main.tex`와 `manuscript_kr.md`의 “accurate/accuracy/정확” 전 출현을 수검하고 각 문맥의 $e$ 극성·$a_{\rm rev}$ 방향을 명제 2(iv)와 대조. 기준값을 정의에서 독립 재계산 | 아래 상세. 역전 문장 0건 | **해소** |
| **M1** (중대) 부록 $\partial K/\partial v_1$ 식·근거 | 인쇄식·근거 부등식을 중심 유한차분으로 독립 검산(기준점)하고 나머지 $K$ 편미분과 $a_{\rm rev}$ 편미분도 재확인. `verify_theory.py` 회귀 검사에 옛 식을 되돌려 탐지 시험 | 인쇄식이 수치미분 $+0.476190$과 일치(옛 식은 $-0.476190$). 옛 식 복원 시 회귀 검사 6건 FAIL | **해소** |
| **M2** (중대) 명제 5(iii) 실행 가능 조건 누락 | 명제 5(iii)·식 (18)·명제 3(ii)·부록의 조건을 정의에서 재유도. 반례($k=1,\tau=0.0073125$; $k=2,\tau=0.00183984$)를 독립 재계산하고 코드 `q_safe`/`reliance_ceiling` 반환값과 대조. `verify_theory.py` $g_5$ 회귀에 경계를 완화한 변조 시험 | 조건이 $\tau\ge e(1-v(s_0))^k$로 통일. 반례에서 `q_safe`·`a_max` 모두 None. 완화 변조 시 회귀 5건 FAIL | **해소** |
| **m1** ZIP 내 `paper/main.pdf` 바이트 불일치 | `ai_deskilling_package.zip` 141개 엔트리를 `zipfile`로 직접 읽어 폴더 파일과 바이트 비교, `testzip()`, 정렬, 최상위 접두사, 제외 목록 확인 | 141/141 바이트 동일. ZIP·폴더의 `paper/main.pdf` SHA-256 모두 `dc1226c2819dbc55af3a6843329c61b26808144a2e4b4d7fc71b57175a3a9823` | **해소** |
| **m2** 명제 5(ii) 자기모순 | 본문 문장 확인 | “no finite time reaches a floor at or above $s^\star(a_1)$, while a floor at or below $s_{\rm start}$ is already met at round $0$ ($t_{\rm reach}=0$)”로 정정, 코드의 0.0 반환과 일치 | **해소** |
| **m3** cap 경계 부등호·부록 $q=1-r$ | 명제 5(iii)·부록·사례 문장·국문 요약 확인 | 조건 $r\ge1-q_{\rm safe}(k)$로 통일, 경계 $r=1-q_{\rm safe}$에서 $E_T=\tau$·$r>$에서 $<\tau$, 부록 $q=1-r\le q_{\rm safe}$(경계 등호). 기준 $r\ge0.5470$ 일치 | **해소** |
| **m4** 명제 1 경계·정의역 3곳 | 명제 1(i)(ii)·부록 P1 확인, 반례 $\lambda=2,d=1.5,\gamma=0.1$ 재계산 | $\lambda<d$와 $\lambda=d,a=0$ 분리, $\gamma$에 대한 strict는 $a>0$ 한정, 부록에 $0<\lambda(1-a_c)<1$과 $\rho(a_c)\le0$ 1스텝 소멸 명시($\rho(a_c)=-0.5238$는 이제 명시적 처리) | **해소** |
| **m5** 명제 3 strict·$s_{\min}\le0$ | 명제 3(i)(ii)·부록 P3·코드 `blind_fraction` 확인 | 정의역 $0<s_{\min}\le s_0$, $s_{\min}\le0$은 “vacuous, $r_{\min}=0$”, strict는 내부($0<s_{\min}<s_0$, $0<r_{\min}<1$)·절단 경계 평탄으로 한정. 코드의 `s_floor<=0 → 0.0`과 일치 | **해소** |
| **m6** 명제 5 가설 $0<\rho_1<1$ 누락 | 명제 5 가설과 국문 요약 확인 | 가설에 $0<\lambda(1-a_1)<1$ 추가됨(국문 요약에도 동일) | **해소** |
| **m7** 서론 수량·표 머리글·그림 2 ID·4절 한정 | `paper/main.tex`, `paper/tables/tab_params.tex`, `src/build_tables.py`, `src/make_figures.py` 확인, 그림 재생성 대조 | 서론이 $v_0,v_1,q_0,\lambda,d,\gamma$와 $e$를 나열, `tab_params` 머리글 `Parameter 1/2/3`, `p2_e030` 사용(그림 2 재생성), 4절에 “while $e>e_{\rm low}$” 한정 | **해소** |

#### C1 상세 — 방향 일관성 전수 확인

- **확인한 위치(영문 원고)**: 초록 47–50행, 서론 117–133행, 4절 명제 2 주변 290–352행(*The accuracy trap* 포함), 8절 *What decisions change* 680–690행, 결론 745–760행, 부록 명제 2 증명 800–825행. 모두 “더 정확($e$ 감소) → $a_{\rm rev}$가 붕괴 임계 $a_c$ 쪽으로 상승, $e\le e_{\rm low}$이면 어떤 의존율도 역전 없음; 덜 정확($e$ 상승) → $a_{\rm rev}$ 하락”으로 일치한다.
- **확인한 위치(국문 요약)**: 연구목적 2의 50–57행, 일상어 결론 둘째 문단 116–127행. “오류율이 높아지면(덜 정확해지면) $e=0.04$에서 0.3778, $e=0.05$에서 0.2432로 내려가고, 오류율이 낮아지면(더 정확해지면) $e=0.025$에서 0.5942로 붕괴 임계 $a_c=0.6364$에 가까워진다”로 정정됐고, 일상어 결론도 “더 정확해질수록 64% 쪽으로 올라가고, 약 2.2% 아래면 역전이 사라지며, 조금 덜 정확해지면(4%, 5%) 38%, 24%로 내려온다”로 같은 방향이다.
- **“정확도 함정” 라벨**: 모형에서 의존율 $a$는 외생이므로 정확도 변화는 $a_{\rm rev}$만 움직인다는 점과, “정확도가 오르면 신뢰가 올라 의존율도 오른다”는 서사는 $a=a(e)$, $a'(e)<0$ 같은 추가 행동 가정을 넣어야만 성립한다는 점이 영문 4절·국문 연구목적 2·일상어 결론 괄호에 명시됐다.
- **키워드 전수 검색**: `grep`으로 “accurate/accuracy/정확”의 모든 출현 문맥을 수검한 결과, $a_{\rm rev}$의 방향을 반대로 서술한 문장은 0건이다. 남은 동기 서술(“정확도가 높을수록 의존이 커지고…” 국문 23행)은 문헌의 행동 가정을 소개하는 도입부 문장으로 $a_{\rm rev}$ 주장이 아니며 같은 문서 56–57·123–126행에서 모형 밖 가정임을 밝힌다(표현 보강 권장 R2-7 N4).
- **독립 재계산**: $a_{\rm rev}(e=0.025,0.03,0.04,0.05)=(0.594203,0.520000,0.377778,0.243243)$, $e_{\rm low}=0.022222$, $e_{\rm high}=0.069565$, $\partial a_{\rm rev}/\partial e<0$. 원고·매크로·국문 수치와 전부 일치.

#### M1 상세 — 인쇄식·근거·수치 대조

- 인쇄식: $\partial K/\partial v_1=(1-v_0-q_0/e)/(v_1-v_0)^2>0$ in the threshold regime (because $e>e_{\rm low}$ implies $q_0/e<1-v_0$). 부호·근거 모두 옳다.
- 기준점($e=0.03,q_0=0.02,v_0=0.10,v_1=0.80$) 독립 중심 유한차분: $\partial K/\partial v_1=+0.476190$ (인쇄식 일치, 옛 인쇄식은 $-0.476190$), $\partial K/\partial v_0=+0.952381$ (인쇄식 $[q_0/e-1+v_1]/(v_1-v_0)^2$ 일치), $\partial K/\partial e=-31.746032$, $\partial K/\partial q_0=+47.619048$. 부록의 나머지 $K$·$a_{\rm rev}$ 편미분 식과 “$e=e_{\rm low}$에서 $K=1$·$a_{\rm rev}=a_c$”, “$e=e_{\rm high}$에서 $K\lambda-d=0$”도 재유도와 일치.
- 회귀 검사: `verify_theory.py`의 `g2_comparative_statics`가 60→115검사로 늘어 6개 threshold 표본에서 $K$의 4개 편미분 부호와 해석식 잔차(상대 $<10^{-5}$), 기준점 $\partial K/\partial v_1$ 고정 검사를 수행한다. 옛 인쇄식을 해석식 자리에 되돌리면 6건 FAIL(`dK/dv1 0.47619048 vs -0.47619048` 등), `theory.reversal_K`를 잘못 구현하면 41건 FAIL·pytest 7 failed.

#### M2 상세 — 조건·반례·회귀

- 명제 5(iii)와 식 (18) 직후: $a_{\max}$ 정의 조건은 $\tau\ge e(1-v(s_0))^k$ (required skill at most $s_0$), 전체 상태공간 실행 가능 경계 $\tau\ge e(1-v_1)^k$보다 강함이 명시됐다. 명제 3(ii)는 “어떤 $s\in[0,1]$에도 불가능 iff $\tau<e(1-v_1)^k$”와 “$r_{\rm req}(k)$ 정의 iff $s_{\rm req}(k)\le s_0$ (for $s_{\rm req}(k)>0$, iff $\tau\ge e(1-v(s_0))^k$)”를 구분하고, 부록 P3도 같은 내용이다.
- 독립 재계산 반례: $k=1,\tau=0.0073125$에서 $e(1-v_1)=0.006\le\tau<e(1-v(s_0))=0.008625$, $s_{\rm req}=0.9375>0.875=s_0$; $k=2,\tau=0.00183984$에서 $0.0012\le\tau<0.0024796875$, $s_{\rm req}=0.931936>0.875$. 두 경우 모두 코드 `q_safe`·`reliance_ceiling`이 None을 반환한다.
- 회귀 검사: `verify_theory.py`의 `g5_ceiling`이 140→153검사로 늘어 반례 2개에서 (i) $\tau\ge e(1-v_1)^k$, (ii) $\tau<e(1-v(s_0))^k$, (iii) $s_{\rm req}>s_0$, (iv) `q_safe is None`, (v) `a_max is None`을 확인하고 경계 $+10^{-5}$ 위에서 다시 정의됨을 확인한다. `theory.q_safe`의 경계를 $s_0$ 대신 $s\le1$로 완화하면 5건 FAIL(`M2 counterexample: q_safe undefined k=1/2`, `a_max undefined k=1/2` 등)·pytest 4 failed.

### R2-3. 전 게이트 독립 재실행 (격리 사본)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **35 passed** (0.33 s) |
| 독립 수치 검증기 | `python3 src/verify_theory.py` | **PASS**, 12묶음 / **3,867검사** / 실패 0 / 최대 잔차 1.602e-09 |
| 실험 출처 검사 | `python3 src/experiments.py --check` | provenance problems: **0**; 파트 96개; 병합 JSON SHA-256 `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f` = 원본 |
| 서지 | `python3 src/verify_bib.py` (live) | **exit 0** — 33개(arXiv 27 + DOI 6), 33개 matched, 33개 cited, 오류 0. 원본 `results/bib_verification.json`과 시간 필드 외 완전 동일; `inputs.main_tex_sha256`=`00298360…8f96`·`refs_bib_sha256`=`2c58122b…43b8`가 현재 `paper/main.tex`·`paper/refs.bib` 해시와 일치 |
| 수치 감사 | `python3 src/check_numbers.py --json` | **VERDICT: PASS (0 mismatches)** — 매크로 134/주장 134, 재생성 변경 0, 수식 주장 18/18, 표 10/10·그림 4/4, PDF 18쪽, 산문 수 불일치 0, 서지 live exit 0, G1–G4 발견 0 |
| LaTeX | Tectonic `-X compile --keep-logs paper/main.tex` | **rc=0, 18쪽**, Overfull/Underfull/정의 안 된 참조 **0**(로그의 “warning” 문자열은 `infwarerr` 패키지 안내뿐). 추출 텍스트 **62,730자**가 원본 PDF와 **완전 동일**(쪽수·문자수 동일). 재컴파일 PDF는 생성 시각 메타데이터 때문에 바이트만 다르고 내용은 같다. 표준오류의 Fontconfig 안내는 실행 환경 메시지 |
| 그림 | 재생성 비교 | 4개 PNG 전부 폴더 `figures/`·`paper/figures/`·재생성본이 **바이트 동일**(파일별 해시 1종) |
| 이론 검증 기록 | `results/theory_verification.json` | 원본과 격리 재실행본이 `seconds` 필드만 다르고 나머지 동일(3867검사·실패 0·잔차 1.602e-09·12묶음) |
| 패키지 | ZIP 대조 | **141개 엔트리 전부 폴더 파일과 바이트 동일**, `testzip() is None`, 정렬, 단일 최상위 접두사, 캐시·로그·비공개 패턴 파일 없음. ZIP에 없는 폴더 파일은 `ai_deskilling_package.zip`, `figures/.gitkeep`, `results/.gitkeep`, `independent_verification_report.md` 4개로 모두 의도된 제외. `audit_response.md`는 ZIP에 포함(141=기존 140+1) |
| 저장소 감사 | 원본 읽기 전용 `python3 platform/audit_repo.py` | **AUDIT PASS** — 루트 25 passed 포함 전 스터디 테스트 PASS, INDEX 스키마 OK, docs `--strict` OK, G1–G4 0, 개인정보·절대경로 스캔 0(소유자 패턴 포함; text 3964·pdf 84·zip entries 8011) |
| 개인정보 독립 스캔 | 일반 패턴 11 + 소유자 패턴(저장소 로컬 비공개 패턴 원본을 읽기 전용으로만 적용) 6, 총 17패턴 | 텍스트 133파일, PDF 1개, ZIP 141엔트리(내부 PDF 텍스트 포함)에서 **0건** |

**`verify_theory.py` 검사 수 증가분**: Round 1 보고 3,799 → 현재 3,867으로 **+68검사**(`g2_comparative_statics` 60→115 = +55, `g5_ceiling` 140→153 = +13; `g2`는 6표본×(K 4파라미터 부호 5 + 해석식 잔차 4)=54 + 기준점 고정 1, `g5`는 M2 반례 2개×5 + 부등식 1 + 경계 위 2). 기준점 고정 검사와 부등식 검사를 포함하면 요청 기준(65건 이상)을 넘는다. `audit_response.md`의 “65개” 표기는 실제 증가분 68과 3건 어긋난다(R2-7 N1).

### R2-4. 신규 회귀·문서 정합성 점검

**1) float 조정 후 18쪽 배치·가독성·참조**
- `paper/main.tex` preamble의 `\topfraction` 0.9, `\bottomfraction` 0.8, `\textfraction` 0.07, `\floatpagefraction` 0.85 설정 상태로 컴파일: **18쪽**, 모든 텍스트·이미지 블록이 판면 여백 안(여백 밖 블록 0), Overfull/Underfull 0, 정의 안 된 참조 0.
- 표 10개·그림 4개가 모두 본문에 포함되고 본문에서 `\ref`로 인용된다(표 라벨은 생성 표 파일에 존재; LaTeX 로그에 미정의 참조 없음). 쪽별 캡션 배치: Table 1(p3), Table 2·Figure 1(p5), Figure 2(p6), Table 3(p7), Table 4·5(p8), Figure 3(p9), Table 6·Figure 4(p10), Table 7(p11), Table 8(p12), Table 9·10(p13)로 본문 흐름과 어긋남 없음. p5·p6·p9·p10·p13·p18을 렌더해 육안 확인: 겹침·잘림·과도한 공백 없음, p18은 부록 B로 깔끔히 끝난다.
- 새 결함 없음(경미한 배치 문제 0건).

**2) `verify_theory.py` 신규 회귀의 실제 탐지력** — R2-5 변조 시험 T4–T6 참조: 옛 $\partial K/\partial v_1$ 식 6건 FAIL, 잘못된 $K$ 구현 41건 FAIL, 완화된 $q_{\rm safe}$ 경계 5건 FAIL. 검사가 공허하지 않음(`assert True` 없음, G1 0).

**3) 문서 수치·상태 정합성**

| 항목 | 일치 여부 | 비고 |
|---|---|---|
| 12묶음·3867검사·최대 잔차 1.6e-09 | 일치 | `README.md`, `README.ko.md`, `manuscript_kr.md`, `audit_response.md`, `knowledge/RESEARCH_INDEX.json` |
| 테스트 35개 · 매크로 134 · 표 10 · 그림 4 · 수식 주장 18 · 18쪽 · 33/33 서지 · G1–G4 0 | 일치 | 원고·README·국문 요약·체크리스트·색인 |
| 96조건 × 30시드 · 병합 JSON SHA-256 `5061f6b3…c1506f` | 일치 | `--check` 0 및 해시 직접 계산 일치 |
| ZIP 141엔트리·`paper/main.pdf` SHA-256 `dc1226c2…a9823` | 일치 | `audit_response.md` 기재값 = 실제 ZIP·폴더 값 |
| 독립검증 1회 수행(치명 1·중대 2·경미 7) | 일치 | `README.md`·`README.ko.md`·`manuscript_kr.md` 상단·`AUDIT_CHECKLIST.md`·색인 |
| “개정본 재검증 미실행” 상태 문구 | Round 2 이전 기준으로는 정확 | 이 Round 2 기록이 추가되는 순간 낡는다 → N5 동기화 필요 |
| `audit_response.md`의 신규 검사 “65개” | **불일치** | 실제 +68 (R2-7 N1, 경미) |
| `manuscript_kr.md` 148행 “독립검증과 동료심사도 아직 받지 않았습니다” | **불일치** | 같은 문서 11–12행은 제3자 적대적 독립검증 1회 수행을 명시 (R2-7 N2, 경미) |

### R2-5. 인위 변조 시험 (격리 사본에서만 수행, 14종)

| 시험 | 변조 내용 | 탐지 결과 |
|---|---|---|
| T1 C1 산문 방향 | `paper/main.tex` 4절을 옛 표현 “Raising the AI accuracy to $e=0.04$ lowers…”로 되돌림 | 1차 `check_numbers` rc=1 — 그러나 원인은 **bib 레코드의 `main_tex_sha256` 스테일**뿐. `verify_bib.py`로 레코드를 갱신한 뒤에는 `check_numbers` **PASS(의미 미탐지)** |
| T2 M1 인쇄식 | 부록 $\partial K/\partial v_1$을 옛 식·근거로 되돌림 | T1과 동일: bib 스테일만 걸리고 갱신 후 **PASS(의미 미탐지)** |
| T3 M2 인쇄 조건 | 명제 5(iii) 조건을 옛 $\tau\ge e(1-v_1)^k$로 되돌림 | T1과 동일: bib 스테일만 걸리고 갱신 후 **PASS(의미 미탐지)** |
| T4 M1 회귀(해석식) | `verify_theory.py`의 $\partial K/\partial v_1$ 해석식을 옛 식으로 변경 | **FAIL** — `g2_comparative_statics` 6건 `dK/dv1 0.47619048 vs -0.47619048`, rc=1 |
| T5 M1 구현 | `theory.reversal_K` 분자($1-v_1$→$1-v_0$) 변경 | **FAIL** — `verify_theory` 41건(고정밀 `hp a_rev` 포함), pytest 7 failed·28 passed |
| T6 M2 구현 | `theory.q_safe` 경계를 $s_{\rm req}>s_0$에서 $s_{\rm req}>1$로 완화 | **FAIL** — verify_theory 5건(`M2 counterexample: q_safe undefined k=1/2`, `a_max undefined k=1/2` 등), pytest 4 failed·31 passed |
| T7 파트 JSON | `results/parts/p2_e040.json`의 `theory.a_rev`를 0.7777로 변경 | **FAIL** — `experiments.py --check`: “part p2_e040 condition hash does not match its own hyper/theory/seed”, rc=1 |
| T8 병합 JSON | `results/deskilling_results.json`의 `p1_a040.theory.s_star`를 0.8로 변경 | **FAIL** — check_numbers 재생성 불일치 `paper/macros.tex`, `paper/tables/tab_p1_skill.tex`, rc=1 |
| T9 매크로 | `paper/macros.tex`의 `\DeskArEfour`를 0.9999로 변경 | **FAIL** — 재생성 불일치 `paper/macros.tex`, rc=1(재생성이 변조 파일을 덮어씀) |
| T10 G2 상태 수치 | `manuscript_kr.md`의 “3867검사”를 “3868검사”로 변경 | **FAIL** — G2 “manuscript_kr.md: status metric '3868 검사' not in RESEARCH_INDEX[S21]”, rc=1 |
| T11 G3 그림 | `figures/fig1_skill.png` 끝에 1바이트 추가 | **FAIL** — G3 “figures/fig1_skill.png differs byte-wise from paper/figures/fig1_skill.png” + 재생성 불일치, rc=1 |
| T12 G4 경로 | `README.md`에 절대경로 형태 문자열 추가 | **FAIL** — G4 “README.md:157: absolute local path”, rc=1 |
| T13 G1 공허 테스트 | `tests/test_skeleton.py`에 `assert True` 테스트 추가 | **FAIL** — G1 “tests/test_skeleton.py:21: vacuous assertion assert <truthy constant>”, rc=1 |
| T14 ZIP 스테일 엔트리 | ZIP 안의 `paper/main.pdf` 엔트리에 바이트를 덧붙여 폴더 PDF와 다르게 만듦 | **PASS(미탐지)** — check_numbers·게이트 어디도 ZIP 엔트리와 폴더 파일의 바이트를 비교하지 않는다 |

T1–T3과 T14는 **현재 파일 내용의 결함이 아니라 자동 게이트의 탐지 공백**이다. T1–T3은 산문 방향·부록 인라인 식·조건이 정적 게이트의 대상이 아니라는 뜻이고(현재 내용은 R2-2의 전수 대조로 정확), T14는 “ZIP 바이트 동일” 주장이 패키징 순서와 `build_package.py`의 빌드 시점 단언에만 의존하며 감사 시점에는 재확인되지 않는다는 뜻이다(R2-7 N3). 이번 Round 2에서는 141/141을 직접 대조해 현재 상태가 정확함을 확인했다.

### R2-6. 개인정보·절대경로 독립 스캔

- 대상: 스터디 폴더 텍스트 파일 133개, PDF 1개(`paper/main.pdf`), ZIP 141개 엔트리(엔트리 이름·텍스트·내부 PDF 텍스트 포함).
- 패턴: 일반 형식 11종(절대 저장소 경로, 사용자 홈 경로, 윈도 사용자 경로, 개인 메일 도메인, 전화번호 형식, 임시 경로, 국제전화 형식, 생년월일 형식, 핸들 등) + 저장소 로컬 비공개 패턴 6종(소유자 식별 패턴, 읽기 전용으로만 로드).
- 결과: **0건**. ZIP 안에 비공개 패턴 파일·캐시·로그 없음. 원본 저장소 전역 `platform/audit_repo.py`(소유자 패턴 포함)도 **0건**.

### R2-7. 신규·잔여 항목

**신규 경미 (2건, 문서)**

- **N1 (경미·문서)**: `audit_response.md`의 “이번에 새로 65개 검사가 추가되어 총 3,867개”에서 증가분 표기가 어긋난다. Round 1 보고 3,799 → 현재 3,867이므로 **+68검사**(`g2` +55, `g5` +13)가 맞다. 총계 3,867은 모든 문서·색인에서 일치한다. “65개”를 “68개”로 고치면 된다.
- **N2 (경미·문서)**: `manuscript_kr.md` 148행 “독립검증과 동료심사도 아직 받지 않았습니다”가 같은 문서 11–12행(“제3자 적대적 독립검증이 2026-12-22에 수행되어…”)과 모순된다. “외부 독립 재검증(Round 2)과 동료심사는 아직 받지 않았습니다” 또는 “동료심사는 아직 받지 않았고, 독립검증은 1차·2차 감사를 받았습니다”처럼 상단 상태와 맞추면 된다.

**게이트 공백·표현 권장 (차단 아님)**

- **N3 (권장·게이트)**: (a) C1형 산문 방향 역전, (b) 부록 인라인 편미분 식·실행 조건(M1·M2형)의 인쇄문 변경, (c) ZIP 엔트리-폴더 바이트 불일치(m1형)를 자동으로 잡는 게이트가 없다. 권장: `tests/` 또는 `check_numbers.py`에 정정된 문구·옛 잘못된 문구에 대한 음성/양성 문자열 검사(예: 옛 “Raising the AI accuracy to”, 옛 $\partial K/\partial v_1$ 식, 옛 $\tau\ge e(1-v_1)^k$ 단독 조건이 `paper/main.tex`에 없음)와, 감사 시점에 ZIP 엔트리를 폴더 파일과 바이트 비교하는 검사를 추가하고, 패키징을 마지막 쓰기 단계로 강제할 것.
- **N4 (권장·표현)**: `manuscript_kr.md` 23행 도입부 “정확도가 높을수록 의존이 커지고…”는 뒤에서 모형 밖 가정임을 밝히지만 그 문장 자체에는 한정이 없다. “문헌이 말하는 행동 가정으로서” 같은 짧은 한정을 붙이면 완전 일관된다. 또 식 (10)은 $0<s_{\min}\le s_0$ 정의역이고 $s_{\min}\le0$은 별도 규약($r_{\min}=0$)이라는 점을 독자가 놓치지 않게 식 아래 각주 한 줄을 두면 좋다(현재 명제 3(i) 문장과 코드는 일치).

**후속 상태 동기화 (공개 전, 필수)**

- **N5**: 이 Round 2 기록이 추가되면 “개정본 재검증 미실행” 문구가 다음 위치에서 낡는다: `paper/main.tex` 초록 마지막 문장(67–68행)과 한계절(739–740행), `README.md` 상태·검증 표, `README.ko.md` 상태·검증 표, `manuscript_kr.md` 상단 상태, `AUDIT_CHECKLIST.md`의 “Independent re-verification (Round 2) … not run” 항목, `audit_response.md` 5·7절, `knowledge/RESEARCH_INDEX.json` S21의 `validation.not_run`·`limitations`·`open_gaps`. Round 2 결과(9.1/10, 치명 0·중대 0·기존 경미 0, 신규 경미 2건 N1·N2)를 반영해 문구를 갱신하고, `paper/main.tex`을 고치면 `verify_bib.py`(live) → Tectonic 재컴파일 → `check_numbers.py --json` → `build_package.py`(ZIP 재빌드) 순으로 다시 돌려 ZIP 바이트 동일·개인정보 0·G1–G4 0을 재확인할 것. 수치·수식·실험 결과는 바뀌지 않으므로 Round 2 수준의 재감사가 다시 필요하지는 않지만, PDF 타임스탬프 때문에 ZIP·PDF 해시는 새로 바뀐다.

### R2-8. 점수 산정 근거와 검증 한계

- **가점(강점)**: Round 1의 치명 C1과 중대 M1·M2, 경미 m1–m7이 모두 실질적으로 해소됐다. 방향 역전은 전수 문맥 확인과 독립 재계산으로 0건, 인쇄식·조건은 정의부터 재유도한 값과 일치하고, 신규 회귀 검사(+68)는 코드·해석식 변조를 실제 FAIL로 잡는다. 96조건·파트 96개 병합 JSON 해시 불변, 12묶음 3,867검사·134매크로·18수식·10표·4그림·33서지 live·35테스트·G1–G4 0, Tectonic 18쪽 무경고·추출 텍스트 원본 동일, ZIP 141/141 바이트 동일(특히 PDF 해시 일치), 개인정보·절대경로 0, audit_repo PASS, 변조 탐지 10/14 직접.
- **감점(약점)**: (1) 문서 정합성 신규 경미 2건(N1 증가분 표기 65≠68, N2 국문 결론의 “독립검증 아직” 문구)과 Round 2로 인해 낡는 상태 문구 동기화 필요(N5) — −0.5. (2) 산문 방향·부록 인라인 식·ZIP 바이트 일치에 대한 자동 게이트 공백(N3) — 정적 감사의 방어가 여전히 수동 검토에 의존하는 위험, −0.4. (3) 검증 한계는 Round 1과 같다: 수학·코드·수치·서지·개인정보·패키지의 계산적 검증이며, 실제 임상·재난·항공·금융 로그 실험, 사람 평가자·LLM 피험자 실험, 인간 동료심사는 수행하지 않았다(연구 자체가 하지 않았다고 명시). 파라미터는 예시값이다.
- **판정**: **9.1 / 10, 공개 조건부 보류(문서 상태 동기화 후 공개 가능)**. 기술·수학·재현성·개인정보·패키지 무결성의 공개 차단 사유는 없다.
