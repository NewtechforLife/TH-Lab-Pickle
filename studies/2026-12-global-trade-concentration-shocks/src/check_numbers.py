#!/usr/bin/env python3
"""Number, claim, provenance, language and reproducibility audit for Study 32 (S32).

Gates:
  G1  static pre-gate (vacuous tests, manuscript-vs-index, figures, privacy, falsy-zero G5,
      English causal lint G6, Korean decimal pool G7)
  G2  raw manifest: every raw file exists with the recorded size, SHA-256 and record count;
      probed failures (WITS 403) and probed-not-used endpoints are recorded
  G3  macro binding: every macro in paper/macros.tex is claimed in results/macro_claims.json,
      re-resolves to the stored result path and is actually used in the manuscript/tables;
      a bound p macro (value '<0.001') is never printed after '=' (no '=<' typesetting)
  G4  tables: every table file exists and is referenced; no literal decimal outside macros;
      required caveat phrases are present; macros in one table row belong to the label's family
  G5  prose: English causal lint, every prose decimal in the results pool, pinned direction
      phrases present
  G6  Korean summary: decimal pool, Korean causal lint and required record phrases
  G7  raw -> processed re-derivation (independent of build_data.py): all WDI cells, bounds,
      exchange-rate depreciation, composites, export HHI from raw Comtrade HS2 rows,
      cross_section.csv, hhi.csv, coverage-lag rows, economy-coverage flags including
      has_core_complete_2022 (re-derived from raw)
  G8  compiled PDF: recorded page count, 10 pt body dominance, minimum long-line font size,
      table-page bound, no unresolved references, every claim value found in PDF text, and
      zero TeX warnings in paper/main.log
  G9  package ZIP: testzip None, sorted entries, byte identity with folder, no forbidden files
  G10 static consistency: coverage partition sums, computed rankings, macro family/usage
      checks, figure set and copies, analysis rerun byte-identical, figure regeneration
      byte-identical, bibliography verification bound to current refs.bib/main.tex
  G11 documentation binding (hardened, Round-1 independent verification m4): required headline
      tokens in README.md, README.ko.md, manuscript_kr.md and AUDIT_CHECKLIST.md, each pinned in
      its claim context with every token occurrence covered; every decimal token of the four
      summary documents inside the results pool; results-derived record sequences (estimate, CI,
      p, N in stored order) bound in the summary documents and the RESEARCH_INDEX S32 entry;
      stated macro counts equal to the macro total; direction words (positively/negatively,
      양의/음의) bound to stored signs in paper/main.tex and manuscript_kr.md
"""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf

STUDY = Path(__file__).resolve().parent.parent
REPO = STUDY.parent.parent
PAPER = STUDY / "paper"
TABLES = PAPER / "tables"
RESULTS = STUDY / "results"
SRC = STUDY / "src"
RAW = STUDY / "data" / "raw"
PROC = STUDY / "data" / "processed"
_SRC = str(SRC)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
import empirical_checks as ec  # noqa: E402

PAGE_COUNT = 16
BODY_PT = 10.0
MIN_LINE_PT = 7.5
MAX_TABLE_PAGES = 6
ZIP_NAME = "global_trade_concentration_package.zip"
ZIP_PREFIX = "2026-12-global-trade-concentration-shocks"

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log", ".xlsx", ".bbl", ".out"}

# P3: headline numeric tokens that must appear in each summary document.
REQUIRED_DOC_TOKENS: dict[str, list[str]] = {
    "README.md": ["80.2", "67.3", "76.5", "56.7", "24.0"],
    "README.ko.md": ["80.2", "67.3", "76.5", "56.7", "24.0"],
    "manuscript_kr.md": ["80.2", "67.3", "76.5", "56.7", "24.0"],
    "AUDIT_CHECKLIST.md": ["80.2", "67.3", "76.5", "56.7", "24.0"],
}

REQUIRED_DOC_PINS: dict[str, list[str]] = {
    "README.md": [
        "Trade openness current 80.2%",
        "Food import shares current 67.3%",
        "2022 export HHI covers 76.5%",
        "Core trade set complete 56.7%",
        "Core complete in low-income economies 24.0%",
        "94.4% of population covered",
        "91.3% of population",
        "61.6% in high-income",
        "66.1% in upper-middle-income",
        "mean inflation 16.06%",
    ],
    "README.ko.md": [
        "무역 개방도 현재 80.2%",
        "식량 수입 비중 현재 67.3%",
        "2022년 수출 HHI 76.5%",
        "핵심 무역 변수 완비 56.7%",
        "저소득국 완비 24.0%",
        "인구 가중 94.4%",
        "인구 가중 91.3%",
        "고소득국 61.6%, 중상위소득국 66.1%보다",
        "평균 물가는 16.06%",
    ],
    "manuscript_kr.md": [
        "무역 개방도 현재 80.2%",
        "식량 수입 비중 현재 67.3%",
        "2022년 수출 집중도(HHI)는 76.5%",
        "핵심 무역 변수 완비 56.7%",
        "저소득국은 24.0%",
        "91.3%를 덮습니다",
        "고소득국 61.6%, 중상위소득국 66.1%보다",
        "평균 물가 16.1%로 가장 높았습니다",
    ],
    "AUDIT_CHECKLIST.md": [
        "Trade current 80.2%",
        "Food current 67.3%",
        "HHI 2022 76.5%",
        "Core complete 56.7%",
        "Low-income core complete 24.0%",
        "94.4% population-weighted",
        "91.3% population-weighted",
        "high-income 61.6%",
    ],
}

REQUIRED_PROSE_PHRASES = [
    "Every estimate is observational; no causal effect is identified.",
    "we find no evidence that fuel dependence is systematically more inflationary than food dependence",
    "Trade exposure is not a single, uniform transmission channel.",
    "The blind spot is in the trade detail, not the macro headline.",
    "These are descriptive decompositions, not causal mediation",
]

REQUIRED_TABLE_PHRASES = {
    "tab_sources.tex": "Raw files are public and zero-cost",
    "tab_coverage.tex": "Reporting lag is 2024 minus the latest year",
    "tab_coverage_income.tex": "Coverage by World Bank income group",
    "tab_exposure.tex": "2022 cross-section medians",
    "tab_descriptives.tex": "2022 cross-section, all 217 real economies",
    "tab_cs_main.tex": "Associations only; no causal effect is identified.",
    "tab_cs_controls.tex": "associations, not causal effects.",
    "tab_cs_shocks.tex": "associations only, not causal effects.",
    "tab_panel_fe.tex": "Associations only.",
    "tab_nonlinear.tex": "All entries are associations.",
    "tab_food_vs_fuel.tex": "Associations only.",
    "tab_typology.tex": "associations only.",
    "tab_decomp_income.tex": "Not a causal decomposition.",
    "tab_decomp_vulnerable.tex": "Not a causal decomposition.",
}

KR_REQUIRED_PHRASES = ["80.2", "67.3", "76.5", "56.7", "24.0", "14.6", "14.8", "11.8"]

GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\\d{4}-\\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"

# Independent copies of the Study 32 data definitions for raw -> processed re-derivation.
WDI_FIELDS = {
    "NE.TRD.GNFS.ZS": ("trade_openness", "nonneg"),
    "TG.VAL.TOTL.GD.ZS": ("merch_trade_gdp", "nonneg"),
    "NE.EXP.GNFS.ZS": ("exports_gs_gdp", "nonneg"),
    "NE.IMP.GNFS.ZS": ("imports_gs_gdp", "nonneg"),
    "TM.VAL.FOOD.ZS.UN": ("food_imports", "percent"),
    "TM.VAL.FUEL.ZS.UN": ("fuel_imports", "percent"),
    "TM.VAL.MANF.ZS.UN": ("manuf_imports", "percent"),
    "TX.VAL.FOOD.ZS.UN": ("food_exports", "percent"),
    "TX.VAL.FUEL.ZS.UN": ("fuel_exports", "percent"),
    "TX.VAL.MANF.ZS.UN": ("manuf_exports", "percent"),
    "FP.CPI.TOTL.ZG": ("inflation", "signed"),
    "NY.GDP.MKTP.KD.ZG": ("gdp_growth", "signed"),
    "NY.GDP.PCAP.PP.KD": ("gdp_pc_ppp", "positive"),
    "SP.POP.TOTL": ("pop_total", "positive"),
    "BN.CAB.XOKA.GD.ZS": ("current_account", "signed"),
    "FI.RES.TOTL.MO": ("reserves_months", "nonneg"),
    "NE.GDI.TOTL.ZS": ("investment", "nonneg"),
    "PA.NUS.FCRF": ("fx_rate", "positive"),
    "GC.XPN.TOTL.GD.ZS": ("gov_expense", "nonneg"),
    "SP.URB.TOTL.IN.ZS": ("urban_share", "percent"),
}
WDI_NAMES = [v[0] for v in WDI_FIELDS.values()]
COMTRADE_YEARS = [2008, 2019, 2022]
PANEL_YEARS = list(range(2000, 2024))
COVERAGE_YEARS = list(range(1995, 2025))
REF_YEAR = 2022
LAG_REF_YEAR = 2024
CORE_COMPLETE_2022_FIELDS = ("food_imports", "fuel_imports", "trade_openness", "inflation",
                             "gdp_growth", "log_gdp_pc", "xr_depr", "current_account",
                             "reserves_months", "investment")


def fnum(x):
    if x is None:
        return None
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        v = float(x)
        return v if math.isfinite(v) else None
    s = str(x).strip()
    if s == "" or s.upper() in ("NA", "NAN", "NULL", ".."):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def resolve_path(obj, path: str):
    cur = obj
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def format_claim(raw, decimals: int, scale: float = 1.0, plus: bool = False) -> str:
    val = float(raw) * scale
    return f"{val:+.{decimals}f}" if plus else f"{val:.{decimals}f}"


def parse_macros_tex(text: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*?)\}\s*$", text, re.M):
        out[m.group(1)] = m.group(2)
    return out


def usage_names(text: str) -> set[str]:
    return set(re.findall(r"\\([A-Za-z]+)", text))


def strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def strip_floats(text: str) -> str:
    for env in ("table\\*?", "sidewaystable", "figure\\*?", "tabular\\*?"):
        text = re.sub(r"\\begin\{" + env + r"\}.*?\\end\{" + env + r"\}", " ", text, flags=re.S)
    return text


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ G1 static pre-gate
def load_private_patterns(*search_dirs):
    env = os.environ.get("THLAB_PRIVATE_PATTERNS")
    candidates = [Path(env)] if env else [Path(d) / PRIVATE_PATTERNS_FILE for d in search_dirs]
    out, seen = [], set()
    for path in candidates:
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t", 1)
            if len(parts) != 2:
                raise ValueError(f"{path}:{lineno}: expected <label><TAB><regex>")
            label, rx = parts[0].strip(), parts[1].strip()
            if (label, rx) not in seen:
                seen.add((label, rx))
                out.append((label, re.compile(rx)))
    return out


def privacy_patterns():
    return list(GENERAL_PRIVACY_PATTERNS) + load_private_patterns(STUDY, REPO, REPO.parent)


