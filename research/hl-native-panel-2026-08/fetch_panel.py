"""Fetch HL daily candles for the full perp universe -> scratch/hl_klines_1d/<COIN>.json.

Pacing 1.2s/request (429 lesson); retrying_post backoff; n>0 filter via candles_to_frame.
Rows: [ts, o, h, l, c, v_base, qv_proxy=v*c]. Idempotent: skips coins already fetched.
Run: PYTHONPATH=. .venv/bin/python research/hl-native-panel-2026-08/fetch_panel.py
"""
from __future__ import annotations

import json
import os
import time

import pandas as pd

from hlbot.data.hl_collector import _http_post, fetch_candle_snapshot_paged, retrying_post

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "scratch", "hl_klines_1d")
FUNDING_DIR = "data_store/funding/hyperliquid"
START_MS = int(pd.Timestamp("2020-01-01").timestamp() * 1000)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    coins = sorted(d for d in os.listdir(FUNDING_DIR)
                   if os.path.isdir(os.path.join(FUNDING_DIR, d)))
    now_ms = int(time.time() * 1000)
    post = retrying_post(_http_post("https://api.hyperliquid.xyz/info"))
    cov = []
    for i, coin in enumerate(coins, 1):
        path = os.path.join(OUT, f"{coin}.json")
        if os.path.exists(path):
            df = pd.DataFrame(json.load(open(path)),
                              columns=["ts", "o", "h", "l", "c", "v", "qv"])
        else:
            try:
                df = fetch_candle_snapshot_paged(coin, "1d", START_MS, now_ms, post=post)
            except Exception as exc:  # noqa: BLE001 — ghi nhận, không ép
                print(f"[{i}/{len(coins)}] {coin}: FAIL {type(exc).__name__} {exc}", flush=True)
                cov.append(dict(coin=coin, first="", last="", n_days=0, error=str(exc)[:80]))
                time.sleep(1.2)
                continue
            df = df.rename(columns={"open": "o", "high": "h", "low": "l",
                                    "close": "c", "volume": "v"})
            df["qv"] = df["v"] * df["c"]
            json.dump(df[["ts", "o", "h", "l", "c", "v", "qv"]].values.tolist(),
                      open(path, "w"))
            time.sleep(1.2)
        if len(df):
            first = pd.to_datetime(int(df["ts"].iloc[0]), unit="ms").date()
            last = pd.to_datetime(int(df["ts"].iloc[-1]), unit="ms").date()
            cov.append(dict(coin=coin, first=str(first), last=str(last),
                            n_days=len(df), error=""))
            print(f"[{i}/{len(coins)}] {coin}: {len(df)}d {first}->{last}", flush=True)
        else:
            cov.append(dict(coin=coin, first="", last="", n_days=0, error="empty"))
            print(f"[{i}/{len(coins)}] {coin}: empty", flush=True)
    pd.DataFrame(cov).to_csv(os.path.join(HERE, "coverage.csv"), index=False)
    print("DONE", len(cov), "coins", flush=True)


if __name__ == "__main__":
    main()
