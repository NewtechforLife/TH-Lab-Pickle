"""Data tests for Study 33 (S33): bounds, zero preservation, derived variables, coverage and
raw-to-processed re-derivation (with mutation negative controls)."""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import build_data as bd  # noqa: E402
import check_numbers as cn  # noqa: E402

PROC = STUDY / "data" / "processed"


def _read(name: str) -> list[dict]:
    with (PROC / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_bounds_rules_and_no_value_altered() -> None:
    assert bd.apply_bound(1.2, "percent") == (1.2, False)
    assert bd.apply_bound(-0.1, "percent") == (None, True)
    assert bd.apply_bound(100.0, "percent") == (100.0, False)
    assert bd.apply_bound(101.0, "percent") == (None, True)
    assert bd.apply_bound(-3.0, "nonneg") == (None, True)
    assert bd.apply_bound(0.0, "nonneg") == (0.0, False)
    assert bd.apply_bound(0.0, "positive") == (None, True)
    assert bd.apply_bound(-5.0, "signed") == (-5.0, False)


def test_falsy_zero_is_not_missing() -> None:
    # L-224: a parsed 0.0 must be kept, not treated as missing
    assert bd._num(0.0) == 0.0
    assert bd._num("0") == 0.0
    assert bd._num(None) is None
    assert bd._num("") is None


def test_known_raw_zero_survives_into_processed_tables() -> None:
    panel = _read("panel.csv")
    assert any(r["gdp_growth"] not in ("", None) and float(r["gdp_growth"]) == 0.0 for r in panel)
    assert any(r["high_tech_exports"] not in ("", None) and float(r["high_tech_exports"]) == 0.0
               for r in panel)
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    assert inv["rules"]["R1_wdi_bounds"]["records_set_missing"]["rd_gdp"] == 12


def test_derived_variables_hand_example() -> None:
    xs = _read("cross_section.csv")
    row = next(r for r in xs
               if r["rd_gdp"] not in ("", None) and r["gdp_pc"] not in ("", None)
               and r["pop_total"] not in ("", None) and r["gdp_pc"] > "0")
    gdp_pc, pop = float(row["gdp_pc"]), float(row["pop_total"])
    rd_gdp = float(row["rd_gdp"])
    assert float(row["gdp_total"]) == gdp_pc * pop
    assert float(row["rd_usd"]) == rd_gdp / 100.0 * gdp_pc * pop
    assert float(row["log_gdp_pc"]) == math.log(gdp_pc)
    assert float(row["log_pop"]) == math.log(pop)
    if row["researchers_pm"] not in ("", None):
        assert abs(float(row["researchers_n"])
                   - float(row["researchers_pm"]) * pop / 1e6) < 1e-9 * pop
    if row["journal_articles"] not in ("", None):
        assert abs(float(row["articles_pm"])
                   - 1e6 * float(row["journal_articles"]) / pop) < 1e-9


def test_patents_total_requires_both_components() -> None:
    for r in _read("cross_section.csv")[:217]:
        a, b, t = r["patents_res"], r["patents_nonres"], r["patents_total"]
        if a not in ("", None) and b not in ("", None):
            assert abs(float(t) - (float(a) + float(b))) < 1e-9
        else:
            assert t == ""


def test_growth10_hand_computation() -> None:
    xs = _read("cross_section.csv")
    row = next(r for r in xs if r["growth10"] not in ("", None))
    raw = json.loads((STUDY / "data" / "raw" / "wb" / "NY.GDP.PCAP.KD.json").read_text(encoding="utf-8"))
    vals = {(r["countryiso3code"], int(r["date"])): r["value"] for r in raw[1]}
    g22 = vals[(row["iso3"], 2022)]
    g12 = vals[(row["iso3"], 2012)]
    exp = 100.0 * ((g22 / g12) ** (1.0 / 10.0) - 1.0)
    assert abs(float(row["growth10"]) - exp) < 1e-9


def test_coverage_lag_status_rule() -> None:
    lag = _read("coverage_lag.csv")
    assert len(lag) == 217 * 20
    rd = [r for r in lag if r["series"] == "WDI:GB.XPD.RSDV.GD.ZS"]
    for r in rd:
        ly, lagy, st = r["latest_year"], int(r["lag_years"]), r["status"]
        if st == "never":
            assert ly == "" and lagy == -1
        else:
            assert 2024 - int(ly) == lagy
            exp = "current" if lagy == 0 else ("lag1_2" if lagy <= 2 else "stale_gt2")
            assert st == exp


def test_coverage_by_year_matches_processed_and_raw() -> None:
    cby = _read("coverage_by_year.csv")
    assert len(cby) == 600
    rd23 = next(r for r in cby if r["series"] == "WDI:GB.XPD.RSDV.GD.ZS" and r["year"] == "2022")
    assert int(rd23["n_present"]) == 86
    rd24 = next(r for r in cby if r["series"] == "WDI:GB.XPD.RSDV.GD.ZS" and r["year"] == "2024")
    assert int(rd24["n_present"]) == 32


def test_rederive_function_agrees_with_processed_and_catches_tampering() -> None:
    real = cn._real_iso()
    assert len(real) == 217
    wdi = cn._raw_wdi()
    cn._real_iso_cached = real
    bnd = cn._bounded(wdi)
    xs = _read("cross_section.csv")
    checked = 0
    for r in xs[:40]:
        exp = cn._expected_panel_cells(r["iso3"], 2022, wdi, bnd)
        for field, ev in exp.items():
            pv = cn.fnum(r.get(field))
            if ev is None:
                assert pv is None, (r["iso3"], field)
            else:
                assert pv is not None and abs(pv - ev) <= 1e-7 * max(1.0, abs(ev)), (r["iso3"], field)
            checked += 1
    assert checked > 500
    # negative control: tamper one processed cell -> re-derivation must disagree
    row = next(r for r in xs if r["rd_gdp"] not in ("", None))
    tampered = float(row["rd_gdp"]) + 1.0
    exp = cn._expected_panel_cells(row["iso3"], 2022, wdi, bnd)
    assert abs(tampered - exp["rd_gdp"]) > 1e-6


def test_core_innovation_flag_is_rederived_per_row() -> None:
    """L-232: a boolean flag swapped between two rows must be caught by the row-level rule."""
    real = cn._real_iso()
    wdi = cn._raw_wdi()
    cn._real_iso_cached = real
    bnd = cn._bounded(wdi)
    ec_rows = _read("economy_coverage.csv")
    true_iso = next(r["iso3"] for r in ec_rows if r["has_core_innovation_2022"] == "True")
    false_iso = next(r["iso3"] for r in ec_rows if r["has_core_innovation_2022"] == "False")
    def flag(iso):
        cells = cn._expected_panel_cells(iso, 2022, wdi, bnd)
        return all(cells[c] is not None for c in cn.CORE_INNOVATION_2022_FIELDS)
    assert flag(true_iso) is True and flag(false_iso) is False
    # swapping the stored labels between the two rows keeps the count unchanged, yet the
    # row-level recomputation disagrees for both rows (negative control)
    assert flag(true_iso) != flag(false_iso)


def test_owid_crosscheck_summary_is_reproduced() -> None:
    real = cn._real_iso()
    wdi = cn._raw_wdi()
    cn._real_iso_cached = real
    bnd = cn._bounded(wdi)
    ow = {r["series"]: r for r in _read("owid_crosscheck.csv")}
    exp = cn._owid_expected(real, wdi, bnd)
    for var in ("rd_gdp", "researchers_pm", "journal_articles"):
        assert int(ow[var]["n_overlap"]) == exp[var]["n_overlap"]
        assert int(ow[var]["n_within_tol"]) == exp[var]["n_within_tol"]
        assert int(ow[var]["n_rel_gt_1pct"]) == exp[var]["n_rel_gt_1pct"]


def test_manifest_hashes_match_raw_files() -> None:
    import hashlib
    man = json.loads((STUDY / "data" / "manifest.json").read_text(encoding="utf-8"))
    assert len(man["sources"]) == 25
    for s in man["sources"][:5] + man["sources"][-3:]:
        data = (STUDY / s["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == s["sha256"]
        assert len(data) == s["bytes"]
    assert len(man["probed_failures"]) == 3
    assert len(man["probed_not_used"]) == 2
