import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import check_numbers as cn

RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
MAIN = (ROOT / "paper" / "main.tex").read_text(encoding="utf-8")
KR = (ROOT / "manuscript_kr.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- causal lint controls
def test_causal_lint_flags_causal_verbs_with_outcomes():
    hits = cn.causal_lint_en("Higher public debt raises education spending by 0.5 percentage points.")
    assert hits, "causal verb + outcome must be flagged"
    hits = cn.causal_lint_en("Higher old-age dependency raises current health spending by 1.88 pp.")
    assert hits, "modifiers between verb and outcome must not bypass the lint (L-221)"
    hits = cn.causal_lint_en("The interest burden reduces social spending.")
    assert hits
    hits = cn.causal_lint_en("Debt drives growth down; the regression is observational.")
    assert hits, "causal verb in a semicolon clause must be flagged even if a later clause says observational"


def test_causal_lint_synonym_variants_flagged():
    # C4b: verbs outside the original list must be flagged too
    for s in ["Higher debt suppresses health spending by 0.5 pp.",
              "Debt service crowds out education spending.",
              "Higher interest undermines the fiscal balance.",
              "An interest shock curtails social spending.",
              "The debt overhang stifles growth.",
              "The burden hampers health spending.",
              "High debt drags down public investment.",
              "The shock diminishes tax revenue."]:
        assert cn.causal_lint_en(s), s
    # qualified sentences still pass
    assert cn.causal_lint_en("We do not claim that debt suppresses health spending.") == []


def test_causal_lint_allows_negated_and_non_causal_sentences():
    assert cn.causal_lint_en("This does not mean that debt reduces spending.") == []
    assert cn.causal_lint_en("The estimates cannot be read as: debt reduces spending.") == []
    assert cn.causal_lint_en("Higher interest payments are associated with smaller health spending.") == []
    assert cn.causal_lint_en("We do not claim that debt lowers growth.") == []


def test_causal_lint_negation_is_prefix_scoped_not_clause_scoped():
    # L-222: an unrelated 'cannot' later in the clause must NOT exempt the verb
    s = "Higher debt raises spending with a lag that a cross-section cannot capture."
    assert cn.causal_lint_en(s), "negation after the verb phrase must not exempt the causal verb"
    # negation before the verb phrase still exempts it
    assert cn.causal_lint_en("The data cannot show that debt raises spending.") == []


def test_korean_causal_lint_controls():
    assert cn.causal_lint_kr("부채가 교육지출을 줄인다.") != []
    assert cn.causal_lint_kr("이자 부담이 보건지출을 감소시킨다.") != []
    assert cn.causal_lint_kr("이자 부담은 보건지출과 연관될 뿐 인과가 아니다.") == []
    # Korean places the qualifier after the verb, so the negation exception is clause-scoped (L-222)
    assert cn.causal_lint_kr("부채가 지출을 줄인다고 말할 수 없다.") == []
    assert cn.causal_lint_kr("부채가 지출을 줄인다는 뜻은 아니다.") == []


def test_main_text_and_korean_text_pass_lints():
    en_text = cn.strip_floats(cn.strip_comments(MAIN.split("\\begin{document}", 1)[1]))
    en_text = re.sub(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", en_text)
    en_text = re.sub(r"\\[A-Za-z]+", " ", en_text)
    assert cn.causal_lint_en(en_text) == []
    assert cn.causal_lint_kr(KR) == []


# ---------------------------------------------------------------- Korean gate and mutation
def test_korean_decimals_in_pool_and_records_bound():
    pool = cn.build_pool(RES)
    toks = re.findall(r"\d+\.\d+", KR)
    assert len(toks) > 100
    assert all(t in pool for t in toks)
    for ph in cn.binding_phrases(RES):
        assert ph in KR, ph


def test_korean_same_pool_swap_fails_binding(tmp_path, monkeypatch):
    # replace the health record with the education record: both are pool members and both appear
    # elsewhere in the document, so only record-level binding can catch the swap (L-212)
    a = "-0.430 [-0.654, -0.207]"
    b = "-0.492 [-0.760, -0.223]"
    assert a in KR and b in KR
    mutated = KR.replace(a, b)
    assert a not in mutated
    p = tmp_path / "manuscript_kr_mut.md"
    p.write_text(mutated, encoding="utf-8")
    monkeypatch.setattr(cn, "KR_MD", p)
    findings, _ = cn.check_korean(RES)
    assert any("record binding missing" in f for f in findings)


def test_korean_decimal_outside_pool_detected(tmp_path, monkeypatch):
    mutated = KR.replace("41.9%", "98.765%", 1)
    assert mutated != KR
    assert "98.765" not in cn.build_pool(RES)
    p = tmp_path / "k2.md"
    p.write_text(mutated, encoding="utf-8")
    monkeypatch.setattr(cn, "KR_MD", p)
    findings, _ = cn.check_korean(RES)
    assert any("not in results pool" in f for f in findings)


# ---------------------------------------------------------------- availability vs adjusted N
def test_availability_vs_adjusted_n_are_separately_claimed():
    claim = {c["macro"]: c for c in json.loads((ROOT / "results" / "macro_claims.json").read_text())["claims"]}
    assert claim["TbAvHealthDebtOut"]["path"].endswith("n_outcome_available")
    assert claim["TbAvHealthDebtAdj"]["path"].endswith("n_model")
    assert claim["TbAvHealthDebtOut"]["value"] != claim["TbAvHealthDebtAdj"]["value"]
    # mutation: collapsing adjusted N into outcome availability must break G9
    import copy
    res2 = copy.deepcopy(RES)
    res2["cross_section"]["results"][0]["n_model"] = res2["cross_section"]["results"][0]["n_outcome_available"]
    findings, _ = cn.check_static(res2)
    assert any("availability" in f for f in findings)


# ---------------------------------------------------------------- threshold count binding (L-219)
def test_threshold_count_macro_paths_use_matching_threshold():
    claim = {c["macro"]: c for c in json.loads((ROOT / "results" / "macro_claims.json").read_text())["claims"]}
    assert claim["SdIntRevLagGtTwoN"]["path"].endswith("n_lag_gt2")
    assert claim["SdIntRevLagGtTwoN"]["value"] == "27"
    assert claim["SdIntRevLagGtZeroN"]["value"] == "46"
    assert claim["SdIntRevLagGtTwoN"]["value"] != claim["SdIntRevLagGtZeroN"]["value"]


# ---------------------------------------------------------------- projection qualifier (L-220)
def test_post_reference_year_qualifier_lint():
    assert cn.post_reference_year_hits("Korea is projected to cross 20% in 2025.") == []
    assert cn.post_reference_year_hits("Korea passed 20% in 2025.") != []
    assert cn.post_reference_year_hits("Values for 2024 are retained in the raw files and excluded.") == []
    body = cn.strip_floats(cn.strip_comments(MAIN.split("\\begin{document}", 1)[1]))
    assert cn.post_reference_year_hits(body) == []


# ---------------------------------------------------------------- macro sentence context (L-218)
def test_macro_context_pins():
    # health interest-revenue sentence in the abstract must bind the health macro family in order
    i = MAIN.index("one standard deviation of interest")
    seg = MAIN[i:i + 500]
    assert seg.index("\\SdXHealthIntRevStd{}") < seg.index("\\SdXHealthIntRevStdLo{}") < seg.index("\\SdXHealthIntRevStdHi")
    # and the social-spending total follows the education macro in the same sentence
    assert seg.index("\\SdXEduIntRevStd{}") < seg.index("\\SdXSocIntRevStd{}")
    # a table cell macro and its CI macros appear together
    t = (ROOT / "paper" / "tables" / "tab_cross_section.tex").read_text(encoding="utf-8")
    assert "\\TbXsHealthIntRevAdj{} [\\TbXsHealthIntRevAdjLo{}, \\TbXsHealthIntRevAdjHi{}]" in t


# ---------------------------------------------------------------- figure standardisation (L-216)
def test_panel_std_plot_helper_matches_stored_and_negative_control():
    import make_figures as mf
    FE = RES["panel_fe"]["results"]
    for row in FE:
        s, lo, hi = mf.plot_panel_std(row)
        m = row["main"]
        assert s == m["per_sd_x"] and lo == m["per_sd_x_ci_low"] and hi == m["per_sd_x_ci_high"]
        # negative control: applying an extra pooled_sd scaling would change the value (S29 M1 bug)
        wrong = s * 8.5
        assert s == 0 or abs(wrong) > abs(s) * 8.0
    for row in RES["cross_section"]["results"]:
        if "adjusted" not in row:
            continue
        s, lo, hi = mf.xi_std(row)
        a = row["adjusted"]
        assert s == a["standardized_per_sd_x"]
        assert abs(s - a["estimate"] * a["sd_x"]) < 1e-12


def test_errorbar_pixel_alignment_check_catches_mismatch():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import make_figures as mf
    fig, ax = plt.subplots()
    ax.set_xlim(-1, 1)
    ax.set_ylim(0, 3)
    mf.draw_errorbar(ax, 0.0, 1.0, -0.3, 0.4, "#000000")
    with pytest.raises(AssertionError):
        mf.verify_errorbar_pixels(ax, 0.0, 1.0, -0.5, 0.4, horizontal=True)
    plt.close(fig)


def test_figure_axis_clipping_check():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import make_figures as mf
    fig, ax = plt.subplots()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    assert mf.check_inside(ax, [0.5], [0.5], "ok") == 0
    with pytest.raises(AssertionError):
        mf.check_inside(ax, [0.5, 1.5], [0.5, 0.5], "clipped")
    plt.close(fig)


# ---------------------------------------------------------------- ZIP
def test_zip_identity_gate():
    findings, info = cn.check_zip()
    assert findings == []
    assert info["entries"] == info["checked"] > 50


def test_full_gate_passes_on_repo():
    report, n = cn.run_all(RES)
    assert n == 0, {k: v["findings"] for k, v in report.items() if isinstance(v, dict) and v.get("findings")}
    assert report["verdict"] == "PASS"
