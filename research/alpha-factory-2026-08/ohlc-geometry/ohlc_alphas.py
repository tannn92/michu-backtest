"""OHLC-geometry XS alphas — factory harness per frozen PREREG.txt."""
import json, glob, os
import numpy as np
import pandas as pd

SCR = "./research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
OUT = os.path.dirname(os.path.abspath(__file__))
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")

def load_panels():
    O, H, L, C, QV = {}, {}, {}, {}, {}
    for f in sorted(glob.glob(f"{SCR}/*.json")):
        sym = os.path.basename(f)[:-5]
        rows = json.load(open(f))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        m = a[:, 5] > 0  # volume>0 real trading
        if m.sum() < 60:
            continue
        a = a[m]
        idx = pd.to_datetime(a[:, 0], unit="ms")
        s = lambda col: pd.Series(a[:, col], index=idx)
        O[sym], H[sym], L[sym], C[sym], QV[sym] = s(1), s(2), s(3), s(4), s(6)
    P = {k: pd.DataFrame(v) for k, v in [("O", O), ("H", H), ("L", L), ("C", C), ("QV", QV)]}
    return P

P = load_panels()
O, H, L, C, QV = P["O"], P["H"], P["L"], P["C"], P["QV"]
print(f"panel: {C.shape[1]} symbols x {C.shape[0]} days ({C.index[0].date()}..{C.index[-1].date()})", flush=True)

RET = C.pct_change(fill_method=None)
ADV = QV.rolling(30, min_periods=30).mean()
# PIT top-50 by ADV, daily
rank_adv = ADV.rank(axis=1, ascending=False)
UNIV = rank_adv <= 50

rng = (H - L).where((H - L) > 0)
clv = ((C - L) / rng)
ushadow = ((H - np.maximum(O, C)) / rng)
body = ((C - O).abs() / rng)
rangepct = ((H - L) / C)

ALPHAS = {
    "A1_clv10":     clv.rolling(10, min_periods=8).mean(),
    "A2_lowshadow": -ushadow.rolling(10, min_periods=8).mean(),
    "A3_quiet":     -(rangepct.rolling(5, min_periods=4).mean()
                      / rangepct.rolling(60, min_periods=40).mean()),
    "A4_body10":    body.rolling(10, min_periods=8).mean(),
    "A5_gap10":     (O / C.shift(1) - 1).rolling(10, min_periods=8).mean(),
    "A6_nearhigh":  -(H.rolling(10, min_periods=8).max() - C) / C,
    "CTRL_mom7":    C.pct_change(7, fill_method=None),  # control factor, not a candidate
}

def run_alpha(sig, weekly=False):
    sig = sig.where(UNIV)
    r = sig.rank(axis=1)
    n = r.max(axis=1)
    top = r.ge(n * 2 / 3 + 1e-9, axis=0)
    bot = r.le(n / 3, axis=0)
    w = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
    tc = top.sum(axis=1).replace(0, np.nan)
    bc = bot.sum(axis=1).replace(0, np.nan)
    w[top] = 1.0
    w[bot] = -1.0
    w = w.where(top | bot, 0.0)
    w = w.mask(top, 0.5 / tc.values[:, None] * top).mask(bot, -0.5 / bc.values[:, None] * bot)
    if weekly:
        keep = pd.Series(range(len(w)), index=w.index) % 7 == 0
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pnl_gross = (w.shift(1) * RET).sum(axis=1, min_count=1).fillna(0.0)
    turn = (w - w.shift(1)).abs().sum(axis=1).fillna(0.0)
    pnl = pnl_gross - turn.shift(1).fillna(0.0) * COST  # cost paid when traded, hits next-day book
    return pnl, turn

def stats(pnl, lo, hi):
    p = pnl.loc[lo:hi]
    sd = p.std()
    sh = float(p.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0
    eq = (1 + p).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    return sh, float(eq.iloc[-1] - 1), dd, float(p.min())

# gap data-fact first (A5 precondition)
gapmag = (O / C.shift(1) - 1).where(UNIV).abs().stack()
print(f"A5 gap magnitude: median {gapmag.median():.2e}, p90 {gapmag.quantile(0.9):.2e}", flush=True)

ctrl_pnl, _ = run_alpha(ALPHAS["CTRL_mom7"])
mkt = RET.where(UNIV).mean(axis=1)

rows = []
pnls = {}
for name, sig in ALPHAS.items():
    if name == "CTRL_mom7":
        continue
    pnl, turn = run_alpha(sig)
    pnls[name] = pnl
    tr = stats(pnl, *TRAIN)
    te = stats(pnl, *TEST)
    te_slice = pnl.loc[TEST[0]:TEST[1]]
    cm = float(te_slice.corr(ctrl_pnl.loc[TEST[0]:TEST[1]]))
    mk = mkt.loc[TEST[0]:TEST[1]]
    beta = float(te_slice.cov(mk) / mk.var())
    rows.append(dict(alpha=name, train_sh=round(tr[0], 2), train_ret=round(tr[1], 3),
                     test_sh=round(te[0], 2), test_ret=round(te[1], 3), test_dd=round(te[2], 3),
                     worst_day=round(te[3], 3), turn_yr=round(float(turn.mean() * 365), 1),
                     corr_mom=round(cm, 2), beta_mkt=round(beta, 2)))
    pd.DataFrame(rows).to_csv(f"{OUT}/results.csv", index=False)
    print(rows[-1], flush=True)

# weekly variant for best 2 by TEST sharpe
best2 = sorted(rows, key=lambda r: -r["test_sh"])[:2]
for r0 in best2:
    pnl, turn = run_alpha(ALPHAS[r0["alpha"]], weekly=True)
    tr = stats(pnl, *TRAIN); te = stats(pnl, *TEST)
    rows.append(dict(alpha=r0["alpha"] + "_wk", train_sh=round(tr[0], 2), train_ret=round(tr[1], 3),
                     test_sh=round(te[0], 2), test_ret=round(te[1], 3), test_dd=round(te[2], 3),
                     worst_day=round(te[3], 3), turn_yr=round(float(turn.mean() * 365), 1),
                     corr_mom=np.nan, beta_mkt=np.nan))
    pd.DataFrame(rows).to_csv(f"{OUT}/results.csv", index=False)
    print(rows[-1], flush=True)
print("DONE", flush=True)

# post-run: controls for the weekly variants (completes the frozen scorecard)
if __name__ == "__main__":
    ctrl_wk, _ = run_alpha(ALPHAS["CTRL_mom7"], weekly=True)
    for nm in [r["alpha"][:-3] for r in rows if r["alpha"].endswith("_wk")]:
        pnl, _ = run_alpha(ALPHAS[nm], weekly=True)
        te = pnl.loc[TEST[0]:TEST[1]]
        mk = mkt.loc[TEST[0]:TEST[1]]
        print(nm + "_wk", "corr_mom_wk", round(float(te.corr(ctrl_wk.loc[TEST[0]:TEST[1]])), 2),
              "corr_mom_daily", round(float(te.corr(ctrl_pnl.loc[TEST[0]:TEST[1]])), 2),
              "beta", round(float(te.cov(mk) / mk.var()), 2), flush=True)
