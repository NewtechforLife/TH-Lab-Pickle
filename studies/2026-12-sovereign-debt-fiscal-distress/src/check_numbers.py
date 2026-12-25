#!/usr/bin/env python3
"""Number, claim, provenance and language audit gate for Study 30 (S30).

Checks (all must pass; exit 1 on any finding):
  G1  manifest: every raw file exists with the recorded size and SHA-256; no timestamp fields
  G2  macro binding: every macro in paper/macros.tex is claimed in results/macro_claims.json,
      re-resolves to results/analysis_results.json (formatted with its decimals/scale/plus)
      and its value equals the claim; every macro defined is used and every macro used is defined
  G3  tables: every table file exists and is referenced; required caption/qualifier phrases present;
      numbers outside macros are only calendar years / small thresholds
  G4  prose numbers: every decimal in main.tex prose is in the formatted results pool
  G5  Korean summary: every decimal is in the results pool and key record strings are bound;
      causal lint (EN + KR, prefix-scoped negation exception, L-222)
  G6  raw -> processed re-derivation (independent of build_data.py), with quality-rule check
  G7  PDF: page count constant, 10 pt dominance, no long line below 7.5 pt, no unresolved refs,
      every claimed macro value present in the PDF text
  G8  ZIP: testzip() None and byte identity with the folder
  G9  static gates: coverage partition (L-219), extreme-flag exclusivity, availability vs adjusted N
      distinction, no absolute paths, no timestamp keys, figure copies byte-identical,
      projection-qualifier lint, figure standardisation definition pin (L-216)

Usage: python3 src/check_numbers.py [--json]
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "paper"
TABLES = PAPER / "tables"
RES_PATH = ROOT / "results" / "analysis_results.json"
CLAIMS_PATH = ROOT / "results" / "macro_claims.json"
MACROS_TEX = PAPER / "macros.tex"
MAIN_TEX = PAPER / "main.tex"
KR_MD = ROOT / "manuscript_kr.md"
PDF = PAPER / "main.pdf"
ZIP_PATH = ROOT / "sovereign_debt_package.zip"
PREFIX = "2026-12-sovereign-debt-fiscal-distress"

PAGE_COUNT = 18
BODY_PT = 10.0
MIN_LINE_PT = 7.5
MAX_TABLE_PAGES = 6

FORBIDDEN_KEYS = {"checked", "checked_at", "timestamp", "generated", "generated_at",
                  "download_date", "retrieved", "retrieved_at", "run_date", "created_at"}


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ helpers
def resolve_path(obj, path: str):
    cur = obj
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def format_claim(raw, decimals: int, scale: float = 1.0, plus: bool = False) -> str:
    val = float(raw) * float(scale)
    return f"{val:+.{decimals}f}" if plus else f"{val:.{decimals}f}"


def parse_macros_tex(text: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}\s*$", text, re.M):
        out[m.group(1)] = m.group(2)
    return out


def numeric_leaves(obj, out: list[float]) -> None:
    if isinstance(obj, dict):
        for v in obj.values():
            numeric_leaves(v, out)
    elif isinstance(obj, list):
        for v in obj:
            numeric_leaves(v, out)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        if math.isfinite(float(obj)):
            out.append(float(obj))


def build_pool(res: dict) -> set[str]:
    leaves: list[float] = []
    numeric_leaves(res, leaves)
    pool: set[str] = set()
    for v in leaves:
        candidates = [v, v * 100.0, v / 100.0, v / 1e6, v / 1e9, abs(v)]
        for c in candidates:
            for nd in range(0, 5):
                s = f"{c:.{nd}f}"
                pool.add(s)
                if s.startswith("-"):
                    pool.add(s[1:])
                    pool.add("-" + s)
    return pool


def usage_names(text: str) -> set[str]:
    return set(re.findall(r"\\([A-Za-z]+)", text))


def strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in text.splitlines())


def strip_floats(text: str) -> str:
    text = re.sub(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", " ", text, flags=re.S)
    text = re.sub(r"\\begin\{sidewaystable\}.*?\\end\{sidewaystable\}", " ", text, flags=re.S)
    text = re.sub(r"\\begin\{figure\*?\}.*?\\end\{figure\*?\}", " ", text, flags=re.S)
    return text


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", text)
    return [p.strip() for p in parts if p.strip()]


def split_clauses(sentence: str) -> list[str]:
    return [c for c in re.split(r";|—|\bbut\b|\bwhereas\b|\bhowever\b|\bwhile\b", sentence, flags=re.I) if c.strip()]


# ------------------------------------------------------------------ G1 manifest
def check_manifest() -> tuple[list[str], dict]:
    findings: list[str] = []
    man = load_json(ROOT / "data" / "manifest.json")
    bad_keys = []

    def scan(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k.lower() in FORBIDDEN_KEYS:
                    bad_keys.append(f"{path}.{k}")
                scan(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                scan(v, f"{path}.{i}")

    scan(man)
    if bad_keys:
        findings.append(f"G1 timestamp-like keys in manifest: {bad_keys[:5]}")
    total = 0
    for s in man["sources"]:
        p = ROOT / s["file"]
        if not p.exists():
            findings.append(f"G1 missing raw file {s['file']}")
            continue
        data = p.read_bytes()
        total += len(data)
        if len(data) != s["bytes"]:
            findings.append(f"G1 byte size mismatch {s['file']}")
        if hashlib.sha256(data).hexdigest() != s["sha256"]:
            findings.append(f"G1 sha256 mismatch {s['file']}")
    if total != sum(s["bytes"] for s in man["sources"]):
        findings.append("G1 total bytes mismatch")
    return findings, {"n_sources": len(man["sources"]), "total_bytes": total,
                      "probed_failures": len(man.get("probed_failures", []))}


# ------------------------------------------------------------------ G2 macro binding
def check_macro_binding(res: dict) -> tuple[list[str], dict]:
    findings: list[str] = []
    claims = load_json(CLAIMS_PATH)
    macros = parse_macros_tex(MACROS_TEX.read_text(encoding="utf-8"))
    claim_names = [c["macro"] for c in claims["claims"]]
    if len(claim_names) != len(set(claim_names)):
        findings.append("G2 duplicate macro names in claims")
    if set(claim_names) != set(macros):
        only_c = sorted(set(claim_names) - set(macros))[:5]
        only_m = sorted(set(macros) - set(claim_names))[:5]
        findings.append(f"G2 claims/macros mismatch: claims-only {only_c}, macros-only {only_m}")
    for c in claims["claims"]:
        name = c["macro"]
        if name not in macros:
            continue
        if isinstance(c["path"], str) and c["path"].startswith("literal:"):
            expected = c["path"].split(":", 1)[1]
        else:
            try:
                raw = resolve_path(res, c["path"])
            except Exception as exc:  # noqa: BLE001
                findings.append(f"G2 unresolvable path {c['path']} for {name}: {exc}")
                continue
            expected = format_claim(raw, c["decimals"], c.get("scale", 1.0), c.get("plus", False))
        if expected != c["value"]:
            findings.append(f"G2 claim value stale {name}: claim {c['value']} vs recomputed {expected}")
        if macros.get(name) != c["value"]:
            findings.append(f"G2 macro definition differs from claim {name}")
    # usage
    text = MAIN_TEX.read_text(encoding="utf-8")
    for f in sorted(TABLES.glob("*.tex")):
        text += "\n" + f.read_text(encoding="utf-8")
    used = {n for n in usage_names(text) if n.startswith("Sd") or n.startswith("Tb")}
    defined = set(macros)
    undefined = sorted(used - defined)
    unused = sorted(defined - used)
    if undefined:
        findings.append(f"G2 undefined macros used: {undefined[:10]}")
    if unused:
        findings.append(f"G2 defined macros never used: {unused[:10]}")
    return findings, {"n_macros": len(macros), "n_claims": len(claim_names),
                      "n_used": len(used)}


# ------------------------------------------------------------------ G3 tables
TABLE_PHRASES = {
    "tab_availability.tex": ["Outcome available", "Bivariate", "Adjusted model"],
    "tab_coverage.tex": ["mutually exclusive and exhaustive", "Lag", "Never"],
    "tab_income_coverage.tex": ["Headline four", "Group pop.", "World pop."],
    "tab_descriptives.tex": ["No imputation", "quality rule Q3"],
    "tab_cross_section.tex": ["HC1", "observational associations, not causal effects", "Adjusted"],
    "tab_panel_fe.tex": ["country-clustered CR1", "country and year fixed effects"],
    "tab_nonlinear.tex": ["delta-method CI", "no causal threshold claim"],
    "tab_rules.tex": ["without training", "False-alarm rate"],
    "tab_logistic.tex": ["out-of-sample", "predictive, not causal"],
    "tab_stress.tex": ["Observational accounting scenarios", "not a causal or forecast exercise"],
}


def check_tables() -> tuple[list[str], dict]:
    findings: list[str] = []
    main = MAIN_TEX.read_text(encoding="utf-8")
    referenced = set(re.findall(r"\\input\{tables/([A-Za-z0-9_]+\.tex)\}", main))
    present = {p.name for p in TABLES.glob("*.tex")}
    if referenced != present:
        findings.append(f"G3 table inputs mismatch: missing {sorted(referenced - present)}, "
                        f"unreferenced {sorted(present - referenced)}")
    for name in sorted(present):
        txt = (TABLES / name).read_text(encoding="utf-8")
        for ph in TABLE_PHRASES.get(name, []):
            if ph not in txt:
                findings.append(f"G3 {name}: required phrase missing: {ph!r}")
        # numbers outside macro invocations must be calendar years or small thresholds
        stripped = re.sub(r"\\[A-Za-z]+\{\}", " ", txt)
        stripped = re.sub(r"\\[A-Za-z]+", " ", stripped)
        stripped = re.sub(r"\$[^$]*\$", lambda m: re.sub(r"\d+", " ", m.group(0)), stripped)
        for tok in re.findall(r"\d+\.\d+", stripped):
            findings.append(f"G3 {name}: literal decimal outside macro: {tok}")
        for tok in re.findall(r"(?<![\w.])\d{4,}(?![\w.])", stripped):
            v = int(tok)
            if not (1900 <= v <= 2026 or v in (1000, 2000)):
                findings.append(f"G3 {name}: large literal outside macro: {tok}")
    return findings, {"n_tables": len(present), "n_referenced": len(referenced)}


# ------------------------------------------------------------------ G4 prose numbers
# Prose literals (decimals typed in the narrative rather than through a macro) must sit inside
# a pinned context phrase with a fixed value (m12 / C7). A bare results-pool membership check
# cannot see a same-pool substitution such as "IMF SDMX 2.1" -> "2.3".
PROSE_LITERAL_PINS = [
    (re.compile(r"IMF SDMX\s+(\d+\.\d+)\s+dataflow"), "2.1"),
    (re.compile(r"education\s+spending\s+(\d+\.\d+)\s*\\?%"), "60.4"),
]


def check_prose_literals(body: str) -> list[str]:
    findings: list[str] = []
    spans: list[tuple[int, int]] = []
    for rx, expected in PROSE_LITERAL_PINS:
        ms = list(rx.finditer(body))
        if not ms:
            findings.append(f"G4 prose literal pin missing: expected {expected!r} for {rx.pattern!r}")
        for m in ms:
            spans.append(m.span(1))
            if m.group(1) != expected:
                findings.append(f"G4 prose literal pin changed: {m.group(1)} != {expected}")
    for m in re.finditer(r"\d+\.\d+", body):
        if not any(a <= m.start() and m.end() <= b for a, b in spans):
            findings.append(f"G4 prose decimal without context pin: {m.group(0)}")
    return findings


def check_prose(res: dict) -> tuple[list[str], dict]:
    findings: list[str] = []
    pool = build_pool(res)
    raw = MAIN_TEX.read_text(encoding="utf-8")
    body = raw.split("\\begin{document}", 1)[1]
    body = strip_comments(body)
    body = strip_floats(body)
    body = re.sub(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", body)
    body = re.sub(r"\\(?:ref|label|includegraphics|input|bibliography|bibliographystyle)\*?(?:\[[^\]]*\])?\{[^}]*\}", " ", body)
    body = re.sub(r"\\[A-Za-z]+", " ", body)   # strip control words incl. macros (values audited by G2/G7)
    tokens = re.findall(r"\d+\.\d+", body)
    bad = [t for t in sorted(set(tokens)) if t not in pool]
    if bad:
        findings.append(f"G4 prose decimals not in results pool: {bad[:15]}")
    findings += check_prose_literals(body)
    return findings, {"n_decimal_tokens": len(tokens), "n_distinct": len(set(tokens)),
                      "n_bad": len(bad), "n_literal_pins": len(PROSE_LITERAL_PINS)}


# ------------------------------------------------------------------ G5 causal lint + Korean
CAUSAL_EN = re.compile(
    r"\b(raise|raises|raised|increase|increases|increased|reduce|reduces|reduced|lower|lowers|"
    r"lowered|drive|drives|boost|boosts|cause|causes|caused|leads? to|led to|curb|curbs|"
    r"bring down|brings down|improve|improves|worsen|worsens|shrink|shrinks|cut|cuts|"
    r"expand|expands|erode|erodes|dampen|dampens|push up|pushes up|push down|pushes down|"
    r"weaken|weakens|strengthen|strengthens|depress|depresses|stimulate|stimulates|"
    r"suppress|suppresses|suppressed|undermine|undermines|undermined|curtail|curtails|curtailed|"
    r"stifle|stifles|stifled|hamper|hampers|hampered|impede|impedes|impeded|obstruct|obstructs|obstructed|"
    r"diminish|diminishes|diminished|squeeze|squeezes|squeezed|hurt|hurts|harm|harms|"
    r"drag down|drags down|dragged down|hold down|holds down|held down|"
    r"pull down|pulls down|pulled down|crowd out|crowds out|crowded out|slash|slashes|slashed|"
    r"cut back|cuts back|shave|shaves|shaved)\b"
    r"(?:\s+(?!and\b|or\b|of\b|in\b|on\b|to\b|for\b|by\b|with\b|from\b|that\b|which\b|is\b|are\b|was\b|were\b|be\b|been\b)[A-Za-z\-]+){0,4}\s+"
    r"(spending|debt|balance|revenue|expenditure|growth|inflation|distress|deficit|education|health|"
    r"savings?|outcomes?|ratio|burden|tax|investment|output|unemployment|poverty|inequality)\b",
    re.I)
NEG_EN = re.compile(r"\b(not|no|never|cannot|can not|without|nor|none|neither|unlikely|fails? to)\b", re.I)
CAUSAL_KR = re.compile(
    r"(높인다|높였다|높인|낮춘다|낮췄다|낮춘|줄인다|줄였다|줄인|늘린다|늘렸다|늘린|유발한다|유발했다|"
    r"초래한다|초래했다|악화시킨다|악화시켰다|개선한다|개선했다|증가시킨다|증가시켰다|감소시킨다|감소시켰다|"
    r"확대한다|확대했다|축소한다|축소했다|밀어낸다|밀어냈다|끌어올린다|끌어올렸다)")
NEG_KR = re.compile(r"(않|없|아님|아니다|못|안 )")
OUTCOME_KR = re.compile(r"(지출|부채|재정|수입|성장|물가|위기|적자|교육|보건|의료|세수|투자)")


def causal_lint_en(text: str) -> list[tuple[str, str]]:
    hits = []
    for sent in split_sentences(text):
        for clause in split_clauses(sent):
            for m in CAUSAL_EN.finditer(clause):
                prefix = clause[:m.end()]
                if NEG_EN.search(prefix):
                    continue
                hits.append((m.group(0), clause.strip()[:160]))
    return hits


def causal_lint_kr(text: str) -> list[tuple[str, str]]:
    """Korean causal-verb lint. Korean places the object before the verb, so the outcome
    noun is searched within +-25 characters of the verb. Korean also places the
    qualifier after the verb (L-222), so the negation exception uses clause scope."""
    hits = []
    for sent in re.split(r"[.!?]\s|\n", text):
        for clause in re.split(r"[;]|그러나|하지만|반면|다만", sent):
            for m in CAUSAL_KR.finditer(clause):
                lo = max(0, m.start() - 25)
                hi = min(len(clause), m.end() + 25)
                if OUTCOME_KR.search(clause[lo:hi]) is None:
                    continue
                if NEG_KR.search(clause):
                    continue
                hits.append((m.group(0), clause.strip()[:160]))
    return hits


def binding_phrases(res: dict) -> list[str]:
    """Record-level strings that manuscript_kr.md must contain verbatim (computed independently)."""
    XS = {(r["outcome"], r["predictor"]): r for r in res["cross_section"]["results"]}
    FE = {(r["outcome"], r["predictor"]): r for r in res["panel_fe"]["results"]}
    EW = res["early_warning"]["logistic"]

    def ci3(d):
        a = d.get("adjusted", d)
        return f"{a['estimate']:.3f} [{a['ci_low']:.3f}, {a['ci_high']:.3f}]"

    def std3(d):
        a = d["adjusted"]
        return (f"{a['standardized_per_sd_x']:.3f} "
                f"[{a['standardized_ci_low']:.3f}, {a['standardized_ci_high']:.3f}]")

    out = [
        std3(XS[("gov_health_gdp", "interest_rev_pct")]),
        std3(XS[("edu_gdp", "interest_rev_pct")]),
        std3(XS[("social_spend_gdp", "interest_rev_pct")]),
        std3(XS[("gov_health_gdp", "gov_debt_gdp")]),
        ci3(XS[("edu_gdp", "gov_debt_gdp")]["adjusted_excl_extreme"]),
        ci3(FE[("social_spend_gdp", "interest_rev_pct")]["main"]),
        ci3(FE[("edu_gdp", "gov_debt_gdp")]["lagged_1y"]),
        ci3(FE[("social_spend_gdp", "gov_debt_gdp")]["lagged_1y"]),
        f"{EW['debt_surge']['core']['primary_split']['auroc']:.3f} "
        f"[{EW['debt_surge']['core']['primary_split']['auroc_ci_low']:.3f}, "
        f"{EW['debt_surge']['core']['primary_split']['auroc_ci_high']:.3f}]",
        f"{EW['fiscal_deterioration']['core']['primary_split']['auroc']:.3f} "
        f"[{EW['fiscal_deterioration']['core']['primary_split']['auroc_ci_low']:.3f}, "
        f"{EW['fiscal_deterioration']['core']['primary_split']['auroc_ci_high']:.3f}]",
        f"{EW['external_service_stress']['extended']['primary_split']['auroc']:.3f} "
        f"[{EW['external_service_stress']['extended']['primary_split']['auroc_ci_low']:.3f}, "
        f"{EW['external_service_stress']['extended']['primary_split']['auroc_ci_high']:.3f}]",
    ]
    return out


def check_korean(res: dict) -> tuple[list[str], dict]:
    findings: list[str] = []
    pool = build_pool(res)
    text = KR_MD.read_text(encoding="utf-8")
    tokens = re.findall(r"\d+\.\d+", text)
    bad = [t for t in sorted(set(tokens)) if t not in pool]
    if bad:
        findings.append(f"G5 Korean decimals not in results pool: {bad[:15]}")
    phrases = binding_phrases(res)
    missing = [p for p in phrases if p not in text]
    if missing:
        findings.append(f"G5 Korean record binding missing: {missing[:6]}")
    kr_hits = causal_lint_kr(text)
    if kr_hits:
        findings.append(f"G5 Korean causal lint hits: {kr_hits[:5]}")
    en_text = strip_floats(strip_comments(MAIN_TEX.read_text(encoding="utf-8").split("\\begin{document}", 1)[1]))
    en_text = re.sub(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", en_text)
    en_text = re.sub(r"\\[A-Za-z]+", " ", en_text)
    en_hits = causal_lint_en(en_text)
    if en_hits:
        findings.append(f"G5 English causal lint hits: {en_hits[:5]}")
    return findings, {"n_korean_decimals": len(tokens), "n_phrases": len(phrases),
                      "n_en_hits": len(en_hits), "n_kr_hits": len(kr_hits)}


# ------------------------------------------------------------------ G6 raw -> processed re-derivation
RW_VARS = [
    ("DT.DOD.DECT.GN.ZS", "wb", "ext_debt_gni"),
    ("DT.TDS.DECT.EX.ZS", "wb", "debt_service_exports"),
    ("GC.XPN.INTP.RV.ZS", "wb", "interest_rev_pct"),
    ("SH.XPD.GHED.GD.ZS", "wb", "gov_health_gdp"),
    ("SE.XPD.TOTL.GD.ZS", "wb", "edu_gdp"),
    ("DT.DOD.DSTC.ZS", "wb", "short_term_share"),
    ("NY.GDP.PCAP.CD", "wb", "gdp_pc_usd"),
    ("SP.POP.TOTL", "wb", "population"),
    ("GGXWDG_NGDP", "imf", "gov_debt_gdp"),
    ("ie", "imf", "interest_gdp"),
    ("rev", "imf", "gov_rev_gdp"),
]
HEADLINE4 = ["ext_debt_gni", "gov_debt_gdp", "interest_gdp", "gov_health_gdp"]


def _read_raw_series(root: Path, code: str, source: str, econ: set) -> dict:
    out: dict = {}
    if source == "wb":
        payload = json.loads((root / "data" / "raw" / "wb" / f"{code}.json").read_text(encoding="utf-8"))
        for r in payload[1] or []:
            iso = r.get("countryiso3code")
            if iso in econ and r.get("value") is not None and 2000 <= int(r["date"]) <= 2023:
                out[(iso, int(r["date"]))] = float(r["value"])
    else:
        payload = json.loads((root / "data" / "raw" / "imf" / f"{code}.json").read_text(encoding="utf-8"))
        for iso, years in payload["values"][code].items():
            if iso not in econ:
                continue
            for y, v in years.items():
                if v is not None and 2000 <= int(y) <= 2023:
                    out[(iso, int(y))] = float(v)
    return out


def rederive_cross_section(root: Path) -> tuple[dict, dict, dict]:
    """Independent re-derivation from data/raw only (documented rules; no import of build_data)."""
    meta = json.loads((root / "data" / "raw" / "wb" / "country_metadata.json").read_text(encoding="utf-8"))[1]
    econ = {r["id"] for r in meta if r["region"]["id"] != "NA" and r["incomeLevel"]["id"] != "NA"}
    series = {var: _read_raw_series(root, code, src, econ) for code, src, var in RW_VARS}
    # quality rule Q3 on tax revenue: not part of RW_VARS but re-checked separately
    xs = {}
    for iso in econ:
        row = {}
        for var, s in series.items():
            best_year, val = None, None
            for y in range(2023, 1999, -1):
                if (iso, y) in s:
                    best_year, val = y, s[(iso, y)]
                    break
            row[var] = val
        xs[iso] = row
    return xs, series, econ


def check_rederive() -> tuple[list[str], dict]:
    findings: list[str] = []
    xs_re, series, econ = rederive_cross_section(ROOT)
    with (ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8") as f:
        xs_proc = {r["iso3"]: r for r in csv.DictReader(f)}
    n_cells = 0
    for iso in sorted(econ):
        r = xs_proc.get(iso)
        if r is None:
            findings.append(f"G6 missing economy in cross_section.csv: {iso}")
            continue
        for var, val in xs_re[iso].items():
            pv = r[var]
            pv = float(pv) if pv not in ("", None) else None
            n_cells += 1
            if (val is None) != (pv is None):
                findings.append(f"G6 presence mismatch {iso} {var}: raw {val} vs processed {pv}")
            elif val is not None and abs(val - pv) > 1e-6 * max(1.0, abs(val)):
                findings.append(f"G6 value mismatch {iso} {var}: raw {val} vs processed {pv}")
        # derived variables
        ed = xs_re[iso]["ext_debt_gni"] and None  # placeholder to keep lints quiet
        # reserves_to_debt_pct / effective_rate_pct need usd/interest columns
    # derived variables from raw where available
    res_series = _read_raw_series(ROOT, "FI.RES.TOTL.CD", "wb", econ)
    ext_series = _read_raw_series(ROOT, "DT.DOD.DECT.CD", "wb", econ)
    int_series = _read_raw_series(ROOT, "ie", "imf", econ)
    debt_series = _read_raw_series(ROOT, "GGXWDG_NGDP", "imf", econ)
    for iso in sorted(econ):
        r = xs_proc[iso]

        def latest_same_year(s1, s2):
            # latest year (<=2023) with BOTH series observed in the same year (documented rule)
            for y in range(2023, 1999, -1):
                if (iso, y) in s1 and (iso, y) in s2:
                    return s1[(iso, y)], s2[(iso, y)]
            return None, None

        rs, ed = latest_same_year(res_series, ext_series)
        exp = (100.0 * rs / ed) if (rs is not None and ed is not None and ed > 0) else None
        pv = r["reserves_to_debt_pct"]
        pv = float(pv) if pv not in ("", None) else None
        n_cells += 1
        if (exp is None) != (pv is None) or (exp is not None and abs(exp - pv) > 1e-6 * max(1.0, abs(exp))):
            findings.append(f"G6 derived reserves_to_debt_pct mismatch {iso}: {exp} vs {pv}")
        it, d = latest_same_year(int_series, debt_series)
        exp = (100.0 * it / d) if (d is not None and it is not None and d > 0) else None
        pv = r["effective_rate_pct"]
        pv = float(pv) if pv not in ("", None) else None
        n_cells += 1
        if (exp is None) != (pv is None) or (exp is not None and abs(exp - pv) > 1e-6 * max(1.0, abs(exp))):
            findings.append(f"G6 derived effective_rate_pct mismatch {iso}: {exp} vs {pv}")
    # coverage lag/status for headline four
    with (ROOT / "data" / "processed" / "coverage.csv").open(encoding="utf-8") as f:
        cov = {r["iso3"]: r for r in csv.DictReader(f)}
    for iso in sorted(econ):
        for h in HEADLINE4:
            s = series[h]
            last = None
            for y in range(2023, 1999, -1):
                if (iso, y) in s:
                    last = y
                    break
            lag = (2023 - last) if last is not None else None
            status = ("never" if lag is None else "current" if lag == 0 else "lag1_2" if lag <= 2 else "stale_gt2")
            if str(last) != (cov[iso][f"{h}_last_year"] or "") and not (last is None and cov[iso][f"{h}_last_year"] == ""):
                findings.append(f"G6 coverage last_year mismatch {iso} {h}")
            if status != cov[iso][f"{h}_status"]:
                findings.append(f"G6 coverage status mismatch {iso} {h}: {status} vs {cov[iso][f'{h}_status']}")
    # panel sample of cells
    with (ROOT / "data" / "processed" / "panel.csv").open(encoding="utf-8") as f:
        panel = list(csv.DictReader(f))
    rng = np.random.default_rng(20261224)
    idx = rng.choice(len(panel), size=min(500, len(panel)), replace=False)
    checked = 0
    for i in idx:
        row = panel[int(i)]
        iso, y = row["iso3"], int(row["year"])
        for var in ("ext_debt_gni", "gov_debt_gdp", "gov_health_gdp", "edu_gdp", "interest_gdp",
                    "interest_rev_pct", "short_term_share"):
            raw = series[var].get((iso, y))
            pv = row[var]
            pv = float(pv) if pv not in ("", None) else None
            checked += 1
            if (raw is None) != (pv is None) or (raw is not None and abs(raw - pv) > 1e-6 * max(1.0, abs(raw))):
                findings.append(f"G6 panel mismatch {iso} {y} {var}: raw {raw} vs processed {pv}")
    # Q3: Somalia tax records > 200 in raw must be missing in processed panel
    tax_raw = _read_raw_series(ROOT, "GC.TAX.TOTL.GD.ZS", "wb", econ)
    som_raw = {y: v for (iso, y), v in tax_raw.items() if iso == "SOM" and v > 200}
    som_proc = [r for r in panel if r["iso3"] == "SOM" and int(r["year"]) in som_raw]
    if len(som_raw) != 7:
        findings.append(f"G6 expected 7 Somali tax records >200% of GDP in raw, found {len(som_raw)}")
    if any(r["tax_gdp"] not in ("", None) for r in som_proc):
        findings.append("G6 Q3 Somalia tax record not set to missing in processed panel")
    return findings, {"n_cross_section_cells": n_cells, "n_panel_cells": checked,
                      "n_somalia_q3": len(som_raw)}


# ------------------------------------------------------------------ G7 PDF
def check_pdf(claims: list[dict]) -> tuple[list[str], dict]:
    import pymupdf
    findings: list[str] = []
    doc = pymupdf.open(PDF)
    n_pages = len(doc)
    if n_pages != PAGE_COUNT:
        findings.append(f"G7 page count {n_pages} != recorded constant {PAGE_COUNT}")
    global_sizes: dict[float, int] = {}
    page_dom = []
    min_long_line = 99.0
    all_text = []
    for p in doc:
        cnt: dict[float, int] = {}
        for b in p.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                ms = 0.0
                t = ""
                for s in ln["spans"]:
                    if s["text"].strip():
                        ms = max(ms, s["size"])
                        t += s["text"]
                if t.strip():
                    cnt[round(ms, 1)] = cnt.get(round(ms, 1), 0) + len(t)
                    global_sizes[round(ms, 1)] = global_sizes.get(round(ms, 1), 0) + len(t)
                    if len(t.strip()) > 15:
                        min_long_line = min(min_long_line, ms)
        all_text.append(p.get_text())
        dom = max(cnt.items(), key=lambda kv: kv[1])[0] if cnt else 0.0
        page_dom.append(dom)
    dom_global = max(global_sizes.items(), key=lambda kv: kv[1])[0]
    if abs(dom_global - BODY_PT) > 0.1:
        findings.append(f"G7 global dominant font size {dom_global} != {BODY_PT}")
    if min_long_line + 0.05 < MIN_LINE_PT:
        findings.append(f"G7 a text line >15 chars is set at {min_long_line} pt (< {MIN_LINE_PT})")
    n_table_pages = sum(1 for d in page_dom if d < BODY_PT - 0.1)
    if n_table_pages > MAX_TABLE_PAGES:
        findings.append(f"G7 {n_table_pages} pages dominated below {BODY_PT} pt (> {MAX_TABLE_PAGES})")
    pdf_text = "\n".join(all_text)
    if "??" in pdf_text:
        findings.append("G7 unresolved reference '??' in PDF text")
    norm = re.sub(r"\s+", "", pdf_text).replace("−", "-").replace("–", "-").replace("—", "-")
    missing = [c["macro"] + "=" + c["value"] for c in claims if c["value"].replace(" ", "") not in norm]
    if missing:
        findings.append(f"G7 {len(missing)} claim values not found in PDF text: {missing[:10]}")
    return findings, {"pages": n_pages, "dominant_pt": dom_global, "min_long_line_pt": min_long_line,
                      "n_below_body_pages": n_table_pages, "n_claim_values": len(claims),
                      "n_claim_values_missing": len(missing)}


# ------------------------------------------------------------------ G8 ZIP
def check_zip() -> tuple[list[str], dict]:
    findings: list[str] = []
    if not ZIP_PATH.exists():
        return ["G8 package zip missing"], {"entries": 0}
    with zipfile.ZipFile(ZIP_PATH) as z:
        if z.testzip() is not None:
            findings.append("G8 zip testzip() returned a bad entry")
        names = z.namelist()
        if names != sorted(names):
            findings.append("G8 zip entries not sorted")
        n_checked = 0
        for n in names:
            rel = n.split("/", 1)[1] if "/" in n else n
            p = ROOT / rel
            if not p.exists():
                findings.append(f"G8 zip entry without folder file: {rel}")
                continue
            if z.read(n) != p.read_bytes():
                findings.append(f"G8 zip entry bytes differ from folder: {rel}")
            n_checked += 1
        for bad in ("__pycache__", ".pytest_cache", ".log", "independent_verification_report.md"):
            if any(bad in n for n in names):
                findings.append(f"G8 forbidden entry in zip: {bad}")
    return findings, {"entries": len(names), "checked": n_checked, "bytes": ZIP_PATH.stat().st_size}


# ------------------------------------------------------------------ G9 static gates
PROJECTION_OK = ("excluded", "raw", "projection", "projected", "forecast", "estimate")


def post_reference_year_hits(text: str) -> list[str]:
    """Sentences naming a year after the 2023 reference year without a qualifier (L-220)."""
    hits = []
    for sent in split_sentences(text):
        if re.search(r"\b(202[4-9]|20[3-9]\d|21\d\d)\b", sent):
            low = sent.lower()
            if not any(w in low for w in PROJECTION_OK):
                hits.append(sent)
    return hits


def check_static(res: dict) -> tuple[list[str], dict]:
    findings: list[str] = []
    inv = load_json(ROOT / "data" / "data_inventory.json")
    # coverage partition (L-219)
    cov = res["data"]["coverage"]
    if not cov.get("status_partition_ok"):
        findings.append("G9 coverage status partition is not exhaustive")
    for h, s in cov["per_indicator"].items():
        total = s["n_current"] + s["n_lag1_2"] + s["n_lag_gt2"] + s["n_never"]
        if total != s["n_economies"]:
            findings.append(f"G9 {h}: status counts sum {total} != {s['n_economies']}")
        if s["n_lag_gt0"] != s["n_lag1_2"] + s["n_lag_gt2"]:
            findings.append(f"G9 {h}: n_lag_gt0 != lag1_2 + lag_gt2")
    # extreme flag exclusivity
    ext = res["data"]["extreme_flag_rule"]["panel_counts"]
    if sum(ext.values()) != res["data"]["n_panel_rows"]:
        findings.append("G9 extreme flag counts do not sum to panel rows")
    # availability vs adjusted N distinction
    xs = res["cross_section"]["results"]
    n_distinct = sum(1 for r in xs if r["n_outcome_available"] > r["n_model"])
    if n_distinct < 15:
        findings.append(f"G9 outcome availability is not distinct from adjusted N in {15 - n_distinct} rows")
    avail_tbl = (TABLES / "tab_availability.tex").read_text(encoding="utf-8")
    if "Outcome available" not in avail_tbl or "Adjusted model" not in avail_tbl:
        findings.append("G9 availability table does not separate outcome availability and adjusted model N")
    # forbidden timestamp keys in all result artefacts
    bad = []

    def scan(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k.lower() in FORBIDDEN_KEYS:
                    bad.append(f"{path}.{k}")
                scan(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                scan(v, f"{path}.{i}")

    for rel in ("results/analysis_results.json", "results/macro_claims.json", "data/data_inventory.json",
                "data/manifest.json", "results/bib_verification.json"):
        p = ROOT / rel
        if p.exists():
            scan(load_json(p), rel)
    if bad:
        findings.append(f"G9 timestamp-like keys: {bad[:5]}")
    # absolute path / private path scan in src and paper
    scan_files = [p for p in (ROOT / "src").glob("*.py") if p.name != "check_numbers.py"]
    scan_files += list(TABLES.glob("*.tex")) + [MAIN_TEX, KR_MD]
    for p in scan_files:
        t = p.read_text(encoding="utf-8", errors="ignore")
        for pat in ("/" + "workspace/", "/" + "home/", "C:" + chr(92) + "Users", "hand" + "offs/", "mem" + "ory/"):
            if pat in t:
                findings.append(f"G9 absolute/private path {pat!r} in {p.name}")
    # figure copies byte-identical and referenced
    figs = sorted(p.name for p in (ROOT / "figures").glob("*.png"))
    if len(figs) != 6:
        findings.append(f"G9 expected 6 figures, found {len(figs)}")
    for f in figs:
        a = ROOT / "figures" / f
        b = PAPER / "figures" / f
        if not b.exists() or a.read_bytes() != b.read_bytes():
            findings.append(f"G9 figure copy differs: {f}")
        if f"figures/{f}" not in MAIN_TEX.read_text(encoding="utf-8"):
            findings.append(f"G9 figure not referenced in main.tex: {f}")
    # projection / post-reference year qualifier lint (prose only)
    body = strip_floats(strip_comments(MAIN_TEX.read_text(encoding="utf-8").split("\\begin{document}", 1)[1]))
    for hit in post_reference_year_hits(body):
        findings.append(f"G9 post-2023 year without raw/excluded/projection qualifier: {hit[:120]}")
    # figure standardisation definition pin (L-216): the helper must use the stored per_sd_x field
    mf = (ROOT / "src" / "make_figures.py").read_text(encoding="utf-8")
    if 'm["per_sd_x"]' not in mf or "estimate * pooled_sd" in mf or "* pooled_sd / y_sd" in mf:
        findings.append("G9 make_figures does not use the stored per_sd_x transformation")
    # bibliography record bound to its input files (m5)
    findings += check_bib_binding()
    return findings, {"n_figures": len(figs), "n_rows_availability_distinct": n_distinct}


def check_bib_binding(root: Path | None = None) -> list[str]:
    """results/bib_verification.json inputs must match the current refs.bib and main.tex (m5)."""
    base = Path(root) if root is not None else ROOT
    findings: list[str] = []
    bibp = base / "results" / "bib_verification.json"
    if not bibp.exists():
        return ["G9 results/bib_verification.json missing"]
    inputs = load_json(bibp).get("inputs", {})
    for key, rel in (("refs_bib_sha256", "paper/refs.bib"), ("main_tex_sha256", "paper/main.tex")):
        p = base / rel
        if p.exists() and inputs.get(key) != hashlib.sha256(p.read_bytes()).hexdigest():
            findings.append(f"G9 bib_verification inputs.{key} != current {rel} sha256 (rerun verify_bib.py)")
    return findings


# ------------------------------------------------------------------ G10 figure regeneration bytes
def check_figure_regeneration(fig_dir: Path | None = None) -> tuple[list[str], dict]:
    """Regenerate the six figures from stored results into a temp folder and compare bytes.

    Catches a figure file swapped or edited while the ZIP is rebuilt (C10).
    """
    import contextlib
    import importlib
    import io
    import shutil
    import tempfile
    findings: list[str] = []
    target = Path(fig_dir) if fig_dir is not None else (ROOT / "figures")
    tmp = Path(tempfile.mkdtemp(prefix="s30_fig_"))
    try:
        mf = importlib.import_module("make_figures")
        orig_fig, orig_paper = mf.FIG, mf.PAPER_FIG
        try:
            mf.FIG = tmp / "figures"
            mf.PAPER_FIG = tmp / "paper_figures"
            mf.FIG.mkdir(parents=True, exist_ok=True)
            mf.PAPER_FIG.mkdir(parents=True, exist_ok=True)
            with contextlib.redirect_stdout(io.StringIO()):
                mf.main()
        finally:
            mf.FIG, mf.PAPER_FIG = orig_fig, orig_paper
        regen = tmp / "figures"
        names = sorted(p.name for p in regen.glob("*.png"))
        keep = sorted(p.name for p in target.glob("*.png")) if target.exists() else []
        if len(names) != 6:
            findings.append(f"G10 make_figures.py produced {len(names)} figures (expected 6)")
        if keep != names:
            findings.append(f"G10 figure set differs: kept {keep} vs regenerated {names}")
        for n in names:
            p = target / n
            if not p.exists() or p.read_bytes() != (regen / n).read_bytes():
                findings.append(f"G10 figure differs from make_figures.py regeneration: {n}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n_bad = sum(1 for f in findings if "differs" in f or "signal" in f)
    return findings, {"n_figures": 6, "n_mismatch": n_bad}


# ------------------------------------------------------------------ G11 README / inventory binding
def _norm_dash(s: str) -> str:
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")


def _trip_pattern(est: float, lo: float, hi: float, nd: int = 3) -> re.Pattern:
    def num(v: float) -> str:
        s = f"{v:.{nd}f}"
        if s.startswith("-"):
            return r"-" + re.escape(s[1:])
        return r"[+]?" + re.escape(s)

    return re.compile(num(est) + r"\s*(?:pp\s*)?\[" + num(lo) + r",\s*" + num(hi) + r"\]")


def doc_binding_triples(res: dict) -> list[tuple[str, tuple[float, float, float], int]]:
    """Records (estimate, CI) that README.md and README.ko.md must print in the stored direction."""
    XS = {(r["outcome"], r["predictor"]): r for r in res["cross_section"]["results"]}
    FE = {(r["outcome"], r["predictor"]): r for r in res["panel_fe"]["results"]}
    EW = res["early_warning"]["logistic"]
    NL = {(p["outcome"], p["predictor"]): p for p in res["nonlinear"]["pairs"]}
    out: list[tuple[str, tuple[float, float, float], int]] = []
    for o, p in [("gov_health_gdp", "interest_rev_pct"), ("edu_gdp", "interest_rev_pct"),
                 ("social_spend_gdp", "interest_rev_pct"), ("gov_health_gdp", "gov_debt_gdp"),
                 ("edu_gdp", "gov_debt_gdp")]:
        a = XS[(o, p)]["adjusted"]
        out.append((f"xs std {o}~{p}",
                    (a["standardized_per_sd_x"], a["standardized_ci_low"], a["standardized_ci_high"]), 3))
    ex = XS[("edu_gdp", "gov_debt_gdp")]["adjusted_excl_extreme"]
    out.append(("xs excl std edu~debt",
                (ex["standardized_per_sd_x"], ex["standardized_ci_low"], ex["standardized_ci_high"]), 3))
    out.append(("xs excl unit edu~debt", (ex["estimate"], ex["ci_low"], ex["ci_high"]), 3))
    a = XS[("gov_health_gdp", "debt_service_exports")]["adjusted"]
    out.append(("xs std health~debt service",
                (a["standardized_per_sd_x"], a["standardized_ci_low"], a["standardized_ci_high"]), 3))
    m = FE[("social_spend_gdp", "interest_rev_pct")]["main"]
    out.append(("fe main soc~intrev", (m["estimate"], m["ci_low"], m["ci_high"]), 3))
    for o in ["edu_gdp", "social_spend_gdp"]:
        m = FE[(o, "gov_debt_gdp")]["lagged_1y"]
        out.append((f"fe lag {o}~debt", (m["estimate"], m["ci_low"], m["ci_high"]), 3))
    for e, fs in [("debt_surge", "core"), ("debt_surge", "extended"),
                  ("fiscal_deterioration", "core"), ("external_service_stress", "extended")]:
        p = EW[e][fs]["primary_split"]
        out.append((f"ew {e} {fs} auroc", (p["auroc"], p["auroc_ci_low"], p["auroc_ci_high"]), 3))
    for o, p in [("gov_health_gdp", "gov_debt_gdp"), ("gov_health_gdp", "debt_service_exports")]:
        h = NL[(o, p)]["hinge"]["slope_above"]
        out.append((f"nl {o}~{p} above", (h["estimate"], h["ci_low"], h["ci_high"]), 4))
    return out


def doc_literal_claims(res: dict, lang: str) -> list[str]:
    """Literal numbers (with their wording) that each README must carry from the stored results."""
    cov = res["data"]["coverage"]
    comp = cov["composites"]["headline4_complete"]
    pi = cov["per_indicator"]
    st = res["stress"]["groups"]
    rule = [r for r in res["early_warning"]["rules"]["external_service_stress"]["test_2013_2020"]
            if r["rule"] == "debt_service_gt_20"][0]
    hd = res["early_warning"]["logistic"]["high_debt_90"]["core"]["primary_split"]["auroc"]
    if lang == "en":
        out = [f"{comp['n_have']} of {comp['n_economies']} economies ({comp['pct_have']:.1f}%)",
               f"{comp['pop_have_share_pct']:.1f}%",
               f"{pi['interest_rev_pct']['n_lag_gt0']} economies lag > 0",
               f"{pi['interest_rev_pct']['n_lag_gt2']} lag > 2",
               f"maximum {pi['debt_service_exports']['max_lag']} years",
               f"maximum {pi['edu_gdp']['max_lag']} years"]
    else:
        out = [f"{comp['n_have']}/{comp['n_economies']}개국({comp['pct_have']:.1f}%",
               f"{comp['pop_have_share_pct']:.1f}%",
               f"지연 >0년 {pi['interest_rev_pct']['n_lag_gt0']}개국",
               f">2년 {pi['interest_rev_pct']['n_lag_gt2']}개국",
               f"최대 {pi['debt_service_exports']['max_lag']}년",
               f"최대 {pi['edu_gdp']['max_lag']}년"]
    s = st["all"]
    out += [f"{s['debt_2023']:.1f}%", f"{s['scenarios']['baseline']['d5']:.1f}%"]
    out += [f"{s['scenarios'][k]['vs_baseline_pp']:+.2f}" for k in
            ("rate_plus_2pp", "growth_minus_1pp", "both", "consolidation_plus_1pp")]
    h = st["high_debt_ge_90"]
    out += [f"{h['scenarios']['baseline']['d5']:.1f}%"]
    out += [f"{h['scenarios'][k]['vs_baseline_pp']:+.2f}" for k in
            ("rate_plus_2pp", "growth_minus_1pp", "both")]
    out += [f"{rule['auroc']:.3f}", f"{rule['sensitivity']:.3f}", f"{rule['specificity']:.3f}",
            f"{rule['false_alarm_rate']:.3f}", f"{hd:.3f}"]
    return out


def check_docs_binding(res: dict, root: Path | None = None) -> tuple[list[str], dict]:
    """README.md / README.ko.md numbers and data_inventory.json must follow the stored results."""
    root = Path(root) if root is not None else ROOT
    findings: list[str] = []
    inv = load_json(root / "data" / "data_inventory.json")
    if inv.get("coverage") != res["data"]["coverage"]:
        findings.append("G11 data_inventory.coverage differs from analysis_results.data.coverage")
    covp = root / "data" / "processed" / "coverage.csv"
    if covp.exists():
        with covp.open(encoding="utf-8") as f:
            cov_rows = list(csv.DictReader(f))
        n_have = sum(1 for r in cov_rows if r["headline4_complete"] == "True")
        inv_comp = inv.get("coverage", {}).get("composites", {}).get("headline4_complete", {})
        res_comp = res["data"]["coverage"]["composites"]["headline4_complete"]
        if inv_comp.get("n_have") != n_have:
            findings.append(f"G11 inventory headline4 n_have {inv_comp.get('n_have')} != coverage.csv {n_have}")
        if inv.get("metrics", {}).get("n_headline4_complete") != n_have:
            findings.append("G11 inventory metrics.n_headline4_complete != coverage.csv recomputation")
        if res_comp.get("n_have") != n_have:
            findings.append("G11 results headline4 n_have != coverage.csv recomputation")
        for h, s in inv.get("coverage", {}).get("per_indicator", {}).items():
            n_cur = sum(1 for r in cov_rows if r[f"{h}_status"] == "current")
            n_never = sum(1 for r in cov_rows if r[f"{h}_status"] == "never")
            n_gt2 = sum(1 for r in cov_rows if r[f"{h}_status"] == "stale_gt2")
            if (s.get("n_current"), s.get("n_never"), s.get("n_lag_gt2")) != (n_cur, n_never, n_gt2):
                findings.append(f"G11 inventory per_indicator {h} disagrees with coverage.csv recomputation")
    else:
        findings.append("G11 data/processed/coverage.csv missing")
    triples = doc_binding_triples(res)
    for doc, lang in (("README.md", "en"), ("README.ko.md", "ko")):
        p = root / doc
        if not p.exists():
            findings.append(f"G11 missing {doc}")
            continue
        txt = _norm_dash(p.read_text(encoding="utf-8"))
        for label, vals, nd in triples:
            if not _trip_pattern(*vals, nd=nd).search(txt):
                findings.append(f"G11 {doc}: bound record missing/changed ({label})")
        for claim in doc_literal_claims(res, lang):
            if claim not in txt:
                findings.append(f"G11 {doc}: bound value missing/changed: {claim!r}")
    return findings, {"n_triples": len(triples), "n_claims": len(doc_literal_claims(res, "en"))}


# ------------------------------------------------------------------ G12 analysis reproduction
def check_analysis_repro(root: Path | None = None, timeout: int = 240) -> tuple[list[str], dict]:
    """Re-run src/analysis.py from a temp copy of the inputs and compare bytes with stored results."""
    import shutil
    import subprocess
    import tempfile
    base = Path(root) if root is not None else ROOT
    findings: list[str] = []
    stored = base / "results" / "analysis_results.json"
    tmp = Path(tempfile.mkdtemp(prefix="s30_repro_"))
    try:
        (tmp / "data").mkdir(parents=True, exist_ok=True)
        shutil.copytree(base / "data" / "processed", tmp / "data" / "processed")
        shutil.copyfile(base / "data" / "data_inventory.json", tmp / "data" / "data_inventory.json")
        shutil.copytree(base / "src", tmp / "src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        proc = subprocess.run([sys.executable, str(tmp / "src" / "analysis.py")], cwd=str(tmp),
                              capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0:
            findings.append(f"G12 analysis.py rerun failed: {proc.stderr.strip()[-300:]}")
        else:
            fresh = tmp / "results" / "analysis_results.json"
            if not stored.exists() or not fresh.exists() or fresh.read_bytes() != stored.read_bytes():
                findings.append("G12 stored results/analysis_results.json differs from fresh analysis.py rerun")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return findings, {"n_rerun": 1}


# ------------------------------------------------------------------ G13 semantic pins
_OUT_TOK = {"Government health spending (\\% GDP)": "Health",
            "Government education spending (\\% GDP)": "Edu",
            "Health + education spending (\\% GDP)": "Soc"}
_PRED_TOK = {"Gross debt (\\% GDP)": "Debt", "Interest paid (\\% GDP)": "Int",
             "Debt service (\\% exports)": "Ds", "Interest (\\% revenue)": "IntRev",
             "External debt (\\% GNI)": "ExtDebt"}
_PRED4 = [("Gross debt (\\% GDP)", "Debt"), ("Interest paid (\\% GDP)", "Int"),
          ("Debt service (\\% exports)", "Ds"), ("Interest (\\% revenue)", "IntRev")]
_XS_SUFFIX = ["Biv", "BivLo", "BivHi", "Adj", "AdjLo", "AdjHi", "Std", "StdLo", "StdHi", "N", "Vif"]
_FE_SUFFIX = ["Main", "MainLo", "MainHi", "PerSd", "N", "G", "Lag", "LagLo", "LagHi"]
_AV_SUFFIX = ["Out", "Biv", "Adj"]
_NL_SUFFIX = ["BOne", "BTwo", "QP", "Turn", "Knot", "Below", "Above", "AboveLo", "AboveHi", "DRsq"]
_RL_SUFFIX = ["N", "Events", "Auroc", "Sens", "Spec", "Far", "Prec"]
_LG_SUFFIX = ["NTest", "EvTest", "Auroc", "AurocLo", "AurocHi", "Sens", "Spec", "Far",
              "Pooled", "PooledLo", "PooledHi", "FoldZero", "FoldOne", "FoldTwo"]
_ST_SUFFIX = ["N", "Debt", "Rate", "Growth", "Rg", "Pb", "Base", "ShockRate", "ShockGrowth",
              "ShockBoth", "ShockConsol", "ExtraInt", "StabPb"]
_CV_SUFFIX = ["Present", "Curr", "LagGtZero", "LagGtTwo", "Max", "Med", "Never"]
_IG_SUFFIX = ["N", "Comp", "CompPct", "Curr", "CurrPct", "PopShare", "PopCov"]
_DS_SUFFIX = ["N", "Mean", "Sd", "Ptf", "Med", "Psv"]


def _expected_table_rows() -> dict:
    exp: dict = {}
    rows = []
    for _olab, otok in _OUT_TOK.items():
        for plab, ptok in _PRED_TOK.items():
            rows.append({"label": plab, "prefix": f"TbXs{otok}{ptok}", "suffixes": _XS_SUFFIX})
    exp["tab_cross_section.tex"] = (rows, list(_OUT_TOK))
    rows = []
    for olab, otok in _OUT_TOK.items():
        for j, (_plab, ptok) in enumerate(_PRED4):
            rows.append({"label": olab if j == 0 else "", "prefix": f"TbFe{otok}{ptok}",
                         "suffixes": _FE_SUFFIX})
    exp["tab_panel_fe.tex"] = (rows, None)
    rows = []
    for olab, otok in _OUT_TOK.items():
        for j, (_plab, ptok) in enumerate(_PRED_TOK.items()):
            rows.append({"label": olab if j == 0 else "", "prefix": f"TbAv{otok}{ptok}",
                         "suffixes": _AV_SUFFIX})
    exp["tab_availability.tex"] = (rows, None)
    nl = [("Health $\\sim$ Debt", "HealthDebt"), ("Education $\\sim$ Debt", "EduDebt"),
          ("Health $\\sim$ Interest", "HealthInt"), ("Health $\\sim$ Debt service", "HealthDs"),
          ("Health+edu $\\sim$ Debt", "SocDebt")]
    exp["tab_nonlinear.tex"] = ([{"label": l, "prefix": "TbNl" + t, "suffixes": _NL_SUFFIX}
                                  for l, t in nl], None)
    ev = [("Debt surge", "Surge"), ("Fiscal deterioration", "Fiscal"),
          ("External service stress", "ExtStress")]
    ru = [("Gross debt $>$90\\% of GDP", "RuleDebt"), ("3-year debt increase $>$10 pp", "RuleSurge"),
          ("Debt service $>$20\\% exports", "RuleDs"), ("Interest $>$10\\% revenue", "RuleIntRev"),
          ("External debt $>$60\\% GNI", "RuleExt")]
    rows = []
    for elab, etok in ev:
        for j, (rlab, rtok) in enumerate(ru):
            rows.append({"label": elab if j == 0 else "", "cell1": rlab,
                         "prefix": f"TbRl{etok}{rtok}", "suffixes": _RL_SUFFIX})
    exp["tab_rules.tex"] = (rows, None)
    ev4 = ev + [("High debt ($\\ge$90\\%)", "HighDebt")]
    rows = []
    for elab, etok in ev4:
        for set_lab, set_tok in [("Core", "Core"), ("Ext.", "Ext")]:
            rows.append({"label": elab if set_tok == "Core" else "", "cell1": set_lab,
                         "prefix": f"TbLg{etok}{set_tok}", "suffixes": _LG_SUFFIX})
    exp["tab_logistic.tex"] = (rows, None)
    st = [("All with complete inputs", "All"), ("Debt $\\ge$ 90\\% of GDP", "High"),
          ("Debt 60--90\\%", "Mid"), ("Debt $<$ 60\\%", "Low")]
    exp["tab_stress.tex"] = ([{"label": l, "prefix": "TbSt" + t, "suffixes": _ST_SUFFIX}
                                for l, t in st], None)
    cv = [("External debt (\\% GNI)", "Ext"), ("Gross debt (\\% GDP), IMF", "GovDebt"),
          ("Interest paid (\\% GDP), IMF", "Int"), ("Debt service (\\% exports)", "Ds"),
          ("Interest payments (\\% revenue)", "IntRev"), ("Gov.\\ health spending (\\% GDP)", "Health"),
          ("Gov.\\ education spending (\\% GDP)", "Edu"), ("Short-term debt (\\% ext.\\ debt)", "ShortTerm")]
    exp["tab_coverage.tex"] = ([{"label": l, "prefix": "TbCv" + t, "suffixes": _CV_SUFFIX}
                                  for l, t in cv], None)
    ig = [("High income", "High"), ("Upper middle income", "Umc"), ("Lower middle income", "Lmc"),
          ("Low income", "Low"), ("All economies", "All")]
    exp["tab_income_coverage.tex"] = ([{"label": l, "prefix": "TbIg" + t, "suffixes": _IG_SUFFIX}
                                        for l, t in ig], None)
    ds = [("Gross debt (\\% GDP)", "Debt"), ("External debt (\\% GNI)", "Ext"),
          ("Debt service (\\% exports)", "Ds"), ("Interest paid on public debt (\\% GDP)", "Int"),
          ("Interest payments (\\% revenue)", "IntRev"), ("Short-term debt (\\% ext.\\ debt)", "ShortTerm"),
          ("Reserves (\\% ext.\\ debt)", "Reserves"), ("Gov.\\ health spending (\\% GDP)", "Health"),
          ("Gov.\\ education spending (\\% GDP)", "Edu"), ("Health + education spending (\\% GDP)", "Soc"),
          ("Effective nominal interest rate (\\%)", "EffRate"),
          ("Interest--growth differential $r-g$ (pp)", "Rg"), ("Fiscal balance (\\% GDP)", "FiscalBal"),
          ("Primary balance (\\% GDP)", "Pbal"), ("Gov.\\ revenue (\\% GDP)", "Rev"),
          ("Gov.\\ expenditure (\\% GDP)", "Exp"), ("Tax revenue (\\% GDP)", "Tax"),
          ("Trade (\\% GDP)", "Trade"), ("Real GDP growth (\\%)", "Growth"),
          ("Inflation (\\%)", "Infl"), ("Population aged 65+ (\\%)", "PopOld")]
    exp["tab_descriptives.tex"] = ([{"label": l, "prefix": "TbDs" + t, "suffixes": _DS_SUFFIX}
                                     for l, t in ds], None)
    return exp


def _table_body_rows(text: str) -> list[str]:
    if "\\midrule" not in text:
        return []
    body = text.split("\\midrule", 1)[1]
    body = body.split("\\bottomrule", 1)[0]
    return [ln.strip()[:-2].strip() for ln in body.splitlines() if ln.strip().endswith("\\\\")]


def _check_table_rows(tbl: str, expected: list[dict], expected_headers: list[str] | None) -> list[str]:
    findings: list[str] = []
    data_rows: list[str] = []
    headers: list[str] = []
    for r in _table_body_rows(tbl):
        if r.startswith("\\multicolumn"):
            m = re.search(r"\\emph\{(.*?)\}", r)
            headers.append(m.group(1) if m else r)
            continue
        data_rows.append(r)
    if expected_headers is not None and headers != expected_headers:
        findings.append(f"block headers {headers[:3]} != expected {expected_headers[:3]}")
    if len(data_rows) != len(expected):
        findings.append(f"row count {len(data_rows)} != expected {len(expected)}")
    for i, (row, exp) in enumerate(zip(data_rows, expected)):
        cells = [c.strip() for c in row.split("&")]
        label = cells[0].replace("\\quad", "").strip() if cells else ""
        if exp.get("label") is not None:
            want = exp["label"]
            if want and want not in label:
                findings.append(f"row {i}: label {label!r} does not match {want!r}")
            if not want and label:
                findings.append(f"row {i}: expected empty continuation label, got {label!r}")
        if exp.get("cell1") is not None and len(cells) > 1 and exp["cell1"] not in cells[1]:
            findings.append(f"row {i}: second cell {cells[1]!r} does not match {exp['cell1']!r}")
        macros = re.findall(r"\\(Tb[A-Za-z]+)", row)
        want_macros = [exp["prefix"] + s for s in exp["suffixes"]]
        if macros != want_macros:
            findings.append(f"row {i}: macro family/order mismatch: {macros[:4]}... vs {want_macros[:4]}...")
    return findings


def check_table_row_pins(tables_dir: Path | None = None) -> tuple[list[str], dict]:
    tdir = Path(tables_dir) if tables_dir is not None else TABLES
    findings: list[str] = []
    n_rows = 0
    for name, (expected, headers) in _expected_table_rows().items():
        p = tdir / name
        if not p.exists():
            findings.append(f"G13 table missing: {name}")
            continue
        n_rows += len(expected)
        for f in _check_table_rows(p.read_text(encoding="utf-8"), expected, headers):
            findings.append(f"G13 {name}: {f}")
    return findings, {"n_rows": n_rows, "n_tables": len(_expected_table_rows())}


# Sentence-level macro pins: (unique phrase, ordered Sd macros that sentence must cite).
SENTENCE_PINS: list[tuple[str, list[str]]] = [
    ("the blind spot is income-polarised",
     ["SdHeadFourN", "SdEconN", "SdHeadFourPct", "SdHeadFourPopPct", "SdEconN",
      "SdHighIncCompN", "SdHighIncN", "SdHighIncCompPct", "SdLowIncCompN", "SdLowIncN", "SdLowIncCompPct"]),
    ("Reporting lags are most widespread for interest payments relative to revenue",
     ["SdIntRevLagGtZeroN", "SdIntRevLagGtTwoN", "SdDsMaxLag", "SdEduMaxLag", "SdIntRevMaxLag"]),
    ("one standard deviation of interest",
     ["SdXHealthIntRevStd", "SdXHealthIntRevStdLo", "SdXHealthIntRevStdHi",
      "SdXEduIntRevStd", "SdXEduIntRevStdLo", "SdXEduIntRevStdHi",
      "SdXSocIntRevStd", "SdXSocIntRevStdLo", "SdXSocIntRevStdHi"]),
    ("becomes stronger once the single extreme-flagged",
     ["SdXEduDebtStd", "SdXEduDebtStdLo", "SdXEduDebtStdHi",
      "SdXcEduDebtStd", "SdXcEduDebtStdLo", "SdXcEduDebtStdHi", "SdXEduDebt", "SdXcEduDebt"]),
    ("Reporting lags are most widespread in interest payments relative to revenue",
     ["SdIntRevLagGtZeroN", "SdIntRevLagGtTwoN", "SdIntRevMaxLag"]),
    ("The longest lags overall are in debt service relative to exports",
     ["SdDsMaxLag", "SdEduMaxLag", "SdIntRevMaxLag"]),
    ("Regionally, completeness is lowest in North America",
     ["SdNaCompPct", "SdNaN", "SdEcaCompPct", "SdSasCompPct", "SdSsaCompPct", "SdLacCompPct"]),
    ("The largest incomplete economies are the United States",
     ["SdUsaPopM", "SdJpnPopM", "SdEgyPopM", "SdDeuPopM"]),
    ("is negatively associated with all three spending outcomes",
     ["SdXHealthIntRevStd", "SdXHealthIntRevStdLo", "SdXHealthIntRevStdHi", "SdXHealthIntRevN",
      "SdXEduIntRevStd", "SdXEduIntRevStdLo", "SdXEduIntRevStdHi", "SdXEduIntRevN",
      "SdXSocIntRevStd", "SdXSocIntRevStdLo", "SdXSocIntRevStdHi", "SdXSocIntRevN"]),
    ("The bivariate gradients are larger in absolute value for health",
     ["SdXHealthIntRevBiv", "SdXHealthIntRev", "SdXSocIntRevBiv", "SdXSocIntRev",
      "SdXEduIntRevBiv", "SdXEduIntRev"]),
    ("Second, gross debt shows no conditional association with health spending",
     ["SdXHealthDebtStd", "SdXHealthDebtStdLo", "SdXHealthDebtStdHi", "SdXHealthDebtN",
      "SdXEduDebtStd", "SdXEduDebtStdLo", "SdXEduDebtStdHi", "SdXEduDebtN"]),
    ("Dropping the single extreme-flagged education observation",
     ["SdXcEduDebtStd", "SdXcEduDebtStdLo", "SdXcEduDebtStdHi", "SdXEduDebt", "SdXcEduDebt",
      "SdXcEduDebtN"]),
    ("Third, external debt service relative to exports carries a positive",
     ["SdXHealthDsStd", "SdXHealthDsStdLo", "SdXHealthDsStdHi", "SdXHealthDsN",
      "SdXHealthIntStd", "SdXHealthExtDebtStd"]),
    ("The largest is the association between interest payments relative to revenue",
     ["SdPSocIntRev", "SdPSocIntRevLo", "SdPSocIntRevHi", "SdPSocIntRevN", "SdPSocIntRevG",
      "SdPSocIntRevPerSd"]),
    ("Interest payments relative to revenue carry a similarly signed",
     ["SdPEduIntRev", "SdPEduIntRevLo", "SdPEduIntRevHi",
      "SdPHealthIntRev", "SdPHealthIntRevLo", "SdPHealthIntRevHi"]),
    ("Gross debt is essentially orthogonal",
     ["SdPHealthDebt", "SdPSocDebt", "SdPEduDebtLag", "SdPEduDebtLagLo", "SdPEduDebtLagHi",
      "SdPSocDebtLag", "SdPSocDebtLagLo", "SdPSocDebtLagHi", "SdPHealthDebtLag"]),
    ("For government health spending on gross debt, the quadratic term",
     ["SdNlHealthDebtQuadP", "SdNlHealthDebtKnot", "SdNlHealthDebtKnotPct", "SdNlHealthDebtAbove",
      "SdNlHealthDebtAboveLo", "SdNlHealthDebtAboveHi", "SdNlHealthDebtDeltaRsq"]),
    ("For education spending on gross debt the knot is at",
     ["SdNlEduDebtKnot", "SdNlEduDebtAbove", "SdNlEduDebtAboveLo", "SdNlEduDebtAboveHi",
      "SdNlEduDebtQuadP", "SdNlEduDebtDeltaRsq"]),
    ("The one nonlinear pattern worth flagging is external debt service",
     ["SdNlHealthDsKnot", "SdNlHealthDsKnotPct", "SdNlHealthDsBelow", "SdNlHealthDsAbove",
      "SdNlHealthDsAboveLo", "SdNlHealthDsAboveHi", "SdNlHealthDsDeltaRsq", "SdNlHealthDsN"]),
    ("The quadratic term for the same pair is also the closest", ["SdNlHealthDsQuadP"]),
    ("For debt surges, the core model's test-period AUROC is",
     ["SdEwSurgeCoreAuroc", "SdEwSurgeCoreLo", "SdEwSurgeCoreHi", "SdEwSurgeCoreNTest",
      "SdEwSurgeCoreEvTest", "SdEwSurgeCorePooled", "SdEwSurgeCorePooledLo", "SdEwSurgeCorePooledHi",
      "SdEwSurgeCoreFoldZero", "SdEwSurgeCoreFoldOne", "SdEwSurgeCoreFoldTwo"]),
    ("The extended model is not better out of sample",
     ["SdEwSurgeExtAuroc", "SdEwSurgeExtLo", "SdEwSurgeExtHi", "SdEwSurgeExtPooled"]),
    ("threshold did not transport for the core model",
     ["SdEwSurgeCoreSens", "SdEwSurgeCoreSpec", "SdEwSurgeCoreFar"]),
    ("For fiscal deterioration the core model reaches AUROC",
     ["SdEwFiscalCoreAuroc", "SdEwFiscalCoreLo", "SdEwFiscalCoreHi", "SdEwFiscalCoreSens",
      "SdEwFiscalCoreSpec", "SdEwFiscalCoreFar", "SdEwFiscalCoreBrier", "SdEwFiscalCorePooled",
      "SdEwFiscalCorePooledLo", "SdEwFiscalCorePooledHi", "SdEwFiscalExtAuroc"]),
    ("For external-service stress the core model reaches",
     ["SdEwExtStressCoreAuroc", "SdEwExtStressCoreLo", "SdEwExtStressCoreHi", "SdEwExtStressExtAuroc",
      "SdEwExtStressExtLo", "SdEwExtStressExtHi", "SdEwExtStressExtSens", "SdEwExtStressExtSpec",
      "SdEwExtStressExtFar", "SdEwExtStressExtPooled", "SdEwExtStressExtPooledLo",
      "SdEwExtStressExtPooledHi", "SdEwExtStressExtFoldZero", "SdEwExtStressExtFoldOne",
      "SdEwExtStressExtFoldTwo"]),
    ("The high-debt benchmark is, as expected", ["SdEwHighDebtCoreAuroc", "SdEwHighDebtCorePooled"]),
    ("For external-service stress, the debt-service rule",
     ["SdEwExtStressRuleDsAuroc", "SdEwExtStressRuleDsSens", "SdEwExtStressRuleDsSpec",
      "SdEwExtStressRuleDsFar", "SdEwExtStressRuleDsPrec", "SdEwExtStressRuleDsN",
      "SdEwExtStressRuleExtAuroc"]),
    ("For debt surges, no rule reaches an AUROC above",
     ["SdEwSurgeRuleIntRevAuroc", "SdEwSurgeRuleIntRevSens", "SdEwSurgeRuleIntRevFar",
      "SdEwFiscalRuleSurgeAuroc", "SdEwFiscalRuleDsAuroc"]),
    ("For external-service stress the largest contributions in absolute value",
     ["SdEwExtStressExtCoefDebtLevel", "SdEwExtStressExtCoefInt", "SdEwExtStressExtCoefReserves",
      "SdEwExtStressExtCoefDs", "SdEwExtStressExtCoefExtDebt"]),
    ("For fiscal deterioration, the fiscal balance itself dominates",
     ["SdEwFiscalExtCoefFiscalBal", "SdEwFiscalExtCoefInt", "SdEwFiscalExtCoefDebtLevel",
      "SdEwFiscalExtCoefDs", "SdEwFiscalExtCoefReserves"]),
    ("For debt surges the two largest extended-model coefficients",
     ["SdEwSurgeExtCoefReserves", "SdEwSurgeExtCoefDebtLevel", "SdEwSurgeExtCoefExtDebt",
      "SdEwSurgeExtCoefDs", "SdEwSurgeExtCoefDebtChange"]),
    ("For the median economy with complete inputs",
     ["SdStAllDebt", "SdStAllRate", "SdStAllGrowth", "SdStAllInfl", "SdStAllNg", "SdStAllRg",
      "SdStAllPb", "SdStAllBase"]),
    ("interest shock leaves the five-year ratio",
     ["SdStAllRateShock", "SdStAllGrowthShock", "SdStAllBoth", "SdStAllConsol"]),
    ("The annual extra interest bill", ["SdStAllExtraInt", "SdStAllStabPb"]),
    ("The high-debt group (debt at or above 90",
     ["SdStHighN", "SdStHighDebt", "SdStHighRg", "SdStHighBase", "SdStHighRateShock",
      "SdStHighGrowthShock", "SdStHighBoth", "SdStHighConsol", "SdStHighExtraInt", "SdStHighStabPb"]),
    ("The moderate (60--90", ["SdStMidN", "SdStLowN", "SdStMidBoth", "SdStLowBoth"]),
]

# Direction pins: (phrase, sign, macros). sign 'neg'/'pos' = value sign; 'ci0' = CI includes zero.
DIRECTION_PINS: list[tuple[str, str, list[str]]] = [
    ("is negatively associated with all three", "neg", ["SdXHealthIntRevStd", "SdXEduIntRevStd", "SdXSocIntRevStd"]),
    ("carries a positive association with health spending", "pos", ["SdXHealthDsStd"]),
    ("shows no conditional association with health spending", "ci0", ["SdXHealthDebtStd"]),
    ("a negative but imprecise association with education spending", "neg", ["SdXEduDebtStd"]),
    ("are near zero and imprecise", "ci0", ["SdXHealthIntStd", "SdXHealthExtDebtStd"]),
    ("a negative social-spending association with interest relative to revenue", "neg", ["SdPSocIntRev"]),
    ("but negative when lagged", "neg", ["SdPEduDebtLag", "SdPSocDebtLag", "SdPHealthDebtLag"]),
    ("a negative two-way fixed-effects association for the combined ratio", "neg", ["SdPSocIntRev"]),
]


def _prose_sentences(text: str) -> list[str]:
    body = text.split("\\begin{document}", 1)[1]
    body = strip_comments(body)
    body = strip_floats(body)
    body = re.sub(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", body)
    body = re.sub(r"\\(?:ref|label|includegraphics|input|bibliography|bibliographystyle)\*?(?:\[[^\]]*\])?\{[^}]*\}", " ", body)
    return split_sentences(body)


def _find_sentence(sents: list[str], phrase: str) -> str | None:
    p = re.sub(r"\s+", " ", phrase)
    hits = [s for s in sents if p in s]
    if len(hits) == 1:
        return hits[0]
    return None


def check_sentence_pins(main_tex: Path | None = None) -> tuple[list[str], dict]:
    findings: list[str] = []
    mp = Path(main_tex) if main_tex is not None else MAIN_TEX
    sents = _prose_sentences(mp.read_text(encoding="utf-8"))
    for phrase, expected in SENTENCE_PINS:
        sent = _find_sentence(sents, phrase)
        if sent is None:
            findings.append(f"G13 sentence pin phrase not found/unique: {phrase!r}")
            continue
        got = [m for m in re.findall(r"\\([A-Za-z]+)", sent) if m.startswith("Sd")]
        if got != expected:
            findings.append(f"G13 sentence pin mismatch for {phrase!r}: got {got[:5]}... ({len(got)}) "
                            f"vs expected {expected[:5]}... ({len(expected)})")
    return findings, {"n_pins": len(SENTENCE_PINS)}


def check_direction_pins(main_tex: Path | None = None, res: dict | None = None) -> tuple[list[str], dict]:
    findings: list[str] = []
    mp = Path(main_tex) if main_tex is not None else MAIN_TEX
    sents = _prose_sentences(mp.read_text(encoding="utf-8"))
    claims = {c["macro"]: c for c in load_json(CLAIMS_PATH)["claims"]}
    if res is None:
        res = load_json(RES_PATH) if RES_PATH.exists() else {}

    def val(m: str) -> float:
        return float(claims[m]["value"])

    def ci_bounds(m: str) -> tuple[float, float] | None:
        path = claims[m].get("path", "")
        for suffix, lo_suf, hi_suf in ((".standardized_per_sd_x", ".standardized_ci_low", ".standardized_ci_high"),
                                       (".per_sd_x", ".per_sd_x_ci_low", ".per_sd_x_ci_high"),
                                       (".estimate", ".ci_low", ".ci_high")):
            if path.endswith(suffix):
                base = path[:-len(suffix)]
                try:
                    return float(resolve_path(res, base + lo_suf)), float(resolve_path(res, base + hi_suf))
                except Exception:  # noqa: BLE001
                    return None
        return None

    for phrase, sign, macros in DIRECTION_PINS:
        sent = _find_sentence(sents, phrase)
        if sent is None:
            findings.append(f"G13 direction pin phrase not found/unique: {phrase!r}")
            continue
        for m in macros:
            if m not in claims:
                findings.append(f"G13 direction pin macro missing: {m}")
                continue
            v = val(m)
            if sign == "neg" and not v < 0:
                findings.append(f"G13 direction pin '{phrase}' expects negative {m}, got {v}")
            elif sign == "pos" and not v > 0:
                findings.append(f"G13 direction pin '{phrase}' expects positive {m}, got {v}")
            elif sign == "ci0":
                bounds = ci_bounds(m)
                if bounds is None or not (bounds[0] <= 0.0 <= bounds[1]):
                    findings.append(f"G13 direction pin '{phrase}' expects CI including zero for {m} (got {bounds})")
    # general scan: every 'negatively/positively associated' sentence must match the cited estimates
    n_scan = 0
    for sent in sents:
        mdir = re.search(r"\b(negatively|positively)\s+associated\b", sent, re.I)
        if not mdir:
            continue
        want = -1 if mdir.group(1).lower().startswith("neg") else 1
        for m in [x for x in re.findall(r"\\([A-Za-z]+)", sent) if x.startswith("Sd")]:
            c = claims.get(m)
            if c is None:
                continue
            path = c.get("path", "")
            if not (path.endswith(".estimate") or path.endswith(".standardized_per_sd_x")):
                continue
            n_scan += 1
            v = float(c["value"])
            if (v * want) <= 0:
                findings.append(f"G13 direction word {mdir.group(1)!r} contradicts {m}={v} in: {sent[:90]}")
    return findings, {"n_pins": len(DIRECTION_PINS), "n_scan_checked": n_scan}


def check_semantic_pins(main_tex: Path | None = None, tables_dir: Path | None = None,
                        res: dict | None = None) -> tuple[list[str], dict]:
    f1, i1 = check_table_row_pins(tables_dir)
    f2, i2 = check_sentence_pins(main_tex)
    f3, i3 = check_direction_pins(main_tex, res)
    info = {"n_table_rows": i1["n_rows"], "n_sentence_pins": i2["n_pins"],
            "n_direction_pins": i3["n_pins"], "n_direction_scan": i3["n_scan_checked"]}
    return f1 + f2 + f3, info


# ------------------------------------------------------------------ main
def run_all(res: dict) -> tuple[dict, int]:
    claims = load_json(CLAIMS_PATH)["claims"]
    report = {}
    all_findings: list[str] = []
    for name, fn in [
        ("G1_manifest", check_manifest),
        ("G2_macro_binding", lambda: check_macro_binding(res)),
        ("G3_tables", check_tables),
        ("G4_prose_numbers", lambda: check_prose(res)),
        ("G5_korean_lint", lambda: check_korean(res)),
        ("G6_rederive", check_rederive),
        ("G7_pdf", lambda: check_pdf(claims)),
        ("G8_zip", check_zip),
        ("G9_static", lambda: check_static(res)),
        ("G10_figure_regen", check_figure_regeneration),
        ("G11_docs_binding", lambda: check_docs_binding(res)),
        ("G12_analysis_repro", check_analysis_repro),
        ("G13_semantic_pins", lambda: check_semantic_pins(res=res)),
    ]:
        f, info = fn()
        report[name] = {"findings": f, "info": info}
        all_findings += f
    report["verdict"] = "PASS" if not all_findings else "FAIL"
    report["n_findings"] = len(all_findings)
    return report, len(all_findings)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    as_json = "--json" in argv
    res = load_json(RES_PATH)
    report, n = run_all(res)
    if as_json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        for k, v in report.items():
            if isinstance(v, dict) and "findings" in v:
                print(f"{k}: {'PASS' if not v['findings'] else 'FAIL'} ({len(v['findings'])}) {v['info']}")
        print("VERDICT:", report["verdict"])
    return 0 if n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
