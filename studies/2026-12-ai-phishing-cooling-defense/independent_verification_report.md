# 독립검증 보고서 — Study 22 (S22) 「미끼를 식히기: AI 맞춤형 피싱·사기 설득 공격과 냉각(지연) 방어의 게임이론」

- **대상**: `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/` (Study 22, `S22`)
- **감사자**: 제3자 독립검증 에이전트 (작성·수정 에이전트와 분리, TH-Lab `AGENTS.md` 규칙 5)
- **감사일**: 2026-12-22
- **감사 중 작성한 파일**: 이 보고서(`independent_verification_report.md`)뿐이다. 연구 코드·원고·그림·표·ZIP·`LESSONS_LEARNED.md`·`RESEARCH_INDEX.json`·`docs/`는 수정하지 않았고 `git commit`/`git push`도 하지 않았다.
- **격리 방법**: 연구 폴더를 격리 사본으로 복사해 실행했다. 이 환경의 `/tmp`는 명령마다 초기화되어, 저장소 밖 임시 미러 폴더(사본 폴더와 `knowledge/RESEARCH_INDEX.json`만 배치하고 `.thlab_private_patterns.txt`는 넣지 않음)를 만들어 사용한 뒤 감사 종료 후 삭제했다. 소유자 전용 패턴 검사는 패턴 파일을 사본 안에 두지 않고 환경변수 `THLAB_PRIVATE_PATTERNS`로만 불러와 별도 수행했다.

---

## 0. 종합 판정

| 항목 | 결과 |
|---|---|
| **종합 점수** | **8.0 / 10** |
| **판정** | **조건부 보류 (공개 전 중대 결함 1건 수정 필요)** |
| 치명(C) | **0건** |
| 중대(M) | **1건** — P4 절감 비율 표현 불일치·모호함(“약 15%” vs 잔여 피해 기준 25.9%) |
| 경미(m) | **5건** — 재현 순서·ZIP 게이트 취약성, P1 경계 행 `p1_ca100` 부동소수점 동률 처리, θ 정의역 불일치, 국문 결론의 P2 방향 단순화·용어, 사소한 문구·반올림 |

핵심 요약: **다섯 명제의 닫힌 해·경계·상한·비교정태 부호는 독립 재유도(수기 유도 + SymPy + SciPy 최적화/근 찾기 + mpmath 50자리)와 전수 대조에서 모두 옳았고, 80조건의 시뮬레이션·표·매크로 수치도 전부 재현되었다.** 격리 사본의 게이트(테스트 42, 이론 검증 1280검사, 병합 JSON SHA-256, 참고문헌 36건 실시간 대조, 수치 감사 0불일치, G1–G4 0건, Tectonic 17쪽, ZIP 124엔트리 바이트 동일, 개인정보 0건)는 출하 상태 그대로 모두 통과했고 변조 탐지 10종도 전부 잡아냈다. 결함은 수학·수치가 아니라 **국문 요약 결론의 백분율 표현(중대 1건)**과 재현 절차·경계 행 표기·정의역 표기의 경미한 문제들이다.

---

## 1. 격리 사본 게이트 재실행 결과

| 게이트 | 명령 | 결과 | 비고 |
|---|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 42 passed** (0.36s) | 공허한 단언 없음(G1 별도 확인) |
| 이론 독립경로 검증 | `python3 src/verify_theory.py` | **PASS — 14묶음, 1280검사, 실패 0, 최대 잔차 8.333e-07** | 묶음별 검사 수 72/63/80/114/16/55/16/155/97/187/70/271/71/13 합 1280 |
| 실험 강제 재실행 1회 | `python3 src/experiments.py --force --workers 4 && python3 src/experiments.py --merge` | **PASS — 80조건**, 약 6초 | 병합 JSON SHA-256 `02e9d90a997c46a1e9978ecfe4eaa7061797d9bd0494ab40e612f58ed6e483d7` (기대값과 바이트 일치) |
| 실험 강제 재실행 2회 | 위와 동일 | **PASS — SHA-256 동일** | `--check` → `provenance problems: 0` |
| 참고문헌 실시간 검증 | `python3 src/verify_bib.py` (live) | **PASS — 36/36 일치, arXiv 28·DOI 8, 인용 36, 오류 0** | arXiv/Crossref 1차 기록과 제목·전체 저자·연도 대조, 약 26초 |
| 수치 감사 | `python3 src/check_numbers.py --json` (live) | **PASS (0 mismatches)** | 매크로 171=주장 171, 표 10/10, 그림 4/4, 수식 주장 23개 실패 0, PDF 17쪽, 원고 숫자 불일치 0, part provenance 0, ZIP 동일성 0, G1–G4 발견 0 |
| Tectonic 빌드 | `.tools/tectonic -X compile main.tex` (paper/) | **PASS — 17쪽, 경고 0, Overfull/Underfull 0, 미정의 참조 0** | 추출 텍스트가 출하 PDF와 17쪽 전부 동일. 바이트만 PDF 생성시각 메타데이터에서 다름(정상) |
| ZIP 바이트 동일성 | ZIP 124엔트리 vs 폴더 직접 대조 | **PASS — 124/124 바이트 동일**, `zipfile.testzip() is None`, 엔트리 정렬·고정 타임스탬프 | ZIP 밖 폴더 파일은 `.gitkeep` 2개뿐(설계상 제외) |
| 개인정보·절대경로 스캔 | 파일 텍스트 + PDF 텍스트 + PDF 메타데이터 + ZIP 엔트리 이름/내용, 소유자 전용 패턴 포함 | **0건** | PDF 작성자 메타데이터 비어 있음, PNG 텍스트 청크 없음, ZIP에 비공개 패턴 파일 없음 |

격리 사본의 SHA-256 기준값: 병합 JSON `02e9d90a…e483d7`(예상값 일치), ZIP `c6e5d1e3b72c9a965edcc22e5fc07cd21e1488fad7129427a9921e0498b3aad1`, 출하 PDF `3fb9744cbab02eef8dc349312b31391d8b9d167a27ff50f6335f6b7411d38449`.

> 참고 1: `check_numbers.py`의 G2 게이트는 부모 저장소의 `knowledge/RESEARCH_INDEX.json`을 읽는다. 격리 사본에 이 파일이 없으면 “not found” 1건이 뜨므로, 저장소 구조를 그대로 흉내 낸 미러(사본 폴더 + `knowledge/RESEARCH_INDEX.json`)에서 G2를 포함해 재실행했다. 이는 결함이 아니라 저장소 의존성이다.
> 참고 2: 출하 상태의 격리 사본에서 `check_numbers.py --json`은 처음부터 PASS였고, `verify_theory.py`를 먼저 실행한 뒤에는 ZIP 게이트만 실패했다(아래 m-1).

---

## 2. 수학·이론 독립 재유도

작성 측 코드(`src/theory.py`)를 쓰지 않고, `paper/main.tex`에 인쇄된 정의에서부터 SymPy로 유도하고, SciPy(`minimize_scalar`, `brentq`, SLSQP)와 mpmath 50자리로 수치를 다시 계산해 `results/cooling_results.json`의 80조건 이론값과 대조했다. 요청대로 반례가 될 만한 경계·상한·부호를 양쪽에서 탐색했다.

