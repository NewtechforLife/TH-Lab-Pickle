import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import check_numbers as cn

RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
CLAIMS = json.loads((ROOT / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]
CLAIM = {c["macro"]: c for c in CLAIMS}


def test_macro_claims_and_definitions_match():
    macros = cn.parse_macros_tex((ROOT / "paper" / "macros.tex").read_text(encoding="utf-8"))
    assert set(macros) == set(CLAIM)
    findings, info = cn.check_macro_binding(RES)
    assert findings == []
    assert info["n_macros"] == info["n_claims"] == info["n_used"] == len(macros)


def test_table_cells_bound_to_results():
    macros = cn.parse_macros_tex((ROOT / "paper" / "macros.tex").read_text(encoding="utf-8"))
    # availability vs adjusted N
    assert macros["TbAvHealthDebtOut"] == "193"
    assert macros["TbAvHealthDebtBiv"] == "187"
    assert macros["TbAvHealthDebtAdj"] == "172"
    assert macros["TbAvHealthDebtOut"] != macros["TbAvHealthDebtAdj"]
    # coverage lag counts
    assert macros["TbCvIntRevLagGtTwo"] == "27"
    assert macros["TbCvIntRevLagGtZero"] == "46"
    assert macros["TbCvIntRevMax"] == "16"
    assert macros["TbCvEduMax"] == "21"
    assert macros["TbCvDsMax"] == "23"
    # income group coverage
    assert macros["TbIgHighCompPct"] == "3.5"
    assert macros["TbIgLowCompPct"] == "52.0"
    # cross-section and panel
    assert macros["TbXsHealthIntRevStd"] == "-0.430"
    assert macros["TbXsSocIntRevStd"] == "-0.957"
    assert macros["TbFeSocIntRevMain"] == "-0.040"
    # nonlinear knot / slope above
    assert macros["TbNlHealthDebtKnot"] == "35.2"
    assert macros["TbNlHealthDsAbove"] == "0.0445"
    # early warning
    assert macros["TbLgSurgeCoreAuroc"] == "0.551"
    assert macros["TbLgFiscalCoreAuroc"] == "0.703"
    assert macros["TbLgExtStressExtAuroc"] == "0.876"
    assert macros["TbRlExtStressRuleDsAuroc"] == "0.879"
    # M1 zero-value recovery: short-term coverage and extended-model numbers moved
    assert macros["TbCvShortTermCurr"] == "120"
    assert macros["TbCvShortTermLagGtZero"] == "2"
    assert macros["TbCvShortTermLagGtTwo"] == "0"
    assert macros["TbCvShortTermMax"] == "1"
    assert macros["TbLgSurgeExtAuroc"] == "0.472"
    # M2: the extended-model paragraph binds extended.primary_split.beta_std only
    assert CLAIM["SdEwExtStressExtCoefDebtLevel"]["path"].endswith(
        "early_warning.logistic.external_service_stress.extended.primary_split.beta_std.debt_level")
    assert macros["SdEwExtStressExtCoefDebtLevel"] == "-1.47"
    assert macros["SdEwExtStressExtCoefInt"] == "1.24"
    assert macros["SdEwFiscalExtCoefFiscalBal"] == "1.26"
    assert all(".extended." in c["path"] for c in CLAIMS
               if c["macro"].startswith(("SdEwSurgeExtCoef", "SdEwFiscalExtCoef", "SdEwExtStressExtCoef")))
    # M3: same-unit extreme-excluded standardized coefficient
    assert CLAIM["SdXcEduDebtStd"]["path"].endswith("adjusted_excl_extreme.standardized_per_sd_x")
    assert macros["SdXcEduDebtStd"] == "-0.329"
    assert macros["SdXcEduDebtStdHi"] == "-0.078"
    # M4: top-4 largest missing list includes Germany at rank 4
    assert macros["SdDeuPopM"] == "83.3"
    assert CLAIM["SdDeuPopM"]["path"].endswith("largest_missing_headline4.3.population")
    # m1: region minimum
    assert macros["SdNaCompPct"] == "0.0"
    # stress
    assert macros["TbStHighDebt"] == "109.9"
    assert macros["TbStHighShockBoth"] == "+14.79"
    assert macros["TbStAllShockConsol"] == "-4.53"


def test_table_caption_phrases_and_no_literal_cells():
    findings, info = cn.check_tables()
    assert findings == []
    assert info["n_tables"] == info["n_referenced"] == 10
    txt = (ROOT / "paper" / "tables" / "tab_availability.tex").read_text(encoding="utf-8")
    assert "Outcome available" in txt and "Adjusted model $N$" in txt


def test_macro_mutation_is_detected(tmp_path, monkeypatch):
    # tamper one claim value in a copy: claim and definition then both disagree with results
    claims = json.loads((ROOT / "results" / "macro_claims.json").read_text(encoding="utf-8"))
    for c in claims["claims"]:
        if c["macro"] == "SdXHealthIntRevStd":
            c["value"] = "-0.492"
    p = tmp_path / "macro_claims.json"
    p.write_text(json.dumps(claims), encoding="utf-8")
    m = (ROOT / "paper" / "macros.tex").read_text(encoding="utf-8")
    (tmp_path / "macros.tex").write_text(m, encoding="utf-8")
    monkeypatch.setattr(cn, "CLAIMS_PATH", p)
    monkeypatch.setattr(cn, "MACROS_TEX", tmp_path / "macros.tex")
    findings, _ = cn.check_macro_binding(RES)
    assert any("SdXHealthIntRevStd" in f for f in findings)


def test_same_pool_swap_of_claim_is_detected(tmp_path):
    # swap a value for one that exists elsewhere in the pool: binding must still catch it
    s = json.loads((ROOT / "results" / "macro_claims.json").read_text(encoding="utf-8"))
    for c in s["claims"]:
        if c["macro"] == "SdXHealthDebtStd":
            assert c["value"] == "-0.026"
            c["value"] = "-0.232"  # exists in results (education on debt)
    m = (ROOT / "paper" / "macros.tex").read_text(encoding="utf-8")
    m2 = m.replace("\\newcommand{\\SdXHealthDebtStd}{-0.026}", "\\newcommand{\\SdXHealthDebtStd}{-0.232}")
    assert m2 != m
    (tmp_path / "macro_claims.json").write_text(json.dumps(s), encoding="utf-8")
    (tmp_path / "macros.tex").write_text(m2, encoding="utf-8")
    orig_claims, orig_mac = cn.CLAIMS_PATH, cn.MACROS_TEX
    try:
        cn.CLAIMS_PATH, cn.MACROS_TEX = tmp_path / "macro_claims.json", tmp_path / "macros.tex"
        findings, _ = cn.check_macro_binding(RES)
    finally:
        cn.CLAIMS_PATH, cn.MACROS_TEX = orig_claims, orig_mac
    assert any("SdXHealthDebtStd" in f for f in findings)