def _truthy(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and bool(node.value)


def check_vacuous_tests():
    hits = []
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


def check_manuscript_vs_index():
    errors = []
    mpath = STUDY / "manuscript_kr.md"
    ipath = REPO / "knowledge" / "RESEARCH_INDEX.json"
    if not mpath.is_file():
        return errors
    if not ipath.is_file():
        return ["knowledge/RESEARCH_INDEX.json not found — cannot cross-check the manuscript status"]
    data = load_json(ipath)
    rel_folder = STUDY.relative_to(REPO).as_posix().rstrip("/") if STUDY.is_relative_to(REPO) else STUDY.name
    entry = None
    for st in data.get("studies", []):
        f = str(st.get("folder", "")).rstrip("/")
        if f == rel_folder or f.startswith(rel_folder + "/") or rel_folder.startswith(f + "/"):
            entry = st
            break
    if entry is None:
        return [f"RESEARCH_INDEX.json has no entry for folder {rel_folder} (add it before release)"]
    top_lines = []
    for line in mpath.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            break
        top_lines.append(line)
    top = "\n".join(top_lines)
    flat = json.dumps(entry, ensure_ascii=False).lower()
    sid = entry.get("id", "?")
    flat_nc = flat.replace(",", "")
    status_re = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(?:개\s*)?(검사|조건|시드|통과|매크로|게이트|묶음|그룹|참고문헌|테스트|주장|parts|회)")
    for tok in re.findall(r"\b[0-9a-f]{6,64}\b", top):
        if any(ch.isdigit() for ch in tok) and tok.lower() not in flat:
            errors.append(f"manuscript_kr.md: status SHA token '{tok}' not in RESEARCH_INDEX[{sid}]")
    for m in re.finditer(r"([0-9a-f]{4,})…([0-9a-f]{4,})", top):
        if m.group(1).lower() not in flat or m.group(2).lower() not in flat:
            errors.append(f"manuscript_kr.md: status SHA ellipsis '{m.group(0)}' not in RESEARCH_INDEX[{sid}]")
    for num, unit in status_re.findall(top):
        n = num.replace(",", "")
        if re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d.])", flat_nc) is None:
            errors.append(f"manuscript_kr.md: status metric '{num} {unit}' not in RESEARCH_INDEX[{sid}]")
    return errors


def check_figures():
    errors = []
    fig_dir = STUDY / "figures"
    if not fig_dir.is_dir():
        return errors
    pngs = sorted(fig_dir.glob("*.png"))
    if len(pngs) != 6:
        errors.append(f"figures/: expected 6 PNG files, found {len(pngs)}")
    for p in pngs:
        if p.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append(f"figures/{p.name}: not a PNG file")
    mf = SRC / "make_figures.py"
    mf_text = mf.read_text(encoding="utf-8") if mf.is_file() else ""
    for p in pngs:
        if p.name not in mf_text:
            errors.append(f"figures/{p.name}: not named in make_figures.py")
    lat = PAPER / "figures"
    if not lat.is_dir():
        errors.append("paper/figures/ missing")
    else:
        names_fig = {p.name for p in pngs}
        names_lat = {p.name for p in lat.glob("*.png")}
        for name in sorted(names_fig - names_lat):
            errors.append(f"figures/{name} has no copy in paper/figures/{name}")
        for name in sorted(names_lat - names_fig):
            errors.append(f"paper/figures/{name} has no source in figures/{name}")
        for name in sorted(names_fig & names_lat):
            if (fig_dir / name).read_bytes() != (lat / name).read_bytes():
                errors.append(f"figures/{name} differs byte-wise from paper/figures/{name}")
    return errors


def check_privacy():
    hits = []
    patterns = privacy_patterns()
    for dp, dns, fns in os.walk(STUDY):
        rel_dp = Path(dp).relative_to(STUDY).as_posix()
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        if rel_dp == "data" or rel_dp.startswith("data/raw"):
            dns[:] = []
            continue
        for fn in sorted(fns):
            if fn == PRIVATE_PATTERNS_FILE or fn.endswith(".zip"):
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


def check_falsy_zero():
    hits = []
    for path in sorted(SRC.glob("*.py")):
        if path.name == "empirical_checks.py":
            continue
        rel = path.relative_to(STUDY).as_posix()
        try:
            hits.extend(ec.find_falsy_zero_risks(path.read_text(encoding="utf-8"), rel))
        except SyntaxError as exc:
            hits.append(f"{rel}:{exc.lineno}: syntax error ({exc.msg})")
    return hits


def check_causal_language_en():
    hits = []
    for rel in ("paper/main.tex",):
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


def check_korean_decimals():
    kr = STUDY / "manuscript_kr.md"
    if not kr.is_file():
        return []
    pool = ec.build_decimal_pool(load_json(RESULTS / "analysis_results.json"))
    return ec.check_manuscript_kr_decimals(kr.read_text(encoding="utf-8"), pool=pool,
                                           name="manuscript_kr.md")


def static_pregate():
    return {
        "G1_vacuous_tests": check_vacuous_tests(),
        "G1_manuscript_vs_index": check_manuscript_vs_index(),
        "G1_figures": check_figures(),
        "G1_privacy_paths": check_privacy(),
        "G5_falsy_zero": check_falsy_zero(),
        "G6_causal_lint_en": check_causal_language_en(),
        "G7_kr_decimal_pool": check_korean_decimals(),
    }


# ------------------------------------------------------------------ G2 manifest
def check_manifest():
    findings = []
    info = {}
    mp = STUDY / "data" / "manifest.json"
    if not mp.is_file():
        return ["G2 data/manifest.json missing"], info
    man = load_json(mp)
    bad_keys = [k for k in json.dumps(man).split('"') if "timestamp" in k.lower() or "generated_at" in k.lower()]
    if bad_keys:
        findings.append(f"G2 timestamp-like keys in manifest: {bad_keys[:5]}")
    total = 0
    for s in man.get("sources", []):
        p = STUDY / s["file"]
        total += int(s["bytes"])
        if not p.is_file():
            findings.append(f"G2 missing raw file {s['file']}")
            continue
        data = p.read_bytes()
        if len(data) != int(s["bytes"]):
            findings.append(f"G2 byte size mismatch {s['file']}")
        if hashlib.sha256(data).hexdigest() != s["sha256"]:
            findings.append(f"G2 sha256 mismatch {s['file']}")
    info["n_sources"] = len(man.get("sources", []))
    info["total_bytes"] = total
    if len(man.get("probed_failures", [])) < 1:
        findings.append("G2 at least one probed failure (WITS 403) must be recorded")
    if len(man.get("probed_not_used", [])) != 2:
        findings.append("G2 expected 2 probed-not-used endpoints recorded")
    return findings, info


# ------------------------------------------------------------------ G3 macro binding
def check_bound_p_formatting(main_tex: str, table_texts: dict[str, str], claims: dict) -> list[str]:
    """m2 guard: a bound p macro (value '<0.001') must not follow '=' (renders '=<')."""
    findings = []
    bound = sorted(n for n, c in claims.items() if str(c["value"]).startswith("<"))
    texts = {"paper/main.tex": main_tex}
    texts.update({f"paper/tables/{k}": v for k, v in table_texts.items()})
    for rel, text in texts.items():
        for name in bound:
            for m in re.finditer(r"\\" + re.escape(name) + r"(?!\w)", text):
                pre = text[max(0, m.start() - 6):m.start()]
                if re.search(r"=\s*$", pre):
                    findings.append(f"G3 bound p macro \\{name} follows '=' in {rel} (renders '=<')")
    return findings


def check_macro_binding():
    findings = []
    info = {}
    claims_doc = load_json(RESULTS / "macro_claims.json")
    claims = claims_doc.get("claims", [])
    by_name = {c["macro"]: c for c in claims}
    macros = parse_macros_tex((PAPER / "macros.tex").read_text(encoding="utf-8"))
    if len(by_name) != len(claims):
        findings.append("G3 duplicate macro names in claims")
    only_c = set(by_name) - set(macros)
    only_m = set(macros) - set(by_name)
    if only_c:
        findings.append(f"G3 claims-only macros: {sorted(only_c)[:10]}")
    if only_m:
        findings.append(f"G3 macros-only names: {sorted(only_m)[:10]}")
    res = load_json(RESULTS / "analysis_results.json")
    for name, c in by_name.items():
        path = c["path"]
        if path.startswith("literal:"):
            expected = path.split(":", 1)[1]
        else:
            try:
                raw = resolve_path(res, path)
            except Exception:                                # noqa: BLE001
                findings.append(f"G3 unresolvable path {path} for {name}")
                continue
            if raw is None:
                findings.append(f"G3 null value at {path} for {name}")
                continue
            expected = format_claim(raw, int(c["decimals"]), float(c["scale"]), bool(c["plus"]))
        if expected != str(c["value"]):
            findings.append(f"G3 claim value stale {name}: claim {c['value']} vs recomputed {expected}")
        if macros.get(name) != str(c["value"]):
            findings.append(f"G3 macro definition differs from claim {name}: {macros.get(name)} vs {c['value']}")
    main_text = (PAPER / "main.tex").read_text(encoding="utf-8")
    text = main_text
    for p in sorted(TABLES.glob("*.tex")):
        text += "\n" + p.read_text(encoding="utf-8")
    used = usage_names(text)
    used_sf = {u for u in used if u.startswith("Sf")}
    undefined = sorted(used_sf - set(macros))
    unused = sorted(set(macros) - used_sf)
    if undefined:
        findings.append(f"G3 undefined macros used: {undefined[:10]}")
    if unused:
        findings.append(f"G3 defined macros never used: {unused[:10]}")
    table_texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(TABLES.glob("*.tex"))}
    findings.extend(check_bound_p_formatting(main_text, table_texts, by_name))
    info.update({"n_macros": len(macros), "n_claims": len(claims), "n_used": len(used_sf),
                 "n_bound_p_macros": sum(1 for c in by_name.values() if str(c["value"]).startswith("<"))})
    return findings, info


# ------------------------------------------------------------------ G4 tables
def check_tables():
    findings = []
    main = (PAPER / "main.tex").read_text(encoding="utf-8")
    referenced = set(re.findall(r"\\input\{tables/([^}]+\.tex)\}", main))
    present = {p.name for p in TABLES.glob("*.tex")}
    if referenced - present:
        findings.append(f"G4 referenced table missing: {sorted(referenced - present)}")
    if present - referenced:
        findings.append(f"G4 table file not referenced: {sorted(present - referenced)}")
    if len(present) != 14:
        findings.append(f"G4 expected 14 table files, found {len(present)}")
    for name in sorted(present):
        text = (TABLES / name).read_text(encoding="utf-8")
        if "\\begin{tabular}" not in text or "\\bottomrule" not in text:
            findings.append(f"G4 {name}: missing tabular/bottomrule")
        stripped = re.sub(r"\\Sf[A-Za-z]+\{\}", " ", text)
        stripped = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", stripped)
        bad = re.findall(r"\d+\.\d+", stripped)
        if bad:
            findings.append(f"G4 {name}: literal decimal outside macro: {bad[:8]}")
        if name in REQUIRED_TABLE_PHRASES and REQUIRED_TABLE_PHRASES[name] not in norm_ws(text):
            findings.append(f"G4 {name}: required phrase missing: {REQUIRED_TABLE_PHRASES[name]!r}")
    table_texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(TABLES.glob("*.tex"))}
    findings.extend(check_table_row_families(table_texts))
    return findings, {"n_tables": len(present), "n_rows_checked": sum(
        1 for t in table_texts.values() for ln in t.splitlines()
        if ln.rstrip().endswith("\\\\") and "\\Sf" in ln)}


