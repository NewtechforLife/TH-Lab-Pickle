[English](README.md) | 한국어

# 2026-12 — 차분프라이버시 예산 고갈과 소수 집단 보호 경계

**연구 질문(한 문장)**: 전체 기준으로는 안전해 보이는 차분프라이버시 예산이 언제 고갈되거나 소수 집단을 먼저 노출하는가, 그리고 합성·집단 적응형 배분·보호 사다리·물 채우기·잡음 있는 감사를 지배하는 닫힌 해 경계는 무엇인가?

- 저자: TechforHuman (@NewtechforLife) · Independent Researcher
- 연구 폴더: `studies/2026-12-dp-budget-minority-protection/` (id: `S27`)
- 상태: **1차 독립검증 7.0/10(조건부 보류) 결함 18건 수정 → 2차 독립 재감사 8.7/10(공개 가능) → R2-N1–R2-N6 마감·Study 27로 배포 완료** — 별도 독립검증 에이전트가 격리 사본을 1차 감사해 7.0/10(조건부 보류: 치명 0, 중대 M1–M4, 경미 m1–m14, 정합 변조 미탐지 10종), 다시 2차 재감사해 8.7/10(공개 가능: 치명 0·중대 0, 경미 R2-N1–R2-N6, 잔여 한계 R2-N7)으로 판정했다. 1차 결함 18건과 2차 경미 6건은 이 마감 개정에서 모두 닫았고 R2-N7은 한계로 문서화했다(`audit_response.md` §7). 마감본 3차 재감사, 인간 동료심사, 실제 의료·인구 데이터, LLM 실험, 사람 대상 실험은 수행하지 않았다.
- 산출물: `paper/main.pdf`(18쪽), `paper/main.tex`, `manuscript_kr.md`, `audit_response.md`, `dp_budget_package.zip`, `src/`, `tests/`, `results/`, `figures/`

## 핵심 수치 (기준점, 예시값)

| 명제 | 닫힌 해 | 기준점 값 |
|---|---|---|
| P1 합성·고갈 | $\varepsilon(n)=n\rho+2\sqrt{n\rho c}$, $n_{\max}=(\sqrt{\varepsilon_{\rm tot}+c}-\sqrt c)^2/\rho$ | $n_{\max}=454$(질의별 합성 23), $\varepsilon^{\star}=1.0730$, $n^{\star}=38$ |
| P2 소수 집단 상한 | $\varepsilon_V^{\star}=\varepsilon_{\rm tot}/(1+(\pi/(1-\pi))^{2/3})$, $\varepsilon_{\rm tot}^{\rm crit}=\varepsilon_V^{\rm safe}(1+(\pi/(1-\pi))^{2/3})$ | $\varepsilon_V^{\star}=3.8860$, $\varepsilon_V^{\rm safe}=1.6175$, $\varepsilon_{\rm tot}^{\rm crit}=1.6649$, $N_V^{\rm crit}=4823.8$ |
| P3 보호 사다리 | $\max\{r_{01},0\}<\min\{r_{12},r_{13},1\}$, $\max\{r_{12},r_{02},0\}<\min\{r_{23},1\}$ | $r_{01}=0.2667$, $r_{12}=0.4000$, $r_{23}=0.7200$, $C_{\rm pop}=34.6533$ |
| P4 상한 물 채우기 | $\varepsilon_i^{\star}=\min\{\bar c_i,\max\{0,(1/\gamma)\ln(x_i/\mu)\}\}$ | $\mu=804.40$, $R_{\rm wf}=8964.77$, $R_{\rm eq}=9554.67$, 감소 0.0617 |
| P5 잡음 감사 | $\delta<\delta_{\max}=(pL-k)/((1-p)W)$, $f^{\star}=\sqrt{p\ell/(k+(1-p)W\delta)}$, $q^{\star}=\ln(\kappa(1-p)W/h)/\kappa$ | $\delta_{\max}=0.2174$, $\delta_{\rm sw}=0.6522$, $q^{\star}=3.4168$, $h_{\rm col}=8.0754$ |

P4의 비례·위험우선 규칙은 등급별 상한을 무시하는 상한 없는 참조 규칙이다. 17개 조건 중 비례 규칙은 13개, 위험우선 규칙은 16개에서 상한을 넘고, 4개 조건에서는 상한이 걸려 실행 불가능한 비례 규칙의 잔여위험이 실행 가능한 물 채우기보다 낮게 나온다. 실행 가능한 비교 대상은 상한이 적용된 균등수위 분할이다.

병합 결과 SHA-256: `60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4`(앞 8자리 `60c42003`).
이론 검증 기록 SHA-256: `3159f7d1ef1c04d874e9e323ce5c199bee192f8f8a1e454675dba41fcd51f490`(`3159f7d1`).
매크로 465개. 검증 검사 312개(정의상 항등식 15개, 독립 경로 297개, 실패 0, 최대 잔차 2.51e-07).

## 폴더 구성

