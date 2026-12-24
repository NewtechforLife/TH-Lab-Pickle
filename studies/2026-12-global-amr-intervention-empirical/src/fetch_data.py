#!/usr/bin/env python3
"""Download the public primary data used by Study 28 (S28) into data/raw/.

Sources (all zero-cost, public, no authentication):
  * World Bank Indicators API  (WDI, CC BY 4.0)
  * WHO Global Health Observatory (GHO) OData API  (GLASS AMR / GLASS AMC)
  * Our World in Data grapher CSV exports (secondary mirrors of WHO GLASS and
    WHO Global Health Observatory surveillance-status indicators)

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
UA = "TH-Lab-S28-amr-empirical/1.0 (public open-data research; zero-cost)"
TIMEOUT = 240
RETRIES = 4

WB_INDICATORS = {
    "SH.H2O.BASW.ZS": "People using at least basic drinking water services (% of population)",
    "SH.STA.BASS.ZS": "People using at least basic sanitation services (% of population)",
    "SH.STA.HYGN.ZS": "People with basic handwashing facilities including soap and water (% of population)",
    "SH.IMM.IDPT": "Immunization, DPT (% of children ages 12-23 months)",
    "SH.IMM.MEAS": "Immunization, measles (% of children ages 12-23 months)",
    "SH.XPD.CHEX.PC.CD": "Current health expenditure per capita (current US$)",
    "NY.GDP.PCAP.PP.CD": "GDP per capita, PPP (current international $)",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
    "SP.POP.TOTL": "Population, total",
}
WB_YEARS = "2000:2024"

GHO_INDICATORS = {
    "AMR_INFECT_ECOLI": "Proportion of bloodstream infection due to Escherichia coli resistant to third-generation cephalosporins (%)",
    "AMR_INFECT_MRSA": "Proportion of bloodstream infection due to methicillin-resistant Staphylococcus aureus (MRSA) (%)",
    "GLASSAMC_TC": "Total use of antibacterials expressed as DDD per 1000 inhabitants per day",
    "GLASSAMC_AWARE": "Pattern of antibiotic consumption at national level (relative use by AWaRe classification)",
}

OWID_SLUGS = {
    "owid_ecoli_resistance": "share-of-e-coli-bloodstream-infections-due-to-antimicrobial-resistant-bacteria",
    "owid_mrsa_resistance": "share-of-s-aureus-bloodstream-infections-that-are-resistant-to-antibiotics",
    "owid_glass_enrolment": "countries-enrolled-in-glass-surveillance-of-antimicrobial-consumption-and-resistance",
    "owid_amr_surveillance": "national-system-to-monitor-spread-of-antimicrobial-resistance-in-humans",
    "owid_antibiotic_consumption": "antibiotic-consumption-rate",
}


def _get(url: str) -> tuple[int, bytes]:
    last = None
    for attempt in range(RETRIES):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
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
    meta = {}
    for ind, label in WB_INDICATORS.items():
        url = (f"https://api.worldbank.org/v2/country/all/indicator/{ind}"
               f"?format=json&date={WB_YEARS}&per_page=20000")
        status, data = _get(url)
        rel = f"data/raw/wb/{ind}.json"
        _save(rel, data)
        payload = json.loads(data)
        n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 and payload[1] else 0
        sources.append(_entry(f"wb:{ind}", "World Bank WDI", url, rel, status, data, n, label))
        meta[ind] = label
        print(f"  WB {ind}: {n} records")
    # indicator definitions (names, units, source notes)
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
    # country metadata (region, income group)
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    status, data = _get(url)
    rel = "data/raw/wb/country_metadata.json"
    _save(rel, data)
    payload = json.loads(data)
    n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 else 0
    sources.append(_entry("wb:country_metadata", "World Bank WDI", url, rel, status, data, n,
                          "country, region and income-group metadata"))
    print(f"  WB country metadata: {n} records")


def fetch_gho(sources: list) -> None:
    for code, label in GHO_INDICATORS.items():
        url = f"https://ghoapi.azureedge.net/api/{code}"
        status, data = _get(url)
        rel = f"data/raw/gho/{code}.json"
        _save(rel, data)
        payload = json.loads(data)
        n = len(payload.get("value", []))
        sources.append(_entry(f"gho:{code}", "WHO GHO", url, rel, status, data, n, label))
        print(f"  GHO {code}: {n} records")
    # indicator labels for our codes (from the full Indicator resource)
    url = "https://ghoapi.azureedge.net/api/Indicator"
    status, data = _get(url)
    payload = json.loads(data)
    labels = {x["IndicatorCode"]: x["IndicatorName"] for x in payload.get("value", [])
              if x.get("IndicatorCode") in GHO_INDICATORS}
    blob = json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
    rel = "data/raw/gho/indicator_labels.json"
    _save(rel, blob)
    sources.append(_entry("gho:indicator_labels", "WHO GHO",
                          "https://ghoapi.azureedge.net/api/Indicator", rel, status, blob,
                          len(labels), "GHO indicator name labels for the 4 extracted codes"))


def fetch_owid(sources: list) -> None:
    for name, slug in OWID_SLUGS.items():
        url = f"https://ourworldindata.org/grapher/{slug}.csv?csvType=full"
        status, data = _get(url)
        rel = f"data/raw/owid/{slug}.csv"
        _save(rel, data)
        lines = data.decode("utf-8").strip().splitlines()
        sources.append(_entry(f"owid:{slug}", "Our World in Data", url, rel, status, data,
                              max(0, len(lines) - 1),
                              "OWID grapher CSV (see data/raw/owid/metadata/ for the chart source notes)"))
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
    for fn in (fetch_worldbank, fetch_gho, fetch_owid):
        print(f"fetching {fn.__name__} ...")
        fn(sources)
    manifest = {
        "study": "S28 global-amr-intervention-empirical",
        "license_note": "World Bank WDI: CC BY 4.0. WHO GHO: public WHO data. "
                        "Our World in Data: CC BY unless stated otherwise.",
        "sources": sorted(sources, key=lambda s: s["id"]),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
    total = sum(s["bytes"] for s in sources)
    print(f"wrote {MANIFEST.name}: {len(sources)} source files, {total / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
