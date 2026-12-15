"""QA INDEPENDENT funding-adjusted overlay verify (#014 ETH-perp venue). Own daily+funding
alignment (groupby day-bucket via ts//86.4M, not pandas resample/floor). Verifies sign,
magnitude, and the framing gap OVERLAY-SPOT vs OVERLAY-PERP (the real funding cost).
Run: PYTHONPATH=. .venv/bin/python <this>
"""
import glob
import numpy as np
import pandas as pd

FEE = 0.00045


def daily_close(sym):
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    df = pd.concat([pd.read_parquet(f, columns=["ts", "close"]) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["day"] = df["ts"] // 86_400_000
    last = df.groupby("day")["close"].last()
    return pd.Series(last.values, index=pd.to_datetime(last.index * 86_400_000, unit="ms"), name="close")


def daily_funding(source, sym, index):
    fs = sorted(glob.glob(f"data_store/funding/{source}/{sym}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["day"] = df["ts"] // 86_400_000
    daily = df.groupby("day")["rate"].sum()
    s = pd.Series(daily.values, index=pd.to_datetime(daily.index * 86_400_000, unit="ms"))
    return s.reindex(index).fillna(0.0)


def mtr(ret):
    eq = (1 + ret).cumprod()
    return eq.iloc[-1] - 1, (eq / eq.cummax() - 1).min(), (ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0.0)


def run(label, price_sym, source, fund_sym, start=None):
    c = daily_close(price_sym)
    if start:
        c = c[c.index >= start]
    r = c.pct_change().fillna(0.0)
    sma = c.rolling(200).mean()
    pos = (c > sma).astype(float).shift(1).fillna(0.0)
    sw = pos.diff().abs().fillna(0.0)
    fund = daily_funding(source, fund_sym, c.index)
    fund_long_yr = fund[pos > 0].mean() * 365 * 100
    print(f"\n== {label}: {price_sym} {c.index[0].date()}->{c.index[-1].date()} n={len(c)} "
          f"inMkt={pos.mean():.0%} fund-while-long~{fund_long_yr:+.1f}%/yr uncond~{fund.mean()*365*100:+.1f}%/yr ==")
    S = {
        "SPOT-HOLD   ": r,
        "PERP-HOLD   ": r - fund,
        "OVERLAY-SPOT": pos * r - sw * FEE,
        "OVERLAY-PERP": pos * (r - fund) - sw * FEE,
    }
    res = {}
    for k, ret in S.items():
        t, dd, sh = mtr(ret)
        res[k] = sh
        print(f"   {k}  ret={t:+9.1%} DD={dd:6.1%} Sharpe={sh:.3f}")
    print(f"   >> funding cost to overlay = Sharpe {res['OVERLAY-SPOT']:.3f}(spot) - "
          f"{res['OVERLAY-PERP']:.3f}(perp) = {res['OVERLAY-SPOT']-res['OVERLAY-PERP']:.3f}")


if __name__ == "__main__":
    run("FULL binance-perp funding", "ETH", "binance", "ETHUSDT")
    run("FULL binance-perp (BTC ref)", "BTC", "binance", "BTCUSDT")
    run("HL DEPLOY-VENUE 2023-05+", "ETH", "hyperliquid", "ETH", start=pd.Timestamp("2023-05-12"))
