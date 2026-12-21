# 제3자 적대적 독립 검증 보고서 — Study 19 (2026-12-agent-least-privilege-pareto)

**검증자**: 별도 독립검증 에이전트 (연구의 작성·수정 과정에 전혀 관여하지 않았고, `src/theory.py` 등
연구 코드 경로를 공유하지 않음).
**검증일**: 2026-12-21 (KST)
**대상**: `studies/2026-12-agent-least-privilege-pareto` (저자 측 공개본, 2026-12-20 상태)
**격리 사본**: 저장소 밖 임시 폴더에 통째로 복사한 사본에서만 모든 재실행·변조 테스트를 수행했고,
검증 후 삭제했다. 원본 연구 파일·`RESEARCH_INDEX.json`·`LESSONS_LEARNED.md`·`platform/`은 읽기만
했으며 수정·커밋·푸시는 하지 않았다. 이 보고서 파일 하나만 새로 쓴다.

---

## 1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **8.5 / 10** |
| 치명 | **0건** |
| 중대 | **2건** (M1 개인정보 패턴 노출, M2 임계값 위치 서술 오류) |
| 경미 | **5건** (m1–m5) |
| 재실행 SHA-256 | **일치** — `423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a` (2회 `--force` 재실행+병합 모두 바이트 동일) |
| 수학 | 명제 1–4와 증명 모두 독립 재유도·수치 대조에서 **옳음**; 반례 0건 |
| 데이터 조작·날조 | 발견되지 않음 |
| 공개 가능 여부 | **조건부 보류** — 중대 2건(개인정보 패턴 제거 후 ZIP 재빌드, `paper/main.tex:302` 문장 수정 후 PDF 재컴파일)을 해결하기 전에는 공개하지 말 것. 해결 후에는 공개(arXiv/워크숍) 가능한 수준 |

한 줄 요약: **이론·수치·재현성·패키지는 전부 검증을 통과했다(49조건 전수 재실행 SHA-256 일치, 16,097검사 0실패, 107매크로·9표·4그림·27서지 정합). 다만 공개 패키지의 `src/check_numbers.py`에 소유자 개인정보가 정규식 패턴으로 평문 하드코딩되어 있고(M1), 논문 4절의 "기준값이 두 임계값 사이에 있다"는 서술이 자기 수치와 모순된다(M2).**

---

## 2. 실행한 게이트 (격리 사본, 원본과 같은 파일)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 단위 테스트 | `python3 -m pytest -q tests` | **34 passed** (0.29 s) |
| 독립 수치 검증기 | `python3 src/verify_theory.py` | **PASS**, 12묶음 / 16,097검사 / 실패 0 / 최대 잔차 1.843e-06 |
| 실험 전수 재실행 | `python3 src/experiments.py --force --workers 4` (2회) | 49조건 전부 재생성(1초 내외), part 파일 49개 원본과 **바이트 동일** |
| 병합 | `python3 src/experiments.py --merge` (2회) | **SHA-256 `423b0b9d…c692b5a`**, 원본 `results/lpp_results.json`과 바이트 동일 |
| 출처 검사 | `python3 src/experiments.py --check` | provenance problems: **0** |
| 수치 감사(서지 live 포함) | `python3 src/check_numbers.py` | **VERDICT: PASS (0 mismatches)** — 매크로 107, 주장 107, 표·매크로·그림 재생성 변경 0, 수식 주장 22/22, 산문 수 불일치 0, PDF 14쪽, G1–G4 발견 0 |
| 서지 | `check_numbers.py` 내 live `src/verify_bib.py` 재실행 | **exit 0**, 27개(arXiv 17 + DOI 10), 27개 1차 기록 matched, 27개 본문 인용 |
| LaTeX | `tectonic -X compile paper/main.tex` | **14쪽**, LaTeX 경고·Overfull·Underfull·미정의 참조 **0**; 생성 PDF 텍스트가 원본 PDF 텍스트와 동일(38,645자, 메타데이터 생성시각만 상이) |
| 그림 | `python3 src/make_figures.py` (재생성 비교) | 4개 PNG 전부 **바이트 동일** 재생성, 육안 검사 정상 |
| 패키지 | ZIP 대조 | 92개 엔트리, `testzip() is None`, 정렬, 단일 최상위 폴더, 원본 폴더 파일과 **전부 바이트 동일**, 캐시·로그 없음 |
| 변조 탐지 | 게이트별 인위 변조 13종 (아래 7절) | 10종 정상 탐지, **G2 2종 미탐지(m4)**, 1종은 예외 트레이스백으로 비정상 종료(m4) |

---

## 3. 재현성·수치 일치 (전수 검사)

- **전 조 건 재실행으로 확인.** 49개 조건(분류 9·임대 14·분기 16·배분 10)을 저장된 시드로 전부 다시
  돌려 병합한 결과가 원본 `results/lpp_results.json`과 **바이트 단위로 같다**. 시드는
  `2026122001`–`2026122049`로 조건 인덱스와 1:1이며 조건별 30시드다. `--force`를 두 번 반복해도
  같은 SHA-256(`423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a`)이 나오고,
  49개 part JSON도 전부 원본과 바이트 동일하다.
- **이론 블록 독립 대조.** `theory.py`를 쓰지 않는 별도 스크립트로 49조건의 `theory` 값(효용·피해,
  임대 비용·승인율·피해율, 번식 수 $R$·아임계 기대 총수·초임계 발병 확률, 잔여 피해)을 정의에서
  다시 계산해 비교했다: **불일치 0건**.
- **통계 블록 독립 대조.** 76개 비교 셀의 30시드 평균과 부트스트랩(2000회, `default_rng(7)`) 2.5/97.5%
  구간을 독립 재계산해 **불일치 0건**. 76개 이론-대조 셀의 z-점수 최대 절댓값은 **2.19**(|z|>3인 셀 0개),
  초임계 발병률 z 최대 +1.96, 아임계 기대 총수 z 최대 −2.00으로 모두 몬테카를로 오차 범위다.
- **보고된 최대 편차 재현**: P1 0.10595(보고 0.106), P2 0.017131(0.0171), P3 발병 0.010940(0.0109),
  P3 기대 총수 1.13056(1.13, 13.889→12.758), P4 0.004188(0.00419). 원고·README·INDEX와 일치.
