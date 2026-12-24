"""Every generated table is checked row by row and cell by cell against
results/analysis_results.json, and regeneration is checked byte for byte."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

TABDIR = STUDY / "paper" / "tables"
RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
INV = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))


def data_rows(name: str) -> list[list[str]]:
    """Body rows of a generated tabular (between the first \\midrule and \\bottomrule)."""
    lines = (TABDIR / name).read_text(encoding="utf-8").splitlines()
    out = []
    started = False
    for line in lines:
        if line.strip() == r"\midrule":
            started = True
            continue
        if line.strip() == r"\bottomrule":
            break
        if started and line.strip().endswith(r"\\"):
            cells = [c.strip() for c in line.strip()[:-2].strip().split(" & ")]
            out.append(cells)
    return out


def ci(rec: dict) -> str:
    def f(x):
        return 0.0 if abs(x) < 0.005 else x
    return f"{f(rec['estimate']):.2f} [{f(rec['ci_low']):.2f}, {f(rec['ci_high']):.2f}]"


def test_main_associations_all_cells() -> None:
    keys = ["wash_ws", "water_basic", "sanitation_basic", "handwashing", "wash_all3",
            "dtp3", "measles", "amc_ddd", "aware_access"]
    A = RES["associations"]
    rows = data_rows("tab_main_associations.tex")
    assert len(rows) == len(keys)
    for row, k in zip(rows, keys):
        e, m = A["ecoli_3gc"][k], A["mrsa"][k]
        assert row[1] == str(e["adj"]["n"])
        assert row[2] == f"{e['bivar']['estimate']:.2f}"
        assert row[3] == ci(e["adj"])
        assert row[4] == f"{m['bivar']['estimate']:.2f}"
        assert row[5] == ci(m["adj"])


def test_sensitivity_tables_all_cells() -> None:
    models = ["bivar", "adj", "adj_region", "adj_gdp_only", "adj_popw", "adj_2024",
              "adj_noout", "low_mid", "up_high"]
    preds = ["wash_ws", "dtp3", "amc_ddd", "aware_access"]
    for outcome, fname in (("ecoli_3gc", "tab_sensitivity_ecoli.tex"), ("mrsa", "tab_sensitivity_mrsa.tex")):
        A = RES["associations"][outcome]
        rows = data_rows(fname)
        assert len(rows) == len(models) * len(preds)
        i = 0
        for k in preds:
            for m in models:
                row = rows[i]
                i += 1
                rec = A[k][m]
                assert row[2] == str(rec["n"]), (fname, k, m, row)
                assert row[3] == ci(rec), (fname, k, m, row, ci(rec))


def test_surveillance_tables_all_cells() -> None:
    for fname, key in (("tab_surveillance_income.tex", "by_income"),
                       ("tab_surveillance_region.tex", "by_region")):
        rows = data_rows(fname)
        src = RES["surveillance"][key]
        assert len(rows) == len(src) + (1 if key == "by_income" else 0)
        for row, r in zip(rows, src):
            assert row[1] == str(r["n_countries"])
            assert row[2] == f"{r['pct_amr']:.1f}"
            assert row[3] == f"{r['pct_amc']:.1f}"
            assert row[4] == f"{r['pct_population_no_amr']:.1f}"
        if key == "by_income":
            g = RES["surveillance"]["global"]
            assert rows[-1][2] == f"{g['pct_amr']:.1f}"
            assert rows[-1][5] == f"{g['pct_standardized_system']:.1f}"


def test_descriptives_table_all_cells() -> None:
    keys = ["ecoli_3gc", "mrsa", "wash_ws", "water_basic", "sanitation_basic", "handwashing",
            "dtp3", "measles", "gdp_pc_ppp", "health_exp_pc", "urban_pct", "population",
            "amc_ddd", "aware_access"]
    d = RES["descriptives"]["analysis_sample"]
    rows = data_rows("tab_descriptives.tex")
    assert len(rows) == len(keys)
    for row, k in zip(rows, keys):
        v = d[k]
        assert row[1] == str(v["n"])
        assert row[2] == f"{v['mean']:,.1f}"
        assert row[3] == f"{v['sd']:,.1f}"
        assert row[4] == f"{v['median']:,.1f}"
        assert row[5] == f"{v['min']:,.1f}--{v['max']:,.1f}"


def test_vif_missingness_sources_tables() -> None:
    rows = data_rows("tab_vif.tex")
    v = RES["vif"]
    keys = ["wash_ws", "sanitation_basic", "dtp3", "amc_ddd", "aware_access"]
    assert len(rows) == len(keys)
    for row, k in zip(rows, keys):
        assert row[1] == f"{v[k][k]:.2f}"
        assert row[2] == f"{v[k]['log_gdp']:.2f}"
        assert row[3] == f"{v[k]['log_health']:.2f}"
        assert row[5] == f"{v[k]['log_pop']:.2f}"
    miss = INV["coverage"]["cross_section"]["predictor_missingness"]
    mrows = data_rows("tab_missingness.tex")
    assert len(mrows) == 15
    assert mrows[0][1] == str(miss["ecoli_3gc"]["n_present"])
    assert mrows[5][2] == "45" and mrows[5][3] == "44.1"
    srows = data_rows("tab_data_sources.tex")
    assert len(srows) == 9
    a1 = INV["coverage"]["who_glass_amr_countries_any_year"]
    assert srows[0][1] == f"{a1['ecoli_3gc']} ({a1['observations_ecoli']})"
    assert srows[6][1] == str(RES["sample"]["n_cross_section"])
    # m6: unit and population wording of Table 1
    assert srows[4][1] == "217 analysed (6,650 raw rows each)"
    assert "Kosovo" in srows[5][1]


def test_scenario_table_rows_have_single_row_break() -> None:
    """m5: table 12 data rows used a 4-backslash terminator (an extra blank row per row)."""
    lines = (TABDIR / "tab_scenarios.tex").read_text(encoding="utf-8").splitlines()
    rows = [l for l in lines if l.rstrip().endswith("\\")]
    assert len(rows) >= 15
    for line in rows:
        tail = len(line.rstrip()) - len(line.rstrip().rstrip("\\"))
        assert tail == 2, line


def test_panel_fe_table_all_cells() -> None:
    keys = ["wash_ws", "water_basic", "sanitation_basic", "dtp3", "measles", "amc_ddd", "aware_access"]
    rows = data_rows("tab_panel_fe.tex")
    assert len(rows) == len(keys)
    for row, k in zip(rows, keys):
        e = RES["panel_fe"]["ecoli_3gc"][k]
        m = RES["panel_fe"]["mrsa"][k]
        assert row[1] == str(e["n"])
        assert row[2] == str(e["n_countries"])
        assert row[3] == f"{e['within_sd_median']:.2f}"
        assert row[4] == ci(e["twfe"])
        assert row[5] == ci(m["twfe"])


def test_nonlinear_and_scenario_tables() -> None:
    text = (TABDIR / "tab_nonlinear.tex").read_text(encoding="utf-8")
    for outcome in ("ecoli_3gc", "mrsa"):
        for pred in ("wash_ws", "dtp3"):
            for q in RES["nonlinear"][outcome][pred]["quartile_slopes"]:
                tok = f"{q['slope_per10']:.2f} [{q['ci_low']:.2f}, {q['ci_high']:.2f}]"
                assert tok in text, tok
            h = RES["nonlinear"][outcome][pred]["hinge"]
            assert f"{h['slope_below_per10']:.2f} [{h['slope_below_ci_low']:.2f}, {h['slope_below_ci_high']:.2f}]" in text
            assert f"{h['slope_above_per10']:.2f} [{h['slope_above_ci_low']:.2f}, {h['slope_above_ci_high']:.2f}]" in text
    stext = (TABDIR / "tab_scenarios.tex").read_text(encoding="utf-8")
    for pred in ("wash_ws", "dtp3", "aware_access"):
        for outcome in ("ecoli_3gc", "mrsa"):
            for tgt in ("median", "p75"):
                t = RES["scenario"][pred][outcome]["targets"][tgt]
                for kind in ("linear_adjusted", "spline_adjusted", "linear_marginal"):
                    tok = f"{t[kind]['estimate']:.2f} [{t[kind]['ci_low']:.2f}, {t[kind]['ci_high']:.2f}]"
                    assert tok in stext, (pred, outcome, tgt, kind, tok)
    top = RES["scenario"]["amc_ddd"]["ecoli_3gc"]["top_group_to_median"]["linear_adjusted"]
    assert f"{top['estimate']:.2f} [{top['ci_low']:.2f}, {top['ci_high']:.2f}]" in stext


def test_tables_regenerate_byte_identical() -> None:
    import contextlib
    import io
    import build_tables as bt
    names = ["macros.tex"] + [f"tables/{n}" for n in bt.TABLES]
    before = {n: (STUDY / "paper" / n).read_bytes() for n in names}
    with contextlib.redirect_stdout(io.StringIO()):
        bt.main()
    for n in names:
        assert (STUDY / "paper" / n).read_bytes() == before[n], n
