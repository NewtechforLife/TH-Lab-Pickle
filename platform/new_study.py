#!/usr/bin/env python3
"""Create a new, self-contained study skeleton in TH-Lab.

Usage:
    python3 platform/new_study.py --slug my-new-study --title "Short title" \
        --question "The research question in one sentence?"

The folder is studies/<YYYY-MM>-<slug>/ and contains the standard skeleton:
    README.md, README.ko.md, AUDIT_CHECKLIST.md, src/check_numbers.py,
    src/verify_theory.py (comparative-statics / boundary helpers + semantic-pin P2 hooks),
    src/code_hash.py (AST-normalized code hash for code_sha256), src/empirical_checks.py
    (study-local copy of the shared empirical helpers G5-G10), src/figure_checks.py
    (study-local copy of the matplotlib layout pre-gates), tests/
    (tests/test_semantic_pins.py: default semantic pins P1-P3 with negative controls)
"""

from __future__ import annotations

import argparse
import datetime as _dt
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _readme_en(month: str, slug: str, title: str, question: str, today: str) -> str:
    return f"""English | [한국어](README.ko.md)

# {month} — {title}

**Research question (one sentence)**: {question}

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/{month}-{slug}/`
- Status: skeleton created {today}; fill it before release (see `AUDIT_CHECKLIST.md`)

## What is inside

| Path | Role |
|---|---|
| `src/check_numbers.py` | number audit (stub — implement JSON → LaTeX → PDF checks before release); ships the P1 derived-macro and P3 document-token hooks |
| `src/code_hash.py` | AST-normalized code hash (docstrings/comments ignored) for `code_sha256` provenance |
| `src/empirical_checks.py` | shared empirical pre-gate helpers (2026-12-25, extended 2026-12-26): falsy-zero AST scan (G5, Study 30 M1 type), English causal lint with prefix-scoped negation (G6, L-222), `manuscript_kr.md` decimal pool check (G7), bound-p `p =<` typesetting check (G8), README direction-word sign binding (G9), `RESEARCH_INDEX.json` artifact SHA-256 sync (G10) |
| `src/figure_checks.py` | matplotlib figure layout pre-gates (2026-12-26): legend vs bar overlap, bar label wider than its bar, label clipped at the figure edge — call `figure_layout_findings(fig)` before `savefig` |
| `tests/test_semantic_pins.py` | default semantic pins: derived-only macro recompute (P1), direction/inequality finite-difference pin with negative control (P2), required document tokens (P3) |
| `tests/test_empirical_checks.py` | positive/negative controls for the G5-G7 helpers (ships with the skeleton) |
| `tests/` | pytest tests (start with `tests/test_skeleton.py`; keep `tests/test_semantic_pins.py`) |
| `results/` | regenerable results (merged JSON + one part file per condition) |
| `latex/` (or `paper/`) | manuscript source, generated macros/tables, compiled PDF |
| `manuscript_kr.md` | Korean summary of the manuscript |
| `AUDIT_CHECKLIST.md` | release checklist; tick every box or record a written waiver |
| `README.ko.md` | Korean mirror of this file |

## Validation status (as of {today})

| Item | Status | Evidence |
|---|---|---|
| Core experiment / analysis | not run (skeleton) | — |
| Unit tests | not run (skeleton) | `python3 -m pytest -q tests` |
| Number audit | not run (stub) | `python3 src/check_numbers.py --json` |
| Independent adversarial verification | not run | third-party isolated-copy audit |
| LLM agents / hardware / field data (if relevant) | not run (out of scope so far) | — |

The rule behind the table: never put what was run and what was only designed in the same
sentence. Separate **measured** / **not run (design only)** / **estimate**.

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/check_numbers.py --json   # implement first; must print PASS (0 mismatches)
```

## Known limitations

- TODO: list the limitations that bound the claims.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.
"""


def _readme_ko(month: str, slug: str, title: str, question: str, today: str) -> str:
    q = question if question else "TODO: 연구 질문을 한 문장으로 적으십시오."
    return f"""[English](README.md) | 한국어

# {month} — {title}

**연구 질문(한 문장)**: {q}

- 저자: TechforHuman (@NewtechforLife) · Independent Researcher
- 연구 폴더: `studies/{month}-{slug}/`
- 상태: {today}에 표준 골격만 생성함. 배포 전에 채우십시오(`AUDIT_CHECKLIST.md` 참조).

## 폴더 구성

| 경로 | 역할 |
|---|---|
| `src/check_numbers.py` | 수치 감사(스텁 — 배포 전에 JSON → LaTeX → PDF 검사를 구현); P1 파생 매크로·P3 문서 토큰 점검 훅 포함 |
| `src/code_hash.py` | AST 정규화 코드 해시(주석·docstring 제외) — `code_sha256` 출처 기록용 |
| `src/empirical_checks.py` | 공용 실증 사전 게이트 헬퍼(2026-12-25, 2026-12-26 확장): falsy-zero AST 점검(G5, Study 30 M1 유형), 동사구 끝 이전 부정 예외를 쓰는 영어 인과 린트(G6, L-222), `manuscript_kr.md` 소수 pool 검사(G7), `p =<` 조판 오류 검사(G8), README 방향어–부호 결속(G9), `RESEARCH_INDEX.json` 산출물 SHA-256 대조·동기화(G10) |
| `src/figure_checks.py` | matplotlib 그림 배치 사전 게이트(2026-12-26): 범례–막대 겹침, 막대 폭을 넘는 값 라벨, 그림 가장자리에서 잘리는 라벨 — `savefig` 전에 `figure_layout_findings(fig)` 호출 |
| `tests/test_semantic_pins.py` | 기본 의미 pin: 파생 전용 매크로 독립 재계산(P1), 방향 어구·부등호 유한차분 대조와 음성 대조(P2), 문서 필수 토큰(P3) |
| `tests/test_empirical_checks.py` | G5–G7 헬퍼의 양/음성 대조(스켈레톤 기본 포함) |
| `tests/` | pytest 테스트(`tests/test_skeleton.py`에서 시작, `tests/test_semantic_pins.py` 유지) |
| `results/` | 재생성 가능한 결과(병합 JSON + 조건별 part 파일) |
| `latex/`(또는 `paper/`) | 원고 원본, 생성 매크로·표, 컴파일된 PDF |
| `manuscript_kr.md` | 원고의 국문 요약 |
| `AUDIT_CHECKLIST.md` | 배포 체크리스트(모든 항목을 체크하거나 서면으로 면제 사유 기록) |
| `README.ko.md` | 이 파일의 국문판 |

## 검증 상태 ({today} 기준)

| 항목 | 상태 | 근거 |
|---|---|---|
| 핵심 실험·분석 | 미실행(골격만) | — |
| 단위 테스트 | 미실행(골격만) | `python3 -m pytest -q tests` |
| 수치 감사 | 미실행(스텁) | `python3 src/check_numbers.py --json` |
| 제3자 적대적 독립 검증 | 미실행 | 격리 사본 독립 감사 |
| LLM 에이전트·하드웨어·현장 데이터(해당 시) | 미실행(현재 범위 밖) | — |

표의 원칙: 실행한 것과 설계만 한 것을 같은 문장에 섞지 않으며 **실측 / 미실행 / 추정**을
구분합니다.

## 재현 (이 폴더에서)

```bash
python3 -m pytest -q tests
python3 src/check_numbers.py --json   # 먼저 구현해야 하며, PASS (0 mismatches)를 출력해야 함
```

## 알려진 한계

- TODO: 주장의 범위를 제한하는 한계를 적으십시오.

## AI 활용 공시

이 연구는 저자의 지시 아래 AI 에이전트의 보조로 수행되었습니다(모형 정식화, 구현, 실험,
분석, 그림, 표, 원고 초안, 수치 검증). 저자는 결과와 한계를 검토하고 내용에 전적으로
책임을 집니다.
"""


