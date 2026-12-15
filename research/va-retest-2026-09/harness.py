"""Tier-1 harness for campaign `va-retest-2026-09` (PREREG.md, sha in PREREG.sha256).

Setup = impulse → value-area retest → acceptance (hlbot/signals/va_retest.py), scored as LONG and
SHORT trade books on 73 Binance USDⓈ-M perps against two matched random-entry nulls (N1 any bar,
N2 same SMA200 state) under IDENTICAL levels, exits, trade counts and costs. Exits E1-E5 are run on
the same entries so the payoff can be attributed to entry or exit (PREREG §3). GROSS = zero fee /
zero funding; NET = 5 bps/side taker + Binance funding.

No network: reads only `scratch/klines` (symlink) and `scratch/klines_ext` (faithfulness).
Writes `results.csv`, `verdict.json`, `scratch/trades/*.parquet`; prints everything to stdout.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import va_retest as C  # noqa: E402
from va_retest import LONG, SHORT, VR  # noqa: E402

sys.path.insert(0, str(C.ROOT))
from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = HERE / "scratch"
TRADEDIR = OUT / "trades"
PERIODS = {"TRAIN": ("2020-01-01", "2023-12-31"), "TEST": ("2024-01-01", "2026-08-31"),
           "FULL": ("2020-01-01", "2026-08-31")}
CORE = ("TRAIN", "TEST", "FULL")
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
EXTRA = tuple(k for k in PERIODS if k not in CORE)
EXITS = ("E1", "E2", "E3", "E4", "E5")
EXIT_PRIMARY = "E1"
TRAIL_K, ARM_R, FIXED_TP_R = 3.0, 1.0, 2.0
FEES = (0.0, 1.5, 5.0, 10.0, 16.4)
FEE = 5.0
ENTRIES = ("next_open", "sig_close", "next_close")
ENTRY = "next_open"
N_NULL, N_BOOT, SEED = 200, 2000, 20260919
KEYS = ("gross", "fund", "r_pct", "hold", "reason", "entry_ts", "exit_ts", "sig_i", "mfe_r")
REASONS = {0: "stop", 1: "tp1", 2: "tp2_delta", 3: "weekly_inval", 4: "time", 5: "eos"}
BARS_PER_YEAR = {"1d": 365.0, "4h": 6 * 365.0}
CELLS = [(look, side, "base") for look in ("L1", "L2", "L3") for side in (LONG, SHORT)]
CELLS += [("L1", side, alt) for alt in VR.PARAM_ALTS for side in (LONG, SHORT)]


def ms(x: str, end: bool = False) -> int:
    return int(pd.Timestamp(x + (" 23:59:59" if end else ""), tz="UTC").timestamp() * 1000)


def rng_for(*parts) -> np.random.Generator:
    h = hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()
    return np.random.default_rng(SEED + int.from_bytes(h[:6], "big"))


# --------------------------------------------------------------------------- exit engine
def run_exit(f: VR.Feats, fcum: np.ndarray, sig_i: np.ndarray, side: str, mode: str,
             entry_mode: str = ENTRY) -> dict:
    """Vectorised exits for entries at ``sig_i`` (signal bars; entry = next bar). SHORT runs the
    LONG logic on negated prices. Returns arrays the SAME length as ``sig_i`` (NaN = not
    takeable). One function for setup and nulls — the point of the design."""
    sig_i = np.asarray(sig_i, dtype=int)
    n = len(sig_i)
    out = {k: np.full(n, np.nan) for k in ("gross", "fund", "r_pct", "hold", "mfe_r")}
    out["reason"] = np.full(n, -1, dtype=np.int8)
    out["entry_ts"] = np.full(n, -1, dtype=np.int64)
    out["exit_ts"] = np.full(n, -1, dtype=np.int64)
    out["sig_i"] = sig_i
    if n == 0:
        return out
    sgn = 1.0 if side == LONG else -1.0
    o, h, lo, c = sgn * f.o, (f.h if sgn > 0 else -f.lo), (f.lo if sgn > 0 else -f.h), sgn * f.c
    anchor_all = sgn * C.anchor(f, side)
    tgt_all = sgn * f.side(side)["tgt"]
    cdelta = sgn * f.cdelta
    a_d, a_tf = f.atr_d, f.atr
    p = f.p
    nb = f.n
    bpd = VR.BARS_PER_DAY[f.tf]
    cap = p.time_stop_days * bpd
    j_all = sig_i + 1
    stop_all = anchor_all[sig_i] - p.stop_atr * a_d[sig_i]
    if entry_mode == "next_open":
        px_all, start_off = np.where(j_all < nb, o[np.minimum(j_all, nb - 1)], np.nan), 0
    elif entry_mode == "sig_close":
        px_all, start_off = c[sig_i], 0
    else:
        px_all, start_off = np.where(j_all < nb, c[np.minimum(j_all, nb - 1)], np.nan), 1
    good = ((j_all < nb - 1) & np.isfinite(px_all) & np.isfinite(stop_all) & (stop_all < px_all)
            & (sgn * px_all > 0))
    sel = np.flatnonzero(good)
    if not len(sel):
        return out
    j, entry, stop0 = j_all[sel], px_all[sel], stop_all[sel]
    m = len(j)
    rr = entry - stop0
    tp1 = tgt_all[sig_i[sel]] if mode in ("E1", "E3") else np.full(m, np.nan)
    tp1 = np.where(np.isfinite(tp1) & (tp1 > entry), tp1, np.nan)
    if mode == "E5":
        tp1 = entry + FIXED_TP_R * rr
    stop = stop0.copy()
    hh = entry.copy()
    node = anchor_all[sig_i[sel]]
    armed = np.zeros(m, bool)
    pend = np.zeros(m, bool)            # weekly invalidation → exit at the next open
    alive = np.ones(m, bool)
    exit_i = np.full(m, -1, dtype=int)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, dtype=np.int8)
    for b in range(start_off, cap + 1):
        if not alive.any():
            break
        idx = j + b
        over = alive & (idx >= nb)
        if over.any():
            exit_i[over], exit_px[over], reason[over] = nb - 1, c[nb - 1], 5
            alive &= ~over
        live = np.flatnonzero(alive)
        if not len(live):
            continue
        li = idx[live]
        # pending weekly invalidation: out at this bar's open
        pw = pend[live]
        if pw.any():
            w = live[pw]
            exit_i[w], exit_px[w], reason[w], alive[w] = li[pw], o[li[pw]], 3, False
            live, li = live[~pw], li[~pw]
            if not len(live):
                continue
        op, hi, lw, st = o[li], h[li], lo[li], stop[live]
        hh[live] = np.maximum(hh[live], hi)
        hit_sl = lw <= st
        if hit_sl.any():
            w = live[hit_sl]
            exit_i[w] = li[hit_sl]
            exit_px[w] = np.where(op[hit_sl] <= st[hit_sl], op[hit_sl], st[hit_sl])
            reason[w], alive[w] = 0, False
        tpv = tp1[live]
        hit_tp = (~hit_sl) & np.isfinite(tpv) & (hi >= tpv)
        if hit_tp.any():
            w = live[hit_tp]
            exit_i[w] = li[hit_tp]
            exit_px[w] = np.where(op[hit_tp] >= tpv[hit_tp], op[hit_tp], tpv[hit_tp])
            reason[w], alive[w] = 1, False
        done = hit_sl | hit_tp
        rem = live[~done]
        ri = li[~done]
        if not len(rem):
            continue
        if b == cap:
            exit_i[rem], exit_px[rem], reason[rem], alive[rem] = ri, c[ri], 4, False
            break
        if mode == "E1":
            armed[rem] |= hh[rem] >= entry[rem] + p.tp2_arm_r * rr[rem]
            d_neg = armed[rem] & (cdelta[ri] < 0)
            if d_neg.any():
                w = rem[d_neg]
                exit_i[w], exit_px[w], reason[w], alive[w] = ri[d_neg], c[ri[d_neg]], 2, False
                rem, ri = rem[~d_neg], ri[~d_neg]
                if not len(rem):
                    continue
        if mode in ("E1", "E2", "E3"):
            wk = f.week_end[ri] & (c[ri] < node[rem])
            pend[rem[wk]] = True
        if mode == "E4":
            arm = hh[rem] >= entry[rem] + ARM_R * rr[rem]
            trail = hh[rem] - TRAIL_K * a_tf[ri]
            stop[rem] = np.where(arm & np.isfinite(trail), np.maximum(stop[rem], trail),
                                 stop[rem])
    # un-mirror
    real_entry, real_exit = sgn * entry, sgn * exit_px
    out["gross"][sel] = sgn * (real_exit / real_entry - 1.0)
    out["fund"][sel] = sgn * (fcum[exit_i] - fcum[j])
    out["r_pct"][sel] = rr / np.abs(entry)
    out["hold"][sel] = (exit_i - j).astype(float)
    out["mfe_r"][sel] = (hh - entry) / rr
    out["reason"][sel] = reason
    out["entry_ts"][sel] = f.ts[j]
    out["exit_ts"][sel] = f.ts[exit_i]
    return out


def compact(tr: dict) -> dict:
    m = np.isfinite(tr["gross"])
    return {k: v[m] for k, v in tr.items()}


def non_overlap(res: dict) -> tuple[dict, int]:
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


def book_trades(look: str, side: str, ptag: str, sym: str, exit_mode: str,
                entry_mode: str = ENTRY) -> tuple[dict, int]:
    tf = C.LOOK_TF[look]
    f = C.feats(sym, tf, ptag)
    idx = C.signals(look, side, sym, ptag)
    return non_overlap(compact(run_exit(f, C.funding_cum(sym, tf), idx, side, exit_mode,
                                        entry_mode)))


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
        return {"n": 0, "expR": np.nan, "hit": np.nan, "payoff": np.nan, "sumR": np.nan,
                "sr_trade": np.nan}
    sd = rs.std(ddof=1) if len(rs) > 1 else np.nan
    return {"n": int(len(rs)), "expR": float(rs.mean()), "hit": float((rs > 0).mean()),
            "payoff": payoff_of(rs), "sumR": float(rs.sum()),
            "sr_trade": float(rs.mean() / sd) if sd and sd > 0 else np.nan}


def strip_top(rs: np.ndarray, k: int = 20) -> np.ndarray:
    return rs[:0] if len(rs) <= k else np.sort(rs)[:-k]


def maxdd_r(rs: np.ndarray, order: np.ndarray) -> float:
    if not len(rs):
        return float("nan")
    eq = np.cumsum(rs[np.argsort(order)])
    peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    return float((eq - peak).min())


# --------------------------------------------------------------------------- nulls
def eligible(f: VR.Feats, side: str, period: str, kind: str) -> np.ndarray:
    lo, hi = PERIODS[period]
    m = f.warm & (f.ts >= ms(lo)) & (f.ts <= ms(hi, True))
    m[-2:] = False
    if kind == "N2":
        m &= C.regime_mask(f, side)
    return np.flatnonzero(m)


def null_raw(look: str, side: str, ptag: str, sym: str, exit_mode: str, period: str,
             kind: str, n_sym: int, tag: str = "book") -> dict | None:
    if n_sym <= 0:
        return None
    tf = C.LOOK_TF[look]
    f = C.feats(sym, tf, ptag)
    el = eligible(f, side, period, kind)
    if len(el) < 5:
        return None
    rng = rng_for(look, side, ptag, sym, exit_mode, period, kind, n_sym, tag)
    picks = rng.choice(el, size=N_NULL * n_sym, replace=True)
    res = run_exit(f, C.funding_cum(sym, tf), picks, side, exit_mode, ENTRY)
    return {k: res[k].reshape(N_NULL, n_sym) for k in ("gross", "fund", "r_pct", "hold",
                                                        "reason")}


def null_scores(raws: list[dict], fee_bps: float, funding: bool = True) -> dict:
    if not raws:
        return {}
    g = np.concatenate([r["gross"] for r in raws], axis=1)
    fd = np.concatenate([r["fund"] for r in raws], axis=1)
    rp = np.concatenate([r["r_pct"] for r in raws], axis=1)
    hd = np.concatenate([r["hold"] for r in raws], axis=1)
    rs = (g - 2.0 * fee_bps * 1e-4 - (fd if funding else 0.0)) / rp
    exps = np.nanmean(rs, axis=1)
    hits = np.nanmean(rs > 0, axis=1)
    payoffs = np.array([payoff_of(row[np.isfinite(row)]) for row in rs])
    strips = np.array([strip_top(row[np.isfinite(row)]).mean()
                       if np.isfinite(row).sum() > 21 else np.nan for row in rs])
    return {"exps": exps, "rpct": float(np.nanmean(rp)), "hit": float(np.nanmean(hits)),
            "payoff": float(np.nanmean(payoffs)), "hold": float(np.nanmean(hd)),
            "strip": float(np.nanmean(strips)) if np.isfinite(strips).any() else np.nan,
            "bps": float(np.nanmean(g - 2 * fee_bps * 1e-4 - fd) * 1e4)}


# --------------------------------------------------------------------------- helpers
def sym_years(sym: str, tf: str, period: str) -> float:
    f = C.feats(sym, tf)
    lo, hi = PERIODS[period]
    return float((f.warm & (f.ts >= ms(lo)) & (f.ts <= ms(hi, True))).sum()) / BARS_PER_YEAR[tf]


def concat(parts: list[dict]) -> dict:
    return {k: np.concatenate([p[k] for p in parts]) for k in KEYS}


def clustering_share(allt: dict) -> float:
    """Share of trades whose entry DATE is shared by >= 3 symbols (rule 7l)."""
    if not len(allt["entry_ts"]):
        return float("nan")
    days = allt["entry_ts"] // 86_400_000
    _, cnt = np.unique(days, return_counts=True)
    per = dict(zip(*np.unique(days, return_counts=True)))
    return float(np.mean([per[d] >= 3 for d in days]))


# --------------------------------------------------------------------------- per-cell job
def cell_job(args: tuple) -> list[dict]:
    look, side, ptag = args
    tf = C.LOOK_TF[look]
    syms = [s for s in C.universe() if (C.CACHE / f"{s}_{tf}.parquet").exists()]
    rows: list[dict] = []
    t0 = time.time()
    exits = EXITS if ptag == "base" else (EXIT_PRIMARY,)
    for exit_mode in exits:
        books, dropped = {}, 0
        for sym in syms:
            books[sym], dr = book_trades(look, side, ptag, sym, exit_mode)
            dropped += dr
        if exit_mode == EXIT_PRIMARY:
            dump = [pd.DataFrame({**{k: books[s][k] for k in KEYS}, "sym": s}) for s in syms
                    if len(books[s]["gross"])]
            if dump:
                TRADEDIR.mkdir(parents=True, exist_ok=True)
                pd.concat(dump, ignore_index=True).to_parquet(
                    TRADEDIR / f"{look}_{side}_{ptag}_{exit_mode}.parquet", index=False)
        plist = CORE + (EXTRA if (exit_mode == EXIT_PRIMARY and ptag == "base") else ())
        for period in plist:
            core = period in CORE
            sl = {s: slice_period(books[s], period) for s in syms}
            counts = {s: len(sl[s]["gross"]) for s in syms}
            raws = {kind: {s: null_raw(look, side, ptag, s, exit_mode, period, kind, counts[s])
                           for s in syms if counts[s] > 0} for kind in ("N1", "N2")}
            pools = (("ALL", syms), ("MAJORS", list(C.MAJORS))) if core else (("ALL", syms),)
            if core and exit_mode == EXIT_PRIMARY and ptag == "base":
                pools += tuple((f"SYM_{s}", [s]) for s in C.MAJORS)
            for pool_name, pool in pools:
                pool = [s for s in pool if counts.get(s, 0) > 0]
                if not pool:
                    continue
                allt = concat([sl[s] for s in pool])
                yrs = sum(sym_years(s, tf, period) for s in pool)
                n_tot = len(allt["gross"])
                in_state = float(np.mean([
                    C.regime_mask(C.feats(s, tf, ptag), side)[sl[s]["sig_i"]].mean()
                    for s in pool if counts[s] > 0]))
                base = {"look": look, "side": side, "ptag": ptag, "tf": tf, "exit": exit_mode,
                        "pool": pool_name, "period": period, "entry_variant": ENTRY,
                        "n_sym": len(pool), "dropped_overlap": dropped,
                        "trades_yr_per_sym": n_tot / max(yrs, 1e-9),
                        "hold_bars": float(allt["hold"].mean()),
                        "mfe_r": float(allt["mfe_r"].mean()),
                        "share_in_sma_state": in_state,
                        "cluster_share": clustering_share(allt)}
                for code, name in REASONS.items():
                    base[f"exit_{name}"] = float((allt["reason"] == code).mean())
                nl = {k: [raws[k][s] for s in pool if raws[k].get(s) is not None]
                      for k in ("N1", "N2")}
                fee_list = FEES if (core and pool_name in ("ALL", "MAJORS")) else (FEE,)
                for fee in fee_list:
                    rs = r_net(allt, fee)
                    row = dict(base)
                    row.update({"fee_bps": fee, "funding": 1,
                                "mean_bps": float(net_ret(allt, fee).mean() * 1e4),
                                "maxdd_R": maxdd_r(rs, allt["exit_ts"]),
                                "strip_expR": float(strip_top(rs).mean()) if len(rs) > 20
                                else np.nan, **book_stats(rs)})
                    if fee == FEE:
                        row["expR_nofund"] = float(r_net(allt, fee, funding=False).mean())
                        row["fund_bps"] = float(allt["fund"].mean() * 1e4)
                        row["expR_gross"] = float(r_net(allt, 0.0, funding=False).mean())
                        row["book_rpct"] = float(allt["r_pct"].mean())
                        rb = rng_for(look, side, ptag, exit_mode, period, pool_name, "boot")
                        bi = rb.integers(0, n_tot, size=(N_BOOT, n_tot))
                        boot = rs[bi].mean(axis=1)
                        row["boot_lo"] = float(np.percentile(boot, 2.5))
                        row["boot_hi"] = float(np.percentile(boot, 97.5))
                        if len(pool) > 1:
                            lab = np.concatenate([[s] * counts[s] for s in pool])
                            pos = {s: np.flatnonzero(lab == s) for s in pool}
                            cb = []
                            for _ in range(N_BOOT // 4):
                                pick = rb.choice(np.array(pool), size=len(pool), replace=True)
                                cb.append(rs[np.concatenate([pos[q] for q in pick])].mean())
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
                        if fee == FEE:
                            row[f"{kind}_hit"] = sc["hit"]
                            row[f"{kind}_payoff"] = sc["payoff"]
                            row[f"{kind}_hold"] = sc["hold"]
                            row[f"{kind}_bps"] = sc["bps"]
                            row[f"{kind}_strip_expR"] = sc["strip"]
                            row[f"{kind}_rpct"] = sc["rpct"]
                            row[f"{kind}_lift_lo"] = row["boot_lo"] - mu
                            row[f"{kind}_lift_hi"] = row["boot_hi"] - mu
                            if "cboot_lo" in row:
                                row[f"{kind}_clift_lo"] = row["cboot_lo"] - mu
                                row[f"{kind}_clift_hi"] = row["cboot_hi"] - mu
                            g0 = null_scores(nl[kind], 0.0, funding=False)
                            row[f"{kind}_lift_gross"] = row["expR_gross"] - float(
                                np.nanmean(g0["exps"]))
                    rows.append(row)
        if exit_mode == EXIT_PRIMARY and ptag == "base":
            # ---- entry bracket (7i)
            for em in ENTRIES:
                if em == ENTRY:
                    continue
                bb = {s: book_trades(look, side, ptag, s, exit_mode, em)[0] for s in syms}
                for period in CORE:
                    parts = [slice_period(bb[s], period) for s in syms]
                    parts = [q for q in parts if len(q["gross"])]
                    if not parts:
                        continue
                    allt = concat(parts)
                    rows.append({"look": look, "side": side, "ptag": ptag, "tf": tf,
                                 "exit": exit_mode, "pool": "ALL", "period": period,
                                 "fee_bps": FEE, "funding": 1, "entry_variant": em,
                                 **book_stats(r_net(allt, FEE))})
            # ---- B3 price control: count-matched EMA pullback in the SMA200 state
            full_n = sum(len(slice_period(books[s], "FULL")["gross"]) for s in syms)
            best_n, best_cnt, pb_books = None, None, {}
            for n_ema in C.PULLBACK_EMAS:
                bks = {s: non_overlap(compact(run_exit(
                    C.feats(s, tf), C.funding_cum(s, tf), C.pullback_signals(s, tf, n_ema, side),
                    side, exit_mode)))[0] for s in syms}
                cnt = sum(len(slice_period(bks[s], "FULL")["gross"]) for s in syms)
                if best_n is None or abs(cnt - full_n) < abs(best_cnt - full_n):
                    best_n, best_cnt, pb_books = n_ema, cnt, bks
            for period in CORE:
                cnts = {s: len(slice_period(pb_books[s], period)["gross"]) for s in syms}
                parts = [slice_period(pb_books[s], period) for s in syms if cnts[s]]
                if not parts:
                    continue
                allt = concat(parts)
                rs = r_net(allt, FEE)
                draws = [null_raw(look, side, ptag, s, exit_mode, period, "N2", cnts[s], "pb")
                         for s in syms if cnts[s] > 0]
                sc = null_scores([d for d in draws if d is not None], FEE)
                mu = float(np.nanmean(sc["exps"])) if sc else np.nan
                rows.append({"look": look, "side": side, "ptag": ptag, "tf": tf,
                             "exit": exit_mode, "pool": "ALL", "period": period, "fee_bps": FEE,
                             "funding": 1, "entry_variant": "PULLBACK", "pullback_ema": best_n,
                             "match_full_book_n": full_n, "match_full_ctrl_n": best_cnt,
                             "N2_expR": mu, "N2_lift": (rs.mean() - mu) if sc else np.nan,
                             "hold_bars": float(allt["hold"].mean()), **book_stats(rs)})
    print(f"[cell] {look} {side} {ptag}: {len(rows)} rows in {time.time() - t0:.1f}s",
          flush=True)
    return rows


# --------------------------------------------------------------------------- faithfulness
def sig5(x: float) -> float:
    return float(f"{x:.5g}")


def faithfulness() -> dict:
    """BTC (and the other majors) on the data through 2026-09-18: the exact bars the detector
    fires on in 2026-08/09, the levels it prints, and the E1 trade path. Signal-level only —
    outside the battery window; the author's stated levels are quoted for comparison."""
    out: dict = {"author": {"entry_ref": 77500, "invalidation": "weekly close < 76000",
                            "hard_stop_ref": 74900, "target": 87000,
                            "posted": "2026-09-04T02:12Z", "exit_post": "2026-09-05 'closing my "
                            "long at 87k. Pre POC, pre neg delta'"}, "fires": []}
    for sym in C.MAJORS:
        for look in ("L1", "L3", "L2"):
            tf = C.LOOK_TF[look]
            f = C.feats(sym, tf, "base", ext=True)
            dates = pd.to_datetime(f.ts, unit="ms", utc=True)
            ddates = pd.to_datetime(C.context(sym, "base", ext=True).ts, unit="ms", utc=True)
            for side in (LONG, SHORT):
                idx = np.flatnonzero(VR.detect(f, side, look))
                idx = idx[dates[idx] >= pd.Timestamp("2026-08-01", tz="UTC")]
                for t in idx:
                    lv = VR.signal_levels(f, t, side)
                    tr = compact(run_exit(f, np.zeros(f.n), np.array([t]), side, "E1"))
                    d = f.side(side)
                    rec = {"sym": sym, "look": look, "side": side,
                           "signal_bar": dates[t].strftime("%Y-%m-%d %H:%M"),
                           "impulse_start": ddates[int(d["ep_s"][t])].strftime("%Y-%m-%d"),
                           "impulse_confirm": ddates[int(d["ep_e"][t])].strftime("%Y-%m-%d"),
                           "impulse_pct": round(100 * float(d["imp_pct"][t]), 1),
                           "bar_low": float(f.lo[t]), "bar_high": float(f.h[t]),
                           "bar_close": float(f.c[t]),
                           "class": ("Harmony" if (f.harm_bull[t] if side == LONG
                                                   else f.harm_bear[t]) else
                                     "quiet" if f.quiet[t] else "plain"),
                           "va_edge": sig5(lv["va_edge"]), "poc_dev": sig5(lv["poc_dev"]),
                           "entry_next_open": float(f.o[t + 1]) if t + 1 < f.n else None,
                           "node": sig5(lv["node"]), "hard_stop": sig5(lv["stop"]),
                           "tp1": sig5(lv["tp1"]) if np.isfinite(lv["tp1"]) else None,
                           "reason": VR.reason_text(f, t, side)}
                    if len(tr["gross"]):
                        rec.update({"e1_exit": REASONS[int(tr["reason"][0])] if
                                    tr["reason"][0] != 5 else "OPEN@2026-09-18",
                                    "e1_gross_pct": round(100 * float(tr["gross"][0]), 2),
                                    "e1_R": round(float(tr["gross"][0] / tr["r_pct"][0]), 2),
                                    "e1_hold_bars": int(tr["hold"][0]),
                                    "e1_exit_ts": pd.to_datetime(int(tr["exit_ts"][0]),
                                                                 unit="ms").strftime("%Y-%m-%d")})
                    out["fires"].append(rec)
    # the BTC daily episode table around the author's trade
    f = C.feats("BTC", "1d", "base", ext=True)
    dates = pd.to_datetime(f.ts, unit="ms", utc=True)
    m = (dates >= pd.Timestamp("2026-08-18", tz="UTC"))
    tab = pd.DataFrame({"date": dates[m].strftime("%Y-%m-%d"), "low": f.lo[m], "close": f.c[m],
                        "ep": f.L["ep_id"][m], "VA_low": f.L["va_edge"][m],
                        "VA_high": f.L["va_far"][m], "POC_dev": f.L["poc_dev"][m],
                        "TP1_365": f.L["tgt"][m], "quiet": f.quiet[m].astype(int),
                        "harm_bull": f.harm_bull[m].astype(int),
                        "week_end": f.week_end[m].astype(int), "cdelta20": f.cdelta[m]})
    out["btc_table"] = tab.round(1).to_dict(orient="records")
    return out


