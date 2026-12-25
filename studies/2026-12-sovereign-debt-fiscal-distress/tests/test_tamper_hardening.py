"""Negative controls for the tamper-hardening gates added after the Round 1 audit.

Each test reproduces one of the eight coherent-tamper misses in
independent_verification_report.md §7.3 (C4b, C6b, C8, C9, C7, C10, C12, C13, C1b)
and requires the strengthened gate to report a finding.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import check_numbers as cn

RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
MAIN = (ROOT / "paper" / "main.tex").read_text(encoding="utf-8")


def _write_main(tmp_path: Path, mutated: str) -> Path:
    p = tmp_path / "main.tex"
    p.write_text(mutated, encoding="utf-8")
    return p


# ------------------------------------------------------------------ base gates pass on repo
def test_semantic_pins_pass_on_repo():
    findings, info = cn.check_semantic_pins(res=RES)
    assert findings == [], findings[:5]
    assert info["n_table_rows"] == 108 and info["n_sentence_pins"] >= 30 and info["n_direction_pins"] >= 8


# ------------------------------------------------------------------ C8: table row macro swap
def test_table_row_macro_swap_detected(tmp_path):
    tdir = tmp_path / "tables"
    shutil.copytree(ROOT / "paper" / "tables", tdir)
    p = tdir / "tab_cross_section.tex"
    lines = p.read_text(encoding="utf-8").splitlines()
    i1 = next(i for i, ln in enumerate(lines)
              if "\\quad Interest (\\% revenue)" in ln and "\\TbXsHealthIntRevBiv" in ln)
    i2 = next(i for i, ln in enumerate(lines)
              if "\\quad Interest (\\% revenue)" in ln and "\\TbXsEduIntRevBiv" in ln)
    lines[i1] = lines[i1].replace("TbXsHealthIntRev", "TbXsEduIntRev")
    lines[i2] = lines[i2].replace("TbXsEduIntRev", "TbXsHealthIntRev")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    findings, _ = cn.check_table_row_pins(tdir)
    assert any("tab_cross_section.tex" in f and "mismatch" in f for f in findings)


# ------------------------------------------------------------------ C6b: sentence macro swap
def test_sentence_macro_swap_detected(tmp_path):
    m = re.search(r"is negatively associated with all three\s+spending outcomes", MAIN)
    assert m is not None
    i = m.start()
    end = MAIN.index(").", m.end()) + 2
    seg = MAIN[i:end]
    seg2 = seg.replace("HealthIntRev", "EduIntRev")
    assert seg2 != seg
    p = _write_main(tmp_path, MAIN[:i] + seg2 + MAIN[end:])
    findings, _ = cn.check_sentence_pins(p)
    assert any("negatively associated with all three" in f for f in findings)


# ------------------------------------------------------------------ C9: direction word reversal
def test_direction_word_reversal_detected(tmp_path):
    mutated = re.sub(r"is negatively associated with all three\s+spending outcomes",
                     "is positively associated with all three spending outcomes", MAIN)
    assert mutated != MAIN
    p = _write_main(tmp_path, mutated)
    findings, _ = cn.check_direction_pins(p, RES)
    assert findings
    assert any("direction pin" in f or "direction word" in f for f in findings)


def test_direction_pin_second_sentence_reversal_detected(tmp_path):
    mutated = MAIN.replace("the only one with a negative\ntwo-way fixed-effects association",
                           "the only one with a positive\ntwo-way fixed-effects association")
    assert mutated != MAIN
    p = _write_main(tmp_path, mutated)
    findings, _ = cn.check_direction_pins(p, RES)
    assert any("negative two-way fixed-effects association" in f for f in findings)


# ------------------------------------------------------------------ C7: prose literal same-pool swap
def test_prose_literal_context_swap_detected(tmp_path, monkeypatch):
    assert "IMF SDMX 2.1 dataflow" in MAIN
    mutated = MAIN.replace("IMF SDMX 2.1 dataflow", "IMF SDMX 2.3 dataflow")
    p = _write_main(tmp_path, mutated)
    monkeypatch.setattr(cn, "MAIN_TEX", p)
    findings, _ = cn.check_prose(RES)
    assert any("2.3 != 2.1" in f for f in findings)


def test_prose_literal_zimbabwe_swap_detected(tmp_path, monkeypatch):
    assert "60.4\\% of GDP" in MAIN
    mutated = MAIN.replace("spending 60.4\\% of GDP", "spending 60.5\\% of GDP").replace(
        "at 60.4\\% of GDP", "at 60.5\\% of GDP")
    p = _write_main(tmp_path, mutated)
    monkeypatch.setattr(cn, "MAIN_TEX", p)
    findings, _ = cn.check_prose(RES)
    assert any("60.5 != 60.4" in f for f in findings)


# ------------------------------------------------------------------ C10: figure swap + ZIP rebuild
def test_figure_regeneration_detects_swapped_figure(tmp_path):
    fdir = tmp_path / "figures"
    shutil.copytree(ROOT / "figures", fdir)
    # swap fig1 for fig2 in the kept folder, as C10 did
    (fdir / "fig1_coverage.png").write_bytes((fdir / "fig2_debt_profile.png").read_bytes())
    findings, info = cn.check_figure_regeneration(fig_dir=fdir)
    assert any("fig1_coverage.png" in f for f in findings)
    assert info["n_mismatch"] >= 1


# ------------------------------------------------------------------ C13 / C12: README and inventory
def _mini_docs_root() -> Path:
    dst = Path(__import__("tempfile").mkdtemp(prefix="s30_docs_", dir=str(ROOT.parent)))
    (dst / "data" / "processed").mkdir(parents=True)
    shutil.copyfile(ROOT / "README.md", dst / "README.md")
    shutil.copyfile(ROOT / "README.ko.md", dst / "README.ko.md")
    shutil.copyfile(ROOT / "data" / "data_inventory.json", dst / "data" / "data_inventory.json")
    shutil.copyfile(ROOT / "data" / "processed" / "coverage.csv",
                    dst / "data" / "processed" / "coverage.csv")
    return dst


def test_docs_binding_passes_and_detects_readme_swap():
    root = _mini_docs_root()
    try:
        findings, _ = cn.check_docs_binding(RES, root)
        assert findings == [], findings[:5]
        # C13: README headline-four value changed and ZIP rebuilt
        p = root / "README.md"
        t = p.read_text(encoding="utf-8")
        assert "91 of 217 economies (41.9%)" in t
        p.write_text(t.replace("91 of 217 economies (41.9%)", "81 of 217 economies (37.3%)"),
                     encoding="utf-8")
        findings, _ = cn.check_docs_binding(RES, root)
        assert any("README.md" in f and "bound" in f for f in findings)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_docs_binding_detects_korean_readme_swap():
    root = _mini_docs_root()
    try:
        p = root / "README.ko.md"
        t = p.read_text(encoding="utf-8")
        assert "−0.430 [−0.654, −0.207]" in t
        p.write_text(t.replace("−0.430 [−0.654, −0.207]", "−0.440 [−0.654, −0.207],"), encoding="utf-8")
        findings, _ = cn.check_docs_binding(RES, root)
        assert any("README.ko.md" in f for f in findings)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_docs_binding_detects_inventory_tamper():
    # C12: data_inventory.json headline-four value changed (91 -> 90) and ZIP rebuilt
    root = _mini_docs_root()
    try:
        p = root / "data" / "data_inventory.json"
        inv = json.loads(p.read_text(encoding="utf-8"))
        inv["coverage"]["composites"]["headline4_complete"]["n_have"] = 90
        p.write_text(json.dumps(inv, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
        findings, _ = cn.check_docs_binding(RES, root)
        assert any("data_inventory" in f for f in findings)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------------------ C1b: coherent result tamper
def test_analysis_reproduction_detects_result_tamper():
    import tempfile
    base = ROOT
    tmp = Path(tempfile.mkdtemp(prefix="s30_repro_t_", dir=str(ROOT.parent)))
    try:
        (tmp / "data").mkdir(parents=True)
        shutil.copytree(base / "data" / "processed", tmp / "data" / "processed")
        shutil.copyfile(base / "data" / "data_inventory.json", tmp / "data" / "data_inventory.json")
        shutil.copytree(base / "src", tmp / "src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (tmp / "results").mkdir()
        res = json.loads((base / "results" / "analysis_results.json").read_text(encoding="utf-8"))
        res["cross_section"]["results"][0]["adjusted"]["estimate"] += 0.01
        (tmp / "results" / "analysis_results.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        findings, _ = cn.check_analysis_repro(root=tmp)
        assert any("differs from fresh analysis.py rerun" in f for f in findings)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ m5: bibliography hash binding
def test_bib_hash_binding_passes_and_detects_stale_hash(tmp_path):
    assert cn.check_bib_binding() == []
    base = ROOT
    tmp = tmp_path / "root"
    (tmp / "paper").mkdir(parents=True)
    (tmp / "results").mkdir()
    shutil.copyfile(base / "paper" / "refs.bib", tmp / "paper" / "refs.bib")
    shutil.copyfile(base / "paper" / "main.tex", tmp / "paper" / "main.tex")
    shutil.copyfile(base / "results" / "bib_verification.json", tmp / "results" / "bib_verification.json")
    assert cn.check_bib_binding(tmp) == []
    # stale hash: main.tex changes after the bib record was written
    t = (tmp / "paper" / "main.tex").read_text(encoding="utf-8")
    (tmp / "paper" / "main.tex").write_text(t + "\n% stray edit\n", encoding="utf-8")
    findings = cn.check_bib_binding(tmp)
    assert any("main_tex_sha256" in f for f in findings)