| 명제 | 독립 재유도 결과 | 판정 |
|---|---|---|
| **P1 공격자 진입** | `z*=min{1, ηL/ca}` (내부 `z*=Lη/ca`), 내부 이익 `Π*=Lp0−cf+(ηL)²/(2ca)`; `ca_crit=(ηL)²/[2(cf−Lp0)]`; 상한 임계 `2[L(p0+η)−cf]`; 꺾임 `cf=L p0+ηL/2`, 상한 `cf=L(p0+η)`; `∂ca_crit/∂L, ∂/∂η, ∂/∂p0 > 0`, `∂/∂cf < 0` (내부·상한 영역 모두). 수치: 100.0 / 20.0(cf=40) / 40.0(꺾임) / 192.0(L=600) / 51.2(L=400) / 156.25(η=0.10) / 66.67(cf=22) / 10·20·30·50에서 무진입·항상진입 경계 일치. 격자+황금분할 최적화로 18조건 `z*`,`Π*` 대조, 최대 오차 6.5e-7(격자 정밀도). | **옳음** |
| **P2 냉각 지연** | `C(τ)=Ap0e^{−κτ}+cτ`, `C''=Ap0κ²e^{−κτ}>0`; `τ*=ln(Ap0κ/c)/κ` (조건 `c<Ap0κ≤ce^{κτmax}`), `Ap0κ≤c`이면 0, 상한 묶임 조건 `Ap0κe^{−κτmax}>c`; `C*=(c/κ)[1+ln(Ap0κ/c)]`; `A_cool=c/(p0κ)`; 파레토 경계 `H(Φ)=Ap0e^{−(κ/c)Φ}`, 기울기 `−(κ/c)H`, 최적 `H*=c/κ`; `∂τ*/∂κ=[1−ln(Ap0κ/c)]/κ²`(부호 경계 `κ=ec/(Ap0)=0.1359`), `∂τ*/∂c<0`, `∂τ*/∂A,∂/∂p0>0`; `∂C*/∂A,∂/∂p0,∂/∂c>0`, `∂C*/∂κ<0`. 18조건 직접 최소화 대조 최대 오차 9.1e-8. “상한이 묶이면 부호 경계가 상한 밖” 주장도 확인: 묶임 ⟺ `Ap0>ecτmax` ⟺ `τmax<1/κ_boundary`. | **옳음** |
| **P3 프로토콜 메뉴** | `σ_W=1−η_W`, `σ_D=(1−q_C)e^{−κτ}`, `σ_P=(1−q_1)(1−q_2)`, `J_i=ρθp0Aσ_i+f_i`; `A_WD`, `A_DP`, `A_WP` 및 `A_WD<A_WP<A_DP`; 일관성 조건과 `F_P>2.671`; 모든 전환 금액 `∝1/(ρθp0)`; 개별 편미분 부호 모두 확인; `τ`를 대입한 뒤 `∂A_WD/∂τ`는 `c(σ_W−σ_D)>(f_D−f_W)κ(1−q_C)e^{−κτ}`에서 양(수치: τ=0.1에서 음 −1.27e5, τ=2.0에서 양 +478), `∂A_DP/∂τ`는 `(f_P−f_D)κ(1−q_C)e^{−κτ}>c(σ_D−σ_P)`에서 양(τ=1.0 +2072, τ=2.4·2.5 음) — 두 부호 모두 실제 발생. 16조건 `brentq` 재계산: `A_WD` 최대 오차 4.5e-13, `A_DP` 9.1e-12, 격자 하한 포락선 선택 전부 일치. | **옳음** |
| **P4 계층 물 채우기** | KKT 해 `x_i*=ln(h_i/h_cut)/κ`, `h_cut=exp[(Σ_{A}ln h_i−κB)/|A|]`, `R*=Σmin{h_i,h_cut}`, `R_unif=Σh_ie^{−κB/n}`, `R*≤R_unif`(등호는 균등 또는 B=0), `∂R*/∂B=−κh_cut`, 활성 `∂R*/∂h_i=h_cut/h_i`, `B_m=(1/κ)Σ_{j<m}ln(h_(j)/h_(m))`. 13조건 독립 SLSQP 대조: `R*` 최대 오차 6.5e-9, `x` 최대 오차 3.6e-7. 기준값 mpmath 50자리: `h_cut=17.5276275`, `x=(1.923713,1.384717,0.691570,0)`, `R*=64.5828824`, `R_unif=87.1874276`, 기준 피해 237.0, 기준 대비 절감량 172.417118 vs 149.812572(비 1.150886), **잔여 피해 기준 감소율 25.926%**. | **옳음** (표현 문제는 M-1) |
| **P5 재접촉** | `P_hot=μ/(α+μ)+[α/(α+μ)]e^{−(α+μ)τ}`, ODE `P_h' = μ−(α+μ)P_h` 잔차 0, `P_floor=μ/(α+μ)`; `τ*=ln(Ap0α/c)/(α+μ)` (`Ap0α≤c`이면 0), 도입 경계 μ 무관; `C*=Ap0μ/(α+μ)+c/(α+μ)[1+ln(Ap0α/c)]`; `∂τ*/∂α=[(α+μ)/α−ln]/ (α+μ)²`(경계 `α=0.278620`, 수치 근), `∂τ*/∂μ<0`, `∂τ*/∂c<0`, `∂C*/∂μ=[Ap0α−c(1+ln)]/(α+μ)²≥0`, `∂C*/∂α=−[μ(Ap0−c/α)+c ln]/(α+μ)²<0`. 행렬지수(`expm`)로 `P_hot(t)=0.2500000000000016`; 15조건 직접 최소화 최대 오차 5.2e-8. 기준 `τ*=2.772589`, `P_hot=0.25`, `P_floor=0.2`, `C*=38.862944`, μ=0에서 3.465736, μ=0.5에서 2.132761. | **옳음** |

**부록 A 증명 대조**: P1 연속·꺾임·상한, P2 포락선·부호 경계, P3 메뉴 순서·일관성·τ 조건, P4 KKT·포락 정리·활성화 예산, P5 전방 방정식·도입 경계·미분식이 모두 인쇄된 식과 일치한다. SymPy로 유도한 미분식은 본문·부록의 표기와 상수까지 일치했다(예: `∂C*/∂μ=[Ap0α−c(1+ln)]/(α+μ)²`, `∂τ*/∂α=[(α+μ)/α−ln]/(α+μ)²`).

**표·매크로 수치 대조**: 10개 표(`tab_p1_attack`~`tab_sim_summary`, `tab_menu_switch`, `tab_params`)의 모든 행을 손계산·독립 스크립트로 표본 검산했고(`p1_ca095`, `p1_cap15`, `p2_A1000`, `p2_k006`, `p2_cap3_08`, `p3_theta06`, `p3_tau15`, `p4_B1`, `p4_B2`, `p4_B6`, `p4_k2`, `p4_alt`, `p4_flat`, `p5_mu05`, `p5_a02`, `p5_a006` 등), `macros.tex` 171개 값과 `cooling_results.json` 이론값이 모두 일치한다. 시뮬레이션 최대 편차(표 `tab_sim_summary`·README 기재값)도 결과 JSON에서 직접 재계산해 일치를 확인했다: P1 성공률 0.000301(이익 0.1505), P2 뜨거운 비율 0.00124(비용 0.1240), P3 준수율 0.000251(선택 비용 0.0455, 경고 비용 0.0940), P4 피해 0.02925(상대 0.000604, 균등 0.06437), P5 뜨거운 비율 0.00115(바닥 0.00103, 비용 0.1150).

---

## 3. 산문 방향성·공식·표·그림 전수 대조 (Study 21 C1 재발 확인)

`paper/main.tex`(초록·서론·모형·결과·부록)와 `manuscript_kr.md`(§2 연구목적, §3 결론)의 방향 단어를 각 미분 부호와 하나씩 짝지어 대조했다.

