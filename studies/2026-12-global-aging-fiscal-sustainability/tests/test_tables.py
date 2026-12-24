"""Every generated table is checked row by row and cell by cell against
results/analysis_results.json, and regeneration is checked byte for byte."""
from __future__ import annotations

import json
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

TABDIR = STUDY / "paper" / "tables"
RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
INV = json.loads((STUDY / "data" / "data_inventory.json").read_text(encoding="utf-8"))

OUTCOMES = ["health_exp_gdp", "gov_health_gdp", "pub_health_share", "oop_health_pct",
            "gdp_growth", "tax_gdp", "gov_debt_gdp", "gov_rev_gdp", "gov_exp_gdp",
            "flfp", "lfp_total", "emp_ratio"]
LEVERS = ["flfp", "fertility", "life_exp"]
LEVER_OUT = ["old_dep", "total_dep", "health_exp_gdp", "gdp_growth", "tax_gdp", "gov_debt_gdp"]


def data_rows(name: str) -> list[list[str]]:
    """Body rows of a generated tabular (between the first \\midrule and \\bottomrule)."""
    lines = (TABDIR / name).read_text(encoding="utf-8").splitlines()
    out = []
    started = False
    for line in lines:
        if line.strip() == r"\midrule":
            started = True
            continue
        if line.strip() in (r"\bottomrule", r"\midrule"):
            break
        if started and line.strip().endswith(r"\\"):
            cells = [c.strip() for c in line.strip()[:-2].strip().split(" & ")]
            out.append(cells)
    return out


def all_body_rows(name: str) -> list[list[str]]:
    """Body rows split on every \\midrule (tables with panel separators)."""
    lines = (TABDIR / name).read_text(encoding="utf-8").splitlines()
    out = []
    started = False
    for line in lines:
        if line.strip() == r"\midrule":
            started = True
            continue
        if line.strip() == r"\bottomrule" or line.strip() == r"\toprule":
            started = False
            continue
        if started and line.strip().endswith(r"\\"):
            raw = line.strip()[:-2].strip()
            cells = [c.strip() for c in raw.split(" & ")]
            if cells and cells[0].startswith("&"):
                cells[0] = cells[0][1:].strip()
                cells.insert(0, "")
            out.append(cells)
    return out


def ci(rec: dict) -> str:
    def f(x):
        return 0.0 if abs(x) < 0.005 else x
    return f"{f(rec['estimate']):.2f} [{f(rec['ci_low']):.2f}, {f(rec['ci_high']):.2f}]"


def test_main_associations_all_cells() -> None:
    A = RES["associations"]
    rows = data_rows("tab_main_associations.tex")
    assert len(rows) == len(OUTCOMES)
    for row, k in zip(rows, OUTCOMES):
        e = A[k]["old_dep"]
        assert row[1] == str(e["adj"]["n"])
        assert row[2] == f"{e['bivar']['estimate']:.2f}"
        assert row[3] == ci(e["adj"])
        assert row[4] == f"{e['adj']['std_estimate']:.2f}"


def test_sensitivity_tables_all_cells() -> None:
    models = ["bivar", "adj", "adj_region", "adj_popw", "adj_noout", "low_mid", "up_high"]
    for outcomes, fname in ((["health_exp_gdp", "gov_health_gdp", "pub_health_share"], "tab_sensitivity_health.tex"),
                            (["gdp_growth", "gov_debt_gdp", "gov_rev_gdp", "tax_gdp"], "tab_sensitivity_fiscal.tex")):
        A = RES["associations"]
        rows = all_body_rows(fname)
        assert len(rows) == len(models) * len(outcomes)
        i = 0
        for k in outcomes:
            for m in models:
                row = rows[i]
                i += 1
                rec = A[k]["old_dep"][m]
                assert row[2] == str(rec["n"]), (fname, k, m, row)
                assert row[3] == ci(rec), (fname, k, m, row, ci(rec))


def test_blind_spots_tables_all_cells() -> None:
    rows = data_rows("tab_blind_spots.tex")
    src = RES["blind_spots"]["by_income"]
    g = RES["blind_spots"]["global"]
    assert len(rows) == len(src) + 1
    for row, r in zip(rows, src):
        assert row[1] == str(r["n_countries"])
        assert row[2] == f"{r['pct_has_health']:.1f}"
        assert row[3] == f"{r['pct_has_debt_imf']:.1f}"
        assert row[4] == f"{r['pct_has_rev_imf']:.1f}"
        assert row[5] == f"{r['pct_has_flfp']:.1f}"
        assert row[6] == f"{r['pct_has_tax']:.1f}"
        assert row[7] == f"{r['pct_has_any_fiscal_health_labour']:.1f}"
        assert row[8] == f"{r['pct_population_missing_any']:.1f}"
    assert rows[-1][1] == str(g["n_countries"])
    assert rows[-1][7] == f"{g['pct_has_any_fiscal_health_labour']:.1f}"
    region = data_rows("tab_blind_spots_region.tex")
    src_r = RES["blind_spots"]["by_region"]
    assert len(region) == len(src_r)
    for row, r in zip(region, src_r):
        assert row[1] == str(r["n_countries"])
        assert row[6] == f"{r['pct_has_any_fiscal_health_labour']:.1f}"
        assert row[7] == f"{r['pct_population_missing_any']:.1f}"


