"""Small diagnostics referenced by FINDINGS: score frequency, score-vs-volatility coupling,
and the 7l calendar check. Bar-level only — no exits, no fees."""
from __future__ import annotations

import pathlib
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import detectors as D  # noqa: E402
from hlbot.strategies.indicators import atr  # noqa: E402

KL = HERE / "scratch" / "klines"
rows = []
for tf in ("1h", "4h"):
    for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"):
        df = pd.read_parquet(KL / f"{sym}_{tf}.parquet")
        c = df["close"].to_numpy(float)
        a = atr(df["high"], df["low"], df["close"], 14).to_numpy()
        f = D.compute(df)
        rv = pd.Series(np.log(c)).diff().rolling(20).std().to_numpy()
        rng20 = (pd.Series(df["high"]).rolling(20).max()
                 - pd.Series(df["low"]).rolling(20).min()).to_numpy() / c
        day = df["ts"].to_numpy() // 86_400_000
        sc_b = D.score(f, "bull", 3).astype(float)
        sc_s = D.score(f, "bear", 3).astype(float)
        corr_sides = float(np.corrcoef(sc_b, sc_s)[0, 1])
        for side in ("bull", "bear"):
            sc = D.score(f, side, 3).astype(float)
            m = np.isfinite(rv) & np.isfinite(a)
            r = {"tf": tf, "symbol": sym, "side": side,
                 "corr_score_rv20": float(np.corrcoef(sc[m], rv[m])[0, 1]),
                 "corr_score_range20": float(np.corrcoef(sc[m], rng20[m])[0, 1]),
                 "corr_score_atr_pct": float(np.corrcoef(sc[m], (a / c)[m])[0, 1]),
                 "corr_bull_bear_score": corr_sides,
                 "mean_score": float(sc.mean()), "max_score": float(sc.max()),
                 "sd_within_day": float(pd.Series(sc).groupby(day).std().mean()),
                 "sd_across_days": float(pd.Series(sc).groupby(day).mean().std())}
            for th in (6, 8, 10, 14, 20):
                r[f"frac_ge_{th}"] = float((sc >= th).mean())
            n_ch = int(D.ordered_chain(f, side, 20).sum())
            r["chain_fires"] = n_ch
            r["chain_frac"] = n_ch / len(df)
            rows.append(r)
out = pd.DataFrame(rows)
out.to_csv(HERE / "results_extras.csv", index=False)
print(out.groupby(["tf", "side"]).mean(numeric_only=True).round(4).to_string())
