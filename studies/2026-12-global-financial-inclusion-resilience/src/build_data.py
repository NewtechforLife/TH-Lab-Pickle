#!/usr/bin/env python3
"""Build the processed tables of Study 31 (S31) from the raw public files.

Outputs (all deterministic, no timestamps):
  data/processed/panel.csv          economy x Findex wave (2011, 2014, 2017, 2021, 2024)
  data/processed/cross_section.csv  Findex 2024 cross-section, one row per economy
  data/processed/group_gaps.csv     2024 group-level rows (women/men, poorest/richest, ...)
  data/processed/economy_coverage.csv  one row per economy: Findex wave lag and detail flag
  data/processed/coverage_lag.csv   long economy x series latest-year / reporting-lag table
  data/data_inventory.json          rules, counts and official variable definitions

Key explicit rules (also written to data_inventory.json):
  * Real economies = World Bank economies with a region plus Taiwan, China (TWN), which the
    Findex CSV reports with region/income labels but the World Bank metadata file omits.
  * Findex shares are converted from proportions to percentages (x100), no rounding.
  * Q1 sentinel zero: in the 2024 wave the detailed saving/borrowing/emergency module is not
    administered to 43 economies; the CSV records fin24aP = fin24aN = 0 for them. We set those
    two zeros to missing only when the same economy-year has save_any_t_d missing AND both
    values are exactly 0 (43 records). All other 0 values are kept (L-224).
  * WDI controls are merged as the latest observation on or before the Findex survey year,
    within a bounded lag window (2 years for the core controls, 5 years for slow-moving
    education/poverty/Gini); the source year and lag are stored. No interpolation.
  * Percent-bounded series outside [0, 100] are set to missing; positive-only series <= 0 are
    set to missing. Counts are recorded.
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
INVENTORY = ROOT / "data" / "data_inventory.json"
MANIFEST = ROOT / "data" / "manifest.json"

REF_YEAR = 2024
WAVES = [2011, 2014, 2017, 2021, 2024]

FINDEX_FIELDS = {
    "account_t_d": "account",
    "fiaccount_t_d": "bank_account",
    "mobileaccount_t_d": "mobile_money",
    "dig_acc": "digital_account",
    "save_any_t_d": "saved_any",
    "borrow_any_t_d": "borrowed_any",
    "fin17a_17a1_d": "formal_save",
    "fin22a_22a1_22g_d": "formal_borrow",
    "fin24aP": "emergency_possible",
    "fin24aN": "emergency_not_possible",
    "fin24aSD_ND": "emergency_easy",
    "fin24aVD": "emergency_very_difficult",
    "fin24sav": "emergency_source_savings",
    "fin24fam": "emergency_source_family",
    "fin24bor": "emergency_source_borrow",
    "fin24sell": "emergency_source_assets",
    "fin24work": "emergency_source_work",
    "g20_any": "digital_payment",
    "merchant_pay": "digital_merchant_payment",
    "internet": "internet_findex",
    "con1": "mobile_phone",
}
FINDEX_PCT_FIELDS = sorted(FINDEX_FIELDS.values())

# WDI code -> (processed name, max lag in years, bound type)
WDI_FIELDS = {
    "NY.GDP.PCAP.PP.KD": ("gdp_pc_ppp", 2, "positive"),
    "IT.NET.USER.ZS": ("internet_users", 2, "percent"),
    "IT.CEL.SETS.P2": ("mobile_subs", 2, "nonneg"),
    "SP.URB.TOTL.IN.ZS": ("urban_share", 2, "percent"),
    "SP.POP.TOTL": ("pop_total", 2, "positive"),
    "SL.TLF.CACT.FE.ZS": ("female_lfp", 2, "percent"),
    "SE.SEC.ENRR": ("secondary_enroll", 5, "nonneg"),
    "SI.POV.DDAY": ("poverty_3usd", 5, "percent"),
    "SI.POV.GINI": ("gini", 5, "percent"),
    "EG.ELC.ACCS.ZS": ("electricity", 2, "percent"),
    "FS.AST.PRVT.GD.ZS": ("credit_private", 2, "nonneg"),
    "NY.GDP.MKTP.KD.ZG": ("gdp_growth", 2, "signed"),
    "FP.CPI.TOTL.ZG": ("inflation", 2, "signed"),
    "IT.NET.BBND.P2": ("broadband", 2, "nonneg"),
    "SP.POP.1564.TO.ZS": ("pop_1564", 2, "percent"),
}
WDI_NAMES = [v[0] for v in WDI_FIELDS.values()]
CORE_WDI = ["gdp_pc_ppp", "internet_users", "mobile_subs", "urban_share", "pop_total"]
SLOW_WDI = ["secondary_enroll", "poverty_3usd", "gini"]

GROUPS_2024 = ["all", "women", "men", "poorest 40%", "richest 60%",
               "prim edu or less", "secondary edu or more", "rural", "urban",
               "ages 15-24", "age 25+", "in laborforce", "out of laborforce"]
DIMENSION = {
    "gender": "gender", "age_cat": "age", "education": "education",
    "laborforce": "laborforce", "income": "income", "urbanicity": "urbanicity",
}


def _sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _num(x):
    """Parse a raw CSV/WB value as float or None. 0.0 is a valid value (L-224)."""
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
            "region": (r.get("region") or {}).get("value"),
            "wb_income": (r.get("incomeLevel") or {}).get("value"),
        }
    return meta, set(meta)


def load_findex() -> list[dict]:
    path = RAW / "findex" / "GlobalFindexDatabase2025.csv"
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_wdi() -> dict:
    """Return {code: {(iso3, year): value}} for real WB economies (aggregates skipped later)."""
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


def apply_bounds(values: dict, counts: dict) -> None:
    """Q2/Q3 quality rules: impossible values are set to missing, never altered."""
    for name in FINDEX_PCT_FIELDS:
        v = values.get(name)
        if v is not None and (v < 0 or v > 100):
            counts["findex_out_of_percent_bounds"] += 1
            values[name] = None
    for code, (name, _lag, bound) in WDI_FIELDS.items():
        v = values.get(name)
        if v is None:
            continue
        bad = False
        if bound == "percent":
            bad = v < 0 or v > 100
        elif bound == "positive":
            bad = v <= 0
        elif bound == "nonneg":
            bad = v < 0
        if bad:
            counts[f"wdi_out_of_bounds:{name}"] += 1
            values[name] = None


def findex_row_to_values(row: dict) -> dict:
    """Convert one Findex CSV row's indicator columns to percentages."""
    vals = {}
    for src, name in FINDEX_FIELDS.items():
        v = _num(row.get(src))
        vals[name] = v * 100.0 if v is not None else None
    return vals


