"""Interactions family (researcher #10) — declared double-sorts, factory-standard.

Implements EXACTLY the frozen list in PREREG.txt: 6 interactions + 4 unique bases
+ weekly (hold=5) variants for the best-2 conditioned alphas by TRAIN net Sharpe.
Harness = canonical Tier-1 alpha_lib (PIT top-50 ADV30 shift-1, tercile L/S gross 1.0,
6.5bps/side, TRAIN 2021-2023 / TEST 2024+, evaluate() scores both directions).

Double-sort mechanics (PREREG "DOUBLE-SORT MECHANICS (fixed)"):
  median split of the day's universe by the conditioner -> mask the signal to the
  selected half (others NaN) -> alpha_lib.ls_returns then pct-ranks WITHIN the
  non-NaN members only, so terciles are of the ~25-name half (~8/8 books).
  Literal-reading choices (documented in FINDINGS.md):
  - median split via pct-rank of conditioner among that day's members:
      low half  = rank <= 0.5, high half = rank > 0.5
  - coins with NaN conditioner fall out of both halves that day.
  - crashz3 z-score uses same-day vol20: z_t = ret_t / vol20_t, crashz3 = min_3(z).

Directions fixed a priori (PREREG): signals are ORIENTED so that direction "+"
in results.csv IS the pre-registered direction (rev5 fed as -rev5 = long losers;
crashz3 fed as -crashz3 = long most-crashed). The "-" rows exist only because
evaluate() always scores both (2 looks each) — they are NOT selectable.

Run: PYTHONPATH=. .venv/bin/python research/alpha-factory-2026-08/interactions/harness.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, "research/alpha-lab")

import numpy as np
import pandas as pd

import alpha_lib as al

OUT = "research/alpha-factory-2026-08/interactions"

print("== interactions family: loading panel ==")
panel = al.load_panel(fields=("close", "qvol"))
base = al.build_base(panel)
close, qvol = panel["close"], panel["qvol"]
ret = base.ret
print(f"panel: {ret.shape[1]} syms x {ret.shape[0]} days; "
      f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")

# ------------------------------------------------------------- signal defs (PREREG)
logret = np.log1p(ret)
mom30 = al.ts_sum(logret, 30)                               # 30d log return
vol20 = al.ts_std(ret, 20).replace(0, np.nan)               # std of daily simple rets
volz = ((al.ts_mean(qvol, 5) - al.ts_mean(qvol, 60))
        / al.ts_std(qvol, 60))                              # volume z
amihud20 = al.ts_mean(ret.abs() / qvol.replace(0, np.nan), 20)
beta60 = (ret.rolling(60, min_periods=60).cov(base.mkt)
          .div(base.mkt.rolling(60, min_periods=60).var(), axis=0))
updayfrac20 = al.ts_mean((ret > 0).astype(float).where(ret.notna()), 20)
rev5 = close.pct_change(5, fill_method=None)
crashz3 = al.ts_min(ret / vol20, 3)

# Oriented signals: "+" == prereg direction.
BASES = {
    "B1_mom30": mom30,             # momentum long-high
    "B2_rev5rev": -rev5,           # reversal: long losers / short winners
    "B3_updayfrac20": updayfrac20, # long-high
    "B4_crashbounce": -crashz3,    # bounce: long most-crashed
}

# name -> (oriented signal, conditioner, side of median split, base name)
INTERACTIONS = {
    "I1_mom30_in_lowvol20": (mom30, vol20, "low", "B1_mom30"),
    "I2_mom30_in_hivolz": (mom30, volz, "high", "B1_mom30"),
    "I3_rev5_in_hiamihud20": (-rev5, amihud20, "high", "B2_rev5rev"),
    "I4_mom30_in_lowbeta60": (mom30, beta60, "low", "B1_mom30"),
    "I5_upday_in_smallabsmom30": (updayfrac20, mom30.abs(), "low", "B3_updayfrac20"),
    "I6_crash_in_hivolz": (-crashz3, volz, "high", "B4_crashbounce"),
}


def half_mask(cond: pd.DataFrame, side: str) -> pd.DataFrame:
    rk = cond.where(base.member).rank(axis=1, pct=True)
    return (rk <= 0.5) if side == "low" else (rk > 0.5)


def conditioned(signal: pd.DataFrame, cond: pd.DataFrame, side: str) -> pd.DataFrame:
    return signal.where(half_mask(cond, side))


def leg_size(alpha: pd.DataFrame) -> float:
    """Mean long-leg name count in TEST (sanity: ~8 for halves, ~16 full)."""
    a = alpha.where(base.member)
    rk = a.rank(axis=1, pct=True)
    return float((rk >= 2 / 3).sum(axis=1).loc["2024":].mean())


rows: list[dict] = []
oriented: dict[str, pd.DataFrame] = {}   # name -> oriented alpha df (for re-derivation)

for name, sig in BASES.items():
    oriented[name] = sig
    rows += al.evaluate("interactions", name, sig, base)
    print(f"{name}: long-leg ~{leg_size(sig):.1f} names")

for name, (sig, cond, side, _b) in INTERACTIONS.items():
    a = conditioned(sig, cond, side)
    oriented[name] = a
    rows += al.evaluate("interactions", name, a, base)
    print(f"{name}: long-leg ~{leg_size(a):.1f} names")

# ---- weekly variants: best 2 CONDITIONED alphas by TRAIN net Sharpe ("+" = prereg dir)
df = pd.DataFrame(rows)
ip = df[(df["direction"] == "+") & df["alpha"].str.startswith("I")]
best2 = list(ip.sort_values("train_sharpe", ascending=False)["alpha"].head(2))
print(f"weekly-variant selection (by TRAIN net Sharpe, prereg dir): {best2}")
for name in best2:
    sig, cond, side, _b = INTERACTIONS[name]
    a = conditioned(sig, cond, side)
    oriented[name + "_w5"] = a
    rows += al.evaluate("interactions", name + "_w5", a, base, hold=5)

al.write_results(rows, f"{OUT}/results.csv")
df = pd.DataFrame(rows, columns=al.RESULTS_COLUMNS)
print("\n== results (all looks) ==")
print(df.to_string(index=False))

# ------------------------------------------------ interaction bar (PREREG-specific)
print("\n== INTERACTION BAR: conditioned minus own base, TEST net Sharpe, prereg dir ==")
plus = df[(df["direction"] == "+")].set_index(["alpha", "hold"])
for name, (_s, _c, _side, bname) in INTERACTIONS.items():
    d = plus.loc[(name, 1), "test_sharpe"] - plus.loc[(bname, 1), "test_sharpe"]
    tag = "BEATS-BASE" if d >= 0.3 else "redundant-decoration"
    print(f"{name}: TEST {plus.loc[(name,1),'test_sharpe']:+.3f} vs base "
          f"{bname} {plus.loc[(bname,1),'test_sharpe']:+.3f} -> delta {d:+.3f} [{tag}]")

# ------------------------------------------- deep-dive: any look with TEST SR >= 0.8
print("\n== deep-dive (TEST sharpe >= 0.8): per-year + crash-strip ==")
hot = df[df["test_sharpe"] >= 0.8]
if hot.empty:
    print("(none)")
for _, r in hot.iterrows():
    sign = 1 if r["direction"] == "+" else -1
    pnl, _to = al.ls_returns(oriented[r["alpha"]] * sign, base, hold=int(r["hold"]))
    te = pnl.loc[al.TEST[0]:al.TEST[1]].dropna()
    yr = {y: al.stats(pnl, f"{y}-01-01", f"{y}-12-31")["sharpe"]
          for y in (2021, 2022, 2023, 2024, 2025, 2026)}
    strip = te.drop(te.nlargest(20).index)
    strip_sh = strip.mean() / strip.std() * np.sqrt(365)
    print(f"{r['alpha']} dir {r['direction']} hold {r['hold']}: "
          f"per-year SR {{{', '.join(f'{y}: {s:+.2f}' for y, s in yr.items())}}}; "
          f"crash-strip TEST SR {strip_sh:+.2f} (full {r['test_sharpe']:+.2f}); "
          f"resid_sharpe {r['resid_sharpe']:+.2f}")

# ------------------------------------------------------------- DSR accounting (G3)
n_looks = len(df)
print(f"\n== look accounting: {n_looks} scored looks "
      f"({len(BASES)} bases + {len(INTERACTIONS)} interactions + 2 weekly, x2 directions) ==")
best_row = df.loc[df["test_sharpe"].idxmax()]
sign = 1 if best_row["direction"] == "+" else -1
best_pnl, _ = al.ls_returns(oriented[best_row["alpha"]] * sign, base,
                            hold=int(best_row["hold"]))
try:
    dsr = al.family_dsr(best_pnl, df)
    print(f"family_dsr(best look = {best_row['alpha']} dir {best_row['direction']} "
          f"hold {best_row['hold']}, TEST SR {best_row['test_sharpe']:+.3f}, "
          f"n_trials={n_looks}): {dsr}")
except Exception as e:  # DSR helper needs hlbot on path
    print(f"family_dsr unavailable: {e}")

print("\ndone.")