# ------------------------------------------------------------------ G4 table row -> macro family
_TBL_OUT = {"Inflation": "Inf", "GDP growth": "Grow"}
_TBL_PRED = {"Food imports": "Food", "Fuel imports": "Fuel", "Trade openness": "Trade",
             "Primary export share": "Prim", "Export HHI": "Hhi"}
_TBL_YEAR = {2008: "Eight", 2009: "Nine", 2019: "Nineteen", 2020: "Twenty", 2022: "TwentyTwo"}
_TBL_INC = {"High income": "High", "Upper-middle income": "Umc", "Lower-middle income": "Lmc",
            "Low income": "Low"}
_TBL_SERIES = {"Trade": "Trade", "Merchandise trade": "Merch", "Food imports": "FoodImp",
               "Fuel imports": "FuelImp", "Manufactures exports": "ManufExp", "Export HHI": "Hhi",
               "Inflation": "Infl", "Real GDP growth": "Growth", "Official exchange rate": "Fx",
               "Government expense": "GovExp"}
_TBL_DESC = {"Inflation, CPI": "Inf", "Real GDP growth": "Grow", "Food imports": "Food",
             "Fuel imports": "Fuel", "Food + fuel imports": "FoodFuel", "Trade": "Trade",
             "Food + fuel exports": "Prim", "Export product HHI": "Hhi",
             "Top HS2 chapter share": "TopOne", "Active HS2 chapters": "NProd",
             "Log GDP per capita PPP": "LogGdp", "Log population": "LogPop",
             "Exchange-rate depreciation": "XrDepr", "Current account": "CurAcc",
             "Reserves": "Reserves", "Gross capital formation": "Invest",
             "Government expense": "GovExp", "Urban population": "Urban"}
_TBL_COMP = {"Food imports": "Food", "Fuel imports": "Fuel", "Log GDP per capita PPP": "LogGdp",
             "Exchange-rate depreciation": "XrDepr", "Current account": "CurAcc",
             "Reserves": "Reserves", "Gross capital formation": "Invest"}
_TBL_SPEC = {"Bivariate": "Biv", "Income": "Inc", "Income + FX depreciation": "Exch",
             "Main controls": "Main", "Excl. extreme": "MainXc", "Fiscal extension": "Fis"}
_TBL_TYP = {"High food & high fuel": "Both", "High food only": "FoodOnly",
           "High fuel only": "FuelOnly", "Neither high": "Neither"}
_TBL_NL = {(2008, "inflation", "food_imports"): "EInfFood",
           (2008, "inflation", "trade_openness"): "EInfTrade",
           (2008, "inflation", "export_hhi"): "EInfHhi",
           (2008, "gdp_growth", "food_imports"): "EGrowFood",
           (2009, "inflation", "fuel_imports"): "NInfFuel",
           (2009, "gdp_growth", "food_imports"): "NGrowFood",
           (2020, "inflation", "fuel_imports"): "TInfFuel",
           (2020, "gdp_growth", "food_imports"): "TGrowFood",
           (2020, "gdp_growth", "trade_openness"): "TGrowTrade",
           (2022, "inflation", "food_imports"): "TTInfFood",
           (2022, "inflation", "export_hhi"): "TTInfHhi",
           (2022, "gdp_growth", "food_imports"): "TTGrowFood"}
_TBL_NL_OUT = {"Infl": "inflation", "Growth": "gdp_growth"}
_TBL_NL_PRED = {"food imp.": "food_imports", "fuel imp.": "fuel_imports",
                "trade open.": "trade_openness", "export HHI": "export_hhi"}


def _cell_label(cell: str) -> str:
    s = cell.strip().replace("\\%", "%").replace("\\&", "&")
    return re.sub(r"\s*\(.*$", "", s).strip()


def _row_prefixes(name: str, labels: list[str], state: dict) -> list[str] | None:
    """Expected macro-name prefixes for one table row, derived from its label cells."""
    lab = [_cell_label(c) for c in labels]
    if not lab or not lab[0]:
        return None
    if name == "tab_coverage.tex":
        tok = _TBL_SERIES.get(lab[0])
        return [f"Lag{tok}"] if tok else None
    if name == "tab_coverage_income.tex":
        s = _TBL_SERIES.get(lab[0]) if len(lab) > 1 else None
        inc = _TBL_INC.get(lab[1]) if len(lab) > 1 else None
        return [f"IncLag{s}{inc}"] if s and inc else None
    if name == "tab_cs_controls.tex":
        out = _TBL_OUT.get(lab[0])
        if out:
            state["out"] = out
        out = state.get("out")
        pred_label, _, spec_label = (lab[1] if len(lab) > 1 else "").partition(":")
        pred = _TBL_PRED.get(pred_label.strip())
        spec = _TBL_SPEC.get(spec_label.strip())
        return [f"XTwentyTwo{out}{pred}{spec}"] if out and pred and spec else None
    if name == "tab_cs_main.tex":
        out, pred = _TBL_OUT.get(lab[0]), _TBL_PRED.get(lab[1]) if len(lab) > 1 else None
        return [f"XTwentyTwo{out}{pred}"] if out and pred else None
    if name == "tab_cs_shocks.tex":
        y = _TBL_YEAR.get(int(lab[0])) if lab[0].isdigit() else None
        out = _TBL_OUT.get(lab[1]) if len(lab) > 1 else None
        pred = _TBL_PRED.get(lab[2]) if len(lab) > 2 else None
        return [f"X{y}{out}{pred}"] if y and out and pred else None
    if name == "tab_food_vs_fuel.tex":
        y = _TBL_YEAR.get(int(lab[0])) if lab[0].isdigit() else None
        out = _TBL_OUT.get(lab[1]) if len(lab) > 1 else None
        return [f"Ff{y}{out}"] if y and out else None
    if name == "tab_nonlinear.tex":
        y = _TBL_YEAR.get(int(lab[0])) if lab[0].isdigit() else None
        left, _, right = (lab[1] if len(lab) > 1 else "").partition(" vs ")
        out = _TBL_NL_OUT.get(left.strip())
        pred = _TBL_NL_PRED.get(right.strip())
        tok = _TBL_NL.get((int(lab[0]), out, pred)) if y and out and pred else None
        return [f"Nl{tok}"] if tok else None
    if name == "tab_panel_fe.tex":
        out = _TBL_OUT.get(lab[0])
        pred = lab[1] if len(lab) > 1 else ""
        if not out:
            return None
        if pred == "Export HHI":
            return [f"HP{out}"]
        p = _TBL_PRED.get(pred)
        return [f"PF{out}{p}"] if p else None
    if name == "tab_typology.tex":
        tok = _TBL_TYP.get(lab[0])
        return [f"Typ{tok}"] if tok else None
    if name in ("tab_decomp_income.tex", "tab_decomp_vulnerable.tex"):
        pre = "DecIncInf" if name == "tab_decomp_income.tex" else "DecVulnInf"
        tok = _TBL_COMP.get(lab[0])
        if tok:
            return [f"{pre}{tok}"]
        tail = {"Mean inflation": ["Mean"], "Observed gap": ["Gap"],
                "Explained": ["Expl", "Share"], "Unexplained": ["Unexpl"]}.get(lab[0])
        return [f"{pre}{t}" for t in tail] if tail else None
    if name == "tab_descriptives.tex":
        tok = _TBL_DESC.get(lab[0])
        return [f"D{tok}"] if tok else None
    if name == "tab_exposure.tex":
        if lab[0] == "All economies":
            return ["Bs", "W"]
        inc = _TBL_INC.get(lab[0])
        return [f"Inc{inc}"] if inc else None
    return None


def check_table_row_families(table_texts: dict[str, str]) -> list[str]:
    """m4 / C6b-C6c: macros in one table row must belong to the family its label names."""
    findings: list[str] = []
    for name, text in sorted(table_texts.items()):
        state: dict = {"out": None}
        for ln in text.splitlines():
            if not ln.rstrip().endswith("\\\\") or "\\Sf" not in ln:
                continue
            line = ln.rstrip()[:-2].strip()
            cells = re.split(r"(?<!\\)&", line)
            labels = []
            for c in cells:
                if "\\Sf" in c:
                    break
                labels.append(c)
            prefixes = _row_prefixes(name, labels, state)
            if not prefixes:
                continue
            macros = re.findall(r"\\Sf([A-Za-z]+)", line)
            bad = [m for m in macros if not any(m.startswith(p) for p in prefixes)]
            if bad:
                findings.append(f"G4 {name}: row {labels[0].strip()!r} carries macros outside its family "
                                f"{prefixes!r}: {bad[:6]}")
    return findings


