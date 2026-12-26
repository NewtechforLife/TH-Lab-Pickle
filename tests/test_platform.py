"""Tests for the TH-Lab research platform (platform/, knowledge/, AGENTS.md)."""

from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import re
import shutil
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
normalized_hash = _load("thlab_normalized_hash", "normalized_hash.py")
empirical_checks = _load("thlab_empirical_checks", "empirical_checks.py")
figure_checks = _load("thlab_figure_checks", "figure_checks.py")


def _research_index(root: Path = ROOT) -> dict:
    return json.loads((root / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))


def _published_paper_count(root: Path = ROOT) -> int:
    """Number of papers on the site: index entries with a docs/papers page (kit excluded)."""
    data = _research_index(root)
    return sum(1 for st in data["studies"]
               if not publish_study._is_kit_entry(st) and publish_study._published_paper_rel(root, st))


def _next_study_number(data: dict) -> int:
    nums = [publish_study._study_number(st) for st in data["studies"]]
    return max((n for n in nums if n is not None), default=0) + 1


def _expected_hub_state(root: Path, data: dict) -> dict:
    """Expected hub count/list/byline text, derived from RESEARCH_INDEX + published pages."""
    published = [st for st in data["studies"]
                 if not publish_study._is_kit_entry(st) and publish_study._published_paper_rel(root, st)]
    studies = len({str(st.get("study_group") or st.get("id")) for st in published})
    strands = len(published)
    measured = [publish_study.display_label(st) for st in published if st.get("status") == "measured"]
    latest = max(str(st["updated"]) for st in published if st.get("updated"))
    return {
        "counts_ko": (f"{publish_study.ko_native_number(studies)} 연구, "
                      f"{publish_study.ko_native_number(strands)} 갈래 한눈에 보기"),
        "counts_en": (f"{publish_study.en_number_word(studies).capitalize()} studies, "
                      f"{publish_study.en_number_word(strands)} strands at a glance"),
        "list_ko": "·".join(measured) + "는 실측이 끝났고, 키트는 아직 실행 전입니다.",
        "list_en": publish_study._en_study_list(measured) + " are complete; the kit has not been run yet.",
        "byline_ko": f"최신 갱신 {latest}",
        "byline_en": f"last updated {publish_study._iso_date_en(latest)}",
    }


def _load_file(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate_site = _load_file("thlab_validate_site", ROOT / "docs" / "validate_site.py")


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


def test_html_hygiene_flags_escaped_quotes_nested_tags_and_raw_math() -> None:
    bad_quote = '<p>라벨 \\"Harm budget\\" 라고 적었습니다</p>'
    assert validate_site.find_escaped_quote_leaks(bad_quote) == [1]
    # JSON-LD / script blocks are excluded: JSON escaping there is legitimate
    script_only = ('<head><script type="application/ld+json">'
                   '{"name": "a \\"b\\" c"}</script></head><body><p>본문</p></body>')
    assert validate_site.find_escaped_quote_leaks(script_only) == []
    # attribute leaks are caught too
    assert validate_site.find_escaped_quote_leaks('<p title="\\"x\\"">t</p>') == [1]

    nested_sub = "<p>u = 0.20, x<sub>−(0.60) = 0.6566, x<sub>q</sub> = 2.00</p>"
    assert validate_site.find_nested_tag_leaks(nested_sub, "sub") == [1]
    nested_sup = "<p>e<sup>2<sup>3</sup></sup></p>"
    assert validate_site.find_nested_tag_leaks(nested_sup, "sup") == [1]
    clean = "<p>x<sub>q</sub> = 2.00, y<sup>2</sup>, a<sub>b</sub><sup>c</sup></p>"
    assert validate_site.find_nested_tag_leaks(clean, "sub") == []
    assert validate_site.find_nested_tag_leaks(clean, "sup") == []

    raw_math = "<p>값은 $x^* = 1$ 이고 $\\alpha$ 입니다</p>"
    assert validate_site.find_raw_math_leaks(raw_math) == [1]
    assert validate_site.find_raw_math_leaks("<p>정상 본문 100%</p>") == []
    # script content does not count as a raw-$ leak
    assert validate_site.find_raw_math_leaks('<script>var s = "$";</script><p>ok</p>') == []
    # legacy pages (early `$...$` convention) are exempt; new pages are not
    legacy = "papers/ai-control-protocol-pareto.html"
    assert validate_site.html_hygiene_findings(legacy, raw_math) == []
    assert validate_site.html_hygiene_findings("papers/new-study.html", raw_math)
    # escaped-quote and nested-tag findings are never exempt
    assert validate_site.html_hygiene_findings(legacy, bad_quote)
    assert validate_site.html_hygiene_findings("papers/new-study.html", nested_sub)


def test_deployed_site_html_hygiene_is_clean() -> None:
    docs = ROOT / "docs"
    pages = sorted(docs.rglob("*.html"))
    assert pages
    for page in pages:
        rel = page.relative_to(docs).as_posix()
        findings = validate_site.html_hygiene_findings(rel, page.read_text(encoding="utf-8"))
        assert findings == [], (rel, findings)


def test_site_header_nav_is_compact_on_all_pages() -> None:
    """Compact header (2026-12-23): study links sit in one Studies dropdown, and every
    dropdown on every page carries the full published study list (count derived from
    RESEARCH_INDEX.json + existing docs/papers pages, never hardcoded)."""
    docs = ROOT / "docs"
    pages = sorted(docs.rglob("*.html"))
    n_papers = _published_paper_count()
    assert n_papers >= 2
    checked = 0
    for page in pages:
        rel = page.relative_to(docs).as_posix()
        if rel in validate_site.SELF_CONTAINED:
            continue
        text = page.read_text(encoding="utf-8")
        assert validate_site.nav_compact_findings(rel, text) == [], rel
        menu = re.search(r'<ul class="nav-menu-list">(.*?)</ul>', text, re.S).group(1)
        assert len(re.findall(r"<li>\s*<a\b", menu)) == n_papers, rel
        checked += 1
    assert checked >= n_papers, checked
    # the gate catches the old packed-row nav
    flat = '<nav class="site-nav">' + '<a href="x.html">x</a>' * 25 + "</nav>"
    findings = validate_site.nav_compact_findings("papers/old.html", flat)
    assert any("드롭다운" in f for f in findings), findings


# --------------------------------------------------------------------------
# new_study CLI / skeleton
# --------------------------------------------------------------------------

def test_create_study_skeleton(tmp_path: Path) -> None:
    dest = new_study.create_study(tmp_path, "demo-study", "Demo study",
                                  "Does the demo study work?", month="2027-01")
    assert dest == (tmp_path / "studies" / "2027-01-demo-study")
    for rel in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md",
                "src/check_numbers.py", "src/verify_theory.py", "src/code_hash.py",
                "src/empirical_checks.py", "src/figure_checks.py",
                "tests/test_skeleton.py", "tests/test_semantic_pins.py",
                "tests/test_code_hash.py", "tests/test_empirical_checks.py"):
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
    # the verify_theory template carries the comparative-statics / boundary helpers
    vt = (dest / "src" / "verify_theory.py").read_text(encoding="utf-8")
    assert "def check_param_signs" in vt and "def both_sides" in vt
    vt_run = subprocess.run([sys.executable, "src/verify_theory.py"],
                            cwd=str(dest), capture_output=True, text=True, timeout=60)
    assert vt_run.returncode != 0 and "NOT IMPLEMENTED" in vt_run.stdout
    # the AST-normalized code-hash helper ships with the skeleton and runs from the CLI
    ch = (dest / "src" / "code_hash.py").read_text(encoding="utf-8")
    assert "def normalized_code_sha256" in ch and "def bundle_sha256" in ch
    ch_run = subprocess.run([sys.executable, "src/code_hash.py", "src/verify_theory.py"],
                            cwd=str(dest), capture_output=True, text=True, timeout=60)
    assert ch_run.returncode == 0
    assert len(json.loads(ch_run.stdout)["code_sha256"]) == 64
    # the shared empirical pre-gate helpers (G5-G10) ship as a study-local copy
    plt = Path(__file__).resolve().parent.parent / "platform" / "empirical_checks.py"
    assert (dest / "src" / "empirical_checks.py").read_bytes() == plt.read_bytes()
    figp = Path(__file__).resolve().parent.parent / "platform" / "figure_checks.py"
    assert (dest / "src" / "figure_checks.py").read_bytes() == figp.read_bytes()
    cn = (dest / "src" / "check_numbers.py").read_text(encoding="utf-8")
    for needle in ("import empirical_checks as ec", "def check_falsy_zero",
                   "def check_causal_language_en", "def check_korean_decimals", "G5_falsy_zero"):
        assert needle in cn, needle


