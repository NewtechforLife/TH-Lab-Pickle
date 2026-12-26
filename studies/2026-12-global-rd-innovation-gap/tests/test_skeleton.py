"""Study 33 (S33) pipeline sanity tests: required artefacts, result sections, PDF and gate
constants."""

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


def test_required_artefacts_exist() -> None:
    for rel in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md",
                "data/manifest.json", "data/data_inventory.json", "results/macro_claims.json",
                "results/bib_verification.json", "paper/main.tex", "paper/main.pdf",
                "paper/macros.tex", "paper/refs.bib", "src/empirical_checks.py",
                cn.ZIP_NAME):
        assert (STUDY / rel).is_file(), rel
    for name in ("panel.csv", "cross_section.csv", "economy_coverage.csv", "coverage_lag.csv",
                 "coverage_by_year.csv", "owid_crosscheck.csv"):
        assert (STUDY / "data" / "processed" / name).is_file(), name
    assert len(list((STUDY / "figures").glob("*.png"))) == 6
    assert len(list((STUDY / "paper" / "tables").glob("*.tex"))) == cn.N_TABLES


def test_result_sections_present() -> None:
    for key in ("meta", "coverage", "descriptives", "cross_section", "joint_innovation",
                "panel_fe", "nonlinear", "decomposition", "correlations_2022"):
        assert key in RES, key
    assert RES["meta"]["study"] == "S33 global-rd-innovation-gap"
    assert RES["meta"]["economies"] == 217
    assert len(RES["cross_section"]["models"]) == 12
    assert len(RES["panel_fe"]["models"]) == 16
    assert len(RES["nonlinear"]["pairs"]) == 7


def test_gate_constants_match_the_package() -> None:
    pdf = STUDY / "paper" / "main.pdf"
    import pymupdf
    doc = pymupdf.open(pdf)
    assert len(doc) == cn.PAGE_COUNT
    doc.close()
    assert cn.N_TABLES == len(list((STUDY / "paper" / "tables").glob("*.tex")))
    assert cn.ZIP_NAME == "global_rd_innovation_gap_package.zip"
    assert cn.ZIP_PREFIX == "2026-12-global-rd-innovation-gap"


def test_bib_verification_is_bound_to_current_inputs() -> None:
    import hashlib
    bv = json.loads((STUDY / "results" / "bib_verification.json").read_text(encoding="utf-8"))
    assert bv["verdict"] == "PASS"
    assert bv["n_entries"] == bv["n_matched"] == bv["n_cited"]
    cur = {"refs_bib_sha256": hashlib.sha256((STUDY / "paper" / "refs.bib").read_bytes()).hexdigest(),
           "main_tex_sha256": hashlib.sha256((STUDY / "paper" / "main.tex").read_bytes()).hexdigest()}
    assert bv["inputs"] == cur
