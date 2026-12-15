"""vn-etf-overlay-2026-09 — harness. Implements PREREG.md EXACTLY. Runs ONCE.

PREREG sha256 0e60d6bd382f3f508edbdde5e5929b58c1d3768c79531daa677a062d0e4285e9

Question: does franchise #014 (SMA200 long/flat holding overlay, claim = DRAWDOWN
REDUCTION) still transfer when the vehicle is a Vietnamese index ETF bought SPOT, at real
VN spot cost (commission + 0.10% sell tax + ETF spread), with the T+2 sell constraint and
the ETF's own tracking layer inside the signal?

Frozen conventions (PREREG §5):
  signal  sig_t = 1 if close_t > SMA200_t else 0 ; NaN while SMA not warm (EXCLUDED, the
          `vn30f-suite` bug: `close > NaN` is False silently coerces warm-up to flat)
  BASE    decide at close t -> fill at close t+1 -> held during r_cc(t+2) == shift(2)
  FAST    shift(1) (fill at the decision close; #014 / vn30f-suite convention)
  SLOW    shift(3) (the mandated "+1 day delay" battery item)
  T+2     a sell fill is postponed until >= buy_fill_day + 2 trading days
  cost    per side, charged on the FILL day; sell side additionally pays 0.10% tax
  Sharpe  per-trading-day net series (flat days = 0.0) x sqrt(252), rf = 0
  data    drop every volume == 0 bar first (VCI serves a fake flat pre-listing pad)

Usage: .venv/bin/python research/vn-etf-overlay-2026-09/harness.py
"""
from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 60)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRATCH = os.path.join(HERE, "scratch", "daily")
STORE = os.path.join(ROOT, "data_store", "stock_vn")

ANN = 252.0
SELL_TAX = 0.0010                      # 0.10% PIT on securities transfer, SELL notional
COMMISSION = {"BEST": 0.0010, "MEDIAN": 0.0015, "WORST": 0.0025}
SPREAD_HALF = {                        # tier -> level -> half-spread per side
    "A": {"BEST": 0.0003, "MEDIAN": 0.0005, "WORST": 0.0015},
    "B": {"BEST": 0.0010, "MEDIAN": 0.0020, "WORST": 0.0030},
    "C": {"BEST": 0.0020, "MEDIAN": 0.0040, "WORST": 0.0080},
}
TIER = {"E1VFVN30": "A", "FUEVFVND": "A",
        "FUEVN100": "B", "FUESSVFL": "B",
        "FUESSV30": "C", "FUEMAV30": "C", "FUESSV50": "C",
        "FUEDCMID": "C", "FUEKIV30": "C", "FUEIP100": "C"}
ETF_INDEX = {"E1VFVN30": "VN30", "FUEVFVND": "VNDIAMOND", "FUEVN100": "VN100",
             "FUESSVFL": "VNFINLEAD", "FUESSV30": "VN30", "FUEMAV30": "VN30",
             "FUESSV50": "VNX50", "FUEDCMID": "VNMIDCAP", "FUEKIV30": "VN30",
             "FUEIP100": "VN100"}
INDICES = ["VN30", "VNINDEX", "VN100"]
PRIMARY = "E1VFVN30"

ROWS: list[dict] = []
SRC: dict[str, str] = {}


# ------------------------------------------------------------------ data layer
def load(sym: str) -> pd.DataFrame | None:
    """scratch (this campaign's own fetch) first; data_store read-only fallback."""
    p = os.path.join(SCRATCH, f"{sym}.parquet")
    if os.path.exists(p):
        d = pd.read_parquet(p)
        if not d.empty:
            SRC[sym] = "scratch"
            d = d.copy()
            d["dt"] = pd.to_datetime(d["ts"])
            return _clean(d, sym)
    fs = sorted(glob.glob(os.path.join(STORE, sym, "1d", "*.parquet")))
    if fs:
        d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        SRC[sym] = "data_store(read-only fallback)"
        d = d.drop_duplicates("ts").copy()
        d["dt"] = pd.to_datetime(d["ts"], unit="ms")
        return _clean(d, sym)
    return None


def _clean(d: pd.DataFrame, sym: str) -> pd.DataFrame:
    d = d.drop_duplicates("dt").sort_values("dt").reset_index(drop=True)
    n0 = len(d)
    d = d[d["volume"] > 0].reset_index(drop=True)      # PREREG §4: drop VCI's fake pad
    d.attrs["dropped_zero_vol"] = n0 - len(d)
    d = d.set_index("dt")
    d["r"] = d["close"] / d["close"].shift(1) - 1.0
    return d


# ------------------------------------------------------------------ stat layer
def summarise(p: pd.Series) -> dict:
    p = p.dropna()
    if len(p) < 30 or p.std() == 0:
        return dict(n=len(p), sharpe=np.nan, ann=np.nan, maxdd=np.nan, vol=np.nan)
    eq = (1.0 + p).cumprod()
    return dict(n=int(len(p)),
                sharpe=float(p.mean() / p.std() * np.sqrt(ANN)),
                ann=float(eq.iloc[-1] ** (ANN / len(p)) - 1.0),
                maxdd=float((eq / eq.cummax() - 1.0).min()),
                vol=float(p.std() * np.sqrt(ANN)))


