#!/usr/bin/env python3
"""Build the analysis tables of Study 29 from data/raw/ (offline, deterministic).

Outputs (all under data/):
  processed/cross_section.csv      one row per World Bank economy (217), reference year
                                   2023: every variable is the latest available value on or
                                   before 2023 (no imputation, no interpolation).
  processed/panel.csv              217 economies x 2000-2023 (5,208 country-years),
                                   exact-year values.
  processed/country_coverage.csv   217 economies with 2023 data-coverage flags for the
                                   fiscal, health and labour series (blind-spot analysis).
  processed/un_wpp_country.csv     UN WPP 2024 (OWID mirror) 65+ share 1950-2100 per
                                   ISO3 country: observed and projected, with the years
                                   in which the 65+ share crosses 7%, 14% and 20%.
  processed/un_wpp_aggregates.csv  the same series for World and the four World Bank
                                   income aggregates carried in the OWID file.
  data_inventory.json              honest coverage / missingness / source inventory,
                                   evidence type of every variable, cross-checks and
                                   access failures.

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
    ("SP.POP.65UP.TO.ZS", "pop_65plus"),
    ("SP.POP.1564.TO.ZS", "pop_1564"),
    ("SP.POP.DPND.OL", "old_dep"),
    ("SP.POP.DPND", "total_dep"),
    ("SP.DYN.TFRT.IN", "fertility"),
    ("SP.DYN.LE00.IN", "life_exp"),
    ("SP.POP.TOTL", "population"),
    ("SP.URB.TOTL.IN.ZS", "urban_pct"),
    ("NY.GDP.PCAP.PP.KD", "gdp_pc"),
    ("NY.GDP.MKTP.KD.ZG", "gdp_growth"),
    ("SH.XPD.CHEX.GD.ZS", "health_exp_gdp"),
    ("SH.XPD.GHED.GD.ZS", "gov_health_gdp"),
    ("SH.XPD.CHEX.PC.CD", "health_exp_pc"),
    ("SH.XPD.OOPC.CH.ZS", "oop_health_pct"),
    ("SL.TLF.CACT.FE.ZS", "flfp"),
    ("SL.TLF.CACT.ZS", "lfp_total"),
    ("SL.TLF.CACT.MA.ZS", "mlfp"),
    ("SL.EMP.TOTL.SP.ZS", "emp_ratio"),
    ("SL.UEM.TOTL.ZS", "unemployment"),
    ("GC.TAX.TOTL.GD.ZS", "tax_gdp"),
    ("GC.DOD.TOTL.GD.ZS", "gov_debt_wb"),
]
IMF_VARS = [("GGXWDG_NGDP", "gov_debt_gdp"), ("rev", "gov_rev_gdp"), ("exp", "gov_exp_gdp")]

REF_YEAR = 2023
PANEL_YEARS = list(range(2000, 2024))
THRESHOLDS = (7.0, 14.0, 20.0)
OWID_AGG_CODES = {"OWID_WRL": "World", "OWID_HIC": "High income",
                  "OWID_UMC": "Upper middle income", "OWID_LMC": "Lower middle income",
                  "OWID_LIC": "Low income"}

VARIABLE_NOTES = {
    "pop_65plus": ("World Bank WDI SP.POP.65UP.TO.ZS (UN Population Division WPP 2024)",
                   "national population estimate (% of total population)"),
    "pop_1564": ("World Bank WDI SP.POP.1564.TO.ZS (UN Population Division WPP 2024)",
                 "national population estimate (% of total population)"),
    "old_dep": ("World Bank WDI SP.POP.DPND.OL (UN Population Division WPP 2024)",
                "age dependency ratio, old (population 65+ per 100 population 15-64)"),
    "total_dep": ("World Bank WDI SP.POP.DPND (UN Population Division WPP 2024)",
                  "age dependency ratio (population <15 or 65+ per 100 population 15-64)"),
    "fertility": ("World Bank WDI SP.DYN.TFRT.IN (UN Population Division WPP 2024)",
                  "total fertility rate (births per woman)"),
    "life_exp": ("World Bank WDI SP.DYN.LE00.IN (UN Population Division WPP 2024)",
                 "life expectancy at birth (years)"),
    "population": ("World Bank WDI SP.POP.TOTL", "total population (persons)"),
    "urban_pct": ("World Bank WDI SP.URB.TOTL.IN.ZS (UN Population Division)",
                  "urban population share (%)"),
    "gdp_pc": ("World Bank WDI NY.GDP.PCAP.PP.KD", "GDP per capita, PPP (constant 2021 international $)"),
    "gdp_growth": ("World Bank WDI NY.GDP.MKTP.KD.ZG", "real GDP growth (annual %)"),
    "health_exp_gdp": ("World Bank WDI SH.XPD.CHEX.GD.ZS (WHO GHED)",
                       "current health expenditure (% of GDP), national health accounts estimate"),
    "gov_health_gdp": ("World Bank WDI SH.XPD.GHED.GD.ZS (WHO GHED)",
                       "domestic general government health expenditure (% of GDP)"),
    "pub_health_share": ("derived: 100 * SH.XPD.GHED.GD.ZS / SH.XPD.CHEX.GD.ZS (WHO GHED)",
                         "domestic general government share of current health expenditure (%)"),
    "health_exp_pc": ("World Bank WDI SH.XPD.CHEX.PC.CD (WHO GHED)",
                      "current health expenditure per capita (current US$)"),
    "oop_health_pct": ("World Bank WDI SH.XPD.OOPC.CH.ZS (WHO GHED)",
                       "out-of-pocket share of current health expenditure (%)"),
    "flfp": ("World Bank WDI SL.TLF.CACT.FE.ZS (ILO modelled estimate)",
             "female labour force participation (% of female population 15+)"),
    "lfp_total": ("World Bank WDI SL.TLF.CACT.ZS (ILO modelled estimate)",
                  "total labour force participation (% of population 15+)"),
    "mlfp": ("World Bank WDI SL.TLF.CACT.MA.ZS (ILO modelled estimate)",
             "male labour force participation (% of male population 15+)"),
    "emp_ratio": ("World Bank WDI SL.EMP.TOTL.SP.ZS (ILO modelled estimate)",
                  "employment-to-population ratio, 15+ (%)"),
    "unemployment": ("World Bank WDI SL.UEM.TOTL.ZS (ILO modelled estimate)",
                     "unemployment rate (% of labour force)"),
    "tax_gdp": ("World Bank WDI GC.TAX.TOTL.GD.ZS (IMF/World Bank)",
                "tax revenue (% of GDP), central or general government as reported"),
    "gov_debt_wb": ("World Bank WDI GC.DOD.TOTL.GD.ZS",
                    "central government debt, total (% of GDP); sparse, 86 of 217 economies have a "
                    "latest value on or before 2023 (40 in 2023 exactly)"),
    "gov_debt_gdp": ("IMF DataMapper GGXWDG_NGDP (World Economic Outlook database)",
                     "general government gross debt (% of GDP); WEO historical/estimate years only"),
    "gov_rev_gdp": ("IMF DataMapper rev (World Economic Outlook database)",
                    "general government revenue (% of GDP); 151 economies"),
    "gov_exp_gdp": ("IMF DataMapper exp (World Economic Outlook database)",
                    "general government expenditure (% of GDP); 151 economies"),
    "un_wpp_share65": ("Our World in Data mirror of UN World Population Prospects 2024 "
                       "(population-by-age-group-with-projections)",
                       "65+ share of total population, UN WPP 2024 (estimates 1950-2023, "
                       "medium-variant projection 2024-2100)"),
    "median_age_un": ("Our World in Data mirror of UN World Population Prospects 2024 (median-age)",
                      "median age (years), UN WPP 2024 estimates and medium-variant projection"),
}

# Sources probed during data collection that could NOT be collected. Recorded verbatim so
# the gap is not hidden (no value is ever imputed from them).
BLOCKED_SOURCES = [
    {
        "id": "un:dataportalapi_wpp2024",
        "title": "UN Population Division Data Portal API (World Population Prospects 2024)",
        "url": "https://population.un.org/dataportalapi/api/v1/data/indicators/49/locations/410/start/2024/end/2024",
        "http_status": 401,
        "note": "The machine-readable UN Population Division API refused the unauthenticated "
                "request (HTTP 401); the study therefore uses the OWID mirror of UN WPP 2024 "
                "(population by age group, median age, fertility) for the 1950-2100 series "
                "and the World Bank WDI copies of UN WPP for 2000-2024. No value is imputed "
                "from the API.",
    },
    {
        "id": "oecd:sdmx_socx_pensions",
        "title": "OECD SDMX API: social expenditure (SOCX) / old-age pension spending",
        "url": "https://sdmx.oecd.org/public/rest/data/OECD.ELS.SPD,DSD_SOCX_AGGREGATE@DF_SOCX_AGG,1.1/.?startPeriod=2020&format=csvfilewithlabels",
        "http_status": 404,
        "note": "The probed OECD SDMX endpoint returned HTTP 404 (invalid dataflow key); no OECD "
                "pension-spending series is therefore used. Public pension spending by age is "
                "not analysed in any regression.",
    },
    {
        "id": "owid:old-age-dependency-ratio",
        "title": "OWID grapher CSV: old-age dependency ratio",
        "url": "https://ourworldindata.org/grapher/old-age-dependency-ratio.csv?csvType=full",
        "http_status": 404,
        "note": "Chart slug not available (HTTP 404). Old-age dependency is taken from World "
                "Bank WDI SP.POP.DPND.OL instead.",
    },
    {
        "id": "owid:life-expectancy-at-age-65",
        "title": "OWID grapher CSV: life expectancy at age 65",
        "url": "https://ourworldindata.org/grapher/life-expectancy-at-age-65.csv?csvType=full",
        "http_status": 404,
        "note": "Chart slug not available (HTTP 404). Life expectancy at birth (WDI SP.DYN.LE00.IN) "
                "is the life-expectancy variable used.",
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


def load_imf() -> dict:
    """{(iso3, year): {var: value}} from the IMF DataMapper JSON payloads."""
    data: dict = collections.defaultdict(dict)
    for ind, var in IMF_VARS:
        payload = json.loads((RAW / "imf" / f"{ind}.json").read_text(encoding="utf-8"))
        vals = payload.get("values", {}).get(ind, {})
        for iso, series in vals.items():
            if not isinstance(series, dict):
                continue
            for ys, v in series.items():
                if v is None:
                    continue
                data[(iso, int(ys))][var] = float(v)
    return data


def load_un_wpp():
    """UN WPP 2024 (OWID mirror) 65+ share per ISO3 code and year, 1950-2100.

    Returns (countries, aggregates, median_age, fertility) where countries/aggregates map
    code -> {year: share}; median_age/fertility map code -> {year: value}.
    """
    rows = list(csv.DictReader((RAW / "owid" / "population-by-age-group-with-projections.csv")
                               .open(encoding="utf-8")))
    share: dict = collections.defaultdict(dict)
    years_seen: dict = {}
    for r in rows:
        code = r["Code"]
        y = int(r["Year"])
        if r["Ages 65+"] not in (None, ""):
            total, old = float(r["Total"]), float(r["Ages 65+"])
            share[code][y] = 100.0 * old / total
            years_seen.setdefault(code, {})["est_max"] = max(years_seen.get(code, {}).get("est_max", 0), y)
        elif r["Ages 65+ (Projected)"] not in (None, ""):
            total, old = float(r["Total (Projected)"]), float(r["Ages 65+ (Projected)"])
            share[code][y] = 100.0 * old / total
            d = years_seen.setdefault(code, {})
            d["proj_min"] = min(d.get("proj_min", 9999), y)

    def _series(path: Path, col: str) -> dict:
        out: dict = collections.defaultdict(dict)
        for r in csv.DictReader(path.open(encoding="utf-8")):
            v = r.get(col, "")
            if v not in (None, ""):
                out[r["Code"]][int(r["Year"])] = float(v)
        return out

    med = _series(RAW / "owid" / "median-age.csv", "Median age")
    for code in med:
        # projection column carries projected years only; merge it where the estimate is blank
        pass
    rows_med = list(csv.DictReader((RAW / "owid" / "median-age.csv").open(encoding="utf-8")))
    for r in rows_med:
        v = r["Median age"] if r["Median age"] not in (None, "") else r["Median age (Projected)"]
        if v not in (None, ""):
            med[r["Code"]][int(r["Year"])] = float(v)
    fert = _series(RAW / "owid" / "children-per-woman.csv", "Fertility rate")
    countries, aggregates = {}, {}
    for code, s in share.items():
        if code in OWID_AGG_CODES:
            aggregates[OWID_AGG_CODES[code]] = s
        elif len(code) == 3 and code.isalpha() and code.isupper():
            countries[code] = s
    return countries, aggregates, med, fert, years_seen


def crossing_year(series: dict, threshold: float, y0: int = 1950, y1: int = 2100):
    """First year in which the share is >= threshold (None if never reached)."""
    for y in range(y0, y1 + 1):
        v = series.get(y)
        if v is not None and v >= threshold:
            return y
    return None


def latest_on_or_before(data: dict, iso: str, year: int, var: str):
    for y in range(year, 1999, -1):
        v = data.get((iso, y), {}).get(var)
        if v is not None:
            return v, y
    return None, None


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


# Documented data-quality bounds. Values outside these bounds are numerically impossible
# percentages of GDP in the World Bank source files and are set to missing (never imputed);
# every excluded record is listed in data_inventory.json under data_quality_flags.
QUALITY_BOUNDS = {"tax_gdp": 100.0, "gov_debt_wb": 300.0}


def sanitize(row: dict, iso: str, scope: str, flags: list) -> None:
    """Set numerically impossible % of GDP values to missing and record the excluded record.

    The recorded ``year`` is the year of the source value that was excluded. In the
    cross-section the value is the latest observation on or before the reference year, so
    it can come from an earlier year (SOM central debt: source year 2022 carried into the
    2023 cross-section); the flag keeps that source year. ``scopes`` lists the tables that
    use the record ("cross-section", "panel"); a record used in both appears once.
    """
    for var, upper in QUALITY_BOUNDS.items():
        v = row.get(var)
        if v not in (None, "") and float(v) > upper:
            yr = row.get(f"{var}_yr", row.get("year"))
            yr = int(yr) if yr not in (None, "") else None
            entry = next((f for f in flags if f["iso3"] == iso and f["variable"] == var
                          and f["year"] == yr and abs(f["value"] - float(v)) < 1e-9), None)
            if entry is None:
                flags.append({"iso3": iso, "variable": var, "year": yr, "value": float(v),
                              "scopes": [scope],
                              "rule": f"value > {upper:g} (numerically implausible % of GDP); set to missing"})
            elif scope not in entry["scopes"]:
                entry["scopes"].append(scope)
            row[var] = None
            yr_key = f"{var}_yr"
            if yr_key in row:
                row[yr_key] = None


def main() -> int:
    countries = load_countries()
    wb = load_wb()
    imf = load_imf()
    un_countries, un_agg, median_age, un_fert, un_years = load_un_wpp()

    # ---------------- cross-section (reference year 2023) ------------------------
    cs_rows = []
    data_quality_flags: list = []
    lags: dict = collections.defaultdict(list)
    for iso in sorted(countries):
        row = dict(countries[iso])
        row["ref_year"] = REF_YEAR
        for _code, var in WB_VARS:
            v, yy = latest_on_or_before(wb, iso, REF_YEAR, var)
            row[var] = _fmt(v)
            row[f"{var}_yr"] = yy
        for _ind, var in IMF_VARS:
            v, yy = latest_on_or_before(imf, iso, REF_YEAR, var)
            row[var] = _fmt(v)
            row[f"{var}_yr"] = yy
        sanitize(row, iso, "cross-section", data_quality_flags)
        for _c, var in WB_VARS:
            if row.get(var) is not None:
                lags[var].append(REF_YEAR - int(row[f"{var}_yr"]))
        for _i, var in IMF_VARS:
            if row.get(var) is not None:
                lags[var].append(REF_YEAR - int(row[f"{var}_yr"]))
        # derived public share of health spending (only from observed components)
        he, gh = row.get("health_exp_gdp"), row.get("gov_health_gdp")
        if he not in (None, "") and gh not in (None, "") and float(he) > 0:
            row["pub_health_share"] = _fmt(100.0 * float(gh) / float(he))
        else:
            row["pub_health_share"] = None
        for k, lk in (("gdp_pc", "log_gdp"), ("population", "log_pop"),
                      ("health_exp_pc", "log_health_pc")):
            v = row.get(k)
            row[lk] = _fmt(math.log(float(v))) if v not in (None, "") and float(v) > 0 else None
        # UN WPP projections for the same country (clearly labelled)
        s = un_countries.get(iso, {})
        row["un_share65_2023"] = _fmt(s.get(2023))
        row["un_share65_2050_proj"] = _fmt(s.get(2050))
        cs_rows.append(row)

    cs_cols = (["iso3", "country", "region", "income_group", "ref_year"]
               + [var for _c, var in WB_VARS] + ["pub_health_share"]
               + [var for _i, var in IMF_VARS]
               + ["log_gdp", "log_pop", "log_health_pc",
                  "un_share65_2023", "un_share65_2050_proj"]
               + [f"{var}_yr" for _c, var in WB_VARS]
               + [f"{var}_yr" for _i, var in IMF_VARS])
    _write_csv(OUT / "cross_section.csv", cs_rows, cs_cols)

    # ---------------- panel 2000-2023 (exact-year values) ------------------------
    panel_rows = []
    for iso in sorted(countries):
        for y in PANEL_YEARS:
            w = wb.get((iso, y), {})
            m = imf.get((iso, y), {})
            if not w and not m:
                continue
            row = dict(countries[iso])
            row["year"] = y
            for _c, var in WB_VARS:
                row[var] = _fmt(w.get(var))
            for _i, var in IMF_VARS:
                row[var] = _fmt(m.get(var))
            sanitize(row, iso, "panel", data_quality_flags)
            he, gh = row.get("health_exp_gdp"), row.get("gov_health_gdp")
            row["pub_health_share"] = (_fmt(100.0 * float(gh) / float(he))
                                       if he not in (None, "") and gh not in (None, "")
                                       and float(he) > 0 else None)
            for k, lk in (("gdp_pc", "log_gdp"), ("population", "log_pop"),
                          ("health_exp_pc", "log_health_pc")):
                v = row.get(k)
                row[lk] = _fmt(math.log(float(v))) if v not in (None, "") and float(v) > 0 else None
            panel_rows.append(row)
    panel_cols = (["iso3", "country", "region", "income_group", "year"]
                  + [var for _c, var in WB_VARS] + ["pub_health_share"]
                  + [var for _i, var in IMF_VARS]
                  + ["log_gdp", "log_pop", "log_health_pc"])
    _write_csv(OUT / "panel.csv", panel_rows, panel_cols)

    # ---------------- UN WPP transition table -------------------------------------
    trans_rows = []
    for iso in sorted(countries):
        s = un_countries.get(iso, {})
        if not s:
            continue
        row = dict(countries[iso])
        row["share65_2000"] = _fmt(s.get(2000))
        row["share65_2023"] = _fmt(s.get(2023))
        row["share65_2050_proj"] = _fmt(s.get(2050))
        row["median_age_2023"] = _fmt(median_age.get(iso, {}).get(2023))
        row["fertility_2023"] = _fmt(un_fert.get(iso, {}).get(2023))
        ys = {}
        for th in THRESHOLDS:
            yr = crossing_year(s, th)
            key = f"year{int(th)}"
            row[key] = yr
            ys[th] = yr
        for a, b, name in ((7.0, 14.0, "speed_7_14"), (14.0, 20.0, "speed_14_20")):
            if ys[a] is not None and ys[b] is not None:
                row[name] = int(ys[b] - ys[a])
            else:
                row[name] = None
        for th in THRESHOLDS:
            yr = ys[th]
            row[f"year{int(th)}_projected"] = (None if yr is None else int(yr > 2023))
        row["est_max_year"] = un_years.get(iso, {}).get("est_max")
        row["proj_min_year"] = un_years.get(iso, {}).get("proj_min")
        trans_rows.append(row)
    trans_cols = (["iso3", "country", "region", "income_group",
                   "share65_2000", "share65_2023", "share65_2050_proj",
                   "median_age_2023", "fertility_2023",
                   "year7", "year14", "year20", "speed_7_14", "speed_14_20",
                   "year7_projected", "year14_projected", "year20_projected",
                   "est_max_year", "proj_min_year"])
    _write_csv(OUT / "un_wpp_country.csv", trans_rows, trans_cols)

    agg_rows = []
    for name in ["World", "High income", "Upper middle income", "Lower middle income", "Low income"]:
        s = un_agg.get(name, {})
        row = {"aggregate": name, "share65_2000": _fmt(s.get(2000)),
               "share65_2023": _fmt(s.get(2023)), "share65_2050_proj": _fmt(s.get(2050))}
        for th in THRESHOLDS:
            row[f"year{int(th)}"] = crossing_year(s, th)
        agg_rows.append(row)
    agg_cols = ["aggregate", "share65_2000", "share65_2023", "share65_2050_proj",
                "year7", "year14", "year20"]
    _write_csv(OUT / "un_wpp_aggregates.csv", agg_rows, agg_cols)

    # yearly 65+ share series for the trajectory figure (1950-2100)
    series_rows = []
    for code in ("KOR", "JPN", "DEU", "CHN", "IND", "USA"):
        s = un_countries.get(code, {})
        name = countries.get(code, {}).get("country", code)
        for y in range(1950, 2101):
            if y in s:
                series_rows.append({"code": code, "name": name, "year": y,
                                    "share65": _fmt(s[y]), "projected": int(y > 2023)})
    s = un_agg.get("World", {})
    for y in range(1950, 2101):
        if y in s:
            series_rows.append({"code": "WORLD", "name": "World", "year": y,
                                "share65": _fmt(s[y]), "projected": int(y > 2023)})
    _write_csv(OUT / "un_wpp_series.csv", series_rows,
               ["code", "name", "year", "share65", "projected"])

    # ---------------- coverage / blind spots (217 economies) ----------------------
    cov_rows = []
    for iso in sorted(countries):
        r = next(x for x in cs_rows if x["iso3"] == iso)
        row = dict(countries[iso])
        row["population_2023"] = r["population"]
        row["pop_65plus_2023"] = r["pop_65plus"]
        row["old_dep_2023"] = r["old_dep"]
        flags = {
            "has_health": r["health_exp_gdp"], "has_gov_health": r["gov_health_gdp"],
            "has_pub_share": r["pub_health_share"], "has_gdp": r["gdp_pc"],
            "has_growth": r["gdp_growth"], "has_tax": r["tax_gdp"],
            "has_debt_wb": r["gov_debt_wb"], "has_debt_imf": r["gov_debt_gdp"],
            "has_rev_imf": r["gov_rev_gdp"], "has_flfp": r["flfp"],
            "has_emp": r["emp_ratio"], "has_life_exp": r["life_exp"],
            "has_fertility": r["fertility"],
        }
        for k, v in flags.items():
            row[k] = int(v not in (None, ""))
        # a fiscal/labour blind spot: missing any of health spending, IMF debt, IMF revenue
        # and female labour force participation in the 2023 cross-section
        row["has_any_fiscal_health_labour"] = int(all(
            row[k] for k in ("has_health", "has_debt_imf", "has_rev_imf", "has_flfp")))
        row["missing_any_fiscal_health_labour"] = 1 - row["has_any_fiscal_health_labour"]
        # tax revenue is missing more widely; a stricter gap adds tax or revenue plus health
        row["has_full_fiscal"] = int(all(row[k] for k in
                                         ("has_health", "has_debt_imf", "has_rev_imf",
                                          "has_flfp", "has_tax")))
        cov_rows.append(row)
    cov_cols = (["iso3", "country", "region", "income_group", "population_2023",
                 "pop_65plus_2023", "old_dep_2023",
                 "has_health", "has_gov_health", "has_pub_share", "has_gdp", "has_growth",
                 "has_tax", "has_debt_wb", "has_debt_imf", "has_rev_imf", "has_flfp",
                 "has_emp", "has_life_exp", "has_fertility",
                 "has_any_fiscal_health_labour", "missing_any_fiscal_health_labour",
                 "has_full_fiscal"])
    _write_csv(OUT / "country_coverage.csv", cov_rows, cov_cols)

    # ---------------- cross-checks -------------------------------------------------
    # 1. OWID/UN WPP 65+ share 2023 vs World Bank 65+ share 2023
    diffs = []
    for r in cs_rows:
        wb65, un65 = r.get("pop_65plus"), r.get("un_share65_2023")
        if wb65 not in (None, "") and un65 not in (None, ""):
            diffs.append((float(wb65), float(un65)))
    n_cc = len(diffs)
    mad = sum(abs(a - b) for a, b in diffs) / n_cc if n_cc else None
    maxd = max(abs(a - b) for a, b in diffs) if n_cc else None
    within = sum(1 for a, b in diffs if abs(a - b) < 0.05)
    # 2. IMF debt vs WB central government debt (both present, 2023 cross-section)
    pairs = [(float(r["gov_debt_gdp"]), float(r["gov_debt_wb"])) for r in cs_rows
             if r.get("gov_debt_gdp") not in (None, "") and r.get("gov_debt_wb") not in (None, "")]
    corr_dw = None
    if len(pairs) > 2:
        xs = [a for a, _b in pairs]
        ys = [b for _a, b in pairs]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
        sy = math.sqrt(sum((y - my) ** 2 for y in ys))
        corr_dw = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy) if sx and sy else None

    # ---------------- inventory ---------------------------------------------------
    cs_keys = ["pop_65plus", "old_dep", "total_dep", "fertility", "life_exp", "gdp_pc",
               "gdp_growth", "health_exp_gdp", "gov_health_gdp", "pub_health_share",
               "oop_health_pct", "flfp", "lfp_total", "emp_ratio", "unemployment",
               "tax_gdp", "gov_debt_wb", "gov_debt_gdp", "gov_rev_gdp", "gov_exp_gdp"]
    cs_missing = {}
    for k in cs_keys:
        miss = sum(1 for r in cs_rows if r.get(k) in (None, ""))
        cs_missing[k] = {"n_present": len(cs_rows) - miss, "n_missing": miss,
                         "missing_pct": round(100.0 * miss / len(cs_rows), 1)}
    panel_missing = {}
    for k in cs_keys:
        miss = sum(1 for r in panel_rows if r.get(k) in (None, ""))
        panel_missing[k] = {"n_present": len(panel_rows) - miss, "n_missing": miss,
                            "missing_pct": round(100.0 * miss / len(panel_rows), 1)}

    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    manifest_ok = all((ROOT / s["file"]).is_file() and _sha256(ROOT / s["file"]) == s["sha256"]
                      for s in manifest["sources"])

    inventory = {
        "study": "S29 global-aging-fiscal-sustainability",
        "retrieved_via": "src/fetch_data.py (public, unauthenticated, zero-cost APIs)",
        "manifest_verified": manifest_ok,
        "reference_year": REF_YEAR,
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
            "imf_datamapper": [i for i, _ in IMF_VARS],
            "owid_charts": sorted(OWID_SLUGS_KEYS),
        },
        "coverage": {
            "un_wpp_countries": {
                "n_iso3_countries": len(un_countries),
                "n_in_world_bank_economies": len(set(un_countries) & set(countries)),
                "year_range_estimates": "1950-2023",
                "year_range_projection": "2024-2100 (medium variant)",
                "n_countries_with_share65_rows": len(trans_rows),
            },
            "cross_section": {
                "n_economies": len(cs_rows),
                "variable_missingness": cs_missing,
                "max_lag_years": {k: (max(v) if v else None) for k, v in sorted(lags.items())},
                "n_with_lag_gt_0": {k: sum(1 for x in v if x > 0) for k, v in sorted(lags.items())},
                "n_with_lag_gt_2": {k: sum(1 for x in v if x > 2) for k, v in sorted(lags.items())},
                "lag_definition": "lag = reference year (2023) minus the year of the source value used "
                                  "(cross-section: latest observation on or before 2023, so lag >= 0)",
            },
            "panel": {
                "n_country_years": len(panel_rows),
                "n_countries": len({r["iso3"] for r in panel_rows}),
                "years": [min(PANEL_YEARS), max(PANEL_YEARS)],
                "missingness": panel_missing,
            },
            "coverage_flags_2023": {
                k: sum(int(r[k]) for r in cov_rows)
                for k in ("has_health", "has_gov_health", "has_pub_share", "has_gdp", "has_growth",
                          "has_tax", "has_debt_wb", "has_debt_imf", "has_rev_imf", "has_flfp",
                          "has_emp", "has_life_exp", "has_fertility",
                          "has_any_fiscal_health_labour", "has_full_fiscal")
            },
        },
        "cross_checks": {
            "un_wpp_vs_wb_share65_2023": {
                "n_overlap": n_cc, "mean_abs_diff_pp": round(mad, 4) if mad is not None else None,
                "max_abs_diff_pp": round(maxd, 4) if maxd is not None else None,
                "n_within_0_05pp": within,
            },
            "imf_debt_vs_wb_central_debt_2023": {
                "n_overlap": len(pairs),
                "pearson_r": round(corr_dw, 3) if corr_dw is not None else None,
                "note": "IMF general government gross debt vs World Bank central government debt; "
                        "definitions differ (general vs central government).",
            },
        },
        "blocked_sources": BLOCKED_SOURCES,
        "data_quality_flags": data_quality_flags,
        "data_quality_flag_counts": {
            "unique_source_records": len(data_quality_flags),
            "cross_section": sum(1 for f in data_quality_flags if "cross-section" in f["scopes"]),
            "panel": sum(1 for f in data_quality_flags if "panel" in f["scopes"]),
            "note": "data_quality_flags lists each excluded source record once (iso3, variable, source "
                    "year); the cross-section uses 2 of them (SOM tax 2023 and SOM central debt 2022, "
                    "the latest observation on or before 2023) and the 2000-2023 panel uses 12",
        },
        "imputation": "none (complete-case analysis; missing values are never imputed or interpolated)",
    }
    INVENTORY.write_text(json.dumps(inventory, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")

    print(f"cross_section: {len(cs_rows)} economies, reference year {REF_YEAR}")
    print(f"panel: {len(panel_rows)} country-years, {len({r['iso3'] for r in panel_rows})} countries")
    print(f"un_wpp_country: {len(trans_rows)} countries; aggregates {len(agg_rows)}; series rows {len(series_rows)}")
    print(f"coverage flags 2023: {inventory['coverage']['coverage_flags_2023']}")
    print(f"cross-check share65: {inventory['cross_checks']['un_wpp_vs_wb_share65_2023']}")
    print(f"cross-check debt: {inventory['cross_checks']['imf_debt_vs_wb_central_debt_2023']}")
    print(f"manifest verified: {manifest_ok}")
    return 0


OWID_SLUGS_KEYS = ["population-by-age-group-with-projections", "median-age", "children-per-woman"]


if __name__ == "__main__":
    raise SystemExit(main())