# --------------------------------------------------------------------------- verdict
def verdict(df: pd.DataFrame) -> dict:
    def cell(look, side, period, pool="ALL", exit_mode="E1", ptag="base", ev=ENTRY):
        q = df[(df.look == look) & (df.side == side) & (df.period == period) & (df.pool == pool)
               & (df.exit == exit_mode) & (df.ptag == ptag) & (df.fee_bps == FEE)
               & (df.entry_variant == ev)]
        return q.iloc[0].to_dict() if len(q) else None

    def lift_ok(r, kind):
        return (r is not None and r.get(f"{kind}_lift", np.nan) >= 0.25
                and r.get(f"{kind}_lift_lo", np.nan) > 0)

    trial_sr = [float(x) for x in df[(df.period == "TEST") & (df.pool == "ALL")
                                     & (df.fee_bps == FEE) & (df.entry_variant == ENTRY)
                                     & (df.n >= 15)]["sr_trade"].dropna()]
    out = {"prereg_sha256": (HERE / "PREREG.sha256").read_text().split()[0],
           "bar": "PREREG §5 — E1, next-open, NET 5 bps + funding", "cells": {}}
    for look, side, ptag in CELLS:
        if ptag != "base":
            continue
        key = f"{look}_{side}"
        tr, te, full = (cell(look, side, p) for p in CORE)      # CORE = TRAIN, TEST, FULL
        if full is None:
            out["cells"][key] = {"verdict": "PARKED (no trades)"}
            continue
        rec = {"n_full": int(full["n"]), "n_train": int(tr["n"]) if tr else 0,
               "n_test": int(te["n"]) if te else 0,
               "expR": full["expR"], "N1_lift": full.get("N1_lift"), "N2_lift": full.get("N2_lift"),
               "N1_lift_train": tr.get("N1_lift") if tr else None,
               "N2_lift_train": tr.get("N2_lift") if tr else None,
               "N1_lift_test": te.get("N1_lift") if te else None,
               "N2_lift_test": te.get("N2_lift") if te else None,
               "N2_lift_ci_train": [tr.get("N2_lift_lo"), tr.get("N2_lift_hi")] if tr else None,
               "N2_lift_ci_test": [te.get("N2_lift_lo"), te.get("N2_lift_hi")] if te else None,
               "N2_lift_gross": full.get("N2_lift_gross"),
               "strip_lift_vs_stripped_N2": (full.get("strip_expR", np.nan)
                                             - full.get("N2_strip_expR", np.nan)),
               "share_in_sma_state": full.get("share_in_sma_state"),
               "mean_bps": full.get("mean_bps"), "trades_yr_per_sym": full.get("trades_yr_per_sym")}
        e2 = cell(look, side, "FULL", exit_mode="E2")
        rec["E2_N2_lift"] = e2.get("N2_lift") if e2 else None
        pb = cell(look, side, "FULL", ev="PULLBACK")
        if pb is not None and full.get("N2_lift", 0) > 0:
            rec["G2g_ratio"] = float(pb["N2_lift"] / full["N2_lift"])
        else:
            rec["G2g_ratio"] = None
        maj = [cell(look, side, "FULL", pool=f"SYM_{s}") for s in C.MAJORS]
        rec["majors"] = {s: ({"n": int(m["n"]), "N2_lift": m.get("N2_lift")} if m else None)
                         for s, m in zip(C.MAJORS, maj)}
        scorable = [m for m in maj if m is not None and m["n"] >= 15]
        rec["B2"] = (sum(m.get("N2_lift", 0) > 0 for m in scorable) >= 3 if len(scorable) >= 3
                     else (full.get("N2_clift_lo", np.nan) > 0))
        # DSR on the TEST per-trade R series
        tp = TRADEDIR / f"{look}_{side}_base_E1.parquet"
        rec["DSR_6"] = rec["DSR_nested"] = None
        if tp.exists() and te and te["n"] >= 15:
            t_df = pd.read_parquet(tp)
            t_df = t_df[(t_df.entry_ts >= ms(*PERIODS["TEST"][:1]))
                        & (t_df.entry_ts <= ms(PERIODS["TEST"][1], True))]
            rs = ((t_df.gross - 2 * FEE * 1e-4 - t_df.fund) / t_df.r_pct).tolist()
            if len(rs) >= 15 and len(trial_sr) > 1:
                rec["DSR_6"] = deflated_sharpe_ratio(rs, trial_sr, n_trials=6).dsr
                rec["DSR_nested"] = deflated_sharpe_ratio(rs, trial_sr, n_trials=62).dsr
        b1 = all(lift_ok(r, k) for r in (tr, te) for k in ("N1", "N2"))
        b5 = (full.get("N2_lift_gross") or 0) > 0
        b7 = (rec["E2_N2_lift"] or -9) >= 0.15
        b3 = rec["G2g_ratio"] is None or rec["G2g_ratio"] < 0.70
        rec.update({"B1": b1, "B3": b3, "B5": b5, "B7": b7})
        n2f, n1f = full.get("N2_lift", np.nan), full.get("N1_lift", np.nan)
        ltr, lte = (tr.get("N2_lift", np.nan) if tr else np.nan), (te.get("N2_lift", np.nan)
                                                                     if te else np.nan)
        dead = (abs(n2f) < 0.1 and abs(n1f) < 0.1 and (full.get("N2_lift_lo", -1) <= 0)
                and (full.get("N1_lift_lo", -1) <= 0))
        if rec["n_test"] < 15:
            v = "PARKED (n-blocked)"
        elif dead:
            v = "KILL 1 (zero-info: inside the 0.1R dead band vs both nulls, CI covers 0)"
        elif b1 and rec["B2"] and b3 and b5 and b7 and (rec["DSR_6"] or 0) > 0.95:
            v = "PROMISING"
        elif not b5:
            v = "KILL 1 (zero-info gross)"
        elif (n2f <= 0 <= n1f) or (rec["G2g_ratio"] is not None and rec["G2g_ratio"] >= 0.7):
            v = "KILL 4 (redundant with SMA200 state / plain pullback)"
        elif n2f > 0 and not b7:
            v = "KILL 4-exit (payoff is the exit's)"
        elif np.isfinite(ltr) and np.isfinite(lte) and ltr * lte < 0 and min(abs(ltr),
                                                                             abs(lte)) > 0.3:
            v = "KILL 1 (sign flip between halves)"
        elif n2f <= 0:
            v = "KILL 1 (no lift vs the phase null)"
        elif ltr > 0 and lte > 0 and not any(
                abs(x) < 0.1 and (r.get("N2_lift_lo", -1) <= 0 <= r.get("N2_lift_hi", 1))
                for x, r in ((ltr, tr), (lte, te))):          # B6: a dead-band half is not a sign
            v = "PARKED (positive both halves, bar not met)"
        else:
            v = "KILL 1 (lift not reproduced in both halves)"
        rec["verdict"] = v
        out["cells"][key] = rec
    return out


def main() -> None:
    t0 = time.time()
    print(f"universe {len(C.universe())} symbols; {len(CELLS)} cells", flush=True)
    rows: list[dict] = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for r in ex.map(cell_job, CELLS):
            rows += r
    df = pd.DataFrame(rows)
    df.to_csv(HERE / "results.csv", index=False)
    print(f"wrote results.csv rows={len(df)} in {time.time() - t0:.0f}s", flush=True)
    fa = faithfulness()
    v = verdict(df)
    v["faithfulness"] = fa
    (HERE / "verdict.json").write_text(json.dumps(v, indent=1, default=str))
    print("\n=== FAITHFULNESS (data through 2026-09-18; signal-level) ===")
    for rec in fa["fires"]:
        print(json.dumps(rec, default=str))
    print(pd.DataFrame(fa["btc_table"]).to_string(index=False))
    print("\n=== VERDICTS ===")
    for k, rec in v["cells"].items():
        print(k, json.dumps({q: rec[q] for q in rec if q not in ("majors",)}, default=str))
        print("   majors:", rec.get("majors"))
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
