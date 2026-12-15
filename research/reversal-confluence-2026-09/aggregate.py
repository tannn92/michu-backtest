"""Stage 2 — pool the per-symbol worker output into results.csv + verdict.json.

Pooling rule: PF is NOT poolable from per-symbol PFs, so every cell carries its gross-profit
and gross-loss sums and they are summed across symbols. The matched random-entry null is
pooled the same way, per draw, so the null distribution stays a real distribution.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).parent
CELLS = HERE / "scratch" / "cells"
KEY = ["tf", "score", "side", "thr", "exit", "period", "entry_mode"]
NKEY = ["tf", "score", "side", "thr", "exit", "period"]
BAR = {"gross_pf": 1.10, "net_pf": 1.05, "lift": 1.15, "spearman": 0.6, "g2g": 0.70,
       "min_n_symbol": 30, "min_symbols": 3}
BUCKET_ORDER = ["0-2", "3-5", "6-7", "8-9", "10-13", "14-90"]


def _pf(gp, bd):
    return float(gp / bd) if bd > 0 else (float("inf") if gp > 0 else float("nan"))


def load():
    cells, mono, g2g, nulls, diag = [], [], [], [], []
    for p in sorted(CELLS.glob("*.json")):
        d = json.loads(p.read_text())
        cells += d["cells"]
        mono += d["mono"]
        g2g += d["g2g"]
        nulls += d["null"]
        row = {"symbol": d["symbol"], "tf": d["tf"], "n_bars": d["n_bars"],
               "pc90": d["diag"].get("pc90"), "mean_phi": d["diag"].get("mean_phi"),
               "score_sd_within_day": d["diag"].get("score_sd_within_day")}
        for sd in ("bull", "bear"):
            rj = d["reject"].get(sd, {})
            row[f"rej_{sd}"] = sum(rj.values()) / max(1, d["reject"].get(sd + "_n", 1))
            row[f"rej_{sd}_lowrr"] = rj.get("low_rr", 0)
        diag.append(row)
    return (pd.DataFrame(cells), pd.DataFrame(mono), pd.DataFrame(g2g), nulls,
            pd.DataFrame(diag))


def pool_cells(c: pd.DataFrame) -> pd.DataFrame:
    g = c.groupby(KEY, dropna=False)
    out = g.agg(n=("n", "sum"), wins=("wins", "sum"), gp=("gp", "sum"), bd=("bd", "sum"),
                gp_net=("gp_net", "sum"), bd_net=("bd_net", "sum"),
                hold_bars=("hold_bars", "mean"), n_sym=("symbol", "nunique"),
                trades_yr=("trades_yr", "sum"), ann_pct=("ann_pct", "mean"),
                bps_gross=("bps_gross", "mean")).reset_index()
    out["win_pct"] = out.wins / out.n * 100
    out["pf_gross"] = [_pf(a, b) for a, b in zip(out.gp, out.bd, strict=True)]
    out["pf_net"] = [_pf(a, b) for a, b in zip(out.gp_net, out.bd_net, strict=True)]
    # cross-symbol gate: >=3 of 4 symbols agree in sign(PF-1) with n>=30 each
    agree, nsym_ok = [], []
    for _, r in out.iterrows():
        sub = c
        for k in KEY:
            sub = sub[sub[k] == r[k]]
        ok = sub[sub.n >= BAR["min_n_symbol"]]
        sgn = np.sign(r.pf_gross - 1.0)
        agree.append(int((np.sign(ok.pf_gross - 1.0) == sgn).sum()))
        nsym_ok.append(int(len(ok)))
    out["sym_agree"] = agree
    out["sym_n_ok"] = nsym_ok
    return out


def pool_null(nulls: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(nulls)
    rows = []
    for key, sub in df.groupby(NKEY, dropna=False):
        gp = np.sum([np.asarray(x) for x in sub.gp], axis=0)
        bd = np.sum([np.asarray(x) for x in sub.bd], axis=0)
        wins = np.sum([np.asarray(x) for x in sub.wins], axis=0)
        n = int(sub.n.sum())
        pf = np.divide(gp, bd, out=np.full_like(gp, np.nan, dtype=float), where=bd > 0)
        rows.append({**dict(zip(NKEY, key, strict=True)), "null_n": n,
                     "null_win_pct": float(wins.mean() / n * 100),
                     "null_pf_mean": float(np.nanmean(pf)),
                     "null_pf_p95": float(np.nanpercentile(pf, 95)),
                     "null_hold": float(sub.hold.mean()),
                     "_pf": pf.tolist()})
    return pd.DataFrame(rows)


def spearman(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 3:
        return float("nan")
    rx = pd.Series(x[m]).rank().to_numpy()
    ry = pd.Series(y[m]).rank().to_numpy()
    return float(np.corrcoef(rx, ry)[0, 1])


def main() -> int:
    cells, mono, g2g, nulls, diag = load()
    pooled = pool_cells(cells)
    nullp = pool_null(nulls)
    m = pooled.merge(nullp.drop(columns=["_pf"]), on=NKEY, how="left")
    m["lift"] = m.win_pct / m.null_win_pct
    pctile = []
    pf_by_key = {tuple(r[k] for k in NKEY): np.asarray(r["_pf"]) for _, r in nullp.iterrows()}
    for _, r in m.iterrows():
        arr = pf_by_key.get(tuple(r[k] for k in NKEY))
        pctile.append(float(np.nanmean(arr < r.pf_gross) * 100) if arr is not None
                      else float("nan"))
    m["null_pf_pctile"] = pctile

    # ---- monotonicity -----------------------------------------------------------
    mono["w"] = mono.n
    mp = (mono.assign(prod=mono.fwd_bps * mono.n)
          .groupby(["tf", "side", "period", "bucket"], dropna=False)
          .agg(n=("n", "sum"), prod=("prod", "sum")).reset_index())
    mp["fwd_bps"] = mp["prod"] / mp["n"]
    mp["order"] = mp.bucket.map({b: i for i, b in enumerate(BUCKET_ORDER)})
    mp = mp.sort_values(["tf", "side", "period", "order"])
    sp = (mp.groupby(["tf", "side", "period"])
          .apply(lambda d: spearman(d["order"], d["fwd_bps"]), include_groups=False)
          .rename("spearman").reset_index())

    # ---- G2g --------------------------------------------------------------------
    gp = (g2g.groupby(["tf", "side", "period", "thr"], dropna=False)
          .agg(gap_bps=("gap_bps", "mean"), gap_P1=("gap_P1_bps", "mean"),
               gap_P2=("gap_P2_bps", "mean"), frac=("frac", "mean"),
               n_sym=("symbol", "nunique")).reset_index())
    gp["ratio_P1"] = np.where(gp.gap_bps > 0, gp.gap_P1 / gp.gap_bps, np.nan)
    gp["ratio_P2"] = np.where(gp.gap_bps > 0, gp.gap_P2 / gp.gap_bps, np.nan)

    # ---- pass bar ---------------------------------------------------------------
    spm = {(r.tf, r.side, r.period): r.spearman for _, r in sp.iterrows()}
    g2m = {(r.tf, r.side, r.period, r.thr): r.ratio_P1 for _, r in gp.iterrows()}
    rows = []
    for _, r in m[(m.period == "TEST") & (m.entry_mode == "taker")].iterrows():
        want = 1.0 if r.side == "bull" else 1.0
        _ = want
        s_tr = spm.get((r.tf, r.side, "TRAIN"), np.nan)
        s_te = spm.get((r.tf, r.side, "TEST"), np.nan)
        need = BAR["spearman"] if r.side == "bull" else BAR["spearman"]
        ratio = g2m.get((r.tf, r.side, "TEST", r.thr), np.nan)
        checks = {
            "gross_pf>=1.10": bool(r.pf_gross >= BAR["gross_pf"]),
            "net_pf>=1.05": bool(r.pf_net >= BAR["net_pf"]),
            "lift>=1.15": bool(r.lift >= BAR["lift"]),
            "cross_symbol": bool(r.sym_agree >= BAR["min_symbols"]
                                 and r.sym_n_ok >= BAR["min_symbols"]),
            "monotone_train": bool(s_tr >= need),
            "monotone_test": bool(s_te >= need),
            "g2g<0.70": bool(np.isfinite(ratio) and ratio < BAR["g2g"]),
        }
        rows.append({**{k: r[k] for k in KEY}, "n": int(r.n), "pf_gross": r.pf_gross,
                     "pf_net": r.pf_net, "win_pct": r.win_pct, "lift": r.lift,
                     "null_win_pct": r.null_win_pct, "null_pf_pctile": r.null_pf_pctile,
                     "sym_agree": int(r.sym_agree), "spearman_train": s_tr,
                     "spearman_test": s_te, "g2g_ratio_P1": ratio,
                     "n_pass": sum(checks.values()), "pass": all(checks.values()),
                     **{f"chk_{k}": v for k, v in checks.items()}})
    bar = pd.DataFrame(rows)

    per_symbol = cells.copy()
    per_symbol.to_csv(HERE / "results_per_symbol.csv", index=False)
    m.drop(columns=[c for c in ("gp", "bd", "gp_net", "bd_net") if c in m],
           errors="ignore").to_csv(HERE / "results.csv", index=False)
    mp.to_csv(HERE / "results_monotonicity.csv", index=False)
    gp.to_csv(HERE / "results_g2g.csv", index=False)
    bar.to_csv(HERE / "results_bar.csv", index=False)
    diag.to_csv(HERE / "results_diag.csv", index=False)

    print("=== PASS-BAR (TEST, taker) — cells passing k/7 ===")
    print(bar.groupby("n_pass").size().to_string())
    print("\n=== any full PASS? ===", bool(bar["pass"].any()))
    print(bar.sort_values("n_pass", ascending=False).head(8).to_string(index=False))
    print("\n=== MONOTONICITY (pooled, fwd24 bps, signed toward the claim) ===")
    print(mp.pivot_table(index=["tf", "side", "period"], columns="bucket",
                         values="fwd_bps").reindex(columns=BUCKET_ORDER).round(1).to_string())
    print("\nSpearman:\n", sp.round(3).to_string(index=False))
    print("\n=== G2g ===\n", gp.round(3).to_string(index=False))
    print("\n=== DIAG ===\n", diag.round(4).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