CHECK_NUMBERS_STUB = r'''#!/usr/bin/env python3
"""Number audit stub + static pre-audit gates for a new TH-Lab study.

Replace this stub with the study's real audit (see knowledge/METHODS_AND_TOOLS.md §3):
  1. regeneration of macros and tables from the results JSON,
  2. claim resolution for every macro,
  3. compiled-PDF text extraction check,
  4. control-word + digit typo scan.

Until replaced it also runs the four static pre-audit gates added 2026-12-20 (the same
checks as platform/audit_repo.py, kept self-contained here because a study folder must
not import another study or the platform):
  G1. tests/*.py has no vacuous assertions (assert True, `... or True`, AST scan);
  G2. the manuscript_kr.md top status metrics and SHA-256 tokens exist in
      knowledge/RESEARCH_INDEX.json for this study folder;
  G3. figures/*.png are named in make_figures.py and match latex/figures copies byte-wise;
  G4. study documents contain no owner name, personal data or absolute local paths.

It must exit 0 and print a JSON verdict "PASS (0 mismatches)" only when every check passes.
Until then this stub exits 1 on purpose so it cannot be mistaken for a passing audit.

Semantic-pin hooks included by default (2026-12-24, from the Study 26-27 audits):
  P1. check_derived_macros — every derived-only macro (no condition field behind it)
      recomputed independently by plain arithmetic from raw records, not by calling the
      producing derived() again;
  P3. check_required_document_tokens — the required headline numeric tokens must be
      present in README.md / manuscript_kr.md (boundary-matched, no token inside another
      number). Fill REQUIRED_DOC_TOKENS and wire both hooks into main() before release.
  Both hooks are exercised with negative controls in the default tests/test_semantic_pins.py.

Empirical pre-gate hooks included by default (2026-12-25, from the Study 28-30 audits):
  G5. check_falsy_zero — AST scan of src/*.py for truthiness tests on numeric data values
      that drop a legitimate 0 (Study 30 M1: `if not r.get("value"): continue`);
  G6. check_causal_language_en — English causal-verb lint whose negation exemption is
      prefix-scoped to the matched verb phrase (LESSONS L-222);
  G7. check_korean_decimals — every decimal in manuscript_kr.md must be in the results pool;
  G8. check_bound_p_formatting — no `p =<` typesetting (bound p after '=');
  G9. check_readme_direction_binding — README.md / README.ko.md direction words bound
      to the sign of their number;
  G10. check_index_hash_sync — PDF / ZIP / analysis_results.json SHA-256 recorded in
      knowledge/RESEARCH_INDEX.json equal the actual files (fix with --sync-index-hashes).
  The helpers live in the study-local src/empirical_checks.py and are exercised with
  positive/negative controls in the default tests/test_empirical_checks.py.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
REPO = STUDY.parent.parent

# Study-local copy of platform/empirical_checks.py, shipped with the skeleton (2026-12-25).
_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
import empirical_checks as ec  # noqa: E402

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log"}

STATUS_METRIC_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(?:개\s*)?(검사|조건|시드|통과|매크로|게이트|묶음|그룹|참고문헌|테스트|주장|parts|회)"
)
HEX_TOKEN_RE = re.compile(r"\b[0-9a-f]{6,64}\b")

# Absolute paths are written with a character class so this file does not match itself.
# Public, non-identifying formats only (path shapes, mail domains, phone formats).
# Owner-specific literals belong in the gitignored .thlab_private_patterns.txt file
# (<label><TAB><regex>), read only when it exists locally — never commit them (L-129).
GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"


def load_private_patterns(*search_dirs) -> list[tuple[str, re.Pattern]]:
    """Load <label><TAB><regex> lines from the local, gitignored pattern file, if present."""
    env = os.environ.get("THLAB_PRIVATE_PATTERNS")
    candidates = [Path(env)] if env else [Path(d) / PRIVATE_PATTERNS_FILE for d in search_dirs]
    out: list[tuple[str, re.Pattern]] = []
    seen: set[tuple[str, str]] = set()
    for path in candidates:
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t", 1)
            if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                raise ValueError(f"{path}:{lineno}: expected <label><TAB><regex>")
            label, rx = parts[0].strip(), parts[1].strip()
            try:
                compiled = re.compile(rx)
            except re.error as exc:
                raise ValueError(f"{path}:{lineno}: invalid regex ({exc})") from exc
            if (label, rx) not in seen:
                seen.add((label, rx))
                out.append((label, compiled))
    return out


def privacy_patterns() -> list[tuple[str, re.Pattern]]:
    return list(GENERAL_PRIVACY_PATTERNS) + load_private_patterns(STUDY, REPO, REPO.parent)


def _truthy(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and bool(node.value)


def check_vacuous_tests() -> list[str]:
    """G1: AST scan of tests/*.py for assertions that can never fail."""
    hits: list[str] = []
    tdir = STUDY / "tests"
    if not tdir.is_dir():
        return hits
    for path in sorted(list(tdir.rglob("test_*.py")) + list(tdir.rglob("*_test.py"))):
        if any(p in SKIP_DIRS for p in path.parts):
            continue
        rel = path.relative_to(STUDY).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except SyntaxError as exc:
            hits.append(f"{rel}:{exc.lineno}: syntax error ({exc.msg})")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                t = node.test
                if _truthy(t):
                    hits.append(f"{rel}:{node.lineno}: vacuous assertion assert <truthy constant>")
                elif isinstance(t, ast.BoolOp) and isinstance(t.op, ast.Or) and any(_truthy(v) for v in t.values):
                    hits.append(f"{rel}:{node.lineno}: vacuous assertion `... or <truthy constant>`")
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in ("assertTrue", "assert_") and node.args and _truthy(node.args[0]):
                    hits.append(f"{rel}:{node.lineno}: vacuous assertion {node.func.attr}(<truthy constant>)")
    return hits


def check_manuscript_vs_index() -> list[str]:
    """G2: manuscript_kr.md top status numbers and SHA-256 tokens must exist in RESEARCH_INDEX.json."""
    errors: list[str] = []
    mpath = STUDY / "manuscript_kr.md"
    ipath = REPO / "knowledge" / "RESEARCH_INDEX.json"
    if not mpath.is_file():
        return errors
    if not ipath.is_file():
        return ["knowledge/RESEARCH_INDEX.json not found — cannot cross-check the manuscript status"]
    data = json.loads(ipath.read_text(encoding="utf-8"))
    rel_folder = STUDY.relative_to(REPO).as_posix().rstrip("/") if STUDY.is_relative_to(REPO) else STUDY.name
    entry = None
    for st in data.get("studies", []):
        f = str(st.get("folder", "")).rstrip("/")
        if f == rel_folder or f.startswith(rel_folder + "/") or rel_folder.startswith(f + "/"):
            entry = st
            break
    if entry is None:
        errors.append(f"RESEARCH_INDEX.json has no entry for folder {rel_folder} (add it before release)")
        return errors
    top_lines: list[str] = []
    for line in mpath.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            break
        top_lines.append(line)
    top = "\n".join(top_lines)
    flat = json.dumps(entry, ensure_ascii=False).lower()
    sid = entry.get("id", "?")
    flat_nc = flat.replace(",", "")
    for tok in HEX_TOKEN_RE.findall(top):
        if any(ch.isdigit() for ch in tok) and tok.lower() not in flat:
            errors.append(f"manuscript_kr.md: status SHA token '{tok}' not in RESEARCH_INDEX[{sid}]")
    for m in re.finditer(r"([0-9a-f]{4,})…([0-9a-f]{4,})", top):
        if m.group(1).lower() not in flat or m.group(2).lower() not in flat:
            errors.append(f"manuscript_kr.md: status SHA ellipsis '{m.group(0)}' not in RESEARCH_INDEX[{sid}]")
    for num, unit in STATUS_METRIC_RE.findall(top):
        n = num.replace(",", "")
        if re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d.])", flat_nc) is None:
            errors.append(f"manuscript_kr.md: status metric '{num} {unit}' not in RESEARCH_INDEX[{sid}]")
    return errors


def check_figures() -> list[str]:
    """G3: figures/*.png must be named in make_figures.py and match latex/figures copies."""
    errors: list[str] = []
    fig_dir = STUDY / "figures"
    if not fig_dir.is_dir():
        return errors
    pngs = sorted(fig_dir.glob("*.png"))
    if not pngs:
        return errors
    names_fig = {p.name for p in pngs}
    for p in pngs:
        if p.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append(f"figures/{p.name}: not a PNG file")
    mf = STUDY / "src" / "make_figures.py"
    if not mf.is_file():
        mf = STUDY / "make_figures.py"
    if not mf.is_file():
        errors.append("figures/*.png exist but make_figures.py is missing (not regenerable)")
    else:
        mf_text = mf.read_text(encoding="utf-8")
        for p in pngs:
            if p.name not in mf_text and p.stem not in mf_text:
                errors.append(f"figures/{p.name}: not named in make_figures.py (stale or manual figure)")
        for name in sorted(set(re.findall(r"[A-Za-z0-9_\-]+\.png", mf_text))):
            if name not in names_fig:
                errors.append(f"make_figures.py writes '{name}' but figures/{name} is missing")
    lat = STUDY / "latex" / "figures"
    if lat.is_dir():
        lat_pngs = sorted(lat.glob("*.png"))
        if lat_pngs:
            names_lat = {p.name for p in lat_pngs}
            for name in sorted(names_fig - names_lat):
                errors.append(f"figures/{name} has no copy in latex/figures/{name}")
            for name in sorted(names_lat - names_fig):
                errors.append(f"latex/figures/{name} has no source in figures/{name}")
            for name in sorted(names_fig & names_lat):
                a = hashlib.sha256((fig_dir / name).read_bytes()).hexdigest()
                b = hashlib.sha256((lat / name).read_bytes()).hexdigest()
                if a != b:
                    errors.append(f"figures/{name} differs byte-wise from latex/figures/{name}")
    return errors


def check_privacy() -> list[str]:
    """G4: no owner name, personal data or absolute local paths in study documents."""
    hits: list[str] = []
    patterns = privacy_patterns()
    for dp, dns, fns in os.walk(STUDY):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in sorted(fns):
            if fn == PRIVATE_PATTERNS_FILE:
                continue
            path = Path(dp) / fn
            if path.suffix.lower() in SKIP_SUFFIX:
                continue
            try:
                data = path.read_bytes()
                if b"\x00" in data[:4096]:
                    continue
                text = data.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            rel = path.relative_to(STUDY).as_posix()
            for name, rx in patterns:
                m = rx.search(text)
                if m:
                    line_no = text.count("\n", 0, m.start()) + 1
                    hits.append(f"{rel}:{line_no}: {name}")
    return hits


def check_derived_macros(emitted, recomputed, tol=1e-9):
    """P1: derived-only macros (no condition field behind them) — independent recompute.

    emitted: {macro name: emitted string}; recomputed: {macro name: number} computed
    from the stored records/constants by an INDEPENDENT code path (plain arithmetic,
    never by calling the producing derived() again — a pin that calls the code under
    test is self-referential; LESSONS L-181). Returns a list of error strings.
    """
    errors = []
    for name, want in recomputed.items():
        got = emitted.get(name)
        if got is None:
            errors.append(f"{name}: emitted macro missing")
            continue
        try:
            diff = abs(float(str(got).replace(",", "")) - float(want))
        except ValueError:
            errors.append(f"{name}: non-numeric emitted value {got!r}")
            continue
        if diff > tol * max(1.0, abs(float(want))):
            errors.append(f"{name}: emitted {got} != independent recomputation {want}")
    return errors


# P3: headline numeric tokens that MUST appear in each summary document. Fill in after the
# first audit round, e.g. {"README.md": ["0.1684", "1.2737"], "manuscript_kr.md": ["0.1684"]}.
REQUIRED_DOC_TOKENS: dict[str, list[str]] = {}


def check_required_document_tokens(texts, required=None):
    """P3: required headline numeric tokens in README.md / manuscript_kr.md.

    texts: {document name: text}; required: {document name: [token, ...]} (defaults to
    REQUIRED_DOC_TOKENS). A token cannot hide inside another number (digit/dot boundary
    look-arounds). Documents absent from `texts` are skipped. Returns error strings.
    """
    required = REQUIRED_DOC_TOKENS if required is None else required
    errors = []
    for name in ("README.md", "manuscript_kr.md"):
        text = texts.get(name)
        if text is None:
            continue
        for tok in required.get(name, []):
            if re.search(r"(?<![\d.])" + re.escape(tok) + r"(?![\d.])", text) is None:
                errors.append(f"{name}: required token {tok} missing from the document")
    return errors


def check_falsy_zero() -> list[str]:
    """G5: src/*.py must not drop a legitimate 0 with a falsy test (Study 30 M1 type)."""
    hits: list[str] = []
    src_dir = STUDY / "src"
    if not src_dir.is_dir():
        return hits
    for path in sorted(src_dir.glob("*.py")):
        if path.name == "empirical_checks.py":
            continue
        rel = path.relative_to(STUDY).as_posix()
        try:
            hits.extend(ec.find_falsy_zero_risks(path.read_text(encoding="utf-8"), rel))
        except SyntaxError as exc:
            hits.append(f"{rel}:{exc.lineno}: syntax error ({exc.msg})")
    return hits


def check_causal_language_en() -> list[str]:
    """G6: English prose claims no causation (negation prefix-scoped to the match, L-222)."""
    hits: list[str] = []
    for rel in ("paper/main.tex", "latex/main.tex"):
        p = STUDY / rel
        if p.is_file():
            prose = ec.latex_prose_for_lint(p.read_text(encoding="utf-8"))
            for phrase, clause in ec.causal_lint_en(prose):
                hits.append(f"{rel}: causal verb '{phrase}' in: {clause[:120]}")
    readme = STUDY / "README.md"
    if readme.is_file():
        for phrase, clause in ec.causal_lint_en(readme.read_text(encoding="utf-8")):
            hits.append(f"README.md: causal verb '{phrase}' in: {clause[:120]}")
    return hits


def check_korean_decimals() -> list[str]:
    """G7: every decimal token in manuscript_kr.md must come from the stored results pool."""
    kr = STUDY / "manuscript_kr.md"
    results_dir = STUDY / "results"
    if not kr.is_file() or not results_dir.is_dir():
        return []
    pool: set[str] = set()
    for jp in sorted(results_dir.glob("*.json")):
        try:
            pool |= ec.build_decimal_pool(json.loads(jp.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    if not pool:
        return []
    return ec.check_manuscript_kr_decimals(kr.read_text(encoding="utf-8"), pool=pool,
                                           name="manuscript_kr.md")


def _study_tex_texts() -> dict[str, str]:
    texts: dict[str, str] = {}
    for rel in ("paper/main.tex", "latex/main.tex"):
        p = STUDY / rel
        if p.is_file():
            texts[rel] = p.read_text(encoding="utf-8")
    for d in ("paper/tables", "latex/tables"):
        tdir = STUDY / d
        if tdir.is_dir():
            for p in sorted(tdir.glob("*.tex")):
                texts[f"{d}/{p.name}"] = p.read_text(encoding="utf-8")
    return texts


def check_bound_p_formatting() -> list[str]:
    """G8: no `p =<` typesetting in main.tex / tables/*.tex (bound p after '=' renders '=<')."""
    hits: list[str] = []
    for rel, text in _study_tex_texts().items():
        hits.extend(ec.check_bound_p_tex(text, rel))
    return hits


def check_readme_direction_binding() -> list[str]:
    """G9: README.md / README.ko.md direction words agree with the sign of their number."""
    docs = {}
    for name in ("README.md", "README.ko.md"):
        p = STUDY / name
        if p.is_file():
            docs[name] = p.read_text(encoding="utf-8")
    return ec.check_readme_direction_docs(docs)


def check_index_hash_sync() -> list[str]:
    """G10: PDF / ZIP / analysis_results.json SHA-256 in RESEARCH_INDEX.json equal the files.

    Dry run only; fix a stale single-valued record with
    `python3 src/check_numbers.py --sync-index-hashes` (see ec.sync_index_hashes).
    A study not yet registered in RESEARCH_INDEX.json reports nothing here.
    """
    idx = REPO / "knowledge" / "RESEARCH_INDEX.json"
    if not idx.is_file():
        return []
    res = ec.sync_index_hashes(STUDY, idx, apply=False)
    if res.get("entry_id") is None:
        return []
    return ec.check_index_hashes(STUDY, idx)


def sync_index_hashes_main() -> int:
    """`--sync-index-hashes`: rewrite stale label-bound artifact hashes in RESEARCH_INDEX.json."""
    idx = REPO / "knowledge" / "RESEARCH_INDEX.json"
    report = ec.sync_index_hashes(STUDY, idx, apply=True)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


def static_pregate() -> dict:
    return {
        "G1_vacuous_tests": check_vacuous_tests(),
        "G2_manuscript_vs_index": check_manuscript_vs_index(),
        "G3_figures": check_figures(),
        "G4_privacy_paths": check_privacy(),
        "G5_falsy_zero": check_falsy_zero(),
        "G6_causal_lint_en": check_causal_language_en(),
        "G7_kr_decimal_pool": check_korean_decimals(),
        "G8_bound_p_tex": check_bound_p_formatting(),
        "G9_readme_direction": check_readme_direction_binding(),
        "G10_index_hash_sync": check_index_hash_sync(),
    }


def main() -> int:
    if "--sync-index-hashes" in sys.argv[1:]:
        return sync_index_hashes_main()
    gates = static_pregate()
    total = sum(len(v) for v in gates.values())
    print(json.dumps({
        "verdict": "NOT IMPLEMENTED",
        "static_pregate": gates,
        "static_pregate_findings": total,
        "detail": "Replace src/check_numbers.py with this study's real number audit before release; "
                  "the static pre-audit gates G1-G10 must report 0 findings.",
    }, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

VERIFY_THEORY_STUB = r'''#!/usr/bin/env python3
"""Reusable helpers for comparative-statics and boundary checks (verify_theory.py).

Copy into this study's verify_theory.py and adapt. Two release-blocking rules came
from Study 20 (M1, M2) and apply to every proposition:

  1. Comparative statics: EVERY parameter that appears in a proposition must have a
     finite-difference sign check.  An omitted parameter is a FAIL (a wrong sign on
     beta was missed because g5 never varied beta).  Use `check_param_signs`.
  2. Interior optimum: sample BOTH sides of a boundary condition (e.g. h >= v AND
     h < v).  Sampling only h > v*kappa missed an increasing branch.  Use `both_sides`.

This stub prints NOT IMPLEMENTED and exits 1 until replaced by the real checks.

Semantic pin (P2, default 2026-12-24, from the Study 26-27 audits): print every
comparative-statics sentence as a direction map and check it against finite differences
with `check_direction_phrase`; prove the pin is not vacuous with
`negative_control_directions` (flip one direction -> must fail); pin every printed
direction phrase or inequality literal with `pin_literal_with_negative_control`.
"""