- P1: “비용 계수가 임계 아래로 떨어지면 진입이 갑자기 켜지고 그 뒤 개인화 강도가 오른다” ↔ `Π*`가 `ca`에 감소, `z*=Lη/ca` 증가 — **일치**. “손실·맞춤화 효율이 클수록 선이 높아진다” ↔ `∂ca_crit/∂L, ∂/∂η, ∂/∂p0>0`, `∂/∂cf<0` — **일치**.
- P2: “급박함이 빨리 식을수록(κ↑) 기다림이 짧아진다”는 **기준점(κ=1.2, ln(24)=3.18>1)에서는 맞지만 무조건 참은 아니다** — `κ<0.1359`에서는 `∂τ*/∂κ>0`. 본문·초록은 “once the log term exceeds one”으로 정확히 쓰고 국문 §2.2도 비단조를 명시하지만, 국문 결론의 해당 문장만 단정형이다 → **m-4**.
- P3: “위험·취약성이 높을수록 경계가 낮아진다” ↔ `∝1/(ρθp0)` — **일치**. “지연이 경계에 미치는 영향은 부호가 하나로 정해지지 않는다” ↔ 두 조건 모두 실제 부호 변화 확인 — **일치**.
- P4: “남는 피해가 균등 배분보다 작다” ↔ `64.58<87.19` — **방향 일치**. 다만 국문 결론의 “약 15%”는 기준 대비 절감량 비(172.4/149.8=1.1509)이고, 잔여 피해 기준 감소율은 25.9% → **M-1**.
- P5: “재접촉이 있으면 바닥값이 생기고 최적 기다림이 짧아진다” ↔ `P_floor=μ/(α+μ)>0`, `∂τ*/∂μ<0`(3.4657→2.7726) — **일치**. “α 미분 부호 경계 0.2786” ↔ 수치 근 0.278620 — **일치**.
- 그림 1–4: `make_figures.py`가 결과 JSON에서 결정적으로 생성하며, 격리 사본 재생성 시 `figures/`·`paper/figures/`와 바이트 동일(G3 0건). 캡션의 방향 설명도 공식과 일치.
- P3 편미분 문단(“Holding the other parameters fixed, A_WD is increasing in f_D, c, τ and σ_D…”)에서 τ는 `σ_D`를 고정한 부분도함수(즉 `f_D=F_D+cτ` 경로)로 읽어야 하며, 바로 다음 문장에서 `σ_D(τ)`를 대입한 총도함수는 부호가 정해지지 않는다고 정확히 구분해 두었다. 혼동 여지는 있으나 수학적으로 틀리지 않음.

---

## 4. 발견 결함

### 중대(M)

#### M-1. P4 절감 비율 표현 불일치·미정의 — “약 15%”와 “잔여 피해 25.9% 감소”의 혼동
- **위치**: `manuscript_kr.md` 130행(“균등 배분보다 남는 피해를 약 15% 더 줄였습니다(64.6 대 87.2)”), 85행(“절감비 1.1509”), `paper/main.tex` 60행 초록(“reduction ratio 1.1509”), 405–406행(“a reduction of 172.4171 against 149.8126 (ratio 1.1509; baseline harm 237.0)”), `README.md` 58행·`README.ko.md` 54행(“ratio 1.1509”).
- **검증 사실**(mpmath 50자리·직접 계산):
  - `R*=64.582882`, `R_unif=87.187428`, 기준 피해 237.0.
  - **잔여 피해 기준 감소율**: `1 − 64.5829/87.1874 = 25.926%` (균등 배분 대비 잔여 피해가 25.9% 더 적음).
  - **기준 피해 대비 절감량 기준**: 물 채우기 절감 172.417118 vs 균등 절감 149.812572 → 비 **1.150886** (절감량이 15.09% 더 큼). `CoolRedTier`/`CoolRedUnif`/`CoolRedRatio`는 이 두 번째 양이다.
- **문제**: `main.tex` 405–406행은 172.4171·149.8126·237.0을 모두 인쇄해 산술적으로 정확하고 정의 가능하다. 그러나 (1) 초록의 “reduction ratio 1.1509”는 무엇 대비 무엇인지 정의가 없어 잔여 피해 비(87.1874/64.5829=1.350)나 감소율(25.9%)로 오해하기 쉽고, (2) 국문 결론은 “**남는 피해**를 약 15% 더 줄였다”고 쓰면서 바로 뒤에 64.6 대 87.2를 제시해, 독자가 계산하면 25.9%가 나와 문장과 숫자가 어긋나 보인다. “절감비 1.1509”라는 표기도 정의가 없다. 공개·사용자 보고에 그대로 인용될 수 있는 대표 결론 문장의 산술 표현 결함이므로 **중대**로 분류한다.
- **권고 수정**:
  - `manuscript_kr.md` 130행: “물 채우기 방식이 균등 배분보다 **남는 피해가 25.9% 더 적었습니다(64.6 대 87.2). 기준 피해 237.0 대비 줄인 양은 172.4 대 149.8로 15.1% 더 컸습니다.**”처럼 두 기준을 분리해 적는다.
  - 초록·§4·`manuscript_kr.md` 85행·`README.md`/`README.ko.md`: “reduction ratio 1.1509”를 “기준 피해 대비 절감량의 비(균등 배분 절감량 149.8126 대비 물 채우기 172.4171의 비 1.1509; 잔여 피해는 균등 배분보다 25.9% 적음)”처럼 정의를 붙이거나, 잔여 피해 감소율 25.9%로 바꾼다.
  - 수치는 바꿀 필요가 없다(모두 정확). 문구·정의만 고치면 된다.

### 경미(m)

#### m-1. 재현 순서에 따라 ZIP 바이트 동일성 게이트가 실패함
- **위치**: `src/verify_theory.py` 940·945·955행(묶음별 벽시계 `seconds`를 `results/theory_verification.json`에 기록), `paper`/`results`/ZIP에 포함된 `results/theory_verification.json`, `README.md` 85–95행 재현 순서.
- **증상**: 격리 사본에서 `python3 src/verify_theory.py`를 먼저 실행하면 `results/theory_verification.json`의 `seconds` 값이 바뀌어(출하본은 예: `0.01`, 재실행 후 `0.16`) ZIP 안의 같은 파일과 바이트가 달라진다. 이어서 `python3 src/check_numbers.py --json`을 실행하면 `zip_identity: ["zip entry differs byte-wise: results/theory_verification.json"]`로 **FAIL(exit 1)** 한다. `build_package.py`를 다시 실행해 ZIP을 재생성하면 다시 PASS. `README.md`의 재현 순서는 `verify_theory.py → … → check_numbers.py → build_package.py → check_numbers.py`라서 중간 게이트에서 한 번 실패하고, `README.ko.md`는 `build_package.py → check_numbers.py` 순서라 통과한다.
- **영향**: 출하된 ZIP과 폴더는 바이트 동일(124/124)이므로 배포물 자체는 정상. 그러나 제3자가 `README.md` 순서대로 재현하면 수치 감사가 FAIL로 보여 재현성 검증에 혼선을 준다.
- **권고**: `seconds` 같은 벽시계 필드를 저장 JSON에서 빼거나(또는 ZIP/동일성 게이트 대상에서 제외), `README.md`와 `README.ko.md`의 재현 순서를 `build_package.py → check_numbers.py`로 통일한다.

