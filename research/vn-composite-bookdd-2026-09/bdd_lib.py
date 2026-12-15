"""Book-level drawdown controls for `vn-composite-bookdd-2026-09` (PREREG §6).

Nothing here calls ``shift(-n)``. Every control reads the SHADOW book's NAV through the
close of session ``t`` and is filled at the close of ``t+1`` (``extra_delay`` adds further
sessions). The single forward-looking helper in the campaign is
``gy_factors.oracle_signal``, a simulator QA probe imported by the harness, never a
candidate.

Timing contract (identical to ``qvo_lib.apply_overlay``, which ``apply_state`` reproduces
bit-for-bit — the harness asserts this):

    desired[f] = state[f - 1 - extra_delay]     # what we want to hold after the fill on f
    held[j]    = pos_after[j - 1]               # position earning ret[j]
    => the position governing ret[j] is state[j - 2 - extra_delay]

Cost is charged on the fill day. T+2: a SELL (or an exposure REDUCTION) is blocked if fewer
than 2 sessions have passed since this control's own BUY (or exposure INCREASE) fill; the
desired state is re-evaluated every session, so a blocked sell that no longer triggers is
simply never executed (PREREG §6).

Formula strings are the contract with QA; they are quoted verbatim in PREREG §6.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ANN = 252
SMA_REENTRY = 100          # PREREG §6-A1: re-entry when NAV crosses back above SMA100(NAV)
VOL_WIN, VOL_MIN = 60, 40  # PREREG §6-A2: realised vol60 of the shadow book


def _pack(idx, first, pos_after, cost, rv, fills, blocked, extra=None) -> dict:
    if first is None:
        return {}
    held = np.concatenate([[0.0], pos_after[:-1]])
    net = pd.Series(held[first:] * np.nan_to_num(rv[first:]) - cost[first:],
                    index=idx[first:])
    yrs = max(len(net) / ANN, 1e-9)
    out = dict(net=net,
               pos=pd.Series(held[first:], index=idx[first:]),
               fills=[(idx[f], d) for f, d in fills if f >= first],
               n_buy=sum(1 for _, d in fills if d > 0),
               n_sell=sum(1 for _, d in fills if d < 0),
               n_blocked=blocked,
               switches=len(fills),
               cost_total=float(cost[first:].sum()),
               cost_yr=float(cost[first:].sum()) / yrs,
               time_in_market=float(np.nanmean(held[first:])),
               first=first)
    if extra:
        out.update(extra)
    return out


# ===========================================================================
# A3 / Arm C / X2 — a 0/1 state series (this reproduces qvo_lib.apply_overlay)
# ===========================================================================
def apply_state(ret: pd.Series, state: pd.Series, c_buy: float, c_sell: float,
                t2: bool = True, extra_delay: int = 0) -> dict:
    """Long/flat control driven by a pre-computed 0/1 state on the book's NET returns."""
    idx = ret.index
    s = state.reindex(idx)
    desired = s.shift(1 + extra_delay).to_numpy(dtype=float)
    rv = ret.to_numpy(dtype=float)
    n = len(idx)
    pos_after = np.zeros(n)
    cost = np.zeros(n)
    cur, last_buy = 0.0, -10 ** 9
    fills: list[tuple[int, float]] = []
    blocked = 0
    first = None
    for f in range(n):
        d = desired[f]
        if np.isfinite(d):
            if first is None:
                first = f
            if d == 1.0 and cur == 0.0:
                cur, last_buy = 1.0, f
                cost[f] += c_buy
                fills.append((f, 1.0))
            elif d == 0.0 and cur == 1.0:
                if (not t2) or f >= last_buy + 2:
                    cur = 0.0
                    cost[f] += c_sell
                    fills.append((f, -1.0))
                else:
                    blocked += 1
        pos_after[f] = cur
    return _pack(idx, first, pos_after, cost, rv, fills, blocked)


