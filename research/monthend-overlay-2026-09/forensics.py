"""monthend-overlay-2026-09 — POST-TEST forensics (downgrade-only, disclosed in FINDINGS §9).

Adds NO look and changes NO verdict. It only locates, in calendar time, the drawdown
episodes that the frozen run (`out_run.txt`) reported as numbers, so the FINDINGS can say
*which* event the monthly clock could not exit. Every book here is re-built with exactly the
frozen harness code and reproduces the numbers already in `results.csv`.

Usage: PYTHONPATH=. .venv/bin/python research/monthend-overlay-2026-09/forensics.py
"""
from __future__ import annotations

import importlib.util
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("h", os.path.join(HERE, "harness.py"))
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)


def dd_worst(net: pd.Series) -> tuple[str, str, float]:
    eq = (1.0 + net.dropna()).cumprod()
    dd = eq / eq.cummax() - 1.0
    t = dd.idxmin()
    p = eq.loc[:t].idxmax()
    return str(p.date()), str(t.date()), float(dd.min() * 100)


def book(sym: str, cad: str, sl: slice | None = None):
    d = h.load(sym)
    if sl is not None:
        d = d.loc[sl]
    band = 0.02 if cad == "MB" else 0.0
    raw = h.sma_raw(d["px"], 200, band)
    w = int(np.where(raw.notna().values)[0][0])
    kind = "D" if cad == "D" else ("W" if cad == "W" else "M")
    m, _ = h.decision_mask(d.index, kind, w)
    bk = h.run_book(d, h.apply_cadence(raw, m), sym, lag=2, start=w)
    hd = h.hold_book(d, bk["ev"], sym)
    return bk, hd, d


def main() -> None:
    print("POST-TEST FORENSICS — locates in calendar time the drawdowns already reported")
    print("=" * 100)
    cases = [("GSPC", slice(None, "1993-01-28"), "B-ERA ^GSPC 1970-1993", 252.0),
             ("GSPC", None, "A4 ^GSPC full 1970-2026", 252.0),
             ("SPY", None, "M5 SPY 1993-2026", 252.0),
             ("BTCUSDT", None, "M3 BTC 2018-2026", 365.0),
             ("E1VFVN30", None, "M1 E1VFVN30 2016-2026", 252.0),
             ("VN30", None, "A1 VN30 index 2012-2026", 252.0)]
    for sym, sl, label, ann in cases:
        print(f"\n--- {label} ---")
        for cad in ("D", "M"):
            bk, hd, _ = book(sym, cad, sl)
            p, t, v = dd_worst(bk["net"])
            st = h.summarise(bk["net"], ann)
            print(f"    {cad:2s} Sharpe={st['sharpe']:.3f} ann={st['ann']*100:6.2f}% "
                  f"maxDD={v:7.2f}%  peak {p} -> trough {t}")
        p, t, v = dd_worst(hd)
        print(f"    hold                                maxDD={v:7.2f}%  peak {p} -> trough {t}")

    # the five worst single days of the ^GSPC M book in the pre-1993 era
    era = slice(None, "1993-01-28")
    bk, _, d = book("GSPC", "M", era)
    print("\n--- ^GSPC 1970-1993: five worst days of the MONTH-END book, and the daily book's "
          "position on the same days ---")
    bkd, _, _ = book("GSPC", "D", era)
    worst = bk["net"].nsmallest(5)
    for ts, v in worst.items():
        print(f"    {ts.date()}  M pnl {v*100:7.2f}%   D pnl {bkd['net'].loc[ts]*100:7.2f}%   "
              f"M held {bk['pos'].loc[ts]:.0f}  D held {bkd['pos'].loc[ts]:.0f}")


if __name__ == "__main__":
    main()
