"""Tier-1 harness for campaign `rare-setups-2026-09` — rare, strict, high-payoff entries.

Runs what `PREREG.md` froze (sha256 in `PREREG.sha256`): setups S1-S7 as long-only trade books
on Binance USDⓈ-M perps, each scored against matched random-entry nulls N1 (unconditional) and
N2 (regime-matched = the #014 redundancy control) under the IDENTICAL exit rule, stop formula,
trade count and costs — because a high realised R:R is a property of the EXIT, not of the entry
(PREREG §0.1).

GROSS = zero fee, zero funding. NET = taker bps/side + Binance funding over the hold.
No network: reads only `scratch/klines` + `scratch/funding` written by the fetch scripts.
Outputs `results.csv` (cells) and `scratch/trades/*.parquet` (per-trade dump for `report.py`).
"""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import setups as S  # noqa: E402

CACHE = HERE / "scratch" / "klines"
FUND = HERE / "scratch" / "funding"
OUT = HERE / "scratch"
TRADEDIR = OUT / "trades"

MAJORS = ("BTC", "ETH", "SOL", "XRP")
PERIODS = {"TRAIN": ("2020-01-01", "2023-12-31"), "TEST": ("2024-01-01", "2026-08-31"),
           "FULL": ("2020-01-01", "2026-08-31")}
CORE_PERIODS = ("TRAIN", "TEST", "FULL")
# G2c sub-periods (primary exit only): per calendar year and per BTC halving band.
for _y in range(2020, 2027):
    PERIODS[f"Y{_y}"] = (f"{_y}-01-01", f"{_y}-12-31" if _y < 2026 else "2026-08-31")
_HALVINGS = (pd.Timestamp("2020-05-11"), pd.Timestamp("2024-04-19"))
_BANDS = ((0, 6, "H00-06"), (6, 18, "H06-18"), (18, 24, "H18-24"), (24, 36, "H24-36"),
          (36, 48, "H36-48"))
for _h in _HALVINGS:
    for _lo, _hi, _lab in _BANDS:
        a = _h + pd.Timedelta(days=round(_lo * 30.4375))
        b = _h + pd.Timedelta(days=round(_hi * 30.4375)) - pd.Timedelta(days=1)
        if a > pd.Timestamp("2026-08-31"):
            continue
        PERIODS[f"{_lab}@{_h.year}"] = (a.date().isoformat(),
                                        min(b, pd.Timestamp("2026-08-31")).date().isoformat())
EXTRA_PERIODS = tuple(k for k in PERIODS if k not in CORE_PERIODS)
EXITS = ("E1", "E2", "E3")
MAX_HOLD = {"E1": 250, "E2": 250, "E3": 60}
TRAIL_K, ARM_R, TP_R = 3.0, 1.0, 3.0
FEES_BPS = (0.0, 1.5, 5.0, 10.0, 16.4)
FEE_PRIMARY = 5.0
ENTRIES = ("next_open", "sig_close", "next_close")
ENTRY_PRIMARY = "next_open"
N_NULL, N_BOOT, SEED = 200, 2000, 20260916
DONCHIAN_DAYS = (10, 20, 30, 40, 60, 90, 140, 200, 300, 400, 500, 700)
BARS_PER_YEAR = {"1d": 365.0, "4h": 6 * 365.0}
TRADE_KEYS = ("gross", "fund", "r_pct", "hold", "reason", "entry_ts", "exit_ts", "sig_i")


# --------------------------------------------------------------------------- data
@lru_cache(maxsize=1)
def universe() -> tuple[str, ...]:
    return tuple(b for b, _ in json.loads((OUT / "universe.json").read_text()))


@lru_cache(maxsize=256)
def load(sym: str, tf: str) -> pd.DataFrame:
    return pd.read_parquet(CACHE / f"{sym}_{tf}.parquet").sort_values("ts").reset_index(drop=True)


@lru_cache(maxsize=256)
def feats(sym: str, tf: str) -> S.Feats:
    return S.Feats(load(sym, tf), load(sym, "1d"), tf)


@lru_cache(maxsize=256)
def signals(name: str, sym: str, tf: str) -> np.ndarray:
    return S.detect(name, feats(sym, tf))


