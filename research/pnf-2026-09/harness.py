"""Tier-1 harness for campaign `pnf-2026-09` — Point & Figure.

Runs exactly what `PREREG.md` (sha256 in PREREG.sha256) froze: looks L1-L4 as trade books on
BTC/ETH/SOL/XRP 1h+4h, look L5 as a long/flat overlay on BTC/ETH 1d+4h, the matched
random-entry null (C1), the trade-count-matched Donchian redundancy control (C2), the SMA200
head-to-head (C3), the crash-strip read against a crash-stripped null (C4) and the phase
breakdown (C5).

GROSS = zero fees, zero funding. NET = 5 bps/side taker + funding. Both everywhere.
No network: reads only the parquet cache written by `fetch_data.py` and `data_store/funding`.
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "alpha-lab"))

from hlbot.signals.pnf import (  # noqa: E402
    LOOK_L1, LOOK_L2, LOOK_L3, LOOK_L4, box_sizes, build_pnf, horizontal_count,
    horizontal_count_prereg,
)

LONG, SHORT = "LONG", "SHORT"
CACHE = HERE / "scratch" / "klines"
STORE = ROOT / "data_store"

SYMBOLS = ("BTC", "ETH", "SOL", "XRP")
PAIRS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT", "XRP": "XRPUSDT"}
TFS_SIGNAL = ("1h", "4h")
TFS_OVERLAY = ("1d", "4h")
OVERLAY_SYMS = ("BTC", "ETH")
LOOKS = (LOOK_L1, LOOK_L2, LOOK_L3, LOOK_L4)

BOX_GRID = (("atr", 0.5), ("atr", 1.0), ("atr", 2.0), ("pct", 0.01), ("pct", 0.02))
BOX_PRIMARY = ("atr", 1.0)
REVS = (3, 2)
SOURCES = ("close", "hl")
REV_PRIMARY, SRC_PRIMARY = 3, "close"

FEE = 5.0e-4            # taker, per side, majors <= $10k clip (PREREG 6)
FEE_MAKER = 1.5e-4
TIME_STOP = 96
TRAIN = ("2020-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-31")
BARS_PER_YEAR = {"1h": 24 * 365, "4h": 6 * 365, "1d": 365}
N_NULL = 200
DONCHIAN_N = (10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300)
SEED = 20260908


# --------------------------------------------------------------------------- data
@lru_cache(maxsize=64)
def load(sym: str, tf: str) -> pd.DataFrame:
    df = pd.read_parquet(CACHE / f"{sym}_{tf}.parquet")
    return df.sort_values("ts").reset_index(drop=True)


@lru_cache(maxsize=16)
def funding_frame(sym: str) -> pd.DataFrame:
    """HL 8h funding where it exists; earlier = Binance x2 (BTC/ETH) or the coin's HL median."""
    hl_dir = STORE / "funding" / "hyperliquid" / sym
    hl = pd.concat([pd.read_parquet(p) for p in sorted(hl_dir.glob("*.parquet"))],
                   ignore_index=True) if hl_dir.exists() else pd.DataFrame(columns=["ts", "rate"])
    hl = hl.sort_values("ts").drop_duplicates("ts")
    bn_dir = STORE / "funding" / "binance" / PAIRS[sym]
    if bn_dir.exists():
        bn = pd.concat([pd.read_parquet(p) for p in sorted(bn_dir.glob("*.parquet"))],
                       ignore_index=True).sort_values("ts").drop_duplicates("ts")
        bn["rate"] = bn["rate"] * 2.0                       # HL/Binance ratio (PREREG 6)
    else:
        bn = pd.DataFrame(columns=["ts", "rate"])
    first_hl = int(hl["ts"].min()) if len(hl) else None
    parts = []
    if first_hl is not None and len(bn):
        parts.append(bn[bn["ts"] < first_hl])
    elif len(bn):
        parts.append(bn)
    if len(hl):
        parts.append(hl)
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ts", "rate"])
    out = out.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    if first_hl is not None and not len(bn):
        # no Binance history (SOL/XRP): back-fill the pre-HL era with the coin's HL median
        med = float(hl["rate"].median())
        start = int(pd.Timestamp("2020-01-01", tz="UTC").timestamp() * 1000)
        stamps = np.arange(start, first_hl, 8 * 3600 * 1000)
        pre = pd.DataFrame({"ts": stamps, "rate": med})
        out = pd.concat([pre, out], ignore_index=True).sort_values("ts").reset_index(drop=True)
    return out


