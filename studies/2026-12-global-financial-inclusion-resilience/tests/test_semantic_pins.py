"""Study 31 semantic pins (P1 derived arithmetic, P2 direction/inequality, P3 doc tokens)."""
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

RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
CLAIMS = {c["macro"]: c for c in
          json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]}


def _f(x):
    if x is None:
        return None
    s = str(x).strip()
    return None if s == "" else float(s)


def test_p1_derived_only_macros_recomputed_from_processed_rows() -> None:
    with (STUDY / "data" / "processed" / "cross_section.csv").open(newline="", encoding="utf-8") as f:
        cs = list(csv.DictReader(f))
    acc = np.array([_f(r["account"]) for r in cs])
    pop = np.array([_f(r["pop_adult"]) for r in cs])
    pw = float((acc * pop).sum() / pop.sum())
    share = 100.0 - pw
    assert CLAIMS["SfAccPopW"]["value"] == f"{pw:.1f}"
    assert CLAIMS["SfUnbankedShare"]["value"] == f"{share:.1f}"
    # mobile-only proxy population weighted from the same cross-section
    mo = np.array([_f(r["account"]) - _f(r["bank_account"]) for r in cs])
    assert abs(float((mo * pop).sum() / pop.sum()) - RES["coverage"]["mobile_only_proxy"]["pop_weighted"]) < 1e-6
    assert CLAIMS["SfMoPopW"]["value"] == f"{float((mo * pop).sum() / pop.sum()):.1f}"
    # mutation pin: the share is not the mean
    assert CLAIMS["SfUnbankedShare"]["value"] != f"{acc.mean():.1f}"


def test_p2_direction_claims_match_stored_signs() -> None:
    def val(name: str) -> float:
        return float(CLAIMS[name]["value"].replace("<", "").replace("+", ""))

    assert val("SfXSavedMobAdj") > 0.5
    assert val("SfXSavedMobAdj") > val("SfXSavedBankAdj")
    assert val("SfMbSavedDiff") > 0.0
    assert val("SfMbSavedDiff") > val("SfMbFormalBorrowDiff")
    assert val("SfNlFbDigChange") > 0.0
    assert val("SfNlFbDigAbove") > val("SfNlFbDigBelow")
    assert val("SfDecHLShare") > 99.0
    # negative control: reversed difference would violate the stored sign
    assert -val("SfMbSavedDiff") < 0.0
    assert not (val("SfNlFbDigChange") < 0.0)


def test_p2_prose_literals_pinned() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    assert vt.pin_literal_with_negative_control(
        main,
        "The curve is flat at low digital-account coverage and steepens above roughly half",
        "steepens", "flattens")
    assert vt.pin_literal_with_negative_control(
        main, "Every estimate is observational; no causal effect is identified.",
        "no causal effect", "a causal effect")
    assert vt.pin_literal_with_negative_control(
        main, "mobile money has a stronger conditional association with saving any money than a bank account",
        "stronger", "weaker")


def _doc_tokens_ok(docs: dict[str, str], required: dict[str, list[str]]) -> list[str]:
    bad = []
    for name, toks in required.items():
        text = docs.get(name, "")
        for t in toks:
            # boundary-safe: 7.25 must not match 17.25
            pat = r"(?<![\d.])" + re.escape(t) + r"(?![\d.])"
            if re.search(pat, text) is None:
                bad.append(f"{name}:{t}")
    return bad


_DOC_NAMES = ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md")


def test_p3_required_document_tokens_present_with_negative_control() -> None:
    docs = {name: (STUDY / name).read_text(encoding="utf-8") for name in _DOC_NAMES}
    assert _doc_tokens_ok(docs, cn.REQUIRED_DOC_TOKENS) == []
    mutated = dict(docs)
    mutated["README.md"] = docs["README.md"].replace("78.0", "99.9")
    assert _doc_tokens_ok(mutated, cn.REQUIRED_DOC_TOKENS) != []
    assert _doc_tokens_ok({"manuscript_kr.md": "감소율 17.25%"}, {"manuscript_kr.md": ["7.25%"]}) != []
    assert _doc_tokens_ok({"manuscript_kr.md": "감소율 7.25%"}, {"manuscript_kr.md": ["7.25%"]}) == []


def test_p3_doc_pins_catch_single_occurrence_edit_and_unpinned_mention() -> None:
    """m9 hardening: every required token occurrence must sit inside a pinned claim context."""
    docs = {name: (STUDY / name).read_text(encoding="utf-8") for name in _DOC_NAMES}
    findings, info = cn.doc_pin_findings(docs)
    assert findings == []
    assert info["README.md:1269.0"] == {"occurrences": 2, "uncovered": 0}
    # negative control 1: edit ONE of the two README 1269.0 occurrences (the report's observed gap)
    one = dict(docs)
    one["README.md"] = docs["README.md"].replace(
        "Account 78.0% pop-weighted, 1269.0m unbanked", "Account 78.0% pop-weighted, 1296.0m unbanked")
    f1, _ = cn.doc_pin_findings(one)
    assert any("1269.0m unbanked" in x for x in f1)
    # negative control 2: a pinned non-token number (42 of 48 -> 24 of 48)
    two = dict(docs)
    two["README.md"] = docs["README.md"].replace("**42 of 48** high-income", "**24 of 48** high-income")
    f2, _ = cn.doc_pin_findings(two)
    assert any("42 of 48" in x for x in f2)
    # negative control 3: an extra occurrence of a required token outside any pinned context
    three = dict(docs)
    three["README.md"] = docs["README.md"] + "\n\nExtra note: about 1269.0 adults.\n"
    f3, _ = cn.doc_pin_findings(three)
    assert any("outside pinned claim contexts" in x for x in f3)