def test_skeleton_semantic_pin_hooks_ship_by_default(tmp_path: Path) -> None:
    """Default semantic pins (2026-12-24): the scaffold carries the Study 26-27 pin
    hooks (P1 derived-only recompute, P2 direction/inequality finite-difference pin
    with a negative control, P3 required document tokens) and its own tests pass."""
    dest = new_study.create_study(tmp_path, "pin-demo", "Pin demo", month="2027-06")
    cn_src = (dest / "src" / "check_numbers.py").read_text(encoding="utf-8")
    vt_src = (dest / "src" / "verify_theory.py").read_text(encoding="utf-8")
    pin_src = (dest / "tests" / "test_semantic_pins.py").read_text(encoding="utf-8")
    for needle in ("def check_derived_macros", "def check_required_document_tokens",
                   "REQUIRED_DOC_TOKENS"):
        assert needle in cn_src, needle
    for needle in ("def check_direction_phrase", "def negative_control_directions",
                   "def pin_literal_with_negative_control"):
        assert needle in vt_src, needle
    assert "SKELETON_MONTH = \"2027-06\"" in pin_src
    assert "def test_p1_" in pin_src and "def test_p2_" in pin_src and "def test_p3_" in pin_src
    checklist = (dest / "AUDIT_CHECKLIST.md").read_text(encoding="utf-8")
    assert "Semantic pins" in checklist and "check_derived_macros" in checklist
    # hook behaviour, executed straight from the generated modules
    ns: dict = {"__name__": "thlab_pin_hooks",
                "__file__": str(dest / "src" / "check_numbers.py")}
    exec(cn_src, ns)  # noqa: S102 - trusted in-repo template string
    exec(vt_src, ns)
    assert ns["check_derived_macros"]({"A": "7.0000"}, {"A": 7.0}) == []
    assert ns["check_derived_macros"]({"A": "7.5000"}, {"A": 7.0}) != []
    assert ns["check_derived_macros"]({}, {"A": 7.0}) != []
    f = lambda x: x[0] * x[1] ** 2
    assert ns["check_direction_phrase"](f, [2.0, 3.0], ["a", "b"], {"a": 1, "b": 1}) == {"a": 1, "b": 1}
    try:  # a wrong direction must fail
        ns["check_direction_phrase"](f, [2.0, 3.0], ["a", "b"], {"a": 1, "b": -1})
    except AssertionError:
        pass
    else:
        raise AssertionError("a wrong direction must fail the finite-difference pin")
    try:  # an omitted parameter must fail (Study 20 M1)
        ns["check_direction_phrase"](f, [2.0, 3.0], ["a", "b"], {"a": 1})
    except AssertionError as exc:
        assert "missing" in str(exc)
    else:
        raise AssertionError("an omitted direction parameter must fail")
    assert ns["negative_control_directions"](f, [2.0, 3.0], ["a", "b"], {"a": 1, "b": 1}) is True
    assert ns["pin_literal_with_negative_control"]("x rises in a", "x rises in a", "rises", "falls") is True
    try:  # a phrase that occurs twice is not a pin
        ns["pin_literal_with_negative_control"]("x < y and x < y", "x < y", "<", ">")
    except AssertionError:
        pass
    else:
        raise AssertionError("a duplicated pinned phrase must fail")
    assert ns["check_required_document_tokens"]({"README.md": "값 0.1684"}, {"README.md": ["0.1684"]}) == []
    assert ns["check_required_document_tokens"]({"README.md": "값 1.1684"}, {"README.md": ["0.1684"]}) != []
    assert ns["check_required_document_tokens"]({"manuscript_kr.md": "값 없음"},
                                                {"manuscript_kr.md": ["0.1684"]}) != []
    # the generated skeleton (including tests/test_semantic_pins.py) passes pytest
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=str(dest),
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr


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


def test_verify_theory_template_helpers_enforce_coverage_and_boundaries() -> None:
    ns: dict = {"__name__": "thlab_verify_theory_template"}
    exec(new_study.VERIFY_THEORY_STUB, ns)  # noqa: S102 - trusted in-repo template string
    check_param_signs = ns["check_param_signs"]
    both_sides = ns["both_sides"]
    f = lambda x: 2.0 * x[0] - 0.5 * x[1]  # d/dx0 = +2, d/dx1 = -0.5
    check_param_signs(f, [1.0, 1.0], ["a", "b"], {"a": 1, "b": -1})
    try:  # omitting a proposition parameter must fail
        check_param_signs(f, [1.0, 1.0], ["a", "b"], {"a": 1})
    except AssertionError as exc:
        assert "missing parameters" in str(exc)
    else:
        raise AssertionError("omitting a proposition parameter must fail")
    try:  # wrong sign must fail
        check_param_signs(f, [1.0, 1.0], ["a", "b"], {"a": 1, "b": 1})
    except AssertionError:
        pass
    else:
        raise AssertionError("wrong sign must fail")
    pts = both_sides(lambda d: [10.0 + d, 0.5], eps=0.05)
    assert pts[0][0] > 0 and pts[0][1][0] >= 10.0  # h >= v side
    assert pts[1][0] < 0 and pts[1][1][0] < 10.0  # h < v side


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
                                            "G3_figures", "G4_privacy_paths",
                                            "G5_falsy_zero", "G6_causal_lint_en",
                                            "G7_kr_decimal_pool", "G8_bound_p_tex",
                                            "G9_readme_direction", "G10_index_hash_sync"}
    assert data["static_pregate_findings"] == 0
    (dest / "tests" / "test_bad.py").write_text("def test_x():\n    assert 1 == 1 or True\n", encoding="utf-8")
    (dest / "README.md").write_text((dest / "README.md").read_text(encoding="utf-8")
                                     + "\nleak: " + "/work" + "space/x\n", encoding="utf-8")
    # G5 fires on a Study 30 M1-type falsy zero test in src/
    (dest / "src" / "bad_loader.py").write_text(
        'def f(rows):\n    for r in rows:\n        if not r.get("value"):\n            continue\n',
        encoding="utf-8")
    proc = subprocess.run([sys.executable, "src/check_numbers.py"], cwd=str(dest),
                          capture_output=True, text=True, timeout=60)
    data = json.loads(proc.stdout)
    assert data["static_pregate"]["G1_vacuous_tests"]
    assert data["static_pregate"]["G4_privacy_paths"]
    assert data["static_pregate"]["G5_falsy_zero"]
    assert "bad_loader.py" in data["static_pregate"]["G5_falsy_zero"][0]


# --------------------------------------------------------------------------
# shared empirical pre-gate helpers (2026-12-25)
# --------------------------------------------------------------------------

def test_empirical_falsy_zero_gate_positive_and_negative_controls() -> None:
    m1 = 'for r in rows:\n    if not iso or not r.get("value"):\n        continue\n'
    hits = empirical_checks.find_falsy_zero_risks(m1, "m1.py")
    assert hits and "dict-get" in hits[0] and ":2:" in hits[0]
    # truthy test and `or` fallback on a numeric record field
    assert empirical_checks.find_falsy_zero_risks('if r.get("value"):\n    rows.append(r)\n')
    assert empirical_checks.find_falsy_zero_risks('v = rec.get("value") or None\n')
    assert empirical_checks.find_falsy_zero_risks('for r in rows:\n    if not amount:\n        continue\n')
    # negative controls (safe shapes must stay silent)
    safe = [
        'for r in rows:\n    if not iso or r.get("value") is None:\n        continue\n',
        'if not names:\n    return []\n',
        'if not (a and b):\n    return\n',
        'if count == 0:\n    continue\n',
        'if ok:\n    pass\n',
        'label = value or ""\n',
        'v = r.get("value") or 0.0\n',
        'return v / total if total else float("nan")\n',
        'if not rows:\n    return []\n',
    ]
    for src in safe:
        assert empirical_checks.find_falsy_zero_risks(src) == [], src
    # a syntax error is surfaced, never swallowed
    try:
        empirical_checks.find_falsy_zero_risks("def broken(:\n")
    except SyntaxError:
        pass
    else:
        raise AssertionError("a syntax error must not be ignored silently")


def test_empirical_causal_lint_negation_is_prefix_scoped_l222() -> None:
    # L-222 positive control: the pre-fix sentence must now be flagged
    l222 = ("Fewer births today raise dependency with a lag of decades that a "
            "cross-section cannot capture.")
    hits = empirical_checks.causal_lint_en(l222)
    assert hits and "raise dependency" in hits[0][0]
    assert empirical_checks.causal_lint_en(
        "Higher old-age dependency raises current health spending by 1.88 pp.")
    # a later clause's negation does not exempt; clauses split at "but"
    assert empirical_checks.causal_lint_en("Interest raises spending, but the pattern is not causal.")
    # a later "cannot" in the SAME clause does not exempt either (prefix scope)
    assert empirical_checks.causal_lint_en(
        "The estimates raise spending, which the authors cannot explain.")
    # qualified sentences before the verb pass
    assert empirical_checks.causal_lint_en(
        "The estimates do not raise dependency in this specification.") == []
    assert empirical_checks.causal_lint_en(
        "Growth does not increase health spending in the bivariate model.") == []
    # pure association wording and comparative adjectives pass
    assert empirical_checks.causal_lint_en(
        "Higher debt is associated with lower health spending.") == []
    assert empirical_checks.causal_lint_en(
        "External service is associated with 1.88 pp lower real GDP growth.") == []
    # Korean keeps clause scope (qualifier after the verb)
    assert empirical_checks.causal_lint_kr("노령화는 의료 지출을 높인다.")
    assert empirical_checks.causal_lint_kr("노령화가 의료 지출을 높인다는 증거는 없다.") == []
    # latex_prose_for_lint removes comments/tables/citations/control words
    tex = ("\\begin{document}\nText do not raise debt. % note: raises spending\n"
           "\\begin{table}\\caption{It raises health spending}\\end{table}\n"
           "\\cite[p.~1]{x} \\macroLongName{}\n\\end{document}")
    prose = empirical_checks.latex_prose_for_lint(tex)
    assert "raises spending" not in prose and "raises health spending" not in prose
    assert empirical_checks.causal_lint_en(prose) == []


