"""Fetch HL funding + HL 1d candles + Binance funding for the pre-registered coin set
into scratch/ (data_store untouched). Resumable: skips coins already saved."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx
import pandas as pd

OUT = Path(__file__).parent / "scratch"
OUT.mkdir(exist_ok=True)
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "LINK", "LTC", "ADA", "BNB",
         "ARB", "OP", "SUI", "WLD"]
START = 1672531200000  # 2023-01-01 (HL launched mid-2023; earlier returns empty)
END = 1787788800000    # 2026-08-27
HL = "https://api.hyperliquid.xyz/info"


def hl_post(body: dict, tries: int = 5):
    for i in range(tries):
        try:
            r = httpx.post(HL, json=body, timeout=30.0)
            if r.status_code == 429:
                time.sleep(2 + i * 2)
                continue
            r.raise_for_status()
            return r.json()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(1 + i)
    return None


def fetch_hl_funding(coin: str) -> pd.DataFrame:
    rows, start = [], START
    while start < END:
        js = hl_post({"type": "fundingHistory", "coin": coin,
                      "startTime": start, "endTime": END})
        if not js:
            break
        rows.extend(js)
        last = int(js[-1]["time"])
        if len(js) < 500 or last <= start:
            break
        start = last + 1
        time.sleep(0.15)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["ts"] = df["time"].astype("int64")
    df["rate"] = df["fundingRate"].astype(float)
    df["premium"] = df["premium"].astype(float)
    return df[["ts", "rate", "premium"]].drop_duplicates("ts").sort_values("ts")


def fetch_hl_candles(coin: str) -> pd.DataFrame:
    js = hl_post({"type": "candleSnapshot",
                  "req": {"coin": coin, "interval": "1d",
                          "startTime": START, "endTime": END}})
    if not js:
        return pd.DataFrame()
    df = pd.DataFrame(js)
    df = df[df["n"].astype(int) > 0]  # project gotcha: fake pre-listing candles
    out = pd.DataFrame({"ts": df["t"].astype("int64"),
                        "close": df["c"].astype(float),
                        "volume": df["v"].astype(float)})
    return out.drop_duplicates("ts").sort_values("ts")


def fetch_bn_funding(coin: str) -> pd.DataFrame:
    sym = f"{coin}USDT"
    if coin == "SUI":
        sym = "SUIUSDT"
    rows, start = [], START
    with httpx.Client(timeout=30.0) as c:
        while start < END:
            r = c.get("https://fapi.binance.com/fapi/v1/fundingRate",
                      params={"symbol": sym, "startTime": start,
                              "endTime": END, "limit": 1000})
            if r.status_code != 200:
                break
            js = r.json()
            if not js:
                break
            rows.extend(js)
            last = int(js[-1]["fundingTime"])
            if len(js) < 1000 or last <= start:
                break
            start = last + 1
            time.sleep(0.25)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["ts"] = df["fundingTime"].astype("int64")
    df["rate"] = df["fundingRate"].astype(float)
    return df[["ts", "rate"]].drop_duplicates("ts").sort_values("ts")


def main() -> None:
    for coin in COINS:
        for kind, fn in (("hlfund", fetch_hl_funding),
                         ("hlpx", fetch_hl_candles),
                         ("bnfund", fetch_bn_funding)):
            p = OUT / f"{coin}_{kind}.parquet"
            if p.exists():
                continue
            try:
                df = fn(coin)
            except Exception as exc:
                print(f"{coin} {kind}: FAILED {type(exc).__name__}: {exc}", flush=True)
                continue
            if df.empty:
                print(f"{coin} {kind}: EMPTY", flush=True)
                (OUT / f"{coin}_{kind}.EMPTY").touch()
                continue
            df.to_parquet(p, index=False)
            t0 = pd.to_datetime(df.ts.iloc[0], unit="ms").date()
            t1 = pd.to_datetime(df.ts.iloc[-1], unit="ms").date()
            print(f"{coin} {kind}: {len(df)} rows {t0}→{t1}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