- **그림·표·매크로**: `check_numbers.py`의 재생성 검사에서 `paper/macros.tex`, 9개 표,
  `figures/`·`paper/figures/` 4개 PNG가 **변경 0건**(바이트 동일). 매크로 107개는 모두
  `macro_claims.json`의 규칙으로 재평가해 문자열까지 일치하고, 22개 수식 주장은 세 매개변수 점에서
  `theory.py` 값과 일치한다. 산문에 손으로 박은 수치는 0건(단일 숫자 "Tier 3" 외 없음).

---

## 4. 명제별 독립 재유도·수치 대조 (연구 코드 미사용)

방법: `theory.py`를 import하지 않고 모형 정의에서 직접 구현하거나(선형계획, 완전탐색, 이분법,
고정밀 mpmath), scipy 최적화(SLSQP 다중 시작)와 Monte Carlo로 교차 확인했다.

| 명제·주장 | 독립 재유도 결과 | 수치 대조(기준값) |
|---|---|---|
| P1 정적 프런티어 | LP(HiGHS) 최적해·분할 배낭·쌍대 완전탐색 8개 꼭짓점: `U*(12)=60.0`, $x=(1,0.5,0)$ | 일괄 $16.6667$, 비 3.60, 꼭짓점 최대비 14.4 at $(H,U)=(2,40)$, $\bar\kappa=0.72$, 그림자 가격 2.00 |
| P1 일괄 정책 지배·비 최대 꼭짓점 | 무작위 2000개 매개변수 인스턴스×19예산에서 지배 0위반, 비볼록 0위반, 엄격지배 0위반; 무작위 500개×49예산 비-꼭짓점 초과 0위반 | 명제 (iii)·(iv) 옳음 |
| P2 임대 | $x(L),r(L)$ 정확 열거 오차 <1e-14; 정수 완전탐색; 목적함수 2차 FOC | $y^\star=0.660$, $L^\star_{\rm cont}=2.8621$, $L^\star_{\rm int}=3$, $C(3)=1.5648$, $C(0)=2.000$, $C(1)=1.680$, 승인율 0.128 |
| P2 임계값 | 무작위 3000개 삼중항에서 임계·내부해 조건 위반 0건; FOC 잔차 −1.1e-10 | $\lambda_a^{\rm any}=0.0026316$, $\lambda_a^{\rm per-use}=0.0157895$; 내부 임대 존재 상한 $\lambda_a<0.028947$ |
| P3 연쇄 번식 | 포아송 박막화 Monte Carlo 평균 1.54765 vs 이론 1.548; 임계식 대입; 게이트 배치 완전탐색 2000건 0위반 | $R=1.548$, $g_c=0.634921$, $s_c=0.418605$, $q_{\rm ext}=0.38739296…$, 발병 0.61260704…, $R=0.918\Rightarrow E[T]=12.1951$ |
| P4 KKT 배분 | SLSQP 다중 시작 최적화와 3상태 열거를 독립 구현해 60개 무작위 인스턴스 비교 0위반; 모든 활성 계층의 한계 피해 감소가 $\mu$와 6자리 일치 | $\mu=0.101732$, $\lambda=(11.0318,6.8255,2.1427)$, 잔여 46.2066, 균등 46.4480, 게이트 없음 50; $A=5$: $\lambda_3=0$, 잔여 48.4520 vs 균등 48.7314; 활성화 임계 $A=11.1769$ |
| P4 세 상태·상한 | $A=5,10,20,40$에서 SLSQP 해가 닫힌 해와 일치(48.4520 / 47.4800 / 46.2066 / 44.7533), $A=100$에서 전부 상한 도달 확인 | 명제 및 증명 옳음 |

**반례 탐색 결과**: P1–P4 어느 명제에서도 반례를 찾지 못했다. 다만 P2 본문 해설 문장 하나는
자기 임계값과 모순된다(M2, 아래 5절).

---

## 5. 결함 목록

심각도 기준: **치명** = 핵심 결과·재현성 무효화, **중대** = 공개 전 반드시 고쳐야 하는 개인정보 노출·
사실 오류, **경미** = 표현·표기·게이트 보강·위생.

### 중대 (2)

**M1. `src/check_numbers.py`에 소유자 개인정보가 정규식 패턴으로 평문 하드코딩되어 있고, 이 파일이 공개 ZIP에 들어 있다.**
- 위치: `src/check_numbers.py:236–246`의 `PRIVACY_PATTERNS` 목록. 특히
  - `:239` "personal email local part" — 이메일 로컬파트로 쓰이는 문자열이 그대로 패턴에 박혀 있음,
  - `:241` "owner phone digits" — 휴대전화 번호의 뒷자리 숫자 두 묶음,
  - `:242`·`:243` "owner real name (Korean)"·"owner given name with honorific" — 한국어 성명 세 글자
    사이에 `\s*`를 넣은 형태와 존칭 형태,
  - `:244` "owner name (romanised)" — 로마자 성명,
  - `:245` "owner birth date" — 생년월일 8자리(연-월-일, 구분자 선택).
- 이 파일은 `agent_least_privilege_package.zip`의
  `2026-12-agent-least-privilege-pareto/src/check_numbers.py` 엔트리로 그대로 배포된다(92개 엔트리 중 하나).
  사람이 소스를 읽으면 정규식 이스케이프를 벗겨 이름·생년월일·전화 뒷자리·이메일 로컬파트를 그대로
  복원할 수 있다. `AGENTS.md` 규칙 6("실명·개인 이메일·전화번호… ZIP 엔트리 0건")과 사용자의
  개인정보 비공개 원칙에 정면으로 어긋난다.
- **G4가 왜 못 잡았나**: G4 스캐너(`check_privacy`, `:358–380`)의 정규식은 `\s*`·`[\s-]?` 같은
  메타문자가 **포함된** 원문 텍스트가 아니라 메타문자가 해석된 실제 문자열을 찾는다. 패턴 목록은
  이스케이프된 정규식 리터럴이라 자기 자신에 매칭되지 않아 G4가 "0건"을 보고한다(재실행 확인).
  독립 스캔에서도 실제 개인정보 패턴으로는 0건이었고, 이 패턴 리터럴만 바이트 검사에서 식별됐다.
- **원인·범위**: 동일한 패턴 목록이 플랫폼 생성기 `platform/new_study.py:183–189`와
  `platform/audit_repo.py:54–60`에도 있다. 즉 Study 19만의 문제가 아니라 스켈레톤을 복사한
  패키지 전반에 퍼져 있는 플랫폼 유래 결함이다(브리프 제약상 검증자는 플랫폼 파일을 수정하지 않았다).
