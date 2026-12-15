"""Residual XS momentum vs raw — survivorship-free PIT-liquid Binance perp universe.

Per PREREG.md (frozen): LB=7 SKIP=7 REBAL=7 mirror of the incumbent xsmom spec;
market factor = EW return of the CURRENT PIT top-N universe, rolling 90d betas;
tercile primary / quintile robustness; costs 6.5bps/side; weekly non-overlapping
t-stats; periods TRAIN / PRE-CRASH TEST (2024-2025) / CRASH (2026 YTD).
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

UNI = ("<tmp>"
       "9a150e0d-312d-4b95-8147-c9e0aa329386/scratchpad/_unicache")
LB, SKIP, REBAL, MIN_HIST, BETA_WIN = 7, 7, 7, 90, 90
COST = 6.5e-4
ANN_W = np.sqrt(52.0)

PERIODS = {
    "TRAIN": ("2021-01-01", "2023-12-31"),
    "PRE-CRASH": ("2024-01-01", "2025-12-31"),
    "CRASH-2026": ("2026-01-01", "2026-08-25"),
}


def load_panel() -> tuple[pd.DataFrame, pd.DataFrame]:
    close, dvol = {}, {}
    for pk in sorted(glob.glob(os.path.join(UNI, "*__px.parquet"))):
        sym = os.path.basename(pk).replace("__px.parquet", "")
        px = pd.read_parquet(pk)
        if len(px) < MIN_HIST + LB + SKIP:
            continue
        px["d"] = pd.to_datetime(px["ts"], unit="ms").dt.floor("D")
        px = px.drop_duplicates("d").set_index("d").sort_index()
        close[sym] = px["close"]
        dvol[sym] = px["close"] * px["volume"]
    C = pd.DataFrame(close).sort_index()
    V = pd.DataFrame(dvol).reindex(C.index)
    return C, V


def run(C: pd.DataFrame, V: pd.DataFrame, *, mode: str, top_n: int, frac: float,
        vol_managed: bool = False) -> pd.DataFrame:
    """mode: raw | res_ew | res_btc. Returns weekly rows with r_net, r_gross,
    turnover, factor/idio decomposition of the held book."""
    R = C.pct_change()
    liq = V.rolling(30, min_periods=15).median()
    bars = C.notna().cumsum()
    dates = C.index
    start = max(MIN_HIST + LB + SKIP + 1, BETA_WIN + LB + SKIP + 1)
    marks = list(range(start, len(dates) - 1, REBAL))
    rows = []
    prev_w = pd.Series(dtype=float)
    for t in marks:
        d = dates[t]
        elig = bars.iloc[t]
        elig = elig[elig >= MIN_HIST + LB + SKIP].index
        elig = [s for s in elig if np.isfinite(C.iloc[t][s])]
        lq = liq.iloc[t][elig].dropna().nlargest(top_n)
        uni = list(lq.index)
        if len(uni) < 15:
            continue
        # market factor over trailing BETA_WIN days = EW mean of current universe
        w0 = t - BETA_WIN
        sub = R.iloc[w0:t + 1][uni]
        rm = sub.mean(axis=1)
        rv = rm.var()
        beta = sub.apply(lambda col: col.cov(rm) / rv if rv > 0 else 1.0)
        if mode == "res_btc" and "BTCUSDT" in R.columns:
            rmB = R.iloc[w0:t + 1]["BTCUSDT"]
            rvB = rmB.var()
            beta = sub.apply(lambda col: col.cov(rmB) / rvB if rvB > 0 else 1.0)
            rm = rmB
        # signal window [t-SKIP-LB, t-SKIP)
        sw = R.iloc[t - SKIP - LB + 1:t - SKIP + 1][uni]
        if mode == "raw":
            sig = (C.iloc[t - SKIP][uni] / C.iloc[t - SKIP - LB][uni] - 1).dropna()
        else:
            resid = sw - pd.DataFrame(
                np.outer(rm.reindex(sw.index).values, beta[uni].values),
                index=sw.index, columns=uni)
            sig = resid.sum().dropna()
        k = max(2, int(round(len(sig) * frac)))
        w = pd.Series(0.0, index=sig.index)
        w[sig.nlargest(k).index] = 0.5 / k
        w[sig.nsmallest(k).index] = -0.5 / k
        w = w[w != 0]
        gross = 1.0
        if vol_managed:
            mv = rm.iloc[-30:].std() * np.sqrt(365)
            gross = min(1.0, 0.40 / mv) if mv > 0 else 1.0
        w = w * gross
        aligned = pd.concat([prev_w.rename("a"), w.rename("b")], axis=1).fillna(0.0)
        turn = (aligned["b"] - aligned["a"]).abs().sum()
        # hold the book for the next REBAL days (fixed weights, incumbent convention)
        seg = R.iloc[t + 1:t + 1 + REBAL]
        segH = seg.reindex(columns=w.index).fillna(0.0)
        daily = segH.mul(w, axis=1).sum(axis=1)
        r_gross = daily.sum()
        r_net = r_gross - turn * COST
        # decomposition with formation-time betas vs formation-universe factor
        rm_fwd = seg[uni].mean(axis=1)
        fac = float((w * beta.reindex(w.index).fillna(1.0)).sum() * rm_fwd.sum())
        rows.append({"date": d, "r_gross": r_gross, "r_net": r_net, "turn": turn,
                     "gross_exp": gross, "n_uni": len(uni),
                     "fac_pnl": fac, "idio_pnl": r_gross - fac})
        prev_w = w
    return pd.DataFrame(rows).set_index("date")


def stats(wk: pd.Series) -> dict:
    if len(wk) < 4:
        return {"n": len(wk), "sr": np.nan, "t": np.nan, "ann": np.nan, "dd": np.nan}
    mu, sd = wk.mean(), wk.std()
    sr = mu / sd * ANN_W if sd > 0 else np.nan
    t = mu / sd * np.sqrt(len(wk)) if sd > 0 else np.nan
    eq = (1 + wk).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return {"n": len(wk), "sr": sr, "t": t, "ann": mu * 52, "dd": dd}


def main() -> None:
    C, V = load_panel()
    print(f"panel: {C.shape[1]} symbols x {C.shape[0]} days "
          f"({C.index[0].date()} -> {C.index[-1].date()})")
    out = {}
    grid = [(m, n, f, vm)
            for m in ("raw", "res_ew", "res_btc")
            for n in (50, 100)
            for f in (1 / 3, 1 / 5)
            for vm in (False, True)]
    for m, n, f, vm in grid:
        key = f"{m}|top{n}|{'terc' if f > 0.25 else 'quin'}|{'vm' if vm else 'um'}"
        df = run(C, V, mode=m, top_n=n, frac=f, vol_managed=vm)
        out[key] = df
        line = key.ljust(28)
        for pname, (a, b) in PERIODS.items():
            s = stats(df.loc[a:b, "r_net"])
            line += (f" | {pname}: SR {s['sr']:+5.2f} t {s['t']:+5.2f} "
                     f"ann {s['ann']*100:+6.1f}% dd {s['dd']*100:5.1f}%")
        print(line, flush=True)
    # decomposition of the RAW primary book in 2026
    for key in ("raw|top100|terc|um", "raw|top50|terc|um"):
        df = out[key].loc["2026-01-01":"2026-08-25"]
        print(f"\n2026 decomposition {key}: total gross {df['r_gross'].sum()*100:+.1f}% "
              f"= factor {df['fac_pnl'].sum()*100:+.1f}% + idio {df['idio_pnl'].sum()*100:+.1f}%"
              f"  (weeks {len(df)})")
    os.makedirs(os.path.join(os.path.dirname(__file__), "out"), exist_ok=True)
    for k, df in out.items():
        df.to_csv(os.path.join(os.path.dirname(__file__), "out",
                               k.replace("|", "_") + ".csv"))


if __name__ == "__main__":
    main()
