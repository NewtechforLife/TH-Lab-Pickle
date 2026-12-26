"""Macro, table and document-binding tests for Study 33 (S33)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import check_numbers as cn  # noqa: E402

RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
CLAIMS_DOC = json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))
CLAIMS = {c["macro"]: c for c in CLAIMS_DOC["claims"]}
MACROS = cn.parse_macros_tex((STUDY / "paper" / "macros.tex").read_text(encoding="utf-8"))


def test_macro_claims_and_macros_tex_agree() -> None:
    assert CLAIMS_DOC["n_macros"] == len(CLAIMS) == len(MACROS)
    for name, val in CLAIMS.items():
        assert MACROS[name] == val["value"]
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    for p in (STUDY / "paper" / "tables").glob("*.tex"):
        main += "\n" + p.read_text(encoding="utf-8")
    used = {u for u in cn.usage_names(main) if u.startswith("Sf")}
    assert used == set(MACROS)


def test_claim_values_resolve_to_stored_results() -> None:
    bad = []
    for name, c in CLAIMS.items():
        if c["path"].startswith("literal:"):
            continue
        raw = cn.resolve_path(RES, c["path"])
        want = cn.format_claim(raw, c["decimals"], c["scale"], c["plus"])
        if want != c["value"]:
            bad.append(name)
    assert bad == []


def test_bound_p_macros_are_not_preceded_by_equals() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    tables = {p.name: p.read_text(encoding="utf-8")
              for p in (STUDY / "paper" / "tables").glob("*.tex")}
    assert cn.check_bound_p_formatting(main, tables, CLAIMS) == []
    # negative control: putting '=' before a bound p macro must be reported
    bound_name = next(n for n, c in CLAIMS.items() if str(c["value"]).startswith("<"))
    mutated = main + f"\n$p=\\{bound_name}$\n"
    assert cn.check_bound_p_formatting(mutated, tables, CLAIMS)


def test_derived_macros_recomputed_independently_and_negative_control() -> None:
    # unexplained = gap - explained; slope above = below + change; turning point back-transform
    vals = {n: c["value"] for n, c in CLAIMS.items()}
    gap = cn.resolve_path(RES, "decomposition.leader_laggard.high_tech_exports.oaxaca.gap")
    expl = cn.resolve_path(RES, "decomposition.leader_laggard.high_tech_exports.oaxaca.explained.estimate")
    recomputed = {"SfDecLeadHtUnexpl": round(gap - expl, 2)}
    p = next(i for i, x in enumerate(RES["nonlinear"]["pairs"])
             if x["outcome"] == "manuf_va" and x["predictor"] == "rd_gdp")
    below = RES["nonlinear"]["pairs"][p]["hinge"]["slope_below"]["estimate"]
    change = RES["nonlinear"]["pairs"][p]["hinge"]["slope_change"]["estimate"]
    recomputed["SfNlMvRdAbove"] = round(below + change, 4)
    q = RES["nonlinear"]["pairs"][p]["quadratic"]
    recomputed["SfNlMvRdTurn"] = round(q["mean_x"] + q["sd_x"] * q["turning_point_z"], 2)
    assert cn.check_derived_macros(vals, recomputed, tol=0.0) == []
    mutated = dict(vals)
    mutated["SfDecLeadHtUnexpl"] = f"{round(gap - expl, 2) + 0.01:.2f}"
    assert cn.check_derived_macros(mutated, recomputed, tol=0.0) != []


def test_tables_gate_passes() -> None:
    findings, info = cn.check_tables()
    assert findings == []
    assert info["n_tables"] == 16


def test_table_row_family_gate_negative_control() -> None:
    """Swapping two rows' macro cells inside one table must be detected (L-225)."""
    text = (STUDY / "paper" / "tables" / "tab_cs_main.tex").read_text(encoding="utf-8")
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if "High-tech exports & R\\&D (\\% GDP)" in ln)
    j = next(k for k, ln in enumerate(lines) if "Manufacturing VA & R\\&D (\\% GDP)" in ln)
    # swap the numeric tails (cells from the third column onward) between the two rows
    li, lj = lines[i].split("&"), lines[j].split("&")
    lines[i] = "&".join(li[:2] + lj[2:])
    lines[j] = "&".join(lj[:2] + li[2:])
    mutated = "\n".join(lines)
    findings = cn.check_table_row_families({"tab_cs_main.tex": mutated})
    assert findings


def test_prose_and_korean_gates_pass() -> None:
    f, _ = cn.check_prose()
    assert f == []
    f, _ = cn.check_korean()
    assert f == []


def test_direction_words_gate_and_negative_control() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    kr = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
    findings, info = cn.check_direction_words(main, kr, CLAIMS)
    assert findings == []
    assert info["en_clauses"] > 0 and info["kr_clauses"] > 0
    # negative control: a positive word next to the negative growth coefficient must fail
    bad_en = "The coefficient is positively associated with growth (\\SfXGrTenRdMain)."
    f, _ = cn.check_direction_words(bad_en, "", CLAIMS)
    assert f


def test_document_binding_passes_and_macro_count_claim_is_checked() -> None:
    findings, info = cn.check_docs_binding()
    assert findings == []
    assert info["index_entry"] is True
    fake = {"README.md": f"{len(CLAIMS) + 1} macros are bound."}
    assert cn.check_macro_count_claims(fake, None, len(CLAIMS))


def test_document_record_negative_control() -> None:
    """A stale number that exists elsewhere in the pool must still break the record (L-231)."""
    docs = {n: (STUDY / n).read_text(encoding="utf-8") for n in cn.SUMMARY_DOCS}
    findings, _ = cn.check_doc_records(docs, RES, None)
    assert findings == []
    mutated = dict(docs)
    mutated["README.md"] = docs["README.md"].replace("72.9% accounted for", "75.2% accounted for")
    f, _ = cn.check_doc_records(mutated, RES, None)
    assert f
