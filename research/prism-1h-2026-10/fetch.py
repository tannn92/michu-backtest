"""Fetch Binance USDⓈ-M perp klines (1d + 1h) + funding for the PRISM 1h re-run (BTC, ETH + the
prism-alts-2026-10 alt set), to 2026-10-17 closed bars. Same schema as research/prism-2026-09."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prism-alts-2026-10"))
import fetch as A  # noqa: E402

K, F = HERE / "scratch" / "klines", HERE / "scratch" / "funding"
SYMS = ["BTC", "ETH", "HYPE", "SOL", "XRP", "DOGE", "ADA", "SUI", "AVAX", "LINK", "ENA", "ZEC"]
STEP = {"1d": 86_400_000, "1h": 3_600_000}


def klines(sym: str, tf: str) -> pd.DataFrame:
    rows, start = [], 1_500_000_000_000
    while True:
        r = A.get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}USDT&interval={tf}"
                  f"&startTime={start}&endTime={A.END - 1}&limit=1500")
        if not r:
            break
        rows += r
        start = r[-1][0] + 1
        if len(r) < 1500:
            break
    df = pd.DataFrame([[x[0], *map(float, x[1:6])] for x in rows],
                      columns=["ts", "open", "high", "low", "close", "volume"])
    return df[df.ts + STEP[tf] <= A.END].drop_duplicates("ts")


def main() -> None:
    K.mkdir(parents=True, exist_ok=True)
    F.mkdir(parents=True, exist_ok=True)
    for s in SYMS:
        for tf in ("1d", "1h"):
            d = klines(s, tf)
            d.to_parquet(K / f"{s}_{tf}.parquet", index=False)
            print(s, tf, len(d), pd.to_datetime(d.ts.iloc[0], unit="ms").date(), flush=True)
        A.binance_funding(s).to_parquet(F / f"{s}.parquet", index=False)


if __name__ == "__main__":
    main()