- **수정 제안**: 소유자 고유 패턴을 공개 저장소 밖(비공개 설정·환경변수 등)에서 읽도록 분리하거나,
  비식별 일반 패턴(전화번호 형식·이메일 형식 등)만 남긴다. 그 뒤 `python3 src/build_package.py`로
  ZIP을 재빌드하고 `check_numbers.py`(G4 포함)와 ZIP 바이트 검사를 다시 돌린다. 플랫폼 템플릿도
  함께 고쳐야 새 스터디에 재발하지 않는다.

**M2. `paper/main.tex:300–304` "The baseline sits between them"이 자기 수치와 모순된다.**
- 위치: `paper/main.tex:300–304`(4.1절 "Reading the numbers" 끝부분). 인용: *"below the first value no
  lease pays for its approvals, and above the second even a fresh approval at every use beats leaving
  the permission on. **The baseline sits between them**, which is exactly where a finite lease is the
  right instrument."*
- 사실: 기준 매개변수에서 $\lambda_a^{\rm any}=0.00263$, $\lambda_a^{\rm per-use}=0.01579$이고
  기준 $\lambda_a=0.020$은 **두 임계값 사이가 아니라 둘 다보다 위**다($0.020>0.01579$). 실제로 기준값에서
  $C(1)=1.680<C(0)=2.000$이라 이미 사용마다 승인이 정적보다 낫고, 그보다 $L^\star=3$의 $C(3)=1.5648$이
  더 낫다. 논문 자신의 표 4($C(1)=1.680$)와 매크로(`\LppJitThrPerUse=0.01579`, `\LppLamA=0.020`)가
  이를 반증한다.
- 올바른 관계: 내부 최적 임대($0<y^\star<1$)가 존재하는 구간은
  $\lambda_a^{\rm any}<\lambda_a<\lambda_a^{\rm any}+\dfrac{2c_fp^2}{h(1-\alpha)q}=0.0026316+\dfrac{2}{76}=0.028947$이다.
  기준 $0.020$은 이 **내부해 구간**(0.00263, 0.02895) 안에 있고, 동시에 per-use 임계값 0.01579보다
  위다. 따라서 문장을 예컨대 *"At the baseline $\lambda_a=0.020$ lies above the per-use threshold, so
  even per-use approval beats static ($C(1)=1.680<2.000$), yet it is still inside the interior window
  ($\lambda_a<0.02895$), where the finite lease $L^\star=3$ improves further ($C(3)=1.5648$)"*로
  고쳐야 한다. 국문 요약(`manuscript_kr.md`)과 README에는 이 잘못된 문장이 없어 수정 범위는
  영문 원고 한 문장(필요하면 내부해 상한 매크로 추가)이다.

### 경미 (5)

**m1. `README.md:116` "tamper checks in the unit tests" — 그런 단위 테스트가 없다.**
`tests/test_lpp.py`의 출처 관련 테스트는 `:322–324`의 `test_part_provenance_current_and_complete`뿐이며
깨끗한 상태(`provenance_problems() == []`)만 확인한다. part JSON의 `meas`를 9.99로 바꿔 본 독립
변조 테스트에서 `experiments.py --check`(rc=1, "part p2_L3 content hash mismatch"), `--merge`
("refused"), `check_numbers.py`(FAIL)가 모두 잡아냈으므로 **게이트 자체는 정상 작동**한다. 다만
영문 README의 이 문구는 사실과 다르며(국문 `README.ko.md` 표에는 이 문구가 없음), 문구를 고치거나
변조 테스트를 단위 테스트에 실제로 추가해야 한다.

**m2. 표 1(`tab_params.tex:12`) 행 라벨 "Harvest budget" → "Harm budget".**
생성 원본은 `src/build_tables.py:410`의 리터럴이다. 본문·다른 표는 모두 $B$를 "harm budget"이라
부르며 "harvest"는 다른 곳에 쓰이지 않는다. 생성 스크립트에서 고치고 표·PDF를 재생성해야 한다.

**m3. `paper/main.tex:427`(명제 4(ii)) "A allocation is optimal" → "An allocation is optimal".**
관사 오타. 수식·내용에는 영향 없음.

**m4. 정적 사전 게이트 G2(`check_manuscript_vs_index`, `src/check_numbers.py:281–317`)가 일부 상태값 변조를 놓친다.**
- 숫자 검사(`:313–314`)가 `num not in flat`으로 **JSON 전체의 단순 부분문자열** 포함 여부를 본다.
  변조 테스트: `manuscript_kr.md`의 "테스트 34개 통과"를 "테스트 35개 통과"로 바꾸자 G2가 **0건**을
  보고하고 exit 0(PASS)했다. 이유는 "35"가 인덱스 JSON 안의 다른 수(예: `0.4352`)에 부분문자열로
  들어 있기 때문이다.
- SHA 검사(`:307–311`)가 `tok[:8]`(앞 8자)만 인덱스와 대조한다. 변조 테스트: 상태 줄의 64자 SHA
  마지막 한 글자를 바꾸자 G2가 **0건**으로 통과했다. 전체 토큰 일치 검사가 필요하다.
- 같은 변조 테스트에서 `results/lpp_results.json`의 평균만 9.99로 바꾸자 `check_numbers.py`가
  `make_figures.py:77`의 `yerr` 음수 오류로 **트레이스백을 내고 종료**했다(rc=1이라 조용히 통과하지는
  않지만 깔끔한 FAIL 보고가 아님). `regenerate()`의 예외를 잡아 FAIL 사유로 보고하도록 보강을 권한다.
- 이 게이트는 플랫폼 스켈레톤에서도 유래한다. 현재 문서의 상태값 자체는 본 검증에서 손으로 전부
  대조해 일치를 확인했으므로(6절) 현 출판물의 정확성 문제는 아니다.

