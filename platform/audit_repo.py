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
  6. personal-data and internal-path scan (text files, PDF text, ZIP entries) = 0 hits.

Usage:
    python3 platform/audit_repo.py [--skip-tests] [--json]

Exit code 0 means PASS. Any error exits 1.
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


def find_test_dirs(root: Path) -> list[Path]:
    """Every component folder that owns a tests/ directory with pytest files."""
    studies = root / "studies"
    out: list[Path] = []
    root_tests = root / "tests"
    if root_tests.is_dir() and (any(root_tests.rglob("test_*.py")) or any(root_tests.rglob("*_test.py"))):
        out.append(root)
    if not studies.exists():
        return out
    for tdir in sorted(p for p in studies.rglob("tests") if p.is_dir()):
        if any(tdir.rglob("test_*.py")) or any(tdir.rglob("*_test.py")):
            out.append(tdir.parent)
    return out


def run_study_tests(root: Path, timeout: int = 600) -> dict:
    suites = []
    errors: list[str] = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for comp in find_test_dirs(root):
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
    return {"suites": suites, "errors": errors}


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


def scan_privacy(root: Path) -> dict:
    """Scan text files, PDF text and ZIP entries for private data and absolute paths."""
    hits: list[str] = []
    warnings: list[str] = []
    scanned = {"text": 0, "pdf": 0, "zip_entries": 0}
    patterns = privacy_patterns(root)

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

    for path in _iter_files(root):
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


def run_audit(root: Path, skip_tests: bool = False) -> dict:
    root = Path(root).resolve()
    report: dict = {"root": str(root), "steps": {}, "errors": [], "warnings": []}

    if skip_tests:
        report["steps"]["tests"] = {"skipped": True, "suites": [], "errors": []}
    else:
        res = run_study_tests(root)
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

    site = run_site_validator(root)
    report["steps"]["site_validator"] = {"errors": site["errors"]}
    report["errors"].extend(site["errors"])

    privacy = scan_privacy(root)
    report["steps"]["privacy_scan"] = privacy
    report["errors"].extend(privacy["hits"])
    report["warnings"].extend(privacy["warnings"])

    report["ok"] = not report["errors"]
    return report


def _print_human(report: dict) -> None:
    print(f"TH-Lab audit: {report['root']}")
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
    args = ap.parse_args(argv)
    report = run_audit(Path(args.root), skip_tests=args.skip_tests)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        _print_human(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
