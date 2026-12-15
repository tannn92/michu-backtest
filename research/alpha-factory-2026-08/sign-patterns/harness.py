"""SIGN-PATTERNS alpha family — factory-standard harness (researcher #8).

Implements EXACTLY the frozen PREREG.txt alpha list via the canonical Tier-1
harness research/alpha-lab/alpha_lib.py (PIT top-50 ADV30 shift-1, tercile L/S
gross 1.0, 6.5bps/side, TRAIN 2021-2023 / TEST 2024+, evaluate() runs both
directions = 2 looks per alpha).

Literal-reading choices (documented in FINDINGS.md):
- "day counts only where quote-volume>0": alpha_lib.load_panel keeps only days
  with base_volume>0 AND trades>0 (subsumes qvol>0); sign features computed on
  the per-coin compacted real-day return series (calendar gaps removed), then
  reindexed to the calendar. The first real day after a gap has undefined
  return (pct_change over gap is NaN) and is excluded from the sign series.
- Zero returns count as non-up: day sign = +1 if ret>0 else -1.
- Declared LONG-LOW alphas are negated so the "+" direction row of evaluate()
  is always the declared direction (no post-hoc flips; the "-" row exists only
  because evaluate() reports both, and counts toward multiplicity).
- A4 daily XS median of |ret20| is taken over that day's PIT member coins.
- Weekly variant (hold=7) computed for best 2 alphas by TRAIN net Sharpe of
  the declared (+) direction — per PREREG, declared to avoid TEST-picking.
- PREREG redundancy rule: mean daily XS Spearman corr of declared-direction
  alpha ranks vs 7d-momentum ranks > 0.8 -> KILL-REDUNDANT (reported per alpha).
"""
from __future__ import annotations

import sys

sys.path.insert(0, "research/alpha-lab")

import numpy as np
import pandas as pd

import alpha_lib as al

OUT = "research/alpha-factory-2026-08/sign-patterns"


def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    """Apply fn to each column's compacted (dropna) series; reindex to calendar."""
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


def streak_series(s: pd.Series) -> pd.Series:
    """Signed consecutive-day streak on a real-day return series.
    Day sign: +1 if ret>0 else -1 (zero = non-up)."""
    sg = pd.Series(np.where(s.values > 0, 1, -1), index=s.index)
    grp = (sg != sg.shift()).cumsum()
    ln = sg.groupby(grp).cumcount() + 1
    return sg * ln


def bin_entropy(p: pd.Series) -> pd.Series:
    """Binary entropy of up-fraction p; 0*log0 := 0; NaN preserved."""
    v = p.values.astype(float)
    q = 1.0 - v
    with np.errstate(divide="ignore", invalid="ignore"):
        h = -(v * np.log2(v) + q * np.log2(q))
    h = np.where((v <= 0) | (v >= 1), 0.0, h)
    h[np.isnan(v)] = np.nan
    return pd.Series(h, index=p.index)


def fliprate(s: pd.Series, n: int = 20) -> pd.Series:
    sg = pd.Series(np.where(s.values > 0, 1, -1), index=s.index)
    flip = (sg != sg.shift()).astype(float)
    flip.iloc[0] = np.nan  # no previous day: undefined, not a flip
    return flip.rolling(n, min_periods=n).mean()


def mean_xs_spearman(a: pd.DataFrame, b: pd.DataFrame,
                     member: pd.DataFrame) -> float:
    """Mean daily cross-sectional Spearman corr among member coins."""
    A, B = a.where(member), b.where(member)
    both = A.notna() & B.notna()
    Ar = A.where(both).rank(axis=1)
    Br = B.where(both).rank(axis=1)
    ax = Ar.sub(Ar.mean(axis=1), axis=0)
    bx = Br.sub(Br.mean(axis=1), axis=0)
    num = (ax * bx).sum(axis=1)
    den = np.sqrt((ax ** 2).sum(axis=1) * (bx ** 2).sum(axis=1))
    corr = num / den.replace(0, np.nan)
    return float(corr.mean())


def per_year(pnl: pd.Series, label: str) -> None:
    for yr, p in pnl.dropna().groupby(pnl.dropna().index.year):
        sh = p.mean() / p.std() * np.sqrt(365) if p.std() > 0 else np.nan
        print(f"    {label} {yr}: sharpe {sh:+.2f}  sum-pnl {p.sum():+.3f}  n={len(p)}")


