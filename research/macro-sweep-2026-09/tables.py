"""Render the FINDINGS tables from the CSVs `harness.py` wrote.  Formatting only."""
from __future__ import annotations

import pathlib
import sys

import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent


def md(df: pd.DataFrame, fmt: str = "{:.3f}") -> str:
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].map(lambda x: "" if pd.isna(x) else fmt.format(x))
    head = "| " + " | ".join(str(c) for c in d.columns) + " |"
    sep = "|" + "|".join(["---"] * len(d.columns)) + "|"
    body = "\n".join("| " + " | ".join(str(v) for v in r) + " |"
                     for r in d.itertuples(index=False))
    return f"{head}\n{sep}\n{body}"


def pooled(R: pd.DataFrame, tier: str, by: list[str]) -> pd.DataFrame:
    """n-weighted pool of the per-(symbol,half,role) rows back to `by`."""
    g = R[(R.tier == tier) & (R.half == "ALL")].copy() if "half" not in by \
        else R[(R.tier == tier) & (R.half != "ALL")].copy()
    rows = []
    for key, s in g.groupby(by, dropna=False):
        n, nr = s.n.sum(), s.n_rev15.sum()
        rows.append(dict(zip(by, key if isinstance(key, tuple) else (key,), strict=True)) | {
            "n": int(n),
            "r15/ATR1h": (s.r15_atr_med * s.n).sum() / n,
            "r15 %": (s.r15_pct_med * s.n).sum() / n,
            "sweep_any": (s.sweep_any * s.n).sum() / n,
            "sweep_dn": (s.sweep_down * s.n).sum() / n,
            "sweep_up": (s.sweep_up * s.n).sum() / n,
            "n_sweep": int(nr),
            "P(rev15|sw)": (s.p_rev15 * s.n_rev15).sum() / nr if nr else float("nan"),
            "P(rev60|sw)": (s.p_rev60 * s.n_rev15).sum() / nr if nr else float("nan"),
            "mr15-60bps": (s.mr_15_60_bps * s.n_rev15).sum() / nr if nr else float("nan"),
            "mr60-240bps": (s.mr_60_240_bps * s.n_rev15).sum() / nr if nr else float("nan"),
        })
    return pd.DataFrame(rows)


def main() -> None:
    R = pd.read_csv(HERE / "results.csv")
    B = pd.read_csv(HERE / "results_book.csv")
    Y = pd.read_csv(HERE / "results_peryear.csv")
    D = pd.read_csv(HERE / "results_direction.csv")
    which = sys.argv[1] if len(sys.argv) > 1 else "all"

    if which in ("all", "main"):
        print("\n### T1 — event vs control, PRIMARY set, pooled over halves\n")
        print(md(pooled(R, "primary", ["symbol", "role"])))
        print("\n### T1b — PRIMARY by half\n")
        print(md(pooled(R, "primary", ["symbol", "half", "role"])))
        print("\n### T1c — SECONDARY (ISM, rule-derived dates)\n")
        print(md(pooled(R, "secondary", ["symbol", "role"])))
        print("\n### T1d — N2 random-minute null\n")
        rnd = R[(R.tier == "ALL") & (R.role == "random") & (R.half == "ALL")]
        print(md(rnd[["symbol", "half", "n", "r15_atr_med", "r15_pct_med", "sweep_any",
                      "p_rev15", "p_rev60"]]))

    if which in ("all", "book"):
        print("\n### T2 — the book, PRIMARY, PESS fill\n")
        b = B[(B.tier == "primary") & (B.fill == "PESS")].sort_values(
            ["symbol", "stop_v", "tp_v", "half", "role"])
        print(md(b[["symbol", "stop_v", "tp_v", "half", "role", "n_windows", "fills",
                    "fill_rate", "hit_rate", "bps_per_trade", "bps_per_window", "pct_stop"]]))
        print("\n### T2b — OPT fill (optimistic end of the bracket)\n")
        b2 = B[(B.tier == "primary") & (B.fill == "OPT") & (B.stop_v == "SPCT")
               & (B.tp_v == "TP1")].sort_values(["symbol", "half", "role"])
        print(md(b2[["symbol", "half", "role", "n_windows", "fills", "fill_rate", "hit_rate",
                     "bps_per_trade", "bps_per_window"]]))

    if which in ("all", "year"):
        print("\n### T3 — per year (PRIMARY, book = PESS/SPCT/TP1)\n")
        print(md(Y.sort_values(["symbol", "year", "role"])))

    if which in ("all", "kind"):
        K = pd.read_csv(HERE / "results_bookkind.csv")
        print("\n### T5 — the book per event type (PESS/SPCT/TP1)\n")
        print(md(K.sort_values(["symbol", "kind", "role"])))

    if which in ("all", "dir"):
        print("\n### T4 — per event type and per sweep direction\n")
        print(md(D.sort_values(["symbol", "kind", "role"])))


if __name__ == "__main__":
    main()
