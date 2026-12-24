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
    assert len(manifest["sources"]) == 32
    for s in manifest["sources"]:
        p = STUDY / s["file"]
        assert p.is_file(), s["file"]
        assert _sha(p) == s["sha256"], s["file"]
        assert s["http_status"] == 200
    cats = {}
    for s in manifest["sources"]:
        cats[s["category"]] = cats.get(s["category"], 0) + 1
    assert cats["World Bank WDI"] == 23 and cats["IMF DataMapper (WEO)"] == 3
    assert cats["Our World in Data"] == 6


def test_inventory_manifest_verified_and_no_imputation() -> None:
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    assert inv["manifest_verified"] is True
    assert "none" in inv["imputation"].lower()
    assert inv["reference_year"] == 2023
    assert len(inv["blocked_sources"]) == 4
    assert sorted(b["http_status"] for b in inv["blocked_sources"]) == [401, 404, 404, 404]
    assert inv["analysis_population"]["n_economies"] == 217
    # documented data-quality exclusions (never imputed): one entry per source record
    flags = inv["data_quality_flags"]
    assert len(flags) == 12
    som_tax = [f for f in flags if f["iso3"] == "SOM" and f["variable"] == "tax_gdp"]
    assert sorted(f["year"] for f in som_tax) == [2017, 2018, 2019, 2020, 2021, 2022, 2023]
    # m11: the SOM central-debt record carried into the 2023 cross-section is the 2022
    # source value; the flag records the source year (2022), not the reference year
    som_debt = [f for f in flags if f["iso3"] == "SOM" and f["variable"] == "gov_debt_wb"]
    assert sorted(f["year"] for f in som_debt) == [2021, 2022]
    debt_2022 = next(f for f in som_debt if f["year"] == 2022)
    assert abs(debt_2022["value"] - 1152868.43) < 0.01
    # the two cross-section flags are the SOM tax 2023 and SOM debt 2022 records (also in the panel)
    cs_flags = [f for f in flags if "cross-section" in f["scopes"]]
    assert len(cs_flags) == 2 and all("panel" in f["scopes"] for f in cs_flags)
    assert inv["data_quality_flag_counts"]["unique_source_records"] == 12
    assert inv["data_quality_flag_counts"]["cross_section"] == 2
    assert inv["data_quality_flag_counts"]["panel"] == 12
    assert {f["iso3"] for f in flags} == {"SOM", "TLS"}
    # tax lag counts under the same threshold wording (audit M2)
    assert inv["coverage"]["cross_section"]["n_with_lag_gt_2"]["tax_gdp"] == 26
    assert inv["coverage"]["cross_section"]["n_with_lag_gt_0"]["tax_gdp"] == 44


def test_known_world_bank_value_from_raw_json() -> None:
    payload = json.loads((RAW / "wb" / "SP.POP.65UP.TO.ZS.json").read_text(encoding="utf-8"))
    rec = next(r for r in payload[1] if r["countryiso3code"] == "KOR" and r["date"] == "2023")
    assert abs(rec["value"] - 18.3350235838597) < 1e-12
    payload = json.loads((RAW / "wb" / "SH.XPD.CHEX.GD.ZS.json").read_text(encoding="utf-8"))
    rec = next(r for r in payload[1] if r["countryiso3code"] == "KOR" and r["date"] == "2023")
    assert abs(rec["value"] - 8.5650692) < 1e-9


def test_known_imf_value_from_raw_json() -> None:
    payload = json.loads((RAW / "imf" / "GGXWDG_NGDP.json").read_text(encoding="utf-8"))
    vals = payload["values"]["GGXWDG_NGDP"]
    assert abs(vals["KOR"]["2023"] - 50.6) < 1e-9
    assert "2023" in vals["JPN"] and "2030" in vals["JPN"]  # projections exist in the raw payload


