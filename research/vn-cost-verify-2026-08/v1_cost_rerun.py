"""vn-cost-verify-2026-08 — Task B. Re-run the V1 leg at the VERIFIED cost.

PREREG.txt sha256 48889be13ea807b33f809331b77ca1b6b0465faaca660e4987ea815b15255fa2
Parent PREREG sha256 3f1b04d7af2202bf26604289051f5b843b03643e014ae3ae12e23e58c7739116

NOT a new look. Same signal, same data, same conventions as the parent campaign
`vn30f-suite-2026-08`; the ONLY thing that changes is the cost input, along the
cost-ladder axis the parent already declared (its §4 / G2-B1).

All statistical machinery is IMPORTED from the parent harness, not re-implemented,
so any difference vs the parent run can only come from the cost.

Usage: PYTHONPATH=. .venv/bin/python research/vn-cost-verify-2026-08/v1_cost_rerun.py
"""
from __future__ import annotations

import importlib.util
import os

import numpy as np
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 60)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PARENT = os.path.join(ROOT, "research/vn30f-suite-2026-08/harness.py")

# ---- import the parent harness machinery (dir name has a dash -> importlib) ----
_spec = importlib.util.spec_from_file_location("vn30f_parent_harness", PARENT)
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)          # module-level only defines funcs + consts

MULT = 100_000.0        # VND per index point (VN30F contract multiplier)
IM = 0.17               # VSDC initial margin ratio, in force since 2022-12-15
PIT_RATE = 0.001        # 0.1% per transfer
# PIT per round trip, as a FRACTION OF NOTIONAL (constant in every era):
#   per side = PIT_RATE * (IM/2);  RT = 2 * PIT_RATE * (IM/2) = PIT_RATE * IM
PIT_RT_FRAC = PIT_RATE * IM

# --- frozen cost cases, PREREG §2 (FIXED VND per ROUND TRIP) ---
CASES = {
    #                broker*2   HNX*2   VSDC-pos   margin-acct   = FIXED_VND_RT
    "BEST":        dict(fixed_vnd=0 + 5400 + 2550 + 0,        # 7,950
                        note="broker 0 (negotiated/package), 1 position-day, big acct"),
    "MEDIAN":      dict(fixed_vnd=4000 + 5400 + 2550 + 0,     # 11,950
                        note="broker 2,000/side, 1 position-day, big acct"),
    "WORST":       dict(fixed_vnd=10000 + 5400 + 5100 + 9300,  # 29,800
                        note="broker 5,000/side, 2x VSDC line, 100k/mo acct minimum"),
    "WORST+TICK":  dict(fixed_vnd=10000 + 5400 + 5100 + 9300 + 20000,  # 49,800
                        note="WORST + 1 tick (0.1pt) adverse auction fill per side"),
}
PARENT_FLAT_PT = 0.50   # the parent's assumed cost, for reconciliation only

ROWS: list[dict] = []


def cost_ret_verified(close: pd.Series, fixed_vnd: float) -> pd.Series:
    """PREREG §2 frozen cost function, as a RETURN, per round trip."""
    return fixed_vnd / (MULT * close) + PIT_RT_FRAC


def cost_ret_flat_pts(close: pd.Series, pts: float) -> pd.Series:
    """The parent's model: a flat number of index points per round trip."""
    return pts / close


def gates(d1: pd.Series, d1_x2: pd.Series) -> dict:
    """Parent PREREG §9 P1/P2/P3 recomputed. x2 here = the SAME cost case doubled."""
    s1 = H.summarise(d1)
    h1, h2 = H.halves(d1.dropna().index)
    a, b = H.summarise(d1.loc[h1]), H.summarise(d1.loc[h2])
    s2 = H.summarise(d1_x2)
    a2, b2 = H.summarise(d1_x2.loc[h1]), H.summarise(d1_x2.loc[h2])
    return dict(sharpe=s1["sharpe"], ann=s1["ann"], maxdd=s1["maxdd"],
                calday_bps=s1["calday_bps"], n=s1["n"],
                sh_h1=a["sharpe"], sh_h2=b["sharpe"],
                sh_x2=s2["sharpe"], sh_x2_h1=a2["sharpe"], sh_x2_h2=b2["sharpe"],
                P1=bool(s1["sharpe"] >= 1.00),
                P2=bool(a["sharpe"] > 0 and b["sharpe"] > 0),
                P3=bool(s2["sharpe"] >= 0.70 and a2["sharpe"] > 0 and b2["sharpe"] > 0))


