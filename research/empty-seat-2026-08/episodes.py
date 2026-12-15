"""empty-seat-2026-08 — D6 EXPLORATORY ADDENDUM (post-hoc, NON-SELECTABLE).

WARNING, read before quoting any number below. The frozen screen (screen.py, PREREG s.5)
already returned its verdict: 0/13 FLAT-PAYER, 13/13 flat<long. This file is post-hoc
exploration triggered by the per-year block of mechanism.py, which showed the flat-day
deficit is NOT uniform: the two long flat stretches (2022, 2026) were mildly POSITIVE
while the short flat dips (2021/2023/2024) were disastrous.

It may NOT create a candidate, may NOT resurrect anything, and its thresholds are chosen
post-hoc by construction. Its only legitimate output is a HYPOTHESIS for a future
pre-registered campaign, plus the honest caveat that the frozen screen's flat/long
contrast is substantially a between-year contrast (2022+2026 are ~all-flat years).

Run: PYTHONPATH=. .venv/bin/python research/empty-seat-2026-08/episodes.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
sys.path.insert(0, "research/empty-seat-2026-08")
import alpha_lib as al  # noqa: E402
from screen import PNL_STORE, W0, bucket_stats, per_coin  # noqa: E402


def episode_len(mask: pd.Series) -> pd.Series:
    """For each True day, the length (in days) of the contiguous True run it belongs to."""
    grp = (mask != mask.shift()).cumsum()
    ln = mask.groupby(grp).transform("size")
    return ln.where(mask)


def main() -> None:
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    base = al.build_base(panel)
    H, L, C, QV = panel["high"], panel["low"], panel["close"], panel["qvol"]
    ret = base.ret

    btc = C["BTCUSDT"]
    flat = (btc <= btc.rolling(200, min_periods=200).mean()).shift(1)
    M_FLAT = flat.astype("boolean").fillna(False).astype(bool)
    M_LONG = (~flat.astype("boolean")).fillna(False).astype(bool)

    volz = (al.ts_mean(QV, 5) - al.ts_mean(QV, 60)) / al.ts_std(QV, 60)
    rng = (H - L).where((H - L) > 0)
    sigma60 = al.ts_std(ret, 60).shift(1)
    down = ((ret.abs() > 2.0 * sigma60) & (ret < 0)).astype(float)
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
    nets = {k: al.ls_returns(a, base, hold=1)[0] for k, a in ALPHAS.items()}
    nets["S13"] = pd.read_csv(PNL_STORE, index_col=0, parse_dates=True)["pnl"]
    P = pd.DataFrame(nets).loc[W0:]
    ew = P.mean(axis=1)                              # EW composite of all 13 (gross 1.0 each)

    # ---- the flat episodes themselves ---------------------------------------
    print("== D6a: the BTC-below-SMA200 episodes in 2021+ (the 'empty seat' occurrences) ==")
    m = M_FLAT.loc[W0:]
    grp = (m != m.shift()).cumsum()
    rows = []
    for _, g in m.groupby(grp):
        if not g.iloc[0]:
            continue
        e = ew.reindex(g.index).dropna()
        sh = float(e.mean() / e.std() * np.sqrt(365)) if len(e) > 5 and e.std() > 0 else np.nan
        rows.append(dict(start=g.index[0].date(), end=g.index[-1].date(), days=len(g),
                         ew_sum=float(e.sum()), ew_sharpe=sh))
    ep = pd.DataFrame(rows).sort_values("days", ascending=False)
    print(f"   {len(ep)} flat episodes, total {int(ep['days'].sum())} days "
          f"(median length {ep['days'].median():.0f}d)")
    for r in ep.itertuples():
        print(f"   {r.start} -> {r.end}  {r.days:4d}d  EW-13 composite: "
              f"sum-pnl {r.ew_sum:+.3f}  sharpe {r.ew_sharpe:+.2f}")

    # ---- sustained vs brief -------------------------------------------------
    ln = episode_len(M_FLAT).reindex(P.index)
    print("\n== D6b: EW-13 composite, flat days split by episode length (POST-HOC) ==")
    print(f"   composite full-window Sharpe "
          f"{bucket_stats(ew, None, W0, '2099-01-01')['sharpe']:+.2f} | "
          f"flat {bucket_stats(ew, M_FLAT, W0, '2099-01-01')['sharpe']:+.2f} | "
          f"long {bucket_stats(ew, M_LONG, W0, '2099-01-01')['sharpe']:+.2f}")
    for thr in (30, 60, 90, 120):
        sus = (ln >= thr).fillna(False)
        brf = (ln.notna() & (ln < thr)).fillna(False)
        a = bucket_stats(ew, sus, W0, "2099-01-01")
        b = bucket_stats(ew, brf, W0, "2099-01-01")
        print(f"   thr={thr:3d}d: SUSTAINED flat sharpe {a['sharpe']:+.2f} (n={a['n']:4d}) "
              f"| BRIEF flat sharpe {b['sharpe']:+.2f} (n={b['n']:4d})")

    # ---- per-series at one threshold, purely descriptive --------------------
    thr = 60
    sus = (ln >= thr).fillna(False)
    brf = (ln.notna() & (ln < thr)).fillna(False)
    print(f"\n== D6c: per-series, flat split at {thr}d (DESCRIPTIVE, no screen applied) ==")
    print(f"{'id':4s} {'sustained':>10s} {'brief':>8s} {'long':>8s}")
    n_sus_gt_long = 0
    for sid, p in nets.items():
        a = bucket_stats(p, sus, W0, "2099-01-01")
        b = bucket_stats(p, brf, W0, "2099-01-01")
        c = bucket_stats(p, M_LONG, W0, "2099-01-01")
        n_sus_gt_long += int(np.isfinite(a["sharpe"]) and np.isfinite(c["sharpe"])
                             and a["sharpe"] > c["sharpe"])
        print(f"{sid:4s} {a['sharpe']:+10.2f} {b['sharpe']:+8.2f} {c['sharpe']:+8.2f}")
    print(f"   sustained-flat Sharpe > long-days Sharpe in {n_sus_gt_long}/13 series")
    print(f"   n days: sustained {int(sus.sum())}, brief {int(brf.sum())}, "
          f"long {int(M_LONG.loc[W0:].sum())}")

    # ---- what a BRIEF flat day actually looks like --------------------------
    print(f"\n== D6e: the market on sustained vs brief flat days (whipsaw check) ==")
    mkt = base.mkt.loc[W0:]
    for lab, msk in (("sustained flat", sus), ("brief flat", brf), ("long", M_LONG)):
        i = msk.reindex(mkt.index).fillna(False)
        x = mkt[i].dropna()
        print(f"   {lab:15s}: n={len(x):4d}  mkt mean {x.mean():+.5f}  |mkt| "
              f"{x.abs().mean():.4f}  up-day share {float((x > 0).mean()):.2f}  "
              f"BTC mean {btc.pct_change(fill_method=None).loc[W0:][i].dropna().mean():+.5f}")

    # ---- the between-year confound, stated plainly --------------------------
    print("\n== D6d: the confound — flat-day share by year (why flat/long is ~a year split) ==")
    for y in range(2021, 2027):
        s = M_FLAT.loc[f"{y}-01-01":f"{y}-12-31"]
        print(f"   {y}: n={len(s):3d} days, flat share {s.mean():.2f}")
    print("   => 2022 and 2026 are ~fully flat, 2021/2023/2024/2025 ~mostly long, so the")
    print("      frozen flat-vs-long contrast is largely a BETWEEN-YEAR (regime-era)")
    print("      contrast with an effective sample of ~6 episodes, not 944 independent days.")


if __name__ == "__main__":
    main()