#### m-2. P1 경계 행 `p1_ca100`의 부동소수점 동률 처리와 비진입 행 `z*` 표기
- **위치**: `src/experiments.py` `_attack_theory`의 `enters = raw_profit > 0.0`, `src/theory.py` `attack_profit`, `paper/tables/tab_p1_attack.tex`의 `p1_ca100`·`p1_ca105`·`p1_ca120`·`p1_ca160`·`p1_ca240` 행.
- **증상**: `ca=100.0`(정확히 `ca_crit`)에서 `Π*(100)=0`이어야 하는데 부동소수점 반올림으로 `raw_profit=3.5527e-15`가 나와 `enters=True`가 된다. 그 결과 표는 이 행을 `entry yes`, `p*=0.0520`, 모의 이익 `0.0082`로 표시하고 시뮬레이션도 20만 건의 공격을 수행한다. 명제 1은 “`c_a<c_a^crit`일 때만 진입”이라 동률에서는 진입하지 않는 것이 기준이다. 또한 비진입 행(`ca105` 0.3810, `ca120` 0.3333, `ca160` 0.2500, `ca240` 0.1667)도 “최적 강도” 열에 조건부 최대화 해를 그대로 보여 주어 공격자가 실제로 z*>0을 고른 것처럼 읽힌다(시뮬레이션은 z=0·이익 0 처리).
- **영향**: 핵심 수치·최대 편차에는 영향 없음. 경계 행 하나의 표기·판정 문제.
- **권고**: 경계 판정에 작은 허용오차를 두거나(예: `> 1e-9`) 동률 행을 “indifferent/stay out”으로 명시, 비진입 행의 `z*`는 0 또는 “—”로 표시.

#### m-3. 취약성 배수 θ의 정의역(θ≥1)과 평가 조건(θ=0.6, 0.9) 불일치
- **위치**: `paper/main.tex` 219행(“$\theta\ge1$ a vulnerability multiplier”), `manuscript_kr.md` 55행(“$\theta\ge1$”), `paper/main.tex` 368행·`tab_menu_switch.tex`(“low vulnerability $\theta=0.6$”), `manuscript_kr.md` 68행(“저취약 계층(θ=0.6)”), `src/formula_claims.py` ALT2(`theta=0.9`), `src/experiments.py` `p3_theta06`.
- **증상**: 모형은 θ≥1로 선언하는데 조건·수식 검증점이 θ<1을 사용한다. 대수적으로 θ>0이면 모두 성립하므로 계산 오류는 아니나, 가정과 평가점이 어긋난다.
- **권고**: 정의를 “θ>0, 기준 1(1보다 크면 취약, 작으면 저취약)”로 넓히거나, θ=0.6 행을 “가정 밖 외삽”으로 표시하고 `formula_claims.py` ALT2를 θ≥1로 바꾼다.

#### m-4. 국문 결론의 P2 방향 단정과 ‘사회적 비용’ 용어
- **위치**: `manuscript_kr.md` 117–121행.
- **증상**: “급박함이 빨리 식을수록, 확인할 시간이 충분할수록 기다리는 시간은 짧아도 됩니다”는 무조건형이지만, 명제 2는 `ln(Ap0κ/c)<1`(기준에서 κ<0.1359)에서는 `∂τ*/∂κ>0`이다. 본문·초록·국문 §2.2는 이 비단조를 정확히 적고 있으나 결론만 생략했다. 또 “그때 남는 피해는 기다림의 사회적 비용을 감쇠율로 나눈 값”은 `c`(단위 지연당·요청당 마찰 비용)를 총 사회비용 `C(τ)`처럼 부른 것이다(`H*=c/κ` 자체는 맞음).
- **권고**: “일반적으로(최적 지연이 1/κ보다 길 때) …”라는 조건을 붙이거나 괄호로 예외를 밝히고, “시간당 마찰 비용 c를 감쇠율 κ로 나눈 값”으로 고친다.

#### m-5. 사소한 문구·반올림
- **위치**: `paper/main.tex` 257–258행, 506행, `macros.tex` `CoolZstarHigh`.
- **증상**: “at $c_a$ just above $c_a^{crit}$ profit is −1.333”은 실제로는 `c_a=120` 행의 값이고, 바로 위 행인 `c_a=105`의 이익은 −0.381이다. 또 `z*=0.33`(`CoolZstarHigh`)은 다른 곳의 4자리 표기(0.3333)와 자릿수가 다르다.
- **권고**: “at $c_a=120$”으로 고치고 `CoolZstarHigh`를 4자리(0.3333)로 맞춘다.

---

## 5. 변조 탐지 시험 (적대 테스트)

격리 사본을 시험마다 새로 만들어 한 곳씩 고의로 변조한 뒤 `check_numbers.py --json --skip-bib-live`(또는 `pytest`/`verify_theory.py`)를 실행했다. **10종 변조 전부 탐지(FAIL, exit 1)** 되었다.

| # | 변조 내용 | 탐지한 게이트·출력 |
|---|---|---|
| T1 | 표 셀 `tab_p4_alloc.tex`의 `64.583`→`64.999` | FAIL: `regenerated_mismatches: ["paper/tables/tab_p4_alloc.tex"]`, `zip_identity` |
| T2 | `cooling_results.json`의 `p2_base.theory.tau_star` 2.6484→3.0 | FAIL: 재생성 불일치(macros, tab_p2_cooling, fig2), `macros_missing_from_pdf`(결과 SHA 매크로), `zip_identity` |
| T3 | part 파일 `p1_ca060.json`의 `meas.success_rate.mean`→0.5 | `pytest` 1 failed(`test_provenance_check_clean`); FAIL: `part_provenance: part p1_ca060 content hash mismatch`, `zip_identity` |
| T4 | ZIP 엔트리 `README.md`에 한 줄 추가(ZIP만 변조) | FAIL: `zip_identity: ["zip entry differs byte-wise: README.md"]` |
| T5 | `main.tex`의 `eq:taustar` 분모 `\kappa`→`\alpha` | FAIL: `formula_status` `eq:taustar: snippet not found`, bibliography record stale(`main_tex_sha256` 불일치), `zip_identity` |
| T5b | `macros.tex`의 `CoolADP` 4597.4→4597.5 | FAIL: `regenerated_mismatches: ["paper/macros.tex"]`, `zip_identity` |
| T6 | `tests/test_cooling.py`에 `assert True` 추가 | FAIL: G1 `vacuous assertion assert <truthy constant>`(테스트 수 변경에 따른 매크로 재생성 불일치도 함께) |
| T7 | `figures/fig1_attack.png`의 마지막 바이트 1개 반전 | FAIL: G3 `figures/fig1_attack.png differs byte-wise from paper/figures/…`, 재생성 불일치, `zip_identity` |
| T8 | `manuscript_kr.md` 상단 “테스트 42개 통과”→ “43개” | FAIL: G2 `status metric '43 통과' not in RESEARCH_INDEX[S22]`, `zip_identity` |
| T9 | `src/theory.py`의 `cooling_adoption_amount`를 `c/(p0*κ*κ)`로 변경 | `pytest` 4 failed, `verify_theory.py` 8 fails(FALSE), FAIL: `part_provenance`(전 part 코드 해시 불일치), `formula_status` `eq:acool` 불일치, `zip_identity` |

---

## 6. 개인정보·절대경로·패키지 위생

- 텍스트 파일 전체, `paper/main.pdf` 추출 텍스트, PDF 메타데이터(작성자·제목 비어 있음), PNG 청크(텍스트 청크 없음), ZIP 엔트리 이름과 내용을 일반 패턴(작업공간·사용자 홈·Windows 프로필 절대경로, 개인 메일 도메인, 휴대전화 형식)과 소유자 전용 패턴(성명·로마자명·전화 숫자·생일·메일 로컬파트, 환경변수로만 로드)으로 스캔 → **0건**.
- 저자 표기 `TechforHuman (@NewtechforLife) · Independent Researcher`만 사용됨.
- ZIP: 엔트리 124개, 정렬 순서, 고정 시각(2026-12-22 00:00:00), `__pycache__`/`.pytest_cache`/로그/aux 없음, `testzip()` None, 모든 엔트리 폴더 파일과 바이트 동일. `independent_verification_report.md`는 `build_package.py`의 제외 목록에 있어 ZIP에 들어가지 않는다(현재 ZIP 124엔트리 유지).
- 참고: ZIP은 만들어진 뒤 `verify_theory.py`를 다시 돌리면 m-1 때문에 달라지므로, m-1을 고치거나 재패키징 순서를 문서화해야 한다.

