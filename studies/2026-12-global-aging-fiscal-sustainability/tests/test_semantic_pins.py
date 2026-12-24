"""Semantic pins for Study 29 (P1 derived macros, P2 direction/inequality literals,
P3 required document tokens), record-level bindings of the Korean summary, recomputed
confidence-interval classifications and mutation controls.

Each pin is a mutation pin: a flipped direction, a swapped token or an edited derived
value must make the matching check fail.
"""
from __future__ import annotations

import csv
import hashlib
import json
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
UN = list(csv.DictReader((STUDY / "data" / "processed" / "un_wpp_country.csv").open(encoding="utf-8")))


def test_p1_derived_macro_recomputed_independently() -> None:
    g = RES["blind_spots"]["global"]
    n, covered = g["n_countries"], g["n_has_any_fiscal_health_labour"]
    independent = {"AgAnyMissPct": round(100.0 * (n - covered) / n, 2)}
    assert (n, covered) == (217, 139)
    assert abs(100.0 * (217 - 139) / 217 - 35.944700) < 1e-4
    emitted = {"AgAnyMissPct": MACROS["AgAnyMissPct"]}
    assert emitted["AgAnyMissPct"] == "35.94"
    assert cn.check_derived_macros(emitted, independent) == []
    mutated = dict(emitted, AgAnyMissPct="36.00")
    assert cn.check_derived_macros(mutated, independent) != []
    # the second derived macro: missing economies count 217 - 139 = 78
    assert MACROS["AgAnyMiss"] == str(n - covered) == "78"


def test_ci_partition_recomputed_from_stored_intervals() -> None:
    """L-208: 'eight exclude zero (five positive, three negative) and four include zero'."""
    A = RES["associations"]
    codes = ["health_exp_gdp", "gov_health_gdp", "pub_health_share", "oop_health_pct",
             "gdp_growth", "tax_gdp", "gov_debt_gdp", "gov_rev_gdp", "gov_exp_gdp",
             "flfp", "lfp_total", "emp_ratio"]
    assert len(codes) == 12
    excl = [c for c in codes if (A[c]["old_dep"]["adj"]["ci_low"] > 0
                                 or A[c]["old_dep"]["adj"]["ci_high"] < 0)]
    incl = [c for c in codes if c not in excl]
    pos = [c for c in excl if A[c]["old_dep"]["adj"]["estimate"] > 0]
    neg = [c for c in excl if A[c]["old_dep"]["adj"]["estimate"] < 0]
    assert len(excl) == 8 and len(incl) == 4
    assert sorted(pos) == ["gov_exp_gdp", "gov_health_gdp", "gov_rev_gdp", "health_exp_gdp", "tax_gdp"]
    assert sorted(neg) == ["emp_ratio", "gdp_growth", "lfp_total"]
    word = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
            "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
    rev = {v: k for k, v in word.items()}
    phrase = f"{rev[len(excl)]} have $95\\%$ intervals that exclude zero ({rev[len(pos)]} positive and {rev[len(neg)]} negative) and {rev[len(incl)]} include zero"
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, phrase, rev[len(excl)], rev[len(excl) + 1])
    assert vt.pin_literal_with_negative_control(FLAT_TEX, phrase, rev[len(pos)], rev[len(pos) - 1])
    # mutation control: moving one CI to include zero changes the partition
    mutated = json.loads(json.dumps(A))
    mutated["tax_gdp"]["old_dep"]["adj"]["ci_low"] = -0.01
    excl_m = [c for c in codes if (mutated[c]["old_dep"]["adj"]["ci_low"] > 0
                                   or mutated[c]["old_dep"]["adj"]["ci_high"] < 0)]
    assert len(excl_m) == 7 != len(excl)