def funding_cum(fund: pd.DataFrame, ts: np.ndarray) -> np.ndarray:
    """Cumulative funding paid by a LONG up to each bar ts (step function, causal)."""
    if not len(fund):
        return np.zeros(len(ts))
    f_ts = fund["ts"].to_numpy()
    f_cum = np.concatenate([[0.0], np.cumsum(fund["rate"].to_numpy())])
    idx = np.searchsorted(f_ts, ts, side="right")
    return f_cum[idx]


# --------------------------------------------------------------------------- book
@dataclass
class Trade:
    entry_i: int
    exit_i: int
    side: str
    entry_px: float
    exit_px: float
    entry_ts: int
    exit_ts: int
    gross: float
    fund: float
    reason: str

    @property
    def hold(self) -> int:
        return self.exit_i - self.entry_i


def run_book(o: np.ndarray, h: np.ndarray, lo: np.ndarray, ts: np.ndarray, fcum: np.ndarray,
             evs: list[tuple[int, str, float, float]], *, mode: str = "opposing",
             time_stop: int = TIME_STOP) -> list[Trade]:
    """One position at a time; same-side repeats ignored; an opposing signal closes+reverses.

    ``evs`` = (execution bar, side, sl, tp) sorted by bar, one per bar. ``mode``: ``opposing``
    (classic P&F exit), ``sltp`` / ``objective`` (intrabar SL/TP, SL checked first).
    """
    n, m, out, k = len(o), len(evs), [], 0
    while k < m:
        j, side, sl, tp = evs[k]
        if j >= n - 1:
            break
        nxt = k + 1
        while nxt < m and evs[nxt][1] == side:
            nxt += 1
        opp = evs[nxt][0] if nxt < m else n
        hard = min(j + time_stop, n - 1)
        limit = min(opp, hard, n - 1)
        exit_i, exit_px = limit, None
        reason = "opposing" if opp <= hard else "time"
        if mode != "opposing" and (sl == sl or tp == tp):     # noqa: PLR0124 — NaN check
            for b in range(j + 1, limit + 1):
                if side == LONG:
                    if sl == sl and lo[b] <= sl:              # noqa: PLR0124
                        exit_i, exit_px, reason = b, sl, "sl"
                        break
                    if tp == tp and h[b] >= tp:               # noqa: PLR0124
                        exit_i, exit_px, reason = b, tp, "tp"
                        break
                else:
                    if sl == sl and h[b] >= sl:               # noqa: PLR0124
                        exit_i, exit_px, reason = b, sl, "sl"
                        break
                    if tp == tp and lo[b] <= tp:              # noqa: PLR0124
                        exit_i, exit_px, reason = b, tp, "tp"
                        break
        epx = float(o[j])
        xpx = float(exit_px) if exit_px is not None else float(o[exit_i])
        sgn = 1.0 if side == LONG else -1.0
        gross = sgn * (xpx / epx - 1.0)
        fund = sgn * float(fcum[exit_i] - fcum[j])
        out.append(Trade(j, exit_i, side, epx, xpx, int(ts[j]), int(ts[exit_i]), gross, fund,
                         reason))
        k2 = k + 1
        while k2 < m and evs[k2][0] < exit_i:
            k2 += 1
        k = k2
    return out