def test_cross_section_shape_and_reference_year() -> None:
    rows = _rows("cross_section.csv")
    assert len(rows) == 217
    assert all(r["ref_year"] == "2023" for r in rows)
    groups = {}
    for r in rows:
        groups[r["income_group"]] = groups.get(r["income_group"], 0) + 1
    assert groups == {"High income": 86, "Upper middle income": 59,
                      "Lower middle income": 47, "Low income": 25}


def test_public_share_is_ratio_of_observed_components() -> None:
    rows = _rows("cross_section.csv")
    got = 0
    for r in rows:
        if r["health_exp_gdp"] and r["gov_health_gdp"]:
            want = 100.0 * float(r["gov_health_gdp"]) / float(r["health_exp_gdp"])
            assert abs(float(r["pub_health_share"]) - want) < 1e-4, r["iso3"]
            got += 1
        else:
            assert r["pub_health_share"] == ""
    assert got == 193


def test_missing_values_are_not_imputed() -> None:
    rows = _rows("cross_section.csv")
    assert sum(1 for r in rows if r["tax_gdp"] == "") == 63
    assert sum(1 for r in rows if r["gov_debt_wb"] == "") == 131
    assert sum(1 for r in rows if r["gov_debt_gdp"] == "") == 26
    assert sum(1 for r in rows if r["flfp"] == "") == 30
    assert sum(1 for r in rows if r["health_exp_gdp"] == "") == 24
    # Somalia's implausible tax value is missing, not kept or replaced
    som = next(r for r in rows if r["iso3"] == "SOM")
    assert som["tax_gdp"] == "" and som["gov_debt_wb"] == ""
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    miss = inv["coverage"]["cross_section"]["variable_missingness"]
    assert miss["tax_gdp"]["n_missing"] == 63
    assert abs(miss["tax_gdp"]["missing_pct"] - 29.0) < 0.1


def test_panel_shape_and_years() -> None:
    rows = _rows("panel.csv")
    assert len(rows) == 5208
    assert len({r["iso3"] for r in rows}) == 217
    assert sorted({int(r["year"]) for r in rows}) == list(range(2000, 2024))


def test_un_wpp_transition_rows_and_korea() -> None:
    rows = _rows("un_wpp_country.csv")
    assert len(rows) == 215
    kor = next(r for r in rows if r["iso3"] == "KOR")
    assert (kor["year7"], kor["year14"], kor["year20"]) == ("2000", "2018", "2025")
    assert kor["speed_7_14"] == "18" and kor["speed_14_20"] == "7"
    assert kor["year14_projected"] == "0" and kor["year20_projected"] == "1"
    sped = [int(r["speed_7_14"]) for r in rows
            if r["speed_7_14"] not in ("", None) and r["year14_projected"] == "0"]
    assert len(sped) == 66
    jpn = next(r for r in rows if r["iso3"] == "JPN")
    assert jpn["speed_7_14"] == "24" and jpn["year20"] == "2005"
    agg = list(csv.DictReader((PROC / "un_wpp_aggregates.csv").open(encoding="utf-8")))
    world = next(a for a in agg if a["aggregate"] == "World")
    assert world["year14"] == "2039" and world["year7"] == "2002"


def test_coverage_flags_recomputed_from_processed_csv() -> None:
    rows = _rows("country_coverage.csv")
    assert len(rows) == 217
    assert sum(int(r["has_any_fiscal_health_labour"]) for r in rows) == 139
    pop = sum(float(r["population_2023"]) for r in rows)
    pop_gap = sum(float(r["population_2023"]) for r in rows
                  if r["missing_any_fiscal_health_labour"] == "1")
    assert abs(100.0 * pop_gap / pop - 7.75) < 0.02
    assert abs(pop_gap / 1e6 - 623.4) < 0.1
    low = [r for r in rows if r["income_group"] == "Low income"]
    assert len(low) == 25
    low_pop_gap = sum(float(r["population_2023"]) for r in low
                      if r["missing_any_fiscal_health_labour"] == "1")
    low_pop = sum(float(r["population_2023"]) for r in low)
    assert abs(100.0 * low_pop_gap / low_pop - 31.04) < 0.05
    eap = [r for r in rows if r["region"] == "East Asia & Pacific"]
    assert len(eap) == 37
    assert abs(100.0 * sum(int(r["has_any_fiscal_health_labour"]) for r in eap) / len(eap) - 45.95) < 0.05


