"""Number audit for the AI deployment-race / shared-safety-standards manuscript (Study 24).

Checks (all must pass):
  1. Regeneration.  Re-run build_tables.py and make_figures.py and compare macros.tex,
     every generated table and every figure (figures/ and paper/figures/) byte-wise.
  2. Claim resolution.  Every macro is traced to its spec, re-evaluated and re-formatted.
  3. Coverage.  Every emitted macro has a claim and is used (unused macros fail).
  4. PDF extraction.  Every used macro's value appears in the text of paper/main.pdf.
  5. Control-word typo.  A control word followed directly by a digit fails.
  6. Formula claims.  Every hand-written display formula in src/formula_claims.py must
     occur in main.tex and agree numerically with src/theory.py.
  7. Prose numbers.  After stripping math, comments and macro arguments, every numeric
     literal left in the running text must equal some emitted macro value.
  8. Bibliography gate.  results/bib_verification.json must match the current inputs by
     content hash and be reproducible now.
  9. Part provenance.  Every results/parts/*.json must carry current code, condition and
     payload hashes; the merged JSON must carry the current code hash.
 10. Static pre-audit gates G1-G4 (platform gate of 2026-12-20):
     G1 no vacuous test assertions; G2 manuscript_kr.md top status numbers and SHA tokens
     agree with knowledge/RESEARCH_INDEX.json; G3 figures named in make_figures.py and
     byte-identical in paper/figures; G4 no owner name, personal data or absolute path
     (general formats in public code; owner-specific patterns load only from the local,
     gitignored .thlab_private_patterns.txt when it exists).

Usage: python3 src/check_numbers.py [--json] [--skip-bib-live]
Exit code 0 means zero mismatches.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, HERE)

import build_tables as bt          # noqa: E402
import experiments as ex           # noqa: E402
import formula_claims as fc        # noqa: E402
import verify_bib as vb            # noqa: E402

PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACRO_PREFIX = "Rs"

OPERATORS_BEFORE_DIGIT = {
    "ge", "geq", "le", "leq", "gg", "ll", "ne", "neq", "to", "rightarrow", "leftarrow",
    "Rightarrow", "Leftarrow", "mapsto", "cdot", "cdots", "ldots", "dots", "times", "div",
    "frac", "tfrac", "dfrac", "sqrt", "sim", "simeq", "approx", "equiv", "propto", "pm",
    "mp", "circ", "prime", "ast", "star", "in", "notin", "subset", "cup", "cap", "mid",
    "quad", "qquad", "hspace", "vspace", "mathrm", "text", "left", "right", "big", "Big",
    "bigg", "Bigg", "sum", "prod", "int", "min", "max", "log", "ln", "exp", "sup", "inf",
    "lim", "arg", "det", "dim", "gcd", "sin", "cos", "tan", "delta", "Delta", "alpha",
    "beta", "gamma", "kappa", "lambda", "mu", "nu", "rho", "sigma", "tau", "omega", "Omega",
    "zeta", "eta", "theta", "phi", "psi", "varphi", "varepsilon", "epsilon", "pi", "Pi",
    "downarrow", "ref", "eqref", "label", "cite", "citep", "citet", "begin", "end", "item",
    "par", "section", "subsection", "paragraph", "textbf", "emph", "texttt", "input",
    "includegraphics", "caption", "rule", "tiny", "small", "large", "footnotesize", "Pr",
    "Prob", "E", "logit", "lfloor", "rfloor", "ell", "mathbf", "mathcal", "boldsymbol",
    "hat", "bar", "tilde", "newtheorem", "theoremstyle", "documentclass", "usepackage",
    "title", "author", "date", "maketitle", "bibliographystyle", "bibliography", "appendix",
    "centering", "toprule", "midrule", "bottomrule", "hline", "multicolumn", "smallskip",
    "medskip", "bigskip", "noindent", "vfill", "hfill", "binom", "dbinom", "tbinom",
    "textwidth", "displaystyle", "Lambda", "Phi", "Bin", "phantom", "lefteqn", "cline",
    "array", "tabular", "framebox", "fbox", "colorbox", "boxed", "align", "textstyle",
    "Wzero", "clip",
}


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def regenerate() -> List[str]:
    targets = [os.path.join(PAPER, "macros.tex")] + [
        os.path.join(TABDIR, n) for n in sorted(os.listdir(TABDIR)) if n.endswith(".tex")]
    fig_targets = ([os.path.join(ROOT, "figures", n) for n in bt.FIG_NAMES]
                   + [os.path.join(PAPER, "figures", n) for n in bt.FIG_NAMES])
    all_targets = targets + fig_targets

    def blob(p: str):
        return open(p, "rb").read() if os.path.exists(p) else None

    before = {p: blob(p) for p in all_targets}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            bt.main()
            import make_figures as mf
            mf.main()
    except Exception as exc:                                      # noqa: BLE001
        # A tampered or inconsistent results JSON must end as a clean FAIL finding,
        # not as a Python traceback (independent audit m4).
        return ["regeneration failed: %s: %s" % (type(exc).__name__, exc)]
    return [os.path.relpath(p, ROOT) for p in all_targets if before.get(p) != blob(p)]


def parse_macros(text: str) -> Dict[str, str]:
    return {m.group(1): m.group(2)
            for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", text)}


def check_macro_digit_typos(mac: Dict[str, str]) -> List[str]:
    hits: List[str] = []
    for dirpath, _dns, filenames in os.walk(PAPER):
        for fn in sorted(filenames):
            if not fn.endswith(".tex"):
                continue
            path = os.path.join(dirpath, fn)
            for lineno, line in enumerate(read(path).splitlines(), 1):
                for m in re.finditer(r"\\([A-Za-z]+)([0-9]+)", line):
                    base = m.group(1)
                    if base in mac:
                        hits.append("%s:%d: %s (macro + digit)" % (
                            os.path.relpath(path, ROOT), lineno, m.group(0)))
                    elif base not in OPERATORS_BEFORE_DIGIT:
                        hits.append("%s:%d: %s (unknown control word + digit)" % (
                            os.path.relpath(path, ROOT), lineno, m.group(0)))
    return hits


def pdf_text() -> tuple:
    import pymupdf
    doc = pymupdf.open(os.path.join(PAPER, "main.pdf"))
    txt = "\n".join(page.get_text() for page in doc)
    pages = doc.page_count
    doc.close()
    return txt, pages


def prose_numbers(maintex: str) -> List[str]:
    lines = maintex.splitlines()
    body_start = next((i for i, l in enumerate(lines) if l.startswith("\\begin{document}")), 0)
    hits: List[str] = []
    inside_env = False
    for lineno, line in enumerate(lines, 1):
        if lineno <= body_start:
            continue
        code = line.split("%")[0]
        if re.search(r"\\begin\{(equation|align|gather|eqnarray|table|figure|verbatim)\*?\}",
                     code):
            inside_env = True
        if inside_env:
            if re.search(r"\\end\{(equation|align|gather|eqnarray|table|figure|verbatim)\*?\}",
                         code):
                inside_env = False
            continue
        if "\\[" in code:
            inside_env = True
        if inside_env:
            if "\\]" in code:
                inside_env = False
            continue
        code = re.sub(r"\$[^$]*\$", " ", code)
        code = re.sub(r"\\\((?:[^\\]|\\.)*?\\\)", " ", code)
        code = re.sub(r"\\(ref|eqref|label|cite[pt]?|citealp|citealt|citeauthor|citeyear|input|includegraphics|bibliography\w*)"
                      r"\s*(\[[^\]]*\])?\{[^}]*\}", " ", code)
        code = re.sub(r"\\begin\{[^}]*\}(\s*\[[^\]]*\])?", " ", code)
        code = re.sub(r"\\end\{[^}]*\}", " ", code)
        for m in re.finditer(r"(?<![\w.$\\])\d[\d,]*(?:\.\d+)?", code):
            lit = m.group(0)
            before = code[max(0, m.start() - 1):m.start()]
            after = code[m.end():m.end() + 1]
            if before == "(" and after == ")" and len(lit) == 1:
                continue
            if len(lit) == 1:
                continue
            ctx = code[max(0, m.start() - 40):m.end() + 30].strip()
            hits.append("line %d: %s | ...%s..." % (lineno, lit, ctx))
    return hits


def normalize(s: str) -> str:
    return (s.replace("\u2212", "-").replace("\u2009", "").replace("\u00a0", "")
            .replace("\u2013", "-").replace(" ", "").replace("\n", ""))


def bib_gate(live: bool) -> Dict[str, object]:
    out: Dict[str, object] = {"problems": [], "live_check": "skipped"}
    rec_path = bt.BIBV
    if not os.path.exists(rec_path):
        out["problems"] = ["results/bib_verification.json missing — run src/verify_bib.py"]
        return out
    if live:
        pr = subprocess.run([sys.executable, os.path.join(ROOT, "src", "verify_bib.py")],
                            capture_output=True, text=True, timeout=1500)
        out["live_check"] = "exit %d" % pr.returncode
        if pr.returncode != 0:
            tail = (pr.stdout or "")[-400:] + (pr.stderr or "")[-400:]
            out["problems"].append("src/verify_bib.py re-run did not pass: " + tail.strip())
    rec = json.loads(read(rec_path))
    problems: List[str] = list(out["problems"])

    def sha(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()

    inputs = rec.get("inputs") or {}
    for key, path in (("refs_bib_sha256", vb.BIB), ("main_tex_sha256", vb.MAINTEX)):
        if inputs.get(key) != sha(path):
            problems.append("bibliography record is stale: %s does not match %s" %
                            (key, os.path.basename(path)))
    cited = sorted(vb.cited_keys())
    bib = vb.parse_bib(vb.BIB)
    if rec.get("verdict") != "PASS":
        problems.append("bibliography record verdict is %r" % rec.get("verdict"))
    if rec.get("n_entries") != len(bib):
        problems.append("record has %r entries, refs.bib has %d" % (rec.get("n_entries"), len(bib)))
    if rec.get("n_cited") != len(cited):
        problems.append("record reports %r cited keys, main.tex cites %d" %
                        (rec.get("n_cited"), len(cited)))
    if rec.get("uncited_entries"):
        problems.append("entries never cited: " + ", ".join(rec["uncited_entries"]))
    if sorted(rec.get("cited_keys") or []) != cited:
        problems.append("record's cited-key list differs from the current main.tex")
    out["problems"] = problems
    out["n_entries"] = rec.get("n_entries")
    out["n_cited"] = rec.get("n_cited")
    out["verdict"] = rec.get("verdict")
    return out


# ---------------------------------------------------------------------------
# static pre-audit gates G1-G4 (2026-12-20)
# ---------------------------------------------------------------------------
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log"}

STATUS_METRIC_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(?:개\s*)?(검사|조건|시드|통과|매크로|게이트|묶음|그룹|참고문헌|테스트|주장|parts|회)"
)
HEX_TOKEN_RE = re.compile(r"\b[0-9a-f]{6,64}\b")

# Public, non-identifying formats only (path shapes, mail domains, phone formats).
# Owner-specific literals (name, phone digits, birth date, mail local part) are never
# hardcoded here; they live in the gitignored .thlab_private_patterns.txt file and are
# read only when it exists locally (see TH-Lab LESSONS_LEARNED L-129).
GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"


def load_private_patterns(*search_dirs) -> list:
    """Load <label><TAB><regex> lines from the local, gitignored pattern file, if present."""
    env = os.environ.get("THLAB_PRIVATE_PATTERNS")
    candidates = [env] if env else [os.path.join(d, PRIVATE_PATTERNS_FILE) for d in search_dirs]
    out = []
    seen = set()
    for path in candidates:
        if not path or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh.read().splitlines(), 1):
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                parts = line.split("\t", 1)
                if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                    raise ValueError("%s:%d: expected <label><TAB><regex>" % (path, lineno))
                label, rx = parts[0].strip(), parts[1].strip()
                try:
                    compiled = re.compile(rx)
                except re.error as exc:
                    raise ValueError("%s:%d: invalid regex (%s)" % (path, lineno, exc)) from exc
                if (label, rx) not in seen:
                    seen.add((label, rx))
                    out.append((label, compiled))
    return out


def privacy_patterns() -> list:
    return list(GENERAL_PRIVACY_PATTERNS) + load_private_patterns(
        ROOT, REPO, os.path.dirname(REPO))


def _truthy(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and bool(node.value)



def _is_zero_compare(node, op_type) -> bool:
    return (isinstance(node, ast.Compare) and len(node.ops) == 1
            and isinstance(node.ops[0], op_type)
            and isinstance(node.comparators[0], ast.Constant)
            and isinstance(node.comparators[0].value, (int, float))
            and not isinstance(node.comparators[0].value, bool)
            and node.comparators[0].value == 0)


def _is_tautological_placeholder(node) -> bool:
    """True for `f(...) > 0 or f(...) < 0` (audit m-11): it fails only at zero/NaN."""
    if not (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or)
            and len(node.values) == 2):
        return False
    a, b = node.values
    same = isinstance(a, ast.Compare) and isinstance(b, ast.Compare) \
        and ast.dump(a.left) == ast.dump(b.left)
    if not same:
        return False
    return ((_is_zero_compare(a, ast.Gt) and _is_zero_compare(b, ast.Lt))
            or (_is_zero_compare(a, ast.Lt) and _is_zero_compare(b, ast.Gt)))


def _vacuous_expr_reason(t) -> str | None:
    """Why an expression is a vacuous check condition (None when it is a real check)."""
    if _truthy(t):
        return "truthy constant"
    if isinstance(t, ast.BoolOp) and isinstance(t.op, ast.Or) and any(_truthy(v) for v in t.values):
        return "`... or <truthy constant>`"
    if isinstance(t, ast.IfExp) and (_truthy(t.body) or _truthy(t.orelse)):
        return "`... if <cond> else True` placeholder branch"
    return None


def check_vacuous_tests() -> list:
    """G1: vacuous assertions in tests/*.py AND placeholder checks in verifier scripts.

    Audit m-11: the old scan covered only tests/*.py, so a `g.check(True or ...)` or a
    `g.check(..., cond if interior else True)` in src/verify_theory.py passed every gate.
    """
    hits = []
    targets = []
    tdir = os.path.join(ROOT, "tests")
    if os.path.isdir(tdir):
        for fn in sorted(os.listdir(tdir)):
            if fn.startswith("test_") and fn.endswith(".py"):
                targets.append(os.path.join(tdir, fn))
    sdir = os.path.join(ROOT, "src")
    if os.path.isdir(sdir):
        for fn in sorted(os.listdir(sdir)):
            if fn.endswith(".py"):
                targets.append(os.path.join(sdir, fn))
    for path in targets:
        rel = os.path.relpath(path, ROOT)
        text = read(path)
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError as exc:
            hits.append("%s:%s: syntax error (%s)" % (rel, exc.lineno, exc.msg))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                why = _vacuous_expr_reason(node.test)
                if why:
                    hits.append("%s:%d: vacuous assertion (%s)" % (rel, node.lineno, why))
            elif isinstance(node, ast.Call):
                fname = ""
                if isinstance(node.func, ast.Attribute):
                    fname = node.func.attr
                elif isinstance(node.func, ast.Name):
                    fname = node.func.id
                if fname in ("assertTrue", "assert_", "check") and node.args:
                    why = _vacuous_expr_reason(node.args[0])
                    if why:
                        hits.append("%s:%d: vacuous %s call (%s)" % (rel, node.lineno, fname, why))
                # a check call for the verifier must carry at least a message argument
                if fname == "check" and isinstance(node.func, ast.Attribute) \
                        and rel.startswith(os.path.join("src", "")) and len(node.args) < 2:
                    hits.append("%s:%d: g.check without a message" % (rel, node.lineno))
        for node in ast.walk(tree):
            if isinstance(node, ast.BoolOp) and _is_tautological_placeholder(node):
                hits.append("%s:%d: tautological placeholder comparison (x > 0 or x < 0)"
                            % (rel, node.lineno))
    return hits


def check_manuscript_vs_index() -> list:
    errors = []
    mpath = os.path.join(ROOT, "manuscript_kr.md")
    ipath = os.path.join(REPO, "knowledge", "RESEARCH_INDEX.json")
    if not os.path.isfile(mpath):
        return errors
    if not os.path.isfile(ipath):
        return ["knowledge/RESEARCH_INDEX.json not found — cannot cross-check the manuscript status"]
    data = json.loads(read(ipath))
    rel_folder = os.path.relpath(ROOT, REPO).replace(os.sep, "/").rstrip("/")
    entry = None
    for st in data.get("studies", []):
        f = str(st.get("folder", "")).rstrip("/")
        if f == rel_folder or f.startswith(rel_folder + "/") or rel_folder.startswith(f + "/"):
            entry = st
            break
    if entry is None:
        return ["RESEARCH_INDEX.json has no entry for folder %s (add it before release)" % rel_folder]
    top_lines = []
    for line in read(mpath).splitlines():
        if line.startswith("## "):
            break
        top_lines.append(line)
    top = "\n".join(top_lines)
    flat = json.dumps(entry, ensure_ascii=False).lower()
    sid = entry.get("id", "?")
    flat_nc = flat.replace(",", "")
    for tok in HEX_TOKEN_RE.findall(top):
        if any(ch.isdigit() for ch in tok) and tok.lower() not in flat:
            errors.append("manuscript_kr.md: status SHA token '%s' not in RESEARCH_INDEX[%s]" % (tok, sid))
    for m in re.finditer(r"([0-9a-f]{4,})…([0-9a-f]{4,})", top):
        if m.group(1).lower() not in flat or m.group(2).lower() not in flat:
            errors.append("manuscript_kr.md: status SHA ellipsis '%s' not in RESEARCH_INDEX[%s]" % (m.group(0), sid))
    for num, unit in STATUS_METRIC_RE.findall(top):
        n = num.replace(",", "")
        if re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d.])", flat_nc) is None:
            errors.append("manuscript_kr.md: status metric '%s %s' not in RESEARCH_INDEX[%s]" % (num, unit, sid))
    return errors


def check_figures() -> list:
    errors = []
    fig_dir = os.path.join(ROOT, "figures")
    if not os.path.isdir(fig_dir):
        return errors
    pngs = sorted(f for f in os.listdir(fig_dir) if f.endswith(".png"))
    if not pngs:
        return errors
    names_fig = set(pngs)
    for name in pngs:
        if open(os.path.join(fig_dir, name), "rb").read(8) != b"\x89PNG\r\n\x1a\n":
            errors.append("figures/%s: not a PNG file" % name)
    mf = os.path.join(ROOT, "src", "make_figures.py")
    if not os.path.isfile(mf):
        errors.append("figures/*.png exist but make_figures.py is missing (not regenerable)")
    else:
        mf_text = read(mf)
        for name in pngs:
            if name not in mf_text and name[:-4] not in mf_text:
                errors.append("figures/%s: not named in make_figures.py (stale or manual figure)" % name)
        for name in sorted(set(re.findall(r"[A-Za-z0-9_\-]+\.png", mf_text))):
            if name not in names_fig:
                errors.append("make_figures.py writes '%s' but figures/%s is missing" % (name, name))
    lat = os.path.join(PAPER, "figures")
    if os.path.isdir(lat):
        lat_pngs = sorted(f for f in os.listdir(lat) if f.endswith(".png"))
        names_lat = set(lat_pngs)
        for name in sorted(names_fig - names_lat):
            errors.append("figures/%s has no copy in paper/figures/%s" % (name, name))
        for name in sorted(names_lat - names_fig):
            errors.append("paper/figures/%s has no source in figures/%s" % (name, name))
        for name in sorted(names_fig & names_lat):
            a = hashlib.sha256(open(os.path.join(fig_dir, name), "rb").read()).hexdigest()
            b = hashlib.sha256(open(os.path.join(lat, name), "rb").read()).hexdigest()
            if a != b:
                errors.append("figures/%s differs byte-wise from paper/figures/%s" % (name, name))
    return errors


def check_privacy() -> list:
    hits = []
    patterns = privacy_patterns()
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in sorted(fns):
            if fn == PRIVATE_PATTERNS_FILE:
                continue
            path = os.path.join(dp, fn)
            if os.path.splitext(fn)[1].lower() in SKIP_SUFFIX:
                continue
            try:
                data = open(path, "rb").read()
                if b"\x00" in data[:4096]:
                    continue
                text = data.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            rel = os.path.relpath(path, ROOT)
            for name, rx in patterns:
                m = rx.search(text)
                if m:
                    line_no = text.count("\n", 0, m.start()) + 1
                    hits.append("%s:%d: %s" % (rel, line_no, name))
    return hits


def static_pregate() -> Dict[str, list]:
    return {
        "G1_vacuous_tests": check_vacuous_tests(),
        "G2_manuscript_vs_index": check_manuscript_vs_index(),
        "G3_figures": check_figures(),
        "G4_privacy_paths": check_privacy(),
    }


def check_zip() -> list:
    """Read-only gate (L-140): reopen the package ZIP and compare every entry byte-wise."""
    import zipfile
    try:
        import build_package as bp
    except Exception as exc:                                      # noqa: BLE001
        return ["build_package.py unavailable: %r" % exc]
    zpath = os.path.join(ROOT, bp.ZIP_PATH.name)
    if not os.path.isfile(zpath):
        return ["package zip missing: %s" % os.path.basename(zpath)]
    issues: list = []
    try:
        with zipfile.ZipFile(zpath) as z:
            if z.testzip() is not None:
                issues.append("zip corrupt")
            names = z.namelist()
            if names != sorted(names):
                issues.append("zip entries not sorted")
            prefix = bp.PREFIX + "/"
            mapped = {}
            for n in names:
                if not n.startswith(prefix):
                    issues.append("zip entry outside prefix: %s" % n)
                    continue
                if "__pycache__" in n or ".pytest_cache" in n:
                    issues.append("cache entry in zip: %s" % n)
                mapped[n[len(prefix):]] = n
            expected = {p.relative_to(bp.ROOT).as_posix(): p for p in bp.collect()}
            for rel in sorted(expected):
                if rel not in mapped:
                    issues.append("missing from zip: %s" % rel)
                    continue
                if z.read(mapped[rel]) != expected[rel].read_bytes():
                    issues.append("zip entry differs byte-wise: %s" % rel)
            for rel in sorted(set(mapped) - set(expected)):
                issues.append("unexpected zip entry: %s" % rel)
    except Exception as exc:                                      # noqa: BLE001
        issues.append("zip unreadable: %s: %s" % (type(exc).__name__, exc))
    return issues


def main() -> int:
    as_json = "--json" in sys.argv
    try:
        res = json.loads(read(bt.RESULTS))
    except Exception as exc:                                      # noqa: BLE001
        msg = "results/race_results.json unreadable: %s: %s" % (type(exc).__name__, exc)
        if as_json:
            print(json.dumps({"verdict": "FAIL", "error": msg}, indent=1))
        else:
            print("[results] %s" % msg)
            print("VERDICT: FAIL")
        return 1
    report: Dict[str, object] = {}
    report["bibliography"] = bib_gate(live="--skip-bib-live" not in sys.argv)
    report["part_provenance"] = ex.provenance_problems()
    if res["meta"].get("code_sha256") != ex.code_sha256():
        report["part_provenance"].append(
            "results/race_results.json was merged by different code (re-run --force and --merge)")
    # Static pre-gates must inspect the files on disk BEFORE regenerate() rewrites them
    # in place; otherwise a tampered figure or table is restored first and G3 reports
    # nothing (independent audit m6).
    preg = static_pregate()
    report["static_pregate"] = preg
    report["static_pregate_findings"] = sum(len(v) for v in preg.values())
    zip_before = check_zip()
    report["regenerated_mismatches"] = regenerate()
    report["zip_identity"] = sorted(set(zip_before) | set(check_zip()))

    mac = parse_macros(read(os.path.join(PAPER, "macros.tex")))
    claims = json.loads(read(bt.CLAIMS))
    verif = json.loads(read(bt.VERIF))
    bib = json.loads(read(bt.BIBV)) if os.path.exists(bt.BIBV) else {}
    unresolved, value_mismatch = [], []
    for name, spec, fmt in claims:
        if name not in mac:
            unresolved.append("%s (missing from macros.tex)" % name)
            continue
        try:
            v = bt.resolve_key(res, verif, bib, spec)
        except Exception as e:                                  # noqa: BLE001
            unresolved.append("%s -> %s (%r)" % (name, spec, e))
            continue
        want = bt.fmt_val(v, fmt)
        if mac[name] != want:
            value_mismatch.append("%s: macro %s vs json %s (%s)" % (name, mac[name], want, spec))
    extra = sorted(set(mac) - {c[0] for c in claims})
    report["macro_count"] = len(mac)
    report["claim_count"] = len(claims)
    report["unclaimed_macros"] = extra
    report["unresolved_claims"] = unresolved
    report["value_mismatches"] = value_mismatch
    report["non_alpha_macro_names"] = sorted(k for k in mac if not k.isalpha())

    maintex = read(os.path.join(PAPER, "main.tex"))
    alltex = bt.tex_sources()
    used = set(re.findall(r"\\([A-Za-z]+)", alltex))
    report["unused_macros"] = sorted(k for k in mac if k not in used)
    report["undefined_macro_uses"] = sorted(
        k for k in used if k.startswith(MACRO_PREFIX) and k not in mac)
    # generated tables and figures must be exactly the ones the manuscript inputs (L-115)
    gen_tabs = sorted(n[:-4] for n in os.listdir(TABDIR) if n.endswith(".tex"))
    inc_tabs = sorted(set(re.findall(r"\\input\{tables/([A-Za-z0-9_]+)\}",
                                    "\n".join(l.split("%")[0] for l in maintex.splitlines()))))
    report["table_coverage"] = {"generated": gen_tabs, "included": inc_tabs,
                                "missing_input": sorted(set(gen_tabs) - set(inc_tabs)),
                                "missing_file": sorted(set(inc_tabs) - set(gen_tabs))}
    inc_figs = sorted(set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([A-Za-z0-9_]+)\.png\}", maintex)))
    gen_figs = sorted(n[:-4] for n in bt.FIG_NAMES)
    report["figure_coverage"] = {"generated": gen_figs, "included": inc_figs,
                                 "missing_include": sorted(set(gen_figs) - set(inc_figs)),
                                 "missing_file": sorted(set(inc_figs) - set(gen_figs))}

    txt, pages = pdf_text()
    txtn = normalize(txt)
    report["macros_missing_from_pdf"] = [k + "=" + v for k, v in mac.items()
                                         if k in used and normalize(v) not in txtn]
    values = {normalize(v) for v in mac.values()}
    prose = []
    for hit in prose_numbers(maintex):
        lit = hit.split(": ", 1)[1].split(" | ")[0]
        if normalize(lit) in values:
            continue
        prose.append(hit)
    report["prose_number_mismatches"] = prose
    typo = check_macro_digit_typos(mac)
    report["macro_digit_typos"] = typo
    report["pdf_pages"] = pages
    report["formula_status"] = fc.status(maintex)

    ok = (not report["regenerated_mismatches"] and not unresolved
          and not value_mismatch and not extra
          and not report["unused_macros"]
          and not report["undefined_macro_uses"]
          and not report["macros_missing_from_pdf"] and not typo
          and not report["non_alpha_macro_names"]
          and not report["prose_number_mismatches"]
          and report["formula_status"]["n_fail"] == 0
          and not report["bibliography"]["problems"]
          and not report["part_provenance"]
          and report["static_pregate_findings"] == 0
          and not report["zip_identity"]
          and not report["table_coverage"]["missing_input"]
          and not report["table_coverage"]["missing_file"]
          and not report["figure_coverage"]["missing_include"]
          and not report["figure_coverage"]["missing_file"])
    report["verdict"] = "PASS (0 mismatches)" if ok else "FAIL"
    if as_json:
        print(json.dumps(report, indent=1))
    else:
        print("regenerated tables/macros/figures changed: %d" % len(report["regenerated_mismatches"]))
        print("macros %d, claims %d, unclaimed %d" % (len(mac), len(claims), len(extra)))
        print("unresolved claims: %d" % len(unresolved))
        print("value mismatches: %d" % len(value_mismatch))
        print("macros not used: %d" % len(report["unused_macros"]))
        print("undefined macro uses: %d" % len(report["undefined_macro_uses"]))
        print("macros missing from PDF: %d" % len(report["macros_missing_from_pdf"]))
        print("macro/digit typos: %d" % len(typo))
        print("prose number mismatches: %d" % len(report["prose_number_mismatches"]))
        print("formula claims: %d checked, %d failed" % (
            report["formula_status"]["n_claims"], report["formula_status"]["n_fail"]))
        print("part provenance: %d problem(s)" % len(report["part_provenance"]))
        for item in report["part_provenance"][:40]:
            print("  [provenance] %s" % item)
        print("bibliography: %s, %s entries / %s cited, live re-run %s, problems %d" % (
            report["bibliography"].get("verdict"), report["bibliography"].get("n_entries"),
            report["bibliography"].get("n_cited"), report["bibliography"].get("live_check"),
            len(report["bibliography"]["problems"])))
        for item in report["bibliography"]["problems"]:
            print("  [bibliography] %s" % item)
        print("pdf pages: %d" % pages)
        print("table coverage: %d generated / %d included (missing input %d, missing file %d)" % (
            len(report["table_coverage"]["generated"]), len(report["table_coverage"]["included"]),
            len(report["table_coverage"]["missing_input"]), len(report["table_coverage"]["missing_file"])))
        print("figure coverage: %d generated / %d included (missing input %d, missing file %d)" % (
            len(report["figure_coverage"]["generated"]), len(report["figure_coverage"]["included"]),
            len(report["figure_coverage"]["missing_include"]), len(report["figure_coverage"]["missing_file"])))
        print("static pre-gates G1-G4 findings: %d" % report["static_pregate_findings"])
        print("zip byte-identity issues: %d" % len(report["zip_identity"]))
        for it in report["zip_identity"][:20]:
            print("  [zip] %s" % it)
        for g, items in preg.items():
            for it in items[:20]:
                print("  [%s] %s" % (g, it))
        for key in ("regenerated_mismatches", "unclaimed_macros", "unresolved_claims",
                    "value_mismatches", "unused_macros", "undefined_macro_uses",
                    "macros_missing_from_pdf", "macro_digit_typos", "non_alpha_macro_names",
                    "prose_number_mismatches"):
            for item in list(report.get(key, []))[:60]:
                print("  [%s] %s" % (key, item))
        for f in report["formula_status"]["fails"]:
            print("  [formula] %s: %s" % (f["label"], f["detail"]))
        print("VERDICT:", report["verdict"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
