# 감사 응답 — Study 19 (2026-12-agent-least-privilege-pareto)

**대응 대상**: `independent_verification_report.md` (별도 독립검증 에이전트, 2026-12-21, Round 1·Round 2)
**수정일**: 2026-12-22 (Round 2 재감사와 n1 수정 반영)
**결과 요약**: 1차 독립검증 8.5/10(치명 0, 중대 2, 경미 5) → 중대 M1·M2와 경미 m1–m5를 모두 수정 →
별도 독립검증 에이전트의 2차 재감사(Round 2, 2026-12-21) **9.5/10(치명 0, 중대 0, 미해소 0, 신규 경미 1건 n1, 공개 가능)** →
n1(표 5 캡션의 세 임계값이 기준 $\alpha=0.05$ 값임을 명시) 수정 완료. 전 게이트를 재실행했다.
**n1 수정분에 대한 3차 재감사는 실시하지 않았고, 인간 동료심사와 실제 에이전트 로그·배포 실험도 하지 않았다.**

---

## 1. 결함별 수정 내역

| ID | 심각도 | 결함 | 수정 | 근거 |
|---|---|---|---|---|
| M1 | 중대 | `src/check_numbers.py`의 `PRIVACY_PATTERNS`에 소유자 식별 정규식 리터럴이 평문 하드코딩되어 공개 ZIP에 포함 | 소유자 고유 패턴을 공개 코드에서 완전히 제거하고 gitignored 로컬 파일 `.thlab_private_patterns.txt`로 분리. 공개 코드에는 일반 형식만 유지. 동일 결함이 있던 `platform/new_study.py`, `platform/audit_repo.py`와 테스트 `tests/test_platform.py`도 같은 방식으로 정리 | 아래 §2 |
| M2 | 중대 | `paper/main.tex` 4.1절 "The baseline sits between them"이 자기 수치와 모순(기준 $\lambda_a=0.020$은 두 임계값 0.00263·0.01579보다 위) | 기준값이 per-use 임계값 0.01579 위($C(1)=1.680<2.000$)이면서 내부해 구간 $(0.00263,0.02895)$ 안($L^\star=3$, $C(3)=1.5648$)임을 정확히 서술. 내부해 상한 매크로 `\LppJitThrInterior`(0.02895) 추가. `paper/main.pdf` 재컴파일, `manuscript_kr.md`에도 같은 관계 명시 | 아래 §3 |
| m1 | 경미 | `README.md`의 "tamper checks in the unit tests" 문구와 실제 테스트 불일치 | `tests/test_lpp.py`에 `test_part_provenance_detects_tampering` 추가(내용 해시 변조, 다른 조건 part 바꿔치기, 코드 해시 변조 3종 탐지). README 문구를 실제 테스트와 일치시킴. 테스트 34→35개 | 35 passed |
| m2 | 경미 | 표 1(`tab_params.tex`) "Harvest budget" 라벨 | 생성 원본 `src/build_tables.py`의 리터럴을 "Harm budget"으로 고치고 표·PDF 재생성 | `tab_params.tex:12` |
| m3 | 경미 | `paper/main.tex` 명제 4(ii) "A allocation" 관사 오타 | "An allocation"으로 정정 | `main.tex` 명제 4(ii) |
| m4 | 경미 | G2 게이트의 부분문자열 숫자 오탐·SHA 앞 8자 비교, 병합 JSON 변조 시 트레이스백 | 숫자는 콤마 제거 후 숫자 경계 정규식으로 완전 토큰 일치, SHA는 64자 전체 토큰 일치. `regenerate()`와 결과 JSON 읽기를 예외 처리해 깔끔한 `FAIL` 보고. 같은 논리를 `platform/audit_repo.py`·`platform/new_study.py` 스텁에도 반영 | 아래 §4 |
| m5 | 경미 | 표 5(`p2_sweep`, $L=3$ 고정)의 중간 구간 해석 부족 | 표 5에 정수 최적 $(L^\star,C(L^\star))$ 두 열과 캡션 설명 추가(`p2_lam005`: $L=12$, 0.4919<0.5000 / `p2_alpha050`: $L=6$, 1.9108<2.0000). `paper/main.tex`에 고정 $L=3$ 열만 보면 중간 구간을 과소평가한다는 해설 추가 | 아래 §3 |

---

## 2. M1 — 개인정보 패턴 평문 노출 제거 (연구 + 플랫폼)

- **공개 코드에 남긴 것(비식별 일반 형식)**: 절대경로 형태(workspace·Users·home 디렉터리
  경로와 Windows 사용자 경로), 메일 도메인 형태(gmail·naver 메일 주소), 한국 휴대전화 번호
  형식(010으로 시작하는 3-4-4 자리).
