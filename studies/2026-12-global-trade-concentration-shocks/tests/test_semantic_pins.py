"""Study 32 semantic pins (P1 derived arithmetic, P2 direction/inequality, P3 doc tokens)."""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import check_numbers as cn  # noqa: E402
import verify_theory as vt  # noqa: E402

CLAIMS = {c["macro"]: c for c in
          json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]}


def _f(x):
    if x is None:
        return None
    s = str(x).strip()
    return None if s == "" else float(s)


def test_p1_derived_macros_recomputed_from_processed_rows() -> None:
    with (STUDY / "data" / "processed" / "cross_section.csv").open(newline="", encoding="utf-8") as f:
        xs = list(csv.DictReader(f))
    inf = np.array([_f(r["inflation"]) for r in xs if _f(r["inflation"]) is not None])
    food = np.array([_f(r["food_imports"]) for r in xs if _f(r["food_imports"]) is not None])
    trade = np.array([_f(r["trade_openness"]) for r in xs if _f(r["trade_openness"]) is not None])
    hhi_n = sum(1 for r in xs if _f(r["export_hhi"]) is not None)
    low = [r for r in xs if r["income_group"] == "Low income"]
    low_hhi = sum(1 for r in low if _f(r["export_hhi"]) is not None)
    emitted = {k: CLAIMS[k]["value"] for k in
               ("SfWInfMed", "SfWFoodMed", "SfWTradeMed", "SfBsHhiShare", "SfHhiCovLowShare")}
    independent = {
        "SfWInfMed": float(np.median(inf)),
        "SfWFoodMed": float(np.median(food)),
        "SfWTradeMed": float(np.median(trade)),
        "SfBsHhiShare": 100.0 * hhi_n / 217.0,
        "SfHhiCovLowShare": 100.0 * low_hhi / len(low),
    }
    # compare at the 1-decimal formatting actually printed in the documents
    rounded = {k: (f"{v:.1f}" if k != "SfBsHhiShare" else f"{v:.1f}") for k, v in independent.items()}
    assert emitted == rounded
    mutated = dict(emitted)
    mutated["SfWFoodMed"] = f"{float(np.median(food)) + 1.0:.1f}"
    assert cn.check_derived_macros(mutated, independent, tol=0.05) != []
    # negative control: HHI coverage share is not the count
    assert CLAIMS["SfBsHhiShare"]["value"] != "166"


def test_p2_direction_claims_match_stored_signs() -> None:
    def val(name: str) -> float:
        return float(CLAIMS[name]["value"].replace("+", ""))

    assert val("SfXTwentyTwoInfFoodMain") < 0.0
    assert val("SfDecIncInfGap") < 0.0
    assert val("SfDecVulnInfGap") > 0.0
    assert val("SfDecVulnInfExpl") < val("SfDecVulnInfGap")
    assert val("SfNlEInfFoodChange") < 0.0
    assert val("SfNlNInfFuelChange") > 0.0
    assert val("SfNlTGrowTradeChange") > 0.0
    assert val("SfFfNineInfDiff") < 0.0
    assert val("SfPFInfTradeMain") > 0.0 and val("SfPFGrowTradeMain") > 0.0
    # negative control: reversing the 2009 food-minus-fuel sign would violate the pin
    assert -val("SfFfNineInfDiff") > 0.0


def test_p2_prose_literals_pinned() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    assert vt.pin_literal_with_negative_control(
        main, "Every estimate is observational; no causal effect is identified.",
        "no causal effect", "a causal effect")
    assert vt.pin_literal_with_negative_control(
        main, "Trade exposure is not a single, uniform transmission channel.",
        "not a single", "a single")
    assert vt.pin_literal_with_negative_control(
        main, "These are descriptive decompositions, not causal mediation",
        "not causal", "causal")


_DOC_NAMES = ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md")


def test_p3_required_document_tokens_present_with_negative_control() -> None:
    docs = {name: (STUDY / name).read_text(encoding="utf-8") for name in _DOC_NAMES}
    assert cn.check_required_document_tokens(docs) == []
    mutated = dict(docs)
    mutated["README.md"] = docs["README.md"].replace("80.2", "99.9")
    assert cn.check_required_document_tokens(mutated) != []
    assert cn.check_required_document_tokens(
        {"manuscript_kr.md": "감소율 17.25%"}, {"manuscript_kr.md": ["7.25%"]}) != []
    assert cn.check_required_document_tokens(
        {"manuscript_kr.md": "감소율 7.25%"}, {"manuscript_kr.md": ["7.25%"]}) == []


