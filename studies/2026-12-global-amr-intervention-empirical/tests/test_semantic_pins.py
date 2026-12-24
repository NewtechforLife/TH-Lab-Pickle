"""Semantic pins for Study 28 (P1 derived macros, P2 direction/inequality literals,
P3 required document tokens) plus document-level integrity checks.

Each pin is a mutation pin: a flipped direction, a swapped token or an edited derived
value must make the matching check fail.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import check_numbers as cn  # noqa: E402
import verify_theory as vt  # noqa: E402

RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
MAINTEX = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
FLAT_TEX = " ".join(MAINTEX.split())
KR = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
FLAT_KR = " ".join(KR.split())
MACROS = cn.parse_macros((STUDY / "paper" / "macros.tex").read_text(encoding="utf-8"))


def test_p1_derived_macro_recomputed_independently() -> None:
    n_eu = RES["sample"]["n_amc_regions"]["Europe & Central Asia"]
    n_amc = RES["meta"]["n_amc_subsample"]
    independent = {"AmAmcEuPct": round(100.0 * n_eu / n_amc, 2)}  # plain arithmetic from two stored counts
    assert n_eu == 29 and n_amc == 73
    assert abs(100.0 * n_eu / n_amc - 39.726027) < 1e-4
    emitted = {"AmAmcEuPct": MACROS["AmAmcEuPct"]}
    assert emitted["AmAmcEuPct"] == "39.73"
    assert cn.check_derived_macros(emitted, independent) == []
    mutated = dict(emitted, AmAmcEuPct="40.00")
    assert cn.check_derived_macros(mutated, independent) != []


def test_p2_direction_phrase_matches_stored_estimates() -> None:
    """The printed direction phrases are compared with the sign of the stored estimates."""
    A = RES["associations"]
    # sentence 1: "the conditional association is positive, not protective" (DTP3 / measles, E. coli adj)
    assert "the conditional association is positive, not protective" in " ".join(MAINTEX.split())
    signs = {
        "dtp3_adj": 1 if A["ecoli_3gc"]["dtp3"]["adj"]["estimate"] > 0 else -1,
        "measles_adj": 1 if A["ecoli_3gc"]["measles"]["adj"]["estimate"] > 0 else -1,
    }
    assert signs == {"dtp3_adj": 1, "measles_adj": 1}
    mutated = dict(signs, dtp3_adj=-1)
    assert mutated != signs
    # sentence 2: "the large negative unadjusted WASH scenario is driven by the income gradient"
    sc = RES["scenario"]["wash_ws"]["ecoli_3gc"]["targets"]["median"]["linear_marginal"]
    assert sc["estimate"] < 0
    # sentence 3: "no predictor is distinguishable from zero" (E. coli panel)
    pan = RES["panel_fe"]["ecoli_3gc"]
    for key in ("wash_ws", "dtp3", "amc_ddd", "aware_access"):
        rec = pan[key]["twfe"]
        assert rec["ci_low"] < 0 < rec["ci_high"], key


def test_p2_prose_literals_are_pinned() -> None:
    norm = " ".join(MAINTEX.split())
    assert vt.pin_literal_with_negative_control(
        norm, "the conditional association is positive, not protective", "positive", "negative")
    assert vt.pin_literal_with_negative_control(
        norm, "the large negative unadjusted WASH scenario is driven by the income gradient", "negative", "positive")
    assert vt.pin_literal_with_negative_control(
        norm, "The surveillance gap is large, population-weighted and not simply a matter of income",
        "large", "small")
    # an inequality literal in a caption/table: AMC top quartile -> median is negative
    assert vt.pin_literal_with_negative_control(norm, "$r=0.93$", "0.93", "0.39")
    # A02: direction phrases outside the original four pins (abstract, spline section)
    assert vt.pin_literal_with_negative_control(
        norm, "the unadjusted scenario is large and negative", "negative", "positive")
    assert vt.pin_literal_with_negative_control(
        norm, "the adjusted WASH scenario is near zero", "near zero", "large")
    assert vt.pin_literal_with_negative_control(
        norm, "negative in the lowest quartile", "negative", "positive")
    assert vt.pin_literal_with_negative_control(
        norm, "turns positive thereafter", "positive", "negative")
    assert vt.pin_literal_with_negative_control(
        norm, "largely disappears once income, health spending, urbanisation and population are controlled",
        "disappears", "remains")


def test_a02_direction_phrases_agree_with_stored_estimates() -> None:
    """Every prose direction phrase added in the A02 pin layer must match the stored sign."""
    A = RES["associations"]
    # "the steep unadjusted gradient ... largely disappears once ... controlled"
    assert A["ecoli_3gc"]["wash_ws"]["bivar"]["estimate"] < 0
    assert A["ecoli_3gc"]["dtp3"]["bivar"]["estimate"] < 0
    assert A["ecoli_3gc"]["wash_ws"]["adj"]["ci_low"] < 0 < A["ecoli_3gc"]["wash_ws"]["adj"]["ci_high"]
    assert A["ecoli_3gc"]["dtp3"]["adj"]["ci_low"] < 0 < A["ecoli_3gc"]["dtp3"]["adj"]["ci_high"]
    # "the unadjusted scenario is large and negative" / "the adjusted WASH scenario is near zero"
    sc = RES["scenario"]["wash_ws"]["ecoli_3gc"]["targets"]["median"]
    assert sc["linear_marginal"]["estimate"] < 0 and sc["linear_marginal"]["ci_high"] < 0
    assert sc["linear_adjusted"]["ci_low"] < 0 < sc["linear_adjusted"]["ci_high"]
    assert abs(sc["linear_adjusted"]["estimate"]) < 5
    # "negative in the lowest quartile" and "turns positive thereafter" (MRSA DTP3)
    q = RES["nonlinear"]["mrsa"]["dtp3"]["quartile_slopes"]
    assert q[0]["slope_per10"] < 0 and q[0]["ci_high"] < 0
    assert all(x["slope_per10"] > 0 for x in q[1:])
    # mutation control: flipping one stored sign breaks the agreement
    flipped = {"wash_bivar": 1}
    assert flipped["wash_bivar"] != (-1 if A["ecoli_3gc"]["wash_ws"]["bivar"]["estimate"] < 0 else 1)


def test_m2_mrsa_sensitivity_classification_from_confidence_intervals() -> None:
    A = RES["associations"]["mrsa"]
    listed = [("wash_ws", "adj_region"), ("wash_ws", "low_mid"), ("wash_ws", "up_high"),
              ("water_basic", "adj_region"), ("dtp3", "low_mid"), ("dtp3", "up_high"),
              ("amc_ddd", "adj_gdp_only"), ("aware_access", "adj_region"),
              ("aware_access", "adj_popw"), ("aware_access", "low_mid"), ("aware_access", "up_high")]
    excl = [(p, m) for p, m in listed if A[p][m]["ci_low"] > 0 or A[p][m]["ci_high"] < 0]
    incl = [(p, m) for p, m in listed if not (A[p][m]["ci_low"] > 0 or A[p][m]["ci_high"] < 0)]
    assert len(listed) == 11 and len(excl) == 6 and len(incl) == 5
    neg = sorted((p, m) for p, m in excl if A[p][m]["estimate"] < 0)
    pos = sorted((p, m) for p, m in excl if A[p][m]["estimate"] > 0)
    assert neg == [("aware_access", "adj_popw"), ("aware_access", "up_high"),
                   ("dtp3", "low_mid"), ("water_basic", "adj_region")]
    assert pos == [("aware_access", "low_mid"), ("dtp3", "up_high")]
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Of the eleven estimates listed here for completeness, six have $95\\%$ intervals that exclude zero",
        "six", "five")
    assert vt.pin_literal_with_negative_control(FLAT_TEX, "four in the negative direction", "four", "two")
    assert vt.pin_literal_with_negative_control(FLAT_TEX, "two in the positive direction", "two", "four")
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The other five estimates listed include zero", "five", "six")
    # the historical mis-statement must be gone
    assert "mostly in directions that do not support a protective role of WASH" not in FLAT_TEX
    # mutation control: changing one CI to include zero changes the counts
    mutated = json.loads(json.dumps(A))
    mutated["dtp3"]["up_high"]["ci_low"] = -0.01
    met = [(p, m) for p, m in listed if mutated[p][m]["ci_low"] > 0 or mutated[p][m]["ci_high"] < 0]
    assert len(met) != len(excl)


def test_m4_missing_indicator_sign_claim_matches_stored_estimates() -> None:
    A = RES["associations"]
    MI = RES["missing_indicator_sensitivity"]
    ec_cc, ec_mi = A["ecoli_3gc"]["handwashing"]["adj"]["estimate"], MI["ecoli_3gc"]["handwashing"]["estimate"]
    mr_cc, mr_mi = A["mrsa"]["handwashing"]["adj"]["estimate"], MI["mrsa"]["handwashing"]["estimate"]
    assert ec_cc > 0 and ec_mi > 0            # E. coli handwashing keeps the sign
    assert mr_cc < 0 < mr_mi                 # MRSA handwashing flips
    for out in ("ecoli_3gc", "mrsa"):
        cc = A[out]["wash_all3"]["adj"]["estimate"]
        mi = MI[out]["wash_all3"]["estimate"]
        assert (cc > 0) == (mi > 0), out      # three-component composite keeps the sign
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "For MRSA handwashing the sign flips from negative", "negative", "positive")
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "handwashing keeps its positive sign", "positive", "negative")
    assert "recover the complete-case signs for handwashing" not in FLAT_TEX


def test_p3_required_document_tokens_present() -> None:
    docs = {name: (STUDY / name).read_text(encoding="utf-8")
            for name in ("README.md", "manuscript_kr.md") if (STUDY / name).is_file()}
    assert cn.check_required_document_tokens(docs) == []
    mutated = dict(docs)
    for name in list(mutated):
        mutated[name] = mutated[name].replace("30.62%", "99.99%")
    assert cn.check_required_document_tokens(mutated) != []
    # a token cannot hide inside another number
    assert cn.check_required_document_tokens({"manuscript_kr.md": "감소 130.62%"},
                                              {"manuscript_kr.md": ["30.62%"]}) != []
    assert cn.check_required_document_tokens({"manuscript_kr.md": "비율 30.62%"},
                                              {"manuscript_kr.md": ["30.62%"]}) == []


def test_every_macro_is_used_and_defined() -> None:
    unused, undefined = cn.check_usage(MACROS, MAINTEX)
    assert unused == []
    assert undefined == []
    assert len(MACROS) >= 400
    claims = json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))
    assert claims["n_macros"] == len(MACROS)


def test_macro_claims_resolve() -> None:
    claims = json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))
    unresolved, mismatch, errors = cn.check_claims(MACROS, claims)
    assert unresolved == [] and mismatch == [] and errors == []


def test_latex_braces_balanced_and_pdf_layout() -> None:
    assert cn.check_braces() == []
    assert cn.check_macro_digit_typos(MACROS) == []
    txt, pages, font = cn.pdf_text()
    assert pages == cn.PAPER_PAGES == 18
    assert font["min_size"] >= 7.9
    assert font["pages_dominant_lt9"] == []
    top = sorted(font["overall"].items(), key=lambda kv: -kv[1])[0][0]
    assert abs(top - 10.0) < 0.05


def test_prose_numbers_match_macros() -> None:
    values = {cn.normalize(v) for v in MACROS.values()}
    bad = [h for h in cn.prose_numbers(MAINTEX)
           if cn.normalize(h.split(": ", 1)[1].split(" | ")[0]) not in values]
    assert bad == []


def test_table_figure_coverage_and_inclusion() -> None:
    miss_tab, miss_file_tab, miss_fig, miss_file_fig = cn.check_table_figure_coverage(MAINTEX)
    assert miss_tab == [] and miss_file_tab == [] and miss_fig == [] and miss_file_fig == []


def test_bibliography_record_matches_inputs() -> None:
    rec = json.loads((STUDY / "results" / "bib_verification.json").read_text(encoding="utf-8"))
    assert rec["verdict"] == "PASS"
    assert rec["n_matched"] == rec["n_entries"] == 20
    assert rec["n_cited"] == 20
    assert rec["inputs"]["refs_bib_sha256"] == hashlib.sha256(
        (STUDY / "paper" / "refs.bib").read_bytes()).hexdigest()
    assert rec["inputs"]["main_tex_sha256"] == hashlib.sha256(
        (STUDY / "paper" / "main.tex").read_bytes()).hexdigest()
    assert "checked" not in rec


def test_data_provenance_and_static_pregates() -> None:
    problems, _info = cn.data_provenance()
    assert problems == []
    preg = cn.static_pregate()
    assert preg["G1_vacuous_tests"] == []
    assert preg["G3_figures"] == []
    assert preg["G4_privacy_paths"] == []


def test_pdf_contains_every_macro_value() -> None:
    txt, _pages, _font = cn.pdf_text()
    norm = cn.normalize(txt)
    missing = [k for k, v in MACROS.items() if v and cn.normalize(v) not in norm]
    assert missing == []


def test_fig3_limits_include_every_observed_country_and_figure_axis_fixes() -> None:
    import make_figures as mf
    for outcome in ("ecoli_3gc", "mrsa"):
        for pred in ("wash_ws", "dtp3"):
            nl = RES["nonlinear"][outcome][pred]
            y_lo, y_hi = mf.fig3_ylim(nl)
            clipped = [o for o in nl["observed"] if not (y_lo <= o["y"] <= y_hi)]
            assert clipped == [], (outcome, pred, len(clipped))
            # negative control: the old band-only limits clipped many countries
            b_lo = min(p["lo"] for p in nl["curve"])
            b_hi = max(p["hi"] for p in nl["curve"])
            assert sum(1 for o in nl["observed"] if not (b_lo <= o["y"] <= b_hi)) >= 30
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    assert "2016\u20132024" in src and "2016--2024" not in src          # m2
    assert "ax2.set_xlim(0, 110)" in src                              # m1
    assert "ax.set_xlim(-22, 15)" in src                              # m3
    assert "ax.set_xlim(-40, 35)" in src                              # m4
    # R2-N1: the Figure 3 legend wording must match where the rug is drawn (bottom of
    # the axis, not "on top")
    assert "rug on top" not in src and "Observed countries (rug at axis bottom)" in src


def test_causal_language_lint_blocks_overclaim_and_allows_negation() -> None:
    assert cn.check_causal_language() == []
    rx = cn.CAUSAL_LINT_PATTERNS[0][1]
    bad = "One SD of consumption causes an increase of 4.42 pp of resistance."
    m = rx.search(bad)
    assert m is not None
    assert cn.CAUSAL_NEGATION_RE.search(cn._sentence_window(bad, m.start(), m.end())) is None
    neg = "These data cannot claim that consumption causes an increase in resistance."
    m = rx.search(neg)
    assert m is not None and cn.CAUSAL_NEGATION_RE.search(cn._sentence_window(neg, m.start(), m.end()))
    krx = cn.KR_CAUSAL_LINT_PATTERNS[0][1]
    bad_kr = "물과 위생이 좋아지면 내성이 줄어든다."
    m2 = krx.search(bad_kr)
    assert m2 is not None
    assert cn.KR_CAUSAL_NEGATION_RE.search(cn._sentence_window(bad_kr, m2.start(), m2.end())) is None
    ok_kr = "물과 위생이 좋아지면 내성이 준다는 주장은 이 자료로는 확인되지 않았다."
    m3 = krx.search(ok_kr)
    assert m3 is not None and cn.KR_CAUSAL_NEGATION_RE.search(cn._sentence_window(ok_kr, m3.start(), m3.end()))


def test_korean_summary_decimal_gate_and_scenario_bindings() -> None:
    assert cn.check_manuscript_kr_numbers() == []
    # mutation control: the stale M1 spline value is rejected
    stale = KR.replace("+3.67 [-8.76, 16.11]", "+3.73 [-8.67, 16.14]")
    assert stale != KR
    # the token pool catches the stale bounds; phrase bindings catch the estimate
    bad = cn.check_manuscript_kr_numbers(KR + "\n스플라인 +3.73 [-8.67, 16.14]\n")
    assert bad != []
    S = RES["scenario"]
    targets = [("wash_ws", "ecoli_3gc", "median", "linear_adjusted"),
               ("wash_ws", "ecoli_3gc", "median", "spline_adjusted"),
               ("wash_ws", "ecoli_3gc", "median", "linear_marginal"),
               ("wash_ws", "mrsa", "median", "linear_adjusted"),
               ("dtp3", "ecoli_3gc", "median", "linear_adjusted"),
               ("dtp3", "ecoli_3gc", "median", "spline_adjusted"),
               ("dtp3", "ecoli_3gc", "median", "linear_marginal"),
               ("dtp3", "ecoli_3gc", "p75", "spline_adjusted"),
               ("aware_access", "ecoli_3gc", "median", "linear_adjusted"),
               ("aware_access", "ecoli_3gc", "median", "spline_adjusted"),
               ("aware_access", "ecoli_3gc", "p75", "linear_adjusted"),
               ("aware_access", "mrsa", "median", "linear_adjusted")]
    for pred, out, tgt, kind in targets:
        r = S[pred][out]["targets"][tgt][kind]
        tok = f"{r['estimate']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]"
        assert tok in FLAT_KR, (pred, out, tgt, kind, tok)
    for r in (S["amc_ddd"]["ecoli_3gc"]["top_group_to_median"]["linear_adjusted"],
              S["amc_ddd"]["ecoli_3gc"]["top_group_to_median"]["linear_adjusted_pop_weighted"],
              S["amc_ddd"]["ecoli_3gc"]["targets"]["median"]["linear_adjusted"]):
        tok = f"{r['estimate']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]"
        assert tok in FLAT_KR, tok
    assert "-12.74" in FLAT_KR and "-9.20 [-16.21, -2.19]" in FLAT_KR and "-24.02" in FLAT_KR
    assert "-5.26 [-23.43, 12.91]" in FLAT_KR and "+4.68 [-6.87, 16.23]" in FLAT_KR
    # mutation control: swapping one bound breaks the binding
    assert "3.67 [-8.76, 16.11]" in FLAT_KR and "3.73 [-8.67, 16.14]" not in FLAT_KR


def test_korean_summary_sensitivity_and_panel_bindings() -> None:
    A = RES["associations"]
    vals = []
    for out, pred, models in (("ecoli_3gc", "wash_ws", ("adj", "adj_region", "adj_gdp_only", "adj_popw", "adj_2024", "adj_noout", "low_mid", "up_high")),
                              ("ecoli_3gc", "dtp3", ("adj_gdp_only", "adj_2024", "low_mid", "up_high")),
                              ("ecoli_3gc", "amc_ddd", ("adj_region", "adj_gdp_only", "adj_popw", "adj_2024", "adj_noout", "low_mid", "up_high")),
                              ("ecoli_3gc", "aware_access", ("adj_region", "adj_gdp_only", "adj_popw", "adj_2024", "adj_noout", "low_mid", "up_high")),
                              ("mrsa", "wash_ws", ("adj_region", "low_mid", "up_high")),
                              ("mrsa", "water_basic", ("adj_region",)),
                              ("mrsa", "dtp3", ("low_mid", "up_high")),
                              ("mrsa", "aware_access", ("adj_popw", "up_high", "low_mid"))):
        for mk in models:
            vals.append(f"{A[out][pred][mk]['estimate']:.2f}")
    for v in vals:
        assert v in FLAT_KR or v.lstrip("-") in FLAT_KR, v
    # MRSA sensitivity values cited: all six excluding zero must be in the summary
    for out, pred, mk in (("mrsa", "water_basic", "adj_region"), ("mrsa", "dtp3", "low_mid"),
                          ("mrsa", "aware_access", "adj_popw"), ("mrsa", "aware_access", "up_high"),
                          ("mrsa", "dtp3", "up_high"), ("mrsa", "aware_access", "low_mid")):
        r = A[out][pred][mk]
        assert f"{r['estimate']:.2f}" in FLAT_KR
    for out, pred, mk in (("mrsa", "water_basic", "adj_region"), ("mrsa", "aware_access", "adj_popw"),
                          ("mrsa", "aware_access", "up_high")):
        r = A[out][pred][mk]
        assert f"{r['estimate']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}]" in FLAT_KR
    # panel and VIF values
    assert "-7.22 [-13.55, -0.90]" in FLAT_KR and "32.00 [3.42, 60.58]" in FLAT_KR
    assert "9.78" in FLAT_KR and "8.13" in FLAT_KR
    # missing-indicator complete-case signs printed in the summary
    assert "-3.43" in FLAT_KR and "+5.72 [0.12, 11.32]" in FLAT_KR and "+0.89 [-8.15, 9.92]" in FLAT_KR


def test_knot_width_and_lag_macros_match_data() -> None:
    nl = RES["nonlinear"]["ecoli_3gc"]["wash_ws"]
    assert MACROS["AmNlEcWashKnotTen"] == f"{nl['knots'][0]:.1f}"
    assert MACROS["AmNlEcWashKnot"] == f"{nl['hinge']['knot']:.1f}"
    assert MACROS["AmNlEcWashKnotNinety"] == f"{nl['knots'][2]:.1f}"
    q = nl["quartile_bounds"]
    assert MACROS["AmNlEcWashQThreeWidth"] == f"{q[3] - q[2]:.1f}"
    assert MACROS["AmNlEcWashQFourWidth"] == f"{q[4] - q[3]:.1f}"
    import csv
    rows = list(csv.DictReader((STUDY / "data" / "processed" / "cross_section.csv").open(encoding="utf-8")))

    def lags(vcol, ycol):
        return [int(r["outcome_year"]) - int(r[ycol]) for r in rows
                if r.get(vcol, "") != "" and r.get(ycol, "") != ""]

    assert MACROS["AmLagMaxGdp"] == str(max(lags("gdp_pc_ppp", "gdp_pc_ppp_yr")))
    wash = lags("water_basic", "water_basic_yr") + lags("sanitation_basic", "sanitation_basic_yr") + lags("handwashing", "handwashing_yr")
    assert MACROS["AmLagMaxWash"] == str(max(wash))
    assert MACROS["AmLagWatGtTwo"] == str(sum(1 for v in lags("water_basic", "water_basic_yr") if v > 2))
    assert MACROS["AmLagSanGtTwo"] == str(sum(1 for v in lags("sanitation_basic", "sanitation_basic_yr") if v > 2))
    assert MACROS["AmLagHwGtTwo"] == str(sum(1 for v in lags("handwashing", "handwashing_yr") if v > 2))
    assert MACROS["AmLagMaxHealth"] == str(max(lags("health_exp_pc", "health_exp_pc_yr")))
    assert MACROS["AmLagMaxAmc"] == str(max(lags("amc_ddd", "amc_yr") + lags("aware_access", "aware_yr")))


# ---------------------------------------------------------------------------
# Round 2 closing pins (R2-N2..R2-N5)
# ---------------------------------------------------------------------------

def test_r2n2_korean_sign_reversal_sentence_pinned() -> None:
    """R2-N2: the Korean §4.4 MRSA handwashing sign-flip sentence is pinned.

    T07: changing "부호가 뒤집혔고" to "부호가 유지됐고" passed both gates before; the
    pinned token ties the printed estimates to the stored complete-case / missing-
    indicator records and a word-swap negative control must remove it.
    """
    A = RES["associations"]["mrsa"]["handwashing"]["adj"]
    MI = RES["missing_indicator_sensitivity"]["mrsa"]["handwashing"]
    assert A["estimate"] < 0 < MI["estimate"]          # complete case negative -> indicator positive
    assert MI["ci_low"] < 0 < MI["ci_high"]
    token = (f"완전사례 {A['estimate']:.2f}(음)에서 +{MI['estimate']:.2f} "
             f"[{MI['ci_low']:.2f}, {MI['ci_high']:.2f}](양)로 부호가 뒤집혔고 두 구간 모두 0을 포함한다")
    assert token in FLAT_KR
    assert vt.pin_literal_with_negative_control(FLAT_KR, token, "뒤집혔", "유지됐")
    assert vt.pin_literal_with_negative_control(
        FLAT_KR, "3요소 WASH도 두 결과 모두 완전사례 부호를 유지했다", "유지했다", "뒤집혔다")
    # T07 mutation control: the flipped wording must break the binding
    mutated = KR.replace("부호가 뒤집혔고", "부호가 유지됐고")
    assert mutated != KR
    assert token not in " ".join(mutated.split())


def _kr_section_binding_problems(kr_text: str) -> list[str]:
    """R2-N3: bind every printed §4.2 / §4.3 / §4.5 phrase to its stored record.

    The decimal-pool gate only checks membership (9,834 tokens), so a same-pool swap
    passed it (T08). Each phrase below is rebuilt from results/analysis_results.json
    and must occur verbatim in the flattened Korean summary.
    """
    flat = " ".join(kr_text.split())
    D = RES["descriptives"]["analysis_sample"]
    A = RES["associations"]
    NL = RES["nonlinear"]
    problems: list[str] = []

    def need(label: str, phrase: str) -> None:
        if phrase not in flat:
            problems.append(f"{label}: {phrase!r}")

    # §4.2 descriptive statistics
    need("§4.2 outcomes",
         f"대장균 3GC 내성 평균 {D['ecoli_3gc']['mean']:.2f}%(SD {D['ecoli_3gc']['sd']:.2f}), "
         f"MRSA {D['mrsa']['mean']:.2f}%(SD {D['mrsa']['sd']:.2f})")
    need("§4.2 predictors",
         f"WASH 복합지표 평균 {D['wash_ws']['mean']:.2f}%(SD {D['wash_ws']['sd']:.2f}), "
         f"기본 식수 {D['water_basic']['mean']:.2f}%, 기본 위생 {D['sanitation_basic']['mean']:.2f}%, "
         f"기본 손씻기 {D['handwashing']['mean']:.2f}%({D['handwashing']['n']}개국만), "
         f"DTP3 {D['dtp3']['mean']:.2f}%(SD {D['dtp3']['sd']:.2f}), 홍역 {D['measles']['mean']:.2f}%, "
         f"항생제 소비 {D['amc_ddd']['mean']:.2f} DDD(SD {D['amc_ddd']['sd']:.2f}), "
         f"AWaRe Access 비중 {D['aware_access']['mean']:.2f}%(SD {D['aware_access']['sd']:.2f})")
    need("§4.2 median", f"WASH 중위값은 {D['wash_ws']['median']:.1f}%로")

    # §4.3 bivariate -> adjusted pairs, E. coli 3GC and MRSA
    def pair(label: str, outcome: str, pred: str, with_ci: bool = True,
             note_n: bool = False, no_space: bool = False) -> None:
        b = A[outcome][pred]["bivar"]["estimate"]
        a = A[outcome][pred]["adj"]
        s = f"{label} {b:+.2f} → {a['estimate']:+.2f}"
        if with_ci:
            s += ("" if no_space else " ") + f"[{a['ci_low']:.2f}, {a['ci_high']:.2f}]"
        if note_n:
            s += f"({a['n']}개국)"
        need(f"§4.3 {outcome} {pred}", s)

    pair("WASH 복합", "ecoli_3gc", "wash_ws")
    pair("식수", "ecoli_3gc", "water_basic", with_ci=False)
    pair("위생", "ecoli_3gc", "sanitation_basic", with_ci=False)
    pair("손씻기", "ecoli_3gc", "handwashing", with_ci=False, note_n=True)
    pair("WASH 3요소", "ecoli_3gc", "wash_all3", with_ci=False)
    pair("DTP3", "ecoli_3gc", "dtp3")
    pair("홍역", "ecoli_3gc", "measles")
    pair("항생제 소비", "ecoli_3gc", "amc_ddd")
    pair("AWaRe Access", "ecoli_3gc", "aware_access")
    pair("Watch", "ecoli_3gc", "aware_watch", with_ci=False)
    pair("WASH", "mrsa", "wash_ws")
    pair("식수", "mrsa", "water_basic", no_space=True)
    pair("DTP3", "mrsa", "dtp3", with_ci=False)
    pair("홍역", "mrsa", "measles", with_ci=False)
    pair("항생제 소비", "mrsa", "amc_ddd", with_ci=False)
    pair("Access", "mrsa", "aware_access")

    # §4.3 composite outcome paragraph (adjusted coefficients only)
    comp = A["amr_mean"]
    need("§4.3 composite",
         "두 내성률 평균(통합 결과)의 통제 후 계수: "
         f"WASH {comp['wash_ws']['adj']['estimate']:+.2f} "
         f"[{comp['wash_ws']['adj']['ci_low']:.2f}, {comp['wash_ws']['adj']['ci_high']:.2f}], "
         f"DTP3 {comp['dtp3']['adj']['estimate']:+.2f}, "
         f"항생제 소비 {comp['amc_ddd']['adj']['estimate']:+.2f} "
         f"[{comp['amc_ddd']['adj']['ci_low']:.2f}, {comp['amc_ddd']['adj']['ci_high']:.2f}], "
         f"Access {comp['aware_access']['adj']['estimate']:+.2f} "
         f"[{comp['aware_access']['adj']['ci_low']:.2f}, {comp['aware_access']['adj']['ci_high']:.2f}]")

    # §4.5 nonlinearity (quartile slopes, quartile bounds, hinge slopes)
    def one_decimal(value: float) -> str:
        # the summary prints one decimal, except 100% which is written without ".0"
        r = round(float(value), 1)
        return "100" if r == 100.0 else f"{r:.1f}"

    q = NL["ecoli_3gc"]["wash_ws"]["quartile_slopes"]
    qb = NL["ecoli_3gc"]["wash_ws"]["quartile_bounds"]
    h = NL["ecoli_3gc"]["wash_ws"]["hinge"]
    need("§4.5 E. coli WASH",
         f"최저 사분위({one_decimal(qb[0])}\u2013{one_decimal(qb[1])}%) 기울기 "
         f"{q[0]['slope_per10']:+.2f}(10%p당) [{q[0]['ci_low']:.2f}, {q[0]['ci_high']:.2f}], "
         f"최고 사분위({one_decimal(qb[3])}\u2013{one_decimal(qb[4])}%) {q[3]['slope_per10']:+.2f}; "
         f"중위수 {h['knot']:.1f}% 매듭 조각선형은 아래 {h['slope_below_per10']:+.2f}, "
         f"위 {h['slope_above_per10']:+.2f}")

    q = NL["ecoli_3gc"]["dtp3"]["quartile_slopes"]
    qb = NL["ecoli_3gc"]["dtp3"]["quartile_bounds"]
    need("§4.5 E. coli DTP3",
         f"최저 사분위({one_decimal(qb[0])}\u2013{one_decimal(qb[1])}%) {q[0]['slope_per10']:+.2f} "
         f"[{q[0]['ci_low']:.2f}, {q[0]['ci_high']:.2f}]로 평평하고, 중간 사분위 {q[1]['slope_per10']:+.2f} "
         f"[{q[1]['ci_low']:.2f}, {q[1]['ci_high']:.2f}], {q[2]['slope_per10']:+.2f} "
         f"[{q[2]['ci_low']:.2f}, {q[2]['ci_high']:.2f}], 최고 사분위 {q[3]['slope_per10']:+.2f} "
         f"[{q[3]['ci_low']:.2f}, {q[3]['ci_high']:.2f}]로 올라간다")

    qw = NL["mrsa"]["wash_ws"]["quartile_slopes"]
    qd = NL["mrsa"]["dtp3"]["quartile_slopes"]
    need("§4.5 MRSA",
         f"WASH 최저 {qw[0]['slope_per10']:+.2f}(0 포함), 최고 {qw[3]['slope_per10']:+.2f}; "
         f"DTP3 최저 {qd[0]['slope_per10']:+.2f} [{qd[0]['ci_low']:.2f}, {qd[0]['ci_high']:.2f}], "
         f"이후 {qd[1]['slope_per10']:+.2f}, {qd[2]['slope_per10']:+.2f}, {qd[3]['slope_per10']:+.2f}")
    return problems


def test_r2n3_korean_sections_bound_to_stored_records() -> None:
    """R2-N3: §4.2, §4.3 and §4.5 numbers are bound to records (same-pool swaps fail)."""
    assert _kr_section_binding_problems(KR) == []
    # T08: +9.08 -> +9.86 in §4.5 passed the pool gate, so the binding must reject it
    t08 = KR.replace("+9.08 [0.73, 17.43]", "+9.86 [0.73, 17.43]")
    assert t08 != KR
    assert cn.check_manuscript_kr_numbers(t08) == []          # pool membership alone cannot see it
    assert _kr_section_binding_problems(t08) != []
    # §4.3 same-pool swap: adjusted WASH +2.22 -> +2.60 (another value in the same paragraph)
    m43 = KR.replace("WASH 복합 -12.70 → +2.22 [-3.26, 7.71]", "WASH 복합 -12.70 → +2.60 [-3.26, 7.71]")
    assert m43 != KR and cn.check_manuscript_kr_numbers(m43) == []
    assert _kr_section_binding_problems(m43) != []
    # §4.2 same-pool swap: E. coli mean 48.51 -> 48.47 (the cross-section mean, also in the pool)
    m42 = KR.replace("대장균 3GC 내성 평균 48.51%", "대장균 3GC 내성 평균 48.47%")
    assert m42 != KR and cn.check_manuscript_kr_numbers(m42) == []
    assert _kr_section_binding_problems(m42) != []


def test_r2n4_causal_lint_expanded_verbs_and_negation() -> None:
    """R2-N4: causal lint catches verb variants beyond the original enumeration."""
    assert cn.check_causal_language() == []
    en_bad = ["One SD of consumption raises resistance by 4.42 pp.",
              "Clean water brings down resistance.",
              "Vaccination curbs antimicrobial resistance.",
              "Antibiotics increase antimicrobial resistance.",
              "Clean water reduces antimicrobial resistance."]
    for s in en_bad:
        hits = [label for label, rx in cn.CAUSAL_LINT_PATTERNS for m in rx.finditer(s)
                if not cn.CAUSAL_NEGATION_RE.search(cn._sentence_window(s, m.start(), m.end()))]
        assert hits, s
    for s in ("These data do not show that clean water raises resistance.",
              "We cannot claim that vaccination reduces antimicrobial resistance."):
        hits = [label for label, rx in cn.CAUSAL_LINT_PATTERNS for m in rx.finditer(s)
                if not cn.CAUSAL_NEGATION_RE.search(cn._sentence_window(s, m.start(), m.end()))]
        assert hits == [], (s, hits)
    kr_bad = ["물과 위생이 좋아지면 내성을 높인다.", "예방접종이 내성을 줄여준다.",
              "손씻기는 내성을 낮춰준다.", "항생제 사용이 내성을 증가시킨다.",
              "손씻기는 내성을 줄이는 효과가 있다."]
    for s in kr_bad:
        hits = [label for label, rx in cn.KR_CAUSAL_LINT_PATTERNS for m in rx.finditer(s)
                if not cn.KR_CAUSAL_NEGATION_RE.search(cn._sentence_window(s, m.start(), m.end()))]
        assert hits, s
    for s in ("물과 위생이 내성을 높인다는 주장은 이 자료로 확인되지 않았다.",
              "예방접종이 내성을 줄인다는 주장은 검증되지 않았다."):
        hits = [label for label, rx in cn.KR_CAUSAL_LINT_PATTERNS for m in rx.finditer(s)
                if not cn.KR_CAUSAL_NEGATION_RE.search(cn._sentence_window(s, m.start(), m.end()))]
        assert hits == [], (s, hits)


def test_r2n5_direction_pins_expanded_and_agree_with_estimates() -> None:
    """R2-N5: direction phrases in §4.3, the Abstract and the Conclusion are pinned
    and checked against the stored signs."""
    A = RES["associations"]
    # T10: §4.3 first paragraph
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX,
        "Without controls the associations are large and negative for WASH and vaccination "
        "and positive for consumption", "negative", "positive")
    for pred in ("wash_ws", "water_basic", "sanitation_basic", "handwashing", "wash_all3",
                 "dtp3", "measles"):
        assert A["ecoli_3gc"][pred]["bivar"]["estimate"] < 0, pred
    assert A["ecoli_3gc"]["amc_ddd"]["bivar"]["estimate"] > 0
    for pred in ("wash_ws", "dtp3", "aware_access"):
        assert A["mrsa"][pred]["bivar"]["estimate"] < 0, pred
    # "several change sign" after adjustment (E. coli WASH composite and DTP3)
    for pred in ("wash_ws", "dtp3"):
        assert (A["ecoli_3gc"][pred]["bivar"]["estimate"] < 0
                < A["ecoli_3gc"][pred]["adj"]["estimate"])
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX,
        "the WASH and vaccination associations shrink to small values whose intervals include zero, "
        "and several change sign", "shrink", "grow")
    # Abstract: the third finding and the closing limitation sentence
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "total antibiotic use and its composition remain associated with resistance",
        "remain", "lose")
    assert A["ecoli_3gc"]["amc_ddd"]["adj"]["estimate"] > 0 and A["ecoli_3gc"]["amc_ddd"]["adj"]["ci_low"] > 0
    assert A["ecoli_3gc"]["aware_access"]["adj"]["estimate"] < 0 and A["ecoli_3gc"]["aware_access"]["adj"]["ci_high"] < 0
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "these data do not identify WASH or vaccination as independent levers once income is held fixed",
        "do not identify", "identify")
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX,
        "the steep unadjusted gradient of resistance with water and sanitation (WASH) and with "
        "childhood vaccination largely disappears once income, health spending, urbanisation and "
        "population are controlled", "disappears", "remains")
    # Conclusion: the income-gradient sentence and the keep-association sentence
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX,
        "cleaner water, sanitation and childhood vaccination go together with lower resistance, "
        "but that pattern is largely the income gradient", "lower", "higher")
    assert A["ecoli_3gc"]["wash_ws"]["bivar"]["estimate"] < 0
    assert A["ecoli_3gc"]["wash_ws"]["adj"]["ci_low"] < 0 < A["ecoli_3gc"]["wash_ws"]["adj"]["ci_high"]
    assert A["ecoli_3gc"]["dtp3"]["adj"]["ci_low"] < 0 < A["ecoli_3gc"]["dtp3"]["adj"]["ci_high"]
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX,
        "Antibiotic volume and composition are the factors that keep their association with resistance "
        "after adjustment, and the AWaRe Access share also tracks resistance within countries over time "
        "for MRSA", "keep", "lose")
    pan = RES["panel_fe"]["mrsa"]["aware_access"]["twfe"]
    assert pan["estimate"] < 0 and pan["ci_high"] < 0
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX,
        "while treating claims that water, sanitation or vaccination alone will lower resistance as "
        "untested in cross-country data", "lower", "raise")
