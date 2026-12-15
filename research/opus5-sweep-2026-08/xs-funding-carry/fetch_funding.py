"""Fetch Binance USDT-perp funding-rate history for the 43-coin michu universe.

Read-only network fetch. Writes ONLY into ./_fundcache/<COIN>.parquet inside this
research dir. Never touches data_store/.

Usage:  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/xs-funding-carry/fetch_funding.py
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
import urllib.error

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "_fundcache")
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PRICE_DIR = os.path.join(ROOT, "data_store", "binance")

BASE = "https://fapi.binance.com/fapi/v1/fundingRate"
START_MS = 1546300800000  # 2019-01-01
OVERRIDE = {"PEPE": "1000PEPEUSDT"}


def perp_symbol(coin: str) -> str:
    return OVERRIDE.get(coin, f"{coin}USDT")


def _get(url: str, tries: int = 5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception as exc:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"    retry {i+1} ({exc})")
            time.sleep(2 + 3 * i)
    return []


def fetch_symbol(sym: str) -> pd.DataFrame:
    rows: list[dict] = []
    start = START_MS
    while True:
        url = f"{BASE}?symbol={sym}&startTime={start}&limit=1000"
        batch = _get(url)
        if not batch:
            break
        rows.extend(batch)
        last = int(batch[-1]["fundingTime"])
        if len(batch) < 1000:
            break
        start = last + 1
        time.sleep(0.25)
    if not rows:
        return pd.DataFrame(columns=["ts", "rate"])
    df = pd.DataFrame(
        {
            "ts": [int(r["fundingTime"]) for r in rows],
            "rate": [float(r["fundingRate"]) for r in rows],
        }
    )
    df = df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)
    return df


def main() -> None:
    os.makedirs(CACHE, exist_ok=True)
    coins = sorted(os.listdir(PRICE_DIR))
    coins = [c for c in coins if not c.startswith(".")]
    for i, coin in enumerate(coins, 1):
        out = os.path.join(CACHE, f"{coin}.parquet")
        if os.path.exists(out):
            print(f"[{i}/{len(coins)}] {coin}: cached")
            continue
        sym = perp_symbol(coin)
        df = fetch_symbol(sym)
        df.to_parquet(out, index=False)
        if len(df):
            t0 = pd.to_datetime(df.ts.iloc[0], unit="ms")
            t1 = pd.to_datetime(df.ts.iloc[-1], unit="ms")
            print(f"[{i}/{len(coins)}] {coin} ({sym}): {len(df)} events {t0.date()} -> {t1.date()}")
        else:
            print(f"[{i}/{len(coins)}] {coin} ({sym}): EMPTY")
        time.sleep(0.2)


if __name__ == "__main__":
    main()
