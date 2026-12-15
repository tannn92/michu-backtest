"""EVENT-STUDY LAYER (runs before any strategy P&L). See PREREG.txt sec.7.

E1: what happens AFTER a prolonged compression ends?  Directional, or just
    bigger vol in both directions (= not catchable by a breakout entry)?
E2: does the compression gate change the forward distribution of a breakout day?
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from lib import (SYMBOLS, EVAL_START, EVAL_END, load, compression_flags,
                 donchian)

W, Q, M, N = 20, 0.25, 10, 20
HORIZONS = [5, 10, 20, 40, 60]
OUT = os.path.dirname(os.path.abspath(__file__))
pd.set_option("display.width", 200)


def fwd(c, i, h):
    return c[i + h] / c[i] - 1 if i + h < len(c) else np.nan


def main():
    e1_rows, e2_rows, base_rows, epi_rows = [], [], [], []

    for sym in SYMBOLS:
        df = load(sym)
        c = df["close"].to_numpy()
        dt = df["dt"]
        width, compressed, run, prolonged = compression_flags(df, W, Q, M)
        hi, lo = donchian(df, N)
        in_eval = (dt >= EVAL_START) & (dt <= EVAL_END)
        n = len(df)

        # ---------- baseline: every eval day ----------
        for i in range(n):
            if not in_eval.iloc[i]:
                continue
            if np.isnan(width[i]):
                continue
            row = dict(sym=sym, dt=dt.iloc[i])
            for h in HORIZONS:
                row[f"f{h}"] = fwd(c, i, h)
            base_rows.append(row)

        # ---------- E1: maximal compression episodes ----------
        i = 0
        while i < n:
            if compressed[i]:
                s = i
                while i + 1 < n and compressed[i + 1]:
                    i += 1
                e = i                       # last day of the episode
                length = e - s + 1
                if length >= M and in_eval.iloc[e]:
                    row = dict(sym=sym, start=dt.iloc[s], end=dt.iloc[e], days=length,
                               width_end=width[e], px=c[e])
                    for h in HORIZONS:
                        row[f"f{h}"] = fwd(c, e, h)
                    e1_rows.append(row)
                    epi_rows.append(row)
            i += 1

        # ---------- E2: breakout days, gated vs ungated ----------
        for i in range(1, n):
            if not in_eval.iloc[i] or np.isnan(hi[i]) or np.isnan(width[i - 1]):
                continue
            g = bool(prolonged[i - 1])
            if c[i] > hi[i]:
                row = dict(sym=sym, dt=dt.iloc[i], side="long", gated=g)
                for h in HORIZONS:
                    row[f"f{h}"] = fwd(c, i, h)
                e2_rows.append(row)
            if c[i] < lo[i]:
                row = dict(sym=sym, dt=dt.iloc[i], side="short", gated=g)
                for h in HORIZONS:
                    row[f"f{h}"] = fwd(c, i, h)
                e2_rows.append(row)

    base = pd.DataFrame(base_rows)
    e1 = pd.DataFrame(e1_rows)
    e2 = pd.DataFrame(e2_rows)
    e1.to_csv(f"{OUT}/e1_compression_episodes.csv", index=False)
    e2.to_csv(f"{OUT}/e2_breakout_days.csv", index=False)

    def summarise(d, name):
        out = []
        for h in HORIZONS:
            x = d[f"f{h}"].dropna()
            if len(x) == 0:
                continue
            t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
            out.append(dict(set=name, h=h, n=len(x), mean=x.mean(), med=x.median(),
                            mean_abs=x.abs().mean(), p_up=(x > 0).mean(),
                            dir_eff=x.mean() / x.abs().mean() if x.abs().mean() else np.nan,
                            tstat=t))
        return pd.DataFrame(out)

    print("=" * 100)
    print(f"EVENT STUDY -- PRIMARY params W={W} q={Q} M={M} N={N} | {SYMBOLS} | "
          f"{EVAL_START.date()}..{EVAL_END.date()}")
    print("=" * 100)

    print("\n### compression episodes found (>= M consecutive low-quartile-width days)")
    print(e1.groupby("sym").agg(n_episodes=("days", "size"), med_len=("days", "median"),
                                max_len=("days", "max")).to_string())
    print(f"TOTAL EPISODES = {len(e1)}")

    print("\n### E1  post-compression forward returns  (anchor = LAST day of episode)")
    s_e1 = summarise(e1, "E1_post_compression")
    s_bs = summarise(base, "BASELINE_all_days")
    cmp1 = s_e1.merge(s_bs, on="h", suffixes=("_evt", "_base"))
    cmp1["abs_ratio"] = cmp1["mean_abs_evt"] / cmp1["mean_abs_base"]
    cmp1["mean_diff"] = cmp1["mean_evt"] - cmp1["mean_base"]
    print(cmp1[["h", "n_evt", "mean_evt", "mean_base", "mean_diff", "mean_abs_evt",
                "mean_abs_base", "abs_ratio", "p_up_evt", "p_up_base",
                "dir_eff_evt", "dir_eff_base", "tstat_evt"]].round(4).to_string(index=False))
    cmp1.to_csv(f"{OUT}/e1_summary.csv", index=False)

    print("\n>>> READ: abs_ratio > 1 means the move after compression IS bigger (vol expansion real).")
    print(">>> READ: if mean_diff ~ 0 / dir_eff_evt ~ dir_eff_base, the expansion is SYMMETRIC")
    print(">>>       (both ways) -> NOT catchable by a directional breakout entry after costs.")

    print("\n### E2  breakout-day forward returns: GATED (post-compression) vs UNGATED")
    for side in ("long", "short"):
        d = e2[e2["side"] == side]
        g = summarise(d[d["gated"]], f"{side}_GATED")
        u = summarise(d[~d["gated"]], f"{side}_ungated")
        if len(g) == 0:
            print(f"  {side}: no gated events"); continue
        m = g.merge(u, on="h", suffixes=("_g", "_u"))
        m["edge_g_minus_u"] = m["mean_g"] - m["mean_u"]
        print(f"\n-- {side.upper()} breakouts (n_gated={g['n'].iloc[0]}, n_ungated={u['n'].iloc[0]})")
        print(m[["h", "n_g", "mean_g", "mean_u", "edge_g_minus_u", "p_up_g", "p_up_u",
                 "mean_abs_g", "mean_abs_u", "tstat_g", "tstat_u"]].round(4).to_string(index=False))
        m.to_csv(f"{OUT}/e2_summary_{side}.csv", index=False)

    print("\n### E2 per-symbol gated LONG counts")
    gl = e2[(e2["side"] == "long") & (e2["gated"])]
    print(gl.groupby("sym").size().to_string())
    print(f"TOTAL gated LONG breakout days = {len(gl)}")
    gs = e2[(e2["side"] == "short") & (e2["gated"])]
    print(f"TOTAL gated SHORT breakout days = {len(gs)}")

    print("\n### full episode list (E1)")
    ep = e1.copy()
    ep["start"] = ep["start"].dt.date
    ep["end"] = ep["end"].dt.date
    print(ep[["sym", "start", "end", "days", "px", "f20", "f60"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
