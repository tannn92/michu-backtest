"""Fetch ONLY the kline windows `events.csv` needs (PREREG §4) into `scratch/`.

Prints coverage counts and nothing else — no hypothesis statistic is computed here.

Per symbol:
  * 1m  : [t-5m, t+245m]     for every window (event / control / random)
  * 5m  : [t-12h-10m, t+5m]  for every window (pre-release levels + 12h range)
  * 1h  : full sample        (ATR(14) yardstick)
  * 1d  : full sample        (previous-day high/low)
Overlapping ranges are merged before paging, so the request count is close to the number of
distinct windows.  Binance USDⓈ-M weight budget is respected by a token bucket.

    python fetch_data.py            # resumable: existing parquet files are extended
"""
from __future__ import annotations

import pathlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from hlbot.data.binance_loader import (  # noqa: E402
    FUTURES_BASE_URL,
    INTERVAL_MS,
    api_prefix,
    fetch_klines,
)

from events import CUTOFF, SAMPLE_START  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
SCRATCH = HERE / "scratch"
SCRATCH.mkdir(exist_ok=True)

MIN_MS = 60_000
ALL_SYMBOLS = ("BTCUSDT", "ETHUSDT")          # every event type
PRIMARY_ONLY = ("SOLUSDT", "XRPUSDT")         # primary events + random null only
PRE_MS, POST_MS = 5 * MIN_MS, 245 * MIN_MS
LOOK_MS = 12 * 3_600_000 + 10 * MIN_MS

WEIGHT_PER_MIN = 1500          # conservative vs Binance's 2400/min
WORKERS = 8


class _Bucket:
    def __init__(self, per_min: int) -> None:
        self.cap = per_min
        self.tokens = float(per_min)
        self.ts = time.monotonic()
        self.lock = threading.Lock()

    def take(self, n: int) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                self.tokens = min(self.cap, self.tokens + (now - self.ts) * self.cap / 60.0)
                self.ts = now
                if self.tokens >= n:
                    self.tokens -= n
                    return
                wait = (n - self.tokens) * 60.0 / self.cap
            time.sleep(min(wait, 5.0))


BUCKET = _Bucket(WEIGHT_PER_MIN)
_CLIENT = httpx.Client(timeout=30.0, limits=httpx.Limits(max_connections=WORKERS * 2))


def _weight(limit: int) -> int:
    return 1 if limit <= 100 else 2 if limit <= 500 else 5 if limit <= 1000 else 10


def _fetch(params: dict) -> list[list]:
    BUCKET.take(_weight(int(params.get("limit", 500))))
    url = f"{FUTURES_BASE_URL}{api_prefix(FUTURES_BASE_URL)}/klines"
    for attempt in range(6):
        try:
            r = _CLIENT.get(url, params=params)
            if r.status_code in (418, 429) or r.status_code >= 500:
                time.sleep(2.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2.0 * (attempt + 1))
    return []


def merge(ranges: list[tuple[int, int]], gap: int) -> list[tuple[int, int]]:
    out: list[list[int]] = []
    for a, b in sorted(ranges):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def windows_for(symbol: str, ev: pd.DataFrame) -> list[int]:
    if symbol in PRIMARY_ONLY:
        ev = ev[(ev.tier != "secondary")]
    return sorted(set(int(x) for x in ev.ts))


def fetch_interval(symbol: str, interval: str, ranges: list[tuple[int, int]]) -> pd.DataFrame:
    step = INTERVAL_MS[interval]
    blocks = merge(ranges, gap=20 * step)
    frames: list[pd.DataFrame] = []
    done = [0]
    lock = threading.Lock()

    def one(block: tuple[int, int]) -> pd.DataFrame:
        a, b = block
        df = fetch_klines(symbol, interval, a, b, base_url=FUTURES_BASE_URL, fetch=_fetch,
                          now_ms=CUTOFF)
        with lock:
            done[0] += 1
            if done[0] % 200 == 0:
                print(f"  {symbol} {interval}: {done[0]}/{len(blocks)} blocks", flush=True)
        return df

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        frames = list(pool.map(one, blocks))
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
    out = pd.concat(frames, ignore_index=True).drop_duplicates("ts", keep="last")
    return out.sort_values("ts").reset_index(drop=True)


def run() -> None:
    ev = pd.read_csv(HERE / "events.csv")
    for symbol in ALL_SYMBOLS + PRIMARY_ONLY:
        ts_list = windows_for(symbol, ev)
        jobs = {
            "1m": [(t - PRE_MS, t + POST_MS) for t in ts_list],
            "5m": [(t - LOOK_MS, t + 5 * MIN_MS) for t in ts_list],
            "1h": [(SAMPLE_START - 30 * 86_400_000, CUTOFF)],
            "1d": [(SAMPLE_START - 30 * 86_400_000, CUTOFF)],
        }
        for interval, ranges in jobs.items():
            path = SCRATCH / f"{symbol}_{interval}.parquet"
            if path.exists():
                print(f"skip {path.name} (exists)", flush=True)
                continue
            t0 = time.time()
            df = fetch_interval(symbol, interval, ranges)
            df.to_parquet(path, index=False)
            print(f"{symbol} {interval}: {len(df)} bars, {len(merge(ranges, 20*INTERVAL_MS[interval]))}"
                  f" blocks, {time.time()-t0:.0f}s -> {path.name}", flush=True)
    print("COVERAGE")
    for symbol in ALL_SYMBOLS + PRIMARY_ONLY:
        for interval in ("1m", "5m", "1h", "1d"):
            p = SCRATCH / f"{symbol}_{interval}.parquet"
            if p.exists():
                d = pd.read_parquet(p)
                print(f"  {symbol:9s} {interval:3s} {len(d):8d} bars "
                      f"{_iso(int(d.ts.min()))} .. {_iso(int(d.ts.max()))}", flush=True)


def _iso(ts: int) -> str:
    return pd.Timestamp(ts, unit="ms", tz="UTC").strftime("%Y-%m-%d %H:%M")


if __name__ == "__main__":
    run()
