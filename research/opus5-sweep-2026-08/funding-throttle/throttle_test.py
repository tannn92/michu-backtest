"""Funding-cost-aware throttle on the SMA200 franchise — runs the frozen PREREG grid.

pnl_t = pos_{t-1}*price_ret_t − pos_{t-1}*funding_t − |Δpos|*COST. Signal/throttle use
info through close t; position effective t+1 (shift). Full V1/V2 grids, no selection.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore

HERE = Path(__file__).parent
COST = 6.5e-4
SPLITS = {"TRAIN": ("2021-01-01", "2023-12-31"), "TEST": ("2024-01-01", "2026-08-25")}
GRID = [(k, T, s) for k in (3, 7) for T in (0.20, 0.40) for s in (0.5, 0.0)]


def load(sym: str, pair: str) -> pd.DataFrame:
    ps = ParquetStore("data_store")
    d = ps.read("binance", sym, "1d")
    close = pd.Series(d["close"].values, index=pd.to_datetime(d["ts"], unit="ms")).iloc[:-1]
    f = pd.read_parquet(HERE / "scratch" / f"funding_{pair}.parquet")
    fr = pd.Series(f["rate"].values, index=pd.to_datetime(f["ts"], unit="ms"))
    fdaily = fr.resample("1D").sum()  # sum of the day's 8h events (UTC)
    df = pd.DataFrame({"close": close})
    df["ret"] = df["close"].pct_change()
    df["funding"] = fdaily.reindex(df.index).fillna(0.0)
    df["sma"] = df["close"].rolling(200).mean()
    df["base"] = (df["close"] > df["sma"]).astype(float)
    df["neartrend"] = (df["close"] / df["sma"] - 1).abs() < 0.05
    for k in (3, 7):
        df[f"fann{k}"] = df["funding"].rolling(k).mean() * 365
    return df.dropna(subset=["sma", "ret"])


def run(df: pd.DataFrame, pos_raw: pd.Series, lo: str, hi: str) -> dict:
    pos = pos_raw.shift(1).fillna(0.0)
    dpos = pos.diff().abs().fillna(0.0)
    price_pnl = pos * df["ret"]
    fund_pnl = -pos * df["funding"]
    cost_pnl = -dpos * COST
    pnl = (price_pnl + fund_pnl + cost_pnl).loc[lo:hi]
    eq = (1 + pnl).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    sd = pnl.std()
    ret = float(eq.iloc[-1] - 1)
    yrs = len(pnl) / 365
    return {
        "sharpe": float(pnl.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
        "ret": ret, "maxdd": dd,
        "mar": (ret / yrs) / abs(dd) if dd != 0 else np.inf,
        "price": float(price_pnl.loc[lo:hi].sum()),
        "funding_paid": float(-fund_pnl.loc[lo:hi].sum()),
        "churn": float(-cost_pnl.loc[lo:hi].sum()),
    }


def throttled(df: pd.DataFrame, k: int, T: float, s: float, v2: bool) -> pd.Series:
    gate = df[f"fann{k}"] > T
    if v2:
        gate = gate & df["neartrend"]
    return df["base"].where(~gate, df["base"] * s)


def main() -> None:
    rows = []
    for sym, pair in [("BTC", "BTCUSDT"), ("ETH", "ETHUSDT"), ("SOL", "SOLUSDT")]:
        df = load(sym, pair)
        for split, (lo, hi) in SPLITS.items():
            bench = run(df, df["base"], lo, hi)
            rows.append({"sym": sym, "split": split, "variant": "BENCH",
                         "gk": "", "gT": "", "gs": "", **bench})
            for v2 in (False, True):
                for k, T, s in GRID:
                    r = run(df, throttled(df, k, T, s, v2), lo, hi)
                    r["d_sharpe"] = r["sharpe"] - bench["sharpe"]
                    r["fund_saved"] = bench["funding_paid"] - r["funding_paid"]
                    r["trend_lost"] = bench["price"] - r["price"]
                    r["churn_added"] = r["churn"] - bench["churn"]
                    r["net_delta"] = r["ret"] - bench["ret"]
                    rows.append({"sym": sym, "split": split,
                                 "variant": "V2" if v2 else "V1",
                                 "gk": k, "gT": T, "gs": s, **r})
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "results.csv", index=False)

    pd.set_option("display.width", 200)
    for split in SPLITS:
        print(f"\n================ {split} ================")
        for sym in ("BTC", "ETH", "SOL"):
            sub = out[(out.split == split) & (out.sym == sym)]
            b = sub[sub.variant == "BENCH"].iloc[0]
            print(f"\n-- {sym} BENCH: sharpe {b.sharpe:.3f} ret {b.ret:+.1%} "
                  f"dd {b.maxdd:.1%} mar {b.mar:.2f} funding {b.funding_paid:+.4f} ")
            for v in ("V1", "V2"):
                cells = sub[sub.variant == v]
                imp = (cells.d_sharpe > 0).mean()
                print(f"   {v}: cells improving sharpe {imp:.0%} | median dSharpe "
                      f"{cells.d_sharpe.median():+.3f} | median fund_saved "
                      f"{cells.fund_saved.median():+.4f} | median trend_lost "
                      f"{cells.trend_lost.median():+.4f} | median net_delta "
                      f"{cells.net_delta.median():+.4f}")
                for _, c in cells.iterrows():
                    print(f"     k={c.gk} T={c.gT:.0%} s={c.gs}: sh {c.sharpe:.3f} "
                          f"(d{c.d_sharpe:+.3f}) ret {c.ret:+.1%} dd {c.maxdd:.1%} "
                          f"mar {c.mar:.2f} | saved {c.fund_saved:+.4f} lost "
                          f"{c.trend_lost:+.4f} churn+ {c.churn_added:+.4f} "
                          f"net {c.net_delta:+.4f}")


if __name__ == "__main__":
    main()
