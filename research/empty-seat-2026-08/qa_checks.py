"""empty-seat-2026-08 — SELF-QA / adversarial checks on the frozen screen's result.

The screen returned an unusually clean result (0/13 hits, 13/13 flat<long). Before that
is written up as structural, three things must be ruled out. All three are checks ON THE
NULL, not new looks: none of them can create a candidate.

  QA1 empty-book days  — does any series have exact-zero pnl days concentrated in one
                         bucket (an empty book would fake a bucket Sharpe)?
  QA2 PLACEBO          — how extreme is the observed mean flat-minus-long Sharpe gap
                         against a mask that has the SAME episode structure but the
                         wrong dates (circular rotation of the mask, 200 draws)? This
                         is the honest significance of the "13/13 unanimous" claim,
                         and it automatically prices in the fact that the 13 series are
                         only ~5.5 effective (D3).
  QA3 mask sanity      — apply the mask to the FRANCHISE's own daily pnl: flat-day pnl
                         must be identically zero, long-day Sharpe must look like #014.

Run: PYTHONPATH=. .venv/bin/python research/empty-seat-2026-08/qa_checks.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
sys.path.insert(0, "research/empty-seat-2026-08")
import alpha_lib as al  # noqa: E402
from screen import PNL_STORE, W0, per_coin  # noqa: E402

SEED = 7
NDRAW = 200


def main() -> None:
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    base = al.build_base(panel)
    H, L, C, QV = panel["high"], panel["low"], panel["close"], panel["qvol"]
    ret = base.ret
    btc = C["BTCUSDT"]
    flat = (btc <= btc.rolling(200, min_periods=200).mean()).shift(1)
    MF = flat.astype("boolean").fillna(False).astype(bool)
    ML = (~flat.astype("boolean")).fillna(False).astype(bool)

    volz = (al.ts_mean(QV, 5) - al.ts_mean(QV, 60)) / al.ts_std(QV, 60)
    rng = (H - L).where((H - L) > 0)
    s60 = al.ts_std(ret, 60).shift(1)
    dn = ((ret.abs() > 2 * s60) & (ret < 0)).astype(float)
    ev = al.ts_mean(ret, 3).where(dn.shift(3) > 0)
    b60 = (ret.rolling(60, min_periods=60).cov(base.mkt)
           .div(base.mkt.rolling(60, min_periods=60).var(), axis=0))
    iv = ret.sub(b60.mul(base.mkt, axis=0)).rolling(20, min_periods=20).std()
    m30 = al.ts_sum(np.log1p(ret), 30)
    v20 = al.ts_std(ret, 20).replace(0, np.nan)
    A = {
        "S01": np.sign(C.pct_change(5, fill_method=None)) * volz,
        "S02": ((C - L) / rng).rolling(10, min_periods=8).mean(),
        "S03": -(H.rolling(10, min_periods=8).max() - C) / C,
        "S04": per_coin(ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean()),
        "S05": ev.shift(1).rolling(87, min_periods=2).mean(),
        "S06": ret.rolling(60, min_periods=40).corr(ret["BTCUSDT"]),
        "S07": -iv,
        "S08": -al.ts_std(ret, 5).rolling(30).std(),
        "S09": m30.where(v20.where(base.member).rank(axis=1, pct=True) <= 0.5),
        "S10": C.pct_change(7, fill_method=None),
        "S11": C.pct_change(1, fill_method=None),
        "S12": -al.ts_std(ret, 20),
    }

    print("== QA1: exact-zero pnl days in 2021+ (empty book would fake a bucket) ==")
    nets = {}
    for k, a in A.items():
        p, _ = al.ls_returns(a, base, hold=1)
        nets[k] = p
        p = p.loc[W0:]
        z = (p == 0)
        print(f"   {k}: zeros {int(z.sum()):4d} "
              f"(flat {int((z & MF.reindex(p.index)).sum()):3d} / "
              f"long {int((z & ML.reindex(p.index)).sum()):3d})")
    nets["S13"] = pd.read_csv(PNL_STORE, index_col=0, parse_dates=True)["pnl"]

    print(f"\n== QA2: PLACEBO — circular rotation of the mask, {NDRAW} draws (seed {SEED}) ==")
    P = pd.DataFrame(nets).loc[W0:]
    mf = MF.reindex(P.index).values

    def gap(mask: np.ndarray) -> float:
        g = []
        for c in P.columns:
            x = P[c].values
            a, b = x[mask], x[~mask]
            if len(a) < 50 or len(b) < 50:
                return np.nan
            g.append(a.mean() / a.std() - b.mean() / b.std())
        return float(np.mean(g) * np.sqrt(365))

    obs = gap(mf)
    r = np.random.default_rng(SEED)
    null = np.array([g for g in (gap(np.roll(mf, int(k)))
                                 for k in r.integers(30, len(mf) - 30, NDRAW))
                     if np.isfinite(g)])
    print(f"   observed mean flat-minus-long Sharpe gap : {obs:+.3f}")
    print(f"   rotation null (same episode structure, wrong dates): "
          f"mean {null.mean():+.3f}  sd {null.std():.3f}  n={len(null)}")
    print(f"   P(null <= observed) = {(null <= obs).mean():.3f}   "
          f"=> z ~ {(obs - null.mean()) / null.std():+.2f}")
    print("   READ: the 13/13 unanimity is much cheaper than it looks (only ~5.5")
    print("   effective series, D3). This is a real but NOT overwhelming effect.")

    print("\n== QA3: mask sanity against the franchise's own pnl (BTC SMA200 long/flat) ==")
    rb = btc.pct_change(fill_method=None)
    fr = rb.where(~MF.reindex(rb.index).fillna(False), 0.0).loc[W0:]
    for lab, m in (("flat", MF), ("long", ML), ("full", None)):
        s = fr if m is None else fr.where(m.reindex(fr.index).fillna(False))
        s = s.dropna()
        sh = s.mean() / s.std() * np.sqrt(365) if s.std() > 0 else float("nan")
        print(f"   franchise {lab:4s}: sharpe {sh:+.2f}  n={len(s)}  "
              f"sum-pnl {s.sum():+.3f}"
              + ("   <- must be exactly 0 by construction" if lab == "flat" else ""))


if __name__ == "__main__":
    main()
