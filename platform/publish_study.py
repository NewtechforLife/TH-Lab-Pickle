#!/usr/bin/env python3
"""Publish a TH-Lab study to the static site under docs/ — one consistent CLI.

What it does for one study entry of knowledge/RESEARCH_INDEX.json:
  1. copies the study PDF, package ZIP and the figure PNGs referenced by the paper
     page into docs/assets/ (byte-compare; copies only when missing or different);
  2. adds the paper page URL to docs/sitemap.xml (when missing);
  3. updates docs/index.html and every page's header navigation:
       - hub card (only if the paper page is not yet linked as a card),
       - headline-stat draft (only if no key number is present in ul.stats),
       - nav item in the compact Studies dropdown (<ul class="nav-menu-list">) on
         every docs/**/*.html that carries it; legacy plain-link navs (no
         dropdown) still get the link on index.html and the paper page only,
       - cite-section button and footer links (paper page + PDF),
       - hub prose sync (2026-12-23): <title> / og:title, meta description /
         og:description, hero <h1> and lede (ko + en) for a study not yet named in the
         hub, plus the derived counts (studies / strands), the study-list status
         sentence and the last-updated date in the byline;
  4. validates the site (docs/validate_site.py --strict) after writing.
docs/validate_site.py registers new studies automatically from RESEARCH_INDEX.json
(PAPERS, PDF list, ZIP list and the sitemap page count are derived), so no manual
validator edit is needed.

Hub prose for a newly published study is generated from its RESEARCH_INDEX entry
(and an optional --hub-topic-ko / --hub-topic-en short phrase) as a draft and listed
for review; an entry whose label already appears in the hub description/lede is left
alone, so re-running on an unchanged site reports up_to_date with no changes.
Card, stat and nav labels that need human prose are inserted as clearly marked drafts
and listed in the report; the headline-findings summary, verification-status table
and README study list stay manual fields.

Usage:
    python3 platform/publish_study.py --id S18            # publish / sync Study 18
    python3 platform/publish_study.py --id S18 --dry-run  # show planned changes only
    python3 platform/publish_study.py --id S19 --check    # exit 1 if changes are pending
    python3 platform/publish_study.py --list              # list ids

Exit 0 = up to date (or published successfully); 1 = error or --check found pending work.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git", "node_modules"}
CARD_MARK = "<!-- publish_study:draft card -->"
STAT_MARK = "<!-- publish_study:draft stat -->"
NAV_MARK = "data-publish-draft"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_index(root: Path) -> dict:
    return json.loads((root / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))


def display_label(entry: dict) -> str:
    sid = str(entry.get("id", "")).strip()
    m = re.fullmatch(r"S(\d+)", sid)
    if m:
        return f"Study {m.group(1)}"
    if sid.upper() == "KIT":
        return "Kit"
    return sid or "Study"


def _paper_slug_from_folder(folder_name: str) -> str:
    return re.sub(r"^\d{4}-\d{2}-", "", folder_name)


def resolve_study(root: Path, entry: dict) -> dict:
    """Work out source/destination paths and check the prerequisites exist."""
    errors: list[str] = []
    folder_rel = str(entry.get("folder", "")).rstrip("/")
    folder = root / folder_rel
    if not folder.is_dir():
        return {"errors": [f"study folder missing: {folder_rel}"]}

    landing = str(entry.get("landing_page") or "")
    paper_rel = ""
    if landing.startswith("docs/"):
        paper_rel = landing[len("docs/"):]
    else:
        slug = _paper_slug_from_folder(folder.name)
        for cand in (f"papers/{slug}.html", f"kit/{slug}.html"):
            if (root / "docs" / cand).is_file():
                paper_rel = cand
                break
    paper_path = root / "docs" / paper_rel if paper_rel else None
    if paper_path is None or not paper_path.is_file():
        hint = paper_rel or f"papers/{_paper_slug_from_folder(folder.name)}.html"
        return {"errors": [f"paper page missing: docs/{hint} (write the bilingual paper page first)"]}

    page_html = paper_path.read_text(encoding="utf-8")

    # --- PDF
    pdf_url_m = re.search(r'name="citation_pdf_url"\s+content="([^"]+)"', page_html)
    if pdf_url_m:
        pdf_name = Path(pdf_url_m.group(1)).name
    elif str(entry.get("pdf") or "").startswith("docs/assets/"):
        pdf_name = Path(str(entry["pdf"])).name
    else:
        pdf_name = paper_path.with_suffix(".pdf").name
    pdf_dest = root / "docs" / "assets" / pdf_name if (pdf_url_m or entry.get("pdf") or "kit/" not in paper_rel) else None
    pdf_src = None
    if entry.get("pdf") and not str(entry["pdf"]).startswith("docs/"):
        pdf_src = root / str(entry["pdf"])
    if pdf_src is None or not pdf_src.is_file():
        for cand in (folder / "latex" / "main.pdf", folder / "paper" / "main.pdf"):
            if cand.is_file():
                pdf_src = cand
                break
    if (pdf_src is None or not pdf_src.is_file()) and (pdf_url_m or entry.get("pdf")):
        errors.append(f"PDF source missing for {entry.get('id')} (index 'pdf' or latex/main.pdf)")
    if pdf_src is None:
        pdf_dest = None

    # --- ZIP package (asset filename taken from the paper page link)
    zip_name = ""
    link_m = re.search(r'assets/([A-Za-z0-9_\-]+\.zip)', page_html)
    if link_m:
        zip_name = link_m.group(1)
    elif entry.get("package"):
        zip_name = Path(str(entry["package"])).name
    zip_src = None
    zip_dest = None
    if zip_name:
        zip_dest = root / "docs" / "assets" / zip_name
        if entry.get("package") and not str(entry["package"]).startswith("docs/"):
            zip_src = root / str(entry["package"])
        if zip_src is None or not zip_src.is_file():
            cand = folder / zip_name
            zip_src = cand if cand.is_file() else None
        if zip_src is None:
            errors.append(f"package ZIP source missing for {entry.get('id')} (index 'package' or folder/{zip_name})")

    # --- Figures referenced by the paper page
    figure_pairs: list[tuple[Path, Path]] = []
    figure_errors: list[str] = []
    fig_dirs = [d for d in (folder / "figures", folder / "paper" / "figures") if d.is_dir()]
    study_figs: list[Path] = []
    for d in fig_dirs:
        study_figs.extend(sorted(d.glob("*.png")))
    asset_figs = sorted(set(re.findall(r'assets/figures/([A-Za-z0-9_\-]+\.png)', page_html)))
    for asset_name in asset_figs:
        m = re.search(r"fig(\d+)", asset_name)
        num = m.group(1) if m else None
        cands = [f for f in study_figs if num and re.match(rf"fig{num}(?:_|-|\.)", f.name)]
        # A study keeps the same figure in figures/ and in its LaTeX folder
        # (paper/figures/ or latex/figures/, byte-identical by the G3 gate); equal-named
        # copies are one study figure, not two candidates.
        by_name: dict[str, Path] = {}
        for f in cands:
            by_name.setdefault(f.name, f)
        cands = list(by_name.values())
        if len(cands) == 1:
            figure_pairs.append((cands[0], root / "docs" / "assets" / "figures" / asset_name))
        else:
            figure_errors.append(
                f"figure mapping: assets/figures/{asset_name} matches {len(cands)} study figures "
                f"({'/'.join(c.name for c in cands) or 'none'}) — rename or add the figure before publishing"
            )

    return {
        "errors": errors + figure_errors,
        "entry": entry,
        "label": display_label(entry),
        "folder": folder,
        "paper_rel": paper_rel,
        "paper_name": paper_path.name,
        "pdf_src": pdf_src,
        "pdf_dest": pdf_dest,
        "zip_src": zip_src,
        "zip_dest": zip_dest,
        "figure_pairs": figure_pairs,
    }


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

def _rel_href(from_rel: str, to_rel: str) -> str:
    base = os.path.dirname(from_rel) or "."
    return os.path.relpath(to_rel, base).replace(os.sep, "/")


def _nav_block_span(text: str) -> tuple[int, int] | None:
    start = text.find('<nav class="site-nav"')
    if start < 0:
        return None
    end = text.find("</nav>", start)
    if end < 0:
        return None
    return start, end + len("</nav>")


def _nav_list_span(text: str) -> tuple[int, int] | None:
    start = text.find('<ul class="nav-menu-list">')
    if start < 0:
        return None
    end = text.find("</ul>", start)
    if end < 0:
        return None
    return start, end + len("</ul>")


def _insert_in_nav_list(text: str, new_item: str) -> str | None:
    span = _nav_list_span(text)
    if span is None:
        return None
    start, end = span
    close = end - len("</ul>")
    line_start = text.rfind("\n", start, close) + 1
    indent = "          "
    return text[:line_start] + indent + new_item + "\n" + text[line_start:]


def _insert_in_nav(text: str, new_link: str) -> str | None:
    span = _nav_block_span(text)
    if span is None:
        return None
    start, end = span
    block = text[start:end]
    # Insert before the GPU kit link when present, else before the language toggle.
    kit = re.search(r"\n([ \t]*)(<a href=\"[^\"]*repro-kit\.html\"[^>]*>.*?</a>)", block, re.S)
    if kit:
        indent = kit.group(1)
        pos = start + kit.start() + 1
        return text[:pos] + indent + new_link + "\n" + text[pos:]
    btn = re.search(r"\n([ \t]*)(<button[^>]*lang-toggle)", block)
    if btn:
        indent = btn.group(1)
        pos = start + btn.start() + 1
        return text[:pos] + indent + new_link + "\n" + text[pos:]
    toggle_end = block.rfind("</nav>")
    pos = start + toggle_end
    return text[:pos] + new_link + "\n" + text[pos:]


def _short_value(value: str) -> str:
    v = re.split(r"[;,]", value.strip())[0].strip()
    return v[:28]


def _first_number_token(value: str) -> str:
    for tok in re.findall(r"\d[\d,]*\.?\d*", value or ""):
        if len(tok) >= 3:
            return tok
    return ""


def build_card_draft(st: dict, label: str, paper_name: str, key_numbers: list[dict]) -> str:
    title_ko = html.escape(str(st.get("title_ko") or st.get("title") or ""))
    title_en = html.escape(str(st.get("title") or ""))
    question = html.escape(str(st.get("question") or ""))
    kn_bits = [f"{k.get('label', '')}: {_short_value(str(k.get('value', '')))}" for k in key_numbers[:2]]
    ko_summary = html.escape("; ".join(kn_bits)) if kn_bits else question
    return (
        "        <li class=\"card\">\n"
        f"          {CARD_MARK}\n"
        "          <span class=\"card-tag\">" + html.escape(label) + " · "
        "<span class=\"t-ko\">연구 요약(초안)</span><span class=\"t-en\">Research summary (draft)</span></span>\n"
        f"          <h3><span class=\"t-ko\">{title_ko}</span><span class=\"t-en\">{title_en}</span></h3>\n"
        "          <p>\n"
        f"            <span class=\"t-ko\">{ko_summary}</span>\n"
        f"            <span class=\"t-en\">{question} {'; '.join(html.escape(b) for b in kn_bits)}</span>\n"
        "          </p>\n"
        f"          <a class=\"card-link\" href=\"papers/{paper_name}\"><span class=\"t-ko\">{html.escape(label)} 상세 보기</span>"
        f"<span class=\"t-en\">Read {html.escape(label)}</span></a>\n"
        "        </li>\n"
    )


# ---------------------------------------------------------------------------
# Hub prose sync (2026-12-23) — title, meta description, hero h1 and lede,
# summary counts and the study-list status sentence of docs/index.html.
# ---------------------------------------------------------------------------

_KO_ONES = ("", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉")
_KO_TENS = ("", "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔")
_EN_ONES = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen",
)
_EN_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
_EN_ORD_SMALL = {
    "one": "first", "two": "second", "three": "third", "four": "fourth", "five": "fifth",
    "six": "sixth", "seven": "seventh", "eight": "eighth", "nine": "ninth", "ten": "tenth",
    "eleven": "eleventh", "twelve": "twelfth", "thirteen": "thirteenth",
    "fourteen": "fourteenth", "fifteen": "fifteenth", "sixteen": "sixteenth",
    "seventeen": "seventeenth", "eighteen": "eighteenth", "nineteen": "nineteenth",
}
_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

_HUB_TITLE_RE = re.compile(r"(<title>)(.*?)(</title>)", re.S)
_HUB_DESC_RE = re.compile(r'(<meta name="description" content=")(.*?)(">)', re.S)
_HUB_OG_TITLE_RE = re.compile(r'(<meta property="og:title" content=")(.*?)(">)', re.S)
_HUB_OG_DESC_RE = re.compile(r'(<meta property="og:description" content=")(.*?)(">)', re.S)
_HUB_H1_RE = re.compile(
    r'(<h1>\s*<span class="t-ko">)(.*?)(</span>\s*<span class="t-en">)(.*?)(</span>\s*</h1>)', re.S)
_HUB_LEDE_RE = re.compile(
    r'(<p class="lede">\s*<span class="t-ko">)(.*?)(</span>\s*<span class="t-en">)(.*?)(</span>\s*</p>)', re.S)
_HUB_COUNTS_RE = re.compile(
    r'(<h2><span class="t-ko">)([^<]*?)( 연구, )([^<]*?)( 갈래 한눈에 보기</span><span class="t-en">)'
    r'([A-Za-z-]+)( studies, )([a-z-]+)( strands at a glance</span></h2>)')
_HUB_LIST_KO_RE = re.compile(r"((?:R\d+|Study \d+)(?:·(?:R\d+|Study \d+))*)는 실측이 끝났고, 키트는 아직 실행 전입니다\.")
_HUB_LIST_EN_RE = re.compile(
    r"R\d+(?:, R\d+)*, Study 2(?: to Study \d+)? are complete; the kit has not been run yet\.")
_HUB_BYLINE_KO_RE = re.compile(r"(최신 갱신 )(\d{4}-\d{2}-\d{2})")
_HUB_BYLINE_EN_RE = re.compile(r"(last updated )(\d{1,2} [A-Z][a-z]{2} \d{4})")


def ko_native_number(n: int) -> str:
    """Native Korean cardinal for 1..99 (22 -> 스물두, 23 -> 스물세)."""
    if n <= 0 or n >= 100:
        return str(n)
    return _KO_TENS[n // 10] + _KO_ONES[n % 10]


def en_number_word(n: int) -> str:
    """English cardinal for 0..99 (22 -> twenty-two)."""
    if n < 0 or n >= 100:
        return str(n)
    if n < 20:
        return _EN_ONES[n]
    tens, ones = divmod(n, 10)
    return _EN_TENS[tens] + (("-" + _EN_ONES[ones]) if ones else "")


def en_ordinal_word(n: int) -> str:
    """English ordinal for 1..99 (22 -> twenty-second, 23 -> twenty-third)."""
    word = en_number_word(n)
    if word in _EN_ORD_SMALL:
        return _EN_ORD_SMALL[word]
    if "-" in word:
        tens, ones = word.split("-", 1)
        return f"{tens}-{_EN_ORD_SMALL[ones]}"
    if word.endswith("y"):
        return word[:-1] + "ieth"
    return word + "th"


def _ko_particle(word: str, with_final: str, without_final: str) -> str:
    """을/를 (or 은/는) by the final consonant of the last Hangul syllable."""
    w = word.strip().rstrip(".,;:!?)")
    if w and "가" <= w[-1] <= "힣":
        return with_final if (ord(w[-1]) - 0xAC00) % 28 else without_final
    return without_final


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:] if text else text


def _trim_phrase(text: str, limit: int = 150) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def _study_number(entry: dict) -> int | None:
    m = re.fullmatch(r"S(\d+)", str(entry.get("id", "")).strip())
    return int(m.group(1)) if m else None


def _is_kit_entry(entry: dict) -> bool:
    return (str(entry.get("id", "")).strip().upper() == "KIT"
            or str(entry.get("landing_page") or "").startswith("docs/kit/"))


def _published_paper_rel(root: Path, entry: dict) -> str:
    """docs/-relative paper page of an entry, or '' when no paper page exists yet."""
    landing = str(entry.get("landing_page") or "")
    if landing.startswith("docs/papers/"):
        rel = landing[len("docs/"):]
        if (root / "docs" / rel).is_file():
            return rel
    folder = str(entry.get("folder") or "").rstrip("/")
    if folder:
        slug = _paper_slug_from_folder(Path(folder).name)
        rel = f"papers/{slug}.html"
        if (root / "docs" / rel).is_file():
            return rel
    return ""


def _en_study_list(labels: list[str]) -> str:
    rs = [lab for lab in labels if re.fullmatch(r"R\d+", lab)]
    ns = [int(lab.split()[1]) for lab in labels if re.fullmatch(r"Study \d+", lab)]
    bits = list(rs)
    if len(ns) == 1:
        bits.append(f"Study {ns[0]}")
    elif len(ns) > 1:
        bits.append(f"Study {min(ns)} to Study {max(ns)}")
    return ", ".join(bits)


def _hub_key_bits(entry: dict, limit: int = 2) -> str:
    bits = []
    for k in (entry.get("key_numbers") or [])[:limit]:
        lab = re.sub(r"\s+", " ", str(k.get("label", ""))).strip()
        val = _trim_phrase(k.get("value", ""), 110)
        bits.append(f"{lab}: {val}" if lab else val)
    return "; ".join(bits)


def _iso_date_en(iso: str) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {_MONTHS_EN[m - 1]} {y}"


def plan_hub_sync(text: str, root: Path, data: dict, topic_ko: str = "",
                  topic_en: str = "") -> tuple[str, list[dict], list[str]]:
    """Sync the hub prose of docs/index.html with RESEARCH_INDEX.json.

    Pure text transform: returns (new_text, changes, drafts). An entry whose display
    label already appears in the meta description or the hero lede is treated as
    covered and left alone; only an entry with a published paper page that is not yet
    named in the hub gets draft sentences appended to <title>/og:title, the meta and
    og description, the hero <h1> and the lede. Derived fields (study/strand counts in
    the axes heading, the study-list status sentence and the byline last-updated date)
    are always recomputed from the index, so they stay in step with it.
    """
    changes: list[dict] = []
    drafts: list[str] = []
    entries = data.get("studies", [])
    published = [st for st in entries if not _is_kit_entry(st) and _published_paper_rel(root, st)]

    m_desc = _HUB_DESC_RE.search(text)
    m_lede = _HUB_LEDE_RE.search(text)
    hub_text_raw = ""
    if m_desc:
        hub_text_raw += html.unescape(m_desc.group(2)) + " "
    if m_lede:
        hub_text_raw += html.unescape(m_lede.group(2)) + " " + html.unescape(m_lede.group(4))

    def _covered(label: str) -> bool:
        return re.search(re.escape(label) + r"(?!\d)", hub_text_raw) is not None

    uncovered = [st for st in published if not _covered(display_label(st))]
    single = uncovered[0] if len(uncovered) == 1 else None

    title_add: list[str] = []
    desc_add: list[str] = []
    h1_ko_add: list[str] = []
    h1_en_add: list[str] = []
    lede_ko_add: list[str] = []
    lede_en_add: list[str] = []
    for st in uncovered:
        label = display_label(st)
        n = _study_number(st)
        t_en = str(topic_en if single is not None and topic_en else (st.get("title") or st.get("question") or "")).strip().rstrip(".")
        t_ko = str(topic_ko if single is not None and topic_ko else (st.get("title_ko") or st.get("title") or "")).strip().rstrip(".")
        if not t_en:
            continue
        en_ord = en_ordinal_word(n) if n else label
        ko_ord = f"{ko_native_number(n)} 번째 " if n else ""
        bits = _hub_key_bits(st)
        esc_en = html.escape(_lower_first(t_en), quote=False)
        esc_ko = html.escape(t_ko, quote=False)
        title_add.append(f", and {esc_en}")
        sentence = f" and a {en_ord} study on {html.escape(t_en, quote=True)}"
        if bits:
            sentence += f": {html.escape(bits, quote=True)}"
        sentence += f" ({html.escape(label, quote=True)})."
        desc_add.append(sentence)
        h1_ko_add.append(f", 그리고 {esc_ko}까지")
        h1_en_add.append(f", and {esc_en}")
        lede_en = f" A {en_ord} study ({label}) adds {html.escape(t_en, quote=False)}"
        lede_ko = f" {ko_ord}연구({label})는 {esc_ko}{_ko_particle(t_ko, '을', '를')} 다룹니다"
        if bits:
            lede_en += f": {html.escape(bits, quote=False)}"
            lede_ko += f": {html.escape(bits, quote=False)}"
        lede_en_add.append(lede_en + ".")
        lede_ko_add.append(lede_ko + ".")

        if single is not None:
            drafts.append(
                f"hub prose for {label} was generated from RESEARCH_INDEX — review <title>/og:title, "
                f"meta/og description, hero <h1> and lede wording (use --hub-topic-ko / --hub-topic-en "
                f"for a short topic phrase)")
        else:
            drafts.append(f"hub prose for {label} was generated from RESEARCH_INDEX — review wording")

    if title_add:
        touched = []
        for rx, tag in ((_HUB_TITLE_RE, "<title>"), (_HUB_OG_TITLE_RE, "og:title")):
            m = rx.search(text)
            if m:
                text = text[:m.start(2)] + m.group(2) + "".join(title_add) + text[m.end(2):]
                touched.append(tag)
        if touched:
            changes.append({"kind": "hub_title",
                            "detail": f"append topic for {display_label(uncovered[-1])} to {' + '.join(touched)}"})

    if desc_add:
        m = _HUB_DESC_RE.search(text)
        if m:
            text = text[:m.start(2)] + m.group(2) + "".join(desc_add) + text[m.end(2):]
            changes.append({"kind": "hub_meta_description",
                            "detail": f"append study sentence for {display_label(uncovered[-1])} to meta description"})
        m = _HUB_OG_DESC_RE.search(text)
        if m:
            content = m.group(2)
            tail = " Zero-cost, AI use disclosed."
            if content.endswith(tail):
                content = content[:-len(tail)] + "".join(desc_add) + tail
            else:
                content = content + "".join(desc_add)
            text = text[:m.start(2)] + content + text[m.end(2):]
            changes.append({"kind": "hub_meta_description",
                            "detail": f"append study sentence for {display_label(uncovered[-1])} to og:description"})

    if h1_ko_add:
        m = _HUB_H1_RE.search(text)
        if m:
            text = (text[:m.start(2)] + m.group(2) + "".join(h1_ko_add) + text[m.end(2):m.start(4)]
                    + m.group(4) + "".join(h1_en_add) + text[m.end(4):])
            changes.append({"kind": "hub_h1",
                            "detail": f"append topic clause for {display_label(uncovered[-1])} to hero <h1> (ko/en)"})

    if lede_ko_add:
        m = _HUB_LEDE_RE.search(text)
        if m:
            text = (text[:m.start(2)] + m.group(2) + "".join(lede_ko_add) + text[m.end(2):m.start(4)]
                    + m.group(4) + "".join(lede_en_add) + text[m.end(4):])
            changes.append({"kind": "hub_lede",
                            "detail": f"append study sentence for {display_label(uncovered[-1])} to hero lede (ko/en)"})

    # ---- derived counts in the axes heading (studies = study groups, strands = papers)
    if published:
        strands = len(published)
        studies = len({str(st.get("study_group") or st.get("id")) for st in published})
        m = _HUB_COUNTS_RE.search(text)
        if m:
            want_ko = (ko_native_number(studies), ko_native_number(strands))
            want_en = (en_number_word(studies).capitalize(), en_number_word(strands))
            if (m.group(2), m.group(4)) != want_ko or (m.group(6), m.group(8)) != want_en:
                new = (m.group(1) + want_ko[0] + m.group(3) + want_ko[1] + m.group(5)
                       + want_en[0] + m.group(7) + want_en[1] + m.group(9))
                text = text[:m.start()] + new + text[m.end():]
                changes.append({"kind": "hub_counts",
                                "detail": f"update hub counts to {studies} studies / {strands} strands"})

    # ---- study-list status sentence (measured entries, new ones appended)
    measured = [display_label(st) for st in entries
                if st.get("status") == "measured" and not _is_kit_entry(st)]
    if measured:
        m = _HUB_LIST_KO_RE.search(text)
        if m:
            want = "·".join(measured) + "는 실측이 끝났고, 키트는 아직 실행 전입니다."
            if m.group(0) != want:
                text = text[:m.start()] + want + text[m.end():]
                changes.append({"kind": "hub_study_list",
                                "detail": "update the study-list status sentence from RESEARCH_INDEX"})
        m = _HUB_LIST_EN_RE.search(text)
        if m:
            want = f"{_en_study_list(measured)} are complete; the kit has not been run yet."
            if m.group(0) != want:
                text = text[:m.start()] + want + text[m.end():]
                changes.append({"kind": "hub_study_list",
                                "detail": "update the English study-list status sentence from RESEARCH_INDEX"})

    # ---- byline last-updated date (max updated in the index)
    dates = [str(st.get("updated") or "") for st in entries]
    max_date = max((d for d in dates if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)), default="")
    if max_date:
        m = _HUB_BYLINE_KO_RE.search(text)
        if m and m.group(2) != max_date:
            text = text[:m.start(2)] + max_date + text[m.end(2):]
            changes.append({"kind": "hub_byline_date", "detail": f"set last-updated date to {max_date}"})
        m = _HUB_BYLINE_EN_RE.search(text)
        if m:
            want = _iso_date_en(max_date)
            if m.group(2) != want:
                text = text[:m.start(2)] + want + text[m.end(2):]
                changes.append({"kind": "hub_byline_date", "detail": f"set last-updated date to {want}"})

    return text, changes, drafts


def build_stat_draft(st: dict, label: str, key_numbers: list[dict]) -> str:
    first = key_numbers[0] if key_numbers else {"label": "key result", "value": "-"}
    value = html.escape(_short_value(str(first.get("value", "-"))))
    ko = html.escape(f"{label}: {first.get('label', '')} — {st.get('title_ko', '')}")
    en = html.escape(f"{label}: {first.get('label', '')} — {st.get('title', '')}")
    return (
        "        <li>\n"
        f"          {STAT_MARK}\n"
        f"          <span class=\"stat-value\">{value}</span>\n"
        f"          <span class=\"stat-note\"><span class=\"t-ko\">{ko}</span><span class=\"t-en\">{en}</span></span>\n"
        "        </li>\n"
    )


# ---------------------------------------------------------------------------
# Planning (pure) — returns list of change dicts and new content
# ---------------------------------------------------------------------------

def plan_publish(root: Path, entry: dict, nav_ko: str = "", nav_en: str = "",
                 footer_label: str = "", hub_topic_ko: str = "", hub_topic_en: str = "") -> dict:
    res = resolve_study(root, entry)
    if res["errors"]:
        return {"ok": False, "errors": res["errors"], "changes": [], "drafts": []}

    label = res["label"]
    paper_rel = res["paper_rel"]
    paper_name = res["paper_name"]
    key_numbers = entry.get("key_numbers") or []
    updated = str(entry.get("updated") or "")
    changes: list[dict] = []
    drafts: list[str] = []

    # ---- 1. binary assets
    asset_pairs: list[tuple[Path, Path]] = []
    if res["pdf_src"] and res["pdf_dest"]:
        asset_pairs.append((res["pdf_src"], res["pdf_dest"]))
    if res["zip_src"] and res["zip_dest"]:
        asset_pairs.append((res["zip_src"], res["zip_dest"]))
    asset_pairs.extend(res["figure_pairs"])
    binary_writes: list[tuple[Path, Path]] = []
    for src, dest in asset_pairs:
        if not dest.exists():
            changes.append({"kind": "asset_copy", "detail": f"copy {src.relative_to(root)} -> {dest.relative_to(root)}"})
            binary_writes.append((src, dest))
        elif _sha256(src) != _sha256(dest):
            changes.append({"kind": "asset_update", "detail": f"update {dest.relative_to(root)} from {src.relative_to(root)}"})
            binary_writes.append((src, dest))

    text_writes: dict[Path, str] = {}

    # ---- 2. sitemap
    index_data = load_index(root)
    site = str(index_data.get("site") or "").rstrip("/") + "/"
    sitemap_path = root / "docs" / "sitemap.xml"
    sm_text = text_writes.get(sitemap_path, sitemap_path.read_text(encoding="utf-8"))
    loc_url = site + paper_rel
    if f"<loc>{loc_url}</loc>" not in sm_text:
        block = (
            "  <url>\n"
            f"    <loc>{loc_url}</loc>\n"
            f"    <lastmod>{updated}</lastmod>\n"
            "    <changefreq>monthly</changefreq>\n"
            "    <priority>0.9</priority>\n"
            "  </url>\n"
        )
        if "</urlset>" not in sm_text:
            return {"ok": False, "errors": ["docs/sitemap.xml has no </urlset>"], "changes": changes, "drafts": drafts}
        sm_new = sm_text.replace("</urlset>", block + "</urlset>", 1)
        text_writes[sitemap_path] = sm_new
        changes.append({"kind": "sitemap_add", "detail": f"add {loc_url} (lastmod {updated})"})

    # ---- 3. index.html: card / stats / cite / footer
    index_path = root / "docs" / "index.html"
    idx_text = text_writes.get(index_path, index_path.read_text(encoding="utf-8"))

    is_kit = paper_rel.startswith("kit/")
    if not is_kit:
        if f'class="card-link" href="papers/{paper_name}"' not in idx_text:
            card = build_card_draft(entry, label, paper_name, key_numbers)
            m = re.search(r'[ \t]*<li class="card">\s*\n\s*<span class="card-tag">Kit', idx_text)
            if m:
                idx_text = idx_text[:m.start()] + card + idx_text[m.start():]
            else:
                ul_end = idx_text.find("</ul>", idx_text.find('class="card-grid"'))
                if ul_end < 0:
                    return {"ok": False, "errors": ["index.html: card-grid list not found"], "changes": changes, "drafts": drafts}
                idx_text = idx_text[:ul_end] + card + idx_text[ul_end:]
            changes.append({"kind": "index_card", "detail": f"insert draft hub card for {label} ({paper_name})"})
            drafts.append(f"card draft for {label} — review bilingual prose, title and card-tag")

        # stats
        stats_start = idx_text.find('<ul class="stats">')
        stats_end = idx_text.find("</ul>", stats_start) if stats_start >= 0 else -1
        if stats_start >= 0 and stats_end > stats_start:
            stats_block = idx_text[stats_start:stats_end]
            tokens = [t for t in (_first_number_token(str(k.get("value", ""))) for k in key_numbers) if t]
            marker = any(tok in stats_block for tok in tokens) or label in stats_block
            if not marker:
                stat = build_stat_draft(entry, label, key_numbers)
                idx_text = idx_text[:stats_end] + stat + idx_text[stats_end:]
                changes.append({"kind": "index_stat", "detail": f"insert draft headline stat for {label}"})
                drafts.append(f"stat draft for {label} — replace with the two-language summary sentence")

        # cite section button
        cite_start = idx_text.find('<section id="cite">')
        if cite_start >= 0:
            cite_end = idx_text.find("</section>", cite_start)
            cite_block = idx_text[cite_start:cite_end if cite_end > 0 else len(idx_text)]
            if f'href="papers/{paper_name}"' not in cite_block:
                btn = (f'        <a class="btn btn--ghost" href="papers/{paper_name}">'
                       f'<span class="t-ko">{html.escape(label)} 논문 보기</span>'
                       f'<span class="t-en">Open the {html.escape(label)} page</span></a>\n')
                kit_line = re.search(r'[ \t]*<a class="btn btn--ghost" href="kit/repro-kit\.html">', cite_block)
                if kit_line:
                    pos = cite_start + kit_line.start()
                    idx_text = idx_text[:pos] + btn + idx_text[pos:]
                else:
                    pos = cite_start + cite_block.rfind("</div>")
                    idx_text = idx_text[:pos] + btn + idx_text[pos:]
                changes.append({"kind": "index_cite", "detail": f"add cite-section button linking papers/{paper_name}"})

        # footer links (paper page + PDF)
        def _footer_span(text: str) -> tuple[int, int] | None:
            start = text.find('<footer class="site-footer">')
            if start < 0:
                return None
            end = text.find("</footer>", start)
            return (start, end) if end > start else None

        foot_span = _footer_span(idx_text)
        if foot_span is not None:
            foot_start, foot_end = foot_span
            foot = idx_text[foot_start:foot_end]
            fl_label = footer_label or (entry.get("id") or label)
            if f'href="papers/{paper_name}"' not in foot:
                li = f'      <li><a href="papers/{paper_name}">{html.escape(fl_label)}</a></li>\n'
                kit_li = re.search(r'[ \t]*<li><a href="kit/repro-kit\.html">', foot)
                pos = foot_start + (kit_li.start() if kit_li else foot.find("</ul>"))
                idx_text = idx_text[:pos] + li + idx_text[pos:]
                changes.append({"kind": "index_footer", "detail": f"add footer link to papers/{paper_name}"})
                drafts.append(f"footer link label '{fl_label}' — set --footer-label to a short English name if needed")
            # The first insertion shifted every offset after it: re-read the footer
            # span before the PDF link, otherwise a stale offset splits an existing <li>.
            foot_span = _footer_span(idx_text)
            foot_start, foot_end = foot_span if foot_span is not None else (-1, -1)
            foot = idx_text[foot_start:foot_end] if foot_span is not None else ""
            pdf_name = res["pdf_dest"].name if res["pdf_dest"] else ""
            if pdf_name and foot and f'href="assets/{pdf_name}"' not in foot:
                pdf_li_short = footer_label or pdf_name.replace(".pdf", "")
                li = f'      <li><a href="assets/{pdf_name}">{html.escape(pdf_li_short)} PDF</a></li>\n'
                sm_li = re.search(r'[ \t]*<li><a href="sitemap\.xml">', foot)
                pos = foot_start + (sm_li.start() if sm_li else foot.find("</ul>"))
                idx_text = idx_text[:pos] + li + idx_text[pos:]
                changes.append({"kind": "index_footer_pdf", "detail": f"add footer PDF link assets/{pdf_name}"})
                drafts.append(f"footer PDF label '{pdf_li_short} PDF' — review short name")
    # ---- 3b. hub prose sync: title/meta, hero h1/lede, counts, study list, date
    if not is_kit:
        idx_text, hub_changes, hub_drafts = plan_hub_sync(
            idx_text, root, index_data, hub_topic_ko, hub_topic_en)
        changes.extend(hub_changes)
        drafts.extend(hub_drafts)
    if idx_text != index_path.read_text(encoding="utf-8"):
        text_writes[index_path] = idx_text

    # ---- 4. header nav link: insert into the compact Studies dropdown on every page
    # that has it (index, papers, kit stay in sync); legacy plain-link navs (no
    # dropdown) fall back to the old index + new paper-page behaviour.
    nav_ko_label = nav_ko or (label if not is_kit else "키트")
    nav_en_label = nav_en or (label if not is_kit else "Kit")
    nav_num = ""
    m_num = re.fullmatch(r"Study\s+(\d+)", label)
    if m_num:
        nav_num = f'<span class="nav-num">S{m_num.group(1)}</span> '
    nav_changed = 0
    nav_targets = [root / "docs" / "index.html", root / "docs" / paper_rel]
    for extra in sorted((root / "docs").rglob("*.html")):
        if extra in nav_targets or any(part in SKIP_DIRS for part in extra.parts):
            continue
        if '<ul class="nav-menu-list">' in extra.read_text(encoding="utf-8", errors="ignore"):
            nav_targets.append(extra)
    for path in nav_targets:
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        rel = path.relative_to(root / "docs").as_posix()
        if rel == "404.html":
            continue
        text = text_writes.get(path, path.read_text(encoding="utf-8"))
        span = _nav_block_span(text)
        if span is None:
            continue
        href = _rel_href(rel, paper_rel)
        block = text[span[0]:span[1]]
        if f'href="{href}"' in block:
            continue
        current = ' aria-current="page"' if rel == paper_rel else ""
        if '<ul class="nav-menu-list">' in block:
            item = (f'<li><a href="{href}"{current}>{nav_num}'
                    f'<span class="t-ko">{html.escape(nav_ko_label)}</span>'
                    f'<span class="t-en">{html.escape(nav_en_label)}</span></a></li>')
            new_text = _insert_in_nav_list(text, item)
        else:
            link = (f'<a href="{href}"{current}>'
                    f'<span class="t-ko">{html.escape(nav_ko_label)}</span>'
                    f'<span class="t-en">{html.escape(nav_en_label)}</span></a>')
            new_text = _insert_in_nav(text, link)
        if new_text is None or new_text == text:
            continue
        text_writes[path] = new_text
        nav_changed += 1
    if nav_changed:
        changes.append({"kind": "nav_link", "detail": f"insert nav link to {paper_rel} in {nav_changed} HTML page(s)"})
        drafts.append(f"nav labels 'ko={nav_ko_label} / en={nav_en_label}' — set --nav-ko/--nav-en "
                      "to the short label used by the other studies")
        drafts.append("bilingual parity: the inserted nav link adds one t-ko and one t-en span (counts stay equal)")

    drafts.append("manual prose fields not auto-edited: headline-findings summary, "
                  "verification-status table, README.md / README.ko.md study list")

    return {
        "ok": True,
        "errors": [],
        "changes": changes,
        "drafts": drafts,
        "binary_writes": binary_writes,
        "text_writes": text_writes,
        "paper_rel": paper_rel,
    }


def apply_plan(root: Path, plan: dict) -> None:
    for src, dest in plan["binary_writes"]:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    for path, text in plan["text_writes"].items():
        path.write_text(text, encoding="utf-8")


def run_site_validator(root: Path) -> tuple[bool, str]:
    script = root / "docs" / "validate_site.py"
    if not script.is_file():
        return False, "docs/validate_site.py missing"
    proc = subprocess.run([sys.executable, str(script), "--strict"], cwd=str(root),
                          capture_output=True, text=True, timeout=300)
    out = (proc.stdout + proc.stderr).strip()
    ok = proc.returncode == 0 and "오류 0건" in out and "경고 0건" in out
    return ok, out.splitlines()[-1] if out else ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Publish a TH-Lab study to docs/ (one CLI).")
    ap.add_argument("--id", help="study id in knowledge/RESEARCH_INDEX.json (e.g. S18)")
    ap.add_argument("--root", default=str(REPO_ROOT), help=argparse.SUPPRESS)
    ap.add_argument("--dry-run", action="store_true", help="show planned changes without writing")
    ap.add_argument("--check", action="store_true", help="exit 1 when changes are pending (implies --dry-run)")
    ap.add_argument("--json", action="store_true", help="machine-readable report")
    ap.add_argument("--nav-ko", default="", help="short Korean nav label (draft default: study label)")
    ap.add_argument("--nav-en", default="", help="short English nav label (draft default: study label)")
    ap.add_argument("--footer-label", default="", help="short English footer label")
    ap.add_argument("--hub-topic-ko", default="",
                    help="short Korean topic phrase for the hub h1/lede draft (default: index title_ko)")
    ap.add_argument("--hub-topic-en", default="",
                    help="short English topic phrase for the hub title/description draft (default: index title)")
    ap.add_argument("--skip-validate", action="store_true", help="do not run validate_site.py after writing")
    ap.add_argument("--list", action="store_true", help="list study ids and exit")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    data = load_index(root)
    entries = data.get("studies", [])
    if args.list:
        for st in entries:
            print(f"{st.get('id'):>4}  {st.get('folder')}  -> {st.get('landing_page')}")
        return 0
    if not args.id:
        ap.error("--id is required (or use --list)")
    entry = next((st for st in entries if str(st.get("id")) == args.id), None)
    if entry is None:
        print(f"ERROR: study id '{args.id}' not found in knowledge/RESEARCH_INDEX.json", file=sys.stderr)
        return 1

    plan = plan_publish(root, entry, args.nav_ko, args.nav_en, args.footer_label,
                        args.hub_topic_ko, args.hub_topic_en)
    dry = args.dry_run or args.check
    report = {
        "id": entry.get("id"),
        "paper": plan.get("paper_rel"),
        "status": "error" if not plan["ok"] else ("up_to_date" if not plan["changes"] else "changes_planned"),
        "changes": plan["changes"],
        "drafts": plan["drafts"],
        "errors": plan["errors"],
    }
    if plan["ok"] and not dry and plan["changes"]:
        apply_plan(root, plan)
        report["status"] = "published"
        if not args.skip_validate:
            try:
                v_ok, v_line = run_site_validator(root)
            except Exception as exc:  # noqa: BLE001 - report validator failure as error
                v_ok, v_line = False, f"validator error: {exc}"
            report["validate_site"] = {"ok": v_ok, "line": v_line}
            if not v_ok:
                report["status"] = "validate_failed"
    elif not dry:
        report["status"] = "up_to_date" if plan["ok"] else "error"

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"publish_study {report['id']} ({report['paper']}): {report['status']}")
        for c in report["changes"]:
            print(f"  - [{c['kind']}] {c['detail']}")
        if not report["changes"] and plan["ok"]:
            print("  up to date — nothing to change")
        for d in report["drafts"]:
            print(f"  * draft/manual: {d}")
        if "validate_site" in report:
            print(f"  validate_site: {'PASS' if report['validate_site']['ok'] else 'FAIL'} — {report['validate_site']['line']}")
        for e in report["errors"]:
            print(f"  ! ERROR: {e}")

    if not plan["ok"]:
        return 1
    if args.check and plan["changes"]:
        return 1
    if report["status"] == "validate_failed":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
