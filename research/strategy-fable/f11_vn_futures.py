"""Objective 1: VN30F1M futures overnight-hold & morning-bleed.
Data ts encodes LOCAL VN wall-clock (raw hours 09:00-14:45 = the local session).
So we DO NOT tz-convert; raw hour is local session time.
Session: 09:00 ATO/open, 09:00-11:30 & 13:00-14:30, 14:30 ATC/close (daily 'close').

Costs: futures RT ~2-3bps; sensitivity at 1/2/3/5 bps. Directly shortable, no T+2.5.
Roll: continuous front-month stitch; 3rd-Thursday roll days flagged & excluded variant.
Honesty: decide on closed bar, IS/OOS split 2022-01-01 (daily) / 2025-01-01 (intraday
since only 2.8yr), drift-matched benchmark, n>=30, gross+net.
"""
import glob
import numpy as np
import pandas as pd

BASE = "./data_store/vn_futures/VN30F1M"


def load(tf):
    fs = sorted(glob.glob(f"{BASE}/{tf}/*.parquet"))
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    d["dt"] = pd.to_datetime(d["ts"], unit="ms")  # naive = local wall clock
    return d


def is_third_thursday(dts):
    return (dts.dt.weekday == 3) & (dts.dt.day >= 15) & (dts.dt.day <= 21)


def drift_bench_signed(rets_pool, n_sample, direction, actual_mean, ndraws=2000, seed=1):
    """Random n_sample draws from the same return pool, times direction. pctile of |actual|."""
    rng = np.random.default_rng(seed)
    pool = rets_pool[np.isfinite(rets_pool)]
    means = np.array([direction * rng.choice(pool, n_sample, replace=True).mean()
                      for _ in range(ndraws)])
    strat = direction * actual_mean
    return float((strat > means).mean() * 100)


def perf_line(r, cost, lbl):
    r = r[np.isfinite(r)]
    if len(r) < 5:
        return f"{lbl}: n={len(r)} thin"
    net = r - cost
    sr = net.mean() / net.std() * np.sqrt(len(net)) if net.std() > 0 else np.nan
    ann = net.mean() * 252  # daily
    return (f"{lbl}: n={len(r)} gross={r.mean()*1e4:+.2f}bps net={net.mean()*1e4:+.2f}bps "
            f"t={net.mean()/ (net.std()/np.sqrt(len(net))):+.2f} winrate={(net>0).mean()*100:.0f}% "
            f"annNet~{ann*100:+.1f}%")


# ---------------- Overnight-hold (daily) ----------------
def overnight_test():
    d = load("1d")
    d["roll"] = is_third_thursday(d["dt"])
    d["overnight"] = d["open"].shift(-1) / d["close"] - 1   # buy ATC t, sell ATO t+1
    d["intraday"] = d["close"] / d["open"] - 1              # ATO->ATC same day
    d["cc"] = d["close"].pct_change()
    d["yr"] = d["dt"].dt.year
    SPLIT = pd.Timestamp("2022-01-01")
    print("\n===== VN30F1M OVERNIGHT (daily, buy ATC -> sell next ATO) =====")
    print(f"span {d.dt.min().date()}->{d.dt.max().date()}  roll-days={d.roll.sum()}")
    # note next-day open is roll-affected if t+1 is roll day
    for excl in [False, True]:
        dd = d.copy()
        if excl:
            # exclude when the exit open (t+1) is a roll day
            dd = dd[~dd["roll"].shift(-1).fillna(False).astype(bool)]
        tag = "excl-roll-exits" if excl else "all-days"
        for lbl, sub in [("IS(<2022)", dd[dd.dt < SPLIT]), ("OOS(>=2022)", dd[dd.dt >= SPLIT])]:
            on = sub["overnight"].values
            print(f"  overnight {tag} {lbl}: " + perf_line(on, 0, ""))
            intr = sub["intraday"].values
            print(f"  intraday  {tag} {lbl}: " + perf_line(intr, 0, ""))
    # drift + cost sensitivity on overnight long, all-days
    print("\n  -- overnight-LONG cost sensitivity & drift (all-days) --")
    for lbl, sub in [("IS", d[d.dt < SPLIT]), ("OOS", d[d.dt >= SPLIT])]:
        on = sub["overnight"].values
        on = on[np.isfinite(on)]
        pctile = drift_bench_signed(d["cc"].dropna().values, len(on), 1, on.mean())
        line = f"   {lbl} n={len(on)} gross={on.mean()*1e4:+.2f}bps drift-pctile(vs random daily-hold)={pctile:.0f}"
        for c in [1, 2, 3, 5]:
            line += f" | net@{c}bps={on.mean()*1e4 - c:+.2f}"
        print(line)
    # yearly overnight
    yr = d.groupby("yr")["overnight"].agg(["mean", "sem", "size"])
    yr["bps"] = yr["mean"] * 1e4
    yr["t"] = yr["mean"] / yr["sem"]
    print("\n  yearly overnight bps / t / n:")
    print(yr[["bps", "t", "size"]].round(2).to_string())
    return d


if __name__ == "__main__":
    overnight_test()
