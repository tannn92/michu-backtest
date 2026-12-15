"""RED-TEAM T1 phần 2 — ô gấu khai trước (POOLED band) + cơ chế funding.

Trong phạm vi PREREG-T1 §"Ô GẤU khai trước (btc_state=down HOẶC band H18-24)":
band H18-24 gộp 2 chu kỳ = MỘT ô (phase_stats của lab tách theo @year nên phải gộp tay).
Thêm: phân rã funding theo state (cơ chế tại sao short thu được ít hơn kỳ vọng ngây thơ).

Run: PYTHONPATH=. .venv/bin/python research/red-team-2026-08/t1_bear_cells.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alpha_lib as al  # noqa: E402
from t1_short_funding import LO, HI, book, load_fund_daily, load_px, positions, sma_state, wuyx_state  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))


def sh(p):
    p = p.dropna()
    return float(p.mean() / p.std() * np.sqrt(365)) if len(p) > 5 and p.std() > 0 else np.nan


def ann(p):
    p = p.dropna()
    return float((1 + p).prod() ** (365 / len(p)) - 1) if len(p) else np.nan


def main():
    btc_px = load_px("BTC")
    hb = al.halving_band(btc_px.index)
    bs = al.btc_state(btc_px["close"])
    band = hb.str.split("@").str[0]           # gộp 2 chu kỳ: 'H18-24'
    rows = []

    print("=== [C-POOLED] Ô gấu khai trước, band GỘP 2 chu kỳ, funding ON, nhãn shift-1 ===")
    for sym, fsym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        df = load_px(sym).loc[LO:HI]
        ret = df["close"].pct_change()
        fund = load_fund_daily("binance", fsym)
        for stname, st in (("sma200", sma_state(df)), ("wuyx", wuyx_state(df))):
            for mode in ("LF", "SF"):
                pos = positions(st, mode)
                pnl, _, price, fpnl = book(pos, ret, fund, True)
                for scheme, lab in (("band", band.shift(1).reindex(pnl.index)),
                                    ("btc_state", bs.shift(1).reindex(pnl.index))):
                    for ph in sorted(set(lab.dropna())):
                        m = (lab == ph)
                        p = pnl[m]
                        if len(p) < 30:
                            continue
                        rows.append(dict(sym=sym, state=stname, mode=mode, scheme=scheme,
                                         phase=ph, n=len(p), sharpe=round(sh(p), 3),
                                         ann=round(ann(p), 4),
                                         fund_yr=round(float(fpnl[m].sum() / (len(p) / 365)), 4),
                                         expo=round(float(pos[m].abs().mean()), 3)))
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, "t1_bear_cells.csv"), index=False)

    for scheme in ("band", "btc_state"):
        d = R[(R.scheme == scheme) & (R.state == "sma200")]
        print(f"\n--- {scheme} (state=sma200) ---")
        for ph in sorted(d.phase.unique()):
            parts = []
            for sym in ("BTC", "ETH"):
                for mode in ("LF", "SF"):
                    q = d[(d.phase == ph) & (d.sym == sym) & (d["mode"] == mode)]
                    parts.append(f"{sym}-{mode} {q.sharpe.iloc[0]:+.2f}/{q.ann.iloc[0]:+.0%}"
                                 if len(q) else f"{sym}-{mode} --")
            n = int(d[d.phase == ph].n.iloc[0])
            print(f"  {ph:10s} n={n:4d}: " + "  ".join(parts))

    # ---- rule (i) check, đúng chữ của PREREG ----
    print("\n=== LUẬT (i) — kiểm từng điều kiện ===")
    for cell, scheme, ph in (("btc_state=down", "btc_state", "down"),
                             ("band H18-24", "band", "H18-24")):
        ok = True
        det = []
        for sym in ("BTC", "ETH"):
            sf = R[(R.scheme == scheme) & (R.phase == ph) & (R.sym == sym)
                   & (R["mode"] == "SF") & (R.state == "sma200")]
            lf = R[(R.scheme == scheme) & (R.phase == ph) & (R.sym == sym)
                   & (R["mode"] == "LF") & (R.state == "sma200")]
            s, l, n = sf.sharpe.iloc[0], lf.sharpe.iloc[0], int(sf.n.iloc[0])
            det.append(f"{sym}: SF {s:+.2f} (n{n}) / LF {l:+.2f}")
            ok &= (s >= 0.5) and (n >= 100) and (l <= 0)
        print(f"  {cell:16s}: {'  |  '.join(det)}  -> {'TRIGGER' if ok else 'không đạt'}")

    # ---- cơ chế: funding kiếm được khi ĐANG SHORT so với kỳ vọng ngây thơ ----
    print("\n=== CƠ CHẾ — funding theo state (tại sao short thu ÍT hơn kỳ vọng) ===")
    for sym, fsym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        df = load_px(sym).loc[LO:HI]
        fund = load_fund_daily("binance", fsym).reindex(df.index)
        st = sma_state(df).shift(1)               # state biết trước ngày ăn funding
        above, below = st == 1.0, st == 0.0
        f_all = fund.mean() * 365
        f_ab = fund[above].mean() * 365
        f_be = fund[below].mean() * 365
        naive = float(below.mean()) * f_all
        real = fund[below].sum() / (len(fund.dropna()) / 365)
        print(f"  {sym}: funding TB toàn mẫu {f_all:+.2%}/yr | khi TRÊN SMA200 {f_ab:+.2%}/yr "
              f"| khi DƯỚI SMA200 {f_be:+.2%}/yr  (tỉ lệ dưới {below.mean():.0%})")
        print(f"       short thu THỰC {real:+.2%}/yr vs kỳ vọng ngây thơ (expo×TB) "
              f"{naive:+.2%}/yr  => {real/naive:.0%} kỳ vọng")
        neg = (fund < 0)
        print(f"       ngày funding ÂM: toàn mẫu {neg.mean():.1%}, khi DƯỚI SMA200 "
              f"{neg[below].mean():.1%}, khi TRÊN {neg[above].mean():.1%}")

    # ---- LF leak (nhãn cùng ngày) để hoàn tất bảng D ----
    print("\n=== [D-bis] Rò rỉ nhãn cùng-ngày cho LONG/FLAT (btc_state, funding ON) ===")
    for sym, fsym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        df = load_px(sym).loc[LO:HI]
        ret = df["close"].pct_change()
        fund = load_fund_daily("binance", fsym)
        pos = positions(sma_state(df), "LF")
        pnl, *_ = book(pos, ret, fund, True)
        for ph in ("down", "side", "up"):
            s1 = sh(pnl[bs.shift(1).reindex(pnl.index) == ph])
            s0 = sh(pnl[bs.reindex(pnl.index) == ph])
            print(f"  {sym} LF {ph:5s}: shift1 {s1:+.2f}  same-day {s0:+.2f}  leak {s0-s1:+.2f}")
    print("\nDONE -> t1_bear_cells.csv")


if __name__ == "__main__":
    main()
