"""The 8 pre-registered signals + controls (PREREG §5, §9). Formulas FROZEN.

Every value at row t uses data through the close of session t ONLY. Nothing here calls
``shift(-n)``; the single forward-looking helper lives in ``gy_factors.oracle_signal`` and
is a simulator QA probe, never a candidate.

Formula strings are the contract with QA — they are quoted verbatim in PREREG §5 and must
match this code 1-1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# --- frozen windows (PREREG §5) --------------------------------------------
ADV_WIN, ADV_MIN = 60, 36
FNET_LONG, FNET_LONG_MIN = 60, 40
FNET_SHORT, FNET_SHORT_MIN = 5, 4
FNET_ALT, FNET_ALT_MIN = 20, 14          # battery V10 horizon variant
PERSIST_WIN, PERSIST_MIN_TRADED = 20, 10
ROOM_WIN, ROOM_MIN = 252, 150
MOM_LB, MOM_SKIP = 252, 21               # inherited from vn_factors
MOM_MID = 126
MOM_FAST = 21


# ---------------------------------------------------------------------------
def adv(panel: dict, win: int = ADV_WIN, minp: int = ADV_MIN) -> pd.DataFrame:
    """adv60 = ts_mean(turnover, 60, min 36); turnover = close * volume (VND)."""
    return panel["turnover"].rolling(win, min_periods=minp).mean()


def _align(frame: pd.DataFrame, cols) -> pd.DataFrame:
    """Widen an alt-data frame to the panel's full column set (NaN elsewhere)."""
    return frame.reindex(columns=cols)


# --- A1 --------------------------------------------------------------------
def sig_fnet_adv(panel: dict, net_val: pd.DataFrame, win: int = FNET_LONG,
                 minp: int = FNET_LONG_MIN) -> pd.DataFrame:
    """fnet60_adv = ts_sum(net_val, 60, min 40) / (60 * adv60)."""
    num = net_val.rolling(win, min_periods=minp).sum()
    den = adv(panel).reindex(columns=net_val.columns) * float(win)
    return _align(num / den.replace(0.0, np.nan), panel["close"].columns)


# --- A2 --------------------------------------------------------------------
def sig_fpersist(panel: dict, net_val: pd.DataFrame, has: pd.DataFrame,
                 win: int = PERSIST_WIN, min_traded: int = PERSIST_MIN_TRADED
                 ) -> pd.DataFrame:
    """fpersist20 = ts_sum(1[net_val>0] & traded, 20) / ts_sum(traded, 20), >= 10 traded.

    The `traded` mask matters: on a FILLED session (SSI omitted it, the symbol did not
    trade) net_val is 0 by the reindex rule, and counting that as "not a buy" would tilt
    the signal against illiquid names — a liquidity tilt smuggled into a flow signal.
    """
    traded = panel["traded"].reindex(columns=net_val.columns).fillna(False) & has
    buy = ((net_val > 0) & traded).astype(float)
    n_tr = traded.astype(float).rolling(win, min_periods=win).sum()
    n_buy = buy.rolling(win, min_periods=win).sum()
    out = n_buy / n_tr.where(n_tr >= min_traded)
    return _align(out, panel["close"].columns)


# --- A3 --------------------------------------------------------------------
def sig_fsurprise(panel: dict, net_val: pd.DataFrame) -> pd.DataFrame:
    """fsurprise5_60 = ts_sum(nv,5,min 4)/(5*adv60) - ts_sum(nv,60,min 40)/(60*adv60)."""
    a = adv(panel).reindex(columns=net_val.columns)
    short = net_val.rolling(FNET_SHORT, min_periods=FNET_SHORT_MIN).sum() / (
        a.replace(0.0, np.nan) * float(FNET_SHORT))
    long_ = net_val.rolling(FNET_LONG, min_periods=FNET_LONG_MIN).sum() / (
        a.replace(0.0, np.nan) * float(FNET_LONG))
    return _align(short - long_, panel["close"].columns)


# --- B1..B4 (already per-session PIT frames from vnff_data.load_fundamentals) ----
def sig_fscore(panel: dict, fu: dict) -> pd.DataFrame:
    """Piotroski F-score 0-9 (PREREG §5a); NaN below 7 computable signals."""
    return _align(fu["fscore"], panel["close"].columns)


