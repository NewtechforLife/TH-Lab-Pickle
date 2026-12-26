#!/usr/bin/env python3
"""Number, claim, provenance, language and reproducibility audit for Study 33 (S33).

Gates:
  G1  static pre-gate (vacuous tests, manuscript-vs-index, figures, privacy, falsy-zero G5,
      English causal lint G6, Korean decimal pool G7)
  G2  raw manifest: every raw file exists with the recorded size, SHA-256 and record count;
      probed failures and probed-not-used endpoints are recorded
  G3  macro binding: every macro in paper/macros.tex is claimed in results/macro_claims.json,
      re-resolves to the stored result path and is actually used in the manuscript/tables;
      a bound p macro (value '<0.001') is never printed after '=' (no '=<' typesetting)
  G4  tables: every table file exists and is referenced; no literal decimal outside macros;
      required caveat phrases are present; macros in one table row belong to the label's family;
      every cell carries exactly the macros its row label and column position prescribe and
      their claim paths sit in the labelled model's results subtree (column/specification pin,
      row-value pin)
  G5  prose: English causal lint, every prose decimal in the results pool, pinned direction
      phrases present, and pinned macro lists for the core main.tex prose sentences
  G6  Korean summary: decimal pool, Korean causal lint and required record phrases
  G7  raw -> processed re-derivation (independent of build_data.py): all WDI cells, bounds,
      derived variables (logs, totals, per-million rates, IP shares, ten- and twenty-year growth),
      cross_section.csv, coverage-lag rows, coverage-by-year counts, economy-coverage flags
      (including has_core_innovation_2022) re-derived row by row from raw, and the OWID
      secondary cross-check summary
  G8  compiled PDF: recorded page count, 10 pt body dominance, minimum long-line font size,
      table-page bound, no unresolved references, every claim value found in PDF text, and zero
      TeX warnings in paper/main.log
  G9  package ZIP: testzip None, sorted entries, byte identity with folder, no forbidden files
  G10 static consistency: coverage partition sums, concentration recomputation, computed rankings,
      macro family routing, derived-macro recomputation, analysis rerun byte-identical, figure
      regeneration byte-identical, bibliography verification bound to current refs.bib/main.tex
  G11 documentation binding: required headline tokens and pinned claim phrases in README.md,
      README.ko.md, manuscript_kr.md and AUDIT_CHECKLIST.md; every decimal token of the summary
      documents inside the results pool; results-derived record sequences (estimate, CI, p, N in
      stored order) bound in the summary documents and the RESEARCH_INDEX S33 entry; stated macro
      counts equal to the macro total; direction words (positively/negatively, 양의/음의) bound
      to stored signs in paper/main.tex, manuscript_kr.md, README.md and README.ko.md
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

PAGE_COUNT = 17
BODY_PT = 10.0
MIN_LINE_PT = 7.5
MAX_TABLE_PAGES = 6
ZIP_NAME = "global_rd_innovation_gap_package.zip"
ZIP_PREFIX = "2026-12-global-rd-innovation-gap"
N_TABLES = 16

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log", ".xlsx", ".bbl", ".out"}

# ---------------------------------------------------------------- headline document tokens
REQUIRED_DOC_TOKENS: dict[str, list[str]] = {
    "README.md": ["14.7", "32", "89.9", "67.9", "27.6", "75.2", "0.277", "3.191", "72.9"],
    "README.ko.md": ["14.7", "32", "89.9", "67.9", "27.6", "75.2", "0.277", "3.191", "72.9"],
    "manuscript_kr.md": ["14.7", "32", "89.9", "67.9", "27.6", "75.2", "0.277", "3.191", "72.9"],
    "AUDIT_CHECKLIST.md": ["14.7", "32", "89.9", "67.9", "27.6", "75.2", "0.277", "3.191", "72.9"],
}

REQUIRED_DOC_PINS: dict[str, list[str]] = {
    "README.md": [
        "R&D expenditure is current (lag 0) for 32 economies (14.7%)",
        "journal articles 197 (lag 1-2)",
        "covers 89.9% of world GDP but only 67.9% of world population",
        "All core innovation variables are complete in 2022 for 60 economies (27.6%)",
        "top five hold 75.2%",
        "0.277 SD (95% CI 0.063 to 0.490, p=0.012, N=70)",
        "+3.191 pp (95% CI +0.797 to +5.585, p=0.009)",
        "72.9% accounted for by observables (p=0.010)",
    ],
    "README.ko.md": [
        "R&D 지출이 현재(시차 0)인 경제는 32개국(14.7%)",
        "학술논문 197개국(시차 1-2)",
        "세계 GDP의 89.9%를 덮지만 세계 인구의 67.9%만 덮습니다",
        "핵심 혁신 변수 10개가 2022년에 모두 있는 경제는 60개국(27.6%)",
        "상위 5개국이 75.2%",
        "0.277 SD(95% CI 0.063~0.490, p=0.012, N=70)",
        "+3.191 pp(95% CI +0.797~+5.585, p=0.009)",
        "관측 변수로 72.9%가 설명됩니다(p=0.010)",
    ],
    "manuscript_kr.md": [
        "R&D 지출이 현재(시차 0)인 경제는 32개국(14.7%)",
        "학술논문 197개국(시차 1-2)",
        "세계 GDP의 89.9%를 덮지만 인구는 67.9%만 덮습니다",
        "핵심 혁신 변수 10개가 2022년에 모두 있는 경제는 60개국(27.6%)",
        "상위 5개국이 75.2%",
        "0.277 SD(95% CI 0.063~0.490, p=0.012, N=70)",
        "+3.191 pp(95% CI +0.797~+5.585, p=0.009)",
        "관측 변수로 72.9%가 설명됩니다(p=0.010)",
    ],
    "AUDIT_CHECKLIST.md": [
        "R&D current 32 (14.7%)",
        "Articles lag 1-2 197",
        "R&D 2022 sample covers 89.9% of world GDP and 67.9% of world population",
        "Core complete 60 (27.6%)",
        "Top-5 R&D share 75.2%",
        "Cross-section main 0.277 SD (95% CI 0.063 to 0.490, p=0.012, N=70)",
        "Panel FE +3.191 pp (95% CI +0.797 to +5.585, p=0.009; 3.41 pp per SD)",
        "Leader-laggard high-tech explained 72.9% (p=0.010)",
    ],
}

REQUIRED_PROSE_PHRASES = [
    "Every estimate is observational; no causal effect is identified.",
    "The blind spot is in the innovation input, not the macro outcome.",
    "The association between R\\&D intensity and high-technology exports does not carry over to long-run growth.",
    "Innovation inputs are concentrated as heavily as, or more heavily than, world GDP.",
    "This is a descriptive decomposition, not causal mediation.",
]

# Ordered macro lists of the core main.tex prose sentences.  G3 checks that every macro is
# defined, claimed and used somewhere; these pins require each key sentence to carry exactly
# the macros its claim describes (so a sentence-level substitution such as moving the panel
# HT coefficient to the patents macro is caught even though both macros stay in use).
MAIN_TEX_CONTEXT_PINS = [
    ("abstract_coverage_lag", "R\\&D expenditure is current (lag 0) for only",
     ["BsRdCur", "BsEconN", "BsRdCurShare", "BsResCur", "BsResCurShare", "BsHtCur",
      "BsHtCurShare", "BsArtLag"]),
    ("abstract_concentration", "Innovation output is concentrated: the top five economies hold",
     ["ConcRdTopFive", "ConcRdTopTen", "ConcRdHhi", "ConcRdGini", "ConcPatTopFive",
      "ConcArtTopFive", "ConcGdpTopFive"]),
    ("abstract_cross_section", "a one-SD higher R\\&D/GDP ratio",
     ["RefYear", "XHtRdMain", "XHtRdMainLo", "XHtRdMainHi", "XHtRdMainP", "XHtRdMainN",
      "XHtRdBiv", "XHtPatMain", "XHtPatMainP", "XHtArtMain", "XHtArtMainP"]),
    ("abstract_panel", "a one percentage point higher R\\&D/GDP ratio is associated with a \\SfPFHtRdMain{}",
     ["PanelYMin", "PanelYMax", "PFHtRdMain", "PFHtRdMainLo", "PFHtRdMainHi", "PFHtRdMainP",
      "PFHtRdPerSd", "PFGrowRdMain", "PFGrowRdMainP", "PFGrowPatMain", "PFGrowPatMainP",
      "PFGrowPatPerSd"]),
    ("abstract_nonlinear", "Manufacturing value added has an inverted-U association",
     ["NlMvRdTurn", "NlMvRdTurnLo", "NlMvRdTurnHi", "NlMvRdTurnP", "NlMvRdBelow",
      "NlMvRdChange", "NlMvRdChangeP", "NlMvRdAbove", "NlMvRdAboveP"]),
    ("abstract_gap", "The leader--laggard gap in high-technology exports (top-quartile",
     ["DecLeadHtGap", "DecLeadHtShare", "DecLeadHtExplP", "DecLeadHtLogGdpContrib",
      "DecLeadHtNetContrib"]),
    ("section3_coverage", "R\\&D expenditure is current (lag 0) for \\SfBsRdCur{} of",
     ["BsRdCur", "BsEconN", "BsRdCurShare", "BsRdLag", "BsRdStale", "BsRdStaleShare",
      "BsRdNever"]),
    ("section3_weighted", "The \\SfRefYear{} R\\&D sample, though only",
     ["RefYear", "BsRdYTwentyTwo", "WCRdGdp", "WorldGdp", "WCRdPop", "WorldPop"]),
    ("section4_cross_section", "For high-technology exports, the bivariate association",
     ["XHtRdBiv", "XHtRdBivP", "XHtRdBivN", "XHtRdMain", "XHtRdMainLo", "XHtRdMainHi",
      "XHtRdMainP", "XHtRdMainN", "XHtRdMainVif"]),
    ("section4_mva", "For manufacturing value added, the main-control association",
     ["XMvRdMain", "XMvRdMainP", "XMvRdMainN", "XMvPatMain", "XMvPatMainP", "XMvResMain",
      "XMvResMainP", "XMvArtMain", "XMvArtMainP"]),
    ("section5_panel", "For high-technology exports, R\\&D intensity is positive and stable",
     ["PFHtRdMain", "PFHtRdMainLo", "PFHtRdMainHi", "PFHtRdMainP", "PFHtRdN", "PFHtRdG",
      "PFHtRdPerSd"]),
    ("section5_growth", "For annual GDP growth, the R\\&D coefficient is essentially zero",
     ["PFGrowRdMain", "PFGrowRdMainLo", "PFGrowRdMainHi", "PFGrowRdMainP", "PFGrowRdN"]),
    ("section7_leader_laggard", "The leader--laggard gap in high-technology exports is \\SfDecLeadHtGap",
     ["DecLeadHtGap", "DecLeadHtMeanHigh", "DecLeadHtMeanLow"]),
    ("section7_explained", "Observable covariates account for",
     ["DecLeadHtExpl", "DecLeadHtExplLo", "DecLeadHtExplHi", "DecLeadHtExplP", "DecLeadHtShare",
      "DecLeadHtLogGdpContrib", "DecLeadHtLogGdpShare", "DecLeadHtNetContrib", "DecLeadHtNetShare",
      "DecLeadHtTertContrib"]),
    ("section7_income", "The income gap (high-income minus low- and lower-middle-income economies)",
     ["DecIncHtGap", "DecIncHtMeanHigh", "DecIncHtMeanLow"]),
    ("section7_income_explained", "Covariates account for",
     ["DecIncHtExpl", "DecIncHtExplLo", "DecIncHtExplHi", "DecIncHtExplP", "DecIncHtShare",
      "DecIncHtUnexpl", "DecIncHtLogGdpContrib", "DecIncHtTertContrib", "DecIncHtTradeContrib",
      "DecIncHtNetContrib"]),
    ("section7_threefold", "The three-fold split of the leader--laggard high-technology gap",
     ["DecLeadHtTfEnd", "DecLeadHtTfCoef", "DecLeadHtTfInter", "DecIncHtTfEnd",
      "DecIncHtTfCoef", "DecIncHtTfInter"]),
]


def check_main_tex_context_pins(main_tex: str):
    """G5: ordered macro lists of the core main.tex prose sentences (sentence context pin)."""
    findings: list[str] = []
    body = main_tex.split("\\begin{document}", 1)[1] if "\\begin{document}" in main_tex else main_tex
    body = "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in body.splitlines())
    body = norm_ws(strip_floats(body))
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", body)
    for name, anchor, want in MAIN_TEX_CONTEXT_PINS:
        hits = [s for s in sents if anchor in s]
        if len(hits) != 1:
            findings.append(f"G5 main.tex context pin {name!r}: anchor matched {len(hits)} "
                            f"sentences (expected 1)")
            continue
        got = re.findall(r"\\Sf([A-Za-z]+)", hits[0])
        if got != want:
            findings.append(f"G5 main.tex context pin {name!r}: sentence macros {got} != {want}")
    return findings, {"pins": len(MAIN_TEX_CONTEXT_PINS), "sentences": len(sents)}

REQUIRED_TABLE_PHRASES = {
    "tab_sources.tex": "Raw files are public and zero-cost",
    "tab_coverage.tex": "Reporting lag is 2024 minus the latest",
    "tab_coverage_income.tex": "Coverage by World Bank income group",
    "tab_coverage_year.tex": "The 2024 vintage is sparse",
    "tab_concentration.tex": "Concentration across the economies",
    "tab_descriptives.tex": "2022 cross-section, all 217 real",
    "tab_exposure.tex": "2022 cross-section medians",
    "tab_owid.tex": "Secondary cross-check",
    "tab_cs_main.tex": "Associations only; no causal effect is identified.",
    "tab_cs_controls.tex": "associations, not causal effects.",
    "tab_panel_fe.tex": "Associations only.",
    "tab_nonlinear.tex": "All entries are associations.",
    "tab_quartiles.tex": "Descriptive groups; associations only.",
    "tab_decomp.tex": "not a causal decomposition",
    "tab_decomp_threefold.tex": "descriptive only",
    "tab_joint.tex": "Associations only.",
}

KR_REQUIRED_PHRASES = ["14.7", "32", "89.9", "67.9", "27.6", "75.2", "0.277",
                       "3.191", "72.9"]

GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"

# Independent copies of the Study 33 data definitions for raw -> processed re-derivation.
WDI_FIELDS = {
    "GB.XPD.RSDV.GD.ZS": ("rd_gdp", "percent"),
    "SP.POP.SCIE.RD.P6": ("researchers_pm", "nonneg"),
    "SP.POP.TECH.RD.P6": ("technicians_pm", "nonneg"),
    "IP.PAT.RESD": ("patents_res", "nonneg"),
    "IP.PAT.NRES": ("patents_nonres", "nonneg"),
    "IP.JRN.ARTC.SC": ("journal_articles", "nonneg"),
    "TX.VAL.TECH.MF.ZS": ("high_tech_exports", "percent"),
    "BX.GSR.ROYL.CD": ("ip_receipts", "nonneg"),
    "BM.GSR.ROYL.CD": ("ip_payments", "nonneg"),
    "SE.TER.ENRR": ("tertiary_enroll", "nonneg"),
    "IT.NET.USER.ZS": ("internet_users", "percent"),
    "NE.GDI.TOTL.ZS": ("investment", "nonneg"),
    "NY.GDP.PCAP.KD": ("gdp_pc", "positive"),
    "NY.GDP.MKTP.KD.ZG": ("gdp_growth", "signed"),
    "NV.IND.MANF.ZS": ("manuf_va", "percent"),
    "NV.IND.TOTL.ZS": ("industry_va", "percent"),
    "NV.MNF.TECH.ZS.UN": ("med_high_tech_va", "percent"),
    "SE.XPD.TOTL.GD.ZS": ("edu_expense", "nonneg"),
    "NE.TRD.GNFS.ZS": ("trade_openness", "nonneg"),
    "SP.POP.TOTL": ("pop_total", "positive"),
}
WDI_NAMES = [v[0] for v in WDI_FIELDS.values()]
DERIVED_NAMES = [
    "log_gdp_pc", "log_pop", "gdp_total", "rd_usd", "researchers_n", "patents_total",
    "patents_pm", "patents_total_pm", "articles_pm", "ip_receipts_pc", "ip_payments_pc",
    "ip_receipts_gdp", "ip_payments_gdp", "growth10", "growth20",
]
PANEL_YEARS = list(range(2000, 2024))
COVERAGE_YEARS = list(range(1995, 2025))
REF_YEAR = 2022
LAG_REF_YEAR = 2024
CORE_INNOVATION_2022_FIELDS = ("rd_gdp", "researchers_pm", "patents_res", "journal_articles",
                               "high_tech_exports", "log_gdp_pc", "tertiary_enroll",
                               "investment", "internet_users", "trade_openness")
OWID_MIRRORS = {
    "research-spending-gdp": ("rd_gdp", "GB.XPD.RSDV.GD.ZS"),
    "researchers-in-rd-per-million-people": ("researchers_pm", "SP.POP.SCIE.RD.P6"),
    "scientific-and-technical-journal-articles": ("journal_articles", "IP.JRN.ARTC.SC"),
}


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
        findings.append("G2 at least one probed failure must be recorded")
    if len(man.get("probed_not_used", [])) != 2:
        findings.append("G2 expected 2 probed-not-used endpoints recorded (WIPO page, ST.INT.ARVL)")
    if len(man.get("sources", [])) != 25:
        findings.append(f"G2 expected 25 source files, found {len(man.get('sources', []))}")
    owid = [s for s in man.get("sources", []) if s["id"].startswith("owid:")]
    if len(owid) != 3:
        findings.append(f"G2 expected 3 OWID mirror files, found {len(owid)}")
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
    referenced = {m if m.endswith(".tex") else m + ".tex"
                  for m in re.findall(r"\\input\{tables/([^}]+)\}", main)}
    present = {p.name for p in TABLES.glob("*.tex")}
    if referenced - present:
        findings.append(f"G4 referenced table missing: {sorted(referenced - present)}")
    if present - referenced:
        findings.append(f"G4 table file not referenced: {sorted(present - referenced)}")
    if len(present) != N_TABLES:
        findings.append(f"G4 expected {N_TABLES} table files, found {len(present)}")
    for name in sorted(present):
        text = (TABLES / name).read_text(encoding="utf-8")
        if "\\begin{tabular}" not in text or "\\bottomrule" not in text:
            findings.append(f"G4 {name}: missing tabular/bottomrule")
        stripped = re.sub(r"\\Sf[A-Za-z]+(?:\{\})?", " ", text)
        stripped = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", stripped)
        bad = re.findall(r"\d+\.\d+", stripped)
        if bad:
            findings.append(f"G4 {name}: literal decimal outside macro: {bad[:8]}")
        if name in REQUIRED_TABLE_PHRASES and REQUIRED_TABLE_PHRASES[name] not in norm_ws(text):
            findings.append(f"G4 {name}: required phrase missing: {REQUIRED_TABLE_PHRASES[name]!r}")
    table_texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(TABLES.glob("*.tex"))}
    findings.extend(check_table_row_families(table_texts))
    cell_findings, cell_info = check_table_cell_pins(table_texts)
    findings.extend(cell_findings)
    return findings, {"n_tables": len(present), "n_rows_checked": sum(
        1 for t in table_texts.values() for ln in t.splitlines()
        if ln.rstrip().endswith("\\\\") and "\\Sf" in ln),
        "n_rows_pinned": cell_info["rows"], "n_cells_pinned": cell_info["cells"]}


# ------------------------------------------------------------------ G4 table row -> macro family
_TBL_OUT = {"High-tech exports": "Ht", "Manufacturing VA": "Mv", "10y GDP pc growth": "GrTen",
            "HT exports": "Ht", "10y growth": "GrTen", "Med-high-tech VA": "MhTech",
            "GDP growth": "Grow", "IP payments": "IpPay"}
_TBL_PRED = {"R&D": "Rd", "Researchers / million": "Res",
             "Resident patents / million": "Pat", "Articles / million": "Art",
             "Researchers": "Res", "Resident patents": "Pat", "Articles": "Art"}
_TBL_INC = {"High income": "High", "Upper-middle income": "Umc", "Lower-middle income": "Lmc",
            "Low income": "Low"}
_TBL_COV_SERIES = {
    "R&D expenditure": "RdGdp", "Researchers": "ResPm", "Technicians": "TechPm",
    "Patent applications, residents": "PatRes", "Patent applications, nonresidents": "PatNres",
    "Scientific journal articles": "JArt", "High-tech exports": "HiTech",
    "IP charges receipts": "IpRec", "IP charges payments": "IpPay",
    "Medium & high-tech mfg VA": "MhTech", "Manufacturing value added": "Manuf",
    "Industry value added": "Industry", "Tertiary enrolment": "Tert",
    "Individuals using the Internet": "Net", "Gross capital formation": "Invest",
    "Education expenditure": "EduExp", "Trade": "Trade", "GDP per capita": "Gdppc",
    "Real GDP growth": "Growth", "Population": "Pop"}
_TBL_INC_SERIES = {
    "R&D": "RdGdp", "Researchers": "ResPm", "Patent applications, residents": "PatRes",
    "Journal articles": "JArt", "High-tech exports": "HiTech", "Manufacturing VA": "Manuf"}
_TBL_DESC = {
    "R&D expenditure": "RdGdp", "Researchers": "ResPm", "Patent applications, residents": "PatRes",
    "Scientific journal articles": "JArt", "High-tech exports": "HiTech",
    "IP charges receipts": "IpRecGdp", "IP charges payments": "IpPayGdp",
    "Resident patents per million": "PatPm", "Articles per million": "ArtPm",
    "Medium & high-tech mfg VA": "MhTech", "Manufacturing value added": "Manuf",
    "Tertiary enrolment": "Tert", "Internet users": "Net",
    "Gross capital formation": "Invest", "Education expenditure": "EduExp", "Trade": "Trade",
    "GDP per capita": "Gdppc", "Real GDP growth": "Growth",
    "Real GDP per capita growth, 10y": "GrTen"}
_TBL_CONC = {"R&D expenditure": "Rd", "Researchers": "Res", "Patent applications": "Pat",
             "Journal articles": "Art", "IP charges receipts": "IpRec", "GDP": "Gdp"}
_TBL_NL = {
    "HT exports vs R&D": "HtRd", "Manufacturing VA vs R&D": "MvRd", "10y growth vs R&D": "GrRd",
    "Med-high-tech VA vs R&D": "MhRd", "HT exports vs Researchers / mn": "HtRes",
    "Manufacturing VA vs Researchers / mn": "MvRes",
    "10y growth vs Researchers / mn": "GrRes",
    "High-tech exports vs R&D": "HtRd", "High-tech exports vs Researchers / mn": "HtRes",
    "10y GDP pc growth vs R&D": "GrRd",
    "10y GDP pc growth vs Researchers / mn": "GrRes"}
_TBL_OWID = {"R&D": "Rd", "Researchers": "Res", "Journal articles": "Art"}
_TBL_DEC_VAR = {"Log GDP per capita", "Tertiary enrolment", "Gross capital formation",
                "Internet users", "Trade openness"}


def _cell_label(cell: str) -> str:
    s = cell.strip().replace("\\%", "%").replace("\\&", "&")
    return re.sub(r"\s*\(.*$", "", s).strip()


def _norm_lab(cell: str) -> str:
    """Normalised label: drop a trailing parenthetical, keep everything else."""
    return _cell_label(cell)


def _row_prefixes(name: str, labels: list[str], state: dict) -> list[str] | None:
    """Expected macro-name prefixes for one table row, derived from its (normalised) labels."""
    lab = labels
    if not lab or not lab[0]:
        return None
    if name == "tab_coverage.tex":
        tok = _TBL_COV_SERIES.get(lab[0])
        return [f"Lag{tok}"] if tok else None
    if name == "tab_coverage_income.tex":
        s = _TBL_INC_SERIES.get(lab[0]) if len(lab) > 1 else None
        inc = _TBL_INC.get(lab[1]) if len(lab) > 1 else None
        return [f"IncLag{s}{inc}"] if s and inc else None
    if name == "tab_coverage_year.tex":
        yt = {"2020": "Twenty", "2021": "TwentyOne", "2022": "TwentyTwo",
              "2023": "TwentyThree", "2024": "TwentyFour"}.get(lab[0])
        if not yt:
            return None
        return [f"Cv{t}{yt}" for t in ("Rd", "Res", "Pat", "Art", "Ht")]
    if name == "tab_concentration.tex":
        tok = _TBL_CONC.get(lab[0])
        return [f"Conc{tok}"] if tok else None
    if name == "tab_descriptives.tex":
        tok = _TBL_DESC.get(lab[0])
        return [f"D{tok}"] if tok else None
    if name == "tab_exposure.tex":
        if lab[0] == "All economies":
            return ["W", "Bs"]
        inc = _TBL_INC.get(lab[0])
        return [f"Inc{inc}"] if inc else None
    if name == "tab_owid.tex":
        tok = _TBL_OWID.get(lab[0])
        return [f"Ow{tok}"] if tok else None
    if name == "tab_cs_main.tex":
        out = _TBL_OUT.get(lab[0])
        pred = _TBL_PRED.get(lab[1]) if len(lab) > 1 else None
        return [f"X{out}{pred}"] if out and pred else None
    if name == "tab_cs_controls.tex":
        out = _TBL_OUT.get(lab[0]) if lab[0] else state.get("out")
        if lab[0] and out:
            state["out"] = out
        out = state.get("out")
        pred_label = lab[1].split(":")[0].strip() if len(lab) > 1 else ""
        pred = _TBL_PRED.get(pred_label)
        return [f"X{out}{pred}"] if out and pred else None
    if name == "tab_panel_fe.tex":
        out = _TBL_OUT.get(lab[0])
        pred = _TBL_PRED.get(lab[1]) if len(lab) > 1 else None
        return [f"PF{out}{pred}"] if out and pred else None
    if name == "tab_nonlinear.tex" or name == "tab_quartiles.tex":
        tok = _TBL_NL.get(lab[0])
        return [f"Nl{tok}"] if tok else None
    if name == "tab_decomp.tex":
        if lab[0] in _TBL_DEC_VAR or lab[0].startswith(("Mean,", "Observed gap", "Explained",
                                                       "Share explained", "Unexplained")):
            return ["DecLeadHt", "DecLeadMv", "DecLeadGr"]
        return None
    if name == "tab_decomp_threefold.tex":
        if lab[0] in _TBL_DEC_VAR or lab[0].startswith(("Observed gap", "Explained", "Three-fold")):
            return ["DecIncHt", "DecIncGr", "DecLeadHt"]
        return None
    if name == "tab_joint.tex":
        out = _TBL_OUT.get(lab[0])
        return [f"Joint{out}"] if out else None
    return None


def check_table_row_families(table_texts: dict[str, str]) -> list[str]:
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
                labels.append(_norm_lab(c))
            prefixes = _row_prefixes(name, labels, state)
            if not prefixes:
                continue
            macros = re.findall(r"\\Sf([A-Za-z]+)", line)
            bad = [m for m in macros if not any(m.startswith(p) for p in prefixes)]
            if bad:
                findings.append(f"G4 {name}: row {labels[0].strip()!r} carries macros outside its family "
                                f"{prefixes!r}: {bad[:6]}")
    return findings


# ------------------------------------------------------------------ G4 table cell semantic pin
# A row-family prefix cannot see a same-family specification substitution (main vs bivariate)
# or a whole-row swap (label + macros moved together).  For every macro-carrying row the
# exact macro names expected in each cell are derived from the row labels and the column
# position, and every macro's claim path must sit in the labelled model's results subtree.
_CS_CTRL_SPEC = {
    "Bivariate": ("Biv", "bivariate"),
    "Income": ("Inc", "income"),
    "Income + tertiary": ("Hum", "human"),
    "Main controls": ("Main", "main"),
    "Excl. extreme": ("MainXc", "main_excl_extreme"),
    "Education extension": ("Ext", "extended"),
}
_DEC_COMP = {
    "Log GDP per capita": (("LogGdpContrib",), "oaxaca.components.0."),
    "Tertiary enrolment": (("TertContrib",), "oaxaca.components.1."),
    "Gross capital formation": (("InvestContrib",), "oaxaca.components.2."),
    "Internet users": (("NetContrib",), "oaxaca.components.3."),
    "Trade openness": (("TradeContrib",), "oaxaca.components.4."),
    "Mean, top-quartile R&D": (("MeanHigh",), "oaxaca."),
    "Mean, bottom-half R&D": (("MeanLow",), "oaxaca."),
    "Observed gap": (("Gap",), "oaxaca."),
    "Explained [95% CI]": (("Expl", "ExplLo", "ExplHi"), "oaxaca."),
    "Share explained": (("Share",), "oaxaca."),
    "Unexplained": (("Unexpl",), "oaxaca."),
}
_DEC3_COMP = {
    "Log GDP per capita": (("LogGdpContrib",), "oaxaca.components.0."),
    "Tertiary enrolment": (("TertContrib",), "oaxaca.components.1."),
    "Gross capital formation": (("InvestContrib",), "oaxaca.components.2."),
    "Internet users": (("NetContrib",), "oaxaca.components.3."),
    "Trade openness": (("TradeContrib",), "oaxaca.components.4."),
    "Observed gap": (("Gap",), "oaxaca."),
    "Explained": (("Expl", "Share"), "oaxaca."),
    "Three-fold: endowment": (("TfEnd",), "threefold."),
    "Three-fold: coefficient": (("TfCoef",), "threefold."),
    "Three-fold: interaction": (("TfInter",), "threefold."),
}


def _split_row_cells(ln: str) -> list[str]:
    return re.split(r"(?<!\\)&", ln.rstrip()[:-2].strip())


def _table_cell_pin_maps(res: dict) -> dict:
    nl_by_tok = {}
    for (yr, o, p), tok in NL_TOK.items():
        for i, q in enumerate(res["nonlinear"]["pairs"]):
            if int(q["year"]) == yr and q["outcome"] == o and q["predictor"] == p:
                nl_by_tok[tok] = i
    return {
        "out_inv": {v: k for k, v in OUT_TOK.items()},
        "pred_inv": {v: k for k, v in PRED_TOK.items()},
        "xs_index": {(m["outcome"], m["predictor"]): i
                     for i, m in enumerate(res["cross_section"]["models"])},
        "pf_index": {(m["outcome"], m["predictor"]): i
                     for i, m in enumerate(res["panel_fe"]["models"])},
        "nl_by_tok": nl_by_tok,
        "joint_index": {OUT_TOK[m["outcome"]]: i
                        for i, m in enumerate(res["joint_innovation"]["models"])},
    }


def _expected_table_cells(name: str, cells: list[str], labels: list[str], state: dict, maps: dict):
    """Expected (macro_names, results_path_prefix) for every cell of one table row."""
    n = len(cells)
    out_inv, pred_inv = maps["out_inv"], maps["pred_inv"]
    lab0 = labels[0] if labels else ""
    if name == "tab_sources.tex":
        if not lab0.startswith("Total raw files"):
            return None
        return [([], None), ([], None), (["RawFiles"], None), ([], None), (["RawMB"], None)][:n]
    if name == "tab_coverage.tex":
        tok = _TBL_COV_SERIES.get(lab0)
        if not tok:
            return None
        base = f"Lag{tok}"
        suf = ["N", "Cur", "Lag", "Stale", "Never", "CurShare", "PopCur", "MedLag"]
        return [([], None)] + [([base + s], None) for s in suf][:max(0, n - 1)]
    if name == "tab_coverage_income.tex":
        if len(labels) < 2:
            return None
        s = _TBL_INC_SERIES.get(lab0)
        inc = _TBL_INC.get(labels[1])
        if not s or not inc:
            return None
        base = f"IncLag{s}{inc}"
        suf = ["N", "Cur", "Stale", "CurShare", "StaleShare", "PopCur"]
        return [([], None), ([], None)] + [([base + x], None) for x in suf][:max(0, n - 2)]
    if name == "tab_coverage_year.tex":
        yt = {"2020": "Twenty", "2021": "TwentyOne", "2022": "TwentyTwo",
              "2023": "TwentyThree", "2024": "TwentyFour"}.get(lab0)
        if not yt:
            return None
        return [([], None)] + [([f"Cv{t}{yt}"], None) for t in ("Rd", "Res", "Pat", "Art", "Ht")][:max(0, n - 1)]
    if name == "tab_concentration.tex":
        tok = _TBL_CONC.get(lab0)
        if not tok:
            return None
        base = f"Conc{tok}"
        suf = ["N", "Total", "TopOne", "TopFive", "TopTen", "Hhi", "Gini", "TopOneName"]
        return [([], None)] + [([base + x], None) for x in suf][:max(0, n - 1)]
    if name == "tab_descriptives.tex":
        tok = _TBL_DESC.get(lab0)
        if not tok:
            return None
        base = f"D{tok}"
        return [([], None)] + [([base + x], None) for x in ("N", "Mean", "Sd", "Med", "Min", "Max")][:max(0, n - 1)]
    if name == "tab_exposure.tex":
        if lab0 == "All economies":
            return [([], None), (["BsEconN"], None), (["WRdGdpMed"], None), (["WResPmMed"], None),
                    (["WHiTechMed"], None), (["WManufMed"], None), (["WGrTenMed"], None)][:n]
        inc = _TBL_INC.get(lab0)
        if not inc:
            return None
        base = f"Inc{inc}"
        return [([], None)] + [([base + x], None) for x in
                               ("N", "RdGdpMed", "ResPmMed", "HiTechMed", "ManufMed", "GrTenMed")][:max(0, n - 1)]
    if name == "tab_owid.tex":
        tok = _TBL_OWID.get(lab0)
        if not tok:
            return None
        base = f"Ow{tok}"
        return [([], None)] + [([base + x], None) for x in
                               ("N", "Present", "Exact", "Tol", "TolShare", "GtPct")][:max(0, n - 1)]
    if name == "tab_cs_main.tex":
        if len(labels) < 2:
            return None
        out = _TBL_OUT.get(lab0)
        pred = _TBL_PRED.get(labels[1])
        if not out or not pred:
            return None
        i = maps["xs_index"].get((out_inv[out], pred_inv[pred]))
        if i is None:
            return None
        mp = f"cross_section.models.{i}."
        base = f"X{out}{pred}"
        return [([], None), ([], None),
                ([base + "MainN"], mp + "main."),
                ([base + "Biv", base + "BivP"], mp + "bivariate."),
                ([base + "Main", base + "MainLo", base + "MainHi"], mp + "main."),
                ([base + "MainP"], mp + "main."),
                ([base + "MainVif"], mp + "main."),
                ([base + "Ext", base + "ExtP"], mp + "extended.")][:n]
    if name == "tab_cs_controls.tex":
        if len(labels) < 2:
            return None
        if lab0:
            out = _TBL_OUT.get(lab0)
            if not out:
                return None
            state["out"] = out
        out = state.get("out")
        pred = _TBL_PRED.get(labels[1].split(":")[0].strip())
        spec_raw = cells[1].split(":", 1)[1].strip() if ":" in cells[1] else ""
        spec = _CS_CTRL_SPEC.get(spec_raw)
        if not out or not pred or not spec:
            return None
        tok, spec_path = spec
        i = maps["xs_index"].get((out_inv[out], pred_inv[pred]))
        if i is None:
            return None
        mp = f"cross_section.models.{i}.{spec_path}."
        base = f"X{out}{pred}{tok}"
        excl = ([base + "Excl"], None) if tok == "MainXc" else ([], None)
        return [([], None), ([], None),
                ([base + "N"], mp),
                ([base, base + "Lo", base + "Hi"], mp),
                ([base + "P"], mp), excl][:n]
    if name == "tab_panel_fe.tex":
        if len(labels) < 2:
            return None
        out = _TBL_OUT.get(lab0)
        pred = _TBL_PRED.get(labels[1])
        if not out or not pred:
            return None
        i = maps["pf_index"].get((out_inv[out], pred_inv[pred]))
        if i is None:
            return None
        mp = f"panel_fe.models.{i}."
        base = f"PF{out}{pred}"
        return [([], None), ([], None),
                ([base + "N"], mp + "main."),
                ([base + "Main", base + "MainLo", base + "MainHi"], mp + "main."),
                ([base + "PerSd"], mp + "main."),
                ([base + "MainP"], mp + "main."),
                ([base + "Bal", base + "BalP"], mp + "balanced."),
                ([base + "Xc", base + "XcP"], mp + "excl_extreme.")][:n]
    if name == "tab_nonlinear.tex":
        tok = _TBL_NL.get(lab0)
        i = maps["nl_by_tok"].get(tok)
        if i is None:
            return None
        mp = f"nonlinear.pairs.{i}."
        base = f"Nl{tok}"
        if len(cells) > 3 and "out of range" in cells[3]:
            turn = ([], None)
        else:
            turn = ([base + "Turn", base + "TurnLo", base + "TurnHi"], mp + "quadratic.")
        return [([], None),
                ([base + "N"], mp + "hinge."),
                ([base + "QuadBTwo", base + "QuadP"], mp + "quadratic."),
                turn,
                ([base + "Knot"], mp + "hinge."),
                ([base + "Below"], mp + "hinge."),
                ([base + "Change", base + "ChangeP"], mp + "hinge.")][:n]
    if name == "tab_quartiles.tex":
        tok = _TBL_NL.get(lab0)
        i = maps["nl_by_tok"].get(tok)
        if i is None:
            return None
        mp = f"nonlinear.pairs.{i}."
        base = f"Nl{tok}"
        return [([], None), ([], None),
                ([base + "QOneY", base + "QOneX"], mp + "quartile_means.0."),
                ([base + "QTwoY", base + "QTwoX"], mp + "quartile_means.1."),
                ([base + "QThreeY", base + "QThreeX"], mp + "quartile_means.2."),
                ([base + "QFourY", base + "QFourX"], mp + "quartile_means.3."),
                ([base + "N"], mp + "hinge."), ([], None), ([], None)][:n]
    if name == "tab_decomp.tex":
        comp = _DEC_COMP.get(lab0)
        if comp is None:
            return None
        sufs, sub = comp
        bases = (("DecLeadHt", "high_tech_exports"), ("DecLeadMv", "manuf_va"),
                 ("DecLeadGr", "growth10"))
        row = [([], None)]
        for b, o in bases:
            row.append(([b + s for s in sufs], f"decomposition.leader_laggard.{o}.{sub}"))
        return row[:n]
    if name == "tab_decomp_threefold.tex":
        comp = _DEC3_COMP.get(lab0)
        if comp is None:
            return None
        sufs, sub = comp
        bases = (("DecIncHt", "income_gap.high_tech_exports"),
                 ("DecIncGr", "income_gap.growth10"),
                 ("DecLeadHt", "leader_laggard.high_tech_exports"))
        row = [([], None)]
        for b, grp_out in bases:
            row.append(([b + s for s in sufs], f"decomposition.{grp_out}.{sub}"))
        return row[:n]
    if name == "tab_joint.tex":
        out = _TBL_OUT.get(lab0)
        if not out:
            return None
        i = maps["joint_index"].get(out)
        if i is None:
            return None
        mp = f"joint_innovation.models.{i}."
        base = f"Joint{out}"
        return [([], None),
                ([base + "N"], mp),
                ([base + "RTwo"], mp),
                ([base + "Rd", base + "RdP"], mp),
                ([base + "Res", base + "ResP"], mp),
                ([base + "Pat", base + "PatP"], mp)][:n]
    return None


def _expected_row_order(name: str, res: dict) -> tuple[list[str], int] | None:
    """Canonical row key sequence (and the cell index that carries the key macro) per table."""
    if name == "tab_cs_main.tex":
        keys = [f"X{OUT_TOK[o]}{PRED_TOK[p]}MainN"
                for o in ("high_tech_exports", "manuf_va", "growth10")
                for p in ("rd_gdp", "researchers_pm", "patents_pm", "articles_pm")]
        return keys, 2
    if name == "tab_panel_fe.tex":
        return [f"PF{OUT_TOK[m['outcome']]}{PRED_TOK[m['predictor']]}N"
                for m in res["panel_fe"]["models"]], 2
    if name == "tab_cs_controls.tex":
        pairs = (("high_tech_exports", "rd_gdp"), ("manuf_va", "rd_gdp"),
                 ("growth10", "rd_gdp"), ("high_tech_exports", "researchers_pm"))
        specs = ("Biv", "Inc", "Hum", "Main", "MainXc", "Ext")
        return [f"X{OUT_TOK[o]}{PRED_TOK[p]}{s}N" for o, p in pairs for s in specs], 2
    if name == "tab_nonlinear.tex":
        return [f"Nl{NL_TOK[(2022, q['outcome'], q['predictor'])]}N"
                for q in res["nonlinear"]["pairs"]], 1
    if name == "tab_quartiles.tex":
        return [f"Nl{NL_TOK[(2022, q['outcome'], q['predictor'])]}QOneY"
                for q in res["nonlinear"]["pairs"]], 2
    if name == "tab_decomp.tex":
        return ["DecLeadHt" + s for s in ("LogGdpContrib", "TertContrib", "InvestContrib",
                                           "NetContrib", "TradeContrib", "MeanHigh", "MeanLow",
                                           "Gap", "Expl", "Share", "Unexpl")], 1
    if name == "tab_decomp_threefold.tex":
        return ["DecIncHt" + s for s in ("LogGdpContrib", "TertContrib", "InvestContrib",
                                          "NetContrib", "TradeContrib", "Gap", "Expl", "TfEnd",
                                          "TfCoef", "TfInter")], 1
    if name == "tab_joint.tex":
        return [f"Joint{OUT_TOK[m['outcome']]}N"
                for m in res["joint_innovation"]["models"]], 1
    return None


def check_table_cell_pins(table_texts: dict[str, str], claims: dict | None = None):
    """G4 column/specification + row-value pin: exact expected macro set per cell and path check.

    Also pins the row order of the model tables against the stored model order (a whole-row
    swap of label and macros keeps every cell self-consistent and is caught only here).
    """
    res = load_json(RESULTS / "analysis_results.json")
    if claims is None:
        claims = {c["macro"]: c for c in load_json(RESULTS / "macro_claims.json")["claims"]}
    maps = _table_cell_pin_maps(res)
    findings: list[str] = []
    rows = 0
    cells_checked = 0
    for name, text in sorted(table_texts.items()):
        state: dict = {"out": None}
        order = _expected_row_order(name, res)
        seq: list[str] = []
        for ln in text.splitlines():
            if not ln.rstrip().endswith("\\\\") or "\\Sf" not in ln:
                continue
            rows += 1
            cells = _split_row_cells(ln)
            labels: list[str] = []
            for c in cells:
                if "\\Sf" in c:
                    break
                labels.append(_norm_lab(c))
            exp = _expected_table_cells(name, cells, labels, state, maps)
            if exp is None:
                findings.append(f"G4 {name}: cell pin could not resolve the row {labels[:2]!r} "
                                f"(label not in the pin dictionary)")
                continue
            if order is not None:
                ki = order[1]
                seq.append(exp[ki][0][0] if ki < len(exp) and exp[ki][0] else "")
            for ci in range(max(len(exp), len(cells))):
                cells_checked += 1
                got = re.findall(r"\\Sf([A-Za-z]+)", cells[ci]) if ci < len(cells) else []
                want, pref = exp[ci] if ci < len(exp) else ([], None)
                if sorted(got) != sorted(want):
                    findings.append(f"G4 {name}: row {labels[:2]!r} column {ci}: expected macros "
                                    f"{want}, found {got}")
                for m in got:
                    c = claims.get("Sf" + m)
                    if c is None:
                        findings.append(f"G4 {name}: unknown macro \\Sf{m} in row {labels[:2]!r}")
                        continue
                    path = str(c["path"])
                    if pref and not path.startswith("literal:") and not path.startswith(pref):
                        findings.append(f"G4 {name}: row {labels[:2]!r} column {ci}: macro \\Sf{m} "
                                        f"points to {path}, outside the labelled model {pref}")
        if order is not None and seq != order[0]:
            diff = next((k for k, (a, b) in enumerate(zip(seq, order[0])) if a != b),
                        min(len(seq), len(order[0])))
            findings.append(f"G4 {name}: row order differs from the stored model order at row {diff}: "
                            f"expected {order[0][diff:diff + 2]}, found {seq[diff:diff + 2]} "
                            f"(rows {len(seq)} vs {len(order[0])})")
    return findings, {"rows": rows, "cells": cells_checked}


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
    body = re.sub(r"\\Sf[A-Za-z]+(?:\{\})?", " ", body)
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
    pin_findings, pin_info = check_main_tex_context_pins(main)
    findings.extend(pin_findings)
    return findings, {"n_prose_decimals": len(toks), "n_outside_pool": len(bad),
                      "context_pins": pin_info}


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


def _bounded(wdi: dict) -> dict:
    return {code: {k: _bound(v, WDI_FIELDS[code][1]) for k, v in d.items() if k[0] in _real_iso_cached}
            for code, d in wdi.items()}


def _expected_panel_cells(iso: str, year: int, wdi: dict, bnd: dict):
    vals = {}
    for code, (name, _bound_type) in WDI_FIELDS.items():
        vals[name] = bnd[code].get((iso, year))
    gp = vals["gdp_pc"]
    pop = vals["pop_total"]
    vals["log_gdp_pc"] = math.log(gp) if gp is not None and gp > 0 else None
    vals["log_pop"] = math.log(pop) if pop is not None and pop > 0 else None
    gt = gp * pop if (gp is not None and pop is not None) else None
    vals["gdp_total"] = gt
    vals["rd_usd"] = (vals["rd_gdp"] / 100.0 * gt
                      if vals["rd_gdp"] is not None and gt is not None else None)
    vals["researchers_n"] = (vals["researchers_pm"] * pop / 1e6
                             if vals["researchers_pm"] is not None and pop is not None else None)
    vals["patents_total"] = (vals["patents_res"] + vals["patents_nonres"]
                             if vals["patents_res"] is not None and vals["patents_nonres"] is not None
                             else None)
    vals["patents_pm"] = (1e6 * vals["patents_res"] / pop
                          if vals["patents_res"] is not None and pop is not None and pop > 0 else None)
    vals["patents_total_pm"] = (1e6 * vals["patents_total"] / pop
                                if vals["patents_total"] is not None and pop is not None and pop > 0
                                else None)
    vals["articles_pm"] = (1e6 * vals["journal_articles"] / pop
                           if vals["journal_articles"] is not None and pop is not None and pop > 0
                           else None)
    vals["ip_receipts_pc"] = (vals["ip_receipts"] / pop
                              if vals["ip_receipts"] is not None and pop is not None and pop > 0
                              else None)
    vals["ip_payments_pc"] = (vals["ip_payments"] / pop
                              if vals["ip_payments"] is not None and pop is not None and pop > 0
                              else None)
    vals["ip_receipts_gdp"] = (100.0 * vals["ip_receipts"] / gt
                               if vals["ip_receipts"] is not None and gt is not None and gt > 0
                               else None)
    vals["ip_payments_gdp"] = (100.0 * vals["ip_payments"] / gt
                               if vals["ip_payments"] is not None and gt is not None and gt > 0
                               else None)
    for gname, span in (("growth10", 10), ("growth20", 20)):
        prev = bnd["NY.GDP.PCAP.KD"].get((iso, year - span))
        if gp is not None and gp > 0 and prev is not None and prev > 0:
            vals[gname] = 100.0 * ((gp / prev) ** (1.0 / span) - 1.0)
        else:
            vals[gname] = None
    return vals


def _read_processed(name):
    with (PROC / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _latest_year(iso, series, wdi, real):
    if series.startswith("WDI:"):
        code = series.split(":", 1)[1]
        obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
    else:
        obs = []
    return max(obs) if obs else None


def _owid_expected(real, wdi, bnd):
    out = {}
    for slug, (var, code) in OWID_MIRRORS.items():
        text = (RAW / "owid" / f"{slug}.csv").read_text(encoding="utf-8")
        rdr = csv.DictReader(text.splitlines())
        col = [c for c in (rdr.fieldnames or []) if c not in ("Entity", "Code", "Year")]
        colname = col[0]
        owid = {}
        for r in rdr:
            iso = (r.get("Code") or "").strip()
            if iso not in real:
                continue
            try:
                yr = int(r["Year"])
            except (TypeError, ValueError):
                continue
            v = fnum(r.get(colname))
            if v is not None:
                owid[(iso, yr)] = v
        wdi_keys = {k for k, v in wdi[code].items()
                    if k[0] in real and k[1] in COVERAGE_YEARS and v is not None}
        overlap = sorted(set(owid) & wdi_keys)
        n_present = n_exact = n_tol = n_gt1 = 0
        max_abs = 0.0
        for k in overlap:
            a = bnd[code].get(k)
            if a is None:
                continue
            n_present += 1
            b = owid[k]
            diff = abs(a - b)
            if diff < 1e-9:
                n_exact += 1
            if diff <= 1e-4 * max(1.0, abs(a)):
                n_tol += 1
            if diff / max(abs(a), 1e-12) > 0.01 and diff > 1e-6:
                n_gt1 += 1
            if diff > max_abs:
                max_abs = diff
        out[var] = {"n_overlap": len(overlap), "n_present": n_present, "n_exact": n_exact,
                    "n_within_tol": n_tol, "n_rel_gt_1pct": n_gt1, "max_abs_diff": max_abs}
    return out


_real_iso_cached: set[str] = set()


def check_rederive():
    global _real_iso_cached
    findings = []
    info = {}
    real = _real_iso()
    _real_iso_cached = real
    wdi = _raw_wdi()
    bnd = _bounded(wdi)

    # ---- panel ----
    panel = _read_processed("panel.csv")
    if len(panel) != 217 * 24:
        findings.append(f"G7 panel rows {len(panel)} != 5208")
    p_checked = 0
    for pr in panel:
        iso, year = pr["iso3"], int(pr["year"])
        if iso not in real:
            findings.append(f"G7 panel non-real economy {iso}")
            continue
        if year not in PANEL_YEARS:
            findings.append(f"G7 panel year outside 2000-2023 {year}")
        exp = _expected_panel_cells(iso, year, wdi, bnd)
        for field, ev in exp.items():
            pv = fnum(pr.get(field))
            if (ev is None) != (pv is None):
                findings.append(f"G7 panel presence mismatch {iso} {year} {field}: raw {ev} processed {pv}")
            elif ev is not None and abs(ev - pv) > 1e-7 * max(1.0, abs(ev)):
                findings.append(f"G7 panel value mismatch {iso} {year} {field}: raw {ev} processed {pv}")
            p_checked += 1
    info["panel_cells_checked"] = p_checked

    # ---- cross_section.csv ----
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
        exp = _expected_panel_cells(iso, REF_YEAR, wdi, bnd)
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
    if len(lag_rows) != 217 * 20:
        findings.append(f"G7 coverage_lag rows {len(lag_rows)} != 4340")
    lag_checked = 0
    for lr in lag_rows:
        iso, s = lr["iso3"], lr["series"]
        if not s.startswith("WDI:"):
            findings.append(f"G7 unknown coverage series {s}")
            continue
        code = s.split(":", 1)[1]
        obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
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

    # ---- coverage_by_year.csv ----
    cby = _read_processed("coverage_by_year.csv")
    if len(cby) != 20 * 30:
        findings.append(f"G7 coverage_by_year rows {len(cby)} != 600")
    for r in cby:
        code = r["series"].split(":", 1)[1]
        y = int(r["year"])
        exp_n = sum(1 for iso in real if bnd[code].get((iso, y)) is not None)
        if int(r["n_present"]) != exp_n:
            findings.append(f"G7 coverage_by_year mismatch {r['series']} {y}: {r['n_present']} vs {exp_n}")

    # ---- economy_coverage.csv ----
    ec_rows = _read_processed("economy_coverage.csv")
    if len(ec_rows) != 217:
        findings.append(f"G7 economy_coverage rows {len(ec_rows)} != 217")
    ec_checked = 0
    for er in ec_rows:
        iso = er["iso3"]
        n_cur = n_stale = n_never = 0
        latest = {}
        for code in WDI_FIELDS:
            s = "WDI:" + code
            obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
            if obs:
                ly = max(obs)
                latest[s] = ly
                lag = LAG_REF_YEAR - ly
                st = "current" if lag == 0 else ("lag1_2" if lag <= 2 else "stale_gt2")
            else:
                ly = None
                latest[s] = None
                st = "never"
            if st == "current":
                n_cur += 1
            elif st in ("stale_gt2", "never"):
                n_stale += 1
            if st == "never":
                n_never += 1
        if int(er["n_series_current"]) != n_cur:
            findings.append(f"G7 economy_coverage n_series_current mismatch {iso}")
        if int(er["n_series_stale_or_never"]) != n_stale:
            findings.append(f"G7 economy_coverage n_series_stale_or_never mismatch {iso}")
        if int(er["n_series_never"]) != n_never:
            findings.append(f"G7 economy_coverage n_series_never mismatch {iso}")
        for col, code in (("latest_rd_year", "GB.XPD.RSDV.GD.ZS"),
                          ("latest_researchers_year", "SP.POP.SCIE.RD.P6"),
                          ("latest_patents_year", "IP.PAT.RESD"),
                          ("latest_articles_year", "IP.JRN.ARTC.SC"),
                          ("latest_high_tech_year", "TX.VAL.TECH.MF.ZS"),
                          ("latest_ip_receipts_year", "BX.GSR.ROYL.CD")):
            exp = latest["WDI:" + code]
            pv = er[col]
            if (exp is None and pv != "") or (exp is not None and pv != str(exp)):
                findings.append(f"G7 economy_coverage {col} mismatch {iso}: {pv} vs {exp}")
        r22 = next((r for r in xs_rows if r["iso3"] == iso), None)
        flags = {
            "has_rd_2024": latest["WDI:GB.XPD.RSDV.GD.ZS"] == 2024,
            "has_rd_2023": latest["WDI:GB.XPD.RSDV.GD.ZS"] == 2023,
            "has_researchers_2024": latest["WDI:SP.POP.SCIE.RD.P6"] == 2024,
            "has_hightech_2024": latest["WDI:TX.VAL.TECH.MF.ZS"] == 2024,
            "has_patents_2024": latest["WDI:IP.PAT.RESD"] == 2024,
            "has_articles_2023": latest["WDI:IP.JRN.ARTC.SC"] == 2023,
            "has_rd_2022": (bnd["GB.XPD.RSDV.GD.ZS"].get((iso, 2022)) is not None),
            "has_researchers_2022": (bnd["SP.POP.SCIE.RD.P6"].get((iso, 2022)) is not None),
            "has_high_tech_2022": (bnd["TX.VAL.TECH.MF.ZS"].get((iso, 2022)) is not None),
        }
        cells = _expected_panel_cells(iso, REF_YEAR, wdi, bnd)
        flags["has_core_innovation_2022"] = all(cells[c] is not None for c in CORE_INNOVATION_2022_FIELDS)
        for flag, cond in flags.items():
            if str(er[flag]) != str(cond):
                findings.append(f"G7 economy_coverage {flag} mismatch {iso}: {er[flag]} vs {cond}")
            ec_checked += 1
        if r22 is not None:
            for flag, cond in (("has_rd_2022", cells["rd_gdp"] is not None),
                               ("has_researchers_2022", cells["researchers_pm"] is not None)):
                pass
    info["economy_coverage_cells_checked"] = ec_checked

    # ---- OWID cross-check ----
    ow = _read_processed("owid_crosscheck.csv")
    exp_ow = _owid_expected(real, wdi, bnd)
    for r in ow:
        var = r["series"]
        exp = exp_ow[var]
        for col, key in (("n_overlap", "n_overlap"), ("n_overlap_wdi_bounded_present", "n_present"),
                         ("n_exact", "n_exact"), ("n_within_tol", "n_within_tol"),
                         ("n_rel_gt_1pct", "n_rel_gt_1pct")):
            if int(r[col]) != exp[key]:
                findings.append(f"G7 owid {var} {col} mismatch: {r[col]} vs {exp[key]}")
        if abs(fnum(r["max_abs_diff"]) - exp["max_abs_diff"]) > 1e-6 * max(1.0, exp["max_abs_diff"]):
            findings.append(f"G7 owid {var} max_abs_diff mismatch")
    info["owid_series_checked"] = len(ow)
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
                if any(bad in rel for bad in ("__pycache__", ".pytest_cache",
                                              "independent_verification_report.md",
                                              "audit_response.md")):
                    findings.append(f"G9 forbidden entry in zip: {rel}")
    except zipfile.BadZipFile:
        findings.append("G9 zip is corrupt")
    return findings, info


# ------------------------------------------------------------------ G10 consistency / reproduction
OUT_TOK = {"high_tech_exports": "Ht", "manuf_va": "Mv", "growth10": "GrTen",
           "gdp_growth": "Grow", "ip_payments_gdp": "IpPay", "med_high_tech_va": "MhTech"}
PRED_TOK = {"rd_gdp": "Rd", "researchers_pm": "Res", "patents_pm": "Pat", "articles_pm": "Art"}
NL_TOK = {
    (2022, "high_tech_exports", "rd_gdp"): "HtRd", (2022, "manuf_va", "rd_gdp"): "MvRd",
    (2022, "growth10", "rd_gdp"): "GrRd", (2022, "med_high_tech_va", "rd_gdp"): "MhRd",
    (2022, "high_tech_exports", "researchers_pm"): "HtRes",
    (2022, "manuf_va", "researchers_pm"): "MvRes",
    (2022, "growth10", "researchers_pm"): "GrRes",
}
SERIES_TOK = {
    "WDI:GB.XPD.RSDV.GD.ZS": "RdGdp", "WDI:SP.POP.SCIE.RD.P6": "ResPm",
    "WDI:SP.POP.TECH.RD.P6": "TechPm", "WDI:IP.PAT.RESD": "PatRes",
    "WDI:IP.PAT.NRES": "PatNres", "WDI:IP.JRN.ARTC.SC": "JArt",
    "WDI:TX.VAL.TECH.MF.ZS": "HiTech", "WDI:BX.GSR.ROYL.CD": "IpRec",
    "WDI:BM.GSR.ROYL.CD": "IpPay", "WDI:SE.TER.ENRR": "Tert",
    "WDI:IT.NET.USER.ZS": "Net", "WDI:NE.GDI.TOTL.ZS": "Invest",
    "WDI:NY.GDP.PCAP.KD": "Gdppc", "WDI:NY.GDP.MKTP.KD.ZG": "Growth",
    "WDI:NV.IND.MANF.ZS": "Manuf", "WDI:NV.IND.TOTL.ZS": "Industry",
    "WDI:NV.MNF.TECH.ZS.UN": "MhTech", "WDI:SE.XPD.TOTL.GD.ZS": "EduExp",
    "WDI:NE.TRD.GNFS.ZS": "Trade", "WDI:SP.POP.TOTL": "Pop",
}
CONC_TOK = {"rd_usd": "Rd", "researchers_n": "Res", "patents_total": "Pat",
            "journal_articles": "Art", "ip_receipts": "IpRec", "gdp_total": "Gdp"}
DEC_KEYS = {("leader_laggard", "high_tech_exports"): "LeadHt",
            ("leader_laggard", "manuf_va"): "LeadMv",
            ("leader_laggard", "growth10"): "LeadGr",
            ("income_gap", "high_tech_exports"): "IncHt",
            ("income_gap", "growth10"): "IncGr"}


def check_required_document_tokens(texts, required=None):
    """P3: required headline numeric tokens in README.md / manuscript_kr.md."""
    required = REQUIRED_DOC_TOKENS if required is None else required
    errors = []
    for name in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md"):
        text = texts.get(name)
        if text is None:
            continue
        for tok in required.get(name, []):
            if re.search(r"(?<![\d.])" + re.escape(tok) + _NUM_AFTER, text) is None:
                errors.append(f"{name}: required token {tok} missing from the document")
    return errors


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


def _gini(values):
    x = sorted(v for v in values if v > 0)
    n = len(x)
    total = sum(x)
    if n == 0 or total <= 0:
        return None
    return (2.0 * sum((i + 1) * v for i, v in enumerate(x)) / (n * total)) - (n + 1.0) / n


def check_static_consistency():
    findings = []
    info = {}
    res = load_json(RESULTS / "analysis_results.json")
    cov = res["coverage"]
    sl = {r["series"]: r for r in cov["series_lag"]}
    if len(cov["series_lag"]) != 20:
        findings.append(f"G10 series_lag has {len(cov['series_lag'])} series, expected 20")
    total_series_rows = sum(r["n_economies"] for r in cov["series_lag"])
    if total_series_rows != 217 * 20:
        findings.append(f"G10 series-lag rows sum {total_series_rows} != 4340")
    for r in cov["series_lag"]:
        if sum(r["counts"].values()) != r["n_economies"]:
            findings.append(f"G10 status partition mismatch for {r['series']}")
        if r["n_economies"] != 217:
            findings.append(f"G10 series {r['series']} n_economies != 217")
    # coverage_by_year rows are 30 years per series
    for var, d in cov["coverage_by_year"].items():
        if len(d) != 30:
            findings.append(f"G10 coverage_by_year {var} has {len(d)} years != 30")
    # concentration recomputation from the processed cross-section
    xs = _read_processed("cross_section.csv")
    for var, tok in CONC_TOK.items():
        c = cov["concentration"][var]
        vals = sorted(float(r[var]) for r in xs if r[var] not in ("", None) and float(r[var]) > 0)
        if len(vals) != c["n"]:
            findings.append(f"G10 concentration {var} n {c['n']} != {len(vals)}")
            continue
        total = sum(vals)
        shares = [v / total for v in vals]
        hhi = 10000.0 * sum(s * s for s in shares)
        if abs(hhi - c["hhi"]) > 1e-6 * max(1.0, hhi):
            findings.append(f"G10 concentration {var} HHI {c['hhi']} != recomputed {hhi}")
        g = _gini(vals)
        if abs(g - c["gini"]) > 1e-9:
            findings.append(f"G10 concentration {var} Gini {c['gini']} != recomputed {g}")
        _disp = {"rd_usd": 1e12, "researchers_n": 1e6, "patents_total": 1e3,
                 "journal_articles": 1e3, "ip_receipts": 1e9, "gdp_total": 1e12}[var]
        if abs(c.get("total_display", 0.0) - total / _disp) > 1e-9 * max(1.0, total / _disp):
            findings.append(f"G10 concentration {var} total_display != total / display divisor")
        if abs(c["top1_share"] - shares[-1]) > 1e-12:
            findings.append(f"G10 concentration {var} top1_share mismatch")
        if abs(c["top5_share"] - sum(shares[-5:])) > 1e-12:
            findings.append(f"G10 concentration {var} top5_share != sum of top 5")
        if abs(c["top10_share"] - sum(shares[-10:])) > 1e-12:
            findings.append(f"G10 concentration {var} top10_share != sum of top 10")
        if abs(sum(t["share"] for t in c["top5"]) - c["top5_share"]) > 1e-12:
            findings.append(f"G10 concentration {var} top5 list does not sum to top5_share")
    # blind spot summary
    bs = cov["blind_spot_summary"]
    rd = sl["WDI:GB.XPD.RSDV.GD.ZS"]
    if bs["rd_current_n"] != rd["counts"].get("current", 0):
        findings.append("G10 blind_spot rd_current_n differs from series_lag")
    if bs["rd_stale_or_never_n"] != rd["counts"].get("stale_gt2", 0) + rd["counts"].get("never", 0):
        findings.append("G10 blind_spot rd_stale_or_never_n differs from series_lag")
    ec_rows = _read_processed("economy_coverage.csv")
    if bs["core_complete_n"] != sum(1 for r in ec_rows if r["has_core_innovation_2022"] == "True"):
        findings.append("G10 core_complete_n differs from economy_coverage.csv")
    if sum(x["n_complete"] for x in bs["core_complete_by_income"].values()) != bs["core_complete_n"]:
        findings.append("G10 core-complete by income does not sum to core_complete_n")
    if abs(bs["core_complete_share"] - bs["core_complete_n"] / bs["n_economies"]) > 1e-12:
        findings.append("G10 core_complete_share != n / economies")
    for var, key in (("rd_gdp", "rd_2022_n"), ("researchers_pm", "researchers_2022_n")):
        if bs[key] != cov["coverage_by_year"][var]["2022"]:
            findings.append(f"G10 blind_spot {key} != coverage_by_year 2022")
    if bs["rd_2023_n"] != cov["coverage_by_year"]["rd_gdp"]["2023"]:
        findings.append("G10 blind_spot rd_2023_n != coverage_by_year 2023")
    if bs["rd_2024_n"] != cov["coverage_by_year"]["rd_gdp"]["2024"]:
        findings.append("G10 blind_spot rd_2024_n != coverage_by_year 2024")
    if bs["articles_2023_n"] != cov["coverage_by_year"]["journal_articles"]["2023"]:
        findings.append("G10 blind_spot articles_2023_n != coverage_by_year 2023")
    # rankings match sorted tables
    rank = cov["rankings"]
    cc = bs["core_complete_by_income"]
    if rank["core_complete_lowest_income"]["group"] != min(cc, key=lambda k: cc[k]["share"]):
        findings.append("G10 core_complete_lowest_income ranking mismatch")
    if rank["core_complete_highest_income"]["group"] != max(cc, key=lambda k: cc[k]["share"]):
        findings.append("G10 core_complete_highest_income ranking mismatch")
    inc22 = {r["income_group"]: r for r in cov["by_income_2022"]}
    for key, field in (("rd_median_top_income", "rd_gdp"),
                       ("hightech_median_top_income", "high_tech_exports"),
                       ("growth_median_top_income", "growth10")):
        g = max(inc22, key=lambda k: inc22[k][field]["median"])
        if rank[key]["group"] != g:
            findings.append(f"G10 {key} ranking mismatch")
    rd_inc = {r["income_group"]: r for r in cov["series_lag_by_income"] if r["series"] == "WDI:GB.XPD.RSDV.GD.ZS"}
    if rank["rd_current_lowest_income"]["group"] != min(rd_inc, key=lambda k: rd_inc[k]["share_current"]):
        findings.append("G10 rd_current_lowest_income ranking mismatch")
    # decomposed identities
    dec = res["decomposition"]
    for grp in ("leader_laggard", "income_gap"):
        for out, blk in dec[grp].items():
            d, tf = blk["oaxaca"], blk["threefold"]
            if abs(d["explained"]["estimate"] + d["unexplained"]["estimate"] - d["gap"]) > 1e-8 * max(1.0, abs(d["gap"])):
                findings.append(f"G10 decomposition {grp}.{out}: explained + unexplained != gap")
            if abs(sum(c["contribution"] for c in d["components"]) - d["explained"]["estimate"]) > 1e-8 * max(1.0, abs(d["gap"])):
                findings.append(f"G10 decomposition {grp}.{out}: components do not sum to explained")
            if abs(tf["endowment"] + tf["coefficient"] + tf["interaction"] - tf["gap"]) > 1e-8 * max(1.0, abs(tf["gap"])):
                findings.append(f"G10 decomposition {grp}.{out}: three-fold parts do not sum to gap")
            if abs(d["gap"] - tf["gap"]) > 1e-9 * max(1.0, abs(d["gap"])):
                findings.append(f"G10 decomposition {grp}.{out}: pooled and three-fold gaps differ")
    # nonlinear identities
    for p in res["nonlinear"]["pairs"]:
        q, h = p["quadratic"], p["hinge"]
        if q.get("turning_point") is not None:
            back = q["mean_x"] + q["sd_x"] * q["turning_point_z"]
            if abs(back - q["turning_point"]["estimate"]) > 1e-9 * max(1.0, abs(back)):
                findings.append(f"G10 turning point back-transform mismatch {p['outcome']} {p['predictor']}")
            if abs(q.get("turning_point_backtransform") - back) > 1e-9 * max(1.0, abs(back)):
                findings.append(f"G10 stored turning_point_backtransform mismatch {p['outcome']} {p['predictor']}")
        if abs(h["slope_below"]["estimate"] + h["slope_change"]["estimate"] - h["slope_above"]["estimate"]) > 1e-9:
            findings.append(f"G10 hinge slope above != below + change ({p['outcome']} {p['predictor']})")
        if abs(h["knot"] - h["knot_median"]) > 1e-12:
            findings.append(f"G10 hinge knot != sample median ({p['outcome']} {p['predictor']})")
        if q["mean_x"] is not None and q["sd_x"] is not None:
            vals = sorted(float(r[p["predictor"]]) for r in xs
                          if r[p["predictor"]] not in ("", None) and r[p["outcome"]] not in ("", None))
            # turning-point z uses the complete-case sample, not all cross-section rows; only check
            # that the grid covers the observed range
            if abs(q["grid_x"][0] - q["x_min"]) > 1e-9 or abs(q["grid_x"][-1] - q["x_max"]) > 1e-9:
                findings.append(f"G10 quadratic grid does not span observed range ({p['outcome']} {p['predictor']})")
    # model N sanity
    for m in res["cross_section"]["models"]:
        a = m.get("main")
        if a and a["n"] > m["n_outcome"]:
            findings.append(f"G10 model N exceeds outcome N: {m['outcome']} {m['predictor']}")
    for m in res["panel_fe"]["models"]:
        if m["balanced"] and m["balanced"]["n"] > m["main"]["n"]:
            findings.append(f"G10 balanced N exceeds main N: {m['outcome']} {m['predictor']}")
    # macro family routing
    claims = {c["macro"]: c for c in load_json(RESULTS / "macro_claims.json")["claims"]}
    xs_index = {(m["outcome"], m["predictor"]): i for i, m in enumerate(res["cross_section"]["models"])}
    inv_out = {v: k for k, v in OUT_TOK.items()}
    inv_pred = {v: k for k, v in PRED_TOK.items()}
    pft_index = {(m["outcome"], m["predictor"]): i for i, m in enumerate(res["panel_fe"]["models"])}
    nl_index = {(int(p["year"]), p["outcome"], p["predictor"]): i
                for i, p in enumerate(res["nonlinear"]["pairs"])}
    inv_nl = {v: k for k, v in NL_TOK.items()}
    dec_index = {tok: (grp, out) for (grp, out), tok in DEC_KEYS.items()}
    inv_series = {v: k for k, v in SERIES_TOK.items()}
    inv_conc = {v: k for k, v in CONC_TOK.items()}
    ow_rows = cov["owid_crosscheck"]
    ow_index = {r["series"]: i for i, r in enumerate(ow_rows)}
    ow_tok = {"Rd": "rd_gdp", "Res": "researchers_pm", "Art": "journal_articles"}
    jointly = {OUT_TOK[m["outcome"]]: i for i, m in enumerate(res["joint_innovation"]["models"])}
    corr_tok = {"RdRes": ("rd_gdp", "researchers_pm"), "RdPat": ("rd_gdp", "patents_pm"),
                "RdArt": ("rd_gdp", "articles_pm"),
                "ResPat": ("researchers_pm", "patents_pm"),
                "ResArt": ("researchers_pm", "articles_pm"),
                "PatArt": ("patents_pm", "articles_pm")}
    corr_pairs = {(c["var_a"], c["var_b"]): i
                  for i, c in enumerate(res["correlations_2022"]["pairs"])}
    inc_index = {r["income_group"]: i for i, r in enumerate(cov["by_income_2022"])}
    inv_inc = {v: k for k, v in {"High income": "High", "Upper middle income": "Umc",
                                  "Lower middle income": "Lmc", "Low income": "Low"}.items()}
    desc_tok_inv = {DESC_TOK_LOCAL[v]: v for v in res["descriptives"]["cross_section_2022"]}
    world_tok_inv = {DESC_TOK_LOCAL[v]: v for v in cov["world_2022"] if v in DESC_TOK_LOCAL}
    inv_lag = {v: k for k, v in SERIES_TOK.items()}
    inv_inc_tok = {"High": "High income", "Umc": "Upper middle income",
                   "Lmc": "Lower middle income", "Low": "Low income"}
    yr_tok = {"Twenty": "2020", "TwentyOne": "2021", "TwentyTwo": "2022",
              "TwentyThree": "2023", "TwentyFour": "2024"}
    hit = 0
    for nm, c in claims.items():
        path = c["path"]
        if path.startswith("literal:"):
            continue
        hit += 1
        if path.startswith("meta."):
            continue
        if nm in ("SfDecLeadThreshold", "SfDecLaggardThreshold", "SfDecLeadN", "SfDecLaggardN"):
            if not path.startswith("decomposition."):
                findings.append(f"G10 decomposition-level macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfDec"):
            k = next((t for t in dec_index if nm.startswith("SfDec" + t)), None)
            if k is None:
                findings.append(f"G10 decomposition macro has unknown token: {nm}")
                continue
            grp, out = dec_index[k]
            if not path.startswith(f"decomposition.{grp}.{out}."):
                findings.append(f"G10 decomposition macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfX"):
            mm = re.match(r"^SfX(Ht|Mv|GrTen)(Rd|Res|Pat|Art)(Biv|Inc|Hum|MainXc|Main|Ext)", nm)
            if not mm:
                findings.append(f"G10 unknown cross-section macro {nm}")
                continue
            i = xs_index.get((inv_out[mm.group(1)], inv_pred[mm.group(2)]))
            spec = {"Biv": "bivariate", "Inc": "income", "Hum": "human", "Main": "main",
                    "MainXc": "main_excl_extreme", "Ext": "extended"}[mm.group(3)]
            if i is None or not path.startswith(f"cross_section.models.{i}.{spec}."):
                findings.append(f"G10 cross-section macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfPF"):
            mm = re.match(r"^SfPF(Grow|Ht|IpPay|Mv)(Rd|Res|Pat|Art)", nm)
            if not mm:
                findings.append(f"G10 unknown panel macro {nm}")
                continue
            i = pft_index.get((inv_out[mm.group(1)], inv_pred[mm.group(2)]))
            if i is None or not path.startswith(f"panel_fe.models.{i}."):
                findings.append(f"G10 panel macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfNl"):
            tok = next((t for t in inv_nl if nm.startswith("SfNl" + t)), None)
            if tok is None:
                findings.append(f"G10 nonlinear macro has unknown token: {nm}")
                continue
            i = nl_index.get(inv_nl[tok])
            if i is None or not path.startswith(f"nonlinear.pairs.{i}."):
                findings.append(f"G10 nonlinear macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfConc"):
            tok = next((t for t in inv_conc if nm.startswith("SfConc" + t)), None)
            if tok is None or not path.startswith(f"coverage.concentration.{inv_conc[tok]}."):
                findings.append(f"G10 concentration macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfIncLag"):
            tok = next((t for t in inv_series if nm.startswith("SfIncLag" + t)), None)
            if tok is None:
                findings.append(f"G10 income-lag macro has unknown token: {nm}")
                continue
            inc = next((t for t in inv_inc_tok if nm.startswith("SfIncLag" + tok + t)), None)
            idx = next((i for i, r in enumerate(cov["series_lag_by_income"])
                        if r["series"] == inv_series[tok] and r["income_group"] == inv_inc_tok.get(inc)), None)
            if idx is None or not path.startswith(f"coverage.series_lag_by_income.{idx}."):
                findings.append(f"G10 income-lag macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfLag"):
            tok = next((t for t in inv_series if nm.startswith("SfLag" + t)), None)
            idx = next((i for i, r in enumerate(cov["series_lag"])
                        if r["series"] == inv_series.get(tok)), None)
            if idx is None or not path.startswith(f"coverage.series_lag.{idx}."):
                findings.append(f"G10 series-lag macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfCv"):
            mm = re.match(r"^SfCv(Rd|Res|Pat|Art|Ht)(Twenty|TwentyOne|TwentyTwo|TwentyThree|TwentyFour)$", nm)
            var = {"Rd": "rd_gdp", "Res": "researchers_pm", "Pat": "patents_res",
                   "Art": "journal_articles", "Ht": "high_tech_exports"}.get(mm.group(1)) if mm else None
            if mm is None or not path.startswith(f"coverage.coverage_by_year.{var}.{yr_tok[mm.group(2)]}"):
                findings.append(f"G10 coverage-by-year macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfOw"):
            mm = re.match(r"^SfOw(Rd|Res|Art)", nm)
            var = ow_tok.get(mm.group(1)) if mm else None
            if mm is None or not path.startswith(f"coverage.owid_crosscheck.{ow_index[var]}."):
                findings.append(f"G10 OWID macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfJoint"):
            mm = re.match(r"^SfJoint(Ht|Mv|GrTen)", nm)
            if mm is None or not path.startswith(f"joint_innovation.models.{jointly[mm.group(1)]}."):
                findings.append(f"G10 joint macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfCorr"):
            tok = next((t for t in corr_tok if nm.startswith("SfCorr" + t)), None)
            if tok is None or not path.startswith(f"correlations_2022.pairs.{corr_pairs[corr_tok[tok]]}."):
                findings.append(f"G10 correlation macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfWC"):
            mm = re.match(r"^SfWC(Rd|Res|Pat|Art|Ht)(Gdp|Pop|N)$", nm)
            var = {"Rd": "rd_gdp", "Res": "researchers_pm", "Pat": "patents_res",
                   "Art": "journal_articles", "Ht": "high_tech_exports"}.get(mm.group(1)) if mm else None
            if mm is None or not path.startswith(f"coverage.weighted_coverage_2022.{var}."):
                findings.append(f"G10 weighted-coverage macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfW") and not nm.startswith("SfWorld"):
            tok = next((t for t in world_tok_inv if nm.startswith("SfW" + t)), None)
            if tok is None:
                findings.append(f"G10 world-level macro has unknown token: {nm}")
                continue
            if not path.startswith(f"coverage.world_2022.{world_tok_inv[tok]}"):
                findings.append(f"G10 world-level macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfD"):
            tok = next((t for t in desc_tok_inv if nm.startswith("SfD" + t)), None)
            if tok is None or not path.startswith(f"descriptives.cross_section_2022.{desc_tok_inv[tok]}."):
                findings.append(f"G10 descriptive macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfInc"):
            mm = re.match(r"^SfInc(High|Umc|Lmc|Low)", nm)
            idx = inc_index.get(inv_inc_tok.get(mm.group(1))) if mm else None
            if idx is None or not path.startswith(f"coverage.by_income_2022.{idx}."):
                findings.append(f"G10 income macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfBs"):
            if not path.startswith("coverage.blind_spot_summary."):
                findings.append(f"G10 blind-spot macro routes wrongly: {nm} -> {path}")
            continue
        if nm.startswith("SfRank"):
            if not path.startswith("coverage.rankings."):
                findings.append(f"G10 ranking macro routes wrongly: {nm} -> {path}")
            continue
    info["routed_macros"] = hit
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


DESC_TOK_LOCAL = {
    "rd_gdp": "RdGdp", "researchers_pm": "ResPm", "technicians_pm": "TechPm",
    "patents_res": "PatRes", "patents_nonres": "PatNres", "journal_articles": "JArt",
    "high_tech_exports": "HiTech", "ip_receipts_gdp": "IpRecGdp",
    "ip_payments_gdp": "IpPayGdp", "rd_usd": "RdUsd", "researchers_n": "ResN",
    "patents_pm": "PatPm", "patents_total_pm": "PatTotPm", "articles_pm": "ArtPm",
    "med_high_tech_va": "MhTech", "manuf_va": "Manuf", "industry_va": "Industry",
    "tertiary_enroll": "Tert", "internet_users": "Net", "investment": "Invest",
    "edu_expense": "EduExp", "trade_openness": "Trade", "gdp_pc": "Gdppc",
    "gdp_growth": "Growth", "growth10": "GrTen", "growth20": "GrTwenty",
    "log_gdp_pc": "LogGdp", "log_pop": "LogPop",
}


def _s33_index_entry():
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
SUMMARY_DOCS = ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md")


def _norm_dash(s: str) -> str:
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")


def _num_rx(s: str) -> str:
    s = str(s).lstrip("+")
    if s.startswith("<"):
        return re.escape(s)
    neg = s.startswith("-")
    body = s[1:] if neg else s
    rx = re.escape(body)
    return ("[-−]" + rx) if neg else ("[+]?" + rx)


_NUM_AFTER = r"(?!\d)(?!\.\d)"


def _seq_rx(parts, gap: int = 60) -> str:
    rx = r"(?<![\d.])" + _num_rx(parts[0]) + _NUM_AFTER
    for p in parts[1:]:
        rx += r".{0,%d}?" % gap + r"(?<![\d.])" + _num_rx(p) + _NUM_AFTER
    return rx


def doc_bound_records(res: dict) -> list[tuple[str, tuple[str, ...], list[str], int]]:
    """Results-derived numeric records (ordered number sequences) bound in the summary docs."""
    cov = res["coverage"]
    bs = cov["blind_spot_summary"]
    cc = bs["core_complete_by_income"]
    conc = cov["concentration"]
    XS = {(m["outcome"], m["predictor"]): m for m in res["cross_section"]["models"]}
    PF = {(m["outcome"], m["predictor"]): m for m in res["panel_fe"]["models"]}
    NL = {(p["outcome"], p["predictor"]): p for p in res["nonlinear"]["pairs"]}
    DEC = res["decomposition"]
    EN, KO, KR, AC, IX = ("README.md", "README.ko.md", "manuscript_kr.md",
                          "AUDIT_CHECKLIST.md", "RESEARCH_INDEX.json")
    f1 = lambda v: f"{float(v):.1f}"
    f2 = lambda v: f"{float(v):.2f}"
    f3 = lambda v: f"{float(v):.3f}"
    p3 = lambda v: "<0.001" if float(v) < 1e-3 else f"{float(v):.3f}"
    recs = []

    def add(rid, docs, parts, gap=60):
        recs.append((rid, tuple(docs), [str(x) for x in parts], gap))

    # coverage
    add("cov_rd", [EN, KO, KR, AC], [bs["rd_current_n"], f1(bs["rd_current_share"] * 100)])
    add("cov_res", [EN, KO, KR, AC], [bs["researchers_current_n"],
                                       f1(bs["researchers_current_share"] * 100)])
    add("cov_ht", [EN, KO, KR, AC], [bs["hightech_current_n"], f1(bs["hightech_current_share"] * 100)])
    add("cov_art", [EN, KO, KR, AC], [bs["articles_lag1_2_n"], bs["articles_never_n"]])
    add("cov_year_rd", [EN, KO, AC], [bs["rd_2024_n"], bs["rd_2023_n"], bs["rd_2022_n"]])
    add("cov_core", [EN, KO, KR, AC], [bs["core_complete_n"], f1(bs["core_complete_share"] * 100)])
    add("cov_core_low", [EN, KO], [cc["Low income"]["n"], cc["Low income"]["n_complete"]])
    add("cov_core_high", [EN, KO], [f1(cc["High income"]["share"] * 100),
                                     cc["High income"]["n_complete"], cc["High income"]["n"]])
    add("cov_weighted", [EN, KO, KR, AC], [f1(bs["rd_2022_weighted_gdp_share"] * 100),
                                            f1(bs["rd_2022_weighted_pop_share"] * 100)])
    # concentration
    add("conc_rd", [EN, KO, KR, AC], [f2(conc["rd_usd"]["total"] / 1e12),
                                       f1(conc["rd_usd"]["top1_share"] * 100),
                                       f1(conc["rd_usd"]["top5_share"] * 100),
                                       f1(conc["rd_usd"]["top10_share"] * 100),
                                       f"{conc['rd_usd']['hhi']:.0f}",
                                       f"{conc['rd_usd']['gini']:.3f}"])
    add("conc_pat", [EN, KO, AC], [f1(conc["patents_total"]["top5_share"] * 100)])
    add("conc_art", [EN, KO], [f1(conc["journal_articles"]["top5_share"] * 100)])
    add("conc_gdp", [EN, KO], [f1(conc["gdp_total"]["top5_share"] * 100)])
    add("conc_res", [EN, KO], [f1(conc["researchers_n"]["top5_share"] * 100)])
    # cross-section
    m = XS[("high_tech_exports", "rd_gdp")]["main"]
    add("xs_ht_rd", [EN, KO, KR, AC, IX], [f3(m["std"]["estimate"]), f3(m["std"]["ci_low"]),
                                            f3(m["std"]["ci_high"]), p3(m["std"]["p"]), m["n"]])
    m = XS[("high_tech_exports", "rd_gdp")]["bivariate"]
    add("xs_ht_rd_biv", [EN, KO], [f3(m["std"]["estimate"]), p3(m["std"]["p"])])
    m = XS[("high_tech_exports", "patents_pm")]["main"]
    add("xs_ht_pat", [EN, KO], [f3(m["std"]["estimate"]), p3(m["std"]["p"]), m["n"]])
    m = XS[("high_tech_exports", "articles_pm")]["main"]
    add("xs_ht_art", [EN, KO], [f3(m["std"]["estimate"]), p3(m["std"]["p"])])
    m = XS[("growth10", "rd_gdp")]
    add("xs_growth_rd", [EN, KO], [f3(m["bivariate"]["std"]["estimate"]),
                                    f3(m["bivariate"]["std"]["p"]),
                                    f3(m["main"]["std"]["estimate"]), f3(m["main"]["std"]["p"])])
    # panel
    m = PF[("high_tech_exports", "rd_gdp")]["main"]
    add("pf_ht_rd", [EN, KO, KR, AC, IX], [f3(m["estimate"]), f3(m["ci_low"]), f3(m["ci_high"]),
                                            p3(m["p"]), f2(m["per_sd_x"])])
    m = PF[("gdp_growth", "rd_gdp")]["main"]
    add("pf_grow_rd", [EN, KO], [f3(m["estimate"]), p3(m["p"])])
    m = PF[("gdp_growth", "patents_pm")]
    add("pf_grow_pat", [EN, KO], [f3(m["main"]["estimate"]), p3(m["main"]["p"]),
                                   f2(m["main"]["per_sd_x"])])
    # nonlinear
    q = NL[("manuf_va", "rd_gdp")]
    add("nl_mv_rd", [EN, KO, KR, AC], [f2(q["quadratic"]["turning_point"]["estimate"]),
                                        f2(q["quadratic"]["turning_point"]["ci_low"]),
                                        f2(q["quadratic"]["turning_point"]["ci_high"]),
                                        p3(q["quadratic"]["turning_point"]["p"]),
                                        f2(q["hinge"]["knot"]), f3(q["hinge"]["slope_below"]["estimate"]),
                                        f3(q["hinge"]["slope_change"]["estimate"]),
                                        p3(q["hinge"]["slope_change"]["p"]),
                                        f3(q["hinge"]["slope_above"]["estimate"]),
                                        p3(q["hinge"]["slope_above"]["p"])])
    q = NL[("med_high_tech_va", "rd_gdp")]
    add("nl_mh_rd", [EN, KO], [f2(q["quadratic"]["turning_point"]["estimate"]),
                                 f3(q["quadratic"]["b_quad"]["estimate"]),
                                 f3(q["quadratic"]["b_quad"]["p"]),
                                 f3(q["hinge"]["slope_change"]["estimate"]),
                                 p3(q["hinge"]["slope_change"]["p"])])
    # decomposition
    d = DEC["leader_laggard"]["high_tech_exports"]["oaxaca"]
    add("dec_lead_ht", [EN, KO, KR, AC, IX], [f2(d["gap"]), f2(d["mean_high"]), f2(d["mean_low"]),
                                               f2(d["explained"]["estimate"]),
                                               f2(d["explained"]["ci_low"]),
                                               f2(d["explained"]["ci_high"]),
                                               p3(d["explained"]["p"]), f1(d["share_explained"] * 100),
                                               f2(d["unexplained"]["estimate"])], gap=70)
    d = DEC["leader_laggard"]["manuf_va"]["oaxaca"]
    add("dec_lead_mv", [EN, KO], [f2(d["gap"]), f2(d["explained"]["estimate"]),
                                   f1(d["share_explained"] * 100), p3(d["explained"]["p"])])
    d = DEC["leader_laggard"]["growth10"]["oaxaca"]
    add("dec_lead_gr", [EN, KO], [f2(d["gap"]), f2(d["explained"]["estimate"]),
                                   f1(d["share_explained"] * 100), p3(d["explained"]["p"])])
    d = DEC["income_gap"]["high_tech_exports"]["oaxaca"]
    add("dec_inc_ht", [EN, KO], [f2(d["gap"]), f2(d["mean_high"]), f2(d["mean_low"]),
                                  f2(d["explained"]["estimate"]), f1(d["share_explained"] * 100),
                                  f2(d["unexplained"]["estimate"])])
    # raw / bounds / zeros / owid
    add("raw_files", [EN, KO, AC, IX], [res["meta"]["raw_files"],
                                         f1(res["meta"]["raw_bytes"] / 1e6)])
    add("bounds_zeros", [EN, KO, AC], [sum(cov["bounds_removed"].values()),
                                        cov["bounds_removed"].get("rd_gdp", 0),
                                        cov["zero_value_cells"]["n"]])
    ow = {r["series"]: r for r in cov["owid_crosscheck"]}
    add("owid_rd", [EN, KO, AC], [ow["rd_gdp"]["n_overlap"],
                                   ow["rd_gdp"]["n_overlap_wdi_bounded_present"],
                                   ow["rd_gdp"]["n_within_tol"], ow["rd_gdp"]["n_rel_gt_1pct"]])
    add("owid_art", [EN, KO], [ow["journal_articles"]["n_within_tol"]])
    return recs


def check_doc_records(docs: dict[str, str], res: dict, index_text: str | None = None):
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


def check_doc_decimal_pools(docs: dict[str, str], res: dict, index_text: str | None = None):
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
            findings.append(f"G11 RESEARCH_INDEX.json S33: decimal token(s) outside the results pool: {bad[:15]}")
    return findings


def check_macro_count_claims(docs: dict[str, str], index_text: str | None, n_macros: int):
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
DIRECTION_EXCLUDE_SUFFIX = re.compile(r"(?:Lo|Hi|Change|Above|Turn|Knot|P|N)$")
KR_DIRECTION_RX = re.compile(r"(양의|음의)\s*(?:[가-힣]+\s*)?연관")
KR_DECIMAL_RX = re.compile(r"(?<![\d.])[+-]?\d+\.\d+(?!\s*%)")


EN_DIRECTION_LITERAL_RX = re.compile(r"(?<![\d.])[+-]?\d+(?:\.\d+)?")


def _kr_literal_direction_findings(text: str, label: str):
    """Korean direction words bound to the sign of the first signed number within 60 chars."""
    findings: list[str] = []
    n = 0
    for sent in re.split(r"(?<=[.!?])\s+", norm_ws(text)):
        for m in KR_DIRECTION_RX.finditer(sent):
            n += 1
            window = sent[m.end(): m.end() + 60]
            mt = KR_DECIMAL_RX.search(window)
            if mt is None:
                findings.append(f"G11 {label} Korean direction word {m.group(1)!r} has no number within "
                                f"60 chars: {sent[max(0, m.start() - 30):m.end() + 40]}")
                continue
            tok = mt.group(0)
            want_pos = m.group(1) == "양의"
            if (float(tok) > 0) != want_pos:
                findings.append(f"G11 {label} Korean direction word {m.group(1)!r} contradicts {tok} in: "
                                f"{sent[max(0, m.start() - 30):m.end() + 50]}")
    return findings, n


def _en_literal_direction_findings(text: str, label: str):
    """English direction words in a plain-text summary bound to the first signed number (70 chars)."""
    findings: list[str] = []
    n = 0
    for sent in re.split(r"(?<=[.!?])\s+", norm_ws(text)):
        for m in EN_DIRECTION_RX.finditer(sent):
            n += 1
            word = m.group(1) or m.group(2)
            want_pos = word.lower().startswith("pos")
            mt = EN_DIRECTION_LITERAL_RX.search(sent[m.end(): m.end() + 70])
            if mt is None:
                findings.append(f"G11 {label} direction word {word!r} has no number within 70 chars: "
                                f"{sent[max(0, m.start() - 30):m.end() + 40]}")
                continue
            tok = mt.group(0)
            if (float(tok) > 0) != want_pos:
                findings.append(f"G11 {label} direction word {word!r} contradicts {tok} in: "
                                f"{sent[max(0, m.start() - 30):m.end() + 50]}")
    return findings, n


def check_direction_words(main_tex: str, kr_text: str, claims: dict,
                          docs: dict[str, str] | None = None):
    """Direction-word sign binding: main.tex prose (macros), manuscript_kr.md, README.md and
    README.ko.md (plain-text signed numbers next to the direction word)."""
    findings: list[str] = []
    info = {"en_clauses": 0, "kr_clauses": 0, "en_doc_clauses": 0, "kr_doc_clauses": 0}
    body = main_tex.split("\\begin{document}", 1)[1] if "\\begin{document}" in main_tex else main_tex
    body = "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in body.splitlines())
    body = re.sub(r"\\begin\{(table\*?|sidewaystable|figure\*?|tabular\*?)\}.*?\\end\{\1\}",
                  " ", body, flags=re.S)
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
                if c is None:
                    findings.append(f"G11 direction clause cites unknown macro {full} in: {clause[:110]}")
                    continue
                if not re.match(r"^[+-]", str(c["value"])):
                    continue
                if DIRECTION_EXCLUDE_SUFFIX.search(name):
                    continue
                val = float(str(c["value"]).replace("+", ""))
                if (val > 0) != want_pos:
                    findings.append(f"G11 direction word {word!r} contradicts {full}={c['value']} "
                                    f"in: {clause[:110]}")
    kr_f, kr_n = _kr_literal_direction_findings(kr_text, "manuscript_kr.md")
    findings.extend(kr_f)
    info["kr_clauses"] += kr_n
    for name, text in (docs or {}).items():
        if name == "README.ko.md":
            f, n = _kr_literal_direction_findings(text, name)
            findings.extend(f)
            info["kr_doc_clauses"] += n
        elif name == "README.md":
            f, n = _en_literal_direction_findings(text, name)
            findings.extend(f)
            info["en_doc_clauses"] += n
    return findings, info


def doc_pin_findings(docs: dict[str, str]):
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
            rx = re.compile(r"(?<![\d.])" + re.escape(tok) + _NUM_AFTER)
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
    entry = _s33_index_entry()
    index_text = json.dumps(entry, ensure_ascii=False) if entry is not None else None
    if index_text is None:
        findings.append("G11 RESEARCH_INDEX.json has no entry for the S33 record binding")
    findings.extend(check_doc_decimal_pools(docs, res, index_text))
    rec_findings, rec_info = check_doc_records(docs, res, index_text)
    findings.extend(rec_findings)
    findings.extend(check_macro_count_claims(docs, index_text, len(claims)))
    main_tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    dir_findings, dir_info = check_direction_words(main_tex, docs.get("manuscript_kr.md", ""),
                                                   claims, docs=docs)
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
