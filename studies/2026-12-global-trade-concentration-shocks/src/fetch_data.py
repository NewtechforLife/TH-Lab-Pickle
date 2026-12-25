#!/usr/bin/env python3
"""Download the public primary data used by Study 32 (S32) into data/raw/.

Sources (all zero-cost, public, no authentication):
  * World Bank Indicators API (WDI): twenty trade, price, growth, macro and structural
    series for all economies, 1995-2024, plus indicator metadata and country/income-group
    metadata.
  * UN Comtrade public preview API: annual merchandise exports at HS 2-digit chapter
    level (cmdCode=AG2, partnerCode=0 = World, flowCode=X) for 2008, 2019 and 2022,
    used to compute export product concentration (HHI), top-chapter share and the number
    of active HS2 chapters. Reporters are queried in batches of five (the public preview
    endpoint returns at most about 485 product rows per request).

The manifest records URL, HTTP status, bytes, SHA-256 and record count of every file and
contains no timestamp. Probed endpoints that could not supply a usable series are kept
verbatim under "probed_failures" and are never used for any estimate.

Usage:
  python3 src/fetch_data.py --wdi
  python3 src/fetch_data.py --comtrade-year 2022 [--max-seconds 250]
  python3 src/fetch_data.py --finalize [--force]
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
UA = "TH-Lab-S32-global-trade-concentration/1.0 (public open-data research; zero-cost)"
TIMEOUT = 120
RETRIES = 5

WB_INDICATORS = {
    "NE.TRD.GNFS.ZS": "Trade (% of GDP)",
    "TG.VAL.TOTL.GD.ZS": "Merchandise trade (% of GDP)",
    "NE.EXP.GNFS.ZS": "Exports of goods and services (% of GDP)",
    "NE.IMP.GNFS.ZS": "Imports of goods and services (% of GDP)",
    "TM.VAL.FOOD.ZS.UN": "Food imports (% of merchandise imports)",
    "TM.VAL.FUEL.ZS.UN": "Fuel imports (% of merchandise imports)",
    "TM.VAL.MANF.ZS.UN": "Manufactures imports (% of merchandise imports)",
    "TX.VAL.FOOD.ZS.UN": "Food exports (% of merchandise exports)",
    "TX.VAL.FUEL.ZS.UN": "Fuel exports (% of merchandise exports)",
    "TX.VAL.MANF.ZS.UN": "Manufactures exports (% of merchandise exports)",
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "NY.GDP.PCAP.PP.KD": "GDP per capita, PPP (constant 2021 international $)",
    "SP.POP.TOTL": "Population, total",
    "BN.CAB.XOKA.GD.ZS": "Current account balance (% of GDP)",
    "FI.RES.TOTL.MO": "Total reserves in months of imports",
    "NE.GDI.TOTL.ZS": "Gross capital formation (% of GDP)",
    "PA.NUS.FCRF": "Official exchange rate (LCU per US$, period average)",
    "GC.XPN.TOTL.GD.ZS": "Expense (% of GDP)",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
}
WB_YEARS = "1995:2024"
COMTRADE_YEARS = [2008, 2019, 2022]
COMTRADE_BASE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
COMTRADE_REPORTERS_URL = "https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"
COMTRADE_BATCH = 5

PROBE_FAILURES = [
    {
        "id": "wits:API:V1",
        "title": "World Bank WITS API (trade outcomes / export concentration)",
        "url": "https://wits.worldbank.org/API/V1/witsdata/Indicator/Country/WLD/Year/2022/"
               "Partner/all/Product/all",
        "note": "HTTP 403 with an empty body from WITS. The WITS trade-outcomes route was "
                "not used; export concentration is computed directly from UN Comtrade "
                "public-preview HS2 export values instead.",
    },
]

PROBED_NOT_USED = [
    {
        "id": "imf:DataMapper:NGDP_RPCH",
        "title": "IMF WEO DataMapper API (real GDP growth)",
        "url": "https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH?periods=2020",
        "note": "An initial request during data collection returned HTTP 403 Access Denied; "
                "a later probe returned HTTP 200 with a valid payload. Not used: this study "
                "uses World Bank WDI outcomes and UN Comtrade export concentration, so the "
                "IMF WEO series is neither merged nor substituted.",
    },
    {
        "id": "wb:TX.CONC.IND.XQ",
        "title": "World Bank WDI export product concentration index (legacy series)",
        "url": "https://api.worldbank.org/v2/country/all/indicator/TX.CONC.IND.XQ"
               "?format=json&date=1995:2024&per_page=20000",
        "note": "HTTP 200 with 1,080 raw records (source last updated 2013-02-22), but no "
                "non-missing observations for any of the 217 real economies in 1995-2024. "
                "Not used; export concentration is computed from UN Comtrade HS2 exports.",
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
    for ind, label in WB_INDICATORS.items():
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
    for ind in WB_INDICATORS:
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


def _real_iso() -> set[str]:
    payload = json.loads((RAW / "wb" / "country_metadata.json").read_text(encoding="utf-8"))
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
    return {r["id"] for r in rows if (r.get("region") or {}).get("id") not in (None, "NA")}


def _comtrade_reporters() -> tuple[list[dict], bytes]:
    rel = RAW / "comtrade" / "reporters.json"
    rel.parent.mkdir(parents=True, exist_ok=True)
    if rel.is_file():
        data = rel.read_bytes()
    else:
        status, data = _get(COMTRADE_REPORTERS_URL)
        rel.write_bytes(data)
    payload = json.loads(data)
    real = _real_iso()
    seen = {}
    for r in payload.get("results", []):
        iso = r.get("reporterCodeIsoAlpha3")
        code = r.get("reporterCode")
        if iso in real and code is not None and not r.get("isGroup"):
            seen.setdefault(code, iso)
    return [{"code": int(code), "iso3": iso} for code, iso in sorted(seen.items(),
                                                                     key=lambda kv: kv[1])], data


def fetch_comtrade_year(year: int, max_seconds: float = 260.0, force: bool = False) -> bool:
    """Fetch/assemble one year of HS2 exports. Returns True when the year file is complete."""
    cdir = RAW / "comtrade"
    cdir.mkdir(parents=True, exist_ok=True)
    final = cdir / f"exports_hs2_{year}.json"
    if final.is_file() and not force:
        print(f"  skip existing {final.name}")
        return True
    reporters, _ = _comtrade_reporters()
    batches = [reporters[i:i + COMTRADE_BATCH] for i in range(0, len(reporters), COMTRADE_BATCH)]
    prog_path = cdir / f".progress_{year}.json"
    prog = json.loads(prog_path.read_text(encoding="utf-8")) if prog_path.is_file() else {"done": {}}
    if force:
        prog = {"done": {}}
    t0 = time.time()
    for bi, batch in enumerate(batches):
        key = str(bi)
        if key in prog["done"]:
            continue
        if time.time() - t0 > max_seconds:
            prog_path.write_text(json.dumps(prog, sort_keys=True), encoding="utf-8")
            print(f"  {year}: paused after {len(prog['done'])}/{len(batches)} batches")
            return False
        codes = ",".join(str(b["code"]) for b in batch)
        url = (f"{COMTRADE_BASE}?reporterCode={codes}&period={year}&partnerCode=0"
               f"&cmdCode=AG2&flowCode=X")
        status, data = _get(url, timeout=90)
        payload = json.loads(data)
        rows = []
        for r in payload.get("data") or []:
            mv = r.get("primaryValue")
            cmd = str(r.get("cmdCode") or "")
            rows.append({
                "reporterCode": int(r.get("reporterCode")),
                "period": int(r.get("period", year)),
                "flowCode": r.get("flowCode"),
                "cmdCode": cmd,
                "cmdDesc": r.get("cmdDesc"),
                "primaryValue": float(mv) if mv is not None else None,
            })
        prog["done"][key] = {"reporters": [b["code"] for b in batch],
                             "http_status": status, "rows": rows}
        prog_path.write_text(json.dumps(prog, sort_keys=True), encoding="utf-8")
        print(f"  {year} batch {bi + 1}/{len(batches)}: {len(rows)} rows")
        time.sleep(1.5)
    # all batches done -> assemble deterministic combined file
    all_rows = []
    batch_log = []
    for bi, batch in enumerate(batches):
        rec = prog["done"][str(bi)]
        all_rows.extend(rec["rows"])
        batch_log.append({"batch": bi, "reporters": rec["reporters"],
                          "http_status": rec["http_status"], "rows": len(rec["rows"])})
    all_rows.sort(key=lambda r: (r["reporterCode"], r["cmdCode"]))
    blob = {
        "year": year, "flow": "X", "cmdCode": "AG2", "partnerCode": 0,
        "source": "UN Comtrade public preview API",
        "batch_size": COMTRADE_BATCH,
        "batch_log": batch_log,
        "n_rows": len(all_rows),
        "rows": all_rows,
    }
    final.write_text(json.dumps(blob, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    prog_path.unlink(missing_ok=True)
    print(f"  wrote {final.name}: {len(all_rows)} rows from {len(batches)} batches")
    return True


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


def probe_failures() -> list[dict]:
    return _probe_list(PROBE_FAILURES)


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
    data = (RAW / "comtrade" / "reporters.json").read_bytes()
    sources.append(_entry("comtrade:reporters", "UN Comtrade",
                          COMTRADE_REPORTERS_URL, "data/raw/comtrade/reporters.json",
                          200, data, len(json.loads(data).get("results", [])),
                          "Comtrade reporter code to ISO3 reference list"))
    for year in COMTRADE_YEARS:
        p = RAW / "comtrade" / f"exports_hs2_{year}.json"
        data = p.read_bytes()
        n = json.loads(data).get("n_rows", 0)
        sources.append(_entry(f"comtrade:exports_hs2:{year}", "UN Comtrade",
                              f"{COMTRADE_BASE}?reporterCode=<batches of {COMTRADE_BATCH}>"
                              f"&period={year}&partnerCode=0&cmdCode=AG2&flowCode=X",
                              f"data/raw/comtrade/exports_hs2_{year}.json", 200, data, n,
                              f"Annual HS2-chapter merchandise exports to the world ({year})"))
    failures = probe_failures()
    not_used = _probe_list(PROBED_NOT_USED)
    manifest = {
        "study": "S32 global-trade-concentration-shocks",
        "license_note": "World Bank World Development Indicators and country metadata: CC BY 4.0. "
                        "UN Comtrade public preview API: UN Comtrade terms of use (public preview).",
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
    ap.add_argument("--comtrade-year", type=int, default=None)
    ap.add_argument("--max-seconds", type=float, default=260.0)
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if not (args.wdi or args.comtrade_year or args.finalize):
        ap.error("choose --wdi, --comtrade-year YEAR and/or --finalize")
    if args.wdi:
        print("fetching WDI ...")
        fetch_wdi(force=args.force)
    if args.comtrade_year:
        print(f"fetching Comtrade {args.comtrade_year} ...")
        fetch_comtrade_year(args.comtrade_year, max_seconds=args.max_seconds, force=args.force)
    if args.finalize:
        print("finalizing manifest ...")
        finalize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
