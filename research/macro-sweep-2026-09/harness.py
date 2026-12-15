"""macro-sweep-2026-09 — the single TEST run (PREREG §6, §6b, §7).

Reads only `events.csv` + the kline cache in `scratch/`.  Writes `results.csv`,
`results_book.csv`, `results_peryear.csv`, `results_direction.csv`, `verdict.json`
and `scratch/trades.parquet`.  Run ONCE.

    python harness.py
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402
from hlbot.signals.macro_events import resting_plan  # noqa: E402
from hlbot.strategies.indicators import atr  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
SCRATCH = HERE / "scratch"

MIN_MS = 60_000
K0, K1 = -1, 240                     # bar offsets kept per window
N_FILL_BARS = 16                     # bar[0..15] eligible for a resting fill
SWEEP_EPS = 0.0005                   # 5 bp beyond the level = a sweep
BUFFER = 0.0010                      # resting order sits 10 bp beyond the level
PESS_PEN = 0.0005                    # PESS fill: 5 bp must trade THROUGH the order
SL_PCT = 0.0060
EXIT_FEE_BPS = 5.0
BOOT = 2000
SEED = 20260911
ALL_SYMBOLS = ("BTCUSDT", "ETHUSDT")
PRIMARY_ONLY = ("SOLUSDT", "XRPUSDT")
SYMBOLS = ALL_SYMBOLS + PRIMARY_ONLY
FILLS = ("OPT", "PESS")
STOPS = ("SPCT", "SATR")
TPS = ("TP1", "TP2")


# ------------------------------------------------------------------ per-symbol data

def load(symbol: str):
    f = {iv: pd.read_parquet(SCRATCH / f"{symbol}_{iv}.parquet") for iv in
         ("1m", "5m", "1h", "1d")}
    m1 = f["1m"]
    a1h = f["1h"]
    atr1h = atr(a1h["high"], a1h["low"], a1h["close"], 14).to_numpy(dtype=float)
    return {
        "ts1": m1["ts"].to_numpy(dtype="int64"),
        "o": m1["open"].to_numpy(dtype=float), "h": m1["high"].to_numpy(dtype=float),
        "l": m1["low"].to_numpy(dtype=float), "c": m1["close"].to_numpy(dtype=float),
        "f5": f["5m"], "f1d": f["1d"],
        "ts1h": a1h["ts"].to_numpy(dtype="int64"), "atr1h": atr1h,
    }


def window(d: dict, t: int) -> np.ndarray | None:
    """(4, K1-K0+1) array of open/high/low/close indexed by minute offset; NaN where absent."""
    ts = d["ts1"]
    a, b = t + K0 * MIN_MS, t + K1 * MIN_MS
    lo = int(np.searchsorted(ts, a, "left"))
    hi = int(np.searchsorted(ts, b, "right"))
    if hi - lo < N_FILL_BARS + 1:
        return None
    seg = ts[lo:hi]
    n = K1 - K0 + 1
    out = np.full((4, n), np.nan)
    idx = ((seg - a) // MIN_MS).astype(int)
    ok = (idx >= 0) & (idx < n)
    for row, key in enumerate(("o", "h", "l", "c")):
        out[row, idx[ok]] = d[key][lo:hi][ok]
    return out


def atr_at(d: dict, t: int) -> float:
    i = int(np.searchsorted(d["ts1h"], t - 3_600_000, "right")) - 1
    if i < 0 or i >= len(d["atr1h"]):
        return float("nan")
    return float(d["atr1h"][i])


def _first(mask: np.ndarray, start: int) -> int:
    sub = mask[start:]
    if not sub.any():
        return -1
    return start + int(np.argmax(sub))


# ------------------------------------------------------------------ measures + book

def measure(d: dict, t: int) -> dict | None:
    w = window(d, t)
    if w is None:
        return None
    o, h, low, c = w
    j0 = -K0                                   # index of bar[0]
    if not np.isfinite(c[j0 - 1]) or not np.isfinite(c[j0:j0 + N_FILL_BARS]).all():
        return None
    p0 = float(c[j0 - 1])
    plan = resting_plan(p0, d["f5"], now_ms=t, frame_1d=d["f1d"], buffer=BUFFER,
                        sl_pct=SL_PCT)
    if plan is None:
        return None
    a1h = atr_at(d, t)
    seg_h, seg_l = h[j0:j0 + 15], low[j0:j0 + 15]
    r15 = float(np.nanmax(seg_h) - np.nanmin(seg_l))
    lb, la = plan.level_below, plan.level_above
    down_hit = low[j0:j0 + 15] < lb * (1 - SWEEP_EPS)
    up_hit = h[j0:j0 + 15] > la * (1 + SWEEP_EPS)
    kd = _first(down_hit, 0)
    ku = _first(up_hit, 0)
    if kd < 0 and ku < 0:
        first = ""
    elif kd < 0:
        first = "up"
    elif ku < 0:
        first = "down"
    elif kd < ku:
        first = "down"
    elif ku < kd:
        first = "up"
    else:                                       # same bar → closer level wins (frozen)
        first = "down" if (p0 - lb) / p0 <= (la - p0) / p0 else "up"

    out = {
        "p0": p0, "atr1h": a1h, "r15": r15,
        "r15_atr": r15 / a1h if a1h and np.isfinite(a1h) and a1h > 0 else np.nan,
        "r15_pct": r15 / p0 * 100,
        "level_below": lb, "level_above": la,
        "dist_below_pct": (p0 - lb) / p0 * 100, "dist_above_pct": (la - p0) / p0 * 100,
        "below_origin": plan.below_origin.split()[0], "above_origin": plan.above_origin.split()[0],
        "sweep_down": bool(kd >= 0), "sweep_up": bool(ku >= 0),
        "sweep_any": bool(kd >= 0 or ku >= 0), "first": first,
        "tp2": plan.tp2,
    }
    for hz in (15, 60):
        j = j0 + hz
        ch = float(c[j]) if j < c.size and np.isfinite(c[j]) else np.nan
        out[f"close{hz}"] = ch
        out[f"rev{hz}_down"] = (ch > lb) if (kd >= 0 and np.isfinite(ch)) else np.nan
        out[f"rev{hz}_up"] = (ch < la) if (ku >= 0 and np.isfinite(ch)) else np.nan
        if first == "down":
            out[f"rev{hz}"] = out[f"rev{hz}_down"]
        elif first == "up":
            out[f"rev{hz}"] = out[f"rev{hz}_up"]
        else:
            out[f"rev{hz}"] = np.nan
    c15, c60 = out["close15"], out["close60"]
    j240 = j0 + 240
    c240 = float(c[j240]) if j240 < c.size and np.isfinite(c[j240]) else np.nan
    sgn = 1.0 if first == "down" else (-1.0 if first == "up" else np.nan)
    out["mr_15_60"] = sgn * (c60 / c15 - 1) * 10000 if np.isfinite(c15 * c60) else np.nan
    out["mr_60_240"] = sgn * (c240 / c60 - 1) * 10000 if np.isfinite(c60 * c240) else np.nan
    out["trunc60"] = int(not np.isfinite(c60))
    out["trunc240"] = int(not np.isfinite(c240))
    out["_w"] = w
    out["_plan"] = plan
    return out


def book(m: dict) -> list[dict]:
    """Every (fill × stop × tp × side) trade for one window. Frozen rules, PREREG §6b."""
    w, plan = m["_w"], m["_plan"]
    o, h, low, c = w
    j0 = -K0
    a1h = m["atr1h"]
    last = int(np.max(np.where(np.isfinite(c))[0]))
    out = []
    for side in ("BUY", "SELL"):
        lvl = plan.level_below if side == "BUY" else plan.level_above
        limit = lvl * (1 - BUFFER) if side == "BUY" else lvl * (1 + BUFFER)
        for fill in FILLS:
            thr = limit * (1 - PESS_PEN) if (fill == "PESS" and side == "BUY") else (
                limit * (1 + PESS_PEN) if fill == "PESS" else limit)
            hit = (low[j0:j0 + N_FILL_BARS] <= thr) if side == "BUY" else \
                  (h[j0:j0 + N_FILL_BARS] >= thr)
            kf = _first(np.asarray(hit), 0)
            for stop_v in STOPS:
                if stop_v == "SPCT":
                    stop = lvl * (1 - SL_PCT) if side == "BUY" else lvl * (1 + SL_PCT)
                else:
                    if not (np.isfinite(a1h) and a1h > 0):
                        continue
                    stop = lvl - a1h if side == "BUY" else lvl + a1h
                for tp_v in TPS:
                    tgt = plan.tp1 if tp_v == "TP1" else plan.tp2
                    row = {"side": side, "fill": fill, "stop_v": stop_v, "tp_v": tp_v,
                           "filled": 0, "skipped_target": 0, "pnl_bps": np.nan,
                           "r_mult": np.nan, "win": np.nan, "exit": "", "hold_min": np.nan}
                    bad = (tgt <= limit) if side == "BUY" else (tgt >= limit)
                    if bad:
                        row["skipped_target"] = 1
                        out.append(row)
                        continue
                    if kf < 0:
                        out.append(row)
                        continue
                    row["filled"] = 1
                    s = j0 + kf
                    if side == "BUY":
                        ks = _first(low <= stop, s)
                        kt = _first(h >= tgt, s)
                    else:
                        ks = _first(h >= stop, s)
                        kt = _first(low <= tgt, s)
                    ks = ks if 0 <= ks <= last else -1
                    kt = kt if 0 <= kt <= last else -1
                    if ks >= 0 and (kt < 0 or ks <= kt):       # stop first on ties (frozen)
                        px, kx, why = stop, ks, "stop"
                    elif kt >= 0:
                        px, kx, why = tgt, kt, "target"
                    else:
                        px, kx, why = float(c[last]), last, "time"
                    ret = (px / limit - 1) if side == "BUY" else (limit / px - 1)
                    r_frac = abs(limit - stop) / limit
                    row["pnl_bps"] = ret * 10000 - EXIT_FEE_BPS
                    row["r_mult"] = (ret * 10000 - EXIT_FEE_BPS) / (r_frac * 10000) \
                        if r_frac > 0 else np.nan
                    row["win"] = float(row["pnl_bps"] > 0)
                    row["exit"] = why
                    row["hold_min"] = kx - s
                    out.append(row)
    return out


def run_symbol(symbol: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    ev = pd.read_csv(HERE / "events.csv")
    if symbol in PRIMARY_ONLY:
        ev = ev[ev.tier != "secondary"].reset_index(drop=True)
    d = load(symbol)
    meas, trades = [], []
    miss = 0
    for r in ev.itertuples(index=False):
        m = measure(d, int(r.ts))
        if m is None:
            miss += 1
            continue
        base = {"symbol": symbol, "window_id": r.window_id, "event_id": r.event_id,
                "role": r.role, "kind": r.kind, "tier": r.tier, "half": r.half,
                "year": r.year, "ts": int(r.ts)}
        meas.append({**base, **{k: v for k, v in m.items() if not k.startswith("_")}})
        for tr in book(m):
            trades.append({**base, **tr})
    M = pd.DataFrame(meas)
    T = pd.DataFrame(trades)
    # PREREG §5: an event needs K=5 measurable controls for THIS symbol, else it is dropped
    # from every event-minus-control statistic (and the drop is counted).
    cnt = M[M.role == "control"].groupby("event_id").size()
    have = set(M[M.role == "event"].event_id)
    keep = {e for e in have if int(cnt.get(e, 0)) >= 5}
    dropped = len(have) - len(keep)
    ok = (M.role == "random") | (M.event_id.isin(keep))
    M, T = M[ok].reset_index(drop=True), T[(T.role == "random") | T.event_id.isin(keep)]
    print(f"  {symbol}: {len(M)} windows kept ({len(keep)} events), {miss} no-coverage "
          f"windows, {dropped} events dropped for <5 controls, {len(T)} trade-slots",
          flush=True)
    return M, T.reset_index(drop=True)


# ------------------------------------------------------------------ aggregation

def _rate(s: pd.Series) -> float:
    s = s.dropna()
    return float(s.mean()) if len(s) else np.nan


def event_table(M: pd.DataFrame, tier: str) -> pd.DataFrame:
    rows = []
    sel = M[M.tier == tier] if tier != "ALL" else M
    groups = [((sym, half, role), g) for (sym, half, role), g
              in sel.groupby(["symbol", "half", "role"], dropna=False)]
    groups += [((sym, "ALL", role), g) for (sym, role), g
               in sel.groupby(["symbol", "role"], dropna=False)]
    for (sym, half, role), g in groups:
        rows.append({
            "symbol": sym, "tier": tier, "half": half, "role": role, "n": len(g),
            "r15_atr_med": float(g.r15_atr.median()), "r15_pct_med": float(g.r15_pct.median()),
            "dist_below_pct_med": float(g.dist_below_pct.median()),
            "sweep_down": _rate(g.sweep_down.astype(float)),
            "sweep_up": _rate(g.sweep_up.astype(float)),
            "sweep_any": _rate(g.sweep_any.astype(float)),
            "p_rev15": _rate(g.rev15.astype(float)), "p_rev60": _rate(g.rev60.astype(float)),
            "p_rev15_down": _rate(g.rev15_down.astype(float)),
            "p_rev15_up": _rate(g.rev15_up.astype(float)),
            "mr_15_60_bps": float(g.mr_15_60.mean(skipna=True)),
            "mr_60_240_bps": float(g.mr_60_240.mean(skipna=True)),
            "n_rev15": int(g.rev15.notna().sum()),
            "trunc60": int(g.trunc60.sum()), "trunc240": int(g.trunc240.sum()),
        })
    return pd.DataFrame(rows)


def book_table(T: pd.DataFrame, tier: str) -> pd.DataFrame:
    rows = []
    sel = T[T.tier == tier] if tier != "ALL" else T
    keys = ["symbol", "fill", "stop_v", "tp_v", "half", "role"]
    kall = ["symbol", "fill", "stop_v", "tp_v", "role"]
    groups = list(sel.groupby(keys, dropna=False))
    groups += [((a, b, c, d, "ALL", e), g) for (a, b, c, d, e), g
               in sel.groupby(kall, dropna=False)]
    for k, g in groups:
        n_win = g.window_id.nunique()
        f = g[g.filled == 1]
        rows.append(dict(zip(keys, k, strict=True)) | {
            "tier": tier, "n_windows": n_win, "orders": len(g) - int(g.skipped_target.sum()),
            "skipped_target": int(g.skipped_target.sum()), "fills": len(f),
            "fill_rate": len(f) / max(1, len(g) - int(g.skipped_target.sum())),
            "hit_rate": float(f.win.mean()) if len(f) else np.nan,
            "bps_per_trade": float(f.pnl_bps.mean()) if len(f) else np.nan,
            "bps_per_window": float(f.pnl_bps.sum() / n_win) if n_win else np.nan,
            "r_mult": float(f.r_mult.mean()) if len(f) else np.nan,
            "hold_min": float(f.hold_min.mean()) if len(f) else np.nan,
            "pct_stop": float((f.exit == "stop").mean()) if len(f) else np.nan,
        })
    return pd.DataFrame(rows)


def boot_delta(M: pd.DataFrame, col: str, rng: np.random.Generator) -> tuple[float, float, float]:
    """Bootstrap CI of P(col|sweep) event − control, resampling EVENT IDs."""
    def _num(sub: pd.DataFrame) -> pd.DataFrame:
        out = sub[["event_id", col]].copy()
        out[col] = pd.to_numeric(out[col], errors="coerce")
        return out.dropna()

    ev = _num(M[M.role == "event"])
    ct = _num(M[M.role == "control"])
    ids = ev.event_id.unique()
    if len(ids) < 10 or ct.empty:
        return np.nan, np.nan, np.nan
    emap = ev.groupby("event_id")[col].apply(list).to_dict()
    cmap = ct.groupby("event_id")[col].apply(list).to_dict()
    point = float(ev[col].mean() - ct[col].mean())
    draws = np.empty(BOOT)
    for b in range(BOOT):
        pick = rng.choice(ids, size=len(ids), replace=True)
        e = [v for i in pick for v in emap.get(i, ())]
        c = [v for i in pick for v in cmap.get(i, ())]
        draws[b] = (np.mean(e) - np.mean(c)) if (e and c) else np.nan
    return point, float(np.nanpercentile(draws, 2.5)), float(np.nanpercentile(draws, 97.5))


def main() -> None:
    t0 = time.time()
    print(f"macro-sweep-2026-09 TEST run — {_dt.datetime.now(_dt.timezone.utc):%Y-%m-%d %H:%M} UTC")
    print(f"PREREG sha256: {(HERE / 'PREREG.sha256').read_text().split()[0]}")
    with ProcessPoolExecutor(max_workers=4) as pool:
        res = list(pool.map(run_symbol, SYMBOLS))
    M = pd.concat([r[0] for r in res], ignore_index=True)
    T = pd.concat([r[1] for r in res], ignore_index=True)
    T.to_parquet(SCRATCH / "trades.parquet", index=False)
    M.drop(columns=[c for c in M.columns if c.startswith("_")]).to_parquet(
        SCRATCH / "measures.parquet", index=False)
    print(f"measured {len(M)} windows / {len(T)} trade-slots in {time.time()-t0:.0f}s")

    ET = pd.concat([event_table(M, x) for x in ("primary", "secondary", "ALL")],
                   ignore_index=True)
    # 'random' rows live only in ALL (they have no tier)
    ET.to_csv(HERE / "results.csv", index=False)
    BT = pd.concat([book_table(T, x) for x in ("primary", "secondary", "ALL")],
                   ignore_index=True)
    BT.to_csv(HERE / "results_book.csv", index=False)

    rows = []
    for (sym, yr, role), g in M[M.tier == "primary"].groupby(["symbol", "year", "role"]):
        rows.append({"symbol": sym, "year": yr, "role": role, "n": len(g),
                     "r15_atr_med": float(g.r15_atr.median()),
                     "sweep_any": _rate(g.sweep_any.astype(float)),
                     "p_rev15": _rate(g.rev15.astype(float))})
    PY_ = pd.DataFrame(rows)
    tb = T[(T.tier == "primary") & (T.fill == "PESS") & (T.stop_v == "SPCT")
           & (T.tp_v == "TP1")]
    yb = []
    for (sym, yr, role), g in tb.groupby(["symbol", "year", "role"]):
        f = g[g.filled == 1]
        yb.append({"symbol": sym, "year": yr, "role": role,
                   "fills": len(f), "n_windows": g.window_id.nunique(),
                   "bps_per_window": float(f.pnl_bps.sum() / max(1, g.window_id.nunique()))})
    PYB = pd.DataFrame(yb)
    PY_ = PY_.merge(PYB, on=["symbol", "year", "role"], how="outer")
    PY_.to_csv(HERE / "results_peryear.csv", index=False)

    rows = []
    for (sym, kind, role), g in M.groupby(["symbol", "kind", "role"]):
        rows.append({"symbol": sym, "kind": kind, "role": role, "n": len(g),
                     "r15_atr_med": float(g.r15_atr.median()),
                     "sweep_any": _rate(g.sweep_any.astype(float)),
                     "p_rev15": _rate(g.rev15.astype(float)),
                     "p_rev15_down": _rate(g.rev15_down.astype(float)),
                     "p_rev15_up": _rate(g.rev15_up.astype(float))})
    pd.DataFrame(rows).to_csv(HERE / "results_direction.csv", index=False)

    rows = []
    for (sym, kind, role), g in T[(T.fill == "PESS") & (T.stop_v == "SPCT")
                                  & (T.tp_v == "TP1")].groupby(["symbol", "kind", "role"]):
        f = g[g.filled == 1]
        nw = g.window_id.nunique()
        rows.append({"symbol": sym, "kind": kind, "role": role, "n_windows": nw,
                     "orders": len(g) - int(g.skipped_target.sum()), "fills": len(f),
                     "fill_rate": len(f) / max(1, len(g) - int(g.skipped_target.sum())),
                     "hit_rate": float(f.win.mean()) if len(f) else np.nan,
                     "bps_per_trade": float(f.pnl_bps.mean()) if len(f) else np.nan,
                     "bps_per_window": float(f.pnl_bps.sum() / nw) if nw else np.nan})
    pd.DataFrame(rows).to_csv(HERE / "results_bookkind.csv", index=False)

    rows = []
    for (sym, role, org), g in M.groupby(["symbol", "role", "below_origin"]):
        rows.append({"symbol": sym, "role": role, "side": "below", "origin": org,
                     "n": len(g), "dist_pct_med": float(g.dist_below_pct.median()),
                     "sweep_rate": _rate(g.sweep_down.astype(float)),
                     "p_rev15": _rate(g.rev15_down.astype(float))})
    for (sym, role, org), g in M.groupby(["symbol", "role", "above_origin"]):
        rows.append({"symbol": sym, "role": role, "side": "above", "origin": org,
                     "n": len(g), "dist_pct_med": float(g.dist_above_pct.median()),
                     "sweep_rate": _rate(g.sweep_up.astype(float)),
                     "p_rev15": _rate(g.rev15_up.astype(float))})
    pd.DataFrame(rows).to_csv(HERE / "results_levels.csv", index=False)

    verdict = grade(M, T, ET, BT)
    (HERE / "verdict.json").write_text(json.dumps(verdict, indent=2, default=str))
    print(json.dumps(verdict, indent=2, default=str))
    print(f"total {time.time()-t0:.0f}s")


def grade(M: pd.DataFrame, T: pd.DataFrame, ET: pd.DataFrame, BT: pd.DataFrame) -> dict:
    rng = np.random.default_rng(SEED)
    P = M[M.tier == "primary"]
    v: dict = {"campaign": "macro-sweep-2026-09", "stage": "Tier-1 / STAGE-1",
               "n_windows": int(len(M)), "criteria": {}}

    # (i) sanity: event R15/ATR1h >= 2x control median
    c1 = {}
    for sym in ALL_SYMBOLS:
        e = P[(P.symbol == sym) & (P.role == "event")].r15_atr.median()
        c = P[(P.symbol == sym) & (P.role == "control")].r15_atr.median()
        c1[sym] = {"event": float(e), "control": float(c), "ratio": float(e / c)}
    c1["pass"] = all(c1[s]["ratio"] >= 2.0 for s in ALL_SYMBOLS)
    v["criteria"]["i_range"] = c1

    # (ii) P(reversal|sweep) event - control, both halves, bootstrap CI
    c2: dict = {}
    for sym in ALL_SYMBOLS:
        for half in ("H1", "H2"):
            sub = P[(P.symbol == sym) & (P.half == half)]
            pt, lo, hi = boot_delta(sub, "rev15", rng)
            c2[f"{sym}_{half}"] = {"delta_pp": pt * 100 if pt == pt else None,
                                   "ci_lo_pp": lo * 100 if lo == lo else None,
                                   "ci_hi_pp": hi * 100 if hi == hi else None}
    for sym in ALL_SYMBOLS:
        pt, lo, hi = boot_delta(P[P.symbol == sym], "rev15", rng)
        c2[f"{sym}_FULL"] = {"delta_pp": pt * 100, "ci_lo_pp": lo * 100, "ci_hi_pp": hi * 100}
        pt6, lo6, hi6 = boot_delta(P[P.symbol == sym], "rev60", rng)
        c2[f"{sym}_FULL_H60"] = {"delta_pp": pt6 * 100, "ci_lo_pp": lo6 * 100,
                                 "ci_hi_pp": hi6 * 100}
    def _cell_ok(key: str) -> bool:
        d = c2.get(key) or {}
        dp, lo = d.get("delta_pp"), d.get("ci_lo_pp")
        return dp is not None and lo is not None and dp >= 10.0 and lo > 0

    c2["pass"] = all(_cell_ok(f"{s}_{h}") for s in ALL_SYMBOLS for h in ("H1", "H2"))
    c2["full_sample_pass"] = all(_cell_ok(f"{s}_FULL") for s in ALL_SYMBOLS)
    c2["any_half_pass"] = any(_cell_ok(f"{s}_{h}") for s in ALL_SYMBOLS
                              for h in ("H1", "H2"))
    v["criteria"]["ii_reversal"] = c2

    # (iii) book, PESS, both halves, >=40 fills/symbol
    c3: dict = {}
    for stop_v in STOPS:
        for tp_v in TPS:
            key = f"PESS_{stop_v}_{tp_v}"
            cell = {}
            ok = True
            for sym in SYMBOLS:
                b = BT[(BT.tier == "primary") & (BT.symbol == sym) & (BT.fill == "PESS")
                       & (BT.stop_v == stop_v) & (BT.tp_v == tp_v)]
                for half in ("H1", "H2"):
                    e = b[(b.half == half) & (b.role == "event")]
                    c = b[(b.half == half) & (b.role == "control")]
                    if e.empty or c.empty:
                        ok = False
                        continue
                    ebw, cbw = float(e.bps_per_window.iloc[0]), float(c.bps_per_window.iloc[0])
                    cell[f"{sym}_{half}"] = {"event_bps_per_window": ebw,
                                             "control_bps_per_window": cbw,
                                             "delta": ebw - cbw, "fills": int(e.fills.iloc[0])}
                    if sym in ALL_SYMBOLS and not (ebw > 0 and ebw > cbw):
                        ok = False
                fills = int(b[(b.role == "event") & (b.half == "ALL")].fills.sum())
                cell[f"{sym}_fills_total"] = fills
                if sym in ALL_SYMBOLS and fills < 40:
                    ok = False
            cell["pass"] = ok
            c3[key] = cell
    c3["pass"] = any(c3[k]["pass"] for k in c3 if k != "pass")
    v["criteria"]["iii_book"] = c3

    # (iv) direction symmetry (surprise sign UNAVAILABLE — frozen substitute)
    c4: dict = {}
    for sym in ALL_SYMBOLS:
        for col in ("rev15_down", "rev15_up"):
            pt, lo, hi = boot_delta(P[P.symbol == sym], col, rng)
            c4[f"{sym}_{col}"] = {"delta_pp": pt * 100 if pt == pt else None,
                                  "ci_lo_pp": lo * 100 if lo == lo else None,
                                  "ci_hi_pp": hi * 100 if hi == hi else None}
    c4["pass"] = all((c4[f"{s}_{c}"]["delta_pp"] or -99) > 0
                     for s in ALL_SYMBOLS for c in ("rev15_down", "rev15_up"))
    v["criteria"]["iv_direction"] = c4

    # (v) DSR with n_trials = 32 on the best PESS book look (per-event net bps)
    best, best_key = None, None
    for stop_v in STOPS:
        for tp_v in TPS:
            for sym in SYMBOLS:
                s = per_event_series(T, sym, "PESS", stop_v, tp_v, "event")
                if s is None or len(s) < 20:
                    continue
                sr = s.mean() / s.std(ddof=1) if s.std(ddof=1) > 0 else 0.0
                if best is None or sr > best[0]:
                    best, best_key = (sr, s), f"{sym}_PESS_{stop_v}_{tp_v}"
    trial_sr = []
    for stop_v in STOPS:
        for tp_v in TPS:
            for sym in SYMBOLS:
                s = per_event_series(T, sym, "PESS", stop_v, tp_v, "event")
                if s is not None and len(s) > 2 and s.std(ddof=1) > 0:
                    trial_sr.append(float(s.mean() / s.std(ddof=1)))
    if best is not None:
        ds = deflated_sharpe_ratio(list(best[1]), trial_sr, n_trials=32)
        v["criteria"]["v_dsr"] = {"best_look": best_key, "sr_per_event": ds.sr_hat,
                                  "n": ds.n, "n_trials": ds.n_trials, "sr0": ds.sr0,
                                  "psr_vs_zero": ds.psr_vs_zero, "dsr": ds.dsr,
                                  "pass": bool(ds.dsr > 0.95),
                                  "n_trials_nested_count": 64}
    else:
        v["criteria"]["v_dsr"] = {"pass": False, "note": "no look with enough fills"}

    passes = {k: bool(x.get("pass")) for k, x in v["criteria"].items()}
    v["passes"] = passes
    c2d = v["criteria"]["ii_reversal"]
    if all(passes.values()):
        v["verdict"], v["kill_type"] = "PROMISING", None
    elif not passes["i_range"]:
        v["verdict"], v["kill_type"] = "KILL", "0 sanity-failed (suspect a bug, not an alpha)"
    elif not passes["ii_reversal"]:
        if c2d.get("full_sample_pass") and c2d.get("any_half_pass"):
            v["verdict"], v["kill_type"] = "PARKED", None    # PREREG §7: half-confined
        else:
            v["verdict"], v["kill_type"] = "KILL", "1 zero-info-gross"
    elif not passes["iii_book"]:
        v["verdict"], v["kill_type"] = "KILL", "2 killed-by-costs/fill"
    elif not passes["iv_direction"]:
        v["verdict"], v["kill_type"] = "KILL", "4 redundant-with-franchise/momentum"
    else:
        v["verdict"], v["kill_type"] = "PARKED", None        # G3 DSR not cleared
        v["parked_reason"] = "passes (i)-(iv) but DSR <= 0.95 at n_trials=32 (G3)"
    return v


def per_event_series(T: pd.DataFrame, sym: str, fill: str, stop_v: str, tp_v: str,
                     role: str) -> pd.Series | None:
    g = T[(T.tier == "primary") & (T.symbol == sym) & (T.fill == fill)
          & (T.stop_v == stop_v) & (T.tp_v == tp_v) & (T.role == role)]
    if g.empty:
        return None
    order = g.sort_values("ts").window_id.drop_duplicates()
    got = g[g.filled == 1].groupby("window_id").pnl_bps.sum()
    return got.reindex(order, fill_value=0.0).astype(float)


if __name__ == "__main__":
    main()