def nav_sma_state(nav: pd.Series, win: int) -> pd.Series:
    """A3: state_t = 1[NAV_t > SMA(NAV, win)_t]; INERT (=1) until the average is warm.

    PREREG §4g: a control that needs history OF THE BOOK is inert, not in cash, while it
    warms — otherwise A3 would sit in cash for its first `win` sessions and the arms would
    not share a window.
    """
    sma = nav.rolling(win, min_periods=win).mean()
    st = (nav > sma).astype(float)
    return st.where(sma.notna(), 1.0)


def monthend_state(state: pd.Series, offset: int = 0) -> pd.Series:
    """Arm C: read `state` only on the session `offset` sessions from each month end.

    offset = 0 is the last session of the calendar month (the frozen primary); +k reads k
    sessions later (into the next month), -k reads k sessions earlier. The value is carried
    forward until the next anchor. offset=0 reproduces ``qvo_lib.monthend_state``.
    """
    idx = state.index
    pos = pd.Series(np.arange(len(idx)), index=idx)
    last = pos.groupby([idx.year, idx.month]).last().to_numpy()
    anchor = np.clip(last + offset, 0, len(idx) - 1)
    anchor = np.unique(anchor)
    m = pd.Series(np.nan, index=idx)
    m.iloc[anchor] = state.to_numpy(dtype=float)[anchor]
    return m.ffill()


# ===========================================================================
# A1 — trailing stop on book NAV (PREREG §6-A1)
# ===========================================================================
def trailing_stop(ret: pd.Series, nav: pd.Series, theta: float,
                  c_buy: float, c_sell: float, sma_win: int = SMA_REENTRY,
                  t2: bool = True, extra_delay: int = 0,
                  reentry: str = "sma", reentry_days: set | None = None) -> dict:
    """peak = running max of NAV since the last buy fill; SELL when NAV/peak-1 <= -theta.

    Re-entry (frozen primary, ``reentry='sma'``): NAV_t > SMA100(NAV)_t. Variant
    ``reentry='rebal'``: the next quarterly rebalance fill day (``reentry_days``).
    The book starts INVESTED and pays one ``c_buy``; the peak resets to NAV at each buy fill.
    """
    idx = ret.index
    navv = nav.reindex(idx).to_numpy(dtype=float)
    sma = nav.reindex(idx).rolling(sma_win, min_periods=sma_win).mean().to_numpy(dtype=float)
    rv = ret.to_numpy(dtype=float)
    n = len(idx)
    lag = 1 + extra_delay
    pos_after = np.zeros(n)
    cost = np.zeros(n)
    fills: list[tuple[int, float]] = []
    blocked = 0
    n_stop_hits = 0
    cur, peak, last_buy, first = 0.0, np.nan, -10 ** 9, None
    rd = reentry_days or set()
    for f in range(n):
        info = f - lag                       # information set: NAV through close of `info`
        if info < 0:
            pos_after[f] = cur
            continue
        if first is None:                    # start invested at the first actionable fill
            first = f
            cur, last_buy = 1.0, f
            cost[f] += c_buy
            fills.append((f, 1.0))
            peak = navv[f] if np.isfinite(navv[f]) else np.nan
            pos_after[f] = cur
            continue
        if cur == 1.0:
            if np.isfinite(navv[info]):
                peak = navv[info] if not np.isfinite(peak) else max(peak, navv[info])
            if (np.isfinite(peak) and np.isfinite(navv[info])
                    and navv[info] / peak - 1.0 <= -theta):
                n_stop_hits += 1
                if (not t2) or f >= last_buy + 2:
                    cur = 0.0
                    cost[f] += c_sell
                    fills.append((f, -1.0))
                else:
                    blocked += 1
        else:
            if reentry == "sma":
                want = bool(np.isfinite(sma[info]) and np.isfinite(navv[info])
                            and navv[info] > sma[info])
            else:
                want = f in rd
            if want:
                cur, last_buy = 1.0, f
                cost[f] += c_buy
                fills.append((f, 1.0))
                peak = navv[f] if np.isfinite(navv[f]) else np.nan
        pos_after[f] = cur
    return _pack(idx, first, pos_after, cost, rv, fills, blocked,
                 extra=dict(n_stop_hits=n_stop_hits))