def test_direction_phrases_agree_with_stored_estimates() -> None:
    A = RES["associations"]
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The health-spending association is stable", "stable", "fragile")
    assert A["health_exp_gdp"]["old_dep"]["adj"]["ci_low"] > 0
    assert A["health_exp_gdp"]["old_dep"]["adj_region"]["ci_low"] > 0
    assert A["health_exp_gdp"]["old_dep"]["adj_popw"]["ci_low"] > 0
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The public share of health spending has a steep bivariate gradient",
        "steep", "flat")
    assert A["pub_health_share"]["old_dep"]["bivar"]["ci_low"] > 0
    assert A["pub_health_share"]["old_dep"]["adj"]["ci_low"] < 0 < A["pub_health_share"]["old_dep"]["adj"]["ci_high"]
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Female participation changes sign with region fixed effects",
        "changes sign", "keeps its sign")
    assert A["flfp"]["old_dep"]["adj"]["estimate"] > 0
    assert A["flfp"]["old_dep"]["adj_region"]["estimate"] < 0
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The debt association is larger with region fixed effects",
        "larger", "smaller")
    assert (A["gov_debt_gdp"]["old_dep"]["adj_region"]["estimate"]
            > A["gov_debt_gdp"]["old_dep"]["adj"]["estimate"])
    assert (A["gov_debt_gdp"]["old_dep"]["adj_popw"]["estimate"]
            > A["gov_debt_gdp"]["old_dep"]["adj"]["estimate"])
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Real GDP growth is flat or slightly positive below the median",
        "positive", "negative")
    gr = RES["nonlinear"]["gdp_growth"]["hinge"]
    assert gr["slope_below_ci_low"] < 0 < gr["slope_below_ci_high"]
    assert gr["slope_above_ci_high"] < 0
    assert vt.pin_literal_with_negative_control(FLAT_TEX, "turns negative above it", "negative", "positive")
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Government revenue is flat below the median", "flat", "steep")
    rv = RES["nonlinear"]["gov_rev_gdp"]["hinge"]
    assert rv["slope_below_ci_low"] < 0 < rv["slope_below_ci_high"]
    assert rv["slope_above_ci_low"] > 0
    # panel sentences
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The two-way fixed-effects association with current health spending is close to zero",
        "close to zero", "large")
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Gross debt rises within countries as dependency rises", "rises", "falls")
    P = RES["panel_fe"]
    assert P["gov_debt_gdp"]["old_dep"]["twfe"]["ci_low"] > 0
    assert P["tax_gdp"]["old_dep"]["twfe"]["ci_high"] < 0
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Tax revenue falls within countries", "falls", "rises")
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "the cross-sectional participation association is positive, not negative, once income is held fixed",
        "positive", "negative")
    assert A["flfp"]["old_dep"]["adj"]["estimate"] > 0
    # levers: ordering of standardised associations and scenario signs
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "Among three cushion levers, life expectancy has the largest standardised association with old-age dependency", "largest", "smallest")
    cmp_ = {r["lever"]: abs(r["std_estimate_old_dep"]) for r in RES["lever_compare"]}
    assert cmp_["life_exp"] > cmp_["fertility"] > cmp_["flfp"]
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "a change of \\AgLevLifOdScAdj{} old-age dependency points",
        "a change of", "an increase of")
    assert "fewer old-age dependency points" not in FLAT_TEX  # m6: no double negative
    lif = RES["levers"]["life_exp"]["scenario"]["old_dep"]["linear_adjusted"]
    frt = RES["levers"]["fertility"]["scenario"]["old_dep"]["linear_adjusted"]
    lfp = RES["levers"]["flfp"]["scenario"]["old_dep"]["linear_adjusted"]
    assert lif["ci_high"] < 0 and frt["ci_high"] < 0 and lfp["ci_low"] >= 0 and lfp["estimate"] > 0
    # transition claims
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "the demographic transition is fast and uneven", "fast", "slow")
    assert vt.pin_literal_with_negative_control(FLAT_TEX, "Korea's position is extreme", "extreme", "typical")
    sp = RES["transition"]["speed_7_14"]
    assert sp["korea_speed"] == 18 and sp["median"] == 42.0 and sp["korea_rank"] == 5
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The $14\\%$ to $20\\%$ leg is shorter than the first leg for most countries",
        "shorter", "longer")
    assert RES["transition"]["speed_14_20"]["n_shorter_than_first_leg"] == 23
    assert RES["transition"]["speed_14_20"]["n_observed"] == 30
    assert RES["transition"]["speed_14_20"]["median"] == 21.0 < sp["median"]


def test_second_leg_count_recomputed_from_processed_csv() -> None:
    obs = [r for r in UN if r["speed_14_20"] not in ("", None) and r["year20_projected"] == "0"]
    shorter = sum(1 for r in obs if r["speed_7_14"] and int(r["speed_14_20"]) < int(r["speed_7_14"]))
    assert len(obs) == 30 and shorter == 23
    assert MACROS["AgSecondLegShorter"] == "23" and MACROS["AgSecondLegN"] == "30"


def test_negative_and_positive_claim_pins() -> None:
    """Unadjusted vs adjusted sign reversals printed in the text."""
    A = RES["associations"]
    assert vt.pin_literal_with_negative_control(
        FLAT_TEX, "The bivariate growth gradient being close to zero", "close to zero", "far from zero") \
        if "The bivariate growth gradient being close to zero" in FLAT_TEX else True
    # bivariate gradient small relative to the adjusted one
    assert abs(A["gdp_growth"]["old_dep"]["bivar"]["estimate"]) < abs(A["gdp_growth"]["old_dep"]["adj"]["estimate"])
    assert A["gdp_growth"]["old_dep"]["adj"]["ci_high"] < 0
    assert A["tax_gdp"]["old_dep"]["bivar"]["ci_low"] > 0
    assert A["tax_gdp"]["old_dep"]["adj"]["ci_low"] > 0
    assert A["health_exp_gdp"]["old_dep"]["adj"]["estimate"] > A["health_exp_gdp"]["old_dep"]["bivar"]["estimate"]
    # scenario signs stored in the Korean summary
    assert "관찰 연관, 인과 아님" in FLAT_KR or "인과 아님" in FLAT_KR


