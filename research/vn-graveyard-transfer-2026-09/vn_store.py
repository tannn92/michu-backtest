"""Build the VN daily panel from ``data_store/stock_vn`` (PREREG §3).

This is the ONLY new data-layer code in the campaign. It emits exactly the dict that
``research/opus5-sweep-2026-08/vn-factors/vn_panel.py`` emits, and writes it to
``<scratch>/panel.pkl`` — which is the cache path ``vn_panel.load_panel`` reads. So the
parent campaign's ``Study`` / ``vn_sim.simulate`` / ``vn_factors.*`` all run unchanged on
this store, and this campaign's frictions are bit-identical to the campaign whose KILLs it
is trying to overturn (PREREG §4).

Differences vs the parent's ``vn_panel`` — both declared in PREREG:
 * input is ``data_store/stock_vn/<SYM>/1d/YYYYMM.parquet`` (thousand VND, ts in ms)
   instead of the parent's scratch fetch (VND); prices are multiplied by 1000 so every
   inherited constant (MIN_TURNOVER=1e9 VND, MIN_PRICE=1000 VND) keeps its meaning;
 * price-limit bands are PER EXCHANGE (the universe is no longer HOSE-only):
   HSX 5->7 %, HNX 7->10 %, UPCOM 10->15 %, all widened 2013-01-15; the DELISTED bucket
   (venue unknown) gets the HSX schedule = the narrowest band = the conservative choice
   for a long-only book (it blocks more SELLS);
 * leading ``volume == 0`` rows are dropped before a symbol's first print (VCI serves a
   fake flat pre-listing pad — vn-etf-overlay DATA-fact). This matters MORE now that the
   store is being spliced VCI-into-SSI: the pad can appear mid-file.

PROVIDER FACT (2026-09-02, coordinator): the primary source is now **SSI iBoard**, which
**omits a symbol's non-trading sessions** entirely, where VCI padded them as flat vol=0
bars (52-symbol comparison: 26,113 VCI-only rows, 98.5% of them vol=0). The reindex +
ffill below is therefore no longer cosmetic — it is what makes an SSI series and a VCI
series mean the same thing, and what stops `eligibility` / `turnover` / the limit bands
from being computed on a calendar that differs per symbol and per provider. A filled
session is: close carried forward, **volume 0** (never carried forward), and
**high = low = close** — no trading happened, so there is no intraday range. That last
point is what keeps `clv10` (PREREG §2-L6) from re-counting a stale bar's shape ten times.
"""
from __future__ import annotations

import glob
import os
import pickle

import numpy as np
import pandas as pd

# --- conventions inherited from vn_panel.py (do not change without a PREREG deviation) ---
FFILL_LIMIT = 10
LIMIT_WIDEN_DATE = pd.Timestamp("2013-01-15")
LIMIT_TOL = 0.9899          # a lock is detected at >= 98.99 % of the band (tick grid)
MIN_SESSIONS = 60           # a symbol with fewer real sessions is not carried

# PREREG §4c. (band before 2013-01-15, band from 2013-01-15)
EXCHANGE_BANDS = {
    "HSX": (0.05, 0.07),
    "HNX": (0.07, 0.10),
    "UPCOM": (0.10, 0.15),
}
DEFAULT_BAND = EXCHANGE_BANDS["HSX"]        # DELISTED / unknown venue -> narrowest

STORE = "data_store/stock_vn"
SCALE_TO_VND = 1000.0       # data_store holds VCI prices x0.001 (thousand VND)


# ---------------------------------------------------------------------------
def read_symbol(root: str, sym: str) -> pd.DataFrame | None:
    """Concatenate a symbol's monthly parquets -> de-duplicated, sorted daily frame."""
    files = sorted(glob.glob(os.path.join(root, sym, "1d", "*.parquet")))
    if not files:
        return None
    parts = []
    for f in files:
        try:
            parts.append(pd.read_parquet(f))
        except Exception:                                    # corrupt / partial write
            continue
    if not parts:
        return None
    df = pd.concat(parts, ignore_index=True)
    if df.empty or "ts" not in df.columns:
        return None
    df["dt"] = pd.to_datetime(df["ts"].astype("int64"), unit="ms")
    df = df.drop_duplicates("ts").sort_values("dt").set_index("dt")
    return df


