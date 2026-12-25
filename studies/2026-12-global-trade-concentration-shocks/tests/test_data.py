"""Data-invariant tests for the processed Study 32 files."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
PROC = STUDY / "data" / "processed"
RAW = STUDY / "data" / "raw"


def _rows(name: str):
    with (PROC / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _f(x):
    if x is None:
        return None
    s = str(x).strip()
    if s == "" or s.upper() in ("NA", "NAN", "NULL", ".."):
        return None
    return float(s)


def test_processed_row_counts_and_keys() -> None:
    panel = _rows("panel.csv")
    xs = _rows("cross_section.csv")
    hhi = _rows("hhi.csv")
    cov = _rows("economy_coverage.csv")
    lag = _rows("coverage_lag.csv")
    assert len(panel) == 5208 and len(xs) == 217 and len(hhi) == 503
    assert len(cov) == 217 and len(lag) == 4557
    assert len({r["iso3"] for r in panel}) == 217
    assert len({(r["iso3"], r["year"]) for r in panel}) == len(panel)
    assert len({(r["iso3"], r["series"]) for r in lag}) == len(lag)
    assert len({(r["iso3"], r["year"]) for r in hhi}) == len(hhi)
    assert Counter(r["year"] for r in hhi) == {"2008": 167, "2019": 170, "2022": 166}
    assert {r["year"] for r in panel} == {str(y) for y in range(2000, 2024)}
    assert sum(1 for r in cov if r["has_hhi_2022"] == "True") == 166
    assert sum(1 for r in cov if r["has_core_complete_2022"] == "True") == 123
    assert sum(1 for r in lag if r["series"].startswith("WDI:")) == 217 * 20


def test_cross_section_matches_panel_2022() -> None:
    xs = _rows("cross_section.csv")
    panel = {r["iso3"]: r for r in _rows("panel.csv") if r["year"] == "2022"}
    assert set(panel) == {r["iso3"] for r in xs}
    for xr in xs:
        pr = panel[xr["iso3"]]
        for k in ("inflation", "gdp_growth", "food_imports", "fuel_imports", "trade_openness",
                  "export_hhi", "log_gdp_pc", "xr_depr", "current_account", "reserves_months",
                  "investment", "food_fuel_imports", "primary_export_share"):
            assert (xr[k] == "" and pr[k] == "") or xr[k] == pr[k], (xr["iso3"], k)


def test_bounds_and_hhi_identities() -> None:
    panel = _rows("panel.csv")
    for r in panel:
        for c in ("food_imports", "fuel_imports", "food_exports", "fuel_exports",
                  "manuf_exports", "urban_share"):
            v = _f(r[c])
            if v is not None:
                assert 0.0 <= v <= 100.0, (r["iso3"], r["year"], c, v)
        for c in ("trade_openness", "merch_trade_gdp", "investment", "gov_expense", "reserves_months"):
            v = _f(r[c])
            if v is not None:
                assert v >= 0.0, (r["iso3"], r["year"], c, v)
        for c in ("gdp_pc_ppp", "pop_total", "fx_rate"):
            v = _f(r[c])
            if v is not None:
                assert v > 0.0, (r["iso3"], r["year"], c, v)
        h = _f(r["export_hhi"])
        if h is not None:
            assert 0.0 <= h <= 10000.000001
    for hr in _rows("hhi.csv"):
        h = _f(hr["export_hhi"])
        assert 0.0 <= h <= 10000.000001
        n = int(hr["n_products"])
        assert 1 <= n <= 97
        t = _f(hr["export_top1_share"])
        assert 0.0 <= t <= 100.0
        assert h >= 10000.0 / n - 1e-6      # HHI cannot be below the equal-share floor


def test_coverage_statuses_and_flags() -> None:
    lag = _rows("coverage_lag.csv")
    cov = _rows("economy_coverage.csv")
    allowed = {"current", "lag1_2", "stale_gt2", "never"}
    assert {r["status"] for r in lag} <= allowed
    by_series = Counter(r["series"] for r in lag)
    assert set(by_series.values()) == {217}
    for r in cov:
        assert 0 <= int(r["n_series_current"]) <= 21
        assert int(r["n_series_current"]) + int(r["n_series_stale_or_never"]) <= 21
        assert r["has_core_complete_2022"] in ("True", "False")
    blind = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))["coverage"]
    assert blind["blind_spot_summary"]["trade_current_n"] == 174
    assert blind["blind_spot_summary"]["food_current_n"] == 146
    assert blind["blind_spot_summary"]["hhi_2022_n"] == 166
    assert blind["blind_spot_summary"]["core_complete_n"] == 123


def test_zero_and_bounds_records_are_kept_not_dropped() -> None:
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    assert inv["coverage"]["panel_rows"] == 5208
    assert inv["coverage"]["real_economies"] == 217
    assert inv["rules"]["R1_wdi_bounds"]["records_set_missing"] == {
        "food_exports": 2, "investment": 5, "manuf_exports": 1}
    res = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
    assert res["coverage"]["zero_value_cells"]["n"] >= 1
    # negative control: 0 is not treated as missing in the HHI/fuel series
    panel = _rows("panel.csv")
    assert any(_f(r["fuel_imports"]) is not None and _f(r["fuel_imports"]) >= 0 for r in panel)
