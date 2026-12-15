"""Going-forward HL candle collector (READ-ONLY background job).

HL ``candleSnapshot`` only serves ~5000 candles per interval (15m≈52d, 1h≈208d),
which is the TOTAL fine-grained history available — older candles cannot be
fetched. To lengthen the HL candlestick gate (15m capped at ~52d) we poll the
recent window on an interval and **merge** each fetch into the
:class:`ParquetStore` (source=``hyperliquid``). The store dedups by ``ts``, so
over time the stored series grows past the 52d snapshot cap — a real-venue 15m
history accumulated going forward. Mirrors :mod:`hlbot.data.oi_collector`.

READ-ONLY: only the public ``info`` endpoint + local parquet writes; never
trades. Backfill candles (n==0) are dropped by ``candles_to_frame``. Run:

    python -m hlbot.data.candle_collector --coins BTC,ETH --intervals 15m,1h --interval 3600
"""

from __future__ import annotations

import logging
import time

from .hl_collector import fetch_candle_snapshot_paged
from .store import ParquetStore

log = logging.getLogger("hlbot.data.candle_collector")

DEFAULT_COINS = ["BTC", "ETH"]
DEFAULT_INTERVALS = ["15m"]
_DAY_MS = 86_400_000


def collect_once(coins: list[str], intervals: list[str], root: str = "data_store", *,
                 now_ms: int, lookback_ms: int = 2 * _DAY_MS, info_url: str | None = None,
                 post=None) -> int:
    """Fetch the recent window per coin×interval and merge into the store.

    Returns the number of (coin, interval) series written (non-empty).
    """
    store = ParquetStore(root)
    url = info_url or "https://api.hyperliquid.xyz/info"
    written = 0
    for coin in coins:
        for interval in intervals:
            df = fetch_candle_snapshot_paged(
                coin, interval, now_ms - lookback_ms, now_ms,
                info_url=url, post=post)
            if df.empty:
                continue
            store.write("hyperliquid", coin, interval, df)
            written += 1
    return written


def run(coins: list[str], intervals: list[str], root: str = "data_store",
        interval_s: int = 3600, lookback_ms: int = 2 * _DAY_MS,
        max_iters: int | None = None, post=None) -> None:
    """Poll + merge recent HL candles every ``interval_s`` seconds (READ-ONLY loop)."""
    i = 0
    while max_iters is None or i < max_iters:
        try:
            now = int(time.time() * 1000)
            n = collect_once(coins, intervals, root, now_ms=now,
                             lookback_ms=lookback_ms, post=post)
            log.info("candle merge: %d series @ %d -> %s", n, now, root)
        except Exception as exc:  # transient API/network — log and keep going
            log.warning("candle merge failed: %r", exc)
        i += 1
        if max_iters is not None and i >= max_iters:
            break
        time.sleep(interval_s)


def main() -> None:
    import argparse

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="HL going-forward candle collector")
    ap.add_argument("--coins", default=",".join(DEFAULT_COINS))
    ap.add_argument("--intervals", default=",".join(DEFAULT_INTERVALS))
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--interval", type=int, default=3600, help="poll seconds")
    ap.add_argument("--lookback-days", type=float, default=2.0)
    ap.add_argument("--max-iters", type=int, default=None)
    args = ap.parse_args()
    run([c.strip() for c in args.coins.split(",") if c.strip()],
        [v.strip() for v in args.intervals.split(",") if v.strip()],
        root=args.root, interval_s=args.interval,
        lookback_ms=int(args.lookback_days * _DAY_MS), max_iters=args.max_iters)


if __name__ == "__main__":
    main()
