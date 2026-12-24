#!/usr/bin/env python3
"""Build the analysis tables of Study 28 from data/raw/ (offline, deterministic).

Outputs (all under data/):
  processed/cross_section.csv   one row per country with a WHO GLASS E. coli and MRSA
                                observation (latest year per country, 2018-2024);
                                predictors are the latest available value on or before
                                the outcome year.
  processed/panel.csv           country-year panel 2016-2024 (exact-year World Bank
                                values matched to WHO GLASS outcomes).
  processed/country_coverage.csv  all 217 World Bank economies with surveillance and
                                predictor coverage flags for the gap analysis.
  data_inventory.json           honest coverage / missingness / source inventory,
                                evidence type of every variable, access failures.

Rules: no imputation, no interpolation, no fabricated rows. Missing stays missing.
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
    ("SH.H2O.BASW.ZS", "water_basic"),
    ("SH.STA.BASS.ZS", "sanitation_basic"),
    ("SH.STA.HYGN.ZS", "handwashing"),
    ("SH.IMM.IDPT", "dtp3"),
    ("SH.IMM.MEAS", "measles"),
    ("SH.XPD.CHEX.PC.CD", "health_exp_pc"),
    ("NY.GDP.PCAP.PP.CD", "gdp_pc_ppp"),
    ("SP.URB.TOTL.IN.ZS", "urban_pct"),
    ("SP.POP.TOTL", "population"),
]
GHO_OUTCOMES = [("AMR_INFECT_ECOLI", "ecoli_3gc"), ("AMR_INFECT_MRSA", "mrsa")]
GHO_AMC = [("GLASSAMC_TC", "amc_ddd")]
AWARE_MAP = {"A": "aware_access", "W": "aware_watch", "R": "aware_reserve", "O": "aware_other"}
YEARS = list(range(2000, 2025))
PANEL_YEARS = list(range(2016, 2025))

VARIABLE_NOTES = {
    "ecoli_3gc": ("WHO GLASS via WHO GHO AMR_INFECT_ECOLI",
                  "measured surveillance observation (national reporting to GLASS; reporting and testing bias possible)"),
    "mrsa": ("WHO GLASS via WHO GHO AMR_INFECT_MRSA",
             "measured surveillance observation (national reporting to GLASS; reporting and testing bias possible)"),
    "amc_ddd": ("WHO GLASS-AMC via WHO GHO GLASSAMC_TC",
                "reported national antibiotic consumption (DDD per 1,000 inhabitants per day)"),
    "aware_access": ("WHO GLASS-AMC via WHO GHO GLASSAMC_AWARE (AWaRe group A)",
                     "reported share of national antibiotic consumption in the AWaRe Access group (%)"),
    "aware_watch": ("WHO GLASS-AMC via WHO GHO GLASSAMC_AWARE (AWaRe group W)",
                    "reported share of national antibiotic consumption in the AWaRe Watch group (%)"),
    "water_basic": ("World Bank WDI SH.H2O.BASW.ZS (WHO/UNICEF JMP)",
                    "JMP modelled estimate of the population using at least basic drinking water (%)"),
    "sanitation_basic": ("World Bank WDI SH.STA.BASS.ZS (WHO/UNICEF JMP)",
                         "JMP modelled estimate of the population using at least basic sanitation (%)"),
    "handwashing": ("World Bank WDI SH.STA.HYGN.ZS (WHO/UNICEF JMP)",
                    "JMP modelled estimate of the population with basic handwashing facilities (%)"),
    "dtp3": ("World Bank WDI SH.IMM.IDPT (WHO/UNICEF WUENIC)",
             "WUENIC estimate of infants immunised with DPT3 (%)"),
    "measles": ("World Bank WDI SH.IMM.MEAS (WHO/UNICEF WUENIC)",
                "WUENIC estimate of infants immunised with a measles-containing vaccine (%)"),
    "health_exp_pc": ("World Bank WDI SH.XPD.CHEX.PC.CD (WHO GHED)",
                      "current health expenditure per capita, current US$ (national health accounts estimate)"),
    "gdp_pc_ppp": ("World Bank WDI NY.GDP.PCAP.PP.CD",
                   "GDP per capita, PPP (current international $)"),
    "urban_pct": ("World Bank WDI SP.URB.TOTL.IN.ZS", "urban population share (%)"),
    "population": ("World Bank WDI SP.POP.TOTL", "total population (persons)"),
}

# Sources probed during data collection that could NOT be downloaded. Recorded
# verbatim in the inventory so the gap is not hidden (no value is ever imputed from them).
BLOCKED_SOURCES = [
    {
        "id": "ihme:ghdx_gbd2019_amr",
        "title": "IHME GBD 2019 bacterial AMR burden estimates (country CSV, 20.9 MB public file)",
        "url": "https://ghdx.healthdata.org/record/ihme-data/global-bacterial-antimicrobial-resistance-burden-estimates-2019",
        "http_status": 403,
        "note": "GHDx refused the request (HTTP 403) from this environment; country-level "
                "IHME/GRAM mortality estimates are therefore NOT used in any regression. "
                "Only the published global headline estimates are cited in the text and are "
                "labelled explicitly as model-based estimates.",
    },
    {
        "id": "owid:grapher_global_amr_deaths",
        "title": "Our World in Data grapher CSV: global deaths attributable to / associated with AMR (IHME; University of Oxford, 2024)",
        "url": "https://ourworldindata.org/grapher/global-deaths-from-infections-attributable-to-antimicrobial-resistance.csv",
        "http_status": 403,
        "note": "OWID refused CSV export: the chart contains non-redistributable IHME data. "
                "Global model estimates are therefore quoted from the primary publication only.",
    },
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    """{(iso3, year): {var: value}} from World Bank JSON indicators."""
    data: dict = collections.defaultdict(dict)
    for code, var in WB_VARS:
        payload = json.loads((RAW / "wb" / f"{code}.json").read_text(encoding="utf-8"))
        for r in payload[1] or []:
            iso = r.get("countryiso3code")
            if not iso:
                continue
            val = r.get("value")
            if val is None:
                continue
            data[(iso, int(r["date"]))][var] = float(val)
    return data


def latest_on_or_before(data: dict, iso: str, year: int, var: str):
    for y in range(year, 1999, -1):
        v = data.get((iso, y), {}).get(var)
        if v is not None:
            return v, y
    return None, None


def load_gho() -> tuple[dict, dict, dict]:
    """(outcome series, amc series, aware series) keyed by iso3 -> {year: value}."""
    out = {}
    for code, name in GHO_OUTCOMES:
        payload = json.loads((RAW / "gho" / f"{code}.json").read_text(encoding="utf-8"))["value"]
        s = collections.defaultdict(dict)
        for r in payload:
            if r["SpatialDimType"] != "COUNTRY" or r["NumericValue"] is None:
                continue
            s[r["SpatialDim"]][int(r["TimeDim"])] = float(r["NumericValue"])
        out[name] = s
    amc = {}
    for code, name in GHO_AMC:
        payload = json.loads((RAW / "gho" / f"{code}.json").read_text(encoding="utf-8"))["value"]
        s = collections.defaultdict(dict)
        for r in payload:
            if r["SpatialDimType"] != "COUNTRY" or r["NumericValue"] is None:
                continue
            s[r["SpatialDim"]][int(r["TimeDim"])] = float(r["NumericValue"])
        amc[name] = s
    aware_raw = json.loads((RAW / "gho" / "GLASSAMC_AWARE.json").read_text(encoding="utf-8"))["value"]
    aware = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in aware_raw:
        if r["SpatialDimType"] != "COUNTRY" or r["NumericValue"] is None:
            continue
        grp = r["Dim1"].split("_")[-1]
        if grp in AWARE_MAP:
            aware[r["SpatialDim"]][int(r["TimeDim"])][AWARE_MAP[grp]] = float(r["NumericValue"])
    return out, amc, aware


def load_owid() -> dict:
    base = RAW / "owid"
    out = {}
    for slug in ["countries-enrolled-in-glass-surveillance-of-antimicrobial-consumption-and-resistance",
                 "national-system-to-monitor-spread-of-antimicrobial-resistance-in-humans",
                 "share-of-e-coli-bloodstream-infections-due-to-antimicrobial-resistant-bacteria",
                 "share-of-s-aureus-bloodstream-infections-that-are-resistant-to-antibiotics",
                 "antibiotic-consumption-rate"]:
        rows_raw = list(csv.DictReader((base / f"{slug}.csv").open(encoding="utf-8")))
        rows = []
        for r in rows_raw:
            keys = list(r.keys())
            rows.append({"entity": r[keys[0]], "code": r[keys[1]], "year": r[keys[2]],
                         "value": r[keys[3]], "column": keys[3]})
        out[slug] = rows
    return out


def _write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: ("" if r.get(c) is None else r.get(c)) for c in columns})


def _fmt(v):
    if v is None:
        return None
    if isinstance(v, float):
        return repr(round(v, 6))
    return v


def main() -> int:
    countries = load_countries()
    wb = load_wb()
    gho, amc, aware = load_gho()
    owid = load_owid()

    ecoli, mrsa = gho["ecoli_3gc"], gho["mrsa"]
    tc = amc["amc_ddd"]

    # ---------------- cross-section (countries with both GLASS outcomes) ----------
    cs_rows = []
    for iso in sorted(countries):
        if iso not in ecoli or iso not in mrsa:
            continue
        years = sorted(set(ecoli[iso]) & set(mrsa[iso]))
        if not years:
            continue
        y = years[-1]
        row = dict(countries[iso])
        row.update({
            "outcome_year": y,
            "ecoli_3gc": _fmt(ecoli[iso][y]),
            "mrsa": _fmt(mrsa[iso][y]),
            "amr_mean": _fmt(0.5 * (ecoli[iso][y] + mrsa[iso][y])),
        })
        for _code, var in WB_VARS:
            v, yy = latest_on_or_before(wb, iso, y, var)
            row[var] = _fmt(v)
            row[f"{var}_yr"] = yy
        # composites (only from observed components; missing stays missing)
        wv, sv, hv = (float(row["water_basic"]) if row["water_basic"] else None,
                      float(row["sanitation_basic"]) if row["sanitation_basic"] else None,
                      float(row["handwashing"]) if row["handwashing"] else None)
        row["wash_ws"] = _fmt((wv + sv) / 2.0) if (wv is not None and sv is not None) else None
        comps = [x for x in (wv, sv, hv) if x is not None]
        row["wash_all3"] = _fmt(sum(comps) / len(comps)) if len(comps) == 3 else None
        # antibiotic consumption and AWaRe shares (latest on or before y)
        ty = [yy for yy in tc.get(iso, {}) if yy <= y]
        if ty:
            row["amc_ddd"] = _fmt(tc[iso][max(ty)])
            row["amc_yr"] = max(ty)
        else:
            row["amc_ddd"] = None
            row["amc_yr"] = None
        ay = [yy for yy in aware.get(iso, {}) if yy <= y and aware[iso][yy]]
        if ay:
            for k in AWARE_MAP.values():
                row[k] = _fmt(aware[iso][max(ay)].get(k))
            row["aware_yr"] = max(ay)
        else:
            for k in AWARE_MAP.values():
                row[k] = None
            row["aware_yr"] = None
        for k, lk in (("gdp_pc_ppp", "log_gdp"), ("health_exp_pc", "log_health"),
                      ("population", "log_pop")):
            v = float(row[k]) if row[k] else None
            row[lk] = _fmt(math.log(v)) if v else None
        cs_rows.append({k: _fmt(v) if isinstance(v, float) else v for k, v in row.items()})

    cs_cols = (["iso3", "country", "region", "income_group", "outcome_year",
                "ecoli_3gc", "mrsa", "amr_mean"]
               + [var for _c, var in WB_VARS] + ["wash_ws", "wash_all3"]
               + ["amc_ddd", "aware_access", "aware_watch", "aware_reserve", "aware_other"]
               + ["log_gdp", "log_health", "log_pop"]
               + [f"{var}_yr" for _c, var in WB_VARS] + ["amc_yr", "aware_yr"])
    _write_csv(OUT / "cross_section.csv", cs_rows, cs_cols)

    # ---------------- panel 2016-2024 (exact-year WB match) ----------------------
    panel_rows = []
    for iso in sorted(countries):
        for y in PANEL_YEARS:
            if iso not in ecoli or y not in ecoli[iso] or iso not in mrsa or y not in mrsa[iso]:
                continue
            row = dict(countries[iso])
            row.update({"year": y, "ecoli_3gc": _fmt(ecoli[iso][y]), "mrsa": _fmt(mrsa[iso][y]),
                        "amr_mean": _fmt(0.5 * (ecoli[iso][y] + mrsa[iso][y]))})
            for _code, var in WB_VARS:
                v = wb.get((iso, y), {}).get(var)
                row[var] = _fmt(v)
            row["amc_ddd"] = _fmt(tc.get(iso, {}).get(y))
            row["aware_access"] = _fmt(aware.get(iso, {}).get(y, {}).get("aware_access"))
            wv, sv = row.get("water_basic"), row.get("sanitation_basic")
            row["wash_ws"] = (_fmt(0.5 * (float(wv) + float(sv)))
                               if wv not in (None, "") and sv not in (None, "") else None)
            for k, lk in (("gdp_pc_ppp", "log_gdp"), ("health_exp_pc", "log_health"),
                          ("population", "log_pop")):
                v = row.get(k)
                row[lk] = _fmt(math.log(float(v))) if v not in (None, "") else None
            panel_rows.append(row)
    panel_cols = (["iso3", "country", "region", "income_group", "year", "ecoli_3gc", "mrsa",
                   "amr_mean", "amc_ddd", "aware_access", "wash_ws"]
                  + [var for _c, var in WB_VARS] + ["log_gdp", "log_health", "log_pop"])
    _write_csv(OUT / "panel.csv", panel_rows, panel_cols)

    # ---------------- surveillance coverage (all WB economies) -------------------
    enrol = {r["code"]: r["value"] for r in owid[
        "countries-enrolled-in-glass-surveillance-of-antimicrobial-consumption-and-resistance"]}
    surv = {r["code"]: r["value"] for r in owid[
        "national-system-to-monitor-spread-of-antimicrobial-resistance-in-humans"]}
    cov_rows = []
    for iso in sorted(countries):
        row = dict(countries[iso])
        e_years = sorted(ecoli.get(iso, {}))
        m_years = sorted(mrsa.get(iso, {}))
        t_years = sorted(tc.get(iso, {}))
        a_years = sorted(aware.get(iso, {}))
        pop = wb.get((iso, 2024), {}).get("population")
        row.update({
            "population_2024": _fmt(pop),
            "latest_ecoli_year": e_years[-1] if e_years else None,
            "latest_mrsa_year": m_years[-1] if m_years else None,
            "n_amr_years": len(set(e_years) | set(m_years)),
            "has_ecoli": int(bool(e_years)), "has_mrsa": int(bool(m_years)),
            "has_amr": int(bool(e_years or m_years)),
            "has_amc": int(bool(t_years)), "has_aware": int(bool(a_years)),
            "has_water": int(wb.get((iso, 2024), {}).get("water_basic") is not None
                             or latest_on_or_before(wb, iso, 2024, "water_basic")[0] is not None),
            "has_sanitation": int(latest_on_or_before(wb, iso, 2024, "sanitation_basic")[0] is not None),
            "has_dtp3": int(latest_on_or_before(wb, iso, 2024, "dtp3")[0] is not None),
            "glass_enrolment_2024": enrol.get(iso, "Not listed"),
            "national_amr_system_2024": surv.get(iso, "Not listed"),
        })
        cov_rows.append(row)
    cov_cols = ["iso3", "country", "region", "income_group", "population_2024",
                "latest_ecoli_year", "latest_mrsa_year", "n_amr_years",
                "has_ecoli", "has_mrsa", "has_amr", "has_amc", "has_aware",
                "has_water", "has_sanitation", "has_dtp3",
                "glass_enrolment_2024", "national_amr_system_2024"]
    _write_csv(OUT / "country_coverage.csv", cov_rows, cov_cols)

    # ---------------- cross-check OWID mirror vs WHO GHO --------------------------
    def _owid_check(slug: str, series: dict) -> dict:
        rows = owid[slug]
        pairs = within = 0
        for r in rows:
            code = r.get("code", "")
            if len(code) != 3 or not code.isupper():
                continue
            y = int(r["year"])
            try:
                v = float(r["value"])
            except (TypeError, ValueError):
                continue
            if code in series and y in series[code]:
                pairs += 1
                within += int(abs(series[code][y] - v) < 0.05)
        return {"owid_slug": slug, "overlapping_country_years": pairs,
                "agree_within_0_05": within}

    owid_e = _owid_check("share-of-e-coli-bloodstream-infections-due-to-antimicrobial-resistant-bacteria", ecoli)
    owid_m = _owid_check("share-of-s-aureus-bloodstream-infections-that-are-resistant-to-antibiotics", mrsa)

    # ---------------- inventory ---------------------------------------------------
    cs_keys = ["ecoli_3gc", "mrsa", "amr_mean", "water_basic", "sanitation_basic",
               "handwashing", "wash_ws", "wash_all3", "dtp3", "measles",
               "gdp_pc_ppp", "health_exp_pc", "urban_pct", "population", "amc_ddd",
               "aware_access"]
    cs_missing = {}
    for k in cs_keys:
        miss = sum(1 for r in cs_rows if r.get(k) in (None, ""))
        cs_missing[k] = {"n_present": len(cs_rows) - miss, "n_missing": miss,
                         "missing_pct": round(100.0 * miss / len(cs_rows), 1)}
    years_cs = collections.Counter(r["outcome_year"] for r in cs_rows)
    panel_missing = {}
    for k in ["ecoli_3gc", "mrsa", "water_basic", "sanitation_basic", "handwashing",
              "dtp3", "measles", "health_exp_pc", "gdp_pc_ppp", "urban_pct", "population",
              "amc_ddd", "aware_access"]:
        miss = sum(1 for r in panel_rows if r.get(k) in (None, ""))
        panel_missing[k] = {"n_present": len(panel_rows) - miss, "n_missing": miss,
                            "missing_pct": round(100.0 * miss / len(panel_rows), 1)}

    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    manifest_ok = all((ROOT / s["file"]).is_file() and _sha256(ROOT / s["file"]) == s["sha256"]
                      for s in manifest["sources"])

    inventory = {
        "study": "S28 global-amr-intervention-empirical",
        "retrieved_via": "src/fetch_data.py (public, unauthenticated, zero-cost APIs)",
        "manifest_verified": manifest_ok,
        "variables": {k: {"source": s, "evidence_type": e}
                      for k, (s, e) in VARIABLE_NOTES.items()},
        "analysis_population": {
            "description": "World Bank economies with region and income group (excluding aggregates)",
            "n_economies": len(countries),
            "income_groups": dict(sorted(collections.Counter(c["income_group"] for c in countries.values()).items())),
            "regions": dict(sorted(collections.Counter(c["region"] for c in countries.values()).items())),
        },
        "sources_extracted": {
            "world_bank_indicators": [c for c, _ in WB_VARS],
            "who_gho_indicators": ["AMR_INFECT_ECOLI", "AMR_INFECT_MRSA", "GLASSAMC_TC", "GLASSAMC_AWARE"],
            "owid_charts": sorted(k for k in owid if k),
        },
        "coverage": {
            "who_glass_amr_countries_any_year": {
                "ecoli_3gc": len(ecoli), "mrsa": len(mrsa),
                "either": len(set(ecoli) | set(mrsa)),
                "observations_ecoli": sum(len(v) for v in ecoli.values()),
                "observations_mrsa": sum(len(v) for v in mrsa.values()),
                "year_range": "2016-2024",
            },
            "who_glass_amc_countries_any_year": {
                "amc_ddd": len(tc), "aware": len(aware),
                "observations_amc": sum(len(v) for v in tc.values()),
                "observations_aware_country_years": sum(len(v) for v in aware.values()),
            },
            "cross_section": {
                "n_countries": len(cs_rows),
                "outcome_year_counts": {str(k): int(v) for k, v in sorted(years_cs.items())},
                "predictor_missingness": cs_missing,
            },
            "panel": {
                "n_country_years": len(panel_rows),
                "n_countries": len({r["iso3"] for r in panel_rows}),
                "missingness": panel_missing,
            },
        },
        "cross_checks": {
            "owid_mirror_of_ecoli_vs_gho": owid_e,
            "owid_mirror_of_mrsa_vs_gho": owid_m,
        },
        "blocked_sources": BLOCKED_SOURCES,
        "imputation": "none (complete-case analysis; missing values are never imputed or interpolated)",
    }
    INVENTORY.write_text(json.dumps(inventory, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")

    print(f"cross_section: {len(cs_rows)} countries, outcome years {dict(sorted(years_cs.items()))}")
    print(f"panel: {len(panel_rows)} country-years, {len({r['iso3'] for r in panel_rows})} countries")
    print(f"coverage: {len(cov_rows)} economies; GLASS AMR countries {inventory['coverage']['who_glass_amr_countries_any_year']['either']}")
    print(f"owid cross-check ecoli: {owid_e}; mrsa: {owid_m}")
    print(f"manifest verified: {manifest_ok}; inventory written to {INVENTORY.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
