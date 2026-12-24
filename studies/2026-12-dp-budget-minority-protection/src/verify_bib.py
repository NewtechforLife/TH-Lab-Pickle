"""Verify every bibliography entry of Study 27 against the arXiv API (eprint entries)
or the Crossref API (doi entries).

Each entry is re-fetched from the primary record and compared on the title, the complete
author list in order, and the publication year.  The bibliography must be exactly the set
of keys the manuscript cites.

Usage: python3 src/verify_bib.py [--offline]
Writes results/bib_verification.json and exits 1 on any mismatch.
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
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BIB = os.path.join(ROOT, "paper", "refs.bib")
MAINTEX = os.path.join(ROOT, "paper", "main.tex")
OUT = os.path.join(ROOT, "results", "bib_verification.json")
UA = "TH-Lab-bib-verifier/1.0 (academic bibliography check)"


def _strip(s: str) -> str:
    s = html.unescape(s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\{\\[a-zA-Z]+\{?([A-Za-z])\}?\}", r"\1", s)
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    s = s.replace("---", "-").replace("--", "-")
    for a, b in (("\u2014", "-"), ("\u2013", "-"), ("\u2010", "-"), ("\u2011", "-"),
                 ("\u2019", "'"), ("\u2018", "'")):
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


def _authors_from_bib(ent: dict) -> list:
    raw = [a.strip() for a in re.split(r"\s+and\s+", ent.get("author", ""))]
    out = []
    for a in raw:
        if not a:
            continue
        if "," in a:
            fam, given = [x.strip() for x in a.split(",", 1)]
            out.append(("%s %s" % (given, fam)).strip())
        else:
            out.append(a)
    return out


def _norm_names(names: list) -> list:
    return [_strip(n).replace(" ", "") for n in names if n and n.strip()]


def arxiv_records(ids: list) -> dict:
    url = "https://export.arxiv.org/api/query?id_list=" + ",".join(ids) + "&max_results=60"
    x = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                x = r.read().decode()
            break
        except Exception:                                    # noqa: BLE001
            print("  arXiv retry %d" % attempt, file=sys.stderr)
            time.sleep(20)
    if x is None:
        raise RuntimeError("arXiv API unavailable")
    recs = {}
    for e in re.findall(r"<entry>(.*?)</entry>", x, re.S):
        aid = re.search(r"<id>http://arxiv.org/abs/([^<]+)</id>", e).group(1)
        base = aid.split("v")[0]
        title = re.sub(r"\s+", " ", re.search(r"<title>(.*?)</title>", e, re.S).group(1)).strip()
        authors = [re.sub(r"\s+", " ", a).strip() for a in re.findall(r"<name>(.*?)</name>", e)]
        pub = re.search(r"<published>(.*?)</published>", e).group(1)
        recs[base] = {"id": base, "arxiv_id_full": aid, "title": title,
                      "authors": authors, "published": pub[:10], "source": "arxiv"}
    return recs


def crossref_record(doi: str):
    url = "https://api.crossref.org/works/" + doi
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                m = json.load(r)["message"]
            authors = [((a.get("given") or "") + " " + (a.get("family") or "")).strip()
                       for a in m.get("author", [])]
            authors = [a for a in authors if a]
            year = None
            for k in ("issued", "published-print", "published-online"):
                dp = m.get(k, {}).get("date-parts", [[None]])
                if dp and dp[0] and dp[0][0]:
                    year = dp[0][0]
                    break
            return {"doi": doi, "title": (m.get("title") or [""])[0], "authors": authors,
                    "year": year, "source": "crossref",
                    "container": (m.get("container-title") or [""])[0]}
        except Exception:                                    # noqa: BLE001
            time.sleep(12)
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
    # No wall-clock / checked-date field (audit m10): the record is reproducible from
    # the input hashes (refs.bib, main.tex) and carries no stale generation date.
    report = {"entries": {}, "errors": []}
    arx_ids = sorted({v["eprint"] for v in bib.values() if v.get("eprint")})
    dois = sorted({v["doi"] for v in bib.values() if v.get("doi")})
    if len(arx_ids) != sum(1 for v in bib.values() if v.get("eprint")):
        report["errors"].append("duplicate eprint id in refs.bib")
    if len(dois) != sum(1 for v in bib.values() if v.get("doi")):
        report["errors"].append("duplicate doi in refs.bib")
    arx = arxiv_records(arx_ids) if (arx_ids and not offline) else {}
    for key, ent in bib.items():
        if ent.get("eprint"):
            aid = ent["eprint"]
            if offline:
                report["entries"][key] = {"source": "arxiv", "id": aid, "match": None}
                continue
            rec = arx.get(aid)
            if rec is None:
                report["errors"].append("%s: arXiv id %s not returned by the API" % (key, aid))
                continue
            errs = []
            if _strip(ent["title"]) != _strip(rec["title"]):
                errs.append("%s: title differs: bib %r vs arXiv %r" % (key, ent["title"], rec["title"]))
            if _norm_names(_authors_from_bib(ent)) != _norm_names(rec["authors"]):
                errs.append("%s: author list differs (%d vs %d)" % (
                    key, len(_authors_from_bib(ent)), len(rec["authors"])))
            if str(ent.get("year")) != rec["published"][:4]:
                errs.append("%s: year %s vs arXiv %s" % (key, ent.get("year"), rec["published"][:4]))
            rec = dict(rec, bib_key=key, match=not errs)
            report["entries"][key] = rec
            report["errors"] += errs
        elif ent.get("doi"):
            doi = ent["doi"]
            if offline:
                report["entries"][key] = {"source": "crossref", "doi": doi, "match": None}
                continue
            rec = crossref_record(doi)
            if rec is None:
                report["errors"].append("%s: Crossref record for %s unavailable" % (key, doi))
                continue
            errs = []
            if _strip(ent["title"]) != _strip(rec["title"]):
                errs.append("%s: title differs: bib %r vs Crossref %r" % (key, ent["title"], rec["title"]))
            if _norm_names(_authors_from_bib(ent)) != _norm_names(rec["authors"]):
                errs.append("%s: author list differs: %s vs %s" % (
                    key, _authors_from_bib(ent), rec["authors"]))
            if str(ent.get("year")) != str(rec["year"]):
                errs.append("%s: year %s vs Crossref %s" % (key, ent.get("year"), rec["year"]))
            rec["bib_key"] = key
            rec["match"] = not errs
            report["entries"][key] = rec
            report["errors"] += errs
            time.sleep(3)
        else:
            report["errors"].append("%s: neither eprint nor doi" % key)
    cited = cited_keys()
    report["n_entries"] = len(bib)
    report["n_matched"] = sum(1 for v in report["entries"].values() if v.get("match"))
    report["n_arxiv"] = len(arx_ids)
    report["n_doi"] = len(dois)
    report["n_cited"] = len(cited)
    report["uncited_entries"] = sorted(set(bib) - cited)
    report["cited_missing_from_bib"] = sorted(cited - set(bib))
    if report["uncited_entries"]:
        report["errors"].append("entries never cited: " + ", ".join(report["uncited_entries"]))
    if report["cited_missing_from_bib"]:
        report["errors"].append("cited keys missing from refs.bib: "
                                + ", ".join(report["cited_missing_from_bib"]))
    report["verdict"] = "PASS" if not report["errors"] else "FAIL"
    report["cited_keys"] = sorted(cited)
    report["bib_keys"] = sorted(bib)
    report["inputs"] = {"refs_bib_sha256": hashlib.sha256(open(BIB, "rb").read()).hexdigest(),
                        "main_tex_sha256": hashlib.sha256(open(MAINTEX, "rb").read()).hexdigest()}
    with open(OUT, "w") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": report["verdict"], "n_entries": report["n_entries"],
                      "n_matched": report["n_matched"], "n_arxiv": report["n_arxiv"],
                      "n_doi": report["n_doi"], "n_cited": report["n_cited"],
                      "uncited_entries": report["uncited_entries"],
                      "errors": report["errors"]}, indent=1, ensure_ascii=False))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
