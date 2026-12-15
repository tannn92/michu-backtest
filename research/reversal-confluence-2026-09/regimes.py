"""G2(c) regime breakdown: per-year, per halving band, per BTC SMA200 state.

Reads the trade-level parquets the harness wrote and re-scores them by the entry bar's
regime label. `alpha_lib.btc_state` is already shift-1 (rule 7a); `halving_band` is a
calendar label so it needs no shift.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "alpha-lab"))
sys.path.insert(0, str(HERE))

import alpha_lib as AL  # noqa: E402
import harness as H  # noqa: E402


def pf(x: np.ndarray) -> float:
    g, b = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / b) if b > 0 else float("nan")


def main() -> int:
    parts = [pd.read_parquet(p) for p in sorted((HERE / "scratch" / "cells")
                                                .glob("*_trades.parquet"))]
    tr = pd.concat(parts, ignore_index=True)
    tr = tr[tr.score == "full"].copy()
    tr["dt"] = pd.to_datetime(tr.entry_ts, unit="ms", utc=True).dt.tz_localize(None)
    tr["year"] = tr.dt.dt.year
    tr["net"] = tr.ret - 2 * H.FEE_BPS / 1e4

    btc = pd.read_parquet(HERE / "scratch" / "klines" / "BTCUSDT_1d.parquet")
    btc.index = pd.to_datetime(btc.ts, unit="ms", utc=True).dt.tz_localize(None).dt.normalize()
    state = AL.btc_state(btc["close"])
    days = tr.dt.dt.normalize()
    tr["btc_state"] = days.map(state).astype("object")
    tr["band"] = AL.halving_band(pd.DatetimeIndex(days)).to_numpy()

    out = []
    for keys, sub in tr.groupby(["tf", "side", "thr", "exit"], dropna=False):
        for dim in ("year", "band", "btc_state"):
            for lab, s in sub.groupby(dim, dropna=True):
                if len(s) < 30:
                    continue
                out.append({"tf": keys[0], "side": keys[1], "thr": keys[2], "exit": keys[3],
                            "dim": dim, "label": str(lab), "n": int(len(s)),
                            "pf_gross": pf(s.ret.to_numpy()),
                            "pf_net": pf(s.net.to_numpy()),
                            "bps_net": float(s.net.mean() * 1e4)})
    df = pd.DataFrame(out)
    df.to_csv(HERE / "results_regimes.csv", index=False)
    print("=== regime breakdown (thr=10, exit=A, taker) ===")
    v = df[(df.thr == 10) & (df.exit == "A")]
    print(v.pivot_table(index=["dim", "label"], columns=["tf", "side"],
                        values="pf_gross").round(3).to_string())
    print("\n=== does any (tf, side, thr, exit) have gross PF >= 1.10 in EVERY year? ===")
    yr = df[df.dim == "year"]
    for keys, s in yr.groupby(["tf", "side", "thr", "exit"]):
        if len(s) >= 5 and (s.pf_gross >= 1.10).all():
            print("  ALL-YEARS:", keys, s.pf_gross.round(2).tolist())
    print("  (nothing printed above = no cell is uniformly above the bar)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
