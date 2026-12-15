"""Build the VN daily panel (close / volume / returns / price-limit flags) once.

Input  = the scratch universe fetched by ``fetch_vn_universe.py`` (adjusted daily bars
in VND, one parquet per symbol, includes DELISTED names) + a VNINDEX series.
Output = a pickled dict of wide DataFrames (date x symbol) cached in the scratch dir.

Conventions fixed here (used by every downstream script):
* prices are VCI **back-adjusted** closes in **VND** (the raw endpoint is VND; vnstock's
  wrapper divides by 1000 -> that is the only difference vs ``data_store/stock_vn``;
  cross-checked on FPT/HPG: return corr 0.9957-0.9997, volume identical).
* master calendar = VNINDEX trading dates (the real HOSE session calendar).
* a symbol is NaN outside [first print, last print]; inside that window a missing
  session is forward-filled up to ``FFILL_LIMIT`` days with volume 0 (trading halt ->
  you could not trade, and the price did not move for you).
* HOSE daily price limit is **±5 % before 2013-01-15 and ±7 % from 2013-01-15**
  (SSC widened HOSE 5->7 % / HNX 7->10 % effective that date).
"""
from __future__ import annotations

import glob
import os
import pickle

import numpy as np
import pandas as pd

FFILL_LIMIT = 10
LIMIT_WIDEN_DATE = pd.Timestamp("2013-01-15")
LIMIT_BEFORE, LIMIT_AFTER = 0.05, 0.07
LIMIT_TOL = 0.9899          # detect a lock at >= 98.99 % of the band (tick grid rounding)


def build_panel(scratch: str) -> dict:
    files = sorted(glob.glob(os.path.join(scratch, "vnuni", "daily", "*.parquet")))
    idx = pd.read_parquet(os.path.join(scratch, "vnuni", "VNINDEX.parquet"))
    idx = idx.drop_duplicates("ts").sort_values("ts").set_index("ts")["close"].astype(float)
    calendar = idx.index

    closes, volumes = {}, {}
    for f in files:
        sym = os.path.basename(f)[:-8]
        df = pd.read_parquet(f)
        if df.empty or len(df) < 60:
            continue
        df = df.drop_duplicates("ts").sort_values("ts").set_index("ts")
        c = df["close"].astype(float)
        v = df["volume"].astype(float)
        c = c[c > 0]
        if len(c) < 60:
            continue
        lo, hi = c.index[0], c.index[-1]
        win = calendar[(calendar >= lo) & (calendar <= hi)]
        if len(win) < 60:
            continue
        cw = c.reindex(win).ffill(limit=FFILL_LIMIT)
        vw = v.reindex(win).fillna(0.0)
        closes[sym] = cw.reindex(calendar)
        volumes[sym] = vw.reindex(calendar)

    close = pd.DataFrame(closes).sort_index(axis=1)
    volume = pd.DataFrame(volumes).sort_index(axis=1).reindex(columns=close.columns)
    ret = close.pct_change()
    # a return is only real if BOTH ends exist
    ret = ret.where(close.notna() & close.shift(1).notna())
    turnover = close * volume            # VND traded per day

    band = pd.Series(np.where(calendar < LIMIT_WIDEN_DATE, LIMIT_BEFORE, LIMIT_AFTER),
                     index=calendar)
    thr = band * LIMIT_TOL
    lim_up = ret.ge(thr, axis=0) & ret.notna()
    lim_dn = ret.le(-thr, axis=0) & ret.notna()

    return dict(close=close, volume=volume, ret=ret, turnover=turnover,
                lim_up=lim_up, lim_dn=lim_dn, index=idx, calendar=calendar)


def load_panel(scratch: str, rebuild: bool = False) -> dict:
    cache = os.path.join(scratch, "panel.pkl")
    if os.path.exists(cache) and not rebuild:
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    p = build_panel(scratch)
    with open(cache, "wb") as fh:
        pickle.dump(p, fh)
    return p


if __name__ == "__main__":
    import sys
    scratch = sys.argv[1]
    p = load_panel(scratch, rebuild=True)
    c = p["close"]
    print(f"symbols={c.shape[1]}  sessions={c.shape[0]}  "
          f"{c.index[0].date()} .. {c.index[-1].date()}")
    alive = c.notna().sum(axis=1)
    for y in range(2006, 2027, 2):
        s = alive[alive.index.year == y]
        if len(s):
            print(f"  {y}: median names with a price = {int(s.median())}")
    dead = [s for s in c.columns if c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    print(f"symbols whose series ENDS early (delisted/suspended) = {len(dead)} "
          f"of {c.shape[1]}")
    print("VNINDEX:", p["index"].index[0].date(), "..", p["index"].index[-1].date(),
          "last", float(p["index"].iloc[-1]))