def metrics(trades: list[Trade], *, fee: float = FEE, tf: str = "1h",
            label: str = "") -> dict:
    if not trades:
        return {"label": label, "n": 0}
    g = np.array([t.gross for t in trades])
    net = g - 2 * fee - np.array([t.fund for t in trades])
    span_days = max((trades[-1].exit_ts - trades[0].entry_ts) / 86_400_000, 1.0)

    def pf(x):
        up, dn = x[x > 0].sum(), -x[x < 0].sum()
        return float(up / dn) if dn > 0 else float("inf") if up > 0 else float("nan")

    # a 1x-notional SHORT can lose >100% if price more than doubles; clip at -99% (= wiped)
    # so the equity curve stays positive, and count how often it binds.
    n_ruin = int((net <= -0.99).sum())
    eq = np.cumprod(1.0 + np.maximum(net, -0.99))
    dd = float((eq / np.maximum.accumulate(eq) - 1.0).min())
    tot = float(eq[-1])
    with np.errstate(over="ignore", invalid="ignore"):
        ann = float(np.expm1(np.log(tot) * (365.0 / span_days))) if tot > 0 else -1.0
    if not np.isfinite(ann) or span_days < 90:
        ann = float("nan")      # < 3 months of book life: annualising is meaningless
    return {
        "label": label, "n": len(trades), "win": float((g > 0).mean()),
        "gross_pf": pf(g), "net_pf": pf(net),
        "gross_bps": float(g.mean() * 1e4), "net_bps": float(net.mean() * 1e4),
        "net_ann": float(ann), "net_dd": dd, "hold": float(np.mean([t.hold for t in trades])),
        "trades_yr": float(len(trades) / (span_days / 365.0)),
        "fund_bps": float(np.mean([t.fund for t in trades]) * 1e4),
        "long_frac": float(np.mean([t.side == LONG for t in trades])),
        "exit_time": float(np.mean([t.reason == "time" for t in trades])),
        "exit_opp": float(np.mean([t.reason == "opposing" for t in trades])),
        "exit_sl": float(np.mean([t.reason == "sl" for t in trades])),
        "exit_tp": float(np.mean([t.reason == "tp" for t in trades])),
        "n_ruin": n_ruin,
    }


def slice_trades(trades: list[Trade], lo: str, hi: str) -> list[Trade]:
    a = int(pd.Timestamp(lo, tz="UTC").timestamp() * 1000)
    b = int(pd.Timestamp(hi + " 23:59:59", tz="UTC").timestamp() * 1000)
    return [t for t in trades if a <= t.entry_ts <= b]


# --------------------------------------------------------------------------- signals
def pnf_events(chart, look: str, o: np.ndarray, box_at, mode: str) -> list[tuple]:
    """Execution events (bar+1) for one look; sl/tp per exit mode."""
    evs, seen = [], set()
    for s in chart.signals:
        if s.look != look:
            continue
        j = s.i + 1
        if j in seen:
            continue
        seen.add(j)
        sl = tp = float("nan")
        if mode in ("sltp", "objective"):
            px = float(o[j]) if j < len(o) else float("nan")
            # An objective that is already on the wrong side of the fill is NOT a target —
            # it would exit on the entry bar. Fall back to 2R (DISCLOSURES D11).
            obj_ok = (mode == "objective" and s.objective == s.objective
                      and ((s.side == LONG and s.objective > px)
                           or (s.side == SHORT and s.objective < px)))
            if s.side == LONG:
                sl = s.level - s.box
                r = px - sl
                tp = s.objective if obj_ok else px + 2.0 * r
            else:
                sl = s.level + s.box
                r = sl - px
                tp = s.objective if obj_ok else px - 2.0 * r
            if not (r > 0):
                continue
        evs.append((j, s.side, sl, tp))
    evs.sort()
    return evs


def donchian_events(df: pd.DataFrame, n: int) -> list[tuple]:
    hi = df["high"].rolling(n).max().shift(1).to_numpy()
    lo = df["low"].rolling(n).min().shift(1).to_numpy()
    c = df["close"].to_numpy()
    up = np.where(c > hi)[0]
    dn = np.where(c < lo)[0]
    evs = [(int(i) + 1, LONG, float("nan"), float("nan")) for i in up]
    evs += [(int(i) + 1, SHORT, float("nan"), float("nan")) for i in dn]
    evs.sort()
    out, seen = [], set()
    for e in evs:
        if e[0] in seen:
            continue
        seen.add(e[0])
        out.append(e)
    return out


# --------------------------------------------------------------------------- null (C1)
def null_book(o: np.ndarray, ts: np.ndarray, fcum: np.ndarray, holds: np.ndarray,
              sides: np.ndarray, lo_i: int, hi_i: int, rng: np.random.Generator) -> np.ndarray:
    """Matched random-entry draw: same n, same side mix, holding periods from the real book."""
    n = len(holds)
    js = rng.integers(lo_i, hi_i, size=n)
    hs = rng.choice(holds, size=n, replace=True)
    xs = np.minimum(js + hs, len(o) - 1)
    sg = np.where(sides == 1, 1.0, -1.0)
    gross = sg * (o[xs] / o[js] - 1.0)
    fund = sg * (fcum[xs] - fcum[js])
    return np.stack([gross, fund])


