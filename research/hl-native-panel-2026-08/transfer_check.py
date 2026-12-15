"""Transfer-check T1-T4 trên panel HL-native (PREREG.txt frozen — không thêm câu hỏi).

Run: PYTHONPATH=. .venv/bin/python research/hl-native-panel-2026-08/transfer_check.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.join(HERE, "scratch", "hl_klines_1d")
COST = 6.5e-4
rows_out = []


def load_hl_panel():
    fields = {f: {} for f in ("open", "high", "low", "close", "qvol")}
    col = {"open": 1, "high": 2, "low": 3, "close": 4, "qvol": 6}
    for p in sorted(glob.glob(os.path.join(SCR, "*.json"))):
        coin = os.path.basename(p)[:-5]
        rows = json.load(open(p))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        idx = pd.to_datetime(a[:, 0], unit="ms")
        for f, c in col.items():
            fields[f][coin] = pd.Series(a[:, c], index=idx)
    return {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in fields.items()}


def load_binance(sym):
    files = sorted(glob.glob(f"data_store/binance/{sym}/1d/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files]).drop_duplicates("ts")
    df.index = pd.to_datetime(df["ts"], unit="ms")
    return df.sort_index()


def lf_stats(close, lo, hi, tag):
    sma = close.rolling(200, min_periods=200).mean()
    pos = (close > sma).astype(float).where(sma.notna()).shift(1).fillna(0.0)
    ret = close.pct_change()
    turn = pos.diff().abs().fillna(0.0)
    pnl = (pos * ret - turn * COST).loc[lo:hi]
    eq = (1 + pnl).cumprod()
    d = dict(tag=tag, sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(365)), 2),
             ret=round(float(eq.iloc[-1] - 1), 3),
             dd=round(float((eq / eq.cummax() - 1).min()), 3),
             sw_yr=round(float((turn.loc[lo:hi] > 0).sum() / (len(pnl) / 365)), 1))
    rows_out.append(d)
    return d, pnl


def sh(p):
    return round(float(p.mean() / p.std() * np.sqrt(365)), 2) if p.std() > 0 else 0.0


def main():
    panel = load_hl_panel()
    close, qvol = panel["close"], panel["qvol"]
    print(f"HL panel: {close.shape[1]} coins x {close.shape[0]} days "
          f"({close.index[0].date()} -> {close.index[-1].date()})")

    # ---- T1: franchise transfer (kỳ chung = kỳ HL có SMA200, per coin)
    print("\n== T1: SMA200 long/flat HL vs Binance (kỳ chung) ==")
    for coin, bsym in (("BTC", "BTC"), ("ETH", "ETH")):
        hl_c = close[coin].dropna()
        lo = str((hl_c.index[0] + pd.Timedelta(days=200)).date())
        hi = str(hl_c.index[-1].date())
        d_hl, _ = lf_stats(hl_c, lo, hi, f"T1_{coin}_HL")
        bn_c = load_binance(bsym)["close"]
        d_bn, _ = lf_stats(bn_c, lo, hi, f"T1_{coin}_Binance_sameperiod")
        print(f"  {coin} [{lo}..{hi}]: HL Sh {d_hl['sharpe']:+.2f} DD {d_hl['dd']:.0%} "
              f"sw/yr {d_hl['sw_yr']} | Binance Sh {d_bn['sharpe']:+.2f} "
              f"DD {d_bn['dd']:.0%} sw/yr {d_bn['sw_yr']}")

    # ---- Base XS (top-30, PIT) cho T2/T4
    base = al.build_base(panel, top_n=30)
    print(f"\nXS base: members/day ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")

    # ---- T2: mom7
    m_all, m_24 = sh(base.mom_pnl.dropna()), sh(base.mom_pnl.loc["2024-01-01":])
    rows_out.append(dict(tag="T2_mom7_full", sharpe=m_all))
    rows_out.append(dict(tag="T2_mom7_2024plus", sharpe=m_24))
    print(f"== T2: mom7 XS top-30 HL: full {m_all:+.2f} | 2024+ {m_24:+.2f} "
          f"(Binance ref ~+0.1) ==")

    # ---- T3: listing CAR [0,120]
    print("\n== T3: listing-drift CAR trên HL ==")
    ret = base.ret
    ew = ret.mean(axis=1)
    p0 = close.index[0] + pd.Timedelta(days=30)
    cars = []
    for coin in close.columns:
        s = close[coin].dropna()
        if len(s) < 121 or s.index[0] <= p0:
            continue  # coin có data từ đầu panel = không phải listing thật
        r = ret[coin].loc[s.index[0]:].iloc[:121] - ew.loc[s.index[0]:].iloc[:121]
        cars.append(float((1 + r.fillna(0)).prod() - 1))
    car_mean = float(np.mean(cars))
    car_med = float(np.median(cars))
    rows_out.append(dict(tag="T3_listing_CAR120", n=len(cars),
                         car_mean=round(car_mean, 4), car_median=round(car_med, 4)))
    print(f"  n={len(cars)} listings; CAR[0,120] excess-vs-EW: mean {car_mean:+.1%} "
          f"median {car_med:+.1%} (Binance ref −14.9%)")

    # ---- T4: clv10 weekly (hold 7)
    rng = (panel["high"] - panel["low"]).where((panel["high"] - panel["low"]) > 0)
    clv10 = ((panel["close"] - panel["low"]) / rng).rolling(10, min_periods=8).mean()
    pnl7, _ = al.ls_returns(clv10, base, hold=7)
    t4_all, t4_24 = sh(pnl7.dropna()), sh(pnl7.loc["2024-01-01":])
    rows_out.append(dict(tag="T4_clv10_wk_full", sharpe=t4_all))
    rows_out.append(dict(tag="T4_clv10_wk_2024plus", sharpe=t4_24))
    print(f"\n== T4: A1_clv10_wk trên HL: full {t4_all:+.2f} | 2024+ {t4_24:+.2f} "
          f"(Binance TEST ref +1.54; câu hỏi = CÙNG DẤU) ==")

    # ---- phase-breakdown cho số |Sharpe|>=0.7 (luật G2c)
    for tag, pnl in (("T4_clv10_wk", pnl7),):
        if abs(sh(pnl.dropna())) >= 0.7:
            hb = al.halving_band(pnl.index)
            bs = al.btc_state(close["BTC"])
            for lab, scheme in (("halving", hb), ("btc_state", bs.reindex(pnl.index))):
                st = al.phase_stats(pnl, scheme)
                print(f"  phase[{lab}] {tag}: " + " ".join(
                    f"{r.phase}:{r.sharpe:+.1f}" for r in st.itertuples()))

    pd.DataFrame(rows_out).to_csv(os.path.join(HERE, "results.csv"), index=False)
    print("\nDONE ->", os.path.join(HERE, "results.csv"))


if __name__ == "__main__":
    main()
