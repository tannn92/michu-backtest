"""Event -> book machinery for `vn-pead-2026-09` (PREREG §5, §6, §7c). Formulas FROZEN.

Nothing here calls ``shift(-n)``. The only forward-looking function used anywhere in the
campaign is ``gy_factors.oracle_signal``, a simulator QA probe imported by the harness and
never a candidate.

Three things live here and nothing else:
  1. the trailing-cohort ranking (PREREG §5) — the PIT-clean cross-section of an event study;
  2. the event -> calendar-time target sets (PREREG §6.1);
  3. the EPISODE wrapper (PREREG §6.2) around the INHERITED, UNMODIFIED
     ``vn_sim.simulate``: that simulator cannot express "hold cash", so a book with a gap is
     run as a sequence of continuous episodes whose equity curves are chained, paying a full
     exit on each episode end and a full entry on each episode start. That is strictly more
     expensive than a continuous book, never less.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors"))
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

from vn_sim import Frictions, simulate                                # noqa: E402

# --- frozen constants (PREREG §3b, §5, §6) ---------------------------------
LAG_MIN, LAG_MAX = 15, 120       # event sanity window, days after fiscal period end
REF_DAYS = 365                   # trailing ranking cohort
MIN_REF = 50                     # minimum cohort size
LONG_Q, MIRROR_Q = 0.80, 0.20    # quintile cut-offs
H_PRIMARY, H_SECONDARY = 60, 20  # holding horizons, sessions


# ===========================================================================
# 1. QUALIFICATION + RANKING
# ===========================================================================
def pool_membership(ev: pd.DataFrame, cal: pd.DatetimeIndex, uni: dict) -> np.ndarray:
    """True where the event's symbol is in the most recent monthly top-N as of `t`."""
    ud = sorted(uni)
    if not ud:
        return np.zeros(len(ev), dtype=bool)
    keys = np.array([d.value for d in ud])
    sets = [set(uni[d]) for d in ud]
    out = np.zeros(len(ev), dtype=bool)
    i_t = ev["i_t"].to_numpy()
    syms = ev["symbol"].to_numpy()
    valid = i_t >= 0
    tv = np.where(valid, cal.to_numpy()[np.clip(i_t, 0, len(cal) - 1)].astype("datetime64[ns]"),
                  np.datetime64("NaT")).astype("datetime64[ns]").astype("int64")
    j = np.searchsorted(keys, tv, side="right") - 1
    for n in range(len(ev)):
        if valid[n] and j[n] >= 0:
            out[n] = syms[n] in sets[j[n]]
    return out


def rank_in_cohort(ev: pd.DataFrame, col: str, ref_days: int = REF_DAYS,
                   min_ref: int = MIN_REF) -> pd.Series:
    """rank_pct of `col` within ref(t) = qualifying events with t' in (t - ref_days, t].

    Matches ``pandas.Series.rank(pct=True)`` (average method for ties) computed on that
    cohort. NaN where the cohort is smaller than `min_ref` or the value is not finite.
    Events must arrive sorted by `t` (the caller sorts).
    """
    t = ev["t"].to_numpy(dtype="datetime64[ns]")
    v = pd.to_numeric(ev[col], errors="coerce").to_numpy(dtype=float)
    n = len(ev)
    lo_bound = t - np.timedelta64(ref_days, "D")
    lo = np.searchsorted(t, lo_bound, side="right")     # first index with t' > t - ref_days
    hi = np.searchsorted(t, t, side="right")            # one past the last index with t' <= t
    out = np.full(n, np.nan)
    for i in range(n):
        if not np.isfinite(v[i]):
            continue
        w = v[lo[i]:hi[i]]
        w = w[np.isfinite(w)]
        m = len(w)
        if m < min_ref:
            continue
        less = float((w < v[i]).sum())
        eq = float((w == v[i]).sum())            # includes the event itself
        out[i] = (less + (eq + 1.0) / 2.0) / m
    return pd.Series(out, index=ev.index)


def rank_in_quarter_cohort(ev: pd.DataFrame, col: str, min_ref: int = 20) -> pd.Series:
    """Sensitivity S3c: rank against the CURRENT fiscal period's announcers so far."""
    out = pd.Series(np.nan, index=ev.index)
    for _, g in ev.groupby("period", sort=False):
        g = g.sort_values("t")
        v = pd.to_numeric(g[col], errors="coerce").to_numpy(dtype=float)
        tt = g["t"].to_numpy(dtype="datetime64[ns]")
        hi = np.searchsorted(tt, tt, side="right")
        res = np.full(len(g), np.nan)
        for i in range(len(g)):
            if not np.isfinite(v[i]):
                continue
            w = v[:hi[i]]
            w = w[np.isfinite(w)]
            if len(w) < min_ref:
                continue
            less = float((w < v[i]).sum())
            eq = float((w == v[i]).sum())
            res[i] = (less + (eq + 1.0) / 2.0) / len(w)
        out.loc[g.index] = res
    return out


