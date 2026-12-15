"""Tradeability addendum — how cheap would execution have to be, and does pure execution
TIMING (signal fixed, fill hour varied) matter for the #014 franchise?

R9   Break-even cost per crossing for every session strategy: the fee at which the strategy's
     net CAGR equals zero. Compare against HL taker (~4.5bp), HL maker (~1.5bp), and the
     project's own maker-realism finding that measured maker fill-cost was 11-18bp
     ([[michu-maker-fill-realism]], [[michu-rsi2-maker-candidate]]).
R10  Pure execution-timing overlay: SMA200 signal computed on the STANDARD 00:00-UTC daily
     bar (unchanged), but the resulting switch is FILLED at hour h of the following day.
     Zero extra crossings — only the fill hour moves. h=0 is the baseline.

Run: PYTHONPATH=.:research/opus5-sweep-2026-08/session-structure \
     .venv/bin/python research/opus5-sweep-2026-08/session-structure/session_tradeability.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from session_structure import BLOCKS, FEE, POST, PRE, load_hourly, slice_period


def breakeven_fee(d: pd.DataFrame, pos: pd.Series) -> tuple[float, float, float, float]:
    """Returns (gross CAGR, switches/yr, break-even fee per crossing, net CAGR @FEE)."""
    pos = pos.astype(float)
    dpos = pos.diff().fillna(pos.iloc[0]).abs()
    yrs = len(d) / (24 * 365)
    gross = float((1 + pos * d["r"]).prod() ** (1 / yrs) - 1)
    net = float((1 + pos * d["r"] - dpos * FEE).prod() ** (1 / yrs) - 1)
    turn = float(dpos.sum()) / yrs                    # units of |Δpos| per year
    # solve fee such that net CAGR == 0
    lo, hi = 0.0, 0.02
    for _ in range(80):
        mid = (lo + hi) / 2
        c = float((1 + pos * d["r"] - dpos * mid).prod())
        if c > 1.0:
            lo = mid
        else:
            hi = mid
    return gross, turn, (lo + hi) / 2, net


def main() -> None:
    data = {s: load_hourly(s)[0] for s in ("BTC", "ETH")}

    print("=" * 104)
    print("R9. BREAK-EVEN COST PER CROSSING  (fee at which net CAGR = 0)")
    print("    reference: HL taker ~4.5bp | HL maker ~1.5bp | measured maker fill-cost on this")
    print("    project 11-18bp ([[michu-maker-fill-realism]]).  Break-even BELOW ~2bp = dead.")
    print("=" * 104)
    print(f"  {'sym':<4} {'period':<9} {'strategy':<18} {'inMkt':>6} {'gross CAGR':>11} "
          f"{'turn/yr':>8} {'BREAK-EVEN':>11} {'net@6.5bp':>10}")
    for sym in ("BTC", "ETH"):
        for lbl, per in (("PRE-ETF", PRE), ("POST-ETF", POST)):
            d = slice_period(data[sym], per)
            us = (d["block"] == "US") & (d["dow"] < 5)
            cands = {
                "LONG_US_ONLY": us,
                "LONG_NON_US": ~us,
                "LONG_LATE(21-23)": d["block"] == "LATE",
                "LONG_H21_ONLY": d["hour"] == 21,
                "LONG_H21+22": d["hour"].isin([21, 22]),
                "L(21,22)/S(23)": None,   # special, built below
                "HOLD": pd.Series(True, index=d.index),
            }
            for name, mask in cands.items():
                if name == "L(21,22)/S(23)":
                    pos = pd.Series(0.0, index=d.index)
                    pos[d["hour"].isin([21, 22])] = 1.0
                    pos[d["hour"] == 23] = -1.0
                else:
                    pos = mask.astype(float)
                g, turn, be, net = breakeven_fee(d, pos)
                flag = "  <-- dead" if be < 0.00045 else ("  (thin)" if be < 0.0015 else "")
                print(f"  {sym:<4} {lbl:<9} {name:<18} {pos.abs().mean():>5.0%} {g:>+10.1%} "
                      f"{turn:>8.0f} {be*1e4:>9.2f}bp {net:>+9.1%}{flag}")
            print()

    print("=" * 104)
    print("R10. PURE EXECUTION-TIMING OVERLAY — SMA200 signal on the STANDARD 00:00-UTC daily")
    print("     bar (unchanged); the switch is FILLED at hour h of the following day.")
    print("     Zero extra crossings. h=0 = baseline. Does the fill hour matter?")
    print("=" * 104)
    for sym in ("BTC", "ETH"):
        d = data[sym]
        for lbl, per in (("FULL", ("2020-01-01", "2026-12-31")), ("POST-ETF", POST)):
            dd = slice_period(d, per)
            c = dd["close"]
            daily = c[c.index.hour == 0]                      # standard UTC daily close
            sig = (daily > daily.rolling(200).mean()).shift(1).fillna(False)  # no look-ahead
            rows = []
            for h in range(24):
                # target position for each hourly bar: the signal for UTC-day D takes effect
                # at hour h of day D (i.e. h hours after the 00:00 boundary)
                tgt = sig.copy()
                tgt.index = tgt.index + pd.Timedelta(hours=h)
                pos = tgt.reindex(dd.index, method="ffill").fillna(False).astype(float)
                dpos = pos.diff().fillna(0.0).abs()
                ret = pos * dd["r"] - dpos * FEE
                eq = (1 + ret).cumprod()
                sd = ret.std(ddof=1)
                rows.append({"h": h, "ret": float(eq.iloc[-1] - 1),
                             "maxDD": float((eq / eq.cummax() - 1).min()),
                             "Sharpe": float(ret.mean() / sd * np.sqrt(24 * 365)),
                             "sw": int((dpos > 0).sum())})
            t = pd.DataFrame(rows)
            yrs = len(dd) / (24 * 365)
            se = np.sqrt((1 + t["Sharpe"].mean() ** 2 / 2) / yrs)
            print(f"\n  --- {sym} {lbl} ---")
            print("   " + "  ".join(f"h{r.h:02d}:{r.Sharpe:+.2f}" for r in t.itertuples()))
            print(f"    Sharpe mean={t['Sharpe'].mean():+.3f} sd={t['Sharpe'].std(ddof=1):.3f} "
                  f"spread={t['Sharpe'].max()-t['Sharpe'].min():.3f} SE(Sharpe)={se:.3f} "
                  f"spread/SE={(t['Sharpe'].max()-t['Sharpe'].min())/se:.2f}  "
                  f"best h={int(t.loc[t['Sharpe'].idxmax(),'h'])} worst h={int(t.loc[t['Sharpe'].idxmin(),'h'])} "
                  f"switches={t['sw'].iloc[0]}")

    # ------------------------------------------------------------------ R11
    print("\n" + "=" * 104)
    print("R11. IS THE PRE->POST SIGN FLIP ITSELF REAL?  Welch t-test on the difference of")
    print("     block means (pre-ETF vs post-ETF). If the 'regime change' is not itself")
    print("     significant, the post-ETF sign is not evidence of a structural break.")
    print("=" * 104)
    from session_structure import block_daily
    for sym in ("BTC", "ETH"):
        for b in BLOCKS:
            a = block_daily(slice_period(data[sym], PRE))[b].dropna().to_numpy()
            c = block_daily(slice_period(data[sym], POST))[b].dropna().to_numpy()
            se = np.sqrt(a.var(ddof=1) / len(a) + c.var(ddof=1) / len(c))
            t = (c.mean() - a.mean()) / se
            from math import erf, sqrt as _s
            p = 2 * (1 - 0.5 * (1 + erf(abs(t) / _s(2))))
            print(f"  {sym:<4} {b:<5} pre={a.mean()*1e4:+6.2f}bp  post={c.mean()*1e4:+6.2f}bp  "
                  f"diff={(c.mean()-a.mean())*1e4:+6.2f}bp  t={t:+.2f}  p={p:.4f}"
                  f"{'   (Bonferroni-8 needs p<0.00625)' if p < 0.05 else ''}")


if __name__ == "__main__":
    pd.set_option("display.width", 240)
    main()
