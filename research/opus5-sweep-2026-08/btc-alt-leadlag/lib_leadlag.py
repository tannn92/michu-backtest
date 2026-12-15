"""Shared library for the BTC->alt lead-lag study.

Self-contained: numpy + pandas only (no scipy/statsmodels in this venv).
Read-only w.r.t. the repo; only reads data_store/binance/<SYM>/1d|1h.
"""
from __future__ import annotations

import glob
import math

import numpy as np
import pandas as pd

BASE = "./data_store"

# --------------------------------------------------------------- constants
FEE_BPS = 4.5
SLIP_BPS = 2.0
COST_PER_SIDE = (FEE_BPS + SLIP_BPS) / 1e4  # 6.5 bps

WARMUP_END = "2020-12-31"
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")

MIN_BARS = 120  # PIT eligibility


# --------------------------------------------------------------- data
def all_symbols() -> list[str]:
    import os

    return sorted(
        s
        for s in os.listdir(f"{BASE}/binance")
        if not s.startswith(".") and os.path.isdir(f"{BASE}/binance/{s}")
    )


def load_sym(sym: str, tf: str = "1d") -> pd.DataFrame:
    files = sorted(glob.glob(f"{BASE}/binance/{sym}/{tf}/*.parquet"))
    if not files:
        return pd.DataFrame()
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    return df.set_index("dt")[["open", "high", "low", "close", "volume"]]


def wide_panel(tf: str = "1d", syms: list[str] | None = None):
    """Return (close, open_, volume) wide frames indexed by UTC datetime."""
    syms = syms or all_symbols()
    closes, opens, vols = {}, {}, {}
    for s in syms:
        d = load_sym(s, tf)
        if d.empty:
            continue
        closes[s] = d["close"]
        opens[s] = d["open"]
        vols[s] = d["volume"]
    close = pd.DataFrame(closes).sort_index()
    open_ = pd.DataFrame(opens).sort_index()
    vol = pd.DataFrame(vols).sort_index()
    return close, open_, vol


def eligibility(close: pd.DataFrame, min_bars: int = MIN_BARS) -> pd.DataFrame:
    """PIT mask: True once a symbol has >= min_bars observed bars up to and incl. t."""
    obs = close.notna().astype(int)
    return obs.cumsum() >= min_bars


# --------------------------------------------------------------- stats
def norm_sf(z: float) -> float:
    """Two-sided p-value for a standard normal z."""
    return math.erfc(abs(z) / math.sqrt(2.0))


def ols_hac(y: np.ndarray, X: np.ndarray, lags: int = 5):
    """OLS with Newey-West (Bartlett) HAC covariance.

    X must already include an intercept column if wanted.
    Returns dict(beta, se, t, p, r2, n).
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
    y, X = y[ok], X[ok]
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    e = y - X @ beta
    # HAC meat
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1.0 - L / (lags + 1.0)
        Xe = X * e[:, None]
        G = Xe[L:].T @ Xe[:-L]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(V), 0.0))
    t = np.divide(beta, se, out=np.zeros_like(beta), where=se > 0)
    p = np.array([norm_sf(ti) for ti in t])
    ss_res = float(e @ e)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    return dict(beta=beta, se=se, t=t, p=p, r2=r2, n=n)


def ols_driscoll_kraay(y, X, groups, lags: int = 5):
    """Panel OLS with Driscoll-Kraay SEs (cross-sec clustered + HAC over time).

    groups: array of time-group ids (e.g. int date codes), same length as y.
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    g = np.asarray(groups)
    ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
    y, X, g = y[ok], X[ok], g[ok]
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    e = y - X @ beta
    Xe = X * e[:, None]
    # aggregate score by time group -> h_t (T x k)
    order = np.argsort(g, kind="mergesort")
    gs, Xes = g[order], Xe[order]
    uniq, starts = np.unique(gs, return_index=True)
    H = np.add.reduceat(Xes, starts, axis=0)
    T = H.shape[0]
    S = H.T @ H
    for L in range(1, min(lags, T - 1) + 1):
        w = 1.0 - L / (lags + 1.0)
        G = H[L:].T @ H[:-L]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(V), 0.0))
    t = np.divide(beta, se, out=np.zeros_like(beta), where=se > 0)
    p = np.array([norm_sf(ti) for ti in t])
    ss_res = float(e @ e)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    return dict(beta=beta, se=se, t=t, p=p, r2=r2, n=n, T=T)