**m5. 표 5(`tab_p2_sweep.tex`)의 중간 영역 행 해석 주의.**
표 캡션은 "at lease length $L=3$"이라고 정직하게 밝히고 있으나, 본문은 "Table 5 shows both sides of
the thresholds"라고 쓴다. 그런데 `p2_lam005`($\lambda_a=0.005$, 두 임계값 사이)는 $C(3)=0.7944$로
정적 0.5000보다 **크고**, `p2_alpha050`($\alpha=0.5,\lambda_a=0.02$: any 0.005, per-use 0.030이므로
역시 사이)도 $C(3)=2.0256>2.000$이라, 표만 보면 "임계값 사이에서는 임대가 이득"이라는 인상을 주지
않는다. 실제로는 그 구간에서도 더 긴 임대가 이긴다($\lambda_a=0.005$: $L=12$에서 0.4919<0.5;
$\alpha=0.5$: $L=6$에서 1.9108<2.0). 표에 최적 임대 비용 열을 추가하거나 각주를 다는 것이 좋다.

---

## 6. 그림·표·PDF·문서 정합성

- **그림 4개**(`fig1_frontier`–`fig4_kkt`)를 직접 열어 육안 검토했다. 라벨 겹침·잘림 없음.
  fig1은 프런티어·일괄 직선·시뮬레이션 마커(열린 원/사각형)가 데이터와 맞고, fig2는 $L=3$ 별
  표시와 곡선·오차막대가 일치, fig3은 $(g,s)$ 격자 발병률과 $R=1$ 임계곡선·발병 확률 곡선이 정합,
  fig4는 KKT·균등 곡선과 $A=20$ 부하 막대가 표 7과 일치한다. 재생성 4개 파일 바이트 동일.
- **PDF**: 14쪽, 표 1–9·그림 1–4 모두 본문에서 참조되며 캡션 9개·4개 존재, "??" 없음, 텍스트 블록이
  페이지 여백을 넘는 경우 없음(좌표 검사). Tectonic 로그에 LaTeX 경고·Overfull 없음. 재컴파일한
  PDF 텍스트(38,645자)가 배포본과 완전히 동일.
- **표 9개**: 모두 JSON·`theory.py`에서 생성되며 재생성 변경 0건. 표 2의 $V_0$–$V_3$·기준 행,
  표 3·4·5·6·7의 시뮬레이션 값이 JSON 평균과 소수점 자리까지 일치. m2의 "Harvest" 라벨 외 오류 없음.
- **`manuscript_kr.md` vs `RESEARCH_INDEX.json`(S19)**: 상태 줄의 모든 수치(14쪽, 12묶음, 16,097검사,
  실패 0, 최대 잔차 1.8e-06, 49조건×30시드, 분류 9·임대 14·분기 16·배분 10, 테스트 34, 매크로 107,
  표 9, 그림 4, 수식 주장 22, 참고문헌 27=arXiv 17+DOI 10, G1–G4 0건)와 SHA-256 전체 문자열이
  인덱스 엔트리와 **일치**한다. "제3자 독립검증 미실시" 상태 줄도 저자측 공개본 시점(2026-12-20)
  기준으로는 정확하다.
- **README.md·README.ko.md**: 핵심 수치와 검증 표가 원고·JSON과 일치. m1의 영문 README 문구 하나만
  불일치.

---

## 7. 변조 탐지 테스트 결과 (격리 사본에서 인위 변조)

| 변조 | 기대 게이트 | 실제 결과 |
|---|---|---|
| part JSON `p2_L3`의 `meas.cost.mean`을 9.99로 변조 | 출처 게이트 | `--check` rc=1·`--merge` 거부·`check_numbers` FAIL — **탐지** |
| `paper/macros.tex`의 `LppUStar` 60.00→61.00 | 재생성/값 대조 | 재생성 불일치로 FAIL — **탐지** |
| `paper/main.tex`의 `eq:repro` 수식 부호 변조 | 수식 주장 | `eq:repro` snippet 불일치 FAIL — **탐지** |
| `main.tex` 산문에 123.45 삽입 | 산문 수 게이트 | `prose_number_mismatches` FAIL — **탐지** |
| `theory.py`의 $y^\star$ 분모 2→3 | pytest·verify_theory·수치 감사 | pytest 2 failed, verify_theory g5 200 fails(총 208), check_numbers FAIL — **탐지** |
| `theory.py`의 `repro` 부호 $1-s$→$1+s$ | pytest·verify_theory | pytest 4 failed, verify_theory g7 114 fails — **탐지** |
| `tests/`에 `assert x==2 or True`, `assert True` 주입 | G1 | 2건 보고 FAIL — **탐지** |
| `paper/figures/fig2_jit.png`를 fig1 파일로 교체 | G3 | 바이트 불일치 보고 FAIL — **탐지** |
| `README.md`에 절대경로 삽입 | G4 | `G4_privacy_paths` 보고 FAIL — **탐지** |
| `refs.bib` 제목 한 글자 변조 | 서지 게이트 | record stale 보고 FAIL — **탐지** |
| `manuscript_kr.md` "테스트 34개 통과"→"35개 통과" | G2 | **미탐지** (0 findings, PASS) — m4 |
| 상태 줄 SHA 마지막 한 글자 변조 | G2 | **미탐지** (앞 8자만 대조) — m4 |
| 병합 JSON 평균만 9.99로 변조 | 수치 감사 | `make_figures.py:77` 트레이스백으로 rc=1(깔끔한 FAIL 보고 아님) — m4 |

공허한 단언 점검: `tests/test_lpp.py`·`tests/test_skeleton.py` 전체를 읽었고 `assert True`,
`… or True`, 조건을 만족하지 않는 항상-참 단언은 없다(G1도 0건). 다만 `test_part_provenance_current_and_complete`는
깨끗한 상태만 확인하므로(m1) 위 표의 변조 테스트를 단위 테스트로 추가하는 것이 좋다.

---

## 8. 개인정보·패키지 위생

- **텍스트·PDF·ZIP 엔트리 독립 스캔**: 절대경로, 소유자 한국어·로마자 성명, 전화번호, 이메일,
  생년월일, 홈 경로 패턴으로 실제 데이터를 스캔한 결과 **0건**. PDF 텍스트·PNG 바이트에서도 0건.
  의도된 저자 표기 `TechforHuman (@NewtechforLife) · Independent Researcher`만 있다.
- **단, M1의 패턴 리터럴 예외**: `src/check_numbers.py:239, 241–245`의 정규식 패턴 텍스트 자체가
  소유자 식별 문자열을 복원 가능한 형태로 담고 있고 ZIP에도 들어 있다(5절 M1). 이 보고서는 같은
  이유로 해당 식별자들을 본문에 재기재하지 않고 위치와 범주만 적는다.
