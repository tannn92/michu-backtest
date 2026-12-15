"""Post-run honesty battery for vn-etf-flow-2026-09 (house style: the `g2_extra` slot).

Nothing here can change the verdict (frozen in verdict.json). It answers:
  Q1  exact p-values of the book against its 200 matched nulls (not just z)
  Q2  the NOISE CEILING: what does the best of 200 turnover-matched random books earn?
  Q3  ORACLE +21d decay: what is the most a 21-session-ahead signal could POSSIBLY pay
      on this vehicle at these costs, and how much of it does the flow book capture?
  Q4  data integrity: VSDC units step-consistency on the series actually used
  Q5  does the cross-section leg test what it was meant to test? (weight-proxy algebra)
"""
from __future__ import annotations
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import flowlib as fl
from hlbot.data.vn_etf_flow import units_consistency

pd.set_option("display.width", 220)
px_all = {s: fl.load_px(s) for s in ["VN30", "E1VFVN30"]}
vn30 = px_all["VN30"]; cal_full = vn30.index
sessions = sorted(set(pd.DatetimeIndex(cal_full).date))
ev = fl.vsdc_events(sessions, cal_full, {**px_all, **{s: fl.load_px(s) for s in
      ["FUEVFVND","FUEMAV30","FUEKIV30","FUESSV30","FUESSVFL","FUEVN100","FUESSV50",
       "FUEDCMID","FUEIP100","FUEKIVFS","FUEABVND"]}})
mf = fl.member_frames(cal_full)
adv, fnet, W = fl.basket_series(mf, cal_full)
cal = cal_full[(cal_full >= fl.WIN_START) & (cal_full <= fl.WIN_END)]
e1 = px_all["E1VFVN30"].loc[cal.intersection(px_all["E1VFVN30"].index)].copy()
e1["r"] = e1["close"] / e1["close"].shift(1) - 1.0; e1.loc[e1.index[0], "r"] = 0.0
d20 = fl.dose(fl.daily_flow(ev, cal_full, ["E1VFVN30"]), adv, 20).reindex(cal)
st = (d20 > 0).astype(float).where(d20.notna())
bk = fl.run_book(e1, st, lag=2, level="MEDIAN", t2=True)
hold = fl.hold_book(e1)
TESTLO = fl.SPLIT + pd.Timedelta(days=1)

print("=" * 96); print("Q1/Q2 — exact position of the book inside its 200 matched nulls")
nulls = [fl.run_book(e1, fl.spell_null(st, s), lag=2, level="MEDIAN", t2=True) for s in range(200)]
for lab, kw in (("ALL", {}), ("TRAIN", dict(hi=fl.SPLIT)), ("TEST", dict(lo=TESTLO))):
    b = fl.metrics(bk["net"], **kw)["cagr"]
    n = np.array([fl.metrics(x["net"], **kw)["cagr"] for x in nulls])
    bs = fl.metrics(bk["net"], **kw)["sharpe"]
    ns = np.array([fl.metrics(x["net"], **kw)["sharpe"] for x in nulls])
    print(f"  {lab:5s} book CAGR {b:+.2%} · null pct {100*(n < b).mean():5.1f}% "
          f"(p_one_sided = {(n >= b).mean():.3f}) · null best {n.max():+.2%} worst {n.min():+.2%} "
          f"| Sharpe {bs:+.3f} vs null median {np.median(ns):+.3f} best {ns.max():+.3f}")
print(f"  NOISE CEILING: a random long/flat book with the SAME 95 switches and the SAME 44.8% "
      f"exposure earns up to {np.array([fl.metrics(x['net'], hi=fl.SPLIT)['cagr'] for x in nulls]).max():+.2%}/yr "
      f"in TRAIN by luck alone — the book's TRAIN +3.59% is inside it.")

print("\n" + "=" * 96); print("Q3 — ORACLE +21d decay (uses the future ON PURPOSE; a ceiling, never a strategy)")
vc = vn30["close"].reindex(cal)
for h in (5, 21, 60):
    orac = ((vc.shift(-h) / vc - 1.0) > 0).astype(float)
    ob = fl.run_book(e1, orac, lag=2, level="MEDIAN", t2=True)
    m, mt = fl.metrics(ob["net"]), fl.metrics(ob["net"], lo=TESTLO)
    print(f"  oracle(+{h:2d}d) CAGR {m['cagr']:+.2%} (TEST {mt['cagr']:+.2%})  Sharpe {m['sharpe']:+.2f} "
          f" maxDD {m['maxdd']:.1%}  100tr -> {m['money']:,.0f} tr  switches {ob['switches']}")
mo = fl.metrics(fl.run_book(e1, ((vc.shift(-21)/vc - 1.0) > 0).astype(float), lag=2)["net"])["cagr"]
mb = fl.metrics(bk["net"])["cagr"]; mh = fl.metrics(hold)["cagr"]
print(f"  capture: the flow book earns {mb:+.2%}/yr; a PERFECT 21-session-ahead signal on the same "
      f"vehicle/costs earns {mo:+.2%}/yr; hold earns {mh:+.2%}/yr.")
print(f"  -> the flow book captures {100*(mb-mh)/(mo-mh):.1f}% of the oracle's excess over hold "
      f"(a real signal at this horizon would have to land somewhere in (0,100]).")
