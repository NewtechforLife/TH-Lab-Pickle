#!/usr/bin/env python3
"""Download the public primary data used by Study 33 (S33) into data/raw/.

Sources (all zero-cost, public, no authentication):
  * World Bank Indicators API (WDI): twenty innovation, industrial, human-capital, macro
    and openness series for all economies, 1995-2024, plus indicator metadata and
    country/income-group metadata.
  * OWID grapher CSV mirrors (secondary cross-check only, NOT used in any estimate):
    research-spending-gdp, researchers-in-rd-per-million-people,
    scientific-and-technical-journal-articles.
  * One WDI series named in the brief, ST.INT.ARVL (international tourism arrivals), is
    fetched and recorded but not used: it measures tourism, not innovation.

The manifest records URL, HTTP status, bytes, SHA-256 and record count of every file and
contains no timestamp. Probed endpoints that could not supply a usable series are kept
verbatim under "probed_failures" / "probed_not_used" and are never used for any estimate.

Usage:
  python3 src/fetch_data.py --wdi --owid --finalize
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.json"
UA = "TH-Lab-S33-global-rd-innovation-gap/1.0 (public open-data research; zero-cost)"
TIMEOUT = 120
RETRIES = 5

WB_INDICATORS = {
    "GB.XPD.RSDV.GD.ZS": "Research and development expenditure (% of GDP)",
    "SP.POP.SCIE.RD.P6": "Researchers in R&D (per million people)",
    "SP.POP.TECH.RD.P6": "Technicians in R&D (per million people)",
    "IP.PAT.RESD": "Patent applications, residents",
    "IP.PAT.NRES": "Patent applications, nonresidents",
    "IP.JRN.ARTC.SC": "Scientific and technical journal articles",
    "TX.VAL.TECH.MF.ZS": "High-technology exports (% of manufactured exports)",
    "BX.GSR.ROYL.CD": "Charges for the use of intellectual property, receipts (BoP, current US$)",
    "BM.GSR.ROYL.CD": "Charges for the use of intellectual property, payments (BoP, current US$)",
    "SE.TER.ENRR": "School enrollment, tertiary (% gross)",
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
    "NE.GDI.TOTL.ZS": "Gross capital formation (% of GDP)",
    "NY.GDP.PCAP.KD": "GDP per capita (constant 2015 US$)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "NV.IND.MANF.ZS": "Manufacturing, value added (% of GDP)",
    "NV.IND.TOTL.ZS": "Industry (including construction), value added (% of GDP)",
    "NV.MNF.TECH.ZS.UN": "Medium and high-tech manufacturing value added (% manufacturing value added)",
    "SE.XPD.TOTL.GD.ZS": "Government expenditure on education, total (% of GDP)",
    "NE.TRD.GNFS.ZS": "Trade (% of GDP)",
    "SP.POP.TOTL": "Population, total",
}
# Fetched in the same WDI call but NOT used in any estimate (brief list: "ST.INT.ARVL").
WB_EXTRA_UNUSED = {
    "ST.INT.ARVL": "International tourism, number of arrivals",
}
WB_YEARS = "1995:2024"

OWID_CSV = {
    "research-spending-gdp": "https://ourworldindata.org/grapher/research-spending-gdp.csv",
    "researchers-in-rd-per-million-people":
        "https://ourworldindata.org/grapher/researchers-in-rd-per-million-people.csv",
    "scientific-and-technical-journal-articles":
        "https://ourworldindata.org/grapher/scientific-and-technical-journal-articles.csv",
}

# Probed machine endpoints that failed (HTTP 4xx or non-data HTML) - record only.
PROBE_FAILURES = [
    {
        "id": "unesco:UIS:api",
        "title": "UNESCO Institute for Statistics API (R&D indicators)",
        "url": "https://api.uis.unesco.org/api/public/indicators/72",
        "note": "HTTP 404 (the public API requires a subscription key and this route does not "
                "exist). No UNESCO value is used; WDI is the only source of R&D values.",
    },
    {
        "id": "oecd:SDMX:RDS",
        "title": "OECD SDMX API (R&D expenditure dataflow)",
        "url": "https://sdmx.oecd.org/public/rest/data/OECD.STI.STP,DSD_RDS_EU@DF_RDS,1.0/"
               "all?startPeriod=2015&format=csvfile",
        "note": "HTTP 404 'Could not find Dataflow and/or DSD related with this data request'. "
                "No OECD value is used.",
    },
    {
        "id": "owid:patent-applications",
        "title": "OWID grapher CSV: patent applications",
        "url": "https://ourworldindata.org/grapher/patent-applications.csv",
        "note": "HTTP 404. No patent cross-check CSV is available from OWID under this slug.",
    },
]

# Probed endpoints that answered HTTP 200 but are not used for any estimate.
PROBED_NOT_USED = [
    {
        "id": "wipo:IPSTATS:web",
        "title": "WIPO IP Statistics Data Center (web entry page)",
        "url": "https://www3.wipo.int/ipstats/keysearch.htm",
        "note": "HTTP 200 HTML page of a JavaScript application, not a machine-readable data "
                "endpoint; no WIPO value is used.",
    },
    {
        "id": "wb:ST.INT.ARVL",
        "title": "WDI ST.INT.ARVL (International tourism, number of arrivals)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/ST.INT.ARVL"
               "?format=json&date=1995:2024&per_page=20000",
        "note": "HTTP 200 and the file is fetched under data/raw/wb/ST.INT.ARVL.json, but the "
                "series counts tourist arrivals and is not an innovation indicator; it is not "
                "used in any processed table or estimate (journal articles IP.JRN.ARTC.SC is "
                "the scientific-output series used instead).",
    },
]


def _get(url: str, accept: str = "application/json,text/csv,*/*",
         timeout: int = TIMEOUT) -> tuple[int, bytes]:
    last = None
    for attempt in range(RETRIES):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in (400, 401, 404):
                break
            if exc.code == 429:
                time.sleep(min(60, 10 + 8 * attempt))
                continue
        except Exception as exc:                    # noqa: BLE001
            last = exc
        time.sleep(3 + 3 * attempt)
    raise RuntimeError(f"GET failed: {url}: {last}")


def _save(rel: str, data: bytes) -> Path:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _entry(src_id: str, category: str, url: str, rel: str, status: int,
           data: bytes, records: int, note: str = "") -> dict:
    return {
        "id": src_id, "category": category, "url": url, "file": rel,
        "http_status": status, "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(), "records": records, "note": note,
    }


def fetch_wdi(force: bool = False) -> None:
    outdir = RAW / "wb"
    outdir.mkdir(parents=True, exist_ok=True)
    all_codes = dict(WB_INDICATORS)
    all_codes.update(WB_EXTRA_UNUSED)
    for ind in all_codes:
        rel = f"data/raw/wb/{ind}.json"
        if (ROOT / rel).is_file() and not force:
            print(f"  skip existing {ind}")
            continue
        url = (f"https://api.worldbank.org/v2/country/all/indicator/{ind}"
               f"?format=json&date={WB_YEARS}&per_page=20000")
        for attempt in range(3):
            try:
                status, data = _get(url, timeout=180)
                payload = json.loads(data)
                if not (isinstance(payload, list) and len(payload) > 1 and payload[1]):
                    raise RuntimeError(f"World Bank indicator {ind} returned no records")
                _save(rel, data)
                print(f"  WB {ind}: {len(payload[1])} records, {len(data)} B")
                break
            except Exception as exc:                # noqa: BLE001
                print(f"  retry {ind} ({attempt + 1}/3): {exc}")
                time.sleep(4 + 4 * attempt)
        else:
            raise RuntimeError(f"failed to fetch {ind}")
    # indicator metadata
    details = {}
    for ind in all_codes:
        url = f"https://api.worldbank.org/v2/indicator/{ind}?format=json"
        status, data = _get(url)
        payload = json.loads(data)
        rec = payload[1][0] if isinstance(payload, list) and len(payload) > 1 else {}
        details[ind] = {k: rec.get(k) for k in ("id", "name", "unit", "source", "sourceNote",
                                                "topics", "aggregationmethod")}
    blob = json.dumps(details, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
    _save("data/raw/wb/indicator_definitions.json", blob)
    print(f"  WB indicator definitions: {len(details)}")
    # country metadata
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    status, data = _get(url)
    _save("data/raw/wb/country_metadata.json", data)
    payload = json.loads(data)
    print(f"  WB country metadata: {len(payload[1]) if isinstance(payload, list) and len(payload) > 1 else 0}")


def fetch_owid(force: bool = False) -> None:
    outdir = RAW / "owid"
    outdir.mkdir(parents=True, exist_ok=True)
    for slug, url in OWID_CSV.items():
        rel = f"data/raw/owid/{slug}.csv"
        if (ROOT / rel).is_file() and not force:
            print(f"  skip existing owid {slug}")
            continue
        status, data = _get(url, accept="text/csv,*/*", timeout=120)
        _save(rel, data)
        n = max(0, len(data.decode("utf-8", errors="replace").splitlines()) - 1)
        print(f"  OWID {slug}: {n} rows, {len(data)} B")


def _probe_list(records: list[dict]) -> list[dict]:
    out = []
    for rec in records:
        status = None
        body = b""
        try:
            req = urllib.request.Request(rec["url"], headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=60) as r:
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


def _csv_records(data: bytes) -> int:
    return max(0, len(data.decode("utf-8", errors="replace").splitlines()) - 1)


def finalize() -> None:
    sources: list[dict] = []
    wb = RAW / "wb"
    for ind, label in WB_INDICATORS.items():
        p = wb / f"{ind}.json"
        data = p.read_bytes()
        payload = json.loads(data)
        n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 and payload[1] else 0
        sources.append(_entry(f"wb:{ind}", "World Bank WDI",
                              f"https://api.worldbank.org/v2/country/all/indicator/{ind}"
                              f"?format=json&date={WB_YEARS}&per_page=20000",
                              f"data/raw/wb/{ind}.json", 200, data, n, label))
    data = (wb / "indicator_definitions.json").read_bytes()
    sources.append(_entry("wb:indicator_definitions", "World Bank WDI",
                          "https://api.worldbank.org/v2/indicator/{id}?format=json",
                          "data/raw/wb/indicator_definitions.json", 200, data,
                          len(json.loads(data)), "indicator metadata (names, units, notes)"))
    data = (wb / "country_metadata.json").read_bytes()
    payload = json.loads(data)
    n = len(payload[1]) if isinstance(payload, list) and len(payload) > 1 else 0
    sources.append(_entry("wb:country_metadata", "World Bank WDI",
                          "https://api.worldbank.org/v2/country?format=json&per_page=400",
                          "data/raw/wb/country_metadata.json", 200, data, n,
                          "country, geographic region and income-group metadata"))
    for slug, url in OWID_CSV.items():
        data = (RAW / "owid" / f"{slug}.csv").read_bytes()
        sources.append(_entry(f"owid:{slug}", "OWID grapher CSV (secondary cross-check only)",
                              url, f"data/raw/owid/{slug}.csv", 200, data, _csv_records(data),
                              "mirror of the WDI series; used only to cross-check values, "
                              "never in an estimate"))
    # ST.INT.ARVL fetched but not used
    extra = (wb / "ST.INT.ARVL.json").read_bytes()
    extra_payload = json.loads(extra)
    extra_n = (len(extra_payload[1])
               if isinstance(extra_payload, list) and len(extra_payload) > 1 and extra_payload[1]
               else 0)
    failures = _probe_list(PROBE_FAILURES)
    not_used = _probe_list(PROBED_NOT_USED)
    for item in not_used:
        if item["id"] == "wb:ST.INT.ARVL":
            item["file"] = "data/raw/wb/ST.INT.ARVL.json"
            item["bytes"] = len(extra)
            item["sha256"] = hashlib.sha256(extra).hexdigest()
            item["records"] = extra_n
    manifest = {
        "study": "S33 global-rd-innovation-gap",
        "license_note": "World Bank World Development Indicators and country metadata: CC BY 4.0. "
                        "Our World in Data grapher CSV: CC BY 4.0 (mirror of WDI/UNESCO series, "
                        "used only as an external cross-check).",
        "sources": sorted(sources, key=lambda s: s["id"]),
        "probed_failures": failures,
        "probed_not_used": not_used,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
    total = sum(s["bytes"] for s in sources)
    print(f"wrote {MANIFEST.name}: {len(sources)} source files, {total / 1e6:.1f} MB")
    if failures:
        print("probed failures recorded: " + ", ".join(f"{x['id']}={x['http_status']}" for x in failures))
    print("probed not used recorded: " + ", ".join(f"{x['id']}={x['http_status']}" for x in not_used))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wdi", action="store_true")
    ap.add_argument("--owid", action="store_true")
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if not (args.wdi or args.owid or args.finalize):
        ap.error("choose --wdi, --owid and/or --finalize")
    if args.wdi:
        print("fetching WDI ...")
        fetch_wdi(force=args.force)
    if args.owid:
        print("fetching OWID cross-check CSVs ...")
        fetch_owid(force=args.force)
    if args.finalize:
        print("finalizing manifest ...")
        finalize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