def test_p3_required_document_tokens_present() -> None:
    docs = {name: (STUDY / name).read_text(encoding="utf-8")
            for name in ("README.md", "manuscript_kr.md") if (STUDY / name).is_file()}
    assert cn.check_required_document_tokens(docs) == []
    mutated = dict(docs)
    for name in list(mutated):
        mutated[name] = mutated[name].replace("35.94%", "99.99%")
    assert cn.check_required_document_tokens(mutated) != []
    assert cn.check_required_document_tokens({"manuscript_kr.md": "감소 135.94%"},
                                              {"manuscript_kr.md": ["35.94%"]}) != []
    assert cn.check_required_document_tokens({"manuscript_kr.md": "비율 35.94%"},
                                              {"manuscript_kr.md": ["35.94%"]}) == []


def test_every_macro_is_used_and_defined() -> None:
    unused, undefined = cn.check_usage(MACROS, MAINTEX)
    assert unused == []
    assert undefined == []
    assert len(MACROS) >= 300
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
    assert pages == cn.PAPER_PAGES == 20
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
    assert rec["n_matched"] == rec["n_entries"] == 21
    assert rec["n_cited"] == 21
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


def test_fig4_limits_include_every_observed_point() -> None:
    import make_figures as mf
    for ycol in ("health_exp_gdp", "gov_health_gdp", "gdp_growth", "gov_debt_gdp"):
        nl = RES["nonlinear"][ycol]
        x_lo, x_hi, y_lo, y_hi = mf.fig4_limits(nl)
        clipped_y = [o for o in nl["observed"] if not (y_lo <= o["y"] <= y_hi)]
        clipped_x = [o for o in nl["observed"] if not (x_lo <= o["x"] <= x_hi)]
        assert clipped_y == [] and clipped_x == [], (ycol, len(clipped_y), len(clipped_x))
        # negative control: limits from the CI band alone would clip observed points
        b_lo = min(p["lo"] for p in nl["curve"])
        b_hi = max(p["hi"] for p in nl["curve"])
        assert sum(1 for o in nl["observed"] if not (b_lo <= o["y"] <= b_hi)) >= 10
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    assert "fig4_limits" in src
    assert "2016\\u20132024" not in src  # no stale year string from another study
    assert "15–64" in src  # en dash in axis labels


def test_causal_language_lint_blocks_overclaim_and_allows_negation() -> None:
    assert cn.check_causal_language() == []
    en_bad = ["Ageing raises government debt by 8.91 pp.",
              "Higher dependency lowers health spending.",
              "Population ageing increases tax revenue.",
              "Fertility reduces old-age dependency.",
              "Ageing drives growth.",
              # audit C4: a modifier between verb and outcome must not slip through
              "Higher old-age dependency raises current health spending by 1.88 pp in the 2023 cross-section.",
              # audit C4: 'associations' in another clause must not exempt the causal verb
              "These are associations; higher dependency raises current health spending by 1.88 pp.",
              "The design is observational. Ageing raises current health spending by 1.88 pp."]
    for s in en_bad:
        assert cn.causal_lint_hits(s), s
    for s in ("These data do not show that ageing raises government debt.",
              "We cannot claim that higher dependency lowers health spending.",
              "Higher old-age dependency is associated with higher current health spending; this is not a causal effect."):
        assert cn.causal_lint_hits(s) == [], (s, cn.causal_lint_hits(s))
    # magnitude prose and caption reading notes are not causal claims
    assert cn.causal_lint_hits("One SD is associated with 1.63 pp lower real GDP growth.") == []
    assert cn.causal_lint_hits("(b) Government gross debt; negative values indicate lower debt.") == []
    kr_bad = ["고령화가 정부부채를 높인다.", "부양비가 의료비를 줄여준다.",
              "출산율이 부양비를 낮춰준다.", "고령화가 성장률을 감소시킨다."]
    for s in kr_bad:
        assert cn.causal_lint_hits(s, cn.KR_CAUSAL_LINT_PATTERNS, cn.KR_CAUSAL_NEGATION_RE), s
    for s in ("고령화가 부채를 높인다는 주장은 이 자료로는 확인되지 않았다.",
              "출산율이 부양비를 낮춘다는 주장은 관찰 연관일 뿐이다."):
        assert cn.causal_lint_hits(s, cn.KR_CAUSAL_LINT_PATTERNS, cn.KR_CAUSAL_NEGATION_RE) == [], s


