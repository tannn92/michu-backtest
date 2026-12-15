"""moderator-prereg-2026-08 — implements PREREG.txt (frozen 2026-08-30) EXACTLY.

Three moderators on a CLOSED 6-signal list, Binance-678 panel, hold=5 median-across-
offsets (H28 rule), TRAIN 2021-2023 / TEST 2024+:
  M-1 universe TIER   : top30 / top50 (old Lab control) / mid = ADV rank 31-150
  M-2 BOOK STRUCTURE  : tercile L/S (B-terc) vs long-top-tercile - short EW INDEX (B-lidx)
  M-3 no_spot         : inside the mid tier, split by Binance SPOT exchangeInfo
plus EW vs LIQUIDITY-WEIGHTED legs (Hou-Xue-Zhang) and the T2 Binance control recompute.

78 looks (PREREG §7). Battery (cost x1.5, crash-strip, phase, breadth-matched control,
DSR, harness validation) is NOT counted as looks.

Run: PYTHONPATH=. .venv/bin/python research/moderator-prereg-2026-08/harness.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SPOT_CACHE = os.path.join(HERE, "scratch", "binance_spot_exchangeinfo.json")
HOLD = 5
MIN_MEMBERS = 9
COST = al.COST
PHASE_THRESH = 0.7
SEED = 20260830
N_DRAWS = 20
N_LOOKS = 78
N_SWEEP_WIDE = 312

TIERS = ("top30", "top50", "mid")
PRIMARY = ("mom14", "upfrac20")
SECONDARY = ("mom7", "clv10", "ivol20", "corr_btc60")

COLS = ["block", "row_type", "alpha", "direction", "tier", "structure", "weighting",
        "hold", "train_sharpe", "test_sharpe", "test_ann", "test_dd", "gross_test",
        "turn_yr", "corr_mom", "beta_mkt", "resid_sharpe", "crash_strip",
        "test_cost15", "off_min", "off_max", "g1"]


# ------------------------------------------------------------------ helpers
def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


def neutralize2(pnl: pd.Series, f1: pd.Series, f2: pd.Series) -> pd.Series:
    """OLS residual of pnl on [f1, f2] (full-sample fit; diagnostic only)."""
    y = pnl.fillna(0.0)
    X = np.column_stack([np.ones(len(y)),
                         f1.reindex(y.index).fillna(0.0).to_numpy(),
                         f2.reindex(y.index).fillna(0.0).to_numpy()])
    coef, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
    return pd.Series(y.to_numpy() - X @ coef, index=y.index)


def crash_strip(pnl: pd.Series, k: int = 20) -> float:
    p = pnl.loc[al.TEST[0]:al.TEST[1]].dropna()
    if len(p) <= k + 50 or p.std() == 0:
        return np.nan
    s = p.drop(p.nlargest(k).index)
    return float(s.mean() / s.std() * np.sqrt(365))


def sharpe(p: pd.Series, lo: str, hi: str) -> float:
    x = p.loc[lo:hi].dropna()
    if len(x) < 50 or x.std() == 0:
        return np.nan
    return float(x.mean() / x.std() * np.sqrt(365))


# ------------------------------------------------------------------ book
def target_weights(alpha: pd.DataFrame, member: pd.DataFrame, adv: pd.DataFrame,
                   structure: str, weighting: str) -> pd.DataFrame:
    """Dollar-neutral gross-1.0 target weights (PREREG §6 M-2 / weighting)."""
    a = alpha.where(member)
    valid = a.notna()
    rk = a.rank(axis=1, pct=True)
    long_m = (rk >= 2 / 3) & valid
    short_m = valid if structure == "lidx" else ((rk <= 1 / 3) & valid)
    if weighting == "ew":
        wl = long_m.astype(float).div(long_m.sum(axis=1).replace(0, np.nan), axis=0)
        ws = short_m.astype(float).div(short_m.sum(axis=1).replace(0, np.nan), axis=0)
    else:                                            # liquidity-weighted legs
        la = adv.where(long_m)
        sa = adv.where(short_m)
        wl = la.div(la.sum(axis=1).replace(0, np.nan), axis=0)
        ws = sa.div(sa.sum(axis=1).replace(0, np.nan), axis=0)
    w = (wl.fillna(0.0) - ws.fillna(0.0)) * 0.5
    ok = (valid.sum(axis=1) >= MIN_MEMBERS).astype(float)
    w = w.mul(ok, axis=0).fillna(0.0)
    # PREREG §6 M-2: BOTH structures are gross 1.0. In B-lidx the long tercile sits in
    # both legs and nets out, so the raw book is gross (1 - nL/nM) ~ 0.67 -> rescale to
    # gross 1.0. Pure scale: dollar-neutrality preserved, Sharpe unchanged, ann/turnover
    # made comparable across structures.
    g = w.abs().sum(axis=1).replace(0.0, np.nan)
    return w.div(g, axis=0).fillna(0.0)


def run_offset(w: pd.DataFrame, ret: pd.DataFrame, hold: int, offset: int):
    """Offset-aware hold-N book -> (net, gross, turnover)."""
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == offset, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    gross = (pos * ret).sum(axis=1)
    to = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross - to * COST, gross, to


# ------------------------------------------------------------------ tier base
class TierBase:
    def __init__(self, name, member, ret, adv, close):
        self.name = name
        self.member = member
        self.ret = ret
        self.adv = adv
        self.mkt = ret.where(member).mean(axis=1)
        mom7 = close.pct_change(7, fill_method=None)
        mom1 = close.pct_change(1, fill_method=None)
        self.mom7_pnl = run_offset(
            target_weights(mom7, member, adv, "terc", "ew"), ret, 1, 0)[0]
        self.mom1_pnl = run_offset(
            target_weights(mom1, member, adv, "terc", "ew"), ret, 1, 0)[0]


def evaluate(block, alpha, name, direction, base: TierBase, structure, weighting,
             hold=HOLD, member=None, tier_label=None, keep_pnl=False):
    """One look = one (cell, direction). Returns row dict (median across offsets)."""
    mem = base.member if member is None else member
    sgn = 1 if direction == "+" else -1
    w = target_weights(alpha * sgn, mem, base.adv, structure, weighting)
    per, nets = [], []
    for off in range(hold):
        net, gross, to = run_offset(w, base.ret, hold, off)
        te = net.loc[al.TEST[0]:al.TEST[1]]
        mk = base.mkt.loc[al.TEST[0]:al.TEST[1]].fillna(0.0)
        st = al.stats(net, *al.TEST)
        net15 = gross - to * COST * 1.5
        per.append(dict(
            train=sharpe(net, *al.TRAIN), test=st["sharpe"], ann=st["ann"],
            dd=st["dd"], gross=sharpe(gross, *al.TEST),
            turn=float(to.loc[al.TEST[0]:al.TEST[1]].mean() * 365),
            corr_mom=float(te.corr(base.mom7_pnl.loc[al.TEST[0]:al.TEST[1]])),
            beta=float(te.fillna(0.0).cov(mk) / mk.var()) if mk.var() > 0 else 0.0,
            resid=sharpe(neutralize2(net, base.mom7_pnl, base.mom1_pnl), *al.TEST),
            crash=crash_strip(net), cost15=sharpe(net15, *al.TEST)))
        nets.append(net)

    def med(k):
        v = [p[k] for p in per if p[k] == p[k]]
        return float(np.median(v)) if v else np.nan

    tests = [p["test"] for p in per]
    row = dict(block=block, row_type="LOOK", alpha=name, direction=direction,
               tier=tier_label or base.name, structure=structure,
               weighting=weighting, hold=hold,
               train_sharpe=round(med("train"), 3), test_sharpe=round(med("test"), 3),
               test_ann=round(med("ann"), 4), test_dd=round(med("dd"), 4),
               gross_test=round(med("gross"), 3), turn_yr=round(med("turn"), 1),
               corr_mom=round(med("corr_mom"), 3), beta_mkt=round(med("beta"), 3),
               resid_sharpe=round(med("resid"), 3), crash_strip=round(med("crash"), 3),
               test_cost15=round(med("cost15"), 3),
               off_min=round(float(np.min(tests)), 3),
               off_max=round(float(np.max(tests)), 3))
    row["g1"] = "PASS" if (row["test_sharpe"] >= 1.0
                           and np.sign(row["train_sharpe"]) == np.sign(row["test_sharpe"])
                           and abs(row["corr_mom"]) < 0.5
                           and abs(row["beta_mkt"]) < 0.3) else "KILL"
    if keep_pnl:
        row["_pnls"] = nets
    return row


# ------------------------------------------------------------------ main
def main():
    print("=" * 96, flush=True)
    print("moderator-prereg-2026-08 — harness (PREREG frozen; TEST run once)", flush=True)
    panel = al.load_panel(fields=("close", "high", "low", "qvol"))
    close, high, low, qvol = (panel["close"], panel["high"],
                              panel["low"], panel["qvol"])
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    print(f"panel {close.shape[1]} syms x {close.shape[0]} days "
          f"({close.index[0].date()} -> {close.index[-1].date()}); "
          f"|ret|>3 obs = {int((ret.abs() > 3).sum().sum())} (no winsorisation, declared)",
          flush=True)

    masks = {"top30": (rank <= 30), "top50": (rank <= 50),
             "mid": (rank > 30) & (rank <= 150)}
    bases = {}
    for t in TIERS:
        m = masks[t] & ret.notna()
        bases[t] = TierBase(t, m, ret, adv, close)
        print(f"  tier {t:6s}: members/day TRAIN {m.loc[al.TRAIN[0]:al.TRAIN[1]].sum(axis=1).mean():.1f}"
              f" / TEST {m.loc[al.TEST[0]:].sum(axis=1).mean():.1f}", flush=True)

    # ------------------------------------------------------------ signals
    print("-" * 96, flush=True)
    print("signals (closed list of 6, frozen definitions)", flush=True)
    sig = {}
    sig["mom14"] = close.pct_change(14, fill_method=None)
    sig["mom7"] = close.pct_change(7, fill_method=None)
    sig["upfrac20"] = per_coin(
        ret, lambda s: (s > 0).astype(float).rolling(20, min_periods=20).mean())
    rng = (high - low).where((high - low) > 0)
    sig["clv10"] = ((close - low) / rng).rolling(10, min_periods=8).mean()
    sig["corr_btc60"] = al.ts_corr(ret, ret["BTCUSDT"], 60, min_periods=40)
    ivol = {}
    for t in TIERS:                                   # S5 is tier-dependent (declared)
        mkt = bases[t].mkt
        b60 = (ret.rolling(60, min_periods=60).cov(mkt)
               .div(mkt.rolling(60, min_periods=60).var(), axis=0))
        ivol[t] = -(ret.sub(b60.mul(mkt, axis=0))).rolling(20, min_periods=20).std()
    print("  built: mom14 mom7 upfrac20 clv10 corr_btc60 + ivol20(x3 tiers)", flush=True)

    def get_sig(name, tier):
        return ivol[tier] if name == "ivol20" else sig[name]

    rows, primary_pnl = [], {}

    def emit(r):
        p = r.pop("_pnls", None)
        rows.append(r)
        print(f"  [{r['block']}] {r['alpha']:11s} {r['direction']} {r['tier']:6s} "
              f"{r['structure']:5s} {r['weighting']:4s} | TRAIN {r['train_sharpe']:+6.3f} "
              f"TEST {r['test_sharpe']:+6.3f} [{r['off_min']:+.2f},{r['off_max']:+.2f}] "
              f"gross {r['gross_test']:+6.3f} cost15 {r['test_cost15']:+6.3f} "
              f"turn {r['turn_yr']:6.1f} corrM {r['corr_mom']:+.2f} "
              f"beta {r['beta_mkt']:+.2f} resid {r['resid_sharpe']:+6.3f} "
              f"crash {r['crash_strip']:+6.3f} {r['g1']}", flush=True)
        return p

    # ------------------------------------------------------------ A: primary EW
    print("-" * 96, flush=True)
    print("BLOCK A — PRIMARY {mom14,upfrac20} x 3 tiers x {terc,lidx} x EW x 2 dir = 24 looks",
          flush=True)
    for s in PRIMARY:
        for t in TIERS:
            for st in ("terc", "lidx"):
                for d in ("+", "-"):
                    keep = (st == "terc" and d == "+")
                    r = evaluate("A", get_sig(s, t), s, d, bases[t], st, "ew",
                                 keep_pnl=keep)
                    p = emit(r)
                    if keep:
                        primary_pnl[(s, t)] = p

    # ------------------------------------------------------------ B: primary liq-w
    print("-" * 96, flush=True)
    print("BLOCK B — PRIMARY x 3 tiers x terc x LIQ-WEIGHTED x 2 dir = 12 looks", flush=True)
    for s in PRIMARY:
        for t in TIERS:
            for d in ("+", "-"):
                emit(evaluate("B", get_sig(s, t), s, d, bases[t], "terc", "liqw"))

    # ------------------------------------------------------------ C: secondary EW
    print("-" * 96, flush=True)
    print("BLOCK C — SECONDARY {mom7,clv10,ivol20,corr_btc60} x 3 tiers x terc x EW x 2 = 24",
          flush=True)
    for s in SECONDARY:
        for t in TIERS:
            for d in ("+", "-"):
                emit(evaluate("C", get_sig(s, t), s, d, bases[t], "terc", "ew"))

    # ------------------------------------------------------------ D: secondary liq-w mid
    print("-" * 96, flush=True)
    print("BLOCK D — SECONDARY x mid x terc x LIQ-WEIGHTED x 2 dir = 8 looks", flush=True)
    for s in SECONDARY:
        for d in ("+", "-"):
            emit(evaluate("D", get_sig(s, "mid"), s, d, bases["mid"], "terc", "liqw"))

    # ------------------------------------------------------------ E: no_spot
    print("-" * 96, flush=True)
    print("BLOCK E — no_spot moderator inside mid tier = 8 looks", flush=True)
    spot = {s["symbol"] for s in json.load(open(SPOT_CACHE))["symbols"]}
    no_spot = pd.Series({c: (c not in spot) for c in close.columns})
    mid_m = bases["mid"].member
    sub = {"nospot": mid_m.loc[:, no_spot[mid_m.columns].to_numpy()]
           .reindex(columns=close.columns).fillna(False).astype(bool),
           "hasspot": mid_m.loc[:, (~no_spot[mid_m.columns]).to_numpy()]
           .reindex(columns=close.columns).fillna(False).astype(bool)}
    for k, m in sub.items():
        n = m.loc[al.TRAIN[0]:].sum(axis=1)
        print(f"  subset {k:8s}: members/day TRAIN {m.loc[al.TRAIN[0]:al.TRAIN[1]].sum(axis=1).mean():.1f}"
              f" / TEST {m.loc[al.TEST[0]:].sum(axis=1).mean():.1f}; "
              f"days with >= {MIN_MEMBERS} members = {(n >= MIN_MEMBERS).mean():.1%}", flush=True)
    for s in PRIMARY:
        for k, m in sub.items():
            for d in ("+", "-"):
                emit(evaluate("E", get_sig(s, "mid"), s, d, bases["mid"], "terc", "ew",
                              member=m, tier_label=f"mid-{k}"))

    # ------------------------------------------------------------ F: T2 control
    print("-" * 96, flush=True)
    print("BLOCK F — T2 Binance control recompute: mom7 top30 terc EW hold=1 = 2 looks",
          flush=True)
    for d in ("+", "-"):
        r = evaluate("F", sig["mom7"], "mom7", d, bases["top30"], "terc", "ew", hold=1)
        emit(r)
        w = target_weights(sig["mom7"] * (1 if d == "+" else -1),
                           bases["top30"].member, adv, "terc", "ew")
        net, _, _ = run_offset(w, ret, 1, 0)
        print(f"      T2 windows (mom7 top30 h1 {d}): 2023-05+ {sharpe(net, '2023-05-01', '2099'):+.3f} | "
              f"2024+ {sharpe(net, '2024-01-01', '2099'):+.3f}  "
              f"[FINDINGS text of hl-native-panel T2 quoted +0.22 / +0.03]", flush=True)

    df = pd.DataFrame(rows, columns=COLS)
    print("-" * 96, flush=True)
    print(f"LOOKS RUN: {len(df)} (PREREG budget {N_LOOKS})", flush=True)

    # ------------------------------------------------------------ validation vs published
    print("-" * 96, flush=True)
    print("HARNESS VALIDATION — my top50/terc/EW '+' vs published H22/H28 (PREREG §7.1)",
          flush=True)
    pub = {"mom14": (0.028, 0.768), "mom7": (-0.172, 0.592), "upfrac20": (0.131, 0.919),
           "clv10": (0.456, 0.107), "ivol20": (0.001, 0.802), "corr_btc60": (-0.037, 0.949)}
    for s, (ptr, pte) in pub.items():
        q = df[(df.alpha == s) & (df.tier == "top50") & (df.structure == "terc")
               & (df.weighting == "ew") & (df.direction == "+") & (df.hold == 5)]
        if q.empty:
            continue
        m = q.iloc[0]
        print(f"  {s:11s} TRAIN mine {m.train_sharpe:+.3f} vs pub {ptr:+.3f} "
              f"(d {m.train_sharpe - ptr:+.3f}) | TEST mine {m.test_sharpe:+.3f} vs pub "
              f"{pte:+.3f} (d {m.test_sharpe - pte:+.3f})", flush=True)

    # ------------------------------------------------------------ b6 breadth control
    print("-" * 96, flush=True)
    print(f"BATTERY b6 — breadth-matched has_spot control ({N_DRAWS} draws, seed {SEED})",
          flush=True)
    rng_np = np.random.default_rng(SEED)
    k_day = sub["nospot"].sum(axis=1).to_numpy()
    hs = sub["hasspot"].to_numpy().astype(bool)
    ctrl = {s: [] for s in PRIMARY}
    for _ in range(N_DRAWS):
        u = rng_np.random(hs.shape)
        u[~hs] = np.inf
        order = np.argsort(u, axis=1)
        sel = np.zeros_like(hs)
        for i in range(hs.shape[0]):
            k = int(k_day[i])
            if k > 0:
                sel[i, order[i, :k]] = True
        selm = pd.DataFrame(sel, index=sub["hasspot"].index,
                            columns=sub["hasspot"].columns)
        for s in PRIMARY:
            r = evaluate("E-ctrl", get_sig(s, "mid"), s, "+", bases["mid"], "terc",
                         "ew", member=selm, tier_label="mid-ctrl")
            ctrl[s].append((r["train_sharpe"], r["test_sharpe"]))
    for s in PRIMARY:
        tr = float(np.median([c[0] for c in ctrl[s]]))
        te = float(np.median([c[1] for c in ctrl[s]]))
        ns = df[(df.block == "E") & (df.alpha == s) & (df.tier == "mid-nospot")
                & (df.direction == "+")].iloc[0]
        rows.append(dict(block="E-ctrl", row_type="CONTROL", alpha=s, direction="+",
                         tier="mid-hasspot-breadth-matched", structure="terc",
                         weighting="ew", hold=HOLD, train_sharpe=round(tr, 3),
                         test_sharpe=round(te, 3), g1="n/a"))
        print(f"  {s:11s} no_spot TRAIN {ns.train_sharpe:+.3f} TEST {ns.test_sharpe:+.3f} | "
              f"breadth-matched control TRAIN {tr:+.3f} TEST {te:+.3f} | "
              f"LIFT TRAIN {ns.train_sharpe - tr:+.3f} TEST {ns.test_sharpe - te:+.3f}",
              flush=True)

    # ------------------------------------------------------------ phase breakdown
    print("-" * 96, flush=True)
    print(f"BATTERY b3 — phase breakdown for every look with |TEST med| >= {PHASE_THRESH}",
          flush=True)
    big = df[df.test_sharpe.abs() >= PHASE_THRESH]
    print(f"  {len(big)} looks qualify", flush=True)
    btc_st = al.btc_state(close["BTCUSDT"])
    for _, m in big.iterrows():
        t = m.tier.split("-")[0] if m.tier.startswith("mid-") else m.tier
        base = bases[t]
        mem = base.member
        if m.tier == "mid-nospot":
            mem = sub["nospot"]
        elif m.tier == "mid-hasspot":
            mem = sub["hasspot"]
        a = get_sig(m.alpha, t) * (1 if m.direction == "+" else -1)
        w = target_weights(a, mem, adv, m.structure, m.weighting)
        pn = [run_offset(w, ret, int(m.hold), o)[0] for o in range(int(m.hold))]
        pf = pd.concat(pn, axis=1).median(axis=1)
        hb = al.phase_stats(pf, al.halving_band(pf.index))
        bs = al.phase_stats(pf, btc_st.reindex(pf.index))
        print(f"  {m.alpha:11s}{m.direction} {m.tier:22s} {m.structure} {m.weighting:4s} "
              f"TESTmed {m.test_sharpe:+.2f} | halving " +
              " ".join(f"{r.phase}:{r.sharpe:+.1f}" for r in hb.itertuples()) +
              " | btc " + " ".join(f"{r.phase}:{r.sharpe:+.1f}" for r in bs.itertuples()),
              flush=True)

    # ------------------------------------------------------------ DSR
    print("-" * 96, flush=True)
    print("BATTERY — DSR (G3) for the best TEST look of the family", flush=True)
    bl = df.loc[df.test_sharpe.idxmax()]
    t = bl.tier.split("-")[0] if bl.tier.startswith("mid-") else bl.tier
    mem = bases[t].member
    if bl.tier == "mid-nospot":
        mem = sub["nospot"]
    elif bl.tier == "mid-hasspot":
        mem = sub["hasspot"]
    a = get_sig(bl.alpha, t) * (1 if bl.direction == "+" else -1)
    w = target_weights(a, mem, adv, bl.structure, bl.weighting)
    pn = pd.concat([run_offset(w, ret, int(bl.hold), o)[0]
                    for o in range(int(bl.hold))], axis=1).median(axis=1)
    trials = [s / np.sqrt(365) for s in df["test_sharpe"].dropna()]
    daily = list(pn.loc[al.TEST[0]:al.TEST[1]].dropna())
    for nt, tag in ((N_LOOKS, "family"), (N_LOOKS + N_SWEEP_WIDE, "sweep-wide")):
        d = deflated_sharpe_ratio(daily, trials, n_trials=nt)
        print(f"  best look {bl.alpha}{bl.direction} {bl.tier} {bl.structure}/{bl.weighting}"
              f" TESTmed {bl.test_sharpe:+.3f} -> DSR({tag}, n={nt}) = {d.dsr:.3f}", flush=True)

    pd.DataFrame(rows, columns=COLS).to_csv(os.path.join(HERE, "results.csv"), index=False)
    print("-" * 96, flush=True)
    print("DONE -> results.csv", flush=True)


if __name__ == "__main__":
    main()
