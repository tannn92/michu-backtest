"""Fetch Binance USDⓈ-M klines for the rare-setups campaign into scratch/ (idempotent cache).

Data acquisition only — no analysis, no numbers about the hypothesis. Run before the harness;
the harness reads only the parquet cache written here.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hlbot.data.binance_loader import FUTURES_BASE_URL, fetch_klines  # noqa: E402

HERE = Path(__file__).resolve().parent
CACHE = HERE / "scratch" / "klines"
SYMBOLS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT", "XRP": "XRPUSDT",
           "BNB": "BNBUSDT", "DOGE": "DOGEUSDT", "LINK": "LINKUSDT", "AVAX": "AVAXUSDT"}
TFS = ("4h", "1d")
START_MS = int(pd.Timestamp("2019-12-01", tz="UTC").timestamp() * 1000)
END_MS = int(pd.Timestamp("2026-09-01", tz="UTC").timestamp() * 1000) - 1


def path_for(sym: str, tf: str) -> Path:
    return CACHE / f"{sym}_{tf}.parquet"


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for sym, pair in SYMBOLS.items():
        for tf in TFS:
            p = path_for(sym, tf)
            if p.exists():
                print(f"skip {sym} {tf}: cached rows={len(pd.read_parquet(p))}", flush=True)
                continue
            df = fetch_klines(pair, tf, START_MS, END_MS, base_url=FUTURES_BASE_URL)
            df.to_parquet(p, index=False)
            lo = pd.to_datetime(df["ts"].min(), unit="ms", utc=True)
            hi = pd.to_datetime(df["ts"].max(), unit="ms", utc=True)
            print(f"wrote {sym} {tf}: rows={len(df)} {lo}..{hi}", flush=True)


if __name__ == "__main__":
    main()
