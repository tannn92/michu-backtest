"""Wuyx-state test — faithful re-implementation của Pine "Wuyx v2" (xem PREREG.txt, frozen).

Logic Pine (noTails=true): state UP khi nến tăng có open&close đều trên EMA27 VÀ EMA89;
state DOWN khi nến giảm có open&close đều dưới cả hai; else giữ nguyên (hysteresis).
Run: PYTHONPATH=. .venv/bin/python research/wuyx-state-2026-08/wuyx_test.py
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402  (phase helpers)

COST = 6.5e-4
PPY = {"1d": 365, "4h": 365 * 6, "1h": 365 * 24}
OUT = os.path.dirname(os.path.abspath(__file__))


def load(sym: str, tf: str) -> pd.DataFrame:
    files = sorted(glob.glob(f"data_store/binance/{sym}/{tf}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files]).drop_duplicates("ts")
    df.index = pd.to_datetime(df["ts"], unit="ms")
    return df.sort_index().loc["2020-01-01":]


def wuyx_state(df: pd.DataFrame) -> pd.Series:
    e27 = df["close"].ewm(span=27, adjust=False).mean()
    e89 = df["close"].ewm(span=89, adjust=False).mean()
    o, c = df["open"], df["close"]
    up = (o > e27) & (c > e27) & (c > o) & (o > e89) & (c > e89)
    dn = (o < e27) & (c < e27) & (c < o) & (o < e89) & (c < e89)
    st = pd.Series(np.nan, index=df.index)
    st[up] = 1.0
    st[dn] = 0.0
    return st.ffill()  # NaN đầu chuỗi = flat (khai báo trong PREREG)


def sma_state(df: pd.DataFrame) -> pd.Series:
    sma = df["close"].rolling(200, min_periods=200).mean()
    return (df["close"] > sma).astype(float).where(sma.notna())


def run(state: pd.Series, ret: pd.Series, mode: str, ppy: int) -> dict:
    if mode == "LF":
        pos = state
    elif mode == "LS":
        pos = state * 2 - 1
    else:  # SF
        pos = -(1 - state)
    pos = pos.shift(1).fillna(0.0)
    turn = pos.diff().abs().fillna(0.0)
    pnl = pos * ret - turn * COST
    eq = (1 + pnl).cumprod()
    sd = pnl.std()
    yrs = len(pnl) / ppy
    d = dict(
        sharpe=float(pnl.mean() / sd * np.sqrt(ppy)) if sd > 0 else 0.0,
        ret=float(eq.iloc[-1] - 1),
        cagr=float(eq.iloc[-1] ** (1 / yrs) - 1) if yrs > 0 else np.nan,
        dd=float((eq / eq.cummax() - 1).min()),
        sw_yr=float((turn > 0).sum() / yrs),
    )
    h1 = pnl.loc[:"2023-12-31"]
    h2 = pnl.loc["2024-01-01":]
    d["sh_2023"] = float(h1.mean() / h1.std() * np.sqrt(ppy)) if h1.std() > 0 else 0.0
    d["sh_2024"] = float(h2.mean() / h2.std() * np.sqrt(ppy)) if h2.std() > 0 else 0.0
    d["pnl"] = pnl
    return d


def main():
    rows = []
    btc_daily_close = load("BTC", "1d")["close"]
    hb = al.halving_band(btc_daily_close.index)
    bs = al.btc_state(btc_daily_close)
    for sym in ("BTC", "ETH"):
        for tf in ("1d", "4h", "1h"):
            df = load(sym, tf)
            ret = df["close"].pct_change()
            states = {"wuyx": wuyx_state(df), "sma200": sma_state(df)}
            hold = run(pd.Series(1.0, index=df.index), ret, "LF", PPY[tf])
            print(f"\n===== {sym} {tf}  ({df.index[0].date()}→{df.index[-1].date()}) | "
                  f"HOLD ret {hold['ret']:+.0%} Sh {hold['sharpe']:.2f} DD {hold['dd']:.0%}")
            for name, st in states.items():
                for mode in ("LF", "LS", "SF"):
                    r = run(st, ret, mode, PPY[tf])
                    rows.append(dict(sym=sym, tf=tf, state=name, mode=mode,
                                     **{k: round(v, 4) if isinstance(v, float) else v
                                        for k, v in r.items() if k != "pnl"}))
                    print(f"  {name:7s} {mode}: ret {r['ret']:+8.0%}  Sh {r['sharpe']:+5.2f} "
                          f" DD {r['dd']:6.0%}  sw/yr {r['sw_yr']:5.1f}  "
                          f"[20-23 {r['sh_2023']:+.2f} | 24+ {r['sh_2024']:+.2f}]")
                    # phase-breakdown cho |Sharpe|>=0.7 (luật G2c), chỉ daily cho gọn log
                    if abs(r["sharpe"]) >= 0.7 and tf == "1d":
                        daily = r["pnl"]
                        for lab, sc in (("halving", hb), ("btc_state", bs)):
                            stats = al.phase_stats(daily, sc.reindex(daily.index))
                            line = " ".join(f"{row.phase}:{row.sharpe:+.1f}"
                                            for row in stats.itertuples())
                            print(f"           phase[{lab}]: {line}")
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "results.csv"), index=False)
    print("\nDONE ->", os.path.join(OUT, "results.csv"))


if __name__ == "__main__":
    main()
