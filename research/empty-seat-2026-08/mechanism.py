"""empty-seat-2026-08 — POST-SCREEN MECHANISM DIAGNOSTICS (descriptive only).

Run AFTER screen.py returned its frozen verdict (0/13 FLAT-PAYER, 13/13 flat<long).
Per PREREG s.6 this block CANNOT create a candidate, cannot resurrect anything and
authorises nothing; its only job is to explain WHY the flat-day deficit is universal,
so the kill carries a mechanism (ARCHITECTURE.md kill-type discipline).

Blocks:
  D1 gross-vs-net by bucket  -> is the deficit costs or gross alpha?
  D2 turnover by bucket      -> does the book churn more when BTC is below trend?
  D3 corr matrix of the 13   -> how many independent things are we actually looking at?
  D4 regime microstructure   -> XS dispersion + co-movement share, flat vs long
  D5 momentum-tint           -> corr of each series to mom7 inside each bucket

Run: PYTHONPATH=. .venv/bin/python research/empty-seat-2026-08/mechanism.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
sys.path.insert(0, "research/empty-seat-2026-08")
import alpha_lib as al  # noqa: E402
from screen import PNL_STORE, W0, bucket_stats, fmt, per_coin  # noqa: E402


def main() -> None:
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    base = al.build_base(panel)
    H, L, C, QV = panel["high"], panel["low"], panel["close"], panel["qvol"]
    ret = base.ret

    btc, eth = C["BTCUSDT"], C["ETHUSDT"]
    flat = (btc <= btc.rolling(200, min_periods=200).mean()).shift(1)
    M_FLAT = flat.astype("boolean").fillna(False).astype(bool)
    M_LONG = (~flat.astype("boolean")).fillna(False).astype(bool)

    volz = (al.ts_mean(QV, 5) - al.ts_mean(QV, 60)) / al.ts_std(QV, 60)
    rng = (H - L).where((H - L) > 0)
    sigma60 = al.ts_std(ret, 60).shift(1)
    jump = (ret.abs() > 2.0 * sigma60)
    down = (jump & (ret < 0)).astype(float)
    ev_dn = al.ts_mean(ret, 3).where(down.shift(3) > 0)
    beta60 = (ret.rolling(60, min_periods=60).cov(base.mkt)
              .div(base.mkt.rolling(60, min_periods=60).var(), axis=0))
    ivol20 = ret.sub(beta60.mul(base.mkt, axis=0)).rolling(20, min_periods=20).std()
    mom30 = al.ts_sum(np.log1p(ret), 30)
    vol20 = al.ts_std(ret, 20).replace(0, np.nan)

    ALPHAS = {
        "S01": np.sign(C.pct_change(5, fill_method=None)) * volz,
        "S02": ((C - L) / rng).rolling(10, min_periods=8).mean(),
        "S03": -(H.rolling(10, min_periods=8).max() - C) / C,
        "S04": per_coin(ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean()),
        "S05": ev_dn.shift(1).rolling(87, min_periods=2).mean(),
        "S06": ret.rolling(60, min_periods=40).corr(ret["BTCUSDT"]),
        "S07": -ivol20,
        "S08": -al.ts_std(ret, 5).rolling(30).std(),
        "S09": mom30.where(vol20.where(base.member).rank(axis=1, pct=True) <= 0.5),
        "S10": C.pct_change(7, fill_method=None),
        "S11": C.pct_change(1, fill_method=None),
        "S12": -al.ts_std(ret, 20),
    }

    # ---------------- D1/D2 gross-vs-net and turnover, by bucket ----------------
    print("== D1/D2: gross vs net Sharpe and turnover, flat vs long ==")
    print(f"{'id':4s} {'grossFLAT':>10s} {'grossLONG':>10s} {'gGap':>7s} "
          f"{'netFLAT':>9s} {'netLONG':>9s} {'nGap':>7s} "
          f"{'turnFLAT':>9s} {'turnLONG':>9s} {'costGap%yr':>11s}")
    nets, grosses = {}, {}
    for sid, a in ALPHAS.items():
        net, turn = al.ls_returns(a, base, hold=1)
        gross, _ = al.ls_returns(a, base, hold=1, cost=0.0)
        nets[sid], grosses[sid] = net, gross
        gf = bucket_stats(gross, M_FLAT, W0, "2099-01-01")["sharpe"]
        gl = bucket_stats(gross, M_LONG, W0, "2099-01-01")["sharpe"]
        nf = bucket_stats(net, M_FLAT, W0, "2099-01-01")["sharpe"]
        nl = bucket_stats(net, M_LONG, W0, "2099-01-01")["sharpe"]
        tw = turn.loc[W0:]
        tf = float(tw[M_FLAT.reindex(tw.index).fillna(False)].mean() * 365)
        tl = float(tw[M_LONG.reindex(tw.index).fillna(False)].mean() * 365)
        print(f"{sid:4s} {fmt(gf):>10s} {fmt(gl):>10s} {fmt(gf - gl):>7s} "
              f"{fmt(nf):>9s} {fmt(nl):>9s} {fmt(nf - nl):>7s} "
              f"{tf:9.0f} {tl:9.0f} {(tf - tl) * al.COST * 100:+11.2f}")
    stored = pd.read_csv(PNL_STORE, index_col=0, parse_dates=True)["pnl"]
    nets["S13"] = stored
    print("S13  (stored net series only — gross not reconstructable, excluded from D1)")

    # ---------------- D3 how many independent series? ---------------------------
    print("\n== D3: correlation structure of the 13 net series (window 2021+) ==")
    P = pd.DataFrame({k: v for k, v in nets.items()}).loc[W0:].dropna()
    Ccorr = P.corr()
    off = Ccorr.values[~np.eye(len(Ccorr), dtype=bool)]
    ev = np.linalg.eigvalsh(Ccorr.values)
    pr = (ev.sum() ** 2) / (ev ** 2).sum()          # participation ratio
    print(f"   mean pairwise corr {off.mean():+.3f} | mean |corr| {np.abs(off).mean():.3f} "
          f"| max {off.max():+.3f} | min {off.min():+.3f}")
    print(f"   effective independent series (participation ratio of eigenvalues): {pr:.2f}"
          f" out of {len(Ccorr)}")
    top = (Ccorr.where(~np.eye(len(Ccorr), dtype=bool)).stack()
           .sort_values(ascending=False).drop_duplicates())
    print("   most-correlated pairs:", ", ".join(
        f"{i}~{j} {v:+.2f}" for (i, j), v in top.head(5).items()))
    pc1 = P.values @ np.linalg.eigh(Ccorr.values)[1][:, -1]
    pc1 = pd.Series(pc1, index=P.index)
    print(f"   PC1 share of variance {ev[-1] / ev.sum():.1%}; PC1 Sharpe "
          f"flat {bucket_stats(pc1, M_FLAT, W0, '2099-01-01')['sharpe']:+.2f} "
          f"long {bucket_stats(pc1, M_LONG, W0, '2099-01-01')['sharpe']:+.2f}")

    # ---------------- D4 regime microstructure ----------------------------------
    print("\n== D4: what the flat regime does to the cross-section ==")
    r = ret.where(base.member)
    disp = r.std(axis=1)                              # XS dispersion of member returns
    nmem = base.member.sum(axis=1)
    comov = (base.mkt ** 2) / (r ** 2).mean(axis=1)   # 1/n = independent, 1 = lockstep
    absmkt = base.mkt.abs()
    for lab, m in (("flat", M_FLAT), ("long", M_LONG)):
        idx = m.reindex(disp.loc[W0:].index).fillna(False)
        d, cm, am, nm = (disp.loc[W0:][idx], comov.loc[W0:][idx],
                         absmkt.loc[W0:][idx], nmem.loc[W0:][idx])
        print(f"   {lab:4s}: XS dispersion {d.mean():.4f} | co-movement share "
              f"{cm.mean():.3f} (1/n = {1 / nm.mean():.3f}) | |mkt| {am.mean():.4f} "
              f"| mkt mean {base.mkt.loc[W0:][idx].mean():+.5f}")
    # dispersion NET of the common move: how much idiosyncratic spread is left to rank?
    idio = r.sub(base.mkt, axis=0).std(axis=1)
    for lab, m in (("flat", M_FLAT), ("long", M_LONG)):
        idx = m.reindex(idio.loc[W0:].index).fillna(False)
        print(f"   {lab:4s}: idiosyncratic XS dispersion (ret - mkt) "
              f"{idio.loc[W0:][idx].mean():.4f}")

    # ---------------- D5 momentum tint ------------------------------------------
    print("\n== D5: corr to mom7 (S10) inside each bucket ==")
    m7 = nets["S10"]
    for sid in nets:
        if sid == "S10":
            continue
        a = pd.DataFrame({"a": nets[sid], "m": m7}).loc[W0:].dropna()
        cf = a[M_FLAT.reindex(a.index).fillna(False)].corr().iloc[0, 1]
        cl = a[M_LONG.reindex(a.index).fillna(False)].corr().iloc[0, 1]
        print(f"   {sid}: corr_mom7 flat {cf:+.3f}  long {cl:+.3f}")

    # ---------------- per-half count of flat>long -------------------------------
    print("\n== per-half sanity: how many of the 13 have flat Sharpe > long Sharpe? ==")
    res = pd.read_csv("research/empty-seat-2026-08/results.csv")
    for a, b, lab in (("flat_sharpe", "long_sharpe", "full 2021+"),
                      ("flat_h1_sharpe", "long_h1_sharpe", "H1 2021-2023"),
                      ("flat_h2_sharpe", "long_h2_sharpe", "H2 2024+")):
        g = res[a] - res[b]
        print(f"   {lab:13s}: flat>long in {int((g > 0).sum())}/13 | "
              f"mean gap {g.mean():+.3f} | median {g.median():+.3f}")
    # per-year, averaged across the 13
    print("\n== per-year mean flat-day vs long-day Sharpe across the 13 ==")
    for y in range(2021, 2027):
        lo, hi = f"{y}-01-01", f"{y}-12-31"
        fs, ls = [], []
        for sid, p in nets.items():
            f_ = bucket_stats(p, M_FLAT, lo, hi)
            l_ = bucket_stats(p, M_LONG, lo, hi)
            if np.isfinite(f_["sharpe"]):
                fs.append(f_["sharpe"])
            if np.isfinite(l_["sharpe"]):
                ls.append(l_["sharpe"])
        nfl = int(M_FLAT.loc[lo:hi].sum())
        print(f"   {y}: flat-days n={nfl:3d} mean Sharpe "
              f"{np.mean(fs) if fs else float('nan'):+.2f} (n_series {len(fs)}) | "
              f"long-days mean Sharpe {np.mean(ls) if ls else float('nan'):+.2f} "
              f"(n_series {len(ls)})")


if __name__ == "__main__":
    main()