- **분리한 것(소유자 고유 패턴)**: 이메일 로컬파트, 휴대전화 뒷자리 숫자, 한국어 성명·존칭, 로마자 성명,
  생년월일. 이 6개는 `TH-Lab/.thlab_private_patterns.txt`(`<label><TAB><regex>` 한 줄씩)에만 있다.
  이 파일은 `TH-Lab/.gitignore`에 추가해 Git에 올라가지 않으며, `src/build_package.py`의
  `EXCLUDE_NAME`에도 넣어 ZIP에 절대 들어가지 않는다. ZIP 검사 시 이 파일 이름이 항목에 보이면
  발견 사항으로 보고한다.
- **로더 동작**: `THLAB_PRIVATE_PATTERNS` 환경변수(테스트·임시 경로용)가 있으면 그 파일만, 없으면
  저장소 루트·연구 폴더·상위 폴더의 `.thlab_private_patterns.txt`가 있을 때만 읽는다. 패키지를 다른
  곳에서 풀면 이 파일이 없으므로 일반 패턴만으로 동작한다(공개 ZIP에 비공개 설정 불필요).
- **부수 정리**: 검사 결과에 매치된 개인정보 원문(`m.group(0)`)을 로그에 다시 찍지 않도록 하고
  라벨·파일·줄만 출력한다.
- **수정 파일**:
  - `studies/2026-12-agent-least-privilege-pareto/src/check_numbers.py`
  - `platform/new_study.py` (`CHECK_NUMBERS_STUB` 스켈레톤 템플릿)
  - `platform/audit_repo.py`
  - `tests/test_platform.py` — 합성 이름(`홍길동`)과 임시 패턴 파일로 비공개 패턴 로딩·일반 패턴 검출을
    검증하도록 재작성해 공개 테스트 코드에도 소유자 리터럴이 남지 않게 했다.
- **다른 연구 점검 결과**: `TH-Lab/studies/` 아래 `check_numbers.py` 19개(Study 19 + 기존 18개)를
  모두 grep했다. 기존 18개에는 `PRIVACY_PATTERNS` 목록 자체가 없고 소유자 고유 리터럴도 **0건**이다.
  플랫폼 유래 결함은 Study 19와 플랫폼 템플릿·게이트에만 있었다.
- **검증**: 수정 후 ZIP을 재빌드해 공개 코드(텍스트·PDF 추출 텍스트·ZIP 엔트리)에서 일반 패턴 +
  비공개 패턴(로컬 파일 로드) 스캔 **0건**. ZIP 안에 `.thlab_private_patterns.txt` 없음.

---

## 3. M2·m3·m5 — 원고 서술 수정

- **M2 (`paper/main.tex` 4.1절 "Reading the numbers")**: 틀린 문장을 다음 관계로 교체했다.
  - $\lambda_a^{\rm any}=0.00263$, $\lambda_a^{\rm per-use}=0.01579$, 내부해 상한
    $\lambda_a^{\rm int}=0.02895$ (새 매크로 `\LppJitThrInterior`).
  - 기준 $\lambda_a=0.020$은 per-use 임계값 위이므로 사용마다 승인이 정적을 이긴다($C(1)=\LppJitLone=1.680$ < $\LppJitStatic=2.000$).
  - 동시에 내부해 구간 $(0.00263,0.02895)$ 안이므로 $0<y^\star<1$이고 유한 임대 $L^\star=3$이 더 낫다($C(3)=\LppJitCopt=1.5648$).
  - 내부해 상한 위에서는 $y^\star=1$(= per-use 승인)로 잘린다.
- **m5**: 표 5에 정수 최적 $L^\star$·$C(L^\star)$ 열과 캡션을 추가하고, `paper/main.tex`에
  "고정 $L=3$ 열만 읽으면 최적이 내부해인 구간을 과소평가한다"는 해설을 넣었다.
  - `p2_lam005` ($\lambda_a=0.005$): $C(3)=0.7944$ > 정적 0.5000, 그러나 $L^\star=12$에서 $C=0.4919<0.5000$.
  - `p2_alpha050` ($\alpha=0.50$): $C(3)=2.0256$ > 정적 2.0000, 그러나 $L^\star=6$에서 $C=1.9108<2.0000$.
- **m2·m3**: 표 1 라벨 "Harm budget", 명제 4(ii) "An allocation".
- **감사 상태 반영(1차 수정 시점)**: `paper/main.tex` 초록·한계·AI 활용 공시의 "제3자 독립검증 미실시" 문구를
  "별도 제3자 감사 완료(8.5/10), 결함 수정, 수정본 재감사는 미실시"로 갱신했다(숫자 표기는 수식
  `$8.5/10$`로 넣어 산문 수 게이트를 통과). `README.md`·`README.ko.md`·`manuscript_kr.md`·
  `AUDIT_CHECKLIST.md`·`knowledge/RESEARCH_INDEX.json`(S19)도 같은 상태로 갱신했다. Round 2 재감사 후에는
  아래 §7처럼 "2차 독립 재감사 완료(9.5/10, 치명 0·중대 0·경미 1건 n1 수정 완료), n1 수정분 3차
  재감사 미실시"로 다시 갱신했다.

