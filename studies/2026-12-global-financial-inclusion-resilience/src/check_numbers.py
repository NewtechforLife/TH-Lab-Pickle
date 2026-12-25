#!/usr/bin/env python3
"""Number, claim, provenance, language and reproducibility audit for Study 31 (S31).

Gates:
  G1  static pre-gate (vacuous tests, manuscript-vs-index, figures, privacy, falsy-zero G5,
      English causal lint G6, Korean decimal pool G7)
  G2  raw manifest: every raw file exists with the recorded size, SHA-256 and record count
  G3  macro binding: every macro in paper/macros.tex is claimed in results/macro_claims.json,
      re-resolves to the stored result path and is actually used in the manuscript/tables
  G4  tables: every table file exists and is referenced; no literal decimal outside macros;
      required caveat phrases are present
  G5  prose: English causal lint, every prose decimal in the results pool, pinned direction
      phrases present
  G6  Korean summary: decimal pool, Korean causal lint and required record phrases
  G7  raw -> processed re-derivation (independent of build_data.py): Findex values, sentinel
      zero handling, kept zeros, WDI merge windows, coverage lags and 2024 group rows
  G8  compiled PDF: recorded page count, 10 pt body dominance, minimum long-line font size,
      table-page bound, no unresolved references, every claim value found in PDF text, and
      zero TeX warnings in paper/main.log
  G9  package ZIP: testzip None, sorted entries, byte identity with folder, no forbidden files
  G10 static consistency: coverage partition sums, macro family/usage checks, figure set and
      copies, analysis rerun byte-identical, figure regeneration byte-identical, bibliography
      verification bound to current refs.bib/main.tex
  G11 documentation binding: required headline tokens in README.md, README.ko.md, manuscript_kr.md
      and AUDIT_CHECKLIST.md, each pinned in its claim context with every token occurrence covered
      (m9 hardening: editing one of several occurrences fails, not just "token exists somewhere")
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
_SRC = str(SRC)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
import empirical_checks as ec  # noqa: E402

PAGE_COUNT = 21
BODY_PT = 10.0
MIN_LINE_PT = 7.5
MAX_TABLE_PAGES = 6
ZIP_NAME = "global_financial_inclusion_package.zip"
ZIP_PREFIX = "2026-12-global-financial-inclusion-resilience"

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log", ".xlsx", ".bbl", ".out"}

# P3: headline numeric tokens that must appear in each summary document.
REQUIRED_DOC_TOKENS: dict[str, list[str]] = {
    "README.md": ["78.0", "1269.0", "98", "141", "162"],
    "README.ko.md": ["78.0", "1269.0", "98", "141", "162"],
    "manuscript_kr.md": ["78.0", "1269.0", "98", "141", "162"],
    "AUDIT_CHECKLIST.md": ["78.0", "1269.0", "98", "141", "162"],
}

# G11 hardening (m9, independent verification 2026-12-25): every headline token must sit inside
# one of these context-pinned claim phrases (whitespace-normalised substring), and EVERY
# boundary-safe occurrence of the token in the document must be covered by a pin. Editing one of
# several occurrences (e.g. the second 1269.0 in README) or a pinned non-token number (e.g.
# "42 of 48") therefore fails, instead of passing on "the token exists somewhere".
REQUIRED_DOC_PINS: dict[str, list[str]] = {
    "README.md": [
        "Population-weighted account ownership is **78.0%** in 2024",
        "Account 78.0% pop-weighted, 1269.0m unbanked",
        "leaving **1269.0 million** unbanked adults",
        "exists for only **98 of 141** economies",
        "Findex 162 economies, 141 in 2024, 98 detailed, 81 mobile money",
        "describe 98 economies and mobile-money results describe 81, not the global 141",
        "cover **141 of 162** real economies",
        "cross-section 141 economies",
        "21 of 162 economies have no 2024 account observation",
        "**42 of 48** high-income economies lack it",
        "21 files, 33.4 MB",
    ],
    "README.ko.md": [
        "가중 계좌 보유율은 **78.0%**(국가 평균 70.6%)이고",
        "계좌 78.0%, 1269.0백만 명",
        "계좌 없는 성인은 **1269.0백만 명**입니다",
        "141개 중 **98개**에만 있고",
        "Findex 162/141/98/81개 경제",
        "결과는 98개국, 모바일 머니 결과는 81개국에 대한 것입니다",
        "실경제 162개 중 **141개** (87.0%",
        "4. 162개 중 21개국은 2024년 계좌 값이 없고",
        "고소득국 48개 중 42개가 빠졌습니다",
        "공개 1차 자료 21개 파일 33.4MB를",
    ],
    "manuscript_kr.md": [
        "성인 인구 가중 평균 78.0%였습니다",
        "계좌가 없는 성인은 1269.0백만 명",
        "Findex 실경제 162개, 2024 횡단면 141개, 2024 상세모듈 98개",
        "162개 실경제 중 141개(87.0%)였고",
        "상세모듈은 141개 중 98개에만 있고",
        "2024년 상세모듈 98개 경제",
        "2024년 횡단면 141개 경제",
        "인터넷 이용 98% 초과",
        "결과는 98개 경제에 대한 것이고",
        "약 141개 경제",
        "실경제 162개: 세계은행",
        "2024년 계좌 값도 162개 중 21개에서 없어",
        "62.6%, 141개국",
        "6.32퍼센트포인트",
        "디지털 결제 +0.408(0.293~0.523)",
        "차이 0.297(-0.007~0.602, p=0.055)",
    ],
    "AUDIT_CHECKLIST.md": [
        "Account ownership 78.0% pop-weighted, 1269.0m unbanked adults",
        "Population-weighted account 78.0% | `SfAccPopW`",
        "1269.0m unbanked and regional shares",
        "Unbanked adults 1269.0m | `SfUnbankedM`",
        "Findex 2025 real economies 162; 2024 cross-section 141; detailed module 98; mobile money 81",
        "2024 detail 98 of 141",
        "coverage-lag rows (162 × 17)",
        "21 of 162 economies lack a 2024 account observation",
        "21 files, 33.4 MB",
        "712 × 21 fields",
        "legitimate zero cells kept 4",
    ],
}

# Direction / caveat phrases pinned in the compiled source (normalised whitespace).
REQUIRED_PROSE_PHRASES = [
    "mobile money has a stronger conditional association with saving any money than a bank account",
    "the curve is flat at low digital-account coverage and steepens above roughly half",
    "the residual gender gap remains large",
    "the largest income-group share of unbanked adults is in",
    "the widest account gaps are by",
    "Every estimate is observational; no causal effect is identified.",
]

REQUIRED_TABLE_PHRASES = {
    "tab_coverage.tex": "The 2021 wave includes the 16 economies surveyed in 2022.",
    "tab_module_income.tex": "the module is absent for 43 of 141 economies",
    "tab_cs_main.tex": "Associations only; no causal effect is identified.",
    "tab_cs_controls.tex": "associations, not causal effects.",
    "tab_panel_fe.tex": "Associations only.",
    "tab_nonlinear.tex": "All entries are associations.",
    "tab_mobile_vs_bank.tex": "Associations only.",
    "tab_decomp_country.tex": "Not a causal decomposition.",
    "tab_decomp_gender.tex": "not causal mediation.",
}

KR_REQUIRED_PHRASES = ["78.0", "1269.0", "98", "141", "162", "46.11", "62.6", "56.4"]

GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"

# independent copies for raw -> processed re-derivation
FINDEX_FIELDS = {
    "account_t_d": "account", "fiaccount_t_d": "bank_account", "mobileaccount_t_d": "mobile_money",
    "dig_acc": "digital_account", "save_any_t_d": "saved_any", "borrow_any_t_d": "borrowed_any",
    "fin17a_17a1_d": "formal_save", "fin22a_22a1_22g_d": "formal_borrow",
    "fin24aP": "emergency_possible", "fin24aN": "emergency_not_possible",
    "fin24aSD_ND": "emergency_easy", "fin24aVD": "emergency_very_difficult",
    "fin24sav": "emergency_source_savings", "fin24fam": "emergency_source_family",
    "fin24bor": "emergency_source_borrow", "fin24sell": "emergency_source_assets",
    "fin24work": "emergency_source_work", "g20_any": "digital_payment",
    "merchant_pay": "digital_merchant_payment", "internet": "internet_findex", "con1": "mobile_phone",
}
WDI_FIELDS = {
    "NY.GDP.PCAP.PP.KD": ("gdp_pc_ppp", 2), "IT.NET.USER.ZS": ("internet_users", 2),
    "IT.CEL.SETS.P2": ("mobile_subs", 2), "SP.URB.TOTL.IN.ZS": ("urban_share", 2),
    "SP.POP.TOTL": ("pop_total", 2), "SL.TLF.CACT.FE.ZS": ("female_lfp", 2),
    "SE.SEC.ENRR": ("secondary_enroll", 5), "SI.POV.DDAY": ("poverty_3usd", 5),
    "SI.POV.GINI": ("gini", 5), "EG.ELC.ACCS.ZS": ("electricity", 2),
    "FS.AST.PRVT.GD.ZS": ("credit_private", 2), "NY.GDP.MKTP.KD.ZG": ("gdp_growth", 2),
    "FP.CPI.TOTL.ZG": ("inflation", 2), "IT.NET.BBND.P2": ("broadband", 2),
    "SP.POP.1564.TO.ZS": ("pop_1564", 2),
}
FINDEX_PCT = sorted(FINDEX_FIELDS.values())


def fnum(x):
    if x is None:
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
    skip_dirs = SKIP_DIRS | {"data" }
    # Scan documents, code, tests, results, paper text; data/ is public raw/processed and is
    # checked only for processed small files (raw public data can contain long external URLs).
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
    bad_keys = [k for k in json.dumps(man) .split('"') if "timestamp" in k.lower() or "generated_at" in k.lower()]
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
    if man.get("probed_failures") is None or len(man.get("probed_failures", [])) != 3:
        findings.append("G2 expected 3 probed failures recorded")
    return findings, info


# ------------------------------------------------------------------ G3 macro binding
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
    text = (PAPER / "main.tex").read_text(encoding="utf-8")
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
    info.update({"n_macros": len(macros), "n_claims": len(claims), "n_used": len(used_sf)})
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
    return findings, {"n_tables": len(present)}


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
def _raw_findex():
    p = STUDY / "data" / "raw" / "findex" / "GlobalFindexDatabase2025.csv"
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _real_codes(frows):
    cm = load_json(STUDY / "data" / "raw" / "wb" / "country_metadata.json")[1]
    wb_real = {c["id"] for c in cm if (c.get("region") or {}).get("id") not in (None, "NA")}
    return (wb_real | {"TWN"}) & {r["codewb"] for r in frows}


def _read_processed(name):
    with (STUDY / "data" / "processed" / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _read_wdi_raw():
    out = {}
    for code in WDI_FIELDS:
        payload = load_json(STUDY / "data" / "raw" / "wb" / f"{code}.json")[1]
        d = {}
        for r in payload:
            v = fnum(r.get("value"))
            if r.get("countryiso3code") and v is not None:
                d[(r["countryiso3code"], int(r["date"]))] = v
        out[code] = d
    return out


def check_rederive():
    findings = []
    info = {}
    frows = _raw_findex()
    real = _real_codes(frows)
    raw_all = {}
    raw_group = {}
    for r in frows:
        if r["codewb"] not in real:
            continue
        yr = int(r["year"])
        if r.get("group") == "all" and r.get("group2") == "all":
            raw_all[(r["codewb"], yr)] = r
        elif yr == 2024:
            raw_group[(r["codewb"], r.get("group2"))] = r
    # ---- Findex re-derivation ----
    panel = _read_processed("panel.csv")
    checked = 0
    for pr in panel:
        iso, yr = pr["iso3"], int(pr["year_actual"])
        raw = raw_all.get((iso, yr))
        if raw is None:
            findings.append(f"G7 raw Findex row missing for {iso} {yr}")
            continue
        vals = {name: (fnum(raw.get(src)) * 100.0 if fnum(raw.get(src)) is not None else None)
                for src, name in FINDEX_FIELDS.items()}
        if int(pr["wave"]) == 2024 and vals.get("saved_any") is None \
                and vals.get("emergency_possible") == 0.0 and vals.get("emergency_not_possible") == 0.0:
            vals["emergency_possible"] = None
            vals["emergency_not_possible"] = None
        for name in FINDEX_PCT:
            v = vals.get(name)
            if v is not None and (v < 0 or v > 100):
                v = None
            pv = fnum(pr.get(name))
            if (v is None) != (pv is None):
                findings.append(f"G7 Findex presence mismatch {iso} {yr} {name}: raw {v} processed {pv}")
            elif v is not None and abs(v - pv) > 1e-7 * max(1.0, abs(v)):
                findings.append(f"G7 Findex value mismatch {iso} {yr} {name}: raw {v} processed {pv}")
            checked += 1
        if abs((fnum(pr.get("pop_adult")) or 0.0) - (fnum(raw.get("pop_adult")) or 0.0)) > 1e-6:
            findings.append(f"G7 pop_adult mismatch {iso} {yr}")
    info["findex_cells_checked"] = checked
    # ---- kept legitimate zeros and sentinel zeros ----
    zeros = {(r["iso3"], int(r["wave"]), name): fnum(r.get(name))
             for r in panel for name in ("mobile_money", "account", "saved_any", "formal_save", "borrowed_any")}
    for iso, w in (("AFG", 2021), ("PER", 2014), ("TJK", 2014)):
        if zeros.get((iso, w, "mobile_money")) != 0.0:
            findings.append(f"G7 legitimate zero mobile_money lost: {iso} {w}")
    sent = 0
    for r in panel:
        if int(r["wave"]) == 2024 and fnum(r.get("saved_any")) is None:
            if fnum(r.get("emergency_possible")) is not None or fnum(r.get("emergency_not_possible")) is not None:
                findings.append(f"G7 sentinel zero not removed for {r['iso3']}")
            sent += 1
    if sent != 43:
        findings.append(f"G7 expected 43 sentinel-zero economies in 2024, found {sent}")
    info["sentinel_zero_removed"] = sent
    # emergency_possible + not_possible = 100
    for r in panel:
        a, b = fnum(r.get("emergency_possible")), fnum(r.get("emergency_not_possible"))
        if a is not None and b is not None and abs(a + b - 100.0) > 1e-6:
            findings.append(f"G7 emergency possible+not possible != 100 for {r['iso3']} {r['wave']}")
    # ---- WDI re-derivation ----
    wdi = _read_wdi_raw()
    wdi_checked = 0
    for pr in panel:
        iso, yr = pr["iso3"], int(pr["year_actual"])
        for code, (name, max_lag) in WDI_FIELDS.items():
            val, wy, wl = None, None, None
            for lag in range(max_lag + 1):
                y = yr - lag
                if (iso, y) in wdi[code]:
                    val, wy, wl = wdi[code][(iso, y)], y, lag
                    break
            pv = fnum(pr.get(name))
            if (val is None) != (pv is None):
                findings.append(f"G7 WDI presence mismatch {iso} {yr} {name}: raw {val} processed {pv}")
            elif val is not None and abs(val - pv) > 1e-7 * max(1.0, abs(val)):
                findings.append(f"G7 WDI value mismatch {iso} {yr} {name}: raw {val} processed {pv}")
            py, pl = fnum(pr.get(f"{name}_year")), fnum(pr.get(f"{name}_lag"))
            if (wy is None) != (py is None) or (wy is not None and int(py) != wy):
                findings.append(f"G7 WDI source-year mismatch {iso} {yr} {name}: raw {wy} processed {py}")
            if (wl is None) != (pl is None) or (wl is not None and int(pl) != wl):
                findings.append(f"G7 WDI lag mismatch {iso} {yr} {name}: raw {wl} processed {pl}")
            wdi_checked += 1
    info["wdi_cells_checked"] = wdi_checked
    # ---- coverage lag rows ----
    lag_rows = {(r["iso3"], r["series"]): r for r in _read_processed("coverage_lag.csv")}
    ec_rows = _read_processed("economy_coverage.csv")
    for er in ec_rows:
        iso = er["iso3"]
        yrs = sorted({int(r["year"]) for r in frows if r["codewb"] == iso and r.get("group") == "all"
                      and r.get("group2") == "all"})
        if yrs:
            latest = max(yrs)
            if int(er["latest_findex_year"]) != latest:
                findings.append(f"G7 economy_coverage latest year mismatch {iso}")
            row = lag_rows.get((iso, "FINDEX:account"))
            if row is None or int(row["latest_year"]) != latest or int(row["lag_years"]) != 2024 - latest:
                findings.append(f"G7 coverage_lag FINDEX:account mismatch {iso}")
        detail_yrs = [int(r["year"]) for r in frows if r["codewb"] == iso and r.get("group") == "all"
                      and r.get("group2") == "all" and fnum(r.get("save_any_t_d")) is not None]
        row = lag_rows.get((iso, "FINDEX:detail"))
        if detail_yrs:
            if row is None or int(row["latest_year"]) != max(detail_yrs):
                findings.append(f"G7 coverage_lag FINDEX:detail mismatch {iso}")
        elif row is None or row["status"] != "never":
            findings.append(f"G7 coverage_lag FINDEX:detail should be never {iso}")
        for code in WDI_FIELDS:
            obs = [y for (c, y) in wdi[code] if c == iso and y <= 2024]
            ly = max(obs) if obs else None
            row = lag_rows.get((iso, f"WDI:{code}"))
            if row is None:
                findings.append(f"G7 missing coverage_lag row {iso} {code}")
            elif ly is None:
                if row["status"] != "never":
                    findings.append(f"G7 WDI lag should be never {iso} {code}")
            elif int(row["latest_year"]) != ly or int(row["lag_years"]) != 2024 - ly:
                findings.append(f"G7 WDI coverage lag mismatch {iso} {code}")
    # ---- group rows ----
    g_rows = _read_processed("group_gaps.csv")
    g_checked = 0
    for gr in g_rows:
        raw = raw_group.get((gr["iso3"], gr["group"]))
        if raw is None:
            findings.append(f"G7 raw group row missing {gr['iso3']} {gr['group']}")
            continue
        for src, name in (("account_t_d", "account"), ("fin24aSD_ND", "emergency_easy"),
                          ("save_any_t_d", "saved_any"), ("mobileaccount_t_d", "mobile_money"),
                          ("dig_acc", "digital_account")):
            v = fnum(raw.get(src))
            exp = v * 100.0 if v is not None else None
            if exp is not None and (exp < 0 or exp > 100):
                exp = None
            pv = fnum(gr.get(name))
            if (exp is None) != (pv is None) or (exp is not None and abs(exp - pv) > 1e-7 * max(1.0, abs(exp))):
                findings.append(f"G7 group value mismatch {gr['iso3']} {gr['group']} {name}: raw {exp} processed {pv}")
            g_checked += 1
    info["group_cells_checked"] = g_checked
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
    claims = load_json(RESULTS / "macro_claims.json")["claims"]
    missing = []
    for c in claims:
        v = str(c["value"])
        if v.startswith("<") or len(v) < 2:
            continue
        if v not in text:
            missing.append(f"{c['macro']}={v}")
    if missing:
        findings.append(f"G8 claim values not found in PDF text: {missing[:10]}")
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
    # partition of Findex latest years
    total = sum(cov["findex_lag"]["latest_year_counts"].values())
    if total != cov["findex_lag"]["n_economies"]:
        findings.append(f"G10 Findex latest-year partition {total} != n_economies")
    if cov["findex_lag"]["n_has_2024"] + cov["findex_lag"]["n_no_2024"] != cov["findex_lag"]["n_economies"]:
        findings.append("G10 Findex 2024 partition mismatch")
    # coverage module sums
    mod = cov["module_2024"]
    if mod["n_detail"] + mod["n_missing_detail"] != mod["n_total"]:
        findings.append("G10 module coverage partition mismatch")
    # WDI status partitions
    for s in cov["wdi_lag"]["series"]:
        if sum(s["counts"].values()) != s["n_economies"]:
            findings.append(f"G10 WDI status partition mismatch for {s['series']}")
    # computed rankings (L-226): every superlative field must match the stored sorted table
    acc = res["coverage"]["account_ownership"]
    rank = res["coverage"]["rankings"]
    if rank["unbanked_income_top"]["group"] != max(acc["by_income"], key=lambda r: r["share_of_unbanked"])["group"]:
        findings.append("G10 ranking unbanked_income_top does not match sorted by_income")
    if rank["unbanked_region_top"]["group"] != max(acc["by_region"], key=lambda r: r["share_of_unbanked"])["group"]:
        findings.append("G10 ranking unbanked_region_top does not match sorted by_region")
    for label in ("region", "income"):
        rows = acc["by_region"] if label == "region" else acc["by_income"]
        if rank[f"acc_pop_wt_{label}_low"]["group"] != min(rows, key=lambda r: r["pop_weighted"])["group"]:
            findings.append(f"G10 ranking acc_pop_wt_{label}_low mismatch")
        if rank[f"acc_pop_wt_{label}_high"]["group"] != max(rows, key=lambda r: r["pop_weighted"])["group"]:
            findings.append(f"G10 ranking acc_pop_wt_{label}_high mismatch")
    for var in ("account", "emergency_easy", "mobile_money"):
        sorted_rows = sorted(res["gaps"]["within_country_gaps"][var].items(),
                             key=lambda kv: -kv[1]["mean"])[:3]
        top = res["gaps"]["rankings"][f"{var}_gap_top"]
        if [x["dimension"] for x in top] != [d for d, _ in sorted_rows]:
            findings.append(f"G10 gap ranking {var}_gap_top does not match sorted gaps")
    # model N distinct from outcome availability?
    cs = res["cross_section"]["models"]
    for m in cs:
        a = m.get("adjusted")
        if a and a["n"] > m["n_outcome"]:
            findings.append(f"G10 model N exceeds outcome N: {m['outcome']} {m['predictor']}")
    # required figure set and references
    figs = sorted(p.name for p in (STUDY / "figures").glob("*.png"))
    main = (PAPER / "main.tex").read_text(encoding="utf-8")
    for f in figs:
        if f"figures/{f}" not in main:
            findings.append(f"G10 figure not referenced in main.tex: {f}")
    # macro families: every cross-section macro name must route to its own outcome x predictor model
    claims_doc = load_json(RESULTS / "macro_claims.json")["claims"]
    claims = {c["macro"] for c in claims_doc}
    OT = {"emergency_easy": "Easy", "emergency_very_difficult": "VeryDiff", "saved_any": "Saved",
          "formal_save": "FormalSave", "borrowed_any": "Borrowed", "formal_borrow": "FormalBorrow"}
    PT = {"mobile_money": "Mob", "digital_account": "Dig", "bank_account": "Bank",
          "digital_merchant_payment": "Merchant"}
    cs_index = {(m["outcome"], m["predictor"]): i for i, m in enumerate(cs)}
    for m in cs:
        ot, pt = OT[m["outcome"]], PT[m["predictor"]]
        if f"SfX{ot}{pt}Adj" not in claims:
            findings.append(f"G10 missing cross-section adjusted macro SfX{ot}{pt}Adj")
    for c in claims_doc:
        nm = c["macro"]
        mm = re.match(r"^SfX(Easy|VeryDiff|Saved|FormalSave|Borrowed|FormalBorrow)(Mob|Dig|Bank|Merchant)", nm)
        if not mm:
            continue
        inv_ot = {v: k for k, v in OT.items()}
        inv_pt = {v: k for k, v in PT.items()}
        if c["path"].startswith("literal:"):
            continue
        exp_i = cs_index[(inv_ot[mm.group(1)], inv_pt[mm.group(2)])]
        pm = re.match(r"^cross_section\.models\.(\d+)\.", c["path"])
        if not pm or int(pm.group(1)) != exp_i:
            findings.append(f"G10 macro family routes to wrong model: {nm} -> {c['path']}")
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
                   stdout=subprocess.DEVNULL)
    fig_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted((STUDY / "figures").glob("*.png"))}
    if fig_hashes != fig_after:
        findings.append("G10 make_figures.py regeneration changed figure bytes")
    for p in sorted((STUDY / "figures").glob("*.png")):
        q = PAPER / "figures" / p.name
        if q.is_file() and p.read_bytes() != q.read_bytes():
            findings.append(f"G10 paper figure copy differs after regeneration: {p.name}")
    # bibliography verification binding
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


# ------------------------------------------------------------------ G11 docs binding
def doc_pin_findings(docs: dict[str, str]) -> tuple[list[str], dict]:
    """G11 hardening (m9): pinned claim contexts and full token-occurrence coverage."""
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
            uncovered = [m for m in occ
                         if not any(a <= m.start() and m.end() <= b for a, b in spans)]
            info[f"{name}:{tok}"] = {"occurrences": len(occ), "uncovered": len(uncovered)}
            if uncovered:
                ctx = [text[max(0, m.start() - 24):m.end() + 24] for m in uncovered[:3]]
                findings.append(f"G11 {name}: token {tok!r} {len(uncovered)} of {len(occ)} "
                                f"occurrence(s) outside pinned claim contexts: {ctx}")
    return findings, info


def check_docs_binding():
    findings = []
    docs = {name: (STUDY / name).read_text(encoding="utf-8")
            for name in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md")
            if (STUDY / name).is_file()}
    for name in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md"):
        if name not in docs:
            findings.append(f"G11 required document missing: {name}")
    for name, toks in REQUIRED_DOC_TOKENS.items():
        text = docs.get(name, "")
        for tok in toks:
            if tok not in text:
                findings.append(f"G11 required token {tok!r} missing from {name}")
    pin_findings, pin_info = doc_pin_findings(docs)
    findings.extend(pin_findings)
    if "TODO" in docs.get("README.md", "") or "TODO" in docs.get("manuscript_kr.md", ""):
        findings.append("G11 TODO left in README.md or manuscript_kr.md")
    info = {"docs": sorted(docs), "token_coverage": pin_info}
    return findings, info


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