def test_owid_vs_wb_crosscheck_recorded() -> None:
    inv = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    cc = inv["cross_checks"]["un_wpp_vs_wb_share65_2023"]
    assert cc["n_overlap"] == 215
    assert cc["mean_abs_diff_pp"] < 0.05
    assert cc["n_within_0_05pp"] >= 200
    inv2 = inv["cross_checks"]["imf_debt_vs_wb_central_debt_2023"]
    assert inv2["n_overlap"] == 86 and 0.3 < inv2["pearson_r"] < 0.9


def test_processed_tables_are_rederived_from_raw_with_negative_controls(tmp_path) -> None:
    """Adversarial audit C3: hash checks and regeneration cannot see a processed CSV edited
    by hand and regenerated coherently; re-deriving from raw must catch it."""
    import shutil
    import sys
    sys.path.insert(0, str(STUDY / "src"))
    import check_numbers as cn

    assert cn.rederive_processed() == []

    # negative control 1: tamper one processed cell (KOR current health spending +1.0)
    proc = tmp_path / "processed"
    shutil.copytree(PROC, proc)
    rows = list(csv.DictReader((proc / "cross_section.csv").open(encoding="utf-8")))
    cols = list(rows[0].keys())
    for r in rows:
        if r["iso3"] == "KOR":
            r["health_exp_gdp"] = f"{float(r['health_exp_gdp']) + 1.0:.6f}"
    with (proc / "cross_section.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    problems = cn.rederive_processed(raw_dir=RAW, proc_dir=proc)
    assert any("KOR health_exp_gdp" in p for p in problems), problems[:5]

    # negative control 2: tamper one processed panel cell (same economy, one year)
    proc2 = tmp_path / "processed2"
    shutil.copytree(PROC, proc2)
    rows = list(csv.DictReader((proc2 / "panel.csv").open(encoding="utf-8")))
    cols = list(rows[0].keys())
    hit = False
    for r in rows:
        if r["iso3"] == "KOR" and r["year"] == "2010" and r["health_exp_gdp"]:
            r["health_exp_gdp"] = f"{float(r['health_exp_gdp']) + 0.5:.6f}"
            hit = True
    assert hit
    with (proc2 / "panel.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    problems = cn.rederive_processed(raw_dir=RAW, proc_dir=proc2)
    assert any("panel KOR 2010 health_exp_gdp" in p for p in problems), problems[:5]

    # negative control 3: tamper the raw source (one value changed) while keeping the
    # processed table: re-derivation must report the cell difference too
    raw = tmp_path / "raw"
    for sub in ("wb", "imf", "owid"):
        (raw / sub).mkdir(parents=True)
        if sub == "owid":
            (raw / sub / "metadata").mkdir()
        src = RAW / sub
        for f in src.rglob("*"):
            if f.is_file():
                dst = raw / f.relative_to(RAW)
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.symlink_to(f)
    wb_path = raw / "wb" / "SH.XPD.CHEX.GD.ZS.json"
    wb_path.unlink()
    payload = json.loads((RAW / "wb" / "SH.XPD.CHEX.GD.ZS.json").read_text(encoding="utf-8"))
    for rec in payload[1]:
        if rec.get("countryiso3code") == "KOR" and rec.get("date") == "2023" and rec.get("value") is not None:
            rec["value"] = rec["value"] + 1.0
    wb_path.write_text(json.dumps(payload), encoding="utf-8")
    problems = cn.rederive_processed(raw_dir=raw, proc_dir=PROC)
    assert any("KOR health_exp_gdp" in p for p in problems), problems[:5]