def maxdd(p: pd.Series) -> float:
    p = p.dropna()
    if len(p) < 2:
        return np.nan
    eq = (1.0 + p).cumprod()
    return float((eq / eq.cummax() - 1.0).min())


def dd_episodes(p: pd.Series, thresh: float = 0.15) -> int:
    """count distinct peak-to-trough episodes reaching >= thresh before a new peak."""
    eq = (1.0 + p.dropna()).cumprod()
    peak, trough, n, live = eq.iloc[0], eq.iloc[0], 0, False
    for v in eq:
        if v > peak:
            if live:
                n += 1
                live = False
            peak = trough = v
        else:
            trough = min(trough, v)
            if not live and trough / peak - 1.0 <= -thresh:
                live = True
    return n + (1 if live else 0)


def halves(idx: pd.DatetimeIndex) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    k = int(np.ceil(len(idx) / 2))
    return idx[:k], idx[k:]


def per_year(p: pd.Series) -> pd.DataFrame:
    g = p.groupby(p.index.year)
    return pd.DataFrame({
        "n": g.size(),
        "ret_pct": g.apply(lambda s: ((1 + s).prod() - 1) * 100),
        "sharpe": g.apply(lambda s: s.mean() / s.std() * np.sqrt(ANN) if s.std() > 0 else np.nan),
        "maxdd_pct": g.apply(lambda s: maxdd(s) * 100),
    }).round(2)


# --------------------------------------------------------------- signal layer
def sma_signal(close: pd.Series, n: int = 200, band: float = 0.0) -> pd.Series:
    """1 long / 0 flat, NaN while SMA not warm. band>0 = hysteresis on BOTH sides."""
    sma = close.rolling(n, min_periods=n).mean()
    if band == 0.0:
        return (close > sma).astype(float).where(sma.notna())
    up, dn = sma * (1.0 + band), sma * (1.0 - band)
    out = np.full(len(close), np.nan)
    state = np.nan
    c, u, d_, s = close.values, up.values, dn.values, sma.values
    for i in range(len(close)):
        if not np.isfinite(s[i]):
            continue
        if not np.isfinite(state):
            state = 1.0 if c[i] > s[i] else 0.0          # initialise on the plain rule
        elif state == 0.0 and c[i] > u[i]:
            state = 1.0
        elif state == 1.0 and c[i] < d_[i]:
            state = 0.0
        out[i] = state
    return pd.Series(out, index=close.index)


def run_book(px: pd.DataFrame, sig: pd.Series, lag: int, level: str, tier: str,
             t2_constraint: bool = True, zero_cost: bool = False) -> dict:
    """Stateful simulation. lag = held-shift (BASE 2 / FAST 1 / SLOW 3).

    desired[f] = sig[f-(lag-1)] is the position wanted at the fill on close day f.
    held during r[j] = position after the fill on day j-1.
    Cost is charged on the fill day itself.
    """
    comm = 0.0 if zero_cost else COMMISSION[level]
    half = 0.0 if zero_cost else SPREAD_HALF[tier][level]
    c_buy, c_sell = comm + half, comm + half + (0.0 if zero_cost else SELL_TAX)

    idx = px.index
    n = len(idx)
    desired = sig.shift(lag - 1).values if lag > 1 else sig.values
    r = px["r"].values

    pos_after = np.zeros(n)          # position after the fill on day f
    cost = np.zeros(n)
    cur, last_buy, n_buy, n_sell, n_blocked = 0.0, -10 ** 9, 0, 0, 0
    first_fill = None
    for f in range(n):
        d = desired[f]
        if np.isfinite(d):
            if d == 1.0 and cur == 0.0:
                cur, last_buy = 1.0, f
                cost[f] += c_buy
                n_buy += 1
                first_fill = f if first_fill is None else first_fill
            elif d == 0.0 and cur == 1.0:
                if (not t2_constraint) or f >= last_buy + 2:
                    cur = 0.0
                    cost[f] += c_sell
                    n_sell += 1
                else:
                    n_blocked += 1        # T+2 blocked: stay long one more day
        pos_after[f] = cur

    held = np.concatenate([[np.nan], pos_after[:-1]])       # held during r[j]
    # evaluation window: first day the held position is defined by a warm signal
    warm = np.where(np.isfinite(desired))[0]
    if len(warm) == 0:
        return {}
    start = warm[0]                           # the FIRST possible fill day: both books
    #                                           are flat during r[start] and establish at its close
    ev = idx[start:]
    net = pd.Series(held[start:] * np.nan_to_num(r[start:]) - cost[start:], index=ev)
    gross = pd.Series(held[start:] * np.nan_to_num(r[start:]), index=ev)
    pos_s = pd.Series(held[start:], index=ev)
    return dict(net=net, gross=gross, pos=pos_s, ev=ev,
                n_buy=n_buy, n_sell=n_sell, n_blocked=n_blocked,
                switches=n_buy + n_sell, cost_total=float(cost[start:].sum()),
                c_buy=c_buy, c_sell=c_sell)


def hold_book(px: pd.DataFrame, ev: pd.DatetimeIndex, level: str, tier: str,
              zero_cost: bool = False) -> pd.Series:
    """buy & hold the SAME ETF over the SAME window; pays one buy-side cost on day 1."""
    comm = 0.0 if zero_cost else COMMISSION[level]
    half = 0.0 if zero_cost else SPREAD_HALF[tier][level]
    s = px["r"].reindex(ev).fillna(0.0).copy()
    s.iloc[0] = -(comm + half)          # flat during r[ev0]; buys at its close, pays entry
    return s


