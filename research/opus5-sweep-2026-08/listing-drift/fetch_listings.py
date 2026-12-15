"""Fetch the FULL historical Binance USD-M perp universe (incl. delisted) + daily klines
+ funding history, into a scratch dir. Read-only w.r.t. the project data_store.

Universe source: data.binance.vision S3 listing enumerates every symbol that ever had
daily kline archives -> no survivorship bias (delisted coins included).

Usage:
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/fetch_listings.py universe
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/fetch_listings.py klines
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/fetch_listings.py funding
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")
KLINE_DIR = os.path.join(SCRATCH, "klines_1d")
FUND_DIR = os.path.join(SCRATCH, "funding")
FAPI = "https://fapi.binance.com"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FUT_START_MS = 1567900800000  # 2019-09-08, before first Binance USD-M perp


def _get(url: str, tries: int = 5) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "michu-research/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"GET failed {url}: {last}")


def _get_json(url: str):
    return json.loads(_get(url).decode())


# ---------------------------------------------------------------- universe
def build_universe() -> None:
    os.makedirs(SCRATCH, exist_ok=True)
    prefixes: list[str] = []
    marker = ""
    while True:
        q = {"delimiter": "/", "prefix": "data/futures/um/daily/klines/"}
        if marker:
            q["marker"] = marker
        xml = _get(f"{S3}?{urllib.parse.urlencode(q)}").decode()
        found = re.findall(r"<Prefix>data/futures/um/daily/klines/([^/<]+)/</Prefix>", xml)
        prefixes.extend(found)
        trunc = "<IsTruncated>true</IsTruncated>" in xml
        m = re.search(r"<NextMarker>([^<]+)</NextMarker>", xml)
        if not trunc or not m:
            break
        marker = m.group(1)
        time.sleep(0.2)
    all_syms = sorted(set(prefixes))

    ex = _get_json(f"{FAPI}/fapi/v1/exchangeInfo")
    live = {s["symbol"]: s for s in ex["symbols"]}
    tradifi = {s for s, v in live.items() if v.get("contractType") == "TRADIFI_PERPETUAL"}

    rows = []
    for sym in all_syms:
        if "_" in sym:  # dated futures (BTCUSDT_210625)
            continue
        if not sym.endswith("USDT"):  # one quote asset only, avoids duplicate events
            continue
        if sym in tradifi:
            continue
        info = live.get(sym)
        rows.append(
            {
                "symbol": sym,
                "listed_now": info is not None,
                "status": (info or {}).get("status"),
                "onboard_ms": (info or {}).get("onboardDate"),
                "base": (info or {}).get("baseAsset"),
            }
        )
    out = os.path.join(SCRATCH, "universe.json")
    with open(out, "w") as f:
        json.dump(rows, f, indent=1)
    print(f"universe: {len(all_syms)} raw archive symbols -> {len(rows)} USDT perp candidates")
    print(f"  currently listed: {sum(r['listed_now'] for r in rows)}  delisted: {sum(not r['listed_now'] for r in rows)}")
    print(f"  -> {out}")


# ---------------------------------------------------------------- klines
def fetch_klines() -> None:
    os.makedirs(KLINE_DIR, exist_ok=True)
    uni = json.load(open(os.path.join(SCRATCH, "universe.json")))
    todo = [r["symbol"] for r in uni]
    for i, sym in enumerate(todo):
        out = os.path.join(KLINE_DIR, f"{sym}.json")
        if os.path.exists(out):
            continue
        rows: list[list] = []
        start = FUT_START_MS
        while True:
            url = f"{FAPI}/fapi/v1/klines?symbol={sym}&interval=1d&startTime={start}&limit=1500"
            try:
                chunk = _get_json(url)
            except Exception as e:  # noqa: BLE001
                print(f"  !! {sym}: {e}")
                chunk = []
            if not chunk:
                break
            rows.extend(chunk)
            if len(chunk) < 1500:
                break
            start = int(chunk[-1][0]) + 86_400_000
            time.sleep(0.35)
        # keep [openTime, open, high, low, close, volume, quoteVolume, trades]
        slim = [
            [int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[7]), int(r[8])]
            for r in rows
        ]
        with open(out, "w") as f:
            json.dump(slim, f)
        if i % 25 == 0:
            print(f"  [{i}/{len(todo)}] {sym}: {len(slim)} daily bars", flush=True)
        time.sleep(0.35)
    print(f"klines done -> {KLINE_DIR}")


# ---------------------------------------------------------------- funding
def fetch_funding() -> None:
    os.makedirs(FUND_DIR, exist_ok=True)
    events = json.load(open(os.path.join(SCRATCH, "events.json")))
    for i, ev in enumerate(events):
        sym = ev["symbol"]
        out = os.path.join(FUND_DIR, f"{sym}.json")
        if os.path.exists(out):
            continue
        start = int(ev["day0_ms"]) - 2 * 86_400_000
        end = int(ev["day0_ms"]) + 130 * 86_400_000
        rows: list[dict] = []
        cur = start
        while cur < end:
            url = f"{FAPI}/fapi/v1/fundingRate?symbol={sym}&startTime={cur}&endTime={end}&limit=1000"
            try:
                chunk = _get_json(url)
            except Exception as e:  # noqa: BLE001
                print(f"  !! {sym}: {e}")
                break
            if not chunk:
                break
            rows.extend(chunk)
            if len(chunk) < 1000:
                break
            cur = int(chunk[-1]["fundingTime"]) + 1
            time.sleep(0.12)
        slim = [[int(r["fundingTime"]), float(r["fundingRate"])] for r in rows]
        with open(out, "w") as f:
            json.dump(slim, f)
        if i % 25 == 0:
            print(f"  [{i}/{len(events)}] {sym}: {len(slim)} funding pts")
        time.sleep(0.10)
    print(f"funding done -> {FUND_DIR}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "universe"
    {"universe": build_universe, "klines": fetch_klines, "funding": fetch_funding}[cmd]()