# ===========================================================================
# A2 — volatility target on the book (PREREG §6-A2)
# ===========================================================================
def vol_target(ret: pd.Series, target: float, c_buy: float, c_sell: float,
               win: int = VOL_WIN, minp: int = VOL_MIN, t2: bool = True,
               extra_delay: int = 0) -> dict:
    """e = min(1, target / vol60(ann)) recomputed at each month end, held in between.

    Never levered (long-only spot). Inert (e = 1) until vol60 is warm. Cost on a change
    ``de`` is ``de * c_buy`` (increase) or ``|de| * c_sell`` (decrease).
    """
    idx = ret.index
    vol = ret.rolling(win, min_periods=minp).std() * np.sqrt(ANN)
    e_raw = np.minimum(1.0, target / vol.replace(0.0, np.nan))
    e_raw = e_raw.where(np.isfinite(e_raw)).fillna(1.0).clip(0.0, 1.0)
    pos = pd.Series(np.arange(len(idx)), index=idx)
    last = pos.groupby([idx.year, idx.month]).last().to_numpy()
    e_dec = pd.Series(np.nan, index=idx)
    e_dec.iloc[last] = e_raw.to_numpy(dtype=float)[last]
    e_dec = e_dec.ffill().fillna(1.0)          # inert before the first month-end decision
    dec = e_dec.to_numpy(dtype=float)
    rv = ret.to_numpy(dtype=float)
    n = len(idx)
    lag = 1 + extra_delay
    pos_after = np.zeros(n)
    cost = np.zeros(n)
    fills: list[tuple[int, float]] = []
    blocked = 0
    cur, last_incr, first = 0.0, -10 ** 9, None
    for f in range(n):
        info = f - lag
        if info < 0:
            pos_after[f] = cur
            continue
        if first is None:
            first = f
        d = dec[info]
        if d > cur + 1e-9:
            cost[f] += (d - cur) * c_buy
            fills.append((f, d - cur))
            cur, last_incr = d, f
        elif d < cur - 1e-9:
            if (not t2) or f >= last_incr + 2:
                cost[f] += (cur - d) * c_sell
                fills.append((f, d - cur))
                cur = d
            else:
                blocked += 1
        pos_after[f] = cur
    out = _pack(idx, first, pos_after, cost, rv, fills, blocked)
    if out:
        out["mean_exposure"] = out["time_in_market"]
        out["e_series"] = pd.Series(pos_after[first:], index=idx[first:])
    return out


# ===========================================================================
# 7i FILL BRACKET (PREREG §11-9)
# ===========================================================================
def bracket_adjust(net: pd.Series, fills, gap_hi: pd.Series, gap_lo: pd.Series,
                   gap_open: pd.Series, mode: str) -> pd.Series:
    """Re-price every fill at the fill day's OPEN, or adversely (buy HIGH / sell LOW).

    gap_hi[f]   = r_high_proxy[f] - r_close_proxy[f]  >= 0   (cost of buying at the high)
    gap_lo[f]   = r_close_proxy[f] - r_low_proxy[f]   >= 0   (cost of selling at the low)
    gap_open[f] = r_open_proxy[f]  - r_close_proxy[f]        (signed)

    A fill of size |d| pays |d| x gap on its fill day. ``fills`` carry TIMESTAMPS. The
    proxies are EW over the book's target set: a proxy for the NAV path, not the NAV path
    itself (declared, PREREG §15).
    """
    idx = net.index
    ghi = gap_hi.reindex(idx).fillna(0.0)
    glo = gap_lo.reindex(idx).fillna(0.0)
    gop = gap_open.reindex(idx).fillna(0.0)
    arr = net.to_numpy(dtype=float).copy()
    loc = {t: i for i, t in enumerate(idx)}
    ghi_v, glo_v, gop_v = ghi.to_numpy(float), glo.to_numpy(float), gop.to_numpy(float)
    for t, d in fills:
        j = loc.get(t)
        if j is None:
            continue
        if mode == "adverse":
            arr[j] -= abs(d) * (ghi_v[j] if d > 0 else glo_v[j])
        elif mode == "open":
            arr[j] -= abs(d) * (gop_v[j] if d > 0 else -gop_v[j])
        else:
            raise ValueError(mode)
    return pd.Series(arr, index=idx)