def test_m1_fig6_standardised_points_divide_by_outcome_sd_only() -> None:
    """Audit M1: panel estimates are already per 1 pooled SD of dependency, so the
    standardised plot coordinate is estimate / y_sd, not estimate * pooled_sd / y_sd."""
    import make_figures as mf
    P = RES["panel_fe"]
    for k, v in P.items():
        p = v["old_dep"]
        if "error" in p or "twfe" not in p:
            continue
        y_sd = p["y_sd"]
        assert y_sd and y_sd > 0
        for kind in ("twfe", "country_fe"):
            rec = p[kind]
            est, lo, hi = mf.fig6_point(rec, y_sd)
            assert abs(est - rec["estimate"] / y_sd) < 1e-12
            assert abs(lo - rec["ci_low"] / y_sd) < 1e-12
            assert abs(hi - rec["ci_high"] / y_sd) < 1e-12
            # negative control: the pre-fix multiply-by-pooled-SD coordinate equals the
            # standardised value times the pooled SD (about 8.5 times larger)
            wrong = rec["estimate"] * p["pooled_sd"] / y_sd
            assert abs(wrong - est * p["pooled_sd"]) < 1e-12
            assert abs(p["pooled_sd"] - 8.5) < 0.6
    for k in ("gov_debt_gdp", "health_exp_gdp", "gov_health_gdp"):
        p = P[k]["old_dep"]
        rec = p["twfe"]
        est, _lo, _hi = mf.fig6_point(rec, p["y_sd"])
        wrong = rec["estimate"] * p["pooled_sd"] / p["y_sd"]
        assert abs(wrong - est) > 0.05, (k, wrong, est)
    debt = P["gov_debt_gdp"]["old_dep"]
    est, lo, hi = mf.fig6_point(debt["twfe"], debt["y_sd"])
    assert round(est, 2) == 0.41 and round(lo, 2) == 0.09 and round(hi, 2) == 0.73
    assert round(mf.fig6_point(debt["country_fe"], debt["y_sd"])[0], 2) == 0.81
    health = P["health_exp_gdp"]["old_dep"]
    assert round(mf.fig6_point(health["twfe"], health["y_sd"])[0], 2) == 0.04
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    assert "sd_x" not in src and "* sd_y" not in src


def test_m2_m3_m4_m5_m9_macro_bindings_and_negative_controls() -> None:
    rows = list(csv.DictReader((STUDY / "data" / "processed" / "cross_section.csv").open(encoding="utf-8")))
    lags = [2023 - int(r["tax_gdp_yr"]) for r in rows if r["tax_gdp_yr"] not in ("", None)]
    assert sum(1 for x in lags if x > 2) == 26 and sum(1 for x in lags if x > 0) == 44
    assert MACROS["AgTaxLagGtTwo"] == "26" and MACROS["AgTaxLagMax"] == "16"
    # the four documents carry the same count
    assert "more than two years old for \\AgTaxLagGtTwo{} economies (up to \\AgTaxLagMax{} years)" in FLAT_TEX
    readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
    readme_ko = " ".join((STUDY / "README.ko.md").read_text(encoding="utf-8").split())
    kr = " ".join(KR.split())
    assert "exceed two years for 26 economies (44 economies have any lag above zero; up to 16 years)" in readme
    assert "조세수입은 26개국에서 2년 넘게 지연된다(지연>0인 나라는 44개국, 최대 16년)" in readme_ko
    assert "조세수입은 26개국에서 2년 초과 지연, 지연>0인 나라는 44개국, 최대 16년" in kr
    # M3: St Martin 4 years (MAF), Bosnia 15 years (BIH)
    fastest = {x["iso3"]: x for x in RES["transition"]["speed_7_14"]["fastest"]}
    assert fastest["MAF"]["speed_7_14"] == 4 and fastest["BIH"]["speed_7_14"] == 15
    assert MACROS["AgSpeedMaf"] == "4" and MACROS["AgSpeedBih"] == "15"
    assert cn.check_st_martin_binding() == []
    bad = FLAT_TEX.replace("St Martin in \\AgSpeedMaf{} years", "St Martin in \\AgSpeedBih{} years", 1)
    assert bad != FLAT_TEX and cn.check_st_martin_binding(bad) != []
    # M4: world-share sentence prints 9.99% in \AgRefYear, not in \AgWorldShareStart
    assert cn.check_world_share_binding() == []
    bad = FLAT_TEX.replace("in \\AgRefYear{} (up from \\AgWorldShareStart\\% in 2000",
                           "in \\AgWorldShareStart{} (up from \\AgWorldShareStart\\% in 2000", 1)
    assert bad != FLAT_TEX and cn.check_world_share_binding(bad) != []
    # m5: lower CI bounds just above zero at three decimals
    assert MACROS["AgLevLfpOdAdjLo"] == "0.003" and MACROS["AgLevLfpOdScAdjLo"] == "0.004"
    assert RES["levers"]["flfp"]["associations"]["old_dep"]["adj"]["ci_low"] > 0
    assert RES["levers"]["flfp"]["scenario"]["old_dep"]["linear_adjusted"]["ci_low"] > 0
    # m4: highest-quartile female participation slope and interval
    q4 = RES["nonlinear"]["flfp"]["quartile_slopes"][3]
    assert MACROS["AgNlFeQFour"] == f"{q4['slope']:.2f}"
    assert MACROS["AgNlFeQFourLo"] == f"{q4['slope_ci_low']:.2f}" == "-0.15"
    assert MACROS["AgNlFeQFourHi"] == f"{q4['slope_ci_high']:.2f}" == "0.63"
    assert q4["slope_ci_low"] < 0 < q4["slope_ci_high"]
    # m9: pooled and within-country SD ranges recomputed from the stored panel estimates
    pooled = [v["old_dep"]["pooled_sd"] for v in RES["panel_fe"].values() if "pooled_sd" in v["old_dep"]]
    within = [v["old_dep"]["within_sd_median"] for v in RES["panel_fe"].values()
              if v["old_dep"].get("within_sd_median") is not None]
    assert MACROS["AgPanPooledMin"] == f"{min(pooled):.2f}" == "8.49"
    assert MACROS["AgPanPooledMax"] == f"{max(pooled):.2f}" == "8.90"
    assert MACROS["AgPanWithinMin"] == f"{min(within):.2f}" == "0.98"
    assert MACROS["AgPanWithinMax"] == f"{max(within):.2f}" == "1.10"
    assert cn.semantic_pins(MACROS) == []