---

## 4. m4 — G2 게이트 강화 및 깔끔한 실패 처리

`studies/2026-12-agent-least-privilege-pareto/src/check_numbers.py`,
`platform/audit_repo.py`, `platform/new_study.py` 스텁의 G2에 동일하게 반영:

1. **SHA 전체 토큰 비교**: 앞 8자 대신 64자 전체(또는 명시적 `…` 생략형의 양쪽 조각)가 인덱스 항목
   문자열에 있어야 통과.
2. **숫자 완전 토큰 일치**: 인덱스 JSON에서 콤마를 제거한 뒤 숫자 경계 정규식
   `(?<![\d.])<number>(?![\d.])`으로 검사. 다른 수(예: `0.4352`) 안의 부분문자열은 통과하지 못한다.
3. **예외의 정상 FAIL화**: `regenerate()`(표·매크로·그림 재생성)와 `results/lpp_results.json` 읽기를
   감싸 예외를 `FAIL` 사유 문자열로 보고한다. 트레이스백으로 끝나지 않는다.
4. **회귀 테스트**: `tests/test_platform.py`에 `0.4352` 안의 `35` 같은 부분문자열 거부, 64자 SHA
   마지막 글자 변조 탐지 테스트를 추가.

**격리 사본 변조 재현 결과** (원본 파일은 건드리지 않고 임시 사본에서만 수행):

| 변조 | 기대 | 실제 |
|---|---|---|
| `manuscript_kr.md`의 "테스트 35개 통과" → "36개 통과" | G2 FAIL | `status metric '36 통과' not in RESEARCH_INDEX[S19]` → FAIL |
| 상태 줄 SHA-256 마지막 글자 변경 | G2 FAIL | `status SHA token '…b' not in RESEARCH_INDEX[S19]` → FAIL |
| 병합 JSON `p2_L3`의 `meas.cost.mean`을 9.99로 변조 | 수치 감사 FAIL(트레이스백 아님) | `regeneration failed: ValueError: 'yerr' must not contain negative values` → `VERDICT: FAIL` |

---

## 5. 재검증 결과 (2026-12-21, 수정 후)

| 게이트 | 명령 | 결과 |
|---|---|---|
| 실험 전수 재실행 2회 | `python3 src/experiments.py --force --workers 4` ×2, 각각 `--merge` | 49조건 × 30시드 전부 재생성, 병합 JSON SHA-256 **`423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a`** (2회 동일, 기존 수치와 동일) |
| 출처 검사 | `python3 src/experiments.py --check` | provenance problems: **0** |
| 단위 테스트 | `python3 -m pytest -q tests` | **35 passed** (0.41 s) |
| 독립 경로 이론 검증 | `python3 src/verify_theory.py` | **PASS** — 12묶음, 16,097검사, 실패 0, 최대 잔차 1.843e-06 |
| 서지 | `python3 src/verify_bib.py` | exit 0 — 27개(arXiv 17, DOI 10), 27개 1차 기록 일치, 27개 인용 |
| 수치 감사 | `python3 src/check_numbers.py` | **VERDICT: PASS (0 mismatches)** — 매크로 108, 주장 108, 표 9, 그림 4(재생성 변경 0), 수식 주장 22/22, 산문 수 불일치 0, PDF 14쪽, G1–G4 0건, 서지 live 재실행 exit 0 |
| LaTeX | `tectonic -X compile paper/main.tex` | **14쪽**, LaTeX 경고·Overfull·미정의 참조 0 |
| 패키지 | `python3 src/build_package.py` | `agent_least_privilege_package.zip` **94개 엔트리** 재빌드, 정렬, `testzip() is None`, 폴더 파일과 바이트 동일, 보고서 2건(`independent_verification_report.md`, `audit_response.md`) 포함 |
| 개인정보 스캔 | 일반 + 비공개 패턴, 텍스트·PDF 추출 텍스트·ZIP 엔트리 | **0건**, ZIP 안에 비공개 패턴 파일 없음 |
| 저장소 감사 | `python3 platform/audit_repo.py --skip-tests` | 종료 코드 0, PASS (§6 참고) |
| 루트 pytest | `python3 -m pytest -q tests` | 배포 전에는 `test_publish_study_all_entries_up_to_date` 1건만 실패(미배포 상태에서 예상되는 결과); 2026-12-22 배포 후 전체 통과(§7) |

---

## 6. 남은 항목·한계