def register(look: str, desc: str, kind: str, sym: str, net: pd.Series,
             extra: dict | None = None) -> dict:
    s = summarise(net)
    h1, h2 = halves(net.dropna().index)
    a, b = summarise(net.loc[h1]), summarise(net.loc[h2])
    row = dict(look=look, description=desc, kind=kind, symbol=sym,
               n_days=s["n"], sharpe=round(s["sharpe"], 3),
               ann_pct=round(s["ann"] * 100, 2), maxdd_pct=round(s["maxdd"] * 100, 2),
               vol_pct=round(s["vol"] * 100, 2),
               sharpe_h1=round(a["sharpe"], 3), sharpe_h2=round(b["sharpe"], 3),
               maxdd_h1_pct=round(a["maxdd"] * 100, 2), maxdd_h2_pct=round(b["maxdd"] * 100, 2))
    if extra:
        row.update(extra)
    ROWS.append(row)
    return row


def show(row: dict, net: pd.Series, years: bool = False) -> None:
    print(f"\n[{row['look']}] {row['description']}  ({row['kind']}, {row['symbol']})")
    print(f"    n={row['n_days']}  SHARPE={row['sharpe']}  ann={row['ann_pct']}%  "
          f"maxDD={row['maxdd_pct']}%  vol={row['vol_pct']}%")
    print(f"    halves: Sharpe {row['sharpe_h1']} / {row['sharpe_h2']}   "
          f"maxDD {row['maxdd_h1_pct']}% / {row['maxdd_h2_pct']}%")
    for k in ("switches", "sw_per_yr", "time_in_mkt_pct", "cost_paid_pct_yr", "t2_blocked"):
        if k in row:
            print(f"    {k}={row[k]}", end="  ")
    if any(k in row for k in ("switches",)):
        print()
    if years:
        print(per_year(net).to_string().replace("\n", "\n       "))


