"""RED-TEAM T3 — audit hằng số 6.5 bps/side trên sổ HL (PREREG-T3.txt, frozen).

cost_side(coin) = 4.5 bps (taker HL, verified) + 0.5 x impact_spread(coin) [ctx local].
5 kịch bản C-A..C-E; re-run M7 (hl-xsmom mom14_h5+) và M8 (hl-universe-factors upfrac20 h5+)
với vector chi phí per-coin. KHÔNG sửa file campaign gốc (import qua importlib).

Run: PYTHONPATH=. .venv/bin/python research/red-team-2026-08/t3_cost_audit.py
"""
from __future__ import annotations

import glob
import importlib.util
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
CTX = "data_store/hl_forward/ctx/all/20260826.parquet"
L2_GLOB = "data_store/hl_forward/l2/*/20260826.parquet"
FEE_TAKER_BPS = 4.5     # live-execution-audit: 2 fill = 4.49992 / 4.49983 bps


def load_mod(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- cost model
def hl_spread_bps() -> pd.Series:
    d = pd.read_parquet(CTX)
    sp = (d["impact_ask"] - d["impact_bid"]) / d["mid_px"] * 1e4
    return sp.groupby(d["coin"]).median().sort_values()


def l2_topofbook_bps() -> pd.Series:
    out = {}
    for p in sorted(glob.glob(L2_GLOB)):
        d = pd.read_parquet(p)
        bid, ask = float(d["bid_px_0"].iloc[0]), float(d["ask_px_0"].iloc[0])
        out[str(d["coin"].iloc[0])] = (ask - bid) / ((ask + bid) / 2) * 1e4
    return pd.Series(out).sort_values()


def cost_vector(cols, spread: pd.Series, scenario: str) -> tuple[pd.Series, float, int]:
    """bps/side per coin theo kịch bản. Trả (vector, fallback_value, n_fallback_coins)."""
    sp = spread.reindex(cols)
    med = float(spread.median())
    n_fb = int(sp.isna().sum())
    sp = sp.fillna(med)
    if scenario == "C-A":
        v = pd.Series(6.5, index=cols)
    elif scenario == "C-B":
        v = FEE_TAKER_BPS + 0.5 * sp
    elif scenario == "C-D":
        v = pd.Series(FEE_TAKER_BPS, index=cols)
    elif scenario == "C-E":
        v = FEE_TAKER_BPS + sp
    else:
        raise ValueError(scenario)
    return v / 1e4, med, n_fb


# ---------------------------------------------------------------- vector-cost book
def book_vec(alpha, base, fund_daily, cost_vec: pd.Series, hold=1, member=None):
    """Bản sao book_returns của 2 harness gốc, CHỈ thay cost scalar -> vector per-coin."""
    mem = base.member if member is None else member
    mem = mem.reindex(columns=alpha.columns).fillna(False)
    a = alpha.where(mem)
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
    pos = w.shift(1).fillna(0.0)
    ret = base.ret.reindex(columns=alpha.columns)
    price = (pos * ret).sum(axis=1)
    f = fund_daily.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fund = -(pos * f).sum(axis=1)
    dturn = (pos - pos.shift(1).fillna(0.0)).abs()
    cv = cost_vec.reindex(alpha.columns).fillna(cost_vec.median())
    cost = dturn.mul(cv, axis=1).sum(axis=1)
    return price + fund - cost, dturn.sum(axis=1), price, fund, cost, dturn


def sh(p, lo="1900", hi="2099"):
    x = p.loc[lo:hi].dropna()
    return float(x.mean() / x.std() * np.sqrt(365)) if len(x) > 50 and x.std() > 0 else np.nan


def ann(p, lo="1900", hi="2099"):
    x = p.loc[lo:hi].dropna()
    return float((1 + x).prod() ** (365 / len(x)) - 1) if len(x) else np.nan


def main():
    spread = hl_spread_bps()
    tob = l2_topofbook_bps()
    print("=== MÔ HÌNH PHÍ HL ===")
    print(f"impact-spread (ctx 2026-08-26, 176 coin): p10 {spread.quantile(.1):.2f} "
          f"p25 {spread.quantile(.25):.2f} p50 {spread.median():.2f} "
          f"p75 {spread.quantile(.75):.2f} p90 {spread.quantile(.9):.2f} bps")
    print("  đối chiếu C1.3 hlctx: MAJORS 0.27 / MID 6.31 / TAIL 28.49 (p50 theo bucket)")
    print(f"  BTC {spread.get('BTC', np.nan):.3f}  ETH {spread.get('ETH', np.nan):.3f}  "
          f"SOL {spread.get('SOL', np.nan):.3f}")
    print("\n--- đối chứng top-of-book (l2 local, 13 coin, KHÔNG phải look) ---")
    print(f"  {'coin':9s} {'impact spr':>11s} {'top-of-book':>12s} {'tob/impact':>11s}")
    for c in tob.index:
        s = spread.get(c, np.nan)
        print(f"  {c:9s} {s:11.2f} {tob[c]:12.2f} "
              f"{(tob[c]/s if s and s == s and s > 0 else np.nan):11.2f}")

    rows = []
    scen_costs = {}

    # ================================================================ M7
    m7 = load_mod("research/hl-xsmom-2026-08/harness.py", "m7h")
    panel7 = m7.load_hl_panel()
    close7 = panel7["close"]
    base7 = m7.build_base(panel7, 30)
    fund7 = m7.load_fund_daily(list(close7.columns))
    sig7 = close7.pct_change(14, fill_method=None)
    print(f"\n=== M7 hl-xsmom L2_mom14_h5 '+' — panel {close7.shape[1]} coin ===")

    # ================================================================ M8
    m8 = load_mod("research/hl-universe-factors-2026-08/harness.py", "m8h")
    panel8 = m8.load_hl_panel()
    close8 = panel8["close"]
    base8 = m8.make_base(panel8, 30)
    f_sum, _ = m8.load_hl_funding_daily(list(close8.columns))
    f_sum = f_sum.reindex(index=base8.ret.index, columns=close8.columns)
    sig8 = m8.per_coin(base8.ret, lambda s: (s > 0).astype(float)
                       .rolling(20, min_periods=20).mean())
    print(f"=== M8 hl-universe-factors G3_upfrac20 h5 '+' — panel {close8.shape[1]} coin ===")

    specs = [("M7", sig7, base7, fund7, close7.columns, m7.FULL, m7.A, m7.B,
              ("FULL", "A(23-05..24-12)", "B(2025+)")),
             ("M8", sig8, base8, f_sum, close8.columns, m8.FULL, m8.TRAIN, m8.TEST,
              ("FULL", "TRAIN", "TEST(2025+)"))]

    for scen in ("C-A", "C-B", "C-D", "C-E"):
        for tag, sig, base, fund, cols, W_FULL, W1, W2, labels in specs:
            cv, med_fb, n_fb = cost_vector(cols, spread, scen)
            net, to, price, fu, cost, dturn = book_vec(sig, base, fund, cv, hold=5)
            fl = net.loc[W_FULL[0]:]
            # chi phí trung bình có trọng số turnover trên cửa sổ FULL và TEST
            dt = dturn.loc[W_FULL[0]:]
            cvv = cv.reindex(cols).fillna(cv.median())
            wmean_full = float((dt.mul(cvv, axis=1).sum().sum()) / max(dt.sum().sum(), 1e-12)) * 1e4
            dt2 = dturn.loc[W2[0]:W2[1]]
            wmean_test = float((dt2.mul(cvv, axis=1).sum().sum()) / max(dt2.sum().sum(), 1e-12)) * 1e4
            drag = float(cost.loc[W_FULL[0]:].sum() / (len(fl.dropna()) / 365))
            r = dict(alpha=tag, scenario=scen,
                     sh_full=round(sh(net, *W_FULL), 3),
                     sh_1=round(sh(net, *W1), 3), sh_2=round(sh(net, *W2), 3),
                     ann_full=round(ann(net, *W_FULL), 4),
                     turn_yr=round(float(to.loc[W_FULL[0]:].mean() * 365), 1),
                     cost_bps_wmean_full=round(wmean_full, 3),
                     cost_bps_wmean_test=round(wmean_test, 3),
                     drag_yr=round(drag, 4), n_fallback_coins=n_fb)
            rows.append(r)
            if scen == "C-B":
                scen_costs[tag] = (wmean_full, wmean_test)
            print(f"  {tag} {scen}: {labels[0]} {r['sh_full']:+.3f}  {labels[1]} "
                  f"{r['sh_1']:+.3f}  {labels[2]} {r['sh_2']:+.3f}  | ann {r['ann_full']:+.1%} "
                  f" turn {r['turn_yr']:.1f}/yr  cost̄ {wmean_full:.2f}bps  "
                  f"drag {drag:.2%}/yr  (fallback {n_fb} coin)")

    # C-C: flat bằng đúng trung bình có trọng số turnover của C-B (đo trên TEST)
    print("\n=== C-C: 'một số phẳng nên thay 6.5' = trung bình turnover-weighted của C-B ===")
    for tag, sig, base, fund, cols, W_FULL, W1, W2, labels in specs:
        flat = scen_costs[tag][1]                      # đo trên TEST theo PREREG
        cv = pd.Series(flat / 1e4, index=cols)
        net, to, price, fu, cost, _ = book_vec(sig, base, fund, cv, hold=5)
        r = dict(alpha=tag, scenario="C-C", sh_full=round(sh(net, *W_FULL), 3),
                 sh_1=round(sh(net, *W1), 3), sh_2=round(sh(net, *W2), 3),
                 ann_full=round(ann(net, *W_FULL), 4),
                 turn_yr=round(float(to.loc[W_FULL[0]:].mean() * 365), 1),
                 cost_bps_wmean_full=round(flat, 3), cost_bps_wmean_test=round(flat, 3),
                 drag_yr=round(float(cost.loc[W_FULL[0]:].sum()
                                     / (len(net.loc[W_FULL[0]:].dropna()) / 365)), 4),
                 n_fallback_coins=0)
        rows.append(r)
        print(f"  {tag} C-C ({flat:.2f} bps phẳng): {labels[0]} {r['sh_full']:+.3f}  "
              f"{labels[1]} {r['sh_1']:+.3f}  {labels[2]} {r['sh_2']:+.3f}  "
              f"| lệch so với 6.5: {flat-6.5:+.2f} bps")

    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, "t3_results.csv"), index=False)

    # ---------------- phân bố tier trong rổ top-30 ----------------
    print("\n=== CẤU TRÚC RỔ: chi phí per-coin của member (trọng số turnover, C-B, TEST) ===")
    for tag, sig, base, fund, cols, W_FULL, W1, W2, labels in specs:
        cv, _, _ = cost_vector(cols, spread, "C-B")
        _, _, _, _, _, dturn = book_vec(sig, base, fund, cv, hold=5)
        dt = dturn.loc[W2[0]:W2[1]].sum()
        share = (dt / dt.sum()).sort_values(ascending=False)
        cvv = (cv * 1e4).reindex(share.index)
        top = share.head(8)
        print(f"  {tag} top-8 coin theo turnover-share: " +
              "  ".join(f"{c}({share[c]:.1%},{cvv[c]:.1f}bps)" for c in top.index))
        buckets = [("<5bps", cvv < 5), ("5-8", (cvv >= 5) & (cvv < 8)),
                   ("8-15", (cvv >= 8) & (cvv < 15)), (">=15", cvv >= 15)]
        print(f"       phân bổ turnover theo cost-bucket: " +
              "  ".join(f"{n} {share[m].sum():.1%}" for n, m in buckets))

    # ---------------- kiểm chéo số học với cost x1.5 đã công bố của M7 ----------------
    print("\n=== KIỂM CHÉO SỐ HỌC (M7: 6.5 -> 9.75 bps làm Sharpe 1.205 -> 1.124 theo bản gốc) ===")
    a = R[(R.alpha == "M7") & (R.scenario == "C-A")].iloc[0]
    b = R[(R.alpha == "M7") & (R.scenario == "C-B")].iloc[0]
    dbps = b.cost_bps_wmean_full - 6.5
    print(f"  gradient công bố: ΔSharpe/Δbps = (1.124-1.205)/3.25 = {(1.124-1.205)/3.25:+.4f}/bps")
    print(f"  C-B đổi cost̄ {dbps:+.2f} bps -> dự đoán ΔSharpe {(1.124-1.205)/3.25*dbps:+.3f}, "
          f"đo được {b.sh_full - a.sh_full:+.3f}")

    # ---------------- rò rỉ nhãn phase trên sổ XS (bổ trợ cho khuyến nghị T1) ----------------
    print("\n=== PHỤ (khuyến nghị T1): rò rỉ nhãn btc_state cùng-ngày trên sổ XS market-neutral ===")
    cv, _, _ = cost_vector(close7.columns, spread, "C-A")
    net7, *_ = book_vec(sig7, base7, fund7, cv, hold=5)
    bs = al.btc_state(close7["BTC"]).reindex(net7.index)
    for ph in ("down", "side", "up"):
        s1 = sh(net7[bs.shift(1) == ph])
        s0 = sh(net7[bs == ph])
        print(f"  M7 {ph:5s}: shift1 {s1:+.2f}  same-day {s0:+.2f}  leak {s0-s1:+.2f}")
    print("\nDONE -> t3_results.csv")


if __name__ == "__main__":
    main()
