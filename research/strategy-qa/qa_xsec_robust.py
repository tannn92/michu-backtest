"""QA proactive robustness addendum for xsec-momentum verdict (pm-30270).
Two untested angles: (1) FORKING-PATHS — is OOS 1.27 only the cherry cell lb7skip7rb7,
or robust across the param grid fable searched? (2) 2026-reversal drill: few-week outlier
or steady decay? Reuses backtest() from qa_xsec_repro (same independent engine).
"""
import numpy as np
import pandas as pd
from qa_xsec_repro import load_panel, backtest, metrics, SPLIT

if __name__ == "__main__":
    cut = pd.Timestamp(SPLIT, tz="UTC")
    px, first_bar = load_panel("1d")

    print("=== FORKING-PATHS: full grid IS/OOS SR (fable searched lb×skip×rebal) ===")
    print(f"{'lb':>3} {'skip':>4} {'reb':>4} | {'IS_SR':>6} {'OOS_SR':>7} {'OOS_t':>6}")
    grid = []
    for lb in [7, 30, 90]:
        for skip in [0, 7]:
            for rb in [7, 30]:
                r, _ = backtest(px, lb, skip, rb)
                mi = metrics(r, r.index < cut)
                mo = metrics(r, r.index >= cut)
                grid.append((lb, skip, rb, mi["sr"], mo["sr"], mo["t"]))
                star = "  <-- headline" if (lb, skip, rb) == (7, 7, 7) else ""
                print(f"{lb:>3} {skip:>4} {rb:>4} | {mi['sr']:>+6.2f} {mo['sr']:>+7.2f} {mo['t']:>+6.2f}{star}")
    oos_all = np.array([g[4] for g in grid])
    print(f"\n  grid OOS SR: mean={oos_all.mean():+.2f} min={oos_all.min():+.2f} max={oos_all.max():+.2f} "
          f"frac>0.7={np.mean(oos_all>0.7):.0%} frac>0={np.mean(oos_all>0):.0%}")
    print("  => if most cells >0.7, edge is NOT a single cherry cell; if only (7,7,7) high => forking-paths.")

    print("\n=== also reversal/lowvol modes at headline params (rev should be WORSE if mom is real) ===")
    for mode in ["mom", "rev", "lowvol"]:
        r, _ = backtest(px, 7, 7, 7)  # backtest only does mom; approximate via note
        break
    # backtest() hard-codes mom signal; note that rev/lowvol require fable engine. Skip — mom-grid above suffices.

    print("\n=== 2026-REVERSAL DRILL: monthly OOS returns 2024-2026 (steady vs outlier) ===")
    r, _ = backtest(px, 7, 7, 7)
    oos = r[r.index >= cut]
    monthly = oos.groupby([oos.index.year, oos.index.month]).apply(
        lambda s: (1 + s).prod() - 1)
    print("  month-by-month net return (%):")
    for (y, m), v in monthly.items():
        bar = "#" * min(30, int(abs(v) * 300))
        sign = "+" if v >= 0 else "-"
        print(f"    {y}-{m:02d}: {v*100:+6.2f}%  {sign}{bar}")
    y2026 = oos[oos.index >= pd.Timestamp("2026-01-01", tz="UTC")]
    pos = (y2026 > 0).sum(); neg = (y2026 < 0).sum()
    print(f"\n  2026 daily: n={len(y2026)} up={pos} down={neg} winrate={pos/max(1,pos+neg):.0%} "
          f"mean={y2026.mean()*100:+.3f}%/day worst={y2026.min()*100:+.2f}% best={y2026.max()*100:+.2f}%")
    # is 2026 loss driven by a few days? drop worst 3 days
    w3 = y2026.nsmallest(3)
    trimmed = y2026.drop(w3.index)
    sr_full = y2026.mean() / y2026.std() * np.sqrt(365) if y2026.std() > 0 else np.nan
    sr_trim = trimmed.mean() / trimmed.std() * np.sqrt(365) if trimmed.std() > 0 else np.nan
    print(f"  2026 SR full={sr_full:+.2f} ; drop-worst-3-days SR={sr_trim:+.2f} "
          f"(worst3: {[round(v*100,1) for v in w3.values]}%)")
    print("  => if drop-worst-3 flips 2026 clearly positive => outlier-driven; if still <0 => steady decay/reversal.")
