"""JUMP-RESPONSE family harness — implements PREREG.txt (frozen 2026-08-26) EXACTLY.

Researcher #9, alpha-factory 2026-08. Uses the canonical Tier-1 lab harness
(research/alpha-lab/alpha_lib.py): PIT top-50 ADV30 shift-1, tercile L/S gross 1.0,
6.5bps/side, TRAIN 2021-2023 / TEST 2024+, evaluate() runs both directions.

Jump definition (PREREG): |daily ret| > 2 * sigma60, sigma60 = rolling 60d std of
ret shifted 1d (jump on day t judged against vol known at t-1).

Alphas are constructed in their FROZEN orientation (pre-registered sign already
applied), so direction "+" in results.csv == the pre-registered claim and
direction "-" is the mechanical anti-look from evaluate().

Literal-reading choices (documented per task rules, details in FINDINGS.md):
- Eligibility: canonical lab base (60d return history) is used as-is; the PREREG's
  ">=100 real-trading days" line is superseded by the lab-standard build_base.
- Rolling windows are CALENDAR-day windows (panel is asfreq('D'); non-real-trading
  days carry NaN ret => never jumps).
- A5: days_since_jump is NaN until sigma60 is determinable (first 61 obs) and
  equals min(90, days since last jump); "no jump yet observed" => 90 (the cap).
- A2/A3: event day s in [t-90, t-4]; fwd3(s)=mean(ret_{s+1..s+3}) is realigned to
  s+3 (only POSITIVE shifts used => no look-ahead by construction); >=2 events
  required else NaN.
"""
from __future__ import annotations

import sys

sys.path.insert(0, "research/alpha-lab")
import numpy as np
import pandas as pd

import alpha_lib as al

FAMILY = "jump-response"
OUTDIR = "research/alpha-factory-2026-08/jump-response"


# ------------------------------------------------------------------ alphas

def build_jump_frames(ret: pd.DataFrame):
    sigma60 = al.ts_std(ret, 60).shift(1)          # vol known at t-1
    jump = (ret.abs() > 2.0 * sigma60)             # NaN comparisons -> False
    up = jump & (ret > 0)
    down = jump & (ret < 0)
    return sigma60, jump.astype(float), up.astype(float), down.astype(float)


def a5_days_since_jump(jump: pd.DataFrame, sigma60: pd.DataFrame, cap: int = 90):
    arr = jump.values > 0
    n, m = arr.shape
    idxv = np.arange(n)
    out = np.empty((n, m))
    for j in range(m):
        last = np.where(arr[:, j], idxv, -1)
        last = np.maximum.accumulate(last)
        d = idxv - last
        d[last < 0] = 10 ** 9                       # no jump observed yet -> cap
        out[:, j] = np.minimum(d, cap)
    df = pd.DataFrame(out, index=jump.index, columns=jump.columns)
    return df.where(sigma60.notna())               # undeterminable early history


def build_alphas(base: al.Base) -> dict[str, pd.DataFrame]:
    ret = base.ret
    sigma60, jump, up, down = build_jump_frames(ret)

    # A1 jump_freq_30, frozen sign -1 (long quiet)
    a1 = -al.ts_sum(jump, 30)

    # A2/A3 post-event drift: fwd3(s)=mean(ret_{s+1..s+3}) realigned to u=s+3,
    # then mean over events s in [t-90, t-4]  <=>  u in [t-87, t-1].
    r3 = al.ts_mean(ret, 3)                        # at u: mean ret_{u-2..u}
    ev_up = r3.where(up.shift(3) > 0)              # at u=s+3 iff up-jump at s
    ev_dn = r3.where(down.shift(3) > 0)
    a2 = ev_up.shift(1).rolling(87, min_periods=2).mean()    # sign +1
    a3 = ev_dn.shift(1).rolling(87, min_periods=2).mean()    # sign +1

    # A4 jump_asym_60, sign +1
    a4 = al.ts_sum(up, 60) - al.ts_sum(down, 60)

    # A5 days_since_jump capped 90, sign +1 (long quiet)
    a5 = a5_days_since_jump(jump, sigma60)

    # A6 jump_cluster_90: fraction of jumps within 3d of a prior jump, sign -1
    prior = jump.shift(1).rolling(3, min_periods=1).sum() > 0
    clustered = ((jump > 0) & prior).astype(float)
    n_j = al.ts_sum(jump, 90)
    n_c = al.ts_sum(clustered, 90)
    a6 = -(n_c / n_j).where(n_j >= 2)

    return {
        "A1_jump_freq_30": a1,
        "A2_post_jump_drift": a2,
        "A3_post_crash_bounce": a3,
        "A4_jump_asym_60": a4,
        "A5_days_since_jump": a5,
        "A6_jump_cluster_90": a6,
    }


# ------------------------------------------------------------------ diagnostics

def per_year(pnl: pd.Series) -> str:
    p = pnl.dropna()
    parts = []
    for y, g in p.groupby(p.index.year):
        sh = g.mean() / g.std() * np.sqrt(365) if g.std() > 0 else np.nan
        parts.append(f"{y}: ann={g.sum():+.3f} sharpe={sh:+.2f} n={len(g)}")
    return " | ".join(parts)