# --------------------------------------------------------------------------- overlay (L5)
def overlay_stats(close: np.ndarray, pos: np.ndarray, fcum: np.ndarray, tf: str,
                  *, fee: float = FEE, funding: bool = True) -> dict:
    """Long/flat book: decide at bar close, apply to the NEXT bar's return. Cost on switches."""
    p = np.concatenate([[0.0], pos[:-1]])                 # shift-1 (no look-ahead)
    r = np.concatenate([[0.0], close[1:] / close[:-1] - 1.0])
    fr = np.concatenate([[0.0], np.diff(fcum)])
    sw = np.abs(np.diff(np.concatenate([[0.0], p])))
    net = p * r - sw * fee - (p * fr if funding else 0.0)
    eq = np.cumprod(1.0 + net)
    per_yr = BARS_PER_YEAR[tf]
    yrs = max(len(net) / per_yr, 1e-9)
    ann = float(eq[-1] ** (1.0 / yrs) - 1.0) if eq[-1] > 0 else -1.0
    sd = float(net.std())
    return {"ann": ann, "sharpe": float(net.mean() / sd * np.sqrt(per_yr)) if sd > 0 else 0.0,
            "dd": float((eq / np.maximum.accumulate(eq) - 1.0).min()),
            "switches": int((sw > 0).sum()), "in_mkt": float((p > 0).mean()),
            "cost_paid": float(sw.sum() * fee), "total": float(eq[-1])}


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    if a.std() <= 0 or b.std() <= 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def sma_pos(close: np.ndarray, n: int = 200) -> np.ndarray:
    s = pd.Series(close).rolling(n, min_periods=n).mean().to_numpy()
    return np.where(np.isnan(s), 0.0, (close > s).astype(float))


# --------------------------------------------------------------------------- per-cell job
def chart_job(args: tuple) -> dict:
    """One (symbol, tf, box, rev, source) chart -> every look x every exit mode."""
    sym, tf, box_mode, box_k, rev, src = args
    df = load(sym, tf)
    o = df["open"].to_numpy(float)
    h = df["high"].to_numpy(float)
    lo = df["low"].to_numpy(float)
    ts = df["ts"].to_numpy("int64")
    fcum = funding_cum(funding_frame(sym), ts)
    bx = box_sizes(df, mode=box_mode, k=box_k, pct=box_k)
    chart = build_pnf(df, bx, reversal=rev, source=src)
    l1 = [s for s in chart.signals if s.look == LOOK_L1]
    hc_classic = sum(1 for s in l1
                     if horizontal_count(chart.columns, s.col_index, s.side, rev) ==
                     horizontal_count(chart.columns, s.col_index, s.side, rev))
    hc_prereg = sum(1 for s in l1
                    if horizontal_count_prereg(chart.columns, s.col_index, s.side, rev) ==
                    horizontal_count_prereg(chart.columns, s.col_index, s.side, rev))
    out = {"key": args, "n_cols": len(chart.columns), "n_sig": len(chart.signals),
           "n_l1": len(l1), "hc_classic": hc_classic, "hc_prereg": hc_prereg,
           "cells": [], "trades": {}}
    for look in LOOKS:
        for mode in ("opposing", "sltp", "objective"):
            evs = pnf_events(chart, look, o, bx, mode)
            tr = run_book(o, h, lo, ts, fcum, evs, mode=mode)
            out["trades"][(look, mode)] = [
                (t.entry_i, t.exit_i, t.side, t.gross, t.fund, t.entry_ts, t.hold) for t in tr]
            out.setdefault("reasons", {})[(look, mode)] = [t.reason for t in tr]
            for half, (a, b) in (("TRAIN", TRAIN), ("TEST", TEST), ("FULL", ("2020-01-01",
                                                                            "2026-08-31"))):
                m = metrics(slice_trades(tr, a, b), tf=tf,
                            label=f"{sym}|{tf}|{look}|{mode}|{half}")
                m.update(symbol=sym, tf=tf, look=look, exit=mode, half=half,
                         box=f"{box_mode}{box_k}", rev=rev, src=src)
                out["cells"].append(m)
    return out


