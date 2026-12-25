"""Table-file, macro-binding and direction-phrase pins for Study 32."""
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
    assert info["n_macros"] > 1000


def test_tables_clean_and_no_digit_macro_suffix() -> None:
    findings, info = cn.check_tables()
    assert findings == []
    assert info["n_tables"] == 14
    for p in sorted((STUDY / "paper" / "tables").glob("*.tex")):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"\\Sf[A-Za-z]+[0-9]", text), p.name


def test_cross_section_row_pin() -> None:
    text = (STUDY / "paper" / "tables" / "tab_cs_main.tex").read_text(encoding="utf-8")
    row = next(ln for ln in text.splitlines() if ln.startswith("Inflation & Food imports &"))
    for name in ("\\SfXTwentyTwoInfFoodMainN{}", "\\SfXTwentyTwoInfFoodMain{}",
                 "\\SfXTwentyTwoInfFoodMainLo{}", "\\SfXTwentyTwoInfFoodMainHi{}",
                 "\\SfXTwentyTwoInfFoodMainP{}", "\\SfXTwentyTwoInfFoodMainVif{}",
                 "\\SfXTwentyTwoInfFoodMainPerTen{}", "\\SfXTwentyTwoInfFoodFis{}",
                 "\\SfXTwentyTwoInfFoodFisP{}", "\\SfXTwentyTwoInfFoodFisN{}"):
        assert name in row, name
    # mutation pin: the row must not carry another predictor's coefficient
    assert "\\SfXTwentyTwoInfFuelMain{}" not in row
    assert "\\SfXTwentyTwoGrowFoodMain{}" not in row


def test_panel_and_nonlinear_row_pins() -> None:
    panel = (STUDY / "paper" / "tables" / "tab_panel_fe.tex").read_text(encoding="utf-8")
    row = next(ln for ln in panel.splitlines() if ln.startswith("Inflation & Trade openness &"))
    for name in ("\\SfPFInfTradeN{}", "\\SfPFInfTradeG{}", "\\SfPFInfTradeMain{}",
                 "\\SfPFInfTradeMainLo{}", "\\SfPFInfTradeMainHi{}", "\\SfPFInfTradePerSd{}",
                 "\\SfPFInfTradeMainP{}", "\\SfPFInfTradeXc{}", "\\SfPFInfTradeXcP{}"):
        assert name in row, name
    assert "\\SfPFGrowTradeMain{}" not in row
    nl = (STUDY / "paper" / "tables" / "tab_nonlinear.tex").read_text(encoding="utf-8")
    nrow = next(ln for ln in nl.splitlines() if ln.startswith("2008 & Infl vs food imp. &"))
    for name in ("\\SfNlEInfFoodN{}", "\\SfNlEInfFoodQuadBTwo{}", "\\SfNlEInfFoodQuadP{}",
                 "\\SfNlEInfFoodTurn{}", "\\SfNlEInfFoodKnot{}", "\\SfNlEInfFoodBelow{}",
                 "\\SfNlEInfFoodAbove{}", "\\SfNlEInfFoodChangeP{}"):
        assert name in nrow, name
    assert "\\SfNlNInfFuelChangeP{}" not in nrow


def test_food_vs_fuel_and_decomposition_row_pins() -> None:
    ff = (STUDY / "paper" / "tables" / "tab_food_vs_fuel.tex").read_text(encoding="utf-8")
    row = next(ln for ln in ff.splitlines() if ln.startswith("2009 & Inflation &"))
    for name in ("\\SfFfNineInfN{}", "\\SfFfNineInfFood{}", "\\SfFfNineInfFuel{}",
                 "\\SfFfNineInfDiff{}", "\\SfFfNineInfDiffLo{}", "\\SfFfNineInfDiffHi{}",
                 "\\SfFfNineInfDiffP{}"):
        assert name in row, name
    dec = (STUDY / "paper" / "tables" / "tab_decomp_income.tex").read_text(encoding="utf-8")
    assert "\\SfDecIncInfCurAccContrib{}" in dec
    assert "\\SfDecIncInfExpl{}" in dec and "\\SfDecIncInfUnexpl{}" in dec
    assert "\\SfDecVulnInfExpl{}" not in dec


def test_required_prose_and_table_phrases_present() -> None:
    main = " ".join((STUDY / "paper" / "main.tex").read_text(encoding="utf-8").split()).lower()
    for phrase in cn.REQUIRED_PROSE_PHRASES:
        assert phrase.lower() in main, phrase
    for name, phrase in cn.REQUIRED_TABLE_PHRASES.items():
        text = " ".join((STUDY / "paper" / "tables" / name).read_text(encoding="utf-8").split())
        assert phrase in text, (name, phrase)
    # negative control: a reversed caveat word must not be present
    assert "causal effect is identified" in main
    assert "no causal effect is identified" in main