- **ZIP 무결성**: `2026-12-agent-least-privilege-pareto`의 공개 ZIP(`agent_least_privilege_package.zip`,
  1,213,360바이트)은 92 엔트리, 정렬됨, 단일 최상위 폴더 `2026-12-agent-least-privilege-pareto/`,
  고정 타임스탬프(2026-12-20 00:00:00), `testzip() is None`, `__pycache__`·`.pytest_cache`·LaTeX
  로그 없음, 절대경로·`..` 없음, 원본 폴더의 모든 패키지 파일과 **바이트 동일**.
- ZIP은 M1이 있는 원본 `src/check_numbers.py`를 그대로 포함하므로, M1 수정 후 반드시 재빌드해야 한다.

---

## 9. 이 검증의 한계

- 사람 피어리뷰는 없다. 모형 선택(베르누이 사용·포아송 분기·Michaelis–Menten 피로 법칙·이차 승인
  비용)의 현실 적합성은 판정하지 않았고, 매개변수가 예시값이라는 원고·README의 한계 진술은 타당하다.
- 두 CPU 환경은 같은 수학적 모형을 독립 코드 경로·난수 스트림으로 구현한 것이므로, 둘의 일치는 모델
  가정의 독립 증거가 아니며 원고도 이를 명시하고 있다.
- P3 시뮬레이션의 "발병"은 총 감염 호출 ≥ 50,000으로 판정하므로 이론 $1-q_{\rm ext}$와 완전히 같은
  양은 아니고, 임계 근처에서 번짐이 생긴다. 원고 한계 절에 이를 밝혔고, 이번 검증에서 최대 편차
  0.0109(R=1.548에서 z=−1.68), 아임계 기대 총수 편차 1.13(z=−2.00)으로 몬테카를로 오차 범위였다.
- `verify_theory.py`는 `results/theory_verification.json`에 실행 시간(`seconds`)을 기록하므로 그
  파일은 재실행 시 바이트가 달라진다. 바이트 동일성을 주장하는 파일은 `results/lpp_results.json`
  뿐이며 그 주장은 확인됐다.

---

## 10. 필수 후속 조치 (우선순위)

1. **M1**: `src/check_numbers.py:236–246`의 소유자 고유 개인정보 패턴을 일반 패턴/비공개 설정으로
   분리한다(플랫폼 템플릿 `platform/new_study.py:183–189`, `platform/audit_repo.py:54–60`도 함께).
   `build_package.py`로 ZIP 재빌드 후 G4·ZIP 바이트 검사 재실행. **이 보고서의 검증자는 파일 수정이
   금지되어 있어 수행하지 않았다.**
2. **M2**: `paper/main.tex:302` 문장을 내부해 구간($\lambda_a<0.02895$)과 per-use 임계값
   ($0.01579$)을 정확히 구분하도록 고치고 Tectonic 재컴파일·`check_numbers.py` 재실행.
3. **m1–m5**: README 문구(또는 변조 단위 테스트 추가), "Harvest"→"Harm" 라벨, "A allocation" 관사,
   G2 숫자·SHA 전수 검사 강화 및 regenerate 예외 처리, 표 5 해석 보강.
4. **감사 결과 반영(작성자/메인 에이전트 몫)**: 이 보고서가 생겼으므로 `README.md`·`README.ko.md`·
   `manuscript_kr.md`·`AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`(S19)의 "제3자 독립검증
   미실시 / not_run" 줄과 상태 표를 갱신한다. 또한 `src/build_package.py`의 `INCLUDE_TOP`에는 현재
   `independent_verification_report.md`가 없으므로, 보고서를 패키지에 포함하려면 목록에 추가하고
   ZIP을 재빌드한다. `python3 platform/audit_repo.py`로 최종 게이트를 통과한 뒤 커밋·푸시한다.
5. M1·M2를 고치면 이 연구는 공개(arXiv 프리프린트·워크숍 투고) 가능한 수준이다. 핵심 정리와
   수치·재현 장치는 건전하다.

---

## 11. 요약 (3항목)

**1. 연구주제** — AI 에이전트가 메일·파일·결제·코드 실행 도구를 함께 쥐었을 때, 권한을 위험 등급별로
나누고(계층형) 필요한 순간만 잠깐 주고(즉시 임대) 도구 호출 사슬을 따라 분리하고 승인 피로 아래에서
배분하면 안전–유용성 파레토 경계 위 어디에 서게 되며, 그 닫힌 해 임계값은 무엇인가.

**2. 연구목적** — 최소 권한 위임을 네 가지 의사결정(정적 계층형, 즉시 임대, 연쇄 전파, 승인 피로
하 KKT 배분)으로 모형화해 명제 1–4의 닫힌 해와 임계값을 유도하고, 독립 경로 수치 검증 12묶음과
두 개의 CPU 시뮬레이터(49조건×30시드)로 확인하는 것.

**3. 결론(검증 결과)** — 네 명제의 대수와 기준 수치는 모두 독립 재유도와 수치 대조에서 옳았고,
49개 조건 전수 재실행은 저장된 결과 JSON과 SHA-256까지 바이트 동일하게 재현됐으며, 34개 테스트·
16,097개 검사·107개 매크로·9개 표·4개 그림·27개 서지가 모두 정합한다(치명 0건, 종합 8.5/10).
다만 공개 전에 (1) `src/check_numbers.py`에 정규식 패턴으로 박혀 있는 소유자 개인정보를 제거하고
ZIP을 재빌드해야 하고(M1), (2) 기준값이 두 임계값 사이에 있다는 영문 원고의 한 문장을 실제 값에
맞게 고쳐야 한다(M2). 이 둘을 고치면 공개 가능하다.

---

## Round 2 — 수정본 제3자 적대적 독립 재감사 (2026-12-21)

**검증자**: 별도 독립검증 에이전트(Round 2). 1차 감사·작성·수정 과정에 전혀 관여하지 않았고 연구 코드 경로를
공유하지 않는다. **검증일**: 2026-12-21 (KST). **대상**: 1차 지적 M1·M2·m1–m5를 수정했다고 주장하는
2026-12-21 수정본(Study 19 폴더 + `platform/new_study.py`·`platform/audit_repo.py`·`tests/test_platform.py`
수정분). **방법**: 모든 재실행·변조 테스트는 `/tmp/` 아래 저장소 밖 임시 격리 사본(스터디 폴더 +
읽기 전용 `knowledge/RESEARCH_INDEX.json`, `.thlab_private_patterns.txt` **없음**)에서만 수행하고 매번
삭제했다. 원본 연구 파일·플랫폼 코드·논문·수치·`docs/`는 읽기만 했으며, 쓰기는 이 `## Round 2` 섹션
추가뿐이다. (이 보고서에는 개인정보 원문을 재기재하지 않고 범주·건수만 적는다.)

