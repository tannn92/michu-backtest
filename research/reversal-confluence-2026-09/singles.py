"""PREREG §7 REPRODUCTION rows: each of the 50 detectors alone, as its own entry trigger.

These are an echo of the graveyard (mechanical PA ×11, RSI-divergence 2026-07-21), printed
for completeness. They are NOT new evidence, cannot be cited as a candidate, and none may be
promoted without a fresh PREREG. Exits: variant A (ATR 2.5 SL / 2R TP, 48-bar time stop),
taker 5 bps — the structure variant is skipped because its per-bar level table is only
computed at confluence trigger bars.
"""
from __future__ import annotations

import multiprocessing as mp
import pathlib
import sys

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))

import detectors as D  # noqa: E402
import harness as H  # noqa: E402
from hlbot.strategies.indicators import atr  # noqa: E402


def one(job):
    sym, tf = job
    df, _hi = H.prepare(sym, tf)
    n = len(df)
    o = df["open"].to_numpy(float)
    h = df["high"].to_numpy(float)
    lo = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    ts = df["ts"].to_numpy()
    a14 = atr(df["high"], df["low"], df["close"], 14).to_numpy()
    fired = D.compute(df)
    masks = {"TRAIN": H.period_mask(ts, *H.TRAIN), "TEST": H.period_mask(ts, *H.TEST)}
    idxs = np.arange(H.WARMUP, n - 2, dtype=np.int64)
    rows = []
    for sd in ("bull", "bear"):
        long_ = sd == "bull"
        stop = (c - H.ATR_SL * a14) if long_ else (c + H.ATR_SL * a14)
        tp = (c + H.ATR_SL * H.ATR_TP_R * a14) if long_ else (c - H.ATR_SL * H.ATR_TP_R * a14)
        stop = stop.copy()
        tp = tp.copy()
        stop[:H.WARMUP] = np.nan
        tp[:H.WARMUP] = np.nan
        ret, held, _k, _e, ex = H.scan(o, h, lo, c, stop, tp, long_, idxs)
        valid = np.isfinite(ret)
        book = fired.bull if sd == "bull" else fired.bear
        for spec in D.SPECS:
            taken = H.book_walk(book[spec.id], idxs, ex, valid)
            if taken.size == 0:
                continue
            bar = idxs[taken]
            for per, m in masks.items():
                sel = taken[m[bar]]
                if sel.size == 0:
                    continue
                r = H.metrics(ret[sel], held[sel], H.TF_HOURS[tf], long_)
                r.update(symbol=sym, tf=tf, det=spec.id, family=spec.family,
                         weight=spec.weight, label=spec.label, side=sd, period=per)
                rows.append(r)
    print(f"[singles {sym} {tf}] {len(rows)} rows", flush=True)
    return rows


def main() -> int:
    jobs = [(s, tf) for tf in ("1h", "4h") for s in H.SYMS]
    out = []
    with mp.Pool(8) as p:
        for r in p.imap_unordered(one, jobs):
            out += r
    df = pd.DataFrame(out)
    g = df.groupby(["tf", "det", "family", "weight", "label", "side", "period"]).agg(
        n=("n", "sum"), wins=("wins", "sum"), gp=("gp", "sum"), bd=("bd", "sum"),
        gp_net=("gp_net", "sum"), bd_net=("bd_net", "sum"), n_sym=("symbol", "nunique")
    ).reset_index()
    g["win_pct"] = g.wins / g.n * 100
    g["pf_gross"] = np.where(g.bd > 0, g.gp / g.bd, np.nan)
    g["pf_net"] = np.where(g.bd_net > 0, g.gp_net / g.bd_net, np.nan)
    g.to_csv(HERE / "results_singles.csv", index=False)
    df.to_csv(HERE / "results_singles_per_symbol.csv", index=False)
    te = g[(g.period == "TEST") & (g.n >= 30)]
    print("\n=== single-detector reproduction, TEST pooled (n>=30) ===")
    print("cells:", len(te), " gross PF >= 1.10:", int((te.pf_gross >= 1.10).sum()),
          " gross PF < 1:", int((te.pf_gross < 1.0).sum()),
          " median gross PF: %.3f" % te.pf_gross.median())
    print(te.sort_values("pf_gross", ascending=False)
          .head(10)[["tf", "det", "label", "side", "n", "win_pct", "pf_gross", "pf_net"]]
          .to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
