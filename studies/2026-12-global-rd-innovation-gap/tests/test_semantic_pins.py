"""Semantic pins for Study 33 (S33) — each with a mutation negative control.

P1  a derived-only macro (no stored field behind it) recomputed from other stored numbers
P2  a printed direction sentence checked against finite differences of the closed form, and a
    prose direction literal pinned in the manuscript with a word-swap negative control
P3  required headline numeric tokens present in README.md / manuscript_kr.md, with a
    substitution negative control
"""

from __future__ import annotations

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
CLAIMS = {c["macro"]: c for c in
          json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]}


def test_p1_derived_only_macro_recomputed_independently() -> None:
    # % explained is not stored as its own field: it equals explained / gap
    d = RES["decomposition"]["leader_laggard"]["high_tech_exports"]["oaxaca"]
    share = 100.0 * d["explained"]["estimate"] / d["gap"]
    emitted = {"SfDecLeadHtShare": CLAIMS["SfDecLeadHtShare"]["value"]}
    independent = {"SfDecLeadHtShare": round(share, 1)}
    assert cn.check_derived_macros(emitted, independent, tol=0.0) == []
    mutated = dict(emitted)
    mutated["SfDecLeadHtShare"] = f"{round(share, 1) + 0.1:.1f}"
    assert cn.check_derived_macros(mutated, independent, tol=0.0) != []


def test_p1_threefold_sum_is_derived() -> None:
    tf = RES["decomposition"]["income_gap"]["high_tech_exports"]["threefold"]
    total = tf["endowment"] + tf["coefficient"] + tf["interaction"]
    assert total == vt.sign(tf["gap"]) * abs(tf["gap"]) or abs(total - tf["gap"]) < 1e-9


def test_p2_turning_point_directions_match_finite_differences() -> None:
    # turning point of the z-space quadratic: tp = mean + sd * (-b1 / (2 b2))
    # at the manuf_va estimate b1 > 0 and b2 < 0, so tp is increasing in all four inputs
    f = lambda x: x[0] + x[1] * (-x[2] / (2.0 * x[3]))  # noqa: E731
    q = next(p["quadratic"] for p in RES["nonlinear"]["pairs"]
             if p["outcome"] == "manuf_va" and p["predictor"] == "rd_gdp")
    x0 = [q["mean_x"], q["sd_x"], q["b_linear"]["estimate"], q["b_quad"]["estimate"]]
    names = ["mean", "sd", "b1", "b2"]
    parsed = {"mean": 1, "sd": 1, "b1": 1, "b2": 1}
    assert vt.check_direction_phrase(f, x0, names, parsed) == parsed
    assert vt.negative_control_directions(f, x0, names, parsed) is True


def test_p2_prose_direction_literal_is_pinned() -> None:
    text = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    phrase = ("The association between R\\&D intensity and high-technology exports "
              "does not carry over to long-run growth.")
    assert vt.pin_literal_with_negative_control(text, phrase, "does not carry over",
                                                "carries over")


def test_p3_required_document_tokens_present() -> None:
    required = {k: cn.REQUIRED_DOC_TOKENS[k]
                for k in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md")}
    docs = {name: (STUDY / name).read_text(encoding="utf-8")
            for name in required if (STUDY / name).is_file()}
    assert set(docs) == set(required)
    assert cn.check_required_document_tokens(docs, required) == []
    mutated = dict(docs)
    mutated["README.md"] = docs["README.md"].replace("27.6%", "99.9%")
    assert cn.check_required_document_tokens(mutated, required) != []
    # a token cannot hide inside another number: 7.25% is not matched by 17.25%
    assert cn.check_required_document_tokens({"manuscript_kr.md": "감소율 17.25%"},
                                             {"manuscript_kr.md": ["7.25%"]}) != []
    assert cn.check_required_document_tokens({"manuscript_kr.md": "감소율 7.25%"},
                                             {"manuscript_kr.md": ["7.25%"]}) == []


def test_g4_cell_pin_detects_same_family_spec_substitution() -> None:
    """A sealed tamper that swaps the Bivariate and Main cells of one row must be reported."""
    text = (STUDY / "paper" / "tables" / "tab_cs_main.tex").read_text(encoding="utf-8")
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if "High-tech exports & R\\&D" in ln)
    cells = lines[i].rstrip()[:-2].strip().split("&")
    cells[3], cells[4] = cells[4], cells[3]          # bivariate cell <-> main cell
    lines[i] = "&".join(cells) + " \\\\"
    findings, _ = cn.check_table_cell_pins({"tab_cs_main.tex": "\n".join(lines)})
    assert findings and any("expected macros" in f for f in findings)
    # a single same-family macro substitution in the main cell is caught too
    lines = text.splitlines()
    lines[i] = lines[i].replace("\\SfXHtRdMain{}", "\\SfXHtRdBiv{}", 1)
    findings, _ = cn.check_table_cell_pins({"tab_cs_main.tex": "\n".join(lines)})
    assert findings and any("outside the labelled model" in f for f in findings)


