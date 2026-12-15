"""G2 ANTI-ARTIFACT BATTERY — run AFTER the frozen TEST run, on the SINGLE G1
survivor of campaign vn30f-suite-2026-08 (L13 = VN30F1M Wednesday-long, net of cost).

Mandated by research/alpha-lab/ARCHITECTURE.md §E (G2 is compulsory for every look
that clears G1). These tests can only DOWNGRADE the verdict, never upgrade it — no
new candidate is introduced, no parameter is tuned, nothing here can turn a KILL
into a PASS.

Battery (ARCHITECTURE §E-G2 letters in brackets):
  B1 [b] cost ladder + break-even cost
  B2 [e] crash-strip (drop top-20 pnl days)
  B3      holiday-gap strip (Wednesdays whose r_cc spans a multi-day market closure)
  B4 [a] neutralisation vs the franchise: buy&hold and the SMA200 overlay
  B5 [c] sub-period thirds (per-year + trend-state already in the TEST run)
  B6 [d] instrument/universe change: VNINDEX 2009-2026 (2009-08..2017-08 is a period
         the futures sample does NOT cover) + the 26 VN large caps
  B7      mechanism decomposition: overnight vs intraday, per weekday
  B8 [G3] DSR with the campaign multiplicity budget n_trials = 20
  B9      placebo table: all 5 weekdays x both signs, net of cost
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

pd.set_option("display.width", 200)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FUT = os.path.join(ROOT, "data_store/vn_futures/VN30F1M")
SVN = os.path.join(ROOT, "data_store/stock_vn")

COST_RT_PTS = 0.50
ANN = 252.0
DOW = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri"}
WED = 2


def load_daily(path: str) -> pd.DataFrame:
    fs = sorted(glob.glob(f"{path}/1d/*.parquet"))
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    d["dt"] = pd.to_datetime(d["ts"], unit="ms")
    return d.set_index("dt")


def sharpe(p: pd.Series) -> float:
    p = p.dropna()
    return float(p.mean() / p.std() * np.sqrt(ANN)) if len(p) > 30 and p.std() > 0 else np.nan


def maxdd(p: pd.Series) -> float:
    eq = (1 + p.dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())


def main() -> None:
    print("=" * 78)
    print("### G2 ANTI-ARTIFACT BATTERY — L13 VN30F1M Wednesday-long ###")
    print("(run after the frozen TEST run; can only downgrade, never upgrade)")
    print("=" * 78)

    f = load_daily(FUT)
    f["r_cc"] = f["close"] / f["close"].shift(1) - 1.0
    f["r_on"] = f["open"] / f["close"].shift(1) - 1.0     # prev close -> today's open
    f["r_id"] = f["close"] / f["open"] - 1.0
    f["dow"] = f.index.weekday
    f["prev_dt"] = pd.Series(f.index, index=f.index).shift(1)
    f["gapdays"] = (pd.Series(f.index, index=f.index) - f["prev_dt"]).dt.days
    base = f.dropna(subset=["r_cc"]).copy()

    def wed_pnl(cost_pts: float, sub: pd.DataFrame | None = None) -> pd.Series:
        b = base if sub is None else sub
        c = (cost_pts / f["close"].shift(1)).reindex(b.index)
        return ((b["r_cc"] - c).where(b["dow"] == WED, 0.0))

    pnl = wed_pnl(COST_RT_PTS)
    print(f"\nBASELINE (repro of TEST run): Sharpe={sharpe(pnl):.3f}  "
          f"maxDD={maxdd(pnl)*100:.2f}%  n_days={len(pnl)}  "
          f"n_wed={int((base['dow']==WED).sum())}")

    # ------------------------------------------------------------------ B1
    print("\n-- B1 cost ladder (index points round trip) --")
    for c in (0.0, 0.25, 0.50, 0.75, 1.00, 1.50, 2.00, 3.00, 4.00):
        p = wed_pnl(c)
        e = p[base["dow"] == WED]
        print(f"   cost_RT={c:4.2f}pt  Sharpe={sharpe(p):+.3f}  "
              f"net/exposure-day={e.mean()*1e4:+7.2f}bps  ann={((1+p).prod()**(ANN/len(p))-1)*100:+6.2f}%")
    gross_exp = base.loc[base["dow"] == WED, "r_cc"].mean()
    px = f["close"].shift(1).reindex(base.index)[base["dow"] == WED].mean()
    print(f"   => BREAK-EVEN round-trip cost ~= {gross_exp*px:.2f} index points "
          f"({gross_exp*1e4:.2f}bps at avg entry price {px:.0f})")

    # ------------------------------------------------------------------ B2
    print("\n-- B2 crash-strip (drop the top-N pnl days) --")
    e = pnl[base["dow"] == WED].sort_values(ascending=False)
    for n in (5, 10, 20, 40):
        drop = e.index[:n]
        p = pnl.copy()
        p.loc[drop] = 0.0
        print(f"   drop top-{n:2d} days: Sharpe={sharpe(p):+.3f}  "
              f"contribution of those days = {e.iloc[:n].sum()/e.sum()*100:5.1f}% of total pnl")

    # ---------------------------------------------------------------- B2b
    # CONTROL: a crash-strip on a ~446-observation weekly book is not comparable to
    # the Lab's daily-XS calibration. Same statistic on the 4 other weekday books
    # (identical n, identical instrument) is the right yardstick.
    print("\n-- B2b crash-strip CONTROL: same statistic on all 5 weekday-long books --")
    for d in range(5):
        c = (COST_RT_PTS / f["close"].shift(1)).reindex(base.index)
        p = (base["r_cc"] - c).where(base["dow"] == d, 0.0)
        ex = p[base["dow"] == d].sort_values(ascending=False)
        p20 = p.copy()
        p20.loc[ex.index[:20]] = 0.0
        share = ex.iloc[:20].sum() / ex.sum() * 100 if ex.sum() != 0 else np.nan
        print(f"   {DOW[d]}-long: Sharpe={sharpe(p):+.3f} -> after top-20 strip "
              f"{sharpe(p20):+.3f}   top-20 share of pnl = {share:6.1f}%")

    # ------------------------------------------------------------------ B3
    print("\n-- B3 holiday-gap strip (Wednesdays whose r_cc spans a market closure) --")
    hol = (base["dow"] == WED) & (base["gapdays"] > 1)
    print(f"   n Wednesdays with a multi-day gap: {int(hol.sum())} of "
          f"{int((base['dow']==WED).sum())}; their mean r_cc = "
          f"{base.loc[hol,'r_cc'].mean()*1e4:+.2f}bps vs clean Wed "
          f"{base.loc[(base['dow']==WED)&(~hol),'r_cc'].mean()*1e4:+.2f}bps")
    p = pnl.copy()
    p.loc[hol[hol].index] = 0.0
    print(f"   Sharpe with gap-Wednesdays removed = {sharpe(p):+.3f} "
          f"(baseline {sharpe(pnl):+.3f})")

    # ------------------------------------------------------------------ B4
    print("\n-- B4 neutralisation vs the franchise --")
    f["sma200"] = f["close"].rolling(200, min_periods=200).mean()
    pos = (f["close"] > f["sma200"]).astype(float).where(f["sma200"].notna()).shift(1)
    sw = pos.diff().abs().fillna(0.0)
    ov = (pos * f["r_cc"] - sw * (COST_RT_PTS / 2.0) / f["close"]).reindex(base.index)
    hold = f["r_cc"].reindex(base.index)
    for lbl, fac in (("buy&hold VN30F1M", hold), ("SMA200 overlay", ov)):
        x = fac.reindex(pnl.index).fillna(0.0)
        y = pnl.fillna(0.0)
        beta = y.cov(x) / x.var() if x.var() > 0 else 0.0
        resid = y - beta * x
        print(f"   vs {lbl:18s}: corr={y.corr(x):+.3f} beta={beta:+.3f} "
              f"resid Sharpe={sharpe(resid):+.3f} (raw {sharpe(pnl):+.3f})")

    # ------------------------------------------------------------------ B5
    print("\n-- B5 sub-period thirds --")
    idx = pnl.index
    k = len(idx) // 3
    for i, (lo, hi) in enumerate([(0, k), (k, 2 * k), (2 * k, len(idx))]):
        s = pnl.iloc[lo:hi]
        print(f"   T{i+1} {s.index[0].date()}..{s.index[-1].date()}: "
              f"Sharpe={sharpe(s):+.3f} cum={(((1+s).prod())-1)*100:+.2f}%")

    # ------------------------------------------------------------------ B6
    print("\n-- B6 instrument/universe change --")
    v = load_daily(os.path.join(SVN, "VNINDEX"))
    v["r_cc"] = v["close"] / v["close"].shift(1) - 1.0
    v["dow"] = v.index.weekday
    vb = v.dropna(subset=["r_cc"])
    cut = pd.Timestamp("2017-08-10")
    print("   VNINDEX close-to-close mean by weekday (GROSS bps, cash index):")
    for lbl, sub in (("2009-04..2017-08 (period the futures sample does NOT cover)",
                      vb[vb.index < cut]),
                     ("2017-08..2026-07 (same period as futures)", vb[vb.index >= cut]),
                     ("FULL 2009-2026", vb)):
        g = sub.groupby("dow")["r_cc"]
        row = " ".join(f"{DOW[d]}={g.mean()[d]*1e4:+7.2f}(t={g.mean()[d]/g.sem()[d]:+5.2f})"
                       for d in sorted(g.mean().index))
        print(f"     {lbl}\n       {row}  n={len(sub)}")
    # 26 large caps (survivorship-biased universe — declared)
    syms = [s for s in sorted(os.listdir(SVN)) if s != "VNINDEX"]
    res = []
    for s in syms:
        try:
            d = load_daily(os.path.join(SVN, s))
        except Exception:
            continue
        d["r"] = d["close"] / d["close"].shift(1) - 1.0
        d = d.dropna(subset=["r"])
        if len(d) < 500:
            continue
        g = d.groupby(d.index.weekday)["r"]
        if WED not in g.mean().index:
            continue
        res.append(dict(sym=s, wed_bps=g.mean()[WED] * 1e4, all_bps=d["r"].mean() * 1e4,
                        t=g.mean()[WED] / g.sem()[WED],
                        best=DOW[int(g.mean().idxmax())]))
    rd = pd.DataFrame(res)
    print(f"\n   26 VN large caps (SURVIVORSHIP-BIASED universe, declared):")
    print(f"     Wed mean > 0            : {int((rd.wed_bps>0).sum())}/{len(rd)}")
    print(f"     Wed mean > own all-day  : {int((rd.wed_bps>rd.all_bps).sum())}/{len(rd)}")
    print(f"     Wed is the BEST weekday : {int((rd.best=='Wed').sum())}/{len(rd)}   "
          f"(best-weekday tally: {rd.best.value_counts().to_dict()})")
    print(f"     median Wed t-stat       : {rd.t.median():+.3f}")

    # ------------------------------------------------------------------ B7
    print("\n-- B7 mechanism: overnight vs intraday, per weekday (VN30F1M GROSS bps) --")
    tab = pd.DataFrame({
        "n": base.groupby("dow").size(),
        "r_cc": base.groupby("dow")["r_cc"].mean() * 1e4,
        "overnight(prevC->O)": base.groupby("dow")["r_on"].mean() * 1e4,
        "t_on": base.groupby("dow")["r_on"].apply(lambda s: s.mean() / s.sem()),
        "intraday(O->C)": base.groupby("dow")["r_id"].mean() * 1e4,
        "t_id": base.groupby("dow")["r_id"].apply(lambda s: s.mean() / s.sem()),
    })
    tab.index = [DOW[i] for i in tab.index]
    print(tab.round(2).to_string().replace("\n", "\n     "))

    # ------------------------------------------------------------------ B9
    print("\n-- B9 placebo: all 5 weekdays x both signs, net 0.50pt --")
    trial_sr = []
    rows = []
    for d in range(5):
        for sign, tag in ((1.0, "LONG "), (-1.0, "SHORT")):
            c = (COST_RT_PTS / f["close"].shift(1)).reindex(base.index)
            p = ((sign * base["r_cc"] - c)).where(base["dow"] == d, 0.0)
            ex = p[base["dow"] == d]
            trial_sr.append(float(ex.mean() / ex.std()))
            rows.append(dict(dow=DOW[d], side=tag.strip(), sharpe_ann=round(sharpe(p), 3),
                             net_bps_exp=round(ex.mean() * 1e4, 2),
                             t_exp=round(ex.mean() / ex.sem(), 2)))
    print(pd.DataFrame(rows).to_string(index=False).replace("\n", "\n     "))

    # ------------------------------------------------------------------ B8
    print("\n-- B8 DSR (G3) with campaign multiplicity budget --")
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    sel = list(pnl[base["dow"] == WED].dropna().values)   # per-trade (weekly) returns
    long_sr = trial_sr[0::2]      # the 5 long-side trials only (most generous framing)
    print("   framing A — all 10 signed trials (PREREG budget; mirrors inflate the "
          "cross-trial variance, so this is the HARSH read):")
    for nt in (10, 20, 40):
        r = deflated_sharpe_ratio(sel, trial_sr, n_trials=nt)
        print(f"     n_trials={nt:3d}: SR_hat={r.sr_hat:.4f} n={r.n} skew={r.skew:+.3f} "
              f"kurt={r.kurt:.2f} SR0={r.sr0:.4f} PSR(vs 0)={r.psr_vs_zero:.4f} "
              f"DSR={r.dsr:.4f} {'PASS' if r.dsr > 0.95 else 'FAIL'}")
    print("   framing B — 5 long-side trials only (MOST GENEROUS defensible read):")
    for nt in (5, 10, 20):
        r = deflated_sharpe_ratio(sel, long_sr, n_trials=nt)
        print(f"     n_trials={nt:3d}: SR0={r.sr0:.4f} DSR={r.dsr:.4f} "
              f"{'PASS' if r.dsr > 0.95 else 'FAIL'}")

    pd.DataFrame(rows).to_csv(os.path.join(HERE, "results_g2_placebo.csv"), index=False)
    rd.to_csv(os.path.join(HERE, "results_g2_vnstocks.csv"), index=False)
    # pnl series of the single G1 survivor, for the Portfolio Constructor's corr work
    # (kept inside the campaign dir; PM decides whether it earns a registry/pnl slot)
    pnl.rename("pnl").to_frame().to_csv(os.path.join(HERE, "pnl_L13_vn30f_wed_long.csv"))
    print("\nwritten: results_g2_placebo.csv, results_g2_vnstocks.csv, "
          "pnl_L13_vn30f_wed_long.csv")


if __name__ == "__main__":
    main()