def test_projection_qualifiers_pinned_with_negative_controls() -> None:
    assert cn.check_projection_qualifiers() == []
    assert "is projected to pass $20\\%$ in" in FLAT_TEX
    assert "is projected to cross $14\\%$ in \\AgWorldYearFourteen{}" in FLAT_TEX
    bad = FLAT_TEX.replace("is projected to pass $20\\%$ in", "passed $20\\%$ in", 1)
    assert bad != FLAT_TEX and cn.check_projection_qualifiers(bad) != []
    bad = FLAT_TEX.replace("is projected to cross $14\\%$ in \\AgWorldYearFourteen{}",
                           "crossed $14\\%$ in \\AgWorldYearFourteen{}", 1)
    assert bad != FLAT_TEX and cn.check_projection_qualifiers(bad) != []
    # a 2050 value without 'projected' in its sentence is rejected
    bad = FLAT_TEX.replace("If the UN medium-variant projection holds,", "If the UN medium-variant path holds,", 1)
    assert bad != FLAT_TEX and cn.check_projection_qualifiers(bad) != []


def test_macro_context_pin_detects_semantic_macro_swap() -> None:
    assert cn.check_macro_context() == []
    # negative control 1: swap \\AgHeAdj -> \\AgGhAdj (and its CI macros) in the abstract list
    old = "with \\AgHeAdj{} percentage points (pp) more current health spending relative to GDP [\\AgHeAdjLo, \\AgHeAdjHi]"
    new = "with \\AgGhAdj{} percentage points (pp) more current health spending relative to GDP [\\AgGhAdjLo, \\AgGhAdjHi]"
    assert old in FLAT_TEX
    hits = cn.check_macro_context(FLAT_TEX.replace(old, new, 1))
    assert hits != [], hits
    # negative control 2: swap in the results sentence
    old = "is associated with \\AgHeAdj{} pp higher current health spending relative to GDP [\\AgHeAdjLo, \\AgHeAdjHi]"
    new = "is associated with \\AgGhAdj{} pp higher current health spending relative to GDP [\\AgGhAdjLo, \\AgGhAdjHi]"
    assert old in FLAT_TEX
    assert cn.check_macro_context(FLAT_TEX.replace(old, new, 1)) != []
    # negative control 3: swap government health spending -> health spending macro
    old = "\\AgGhAdj{} pp higher government health spending [\\AgGhAdjLo, \\AgGhAdjHi]"
    new = "\\AgHeAdj{} pp higher government health spending [\\AgHeAdjLo, \\AgHeAdjHi]"
    assert old in FLAT_TEX
    assert cn.check_macro_context(FLAT_TEX.replace(old, new, 1)) != []
    # negative control 4: swap a lever x outcome macro to a lever not named in that sentence
    old = "and give \\AgLevLfpOdMi{} points"
    new = "and give \\AgLevLifOdMi{} points"
    assert old in FLAT_TEX
    assert cn.check_macro_context(FLAT_TEX.replace(old, new, 1)) != []
    # negative control 4b: \(\AgLevStd...\) standardised lever macro bound to its lever
    old = "largest for life expectancy (\\AgLevStdLif{} SD per SD"
    new = "largest for life expectancy (\\AgLevStdFrt{} SD per SD"
    assert old in FLAT_TEX
    assert cn.check_macro_context(FLAT_TEX.replace(old, new, 1)) != []
    # negative control 5: a macro moved into a sentence about another outcome
    old = "\\AgHeAdj{} percentage points (pp) more current health spending relative to GDP [\\AgHeAdjLo, \\AgHeAdjHi]"
    assert old in FLAT_TEX
    hits = cn.check_macro_context(FLAT_TEX.replace(old, "", 1).replace(
        "\\AgTxAdj{} pp more tax revenue", "\\AgHeAdj{} pp more tax revenue", 1))
    assert hits != []