### R2-1. 종합 판정

| 항목 | 결과 |
|---|---|
| 종합 점수 | **9.5 / 10** (1차 8.5/10 → 중대 2건·경미 5건 해소, 신규 경미 1건) |
| 치명 | **0건** |
| 중대 | **0건** (M1·M2 해소) |
| 경미 | **해소 5건** (m1–m5) · **신규 1건** (n1: 표 5 캡션 임계값 기준 명시 부족, R2-5) |
| 미해소 | **0건** |
| 재실행 SHA-256 | **일치** — `423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a` (격리 사본 2회 `--force --workers 4 --merge`, 원본과 바이트 동일, part 49개 바이트 동일) |
| 비공개 패턴 파일 | **공개물 0건** — Study 19 텍스트·PDF·ZIP, 플랫폼 3파일 어디에도 소유자 고유 리터럴 0; ZIP 94항목에 비공개 파일 없음; `.gitignore`·`build_package.py` 제외 확인 |
| 신규 결함 | 치명 0 / 중대 0 / 경미 1 (n1) |
| 공개 가능 여부 | **공개 가능** — 치명·중대·미해소 0. 공개 전 필수 운영 조치: 이 Round 2 섹션이 추가됐으므로 `python3 src/build_package.py`로 ZIP 재빌드(현 ZIP은 1차 보고서 버전을 담고 있어 폴더와 한 파일 차이). 권장: n1 캡션 문구 1줄 수정 및 상태 줄의 "재감사 미실시" 갱신·인덱스 동기화 |

한 줄 요약: **1차 중대 2건(M1·M2)과 경미 5건(m1–m5)은 모두 실제로 해소됐고, 격리 사본에서 비공개 패턴 파일 없이 전 게이트(35테스트·16,097검사·27/27서지·108매크로 0불일치·G1–G4 0건·14쪽 무경고·ZIP 94항목)가 통과했으며 49조건 재실행은 원본 SHA-256과 바이트 일치했다. G2 변조 4종·G4 주입 1종이 모두 깔끔한 FAIL로 떨어졌다. 새로 남은 것은 표 5 캡션의 임계값이 기준 α=0.05 값임을 밝히지 않은 경미 1건뿐이며 표의 수치 열 자체는 전부 정확하다.**

### R2-2. 1차 결함 해소 확인 (M1·M2·m1–m5)

| ID | 판정 | Round 2에서 직접 확인한 근거 |
|---|---|---|
| **M1** | **해소** | ① 6개 소유자 패턴(한국어 성명·존칭·로마자·전화 뒷자리 쌍·생년월일 8자리·메일 로컬파트)을 직접 구성해 Study 19 전체(텍스트+`paper/main.pdf` 추출 텍스트)와 `platform/new_study.py`, `platform/audit_repo.py`, `tests/test_platform.py`를 스캔 → **0건**. 옛 정규식 리터럴 원문 6종도 **0건**. ② 저장소 전체 스캔: 3,752개 텍스트 파일 + 80개 PDF + 7,552개 ZIP 엔트리에서 **0건**(수정된 `knowledge/` 2파일 포함). ③ ZIP 94항목 전수: 엔트리명·내용에서 **0건**, `.thlab_private_patterns.txt` 엔트리 **없음**. ④ `.gitignore:28`에 등재(`git check-ignore` 확인, `git ls-files` 미추적). ⑤ `src/build_package.py`의 `EXCLUDE_NAME`에 등재. ⑥ 로더: `THLAB_PRIVATE_PATTERNS` 환경변수 또는 스터디/저장소/상위 폴더의 로컬 파일이 있을 때만 추가 로드, 없으면 일반 형식(경로·메일 도메인·전화 형식)만으로 동작 — 비공개 파일 없는 격리 사본에서 전 게이트 PASS 확인. ⑦ 비공개 패턴을 로드한 격리 사본에서 깨끗한 사본은 G4 **0건**, 소유자 한국어 성명을 주입하면 `[G4_privacy_paths] README.md:175: owner real name (Korean)` **FAIL**(매치 원문 미출력 확인), 스터디 폴더 안에 비공개 파일을 두어도 자기매치 없음. ⑧ 플랫폼 수정분: 최소 격리 사본에서 변경 관련 테스트 5개(vacuous·manuscript_status·privacy_gate·privacy_scan_detects·skeleton_check_numbers) **5 passed**; `validate_research_index` 오류 0, `check_platform_docs` 오류 0, `scan_privacy` 0 hits. |
| **M2** | **해소** | ① 독립 재계산: $\lambda_a^{\rm any}=pc_a/[h(1-\alpha)q]=0.0026316$, $\lambda_a^{\rm per-use}=(pc_a+c_fp^2)/[h(1-\alpha)q]=0.0157895$, 내부해 상한 $\lambda_a^{\rm int}=(pc_a+2c_fp^2)/[h(1-\alpha)q]=0.0289474$; 내부해 조건 $0<\lambda_ah(1-\alpha)q-pc_a<2c_fp^2$ (기준값 1.32<2.0 성립). ② 기준 $\lambda_a=0.020$은 per-use 0.01579 **위**($C(1)=1.680<C(0)=2.000$)이고 내부해 구간 $(0.00263,0.02895)$ **안**($y^\star=0.660$, $L^\star_{\rm cont}=2.862$, 정수 $L^\star=3$, $C(3)=1.5648$). ③ `paper/main.tex:302–317`은 이 관계를 정확히 서술하며 "sits between them" 문장은 제거됨(전문 grep 0). `\LppJitThrInterior`(0.02895) 매크로가 `macros.tex:44`에 생성·사용되고 PDF 텍스트에도 3회 등장. ④ `manuscript_kr.md` 2절도 같은 관계(per-use 위, 내부 구간 $(0.00263,0.02895)$ 안, $L^\star=3$)로 일치. ⑤ 경계 서술(첫 임계값 아래는 어떤 임대도 이득 없음, 둘째 위는 per-use가 정적을 이김, 내부해 상한 위는 $y^\star=1$로 잘림)은 볼록 이차함수 도함수로 독립 확인해 **옳음**. |
| **m1** | **해소** | `tests/test_lpp.py:328–344`에 `test_part_provenance_detects_tampering` 추가(정상 part 0문제 + 내용 해시 변조·다른 조건 part 바꿔치기·코드 해시 변조 3종 탐지). 테스트 33+2=**35개, 35 passed**. README 영문·국문 문구가 실제 테스트와 일치. 같은 변조를 `--check`로 재현해 `part p2_L3 content hash mismatch` rc=1 확인. |
| **m2** | **해소** | `src/build_tables.py:416` 리터럴 "Harm budget", `paper/tables/tab_params.tex:12` "Harm budget", PDF 텍스트 "Harvest" **0회**·"Harm budget" 1회. 재생성 변경 0. |
| **m3** | **해소** | `paper/main.tex:440` "An allocation"(대문자 A 관사 0회), PDF 반영 확인. |
| **m4** | **해소** | 격리 사본 변조 재현: ① "테스트 35개→36개" G2 FAIL(`status metric '36 통과' not in RESEARCH_INDEX[S19]`), ② 다른 수 안에만 있는 숫자 "49조건→109조건" G2 FAIL(`'109 조건' not in ...` — 경계 정규식 작동), ③ 64자 SHA 마지막 글자 변조 G2 FAIL(`status SHA token ... not in ...`), ④ 병합 JSON `p2_L3` 평균 9.99 변조 시 `regeneration failed: ValueError: 'yerr' must not contain negative values` → **깔끔한 `VERDICT: FAIL`**(트레이스백 없음, rc=1). ⑤ 플랫폼 `audit_repo.py`·`new_study.py` 스텁에도 동일 논리 반영, 관련 회귀 테스트 5개 통과. |
| **m5** | **해소** | `tab_p2_sweep.tex`에 $L^\star$·$C(L^\star)$ 두 열과 캡션 추가, `main.tex:312–317` 해설 추가. 5개 행 전부 독립 재계산과 4자리까지 일치: lam002 0.6403/0.2000/--; lam005 0.7944/0.5000/**12**/0.4919; lam050 3.1056/5.0000/**1**/2.4000; alpha020 1.7184/2.0000/**4**/1.7092; alpha050 2.0256/2.0000/**6**/1.9108. 캡션의 임계값 기준 표기에 관한 신규 경미 1건은 R2-5. |

