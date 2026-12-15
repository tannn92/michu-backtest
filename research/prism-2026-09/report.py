"""Reads results.csv (+ scratch/trades, scratch/phase_summary.json) → prints every FINDINGS table
and writes verdict.json. Pure reporting; no new hypothesis numbers are computed here except the
DSR (which needs the per-trade series) and the bar evaluation (which is arithmetic on results)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

R = pd.read_csv(HERE / "results.csv")
PREREG_SHA = (HERE / "PREREG.sha256").read_text().split()[0]
BAR_LIFT, N_MIN = 0.25, 15
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 60)


def sel(**kw) -> pd.DataFrame:
    m = np.ones(len(R), dtype=bool)
    for k, v in kw.items():
        col = R[k]
        if v is None:
            m &= col.isna().to_numpy()
        elif isinstance(v, (list, tuple, set)):
            m &= col.isin(list(v)).to_numpy()
        else:
            m &= (col == v).to_numpy()
    return R[m]


def core(id_: str, exit_: str = "E1", pool: str = "ALL", fee: float = 5.0) -> pd.DataFrame:
    return sel(id=id_, exit=exit_, pool=pool, fee_bps=fee, entry_variant="next_open").set_index(
        "period")


def fmt(x, d=3):
    return "—" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{d}f}"


def section(title: str) -> None:
    print(f"\n## {title}\n")


# ------------------------------------------------------------------ §A bar table
prim = sorted(R[R.primary].id.unique(), key=lambda s: (s[:2], s[-2:], s[3]))
bar_rows, verdicts = [], {}
section("A. Frozen bar — primary cells, E1 (book exit), next-open, NET 5 bps + funding, vs N2")
hdr = ("| cell | n FULL | n TRAIN/TEST | tr/yr/sym | hold | hit | payoff | N2 payoff | expR | "
       "N2 expR | lift FULL | lift TRAIN [CI] | lift TEST [CI] | lift GROSS | N3 lift | bps | "
       "N2 bps | G2g best | B1 | B3 | B5 | verdict |")
print(hdr)
print("|" + "---|" * (hdr.count("|") - 1))
for cid in prim:
    c = core(cid)
    if "FULL" not in c.index:
        continue
    f = c.loc["FULL"]
    tr = c.loc["TRAIN"] if "TRAIN" in c.index else None
    te = c.loc["TEST"] if "TEST" in c.index else None
    n_tr = int(tr.n) if tr is not None else 0
    n_te = int(te.n) if te is not None else 0
    ctrl = sel(id=cid, entry_variant=["CTRL_donch", "CTRL_emapb"], period="FULL")
    g2g = np.nan
    if len(ctrl) and np.isfinite(f.get("N3_lift", np.nan)) and f["N3_lift"] > 0:
        g2g = float(np.nanmax(ctrl["N3_lift"].to_numpy(float))) / f["N3_lift"]
    b1 = (tr is not None and te is not None and n_tr >= N_MIN and n_te >= N_MIN
          and tr.N2_lift >= BAR_LIFT and te.N2_lift >= BAR_LIFT and tr.N2_lift_lo > 0
          and te.N2_lift_lo > 0)
    b3 = bool(np.isfinite(g2g) and g2g < 0.7)
    g0 = core(cid, fee=0.0)
    lift_gross = float(g0.loc["FULL"].get("N2_lift_gross", np.nan)) if "FULL" in g0.index \
        else np.nan
    b5 = bool(np.isfinite(lift_gross) and lift_gross > 0)
    n_blocked = n_te < N_MIN
    if n_blocked:
        v = "PARKED (n-blocked)"
    elif b1 and b3 and b5:
        v = "PROMISING"
    elif not b5:
        v = "KILL 1"
    elif (tr is not None and te is not None and np.sign(tr.N2_lift) != np.sign(te.N2_lift)
          and abs(tr.N2_lift) > 0.3 and abs(te.N2_lift) > 0.3):
        v = "KILL 1 (sign flip)"
    elif not b3 or (f.N2_lift <= 0 < f.get("N1_lift", 0)):
        v = "KILL 4"
    elif b5 and not b1:
        strip_lift = f.strip_expR - f.get("N2_strip", np.nan)
        tr_dead = (tr is not None and abs(tr.N2_lift) < BAR_LIFT and tr.N2_lift_lo <= 0
                   <= tr.N2_lift_hi)
        te_pass = te is not None and te.N2_lift >= BAR_LIFT and te.N2_lift_lo > 0
        if np.isfinite(strip_lift) and strip_lift <= 0 < f.N2_lift:
            v = "KILL 3 (tail: crash-strip lift <= 0)"
        elif tr_dead and te_pass and b3:
            v = "FORWARD-ONLY (TEST-only; TRAIN inconclusive, D7)"
        else:
            v = "KILL 1 (below bar / CI covers 0)"
    else:
        v = "KILL 1"
    verdicts[cid] = v
    row = {"cell": cid, "n_full": int(f.n), "n_train": n_tr, "n_test": n_te,
           "tr_yr_sym": round(f.trades_yr_per_sym, 2), "hold": round(f.hold_bars, 1),
           "hit": round(f.hit, 3), "payoff": round(f.payoff, 2), "N2_payoff": round(f.N2_payoff, 2),
           "expR": round(f.expR, 3), "N2_expR": round(f.N2_expR, 3), "lift_full": round(f.N2_lift, 3),
           "lift_train": None if tr is None else round(tr.N2_lift, 3),
           "lift_train_lo": None if tr is None else round(tr.N2_lift_lo, 3),
           "lift_test": None if te is None else round(te.N2_lift, 3),
           "lift_test_lo": None if te is None else round(te.N2_lift_lo, 3),
           "lift_gross": round(lift_gross, 3),
           "N3_lift": round(f.get("N3_lift", np.nan), 3), "bps": round(f.mean_bps, 0),
           "N2_bps": round(f.N2_bps, 0), "g2g": None if not np.isfinite(g2g) else round(g2g, 2),
           "B1": b1, "B3": b3, "B5": b5, "verdict": v}
    bar_rows.append(row)
    print(f"| {cid} | {int(f.n)} | {n_tr}/{n_te} | {f.trades_yr_per_sym:.2f} | {f.hold_bars:.0f} | "
          f"{f.hit:.2f} | {fmt(f.payoff, 2)} | {fmt(f.N2_payoff, 2)} | {f.expR:+.3f} | "
          f"{f.N2_expR:+.3f} | {f.N2_lift:+.3f} | "
          f"{'—' if tr is None else f'{tr.N2_lift:+.2f} [{tr.N2_lift_lo:+.2f},{tr.N2_lift_hi:+.2f}]'} | "
          f"{'—' if te is None else f'{te.N2_lift:+.2f} [{te.N2_lift_lo:+.2f},{te.N2_lift_hi:+.2f}]'} | "
          f"{fmt(lift_gross)} | {fmt(f.get('N3_lift', np.nan))} | "
          f"{f.mean_bps:+.0f} | {f.N2_bps:+.0f} | {fmt(g2g, 2)} | {'✓' if b1 else '✗'} | "
          f"{'✓' if b3 else '✗'} | {'✓' if b5 else '✗'} | {v} |")

# ------------------------------------------------------------------ §B exit decomposition
section("B. Setup vs null under every exit (FULL, NET) — how much of the R:R is the exit")
print("| cell | exit | n | book expR | book hit | book payoff | N1 expR | N2 expR | N3 expR | "
      "N2 hit | N2 payoff | hold book/N2 | exit: sl/tp/cap/inval |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for cid in prim:
    for ex in ("E1", "E2", "E3", "E4"):
        c = core(cid, ex)
        if "FULL" not in c.index:
            continue
        f = c.loc["FULL"]
        print(f"| {cid} | {ex} | {int(f.n)} | {f.expR:+.3f} | {f.hit:.2f} | {fmt(f.payoff, 2)} | "
              f"{fmt(f.get('N1_expR'))} | {fmt(f.get('N2_expR'))} | {fmt(f.get('N3_expR'))} | "
              f"{fmt(f.get('N2_hit'), 2)} | {fmt(f.get('N2_payoff'), 2)} | "
              f"{f.hold_bars:.0f}/{fmt(f.get('N2_hold'), 0)} | "
              f"{f.exit_sl:.2f}/{f.exit_tp:.2f}/{f.exit_cap:.2f}/{f.exit_inval:.2f} |")

# ------------------------------------------------------------------ §C ablation
section("C. Axis ablation (L1, E1, FULL/TRAIN/TEST, NET) — leave-one-out and add-one-in")
print("| cell | variant | n FULL | expR | N2 expR | lift FULL | lift TRAIN | lift TEST | "
      "N3 lift | hit | payoff | bps |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
abl_rows = []
for side in ("L", "S"):
    for tf in ("1d", "4h"):
        base_id = f"L1_{side}_{tf}_base"
        ids = [base_id] + [f"{base_id}_{ab}" for ab in ("noR", "noI", "noS", "noM", "noStoch",
                                                       "onlyR", "onlyI", "onlyS", "onlyStoch")] \
            + [f"L1_{side}_{tf}_nofilt"]
        for cid in ids:
            c = core(cid)
            if "FULL" not in c.index:
                print(f"| {cid} | — | 0 | | | | | | | | | |")
                continue
            f = c.loc["FULL"]
            tr = c.loc["TRAIN"].N2_lift if "TRAIN" in c.index else np.nan
            te = c.loc["TEST"].N2_lift if "TEST" in c.index else np.nan
            lab = cid.replace(base_id, "full").replace(f"L1_{side}_{tf}_", "")
            abl_rows.append({"cell": cid, "n": int(f.n), "expR": f.expR, "N2_expR": f.N2_expR,
                             "lift": f.N2_lift, "lift_train": tr, "lift_test": te,
                             "N3_lift": f.get("N3_lift", np.nan)})
            print(f"| L1_{side}_{tf} | {lab} | {int(f.n)} | {f.expR:+.3f} | {f.N2_expR:+.3f} | "
                  f"{f.N2_lift:+.3f} | {fmt(tr)} | {fmt(te)} | {fmt(f.get('N3_lift'))} | "
                  f"{f.hit:.2f} | {fmt(f.payoff, 2)} | {f.mean_bps:+.0f} |")

# ------------------------------------------------------------------ §D filters, params
section("D. Chapter-12 filters ON vs OFF (E1, FULL) and parameter alternatives (L1)")
print("| cell | n ON | lift ON | n OFF | lift OFF |")
print("|---|---|---|---|---|")
for cid in prim:
    on, off = core(cid), core(cid.replace("_base", "_nofilt"))
    a = on.loc["FULL"] if "FULL" in on.index else None
    b = off.loc["FULL"] if "FULL" in off.index else None
    print(f"| {cid} | {0 if a is None else int(a.n)} | {'—' if a is None else f'{a.N2_lift:+.3f}'} |"
          f" {0 if b is None else int(b.n)} | {'—' if b is None else f'{b.N2_lift:+.3f}'} |")
print("\n| cell | variant | n | expR | N2 lift | lift TRAIN | lift TEST |")
print("|---|---|---|---|---|---|---|")
for side in ("L", "S"):
    for tf in ("1d", "4h"):
        for v in ("base", "ribbon21", "vsa100", "deadstrict", "profile250", "cycle14d", "stoch21",
                  "faint", "harmony05", "stretch05"):
            c = core(f"L1_{side}_{tf}_{v}")
            if "FULL" not in c.index:
                print(f"| L1_{side}_{tf} | {v} | 0 | | | | |")
                continue
            f = c.loc["FULL"]
            tr = c.loc["TRAIN"].N2_lift if "TRAIN" in c.index else np.nan
            te = c.loc["TEST"].N2_lift if "TEST" in c.index else np.nan
            print(f"| L1_{side}_{tf} | {v} | {int(f.n)} | {f.expR:+.3f} | {f.N2_lift:+.3f} | "
                  f"{fmt(tr)} | {fmt(te)} |")

# ------------------------------------------------------------------ §E G2g + phase vs SMA200
section("E. G2g price-only controls (E1, count-matched on FULL, vs N3) and phase-vs-SMA200")
print("| cell | control | N | book n | ctrl n | ctrl expR | ctrl N3 lift | book N3 lift | ratio |")
print("|---|---|---|---|---|---|---|---|---|")
for cid in prim:
    f = core(cid).loc["FULL"] if "FULL" in core(cid).index else None
    for kind in ("CTRL_donch", "CTRL_emapb"):
        c = sel(id=cid, entry_variant=kind, period="FULL")
        if not len(c) or f is None:
            continue
        c = c.iloc[0]
        ratio = c.N3_lift / f.N3_lift if np.isfinite(f.N3_lift) and f.N3_lift > 0 else np.nan
        print(f"| {cid} | {kind[5:]} | {int(c.ctrl_n)} | {int(c.match_book_n)} | "
              f"{int(c.match_ctrl_n)} | {c.expR:+.3f} | {c.N3_lift:+.3f} | {f.N3_lift:+.3f} | "
              f"{fmt(ratio, 2)} |")
ps = json.loads((HERE / "scratch" / "phase_summary.json").read_text())
print("\nPhase occupancy (share of daily symbol-bars):",
      {k: round(v, 3) for k, v in ps["occupancy"].items()})
print("Overlap:", {k: round(v, 3) for k, v in ps["overlap"].items()})
print("\n| cell | N1 expR | N2 (phase) expR | N3 (SMA200) expR | N2−N3 |")
print("|---|---|---|---|---|")
for cid in prim:
    c = core(cid)
    if "FULL" not in c.index:
        continue
    f = c.loc["FULL"]
    print(f"| {cid} | {fmt(f.get('N1_expR'))} | {fmt(f.get('N2_expR'))} | "
          f"{fmt(f.get('N3_expR'))} | {fmt(f.get('N2_expR') - f.get('N3_expR'))} |")

# ------------------------------------------------------------------ §F battery
section("F. Battery — per-year and halving bands (E1, NET, lift vs N2), majors, crash-strip, "
        "fees, funding, bracket, clustering")
yrs = [f"Y{y}" for y in range(2020, 2027)]
bands = [p for p in R.period.unique() if "@" in str(p)]
print("| cell | " + " | ".join(yrs) + " |")
print("|---|" + "---|" * len(yrs))
for cid in prim:
    c = core(cid)
    print(f"| {cid} | " + " | ".join(
        f"{int(c.loc[y].n)}:{c.loc[y].N2_lift:+.2f}" if y in c.index else "—" for y in yrs) + " |")
print("\n| cell | " + " | ".join(bands) + " |")
print("|---|" + "---|" * len(bands))
for cid in prim:
    c = core(cid)
    print(f"| {cid} | " + " | ".join(
        f"{int(c.loc[b].n)}:{c.loc[b].N2_lift:+.2f}" if b in c.index else "—" for b in bands) + " |")
print("\n| cell | majors n | majors expR | majors N2 lift | sym_pos_share | cluster lift CI | "
      "clustered3 |")
print("|---|---|---|---|---|---|---|")
for cid in prim:
    c, m = core(cid), core(cid, pool="MAJORS")
    f = c.loc["FULL"] if "FULL" in c.index else None
    mm = m.loc["FULL"] if "FULL" in m.index else None
    print(f"| {cid} | {0 if mm is None else int(mm.n)} | {'—' if mm is None else f'{mm.expR:+.3f}'} | "
          f"{'—' if mm is None else fmt(mm.get('N2_lift'))} | "
          f"{'—' if f is None else fmt(f.get('sym_pos_share'), 2)} | "
          f"{'—' if f is None else f'[{f.N2_clift_lo:+.2f},{f.N2_clift_hi:+.2f}]'} | "
          f"{'—' if f is None else f'{f.clustered3:.2f}'} |")
print("\n| cell | strip expR | N2 strip | strip lift | expR 0bps | 1.5 | 5 | 10 | 16.4 | "
      "fund bps/trade | expR no-fund | next_close expR |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for cid in prim:
    c = core(cid)
    if "FULL" not in c.index:
        continue
    f = c.loc["FULL"]
    fees = {fe: sel(id=cid, exit="E1", pool="ALL", fee_bps=fe, entry_variant="next_open",
                    period="FULL") for fe in (0.0, 1.5, 5.0, 10.0, 16.4)}
    nc = sel(id=cid, entry_variant="next_close", period="FULL")
    print(f"| {cid} | {fmt(f.strip_expR)} | {fmt(f.get('N2_strip'))} | "
          f"{fmt(f.strip_expR - f.get('N2_strip', np.nan))} | "
          + " | ".join(fmt(fees[fe].iloc[0].expR) if len(fees[fe]) else "—"
                       for fe in (0.0, 1.5, 5.0, 10.0, 16.4))
          + f" | {f.fund_bps:+.0f} | {fmt(f.expR_nofund)} | "
          f"{fmt(nc.iloc[0].expR) if len(nc) else '—'} |")

# ------------------------------------------------------------------ §G DSR
section("G. DSR (TEST per-trade R, E1) — n_trials both ways (rule 7j)")
e1 = sel(exit="E1", pool="ALL", fee_bps=5.0, entry_variant="next_open", period="TEST")
e1 = e1[e1.n >= N_MIN]          # D7: degenerate 1-4-trade cells would inflate the trial variance
trials = [s for s in e1.sharpe_tr.to_numpy(float) if np.isfinite(s)]
n_all = int(len(sel(exit="E1", pool="ALL", fee_bps=5.0, entry_variant="next_open",
                    period="FULL")))
n_nested = int(len(R[R.primary].id.unique()) * 4 + (n_all - len(R[R.primary].id.unique())))
dsr_out = {}
print(f"trial Sharpes (per-trade, TEST) over {len(trials)} E1 cells; n_trials = 12 (independent) "
      f"and {n_nested} (nested: 12×4 exits + {n_all - 12} extra cells)")
print("| cell | n TEST | SR per trade | PSR vs 0 | DSR(12) | DSR(nested) |")
print("|---|---|---|---|---|---|")
for cid in prim:
    p = HERE / "scratch" / "trades" / f"{cid}.parquet"
    if not p.exists():
        continue
    t = pd.read_parquet(p)
    t = t[t.entry_ts >= int(pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000)]
    rs = ((t.gross - 2 * 5e-4 - t.fund) / t.r_pct).to_numpy(float)
    if len(rs) < 5 or rs.std() == 0:
        print(f"| {cid} | {len(rs)} | — | — | — | — |")
        continue
    d12 = deflated_sharpe_ratio(list(rs), trials, n_trials=12)
    dn = deflated_sharpe_ratio(list(rs), trials, n_trials=n_nested)
    dsr_out[cid] = {"n_test": int(len(rs)), "sr": d12.sr_hat, "psr": d12.psr_vs_zero,
                    "dsr12": d12.dsr, "dsr_nested": dn.dsr}
    print(f"| {cid} | {len(rs)} | {d12.sr_hat:+.3f} | {d12.psr_vs_zero:.3f} | {d12.dsr:.3f} | "
          f"{dn.dsr:.3f} |")

json.dump({"campaign": "prism-2026-09", "prereg_sha256": PREREG_SHA, "bar": bar_rows,
           "verdicts": verdicts, "ablation": abl_rows, "dsr": dsr_out,
           "n_trials": {"independent": 12, "nested": n_nested, "e1_cells": n_all},
           "phase": ps}, (HERE / "verdict.json").open("w"), indent=1, default=float)
print("\nwrote verdict.json")
