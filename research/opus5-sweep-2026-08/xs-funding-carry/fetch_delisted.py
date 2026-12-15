"""Build a SURVIVORSHIP-FREE Binance USDT-perp universe.

The michu 43-coin universe was selected in 2026 => backtesting it over 2021-2023 is
contaminated by survivorship. This script enumerates every USDT perp that ever existed
(via data.binance.vision S3 listing), identifies the DELISTED ones (not in current
exchangeInfo), and downloads their daily klines + funding history so the factor can be
re-run on the universe as it actually was at each point in time.

Read-only. Writes ONLY into ./_deadcache/ inside this research dir.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DEAD = os.path.join(HERE, "_deadcache")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FAPI = "https://fapi.binance.com/fapi/v1"
WINDOW_START = 1609459200000  # 2021-01-01
WINDOW_END = 1787616000000    # 2026-08-25


def _get(url: str, tries: int = 5, raw: bool = False):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                b = r.read()
                return b.decode() if raw else json.loads(b.decode())
        except Exception as exc:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(2 + 3 * i)
    return None


def all_symbols() -> list[str]:
    out, marker = [], ""
    while True:
        url = f"{S3}?delimiter=/&prefix=data/futures/um/daily/klines/&marker={marker}"
        xml = _get(url, raw=True)
        pres = re.findall(r"<Prefix>data/futures/um/daily/klines/([^/<]+)/</Prefix>", xml)
        out.extend(pres)
        if "<IsTruncated>true</IsTruncated>" not in xml:
            break
        nm = re.search(r"<NextMarker>([^<]+)</NextMarker>", xml)
        if not nm:
            break
        marker = urllib.parse.quote(nm.group(1))
    return sorted(set(out))


def live_symbols() -> set[str]:
    d = _get(f"{FAPI}/exchangeInfo")
    return {s["symbol"] for s in d["symbols"]}


def klines(sym: str) -> pd.DataFrame:
    rows, start = [], WINDOW_START
    while True:
        d = _get(f"{FAPI}/klines?symbol={sym}&interval=1d&startTime={start}&limit=1500")
        if not d:
            break
        rows.extend(d)
        if len(d) < 1500:
            break
        start = int(d[-1][0]) + 1
        time.sleep(0.3)
    if not rows:
        return pd.DataFrame(columns=["ts", "close", "volume"])
    df = pd.DataFrame({
        "ts": [int(r[0]) for r in rows],
        "close": [float(r[4]) for r in rows],
        "volume": [float(r[5]) for r in rows],
    })
    return df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def funding(sym: str) -> pd.DataFrame:
    rows, start = [], WINDOW_START - 30 * 86400000
    while True:
        d = _get(f"{FAPI}/fundingRate?symbol={sym}&startTime={start}&limit=1000")
        if not d:
            break
        rows.extend(d)
        if len(d) < 1000:
            break
        start = int(d[-1]["fundingTime"]) + 1
        time.sleep(0.25)
    if not rows:
        return pd.DataFrame(columns=["ts", "rate"])
    df = pd.DataFrame({
        "ts": [int(r["fundingTime"]) for r in rows],
        "rate": [float(r["fundingRate"]) for r in rows],
    })
    return df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def main() -> None:
    os.makedirs(DEAD, exist_ok=True)
    every = all_symbols()
    live = live_symbols()
    usdt = [s for s in every if s.endswith("USDT")]
    dead = sorted(set(usdt) - live)
    print(f"all UM symbols={len(every)}  usdt={len(usdt)}  live={len(live)}  DELISTED usdt={len(dead)}")
    with open(os.path.join(DEAD, "_dead_symbols.json"), "w") as fh:
        json.dump(dead, fh, indent=1)

    kept = 0
    for i, s in enumerate(dead, 1):
        pk = os.path.join(DEAD, f"{s}__px.parquet")
        pf = os.path.join(DEAD, f"{s}__fd.parquet")
        if os.path.exists(pk) and os.path.exists(pf):
            kept += 1
            continue
        try:
            k = klines(s)
        except Exception as exc:  # noqa: BLE001
            print(f"[{i}/{len(dead)}] {s}: klines FAIL {exc}")
            continue
        if len(k) < 60 or k["ts"].iloc[-1] < WINDOW_START:
            pd.DataFrame(columns=["ts", "close", "volume"]).to_parquet(pk, index=False)
            pd.DataFrame(columns=["ts", "rate"]).to_parquet(pf, index=False)
            continue
        try:
            f = funding(s)
        except Exception as exc:  # noqa: BLE001
            print(f"[{i}/{len(dead)}] {s}: funding FAIL {exc}")
            continue
        k.to_parquet(pk, index=False)
        f.to_parquet(pf, index=False)
        kept += 1
        print(f"[{i}/{len(dead)}] {s}: {len(k)}d {pd.to_datetime(k.ts.iloc[0],unit='ms').date()}"
              f"->{pd.to_datetime(k.ts.iloc[-1],unit='ms').date()}  fund={len(f)}")
        time.sleep(0.15)
    print(f"done, usable dead symbols cached: {kept}")


if __name__ == "__main__":
    import urllib.parse  # noqa: F401  (used in all_symbols)
    main()