def overlay_job(args: tuple) -> dict:
    sym, tf, box_mode, box_k, rev, src = args
    df = load(sym, tf)
    close = df["close"].to_numpy(float)
    ts = df["ts"].to_numpy("int64")
    fcum = funding_cum(funding_frame(sym), ts)
    bx = box_sizes(df, mode=box_mode, k=box_k, pct=box_k)
    chart = build_pnf(df, bx, reversal=rev, source=src)
    chart_g = build_pnf(df, bx, reversal=rev, source=src, line_scale="geom")
    pnf_p = np.array(chart.line_pos())
    geo_p = np.array(chart_g.line_pos())
    sma_p = sma_pos(close)
    hold_p = np.ones(len(close))
    idx = pd.to_datetime(ts, unit="ms", utc=True)
    halves = {"FULL": np.ones(len(close), bool),
              "TRAIN": np.asarray(idx <= pd.Timestamp(TRAIN[1] + " 23:59:59", tz="UTC")),
              "TEST": np.asarray(idx >= pd.Timestamp(TEST[0], tz="UTC"))}
    rows = []
    for half, mask in halves.items():
        c, f = close[mask], fcum[mask] - fcum[mask][0]
        books = {"pnf": pnf_p[mask], "pnf_geom": geo_p[mask], "sma200": sma_p[mask],
                 "hold": hold_p[mask], "both": np.minimum(pnf_p[mask], sma_p[mask]),
                 "avg": 0.5 * (pnf_p[mask] + sma_p[mask]),
                 "geom_both": np.minimum(geo_p[mask], sma_p[mask])}
        for name, p in books.items():
            for fund in (True, False):
                st = overlay_stats(c, p, f, tf, funding=fund)
                st.update(symbol=sym, tf=tf, book=name, half=half, funding=fund,
                          box=f"{box_mode}{box_k}", rev=rev, src=src,
                          corr_sma=_corr(pnf_p[mask], sma_p[mask]),
                          corr_geom_sma=_corr(geo_p[mask], sma_p[mask]))
                rows.append(st)
    return {"key": args, "rows": rows}




# --------------------------------------------------------------------------- stage 2
@lru_cache(maxsize=64)
def _arrays(sym: str, tf: str):
    df = load(sym, tf)
    ts = df["ts"].to_numpy("int64")
    return (df, df["open"].to_numpy(float), df["high"].to_numpy(float),
            df["low"].to_numpy(float), ts, funding_cum(funding_frame(sym), ts))


def _pool_metrics(rows: list[tuple], tf: str, label: str) -> dict:
    """rows = (entry_i, exit_i, side, gross, fund, entry_ts, hold) tuples across symbols."""
    if not rows:
        return {"label": label, "n": 0}
    tr = [Trade(r[0], r[1], r[2], 1.0, 1.0, r[5], r[5], r[3], r[4], "") for r in rows]
    return metrics(tr, tf=tf, label=label)


def _in_half(ts: int, half: str) -> bool:
    a, b = TRAIN if half == "TRAIN" else TEST
    return int(pd.Timestamp(a, tz="UTC").timestamp() * 1000) <= ts <= \
        int(pd.Timestamp(b + " 23:59:59", tz="UTC").timestamp() * 1000)