# ------------------------------------------------------------------ G5 prose
def check_prose():
    findings = []
    main = (PAPER / "main.tex").read_text(encoding="utf-8")
    prose_lint = ec.latex_prose_for_lint(main)
    for phrase, clause in ec.causal_lint_en(prose_lint):
        findings.append(f"G5 English causal verb '{phrase}' in: {clause[:120]}")
    body = main.split("\\begin{document}", 1)[1] if "\\begin{document}" in main else main
    body = ec.strip_latex_comments(body)
    body = strip_floats(body)
    body = re.sub(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", body)
    body = re.sub(r"\\(?:ref|label|eqref|input|include)\{[^}]*\}", " ", body)
    body = re.sub(r"\\Sf[A-Za-z]+\{\}", " ", body)
    body = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", body)
    res = load_json(RESULTS / "analysis_results.json")
    pool = ec.build_decimal_pool(res)
    toks = ec.decimal_tokens(body)
    bad = sorted({t for t in toks if t not in pool})
    if bad:
        findings.append(f"G5 prose decimals outside results pool: {bad[:12]}")
    norm = norm_ws(main).lower()
    for phrase in REQUIRED_PROSE_PHRASES:
        if norm_ws(phrase).lower() not in norm:
            findings.append(f"G5 required prose phrase missing: {phrase!r}")
    return findings, {"n_prose_decimals": len(toks), "n_outside_pool": len(bad)}


# ------------------------------------------------------------------ G6 Korean
def check_korean():
    findings = []
    kr = STUDY / "manuscript_kr.md"
    if not kr.is_file():
        return ["G6 manuscript_kr.md missing"], {}
    text = kr.read_text(encoding="utf-8")
    res = load_json(RESULTS / "analysis_results.json")
    pool = ec.build_decimal_pool(res)
    for tok in ec.find_decimals_outside_pool(text, pool=pool):
        findings.append(f"G6 Korean decimal outside results pool: {tok}")
    for phrase, clause in ec.causal_lint_kr(text):
        findings.append(f"G6 Korean causal verb '{phrase}' in: {clause[:120]}")
    for phrase in KR_REQUIRED_PHRASES:
        if phrase not in text:
            findings.append(f"G6 Korean required phrase missing: {phrase!r}")
    return findings, {"n_decimals": len(ec.decimal_tokens(text))}


# ------------------------------------------------------------------ G7 re-derivation
def _real_iso():
    payload = load_json(RAW / "wb" / "country_metadata.json")
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
    return {r["id"] for r in rows if (r.get("region") or {}).get("id") not in (None, "NA")}


def _raw_wdi():
    out = {}
    for code in WDI_FIELDS:
        payload = load_json(RAW / "wb" / f"{code}.json")
        recs = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        d = {}
        for r in recs:
            iso = r.get("countryiso3code")
            v = fnum(r.get("value"))
            if iso and v is not None:
                d[(iso, int(r["date"]))] = v
        out[code] = d
    return out


def _bound(value, bound: str):
    if value is None:
        return None
    if bound == "percent":
        return None if (value < 0.0 or value > 100.0) else value
    if bound == "nonneg":
        return None if value < 0.0 else value
    if bound == "positive":
        return None if value <= 0.0 else value
    return value


def _raw_hhi(real: set[str]):
    rep = load_json(RAW / "comtrade" / "reporters.json")
    code_to_iso = {}
    for r in rep.get("results", []):
        iso = r.get("reporterCodeIsoAlpha3")
        code = r.get("reporterCode")
        if iso in real and code is not None and not r.get("isGroup"):
            code_to_iso[int(code)] = iso
    hhi = {}
    for year in COMTRADE_YEARS:
        blob = load_json(RAW / "comtrade" / f"exports_hs2_{year}.json")
        by_rep = defaultdict(dict)
        for r in blob.get("rows", []):
            code = str(r.get("cmdCode") or "").strip()
            if not code.isdigit() or len(code) != 2:
                continue
            ch = int(code)
            if ch < 1 or ch > 97:
                continue
            v = fnum(r.get("primaryValue"))
            if v is None or v < 0:
                continue
            repc = int(r.get("reporterCode"))
            by_rep[repc][code] = by_rep[repc].get(code, 0.0) + v
        for repc, chapters in by_rep.items():
            iso = code_to_iso.get(repc)
            if iso is None:
                continue
            vals = {k: v for k, v in chapters.items() if v > 0}
            total = float(sum(vals.values()))
            if total <= 0 or not vals:
                continue
            shares = {k: v / total for k, v in vals.items()}
            h = 10000.0 * sum(s * s for s in shares.values())
            top_ch, top_sh = max(shares.items(), key=lambda kv: kv[1])
            rec = {"iso": iso, "year": year, "total": total, "n": len(vals),
                   "hhi": h, "top1": 100.0 * top_sh, "top_ch": top_ch}
            prev = hhi.get((iso, year))
            if prev is None or rec["total"] > prev["total"]:
                hhi[(iso, year)] = rec
    return hhi


def _expected_panel_cells(iso: str, year: int, wdi: dict, hhi: dict):
    vals = {}
    for code, (name, bound) in WDI_FIELDS.items():
        vals[name] = _bound(wdi[code].get((iso, year)), bound)
    vals["log_gdp_pc"] = (math.log(vals["gdp_pc_ppp"])
                          if vals["gdp_pc_ppp"] is not None and vals["gdp_pc_ppp"] > 0 else None)
    vals["log_pop"] = (math.log(vals["pop_total"])
                       if vals["pop_total"] is not None and vals["pop_total"] > 0 else None)
    fx_t = vals["fx_rate"]
    fx_prev = wdi["PA.NUS.FCRF"].get((iso, year - 1))
    if fx_t is not None and fx_t > 0 and fx_prev is not None and fx_prev > 0:
        vals["xr_depr"] = 100.0 * (math.log(fx_t) - math.log(fx_prev))
    else:
        vals["xr_depr"] = None
    if vals["food_imports"] is not None and vals["fuel_imports"] is not None:
        vals["food_fuel_imports"] = vals["food_imports"] + vals["fuel_imports"]
    else:
        vals["food_fuel_imports"] = None
    if vals["food_exports"] is not None and vals["fuel_exports"] is not None:
        vals["primary_export_share"] = vals["food_exports"] + vals["fuel_exports"]
    else:
        vals["primary_export_share"] = None
    hr = hhi.get((iso, year))
    vals["export_hhi"] = hr["hhi"] if hr else None
    vals["export_top1_share"] = hr["top1"] if hr else None
    vals["export_n_products"] = hr["n"] if hr else None
    vals["export_total_usd"] = hr["total"] if hr else None
    return vals


def _read_processed(name):
    with (PROC / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def expected_core_complete_2022(iso: str, wdi: dict, hhi: dict) -> bool:
    """m4 / B5b: re-derive has_core_complete_2022 from the raw 2022 cells."""
    cells = _expected_panel_cells(iso, REF_YEAR, wdi, hhi)
    return all(cells[c] is not None for c in CORE_COMPLETE_2022_FIELDS)


def core_complete_flag_findings(ec_rows, wdi: dict, hhi: dict) -> list[str]:
    findings = []
    for er in ec_rows:
        iso = er["iso3"]
        exp = expected_core_complete_2022(iso, wdi, hhi)
        if str(er.get("has_core_complete_2022")) != str(exp):
            findings.append(f"G7 economy_coverage has_core_complete_2022 mismatch {iso}: "
                            f"{er.get('has_core_complete_2022')} vs {exp}")
    return findings


def check_rederive():
    findings = []
    info = {}
    real = _real_iso()
    wdi = _raw_wdi()
    hhi = _raw_hhi(real)
    # ---- HHI file ----
    hhi_rows = _read_processed("hhi.csv")
    hhi_checked = 0
    seen = set()
    for hr in hhi_rows:
        iso, year = hr["iso3"], int(hr["year"])
        exp = hhi.get((iso, year))
        if exp is None:
            findings.append(f"G7 hhi row has no raw source {iso} {year}")
            continue
        seen.add((iso, year))
        for field, key in (("export_total_usd", "total"), ("n_products", "n"),
                           ("export_hhi", "hhi"), ("export_top1_share", "top1")):
            pv = fnum(hr.get(field))
            if pv is None or abs(pv - exp[key]) > 1e-7 * max(1.0, abs(exp[key])):
                findings.append(f"G7 hhi mismatch {iso} {year} {field}: raw {exp[key]} processed {pv}")
            hhi_checked += 1
        if hr.get("export_top_chapter") != exp["top_ch"]:
            findings.append(f"G7 hhi top chapter mismatch {iso} {year}")
        hhi_checked += 1
        if not (0.0 <= exp["hhi"] <= 10000.000001):
            findings.append(f"G7 hhi outside 0-10000 {iso} {year}: {exp['hhi']}")
        if exp["n"] < 1 or exp["total"] <= 0:
            findings.append(f"G7 hhi degenerate source {iso} {year}")
    if len(seen) != len(hhi_rows):
        findings.append(f"G7 duplicate hhi rows: {len(hhi_rows) - len(seen)}")
    counts_by_year = Counter(str(y) for _, y in hhi)
    if counts_by_year["2008"] != 167 or counts_by_year["2019"] != 170 or counts_by_year["2022"] != 166:
        findings.append(f"G7 hhi counts by year mismatch: {dict(counts_by_year)}")
    info["hhi_cells_checked"] = hhi_checked

    # ---- panel ----
    panel = _read_processed("panel.csv")
    p_checked = 0
    for pr in panel:
        iso, year = pr["iso3"], int(pr["year"])
        if iso not in real:
            findings.append(f"G7 panel non-real economy {iso}")
            continue
        if year not in PANEL_YEARS:
            findings.append(f"G7 panel year outside 2000-2023 {year}")
        exp = _expected_panel_cells(iso, year, wdi, hhi)
        for field, ev in exp.items():
            pv = fnum(pr.get(field))
            if (ev is None) != (pv is None):
                findings.append(f"G7 panel presence mismatch {iso} {year} {field}: raw {ev} processed {pv}")
            elif ev is not None and abs(ev - pv) > 1e-7 * max(1.0, abs(ev)):
                findings.append(f"G7 panel value mismatch {iso} {year} {field}: raw {ev} processed {pv}")
            p_checked += 1
    info["panel_cells_checked"] = p_checked

    # ---- cross_section.csv: re-derive directly from raw and check against panel ----
    xs_rows = _read_processed("cross_section.csv")
    if len(xs_rows) != 217:
        findings.append(f"G7 cross_section rows {len(xs_rows)} != 217")
    if {r["iso3"] for r in xs_rows} != real:
        findings.append("G7 cross_section economy set differs from the 217 real economies")
    panel22 = {r["iso3"]: r for r in panel if int(r["year"]) == REF_YEAR}
    xs_checked = 0
    for xr in xs_rows:
        iso = xr["iso3"]
        if int(xr["year"]) != REF_YEAR:
            findings.append(f"G7 cross_section year not 2022 for {iso}")
        exp = _expected_panel_cells(iso, REF_YEAR, wdi, hhi)
        for field, ev in exp.items():
            pv = fnum(xr.get(field))
            if (ev is None) != (pv is None):
                findings.append(f"G7 cross_section presence mismatch {iso} {field}: raw {ev} processed {pv}")
            elif ev is not None and abs(ev - pv) > 1e-7 * max(1.0, abs(ev)):
                findings.append(f"G7 cross_section value mismatch {iso} {field}: raw {ev} processed {pv}")
            xs_checked += 1
            if iso in panel22:
                ppv = fnum(panel22[iso].get(field))
                if (ppv is None) != (pv is None) or (pv is not None and abs(ppv - pv) > 1e-9 * max(1.0, abs(pv))):
                    findings.append(f"G7 cross_section vs panel mismatch {iso} {field}")
    info["cross_section_cells_checked"] = xs_checked

    # ---- coverage_lag.csv ----
    lag_rows = _read_processed("coverage_lag.csv")
    if len(lag_rows) != 217 * 21:
        findings.append(f"G7 coverage_lag rows {len(lag_rows)} != 4557")
    lag_checked = 0
    for lr in lag_rows:
        iso, s = lr["iso3"], lr["series"]
        if s.startswith("WDI:"):
            code = s.split(":", 1)[1]
            obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
        elif s == "COMTRADE:export_hhi":
            obs = [y for y in COMTRADE_YEARS if (iso, y) in hhi]
        else:
            findings.append(f"G7 unknown coverage series {s}")
            continue
        if obs:
            ly = max(obs)
            lag = LAG_REF_YEAR - ly
            status = "current" if lag == 0 else ("lag1_2" if lag <= 2 else "stale_gt2")
        else:
            ly, lag, status = "", -1, "never"
        pv_ly = lr["latest_year"]
        exp_ly = "" if ly == "" else str(ly)
        if pv_ly != exp_ly or int(lr["lag_years"]) != lag or lr["status"] != status:
            findings.append(f"G7 coverage row mismatch {iso} {s}: expected {(exp_ly, lag, status)} "
                            f"got {(pv_ly, lr['lag_years'], lr['status'])}")
        lag_checked += 1
    info["coverage_lag_rows_checked"] = lag_checked

    # ---- economy_coverage.csv ----
    ec_rows = _read_processed("economy_coverage.csv")
    if len(ec_rows) != 217:
        findings.append(f"G7 economy_coverage rows {len(ec_rows)} != 217")
    ec_checked = 0
    for er in ec_rows:
        iso = er["iso3"]
        obs_count = 0
        for s in ["WDI:" + code for code in WDI_FIELDS] + ["COMTRADE:export_hhi"]:
            if s.startswith("WDI:"):
                code = s.split(":", 1)[1]
                obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
            else:
                obs = [y for y in COMTRADE_YEARS if (iso, y) in hhi]
            if obs:
                ly = max(obs)
                lag = LAG_REF_YEAR - ly
                st = "current" if lag == 0 else ("lag1_2" if lag <= 2 else "stale_gt2")
            else:
                st = "never"
            if st == "current":
                obs_count += 1
        if int(er["n_series_current"]) != obs_count:
            findings.append(f"G7 economy_coverage n_series_current mismatch {iso}")
        for flag, cond in (
            ("has_trade_2024", (iso, 2024) in wdi["NE.TRD.GNFS.ZS"]),
            ("has_food_2024", (iso, 2024) in wdi["TM.VAL.FOOD.ZS.UN"]),
            ("has_hhi_2022", (iso, 2022) in hhi),
            ("has_hhi_2008", (iso, 2008) in hhi),
            ("has_inflation_2022", _bound(wdi["FP.CPI.TOTL.ZG"].get((iso, 2022)), "signed") is not None),
            ("has_growth_2022", _bound(wdi["NY.GDP.MKTP.KD.ZG"].get((iso, 2022)), "signed") is not None),
        ):
            if str(er[flag]) != str(cond):
                findings.append(f"G7 economy_coverage {flag} mismatch {iso}: {er[flag]} vs {cond}")
            ec_checked += 1
    findings.extend(core_complete_flag_findings(ec_rows, wdi, hhi))
    ec_checked += len(ec_rows)
    info["economy_coverage_cells_checked"] = ec_checked
    return findings, info


# ------------------------------------------------------------------ G8 PDF
def check_pdf():
    findings = []
    info = {}
    pdf = PAPER / "main.pdf"
    if not pdf.is_file():
        return ["G8 paper/main.pdf missing"], info
    doc = pymupdf.open(pdf)
    n_pages = len(doc)
    info["pages"] = n_pages
    if n_pages != PAGE_COUNT:
        findings.append(f"G8 page count {n_pages} != recorded constant {PAGE_COUNT}")
    text = "\n".join(p.get_text() for p in doc)
    info["pdf_chars"] = len(text)
    if "??" in text:
        findings.append("G8 unresolved reference '??' in PDF text")
    if "undefined" in text.lower():
        findings.append("G8 'undefined' in PDF text")
    if "=<" in text:
        findings.append("G8 '=<' typesetting in PDF text (bound p macro printed after '=')")
    claims = load_json(RESULTS / "macro_claims.json")["claims"]
    bound = [c["macro"] for c in claims if str(c["value"]).startswith("<")]
    main_tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    n_bound_used = sum(len(re.findall(r"\\" + re.escape(b) + r"(?!\w)", main_tex)) for b in bound)
    n_bound_ok = len(re.findall(r"p\s*<\s*0?\.001", text))
    info["bound_p_used"] = n_bound_used
    info["bound_p_ok"] = n_bound_ok
    if n_bound_ok != n_bound_used:
        findings.append(f"G8 bound p values printed as 'p < 0.001': {n_bound_ok} != {n_bound_used} uses in main.tex")
    missing = []
    compact = re.sub(r"\s+", "", text)
    for c in claims:
        v = str(c["value"])
        if v.startswith("<") or len(v) < 2:
            continue
        if v not in text and v.replace(" ", "") not in compact:
            missing.append(f"{c['macro']}={v}")
    if missing:
        findings.append(f"G8 claim values not found in PDF text: {missing[:12]}")
    sizes = Counter()
    page_dom = []
    min_long = 99.0
    for p in doc:
        pc = Counter()
        for b in p.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                spans = [s for s in line.get("spans", []) if s["text"].strip()]
                if not spans:
                    continue
                line_text = "".join(s["text"] for s in spans)
                line_size = max(s["size"] for s in spans)
                if len(line_text) > 15:
                    min_long = min(min_long, line_size)
                for s in spans:
                    pc[round(s["size"], 1)] += len(s["text"])
                    sizes[round(s["size"], 1)] += len(s["text"])
        page_dom.append(pc.most_common(1)[0][0] if pc else None)
    dom_global = sizes.most_common(1)[0][0] if sizes else None
    info["dominant_pt"] = dom_global
    info["min_long_line_pt"] = min_long
    info["table_dominated_pages"] = sum(1 for d in page_dom if d is not None and d < BODY_PT - 0.1)
    if dom_global is None or abs(dom_global - BODY_PT) > 0.1:
        findings.append(f"G8 global dominant font size {dom_global} != {BODY_PT}")
    if min_long + 0.05 < MIN_LINE_PT:
        findings.append(f"G8 a text line >15 chars is set at {min_long} pt (< {MIN_LINE_PT})")
    if info["table_dominated_pages"] > MAX_TABLE_PAGES:
        findings.append(f"G8 {info['table_dominated_pages']} pages dominated below {BODY_PT} pt "
                        f"(> {MAX_TABLE_PAGES})")
    log = PAPER / "main.log"
    if log.is_file():
        bad = [ln for ln in log.read_text(encoding="utf-8", errors="ignore").splitlines()
               if re.search(r"(Overfull|Underfull|LaTeX Warning|Package .* Warning|^! )", ln)]
        info["log_warning_lines"] = len(bad)
        if bad:
            findings.append(f"G8 TeX log contains warnings: {bad[:5]}")
    else:
        findings.append("G8 paper/main.log missing (compile with --keep-logs)")
    return findings, info


# ------------------------------------------------------------------ G9 ZIP
def check_zip():
    findings = []
    info = {}
    zp = STUDY / ZIP_NAME
    if not zp.is_file():
        return [f"G9 {ZIP_NAME} missing"], info
    try:
        with zipfile.ZipFile(zp) as z:
            if z.testzip() is not None:
                findings.append("G9 zip testzip() returned a bad entry")
            names = z.namelist()
            info["entries"] = len(names)
            if names != sorted(names):
                findings.append("G9 zip entries not sorted")
            for n in names:
                if not n.startswith(ZIP_PREFIX + "/"):
                    findings.append(f"G9 zip entry outside prefix: {n}")
                    continue
                rel = n[len(ZIP_PREFIX) + 1:]
                p = STUDY / rel
                if not p.is_file():
                    findings.append(f"G9 zip entry without folder file: {n}")
                elif z.read(n) != p.read_bytes():
                    findings.append(f"G9 zip entry bytes differ from folder: {rel}")
                if any(bad in rel for bad in ("__pycache__", ".pytest_cache", "independent_verification_report.md",
                                              "audit_response.md")):
                    findings.append(f"G9 forbidden entry in zip: {rel}")
    except zipfile.BadZipFile:
        findings.append("G9 zip is corrupt")
    return findings, info


# ------------------------------------------------------------------ G10 consistency / reproduction
def check_static_consistency():
    findings = []
    info = {}
    res = load_json(RESULTS / "analysis_results.json")
    cov = res["coverage"]
    sl = {r["series"]: r for r in cov["series_lag"]}
    # coverage partitions
    total_series_rows = sum(r["n_economies"] for r in cov["series_lag"])
    if total_series_rows != 217 * 21:
        findings.append(f"G10 series-lag rows sum {total_series_rows} != 4557")
    for r in cov["series_lag"]:
        if sum(r["counts"].values()) != r["n_economies"]:
            findings.append(f"G10 status partition mismatch for {r['series']}")
    hc = cov["hhi_coverage"]
    if sum(hc["counts_by_year"].values()) != res["meta"]["hhi_rows"]:
        findings.append("G10 HHI year counts do not sum to hhi_rows")
    if sum(x["n"] for x in hc["by_income"]) != 217:
        findings.append("G10 HHI by-income N does not sum to 217")
    bs = cov["blind_spot_summary"]
    if sum(x["n_complete"] for x in bs["core_complete_by_income"].values()) != bs["core_complete_n"]:
        findings.append("G10 core-complete by income does not sum to core_complete_n")
    if bs["core_complete_n"] != sum(1 for r in _read_processed("economy_coverage.csv")
                                    if r["has_core_complete_2022"] == "True"):
        findings.append("G10 core_complete_n differs from economy_coverage.csv")
    # rankings match sorted tables
    rank = cov["rankings"]
    food_inc = [r for r in cov["series_lag_by_income"] if r["series"] == "WDI:TM.VAL.FOOD.ZS.UN"]
    top = max(food_inc, key=lambda r: r["share_stale_or_never"])
    if rank["food_stale_top_income"]["group"] != top["income_group"]:
        findings.append("G10 food_stale_top_income ranking mismatch")
    hhi_inc = hc["by_income"]
    low = min(hhi_inc, key=lambda r: r["share_2022"])
    if rank["hhi_lowest_income"]["group"] != low["income_group"]:
        findings.append("G10 hhi_lowest_income ranking mismatch")
    inc22 = {r["income_group"]: r for r in cov["by_income_2022"]}
    for key, field, fn in (("food_median_top_income", "food_imports", max),
                           ("fuel_median_top_income", "fuel_imports", max),
                           ("hhi_median_top_income", "export_hhi", max),
                           ("inflation_median_top_income", "inflation", max)):
        g = fn(inc22, key=lambda k: inc22[k][field]["median"])
        if rank[key]["group"] != g:
            findings.append(f"G10 {key} ranking mismatch")
    g_low = min(inc22, key=lambda k: inc22[k]["inflation"]["median"])
    if rank["inflation_median_low_income"]["group"] != g_low:
        findings.append("G10 inflation_median_low_income ranking mismatch")
    # model N and macro families
    cs = res["cross_section"]["models"]
    for m in cs:
        a = m.get("main")
        if a and a["n"] > m["n_outcome"]:
            findings.append(f"G10 model N exceeds outcome N: {m['year']} {m['outcome']} {m['predictor']}")
    figs = sorted(p.name for p in (STUDY / "figures").glob("*.png"))
    main = (PAPER / "main.tex").read_text(encoding="utf-8")
    for f in figs:
        if f"figures/{f}" not in main:
            findings.append(f"G10 figure not referenced in main.tex: {f}")
    claims_doc = load_json(RESULTS / "macro_claims.json")["claims"]
    claims = {c["macro"]: c for c in claims_doc}
    YT = {2008: "Eight", 2009: "Nine", 2019: "Nineteen", 2020: "Twenty", 2022: "TwentyTwo"}
    OT = {"inflation": "Inf", "gdp_growth": "Grow"}
    PT = {"food_imports": "Food", "fuel_imports": "Fuel", "trade_openness": "Trade",
          "primary_export_share": "Prim", "export_hhi": "Hhi"}
    cs_index = {(m["year"], m["outcome"], m["predictor"]): i for i, m in enumerate(cs)}
    for m in cs:
        pref = f"SfX{YT[m['year']]}{OT[m['outcome']]}{PT[m['predictor']]}Main"
        if pref not in claims:
            findings.append(f"G10 missing cross-section main macro {pref}")
    rx_cs = re.compile(r"^SfX(Eight|Nine|Nineteen|Twenty|TwentyTwo)(Inf|Grow)(Food|Fuel|Trade|Prim|Hhi)")
    for nm, c in claims.items():
        mm = rx_cs.match(nm)
        if not mm or c["path"].startswith("literal:"):
            continue
        inv_y = {v: k for k, v in YT.items()}
        inv_o = {v: k for k, v in OT.items()}
        inv_p = {v: k for k, v in PT.items()}
        pm = re.match(r"^cross_section\.models\.(\d+)\.", c["path"])
        if not pm or int(pm.group(1)) != cs_index[(inv_y[mm.group(1)], inv_o[mm.group(2)], inv_p[mm.group(3)])]:
            findings.append(f"G10 cross-section macro routes to wrong model: {nm} -> {c['path']}")
    pf_index = {(m["outcome"], m["predictor"]): i for i, m in enumerate(res["panel_fe"]["models"])}
    rx_pf = re.compile(r"^SfPF(Inf|Grow)(Food|Fuel|Trade|Prim)")
    for nm, c in claims.items():
        mm = rx_pf.match(nm)
        if not mm or c["path"].startswith("literal:"):
            continue
        inv_o = {v: k for k, v in OT.items()}
        inv_p = {v: k for k, v in PT.items()}
        pm = re.match(r"^panel_fe\.models\.(\d+)\.", c["path"])
        if not pm or int(pm.group(1)) != pf_index[(inv_o[mm.group(1)], inv_p[mm.group(2)])]:
            findings.append(f"G10 panel macro routes to wrong model: {nm} -> {c['path']}")
    hp_index = {m["outcome"]: i for i, m in enumerate(res["hhi_panel"]["models"])}
    rx_hp = re.compile(r"^SfHP(Inf|Grow)")
    for nm, c in claims.items():
        mm = rx_hp.match(nm)
        if not mm or c["path"].startswith("literal:"):
            continue
        inv_o = {v: k for k, v in OT.items()}
        pm = re.match(r"^hhi_panel\.models\.(\d+)\.", c["path"])
        if not pm or int(pm.group(1)) != hp_index[inv_o[mm.group(1)]]:
            findings.append(f"G10 HHI panel macro routes to wrong model: {nm} -> {c['path']}")
    NL_TOK = {(2008, "inflation", "food_imports"): "EInfFood",
              (2008, "inflation", "trade_openness"): "EInfTrade",
              (2008, "inflation", "export_hhi"): "EInfHhi",
              (2008, "gdp_growth", "food_imports"): "EGrowFood",
              (2009, "inflation", "fuel_imports"): "NInfFuel",
              (2009, "gdp_growth", "food_imports"): "NGrowFood",
              (2020, "inflation", "fuel_imports"): "TInfFuel",
              (2020, "gdp_growth", "food_imports"): "TGrowFood",
              (2020, "gdp_growth", "trade_openness"): "TGrowTrade",
              (2022, "inflation", "food_imports"): "TTInfFood",
              (2022, "inflation", "export_hhi"): "TTInfHhi",
              (2022, "gdp_growth", "food_imports"): "TTGrowFood"}
    inv_nl = {v: k for k, v in NL_TOK.items()}
    nl_index = {(int(p["year"]), p["outcome"], p["predictor"]): i
                for i, p in enumerate(res["nonlinear"]["pairs"])}
    rx_nl = re.compile(r"^SfNl([A-Za-z]+)")
    for nm, c in claims.items():
        mm = rx_nl.match(nm)
        if not mm or c["path"].startswith("literal:"):
            continue
        # match longest token prefix
        tok = next((t for t in inv_nl if nm.startswith("SfNl" + t)), None)
        if tok is None:
            findings.append(f"G10 nonlinear macro has unknown token: {nm}")
            continue
        pm = re.match(r"^nonlinear\.pairs\.(\d+)\.", c["path"])
        if not pm or int(pm.group(1)) != nl_index[inv_nl[tok]]:
            findings.append(f"G10 nonlinear macro routes to wrong pair: {nm} -> {c['path']}")
    ff_index = {(m["year"], m["outcome"]): i for i, m in enumerate(res["food_vs_fuel"]["models"])}
    rx_ff = re.compile(r"^SfFf(Eight|Nine|Twenty|TwentyTwo)(Inf|Grow)")
    for nm, c in claims.items():
        mm = rx_ff.match(nm)
        if not mm or c["path"].startswith("literal:"):
            continue
        inv_y = {v: k for k, v in YT.items() if k in (2008, 2009, 2020, 2022)}
        inv_o = {v: k for k, v in OT.items()}
        pm = re.match(r"^food_vs_fuel\.models\.(\d+)\.", c["path"])
        if not pm or int(pm.group(1)) != ff_index[(inv_y[mm.group(1)], inv_o[mm.group(2)])]:
            findings.append(f"G10 food-vs-fuel macro routes to wrong model: {nm} -> {c['path']}")
    # analysis rerun byte-identical
    before = hashlib.sha256((RESULTS / "analysis_results.json").read_bytes()).hexdigest()
    subprocess.run([sys.executable, "src/analysis.py"], cwd=str(STUDY), check=True,
                   stdout=subprocess.DEVNULL)
    after = hashlib.sha256((RESULTS / "analysis_results.json").read_bytes()).hexdigest()
    info["analysis_sha256"] = after
    if before != after:
        findings.append("G10 analysis.py rerun changed results JSON bytes")
    # figure regeneration byte-identical
    fig_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted((STUDY / "figures").glob("*.png"))}
    subprocess.run([sys.executable, "src/make_figures.py"], cwd=str(STUDY), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fig_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted((STUDY / "figures").glob("*.png"))}
    if fig_hashes != fig_after:
        findings.append("G10 make_figures.py regeneration changed figure bytes")
    for p in sorted((STUDY / "figures").glob("*.png")):
        q = PAPER / "figures" / p.name
        if q.is_file() and p.read_bytes() != q.read_bytes():
            findings.append(f"G10 paper figure copy differs after regeneration: {p.name}")
    # bibliography binding
    bv_path = RESULTS / "bib_verification.json"
    if not bv_path.is_file():
        findings.append("G10 results/bib_verification.json missing")
    else:
        bv = load_json(bv_path)
        if bv.get("verdict") != "PASS":
            findings.append("G10 bib_verification verdict is not PASS")
        if bv.get("n_matched") != bv.get("n_entries") or bv.get("n_cited") != bv.get("n_entries"):
            findings.append("G10 bib_verification counts not all matched/cited")
        if bv.get("uncited_entries"):
            findings.append(f"G10 uncited bibliography entries: {bv['uncited_entries']}")
        cur = {"refs_bib_sha256": hashlib.sha256((PAPER / "refs.bib").read_bytes()).hexdigest(),
               "main_tex_sha256": hashlib.sha256((PAPER / "main.tex").read_bytes()).hexdigest()}
        if bv.get("inputs") != cur:
            findings.append("G10 bib_verification inputs hashes != current refs.bib/main.tex (rerun verify_bib.py)")
    return findings, info


def check_derived_macros(emitted, recomputed, tol=1e-9):
    """P1: derived-only macros recomputed independently by plain arithmetic."""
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


def check_required_document_tokens(texts, required=None):
    """P3: required headline numeric tokens in README.md / manuscript_kr.md."""
    required = REQUIRED_DOC_TOKENS if required is None else required
    errors = []
    for name in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md"):
        text = texts.get(name)
        if text is None:
            continue
        for tok in required.get(name, []):
            if re.search(r"(?<![\d.])" + re.escape(tok) + r"(?![\d.])", text) is None:
                errors.append(f"{name}: required token {tok} missing from the document")
    return errors


# ------------------------------------------------------------------ G11 docs binding (hardened)
SUMMARY_DOCS = ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md")


def _norm_dash(s: str) -> str:
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")


def _num_rx(s: str) -> str:
    """Regex for one formatted number string: sign-tolerant, not inside another number."""
    s = str(s).lstrip("+")
    neg = s.startswith("-")
    body = s[1:] if neg else s
    rx = re.escape(body)
    return ("[-−]" + rx) if neg else ("[+]?" + rx)


def _seq_rx(parts, gap: int = 60) -> str:
    """Regex for an ordered sequence of formatted numbers within `gap` characters each."""
    rx = r"(?<![\d.])" + _num_rx(parts[0]) + r"(?![\d.])"
    for p in parts[1:]:
        rx += r".{0,%d}?" % gap + r"(?<![\d.])" + _num_rx(p) + r"(?![\d.])"
    return rx


def doc_bound_records(res: dict) -> list[tuple[str, tuple[str, ...], list[str], int]]:
    """m4: numeric records formatted from the stored results, with the documents that print them.

    Each record is an ordered sequence of numbers (estimate, CI, p, N ...) that must appear in
    this order within the stored spacing; an edit of one digit - even to another value that
    exists in the results pool - breaks the record. No number is typed here: every value is
    formatted from results/analysis_results.json.
    """
    cov = res["coverage"]
    bs = cov["blind_spot_summary"]
    hc = cov["hhi_coverage"]
    sl = {x["series"]: x for x in cov["series_lag"]}
    bs_inc = bs["core_complete_by_income"]
    hc_inc = {x["income_group"]: x for x in hc["by_income"]}
    XS = {(m["year"], m["outcome"], m["predictor"]): m for m in res["cross_section"]["models"]}
    PF = {(m["outcome"], m["predictor"]): m for m in res["panel_fe"]["models"]}
    NL = {(p["year"], p["outcome"], p["predictor"]): p for p in res["nonlinear"]["pairs"]}
    FF = {(m["year"], m["outcome"]): m for m in res["food_vs_fuel"]["models"]}
    TY = res["typology"]
    DEC = res["decomposition"]
    EN, KO, KR, AC, IX = ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md",
                          "RESEARCH_INDEX.json")

    f1 = lambda v: f"{float(v):.1f}"
    f2 = lambda v: f"{float(v):.2f}"
    f3 = lambda v: f"{float(v):.3f}"
    f4 = lambda v: f"{float(v):.4f}"
    p3 = lambda v: "<0.001" if float(v) < 1e-3 else f"{float(v):.3f}"

    recs: list[tuple[str, tuple[str, ...], list[str], int]] = []

    def add(rid, docs, parts, gap=60):
        recs.append((rid, tuple(docs), [str(x) for x in parts], gap))

    # ---- coverage ----
    trade = sl["WDI:NE.TRD.GNFS.ZS"]
    add("cov_trade", [EN, KO, AC], [f1(bs["trade_current_share"] * 100), bs["trade_current_n"]])
    add("cov_trade_pop", [EN, AC], [f1(trade["pop_share_current"] * 100)])
    add("cov_food", [EN, KO, AC], [f1(bs["food_current_share"] * 100), bs["food_current_n"]])
    add("cov_hhi", [EN, KO, AC], [f1(bs["hhi_2022_share"] * 100), bs["hhi_2022_n"],
                                   f1(bs["hhi_2022_pop_share"] * 100)])
    add("cov_core_en", [EN, AC], [f1(bs["core_complete_share"] * 100), bs["core_complete_n"],
                                   bs["n_economies"]])
    add("cov_core_ko", [KO], [f1(bs["core_complete_share"] * 100), bs["n_economies"],
                                bs["core_complete_n"]])
    add("cov_low_en", [EN, AC], [f1(bs_inc["Low income"]["share"] * 100),
                                  bs_inc["Low income"]["n_complete"], bs_inc["Low income"]["n"]])
    add("cov_low_ko", [KO], [f1(bs_inc["Low income"]["share"] * 100), bs_inc["Low income"]["n"],
                              bs_inc["Low income"]["n_complete"]])
    add("cov_high_umc", [EN, KO], [f1(bs_inc["High income"]["share"] * 100),
                                     f1(bs_inc["Upper middle income"]["share"] * 100)])
    add("cov_low_hhi_en", [EN], [f1(hc_inc["Low income"]["share_2022"] * 100),
                                   hc_inc["Low income"]["n_2022"], hc_inc["Low income"]["n"]])
    add("cov_low_hhi_ko", [KO], [f1(hc_inc["Low income"]["share_2022"] * 100),
                                   hc_inc["Low income"]["n"], hc_inc["Low income"]["n_2022"]])

    # ---- 2022 cross-section ----
    m = XS[(2022, "inflation", "food_imports")]["main"]
    add("xs22_food_inf", [EN, KO], [f3(m["std"]["estimate"]), f3(m["std"]["ci_low"]),
                                     f3(m["std"]["ci_high"]), p3(m["std"]["p"]), m["n"]])
    m = XS[(2022, "inflation", "trade_openness")]
    add("xs22_trade_biv", [EN, KO], [f3(m["bivariate"]["std"]["estimate"]),
                                      p3(m["bivariate"]["std"]["p"])])
    add("xs22_trade_main", [EN, KO], [f3(m["main"]["std"]["estimate"]),
                                       p3(m["main"]["std"]["p"])])
    mp = XS[(2022, "inflation", "primary_export_share")]["fiscal"]
    mf = XS[(2022, "inflation", "fuel_imports")]["fiscal"]
    add("xs22_fiscal", [EN, KO], [mp["n"], f3(mp["std"]["estimate"]), p3(mp["std"]["p"]),
                                   f3(mf["std"]["estimate"]), p3(mf["std"]["p"])])

    # ---- 2008 / 2009 ----
    a = XS[(2008, "inflation", "primary_export_share")]["main"]
    b = XS[(2008, "inflation", "export_hhi")]["main"]
    add("xs08_inf", [EN, KO], [f3(a["std"]["estimate"]), p3(a["std"]["p"]),
                                 f3(b["std"]["estimate"]), p3(b["std"]["p"])])
    a = XS[(2008, "gdp_growth", "food_imports")]
    add("xs08_grow", [EN, KO], [f3(a["income"]["std"]["estimate"]), p3(a["income"]["std"]["p"]),
                                  f3(a["main"]["std"]["estimate"]), p3(a["main"]["std"]["p"])])
    a = XS[(2009, "inflation", "food_imports")]
    b = XS[(2009, "inflation", "primary_export_share")]
    add("xs09_inf", [EN, KO], [f3(a["main"]["std"]["estimate"]), p3(a["main"]["std"]["p"]),
                                 f3(a["fiscal"]["std"]["estimate"]), p3(a["fiscal"]["std"]["p"]),
                                 f3(b["main"]["std"]["estimate"]), p3(b["main"]["std"]["p"])])

    # ---- panel ----
    m = PF[("inflation", "trade_openness")]["main"]
    pf_inf = [f3(m["estimate"]), f3(m["ci_low"]), f3(m["ci_high"]), p3(m["p"]), f2(m["per_sd_x"])]
    add("pf_inf_trade", [EN, KO, IX], pf_inf)
    m = PF[("gdp_growth", "trade_openness")]["main"]
    pf_grow = [f3(m["estimate"]), f3(m["ci_low"]), f3(m["ci_high"]), p3(m["p"]), f2(m["per_sd_x"])]
    add("pf_grow_trade", [EN, KO, IX], pf_grow)
    m = PF[("gdp_growth", "food_imports")]
    add("pf_grow_food", [EN, KO, IX], [f3(m["bivariate"]["estimate"]), p3(m["bivariate"]["p"]),
                                         f3(m["main"]["estimate"]), p3(m["main"]["p"]),
                                         f4(m["balanced"]["estimate"]), p3(m["balanced"]["p"]),
                                         f4(m["excl_extreme"]["estimate"]), p3(m["excl_extreme"]["p"])])

    # ---- nonlinear ----
    q = NL[(2008, "inflation", "food_imports")]
    add("nl08_food", [EN, KO], [f1(q["quadratic"]["turning_point"]["estimate"]), f1(q["hinge"]["knot"]),
                                  f3(q["hinge"]["slope_change"]["estimate"]),
                                  p3(q["hinge"]["slope_change"]["p"])])
    q = NL[(2009, "inflation", "fuel_imports")]
    add("nl09_fuel", [EN, KO], [f1(q["quadratic"]["turning_point"]["estimate"]), f1(q["hinge"]["knot"]),
                                  f3(q["hinge"]["slope_change"]["estimate"]),
                                  p3(q["hinge"]["slope_change"]["p"])])
    q = NL[(2020, "gdp_growth", "trade_openness")]
    add("nl20_trade", [EN, KO], [f1(q["hinge"]["knot"]), f3(q["hinge"]["slope_below"]["estimate"]),
                                   p3(q["hinge"]["slope_below"]["p"]),
                                   f3(q["hinge"]["slope_change"]["estimate"]),
                                   f3(q["hinge"]["slope_change"]["p"])])

    # ---- food vs fuel, typology ----
    ff = FF[(2009, "inflation")]
    add("ff09", [EN, KO], [f3(ff["difference_food_minus_fuel"]["estimate"]),
                             p3(ff["difference_food_minus_fuel"]["p"]),
                             f3(ff["food"]["estimate"]), f3(ff["fuel"]["estimate"])])
    grp = {g["group"]: g for g in TY["groups"]}
    add("typ_both", [EN, KO], [grp["both"]["n"], f2(grp["both"]["inflation"]["mean"]),
                                 f2(grp["both"]["gdp_growth"]["mean"])], gap=70)
    add("typ_neither_en", [EN], [f2(grp["neither"]["inflation"]["mean"]),
                                   f2(grp["neither"]["gdp_growth"]["mean"]), grp["neither"]["n"]])
    add("typ_neither_ko", [KO], [grp["neither"]["n"], f2(grp["neither"]["inflation"]["mean"]),
                                   f2(grp["neither"]["gdp_growth"]["mean"])])
    add("typ_contrast", [EN, KO], [f2(TY["contrast_both_minus_neither"]["inflation"]),
                                     f2(TY["contrast_both_minus_neither"]["gdp_growth"])])
    add("typ_fuel_only", [KO], [grp["fuel_only"]["n"], f2(grp["fuel_only"]["inflation"]["mean"])])

    # ---- gap accounting (plus raw size) ----
    add("raw_size_mb", [EN, KO, AC], [f1(res["meta"]["raw_bytes"] / 1e6)])
    add("typ_fuel_only_en", [EN], [f2(grp["fuel_only"]["inflation"]["mean"])])
    di = DEC["income_inflation"]
    ca = next(c for c in di["components"] if c["variable"] == "current_account")
    add("dec_income", [EN, KO], [f2(di["gap"]), f2(di["mean_high"]), f2(di["mean_low"]),
                                   f2(di["explained"]["estimate"]), f1(di["share_explained"] * 100),
                                   p3(di["explained"]["p"]), f2(ca["contribution"]),
                                   f1(ca["share_of_gap"] * 100)])
    dv = DEC["vulnerable_inflation"]
    add("dec_vuln", [EN, KO], [f2(dv["gap"]), f2(dv["mean_high"]), f2(dv["mean_low"]),
                                 f1(dv["share_explained"] * 100), f2(dv["explained"]["estimate"]),
                                 p3(dv["explained"]["p"]), f2(dv["unexplained"]["estimate"])])

    # ---- Korean summary records ----
    add("kr_cov", [KR], [f1(bs["trade_current_share"] * 100), f1(bs["food_current_share"] * 100)])
    add("kr_hhi", [KR], [f1(bs["hhi_2022_share"] * 100), f1(bs["hhi_2022_pop_share"] * 100)])
    add("kr_core", [KR], [f1(bs["core_complete_share"] * 100),
                            f1(bs_inc["Low income"]["share"] * 100), bs_inc["Low income"]["n"],
                            bs_inc["Low income"]["n_complete"],
                            f1(bs_inc["High income"]["share"] * 100),
                            f1(bs_inc["Upper middle income"]["share"] * 100)])
    add("kr_directions", [KR], [f3(XS[(2022, "inflation", "trade_openness")]["bivariate"]["std"]["estimate"]),
                                  f3(XS[(2008, "inflation", "primary_export_share")]["main"]["std"]["estimate"]),
                                  f3(XS[(2008, "inflation", "export_hhi")]["main"]["std"]["estimate"]),
                                  f3(XS[(2008, "gdp_growth", "food_imports")]["income"]["std"]["estimate"]),
                                  f3(XS[(2009, "inflation", "food_imports")]["main"]["std"]["estimate"]),
                                  f3(XS[(2009, "inflation", "primary_export_share")]["main"]["std"]["estimate"])], gap=70)
    m = PF[("gdp_growth", "food_imports")]
    add("kr_panel", [KR], [f3(PF[("inflation", "trade_openness")]["main"]["estimate"]),
                             f3(PF[("gdp_growth", "trade_openness")]["main"]["estimate"]),
                             f4(m["balanced"]["estimate"]), f4(m["excl_extreme"]["estimate"])], gap=80)
    add("kr_nl", [KR], [f1(NL[(2008, "inflation", "food_imports")]["quadratic"]["turning_point"]["estimate"]),
                          f1(NL[(2009, "inflation", "fuel_imports")]["quadratic"]["turning_point"]["estimate"]),
                          f1(NL[(2020, "gdp_growth", "trade_openness")]["hinge"]["knot"])], gap=90)
    add("kr_typ", [KR], [f1(grp["both"]["inflation"]["mean"]), f1(grp["both"]["gdp_growth"]["mean"]),
                           grp["neither"]["n"], f1(grp["neither"]["inflation"]["mean"]),
                           f1(grp["neither"]["gdp_growth"]["mean"])])
    add("kr_fuel_only", [KR], [grp["fuel_only"]["n"], f1(grp["fuel_only"]["inflation"]["mean"])])
    add("kr_dec", [KR], [f1(abs(di["gap"])), f1(di["share_explained"] * 100), f1(dv["gap"]),
                           f1(dv["share_explained"] * 100), f1(dv["unexplained"]["estimate"])])
    return recs


