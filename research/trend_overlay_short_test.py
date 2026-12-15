"""Does adding a SHORT leg to the SMA200 trend overlay help? — PM/Quant 2026-07-03.

User Q: "downtrend thì short luôn? model không có short à?" The validated overlay is LONG/FLAT
(long when close>SMA200 else cash). Test whether shorting the downtrend adds or destroys value.

Variants (daily, binance 1m->1d, no-look-ahead pos=cond.shift(1)):
  HOLD          : always long (benchmark)
  LONG/FLAT     : +1 if close>SMA200 else 0        (the VALIDATED overlay)
  LONG/SHORT    : +1 if close>SMA200 else -1        (trend-follow both directions)
  SHORT/FLAT    : -1 if close<SMA200 else 0         (short-only-in-downtrend = "short the downtrend")

Reports Sharpe / maxDD / total-return / CAGR + trade count. Fees on every position change.
Run: .venv/bin/python research/trend_overlay_short_test.py
"""
import glob
import numpy as np
import pandas as pd

FEE = 0.00045


def load_daily(sym):
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["d"] = pd.to_datetime(df["ts"], unit="ms")
    return df.set_index("d").resample("1D").agg(close=("close", "last")).dropna()["close"]


def metrics(ret):
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    dd = (eq / eq.cummax() - 1).min()
    sh = ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0.0
    cagr = eq.iloc[-1] ** (365 / len(ret)) - 1
    return total, dd, sh, cagr


def run(pos_raw, r, label, out):
    pos = pos_raw.shift(1).fillna(0).astype(float)          # no look-ahead
    switches = int((pos.diff().abs() > 0).sum())
    ret = pos * r - pos.diff().abs().fillna(0) * FEE
    t, dd, sh, cg = metrics(ret)
    out.append((label, t, dd, sh, cg, switches))


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        c = load_daily(sym)
        r = c.pct_change().fillna(0)
        sma = c.rolling(200).mean()
        above = c > sma
        out = []
        run(pd.Series(1.0, index=c.index), r, "HOLD (always long)", out)
        run(above.astype(float), r, "LONG/FLAT  (validated)", out)
        run(above.astype(float) * 2 - 1, r, "LONG/SHORT (both dirs)", out)   # True->+1 False->-1
        run(-(~above).astype(float), r, "SHORT/FLAT (short downtrend)", out)
        inmkt_frac = float(above.mean())
        print(f"\n===== {sym}  ({c.index[0].date()}->{c.index[-1].date()}, n={len(c)}d, "
              f"time-above-SMA200={inmkt_frac:.0%}) =====")
        print(f"  {'variant':<30} {'ret':>10} {'maxDD':>8} {'Sharpe':>7} {'CAGR':>8} {'switch':>7}")
        for label, t, dd, sh, cg, sw in out:
            print(f"  {label:<30} {t:>+9.1%} {dd:>7.1%} {sh:>7.2f} {cg:>+7.1%} {sw:>7d}")
