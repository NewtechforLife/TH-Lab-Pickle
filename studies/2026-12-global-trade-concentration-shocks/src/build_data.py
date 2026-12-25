#!/usr/bin/env python3
"""Build the processed tables of Study 32 (S32) from the raw public files.

Outputs (all deterministic, no timestamps):
  data/processed/panel.csv            economy x year (2000-2023) analysis panel
  data/processed/cross_section.csv    2022 cross-section, one row per real economy (217)
  data/processed/hhi.csv              export product concentration from UN Comtrade HS2
                                      exports for 2008, 2019 and 2022
  data/processed/economy_coverage.csv economy-level trade-data availability summary
  data/processed/coverage_lag.csv     long economy x series latest-year / lag table
  data/data_inventory.json            rules, counts and variable definitions

Key explicit rules (also written to data_inventory.json):
  * Real economies = World Bank economies with a geographic region (217 in the metadata).
  * WDI bound rules only set impossible values to missing, never alter a value:
    percent shares outside [0, 100], non-negative rates below 0, positive-only series
    at or below 0. Trade (% of GDP), merchandise trade (% of GDP), exports/imports of
    goods and services (% of GDP), investment and government expense may legitimately
    exceed 100 and are bounded below at 0 only.
  * Export concentration: UN Comtrade public-preview annual HS2-chapter exports to the
    world (partnerCode=0), chapters 01-97 only (chapter 99 special classification is
    excluded). HHI = 10000 * sum_i (v_i / sum v)^2 over chapters with positive values;
    top1_share = 100 * max share; n_products = number of positive HS2 chapters.
  * Exchange-rate depreciation: xr_depr = 100 * (ln(fx_t) - ln(fx_{t-1})) from the
    annual official exchange rate (LCU per USD); positive values mean depreciation.
  * Coverage/reporting lag: 2024 minus the latest year with a non-missing raw value in
    1995-2024 (or the latest Comtrade year 2008/2019/2022 for export_hhi).
  * Composite exposure: food_fuel_imports = food_imports + fuel_imports and
    primary_export_share = food_exports + fuel_exports only when both components exist.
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
COMTRADE_YEARS = [2008, 2019, 2022]

# WDI code -> (processed name, bound type)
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
CORE_SERIES = ["WDI:NE.TRD.GNFS.ZS", "WDI:TG.VAL.TOTL.GD.ZS", "WDI:TM.VAL.FOOD.ZS.UN",
               "WDI:TM.VAL.FUEL.ZS.UN", "WDI:TX.VAL.MANF.ZS.UN", "COMTRADE:export_hhi"]

EXTREME_THRESHOLDS = {
    "inflation": [["abs>", 100.0]],
    "gdp_growth": [["abs>", 30.0]],
    "food_imports": [[">", 60.0]],
    "fuel_imports": [[">", 60.0]],
    "export_hhi": [[">", 6000.0]],
    "trade_openness": [[">", 300.0]],
    "primary_export_share": [[">", 80.0]],
    "gdp_pc_ppp": [[">", 100000.0]],
    "xr_depr": [["abs>", 100.0]],
    "current_account": [["abs>", 30.0]],
    "reserves_months": [[">", 24.0]],
    "investment": [[">", 50.0]],
    "gov_expense": [[">", 60.0]],
}


def _num(x):
    """Parse a raw value as float or None. 0.0 is a valid value (L-224)."""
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


def load_comtrade() -> tuple[dict, dict, dict]:
    """Return (reporter code -> iso3, iso3 -> country, {(iso3, year): hhi row})."""
    rep = json.loads((RAW / "comtrade" / "reporters.json").read_text(encoding="utf-8"))
    payload_wb = json.loads((RAW / "wb" / "country_metadata.json").read_text(encoding="utf-8"))
    real = {r["id"] for r in (payload_wb[1] if isinstance(payload_wb, list) and len(payload_wb) > 1 else [])
            if (r.get("region") or {}).get("id") not in (None, "NA")}
    code_to_iso = {}
    for r in rep.get("results", []):
        iso = r.get("reporterCodeIsoAlpha3")
        code = r.get("reporterCode")
        if iso in real and code is not None and not r.get("isGroup"):
            code_to_iso[int(code)] = iso
    hhi = {}
    hhi_meta = {}
    for year in COMTRADE_YEARS:
        blob = json.loads((RAW / "comtrade" / f"exports_hs2_{year}.json").read_text(encoding="utf-8"))
        by_rep = defaultdict(dict)
        for r in blob.get("rows", []):
            code = str(r.get("cmdCode") or "").strip()
            if not code.isdigit() or len(code) != 2:
                continue
            ch = int(code)
            if ch < 1 or ch > 97:              # exclude HS chapter 99 special classification
                continue
            val = _num(r.get("primaryValue"))
            if val is None or val < 0:
                continue
            rep_code = int(r.get("reporterCode"))
            by_rep[rep_code][code] = by_rep[rep_code].get(code, 0.0) + val
        for rep_code, chapters in sorted(by_rep.items()):
            iso = code_to_iso.get(rep_code)
            if iso is None:
                continue
            vals = {k: v for k, v in chapters.items() if v > 0}
            total = float(sum(vals.values()))
            if total <= 0 or not vals:
                continue
            shares = {k: v / total for k, v in vals.items()}
            h = 10000.0 * sum(s * s for s in shares.values())
            top_ch, top_sh = max(shares.items(), key=lambda kv: kv[1])
            rec = {
                "iso3": iso, "year": year,
                "export_total_usd": total,
                "n_products": len(vals),
                "export_hhi": h,
                "export_top1_share": 100.0 * top_sh,
                "export_top_chapter": top_ch,
            }
            # If two reporter codes map to one ISO in the same year, keep the larger total.
            prev = hhi.get((iso, year))
            if prev is None or rec["export_total_usd"] > prev["export_total_usd"]:
                hhi[(iso, year)] = rec
    return code_to_iso, hhi_meta, hhi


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


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    econ_meta, real = load_countries()
    wdi = load_wdi_raw()
    _, _, hhi = load_comtrade()

    counts = defaultdict(int)
    counts["real_economies"] = len(real)

    # ---------------- panel: real economy x 2000-2023 ----------------
    panel = []
    wdi_bounds_removed = defaultdict(int)
    for iso in sorted(real):
        m = econ_meta[iso]
        for year in PANEL_YEARS:
            rec = {
                "iso3": iso, "country": m["country"], "region": m["region"],
                "income_group": m["income_group"], "year": year,
            }
            for code, (name, bound) in WDI_FIELDS.items():
                rawv = wdi[code].get((iso, year))
                v, removed = apply_bound(rawv, bound)
                if removed:
                    wdi_bounds_removed[name] += 1
                rec[name] = v
            rec["log_gdp_pc"] = (math.log(rec["gdp_pc_ppp"])
                                 if rec.get("gdp_pc_ppp") is not None and rec["gdp_pc_ppp"] > 0
                                 else None)
            rec["log_pop"] = (math.log(rec["pop_total"])
                              if rec.get("pop_total") is not None and rec["pop_total"] > 0
                              else None)
            fx_t = rec.get("fx_rate")
            fx_prev = wdi["PA.NUS.FCRF"].get((iso, year - 1))
            if fx_t is not None and fx_t > 0 and fx_prev is not None and fx_prev > 0:
                rec["xr_depr"] = 100.0 * (math.log(fx_t) - math.log(fx_prev))
            else:
                rec["xr_depr"] = None
            if rec.get("food_imports") is not None and rec.get("fuel_imports") is not None:
                rec["food_fuel_imports"] = rec["food_imports"] + rec["fuel_imports"]
            else:
                rec["food_fuel_imports"] = None
            if rec.get("food_exports") is not None and rec.get("fuel_exports") is not None:
                rec["primary_export_share"] = rec["food_exports"] + rec["fuel_exports"]
            else:
                rec["primary_export_share"] = None
            hr = hhi.get((iso, year))
            rec["export_hhi"] = hr["export_hhi"] if hr else None
            rec["export_top1_share"] = hr["export_top1_share"] if hr else None
            rec["export_n_products"] = hr["n_products"] if hr else None
            rec["export_total_usd"] = hr["export_total_usd"] if hr else None
            panel.append(rec)

    # ---------------- cross-section 2022 ----------------
    xs = sorted([r for r in panel if r["year"] == REF_YEAR], key=lambda r: r["iso3"])

    # ---------------- hhi.csv ----------------
    hhi_rows = []
    for (iso, year), r in sorted(hhi.items()):
        row = dict(r)
        row["country"] = econ_meta[iso]["country"]
        row["region"] = econ_meta[iso]["region"]
        row["income_group"] = econ_meta[iso]["income_group"]
        hhi_rows.append(row)

    # ---------------- coverage_lag and economy_coverage ----------------
    lag_rows = []
    econ_cover = []
    series_defs = [("WDI:" + code, code) for code in WDI_FIELDS] + [("COMTRADE:export_hhi", None)]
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
            if code is not None:
                obs = [y for y in COVERAGE_YEARS if (iso, y) in wdi[code]]
            else:
                obs = [y for y in COMTRADE_YEARS if (iso, y) in hhi]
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
        core_need = ["food_imports", "fuel_imports", "trade_openness", "inflation", "gdp_growth",
                     "log_gdp_pc", "xr_depr", "current_account", "reserves_months", "investment"]
        r22 = next(r for r in xs if r["iso3"] == iso)
        row.update({
            "n_series_current": n_cur, "n_series_stale_or_never": n_stale,
            "n_series_never": n_never,
            "latest_trade_year": latest_by_series.get("WDI:NE.TRD.GNFS.ZS"),
            "latest_food_import_year": latest_by_series.get("WDI:TM.VAL.FOOD.ZS.UN"),
            "latest_fuel_import_year": latest_by_series.get("WDI:TM.VAL.FUEL.ZS.UN"),
            "latest_inflation_year": latest_by_series.get("WDI:FP.CPI.TOTL.ZG"),
            "latest_growth_year": latest_by_series.get("WDI:NY.GDP.MKTP.KD.ZG"),
            "latest_gov_expense_year": latest_by_series.get("WDI:GC.XPN.TOTL.GD.ZS"),
            "latest_hhi_year": latest_by_series.get("COMTRADE:export_hhi"),
            "has_trade_2024": latest_by_series.get("WDI:NE.TRD.GNFS.ZS") == 2024,
            "has_food_2024": latest_by_series.get("WDI:TM.VAL.FOOD.ZS.UN") == 2024,
            "has_hhi_2022": (iso, 2022) in hhi,
            "has_hhi_2008": (iso, 2008) in hhi,
            "has_inflation_2022": r22.get("inflation") is not None,
            "has_growth_2022": r22.get("gdp_growth") is not None,
            "has_core_complete_2022": all(r22.get(c) is not None for c in core_need),
        })
        econ_cover.append(row)

    # ---------------- write CSVs ----------------
    def write_csv(name: str, rows: list[dict], cols: list[str]) -> None:
        path = OUT / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in cols})

    panel_cols = (["iso3", "country", "region", "income_group", "year"]
                  + WDI_NAMES
                  + ["log_gdp_pc", "log_pop", "xr_depr", "food_fuel_imports",
                     "primary_export_share", "export_hhi", "export_top1_share",
                     "export_n_products", "export_total_usd"])
    write_csv("panel.csv", panel, panel_cols)
    write_csv("cross_section.csv", xs, panel_cols)
    hhi_cols = ["iso3", "country", "region", "income_group", "year", "export_total_usd",
                "n_products", "export_hhi", "export_top1_share", "export_top_chapter"]
    write_csv("hhi.csv", hhi_rows, hhi_cols)
    write_csv("coverage_lag.csv", lag_rows,
              ["iso3", "country", "region", "income_group", "series",
               "latest_year", "lag_years", "status"])
    write_csv("economy_coverage.csv", econ_cover, [
        "iso3", "country", "region", "income_group", "pop_2024",
        "n_series_current", "n_series_stale_or_never", "n_series_never",
        "latest_trade_year", "latest_food_import_year", "latest_fuel_import_year",
        "latest_inflation_year", "latest_growth_year", "latest_gov_expense_year",
        "latest_hhi_year", "has_trade_2024", "has_food_2024", "has_hhi_2022",
        "has_hhi_2008", "has_inflation_2022", "has_growth_2022", "has_core_complete_2022",
    ])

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
        "export_hhi": {
            "series": "COMTRADE:exports_hs2", "name": "Export product concentration (HHI, HS2)",
            "definition": "10000 * sum_i (v_i / sum v)^2 over positive HS2 chapters 01-97 "
                          "of annual merchandise exports to the world (partnerCode=0, flow=X); "
                          "source UN Comtrade public preview API.",
        },
        "export_top1_share": {
            "series": "COMTRADE:exports_hs2", "name": "Top HS2 chapter share of exports (%)",
            "definition": "100 * max_i v_i / sum v over HS2 chapters 01-97.",
        },
        "export_n_products": {
            "series": "COMTRADE:exports_hs2", "name": "Active HS2 export chapters (count)",
            "definition": "Number of HS2 chapters 01-97 with positive export value.",
        },
        "xr_depr": {
            "series": "PA.NUS.FCRF", "name": "Annual exchange-rate depreciation vs USD (%)",
            "definition": "100 * (ln(fx_t) - ln(fx_{t-1})) of the official exchange rate "
                          "(LCU per USD, period average); positive = local-currency depreciation.",
        },
        "food_fuel_imports": {
            "series": "TM.VAL.FOOD.ZS.UN + TM.VAL.FUEL.ZS.UN",
            "name": "Food plus fuel import share (% of merchandise imports)",
            "definition": "Sum of food and fuel shares of merchandise imports, defined only "
                          "when both components are non-missing.",
        },
        "primary_export_share": {
            "series": "TX.VAL.FOOD.ZS.UN + TX.VAL.FUEL.ZS.UN",
            "name": "Food plus fuel export share (% of merchandise exports)",
            "definition": "Sum of food and fuel shares of merchandise exports, defined only "
                          "when both components are non-missing.",
        },
    })

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_year = defaultdict(int)
    for (_, year) in hhi:
        by_year[str(year)] += 1
    inv = {
        "study": "S32 global-trade-concentration-shocks",
        "reference_year": REF_YEAR,
        "lag_reference_year": LAG_REF_YEAR,
        "panel_years": [PANEL_YEARS[0], PANEL_YEARS[-1]],
        "coverage_years": [COVERAGE_YEARS[0], COVERAGE_YEARS[-1]],
        "comtrade_years": COMTRADE_YEARS,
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
            "hhi_rows": len(hhi_rows),
            "hhi_economies_by_year": dict(sorted(by_year.items())),
            "economy_coverage_rows": len(econ_cover),
            "coverage_lag_rows": len(lag_rows),
            "n_wdi_series": len(WDI_FIELDS),
            "n_lag_series": len(series_defs),
            "core_series": CORE_SERIES,
        },
        "rules": {
            "R1_wdi_bounds": {
                "rule": "Percent shares outside [0, 100] set to missing; non-negative rates "
                        "below 0 set to missing; positive-only series <= 0 set to missing. "
                        "Trade-related ratios that may exceed 100 (trade/GDP, merchandise trade/GDP, "
                        "exports/imports of goods and services/GDP, investment, government expense) "
                        "are bounded below at 0 only. No value is altered.",
                "records_set_missing": {k: v for k, v in sorted(wdi_bounds_removed.items()) if v > 0},
            },
            "R2_comtrade_hhi": {
                "rule": "UN Comtrade annual HS2 exports to the world (partnerCode=0, flow=X), "
                        "chapters 01-97 only (chapter 99 excluded). HHI = 10000 * sum share^2; "
                        "top1_share = 100 * max share; n_products = count of positive chapters. "
                        "If two reporter codes map to one ISO in the same year, the larger total is kept.",
                "years": COMTRADE_YEARS,
            },
            "R3_xr_depr": {
                "rule": "xr_depr = 100 * (ln(fx_t) - ln(fx_{t-1})) using the official exchange "
                        "rate (LCU per US$, period average); positive values mean depreciation. "
                        "Both years must be positive; no interpolation.",
            },
            "R4_reporting_lag": {
                "rule": "lag = 2024 - latest year with a non-missing raw value in 1995-2024 "
                        "(WDI) or among 2008/2019/2022 (Comtrade export_hhi). status: current=0, "
                        "lag1_2=1-2, stale_gt2>2, never=no observation. WDI bounds are not applied "
                        "to the coverage-lag measure.",
            },
            "R5_composites": {
                "rule": "food_fuel_imports = food_imports + fuel_imports and "
                        "primary_export_share = food_exports + fuel_exports; both defined only "
                        "when both components are non-missing.",
            },
        },
        "units": {
            "trade_shares": "percent", "import_export_shares": "percent of merchandise trade",
            "inflation_growth_xr_depr": "percent", "gdp_pc_ppp": "constant 2021 international $",
            "pop_total": "persons", "reserves_months": "months of imports",
            "export_hhi": "0-10000 (10000 = one product)",
            "export_top1_share": "percent", "log_gdp_pc": "natural log",
            "log_pop": "natural log",
        },
        "variable_definitions": variable_defs,
        "extreme_thresholds": EXTREME_THRESHOLDS,
        "extreme_sensitivity_rule": "In each estimated model, an observation is extreme-flagged "
                                    "when its outcome, focal predictor or control exceeds its "
                                    "explicit threshold in data_inventory.json extreme_thresholds "
                                    "(e.g. |inflation| > 100%, |GDP growth| > 30%, food or fuel "
                                    "imports > 60%, export HHI > 6000, trade openness > 300% of GDP, "
                                    "|exchange-rate depreciation| > 100%, reserves > 24 months). "
                                    "The sensitivity refit excludes flagged observations and stores "
                                    "the count. This is a fixed threshold rule, not a z-score rule.",
    }
    INVENTORY.write_text(json.dumps(inv, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")
    print(json.dumps({
        "panel_rows": len(panel), "cross_section_rows": len(xs),
        "hhi_rows": len(hhi_rows), "hhi_by_year": dict(sorted(by_year.items())),
        "coverage_lag_rows": len(lag_rows), "economy_coverage_rows": len(econ_cover),
        "wdi_bounds_removed": {k: v for k, v in sorted(wdi_bounds_removed.items()) if v > 0},
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