@lru_cache(maxsize=256)
def funding_cum(sym: str, tf: str) -> np.ndarray:
    """Cumulative funding paid by a 1x LONG up to each bar's ts (step function, causal)."""
    ts = load(sym, tf)["ts"].to_numpy(np.int64)
    p = FUND / f"{sym}.parquet"
    if not p.exists():
        return np.zeros(len(ts))
    f = pd.read_parquet(p).sort_values("ts")
    if not len(f):
        return np.zeros(len(ts))
    cum = np.concatenate([[0.0], np.cumsum(f["rate"].to_numpy(float))])
    return cum[np.searchsorted(f["ts"].to_numpy(np.int64), ts, side="right")]


def rng_for(*parts) -> np.random.Generator:
    """Order-independent RNG: the draw for a given (cell, exit, period, null, symbol) is fixed,
    so adding or removing a control cannot shift any other number (run-2 discipline, D5)."""
    import hashlib
    h = hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()
    return np.random.default_rng(SEED + int.from_bytes(h[:6], "big"))


def ms(x: str, end: bool = False) -> int:
    return int(pd.Timestamp(x + (" 23:59:59" if end else ""), tz="UTC").timestamp() * 1000)


# --------------------------------------------------------------------------- exit engine
def run_exit(f: S.Feats, fcum: np.ndarray, sig_i: np.ndarray, setup: str, mode: str,
             entry_mode: str = ENTRY_PRIMARY) -> dict:
    """Vectorised exits. ``sig_i`` = SIGNAL bars; entry is the NEXT bar (PREREG §3).

    Returns arrays the SAME length as ``sig_i`` (NaN where the trade is not takeable), so a
    caller can reshape null draws safely. The same function serves book and nulls — the point.
    """
    sig_i = np.asarray(sig_i, dtype=int)
    n = len(sig_i)
    out = {k: np.full(n, np.nan) for k in ("gross", "fund", "r_pct", "hold")}
    out["reason"] = np.full(n, -1, dtype=np.int8)
    out["entry_ts"] = np.full(n, -1, dtype=np.int64)
    out["exit_ts"] = np.full(n, -1, dtype=np.int64)
    out["sig_i"] = sig_i
    if n == 0:
        return out
    n_bars = f.n
    j_all = sig_i + 1
    k = S.SETUP_SPEC[setup][0]
    sl_all = f.lo_incl(k)[sig_i] - 0.35 * f.atr[sig_i]
    if entry_mode == "next_open":
        px_all = np.where(j_all < n_bars, f.o[np.minimum(j_all, n_bars - 1)], np.nan)
        start_off = 0
    elif entry_mode == "sig_close":
        px_all, start_off = f.c[sig_i], 0
    else:
        px_all = np.where(j_all < n_bars, f.c[np.minimum(j_all, n_bars - 1)], np.nan)
        start_off = 1
    good = ((j_all < n_bars - 1) & np.isfinite(px_all) & np.isfinite(sl_all)
            & (sl_all < px_all) & (px_all > 0))
    sel = np.flatnonzero(good)
    if not len(sel):
        return out
    j, entry_px, sl0 = j_all[sel], px_all[sel], sl_all[sel]
    m = len(j)
    rr = entry_px - sl0
    tp = entry_px + TP_R * rr
    stop, hh = sl0.copy(), entry_px.copy()
    armed = np.zeros(m, bool)
    alive = np.ones(m, bool)
    exit_i = np.full(m, -1, dtype=int)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, dtype=np.int8)       # 0 sl · 1 tp · 2 time/cap · 3 end-of-series
    cap = MAX_HOLD[mode]
    o, h, lo, c, atrv = f.o, f.h, f.lo, f.c, f.atr
    for b in range(start_off, cap + 1):
        if not alive.any():
            break
        idx = j + b
        over = alive & (idx >= n_bars)
        if over.any():
            exit_i[over], exit_px[over], reason[over] = n_bars - 1, c[n_bars - 1], 3
            alive &= ~over
        live = np.flatnonzero(alive)
        if not len(live):
            continue
        li = idx[live]
        op, hi, lw, st = o[li], h[li], lo[li], stop[live]
        hit_sl = lw <= st
        if hit_sl.any():
            w = live[hit_sl]
            exit_i[w] = li[hit_sl]
            exit_px[w] = np.where(op[hit_sl] <= st[hit_sl], op[hit_sl], st[hit_sl])
            reason[w], alive[w] = 0, False
        if mode == "E2":
            tpv = tp[live]
            hit_tp = (~hit_sl) & (hi >= tpv)
            if hit_tp.any():
                w = live[hit_tp]
                exit_i[w] = li[hit_tp]
                exit_px[w] = np.where(op[hit_tp] >= tpv[hit_tp], op[hit_tp], tpv[hit_tp])
                reason[w], alive[w] = 1, False
        if b == cap:
            rem = np.flatnonzero(alive)
            if len(rem):
                ri = np.minimum(j[rem] + b, n_bars - 1)
                exit_i[rem], exit_px[rem], reason[rem] = ri, c[ri], 2
                alive[rem] = False
            break
        if mode == "E1":
            st2 = np.flatnonzero(alive)
            if len(st2):
                si = np.minimum(j[st2] + b, n_bars - 1)
                hh[st2] = np.maximum(hh[st2], h[si])
                armed[st2] |= hh[st2] >= entry_px[st2] + ARM_R * rr[st2]
                trail = hh[st2] - TRAIL_K * atrv[si]
                cand = np.where(armed[st2] & np.isfinite(trail),
                                np.maximum(stop[st2], trail), stop[st2])
                stop[st2] = cand
    out["gross"][sel] = exit_px / entry_px - 1.0
    out["fund"][sel] = fcum[exit_i] - fcum[j]
    out["r_pct"][sel] = rr / entry_px
    out["hold"][sel] = (exit_i - j).astype(float)
    out["reason"][sel] = reason
    out["entry_ts"][sel] = f.ts[j]
    out["exit_ts"][sel] = f.ts[exit_i]
    return out