---

## 7. 감사 후 저자 측에서 해야 할 일 (감사자는 수정 금지로 미이행)

1. **M-1 수정**(필수): `manuscript_kr.md` 130행의 백분율 문장을 잔여 피해 기준 25.9%와 기준 대비 절감량 기준 15.1%로 분리하고, 초록·§4·`manuscript_kr.md` 85행·README의 “reduction ratio 1.1509”에 정의를 붙인다. 수치는 유지.
2. **m-1~m-5 수정**(권장): 공개 전에 처리한다. 특히 m-1(재현 순서/ZIP 게이트)과 m-3(θ 정의역)은 문서 신뢰도와 직결된다.
3. **상태 문구 갱신**: 이 감사 보고서가 생겼으므로 `README.md`·`README.ko.md` 검증 상태표의 “Third-party independent adversarial verification: not run”, `manuscript_kr.md` 상단 “제3자 적대적 독립검증 … 아직 하지 않았다”, `AUDIT_CHECKLIST.md`의 독립검증 면제 항목, `knowledge/RESEARCH_INDEX.json` S22의 validation/updated를 이 감사 결과(1차 감사 완료, M 1·m 5, 조건부 보류)로 갱신해야 한다. 수정 후에는 수정 에이전트와 분리된 별도 독립검증 에이전트가 재감사를 해야 한다(규칙 5).
4. 수정·재패키징 후 `python3 src/check_numbers.py --json`(PASS)과 `python3 platform/audit_repo.py`(PASS)를 다시 확인하고, ZIP을 최종 변경 단계로 재생성한다.

---

## 8. 점수 산정 근거

- 이론의 정확성·독립 재유도(명제 5개, 경계·상한·비교정태, 80조건 수치): 감점 없음.
- 수치 감사·재현성(결정적 병합 SHA, 42 테스트, 1280검사, 23 수식 주장, 참고문헌 36건 live, Tectonic 17쪽, ZIP 124 바이트 동일): 감점 없음.
- 변조 탐지(10종 전부 탐지)·개인정보 0건·패키지 위생: 감점 없음.
- 감점: M-1(대표 결론의 백분율 기준 혼동 및 미정의 비율) −1.0, m-1(재현 순서 시 ZIP 게이트 실패) −0.4, m-2(경계 행 동률 처리·비진입 행 표기) −0.2, m-3(θ 정의역 불일치) −0.2, m-4(국문 결론 P2 단정·용어) −0.1, m-5(사소한 문구·반올림) −0.1 → **8.0 / 10**.
- 판정: 치명 0건이나 중대 1건이 공개용 대표 결론 문장에 있어 **조건부 보류**. M-1 문구 수정과 상태 문구 갱신 후에는 공개 가능으로 판단한다.

---

## Round 2 — 수정본 제2차 독립 재감사 (2026-12-23)

**검증자**: Round 1과 분리된 별도 제3자 독립검증 에이전트. 연구의 작성·수정에 관여하지 않았고 이번 수정 작업에도 참여하지 않았다.
**검증일**: 2026-12-23 (KST)
**대상**: `TH-Lab/studies/2026-12-ai-phishing-cooling-defense/` 개정본(2026-12-23 00:22 상태, `audit_response.md` 기록 후)
**격리 사본**: 저장소 밖 임시 폴더에 스터디 폴더와 `knowledge/RESEARCH_INDEX.json`만 둔 읽기 전용 미러(비공개 패턴 파일 `.thlab_private_patterns.txt` **없음**)에서 모든 재실행·변조 시험을 수행하고 감사 후 삭제했다. 소유자 전용 패턴 검사는 로컬 비공개 패턴 파일을 환경변수 경로로만 읽기 전용 적용해 별도 수행했다. 원본 연구 코드·원고·그림·ZIP·`audit_response.md`·`LESSONS_LEARNED.md`·`RESEARCH_INDEX.json`·`docs/`는 수정하지 않았고 `git commit`/`git push`도 하지 않았다. 이 보고서 하단에 이 `## Round 2` 섹션을 덧붙인 것만이 유일한 쓰기이며 Round 1 본문은 무수정 보존했다. 이 섹션에도 소유자 개인정보 원문과 절대경로는 적지 않는다.

### R2-1. 종합 판정

| 항목 | Round 1 | Round 2 |
|---|---|---|
| **종합 점수** | 8.0 / 10 | **9.4 / 10** (+1.4) |
| **판정** | 조건부 보류 (중대 M-1 1건) | **공개 가능** — 기술·수학·수치·재현성·개인정보·패키지 관점의 공개 차단 사유 **0건**. 공개 전 Round 2 반영 상태 동기화(§R2-6)와 경미 문구 2건 정리 권장 |
| **치명(C)** | 0건 | **0건** |
| **중대(M)** | 1건 (M-1) | **0건** — M-1 해소 |
| **경미(m)** | 5건 (m-1~m-5) | **미해소 0건** — m-1~m-5 전건 해소, **신규 경미 2건** (N-1·N-2, 문서·주석 정합성, 수치·수학 무관) |
| **재현성** | 병합 JSON SHA `02e9d90a…e483d7` | **SHA-256 `820cd77f2d92711a559fe6ab0f314053cd6536a78052052a6b5a53c2fafa20d7` 바이트 일치** — `--force --workers 4` 재실행 후 `--merge`, `--check` provenance problems 0, 80개 파트 재실행 전후 바이트 동일 |
| **개인정보·절대경로** | 0건 | **0건** — 텍스트 117파일·PNG 8개·PDF 1개·ZIP 125엔트리, 일반 3 + 소유자 전용 6패턴 |
| **변조 탐지** | 10종 전부 탐지 | 회귀 7개 대상 **변조 9종 전부 탐지** — 각 변조가 해당 회귀 테스트를 FAIL시켰고, `seconds` 재저장 변조는 ZIP 게이트도 FAIL |

한 줄 요약: **Round 1의 중대 1건(M-1)·경미 5건(m-1~m-5)이 모두 실질적으로 해소됐다.** P4 절감 비율은 잔여 피해 25.9%와 기준 대비 절감량 비 15.1%(1.1509)로 분리·정의되어 원고·국문 요약·README·매크로가 모두 일치한다. `verify_theory.py`를 두 번 연속 실행해도 `results/theory_verification.json`에는 `seconds`가 없고 바이트가 동일하며 ZIP 게이트를 깨지 않는다. `p1_ca100` 동률은 비진입(`enters=False`, `z*=0.0000`)으로 표기·시뮬레이션되고 다른 조건의 측정값·핵심 이론값은 Round 1 최대 편차와 동일하다. θ 정의역은 θ>0으로 통일되고 ALT2는 θ=1.1로 옮겨졌으며, 국문 결론은 P2 비단조 조건(κ<0.1359)과 `c` 용어를 바로잡았고, `c_a=120`·`CoolZstarHigh` 0.3333도 반영됐다. 격리 사본에서 게이트 8종이 모두 PASS했고(49 테스트, 14묶음 1293검사 0실패, 병합 JSON SHA 일치, 서지 36/36 live, 수치 감사 0불일치·G1–G4 0·173매크로, Tectonic 17쪽 무경고·텍스트 동일, ZIP 125/125 바이트 동일, 개인정보 0), 변조 9종을 모두 잡았다. 남은 것은 문서·주석 정합성 신규 경미 2건(N-1·N-2)과 Round 2 결과를 반영하는 공개 전 상태 동기화뿐이다.

