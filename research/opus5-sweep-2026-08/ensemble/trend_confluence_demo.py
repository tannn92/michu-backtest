"""Trend-confluence demo (disclosed in ensemble-prereg.md — NOT a deploy campaign).

Question (user's intuition): does requiring 2-of-3 trend signals to agree beat the
single SMA200 filter that runs live? Components: C1 close>SMA200, C2 close>close[100]
(100d momentum), C3 EMA50>EMA200. Long/flat, daily, BTC+ETH, costs on flips.
Expected honest outcome: components are highly correlated (all trend), so gains if any
should be small — this demo measures exactly how correlated and how small.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore

COST = 6.5e-4  # 4.5bps taker + 2bps slip, per side
SPLIT = "2024-01-01"


def signals(close: pd.Series) -> pd.DataFrame:
    c1 = (close > close.rolling(200).mean()).astype(int)
    c2 = (close > close.shift(100)).astype(int)
    c3 = (close.ewm(span=50).mean() > close.ewm(span=200).mean()).astype(int)
    return pd.DataFrame({"sma200": c1, "mom100": c2, "ema_cross": c3}).dropna()


def run(pos: pd.Series, ret: pd.Series) -> dict:
    pos = pos.shift(1).fillna(0)          # act on next bar — no lookahead
    flips = pos.diff().abs().fillna(0)
    pnl = pos * ret - flips * COST
    out = {}
    for label, sl in (("full", slice(None, None)),
                      ("train", slice(None, SPLIT)), ("test", slice(SPLIT, None))):
        p = pnl.loc[sl]
        sd = p.std()
        eq = (1 + p).cumprod()
        dd = (eq / eq.cummax() - 1).min()
        out[label] = {"sharpe": float(p.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
                      "ret": float(eq.iloc[-1] - 1), "maxdd": float(dd),
                      "flips_yr": float(flips.loc[sl].sum() / max(len(p), 1) * 365)}
    return out


def main() -> None:
    ps = ParquetStore("data_store")
    for sym in ("BTC", "ETH"):
        df = ps.read("binance", sym, "1d")
        close = pd.Series(df["close"].values,
                          index=pd.to_datetime(df["ts"], unit="ms")).iloc[:-1]
        sig = signals(close)
        ret = close.pct_change().reindex(sig.index)
        corr = sig.corr()
        print(f"\n=== {sym} === rows {len(sig)}  signal-state correlations:")
        print(corr.round(3).to_string())
        votes = sig.sum(axis=1)
        variants = {
            "sma200 alone (live)": sig["sma200"],
            "1-of-3 (any)": (votes >= 1).astype(int),
            "2-of-3 (confluence)": (votes >= 2).astype(int),
            "3-of-3 (strict)": (votes >= 3).astype(int),
            "hold": pd.Series(1, index=sig.index),
        }
        print(f"{'variant':22s} {'TEST shrp':>9s} {'TEST ret':>9s} {'TEST dd':>8s} "
              f"{'TRAIN shrp':>10s} {'flips/yr':>8s}")
        for name, pos in variants.items():
            r = run(pos, ret)
            print(f"{name:22s} {r['test']['sharpe']:9.2f} {r['test']['ret']:8.1%} "
                  f"{r['test']['maxdd']:7.1%} {r['train']['sharpe']:10.2f} "
                  f"{r['full']['flips_yr']:8.1f}")


if __name__ == "__main__":
    main()
