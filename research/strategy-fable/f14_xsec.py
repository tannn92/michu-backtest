"""Campaign 4: crypto cross-sectional across 43 perps. Point-in-time universe,
market-neutral winners-minus-losers, EW benchmark. Honest survivorship handling.

Data caveat: several majors (ETH/SOL/XRP/AAVE/ZEC/NEAR/JTO/WLD) have TRUNCATED history
in this store (data starts 2024-2025), so PIT eligibility = data-availability, not true
listing. Cross-section is thin pre-2021, rich 2023+. Survivorship: today's top-43 survivors
=> long-only momentum inflated; we prioritize MARKET-NEUTRAL L/S which strips both beta and
most survivorship. Funding P&L: only BTC/ETH funding data exists; L/S nets funding across
legs (flagged). Cost: maker 1.5bps/side on turnover.
"""
import glob
import numpy as np
import pandas as pd

BASE = "./data_store/binance"
SYMS = "BTC ETH SOL BNB XRP DOGE ADA AVAX LINK DOT POL LTC BCH ATOM NEAR APT ARB OP SUI INJ TIA SEI UNI AAVE FIL ETC XLM ALGO SAND AXS RUNE IMX GRT LDO CRV SNX DYDX PEPE WIF JUP JTO WLD ZEC".split()
MAKER = 0.00015


def load_panel(tf="1d"):
    cols = {}
    for s in SYMS:
        fs = sorted(glob.glob(f"{BASE}/{s}/{tf}/*.parquet"))
        if not fs:
            continue
        d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        d = d[(d.volume > 0) & (d.close > 0)].drop_duplicates("ts").sort_values("ts")
        d["dt"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.normalize()
        cols[s] = d.set_index("dt")["close"]
    px = pd.DataFrame(cols).sort_index()
    px = px[~px.index.duplicated()]
    return px


def xsec_backtest(px, lookback, skip=0, rebal=7, mode="mom", leg_frac=0.33,
                  min_hist=90, market_neutral=True, cost=MAKER):
    """Rank eligible coins by signal; long top leg_frac, short bottom (if MN).
    signal mom = ret(lookback skip); reversal = -ret(recent); lowvol=-vol.
    Rebalance every `rebal` days. Returns daily strat & EW benchmark return series."""
    rets = px.pct_change()
    dates = px.index
    n = len(dates)
    strat = pd.Series(0.0, index=dates)
    ew = pd.Series(0.0, index=dates)
    weights = pd.Series(dtype=float)  # current sym->weight
    ew_w = pd.Series(dtype=float)
    turnover_log = []
    for t in range(1, n):
        # accrue today's return on yesterday's weights
        if len(weights):
            r = rets.iloc[t].reindex(weights.index)
            strat.iloc[t] = float((weights * r.fillna(0)).sum())
        if len(ew_w):
            r = rets.iloc[t].reindex(ew_w.index)
            ew.iloc[t] = float((ew_w * r.fillna(0)).sum())
        # rebalance decision at close of bar t-? -> use info thru t (decide at t close, apply t+1)
        if (t - 1) % rebal != 0:
            continue
        # eligibility: has >= min_hist non-nan closes up to and incl t
        elig = [s for s in px.columns if px[s].iloc[:t + 1].notna().sum() >= min_hist + lookback + skip]
        if len(elig) < 6:
            continue
        # signal
        if mode in ("mom",):
            sig = px[elig].iloc[t - skip] / px[elig].iloc[t - skip - lookback] - 1
        elif mode == "rev":
            sig = -(px[elig].iloc[t] / px[elig].iloc[t - lookback] - 1)
        elif mode == "lowvol":
            sig = -rets[elig].iloc[t - lookback:t].std()
        sig = sig.dropna()
        if len(sig) < 6:
            continue
        k = max(1, int(len(sig) * leg_frac))
        longs = sig.nlargest(k).index
        shorts = sig.nsmallest(k).index
        new_w = pd.Series(0.0, index=sig.index)
        new_w[longs] = 0.5 / k
        if market_neutral:
            new_w[shorts] = -0.5 / k
        else:
            new_w[longs] = 1.0 / k  # long-only
            new_w[shorts] = 0.0
        # turnover cost applied on rebalance day
        allidx = new_w.index.union(weights.index)
        to = (new_w.reindex(allidx).fillna(0) - weights.reindex(allidx).fillna(0)).abs().sum()
        strat.iloc[t] -= to * cost
        turnover_log.append(to)
        weights = new_w[new_w != 0]
        ew_w = pd.Series(1.0 / len(sig), index=sig.index)
    return strat, ew, np.mean(turnover_log) if turnover_log else 0


def perf(r, lbl, split="2024-01-01"):
    cut = pd.Timestamp(split, tz="UTC")
    out = []
    for pl, m in [("IS", r.index < cut), ("OOS", r.index >= cut)]:
        rr = r[m]
        rr = rr[rr != 0] if False else rr
        rr = rr.dropna()
        if len(rr) < 30:
            out.append(f"{pl}:n={len(rr)} thin"); continue
        ann = rr.mean() * 365
        sr = rr.mean() / rr.std() * np.sqrt(365) if rr.std() > 0 else np.nan
        eq = (1 + rr).cumprod(); dd = (eq / eq.cummax() - 1).min()
        t = rr.mean() / (rr.std() / np.sqrt(len(rr)))
        out.append(f"{pl}: annNet={ann*100:+.1f}% Sharpe={sr:+.2f} t={t:+.2f} maxDD={dd*100:.0f}% totNet={(eq.iloc[-1]-1)*100:+.0f}%")
    return f"{lbl}\n    " + " | ".join(out)


if __name__ == "__main__":
    px = load_panel("1d")
    print(f"panel {px.shape}, {px.index.min().date()}->{px.index.max().date()}")
    print(f"coins available by year-end:")
    for y in [2020, 2021, 2022, 2023, 2024, 2025]:
        d = pd.Timestamp(f"{y}-12-31", tz="UTC")
        if d <= px.index.max():
            cnt = (px[px.index <= d].notna().sum() >= 90).sum()
            print(f"  {y}: {cnt} coins with >=90d history")
    # EW benchmark itself
    _, ew, _ = xsec_backtest(px, 30, rebal=7)
    print("\nEW benchmark (universe beta):")
    print(perf(ew, "  EW"))
    print("\n=== MARKET-NEUTRAL cross-sectional MOMENTUM (winners-minus-losers) ===")
    for lb in [7, 30, 90]:
        for skip in [0, 7]:
            for rb in [7, 30]:
                strat, ew, to = xsec_backtest(px, lb, skip=skip, rebal=rb, mode="mom")
                print(perf(strat, f"  MOM lb={lb} skip={skip} rebal={rb} (avg turnover {to:.2f})"))
