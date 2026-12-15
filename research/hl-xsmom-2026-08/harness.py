"""hl-xsmom — XS momentum trên universe HL-native, sổ CÓ funding-pnl (PREREG.txt frozen).

Ghi chú khai báo (đọc cùng PREREG):
- PREREG header ghi "14 look" nhưng danh sách đóng băng liệt kê L1-L4 x 2 chiều = 8 look.
  Theo tiền lệ phase-lens: DANH SÁCH LIỆT KÊ là chuẩn (8 look); DSR vẫn dùng n_trials
  theo dòng đã ghi (14+1+268=283, phía bảo thủ).
- Coin age tính từ candle thật đầu tiên TRONG panel (panel mở 2023-02-26 → coin cũ bị
  left-censor, qua ngưỡng 120d từ ~2023-06; khai báo, ảnh hưởng chỉ vài tháng đầu FULL).
- hold=5 dùng offset 0 (alpha_lib canonical — PREREG không yêu cầu median-offset);
  offset-dispersion của look tốt nhất in ra như DIAGNOSTIC, không phải look.

Run: PYTHONPATH=. .venv/bin/python research/hl-xsmom-2026-08/harness.py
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

from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HL_SCR = "research/hl-native-panel-2026-08/scratch/hl_klines_1d"
BN_SCR = "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
FUND_DIR = "data_store/funding/hyperliquid"
COST = 6.5e-4
FULL = ("2023-05-01", "2099-01-01")
A = ("2023-05-01", "2024-12-31")
B = ("2025-01-01", "2099-01-01")
N_TRIALS = 283  # 14 + 1 (T2 peeked) + 268 sweep-wide, theo PREREG


# ---------------------------------------------------------------- data
def load_hl_panel():
    fields = {f: {} for f in ("close", "qvol")}
    col = {"close": 4, "qvol": 6}
    for p in sorted(glob.glob(os.path.join(HL_SCR, "*.json"))):
        coin = os.path.basename(p)[:-5]
        rows = json.load(open(p))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        idx = pd.to_datetime(a[:, 0], unit="ms")
        for f, c in col.items():
            fields[f][coin] = pd.Series(a[:, c], index=idx)
    return {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in fields.items()}


def load_fund_daily(coins):
    sums = {}
    for c in coins:
        parts = sorted(glob.glob(os.path.join(FUND_DIR, c, "*.parquet")))
        if not parts:
            continue
        df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        df = df.drop_duplicates("ts").sort_values("ts")
        s = pd.Series(df["rate"].to_numpy(float),
                      index=pd.to_datetime(df["ts"], unit="ms"))
        sums[c] = s.groupby(s.index.floor("D")).sum()
    return pd.DataFrame(sums)


def binance_names():
    return {os.path.basename(p)[:-5].replace("USDT", "")
            for p in glob.glob(os.path.join(BN_SCR, "*.json"))}


def build_base(panel, top_n=30, excl: pd.DataFrame | None = None):
    """Replica al.build_base với mask loại trừ tuỳ chọn (PIT-safe)."""
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    elig = hist_ok if excl is None else (hist_ok & ~excl)
    rank = adv.where(elig).rank(axis=1, ascending=False)
    member = (rank <= top_n) & ret.notna()
    mkt = ret.where(member).mean(axis=1)
    base = al.Base(ret=ret, member=member, mkt=mkt, mom_pnl=pd.Series(dtype=float))
    return base


# ---------------------------------------------------------------- book (H08 funding-aware)
def book_returns(alpha, base, fund_daily, hold=1, cost=COST, delay=1):
    member = base.member.reindex(columns=alpha.columns).fillna(False)
    a = alpha.where(member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(delay).fillna(0.0)
    ret = base.ret.reindex(columns=alpha.columns)
    price = (pos * ret).sum(axis=1)
    f = fund_daily.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fund = -(pos * f).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return price + fund - turnover * cost, turnover, price, fund


def sh(p, lo="1900", hi="2099"):
    x = p.loc[lo:hi].dropna()
    return float(x.mean() / x.std() * np.sqrt(365)) if len(x) > 50 and x.std() > 0 else np.nan


# ---------------------------------------------------------------- main
def main():
    panel = load_hl_panel()
    close = panel["close"]
    base = build_base(panel, 30)
    fund = load_fund_daily(list(close.columns))
    print(f"panel {close.shape[1]} coins x {close.shape[0]}d; funding matched "
          f"{fund.shape[1]} coins; members/day 2025+ ~"
          f"{base.member.sum(axis=1).loc['2025':].mean():.0f}", flush=True)

    looks = [("L1_mom7_h1", 7, 1), ("L4_mom7_h5", 7, 5),
             ("L2_mom14_h5", 14, 5), ("L3_mom30_h5", 30, 5)]
    rows, pnls = [], {}
    for name, F, H in looks:
        sig = close.pct_change(F, fill_method=None)
        for d, sgn in (("+", 1), ("-", -1)):
            net, to, price, fu = book_returns(sig * sgn, base, fund, hold=H)
            key = f"{name}{d}"
            pnls[key] = (net, to, price, fu)
            fl = net.loc[FULL[0]:]
            rows.append(dict(
                row_type="LOOK", name=name, direction=d, hold=H,
                sh_full=round(sh(net, *FULL), 3), sh_A=round(sh(net, *A), 3),
                sh_B=round(sh(net, *B), 3),
                ann_full=round(float((1 + fl.dropna()).prod() ** (365 / max(len(fl.dropna()), 1)) - 1), 4),
                dd_full=round(float(((1 + fl).cumprod() / (1 + fl).cumprod().cummax() - 1).min()), 3),
                turn_yr=round(float(to.loc[FULL[0]:].mean() * 365), 1),
                price_cum=round(float(price.loc[FULL[0]:].sum()), 4),
                fund_cum=round(float(fu.loc[FULL[0]:].sum()), 4)))
            print(rows[-1], flush=True)

    df = pd.DataFrame(rows)
    best = df.loc[df.sh_full.idxmax()]
    bname, bdir = best["name"], best["direction"]
    F = {"L1_mom7_h1": 7, "L4_mom7_h5": 7, "L2_mom14_h5": 14, "L3_mom30_h5": 30}[bname]
    H = int(best["hold"])
    sgn = 1 if bdir == "+" else -1
    sig = close.pct_change(F, fill_method=None) * sgn
    bnet, bto, bprice, bfund = pnls[f"{bname}{bdir}"]
    print(f"\nBEST look (full-sample): {bname}{bdir} sh_full={best.sh_full} "
          f"sh_B={best.sh_B}", flush=True)

    # ---------------- battery (không phải look) ----------------
    bat = []

    def rec(tag, val, note=""):
        bat.append(dict(row_type="ROBUST", name=tag, direction=bdir, hold=H,
                        sh_full=round(val, 3) if val == val else np.nan, note=note))
        print(f"  {tag:28s} sh {val:+.2f} {note}", flush=True)

    # (d) universe top-20 / top-50
    for tn in (20, 50):
        b2 = build_base(panel, tn)
        n2, *_ = book_returns(sig, b2, fund, hold=H)
        rec(f"univ_top{tn}", sh(n2, *FULL))
    # (e) loại coin tuổi < 120d
    age = close.notna().cumsum()
    b_age = build_base(panel, 30, excl=(age < 120))
    n_age, *_ = book_returns(sig, b_age, fund, hold=H)
    rec("excl_age_lt120", sh(n_age, *FULL), f"(B: {sh(n_age, *B):+.2f})")
    # loại coin HL-only
    hl_only = [c for c in close.columns if c not in binance_names()]
    excl_hlonly = pd.DataFrame(False, index=close.index, columns=close.columns)
    excl_hlonly[hl_only] = True
    b_hl = build_base(panel, 30, excl=excl_hlonly)
    n_hl, *_ = book_returns(sig, b_hl, fund, hold=H)
    rec("excl_hlonly", sh(n_hl, *FULL),
        f"({len(hl_only)} coin HL-only; B: {sh(n_hl, *B):+.2f})")
    # (b) crash-strip top-20 ngày
    fl = bnet.loc[FULL[0]:].dropna()
    strip = fl.drop(fl.nlargest(20).index)
    rec("crash_strip_top20", float(strip.mean() / strip.std() * np.sqrt(365)))
    # (c) cost x1.5 và delay +1d
    n_c, *_ = book_returns(sig, base, fund, hold=H, cost=COST * 1.5)
    rec("cost_x1.5", sh(n_c, *FULL), f"(B: {sh(n_c, *B):+.2f})")
    n_d, *_ = book_returns(sig, base, fund, hold=H, delay=2)
    rec("delay_+1d", sh(n_d, *FULL), f"(B: {sh(n_d, *B):+.2f})")
    # offset dispersion (diagnostic, h>1)
    if H > 1:
        offs = []
        for off in range(H):
            w_idx = pd.Series(np.arange(len(close)) % H == off, index=close.index)
            # dùng book_returns với hold qua mask thủ công: shift index để đổi phase
            sig_off = sig.copy()
            member = base.member
            a = sig_off.where(member)
            rk = a.rank(axis=1, pct=True)
            lm, sm = rk >= 2 / 3, (rk <= 1 / 3) & a.notna()
            nl = lm.sum(axis=1).replace(0, np.nan)
            ns = sm.sum(axis=1).replace(0, np.nan)
            w = (lm.astype(float).div(nl, axis=0) * 0.5
                 - sm.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
            w = w.where(w_idx, np.nan).ffill().fillna(0.0)
            pos = w.shift(1).fillna(0.0)
            price = (pos * base.ret).sum(axis=1)
            f2 = fund.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
            fu2 = -(pos * f2).sum(axis=1)
            to2 = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
            offs.append(sh(price + fu2 - to2 * COST, *FULL))
        rec("offset_median", float(np.median(offs)),
            f"(range [{min(offs):+.2f},{max(offs):+.2f}])")
    # phase-breakdown
    hb = al.halving_band(fl.index)
    bs = al.btc_state(close["BTC"]).reindex(fl.index)
    for lab, scheme in (("halving", hb), ("btc_state", bs)):
        st = al.phase_stats(fl, scheme)
        print(f"  phase[{lab}]: " + " ".join(f"{r.phase}:{r.sharpe:+.1f}"
                                             for r in st.itertuples()), flush=True)
    # DSR tham khảo
    trials = [s / np.sqrt(365) for s in df["sh_full"].dropna()]
    dsr = deflated_sharpe_ratio(list(fl), trials, n_trials=N_TRIALS)
    print(f"  DSR (n_trials={N_TRIALS}): {dsr.dsr:.3f}", flush=True)
    bat.append(dict(row_type="ROBUST", name="DSR", direction=bdir, hold=H,
                    sh_full=round(dsr.dsr, 3), note=f"n_trials={N_TRIALS}"))

    pd.concat([df, pd.DataFrame(bat)], ignore_index=True).to_csv(
        os.path.join(HERE, "results.csv"), index=False)
    print("\nDONE -> results.csv", flush=True)


if __name__ == "__main__":
    main()