def compact(tr: dict) -> dict:
    """Drop non-takeable rows (NaN gross)."""
    m = np.isfinite(tr["gross"])
    return {k: v[m] for k, v in tr.items()}


# --------------------------------------------------------------------------- book
def book_trades(name: str, sym: str, tf: str, exit_mode: str,
                entry_mode: str = ENTRY_PRIMARY) -> tuple[dict, int]:
    """Signals -> non-overlapping trades (one position at a time). Returns (trades, n_dropped)."""
    f = feats(sym, tf)
    idx = signals(name, sym, tf)
    res = compact(run_exit(f, funding_cum(sym, tf), idx, name, exit_mode, entry_mode))
    if not len(res["gross"]):
        return res, 0
    keep, last, dropped = [], -1, 0
    for i in range(len(res["gross"])):
        if res["entry_ts"][i] <= last:
            dropped += 1
            continue
        keep.append(i)
        last = res["exit_ts"][i]
    ki = np.array(keep, dtype=int)
    return {k: v[ki] for k, v in res.items()}, dropped


def slice_period(tr: dict, period: str) -> dict:
    lo, hi = PERIODS[period]
    m = (tr["entry_ts"] >= ms(lo)) & (tr["entry_ts"] <= ms(hi, True))
    return {k: v[m] for k, v in tr.items()}


# --------------------------------------------------------------------------- metrics
def r_net(tr: dict, fee_bps: float, funding: bool = True) -> np.ndarray:
    if not len(tr["gross"]):
        return np.array([])
    cost = 2.0 * fee_bps * 1e-4 + (tr["fund"] if funding else 0.0)
    return (tr["gross"] - cost) / tr["r_pct"]


def net_ret(tr: dict, fee_bps: float, funding: bool = True) -> np.ndarray:
    if not len(tr["gross"]):
        return np.array([])
    return tr["gross"] - 2.0 * fee_bps * 1e-4 - (tr["fund"] if funding else 0.0)


def payoff_of(rs: np.ndarray) -> float:
    pos, neg = rs[rs > 0], rs[rs <= 0]
    if not len(pos) or not len(neg) or neg.mean() == 0:
        return float("nan")
    return float(pos.mean() / abs(neg.mean()))


def book_stats(rs: np.ndarray) -> dict:
    if not len(rs):
        return {"n": 0, "expR": np.nan, "hit": np.nan, "payoff": np.nan, "sumR": np.nan}
    return {"n": int(len(rs)), "expR": float(rs.mean()), "hit": float((rs > 0).mean()),
            "payoff": payoff_of(rs), "sumR": float(rs.sum())}


def maxdd_r(rs: np.ndarray, order: np.ndarray) -> float:
    if not len(rs):
        return float("nan")
    eq = np.cumsum(rs[np.argsort(order)])
    peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    return float((eq - peak).min())