def main() -> None:
    panel = al.load_panel(fields=("close", "qvol"))
    base = al.build_base(panel)
    ret, close = base.ret, panel["close"]
    print(f"panel: {ret.shape[1]} syms x {ret.shape[0]} days; "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")

    # ---- building blocks on per-coin real-day series
    upfrac20 = per_coin(ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean())
    streak = per_coin(ret, streak_series)
    upfrac30 = per_coin(ret, lambda s: (s > 0).astype(float)
                        .rolling(30, min_periods=30).mean())
    entropy30 = upfrac30.apply(bin_entropy)
    maxstreak30 = per_coin(ret, lambda s: streak_series(s).abs()
                           .rolling(30, min_periods=30).max())
    flip20 = per_coin(ret, fliprate)
    ret20 = per_coin(close, lambda s: s.pct_change(20))

    # A4: upfrac20 only where |ret20| < daily XS median among PIT members
    med = ret20.abs().where(base.member).median(axis=1)
    a4 = upfrac20.where(ret20.abs().lt(med, axis=0))

    # declared orientation: signal already oriented so "+" = declared long leg
    alphas = {
        "A1_upfrac20": upfrac20,        # LONG HIGH
        "A2_streak": -streak,           # LONG LOW (deepest down-streaks)
        "A3_sign_entropy30": -entropy30,  # LONG LOW (structured coins)
        "A4_upfrac_cond": a4,           # LONG HIGH
        "A5_maxstreak30": -maxstreak30,  # LONG LOW (avoid streaky)
        "A6_fliprate20": flip20,        # LONG HIGH (choppy)
    }

    mom7 = close.pct_change(7, fill_method=None)
    rows: list[dict] = []
    train_sh: dict[str, float] = {}
    pnl_store: dict[str, pd.Series] = {}

    for name, sig in alphas.items():
        red = mean_xs_spearman(sig, mom7, base.member)
        rr = al.evaluate("sign-patterns", name, sig, base)
        for r in rr:
            if red > 0.8 and r["direction"] == "+":
                r["verdict"] = "KILL-REDUNDANT-MOM"
        rows += rr
        plus = next(r for r in rr if r["direction"] == "+")
        train_sh[name] = plus["train_sharpe"]
        print(f"{name}: spearman_vs_mom7 {red:+.3f}")
        for r in rr:
            print(f"  {r}")
        for d, s in (("+", 1), ("-", -1)):
            pnl, _ = al.ls_returns(sig * s, base)
            pnl_store[f"{name}{d}"] = pnl
            per_year(pnl.loc[al.TEST[0]:al.TEST[1]], f"{name}{d} TEST")

    # weekly variant: best 2 by TRAIN net Sharpe of declared (+) direction
    best2 = sorted(train_sh, key=train_sh.get, reverse=True)[:2]
    print(f"weekly variant for best-2 by TRAIN sharpe: {best2}")
    for name in best2:
        rr = al.evaluate("sign-patterns", name + "_w7", alphas[name], base, hold=7)
        rows += rr
        for r in rr:
            print(f"  {r}")
        for d, s in (("+", 1), ("-", -1)):
            pnl, _ = al.ls_returns(alphas[name] * s, base, hold=7)
            pnl_store[f"{name}_w7{d}"] = pnl
            per_year(pnl.loc[al.TEST[0]:al.TEST[1]], f"{name}_w7{d} TEST")

    al.write_results(rows, f"{OUT}/results.csv")
    print(f"total looks (multiplicity): {len(rows)}")

    # G2 family DSR for the top TEST-sharpe look (context; only meaningful if PASS)
    df = pd.DataFrame(rows, columns=al.RESULTS_COLUMNS)
    top = df.loc[df["test_sharpe"].idxmax()]
    key = f"{top['alpha']}{top['direction']}"
    try:
        dsr = al.family_dsr(pnl_store[key], df)
        print(f"family DSR of top look {key} (test_sharpe {top['test_sharpe']}): {dsr}")
    except Exception as e:  # DSR helper optional — do not block results
        print(f"family DSR unavailable: {e}")

    mtr, mte = al.stats(base.mom_pnl, *al.TRAIN), al.stats(base.mom_pnl, *al.TEST)
    print(f"CONTEXT mom7 benchmark: TRAIN {mtr['sharpe']:+.2f} / TEST {mte['sharpe']:+.2f}")


if __name__ == "__main__":
    main()