def test_empirical_decimal_pool_kr_manuscript_check() -> None:
    results = {"estimate": 0.1234, "ci": [-0.5678, 0.9], "share": 0.25}
    pool = empirical_checks.build_decimal_pool(results)
    ok = "추정값 0.1234 [-0.5678, 0.9000], 비율 12.34%, 25.00%."
    assert empirical_checks.check_manuscript_kr_decimals(ok, pool=pool) == []
    assert empirical_checks.check_manuscript_kr_decimals(ok, results) == []
    bad = empirical_checks.check_manuscript_kr_decimals("추정값 0.1234, 다른 값 0.9999.", pool=pool)
    assert bad and "0.9999" in bad[0] and "manuscript_kr.md" in bad[0]
    assert empirical_checks.find_decimals_outside_pool("값 0.1234", pool=pool) == []
    # a token cannot hide inside a larger number: 7.25 is not satisfied by 17.25
    assert empirical_checks.check_manuscript_kr_decimals("감소율 17.25%", pool={"7.25"}) != []
    assert empirical_checks.check_manuscript_kr_decimals("감소율 7.25%", pool={"7.25"}) == []


def test_empirical_gates_have_no_false_positives_on_existing_studies() -> None:
    """The G5/G6 helpers must stay silent on the existing (already audited) studies."""
    assert empirical_checks.scan_falsy_zero_tree(ROOT / "studies") == []
    assert empirical_checks.scan_falsy_zero_tree(PLATFORM) == []
    tex_files = sorted((ROOT / "studies").glob("*/paper/main.tex")) + sorted(
        (ROOT / "studies").glob("*/latex/main.tex"))
    assert tex_files
    for tex in tex_files:
        prose = empirical_checks.latex_prose_for_lint(tex.read_text(encoding="utf-8"))
        assert empirical_checks.causal_lint_en(prose) == [], tex
    # G7 on a finished study's Korean manuscript: every decimal comes from its results JSON
    st = ROOT / "studies" / "2026-12-global-aging-fiscal-sustainability"
    pool: set[str] = set()
    for jp in sorted((st / "results").glob("*.json")):
        pool |= empirical_checks.build_decimal_pool(json.loads(jp.read_text(encoding="utf-8")))
    assert empirical_checks.find_decimals_outside_pool(
        (st / "manuscript_kr.md").read_text(encoding="utf-8"), pool=pool) == []


def test_skeleton_empirical_gates_ship_by_default(tmp_path: Path) -> None:
    """The scaffold wires the G5-G7 helpers into check_numbers.py and ships their tests."""
    dest = new_study.create_study(tmp_path, "emp-demo", "Empirical demo", month="2027-07")
    emp = (dest / "src" / "empirical_checks.py").read_text(encoding="utf-8")
    for needle in ("def find_falsy_zero_risks", "def causal_lint_en", "def negation_exempts_en",
                   "def build_decimal_pool", "def check_manuscript_kr_decimals"):
        assert needle in emp, needle
    t = (dest / "tests" / "test_empirical_checks.py").read_text(encoding="utf-8")
    assert "def test_g5_" in t and "def test_g6_" in t and "def test_g7_" in t
    checklist = (dest / "AUDIT_CHECKLIST.md").read_text(encoding="utf-8")
    assert "G5" in checklist and "find_falsy_zero_risks" in checklist
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"],
                          cwd=str(dest), capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr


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


def _paper_page_path(root: Path, st: dict) -> Path | None:
    """Path of the published paper page for an index entry, or None when not yet published."""
    landing = str(st.get("landing_page") or "")
    if landing.startswith("docs/"):
        cand = root / landing
        if cand.is_file():
            return cand
    folder_name = Path(str(st.get("folder", "")).rstrip("/")).name
    slug = re.sub(r"^\d{4}-\d{2}-", "", folder_name)
    for rel in (f"docs/papers/{slug}.html", f"docs/kit/{slug}.html"):
        cand = root / rel
        if cand.is_file():
            return cand
    return None


def test_publish_study_all_entries_up_to_date() -> None:
    data = publish_study.load_index(ROOT)
    checked = 0
    for st in data["studies"]:
        # A locally complete study registered in RESEARCH_INDEX.json before its paper page
        # exists has nothing to sync yet: only published studies are checked for up_to_date.
        if _paper_page_path(ROOT, st) is None:
            continue
        plan = publish_study.plan_publish(ROOT, st)
        assert plan["ok"], (st["id"], plan["errors"])
        assert plan["changes"] == [], (st["id"], plan["changes"])
        checked += 1
    expected = sum(1 for st in data["studies"] if _paper_page_path(ROOT, st) is not None)
    assert checked == expected and checked >= _published_paper_count(), (checked, expected)


def test_unpublished_study_is_skipped_by_the_up_to_date_check(tmp_path: Path) -> None:
    (tmp_path / "docs" / "papers").mkdir(parents=True)
    published = {"id": "S1", "folder": "studies/2026-12-demo", "landing_page": "docs/papers/demo.html"}
    local_only = {"id": "S2", "folder": "studies/2026-12-local-only",
                  "landing_page": "studies/2026-12-local-only/README.md"}
    (tmp_path / "docs" / "papers" / "demo.html").write_text("<html></html>", encoding="utf-8")
    assert _paper_page_path(tmp_path, published) is not None
    assert _paper_page_path(tmp_path, local_only) is None
    (tmp_path / "docs" / "papers" / "local-only.html").write_text("<html></html>", encoding="utf-8")
    assert _paper_page_path(tmp_path, local_only) is not None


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


def test_publish_study_inserts_nav_item_into_studies_dropdown(tmp_path: Path) -> None:
    """New studies go into <ul class="nav-menu-list"> on every page carrying the
    dropdown (index, other papers, the new paper), with per-page relative hrefs."""
    entry = _mini_site(tmp_path)
    docs = tmp_path / "docs"

    def page_html(rel: str, items: str, extra: str = "") -> str:
        up = "../" if rel.startswith("papers/") else ""
        return (
            '<!doctype html><html lang="ko"><body>'
            f'<nav class="site-nav"><a href="{up}index.html">Overview</a>'
            '<details class="nav-menu"><summary>Studies</summary>'
            f'<ul class="nav-menu-list">\n{items}\n</ul></details>'
            f'<a href="{up}kit/repro-kit.html">Kit</a></nav>'
            f'{extra}'
            '<a href="../assets/demo_package.zip">zip</a></body></html>'
        )

    hub_extra = (
        '<ul class="card-grid">\n<li class="card">\n  <span class="card-tag">Kit</span>\n'
        '  <a class="card-link" href="kit/repro-kit.html">Read the kit</a>\n</li>\n</ul>\n'
        '<ul class="stats">\n<li><span class="stat-value">0</span></li>\n</ul>\n'
        '<section id="cite"><div class="btn-row">\n'
        '<a class="btn btn--ghost" href="kit/repro-kit.html">GPU kit</a>\n'
        '</div></section>\n'
        '<footer class="site-footer"><ul class="footer-links">\n'
        '<li><a href="kit/repro-kit.html">Kit</a></li>\n'
        '<li><a href="sitemap.xml">sitemap.xml</a></li>\n'
        '</ul></footer>'
    )
    (docs / "index.html").write_text(page_html(
        "index.html", '          <li><a href="papers/other-study.html">Other</a></li>', hub_extra),
        encoding="utf-8")
    (docs / "papers" / "other-study.html").write_text(page_html(
        "papers/other-study.html", '          <li><a href="other-study.html" aria-current="page">Other</a></li>'),
        encoding="utf-8")
    (docs / "papers" / "demo-study.html").write_text(page_html("papers/demo-study.html", ""),
                                                       encoding="utf-8")
    plan = publish_study.plan_publish(tmp_path, entry, nav_ko="데모", nav_en="Demo", footer_label="Demo")
    assert plan["ok"], plan["errors"]
    publish_study.apply_plan(tmp_path, plan)
    hub = (docs / "index.html").read_text(encoding="utf-8")
    other = (docs / "papers" / "other-study.html").read_text(encoding="utf-8")
    demo = (docs / "papers" / "demo-study.html").read_text(encoding="utf-8")
    assert ('<li><a href="papers/demo-study.html"><span class="nav-num">S19</span> '
            '<span class="t-ko">데모</span><span class="t-en">Demo</span></a></li>') in hub
    assert ('<li><a href="demo-study.html"><span class="nav-num">S19</span> '
            '<span class="t-ko">데모</span><span class="t-en">Demo</span></a></li>') in other
    assert ('<li><a href="demo-study.html" aria-current="page"><span class="nav-num">S19</span> '
            '<span class="t-ko">데모</span><span class="t-en">Demo</span></a></li>') in demo
    for text in (hub, other, demo):
        assert text.count("t-ko") == text.count("t-en")
    # idempotent: second run plans nothing
    plan2 = publish_study.plan_publish(tmp_path, entry, nav_ko="데모", nav_en="Demo", footer_label="Demo")
    assert plan2["ok"] and plan2["changes"] == [], plan2["changes"]