def wdi_value(wdi: dict, iso: str, survey_year: int, code: str, max_lag: int):
    """Latest observation on or before survey_year within max_lag; (value, year, lag)."""
    for lag in range(0, max_lag + 1):
        y = survey_year - lag
        v = wdi[code].get((iso, y))
        if v is not None:
            return v, y, lag
    return None, None, None


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    wb_meta, wb_real = load_countries()
    frows = load_findex()
    wdi = load_wdi()

    # Real economies = WB economies with a region + TWN (Findex reports TWN; WB metadata omits it).
    all_codes = {r["codewb"] for r in frows}
    non_real = sorted(c for c in all_codes if c not in wb_real and c != "TWN")
    real = (set(wb_real) | {"TWN"}) & all_codes

    # Economy metadata: region from WB (TWN -> East Asia & Pacific); income group from the
    # latest Findex row's incomegroupwb24 (2024 classification), fallback WB metadata.
    econ_meta = {}
    for iso in sorted(real):
        latest_row = max((r for r in frows if r["codewb"] == iso), key=lambda r: int(r["year"]))
        region = ((wb_meta.get(iso) or {}).get("region") or "East Asia & Pacific").strip()
        income = (latest_row.get("incomegroupwb24") or (wb_meta.get(iso) or {}).get("wb_income") or "NA").strip()
        econ_meta[iso] = {
            "iso3": iso, "country": latest_row.get("countrynewwb", iso),
            "region": region, "income_group": income,
        }

    counts = defaultdict(int)
    counts["findex_rows_raw"] = len(frows)
    counts["findex_non_real_codes"] = len(non_real)
    counts["findex_real_codes"] = len(real)

    # ---------------- panel: one row per real economy x wave ----------------
    by_wave: dict[tuple[str, int], dict] = {}
    for r in frows:
        iso = r["codewb"]
        if iso not in real:
            continue
        year = int(r["year"])
        wave = 2021 if year in (2021, 2022) else year
        if wave not in WAVES:
            continue
        if r.get("group") != "all" or r.get("group2") != "all":
            continue
        # 2021/2022 are one wave; no economy has both (verified in tests)
        if (iso, wave) in by_wave:
            if year == 2022:
                continue
            raise RuntimeError(f"duplicate wave row {iso} {wave}")
        by_wave[(iso, wave)] = r

    panel = []
    for (iso, wave), r in sorted(by_wave.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        year = int(r["year"])
        vals = findex_row_to_values(r)
        # Q1 sentinel zero: 2024 detailed module absent -> fin24aP/fin24aN recorded as 0.
        if wave == 2024 and vals.get("saved_any") is None \
                and vals.get("emergency_possible") == 0.0 \
                and vals.get("emergency_not_possible") == 0.0:
            vals["emergency_possible"] = None
            vals["emergency_not_possible"] = None
            counts["Q1_sentinel_zero_emergency_2024"] += 1
        apply_bounds(vals, counts)
        rec = {
            "iso3": iso, "country": econ_meta[iso]["country"],
            "region": econ_meta[iso]["region"], "income_group": econ_meta[iso]["income_group"],
            "wave": wave, "year_actual": year,
            "pop_adult": _num(r.get("pop_adult")),
        }
        rec.update(vals)
        # WDI controls merged by the actual survey year
        for code, (name, max_lag, _bound) in WDI_FIELDS.items():
            v, wy, wl = wdi_value(wdi, iso, year, code, max_lag)
            if code in ("NY.GDP.PCAP.PP.KD",):
                pass
            rec[name] = v
            rec[f"{name}_year"] = wy
            rec[f"{name}_lag"] = wl
        # derived logs (natural log; None-safe)
        rec["log_gdp_pc"] = math.log(rec["gdp_pc_ppp"]) if rec.get("gdp_pc_ppp") and rec["gdp_pc_ppp"] > 0 else None
        rec["log_pop"] = math.log(rec["pop_total"]) if rec.get("pop_total") and rec["pop_total"] > 0 else None
        rec["detail_module"] = rec.get("saved_any") is not None
        panel.append(rec)

    # ---------------- cross-section 2024 ----------------
    xs = [r for r in panel if r["wave"] == 2024]
    xs.sort(key=lambda r: r["iso3"])

    # ---------------- 2024 group-level rows ----------------
    group_rows = []
    for r in frows:
        if int(r["year"]) != 2024:
            continue
        iso = r["codewb"]
        if iso not in real:
            continue
        g2 = r.get("group2")
        if g2 == "all" or g2 not in GROUPS_2024:
            continue
        vals = findex_row_to_values(r)
        apply_bounds(vals, counts)
        rec = {
            "iso3": iso, "country": econ_meta[iso]["country"],
            "region": econ_meta[iso]["region"], "income_group": econ_meta[iso]["income_group"],
            "dimension": DIMENSION.get(r.get("group"), r.get("group")),
            "group": g2, "pop_adult": _num(r.get("pop_adult")),
        }
        rec.update(vals)
        group_rows.append(rec)
    group_rows.sort(key=lambda r: (r["iso3"], r["dimension"], r["group"]))

    # ---------------- economy coverage and reporting lag ----------------
    econ_cover = []
    lag_rows = []
    for iso in sorted(real):
        rows_i = sorted((r for r in frows if r["codewb"] == iso and r.get("group") == "all"
                         and r.get("group2") == "all"), key=lambda r: int(r["year"]))
        if not rows_i:
            continue
        years_i = [int(r["year"]) for r in rows_i]
        latest = max(years_i)
        latest_row = max(rows_i, key=lambda r: int(r["year"]))
        row24 = next((r for r in rows_i if int(r["year"]) == 2024), None)
        detail_years = [int(r["year"]) for r in rows_i if _num(r.get("save_any_t_d")) is not None]
        econ_cover.append({
            "iso3": iso, "country": econ_meta[iso]["country"],
            "region": econ_meta[iso]["region"], "income_group": econ_meta[iso]["income_group"],
            "latest_findex_year": latest,
            "latest_findex_wave": 2021 if latest in (2021, 2022) else latest,
            "findex_lag_years": REF_YEAR - latest,
            "has_2024": latest == 2024,
            "has_detail_2024": bool(row24 is not None and _num(row24.get("save_any_t_d")) is not None),
            "latest_detail_year": max(detail_years) if detail_years else None,
            "adult_pop": _num((row24 or latest_row).get("pop_adult")),
            "adult_pop_year": int((row24 or latest_row)["year"]),
        })
        # Findex series lag rows
        for series_name, latest_y in (("FINDEX:account", latest),
                                      ("FINDEX:detail", max(detail_years) if detail_years else None)):
            if latest_y is None:
                status = "never"
                lag = None
            else:
                lag = REF_YEAR - latest_y
                status = "current" if lag == 0 else ("lag1_2" if lag <= 2 else "stale_gt2")
            lag_rows.append({
                "iso3": iso, "country": econ_meta[iso]["country"],
                "region": econ_meta[iso]["region"], "income_group": econ_meta[iso]["income_group"],
                "series": series_name, "latest_year": latest_y if latest_y is not None else "",
                "lag_years": lag if lag is not None else -1, "status": status,
            })
        # WDI series lag rows (latest year <= 2024)
        for code in WDI_FIELDS:
            obs = [y for (c, y), v in wdi[code].items() if c == iso and y <= REF_YEAR and v is not None]
            if obs:
                ly = max(obs)
                lag = REF_YEAR - ly
                status = "current" if lag == 0 else ("lag1_2" if lag <= 2 else "stale_gt2")
            else:
                ly, lag, status = None, -1, "never"
            lag_rows.append({
                "iso3": iso, "country": econ_meta[iso]["country"],
                "region": econ_meta[iso]["region"], "income_group": econ_meta[iso]["income_group"],
                "series": f"WDI:{code}", "latest_year": ly if ly is not None else "",
                "lag_years": lag, "status": status,
            })

    # ---------------- write CSVs ----------------
    def write_csv(name: str, rows: list[dict], cols: list[str]) -> None:
        path = OUT / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in cols})

    panel_cols = (["iso3", "country", "region", "income_group", "wave", "year_actual",
                   "pop_adult", "detail_module"]
                  + FINDEX_PCT_FIELDS
                  + WDI_NAMES
                  + [f"{n}_year" for n in WDI_NAMES] + [f"{n}_lag" for n in WDI_NAMES]
                  + ["log_gdp_pc", "log_pop"])
    write_csv("panel.csv", panel, panel_cols)
    write_csv("cross_section.csv", xs, panel_cols)
    group_cols = (["iso3", "country", "region", "income_group", "dimension", "group",
                   "pop_adult"] + FINDEX_PCT_FIELDS)
    write_csv("group_gaps.csv", group_rows, group_cols)
    econ_cols = ["iso3", "country", "region", "income_group", "latest_findex_year",
                 "latest_findex_wave", "findex_lag_years", "has_2024", "has_detail_2024",
                 "latest_detail_year", "adult_pop", "adult_pop_year"]
    write_csv("economy_coverage.csv", econ_cover, econ_cols)
    write_csv("coverage_lag.csv", lag_rows,
              ["iso3", "country", "region", "income_group", "series",
               "latest_year", "lag_years", "status"])

    # ---------------- official definitions from the glossary workbook ----------------
    wb = openpyxl.load_workbook(RAW / "findex" / "GlobalFindexDatabase2025-glossary.xlsx",
                                data_only=True, read_only=True)
    ws = wb[wb.sheetnames[0]]
    glossary = {}
    for row in ws.iter_rows(values_only=True):
        if row and row[0] and str(row[0]).strip() not in ("Series", ""):
            glossary[str(row[0]).strip().replace(".", "_").replace("-", "_")] = {
                "series": row[0], "name": row[1], "definition": row[2]}
    wb.close()
    # Country-level CSV code -> glossary key (dots become underscores; fin24aSD_ND already underscored)
    codes = {
        "account": "account_t_d", "bank_account": "fiaccount_t_d",
        "mobile_money": "mobileaccount_t_d", "saved_any": "save_any_t_d",
        "borrowed_any": "borrow_any_t_d", "formal_save": "fin17a_17a1_d",
        "formal_borrow": "fin22a_22a1_22g_d", "emergency_possible": "fin24aP",
        "emergency_not_possible": "fin24aN", "emergency_easy": "fin24aSD_ND",
        "emergency_very_difficult": "fin24aVD", "emergency_source_savings": "fin24sav",
        "emergency_source_family": "fin24fam", "emergency_source_borrow": "fin24bor",
        "emergency_source_assets": "fin24sell", "emergency_source_work": "fin24work",
        "digital_payment": "g20_any", "digital_merchant_payment": "merchant_pay",
        "internet_findex": "internet", "mobile_phone": "con1",
    }
    variable_defs = {}
    for name, gkey in codes.items():
        if gkey in glossary:
            variable_defs[name] = glossary[gkey]
    # digitally enabled account is defined in the Little Data Book glossary / microdata codebook
    variable_defs["digital_account"] = {
        "series": "dig_acc", "name": "Digitally enabled account (%, age 15+)",
        "definition": "The percentage of adults who report having a mobile money account or an "
                      "account at a bank or similar financial institution that allows the account "
                      "owner to make or receive payments using a card or phone (Little Data Book "
                      "on Financial Inclusion 2025 glossary; Findex 2025 microdata codebook "
                      "variable dig_account)."}
    for code, (name, max_lag, bound) in WDI_FIELDS.items():
        variable_defs[name] = {"series": code, "name": None, "definition": None,
                               "max_lag_years": max_lag, "bound_rule": bound}
    # fill WDI names from indicator_definitions.json
    idefs = json.loads((RAW / "wb" / "indicator_definitions.json").read_text(encoding="utf-8"))
    for code, (name, _l, _b) in WDI_FIELDS.items():
        rec = idefs.get(code, {})
        variable_defs[name]["name"] = rec.get("name")
        variable_defs[name]["definition"] = rec.get("sourceNote")

    # ---------------- inventory ----------------
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    real_findex_rows = sum(1 for r in frows if r["codewb"] in real)
    cov_by_wave = defaultdict(int)
    for r in panel:
        cov_by_wave[str(r["wave"])] += 1
    detail_by_wave = defaultdict(int)
    for r in panel:
        if r.get("detail_module"):
            detail_by_wave[str(r["wave"])] += 1
    module_2024 = defaultdict(lambda: defaultdict(int))
    for r in xs:
        inc = r["income_group"]
        module_2024[inc]["n"] += 1
        if r.get("detail_module"):
            module_2024[inc]["detail"] += 1
        if r.get("mobile_money") is not None:
            module_2024[inc]["mobile"] += 1

    inv = {
        "study": "S31 global-financial-inclusion-resilience",
        "reference_year": REF_YEAR,
        "raw_manifest": "data/manifest.json",
        "raw_files": len(manifest["sources"]),
        "raw_bytes": sum(s["bytes"] for s in manifest["sources"]),
        "license_note": manifest["license_note"],
        "sources": [{"id": s["id"], "file": s["file"], "bytes": s["bytes"],
                     "records": s["records"], "sha256": s["sha256"], "note": s["note"]}
                    for s in manifest["sources"]],
        "probed_failures": manifest.get("probed_failures", []),
        "findex": {
            "raw_rows": len(frows), "real_rows": real_findex_rows,
            "real_economies": len(real), "wb_real_economies": len(wb_real),
            "non_real_codes_excluded": non_real,
            "waves": WAVES,
            "panel_rows": len(panel),
            "cross_section_rows": len(xs),
            "group_rows_2024": len(group_rows),
            "economy_coverage_rows": len(econ_cover),
            "coverage_lag_rows": len(lag_rows),
            "rows_by_wave": dict(sorted(cov_by_wave.items())),
            "detail_module_rows_by_wave": dict(sorted(detail_by_wave.items())),
            "module_2024_by_income": {k: dict(sorted(v.items())) for k, v in sorted(module_2024.items())},
            "survey_note": "The 2021 edition includes 16 economies surveyed in 2022; 2021 and 2022 "
                           "observations form one wave (no economy has both years).",
        },
        "rules": {
            "Q1_sentinel_zero_emergency_2024": {
                "rule": "In the 2024 wave, when save_any_t_d is missing AND fin24aP == fin24aN == 0, "
                        "the two zeros are set to missing (the detailed module was not administered). "
                        "All other 0 values are kept.",
                "records_set_missing": counts["Q1_sentinel_zero_emergency_2024"],
            },
            "Q2_findex_percent_bounds": {
                "rule": "Findex indicator percentages outside [0, 100] set to missing.",
                "records_set_missing": counts["findex_out_of_percent_bounds"],
            },
            "Q3_wdi_bounds": {
                "rule": "Percent-bounded WDI series outside [0, 100] set to missing; positive-only "
                        "series <= 0 set to missing; non-negative series < 0 set to missing. "
                        "Gross secondary enrollment, mobile subscriptions per 100 and credit/GDP "
                        "may legitimately exceed 100 and are not capped.",
                "records_set_missing": {k: v for k, v in sorted(counts.items())
                                        if k.startswith("wdi_out_of_bounds:")},
            },
            "Q4_wdi_lag_window": {
                "rule": "For each Findex survey year, a WDI control is the latest observation on or "
                        "before that year within 2 years (5 years for secondary enrollment, poverty "
                        "and Gini). Source year and lag are stored; no interpolation or extrapolation.",
                "core_max_lag": 2, "slow_max_lag": 5,
            },
            "Q5_real_economies": {
                "rule": "World Bank economies with a region plus Taiwan, China (TWN); the Findex CSV "
                        "reports TWN with income group High income but sector/region label High income; "
                        "geographic region is mapped to East Asia & Pacific for the region breakdown.",
                "n": len(real),
            },
            "Q6_percent_scaling": {
                "rule": "Findex country-level proportions are multiplied by 100 to percentages; "
                        "no rounding in processed files.",
            },
        },
        "units": {
            "findex_indicators": "percent of adults age 15+ (0-100)",
            "wdi_shares": "percent", "gdp_pc_ppp": "constant 2021 international $",
            "pop_total": "persons", "log_gdp_pc": "natural log of GDP per capita PPP",
            "log_pop": "natural log of population",
        },
        "variable_definitions": variable_defs,
        "extreme_thresholds": {
            "mobile_subs": {"op": ">", "value": 200},
            "mobile_money": {"op": ">", "value": 80},
            "digital_account": {"op": ">", "value": 90},
            "digital_merchant_payment": {"op": ">", "value": 90},
            "emergency_easy": {"op": ">", "value": 80},
            "emergency_very_difficult": {"op": ">", "value": 70},
            "saved_any": {"op": ">", "value": 80},
            "formal_save": {"op": ">", "value": 60},
            "formal_borrow": {"op": ">", "value": 40},
            "borrowed_any": {"op": ">", "value": 85},
            "internet_users": {"op": ">", "value": 98},
            "urban_share": {"op": ">", "value": 95},
            "gdp_pc_ppp": {"op": ">", "value": 100000},
            "poverty_3usd": {"op": ">", "value": 75},
            "gini": {"op": ">", "value": 50},
            "inflation": {"op": ">", "value": 100},
            "secondary_enroll": {"op": ">", "value": 115},
            "credit_private": {"op": ">", "value": 150},
        },
        "extreme_sensitivity_rule": "In each estimated model, a country observation is "
                                    "extreme-flagged when the outcome, focal predictor or a "
                                    "control in that model exceeds its explicit threshold "
                                    "(data_inventory.json extreme_thresholds; e.g. mobile "
                                    "subscriptions > 200 per 100, mobile money account > 80%, "
                                    "digital account > 90%, internet users > 98%). The sensitivity "
                                    "refit excludes flagged observations and stores the count. "
                                    "This is a fixed threshold rule, not a z-score rule.",
    }
    INVENTORY.write_text(json.dumps(inv, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")
    print(json.dumps({"panel_rows": len(panel), "cross_section_rows": len(xs),
                      "group_rows": len(group_rows), "coverage_rows": len(econ_cover),
                      "lag_rows": len(lag_rows),
                      "Q1_removed": counts["Q1_sentinel_zero_emergency_2024"],
                      "findex_pct_removed": counts["findex_out_of_percent_bounds"],
                      "wdi_removed": {k: v for k, v in counts.items()
                                      if k.startswith("wdi_out_of_bounds:") and v}},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
