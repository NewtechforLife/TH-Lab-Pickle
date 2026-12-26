#!/usr/bin/env python3
"""Build the processed tables of Study 33 (S33) from the raw public files.

Outputs (all deterministic, no timestamps):
  data/processed/panel.csv              economy x year (2000-2023) analysis panel
  data/processed/cross_section.csv      2022 cross-section, one row per real economy (217)
  data/processed/economy_coverage.csv   economy-level innovation-data availability summary
  data/processed/coverage_lag.csv       long economy x series latest-year / lag table
  data/processed/owid_crosscheck.csv    OWID mirror vs WDI value comparison (secondary check)
  data/data_inventory.json              rules, counts and variable definitions

Key explicit rules (also written to data_inventory.json):
  * Real economies = World Bank economies with a geographic region (217 in the metadata).
  * WDI bound rules only set impossible values to missing, never alter a value:
    percent shares outside [0, 100], non-negative series below 0, positive-only series
    at or below 0. Rates that may legitimately exceed 100 (tertiary enrolment % gross,
    trade % of GDP, education expense % of GDP, investment % of GDP) are bounded below
    at 0 only.
  * Derived variables (all defined only when their inputs are non-missing; no imputation):
    log_gdp_pc, log_pop, gdp_total = gdp_pc * pop_total,
    rd_usd = rd_gdp/100 * gdp_total, researchers_n = researchers_pm * pop_total / 1e6,
    patents_total = patents_res + patents_nonres,
    patents_pm = 1e6 * patents_res / pop_total,
    patents_total_pm = 1e6 * patents_total / pop_total,
    articles_pm = 1e6 * journal_articles / pop_total,
    ip_receipts_pc = ip_receipts / pop_total, ip_payments_pc = ip_payments / pop_total,
    ip_receipts_gdp = 100 * ip_receipts / gdp_total,
    ip_payments_gdp = 100 * ip_payments / gdp_total,
    growth10 = 100 * ((gdp_pc_t / gdp_pc_{t-10}) ** (1/10) - 1),
    growth20 = 100 * ((gdp_pc_t / gdp_pc_{t-20}) ** (1/20) - 1),
    using bounded base-year gdp_pc values from the raw 1995-2024 window.
  * Coverage/reporting lag: 2024 minus the latest year with a non-missing raw value in
    1995-2024. status: current = 0, lag1_2 = 1-2, stale_gt2 > 2, never = no observation.
  * OWID cross-check: the three OWID grapher CSV mirrors are compared with the bounded
    WDI value for every overlapping (iso3, year); they never enter an estimate.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
INVENTORY = ROOT / "data" / "data_inventory.json"
MANIFEST = ROOT / "data" / "manifest.json"

REF_YEAR = 2022
LAG_REF_YEAR = 2024
PANEL_YEARS = list(range(2000, 2024))       # 2000-2023
COVERAGE_YEARS = list(range(1995, 2025))    # raw availability 1995-2024
GROWTH_SPANS = {"growth10": 10, "growth20": 20}

# WDI code -> (processed name, bound type)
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
CORE_INNOVATION_2022 = ["rd_gdp", "researchers_pm", "patents_res", "journal_articles",
                        "high_tech_exports", "log_gdp_pc", "tertiary_enroll", "investment",
                        "internet_users", "trade_openness"]
CORE_SERIES = ["WDI:GB.XPD.RSDV.GD.ZS", "WDI:SP.POP.SCIE.RD.P6", "WDI:IP.PAT.RESD",
               "WDI:IP.JRN.ARTC.SC", "WDI:TX.VAL.TECH.MF.ZS"]

# OWID mirror slug -> processed WDI variable it mirrors
OWID_MIRRORS = {
    "research-spending-gdp": "rd_gdp",
    "researchers-in-rd-per-million-people": "researchers_pm",
    "scientific-and-technical-journal-articles": "journal_articles",
}
OWID_WDI_CODE = {v[0]: k for k, v in WDI_FIELDS.items()}

EXTREME_THRESHOLDS = {
    "gdp_growth": [["abs>", 30.0]],
    "growth10": [["abs>", 15.0]],
    "growth20": [["abs>", 10.0]],
    "rd_gdp": [[">", 10.0]],
    "researchers_pm": [[">", 10000.0]],
    "patents_pm": [[">", 5000.0]],
    "articles_pm": [[">", 5000.0]],
    "high_tech_exports": [[">", 80.0]],
    "ip_payments_gdp": [[">", 5.0]],
    "ip_receipts_gdp": [[">", 5.0]],
    "investment": [[">", 50.0]],
    "trade_openness": [[">", 300.0]],
    "tertiary_enroll": [[">", 120.0]],
    "manuf_va": [[">", 45.0]],
    "med_high_tech_va": [[">", 90.0]],
    "gdp_pc": [[">", 100000.0]],
    "edu_expense": [[">", 15.0]],
    "industry_va": [[">", 70.0]],
}


def _num(x):
    """Parse a raw value as float or None. 0.0 is a valid value (L-224)."""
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


def load_countries() -> tuple[dict, set]:
    payload = json.loads((RAW / "wb" / "country_metadata.json").read_text(encoding="utf-8"))
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
    meta = {}
    for r in rows:
        rid = (r.get("region") or {}).get("id")
        if rid in (None, "NA"):
            continue
        meta[r["id"]] = {
            "iso3": r["id"], "country": r["name"],
            "region": (r.get("region") or {}).get("value") or "NA",
            "income_group": (r.get("incomeLevel") or {}).get("value") or "NA",
        }
    return meta, set(meta)


def load_wdi_raw() -> dict:
    """Return {code: {(iso3, year): value}} for real WB economies (raw, no bounds)."""
    out = {}
    for code in WDI_FIELDS:
        payload = json.loads((RAW / "wb" / f"{code}.json").read_text(encoding="utf-8"))
        recs = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        d = {}
        for r in recs:
            iso = r.get("countryiso3code")
            val = _num(r.get("value"))
            if iso and val is not None:
                d[(iso, int(r["date"]))] = val
        out[code] = d
    return out


def apply_bound(value, bound: str):
    if value is None:
        return None, False
    if bound == "percent":
        if value < 0.0 or value > 100.0:
            return None, True
    elif bound == "nonneg":
        if value < 0.0:
            return None, True
    elif bound == "positive":
        if value <= 0.0:
            return None, True
    return value, False


def load_owid_crosscheck(real: set[str], wdi: dict, bounded: dict) -> tuple[list[dict], dict]:
    rows_out = []
    summary = {}
    for slug, var in OWID_MIRRORS.items():
        text = (RAW / "owid" / f"{slug}.csv").read_text(encoding="utf-8")
        rdr = csv.DictReader(text.splitlines())
        col = [c for c in (rdr.fieldnames or []) if c not in ("Entity", "Code", "Year")]
        if len(col) != 1:
            raise RuntimeError(f"OWID {slug}: unexpected columns {rdr.fieldnames}")
        colname = col[0]
        owid = {}
        for r in rdr:
            code = (r.get("Code") or "").strip()
            if code not in real:
                continue
            try:
                yr = int(r["Year"])
            except (TypeError, ValueError):
                continue
            v = _num(r.get(colname))
            if v is not None:
                owid[(code, yr)] = v
        code = OWID_WDI_CODE[var]
        wdi_keys = {k for k, v in wdi[code].items()
                    if k[0] in real and k[1] in COVERAGE_YEARS and v is not None}
        overlap = sorted(set(owid) & wdi_keys)
        n_exact = 0
        n_within_1e4 = 0
        n_rel_gt_1pct = 0
        max_abs = 0.0
        max_rel = 0.0
        worst = None
        for k in overlap:
            a = bounded[code].get(k)        # bounded WDI value (None when bound-removed)
            b = owid[k]
            if a is None:
                continue
            diff = abs(a - b)
            rel = diff / max(abs(a), 1e-12)
            if diff < 1e-9:
                n_exact += 1
            if diff <= 1e-4 * max(1.0, abs(a)):
                n_within_1e4 += 1
            if rel > 0.01 and diff > 1e-6:
                n_rel_gt_1pct += 1
            if diff > max_abs:
                max_abs, worst = diff, (k, a, b)
            if rel > max_rel and diff > 1e-6:
                max_rel = rel
        rows_out.append({
            "series": var, "wdi_code": code, "owid_slug": slug,
            "n_owid_records": len(owid), "n_wdi_records": len(wdi_keys),
            "n_overlap": len(overlap),
            "n_overlap_wdi_bounded_present": sum(1 for k in overlap if bounded[code].get(k) is not None),
            "n_exact": n_exact, "n_within_tol": n_within_1e4,
            "n_rel_gt_1pct": n_rel_gt_1pct,
            "max_abs_diff": max_abs,
            "worst_overlap_iso3": worst[0][0] if worst else "",
            "worst_overlap_year": worst[0][1] if worst else "",
            "worst_wdi": worst[1] if worst else "",
            "worst_owid": worst[2] if worst else "",
            "owid_only": len(set(owid) - wdi_keys),
            "wdi_only": len(wdi_keys - set(owid)),
        })
        summary[var] = {
            "owid_slug": slug, "n_overlap": len(overlap), "n_exact": n_exact,
            "n_within_tol": n_within_1e4, "n_rel_gt_1pct": n_rel_gt_1pct,
            "max_abs_diff": max_abs,
        }
    return rows_out, summary


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    econ_meta, real = load_countries()
    wdi = load_wdi_raw()

    bounded = {}
    wdi_bounds_removed = defaultdict(int)
    for code, (name, bound) in WDI_FIELDS.items():
        d = {}
        for k, v in wdi[code].items():
            if k[0] not in real or k[1] not in COVERAGE_YEARS:
                continue
            bv, removed = apply_bound(v, bound)
            if removed:
                wdi_bounds_removed[name] += 1
            if bv is not None:
                d[k] = bv
        bounded[code] = d

    def get(code: str, iso: str, year: int):
        return bounded[code].get((iso, year))

    counts = defaultdict(int)
    counts["real_economies"] = len(real)

    # ---------------- panel: real economy x 2000-2023 ----------------
    panel = []
    for iso in sorted(real):
        m = econ_meta[iso]
        for year in PANEL_YEARS:
            rec = {
                "iso3": iso, "country": m["country"], "region": m["region"],
                "income_group": m["income_group"], "year": year,
            }
            for code, (name, _bound) in WDI_FIELDS.items():
                rec[name] = get(code, iso, year)
            gp = rec.get("gdp_pc")
            pop = rec.get("pop_total")
            rec["log_gdp_pc"] = math.log(gp) if gp is not None and gp > 0 else None
            rec["log_pop"] = math.log(pop) if pop is not None and pop > 0 else None
            rec["gdp_total"] = gp * pop if (gp is not None and pop is not None) else None
            gt = rec.get("gdp_total")
            rec["rd_usd"] = (rec["rd_gdp"] / 100.0 * gt
                             if rec.get("rd_gdp") is not None and gt is not None else None)
            rec["researchers_n"] = (rec["researchers_pm"] * pop / 1e6
                                    if rec.get("researchers_pm") is not None and pop is not None
                                    else None)
            if rec.get("patents_res") is not None and rec.get("patents_nonres") is not None:
                rec["patents_total"] = rec["patents_res"] + rec["patents_nonres"]
            else:
                rec["patents_total"] = None
            rec["patents_pm"] = (1e6 * rec["patents_res"] / pop
                                 if rec.get("patents_res") is not None and pop is not None
                                 and pop > 0 else None)
            rec["patents_total_pm"] = (1e6 * rec["patents_total"] / pop
                                       if rec.get("patents_total") is not None and pop is not None
                                       and pop > 0 else None)
            rec["articles_pm"] = (1e6 * rec["journal_articles"] / pop
                                  if rec.get("journal_articles") is not None and pop is not None
                                  and pop > 0 else None)
            rec["ip_receipts_pc"] = (rec["ip_receipts"] / pop
                                     if rec.get("ip_receipts") is not None and pop is not None
                                     and pop > 0 else None)
            rec["ip_payments_pc"] = (rec["ip_payments"] / pop
                                     if rec.get("ip_payments") is not None and pop is not None
                                     and pop > 0 else None)
            rec["ip_receipts_gdp"] = (100.0 * rec["ip_receipts"] / gt
                                      if rec.get("ip_receipts") is not None and gt is not None
                                      and gt > 0 else None)
            rec["ip_payments_gdp"] = (100.0 * rec["ip_payments"] / gt
                                      if rec.get("ip_payments") is not None and gt is not None
                                      and gt > 0 else None)
            for gname, span in GROWTH_SPANS.items():
                prev = get("NY.GDP.PCAP.KD", iso, year - span)
                if gp is not None and gp > 0 and prev is not None and prev > 0:
                    rec[gname] = 100.0 * ((gp / prev) ** (1.0 / span) - 1.0)
                else:
                    rec[gname] = None
            panel.append(rec)

    # ---------------- cross-section 2022 ----------------
    xs = sorted([r for r in panel if r["year"] == REF_YEAR], key=lambda r: r["iso3"])

    # ---------------- coverage_lag and economy_coverage ----------------
    lag_rows = []
    econ_cover = []
    series_defs = [("WDI:" + code, code) for code in WDI_FIELDS]
    for iso in sorted(real):
        m = econ_meta[iso]
        pop24 = wdi["SP.POP.TOTL"].get((iso, 2024))
        if pop24 is None:
            pop24 = wdi["SP.POP.TOTL"].get((iso, 2023))
        row = {
            "iso3": iso, "country": m["country"], "region": m["region"],
            "income_group": m["income_group"], "pop_2024": pop24,
        }
        n_cur, n_stale, n_never = 0, 0, 0
        latest_by_series = {}
        for series_name, code in series_defs:
            obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
            if obs:
                ly = max(obs)
                lag = LAG_REF_YEAR - ly
                status = "current" if lag == 0 else ("lag1_2" if lag <= 2 else "stale_gt2")
            else:
                ly, lag, status = None, -1, "never"
            latest_by_series[series_name] = ly
            if status == "current":
                n_cur += 1
            elif status in ("stale_gt2", "never"):
                n_stale += 1
            if status == "never":
                n_never += 1
            lag_rows.append({
                "iso3": iso, "country": m["country"], "region": m["region"],
                "income_group": m["income_group"], "series": series_name,
                "latest_year": ly if ly is not None else "", "lag_years": lag, "status": status,
            })
        r22 = next(r for r in xs if r["iso3"] == iso)
        row.update({
            "n_series_current": n_cur, "n_series_stale_or_never": n_stale,
            "n_series_never": n_never,
            "latest_rd_year": latest_by_series.get("WDI:GB.XPD.RSDV.GD.ZS"),
            "latest_researchers_year": latest_by_series.get("WDI:SP.POP.SCIE.RD.P6"),
            "latest_patents_year": latest_by_series.get("WDI:IP.PAT.RESD"),
            "latest_articles_year": latest_by_series.get("WDI:IP.JRN.ARTC.SC"),
            "latest_high_tech_year": latest_by_series.get("WDI:TX.VAL.TECH.MF.ZS"),
            "latest_ip_receipts_year": latest_by_series.get("WDI:BX.GSR.ROYL.CD"),
            "has_rd_2024": latest_by_series.get("WDI:GB.XPD.RSDV.GD.ZS") == 2024,
            "has_rd_2023": latest_by_series.get("WDI:GB.XPD.RSDV.GD.ZS") == 2023,
            "has_researchers_2024": latest_by_series.get("WDI:SP.POP.SCIE.RD.P6") == 2024,
            "has_hightech_2024": latest_by_series.get("WDI:TX.VAL.TECH.MF.ZS") == 2024,
            "has_patents_2024": latest_by_series.get("WDI:IP.PAT.RESD") == 2024,
            "has_articles_2023": latest_by_series.get("WDI:IP.JRN.ARTC.SC") == 2023,
            "has_rd_2022": r22.get("rd_gdp") is not None,
            "has_researchers_2022": r22.get("researchers_pm") is not None,
            "has_high_tech_2022": r22.get("high_tech_exports") is not None,
            "has_core_innovation_2022": all(r22.get(c) is not None for c in CORE_INNOVATION_2022),
        })
        econ_cover.append(row)

    # ---------------- coverage by year (bounded presence per WDI series) ----------------
    cov_year_rows = []
    for code, (name, _bound) in WDI_FIELDS.items():
        for y in COVERAGE_YEARS:
            n_present = sum(1 for iso in real if (iso, y) in bounded[code])
            cov_year_rows.append({"series": "WDI:" + code, "variable": name, "year": y,
                                  "n_present": n_present})

    # ---------------- OWID cross-check ----------------
    owid_rows, owid_summary = load_owid_crosscheck(real, wdi, bounded)

    # ---------------- write CSVs ----------------
    def write_csv(name: str, rows: list[dict], cols: list[str]) -> None:
        path = OUT / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in cols})

    panel_cols = ["iso3", "country", "region", "income_group", "year"] + WDI_NAMES + DERIVED_NAMES
    write_csv("panel.csv", panel, panel_cols)
    write_csv("cross_section.csv", xs, panel_cols)
    write_csv("coverage_lag.csv", lag_rows,
              ["iso3", "country", "region", "income_group", "series",
               "latest_year", "lag_years", "status"])
    write_csv("economy_coverage.csv", econ_cover, [
        "iso3", "country", "region", "income_group", "pop_2024",
        "n_series_current", "n_series_stale_or_never", "n_series_never",
        "latest_rd_year", "latest_researchers_year", "latest_patents_year",
        "latest_articles_year", "latest_high_tech_year", "latest_ip_receipts_year",
        "has_rd_2024", "has_rd_2023", "has_researchers_2024", "has_hightech_2024",
        "has_patents_2024", "has_articles_2023", "has_rd_2022", "has_researchers_2022",
        "has_high_tech_2022", "has_core_innovation_2022",
    ])
    write_csv("owid_crosscheck.csv", owid_rows, [
        "series", "wdi_code", "owid_slug", "n_owid_records", "n_wdi_records", "n_overlap",
        "n_overlap_wdi_bounded_present", "n_exact", "n_within_tol", "n_rel_gt_1pct",
        "max_abs_diff", "worst_overlap_iso3", "worst_overlap_year", "worst_wdi", "worst_owid",
        "owid_only", "wdi_only",
    ])
    write_csv("coverage_by_year.csv", cov_year_rows, ["series", "variable", "year", "n_present"])

    # ---------------- variable definitions ----------------
    idefs = json.loads((RAW / "wb" / "indicator_definitions.json").read_text(encoding="utf-8"))
    variable_defs = {}
    for code, (name, bound) in WDI_FIELDS.items():
        rec = idefs.get(code, {})
        variable_defs[name] = {
            "series": code, "name": rec.get("name"), "definition": rec.get("sourceNote"),
            "bound_rule": bound,
        }
    variable_defs.update({
        "log_gdp_pc": {"series": "NY.GDP.PCAP.KD", "name": "Log GDP per capita (constant 2015 US$)",
                       "definition": "Natural log of gdp_pc."},
        "log_pop": {"series": "SP.POP.TOTL", "name": "Log population", "definition": "Natural log of pop_total."},
        "gdp_total": {"series": "NY.GDP.PCAP.KD x SP.POP.TOTL", "name": "GDP (constant 2015 US$)",
                      "definition": "gdp_pc * pop_total."},
        "rd_usd": {"series": "GB.XPD.RSDV.GD.ZS x GDP", "name": "R&D expenditure (constant 2015 US$)",
                   "definition": "rd_gdp/100 * gdp_total; defined only when both inputs exist."},
        "researchers_n": {"series": "SP.POP.SCIE.RD.P6 x SP.POP.TOTL",
                          "name": "Researchers (headcount equivalent, count)",
                          "definition": "researchers_pm * pop_total / 1e6."},
        "patents_total": {"series": "IP.PAT.RESD + IP.PAT.NRES", "name": "Patent applications, total",
                          "definition": "Resident plus nonresident applications; defined only when "
                                        "both components exist."},
        "patents_pm": {"series": "IP.PAT.RESD / SP.POP.TOTL", "name": "Resident patent applications per million people",
                       "definition": "1e6 * patents_res / pop_total."},
        "patents_total_pm": {"series": "(IP.PAT.RESD + IP.PAT.NRES) / SP.POP.TOTL",
                             "name": "Total patent applications per million people",
                             "definition": "1e6 * patents_total / pop_total."},
        "articles_pm": {"series": "IP.JRN.ARTC.SC / SP.POP.TOTL",
                        "name": "Scientific and technical journal articles per million people",
                        "definition": "1e6 * journal_articles / pop_total."},
        "ip_receipts_pc": {"series": "BX.GSR.ROYL.CD / SP.POP.TOTL",
                           "name": "IP charges receipts per capita (current US$)",
                           "definition": "ip_receipts / pop_total."},
        "ip_payments_pc": {"series": "BM.GSR.ROYL.CD / SP.POP.TOTL",
                           "name": "IP charges payments per capita (current US$)",
                           "definition": "ip_payments / pop_total."},
        "ip_receipts_gdp": {"series": "BX.GSR.ROYL.CD / GDP",
                            "name": "IP charges receipts (% of GDP)",
                            "definition": "100 * ip_receipts / gdp_total."},
        "ip_payments_gdp": {"series": "BM.GSR.ROYL.CD / GDP",
                            "name": "IP charges payments (% of GDP)",
                            "definition": "100 * ip_payments / gdp_total."},
        "growth10": {"series": "NY.GDP.PCAP.KD", "name": "Annualised real GDP per capita growth, 10 years (%)",
                     "definition": "100*((gdp_pc_t/gdp_pc_{t-10})^(1/10)-1) using bounded base-year gdp_pc."},
        "growth20": {"series": "NY.GDP.PCAP.KD", "name": "Annualised real GDP per capita growth, 20 years (%)",
                     "definition": "100*((gdp_pc_t/gdp_pc_{t-20})^(1/20)-1) using bounded base-year gdp_pc."},
    })

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    inv = {
        "study": "S33 global-rd-innovation-gap",
        "reference_year": REF_YEAR,
        "lag_reference_year": LAG_REF_YEAR,
        "panel_years": [PANEL_YEARS[0], PANEL_YEARS[-1]],
        "coverage_years": [COVERAGE_YEARS[0], COVERAGE_YEARS[-1]],
        "raw_manifest": "data/manifest.json",
        "raw_files": len(manifest["sources"]),
        "raw_bytes": sum(s["bytes"] for s in manifest["sources"]),
        "license_note": manifest["license_note"],
        "sources": [{"id": s["id"], "file": s["file"], "bytes": s["bytes"],
                     "records": s["records"], "sha256": s["sha256"], "note": s["note"]}
                    for s in manifest["sources"]],
        "probed_failures": manifest.get("probed_failures", []),
        "probed_not_used": manifest.get("probed_not_used", []),
        "coverage": {
            "real_economies": len(real),
            "panel_rows": len(panel),
            "cross_section_rows": len(xs),
            "economy_coverage_rows": len(econ_cover),
            "coverage_lag_rows": len(lag_rows),
            "coverage_by_year_rows": len(cov_year_rows),
            "n_wdi_series": len(WDI_FIELDS),
            "n_lag_series": len(series_defs),
            "core_series": CORE_SERIES,
            "core_innovation_2022_fields": CORE_INNOVATION_2022,
            "owid_crosscheck_rows": len(owid_rows),
            "owid_crosscheck": owid_summary,
        },
        "rules": {
            "R1_wdi_bounds": {
                "rule": "Percent shares outside [0, 100] set to missing; non-negative series "
                        "below 0 set to missing; positive-only series <= 0 set to missing. "
                        "Rates that may legitimately exceed 100 (tertiary enrolment % gross, "
                        "trade % of GDP, education expense % of GDP, investment % of GDP) are "
                        "bounded below at 0 only. No value is altered.",
                "records_set_missing": {k: v for k, v in sorted(wdi_bounds_removed.items()) if v > 0},
            },
            "R2_derived": {
                "rule": "Derived variables follow the definitions in variable_definitions and are "
                        "defined only when every input is non-missing (no imputation). "
                        "growth10/growth20 use bounded gdp_pc from the raw 1995-2024 window.",
            },
            "R3_reporting_lag": {
                "rule": "lag = 2024 - latest year with a non-missing raw value in 1995-2024. "
                        "status: current=0, lag1_2=1-2, stale_gt2>2, never=no observation. "
                        "WDI bounds are not applied to the coverage-lag measure.",
            },
            "R4_owid_crosscheck": {
                "rule": "The three OWID grapher CSV mirrors are compared with the bounded WDI "
                        "value for every overlapping (iso3, year) in 1995-2024; an overlap 'agrees' "
                        "when |WDI - OWID| <= 1e-4 * max(1, |WDI|). OWID values never enter any "
                        "processed analysis table or estimate.",
            },
        },
        "units": {
            "rd_gdp": "percent of GDP", "researchers_pm": "per million people",
            "technicians_pm": "per million people", "patents": "applications (count)",
            "journal_articles": "articles (count)", "high_tech_exports": "percent of manufactured exports",
            "ip_receipts": "current US$", "ip_payments": "current US$",
            "gdp_pc": "constant 2015 US$", "gdp_total": "constant 2015 US$",
            "rd_usd": "constant 2015 US$", "growth10_growth20": "percent per year (annualised)",
            "ip_receipts_gdp_ip_payments_gdp": "percent of GDP",
            "tertiary_enroll": "percent gross", "internet_users": "percent of population",
            "investment_trade_openness_edu_expense": "percent of GDP",
            "manuf_va_industry_va": "percent of GDP", "med_high_tech_va": "percent of manufacturing value added",
        },
        "variable_definitions": variable_defs,
        "extreme_thresholds": EXTREME_THRESHOLDS,
        "extreme_sensitivity_rule": "In each estimated model, an observation is extreme-flagged "
                                    "when its outcome, focal predictor or control exceeds its "
                                    "explicit threshold in data_inventory.json extreme_thresholds "
                                    "(e.g. |GDP growth| > 30%, R&D/GDP > 10%, researchers > 10,000 "
                                    "per million, high-tech exports > 80%, investment > 50% of GDP, "
                                    "trade openness > 300% of GDP). The sensitivity refit excludes "
                                    "flagged observations and stores the count. This is a fixed "
                                    "threshold rule, not a z-score rule.",
    }
    INVENTORY.write_text(json.dumps(inv, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")
    print(json.dumps({
        "panel_rows": len(panel), "cross_section_rows": len(xs),
        "coverage_lag_rows": len(lag_rows), "economy_coverage_rows": len(econ_cover),
        "wdi_bounds_removed": {k: v for k, v in sorted(wdi_bounds_removed.items()) if v > 0},
        "owid": owid_summary,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
