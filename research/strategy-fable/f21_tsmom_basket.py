"""Campaign 6 — diversified crypto TSMOM basket. See TSMOM-PREREG.md (committed BEFORE run).

Panel of 43 binance daily series -> per-asset trend signals -> inverse-vol long/flat book,
weekly/daily rebalance, honest costs (5.5bps/turnover), BTC/ETH real funding + alt funding
drag sensitivity. Headline = a-priori ENSEMBLE (mean of 7 signals), grid = robustness only.
"""
import glob

import numpy as np
import pandas as pd
from statistics import NormalDist

BASE = "./data_store"
SYMS = ("BTC ETH SOL BNB XRP DOGE ADA AVAX LINK DOT POL LTC BCH ATOM NEAR APT ARB OP SUI INJ "
        "TIA SEI UNI AAVE FIL ETC XLM ALGO SAND AXS RUNE IMX GRT LDO CRV SNX DYDX PEPE WIF JUP "
        "JTO WLD ZEC").split()
COST = 0.00055           # taker 4.5bps + 1bp slip, per unit turnover
EVAL_START = pd.Timestamp("2020-01-01", tz="UTC")
OOS_SPLIT = pd.Timestamp("2024-07-01", tz="UTC")
CAP = 0.20               # per-asset weight cap
VOL_N = 30

# ---------------------------------------------------------------- load panel
def load_close_panel():
    cols = {}
    for s in SYMS:
        fs = sorted(glob.glob(f"{BASE}/binance/{s}/1d/*.parquet"))
        df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        df = df.drop_duplicates("ts").sort_values("ts")
        df = df[df["volume"] > 0]
        df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
        cols[s] = df.set_index("dt")["close"]
    return pd.DataFrame(cols).sort_index()