def crash_strip(pnl: pd.Series, k: int = 20) -> float:
    """TEST Sharpe after dropping the top-k pnl days (kill-type-3 probe)."""
    p = pnl.loc[al.TEST[0]:al.TEST[1]].dropna()
    if len(p) <= k + 50:
        return np.nan
    stripped = p.drop(p.nlargest(k).index)
    return stripped.mean() / stripped.std() * np.sqrt(365)


def reversal_spearman(alpha: pd.DataFrame, close: pd.DataFrame,
                      base: al.Base) -> float:
    """Mean daily XS Spearman rank-corr with 5d-reversal ranks (rank of -ret5), TEST."""
    rev = -close.pct_change(5, fill_method=None)
    ra = alpha.where(base.member).rank(axis=1)
    rb = rev.where(base.member).rank(axis=1)
    ra, rb = ra.loc[al.TEST[0]:al.TEST[1]], rb.loc[al.TEST[0]:al.TEST[1]]
    corr = ra.corrwith(rb, axis=1)
    return float(corr.mean())


def main():
    panel = al.load_panel(fields=("close", "qvol"))
    base = al.build_base(panel)
    close = panel["close"]
    print(f"panel: {base.ret.shape[1]} syms x {base.ret.shape[0]} days; "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}; "
          f"last day {base.ret.index[-1].date()}")

    # controls (not selectable): market + mom7 benchmark
    mkt_tr = al.stats(base.mkt, *al.TRAIN)
    mkt_te = al.stats(base.mkt, *al.TEST)
    mom_tr = al.stats(base.mom_pnl, *al.TRAIN)
    mom_te = al.stats(base.mom_pnl, *al.TEST)
    print(f"control mkt  : TRAIN sharpe {mkt_tr['sharpe']:+.2f} TEST {mkt_te['sharpe']:+.2f}")
    print(f"control mom7 : TRAIN sharpe {mom_tr['sharpe']:+.2f} TEST {mom_te['sharpe']:+.2f}")

    alphas = build_alphas(base)
    # jump sanity
    _, jump, up, down = build_jump_frames(base.ret)
    jd = jump.where(base.member)
    print(f"jump sanity: mean jump-days/coin/yr (members) "
          f"~{jd.mean(axis=1).mean() * 365:.1f}; up share "
          f"{up.values.sum() / max(jump.values.sum(), 1):.2f}")

    rows: list[dict] = []
    for name, a in alphas.items():
        rr = al.evaluate(FAMILY, name, a, base, hold=1)
        rows.extend(rr)
        for r in rr:
            print(r)

    # weekly (hold=5) variants for best 2 by TEST net Sharpe at the FROZEN sign
    frozen = [r for r in rows if r["direction"] == "+"]
    best2 = sorted(frozen, key=lambda r: -(r["test_sharpe"]
                                           if np.isfinite(r["test_sharpe"]) else -9))[:2]
    print(f"best-2 (frozen sign, TEST net Sharpe): {[r['alpha'] for r in best2]}")
    for r in best2:
        rr = al.evaluate(FAMILY, r["alpha"] + "_w5", alphas[r["alpha"]], base, hold=5)
        rows.extend(rr)
        for x in rr:
            print(x)

    al.write_results(rows, f"{OUTDIR}/results.csv")
    print(f"wrote {len(rows)} rows -> {OUTDIR}/results.csv "
          f"(multiplicity: {len(rows)} looks, both directions counted)")

    # near-passer diagnostics: any look with TEST sharpe >= 0.8 (either direction)
    near = [r for r in rows if np.isfinite(r["test_sharpe"]) and r["test_sharpe"] >= 0.8]
    if not near:
        print("no look with TEST sharpe >= 0.8 -> no near-passer diagnostics needed")
    for r in near:
        name = r["alpha"].replace("_w5", "")
        hold = 5 if r["alpha"].endswith("_w5") else 1
        sign = 1 if r["direction"] == "+" else -1
        pnl, _ = al.ls_returns(alphas[name] * sign, base, hold=hold)
        print(f"--- near-passer {r['alpha']} dir {r['direction']} hold {hold}")
        print("  per-year:", per_year(pnl))
        print(f"  crash-strip (drop top-20 TEST pnl days): "
              f"TEST sharpe {crash_strip(pnl):+.3f} (was {r['test_sharpe']:+.3f})")
        print(f"  resid_sharpe (mom7-neutralized TEST): {r['resid_sharpe']:+.3f}")
        # cheap G2(b): cost x1.5 and +1d entry delay
        pnl15, _ = al.ls_returns(alphas[name] * sign, base, hold=hold, cost=al.COST * 1.5)
        pnl_d1, _ = al.ls_returns(alphas[name].shift(1) * sign, base, hold=hold)
        print(f"  cost x1.5 TEST sharpe {al.stats(pnl15, *al.TEST)['sharpe']:+.3f}; "
              f"delay+1d TEST sharpe {al.stats(pnl_d1, *al.TEST)['sharpe']:+.3f}")
        sp = reversal_spearman(alphas[name] * sign, close, base)
        print(f"  mean daily XS Spearman vs 5d-reversal ranks (TEST): {sp:+.3f} "
              f"({'KILL reversal-in-disguise' if abs(sp) > 0.8 else 'ok'})")


if __name__ == "__main__":
    main()
