#!/usr/bin/env python3
"""Integrated quality gate for TH-Lab — run before every commit or push.

Checks (in order):
  1. every study test suite under studies/**/tests passes with pytest;
  2. knowledge/RESEARCH_INDEX.json matches the schema and all its paths exist;
  3. knowledge/LESSONS_LEARNED.md and AGENTS.md / METHODS_AND_TOOLS.md exist and are filled;
  4. docs/validate_site.py --strict passes with 0 errors and 0 warnings;
  5. static pre-audit gates added 2026-12-20 (run at authoring time, before release):
     5a. no vacuous assertions (assert True / `... or True`) in tests/*.py (AST);
     5b. manuscript_kr.md top status metrics and SHA-256 tokens match RESEARCH_INDEX.json;
     5c. figures/*.png agree with make_figures.py output names and latex/figures copies;
     5d. no owner name, personal data or absolute local path (leading-slash workspace,
         Users or home directory) in study documents and reports (text, PDF text, ZIP entries);
     5e. audit-status wording sync (2026-12-23): a study whose RESEARCH_INDEX entry shows
         a passed Round 2 / second-round audit must not keep stale "audit not yet received"
         wording in manuscript_kr.md, README.ko.md, README.md or AUDIT_CHECKLIST.md;
  6. personal-data and internal-path scan (text files, PDF text, ZIP entries) = 0 hits.

Usage:
    python3 platform/audit_repo.py [--skip-tests] [--json] [--study <slug>] [--no-platform-tests]

`--study <slug>` (2026-12-26) scopes the slow parts to one study so authoring checks finish
without the 290 s full-run timeout that hit Study 33: pytest runs only the platform tests
(tests/ at the repository root) and the study's own test folders, and the privacy scan
covers the study folder plus the platform sources. The other studies' pytest suites and
documents are skipped. Without --study every gate runs repo-wide as before.

`--no-platform-tests` (with --study) drops the repository-root tests/ suite too: it holds
the whole-repository privacy scan test (~40 s), so the study's own suite plus the scoped
gates finish in a few seconds. The full platform suite still runs with plain --study.

Exit code 0 means PASS. Any error exits 1; an unresolvable --study exits 2.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}
TEXT_EXTS = {
    ".md", ".markdown", ".txt", ".rst", ".py", ".json", ".jsonl", ".tex", ".bib", ".sty",
    ".cls", ".html", ".htm", ".css", ".js", ".xml", ".yml", ".yaml", ".toml", ".cfg",
    ".ini", ".sh", ".csv", ".tsv", ".svg", ".gitignore", ".nojekyll",
}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LESSON_RE = re.compile(r"^###\s+L-\d+\b", re.M)

# Public, non-identifying formats only: path shapes, mail domain shapes and phone formats.
# Owner-specific literals (name, phone digits, birth date, mail local part) must never be
# hardcoded in public code; they live in the gitignored file below and are loaded only when
# it exists on this machine (see LESSONS_LEARNED L-129).
GENERAL_PRIVACY_PATTERNS = [
    ("absolute workspace path", re.compile(r"[/]workspace(?:/|\b)")),
    ("absolute Users path", re.compile(r"[/]Users/")),
    ("absolute home path", re.compile(r"[/]home/")),
    ("Windows user path", re.compile(r"C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"


def load_private_patterns(search_dirs: list[Path]) -> list[tuple[str, re.Pattern]]:
    """Load <label>TAB<regex> lines from the local, gitignored pattern file (if present).

    `THLAB_PRIVATE_PATTERNS` overrides the search. The file is never committed and never
    included in a study package; without it only the general patterns apply.
    """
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


def privacy_patterns(root: Path | None = None) -> list[tuple[str, re.Pattern]]:
    """General patterns plus local owner-specific patterns, in that order."""
    base = Path(root) if root is not None else REPO_ROOT
    return list(GENERAL_PRIVACY_PATTERNS) + load_private_patterns([base])

STATUS_VALUES = {"measured", "cpu_validated_gpu_not_run", "design_only", "draft"}
GRADES = {"A", "B", "estimate", "interpretation", "해석", "미확인", "unverified"}
REQUIRED_STUDY_KEYS = (
    "id", "study_group", "title", "question", "folder", "landing_page", "pdf", "package",
    "status", "key_numbers", "limitations", "validation", "open_gaps", "artefacts", "updated",
)


def _iter_files(root: Path):
    root = Path(root)
    if root.is_file():
        yield root
        return
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in sorted(fns):
            yield Path(dp) / fn


def iter_study_folders(root: Path) -> list[Path]:
    """Every study folder (a folder under studies/ that owns a README.md and code/figure dirs)."""
    studies = root / "studies"
    out: list[Path] = []
    if not studies.exists():
        return out
    for readme in sorted(studies.rglob("README.md")):
        folder = readme.parent
        if any(part in SKIP_DIRS or part == "writeback" for part in folder.relative_to(root).parts):
            continue
        # a study root owns code/tests; nested README-only folders (paper/, writeback/) are skipped
        if not ((folder / "tests").is_dir() or (folder / "src").is_dir()):
            continue
        if any((folder / sub).exists() for sub in ("tests", "src", "figures", "latex", "paper", "results")):
            out.append(folder)
    return out


def resolve_study_folder(root: Path, study: str) -> Path:
    """Resolve ``--study <slug>`` to one study folder under studies/ (2026-12-26).

    Accepts the full folder name (``2026-12-global-rd-innovation-gap``), the short slug
    with the YYYY-MM prefix omitted (``global-rd-innovation-gap``), a nested component
    folder name, or a study id from RESEARCH_INDEX.json (``S33``). Raises ValueError
    when nothing matches or the short name is ambiguous.
    """
    studies = (Path(root) / "studies").resolve()
    key = str(study).strip().strip("/")
    if not key:
        raise ValueError("--study requires a non-empty slug")
    if "/" in key:
        for base in (Path(root), studies):
            cand = (base / key).resolve()
            if cand.is_dir() and cand.is_relative_to(studies):
                return cand
        raise ValueError(f"study folder not found under studies/: {study!r}")
    if (studies / key).is_dir():
        return (studies / key).resolve()
    if studies.is_dir():
        # short slug: <YYYY-MM>-<slug> at the top level, or a nested component folder
        matches = [p for p in sorted(studies.iterdir())
                   if p.is_dir() and re.sub(r"^\d{4}-\d{2}-", "", p.name) == key]
        if not matches:
            matches = [p for p in sorted(studies.glob("*/*")) if p.is_dir() and p.name == key]
        if len(matches) == 1:
            return matches[0].resolve()
        if len(matches) > 1:
            names = ", ".join(m.name for m in matches[:6])
            raise ValueError(f"ambiguous study {study!r}: matches {names}")
    # study id (e.g. S33) from the research index
    idx = Path(root) / "knowledge" / "RESEARCH_INDEX.json"
    if idx.is_file():
        try:
            data = json.loads(idx.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        for st in data.get("studies", []) if isinstance(data, dict) else []:
            if isinstance(st, dict) and str(st.get("id", "")).lower() == key.lower():
                folder = Path(root) / str(st.get("folder", "")).rstrip("/")
                if folder.is_dir():
                    return folder.resolve()
    raise ValueError(
        f"unknown study {study!r}: no folder under studies/ matches "
        "(pass the folder name, e.g. 2026-12-<slug>)"
    )


def iter_test_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for base in [root / "tests", root / "studies"]:
        if not base.exists():
            continue
        for p in sorted(base.rglob("test_*.py")) + sorted(base.rglob("*_test.py")):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if p not in files:
                files.append(p)
    return files


# ---------------------------------------------------------------------------
# static pre-audit gates (2026-12-20)
# ---------------------------------------------------------------------------

def _is_truthy_constant(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and bool(node.value)


def find_vacuous_assertions(source: str, filename: str = "<test>") -> list[str]:
    """AST scan for assertions that can never fail: assert True, assert x or True, assertTrue(1)."""
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        return [f"{filename}:{exc.lineno}: syntax error, cannot scan ({exc.msg})"]
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            test = node.test
            if _is_truthy_constant(test):
                hits.append(f"{filename}:{node.lineno}: vacuous assertion `assert <truthy constant>`")
            elif isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or) and any(
                _is_truthy_constant(v) for v in test.values
            ):
                hits.append(f"{filename}:{node.lineno}: vacuous assertion `... or <truthy constant>`")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in ("assertTrue", "assert_") and node.args and _is_truthy_constant(node.args[0]):
                hits.append(f"{filename}:{node.lineno}: vacuous assertion `{node.func.attr}(<truthy constant>)`")
    return hits


def check_vacuous_tests(root: Path) -> dict:
    """Gate 1: tests/*.py must not contain vacuous assertions (or True, assert True)."""
    hits: list[str] = []
    files = iter_test_files(root)
    for path in files:
        rel = path.relative_to(root).as_posix()
        try:
            src = path.read_text(encoding="utf-8")
        except OSError as exc:
            hits.append(f"{rel}: unreadable ({exc})")
            continue
        hits.extend(find_vacuous_assertions(src, rel))
    return {"files": len(files), "hits": hits}


_STATUS_METRIC_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(?:개\s*)?(검사|조건|시드|통과|매크로|게이트|묶음|그룹|참고문헌|테스트|주장|parts|회)"
)
_HEX_TOKEN_RE = re.compile(r"\b[0-9a-f]{6,64}\b")
_ELLIPSIS_HASH_RE = re.compile(r"([0-9a-f]{4,})…([0-9a-f]{4,})")


def _manuscript_top(text: str) -> str:
    """Top status block of manuscript_kr.md: lines before the first '## ' section heading."""
    lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            break
        lines.append(line)
    return "\n".join(lines)


def check_manuscript_status(root: Path) -> dict:
    """Gate 2: manuscript_kr.md top status numbers and SHA-256 tokens must exist in RESEARCH_INDEX.json."""
    errors: list[str] = []
    checked = 0
    index_path = root / "knowledge" / "RESEARCH_INDEX.json"
    if not index_path.is_file():
        return {"checked": 0, "errors": ["missing knowledge/RESEARCH_INDEX.json"]}
    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"checked": 0, "errors": [f"RESEARCH_INDEX.json invalid JSON: {exc}"]}
    for st in data.get("studies", []):
        folder_rel = str(st.get("folder", "")).rstrip("/")
        if not folder_rel:
            continue
        folder = root / folder_rel
        mpath = folder / "manuscript_kr.md"
        if not mpath.is_file():
            continue
        checked += 1
        rel = mpath.relative_to(root).as_posix()
        sid = st.get("id", "?")
        top = _manuscript_top(mpath.read_text(encoding="utf-8"))
        flat = json.dumps(st, ensure_ascii=False).lower()
        flat_nc = flat.replace(",", "")
        for tok in _HEX_TOKEN_RE.findall(top):
            if not any(ch.isdigit() for ch in tok):
                continue
            if tok.lower() not in flat:
                errors.append(f"{rel}: status SHA token '{tok}' not in RESEARCH_INDEX[{sid}]")
        for pre, suf in _ELLIPSIS_HASH_RE.findall(top):
            if pre.lower() not in flat or suf.lower() not in flat:
                errors.append(f"{rel}: status SHA ellipsis '{pre}…{suf}' not in RESEARCH_INDEX[{sid}]")
        for num, unit in _STATUS_METRIC_RE.findall(top):
            n = num.replace(",", "")
            if not _number_token_in(n, flat_nc):
                errors.append(
                    f"{rel}: status metric '{num} {unit}' not found in RESEARCH_INDEX[{sid}] (number mismatch)"
                )
    return {"checked": checked, "errors": errors}


def _number_token_in(num: str, flat: str) -> bool:
    """True only when `num` occurs as a whole numeric token, not inside another number."""
    return re.search(r"(?<![\d.])" + re.escape(num) + r"(?![\d.])", flat) is not None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# audit-status wording sync (2026-12-23)
# ---------------------------------------------------------------------------
# Studies that passed a Round 2 / second-round independent re-audit kept stale
# "audit has not been received yet" sentences in manuscript_kr.md / README.ko.md
# (Study 20 N1, Study 21 N2, Study 22 N-2), which each cost a late rebuild. This gate
# cross-checks the wording against RESEARCH_INDEX.json: an entry whose validation
# records a second-round audit may not assert that no independent audit exists.
# Statements about a further (third-round) re-audit, quoted historical sentences and
# the archival records (audit_response.md, independent_verification_report.md) are
# allowed.

_ROUND2_RE = re.compile(r"(round[\s-]?2|second[\s-]?round|two rounds|two third-party)", re.I)
_AUDIT_WORD_RE = re.compile(r"audit|re-?audit|verification|검증|감사", re.I)
_ARCHIVAL_DOCS = {"audit_response.md", "independent_verification_report.md"}
_STALE_QUALIFIERS = ("3차", "추가", "후속", "차기", "마감본", "third", "further", "closing")
_STALE_AUDIT_PATTERNS = (
    re.compile(r"(?<!재)감사(?:를|가|는|도|와|과|의)?\s*(?:아직\s*)?"
               r"(?:받지\s*않았|받은\s*적이\s*없|미수행|미실시|하지\s*않았|없다|없습니다)"),
    re.compile(r"독립\s*(?:적대적\s*)?(?:검증|감사)[^.\n]{0,30}?"
               r"(?:아직\s*)?(?:받지\s*않았|미수행|미실시|하지\s*않았|없다|없습니다|없음)"),
    re.compile(r"(?:적대적|제3자|제삼자|외부)[^.\n]{0,12}(?:검증|감사)[^.\n]{0,24}?"
               r"(?:아직\s*)?(?:받지\s*않았|미수행|미실시|하지\s*않았|없다|없습니다|없음)"),
    re.compile(r"(?:수정본|개정본)\s*재감사[^.\n]{0,12}?"
               r"(?:아직\s*)?(?:받지\s*않았|미수행|미실시|하지\s*않았|없다|없습니다|없음|미시행)"),
    re.compile(r"(?:independent|third-party|adversarial|external)\s+(?:adversarial\s+)?"
               r"(?:verification|audit|review)[^.\n]{0,40}?"
               r"(?:has\s+not|have\s+not|not\s+yet|remains?\s+absent|is\s+absent|not\s+been)", re.I),
    re.compile(r"(?:no|not\s+yet)\s+(?:an?\s+)?(?:independent|third-party|adversarial)\s+"
               r"(?:audit|verification|review)", re.I),
    re.compile(r"re-audit[^.\n]{0,30}?"
               r"(?:not\s+(?:yet\s+)?(?:performed|run|done)|has\s+not\s+been(?!\s*re-?audited)"
               r"|remains?\s+absent|absent)", re.I),
)


def entry_has_round2_audit(entry: dict) -> bool:
    """True when RESEARCH_INDEX validation.measured records a passed second-round audit."""
    val = entry.get("validation")
    if not isinstance(val, dict):
        return False
    measured = val.get("measured") or []
    if not isinstance(measured, list):
        return False
    for item in measured:
        if isinstance(item, str) and _ROUND2_RE.search(item) and _AUDIT_WORD_RE.search(item):
            return True
    return False


def _inside_quotes(line: str, col: int) -> bool:
    """True when the position sits inside a quotation of old text on the same line."""
    before = line[:col]
    for open_q, close_q in (("“", "”"), ("「", "」"), ('"', '"')):
        if before.count(open_q) > before.count(close_q) and line.find(close_q, col) >= 0:
            return True
    return False


def find_stale_audit_status(text: str, rel: str = "<doc>") -> list[str]:
    """Stale 'independent audit not received yet' phrases in a document."""
    hits: list[str] = []
    seen: set[tuple[int, int]] = set()
    for line_no, line in enumerate(text.splitlines(), 1):
        for rx in _STALE_AUDIT_PATTERNS:
            for m in rx.finditer(line):
                if (line_no, m.start()) in seen:
                    continue
                window = line[max(0, m.start() - 36):m.end()].lower()
                if any(q in window for q in _STALE_QUALIFIERS):
                    continue  # a further (third-round) re-audit statement is legitimate
                if _inside_quotes(line, m.start()):
                    continue  # a quoted historical sentence (defect record)
                seen.add((line_no, m.start()))
                snippet = re.sub(r"\s+", " ", m.group(0)).strip()[:70]
                hits.append(f"{rel}:{line_no}: stale audit-status phrase \"{snippet}\"")
    return hits


def check_audit_status_sync(root: Path) -> dict:
    """Gate 5e: Round-2-verified studies must not keep stale 'audit not received' wording."""
    errors: list[str] = []
    studies = 0
    files = 0
    index_path = root / "knowledge" / "RESEARCH_INDEX.json"
    if not index_path.is_file():
        return {"studies": 0, "files": 0, "errors": ["missing knowledge/RESEARCH_INDEX.json"]}
    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"studies": 0, "files": 0, "errors": [f"RESEARCH_INDEX.json invalid JSON: {exc}"]}
    for st in data.get("studies", []):
        if not isinstance(st, dict) or not entry_has_round2_audit(st):
            continue
        folder_rel = str(st.get("folder", "")).rstrip("/")
        folder = root / folder_rel if folder_rel else None
        if folder is None or not folder.is_dir():
            continue
        studies += 1
        for path in sorted(folder.glob("*.md")):
            if path.name in _ARCHIVAL_DOCS:
                continue
            files += 1
            rel = path.relative_to(root).as_posix()
            try:
                text = path.read_text(encoding="utf-8")
            except OSError as exc:
                errors.append(f"{rel}: unreadable ({exc})")
                continue
            errors.extend(find_stale_audit_status(text, rel))
    return {"studies": studies, "files": files, "errors": errors}


def check_figures(root: Path) -> dict:
    """Gate 3: figures/*.png must be produced by make_figures.py and match latex/figures copies."""
    errors: list[str] = []
    checked = 0
    for folder in iter_study_folders(root):
        fig_dir = folder / "figures"
        if not fig_dir.is_dir():
            continue
        pngs = sorted(fig_dir.glob("*.png"))
        if not pngs:
            continue
        checked += 1
        rel = folder.relative_to(root).as_posix()
        for p in pngs:
            try:
                head = p.read_bytes()[:8]
            except OSError as exc:
                errors.append(f"{rel}/figures/{p.name}: unreadable ({exc})")
                continue
            if head != b"\x89PNG\r\n\x1a\n":
                errors.append(f"{rel}/figures/{p.name}: not a PNG file (bad signature)")
        mf = folder / "src" / "make_figures.py"
        if not mf.is_file():
            mf = folder / "make_figures.py"
        names_fig = {p.name for p in pngs}
        if not mf.is_file():
            errors.append(f"{rel}: figures/*.png exist but make_figures.py is missing (figures not regenerable)")
        else:
            mf_text = mf.read_text(encoding="utf-8")
            for p in pngs:
                if p.name not in mf_text and p.stem not in mf_text:
                    errors.append(f"{rel}/figures/{p.name}: not named in make_figures.py (stale or manual figure)")
            for name in sorted(set(re.findall(r"[A-Za-z0-9_\-]+\.png", mf_text))):
                if name not in names_fig:
                    other = [folder / d / "figures" / name for d in ("latex", "paper", "tex")]
                    if not any(o.exists() for o in other):
                        errors.append(f"{rel}: make_figures.py writes '{name}' but figures/{name} is missing")
        for lat_rel in ("latex/figures", "paper/figures", "tex/figures"):
            lat = folder / lat_rel
            if not lat.is_dir():
                continue
            lat_pngs = sorted(lat.glob("*.png"))
            if not lat_pngs:
                continue  # this study does not mirror figures into LaTeX via PNG copies
            names_lat = {p.name for p in lat_pngs}
            for name in sorted(names_fig - names_lat):
                errors.append(f"{rel}: figures/{name} has no copy in {lat_rel}/{name}")
            for name in sorted(names_lat - names_fig):
                errors.append(f"{rel}: {lat_rel}/{name} has no source in figures/{name}")
            for name in sorted(names_fig & names_lat):
                if _sha256(fig_dir / name) != _sha256(lat / name):
                    errors.append(f"{rel}: figures/{name} differs byte-wise from {lat_rel}/{name}")
            break
    return {"checked": checked, "errors": errors}


def find_test_dirs(root: Path, scope: Path | None = None,
                   include_platform: bool = True) -> list[Path]:
    """Every component folder that owns a tests/ directory with pytest files.

    With ``scope`` (one study folder, see :func:`resolve_study_folder`) only the
    platform tests at the repository root and the test folders inside that study are
    returned; every other study's suite is skipped (2026-12-26). ``include_platform=False``
    also drops the root platform tests suite.
    """
    studies = root / "studies"
    out: list[Path] = []
    root_tests = root / "tests"
    if include_platform and root_tests.is_dir() and (
            any(root_tests.rglob("test_*.py")) or any(root_tests.rglob("*_test.py"))):
        out.append(root)
    if scope is not None:
        for tdir in sorted(p for p in Path(scope).rglob("tests") if p.is_dir()):
            if any(part in SKIP_DIRS for part in tdir.parts):
                continue
            if (any(tdir.rglob("test_*.py")) or any(tdir.rglob("*_test.py"))) and tdir.parent not in out:
                out.append(tdir.parent)
        return out
    if not studies.exists():
        return out
    for tdir in sorted(p for p in studies.rglob("tests") if p.is_dir()):
        if any(tdir.rglob("test_*.py")) or any(tdir.rglob("*_test.py")):
            out.append(tdir.parent)
    return out


def run_study_tests(root: Path, timeout: int = 600, scope: Path | None = None,
                    include_platform: bool = True) -> dict:
    suites = []
    errors: list[str] = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for comp in find_test_dirs(root, scope=scope, include_platform=include_platform):
        rel = comp.relative_to(root).as_posix()
        t0 = time.time()
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                cwd=str(comp), capture_output=True, text=True, timeout=timeout, env=env,
            )
            lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip()]
            summary = lines[-1] if lines else ""
            ok = proc.returncode == 0
            suites.append({"suite": rel, "ok": ok, "summary": summary,
                           "seconds": round(time.time() - t0, 1)})
            if not ok:
                tail = "\n".join(lines[-15:]) or proc.stderr[-800:]
                errors.append(f"pytest failed in {rel}:\n{tail}")
        except subprocess.TimeoutExpired:
            suites.append({"suite": rel, "ok": False, "summary": "TIMEOUT",
                           "seconds": round(time.time() - t0, 1)})
            errors.append(f"pytest timed out in {rel} after {timeout}s")
    if not suites:
        errors.append("no study test directories found under studies/**/tests")
    elif scope is not None and not any(s["suite"].startswith("studies/") for s in suites):
        rel = scope.relative_to(root).as_posix()
        errors.append(f"{rel}: no tests/ directory with pytest files found inside the study")
    return {"suites": suites, "errors": errors}