def check_doc_records(docs: dict[str, str], res: dict, index_text: str | None = None) -> tuple[list[str], dict]:
    findings: list[str] = []
    texts = {k: _norm_dash(norm_ws(v)) for k, v in docs.items()}
    if index_text is not None:
        texts["RESEARCH_INDEX.json"] = _norm_dash(norm_ws(index_text))
    recs = doc_bound_records(res)
    checked = 0
    for rid, dlist, parts, gap in recs:
        rx = re.compile(_seq_rx(parts, gap))
        for d in dlist:
            if d not in texts:
                continue
            checked += 1
            if rx.search(texts[d]) is None:
                findings.append(f"G11 {d}: results-derived record {rid} missing/changed "
                                f"(expected stored sequence {parts})")
    return findings, {"n_records": len(recs), "n_record_checks": checked}


def check_doc_decimal_pools(docs: dict[str, str], res: dict, index_text: str | None = None) -> list[str]:
    pool = ec.build_decimal_pool(res)
    findings: list[str] = []
    for d in SUMMARY_DOCS:
        text = docs.get(d, "")
        bad = ec.find_decimals_outside_pool(text, pool=pool)
        if bad:
            findings.append(f"G11 {d}: decimal token(s) outside the results pool: {bad[:15]}")
    if index_text is not None:
        bad = ec.find_decimals_outside_pool(index_text, pool=pool)
        if bad:
            findings.append(f"G11 RESEARCH_INDEX.json S32: decimal token(s) outside the results pool: {bad[:15]}")
    return findings


