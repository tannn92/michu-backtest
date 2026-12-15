"""Fetch full Binance USD-M funding history for BTC/ETH/SOL into scratch/ (NOT data_store)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx
import pandas as pd

OUT = Path(__file__).parent / "scratch"
API = "https://fapi.binance.com/fapi/v1/fundingRate"


def fetch(symbol: str) -> pd.DataFrame:
    rows, start = [], 1568000000000  # 2019-09
    with httpx.Client(timeout=30) as c:
        while True:
            r = c.get(API, params={"symbol": symbol, "startTime": start, "limit": 1000})
            r.raise_for_status()
            batch = r.json()
            if not batch:
                break
            rows.extend(batch)
            nxt = batch[-1]["fundingTime"] + 1
            if nxt <= start or len(batch) < 1000:
                break
            start = nxt
            time.sleep(0.15)
    df = pd.DataFrame(rows)
    df["ts"] = df["fundingTime"].astype("int64")
    df["rate"] = df["fundingRate"].astype(float)
    return df[["ts", "rate"]].drop_duplicates("ts").sort_values("ts")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
        p = OUT / f"funding_{sym}.parquet"
        if p.exists():
            print(sym, "cached")
            continue
        df = fetch(sym)
        df.to_parquet(p)
        print(sym, len(df), "events",
              pd.to_datetime(df.ts.min(), unit="ms"), "->",
              pd.to_datetime(df.ts.max(), unit="ms"), file=sys.stderr)
