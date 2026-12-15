"""Trend-overlay FUNDING-ADJUSTED re-run — PM/Quant, 2026-07-03 (#014, ETH-perp path).

The overlay was research-validated on SPOT (funding=0). User chose ETH-perp 1x deploy.
Make-or-break: does the edge (Sharpe/DD) SURVIVE REAL funding cost on perp?

Uses REAL funding history (Data-fetched):
  - binance-perp ETHUSDT: per-8H rate, 2019-11 -> 2026-07 (full backtest horizon; matches binance price data).
  - hyperliquid ETH: per-HOUR rate, 2023-05 -> now (deploy-target venue; sub-period cross-check).

Convention: funding rate > 0 => LONGS PAY. A long position pays sum(rate) over the periods held that day.
  net long daily return = price_return - daily_funding.  Flat pays nothing.

Benchmarks (the honest comparison set):
  SPOT-HOLD    : always long, funding=0                      (research benchmark)
  PERP-HOLD    : always long, pays funding EVERY day          (fair benchmark IF alt is holding the perp)
  OVERLAY-SPOT : long/flat, funding=0                         (the validated research number)
  OVERLAY-PERP : long/flat, pays funding on long days ONLY    (the actual deploy on ETH-perp)

Key: overlay is long ~52% of days => vs PERP-HOLD it pays LESS funding (funding HELPS it relatively);
vs SPOT-HOLD it pays a funding premium the spot-holder avoids.

Run: .venv/bin/python research/trend_overlay_funding_test.py
"""
import glob
import numpy as np
import pandas as pd

FEE = 0.00045  # taker per switch


def load_daily(sym: str) -> pd.Series:
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="ms")
    d = df.set_index("date").resample("1D").agg(close=("close", "last")).dropna()
    return d["close"]


def load_daily_funding(source: str, sym: str, index: pd.DatetimeIndex) -> pd.Series:
    """Sum funding rate per UTC day, aligned to `index` (missing days => 0 funding)."""
    fs = sorted(glob.glob(f"data_store/funding/{source}/{sym}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["day"] = pd.to_datetime(df["ts"], unit="ms").dt.floor("D")
    daily = df.groupby("day")["rate"].sum()
    return daily.reindex(index).fillna(0.0)


def metrics(ret: pd.Series):
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    dd = (eq / eq.cummax() - 1).min()
    sharpe = ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0.0
    yrs = len(ret) / 365
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    return total, dd, sharpe, cagr


def run(sym_price: str, source: str, sym_fund: str, label: str, start=None, end=None):
    c = load_daily(sym_price)
    if start:
        c = c[c.index >= start]
    if end:
        c = c[c.index <= end]
    r = c.pct_change().fillna(0)
    sma = c.rolling(200).mean()
    pos = (c > sma).shift(1).fillna(0).astype(float)             # no look-ahead
    switch = pos.diff().abs().fillna(0)
    fund = load_daily_funding(source, sym_fund, c.index)         # daily funding (long pays if >0)

    inmkt = float(pos.mean())
    ann_fund_long = fund[pos > 0].mean() * 365 * 100             # realized annualized funding WHILE LONG
    print(f"\n===== {label}: {sym_price} {c.index[0].date()}->{c.index[-1].date()} "
          f"n={len(c)}d inMkt={inmkt:.0%} | funding-while-long ~{ann_fund_long:+.1f}%/yr (realized) =====")

    series = {
        "SPOT-HOLD    ": r,
        "PERP-HOLD    ": r - fund,
        "OVERLAY-SPOT ": pos * r - switch * FEE,
        "OVERLAY-PERP ": pos * (r - fund) - switch * FEE,
    }
    for name, ret in series.items():
        t, dd, sh, cg = metrics(ret)
        print(f"  {name} ret={t:+9.1%} maxDD={dd:6.1%} Sharpe={sh:.3f} CAGR={cg:+.1%}")


if __name__ == "__main__":
    # FULL horizon on binance-perp funding (matches binance price series)
    run("ETH", "binance", "ETHUSDT", "FULL / binance-perp funding")
    run("BTC", "binance", "BTCUSDT", "FULL / binance-perp funding (ref)")
    # Deploy-target cross-check: HL funding, 2023-05+ only
    hl_start = pd.Timestamp("2023-05-12")
    run("ETH", "hyperliquid", "ETH", "DEPLOY-SUBPERIOD / HL funding 2023-05+", start=hl_start)
    run("BTC", "hyperliquid", "BTC", "DEPLOY-SUBPERIOD / HL funding 2023-05+ (ref)", start=hl_start)
