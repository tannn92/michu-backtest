"""HL L2 book snapshotter — point-in-time top-20 levels per side, REST polled.

Purpose: build the PIT depth history that no one serves for free (liquidity-heatmap
research, h21-UTC quoting-skew lane, fill-cost measurement). REST ``l2Book`` polling
is deliberately chosen over a WS diff-book: snapshots are self-healing (a missed poll
loses one point, not book integrity).

Row schema: ts (HL server time, ms) + coin + bid_px_i/bid_sz_i/bid_n_i and
ask_px_i/ask_sz_i/ask_n_i for i in 0..DEPTH-1 (levels sorted best-first; missing
levels are NaN). Files: data_store/hl_forward/l2/<COIN>/YYYYMMDD.parquet.

Run:  python hl_l2_snap.py --once            # one snapshot per coin, then exit
      python hl_l2_snap.py --interval 45     # daemon: poll every 45s, flush ~5 min
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from hlfwd_common import append_day_parquet, info_post, setup_logging, top_liquidity_coins

log = setup_logging("hl_l2_snap")
DEPTH = 20


def snapshot_row(coin: str) -> dict:
    book = info_post({"type": "l2Book", "coin": coin})
    row: dict = {"ts": int(book["time"]), "coin": coin}
    for side, name in ((0, "bid"), (1, "ask")):
        levels = book.get("levels", [[], []])[side][:DEPTH]
        for i in range(DEPTH):
            lv = levels[i] if i < len(levels) else None
            row[f"{name}_px_{i}"] = float(lv["px"]) if lv else float("nan")
            row[f"{name}_sz_{i}"] = float(lv["sz"]) if lv else float("nan")
            row[f"{name}_n_{i}"] = int(lv["n"]) if lv else 0
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data_store/hl_forward/l2")
    ap.add_argument("--coins", default="", help="comma list; default BTC,ETH,SOL + top-10 by volume")
    ap.add_argument("--interval", type=float, default=45.0, help="seconds between polls")
    ap.add_argument("--flush-every", type=int, default=6, help="polls per parquet flush")
    ap.add_argument("--once", action="store_true")
    args = ap.parse_args()

    coins = [c for c in args.coins.split(",") if c] or top_liquidity_coins(extra=10)
    log.info("l2 snapshotter: %d coins %s interval=%.0fs", len(coins), coins, args.interval)
    root = Path(args.root)
    buf: dict[str, list[dict]] = {c: [] for c in coins}
    polls = 0

    def flush() -> None:
        for c, rows in buf.items():
            if rows:
                n = append_day_parquet(root, c, pd.DataFrame(rows), dedup_col="ts")
                log.info("flush %s: +%d rows (day file now %d)", c, len(rows), n)
                buf[c] = []

    while True:
        t0 = time.time()
        for c in coins:
            try:
                buf[c].append(snapshot_row(c))
            except Exception as exc:
                log.warning("snapshot %s failed: %s", c, exc)
            time.sleep(0.15)  # polite spacing across coins
        polls += 1
        if args.once or polls % args.flush_every == 0:
            flush()
        if args.once:
            return
        time.sleep(max(0.0, args.interval - (time.time() - t0)))


if __name__ == "__main__":
    main()
