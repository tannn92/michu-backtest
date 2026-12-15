"""Crash-event study — per frozen PREREG.txt (fable fork, 2026-08-30).

Run: PYTHONPATH=. .venv/bin/python research/crash-event-2026-08/event_study.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
COST_RT = 0.0013  # 13bps taker round-trip bar
HALVES = (("2020-01-01", "2023-12-31"), ("2024-01-01", "2099-01-01"))


def main():
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)

    # PIT top-50 (đúng công thức build_base)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    member = (rank <= 50) & ret.notna()
    mkt = ret.where(member).mean(axis=1)

    # event inputs (shift-1: không gồm ngày event)
    sig60 = ret.rolling(60, min_periods=40).std().shift(1)
    adv20 = qvol.rolling(20, min_periods=20).mean().shift(1)
    ev = (ret <= -2.5 * sig60) & (qvol >= 2 * adv20) & member

    # de-cluster: bỏ nếu cùng coin có event trong 5 ngày trước
    ev_dc = ev & ~ev.shift(1).fillna(False).rolling(5, min_periods=1).max().astype(bool)

    btc = ret["BTCUSDT"]
    btc_sig = btc.rolling(60, min_periods=40).std().shift(1)
    iso_day = btc.abs() < 1 * btc_sig
    sys_day = btc <= -1 * btc_sig

    hb = al.halving_band(close.index)
    bs = al.btc_state(close["BTCUSDT"])
    adj = ret.sub(mkt, axis=0)  # market-adjusted daily

    # build event table
    events = []
    ev_idx = np.where(ev_dc.values)
    dates, syms = close.index, close.columns
    for r, c in zip(*ev_idx):
        t = dates[r]
        typ = "ISOLATED" if bool(iso_day.iloc[r]) else ("SYSTEMIC" if bool(sys_day.iloc[r]) else "OTHER")
        row = dict(date=t, sym=syms[c], type=typ,
                   size=("top10" if rank.iloc[r, c] <= 10 else "11-50"),
                   band=str(hb.iloc[r]).split("@")[0] if pd.notna(hb.iloc[r]) else "NA",
                   state=bs.iloc[r] if pd.notna(bs.iloc[r]) else "NA",
                   ev_ret=float(ret.iloc[r, c]))
        a = adj.iloc[r + 1: r + 11, c].values if r + 10 < len(dates) else adj.iloc[r + 1:, c].values
        a = np.where(np.isnan(a), np.nan, a)
        for k in (1, 2, 3, 5, 10):
            row[f"car{k}"] = float(np.nansum(a[:k])) if len(a) >= 1 else np.nan
        for k in (2, 3, 5, 10):
            row[f"card{k}"] = float(np.nansum(a[1:k])) if len(a) >= 2 else np.nan
        events.append(row)
    E = pd.DataFrame(events)
    E.to_csv(os.path.join(OUT, "events.csv"), index=False)
    print(f"events (de-clustered, member-days): n={len(E)}  "
          f"ISOLATED={len(E[E.type=='ISOLATED'])} SYSTEMIC={len(E[E.type=='SYSTEMIC'])} "
          f"OTHER={len(E[E.type=='OTHER'])}")
    print(f"event ret median {E.ev_ret.median():.1%}")

    rows = []

    def cell(df, label, col):
        x = df[col].dropna()
        if len(x) == 0:
            return
        rows.append(dict(cell=label, metric=col, n=len(x),
                         median=round(float(x.median()), 5),
                         p25=round(float(x.quantile(.25)), 5),
                         p75=round(float(x.quantile(.75)), 5),
                         net=round(float(x.median()) - COST_RT, 5)))

    for typ in ("ISOLATED", "SYSTEMIC"):
        d = E[E.type == typ]
        for k in (1, 2, 3, 5, 10):
            cell(d, f"{typ}", f"car{k}")
        for k in (2, 3, 5, 10):
            cell(d, f"{typ}-delay", f"card{k}")
        for band in sorted(d.band.unique()):
            cell(d[d.band == band], f"{typ}|{band}", "car3")
        for st in ("up", "down", "side"):
            cell(d[d.state == st], f"{typ}|{st}", "car3")
        for sz in ("top10", "11-50"):
            cell(d[d["size"] == sz], f"{typ}|{sz}", "car3")
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, "results.csv"), index=False)

    print("\n=== MAIN TABLE (median CAR, market-adjusted; net = -13bps) ===")
    for _, r in R[~R.cell.str.contains(r"\|")].iterrows():
        print(f"  {r['cell']:>16s} {r['metric']:>6s}: n={r['n']:4d}  med {r['median']:+.4f} "
              f"[{r['p25']:+.4f},{r['p75']:+.4f}]  net {r['net']:+.4f}")
    print("\n=== CONDITIONED @car3 ===")
    for _, r in R[R.cell.str.contains(r"\|")].iterrows():
        print(f"  {r['cell']:>22s}: n={r['n']:4d}  med {r['median']:+.4f}  net {r['net']:+.4f}")

    # half-sample consistency for any qualifying cell (median net > 0, n>=30)
    print("\n=== HALF-SAMPLE CHECK (cells with net>0, n>=30) ===")
    qual = R[(R.net > 0) & (R.n >= 30)]
    for _, r in qual.iterrows():
        lbl = r["cell"]
        typ = lbl.split("|")[0].replace("-delay", "")
        d = E[E.type == typ]
        if "|" in lbl:
            key = lbl.split("|")[1]
            if key in ("up", "down", "side"):
                d = d[d.state == key]
            elif key in ("top10", "11-50"):
                d = d[d["size"] == key]
            else:
                d = d[d.band == key]
        col = r["metric"]
        m1 = d[(d.date >= HALVES[0][0]) & (d.date <= HALVES[0][1])][col].dropna()
        m2 = d[d.date >= HALVES[1][0]][col].dropna()
        med1 = float(m1.median()) - COST_RT if len(m1) else np.nan
        med2 = float(m2.median()) - COST_RT if len(m2) else np.nan
        ok = len(m1) and len(m2) and np.sign(med1) == np.sign(med2) and med1 > 0
        print(f"  {lbl:>22s} {col}: 20-23 net {med1:+.4f} (n{len(m1)}) | 24+ net {med2:+.4f} "
              f"(n{len(m2)}) -> {'CONSISTENT' if ok else 'FAIL'}")
    if len(qual) == 0:
        print("  (none)")
    print("\nDONE")


if __name__ == "__main__":
    main()
