"""Parallel (rate-limit aware) version of fetch_universe.py.

3 worker threads, ~0.35s between requests per thread => ~8-9 req/s, ~1500 weight/min,
comfortably under Binance's 2400 weight/min fapi budget. Resumes from cache.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_delisted as fd  # noqa: E402
from fetch_universe import DEFAULT_CACHE  # noqa: E402

_lock = threading.Lock()
_n = [0, 0]


def one(sym: str, cache: str, total: int) -> None:
    pk = os.path.join(cache, f"{sym}__px.parquet")
    pf = os.path.join(cache, f"{sym}__fd.parquet")
    if os.path.exists(pk) and os.path.exists(pf):
        return
    try:
        k = fd.klines(sym)
        if len(k) < 60 or k["ts"].iloc[-1] < fd.WINDOW_START:
            pd.DataFrame(columns=["ts", "close", "volume"]).to_parquet(pk, index=False)
            pd.DataFrame(columns=["ts", "rate"]).to_parquet(pf, index=False)
            return
        f = fd.funding(sym)
        k.to_parquet(pk, index=False)
        f.to_parquet(pf, index=False)
        with _lock:
            _n[1] += 1
    except Exception as exc:  # noqa: BLE001
        print(f"{sym}: FAIL {exc}", flush=True)
    finally:
        with _lock:
            _n[0] += 1
            if _n[0] % 50 == 0:
                print(f"[{_n[0]}/{total}] with_data={_n[1]}", flush=True)
        time.sleep(0.35)


def main() -> None:
    cache = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CACHE
    os.makedirs(cache, exist_ok=True)
    syms = sorted(s for s in fd.all_symbols() if s.endswith("USDT"))
    print(f"universe candidates: {len(syms)}", flush=True)
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(lambda s: one(s, cache, len(syms)), syms))
    print(f"DONE processed={_n[0]} with_data={_n[1]}", flush=True)


if __name__ == "__main__":
    main()
