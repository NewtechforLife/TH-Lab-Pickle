"""Tests for the data layer: manifest integrity, merge, known values, no imputation."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
RAW = STUDY / "data" / "raw"
PROC = STUDY / "data" / "processed"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _rows(name: str) -> list[dict]:
    return list(csv.DictReader((PROC / name).open(encoding="utf-8")))


def test_manifest_hashes_match_raw_files() -> None:
    manifest = json.loads((STUDY / "data" / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["sources"]) == 26
    for s in manifest["sources"]:
        p = STUDY / s["file"]
        assert p.is_file(), s["file"]
        assert _sha(p) == s["sha256"], s["file"]
        assert s["http_status"] == 200


def test_inventory_manifest_verified_and_no_imputation() -> None:
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    assert inv["manifest_verified"] is True
    assert "none" in inv["imputation"].lower()
    assert len(inv["blocked_sources"]) == 2
    assert all(b["http_status"] == 403 for b in inv["blocked_sources"])
    assert inv["analysis_population"]["n_economies"] == 217


def test_known_world_bank_value_from_raw_json() -> None:
    payload = json.loads((RAW / "wb" / "SH.H2O.BASW.ZS.json").read_text(encoding="utf-8"))
    rec = next(r for r in payload[1] if r["countryiso3code"] == "KOR" and r["date"] == "2020")
    assert abs(rec["value"] - 99.7656731282421) < 1e-12


def test_known_who_gho_values_from_raw_json() -> None:
    mrsa = json.loads((RAW / "gho" / "AMR_INFECT_MRSA.json").read_text(encoding="utf-8"))["value"]
    rec = next(r for r in mrsa if r["SpatialDim"] == "KOR" and r["TimeDim"] == 2016)
    assert abs(rec["NumericValue"] - 53.33) < 1e-9
    ecoli = json.loads((RAW / "gho" / "AMR_INFECT_ECOLI.json").read_text(encoding="utf-8"))["value"]
    rec = next(r for r in ecoli if r["SpatialDim"] == "LTU" and r["TimeDim"] == 2016)
    assert abs(rec["NumericValue"] - 14.95) < 1e-9


def test_cross_section_shape_and_outcome_years() -> None:
    rows = _rows("cross_section.csv")
    assert len(rows) == 102
    years = {}
    for r in rows:
        years[r["outcome_year"]] = years.get(r["outcome_year"], 0) + 1
    assert years == {"2018": 2, "2020": 2, "2023": 7, "2024": 91}
    assert sum(int(r["income_group"] == "High income") for r in rows) == 38


def test_wash_composite_is_mean_of_water_and_sanitation() -> None:
    rows = _rows("cross_section.csv")
    got = 0
    for r in rows:
        if r["water_basic"] and r["sanitation_basic"]:
            want = 0.5 * (float(r["water_basic"]) + float(r["sanitation_basic"]))
            assert abs(float(r["wash_ws"]) - want) < 1e-5, r["iso3"]
            got += 1
        else:
            assert r["wash_ws"] == ""
    assert got == 101


def test_amr_mean_is_mean_of_two_outcomes() -> None:
    for r in _rows("cross_section.csv"):
        want = 0.5 * (float(r["ecoli_3gc"]) + float(r["mrsa"]))
        assert abs(float(r["amr_mean"]) - want) < 1e-5


def test_missing_values_are_not_imputed() -> None:
    rows = _rows("cross_section.csv")
    missing_hw = sum(1 for r in rows if r["handwashing"] == "")
    assert missing_hw == 45
    assert sum(1 for r in rows if r["dtp3"] == "") == 2
    assert sum(1 for r in rows if r["gdp_pc_ppp"] == "") == 0
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    miss = inv["coverage"]["cross_section"]["predictor_missingness"]
    assert miss["handwashing"]["n_missing"] == 45
    assert abs(miss["handwashing"]["missing_pct"] - 44.1) < 0.05


def test_panel_shape_and_years() -> None:
    rows = _rows("panel.csv")
    assert len(rows) == 588
    assert len({r["iso3"] for r in rows}) == 102
    assert sorted({int(r["year"]) for r in rows}) == list(range(2016, 2025))


def test_surveillance_coverage_recomputed_from_processed_csv() -> None:
    rows = _rows("country_coverage.csv")
    assert len(rows) == 217
    n_amr = sum(int(r["has_amr"]) for r in rows)
    assert n_amr == 110
    pop = sum(float(r["population_2024"]) for r in rows)
    pop_no = sum(float(r["population_2024"]) for r in rows if r["has_amr"] == "0")
    assert abs(100.0 * pop_no / pop - 30.62) < 0.02
    assert abs(pop_no / 1e9 - 2.49) < 0.01
    lac = [r for r in rows if r["region"] == "Latin America & Caribbean"]
    assert len(lac) == 42
    assert abs(100.0 * sum(int(r["has_amr"]) for r in lac) / len(lac) - 11.90) < 0.05


def test_owid_mirror_crosscheck_recorded() -> None:
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    cc = inv["cross_checks"]["owid_mirror_of_ecoli_vs_gho"]
    assert cc["overlapping_country_years"] > 300
    assert cc["agree_within_0_05"] / cc["overlapping_country_years"] > 0.8