def check_macro_count_claims(docs: dict[str, str], index_text: str | None, n_macros: int) -> list[str]:
    findings: list[str] = []
    targets = [("README.md", docs.get("README.md", "")),
               ("README.ko.md", docs.get("README.ko.md", "")),
               ("manuscript_kr.md", docs.get("manuscript_kr.md", "")),
               ("AUDIT_CHECKLIST.md", docs.get("AUDIT_CHECKLIST.md", ""))]
    if index_text is not None:
        targets.append(("RESEARCH_INDEX.json", index_text))
    for name, text in targets:
        for m in re.finditer(r"(?<![A-Za-z\d])(\d[\d,]*)\s*(?:bound\s+)?macros?\b", text):
            stated = int(m.group(1).replace(",", ""))
            if stated != n_macros:
                findings.append(f"G11 {name}: stated macro count {m.group(0)!r} != {n_macros:,}")
        for m in re.finditer(r"(?<![A-Za-z\d])(\d[\d,]*)\s*매크로", text):
            stated = int(m.group(1).replace(",", ""))
            if stated != n_macros:
                findings.append(f"G11 {name}: stated macro count {m.group(0)!r} != {n_macros:,}")
    return findings


EN_DIRECTION_RX = re.compile(
    r"\b(positively|negatively)\s+associated\b"
    r"|\b(positive|negative)\b(?:\s+[A-Za-z][\w-]*){0,4}?\s+(?:association|coefficient)\b", re.I)
