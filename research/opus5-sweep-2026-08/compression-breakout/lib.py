"""Shared library for the range-compression -> breakout campaign.

Design rules (see PREREG.txt):
  * every indicator at index t uses ONLY bars <= t
  * a decision made at close of t is EXECUTED at open of t+1
  * ONE uniform daily P&L engine for every strategy (A/B/C/D/U/I) so the
    ablation is apples-to-apples
  * explicit loops rather than clever vectorisation -- the xs_momentum lesson
    (a bespoke sim that flatters is the trap)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore

SYMBOLS = ["BTC", "ETH", "SOL", "BNB", "XRP"]
COST = 0.00065  # 4.5bps fee + 2bps slippage, per side
EVAL_START = pd.Timestamp("2020-01-01", tz="UTC")
EVAL_END = pd.Timestamp("2026-08-25", tz="UTC")
TRAIN_END = pd.Timestamp("2023-12-31", tz="UTC")


# ----------------------------------------------------------------------------
# data
# ----------------------------------------------------------------------------
def load(sym: str, tf: str = "1d") -> pd.DataFrame:
    df = ParquetStore("data_store").read("binance", sym, tf)
    df = df.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df[["dt", "open", "high", "low", "close", "volume"]].reset_index(drop=True)


# ----------------------------------------------------------------------------
# indicators (strictly backward-looking)
# ----------------------------------------------------------------------------
def rolling_width(df: pd.DataFrame, W: int) -> np.ndarray:
    hh = df["high"].rolling(W).max().to_numpy()
    ll = df["low"].rolling(W).min().to_numpy()
    return (hh - ll) / df["close"].to_numpy()


def trailing_quantile(x: np.ndarray, win: int = 365, q: float = 0.25,
                      min_obs: int = 250) -> np.ndarray:
    """q-quantile of x over the trailing `win` values INCLUDING t (known at t)."""
    s = pd.Series(x)
    return s.rolling(win, min_periods=min_obs).quantile(q).to_numpy()


def compression_flags(df: pd.DataFrame, W: int, q: float, M: int):
    """Returns (width, compressed, run, prolonged) -- all aligned to close of t."""
    width = rolling_width(df, W)
    qlo = trailing_quantile(width, 365, q, 250)
    compressed = np.where(np.isnan(width) | np.isnan(qlo), False, width <= qlo)
    n = len(df)
    run = np.zeros(n, dtype=int)
    for i in range(n):
        run[i] = (run[i - 1] + 1) if (compressed[i] and i > 0) else (1 if compressed[i] else 0)
    prolonged = run >= M
    return width, compressed, run, prolonged


def donchian(df: pd.DataFrame, N: int):
    """Channel over the PRIOR N bars, excluding t (shift(1))."""
    hi = df["high"].rolling(N).max().shift(1).to_numpy()
    lo = df["low"].rolling(N).min().shift(1).to_numpy()
    return hi, lo


def atr(df: pd.DataFrame, n: int = 20) -> np.ndarray:
    h, l, c = df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy()
    pc = np.concatenate([[np.nan], c[:-1]])
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    return pd.Series(tr).rolling(n).mean().to_numpy()


def sma(df: pd.DataFrame, n: int) -> np.ndarray:
    return df["close"].rolling(n).mean().to_numpy()


# ----------------------------------------------------------------------------
# desired-position generators  (d[t] = position wanted from open[t+1] onward)
# ----------------------------------------------------------------------------
def breakout_desired(df, N=20, Nx=10, gate=None, side="long",
                     exit_kind="channel", atr_mult=3.0, time_stop=20):
    """Stateful event loop. `gate` is a bool array; if not None the entry at t
    requires gate[t-1] == True.  d[t] is the position wanted from open[t+1]."""
    n = len(df)
    hi, lo = donchian(df, N)
    xhi, xlo = donchian(df, Nx)
    c = df["close"].to_numpy()
    a = atr(df, 20)

    d = np.zeros(n)          # desired position decided at close of t
    pos = 0                  # realised position held INTO close of t
    entry_i = -1
    runmax = -np.inf
    runmin = np.inf

    for t in range(n):
        if pos == 0:
            long_sig = (not np.isnan(hi[t])) and c[t] > hi[t]
            short_sig = (not np.isnan(lo[t])) and c[t] < lo[t]
            if gate is not None:
                ok = bool(gate[t - 1]) if t > 0 else False
            else:
                ok = True
            fire = 0
            if ok and side in ("long", "both") and long_sig:
                fire = 1
            elif ok and side in ("short", "both") and short_sig:
                fire = -1
            if fire != 0:
                d[t] = fire
                pos = fire
                entry_i = t + 1          # position is live from open[t+1]
                runmax, runmin = c[t], c[t]
                continue
            d[t] = 0
        else:
            # in position -> check exit at close of t (cannot exit before entry bar)
            if t < entry_i:
                d[t] = pos
                continue
            runmax = max(runmax, c[t])
            runmin = min(runmin, c[t])
            ex = False
            if exit_kind == "channel":
                if pos > 0:
                    ex = (not np.isnan(xlo[t])) and c[t] < xlo[t]
                else:
                    ex = (not np.isnan(xhi[t])) and c[t] > xhi[t]
            elif exit_kind == "atr":
                if not np.isnan(a[t]):
                    ex = (c[t] < runmax - atr_mult * a[t]) if pos > 0 else (c[t] > runmin + atr_mult * a[t])
            elif exit_kind == "time":
                ex = (t - entry_i) >= time_stop - 1
            else:
                raise ValueError(exit_kind)
            d[t] = 0 if ex else pos
            if ex:
                pos = 0
                entry_i = -1
    return d


def sma_desired(df, n=200):
    m = sma(df, n)
    c = df["close"].to_numpy()
    d = np.where(np.isnan(m), 0.0, (c > m).astype(float))
    return d


def hold_desired(df, first_valid: int):
    d = np.zeros(len(df))
    d[first_valid:] = 1.0
    return d


# ----------------------------------------------------------------------------
# uniform P&L engine
# ----------------------------------------------------------------------------
def run_pnl(df, d, cost=COST, start=None, end=None):
    """d[t] decided at close t -> realised position p[t+1] = d[t], filled at open[t+1].

    Day t P&L:
      if p changes at open[t]:  p_prev*(open/close_prev - 1) + p_new*(close/open - 1)
                                - cost*|p_new - p_prev|
      else:                     p*(close/close_prev - 1)
    Returns dict with daily returns series + trade list.
    """
    n = len(df)
    o = df["open"].to_numpy()
    c = df["close"].to_numpy()
    dt = df["dt"].to_numpy()
    p = np.zeros(n)
    p[1:] = d[:-1]                     # realised position on day t
    rets = np.zeros(n)
    for t in range(1, n):
        pp, pn = p[t - 1], p[t]
        if pn != pp:
            r = pp * (o[t] / c[t - 1] - 1.0) + pn * (c[t] / o[t] - 1.0) - cost * abs(pn - pp)
        else:
            r = pn * (c[t] / c[t - 1] - 1.0)
        rets[t] = r

    # --- trade extraction (runs of constant non-zero p)
    trades = []
    t = 1
    while t < n:
        if p[t] != 0:
            s = t
            while t + 1 < n and p[t + 1] == p[s]:
                t += 1
            e = t                              # last day held
            side = p[s]
            entry_px = o[s] * (1 + cost * np.sign(side))
            if e + 1 < n:
                exit_px = o[e + 1] * (1 - cost * np.sign(side))
                exit_dt = dt[e + 1]
                open_flag = False
            else:
                exit_px = c[e] * (1 - cost * np.sign(side))
                exit_dt = dt[e]
                open_flag = True
            pl = side * (exit_px / entry_px - 1.0)
            trades.append(dict(entry_dt=dt[s], exit_dt=exit_dt, side=int(side),
                               entry_px=float(entry_px), exit_px=float(exit_px),
                               days=int(e - s + 1), ret=float(pl), still_open=open_flag))
        t += 1

    out = pd.DataFrame({"dt": df["dt"], "ret": rets, "pos": p})
    if start is not None:
        out = out[out["dt"] >= start]
    if end is not None:
        out = out[out["dt"] <= end]
    return out.reset_index(drop=True), pd.DataFrame(trades)


# ----------------------------------------------------------------------------
# metrics
# ----------------------------------------------------------------------------
def metrics(rets: pd.Series, label="") -> dict:
    r = rets.to_numpy() if isinstance(rets, pd.Series) else np.asarray(rets)
    if len(r) == 0:
        return dict(label=label, n_days=0)
    eq = np.cumprod(1 + r)
    total = eq[-1] - 1
    yrs = len(r) / 365.0
    cagr = eq[-1] ** (1 / yrs) - 1 if yrs > 0 and eq[-1] > 0 else np.nan
    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1
    mdd = dd.min()
    sd = r.std(ddof=1) * np.sqrt(365) if len(r) > 2 else np.nan
    sharpe = (r.mean() * 365) / sd if sd and sd > 0 else np.nan
    mar = cagr / abs(mdd) if mdd < 0 else np.nan
    return dict(label=label, n_days=len(r), total_ret=total, cagr=cagr,
                maxdd=mdd, mar=mar, sharpe=sharpe, vol=sd)


def trade_stats(tr: pd.DataFrame, lo=None, hi=None) -> dict:
    if tr is None or len(tr) == 0:
        return dict(n=0)
    t = tr.copy()
    t["entry_dt"] = pd.to_datetime(t["entry_dt"], utc=True)
    if lo is not None:
        t = t[t["entry_dt"] >= lo]
    if hi is not None:
        t = t[t["entry_dt"] <= hi]
    if len(t) == 0:
        return dict(n=0)
    w = t[t["ret"] > 0]["ret"]
    l = t[t["ret"] <= 0]["ret"]
    payoff = (w.mean() / abs(l.mean())) if len(w) and len(l) and l.mean() != 0 else np.nan
    gp, gl = w.sum(), abs(l.sum())
    return dict(n=len(t), winrate=len(w) / len(t), avg=t["ret"].mean(),
                med=t["ret"].median(), best=t["ret"].max(), worst=t["ret"].min(),
                payoff=payoff, pf=(gp / gl) if gl > 0 else np.nan,
                avg_days=t["days"].mean(), sum_ret=t["ret"].sum())
