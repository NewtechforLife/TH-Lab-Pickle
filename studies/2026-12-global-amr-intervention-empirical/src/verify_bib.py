#!/usr/bin/env python3
"""Verify every bibliography entry of Study 28 against Crossref (and, for a
collaboration-author entry, against the Europe PMC collective author record).

Each DOI entry is re-fetched from Crossref and compared on title, year and author
list (order-sensitive).  An entry whose author field is a single braced name
(e.g. ``{{Antimicrobial Resistance Collaborators}}``) is a collaboration paper:
Crossref is used for title/year/DOI and Europe PMC for the collective author name.

The bibliography must be exactly the set of keys the manuscript cites.

Usage: python3 src/verify_bib.py [--offline]
Writes results/bib_verification.json and exits 1 on any mismatch.
No wall-clock / checked-date field is written (LESSONS L-177): the record is bound
to its inputs (refs.bib, main.tex) by content hash.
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
UA = "TH-Lab-S28-amr-empirical/1.0 (academic bibliography check)"
DELAY = 3.0


def _strip(s: str) -> str:
    s = html.unescape(s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\{\\[a-zA-Z]+\{?([A-Za-z])\}?\}", r"\1", s)
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    s = s.replace("---", "-").replace("--", "-")
    for a, b in (("\u2014", "-"), ("\u2013", "-"), ("\u2010", "-"), ("\u2011", "-"),
                 ("\u2019", "'"), ("\u2018", "'"), ("\u00a0", " ")):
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


def _is_collaboration(ent: dict) -> bool:
    a = ent.get("author", "").strip()
    return a.startswith("{") and a.endswith("}") and " and " not in a


def _collab_name(ent: dict) -> str:
    return ent["author"].strip()[1:-1].strip()


def _authors_from_bib(ent: dict) -> list[str]:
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


def _norm_names(names: list[str]) -> list[str]:
    return [_strip(n).replace(" ", "") for n in names if n and n.strip()]


def crossref_record(doi: str):
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/()")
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
            time.sleep(6 + 4 * attempt)
    return None


def europepmc_record(doi: str):
    """Collective author names of an article from Europe PMC (for collaboration papers)."""
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
           + urllib.parse.quote(f'DOI:"{doi}"') + "&format=json&resultType=core")
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            res = d.get("resultList", {}).get("result", [])
            if not res:
                return None
            r0 = res[0]
            coll = [a.get("collectiveName") for a in r0.get("authorList", {}).get("author", [])
                    if a.get("collectiveName")]
            return {"doi": doi, "title": r0.get("title", ""), "collective": coll,
                    "year": int(r0["pubYear"]) if r0.get("pubYear") else None,
                    "source": "europepmc"}
        except Exception:                                    # noqa: BLE001
            time.sleep(6 + 4 * attempt)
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
    dois = [v["doi"] for v in bib.values() if v.get("doi")]
    if len(set(dois)) != len(dois):
        report["errors"].append("duplicate doi in refs.bib")
    for key, ent in bib.items():
        doi = ent.get("doi")
        if not doi:
            report["errors"].append("%s: no doi" % key)
            continue
        if offline:
            report["entries"][key] = {"source": "crossref", "doi": doi, "match": None}
            continue
        rec = crossref_record(doi)
        if rec is None:
            report["errors"].append("%s: Crossref record for %s unavailable" % (key, doi))
            continue
        time.sleep(DELAY)
        errs = []
        if _strip(ent["title"]) != _strip(rec["title"]):
            errs.append("%s: title differs: bib %r vs Crossref %r" % (key, ent["title"], rec["title"]))
        if str(ent.get("year")) != str(rec["year"]):
            errs.append("%s: year %s vs Crossref %s" % (key, ent.get("year"), rec["year"]))
        if _is_collaboration(ent):
            collab = _collab_name(ent)
            ep = europepmc_record(doi)
            time.sleep(1.0)
            if ep is None:
                errs.append("%s: Europe PMC record unavailable for collaboration check" % key)
            else:
                found = any(_strip(c) == _strip(collab) for c in ep.get("collective", []))
                if not found:
                    errs.append("%s: collaboration author %r not in Europe PMC collective names %r"
                                % (key, collab, ep.get("collective")))
                rec = dict(rec, collaboration=collab, europepmc_collective=ep.get("collective"))
        else:
            if _norm_names(_authors_from_bib(ent)) != _norm_names(rec["authors"]):
                errs.append("%s: author list differs: bib %d vs Crossref %d"
                            % (key, len(_authors_from_bib(ent)), len(rec["authors"])))
        rec["bib_key"] = key
        rec["match"] = not errs
        report["entries"][key] = rec
        report["errors"] += errs

    cited = cited_keys()
    report["n_entries"] = len(bib)
    report["n_matched"] = sum(1 for v in report["entries"].values() if v.get("match"))
    report["n_doi"] = len(dois)
    report["n_collaboration"] = sum(1 for v in bib.values() if _is_collaboration(v))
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
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": report["verdict"], "n_entries": report["n_entries"],
                      "n_matched": report["n_matched"], "n_doi": report["n_doi"],
                      "n_collaboration": report["n_collaboration"],
                      "n_cited": report["n_cited"],
                      "uncited_entries": report["uncited_entries"],
                      "errors": report["errors"]}, indent=1, ensure_ascii=False))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
