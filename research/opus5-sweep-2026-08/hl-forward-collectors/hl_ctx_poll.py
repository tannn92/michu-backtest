"""HL asset-context poller — funding / OI / premium / mark / mid / impact prices.

One ``metaAndAssetCtxs`` call returns the FULL perp universe (~232 coins), so this
is the cheapest possible panel collector: 1 request / poll. 5-min cadence gives a
PIT record of predicted funding + OI + premium that HL does not serve historically.

Row: ts, coin, funding, open_interest, premium, oracle_px, mark_px, mid_px,
day_ntl_vlm, impact_bid, impact_ask, max_leverage. Files:
data_store/hl_forward/ctx/all/YYYYMMDD.parquet (one dir, all coins per row-set).

Run:  python hl_ctx_poll.py --once
      python hl_ctx_poll.py --interval 300
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from hlfwd_common import append_day_parquet, info_post, setup_logging

log = setup_logging("hl_ctx_poll")


def poll_rows() -> pd.DataFrame:
    meta, ctxs = info_post({"type": "metaAndAssetCtxs"})
    ts = int(time.time() * 1000)
    rows = []
    for u, c in zip(meta["universe"], ctxs):
        if u.get("isDelisted"):
            continue
        imp = c.get("impactPxs") or [None, None]
        rows.append({
            "ts": ts, "coin": u["name"],
            "funding": float(c.get("funding", 0) or 0),
            "open_interest": float(c.get("openInterest", 0) or 0),
            "premium": float(c["premium"]) if c.get("premium") is not None else float("nan"),
            "oracle_px": float(c.get("oraclePx", 0) or 0),
            "mark_px": float(c.get("markPx", 0) or 0),
            "mid_px": float(c["midPx"]) if c.get("midPx") else float("nan"),
            "day_ntl_vlm": float(c.get("dayNtlVlm", 0) or 0),
            "impact_bid": float(imp[0]) if imp and imp[0] else float("nan"),
            "impact_ask": float(imp[1]) if imp and len(imp) > 1 and imp[1] else float("nan"),
            "max_leverage": int(u.get("maxLeverage", 0) or 0),
        })
    df = pd.DataFrame(rows)
    df["_key"] = df["ts"].astype(str) + ":" + df["coin"]
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data_store/hl_forward/ctx")
    ap.add_argument("--interval", type=float, default=300.0)
    ap.add_argument("--once", action="store_true")
    args = ap.parse_args()
    root = Path(args.root)
    log.info("ctx poller: interval=%.0fs", args.interval)
    while True:
        t0 = time.time()
        try:
            df = poll_rows()
            n = append_day_parquet(root, "all", df, dedup_col="_key")
            log.info("poll: %d coins (day file now %d rows)", len(df), n)
        except Exception as exc:
            log.warning("poll failed: %s", exc)
        if args.once:
            return
        time.sleep(max(0.0, args.interval - (time.time() - t0)))


if __name__ == "__main__":
    main()
