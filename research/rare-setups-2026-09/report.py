"""Reads `results.csv` + `scratch/trades/*.parquet` and prints every table FINDINGS quotes.

No new modelling except the two things the PREREG asked for that need per-trade data:
the S5f funding-gated sub-cell (PREREG §2 S5) and the clustering / #014-exposure diagnostics.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import harness as H  # noqa: E402
import setups as S  # noqa: E402
from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

pd.set_option("display.width", 200, "display.max_columns", 60)
FEE = H.FEE_PRIMARY


def prim(df: pd.DataFrame, exit_mode: str = "E1", pool: str = "ALL") -> pd.DataFrame:
    return df[(df.exit == exit_mode) & (df.pool == pool) & (df.fee_bps == FEE)
              & (df.entry_variant == H.ENTRY_PRIMARY) & (df.funding == 1)]


def sec(t: str) -> None:
    print(f"\n{'='*100}\n{t}\n{'='*100}", flush=True)


def main() -> None:
    df = pd.read_csv(HERE / "results.csv")
    df["entry_variant"] = df["entry_variant"].fillna(H.ENTRY_PRIMARY)
    cells = [(s, tf) for s, (_, tfs, _) in S.SETUP_SPEC.items() for tf in tfs]
    verdict: dict = {"campaign": "rare-setups-2026-09", "prereg_sha256":
                     (HERE / "PREREG.sha256").read_text().split()[0], "cells": {}}

    # ---------------------------------------------------------------- §A the bar
    sec("§A  THE FROZEN BAR — primary exit E1, next-open entry, NET (taker 5bps + funding), "
        "pooled universe, primary null N2")
    rows = []
    for name, tf in cells:
        d = prim(df)
        d = d[(d.setup == name) & (d.tf == tf)]
        g = {p: d[d.period == p] for p in ("TRAIN", "TEST", "FULL")}
        if any(len(g[p]) == 0 for p in g):
            continue
        tr, te, fu = (g[p].iloc[0] for p in ("TRAIN", "TEST", "FULL"))
        b1 = (tr.N2_lift >= 0.25 and te.N2_lift >= 0.25
              and tr.N2_lift_lo > 0 and te.N2_lift_lo > 0)
        b2 = te.payoff >= 2.0
        b3a, b3b = fu.trades_yr_per_sym <= 15, fu.trades_yr_per_sym >= 2
        mj = df[(df.setup == name) & (df.tf == tf) & (df.pool == "MAJORS") & (df.exit == "E1")
                & (df.fee_bps == FEE) & (df.entry_variant == H.ENTRY_PRIMARY)
                & (df.period == "FULL")]
        b4 = bool(len(mj) and mj.iloc[0].N2_lift > 0 and mj.iloc[0].n >= 15)
        rows.append({
            "setup": name, "tf": tf, "n_full": int(fu.n), "n_test": int(te.n),
            "tr/yr/sym": round(fu.trades_yr_per_sym, 2), "hold": round(fu.hold_bars, 0),
            "hit": round(fu.hit, 3), "payoff": round(fu.payoff, 2),
            "N2_hit": round(fu.N2_hit, 3), "N2_payoff": round(fu.N2_payoff, 2),
            "expR": round(fu.expR, 3), "N2_expR": round(fu.N2_expR, 3),
            "lift_FULL": round(fu.N2_lift, 3),
            "lift_TRAIN": round(tr.N2_lift, 3), "lift_TEST": round(te.N2_lift, 3),
            "ci_lo": round(fu.N2_lift_lo, 3), "ci_hi": round(fu.N2_lift_hi, 3),
            "cci_lo": round(fu.N2_clift_lo, 3), "N2_pct": round(fu.N2_pct, 3),
            "bps": round(fu.mean_bps, 0), "N2_bps": round(fu.N2_bps, 0),
            "R/yr/sym": round(fu.expR * fu.trades_yr_per_sym, 2),
            "rpct": round(fu.book_rpct, 3), "N2_rpct": round(fu.N2_rpct, 3),
            "mj_n": int(mj.iloc[0].n) if len(mj) else 0,
            "mj_lift": round(float(mj.iloc[0].N2_lift), 3) if len(mj) else np.nan,
            "B1": b1, "B2": b2, "B3a": b3a, "B3b": b3b, "B4": b4})
    bar = pd.DataFrame(rows)
    print(bar.to_string(index=False))
    verdict["bar"] = bar.to_dict("records")

    # ---------------------------------------------------------------- §B exit decomposition
    sec("§B  EXIT DECOMPOSITION — how much of the high R:R is the EXIT? "
        "(FULL, pooled, NET 5bps).  book vs N1 (any bar) vs N2 (regime-matched bar)")
    rows = []
    for name, tf in cells:
        for ex in H.EXITS:
            d = prim(df, ex)
            d = d[(d.setup == name) & (d.tf == tf) & (d.period == "FULL")]
            if not len(d):
                continue
            r = d.iloc[0]
            rows.append({"setup": name, "tf": tf, "exit": ex, "n": int(r.n),
                         "hold": round(r.hold_bars, 0), "N2_hold": round(r.N2_hold, 0),
                         "hit": round(r.hit, 3), "N1_hit": round(r.N1_hit, 3),
                         "N2_hit": round(r.N2_hit, 3),
                         "payoff": round(r.payoff, 2), "N1_payoff": round(r.N1_payoff, 2),
                         "N2_payoff": round(r.N2_payoff, 2),
                         "expR": round(r.expR, 3), "N1_expR": round(r.N1_expR, 3),
                         "N2_expR": round(r.N2_expR, 3),
                         "lift_N1": round(r.N1_lift, 3), "lift_N2": round(r.N2_lift, 3),
                         "%SL": round(r.exit_sl, 2), "%TP": round(r.exit_tp, 2),
                         "%time": round(r.exit_time, 2), "%eos": round(r.exit_eos, 2)})
    dec = pd.DataFrame(rows)
    print(dec.to_string(index=False))
    verdict["exit_decomposition"] = dec.to_dict("records")

    sec("§B2  THE FREE LUNCH — what a RANDOM entry earns under each exit (N2, pooled, FULL)")
    piv = dec.pivot_table(index="exit", values=["N2_expR", "N2_payoff", "N2_hit", "N2_hold"],
                          aggfunc="mean").round(3)
    print(piv.to_string())
    print("\n(read: a random entry with the same stop and the same exit already posts this "
          "payoff ratio — any 'R:R cao' claim must be read against this row, not against zero)")

    # ---------------------------------------------------------------- §C halves / sign
    sec("§C  TRAIN vs TEST (lift vs N2, and the book's own expectancy)")
    rows = []
    for name, tf in cells:
        d = prim(df)
        d = d[(d.setup == name) & (d.tf == tf)]
        rec = {"setup": name, "tf": tf}
        for p in ("TRAIN", "TEST"):
            q = d[d.period == p]
            if not len(q):
                continue
            r = q.iloc[0]
            rec |= {f"{p}_n": int(r.n), f"{p}_expR": round(r.expR, 3),
                    f"{p}_N2": round(r.N2_expR, 3), f"{p}_lift": round(r.N2_lift, 3),
                    f"{p}_lo": round(r.N2_lift_lo, 3), f"{p}_pct": round(r.N2_pct, 3),
                    f"{p}_payoff": round(r.payoff, 2)}
        rows.append(rec)
    print(pd.DataFrame(rows).to_string(index=False))

    # ---------------------------------------------------------------- §D redundancy
    sec("§D  G2g REDUNDANCY — count-matched Donchian breakout (same stop, same exit, same null)")
    d = df[(df.entry_variant == "DONCHIAN") & (df.period.isin(("TRAIN", "TEST", "FULL")))]
    keep = ["setup", "tf", "period", "donchian_n", "n", "hold_bars", "hit", "payoff", "expR",
            "N2_expR", "N2_lift"]
    dd = d[keep].copy().round(3)
    book = prim(df)[["setup", "tf", "period", "n", "expR", "N2_lift"]].rename(
        columns={"n": "book_n", "expR": "book_expR", "N2_lift": "book_lift"})
    dd = dd.merge(book, on=["setup", "tf", "period"], how="left")
    dd["match_err"] = ((dd["n"] - dd["book_n"]).abs() / dd["book_n"]).round(2)
    ok = (dd["book_lift"] > 0) & (dd["match_err"] <= 0.5)
    dd["redundancy"] = np.where(ok, (dd["N2_lift"] / dd["book_lift"]).round(3), np.nan)
    dd["scoreable"] = np.where(ok, "yes", np.where(dd["book_lift"] <= 0,
                                                   "no: gap<=0 (7k)", "no: count unmatched"))
    print(dd.to_string(index=False))
    verdict["redundancy"] = dd.to_dict("records")

    # ---------------------------------------------------------------- §E bracket + costs
    sec("§E  RULE 7i ENTRY BRACKET (E1, pooled, NET 5bps) — sig_close / next_open / next_close")
    br = df[df.entry_variant.isin(list(H.ENTRIES)) & (df.exit == "E1") & (df.pool == "ALL")
            & (df.fee_bps == FEE) & (df.funding == 1)
            & df.period.isin(("TRAIN", "TEST", "FULL"))][
        ["setup", "tf", "period", "entry_variant", "n", "expR", "payoff", "hit"]]
    print(br.pivot_table(index=["setup", "tf", "period"], columns="entry_variant",
                         values="expR").round(3).to_string())

    sec("§F  COST PERTURBATION (E1, FULL, pooled): expR by taker bps/side; funding share")
    c = df[(df.exit == "E1") & (df.pool == "ALL") & (df.period == "FULL")
           & (df.entry_variant == H.ENTRY_PRIMARY)]
    print(c.pivot_table(index=["setup", "tf"], columns="fee_bps", values="expR").round(3)
          .to_string())
    fnd = prim(df)
    fnd = fnd[fnd.period == "FULL"][["setup", "tf", "expR_gross", "expR_nofund", "expR",
                                     "fund_bps", "mean_bps"]].round(3)
    print("\nGROSS (no fee, no funding) -> no-funding -> NET, and funding paid per trade (bps):")
    print(fnd.to_string(index=False))

    # ---------------------------------------------------------------- §G sub-periods
    sec("§G  G2c SUB-PERIODS (E1, pooled, NET): lift vs N2 per year and per halving band")
    sub = df[(df.exit == "E1") & (df.pool == "ALL") & (df.fee_bps == FEE)
             & (df.entry_variant == H.ENTRY_PRIMARY)
             & (~df.period.isin(("TRAIN", "TEST", "FULL")))]
    for key, lab in ((lambda p: p.startswith("Y"), "per year"),
                     (lambda p: p.startswith("H"), "per halving band")):
        s2 = sub[sub.period.map(key)]
        if not len(s2):
            continue
        print(f"\n-- {lab}: N2_lift (n in brackets)")
        p1 = s2.pivot_table(index=["setup", "tf"], columns="period", values="N2_lift").round(2)
        p2 = s2.pivot_table(index=["setup", "tf"], columns="period", values="n")
        print(p1.to_string())
        print(p2.fillna(0).astype(int).to_string())

    # ---------------------------------------------------------------- §H per-trade diagnostics
    sec("§H  CLUSTERING (rule 7l cousin) + EXPOSURE OVERLAP WITH #014 (SMA200 long/flat)")
    rows = []
    for name, tf in cells:
        p = H.TRADEDIR / f"{name}_{tf}_E1.parquet"
        if not p.exists():
            continue
        t = pd.read_parquet(p)
        day = pd.to_datetime(t.entry_ts, unit="ms", utc=True).dt.floor("3D")
        per_day = day.value_counts()
        clustered = float((day.map(per_day) >= 3).mean())
        up, tot = 0, 0
        for sym, gsub in t.groupby("sym"):
            f = H.feats(sym, tf)
            above = (f.c > f.sma1d)
            for e, x in zip(gsub.entry_ts.to_numpy(), gsub.exit_ts.to_numpy(), strict=False):
                m = (f.ts >= e) & (f.ts <= x)
                up += int(above[m].sum())
                tot += int(m.sum())
        rows.append({"setup": name, "tf": tf, "n": len(t),
                     "share_clustered_3sym_3d": round(clustered, 3),
                     "share_bars_in_SMA200_UP": round(up / max(tot, 1), 3),
                     "median_trades_per_3d_cluster": int(per_day.median())})
    clus = pd.DataFrame(rows)
    print(clus.to_string(index=False))
    verdict["clustering"] = clus.to_dict("records")

    # ---------------------------------------------------------------- §I S5f funding gate
    sec("§I  S5f — the funding-gated capitulation variant (PREREG §2 S5, secondary cell)")
    p = H.TRADEDIR / "S5_1d_E1.parquet"
    if p.exists():
        t = pd.read_parquet(p)
        zs = []
        for sym, gsub in t.groupby("sym"):
            fp = H.FUND / f"{sym}.parquet"
            if not fp.exists():
                zs.append(pd.Series(np.nan, index=gsub.index))
                continue
            fr = pd.read_parquet(fp).sort_values("ts")
            r = fr.set_index(pd.to_datetime(fr.ts, unit="ms", utc=True))["rate"]
            dly = r.resample("1D").mean()
            z = (dly - dly.rolling(90, min_periods=30).mean()) / dly.rolling(
                90, min_periods=30).std()
            zz = z.reindex(pd.to_datetime(
                H.feats(sym, "1d").ts[gsub.sig_i.to_numpy()], unit="ms", utc=True),
                method="ffill")
            zs.append(pd.Series(zz.to_numpy(), index=gsub.index))
        t["fz"] = pd.concat(zs).sort_index()
        rs = (t.gross - 2 * FEE * 1e-4 - t.fund) / t.r_pct
        for lab, m in (("all S5", t.fz.notna() | t.fz.isna()),
                       ("funding z <= -1", t.fz <= -1), ("funding z <= -2", t.fz <= -2)):
            x = rs[m.fillna(False)] if m.dtype == bool else rs
            print(f"{lab:22s} n={len(x):4d} expR={x.mean():+.3f} hit={(x>0).mean():.3f} "
                  f"payoff={H.payoff_of(x.to_numpy()):.2f}")

    # ---------------------------------------------------------------- §K majors
    sec("§K  B4 CROSS-SYMBOL — the frozen 4-major gate universe only (E1, NET 5bps)")
    mj = df[(df.pool == "MAJORS") & (df.exit == "E1") & (df.fee_bps == FEE)
            & (df.entry_variant == H.ENTRY_PRIMARY)
            & df.period.isin(("TRAIN", "TEST", "FULL"))]
    print(mj[["setup", "tf", "period", "n", "expR", "N2_expR", "N2_lift", "payoff",
              "N2_payoff", "hit"]].round(3).to_string(index=False))

    # ---------------------------------------------------------------- §J DSR
    sec("§J  G3 DSR (rule 7j: reported both ways)")
    dsr_rows = []
    for name, tf in cells:
        p2 = H.TRADEDIR / f"{name}_{tf}_E1.parquet"
        if not p2.exists():
            continue
        t = pd.read_parquet(p2)
        t = t[pd.to_datetime(t.entry_ts, unit="ms", utc=True) >= "2024-01-01"]
        if len(t) < 10:
            continue
        rs = ((t.gross - 2 * FEE * 1e-4 - t.fund) / t.r_pct).tolist()
        tsh = []
        for nm2, tf2 in cells:
            p3 = H.TRADEDIR / f"{nm2}_{tf2}_E1.parquet"
            if not p3.exists():
                continue
            t3 = pd.read_parquet(p3)
            t3 = t3[pd.to_datetime(t3.entry_ts, unit="ms", utc=True) >= "2024-01-01"]
            if len(t3) < 5:
                continue
            v = ((t3.gross - 2 * FEE * 1e-4 - t3.fund) / t3.r_pct)
            tsh.append(float(v.mean() / v.std()) if v.std() > 0 else 0.0)
        for nt, lab in ((7, "n_trials=7 (independent families)"),
                        (30, "n_trials=30 (10 setup x tf x 3 exits)")):
            r = deflated_sharpe_ratio(rs, tsh, n_trials=nt)
            dsr_rows.append({"setup": name, "tf": tf, "budget": lab, "n": r.n,
                             "sr_trade": round(r.sr_hat, 4), "sr0": round(r.sr0, 4),
                             "psr_vs_0": round(r.psr_vs_zero, 4), "DSR": round(r.dsr, 4)})
    dsrdf = pd.DataFrame(dsr_rows)
    print(dsrdf.to_string(index=False))
    verdict["dsr"] = dsr_rows

    (HERE / "verdict.json").write_text(json.dumps(verdict, indent=1, default=str))
    print("\nwrote verdict.json", flush=True)


if __name__ == "__main__":
    main()
