"""H-T1 — naked POC of a larger cycle as target (PREREG.md, sha in PREREG.sha256).

Two frames, one rule: F-D = 1D bars, quarterly POC (nested: monthly), 73-perp universe of
research/prism-2026-09; F-H = 1h bars, daily POC (nested: ISO week), 12 coins of prism-1h-2026-10.
Book = setup (≥2 reclaims of the last closed cycle's POC in 10 bars + 10-bar range break) with a
NAKED closed-cycle POC 2–8 ATR ahead as TP. Controls: N-dist (random bar, same SMA200 state, same
distance), N-touched (same setup, nearest TOUCHED POC 2–8 ATR as TP), N-setup (book bars, random
TP distance U[2, 8] ATR). NET = 5 bps/side + Binance funding."""
from __future__ import annotations

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent
DAY, HOUR = 86_400_000, 3_600_000
FEE, N_NULL, N_BOOT, SEED = 5.0, 200, 2000, 20261018
LOOKBACK, DIP_ATR, NEED_DIPS, SL_ATR, TP_ATR, TSTOP, DMIN, DMAX = 10, 0.25, 2, 0.35, 0.1, 60, 2.0, 8.0
MAJORS = ("BTC", "ETH", "SOL", "XRP")
FRAMES = {
    "F-D": {"tf": "1d", "ms": DAY, "step": 0.010, "cycles": ("quarter", "month"),
            "kl": RES / "prism-2026-09" / "scratch" / "klines",
            "fund": RES / "prism-2026-09" / "scratch" / "funding",
            "syms": [b for b, _ in json.loads((RES / "prism-2026-09" / "scratch" /
                                                "universe.json").read_text())]},
    "F-H": {"tf": "1h", "ms": HOUR, "step": 0.0025, "cycles": ("day", "week"),
            "kl": RES / "prism-1h-2026-10" / "scratch" / "klines",
            "fund": RES / "prism-1h-2026-10" / "scratch" / "funding",
            "syms": ["BTC", "ETH", "HYPE", "SOL", "XRP", "DOGE", "ADA", "SUI", "AVAX", "LINK",
                     "ENA", "ZEC"]},
}
PERIODS = {"FULL": ("2020-01-01", "2026-12-31"), "TRAIN": ("2020-01-01", "2023-12-31"),
           "TEST": ("2024-01-01", "2026-12-31")}


def ms(x: str, end: bool = False) -> int:
    return int(pd.Timestamp(x + (" 23:59:59" if end else ""), tz="UTC").timestamp() * 1000)


def rng_for(*parts) -> np.random.Generator:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return np.random.default_rng(SEED + int.from_bytes(h[:6], "big"))