### R2-3. 격리 사본 독립 재실행 게이트 (비공개 패턴 파일 없음)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 실험 전수 재실행 2회 | `python3 src/experiments.py --force --workers 4 --merge` ×2 | 49조건×30시드 전부 재생성, 두 번 모두 **SHA-256 `423b0b9d…c692b5a`**, 원본 `results/lpp_results.json`과 **바이트 동일**, part 49개 전부 원본과 바이트 동일(diff 0) |
| 출처 검사 | `python3 src/experiments.py --check` | `provenance problems: 0`, rc=0 |
| 단위 테스트 | `python3 -m pytest -q tests` | **35 passed** (0.27 s) |
| 독립 수치 검증기 | `python3 src/verify_theory.py` | **PASS** — 12묶음, **16,097검사**, 실패 0, 최대 잔차 1.843e-06 |
| 서지(live) | `python3 src/verify_bib.py` | rc=0 — **27/27**(arXiv 17 + DOI 10), 27 cited, 오류 0 (33 s) |
| 수치 감사(live, 비공개 패턴 없음) | `python3 src/check_numbers.py` | **VERDICT: PASS (0 mismatches)** — 매크로 **108**·주장 108, 재생성 변경 0, 수식 주장 22/22, 산문 수 불일치 0, 출처 0문제, 서지 live exit 0, PDF 14쪽, **G1–G4 0건** (35 s) |
| 수치 감사(비공개 패턴 로드) | `THLAB_PRIVATE_PATTERNS` 없이 저장소 루트 파일 자동 로드 | 위와 동일 PASS, G1–G4 **0건** |
| LaTeX | `tectonic -X compile main.tex` (격리 사본) | **14쪽**, rc=0, LaTeX 경고·Overfull·Underfull·미정의 참조 **0**; 생성 PDF 텍스트 40,092자로 원본 PDF 텍스트와 **완전 동일** |
| 패키지 | `python3 src/build_package.py` (격리 사본) | **94파일**, 재빌드 ZIP SHA-256 `aecfce7e…f3f1f` = 원본 ZIP과 **바이트 동일**, `testzip() is None`, 정렬, 단일 최상위 폴더, 캐시·로그·비공개 파일 0, ZIP≠폴더 차이 0(제외: .gitkeep 3개·ZIP 자신) |
| 플랫폼 읽기 전용 점검 | `validate_research_index`·`check_platform_docs`·`scan_privacy`(비공개 패턴 로드) | 오류 0 / 오류 0 / 0 hits (텍스트 3,726·PDF 80·ZIP 엔트리 7,552) |

### R2-4. 격리 사본 변조 테스트

| 변조 | 기대 | 실제 결과 |
|---|---|---|
| `manuscript_kr.md` "테스트 35개"→"36개" | G2 FAIL | rc=1, `[G2_manuscript_vs_index] ... '36 통과' not in RESEARCH_INDEX[S19]`, VERDICT FAIL — **탐지** |
| `manuscript_kr.md` "49조건"→"109조건" (109는 인덱스 JSON의 다른 수 안에만 존재) | G2 경계 정규식 FAIL | rc=1, `... '109 조건' not in RESEARCH_INDEX[S19]`, VERDICT FAIL — **탐지** |
| 상태 줄 64자 SHA 마지막 글자 변조 | G2 FAIL | rc=1, `status SHA token '…692b5b' not in RESEARCH_INDEX[S19]`, VERDICT FAIL — **탐지** |
| 병합 JSON `p2_L3` `meas.cost.mean`=9.99 | 수치 감사 깔끔한 FAIL | rc=1, `[regenerated_mismatches] regeneration failed: ValueError: 'yerr' must not contain negative values`, VERDICT FAIL — **탐지, 트레이스백 없음** |
| part JSON `p2_L3` `meas.cost.mean`=9.99 | 출처 FAIL | `--check` rc=1 `content hash mismatch`, `check_numbers` rc=1 VERDICT FAIL — **탐지** |
| `README.md`에 소유자 한국어 성명 주입(비공개 패턴 로드) | G4 FAIL | rc=1, `[G4_privacy_paths] README.md:175: owner real name (Korean)` — **탐지**, 출력에 매치 원문 0회 |

