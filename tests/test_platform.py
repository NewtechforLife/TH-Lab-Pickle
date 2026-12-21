"""Tests for the TH-Lab research platform (platform/, knowledge/, AGENTS.md)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORM = ROOT / "platform"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, PLATFORM / filename)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


audit_repo = _load("thlab_audit_repo", "audit_repo.py")
new_study = _load("thlab_new_study", "new_study.py")
publish_study = _load("thlab_publish_study", "publish_study.py")


# --------------------------------------------------------------------------
# knowledge base and protocol documents
# --------------------------------------------------------------------------

def test_protocol_documents_exist() -> None:
    for rel in ("AGENTS.md", "knowledge/LESSONS_LEARNED.md",
                "knowledge/METHODS_AND_TOOLS.md", "knowledge/RESEARCH_INDEX.json"):
        assert (ROOT / rel).is_file(), rel


def test_agents_md_is_a_complete_protocol() -> None:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for needle in ("RESEARCH_INDEX.json", "LESSONS_LEARNED.md", "METHODS_AND_TOOLS.md",
                   "pytest", "check_numbers.py", "adversarial", "audit_repo.py",
                   "LESSONS_LEARNED.md`", "arXiv"):
        assert needle in text, needle
    assert "agent" in text.lower()


def test_lessons_learned_contains_required_examples() -> None:
    text = (ROOT / "knowledge" / "LESSONS_LEARNED.md").read_text(encoding="utf-8")
    lessons = audit_repo.LESSON_RE.findall(text)
    assert len(lessons) >= 10
    low = text.lower()
    for needle in ("euler", "epv", "median", "control word", "co-author", "welfare index",
                   "Δ_rand", "hold"):
        assert needle.lower() in low, needle


def test_methods_and_tools_covers_pipeline() -> None:
    text = (ROOT / "knowledge" / "METHODS_AND_TOOLS.md").read_text(encoding="utf-8")
    for needle in ("tectonic -X compile latex/main.tex", "check_numbers.py", "pytest",
                   "bootstrap", "validate_site.py", "zip"):
        assert needle in text, needle


def test_research_index_schema_and_entries() -> None:
    errors = audit_repo.validate_research_index(ROOT)
    assert errors == [], errors
    data = json.loads((ROOT / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))
    ids = {s["id"] for s in data["studies"]}
    assert {"R1", "R3", "KIT", "S2"} <= ids
    s2 = next(s for s in data["studies"] if s["id"] == "S2")
    values = {k["label"]: k["value"] for k in s2["key_numbers"]}
    assert "0.847" in " ".join(values.values())
    assert any("0.497" in v for v in values.values())
    assert any("0.281" in v for v in values.values())
    assert s2["validation"]["measured"]
    assert s2["validation"]["not_run"]
    assert s2["open_gaps"]


def test_platform_docs_check_passes() -> None:
    assert audit_repo.check_platform_docs(ROOT) == []


# --------------------------------------------------------------------------
# audit_repo privacy scan and site validator
# --------------------------------------------------------------------------

def test_privacy_scan_clean_on_repository() -> None:
    res = audit_repo.scan_privacy(ROOT)
    assert res["hits"] == [], res["hits"][:10]
    assert res["scanned"]["text"] > 0
    assert res["scanned"]["pdf"] >= 4
    assert res["scanned"]["zip_entries"] > 0


def test_privacy_scan_detects_absolute_path_and_personal_data(tmp_path: Path) -> None:
    leak = "build in " + "/work" + "space/project\nmail me at a@" + "gmail.com\n"
    (tmp_path / "leak.md").write_text(leak, encoding="utf-8")
    (tmp_path / "clean.md").write_text("no private data here\n", encoding="utf-8")
    hits = audit_repo.scan_privacy(tmp_path)["hits"]
    assert any("leak.md" in h and "workspace" in h for h in hits)
    assert any("leak.md" in h and "email" in h for h in hits)
    assert not any("clean.md" in h for h in hits)


def test_site_validator_strict_passes() -> None:
    res = audit_repo.run_site_validator(ROOT)
    assert res["errors"] == [], res["errors"][:3]


# --------------------------------------------------------------------------
# new_study CLI / skeleton
# --------------------------------------------------------------------------

def test_create_study_skeleton(tmp_path: Path) -> None:
    dest = new_study.create_study(tmp_path, "demo-study", "Demo study",
                                  "Does the demo study work?", month="2027-01")
    assert dest == (tmp_path / "studies" / "2027-01-demo-study")
    for rel in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md",
                "src/check_numbers.py", "tests/test_skeleton.py"):
        assert (dest / rel).is_file(), rel
    en = (dest / "README.md").read_text(encoding="utf-8")
    ko = (dest / "README.ko.md").read_text(encoding="utf-8")
    assert "Does the demo study work?" in en and "Does the demo study work?" in ko
    assert "Validation status" in en and "검증 상태" in ko
    assert "Known limitations" in en and "알려진 한계" in ko
    assert "2027-01" in en and "Demo study" in en
    # the generated skeleton test passes
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"],
                          cwd=str(dest), capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the check_numbers stub fails honestly instead of pretending to pass
    stub = subprocess.run([sys.executable, "src/check_numbers.py"],
                          cwd=str(dest), capture_output=True, text=True, timeout=60)
    assert stub.returncode != 0
    assert "NOT IMPLEMENTED" in stub.stdout


def test_create_study_rejects_bad_input_and_overwrite(tmp_path: Path) -> None:
    for bad in ("Bad_Slug", "no space", "-leading"):
        try:
            new_study.create_study(tmp_path, bad, "x", month="2027-01")
        except ValueError:
            pass
        else:
            raise AssertionError(f"slug {bad!r} should have been rejected")
    dest = new_study.create_study(tmp_path, "dup", "Dup", month="2027-02")
    try:
        new_study.create_study(tmp_path, "dup", "Dup 2", month="2027-02")
    except FileExistsError:
        pass
    else:
        raise AssertionError("existing study folder should not be overwritten silently")
    dest2 = new_study.create_study(tmp_path, "dup", "Dup 3", month="2027-02", force=True)
    assert dest2 == dest
    assert "Dup 3" in (dest2 / "README.md").read_text(encoding="utf-8")


def test_new_study_cli(tmp_path: Path) -> None:
    rc = new_study.main(["--root", str(tmp_path), "--slug", "cli-study",
                         "--title", "CLI study", "--question", "Is the CLI working?",
                         "--month", "2027-03"])
    assert rc == 0
    assert (tmp_path / "studies" / "2027-03-cli-study" / "README.md").is_file()


def test_find_test_dirs_discovers_studies() -> None:
    comps = [p.relative_to(ROOT).as_posix() for p in audit_repo.find_test_dirs(ROOT)]
    assert "studies/2026-12-multi-agent-collusion" in comps
    assert "studies/2026-12-vla-eval-control/r3-chunk-latency" in comps
    assert any(c.endswith("r1-libero-meta-regression") for c in comps)
    assert any(c.endswith("vla-controlled-repro-kit") for c in comps)


# --------------------------------------------------------------------------
# static pre-audit gates (2026-12-20)
# --------------------------------------------------------------------------

def test_vacuous_assertion_gate_flags_and_passes() -> None:
    bad = "def test_a():\n    assert True\n\ndef test_b():\n    assert 1 == 1 or True\n"
    hits = audit_repo.find_vacuous_assertions(bad, "tests/test_bad.py")
    assert len(hits) == 2, hits
    clean = "def test_ok():\n    x = 2\n    assert x == 2\n    assert x > 0 or x < 0\n"
    assert audit_repo.find_vacuous_assertions(clean, "tests/test_ok.py") == []
    assert audit_repo.check_vacuous_tests(ROOT)["hits"] == []


def test_manuscript_status_gate_detects_number_and_sha_mismatch(tmp_path: Path) -> None:
    idx = {"studies": [{"id": "S99", "folder": "studies/2026-12-demo",
                        "key_numbers": [{"label": "tests", "value": "7 passed"},
                                         {"label": "saving", "value": "0.4352"}],
                        "validation": {"measured": ["merged JSON SHA-256 abcd1234ef57"]}}]}
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(json.dumps(idx), encoding="utf-8")
    study = tmp_path / "studies" / "2026-12-demo"
    study.mkdir(parents=True)
    (study / "manuscript_kr.md").write_text(
        "# 제목\n\n**상태**: 검사 7개 통과, SHA-256 `abcd1234`\n\n## 1. 연구주제\n검사 99개\n",
        encoding="utf-8",
    )
    assert audit_repo.check_manuscript_status(tmp_path)["errors"] == []
    (study / "manuscript_kr.md").write_text(
        "# 제목\n\n**상태**: 검사 8개 통과, SHA-256 `ffff9999`\n\n## 1. 연구주제\n",
        encoding="utf-8",
    )
    errs = audit_repo.check_manuscript_status(tmp_path)["errors"]
    assert any("8 통과" in e for e in errs), errs
    assert any("ffff9999" in e for e in errs), errs
    # a number that occurs only inside another number (e.g. 35 inside 0.4352) must not pass
    (study / "manuscript_kr.md").write_text(
        "# 제목\n\n**상태**: 검사 35개 통과, SHA-256 `abcd1234`\n\n## 1. 연구주제\n",
        encoding="utf-8",
    )
    assert any("35 통과" in e for e in audit_repo.check_manuscript_status(tmp_path)["errors"])
    (study / "manuscript_kr.md").write_text(
        "# 제목\n\n**상태**: 검사 7개 통과, SHA-256 `abcd1234`\n\n## 1. 연구주제\n",
        encoding="utf-8",
    )
    # only the full 64-char SHA token matches; a changed last character fails
    full = "ab" * 31 + "12"
    idx["studies"][0]["validation"]["measured"] = ["merged JSON SHA-256 " + full]
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(json.dumps(idx), encoding="utf-8")
    (study / "manuscript_kr.md").write_text(
        "# 제목\n\n**상태**: 검사 7개 통과, SHA-256 `" + full[:-1] + "c`\n\n## 1. 연구주제\n",
        encoding="utf-8",
    )
    assert any("status SHA token" in e for e in audit_repo.check_manuscript_status(tmp_path)["errors"])
    (study / "manuscript_kr.md").write_text(
        "# 제목\n\n**상태**: 검사 7개 통과, SHA-256 `" + full + "`\n\n## 1. 연구주제\n",
        encoding="utf-8",
    )
    assert audit_repo.check_manuscript_status(tmp_path)["errors"] == []


def test_figures_gate_detects_missing_script_name_and_copy_diff(tmp_path: Path) -> None:
    study = tmp_path / "studies" / "2026-12-demo"
    (study / "src").mkdir(parents=True)
    (study / "figures").mkdir()
    (study / "latex" / "figures").mkdir(parents=True)
    (study / "tests").mkdir()
    (study / "README.md").write_text("# demo\n", encoding="utf-8")
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 16
    (study / "figures" / "fig1_a.png").write_bytes(png)
    (study / "latex" / "figures" / "fig1_a.png").write_bytes(png)
    (study / "src" / "make_figures.py").write_text("out = 'fig1_a.png'\n", encoding="utf-8")
    assert audit_repo.check_figures(tmp_path)["errors"] == []
    (study / "figures" / "fig2_stale.png").write_bytes(png)
    errs = audit_repo.check_figures(tmp_path)["errors"]
    assert any("fig2_stale.png" in e and "make_figures.py" in e for e in errs), errs
    assert any("latex/figures/fig2_stale.png" in e or "no copy in latex/figures" in e for e in errs), errs
    (study / "figures" / "fig2_stale.png").unlink()
    (study / "latex" / "figures" / "fig1_a.png").write_bytes(png + b"x")
    errs = audit_repo.check_figures(tmp_path)["errors"]
    assert any("differs byte-wise" in e for e in errs), errs


def test_privacy_gate_blocks_private_pattern_and_paths(tmp_path: Path, monkeypatch) -> None:
    study = tmp_path / "studies" / "2026-12-demo"
    study.mkdir(parents=True)
    leak = "owner " + "홍길" + "동" + "\npath " + "/work" + "space/x\n"
    (study / "independent_verification_report.md").write_text(leak, encoding="utf-8")
    # without a local private pattern file only general formats are checked
    monkeypatch.delenv("THLAB_PRIVATE_PATTERNS", raising=False)
    hits = audit_repo.scan_privacy(tmp_path)["hits"]
    assert not any("synthetic owner name" in h for h in hits), hits
    assert any("absolute workspace path" in h for h in hits), hits
    # the gitignored local file adds owner-specific patterns at run time
    priv = tmp_path / ".thlab_private_patterns.txt"
    priv.write_text("synthetic owner name\t홍\\s*길\\s*동\n", encoding="utf-8")
    monkeypatch.setenv("THLAB_PRIVATE_PATTERNS", str(priv))
    hits = audit_repo.scan_privacy(tmp_path)["hits"]
    assert any("synthetic owner name" in h for h in hits), hits
    assert any("absolute workspace path" in h for h in hits), hits
    assert not any("private_patterns" in h for h in hits), hits


def test_skeleton_check_numbers_runs_static_pregates(tmp_path: Path) -> None:
    dest = new_study.create_study(tmp_path, "pregate-demo", "Pregate demo", month="2027-04")
    proc = subprocess.run([sys.executable, "src/check_numbers.py"], cwd=str(dest),
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode != 0
    data = json.loads(proc.stdout)
    assert data["verdict"] == "NOT IMPLEMENTED"
    assert set(data["static_pregate"]) == {"G1_vacuous_tests", "G2_manuscript_vs_index",
                                            "G3_figures", "G4_privacy_paths"}
    assert data["static_pregate_findings"] == 0
    (dest / "tests" / "test_bad.py").write_text("def test_x():\n    assert 1 == 1 or True\n", encoding="utf-8")
    (dest / "README.md").write_text((dest / "README.md").read_text(encoding="utf-8")
                                     + "\nleak: " + "/work" + "space/x\n", encoding="utf-8")
    proc = subprocess.run([sys.executable, "src/check_numbers.py"], cwd=str(dest),
                          capture_output=True, text=True, timeout=60)
    data = json.loads(proc.stdout)
    assert data["static_pregate"]["G1_vacuous_tests"]
    assert data["static_pregate"]["G4_privacy_paths"]


# --------------------------------------------------------------------------
# publish_study CLI (docs/ publishing)
# --------------------------------------------------------------------------

def test_publish_study_s18_dry_run_is_idempotent(capsys) -> None:
    rc = publish_study.main(["--root", str(ROOT), "--id", "S18", "--dry-run", "--json"])
    out = capsys.readouterr().out
    report = json.loads(out)
    assert rc == 0
    assert report["status"] == "up_to_date", report["changes"]
    assert report["changes"] == []


def test_publish_study_all_entries_up_to_date() -> None:
    data = publish_study.load_index(ROOT)
    for st in data["studies"]:
        plan = publish_study.plan_publish(ROOT, st)
        assert plan["ok"], (st["id"], plan["errors"])
        assert plan["changes"] == [], (st["id"], plan["changes"])


def _mini_site(tmp_path: Path) -> dict:
    site = "https://example.github.io/Demo/"
    idx = {
        "site": site,
        "studies": [{
            "id": "S19", "folder": "studies/2026-12-demo-study",
            "landing_page": "studies/2026-12-demo-study/README.md",
            "pdf": "studies/2026-12-demo-study/latex/main.pdf",
            "package": "studies/2026-12-demo-study/demo_package.zip",
            "title": "Demo study: closed-form demo",
            "title_ko": "데모 연구",
            "question": "Does the demo publish?",
            "key_numbers": [{"label": "threshold", "value": "x* = 1.2345, more"}],
            "updated": "2027-01-02",
        }],
    }
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(json.dumps(idx), encoding="utf-8")
    study = tmp_path / "studies" / "2026-12-demo-study"
    (study / "latex" / "figures").mkdir(parents=True)
    (study / "figures").mkdir()
    (study / "tests").mkdir()
    (study / "src").mkdir()
    (study / "README.md").write_text("# Demo\n", encoding="utf-8")
    (study / "latex" / "main.pdf").write_bytes(b"%PDF-1.4 demo")
    png = b"\x89PNG\r\n\x1a\n" + b"demo" * 4
    (study / "figures" / "fig1_demo.png").write_bytes(png)
    (study / "latex" / "figures" / "fig1_demo.png").write_bytes(png)
    (study / "src" / "make_figures.py").write_text("open('fig1_demo.png','wb')\n", encoding="utf-8")
    (study / "demo_package.zip").write_bytes(b"PK\x03\x04 demo")
    docs = tmp_path / "docs"
    (docs / "papers").mkdir(parents=True)
    (docs / "assets" / "figures").mkdir(parents=True)
    paper = (
        "<!doctype html><html lang=\"ko\"><head>"
        "<meta name=\"citation_pdf_url\" content=\"https://example.github.io/Demo/assets/demo-study.pdf\">"
        "</head><body><nav class=\"site-nav\">\n"
        "<a href=\"../index.html\">Home</a>\n"
        "<a href=\"../kit/repro-kit.html\">Kit</a>\n"
        "</nav>"
        "<a href=\"../assets/demo_package.zip\">zip</a>"
        "<img src=\"../assets/figures/demo-fig1-test.png\" alt=\"d\" width=\"1\" height=\"1\">"
        "</body></html>"
    )
    (docs / "papers" / "demo-study.html").write_text(paper, encoding="utf-8")
    hub = (
        "<!doctype html><html lang=\"ko\"><body><nav class=\"site-nav\">\n"
        "<a href=\"index.html\">Overview</a>\n"
        "<a href=\"kit/repro-kit.html\">Kit</a>\n"
        "</nav>\n"
        "<ul class=\"card-grid\">\n"
        "<li class=\"card\">\n  <span class=\"card-tag\">Kit</span>\n"
        "  <a class=\"card-link\" href=\"kit/repro-kit.html\">Read the kit</a>\n</li>\n"
        "</ul>\n"
        "<ul class=\"stats\">\n"
        "<li><span class=\"stat-value\">0</span></li>\n"
        "</ul>\n"
        "<section id=\"cite\"><div class=\"btn-row\">\n"
        "<a class=\"btn btn--ghost\" href=\"kit/repro-kit.html\">GPU kit</a>\n"
        "</div></section>\n"
        "<footer class=\"site-footer\"><ul class=\"footer-links\">\n"
        "<li><a href=\"kit/repro-kit.html\">Kit</a></li>\n"
        "<li><a href=\"sitemap.xml\">sitemap.xml</a></li>\n"
        "</ul></footer></body></html>"
    )
    (docs / "index.html").write_text(hub, encoding="utf-8")
    (docs / "kit").mkdir()
    (docs / "kit" / "repro-kit.html").write_text("<html><body>kit</body></html>", encoding="utf-8")
    (docs / "sitemap.xml").write_text(
        '<?xml version="1.0"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n</urlset>\n',
        encoding="utf-8",
    )
    return idx["studies"][0]


def test_publish_study_plans_and_applies_new_study_idempotently(tmp_path: Path) -> None:
    entry = _mini_site(tmp_path)
    plan = publish_study.plan_publish(tmp_path, entry, nav_ko="데모", nav_en="Demo", footer_label="Demo")
    assert plan["ok"], plan["errors"]
    kinds = [c["kind"] for c in plan["changes"]]
    for expected in ("asset_copy", "sitemap_add", "index_card", "index_stat", "index_cite",
                     "index_footer", "nav_link"):
        assert expected in kinds, kinds
    assert kinds.count("asset_copy") == 3  # PDF, ZIP, one figure
    publish_study.apply_plan(tmp_path, plan)
    docs = tmp_path / "docs"
    assert (docs / "assets" / "demo-study.pdf").read_bytes() == b"%PDF-1.4 demo"
    assert (docs / "assets" / "demo_package.zip").read_bytes() == b"PK\x03\x04 demo"
    assert (docs / "assets" / "figures" / "demo-fig1-test.png").exists()
    assert "papers/demo-study.html" in (docs / "sitemap.xml").read_text(encoding="utf-8")
    hub = (docs / "index.html").read_text(encoding="utf-8")
    assert publish_study.CARD_MARK in hub and publish_study.STAT_MARK in hub
    assert hub.count("t-ko") == hub.count("t-en")
    assert 'href="papers/demo-study.html"' in hub
    # second run: nothing left to do (idempotent)
    plan2 = publish_study.plan_publish(tmp_path, entry, nav_ko="데모", nav_en="Demo", footer_label="Demo")
    assert plan2["ok"] and plan2["changes"] == [], plan2["changes"]
    assert publish_study.main(["--root", str(tmp_path), "--id", "S19", "--check", "--json"]) == 0
