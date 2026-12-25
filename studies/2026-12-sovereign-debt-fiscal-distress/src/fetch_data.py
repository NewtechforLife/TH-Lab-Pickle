#!/usr/bin/env python3
"""Download the public primary data used by Study 30 (S30) into data/raw/.

Sources (all zero-cost, public, no authentication):
  * World Bank Indicators API: WDI indicators plus the external-debt series
    (International Debt Statistics, DT.*) - 2000-2024, all economies
  * IMF DataMapper API (World Economic Outlook database): general government
    gross debt, net lending/borrowing, revenue, expenditure, interest paid on
    public debt, primary balance, real GDP growth, inflation, GDP, population
    and the real long-term government bond yield (the WEO historical/estimate
    years only are used downstream: 2000-2023)
  * World Bank country/income-group metadata and indicator definitions

The script stores the raw payloads under data/raw/ and writes data/manifest.json
with the URL, HTTP status, byte size, SHA-256 and record count of every file.
No timestamp is written: the manifest is a pure function of the downloaded bytes.
Probed endpoints that failed are recorded verbatim under "probed_failures" and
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
UA = "TH-Lab-S30-sovereign-debt/1.0 (public open-data research; zero-cost)"
TIMEOUT = 240
RETRIES = 4

WB_INDICATORS = {
    # external debt / debt service / reserves (World Bank IDS series served by the WB API)
    "DT.DOD.DECT.GN.ZS": "External debt stocks, total (% of GNI)",
    "DT.DOD.DECT.CD": "External debt stocks, total (DOD, current US$)",
    "DT.TDS.DECT.EX.ZS": "Total debt service (% of exports of goods, services and primary income)",
    "DT.TDS.DECT.GN.ZS": "Total debt service (% of GNI)",
    "DT.TDS.DECT.CD": "Total debt service (current US$)",
    "DT.DOD.DSTC.ZS": "Short-term debt (% of total external debt)",
    "DT.DOD.DSTC.CD": "Short-term external debt stock (current US$)",
    "DT.DOD.DSTC.IR.ZS": "Short-term debt (% of total reserves)",
    "FI.RES.TOTL.CD": "Total reserves (includes gold, current US$)",
    "FI.RES.TOTL.MO": "Total reserves in months of imports",
    "FI.RES.XGLD.CD": "Total reserves minus gold (current US$)",
    # fiscal / social spending / macro controls
    "GC.XPN.INTP.RV.ZS": "Interest payments (% of revenue)",
    "SH.XPD.GHED.GD.ZS": "Domestic general government health expenditure (% of GDP)",
    "SH.XPD.CHEX.GD.ZS": "Current health expenditure (% of GDP)",
    "SH.XPD.GHED.GE.ZS": "Domestic general government health expenditure (% of general government expenditure)",
    "SE.XPD.TOTL.GD.ZS": "Government expenditure on education, total (% of GDP)",
    "SE.XPD.TOTL.GB.ZS": "Government expenditure on education, total (% of government expenditure)",
    "GC.TAX.TOTL.GD.ZS": "Tax revenue (% of GDP)",
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
    "NE.TRD.GNFS.ZS": "Trade (% of GDP)",
    "SP.POP.GROW": "Population growth (annual %)",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
    "SP.POP.65UP.TO.ZS": "Population ages 65 and above (% of total population)",
    "SP.POP.TOTL": "Population, total",
}
WB_YEARS = "2000:2024"

IMF_INDICATORS = {
    "GGXWDG_NGDP": "General government gross debt (% of GDP), IMF WEO",
    "GGXCNL_NGDP": "General government net lending/borrowing (% of GDP), IMF WEO",
    "rev": "Government revenue (% of GDP), IMF WEO",
    "exp": "Government expenditure (% of GDP), IMF WEO",
    "ie": "Interest paid on public debt (% of GDP), IMF WEO",
    "pb": "Government primary balance (% of GDP), IMF WEO",
    "NGDP_RPCH": "Real GDP growth (annual %), IMF WEO",
    "PCPIPCH": "Inflation, average consumer prices (annual %), IMF WEO",
    "NGDPD": "GDP, current prices (current US$), IMF WEO",
    "LP": "Population (millions), IMF WEO",
    "rltir": "Real long-term government bond yield (%), IMF WEO",
}

# Endpoints probed during data collection that could NOT supply a usable series.
# Recorded verbatim so the gap is not hidden; their bytes are never used.
PROBE_FAILURES = [
    {
        "id": "imf:sdmx_weo_dataflow",
        "title": "IMF SDMX 2.1 dataflow endpoint for the WEO database",
        "url": "https://api.imf.org/external/sdmx/2.1/dataflow/IMF.RES_WEO/latest",
        "note": "The SDMX dataflow endpoint returned an empty response (HTTP 204, no content); "
                "WEO series are taken from the IMF DataMapper API instead.",
    },
    {
        "id": "wb:DT.INT.DECT.CD",
        "title": "World Bank indicator DT.INT.DECT.CD (interest payments on external debt, total)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/DT.INT.DECT.CD?format=json&date=2000:2024&per_page=10",
        "note": "The World Bank API answered HTTP 200 with an error body: the indicator was not "
                "found (deleted or archived). No interest-payments-on-external-debt series is used; "
                "interest burden is measured with IMF WEO 'ie' (% of GDP) and World Bank "
                "GC.XPN.INTP.RV.ZS (interest payments, % of revenue).",
    },
    {
        "id": "wb:DT.INT.DECT.EX.ZS",
        "title": "World Bank indicator DT.INT.DECT.EX.ZS (interest payments on external debt, % of exports)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/DT.INT.DECT.EX.ZS?format=json&date=2000:2024&per_page=10",
        "note": "The World Bank API answered HTTP 200 with an error body: the indicator was not "
                "found (deleted or archived). Not used.",
    },
    {
        "id": "wb:DT.DOD.DECT.EX.ZS",
        "title": "World Bank indicator DT.DOD.DECT.EX.ZS (external debt stocks, % of exports)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/DT.DOD.DECT.EX.ZS?format=json&date=2000:2024&per_page=10",
        "note": "The World Bank API answered HTTP 200 with an error body: the indicator was not "
                "found (deleted or archived). Not used.",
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
        sources.append(_entry(f"wb:{ind}", "World Bank WDI / IDS", url, rel, status, data, n, label))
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
    sources.append(_entry("wb:indicator_definitions", "World Bank WDI / IDS",
                          "https://api.worldbank.org/v2/indicator/{id}?format=json",
                          rel, 200, blob, len(details), "indicator metadata (names, units, notes)"))
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    status, data = _get(url)
    rel = "data/raw/wb/country_metadata.json"
    _save(rel, data)
    payload = json.loads(data)
    n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 else 0
    sources.append(_entry("wb:country_metadata", "World Bank WDI / IDS", url, rel, status, data, n,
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
    url = "https://www.imf.org/external/datamapper/api/v1/indicators"
    status, data = _get(url)
    rel = "data/raw/imf/indicators_metadata.json"
    _save(rel, data)
    payload = json.loads(data)
    n = len(payload.get("indicators", {}))
    sources.append(_entry("imf:indicators_metadata", "IMF DataMapper (WEO)", url, rel, status, data,
                          n, "DataMapper indicator metadata (labels, descriptions, units)"))
    print(f"  IMF indicator metadata: {n} indicators")


def probe_failures() -> list[dict]:
    out = []
    for rec in PROBE_FAILURES:
        status = None
        try:
            req = urllib.request.Request(rec["url"], headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=90) as r:
                status = r.status
                r.read()
        except urllib.error.HTTPError as exc:
            status = exc.code
        except Exception as exc:                    # noqa: BLE001
            status = f"error: {type(exc).__name__}"
        item = dict(rec)
        item["http_status"] = status
        out.append(item)
        print(f"  probe {rec['id']}: status {status}")
    return out


def main(argv: list[str]) -> int:
    force = "--force" in argv
    if MANIFEST.exists() and not force:
        print("data/manifest.json exists; pass --force to re-download")
        return 0
    sources: list[dict] = []
    for fn in (fetch_worldbank, fetch_imf):
        print(f"fetching {fn.__name__} ...")
        fn(sources)
    print("probing optional endpoints ...")
    failures = probe_failures()
    manifest = {
        "study": "S30 sovereign-debt-fiscal-distress",
        "license_note": "World Bank WDI / International Debt Statistics: CC BY 4.0. "
                        "IMF DataMapper / World Economic Outlook: public IMF data.",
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
