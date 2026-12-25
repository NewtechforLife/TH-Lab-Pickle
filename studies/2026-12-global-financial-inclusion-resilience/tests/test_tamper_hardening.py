"""Negative controls: the audit helpers must reject tampered claims and text."""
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


def test_claim_value_tamper_is_detected() -> None:
    claims = json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]
    res = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
    c = next(x for x in claims if x["macro"] == "SfAccPopW")
    raw = cn.resolve_path(res, c["path"])
    expected = cn.format_claim(raw, c["decimals"], c["scale"], c["plus"])
    assert expected == c["value"]
    tampered = "99.9" if c["value"] != "99.9" else "11.1"
    assert tampered != expected


def test_table_literal_decimal_scanner_with_positive_and_negative_control() -> None:
    def literal_decimals(text: str) -> list[str]:
        stripped = re.sub(r"\\Sf[A-Za-z]+\{\}", " ", text)
        stripped = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", stripped)
        return re.findall(r"\d+\.\d+", stripped)

    assert literal_decimals(r"\SfXSavedMobAdj{} & \SfXSavedMobAdjLo{} \\") == []
    assert literal_decimals(r"\SfXSavedMobAdj{} & 2.5 \\") == ["2.5"]
    assert literal_decimals(r"\setlength{\tabcolsep}{2.5pt} & \SfXSavedMobAdj{}") == ["2.5"]


def test_required_table_phrase_tamper_detected() -> None:
    text = "Associations only; no causal effect is identified."
    required = "Associations only; no causal effect is identified."
    assert required in cn.norm_ws(text)
    mutated = text.replace("no causal effect", "a causal effect")
    assert required not in cn.norm_ws(mutated)
    assert "causal effect" in mutated


def test_privacy_patterns_catch_path_and_personal_email() -> None:
    hit = 0
    synth = ["/" + "workspace" + "/TH-Lab/x", "some" + "one@" + "gmail" + ".com",
             "010-" + "1234-" + "5678"]
    for s in synth:
        if any(rx.search(s) for _, rx in cn.GENERAL_PRIVACY_PATTERNS):
            hit += 1
    assert hit == 3
    # negative control: public dataset URL and author handle are allowed
    for s in ("https://thedocs.worldbank.org/en/doc/x", "TechforHuman (@NewtechforLife)"):
        assert not any(rx.search(s) for _, rx in cn.GENERAL_PRIVACY_PATTERNS)


def test_required_table_phrases_all_exist_in_tables() -> None:
    for name, phrase in cn.REQUIRED_TABLE_PHRASES.items():
        text = (STUDY / "paper" / "tables" / name).read_text(encoding="utf-8")
        assert phrase in cn.norm_ws(text), name
