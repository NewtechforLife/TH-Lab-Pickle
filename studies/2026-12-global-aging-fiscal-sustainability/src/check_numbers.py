#!/usr/bin/env python3
"""Number audit and static pre-audit gates for Study 29 (S29).

Checks (all must pass; exit 0 only on zero mismatches):
  1. Deterministic regeneration: re-run src/analysis.py, src/build_tables.py and
     src/make_figures.py and require results/analysis_results.json, paper/macros.tex,
     every paper/tables/*.tex and every figure (figures/ and paper/figures/) to be
     byte-identical to the stored files.
  2. Claims: every macro in paper/macros.tex has a claim in results/macro_claims.json,
     the claim re-resolves from results/analysis_results.json (or
     src/literature_values.json) and re-formats to the emitted string.
  3. Usage: every macro defined is used in paper/main.tex; every `\\Ag...` used in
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
 11. Semantic pins: P1 derived-macro independent recomputation (AgAnyMissPct) and P3
     required document tokens (README.md, manuscript_kr.md).
 12. Static pre-audit gates G1-G4: no vacuous test assertions; manuscript_kr.md top
     status metrics / SHA tokens agree with knowledge/RESEARCH_INDEX.json; figures are
     named in make_figures.py and match paper/figures byte-wise; no owner name, personal
     data or absolute local path in the study folder.
 13. ZIP byte-identity: every entry of aging_fiscal_package.zip equals the folder file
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
import collections
import contextlib
import csv
import hashlib
import io
import json
import math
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
ZIP_PATH = ROOT / "aging_fiscal_package.zip"
PAPER_PAGES = 20

# P3: headline numeric tokens that must occur in the summary documents
REQUIRED_DOC_TOKENS = {
    "README.md": ["35.94%", "139", "217", "78", "623.4", "186", "1.88", "1.63", "3.46", "8.91", "0.42"],
    "manuscript_kr.md": ["35.94%", "139", "217", "78", "623.4", "186", "1.88", "1.63", "3.46", "8.91", "0.42"],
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
    "Ag", "CI", "SD", "pp",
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
            base = bt.RESULTS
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
    used = set(re.findall(r"\\(Ag[A-Za-z]+)", maintex))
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
            if re.fullmatch(r"(19|20)\d\d|2100", raw):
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
WB_SERIES = [("SP.POP.65UP.TO.ZS", "pop_65plus"), ("SP.POP.1564.TO.ZS", "pop_1564"),
             ("SP.POP.DPND.OL", "old_dep"), ("SP.POP.DPND", "total_dep"),
             ("SP.DYN.TFRT.IN", "fertility"), ("SP.DYN.LE00.IN", "life_exp"),
             ("SP.POP.TOTL", "population"), ("SP.URB.TOTL.IN.ZS", "urban_pct"),
             ("NY.GDP.PCAP.PP.KD", "gdp_pc"), ("NY.GDP.MKTP.KD.ZG", "gdp_growth"),
             ("SH.XPD.CHEX.GD.ZS", "health_exp_gdp"), ("SH.XPD.GHED.GD.ZS", "gov_health_gdp"),
             ("SH.XPD.CHEX.PC.CD", "health_exp_pc"), ("SH.XPD.OOPC.CH.ZS", "oop_health_pct"),
             ("SL.TLF.CACT.FE.ZS", "flfp"), ("SL.TLF.CACT.ZS", "lfp_total"),
             ("SL.TLF.CACT.MA.ZS", "mlfp"), ("SL.EMP.TOTL.SP.ZS", "emp_ratio"),
             ("SL.UEM.TOTL.ZS", "unemployment"), ("GC.TAX.TOTL.GD.ZS", "tax_gdp"),
             ("GC.DOD.TOTL.GD.ZS", "gov_debt_wb")]
IMF_SERIES = [("GGXWDG_NGDP", "gov_debt_gdp"), ("rev", "gov_rev_gdp"), ("exp", "gov_exp_gdp")]
QUALITY_BOUNDS = {"tax_gdp": 100.0, "gov_debt_wb": 300.0}
REFERENCE_YEAR = 2023
PANEL_YEAR_RANGE = range(2000, 2024)


def _fmt6(v):
    return None if v is None else repr(round(float(v), 6))


def rederive_processed(raw_dir: Path | None = None, proc_dir: Path | None = None) -> list[str]:
    """Re-derive cross_section.csv and panel.csv from data/raw/ without build_data.

    Adversarial audit C3: a processed CSV edited by hand and regenerated through
    analysis.py, build_tables.py, LaTeX and the ZIP passes every self-consistency gate,
    because the manifest hashes cover only the raw files. This function re-applies the
    documented rules (217 economies with a region and an income group; latest
    observation on or before 2023 for the cross-section; exact-year 2000-2023 values for
    the panel; quality bounds; public share of health spending; logs; no imputation) and
    reports every cell that differs. It is pure: it writes nothing.
    """
    raw_dir = Path(raw_dir) if raw_dir is not None else ROOT / "data" / "raw"
    proc_dir = Path(proc_dir) if proc_dir is not None else ROOT / "data" / "processed"
    problems: list[str] = []
    cm = json.loads((raw_dir / "wb" / "country_metadata.json").read_text(encoding="utf-8"))
    countries = {}
    for r in cm[1]:
        if r["region"]["id"] == "NA" or r["incomeLevel"]["id"] == "NA":
            continue
        countries[r["id"]] = {"country": r["name"].strip(),
                              "region": r["region"]["value"].strip(),
                              "income_group": r["incomeLevel"]["value"].strip()}
    wb: dict = collections.defaultdict(dict)
    for code, var in WB_SERIES:
        payload = json.loads((raw_dir / "wb" / f"{code}.json").read_text(encoding="utf-8"))
        for r in payload[1] or []:
            iso = r.get("countryiso3code")
            v = r.get("value")
            if not iso or v is None:
                continue
            wb[(iso, int(r["date"]))][var] = float(v)
    imf: dict = collections.defaultdict(dict)
    for ind, var in IMF_SERIES:
        payload = json.loads((raw_dir / "imf" / f"{ind}.json").read_text(encoding="utf-8"))["values"][ind]
        for iso, ser in payload.items():
            if not isinstance(ser, dict):
                continue
            for y, v in ser.items():
                if v is not None:
                    imf[(iso, int(y))][var] = float(v)

    num_cols = ([var for _c, var in WB_SERIES] + [var for _i, var in IMF_SERIES]
                + ["pub_health_share", "log_gdp", "log_pop", "log_health_pc"])
    yr_cols = [f"{var}_yr" for _c, var in WB_SERIES] + [f"{var}_yr" for _i, var in IMF_SERIES]

    cs = {}
    for iso in sorted(countries):
        row = dict(countries[iso])
        row["iso3"] = iso
        row["ref_year"] = REFERENCE_YEAR
        for _c, var in WB_SERIES:
            v = yy = None
            for y in range(REFERENCE_YEAR, 1999, -1):
                vv = wb.get((iso, y), {}).get(var)
                if vv is not None:
                    v, yy = vv, y
                    break
            if v is not None and var in QUALITY_BOUNDS and v > QUALITY_BOUNDS[var]:
                v, yy = None, None
            row[var] = _fmt6(v)
            row[var + "_yr"] = yy
        for _i, var in IMF_SERIES:
            v = yy = None
            for y in range(REFERENCE_YEAR, 1999, -1):
                vv = imf.get((iso, y), {}).get(var)
                if vv is not None:
                    v, yy = vv, y
                    break
            row[var] = _fmt6(v)
            row[var + "_yr"] = yy
        he, gh = row["health_exp_gdp"], row["gov_health_gdp"]
        row["pub_health_share"] = (_fmt6(100.0 * float(gh) / float(he))
                                   if he not in (None, "") and gh not in (None, "")
                                   and float(he) > 0 else None)
        for k, lk in (("gdp_pc", "log_gdp"), ("population", "log_pop"),
                      ("health_exp_pc", "log_health_pc")):
            v = row[k]
            row[lk] = _fmt6(math.log(float(v))) if v not in (None, "") and float(v) > 0 else None
        cs[iso] = row

    cs_path = proc_dir / "cross_section.csv"
    if not cs_path.is_file():
        return ["rederive: processed/cross_section.csv missing"]
    with cs_path.open(encoding="utf-8") as fh:
        proc = list(csv.DictReader(fh))
    if [r["iso3"] for r in proc] != sorted(countries):
        problems.append("rederive: cross_section.csv economy list differs from raw metadata")
    for pr in proc:
        iso = pr["iso3"]
        r = cs.get(iso)
        if r is None:
            problems.append(f"rederive: cross_section unexpected economy {iso}")
            continue
        for k in ("country", "region", "income_group"):
            if pr[k] != r[k]:
                problems.append(f"rederive: cross_section {iso} {k}: {pr[k]!r} != {r[k]!r}")
        for k in num_cols:
            a, b = pr[k], r[k]
            if (a in ("", None)) != (b is None):
                problems.append(f"rederive: cross_section {iso} {k}: {a!r} vs {b!r}")
            elif b is not None and abs(float(a) - float(b)) > max(1e-9, 1e-9 * abs(float(b))):
                problems.append(f"rederive: cross_section {iso} {k}: {a!r} != {b!r}")
        for k in yr_cols:
            a, b = pr[k], r[k]
            if (a in ("", None) and b is None) or (a not in ("", None) and b is not None
                                                   and int(a) == b):
                continue
            problems.append(f"rederive: cross_section {iso} {k}: {a!r} != {b!r}")

    pn_path = proc_dir / "panel.csv"
    if not pn_path.is_file():
        return problems + ["rederive: processed/panel.csv missing"]
    with pn_path.open(encoding="utf-8") as fh:
        pn = {(r["iso3"], int(r["year"])): r for r in csv.DictReader(fh)}
    want_keys = sorted((iso, y) for iso in countries for y in PANEL_YEAR_RANGE
                       if wb.get((iso, y)) or imf.get((iso, y)))
    if sorted(pn) != want_keys:
        problems.append(f"rederive: panel.csv key set differs from raw ({len(pn)} vs {len(want_keys)})")
    for iso, y in want_keys:
        pr = pn.get((iso, y))
        if pr is None:
            continue
        w, m = wb.get((iso, y), {}), imf.get((iso, y), {})
        exp = {}
        for _c, var in WB_SERIES:
            v = w.get(var)
            if v is not None and var in QUALITY_BOUNDS and v > QUALITY_BOUNDS[var]:
                v = None
            exp[var] = _fmt6(v)
        for _i, var in IMF_SERIES:
            exp[var] = _fmt6(m.get(var))
        he, gh = exp["health_exp_gdp"], exp["gov_health_gdp"]
        exp["pub_health_share"] = (_fmt6(100.0 * float(gh) / float(he))
                                   if he not in (None, "") and gh not in (None, "")
                                   and float(he) > 0 else None)
        for k, lk in (("gdp_pc", "log_gdp"), ("population", "log_pop"),
                      ("health_exp_pc", "log_health_pc")):
            v = exp[k]
            exp[lk] = _fmt6(math.log(float(v))) if v not in (None, "") and float(v) > 0 else None
        for k in num_cols:
            a, b = pr[k], exp[k]
            if (a in ("", None)) != (b is None):
                problems.append(f"rederive: panel {iso} {y} {k}: {a!r} vs {b!r}")
            elif b is not None and abs(float(a) - float(b)) > max(1e-9, 1e-9 * abs(float(b))):
                problems.append(f"rederive: panel {iso} {y} {k}: {a!r} != {b!r}")
    return problems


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
    n_cs = len(list(csv.DictReader((ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8"))))
    n_pn = len(list(csv.DictReader((ROOT / "data" / "processed" / "panel.csv").open(encoding="utf-8"))))
    if res["meta"]["n_cross_section"] != n_cs:
        problems.append("n_cross_section disagrees with cross_section.csv")
    if res["panel_summary"]["n_country_years"] != n_pn:
        problems.append("panel n_country_years disagrees with panel.csv")
    try:
        der = rederive_processed()
    except Exception as exc:  # noqa: BLE001
        der = [f"rederive: {type(exc).__name__}: {exc}"]
    problems.extend(der)
    return problems, {"raw_files": len(manifest["sources"]), "cross_section_rows": n_cs,
                      "panel_rows": n_pn, "rederive_mismatches": len(der)}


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



def check_st_martin_binding(maintex: str | None = None) -> list[str]:
    """M3: St Martin's own crossing speed (4 years, MAF macro) and Bosnia's 15 years."""
    tex_flat = " ".join((read(MAINTEX) if maintex is None else maintex).split())
    out = []
    if "St Martin in \\AgSpeedMaf{} years; Bosnia and Herzegovina in \\AgSpeedBih{} years" not in tex_flat:
        out.append("M3 St Martin / Bosnia sentence is not bound to AgSpeedMaf / AgSpeedBih")
    if "only four small economies moved faster" in tex_flat:
        out.append("M3 'four small economies' wording is still present")
    return out


def check_world_share_binding(maintex: str | None = None) -> list[str]:
    """M4: the world 65+ share sentence must print the share in AgRefYear, not a year slot
    filled with the 2000 share macro."""
    tex_flat = " ".join((read(MAINTEX) if maintex is None else maintex).split())
    out = []
    if "in \\AgWorldShareStart{}" in tex_flat:
        out.append("M4 world-share sentence still prints the 2000 value in the year slot")
    if "with a 65+ share of \\AgWorldShareNow\\% in \\AgRefYear{}" not in tex_flat:
        out.append("M4 world-share sentence is not bound to AgWorldShareNow in AgRefYear")
    return out


def semantic_pins(mac: dict) -> list[str]:
    out = []
    # P1: AgAnyMissPct = 100 * (n_countries - covered) / n_countries
    res = bt.RESULTS
    g = res["blind_spots"]["global"]
    recomp = {"AgAnyMissPct": 100.0 * (g["n_countries"] - g["n_has_any_fiscal_health_labour"]) / g["n_countries"]}
    for name, val in recomp.items():
        emitted = {name: mac.get(name, "")}
        want = bt.fmt_value(val, "f2")
        if emitted[name] != want:
            out.append(f"P1 {name}: emitted {emitted[name]} != {want}")
        bad = dict(emitted)
        bad[name] = bt.fmt_value(val + 1.0, "f2")
        if not check_derived_macros(bad, {name: val}):
            out.append(f"P1 {name}: negative control did not fail")
    # M2: tax-revenue lag > 2 count recomputed from the processed CSV and bound to the macro
    with (ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8") as fh:
        csrows = list(csv.DictReader(fh))
    lag_gt2 = sum(1 for r in csrows if r["tax_gdp_yr"] not in ("", None)
                  and REFERENCE_YEAR - int(r["tax_gdp_yr"]) > 2)
    lag_gt0 = sum(1 for r in csrows if r["tax_gdp_yr"] not in ("", None)
                  and REFERENCE_YEAR - int(r["tax_gdp_yr"]) > 0)
    if (lag_gt0, lag_gt2) != (44, 26):
        out.append(f"M2 tax lag counts changed: lag>0 {lag_gt0}, lag>2 {lag_gt2}")
    if mac.get("AgTaxLagGtTwo") != str(lag_gt2):
        out.append(f"M2 AgTaxLagGtTwo={mac.get('AgTaxLagGtTwo')} != lag>2 count {lag_gt2}")
    inv = json.loads(read(ROOT / "data" / "data_inventory.json"))
    inv_gt2 = inv["coverage"]["cross_section"]["n_with_lag_gt_2"]["tax_gdp"]
    if inv_gt2 != lag_gt2:
        out.append(f"M2 inventory n_with_lag_gt_2={inv_gt2} != {lag_gt2}")
    # M3: St Martin speed from the stored transition record and its own macro
    fastest = {x["iso3"]: x for x in res["transition"]["speed_7_14"]["fastest"]}
    if fastest.get("MAF", {}).get("speed_7_14") != 4:
        out.append("M3 St Martin speed is not 4 in the stored results")
    if mac.get("AgSpeedMaf") != "4":
        out.append(f"M3 AgSpeedMaf={mac.get('AgSpeedMaf')} != 4")
    out += check_st_martin_binding()
    out += check_world_share_binding()
    # m5: female participation lower bounds just above zero are printed at three decimals
    if mac.get("AgLevLfpOdAdjLo") != "0.003" or mac.get("AgLevLfpOdScAdjLo") != "0.004":
        out.append("m5 female participation lower bounds are not printed at three decimals")
    # m4: highest-quartile female participation interval is printed
    if mac.get("AgNlFeQFourLo") != "-0.15" or mac.get("AgNlFeQFourHi") != "0.63":
        out.append("m4 AgNlFeQFour CI macros do not match the stored interval")
    # m9: panel SD range macros recomputed from the stored panel estimates
    pooled = [v["old_dep"]["pooled_sd"] for v in res["panel_fe"].values()
              if "pooled_sd" in v["old_dep"]]
    within = [v["old_dep"]["within_sd_median"] for v in res["panel_fe"].values()
              if v["old_dep"].get("within_sd_median") is not None]
    for name, want in (("AgPanPooledMin", f"{min(pooled):.2f}"), ("AgPanPooledMax", f"{max(pooled):.2f}"),
                       ("AgPanWithinMin", f"{min(within):.2f}"), ("AgPanWithinMax", f"{max(within):.2f}")):
        if mac.get(name) != want:
            out.append(f"m9 {name}={mac.get(name)} != {want}")
    out += check_projection_qualifiers()
    out += check_macro_context()
    out += check_prose_literal_pins()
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
    ("causes outcome", re.compile(
        r"\bcauses?\s+(?:higher|lower|more|less|greater|slower|faster)?\s*"
        r"(?:old-age dependency|dependency|health spending|health expenditure|government debt|"
        r"public debt|debt|GDP growth|economic growth|growth|tax revenue|government revenue|"
        r"revenue|fiscal|pension)", re.I)),
    ("leads to a change", re.compile(
        r"\bleads?\s+to\s+(?:a\s+|an\s+)?(?:lower|higher|reduced|increased|decrease|increase|"
        r"reduction|rise|fall)\b", re.I)),
    ("verb applied to outcome (expanded)", re.compile(
        # audit C4: modifiers between the verb and the outcome noun ("raises current
        # health spending") are allowed; comparative magnitude prose ("pp lower real GDP
        # growth") and figure-caption reading notes ("indicate lower debt") are excluded
        r"(?<!\bpp )(?<!\bpoints )(?<!indicate )(?<!indicates )(?<!indicating )\b"
        r"(?:raises?|increases?|drives?|boost(?:s|ed|ing)?|elevates?|curbs?|brings?\s+down|"
        r"bringing\s+down|suppress(?:es|ed|ing)?|slash(?:es|ed|ing)?|cuts?|lowers?|"
        r"decreases?|reduces?)\b"
        r"(?!\s+(?:with|in|as|when|if|among|across|for|from|than|by|to|of|at|over|since|during|"
        r"after|before|per|on)\b)"
        r"(?:\s+[A-Za-z][A-Za-z\-]*){0,4}"
        r"\s+(?:ratio|dependency|spending|expenditure|debt|growth|revenue|tax|fiscal|pension|costs?)\b",
        re.I)),
    ("causally reduces", re.compile(r"\bcausally\s+(?:reduces?|lowers?|decreases?|increases?)\b", re.I)),
    ("causal effect", re.compile(r"\bcausal\s+effects?\b", re.I)),
    ("effect of predictor on outcome", re.compile(
        r"\beffects?\s+of\s+(?:ageing|population ageing|old-age dependency|fertility|female "
        r"participation|life expectancy|the levers?)\s+on\s+"
        r"(?:dependency|health spending|debt|growth|revenue|tax|fiscal)\b", re.I)),
    ("will lower/raise outcome", re.compile(
        r"\bwill\s+(?:lower|reduce|decrease|raise|increase)\s+(?:the\s+)?"
        r"(?:old-age dependency|dependency|health spending|debt|tax revenue|government revenue|growth)\b",
        re.I)),
]
CAUSAL_NEGATION_RE = re.compile(
    r"\b(?:not|no|none|cannot|can't|never|neither|nor|rather\s+than|do\s+not|does\s+not|did\s+not|"
    r"is\s+not|are\s+not|was\s+not|were\s+not|would\s+not|not\s+causal|association|associated|"
    r"observational)\b", re.I)

KR_CAUSAL_LINT_PATTERNS = [
    ("부양비·재정 동사", re.compile(
        r"(?:노년부양비|부양비|의료비|건강보험|정부부채|국가채무|부채|재정|조세|세수|성장률|경제성장|"
        r"성장|연금|고령화)(?:가|이|을|은|는|도|를)?(?:\s+(?:\d[^\s,\n]{0,10}|[^\s.,\n]{1,10})){0,2}\s*"
        r"(?:늘린다|늘어난다|높인다|높아진다|올린다|올라간다|줄인다|줄어든다|줄입니다|줄어듭니다|"
        r"줄겠다|줄여준다|줄여|낮춘다|낮아진다|낮춰준다|낮춰|감소시킨다|감소한다|증가시킨다|"
        r"증가한다|억제한다|억제시키|막는다|막아준다)")),
    ("부양비·재정 효과 표현", re.compile(
        r"(?:부양비|의료비|부채|재정|성장률|세수)(?:를|을)?\s*(?:줄이는|낮추는|감소시키는|높이는|증가시키는|억제하는)\s*효과")),
    ("인과적으로", re.compile(r"인과적으로\s*(?:줄|낮|감소|높|증가)")),
    ("인과 효과", re.compile(r"인과\s*효과")),
    ("causal Korean phrase", re.compile(r"(?:줄|낮|감소|높)\s*시키는\s*효과가\s*있다")),
]
KR_CAUSAL_NEGATION_RE = re.compile(r"아님|아니다|아니라|않|못|없|주장|검증해야|연관|관찰|가정|질문|아닌")


def _sentence_window(text: str, start: int, end: int) -> str:
    left = max(text.rfind(". ", 0, start), text.rfind("\n\n", 0, start), text.rfind("? ", 0, start))
    left = 0 if left < 0 else left + 1
    right_candidates = [i for i in (text.find(". ", end), text.find("\n\n", end), text.find("? ", end)) if i >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return text[left:right]


_CLAUSE_SPLIT_RE = re.compile(r"(?:\.\s|\?\s|\n\s*\n|;|,\s+(?:but|whereas|while|yet|although|though|and)\b)")


def _clause_window(text: str, start: int, end: int) -> str:
    """Clause around a match: sentence ends, semicolons and contrastive conjunctions close
    the window, so an 'association' in another clause cannot exempt a causal verb (C4)."""
    left = 0
    for m in _CLAUSE_SPLIT_RE.finditer(text, 0, start):
        left = m.end()
    right = len(text)
    for m in _CLAUSE_SPLIT_RE.finditer(text, end):
        right = m.start()
        break
    return text[left:right]


def _clause_prefix(text: str, start: int, end: int) -> str:
    """Clause text from its opening boundary up to the end of the matched verb phrase.
    Round 2 n-m2: in English the negation/qualification exception counts only when it
    precedes (or is part of) the verb phrase; a negation that belongs to another predicate
    later in the clause ('... raise dependency ... that a cross-section cannot capture')
    must not exempt the causal verb."""
    left = 0
    for m in _CLAUSE_SPLIT_RE.finditer(text, 0, start):
        left = m.end()
    return text[left:end]


def _causal_negation_exempts(text: str, start: int, end: int, neg) -> bool:
    """True when a negator or qualification exempts the causal-verb match.
    English (CAUSAL_NEGATION_RE): prefix-scoped (Round 2 n-m2). Korean
    (KR_CAUSAL_NEGATION_RE): clause-scoped, because Korean qualification words such as
    주장·연관 follow the verb."""
    if neg is CAUSAL_NEGATION_RE:
        return bool(neg.search(_clause_prefix(text, start, end)))
    return bool(neg.search(_clause_window(text, start, end)))


def causal_lint_hits(sentence: str, patterns=None, neg=None) -> list[str]:
    patterns = CAUSAL_LINT_PATTERNS if patterns is None else patterns
    neg = CAUSAL_NEGATION_RE if neg is None else neg
    hits: list[str] = []
    for label, rx in patterns:
        for m in rx.finditer(sentence):
            if not _causal_negation_exempts(sentence, m.start(), m.end(), neg):
                hits.append(label)
    return hits


def check_causal_language() -> list[str]:
    """Causal-language lint: reject causal verbs applied to outcomes unless the clause
    negates or qualifies the claim before the verb phrase (C4, Round 2 n-m2)."""
    hits: list[str] = []
    for path, patterns, neg in ((MAINTEX, CAUSAL_LINT_PATTERNS, CAUSAL_NEGATION_RE),
                                (ROOT / "manuscript_kr.md", KR_CAUSAL_LINT_PATTERNS, KR_CAUSAL_NEGATION_RE)):
        text = read(path)
        rel = os.path.relpath(path, ROOT)
        for label, rx in patterns:
            for m in rx.finditer(text):
                if _causal_negation_exempts(text, m.start(), m.end(), neg):
                    continue
                lineno = text.count("\n", 0, m.start()) + 1
                hits.append(f"{rel}:{lineno}: {label} ({m.group(0).strip()!r})")
    return hits


# ---------------------------------------------------------- projection qualifiers (C7)
PROJECTION_YEAR_RE = re.compile(r"(?<![\d.])(20[2-9]\d|2100)(?![\d.])")
PROJECTION_MACRO_RE = re.compile(
    r"\\Ag(?:[A-Za-z]*Fc|Never[A-Za-z]+|(?:Kor|Chn)YearTwenty|WorldYearFourteen|"
    r"(?:Kor|Jpn|Deu|Chn)SpeedFourteenTwenty|WorldSpeedSevenFourteen)\b")


def _strip_for_prose(tex: str) -> str:
    r"""Keep \caption text of floats, drop the float body, and remove citation, reference
    and input commands so their keys are not read as prose numbers."""
    def cap_repl(m):
        return " ".join(re.findall(r"\\caption\{((?:[^{}]|\{[^{}]*\})*)\}", m.group(0)))
    t = re.sub(r"\\begin\{(table|figure)\*?\}.*?\\end\{\1\*?\}", cap_repl, tex, flags=re.S)
    t = re.sub(r"\\(?:cite[pt]?|citealp|citealt|citeauthor|citeyear|ref|eqref|label|input|"
               r"includegraphics|bibliography\w*)(?:\[[^\]]*\])?\{[^}]*\}", " ", t)
    return t


def _prose_sentences(tex: str) -> list[str]:
    flat = " ".join(_strip_for_prose(tex).split())
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\\\(]|Figure|Table)", flat) if s.strip()]


def check_projection_qualifiers(maintex: str | None = None) -> list[str]:
    """C7: every sentence that prints a projected year (2025-2100), a 2050 value or a
    projection-bearing macro must carry 'project/projected/projection' in the same
    sentence; the transition table notes must keep their projection wording."""
    text = read(MAINTEX) if maintex is None else maintex
    body = text.split("\\begin{document}", 1)[1] if "\\begin{document}" in text else text
    hits: list[str] = []
    for s in _prose_sentences(body):
        years = [m.group(1) for m in PROJECTION_YEAR_RE.finditer(s) if int(m.group(1)) >= 2025]
        macros = PROJECTION_MACRO_RE.findall(s)
        if (years or macros) and not re.search(r"project", s, re.I):
            hits.append("projection qualifier missing: years=" + ",".join(years)
                        + " macros=" + ",".join(sorted(set(macros))) + " :: " + s[:120])
    tt = read(TABDIR / "tab_transition.tex")
    if "projections" not in tt or "$^{p}$" not in tt:
        hits.append("tab_transition.tex: projection note or $^{p}$ marker missing")
    ti = read(TABDIR / "tab_transition_income.tex")
    if not re.search(r"projected", ti, re.I):
        hits.append("tab_transition_income.tex: projection note missing")
    return hits


# ---------------------------------------------------------- macro context pin (C8, M4)
# macro-name family -> keyword; every macro of the family must sit in a sentence that
# names its own outcome, and in a sentence naming several outcomes the order of the
# first macro of each family must equal the order of their outcome keywords.
MACRO_CONTEXT_FAMILIES = [
    ("Gh", re.compile(r"^Ag(?:Gh|PanGh|NlGh)"),
     re.compile(r"(?i:government health[- ]spending|government health expenditure)")),
    ("He", re.compile(r"^Ag(?:He(?!alth)|PanHe|PPanHe|NlHe)"),
     re.compile(r"(?<!government )(?<!government-)(?<!public share of )(?i:health[- ]spending)"
                r"|(?i:current health expenditure)")),
    ("Gr", re.compile(r"^Ag(?:Gr|PanGr|PPanGr|NlGr)"), re.compile(r"(?i:growth)")),
    ("Tx", re.compile(r"^Ag(?:Tx|PanTx|PPanTx|NlTx)"), re.compile(r"(?i:tax revenue|\btax\b)")),
    ("Rv", re.compile(r"^Ag(?:Rv|PanRv|PPanRv|NlRv)"), re.compile(r"(?i:(?<!tax )revenue)")),
    ("Ex", re.compile(r"^Ag(?:Ex|PanEx)"), re.compile(r"(?i:expenditure)")),
    ("Db", re.compile(r"^Ag(?:Db|PanDb|PPanDb|NlDb)"), re.compile(r"(?i:debt)")),
    ("Ps", re.compile(r"^Ag(?:Ps|PanPs|NlPs)"), re.compile(r"(?i:public share)")),
    ("Oo", re.compile(r"^Ag(?:Oo|PanOo|NlOo)"), re.compile(r"(?i:out-of-pocket)")),
    ("Flfp", re.compile(r"^Ag(?:Fe|PanFe|NlFe|LevStdLfp|LevLfp|NlLevLfp)"), re.compile(r"(?i:female)")),
    ("Lif", re.compile(r"^Ag(?:LevStdLif|LevLif|NlLevLif)"), re.compile(r"(?i:life expectancy)")),
    ("Frt", re.compile(r"^Ag(?:LevStdFrt|LevFrt|NlLevFrt)"), re.compile(r"(?i:fertility)")),
    ("Lf", re.compile(r"^Ag(?:Lf|PanLf)"), re.compile(r"(?i:total participation)")),
    ("Er", re.compile(r"^Ag(?:Er|PanEr)"), re.compile(r"(?i:employment-to-population)")),
    ("Maf", re.compile(r"^AgSpeedMaf$"), re.compile(r"St Martin")),
    ("Bih", re.compile(r"^AgSpeedBih$"), re.compile(r"Bosnia")),
    ("Wsh", re.compile(r"^AgWorldShare"), re.compile(r"(?i:65\+ share of)")),
]
LEVER_CONTEXT_WORDS = {
    "Lif": re.compile(r"(?i:life expectancy)"),
    "Frt": re.compile(r"(?i:fertility)"),
    "Lfp": re.compile(r"(?i:female|participation lever)"),
}
LEVER_OUTCOME_WORDS = {
    "Od": re.compile(r"(?i:old-age dependency|dependency points|\bpoints\b|point estimate)"),
    "Td": re.compile(r"(?i:total dependency)"),
    "He": re.compile(r"(?i:health spending|health-spending)"),
    "Gr": re.compile(r"(?i:growth)"),
    "Tx": re.compile(r"(?i:tax)"),
    "Db": re.compile(r"(?i:debt)"),
}
LEVER_MACRO_RE = re.compile(r"^AgLev(?P<kind>Std)?(?P<lev>Lif|Frt|Lfp)(?P<out>Od|Td|He|Gr|Tx|Db)")
PROSE_MACRO_RE = re.compile(r"\\Ag[A-Za-z]+")


def _keyword_spans(sentence: str) -> list[tuple[int, int, str]]:
    spans = []
    for fam, _rx, kw in MACRO_CONTEXT_FAMILIES:
        for m in kw.finditer(sentence):
            spans.append((m.start(), m.end(), fam))
    spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    out = []
    last = -1
    for a, b, f in spans:
        if a < last:
            continue
        out.append((a, b, f))
        last = b
    return out


def _first_order(values: list[str]) -> list[str]:
    seen: list[str] = []
    for v in values:
        if v not in seen:
            seen.append(v)
    return seen


def check_macro_context(maintex: str | None = None) -> list[str]:
    r"""C8 / M4: macro-name to context pin. A macro of an outcome family may only appear
    in a sentence that names that outcome; when a sentence lists several outcomes, the
    order of first macro of each family must equal the order of the outcome keywords
    (so swapping \AgHeAdj and \AgGhAdj in one sentence fails). Lever macros
    (\AgLev<Lever><Outcome>) must sit in a sentence naming both their lever and their
    outcome."""
    text = read(MAINTEX) if maintex is None else maintex
    body = text.split("\\begin{document}", 1)[1] if "\\begin{document}" in text else text
    hits: list[str] = []
    for s in _prose_sentences(body):
        fams: list[tuple[int, str]] = []
        for m in PROSE_MACRO_RE.finditer(s):
            name = m.group(0)[1:]
            lm = LEVER_MACRO_RE.match(name)
            if lm:
                lev, out = lm.group("lev"), lm.group("out")
                if not LEVER_CONTEXT_WORDS[lev].search(s):
                    hits.append(f"macro context: \\{name} in a sentence without lever keyword {lev} :: {s[:100]}")
                if not LEVER_OUTCOME_WORDS[out].search(s):
                    hits.append(f"macro context: \\{name} in a sentence without outcome keyword {out} :: {s[:100]}")
                # standardised lever macros (\AgLevStd...) are also bound to their lever
                continue
            fam = next((f for f, rx, _ in MACRO_CONTEXT_FAMILIES if rx.match(name)), None)
            if fam:
                fams.append((m.start(), fam))
        if not fams:
            continue
        macro_order = _first_order([f for _, f in fams])
        kw_order = _first_order([f for _, _, f in _keyword_spans(s)])
        if macro_order != kw_order:
            hits.append(f"macro context order: macros {macro_order} != keywords {kw_order} :: {s[:120]}")
    return hits


# ---------------------------------------------------------- prose literal context pins (C10)
PROSE_LITERAL_PINS = [
    ("p-value threshold literal", re.compile(r"p-value just below (\d+\.\d+)"), "0.05"),
]


def check_prose_literal_pins(maintex: str | None = None) -> list[str]:
    """C10: a prose literal whose value also exists elsewhere in the results pool (for
    example 0.05 -> 0.10 in 'p-value just below 0.05') must stay bound to its phrase."""
    text = read(MAINTEX) if maintex is None else maintex
    flat = " ".join(_strip_for_prose(text).split())
    hits = []
    for label, rx, want in PROSE_LITERAL_PINS:
        found = rx.findall(flat)
        if not found:
            hits.append(f"prose literal pin missing: {label} ({want})")
        for tok in found:
            if tok != want:
                hits.append(f"prose literal pin: {label} is {tok}, expected {want}")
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
        return ["aging_fiscal_package.zip missing"]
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
