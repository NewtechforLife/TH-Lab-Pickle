"""Data-invariant tests for the processed Study 31 files and raw Findex zero handling."""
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
    cs = _rows("cross_section.csv")
    grp = _rows("group_gaps.csv")
    cov = _rows("economy_coverage.csv")
    lag = _rows("coverage_lag.csv")
    assert len(panel) == 712 and len(cs) == 141 and len(grp) == 1685
    assert len(cov) == 162 and len(lag) == 2754
    assert len({r["iso3"] for r in panel}) == 162
    assert len({(r["iso3"], r["wave"]) for r in panel}) == len(panel)
    assert len({(r["iso3"], r["dimension"], r["group"]) for r in grp}) == len(grp)
    assert len({(r["iso3"], r["series"]) for r in lag}) == len(lag)
    assert Counter(r["wave"] for r in panel)["2024"] == 141
    assert sum(1 for r in panel if r["wave"] == "2024" and str(r["detail_module"]).lower() in ("true", "1")) == 98
    assert sum(1 for r in panel if r["wave"] == "2024" and _f(r["mobile_money"]) is not None) == 81


def test_sentinel_zero_removed_and_real_zeros_kept() -> None:
    panel = _rows("panel.csv")
    with (RAW / "findex" / "GlobalFindexDatabase2025.csv").open(newline="", encoding="utf-8") as f:
        raw = list(csv.DictReader(f))
    cm = json.loads((RAW / "wb" / "country_metadata.json").read_text()) [1]
    wb_real = {c["id"] for c in cm if (c.get("region") or {}).get("id") not in (None, "NA")}
    real = wb_real | {"TWN"}
    raw_zero = 0
    for r in raw:
        if int(r["year"]) == 2024 and r["codewb"] in real and r.get("group") == "all" \
                and r.get("group2") == "all" and _f(r.get("save_any_t_d")) is None \
                and _f(r.get("fin24aP")) == 0.0 and _f(r.get("fin24aN")) == 0.0:
            raw_zero += 1
    assert raw_zero == 43
    sent = 0
    for r in panel:
        if r["wave"] == "2024" and _f(r["saved_any"]) is None:
            assert _f(r["emergency_possible"]) is None
            assert _f(r["emergency_not_possible"]) is None
            sent += 1
    assert sent == 43
    zero = {(r["iso3"], r["wave"]): _f(r["mobile_money"]) for r in panel
            if r["wave"] in ("2014", "2021") and r["iso3"] in ("AFG", "PER", "TJK")}
    assert zero.get(("AFG", "2021")) == 0.0
    assert zero.get(("PER", "2014")) == 0.0
    assert zero.get(("TJK", "2014")) == 0.0
    inv = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))["coverage"]
    assert inv["sentinel_zero_removed"] == 43
    assert inv["zero_value_cells"]["n"] == 3
    disc = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    assert disc["findex"]["panel_rows"] == 712 and disc["findex"]["real_economies"] == 162


def test_bounds_and_identities() -> None:
    panel = _rows("panel.csv")
    for r in panel:
        for c in ("account", "bank_account", "mobile_money", "digital_account", "saved_any",
                  "formal_save", "borrowed_any", "formal_borrow", "emergency_possible",
                  "emergency_easy", "emergency_very_difficult", "internet_users", "mobile_subs"):
            v = _f(r[c])
            if v is not None:
                assert v >= 0.0, (r["iso3"], r["wave"], c, v)
        a, b = _f(r["emergency_possible"]), _f(r["emergency_not_possible"])
        if a is not None and b is not None:
            assert abs(a + b - 100.0) < 1e-6
        acc, bank = _f(r["account"]), _f(r["bank_account"])
        if acc is not None and bank is not None:
            assert acc - bank >= -1e-7, (r["iso3"], r["wave"], acc, bank)
    assert len({r["wave"] for r in panel}) == 5


def test_coverage_and_group_files() -> None:
    cov = _rows("economy_coverage.csv")
    lag = _rows("coverage_lag.csv")
    grp = _rows("group_gaps.csv")
    assert sum(1 for r in cov if str(r["has_2024"]).lower() in ("true", "1")) == 141
    assert sum(1 for r in cov if str(r["has_detail_2024"]).lower() in ("true", "1")) == 98
    assert all(int(r["findex_lag_years"]) >= 0 for r in cov)
    by_series = Counter(r["series"] for r in lag)
    assert set(by_series.values()) == {162}
    allowed = {"current", "lag1_2", "stale_gt2", "never"}
    assert {r["status"] for r in lag} <= allowed
    assert Counter(r["dimension"] for r in grp) == {
        "age": 282, "education": 282, "gender": 282, "income": 280,
        "laborforce": 280, "urbanicity": 279,
    }
    for r in grp:
        for c in ("account", "emergency_easy", "saved_any", "mobile_money"):
            v = _f(r[c])
            if v is not None:
                assert 0.0 <= v <= 100.0, (r["iso3"], r["group"], c, v)
        assert _f(r["pop_adult"]) is not None and _f(r["pop_adult"]) > 0