from __future__ import annotations

import json
import sys


def central_diff(f, x, i, rel=1e-6):
    """Central finite-difference partial of f w.r.t. x[i]."""
    step = rel * max(1.0, abs(x[i]))
    xp = list(x)
    xp[i] += step
    xm = list(x)
    xm[i] -= step
    return (f(xp) - f(xm)) / (2.0 * step)


def sign(v, tol=1e-8):
    return 1 if v > tol else (-1 if v < -tol else 0)


def check_param_signs(f, x0, names, expected, rel=1e-6):
    """Rule 1: finite-difference sign for EVERY proposition parameter.

    names: every parameter symbol appearing in the proposition (list, in x0 order).
    expected: {name: +1 | -1 | 0}.  A missing name is a FAIL, never silently skipped.
    """
    missing = [n for n in names if n not in expected]
    if missing:
        raise AssertionError(f"comparative-statics check missing parameters: {missing}")
    for i, name in enumerate(names):
        d = central_diff(f, x0, i, rel=rel)
        got = sign(d)
        if got != expected[name]:
            raise AssertionError(
                f"d f / d {name} = {d:+.6g} (sign {got:+d}), expected {expected[name]:+d}"
            )


def both_sides(boundary_side, eps=1e-3):
    """Rule 2: cross-sample an interior-optimum boundary on both sides.

    boundary_side(delta) builds a parameter vector at signed distance delta from the
    boundary.  Example (h >= v): boundary_side = lambda d: [v + d, ...] -> h = v +/- eps.
    Returns [(+eps, point_plus), (-eps, point_minus)] so the test covers both regimes.
    """
    return [(+eps, boundary_side(+eps)), (-eps, boundary_side(-eps))]


