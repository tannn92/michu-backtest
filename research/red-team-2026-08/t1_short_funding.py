"""RED-TEAM T1 — audit "SHORT là máy đốt tiền ở mọi nơi" (PREREG-T1.txt, frozen).

Re-analysis của research/wuyx-state-2026-08 + research/trend_overlay_short_test.py:
  (a) phí có thật sự phạt SF không? (đo bps/năm)
  (b) funding NHẬN được bởi short (bỏ qua ở bản gốc) đổi gì?
  (c) full-sample net-bull có che một công cụ pha-gấu không?

Run: PYTHONPATH=. .venv/bin/python research/red-team-2026-08/t1_short_funding.py
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

COST = 6.5e-4
OUT = os.path.dirname(os.path.abspath(__file__))
LO, HI = "2020-01-01", "2026-07-03"   # cửa sổ chung (funding Binance hết 2026-07-03)


# ---------------------------------------------------------------- data
def load_px(sym: str) -> pd.DataFrame:
    files = sorted(glob.glob(f"data_store/binance/{sym}/1d/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files]).drop_duplicates("ts")
    df.index = pd.to_datetime(df["ts"], unit="ms")
    return df.sort_index()


def load_fund_daily(store: str, sym: str) -> pd.Series:
    files = sorted(glob.glob(f"data_store/funding/{store}/{sym}/*.parquet"))
    if not files:
        return pd.Series(dtype=float)
    df = pd.concat([pd.read_parquet(f) for f in files]).drop_duplicates("ts").sort_values("ts")
    s = pd.Series(df["rate"].to_numpy(float), index=pd.to_datetime(df["ts"], unit="ms"))
    return s.groupby(s.index.floor("D")).sum()


# ---------------------------------------------------------------- states (copy nguyên bản gốc)
def wuyx_state(df: pd.DataFrame) -> pd.Series:
    e27 = df["close"].ewm(span=27, adjust=False).mean()
    e89 = df["close"].ewm(span=89, adjust=False).mean()
    o, c = df["open"], df["close"]
    up = (o > e27) & (c > e27) & (c > o) & (o > e89) & (c > e89)
    dn = (o < e27) & (c < e27) & (c < o) & (o < e89) & (c < e89)
    st = pd.Series(np.nan, index=df.index)
    st[up] = 1.0
    st[dn] = 0.0
    return st.ffill()


def sma_state(df: pd.DataFrame) -> pd.Series:
    sma = df["close"].rolling(200, min_periods=200).mean()
    return (df["close"] > sma).astype(float).where(sma.notna())


def positions(state: pd.Series, mode: str) -> pd.Series:
    if mode == "HOLD":
        pos = pd.Series(1.0, index=state.index)
    elif mode == "LF":
        pos = state
    elif mode == "LS":
        pos = state * 2 - 1
    else:  # SF
        pos = -(1 - state)
    return pos.shift(1).fillna(0.0)


def book(pos: pd.Series, ret: pd.Series, fund: pd.Series, use_fund: bool):
    turn = pos.diff().abs().fillna(pos.abs())
    price = pos * ret
    f = fund.reindex(pos.index).fillna(0.0)
    fpnl = -(pos * f) if use_fund else pd.Series(0.0, index=pos.index)
    return price + fpnl - turn * COST, turn, price, fpnl


def mstats(pnl: pd.Series, turn: pd.Series, fpnl: pd.Series, ppy: int = 365) -> dict:
    p = pnl.dropna()
    eq = (1 + p).cumprod()
    yrs = len(p) / ppy
    sd = p.std()
    return dict(
        sharpe=float(p.mean() / sd * np.sqrt(ppy)) if sd > 0 else 0.0,
        ret=float(eq.iloc[-1] - 1),
        cagr=float(eq.iloc[-1] ** (1 / yrs) - 1) if yrs > 0 else np.nan,
        dd=float((eq / eq.cummax() - 1).min()),
        sw_yr=float((turn > 0).sum() / yrs),
        cost_yr=float(turn.sum() * COST / yrs),
        fund_yr=float(fpnl.sum() / yrs),
        expo=float(pos_abs_mean(pnl.index)),
    )


_EXPO: dict = {}


def pos_abs_mean(idx) -> float:
    return _EXPO.get("cur", np.nan)


def main():
    rows = []
    phase_rows = []
    btc_px = load_px("BTC")
    hb_full = al.halving_band(btc_px.index)
    bs_full = al.btc_state(btc_px["close"])

    for sym, fsym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        df = load_px(sym).loc[LO:HI]
        ret = df["close"].pct_change()
        fund_bn = load_fund_daily("binance", fsym)
        fund_hl = load_fund_daily("hyperliquid", sym)
        cov = fund_bn.reindex(df.index).notna().mean()
        print(f"\n########## {sym}  {df.index[0].date()}→{df.index[-1].date()} "
              f"n={len(df)}d | funding-day coverage {cov:.1%} | "
              f"funding mean {fund_bn.reindex(df.index).mean()*365:+.2%}/yr (long pays)")

        states = {"sma200": sma_state(df), "wuyx": wuyx_state(df)}
        for stname, st in states.items():
            for mode in ("HOLD", "LF", "LS", "SF"):
                pos = positions(st, mode)
                _EXPO["cur"] = float(pos.abs().mean())
                for uf in (False, True):
                    pnl, turn, price, fpnl = book(pos, ret, fund_bn, uf)
                    m = mstats(pnl, turn, fpnl)
                    rows.append(dict(sym=sym, state=stname, mode=mode,
                                     funding="ON" if uf else "OFF",
                                     **{k: round(v, 5) for k, v in m.items()}))
                    tag = "fund" if uf else "nofd"
                    print(f"  {stname:7s} {mode:4s} [{tag}]: Sh {m['sharpe']:+6.3f}  "
                          f"CAGR {m['cagr']:+7.2%}  ret {m['ret']:+8.1%}  DD {m['dd']:6.1%}  "
                          f"expo {m['expo']:4.0%}  sw/yr {m['sw_yr']:4.1f}  "
                          f"cost {m['cost_yr']:+.2%}/yr  fund {m['fund_yr']:+.2%}/yr")

                # ---- phase breakdown cho LF và SF (funding ON), nhãn SHIFT-1 vs cùng ngày
                if mode in ("LF", "SF"):
                    pnl_f, *_ = book(pos, ret, fund_bn, True)
                    pnl_n, *_ = book(pos, ret, fund_bn, False)
                    for lab, sc in (("btc_state", bs_full), ("halving", hb_full)):
                        for shifted in (True, False):
                            lb = sc.shift(1) if shifted else sc
                            lb = lb.reindex(pnl_f.index)
                            for series, fl in (("fund", pnl_f), ("nofd", pnl_n)):
                                stt = al.phase_stats(fl, lb)
                                for r in stt.itertuples():
                                    phase_rows.append(dict(
                                        sym=sym, state=stname, mode=mode, scheme=lab,
                                        label_shift=int(shifted), funding=series,
                                        phase=r.phase, n=r.n, sharpe=r.sharpe, ann=r.ann))

        # HL funding cross-check (không phải look — đối chứng venue)
        if len(fund_hl):
            j = fund_hl.reindex(df.index).dropna()
            if len(j) > 200:
                sub = df.loc[j.index[0]:]
                r2 = sub["close"].pct_change()
                st2 = sma_state(df).reindex(sub.index)
                for mode in ("LF", "SF"):
                    pos2 = positions(st2, mode)
                    a, _, _, fa = book(pos2, r2, fund_bn, True)
                    b, _, _, fb = book(pos2, r2, fund_hl, True)
                    ya = len(a) / 365
                    print(f"  [HL-xcheck {mode}] {j.index[0].date()}+ : "
                          f"binance-fund Sh {a.dropna().mean()/a.dropna().std()*np.sqrt(365):+.3f} "
                          f"(fund {fa.sum()/ya:+.2%}/yr) | "
                          f"HL-fund Sh {b.dropna().mean()/b.dropna().std()*np.sqrt(365):+.3f} "
                          f"(fund {fb.sum()/ya:+.2%}/yr)")

    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, "t1_results.csv"), index=False)
    P = pd.DataFrame(phase_rows)
    P.to_csv(os.path.join(OUT, "t1_phase.csv"), index=False)

    # ---------------- bảng quyết định ----------------
    print("\n\n================ T1 DECISION TABLES ================")
    print("\n[A] Phí có phải biến phân biệt LF vs SF không? (cost %/yr)")
    for _, r in R[(R.funding == "OFF") & (R["mode"].isin(["LF", "SF"]))].iterrows():
        print(f"  {r['sym']} {r['state']:7s} {r['mode']}: sw/yr {r.sw_yr:4.1f}  "
              f"cost {r.cost_yr:+.3%}/yr  (Sharpe {r.sharpe:+.3f})")

    print("\n[B] Funding thay đổi headline bao nhiêu? (ΔSharpe = ON − OFF)")
    piv = R.pivot_table(index=["sym", "state", "mode"], columns="funding",
                        values=["sharpe", "cagr"])
    for k, r in piv.iterrows():
        d_sh = r[("sharpe", "ON")] - r[("sharpe", "OFF")]
        d_cg = r[("cagr", "ON")] - r[("cagr", "OFF")]
        print(f"  {k[0]} {k[1]:7s} {k[2]:4s}: Sharpe {r[('sharpe','OFF')]:+.3f} → "
              f"{r[('sharpe','ON')]:+.3f} (Δ{d_sh:+.3f})   CAGR "
              f"{r[('cagr','OFF')]:+.2%} → {r[('cagr','ON')]:+.2%} (Δ{d_cg:+.2%})")

    print("\n[C] Ô GẤU khai trước (SF vs LF, funding ON, nhãn SHIFT-1)")
    sel = P[(P.label_shift == 1) & (P.funding == "fund") & (P.state == "sma200")]
    for scheme in ("btc_state", "halving"):
        for ph in sorted(sel[sel.scheme == scheme].phase.unique()):
            line = []
            for sym in ("BTC", "ETH"):
                for mode in ("LF", "SF"):
                    q = sel[(sel.scheme == scheme) & (sel.phase == ph)
                            & (sel.sym == sym) & (sel["mode"] == mode)]
                    line.append(f"{sym}-{mode} {q.sharpe.iloc[0]:+.2f}(n{q.n.iloc[0]})"
                                if len(q) else f"{sym}-{mode} --")
            print(f"  {scheme:9s} {ph:12s}: " + "  ".join(line))

    print("\n[D] Rò rỉ nhãn cùng-ngày (btc_state, SF, funding ON): shift1 vs same-day")
    for sym in ("BTC", "ETH"):
        for ph in ("down", "side", "up"):
            a = P[(P.sym == sym) & (P.state == "sma200") & (P["mode"] == "SF")
                  & (P.scheme == "btc_state") & (P.phase == ph) & (P.funding == "fund")]
            s1 = a[a.label_shift == 1].sharpe
            s0 = a[a.label_shift == 0].sharpe
            if len(s1) and len(s0):
                print(f"  {sym} SF {ph:5s}: shift1 {s1.iloc[0]:+.2f}  same-day "
                      f"{s0.iloc[0]:+.2f}  (leak {s0.iloc[0]-s1.iloc[0]:+.2f})")
    print("\nDONE -> t1_results.csv, t1_phase.csv")


if __name__ == "__main__":
    main()