def test_publish_study_footer_insertions_keep_every_li_line_intact(tmp_path: Path) -> None:
    """Both footer links are inserted in one run; the second insertion must not use a
    stale offset and split an existing footer <li> (Study 20 release regression)."""
    entry = _mini_site(tmp_path)
    hub_path = tmp_path / "docs" / "index.html"
    hub = hub_path.read_text(encoding="utf-8")
    assert '<li><a href="sitemap.xml">sitemap.xml</a></li>\n' in hub
    hub = hub.replace(
        '<li><a href="sitemap.xml">sitemap.xml</a></li>\n',
        '<li><a href="assets/old-study.pdf">Old study PDF</a></li>\n'
        '<li><a href="sitemap.xml">sitemap.xml</a></li>\n',
    )
    hub_path.write_text(hub, encoding="utf-8")
    plan = publish_study.plan_publish(tmp_path, entry, nav_ko="데모", nav_en="Demo", footer_label="Demo")
    assert plan["ok"], plan["errors"]
    kinds = [c["kind"] for c in plan["changes"]]
    assert "index_footer" in kinds and "index_footer_pdf" in kinds, kinds
    publish_study.apply_plan(tmp_path, plan)
    text = hub_path.read_text(encoding="utf-8")
    footer = text[text.find('<footer class="site-footer">'):text.find("</footer>")]
    for line in footer.splitlines():
        if "<li>" in line:
            assert line.strip().startswith("<li>") and line.strip().endswith("</li>"), repr(line)
    assert '<li><a href="assets/old-study.pdf">Old study PDF</a></li>' in footer
    assert '<li><a href="papers/demo-study.html">Demo</a></li>' in footer
    assert '<li><a href="assets/demo-study.pdf">Demo PDF</a></li>' in footer


# --------------------------------------------------------------------------
# hub prose sync (2026-12-23)
# --------------------------------------------------------------------------

def test_hub_sync_is_up_to_date_on_live_site() -> None:
    """The published hub must plan no hub-prose edits (published count from RESEARCH_INDEX)."""
    data = publish_study.load_index(ROOT)
    checked = 0
    for st in data["studies"]:
        if publish_study._is_kit_entry(st) or not publish_study._published_paper_rel(ROOT, st):
            continue
        plan = publish_study.plan_publish(ROOT, st)
        assert plan["ok"], (st["id"], plan["errors"])
        hub_changes = [c for c in plan["changes"] if c["kind"].startswith("hub_")]
        assert hub_changes == [], (st["id"], hub_changes)
        checked += 1
    assert checked == _published_paper_count(), checked
    # an already-published study (first non-kit published id) passes the CLI --check
    first_published = next(st["id"] for st in data["studies"]
                           if not publish_study._is_kit_entry(st)
                           and publish_study._published_paper_rel(ROOT, st))
    assert publish_study.main(["--root", str(ROOT), "--id", first_published, "--check", "--json"]) == 0


def test_hub_number_words_and_particles() -> None:
    assert publish_study.ko_native_number(22) == "스물두"
    assert publish_study.ko_native_number(23) == "스물세"
    assert publish_study.ko_native_number(31) == "서른한"
    assert publish_study.en_number_word(22) == "twenty-two"
    assert publish_study.en_ordinal_word(22) == "twenty-second"
    assert publish_study.en_ordinal_word(23) == "twenty-third"
    assert publish_study.en_ordinal_word(20) == "twentieth"
    assert publish_study._ko_particle("출처 추적", "을", "를") == "을"
    assert publish_study._ko_particle("단어", "을", "를") == "를"


def _live_hub_copy(tmp_path: Path) -> tuple[Path, dict]:
    """Copy the live hub pages/index (read-only) and register the next synthetic Study N."""
    docs = tmp_path / "docs"
    (docs / "papers").mkdir(parents=True)
    shutil.copy(ROOT / "docs" / "index.html", docs / "index.html")
    shutil.copy(ROOT / "docs" / "sitemap.xml", docs / "sitemap.xml")
    for src in sorted((ROOT / "docs" / "papers").glob("*.html")):
        shutil.copy(src, docs / "papers" / src.name)
    (docs / "kit").mkdir()
    shutil.copy(ROOT / "docs" / "kit" / "repro-kit.html", docs / "kit" / "repro-kit.html")
    (tmp_path / "knowledge").mkdir()
    data = _research_index()
    n = _next_study_number(data)
    # The synthetic study is always dated one day after the newest published study, so the
    # hub byline date moves on publish on any calendar day (2026-12-26: the live hub date
    # caught up with the hardcoded "2026-12-26" and hub_byline_date stopped firing).
    latest = max(
        (str(st["updated"]) for st in data["studies"]
         if st.get("updated") and not publish_study._is_kit_entry(st)
         and publish_study._published_paper_rel(tmp_path, st)),
        default="2026-12-24",
    )
    synthetic_updated = (datetime.date.fromisoformat(latest) + datetime.timedelta(days=1)).isoformat()
    entry = {
        "id": f"S{n}", "study_group": "2026-12-demo-watermark",
        "title": "Demo watermark provenance: closed-form demo",
        "title_ko": "데모 워터마크 출처 추적",
        "folder": "studies/2026-12-demo-watermark/",
        "landing_page": "docs/papers/demo-watermark.html",
        "pdf": "studies/2026-12-demo-watermark/paper/main.pdf",
        "package": "studies/2026-12-demo-watermark/demo_package.zip",
        "question": "Does the demo watermark survive?",
        "status": "measured",
        "key_numbers": [{"label": "threshold", "value": "t* = 0.4321; more", "grade": "A"}],
        "limitations": ["demo"],
        "validation": {"measured": ["7 passed"], "not_run": [], "estimate": []},
        "open_gaps": ["demo"], "artefacts": ["studies/2026-12-demo-watermark/"],
        "updated": synthetic_updated,
    }
    data["studies"].append(entry)
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    study = tmp_path / "studies" / "2026-12-demo-watermark"
    (study / "paper").mkdir(parents=True)
    (study / "tests").mkdir()
    (study / "src").mkdir()
    (study / "README.md").write_text("# Demo\n", encoding="utf-8")
    (study / "paper" / "main.pdf").write_bytes(b"%PDF-1.4 demo")
    (study / "demo_package.zip").write_bytes(b"PK\x03\x04 demo")
    page = (
        '<!doctype html><html lang="en"><head>'
        '<meta name="citation_pdf_url" '
        'content="https://newtechforlife.github.io/TH-Lab-Pickle/assets/deepfake-watermark.pdf">'
        '</head><body><nav class="site-nav">\n<a href="../index.html">Home</a>\n</nav>'
        '<a href="../assets/demo_package.zip">zip</a><p>AI use disclosed</p></body></html>'
    )
    (docs / "papers" / "demo-watermark.html").write_text(page, encoding="utf-8")
    return tmp_path, entry


