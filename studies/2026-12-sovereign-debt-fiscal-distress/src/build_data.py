#!/usr/bin/env python3
"""Build the analysis tables of Study 30 from data/raw/ (offline, deterministic).

Outputs (all under data/):
  processed/panel.csv            217 economies x 2000-2023 (5,208 country-years),
                                 exact-year values, no imputation / interpolation
  processed/cross_section.csv    one row per World Bank economy (217), reference year
                                 2023: every variable is the latest available value on
                                 or before 2023 (lag recorded for headline series)
  processed/coverage.csv         217 economies with reporting-lag status for 8 headline
                                 series and composite blind-spot flags
  data_inventory.json            honest coverage / missingness / reporting-lag /
                                 quality-flag inventory, evidence notes, blocked sources

Rules: no imputation, no interpolation, no fabricated rows. Missing stays missing.
Quality flags are mutually exclusive and exhaustive (see QUALITY_RULES).
Usage: python3 src/build_data.py
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
INVENTORY = ROOT / "data" / "data_inventory.json"

WB_VARS = [
    ("DT.DOD.DECT.GN.ZS", "ext_debt_gni"),
    ("DT.DOD.DECT.CD", "ext_debt_usd"),
    ("DT.TDS.DECT.EX.ZS", "debt_service_exports"),
    ("DT.TDS.DECT.GN.ZS", "debt_service_gni"),
    ("DT.TDS.DECT.CD", "debt_service_usd"),
    ("DT.DOD.DSTC.ZS", "short_term_share"),
    ("DT.DOD.DSTC.CD", "short_term_usd"),
    ("DT.DOD.DSTC.IR.ZS", "short_term_reserves"),
    ("FI.RES.TOTL.CD", "reserves_usd"),
    ("FI.RES.TOTL.MO", "reserves_months"),
    ("FI.RES.XGLD.CD", "reserves_xgold_usd"),
    ("GC.XPN.INTP.RV.ZS", "interest_rev_pct"),
    ("SH.XPD.GHED.GD.ZS", "gov_health_gdp"),
    ("SH.XPD.CHEX.GD.ZS", "health_exp_gdp"),
    ("SH.XPD.GHED.GE.ZS", "gov_health_share_gov"),
    ("SE.XPD.TOTL.GD.ZS", "edu_gdp"),
    ("SE.XPD.TOTL.GB.ZS", "edu_share_gov"),
    ("GC.TAX.TOTL.GD.ZS", "tax_gdp"),
    ("NY.GDP.PCAP.CD", "gdp_pc_usd"),
    ("NY.GDP.MKTP.KD.ZG", "gdp_growth_wb"),
    ("FP.CPI.TOTL.ZG", "inflation_wb"),
    ("NE.TRD.GNFS.ZS", "trade_gdp"),
    ("SP.POP.GROW", "pop_growth"),
    ("SP.URB.TOTL.IN.ZS", "urban_pct"),
    ("SP.POP.65UP.TO.ZS", "pop_65plus"),
    ("SP.POP.TOTL", "population"),
]
IMF_VARS = [
    ("GGXWDG_NGDP", "gov_debt_gdp"),
    ("GGXCNL_NGDP", "fiscal_balance_gdp"),
    ("rev", "gov_rev_gdp"),
    ("exp", "gov_exp_gdp"),
    ("ie", "interest_gdp"),
    ("pb", "primary_balance_gdp"),
    ("NGDP_RPCH", "gdp_growth_imf"),
    ("PCPIPCH", "inflation_imf"),
    ("NGDPD", "gdp_usd_bn_imf"),
    ("LP", "population_mn_imf"),
    ("rltir", "bond_yield_real"),
]

HEADLINE = [
    ("ext_debt_gni", "External debt stocks, total (% of GNI)"),
    ("gov_debt_gdp", "General government gross debt (% of GDP)"),
    ("interest_gdp", "Interest paid on public debt (% of GDP)"),
    ("debt_service_exports", "Total debt service (% of exports of goods, services and primary income)"),
    ("interest_rev_pct", "Interest payments (% of revenue)"),
    ("gov_health_gdp", "Domestic general government health expenditure (% of GDP)"),
    ("edu_gdp", "Government expenditure on education, total (% of GDP)"),
    ("short_term_share", "Short-term debt (% of total external debt)"),
]
HEADLINE4 = ["ext_debt_gni", "gov_debt_gdp", "interest_gdp", "gov_health_gdp"]

REF_YEAR = 2023
PANEL_YEARS = list(range(2000, 2024))
STATUS_LABELS = ["current", "lag1_2", "stale_gt2", "never"]

# Quality rules applied to the raw values before anything is written.
# Each rule is explicit and a value is either kept or set to missing (never altered).
QUALITY_RULES = [
    {
        "id": "Q1_nonnegative_shares",
        "rule": "Ratio/share series that cannot be negative (external debt % GNI, debt service, "
                "short-term share, health/education spending shares, debt % GDP, interest % GDP, "
                "interest % revenue) are set to missing if < 0. Signed balances "
                "(fiscal_balance_gdp, primary_balance_gdp) are NOT subject to this rule.",
        "fields": ["ext_debt_gni", "debt_service_exports", "debt_service_gni", "short_term_share",
                   "short_term_reserves", "gov_health_gdp", "health_exp_gdp", "gov_health_share_gov",
                   "edu_gdp", "edu_share_gov", "gov_debt_gdp", "interest_gdp", "interest_rev_pct"],
        "applied": "set to missing",
    },
    {
        "id": "Q2_impossible_share_bounds",
        "rule": "Shares bounded by construction are set to missing if > 100: short_term_share "
                "(share of total external debt), gov_health_share_gov and edu_share_gov (share of "
                "general government expenditure), reserves_to_debt_pct is NOT bounded and is kept.",
        "fields": ["short_term_share", "gov_health_share_gov", "edu_share_gov"],
        "applied": "set to missing",
    },
    {
        "id": "Q3_impossible_tax_share",
        "rule": "Tax revenue above 200% of GDP is numerically impossible and set to missing "
                "(7 records: Somalia 2017-2023, 41,304-54,486% of GDP in the WDI extract).",
        "fields": ["tax_gdp"],
        "applied": "set to missing",
    },
]

# Extreme but possible observations are NOT removed; they carry a mutually exclusive flag.
# A record gets the first matching label (in this order); no record gets two labels.
EXTREME_RULES = [
    ("extreme_edu_gt30", "edu_gdp > 30 (% of GDP)", lambda r: r.get("edu_gdp") is not None and r["edu_gdp"] > 30),
    ("extreme_inflation_gt1000", "inflation_imf > 1000% or inflation_wb > 1000%",
     lambda r: (r.get("inflation_imf") is not None and r["inflation_imf"] > 1000)
     or (r.get("inflation_wb") is not None and r["inflation_wb"] > 1000)),
    ("extreme_shortterm_reserves_gt1000", "short_term_reserves > 1000 (% of reserves)",
     lambda r: r.get("short_term_reserves") is not None and r["short_term_reserves"] > 1000),
    ("extreme_debt_gt400", "gov_debt_gdp > 400 or ext_debt_gni > 400 (% of GDP/GNI)",
     lambda r: (r.get("gov_debt_gdp") is not None and r["gov_debt_gdp"] > 400)
     or (r.get("ext_debt_gni") is not None and r["ext_debt_gni"] > 400)),
    ("extreme_growth_abs_gt50", "|gdp_growth_imf| > 50% or |gdp_growth_wb| > 50%",
     lambda r: (r.get("gdp_growth_imf") is not None and abs(r["gdp_growth_imf"]) > 50)
     or (r.get("gdp_growth_wb") is not None and abs(r["gdp_growth_wb"]) > 50)),
]
NO_EXTREME = "none"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _num(x):
    if x is None:
        return ""
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return ""
    return x


def load_countries() -> dict:
    recs = json.loads((RAW / "wb" / "country_metadata.json").read_text(encoding="utf-8"))[1]
    out = {}
    for r in recs:
        if r["region"]["id"] == "NA" or r["incomeLevel"]["id"] == "NA":
            continue
        out[r["id"]] = {
            "iso3": r["id"], "country": r["name"].strip(),
            "region": r["region"]["value"].strip(),
            "income_group": r["incomeLevel"]["value"].strip(),
        }
    return out


def load_wb() -> dict:
    data: dict = collections.defaultdict(dict)
    for code, var in WB_VARS:
        payload = json.loads((RAW / "wb" / f"{code}.json").read_text(encoding="utf-8"))
        for r in payload[1] or []:
            iso = r.get("countryiso3code")
            if not iso or r.get("value") is None:
                continue
            y = int(r["date"])
            if 2000 <= y <= 2024:
                data[(iso, y)][var] = float(r["value"])
    return data


def load_imf() -> dict:
    data: dict = collections.defaultdict(dict)
    for code, var in IMF_VARS:
        payload = json.loads((RAW / "imf" / f"{code}.json").read_text(encoding="utf-8"))
        vals = payload["values"][code]
        for iso, years in vals.items():
            for y, v in years.items():
                if v is None:
                    continue
                yi = int(y)
                if 2000 <= yi <= 2024:
                    data[(iso, yi)][var] = float(v)
    return data


def clean_record(rec: dict) -> dict:
    """Apply QUALITY_RULES (set impossible values to missing; never alter)."""
    out = dict(rec)
    nonneg = set(QUALITY_RULES[0]["fields"])
    for f in nonneg:
        if out.get(f) is not None and out[f] < 0:
            out[f] = None
    bounded = set(QUALITY_RULES[1]["fields"])
    for f in bounded:
        if out.get(f) is not None and out[f] > 100:
            out[f] = None
    if out.get("tax_gdp") is not None and out["tax_gdp"] > 200:
        out["tax_gdp"] = None
    # derived variables
    ed = out.get("ext_debt_usd")
    rs = out.get("reserves_usd")
    out["reserves_to_debt_pct"] = (100.0 * rs / ed) if (ed is not None and rs is not None and ed > 0) else None
    d = out.get("gov_debt_gdp")
    it = out.get("interest_gdp")
    out["effective_rate_pct"] = (100.0 * it / d) if (d is not None and it is not None and d > 0) else None
    g = out.get("gdp_growth_imf")
    inf = out.get("inflation_imf")
    out["nominal_growth_pct"] = (100.0 * ((1.0 + g / 100.0) * (1.0 + inf / 100.0) - 1.0)
                                 if (g is not None and inf is not None) else None)
    er = out.get("effective_rate_pct")
    ng = out.get("nominal_growth_pct")
    out["r_minus_g"] = (er - ng) if (er is not None and ng is not None) else None
    gh = out.get("gov_health_gdp")
    edu = out.get("edu_gdp")
    out["social_spend_gdp"] = (gh + edu) if (gh is not None and edu is not None) else None
    he = out.get("health_exp_gdp")
    out["public_health_share"] = (100.0 * gh / he) if (gh is not None and he is not None and he > 0) else None
    pc = out.get("gdp_pc_usd")
    out["log_gdp_pc"] = math.log(pc) if (pc is not None and pc > 0) else None
    pop = out.get("population")
    out["log_pop"] = math.log(pop) if (pop is not None and pop > 0) else None
    return out


def quality_removed_counts(wb: dict, imf: dict, countries: dict) -> dict:
    """Count raw values removed by each quality rule (documented in the inventory)."""
    counts = {r["id"]: 0 for r in QUALITY_RULES}
    examples = []
    nonneg = set(QUALITY_RULES[0]["fields"])
    bounded = set(QUALITY_RULES[1]["fields"])
    keys = sorted(set(wb.keys()) | set(imf.keys()))
    for key in keys:
        iso, y = key
        if y not in PANEL_YEARS or iso not in countries:
            continue
        rec = {}
        rec.update(wb.get(key, {}))
        rec.update(imf.get(key, {}))
        for f in nonneg:
            if rec.get(f) is not None and rec[f] < 0:
                counts["Q1_nonnegative_shares"] += 1
                examples.append((iso, y, f, rec[f], "Q1"))
        for f in bounded:
            if rec.get(f) is not None and rec[f] > 100:
                counts["Q2_impossible_share_bounds"] += 1
                examples.append((iso, y, f, rec[f], "Q2"))
        if rec.get("tax_gdp") is not None and rec["tax_gdp"] > 200:
            counts["Q3_impossible_tax_share"] += 1
            examples.append((iso, y, "tax_gdp", rec["tax_gdp"], "Q3"))
    return {"counts": counts, "examples": examples[:20]}


def extreme_label(rec: dict) -> str:
    for label, _desc, fn in EXTREME_RULES:
        if fn(rec):
            return label
    return NO_EXTREME


def panel_columns() -> list[str]:
    base = ["iso3", "country", "region", "income_group", "year"]
    wb = [v for _, v in WB_VARS]
    imf = [v for _, v in IMF_VARS]
    derived = ["reserves_to_debt_pct", "effective_rate_pct", "nominal_growth_pct", "r_minus_g",
               "social_spend_gdp", "public_health_share", "log_gdp_pc", "log_pop", "extreme_flag"]
    return base + wb + imf + derived


def build_panel(countries: dict, wb: dict, imf: dict) -> list[dict]:
    rows = []
    for iso in sorted(countries):
        meta = countries[iso]
        for y in PANEL_YEARS:
            rec = {}
            rec.update(wb.get((iso, y), {}))
            rec.update(imf.get((iso, y), {}))
            rec = clean_record(rec)
            rec["extreme_flag"] = extreme_label(rec)
            row = {"iso3": iso, "country": meta["country"], "region": meta["region"],
                   "income_group": meta["income_group"], "year": y}
            for k in panel_columns()[5:]:
                row[k] = rec.get(k)
            rows.append(row)
    return rows


def build_cross_section_and_coverage(panel: list[dict], countries: dict) -> tuple[list[dict], list[dict], dict]:
    by_iso: dict = collections.defaultdict(dict)
    for r in panel:
        by_iso[r["iso3"]][r["year"]] = r
    vars_all = panel_columns()[5:-1]  # exclude extreme_flag
    xs_rows = []
    cov_rows = []
    for iso in sorted(countries):
        meta = countries[iso]
        yrs = by_iso[iso]
        xs = {"iso3": iso, "country": meta["country"], "region": meta["region"],
              "income_group": meta["income_group"]}
        for v in vars_all:
            val = None
            sy = None
            for y in range(REF_YEAR, 1999, -1):
                r = yrs.get(y)
                if r is not None and r.get(v) is not None:
                    val = r[v]
                    sy = y
                    break
            xs[v] = val
            if v in HEADLINE4 or v == "debt_service_exports" or v == "interest_rev_pct" or v == "edu_gdp" or v == "short_term_share":
                xs[f"{v}_year"] = sy
        # exact 2023 population for weighting (fallback latest)
        pop23 = yrs.get(2023, {}).get("population")
        xs["population_ref"] = pop23 if pop23 is not None else xs.get("population")
        xs["extreme_flag"] = extreme_label(xs)
        xs_rows.append(xs)

        cov = {"iso3": iso, "country": meta["country"], "region": meta["region"],
               "income_group": meta["income_group"], "population_ref": xs["population_ref"]}
        for h, _ in HEADLINE:
            last_year = None
            for y in range(REF_YEAR, 1999, -1):
                r = yrs.get(y)
                if r is not None and r.get(h) is not None:
                    last_year = y
                    break
            lag = (REF_YEAR - last_year) if last_year is not None else None
            if lag is None:
                status = "never"
            elif lag == 0:
                status = "current"
            elif lag <= 2:
                status = "lag1_2"
            else:
                status = "stale_gt2"
            cov[f"{h}_last_year"] = last_year
            cov[f"{h}_lag"] = lag
            cov[f"{h}_status"] = status
        cov["headline4_complete"] = all(cov[f"{h}_status"] != "never" for h in HEADLINE4)
        cov["headline4_current"] = all(cov[f"{h}_status"] == "current" for h in HEADLINE4)
        cov["missing_headline4"] = not cov["headline4_complete"]
        cov_rows.append(cov)

    # summary statistics
    stats = {}
    for h, label in HEADLINE:
        lags = [c[f"{h}_lag"] for c in cov_rows if c[f"{h}_lag"] is not None]
        cnt = collections.Counter(c[f"{h}_status"] for c in cov_rows)
        stats[h] = {
            "label": label,
            "n_economies": len(cov_rows),
            "n_present": len(lags),
            "n_current": cnt.get("current", 0),
            "n_lag1_2": cnt.get("lag1_2", 0),
            "n_lag_gt0": len(lags) - cnt.get("current", 0),
            "n_lag_gt2": cnt.get("stale_gt2", 0),
            "n_never": cnt.get("never", 0),
            "max_lag": max(lags) if lags else None,
            "median_lag": (sorted(lags)[len(lags) // 2] if len(lags) % 2 == 1
                           else (sorted(lags)[len(lags) // 2 - 1] + sorted(lags)[len(lags) // 2]) / 2.0) if lags else None,
            "check_partition": sum(cnt.get(s, 0) for s in STATUS_LABELS) == len(cov_rows),
        }
    world_pop = sum(c["population_ref"] or 0.0 for c in cov_rows)
    comp = {}
    for key in ("headline4_complete", "headline4_current"):
        have = [c for c in cov_rows if c[key]]
        miss = [c for c in cov_rows if not c[key]]
        comp[key] = {
            "n_have": len(have), "n_miss": len(miss),
            "n_economies": len(cov_rows),
            "pct_have": 100.0 * len(have) / len(cov_rows),
            "pct_miss": 100.0 * len(miss) / len(cov_rows),
            "pop_have": sum(c["population_ref"] or 0.0 for c in have),
            "pop_miss": sum(c["population_ref"] or 0.0 for c in miss),
            "pop_miss_share_pct": 100.0 * sum(c["population_ref"] or 0.0 for c in miss) / world_pop if world_pop else None,
            "pop_have_share_pct": 100.0 * sum(c["population_ref"] or 0.0 for c in have) / world_pop if world_pop else None,
        }
    # by income group and region
    def breakdown(field: str):
        groups = sorted({c[field] for c in cov_rows})
        outd = {}
        for g in groups:
            rows = [c for c in cov_rows if c[field] == g]
            pop = sum(c["population_ref"] or 0.0 for c in rows)
            have = [c for c in rows if c["headline4_complete"]]
            curr = [c for c in rows if c["headline4_current"]]
            outd[g] = {"n": len(rows), "n_complete": len(have), "pct_complete": 100.0 * len(have) / len(rows),
                       "n_current": len(curr), "pct_current": 100.0 * len(curr) / len(rows),
                       "population": pop,
                       "pop_share_world_pct": 100.0 * pop / world_pop if world_pop else None,
                       "pct_of_group_pop_complete": 100.0 * sum(c["population_ref"] or 0.0 for c in have) / pop if pop else None}
        return outd
    breakdowns = {"by_income_group": breakdown("income_group"), "by_region": breakdown("region")}

    # largest economies missing any headline4
    miss_sorted = sorted([c for c in cov_rows if not c["headline4_complete"]],
                         key=lambda c: -(c["population_ref"] or 0.0))
    largest_missing = [{"iso3": c["iso3"], "country": c["country"], "income_group": c["income_group"],
                        "population": c["population_ref"],
                        "missing": [h for h in HEADLINE4 if c[f"{h}_status"] == "never"]}
                       for c in miss_sorted[:10]]
    # pattern of missing series among economies missing any headline4 series
    pat = collections.Counter()
    for c in cov_rows:
        miss = tuple(h for h in HEADLINE4 if c[f"{h}_status"] == "never")
        if miss:
            pat["+".join(miss)] += 1
    pat_rows = [{"pattern": k, "n": v} for k, v in sorted(pat.items(), key=lambda kv: -kv[1])]
    summary = {"per_indicator": stats, "composites": comp, "breakdowns": breakdowns,
               "world_population": world_pop, "largest_missing_headline4": largest_missing,
               "missing_patterns": pat_rows,
               "status_partition_ok": all(stats[h]["check_partition"] for h, _ in HEADLINE)}
    return xs_rows, cov_rows, summary


def write_csv(path: Path, rows: list[dict], cols: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _num(r.get(k)) for k in cols})


def main() -> None:
    countries = load_countries()
    wb = load_wb()
    imf = load_imf()
    panel = build_panel(countries, wb, imf)
    xs_rows, cov_rows, cov_summary = build_cross_section_and_coverage(panel, countries)

    panel_cols = panel_columns()
    xs_cols = list(xs_rows[0].keys())
    cov_cols = list(cov_rows[0].keys())
    write_csv(OUT / "panel.csv", panel, panel_cols)
    write_csv(OUT / "cross_section.csv", xs_rows, xs_cols)
    write_csv(OUT / "coverage.csv", cov_rows, cov_cols)

    # ---- inventory ----
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    ext = collections.Counter(r["extreme_flag"] for r in panel)
    # exact-year coverage per variable (number of economies with a value in each year)
    year_counts = {}
    for v in panel_cols[5:-1]:
        year_counts[v] = {str(y): sum(1 for r in panel if r["year"] == y and r.get(v) is not None)
                          for y in PANEL_YEARS}
    xs_counts = {}
    for v in xs_cols:
        if v.endswith("_year") or v in ("iso3", "country", "region", "income_group", "extreme_flag"):
            continue
        xs_counts[v] = sum(1 for r in xs_rows if r.get(v) is not None)

    inv = {
        "study": "S30 sovereign-debt-fiscal-distress",
        "raw_manifest_sha256": _sha256(ROOT / "data" / "manifest.json"),
        "raw_sources": len(manifest["sources"]),
        "raw_bytes": sum(s["bytes"] for s in manifest["sources"]),
        "probed_failures": manifest.get("probed_failures", []),
        "analysis_population": {
            "n_economies": len(countries),
            "income_groups": dict(collections.Counter(c["income_group"] for c in countries.values())),
            "regions": dict(collections.Counter(c["region"] for c in countries.values())),
        },
        "panel": {"years": [PANEL_YEARS[0], PANEL_YEARS[-1]], "n_rows": len(panel),
                  "n_economies": len(countries), "n_vars": len(panel_cols) - 5},
        "reference_year": REF_YEAR,
        "reference_year_choice": "2023 is the latest year in which every headline series is broadly "
                                 "populated (2024 health-spending values exist for only 7 of 217 economies, "
                                 "education for 111, and IMF WEO 2024 is an estimate year); 2024 values are "
                                 "kept in raw but excluded from the cross-section and panel.",
        "cross_section_n": xs_counts,
        "year_coverage": year_counts,
        "coverage": cov_summary,
        "quality_rules": QUALITY_RULES,
        "quality_removed": quality_removed_counts(wb, imf, countries),
        "extreme_flag_rule": {
            "definition": "mutually exclusive, first match in the listed order; 'none' if no rule matches",
            "order": [{"label": l, "rule": d} for l, d, _ in EXTREME_RULES] + [{"label": NO_EXTREME, "rule": "no rule matched"}],
            "panel_counts": dict(ext),
            "panel_total_check": sum(ext.values()) == len(panel),
        },
        "variable_notes": {
            "ext_debt_gni": "World Bank WDI/IDS DT.DOD.DECT.GN.ZS (external debt stocks, total, % of GNI)",
            "debt_service_exports": "World Bank WDI/IDS DT.TDS.DECT.EX.ZS (total debt service, % of exports of goods, services and primary income)",
            "short_term_share": "World Bank WDI/IDS DT.DOD.DSTC.ZS (short-term debt, % of total external debt)",
            "short_term_reserves": "World Bank WDI/IDS DT.DOD.DSTC.IR.ZS (short-term debt, % of total reserves)",
            "reserves_usd": "World Bank WDI FI.RES.TOTL.CD (total reserves including gold, current US$)",
            "interest_rev_pct": "World Bank WDI GC.XPN.INTP.RV.ZS (interest payments, % of revenue)",
            "gov_health_gdp": "World Bank WDI SH.XPD.GHED.GD.ZS (domestic general government health expenditure, % of GDP; WHO GHED)",
            "edu_gdp": "World Bank WDI SE.XPD.TOTL.GD.ZS (government expenditure on education, total, % of GDP; UNESCO UIS)",
            "gov_debt_gdp": "IMF DataMapper GGXWDG_NGDP (general government gross debt, % of GDP; WEO 2000-2023 only)",
            "fiscal_balance_gdp": "IMF DataMapper GGXCNL_NGDP (general government net lending/borrowing, % of GDP)",
            "interest_gdp": "IMF DataMapper ie (interest paid on public debt, % of GDP)",
            "primary_balance_gdp": "IMF DataMapper pb (government primary balance, % of GDP)",
            "gov_rev_gdp": "IMF DataMapper rev (government revenue, % of GDP)",
            "gov_exp_gdp": "IMF DataMapper exp (government expenditure, % of GDP)",
            "gdp_growth_imf": "IMF DataMapper NGDP_RPCH (real GDP growth, annual %)",
            "inflation_imf": "IMF DataMapper PCPIPCH (inflation, average consumer prices, annual %)",
            "bond_yield_real": "IMF DataMapper rltir (real long-term government bond yield, %); sparse: 51 economies in 2023",
            "reserves_to_debt_pct": "derived: 100 * reserves_usd / ext_debt_usd (reserves as % of external debt stock)",
            "effective_rate_pct": "derived: 100 * interest_gdp / gov_debt_gdp (effective nominal interest rate on gross public debt, %)",
            "nominal_growth_pct": "derived: 100 * ((1 + gdp_growth_imf/100) * (1 + inflation_imf/100) - 1)",
            "r_minus_g": "derived: effective_rate_pct - nominal_growth_pct (interest-growth differential, pp)",
            "social_spend_gdp": "derived: gov_health_gdp + edu_gdp (sum only when both observed)",
            "public_health_share": "derived: 100 * gov_health_gdp / health_exp_gdp",
        },
        "metrics": {
            "n_economies": len(countries),
            "n_panel_rows": len(panel),
            "n_headline_series": len(HEADLINE),
            "n_headline4_complete": cov_summary["composites"]["headline4_complete"]["n_have"],
            "n_headline4_current": cov_summary["composites"]["headline4_current"]["n_have"],
        },
    }
    INVENTORY.write_text(json.dumps(inv, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")
    print(f"panel {len(panel)} rows; cross-section {len(xs_rows)}; coverage {len(cov_rows)}")
    print("headline4 complete:", cov_summary["composites"]["headline4_complete"]["n_have"],
          "current:", cov_summary["composites"]["headline4_current"]["n_have"])
    for h, _ in HEADLINE:
        s = cov_summary["per_indicator"][h]
        print(f"  {h:22s} present {s['n_present']:3d} current {s['n_current']:3d} lag>0 {s['n_lag_gt0']:3d} "
              f"lag>2 {s['n_lag_gt2']:3d} max_lag {s['max_lag']} never {s['n_never']:3d}")
    print("extreme flags:", dict(ext))


if __name__ == "__main__":
    main()
