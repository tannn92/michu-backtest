"""HL funding-history backfill — every HL perp, as far back as the API serves.

Extends the EXISTING store layout ``data_store/funding/hyperliquid/<COIN>/YYYYMM.parquet``
(schema [ts, rate]) by reusing hlbot's FundingStore/fetch_funding_history (import-only —
hlbot is not modified), so hlbot's funding readers pick the data up with zero glue.

Pagination: fundingHistory serves 500 events/page; we walk forward from
max(last stored ts, 0) with startTime = last_ts + 1 until a short page. Idempotent:
re-runs resume from what is stored (FundingStore dedups on ts anyway).

NOTE: FundingStore.write is hlbot's existing non-atomic writer; acceptable for a
one-shot/backfill job (the forward collectors use atomic os.replace).

Run:  PYTHONPATH=. .venv/bin/python research/.../hl_funding_backfill.py --coins BTC,ETH
      PYTHONPATH=. .venv/bin/python research/.../hl_funding_backfill.py            # full universe
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hlfwd_common import info_post, setup_logging  # noqa: E402

from hlbot.data.funding import FundingStore, fetch_funding_history  # noqa: E402

log = setup_logging("hl_funding_backfill")
PAGE = 500
# fundingHistory is a HEAVY info request: at 4 req/s the API 429'd the whole tail of
# the universe (measured 2026-08-26). ~0.8 req/s sustained is safe.
SLEEP = 1.2
COOLDOWN_429 = 60.0  # a coin that still fails after info_post's own backoff → cool down


def backfill_coin(store: FundingStore, coin: str, *, now_ms: int) -> int:
    have = store.read(coin)
    start = int(have["ts"].iloc[-1]) + 1 if len(have) else 0
    total = 0
    while True:
        df = fetch_funding_history(coin, start, now_ms)
        if df.empty:
            break
        store.write(coin, df)
        total += len(df)
        start = int(df["ts"].iloc[-1]) + 1
        if len(df) < PAGE:
            break
        time.sleep(SLEEP)
    return total


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--coins", default="", help="comma list; default = full HL universe")
    args = ap.parse_args()
    if args.coins:
        coins = [c for c in args.coins.split(",") if c]
    else:
        meta, _ = info_post({"type": "metaAndAssetCtxs"})
        coins = [u["name"] for u in meta["universe"] if not u.get("isDelisted")]
    store = FundingStore(args.root, source="hyperliquid")
    now_ms = int(time.time() * 1000)
    log.info("backfilling %d coins", len(coins))
    grand = 0
    for i, coin in enumerate(coins, 1):
        try:
            n = backfill_coin(store, coin, now_ms=now_ms)
            grand += n
            if n or i % 25 == 0:
                log.info("[%d/%d] %s: +%d events (grand %d)", i, len(coins), coin, n, grand)
        except Exception as exc:
            log.warning("[%d/%d] %s FAILED: %s", i, len(coins), coin, exc)
            if "429" in str(exc):
                log.info("429 cooldown %.0fs", COOLDOWN_429)
                time.sleep(COOLDOWN_429)
        time.sleep(SLEEP)
    log.info("DONE: +%d events across %d coins", grand, len(coins))


if __name__ == "__main__":
    main()