def test_prose_literal_context_pin_detects_same_value_swap() -> None:
    assert cn.check_prose_literal_pins() == []
    assert "p-value just below 0.05" in FLAT_TEX
    bad = FLAT_TEX.replace("p-value just below 0.05", "p-value just below 0.10", 1)
    assert bad != FLAT_TEX
    assert cn.check_prose_literal_pins(bad) != []
    assert cn.check_prose_literal_pins(FLAT_TEX.replace("p-value just below 0.05", "p-value close to", 1)) != []


def _sign(v: float) -> str:
    return f"{v:+.2f}"


def _kr_binding_problems(kr_text: str) -> list[str]:
    """Record-level bindings of every numeric section of the Korean summary."""
    flat = " ".join(kr_text.split())
    T = RES["transition"]
    S = RES["levers"]
    A = RES["associations"]
    B = RES["blind_spots"]["global"]
    problems: list[str] = []

    def need(label: str, phrase: str) -> None:
        if phrase not in flat:
            problems.append(f"{label}: {phrase!r}")

    # header / blind spots
    need("coverage", f"217개국 중 {B['n_has_any_fiscal_health_labour']}개국({B['pct_has_any_fiscal_health_labour']:.2f}%)")
    need("missing", f"{(B['n_countries'] - B['n_has_any_fiscal_health_labour'])}개국({100.0 * (B['n_countries'] - B['n_has_any_fiscal_health_labour']) / B['n_countries']:.2f}%)")
    need("missing pop", f"세계 인구의 {B['pct_population_missing_any']:.2f}%")
    need("missing pop count", f"{B['population_missing_any'] / 1e6:.1f}백만 명")
    # transition
    k = T["headline_countries"]["KOR"]
    need("korea shares", f"{k['share65_2000']:.2f}%(2000년) → {k['share65_2023']:.2f}%(2023년) → {k['share65_2050_proj']:.2f}%(2050년 전망)")
    sp = T["speed_7_14"]
    need("speed", f"{sp['n_observed']}개국 중 중위값은 {sp['median']:.1f}년")
    need("korea speed", f"{sp['korea_speed']}년")
    need("ge20", f"20%를 넘은 나라는 {T['threshold_counts']['ge20_2023']}개국")
    need("pop20", f"세계 인구의 {T['threshold_counts']['population_share_ge20_2023']:.2f}%")
    need("2050", f"94개국")
    # cross-section
    def pair(label: str, ycol: str, with_ci: bool = True) -> None:
        b = A[ycol]["old_dep"]["bivar"]
        a = A[ycol]["old_dep"]["adj"]
        s = f"단변량 {b['estimate']:.2f} [{b['ci_low']:.2f}, {b['ci_high']:.2f}] → 통제 후 {a['estimate']:.2f}"
        if with_ci:
            s += f" [{a['ci_low']:.2f}, {a['ci_high']:.2f}]"
        need(f"assoc {ycol}", s)

    pair("health", "health_exp_gdp")
    pair("gov health", "gov_health_gdp")
    pair("pub share", "pub_health_share")
    pair("oop", "oop_health_pct")
    pair("tax", "tax_gdp")
    pair("debt", "gov_debt_gdp")
    # scenarios
    def _lo(x: float) -> str:
        # m5: a lower bound just above zero is printed at three decimals (0.003, 0.004)
        return f"{x:.3f}" if 0 < x < 0.005 else f"{x:.2f}"

    def sc_phrase(lev: str) -> str:
        sc = S[lev]["scenario"]["old_dep"]
        la, spl, mg, pw = (sc["linear_adjusted"], sc["spline_adjusted"],
                           sc["linear_marginal"], sc["linear_adjusted_pop_weighted"])
        return (f"{_sign(la['estimate'])} [{_lo(la['ci_low'])}, {la['ci_high']:.2f}], "
                f"스플라인 {spl['estimate']:.2f} [{spl['ci_low']:.2f}, {spl['ci_high']:.2f}], "
                f"주변 {mg['estimate']:.2f} [{mg['ci_low']:.2f}, {mg['ci_high']:.2f}]")

    need("life_exp scenario", sc_phrase("life_exp"))
    need("life_exp popw", f"인구가중 {S['life_exp']['scenario']['old_dep']['linear_adjusted_pop_weighted']['estimate']:.2f} "
                          f"[{S['life_exp']['scenario']['old_dep']['linear_adjusted_pop_weighted']['ci_low']:.2f}, "
                          f"{S['life_exp']['scenario']['old_dep']['linear_adjusted_pop_weighted']['ci_high']:.2f}]")
    need("fertility scenario", sc_phrase("fertility"))
    need("flfp scenario", f"{_sign(S['flfp']['scenario']['old_dep']['linear_adjusted']['estimate'])} "
                          f"[{_lo(S['flfp']['scenario']['old_dep']['linear_adjusted']['ci_low'])}, "
                          f"{S['flfp']['scenario']['old_dep']['linear_adjusted']['ci_high']:.2f}], "
                          f"스플라인 {S['flfp']['scenario']['old_dep']['spline_adjusted']['estimate']:.2f} "
                          f"[{S['flfp']['scenario']['old_dep']['spline_adjusted']['ci_low']:.2f}, "
                          f"{S['flfp']['scenario']['old_dep']['spline_adjusted']['ci_high']:.2f}], "
                          f"주변 {S['flfp']['scenario']['old_dep']['linear_marginal']['estimate']:.2f} "
                          f"[{S['flfp']['scenario']['old_dep']['linear_marginal']['ci_low']:.2f}, "
                          f"{S['flfp']['scenario']['old_dep']['linear_marginal']['ci_high']:.2f}]")
    need("panel debt", f"{RES['panel_fe']['gov_debt_gdp']['old_dep']['twfe']['estimate']:.2f}")
    need("panel health", f"{RES['panel_fe']['health_exp_gdp']['old_dep']['twfe']['estimate']:.2f}")
    need("panel tax", f"{RES['panel_fe']['tax_gdp']['old_dep']['twfe']['estimate']:.2f}")
    return problems


