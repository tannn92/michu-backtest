"""The 9 pre-registered signals + controls (PREREG §2, §10). Formulas frozen.

Every value at row t uses data through the close of t ONLY. Nothing here calls
``shift(-n)``; the single forward-looking function (``oracle_signal``) is a simulator
QA probe, is named as such, and is never used as a candidate.

Formula strings are the contract with QA — they are quoted verbatim in the PREREG and
must match this code 1-1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# --- frozen windows (PREREG §2) --------------------------------------------
BETA_WIN, BETA_MIN = 126, 100
MAX_WIN, MAX_MIN = 20, 15
LIMUP_WIN, LIMUP_MIN = 20, 15
AMIHUD_WIN, AMIHUD_MIN = 20, 15
NEARHIGH_WIN, NEARHIGH_MIN = 252, 200
CLV_WIN, CLV_MIN = 10, 8
UPFRAC_WIN, UPFRAC_MIN = 20, 15
MOM_LB, MOM_SKIP = 252, 21
VOL_WIN, VOL_MIN = 126, 100
LIMDN_WIN, LIMDN_MIN = 5, 4

LOCKED_CLV = 0.5            # PREREG §2-L6: H == L (fully locked day) -> neutral 0.5


# ---------------------------------------------------------------------------
def _index_returns(panel: dict) -> pd.Series:
    ix = panel["index"].astype(float)
    return ix.pct_change().reindex(panel["close"].index)


def _pairwise_moments(ret: pd.DataFrame, rm: pd.Series, win: int, minp: int):
    """Per-column rolling OLS moments computed on the SAME observations.

    Masking the market series by each column's own availability is what makes this an
    exact pairwise regression rather than an approximation that silently mixes windows
    of different effective length.
    """
    valid = ret.notna()
    rm_m = pd.DataFrame(np.where(valid, rm.to_numpy()[:, None], np.nan),
                        index=ret.index, columns=ret.columns)
    kw = dict(window=win, min_periods=minp)
    exy = (ret * rm_m).rolling(**kw).mean()
    ex = ret.rolling(**kw).mean()
    ey = rm_m.rolling(**kw).mean()
    ey2 = (rm_m ** 2).rolling(**kw).mean()
    ex2 = (ret ** 2).rolling(**kw).mean()
    cov = exy - ex * ey
    var_m = ey2 - ey ** 2
    var_i = ex2 - ex ** 2
    return cov, var_m, var_i


# --- L1 --------------------------------------------------------------------
def sig_beta(panel: dict, win: int = BETA_WIN, minp: int = BETA_MIN) -> pd.DataFrame:
    """beta126 = OLS slope of ret_i on ret_VNINDEX over the last `win` sessions."""
    cov, var_m, _ = _pairwise_moments(panel["ret"], _index_returns(panel), win, minp)
    return cov / var_m.replace(0.0, np.nan)


# --- L2 --------------------------------------------------------------------
def sig_max(panel: dict, win: int = MAX_WIN, minp: int = MAX_MIN) -> pd.DataFrame:
    """max20 = max(ret) over the last `win` sessions."""
    return panel["ret"].rolling(win, min_periods=minp).max()


# --- L3 --------------------------------------------------------------------
def sig_nlimup(panel: dict, win: int = LIMUP_WIN, minp: int = LIMUP_MIN) -> pd.DataFrame:
    """nlimup20 = count of limit-UP sessions in the last `win` REAL sessions."""
    lu = panel["lim_up"].where(panel["ret"].notna())
    return lu.astype(float).rolling(win, min_periods=minp).sum()


# --- L4 --------------------------------------------------------------------
def sig_amihud(panel: dict, win: int = AMIHUD_WIN, minp: int = AMIHUD_MIN) -> pd.DataFrame:
    """amihud20 = mean(|ret| / turnover_VND) over the last `win` sessions."""
    turn = panel["turnover"].where(panel["turnover"] > 0)
    return (panel["ret"].abs() / turn).rolling(win, min_periods=minp).mean()


# --- L5 --------------------------------------------------------------------
def sig_nearhigh(panel: dict, win: int = NEARHIGH_WIN,
                 minp: int = NEARHIGH_MIN) -> pd.DataFrame:
    """nearhigh252 = C_t / max(H) over the last `win` sessions (George-Hwang)."""
    high = panel.get("high")
    high = panel["close"] if high is None or high.empty else high.fillna(panel["close"])
    return panel["close"] / high.rolling(win, min_periods=minp).max()


# --- L6 --------------------------------------------------------------------
def sig_clv(panel: dict, win: int = CLV_WIN, minp: int = CLV_MIN) -> pd.DataFrame:
    """clv10 = mean over `win` sessions of (C-L)/(H-L); H==L -> 0.5 (PREREG §2-L6)."""
    c, h, l = panel["close"], panel.get("high"), panel.get("low")
    if h is None or l is None or h.empty or l.empty:
        raise KeyError("clv10 needs high/low — panel was built without them")
    h, l = h.fillna(c), l.fillna(c)
    rng = h - l
    clv = (c - l) / rng.where(rng > 0)
    clv = clv.where(rng > 0, LOCKED_CLV).where(c.notna())
    return clv.rolling(win, min_periods=minp).mean()


# --- L7 --------------------------------------------------------------------
def sig_upfrac(panel: dict, win: int = UPFRAC_WIN, minp: int = UPFRAC_MIN) -> pd.DataFrame:
    """upfrac20 = fraction of the last `win` sessions with ret > 0 (ret==0 is NOT up)."""
    r = panel["ret"]
    up = (r > 0).where(r.notna()).astype(float)
    return up.rolling(win, min_periods=minp).mean()


# --- L8 --------------------------------------------------------------------
def sig_mom(panel: dict, lb: int = MOM_LB, skip: int = MOM_SKIP) -> pd.DataFrame:
    """mom(252, skip 21) — identical to vn_factors.sig_momentum."""
    c = panel["close"]
    return c.shift(skip) / c.shift(lb) - 1.0


def sig_vol(panel: dict, win: int = VOL_WIN, minp: int = VOL_MIN) -> pd.DataFrame:
    """vol126 — identical to vn_factors.sig_lowvol (the conditioner for L8, gate R1)."""
    return panel["ret"].rolling(win, min_periods=minp).std()


# --- L9 --------------------------------------------------------------------
def sig_nlimdn(panel: dict, win: int = LIMDN_WIN, minp: int = LIMDN_MIN) -> pd.DataFrame:
    """nlimdn5 = count of limit-DOWN sessions in the last `win` REAL sessions."""
    ld = panel["lim_dn"].where(panel["ret"].notna())
    return ld.astype(float).rolling(win, min_periods=minp).sum()


# --- controls (PREREG §8, §10) ---------------------------------------------
def ctl_absret(panel: dict, win: int = AMIHUD_WIN, minp: int = AMIHUD_MIN) -> pd.DataFrame:
    """G2g price-baseline control for L4: mean(|ret|, 20) — volume removed, window kept."""
    return panel["ret"].abs().rolling(win, min_periods=minp).mean()


def ctl_invturn(panel: dict, win: int = 60) -> pd.DataFrame:
    """R3 attention control: -median turnover (high value = little attention)."""
    return -panel["turnover"].rolling(win, min_periods=int(0.6 * win)).median()


def ctl_ivol(panel: dict, win: int = VOL_WIN, minp: int = VOL_MIN) -> pd.DataFrame:
    """D1 control: idiosyncratic vol = sqrt(var_i - beta^2 var_m) over `win`."""
    cov, var_m, var_i = _pairwise_moments(panel["ret"], _index_returns(panel), win, minp)
    beta = cov / var_m.replace(0.0, np.nan)
    resid_var = (var_i - beta ** 2 * var_m).clip(lower=0.0)
    return np.sqrt(resid_var)


# --- registry of the frozen looks -----------------------------------------
# (id, builder, long_high, needs_history, conditioner or None, label)
LOOKS: dict[str, dict] = {
    "L1_BAB_lowbeta":     dict(fn=sig_beta,     long_high=False, hist=252,
                               formula="beta126 = OLS(ret_i ~ ret_VNINDEX, 126s)"),
    "L2_MAX_lottery":     dict(fn=sig_max,      long_high=False, hist=252,
                               formula="max20 = max(ret, 20s)"),
    "L3_LIMITUP_lottery": dict(fn=sig_nlimup,   long_high=False, hist=252,
                               formula="nlimup20 = count(limit-up, 20s)"),
    "L4_AMIHUD_illiq":    dict(fn=sig_amihud,   long_high=True,  hist=252,
                               formula="amihud20 = mean(|ret| / turnover_VND, 20s)"),
    "L5_NEARHIGH_52w":    dict(fn=sig_nearhigh, long_high=True,  hist=252,
                               formula="nearhigh252 = C / max(H, 252s)"),
    "L6_CLV10":           dict(fn=sig_clv,      long_high=True,  hist=252,
                               formula="clv10 = mean((C-L)/(H-L), 10s); H==L -> 0.5"),
    "L7_UPFRAC20":        dict(fn=sig_upfrac,   long_high=True,  hist=252,
                               formula="upfrac20 = mean(ret > 0, 20s)"),
    "L8_MOM_IN_LOWVOL":   dict(fn=sig_mom,      long_high=True,  hist=252,
                               cond=sig_vol, cond_low_half=True,
                               formula="mom(252,skip21) ranked WITHIN the low-vol126 half"),
    "L9_LIMITDOWN_BOUNCE": dict(fn=sig_nlimdn,  long_high=True,  hist=126,
                               formula="nlimdn5 = count(limit-down, 5s)"),
}


# ---------------------------------------------------------------------------
def conditional_legs(sig: pd.DataFrame, cond: pd.DataFrame, uni: dict, q: int = 5,
                     long_high: bool = True, cond_low_half: bool = True):
    """Double sort (PREREG §2-L8): keep the low (or high) half of the universe by
    `cond`, rank `sig` WITHIN that half, take its top/bottom quintile.

    Book size is held at ~len(universe)/q so that L8 is the same 20-name book as every
    other look and is not advantaged by concentration.
    """
    longs, shorts = {}, {}
    for d, names in uni.items():
        cv = cond.loc[d, names].dropna()
        if len(cv) < 20:
            continue
        med = cv.median()
        half = list(cv[cv <= med].index) if cond_low_half else list(cv[cv >= med].index)
        s = sig.loc[d, half].dropna()
        k = max(int(round(len(names) / q)), 1)          # book size from the FULL universe
        if len(s) < 2 * k:
            continue
        ordered = s.sort_values(ascending=False)
        hi, lo = list(ordered.index[:k]), list(ordered.index[-k:])
        longs[d], shorts[d] = (hi, lo) if long_high else (lo, hi)
    return longs, shorts


def liqw_targets(medturn: pd.DataFrame, uni: dict, top_n: int = 30) -> dict:
    """BM3 LIQW30 membership: top-30 of the universe by trailing median turnover.

    NOTE the simulator is equal-weight, so this is a top-30 liquid basket, not a true
    turnover-weighted index. Reported as a cap-weight PROXY only, never verdict-bearing
    (PREREG §6).
    """
    out = {}
    for d, names in uni.items():
        row = medturn.loc[d, names].dropna()
        if len(row) < 10:
            continue
        out[d] = list(row.nlargest(min(top_n, len(row))).index)
    return out


def oracle_signal(panel: dict, fwd: int = 21) -> pd.DataFrame:
    """SIMULATOR QA PROBE ONLY — uses the future on purpose. Never a candidate."""
    c = panel["close"]
    return c.shift(-fwd) / c.shift(-1) - 1.0


def membership_overlap(a: dict, b: dict) -> float:
    """Mean per-rebalance overlap of two books' holdings (gates R1/R4)."""
    common = sorted(set(a) & set(b))
    if not common:
        return float("nan")
    return float(np.mean([len(set(a[d]) & set(b[d])) / max(len(a[d]), 1) for d in common]))


def xs_rank_corr(a: pd.DataFrame, b: pd.DataFrame, uni: dict) -> float:
    """Mean daily cross-sectional Spearman rank corr, over universe members only
    (PREREG-CHECKLIST §1: the pool is MEMBERS, not the full panel). Gates R2/R3."""
    vals = []
    for d, names in uni.items():
        x = a.loc[d, names]
        y = b.loc[d, names]
        j = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
        if len(j) >= 20:
            # Spearman = Pearson on ranks. Computed by hand because pandas routes
            # method="spearman" through scipy, which this venv does not have.
            vals.append(j["x"].rank().corr(j["y"].rank()))
    return float(np.nanmean(vals)) if vals else float("nan")
