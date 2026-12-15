"""Controls that separate a real lead-lag edge from long-bias / trend-overlay artifacts.

C1  random-timing bootstrap matched on average exposure AND mean holding period
C2  beta-hedged (market-neutral) lead-lag: long alt basket / short beta*BTC
C3  high-beta minus low-beta alt spread, directed by BTC's lag (the sharpest form
    of the cross-predictability claim; market-neutral by construction)

Usage: PYTHONPATH=. .venv/bin/python .../s03_controls.py --block train|test
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/opus5-sweep-2026-08/btc-alt-leadlag")
import lib_leadlag as L  # noqa: E402
from s01_stat_facts import BLOCKS, build, logret_k  # noqa: E402
from s02_strategy import beta_weights, make_pos, run_cell, nw_t  # noqa: E402

RNG = np.random.default_rng(20260826)


def random_markov_signal(n: int, p_exposure: float, hold: float) -> np.ndarray:
    """0/1 path with target unconditional exposure and target mean holding time."""
    # two-state Markov: E[run length] = hold for BOTH states -> switch prob 1/hold
    q = min(max(1.0 / max(hold, 1.0), 1e-6), 1.0)
    s = np.empty(n)
    cur = 1.0 if RNG.random() < p_exposure else 0.0
    for i in range(n):
        s[i] = cur
        if RNG.random() < q:
            # re-draw the state with the target unconditional probability
            cur = 1.0 if RNG.random() < p_exposure else 0.0
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default="train")
    ap.add_argument("--nboot", type=int, default=2000)
    args = ap.parse_args()
    lo, hi = BLOCKS[args.block]
    D = build()
    ew = L.equal_weights(D["ret"])
    bw = beta_weights(D["ret"], D["btc"])
    btc_close = D["close"]["BTC"]
    idx = D["ret"].index

    print(f"BLOCK={args.block}  {lo}..{hi}")

    # ------------------------------------------------------------------ C1
    print("\n" + "=" * 78)
    print("C1 — random-timing bootstrap (matched exposure + holding period)")
    print("=" * 78)
    print("  NOTE: the `zcont` encoding scales position by 1/rolling-vol, so a plain 0/1")
    print("  random benchmark would credit vol-targeting to 'timing'. Benchmark B keeps")
    print("  the strategy's exact |position| path and randomises ONLY the direction.")
    cells = [
        ("PRIMARY  k=1 h=1 sign LF EW", 1, 1, "sign", "LF", ew),
        ("BEST-TRN k=2 h=3 zcont LF EW", 2, 3, "zcont", "LF", ew),
        ("         k=3 h=2 sign LF EW", 3, 2, "sign", "LF", ew),
        ("         k=3 h=2 zcont LF EW", 3, 2, "zcont", "LF", ew),
    ]
    for label, k, h, enc, book, wmat in cells:
        for src, sig in (("BTC-lag", logret_k(btc_close, k)),
                         ("own-mom", np.log1p(D["basket"].fillna(0.0)).rolling(k).sum())):
            pos = make_pos(sig, h, book, enc)
            p, g, n = run_cell(D, wmat, pos, lo, hi)
            expo, hold = p["exposure"], p["hold_days"]
            sub = L.slice_dates(pd.Series(1, index=idx), lo, hi).index
            nb = len(sub)
            mag = pos.abs()
            on_frac = float(L.slice_dates((pos.abs() > 1e-9).astype(float), lo, hi).mean())
            shA_g, shA_n, shB_g, shB_n = [], [], [], []
            for _ in range(args.nboot):
                # A: plain 0/1 matched on mean exposure + holding
                rs = random_markov_signal(nb, expo, hold)
                rpos = pd.Series(0.0, index=idx); rpos.loc[sub] = rs
                _p, _, _ = run_cell(D, wmat, rpos, lo, hi)
                shA_g.append(_p["gross_sharpe"]); shA_n.append(_p["sharpe"])
                # B: magnitude-preserving, direction randomised
                rs2 = random_markov_signal(nb, on_frac, hold)
                rpos2 = pd.Series(0.0, index=idx)
                rpos2.loc[sub] = rs2 * mag.reindex(sub).fillna(0.0).values
                _p2, _, _ = run_cell(D, wmat, rpos2, lo, hi)
                shB_g.append(_p2["gross_sharpe"]); shB_n.append(_p2["sharpe"])
            shA_g, shA_n = np.array(shA_g), np.array(shA_n)
            shB_g, shB_n = np.array(shB_g), np.array(shB_n)
            print(f"\n  {label}   signal={src}")
            print(f"    signal    gross_Sh={p['gross_sharpe']:+.3f} net_Sh={p['sharpe']:+.3f}"
                  f"  expo={expo:.3f} on={on_frac:.3f} hold={hold:.2f}d turn={p['turn_ann']:.0f}x")
            print(f"    randA 0/1 gross mean={shA_g.mean():+.3f} sd={shA_g.std():.3f}"
                  f"   -> signal pct: gross {(shA_g < p['gross_sharpe']).mean()*100:5.1f}%"
                  f"  net {(shA_n < p['sharpe']).mean()*100:5.1f}%")
            print(f"    randB mag gross mean={shB_g.mean():+.3f} sd={shB_g.std():.3f}"
                  f"   -> signal pct: gross {(shB_g < p['gross_sharpe']).mean()*100:5.1f}%"
                  f"  net {(shB_n < p['sharpe']).mean()*100:5.1f}%")

    # ------------------------------------------------------------------ C2
    print("\n" + "=" * 78)
    print("C2 — beta-hedged lead-lag (long alt basket, short beta*BTC): pure alpha test")
    print("=" * 78)
    basket = D["basket"]
    cov = basket.rolling(90).cov(D["btc"]); var = D["btc"].rolling(90).var()
    beta_r = (cov / var).shift(1)
    hedged = basket - beta_r * D["btc"]
    hs = L.slice_dates(hedged.dropna(), lo, hi)
    print(f"  UNCONDITIONAL hedged series (always-on): Sharpe={L.sharpe(hs):+.3f}  "
          f"ann={hs.mean()*365*100:+.2f}%  t_NW={nw_t(hs, lags=5):+.2f}")
    print("  (a long/flat book on a positively-drifting hedged series inherits ~expo x")
    print("   that drift for free; only the LS row isolates conditional information.)")
    print(f"  {'k':>2} {'h':>2} {'book':>4}  {'gross_Sh':>9} {'ann_ret':>9} {'t_NW':>7}")
    for k in (1, 2, 3):
        for h in (1, 2, 3):
            for book in ("LS", "LF"):
                pos = make_pos(logret_k(btc_close, k), h, book, "sign")
                r = (pos * hedged).dropna()
                r = L.slice_dates(r, lo, hi)
                print(f"  {k:>2} {h:>2} {book:>4}  {L.sharpe(r):+9.3f} "
                      f"{r.mean()*365*100:+8.2f}% {nw_t(r, lags=5):+7.2f}")

    # ------------------------------------------------------------------ C3
    print("\n" + "=" * 78)
    print("C3 — high-beta minus low-beta alt spread, directed by BTC's lag")
    print("=" * 78)
    ret = D["ret"]
    var = D["btc"].rolling(90).var()
    betas = ret.apply(lambda c: c.rolling(90).cov(D["btc"]) / var).shift(1)
    betas = betas.where(ret.notna().shift(1, fill_value=False))
    rk = betas.rank(axis=1, pct=True)
    n_ok = betas.notna().sum(axis=1)
    hi_m = (rk >= 0.7) & (n_ok.values[:, None] >= 10)
    lo_m = (rk <= 0.3) & (n_ok.values[:, None] >= 10)
    w_hi = hi_m.astype(float).div(hi_m.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    w_lo = lo_m.astype(float).div(lo_m.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    spread_w = w_hi - w_lo
    print(f"  {'k':>2} {'h':>2}  {'gross_Sh':>9} {'net_Sh':>8} {'ann_gross':>10} {'t_NW':>7}"
          f" {'turn':>7}")
    for k in (1, 2, 3):
        for h in (1, 2, 3):
            pos = make_pos(logret_k(btc_close, k), h, "LS", "sign")
            w = spread_w.mul(pos.reindex(spread_w.index), axis=0)
            g, n, t = L.apply_costs(w, ret)
            gs = L.slice_dates(g, lo, hi); ns = L.slice_dates(n, lo, hi)
            ts = L.slice_dates(t, lo, hi)
            print(f"  {k:>2} {h:>2}  {L.sharpe(gs):+9.3f} {L.sharpe(ns):+8.3f} "
                  f"{gs.mean()*365*100:+9.2f}% {nw_t(gs, lags=5):+7.2f} {ts.mean()*365:7.1f}x")
    # unconditional spread (always long hi-beta / short lo-beta) for reference
    g0, n0, t0 = L.apply_costs(spread_w, ret)
    print(f"  unconditional hi-lo beta spread: gross_Sh="
          f"{L.sharpe(L.slice_dates(g0, lo, hi)):+.3f} "
          f"ann={L.slice_dates(g0, lo, hi).mean()*365*100:+.2f}%")


if __name__ == "__main__":
    main()
