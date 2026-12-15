"""Stress the cross-sectional momentum candidate + reversal family.
Random-portfolio benchmark, robustness grid, short-term reversal scan."""
import numpy as np
import pandas as pd
from f14_xsec import load_panel, xsec_backtest, MAKER

TAKER = 0.00045
cut = pd.Timestamp("2024-01-01", tz="UTC")


def leg_backtest(px, lookback, skip, rebal, mode="mom", leg_frac=0.33, min_hist=90,
                 side="both", cost=MAKER):
    rets = px.pct_change(); dates = px.index; n = len(dates)
    out = pd.Series(0.0, index=dates); w = pd.Series(dtype=float); nweeks = 0
    for t in range(1, n):
        if len(w):
            out.iloc[t] = float((w * rets.iloc[t].reindex(w.index).fillna(0)).sum())
        if (t - 1) % rebal != 0:
            continue
        elig = [s for s in px.columns if px[s].iloc[:t + 1].notna().sum() >= min_hist + lookback + skip]
        if len(elig) < 6:
            continue
        if mode == "mom":
            sig = px[elig].iloc[t - skip] / px[elig].iloc[t - skip - lookback] - 1
        else:
            sig = -(px[elig].iloc[t] / px[elig].iloc[t - lookback] - 1)
        sig = sig.dropna()
        if len(sig) < 6:
            continue
        k = max(1, int(len(sig) * leg_frac))
        nw = pd.Series(0.0, index=sig.index)
        if side in ("both", "long"):
            nw[sig.nlargest(k).index] += 0.5 / k if side == "both" else 1.0 / k
        if side in ("both", "short"):
            nw[sig.nsmallest(k).index] += -0.5 / k if side == "both" else -1.0 / k
        allidx = nw.index.union(w.index)
        to = (nw.reindex(allidx).fillna(0) - w.reindex(allidx).fillna(0)).abs().sum()
        out.iloc[t] -= to * cost
        w = nw[nw != 0]; nweeks += 1
    return out, nweeks


def random_ls(px, rebal=7, min_hist=90, leg_frac=0.33, seed=0, cost=MAKER):
    rng = np.random.default_rng(seed)
    rets = px.pct_change(); dates = px.index; out = pd.Series(0.0, index=dates); w = pd.Series(dtype=float)
    for t in range(1, len(dates)):
        if len(w):
            out.iloc[t] = float((w * rets.iloc[t].reindex(w.index).fillna(0)).sum())
        if (t - 1) % rebal != 0:
            continue
        elig = [s for s in px.columns if px[s].iloc[:t + 1].notna().sum() >= min_hist + 14]
        if len(elig) < 6:
            continue
        k = max(1, int(len(elig) * leg_frac))
        perm = rng.permutation(elig)
        nw = pd.Series(0.0, index=elig)
        nw[perm[:k]] = 0.5 / k; nw[perm[k:2 * k]] = -0.5 / k
        allidx = nw.index.union(w.index)
        out.iloc[t] -= (nw.reindex(allidx).fillna(0) - w.reindex(allidx).fillna(0)).abs().sum() * cost
        w = nw[nw != 0]
    return out


def summ(r, lbl):
    s = []
    for pl, m in [("IS", r.index < cut), ("OOS", r.index >= cut)]:
        rr = r[m].dropna()
        sr = rr.mean() / rr.std() * np.sqrt(365) if rr.std() > 0 else np.nan
        s.append(f"{pl}: SR={sr:+.2f} t={rr.mean()/(rr.std()/np.sqrt(len(rr))):+.2f} ann={rr.mean()*365*100:+.0f}%")
    print(f"  {lbl}: " + " | ".join(s))


if __name__ == "__main__":
    px = load_panel("1d")
    print("=== ROBUSTNESS grid around MOM lb~7 skip~7 rebal=7 (MN, maker) ===")
    for lb in [5, 7, 10, 14]:
        for skip in [3, 7, 10]:
            strat, _, _ = xsec_backtest(px, lb, skip=skip, rebal=7, mode="mom")
            summ(strat, f"MOM lb={lb} skip={skip} rb7")
    print("\n=== RANDOM-PORTFOLIO benchmark (30 seeds) vs MOM lb7 skip7 rb7 ===")
    strat, _, _ = xsec_backtest(px, 7, skip=7, rebal=7, mode="mom")
    for pl, m in [("IS", strat.index < cut), ("OOS", strat.index >= cut)]:
        rand = np.array([random_ls(px, seed=sd)[m].dropna().mean() for sd in range(30)])
        sm = strat[m].dropna().mean()
        print(f"  {pl}: strat={sm*1e4:+.2f}bps/day vs random-LS p50={np.median(rand)*1e4:+.2f} "
              f"p95={np.percentile(rand,95)*1e4:+.2f} -> pctile={(sm>rand).mean()*100:.0f}")
    print("\n=== SHORT-TERM REVERSAL family (MN, maker) ===")
    for lb in [1, 3, 7]:
        for rb in [1, 3, 7]:
            strat, _, _ = xsec_backtest(px, lb, skip=0, rebal=rb, mode="rev")
            summ(strat, f"REV lb={lb} rb={rb}")
    print("\n=== LOWVOL cross-sectional (MN, maker) ===")
    for lb in [30, 60]:
        strat, _, _ = xsec_backtest(px, lb, skip=0, rebal=7, mode="lowvol")
        summ(strat, f"LOWVOL lb={lb} rb7")
