"""Reporting for `pnf-2026-09`: applies the frozen pass bar, writes results.csv + verdict.json.

Reads only what `harness.py` produced under `scratch/`. No new modelling decisions here — the
bar is the one frozen in PREREG.md §7.2.
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from harness import (  # noqa: E402
    BOX_GRID, DONCHIAN_N, FEE, LOOKS, REVS, SOURCES, SYMBOLS, TFS_SIGNAL, Trade,
    _donchian_trades, _in_half, metrics,
)

pd.set_option("display.width", 200)


def pooled(rows, tf, label=""):
    if not rows:
        return {"label": label, "n": 0}
    tr = [Trade(r[0], r[1], r[2], 1.0, 1.0, r[5], r[5], r[3], r[4], "") for r in rows]
    return metrics(tr, tf=tf, label=label)


def book_sharpe(rows) -> float:
    """Annualised Sharpe of the NET trade stream (mean/sd x sqrt(trades per year))."""
    if len(rows) < 5:
        return float("nan")
    net = np.array([r[3] - 2 * FEE - r[4] for r in rows])
    span = max((max(r[5] for r in rows) - min(r[5] for r in rows)) / 86_400_000, 1.0)
    tr_yr = len(rows) / (span / 365.0)
    return float(net.mean() / net.std() * np.sqrt(tr_yr)) if net.std() > 0 else float("nan")


def main() -> None:
    with open(HERE / "scratch" / "trades.pkl", "rb") as fh:
        trades = pickle.load(fh)
    bar = pd.read_csv(HERE / "scratch" / "bar_cells.csv")
    raw = pd.read_csv(HERE / "scratch" / "cells_raw.csv")
    # real exit-reason mix (the pooled reconstruction loses per-trade reasons by design)
    rx = raw[(raw.exit == "opposing") & (raw.half == "TEST") & (raw.rev == 3)
             & (raw.src == "close") & (raw.n > 0)]
    rx = rx.assign(w=rx.n).groupby(["tf", "look", "box"]).apply(
        lambda d: pd.Series({"exit_time_frac": float((d.exit_time * d.w).sum() / d.w.sum()),
                             "exit_opp_frac": float((d.exit_opp * d.w).sum() / d.w.sum())}),
        include_groups=False).reset_index()
    over = pd.read_csv(HERE / "scratch" / "overlay_raw.csv")
    meta = json.loads((HERE / "scratch" / "chart_meta.json").read_text())

    # ---------------------------------------------------------------- full sensitivity grid
    rows = []
    for tf in TFS_SIGNAL:
        for bm, bk in BOX_GRID:
            for rv in REVS:
                for sc in SOURCES:
                    for look in LOOKS:
                        for mode in ("opposing", "sltp", "objective"):
                            allr = [r for s in SYMBOLS
                                    for r in trades[(s, tf, bm, bk, rv, sc)][(look, mode)]]
                            for half in ("TRAIN", "TEST"):
                                rs = [r for r in allr if _in_half(r[5], half)]
                                m = pooled(rs, tf, f"{tf}|{look}|{mode}|{bm}{bk}|r{rv}|{sc}|{half}")
                                m.update(tf=tf, look=look, exit=mode, box=f"{bm}{bk}", rev=rv,
                                         src=sc, half=half, sharpe=book_sharpe(rs),
                                         primary=(bm == "atr" and rv == 3 and sc == "close"
                                                  and mode == "opposing"))
                                rows.append(m)
    grid = pd.DataFrame(rows)
    grid.to_csv(HERE / "scratch" / "grid_pooled.csv", index=False)

    # ---------------------------------------------------------------- the frozen bar
    out = []
    for _, r in bar[bar.half == "TEST"].iterrows():
        tr_row = bar[(bar.half == "TRAIN") & (bar.tf == r.tf) & (bar.look == r.look)
                     & (bar.box == r.box)]
        train_pf = float(tr_row.gross_pf.iloc[0]) if len(tr_row) else float("nan")
        train_n = int(tr_row.n.iloc[0]) if len(tr_row) else 0
        c1 = bool(r.gross_pf >= 1.10)
        c2 = bool(r.net_pf >= 1.05)
        lift = float(r.lift_pf) if r.lift_pf == r.lift_pf else float("nan")
        c3 = bool(lift >= 1.15) and bool(r.gross_bps > r.null_bps_p95)
        c4 = bool(r.xsym_n_ok >= 3 and r.xsym_same_sign >= 3)
        red = float(r.redundancy) if r.redundancy == r.redundancy else float("nan")
        c5 = bool(red == red and red < 0.70)
        train_incon = bool(0.97 <= train_pf <= 1.03) if train_pf == train_pf else True
        c6 = (not train_incon) and bool((train_pf - 1.0) * (r.gross_pf - 1.0) > 0)
        n_pass = sum([c1, c2, c3, c4, c5, c6])
        out.append({
            "tf": r.tf, "look": r.look, "box": r.box, "n_test": int(r.n),
            "n_train": train_n, "win": r.win, "train_gross_pf": train_pf,
            "gross_pf": r.gross_pf, "net_pf": r.net_pf, "gross_bps": r.gross_bps,
            "net_bps": r.net_bps, "net_ann": r.net_ann, "net_dd": r.net_dd,
            "n_ruin": r.n_ruin,
            "fund_bps": r.fund_bps, "hold": r.hold, "trades_yr": r.trades_yr,
            "long_frac": r.long_frac,
            "null_pf_med": r.null_pf_med, "null_bps_med": r.null_bps_med,
            "null_bps_p95": r.null_bps_p95, "lift_pf": lift,
            "strip_bps": r.strip_bps, "null_strip_bps_med": r.null_strip_bps_med,
            "don_n": r.don_n, "don_gross_bps": r.don_gross_bps, "don_gross_pf": r.don_gross_pf,
            "don_overlap": r.don_overlap, "redundancy": red,
            "xsym_n_ok": r.xsym_n_ok, "xsym_same_sign": r.xsym_same_sign,
            "bar1_grosspf": c1, "bar2_netpf": c2, "bar3_null": c3, "bar4_xsym": c4,
            "bar5_donchian": c5, "bar6_sign": c6, "bars_passed": n_pass,
            "train_inconclusive": train_incon,
            "verdict": "PASS-BAR" if n_pass == 6 else "FAIL",
        })
    res = pd.DataFrame(out).merge(rx, on=["tf", "look", "box"], how="left")
    res = res.sort_values(["tf", "look", "box"])
    res.to_csv(HERE / "results.csv", index=False)

    print("\n=== A. FROZEN BAR — L1..L4 pooled 4 majors, TEST 2024-01..2026-08 ===")
    cols = ["tf", "look", "box", "n_test", "win", "gross_pf", "net_pf", "gross_bps", "net_bps",
            "lift_pf", "redundancy", "don_overlap", "xsym_same_sign", "bars_passed", "verdict"]
    print(res[cols].to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== B. DONCHIAN REDUNDANCY (G2g) — primary box atr1.0, TEST ===")
    d = res[res.box == "atr1.0"]
    print(d[["tf", "look", "n_test", "gross_bps", "don_n", "don_gross_bps", "redundancy",
             "don_overlap", "gross_pf", "don_gross_pf"]].to_string(
        index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== C. NULL CONTROL (C1, 200 matched draws) — primary box, TEST ===")
    print(d[["tf", "look", "n_test", "gross_pf", "null_pf_med", "lift_pf", "gross_bps",
             "null_bps_med", "null_bps_p95", "strip_bps", "null_strip_bps_med"]].to_string(
        index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== D. EXIT-VARIANT / L6 (pooled, TEST, primary box+rev+src) ===")
    g = grid[(grid.half == "TEST") & (grid.box == "atr1.0") & (grid.rev == 3)
             & (grid.src == "close")]
    print(g[["tf", "look", "exit", "n", "win", "gross_pf", "net_pf", "gross_bps", "net_bps",
             "hold"]].to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== E. BOX / REV / SOURCE SENSITIVITY — L1 opposing, TEST, pooled ===")
    e = grid[(grid.half == "TEST") & (grid.look == "L1") & (grid.exit == "opposing")]
    print(e[["tf", "box", "rev", "src", "n", "gross_pf", "net_pf", "gross_bps", "net_bps",
             "sharpe"]].to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== F. BEST CELLS IN THE WHOLE 320-CELL GRID (TEST gross_bps) ===")
    top = grid[(grid.half == "TEST") & (grid.n >= 30)].nlargest(12, "gross_bps")
    print(top[["tf", "look", "exit", "box", "rev", "src", "n", "gross_pf", "net_pf",
               "gross_bps", "net_bps", "primary"]].to_string(
        index=False, float_format=lambda v: f"{v:.3f}"))

    # ---------------------------------------------------------------- overlay (Claim B)
    print("\n=== G. L5 OVERLAY vs SMA200 vs HOLD (funding booked, primary box atr1.0) ===")
    o = over[(over.box == "atr1.0") & (over.rev == 3) & (over.src == "close") & (over.funding)]
    for tf in ("1d", "4h"):
        for sym in ("BTC", "ETH"):
            sub = o[(o.tf == tf) & (o.symbol == sym)]
            if not len(sub):
                continue
            print(f"\n-- {sym} {tf}")
            print(sub[["half", "book", "ann", "sharpe", "dd", "switches", "in_mkt", "cost_paid",
                       "corr_sma", "corr_geom_sma"]].to_string(
                index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== H. L5 BOX SENSITIVITY (1d, TEST+TRAIN maxDD vs hold/sma200) ===")
    h = over[(over.tf == "1d") & (over.funding) & (over.book.isin(
        ["pnf", "pnf_geom", "sma200", "hold"]))]
    piv = h.pivot_table(index=["symbol", "box", "rev", "src", "half"], columns="book",
                        values="dd")
    print(piv.round(3).to_string())

    # ---------------------------------------------------------------- verdict.json
    passed = res[res.verdict == "PASS-BAR"]
    hc = {"l1_signals": sum(m["n_l1"] for m in meta),
          "hc_classic": sum(m["hc_classic"] for m in meta),
          "hc_prereg_literal": sum(m["hc_prereg"] for m in meta)}
    don_best = {}
    for tf in TFS_SIGNAL:
        best = None
        for n in DONCHIAN_N:
            pl = [(t.entry_i, t.exit_i, t.side, t.gross, t.fund, t.entry_ts, t.hold)
                  for s in SYMBOLS for t in _donchian_trades(s, tf, n, "TEST")]
            m = pooled(pl, tf)
            if best is None or m["gross_bps"] > best["gross_bps"]:
                best = {"N": n, "n": m["n"], "gross_bps": m["gross_bps"],
                        "gross_pf": m["gross_pf"], "net_bps": m["net_bps"]}
        don_best[tf] = best
    pnf_best = {tf: res[(res.tf == tf) & (res.n_test >= 30)]
                .sort_values("gross_bps", ascending=False)
                .iloc[0][["look", "box", "n_test", "gross_bps", "gross_pf", "redundancy"]]
                .to_dict() for tf in TFS_SIGNAL}

    verdict = {
        "campaign": "pnf-2026-09",
        "prereg_sha256": (HERE / "PREREG.sha256").read_text().split()[0],
        "window": "2020-01-01..2026-08-31", "train": "2020-01..2023-12",
        "test": "2024-01..2026-08",
        "n_trials_independent": {"claimA": 18, "claimB": 6},
        "n_cells_printed": {"claimA": int(len(grid[grid.half == "TEST"])),
                            "claimB": int(len(over[over.half == "TEST"]))},
        "claimA_cells_passing_bar": int(len(passed)),
        "claimA_best_cell": (res.sort_values("bars_passed", ascending=False)
                             .iloc[0][["tf", "look", "box", "bars_passed", "gross_pf", "net_pf",
                                       "redundancy", "lift_pf"]].to_dict()),
        "horizontal_count": hc,
        "L5_pnf_test_median_switches": float(
            over[(over.book == "pnf") & (over.half == "TEST")]["switches"].median()),
        "L5_pnf_test_median_in_mkt": float(
            over[(over.book == "pnf") & (over.half == "TEST")]["in_mkt"].median()),
        "L5_sma200_test_median_switches": float(
            over[(over.book == "sma200") & (over.half == "TEST")]["switches"].median()),
        "L5_dd_pnf_worse_or_equal_than_sma200_cells": int(
            (over[(over.book == "pnf")].reset_index(drop=True)["dd"].to_numpy()
             <= over[(over.book == "sma200")].reset_index(drop=True)["dd"].to_numpy()).sum()),
        "L5_total_cells": int(len(over[over.book == "pnf"])),
        "donchian_best_by_tf": don_best,
        "pnf_best_by_tf": pnf_best,
        "verdict_claimA": ("KILL type 4 — redundant with a plain N-bar Donchian breakout; "
                           "at the declared primary box the count-matched Donchian reproduces "
                           "104% (1h) of the P&F gross edge and a Donchian at its own best N "
                           "beats every P&F cell on 1h"),
        "verdict_claimB": ("KILL type 4 — the 45-degree P&F trend line degenerates into a "
                           "permanent long on a multi-year arithmetic-scale crypto chart "
                           "(1 switch, 99.9% in-market, maxDD = hold); SMA200 (#014) strictly "
                           "dominates on maxDD in every asset x half x box cell"),
        "verdict_L6": ("KILL type 1 — after the wrong-side guard (DISCLOSURES D11) the "
                       "horizontal-count objective is indistinguishable from a plain 2R target "
                       "(1h L1: 4.7 vs 4.6 gross bps) and BOTH truncated exits lose 65-95% of "
                       "the edge of simply holding to the opposing signal / time stop"),
        "stage": "Tier-1 / STAGE 1 — no validation claim, nothing deployable",
    }
    (HERE / "verdict.json").write_text(json.dumps(verdict, indent=2, default=str))
    print("\n=== VERDICT SUMMARY ===")
    print(json.dumps(verdict, indent=2, default=str))
    print(f"\nresults.csv rows: {len(res)}   grid rows: {len(grid)}   overlay rows: {len(over)}")


if __name__ == "__main__":
    main()
