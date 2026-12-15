"""monthend-overlay-2026-09 — harness. Implements PREREG.md EXACTLY. Runs ONCE.

PREREG sha256 4bd9f9e932d1790e54948d77fe0a793114ad334dd22b6c62ac122eba02da226e

Question: is a MONTHLY decision cadence a genuine improvement to franchise #014
(SMA200 long/flat holding overlay, claim = DRAWDOWN REDUCTION) — fewer whipsaws while
keeping the DD claim — or is the E1VFVN30 post-hoc (Sharpe 0.898 vs daily 0.753) a
property of that one window?

Frozen conventions (PREREG §5):
  signal    raw_t = 1 if close_t > SMA200_t else 0 ; NaN while SMA not warm (EXCLUDED)
  cadence   sig_t = raw_t on decision days, else ffill from the last decision day
            D=every day | W=last session of ISO week | M=last session of month
            MB=M with +-2% band | Mk=k-th session of month (clipped) | P21_p=every
            21st session from warm0 with phase p
  BASE lag  decide close t -> fill close t+1 -> held during r(t+2)   == desired[f]=sig[f-1]
  window    every book on a series is simulated from warm0 (first warm bar), starts FLAT,
            and acts at its own first decision day; pnl measured over the COMMON window
            [warm0, last]. "flat_before_first_decision" is reported per cadence.
  T+2       VN spot only (E1VFVN30, VNINDEX-as-proxy): a sell fill is postponed to
            >= buy_fill_day + 2 sessions
  cost      per side on the fill day (PREREG §5.4); hold pays ONE buy-side cost
  funding   PERP book only (crypto): 0.128/365 per day on every long day, and on every
            day of the perp hold benchmark
  Sharpe    per-trading-day net series (flat days = 0.0) x sqrt(ANN), rf=0
            ANN = 252 VN/US equity, 365 crypto
  data      drop every volume == 0 bar first

Usage: PYTHONPATH=. .venv/bin/python research/monthend-overlay-2026-09/harness.py
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

pd.set_option("display.width", 240)
pd.set_option("display.max_columns", 80)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRATCH = os.path.join(HERE, "scratch", "daily")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "alpha-lab"))

# --------------------------------------------------------------- frozen tables
# series -> (buy cost, sell cost) as a fraction of notional, per side  (PREREG §5.4)
COST: dict[str, tuple[float, float]] = {
    "E1VFVN30": (0.0020, 0.0030),      # VN spot tier-A MEDIAN, sell pays 0.10% tax
    "VNINDEX":  (0.0020, 0.0030),      # untradeable proxy at the same VN spot cost
    "VN30":     (0.0020, 0.0030),
    "VN30F1M":  (0.0000277, 0.0000277),  # 2.77 bps
    "BTCUSDT":  (0.00065, 0.00065),    # 6.5 bps
    "ETHUSDT":  (0.00065, 0.00065),
    "SPY":      (0.0002, 0.0002),      # 2 bps
    "QQQ":      (0.0002, 0.0002),
    "GSPC":     (0.0002, 0.0002),
}
T2_SERIES = {"E1VFVN30", "VNINDEX"}                      # VN spot settlement
ANN_OF = {"BTCUSDT": 365.0, "ETHUSDT": 365.0}            # everything else 252
FUNDING_PERP = 0.128 / 365.0                             # HL long-leg, rule 7d
PRIMARY = ["E1VFVN30", "VNINDEX", "BTCUSDT", "ETHUSDT", "SPY"]
MARKET_ID = {"E1VFVN30": "M1", "VNINDEX": "M2", "BTCUSDT": "M3", "ETHUSDT": "M4",
             "SPY": "M5", "VN30": "A1", "VN30F1M": "A2", "QQQ": "A3", "GSPC": "A4"}
DISCOVERY = "E1VFVN30"
OFFSETS = [1, 5, 10, 15, 20]
ROWS: list[dict] = []
SRC: dict[str, str] = {}
BOOKNET: dict[tuple[str, str], pd.Series] = {}
BOOKPOS: dict[tuple[str, str], tuple] = {}


def ann_of(sym: str) -> float:
    return ANN_OF.get(sym, 252.0)


# ------------------------------------------------------------------ data layer
def _finish(d: pd.DataFrame, sym: str, price_col: str = "close") -> pd.DataFrame:
    d = d.drop_duplicates("dt").sort_values("dt").reset_index(drop=True)
    n0 = len(d)
    if "volume" in d.columns:
        d = d[d["volume"].fillna(0) > 0].reset_index(drop=True)
    dropped = n0 - len(d)
    d = d.set_index("dt")
    d["px"] = d[price_col].astype(float)
    d["r"] = d["px"] / d["px"].shift(1) - 1.0
    d.attrs["dropped_zero_vol"] = dropped
    return d[["px", "r"]].join(d[[c for c in ("close", "adjclose", "volume") if c in d]])


def load(sym: str) -> pd.DataFrame | None:
    """scratch (this campaign's own fetch) first, then the read-only data_store."""
    p = os.path.join(SCRATCH, f"{sym}.parquet")
    if os.path.exists(p):
        d = pd.read_parquet(p).copy()
        d["dt"] = pd.to_datetime(d["ts"], unit="ms")
        col = "adjclose" if "adjclose" in d.columns else "close"
        SRC[sym] = {"SPY": "scratch/stockanalysis-adjclose",
                    "QQQ": "scratch/stockanalysis-adjclose",
                    "GSPC": "scratch/yahoo-via-jina",
                    "BTCUSDT": "scratch/binance-spot",
                    "ETHUSDT": "scratch/binance-spot"}.get(sym, "scratch")
        return _finish(d, sym, col)
    for base in (os.path.join(ROOT, "data_store", "stock_vn"),
                 os.path.join(ROOT, "data_store", "vn_futures"),
                 os.path.join(ROOT, "data_store", "stock"),
                 os.path.join(ROOT, "data_store", "binance")):
        fs = sorted(glob.glob(os.path.join(base, sym, "1d", "*.parquet")))
        if fs:
            d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
            d = d.drop_duplicates("ts").copy()
            d["dt"] = pd.to_datetime(d["ts"], unit="ms")
            SRC[sym] = "data_store/" + os.path.basename(base) + " (read-only)"
            return _finish(d, sym, "close")
    return None


# ------------------------------------------------------------------ stat layer
def summarise(p: pd.Series, ann: float) -> dict:
    p = p.dropna()
    if len(p) < 30 or p.std() == 0:
        return dict(n=len(p), sharpe=np.nan, sharpe_raw=np.nan, ann=np.nan,
                    maxdd=np.nan, vol=np.nan)
    eq = (1.0 + p).cumprod()
    raw = float(p.mean() / p.std())
    return dict(n=int(len(p)), sharpe=raw * np.sqrt(ann), sharpe_raw=raw,
                ann=float(eq.iloc[-1] ** (ann / len(p)) - 1.0),
                maxdd=float((eq / eq.cummax() - 1.0).min()),
                vol=float(p.std() * np.sqrt(ann)))


def maxdd(p: pd.Series) -> float:
    p = p.dropna()
    if len(p) < 2:
        return np.nan
    eq = (1.0 + p).cumprod()
    return float((eq / eq.cummax() - 1.0).min())


def dd_episodes(p: pd.Series, thresh: float = 0.15) -> int:
    eq = (1.0 + p.dropna()).cumprod()
    if len(eq) < 2:
        return 0
    peak = trough = eq.iloc[0]
    n, live = 0, False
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


def per_year(p: pd.Series, ann: float) -> pd.DataFrame:
    g = p.groupby(p.index.year)
    return pd.DataFrame({
        "n": g.size(),
        "ret_pct": g.apply(lambda s: ((1 + s).prod() - 1) * 100),
        "sharpe": g.apply(lambda s: s.mean() / s.std() * np.sqrt(ann) if s.std() > 0 else np.nan),
        "maxdd_pct": g.apply(lambda s: maxdd(s) * 100),
    }).round(2)


def stints(pos: pd.Series, gross: pd.Series) -> dict:
    """LONG-stint structure of a book (PREREG §8-B7, descriptive, no verdict role)."""
    p = np.nan_to_num(pos.values)
    g = np.nan_to_num(gross.values)
    lens, rets, i, n = [], [], 0, len(p)
    while i < n:
        if p[i] == 1.0:
            j = i
            while j < n and p[j] == 1.0:
                j += 1
            lens.append(j - i)
            rets.append(float(np.prod(1.0 + g[i:j]) - 1.0))
            i = j
        else:
            i += 1
    if not lens:
        return dict(n_stints=0, median_bars=np.nan, mean_bars=np.nan, max_bars=0,
                    share_le5_pct=np.nan, share_profitable_pct=np.nan, median_ret_pct=np.nan)
    a, r = np.array(lens), np.array(rets)
    return dict(n_stints=len(a), median_bars=float(np.median(a)), mean_bars=float(a.mean()),
                max_bars=int(a.max()), share_le5_pct=float((a <= 5).mean() * 100),
                share_profitable_pct=float((r > 0).mean() * 100),
                median_ret_pct=float(np.median(r) * 100))


def strip_top(p: pd.Series, k: int = 20) -> pd.Series:
    """Drop the k largest pnl days (checklist 7g: read against a stripped control)."""
    p = p.dropna()
    return p.drop(p.nlargest(k).index)


# ---------------------------------------------------------------- signal layer
def sma_raw(close: pd.Series, n: int = 200, band: float = 0.0) -> pd.Series:
    """1 long / 0 flat, NaN while the SMA is not warm. band>0 = two-sided hysteresis."""
    sma = close.rolling(n, min_periods=n).mean()
    if band == 0.0:
        return (close > sma).astype(float).where(sma.notna())
    out = np.full(len(close), np.nan)
    state = np.nan
    c, s = close.values, sma.values
    up, dn = s * (1.0 + band), s * (1.0 - band)
    for i in range(len(close)):
        if not np.isfinite(s[i]):
            continue
        if not np.isfinite(state):
            state = 1.0 if c[i] > s[i] else 0.0
        elif state == 0.0 and c[i] > up[i]:
            state = 1.0
        elif state == 1.0 and c[i] < dn[i]:
            state = 0.0
        out[i] = state
    return pd.Series(out, index=close.index)


# --------------------------------------------------------------- cadence layer
def decision_mask(idx: pd.DatetimeIndex, kind: str, warm0: int,
                  k: int | None = None, phase: int | None = None) -> tuple[np.ndarray, int]:
    """Boolean mask of decision days + the number of Mk months that had to be clipped."""
    n = len(idx)
    m = np.zeros(n, dtype=bool)
    clipped = 0
    if kind == "D":
        m[:] = True
    elif kind == "W":
        wk = pd.Series(idx.isocalendar().year.values * 100 + idx.isocalendar().week.values)
        m[wk.groupby(wk).apply(lambda s: s.index[-1]).values] = True
    elif kind == "M":
        mo = pd.Series(idx.year * 100 + idx.month)
        m[mo.groupby(mo).apply(lambda s: s.index[-1]).values] = True
    elif kind == "Mk":
        mo = pd.Series(idx.year * 100 + idx.month)
        for _, pos in mo.groupby(mo).groups.items():
            arr = np.asarray(pos)
            if len(arr) >= k:
                m[arr[k - 1]] = True
            else:
                m[arr[-1]] = True
                clipped += 1
    elif kind == "P21":
        j = warm0 + phase
        while j < n:
            m[j] = True
            j += 21
    else:
        raise ValueError(kind)
    return m, clipped


def apply_cadence(raw: pd.Series, mask: np.ndarray) -> pd.Series:
    """sig_t = raw_t on decision days, else ffill. NaN before the first warm decision."""
    s = raw.where(pd.Series(mask, index=raw.index) & raw.notna())
    return s.ffill()


# ------------------------------------------------------------------ book layer
def run_book(px: pd.DataFrame, sig: pd.Series, sym: str, lag: int = 2,
             cost_mult: float = 1.0, zero_cost: bool = False, t2: bool | None = None,
             funding: float = 0.0, start: int | None = None) -> dict:
    c_buy, c_sell = COST[sym]
    if zero_cost:
        c_buy = c_sell = 0.0
    else:
        c_buy, c_sell = c_buy * cost_mult, c_sell * cost_mult
    t2 = (sym in T2_SERIES) if t2 is None else t2

    idx = px.index
    n = len(idx)
    desired = sig.shift(lag - 1).values if lag > 1 else sig.values
    r = px["r"].values

    pos_after = np.zeros(n)
    cost = np.zeros(n)
    cur, last_buy, n_buy, n_sell, n_blocked = 0.0, -10 ** 9, 0, 0, 0
    first_act = None
    for f in range(n):
        d = desired[f]
        if np.isfinite(d):
            if d == 1.0 and cur == 0.0:
                cur, last_buy = 1.0, f
                cost[f] += c_buy
                n_buy += 1
                first_act = f if first_act is None else first_act
            elif d == 0.0 and cur == 1.0:
                if (not t2) or f >= last_buy + 2:
                    cur = 0.0
                    cost[f] += c_sell
                    n_sell += 1
                    first_act = f if first_act is None else first_act
                else:
                    n_blocked += 1
        pos_after[f] = cur

    held = np.concatenate([[np.nan], pos_after[:-1]])
    if start is None:
        w = np.where(np.isfinite(desired))[0]
        start = int(w[0]) if len(w) else 0
    ev = idx[start:]
    h = held[start:]
    gross = pd.Series(h * np.nan_to_num(r[start:]), index=ev)
    net = gross - pd.Series(cost[start:], index=ev)
    if funding:
        net = net - pd.Series(np.nan_to_num(h) * funding, index=ev)
    return dict(net=net, gross=gross, pos=pd.Series(h, index=ev), ev=ev,
                n_buy=n_buy, n_sell=n_sell, n_blocked=n_blocked,
                switches=n_buy + n_sell, cost_total=float(cost[start:].sum()),
                first_act=first_act, c_buy=c_buy, c_sell=c_sell)


def hold_book(px: pd.DataFrame, ev: pd.DatetimeIndex, sym: str, cost_mult: float = 1.0,
              zero_cost: bool = False, funding: float = 0.0) -> pd.Series:
    c_buy = 0.0 if zero_cost else COST[sym][0] * cost_mult
    s = px["r"].reindex(ev).fillna(0.0).copy()
    s.iloc[0] = -c_buy
    if funding:
        s = s - funding
    return s


# --------------------------------------------------------------- registration
def register(tag: str, sym: str, cad: str, bk: dict, hold: pd.Series, ann: float,
             extra: dict | None = None) -> dict:
    st = summarise(bk["net"], ann)
    hs = summarise(hold, ann)
    h1, h2 = halves(bk["ev"])
    a, b = summarise(bk["net"].loc[h1], ann), summarise(bk["net"].loc[h2], ann)
    yrs = len(bk["ev"]) / ann
    t1 = bool(maxdd(bk["net"].loc[h1]) > maxdd(hold.loc[h1])
              and maxdd(bk["net"].loc[h2]) > maxdd(hold.loc[h2]))
    row = dict(tag=tag, market=MARKET_ID.get(sym, "-"), symbol=sym, cadence=cad,
               n_days=st["n"], years=round(yrs, 2),
               sharpe=round(st["sharpe"], 3), sharpe_raw=st["sharpe_raw"],
               ann_pct=round(st["ann"] * 100, 2), maxdd_pct=round(st["maxdd"] * 100, 2),
               vol_pct=round(st["vol"] * 100, 2),
               sharpe_h1=round(a["sharpe"], 3), sharpe_h2=round(b["sharpe"], 3),
               maxdd_h1_pct=round(a["maxdd"] * 100, 2), maxdd_h2_pct=round(b["maxdd"] * 100, 2),
               switches=bk["switches"], sw_per_yr=round(bk["switches"] / yrs, 2),
               time_in_mkt_pct=round(float(np.nanmean(bk["pos"]) * 100), 1),
               cost_pct_yr=round(bk["cost_total"] / yrs * 100, 3),
               t2_blocked=bk["n_blocked"], T1=t1,
               hold_sharpe=round(hs["sharpe"], 3), hold_ann_pct=round(hs["ann"] * 100, 2),
               hold_maxdd_pct=round(hs["maxdd"] * 100, 2))
    if extra:
        row.update(extra)
    ROWS.append(row)
    return row


def fmt(r: dict) -> str:
    return (f"S={r['sharpe']:6.3f} ann={r['ann_pct']:7.2f}% DD={r['maxdd_pct']:7.2f}% "
            f"sw={r['switches']:4d} ({r['sw_per_yr']:5.2f}/yr) inMkt={r['time_in_mkt_pct']:5.1f}% "
            f"cost={r['cost_pct_yr']:5.2f}%/yr T1={str(r['T1']):5s}")


# =============================================================================
def main() -> None:
    print("=" * 118)
    print("CAMPAIGN monthend-overlay-2026-09 — TEST RUN (single execution)")
    print("PREREG sha256 4bd9f9e932d1790e54948d77fe0a793114ad334dd22b6c62ac122eba02da226e")
    print("=" * 118)

    series = ["E1VFVN30", "VNINDEX", "BTCUSDT", "ETHUSDT", "SPY", "VN30", "VN30F1M",
              "QQQ", "GSPC"]
    px, raw, warm = {}, {}, {}
    print("\n### A. DATA COVERAGE (post zero-volume filter) ###")
    for s in series:
        d = load(s)
        if d is None or len(d) < 260:
            print(f"  {s:10s} ABSENT / too short  -> BLOCKED-DATA")
            continue
        px[s] = d
        raw[s] = sma_raw(d["px"], 200)
        warm[s] = int(np.where(raw[s].notna().values)[0][0])
        print(f"  {s:10s} [{MARKET_ID.get(s,'-'):2s}] src={SRC[s]:34s} n={len(d):6d} "
              f"{d.index.min().date()} -> {d.index.max().date()}  "
              f"dropped_zero_vol={d.attrs.get('dropped_zero_vol', 0):4d}  "
              f"warm0={d.index[warm[s]].date()}  ANN={ann_of(s):.0f}  "
              f"cost/side buy {COST[s][0]*1e4:.2f}bps sell {COST[s][1]*1e4:.2f}bps  "
              f"T+2={s in T2_SERIES}")

    # cross-check the fetched crypto against the read-only store (PREREG §4)
    for s, store in (("BTCUSDT", "BTC"), ("ETHUSDT", "ETH")):
        fs = sorted(glob.glob(os.path.join(ROOT, "data_store", "binance", store, "1d", "*.parquet")))
        if fs and s in px:
            ds = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("ts")
            ds["dt"] = pd.to_datetime(ds["ts"], unit="ms")
            ds = ds.set_index("dt").sort_index()
            j = px[s][["px"]].join(ds[["close"]], how="inner")
            rel = (j["px"] / j["close"] - 1).abs()
            print(f"  CROSS-CHECK {s} scratch vs data_store/binance/{store}: n_common={len(j)} "
                  f"max|rel diff|={rel.max():.3e}  (0 = identical series)")

    for s, sub in (("SPY", "SPY"), ("QQQ", "QQQ")):
        fs = sorted(glob.glob(os.path.join(ROOT, "data_store", "stock", sub, "1d", "*.parquet")))
        if fs and s in px:
            ds = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("ts")
            ds["dt"] = pd.to_datetime(ds["ts"], unit="ms")
            ds = ds.set_index("dt").sort_index()
            j = px[s][["px"]].join(ds[["close"]], how="inner")
            a, b = j["px"].pct_change().dropna(), j["close"].pct_change().dropna()
            k = a.index.intersection(b.index)
            print(f"  CROSS-CHECK {s} stockanalysis-adjclose vs data_store/stock/{sub} (stooq): "
                  f"n_common={len(k)} daily-return corr={np.corrcoef(a[k], b[k])[0, 1]:.6f} "
                  f"max|diff|={(a[k] - b[k]).abs().max():.2e}")

    prim = [s for s in PRIMARY if s in px]
    alts = [s for s in series if s in px and s not in PRIMARY]

    # ------------------------------------------------- §1 MAIN GRID D / W / M / MB
    print("\n" + "=" * 118)
    print("### 1. MAIN GRID — cadences D (control = #014) / W / M (under test) / MB (M + 2% band) ###")
    print("=" * 118)
    G: dict[str, dict[str, dict]] = {}
    HOLD: dict[str, pd.Series] = {}
    for s in prim + alts:
        d, w0, ann = px[s], warm[s], ann_of(s)
        ev0 = d.index[w0:]
        hold = hold_book(d, ev0, s)
        HOLD[s] = hold
        hs = summarise(hold, ann)
        G[s] = {}
        print(f"\n  --- {MARKET_ID.get(s,'-')} {s}  ({d.index[w0].date()} -> {d.index[-1].date()}, "
              f"{len(ev0)/ann:.2f} yr, hold S={hs['sharpe']:.3f} ann={hs['ann']*100:.2f}% "
              f"DD={hs['maxdd']*100:.2f}%, hold DD>=15% episodes={dd_episodes(hold)}) ---")
        for cad in ("D", "W", "M", "MB"):
            band = 0.02 if cad == "MB" else 0.0
            rr = sma_raw(d["px"], 200, band)
            m, _ = decision_mask(d.index, "D" if cad == "D" else ("W" if cad == "W" else "M"), w0)
            sig = apply_cadence(rr, m)
            bk = run_book(d, sig, s, lag=2, start=w0)
            dec = np.where(m & rr.notna().values)[0]
            dec = dec[dec >= w0]
            row = register("MAIN", s, cad, bk, hold, ann,
                           dict(lag="BASE", cost_mult=1.0, book="spot",
                                bars_to_first_decision=int(dec[0] - w0) if len(dec) else -1,
                                bars_to_first_buy=int(bk["first_act"] - w0)
                                if bk["first_act"] is not None else -1))
            G[s][cad] = row
            BOOKNET[(s, cad)] = bk["net"]
            BOOKPOS[(s, cad)] = (bk["pos"], bk["gross"])
            print(f"      {cad:3s} {fmt(row)}")

    # ------------------------------------------------- §2 FROZEN PASS RULE
    print("\n" + "=" * 118)
    print("### 2. FROZEN PASS RULE (PREREG §6) — M vs D on the 5-market primary panel ###")
    print("=" * 118)
    print(f"\n{'mkt':4s} {'series':10s} {'S(D)':>7s} {'S(M)':>7s} {'dS':>7s} {'ann D':>8s} "
          f"{'ann M':>8s} {'ann hold':>9s} {'DD D':>8s} {'DD M':>8s} {'DD hold':>8s} "
          f"{'sw D':>5s} {'sw M':>5s} {'T1 D':>5s} {'T1 M':>5s}")
    gate = {}
    for s in prim:
        D, M = G[s]["D"], G[s]["M"]
        print(f"{MARKET_ID[s]:4s} {s:10s} {D['sharpe']:7.3f} {M['sharpe']:7.3f} "
              f"{M['sharpe']-D['sharpe']:+7.3f} {D['ann_pct']:8.2f} {M['ann_pct']:8.2f} "
              f"{D['hold_ann_pct']:9.2f} {D['maxdd_pct']:8.2f} {M['maxdd_pct']:8.2f} "
              f"{D['hold_maxdd_pct']:8.2f} {D['switches']:5d} {M['switches']:5d} "
              f"{str(D['T1']):>5s} {str(M['T1']):>5s}")
        gate[s] = dict(years=D["years"], sw_D=D["switches"],
                       episodes=dd_episodes(HOLD[s]),
                       inconclusive=bool(D["years"] < 6 or D["switches"] < 15
                                         or dd_episodes(HOLD[s]) < 2))
    print("\n  sample gate (per market):")
    for s in prim:
        g = gate[s]
        print(f"    {MARKET_ID[s]} {s:10s} years={g['years']:6.2f}(>=6) sw_D={g['sw_D']:3d}(>=15) "
              f"hold DD>=15% episodes={g['episodes']}(>=2) -> INCONCLUSIVE-BY-SAMPLE={g['inconclusive']}")

    def cb(cad: str, markets: list[str]) -> tuple[int, bool, list[str]]:
        """C-b on a cadence: (#markets with S>=S(D)-0.05, all >= S(D)-0.15, detail)."""
        ok, hard, det = 0, True, []
        for s in markets:
            if cad not in G[s]:
                continue
            ds = G[s]["D"]["sharpe"]
            ms = G[s][cad]["sharpe"]
            soft = ms >= ds - 0.05
            ok += int(soft)
            hard &= bool(ms >= ds - 0.15)
            det.append(f"{MARKET_ID[s]}:{ms - ds:+.3f}{'ok' if soft else 'NO'}")
        return ok, hard, det

    n_prim = len(prim)
    ca_ok = sum(int(G[s]["M"]["T1"]) for s in prim)
    C_a = ca_ok >= 4
    cb_ok, cb_hard, cb_det = cb("M", prim)
    C_b = (cb_ok >= 4) and cb_hard
    cc_ok = sum(int(G[s]["M"]["switches"] <= 0.5 * G[s]["D"]["switches"]) for s in prim)
    med_ratio = float(np.median([G[s]["M"]["switches"] / max(G[s]["D"]["switches"], 1) for s in prim]))
    C_c = (cc_ok >= 4) and (med_ratio <= 0.5)
    cd_ok = sum(int(G[s]["M"]["ann_pct"] >= G[s]["D"]["ann_pct"]) for s in prim)
    C_d = cd_ok >= 4
    nond = [s for s in prim if s != DISCOVERY]
    cf_ok, cf_hard, cf_det = cb("M", nond)
    C_f = (cf_ok >= 3) and cf_hard
    print(f"\n  C-a  T1 (DD < hold in BOTH halves) for M: {ca_ok}/{n_prim} (need >=4) -> {C_a}")
    print(f"  C-b  Sharpe(M) >= Sharpe(D)-0.05: {cb_ok}/{n_prim} (need >=4); "
          f"all >= D-0.15: {cb_hard} -> {C_b}   [{'  '.join(cb_det)}]")
    print(f"  C-c  switches(M) <= 0.5*switches(D): {cc_ok}/{n_prim} (need >=4); "
          f"median ratio={med_ratio:.3f} (need <=0.50) -> {C_c}")
    print(f"  C-d  ann(M) >= ann(D): {cd_ok}/{n_prim} (need >=4) -> {C_d}")
    print(f"  C-f  NON-CIRCULARITY, discovery {DISCOVERY} excluded: {cf_ok}/{len(nond)} "
          f"(need >=3), all >= D-0.15: {cf_hard} -> {C_f}   [{'  '.join(cf_det)}]")

    # ------------------------------------------------- §3 OFFSET TEST (C-e)
    print("\n" + "=" * 118)
    print("### 3. C-e OFFSET / CALENDAR-LUCK TEST — Mk = k-th session of the month ###")
    print("=" * 118)
    for s in prim + alts:
        d, w0, ann = px[s], warm[s], ann_of(s)
        rr = raw[s]
        for k in OFFSETS:
            m, clip = decision_mask(d.index, "Mk", w0, k=k)
            bk = run_book(d, apply_cadence(rr, m), s, lag=2, start=w0)
            G[s][f"Mk{k:02d}"] = register("OFFSET", s, f"Mk{k:02d}", bk, HOLD[s], ann,
                                     dict(lag="BASE", cost_mult=1.0, book="spot",
                                          months_clipped=clip))
    hdr = "  ".join(f"{'Mk'+format(k,'02d'):>16s}" for k in OFFSETS)
    print(f"\n{'mkt':4s} {'series':10s} {'S(D)':>7s} {'S(Mend)':>8s}   {hdr}")
    for s in prim:
        cells = "  ".join(
            f"{G[s][f'Mk{k:02d}']['sharpe']:8.3f}({G[s][f'Mk{k:02d}']['sharpe'] - G[s]['D']['sharpe']:+.3f})"
            for k in OFFSETS)
        print(f"{MARKET_ID[s]:4s} {s:10s} {G[s]['D']['sharpe']:7.3f} {G[s]['M']['sharpe']:8.3f}   {cells}")
    q, qdet = 0, []
    for k in OFFSETS:
        o, h, _ = cb(f"Mk{k:02d}", prim)
        passed = (o >= 4) and h
        q += int(passed)
        qdet.append(f"Mk{k:02d}:{o}/{n_prim}{'+hard' if h else '-hard'}={'PASS' if passed else 'fail'}")
    C_e = "PASS" if q >= 3 else ("INCONCLUSIVE" if q == 2 else "KILL")
    print(f"\n  offsets satisfying C-b: q={q}/5  [{'  '.join(qdet)}]  -> C-e = {C_e}")

    # ------------------------------------------------- §4 P21 PHASE CONTROL (C-g)
    print("\n" + "=" * 118)
    print("### 4. C-g PHASE-DISTRIBUTION CONTROL — P21_p = every 21st session, phase p (no calendar) ###")
    print("=" * 118)
    cg_flag_n = 0
    print(f"\n{'mkt':4s} {'series':10s} {'S(D)':>7s} {'S(M)':>7s} | {'P21 min':>8s} {'p25':>7s} "
          f"{'median':>7s} {'p75':>7s} {'p90':>7s} {'max':>7s} | {'M pctile':>9s} {'>p90?':>6s}")
    for s in prim + alts:
        d, w0, ann = px[s], warm[s], ann_of(s)
        sh = []
        for p in range(21):
            m, _ = decision_mask(d.index, "P21", w0, phase=p)
            bk = run_book(d, apply_cadence(raw[s], m), s, lag=2, start=w0)
            r_ = register("P21", s, f"P21_{p}", bk, HOLD[s], ann,
                          dict(lag="BASE", cost_mult=1.0, book="spot"))
            sh.append(r_["sharpe"])
        sh = np.array(sh, dtype=float)
        ms = G[s]["M"]["sharpe"]
        pct = float((sh < ms).mean() * 100)
        flag = bool(ms > np.percentile(sh, 90))
        if s in prim:
            cg_flag_n += int(flag)
        print(f"{MARKET_ID.get(s,'-'):4s} {s:10s} {G[s]['D']['sharpe']:7.3f} {ms:7.3f} | "
              f"{sh.min():8.3f} {np.percentile(sh,25):7.3f} {np.median(sh):7.3f} "
              f"{np.percentile(sh,75):7.3f} {np.percentile(sh,90):7.3f} {sh.max():7.3f} | "
              f"{pct:8.1f}% {str(flag):>6s}")
    C_g = cg_flag_n >= 3
    print(f"\n  markets where M exceeds its own P21 90th percentile: {cg_flag_n}/{n_prim} "
          f"(>=3 fires the CALENDAR-SPECIFIC flag) -> C-g flag = {C_g}")

    # ------------------------------------------------- §5 BATTERY (downgrade-only)
    print("\n" + "=" * 118)
    print("### 5. MANDATORY BATTERY (PREREG §8) — downgrade only ###")
    print("=" * 118)

    print("\n-- B1 halves (Sharpe / maxDD per half, D vs M vs hold) --")
    print(f"{'mkt':4s} {'series':10s} {'S D h1/h2':>16s} {'S M h1/h2':>16s} "
          f"{'DD D h1/h2':>18s} {'DD M h1/h2':>18s} {'DD hold h1/h2':>18s}")
    for s in prim:
        D, M = G[s]["D"], G[s]["M"]
        h1, h2 = halves(px[s].index[warm[s]:])
        hd = HOLD[s]
        print(f"{MARKET_ID[s]:4s} {s:10s} {D['sharpe_h1']:7.3f}/{D['sharpe_h2']:7.3f} "
              f"{M['sharpe_h1']:7.3f}/{M['sharpe_h2']:7.3f} "
              f"{D['maxdd_h1_pct']:8.2f}/{D['maxdd_h2_pct']:8.2f} "
              f"{M['maxdd_h1_pct']:8.2f}/{M['maxdd_h2_pct']:8.2f} "
              f"{maxdd(hd.loc[h1])*100:8.2f}/{maxdd(hd.loc[h2])*100:8.2f}")

    print("\n-- B2 crash-strip, top-20 pnl days removed from EACH book (checklist 7g: "
          "read M vs the STRIPPED hold, never vs zero) --")
    print(f"{'mkt':4s} {'series':10s} {'D full':>8s} {'D strip':>8s} {'M full':>8s} {'M strip':>8s} "
          f"{'hold full':>9s} {'hold strip':>10s} | {'top20 share D':>13s} {'M':>8s} {'hold':>8s}")
    for s in prim:
        ann = ann_of(s)
        hn = HOLD[s]
        books = {"D": BOOKNET[(s, "D")], "M": BOOKNET[(s, "M")], "hold": hn}
        out = {}
        for k, v in books.items():
            out[k] = (summarise(v, ann)["sharpe"], summarise(strip_top(v), ann)["sharpe"],
                      float(v.nlargest(20).sum() / v.sum()) if v.sum() != 0 else np.nan)
        print(f"{MARKET_ID[s]:4s} {s:10s} {out['D'][0]:8.3f} {out['D'][1]:8.3f} "
              f"{out['M'][0]:8.3f} {out['M'][1]:8.3f} {out['hold'][0]:9.3f} {out['hold'][1]:10.3f} | "
              f"{out['D'][2]*100:12.1f}% {out['M'][2]*100:7.1f}% {out['hold'][2]*100:7.1f}%")

    def arm(s: str, cad: str, **kw) -> dict:
        d, w0, ann = px[s], warm[s], ann_of(s)
        band = 0.02 if cad == "MB" else 0.0
        n_sma = kw.pop("sma", 200)
        rr = sma_raw(d["px"], n_sma, band)
        w = int(np.where(rr.notna().values)[0][0])
        kind = "D" if cad == "D" else ("W" if cad == "W" else "M")
        m, _ = decision_mask(d.index, kind, w)
        bk = run_book(d, apply_cadence(rr, m), s, start=w, **kw)
        hd = hold_book(d, bk["ev"], s, cost_mult=kw.get("cost_mult", 1.0),
                       zero_cost=kw.get("zero_cost", False), funding=kw.get("funding", 0.0))
        return bk, hd, ann

    for label, kw, tg in (("B3 cost x2", dict(cost_mult=2.0), "B3"),
                          ("B8 GROSS (zero cost)", dict(zero_cost=True), "B8"),
                          ("FAST lag (fill at the decision close, #014 convention)",
                           dict(lag=1), "FAST")):
        print(f"\n-- {label} --")
        print(f"{'mkt':4s} {'series':10s} {'S D':>8s} {'S M':>8s} {'dS':>8s} {'DD D':>8s} "
              f"{'DD M':>8s} {'S hold':>8s} {'T1 D':>5s} {'T1 M':>5s}")
        for s in prim:
            out = {}
            for cad in ("D", "M"):
                bk, hd, ann = arm(s, cad, **kw)
                out[cad] = register(tg, s, cad, bk, hd, ann,
                                    dict(lag=kw.get("lag", 2), cost_mult=kw.get("cost_mult", 1.0),
                                         book="spot", variant=label))
            print(f"{MARKET_ID[s]:4s} {s:10s} {out['D']['sharpe']:8.3f} {out['M']['sharpe']:8.3f} "
                  f"{out['M']['sharpe']-out['D']['sharpe']:+8.3f} {out['D']['maxdd_pct']:8.2f} "
                  f"{out['M']['maxdd_pct']:8.2f} {out['D']['hold_sharpe']:8.3f} "
                  f"{str(out['D']['T1']):>5s} {str(out['M']['T1']):>5s}")

    print("\n-- B4 delay +1..+5 sessions (BASE=lag2). The M-D difference must be read "
          "against THIS band, not against zero --")
    print(f"{'mkt':4s} {'series':10s} " + " ".join(f"{'lag'+str(l):>16s}" for l in range(2, 8)))
    for s in prim:
        cells = []
        for lg in range(2, 8):
            o = {}
            for cad in ("D", "M"):
                bk, hd, ann = arm(s, cad, lag=lg)
                o[cad] = register("B4", s, cad, bk, hd, ann,
                                  dict(lag=lg, cost_mult=1.0, book="spot"))
            cells.append(f"{o['D']['sharpe']:7.3f}/{o['M']['sharpe']:7.3f}")
        print(f"{MARKET_ID[s]:4s} {s:10s} " + " ".join(f"{c:>16s}" for c in cells))

    print("\n-- B5 SMA sensitivity (150 / 200 / 250), D vs M --")
    print(f"{'mkt':4s} {'series':10s} " + " ".join(f"{'SMA'+str(n):>18s}" for n in (150, 200, 250)))
    for s in prim:
        cells = []
        for n_ in (150, 200, 250):
            o = {}
            for cad in ("D", "M"):
                bk, hd, ann = arm(s, cad, sma=n_)
                o[cad] = register("B5", s, cad, bk, hd, ann,
                                  dict(lag=2, cost_mult=1.0, book="spot", sma=n_))
            cells.append(f"{o['D']['sharpe']:7.3f}/{o['M']['sharpe']:7.3f}")
        print(f"{MARKET_ID[s]:4s} {s:10s} " + " ".join(f"{c:>18s}" for c in cells))

    print("\n-- B7 turnover / cost / time-in-market (from the MAIN grid) --")
    print(f"{'mkt':4s} {'series':10s} {'cad':4s} {'switches':>9s} {'sw/yr':>7s} {'inMkt%':>7s} "
          f"{'cost%/yr':>9s} {'T+2 blocked':>12s} {'flat before 1st':>16s}")
    for s in prim + alts:
        for cad in ("D", "W", "M", "MB"):
            r_ = G[s][cad]
            print(f"{MARKET_ID.get(s,'-'):4s} {s:10s} {cad:4s} {r_['switches']:9d} "
                  f"{r_['sw_per_yr']:7.2f} {r_['time_in_mkt_pct']:7.1f} {r_['cost_pct_yr']:9.3f} "
                  f"{r_['t2_blocked']:12d} {r_.get('flat_before_first_decision',0):16d}")

    print("\n-- B7b LONG-stint structure (descriptive; the direct measurement of the "
          "whipsaw mechanism) --")
    print(f"{'mkt':4s} {'series':10s} {'cad':4s} {'stints':>7s} {'median bars':>12s} "
          f"{'mean':>7s} {'max':>6s} {'<=5 bars':>9s} {'profitable':>11s} {'median stint ret':>17s}")
    for s_ in prim + alts:
        for cad in ("D", "W", "M", "MB"):
            pos_, gr_ = BOOKPOS[(s_, cad)]
            q_ = stints(pos_, gr_)
            print(f"{MARKET_ID.get(s_,'-'):4s} {s_:10s} {cad:4s} {q_['n_stints']:7d} "
                  f"{q_['median_bars']:12.1f} {q_['mean_bars']:7.1f} {q_['max_bars']:6d} "
                  f"{q_['share_le5_pct']:8.1f}% {q_['share_profitable_pct']:10.1f}% "
                  f"{q_['median_ret_pct']:16.2f}%")

    print("\n-- B10 PERP book (checklist 7d): every long day pays HL funding 12.8%/yr; "
          "the perp HOLD benchmark pays it every day --")
    perp_ok = True
    print(f"{'mkt':4s} {'series':10s} {'S D spot':>9s} {'S M spot':>9s} {'dS spot':>8s} | "
          f"{'S D perp':>9s} {'S M perp':>9s} {'dS perp':>8s} {'S hold perp':>11s} {'sign kept':>10s}")
    for s in ("BTCUSDT", "ETHUSDT"):
        if s not in px:
            continue
        o = {}
        for cad in ("D", "M"):
            bk, hd, ann = arm(s, cad, funding=FUNDING_PERP)
            o[cad] = register("B10", s, cad, bk, hd, ann,
                              dict(lag=2, cost_mult=1.0, book="perp"))
        d_spot = G[s]["M"]["sharpe"] - G[s]["D"]["sharpe"]
        d_perp = o["M"]["sharpe"] - o["D"]["sharpe"]
        keep = bool(np.sign(d_spot) == np.sign(d_perp))
        perp_ok &= keep
        print(f"{MARKET_ID[s]:4s} {s:10s} {G[s]['D']['sharpe']:9.3f} {G[s]['M']['sharpe']:9.3f} "
              f"{d_spot:+8.3f} | {o['D']['sharpe']:9.3f} {o['M']['sharpe']:9.3f} {d_perp:+8.3f} "
              f"{o['D']['hold_sharpe']:11.3f} {str(keep):>10s}")

    print("\n-- B9 phase-conditioning, crypto (alpha_lib halving_band x btc_state, shift-1) --")
    try:
        from alpha_lib import btc_state, halving_band, phase_stats
        bs = btc_state(px["BTCUSDT"]["px"]) if "BTCUSDT" in px else None
        for s in ("BTCUSDT", "ETHUSDT"):
            if s not in px:
                continue
            for cad in ("D", "M"):
                net = BOOKNET[(s, cad)]
                print(f"    {s} {cad} — halving band:")
                print("      " + phase_stats(net, halving_band(net.index)).to_string(index=False).replace("\n", "\n      "))
                print(f"    {s} {cad} — btc_state (shift-1):")
                print("      " + phase_stats(net, bs.reindex(net.index)).to_string(index=False).replace("\n", "\n      "))
    except Exception as e:                                   # noqa: BLE001
        print(f"    phase lens unavailable: {type(e).__name__}: {e}")

    print("\n-- B-ERA: independent US era (^GSPC 1970-01-02..1993-01-28; declared fallback "
          "SPY 1993-02-01..2009-12-31) — overlaps NO VN/crypto evidence --")
    era, era_name = None, ""
    if "GSPC" in px and len(px["GSPC"].loc[:"1993-01-28"]) > 260:
        era, era_name = px["GSPC"].loc[:"1993-01-28"], "GSPC_1970_1993"
        era_cost = "GSPC"
    elif "SPY" in px:                       # PREREG §8 declared fallback
        era, era_name = px["SPY"].loc[:"2009-12-31"], "SPY_1993_2009"
        era_cost = "SPY"
        print("      ^GSPC BLOCKED-DATA -> declared fallback: SPY 1993-02-01 .. 2009-12-31 "
              "(16.9 yr, overlaps no VN/crypto evidence, two >45% bears)")
    if era is not None and len(era) > 260:
        d = era
        rr = sma_raw(d["px"], 200)
        w = int(np.where(rr.notna().values)[0][0])
        hd = hold_book(d, d.index[w:], era_cost)
        for cad in ("D", "W", "M", "MB"):
            band = 0.02 if cad == "MB" else 0.0
            r2 = sma_raw(d["px"], 200, band)
            m, _ = decision_mask(d.index, "D" if cad == "D" else ("W" if cad == "W" else "M"), w)
            bk = run_book(d, apply_cadence(r2, m), era_cost, lag=2, start=w)
            r_ = register("B-ERA", era_name, cad, bk, hd, 252.0,
                          dict(lag=2, cost_mult=1.0, book="spot"))
            print(f"      {cad:3s} {fmt(r_)}  hold S={r_['hold_sharpe']:.3f} "
                  f"ann={r_['hold_ann_pct']:.2f}% DD={r_['hold_maxdd_pct']:.2f}%")
        for k in OFFSETS:
            m, clip = decision_mask(d.index, "Mk", w, k=k)
            bk = run_book(d, apply_cadence(rr, m), era_cost, lag=2, start=w)
            r_ = register("B-ERA", era_name, f"Mk{k:02d}", bk, hd, 252.0,
                          dict(lag=2, cost_mult=1.0, book="spot", months_clipped=clip))
            print(f"      Mk{k:02d} {fmt(r_)}")
    else:
        print("      BLOCKED-DATA (no usable independent-era window)")

    print("\n-- B6 per-year, PRIMARY markets (D / M / hold annual return %) --")
    for s in prim:
        ann = ann_of(s)
        yD = per_year(BOOKNET[(s, "D")], ann)["ret_pct"]
        yM = per_year(BOOKNET[(s, "M")], ann)["ret_pct"]
        yH = per_year(HOLD[s], ann)["ret_pct"]
        t = pd.DataFrame({"D": yD, "M": yM, "hold": yH}).round(1)
        print(f"    {MARKET_ID[s]} {s}:")
        print("      " + t.T.to_string().replace("\n", "\n      "))
        print(f"      wins vs hold — D {int((yD > yH).sum())}/{len(yH)}, M {int((yM > yH).sum())}/{len(yH)}"
              f"; M beats D {int((yM > yD).sum())}/{len(yH)} years")

    print("\n-- B11 DSR (Lopez de Prado), n_trials = the number of cadence x series cells run --")
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    cells = [r for r in ROWS if r["tag"] in ("MAIN", "OFFSET", "P21")]
    trials = [float(r["sharpe_raw"]) for r in cells if np.isfinite(r["sharpe_raw"])]
    print(f"    cells counted = {len(cells)}  (declared budget 9 series x 30 cadences = 270)")
    for s in prim:
        ds = deflated_sharpe_ratio(list(BOOKNET[(s, "M")].dropna()), trials, n_trials=len(trials))
        print(f"    {MARKET_ID[s]} {s:10s} M book: SR_raw={ds.sr_hat:.4f} n={ds.n} "
              f"skew={ds.skew:.2f} kurt={ds.kurt:.1f} SR0={ds.sr0:.4f} "
              f"PSR_vs_0={ds.psr_vs_zero:.4f} DSR={ds.dsr:.4f}")

    # ------------------------------------------------- §6 VERDICT
    print("\n" + "=" * 118)
    print("### 6. VERDICT (PREREG §6) ###")
    print("=" * 118)
    n_inconc = sum(int(gate[s]["inconclusive"]) for s in prim)
    core = C_a and C_b and C_c and C_d and C_f
    if n_inconc >= 2:
        verdict = "INCONCLUSIVE"
        why = f"{n_inconc} of {n_prim} markets are INCONCLUSIVE-BY-SAMPLE"
    elif not core or C_e == "KILL":
        fails = [n for n, v in (("C-a", C_a), ("C-b", C_b), ("C-c", C_c), ("C-d", C_d),
                                ("C-f", C_f)) if not v]
        if C_e == "KILL":
            fails.append("C-e=KILL")
        verdict, why = "NOT-ADOPTED", "failed " + ", ".join(fails)
    elif C_e == "INCONCLUSIVE" or C_g or not perp_ok:
        bits = []
        if C_e == "INCONCLUSIVE":
            bits.append("C-e INCONCLUSIVE")
        if C_g:
            bits.append("C-g CALENDAR-SPECIFIC flag")
        if not perp_ok:
            bits.append("PERP sign check failed")
        verdict, why = "INCONCLUSIVE", "; ".join(bits)
    else:
        verdict, why = "ADOPT", "C-a..C-g all satisfied"
    print(f"  C-a={C_a}  C-b={C_b}  C-c={C_c}  C-d={C_d}  C-e={C_e}  C-f={C_f}  "
          f"C-g flag={C_g}  PERP sign kept={perp_ok}  markets INCONCLUSIVE-BY-SAMPLE={n_inconc}")
    print(f"\n  *** VERDICT = {verdict} ***   ({why})")

    # ------------------------------------------------- §7 CURRENT STATE
    print("\n" + "=" * 118)
    print("### 7. CURRENT STATE (deliverable) ###")
    print("=" * 118)
    st_rows = []
    for s in prim + alts:
        d = px[s]
        sma = d["px"].rolling(200, min_periods=200).mean()
        last = d.index[-1]
        mo = pd.Series(d.index.year * 100 + d.index.month)
        ends = mo.groupby(mo).apply(lambda x: x.index[-1]).values
        ends = [int(e) for e in ends]
        # the last COMPLETE month-end = the last month-end that is not in the final
        # (possibly partial) month group
        last_month = d.index[-1].year * 100 + d.index[-1].month
        complete = [e for e in ends if (d.index[e].year * 100 + d.index[e].month) != last_month]
        me = complete[-1] if complete else ends[-1]
        st_rows.append(dict(
            market=MARKET_ID.get(s, "-"), symbol=s, last_bar=str(last.date()),
            close=round(float(d["px"].iloc[-1]), 4), sma200=round(float(sma.iloc[-1]), 4),
            dist_pct=round(float(d["px"].iloc[-1] / sma.iloc[-1] - 1) * 100, 2),
            state_daily=("LONG" if d["px"].iloc[-1] > sma.iloc[-1] else "FLAT"),
            last_monthend=str(d.index[me].date()),
            monthend_close=round(float(d["px"].iloc[me]), 4),
            monthend_sma200=round(float(sma.iloc[me]), 4),
            state_monthly=("LONG" if d["px"].iloc[me] > sma.iloc[me] else "FLAT"),
            next_flip_level_approx=round(float(sma.iloc[-1]), 4)))
    stdf = pd.DataFrame(st_rows)
    print(stdf.to_string(index=False))
    stdf.to_csv(os.path.join(HERE, "current_state.csv"), index=False)

    res = pd.DataFrame(ROWS)
    res.to_csv(os.path.join(HERE, "results.csv"), index=False)
    print(f"\nwrote results.csv ({len(res)} rows), current_state.csv ({len(stdf)} rows)")
    print("SOURCES: " + "; ".join(f"{k}={v}" for k, v in sorted(SRC.items())))


if __name__ == "__main__":
    main()