# =============================================================================
def main() -> None:
    print("=" * 100)
    print("CAMPAIGN vn-etf-overlay-2026-09 — TEST RUN (single execution)")
    print("PREREG sha256 0e60d6bd382f3f508edbdde5e5929b58c1d3768c79531daa677a062d0e4285e9")
    print("=" * 100)

    etfs = list(TIER.keys())
    px = {}
    for s in etfs + INDICES + ["VNDIAMOND", "VNFINLEAD", "VNX50", "VNMIDCAP"]:
        d = load(s)
        if d is not None and len(d) > 220:
            px[s] = d

    # ------------------------------------------------------- §A COVERAGE / QC
    print("\n### A. DATA COVERAGE (post zero-volume filter) ###")
    for s in etfs + INDICES:
        if s not in px:
            print(f"  {s:10s} ABSENT")
            continue
        d = px[s]
        turn = (d["close"] * d["volume"])
        print(f"  {s:10s} src={SRC[s]:28s} n={len(d):5d} "
              f"{d.index.min().date()} -> {d.index.max().date()}  "
              f"dropped_zero_vol={d.attrs.get('dropped_zero_vol', 0):4d}  "
              f"tier={TIER.get(s,'-')}  med_turnover_250={turn.tail(250).median()/1e9:.3f} tỷVND")
    # cross-check scratch vs data_store on the primary
    fs = sorted(glob.glob(os.path.join(STORE, PRIMARY, "1d", "*.parquet")))
    if fs and SRC.get(PRIMARY) == "scratch":
        ds = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("ts")
        ds["dt"] = pd.to_datetime(ds["ts"], unit="ms")
        ds = ds[ds.volume > 0].set_index("dt").sort_index()
        j = px[PRIMARY][["close"]].join(ds[["close"]], rsuffix="_store", how="inner")
        ratio = (j["close"] / j["close_store"]).describe()
        print(f"  CROSS-CHECK {PRIMARY} scratch vs data_store: n_common={len(j)} "
              f"price-ratio min={ratio['min']:.6f} max={ratio['max']:.6f} "
              f"(constant ratio = same series, different unit scale)")

    # ----------------------------------------------- §1 PRIMARY (look 1 + 2)
    print("\n" + "=" * 100)
    print("### 1. PRIMARY LOOK — E1VFVN30, S-ETF signal, SMA200, BASE lag, MEDIAN cost ###")
    print("=" * 100)
    p = px[PRIMARY]
    sig = sma_signal(p["close"], 200)
    bk = run_book(p, sig, lag=2, level="MEDIAN", tier="A")
    ev = bk["ev"]
    hold = hold_book(p, ev, "MEDIAN", "A")
    yrs = len(ev) / ANN
    ex = dict(switches=bk["switches"], sw_per_yr=round(bk["switches"] / yrs, 2),
              time_in_mkt_pct=round(float(bk["pos"].mean() * 100), 1),
              cost_paid_pct_yr=round(bk["cost_total"] / yrs * 100, 2),
              t2_blocked=bk["n_blocked"], cost_level="MEDIAN", lag="BASE(shift2)")
    print(f"  window {ev.min().date()} -> {ev.max().date()}  n={len(ev)} ({yrs:.2f} yr)")
    print(f"  cost/side: buy {bk['c_buy']*100:.3f}%  sell {bk['c_sell']*100:.3f}%  "
          f"(RT {(bk['c_buy']+bk['c_sell'])*100:.3f}%)")
    r1 = register("L1", "SMA200 long/flat overlay on E1VFVN30 (S-ETF)", "candidate",
                  PRIMARY, bk["net"], ex)
    show(r1, bk["net"], years=True)
    r2 = register("L2", "buy & hold E1VFVN30 (benchmark)", "benchmark", PRIMARY, hold,
                  dict(cost_level="MEDIAN", lag="n/a"))
    show(r2, hold, years=True)

    # ---- FROZEN PASS RULE
    h1, h2 = halves(ev)
    t1 = bool(maxdd(bk["net"].loc[h1]) > maxdd(hold.loc[h1])
              and maxdd(bk["net"].loc[h2]) > maxdd(hold.loc[h2]))
    t2 = bool(r1["sharpe"] >= r2["sharpe"] - 0.10)
    nep = dd_episodes(hold, 0.15)
    inconc = (yrs < 6) or (bk["switches"] < 15) or (nep < 2)
    verdict = "INCONCLUSIVE" if inconc else ("TRANSFERS" if (t1 and t2) else "DOES-NOT-TRANSFER")
    print("\n  -- FROZEN PASS RULE (PREREG §6) --")
    print(f"     T1 maxDD halves: overlay {maxdd(bk['net'].loc[h1])*100:.2f}% / "
          f"{maxdd(bk['net'].loc[h2])*100:.2f}%  vs hold "
          f"{maxdd(hold.loc[h1])*100:.2f}% / {maxdd(hold.loc[h2])*100:.2f}%  -> T1={t1}")
    print(f"     T2 Sharpe: overlay {r1['sharpe']} vs hold {r2['sharpe']} "
          f"(bar hold-0.10 = {round(r2['sharpe']-0.10,3)}) -> T2={t2}")
    print(f"     sample gate: years={yrs:.2f} (>=6) switches={bk['switches']} (>=15) "
          f"hold DD>=15% episodes={nep} (>=2) -> INCONCLUSIVE={inconc}")
    print(f"     *** VERDICT (PRIMARY) = {verdict} ***")
    ROWS[-2]["T1_dd_reduced_both_halves"] = t1
    ROWS[-2]["T2_sharpe_not_degraded"] = t2
    ROWS[-2]["verdict"] = verdict

    # ------------------------------------------- §2 cost + lag brackets (21-24)
    print("\n" + "=" * 100)
    print("### 2. COST BRACKET (L21/L22) AND LAG BRACKET (L23/L24) — declared sensitivities ###")
    print("=" * 100)
    for lvl, lk in (("BEST", "L21"), ("WORST", "L22")):
        b = run_book(p, sig, 2, lvl, "A")
        hd = hold_book(p, b["ev"], lvl, "A")
        rr = register(lk, f"PRIMARY at {lvl} cost", "sensitivity", PRIMARY, b["net"],
                      dict(cost_level=lvl, lag="BASE(shift2)", switches=b["switches"],
                           cost_paid_pct_yr=round(b["cost_total"] / yrs * 100, 2),
                           hold_sharpe=round(summarise(hd)["sharpe"], 3)))
        show(rr, b["net"])
    for lg, nm, lk in ((1, "FAST(shift1)", "L23"), (3, "SLOW(shift3)=delay+1", "L24")):
        b = run_book(p, sig, lg, "MEDIAN", "A")
        hd = hold_book(p, b["ev"], "MEDIAN", "A")
        hh1, hh2 = halves(b["ev"])
        rr = register(lk, f"PRIMARY with {nm}", "sensitivity", PRIMARY, b["net"],
                      dict(cost_level="MEDIAN", lag=nm, switches=b["switches"],
                           t2_blocked=b["n_blocked"],
                           hold_sharpe=round(summarise(hd)["sharpe"], 3),
                           T1_dd_reduced_both_halves=bool(
                               maxdd(b["net"].loc[hh1]) > maxdd(hd.loc[hh1])
                               and maxdd(b["net"].loc[hh2]) > maxdd(hd.loc[hh2])),
                           T2_sharpe_not_degraded=bool(
                               summarise(b["net"])["sharpe"] >= summarise(hd)["sharpe"] - 0.10)))
        show(rr, b["net"])

    # --------------------------------------------- §3 SMA / band grid (16-20)
    print("\n" + "=" * 100)
    print("### 3. DECLARED SENSITIVITY GRID (L16-L20) — reported in full, NOT selected from ###")
    print("=" * 100)
    grid = []
    for n_, lk in ((100, "L16"), (150, "L17"), (250, "L18")):
        s_ = sma_signal(p["close"], n_)
        b = run_book(p, s_, 2, "MEDIAN", "A")
        hd = hold_book(p, b["ev"], "MEDIAN", "A")
        hh1, hh2 = halves(b["ev"])
        st = summarise(b["net"])
        grid.append(dict(look=lk, variant=f"SMA{n_}", sharpe=round(st["sharpe"], 3),
                         ann=round(st["ann"] * 100, 2), maxdd=round(st["maxdd"] * 100, 2),
                         hold_sharpe=round(summarise(hd)["sharpe"], 3),
                         hold_maxdd=round(summarise(hd)["maxdd"] * 100, 2),
                         switches=b["switches"],
                         T1=bool(maxdd(b["net"].loc[hh1]) > maxdd(hd.loc[hh1])
                                 and maxdd(b["net"].loc[hh2]) > maxdd(hd.loc[hh2])),
                         T2=bool(st["sharpe"] >= summarise(hd)["sharpe"] - 0.10)))
        register(lk, f"PRIMARY with SMA{n_}", "sensitivity", PRIMARY, b["net"],
                 dict(cost_level="MEDIAN", lag="BASE(shift2)", switches=b["switches"],
                      T1_dd_reduced_both_halves=grid[-1]["T1"],
                      T2_sharpe_not_degraded=grid[-1]["T2"]))
    for bd, lk in ((0.02, "L19"), (0.05, "L20")):
        s_ = sma_signal(p["close"], 200, band=bd)
        b = run_book(p, s_, 2, "MEDIAN", "A")
        hd = hold_book(p, b["ev"], "MEDIAN", "A")
        hh1, hh2 = halves(b["ev"])
        st = summarise(b["net"])
        grid.append(dict(look=lk, variant=f"SMA200 band±{bd*100:.0f}%",
                         sharpe=round(st["sharpe"], 3), ann=round(st["ann"] * 100, 2),
                         maxdd=round(st["maxdd"] * 100, 2),
                         hold_sharpe=round(summarise(hd)["sharpe"], 3),
                         hold_maxdd=round(summarise(hd)["maxdd"] * 100, 2),
                         switches=b["switches"],
                         T1=bool(maxdd(b["net"].loc[hh1]) > maxdd(hd.loc[hh1])
                                 and maxdd(b["net"].loc[hh2]) > maxdd(hd.loc[hh2])),
                         T2=bool(st["sharpe"] >= summarise(hd)["sharpe"] - 0.10)))
        register(lk, f"PRIMARY with SMA200 band ±{bd*100:.0f}%", "sensitivity", PRIMARY,
                 b["net"], dict(cost_level="MEDIAN", lag="BASE(shift2)",
                                switches=b["switches"],
                                T1_dd_reduced_both_halves=grid[-1]["T1"],
                                T2_sharpe_not_degraded=grid[-1]["T2"]))
    grid.insert(0, dict(look="L1", variant="SMA200 (PRIMARY)", sharpe=r1["sharpe"],
                        ann=r1["ann_pct"], maxdd=r1["maxdd_pct"], hold_sharpe=r2["sharpe"],
                        hold_maxdd=r2["maxdd_pct"], switches=bk["switches"], T1=t1, T2=t2))
    print(pd.DataFrame(grid).to_string(index=False))

    # ------------------------------------------------ §4 S-IDX secondary (L3)
    print("\n" + "=" * 100)
    print("### 4. L3 — SIGNAL FROM THE INDEX (VN30), EXECUTION ON THE ETF ###")
    print("=" * 100)
    if "VN30" in px:
        isig = sma_signal(px["VN30"]["close"], 200).reindex(p.index).ffill(limit=1)
        b = run_book(p, isig, 2, "MEDIAN", "A")
        hd = hold_book(p, b["ev"], "MEDIAN", "A")
        hh1, hh2 = halves(b["ev"])
        st = summarise(b["net"])
        rr = register("L3", "SMA200 on VN30 index -> execute on E1VFVN30", "secondary",
                      PRIMARY, b["net"],
                      dict(cost_level="MEDIAN", lag="BASE(shift2)", switches=b["switches"],
                           sw_per_yr=round(b["switches"] / (len(b["ev"]) / ANN), 2),
                           time_in_mkt_pct=round(float(b["pos"].mean() * 100), 1),
                           hold_sharpe=round(summarise(hd)["sharpe"], 3),
                           T1_dd_reduced_both_halves=bool(
                               maxdd(b["net"].loc[hh1]) > maxdd(hd.loc[hh1])
                               and maxdd(b["net"].loc[hh2]) > maxdd(hd.loc[hh2])),
                           T2_sharpe_not_degraded=bool(st["sharpe"] >= summarise(hd)["sharpe"] - 0.10)))
        show(rr, b["net"], years=True)
        # D2 signal disagreement
        cmp_ = pd.DataFrame({"etf": sig, "idx": isig}).dropna()
        dis = (cmp_["etf"] != cmp_["idx"])
        fwd = p["r"].shift(-2).reindex(cmp_.index)      # what BASE execution would earn
        print(f"\n  [D2] S-ETF vs S-IDX disagree on {int(dis.sum())}/{len(cmp_)} warm days "
              f"({dis.mean()*100:.2f}%)")
        print(f"       mean fwd r_cc(t+2) on disagreement days when S-ETF=1,S-IDX=0: "
              f"{fwd[dis & (cmp_['etf']==1)].mean()*1e4:.2f} bps (n={int((dis & (cmp_['etf']==1)).sum())})")
        print(f"       mean fwd r_cc(t+2) on disagreement days when S-ETF=0,S-IDX=1: "
              f"{fwd[dis & (cmp_['etf']==0)].mean()*1e4:.2f} bps (n={int((dis & (cmp_['etf']==0)).sum())})")
    else:
        print("  BLOCKED-DATA: VN30 index series unavailable from both scratch and data_store.")

    # ---------------------------------------- §5 secondary ETFs (L4-L12) + idx
    print("\n" + "=" * 100)
    print("### 5. SECONDARY ETFs (L4-L12) — INCONCLUSIVE-BY-CONSTRUCTION, sign agreement only ###")
    print("=" * 100)
    sec = []
    for i, s in enumerate([x for x in etfs if x != PRIMARY]):
        if s not in px:
            continue
        d = px[s]
        sg = sma_signal(d["close"], 200)
        b = run_book(d, sg, 2, "MEDIAN", TIER[s])
        if not b:
            continue
        hd = hold_book(d, b["ev"], "MEDIAN", TIER[s])
        hh1, hh2 = halves(b["ev"])
        st, sh = summarise(b["net"]), summarise(hd)
        y = len(b["ev"]) / ANN
        T1 = bool(maxdd(b["net"].loc[hh1]) > maxdd(hd.loc[hh1])
                  and maxdd(b["net"].loc[hh2]) > maxdd(hd.loc[hh2]))
        T2 = bool(st["sharpe"] >= sh["sharpe"] - 0.10)
        sec.append(dict(look=f"L{4+i}", etf=s, tier=TIER[s], years=round(y, 2),
                        n=st["n"], sw=b["switches"],
                        ov_sharpe=round(st["sharpe"], 3), hd_sharpe=round(sh["sharpe"], 3),
                        ov_ann=round(st["ann"] * 100, 2), hd_ann=round(sh["ann"] * 100, 2),
                        ov_dd=round(st["maxdd"] * 100, 2), hd_dd=round(sh["maxdd"] * 100, 2),
                        T1=T1, T2=T2, dd_ep=dd_episodes(hd, 0.15)))
        register(f"L{4+i}", f"SMA200 overlay on {s}", "secondary", s, b["net"],
                 dict(cost_level="MEDIAN", lag="BASE(shift2)", switches=b["switches"],
                      hold_sharpe=round(sh["sharpe"], 3),
                      T1_dd_reduced_both_halves=T1, T2_sharpe_not_degraded=T2,
                      verdict="INCONCLUSIVE-BY-CONSTRUCTION"))
    print(pd.DataFrame(sec).to_string(index=False))
    print(f"\n  sign agreement on T1 (DD reduced both halves): "
          f"{sum(x['T1'] for x in sec)}/{len(sec)}   "
          f"on T2 (Sharpe not degraded): {sum(x['T2'] for x in sec)}/{len(sec)}   "
          f"on BOTH: {sum(x['T1'] and x['T2'] for x in sec)}/{len(sec)}")

    print("\n### 5b. INDEX REFERENCES (L13-L15) — untradeable, reference only ###")
    ref = []
    for i, s in enumerate(INDICES):
        if s not in px:
            print(f"  {s}: ABSENT")
            continue
        d = px[s]
        sg = sma_signal(d["close"], 200)
        b = run_book(d, sg, 2, "MEDIAN", "A")
        hd = hold_book(d, b["ev"], "MEDIAN", "A")
        st, sh = summarise(b["net"]), summarise(hd)
        hh1, hh2 = halves(b["ev"])
        ref.append(dict(look=f"L{13+i}", index=s, n=st["n"],
                        years=round(len(b["ev"]) / ANN, 1), sw=b["switches"],
                        ov_sharpe=round(st["sharpe"], 3), hd_sharpe=round(sh["sharpe"], 3),
                        ov_ann=round(st["ann"] * 100, 2), hd_ann=round(sh["ann"] * 100, 2),
                        ov_dd=round(st["maxdd"] * 100, 2), hd_dd=round(sh["maxdd"] * 100, 2),
                        T1=bool(maxdd(b["net"].loc[hh1]) > maxdd(hd.loc[hh1])
                                and maxdd(b["net"].loc[hh2]) > maxdd(hd.loc[hh2])),
                        T2=bool(st["sharpe"] >= sh["sharpe"] - 0.10)))
        register(f"L{13+i}", f"SMA200 overlay on index {s} (untradeable ref)", "reference",
                 s, b["net"], dict(cost_level="MEDIAN", lag="BASE(shift2)",
                                   switches=b["switches"], hold_sharpe=round(sh["sharpe"], 3)))
    if ref:
        print(pd.DataFrame(ref).to_string(index=False))

    # ---------------------------------------------------------- §6 G2 BATTERY
    print("\n" + "=" * 100)
    print("### 6. BATTERY (PREREG §8) — downgrade-only, run after the frozen TEST ###")
    print("=" * 100)
    net, gross = bk["net"], bk["gross"]
    print("\n  [B1] halves — printed with L1/L2 above.")

    k = 20
    ns = net.sort_values(ascending=False)
    hs = hold.sort_values(ascending=False)
    net_cs = net.drop(ns.index[:k])
    hold_cs = hold.drop(hs.index[:k])
    print(f"  [B2] crash-strip (drop top-{k} pnl days from EACH book, matched control):")
    print(f"       overlay Sharpe {r1['sharpe']} -> {summarise(net_cs)['sharpe']:.3f}   "
          f"ann {r1['ann_pct']}% -> {summarise(net_cs)['ann']*100:.2f}%   "
          f"maxDD {r1['maxdd_pct']}% -> {summarise(net_cs)['maxdd']*100:.2f}%")
    print(f"       hold    Sharpe {r2['sharpe']} -> {summarise(hold_cs)['sharpe']:.3f}   "
          f"ann {r2['ann_pct']}% -> {summarise(hold_cs)['ann']*100:.2f}%   "
          f"maxDD {r2['maxdd_pct']}% -> {summarise(hold_cs)['maxdd']*100:.2f}%")
    print(f"       top-{k} share of total pnl: overlay "
          f"{ns.iloc[:k].sum()/net.sum()*100:.1f}%  hold {hs.iloc[:k].sum()/hold.sum()*100:.1f}%")

    print("  [B3] cost x2 (every component doubled):")
    bx = run_book(p, sig, 2, "MEDIAN", "A")
    # exact x2: rebuild with doubled constants
    save_c, save_s, save_t = COMMISSION["MEDIAN"], SPREAD_HALF["A"]["MEDIAN"], SELL_TAX
    globals()["COMMISSION"]["MEDIAN"] = save_c * 2
    globals()["SPREAD_HALF"]["A"]["MEDIAN"] = save_s * 2
    globals()["SELL_TAX"] = save_t * 2
    bx2 = run_book(p, sig, 2, "MEDIAN", "A")
    hdx2 = hold_book(p, bx2["ev"], "MEDIAN", "A")
    globals()["COMMISSION"]["MEDIAN"] = save_c
    globals()["SPREAD_HALF"]["A"]["MEDIAN"] = save_s
    globals()["SELL_TAX"] = save_t
    sx = summarise(bx2["net"])
    hx1, hx2 = halves(bx2["ev"])
    print(f"       overlay Sharpe {r1['sharpe']} -> {sx['sharpe']:.3f}   "
          f"ann {r1['ann_pct']}% -> {sx['ann']*100:.2f}%   maxDD {sx['maxdd']*100:.2f}%   "
          f"hold Sharpe {summarise(hdx2)['sharpe']:.3f}")
    print(f"       T1={bool(maxdd(bx2['net'].loc[hx1])>maxdd(hdx2.loc[hx1]) and maxdd(bx2['net'].loc[hx2])>maxdd(hdx2.loc[hx2]))}"
          f"  T2={bool(sx['sharpe'] >= summarise(hdx2)['sharpe'] - 0.10)}")
    register("B3", "PRIMARY at x2 MEDIAN cost", "battery", PRIMARY, bx2["net"],
             dict(cost_level="MEDIANx2", lag="BASE(shift2)", switches=bx2["switches"],
                  hold_sharpe=round(summarise(hdx2)["sharpe"], 3)))

    print("  [B4] delay +1 — see L24 above.")
    print("  [B5] per-year — printed with L1/L2 above. worst year:")
    py_o, py_h = per_year(net), per_year(hold)
    print(f"       overlay worst year {py_o['ret_pct'].idxmin()} {py_o['ret_pct'].min():.2f}%  "
          f"| hold worst year {py_h['ret_pct'].idxmin()} {py_h['ret_pct'].min():.2f}%")
    print(f"       years overlay beats hold on return: "
          f"{int((py_o['ret_pct'] > py_h['ret_pct']).sum())}/{len(py_o)}   "
          f"on maxDD (less negative): {int((py_o['maxdd_pct'] > py_h['maxdd_pct']).sum())}/{len(py_o)}")
    print("       side-by-side per-year:")
    both = py_o[["ret_pct", "maxdd_pct"]].join(py_h[["ret_pct", "maxdd_pct"]],
                                               lsuffix="_ov", rsuffix="_hold")
    print(both.to_string().replace("\n", "\n       "))

    print(f"  [B6] turnover: switches={bk['switches']} ({bk['switches']/yrs:.2f}/yr)  "
          f"time-in-market={bk['pos'].mean()*100:.1f}%  "
          f"total cost paid={bk['cost_total']*100:.2f}% over {yrs:.2f}yr "
          f"= {bk['cost_total']/yrs*100:.2f}%/yr   T+2-blocked sells={bk['n_blocked']}")

    bg = run_book(p, sig, 2, "MEDIAN", "A", zero_cost=True)
    hg = hold_book(p, bg["ev"], "MEDIAN", "A", zero_cost=True)
    sg_, sh_ = summarise(bg["net"]), summarise(hg)
    hg1, hg2 = halves(bg["ev"])
    print(f"  [B7] GROSS (zero cost): overlay Sharpe {sg_['sharpe']:.3f} ann {sg_['ann']*100:.2f}% "
          f"maxDD {sg_['maxdd']*100:.2f}%  |  hold Sharpe {sh_['sharpe']:.3f} "
          f"ann {sh_['ann']*100:.2f}% maxDD {sh_['maxdd']*100:.2f}%")
    print(f"       GROSS T1={bool(maxdd(bg['net'].loc[hg1])>maxdd(hg.loc[hg1]) and maxdd(bg['net'].loc[hg2])>maxdd(hg.loc[hg2]))}"
          f"  T2={bool(sg_['sharpe'] >= sh_['sharpe'] - 0.10)}   "
          f"(gross-pass + net-fail = kill-type 2; gross-fail = kill-type 4)")
    register("B7", "PRIMARY gross (zero cost)", "battery", PRIMARY, bg["net"],
             dict(cost_level="ZERO", lag="BASE(shift2)", switches=bg["switches"],
                  hold_sharpe=round(sh_["sharpe"], 3)))

    # --------------------------------------------- §7 D1/D3 ETF vs INDEX facts
    print("\n" + "=" * 100)
    print("### 7. DATA-FACT: ETF vs INDEX (D1 tracking / D3 adjustment) ###")
    print("=" * 100)
    trk = []
    for s in etfs:
        ix = ETF_INDEX.get(s)
        if s not in px or ix not in px:
            continue
        j = pd.DataFrame({"e": px[s]["close"], "i": px[ix]["close"]}).dropna()
        if len(j) < 250:
            continue
        re_, ri_ = j["e"].pct_change(), j["i"].pct_change()
        d = (re_ - ri_).dropna()
        rat = np.log(j["e"] / j["i"])
        tnum = np.arange(len(rat))
        slope = np.polyfit(tnum, rat.values, 1)[0]
        trk.append(dict(etf=s, index=ix, n=len(j),
                        first=str(j.index.min().date()), last=str(j.index.max().date()),
                        corr=round(float(re_.corr(ri_)), 4),
                        te_ann_pct=round(float(d.std() * np.sqrt(ANN) * 100), 2),
                        ratio_drift_pct_yr=round(float((np.exp(slope * ANN) - 1) * 100), 3),
                        ratio_first=round(float(np.exp(rat.iloc[0])), 5),
                        ratio_last=round(float(np.exp(rat.iloc[-1])), 5),
                        n_resid_lt_m150bps=int((d < -0.015).sum())))
    if trk:
        print(pd.DataFrame(trk).to_string(index=False))
    # D3 detail on the primary
    ix = ETF_INDEX[PRIMARY]
    if ix in px:
        j = pd.DataFrame({"e": px[PRIMARY]["close"], "i": px[ix]["close"]}).dropna()
        d = (j["e"].pct_change() - j["i"].pct_change()).dropna()
        bad = d[d < -0.015]
        print(f"\n  [D3] {PRIMARY} days with (r_etf - r_index) < -1.5%: n={len(bad)}")
        if len(bad):
            print("       " + ", ".join(f"{k.date()}:{v*100:.2f}%" for k, v in bad.items()))
            print("       by year: " + str(bad.groupby(bad.index.year).size().to_dict()))
        print(f"       symmetric control, > +1.5%: n={int((d > 0.015).sum())} "
              f"(a distribution artifact is ONE-SIDED; a symmetric count means it is noise)")

    # --------------------------------------- §8 D4 overnight vs intraday (desc)
    print("\n### 8. D4 DESCRIPTIVE — overnight vs intraday on E1VFVN30 (replicates vn30f V3) ###")
    r_on = (p["open"] / p["close"].shift(1) - 1.0).dropna()
    r_id = (p["close"] / p["open"] - 1.0).reindex(r_on.index).dropna()
    r_on = r_on.reindex(r_id.index)
    tbl = pd.DataFrame({
        "overnight(close->open)": [r_on.mean() * 1e4, r_on.std() * 1e4,
                                   r_on.mean() / (r_on.std() / np.sqrt(len(r_on))),
                                   ((1 + r_on).prod() - 1) * 100],
        "intraday(open->close)": [r_id.mean() * 1e4, r_id.std() * 1e4,
                                  r_id.mean() / (r_id.std() / np.sqrt(len(r_id))),
                                  ((1 + r_id).prod() - 1) * 100],
    }, index=["mean_bps", "std_bps", "t", "cum_pct"]).round(2)
    print(tbl.to_string().replace("\n", "\n     "))

    # ------------------------------------------------------- §9 CURRENT STATE
    print("\n" + "=" * 100)
    print("### 9. CURRENT STATE (deliverable for manual use) ###")
    print("=" * 100)
    cur = []
    for s in etfs + INDICES:
        if s not in px:
            continue
        d = px[s]
        sm = d["close"].rolling(200, min_periods=200).mean()
        st = (d["close"] > sm).astype(float).where(sm.notna())
        st_ = st.dropna()
        if st_.empty:
            continue
        last = st_.iloc[-1]
        flips = st_[st_ != st_.shift(1)]
        flip_dt = flips.index[-1]
        cur.append(dict(symbol=s, kind="ETF" if s in TIER else "INDEX",
                        last_bar=str(d.index[-1].date()),
                        close=round(float(d["close"].iloc[-1]), 2),
                        sma200=round(float(sm.iloc[-1]), 2),
                        dist_pct=round(float(d["close"].iloc[-1] / sm.iloc[-1] - 1) * 100, 2),
                        state="LONG" if last == 1 else "FLAT",
                        since=str(flip_dt.date()),
                        bars_in_state=int((st_.index >= flip_dt).sum())))
    cs = pd.DataFrame(cur)
    print(cs.to_string(index=False))

    # ------------------------------------------------------------------ output
    out = pd.DataFrame(ROWS)
    out.to_csv(os.path.join(HERE, "results.csv"), index=False)
    cs.to_csv(os.path.join(HERE, "current_state.csv"), index=False)
    if trk:
        pd.DataFrame(trk).to_csv(os.path.join(HERE, "tracking.csv"), index=False)
    print(f"\nwrote results.csv ({len(out)} rows), current_state.csv, tracking.csv")
    print("SOURCES: " + json.dumps(SRC))


if __name__ == "__main__":
    main()