def null_control(cell_trades: dict, tf: str, half: str, rng: np.random.Generator) -> dict:
    """C1: 200 matched random-entry draws, pooled across symbols exactly like the book."""
    per_sym = {}
    for sym, rows in cell_trades.items():
        rows = [r for r in rows if _in_half(r[5], half)]
        if not rows:
            continue
        per_sym[sym] = rows
    if not per_sym:
        return {}
    draws_pf, draws_bps = [], []
    strip_bps = []
    cache = {s: _arrays(s, tf) for s in per_sym}
    for _ in range(N_NULL):
        g_all, n_all = [], []
        for sym, rows in per_sym.items():
            _, o, _, _, ts, fcum = cache[sym]
            holds = np.array([max(1, r[6]) for r in rows])
            sides = np.array([1 if r[2] == LONG else 0 for r in rows])
            lo_i = int(np.searchsorted(ts, int(pd.Timestamp(
                (TRAIN if half == "TRAIN" else TEST)[0], tz="UTC").timestamp() * 1000)))
            hi_i = len(o) - int(holds.max()) - 2
            if hi_i <= lo_i + 1:
                continue
            gross, fund = null_book(o, ts, fcum, holds, sides, lo_i, hi_i, rng)
            g_all.append(gross)
            n_all.append(gross - 2 * FEE - fund)
        if not g_all:
            continue
        g = np.concatenate(g_all)
        up, dn = g[g > 0].sum(), -g[g < 0].sum()
        draws_pf.append(float(up / dn) if dn > 0 else np.nan)
        draws_bps.append(float(g.mean() * 1e4))
        k = max(1, int(round(0.05 * len(g))))
        strip_bps.append(float(np.sort(g)[:-k].mean() * 1e4))
    return {"null_pf_med": float(np.nanmedian(draws_pf)),
            "null_pf_p95": float(np.nanpercentile(draws_pf, 95)),
            "null_bps_med": float(np.median(draws_bps)),
            "null_bps_p95": float(np.percentile(draws_bps, 95)),
            "null_strip_bps_med": float(np.median(strip_bps)),
            "null_draws": len(draws_pf)}


@lru_cache(maxsize=4096)
def _donchian_trades(sym: str, tf: str, n: int, half: str) -> tuple:
    _, o, h, lo, ts, fcum = _arrays(sym, tf)
    evs = donchian_events(load(sym, tf), n)
    tr = run_book(o, h, lo, ts, fcum, evs, mode="opposing")
    return tuple(t for t in tr if _in_half(t.entry_ts, half))


def donchian_control(cell_trades: dict, tf: str, half: str) -> dict:
    """C2/G2(g): Donchian breakout with N matched to the P&F trade count, per symbol."""
    pooled, chosen, overlaps = [], {}, []
    for sym, rows in cell_trades.items():
        rows_h = [r for r in rows if _in_half(r[5], half)]
        target = len(rows_h)
        if target == 0:
            continue
        best, best_gap, best_tr = None, None, None
        for n in DONCHIAN_N:
            tr_h = _donchian_trades(sym, tf, n, half)
            gap = abs(len(tr_h) - target)
            if best_gap is None or gap < best_gap:
                best, best_gap, best_tr = n, gap, tr_h
        chosen[sym] = {"N": best, "n": len(best_tr), "n_pnf": target}
        pooled += [(t.entry_i, t.exit_i, t.side, t.gross, t.fund, t.entry_ts, t.hold)
                   for t in best_tr]
        d_long = {t.entry_i for t in best_tr if t.side == LONG}
        d_short = {t.entry_i for t in best_tr if t.side == SHORT}
        for r in rows_h:
            pool = d_long if r[2] == LONG else d_short
            overlaps.append(any((r[0] + d) in pool for d in (-2, -1, 0, 1, 2)))
    m = _pool_metrics(pooled, tf, "donchian")
    m["overlap"] = float(np.mean(overlaps)) if overlaps else float("nan")
    m["chosen"] = chosen
    return m


def crash_strip(rows: list[tuple]) -> float:
    """C4: drop the top 5% of trades by gross pnl; return mean gross bps of the remainder."""
    if len(rows) < 20:
        return float("nan")
    g = np.sort(np.array([r[3] for r in rows]))
    k = max(1, int(round(0.05 * len(g))))
    return float(g[:-k].mean() * 1e4)