def test_hub_sync_appends_new_study_and_updates_derived_fields(tmp_path: Path) -> None:
    root, entry = _live_hub_copy(tmp_path)
    n = publish_study._study_number(entry)
    label = publish_study.display_label(entry)
    live_hub = (root / "docs" / "index.html").read_text(encoding="utf-8")
    h1_rx = re.compile(r"<h1>\s*<span class=\"t-ko\">(.*?)</span>\s*<span class=\"t-en\">(.*?)</span>", re.S)
    h1_before = h1_rx.search(live_hub).groups()
    lede_rx = re.compile(r'<p class="lede">.*?</p>', re.S)
    lede_before = lede_rx.search(live_hub).group(0)
    plan = publish_study.plan_publish(root, entry, nav_ko="워터마크", nav_en="Watermark",
                                      footer_label="Watermark",
                                      hub_topic_ko="딥페이크 워터마크 출처 추적",
                                      hub_topic_en="deepfake watermark provenance")
    assert plan["ok"], plan["errors"]
    kinds = {c["kind"] for c in plan["changes"]}
    for expected in ("hub_title", "hub_meta_description",
                     "hub_counts", "hub_study_list", "hub_byline_date"):
        assert expected in kinds, sorted(kinds)
    assert "hub_h1" not in kinds and "hub_lede" not in kinds, sorted(kinds)
    assert any(f"hub prose for {label}" in d for d in plan["drafts"]), plan["drafts"]
    publish_study.apply_plan(root, plan)
    hub = (root / "docs" / "index.html").read_text(encoding="utf-8")

    title = re.search(r"<title>(.*?)</title>", hub, re.S).group(1)
    assert title.endswith(", and deepfake watermark provenance"), title[-80:]
    og_title = re.search(r'<meta property="og:title" content="(.*?)">', hub, re.S).group(1)
    assert og_title.endswith(", and deepfake watermark provenance")
    desc = re.search(r'<meta name="description" content="(.*?)">', hub, re.S).group(1)
    assert f"a {publish_study.en_ordinal_word(n)} study on deepfake watermark provenance" in desc
    assert f"({label})." in desc
    og_desc = re.search(r'<meta property="og:description" content="(.*?)">', hub, re.S).group(1)
    assert f"({label})." in og_desc and og_desc.endswith(" Zero-cost, AI use disclosed.")
    # the hero <h1> is a short fixed lab title: a new study is never appended to it
    h1_after = h1_rx.search(hub).groups()
    assert h1_after == h1_before
    assert "딥페이크" not in h1_after[0] and "watermark" not in h1_after[1]
    assert len(h1_after[1]) < 120, h1_after[1]
    # the hero lede is a short fixed overview: a new study is never appended to it
    assert lede_rx.search(hub).group(0) == lede_before
    lede = re.search(r'<p class="lede">\s*<span class="t-ko">(.*?)</span>\s*<span class="t-en">(.*?)</span>', hub, re.S)
    assert label not in lede.group(1) and label not in lede.group(2)
    assert "딥페이크" not in lede.group(1) and "watermark" not in lede.group(2)
    assert len(lede.group(1)) < 600 and len(lede.group(2)) < 1200, (len(lede.group(1)), len(lede.group(2)))
    # derived counts / study list / byline are computed from RESEARCH_INDEX + published pages
    data_after = _research_index(root)
    exp = _expected_hub_state(root, data_after)
    assert exp["counts_ko"] in hub, (exp["counts_ko"], hub[:0])
    assert exp["counts_en"] in hub
    assert exp["list_ko"] in hub
    assert exp["list_en"] in hub
    assert exp["byline_ko"] in hub and exp["byline_en"] in hub
    assert hub.count("t-ko") == hub.count("t-en")
    # idempotent: a second publish plans nothing
    plan2 = publish_study.plan_publish(root, entry, nav_ko="워터마크", nav_en="Watermark",
                                       footer_label="Watermark",
                                       hub_topic_ko="딥페이크 워터마크 출처 추적",
                                       hub_topic_en="deepfake watermark provenance")
    assert plan2["ok"] and plan2["changes"] == [], plan2["changes"]


def test_hub_sync_never_touches_hero_h1_or_lede_even_with_several_new_studies(tmp_path: Path) -> None:
    """Regression (2026-12-24): hero h1 and lede must not accumulate study prose.

    Several uncovered studies at once still leave both the h1 and the <p class="lede">
    byte-for-byte unchanged and no longer; only the title/meta descriptions absorb them."""
    root, entry = _live_hub_copy(tmp_path)
    n1 = publish_study._study_number(entry)
    idx_path = root / "knowledge" / "RESEARCH_INDEX.json"
    data = json.loads(idx_path.read_text(encoding="utf-8"))
    entry2 = dict(entry)
    entry2.update({
        "id": f"S{n1 + 1}", "study_group": "2026-12-demo-escrow",
        "title": "Demo escrow settlement: closed-form demo",
        "title_ko": "데모 에스크로 정산",
        "folder": "studies/2026-12-demo-escrow/",
        "landing_page": "docs/papers/demo-escrow.html",
        "question": "Does the demo escrow settle?",
    })
    data["studies"].append(entry2)
    idx_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    study2 = root / "studies" / "2026-12-demo-escrow"
    (study2 / "paper").mkdir(parents=True)
    (study2 / "tests").mkdir()
    (study2 / "src").mkdir()
    (study2 / "README.md").write_text("# Demo 2\n", encoding="utf-8")
    (study2 / "paper" / "main.pdf").write_bytes(b"%PDF-1.4 demo2")
    (study2 / "demo_package.zip").write_bytes(b"PK\x03\x04 demo2")
    (root / "docs" / "papers" / "demo-escrow.html").write_text(
        '<!doctype html><html><head><meta name="citation_pdf_url" '
        'content="https://newtechforlife.github.io/TH-Lab-Pickle/assets/demo-escrow.pdf">'
        '</head><body><a href="../assets/demo_package.zip">zip</a></body></html>',
        encoding="utf-8")
    hub_path = root / "docs" / "index.html"
    before = hub_path.read_text(encoding="utf-8")
    h1_rx = re.compile(r"<h1>.*?</h1>", re.S)
    h1_before = h1_rx.search(before).group(0)
    lede_rx = re.compile(r'<p class="lede">.*?</p>', re.S)
    lede_before = lede_rx.search(before).group(0)
    text, changes, _ = publish_study.plan_hub_sync(
        before, root, data, topic_ko="데모 주제", topic_en="demo topic")
    kinds = {c["kind"] for c in changes}
    assert "hub_h1" not in kinds and "hub_lede" not in kinds, changes
    assert h1_rx.search(text).group(0) == h1_before
    # the lede is byte-for-byte unchanged and does not grow with the two new studies
    assert lede_rx.search(text).group(0) == lede_before
    assert len(lede_rx.search(text).group(0)) == len(lede_before)
    lede = re.search(r'<p class="lede">\s*<span class="t-ko">(.*?)</span>\s*<span class="t-en">(.*?)</span>', text, re.S)
    l1, l2 = f"Study {n1}", f"Study {n1 + 1}"
    assert l1 not in lede.group(1) and l2 not in lede.group(1)
    assert l1 not in lede.group(2) and l2 not in lede.group(2)
    # the two new studies are still absorbed by the title and meta descriptions
    assert "hub_title" in kinds and "hub_meta_description" in kinds, kinds
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    assert "demo escrow settlement" in title.lower()
    desc = re.search(r'<meta name="description" content="(.*?)">', text, re.S).group(1)
    assert f"({l1})." in desc and f"({l2})." in desc