def scope_privacy_targets(root: Path, scope: Path) -> list[Path]:
    """Paths the privacy scan covers in --study mode: the study folder plus platform sources."""
    targets = [Path(scope)]
    for rel in ("platform", "tests", "AGENTS.md", "README.md", "README.ko.md"):
        p = Path(root) / rel
        if p.exists() and p not in targets:
            targets.append(p)
    return targets


def validate_research_index(root: Path) -> list[str]:
    errors: list[str] = []
    path = root / "knowledge" / "RESEARCH_INDEX.json"
    if not path.is_file():
        return [f"missing {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"RESEARCH_INDEX.json is not valid JSON: {exc}"]
    if not isinstance(data, dict):
        return ["RESEARCH_INDEX.json top level must be an object"]

    for key in ("schema_version", "updated", "repository", "site", "author", "reading_order", "studies"):
        if key not in data:
            errors.append(f"RESEARCH_INDEX.json: missing top-level key '{key}'")
    if not isinstance(data.get("updated", ""), str) or not DATE_RE.match(data.get("updated", "")):
        errors.append("RESEARCH_INDEX.json: 'updated' must be YYYY-MM-DD")
    for rel in data.get("reading_order", []):
        if not (root / rel).exists():
            errors.append(f"RESEARCH_INDEX.json: reading_order path missing: {rel}")

    studies = data.get("studies")
    if not isinstance(studies, list) or len(studies) < 4:
        errors.append("RESEARCH_INDEX.json: 'studies' must be a list of at least 4 artefacts")
        return errors
    ids = set()
    for i, st in enumerate(studies):
        tag = st.get("id", f"#{i}") if isinstance(st, dict) else f"#{i}"
        if not isinstance(st, dict):
            errors.append(f"RESEARCH_INDEX.json: study {tag} is not an object")
            continue
        for key in REQUIRED_STUDY_KEYS:
            if key not in st:
                errors.append(f"RESEARCH_INDEX.json[{tag}]: missing key '{key}'")
        if tag in ids:
            errors.append(f"RESEARCH_INDEX.json: duplicate id '{tag}'")
        ids.add(tag)
        if st.get("status") not in STATUS_VALUES:
            errors.append(f"RESEARCH_INDEX.json[{tag}]: invalid status {st.get('status')!r}")
        if not str(st.get("question", "")).strip():
            errors.append(f"RESEARCH_INDEX.json[{tag}]: empty question")
        if not isinstance(st.get("updated", ""), str) or not DATE_RE.match(st.get("updated", "")):
            errors.append(f"RESEARCH_INDEX.json[{tag}]: 'updated' must be YYYY-MM-DD")
        # key numbers
        kn = st.get("key_numbers")
        if not isinstance(kn, list) or not kn:
            errors.append(f"RESEARCH_INDEX.json[{tag}]: key_numbers must be a non-empty list")
        else:
            for k in kn:
                if not isinstance(k, dict) or not str(k.get("label", "")).strip() or not str(k.get("value", "")).strip():
                    errors.append(f"RESEARCH_INDEX.json[{tag}]: each key_number needs label and value")
                elif k.get("grade") not in GRADES:
                    errors.append(f"RESEARCH_INDEX.json[{tag}]: invalid grade {k.get('grade')!r}")
        for key in ("limitations", "open_gaps"):
            val = st.get(key)
            if not isinstance(val, list) or not val or not all(isinstance(x, str) and x.strip() for x in val):
                errors.append(f"RESEARCH_INDEX.json[{tag}]: '{key}' must be a non-empty list of strings")
        val = st.get("validation")
        if not isinstance(val, dict):
            errors.append(f"RESEARCH_INDEX.json[{tag}]: 'validation' must be an object")
        else:
            for sub in ("measured", "not_run", "estimate"):
                lst = val.get(sub)
                if not isinstance(lst, list) or not all(isinstance(x, str) for x in lst):
                    errors.append(f"RESEARCH_INDEX.json[{tag}]: validation.{sub} must be a list of strings")
            if not val.get("measured"):
                errors.append(f"RESEARCH_INDEX.json[{tag}]: validation.measured is empty")
        # paths
        for key in ("folder", "landing_page", "pdf", "package"):
            rel = st.get(key)
            if rel is None and key in ("pdf", "package"):
                continue
            if not isinstance(rel, str) or not rel:
                errors.append(f"RESEARCH_INDEX.json[{tag}]: '{key}' must be a path string")
            elif not (root / rel).exists():
                errors.append(f"RESEARCH_INDEX.json[{tag}]: {key} path missing: {rel}")
        arts = st.get("artefacts")
        if not isinstance(arts, list) or not arts:
            errors.append(f"RESEARCH_INDEX.json[{tag}]: artefacts must be a non-empty list")
        else:
            for rel in arts:
                if not isinstance(rel, str) or not (root / rel).exists():
                    errors.append(f"RESEARCH_INDEX.json[{tag}]: artefact path missing: {rel}")
    return errors


def check_platform_docs(root: Path) -> list[str]:
    errors: list[str] = []
    for rel in ("AGENTS.md", "knowledge/LESSONS_LEARNED.md", "knowledge/METHODS_AND_TOOLS.md"):
        p = root / rel
        if not p.is_file():
            errors.append(f"missing platform document: {rel}")
    agents = root / "AGENTS.md"
    if agents.is_file():
        text = agents.read_text(encoding="utf-8")
        for needle in ("RESEARCH_INDEX.json", "LESSONS_LEARNED.md", "audit_repo.py"):
            if needle not in text:
                errors.append(f"AGENTS.md does not reference {needle}")
    lessons = root / "knowledge" / "LESSONS_LEARNED.md"
    if lessons.is_file():
        n = len(LESSON_RE.findall(lessons.read_text(encoding="utf-8")))
        if n < 1:
            errors.append("LESSONS_LEARNED.md contains no lesson entry (### L-<id>)")
    return errors


def run_site_validator(root: Path) -> dict:
    script = root / "docs" / "validate_site.py"
    errors: list[str] = []
    if not script.is_file():
        return {"errors": [f"missing {script}"], "output": ""}
    proc = subprocess.run(
        [sys.executable, str(script), "--strict"],
        cwd=str(root), capture_output=True, text=True, timeout=300,
    )
    out = proc.stdout + proc.stderr
    if proc.returncode != 0:
        errors.append(f"docs/validate_site.py --strict exited {proc.returncode}:\n{out[-1500:]}")
    if "오류 0건" not in out or "경고 0건" not in out:
        errors.append("docs/validate_site.py --strict did not report 0 errors and 0 warnings")
    return {"errors": errors, "output": out}


def _scan_text(rel: str, text: str, hits: list[str], patterns: list[tuple[str, re.Pattern]]) -> None:
    for name, rx in patterns:
        m = rx.search(text)
        if m:
            line_no = text.count("\n", 0, m.start()) + 1
            # Do not echo the matched value itself into logs or reports.
            hits.append(f"{rel}:{line_no}: {name}")


def scan_privacy(root: Path, targets: list[Path] | None = None) -> dict:
    """Scan text files, PDF text and ZIP entries for private data and absolute paths.

    ``targets`` restricts the scan to the given files/folders (all inside ``root``);
    the default scans the whole repository.
    """
    hits: list[str] = []
    warnings: list[str] = []
    scanned = {"text": 0, "pdf": 0, "zip_entries": 0}
    patterns = privacy_patterns(root)
    files: list[Path] = []
    seen: set[Path] = set()
    for target in (targets if targets is not None else [root]):
        for path in _iter_files(Path(target)):
            if path not in seen:
                seen.add(path)
                files.append(path)

    pymupdf = None
    try:
        import pymupdf as _pm  # type: ignore
        pymupdf = _pm
    except ImportError:
        try:
            import fitz as _pm  # type: ignore
            pymupdf = _pm
        except ImportError:
            warnings.append("pymupdf not installed: PDF text scan skipped")

    for path in files:
        rel = path.relative_to(root).as_posix()
        suf = path.suffix.lower()
        if path.name == PRIVATE_PATTERNS_FILE:
            # the local private pattern list is itself gitignored and never scanned
            continue
        if suf == ".pdf":
            scanned["pdf"] += 1
            if pymupdf is not None:
                try:
                    doc = pymupdf.open(str(path))
                    text = "\n".join(page.get_text() for page in doc)
                    doc.close()
                    _scan_text(rel, text, hits, patterns)
                except Exception as exc:  # corrupted PDF is itself a problem
                    warnings.append(f"{rel}: could not extract PDF text ({exc})")
            continue
        if suf == ".zip":
            try:
                with zipfile.ZipFile(path) as z:
                    bad = z.testzip()
                    if bad is not None:
                        hits.append(f"{rel}: corrupt zip entry {bad}")
                    for info in z.infolist():
                        scanned["zip_entries"] += 1
                        arcname = info.filename.rsplit("/", 1)[-1]
                        if "__pycache__" in info.filename or ".pytest_cache" in info.filename:
                            hits.append(f"{rel}: cache entry inside zip: {info.filename}")
                        if arcname == PRIVATE_PATTERNS_FILE:
                            hits.append(f"{rel}: private pattern file inside zip: {info.filename}")
                        _scan_text(f"{rel}!{info.filename}", info.filename, hits, patterns)
                        data = z.read(info)
                        try:
                            txt = data.decode("utf-8")
                        except UnicodeDecodeError:
                            continue
                        if "\x00" in txt:
                            continue
                        _scan_text(f"{rel}!{info.filename}", txt, hits, patterns)
            except zipfile.BadZipFile:
                hits.append(f"{rel}: bad zip file")
            continue
        if suf not in TEXT_EXTS and path.name not in TEXT_EXTS:
            continue
        try:
            data = path.read_bytes()
        except OSError as exc:
            warnings.append(f"{rel}: unreadable ({exc})")
            continue
        if b"\x00" in data[:4096]:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        scanned["text"] += 1
        _scan_text(rel, text, hits, patterns)

    return {"hits": hits, "warnings": warnings, "scanned": scanned}


def run_audit(root: Path, skip_tests: bool = False, study: str | None = None,
              platform_tests: bool = True) -> dict:
    root = Path(root).resolve()
    scope = resolve_study_folder(root, study) if study else None
    report: dict = {"root": str(root), "steps": {}, "errors": [], "warnings": [],
                    "scope": {"study": scope.relative_to(root).as_posix() if scope else None,
                              "platform_tests": bool(platform_tests)}}

    if skip_tests:
        report["steps"]["tests"] = {"skipped": True, "suites": [], "errors": []}
    else:
        res = run_study_tests(root, scope=scope, include_platform=platform_tests)
        report["steps"]["tests"] = res
        report["errors"].extend(res["errors"])

    idx_errors = validate_research_index(root)
    report["steps"]["research_index"] = {"errors": idx_errors}
    report["errors"].extend(idx_errors)

    doc_errors = check_platform_docs(root)
    report["steps"]["platform_docs"] = {"errors": doc_errors}
    report["errors"].extend(doc_errors)

    vac = check_vacuous_tests(root)
    report["steps"]["vacuous_tests"] = vac
    report["errors"].extend(vac["hits"])

    ms = check_manuscript_status(root)
    report["steps"]["manuscript_status"] = ms
    report["errors"].extend(ms["errors"])

    figs = check_figures(root)
    report["steps"]["figures"] = figs
    report["errors"].extend(figs["errors"])

    astat = check_audit_status_sync(root)
    report["steps"]["audit_status_sync"] = astat
    report["errors"].extend(astat["errors"])

    site = run_site_validator(root)
    report["steps"]["site_validator"] = {"errors": site["errors"]}
    report["errors"].extend(site["errors"])

    privacy = scan_privacy(root, targets=scope_privacy_targets(root, scope) if scope else None)
    report["steps"]["privacy_scan"] = privacy
    report["errors"].extend(privacy["hits"])
    report["warnings"].extend(privacy["warnings"])

    report["ok"] = not report["errors"]
    return report


def _print_human(report: dict) -> None:
    print(f"TH-Lab audit: {report['root']}")
    scope = (report.get("scope") or {}).get("study")
    if scope:
        plat = "platform tests + " if (report.get("scope") or {}).get("platform_tests", True) else ""
        print(f"  scope: --study {scope} ({plat}this study only)")
    t = report["steps"].get("tests", {})
    if t.get("skipped"):
        print("  [1] study tests: SKIPPED")
    else:
        for s in t.get("suites", []):
            flag = "PASS" if s["ok"] else "FAIL"
            print(f"  [1] tests {s['suite']}: {flag} ({s['summary']}, {s['seconds']}s)")
        if not t.get("suites"):
            print("  [1] tests: no suites found")
    ri = report["steps"]["research_index"]["errors"]
    print(f"  [2] RESEARCH_INDEX.json schema: {'OK' if not ri else 'FAIL (' + str(len(ri)) + ')'}")
    pd = report["steps"]["platform_docs"]["errors"]
    print(f"  [3] platform docs (AGENTS/knowledge): {'OK' if not pd else 'FAIL (' + str(len(pd)) + ')'}")
    vac = report["steps"].get("vacuous_tests", {"hits": []})
    print(f"  [5a] vacuous test assertions (AST, {vac.get('files', 0)} test files): {len(vac['hits'])} hits")
    ms = report["steps"].get("manuscript_status", {"checked": 0, "errors": []})
    print(f"  [5b] manuscript_kr.md status vs RESEARCH_INDEX ({ms.get('checked', 0)} studies): "
          f"{len(ms['errors'])} mismatches")
    fg = report["steps"].get("figures", {"checked": 0, "errors": []})
    print(f"  [5c] figures vs make_figures.py / latex/figures ({fg.get('checked', 0)} studies): "
          f"{len(fg['errors'])} mismatches")
    ast = report["steps"].get("audit_status_sync", {"studies": 0, "files": 0, "errors": []})
    print(f"  [5e] audit-status wording vs RESEARCH_INDEX ({ast.get('studies', 0)} Round-2 studies, "
          f"{ast.get('files', 0)} docs): {len(ast['errors'])} stale phrases")
    sv = report["steps"]["site_validator"]["errors"]
    print(f"  [4] docs/validate_site.py --strict: {'OK' if not sv else 'FAIL'}")
    pv = report["steps"]["privacy_scan"]
    print(f"  [6] privacy/path scan (incl. owner name): {len(pv['hits'])} hits "
          f"(text {pv['scanned']['text']}, pdf {pv['scanned']['pdf']}, zip entries {pv['scanned']['zip_entries']})")
    for w in report.get("warnings", []):
        print(f"  ! warning: {w}")
    if report["errors"]:
        print("\nERRORS:")
        for e in report["errors"]:
            print("  - " + e.replace("\n", "\n    "))
        print("\nAUDIT FAIL")
    else:
        print("\nAUDIT PASS")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="TH-Lab integrated quality gate.")
    ap.add_argument("--root", default=str(REPO_ROOT), help=argparse.SUPPRESS)
    ap.add_argument("--skip-tests", action="store_true", help="skip the pytest suites (quick checks only)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--study", default=None, metavar="SLUG",
                    help="limit pytest and the privacy scan to one study folder "
                         "(full folder name, short slug or study id); other studies are skipped")
    ap.add_argument("--no-platform-tests", action="store_true",
                    help="with --study: skip the root tests/ suite (whole-repo privacy test) "
                         "and run only the study's own pytest suite")
    args = ap.parse_args(argv)
    if args.no_platform_tests and not args.study:
        print("ERROR: --no-platform-tests requires --study", file=sys.stderr)
        return 2
    try:
        report = run_audit(Path(args.root), skip_tests=args.skip_tests, study=args.study,
                           platform_tests=not args.no_platform_tests)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        _print_human(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