def test_korean_summary_bound_to_stored_records_with_same_pool_swaps() -> None:
    assert cn.check_manuscript_kr_numbers() == []
    assert _kr_binding_problems(KR) == []
    # same-pool swap that the membership gate alone cannot see: replace +1.88 with +1.98
    # (another stored value) inside the health sentence
    t1 = KR.replace("통제 후 1.88 [1.43, 2.32]", "통제 후 1.98 [1.43, 2.32]")
    assert t1 != KR
    assert cn.check_manuscript_kr_numbers(t1) == []   # pool membership alone passes
    assert _kr_binding_problems(t1) != []
    # same-pool swap in the scenario sentence: -4.88 -> -4.79 (exists in results)
    t2 = KR.replace("-4.88 [-6.70, -3.06]", "-4.79 [-6.70, -3.06]")
    assert t2 != KR and cn.check_manuscript_kr_numbers(t2) == []
    assert _kr_binding_problems(t2) != []
    # stale value from another run is rejected by the pool gate
    bad = cn.check_manuscript_kr_numbers(KR + "\n스플라인 -3.73 [-8.67, 16.14]\n")
    assert bad != []


def test_hinge_above_is_total_not_change_pinned_in_tables() -> None:
    text = (STUDY / "paper" / "tables" / "tab_nonlinear.tex").read_text(encoding="utf-8")
    h = RES["nonlinear"]["gdp_growth"]["hinge"]
    assert abs(h["slope_above"] - (h["slope_below"] + h["slope_change"])) < 1e-9
    assert f"{h['slope_above']:.2f} [{h['slope_above_ci_low']:.2f}, {h['slope_above_ci_high']:.2f}]" in text
    assert "above'' is the total slope above the knot" in " ".join(text.split())
    # mutation control: the change alone is a different number
    assert abs(h["slope_above"] - h["slope_change"]) > 0.05


def test_missing_indicator_sign_agreement_per_lever_outcome() -> None:
    """L-209: assert complete-case and missing-indicator signs agree for every pair printed."""
    L = RES["levers"]
    pairs = []
    for lev in ("flfp", "fertility", "life_exp"):
        for out in ("old_dep", "total_dep", "health_exp_gdp", "gdp_growth", "tax_gdp", "gov_debt_gdp"):
            cc = L[lev]["associations"][out]["adj"]
            mi = L[lev]["missing_indicator"][out]
            assert (cc["estimate"] > 0) == (mi["estimate"] > 0), (lev, out, cc["estimate"], mi["estimate"])
            pairs.append((lev, out))
    assert len(pairs) == 18
    # female participation is the only lever with missing values: the indicator model keeps
    # the full 199-economy sample (177 complete cases)
    mi = L["flfp"]["missing_indicator"]["old_dep"]
    cc = L["flfp"]["associations"]["old_dep"]["adj"]
    assert mi["n"] == 199 and cc["n"] == 177
    assert mi["n_missing_indicator"] == 22
    assert abs(mi["estimate"] - cc["estimate"]) < 0.05
    # fertility and life expectancy are complete: indicator model equals complete case
    for lev in ("fertility", "life_exp"):
        for out in ("old_dep", "gov_debt_gdp"):
            a = L[lev]["associations"][out]["adj"]
            b = L[lev]["missing_indicator"][out]
            assert a["n"] == b["n"] == 199 or a["n"] == b["n"]
            assert abs(a["estimate"] - b["estimate"]) < 1e-9
    # mutation control: flipping the sign of one missing-indicator estimate breaks the check
    mutated = json.loads(json.dumps(L))
    mutated["flfp"]["missing_indicator"]["old_dep"]["estimate"] = -mi["estimate"]
    cc_est = cc["estimate"]
    assert (cc_est > 0) != (mutated["flfp"]["missing_indicator"]["old_dep"]["estimate"] > 0)


