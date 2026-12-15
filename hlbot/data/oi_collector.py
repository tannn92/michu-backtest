"""Going-forward open-interest snapshot collector (READ-ONLY background job).

HL has no OI-history endpoint, so to build a long OI series we poll
``metaAndAssetCtxs`` on an interval and append each snapshot to the
:class:`OIStore` (``data_store/open_interest/hyperliquid/<symbol>/...``). Pairs
with Binance's ~30d backfill (:func:`fetch_oi_history`).

READ-ONLY: only the public ``info`` endpoint + local parquet writes; never
trades. Run:

    python -m hlbot.data.oi_collector --coins BTC,ETH,SOL --interval 900
"""

from __future__ import annotations

import logging
import time

from .open_interest import OIStore, snapshot_oi_hl

log = logging.getLogger("hlbot.data.oi_collector")

DEFAULT_COINS = ["BTC", "ETH", "SOL", "ZEC", "AAVE", "WLD", "JTO", "NEAR", "XRP"]


def collect_once(coins: list[str], root: str = "data_store", *,
                 now_ms: int, post=None) -> int:
    """Fetch one OI snapshot and append it to the store. Returns coins written."""
    snaps = snapshot_oi_hl(coins, post=post)
    store = OIStore(root, source="hyperliquid")
    for coin, (oi, oi_value) in snaps.items():
        store.append_snapshot(coin, now_ms, oi, oi_value)
    return len(snaps)


def run(coins: list[str], root: str = "data_store", interval_s: int = 900,
        max_iters: int | None = None) -> None:
    """Poll + append OI snapshots every ``interval_s`` seconds (READ-ONLY loop)."""
    i = 0
    while max_iters is None or i < max_iters:
        try:
            now = int(time.time() * 1000)
            n = collect_once(coins, root, now_ms=now)
            log.info("OI snapshot: %d coins @ %d -> %s", n, now, root)
        except Exception as exc:  # transient API/network — log and keep going
            log.warning("OI snapshot failed: %r", exc)
        i += 1
        if max_iters is not None and i >= max_iters:
            break
        time.sleep(interval_s)


def main() -> None:
    import argparse

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="HL open-interest snapshot collector")
    ap.add_argument("--coins", default=",".join(DEFAULT_COINS))
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--interval", type=int, default=900, help="seconds")
    ap.add_argument("--max-iters", type=int, default=None)
    args = ap.parse_args()
    run([c.strip() for c in args.coins.split(",") if c.strip()],
        root=args.root, interval_s=args.interval, max_iters=args.max_iters)


if __name__ == "__main__":
    main()
