import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import check_numbers as cn

RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
CLAIMS = json.loads((ROOT / "results" / "macro_claims.json").read_text(encoding="utf-8"))["claims"]


def test_manifest_check_passes():
    findings, info = cn.check_manifest()
    assert findings == []
    assert info["n_sources"] == 40 and info["probed_failures"] == 4


def test_manifest_tamper_detected(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    p = tmp_path / "data" / "manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man["sources"][0]["sha256"] = "0" * 64
    p.write_text(json.dumps(man), encoding="utf-8")
    orig = cn.ROOT
    try:
        cn.ROOT = tmp_path
        findings, _ = cn.check_manifest()
    finally:
        cn.ROOT = orig
    assert any("sha256 mismatch" in f for f in findings)


def test_pdf_page_count_constant_is_checked(monkeypatch):
    monkeypatch.setattr(cn, "PAGE_COUNT", 5)
    findings, _ = cn.check_pdf(CLAIMS)
    assert any("page count" in f for f in findings)


def test_pdf_gate_passes_with_recorded_constant():
    findings, info = cn.check_pdf(CLAIMS)
    assert findings == []
    assert info["pages"] == cn.PAGE_COUNT == 18
    assert info["dominant_pt"] == 10.0
    assert info["min_long_line_pt"] >= cn.MIN_LINE_PT - 0.05
    assert info["n_claim_values_missing"] == 0


def test_prose_gate_detects_literal_decimal(tmp_path, monkeypatch):
    txt = (ROOT / "paper" / "main.tex").read_text(encoding="utf-8")
    mutated = txt.replace("\\begin{document}", "\\begin{document}\nA stray literal 12.345 appears here.\n", 1)
    p = tmp_path / "main.tex"
    p.write_text(mutated, encoding="utf-8")
    monkeypatch.setattr(cn, "MAIN_TEX", p)
    findings, _ = cn.check_prose(RES)
    assert any("12.345" in f for f in findings)


def test_gate_report_verdict_pass():
    report, n = cn.run_all(RES)
    assert n == 0
    assert report["verdict"] == "PASS"
