"""EXPLORATORY (not in PREREG): is the F-D quarter 'setup' anything more than a plain 10-bar breakout?
Same stop/TP/time-stop machinery; target = U[2,8] ATR (as N-setup). Groups: plain breakout (no reclaim),
setup (reclaim of last closed quarter POC + breakout, any target), book bars."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import run as R

def job(sym):
    try:
        d = R.load("F-D", sym)
    except FileNotFoundError:
        return []
    ends, pocs, touch = R.cycle_pocs(d, "quarter", 0.010)
    out = []
    hh = pd.Series(d["h"]).rolling(10, min_periods=10).max().shift(1).to_numpy(float)
    ll = pd.Series(d["lo"]).rolling(10, min_periods=10).min().shift(1).to_numpy(float)
    for side, sgn in (("LONG", 1.0), ("SHORT", -1.0)):
        brk = (d["c"] > hh) if sgn > 0 else (d["c"] < ll)
        brk &= np.isfinite(d["atr"]) & (np.arange(d["n"]) >= 200) & (np.arange(d["n"]) < d["n"] - 2)
        su = R.setup_bars(d, ends, pocs, sgn)
        for grp, m in (("plain_brk", brk), ("setup", su)):
            ev = np.array(R.dedupe(list(np.flatnonzero(m))), dtype=np.int64)
            if not len(ev):
                continue
            rng = R.rng_for("explore", sym, side, grp)
            tt = np.repeat(ev, 50)
            dd = rng.uniform(2, 8, len(tt))
            rs = R.simulate(d, tt, d["c"][tt] + sgn * dd * d["atr"][tt], sgn)["r"].reshape(len(ev), 50)
            for i, t in enumerate(ev):
                out.append({"sym": sym, "side": side, "grp": grp, "ts": int(d["ts"][t]),
                            "r": np.nanmean(rs[i])})
    return out

if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(8) as p:
        rows = [r for x in p.map(job, R.FRAMES["F-D"]["syms"]) for r in x]
    df = pd.DataFrame(rows)
    df["per"] = np.where(df.ts <= R.ms("2023-12-31", True), "TRAIN", "TEST")
    print(df.groupby(["side", "grp", "per"]).r.agg(["count", "mean"]).round(3))
    print(df.groupby(["side", "grp"]).r.agg(["count", "mean"]).round(3))
    ev = pd.read_parquet(Path(__file__).parent / "scratch" / "events.parquet")
    b = ev[(ev.frame == "F-D") & (ev.cycle == "quarter") & (ev.kind == "book") & ev.r.notna()].copy()
    b["y"] = pd.to_datetime(b.ts, unit="ms").dt.year
    for side, g in b.groupby("side"):
        r = np.sort(g.r.to_numpy())
        print(side, "n", len(r), "mean", r.mean().round(3), "strip top5", r[:-5].mean().round(3),
              "top5", r[-5:].round(2), "n_sym", g.sym.nunique())
        print(g.groupby("y").r.agg(["count", "mean"]).round(2).T.to_string())
