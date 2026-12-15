"""Keep the Binance research universe (``data_store/binance/<SYM>/<tf>``) fresh.

Fable's weekly XS-momentum / cross-sectional monitor reads ``binance/<SYM>/1d``; this
appends the latest bars so that data is never more than the poll interval stale. The
universe is discovered from the store (every ``binance/<SYM>`` dir with the tf) so
newly-added coins are refreshed automatically — no hard-coded list to drift.

Per symbol: fetch klines from a small buffer BEFORE the last stored bar → now, then
``store.write`` (which merges + dedups on ts, keep-last) so a re-fetched in-progress or
boundary bar is corrected, not duplicated. Read-only network; mainnet untouched.

CLI: ``python -m hlbot.data.universe_refresh --tf 1d --interval 43200`` (loop every 12h);
``--interval 0`` = one-shot. Mirrors the candle/oi collectors' long-lived daemon pattern.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable

from .binance_loader import INTERVAL_MS, fetch_klines
from .store import ParquetStore

log = logging.getLogger("hlbot.data.universe_refresh")


def discover_universe(store: ParquetStore, tf: str) -> list[str]:
    """Canonical symbols that already have a ``binance/<SYM>/<tf>`` partition dir."""
    root = store.root / "binance"
    if not root.exists():
        return []
    return sorted(p.name for p in root.iterdir()
                  if p.is_dir() and (p / tf).is_dir())


def refresh_once(store: ParquetStore, *, tf: str = "1d",
                 pair_of: Callable[[str], str] | None = None,
                 fetch: Callable[[dict], list[list]] | None = None,
                 now_ms: int | None = None) -> dict[str, int]:
    """Append the latest ``tf`` bars for every universe symbol. Returns rows-per-symbol
    (total stored count after merge). ``pair_of`` maps canonical→Binance pair
    (default ``<SYM>USDT``); ``fetch`` overrides the HTTP call (offline tests)."""
    step = INTERVAL_MS[tf]
    _pair = pair_of or (lambda s: f"{s}USDT")
    counts: dict[str, int] = {}
    for sym in discover_universe(store, tf):
        cur = store.read("binance", sym, tf)
        # re-fetch from 2 bars before the last stored bar so a boundary/in-progress bar
        # is refreshed (store.write dedups); empty store → full history from 0.
        start = int(cur["ts"].iloc[-1]) - 2 * step if not cur.empty else 0
        try:
            df = fetch_klines(_pair(sym), tf, start, end_ms=None, fetch=fetch, now_ms=now_ms)
        except Exception as e:  # one bad symbol must not stop the sweep
            log.warning("refresh %s %s failed: %s", sym, tf, e)
            counts[sym] = len(cur)
            continue
        counts[sym] = store.write("binance", sym, tf, df) if not df.empty else len(cur)
    return counts


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - CLI/daemon glue
    import argparse

    p = argparse.ArgumentParser(description="Refresh the Binance research universe.")
    p.add_argument("--root", default="data_store")
    p.add_argument("--tf", default="1d")
    p.add_argument("--interval", type=int, default=43200,
                   help="loop seconds between sweeps; 0 = run once")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    store = ParquetStore(args.root)
    while True:
        counts = refresh_once(store, tf=args.tf)
        fresh = sum(1 for n in counts.values() if n)
        log.info("universe refresh %s: %d symbols, total_rows=%d",
                 args.tf, fresh, sum(counts.values()))
        if args.interval <= 0:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