EN_CLAUSE_SEP = re.compile(
    r";|\bwhile\b|\bwhereas\b|,\s*and\s+(?=[a-z])|\band\s+(?=a\s+(?:positive|negative)\b)|\.\s")
DIRECTION_EXCLUDE_SUFFIX = re.compile(r"(?:Lo|Hi|Change|Above|Turn|Knot)$")
KR_DIRECTION_RX = re.compile(r"(양의|음의)\s*(?:[가-힣]+\s*)?연관")
KR_DECIMAL_RX = re.compile(r"(?<![\d.])[+-]?\d+\.\d+(?!\s*%)")


def check_direction_words(main_tex: str, kr_text: str, claims: dict) -> tuple[list[str], dict]:
    """m4 / C13b: direction words must agree with the stored sign of the macro or number they qualify."""
    findings: list[str] = []
    info = {"en_clauses": 0, "kr_clauses": 0}
    body = main_tex.split("\\begin{document}", 1)[1] if "\\begin{document}" in main_tex else main_tex
    body = "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in body.splitlines())
    body = re.sub(r"\\begin\{(table\*?|sidewaystable|figure\*?|tabular\*?)\}.*?\\end\{\1\}", " ",
                  body, flags=re.S)
    body = norm_ws(body)
    for sent in re.split(r"(?<=[.!?])\s+", body):
        matches = list(EN_DIRECTION_RX.finditer(sent))
        if not matches:
            continue
        seps = [x.end() for x in EN_CLAUSE_SEP.finditer(sent)]
        for m in matches:
            info["en_clauses"] += 1
            cs = max([e for e in seps if e <= m.start()], default=0)
            next_seps = [x.start() for x in EN_CLAUSE_SEP.finditer(sent, m.end())]
            ce = min(next_seps) if next_seps else len(sent)
            for m2 in matches:
                if m2.start() > m.start():
                    ce = min(ce, m2.start())
                    break
            clause = sent[cs:ce]
            word = m.group(1) or m.group(2)
            want_pos = word.lower().startswith("pos")
            for name in re.findall(r"\\Sf([A-Za-z]+)", clause):
                full = "Sf" + name
                c = claims.get(full)
                if c is None or not re.match(r"^[+-]", str(c["value"])):
                    continue
                if DIRECTION_EXCLUDE_SUFFIX.search(name):
                    continue
                val = float(str(c["value"]).replace("+", ""))
                if (val > 0) != want_pos:
                    findings.append(f"G11 direction word {word!r} contradicts {full}={c['value']} in: {clause[:110]}")
    kr = norm_ws(kr_text)
    for sent in re.split(r"(?<=[.!?])\s+", kr):
        ms = list(KR_DIRECTION_RX.finditer(sent))
        if not ms:
            continue
        for i, m in enumerate(ms):
            info["kr_clauses"] += 1
            if i > 0:
                seg = sent[ms[i - 1].end():]
                mt0 = re.match(r"\s*\(?\s*[+-]?\d+\.\d+\)?[,\s]*", seg)
                cs = ms[i - 1].end() + (mt0.end() if mt0 else 0)
            else:
                cs = 0
            ce = ms[i + 1].start() if i + 1 < len(ms) else len(sent)
            clause = sent[cs:ce]
            tail = sent[m.end():m.end() + 20]
            mt = re.match(r"\s*\(?[^\d)]{0,6}?([+-]?\d+\.\d+)", tail)
            if mt:
                clause = clause + tail[:mt.end()]
            word = m.group(1)
            want_pos = word == "양의"
            for tok in KR_DECIMAL_RX.findall(clause):
                if (float(tok) > 0) != want_pos:
                    findings.append(f"G11 Korean direction word {word!r} contradicts {tok} in: {clause[:110]}")
    return findings, info


