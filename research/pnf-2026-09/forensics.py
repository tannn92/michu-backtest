"""Forensics for `pnf-2026-09` — the questions the frozen bar raises but does not answer.

1. Donchian N-sweep (is the count-matched control degenerate?)  2. L4 nesting inside L1
3. long vs short legs + tail check  4. phase breakdown (G2c)  5. entry bracket (rule 7i)
6. maker sensitivity  7. per-symbol detail for the cells that cleared the bar
8. L5 summary  9. TRAIN/TEST sign consistency  10. PER-LEG matched null (the honest null for a
book whose edge is one-sided — the pooled C1 null lets a long-biased book off too lightly).
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "research" / "alpha-lab"))

from harness import (  # noqa: E402
    DONCHIAN_N, FEE, FEE_MAKER, SYMBOLS, TFS_SIGNAL, Trade, _arrays, _donchian_trades,
    _in_half, load, metrics,
)

import alpha_lib as AL  # noqa: E402

pd.set_option("display.width", 220)
PRIMARY = ("atr", 1.0, 3, "close")


def pool(rows, tf, label=""):
    if not rows:
        return {"label": label, "n": 0}
    tr = [Trade(r[0], r[1], r[2], 1.0, 1.0, r[5], r[5], r[3], r[4], "") for r in rows]
    return metrics(tr, tf=tf, label=label)


def main() -> None:
    with open(HERE / "scratch" / "trades.pkl", "rb") as fh:
        T = pickle.load(fh)

    print("=== 1. DONCHIAN N-SWEEP, pooled 4 majors, TEST (the fair breakout benchmark) ===")
    for tf in TFS_SIGNAL:
        rows = []
        for n in DONCHIAN_N:
            pooled = []
            for s in SYMBOLS:
                pooled += [(t.entry_i, t.exit_i, t.side, t.gross, t.fund, t.entry_ts, t.hold)
                           for t in _donchian_trades(s, tf, n, "TEST")]
            m = pool(pooled, tf, f"donchian{n}")
            m["N"] = n
            rows.append(m)
        d = pd.DataFrame(rows)
        print(f"\n-- {tf}")
        print(d[["N", "n", "win", "gross_pf", "net_pf", "gross_bps", "net_bps", "hold"]]
              .to_string(index=False, float_format=lambda v: f"{v:.3f}"))
        best = d.loc[d.gross_bps.idxmax()]
        print(f"   best-N by gross bps: N={int(best.N)}  gross_bps={best.gross_bps:.1f}  "
              f"gross_pf={best.gross_pf:.3f}  n={int(best.n)}")

    print("\n=== 2. L4 is nested inside L1 (share of L4 entries that are L1 entries) ===")
    for tf in TFS_SIGNAL:
        for bk in (0.5, 1.0, 2.0):
            k = (SYMBOLS[0], tf, "atr", bk, 3, "close")
            l1 = {r[0] for r in T[k][("L1", "opposing")]}
            l4 = [r[0] for r in T[k][("L4", "opposing")]]
            share = float(np.mean([e in l1 for e in l4])) if l4 else float("nan")
            print(f"  BTC {tf} atr{bk}: L4 n={len(l4)}  share inside L1 = {share:.3f}")

    print("\n=== 3. LONG vs SHORT legs — L1 primary + the cells that cleared the bar ===")
    for tf, bk in (("1h", 0.5), ("1h", 1.0), ("4h", 1.0), ("4h", 0.5)):
        for look in ("L1", "L4"):
            allr = [r for s in SYMBOLS for r in T[(s, tf, "atr", bk, 3, "close")][(look,
                                                                                  "opposing")]]
            te = [r for r in allr if _in_half(r[5], "TEST")]
            for leg in ("LONG", "SHORT"):
                rs = [r for r in te if r[2] == leg]
                m = pool(rs, tf)
                if m.get("n", 0) >= 5:
                    g = np.array([r[3] for r in rs])
                    top5 = float(np.sort(g)[-max(1, len(g) // 20):].sum() / g.sum()) \
                        if g.sum() != 0 else float("nan")
                    print(f"  {tf} atr{bk} {look} {leg:5s} n={m['n']:5d} winP={m['win']:.3f} "
                          f"grossPF={m['gross_pf']:.3f} grossBps={m['gross_bps']:8.1f} "
                          f"netBps={m['net_bps']:8.1f} top5%share={top5:.2f}")

    print("\n=== 4. PHASE BREAKDOWN (G2c) — 1h L1, trades bucketed by halving band ===")
    for bk in (0.5, 1.0):
        allr = [r for s in SYMBOLS for r in T[(s, "1h", "atr", bk, 3, "close")][("L1",
                                                                                "opposing")]]
        idx = pd.to_datetime([r[5] for r in allr], unit="ms", utc=True)
        band = AL.halving_band(pd.DatetimeIndex(idx).tz_localize(None))
        df = pd.DataFrame({"band": band.to_numpy(),
                           "gross": [r[3] for r in allr],
                           "net": [r[3] - 2 * FEE - r[4] for r in allr]})
        g = df.groupby("band").agg(n=("gross", "size"), gross_bps=("gross", lambda x:
                                                                  x.mean() * 1e4),
                                   net_bps=("net", lambda x: x.mean() * 1e4))
        print(f"\n-- atr{bk}")
        print(g[g.n >= 20].round(1).to_string())

    print("\n=== 5. ENTRY BRACKET (rule 7i) — 1h/4h L1, TEST, gross bps by fill assumption ===")
    for tf in TFS_SIGNAL:
        for bk in (0.5, 1.0):
            out = {}
            for mode in ("sig_close", "next_open", "next_close"):
                pooled = []
                for s in SYMBOLS:
                    _, o, _, _, ts, fcum = _arrays(s, tf)
                    c = load(s, tf)["close"].to_numpy(float)
                    for r in T[(s, tf, "atr", bk, 3, "close")][("L1", "opposing")]:
                        if not _in_half(r[5], "TEST"):
                            continue
                        j, x, side = r[0], r[1], r[2]
                        epx = {"sig_close": c[j - 1], "next_open": o[j], "next_close": c[j]}[mode]
                        sg = 1.0 if side == "LONG" else -1.0
                        pooled.append(sg * (o[x] / epx - 1.0))
                out[mode] = float(np.mean(pooled) * 1e4) if pooled else float("nan")
            print(f"  {tf} atr{bk}: sig_close={out['sig_close']:7.1f}  "
                  f"next_open={out['next_open']:7.1f}  next_close={out['next_close']:7.1f} bps")

    print("\n=== 6. FEE SENSITIVITY — L1 TEST net bps at taker 5bps vs maker 1.5bps vs 10bps ===")
    for tf in TFS_SIGNAL:
        for bk in (0.5, 1.0):
            allr = [r for s in SYMBOLS for r in T[(s, tf, "atr", bk, 3, "close")][("L1",
                                                                                  "opposing")]]
            te = [r for r in allr if _in_half(r[5], "TEST")]
            g = np.array([r[3] for r in te])
            f = np.array([r[4] for r in te])
            line = "  %s atr%s n=%d" % (tf, bk, len(te))
            for lbl, fee in (("maker1.5", FEE_MAKER), ("taker5", FEE), ("stress10", 1.0e-3)):
                line += f"  {lbl}={float((g - 2 * fee - f).mean() * 1e4):7.1f}"
            print(line)

    print("\n=== 7. PER-SYMBOL DETAIL — cells that cleared the frozen bar (1h atr0.5) ===")
    for look in ("L1", "L4"):
        for s in SYMBOLS:
            for half in ("TRAIN", "TEST"):
                rs = [r for r in T[(s, "1h", "atr", 0.5, 3, "close")][(look, "opposing")]
                      if _in_half(r[5], half)]
                m = pool(rs, "1h")
                if m.get("n", 0):
                    print(f"  {look} {s:4s} {half}: n={m['n']:5d} grossPF={m['gross_pf']:.3f} "
                          f"netPF={m['net_pf']:.3f} grossBps={m['gross_bps']:7.1f} "
                          f"netBps={m['net_bps']:7.1f} netAnn={m['net_ann']:7.3f} "
                          f"DD={m['net_dd']:.3f}")

    print("\n=== 8. L5 OVERLAY — switch counts and in-market share (why it fails) ===")
    over = pd.read_csv(HERE / "scratch" / "overlay_raw.csv")
    o = over[(over.funding) & (over.rev == 3) & (over.src == "close") & (over.half == "TEST")
             & (over.book.isin(["pnf", "pnf_geom", "sma200", "hold"]))]
    print(o.pivot_table(index=["symbol", "tf", "box"], columns="book",
                        values=["dd", "switches", "in_mkt"]).round(3).to_string())

    print("\n=== 9. SIGN CONSISTENCY TRAIN vs TEST — L1/L4 pooled ===")
    for tf in TFS_SIGNAL:
        for bk in (0.5, 1.0, 2.0):
            for look in ("L1", "L4"):
                allr = [r for s in SYMBOLS for r in T[(s, tf, "atr", bk, 3, "close")][
                    (look, "opposing")]]
                a = pool([r for r in allr if _in_half(r[5], "TRAIN")], tf)
                b = pool([r for r in allr if _in_half(r[5], "TEST")], tf)
                if a.get("n", 0) and b.get("n", 0):
                    print(f"  {tf} atr{bk} {look}: TRAIN n={a['n']:5d} grossPF={a['gross_pf']:.3f}"
                          f" bps={a['gross_bps']:7.1f} | TEST n={b['n']:5d} "
                          f"grossPF={b['gross_pf']:.3f} bps={b['gross_bps']:7.1f}")


def leg_null() -> None:
    """10. Per-leg matched null: does each leg beat a RANDOM entry of the SAME side + holds?"""
    with open(HERE / "scratch" / "trades.pkl", "rb") as fh:
        T = pickle.load(fh)
    rng = np.random.default_rng(20260908)
    print("\n=== 10. PER-LEG MATCHED NULL (400 draws, same side, same hold distribution) ===")
    print(f"  {'cell':22s} {'leg':6s} {'n':>5s} {'book':>8s} {'null_med':>9s} {'null_p95':>9s} "
          f"{'lift':>8s} {'beats_p95':>9s}")
    for tf, bk in (("1h", 0.5), ("1h", 1.0), ("4h", 0.5), ("4h", 1.0)):
        for look in ("L1", "L4"):
            for leg in ("LONG", "SHORT"):
                per, book = {}, []
                for s in SYMBOLS:
                    rs = [r for r in T[(s, tf, "atr", bk, 3, "close")][(look, "opposing")]
                          if _in_half(r[5], "TEST") and r[2] == leg]
                    if rs:
                        per[s] = rs
                        book += rs
                if len(book) < 20:
                    continue
                g = np.array([r[3] for r in book])
                draws = []
                for _ in range(400):
                    acc = []
                    for s, rs in per.items():
                        _, o, _, _, ts, fcum = _arrays(s, tf)
                        holds = np.array([max(1, r[6]) for r in rs])
                        lo_i = int(np.searchsorted(ts, int(pd.Timestamp(
                            "2024-01-01", tz="UTC").timestamp() * 1000)))
                        hi_i = len(o) - int(holds.max()) - 2
                        js = rng.integers(lo_i, hi_i, size=len(rs))
                        hs = rng.choice(holds, size=len(rs), replace=True)
                        xs = np.minimum(js + hs, len(o) - 1)
                        sg = 1.0 if leg == "LONG" else -1.0
                        acc.append(sg * (o[xs] / o[js] - 1.0))
                    draws.append(float(np.concatenate(acc).mean() * 1e4))
                med, p95, bk_bps = float(np.median(draws)), float(np.percentile(draws, 95)), \
                    float(g.mean() * 1e4)
                print(f"  {tf + '|atr' + str(bk) + '|' + look:22s} {leg:6s} {len(book):5d} "
                      f"{bk_bps:8.1f} {med:9.1f} {p95:9.1f} {bk_bps - med:8.1f} "
                      f"{'YES' if bk_bps > p95 else 'no':>9s}")


if __name__ == "__main__":
    main()
    leg_null()
