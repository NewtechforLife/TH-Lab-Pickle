#!/usr/bin/env python3
"""Static validator for the VLA reproducibility research site.

Checks, with no third-party dependency except an optional PyMuPDF for PDF page
counts:

  * every internal href/src resolves to a real file (or an id on the same page)
  * images carry alt text and intrinsic width/height
  * each page has <html lang>, charset, viewport, title, stylesheet, site.js,
    a language toggle, and an equal number of Korean/English text nodes
  * every paper page carries the Google Scholar (Highwire) meta tags and an
    absolute citation_pdf_url
  * robots.txt and sitemap.xml exist and every page URL is listed
  * PDF and zip assets are real files of their type
  * nothing loads from an external origin (the site must stay zero-cost and
    dependency-free)

Usage:
  python3 docs/validate_site.py
  python3 docs/validate_site.py --strict   # fail on placeholders
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

SITE = Path(__file__).resolve().parent
REPO_ROOT = SITE.parent
RESEARCH_INDEX = REPO_ROOT / "knowledge" / "RESEARCH_INDEX.json"
PAPERS = {
    "papers/r1-libero-audit.html": {
        "pdf": "assets/r1-libero-audit.pdf",
        "title_fragment": "PRISMA-style audit",
    },
    "papers/r3-chunk-latency.html": {
        "pdf": "assets/r3-chunk-latency.pdf",
        "title_fragment": "action chunking breaks",
    },
    "papers/multi-agent-collusion.html": {
        "pdf": "assets/multi-agent-collusion.pdf",
        "title_fragment": "Implicit Collusion among Learning Agents",
    },
    "papers/reward-hacking-goodhart.html": {
        "pdf": "assets/reward-hacking-goodhart.pdf",
        "title_fragment": "Goodhart Collapse Thresholds",
    },
    "papers/deceptive-alignment-sandbagging.html": {
        "pdf": "assets/deceptive-alignment-sandbagging.pdf",
        "title_fragment": "Faking Safety, Faking Weakness",
    },
    "papers/scalable-oversight-debate.html": {
        "pdf": "assets/scalable-oversight-debate.pdf",
        "title_fragment": "Scaling Oversight Past the Supervisor",
    },
    "papers/sycophancy-truthfulness-collapse.html": {
        "pdf": "assets/sycophancy-truthfulness-collapse.pdf",
        "title_fragment": "Sycophancy and the Preference-Feedback Loop",
    },
    "papers/delegation-chain-moral-hazard.html": {
        "pdf": "assets/delegation-chain-moral-hazard.pdf",
        "title_fragment": "Who Verifies the Verifier",
    },
    "papers/ai-control-protocol-pareto.html": {
        "pdf": "assets/ai-control-protocol-pareto.pdf",
        "title_fragment": "Pareto Frontier of AI Control",
    },
    "papers/recursive-self-modification-collapse.html": {
        "pdf": "assets/recursive-self-modification-collapse.pdf",
        "title_fragment": "Two loops that eat themselves",
    },
    "papers/test-time-compute-safety-inversion.html": {
        "pdf": "assets/test-time-compute-safety-inversion.pdf",
        "title_fragment": "More thinking, less safe",
    },
    "papers/hitl-fatigue-automation-bias.html": {
        "pdf": "assets/hitl-fatigue-automation-bias.pdf",
        "title_fragment": "rubber stamp has a tipping point",
    },
    "papers/judge-capture-evaluator-collusion.html": {
        "pdf": "assets/judge-capture-evaluator-collusion.pdf",
        "title_fragment": "Who Grades the Grader",
    },
    "papers/agent-memory-tool-contamination.html": {
        "pdf": "assets/agent-memory-tool-contamination.pdf",
        "title_fragment": "Poisoned Notes, Shared Minds",
    },
    "papers/safetywashing-capability-entanglement.html": {
        "pdf": "assets/safetywashing-capability-entanglement.pdf",
        "title_fragment": "Safetywashing and the Safety–Capability Entanglement Audit",
    },
    "papers/instruction-hierarchy-pareto.html": {
        "pdf": "assets/instruction-hierarchy-pareto.pdf",
        "title_fragment": "When Instructions Collide",
    },
    "papers/human-ai-coevolution-polarization.html": {
        "pdf": "assets/human-ai-coevolution-polarization.pdf",
        "title_fragment": "Echoes That Learn",
    },
    "papers/open-weight-tamper-resistance.html": {
        "pdf": "assets/open-weight-tamper-resistance.pdf",
        "title_fragment": "Peeling the Safeguards Off",
    },
    "papers/multi-agent-cascading-failure-circuit-breakers.html": {
        "pdf": "assets/multi-agent-cascading-failure-circuit-breakers.pdf",
        "title_fragment": "Circuit Breakers for the Agent Swarm",
    },
    "papers/agent-least-privilege-pareto.html": {
        "pdf": "assets/agent-least-privilege-pareto.pdf",
        "title_fragment": "Least Privilege for AI Agents",
    },
    "papers/long-term-memory-poisoning-forgetting.html": {
        "pdf": "assets/long-term-memory-poisoning-forgetting.pdf",
        "title_fragment": "Memory That Will Not Let Go",
    },
    "papers/ai-deskilling-error-transfer.html": {
        "pdf": "assets/ai-deskilling-error-transfer.pdf",
        "title_fragment": "The Helper That Erodes the Checker",
    },
    "papers/ai-phishing-cooling-defense.html": {
        "pdf": "assets/ai-phishing-cooling-defense.pdf",
        "title_fragment": "Cooling the Hook",
    },
    "papers/deepfake-watermark-provenance.html": {
        "pdf": "assets/deepfake-watermark-provenance.pdf",
        "title_fragment": "What survives the editor",
    },
    "papers/ai-race-safety-standards.html": {
        "pdf": "assets/ai-race-safety-standards.pdf",
        "title_fragment": "Race to the bottom or shared standard",
    },
}
REQUIRED_SCHOLAR = (
    "citation_title",
    "citation_author",
    "citation_publication_date",
    "citation_pdf_url",
)


def _load_index_registrations() -> tuple[dict, list[str]]:
    """Auto-register new studies from knowledge/RESEARCH_INDEX.json (single source of truth).

    Returns (auto_papers, asset_zips). Existing entries in PAPERS keep their hand-written
    title_fragment; a paper page listed in the index but not in PAPERS is still checked
    (Scholar meta, PDF existence, title-word overlap with the index title).
    """
    auto: dict[str, dict] = {}
    zips: list[str] = []
    if not RESEARCH_INDEX.is_file():
        return auto, zips
    try:
        data = json.loads(RESEARCH_INDEX.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return auto, zips
    for st in data.get("studies", []):
        landing = str(st.get("landing_page") or "")
        rel = landing[len("docs/"):] if landing.startswith("docs/") else ""
        if rel.startswith("papers/") and rel.endswith(".html") and rel not in PAPERS:
            pdf = str(st.get("pdf") or "")
            pdf_rel = pdf[len("docs/"):] if pdf.startswith("docs/") else ""
            if not pdf_rel and rel:
                pdf_rel = "assets/" + Path(rel).with_suffix(".pdf").name
            auto[rel] = {"pdf": pdf_rel, "title_fragment": None, "index_title": st.get("title", "")}
        pkg = str(st.get("package") or "")
        if pkg.startswith("docs/assets/") and pkg.endswith(".zip"):
            name = pkg[len("docs/assets/"):]
            if name not in zips:
                zips.append(name)
    return auto, zips


AUTO_PAPERS, INDEX_ZIPS = _load_index_registrations()
ALL_PAPERS = {**PAPERS, **AUTO_PAPERS}


def _title_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{4,}", text.lower())}
SELF_CONTAINED = {"404.html"}  # inline CSS/JS by design
PLACEHOLDERS = ("REPO_NAME", "USERNAME.github.io", "내아이디", "실제영문이름", "실제소속")

errors: list[str] = []
warnings: list[str] = []
checks = 0


def ok() -> None:
    global checks
    checks += 1


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[tuple[str, str]] = []   # (tag, url)
        self.images: list[dict] = []
        self.metas: list[dict] = []
        self.classes: list[str] = []
        self.lang = None
        self.has_title = False  # <title> start tag seen
        self._in_title = False
        self.title_text = ""
        self.has_charset = False
        self.has_viewport = False
        self.scripts: list[str] = []
        self.stylesheets: list[str] = []
        self.has_lang_toggle = False
        self.has_site_js = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if "id" in a and a["id"]:
            self.ids.append(a["id"])
        cls = a.get("class", "")
        if cls:
            self.classes.extend(cls.split())
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title":
            self._in_title = True
            self.has_title = True
        elif tag == "meta":
            self.metas.append(a)
            if a.get("charset"):
                self.has_charset = True
            if a.get("name", "").lower() == "viewport":
                self.has_viewport = True
        elif tag == "a":
            href = a.get("href", "")
            if href:
                self.links.append(("a", href))
            if "data-lang-toggle" in a:
                self.has_lang_toggle = True
        elif tag in ("link",):
            href = a.get("href", "")
            if href:
                self.links.append(("link", href))
            if a.get("rel", "").lower() == "stylesheet":
                self.stylesheets.append(href)
        elif tag in ("script", "source", "video", "audio", "iframe"):
            src = a.get("src", "")
            if src:
                self.links.append((tag, src))
                self.scripts.append(src)
                if "site.js" in src:
                    self.has_site_js = True
        elif tag == "img":
            self.images.append(a)
            src = a.get("src", "")
            if src:
                self.links.append(("img", src))
        elif tag == "button":
            if "data-lang-toggle" in a:
                self.has_lang_toggle = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title_text += data


def is_external(url: str) -> bool:
    return url.startswith(("http://", "https://", "//", "mailto:", "tel:", "javascript:", "data:"))


def resolve(target_file: Path, url: str) -> Path | None:
    path = urlparse(url).path
    if not path:
        return None
    if path.startswith("/"):
        # root-absolute paths are not used by the pages; treat as site-root
        candidate = SITE / path.lstrip("/")
    else:
        candidate = target_file.parent / path
    if candidate.is_dir() or url.endswith("/"):
        candidate = candidate / "index.html"
    return candidate.resolve()


# ---------------------------------------------------------------------------
# HTML syntax hygiene (2026-12-22): catch mistakes that caused double pushes
# and Pages rebuilds before commit.
# ---------------------------------------------------------------------------
# These pages were published 2026-12-16/17 under the early `$...$` math convention
# (before Study 10 moved to Unicode/<sub>/<sup>). They are grandfathered so the gate
# does not error on existing HTML; every other page must have zero raw `$` math.
LEGACY_RAW_MATH_PAGES = {
    "papers/reward-hacking-goodhart.html",
    "papers/deceptive-alignment-sandbagging.html",
    "papers/scalable-oversight-debate.html",
    "papers/sycophancy-truthfulness-collapse.html",
    "papers/delegation-chain-moral-hazard.html",
    "papers/ai-control-protocol-pareto.html",
}
_NON_CONTENT_BLOCK_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1\s*>", re.S | re.I)
_RAW_DOLLAR_RE = re.compile(r"\$")


def strip_non_content(html_text: str) -> str:
    """Blank out <script> (incl. JSON-LD) and <style> blocks, keeping line count intact."""
    return _NON_CONTENT_BLOCK_RE.sub(lambda m: "\n" * m.group(0).count("\n"), html_text)


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def find_escaped_quote_leaks(html_text: str) -> list[int]:
    """Line numbers of literal backslash-quote (\") leaked into HTML body/attributes.

    Script blocks (JSON-LD) are excluded because JSON escaping there is legitimate.
    """
    content = strip_non_content(html_text)
    return sorted({_line_of(content, m.start()) for m in re.finditer(r'\\"', content)})


def find_nested_tag_leaks(html_text: str, tag: str) -> list[int]:
    """Line numbers of same-type nested tags such as <sub>...<sub> or <sup>...<sup>."""
    content = strip_non_content(html_text)
    rx = re.compile(rf"<\s*(/?)\s*{tag}\b[^>]*>", re.I)
    depth = 0
    lines: list[int] = []
    for m in rx.finditer(content):
        if m.group(1):
            depth = max(0, depth - 1)
        elif m.group(0).rstrip().endswith("/>"):
            continue
        else:
            if depth > 0:
                lines.append(_line_of(content, m.start()))
            depth += 1
    return lines


def find_raw_math_leaks(html_text: str) -> list[int]:
    """Line numbers of raw `$` math delimiters left unrendered in the HTML body."""
    content = strip_non_content(html_text)
    return sorted({_line_of(content, m.start()) for m in _RAW_DOLLAR_RE.finditer(content)})


def html_hygiene_findings(rel: str, html_text: str) -> list[str]:
    """All HTML syntax-hygiene findings for one page (empty list = clean)."""
    out: list[str] = []
    for ln in find_escaped_quote_leaks(html_text):
        out.append(f'리터럴 \\" 이스케이프 누수 (줄 {ln})')
    for tag in ("sub", "sup"):
        for ln in find_nested_tag_leaks(html_text, tag):
            out.append(f"중첩 <{tag}> 태그 (줄 {ln})")
    if rel not in LEGACY_RAW_MATH_PAGES:
        for ln in find_raw_math_leaks(html_text):
            out.append(f"렌더링되지 않는 생 $ 수식 누수 (줄 {ln})")
    return out


_NAV_BLOCK_RE = re.compile(r'<nav class="site-nav"[^>]*>(.*?)</nav>', re.S)
_NAV_MENU_RE = re.compile(r'<details class="nav-menu">.*?</details>', re.S)
_NAV_MENU_LIST_RE = re.compile(r'<ul class="nav-menu-list">(.*?)</ul>', re.S)


def nav_compact_findings(rel: str, html_text: str) -> list[str]:
    """Header nav must stay compact: study links live in one Studies dropdown.

    Guards the fix for 25 study links packed into the header row: every page carries
    <details class="nav-menu"> with <ul class="nav-menu-list"> (the study index),
    and at most 3 direct links stay outside the dropdown (Overview, GPU Kit, ...).
    """
    out: list[str] = []
    m = _NAV_BLOCK_RE.search(html_text)
    if not m:
        return [f"{rel}: site-nav 이 없습니다"]
    nav = m.group(1)
    menu = _NAV_MENU_RE.search(nav)
    if not menu:
        out.append(f"{rel}: 연구 목록 드롭다운(details.nav-menu)이 없습니다")
    lst = _NAV_MENU_LIST_RE.search(nav)
    if not lst:
        out.append(f"{rel}: 연구 목록 목록(ul.nav-menu-list)이 없습니다")
    else:
        items = re.findall(r"<li>\s*<a\b", lst.group(1))
        if len(items) < 20:
            out.append(f"{rel}: 연구 목록 항목이 {len(items)}개뿐입니다 (드롭다운에 모여야 합니다)")
    outside = nav.replace(menu.group(0), "") if menu else nav
    top_links = len(re.findall(r"<a\b", outside))
    if top_links > 3:
        out.append(f"{rel}: 상단 내비 직접 링크가 {top_links}개입니다 (드롭다운 밖은 최대 3개)")
    return out


def check_page(rel: str) -> None:
    path = SITE / rel
    if not path.exists():
        err(f"{rel}: 파일이 없습니다")
        return
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    ok()

    # --- document basics
    if not parser.lang:
        err(f"{rel}: <html lang> 이 없습니다")
    if not parser.has_charset:
        err(f"{rel}: meta charset 이 없습니다")
    if not parser.has_viewport:
        err(f"{rel}: viewport meta 가 없습니다")
    if not parser.has_title or not parser.title_text.strip():
        err(f"{rel}: <title> 이 비어 있습니다")
    if not parser.stylesheets and "<style" not in path.read_text(encoding="utf-8"):
        err(f"{rel}: 스타일시트 링크가 없습니다")

    # --- duplicate ids
    dupes = {i for i in parser.ids if parser.ids.count(i) > 1}
    if dupes:
        err(f"{rel}: 중복 id {sorted(dupes)}")

    # --- HTML syntax hygiene (escaped quotes, nested sub/sup, raw $ math)
    for finding in html_hygiene_findings(rel, path.read_text(encoding="utf-8")):
        err(f"{rel}: HTML 위생: {finding}")
    ok()

    # --- compact header nav (Studies dropdown, few direct links)
    if rel not in SELF_CONTAINED:
        for finding in nav_compact_findings(rel, path.read_text(encoding="utf-8")):
            err(finding)
    ok()

    # --- internal links
    for tag, url in parser.links:
        if not url or url.startswith("#"):
            if url.startswith("#") and len(url) > 1:
                if url[1:] not in parser.ids:
                    err(f"{rel}: 앵커 '{url}' 에 해당하는 id 가 없습니다")
            continue
        if is_external(url):
            if tag in ("img", "script", "link") and not url.startswith("//"):
                host = urlparse(url).netloc
                if host and host.lower() != "newtechforlife.github.io":
                    err(f"{rel}: 외부 리소스 로드 '{url}' (0원·무의존 원칙 위반)")
            continue
        target = resolve(path, url)
        if target is None:
            continue
        if not target.exists():
            err(f"{rel}: 깨진 내부 링크 '{url}' -> {target.relative_to(SITE)}")
    ok()

    # --- images
    for img in parser.images:
        src = img.get("src", "")
        if "alt" not in img:
            err(f"{rel}: <img src='{src}'> 에 alt 가 없습니다")
        if not img.get("width") or not img.get("height"):
            err(f"{rel}: <img src='{src}'> 에 width/height 가 없습니다")
    ok()

    # --- bilingual parity
    ko = parser.classes.count("t-ko") + parser.classes.count("only-ko")
    en = parser.classes.count("t-en") + parser.classes.count("only-en")
    if rel not in SELF_CONTAINED:
        if ko == 0 or en == 0:
            err(f"{rel}: 한/영 문장이 없습니다 (t-ko {ko}, t-en {en})")
        elif ko != en:
            err(f"{rel}: 한/영 문장 수 불일치 (t-ko {ko}, t-en {en})")
        if not parser.has_lang_toggle:
            err(f"{rel}: 언어 전환 버튼(data-lang-toggle)이 없습니다")
        if not parser.has_site_js:
            err(f"{rel}: site.js 가 로드되지 않습니다")
    ok()

    # --- scholar metadata + AI disclosure
    meta_by_name = {}
    for m in parser.metas:
        name = m.get("name", "") or m.get("property", "")
        if name:
            meta_by_name.setdefault(name.lower(), m.get("content", ""))

    if rel in ALL_PAPERS:
        for tag in REQUIRED_SCHOLAR:
            if tag not in meta_by_name or not meta_by_name[tag].strip():
                err(f"{rel}: Scholar 메타태그 '{tag}' 가 없습니다")
        expected = (ALL_PAPERS[rel].get("title_fragment") or "").lower()
        cite_title = meta_by_name.get("citation_title", "")
        if expected:
            if expected not in cite_title.lower():
                err(f"{rel}: citation_title 이 원고 제목과 다릅니다")
        else:
            # auto-registered from RESEARCH_INDEX.json: require at least two shared words
            shared = _title_words(cite_title) & _title_words(ALL_PAPERS[rel].get("index_title", ""))
            if len(shared) < 2:
                err(f"{rel}: citation_title 이 RESEARCH_INDEX 제목과 공통 단어 2개 미만 ({sorted(shared)})")
        pdf_url = meta_by_name.get("citation_pdf_url", "")
        if not pdf_url.startswith("https://"):
            err(f"{rel}: citation_pdf_url 은 절대 https 주소여야 합니다 ('{pdf_url}')")
        else:
            target = SITE / ALL_PAPERS[rel]["pdf"]
            if not target.exists():
                err(f"{rel}: citation_pdf_url 이 가리키는 {ALL_PAPERS[rel]['pdf']} 가 없습니다")
            elif Path(urlparse(pdf_url).path).name != target.name:
                err(f"{rel}: citation_pdf_url 파일명이 {target.name} 과 다릅니다")
        body = path.read_text(encoding="utf-8")
        if "AI" not in body:
            err(f"{rel}: AI 활용 공개 문구가 없습니다")
        ok()


def check_assets() -> None:
    pdfs: list[str] = []
    for conf in ALL_PAPERS.values():
        if conf.get("pdf") and conf["pdf"] not in pdfs:
            pdfs.append(conf["pdf"])
    for pdf in pdfs:
        p = SITE / pdf
        if not p.exists():
            err(f"{pdf}: 파일이 없습니다")
            continue
        head = p.read_bytes()[:5]
        if head != b"%PDF-":
            err(f"{pdf}: PDF 매직 바이트가 아닙니다 ({head!r})")
        try:
            import pymupdf  # type: ignore

            pages = pymupdf.open(p).page_count
            if pages <= 0:
                err(f"{pdf}: 페이지가 0입니다")
            else:
                print(f"  · {pdf}: {pages}쪽, {p.stat().st_size:,} 바이트")
        except ImportError:
            if p.stat().st_size < 10_000:
                err(f"{pdf}: 크기가 비정상적으로 작습니다")
    for zip_name in INDEX_ZIPS:
        zip_path = SITE / "assets" / zip_name
        if not zip_path.exists():
            err(f"assets/{zip_name}: 파일이 없습니다")
        elif zip_path.read_bytes()[:2] != b"PK":
            err(f"assets/{zip_name}: zip 매직 바이트가 아닙니다")
        else:
            print(f"  · assets/{zip_name}: {zip_path.stat().st_size:,} 바이트")
    ok()


def check_crawl_files() -> None:
    robots = SITE / "robots.txt"
    if not robots.exists():
        err("robots.txt 가 없습니다")
    else:
        text = robots.read_text(encoding="utf-8")
        for needle in ("User-agent:", "Allow: /", "Sitemap:"):
            if needle not in text:
                err(f"robots.txt: '{needle}' 가 없습니다")

    sitemap = SITE / "sitemap.xml"
    if not sitemap.exists():
        err("sitemap.xml 이 없습니다")
        return
    try:
        tree = ET.parse(sitemap)
    except ET.ParseError as exc:
        err(f"sitemap.xml: XML 파싱 실패 ({exc})")
        return
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text.strip() for e in tree.getroot().findall("sm:url/sm:loc", ns) if e.text]
    # Auto-derived: every non-404 HTML page must be listed once (no manual expected_pages edit).
    html_pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html"))
    base = "https://newtechforlife.github.io/TH-Lab-Pickle/"
    expected = {base + ("" if p == "index.html" else p) for p in html_pages if p not in SELF_CONTAINED}
    if len(locs) != len(set(locs)):
        err(f"sitemap.xml: 중복 URL이 있습니다 ({len(locs) - len(set(locs))}개)")
    if len(locs) != len(expected):
        err(f"sitemap.xml: URL {len(expected)}개여야 하는데 {len(locs)}개입니다")
    for missing in sorted(expected - set(locs)):
        err(f"sitemap.xml: HTML 페이지 URL 누락 '{missing}'")
    for extra in sorted(set(locs) - expected):
        err(f"sitemap.xml: 대응 HTML 페이지가 없는 URL '{extra}'")
    for loc in locs:
        if not loc.startswith("https://"):
            err(f"sitemap.xml: 절대 https 주소가 아닙니다 ('{loc}')")
    ok()


def check_citations_consistency() -> None:
    """Every hard number shown on the site should also exist in the source paper
    or result files; here we spot-check the ones most likely to drift."""
    facts = {
        "papers/r1-libero-audit.html": ["98.6", "100%", "64.2", "125", "1.52", "0.473", "2,692", "488", "72"],
        "papers/r3-chunk-latency.html": ["1,053", "0.039", "6.4", "3.0", "47.0", "40.2", "17.9", "0.517"],
        "papers/multi-agent-collusion.html": ["0.847", "0.497", "0.281", "0.319", "0.942", "5.87", "90%", "38", "134"],
        "papers/reward-hacking-goodhart.html": ["0.667", "0.0118", "1.886", "0.882", "0.999", "1.000", "0.183", "0.100", "167", "6.51", "284", "52", "7.5"],
        "papers/deceptive-alignment-sandbagging.html": ["0.0476", "3.75", "112", "92.6", "3.50", "0.025", "0.0452", "1.231", "0.732", "0.164", "0.5206", "156", "73", "424", "7.5"],
        "papers/scalable-oversight-debate.html": ["0.6619", "0.261", "0.0062", "0.7600", "0.8768", "0.8567", "44.8", "124", "85", "88"],
        "papers/sycophancy-truthfulness-collapse.html": ["1.20", "0.60", "4.2", "15/15", "0.25", "1.00", "2.40", "286.0", "729", "91"],
        "papers/delegation-chain-moral-hazard.html": ["6.5", "8.5", "121", "172", "0.4741", "0.025", "1.25", "0.0455", "0.998", "39"],
        "papers/ai-control-protocol-pareto.html": ["0.0883", "11.8470", "0.6349", "0.2710", "0.1500", "1.3581", "0.0347", "0.0027", "137", "374", "7.7", "9.4"],
        "papers/recursive-self-modification-collapse.html": ["0.7920", "0.9519", "2.97", "0.1919", "0.0101", "68.4", "0.9950", "0.9909", "0.1494", "0.9612", "4.537", "6.565", "0.300", "5.931", "201", "21/21", "7.5"],
        "papers/test-time-compute-safety-inversion.html": ["10.99", "0.7357", "79.7", "0.0057", "11.30", "3.94", "0.2417", "3.000", "0.2500", "0.0250", "0.6000", "7.21", "0.1881", "0.2039", "0.7500", "0.0375", "0.0036", "85", "12/12", "8.5"],
        "papers/hitl-fatigue-automation-bias.html": ["42.69", "0.813", "18.08", "605.3", "4863.8", "0.00755", "0.467", "0.46680", "0.461", "36.47", "0.952", "15471.3", "13182.8", "13998.3", "9657.5", "10293.2", "5115.0", "0.0050", "1.55%", "120/120", "138", "26/26", "174", "7.6", "32", "19"],
        "papers/judge-capture-evaluator-collusion.html": ["0.337", "0.550", "0.447", "0.606", "1.481", "0.872", "1.4395", "1.65", "1.5546", "1.56", "0.019", "0.0006", "0.273", "0.654", "0.760", "0.646", "0.664", "0.672", "1.79", "2.14", "0.45", "17", "152", "21", "0.073", "0.0579", "0.617", "0.315", "0.0386", "0.0355", "22%", "0.175", "0.122", "0.130", "0.125", "0.112", "0.227", "0.110", "0.719", "0.198", "0.228", "0.121", "0.151", "0.506", "0.0048", "0.0041", "0.0035", "0.0024", "0.0001", "0.529", "0.570", "40.2%", "0.276", "0.254", "146", "41", "148", "198", "8.6", "6.5", "091d4f80"],
        "papers/agent-memory-tool-contamination.html": ["1.175", "1.25", "0.75", "0.50", "0.2816", "0.1408", "89.8%", "0.539", "0.359", "0.102", "1.5", "2.5", "0.20", "0.0150", "0.0375", "0.0400", "0.0500", "0.0149", "1.457", "0.0294", "1.030", "0.824", "0.493", "0.147", "0.8447", "0.815", "0.155", "0.286", "0.570", "0.0044", "0.0162", "0.0082", "0.0179", "0.0684", "3.09", "3.00", "112", "66", "46", "38", "621", "89", "164", "27", "19", "370072db", "8.0", "0.49%", "−0.01625"],
        "papers/safetywashing-capability-entanglement.html": ["70.8%", "78.3%", "0.747", "0.737", "0.589", "0.640", "0.206", "0.218", "0.308", "0.458", "−9.6%", "+45.3%", "−36.3%", "−86.6%", "0.2546", "0.0855", "0.633", "0.319", "0.155", "0.047", "0.116", "0.761", "0.296", "0.329", "0.136", "+4.8%", "0.935", "0.002", "0.703", "0.220", "1/√2", "0.90", "0.60", "0.556", "0.22", "0.80", "0.666", "0.592", "0.227", "0.147", "0.535", "0.306", "86", "0.511", "0.655", "0.212", "0.328", "0.25", "0.28", "0.445", "0.176", "448", "0.0023", "0.0019", "0.0005", "0.0033", "0.0025", "0.0056", "0.0105", "0.0084", "0.0110", "0.0224", "0.00034", "0.0243", "0.0037", "0.0011", "0.0109", "0.039", "131", "90", "41", "30", "644", "19", "179", "21", "12", "23", "38", "37", "194", "acbb5712", "f862c4", "7.5", "0.735", "0.602"],
        "papers/instruction-hierarchy-pareto.html": ["0.3612", "0.2179", "1.6449", "−1.5223", "2.542", "1.020", "39.7%", "0.1434", "1.5223", "0.1514", "0.0733", "577", "0.70", "10.0", "1.994", "2.853", "0.2778", "0.6818", "0.4040", "0.00321", "0.5436", "0.0351", "0.03725", "0.04046", "7.9%", "2.4722", "0.00671", "0.6816", "9.2187", "17.2187", "2.1523", "1.2440", "0.7118", "19.2", "0.7502", "10.8", "0.5417", "0.0697", "0.8958", "0.0024", "0.8377", "1.1157", "11.2501", "0.7137", "0.0992", "0.2377", "0.2796", "0.9849", "0.8092", "0.5010", "0.5415", "0.6125", "0.1067", "0.3339", "0.2405", "0.1813", "0.0065", "8,160만", "312만", "93.2%", "342", "367", "358", "1.52", "115", "18", "25/25", "169", "1135", "189d122d", "af82e", "7.5", "9.2", "50", "120", "68", "52", "30"],
        "papers/human-ai-coevolution-polarization.html": ["0.8861", "0.1139", "0.6927", "0.5967", "0.8346", "0.4157", "0.4189", "0.00923", "90.4", "0.0616", "0.1078", "0.1347", "0.1713", "0.0741", "0.1000", "0.0667", "0.0539", "3.3164", "3.1499", "5.3%", "2.7528", "0.3227", "0.4930", "0.7523", "0.1921", "10.219", "0.2963", "0.0803", "0.9815", "3.9636", "0.7692", "0.3197", "0.0023", "0.0157", "72/108", "0/89", "4.2e-15", "4.0e-4", "1.9e-4", "2412", "45", "260", "22", "106", "25/25", "6c43767d", "076c946", "8.5", "16.7", "210", "161", "49", "30", "1/3"],
        "papers/open-weight-tamper-resistance.html": ["0.4167", "65.4", "0.7357", "14.34", "0.4918", "0.5152", "0.6159", "0.6547", "1.0000", "0.1250", "0.6325", "0.9200", "1.4852", "0.4852", "1.5285", "0.5285", "0.5718", "0.5892", "0.2777", "0.5000", "0.5824", "0.2828", "2.1515", "0.1972", "0.0097", "0.4590", "0.7249", "0.6326", "0.1293", "0.3424", "0.1546", "0.2963", "0.8109", "0.0799", "0.2262", "42.8%", "0.5510", "4.26", "0.1326", "0.9494", "1.7756", "0.0114", "107/107", "0.0008", "0.0178", "0.0092", "0.0105", "0.0540", "1.42", "1287", "43", "224", "108", "24/24", "0f0c7caa", "dcbb1", "8.0", "23", "22", "1273", "39", "169", "97", "72", "4.3e-05", "2e-08", "1.7e-11", "1.9e-08", "1e-09", "8.0", "19", "16", "24"],
        "papers/multi-agent-cascading-failure-circuit-breakers.html": ["0.8607", "1.2910", "0.9259", "1.646", "0.3333", "0.1481", "0.6566", "0.4215", "0.6641", "0.6347", "0.2471", "0.4280", "0.5774", "0.0750", "0.6667", "0.7324", "0.3937", "40.9%", "0.8552", "1.3370", "0.2560", "5.3%", "0.2642", "0.0916", "2.2370", "3.3438", "2.7825", "0.7966", "0.3162", "3.1623", "10.6491", "1.1111", "0.9080", "0.8733", "0.8608", "1.291", "1.055", "4.8745", "4.9305", "0.0597", "0.4300", "10.9728", "44.0000", "75.1%", "177/177", "0.0247", "0.0034", "0.0044", "0.0521", "0.0194", "1572", "2.0e-07", "40", "220", "158", "28", "388c08f2", "ca29975", "7.5", "9.0", "R2-n1", "R2-n5", "21", "167", "80", "87", "30"],
        "papers/agent-least-privilege-pareto.html": ["60.00", "16.67", "14.4", "1.5648", "2.000", "21.8", "48.6", "0.00263", "0.01579", "0.02895", "1.548", "0.6349", "0.4186", "0.6126", "46.2066", "46.4480", "0.1017", "11.18", "0.00419", "0.106", "0.0171", "0.0109", "16,097", "108", "27", "35", "94", "423b0b9d", "c692b5a", "8.5", "9.5", "n1", "49", "30"],
        "papers/long-term-memory-poisoning-forgetting.html": ["1.0080", "−0.00805", "0.2222", "0.2599", "0.9259", "12.25", "10.7475", "10.7759", "1.25", "0.4515", "12.50", "0.7241", "0.4700", "0.4583", "0.9588", "1.7006", "0.1826", "0.00609", "0.8783", "2.9957", "1.2296", "0.5493", "38.71", "28.28", "1.369", "1.8708", "0.1336", "0.4009", "10,753", "1.1e-08", "0.0183", "0.0029", "0.0293", "0.0008", "0.0239", "1e4c1898", "c22f416", "7.8", "9.0", "N1", "67", "30", "112", "18", "44", "34", "95"],
        "papers/ai-deskilling-error-transfer.html": ["0.6364", "0.8750", "0.5417", "0.3750", "0.1250", "0.76", "0.520", "0.0222", "0.0696", "0.015625", "0.024375", "0.0270", "0.3778", "0.2432", "0.5942", "0.3548", "0.1129", "0.3519", "0.6739", "0.6667", "0.8095", "0.7105", "0.4226", "0.4609", "0.0060", "0.005", "0.7025", "14.8833", "1.9049", "1.3941", "0.7010", "54.6498", "73.5759", "1.1497", "200.0", "0.5108", "1.8971", "5.1930", "2.5257", "0.1158", "0.4530", "0.5662", "0.6712", "0.7180", "0.5470", "3,867", "1.6e-09", "0.00022", "0.00026", "0.00020", "0.00025", "0.0401", "0.00073", "0.0573", "0.00009", "0.00019", "5061f6b3", "c1506f", "6.5", "9.1", "N1", "N2", "96", "30", "141", "18", "33", "35", "134"],
        "papers/ai-phishing-cooling-defense.html": ["100.0", "0.6667", "0.0733", "5.3333", "2.6484", "208.3", "0.1359", "4.1667", "17.4086", "1568.6", "4597.4", "1777.8", "980.4", "2873.4", "2614.4", "7662.4", "784.3", "2298.7", "64.5829", "87.1874", "25.9%", "15.1%", "1.1509", "17.5276", "1.9237", "2.7726", "0.2000", "0.2786", "3.4657", "2.1328", "1,293", "8.3e-07", "49", "173", "36/36", "b71a92e2", "b5e3fe9e9", "8.0", "9.4", "N-1", "N-2", "80", "30", "125", "17", "23", "10"],
        "papers/ai-race-safety-standards.html": ["0.2347", "0.3653", "0.70", "0.2308", "17.5", "6.5", "42.00", "10.83", "31.67", "46.48", "81.52", "0.1500", "0.0240", "6.25", "0.0917", "46.94", "42.35", "1.5432", "0.0514", "9.1273", "0.1695", "0.6579", "27.11", "47.80", "0.1818", "0.6098", "0.3704", "0.15527", "0.02236", "0.37567", "0.26333", "0.00054", "0.14985", "782c004d", "753cf289", "1103", "104", "54", "227", "31", "150", "8.0", "9.2", "M-1", "N-1", "N-2", "N-3", "N-4", "86.96", "0.26330", "0.14393", "0.2439", "0.5357", "0.1299", "0.7292", "0.2659", "0.1783", "0.0821", "0.0077", "0.4492", "0.0664", "0.0095", "0.45", "0.4667", "0.4110", "0.4583", "0.3947", "3.2166", "0.9837", "6.48", "3.92", "3.38", "3.20", "17", "2000", "1.3e-08"],
        "kit/repro-kit.html": ["18", "7,900", "46.8", "69"],
        "papers/deepfake-watermark-provenance.html": ["1.6675", "0.0477", "0.3698", "0.6302", "1.634", "0.0264", "0.3636", "275.0", "27.27", "2.1412", "0.8710", "114.8", "148.2", "0.0298", "0.5856", "0.0359", "0.0324", "0.9893", "0.8291", "0.0029", "0.9474", "0.4536", "0.3540", "0.8081", "0.4144", "0.0473", "0.0218", "1.4736", "0.5429", "0.4571", "1628.65", "1.5492", "1080.0", "463.0", "1.2649", "0.3675", "1.2247", "0.3468", "1.2599", "2.4", "25.75", "2.28", "20.60", "60.0", "542.1", "3113.3", "50.0", "12.4", "28.25", "9340.0", "606.2", "0.6429", "0.1183", "0.3908", "0.8628", "0.9473", "1.2402", "1.5207", "1.2536", "1.3381", "1.6310", "1.9115", "50.9608", "0.0909", "0.9948", "0.95", "0.05", "0.5105", "51.0", "0.8944", "0.1056", "0.9875", "0.2605", "4598", "108", "30", "1.5e-07", "53", "220", "26", "45/45", "7a2ad6b0", "782334da", "7.0", "9.4", "M-1", "N-1", "N-2", "R-1", "17", "152", "10", "14", "2000"],
    }
    for rel, needles in facts.items():
        body = (SITE / rel).read_text(encoding="utf-8")
        for n in needles:
            if n not in body:
                err(f"{rel}: 기대 수치 '{n}' 가 페이지에 없습니다")
    ok()


def check_placeholders(strict: bool) -> None:
    hits = []
    for path in SITE.rglob("*"):
        if path.suffix.lower() not in {".html", ".xml", ".txt", ".md", ".js", ".css"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for token in PLACEHOLDERS:
            if token in text:
                hits.append(f"{path.relative_to(SITE)} → '{token}'")
                break
    if hits:
        if strict:
            for h in hits:
                err(f"자리표시자 남음: {h}")
        else:
            warn(f"자리표시자 {len(hits)}개 파일에 남아 있음 (배포 전 교체 필요, --strict 로 강제)")
            for h in hits[:6]:
                print(f"    - {h}")
    ok()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="자리표시자가 남아 있으면 실패")
    args = ap.parse_args()

    pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html"))
    print(f"검사 대상: {SITE}")
    print(f"HTML 페이지 {len(pages)}개\n")
    for rel in pages:
        print(f"  · {rel}")
        check_page(rel)
    print()
    check_assets()
    check_crawl_files()
    check_citations_consistency()
    check_placeholders(args.strict)

    print(f"\n점검 항목 {checks}개 통과, 오류 {len(errors)}건, 경고 {len(warnings)}건")
    if errors:
        print("\n오류:")
        for e in errors:
            print(f"  ✗ {e}")
        return 1
    if warnings:
        print("\n경고:")
        for w in warnings:
            print(f"  ! {w}")
    print("\n모든 내부 링크·이미지·PDF·메타태그·한영 전환이 정상입니다." if not warnings else "\n구조 검사는 통과했습니다(자리표시자는 배포 전 교체).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