def sig_gpoa(panel: dict, fu: dict) -> pd.DataFrame:
    """gpoa = gross_profit_TTM / total_assets."""
    return _align(fu["gpoa"], panel["close"].columns)


def sig_bm(panel: dict, fu: dict) -> pd.DataFrame:
    """bm = owners_equity / (shares * close_t)  — close_t is the rebalance close."""
    close = panel["close"]
    mcap = fu["shares"] * close.reindex(columns=fu["shares"].columns)
    out = fu["owners_equity"] / mcap.replace(0.0, np.nan)
    out = out.where(out > 0)                     # negative book -> not a value stock
    return _align(out, close.columns)


def sig_accrual(panel: dict, fu: dict) -> pd.DataFrame:
    """accrual = (npat_TTM - cfo_TTM) / avg(total_assets, ta[t-4q]). LONG = LOW."""
    return _align(fu["accrual"], panel["close"].columns)


def mcap_frame(panel: dict, fu: dict) -> pd.DataFrame:
    """PIT market cap (VND) = shares (latest published) x close_t. Control R3/NEUT."""
    close = panel["close"]
    m = fu["shares"] * close.reindex(columns=fu["shares"].columns)
    return _align(m.where(m > 0), close.columns)


# --- controls (PREREG §9) --------------------------------------------------
def ctl_mom(panel: dict, lb: int = MOM_LB, skip: int = MOM_SKIP) -> pd.DataFrame:
    c = panel["close"]
    return c.shift(skip) / c.shift(lb) - 1.0


def ctl_mom_mid(panel: dict, win: int = MOM_MID) -> pd.DataFrame:
    c = panel["close"]
    return c / c.shift(win) - 1.0


def ctl_mom_fast(panel: dict, win: int = MOM_FAST) -> pd.DataFrame:
    c = panel["close"]
    return c / c.shift(win) - 1.0


def ctl_attention(medturn: pd.DataFrame) -> pd.DataFrame:
    """log(median turnover 60) — the VN attention screen that is NEGATIVE alpha."""
    return np.log(medturn.where(medturn > 0))


def ctl_lowvol(panel: dict, win: int = 126) -> pd.DataFrame:
    """vol126 — gate R1 builds its low-vol quintile from this (long = LOW)."""
    return panel["ret"].rolling(win, min_periods=int(0.8 * win)).std()


def room_tight(room: pd.DataFrame, cols, win: int = ROOM_WIN,
               minp: int = ROOM_MIN) -> pd.DataFrame:
    """room_tight = room / ts_mean(room, 252, min 150). LOW = the room is nearly full."""
    base = room.rolling(win, min_periods=minp).mean()
    return _align(room / base.replace(0.0, np.nan), cols)


# ---------------------------------------------------------------------------
def _rank01(s: pd.Series) -> pd.Series:
    r = s.rank()
    n = len(s)
    return (r - 0.5) / n if n > 1 else r * 0.0


def residualize(sig: pd.DataFrame, controls: list[pd.DataFrame], pool: dict) -> pd.DataFrame:
    """Rank-OLS residual of `sig` on `controls`, computed WITHIN each pool cross-section.

    PREREG §9-NEUT. Rank-based so a single outlier cannot drive the fit. Names whose
    controls are NaN drop out of that date's residual (reported by the caller).
    """
    out = pd.DataFrame(np.nan, index=sig.index, columns=sig.columns)
    for d, names in pool.items():
        y = sig.loc[d, names]
        X = pd.concat([c.loc[d, names].rename(f"c{i}") for i, c in enumerate(controls)],
                      axis=1)
        j = pd.concat([y.rename("y"), X], axis=1).dropna()
        if len(j) < 20:
            continue
        yr = _rank01(j["y"]).to_numpy()
        Xr = np.column_stack([np.ones(len(j))] +
                             [_rank01(j[c]).to_numpy() for c in X.columns])
        try:
            beta, *_ = np.linalg.lstsq(Xr, yr, rcond=None)
        except np.linalg.LinAlgError:
            continue
        resid = yr - Xr @ beta
        out.loc[d, j.index] = resid
    return out