### R2-2. Round 1 결함 전건 해소 검증

| ID | Round 1 결함 요지 | Round 2 확인 내용(직접 대조·재실행) | 판정 |
|---|---|---|---|
| **M-1** (중대) | P4 절감 비율 “약 15%”와 잔여 피해 기준 25.9% 혼동, `ratio 1.1509` 미정의 | `manuscript_kr.md` 89–91행(연구목적 4)과 140–141행(결론 넷째): 잔여 피해 **25.9%**(64.6 대 87.2)와 기준 피해 237.0 대비 절감량 **15.1%**(172.4 대 149.8, 1.1509배)로 분리. `paper/main.tex` 초록 60–63행·P4 결과 411–414행: 기준 피해 `\CoolBaseline` 대비 절감량 `\CoolRedTier`/`\CoolRedUnif`(절감량 비 `\CoolRedRatio`=1.1509, `\CoolRedRatioPct`=15.1% 더 절감), 잔여 피해 `\CoolRedResidPct`=25.9% 적음으로 정의. `README.md` 60행·`README.ko.md` 56행 동일. `paper/macros.tex` 134–138행: `\CoolRedRatio`=1.1509, `\CoolRedRatioPct`=15.1, `\CoolRedResidPct`=25.9, `\CoolRedTier`=172.4171, `\CoolRedUnif`=149.8126. 옛 결함 문구(“약 15% 더 줄였습니다”, 무정의 `reduction ratio`)는 연구 문서·원고에서 0건(보존된 Round 1 보고서와 `audit_response.md`에만 있음). 결과 JSON `p4_B4`로 재계산: `1−64.582882/87.187428=25.926%`, `172.417118/149.812572=1.150886`(15.089% 더 큼) — 매크로·산문과 일치 | **해소** |
| **m-1** (경미) | `verify_theory.py`의 벽시계 `seconds` 저장으로 재현 순서에 따라 ZIP 게이트 실패 | `src/verify_theory.py` 946–974행이 `seconds`를 콘솔에만 출력하고 저장 JSON에는 최상위·묶음별 `seconds` 없음(로드 확인). 격리 사본에서 `verify_theory.py` **2회 연속 실행**: exit 0, 14묶음 1293검사 0실패, 최대 잔차 8.333e-07, `results/theory_verification.json` SHA-256 `b9561574377327d2292afc1b50e0037c7c3d40e28ec8c802f1af7bfe39a9b594`가 2회 동일하며 출하본과도 바이트 동일. 이어서 `experiments --force/--merge`, `verify_bib.py` live, `check_numbers.py --json`을 실행해도 `zip_identity: []`·PASS. `README.md`·`README.ko.md` 재현 순서도 `… → build_package.py → check_numbers.py`로 통일 | **해소** |
| **m-2** (경미) | `p1_ca100` 부동소수점 동률(3.55e-15)을 진입으로 처리, 비진입 행 `z*`에 조건부 최대화 해 표시 | `src/theory.py` 157행 `ENTRY_TOL=1e-9`, 193–196행 `attack_enters`가 `attack_profit > ENTRY_TOL`(동률 비진입). `src/experiments.py` 183–194행 `_attack_theory`: 비진입 시 `z_star=0.0`, 조건부 해는 `z_cond`로 분리, `enters`·`profit`·`success_rate`·`z_used` 0. 결과 JSON `p1_ca100`: `enters=0.0`, `z_star=0.0`, `z_cond=0.4`, `profit=0.0`, `success_rate=0.0`, `hyper.enters=0`, `hyper.z_used=0.0`, 측정 `attack_mass`·`success_rate`·`profit` mean 0.0. 표 `tab_p1_attack.tex`의 `p1_ca100` 행 `0.0000 & no & 0.0000 & 0.0000 & 0.0000 & 0.0000`, 비진입 행 전체 `z*=0.0000`, 캡션 아래 각주에 비진입 `z*=0`·동률 비진입 명시. 80개 파트 `--force` 재실행 후 80개 전부 재실행 전후 바이트 동일. P1 최대 편차는 여전히 `p1_cap15`의 성공률 0.000301(이익 0.1505)이고 Round 1 최대 편차와 동일. **단, m-2가 비진입 7개 행(ca105·ca120·ca160·ca240·L400·cap25·cf55)의 표시 `z*`도 조건부 값에서 0.0000으로 바꿨으므로**(Round 1 보고서에 조건부 값 0.3810·0.3333·0.2500·0.1667이 명시된 ca105~ca240 포함) “바뀐 조건은 p1_ca100 하나뿐”이라는 `audit_response.md` 55·130행 서술은 측정값·핵심 이론값에는 맞지만 표시 `z*`까지 포함하면 부정확하다(신규 N-2). `verify_theory.py` 동률 회귀 +13검사(`g1_entry_boundaries` 63→76, 총 1280→1293) | **해소** (N-2 별도) |
| **m-3** (경미) | θ≥1 선언과 θ=0.6·0.9 평가점 불일치 | `paper/main.tex` 224–225행 `$\theta>0$ … ($\theta=1$ the baseline group, $\theta>1$ more vulnerable and $0<\theta<1$ less vulnerable)`, `manuscript_kr.md` 58행 `θ>0(1이 기준 계층, 1보다 크면 더 취약, 1보다 작으면 저취약)`, `src/theory.py` 43–44행·125행 docstring/주석 동일. `src/formula_claims.py` ALT2 `theta=1.1`(BASE 1.0, ALT1 1.2 — 세 평가점 모두 θ≥1, 정의역 θ>0 내), `p3_theta06`(0.6)은 정의역 내 저취약 평가점으로 유지. 수식 주장 23/23 PASS. 남은 “θ≥1” 잔재는 연구 코드·원고·요약에 0건 | **해소** |
| **m-4** (경미) | 국문 결론 P2 무조건 단정·`c`를 ‘사회적 비용’으로 호칭 | `manuscript_kr.md` 121–131행: “최적 기다림이 감쇠율의 역수(1/κ)보다 길 때, 즉 ln(Ap0κ/c)>1일 때 … 기다리는 시간이 짧아집니다. 기준 설정(κ=1.2)이 그 경우입니다. 다만 … κ<0.1359이면 방향이 반대로 바뀌어 …”로 비단조 조건·부호 경계 명시. `c`는 “단위 시간당 마찰 비용 c를 감쇠율 κ로 나눈 값(c/κ)”으로 정정(§2.2의 사회비용 C(τ)와 구분). 독립 확인: `e·c/(A p0)=e·5/(5000·0.02)=0.135914`, 기준 `ln(A p0 κ/c)=ln(24)=3.178>1` — 수치 일치 | **해소** |
| **m-5** (경미) | `c_a just above c_a^crit`의 −1.333은 실제 `c_a=120`, `z*=0.33` 자릿수 | `paper/main.tex` 263–264행 “at $c_a=120$ (just above $c_a^{\rm crit}=\CoolCacrit$) the maximised profit is $\CoolProfitHigh$ and the attacker stays out”, 513–515행 “at $c_a=120$ … $z^{\star}=0$ (the conditional maximiser $\eta L/c_a$ is $\CoolZstarHigh$)”로 정정, 옛 문구(“just above $c_a^{\rm crit}$ profit is”)는 0건. `paper/macros.tex` 122행 `\CoolProfitHigh`=−1.333, 174행 `\CoolZstarHigh`=0.3333(4자리). 표 `p1_ca120` 행 `z*=0.0000 & no`, `Π* th=0.0000`. 비진입 조건의 ‘maximised profit’ 용어·함수 docstring 관련 신규 N-1 참조 | **해소** (N-1 별도) |

