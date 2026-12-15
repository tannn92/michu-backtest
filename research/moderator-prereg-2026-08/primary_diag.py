"""BATTERY diagnostics on the 4 PRE-SPECIFIED primary cells (PREREG §8.1) + the F4
age-composition descriptive. Not looks: no new cell, no new signal, no selection.

The frozen battery rule b3 only mandated phase-breakdown for |TEST| >= 0.7, which
skips mom14+/top30 (TEST +0.33) — the cell the M7 verdict actually turns on. Running
the diagnostic on a SUPERSET of the mandated cells cannot bias a verdict, so all four
pre-specified cells are reported here, plus the TRAIN offset dispersion (the M7 YES
hinges on a TRAIN number, and the frozen H28 rule demands offset dispersion be shown).

Run: PYTHONPATH=. .venv/bin/python research/moderator-prereg-2026-08/primary_diag.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
sys.path.insert(0, "research/moderator-prereg-2026-08")
import alpha_lib as al  # noqa: E402
import harness as H  # noqa: E402

SPOT_CACHE = "research/moderator-prereg-2026-08/scratch/binance_spot_exchangeinfo.json"


def main():
    panel = al.load_panel(fields=("close", "qvol"))
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    masks = {"top30": (rank <= 30) & ret.notna(),
             "mid": ((rank > 30) & (rank <= 150)) & ret.notna()}
    sig = {"mom14": close.pct_change(14, fill_method=None),
           "upfrac20": H.per_coin(ret, lambda s: (s > 0).astype(float)
                                  .rolling(20, min_periods=20).mean())}
    btc_st = al.btc_state(close["BTCUSDT"])

    print("=" * 100)
    print("A. The 4 PRE-SPECIFIED cells (PREREG §8.1): mom14+/upfrac20+, terc, EW, hold=5")
    for s in ("mom14", "upfrac20"):
        for t in ("top30", "mid"):
            w = H.target_weights(sig[s], masks[t], adv, "terc", "ew")
            nets = [H.run_offset(w, ret, 5, o)[0] for o in range(5)]
            tr = [H.sharpe(n, *al.TRAIN) for n in nets]
            te = [H.sharpe(n, *al.TEST) for n in nets]
            pf = pd.concat(nets, axis=1).median(axis=1)
            print("-" * 100)
            print(f"{s}+ {t}: TRAIN med {np.median(tr):+.3f} offsets "
                  f"[{min(tr):+.2f},{max(tr):+.2f}] {[round(x, 2) for x in tr]}")
            print(f"{' ' * (len(s) + len(t) + 3)}TEST  med {np.median(te):+.3f} offsets "
                  f"[{min(te):+.2f},{max(te):+.2f}] {[round(x, 2) for x in te]}")
            yr = pf.groupby(pf.index.year).apply(
                lambda x: x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan)
            print("  per-year: " + " ".join(f"{y}:{v:+.2f}" for y, v in yr.items()
                                            if v == v))
            hb = al.phase_stats(pf, al.halving_band(pf.index))
            bs = al.phase_stats(pf, btc_st.reindex(pf.index))
            print("  halving : " + " ".join(f"{r.phase}:{r.sharpe:+.2f}"
                                            for r in hb.itertuples()))
            print("  btc     : " + " ".join(f"{r.phase}:{r.sharpe:+.2f}"
                                            for r in bs.itertuples()))
            trp = pf.loc[al.TRAIN[0]:al.TRAIN[1]].dropna()
            print(f"  TRAIN crash-strip (drop top-20 TRAIN days): "
                  f"{(lambda p: p.mean() / p.std() * np.sqrt(365))(trp.drop(trp.nlargest(20).index)):+.3f}")

    print("=" * 100)
    print("B. F4 age/composition descriptive (mandated double-sort concern; no pnl here)")
    spot = {x["symbol"] for x in json.load(open(SPOT_CACHE))["symbols"]}
    no_spot = pd.Series({c: (c not in spot) for c in close.columns})
    mid = masks["mid"]
    age = close.notna().cumsum()                       # days since first panel candle
    for lab, colmask in (("no_spot", no_spot[mid.columns].to_numpy()),
                         ("has_spot", (~no_spot[mid.columns]).to_numpy())):
        m = mid.copy()
        m.loc[:, ~colmask] = False
        for lo, hi, tag in ((al.TRAIN[0], al.TRAIN[1], "TRAIN"),
                            (al.TEST[0], al.TEST[1], "TEST ")):
            a = age.where(m).loc[lo:hi].stack().dropna()
            v = adv.where(m).loc[lo:hi].stack().dropna()
            n = m.loc[lo:hi].sum(axis=1)
            if len(a) == 0:
                print(f"  {lab:9s} {tag}: EMPTY")
                continue
            print(f"  {lab:9s} {tag}: member-days {len(a):6d}  members/day {n.mean():5.1f}  "
                  f"age(d) p25 {a.quantile(.25):5.0f} median {a.median():5.0f} p75 {a.quantile(.75):5.0f}  "
                  f"| ADV30 median ${v.median():,.0f}  | coins <120d = "
                  f"{(a < 120).mean():.1%}")
    print("=" * 100)


if __name__ == "__main__":
    main()
