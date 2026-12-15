"""H22 MOMENTUM-STRUCTURE MAP harness — implements PREREG.txt (frozen, commit ce17127) EXACTLY.

METHODOLOGY campaign: map, not alpha discovery. Every cell is a momentum/reversal
variant = kill-type-4 by construction; NO cell gets candidate status regardless of
numbers. Outputs: (1) map table, (2) frozen benchmark-neutralization decision,
(3) phase-breakdown for the 3 extreme cells.

Grid (frozen): formation F in {1, 3, 7, 14, 30, 90} days x hold H in {1, 5, 10} days
= 18 cells x 2 directions = 36 map-looks. Signal = close.pct_change(F), NO skip-day
(declared). H>1 uses median-across-all-rebalance-offsets (H28 rule).

Canonical semantics = research/alpha-lab/alpha_lib.py (PIT top-50 ADV30 shift-1,
tercile L/S gross 1.0, 6.5 bps/side, TRAIN 2021-2023 / TEST 2024+). alpha_lib is
NOT edited; the offset-aware ls_returns variant is copied here (keep mask:
arange % hold == offset), same as research/weekly-horizon-2026-08/harness.py.

Frozen benchmark rule: lab neutralization benchmark set =
{mom7-hold1 (kept for historical comparison)} UNION {every cell with
|TRAIN| >= 0.5 AND |TEST| >= 0.5 AND same sign}. If the additional set is empty
-> mom7 stays, and "momentum does not live at any horizon on this panel
2021-2026" is itself the finding. No added cells, no threshold change after
seeing the numbers.

Run: PYTHONPATH=. .venv/bin/python research/h22-mom-structure-2026-08/harness.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "research/alpha-lab")

import numpy as np
import pandas as pd

import alpha_lib as al

OUT = "research/h22-mom-structure-2026-08"
FORMATIONS = (1, 3, 7, 14, 30, 90)   # frozen
HOLDS = (1, 5, 10)                   # frozen
FAMILY = "h22-mom-structure"
BENCH_THRESH = 0.5                   # frozen benchmark-selection rule
N_PHASE_CELLS = 3                    # phase breakdown for 3 largest |TEST| cells


# ------------------------------------------------------------------ portfolio

def target_weights(alpha: pd.DataFrame, base: al.Base) -> pd.DataFrame:
    """Daily tercile L/S target weights, identical math to alpha_lib.ls_returns."""
    a = alpha.where(base.member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    return (long_m.astype(float).div(nl, axis=0) * 0.5
            - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)


def ls_offset(w: pd.DataFrame, base: al.Base, hold: int, offset: int,
              cost: float = al.COST):
    """Offset-aware copy of alpha_lib.ls_returns (keep: arange % hold == offset).

    Returns (net pnl, gross pnl, turnover). gross = same portfolios, cost=0.
    alpha_lib itself is NOT edited.
    """
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == offset, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    gross = (pos * base.ret).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross - turnover * cost, gross, turnover


def offset_metrics(net: pd.Series, gross: pd.Series, to: pd.Series) -> dict:
    return dict(
        train=al.stats(net, *al.TRAIN)["sharpe"],
        test=al.stats(net, *al.TEST)["sharpe"],
        gross_test=al.stats(gross, *al.TEST)["sharpe"],
        turn_yr=float(to.loc[al.TEST[0]:al.TEST[1]].mean() * 365),
    )


# ------------------------------------------------------------------ main

def main() -> None:
    print("== H22 MOMENTUM-STRUCTURE MAP: loading canonical panel ==")
    panel = al.load_panel(fields=("close", "qvol"))
    base = al.build_base(panel)
    close = panel["close"]
    print(f"panel: {base.ret.shape[1]} syms x {base.ret.shape[0]} days; "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}; "
          f"last day {base.ret.index[-1].date()}")
    mom_tr = al.stats(base.mom_pnl, *al.TRAIN)["sharpe"]
    mom_te = al.stats(base.mom_pnl, *al.TEST)["sharpe"]
    print(f"mom7-hold1 benchmark (alpha_lib): TRAIN {mom_tr:+.2f} TEST {mom_te:+.2f}")

    band = al.halving_band(base.ret.index)
    state = al.btc_state(close["BTCUSDT"])

    rows: list[dict] = []
    plus_pnls: dict[tuple[int, int], pd.Series] = {}   # (F, H) -> median-offset "+" net pnl

    for F in FORMATIONS:
        sig = close.pct_change(F, fill_method=None)    # frozen: no skip-day
        for direction, sgn in (("+", 1), ("-", -1)):
            w = target_weights(sig * sgn, base)
            for H in HOLDS:
                per_off = []
                pnls = []
                for off in range(H):
                    net, gross, to = ls_offset(w, base, hold=H, offset=off)
                    per_off.append(offset_metrics(net, gross, to))
                    pnls.append(net)
                po = pd.DataFrame(per_off)
                med = po.median()
                te_med = float(med["test"])
                if direction == "+":
                    # offset whose TEST net is closest to the median (phase series)
                    i_med = int((po["test"] - te_med).abs().idxmin())
                    plus_pnls[(F, H)] = pnls[i_med]
                row = dict(
                    family=FAMILY, alpha=f"F{F}_H{H}", direction=direction,
                    formation=F, hold=H, n_offsets=H,
                    train_med=round(float(med["train"]), 3),
                    test_med=round(te_med, 3),
                    test_min=round(float(po["test"].min()), 3),
                    test_max=round(float(po["test"].max()), 3),
                    gross_test_med=round(float(med["gross_test"]), 3),
                    turn_yr_med=round(float(med["turn_yr"]), 1),
                )
                rows.append(row)
                print(f"F={F:2d} H={H:2d} dir {direction} | TRAIN med "
                      f"{row['train_med']:+.2f} | TEST med {row['test_med']:+.2f} "
                      f"[{row['test_min']:+.2f},{row['test_max']:+.2f}] "
                      f"gross {row['gross_test_med']:+.2f} | "
                      f"turn {row['turn_yr_med']:.0f}x")

    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(OUT, "results.csv"), index=False)

    # ------------------------------------------------------------ map tables
    plus = res[res.direction == "+"].set_index(["formation", "hold"])
    minus = res[res.direction == "-"].set_index(["formation", "hold"])

    def table(df: pd.DataFrame, colname: str) -> pd.DataFrame:
        return (df[colname].unstack("hold")
                .reindex(index=FORMATIONS, columns=HOLDS)
                .rename_axis(index="F", columns="H"))

    for lab, colname in (("TRAIN", "train_med"), ("TEST", "test_med"),
                         ("TEST gross", "gross_test_med")):
        print(f"\n== '+' direction (long high past return) — net {lab} Sharpe "
              f"(median-offset) ==")
        print(table(plus, colname).round(2).to_string())
    print("\n== '-' direction — net TEST Sharpe (median-offset) "
          "[near-mirror of '+' minus 2x cost drag] ==")
    print(table(minus, "test_med").round(2).to_string())
    print("\n== '-' direction — net TRAIN Sharpe (median-offset) ==")
    print(table(minus, "train_med").round(2).to_string())

    # ------------------------------------------------------------ phase lens
    # 3 cells with largest |TEST| ('+' convention; '-' is the same cell mirrored).
    top3 = (plus.assign(abs_te=plus.test_med.abs())
            .sort_values("abs_te", ascending=False).head(N_PHASE_CELLS))
    print(f"\n== phase breakdown: {N_PHASE_CELLS} cells with largest |TEST| "
          f"('+' pnl, median offset, full sample) ==")
    for (F, H), r in top3.iterrows():
        p = plus_pnls[(F, H)]
        print(f"\n-- F{F}_H{H}: TRAIN {r.train_med:+.2f} TEST {r.test_med:+.2f} --")
        print(al.phase_stats(p, band).to_string(index=False))
        print(al.phase_stats(p, state).to_string(index=False))

    # ------------------------------------------------------------ benchmark rule
    print("\n== FROZEN benchmark-selection rule ==")
    print(f"criterion per cell ('+' convention): |TRAIN| >= {BENCH_THRESH} AND "
          f"|TEST| >= {BENCH_THRESH} AND sign(TRAIN) == sign(TEST)")
    qual = plus[(plus.train_med.abs() >= BENCH_THRESH)
                & (plus.test_med.abs() >= BENCH_THRESH)
                & (np.sign(plus.train_med) == np.sign(plus.test_med))]
    if len(qual):
        print("additional benchmark set:")
        for (F, H), r in qual.iterrows():
            print(f"  F{F}_H{H}: TRAIN {r.train_med:+.2f} TEST {r.test_med:+.2f}")
    else:
        print("additional benchmark set: EMPTY -> mom7-hold1 stays the sole "
              "neutralization benchmark.")
        print("Conclusion on record: momentum does not live at any horizon "
              "F in {1,3,7,14,30,90} x H in {1,5,10} on this panel 2021-2026.")

    print(f"\nlook count: {len(res)} map-looks (18 cells x 2 directions; "
          f"median-across-offsets = 1 look per cell x direction). "
          f"NO candidate status possible by pre-registration.")
    print("results.csv written.")


if __name__ == "__main__":
    main()