### R2-3. 전 게이트 격리 사본 재실행 결과

모든 명령은 저장소 밖 격리 사본(스터디 폴더 + 읽기 전용 `knowledge/RESEARCH_INDEX.json` 미러, 비공개 패턴 파일 없음)에서 실행했다.

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **PASS — 49 passed** (0.36 s, 이후 재실행 0.24 s) |
| 이론 독립경로 검증 | `python3 src/verify_theory.py` (2회 연속) | **PASS — 14묶음, 1293검사, 실패 0, 최대 잔차 8.333e-07**; 2회 모두 `results/theory_verification.json` SHA-256 `b9561574377327d2292afc1b50e0037c7c3d40e28ec8c802f1af7bfe39a9b594` 동일·출하본과 바이트 동일, `seconds` 키 없음. 묶음별 검사 수 72/76/80/114/16/55/16/155/97/187/70/271/71/13 합 1293(`g1_entry_boundaries` 63→76, +13) |
| 실험 강제 재실행 | `python3 src/experiments.py --force --workers 4 && python3 src/experiments.py --merge` | **PASS — 80조건**. 병합 JSON SHA-256 **`820cd77f2d92711a559fe6ab0f314053cd6536a78052052a6b5a53c2fafa20d7`** (기대값과 바이트 일치). 80개 파트 전부 재실행 전후 바이트 동일, `results/cooling_results.json`의 80조건 측정·이론값 재실행 전후 완전 동일 |
| 출처 검사 | `python3 src/experiments.py --check` | `provenance problems: 0` (exit 0) |
| 참고문헌 실시간 검증 | `python3 src/verify_bib.py` (live) | **PASS — 36/36 일치(arXiv 28·DOI 8), 인용 36, 오류 0**. `results/bib_verification.json` SHA-256 `cdd405d04f8c858cd45aca7b561e7cbcd329e4f1282eaab7e320141311eb9c9b`(출하본과 바이트 동일), `inputs.main_tex_sha256` `258a130c276781c4b63153b9f077749475949e1470a2abc383909f6f6ed4f51a` = 현재 `paper/main.tex`, `refs_bib_sha256` `41d681b5211ddf8888c7ab0db1d19b698bae0a48606de687ead14f822f1f9266` = 현재 `paper/refs.bib` |
| 수치 감사 | `python3 src/check_numbers.py --json` (live, 소유자 패턴은 환경변수 경로로만 적용) | **VERDICT: PASS (0 mismatches)** — 매크로 173/주장 173, 재생성 불일치 0, 수식 주장 23/23 실패 0, 산문 수 불일치 0, 매크로-숫자 오타 0, PDF 17쪽, 표 10/10, 그림 4/4, 서지 live exit 0 PASS, **G1–G4 0/0/0/0**, part provenance 0, **ZIP 바이트 동일성 0** |
| Tectonic 빌드 | `.tools/tectonic -X compile main.tex` (별도 빌드 사본) | **exit 0, 17쪽**, 로그에 warning/Overfull/Underfull/미정의 참조 **0**(실행 환경 Fontconfig 안내 1줄만). 17쪽 추출 텍스트가 배포 `paper/main.pdf`와 **전 쪽 동일**; PDF 생성시각 메타데이터만 다름(정상) |
| ZIP 바이트 동일성 | `phishing_cooling_package.zip` 125엔트리 직접 대조 | **PASS — 125/125 바이트 동일**, `zipfile.testzip() is None`, 엔트리 정렬, 단일 최상위 폴더, 고정 시각 2026-12-22 00:00:00. ZIP에 없는 폴더 파일은 `figures/.gitkeep`·`results/.gitkeep`·`independent_verification_report.md`·ZIP 자신 4개(모두 의도된 제외), `audit_response.md`는 ZIP에 포함. ZIP SHA-256 `772a8066b080a4e2bbee995d3637c34d8db441c578248079dcc3605857df9e1a`, `paper/main.pdf` SHA-256 `5f54204d8d01569875d0aff2d22fbf88639b32a978afc311384e5036bcd243af` |
| 개인정보·절대경로 독립 스캔 | 텍스트 117파일, PNG 8개(텍스트 청크 없음), PDF 1개(작성자·제목 메타데이터 비어 있음), ZIP 125엔트리(이름·내용·내부 PDF 텍스트·PNG 청크), 일반 3 + 소유자 전용 6패턴(로컬 비공개 패턴 파일 읽기 전용) | **0건** |

> 보충: 게이트 실행 순서는 `verify_theory.py` ×2 → `experiments.py --force/--merge` → `verify_bib.py` live → `check_numbers.py --json`이었고, Round 1 m-1이 지적한 순서에서도 ZIP 게이트가 PASS했음을 확인했다. `independent_verification_report.md`는 ZIP 제외 대상이므로 이 Round 2 섹션을 덧붙여도 ZIP 125엔트리와 그 바이트는 변하지 않는다(원본 ZIP SHA-256도 위 값 그대로).

### R2-4. 변조 탐지 시험 (격리 사본, 신규 회귀 7개 대상)

핵심 변조를 격리 사본마다 새로 만들어 한 곳씩 적용하고 `python3 -m pytest -q tests`를 실행했다. **9종 변조 전부 해당 회귀 테스트가 FAIL(exit 1)**했다.

| 시험 | 변조 내용 | 기대 탐지 | 실제 결과 |
|---|---|---|---|
| T1 | `manuscript_kr.md` 결론 넷째를 옛 문구 “남는 피해를 약 15% 더 줄였습니다(64.6 대 87.2)”로 원복 | `test_m4…` | **FAIL** — `test_m4_korean_conclusion_carries_the_p2_condition_and_c_definition` (1 failed, 48 passed) |
| T2 | `paper/macros.tex`에서 `\CoolRedResidPct` 정의 삭제 | `test_m1_relative…` | **FAIL** — `test_m1_relative_reduction_measures_are_distinct` (1 failed, 48 passed) |
| T3 | `results/theory_verification.json`에 `"seconds": 0.01` 재삽입 | `test_m1_theory…` | **FAIL** — `test_m1_theory_verification_json_has_no_wall_clock_field` (1 failed, 48 passed) |
| T4 | `src/verify_theory.py`가 `out["seconds"]`를 다시 저장하도록 변조 후 `verify_theory.py` 재실행 | `test_m1_theory…` + ZIP 게이트 | **FAIL** — 같은 테스트 FAIL(1 failed, 48 passed), 이어서 `check_numbers.py --json --skip-bib-live` rc=1: `zip_identity: ["zip entry differs byte-wise: results/theory_verification.json", "zip entry differs byte-wise: src/verify_theory.py"]` |
| T5 | `src/theory.py`의 `ENTRY_TOL = 1e-9` → `0.0` 복원 | `test_m2_tie…` | **FAIL** — `test_m2_tie_at_entry_threshold_stays_out` 외 코드 해시 변경에 따른 `test_results_file_integrity`·`test_provenance_check_clean` (3 failed, 46 passed) |
| T6 | `paper/tables/tab_p1_attack.tex`의 `p1_ca100` 행을 `0.4000 & yes & 0.0400`으로 변조 | `test_m2_nonentry…` | **FAIL** — `test_m2_nonentry_rows_show_zero_intensity` (1 failed, 48 passed) |
| T7 | `src/formula_claims.py` ALT2를 `theta=0.9`로 복원 | `test_m3_theta…` | **FAIL** — `test_m3_theta_domain_declaration_matches_evaluation_points` (1 failed, 48 passed) |
| T8 | `manuscript_kr.md` 결론의 “단위 시간당 마찰 비용”을 “기다림의 사회적 비용”으로 원복 | `test_m4…` | **FAIL** — `test_m4_korean_conclusion_carries_the_p2_condition_and_c_definition` (1 failed, 48 passed) |
| T9 | `paper/macros.tex`의 `\CoolZstarHigh`를 0.3333→0.33으로 변조 | `test_m5_profit…` | **FAIL** — `test_m5_profit_high_is_stated_at_ca_120_with_four_decimals` (1 failed, 48 passed) |