def resid_in_cohort(ev: pd.DataFrame, col: str, ctl_cols: list[str],
                    ref_days: int = REF_DAYS, min_ref: int = MIN_REF) -> pd.Series:
    """Rank-OLS residual of `col` on `ctl_cols` within each trailing cohort.

    Same rank-OLS as ``vnff_signals.residualize``; the cross-section of an event study is
    the trailing cohort, not a single session, so the regression pool is ref(t).
    """
    t = ev["t"].to_numpy(dtype="datetime64[ns]")
    n = len(ev)
    lo = np.searchsorted(t, t - np.timedelta64(ref_days, "D"), side="right")
    hi = np.searchsorted(t, t, side="right")
    y = pd.to_numeric(ev[col], errors="coerce").to_numpy(dtype=float)
    X = np.column_stack([pd.to_numeric(ev[c], errors="coerce").to_numpy(dtype=float)
                         for c in ctl_cols])
    out = np.full(n, np.nan)

    def _r01(a):
        r = pd.Series(a).rank().to_numpy()
        return (r - 0.5) / len(a)

    cache_key, cache = None, None
    for i in range(n):
        if not np.isfinite(y[i]) or not np.isfinite(X[i]).all():
            continue
        key = (lo[i], hi[i])
        if key != cache_key:
            sl = slice(lo[i], hi[i])
            yy, XX = y[sl], X[sl]
            ok = np.isfinite(yy) & np.isfinite(XX).all(axis=1)
            if ok.sum() < max(min_ref, XX.shape[1] * 5):
                cache_key, cache = key, None
                continue
            idx = np.arange(lo[i], hi[i])[ok]
            yr = _r01(yy[ok])
            Xr = np.column_stack([np.ones(ok.sum())] + [_r01(XX[ok, k])
                                                        for k in range(XX.shape[1])])
            try:
                beta, *_ = np.linalg.lstsq(Xr, yr, rcond=None)
            except np.linalg.LinAlgError:
                cache_key, cache = key, None
                continue
            res = yr - Xr @ beta
            cache_key, cache = key, dict(zip(idx.tolist(), res.tolist()))
        if cache is not None and i in cache:
            out[i] = cache[i]
    return pd.Series(out, index=ev.index)


# ===========================================================================
# 2. EVENT -> CALENDAR-TIME TARGETS
# ===========================================================================
def next_event_index(ev_all: pd.DataFrame, n_sessions: int) -> pd.Series:
    """i_t of the symbol's NEXT announcement (any quarter); n_sessions when there is none."""
    out = pd.Series(n_sessions, index=ev_all.index, dtype=int)
    for _, g in ev_all.groupby("symbol", sort=False):
        g = g.sort_values("i_t")
        nxt = g["i_t"].shift(-1).fillna(n_sessions).astype(int)
        out.loc[g.index] = nxt.to_numpy()
    return out


def active_sets(ev: pd.DataFrame, hold: int, n_sessions: int,
                nxt_col: str = "i_next") -> list[set]:
    """-> list[session index] = set of symbols whose event window covers that session.

    Window = [i_t, min(i_t + hold, i_next)) : held `hold` sessions, or until the name's
    next announcement, whichever comes first.
    """
    act: list[set] = [set() for _ in range(n_sessions)]
    for i0, i1, s in zip(ev["i_t"].to_numpy(), ev[nxt_col].to_numpy(),
                         ev["symbol"].to_numpy()):
        if i0 < 0:
            continue
        end = int(min(i0 + hold, i1, n_sessions))
        for j in range(int(i0), end):
            act[j].add(s)
    return act


def targets_from_active(act: list[set], rebal: list[pd.Timestamp],
                        cal: pd.DatetimeIndex) -> dict:
    pos = {d: i for i, d in enumerate(cal)}
    out = {}
    for d in rebal:
        i = pos.get(d)
        if i is None:
            continue
        s = act[i]
        if s:
            out[d] = sorted(s)
    return out


# ===========================================================================
# 3. EPISODE WRAPPER AROUND THE INHERITED SIMULATOR
# ===========================================================================
def episodes_of(rebal: list[pd.Timestamp], targets: dict) -> list[list[pd.Timestamp]]:
    """Maximal runs of CONSECUTIVE rebalance dates that carry a non-empty target."""
    eps, cur = [], []
    for d in rebal:
        if d in targets:
            cur.append(d)
        elif cur:
            eps.append(cur)
            cur = []
    if cur:
        eps.append(cur)
    return eps


