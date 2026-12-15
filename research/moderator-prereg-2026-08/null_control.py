"""CONTROL added AFTER the PREREG freeze and AFTER the single TEST run.

It is NOT a look and it cannot promote, rescue or kill any cell. Its only job is to
measure the NOISE SCALE of this panel/book so a reader can judge a 78-look sweep:
what TRAIN/TEST Sharpe does a signal with ZERO information produce here?

Method: 30 seeded random signals per tier, run through the identical book
(tercile L/S, EW, hold=5, median-across-offsets, 6.5bps). Reports the null
distribution of TRAIN and TEST Sharpe, and the max |Sharpe| a 78-look sweep of pure
noise would be expected to throw up.

Run: PYTHONPATH=. .venv/bin/python research/moderator-prereg-2026-08/null_control.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
sys.path.insert(0, "research/moderator-prereg-2026-08")
import alpha_lib as al  # noqa: E402
import harness as H  # noqa: E402

N_DRAWS = 30
SEED = 20260830


def main():
    panel = al.load_panel(fields=("close", "qvol"))
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    masks = {"top30": (rank <= 30) & ret.notna(),
             "top50": (rank <= 50) & ret.notna(),
             "mid": ((rank > 30) & (rank <= 150)) & ret.notna()}
    rng = np.random.default_rng(SEED)
    print(f"NULL CONTROL — {N_DRAWS} zero-information signals per tier, identical book "
          f"(terc/EW/hold5/median-offset/6.5bps)", flush=True)
    for t, m in masks.items():
        tr, te, gr = [], [], []
        for _ in range(N_DRAWS):
            noise = pd.DataFrame(rng.standard_normal(close.shape),
                                 index=close.index, columns=close.columns)
            w = H.target_weights(noise, m, adv, "terc", "ew")
            nets, gross = [], []
            for off in range(5):
                n, g, _ = H.run_offset(w, ret, 5, off)
                nets.append(n)
                gross.append(g)
            tr.append(float(np.median([H.sharpe(n, *al.TRAIN) for n in nets])))
            te.append(float(np.median([H.sharpe(n, *al.TEST) for n in nets])))
            gr.append(float(np.median([H.sharpe(g, *al.TEST) for g in gross])))
        tr, te, gr = np.array(tr), np.array(te), np.array(gr)
        print(f"  {t:6s} TRAIN mean {tr.mean():+.3f} sd {tr.std(ddof=1):.3f} "
              f"p05 {np.percentile(tr, 5):+.2f} p95 {np.percentile(tr, 95):+.2f} | "
              f"TEST net mean {te.mean():+.3f} sd {te.std(ddof=1):.3f} "
              f"p05 {np.percentile(te, 5):+.2f} p95 {np.percentile(te, 95):+.2f} | "
              f"TEST gross mean {gr.mean():+.3f} sd {gr.std(ddof=1):.3f}", flush=True)
        print(f"         cost drag (gross-net, TEST Sharpe units) = "
              f"{(gr - te).mean():+.3f}; expected max |TEST gross Sharpe| over 78 "
              f"independent noise looks ~ {gr.std(ddof=1) * 2.9:+.2f}", flush=True)


if __name__ == "__main__":
    main()
