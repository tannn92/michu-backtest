"""Composite + overlay machinery for `vn-quality-value-overlay-2026-09` (PREREG §5, §8).

Nothing here calls ``shift(-n)``. The only forward-looking function in the campaign is
``gy_factors.oracle_signal``, which is a simulator QA probe imported by the harness and is
never a candidate.

Formula strings are the contract with QA; they are quoted verbatim in PREREG §5/§8.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SMA_WIN = 200
WINSOR_Z = 3.0


# ===========================================================================
# COMPOSITE (PREREG §5)
# ===========================================================================
def _rank_pct(s: pd.Series) -> pd.Series:
    return s.rank(pct=True)


def _z(s: pd.Series, cap: float = WINSOR_Z) -> pd.Series:
    sd = s.std()
    if not np.isfinite(sd) or sd == 0:
        return pd.Series(np.nan, index=s.index)
    return ((s - s.mean()) / sd).clip(-cap, cap)


def composite_frame(parts: dict, pool: dict, calendar: pd.DatetimeIndex,
                    columns, mode: str = "rank", require_all: bool = True
                    ) -> pd.DataFrame:
    """QV_d = mean over the 3 parts of rank_pct(part, members of P_d).

    ``parts`` = {name: (frame, long_high)}. A part with ``long_high=False`` is negated
    before ranking, so a high QV always means "more of what the look wants".
    ``require_all=False`` (sensitivity S3) averages whatever parts are finite for a name —
    a financial, which has no gross_profit / accrual, is then scored on B/M alone.
    """
    out = pd.DataFrame(np.nan, index=calendar, columns=columns)
    for d, names in pool.items():
        cols, n_ok = [], None
        for _, (fr, long_high) in parts.items():
            v = fr.loc[d, [x for x in names if x in fr.columns]]
            v = v.reindex(names)
            v = v if long_high else -v
            r = _rank_pct(v.dropna()) if mode == "rank" else _z(v.dropna())
            cols.append(r.reindex(names))
        m = pd.concat(cols, axis=1)
        if require_all:
            qv = m.mean(axis=1).where(m.notna().all(axis=1))
        else:
            qv = m.mean(axis=1).where(m.notna().any(axis=1))
        qv = qv.dropna()
        if len(qv):
            out.loc[d, qv.index] = qv.to_numpy()
    return out


def topn_legs(sig: pd.DataFrame, pool: dict, n: int = 20) -> dict:
    """Fixed-size long leg (sensitivity S2): the n highest QV names in the pool."""
    legs = {}
    for d, names in pool.items():
        s = sig.loc[d, names].dropna()
        if len(s) < n:
            continue
        legs[d] = list(s.sort_values(ascending=False).index[:n])
    return legs


# ===========================================================================
# OVERLAY (PREREG §8)
# ===========================================================================
def sma_state(px: pd.Series, win: int = SMA_WIN) -> pd.Series:
    """state_t = 1[close_t > SMA(close, win)_t]; NaN until the average is warm."""
    sma = px.rolling(win, min_periods=win).mean()
    st = (px > sma).astype(float)
    return st.where(sma.notna())


def monthend_state(state: pd.Series) -> pd.Series:
    """Read the SAME state only on the last session of each calendar month, carry it."""
    idx = state.index
    last = pd.Series(idx, index=idx).groupby([idx.year, idx.month]).last().to_numpy()
    m = pd.Series(np.nan, index=idx)
    m.loc[pd.DatetimeIndex(last)] = state.reindex(pd.DatetimeIndex(last)).to_numpy()
    return m.ffill()


def apply_overlay(ret: pd.Series, state: pd.Series, c_buy: float, c_sell: float,
                  t2: bool = True, extra_delay: int = 0) -> dict:
    """Long/flat overlay on a book's daily NET return series (PREREG §8c/§8d).

    desired[f] = state[f-1-extra_delay]  -> the position wanted at the fill on day f
    held during ret[j] = position after the fill on day j-1
    so the position governing ret[j] is state[j-2-extra_delay]: decide at the close of t,
    fill at the close of t+1, earn from t+1 onwards. Cost is charged on the fill day.
    T+2: a sell is blocked if fewer than 2 sessions have passed since this overlay's own buy.
    """
    idx = ret.index
    s = state.reindex(idx)
    desired = s.shift(1 + extra_delay).to_numpy()
    rv = ret.to_numpy(dtype=float)
    n = len(idx)
    pos_after = np.zeros(n)
    cost = np.zeros(n)
    cur, last_buy = 0.0, -10 ** 9
    n_buy = n_sell = n_block = 0
    first = None
    for f in range(n):
        d = desired[f]
        if np.isfinite(d):
            if first is None:
                first = f
            if d == 1.0 and cur == 0.0:
                cur, last_buy = 1.0, f
                cost[f] += c_buy
                n_buy += 1
            elif d == 0.0 and cur == 1.0:
                if (not t2) or f >= last_buy + 2:
                    cur = 0.0
                    cost[f] += c_sell
                    n_sell += 1
                else:
                    n_block += 1
        pos_after[f] = cur
    if first is None:
        return {}
    held = np.concatenate([[0.0], pos_after[:-1]])
    net = pd.Series(held[first:] * np.nan_to_num(rv[first:]) - cost[first:], index=idx[first:])
    return dict(net=net, pos=pd.Series(held[first:], index=idx[first:]),
                n_buy=n_buy, n_sell=n_sell, n_blocked=n_block,
                switches=n_buy + n_sell, cost_total=float(cost[first:].sum()),
                time_in_market=float(np.nanmean(held[first:])))
