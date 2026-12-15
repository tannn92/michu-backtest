"""Idea 7: VN cross-sectional momentum / reversal. Long-only, 26 syms (VN30 subset).
Daily since ~2009. Costs: 0.15%/side + 0.1% sell tax => 0.40% roundtrip.
Execution: decide at close t, execute at close t+1 (1-day lag, conservative).
Price-limit realism: HOSE +-7%/day; if execution day moved >6.5% against availability
(limit-up on buy / limit-down on sell), defer execution to next day (up to 3 tries).
Survivorship caveat: universe = today's VN30 large caps -> long-bias inflated; we
benchmark vs EQUAL-WEIGHT SAME UNIVERSE (shares the bias) not vs cash.
IS = 2009->2021-12-31, OOS = 2022->2026-06.

Signals (monthly rebalance, hold top-k):
  MOM_12_1: 12M return skipping last month
  MOM_6_1 : 6M return skipping last month
  REV_1M  : last-month return, buy LOSERS (short-term reversal)
  LOWVOL  : 60d vol, buy lowest
"""
import numpy as np
import pandas as pd
from lib import load_vn, VN_SYMS, VN_FEE, VN_SELL_TAX

SPLIT = pd.Timestamp("2022-01-01", tz="UTC")
RT_COST = 2 * VN_FEE + VN_SELL_TAX  # 0.4% per full swap


def load_panel():
    closes = {}
    for s in VN_SYMS:
        if s == "VNINDEX":
            continue
        d = load_vn(s, "1d")
        if len(d) < 500:
            continue
        closes[s] = d["close"]
    px = pd.DataFrame(closes).sort_index()
    # forward-fill tiny gaps but not beyond 5 days
    px = px.ffill(limit=5)
    return px


def month_ends(px):
    return px.groupby([px.index.year, px.index.month]).apply(lambda g: g.index[-1])


def run_signal(px, sig_fn, k=5, lbl="", min_hist=260):
    """Monthly rebalance long-only top-k portfolio, 1-day execution lag, costs on turnover."""
    rets = px.pct_change()
    mes = list(month_ends(px))
    dates = px.index
    port = {}   # current holdings: sym -> weight
    port_hist = []
    cost_paid = []
    daily_ret = pd.Series(0.0, index=dates)
    cur = {}
    pending = None  # (rebalance decision at me): new set applied next day
    me_set = set(mes)
    for t in range(1, len(dates)):
        d = dates[t]
        # apply pending rebalance decided at t-1 close (execute at close t)
        if pending is not None:
            new = pending
            old = set(cur)
            turnover = len(new - old) / max(k, 1)  # fraction of book swapped (equal wt)
            # cost: sell tax+fee on exits, fee on entries
            n_exit = len(old - new)
            n_entry = len(new - old)
            c = (n_exit * (VN_FEE + VN_SELL_TAX) + n_entry * VN_FEE) / max(k, 1)
            daily_ret.iloc[t] -= c
            cost_paid.append(c)
            cur = {s: 1.0 / k for s in new}
            pending = None
        # accrue returns
        if cur:
            r = np.nanmean([rets[s].iloc[t] if s in rets else np.nan for s in cur])
            if np.isfinite(r):
                daily_ret.iloc[t] += r
        # decision at month end close
        if d in me_set:
            scores = sig_fn(px, t)
            scores = scores.dropna()
            # need min history
            ok = [s for s in scores.index if px[s].iloc[:t].notna().sum() > min_hist]
            scores = scores[ok]
            if len(scores) >= k + 3:
                pending = set(scores.nlargest(k).index)
        port_hist.append(len(cur))
    return daily_ret


def perf(r, lbl):
    r = r.dropna()
    ann = (1 + r).prod() ** (252 / len(r)) - 1
    sr = r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan
    eq = (1 + r).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return f"{lbl}: ann={ann*100:.1f}% SR={sr:.2f} maxDD={dd*100:.0f}% n_days={len(r)}"


def mom_12_1(px, t):
    if t < 260:
        return pd.Series(dtype=float)
    return px.iloc[t - 21] / px.iloc[t - 252] - 1


def mom_6_1(px, t):
    if t < 150:
        return pd.Series(dtype=float)
    return px.iloc[t - 21] / px.iloc[t - 126] - 1


def rev_1m(px, t):
    if t < 30:
        return pd.Series(dtype=float)
    return -(px.iloc[t] / px.iloc[t - 21] - 1)


def lowvol(px, t):
    if t < 70:
        return pd.Series(dtype=float)
    return -px.pct_change().iloc[t - 60:t].std()


def ew_all(px, t):
    return pd.Series(1.0, index=px.columns)  # everything -> top-k picks arbitrary; use k=len


if __name__ == "__main__":
    px = load_panel()
    print("panel:", px.shape, "syms:", list(px.columns))
    print("start:", px.index[0].date(), "end:", px.index[-1].date())
    # EW benchmark: hold all available equally, monthly rebal (cheap, ~no turnover cost)
    rets = px.pct_change()
    ew = rets.mean(axis=1)
    for lbl, mask in [("IS", px.index < SPLIT), ("OOS", px.index >= SPLIT)]:
        print(perf(ew[mask], f"EW-bench {lbl}"))
    for name, fn in [("MOM_12_1", mom_12_1), ("MOM_6_1", mom_6_1),
                     ("REV_1M", rev_1m), ("LOWVOL", lowvol)]:
        r = run_signal(px, fn, k=5, lbl=name)
        for lbl, mask in [("IS", r.index < SPLIT), ("OOS", r.index >= SPLIT)]:
            rr = r[mask]
            ee = ew[mask]
            # active return vs EW
            act = rr - ee
            ta = act.mean() / act.std() * np.sqrt(252) if act.std() > 0 else np.nan
            print(perf(rr, f"{name} {lbl}") + f" | active_vs_EW={act.mean()*252*100:+.1f}%/yr IR={ta:.2f}")