신규 회귀 7개는 모두 공허하지 않으며(G1 0), 변조가 들어오면 실제로 FAIL한다. 무변조 원본은 49 passed다.

### R2-5. 신규·잔여 항목

**신규 경미 (2건, 수치·수학 무관)**

- **N-1 (경미·문서/주석)**: 비진입 조건에서 “maximised profit”이라는 표현이 조건부 최댓값과 선택 이익을 혼동하게 한다. `src/theory.py` 185행 docstring은 `attack_profit`이 “Maximised attacker profit per target Pi*(ca) (0 if the attacker stays out)”이라고 적었지만 구현은 비진입에서도 조건부 최댓값(예: `c_a=120`에서 −1.333)을 그대로 반환한다. `paper/main.tex` 263–264·513–515행은 “at $c_a=120$ the maximised profit is −1.333, so the attacker stays out”이라고 쓰는데, 같은 조건의 표 `tab_p1_attack.tex` `p1_ca120` 행은 `Π* th = 0.0000`(선택 이익 기준)이라 독자가 두 값을 대조하면 혼동할 수 있다. 권고: 본문·docstring을 “conditional maximised profit (before the option to stay out)”처럼 명시적 조건부 값으로 표현한다(수치·결과 변경 없음, 문구·주석만).
- **N-2 (경미·문서)**: `audit_response.md` 55·130행의 “바뀐 조건은 `p1_ca100` 하나뿐이며 나머지 79개 조건의 측정값·이론값은 불변”이라는 서술이 m-2 수정 범위를 축소해 적었다. m-2는 비진입 7개 행(ca105·ca120·ca160·ca240·L400·cap25·cf55)의 표시 `z*`도 조건부 값에서 0.0000으로 바꿨다(같은 문서 52행에 적은 대로 비진입 행 `z*=0.0000` 통일). 측정값과 성공률·이익·임계 등 핵심 이론값은 불변임을 재실행으로 확인했으므로, 문구를 “측정값과 핵심 이론값은 불변, 비진입 행의 표시 `z*`는 m-2에 따라 0으로 통일”로 정확히 쓰면 된다(수치·게이트 영향 없음).

**비차단 관찰**

- **O-1**: 이 Round 2 섹션이 추가되면 “2차 재감사는 아직 하지 않았다/대기”라는 상태 문구가 낡는다. 현 시점 문서들(`paper/main.tex` 641–645행, `README.md`·`README.ko.md` 상태·검증 표, `manuscript_kr.md` 상단·결론 마지막 문단, `AUDIT_CHECKLIST.md` Independent verification 항목, `audit_response.md` 머리·5절, `knowledge/RESEARCH_INDEX.json` S22의 `validation.measured`/`not_run`·`open_gaps`)은 Round 1 시점 기준으로는 정확했지만, Round 2 결과(9.4/10, 공개 가능, 미해소 0, 신규 경미 2건 N-1·N-2)를 반영해 동기화하는 것이 공개 전 필수다(G2가 국문 요약 상단과 색인을 함께 검사하므로 함께 수정).
- **O-2**: 자동 게이트는 문서·주석의 의미 정합성(예: N-1의 “maximised profit” 용어, N-2의 변경 범위 서술)까지 감시하지 않는다. 수치·재현성·ZIP·개인정보 게이트는 이번에도 전부 작동했다.
- **O-3**: 검증 한계는 Round 1과 같다. 수학·코드·수치·서지·개인정보·패키지의 계산적 검증이며, 실제 금융·피싱 현장 로그 실험, LLM·인간 피험자 실험, 인간 동료심사는 수행하지 않았다(연구 자체도 하지 않았다고 명시). 파라미터는 예시값이다.

### R2-6. 공개 전 남은 단계 (감사자는 수정 금지로 미이행)

1. **N-1·N-2 문구 정리(권장, 차단 아님)**: `src/theory.py` 185행 docstring과 `paper/main.tex` 263–264·513–515행의 “maximised profit”을 “conditional maximised profit”으로 명확히 하고, `audit_response.md` 55·130행의 변경 범위 서술을 정확히 고친다.
2. **Round 2 반영 상태 동기화(필수)**: 위 O-1 위치들에 Round 2 결과를 반영한다. `paper/main.tex`을 수정하면 `verify_bib.py`(live)로 `main_tex_sha256`을 갱신하고, `build_tables.py`·`make_figures.py` → Tectonic 재컴파일 → `check_numbers.py --json` → `build_package.py`(ZIP 재빌드, 마지막 변경 단계) → `platform/audit_repo.py` 순으로 재검증해 ZIP 바이트 동일·G1–G4 0·개인정보 0을 재확인한다. `independent_verification_report.md`는 ZIP 제외이므로 이 Round 2 기록 자체는 ZIP 엔트리 수를 바꾸지 않는다.
3. **게시·커밋은 사용자 승인 몫**: `docs/` 게시와 `git commit`/`git push`는 이 감사 범위 밖이며 수행하지 않았다.

### R2-7. 점수 산정 근거와 검증 한계

- **가점(강점)**: Round 1의 중대 M-1과 경미 m-1~m-5가 모두 요구대로 해소됐다. P4 절감 비율은 두 기준으로 분리·정의되어 원고·국문 요약·README·매크로·PDF가 일치하고, `verify_theory.py` 재실행은 결정적으로 바이트 동일하며 ZIP 게이트를 깨지 않는다. `p1_ca100` 동률은 비진입으로 처리되고 80개 파트·병합 JSON SHA-256 `820cd77f…fafa20d7`가 기대값과 바이트 일치한다. θ 정의역·ALT2·국문 결론 P2 조건·`c` 용어·`c_a=120`·`CoolZstarHigh` 0.3333도 모두 확인됐다. 격리 사본 게이트 전부 PASS(49 테스트, 14묶음 1293검사 0실패, 최대 잔차 8.333e-07, 173매크로·23수식 주장·10표·4그림, G1–G4 0, 서지 36/36 live, Tectonic 17쪽 무경고·텍스트 동일, ZIP 125/125 바이트 동일, 개인정보 0)이고 변조 9종을 전부 탐지했다.
- **감점(약점)**: (1) 문서·주석 정합성 신규 경미 2건(N-1 조건부 최댓값 용어·docstring 불일치, N-2 변경 범위 서술 부정확) — −0.2. (2) Round 2 반영 상태 동기화가 아직 필요하고, 자동 게이트가 산문·주석의 의미 정합성을 감시하지 않는 구조적 한계(O-1·O-2) — −0.4. (3) 검증 한계는 Round 1과 동일하게 실제 현장 로그·피험자·LLM 실험과 인간 동료심사가 없다는 점이며, 이는 연구가 스스로 밝힌 범위 한계다.
- **점수**: 위 감점을 반영해 **9.4 / 10**.
- **판정**: **공개 가능**. 치명·중대 0건, 미해소 0건. 공개 전 Round 2 반영 상태 동기화(§R2-6)와 경미 문구 2건 정리를 권장하며, 이는 연구의 수학·수치·재현성·개인정보·패키지 무결성을 막는 결함이 아니다.

