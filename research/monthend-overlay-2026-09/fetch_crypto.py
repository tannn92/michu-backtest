"""monthend-overlay-2026-09 — Binance SPOT daily fetch (data acquisition only, pre-freeze).

Source: `https://api.binance.com/api/v3/klines?symbol=<SYM>&interval=1d` paged forward from
`startTime=0`. Spot (not perp) — the vehicle #014's original claim was written on, and the
one whose buy-and-hold benchmark pays no funding. Writes `scratch/daily/<SYM>.parquet`.

Why not `data_store/binance/`: the local BTC 1d store starts 2020-01-01 and therefore
contains ZERO of the 2018 bear market; BTCUSDT spot has traded since 2017-08-17. Adding
that window adds one whole independent bear episode to the most power-starved market in
the panel. Overlap with the store is cross-checked in the harness (§A).

Usage: .venv/bin/python research/monthend-overlay-2026-09/fetch_crypto.py
"""
from __future__ import annotations

import json
import os
import time
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "scratch", "daily")
SYMS = ["BTCUSDT", "ETHUSDT"]
URL = ("https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d"
       "&startTime={start}&limit=1000")


def fetch(sym: str) -> pd.DataFrame:
    rows, start = [], 0
    while True:
        j = json.loads(urllib.request.urlopen(URL.format(sym=sym, start=start),
                                              timeout=45).read())
        if not j:
            break
        rows.extend(j)
        nxt = int(j[-1][0]) + 86_400_000
        if nxt <= start or len(j) < 1000:
            break
        start = nxt
        time.sleep(0.35)
    d = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume",
                                    "close_ts", "qvol", "trades", "tbb", "tbq", "ig"])
    for c in ("open", "high", "low", "close", "volume", "qvol"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["ts"] = d["ts"].astype("int64")
    d["trades"] = pd.to_numeric(d["trades"], errors="coerce")
    d = d.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)
    return d[["ts", "open", "high", "low", "close", "volume", "qvol", "trades"]]


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for s in SYMS:
        d = fetch(s)
        # the still-forming bar (today) is dropped: closed bars only
        today = pd.Timestamp.utcnow().normalize().value // 1_000_000
        d = d[d["ts"] < today].reset_index(drop=True)
        d.to_parquet(os.path.join(OUT, f"{s}.parquet"), index=False)
        dt = pd.to_datetime(d["ts"], unit="ms")
        gaps = dt.diff().dt.days.dropna()
        print(f"{s:9s} rows={len(d):6d} {dt.min().date()} -> {dt.max().date()} "
              f"dups={int(d['ts'].duplicated().sum())} max_gap={int(gaps.max())}d "
              f"zero_vol={int((d['volume'] <= 0).sum())} "
              f"zero_trades={int((d['trades'] <= 0).sum())}")


if __name__ == "__main__":
    main()
