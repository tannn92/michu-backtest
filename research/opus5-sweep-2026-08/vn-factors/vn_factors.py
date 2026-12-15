"""Point-in-time universe + the three factor signals, exactly as pre-registered.

See PREREG.md §3 (universe) and §1 (signals). Nothing here looks past the signal date.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# --- PRE-REGISTERED PRIMARY PARAMETERS -------------------------------------
TURN_WIN = 60                 # sessions for the median-turnover liquidity screen
MIN_TURNOVER = 1_000_000_000  # VND/day median  (prices are in VND, so close*volume=VND)
MIN_PRICE = 1_000             # VND
TOP_N = 100                   # universe size
MIN_NAMES = 50                # skip a rebalance below this many eligible names
HIST_MOM = 252                # sessions of history required for F1/F3
HIST_REV = 126                # ... for F2
QUINTILE = 5


def _rebal_dates(cal: pd.DatetimeIndex, freq: str) -> list[pd.Timestamp]:
    s = pd.Series(cal, index=cal)
    if freq == "M":
        g = s.groupby([cal.year, cal.month]).last()
    elif freq == "W":
        iso = cal.isocalendar()
        g = s.groupby([iso["year"].values, iso["week"].values]).last()
    else:
        raise ValueError(freq)
    return [pd.Timestamp(x) for x in g.tolist()]


def eligibility(panel: dict, hist: int, turn_win: int = TURN_WIN,
                min_turn: float = MIN_TURNOVER, min_price: float = MIN_PRICE):
    """(eligible mask, median-turnover frame) -- both point-in-time as of each row."""
    close, turn = panel["close"], panel["turnover"]
    avail = close.notna()
    hist_ok = avail.rolling(hist, min_periods=hist).sum() >= 0.9 * hist
    medturn = turn.rolling(turn_win, min_periods=int(0.6 * turn_win)).median()
    elig = avail & hist_ok & (medturn >= min_turn) & (close >= min_price)
    return elig, medturn


def universe_at(elig: pd.DataFrame, medturn: pd.DataFrame, dates, top_n: int = TOP_N,
                min_names: int = MIN_NAMES) -> dict:
    out = {}
    for d in dates:
        row = medturn.loc[d].where(elig.loc[d])
        row = row.dropna()
        if len(row) < min_names:
            continue
        out[d] = list(row.nlargest(min(top_n, len(row))).index)
    return out


# --- signals (value at row t uses only data up to and including t) ----------
def sig_momentum(panel: dict, lookback: int = 252, skip: int = 21) -> pd.DataFrame:
    c = panel["close"]
    return c.shift(skip) / c.shift(lookback) - 1.0


def sig_reversal(panel: dict, window: int = 5) -> pd.DataFrame:
    c = panel["close"]
    return c / c.shift(window) - 1.0


def sig_lowvol(panel: dict, window: int = 126) -> pd.DataFrame:
    return panel["ret"].rolling(window, min_periods=int(0.8 * window)).std()


def quantile_legs(sig: pd.DataFrame, uni: dict, q: int = QUINTILE,
                  long_high: bool = True) -> tuple[dict, dict]:
    """-> (long targets, short targets) as {date: [syms]} using q-tiles of the universe."""
    longs, shorts = {}, {}
    for d, names in uni.items():
        s = sig.loc[d, names].dropna()
        if len(s) < q * 4:
            continue
        k = max(int(round(len(s) / q)), 1)
        ordered = s.sort_values(ascending=False)
        hi, lo = list(ordered.index[:k]), list(ordered.index[-k:])
        longs[d], shorts[d] = (hi, lo) if long_high else (lo, hi)
    return longs, shorts


def ew_universe_targets(uni: dict) -> dict:
    return {d: list(n) for d, n in uni.items()}


def index_equity(panel: dict, start, end) -> pd.Series:
    ix = panel["index"]
    ix = ix[(ix.index >= start) & (ix.index <= end)]
    return ix / ix.iloc[0]


def ls_spread(panel: dict, longs: dict, shorts: dict, lag: int = 1) -> pd.Series:
    """Gross EW long-minus-short daily spread (paper number: no borrow exists in VN)."""
    ret = panel["ret"]
    cal = ret.index
    pos = {d: i for i, d in enumerate(cal)}
    dates = sorted(set(longs) & set(shorts))
    w_l = pd.DataFrame(0.0, index=cal, columns=ret.columns)
    w_s = pd.DataFrame(0.0, index=cal, columns=ret.columns)
    for j, d in enumerate(dates):
        # filled at the CLOSE of day a -> the first return earned is row a+1, and the
        # line is held through the close of the next fill day (inclusive).
        a = pos[d] + lag
        b = pos[dates[j + 1]] + lag if j + 1 < len(dates) else len(cal) - 1
        if a >= b or a + 1 >= len(cal):
            continue
        sl = slice(a + 1, min(b + 1, len(cal)))
        if longs[d]:
            w_l.iloc[sl, w_l.columns.get_indexer(longs[d])] = 1.0 / len(longs[d])
        if shorts[d]:
            w_s.iloc[sl, w_s.columns.get_indexer(shorts[d])] = 1.0 / len(shorts[d])
    r = ret.fillna(0.0)
    return (w_l * r).sum(axis=1) - (w_s * r).sum(axis=1)


def split_dates(cal: pd.DatetimeIndex, start, frac: float = 0.60):
    c = cal[cal >= start]
    cut = c[int(len(c) * frac)]
    return c[0], cut, c[-1]


def ann_stats(r: pd.Series, ann: int = 252) -> tuple[float, float]:
    if r.std() == 0 or len(r) < 20:
        return float("nan"), float("nan")
    return float(r.mean() * ann), float(r.mean() / r.std() * np.sqrt(ann))