# --------------------------------------------------------------------------- data
def cycle_ids(ts: np.ndarray, cycle: str) -> np.ndarray:
    dt = pd.to_datetime(ts, unit="ms", utc=True)
    if cycle == "quarter":
        return (dt.year * 4 + (dt.month - 1) // 3).to_numpy(np.int64)
    if cycle == "month":
        return (dt.year * 12 + dt.month).to_numpy(np.int64)
    if cycle == "day":
        return ts // DAY
    if cycle == "week":                          # Monday-start (1970-01-01 is a Thursday)
        return (ts // DAY + 3) // 7
    raise ValueError(cycle)


def atr(h, lo, c, n=14):
    pc = np.concatenate([[np.nan], c[:-1]])
    tr = np.nanmax(np.stack([h - lo, np.abs(h - pc), np.abs(lo - pc)]), axis=0)
    return pd.Series(tr).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy(float)


def load(frame: str, sym: str) -> dict:
    F = FRAMES[frame]
    df = pd.read_parquet(F["kl"] / f"{sym}_{F['tf']}.parquet").sort_values("ts") \
        .drop_duplicates("ts").reset_index(drop=True)
    d1 = pd.read_parquet(F["kl"] / f"{sym}_1d.parquet").sort_values("ts") \
        .drop_duplicates("ts").reset_index(drop=True)
    ts = df.ts.to_numpy(np.int64)
    o, h, lo, c, v = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    # SMA200 state of the last CLOSED daily bar as of bar t's close
    c1 = d1.close.to_numpy(float)
    sma = pd.Series(c1).rolling(200, min_periods=200).mean().to_numpy(float)
    pos = np.searchsorted(d1.ts.to_numpy(np.int64) + DAY, ts + F["ms"], side="right") - 1
    ok = pos >= 0
    up = np.full(len(ts), np.nan)
    up[ok] = np.where(np.isfinite(sma[pos[ok]]), (c1[pos[ok]] > sma[pos[ok]]).astype(float),
                      np.nan)
    fp = F["fund"] / f"{sym}.parquet"
    fcum = np.zeros(len(ts))
    if fp.exists():
        f = pd.read_parquet(fp).sort_values("ts")
        if len(f):
            cum = np.concatenate([[0.0], np.cumsum(f.rate.to_numpy(float))])
            fcum = cum[np.searchsorted(f.ts.to_numpy(np.int64), ts + F["ms"], side="right")]
    return {"ts": ts, "o": o, "h": h, "lo": lo, "c": c, "v": v, "atr": atr(h, lo, c),
            "up": up, "fcum": fcum, "n": len(ts)}


def cycle_pocs(d: dict, cycle: str, step: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per closed cycle: last bar index, POC, first touch index after close (n if never)."""
    cid = cycle_ids(d["ts"], cycle)
    brk = np.flatnonzero(np.diff(cid)) + 1
    starts = np.concatenate([[0], brk])
    ends = np.concatenate([brk, [d["n"]]]) - 1
    ends_l, pocs, touch = [], [], []
    h, lo, v = d["h"], d["lo"], d["v"]
    for s, e in zip(starts[:-1], ends[:-1]):     # the last cycle is still open
        kl = np.floor(np.log(lo[s:e + 1]) / step).astype(np.int64)
        kh = np.floor(np.log(h[s:e + 1]) / step).astype(np.int64)
        k0 = kl.min()
        prof = np.zeros(kh.max() - k0 + 1)
        for a, b, vol in zip(kl - k0, kh - k0, v[s:e + 1]):
            prof[a:b + 1] += vol / (b - a + 1)
        if prof.sum() <= 0:
            continue
        P = float(np.exp((k0 + prof.argmax() + 0.5) * step))
        j = e + 1
        t_idx = d["n"]
        while j < d["n"]:                         # chunked forward scan for the first touch
            k = min(j + 4096, d["n"])
            hit = np.flatnonzero((lo[j:k] <= P) & (h[j:k] >= P))
            if len(hit):
                t_idx = j + int(hit[0])
                break
            j = k
        ends_l.append(e)
        pocs.append(P)
        touch.append(t_idx)
    return np.array(ends_l, dtype=np.int64), np.array(pocs), np.array(touch, dtype=np.int64)


# --------------------------------------------------------------------------- events
def setup_bars(d: dict, ends: np.ndarray, pocs: np.ndarray, sgn: float) -> np.ndarray:
    """Bars where setup 1 + 2 hold (no target condition yet)."""
    n, c, h, lo, a = d["n"], d["c"], d["h"], d["lo"], d["atr"]
    # L = POC of the most recent cycle closed strictly before t (available at t > end)
    k = np.searchsorted(ends, np.arange(n), side="left") - 1
    L = np.where(k >= 0, pocs[np.maximum(k, 0)], np.nan)
    hh = pd.Series(h).rolling(LOOKBACK, min_periods=LOOKBACK).max().shift(1).to_numpy(float)
    ll = pd.Series(lo).rolling(LOOKBACK, min_periods=LOOKBACK).min().shift(1).to_numpy(float)
    out = np.zeros(n, dtype=bool)
    brk = (c > hh) if sgn > 0 else (c < ll)
    cand = np.flatnonzero(brk & np.isfinite(L) & np.isfinite(a) & (np.arange(n) >= 200))
    for t in cand:
        j0 = t - LOOKBACK + 1
        if sgn > 0:
            dips = (lo[j0:t + 1] < L[t] - DIP_ATR * a[t]) & (c[j0:t + 1] >= L[t])
        else:
            dips = (h[j0:t + 1] > L[t] + DIP_ATR * a[t]) & (c[j0:t + 1] <= L[t])
        out[t] = dips.sum() >= NEED_DIPS
    return out


def pick_target(d, t, ends, pocs, touch, sgn, naked: bool) -> float:
    m = ends < t
    if naked:
        m &= touch > t
    else:
        m &= touch <= t
    dist = sgn * (pocs[m] - d["c"][t]) / d["atr"][t]
    ok = (dist >= DMIN) & (dist <= DMAX)
    if not ok.any():
        return np.nan
    return float(pocs[m][ok][np.argmin(dist[ok])])


def dedupe(ts_idx: list[int]) -> list[int]:
    out, last = [], -10 ** 9
    for t in ts_idx:
        if t - last >= LOOKBACK:
            out.append(t)
            last = t
    return out


def simulate(d: dict, t: np.ndarray, tp: np.ndarray, sgn: float) -> dict:
    """Vectorised: entry close(t), stop range ∓ 0.35 ATR, TP, 60-bar time stop. Same-bar → stop."""
    t = np.asarray(t, dtype=np.int64)
    n = d["n"]
    lo10 = pd.Series(d["lo"]).rolling(LOOKBACK, min_periods=LOOKBACK).min().shift(1).to_numpy(float)
    hi10 = pd.Series(d["h"]).rolling(LOOKBACK, min_periods=LOOKBACK).max().shift(1).to_numpy(float)
    ent = d["c"][t]
    stop = lo10[t] - SL_ATR * d["atr"][t] if sgn > 0 else hi10[t] + SL_ATR * d["atr"][t]
    tgt = tp - sgn * TP_ATR * d["atr"][t]
    ex_px = np.full(len(t), np.nan)
    ex_i = np.full(len(t), -1, dtype=np.int64)
    hit = np.zeros(len(t), dtype=bool)
    live = (t + 1 < n) & np.isfinite(stop) & np.isfinite(tgt) & (sgn * (ent - stop) > 0) \
        & (sgn * (tgt - ent) > 0)
    for b in range(1, TSTOP + 1):
        j = np.minimum(t + b, n - 1)
        act = live & (ex_i < 0) & (t + b < n)
        if not act.any():
            break
        o, h, lo, c = d["o"][j], d["h"][j], d["lo"][j], d["c"][j]
        st = act & ((lo <= stop) if sgn > 0 else (h >= stop))
        px_st = np.minimum(stop, o) if sgn > 0 else np.maximum(stop, o)   # gap through stop
        ex_px[st], ex_i[st] = px_st[st], j[st]
        tg = act & ~st & ((h >= tgt) if sgn > 0 else (lo <= tgt))
        ex_px[tg], ex_i[tg], hit[tg] = tgt[tg], j[tg], True
        if b == TSTOP:
            ts_ = act & ~st & ~tg
            ex_px[ts_], ex_i[ts_] = c[ts_], j[ts_]
    done = ex_i >= 0
    risk = sgn * (ent - stop) / ent
    gross = sgn * (ex_px / ent - 1)
    fund = sgn * (d["fcum"][np.maximum(ex_i, 0)] - d["fcum"][t])
    r = np.where(done, (gross - 2 * FEE * 1e-4 - fund) / risk, np.nan)
    return {"r": r, "hit": np.where(done, hit, np.nan), "dist": sgn * (tgt - ent) / d["atr"][t]}


# --------------------------------------------------------------------------- per symbol
def sym_job(args) -> list[dict]:
    frame, sym = args
    F = FRAMES[frame]
    try:
        d = load(frame, sym)
    except FileNotFoundError:
        return []
    rows = []
    for ci, cycle in enumerate(F["cycles"]):
        ends, pocs, touch = cycle_pocs(d, cycle, F["step"])
        if len(ends) < 2:
            continue
        for side, sgn in (("LONG", 1.0), ("SHORT", -1.0)):
            sb = np.flatnonzero(setup_bars(d, ends, pocs, sgn))
            for kind, naked in (("book", True), ("touched", False)):
                evs, tps = [], []
                for t in sb:
                    P = pick_target(d, t, ends, pocs, touch, sgn, naked)
                    if np.isfinite(P):
                        evs.append(int(t))
                        tps.append(P)
                keep = set(dedupe(evs))
                tps = np.array([p for t, p in zip(evs, tps) if t in keep])
                evs = np.array([t for t in evs if t in keep], dtype=np.int64)
                if not len(evs):
                    continue
                res = simulate(d, evs, tps, sgn)
                for i, t in enumerate(evs):
                    row = {"frame": frame, "cycle": cycle, "primary": ci == 0, "side": side,
                           "sym": sym, "kind": kind, "ts": int(d["ts"][t]), "r": res["r"][i],
                           "hit": res["hit"][i], "dist": res["dist"][i]}
                    if kind == "book" and np.isfinite(res["r"][i]):
                        row.update(nulls(d, t, sgn, res["dist"][i] + TP_ATR,
                                         (frame, cycle, side, sym, t)))
                    rows.append(row)
    return rows


def nulls(d: dict, t: int, sgn: float, dpoc: float, key) -> dict:
    """N-dist: random bars in the same SMA200 state & period; pseudo-POC at the same ATR distance.
    N-setup: the book bar with a random POC distance U[2, 8] ATR."""
    out = {}
    per = "TRAIN" if d["ts"][t] <= ms(PERIODS["TRAIN"][1], True) else "TEST"
    lo_, hi_ = PERIODS[per]
    el = np.flatnonzero((d["up"] == d["up"][t]) & (d["ts"] >= ms(lo_)) & (d["ts"] <= ms(hi_, True))
                        & (np.arange(d["n"]) >= 200) & (np.arange(d["n"]) < d["n"] - 2)
                        & np.isfinite(d["atr"]))
    if len(el) >= 20:
        tt = rng_for("dist", *key).choice(el, N_NULL)
        rs = simulate(d, tt, d["c"][tt] + sgn * dpoc * d["atr"][tt], sgn)
        out["ndist_r"], out["ndist_hit"] = np.nanmean(rs["r"]), np.nanmean(rs["hit"])
    dd = rng_for("setup", *key).uniform(DMIN, DMAX, N_NULL)
    tt = np.full(N_NULL, t)
    rs = simulate(d, tt, d["c"][t] + sgn * dd * d["atr"][t], sgn)
    out["nsetup_r"], out["nsetup_hit"] = np.nanmean(rs["r"]), np.nanmean(rs["hit"])
    return out


# --------------------------------------------------------------------------- report
def boot_ci(x: np.ndarray, seed: int) -> tuple[float, float]:
    x = x[np.isfinite(x)]
    if len(x) < 5:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    m = rng.choice(x, (N_BOOT, len(x))).mean(axis=1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def boot_diff(a: np.ndarray, b: np.ndarray, seed: int) -> tuple[float, float]:
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) < 5 or len(b) < 5:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    m = rng.choice(a, (N_BOOT, len(a))).mean(1) - rng.choice(b, (N_BOOT, len(b))).mean(1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (frame, cycle, side), g in df.groupby(["frame", "cycle", "side"]):
        for pool, gs in (("ALL", g), ("MAJORS", g[g.sym.isin(MAJORS)])):
            for per, (lo_, hi_) in PERIODS.items():
                gp = gs[(gs.ts >= ms(lo_)) & (gs.ts <= ms(hi_, True))]
                b = gp[(gp.kind == "book") & gp.r.notna()]
                tch = gp[(gp.kind == "touched") & gp.r.notna()]
                row = {"frame": frame, "cycle": cycle, "primary": bool(g.primary.iloc[0]),
                       "side": side, "pool": pool, "period": per, "n": len(b),
                       "expR": b.r.mean(), "hit": b.hit.mean(),
                       "ndist_R": b.ndist_r.mean(), "nsetup_R": b.nsetup_r.mean(),
                       "ndist_hit": b.ndist_hit.mean(), "nsetup_hit": b.nsetup_hit.mean(),
                       "n_touched": len(tch), "touched_R": tch.r.mean(), "touched_hit": tch.hit.mean(),
                       "dist_med": b.dist.median(), "n_days": b.ts.floordiv(DAY).nunique()}
                seed = int(hashlib.sha256(f"{frame}{cycle}{side}{pool}{per}".encode()).hexdigest()[:8], 16)
                row["expR_lo"], row["expR_hi"] = boot_ci(b.r.to_numpy(), seed)
                row["lift_dist"] = row["expR"] - row["ndist_R"]
                row["lift_dist_lo"], row["lift_dist_hi"] = boot_ci((b.r - b.ndist_r).to_numpy(), seed + 1)
                row["lift_setup"] = row["expR"] - row["nsetup_R"]
                row["lift_setup_lo"], row["lift_setup_hi"] = boot_ci((b.r - b.nsetup_r).to_numpy(), seed + 2)
                row["lift_touch"] = row["expR"] - row["touched_R"]
                row["lift_touch_lo"], row["lift_touch_hi"] = boot_diff(b.r.to_numpy(), tch.r.to_numpy(), seed + 3)
                out.append(row)
    return pd.DataFrame(out)


def verdict(s: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (frame, cycle, side), g in s[s.pool == "ALL"].groupby(["frame", "cycle", "side"]):
        f, tr, te = (g[g.period == p].iloc[0] for p in ("FULL", "TRAIN", "TEST"))
        kill = (not f.lift_dist > 0) or (not f.expR > 0)
        ok = (tr.expR > 0) and (te.expR > 0) and (f.lift_dist_lo > 0) and (f.lift_touch > 0) \
            and (f.n >= 30)
        rows.append({"frame": frame, "cycle": cycle, "primary": bool(f.primary), "side": side,
                     "n": int(f.n), "verdict": "KILL" if kill else ("PASS" if ok else "INCONCLUSIVE")})
    return pd.DataFrame(rows)


def main() -> None:
    jobs = [(fr, s) for fr, F in FRAMES.items() for s in F["syms"]]
    rows = []
    with ProcessPoolExecutor(max_workers=8) as pool:
        for r in pool.map(sym_job, jobs):
            rows += r
    df = pd.DataFrame(rows)
    (HERE / "scratch").mkdir(exist_ok=True)
    df.to_parquet(HERE / "scratch" / "events.parquet", index=False)
    s = summarize(df)
    s.to_csv(HERE / "results.csv", index=False)
    v = verdict(s)
    v.to_csv(HERE / "verdict.csv", index=False)
    print(v.to_string(index=False))


if __name__ == "__main__":
    main()
