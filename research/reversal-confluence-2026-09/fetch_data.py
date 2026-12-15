"""Fetch Binance USDⓈ-M perp klines into the campaign scratch cache (parquet).

Execution venue for michu is Hyperliquid (USDC perps); Binance USDT perps are used here
purely for PRICE HISTORY depth (USDC pairs have ~1y of history). Same underlying, same
price to within basis; the campaign's claim is about signal information, not venue.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

from hlbot.data.binance_loader import FUTURES_BASE_URL, fetch_klines

OUT = pathlib.Path(__file__).parent / "scratch" / "klines"
START = int(dt.datetime(2019, 12, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
END = int(dt.datetime(2026, 9, 1, tzinfo=dt.timezone.utc).timestamp() * 1000) - 1
SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
TFS = {"1d": SYMS, "4h": SYMS, "1h": SYMS, "15m": ["BTCUSDT", "ETHUSDT"]}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for tf, syms in TFS.items():
        for s in syms:
            p = OUT / f"{s}_{tf}.parquet"
            if p.exists():
                print(f"skip {p.name}", flush=True)
                continue
            df = fetch_klines(s, tf, START, END, base_url=FUTURES_BASE_URL)
            df.to_parquet(p)
            lo = dt.datetime.utcfromtimestamp(df['ts'].iloc[0] / 1000) if len(df) else None
            hi = dt.datetime.utcfromtimestamp(df['ts'].iloc[-1] / 1000) if len(df) else None
            print(f"{s} {tf}: {len(df)} rows {lo} → {hi}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