def test_hub_sync_without_new_study_keeps_derived_fields_consistent(tmp_path: Path) -> None:
    """Dropping the synthetic entry again rolls counts/list/byline back to the index values."""
    root, entry = _live_hub_copy(tmp_path)
    synthetic_id = entry["id"]
    plan = publish_study.plan_publish(root, entry, hub_topic_en="deepfake watermark provenance")
    publish_study.apply_plan(root, plan)
    data = json.loads((root / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))
    exp_with = _expected_hub_state(root, data)
    data["studies"] = [st for st in data["studies"] if st["id"] != synthetic_id]
    (root / "knowledge" / "RESEARCH_INDEX.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    hub_path = root / "docs" / "index.html"
    text = hub_path.read_text(encoding="utf-8")
    # Simulate the index dropping the synthetic study while the hub still carries its count/list:
    # the derived count, list sentence and byline must roll back to the index values.
    assert exp_with["counts_ko"] in text
    new_text, changes, _ = publish_study.plan_hub_sync(text, root, data)
    kinds = {c["kind"] for c in changes}
    assert "hub_counts" in kinds and "hub_study_list" in kinds and "hub_byline_date" in kinds, kinds
    exp_without = _expected_hub_state(root, data)
    assert exp_without["counts_ko"] in new_text, exp_without["counts_ko"]
    assert exp_without["counts_en"] in new_text
    assert exp_without["list_ko"] in new_text
    assert exp_without["list_en"] in new_text
    assert exp_without["byline_ko"] in new_text
    # the fixed hero lede never receives study sentences
    lede = re.search(r'<p class="lede">\s*<span class="t-ko">(.*?)</span>\s*<span class="t-en">(.*?)</span>', new_text, re.S)
    assert synthetic_id.replace("S", "Study ") not in lede.group(1)
    assert synthetic_id.replace("S", "Study ") not in lede.group(2)
    new_text2, changes2, _ = publish_study.plan_hub_sync(text, root, data)
    assert new_text2 == new_text and len(changes2) == len(changes)


def _minimal_hub_fixture(tmp_path: Path) -> tuple[Path, dict, str]:
    """Three published studies (2027-01-02) plus one draft entry (2027-01-05, no page)."""
    docs = tmp_path / "docs"
    (docs / "papers").mkdir(parents=True)
    (tmp_path / "knowledge").mkdir()
    studies = [
        {"id": "R1", "study_group": "g1", "title": "R1 study", "title_ko": "R1 연구",
         "folder": "studies/2027-01-r1/", "landing_page": "docs/papers/r1.html",
         "status": "measured", "updated": "2027-01-02"},
        {"id": "R3", "study_group": "g1", "title": "R3 study", "title_ko": "R3 연구",
         "folder": "studies/2027-01-r3/", "landing_page": "docs/papers/r3.html",
         "status": "measured", "updated": "2027-01-02"},
        {"id": "S2", "study_group": "g2", "title": "S2 study", "title_ko": "S2 연구",
         "folder": "studies/2027-01-demo/", "landing_page": "docs/papers/demo.html",
         "status": "measured", "updated": "2027-01-02"},
        {"id": "S3", "study_group": "g3", "title": "S3 draft study", "title_ko": "S3 초안 연구",
         "folder": "studies/2027-01-draft/", "landing_page": "docs/papers/draft.html",
         "status": "draft", "updated": "2027-01-05"},
    ]
    for rel in ("r1.html", "r3.html", "demo.html"):
        (docs / "papers" / rel).write_text("<!doctype html><html><body>paper</body></html>",
                                             encoding="utf-8")
    data = {"studies": studies}
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(json.dumps(data), encoding="utf-8")
    hub = (
        "<!doctype html><html lang=\"ko\"><head><title>Lab</title>"
        "<meta name=\"description\" content=\"Two studies, three strands: R1, R3, Study 2.\"></head><body>\n"
        "<p class=\"lede\"><span class=\"t-ko\">실험실 소개</span><span class=\"t-en\">Lab overview</span></p>\n"
        "<h2><span class=\"t-ko\">두 연구, 세 갈래 한눈에 보기</span>"
        "<span class=\"t-en\">Two studies, three strands at a glance</span></h2>\n"
        "<p>R1·R3·Study 2는 실측이 끝났고, 키트는 아직 실행 전입니다. "
        "R1, R3, Study 2 are complete; the kit has not been run yet.</p>\n"
        "<p class=\"byline\">최신 갱신 2027-01-02 · last updated 2 Jan 2027</p>\n"
        "</body></html>\n"
    )
    return tmp_path, data, hub


def test_hub_byline_ignores_unpublished_draft_and_moves_on_publish(tmp_path: Path) -> None:
    """Regression (2026-12-24): a draft entry in RESEARCH_INDEX.json with no docs/ paper
    page yet must not move the live hub's byline date (the Study 27 draft broke the
    up-to-date plan of every published study); once its paper page exists, the same
    entry moves the byline to its `updated` date as before."""
    root, data, hub = _minimal_hub_fixture(tmp_path)
    draft = data["studies"][-1]
    assert publish_study._published_paper_rel(root, draft) == ""
    # draft S3 (updated 2027-01-05) is not on the site yet: the hub plans no change
    text, changes, _ = publish_study.plan_hub_sync(hub, root, data)
    assert changes == [], changes
    assert text == hub
    # publishing S3 creates docs/papers/draft.html: the byline moves to 2027-01-05
    (root / "docs" / "papers" / "draft.html").write_text(
        "<!doctype html><html><body>paper</body></html>", encoding="utf-8")
    assert publish_study._published_paper_rel(root, draft) == "papers/draft.html"
    moved, changes2, _ = publish_study.plan_hub_sync(hub, root, data)
    kinds = [c["kind"] for c in changes2]
    assert kinds.count("hub_byline_date") == 2, changes2
    assert "최신 갱신 2027-01-05" in moved and "last updated 5 Jan 2027" in moved
    # rerunning on the synced text plans nothing (idempotent)
    _, changes3, _ = publish_study.plan_hub_sync(moved, root, data)
    assert changes3 == [], changes3


# --------------------------------------------------------------------------
# AST-normalized code hash (2026-12-23)
# --------------------------------------------------------------------------

def test_normalized_code_hash_ignores_docstrings_and_comments() -> None:
    base = (
        '"""module doc"""\nX = 1  # comment\n\n'
        'def f(a):\n    """fn doc"""\n    return a + X\n\n'
        'class C:\n    """cls doc"""\n\n    def g(self):\n        """only a doc"""\n'
    )
    edited = (base.replace("module doc", "other module doc")
                  .replace("# comment", "# another comment")
                  .replace("fn doc", "changed fn doc")
                  .replace("cls doc", "changed cls doc"))
    assert edited != base
    assert normalized_hash.normalized_code_sha256(edited) == normalized_hash.normalized_code_sha256(base)
    # formatting / wrapping / quote style do not matter either
    reformatted = 'X = 1\n\ndef f(a):\n    return a + X\n\nclass C:\n    def g(self):\n        pass\n'
    assert normalized_hash.normalized_code_sha256(reformatted) == normalized_hash.normalized_code_sha256(base)


def test_normalized_code_hash_changes_on_semantic_edits() -> None:
    base = "X = 1\n\ndef f(a):\n    return a + X\n"
    for edited in (
        base.replace("X = 1", "X = 2"),
        base.replace("a + X", "a - X"),
        base.replace("def f(a)", "def f(a=1)"),
        base + "\nY = 3\n",
    ):
        assert normalized_hash.normalized_code_sha256(edited) != normalized_hash.normalized_code_sha256(base)
    # a non-docstring string literal is code, not documentation
    assert (normalized_hash.normalized_code_sha256('S = "a"\n')
            != normalized_hash.normalized_code_sha256('S = "b"\n'))
    try:
        normalized_hash.normalized_code_sha256("def broken(:\n")
    except SyntaxError:
        pass
    else:
        raise AssertionError("a syntax error must not be hashed silently")


def test_normalized_file_hash_bundle_and_cli(tmp_path: Path) -> None:
    (tmp_path / "theory.py").write_text('"""doc"""\nVALUE = 3\n', encoding="utf-8")
    (tmp_path / "macro.tex").write_text("\\newcommand{\\A}{1}\n", encoding="utf-8")
    hs = normalized_hash.code_hashes_normalized(tmp_path, ["theory.py", "macro.tex"])
    assert hs["theory.py"] == normalized_hash.normalized_code_sha256('"""doc"""\nVALUE = 3\n')
    assert hs["macro.tex"] == hashlib.sha256((tmp_path / "macro.tex").read_bytes()).hexdigest()
    blob = json.dumps(hs, sort_keys=True).encode("utf-8")
    assert normalized_hash.bundle_sha256(hs) == hashlib.sha256(blob).hexdigest()
    proc = subprocess.run([sys.executable, str(PLATFORM / "normalized_hash.py"),
                           str(tmp_path / "theory.py")], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0
    out = json.loads(proc.stdout)
    assert out["code_files"]["theory.py"] == hs["theory.py"] and len(out["code_sha256"]) == 64


# --------------------------------------------------------------------------
# audit-status wording sync gate (2026-12-23)
# --------------------------------------------------------------------------

def test_audit_status_sync_gate_detects_stale_wording(tmp_path: Path) -> None:
    idx = {"studies": [
        {"id": "S90", "folder": "studies/2026-12-verified",
         "validation": {"measured": ["second-round independent re-audit (Round 2, 2026-12-22): "
                                       "9.2/10, public release possible"]}},
        {"id": "S91", "folder": "studies/2026-12-oneaudit",
         "validation": {"measured": ["one third-party adversarial audit: 7.5/10"],
                        "not_run": ["re-audit of the revised version"]}},
    ]}
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(json.dumps(idx), encoding="utf-8")
    verified = tmp_path / "studies" / "2026-12-verified"
    one = tmp_path / "studies" / "2026-12-oneaudit"
    verified.mkdir(parents=True)
    one.mkdir(parents=True)
    stale = "제3자 독립검증은 아직 받지 않았습니다.\n"
    (verified / "manuscript_kr.md").write_text(stale, encoding="utf-8")
    res = audit_repo.check_audit_status_sync(tmp_path)
    assert res["studies"] == 1
    assert any("manuscript_kr.md" in e for e in res["errors"]), res["errors"]
    # a study with only one audit is exempt (its 're-audit not run' statement is true)
    (one / "manuscript_kr.md").write_text(stale, encoding="utf-8")
    errs = audit_repo.check_audit_status_sync(tmp_path)["errors"]
    assert not any("oneaudit" in e for e in errs), errs
    # legitimate follow-up statements, quotations and archival records pass
    (verified / "manuscript_kr.md").write_text(
        "1차·2차 독립검증은 받았고, 3차 재감사와 인간 동료심사는 아직 받지 않았습니다.\n", encoding="utf-8")
    (verified / "README.ko.md").write_text(
        "낡은 문장 “제3자 독립검증은 아직 받지 않았습니다”를 정정했다.\n", encoding="utf-8")
    (verified / "README.md").write_text(
        "A third-round re-audit of the closing revision has not been run.\n", encoding="utf-8")
    (verified / "audit_response.md").write_text(stale, encoding="utf-8")
    assert audit_repo.check_audit_status_sync(tmp_path)["errors"] == []
    # English stale wording is caught too
    (verified / "README.md").write_text("The independent audit has not been performed yet.\n",
                                       encoding="utf-8")
    assert any("README.md" in e for e in audit_repo.check_audit_status_sync(tmp_path)["errors"])


def test_audit_status_sync_gate_is_clean_on_repository() -> None:
    res = audit_repo.check_audit_status_sync(ROOT)
    assert res["errors"] == [], res["errors"][:5]
    assert res["studies"] >= 6 and res["files"] >= 20, res


# --------------------------------------------------------------------------
# --study scoped audit (2026-12-26)
# --------------------------------------------------------------------------

def _mini_study_repo(tmp_path: Path) -> Path:
    """Small repo with platform tests and two studies (alpha clean, beta leaking)."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_platform_dummy.py").write_text(
        "def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8")
    for slug, leak in (("alpha", False), ("beta", True)):
        study = tmp_path / "studies" / f"2027-01-{slug}"
        (study / "tests").mkdir(parents=True)
        (study / "README.md").write_text(f"# {slug}\n", encoding="utf-8")
        (study / "tests" / f"test_{slug}.py").write_text(
            f"def test_{slug}():\n    assert '{slug}'\n", encoding="utf-8")
        if leak:
            (study / "note.md").write_text(
                "path " + "/work" + "space/x\n", encoding="utf-8")
    return tmp_path


def test_audit_repo_study_scope_resolves_slug_and_limits_test_dirs(tmp_path: Path) -> None:
    root = _mini_study_repo(tmp_path)
    alpha = root / "studies" / "2027-01-alpha"
    assert audit_repo.resolve_study_folder(root, "2027-01-alpha") == alpha.resolve()
    assert audit_repo.resolve_study_folder(root, "alpha") == alpha.resolve()
    for bad in ("nope", "../etc"):
        try:
            audit_repo.resolve_study_folder(root, bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"unknown study {bad!r} must raise ValueError")
    # scoped discovery: platform tests + the target study only
    dirs = [p.relative_to(root).as_posix() for p in audit_repo.find_test_dirs(root, scope=alpha)]
    assert dirs == [".", "studies/2027-01-alpha"], dirs
    assert len(audit_repo.find_test_dirs(root)) == 3  # default behaviour: every study
    res = audit_repo.run_study_tests(root, timeout=120, scope=alpha)
    names = [s["suite"] for s in res["suites"]]
    assert names == [".", "studies/2027-01-alpha"], names
    assert res["errors"] == [], res["errors"]


def test_audit_repo_study_scope_privacy_scan_is_limited(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("THLAB_PRIVATE_PATTERNS", raising=False)
    root = _mini_study_repo(tmp_path)
    alpha = audit_repo.resolve_study_folder(root, "alpha")
    targets = audit_repo.scope_privacy_targets(root, alpha)
    scoped = audit_repo.scan_privacy(root, targets=targets)
    assert scoped["hits"] == [], scoped["hits"]
    full = audit_repo.scan_privacy(root)
    assert any("2027-01-beta" in h and "workspace" in h for h in full["hits"]), full["hits"]


def test_audit_repo_study_scope_cli_rejects_unknown_study(tmp_path: Path, capsys) -> None:
    assert audit_repo.main(["--root", str(tmp_path), "--study", "no-such-study"]) == 2
    assert "ERROR" in capsys.readouterr().err
    assert audit_repo.main(["--root", str(tmp_path), "--no-platform-tests"]) == 2
    assert "requires --study" in capsys.readouterr().err


def test_audit_repo_study_scope_can_drop_the_platform_suite(tmp_path: Path) -> None:
    root = _mini_study_repo(tmp_path)
    alpha = audit_repo.resolve_study_folder(root, "alpha")
    dirs = [p.relative_to(root).as_posix()
            for p in audit_repo.find_test_dirs(root, scope=alpha, include_platform=False)]
    assert dirs == ["studies/2027-01-alpha"], dirs
    res = audit_repo.run_study_tests(root, timeout=120, scope=alpha, include_platform=False)
    assert [s["suite"] for s in res["suites"]] == ["studies/2027-01-alpha"]
    assert res["errors"] == []


def test_audit_repo_study_scope_accepts_real_slugs() -> None:
    """--study accepts the folder name, the short slug and the index id of a real study."""
    expected = (ROOT / "studies" / "2026-12-global-aging-fiscal-sustainability").resolve()
    for key in ("2026-12-global-aging-fiscal-sustainability",
                "global-aging-fiscal-sustainability"):
        assert audit_repo.resolve_study_folder(ROOT, key) == expected
    s29 = next(st for st in _research_index()["studies"] if st["id"] == "S29")
    assert audit_repo.resolve_study_folder(ROOT, "S29") == (ROOT / s29["folder"].rstrip("/")).resolve()
    # the scoped test discovery keeps the platform tests but skips other studies
    scoped = [p.relative_to(ROOT).as_posix() for p in audit_repo.find_test_dirs(ROOT, scope=expected)]
    assert scoped[0] == "." and scoped[1:] == ["studies/2026-12-global-aging-fiscal-sustainability"]
    assert len(audit_repo.find_test_dirs(ROOT)) >= 30


# --------------------------------------------------------------------------
# shared empirical helpers G8-G10 (2026-12-26)
# --------------------------------------------------------------------------

def test_empirical_bound_p_tex_positive_and_negative_controls() -> None:
    hits = empirical_checks.check_bound_p_tex("value $p =< 0.001$ and $p = < 0.05$\n",
                                              "paper/main.tex")
    assert len(hits) == 2 and hits[0].startswith("paper/main.tex:1:") and "p =<" in hits[0]
    assert empirical_checks.check_bound_p_tex("value $p \\le 0.001$ and $p < 0.05$\n") == []
    # a macro name ending in p is not a p-value, and tex comments are skipped
    assert empirical_checks.check_bound_p_tex("\\SfpVal = 0.1, \\Sfp = 0.2\n") == []
    assert empirical_checks.check_bound_p_tex("% p =< old note\n", "paper/main.tex") == []
    assert empirical_checks.check_bound_p_tex("% p =< extracted\n", "main.txt") != []


def test_empirical_readme_direction_positive_and_negative_controls() -> None:
    ok_en = ("Investment is positively associated with a 0.25 pp gain; trade is "
             "negatively associated with -0.10 pp.")
    assert empirical_checks.check_readme_direction(ok_en, "README.md") == []
    assert empirical_checks.check_readme_direction(
        "The effect is positively associated with a -0.25 change.", "README.md")
    assert empirical_checks.check_readme_direction(
        "The effect is positively associated with growth.", "README.md")
    assert empirical_checks.check_readme_direction(
        "A negative growth association (+0.10) is reported.", "README.md")
    assert empirical_checks.check_readme_direction(
        "작은 음의 성장 연관(-0.003)을 보입니다.", "README.ko.md") == []
    assert empirical_checks.check_readme_direction(
        "작은 음의 성장 연관(+0.003)을 보입니다.", "README.ko.md")
    assert empirical_checks.check_readme_direction(
        "작은 음의 성장 연관을 보입니다.", "README.ko.md")
    assert empirical_checks.check_readme_direction_docs(
        {"README.md": ok_en, "README.ko.md": "양의 연관 0.12"}) == []
    # explicit lang overrides the file name
    assert empirical_checks.check_readme_direction(
        "양의 연관 +0.5", "summary.md", lang="ko") == []
    assert empirical_checks.check_readme_direction(
        "양의 연관 -0.5", "summary.md", lang="ko")
    # finished study (S32): its English and Korean README direction words stay clean
    s32 = ROOT / "studies" / "2026-12-global-trade-concentration-shocks"
    for name in ("README.md", "README.ko.md"):
        assert empirical_checks.check_readme_direction(
            (s32 / name).read_text(encoding="utf-8"), name) == []


def _fake_index_study(tmp_path: Path) -> tuple[Path, Path, dict]:
    (tmp_path / "knowledge").mkdir()
    study = tmp_path / "studies" / "2027-01-demo"
    (study / "paper").mkdir(parents=True)
    (study / "results").mkdir()
    (study / "paper" / "main.pdf").write_bytes(b"%PDF-1.4 demo")
    (study / "demo_package.zip").write_bytes(b"PK\x03\x04 demo")
    (study / "results" / "analysis_results.json").write_text('{"a": 1}', encoding="utf-8")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    pdf = sha(study / "paper" / "main.pdf")
    an = sha(study / "results" / "analysis_results.json")
    zip_sha = sha(study / "demo_package.zip")
    entry = {
        "id": "S99", "folder": "studies/2027-01-demo/",
        "pdf": "studies/2027-01-demo/paper/main.pdf",
        "package": "studies/2027-01-demo/demo_package.zip",
        "validation": {"measured": [
            f"results/analysis_results.json SHA-256 {an}",
            f"PDF SHA-256 {pdf}; ZIP SHA-256 {zip_sha} (1 entries)",
            f"분석 재실행 동일(SHA-256 {an})",
        ]},
    }
    index = tmp_path / "knowledge" / "RESEARCH_INDEX.json"
    index.write_text(json.dumps({"studies": [entry]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    return study, index, entry


def test_empirical_sync_index_hashes_compare_and_repair_safely(tmp_path: Path) -> None:
    study, index, entry = _fake_index_study(tmp_path)
    before = index.read_text(encoding="utf-8")
    res = empirical_checks.sync_index_hashes(study, index, apply=False)
    assert res["ok"] and res["entry_id"] == "S99"
    assert {k: v["status"] for k, v in res["artifacts"].items()} == {
        "pdf": "match", "zip": "match", "analysis": "match"}
    assert res["changes"] == [] and res["written"] is False
    assert index.read_text(encoding="utf-8") == before  # dry run never writes
    # a stale single-valued hash is detected and repaired, formatting preserved byte for byte
    stale = before.replace(res["artifacts"]["zip"]["sha256"], "0" * 64)
    assert stale != before
    index.write_text(stale, encoding="utf-8")
    assert empirical_checks.check_index_hashes(study, index)
    fixed = empirical_checks.sync_index_hashes(study, index, apply=True)
    assert fixed["ok"] and fixed["written"] is True
    assert len(fixed["changes"]) == 1 and fixed["changes"][0]["artifact"] == "zip"
    assert index.read_text(encoding="utf-8") == before
    assert empirical_checks.check_index_hashes(study, index) == []


def test_empirical_sync_index_hashes_refuses_conflicts_and_unbound_tokens(tmp_path: Path) -> None:
    study, index, entry = _fake_index_study(tmp_path)
    good = empirical_checks.sync_index_hashes(study, index, apply=False)["artifacts"]
    # a Korean status note that names PDF then carries the analysis hash is NOT a pdf binding
    entry["status_note"] = ("PDF 17쪽, 재실행 동일(SHA-256 " + good["analysis"]["sha256"] + ")")
    # an unbound 64-hex digest (no artifact label) is never touched
    entry["method"] = "deterministic rerun digest " + "a" * 64
    index.write_text(json.dumps({"studies": [entry]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    res = empirical_checks.sync_index_hashes(study, index, apply=False)
    assert res["artifacts"]["pdf"]["status"] == "match", res["artifacts"]["pdf"]
    assert all(h != "a" * 64 for _, h in res["artifacts"]["pdf"]["recorded"] + res["artifacts"]["zip"]["recorded"])
    # two distinct recorded hashes for the same artifact = conflict: reported, never rewritten
    entry["validation"]["measured"].append("ZIP SHA-256 " + "1" * 64)
    index.write_text(json.dumps({"studies": [entry]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    before = index.read_text(encoding="utf-8")
    conflict = empirical_checks.sync_index_hashes(study, index, apply=True)
    assert conflict["artifacts"]["zip"]["status"] == "conflict"
    assert conflict["written"] is False and conflict["errors"]
    assert index.read_text(encoding="utf-8") == before
    # a study not registered in the index is an error, never a new entry
    other = tmp_path / "studies" / "2027-01-other"
    other.mkdir(parents=True)
    missing = empirical_checks.sync_index_hashes(other, index, apply=True)
    assert missing["ok"] is False and "no RESEARCH_INDEX entry" in missing["errors"][0]
    assert index.read_text(encoding="utf-8") == before


def test_skeleton_check_numbers_runs_g8_g9_g10(tmp_path: Path) -> None:
    dest = new_study.create_study(tmp_path, "gate-demo", "Gate demo", month="2027-09")
    (dest / "paper").mkdir()
    (dest / "paper" / "main.tex").write_text("bound: $p =< 0.001$\n", encoding="utf-8")
    (dest / "README.md").write_text(
        (dest / "README.md").read_text(encoding="utf-8")
        + "\nThe effect is positively associated with a -0.25 change.\n", encoding="utf-8")
    # register the skeleton in a temp index with a stale analysis hash
    (tmp_path / "knowledge").mkdir(exist_ok=True)
    (dest / "results" / "analysis_results.json").write_text('{"a": 1}', encoding="utf-8")
    idx = {"studies": [{"id": "S98", "folder": "studies/2027-09-gate-demo/",
                        "validation": {"measured": [
                            "results/analysis_results.json SHA-256 " + "0" * 64]}}]}
    (tmp_path / "knowledge" / "RESEARCH_INDEX.json").write_text(
        json.dumps(idx, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    proc = subprocess.run([sys.executable, "src/check_numbers.py"], cwd=str(dest),
                          capture_output=True, text=True, timeout=60)
    data = json.loads(proc.stdout)
    assert data["static_pregate"]["G8_bound_p_tex"], data["static_pregate"]
    assert any("positively" in f for f in data["static_pregate"]["G9_readme_direction"])
    assert any("analysis" in f for f in data["static_pregate"]["G10_index_hash_sync"])
    # --sync-index-hashes repairs the stale single-valued hash in place
    synced = subprocess.run([sys.executable, "src/check_numbers.py", "--sync-index-hashes"],
                            cwd=str(dest), capture_output=True, text=True, timeout=60)
    assert synced.returncode == 0, synced.stdout[-500:]
    assert json.loads(synced.stdout)["written"] is True
    proc2 = subprocess.run([sys.executable, "src/check_numbers.py"], cwd=str(dest),
                           capture_output=True, text=True, timeout=60)
    assert json.loads(proc2.stdout)["static_pregate"]["G10_index_hash_sync"] == []


# --------------------------------------------------------------------------
# matplotlib figure layout pre-gates (2026-12-26)
# --------------------------------------------------------------------------

def _agg_pyplot():
    import matplotlib
    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    return plt


def test_figure_checks_legend_bar_overlap_positive_and_negative_controls() -> None:
    plt = _agg_pyplot()
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar([0, 1, 2], [10, 50, 90], label="Series")
    ax.legend(loc="lower left", frameon=False)
    hits = figure_checks.check_legend_bar_overlap(fig)
    assert hits and "overlaps bar" in hits[0] and "Series" in hits[0], hits
    assert figure_checks.figure_layout_findings(fig)
    try:
        figure_checks.assert_figure_layout(fig)
    except ValueError as exc:
        assert "figure layout gate failed" in str(exc)
    else:
        raise AssertionError("assert_figure_layout must raise on a legend over a bar")
    plt.close(fig)
    # negative control: the legend is moved below the axes with bbox_to_anchor
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar([0, 1, 2], [10, 50, 90], label="Series")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False)
    assert figure_checks.check_legend_bar_overlap(fig) == []
    assert figure_checks.figure_layout_findings(fig) == []
    plt.close(fig)
    # an inner legend is only flagged as axes-interior overlap when asked for
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.plot([0, 1, 2, 3], [0, 1, 2, 3], label="line")
    ax.legend(loc="upper left")
    assert figure_checks.check_legend_bar_overlap(fig) == []
    assert figure_checks.check_legend_bar_overlap(fig, include_axes_interior=True)
    plt.close(fig)


def test_figure_checks_bar_label_fit_and_clipped_text_controls() -> None:
    plt = _agg_pyplot()
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar([0, 1], [100.0, 0.7])
    ax.text(1, 0.35, "+0.64", ha="center", va="center")
    hits = figure_checks.check_bar_label_fit(fig)
    assert hits and "'+0.64'" in hits[0] and "does not fit" in hits[0], hits
    plt.close(fig)
    # negative control: the same label fits inside a long bar
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar([0, 1], [100.0, 90.0])
    ax.text(1, 45.0, "+0.64", ha="center", va="center")
    assert figure_checks.check_bar_label_fit(fig) == []
    plt.close(fig)
    # a label placed past a bar end that leaves the figure bbox is clipped
    fig, ax = plt.subplots(figsize=(3, 2))
    ax.barh([0, 1], [2.0, 5.0])
    ax.set_xlim(0, 5.0)
    ax.text(5.12, 1, "+5.00", va="center", ha="left")
    assert figure_checks.check_text_clipped(fig)
    plt.close(fig)
    # the same label stays inside when the axis has room
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.barh([0, 1], [2.0, 5.0])
    ax.set_xlim(0, 6.5)
    ax.text(5.12, 1, "+5.00", va="center", ha="left")
    assert figure_checks.check_text_clipped(fig) == []
    plt.close(fig)


def test_skeleton_ships_figure_checks() -> None:
    src = (PLATFORM / "figure_checks.py").read_text(encoding="utf-8")
    for needle in ("def check_legend_bar_overlap", "def check_bar_label_fit",
                   "def check_text_clipped", "def figure_layout_findings"):
        assert needle in src, needle
    checklist = new_study.AUDIT_CHECKLIST
    assert "figure_layout_findings" in checklist
