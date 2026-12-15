"""EXPLORATORY (not confirmatory) — 3-cycle halving check for the graveyard regime review.

Extends the calendar-cycle kill (n≈2, Binance 2017+) with Yahoo BTC-USD 2014-09+ so the
2016 halving cycle is fully in-sample → 3 completed post-halving windows. Questions:
1. Does the phase profile (6-18mo post-halving bull, 18-24mo crash) hold per-cycle?
2. Does the pre-registered-from-lore rule "long 6-18mo post-halving else flat" beat hold
   and/or the SMA200 overlay with 3 cycles?
3. Subsumption: how much of the calendar rule's exposure does the SMA200 overlay already
   carry (position overlap), and do calendar-only / trend-only days add anything?
4. Franchise flat-phase accounting: what does BTC do while the overlay sits in cash?
Costs 5bps/side on flips (same as the original kill). Multiplicity: this re-tests a rule
that was already looked at once (2026-07-06) — treat any positive as n=3 suggestive, never
deployable evidence.
"""
import json

import numpy as np
import pandas as pd

d = json.load(open("research/opus5-sweep-2026-08/graveyard-regime-review/btc_yahoo.json"))
r = d["chart"]["result"][0]
ts = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_localize(None).normalize()
close = pd.Series(r["indicators"]["quote"][0]["close"], index=ts, name="close").dropna()
close = close[~close.index.duplicated(keep="last")]
ret = close.pct_change().fillna(0.0)
print(f"BTC daily {close.index[0].date()} → {close.index[-1].date()}  n={len(close)}")

HALVINGS = [pd.Timestamp("2016-07-09"), pd.Timestamp("2020-05-11"), pd.Timestamp("2024-04-19")]
FEE = 5e-4

def months_since_halving(idx):
    out = pd.Series(np.nan, index=idx)
    cyc = pd.Series("", index=idx)
    for h in HALVINGS:
        m = (idx >= h)
        days = (idx[m] - h).days
        out.loc[idx[m]] = days / 30.44
        cyc.loc[idx[m]] = str(h.year)
    return out, cyc

msh, cyc = months_since_halving(close.index)

# 1. Phase profile per cycle
print("\n== Phase profile per cycle (cum return %, phase = months since halving) ==")
phases = [(0, 6), (6, 12), (12, 18), (18, 24), (24, 48)]
hdr = "cycle    " + "".join(f"{a}-{b}mo".rjust(12) for a, b in phases)
print(hdr)
for cyear in ["2016", "2020", "2024"]:
    row = f"{cyear}     "
    for a, b in phases:
        m = (cyc == cyear) & (msh >= a) & (msh < b)
        if m.sum() < 30:
            row += "  (no data)".rjust(12)
        else:
            cum = (1 + ret[m]).prod() - 1
            row += f"{cum*100:+11.1f}%"
    print(row)

# 2. Rule: long 6-18mo post-halving else flat — per cycle vs hold, + SMA200 overlay
sma = close.rolling(200).mean()
pos_cal = ((msh >= 6) & (msh < 18)).astype(float)
pos_tr = (close > sma).astype(float).fillna(0.0)

def perf(pos, r, label, sl=slice(None)):
    p = pos.shift(1).fillna(0.0).loc[sl]
    rr = r.loc[sl]
    flips = p.diff().abs().fillna(0.0)
    pnl = p * rr - flips * FEE
    eq = (1 + pnl).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    sd = pnl.std()
    sh = pnl.mean() / sd * np.sqrt(365) if sd > 0 else 0
    print(f"  {label:34s} ret {eq.iloc[-1]-1:+9.1%}  Sharpe {sh:5.2f}  maxDD {dd:6.1%}")
    return pnl

print("\n== Full 2014-09→2026-08 (3 completed halvings in-window) ==")
perf(pos_cal, ret, "calendar: long 6-18mo post-halving")
perf(pos_tr, ret, "SMA200 overlay (franchise analog)")
perf(pd.Series(1.0, index=ret.index), ret, "buy & hold")

print("\n== Per-cycle (halving → +30mo) ==")
for h in HALVINGS:
    sl = slice(h, h + pd.Timedelta(days=913))
    print(f" cycle {h.date()}:")
    perf(pos_cal, ret, "  calendar 6-18mo", sl)
    perf(pos_tr, ret, "  SMA200 overlay", sl)
    perf(pd.Series(1.0, index=ret.index), ret, "  hold", sl)

# 3. Subsumption: overlap + 2x2 cell returns
both = pos_cal.shift(1).fillna(0).astype(bool) & pos_tr.shift(1).fillna(0).astype(bool)
cal_only = pos_cal.shift(1).fillna(0).astype(bool) & ~pos_tr.shift(1).fillna(0).astype(bool)
tr_only = ~pos_cal.shift(1).fillna(0).astype(bool) & pos_tr.shift(1).fillna(0).astype(bool)
neither = ~pos_cal.shift(1).fillna(0).astype(bool) & ~pos_tr.shift(1).fillna(0).astype(bool)
print("\n== Subsumption 2x2 (mean daily bp | n days | ann%) ==")
for name, m in [("calendar∧trend", both), ("calendar-only (trend flat)", cal_only),
                ("trend-only (calendar flat)", tr_only), ("neither", neither)]:
    if m.sum():
        mu = ret[m].mean()
        print(f"  {name:28s} {mu*1e4:+7.1f}bp/d  n={m.sum():5d}  ann {mu*365*100:+7.1f}%")
agree = (pos_cal == pos_tr).mean()
print(f"  position agreement calendar vs SMA200: {agree:.1%}")

# 4. Franchise flat-phase accounting (what happens while the overlay is in cash)
flat = pos_tr.shift(1).fillna(0) == 0
print("\n== Overlay flat-phase accounting ==")
print(f"  days flat: {flat.mean():.1%}  | BTC mean while flat: {ret[flat].mean()*1e4:+.1f}bp/d "
      f"(ann {ret[flat].mean()*365*100:+.1f}%)  vol {ret[flat].std()*np.sqrt(365)*100:.0f}%")
print(f"  days long: {(~flat).mean():.1%} | BTC mean while long: {ret[~flat].mean()*1e4:+.1f}bp/d "
      f"(ann {ret[~flat].mean()*365*100:+.1f}%)  vol {ret[~flat].std()*np.sqrt(365)*100:.0f}%")
