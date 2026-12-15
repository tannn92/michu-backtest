"""vn-etf-overlay-2026-09 — post-TEST diagnostics. Downgrade-only; no parameter tuning.

Adds to the frozen battery (PREREG §8):
  E1  drawdown-EPISODE decomposition (is the DD-reduction one episode or many?)
  E2  no-look-ahead probe (cheat lag=0 must vastly outperform BASE)
  E3  ETF-vs-index microstructure: horizon-dependent tracking, residual AR(1)
  E4  cost-bracket T1/T2 table + the WORST-cost hold benchmark
  E5  2026 YTD forensics (the overlay's live-relevant bad year)
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

pd.set_option("display.width", 220)

p = H.load("E1VFVN30")
sig = H.sma_signal(p["close"], 200)
bk = H.run_book(p, sig, 2, "MEDIAN", "A")
ev = bk["ev"]
net, hold = bk["net"], H.hold_book(p, ev, "MEDIAN", "A")

print("=" * 100)
print("E1 — DRAWDOWN-EPISODE DECOMPOSITION (hold benchmark defines the episodes)")
print("=" * 100)
eqh = (1 + hold).cumprod()
eqo = (1 + net).cumprod()
peak, pk_i, rows, live = eqh.iloc[0], eqh.index[0], [], False
tr, tr_i = eqh.iloc[0], eqh.index[0]
for t, v in eqh.items():
    if v > peak:
        if live:
            rec = t
            rows.append((pk_i, tr_i, rec))
            live = False
        peak, pk_i, tr, tr_i = v, t, v, t
    else:
        if v < tr:
            tr, tr_i = v, t
        if not live and tr / peak - 1.0 <= -0.15:
            live = True
if live:
    rows.append((pk_i, tr_i, eqh.index[-1]))
out = []
for pk_i, tr_i, rec in rows:
    hd = eqh.loc[tr_i] / eqh.loc[pk_i] - 1
    seg_o = net.loc[pk_i:tr_i]
    ov_same = (1 + seg_o).prod() - 1
    ov_dd = H.maxdd(net.loc[pk_i:rec])
    out.append(dict(peak=str(pk_i.date()), trough=str(tr_i.date()), recovered=str(rec.date()),
                    months=round((tr_i - pk_i).days / 30.44, 1),
                    hold_dd_pct=round(hd * 100, 2),
                    overlay_ret_same_window_pct=round(ov_same * 100, 2),
                    overlay_maxdd_peak_to_recovery_pct=round(ov_dd * 100, 2),
                    saved_pp=round((ov_same - hd) * 100, 2)))
print(pd.DataFrame(out).to_string(index=False))
print(f"\n  episodes with hold DD >= 15%: {len(out)}   overlay ahead in "
      f"{sum(1 for r in out if r['saved_pp'] > 0)}/{len(out)}")

print("\n" + "=" * 100)
print("E2 — NO-LOOK-AHEAD PROBE (mandatory lab practice)")
print("=" * 100)
for lag, lbl in ((0, "CHEAT shift(0) — same-day close decides AND earns"),
                 (1, "FAST  shift(1)"), (2, "BASE  shift(2) = PRIMARY"),
                 (3, "SLOW  shift(3)"), (5, "shift(5)"), (10, "shift(10)")):
    if lag == 0:
        pos = sig.copy()                       # cheat: signal_t earns r_t
        gross = (pos * p["r"]).reindex(ev).dropna()
        s = H.summarise(gross)
        print(f"  {lbl:52s} Sharpe={s['sharpe']:.3f} ann={s['ann']*100:6.2f}% "
              f"maxDD={s['maxdd']*100:7.2f}%   (GROSS, no cost)")
        continue
    b = H.run_book(p, sig, lag, "MEDIAN", "A")
    s = H.summarise(b["net"])
    print(f"  {lbl:52s} Sharpe={s['sharpe']:.3f} ann={s['ann']*100:6.2f}% "
          f"maxDD={s['maxdd']*100:7.2f}%   sw={b['switches']}")
print("  read: the cheat must be VASTLY better and the decay must be monotone-ish; a flat"
      "\n        profile across shifts would mean the signal is not actually timing anything.")

print("\n" + "=" * 100)
print("E3 — ETF-vs-INDEX MICROSTRUCTURE (why the tracking error looks alarming)")
print("=" * 100)
fs = sorted(glob.glob(os.path.join(H.STORE, "VN30", "1d", "*.parquet")))
v = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("ts")
v["dt"] = pd.to_datetime(v["ts"], unit="ms")
v = v[v.volume > 0].set_index("dt").sort_index()
j = pd.DataFrame({"e": p["close"], "i": v["close"]}).dropna()
re_ = j.e.pct_change(fill_method=None)
ri_ = j.i.pct_change(fill_method=None)
d = (re_ - ri_).dropna()
tab = []
for f_, lab in ((1, "daily"), (5, "weekly"), (21, "monthly"), (63, "quarterly")):
    a = j.e.resample(f"{f_}D").last().pct_change(fill_method=None)
    b = j.i.resample(f"{f_}D").last().pct_change(fill_method=None)
    m = pd.concat([a, b], axis=1).dropna()
    tab.append(dict(horizon=lab, corr=round(float(m.iloc[:, 0].corr(m.iloc[:, 1])), 4),
                    te_ann_pct=round(float((m.iloc[:, 0] - m.iloc[:, 1]).std()
                                           * np.sqrt(252 / f_) * 100), 2)))
print(pd.DataFrame(tab).to_string(index=False))
print(f"  residual AR(1) = {d.autocorr(1):.4f}  (strongly negative => mean-reverting "
      f"microstructure noise, not persistent tracking failure)")
print(f"  ETF close unchanged on {(j.e.diff()==0).mean()*100:.2f}% of days vs index "
      f"{(j.i.diff()==0).mean()*100:.2f}%  => the ETF close is a last-matched print, not NAV")
print(f"  ann vol: ETF {re_.std()*np.sqrt(252)*100:.2f}%  index {ri_.std()*np.sqrt(252)*100:.2f}%"
      f"  => +{(re_.std()-ri_.std())*np.sqrt(252)*100:.2f} pp of NON-informative excess vol")
print("  per-year:")
for y, g in j.groupby(j.index.year):
    a = g.e.pct_change(fill_method=None)
    b = g.i.pct_change(fill_method=None)
    dd = (a - b).dropna()
    if len(dd) < 50:
        continue
    print(f"    {y}: corr={a.corr(b):.3f} TE_ann%={dd.std()*np.sqrt(252)*100:6.2f} "
          f"unchanged_close={(g.e.diff()==0).mean()*100:5.1f}% "
          f"med_turnover={float((g.close if 'close' in g else g.e).mul(0).median() or 0):.0f}"
          .replace(" med_turnover=0", ""))

print("\n" + "=" * 100)
print("E4 — COST BRACKET, WITH THE MATCHING HOLD BENCHMARK AND T1/T2 AT EACH LEVEL")
print("=" * 100)
rows = []
for lvl in ("BEST", "MEDIAN", "WORST"):
    b = H.run_book(p, sig, 2, lvl, "A")
    hd = H.hold_book(p, b["ev"], lvl, "A")
    h1, h2 = H.halves(b["ev"])
    so, sh = H.summarise(b["net"]), H.summarise(hd)
    rows.append(dict(level=lvl,
                     rt_cost_pct=round((b["c_buy"] + b["c_sell"]) * 100, 3),
                     ov_sharpe=round(so["sharpe"], 3), hd_sharpe=round(sh["sharpe"], 3),
                     ov_ann=round(so["ann"] * 100, 2), hd_ann=round(sh["ann"] * 100, 2),
                     ov_dd=round(so["maxdd"] * 100, 2), hd_dd=round(sh["maxdd"] * 100, 2),
                     cost_pct_yr=round(b["cost_total"] / (len(b["ev"]) / 252) * 100, 2),
                     T1=bool(H.maxdd(b["net"].loc[h1]) > H.maxdd(hd.loc[h1])
                             and H.maxdd(b["net"].loc[h2]) > H.maxdd(hd.loc[h2])),
                     T2=bool(so["sharpe"] >= sh["sharpe"] - 0.10)))
# x2 of MEDIAN
c0, s0, t0 = H.COMMISSION["MEDIAN"], H.SPREAD_HALF["A"]["MEDIAN"], H.SELL_TAX
H.COMMISSION["MEDIAN"], H.SPREAD_HALF["A"]["MEDIAN"], H.SELL_TAX = c0 * 2, s0 * 2, t0 * 2
b = H.run_book(p, sig, 2, "MEDIAN", "A")
hd = H.hold_book(p, b["ev"], "MEDIAN", "A")
h1, h2 = H.halves(b["ev"])
so, sh = H.summarise(b["net"]), H.summarise(hd)
rows.append(dict(level="MEDIAN x2", rt_cost_pct=round((b["c_buy"] + b["c_sell"]) * 100, 3),
                 ov_sharpe=round(so["sharpe"], 3), hd_sharpe=round(sh["sharpe"], 3),
                 ov_ann=round(so["ann"] * 100, 2), hd_ann=round(sh["ann"] * 100, 2),
                 ov_dd=round(so["maxdd"] * 100, 2), hd_dd=round(sh["maxdd"] * 100, 2),
                 cost_pct_yr=round(b["cost_total"] / (len(b["ev"]) / 252) * 100, 2),
                 T1=bool(H.maxdd(b["net"].loc[h1]) > H.maxdd(hd.loc[h1])
                         and H.maxdd(b["net"].loc[h2]) > H.maxdd(hd.loc[h2])),
                 T2=bool(so["sharpe"] >= sh["sharpe"] - 0.10)))
H.COMMISSION["MEDIAN"], H.SPREAD_HALF["A"]["MEDIAN"], H.SELL_TAX = c0, s0, t0
# break-even: what RT cost kills T2?
print(pd.DataFrame(rows).to_string(index=False))
print("\n  break-even ladder (spread_half swept, commission fixed 0.15%, tax 0.10%):")
for hspread in (0.0005, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05):
    H.SPREAD_HALF["A"]["MEDIAN"] = hspread
    b = H.run_book(p, sig, 2, "MEDIAN", "A")
    hd = H.hold_book(p, b["ev"], "MEDIAN", "A")
    so, sh = H.summarise(b["net"]), H.summarise(hd)
    print(f"    half-spread {hspread*100:5.2f}% (RT {(b['c_buy']+b['c_sell'])*100:5.2f}%): "
          f"overlay Sharpe {so['sharpe']:.3f} vs hold {sh['sharpe']:.3f}  "
          f"T2={'PASS' if so['sharpe'] >= sh['sharpe']-0.10 else 'FAIL'}  "
          f"ann {so['ann']*100:5.2f}%")
H.SPREAD_HALF["A"]["MEDIAN"] = s0

print("\n" + "=" * 100)
print("E5 — 2026 YTD FORENSICS (the overlay's live-relevant bad year)")
print("=" * 100)
y26 = ev[ev.year == 2026]
pos26 = bk["pos"].loc[y26]
flips = pos26[pos26 != pos26.shift(1)].dropna()
print(f"  2026 overlay {((1+net.loc[y26]).prod()-1)*100:.2f}%  vs hold "
      f"{((1+hold.loc[y26]).prod()-1)*100:.2f}%   time-in-market {pos26.mean()*100:.1f}%")
print(f"  switches in 2026: {int((pos26.diff().abs()).sum())}  "
      f"cost paid 2026 ~{int((pos26.diff().abs()).sum())*0.25:.2f}%")
print("  state flips (first day of each new state):")
print("    " + ", ".join(f"{t.date()}->{'LONG' if x==1 else 'FLAT'}" for t, x in flips.items()))
print(f"\n  same for the S-IDX (VN30-signal) book:")
isig = H.sma_signal(v["close"], 200).reindex(p.index).ffill(limit=1)
bi = H.run_book(p, isig, 2, "MEDIAN", "A")
y26i = bi["ev"][bi["ev"].year == 2026]
print(f"    2026 S-IDX overlay {((1+bi['net'].loc[y26i]).prod()-1)*100:.2f}%  "
      f"switches {int(bi['pos'].loc[y26i].diff().abs().sum())}")
