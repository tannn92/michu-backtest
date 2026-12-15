"""Long-only VN portfolio simulator with real HOSE frictions + metric helpers.

Frictions modelled (each can be switched off, which is how FINDINGS decomposes what
each one costs):
  lag       - signal uses data through the close of day t, the trade fills at the close
              of day t+lag (lag=1 primary: you see the 14:45 close, you act next session)
  min_hold  - T+2 settlement: a position opened at the close of day T cannot be sold
              before the close of T+2 -> min_hold=2 sessions
  limits    - +/-5 % (pre-2013-01-15) / +/-7 % HOSE daily band: you cannot BUY a name that
              closed limit-UP, and cannot SELL one that closed limit-DOWN. Blocked legs
              are retried on the next `retry`-1 sessions, then abandoned.
  costs     - 0.15 % buy / 0.25 % sell (brokerage + the 0.1 % sell transfer tax)

Modelling simplifications (declared):
  * top-ups into an existing line do NOT restart the settlement clock; only a newly
    opened line does. Immaterial for monthly rebalancing, mildly optimistic for weekly.
  * a symbol whose series ends (delisting/suspension) is liquidated at its last print,
    paying the sell cost. Optimistic; frequency is reported.
  * the book is always pushed back to fully invested; cash that a blocked BUY leaves
    behind is spread over the names that are buyable that day.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ANN = 252


@dataclass(frozen=True)
class Frictions:
    lag: int = 1
    min_hold: int = 2
    limits: bool = True
    cost_buy: float = 0.0015
    cost_sell: float = 0.0025
    retry: int = 3

    @staticmethod
    def none() -> "Frictions":
        return Frictions(lag=0, min_hold=0, limits=False, cost_buy=0.0, cost_sell=0.0,
                         retry=1)


def simulate(panel: dict, targets: dict, fr: Frictions,
             min_hold_by_date: np.ndarray | None = None) -> dict:
    """targets: {signal_date -> [symbols]} equal-weighted. Returns equity + diagnostics.

    ``min_hold_by_date`` (len == n sessions) overrides ``fr.min_hold`` per session, which
    is how the real VN settlement history is modelled: first sellable session was T+3
    until HOSE moved settlement to ~11:30-13:00 on T+2 (2022-08-29), T+2 after that.
    """
    close = panel["close"]
    cal = close.index
    cols = {s: j for j, s in enumerate(close.columns)}
    n_d, n_s = close.shape

    R = panel["ret"].to_numpy(dtype=float)
    HAS = close.notna().to_numpy()
    LU = panel["lim_up"].to_numpy()
    LD = panel["lim_dn"].to_numpy()
    pos_of = {d: i for i, d in enumerate(cal)}

    # active[i] = index of the target set the book is reconciling toward on session i
    tlist = [(d, syms) for d, syms in sorted(targets.items()) if d in pos_of]
    active = np.full(n_d, -1, dtype=int)
    tcols = []
    for k, (d, syms) in enumerate(tlist):
        a = pos_of[d] + fr.lag
        if a >= n_d:
            tcols.append(np.array([], dtype=int))
            continue
        b = min(a + max(fr.retry, 1) - 1, n_d - 1)
        active[a:b + 1] = k
        tcols.append(np.array([cols[s] for s in syms if s in cols], dtype=int))

    h = np.zeros(n_s)
    entry = np.full(n_s, -10 ** 9, dtype=int)
    cash = 1.0
    eq = np.zeros(n_d)
    traded_frac = np.zeros(n_d)
    n_forced_liq = 0
    n_block_sell = 0
    n_block_buy = 0
    n_trade_days = 0

    first = int(np.argmax(active >= 0)) if (active >= 0).any() else n_d
    for i in range(first, n_d):
        live = h > 0
        if live.any():
            r = R[i]
            gone = live & ~np.isfinite(r)
            if gone.any():
                n_forced_liq += int(gone.sum())
                cash += float((h[gone] * (1.0 - fr.cost_sell)).sum())
                h[gone] = 0.0
                entry[gone] = -10 ** 9
                live = h > 0
            if live.any():
                h[live] *= (1.0 + r[live])

        V = float(h.sum() + cash)
        k = active[i]
        if k >= 0 and len(tcols[k]) > 0 and V > 0:
            n_trade_days += 1
            idx = tcols[k]
            in_t = np.zeros(n_s, dtype=bool)
            in_t[idx] = True
            want = np.where(in_t, V / len(idx), 0.0)
            traded = 0.0

            # ---- SELL leg -------------------------------------------------
            over = np.maximum(h - want, 0.0)
            can_sell = (h > 0) & HAS[i]
            if fr.min_hold:
                mh = int(min_hold_by_date[i]) if min_hold_by_date is not None else fr.min_hold
                can_sell &= (i - entry) >= mh
            if fr.limits:
                can_sell &= ~LD[i]
            n_block_sell += int(((over > 1e-12) & ~can_sell).sum())
            amt = np.where(can_sell, over, 0.0)
            if amt.sum() > 0:
                h -= amt
                cash += float((amt * (1.0 - fr.cost_sell)).sum())
                traded += float(amt.sum())
                zero = h <= 1e-12
                h[zero] = 0.0
                entry[zero] = -10 ** 9

            # ---- BUY leg --------------------------------------------------
            buyable = in_t & HAS[i]
            if fr.limits:
                buyable &= ~LU[i]
            n_block_buy += int((in_t & ~buyable).sum())
            was_zero = h <= 1e-12
            short = np.where(buyable, np.maximum(want - h, 0.0), 0.0)
            tot = float(short.sum())
            if tot > 1e-12 and cash > 1e-12:
                budget = cash / (1.0 + fr.cost_buy)
                alloc = short * (min(budget, tot) / tot)
                h += alloc
                cash -= float((alloc * (1.0 + fr.cost_buy)).sum())
                traded += float(alloc.sum())
                opened = was_zero & (h > 1e-12)
                entry[opened] = i
            # leftover cash (blocked buys / blocked sells freed nothing) -> spread it
            if cash > 1e-3 * V and buyable.any():
                budget = cash / (1.0 + fr.cost_buy)
                alloc = np.where(buyable, budget / int(buyable.sum()), 0.0)
                was_zero2 = h <= 1e-12
                h += alloc
                cash -= float((alloc * (1.0 + fr.cost_buy)).sum())
                traded += float(alloc.sum())
                entry[was_zero2 & (h > 1e-12)] = i
            traded_frac[i] = traded / V if V > 0 else 0.0

        eq[i] = float(h.sum() + cash)

    equity = pd.Series(eq[first:], index=cal[first:])
    equity = equity[equity > 0]
    yrs = max(len(equity) / ANN, 1e-9)
    return dict(equity=equity,
                turnover_ann=float(traded_frac.sum() / yrs),
                forced_liq=n_forced_liq,
                blocked_sell=n_block_sell,
                blocked_buy=n_block_buy,
                trade_days=n_trade_days)


# ---------------------------------------------------------------------------
def metrics(equity: pd.Series) -> dict:
    r = equity.pct_change().dropna()
    if len(r) < 20:
        return dict(cagr=np.nan, vol=np.nan, sharpe=np.nan, maxdd=np.nan, n=len(r))
    yrs = len(r) / ANN
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / yrs) - 1
    vol = r.std() * np.sqrt(ANN)
    sh = (r.mean() / r.std() * np.sqrt(ANN)) if r.std() > 0 else np.nan
    dd = float((equity / equity.cummax() - 1).min())
    return dict(cagr=float(cagr), vol=float(vol), sharpe=float(sh), maxdd=dd, n=len(r))


def yearly(equity: pd.Series) -> pd.Series:
    return equity.resample("YE").last().pct_change().dropna()


def yearly_full(equity: pd.Series) -> pd.Series:
    """Calendar-year returns including the first (partial) year."""
    e = equity.copy()
    out = {}
    for y, seg in e.groupby(e.index.year):
        prev = e[e.index < seg.index[0]]
        base = prev.iloc[-1] if len(prev) else seg.iloc[0]
        out[y] = seg.iloc[-1] / base - 1
    return pd.Series(out)