def test_g4_cell_pin_detects_whole_row_swap() -> None:
    """Swapping two rows (label + macros together) leaves every cell self-consistent; the
    canonical row-order pin must report it (tab_cs_main and tab_panel_fe)."""
    for table, a, b in (("tab_cs_main.tex", "High-tech exports & Researchers",
                         "High-tech exports & Resident patents"),
                        ("tab_panel_fe.tex", "High-tech exports & Researchers",
                         "High-tech exports & Resident patents")):
        text = (STUDY / "paper" / "tables" / table).read_text(encoding="utf-8")
        lines = text.splitlines()
        i = next(k for k, ln in enumerate(lines) if ln.startswith(a))
        j = next(k for k, ln in enumerate(lines) if ln.startswith(b))
        lines[i], lines[j] = lines[j], lines[i]
        findings, _ = cn.check_table_cell_pins({table: "\n".join(lines)})
        assert findings and any("row order differs" in f for f in findings), table
    # the unmodified tables pin every macro-carrying row (non-vacuous)
    findings, info = cn.check_tables()
    assert findings == []
    assert info["n_rows_pinned"] == info["n_rows_checked"] == 173
    assert info["n_cells_pinned"] > 1000


def test_direction_words_cover_readme_and_readme_ko() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    docs = {n: (STUDY / n).read_text(encoding="utf-8") for n in cn.SUMMARY_DOCS}
    findings, info = cn.check_direction_words(main, docs["manuscript_kr.md"], CLAIMS, docs=docs)
    assert findings == []
    assert info["en_doc_clauses"] == 1 and info["kr_doc_clauses"] == 1
    # negative controls: flipping the direction word beside a negative number must fail
    bad_ko = dict(docs)
    bad_ko["README.ko.md"] = docs["README.ko.md"].replace("음의 성장 연관", "양의 성장 연관")
    f, _ = cn.check_direction_words(main, bad_ko["manuscript_kr.md"], CLAIMS, docs=bad_ko)
    assert f and any("README.ko.md" in x for x in f)
    bad_en = dict(docs)
    bad_en["README.md"] = docs["README.md"].replace("negative growth association",
                                                       "positive growth association")
    f, _ = cn.check_direction_words(main, bad_en["manuscript_kr.md"], CLAIMS, docs=bad_en)
    assert f and any("README.md" in x for x in f)
    # a Korean summary direction word beside a negative sign is still rejected as before
    bad_kr = docs["manuscript_kr.md"].replace("양의 연관(0.277", "음의 연관(0.277")
    f, _ = cn.check_direction_words(main, bad_kr, CLAIMS, docs=docs)
    assert f and any("manuscript_kr.md" in x for x in f)


def test_main_tex_prose_context_pins_detect_macro_substitution() -> None:
    main = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    findings, info = cn.check_main_tex_context_pins(main)
    assert findings == []
    assert info["pins"] == len(cn.MAIN_TEX_CONTEXT_PINS) >= 10
    # C16b shape: the panel HT coefficient in the abstract prose swapped for the patents macro
    old = "\\SfPFHtRdMain{}\\,pp"
    assert old in main
    mutated = main.replace(old, "\\SfPFHtPatMain{}\\,pp", 1)
    findings, _ = cn.check_main_tex_context_pins(mutated)
    assert findings and any("abstract_panel" in f for f in findings)