def _first_real_print(df: pd.DataFrame) -> pd.DataFrame:
    """Drop the leading zero-volume pad VCI serves before a listing (PREREG §3-4)."""
    if "volume" not in df.columns:
        return df
    live = df["volume"].fillna(0.0) > 0
    if not live.any():
        return df.iloc[0:0]
    return df.loc[live.idxmax():]


def load_listing(root: str = STORE, listing_csv: str | None = None) -> pd.DataFrame:
    if listing_csv is None:
        cands = sorted(glob.glob(os.path.join(root, "_meta", "listing_*.csv")))
        if not cands:
            raise FileNotFoundError(f"no listing_*.csv under {root}/_meta")
        listing_csv = cands[-1]
    lst = pd.read_csv(listing_csv)
    lst["symbol"] = lst["symbol"].astype(str).str.strip().str.upper()
    return lst


# ---------------------------------------------------------------------------
def build_panel(root: str = STORE, index_symbol: str = "VNINDEX",
                listing_csv: str | None = None, verbose: bool = True) -> dict:
    lst = load_listing(root, listing_csv)
    stocks = lst[lst["type"] == "STOCK"]
    exch = dict(zip(stocks["symbol"], stocks["exchange"].astype(str)))

    idx_df = read_symbol(root, index_symbol)
    if idx_df is None or idx_df.empty:
        raise FileNotFoundError(f"{index_symbol} missing from {root} — cannot build the "
                                "session calendar")
    idx = idx_df["close"].astype(float)
    idx = idx[idx > 0]
    calendar = idx.index

    have = {os.path.basename(p) for p in glob.glob(os.path.join(root, "*"))}
    symbols = [s for s in sorted(exch) if s in have]

    closes, volumes, highs, lows, opens, tradeds = {}, {}, {}, {}, {}, {}
    skipped = 0
    off_calendar = 0
    for sym in symbols:
        df = read_symbol(root, sym)
        if df is None or df.empty:
            skipped += 1
            continue
        df = _first_real_print(df)
        c = df["close"].astype(float) * SCALE_TO_VND
        c = c[c > 0]
        if len(c) < MIN_SESSIONS:
            skipped += 1
            continue
        lo_d, hi_d = c.index[0], c.index[-1]
        win = calendar[(calendar >= lo_d) & (calendar <= hi_d)]
        if len(win) < MIN_SESSIONS:
            skipped += 1
            continue
        off_calendar += int((~c.index.isin(calendar)).sum())
        c_win = c.reindex(win)
        traded = c_win.notna()                       # a REAL print on this session
        tradeds[sym] = traded.reindex(calendar, fill_value=False)
        closes[sym] = c_win.ffill(limit=FFILL_LIMIT).reindex(calendar)
        volumes[sym] = df["volume"].astype(float).reindex(win).fillna(0.0).reindex(calendar)
        for name, store in (("high", highs), ("low", lows), ("open", opens)):
            if name in df.columns:
                s = (df[name].astype(float) * SCALE_TO_VND).reindex(win)
                store[sym] = s.where(traded).reindex(calendar)

    if not closes:
        raise RuntimeError(f"no usable STOCK symbols found under {root}")

    close = pd.DataFrame(closes).sort_index(axis=1)
    cols = close.columns
    volume = pd.DataFrame(volumes).reindex(columns=cols)
    traded = pd.DataFrame(tradeds).reindex(columns=cols).fillna(False).astype(bool)
    # On a FILLED session (SSI omitted it / the symbol did not trade) there is no
    # intraday range: H = L = C. Carrying the previous bar's H/L forward instead would
    # make clv10 average the same stale bar shape up to ten times, and would hand
    # nearhigh252 a high the tape never printed on that session.
    high = pd.DataFrame(highs).reindex(columns=cols).where(traded, close).fillna(close)
    low = pd.DataFrame(lows).reindex(columns=cols).where(traded, close).fillna(close)
    open_ = pd.DataFrame(opens).reindex(columns=cols).where(traded, close).fillna(close)

    # fill_method=None is explicit, not a behaviour change: the mask on the next
    # line drops every cell a pad could have touched (a padded value survives only
    # where close[t-1] is NaN, which the mask removes). Identical to vn_panel.
    ret = close.pct_change(fill_method=None)
    ret = ret.where(close.notna() & close.shift(1).notna())     # both ends must exist
    turnover = close * volume                                    # VND traded per session

    # --- per-exchange price-limit bands (PREREG §4c) -----------------------
    pre = np.array([EXCHANGE_BANDS.get(exch.get(s, ""), DEFAULT_BAND)[0] for s in cols])
    post = np.array([EXCHANGE_BANDS.get(exch.get(s, ""), DEFAULT_BAND)[1] for s in cols])
    is_post = np.asarray(calendar >= LIMIT_WIDEN_DATE)[:, None]
    band = pd.DataFrame(np.where(is_post, post[None, :], pre[None, :]),
                        index=calendar, columns=cols)
    thr = band * LIMIT_TOL
    lim_up = (ret >= thr) & ret.notna()
    lim_dn = (ret <= -thr) & ret.notna()

    if verbose:
        avail = close.notna()
        n_av = int(avail.sum().sum())
        filled = int((avail & ~traded).sum().sum())
        print(f"[vn_store] symbols kept {close.shape[1]} (skipped {skipped}) · "
              f"sessions {close.shape[0]} · {calendar[0].date()}..{calendar[-1].date()}")
        print(f"[vn_store] stock-days {n_av:,} · FILLED (no print, ffilled close, vol 0) "
              f"{filled:,} = {filled / max(n_av, 1):.1%} · source rows off the master "
              f"calendar (dropped) {off_calendar:,}")

    return dict(close=close, volume=volume, ret=ret, turnover=turnover,
                lim_up=lim_up, lim_dn=lim_dn, index=idx, calendar=calendar,
                high=high, low=low, open=open_, band=band, exchange=exch,
                traded=traded, off_calendar=off_calendar)