- **2차 독립 재감사(Round 2)**: 완료(2026-12-21, 9.5/10, 치명 0·중대 0·미해소 0, 신규 경미 1건 n1, 공개 가능).
  상세는 아래 §7.
- **n1 수정분 3차 재감사**: 미실시. Round 2 재감사는 n1 수정 전 판본을 대상으로 했으므로, n1 캡션 수정분에
  대한 추가 독립 재감사는 하지 않았다(규칙 5).
- **인간 동료심사, 실제 에이전트 로그·배포 실험**: 미실시(연구 한계로 명시).
- **배포**: 2026-12-22 사용자 승인(선택 카드 1번) 후 `platform/publish_study.py --id S19`로 `TH-Lab/docs/`에
  반영하고 커밋·푸시했다. 상세는 §7.
- **`knowledge/LESSONS_LEARNED.md`**: 이번 감사에서 나온 공통 적용 가능 교훈 2건을 추가했다.
  - L-129: 공개 검사 코드에 소유자 식별 정규식을 하드코딩하지 말 것(일반 형식만, 고유 패턴은 gitignored 로컬 파일).
  - L-130: 정적 상태 게이트는 전체 토큰 비교·숫자 경계 일치·예외 처리된 FAIL을 갖춰야 한다.

---

## 7. Round 2 독립 재감사와 n1 수정, 배포 (2026-12-22)

**2차 독립 재감사(Round 2)**: 별도 독립검증 에이전트가 2026-12-21 격리 사본(비공개 패턴 파일 없음)에서 수정본을
전수 재감사해 **9.5/10**(치명 0, 중대 0, 미해소 0, **공개 가능**)으로 판정했다. 1차 결함 M1·M2·m1–m5
전건 해소를 확인했고, 49조건 재실행 SHA-256(`423b0b9d…c692b5a`) 바이트 일치, pytest 35개 통과, 이론 검증
16,097검사 통과, 27/27 서지, 108매크로 0불일치, G1–G4 0건, 14쪽 무경고, ZIP 94항목을 확인했다. 신규 결함은
경미 1건(n1)뿐이었다.

**n1 (경미, 수정 완료)**: 표 5(`paper/tables/tab_p2_sweep.tex`) 캡션이 기준 매개변수($\alpha=0.05$)의 임계값
매크로를 그대로 제시하는데 표는 $\alpha$도 바꿔 스윕하므로 행별 임계값과 어긋났다.
- 수정: `src/build_tables.py`의 표 5 캡션에 "At the baseline $\alpha=0.05$"를 명시하고 "The thresholds depend on
  $\alpha$; each row follows its own $\alpha$." 문장을 추가했다. `build_tables.py`와 Tectonic으로 표와
  PDF(14쪽, 경고 0)를 재생성했다. 표의 수치 열은 변경되지 않았다.
- **n1 수정분에 대한 3차 재감사는 미실시**이다.

**상태 갱신**: `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`,
`knowledge/RESEARCH_INDEX.json`(S19), `paper/main.tex` 초록·한계·AI 활용 공시를 "2차 독립 재감사 완료(9.5/10,
치명 0·중대 0·경미 1건 n1 수정 완료), n1 수정분 3차 재감사·인간 동료심사·실제 에이전트 로그 미수행"으로
갱신했다.

**최종 재검증 (2026-12-22, n1 수정 후)**:

| 게이트 | 결과 |
|---|---|
| `python3 -m pytest -q tests` (Study 19) | **35 passed** |
| `python3 src/verify_theory.py` | **PASS** — 12묶음, 16,097검사, 실패 0, 최대 잔차 1.843e-06 |
| `python3 src/verify_bib.py` | exit 0 — 27/27(arXiv 17·DOI 10), 27개 인용 |
| `python3 src/check_numbers.py` | **VERDICT: PASS (0 mismatches)** — 매크로 108, 주장 108, 재생성 변경 0, 수식 주장 22/22, PDF 14쪽, G1–G4 0건, 서지 live exit 0 |
| Tectonic | `paper/main.pdf` **14쪽**, 경고·Overfull·Underfull·미정의 참조 0 |
| `python3 src/build_package.py` | ZIP 재빌드(94파일), `testzip() is None`, 폴더와 바이트 동일, 비공개 패턴 파일 미포함 |
| `docs/validate_site.py --strict` / `platform/audit_repo.py` | 0오류·0경고 / PASS(루트 pytest 포함, 개인정보 스캔 0건) |

**배포 (2026-12-22)**: `platform/publish_study.py --id S19`로 `TH-Lab/docs/`에 19번째 연구를 반영했다(상세 HTML
영·한, `index.html`, `sitemap.xml`, PDF, ZIP, 그림 4종). `NewtechforLife/TH-Lab-Pickle` `main`에 커밋·푸시했고,
라이브 페이지 HTTP 200과 생 `$` 0건을 확인했다.
