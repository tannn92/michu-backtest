"""Fetch the FULL historical Binance USDT-perp universe (every symbol ever listed).

Why: the michu 43-coin universe was selected in 2026, so running a cross-sectional
factor on it over 2021-2026 embeds universe-selection / survivorship bias. The honest
control is the universe as it actually was at each rebalance date.

Cache goes to a scratch dir by default (hundreds of small parquet files - not repo output).

Usage:
  PYTHONPATH=. .venv/bin/python research/.../fetch_universe.py [CACHE_DIR]
"""
from __future__ import annotations

import os
import sys
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fetch_delisted import WINDOW_START, all_symbols, funding, klines, live_symbols  # noqa: E402

DEFAULT_CACHE = "<tmp>"


def main() -> None:
    cache = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CACHE
    os.makedirs(cache, exist_ok=True)
    every = sorted(s for s in all_symbols() if s.endswith("USDT"))
    print(f"universe candidates: {len(every)}", flush=True)
    done = ok = 0
    for i, s in enumerate(every, 1):
        pk = os.path.join(cache, f"{s}__px.parquet")
        pf = os.path.join(cache, f"{s}__fd.parquet")
        if os.path.exists(pk) and os.path.exists(pf):
            done += 1
            continue
        try:
            k = klines(s)
            if len(k) < 60 or k["ts"].iloc[-1] < WINDOW_START:
                pd.DataFrame(columns=["ts", "close", "volume"]).to_parquet(pk, index=False)
                pd.DataFrame(columns=["ts", "rate"]).to_parquet(pf, index=False)
                done += 1
                continue
            f = funding(s)
            k.to_parquet(pk, index=False)
            f.to_parquet(pf, index=False)
            ok += 1
            done += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[{i}/{len(every)}] {s}: FAIL {exc}", flush=True)
            continue
        if i % 25 == 0:
            print(f"[{i}/{len(every)}] cached={ok}", flush=True)
        time.sleep(0.1)
    print(f"DONE candidates={len(every)} processed={done} with_data={ok}", flush=True)


if __name__ == "__main__":
    main()