# --------------------------------------------------------------- metrics
ANN = 365.0


def sharpe(r: pd.Series) -> float:
    r = pd.Series(r).dropna()
    if len(r) < 20 or r.std() == 0:
        return float("nan")
    return float(r.mean() / r.std() * math.sqrt(ANN))


def maxdd(r: pd.Series) -> float:
    r = pd.Series(r).fillna(0.0)
    eq = (1.0 + r).cumprod()
    return float((eq / eq.cummax() - 1.0).min())


def cagr(r: pd.Series) -> float:
    r = pd.Series(r).dropna()
    if len(r) == 0:
        return float("nan")
    total = float((1.0 + r).prod())
    yrs = len(r) / ANN
    if total <= 0:
        return -1.0
    return total ** (1.0 / yrs) - 1.0


def perf(r: pd.Series) -> dict:
    r = pd.Series(r).dropna()
    return dict(
        n=len(r),
        cagr=cagr(r),
        sharpe=sharpe(r),
        maxdd=maxdd(r),
        total=float((1.0 + r).prod() - 1.0),
        vol=float(r.std() * math.sqrt(ANN)),
    )


def fmt_perf(p: dict) -> str:
    return (
        f"n={p['n']:5d} CAGR={p['cagr']*100:7.2f}% Sharpe={p['sharpe']:6.2f} "
        f"MaxDD={p['maxdd']*100:7.2f}% Total={p['total']*100:9.2f}%"
    )


def slice_dates(s, lo, hi):
    idx = pd.to_datetime(s.index)
    return s[(idx >= pd.Timestamp(lo, tz="UTC")) & (idx <= pd.Timestamp(hi, tz="UTC"))]


# --------------------------------------------------------------- portfolio
def basket_returns(close: pd.DataFrame, elig: pd.DataFrame) -> pd.DataFrame:
    """Simple daily returns, NaN where not eligible / no price."""
    ret = close.pct_change()
    return ret.where(elig & close.notna() & close.shift().notna())


def equal_weights(ret: pd.DataFrame) -> pd.DataFrame:
    """1/N_t weights for day t, decided with information available at close t-1.

    A name counts for day t if it had a *valid return on day t-1* (which requires
    closes at t-1 and t-2 -> fully known at close t-1). PIT clean.
    """
    avail_dec = ret.notna().shift(1, fill_value=False).astype(float)
    n = avail_dec.sum(axis=1).replace(0, np.nan)
    return avail_dec.div(n, axis=0).fillna(0.0)


def apply_costs(w: pd.DataFrame, ret: pd.DataFrame, cost_side: float = COST_PER_SIDE):
    """w_t = weights HELD during day t (decided at close t-1); ret_t = day-t returns.

    Turnover_t = sum_i |w_t,i - drift_t,i| where drift is yesterday's book carried
    forward at yesterday's realized returns. Returns (gross, net, turnover).
    """
    r = ret.fillna(0.0)
    w = w.fillna(0.0)
    gross = (w * r).sum(axis=1)
    prev_w = w.shift(1).fillna(0.0)
    prev_r = r.shift(1).fillna(0.0)
    denom = (1.0 + gross.shift(1).fillna(0.0)).replace(0, np.nan)
    drift = (prev_w * (1.0 + prev_r)).div(denom, axis=0).fillna(0.0)
    turnover = (w - drift).abs().sum(axis=1)
    net = gross - turnover * cost_side
    return gross, net, turnover
