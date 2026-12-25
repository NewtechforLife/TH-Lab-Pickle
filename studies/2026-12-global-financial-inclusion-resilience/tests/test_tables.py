"""Table-file, macro-binding and direction-phrase pins for Study 31."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import check_numbers as cn  # noqa: E402


def test_macro_binding_clean() -> None:
    findings, info = cn.check_macro_binding()
    assert findings == []
    assert info["n_macros"] == info["n_claims"] == info["n_used"]
    assert info["n_macros"] > 500


def test_tables_clean_and_no_digit_macro_suffix() -> None:
    findings, info = cn.check_tables()
    assert findings == []
    assert info["n_tables"] == 14
    for p in sorted((STUDY / "paper" / "tables").glob("*.tex")):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"\\Sf[A-Za-z]+[0-9]", text), p.name


def test_cross_section_row_pin() -> None:
    text = (STUDY / "paper" / "tables" / "tab_cs_main.tex").read_text(encoding="utf-8")
    row = next(ln for ln in text.splitlines() if ln.startswith("Saved any & Mobile money &"))
    for name in ("\\SfXSavedMobAdjN{}", "\\SfXSavedMobAdj{}", "\\SfXSavedMobAdjLo{}",
                 "\\SfXSavedMobAdjHi{}", "\\SfXSavedMobAdjP{}", "\\SfXSavedMobAdjPerTen{}"):
        assert name in row, name
    # mutation pin: the row must not carry the digital-account coefficient
    assert "\\SfXSavedDigAdj{}" not in row


def test_panel_and_nonlinear_row_pins() -> None:
    panel = (STUDY / "paper" / "tables" / "tab_panel_fe.tex").read_text(encoding="utf-8")
    row = next(ln for ln in panel.splitlines() if ln.startswith("Saved any & Digital payment &"))
    assert "\\SfPSavedDigPayMain{}" in row
    assert "\\SfPSavedDigPayMainLo{}" in row and "\\SfPSavedDigPayMainHi{}" in row
    nl = (STUDY / "paper" / "tables" / "tab_nonlinear.tex").read_text(encoding="utf-8")
    row = next(ln for ln in nl.splitlines() if ln.startswith("Formal borrow & Digital account &"))
    assert "\\SfNlFbDigQuadBTwo{}" in row
    assert "\\SfNlFbDigAbove{}" in row and "\\SfNlFbDigChangeP{}" in row
    assert "\\SfNlFbDigQuadBTwoLo{}" not in row  # row layout pin: CI not in this column


def test_direction_phrases_pinned_with_negative_controls() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    low = cn.norm_ws(main).lower()
    for phrase in cn.REQUIRED_PROSE_PHRASES:
        assert cn.norm_ws(phrase).lower() in low, phrase
    # negative controls: flipped direction wording must not be present
    assert "mobile money has a weaker conditional association with saving any money than a bank account" not in low
    assert "the curve is flat at high digital-account coverage" not in low
    assert "the residual gender gap is zero" not in low


def test_claim_mutation_and_macro_swap_detected() -> None:
    claims = json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]
    by = {c["macro"]: c for c in claims}
    c = by["SfXSavedMobAdj"]
    res = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
    raw = cn.resolve_path(res, c["path"])
    expected = cn.format_claim(raw, c["decimals"], c["scale"], c["plus"])
    assert expected == c["value"]
    # mutation: a wrong claimed value is detected
    assert cn.format_claim(raw, c["decimals"], c["scale"], c["plus"]) != "9.999"
    # family routing: Saved+Mob must point at the saved_any x mobile_money model, not digital
    idx = int(re.search(r"cross_section\.models\.(\d+)\.", c["path"]).group(1))
    model = res["cross_section"]["models"][idx]
    assert (model["outcome"], model["predictor"]) == ("saved_any", "mobile_money")
    # negative control: swapping the token would route to a different model
    dig = by["SfXSavedDigAdj"]
    idx2 = int(re.search(r"cross_section\.models\.(\d+)\.", dig["path"]).group(1))
    m2 = res["cross_section"]["models"][idx2]
    assert idx2 != idx and m2["predictor"] == "digital_account"


def test_computed_superlative_macro_order_pinned() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    low = cn.norm_ws(main).lower()
    assert "the largest income-group share of unbanked adults is in \\sfrankunbankedincname{}" in low
    assert "the widest account gaps are by \\sfrankgapacconename{}" in low
    # mutation pin: the old hand-written (and wrong-rank) wording is gone
    assert "education and income are the widest account gaps" not in low
    assert "the strongest convexity is for formal borrowing" not in low
