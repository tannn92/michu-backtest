"""QA INDEPENDENT honesty-gate for the trend-overlay (context-as-filter) candidate.
2nd implementation, own data-load/resample/overlay/metrics + OOS split (PM script lacks it)
+ a shift-sensitivity LOOK-AHEAD probe. Does NOT import PM's script.
Run: PYTHONPATH=. .venv/bin/python <this>
"""
import glob
import numpy as np
import pandas as pd

FEE = 0.00045  # taker/switch baseline


def daily_close(sym):
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    df = pd.concat([pd.read_parquet(f, columns=["ts", "close"]) for f in fs])
    df = df.drop_duplicates("ts").sort_values("ts")
    df["day"] = (df["ts"] // 86_400_000)  # integer day bucket (independent of pandas resample)
    # last close of each UTC day
    last = df.groupby("day")["close"].last()
    idx = pd.to_datetime(last.index * 86_400_000, unit="ms")
    return pd.Series(last.values, index=idx, name="close")


def mtr(ret):
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    dd = (eq / eq.cummax() - 1).min()
    sh = ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0.0
    return total, dd, sh


def run_overlay(close, N, fee=FEE, shift=1):
    r = close.pct_change().fillna(0.0)
    sma = close.rolling(N).mean()
    cond = (close > sma).astype(float)
    pos = cond.shift(shift).fillna(0.0)           # shift=1 => no look-ahead
    sw = int((pos.diff().abs() > 0).sum())
    ret = pos * r - pos.diff().abs().fillna(0.0) * fee
    return ret, sw, float(pos.mean())


def show(tag, ret):
    t, dd, sh = mtr(ret)
    return f"{tag:22} ret={t:+9.1%} maxDD={dd:6.1%} Sharpe={sh:.2f}"


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        c = daily_close(sym)
        print(f"\n===== {sym} ({c.index[0].date()}→{c.index[-1].date()}, n={len(c)}d) =====")
        holdret = c.pct_change().fillna(0.0)
        print(show("HOLD", holdret))
        ret, sw, inm = run_overlay(c, 200)
        print(show("OVERLAY SMA200", ret) + f"  inMkt={inm:.0%} sw={sw}")
        # --- LOOK-AHEAD probe: shift 0 (cheat) / 1 (correct) / 2 (extra-lag) ---
        print("  [look-ahead probe] shift0=cheat should be BEST; correct=shift1")
        for s in (0, 1, 2):
            ret, sw, inm = run_overlay(c, 200, shift=s)
            print("   " + show(f"SMA200 shift{s}", ret))
        # --- param band ---
        print("  [param band]")
        for N in (100, 125, 150, 175, 200, 225, 250):
            ret, sw, inm = run_overlay(c, N)
            print("   " + show(f"SMA{N}", ret) + f" inMkt={inm:.0%}")
        # --- OOS split 2020-2023 / 2023-2026 (compute SMA on FULL series, slice returns) ---
        print("  [OOS halves — SMA200, no look-ahead]")
        for lo, hi in [("2020-01-01", "2023-01-01"), ("2023-01-01", "2026-07-03")]:
            r = c.pct_change().fillna(0.0)
            sma = c.rolling(200).mean()
            pos = (c > sma).astype(float).shift(1).fillna(0.0)
            oret = pos * r - pos.diff().abs().fillna(0.0) * FEE
            m = (c.index >= lo) & (c.index < hi)
            th, ddh, shh = mtr(holdret[m])
            to, ddo, sho = mtr(oret[m])
            print(f"   {lo[:7]}..{hi[:7]}  HOLD dd={ddh:6.1%} Sh={shh:5.2f} | OVL dd={ddo:6.1%} Sh={sho:5.2f}"
                  f"  ddBetter={ddo>ddh} shBetter={sho>=shh}")
        # --- slippage stress 0.1%/switch ---
        ret, sw, inm = run_overlay(c, 200, fee=0.001)
        print("  " + show("SMA200 @0.1%/sw", ret))