| 경로 | 역할 |
|---|---|
| `src/theory.py` | P1~P5 닫힌 해와 기준점 `Params` |
| `src/env_dp.py`, `src/env_audit.py` | 두 CPU 환경(PCG64, MT19937) |
| `src/experiments.py` | 조건 등록부(조건 104개 × 시드 30개), part 파일, 결정적 병합 |
| `src/verify_theory.py` | 독립 경로 수치 검증(312개 검사) |
| `src/build_tables.py` | `paper/macros.tex`, 표 9개, `results/macro_claims.json` 생성 |
| `src/formula_claims.py` | 표시 수식 주장 25개를 세 지점에서 이론과 대조 |
| `src/make_figures.py` | 그림 4장(`figures/`, `paper/figures/`) |
| `src/check_numbers.py` | 수치 감사 + 정적 사전 게이트 G1~G4 + 의미 pin |
| `src/verify_bib.py` | arXiv/Crossref 1차 기록과 실시간 문헌 대조 |
| `src/build_package.py` | `dp_budget_package.zip` 생성 |
| `tests/` | pytest 모음(pin·음성 대조 테스트 포함) |
| `results/` | 병합 JSON, 조건별 part, 이론 검증·문헌 기록 |
| `paper/` | LaTeX 원본, 생성 매크로·표, 그림, 컴파일된 `main.pdf` |
| `manuscript_kr.md` | 국문 요약(쉬운 결론 먼저) |

## 검증 상태 (2026-12-24 기준)

| 항목 | 상태 | 근거 |
|---|---|---|
| 닫힌 해 검증 | 실측: 312개 검사(항등식 15, 독립 297), 실패 0, 최대 잔차 2.51e-07 | `python3 src/verify_theory.py` |
| CPU 시뮬레이션 | 실측: 조건 104개 × 시드 30개, 부트스트랩 2000회, 강제 재실행 2회 바이트 동일 | `python3 src/experiments.py --force`; `--merge` |
| 수치 감사·정적 게이트 | 실측: 0 불일치, G1~G4 0건 | `python3 src/check_numbers.py --json` |
| 단위 테스트 | 실측: 전건 통과 | `python3 -m pytest -q tests` |
| 문헌 검증 | 실측: 27개 항목, 27개 실시간 일치(arXiv 19, DOI 8), 27개 인용 | `python3 src/verify_bib.py` |
| 제3자 독립 검증(1차) | 실측: 7.0/10, 조건부 보류(치명 0, 중대 M1–M4, 경미 m1–m14, 정합 변조 미탐지 10종); 결함 18건 수정 | `independent_verification_report.md`, `audit_response.md` |
| 2차 독립 재감사 | 실측: 8.7/10, 공개 가능(치명 0·중대 0, 경미 R2-N1–R2-N6, 잔여 한계 R2-N7); R2-N1–R2-N6 마감 개정에서 종결 | `independent_verification_report.md`(Round 2 섹션), `audit_response.md` §7 |
| 마감본 3차 재감사 | **미수행(후속 단계)** | 별도 독립검증 에이전트가 수행 예정(규칙 5) |
| 인간 동료심사 | **미수행** | — |
| 실제 의료·인구 데이터, LLM 실험, 사람 대상 실험 | **미수행** | 합성 CPU 시뮬레이션만 사용 |

## 재현 (이 폴더에서)

```bash
python3 src/verify_theory.py
python3 src/experiments.py --force --workers 8 && python3 src/experiments.py --merge
python3 src/verify_bib.py
python3 src/build_tables.py && python3 src/make_figures.py
cd paper && tectonic -X compile main.tex && cd ..
python3 src/check_numbers.py --json
python3 -m pytest -q tests
python3 src/build_package.py
```

## 알려진 한계

- 다섯 모형은 의도적으로 단순화한 것이다: 감도 1 가우스 메커니즘 합성, 멤버십 사후 상한을 동반한 두 집단 라플라스 공개, 비용이 선형인 네 보호 도구와 균등 노출 분포, 지수적 잔여위험을 가진 다섯 등급과 등급별 상한, 상한이 있는 선형 ROC 감사.
- CPU 환경은 구현을 점검할 뿐 가정을 검증하지 않는다.
- 모든 매개변수는 예시값이며 어떤 실제 시스템의 추정치도 아니다.
- 1차 제3자 독립검증(7.0/10, 조건부 보류)과 2차 독립 재감사(8.7/10, 공개 가능; 경미 R2-N1–R2-N6를 마감 개정에서 종결, 잔여 한계 R2-N7 문서화)를 마쳤다. 마감본에 대한 3차 재감사·인간 동료심사·실제 데이터 검증은 후속 단계로 남아 있다.

## AI 활용 공시

이 연구는 저자의 지시 아래 AI 에이전트의 보조로 수행되었습니다(모형 정식화, 구현, 실험, 분석, 그림, 표, 원고 초안, 수치 검증). 저자는 결과와 한계를 검토하고 내용에 전적으로 책임을 집니다.