def test_p3_doc_pins_catch_single_occurrence_edit_and_unpinned_mention() -> None:
    docs = {name: (STUDY / name).read_text(encoding="utf-8") for name in _DOC_NAMES}
    findings, info = cn.doc_pin_findings(docs)
    assert findings == []
    # negative control 1: edit the pinned README phrase
    one = dict(docs)
    one["README.md"] = docs["README.md"].replace("Trade openness current 80.2%",
                                                 "Trade openness current 81.2%")
    f1, _ = cn.doc_pin_findings(one)
    assert any("80.2" in x or "pinned claim phrase missing" in x for x in f1)
    # negative control 2: add an extra occurrence of a required token outside any pin
    two = dict(docs)
    two["README.md"] = docs["README.md"] + "\n\nExtra note: about 80.2 percent.\n"
    f2, _ = cn.doc_pin_findings(two)
    assert any("outside pinned claim contexts" in x for x in f2)
    # negative control 3: edit a pinned phrase in the Korean summary
    three = dict(docs)
    three["manuscript_kr.md"] = docs["manuscript_kr.md"].replace(
        "저소득국은 24.0%", "저소득국은 34.0%")
    f3, _ = cn.doc_pin_findings(three)
    assert any("24.0" in x or "pinned claim phrase missing" in x for x in f3)


# --------------------------------------------------------------------------- m4 gate hardening
def _all_docs() -> dict[str, str]:
    return {name: (STUDY / name).read_text(encoding="utf-8") for name in _DOC_NAMES}


def _index_text() -> str:
    entry = cn._s32_index_entry()
    assert entry is not None
    return json.dumps(entry, ensure_ascii=False)


def test_g11_doc_records_bind_results_and_catch_same_pool_edits() -> None:
    res = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
    docs = _all_docs()
    idx = _index_text()
    findings, info = cn.check_doc_records(docs, res, idx)
    assert findings == []
    assert info["n_records"] > 30
    # negative control 1: README non-headline value changed to another pool member (-0.068 -> -0.069)
    one = dict(docs)
    one["README.md"] = docs["README.md"].replace("-0.068,", "-0.069,")
    f1, _ = cn.check_doc_records(one, res, idx)
    assert any("pf_grow_food" in x for x in f1)
    # negative control 2: M1 regression in README (balanced -0.2366 -> -0.181, a value that is in the pool)
    two = dict(docs)
    two["README.md"] = docs["README.md"].replace("(-0.2366, p=0.001)", "(-0.181, p=0.001)")
    assert two["README.md"] != docs["README.md"]
    f2, _ = cn.check_doc_records(two, res, idx)
    assert any("pf_grow_food" in x for x in f2)
    # negative control 3: Korean summary M1 regression
    three = dict(docs)
    three["manuscript_kr.md"] = docs["manuscript_kr.md"].replace("(-0.2366)", "(-0.181)")
    f3, _ = cn.check_doc_records(three, res, idx)
    assert any("kr_panel" in x for x in f3)
    # negative control 4: RESEARCH_INDEX S32 entry reverted to the stale M1 value
    f4, _ = cn.check_doc_records(docs, res, idx.replace("-0.2366", "-0.181").replace("-0.1249", "-0.095"))
    assert any("RESEARCH_INDEX.json" in x for x in f4)
    # negative control 5: m3 regression in README (2.77 pp -> 0.446 p again)
    five = dict(docs)
    five["README.md"] = docs["README.md"].replace("(2.77 pp, p=0.446)", "(0.446, p=0.446)")
    f5, _ = cn.check_doc_records(five, res, idx)
    assert any("dec_vuln" in x for x in f5)


def test_g11_doc_decimal_pool_and_macro_count() -> None:
    res = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
    docs = _all_docs()
    idx = _index_text()
    assert cn.check_doc_decimal_pools(docs, res, idx) == []
    bad = dict(docs)
    bad["README.md"] = docs["README.md"] + "\n\nExtra note: 12345.678 percent.\n"
    assert cn.check_doc_decimal_pools(bad, res, idx) != []
    assert cn.check_doc_decimal_pools(docs, res, idx.replace("0.446", "12345.678")) != []
    n = len(CLAIMS)
    assert cn.check_macro_count_claims(docs, idx, n) == []
    # m1 regression: 1,300 instead of 1,278 in the Korean summary and in the index entry
    bad_kr = dict(docs)
    bad_kr["manuscript_kr.md"] = docs["manuscript_kr.md"].replace("1,278 매크로", "1,300 매크로")
    assert bad_kr["manuscript_kr.md"] != docs["manuscript_kr.md"]
    assert cn.check_macro_count_claims(bad_kr, idx, n) != []
    assert cn.check_macro_count_claims(docs, idx.replace("1,278 bound macros", "1,300 bound macros"), n) != []


