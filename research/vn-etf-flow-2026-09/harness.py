"""vn-etf-flow-2026-09 — harness. Implements PREREG.md EXACTLY. Runs ONCE.

PREREG sha256 09f9f739c623ec2dc44e1e10f290b8be5cece8b7f9add864194c5b0f0dfe308d

Calendar convention (frozen here, reported in §1): the master calendar is the VN30 index
session list; the ETF book is evaluated on `VN30 sessions INTERSECT E1VFVN30 sessions`
(22 of 2 908 VN30 sessions have no E1VFVN30 print, all in 2016) — no price is ever
fabricated. Signal-level looks (BAR-A) use the full VN30 calendar.

Usage:  .venv/bin/python research/vn-etf-flow-2026-09/harness.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "research", "opus5-sweep-2026-08", "vn-factors"),
          os.path.join(ROOT, "research", "vn-graveyard-transfer-2026-09")):
    if p not in sys.path:
        sys.path.insert(0, p)

import flowlib as fl                                                            # noqa: E402

pd.set_option("display.width", 230)
pd.set_option("display.max_columns", 60)

T0 = time.time()
OUT = []
ROWS = []
CELL = {}            # name -> daily net series (for DSR trial pool)
NSEED = 200
XS_SEEDS = 60

# SMOKE=1: exercise every code path on TRAIN DATA ONLY (window truncated at the frozen
# split, a fake earlier split inside TRAIN). The real TEST half is never read. This is how
# the "TEST runs once" rule is honoured while still debugging the harness.
SMOKE = os.environ.get("SMOKE") == "1"
if SMOKE:
    fl.WIN_END = pd.Timestamp("2019-10-17")
    fl.SPLIT = pd.Timestamp("2017-06-30")
    NSEED = 5
    XS_SEEDS = 3


def out(s=""):
    print(s, flush=True)
    OUT.append(str(s))


def sec(t):
    out("\n" + "=" * 104)
    out(t)
    out("=" * 104)


def money(m):
    return f"{m:,.0f} tr"


# =============================================================================
sec("SECTION 0 — DATA GATE (PREREG §2)")
gate = {}
man = os.path.join(ROOT, "data_store", "stock_vn_alt", "_meta", "manifest.jsonl")
done = False
if os.path.exists(man):
    for line in open(man):
        try:
            j = json.loads(line)
        except Exception:
            continue
        if j.get("event") == "done" and j.get("group") == "vsdc":
            done = True
gate["vsdc_done_marker"] = done

px_all = {}
for s in ["VN30", "VNINDEX", "E1VFVN30", "FUEVFVND", "FUEMAV30", "FUEKIV30", "FUESSV30",
          "FUESSVFL", "FUEVN100", "FUESSV50", "FUEDCMID", "FUEIP100", "FUEKIVFS", "FUEABVND"]:
    d = fl.load_px(s)
    if d is not None:
        px_all[s] = d
vn30 = px_all["VN30"]
cal_full = vn30.index
sessions = sorted(set(pd.DatetimeIndex(cal_full).date))

ev = fl.vsdc_events(sessions, cal_full, px_all)
gate["e1_last_usable"] = str(ev.loc[ev["sym"] == "E1VFVN30", "uf"].max().date())
gate["vn30_last_bar"] = str(vn30.index.max().date())
gate["e1_last_bar"] = str(px_all["E1VFVN30"].index.max().date())
mf = fl.member_frames(cal_full)
gate["n_membership_snapshots"] = len(mf["eff"])
gate["n_members_last"] = len(mf["members"][mf["eff"][-1]])
gate["PASS"] = bool(done and gate["e1_last_usable"] >= "2026-08-28"
                    and gate["vn30_last_bar"] >= "2026-08-28"
                    and gate["e1_last_bar"] >= "2026-08-28"
                    and gate["n_membership_snapshots"] >= 30 and gate["n_members_last"] == 30)
for k, v in gate.items():
    out(f"  {k:26s} {v}")
if not gate["PASS"]:
    out("  GATE FAILED -> BLOCKED-DATA, no numbers computed.")
    sys.exit(1)

# =============================================================================
sec("SECTION 1 — FLOW SERIES + QC (PREREG §4)")
adv, fnet, W = fl.basket_series(mf, cal_full)
F_e1 = fl.daily_flow(ev, cal_full, ["E1VFVN30"])
F_all = fl.daily_flow(ev, cal_full, None)
F_v30 = fl.daily_flow(ev, cal_full, fl.VN30_TRACKERS)

cal = cal_full[(cal_full >= fl.WIN_START) & (cal_full <= fl.WIN_END)]
e1 = px_all["E1VFVN30"].copy()
cal_e1 = cal.intersection(e1.index)
e1 = e1.loc[cal_e1].copy()
e1["r"] = e1["close"] / e1["close"].shift(1) - 1.0
e1.loc[e1.index[0], "r"] = 0.0

out(f"  window {cal[0].date()} .. {cal[-1].date()}  VN30 sessions {len(cal)}  "
    f"E1VFVN30 sessions {len(cal_e1)}  (dropped {len(cal) - len(cal_e1)} with no ETF print)")
out(f"  notices parse_ok&swap {len(ev)}  ETFs {ev['sym'].nunique()}  "
    f"no ETF close (dropped) {int(ev['flow_vnd'].isna().sum())}  usable_from NaT {int(ev['uf'].isna().sum())}")
inwin = ev[(ev["uf"] >= cal[0]) & (ev["uf"] <= cal[-1])]
out(f"  in-window notices {len(inwin)}  sessions with >=1 notice: ALL {(fl.daily_flow(ev, cal) != 0).mean():.3f}"
    f"  E1 {(F_e1.reindex(cal) != 0).mean():.3f}")
out(f"  ADV60 VN30 basket (ty VND): median {adv.reindex(cal).median()/1e9:,.0f}  "
    f"mean {adv.reindex(cal).mean()/1e9:,.0f}  last {adv.reindex(cal).iloc[-1]/1e9:,.0f}")

D = {}
for nm, F in (("E1", F_e1), ("ALL", F_all), ("V30", F_v30)):
    for k in (5, 20):
        D[f"{nm}{k}"] = fl.dose(F, adv, k).reindex(cal)
for k, v in D.items():
    out(f"  dose d{k:5s} sd {v.std():.3f}  min {v.min():+.3f}  max {v.max():+.3f}  "
        f"share>0 {(v > 0).mean():.3f}  ac(20) {v.autocorr(20):+.3f}")

TR = (cal >= fl.WIN_START) & (cal <= fl.SPLIT)
TE = (cal > fl.SPLIT) & (cal <= fl.WIN_END)
out(f"  split: TRAIN {cal[TR][0].date()}..{cal[TR][-1].date()} n={TR.sum()} ({TR.sum()/252:.2f} y) · "
    f"TEST {cal[TE][0].date()}..{cal[TE][-1].date()} n={TE.sum()} ({TE.sum()/252:.2f} y)")

# =============================================================================
sec("SECTION 2 — BAR-A: SIGNAL LEVEL (PREREG §7 A1-A6)")
vc = vn30["close"].reindex(cal)
FWD = {h: (vc.shift(-h) / vc - 1.0) for h in (5, 20)}
MOM = {h: (vc / vc.shift(h) - 1.0) for h in (5, 20)}
fore20 = (fnet.reindex(cal).rolling(20, min_periods=20).sum() / adv.reindex(cal))

def spread_halves(sig, h):
    o = {}
    for lab, m in (("TRAIN", TR), ("TEST", TE)):
        o[lab] = fl.quintile_spread(sig[m], FWD[h][m])
    o["ALL"] = fl.quintile_spread(sig, FWD[h])
    return o

def null_spread(sig, h, block, seeds=NSEED, kind="block"):
    o = {"TRAIN": [], "TEST": [], "ALL": []}
    for s in range(seeds):
        z = fl.block_bootstrap(sig, block, s) if kind == "block" else fl.rotation_null(sig, s)
        for lab, m in (("TRAIN", TR), ("TEST", TE), ("ALL", slice(None))):
            mm = m if lab != "ALL" else np.ones(len(sig), dtype=bool)
            v = fl.quintile_spread(z[mm], FWD[h][mm])["spread"]
            o[lab].append(v)
    return {k: (float(np.nanmean(v)), float(np.nanstd(v))) for k, v in o.items()}

def ann_from_h(x, h):
    return np.nan if not np.isfinite(x) else (1 + x) ** (252.0 / h) - 1.0

A = {}
for tag, sig, h in (("A1 d20^E1 h=20", D["E120"], 20), ("A2 d5^E1 h=5", D["E15"], 5)):
    sp = spread_halves(sig, h)
    nl = null_spread(sig, h, h)
    out(f"\n  [{tag}] quintile spread of forward VN30 return (Q5-Q1)")
    for lab in ("TRAIN", "TEST", "ALL"):
        mu, sd = nl[lab]
        z = (sp[lab]["spread"] - mu) / sd if sd else np.nan
        out(f"    {lab:5s} n={sp[lab]['n']:5d}  spread {sp[lab]['spread']:+.4f} "
            f"({ann_from_h(sp[lab]['spread'], h):+.1%}/yr)  Q5 {sp[lab]['top']:+.4f} Q1 {sp[lab]['bot']:+.4f} "
            f"| null {mu:+.4f} sd {sd:.4f} -> z {z:+.2f}")
    A[tag] = dict(sp=sp, nl=nl, h=h)

# rotation null (context, not the frozen bar)
nl_rot = null_spread(D["E120"], 20, 20, seeds=NSEED, kind="rotation")
out(f"\n  [context] rotation null for A1: TRAIN {nl_rot['TRAIN'][0]:+.4f}±{nl_rot['TRAIN'][1]:.4f} "
    f"TEST {nl_rot['TEST'][0]:+.4f}±{nl_rot['TEST'][1]:.4f}")

# A3 IC
out("\n  [A3] Spearman IC of the dose vs forward VN30 return")
for h, sig in ((20, D["E120"]), (5, D["E15"])):
    for lab, m in (("TRAIN", TR), ("TEST", TE)):
        d = pd.DataFrame({"s": sig[m], "f": FWD[h][m]}).dropna()
        ic = d["s"].rank().corr(d["f"].rank())          # Spearman (no scipy in env)
        boots = []
        for s in range(NSEED):
            z = fl.block_bootstrap(sig, h, s)
            dd = pd.DataFrame({"s": z[m], "f": FWD[h][m]}).dropna()
            boots.append(dd["s"].rank().corr(dd["f"].rank()))
        mu, sd = float(np.nanmean(boots)), float(np.nanstd(boots))
        out(f"    h={h:2d} {lab:5s} IC {ic:+.4f}  null {mu:+.4f} sd {sd:.4f} -> z {(ic-mu)/sd:+.2f}")

# A4 G2(g) PRICE-BASELINE CONTROL
out("\n  [A4] G2(g) PRICE-BASELINE CONTROL — can a price-only variable reproduce the spread?")
A4 = {}
for pname, psig in (("mom20(VN30)", MOM[20]), ("mom5(VN30)", MOM[5])):
    sp = spread_halves(psig, 20)
    for lab in ("TRAIN", "TEST", "ALL"):
        base = A["A1 d20^E1 h=20"]["sp"][lab]["spread"]
        rep = sp[lab]["spread"] / base if abs(base) > 1e-9 else np.nan
        scorable = base > 0
        A4[(pname, lab)] = dict(spread=sp[lab]["spread"], repro=rep, scorable=scorable)
        out(f"    {pname:12s} {lab:5s} spread {sp[lab]['spread']:+.4f} vs flow {base:+.4f} -> "
            f"reproduces {rep:+.0%}" + ("" if scorable else "   [NOT SCORABLE: flow gap <= 0 (rule 7k)]"))

# A5 residualisation
out("\n  [A5] residualise the dose on mom5 + mom20 + foreign20 (discretionary flow) and re-run A1")
XY = pd.DataFrame({"d": D["E120"], "m5": MOM[5], "m20": MOM[20], "f20": fore20}).dropna()
X = np.column_stack([np.ones(len(XY)), XY["m5"], XY["m20"], XY["f20"]])
beta, *_ = np.linalg.lstsq(X, XY["d"].values, rcond=None)
resid = pd.Series(XY["d"].values - X @ beta, index=XY.index).reindex(cal)
r2 = 1 - np.var(XY["d"].values - X @ beta) / np.var(XY["d"].values)
out(f"    OLS d20 ~ 1 + mom5 + mom20 + foreign20 : R2 {r2:.4f}  beta {np.round(beta, 4).tolist()}  n={len(XY)}")
sp_res = spread_halves(resid, 20)
nl_res = null_spread(resid.fillna(0.0), 20, 20)
RET_A5 = {}
for lab in ("TRAIN", "TEST", "ALL"):
    base = A["A1 d20^E1 h=20"]["sp"][lab]["spread"]
    ret = sp_res[lab]["spread"] / base if abs(base) > 1e-9 else np.nan
    mu, sd = nl_res[lab]
    RET_A5[lab] = ret
    out(f"    {lab:5s} residual spread {sp_res[lab]['spread']:+.4f} (null {mu:+.4f} sd {sd:.4f} "
        f"z {(sp_res[lab]['spread']-mu)/sd if sd else np.nan:+.2f}) -> retains {ret:+.0%} of the raw gap")
# also: partial correlation of the raw dose with mom20 (how much of it IS price?)
cc = pd.DataFrame({"d": D["E120"], "m20": MOM[20], "m5": MOM[5], "f20": fore20}).dropna().corr()
out(f"    corr(d20, mom20) = {cc.loc['d','m20']:+.3f} · corr(d20, mom5) = {cc.loc['d','m5']:+.3f} "
    f"· corr(d20, foreign20) = {cc.loc['d','f20']:+.3f}")

# =============================================================================
sec("SECTION 3 — BAR-B: THE BOOK (PREREG §7 B1-B11)")
state_prim = (D["E120"] > 0).astype(float).where(D["E120"].notna())
STATES = {
    "B1 flow d20^E1>0": state_prim,
    "B5 flow d20^ALL>0": (D["ALL20"] > 0).astype(float).where(D["ALL20"].notna()),
    "B6 flow d20^V30>0": (D["V3020"] > 0).astype(float).where(D["V3020"].notna()),
    "B7 flow d5^E1>0": (D["E15"] > 0).astype(float).where(D["E15"].notna()),
}
sma = vn30["close"].rolling(200, min_periods=200).mean()
state_sma = (vn30["close"] > sma).astype(float).where(sma.notna()).reindex(cal)
STATES["B3 SMA200(VN30) overlay"] = state_sma
STATES["B8b SMA200 AND flow>0"] = ((state_sma > 0.5) & (state_prim > 0.5)).astype(float).where(
    state_sma.notna() & state_prim.notna())
STATES["B8c SMA200 OR flow>0"] = ((state_sma > 0.5) | (state_prim > 0.5)).astype(float).where(
    state_sma.notna() & state_prim.notna())
STATES["R1 flow d20^E1<0 (H-reverse)"] = (D["E120"] < 0).astype(float).where(D["E120"].notna())
# CONTROL (not an independent trial): the book-level twin of G2(g) — a price-only timing
# rule with the same shape. If this reproduces the flow book, the flow book is momentum.
STATES["C1 price control mom20(VN30)>0"] = (MOM[20] > 0).astype(float).where(MOM[20].notna())

BK, MET = {}, {}
hold = fl.hold_book(e1)
BK["B2 hold E1VFVN30"] = dict(net=hold, switches=1, pos=pd.Series(1.0, index=e1.index))
for k, st in STATES.items():
    BK[k] = fl.run_book(e1, st, lag=2, level="MEDIAN", t2=True)

def report(name, bk, years=False):
    net = bk["net"]
    m = fl.metrics(net)
    a = fl.metrics(net, hi=fl.SPLIT)
    b = fl.metrics(net, lo=fl.SPLIT + pd.Timedelta(days=1))
    yrs = len(net) / fl.ANN
    row = dict(look=name, n_days=m["n"], sharpe=round(m["sharpe"], 3),
               cagr_pct=round(m["cagr"] * 100, 2), maxdd_pct=round(m["maxdd"] * 100, 2),
               money_tr=round(m["money"], 1),
               sharpe_train=round(a["sharpe"], 3), sharpe_test=round(b["sharpe"], 3),
               cagr_train_pct=round(a["cagr"] * 100, 2), cagr_test_pct=round(b["cagr"] * 100, 2),
               dd_train_pct=round(a["maxdd"] * 100, 2), dd_test_pct=round(b["maxdd"] * 100, 2),
               money_train_tr=round(a["money"], 1), money_test_tr=round(b["money"], 1),
               switches=bk.get("switches"), sw_yr=round(bk.get("switches", 0) / yrs, 2),
               expo_pct=round(float(bk["pos"].mean()) * 100, 1),
               t2_blocked=bk.get("n_blocked", 0))
    ROWS.append(row)
    MET[name] = dict(all=m, train=a, test=b, row=row)
    CELL[name] = net
    out(f"\n  [{name}]")
    out(f"    ALL   Sharpe {m['sharpe']:+.3f}  CAGR {m['cagr']:+.2%}  maxDD {m['maxdd']:.1%}  "
        f"100tr -> {money(m['money'])}  expo {row['expo_pct']}%  switches {row['switches']} ({row['sw_yr']}/yr)"
        f"  T+2 blocked {row['t2_blocked']}")
    out(f"    TRAIN Sharpe {a['sharpe']:+.3f}  CAGR {a['cagr']:+.2%}  maxDD {a['maxdd']:.1%}  "
        f"100tr -> {money(a['money'])}")
    out(f"    TEST  Sharpe {b['sharpe']:+.3f}  CAGR {b['cagr']:+.2%}  maxDD {b['maxdd']:.1%}  "
        f"100tr -> {money(b['money'])}")
    if years:
        out(fl.per_year(net).to_string().replace("\n", "\n      "))
    return row

for k in ["B1 flow d20^E1>0", "B2 hold E1VFVN30", "B3 SMA200(VN30) overlay",
          "B5 flow d20^ALL>0", "B6 flow d20^V30>0", "B7 flow d5^E1>0",
          "B8b SMA200 AND flow>0", "B8c SMA200 OR flow>0", "R1 flow d20^E1<0 (H-reverse)",
          "C1 price control mom20(VN30)>0"]:
    report(k, BK[k], years=(k in ("B1 flow d20^E1>0", "B2 hold E1VFVN30", "B3 SMA200(VN30) overlay")))

# ---- B4 matched null (rule 7k) ----------------------------------------------
out("\n  [B4] MATCHED NULL (7k): the PRIMARY state's spells re-ordered — identical exposure "
    f"days AND identical switch count; {NSEED} seeds")
nulls, nulls70 = [], []
null_states = [fl.spell_null(state_prim, s) for s in range(NSEED)]
for z in null_states:
    nulls.append(fl.run_book(e1, z, lag=2, level="MEDIAN", t2=True))
    nulls70.append(fl.run_book(e1, z, lag=2, level="BPS70", t2=True))
null_net = pd.concat([n["net"] for n in nulls], axis=1)
NT = {}
for lab, kw in (("ALL", {}), ("TRAIN", dict(hi=fl.SPLIT)), ("TEST", dict(lo=fl.SPLIT + pd.Timedelta(days=1)))):
    cg = np.array([fl.metrics(n["net"], **kw)["cagr"] for n in nulls])
    sh = np.array([fl.metrics(n["net"], **kw)["sharpe"] for n in nulls])
    NT[lab] = (float(np.nanmean(cg)), float(np.nanstd(cg)), float(np.nanmean(sh)))
    b = MET["B1 flow d20^E1>0"][lab.lower() if lab != "ALL" else "all"]
    out(f"    {lab:5s} book CAGR {b['cagr']:+.2%} vs null {NT[lab][0]:+.2%} (sd {NT[lab][1]:.2%}) "
        f"-> excess {b['cagr']-NT[lab][0]:+.2%}, z {(b['cagr']-NT[lab][0])/NT[lab][1]:+.2f} · "
        f"Sharpe {b['sharpe']:+.3f} vs null {NT[lab][2]:+.3f}")
out(f"    turnover check (7k): book switches {BK['B1 flow d20^E1>0']['switches']} · "
    f"null switches {np.mean([n['switches'] for n in nulls]):.1f} (identical by construction) · "
    f"book exposure {BK['B1 flow d20^E1>0']['pos'].mean():.3f} vs null "
    f"{np.mean([n['pos'].mean() for n in nulls]):.3f}")

# ---- B8a redundancy ----------------------------------------------------------
out("\n  [B8a] REDUNDANCY with the franchise SMA200(VN30) overlay")
j = pd.DataFrame({"flow": state_prim, "sma": state_sma}).dropna()
out(f"    corr(states) {j['flow'].corr(j['sma']):+.3f} · agreement {float((j['flow'] == j['sma']).mean()):.3f} "
    f"· flow long {j['flow'].mean():.3f} / SMA long {j['sma'].mean():.3f} · n={len(j)}")
cn = pd.DataFrame({"flow": BK["B1 flow d20^E1>0"]["net"], "sma": BK["B3 SMA200(VN30) overlay"]["net"]}).dropna()
out(f"    corr(daily net pnl) {cn['flow'].corr(cn['sma']):+.3f}")
for k in ("B8b SMA200 AND flow>0", "B8c SMA200 OR flow>0"):
    d = MET[k]["all"]["cagr"] - MET["B3 SMA200(VN30) overlay"]["all"]["cagr"]
    dte = MET[k]["test"]["cagr"] - MET["B3 SMA200(VN30) overlay"]["test"]["cagr"]
    out(f"    {k}: vs overlay alone  ALL {d:+.2%}/yr  TEST {dte:+.2%}/yr  "
        f"maxDD {MET[k]['all']['maxdd']:.1%} vs {MET['B3 SMA200(VN30) overlay']['all']['maxdd']:.1%}")

out("\n  [C1 vs B1] book-level price control (G2(g) at the money level)")
for lab in ("all", "train", "test"):
    bb, cc_ = MET["B1 flow d20^E1>0"][lab], MET["C1 price control mom20(VN30)>0"][lab]
    out(f"    {lab.upper():5s} flow CAGR {bb['cagr']:+.2%} (Sharpe {bb['sharpe']:+.3f}) vs "
        f"price-only mom20 {cc_['cagr']:+.2%} (Sharpe {cc_['sharpe']:+.3f})")
js = pd.DataFrame({"flow": state_prim, "mom": STATES["C1 price control mom20(VN30)>0"]}).dropna()
out(f"    corr(flow state, mom20 state) {js['flow'].corr(js['mom']):+.3f} · agreement "
    f"{float((js['flow'] == js['mom']).mean()):.3f}")

# ---- B9 sensitivities (nested, not DSR trials) -------------------------------
out("\n  [B9] SENSITIVITY (nested cells — not counted as independent trials)")
SENS = {}
for tag, kw in (("cost RT 70bps", dict(level="BPS70")),
                ("lag FAST(shift1)", dict(lag=1)),
                ("lag SLOW(shift3)=delay+1", dict(lag=3)),
                ("T+2 OFF", dict(t2=False)),
                ("zero cost (gross)", dict(zero_cost=True))):
    kk = dict(lag=2, level="MEDIAN", t2=True)
    kk.update(kw)
    b = fl.run_book(e1, state_prim, **kk)
    SENS[tag] = b
    CELL["S " + tag] = b["net"]
    m, mt = fl.metrics(b["net"]), fl.metrics(b["net"], lo=fl.SPLIT + pd.Timedelta(days=1))
    ROWS.append(dict(look="S " + tag, n_days=m["n"], sharpe=round(m["sharpe"], 3),
                     cagr_pct=round(m["cagr"] * 100, 2), maxdd_pct=round(m["maxdd"] * 100, 2),
                     money_tr=round(m["money"], 1), cagr_test_pct=round(mt["cagr"] * 100, 2),
                     switches=b["switches"], expo_pct=round(float(b["pos"].mean()) * 100, 1)))
    out(f"    {tag:26s} Sharpe {m['sharpe']:+.3f}  CAGR {m['cagr']:+.2%}  TEST {mt['cagr']:+.2%}  "
        f"maxDD {m['maxdd']:.1%}  100tr -> {money(m['money'])}")

# rule 7i: does a friction HELP?
base_c = fl.metrics(BK["B1 flow d20^E1>0"]["net"])["cagr"]
helps = {t: fl.metrics(b["net"])["cagr"] - base_c for t, b in SENS.items()
         if t in ("lag SLOW(shift3)=delay+1", "T+2 OFF")}
friction_helps = (helps.get("lag SLOW(shift3)=delay+1", -1) > 0) or (helps.get("T+2 OFF", 1) < 0)
out(f"    rule 7i trigger: SLOW-minus-BASE {helps.get('lag SLOW(shift3)=delay+1', float('nan')):+.2%}/yr · "
    f"T+2-OFF-minus-BASE {helps.get('T+2 OFF', float('nan')):+.2%}/yr -> friction helps = {friction_helps}")
out("\n  [B10] 7i FILL BRACKET (always reported)")
BRACKET = {}
for fk in ("CLOSE", "OPEN", "ADVERSE", "FAVOURABLE"):
    b = fl.run_book(e1, state_prim, lag=2, level="MEDIAN", t2=True, fill=fk)
    BRACKET[fk] = fl.metrics(b["net"])
    mt = fl.metrics(b["net"], lo=fl.SPLIT + pd.Timedelta(days=1))
    out(f"    fill {fk:11s} CAGR {BRACKET[fk]['cagr']:+.2%}  TEST {mt['cagr']:+.2%}  "
        f"Sharpe {BRACKET[fk]['sharpe']:+.3f}  100tr -> {money(BRACKET[fk]['money'])}")

# ---- B11 ex-2020&21 + crash strip -------------------------------------------
out("\n  [B11] ex-2020&21 (calendar years dropped, remainder re-compounded) + crash-strip (7g)")
EX = {}
for k in ("B1 flow d20^E1>0", "B2 hold E1VFVN30", "B3 SMA200(VN30) overlay"):
    p = fl.strip_years(BK[k]["net"])
    EX[k] = float((1 + p).prod() ** (fl.ANN / len(p)) - 1.0)
null_ex = np.array([float((1 + fl.strip_years(n["net"])).prod() **
                          (fl.ANN / len(fl.strip_years(n["net"]))) - 1.0) for n in nulls])
out(f"    ex-2020&21 CAGR: book {EX['B1 flow d20^E1>0']:+.2%} · hold {EX['B2 hold E1VFVN30']:+.2%} · "
    f"overlay {EX['B3 SMA200(VN30) overlay']:+.2%} · matched null {null_ex.mean():+.2%} (sd {null_ex.std():.2%})")
te = BK["B1 flow d20^E1>0"]["net"][BK["B1 flow d20^E1>0"]["net"].index > fl.SPLIT]
cs_book = fl.crash_strip(te)
cs_null = np.array([fl.crash_strip(n["net"][n["net"].index > fl.SPLIT]) for n in nulls])
out(f"    crash-strip TEST (drop 20 best days): book {cs_book:+.2%}/yr vs STRIPPED null "
    f"{np.nanmean(cs_null):+.2%} (sd {np.nanstd(cs_null):.2%}) -> z {(cs_book-np.nanmean(cs_null))/np.nanstd(cs_null):+.2f}")
cs_hold = fl.crash_strip(fl.hold_book(e1)[fl.hold_book(e1).index > fl.SPLIT])
out(f"    [context] crash-strip of hold {cs_hold:+.2%}/yr")

# =============================================================================
sec("SECTION 4 — PARALLEL FOREIGN CHANNELS (PREREG §4, P1/P2)")
vnm = pd.read_parquet(fl.VANECK)
vnm["date"] = pd.to_datetime(vnm["date"])
vnm = vnm.drop_duplicates("date").sort_values("date").set_index("date")
sh = vnm["shares_outstanding"].astype(float)
flow_usd = sh.diff() * vnm["nav"].astype(float)
# as-of US close of D -> usable on the FIRST VN session strictly after D (PREREG §2)
pos = np.searchsorted(cal_full.values, vnm.index.values, side="right")
ok = pos < len(cal_full)
tgt = pd.DatetimeIndex(cal_full.values[pos[ok]])
vnm_on_cal = pd.Series(0.0, index=cal_full)
vv = flow_usd.values[ok]
for d, v in zip(tgt, vv):
    if np.isfinite(v):
        vnm_on_cal[d] += float(v)
aum60 = vnm["aum"].astype(float).rolling(60, min_periods=40).mean()
aum_cal = pd.Series(index=cal_full, dtype=float)
a60 = aum60.values[ok]
for d, v in zip(tgt, a60):
    if np.isfinite(v):
        aum_cal[d] = float(v)
aum_cal = aum_cal.ffill()
d_vnm = (vnm_on_cal.rolling(20, min_periods=20).sum() / aum_cal).reindex(cal)
fe1 = fl.load_foreign("E1VFVN30")
d_for = ((fe1.reindex(cal_full).fillna(0.0).shift(1).rolling(20, min_periods=20).sum()) / adv).reindex(cal)
out(f"  P-VNM dose: sd {d_vnm.std():.4f} share>0 {(d_vnm > 0).mean():.3f}  n={d_vnm.notna().sum()}")
out(f"  P-FOR dose: sd {d_for.std():.4f} share>0 {(d_for > 0).mean():.3f}  n={d_for.notna().sum()}")
out(f"  corr(d20^E1, P-VNM) {D['E120'].corr(d_vnm):+.3f} · corr(d20^E1, P-FOR) {D['E120'].corr(d_for):+.3f}")
for nm, sg in (("P1 VNM AUM flow>0", d_vnm), ("P2 E1 own foreign net>0", d_for)):
    st = (sg > 0).astype(float).where(sg.notna())
    b = fl.run_book(e1, st, lag=2, level="MEDIAN", t2=True)
    BK[nm] = b
    report(nm, b)
    sp = spread_halves(sg, 20)
    out(f"    quintile spread h=20: TRAIN {sp['TRAIN']['spread']:+.4f} · TEST {sp['TEST']['spread']:+.4f}")

# =============================================================================
sec("SECTION 5 — H-REVERSE (PREREG §7 R1/R2; prior AGAINST)")
out("  R1 book reported in SECTION 3. R2 = the A1 spread with the sort reversed:")
for lab in ("TRAIN", "TEST"):
    s = A["A1 d20^E1 h=20"]["sp"][lab]["spread"]
    out(f"    {lab}: Q1-Q5 = {-s:+.4f} ({ann_from_h(-s, 20):+.1%}/yr)")
rr = MET["R1 flow d20^E1<0 (H-reverse)"]
out(f"    R1 vs matched null: ALL {rr['all']['cagr']-NT['ALL'][0]:+.2%} · TEST {rr['test']['cagr']-NT['TEST'][0]:+.2%} "
    "(the null is exposure/turnover-matched to the PRIMARY, whose mirror this is)")

# =============================================================================
sec("SECTION 6 — CROSS-SECTION (PREREG §7 X1-X4, secondary)")
XS = {}
try:
    import vn_sim
    import vn_store
    lst = pd.read_csv(sorted(__import__("glob").glob(os.path.join(fl.STORE, "_meta", "listing_*.csv")))[-1])
    keep = set(mf["syms"])
    sub = lst[lst["symbol"].astype(str).str.upper().isin(keep)].copy()
    mini_csv = os.path.join(HERE, "scratch", "listing_vn30ever.csv")
    sub.to_csv(mini_csv, index=False)
    panel = vn_store.build_and_cache(os.path.join(HERE, "scratch"), root=fl.STORE,
                                     listing_csv=mini_csv,
                                     rebuild=not os.path.exists(os.path.join(HERE, "scratch", "panel.pkl")))
    pcal = panel["close"].index
    out(f"  mini panel: {panel['close'].shape[1]} symbols x {panel['close'].shape[0]} sessions "
        f"{pcal[0].date()}..{pcal[-1].date()}")

    # PIT trigger: d5^ALL above its trailing-250 80th percentile (PIT — an in-sample
    # quintile would be look-ahead; declared in DISCLOSURES)
    d5a = D["ALL5"]
    thr_hi = d5a.rolling(250, min_periods=120).quantile(0.80)
    thr_lo = d5a.rolling(250, min_periods=120).quantile(0.20)
    trig_hi = (d5a > thr_hi)
    trig_lo = (d5a < thr_lo)
    adv20 = mf["turnover"].rolling(20, min_periods=10).mean().shift(1).reindex(cal)
    H_XS, REBAL = 20, 5
    rebal_dates = list(cal[::REBAL])

    def xs_targets(trig, hold_h, rank_by="dose"):
        active = {}
        for i, t in enumerate(cal):
            if not bool(trig.get(t, False)):
                continue
            m = [s for s in mf["members"][max([e for e in mf["eff"] if e <= t])] if s in adv20.columns]
            w = W.loc[t, m] if t in W.index else None
            if w is None or w.isna().all():
                continue
            if rank_by == "dose":
                score = (w / adv20.loc[t, m]).replace([np.inf, -np.inf], np.nan).dropna()
            else:
                px_ = mf["close"]
                score = (px_.loc[t, m] / px_.shift(20).loc[t, m] - 1.0).dropna()
            if len(score) < 9:
                continue
            k = max(int(np.ceil(len(score) / 3)), 3)
            names = list(score.sort_values(ascending=False).index[:k])
            active[t] = (names, i)
        tg = {}
        for rd in rebal_dates:
            i = int(cal.get_loc(rd))
            cur = set()
            for t, (names, j) in active.items():
                if 0 <= i - j < hold_h:
                    cur |= set(names)
            if cur:
                tg[rd] = sorted(cur)
        return tg, active

    fr = vn_sim.Frictions()
    for tag, trig, rank_by, hold_h in (("X1 top-tercile dose after heavy CREATION", trig_hi, "dose", H_XS),
                                       ("X2 mirror: after heavy REDEMPTION", trig_lo, "dose", H_XS),
                                       ("X3 X1 with hold=5", trig_hi, "dose", 5),
                                       ("X4 price control: rank by mom20", trig_hi, "mom", H_XS)):
        tg, act = xs_targets(trig, hold_h, rank_by)
        if not tg:
            out(f"  [{tag}] no targets -> BLOCKED")
            continue
        res = vn_sim.simulate(panel, tg, fr)
        eq = res["equity"]
        eq = eq[(eq.index >= cal[0]) & (eq.index <= cal[-1])]
        m = vn_sim.metrics(eq)
        mtr = vn_sim.metrics(eq[eq.index <= fl.SPLIT])
        mte = vn_sim.metrics(eq[eq.index > fl.SPLIT])
        XS[tag] = dict(all=m, train=mtr, test=mte, turn=res["turnover_ann"], n_rebal=len(tg))
        out(f"  [{tag}] rebalances {len(tg)}  turnover {res['turnover_ann']:.2f}x/yr")
        out(f"      ALL CAGR {m['cagr']:+.2%} Sharpe {m['sharpe']:+.2f} DD {m['maxdd']:.1%} · "
            f"TRAIN {mtr['cagr']:+.2%} · TEST {mte['cagr']:+.2%}")
    # matched null for X1 (rule 7k): random VN30 members drawn AT THE BOOK'S OWN TRIGGER
    # SESSIONS, same basket size, held the same H sessions -> same turnover, not more.
    tg1, act1 = xs_targets(trig_hi, H_XS, "dose")
    rng = np.random.default_rng(7)
    nul = []
    for s in range(XS_SEEDS):
        act_n = {}
        for t, (names, i) in act1.items():
            m = [x for x in mf["members"][max([e for e in mf["eff"] if e <= t])]
                 if x in panel["close"].columns]
            if len(m) >= len(names):
                act_n[t] = (list(rng.choice(m, size=len(names), replace=False)), i)
        tg = {}
        for rd in rebal_dates:
            i = int(cal.get_loc(rd))
            cur = set()
            for t, (names, jj) in act_n.items():
                if 0 <= i - jj < H_XS:
                    cur |= set(names)
            if cur:
                tg[rd] = sorted(cur)
        r_ = vn_sim.simulate(panel, tg, fr)
        e_ = r_["equity"]
        e_ = e_[(e_.index >= cal[0]) & (e_.index <= cal[-1])]
        nul.append((vn_sim.metrics(e_)["cagr"], vn_sim.metrics(e_[e_.index > fl.SPLIT])["cagr"],
                    r_["turnover_ann"]))
    nul = np.array(nul)
    if "X1 top-tercile dose after heavy CREATION" in XS:
        x1 = XS["X1 top-tercile dose after heavy CREATION"]
        out(f"  [X1 vs matched null, {XS_SEEDS} seeds] ALL {x1['all']['cagr']:+.2%} vs {nul[:,0].mean():+.2%} "
            f"(sd {nul[:,0].std():.2%}) · TEST {x1['test']['cagr']:+.2%} vs {nul[:,1].mean():+.2%} "
            f"(sd {nul[:,1].std():.2%}) · turnover book {x1['turn']:.2f} vs null {nul[:,2].mean():.2f} (7k)")
        XS["_null"] = dict(all=float(nul[:, 0].mean()), all_sd=float(nul[:, 0].std()),
                           test=float(nul[:, 1].mean()), test_sd=float(nul[:, 1].std()),
                           turn=float(nul[:, 2].mean()))
except Exception as e:                                                     # pragma: no cover
    import traceback
    out("  CROSS-SECTION FAILED (reported, not hidden):")
    out(traceback.format_exc()[-1500:])

# =============================================================================
sec("SECTION 7 — DSR (PREREG §7, rule 7j)")
hold_r = BK["B2 hold E1VFVN30"]["net"]
trial_sh = []
for k, v in CELL.items():
    exs = (v - hold_r.reindex(v.index).fillna(0.0)).dropna()
    exs = exs[exs.index > fl.SPLIT]
    trial_sh.append(float(exs.mean() / exs.std()) if len(exs) > 20 and exs.std() > 0 else 0.0)
prim_ex = (BK["B1 flow d20^E1>0"]["net"] - hold_r).dropna()
prim_ex = list(prim_ex[prim_ex.index > fl.SPLIT])
n_all_cells = len(CELL)
DSRS = {}
for n in (4, 10, n_all_cells):
    DSRS[n] = fl.dsr(prim_ex, trial_sh, n)
    out(f"  PRIMARY excess-vs-hold, n_trials={n:3d}: DSR {DSRS[n]:.3f} -> "
        f"{'PASS' if DSRS[n] > 0.95 else 'FAIL'}")
out(f"  trial pool = {n_all_cells} cells; declared INDEPENDENT trials (7j) = 10; bar is n=10")

# =============================================================================
sec("SECTION 8 — BARS SCORED MECHANICALLY (PREREG §7, §8)")
a1 = A["A1 d20^E1 h=20"]
sp_tr, sp_te = a1["sp"]["TRAIN"]["spread"], a1["sp"]["TEST"]["spread"]
mu_tr, sd_tr = a1["nl"]["TRAIN"]
mu_te, sd_te = a1["nl"]["TEST"]
dead = 0.5 * sd_tr
train_inconclusive = abs(sp_tr - mu_tr) < dead
A_i = bool(sp_te > 0 and sp_te > mu_te and sp_tr > 0 and sp_tr > mu_tr and not train_inconclusive)
retain = RET_A5["TEST"]
A_ii = bool(np.isfinite(retain) and retain >= 0.50 and sp_te > 0)
repro20 = A4[("mom20(VN30)", "TEST")]["repro"]
scorable = A4[("mom20(VN30)", "TEST")]["scorable"]
A_iii = bool(scorable and np.isfinite(repro20) and repro20 < 0.70)
z_strip = (cs_book - np.nanmean(cs_null)) / np.nanstd(cs_null)
A_iv = bool(np.isfinite(z_strip) and cs_book >= np.nanmean(cs_null))
BARA = dict(A_i=A_i, A_ii=A_ii, A_iii=A_iii, A_iv=A_iv)

b = MET["B1 flow d20^E1>0"]
h_ = MET["B2 hold E1VFVN30"]
o_ = MET["B3 SMA200(VN30) overlay"]
beats_hold = all(b[k]["sharpe"] > h_[k]["sharpe"] and b[k]["maxdd"] > h_[k]["maxdd"] for k in ("train", "test"))
beats_ovl = all(b[k]["sharpe"] > o_[k]["sharpe"] and b[k]["maxdd"] > o_[k]["maxdd"] for k in ("train", "test"))
B_i = bool(beats_hold or beats_ovl)
c70 = fl.metrics(SENS["cost RT 70bps"]["net"], lo=fl.SPLIT + pd.Timedelta(days=1))["cagr"]
null70_te = float(np.nanmean([fl.metrics(n["net"], lo=fl.SPLIT + pd.Timedelta(days=1))["cagr"]
                              for n in nulls70]))
B_ii = bool(c70 > null70_te)
B_iii = bool(EX["B1 flow d20^E1>0"] - EX["B2 hold E1VFVN30"] > 0)
B_iv = bool(np.isfinite(DSRS[10]) and DSRS[10] > 0.95)
BARB = dict(B_i=B_i, B_ii=B_ii, B_iii=B_iii, B_iv=B_iv)

out(f"  A-i   spread>0 & >null both halves (dead zone ±{dead:.4f}): TRAIN {sp_tr:+.4f} vs null {mu_tr:+.4f} "
    f"(inconclusive={train_inconclusive}) · TEST {sp_te:+.4f} vs null {mu_te:+.4f}  -> {A_i}")
out(f"  A-ii  residual retains {retain:+.0%} (bar >=50%)  -> {A_ii}")
out(f"  A-iii price control mom20 reproduces {repro20:+.0%} (bar <70%; scorable={scorable})  -> {A_iii}")
out(f"  A-iv  crash-strip {cs_book:+.2%} vs stripped null {np.nanmean(cs_null):+.2%} (z {z_strip:+.2f})  -> {A_iv}")
out(f"  B-i   beats hold both halves (Sharpe AND maxDD) = {beats_hold} · beats SMA200 overlay = {beats_ovl}  -> {B_i}")
out(f"  B-ii  TEST CAGR at RT 70bps {c70:+.2%} vs matched null ALSO at 70bps {null70_te:+.2%}  -> {B_ii}")
out(f"  B-iii ex-2020&21 excess over hold {EX['B1 flow d20^E1>0']-EX['B2 hold E1VFVN30']:+.2%}/yr  -> {B_iii}")
out(f"  B-iv  DSR(n=10) {DSRS[10]:.3f}  -> {B_iv}")

nA, nB = sum(BARA.values()), sum(BARB.values())
if nA == 4 and nB == 4:
    verdict, kt = "PROMISING", None
elif nA == 4:
    verdict, kt = "TRANSFERS-AS-SIGNAL", None
elif nA == 3 and A_iii and A_iv:
    verdict, kt = "PARKED", None
else:
    verdict = "KILL"
    kt = []
    if (not A_iii) or (not B_i):
        kt.append(4)
    if not A_iv:
        kt.append(3)
    gross_pos = fl.metrics(SENS["zero cost (gross)"]["net"], lo=fl.SPLIT + pd.Timedelta(days=1))["cagr"] > NT["TEST"][0]
    if gross_pos and b["test"]["cagr"] <= NT["TEST"][0]:
        kt.append(2)
    if not kt or (not A_i and not gross_pos):
        kt.append(1)
    kt = sorted(set(kt))
out(f"\n  BAR-A {nA}/4  {BARA}")
out(f"  BAR-B {nB}/4  {BARB}")
out(f"\n  ===> VERDICT: {verdict}" + (f"  kill-type {'+'.join(map(str, kt))}" if kt else ""))

# =============================================================================
sec("SECTION 9 — CURRENT STATE (for the Vietnamese section of FINDINGS)")
last_flow = fl.dose(F_e1, adv, 20)
last_flow_all = fl.dose(F_all, adv, 20)
tail = pd.DataFrame({"d20_E1": last_flow, "d20_ALL": last_flow_all,
                     "state_flow": (last_flow > 0).astype(int),
                     "state_sma": (vn30["close"] > sma).astype(int)}).tail(12)
out(tail.to_string())
out(f"\n  E1VFVN30 units outstanding (last notice): "
    f"{int(ev[ev['sym']=='E1VFVN30'].sort_values('seq')['units_outstanding'].dropna().iloc[-1]):,} CCQ "
    f"@ {ev[ev['sym']=='E1VFVN30']['uf'].max().date()}")

# =============================================================================
res = pd.DataFrame(ROWS)
res.to_csv(os.path.join(HERE, "results.csv"), index=False)
verdict_json = dict(
    campaign="vn-etf-flow-2026-09",
    prereg_sha256="09f9f739c623ec2dc44e1e10f290b8be5cece8b7f9add864194c5b0f0dfe308d",
    window=[str(cal[0].date()), str(cal[-1].date())], split=str(fl.SPLIT.date()),
    verdict=verdict, kill_type=kt, bar_a=BARA, bar_b=BARB, n_bar_a=nA, n_bar_b=nB,
    primary=dict(MET["B1 flow d20^E1>0"]["row"]),
    hold=dict(MET["B2 hold E1VFVN30"]["row"]),
    overlay=dict(MET["B3 SMA200(VN30) overlay"]["row"]),
    matched_null=dict(all=NT["ALL"], train=NT["TRAIN"], test=NT["TEST"]),
    g2g_repro_mom20_test=float(repro20) if np.isfinite(repro20) else None,
    g2g_repro_mom5_test=(float(A4[("mom5(VN30)", "TEST")]["repro"])
                         if np.isfinite(A4[("mom5(VN30)", "TEST")]["repro"]) else None),
    residual_retain_test=float(retain) if np.isfinite(retain) else None,
    corr_state_with_sma200=float(j["flow"].corr(j["sma"])),
    agreement_with_sma200=float((j["flow"] == j["sma"]).mean()),
    crash_strip=dict(book=float(cs_book), null=float(np.nanmean(cs_null)), z=float(z_strip)),
    price_control_book=dict(MET["C1 price control mom20(VN30)>0"]["row"]),
    null70_test=null70_te,
    ex_2020_21=EX, dsr=DSRS, n_cells=n_all_cells,
    fill_bracket={k: float(v["cagr"]) for k, v in BRACKET.items()},
    friction_helps=bool(friction_helps),
    cross_section={k: (v if k == "_null" else dict(all=v["all"], test=v["test"], turn=v["turn"]))
                   for k, v in XS.items()},
    seconds=round(time.time() - T0, 1),
)
with open(os.path.join(HERE, "verdict.json"), "w") as fh:
    json.dump(verdict_json, fh, indent=2, default=float)
out(f"\nwrote results.csv ({len(res)} rows) and verdict.json · {time.time()-T0:.1f}s")
