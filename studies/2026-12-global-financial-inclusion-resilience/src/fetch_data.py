#!/usr/bin/env python3
"""Download the public primary data used by Study 31 (S31) into data/raw/.

Sources (all zero-cost, public, no authentication):
  * World Bank Global Findex Database 2025: country-level indicator CSV, indicator
    glossary workbook, questionnaire PDF and the Little Data Book on Financial Inclusion
    2025 (official definitions and published world aggregates).
  * World Bank Indicators API (WDI): the macro, internet/mobile, urbanisation,
    population, gender, education, poverty, inequality, electricity and credit series
    used as controls and for reporting-lag diagnostics (2010-2024, all economies), plus
    indicator metadata and country/income-group metadata.

The manifest records URL, HTTP status, bytes, SHA-256 and record count of every file and
contains no timestamp: it is a pure function of the downloaded bytes. Probed endpoints
that could not supply a usable series are recorded verbatim under "probed_failures" and
their bytes are never used for any estimate.

Usage: python3 src/fetch_data.py [--force]
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.json"
UA = "TH-Lab-S31-global-financial-inclusion/1.0 (public open-data research; zero-cost)"
TIMEOUT = 240
RETRIES = 4

FINDEX_BASE = ("https://thedocs.worldbank.org/en/doc/"
               "be6615202d1f08a25855c8ac2d615122-0050012025/related/")
FINDEX_FILES = {
    "data/raw/findex/GlobalFindexDatabase2025.csv":
        (FINDEX_BASE + "GlobalFindexDatabase2025.csv",
         "Global Findex 2025 country-level indicator database (CSV)"),
    "data/raw/findex/GlobalFindexDatabase2025-glossary.xlsx":
        (FINDEX_BASE + "GlobalFindex2025-glossary.xlsx",
         "Global Findex 2025 official indicator glossary (XLSX)"),
    "data/raw/findex/Findex-English.pdf":
        (FINDEX_BASE + "Findex-English.pdf",
         "Global Findex 2025 questionnaire (English)"),
    "data/raw/findex/Little-Data-Book-2025-Web.pdf":
        (FINDEX_BASE + "Little-Data-Book-2025-Web.pdf",
         "The Little Data Book on Financial Inclusion 2025"),
}

# World Bank WDI indicators (all public, CC BY 4.0). Codes are the API codes.
WB_INDICATORS = {
    "NY.GDP.PCAP.PP.KD": "GDP per capita, PPP (constant 2021 international $)",
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
    "IT.CEL.SETS.P2": "Mobile cellular subscriptions (per 100 people)",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
    "SP.POP.TOTL": "Population, total",
    "SL.TLF.CACT.FE.ZS": "Labor force participation rate, female (% of female population ages 15+)",
    "SE.SEC.ENRR": "School enrollment, secondary (% gross)",
    "SI.POV.DDAY": "Poverty headcount ratio at $3.00 a day (2021 PPP) (% of population)",
    "SI.POV.GINI": "Gini index",
    "EG.ELC.ACCS.ZS": "Access to electricity (% of population)",
    "FS.AST.PRVT.GD.ZS": "Domestic credit to private sector (% of GDP)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
    "IT.NET.BBND.P2": "Fixed broadband subscriptions (per 100 people)",
    "SP.POP.1564.TO.ZS": "Population ages 15-64 (% of total population)",
}
WB_YEARS = "2010:2024"

# Endpoints probed during data collection that could not supply a usable series.
# Recorded verbatim so the gap is not hidden; their bytes are never used.
PROBE_FAILURES = [
    {
        "id": "wb:FX.SAV.TOTL.ZS",
        "title": "World Bank API legacy Findex indicator FX.SAV.TOTL.ZS (saved any money)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/FX.SAV.TOTL.ZS"
               "?format=json&date=2014:2024&per_page=5",
        "note": "The World Bank API answers HTTP 200 with an 'Invalid value' body: the legacy "
                "FX.* saving/borrowing indicator is not served by the current API. The "
                "official Global Findex 2025 country-level CSV (sourced from the publication "
                "page) is used instead for saving, borrowing and emergency-fund indicators.",
    },
    {
        "id": "wb:FX.BOR.TOTL.ZS",
        "title": "World Bank API legacy Findex indicator FX.BOR.TOTL.ZS (borrowed any money)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/FX.BOR.TOTL.ZS"
               "?format=json&date=2014:2024&per_page=5",
        "note": "Same API behaviour as FX.SAV.TOTL.ZS: HTTP 200 with an 'Invalid value' body. "
                "Not used.",
    },
    {
        "id": "wb:FX.EMER.TOTL.ZS",
        "title": "World Bank API legacy Findex indicator FX.EMER.TOTL.ZS (emergency funds)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/FX.EMER.TOTL.ZS"
               "?format=json&date=2014:2024&per_page=5",
        "note": "Same API behaviour: HTTP 200 with an 'Invalid value' body. Not used.",
    },
]


def _get(url: str) -> tuple[int, bytes]:
    last = None
    for attempt in range(RETRIES):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Accept": "application/json,text/csv,*/*"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as exc:      # 4xx/5xx: no point retrying most
            last = exc
            if exc.code in (400, 401, 403, 404):
                break
        except Exception as exc:                    # noqa: BLE001
            last = exc
        time.sleep(3 + 3 * attempt)
    raise RuntimeError(f"GET failed: {url}: {last}")


def _save(rel: str, data: bytes) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _entry(src_id: str, category: str, url: str, rel: str, status: int,
           data: bytes, records: int, note: str = "") -> dict:
    return {
        "id": src_id, "category": category, "url": url, "file": rel,
        "http_status": status, "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(), "records": records, "note": note,
    }


def fetch_findex(sources: list) -> None:
    for rel, (url, note) in FINDEX_FILES.items():
        status, data = _get(url)
        _save(rel, data)
        records = 0
        if rel.endswith(".csv"):
            records = max(data.count(b"\n") - 1, 0)
        elif rel.endswith(".pdf"):
            records = data.count(b"/Type /Page") or data.count(b"/Type/Page")
        sources.append(_entry(f"findex:file:{Path(rel).name}", "World Bank Global Findex 2025",
                              url, rel, status, data, records, note))
        print(f"  Findex {Path(rel).name}: {len(data) / 1e6:.2f} MB")


def fetch_worldbank(sources: list) -> None:
    for ind, label in WB_INDICATORS.items():
        url = (f"https://api.worldbank.org/v2/country/all/indicator/{ind}"
               f"?format=json&date={WB_YEARS}&per_page=20000")
        status, data = _get(url)
        rel = f"data/raw/wb/{ind}.json"
        _save(rel, data)
        payload = json.loads(data)
        if not (isinstance(payload, list) and len(payload) > 1 and payload[1]):
            raise RuntimeError(f"World Bank indicator {ind} returned no records: {str(payload)[:200]}")
        n = len(payload[1])
        sources.append(_entry(f"wb:{ind}", "World Bank WDI", url, rel, status, data, n, label))
        print(f"  WB {ind}: {n} records")
    details = {}
    for ind in list(WB_INDICATORS) + ["account.t.d"]:
        url = f"https://api.worldbank.org/v2/indicator/{ind}?format=json"
        status, data = _get(url)
        payload = json.loads(data)
        rec = payload[1][0] if isinstance(payload, list) and len(payload) > 1 else {}
        details[ind] = {k: rec.get(k) for k in ("id", "name", "unit", "source", "sourceNote",
                                                "topics", "aggregationmethod")}
    blob = json.dumps(details, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
    rel = "data/raw/wb/indicator_definitions.json"
    _save(rel, blob)
    sources.append(_entry("wb:indicator_definitions", "World Bank WDI",
                          "https://api.worldbank.org/v2/indicator/{id}?format=json",
                          rel, 200, blob, len(details), "indicator metadata (names, units, notes)"))
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    status, data = _get(url)
    rel = "data/raw/wb/country_metadata.json"
    _save(rel, data)
    payload = json.loads(data)
    n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 else 0
    sources.append(_entry("wb:country_metadata", "World Bank WDI", url, rel, status, data, n,
                          "country, geographic region and income-group metadata"))
    print(f"  WB country metadata: {n} records")


def probe_failures() -> list[dict]:
    out = []
    for rec in PROBE_FAILURES:
        status = None
        body = b""
        try:
            req = urllib.request.Request(rec["url"], headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=90) as r:
                status = r.status
                body = r.read(400)
        except urllib.error.HTTPError as exc:
            status = exc.code
        except Exception as exc:                    # noqa: BLE001
            status = f"error: {type(exc).__name__}"
        item = dict(rec)
        item["http_status"] = status
        item["body_excerpt"] = body.decode("utf-8", errors="replace")[:300]
        out.append(item)
        print(f"  probe {rec['id']}: status {status}")
    return out


def main(argv: list[str]) -> int:
    force = "--force" in argv
    if MANIFEST.exists() and not force:
        print("data/manifest.json exists; pass --force to re-download")
        return 0
    sources: list[dict] = []
    for fn in (fetch_findex, fetch_worldbank):
        print(f"fetching {fn.__name__} ...")
        fn(sources)
    print("probing optional endpoints ...")
    failures = probe_failures()
    manifest = {
        "study": "S31 global-financial-inclusion-resilience",
        "license_note": "World Bank Global Findex 2025 and World Development Indicators: "
                        "CC BY 4.0. World Bank country metadata: public.",
        "sources": sorted(sources, key=lambda s: s["id"]),
        "probed_failures": failures,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
    total = sum(s["bytes"] for s in sources)
    print(f"wrote {MANIFEST.name}: {len(sources)} source files, {total / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