def stage2() -> None:
    import pickle
    with open(HERE / "scratch" / "trades.pkl", "rb") as fh:
        trades = pickle.load(fh)
    rng = np.random.default_rng(SEED)
    rows_out, bars = [], []
    for tf in TFS_SIGNAL:
        for bm, bk in BOX_GRID:
            if bm != "atr":
                continue                                  # bar cells = ATR boxes (PREREG 7.2)
            for look in LOOKS:
                cell = {s: trades[(s, tf, bm, bk, REV_PRIMARY, SRC_PRIMARY)][(look, "opposing")]
                        for s in SYMBOLS}
                for half in ("TRAIN", "TEST"):
                    pooled = [r for s in SYMBOLS for r in cell[s] if _in_half(r[5], half)]
                    m = _pool_metrics(pooled, tf, f"POOL|{tf}|{look}|{half}|atr{bk}")
                    m.update(tf=tf, look=look, half=half, box=f"atr{bk}", scope="pooled")
                    per_sym = {}
                    for s in SYMBOLS:
                        rs = [r for r in cell[s] if _in_half(r[5], half)]
                        ms = _pool_metrics(rs, tf, f"{s}|{tf}|{look}|{half}")
                        per_sym[s] = {"n": ms.get("n", 0), "net_bps": ms.get("net_bps", np.nan),
                                      "gross_bps": ms.get("gross_bps", np.nan)}
                    m["per_symbol"] = per_sym
                    ok = [v for v in per_sym.values() if v["n"] >= 30]
                    pos = sum(1 for v in ok if v["net_bps"] > 0)
                    m["xsym_n_ok"] = len(ok)
                    m["xsym_same_sign"] = max(pos, len(ok) - pos)
                    m["strip_bps"] = crash_strip(pooled)
                    if half == "TEST":
                        m.update(null_control(cell, tf, half, rng))
                        d = donchian_control(cell, tf, half)
                        m["don_gross_bps"] = d.get("gross_bps", np.nan)
                        m["don_net_bps"] = d.get("net_bps", np.nan)
                        m["don_gross_pf"] = d.get("gross_pf", np.nan)
                        m["don_n"] = d.get("n", 0)
                        m["don_overlap"] = d.get("overlap", np.nan)
                        m["don_chosen"] = json.dumps(d.get("chosen", {}))
                        gb = m.get("gross_bps", np.nan)
                        m["redundancy"] = (m["don_gross_bps"] / gb) if (gb == gb and gb > 0) \
                            else float("nan")
                        m["lift_pf"] = (m["gross_pf"] / m["null_pf_med"]) \
                            if m.get("null_pf_med") else float("nan")
                    rows_out.append(m)
                    bars.append(m)
    df = pd.DataFrame(rows_out)
    df.to_csv(HERE / "scratch" / "bar_cells.csv", index=False)
    print(f"stage2 bar cells: {len(df)}", flush=True)


# --------------------------------------------------------------------------- main
def main() -> None:
    print("== pnf-2026-09 harness ==", flush=True)
    jobs = [(s, tf, bm, bk, rv, sc) for s in SYMBOLS for tf in TFS_SIGNAL
            for (bm, bk) in BOX_GRID for rv in REVS for sc in SOURCES]
    print(f"chart jobs: {len(jobs)}", flush=True)
    results = []
    with ProcessPoolExecutor(max_workers=11) as ex:
        for i, r in enumerate(ex.map(chart_job, jobs), 1):
            results.append(r)
            if i % 20 == 0:
                print(f"  chart {i}/{len(jobs)}", flush=True)
    cells = pd.DataFrame([c for r in results for c in r["cells"]])
    cells.to_csv(HERE / "scratch" / "cells_raw.csv", index=False)
    print(f"cells: {len(cells)}", flush=True)

    ojobs = [(s, tf, bm, bk, rv, sc) for s in OVERLAY_SYMS for tf in TFS_OVERLAY
             for (bm, bk) in BOX_GRID for rv in REVS for sc in SOURCES]
    print(f"overlay jobs: {len(ojobs)}", flush=True)
    orows = []
    with ProcessPoolExecutor(max_workers=11) as ex:
        for r in ex.map(overlay_job, ojobs):
            orows += r["rows"]
    over = pd.DataFrame(orows)
    over.to_csv(HERE / "scratch" / "overlay_raw.csv", index=False)
    print(f"overlay rows: {len(over)}", flush=True)
    (HERE / "scratch" / "chart_meta.json").write_text(json.dumps(
        [{"key": list(r["key"]), "n_cols": r["n_cols"], "n_sig": r["n_sig"],
          "n_l1": r["n_l1"], "hc_classic": r["hc_classic"], "hc_prereg": r["hc_prereg"]}
         for r in results],
        indent=1))
    import pickle
    with open(HERE / "scratch" / "trades.pkl", "wb") as fh:
        pickle.dump({r["key"]: r["trades"] for r in results}, fh)
    print("stage-1 done", flush=True)
    stage2()
    print("stage-2 done", flush=True)


if __name__ == "__main__":
    main()
