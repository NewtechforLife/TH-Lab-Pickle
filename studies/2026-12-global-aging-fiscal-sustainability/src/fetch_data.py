#!/usr/bin/env python3
"""Download the public primary data used by Study 29 (S29) into data/raw/.

Sources (all zero-cost, public, no authentication):
  * World Bank Indicators API (WDI, CC BY 4.0) - demographic, macroeconomic,
    health-spending, labour and tax indicators, 2000-2024
  * IMF DataMapper API (World Economic Outlook database) - general government
    gross debt, revenue and expenditure (% of GDP)
  * Our World in Data grapher CSV exports (UN World Population Prospects 2024
    mirrors) - population by age group with projections, median age, fertility

The script stores the raw payloads under data/raw/ and writes data/manifest.json
with the URL, HTTP status, byte size, SHA-256 and record count of every file.
No timestamp is written: the manifest is a pure function of the downloaded bytes.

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
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.json"
UA = "TH-Lab-S29-aging-fiscal/1.0 (public open-data research; zero-cost)"
TIMEOUT = 240
RETRIES = 4

WB_INDICATORS = {
    # demography / ageing
    "SP.POP.65UP.TO.ZS": "Population ages 65 and above (% of total population)",
    "SP.POP.1564.TO.ZS": "Population ages 15-64 (% of total population)",
    "SP.POP.DPND.OL": "Age dependency ratio, old (% of working-age population)",
    "SP.POP.DPND": "Age dependency ratio (% of working-age population)",
    "SP.DYN.TFRT.IN": "Fertility rate, total (births per woman)",
    "SP.DYN.LE00.IN": "Life expectancy at birth, total (years)",
    "SP.POP.TOTL": "Population, total",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
    # macro / fiscal / health / labour
    "NY.GDP.PCAP.PP.KD": "GDP per capita, PPP (constant 2021 international $)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "SH.XPD.CHEX.GD.ZS": "Current health expenditure (% of GDP)",
    "SH.XPD.GHED.GD.ZS": "Domestic general government health expenditure (% of GDP)",
    "SH.XPD.CHEX.PC.CD": "Current health expenditure per capita (current US$)",
    "SH.XPD.OOPC.CH.ZS": "Out-of-pocket expenditure (% of current health expenditure)",
    "SL.TLF.CACT.FE.ZS": "Labor force participation rate, female (% of female population ages 15+)",
    "SL.TLF.CACT.ZS": "Labor force participation rate, total (% of total population ages 15+)",
    "SL.TLF.CACT.MA.ZS": "Labor force participation rate, male (% of male population ages 15+)",
    "SL.EMP.TOTL.SP.ZS": "Employment to population ratio, 15+, total (%)",
    "SL.UEM.TOTL.ZS": "Unemployment, total (% of total labor force)",
    "GC.TAX.TOTL.GD.ZS": "Tax revenue (% of GDP)",
    "GC.DOD.TOTL.GD.ZS": "Central government debt, total (% of GDP)",
}
WB_YEARS = "2000:2024"

IMF_INDICATORS = {
    "GGXWDG_NGDP": "General government gross debt (% of GDP), IMF WEO",
    "rev": "Government revenue (% of GDP), IMF WEO",
    "exp": "Government expenditure (% of GDP), IMF WEO",
}

OWID_SLUGS = {
    "population-by-age-group-with-projections":
        "population-by-age-group-with-projections",
    "median-age": "median-age",
    "children-per-woman": "children-per-woman",
}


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


def fetch_worldbank(sources: list) -> None:
    for ind, label in WB_INDICATORS.items():
        url = (f"https://api.worldbank.org/v2/country/all/indicator/{ind}"
               f"?format=json&date={WB_YEARS}&per_page=20000")
        status, data = _get(url)
        rel = f"data/raw/wb/{ind}.json"
        _save(rel, data)
        payload = json.loads(data)
        n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 and payload[1] else 0
        sources.append(_entry(f"wb:{ind}", "World Bank WDI", url, rel, status, data, n, label))
        print(f"  WB {ind}: {n} records")
    details = {}
    for ind in WB_INDICATORS:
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
                          "country, region and income-group metadata"))
    print(f"  WB country metadata: {n} records")


def fetch_imf(sources: list) -> None:
    for ind, label in IMF_INDICATORS.items():
        url = f"https://www.imf.org/external/datamapper/api/v1/{ind}"
        status, data = _get(url)
        rel = f"data/raw/imf/{ind}.json"
        _save(rel, data)
        payload = json.loads(data)
        vals = payload.get("values", {}).get(ind, {})
        sources.append(_entry(f"imf:{ind}", "IMF DataMapper (WEO)", url, rel, status, data,
                              len(vals), label))
        print(f"  IMF {ind}: {len(vals)} locations")


def fetch_owid(sources: list) -> None:
    for name, slug in OWID_SLUGS.items():
        url = f"https://ourworldindata.org/grapher/{slug}.csv?csvType=full"
        status, data = _get(url)
        rel = f"data/raw/owid/{slug}.csv"
        _save(rel, data)
        lines = data.decode("utf-8").strip().splitlines()
        sources.append(_entry(f"owid:{slug}", "Our World in Data", url, rel, status, data,
                              max(0, len(lines) - 1),
                              "OWID grapher CSV (UN World Population Prospects 2024 mirror; "
                              "see data/raw/owid/metadata/ for chart source notes)"))
        murl = f"https://ourworldindata.org/grapher/{slug}.metadata.json"
        mstatus, mdata = _get(murl)
        mrel = f"data/raw/owid/metadata/{slug}.json"
        _save(mrel, mdata)
        sources.append(_entry(f"owid:{slug}:metadata", "Our World in Data", murl, mrel,
                              mstatus, mdata, 1, "OWID chart metadata (title, source, column notes)"))
        print(f"  OWID {slug}: {max(0, len(lines) - 1)} rows")


def main(argv: list[str]) -> int:
    force = "--force" in argv
    if MANIFEST.exists() and not force:
        print("data/manifest.json exists; pass --force to re-download")
        return 0
    sources: list[dict] = []
    for fn in (fetch_worldbank, fetch_imf, fetch_owid):
        print(f"fetching {fn.__name__} ...")
        fn(sources)
    manifest = {
        "study": "S29 global-aging-fiscal-sustainability",
        "license_note": "World Bank WDI: CC BY 4.0. IMF DataMapper/WEO: public IMF data. "
                        "Our World in Data: CC BY unless stated otherwise (UN WPP 2024).",
        "sources": sorted(sources, key=lambda s: s["id"]),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
    total = sum(s["bytes"] for s in sources)
    print(f"wrote {MANIFEST.name}: {len(sources)} source files, {total / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