def run_book(st, targets: dict, fr: Frictions, rebal: list[pd.Timestamp],
             gap_ret: pd.Series | None = None, gap_cost: bool = True) -> dict:
    """Daily NET return series of the event book, cash (or `gap_ret`) between episodes.

    `st` is the incumbent ``run_factors.Study``; ``st.run`` calls the INHERITED
    ``vn_sim.simulate`` with the date-dependent T+3/T+2 hold array. Returns are
    ``equity / equity.shift(1) - 1`` with the first session carrying the entry cost, and
    the exit session of each episode carrying ``cost_sell`` on the whole book.
    """
    cal = st.cal
    pos = {d: i for i, d in enumerate(cal)}
    eps = episodes_of(rebal, targets)
    r = pd.Series(0.0, index=cal)
    covered = np.zeros(len(cal), dtype=bool)
    diag = dict(n_episodes=len(eps), turnover=0.0, blocked_buy=0, blocked_sell=0,
                forced_liq=0, trade_days=0, gap_sessions=0)
    if not eps:
        return dict(ret=r.iloc[0:0], **diag)
    rb_pos = {d: i for i, d in enumerate(rebal)}
    first_fill, last_exit = None, None
    for ep in eps:
        sub = {d: targets[d] for d in ep}
        res = st.run(sub, fr)
        eq = res["equity"]
        if len(eq) < 2:
            continue
        # exit at the fill of the first EMPTY rebalance after the episode
        k = rb_pos[ep[-1]] + 1
        exit_i = None
        if k < len(rebal):
            exit_i = min(pos[rebal[k]] + fr.lag, len(cal) - 1)
        eq = eq[eq.index <= cal[exit_i]] if exit_i is not None else eq
        if len(eq) < 2:
            continue
        rr = eq / eq.shift(1).fillna(1.0) - 1.0            # first session = entry cost
        if exit_i is not None and eq.index[-1] == cal[exit_i]:
            rr.iloc[-1] = rr.iloc[-1] - fr.cost_sell        # sold at that close
        r.loc[rr.index] = rr.to_numpy()
        covered[[pos[d] for d in rr.index]] = True
        first_fill = rr.index[0] if first_fill is None else first_fill
        last_exit = rr.index[-1]
        diag["turnover"] += float(res["turnover_ann"]) * len(res["equity"])
        for kk in ("blocked_buy", "blocked_sell", "forced_liq", "trade_days"):
            diag[kk] += int(res[kk])
    if first_fill is None:
        return dict(ret=r.iloc[0:0], **diag)
    win = cal[(cal >= first_fill) & (cal <= last_exit)]
    gap = win[~covered[[pos[d] for d in win]]]
    diag["gap_sessions"] = int(len(gap))
    if gap_ret is not None and len(gap):
        r.loc[gap] = gap_ret.reindex(gap).fillna(0.0).to_numpy()
        if gap_cost:                                   # pay to move in and out of the index
            g = pd.Series(False, index=win)
            g.loc[gap] = True
            entering = g & ~g.shift(1, fill_value=False)
            leaving = g & ~g.shift(-1, fill_value=False)
            r.loc[win[entering.to_numpy()]] -= fr.cost_buy
            r.loc[win[leaving.to_numpy()]] -= fr.cost_sell
    out = r.reindex(win)
    diag["turnover"] = diag["turnover"] / max(len(win), 1)
    return dict(ret=out, **diag)


# ===========================================================================
# 4. EVENT-TIME ABNORMAL RETURNS (cadence-free evidence, PREREG §11-Q3)
# ===========================================================================
def car_matrix(ev: pd.DataFrame, panel: dict, lo: int = -5, hi: int = 90
               ) -> tuple[np.ndarray, np.ndarray]:
    """(events x window) matrix of DAILY market-adjusted returns around day 0 = `a`.

    Day 0 is the announcement session `a` (= t-1). Rows with an incomplete window are
    dropped and counted by the caller (rule 7b: no bare nansum on a fixed event window).
    """
    ret = panel["ret"]
    cal = ret.index
    cols = {s: j for j, s in enumerate(ret.columns)}
    R = ret.to_numpy(dtype=float)
    ix = panel["index"].reindex(cal).pct_change().to_numpy(dtype=float)
    span = hi - lo + 1
    rows, keep = [], []
    for n, (ia, s) in enumerate(zip(ev["i_a"].to_numpy(), ev["symbol"].to_numpy())):
        j = cols.get(s)
        if j is None or ia < 0:
            continue
        a, b = int(ia) + lo, int(ia) + hi + 1
        if a < 0 or b > len(cal):
            continue
        seg = R[a:b, j] - ix[a:b]
        if not np.isfinite(seg).all():
            continue
        rows.append(seg)
        keep.append(n)
    if not rows:
        return np.zeros((0, span)), np.array([], dtype=int)
    return np.vstack(rows), np.array(keep, dtype=int)