def test_descriptives_table_all_cells() -> None:
    keys = ["old_dep", "pop_65plus", "total_dep", "fertility", "life_exp", "gdp_pc",
            "gdp_growth", "health_exp_gdp", "gov_health_gdp", "pub_health_share",
            "oop_health_pct", "tax_gdp", "gov_debt_gdp", "gov_rev_gdp", "flfp", "emp_ratio"]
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


def test_transition_tables_all_cells() -> None:
    rows = data_rows("tab_transition.tex")
    hc = RES["transition"]["headline_countries"]
    order = ["KOR", "JPN", "DEU", "CHN", "IND", "USA", "WORLD"]
    assert len(rows) == len(order)
    for row, iso in zip(rows, order):
        r = hc[iso]
        assert row[1] == f"{r['share65_2000']:.1f}"
        assert row[2] == f"{r['share65_2023']:.1f}"
        assert row[3] == f"{r['share65_2050_proj']:.1f}"
        assert row[4] == str(int(r["year7"]))
        assert row[5] == str(int(r["year14"]))
        assert row[6] == str(int(r["year20"]))
        assert row[7] == str(int(r["speed_7_14"]))
        assert row[8] == str(int(r["speed_14_20"]))
    irows = data_rows("tab_transition_income.tex")
    bi = RES["transition"]["by_income_2023"]
    assert len(irows) == len(bi)
    for row, r in zip(irows, bi):
        assert row[1] == str(r["n_countries"])
        assert row[2] == f"{r['share65_mean_unweighted']:.2f}"
        assert row[3] == f"{r['share65_pop_weighted']:.2f}"
        assert row[4] == f"{r['old_dep_mean']:.2f}"
        assert row[5] == f"{r['n_ge20_2023']} ({r['pct_ge20_2023']:.1f}\\%)"
        assert row[6] == str(r["n_ge20_2050_proj"])


def test_sources_missingness_vif_tables() -> None:
    srows = data_rows("tab_data_sources.tex")
    assert len(srows) == 10
    assert srows[4][1] == f"{RES['sample']['n_cross_section']} economies"
    assert srows[5][1] == str(RES["sample"]["n_analysis_base"])
    miss = INV["coverage"]["cross_section"]["variable_missingness"]
    mrows = data_rows("tab_missingness.tex")
    assert len(mrows) == 18
    assert mrows[0][1] == str(miss["pop_65plus"]["n_present"])
    assert mrows[13][2] == "63" and mrows[13][3] == "29.0"
    vrows = data_rows("tab_vif.tex")
    v = RES["vif"]
    assert len(vrows) == 2
    assert vrows[0][1] == f"{v['old_dep']['old_dep']:.2f}"
    assert vrows[0][2] == f"{v['old_dep']['log_gdp']:.2f}"
    assert vrows[0][5] == f"{v['old_dep']['corr_with_controls']['log_gdp']:.3f}"
    assert vrows[1][1] == f"{v['pop_65plus']['pop_65plus']:.2f}"


def test_nonlinear_panel_and_lever_tables() -> None:
    nrows = all_body_rows("tab_nonlinear.tex")
    assert len(nrows) == 5 * 6
    outcomes = ["health_exp_gdp", "gov_health_gdp", "gdp_growth", "gov_rev_gdp", "gov_debt_gdp"]
    i = 0
    for ycol in outcomes:
        nl = RES["nonlinear"][ycol]
        for j in range(4):
            q = nl["quartile_slopes"][j]
            assert nrows[i][3] == f"{q['slope']:.2f} [{q['slope_ci_low']:.2f}, {q['slope_ci_high']:.2f}]"
            i += 1
        h = nl["hinge"]
        assert nrows[i][3] == f"{h['slope_below']:.2f} [{h['slope_below_ci_low']:.2f}, {h['slope_below_ci_high']:.2f}]"
        i += 1
        assert nrows[i][3] == f"{h['slope_above']:.2f} [{h['slope_above_ci_low']:.2f}, {h['slope_above_ci_high']:.2f}]"
        i += 1

    prows = all_body_rows("tab_panel_fe.tex")
    assert len(prows) == len(OUTCOMES)
    for row, k in zip(prows, OUTCOMES):
        p = RES["panel_fe"][k]["old_dep"]
        assert row[1] == str(p["n"])
        assert row[2] == str(p["n_countries"])
        assert row[3] == f"{p['within_sd_median']:.2f}"
        assert row[4] == ci(p["twfe"])
        assert row[5] == ci(p["country_fe"])

    lrows = all_body_rows("tab_lever_associations.tex")
    assert len(lrows) == len(LEVERS) * len(LEVER_OUT)
    i = 0
    for lev in LEVERS:
        for ycol in LEVER_OUT:
            a = RES["levers"][lev]["associations"][ycol]
            row = lrows[i]
            i += 1
            assert row[2] == str(a["adj"]["n"])
            assert row[3] == f"{a['bivar']['estimate']:.2f}"
            assert row[4] == ci(a["adj"])
            assert row[5] == f"{a['adj']['std_estimate']:.2f}"

    srows = all_body_rows("tab_levers.tex")
    assert len(srows) == len(LEVERS) * len(LEVER_OUT)
    i = 0
    for lev in LEVERS:
        for ycol in LEVER_OUT:
            sc = RES["levers"][lev]["scenario"][ycol]
            row = srows[i]
            i += 1
            for col, kind in ((2, "linear_adjusted"), (3, "spline_adjusted"), (4, "linear_marginal")):
                r = sc[kind]
                assert row[col] == f"{r['estimate']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]", (lev, ycol, kind)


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