def build_and_cache(scratch: str, root: str = STORE, rebuild: bool = False,
                    **kw) -> dict:
    """Write the panel to <scratch>/panel.pkl == the path vn_panel.load_panel reads."""
    os.makedirs(scratch, exist_ok=True)
    cache = os.path.join(scratch, "panel.pkl")
    if os.path.exists(cache) and not rebuild:
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    p = build_panel(root, **kw)
    with open(cache, "wb") as fh:
        pickle.dump(p, fh, protocol=4)
    return p


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    scratch = sys.argv[1]
    root = sys.argv[2] if len(sys.argv) > 2 else STORE
    p = build_and_cache(scratch, root, rebuild=True)
    c, m = p["close"], p["close"].notna()
    print(f"symbols={c.shape[1]}  sessions={c.shape[0]}  "
          f"{c.index[0].date()}..{c.index[-1].date()}")
    alive = m.sum(axis=1)
    for y in range(2009, 2027, 2):
        s = alive[alive.index.year == y]
        if len(s):
            print(f"  {y}: median names with a price = {int(s.median())}")
    last = c.index[-1] - pd.Timedelta(days=30)
    dead = [s for s in c.columns if c[s].last_valid_index() is not None
            and c[s].last_valid_index() < last]
    print(f"series ENDING early (delisted/suspended) = {len(dead)}/{c.shape[1]} "
          f"({len(dead) / c.shape[1]:.0%})  <- survivorship control")
    n = int(m.sum().sum())
    print(f"price-limit locks: UP {int(p['lim_up'].sum().sum()) / n:.2%} of stock-days, "
          f"DOWN {int(p['lim_dn'].sum().sum()) / n:.2%}  (n={n:,} stock-days)")
    bad = int(((p["ret"].abs() > p["band"] * 1.02) & p["ret"].notna()).sum().sum())
    print(f"returns beyond the band by >2% (adjustment artifacts / wrong venue): "
          f"{bad} ({bad / max(n, 1):.3%})")
    print(f"{p['index'].name or 'INDEX'}: {p['index'].index[0].date()}.."
          f"{p['index'].index[-1].date()}  last {float(p['index'].iloc[-1]):,.2f}")