def _s32_index_entry():
    ipath = REPO / "knowledge" / "RESEARCH_INDEX.json"
    if not ipath.is_file():
        return None
    data = load_json(ipath)
    rel_folder = (STUDY.relative_to(REPO).as_posix().rstrip("/")
                  if STUDY.is_relative_to(REPO) else STUDY.name)
    for st in data.get("studies", []):
        f = str(st.get("folder", "")).rstrip("/")
        if f == rel_folder or f.startswith(rel_folder + "/") or rel_folder.startswith(f + "/"):
            return st
    return None


# ------------------------------------------------------------------ G11 docs binding
def doc_pin_findings(docs: dict[str, str]) -> tuple[list[str], dict]:
    findings: list[str] = []
    info: dict = {}
    for name, pins in REQUIRED_DOC_PINS.items():
        raw = docs.get(name, "")
        if not raw:
            continue
        text = norm_ws(raw)
        spans: list[tuple[int, int]] = []
        for pin in pins:
            p = norm_ws(pin)
            hits = [m.span() for m in re.finditer(re.escape(p), text)]
            if not hits:
                findings.append(f"G11 {name}: pinned claim phrase missing: {p[:80]!r}")
            spans.extend(hits)
        for tok in REQUIRED_DOC_TOKENS.get(name, []):
            rx = re.compile(r"(?<![\d.])" + re.escape(tok) + r"(?![\d.])")
            occ = list(rx.finditer(text))
            uncovered = [m for m in occ if not any(a <= m.start() and m.end() <= b for a, b in spans)]
            info[f"{name}:{tok}"] = {"occurrences": len(occ), "uncovered": len(uncovered)}
            if uncovered:
                ctx = [text[max(0, m.start() - 24):m.end() + 24] for m in uncovered[:3]]
                findings.append(f"G11 {name}: token {tok!r} {len(uncovered)} of {len(occ)} "
                                f"occurrence(s) outside pinned claim contexts: {ctx}")
            if not occ:
                findings.append(f"G11 {name}: required token {tok!r} missing")
    return findings, info


def check_docs_binding():
    findings = []
    docs = {name: (STUDY / name).read_text(encoding="utf-8")
            for name in SUMMARY_DOCS if (STUDY / name).is_file()}
    for name in SUMMARY_DOCS:
        if name not in docs:
            findings.append(f"G11 required document missing: {name}")
    pin_findings, pin_info = doc_pin_findings(docs)
    findings.extend(pin_findings)
    if "TODO" in docs.get("README.md", "") or "TODO" in docs.get("manuscript_kr.md", ""):
        findings.append("G11 TODO left in README.md or manuscript_kr.md")
    res = load_json(RESULTS / "analysis_results.json")
    claims = {c["macro"]: c for c in load_json(RESULTS / "macro_claims.json")["claims"]}
    entry = _s32_index_entry()
    index_text = json.dumps(entry, ensure_ascii=False) if entry is not None else None
    if index_text is None:
        findings.append("G11 RESEARCH_INDEX.json has no entry for the S32 record binding")
    findings.extend(check_doc_decimal_pools(docs, res, index_text))
    rec_findings, rec_info = check_doc_records(docs, res, index_text)
    findings.extend(rec_findings)
    findings.extend(check_macro_count_claims(docs, index_text, len(claims)))
    main_tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    dir_findings, dir_info = check_direction_words(main_tex, docs.get("manuscript_kr.md", ""), claims)
    findings.extend(dir_findings)
    return findings, {"docs": sorted(docs), "token_coverage": pin_info, "records": rec_info,
                      "direction": dir_info, "index_entry": index_text is not None}


def main() -> int:
    gates = {}
    gates.update(static_pregate())
    f, i = check_manifest(); gates["G2_manifest"] = f; gates["G2_info"] = i
    f, i = check_macro_binding(); gates["G3_macro_binding"] = f; gates["G3_info"] = i
    f, i = check_tables(); gates["G4_tables"] = f; gates["G4_info"] = i
    f, i = check_prose(); gates["G5_prose"] = f; gates["G5_info"] = i
    f, i = check_korean(); gates["G6_korean"] = f; gates["G6_info"] = i
    f, i = check_rederive(); gates["G7_rederive"] = f; gates["G7_info"] = i
    f, i = check_pdf(); gates["G8_pdf"] = f; gates["G8_info"] = i
    f, i = check_zip(); gates["G9_zip"] = f; gates["G9_info"] = i
    f, i = check_static_consistency(); gates["G10_consistency"] = f; gates["G10_info"] = i
    f, i = check_docs_binding(); gates["G11_docs"] = f; gates["G11_info"] = i
    findings = []
    for k, v in gates.items():
        if k.endswith("_info") or not isinstance(v, list):
            continue
        findings.extend([f"{k}: {x}" for x in v])
    verdict = "PASS (0 mismatches)" if not findings else "FAIL"
    print(json.dumps({"verdict": verdict, "n_findings": len(findings), "findings": findings,
                      "gates": {k: v for k, v in gates.items() if isinstance(v, list)},
                      "info": {k: v for k, v in gates.items() if k.endswith("_info")}},
                     ensure_ascii=False, indent=1))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