def strip_top(rs: np.ndarray, k: int = 20) -> np.ndarray:
    return rs[:0] if len(rs) <= k else np.sort(rs)[:-k]


# --------------------------------------------------------------------------- nulls
def eligible(name: str, f: S.Feats, period: str, kind: str) -> np.ndarray:
    lo, hi = PERIODS[period]
    m = f.warm & (f.ts >= ms(lo)) & (f.ts <= ms(hi, True))
    m[-2:] = False
    if kind == "N2":
        m = m & S.regime_mask(S.SETUP_SPEC[name][2], f)
    return np.flatnonzero(m)


def null_raw(name: str, sym: str, tf: str, exit_mode: str, period: str, kind: str,
             n_sym: int, tag: str = "book") -> dict | None:
    """``N_NULL`` x ``n_sym`` matched random entries on one symbol; same exit, same stop rule."""
    if n_sym <= 0:
        return None
    f = feats(sym, tf)
    el = eligible(name, f, period, kind)
    if len(el) < 5:
        return None
    rng = rng_for(name, sym, tf, exit_mode, period, kind, n_sym, tag)
    picks = rng.choice(el, size=N_NULL * n_sym, replace=True)
    res = run_exit(f, funding_cum(sym, tf), picks, name, exit_mode, ENTRY_PRIMARY)
    return {k: res[k].reshape(N_NULL, n_sym) for k in ("gross", "fund", "r_pct", "hold")}


def null_scores(raws: list[dict], fee_bps: float) -> dict:
    """Pool the per-symbol null matrices into 200 full-book draws and score each draw."""
    if not raws:
        return {}
    g = np.concatenate([r["gross"] for r in raws], axis=1)
    fd = np.concatenate([r["fund"] for r in raws], axis=1)
    rp = np.concatenate([r["r_pct"] for r in raws], axis=1)
    hd = np.concatenate([r["hold"] for r in raws], axis=1)
    rs = (g - 2.0 * fee_bps * 1e-4 - fd) / rp
    exps = np.nanmean(rs, axis=1)
    hits = np.nanmean(rs > 0, axis=1)
    payoffs = np.array([payoff_of(row[np.isfinite(row)]) for row in rs])
    strips = np.array([strip_top(row[np.isfinite(row)]).mean()
                       if np.isfinite(row).sum() > 21 else np.nan for row in rs])
    strip_mean = float(np.nanmean(strips)) if np.isfinite(strips).any() else float("nan")
    return {"exps": exps, "rpct": float(np.nanmean(rp)), "hit": float(np.nanmean(hits)),
            "payoff": float(np.nanmean(payoffs)), "hold": float(np.nanmean(hd)),
            "strip": strip_mean, "bps": float(np.nanmean(g - 2 * fee_bps * 1e-4
                                                                       - fd) * 1e4)}


# --------------------------------------------------------------------------- donchian control
@lru_cache(maxsize=512)
def donchian_signals(sym: str, tf: str, n_bars: int) -> np.ndarray:
    f = feats(sym, tf)
    hi = pd.Series(f.h).rolling(n_bars).max().shift(1).to_numpy(float)
    return np.flatnonzero((f.c > hi) & f.warm & S.above_sma200(f))


@lru_cache(maxsize=4096)
def donchian_book(name: str, sym: str, tf: str, exit_mode: str, n_bars: int) -> dict:
    f = feats(sym, tf)
    res = compact(run_exit(f, funding_cum(sym, tf), donchian_signals(sym, tf, n_bars),
                           name, exit_mode, ENTRY_PRIMARY))
    if not len(res["gross"]):
        return res
    keep, last = [], -1
    for i in range(len(res["gross"])):
        if res["entry_ts"][i] <= last:
            continue
        keep.append(i)
        last = res["exit_ts"][i]
    ki = np.array(keep, dtype=int)
    return {k: v[ki] for k, v in res.items()}