def main() -> None:
    print("=" * 100)
    print("CAMPAIGN vn-cost-verify-2026-08 — TASK B (single execution)")
    print("PREREG sha256 48889be13ea807b33f809331b77ca1b6b0465faaca660e4987ea815b15255fa2")
    print("Parent PREREG sha256 3f1b04d7af2202bf26604289051f5b843b03643e014ae3ae12e23e58c7739116")
    print("V1 LEG ONLY (L1/L2/L3). V2/V3/V4 NOT re-run. Machinery imported from parent harness.")
    print("=" * 100)

    f = H.load_daily(H.FUT)
    v = H.load_daily(H.VNI)

    f = f.copy()
    f["r_on"] = f["open"].shift(-1) / f["close"] - 1.0
    f["r_cc"] = f["close"] / f["close"].shift(1) - 1.0
    f["up"] = f["close"] > f["close"].shift(1)
    f["down"] = f["close"] < f["close"].shift(1)
    exp_days = H.expiry_days(f.index)
    f["is_expiry"] = f.index.isin(exp_days)

    v = v.copy()
    v["sma200"] = v["close"].rolling(200, min_periods=200).mean()
    state = ((v["close"] > v["sma200"]).astype(float).shift(1)).reindex(f.index)

    # ---------------------------------------------------- cost table (headline)
    print("\n" + "=" * 100)
    print("### 1. VERIFIED COST — POINTS PER ROUND TRIP, at the reference levels ###")
    print("=" * 100)
    print(f"  PIT round-trip = 0.1% x (IM/2) x 2 sides = 0.1% x IM = {PIT_RT_FRAC*1e4:.2f} bps "
          f"of notional, CONSTANT in every era (IM={IM:.0%}).")
    rows = []
    for lvl_lbl, lvl in (("VN30F1M ~1785 (2026-08-13, searched)", 1785.0),
                         ("VN30F1M 2009.0 (2026-07-03, last bar in repo)", 2009.0),
                         ("sample mean close 1199.8", 1199.8),
                         ("2017 low ~750", 750.0)):
        for name, cfg in CASES.items():
            fx_pts = cfg["fixed_vnd"] / MULT
            pit_pts = PIT_RT_FRAC * lvl
            tot_pts = fx_pts + pit_pts
            rows.append(dict(level=lvl_lbl, case=name,
                             fixed_pts=round(fx_pts, 4), pit_pts=round(pit_pts, 4),
                             total_pts_RT=round(tot_pts, 4),
                             total_VND_RT=int(round(tot_pts * MULT)),
                             total_bps_RT=round(tot_pts / lvl * 1e4, 3)))
        rows.append(dict(level=lvl_lbl, case="[parent assumption 0.50pt]",
                         fixed_pts=np.nan, pit_pts=np.nan, total_pts_RT=0.50,
                         total_VND_RT=50000, total_bps_RT=round(0.50 / lvl * 1e4, 3)))
    ct = pd.DataFrame(rows)
    print(ct.to_string(index=False))
    ct.to_csv(os.path.join(HERE, "cost_table.csv"), index=False)

    # =================================================================== V1 leg
    for roll_tag, keep in (("EXCL-ROLL(primary)", ~f["is_expiry"]),
                           ("ALL-DAYS(sensitivity)", pd.Series(True, index=f.index))):
        print("\n" + "=" * 100)
        print(f"### 2. V1 LEG at VERIFIED COST — [{roll_tag}] ###")
        print("=" * 100)
        valid = f["r_on"].notna() & keep & f["close"].shift(1).notna()
        idx = f.index[valid]
        r_on = f.loc[idx, "r_on"]
        up, dn = f.loc[idx, "up"], f.loc[idx, "down"]
        close = f.loc[idx, "close"]
        h1, h2 = H.halves(idx)

        print(f"  n_days={len(idx)}  n_up(exposure)={int(up.sum())}  "
              f"n_down={int(dn.sum())}  window {idx.min().date()} -> {idx.max().date()}")
        print(f"  gross overnight: after-UP {r_on[up].mean()*1e4:+.3f}bps | "
              f"after-DOWN {r_on[dn].mean()*1e4:+.3f}bps | "
              f"uncond {r_on.mean()*1e4:+.3f}bps   (UNCHANGED by cost)")

        for case, cfg in CASES.items():
            c = cost_ret_verified(close, cfg["fixed_vnd"])
            c2 = cost_ret_verified(close, cfg["fixed_vnd"]) * 2.0
            d1 = (r_on - c).where(up, 0.0)
            d1x = (r_on - c2).where(up, 0.0)
            g = gates(d1, d1x)
            e = H.exposure_stats(d1, up)
            inc_h1 = (d1.loc[h1].mean() - (r_on - c).loc[h1].mean())
            # P5: incremental of conditional over UNCONDITIONAL overnight (L3)
            d3 = r_on - c
            p5_h1 = d1.loc[h1].mean() - d3.loc[h1].mean()
            p5_h2 = d1.loc[h2].mean() - d3.loc[h2].mean()
            p5 = bool(p5_h1 > 0 and p5_h2 > 0)
            print(f"\n  --- L1 overnight LONG after up-day | COST CASE {case} "
                  f"({cfg['fixed_vnd']:,} VND fixed + {PIT_RT_FRAC*1e4:.2f}bps PIT) ---")
            print(f"      {cfg['note']}")
            print(f"      avg RT cost charged = {c.mean()*1e4:.3f} bps "
                  f"(min {c.min()*1e4:.2f} max {c.max()*1e4:.2f}) "
                  f"| parent charged 4.477 bps avg at 0.50pt")
            print(f"      net/exposure-day = {e['exp_bps']:+.3f} bps  t = {e['t_exp']:+.3f}  "
                  f"win {e['win']*100:.1f}%   net/calendar-day = {g['calday_bps']:+.3f} bps")
            print(f"      SHARPE = {g['sharpe']:.3f}   ann = {g['ann']*100:+.2f}%   "
                  f"maxDD = {g['maxdd']*100:.2f}%   halves {g['sh_h1']:.3f} / {g['sh_h2']:.3f}")
            print(f"      x2 THIS case: Sharpe {g['sh_x2']:.3f} "
                  f"(halves {g['sh_x2_h1']:.3f} / {g['sh_x2_h2']:.3f})")
            print(f"      parent gates: P1(Sh>=1.0)={g['P1']}  P2(both halves>0)={g['P2']}  "
                  f"P3(x2 cost)={g['P3']}  P5(beats beta both halves)={p5} "
                  f"[incr {p5_h1*1e4:+.3f} / {p5_h2*1e4:+.3f} bps]")
            ROWS.append(dict(look="L1", roll=roll_tag, cost_case=case,
                             fixed_vnd_rt=cfg["fixed_vnd"],
                             avg_cost_bps_rt=round(c.mean() * 1e4, 3),
                             n_days=g["n"], n_exposure=e["n_exp"],
                             net_bps_exposure_day=round(e["exp_bps"], 3),
                             t_exposure=round(e["t_exp"], 3),
                             net_bps_calendar_day=round(g["calday_bps"], 3),
                             sharpe=round(g["sharpe"], 3),
                             ann_pct=round(g["ann"] * 100, 2),
                             maxdd_pct=round(g["maxdd"] * 100, 2),
                             sharpe_h1=round(g["sh_h1"], 3), sharpe_h2=round(g["sh_h2"], 3),
                             sharpe_x2=round(g["sh_x2"], 3),
                             P1=g["P1"], P2=g["P2"], P3=g["P3"], P5=p5))
            if case == "MEDIAN":
                print("      -- per-CALENDAR-YEAR (mandatory, |Sharpe|>=0.7) --")
                print(H.per_year(d1).to_string().replace("\n", "\n         "))
                print("      -- VNINDEX trend-state --")
                print(H.by_state(d1, state).to_string().replace("\n", "\n         "))
                if roll_tag.startswith("EXCL"):
                    print("      -- legacy split IS<2022 / OOS>=2022 (comparability only) --")
                    for lbl, m in (("IS ", idx < H.LEGACY_SPLIT), ("OOS", idx >= H.LEGACY_SPLIT)):
                        s = H.summarise(d1.loc[idx[m]])
                        ee = H.exposure_stats(d1.loc[idx[m]], up.loc[idx[m]])
                        print(f"         L1 {lbl}: Sharpe={s['sharpe']:.3f} "
                              f"net/exp-day={ee['exp_bps']:+.3f}bps t={ee['t_exp']:+.3f} "
                              f"n_exp={ee['n_exp']}")

        # L2 mirror + L3 baseline at MEDIAN (completeness of the V1 leg)
        cmed = cost_ret_verified(close, CASES["MEDIAN"]["fixed_vnd"])
        d2 = (-r_on - cmed).where(dn, 0.0)
        d3 = r_on - cmed
        for look, dd, msk, desc in (("L2", d2, dn, "overnight SHORT after down-day (mirror)"),
                                    ("L3", d3, None, "overnight LONG unconditional (beta baseline)")):
            s = H.summarise(dd)
            e = H.exposure_stats(dd, msk) if msk is not None else dict(
                n_exp=s["n"], exp_bps=s["calday_bps"], t_exp=np.nan, win=np.nan)
            print(f"\n  --- {look} {desc} | COST CASE MEDIAN ---")
            print(f"      SHARPE = {s['sharpe']:.3f}  ann {s['ann']*100:+.2f}%  "
                  f"maxDD {s['maxdd']*100:.2f}%  net/calendar-day {s['calday_bps']:+.3f} bps  "
                  f"net/exposure-day {e['exp_bps']:+.3f} bps")
            ROWS.append(dict(look=look, roll=roll_tag, cost_case="MEDIAN",
                             fixed_vnd_rt=CASES["MEDIAN"]["fixed_vnd"],
                             avg_cost_bps_rt=round(cmed.mean() * 1e4, 3),
                             n_days=s["n"], n_exposure=e["n_exp"],
                             net_bps_exposure_day=round(e["exp_bps"], 3),
                             t_exposure=round(e["t_exp"], 3) if e["t_exp"] == e["t_exp"] else np.nan,
                             net_bps_calendar_day=round(s["calday_bps"], 3),
                             sharpe=round(s["sharpe"], 3), ann_pct=round(s["ann"] * 100, 2),
                             maxdd_pct=round(s["maxdd"] * 100, 2),
                             sharpe_h1=np.nan, sharpe_h2=np.nan, sharpe_x2=np.nan,
                             P1=np.nan, P2=np.nan, P3=np.nan, P5=np.nan))

        # ---- reconciliation vs the parent run + the parent's flat-point ladder
        print(f"\n  --- RECONCILIATION: parent flat-point model, [{roll_tag}] ---")
        lad = []
        for pts in (0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.75, 1.00, 1.25, 1.50):
            cflat = cost_ret_flat_pts(close, pts)
            dflat = (r_on - cflat).where(up, 0.0)
            sf = H.summarise(dflat)
            ef = H.exposure_stats(dflat, up)
            lad.append(dict(flat_pts_RT=pts, avg_bps=round(cflat.mean() * 1e4, 3),
                            sharpe=round(sf["sharpe"], 3),
                            net_bps_exp_day=round(ef["exp_bps"], 3),
                            ann_pct=round(sf["ann"] * 100, 2)))
        ladf = pd.DataFrame(lad)
        print(ladf.to_string(index=False).replace("\n", "\n     "))
        if roll_tag.startswith("EXCL"):
            ladf.to_csv(os.path.join(HERE, "flat_point_ladder_exclroll.csv"), index=False)
            par = ladf.loc[ladf.flat_pts_RT == 0.50].iloc[0]
            print(f"\n     PARENT-RUN CHECK @0.50pt: Sharpe {par.sharpe} (parent reported 0.888), "
                  f"net/exp-day {par.net_bps_exp_day} (parent 3.922), "
                  f"avg cost {par.avg_bps} bps (parent 4.477)")

        # break-even cost, both parameterisations
        print(f"\n  --- BREAK-EVEN COST, [{roll_tag}] ---")
        lo, hi = 0.0, 20.0
        for _ in range(80):
            mid = (lo + hi) / 2
            dm = (r_on - cost_ret_flat_pts(close, mid)).where(up, 0.0)
            if dm.mean() > 0:
                lo = mid
            else:
                hi = mid
        print(f"     flat-point model: break-even = {lo:.3f} index points RT "
              f"({lo*MULT:,.0f} VND)")
        lo2, hi2 = 0.0, 2_000_000.0
        for _ in range(80):
            mid = (lo2 + hi2) / 2
            dm = (r_on - cost_ret_verified(close, mid)).where(up, 0.0)
            if dm.mean() > 0:
                lo2 = mid
            else:
                hi2 = mid
        print(f"     verified structure (fixed VND + {PIT_RT_FRAC*1e4:.2f}bps PIT): "
              f"break-even fixed leg = {lo2:,.0f} VND RT "
              f"(vs MEDIAN 11,950 / WORST 29,800)")
        pit_be_lo, pit_be_hi = 0.0, 0.05
        for _ in range(80):
            mid = (pit_be_lo + pit_be_hi) / 2
            cm = CASES["MEDIAN"]["fixed_vnd"] / (MULT * close) + mid
            dm = (r_on - cm).where(up, 0.0)
            if dm.mean() > 0:
                pit_be_lo = mid
            else:
                pit_be_hi = mid
        print(f"     at MEDIAN fixed leg, break-even PROPORTIONAL cost = "
              f"{pit_be_lo*1e4:.2f} bps RT (actual PIT = {PIT_RT_FRAC*1e4:.2f} bps)")

    # ------------------------------------------------------------- results.csv
    df = pd.DataFrame(ROWS)
    out = os.path.join(HERE, "v1_results.csv")
    df.to_csv(out, index=False)
    print("\n" + "=" * 100)
    print("### 3. RESULTS TABLE (v1_results.csv) ###")
    print("=" * 100)
    print(df.to_string(index=False))

    # ---------------------------------------------------------- VERDICT (PREREG §5)
    prim = df[(df.look == "L1") & (df.roll == "EXCL-ROLL(primary)")].set_index("cost_case")
    s_best = float(prim.loc["BEST", "sharpe"])
    s_med = float(prim.loc["MEDIAN", "sharpe"])
    s_worst = float(prim.loc["WORST", "sharpe"])
    s_wt = float(prim.loc["WORST+TICK", "sharpe"])
    print("\n" + "=" * 100)
    print("### 4. VERDICT — mechanical application of PREREG §5 ###")
    print("=" * 100)
    print(f"  L1, EXCL-ROLL(primary), full sample:")
    print(f"     BEST       Sharpe = {s_best:.3f}")
    print(f"     MEDIAN     Sharpe = {s_med:.3f}   (R1 bar: >= 0.70)")
    print(f"     WORST      Sharpe = {s_worst:.3f}   (R1 bar: > 0)")
    print(f"     WORST+TICK Sharpe = {s_wt:.3f}   (declared, not part of the rule)")
    r1 = (s_med >= 0.70) and (s_worst > 0)
    r2 = s_best < 0.30
    verdict = "FORWARD-NOTE" if r1 else ("KILL (type 2 confirmed)" if r2 else "STAYS PARKED")
    print(f"\n     R1 (>=0.70 @MEDIAN and >0 @WORST) = {r1}")
    print(f"     R2 (<0.30 even @BEST)             = {r2}")
    print(f"  ==> V1 VERDICT: {verdict}")
    print("\n  BLOCKER (PREREG §0, restated whatever the numbers): michu has NO VN execution")
    print("  infrastructure. This is a note for the human, NOT a build.")
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