# decay: oracle corrupted by flipping a share q of its days
orac21 = ((vc.shift(-21)/vc - 1.0) > 0).astype(float)
rng = np.random.default_rng(11)
print("  decay curve (oracle with a share q of its days randomly flipped):")
for q in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5):
    accs = []
    for s in range(20):
        flip = rng.random(len(orac21)) < q
        z = orac21.copy(); z[flip] = 1 - z[flip]
        accs.append(fl.metrics(fl.run_book(e1, z, lag=2, level="MEDIAN", t2=True)["net"])["cagr"])
    print(f"    q={q:.1f} (accuracy {1-q:.0%})  CAGR {np.mean(accs):+.2%} ± {np.std(accs):.2%}")

print("\n" + "=" * 96); print("Q4 — VSDC data integrity on the series actually used")
for s in ("E1VFVN30", "FUEVFVND", "FUESSVFL"):
    d = pd.read_parquet(os.path.join(fl.VSDC, f"{s}.parquet"))
    c = units_consistency(d)
    print(f"  {s:10s} steps {c['steps']} consistent {c['consistent']} "
          f"share {c['share']} · breaks {len(c['worst'])}")
ec = ev[ev["sym"] == "E1VFVN30"]
lag_sessions = []
for u, e_ in zip(ec["uf"], ec["effective_date"]):
    if pd.isna(e_) or pd.isna(u):
        continue
    lag_sessions.append(int(np.searchsorted(cal_full.values, np.datetime64(u))
                            - np.searchsorted(cal_full.values, np.datetime64(e_))))
ls = pd.Series(lag_sessions)
print(f"  E1VFVN30 usable_from − effective_date, in SESSIONS: {ls.value_counts().sort_index().to_dict()} "
      f"(n={len(ls)}) — 0 would mean look-ahead; there are {int((ls < 1).sum())}")

print("\n" + "=" * 96); print("Q5 — did the cross-section test the hypothesis? (weight-proxy algebra)")
print("  per-name score = w_i / ADV20_i with w_i = ADV60_i / SUM_j ADV60_j (capped 10%).")
print("  F20 is the SAME multiplier for every name on a given day, so it CANCELS out of the")
print("  cross-sectional ranking: score_i ∝ ADV60_i / ADV20_i = a VOLUME-TREND variable.")
adv20 = mf["turnover"].rolling(20, min_periods=10).mean().shift(1).reindex(cal)
adv60 = mf["turnover"].rolling(60, min_periods=40).mean().shift(1).reindex(cal)
t = cal[-1]
m = [x for x in mf["members"][max([e for e in mf["eff"] if e <= t])] if x in adv20.columns]
sc = (W.loc[t, m] / adv20.loc[t, m]).dropna()
alt = (adv60.loc[t, m] / adv20.loc[t, m]).dropna()
j = pd.concat([sc.rank(), alt.rank()], axis=1).dropna()
print(f"  rank-corr(score, ADV60/ADV20) on the last session = {j.iloc[:,0].corr(j.iloc[:,1]):+.3f} (n={len(j)})")
print("  -> X1-X4 tested the TRIGGER DATES plus a volume-trend ranking, NOT a per-name dose.")
print("     Reported as BLOCKED-BY-SPECIFICATION in FINDINGS; no claim is made from them.")

print("\n" + "=" * 96)
print("Q6 — OWN matched nulls for the two cells FINDINGS quotes (B5 and R1), + null money")
F_all = fl.daily_flow(ev, cal_full, None)
d20a = fl.dose(F_all, adv, 20).reindex(cal)
cells = {"B5 flow d20^ALL>0": (d20a > 0).astype(float).where(d20a.notna()),
         "R1 flow d20^E1<0": (d20 < 0).astype(float).where(d20.notna())}
for nm, s_ in cells.items():
    b_ = fl.run_book(e1, s_, lag=2, level="MEDIAN", t2=True)
    nl = [fl.run_book(e1, fl.spell_null(s_, k), lag=2, level="MEDIAN", t2=True) for k in range(200)]
    for lab, kw in (("ALL", {}), ("TRAIN", dict(hi=fl.SPLIT)), ("TEST", dict(lo=TESTLO))):
        bb = fl.metrics(b_["net"], **kw)["cagr"]
        nn = np.array([fl.metrics(x["net"], **kw)["cagr"] for x in nl])
        print(f"  {nm:20s} {lab:5s} book {bb:+.2%} vs OWN null {nn.mean():+.2%} (sd {nn.std():.2%}) "
              f"-> excess {bb-nn.mean():+.2%}, z {(bb-nn.mean())/nn.std():+.2f}, pct {100*(nn<bb).mean():.0f}%")
    print(f"    (book switches {b_['switches']} / exposure {b_['pos'].mean():.3f} · "
          f"null {np.mean([x['switches'] for x in nl]):.1f} / {np.mean([x['pos'].mean() for x in nl]):.3f})")
nl0 = [fl.run_book(e1, fl.spell_null(st, k), lag=2, level="MEDIAN", t2=True) for k in range(200)]
mm = np.array([fl.metrics(x["net"])["money"] for x in nl0])
print(f"  PRIMARY's matched null, 100tr -> median {np.median(mm):,.0f} tr  "
      f"[p10 {np.percentile(mm,10):,.0f} · p90 {np.percentile(mm,90):,.0f}]  (book 104 tr, hold 379 tr)")