def test_g11_direction_words_bound_to_stored_signs() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    kr = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
    findings, info = cn.check_direction_words(main, kr, CLAIMS)
    assert findings == []
    assert info["en_clauses"] > 10 and info["kr_clauses"] > 4
    # negative control 1 (C13b): flip the 2008 primary-export direction in the abstract
    flip = main.replace(
        "are positively associated with inflation, and food import dependence is",
        "are negatively associated with inflation, and food import dependence is")
    assert flip != main
    f1, _ = cn.check_direction_words(flip, kr, CLAIMS)
    assert any("SfXEightInfPrimMain" in x for x in f1)
    # negative control 2: flip a Korean direction word against +0.237
    kr_flip = kr.replace("1차산품 수출 비중이 양의 연관(+0.237)", "1차산품 수출 비중이 음의 연관(+0.237)")
    assert kr_flip != kr
    f2, _ = cn.check_direction_words(main, kr_flip, CLAIMS)
    assert any("+0.237" in x for x in f2)


def test_g3_bound_p_macro_never_printed_after_equals() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    tables = {p.name: p.read_text(encoding="utf-8")
              for p in sorted((STUDY / "paper" / "tables").glob("*.tex"))}
    assert cn.check_bound_p_formatting(main, tables, CLAIMS) == []
    bad = main.replace("$p\\SfPFGrowTradeMainP$", "$p=\\SfPFGrowTradeMainP$")
    assert bad != main
    assert cn.check_bound_p_formatting(bad, tables, CLAIMS) != []


def test_g7_core_complete_flag_rederived_from_raw() -> None:
    real = cn._real_iso()
    wdi = cn._raw_wdi()
    hhi = cn._raw_hhi(real)
    rows = cn._read_processed("economy_coverage.csv")
    assert cn.core_complete_flag_findings(rows, wdi, hhi) == []
    assert sum(1 for r in rows if r["has_core_complete_2022"] == "True") == 123
    # negative control (B5b): swap the flag between one complete and one incomplete economy
    rows2 = [dict(r) for r in rows]
    comp = [r for r in rows2 if r["has_core_complete_2022"] == "True"]
    inc = [r for r in rows2 if r["has_core_complete_2022"] == "False"]
    comp[0]["has_core_complete_2022"], inc[0]["has_core_complete_2022"] = "False", "True"
    assert len(cn.core_complete_flag_findings(rows2, wdi, hhi)) == 2


def test_g4_table_row_macro_family_catches_row_swap() -> None:
    tables = {p.name: p.read_text(encoding="utf-8")
              for p in sorted((STUDY / "paper" / "tables").glob("*.tex"))}
    assert cn.check_table_row_families(tables) == []
    # negative control 1 (C6b/C6c): food main estimate replaced by the fuel main estimate in its row
    line = [ln for ln in tables["tab_cs_main.tex"].splitlines() if "Inflation & Food imports" in ln][0]
    swapped = line.replace("\\SfXTwentyTwoInfFoodMain{}", "\\SfXTwentyTwoInfFuelMain{}")
    assert swapped != line
    t1 = dict(tables)
    t1["tab_cs_main.tex"] = tables["tab_cs_main.tex"].replace(line, swapped)
    f1 = cn.check_table_row_families(t1)
    assert any("tab_cs_main.tex" in x and "XTwentyTwoInfFuelMain" in x for x in f1)
    # negative control 2: panel row swap
    line2 = [ln for ln in tables["tab_panel_fe.tex"].splitlines() if "GDP growth & Food imports" in ln][0]
    sw2 = line2.replace("\\SfPFGrowFoodMain{}", "\\SfPFGrowFuelMain{}")
    assert sw2 != line2
    t2 = dict(tables)
    t2["tab_panel_fe.tex"] = tables["tab_panel_fe.tex"].replace(line2, sw2)
    assert cn.check_table_row_families(t2) != []
    # negative control 3: nonlinear row swap
    line3 = [ln for ln in tables["tab_nonlinear.tex"].splitlines() if ln.startswith("2009 & Infl vs fuel imp.")][0]
    sw3 = line3.replace("\\SfNlNInfFuelKnot{}", "\\SfNlEInfFoodKnot{}")
    assert sw3 != line3
    t3 = dict(tables)
    t3["tab_nonlinear.tex"] = tables["tab_nonlinear.tex"].replace(line3, sw3)
    assert cn.check_table_row_families(t3) != []