# --------------------------------------------------------------------------- per-cell job
def cell_job(args: tuple) -> list[dict]:
    name, tf = args
    syms = [s for s in universe() if (CACHE / f"{s}_{tf}.parquet").exists()]
    rows: list[dict] = []
    t0 = time.time()
    for exit_mode in EXITS:
        books, dropped = {}, 0
        for sym in syms:
            books[sym], dr = book_trades(name, sym, tf, exit_mode)
            dropped += dr
        if exit_mode == "E1":
            dump = []
            for sym in syms:
                b = books[sym]
                if len(b["gross"]):
                    dump.append(pd.DataFrame({**{k: b[k] for k in TRADE_KEYS}, "sym": sym}))
            if dump:
                TRADEDIR.mkdir(parents=True, exist_ok=True)
                pd.concat(dump, ignore_index=True).to_parquet(
                    TRADEDIR / f"{name}_{tf}_E1.parquet", index=False)
        plist = CORE_PERIODS + (EXTRA_PERIODS if exit_mode == "E1" else ())
        for period in plist:
            core = period in CORE_PERIODS
            sl = {s: slice_period(books[s], period) for s in syms}
            counts = {s: len(sl[s]["gross"]) for s in syms}
            raws = {}
            for kind in ("N1", "N2"):
                raws[kind] = {s: null_raw(name, s, tf, exit_mode, period, kind, counts[s])
                              for s in syms if counts[s] > 0}
            pools = (("ALL", syms), ("MAJORS", list(MAJORS))) if core else (("ALL", syms),)
            for pool_name, pool in pools:
                pool = [s for s in pool if counts.get(s, 0) > 0]
                if not pool:
                    continue
                allt = {k: np.concatenate([sl[s][k] for s in pool]) for k in TRADE_KEYS}
                yrs = sum(_sym_years(s, tf, period) for s in pool)
                n_tot = len(allt["gross"])
                base = {"setup": name, "tf": tf, "exit": exit_mode, "pool": pool_name,
                        "period": period, "entry_variant": ENTRY_PRIMARY,
                        "n_sym": len(pool), "dropped_overlap": dropped,
                        "trades_yr_per_sym": n_tot / max(yrs, 1e-9),
                        "hold_bars": float(allt["hold"].mean()),
                        "exit_sl": float((allt["reason"] == 0).mean()),
                        "exit_tp": float((allt["reason"] == 1).mean()),
                        "exit_time": float((allt["reason"] == 2).mean()),
                        "exit_eos": float((allt["reason"] == 3).mean())}
                nl = {k: [raws[k][s] for s in pool if raws[k].get(s) is not None]
                      for k in ("N1", "N2")}
                for fee in (FEES_BPS if core else (FEE_PRIMARY,)):
                    rs = r_net(allt, fee)
                    row = dict(base)
                    row.update({"fee_bps": fee, "funding": 1,
                                "mean_bps": float(net_ret(allt, fee).mean() * 1e4),
                                "maxdd_R": maxdd_r(rs, allt["exit_ts"]),
                                "strip_expR": float(strip_top(rs).mean())
                                if len(rs) > 20 else np.nan, **book_stats(rs)})
                    if fee == FEE_PRIMARY and core:
                        row["expR_nofund"] = float(r_net(allt, fee, funding=False).mean())
                        row["fund_bps"] = float(allt["fund"].mean() * 1e4)
                        row["expR_gross"] = float(r_net(allt, 0.0, funding=False).mean())
                        row["book_rpct"] = float(allt["r_pct"].mean())
                        rb = rng_for(name, tf, exit_mode, period, pool_name, "boot")
                        bi = rb.integers(0, n_tot, size=(N_BOOT, n_tot))
                        boot = rs[bi].mean(axis=1)
                        row["boot_lo"] = float(np.percentile(boot, 2.5))
                        row["boot_hi"] = float(np.percentile(boot, 97.5))
                        pos = {s: np.flatnonzero(np.concatenate(
                            [[s2] * counts[s2] for s2 in pool]) == s) for s in pool}
                        cb = []
                        for _ in range(N_BOOT // 4):
                            pick = rb.choice(np.array(pool), size=len(pool), replace=True)
                            cb.append(rs[np.concatenate([pos[p] for p in pick])].mean())
                        row["cboot_lo"] = float(np.percentile(cb, 2.5))
                        row["cboot_hi"] = float(np.percentile(cb, 97.5))
                    for kind in ("N1", "N2"):
                        sc = null_scores(nl[kind], fee)
                        if not sc:
                            continue
                        mu = float(np.nanmean(sc["exps"]))
                        row[f"{kind}_expR"] = mu
                        row[f"{kind}_p95"] = float(np.nanpercentile(sc["exps"], 95))
                        row[f"{kind}_lift"] = row["expR"] - mu
                        row[f"{kind}_pct"] = float(np.nanmean(sc["exps"] <= row["expR"]))
                        if fee == FEE_PRIMARY and core:
                            row[f"{kind}_hit"] = sc["hit"]
                            row[f"{kind}_payoff"] = sc["payoff"]
                            row[f"{kind}_hold"] = sc["hold"]
                            row[f"{kind}_bps"] = sc["bps"]
                            row[f"{kind}_strip_expR"] = sc["strip"]
                            row[f"{kind}_rpct"] = sc["rpct"]
                            row[f"{kind}_lift_lo"] = row["boot_lo"] - mu
                            row[f"{kind}_lift_hi"] = row["boot_hi"] - mu
                            row[f"{kind}_clift_lo"] = row["cboot_lo"] - mu
                            row[f"{kind}_clift_hi"] = row["cboot_hi"] - mu
                    rows.append(row)
        # ---- entry bracket (rule 7i), primary exit only
        if exit_mode == "E1":
            for em in ENTRIES:
                if em == ENTRY_PRIMARY:
                    continue
                bb = {s: book_trades(name, s, tf, exit_mode, em)[0] for s in syms}
                for period in CORE_PERIODS:
                    parts = [r_net(slice_period(bb[s], period), FEE_PRIMARY) for s in syms]
                    parts = [p for p in parts if len(p)]
                    if not parts:
                        continue
                    rs = np.concatenate(parts)
                    rows.append({"setup": name, "tf": tf, "exit": exit_mode, "pool": "ALL",
                                 "period": period, "fee_bps": FEE_PRIMARY, "funding": 1,
                                 "entry_variant": em, **book_stats(rs)})
        # ---- G2g Donchian redundancy (count-matched), primary exit only
        if exit_mode == "E1":
            full_n = sum(len(slice_period(books[s], "FULL")["gross"]) for s in syms)
            best, bestd = None, None
            for nd in DONCHIAN_DAYS:
                nb = nd * S.BARS_PER_DAY[tf]
                cnt = sum(len(slice_period(donchian_book(name, s, tf, exit_mode, nb),
                                           "FULL")["gross"]) for s in syms)
                if best is None or abs(cnt - full_n) < abs(best - full_n):
                    best, bestd = cnt, nb
            for period in CORE_PERIODS:
                dparts, dcnt = [], {}
                for s in syms:
                    db = slice_period(donchian_book(name, s, tf, exit_mode, bestd), period)
                    dcnt[s] = len(db["gross"])
                    if dcnt[s]:
                        dparts.append(db)
                if not dparts:
                    continue
                dall = {k: np.concatenate([d[k] for d in dparts]) for k in TRADE_KEYS}
                rs = r_net(dall, FEE_PRIMARY)
                draws = [null_raw(name, s, tf, exit_mode, period, "N2", dcnt[s], "donch")
                         for s in syms if dcnt[s] > 0]
                sc = null_scores([d for d in draws if d is not None], FEE_PRIMARY)
                mu = float(np.nanmean(sc["exps"])) if sc else np.nan
                rows.append({"setup": name, "tf": tf, "exit": exit_mode, "pool": "ALL",
                             "period": period, "fee_bps": FEE_PRIMARY, "funding": 1,
                             "entry_variant": "DONCHIAN", "donchian_n": bestd,
                             "match_full_book_n": full_n, "match_full_donch_n": best,
                             "N2_expR": mu, "N2_lift": (rs.mean() - mu) if sc else np.nan,
                             "hold_bars": float(dall["hold"].mean()), **book_stats(rs)})
    print(f"[cell] {name} {tf}: {len(rows)} rows in {time.time()-t0:.1f}s", flush=True)
    return rows


@lru_cache(maxsize=8192)
def _sym_years(sym: str, tf: str, period: str) -> float:
    f = feats(sym, tf)
    lo, hi = PERIODS[period]
    return float((f.warm & (f.ts >= ms(lo)) & (f.ts <= ms(hi, True))).sum()) / BARS_PER_YEAR[tf]


def main() -> None:
    combos = [(n, tf) for n, (_, tfs, _) in S.SETUP_SPEC.items() for tf in tfs]
    print(f"universe {len(universe())} symbols; {len(combos)} setup x tf combos", flush=True)
    rows: list[dict] = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for r in ex.map(cell_job, combos):
            rows += r
    pd.DataFrame(rows).to_csv(HERE / "results.csv", index=False)
    print(f"wrote results.csv rows={len(rows)}", flush=True)


if __name__ == "__main__":
    main()
