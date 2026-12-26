#!/usr/bin/env python3
"""Verify every bibliography entry of Study 33 (S33) live.

DOI entries are checked against Crossref (title, year, authors, DOI). If Crossref is
temporarily unavailable (HTTP 429), a live OpenAlex record for the same DOI is used as a
fallback; the record notes which source matched. URL dataset entries are checked against
the live endpoint (HTTP 200 and an expected keyword in the first bytes of the body).

The bibliography must be exactly the set of keys cited in paper/main.tex. Writes
results/bib_verification.json and exits 1 on any mismatch. No wall-clock or checked-date
field is written: the record is bound to its inputs (refs.bib, main.tex) by SHA-256.

Usage: python3 src/verify_bib.py [--offline]
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BIB = os.path.join(ROOT, "paper", "refs.bib")
MAINTEX = os.path.join(ROOT, "paper", "main.tex")
OUT = os.path.join(ROOT, "results", "bib_verification.json")
UA = "Mozilla/5.0 (compatible; THLab-S33-bibcheck/1.0)"
DELAY = 2.0
URL_KEYWORDS = {
    "wb_wdi": "GB.XPD.RSDV.GD.ZS",
    "wb_country_metadata": "incomeLevel",
    "owid": "Research and development expenditure",
    "nsf_sei": "Science and Engineering Indicators",
    "unesco_sres": "UNESCO Institute for Statistics",
    "wipo_ipstats": "IP Statistics",
}
ACCENTS = {
    '{\\"u}': "u", '{\\"o}': "o", '{\\"a}': "a", '{\\"e}': "e", '{\\"i}': "i",
    '{\\c{c}}': "c", '{\\c c}': "c", '{\\c{s}}': "s", "{\\'e}": "e", "{\\`e}": "e",
    '{\\~n}': "n",
}


def _strip(s: str) -> str:
    s = html.unescape(s)
    for a, b in ACCENTS.items():
        s = s.replace(a, b)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    s = s.replace("---", "-").replace("--", "-")
    for a, b in (("\u2014", "-"), ("\u2013", "-"), ("\u2010", "-"), ("\u2011", "-"),
                 ("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u00a0", " ")):
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_bib(path: str) -> dict:
    text = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"@(\w+)\{(\w+),(.*?)\n\}", text, re.S):
        kind, key, body = m.group(1), m.group(2), m.group(3)
        fields = {}
        for line in body.splitlines():
            fm = re.match(r"\s*(\w+)\s*=\s*\{(.*)\},?\s*$", line)
            if fm:
                fields[fm.group(1).lower()] = fm.group(2).strip()
        fields["_kind"] = kind
        out[key] = fields
    return out


def _author_keys_from_bib(ent: dict) -> list[tuple[str, str]]:
    raw = [a.strip() for a in re.split(r"\s+and\s+", ent.get("author", ""))]
    out = []
    for a in raw:
        if not a:
            continue
        if a.startswith("{") and a.endswith("}"):
            out.append((_strip(a[1:-1]).replace(" ", ""), ""))
        elif "," in a:
            fam, given = [x.strip() for x in a.split(",", 1)]
            g = _strip(given).replace(" ", "")
            out.append((_strip(fam).replace(" ", ""), g[:1]))
        else:
            parts = _strip(a).split()
            if not parts:
                continue
            out.append(("".join(parts[-1:]), parts[0][:1] if len(parts) > 1 else ""))
    return out


def _author_keys_from_crossref(m: dict) -> list[tuple[str, str]]:
    out = []
    for a in m.get("author", []):
        fam = _strip(a.get("family", "")).replace(" ", "")
        given = _strip(a.get("given", "")).replace(" ", "")
        out.append((fam, given[:1]))
    return out


def _author_keys_from_openalex(m: dict) -> list[tuple[str, str]]:
    out = []
    for a in m.get("authorships", []):
        name = _strip((a.get("author") or {}).get("display_name", ""))
        parts = name.split()
        if not parts:
            continue
        out.append(("".join(parts[-1:]), parts[0][:1] if len(parts) > 1 else ""))
    return out


def year_from_crossref(m: dict):
    for k in ("issued", "published-print", "published-online"):
        dp = m.get(k, {}).get("date-parts", [[None]])
        if dp and dp[0] and dp[0][0]:
            return int(dp[0][0])
    return None


def years_from_crossref(m: dict) -> list[int]:
    """All publication years recorded by Crossref (issued, print, online)."""
    out = []
    for k in ("issued", "published-print", "published-online"):
        dp = m.get(k, {}).get("date-parts", [[None]])
        if dp and dp[0] and dp[0][0]:
            out.append(int(dp[0][0]))
    return sorted(set(out))


def crossref_record(doi: str):
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/()")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                m = json.load(r)["message"]
            return {"doi": doi, "source": "crossref", "title": (m.get("title") or [""])[0],
                    "authors": _author_keys_from_crossref(m), "year": year_from_crossref(m),
                    "years": years_from_crossref(m),
                    "container": (m.get("container-title") or [""])[0]}
        except Exception:                                    # noqa: BLE001
            time.sleep(6 + 4 * attempt)
    return None


def openalex_record(doi: str):
    url = "https://api.openalex.org/works/https://doi.org/" + doi
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                m = json.load(r)
            return {"doi": doi, "source": "openalex", "title": m.get("title") or "",
                    "authors": _author_keys_from_openalex(m), "year": m.get("publication_year"),
                    "publication_date": m.get("publication_date"),
                    "container": ((m.get("primary_location") or {}).get("source") or {}).get("display_name")}
        except Exception:                                    # noqa: BLE001
            time.sleep(5 + 3 * attempt)
    return None


def url_record(key: str, url: str):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read(600000)
                kw = URL_KEYWORDS.get(key, "")
                found = kw.encode("utf-8") in body if kw else True
                return {"url": url, "http_status": r.status, "source": "live_url",
                        "keyword": kw, "keyword_found": bool(found), "bytes_read": len(body)}
        except Exception:                                    # noqa: BLE001
            time.sleep(5 + 4 * attempt)
    return None


def cited_keys() -> set:
    text = open(MAINTEX, encoding="utf-8").read()
    keys = set()
    for m in re.finditer(r"\\cite(?:p|t|alp|alt|author|year)?\*?(?:\[[^\]]*\])*\{([^}]*)\}", text):
        for k in m.group(1).split(","):
            k = k.strip()
            if k:
                keys.add(k)
    return keys


def main() -> int:
    offline = "--offline" in sys.argv
    bib = parse_bib(BIB)
    report = {"entries": {}, "errors": []}
    for key, ent in bib.items():
        doi = ent.get("doi")
        url = ent.get("url")
        if not doi and not url:
            report["errors"].append(f"{key}: neither doi nor url")
            continue
        if offline:
            report["entries"][key] = {"source": "offline", "doi": doi, "url": url, "match": None}
            continue
        time.sleep(DELAY)
        if doi:
            errs = []
            rec = crossref_record(doi)
            if rec is None:
                rec = openalex_record(doi)
                if rec is not None:
                    rec["source"] = "openalex_fallback"
            if rec is None:
                report["errors"].append(f"{key}: no live Crossref/OpenAlex record for {doi}")
                continue
            if _strip(ent.get("title", "")) != _strip(rec.get("title", "")):
                errs.append(f"{key}: title differs: bib {ent.get('title')!r} vs {rec['source']} {rec.get('title')!r}")
            rec_years = rec.get("years") or [rec.get("year")]
            if str(ent.get("year")) not in {str(y) for y in rec_years}:
                errs.append(f"{key}: year {ent.get('year')} vs {rec['source']} {rec_years}")
            if _author_keys_from_bib(ent) != rec.get("authors", []):
                errs.append(f"{key}: author list differs: bib {_author_keys_from_bib(ent)} vs "
                            f"{rec['source']} {rec.get('authors')}")
            rec["bib_key"] = key
            rec["match"] = not errs
            report["entries"][key] = rec
        else:
            rec = url_record(key, url)
            if rec is None:
                report["errors"].append(f"{key}: URL {url} unavailable")
                continue
            errs = []
            if rec["http_status"] != 200:
                errs.append(f"{key}: HTTP {rec['http_status']}")
            if not rec["keyword_found"]:
                errs.append(f"{key}: keyword {rec['keyword']!r} not found in body")
            rec["bib_key"] = key
            rec["match"] = not errs
            report["entries"][key] = rec
        report["errors"] += errs

    cited = cited_keys()
    report["n_entries"] = len(bib)
    report["n_matched"] = sum(1 for v in report["entries"].values() if v.get("match"))
    report["n_doi"] = sum(1 for v in bib.values() if v.get("doi"))
    report["n_url"] = sum(1 for v in bib.values() if v.get("url") and not v.get("doi"))
    report["n_cited"] = len(cited)
    report["uncited_entries"] = sorted(set(bib) - cited)
    report["cited_missing_from_bib"] = sorted(cited - set(bib))
    if report["uncited_entries"]:
        report["errors"].append("entries never cited: " + ", ".join(report["uncited_entries"]))
    if report["cited_missing_from_bib"]:
        report["errors"].append("cited keys missing from refs.bib: " + ", ".join(report["cited_missing_from_bib"]))
    report["verdict"] = "PASS" if not report["errors"] else "FAIL"
    report["cited_keys"] = sorted(cited)
    report["bib_keys"] = sorted(bib)
    report["inputs"] = {"refs_bib_sha256": hashlib.sha256(open(BIB, "rb").read()).hexdigest(),
                        "main_tex_sha256": hashlib.sha256(open(MAINTEX, "rb").read()).hexdigest()}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": report["verdict"], "n_entries": report["n_entries"],
                      "n_matched": report["n_matched"], "n_doi": report["n_doi"],
                      "n_url": report["n_url"], "n_cited": report["n_cited"],
                      "uncited_entries": report["uncited_entries"], "errors": report["errors"]},
                     indent=1, ensure_ascii=False))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