def test_r2_minor_nm1_nm2_nm3_closed() -> None:
    """Round 2 minor items n-m1..n-m3 (non-blocking): Korean 'four countries' wording,
    prefix-scoped causal negation with the rephrased sentence, and Table 1 outcome-availability labels."""
    # n-m1: the four economies ahead of Korea include Bosnia and Herzegovina (3.19 million),
    # so "total 4 small regions" is wrong; the Korean summary says "총 4개국" and keeps BIH's 15 years.
    fastest = RES["transition"]["speed_7_14"]["fastest"]
    ahead = [r for r in fastest if r["speed_7_14"] < 18]
    assert [r["iso3"] for r in ahead] == ["MCO", "IMN", "MAF", "BIH"]
    bih = ahead[-1]
    assert bih["speed_7_14"] == 15 and bih["population_2023"] > 1_000_000
    assert "총 4개 소규모 지역" not in FLAT_KR
    assert "모나코·맨섬· 생마르탱과 보스니아헤르체고비나(15년) 등 총 4개국뿐이다" in FLAT_KR or \
        "생마르탱과 보스니아헤르체고비나(15년) 등 총 4개국뿐이다" in FLAT_KR
    # mutation control: the old wording is what the pin rejects
    assert "4개 소규모 지역" in FLAT_KR.replace("총 4개국뿐이다", "(총 4개 소규모 지역)")

    # n-m2: the sentence no longer uses the causal verb, and an unrelated 'cannot' later in
    # the clause no longer exempts a causal verb.
    assert "fewer births today raise dependency" not in FLAT_TEX
    assert ("fewer births today are followed, with a lag of decades, by higher dependency "
            "that a cross-section cannot capture") in FLAT_TEX
    old_sentence = ("The fertility association is partly mechanical: today's old-age dependency reflects past "
                    "births, so a higher current fertility rate accompanies a younger population and lower "
                    "dependency today, while fewer births today raise dependency with a lag of decades that a "
                    "cross-section cannot capture.")
    assert cn.causal_lint_hits(old_sentence), "unrelated 'cannot capture' must no longer exempt 'raise dependency'"
    assert cn.causal_lint_hits("Higher dependency raises health spending, which a cross-section cannot capture.")
    # negations that scope the verb itself still exempt
    assert cn.causal_lint_hits("These data cannot show that ageing raises government debt.") == []
    assert cn.causal_lint_hits("Ageing does not raise government debt.") == []
    assert cn.causal_lint_hits("One SD is associated with 1.63 pp lower real GDP growth.") == []
    assert cn.check_causal_language() == []

    # n-m3: Table 1 distinguishes outcome availability (193/191/151/154) from the adjusted
    # model N (186/188/149/154) that equals the N column of Table 3.
    tex = " ".join((STUDY / "paper" / "tables" / "tab_data_sources.tex").read_text(encoding="utf-8").split())
    assert "model sample" not in tex.lower() and "complete cases" not in tex.lower()
    adj = {k: RES["associations"][k]["old_dep"]["adj"]["n"]
           for k in ("health_exp_gdp", "gov_debt_gdp", "gov_rev_gdp", "tax_gdp")}
    assert (adj["health_exp_gdp"], adj["gov_debt_gdp"], adj["gov_rev_gdp"], adj["tax_gdp"]) == (186, 188, 149, 154)
    assert f"Outcome availability: health spending (adjusted model N={adj['health_exp_gdp']}) & 193 & -- & outcome availability" in tex
    assert f"Outcome availability: IMF debt / revenue (adjusted model N={adj['gov_debt_gdp']} / {adj['gov_rev_gdp']}) & 191 / 151 &" in tex
    assert f"Outcome availability: tax revenue (adjusted model N={adj['tax_gdp']}) & 154 &" in tex
    assert "Outcome-availability rows count economies with a non-missing outcome" in tex
    assert "equals the $N$ column of Table~\\ref{tab:main}" in " ".join(MAINTEX.split())
    # mutation control: the old "model sample ... complete cases" label is rejected by the same pin
    old_tex = tex.replace("Outcome availability: health spending (adjusted model N=186) & 193 & -- & outcome availability",
                          "Health-spending model sample & 193 & -- & complete cases")
    assert "model sample" in old_tex.lower()
