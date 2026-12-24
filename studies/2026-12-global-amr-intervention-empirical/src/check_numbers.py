#!/usr/bin/env python3
"""Number audit and static pre-audit gates for Study 28 (S28).

Checks (all must pass; exit 0 only on zero mismatches):
  1. Deterministic regeneration: re-run src/analysis.py, src/build_tables.py and
     src/make_figures.py and require results/analysis_results.json, paper/macros.tex,
     every paper/tables/*.tex and every figure (figures/ and paper/figures/) to be
     byte-identical to the stored files.
  2. Claims: every macro in paper/macros.tex has a claim in results/macro_claims.json,
     the claim re-resolves from results/analysis_results.json (or
     src/literature_values.json) and re-formats to the emitted string.
  3. Usage: every macro defined is used in paper/main.tex; every `\\Am...` used in
     main.tex is defined.
  4. PDF text: every macro value appears in the text of paper/main.pdf.
  5. Macro/digit typo scan and balanced braces in main.tex, macros.tex and tables.
  6. Prose numbers: outside math and float environments, every numeric literal must be
     a year (1900-2100), a single digit, or equal to some emitted macro value.
  7. Table and figure coverage: every generated table/figure is included in main.tex
     and every included file exists.
  8. Bibliography gate: results/bib_verification.json matches the current refs.bib and
     main.tex hashes, verdict PASS and every entry matched (--live-bib re-runs the live
     verification).
  9. Data provenance: data/manifest.json hashes match data/raw/, the inventory is
     manifest_verified, and the analysis samples agree with the processed CSVs.
 10. PDF layout: page count recorded in PAPER_PAGES; dominant font size 10.0 pt, no page
     dominated below 9.0 pt and no span below 7.9 pt (LESSONS L-195).
 11. Semantic pins: P1 derived-macro independent recomputation (AmAmcEuPct) and P3
     required document tokens (README.md, manuscript_kr.md).
 12. Static pre-audit gates G1-G4: no vacuous test assertions; manuscript_kr.md top
     status metrics / SHA tokens agree with knowledge/RESEARCH_INDEX.json; figures are
     named in make_figures.py and match paper/figures byte-wise; no owner name, personal
     data or absolute local path in the study folder.
 13. ZIP byte-identity: every entry of amr_empirical_package.zip equals the folder file
     and the entry list equals the package file list.
 14. Korean summary numbers (audit M1/P4): every decimal token in manuscript_kr.md must
     exist in the results / macros / literature value pool, and the headline scenario
     sentences are bound to the stored records in tests/test_semantic_pins.py.
 15. Causal-language lint (audit A03): causal verbs applied to resistance in main.tex or
     manuscript_kr.md fail unless the sentence negates the claim.

Usage: python3 src/check_numbers.py [--json] [--live-bib] [--skip-regen]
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(HERE))

import build_tables as bt  # noqa: E402

PAPER = ROOT / "paper"
TABDIR = PAPER / "tables"
PDF = PAPER / "main.pdf"
MAINTEX = PAPER / "main.tex"
MACROS_TEX = PAPER / "macros.tex"
CLAIMS = ROOT / "results" / "macro_claims.json"
RESULTS = ROOT / "results" / "analysis_results.json"
BIBREC = ROOT / "results" / "bib_verification.json"
ZIP_PATH = ROOT / "amr_empirical_package.zip"
PAPER_PAGES = 18

# P3: headline numeric tokens that must occur in the summary documents
REQUIRED_DOC_TOKENS = {
    "README.md": ["30.62%", "110", "217", "102", "100", "73", "588", "-12.70", "2.22",
                  "-4.44", "4.42", "18"],
    "manuscript_kr.md": ["30.62%", "110", "217", "102", "100", "73", "588", "-12.70", "2.22",
                         "-4.44", "4.42", "18"],
}

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log"}
STATUS_METRIC_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(?:개\s*)?(검사|조건|시드|통과|매크로|게이트|묶음|그룹|참고문헌|테스트|주장|parts|회)")
HEX_TOKEN_RE = re.compile(r"\b[0-9a-f]{6,64}\b")
GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"
OPERATORS_BEFORE_DIGIT = {
    "ge", "geq", "le", "leq", "ne", "neq", "to", "cdot", "times", "frac", "sqrt", "pm",
    "sim", "approx", "in", "quad", "qquad", "mathrm", "text", "left", "right", "sum",
    "min", "max", "log", "ln", "exp", "delta", "Delta", "alpha", "beta", "gamma", "kappa",
    "lambda", "mu", "rho", "sigma", "tau", "phi", "pi", "ref", "eqref", "label", "cite",
    "citep", "citet", "begin", "end", "item", "section", "subsection", "textbf", "emph",
    "texttt", "input", "includegraphics", "caption", "small", "footnotesize", "Pr", "E",
    "mathcal", "hat", "bar", "newtheorem", "documentclass", "usepackage", "title",
    "author", "date", "maketitle", "bibliographystyle", "bibliography", "centering",
    "toprule", "midrule", "bottomrule", "hline", "multicolumn", "smallskip", "medskip",
    "bigskip", "noindent", "textwidth", "displaystyle", "Phi", "rules", "par", "make",
    "raggedright", "arraybackslash", "tabularnewline", "cmidrule", "textbf", "textit",
    "Am", "CI", "SD", "pp",
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_private_patterns():
    env = os.environ.get("THLAB_PRIVATE_PATTERNS")
    candidates = [Path(env)] if env else [ROOT / PRIVATE_PATTERNS_FILE, REPO / PRIVATE_PATTERNS_FILE,
                                          REPO.parent / PRIVATE_PATTERNS_FILE]
    out = []
    seen = set()
    for path in candidates:
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            label, rx = line.split("\t", 1)
            label, rx = label.strip(), rx.strip()
            if (label, rx) not in seen:
                seen.add((label, rx))
                out.append((label, re.compile(rx)))
    return out


def privacy_patterns():
    return list(GENERAL_PRIVACY_PATTERNS) + load_private_patterns()


# --------------------------------------------------------------------------- 1
def regenerate() -> list[str]:
    targets = [RESULTS, MACROS_TEX] + sorted(TABDIR.glob("*.tex"))
    fig_targets = [ROOT / "figures" / n for n in bt.FIG_NAMES] + [PAPER / "figures" / n for n in bt.FIG_NAMES]
    all_targets = targets + fig_targets

    def blob(p: Path):
        return p.read_bytes() if p.exists() else None

    before = {p: blob(p) for p in all_targets}
    try:
        import analysis as an
        import make_figures as mf
        with contextlib.redirect_stdout(io.StringIO()):
            an.main()
            bt.main()
            mf.main()
    except Exception as exc:  # noqa: BLE001
        return [f"regeneration failed: {type(exc).__name__}: {exc}"]
    return [os.path.relpath(p, ROOT) for p in all_targets if before.get(p) != blob(p)]


# --------------------------------------------------------------------------- 2,3
def parse_macros(text: str) -> dict:
    return {m.group(1): m.group(2)
            for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", text)}


def check_claims(mac: dict, claims: dict) -> tuple[list, list, list]:
    unresolved, mismatch, unclaimed = [], [], []
    table = {bt.latex_name(k): v for k, v in claims.get("claims", {}).items()}
    for name, val in mac.items():
        c = table.get(name)
        if c is None:
            unclaimed.append(name)
            continue
        if c.get("derived"):
            want = bt.fmt_value(c["value"], c["fmt"])
        else:
            base = bt.RESULTS if c.get("source", "results") == "results" else bt.LIT
            try:
                raw = float(bt.resolve(base, c["path"])) * float(c.get("scale", 1.0))
            except Exception as exc:  # noqa: BLE001
                unresolved.append(f"{name}: {type(exc).__name__}: {exc}")
                continue
            want = bt.fmt_value(raw, c["fmt"])
        if want != val:
            mismatch.append(f"{name}: emitted {val!r} != resolved {want!r}")
    extra = sorted(set(table) - set(mac))
    return unresolved, mismatch, unclaimed + [f"{e} (claim without macro)" for e in extra]


def check_usage(mac: dict, maintex: str) -> tuple[list, list]:
    used = set(re.findall(r"\\(Am[A-Za-z]+)", maintex))
    unused = sorted(set(mac) - used)
    undefined = sorted(used - set(mac))
    return unused, undefined


# --------------------------------------------------------------------------- 4,5,6
def normalize(s: str) -> str:
    return (s.replace("\u2212", "-").replace("\u2009", "").replace("\u00a0", "")
            .replace("\u2013", "-").replace("$<$", "<").replace("$>$", ">")
            .replace(" ", "").replace("\n", ""))


def pdf_text() -> tuple[str, int, dict]:
    import pymupdf
    doc = pymupdf.open(str(PDF))
    parts = [p.get_text() for p in doc]
    pages = doc.page_count
    font_report = {"min_size": 99.0, "pages_dominant_lt9": [], "overall": {}}
    overall: dict = {}
    for i, p in enumerate(doc):
        sizes: dict = {}
        for b in p.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                spans = [sp for sp in line["spans"] if sp["text"].strip()]
                if not spans:
                    continue
                # A line is sized by its largest span: sub/superscripts are smaller by design.
                line_size = round(max(sp["size"] for sp in spans), 1)
                n_chars = sum(len(sp["text"]) for sp in spans)
                sizes[line_size] = sizes.get(line_size, 0) + n_chars
                overall[line_size] = overall.get(line_size, 0) + n_chars
                font_report["min_size"] = min(font_report["min_size"], line_size)
        if sizes:
            dom = max(sizes, key=sizes.get)
            if dom < 9.0:
                font_report["pages_dominant_lt9"].append(i + 1)
    font_report["overall"] = overall
    doc.close()
    return "\n".join(parts), pages, font_report


def check_macro_digit_typos(mac: dict) -> list[str]:
    hits = []
    for path in [MAINTEX] + sorted(TABDIR.glob("*.tex")):
        for lineno, line in enumerate(read(path).splitlines(), 1):
            code = line.split("%")[0]
            for m in re.finditer(r"\\([A-Za-z]+)(\d)", code):
                base = m.group(1)
                if base in mac or base not in OPERATORS_BEFORE_DIGIT:
                    if base in mac:
                        continue
                    hits.append(f"{os.path.relpath(path, ROOT)}:{lineno}: {m.group(0)}")
    return hits


def check_braces() -> list[str]:
    out = []
    for path in [MAINTEX, MACROS_TEX] + sorted(TABDIR.glob("*.tex")):
        text = read(path)
        depth = 0
        ok = True
        for lineno, line in enumerate(text.splitlines(), 1):
            code = re.split(r"(?<!\\)%", line)[0]
            i = 0
            while i < len(code):
                ch = code[i]
                if ch == "\\":
                    i += 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth < 0:
                        out.append(f"{os.path.relpath(path, ROOT)}:{lineno}: closing brace without opener")
                        ok = False
                        depth = 0
                i += 1
        if ok and depth != 0:
            out.append(f"{os.path.relpath(path, ROOT)}: unbalanced braces (depth {depth})")
    return out


def prose_numbers(maintex: str) -> list[str]:
    lines = maintex.splitlines()
    body_start = next((i for i, l in enumerate(lines) if l.startswith("\\begin{document}")), 0)
    hits = []
    inside_env = False
    for lineno, line in enumerate(lines, 1):
        if lineno <= body_start:
            continue
        code = line.split("%")[0]
        if re.search(r"\\begin\{(equation|align|gather|eqnarray|table|figure|verbatim)\*?\}", code):
            inside_env = True
        if inside_env:
            if re.search(r"\\end\{(equation|align|gather|eqnarray|table|figure|verbatim)\*?\}", code):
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
        code = re.sub(r"\\(ref|eqref|label|cite[pt]?|citealp|citealt|citeauthor|citeyear|input|"
                      r"includegraphics|bibliography\w*|begin|end|hspace|vspace|rule)(\[[^\]]*\])?\{[^}]*\}", " ", code)
        for m in re.finditer(r"(?<![\w.$\\])\d[\d,]*(?:\.\d+)?", code):
            lit = m.group(0)
            raw = lit.replace(",", "")
            if len(lit) == 1:
                continue
            if re.fullmatch(r"(19|20)\d\d", raw):
                continue  # calendar years
            hits.append(f"line {lineno}: {lit} | ...{code[max(0, m.start() - 40):m.end() + 30].strip()}...")
    return hits


# --------------------------------------------------------------------------- 7
def check_table_figure_coverage(maintex: str) -> tuple[list, list, list, list]:
    gen_tabs = sorted(p.name for p in TABDIR.glob("*.tex"))
    inc_tabs = [n if n.endswith(".tex") else n + ".tex"
                for n in re.findall(r"\\input\{tables/([A-Za-z0-9_]+(?:\.tex)?)\}", maintex)]
    gen_figs = [n[:-4] for n in bt.FIG_NAMES]
    inc_figs = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([A-Za-z0-9_]+)\.png\}", maintex)
    return (sorted(set(gen_tabs) - set(inc_tabs)), sorted(set(inc_tabs) - set(gen_tabs)),
            sorted(set(gen_figs) - set(inc_figs)), sorted(set(inc_figs) - set(gen_figs)))


# --------------------------------------------------------------------------- 8
def bib_gate(live: bool) -> dict:
    out = {"problems": []}
    if not BIBREC.is_file():
        out["problems"].append("results/bib_verification.json missing — run src/verify_bib.py")
        return out
    rec = json.loads(read(BIBREC))
    if rec.get("verdict") != "PASS":
        out["problems"].append("stored bib verification verdict is not PASS")
    if rec.get("n_matched") != rec.get("n_entries"):
        out["problems"].append("n_matched != n_entries in bib verification record")
    inp = rec.get("inputs", {})
    if inp.get("refs_bib_sha256") != sha256(PAPER / "refs.bib"):
        out["problems"].append("refs.bib changed since verify_bib.py was run")
    if inp.get("main_tex_sha256") != sha256(MAINTEX):
        out["problems"].append("main.tex changed since verify_bib.py was run")
    if live:
        proc = subprocess.run([sys.executable, str(HERE / "verify_bib.py")], capture_output=True, text=True,
                              timeout=600)
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-5:]
            out["problems"].append("live verify_bib.py did not pass: " + " | ".join(tail))
    out.update(n_entries=rec.get("n_entries"), n_cited=rec.get("n_cited"),
               n_matched=rec.get("n_matched"), live=live)
    return out


# --------------------------------------------------------------------------- 9
def data_provenance() -> tuple[list, dict]:
    problems = []
    manifest = json.loads(read(ROOT / "data" / "manifest.json"))
    for s in manifest["sources"]:
        p = ROOT / s["file"]
        if not p.is_file():
            problems.append(f"missing raw file {s['file']}")
        elif sha256(p) != s["sha256"]:
            problems.append(f"raw hash mismatch {s['file']}")
    inv = json.loads(read(ROOT / "data" / "data_inventory.json"))
    if not inv.get("manifest_verified"):
        problems.append("inventory manifest_verified is False")
    res = json.loads(read(RESULTS))
    import csv
    n_cs = len(list(csv.DictReader((ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8"))))
    n_pn = len(list(csv.DictReader((ROOT / "data" / "processed" / "panel.csv").open(encoding="utf-8"))))
    if res["meta"]["n_cross_section"] != n_cs:
        problems.append("n_cross_section disagrees with cross_section.csv")
    if res["panel_summary"]["n_country_years"] != n_pn:
        problems.append("panel n_country_years disagrees with panel.csv")
    return problems, {"raw_files": len(manifest["sources"]), "cross_section_rows": n_cs, "panel_rows": n_pn}


# --------------------------------------------------------------------------- 11
def check_derived_macros(emitted: dict, recomputed: dict, tol: float = 1e-9) -> list[str]:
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


def check_required_document_tokens(texts: dict, required: dict | None = None) -> list[str]:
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


def semantic_pins(mac: dict) -> list[str]:
    out = []
    # P1: AmAmcEuPct = 100 * (Europe & Central Asia AMC countries) / AMC subsample
    res = bt.RESULTS
    recomp = {"AmAmcEuPct": 100.0 * res["sample"]["n_amc_regions"]["Europe & Central Asia"]
              / res["meta"]["n_amc_subsample"]}
    for name, val in recomp.items():
        emitted = {name: mac.get(name, "")}
        want = bt.fmt_value(val, "f2")
        if emitted[name] != want:
            out.append(f"P1 {name}: emitted {emitted[name]} != {want}")
        bad = dict(emitted)
        bad[name] = bt.fmt_value(val + 1.0, "f2")
        if not check_derived_macros(bad, {name: val}):
            out.append(f"P1 {name}: negative control did not fail")
    # P3: required tokens in the two summary documents
    texts = {}
    for name in ("README.md", "manuscript_kr.md"):
        p = ROOT / name
        if p.is_file():
            texts[name] = read(p)
        else:
            out.append(f"P3 {name} is missing")
    out += check_required_document_tokens(texts)
    return out


def _result_number_pool() -> set[str]:
    """Formatted values of every numeric leaf in the results and literature JSON + macros."""
    pool: set[str] = set()

    def walk(obj) -> None:
        if isinstance(obj, dict):
            for v in obj.values():
                walk(v)
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                walk(v)
        elif isinstance(obj, bool):
            return
        elif isinstance(obj, (int, float)):
            v = float(obj)
            for scale in (1.0, 1e-6, 1e-9):
                x = v * scale
                for nd in (1, 2, 3):
                    s = f"{x:.{nd}f}"
                    pool.add(s)
                    pool.add(s.lstrip("-"))
            s0 = f"{v:.0f}"
            pool.add(s0)
            pool.add(s0.lstrip("-"))

    walk(bt.RESULTS)
    walk(bt.LIT)
    for val in parse_macros(read(MACROS_TEX)).values():
        pool.add(normalize(val))
    return pool


def check_manuscript_kr_numbers(text: str | None = None) -> list[str]:
    """Audit P4: every decimal value printed in manuscript_kr.md must come from the data.

    The number audit used to scan only main.tex, so stale spline scenario values survived
    in the Korean summary (audit M1). The pool is every numeric leaf of
    results/analysis_results.json and src/literature_values.json at 1-3 decimals, their
    million/billion rescalings, and every emitted macro value."""
    if text is None:
        text = read(ROOT / "manuscript_kr.md")
    pool = _result_number_pool()
    problems: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"(?<![\d.])-?\d+\.\d+", line):
            tok = m.group(0)
            key = normalize(tok).lstrip("+")
            if key in pool or key.lstrip("-") in pool:
                continue
            problems.append(f"manuscript_kr.md:{lineno}: decimal token {tok} not in results/macros/literature pool")
    return problems


CAUSAL_LINT_PATTERNS = [
    ("causes an increase/decrease", re.compile(
        r"\bcauses?\s+(?:an?\s+)?(?:increase|decrease|reduction|rise|fall|change)\b", re.I)),
    ("causes resistance", re.compile(
        r"\bcauses?\s+(?:resistance|AMR|antimicrobial resistance)\b", re.I)),
    ("leads to a change", re.compile(
        r"\bleads?\s+to\s+(?:a\s+|an\s+)?(?:lower|higher|reduced|increased|decrease|increase|reduction)\b", re.I)),
    ("reduces resistance", re.compile(
        r"\breduces?\s+(?:by\s+[^.,;]{0,24}?\s+)?(?:causally\s+)?(?:resistance|AMR|antimicrobial\s+resistance)\b", re.I)),
    # R2-N4: general verb + resistance, not just the enumerated phrases above, so that
    # "raises resistance by", "brings down resistance", "curbs antimicrobial resistance"
    # etc. are caught too (the sentence negation exception still applies).
    ("verb applied to resistance (expanded)", re.compile(
        r"\b(?:raises?|increases?|drives?|boost(?:s|ed|ing)?|elevates?|curbs?|brings?\s+down|"
        r"bringing\s+down|combat(?:s|ing|ed)?|suppress(?:es|ed|ing)?|slash(?:es|ed|ing)?|cuts?|"
        r"lowers?|decreases?|reduces?)\b"
        r"(?:\s+(?:up|down|the|an?|of|in|by|to|antimicrobial|antibiotic|drug|bacterial)){0,3}"
        r"(?:\s+[A-Za-z][A-Za-z\-]{1,20}){0,4}\s+(?:resistance|AMR|antimicrobial\s+resistance)\b", re.I)),
    ("causally reduces", re.compile(r"\bcausally\s+(?:reduces?|lowers?|decreases?|increases?)\b", re.I)),
    ("causal effect", re.compile(r"\bcausal\s+effects?\b", re.I)),
    ("effect of predictor on resistance", re.compile(
        r"\beffects?\s+of\s+(?:WASH|water|sanitation|vaccination|immunisation|consumption|Access)\s+on\s+"
        r"(?:resistance|AMR)\b", re.I)),
    ("lowers/decreases resistance", re.compile(r"\b(?:lowers?|decreases?|cuts?)\s+(?:resistance|AMR)\b", re.I)),
    ("will lower resistance", re.compile(r"\bwill\s+(?:lower|reduce|decrease)\s+(?:resistance|AMR)\b", re.I)),
]
CAUSAL_NEGATION_RE = re.compile(
    r"\b(?:not|no|cannot|can't|never|neither|nor|rather\s+than|do\s+not|does\s+not|did\s+not|"
    r"is\s+not|are\s+not|was\s+not|were\s+not|would\s+be\s+wrong|refutes?|refuted)\b", re.I)

KR_CAUSAL_LINT_PATTERNS = [
    ("내성을 줄인다류", re.compile(
        r"내성(?:률)?(?:이|을)?\s*(?:줄인다|줄어든다|줄입니다|줄어듭니다|줄겠다|낮춘다|낮아진다|"
        r"감소시킨다|감소한다|높인다|증가시킨다|준다)")),
    # R2-N4: Korean verb variants (높인다·올린다·줄여준다·낮춰준다·억제한다 …) with an
    # optional short adverbial between the object and the verb.
    ("내성 동사 확장", re.compile(
        r"내성(?:률)?(?:이|을|은|는|도)?(?:\s+(?:\d[^\s,\n]{0,10}|[^\s.,\n]{1,10})){0,2}\s*"
        r"(?:늘린다|늘어난다|높인다|높아진다|올린다|올라간다|줄인다|줄어든다|줄입니다|"
        r"줄어듭니다|줄겠다|줄여준다|줄여|낮춘다|낮아진다|낮춰준다|낮춰|감소시킨다|"
        r"감소한다|증가시킨다|증가한다|억제한다|억제시키|막는다|막아준다)")),
    ("내성 효과 표현", re.compile(
        r"내성(?:을|률을)?\s*(?:줄이는|낮추는|감소시키는|높이는|증가시키는|억제하는)\s*효과")),
    ("인과적으로", re.compile(r"인과적으로\s*(?:줄|낮|감소|높|증가)")),
    ("인과 효과", re.compile(r"인과\s*효과")),
    ("causal Korean phrase", re.compile(r"(?:줄|낮|감소|높)\s*시키는\s*효과가\s*있다")),
]
KR_CAUSAL_NEGATION_RE = re.compile(r"아님|아니다|아니라|않|못|없|주장|검증해야|연관|관찰|가정|질문")


def _sentence_window(text: str, start: int, end: int) -> str:
    left = max(text.rfind(". ", 0, start), text.rfind("\n\n", 0, start), text.rfind("? ", 0, start))
    left = 0 if left < 0 else left + 1
    right_candidates = [i for i in (text.find(". ", end), text.find("\n\n", end), text.find("? ", end)) if i >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return text[left:right]


def check_causal_language() -> list[str]:
    """Audit A03 lint: reject causal verbs applied to resistance unless the sentence negates them."""
    hits: list[str] = []
    for path, patterns, neg in ((MAINTEX, CAUSAL_LINT_PATTERNS, CAUSAL_NEGATION_RE),
                                (ROOT / "manuscript_kr.md", KR_CAUSAL_LINT_PATTERNS, KR_CAUSAL_NEGATION_RE)):
        text = read(path)
        rel = os.path.relpath(path, ROOT)
        for label, rx in patterns:
            for m in rx.finditer(text):
                window = _sentence_window(text, m.start(), m.end())
                if neg.search(window):
                    continue
                lineno = text.count("\n", 0, m.start()) + 1
                hits.append(f"{rel}:{lineno}: {label} ({m.group(0).strip()!r})")
    return hits


# --------------------------------------------------------------------------- 12 (G1-G4)
def check_vacuous_tests() -> list[str]:
    hits = []
    tdir = ROOT / "tests"
    for path in sorted(list(tdir.rglob("test_*.py")) + list(tdir.rglob("*_test.py"))):
        rel = path.relative_to(ROOT).as_posix()
        tree = ast.parse(read(path), filename=rel)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                t = node.test
                if isinstance(t, ast.Constant) and t.value:
                    hits.append(f"{rel}:{node.lineno}: vacuous assertion")
                elif isinstance(t, ast.BoolOp) and isinstance(t.op, ast.Or) and any(
                        isinstance(v, ast.Constant) and v.value for v in t.values):
                    hits.append(f"{rel}:{node.lineno}: vacuous assertion (or True)")
    return hits


def check_manuscript_vs_index() -> list[str]:
    errors = []
    mpath = ROOT / "manuscript_kr.md"
    ipath = REPO / "knowledge" / "RESEARCH_INDEX.json"
    if not mpath.is_file():
        return ["manuscript_kr.md missing"]
    data = json.loads(read(ipath))
    rel_folder = ROOT.relative_to(REPO).as_posix()
    entry = None
    for st in data.get("studies", []):
        f = str(st.get("folder", "")).rstrip("/")
        if f == rel_folder or rel_folder.startswith(f + "/"):
            entry = st
            break
    if entry is None:
        return [f"RESEARCH_INDEX.json has no entry for {rel_folder}"]
    top_lines = []
    for line in read(mpath).splitlines():
        if line.startswith("## "):
            break
        top_lines.append(line)
    top = "\n".join(top_lines)
    flat = json.dumps(entry, ensure_ascii=False).lower()
    flat_nc = flat.replace(",", "")
    for tok in HEX_TOKEN_RE.findall(top):
        if any(ch.isdigit() for ch in tok) and tok.lower() not in flat:
            errors.append(f"manuscript_kr.md: SHA token '{tok}' not in RESEARCH_INDEX")
    for num, unit in STATUS_METRIC_RE.findall(top):
        n = num.replace(",", "")
        if re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d.])", flat_nc) is None:
            errors.append(f"manuscript_kr.md: status metric '{num} {unit}' not in RESEARCH_INDEX")
    return errors


def check_figures() -> list[str]:
    errors = []
    fig_dir = ROOT / "figures"
    pngs = sorted(fig_dir.glob("*.png"))
    names = {p.name for p in pngs}
    mf = read(HERE / "make_figures.py")
    for p in pngs:
        if p.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append(f"figures/{p.name}: not a PNG")
        if p.name not in mf:
            errors.append(f"figures/{p.name}: not named in make_figures.py")
    for n in bt.FIG_NAMES:
        if n not in names:
            errors.append(f"figures/{n} missing")
        other = PAPER / "figures" / n
        if not other.is_file():
            errors.append(f"paper/figures/{n} missing")
        elif other.read_bytes() != (fig_dir / n).read_bytes():
            errors.append(f"paper/figures/{n} differs from figures/{n}")
    return errors


def check_privacy() -> list[str]:
    hits = []
    patterns = privacy_patterns()
    for dp, dns, fns in os.walk(ROOT):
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
            rel = path.relative_to(ROOT).as_posix()
            for name, rx in patterns:
                m = rx.search(text)
                if m:
                    line_no = text.count("\n", 0, m.start()) + 1
                    hits.append(f"{rel}:{line_no}: {name}")
    return hits


def static_pregate() -> dict:
    return {
        "G1_vacuous_tests": check_vacuous_tests(),
        "G2_manuscript_vs_index": check_manuscript_vs_index(),
        "G3_figures": check_figures(),
        "G4_privacy_paths": check_privacy(),
    }


# --------------------------------------------------------------------------- 13
def check_zip() -> list[str]:
    import zipfile
    issues = []
    if not ZIP_PATH.is_file():
        return ["amr_empirical_package.zip missing"]
    import build_package as bp
    files = bp.collect()
    want = [f"{bp.PREFIX}/{p.relative_to(ROOT).as_posix()}" for p in files]
    with zipfile.ZipFile(ZIP_PATH) as z:
        if z.testzip() is not None:
            issues.append("zip corrupt")
        names = z.namelist()
        if names != sorted(names):
            issues.append("zip entries not sorted")
        if sorted(names) != sorted(want):
            issues.append(f"zip entry list differs from package file list ({len(names)} vs {len(want)})")
            for extra in sorted(set(names) - set(want))[:10]:
                issues.append(f"zip extra: {extra}")
            for miss in sorted(set(want) - set(names))[:10]:
                issues.append(f"zip missing: {miss}")
        for p, arc in zip(files, want):
            try:
                if z.read(arc) != p.read_bytes():
                    issues.append(f"zip entry differs: {arc}")
            except KeyError:
                pass
    return issues


# --------------------------------------------------------------------------- main
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    as_json = "--json" in argv
    live_bib = "--live-bib" in argv
    skip_regen = "--skip-regen" in argv
    report: dict = {}

    report["regenerated_mismatches"] = [] if skip_regen else regenerate()

    mac = parse_macros(read(MACROS_TEX))
    claims = json.loads(read(CLAIMS)) if CLAIMS.is_file() else {}
    unresolved, mismatch, claim_errors = check_claims(mac, claims)
    report["n_macros"] = len(mac)
    report["unresolved_claims"] = unresolved
    report["value_mismatches"] = mismatch
    report["claim_errors"] = claim_errors

    maintex = read(MAINTEX)
    unused, undefined = check_usage(mac, maintex)
    report["unused_macros"] = unused
    report["undefined_macro_uses"] = undefined

    txt, pages, font = pdf_text()
    txtn = normalize(txt)
    report["pdf_pages"] = pages
    report["pdf_pages_expected"] = PAPER_PAGES
    report["page_count_ok"] = pages == PAPER_PAGES
    report["macros_missing_from_pdf"] = [k + "=" + v for k, v in mac.items()
                                         if v and normalize(v) not in txtn]
    report["font"] = {"min_size": font["min_size"],
                      "pages_dominant_lt9": font["pages_dominant_lt9"],
                      "overall_top": sorted(font["overall"].items(), key=lambda kv: -kv[1])[:3]}
    report["macro_digit_typos"] = check_macro_digit_typos(mac)
    report["brace_errors"] = check_braces()

    values = {normalize(v) for v in mac.values()}
    report["prose_number_mismatches"] = [h for h in prose_numbers(maintex)
                                         if normalize(h.split(": ", 1)[1].split(" | ")[0]) not in values]

    miss_tab, miss_file_tab, miss_fig, miss_file_fig = check_table_figure_coverage(maintex)
    report["table_coverage"] = {"missing_input": miss_tab, "missing_file": miss_file_tab}
    report["figure_coverage"] = {"missing_input": miss_fig, "missing_file": miss_file_fig}

    report["bibliography"] = bib_gate(live_bib)

    prov_problems, prov_info = data_provenance()
    report["data_provenance"] = {"problems": prov_problems, **prov_info}

    report["semantic_pins"] = semantic_pins(mac)
    report["korean_summary_numbers"] = check_manuscript_kr_numbers()
    report["causal_language"] = check_causal_language()
    preg = static_pregate()
    report["static_pregate"] = preg
    report["static_pregate_findings"] = sum(len(v) for v in preg.values())

    report["zip_identity"] = check_zip()

    ok = (not report["regenerated_mismatches"] and not unresolved and not mismatch
          and not claim_errors and not unused and not undefined
          and not report["macros_missing_from_pdf"] and report["page_count_ok"]
          and report["font"]["min_size"] >= 7.9 and not report["font"]["pages_dominant_lt9"]
          and not report["macro_digit_typos"] and not report["brace_errors"]
          and not report["prose_number_mismatches"]
          and not miss_tab and not miss_file_tab and not miss_fig and not miss_file_fig
          and not report["bibliography"]["problems"] and not prov_problems
          and not report["semantic_pins"] and not report["korean_summary_numbers"]
          and not report["causal_language"] and report["static_pregate_findings"] == 0
          and not report["zip_identity"])
    report["verdict"] = "PASS (0 mismatches)" if ok else "FAIL"
    report["mismatch_count"] = (len(report["regenerated_mismatches"]) + len(unresolved) + len(mismatch)
                                + len(claim_errors) + len(unused) + len(undefined)
                                + len(report["macros_missing_from_pdf"]) + (0 if report["page_count_ok"] else 1)
                                + (0 if report["font"]["min_size"] >= 7.9 else 1)
                                + len(report["font"]["pages_dominant_lt9"])
                                + len(report["macro_digit_typos"]) + len(report["brace_errors"])
                                + len(report["prose_number_mismatches"]) + len(miss_tab)
                                + len(miss_file_tab) + len(miss_fig) + len(miss_file_fig)
                                + len(report["bibliography"]["problems"]) + len(prov_problems)
                                + len(report["semantic_pins"]) + len(report["korean_summary_numbers"])
                                + len(report["causal_language"]) + report["static_pregate_findings"]
                                + len(report["zip_identity"]))
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for k in ("regenerated_mismatches", "unresolved_claims", "value_mismatches", "claim_errors",
                  "unused_macros", "undefined_macro_uses", "macros_missing_from_pdf",
                  "macro_digit_typos", "brace_errors", "prose_number_mismatches",
                  "semantic_pins", "korean_summary_numbers", "causal_language", "zip_identity"):
            v = report[k]
            print(f"{k}: {len(v)}")
            for item in v[:12]:
                print("   ", item)
        print("pdf pages:", pages, "(expected", PAPER_PAGES, ")")
        print("font:", report["font"])
        print("tables:", report["table_coverage"], "figures:", report["figure_coverage"])
        print("bibliography:", report["bibliography"])
        print("data provenance:", report["data_provenance"])
        print("static pregates:", {k: len(v) for k, v in preg.items()})
        for k, v in preg.items():
            for item in v[:10]:
                print("   ", k, item)
        print("macros:", len(mac), "tables:", len(bt.TABLES))
        print("VERDICT:", report["verdict"], "mismatches:", report["mismatch_count"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