def load_funding_daily(name):
    fs = sorted(glob.glob(f"{BASE}/funding/binance/{name}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts")
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df.set_index("dt")["rate"].resample("1D").sum()  # daily total funding rate


# ---------------------------------------------------------------- signals
def donchian(close, n_in, n_out, ls=False):
    hi = close.rolling(n_in).max().shift(1)
    lo_x = close.rolling(n_out).min().shift(1)
    lo_in = close.rolling(n_in).min().shift(1)
    hi_x = close.rolling(n_out).max().shift(1)
    c = close.values
    out = np.full(len(c), np.nan)
    st = 0.0
    for i in range(len(c)):
        if not np.isfinite(hi.values[i]):
            continue
        if st == 0.0 and np.isnan(out[max(i - 1, 0)]) and i > 0:
            pass
        prev = st
        if prev <= 0 and c[i] > hi.values[i]:
            st = 1.0
        elif prev == 1.0 and np.isfinite(lo_x.values[i]) and c[i] < lo_x.values[i]:
            st = 0.0
        if ls:
            if prev >= 0 and np.isfinite(lo_in.values[i]) and c[i] < lo_in.values[i]:
                st = -1.0
            elif prev == -1.0 and np.isfinite(hi_x.values[i]) and c[i] > hi_x.values[i]:
                st = 0.0
        out[i] = st
    return pd.Series(out, index=close.index)


def build_signals(px, ls=False):
    """dict name -> DataFrame of s in {0,1} ({-1,0,1} if ls); NaN = not eligible."""
    sig = {}
    for n in (50, 100, 200):
        ma = px.rolling(n).mean()
        s = (px > ma).astype(float)
        if ls:
            s = s * 2 - 1
        s[ma.isna()] = np.nan
        sig[f"MA{n}"] = s
    for n in (90, 180):
        r = px / px.shift(n) - 1
        s = (r > 0).astype(float)
        if ls:
            s = s * 2 - 1
        s[r.isna()] = np.nan
        sig[f"TSMOM{n}"] = s
    for (a, b) in ((55, 20), (100, 50)):
        sig[f"DON{a}/{b}"] = px.apply(lambda col: donchian(col, a, b, ls=ls))
    return sig


# ---------------------------------------------------------------- book engine
def run_book(px, rets, s, sigma, rebal_days, fund_daily, alt_drag=0.0,
             ew=False, syms_subset=None, flat_w=False):
    """Simulate. s: signal DataFrame (fractional ok). Weights inverse-vol s/sigma normalized by
    sum(1/sigma) over eligible, cap CAP. ew=True: w=1/N_eligible*s. flat_w: w=s (single asset).
    Returns dict with daily net return series, turnover/yr, gross exposure series."""
    dates = px.index
    cols = list(px.columns) if syms_subset is None else syms_subset
    P = px[cols].values
    R = rets[cols].values
    S = s[cols].values
    SIG = sigma[cols].values
    fund = np.zeros((len(dates), len(cols)))
    for k, c in enumerate(cols):
        if c in fund_daily:
            fund[:, k] = fund_daily[c].reindex(dates).fillna(0.0).values
        else:
            fund[:, k] = alt_drag / 365.0
    i0 = dates.searchsorted(EVAL_START)
    pos = np.zeros(len(cols))       # dollar positions
    V = 1.0
    out_r, out_gross, tos = [], [], 0.0
    next_reb = i0
    for t in range(i0, len(dates)):
        # accrue day t return on positions set from info <= close t-1
        r = np.where(np.isfinite(R[t]), R[t], 0.0)
        pnl = float((pos * r).sum())
        f = float((np.where(pos > 0, pos, 0) * fund[t]).sum()
                  - (np.where(pos < 0, -pos, 0) * 0.0).sum())  # longs pay funding; shorts credited 0
        V2 = V + pnl - f
        out_r.append((V2 - V) / V if V > 0 else 0.0)
        out_gross.append(float(np.abs(pos).sum()) / V if V > 0 else 0.0)
        V = V2
        pos = pos * (1 + r)
        # rebalance at close t using signal(t)
        if t >= next_reb:
            st = S[t]
            sg = SIG[t]
            elig = np.isfinite(st) & np.isfinite(sg) & (sg > 0)
            w = np.zeros(len(cols))
            if elig.sum() > 0:
                if flat_w:
                    w[elig] = st[elig]
                elif ew:
                    w[elig] = st[elig] / elig.sum()
                else:
                    inv = 1.0 / sg[elig]
                    w[elig] = st[elig] * inv / inv.sum()
                w = np.clip(w, -CAP, CAP)
            tgt = w * V
            turn = float(np.abs(tgt - pos).sum())
            cost = COST * turn
            tos += turn
            V -= cost
            out_r[-1] = out_r[-1] - cost / (V + cost)  # attribute cost to this day
            pos = tgt * (V / (V + cost)) if V + cost > 0 else tgt
            next_reb = t + rebal_days
    idx = dates[i0:]
    ret = pd.Series(out_r, index=idx)
    yrs = len(ret) / 365.0
    return dict(ret=ret, gross=pd.Series(out_gross, index=idx), turnover_yr=tos / yrs)


# ---------------------------------------------------------------- metrics
def m(ret):
    ret = ret.dropna()
    if len(ret) == 0:
        return dict(sr=np.nan)
    mu, sd = ret.mean(), ret.std()
    sr = mu / sd * np.sqrt(365) if sd > 0 else np.nan
    eq = (1 + ret).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    yrs = len(ret) / 365.0
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    return dict(sr=sr, cagr=cagr, vol=sd * np.sqrt(365), dd=dd, tot=eq.iloc[-1] - 1, n=len(ret))


def wk_sr(ret):
    w = (1 + ret).resample("W").prod() - 1
    w = w[w != 0]
    return w.mean() / w.std() * np.sqrt(52) if w.std() > 0 else np.nan


def line(name, ret, to=None):
    a = m(ret)
    i = m(ret[ret.index < OOS_SPLIT])
    o = m(ret[ret.index >= OOS_SPLIT])
    ts = to if to is not None else 0.0
    return (f"{name:28s} SR={a['sr']:5.2f} (wkSR={wk_sr(ret):5.2f}) CAGR={a['cagr']*100:6.1f}% "
            f"vol={a['vol']*100:5.1f}% maxDD={a['dd']*100:6.1f}% | IS_SR={i['sr']:5.2f} "
            f"OOS_SR={o['sr']:5.2f} | turn/yr={ts:5.1f}x")


def per_year(ret, label):
    print(f"  per-year {label}:")
    for y, g in ret.groupby(ret.index.year):
        a = m(g)
        print(f"    {y}: ret={a['tot']*100:7.1f}%  SR={a['sr']:5.2f}  maxDD={a['dd']*100:6.1f}%")


# ---------------------------------------------------------------- main
def main():
    px = load_close_panel()
    rets = px.pct_change()
    lr = np.log(px / px.shift())
    sigma = (lr.rolling(VOL_N).std() * np.sqrt(365)).clip(lower=0.05)
    fund_daily = {"BTC": load_funding_daily("BTCUSDT"), "ETH": load_funding_daily("ETHUSDT")}

    n_listed = px.notna().sum(axis=1)
    print(f"panel {px.index[0].date()} -> {px.index[-1].date()}  assets listed: "
          f"2020-01: {int(n_listed.iloc[n_listed.index.searchsorted(EVAL_START)])}, "
          f"2022-01: {int(n_listed.iloc[n_listed.index.searchsorted(pd.Timestamp('2022-01-01', tz='UTC'))])}, "
          f"2024-07: {int(n_listed.iloc[n_listed.index.searchsorted(OOS_SPLIT)])}, "
          f"end: {int(n_listed.iloc[-1])}")

    sig_lf = build_signals(px, ls=False)
    sig_ls = build_signals(px, ls=True)

    # ---------------- benchmarks
    ones = px.notna().astype(float)
    ones[px.isna()] = np.nan
    print("\n=== BENCHMARKS (costed where rebalanced) ===")
    b_iv = run_book(px, rets, ones, sigma, 7, fund_daily)
    print(line("invvol-hold (weekly, fund)", b_iv["ret"], b_iv["turnover_yr"]))
    b_iv0 = run_book(px, rets, ones, sigma, 7, {})
    print(line("invvol-hold (no funding)", b_iv0["ret"], b_iv0["turnover_yr"]))
    b_ew = run_book(px, rets, ones, sigma, 7, fund_daily, ew=True)
    print(line("EW-hold (weekly, fund)", b_ew["ret"], b_ew["turnover_yr"]))
    btc_hold = rets["BTC"].reindex(px.index).loc[EVAL_START:].fillna(0)
    print(line("BTC hold (no cost/fund)", btc_hold))
    btc_hold_f = btc_hold - fund_daily["BTC"].reindex(btc_hold.index).fillna(0)
    print(line("BTC hold (with funding)", btc_hold_f))
    s200 = sig_lf["MA200"][["BTC"]]
    b_btc200 = run_book(px, rets, s200.reindex(columns=px.columns), sigma, 1, fund_daily,
                        syms_subset=["BTC"], flat_w=True)
    print(line("BTC SMA200 overlay (#014)", b_btc200["ret"], b_btc200["turnover_yr"]))

    # ---------------- HEADLINE ensemble (a-priori)
    ens = sum(sig_lf.values()) / len(sig_lf)   # NaN until all 7 warmed up
    print("\n=== HEADLINE: ENSEMBLE long/flat (7-signal mean, invvol, weekly) ===")
    res_e = {}
    for tag, drag in (("no-alt-funding", 0.0), ("alt-drag 5%/yr", 0.05), ("alt-drag 10%/yr", 0.10)):
        r = run_book(px, rets, ens, sigma, 7, fund_daily, alt_drag=drag)
        res_e[tag] = r
        print(line(f"ENSEMBLE wk [{tag}]", r["ret"], r["turnover_yr"]))
    e = res_e["alt-drag 10%/yr"]
    print(f"  avg gross exposure: {e['gross'].mean():.2f} (min {e['gross'].min():.2f} / "
          f"max {e['gross'].max():.2f})")
    per_year(e["ret"], "ENSEMBLE (10% drag)")
    per_year(b_iv["ret"], "invvol-hold")
    per_year(btc_hold, "BTC hold")

    # covid window
    cov = slice(pd.Timestamp("2020-02-15", tz="UTC"), pd.Timestamp("2020-04-15", tz="UTC"))
    print(f"  covid 2020-02-15..04-15: ens={((1+e['ret'][cov]).prod()-1)*100:.1f}% "
          f"invvol={((1+b_iv['ret'][cov]).prod()-1)*100:.1f}% "
          f"btc={((1+btc_hold[cov]).prod()-1)*100:.1f}%")

    # alpha regression vs invvol-hold
    a = e["ret"].align(b_iv["ret"], join="inner")
    y, x = a[0].values, a[1].values
    beta, alpha = np.polyfit(x, y, 1)
    resid = y - (alpha + beta * x)
    a_t = alpha / (resid.std() / np.sqrt(len(y)))
    print(f"  regression ens~invvol: beta={beta:.2f} alpha={alpha*365*100:.1f}%/yr t={a_t:.2f} "
          f"(iid SE, indicative)")
    corr_btc = e["ret"].corr(btc_hold)
    print(f"  corr(ens, BTC hold)={corr_btc:.2f}")

    # ---------------- GRID (robustness, multiple-testing-aware)
    print("\n=== GRID long/flat (7 signals x 2 rebal; 10%/yr alt drag) ===")
    srs = []
    for reb, rn in ((7, "wk"), (1, "dy")):
        for name, s in sig_lf.items():
            r = run_book(px, rets, s, sigma, reb, fund_daily, alt_drag=0.10)
            print(line(f"{name} {rn}", r["ret"], r["turnover_yr"]))
            srs.append(m(r["ret"])["sr"])
    srs = np.array(srs)
    T = len(e["ret"]) / 365.0
    g = 0.5772156649
    N = 28
    ppf = NormalDist().inv_cdf
    emax = np.sqrt(1 / T) * ((1 - g) * ppf(1 - 1 / N) + g * ppf(1 - 1 / (N * np.e)))
    print(f"  grid: mean SR={srs.mean():.2f} median={np.median(srs):.2f} min={srs.min():.2f} "
          f"max={srs.max():.2f} frac>0={np.mean(srs > 0)*100:.0f}%")
    print(f"  deflated context: E[max SR | null, N={N}, T={T:.1f}y]={emax:.2f}")

    # ---------------- long/short secondary
    print("\n=== SECONDARY long/short (weekly; shorts 0 funding credit; 10% drag on alt longs) ===")
    ens_ls = sum(sig_ls.values()) / len(sig_ls)
    r = run_book(px, rets, ens_ls, sigma, 7, fund_daily, alt_drag=0.10)
    print(line("ENSEMBLE L/S wk", r["ret"], r["turnover_yr"]))
    srs_ls = []
    for name, s in sig_ls.items():
        rr = run_book(px, rets, s, sigma, 7, fund_daily, alt_drag=0.10)
        print(line(f"{name} L/S wk", rr["ret"], rr["turnover_yr"]))
        srs_ls.append(m(rr["ret"])["sr"])
    print(f"  L/S grid mean SR={np.mean(srs_ls):.2f}")

    # save headline daily returns for later inspection
    e["ret"].to_csv("./research/strategy-fable/tsmom_ensemble_ret.csv")


if __name__ == "__main__":
    main()
