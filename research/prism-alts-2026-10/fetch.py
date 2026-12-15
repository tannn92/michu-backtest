"""Fetch Binance USDⓈ-M perp klines (1d/4h) + funding for the alt check, and HYPE from Hyperliquid
(longer history than Binance's 2025-05-30 listing). Writes scratch/{klines,funding}/ in the same
schema as research/prism-2026-09 (ts ms, open..volume; funding ts, rate). Closed bars only."""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
K, F = HERE / "scratch" / "klines", HERE / "scratch" / "funding"
END = int(pd.Timestamp("2026-10-18", tz="UTC").timestamp() * 1000)  # exclude the open 18/10 bar
SYMS = ["HYPE", "SOL", "XRP", "DOGE", "ADA", "SUI", "AVAX", "LINK", "ENA", "ZEC"]


def get(url: str, body: dict | None = None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json"})
    for a in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print("retry", url[:80], e, file=sys.stderr)
            time.sleep(2 + 3 * a)
    raise RuntimeError(url)


def binance_klines(sym: str, tf: str) -> pd.DataFrame:
    rows, start = [], 1_500_000_000_000
    while True:
        r = get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}USDT&interval={tf}"
                f"&startTime={start}&endTime={END - 1}&limit=1500")
        if not r:
            break
        rows += r
        start = r[-1][0] + 1
        if len(r) < 1500:
            break
    df = pd.DataFrame([[x[0], *map(float, x[1:6])] for x in rows],
                      columns=["ts", "open", "high", "low", "close", "volume"])
    step = {"1d": 86_400_000, "4h": 14_400_000}[tf]
    return df[df.ts + step <= END].drop_duplicates("ts")


def binance_funding(sym: str) -> pd.DataFrame:
    rows, start = [], 1_500_000_000_000
    while True:
        r = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}USDT"
                f"&startTime={start}&endTime={END - 1}&limit=1000")
        if not r:
            break
        rows += r
        start = r[-1]["fundingTime"] + 1
        if len(r) < 1000:
            break
    return pd.DataFrame({"ts": [x["fundingTime"] for x in rows],
                         "rate": [float(x["fundingRate"]) for x in rows]})


def hl_klines(coin: str, tf: str) -> pd.DataFrame:
    r = get("https://api.hyperliquid.xyz/info", {"type": "candleSnapshot", "req": {
        "coin": coin, "interval": tf, "startTime": 1_700_000_000_000, "endTime": END - 1}})
    df = pd.DataFrame([[x["t"], float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]),
                        float(x["v"]), int(x["n"])] for x in r],
                      columns=["ts", "open", "high", "low", "close", "volume", "n"])
    step = {"1d": 86_400_000, "4h": 14_400_000}[tf]
    df = df[(df.n > 0) & (df.ts + step <= END)]          # HL serves fake n=0 bars pre-listing
    return df.drop(columns="n").drop_duplicates("ts")


def hl_funding(coin: str) -> pd.DataFrame:
    rows, start = [], 1_700_000_000_000
    while start < END:
        r = get("https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": coin,
                                                     "startTime": start, "endTime": END - 1})
        if not r:
            break
        rows += r
        start = r[-1]["time"] + 1
        if len(r) < 500:
            break
    return pd.DataFrame({"ts": [x["time"] for x in rows],
                         "rate": [float(x["fundingRate"]) for x in rows]})


def main() -> None:
    K.mkdir(parents=True, exist_ok=True)
    F.mkdir(parents=True, exist_ok=True)
    for s in SYMS:
        for tf in ("1d", "4h"):
            d = binance_klines(s, tf)
            d.to_parquet(K / f"{s}_{tf}.parquet", index=False)
            print(s, tf, len(d), pd.to_datetime(d.ts.iloc[0], unit="ms").date(), flush=True)
        binance_funding(s).to_parquet(F / f"{s}.parquet", index=False)
    for tf in ("1d", "4h"):
        d = hl_klines("HYPE", tf)
        d.to_parquet(K / f"HYPEHL_{tf}.parquet", index=False)
        print("HYPEHL", tf, len(d), pd.to_datetime(d.ts.iloc[0], unit="ms").date(), flush=True)
    hl_funding("HYPE").to_parquet(F / "HYPEHL.parquet", index=False)


if __name__ == "__main__":
    main()
