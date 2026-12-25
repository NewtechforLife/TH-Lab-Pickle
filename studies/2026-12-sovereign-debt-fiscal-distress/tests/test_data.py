import csv
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import check_numbers as cn


def load_csv(name):
    with (ROOT / "data" / "processed" / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_manifest_hashes_and_no_timestamps():
    man = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    assert len(man["sources"]) == 40
    for s in man["sources"]:
        data = (ROOT / s["file"]).read_bytes()
        assert len(data) == s["bytes"]
        assert hashlib.sha256(data).hexdigest() == s["sha256"]
    text = json.dumps(man)
    for k in ("checked", "timestamp", "generated_at", "download_date"):
        assert f'"{k}"' not in text
    assert len(man["probed_failures"]) == 4
    statuses = sorted(str(p["http_status"]) for p in man["probed_failures"])
    assert statuses == ["200", "200", "200", "204"]


def test_processed_shapes_and_no_imputation_grid():
    panel = load_csv("panel.csv")
    xs = load_csv("cross_section.csv")
    cov = load_csv("coverage.csv")
    assert len(panel) == 217 * 24 == 5208
    assert len(xs) == 217 and len(cov) == 217
    assert {int(r["year"]) for r in panel} == set(range(2000, 2024))
    # no imputation: an economy-year with no raw external debt stays missing
    blank = [r for r in panel if r["iso3"] == "USA"]
    assert all(r["ext_debt_gni"] == "" for r in blank)
    assert any(r["gov_debt_gdp"] != "" for r in blank)


def test_coverage_partition_and_lag_threshold_counts():
    cov = load_csv("coverage.csv")
    labels = {"current", "lag1_2", "stale_gt2", "never"}
    for h in ["ext_debt_gni", "gov_debt_gdp", "interest_gdp", "debt_service_exports",
              "interest_rev_pct", "gov_health_gdp", "edu_gdp", "short_term_share"]:
        st = [r[f"{h}_status"] for r in cov]
        assert set(st) <= labels
        assert sum(st.count(x) for x in labels) == 217
    # L-219: the count bound to "lag > 2 years" must be the lag>2 count, not lag>0
    inv = json.loads((ROOT / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    s = inv["coverage"]["per_indicator"]["interest_rev_pct"]
    assert s["n_lag_gt2"] == 27 and s["n_lag_gt0"] == 46 and s["max_lag"] == 16
    assert s["n_lag_gt0"] == s["n_lag1_2"] + s["n_lag_gt2"]
    # recompute from coverage.csv
    lag_gt2 = sum(1 for r in cov if r["interest_rev_pct_lag"] not in ("", None) and int(r["interest_rev_pct_lag"]) > 2)
    assert lag_gt2 == 27
    lag_gt0 = sum(1 for r in cov if r["interest_rev_pct_lag"] not in ("", None) and int(r["interest_rev_pct_lag"]) > 0)
    assert lag_gt0 == 46
    assert lag_gt0 != lag_gt2  # negative control for the mis-bound count


def test_extreme_flags_are_mutually_exclusive_and_exhaustive():
    panel = load_csv("panel.csv")
    counts = {}
    for r in panel:
        counts[r["extreme_flag"]] = counts.get(r["extreme_flag"], 0) + 1
    assert sum(counts.values()) == 5208
    assert counts["none"] == 5154
    assert set(counts) == {"none", "extreme_edu_gt30", "extreme_inflation_gt1000",
                           "extreme_shortterm_reserves_gt1000", "extreme_debt_gt400",
                           "extreme_growth_abs_gt50"}
    # a flagged row cannot match a second rule
    for r in panel:
        if r["extreme_flag"] == "extreme_edu_gt30":
            assert float(r["edu_gdp"]) > 30


def test_somalia_tax_quality_rule_and_stay_missing():
    panel = load_csv("panel.csv")
    som = [r for r in panel if r["iso3"] == "SOM" and 2017 <= int(r["year"]) <= 2023]
    assert len(som) == 7
    assert all(r["tax_gdp"] == "" for r in som)
    raw = json.loads((ROOT / "data" / "raw" / "wb" / "GC.TAX.TOTL.GD.ZS.json").read_text(encoding="utf-8"))
    vals = [float(r["value"]) for r in raw[1] if r.get("countryiso3code") == "SOM" and r.get("value") is not None
            and 2017 <= int(r["date"]) <= 2023]
    assert len(vals) == 7 and all(v > 200 for v in vals)


def test_rederivation_passes_on_repo():
    findings, info = cn.check_rederive()
    assert findings == []
    assert info["n_cross_section_cells"] >= 2800 and info["n_panel_cells"] == 3500


def _mini_root(tmp_path):
    """A copy of data/ only (raw + processed) for mutation controls.

    Placed beside the study folder (ROOT.parent) instead of the pytest tmp_path so that a
    42 MB copy never fills a small /tmp tmpfs; removed by the caller.
    """
    dst = Path(tempfile.mkdtemp(prefix="s30_test_", dir=str(ROOT.parent)))
    shutil.copytree(ROOT / "data", dst / "data")
    return dst


def test_rederivation_negative_control_tampered_processed_cell(tmp_path):
    root = _mini_root(tmp_path)
    p = root / "data" / "processed" / "cross_section.csv"
    with p.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        cols = list(rows[0].keys())
    found = False
    for r in rows:
        if r["iso3"] == "KOR" and r["gov_health_gdp"] not in ("", None):
            r["gov_health_gdp"] = f"{float(r['gov_health_gdp']) + 1.0:.6f}"
            found = True
            break
    assert found
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    orig = cn.ROOT
    try:
        cn.ROOT = root
        findings, _ = cn.check_rederive()
    finally:
        cn.ROOT = orig
        shutil.rmtree(root, ignore_errors=True)
    assert any("gov_health_gdp" in f and "KOR" in f for f in findings)


def test_rederivation_negative_control_tampered_raw_cell(tmp_path):
    root = _mini_root(tmp_path)
    p = root / "data" / "raw" / "imf" / "GGXWDG_NGDP.json"
    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["values"]["GGXWDG_NGDP"]["KOR"]["2023"] = payload["values"]["GGXWDG_NGDP"]["KOR"]["2023"] + 25.0
    p.write_text(json.dumps(payload), encoding="utf-8")
    orig = cn.ROOT
    try:
        cn.ROOT = root
        findings, _ = cn.check_rederive()
    finally:
        cn.ROOT = orig
        shutil.rmtree(root, ignore_errors=True)
    assert any("KOR" in f and "gov_debt_gdp" in f for f in findings)


def test_availability_distinct_from_adjusted_n():
    res = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
    rows = res["cross_section"]["results"]
    assert all(r["n_outcome_available"] >= r["n_model"] for r in rows)
    assert all(r["n_outcome_available"] > r["n_model"] for r in rows)
    r = [x for x in rows if x["outcome"] == "gov_health_gdp" and x["predictor"] == "gov_debt_gdp"][0]
    assert r["n_outcome_available"] == 193 and r["n_model"] == 172 and r["n_bivariate"] == 187


def test_zero_values_preserved_in_processed_tables():
    # M1: a World Bank raw 0.0 is a valid observation; the old `if not r.get("value")` dropped it.
    panel = load_csv("panel.csv")
    by = {(r["iso3"], int(r["year"])): r for r in panel}
    assert float(by[("BFA", 2023)]["short_term_share"]) == 0.0
    assert float(by[("QAT", 2013)]["edu_gdp"]) == 0.0
    assert float(by[("VEN", 2000)]["trade_gdp"]) == 0.0
    # negative control on the predicate itself: 0.0 is falsy, which is why `not value` was wrong
    assert not 0.0
    xs = {r["iso3"]: r for r in load_csv("cross_section.csv")}
    assert float(xs["BFA"]["short_term_share"]) == 0.0
    assert xs["BFA"]["short_term_share_year"] == "2023"  # latest value <= 2023 is the 2023 zero
    zeros_st = sum(1 for r in panel if r["short_term_share"] not in ("", None)
                   and float(r["short_term_share"]) == 0.0)
    assert zeros_st == 105
    # raw source really carries the zero (not an imputed value)
    raw = json.loads((ROOT / "data" / "raw" / "wb" / "DT.DOD.DSTC.ZS.json").read_text(encoding="utf-8"))
    bfa = [r for r in raw[1] if r.get("countryiso3code") == "BFA" and r["date"] == "2023"][0]
    assert bfa["value"] == 0.0


def test_rederivation_negative_control_zero_cell_turned_missing(tmp_path):
    # M1 negative control: if a processed zero cell were dropped to missing, G6 must fail
    root = _mini_root(tmp_path)
    p = root / "data" / "processed" / "cross_section.csv"
    with p.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        cols = list(rows[0].keys())
    hit = False
    for r in rows:
        if r["iso3"] == "BFA":
            assert float(r["short_term_share"]) == 0.0
            r["short_term_share"] = ""
            hit = True
            break
    assert hit
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    orig = cn.ROOT
    try:
        cn.ROOT = root
        findings, _ = cn.check_rederive()
    finally:
        cn.ROOT = orig
        shutil.rmtree(root, ignore_errors=True)
    assert any("short_term_share" in f and "BFA" in f for f in findings)
