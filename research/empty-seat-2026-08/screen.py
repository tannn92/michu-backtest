"""empty-seat-2026-08 — does ANYTHING we already computed pay when the franchise is FLAT?

Implements PREREG.txt (frozen BEFORE this file produced a number) EXACTLY.
Meta-study: 13 already-computed pnl series x 1 mask (BTC below its SMA200, shift-1).
No new alpha is invented; 9 of the 13 are rebuilt from their family PREREG through the
canonical Tier-1 harness (research/alpha-lab/alpha_lib.py), 3 are reference factors and
1 is read verbatim from registry/pnl/.

Run: PYTHONPATH=. .venv/bin/python research/empty-seat-2026-08/screen.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

OUT = "research/empty-seat-2026-08"
PNL_STORE = "research/alpha-lab/registry/pnl/ohlc-geometry__A1_clv10_wk.csv"
W0 = "2021-01-01"                      # study window start (PREREG s.4)
H1 = ("2021-01-01", "2023-12-31")
H2 = ("2024-01-01", "2099-01-01")
MIN_N = 50                             # alpha_lib.stats convention


# ------------------------------------------------------------------ helpers

def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    """Apply fn to each column's compacted (dropna) real-day series; reindex to calendar.

    Verbatim semantics of the sign-patterns family harness (PREREG S04).
    """
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


def bucket_stats(pnl: pd.Series, mask: pd.Series, lo: str, hi: str) -> dict:
    """Sharpe/ann/n on the days of [lo,hi] where mask is True (mask None = all days)."""
    p = pnl.loc[lo:hi]
    if mask is not None:
        p = p.where(mask.reindex(p.index).fillna(False))
    p = p.dropna()
    if len(p) < MIN_N or p.std() == 0:
        return dict(sharpe=np.nan, ann=np.nan, n=len(p))
    return dict(sharpe=float(p.mean() / p.std() * np.sqrt(365)),
                ann=float((1 + p).prod() ** (365 / len(p)) - 1),
                n=len(p))


def beta_to(pnl: pd.Series, mkt: pd.Series, mask: pd.Series) -> float:
    """Beta of the series to the EW market, computed INSIDE the masked days (F4 probe)."""
    df = pd.DataFrame({"p": pnl, "m": mkt}).loc[W0:]
    if mask is not None:
        df = df[mask.reindex(df.index).fillna(False)]
    df = df.dropna()
    if len(df) < MIN_N or df["m"].var() == 0:
        return np.nan
    return float(df["p"].cov(df["m"]) / df["m"].var())


def fmt(x, d=2):
    return "   nan" if x is None or (isinstance(x, float) and not np.isfinite(x)) \
        else f"{x:+{d + 4}.{d}f}"


# ------------------------------------------------------------------ panel + series

def main() -> None:
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    base = al.build_base(panel)
    O, H, L, C, QV = (panel["open"], panel["high"], panel["low"],
                      panel["close"], panel["qvol"])
    ret = base.ret
    print(f"panel: {ret.shape[1]} syms x {ret.shape[0]} days "
          f"({ret.index[0].date()}..{ret.index[-1].date()}); "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")

    # ---------------- the flat mask (PREREG s.3) --------------------------------
    btc = C["BTCUSDT"]
    sma_btc = btc.rolling(200, min_periods=200).mean()
    flat_dec_btc = (btc <= sma_btc)                       # decided at close of the day
    flat_btc = flat_dec_btc.shift(1)                      # applies to pnl EARNED next day
    eth = C["ETHUSDT"]
    flat_eth = (eth <= eth.rolling(200, min_periods=200).mean()).shift(1)
    flat_both = (flat_btc.astype("boolean") & flat_eth.astype("boolean"))
    long_btc = ~flat_btc.astype("boolean")

    def bmask(s):                                          # -> plain bool, NaN => False
        return s.astype("boolean").fillna(False).astype(bool)

    M_FLAT, M_LONG = bmask(flat_btc), bmask(long_btc)
    M_FLAT_E, M_FLAT_B = bmask(flat_eth), bmask(flat_both)
    w = slice(W0, None)
    nfull = len(btc.loc[w].dropna())
    print(f"mask: window {W0}..{btc.index[-1].date()}  BTC-flat "
          f"{M_FLAT.loc[w].mean():.3f}  BTC-long {M_LONG.loc[w].mean():.3f}  "
          f"(n_days {nfull}); ETH-flat {M_FLAT_E.loc[w].mean():.3f}; "
          f"both-flat {M_FLAT_B.loc[w].mean():.3f}")

    # ---------------- (a) 9 factory series, rebuilt from family PREREGs ---------
    # S01 volume-liquidity A4_divergence (+)
    volz = (al.ts_mean(QV, 5) - al.ts_mean(QV, 60)) / al.ts_std(QV, 60)
    s01 = np.sign(C.pct_change(5, fill_method=None)) * volz

    # S02 ohlc A1_clv10 (+) ; S03 ohlc A6_nearhigh (+)
    rng = (H - L).where((H - L) > 0)
    s02 = ((C - L) / rng).rolling(10, min_periods=8).mean()
    s03 = -(H.rolling(10, min_periods=8).max() - C) / C

    # S04 sign-patterns A1_upfrac20 (+) — per-coin REAL-DAY window, sign(0) = not up
    s04 = per_coin(ret, lambda s: (s > 0).astype(float).rolling(20, min_periods=20).mean())

    # S05 jump-response A3_post_crash_bounce (+) — family harness construction
    sigma60 = al.ts_std(ret, 60).shift(1)
    jump = (ret.abs() > 2.0 * sigma60)
    down = (jump & (ret < 0)).astype(float)
    r3 = al.ts_mean(ret, 3)
    ev_dn = r3.where(down.shift(3) > 0)                   # at u=s+3 iff down-jump at s
    s05 = ev_dn.shift(1).rolling(87, min_periods=2).mean()

    # S06 beta-structure A3_corr_btc60 (+)
    s06 = ret.rolling(60, min_periods=40).corr(ret["BTCUSDT"])

    # S07 higher-moments A3_ivol20, DECLARED LONG-LOW -> oriented (-ivol20)
    beta60 = (ret.rolling(60, min_periods=60).cov(base.mkt)
              .div(base.mkt.rolling(60, min_periods=60).var(), axis=0))
    ivol20 = ret.sub(beta60.mul(base.mkt, axis=0)).rolling(20, min_periods=20).std()
    s07 = -ivol20

    # S08 vol-dynamics A2_volofvol, DECLARED LONG-LOW -> oriented (-volofvol)
    s08 = -al.ts_std(ret, 5).rolling(30).std()

    # S09 interactions I1_mom30_in_lowvol20 (+)
    mom30 = al.ts_sum(np.log1p(ret), 30)
    vol20 = al.ts_std(ret, 20).replace(0, np.nan)
    lowvol_half = vol20.where(base.member).rank(axis=1, pct=True) <= 0.5
    s09 = mom30.where(lowvol_half)

    # ---------------- (b) 3 reference factors ----------------------------------
    s10 = C.pct_change(7, fill_method=None)               # REF_mom7
    s11 = C.pct_change(1, fill_method=None)               # REF_mom1
    s12 = -al.ts_std(ret, 20)                             # REF_lowvol20 (long low vol)

    SERIES = [
        ("S01", "volume-liquidity/A4_divergence", s01, 1),
        ("S02", "ohlc-geometry/A1_clv10", s02, 1),
        ("S03", "ohlc-geometry/A6_nearhigh", s03, 1),
        ("S04", "sign-patterns/A1_upfrac20", s04, 1),
        ("S05", "jump-response/A3_post_crash_bounce", s05, 1),
        ("S06", "beta-structure/A3_corr_btc60", s06, 1),
        ("S07", "higher-moments/A3_ivol20(long-low)", s07, 1),
        ("S08", "vol-dynamics/A2_volofvol(long-low)", s08, 1),
        ("S09", "interactions/I1_mom30_in_lowvol20", s09, 1),
        ("S10", "REF/mom7", s10, 1),
        ("S11", "REF/mom1", s11, 1),
        ("S12", "REF/lowvol20(long-low)", s12, 1),
    ]

    pnls: dict[str, pd.Series] = {}
    for sid, name, alpha, sign in SERIES:
        pnl, _ = al.ls_returns(alpha * sign, base, hold=1)
        pnls[sid] = pnl
        tr, te = al.stats(pnl, *al.TRAIN), al.stats(pnl, *al.TEST)
        print(f"  built {sid} {name:38s} TRAIN {tr['sharpe']:+.2f}  TEST {te['sharpe']:+.2f}")

    # ---------------- (c) stored series, verbatim -------------------------------
    stored = pd.read_csv(PNL_STORE, index_col=0, parse_dates=True)["pnl"]
    pnls["S13"] = stored
    SERIES.append(("S13", "ohlc-geometry/A1_clv10_wk [STORED/legacy]", None, 1))
    st_tr, st_te = al.stats(stored, *al.TRAIN), al.stats(stored, *al.TEST)
    print(f"  loaded S13 ohlc-geometry/A1_clv10_wk (verbatim)     "
          f"TRAIN {st_tr['sharpe']:+.2f}  TEST {st_te['sharpe']:+.2f}")

    # ---------------- CONTROL (not selectable) ----------------------------------
    print("\n== CONTROL: EW PIT-universe market return (beta anchor, NOT a candidate) ==")
    for lab, m in (("flat", M_FLAT), ("long", M_LONG), ("full", None)):
        s = bucket_stats(base.mkt, m, W0, "2099-01-01")
        print(f"   mkt {lab:4s}: sharpe {fmt(s['sharpe'])}  ann {fmt(s['ann'], 3)}  n={s['n']}")

    # ---------------- the screen -------------------------------------------------
    print("\n== SCREEN: flat vs long vs full (window 2021-01-01..end) ==")
    hdr = (f"{'id':4s} {'series':42s} {'FLATsh':>7s} {'LONGsh':>7s} {'FULLsh':>7s} "
           f"{'fl_H1':>7s} {'fl_H2':>7s} {'n_fl':>5s} {'n_lg':>5s} "
           f"{'flAnn':>8s} {'betaF':>7s}  verdict")
    print(hdr)
    print("-" * len(hdr))

    rows = []
    for sid, name, _alpha, _sign in SERIES:
        p = pnls[sid]
        fl = bucket_stats(p, M_FLAT, W0, "2099-01-01")
        lg = bucket_stats(p, M_LONG, W0, "2099-01-01")
        fu = bucket_stats(p, None, W0, "2099-01-01")
        fl1 = bucket_stats(p, M_FLAT, *H1)
        fl2 = bucket_stats(p, M_FLAT, *H2)
        lg1 = bucket_stats(p, M_LONG, *H1)
        lg2 = bucket_stats(p, M_LONG, *H2)
        fu1 = bucket_stats(p, None, *H1)
        fu2 = bucket_stats(p, None, *H2)
        bF = beta_to(p, base.mkt, M_FLAT)

        c1 = np.isfinite(fl["sharpe"]) and fl["sharpe"] >= 1.0
        c2 = (np.isfinite(fl1["sharpe"]) and np.isfinite(fl2["sharpe"])
              and fl1["n"] >= MIN_N and fl2["n"] >= MIN_N
              and np.sign(fl1["sharpe"]) == np.sign(fl2["sharpe"]))
        c3 = (np.isfinite(fl["sharpe"]) and np.isfinite(lg["sharpe"])
              and fl["sharpe"] > lg["sharpe"])
        hit = bool(c1 and c2 and c3)
        verdict = "FLAT-PAYER" if hit else \
            "no (" + ",".join(n for n, c in (("C1", c1), ("C2", c2), ("C3", c3))
                              if not c) + " fail)"

        print(f"{sid:4s} {name:42s} {fmt(fl['sharpe'])} {fmt(lg['sharpe'])} "
              f"{fmt(fu['sharpe'])} {fmt(fl1['sharpe'])} {fmt(fl2['sharpe'])} "
              f"{fl['n']:5d} {lg['n']:5d} {fmt(fl['ann'], 3)} {fmt(bF)}  {verdict}")

        rows.append(dict(
            id=sid, series=name,
            flat_sharpe=round(fl["sharpe"], 3), long_sharpe=round(lg["sharpe"], 3),
            full_sharpe=round(fu["sharpe"], 3),
            flat_h1_sharpe=round(fl1["sharpe"], 3), flat_h2_sharpe=round(fl2["sharpe"], 3),
            long_h1_sharpe=round(lg1["sharpe"], 3), long_h2_sharpe=round(lg2["sharpe"], 3),
            full_h1_sharpe=round(fu1["sharpe"], 3), full_h2_sharpe=round(fu2["sharpe"], 3),
            flat_ann=round(fl["ann"], 4), long_ann=round(lg["ann"], 4),
            full_ann=round(fu["ann"], 4),
            n_flat=fl["n"], n_long=lg["n"], n_full=fu["n"],
            n_flat_h1=fl1["n"], n_flat_h2=fl2["n"],
            beta_mkt_in_flat=round(bF, 3),
            c1_flat_ge_1=c1, c2_half_sign=c2, c3_flat_gt_long=c3,
            verdict="FLAT-PAYER" if hit else "NO"))

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "results.csv"), index=False)
    print(f"\nwrote {len(df)} rows -> {OUT}/results.csv "
          f"(multiplicity: 13 series x 1 mask = 13 screen looks)")

    # ---------------- declared confirmatory robustness (hits only) --------------
    hits = df[df["verdict"] == "FLAT-PAYER"]["id"].tolist()
    print(f"\n== FLAT-PAYER hits: {hits if hits else 'NONE'} ==")
    for sid in hits:
        p = pnls[sid]
        ra = bucket_stats(p, M_FLAT_E, W0, "2099-01-01")
        rb = bucket_stats(p, M_FLAT_B, W0, "2099-01-01")
        print(f"  {sid} R-a ETH-flat mask : sharpe {fmt(ra['sharpe'])} n={ra['n']}")
        print(f"  {sid} R-b both-flat mask: sharpe {fmt(rb['sharpe'])} n={rb['n']}")
        pf = p.loc[W0:].where(M_FLAT.reindex(p.loc[W0:].index).fillna(False)).dropna()
        for y, g in pf.groupby(pf.index.year):
            sh = g.mean() / g.std() * np.sqrt(365) if g.std() > 0 and len(g) > 5 else np.nan
            print(f"    {sid} flat-days {y}: sharpe {fmt(sh)} sum-pnl {g.sum():+.3f} n={len(g)}")

    # ---------------- descriptive: is flat-vs-long a real split at all? ---------
    print("\n== descriptive: mean |Sharpe| gap flat-minus-long across the 13 ==")
    gap = (df["flat_sharpe"] - df["long_sharpe"]).dropna()
    print(f"   flat-minus-long Sharpe: mean {gap.mean():+.3f}  median {gap.median():+.3f} "
          f" min {gap.min():+.3f}  max {gap.max():+.3f}  n_positive {int((gap > 0).sum())}/13")
    print(f"   flat  Sharpe: mean {df['flat_sharpe'].mean():+.3f} "
          f"median {df['flat_sharpe'].median():+.3f}")
    print(f"   long  Sharpe: mean {df['long_sharpe'].mean():+.3f} "
          f"median {df['long_sharpe'].median():+.3f}")
    print(f"   full  Sharpe: mean {df['full_sharpe'].mean():+.3f} "
          f"median {df['full_sharpe'].median():+.3f}")
    print(f"   corr(flat_sharpe, long_sharpe) across the 13 = "
          f"{df['flat_sharpe'].corr(df['long_sharpe']):+.3f}")


if __name__ == "__main__":
    main()
