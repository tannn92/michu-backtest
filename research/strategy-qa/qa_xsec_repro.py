"""QA INDEPENDENT reproduction of fable Idea 14/15 (MN cross-sectional momentum, 43 perp).
Data-path independent: explicit first-real-bar PIT (not cumulative notna), own rank+MN
tercile+accrual. Reads FINDINGS to know CLAIM only; does NOT import fable lib.
Ref pm-30270 honesty-gate. Pre-reg: research/strategy-qa/PREREG_xsec_momentum.md
"""
import glob
import numpy as np
import pandas as pd

BASE = "./data_store/binance"
SYMS = "BTC ETH SOL BNB XRP DOGE ADA AVAX LINK DOT POL LTC BCH ATOM NEAR APT ARB OP SUI INJ TIA SEI UNI AAVE FIL ETC XLM ALGO SAND AXS RUNE IMX GRT LDO CRV SNX DYDX PEPE WIF JUP JTO WLD ZEC".split()
MAKER = 0.00015
TAKER = 0.00055  # 4.5bps + 1bps slip per side
SPLIT = "2024-01-01"


def load_panel(tf="1d"):
    """Independent load: per-coin, filter volume>0, day-normalize, outer-join wide close panel."""
    cols, first_bar = {}, {}
    for s in SYMS:
        fs = sorted(glob.glob(f"{BASE}/{s}/{tf}/*.parquet"))
        if not fs:
            continue
        d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        d = d[(d.volume > 0) & (d.close > 0)].drop_duplicates("ts").sort_values("ts")
        d["dt"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.normalize()
        s_close = d.set_index("dt")["close"]
        s_close = s_close[~s_close.index.duplicated()]
        cols[s] = s_close
        first_bar[s] = s_close.index.min()
    px = pd.DataFrame(cols).sort_index()
    px = px[~px.index.duplicated()]
    return px, first_bar


def backtest(px, lookback=7, skip=7, rebal=7, leg_frac=0.33, min_hist=90,
             market_neutral=True, long_only=False, short_only=False, cost=MAKER,
             sig_shift=0, use_rank=False, univ=None):
    """QA independent engine. sig_shift>0 = stale-signal teeth (must degrade).
    univ: optional list restricting eligible coins (for common-universe / drop-late stress)."""
    cols = list(px.columns) if univ is None else [c for c in px.columns if c in univ]
    P = px[cols]
    rets = P.pct_change()
    dates = P.index
    n = len(dates)
    # explicit first-real-bar per coin (independent PIT basis)
    first_idx = {}
    for c in cols:
        nn = np.where(P[c].notna().values)[0]
        first_idx[c] = nn[0] if len(nn) else n + 1
    strat = np.zeros(n)
    weights = {}
    turn = []
    for t in range(1, n):
        if weights:
            r = rets.iloc[t]
            strat[t] = sum(w * (r.get(c, 0.0) if pd.notna(r.get(c, np.nan)) else 0.0)
                           for c, w in weights.items())
        if (t - 1) % rebal != 0:
            continue
        ts = t - sig_shift  # stale-signal teeth
        if ts - skip - lookback < 0:
            continue
        # eligible: enough history since explicit first bar, up to and incl t
        elig = [c for c in cols if (t - first_idx[c]) >= (min_hist + lookback + skip)
                and pd.notna(P[c].iloc[ts - skip]) and pd.notna(P[c].iloc[ts - skip - lookback])]
        if len(elig) < 6:
            continue
        sig = {}
        for c in elig:
            p0 = P[c].iloc[ts - skip - lookback]
            p1 = P[c].iloc[ts - skip]
            if p0 > 0:
                sig[c] = p1 / p0 - 1.0
        if len(sig) < 6:
            continue
        ss = pd.Series(sig)
        if use_rank:
            ss = ss.rank()
        k = max(1, int(len(ss) * leg_frac))
        longs = ss.nlargest(k).index
        shorts = ss.nsmallest(k).index
        new_w = {}
        if long_only:
            for c in longs:
                new_w[c] = 1.0 / k
        elif short_only:
            for c in shorts:
                new_w[c] = -1.0 / k
        else:
            for c in longs:
                new_w[c] = 0.5 / k
            if market_neutral:
                for c in shorts:
                    new_w[c] = -0.5 / k
        allc = set(new_w) | set(weights)
        to = sum(abs(new_w.get(c, 0.0) - weights.get(c, 0.0)) for c in allc)
        strat[t] -= to * cost
        turn.append(to)
        weights = {c: w for c, w in new_w.items() if w != 0}
    return pd.Series(strat, index=dates), (np.mean(turn) if turn else 0.0)


def ew_bench(px, rebal=7, min_hist=90, univ=None):
    cols = list(px.columns) if univ is None else [c for c in px.columns if c in univ]
    P = px[cols]
    rets = P.pct_change()
    dates = P.index
    n = len(dates)
    first_idx = {c: (np.where(P[c].notna().values)[0][:1].tolist() or [n + 1])[0] for c in cols}
    out = np.zeros(n)
    w = {}
    for t in range(1, n):
        if w:
            r = rets.iloc[t]
            out[t] = sum(wt * (r.get(c, 0.0) if pd.notna(r.get(c, np.nan)) else 0.0) for c, wt in w.items())
        if (t - 1) % rebal != 0:
            continue
        elig = [c for c in cols if (t - first_idx[c]) >= min_hist and pd.notna(P[c].iloc[t])]
        if len(elig) < 6:
            continue
        w = {c: 1.0 / len(elig) for c in elig}
    return pd.Series(out, index=dates)


def metrics(r, mask=None):
    rr = r if mask is None else r[mask]
    rr = rr.dropna()
    if len(rr) < 30:
        return dict(n=len(rr), sr=np.nan, t=np.nan, ann=np.nan, dd=np.nan, tot=np.nan)
    ann = rr.mean() * 365
    sr = rr.mean() / rr.std() * np.sqrt(365) if rr.std() > 0 else np.nan
    eq = (1 + rr).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    tstat = rr.mean() / (rr.std() / np.sqrt(len(rr))) if rr.std() > 0 else np.nan
    return dict(n=len(rr), sr=sr, t=tstat, ann=ann * 100, dd=dd * 100, tot=(eq.iloc[-1] - 1) * 100)


def show(lbl, r, cut):
    m_is = metrics(r, r.index < cut)
    m_oos = metrics(r, r.index >= cut)
    print(f"{lbl}")
    print(f"    IS : n={m_is['n']} SR={m_is['sr']:+.2f} t={m_is['t']:+.2f} ann={m_is['ann']:+.1f}% DD={m_is['dd']:.0f}% tot={m_is['tot']:+.0f}%")
    print(f"    OOS: n={m_oos['n']} SR={m_oos['sr']:+.2f} t={m_oos['t']:+.2f} ann={m_oos['ann']:+.1f}% DD={m_oos['dd']:.0f}% tot={m_oos['tot']:+.0f}%")
    return m_is, m_oos


if __name__ == "__main__":
    cut = pd.Timestamp(SPLIT, tz="UTC")
    px, first_bar = load_panel("1d")
    print(f"panel {px.shape}  {px.index.min().date()} -> {px.index.max().date()}")
    fb = sorted(first_bar.items(), key=lambda kv: kv[1])
    print("first-bar (5 latest):", [(s, d.date().isoformat()) for s, d in fb[-8:]])
    late = [s for s, d in first_bar.items() if d >= pd.Timestamp("2024-01-01", tz="UTC")]
    print(f"late-entrants (first-bar>=2024): {late}")
    early = [s for s, d in first_bar.items() if d <= pd.Timestamp("2021-12-31", tz="UTC")]
    print(f"common-universe (first-bar<=2021, n={len(early)}): {early}")

    print("\n=== 1. REPRODUCE headline lb7 skip7 rebal7 MN maker ===")
    r, to = backtest(px, 7, 7, 7, cost=MAKER)
    show(f"  MN mom (turnover {to:.2f})", r, cut)

    print("\n=== 2. PIT teeth: stale-signal (shift +1) must DEGRADE ===")
    rs, _ = backtest(px, 7, 7, 7, cost=MAKER, sig_shift=1)
    show("  MN mom STALE(+1)", rs, cut)

    print("\n=== 3a. EW benchmark (must be OOS-negative) ===")
    ew = ew_bench(px)
    show("  EW", ew, cut)

    print("\n=== 3c. leg decomposition (MN vs long-only vs short-only) ===")
    rl, _ = backtest(px, 7, 7, 7, cost=MAKER, long_only=True)
    rsh, _ = backtest(px, 7, 7, 7, cost=MAKER, short_only=True)
    show("  LONG-only", rl, cut)
    show("  SHORT-only", rsh, cut)

    print("\n=== 3d. cost robustness: taker 5.5bps/side ===")
    rt, _ = backtest(px, 7, 7, 7, cost=TAKER)
    show("  MN mom TAKER", rt, cut)

    print("\n=== S1. common-universe (first-bar<=2021, both IS+OOS) ===")
    rc, _ = backtest(px, 7, 7, 7, cost=MAKER, univ=early)
    show(f"  MN mom common-univ (n={len(early)})", rc, cut)

    print("\n=== S2. drop late-entrants (exclude first-bar>=2024) ===")
    keep = [s for s in px.columns if s not in late]
    rd, _ = backtest(px, 7, 7, 7, cost=MAKER, univ=keep)
    show(f"  MN mom drop-late (n={len(keep)})", rd, cut)

    print("\n=== S3. OOS sub-period (calendar year) ===")
    for y in [2024, 2025, 2026]:
        lo = pd.Timestamp(f"{y}-01-01", tz="UTC")
        hi = pd.Timestamp(f"{y+1}-01-01", tz="UTC")
        m = metrics(r, (r.index >= lo) & (r.index < hi))
        print(f"  OOS {y}: n={m['n']} SR={m['sr']:+.2f} t={m['t']:+.2f} ann={m['ann']:+.1f}% tot={m['tot']:+.0f}%")

    print("\n=== 2b/S4. random-portfolio pctile + leave-one-coin-out (OOS) ===")
    # random L/S: pick random k longs / k shorts each rebal, same sizing
    rng = np.random.RandomState(42)
    oos_srs = []
    for it in range(200):
        # reuse backtest structure via a random-signal hack: assign random sig
        cols = list(px.columns)
        P = px[cols]; rets = P.pct_change(); dates = P.index; n = len(dates)
        first_idx = {c: (np.where(P[c].notna().values)[0][:1].tolist() or [n + 1])[0] for c in cols}
        strat = np.zeros(n); weights = {}
        for t in range(1, n):
            if weights:
                rr = rets.iloc[t]
                strat[t] = sum(w * (rr.get(c, 0.0) if pd.notna(rr.get(c, np.nan)) else 0.0) for c, w in weights.items())
            if (t - 1) % 7 != 0:
                continue
            elig = [c for c in cols if (t - first_idx[c]) >= (90 + 7 + 7) and pd.notna(P[c].iloc[t - 7])]
            if len(elig) < 6:
                continue
            k = max(1, int(len(elig) * 0.33))
            perm = rng.permutation(elig)
            longs, shorts = perm[:k], perm[k:2 * k]
            new_w = {c: 0.5 / k for c in longs}
            for c in shorts:
                new_w[c] = -0.5 / k
            allc = set(new_w) | set(weights)
            to = sum(abs(new_w.get(c, 0.0) - weights.get(c, 0.0)) for c in allc)
            strat[t] -= to * MAKER
            weights = {c: w for c, w in new_w.items() if w != 0}
        sr = metrics(pd.Series(strat, index=dates), pd.Series(strat, index=dates).index >= cut)["sr"]
        oos_srs.append(sr)
    oos_srs = np.array([s for s in oos_srs if not np.isnan(s)])
    real_oos = metrics(r, r.index >= cut)["sr"]
    pctile = (oos_srs < real_oos).mean() * 100
    print(f"  random L/S OOS SR: mean={oos_srs.mean():+.2f} p90={np.percentile(oos_srs,90):+.2f} max={oos_srs.max():+.2f}")
    print(f"  real MN OOS SR={real_oos:+.2f} -> pctile vs random = {pctile:.0f}")

    # leave-one-coin-out on OOS
    print("  leave-one-coin-out (OOS SR when each coin dropped):")
    loo = []
    for drop in px.columns:
        keep1 = [c for c in px.columns if c != drop]
        rr, _ = backtest(px, 7, 7, 7, cost=MAKER, univ=keep1)
        loo.append((drop, metrics(rr, rr.index >= cut)["sr"]))
    loo.sort(key=lambda x: x[1])
    print("    lowest 6 (most load-bearing):", [(s, round(v, 2)) for s, v in loo[:6]])
    print("    highest 3:", [(s, round(v, 2)) for s, v in loo[-3:]])