def check_direction_phrase(f, x0, names, parsed, rel=1e-6):
    """Semantic pin P2: compare a printed direction phrase with finite differences.

    parsed is the map read off the prose, e.g. "f rises in a and falls in b" ->
    {"a": +1, "b": -1}. EVERY parameter of the sentence must appear in `names`/`parsed`
    (an omitted parameter is a FAIL), and each sign must equal the central
    finite-difference sign of f at x0. Returns the finite-difference map.
    """
    missing = [n for n in names if n not in parsed]
    extra = [n for n in parsed if n not in names]
    if missing or extra:
        raise AssertionError(f"direction phrase parameter mismatch: missing={missing} extra={extra}")
    fd = {name: sign(central_diff(f, x0, i, rel=rel)) for i, name in enumerate(names)}
    bad = {n: (parsed[n], fd[n]) for n in names if parsed[n] != fd[n]}
    if bad:
        raise AssertionError(f"direction phrase disagrees with finite differences (prose, fd): {bad}")
    return fd


def negative_control_directions(f, x0, names, parsed, rel=1e-6):
    """Semantic pin P2 negative control: flipping ONE direction must FAIL the check.

    A pin that still passes after the flip is vacuous (every semantic pin ships with a
    mutation negative control). Returns True when the flipped map is rejected.
    """
    if not names:
        raise AssertionError("direction phrase negative control needs at least one parameter")
    mutated = dict(parsed)
    mutated[names[0]] = -mutated[names[0]]
    try:
        check_direction_phrase(f, x0, names, mutated, rel=rel)
    except AssertionError:
        return True
    raise AssertionError("direction phrase negative control passed — the pin is vacuous")


