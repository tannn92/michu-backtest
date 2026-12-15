"""Trend-overlay (context-as-filter) probe — PM/Quant, 2026-07-02.

Hypothesis: a mechanical trend/regime filter (SMA-N on daily close) used as a HOLDING OVERLAY
(long when close>SMA-N, else flat/cash) improves the RISK-ADJUSTED return of buy-and-hold on
BTC/ETH — primarily by cutting drawdown — and is EXECUTION-ROBUST (infrequent switches, market
orders, no maker-fill dependence). "context as filter": the regime read carries info even though
the entry pattern (Al Brooks/Volman/Wyckoff, all zero-info mechanized) does not.

NO-LOOK-AHEAD: position for day t uses cond at t-1 (decide on close t-1, apply return t).
Daily bars resampled from binance 1m (ETH 1d parquet only covers 2024+; 1m covers 2020-2026).
Run: .venv/bin/python research/trend_overlay_test.py
"""
import glob
import numpy as np
import pandas as pd

FEE = 0.00045  # taker per switch (conservative). Robustness: also stress at 0.001 (=0.1%).


def load_daily(sym: str) -> pd.Series:
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="ms")
    d = df.set_index("date").resample("1D").agg(close=("close", "last")).dropna()
    return d["close"]


def metrics(ret: pd.Series):
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    dd = (eq / eq.cummax() - 1).min()
    sharpe = ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0.0
    yrs = len(ret) / 365
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    return total, dd, sharpe, cagr


def overlay(close: pd.Series, cond: pd.Series, fee: float = FEE):
    r = close.pct_change().fillna(0)
    pos = cond.shift(1).fillna(0).astype(float)          # <-- no look-ahead
    switches = int((pos.diff().abs() > 0).sum())
    ret = pos * r - pos.diff().abs().fillna(0) * fee
    return ret, switches, float(pos.mean())


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        c = load_daily(sym)
        sma200 = c.rolling(200).mean()
        print(f"\n===== {sym} ({c.index[0].date()}→{c.index[-1].date()}, n={len(c)}d) =====")
        t, dd, sh, cg = metrics(c.pct_change().fillna(0))
        print(f"HOLD            ret={t:+8.1%} maxDD={dd:6.1%} Sharpe={sh:.2f} CAGR={cg:+.1%}")
        # PRIMARY (frozen): SMA200
        ret, sw, inm = overlay(c, c > sma200)
        t, dd, sh, cg = metrics(ret)
        print(f"OVERLAY SMA200  ret={t:+8.1%} maxDD={dd:6.1%} Sharpe={sh:.2f} CAGR={cg:+.1%} inMkt={inm:.0%} sw={sw}")
        # param robustness band
        for N in [100, 125, 150, 175, 225, 250]:
            ret, sw, inm = overlay(c, c > c.rolling(N).mean())
            t, dd, sh, cg = metrics(ret)
            print(f"   SMA{N:<3d}       ret={t:+8.1%} maxDD={dd:6.1%} Sharpe={sh:.2f} inMkt={inm:.0%}")
        # slippage stress on PRIMARY
        ret, sw, inm = overlay(c, c > sma200, fee=0.001)
        t, dd, sh, cg = metrics(ret)
        print(f"OVERLAY SMA200 @0.1%/sw  ret={t:+8.1%} maxDD={dd:6.1%} Sharpe={sh:.2f}")