### R2-5. 신규 결함

**n1 (경미). 표 5(`tab_p2_sweep.tex`) 캡션이 기준 매개변수($\alpha=0.05$)의 임계값 매크로를 그대로 제시하는데 표는 $\alpha$도 바꿔 스윕하므로 행별 임계값과 어긋난다.**
- 위치: `src/build_tables.py:496–500`(생성 원본) → `paper/tables/tab_p2_sweep.tex` 캡션. 인용: *"Per-use approval beats static above $\lambda_a^{\rm per-use}=\LppJitThrPerUse$ (0.01579) and any lease above $\lambda_a^{\rm any}=\LppJitThrAny$ (0.00263); between the two thresholds and up to the interior-window limit $\lambda_a^{\rm int}=\LppJitThrInterior$ (0.02895) the optimum is a longer finite lease."*
- 사실: 세 임계값은 모두 $\alpha$에 의존한다($\alpha$가 커지면 $(1-\alpha)$가 작아져 임계값이 커진다). `p2_alpha050` 행($\alpha=0.50$, $\lambda_a=0.020$)의 per-use 임계값은 $1.2/[100\cdot0.5\cdot0.8]=0.030$이므로 이 행에서는 $\lambda_a=0.020<0.030$이라 **per-use 승인이 정적을 이기지 못한다**(직접 계산 $C(1)=2.400>2.000$; 표의 static 2.0000과도 부합). 그런데 캡션은 기준값 0.01579를 제시하므로 독자가 "0.020>0.01579이니 per-use가 이긴다"고 읽으면 이 행과 모순된다. 내부해 상한 0.02895도 $\alpha=0.05$ 기준값이다(이 행의 내부해 상한은 0.055).
- 범위: 문구 한 줄의 한정 부족. 표의 수치 열($C(3)$·static·$L^\star$·$C(L^\star)$) 5행 전부는 독립 재계산과 4자리까지 일치하며, `main.tex:312–317` 본문은 행별 사실만 서술해 오류가 없다.
- 수정 제안: 캡션에 "at the baseline $\alpha=0.05$"를 붙이거나, "for any fixed $\alpha$ the thresholds are $\lambda_a^{\rm any}=\dots$, $\lambda_a^{\rm per-use}=\dots$, $\lambda_a^{\rm int}=\dots$ (baseline values shown)"처럼 일반식과 기준값을 구분해 적는다. 수정 시 `build_tables.py`를 고치고 표·PDF를 재생성한다.

**결함으로 세지 않은 관찰(운영 메모)**: ① 이 Round 2 섹션을 추가한 직후 `agent_least_privilege_package.zip` 안의 `independent_verification_report.md`는 1차 보고서 버전이므로, 작성자가 `python3 src/build_package.py`로 ZIP을 재빌드해야 폴더와 ZIP의 바이트 일치가 복원된다(재감사 시점 격리 사본 재빌드는 원본과 SHA-256 `aecfce7e…` 동일). ② `README.md`·`README.ko.md`·`manuscript_kr.md`·`AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`(S19)·`main.tex` 초록·한계·AI 활용 공시의 "수정본 재감사 미실시" 문구는 1차 수정 시점 기준으로는 정확했으나 이 Round 2로 사실이 바뀌었으므로 작성자가 갱신해야 한다(숫자 표기는 G2 게이트 때문에 `RESEARCH_INDEX.json`과 함께 맞춰야 함). ③ `check_numbers.py`·`audit_repo.py`의 G4는 `.thlab_private_patterns.txt` 파일명을 스캔에서 건너뛴다(자기매치 방지). 현재 스터디 폴더에 그런 파일이 없고 `.gitignore`·ZIP 제외가 걸려 있어 노출 경로는 없지만, 남용 방지를 위해 스터디 트리 안에 파일명이 보이면 경고로 보고하도록 보강할 수 있다(선택).

### R2-6. 최종 판정과 후속 조치

- **판정: 공개 가능(치명 0, 중대 0, 경미 미해소 0, 신규 경미 1, 종합 9.5/10).** arXiv 프리프린트·워크숍 투고 수준의 이론·수치·재현성·패키지 정합이 독립 재검증으로 확인됐다.
- 필수: `python3 src/build_package.py`로 ZIP 재빌드(이 보고서 추가분 반영).
- 권장: n1 캡션 수정 후 표·PDF 재생성(수치 영향 없음), 상태 줄·인덱스의 재감사 상태 갱신(2차 독립 재감사 완료, 9.5/10: 치명 0·중대 0·경미 1), 그 뒤 `python3 src/check_numbers.py`·`python3 platform/audit_repo.py` 재실행.

### R2-7. 요약 (3항목)

**1. 연구주제** — AI 에이전트의 최소 권한 위임(정적 계층형·즉시 임대·연쇄 전파·승인 피로 하 KKT 배분)의 안전–유용성 파레토 경계와 닫힌 해 임계값(Study 19).

**2. 연구목적** — 1차 독립검증이 적출한 중대 2건(M1 개인정보 패턴 평문 노출, M2 임계값 위치 서술 오류)과 경미 5건(m1–m5)의 수정본을 제3자 적대적 시각에서 전수 재감사하고, 격리 사본에서 전 게이트와 변조 탐지를 다시 확인하는 것.

**3. 결론(재감사 결과)** — M1·M2·m1–m5는 모두 실제로 해소됐다. 소유자 개인정보 리터럴 0건(스터디·PDF·ZIP·플랫폼·저장소 전체)과 비공개 패턴 분리·제외를 확인했고, 4.1절 임계값 서술은 독립 재계산과 일치하며, 49조건 재실행은 SHA-256까지 원본과 바이트 동일하게 재현됐다(35테스트·16,097검사·27/27서지·108매크로 0불일치·G1–G4 0건·14쪽 무경고·ZIP 94항목, G2·G4 변조 전부 탐지). 남은 것은 표 5 캡션의 임계값 기준 표기 부족 1건(경미)뿐이며 표의 수치는 전부 옳다. ZIP 재빌드 후 공개 가능하다. 종합 9.5/10.