def pin_literal_with_negative_control(text, phrase, old, new):
    """Semantic pin P2 for a prose direction phrase or a printed inequality literal.

    `phrase` must occur exactly once in the whitespace-normalized text, and swapping
    `old` -> `new` (e.g. 'rises' -> 'falls', '<' -> '>') must remove it. Use this on
    main.tex / README to pin full-sentence direction phrases and inequalities.
    """
    norm = " ".join(str(text).split())
    if norm.count(phrase) != 1:
        raise AssertionError(f"pinned phrase must occur exactly once: {phrase!r} (found {norm.count(phrase)})")
    mutated_phrase = phrase.replace(old, new)
    if mutated_phrase == phrase:
        raise AssertionError(f"negative control did not change the phrase: {phrase!r}")
    mutated = norm.replace(phrase, mutated_phrase)
    if mutated.count(phrase) != 0 or mutated.count(mutated_phrase) != 1:
        raise AssertionError(f"negative control did not swap the pinned phrase: {phrase!r}")
    return True


def main() -> int:
    print(json.dumps({
        "verdict": "NOT IMPLEMENTED",
        "detail": "Implement verify_theory.py using check_param_signs (every proposition "
                  "parameter) and both_sides (interior-optimum boundary) before release.",
    }, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

TEST_SKELETON = '''"""Skeleton test: replace or extend with tests of the study's claims."""

from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent


def test_skeleton_files_exist() -> None:
    for name in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md", "src/check_numbers.py",
                 "src/code_hash.py", "src/empirical_checks.py", "src/figure_checks.py"):
        assert (STUDY / name).is_file(), name


def test_validation_status_and_limitations_sections() -> None:
    en = (STUDY / "README.md").read_text(encoding="utf-8")
    ko = (STUDY / "README.ko.md").read_text(encoding="utf-8")
    assert "Validation status" in en and "Known limitations" in en
    assert "검증 상태" in ko and "알려진 한계" in ko
'''

CODE_HASH_HELPER = r'''#!/usr/bin/env python3
"""AST-normalized Python code hash for provenance (code_sha256).

Study-local copy of platform/normalized_hash.py (a study folder stays self-contained
and never imports platform/). Use it for `code_sha256` in src/experiments.py so that
a docstring or comment edit does not change the code hash and force a --force re-run
of every condition:

    from code_hash import code_hashes_normalized, bundle_sha256

    CODE_FILES = ("theory.py", "env.py", "experiments.py")

    def code_hashes():
        return code_hashes_normalized(HERE, CODE_FILES)

    def code_sha256():
        return bundle_sha256(code_hashes())

ast.parse drops comments; module / class / function docstrings are removed; the
remaining tree is rendered by ast.unparse. Any semantic (AST) change still changes
the hash. Non-Python files are hashed as raw bytes.
"""

from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path
from typing import Iterable, Mapping

_DOC_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def _is_docstring_node(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def strip_docstrings(tree: ast.AST) -> ast.AST:
    """Remove every module / class / function docstring statement from an AST in place."""
    for node in ast.walk(tree):
        if isinstance(node, _DOC_OWNERS) and node.body:
            first = node.body[0]
            if _is_docstring_node(first):
                rest = node.body[1:]
                node.body = rest if rest else [ast.Pass()]
    return tree


def normalized_source(source: str, filename: str = "<string>") -> str:
    """Canonical text of `source` without docstrings or comments (via ast.unparse)."""
    tree = ast.parse(source, filename=filename)
    return ast.unparse(strip_docstrings(tree))


def normalized_code_sha256(source: str, filename: str = "<string>") -> str:
    """SHA-256 of the docstring-free, comment-free AST rendering of Python source."""
    return hashlib.sha256(normalized_source(source, filename).encode("utf-8")).hexdigest()


def normalized_file_sha256(path: str | Path) -> str:
    """Normalized hash for a .py file; raw-bytes SHA-256 for any other file type."""
    p = Path(path)
    if p.suffix.lower() == ".py":
        return normalized_code_sha256(p.read_text(encoding="utf-8"), str(p))
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code_hashes_normalized(base_dir: str | Path, files: Iterable[str]) -> dict[str, str]:
    """{file name: normalized hash} for the listed code files under `base_dir`."""
    base = Path(base_dir)
    return {name: normalized_file_sha256(base / name) for name in files}


def bundle_sha256(hashes: Mapping[str, str]) -> str:
    """Combined code hash, the same combination rule as a study's code_sha256()."""
    blob = json.dumps(dict(hashes), sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def main(argv: list[str] | None = None) -> int:
    files = sys.argv[1:] if argv is None else argv
    if not files:
        print("usage: code_hash.py FILE [FILE ...]", file=sys.stderr)
        return 2
    hashes = {Path(f).name: normalized_file_sha256(f) for f in files}
    print(json.dumps({"code_files": hashes, "code_sha256": bundle_sha256(hashes)},
                     ensure_ascii=False, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

CODE_HASH_TEST = r'''"""Tests for the AST-normalized code hash (src/code_hash.py)."""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import code_hash  # noqa: E402

BASE = (
    '"""module docstring"""\n'
    'X = 1  # comment\n'
    '\n'
    'def f(a):\n'
    '    """function docstring"""\n'
    '    return a + X\n'
    '\n'
    'class C:\n'
    '    """class docstring"""\n'
    '\n'
    '    def g(self):\n'
    '        """only a docstring"""\n'
)


def test_docstring_and_comment_edits_keep_the_hash() -> None:
    edited = (BASE.replace("module docstring", "other module docstring")
                  .replace("# comment", "# another comment")
                  .replace("function docstring", "changed docstring")
                  .replace("class docstring", "other class docstring"))
    assert edited != BASE
    assert code_hash.normalized_code_sha256(edited) == code_hash.normalized_code_sha256(BASE)


def test_semantic_edit_changes_the_hash() -> None:
    for edited in (BASE.replace("a + X", "a + 2 * X"),
                   BASE.replace("X = 1", "X = 2"),
                   BASE.replace("def f(a)", "def f(a=2)"),
                   BASE + "\nEXTRA = 1\n"):
        assert code_hash.normalized_code_sha256(edited) != code_hash.normalized_code_sha256(BASE)


def test_bundle_hash_is_order_independent() -> None:
    a = {"theory.py": "11" * 32, "experiments.py": "22" * 32}
    b = dict(reversed(list(a.items())))
    assert code_hash.bundle_sha256(a) == code_hash.bundle_sha256(b)


def test_file_hash_ignores_docstring_and_comment_noise(tmp_path: Path) -> None:
    p = tmp_path / "m.py"
    p.write_text('"""doc"""\nVALUE = 3  # note\n', encoding="utf-8")
    h1 = code_hash.normalized_file_sha256(p)
    p.write_text('"""other doc"""\n\nVALUE = 3  # other\n', encoding="utf-8")
    assert code_hash.normalized_file_sha256(p) == h1
'''

TEST_SEMANTIC_PINS = r'''"""Default semantic pins (skeleton created 2026-12-24; keep and adapt).

Three checks repeated in the Study 26-27 independent audits; each is a MUTATION PIN:
  P1  derived-only macros (no condition field behind them) recomputed independently
      from raw records by plain arithmetic (never by calling derived() again);
  P2  prose direction phrases and inequalities compared with central finite
      differences, with a wrong-direction negative control;
  P3  required headline numeric tokens present in README.md / manuscript_kr.md,
      with a substitution negative control.
The examples run on tiny synthetic inputs so the skeleton passes from day one:
replace the TODO values with this study's own records, pins and documents.
"""

from __future__ import annotations

import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import check_numbers as cn  # noqa: E402
import verify_theory as vt  # noqa: E402

SKELETON_MONTH = "__MONTH__"


def test_p1_derived_only_macro_recomputed_independently() -> None:
    # TODO: replace with this study's derived-only macro (no condition field behind it)
    raw = {"a": 2.0, "b": 3.0}
    emitted = {"DemoGain": "%.4f" % 7.0}
    independent = {"DemoGain": 2.0 * raw["a"] + raw["b"]}  # plain arithmetic, not derived()
    assert cn.check_derived_macros(emitted, independent) == []
    mutated = dict(emitted)
    mutated["DemoGain"] = "%.4f" % 7.5
    assert cn.check_derived_macros(mutated, independent) != []


def test_p2_direction_phrase_matches_finite_differences() -> None:
    # TODO: replace with this study's printed direction sentence and closed form
    f = lambda x: x[0] * x[1] ** 2  # rises in a and in b
    x0 = [2.0, 3.0]
    names = ["a", "b"]
    assert vt.check_direction_phrase(f, x0, names, {"a": 1, "b": 1}) == {"a": 1, "b": 1}
    # negative control: a flipped direction must fail
    assert vt.negative_control_directions(f, x0, names, {"a": 1, "b": 1}) is True


def test_p2_prose_and_inequality_literals_are_pinned() -> None:
    # TODO: pin the full sentence / inequality literal in main.tex (exactly once)
    text = "the gain rises in p and the bound is $x < y$"
    assert vt.pin_literal_with_negative_control(text, "the gain rises in p", "rises", "falls")
    assert vt.pin_literal_with_negative_control(text, "$x < y$", "<", ">")


def test_p3_required_document_tokens_present() -> None:
    # TODO: replace SKELETON_MONTH with this study's headline numeric tokens for both
    # README.md and manuscript_kr.md (e.g. the values corrected in the last audit round)
    required = {"README.md": [SKELETON_MONTH], "manuscript_kr.md": []}
    docs = {name: (STUDY / name).read_text(encoding="utf-8")
            for name in ("README.md", "manuscript_kr.md") if (STUDY / name).is_file()}
    assert cn.check_required_document_tokens(docs, required) == []
    mutated = dict(docs)
    mutated["README.md"] = docs["README.md"].replace(SKELETON_MONTH, "1999-99")
    assert cn.check_required_document_tokens(mutated, required) != []
    # a token cannot hide inside another number: 7.25% is not matched by 17.25%
    assert cn.check_required_document_tokens({"manuscript_kr.md": "감소율 17.25%"},
                                             {"manuscript_kr.md": ["7.25%"]}) != []
    assert cn.check_required_document_tokens({"manuscript_kr.md": "감소율 7.25%"},
                                             {"manuscript_kr.md": ["7.25%"]}) == []
'''


TEST_EMPIRICAL_CHECKS = r'''"""Default empirical pre-gate tests (skeleton, 2026-12-25; G8-G10 added 2026-12-26).

G5  falsy-zero AST gate (Study 30 M1): a legitimate 0 must not be dropped by `if not v`;
G6  English causal lint (L-222): the negation exemption is prefix-scoped to the verb phrase;
G7  manuscript_kr.md decimal pool: every decimal comes from the stored results;
G8  bound-p typesetting: `p =<` is forbidden in LaTeX source;
G9  README direction words bound to the sign of the number they describe;
G10 RESEARCH_INDEX.json artifact SHA-256 sync (stale comparison / guarded rewrite).
Each helper is pinned with a positive and a negative control on tiny synthetic inputs.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import empirical_checks as ec  # noqa: E402


def test_g5_falsy_zero_positive_and_negative_controls() -> None:
    # positive control: the Study 30 M1 pre-fix shape (zero-valued record dropped)
    m1 = 'for r in rows:\n    if not iso or not r.get("value"):\n        continue\n'
    hits = ec.find_falsy_zero_risks(m1, "m1.py")
    assert hits and "dict-get" in hits[0]
    assert ec.find_falsy_zero_risks('v = rec.get("value") or None\n')
    assert ec.find_falsy_zero_risks('if r.get("value"):\n    use(r["value"])\n')
    # negative controls: safe shapes must stay silent
    assert ec.find_falsy_zero_risks(
        'for r in rows:\n    if not iso or r.get("value") is None:\n        continue\n') == []
    assert ec.find_falsy_zero_risks('if not names:\n    return []\n') == []
    assert ec.find_falsy_zero_risks('if count == 0:\n    continue\n') == []
    assert ec.find_falsy_zero_risks('label = value or ""\n') == []
    assert ec.find_falsy_zero_risks('return v / total if total else float("nan")\n') == []


def test_g6_causal_lint_prefix_scoped_negation() -> None:
    # L-222 positive control: a "cannot" attached to another predicate must not exempt "raise"
    l222 = (
        "Fewer births today raise dependency with a lag of decades that a cross-section "
        "cannot capture."
    )
    assert ec.causal_lint_en(l222)
    assert ec.causal_lint_en("Higher old-age dependency raises current health spending by 1.88 pp.")
    # negative controls: negation before the verb, association wording, comparative adjective
    assert ec.causal_lint_en("The estimates do not raise dependency in this specification.") == []
    assert ec.causal_lint_en("Higher debt is associated with lower health spending.") == []
    # negation in a later clause must not exempt the causal verb
    assert ec.causal_lint_en("Interest raises spending, but the pattern is not causal.")
    # a later "cannot" in the same clause still does not exempt (prefix scope)
    assert ec.causal_lint_en("The estimates raise spending, which the authors cannot explain.")


def test_g7_korean_decimal_pool() -> None:
    results = {"estimate": 0.1234, "ci": [-0.5678, 0.9], "share": 0.25}
    pool = ec.build_decimal_pool(results)
    ok = "추정값 0.1234 [-0.5678, 0.9000], 비율 12.34%, 25.00%."
    assert ec.check_manuscript_kr_decimals(ok, pool=pool) == []
    bad = ec.check_manuscript_kr_decimals("추정값 0.1234, 다른 값 0.9999.", pool=pool)
    assert bad and "0.9999" in bad[0]
    # a token cannot hide inside a larger number: 7.25 is not satisfied by 17.25
    assert ec.check_manuscript_kr_decimals("감소율 17.25%", pool={"7.25"}) != []
    assert ec.check_manuscript_kr_decimals("감소율 7.25%", pool={"7.25"}) == []


def test_g8_bound_p_tex_positive_and_negative_controls() -> None:
    # positive controls: bound p printed after '=' renders '=<'
    hits = ec.check_bound_p_tex("value $p =< 0.001$ and $p = < 0.05$\n", "paper/main.tex")
    assert len(hits) == 2 and "paper/main.tex:1:" in hits[0]
    # negative controls: proper forms, macro names ending in p, tex comments
    assert ec.check_bound_p_tex("value $p \\le 0.001$ and $p < 0.05$\n") == []
    assert ec.check_bound_p_tex("\\SfpVal = 0.1 and \\Sfp = 0.2\n") == []
    assert ec.check_bound_p_tex("% p =< comment only\n", "paper/main.tex") == []
    assert ec.check_bound_p_tex("% p =< extracted text\n", "main.txt") != []


def test_g9_readme_direction_positive_and_negative_controls() -> None:
    ok_en = ("Investment is positively associated with a 0.25 pp gain; trade is "
             "negatively associated with -0.10 pp.")
    assert ec.check_readme_direction(ok_en, "README.md") == []
    assert ec.check_readme_direction("The effect is positively associated with a -0.25 change.",
                                     "README.md")
    assert ec.check_readme_direction("The effect is positively associated with growth.", "README.md")
    assert ec.check_readme_direction("A negative growth association (+0.10) is reported.",
                                     "README.md")
    assert ec.check_readme_direction("작은 음의 성장 연관(-0.003)을 보입니다.", "README.ko.md") == []
    assert ec.check_readme_direction("작은 음의 성장 연관(+0.003)을 보입니다.", "README.ko.md")
    assert ec.check_readme_direction_docs({"README.md": ok_en,
                                           "README.ko.md": "양의 연관 0.12"}) == []


def test_g10_sync_index_hashes_detects_and_fixes_stale_hash(tmp_path: Path) -> None:
    (tmp_path / "knowledge").mkdir()
    study = tmp_path / "studies" / "2027-01-demo"
    (study / "paper").mkdir(parents=True)
    (study / "results").mkdir()
    (study / "paper" / "main.pdf").write_bytes(b"%PDF-1.4 demo")
    (study / "demo_package.zip").write_bytes(b"PK\x03\x04 demo")
    (study / "results" / "analysis_results.json").write_text('{"a": 1}', encoding="utf-8")

    def sha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    pdf = sha(study / "paper" / "main.pdf")
    an = sha(study / "results" / "analysis_results.json")
    entry = {
        "id": "S99", "folder": "studies/2027-01-demo/",
        "pdf": "studies/2027-01-demo/paper/main.pdf",
        "package": "studies/2027-01-demo/demo_package.zip",
        "validation": {"measured": [
            f"results/analysis_results.json SHA-256 {an}",
            f"PDF SHA-256 {pdf}; ZIP SHA-256 {'0' * 64} (1 entries)",
            f"분석 재실행 동일(SHA-256 {an})",
        ]},
    }
    index = tmp_path / "knowledge" / "RESEARCH_INDEX.json"
    index.write_text(json.dumps({"studies": [entry]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    report = ec.sync_index_hashes(study, index, apply=False)
    assert report["entry_id"] == "S99"
    assert report["artifacts"]["pdf"]["status"] == "match"
    assert report["artifacts"]["analysis"]["status"] == "match"
    assert report["artifacts"]["zip"]["status"] == "stale"
    assert report["written"] is False and len(report["changes"]) == 1
    assert ec.check_index_hashes(study, index)  # stale finding
    before = index.read_text(encoding="utf-8")
    fixed = ec.sync_index_hashes(study, index, apply=True)
    assert fixed["ok"] and fixed["written"] is True
    assert ec.check_index_hashes(study, index) == []
    after = index.read_text(encoding="utf-8")
    assert after == before.replace("0" * 64, fixed["artifacts"]["zip"]["sha256"])
    # negative control: two distinct recorded hashes are a conflict, never rewritten
    index.write_text(before.replace("0" * 64, "1" * 64), encoding="utf-8")
    entry["validation"]["measured"].append(f"ZIP SHA-256 {fixed['artifacts']['zip']['sha256']}")
    index.write_text(json.dumps({"studies": [entry]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    conflict = ec.sync_index_hashes(study, index, apply=True)
    assert conflict["artifacts"]["zip"]["status"] == "conflict"
    assert conflict["written"] is False and conflict["errors"]
'''

AUDIT_CHECKLIST = """# AUDIT_CHECKLIST.md — release checklist for this study

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

## Before starting
- [ ] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [ ] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap or extends a limitation
- [ ] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation table, reproduce, limitations

## Execution
- [ ] Bibliography checked against publisher pages / arXiv API (all authors, title, year, DOI/arXiv)
- [ ] Back up every `@misc` arXiv entry with the arXiv API record; no `@misc` with a partial author list
- [ ] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for byte
- [ ] `code_sha256` uses the AST-normalized hash in `src/code_hash.py` (docstring/comment edits must not change it; semantic edits must) so only a real code change forces `--force`
- [ ] Unit tests for every theoretical identity, update rule, index definition and boundary case (`python3 -m pytest -q tests`)
- [ ] Benchmark values evaluated at both ends to catch index-direction mistakes
- [ ] Prose definitions match the implementation (metrics, exception cell lists, counts)
- [ ] Comparative statics: EVERY parameter appearing in a proposition has a finite-difference sign check (`check_param_signs` in `src/verify_theory.py`; an omitted parameter is a FAIL)
- [ ] Interior optimum: sample BOTH sides of the boundary condition (e.g. `h >= v` AND `h < v`, `both_sides` in `src/verify_theory.py`) — never only the baseline side
- [ ] Semantic pins (default `tests/test_semantic_pins.py`, 2026-12-24): derived-only macros independently recomputed (`check_derived_macros`), direction phrases/inequalities matched to finite differences and pinned as literals (`check_direction_phrase`, `negative_control_directions`, `pin_literal_with_negative_control`), required document tokens present (`check_required_document_tokens`, `REQUIRED_DOC_TOKENS`) — each with a mutation negative control
- [ ] Empirical pre-gates (default `src/empirical_checks.py`, 2026-12-25; G8-G10 added 2026-12-26): G5 falsy-zero AST scan of `src/*.py` (`find_falsy_zero_risks`, Study 30 M1 type), G6 English causal lint with prefix-scoped negation (`causal_lint_en`, L-222), G7 `manuscript_kr.md` decimal pool (`check_manuscript_kr_decimals`), G8 no `p =<` typesetting (`check_bound_p_tex`), G9 README.md / README.ko.md direction words bound to the sign of their number (`check_readme_direction`), G10 PDF / ZIP / analysis_results.json SHA-256 recorded in `RESEARCH_INDEX.json` equal the files (`sync_index_hashes`; dry run in the gate, `--sync-index-hashes` to fix a stale single-valued record) — positive/negative controls in `tests/test_empirical_checks.py`

## Number audit and build
- [ ] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (regeneration, claims, PDF text, macro-digit typos)
- [ ] `python3 src/check_numbers.py --json` static pre-gates G1–G10 report 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`latex/figures`, privacy and absolute paths, falsy-zero AST scan, English causal lint, Korean decimal pool, bound-p `p =<` typesetting, README direction words, index artifact SHA-256 sync)
- [ ] Figures: `make_figures.py` calls `figure_checks.figure_layout_findings(fig)` before `savefig` → 0 findings (legend not over a bar, no bar label wider than its bar, no label clipped at the figure edge)
- [ ] `tectonic -X compile latex/main.tex` with zero Overfull boxes and no undefined references
- [ ] No generated log/aux files committed; engine named correctly (Tectonic)
- [ ] Numbers on the public site spot-checked in `docs/validate_site.py`

## Independent verification
- [ ] Third-party agent re-runs the package in an isolated copy (tests, audit, compile, saved-seed replay)
- [ ] Adversarial review of maths, code, bibliography, index definitions, prose vs code
- [ ] Every fatal/major/minor defect fixed and recorded in `knowledge/LESSONS_LEARNED.md`
- [ ] Deterministic replay diff recorded (e.g. max abs difference 0.0, merged JSON hash)

## Privacy and package hygiene
- [ ] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries
- [ ] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [ ] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`
- [ ] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts committed

## Publishing and write-back (the loop)
- [ ] Site: card, paper page (Scholar meta, bilingual parity), assets, sitemap; `python3 docs/validate_site.py --strict` 0 errors / 0 warnings
- [ ] `knowledge/LESSONS_LEARNED.md` gains at least one new lesson (next `L-` id)
- [ ] `knowledge/RESEARCH_INDEX.json` updated (entry, key numbers, limitations, validation, open gaps, artefacts, updated)
- [ ] `python3 platform/audit_repo.py` → PASS
- [ ] Commit with prefix `study(<slug>): ...` and push `main`
"""


def create_study(root: Path, slug: str, title: str, question: str = "",
                 month: str | None = None, force: bool = False) -> Path:
    """Create studies/<month>-<slug>/ with the standard skeleton and return its path."""
    root = Path(root).resolve()
    if not SLUG_RE.match(slug):
        raise ValueError(f"invalid slug {slug!r}: use lowercase letters, digits and hyphens")
    if month is None:
        month = _dt.date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        raise ValueError(f"invalid month {month!r}: expected YYYY-MM")
    studies = root / "studies"
    dest = studies / f"{month}-{slug}"
    if dest.exists() and any(dest.iterdir()) and not force:
        raise FileExistsError(f"{dest} already exists and is not empty (use --force to overwrite)")
    today = _dt.date.today().isoformat()
    (dest / "src").mkdir(parents=True, exist_ok=True)
    (dest / "tests").mkdir(parents=True, exist_ok=True)
    (dest / "results").mkdir(parents=True, exist_ok=True)
    (dest / "figures").mkdir(parents=True, exist_ok=True)
    (dest / "latex").mkdir(parents=True, exist_ok=True)
    q = question.strip() or "TODO: write the research question in one sentence."
    (dest / "README.md").write_text(_readme_en(month, slug, title, q, today), encoding="utf-8")
    (dest / "README.ko.md").write_text(_readme_ko(month, slug, title, question.strip(), today), encoding="utf-8")
    (dest / "AUDIT_CHECKLIST.md").write_text(AUDIT_CHECKLIST, encoding="utf-8")
    (dest / "src" / "check_numbers.py").write_text(CHECK_NUMBERS_STUB, encoding="utf-8")
    (dest / "src" / "check_numbers.py").chmod(0o755)
    (dest / "src" / "verify_theory.py").write_text(VERIFY_THEORY_STUB, encoding="utf-8")
    (dest / "src" / "verify_theory.py").chmod(0o755)
    (dest / "src" / "code_hash.py").write_text(CODE_HASH_HELPER, encoding="utf-8")
    (dest / "src" / "code_hash.py").chmod(0o755)
    # study-local copy of the shared empirical pre-gate helpers (G5-G10, 2026-12-25/26)
    emp_src = Path(__file__).resolve().with_name("empirical_checks.py")
    (dest / "src" / "empirical_checks.py").write_text(
        emp_src.read_text(encoding="utf-8"), encoding="utf-8")
    # study-local copy of the matplotlib layout pre-gates (2026-12-26)
    fig_src = Path(__file__).resolve().with_name("figure_checks.py")
    (dest / "src" / "figure_checks.py").write_text(
        fig_src.read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "tests" / "test_skeleton.py").write_text(TEST_SKELETON, encoding="utf-8")
    (dest / "tests" / "test_semantic_pins.py").write_text(
        TEST_SEMANTIC_PINS.replace("__MONTH__", month), encoding="utf-8")
    (dest / "tests" / "test_code_hash.py").write_text(CODE_HASH_TEST, encoding="utf-8")
    (dest / "tests" / "test_empirical_checks.py").write_text(TEST_EMPIRICAL_CHECKS, encoding="utf-8")
    (dest / "figures" / ".gitkeep").write_text("", encoding="utf-8")
    (dest / "results" / ".gitkeep").write_text("", encoding="utf-8")
    (dest / "latex" / ".gitkeep").write_text("", encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Create a new TH-Lab study skeleton.")
    ap.add_argument("--slug", required=True, help="lowercase hyphenated slug, e.g. new-audit")
    ap.add_argument("--title", default="", help="short title of the study")
    ap.add_argument("--question", default="", help="research question in one sentence")
    ap.add_argument("--month", default=None, help="YYYY-MM (default: current month)")
    ap.add_argument("--root", default=str(REPO_ROOT), help=argparse.SUPPRESS)
    ap.add_argument("--force", action="store_true", help="overwrite an existing non-empty folder")
    args = ap.parse_args(argv)
    title = args.title.strip() or args.slug.replace("-", " ").title()
    try:
        dest = create_study(Path(args.root), args.slug, title, args.question, args.month, args.force)
    except (ValueError, FileExistsError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rel = dest.relative_to(Path(args.root).resolve()) if dest.is_relative_to(Path(args.root).resolve()) else dest
    print(f"Created study skeleton: {rel}")
    print("Next: fill README.md / README.ko.md, implement src/check_numbers.py, read AUDIT_CHECKLIST.md.")
    print("Before release: append a lesson to knowledge/LESSONS_LEARNED.md, update knowledge/RESEARCH_INDEX.json,")
    print("then run: python3 platform/audit_repo.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
