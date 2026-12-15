"""WYCKOFF-VN-PANEL-2026-09 — drop-in re-run of the frozen daily S2-SOS-long on VN equities.

See PREREG.md (frozen BEFORE this file produced a number; sha256 in PREREG.sha256).
This is a COHORT/VENUE EXTENSION, not a redesign:

  * DETECTOR  research/wyckoff_swing_test.py            imported, ZERO edits
              (indicators / build_flags / find_setup + every frozen constant)
  * PANEL     research/vn-graveyard-transfer-2026-09/vn_store.py   imported, ZERO edits
  * ADAPTER   this file only: VN bar schema (real prints), VN execution (T+2/T+3 settlement,
              price-limit blocks) and VN accounting (15/25 bps) — PREREG §6.

The ADAPTER's `vn_walk()` is a port of `wst.simulate()`; PREREG §6E requires it to be proven
bit-identical to the original in CRYPTO-PARITY MODE on 300 symbols or the campaign ABORTS.

Run ONCE:
  PYTHONPATH=. .venv/bin/python research/wyckoff-vn-panel-2026-09/harness.py <scratch>
"""
from __future__ import annotations

import importlib.util
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


wst = _load_module("wst", ROOT / "research/wyckoff_swing_test.py")
vn_store = _load_module("vn_store", ROOT / "research/vn-graveyard-transfer-2026-09/vn_store.py")

# ---------------------------------------------------------------- frozen adapter constants
MIN_BARS = 250                       # PREREG §3 membership
WARMUP = wst.RANGE_LOOKBACK + wst.ATR_N + 2      # inherited (=82)
T2_RULE_DATE = pd.Timestamp("2022-08-29")        # vn-factors/run_factors.py:22
COST_PRIMARY = (0.0015, 0.0025)      # (buy, sell) PREREG §6A — 40 bps RT
COST_BRACKET = (0.0025, 0.0025)      # wyckoff-fable VN convention, 50 bps RT
COST_2X = (0.0030, 0.0050)           # battery, 80 bps RT
COST_ZERO = (0.0, 0.0)
COST_CRYPTO = (wst.FEE, wst.FEE)     # 6.5 bps/side, parity mode only
GUARDS = ((1e9, "1 ty PRIMARY"), (5e9, "5 ty robust"), (20e9, "20 ty robust"),
          (0.0, "no-guard context"))
NULL_DRAWS = 200
NULL_WINDOW = 250
NULL_MIN_CAND = 20
SEED = 20260903
HALF_SPLIT = pd.Timestamp("2015-01-01")
STRIP_TOP = 10


# ---------------------------------------------------------------- panel -> per-symbol frames
def build_frames(scratch: str) -> tuple[dict, pd.Series, dict]:
    p = vn_store.build_and_cache(scratch)
    close, traded = p["close"], p["traded"]
    high, low, open_, volume = p["high"], p["low"], p["open"], p["volume"]
    lim_up, lim_dn, exch = p["lim_up"], p["lim_dn"], p["exchange"]
    frames, skipped = {}, 0
    for s in close.columns:
        m = traded[s].to_numpy()
        if m.sum() < MIN_BARS:
            skipped += 1
            continue
        d = pd.DataFrame({
            "open": open_[s].to_numpy()[m], "high": high[s].to_numpy()[m],
            "low": low[s].to_numpy()[m], "close": close[s].to_numpy()[m],
            "volume": volume[s].to_numpy()[m],
        }, index=close.index[m])
        if not np.isfinite(d[["open", "high", "low", "close"]].to_numpy()).all():
            skipped += 1
            continue
        d["quote_vol"] = d["close"] * d["volume"]
        frames[s] = dict(d=d, lu=lim_up[s].to_numpy()[m], ld=lim_dn[s].to_numpy()[m],
                         exch=exch.get(s, "?"))
    print(f"[frames] {len(frames)} symbols with >= {MIN_BARS} real bars (skipped {skipped}); "
          f"real bars total {sum(len(f['d']) for f in frames.values()):,}")
    return frames, p["index"], p


# ---------------------------------------------------------------- ADAPTER: the ported walk
def precompute(d: pd.DataFrame):
    """indicators + build_flags (frozen) + find_setup for every bar (find_setup is PURE)."""
    di = wst.indicators(d.copy())
    F = wst.build_flags(di)
    n = F["n"]
    plans = [None] * n
    for t in range(WARMUP, n - 1):
        plans[t] = wst.find_setup(t, F)
    di["liq30"] = di["quote_vol"].rolling(30).median().shift(1)
    return di, F, plans


def vn_walk(sym: str, di: pd.DataFrame, F: dict, plans: list, lu, ld, *,
            settle: bool, limits: bool, longs_only: bool, delay: int) -> list[dict]:
    """Port of wst.simulate with the PREREG §6 VN execution rules.

    settle=False, limits=False, longs_only=False, delay=0  ==  wst.simulate exactly.
    """
    n = F["n"]
    O, H, L, C = F["O"], F["H"], F["L"], F["C"]
    dates = di.index
    sma, liq = di["sma200"].to_numpy(), di["liq30"].to_numpy()
    lock = np.where(np.asarray(dates) < T2_RULE_DATE.to_datetime64(), 3, 2)
    out = []
    t = WARMUP
    while t < n - 1:
        plan = plans[t]
        if plan is None:
            t += 1
            continue
        dr = plan["dir"]
        if longs_only and dr == -1:
            t += 1
            continue
        e = t + 1 + delay
        if e >= n:
            break
        entry = O[e]
        stop = plan["stop"]
        tgt = entry + (plan["tgt"] - plan["entry"])     # measured move, re-anchored (§6F)
        xlvl, xbel = plan["exit_lvl"], plan["exit_below"]
        if (not np.isfinite(entry) or abs(entry - stop) <= 0
                or (dr == 1 and tgt <= entry) or (dr == -1 and tgt >= entry)):
            t += 1
            continue
        if limits and ((dr == 1 and lu[e]) or (dr == -1 and ld[e])):
            t += 1                                      # §6C: entry leg blocked -> abandoned
            continue
        # ---- inherited trigger scan (SL priority, then TP, then structural) ----
        tj = tpx = reason = None
        for j in range(e, n):
            if dr == 1:
                if L[j] <= stop:
                    tj, tpx, reason = j, stop, "SL"; break
                if H[j] >= tgt:
                    tj, tpx, reason = j, tgt, "TP"; break
                if xbel and C[j] < xlvl:
                    tj, tpx, reason = j, C[j], "struct"; break
            else:
                if H[j] >= stop:
                    tj, tpx, reason = j, stop, "SL"; break
                if L[j] <= tgt:
                    tj, tpx, reason = j, tgt, "TP"; break
                if (not xbel) and C[j] > xlvl:
                    tj, tpx, reason = j, C[j], "struct"; break
        if tj is None:
            exit_j, exit_px, reason = n - 1, C[n - 1], "EOD"        # inherited A8
        else:
            jj = tj
            if settle:
                jj = max(jj, e + int(lock[e]))                       # §6B settlement lock
            if limits:
                blocked = ld if dr == 1 else lu                      # §6C exit leg
                while jj < n and blocked[jj]:
                    jj += 1
            if jj >= n:
                exit_j, exit_px, reason = n - 1, C[n - 1], "EOD-LOCKED"
            elif jj == tj:
                exit_j, exit_px = tj, tpx
            else:
                exit_j, exit_px, reason = jj, O[jj], reason + "-DELAYED"   # §6D
        td = e - 1                                                   # decision bar (PREREG §4)
        smav, cv = sma[td], C[td]
        cell = "B1" if not np.isfinite(smav) else ("A" if cv > smav else "B2")
        out.append(dict(sym=sym, fam=plan["fam"], dir=dr,
                        entry_date=dates[e], exit_date=dates[exit_j],
                        entry_idx=int(e), exit_idx=int(exit_j),
                        dur=int(exit_j - e), entry_px=float(entry), exit_px=float(exit_px),
                        R=float(abs(entry - stop)), reason=reason, cell=cell,
                        dec_date=dates[td],
                        liq30=float(liq[td]) if np.isfinite(liq[td]) else np.nan))
        t = exit_j + 1
    return out


def cost_fields(tr: dict, cb: float, cs: float) -> dict:
    """PREREG §6A accounting. Long: buy then sell. Short: sell then buy (mirror)."""
    E, X, R, dr = tr["entry_px"], tr["exit_px"], tr["R"], tr["dir"]
    if dr == 1:
        frac_net = (X / E) * (1 - cs) - (1 + cb)
        frac_gross = X / E - 1
        net_pnl = (X - E) - (cb * E + cs * X)
    else:
        frac_net = (1 - cb) - (X / E) * (1 + cs)
        frac_gross = 1 - X / E
        net_pnl = (E - X) - (cs * E + cb * X)
    return dict(R_gross=dr * (X - E) / R, R_net=net_pnl / R,
                frac_net=frac_net, frac_gross=frac_gross)


def costed(trades: list[dict], cost) -> list[dict]:
    cb, cs = cost
    return [dict(t, **cost_fields(t, cb, cs)) for t in trades]


# ---------------------------------------------------------------- metrics (PREREG §7)
def _pf(x: np.ndarray) -> float:
    neg = -x[x < 0].sum()
    return float(x[x > 0].sum() / neg) if neg > 0 else float("inf")


def metrics(trades: list[dict]) -> dict:
    if not trades:
        return dict(n=0)
    rn = np.array([t["R_net"] for t in trades], float)
    rg = np.array([t["R_gross"] for t in trades], float)
    fn = np.array([t["frac_net"] for t in trades], float)
    fg = np.array([t["frac_gross"] for t in trades], float)
    dts = pd.to_datetime([t["entry_date"] for t in trades])
    span = max((dts.max() - dts.min()).days / 365.25, 0.5)
    sh = float(rn.mean() / rn.std(ddof=1)) if len(rn) > 1 and rn.std(ddof=1) > 0 else np.nan
    return dict(n=len(trades), win=float((rn > 0).mean()),          # sign(0) -> loss (§7)
                pf_gross=_pf(rg), pf_net=_pf(rn),
                pf_frac_gross=_pf(fg), pf_frac_net=_pf(fn),
                expR_gross=float(rg.mean()), expR_net=float(rn.mean()),
                medR_net=float(np.median(rn)), sum_frac_net=float(fn.sum()),
                top_share=float(np.max(fn) / fn.sum()) if fn.sum() > 0 else np.nan,
                sharpe_trade=sh,
                sharpe_ann=float(sh * np.sqrt(len(rn) / span)) if np.isfinite(sh) else np.nan,
                years_span=float(span), n_sym=len({t["sym"] for t in trades}),
                first=str(dts.min().date()), last=str(dts.max().date()))


def line(label: str, trades: list[dict], rows=None, **tag) -> dict:
    m = metrics(trades)
    if m["n"] == 0:
        print(f"    {label:36s} n=0")
        return m
    print(f"    {label:36s} n={m['n']:5d} sym={m['n_sym']:4d} win={m['win']:.2f} "
          f"PFg={m['pf_gross']:5.2f} PFn={m['pf_net']:5.2f} expRg={m['expR_gross']:+.3f} "
          f"expRn={m['expR_net']:+.3f} medRn={m['medR_net']:+.3f} "
          f"sumfrac={m['sum_frac_net']:+8.2f} ShA={m['sharpe_ann']:+.2f}")
    if rows is not None:
        rows.append(dict(**tag, **m))
    return m


# ---------------------------------------------------------------- NULL (PREREG §7)
def null_books(trades: list[dict], frames_np: dict, cost) -> dict:
    """200 drift-matched random-entry pseudo-books, fixed seed. Returns actual vs null."""
    if not trades:
        return dict(n=0)
    cb, cs = cost
    rng = np.random.default_rng(SEED)
    used, dropped = [], 0
    mat = []                                             # (n_used, NULL_DRAWS) R_net
    for t in trades:
        O, C, n = frames_np[t["sym"]]
        D, e = t["dur"], t["entry_idx"]
        lo, hi = max(WARMUP, e - NULL_WINDOW), min(n - 1 - D, e + NULL_WINDOW)
        if hi < lo or (hi - lo + 1) < NULL_MIN_CAND:
            dropped += 1
            continue
        pick = rng.integers(lo, hi + 1, NULL_DRAWS)
        Ep, Xp = O[pick], C[pick + D]
        net = (Xp - Ep) - (cb * Ep + cs * Xp)
        mat.append(net / t["R"])
        used.append(t)
    if not mat:
        return dict(n=0, dropped=dropped)
    M = np.vstack(mat)                                   # (n_used, draws)
    act = float(np.mean([t["R_net"] for t in used]))
    book = M.mean(axis=0)                                # pseudo-book means
    p = float((book >= act).mean())
    # crash-strip: drop each book's OWN top-10 (PREREG §7 / checklist 7g)
    k = min(STRIP_TOP, M.shape[0] - 1)
    act_arr = np.array([t["R_net"] for t in used])
    act_strip = float(np.sort(act_arr)[:-k].mean()) if k > 0 else act
    Ms = np.sort(M, axis=0)[:-k, :] if k > 0 else M
    book_strip = Ms.mean(axis=0)
    p_strip = float((book_strip >= act_strip).mean())
    sd = float(book_strip.std(ddof=1))
    return dict(n=len(used), dropped=dropped, actual=act, null_mean=float(book.mean()),
                null_sd=float(book.std(ddof=1)), excess=act - float(book.mean()), p=p,
                actual_strip=act_strip, null_strip_mean=float(book_strip.mean()),
                null_strip_sd=sd, p_strip=p_strip,
                z_strip=(act_strip - float(book_strip.mean())) / sd if sd > 0 else np.nan)


def show_null(label: str, nb: dict) -> None:
    if not nb.get("n"):
        print(f"    [NULL {label}] no usable trades (dropped={nb.get('dropped', 0)})")
        return
    print(f"    [NULL {label}] n={nb['n']} dropped={nb['dropped']} | actual expRn={nb['actual']:+.3f} "
          f"vs null {nb['null_mean']:+.3f} (sd {nb['null_sd']:.3f}) -> excess {nb['excess']:+.3f}, p={nb['p']:.3f}")
    print(f"    [NULL {label}] crash-strip top-{STRIP_TOP}: actual {nb['actual_strip']:+.3f} vs "
          f"null-strip {nb['null_strip_mean']:+.3f} (sd {nb['null_strip_sd']:.3f}) -> "
          f"z={nb['z_strip']:+.2f}, p_strip={nb['p_strip']:.3f}")


# ---------------------------------------------------------------- report helpers
def sel(trades, cell=None, fam=None, guard=None, cohort=None, mcell=None):
    out = trades
    if guard is not None:
        out = [t for t in out if np.isfinite(t["liq30"]) and t["liq30"] >= guard]
    if cell == "B":
        out = [t for t in out if t["cell"] in ("B1", "B2")]
    elif cell is not None:
        out = [t for t in out if t["cell"] == cell]
    if fam is not None:
        out = [t for t in out if t["fam"] == fam]
    if cohort is not None:
        out = [t for t in out if t["cohort"] == cohort]
    if mcell is not None:
        out = [t for t in out if t["mcell"] == mcell]
    return out


def main() -> None:
    scratch = sys.argv[1]
    print("=" * 110)
    print("WYCKOFF-VN-PANEL-2026-09 — frozen daily S2-SOS-long, drop-in on the full VN panel")
    print("detector research/wyckoff_swing_test.py (ZERO edits) | panel vn_store.py (ZERO edits)")
    print("verdict unit: S2_sos dir=+1, cell B (flat state), guard 1 ty VND, COST-PRIMARY 15/25bps, NET")
    print(f"PREREG.md sha256 = {open(OUT/'PREREG.sha256').read().split()[0]}")
    print("=" * 110)

    frames, vnindex, panel = build_frames(scratch)
    syms = sorted(frames)

    # parity sample chosen BEFORE the pass (PREREG §6E, seed 20260903)
    rng = np.random.default_rng(SEED)
    sample = {syms[i] for i in rng.choice(len(syms), size=min(300, len(syms)), replace=False)}

    # ---- one pass: precompute detector state (find_setup is PURE) + §6E parity check ----
    print("\n" + "#" * 110)
    print("# PREREG §6E ABORT-CHECK — vn_walk() in CRYPTO-PARITY MODE vs wst.simulate()")
    print("#" * 110)
    pre, frames_np = {}, {}
    bad, tot, checked = 0, 0, 0
    for i, s in enumerate(syms):
        f = frames[s]
        di, F, plans = precompute(f["d"])
        if s in sample:
            mine = costed(vn_walk(s, di, F, plans, f["lu"], f["ld"], settle=False,
                                  limits=False, longs_only=False, delay=0), COST_CRYPTO)
            theirs, _ = wst.simulate(di.copy(), s)
            checked += 1
            tot += len(theirs)
            mism = len(mine) != len(theirs)
            if not mism:
                for a, b in zip(mine, theirs):
                    if (a["fam"] != b["fam"] or a["dir"] != b["dir"]
                            or a["entry_date"] != b["entry_date"]
                            or abs(a["R_net"] - b["R_net"]) > 1e-12
                            or abs(a["frac_net"] - b["frac_net"]) > 1e-12):
                        mism = True
                        break
            bad += int(mism)
        frames_np[s] = (F["O"], F["C"], F["n"])
        Fs = {k: F[k] for k in ("n", "O", "H", "L", "C")}
        dis = pd.DataFrame({"sma200": di["sma200"].to_numpy(),
                            "liq30": di["liq30"].to_numpy()}, index=di.index)
        pre[s] = (dis, Fs, plans, f["lu"], f["ld"], f["exch"])
        if (i + 1) % 250 == 0:
            print(f"    [precompute] {i+1}/{len(syms)} symbols · parity checked {checked} "
                  f"· mismatches {bad}", flush=True)
    print(f"  parity sample: {checked} symbols, {tot} reference trades, "
          f"mismatching symbols = {bad}")
    if bad:
        print("  ABORT: the VN adapter is not a faithful port of wst.simulate. Campaign stops.")
        return
    print("  -> MATCH. Port is bit-identical in parity mode; VN rules are the only difference.")

    # ================= PRIMARY run =================
    print("\n" + "#" * 110)
    print("# PRIMARY RUN — inherited sequential book (shorts occupy the slot), VN execution ON")
    print("#" * 110)
    legs = {
        "PRIMARY": dict(settle=True, limits=True, longs_only=False, delay=0),
        "L4_delay+1": dict(settle=True, limits=True, longs_only=False, delay=1),
        "L6_longs_only_book": dict(settle=True, limits=True, longs_only=True, delay=0),
        "L9_no_settle": dict(settle=False, limits=True, longs_only=False, delay=0),
        "L9_no_limits": dict(settle=True, limits=False, longs_only=False, delay=0),
        "L9_crypto_exec": dict(settle=False, limits=False, longs_only=False, delay=0),
    }
    raw = {}
    for name, kw in legs.items():
        tr = []
        for s in syms:
            di, F, plans, lu, ld, ex = pre[s]
            for x in vn_walk(s, di, F, plans, lu, ld, **kw):
                x["cohort"] = ("HSX" if ex == "HSX" else
                               "DELISTED" if ex == "DELISTED" else "HNX+UPCOM")
                raw_ex = ex
                x["exch"] = raw_ex
                tr.append(x)
        raw[name] = tr
        print(f"  [{name}] raw trades (all families/sides) = {len(tr)}", flush=True)

    # VNINDEX market-state lens (PREREG §4, shift-1 discipline)
    vi = vnindex.astype(float)
    vsma = vi.rolling(200).mean().shift(1)
    vprev = vi.shift(1)
    mstate = pd.Series(np.where(~np.isfinite(vsma.to_numpy()), "NA",
                                np.where(vprev.to_numpy() > vsma.to_numpy(), "M-LONG", "M-FLAT")),
                       index=vi.index)
    vslope = (vi.shift(1) - vi.shift(21))
    vstate3 = pd.Series(np.where(~np.isfinite(vsma.to_numpy()), "na",
                        np.where((vprev.to_numpy() > vsma.to_numpy()) & (vslope.to_numpy() > 0), "up",
                        np.where((vprev.to_numpy() <= vsma.to_numpy()) & (vslope.to_numpy() < 0), "down",
                                 "side"))), index=vi.index)

    def annotate(trades):
        for t in trades:
            d = t["dec_date"]
            t["mcell"] = mstate.get(d, "NA")
            t["vnstate"] = vstate3.get(d, "na")
            y = pd.Timestamp(t["entry_date"]).year
            t["era"] = ("2004-2009" if y <= 2009 else "2010-2014" if y <= 2014
                        else "2015-2019" if y <= 2019 else "2020-2026")
            t["half"] = "H1_2004-2015" if pd.Timestamp(t["entry_date"]) < HALF_SPLIT else "H2_2015-2026"
    for tr in raw.values():
        annotate(tr)

    rows: list[dict] = []
    prim_all = [t for t in raw["PRIMARY"] if t["fam"] in ("S1_spring", "S2_sos") and t["dir"] == 1]
    print(f"\n[PRIMARY] longs-only S1+S2 primary events (pre-guard) = {len(prim_all)}")

    # ---------- the inherited report table (context) ----------
    prim = costed(prim_all, COST_PRIMARY)
    for guard, tag in GUARDS:
        g = sel(prim, guard=guard)
        print(f"\n  ===== VN-ALL :: liquidity guard {tag}: n={len(g)} =====")
        for cname in ("A", "B1", "B2", "B"):
            for fam, flab in (("S1_spring", "S1_spring"), ("S2_sos", "S2_sos"), (None, "S1+S2 pool")):
                line(f"cell {cname:2s} :: {flab}", sel(g, cell=cname, fam=fam), rows,
                     leg="PRIMARY", cohort="ALL", guard=tag, cell=cname, family=flab,
                     cost="PRIMARY",
                     decisive=int(cname == "B" and flab == "S2_sos" and guard == 1e9))

    # ---------- DECISIVE cell ----------
    dec = sel(prim, cell="B", fam="S2_sos", guard=1e9)
    print("\n" + "=" * 110)
    print("DECISIVE CELL — S2_sos long, cell B (flat), guard 1 ty VND, COST-PRIMARY, NET")
    print("=" * 110)
    m_dec = line("DECISIVE", dec)
    nb_dec = null_books(dec, frames_np, COST_PRIMARY)
    show_null("DECISIVE", nb_dec)

    print("\n  -- exit-reason mix (decisive cell) --")
    rc = pd.Series([t["reason"] for t in dec]).value_counts()
    print("    " + " · ".join(f"{k}={v}" for k, v in rc.items()))

    print("\n  -- halves (bar 4) --")
    halves = {}
    for h in ("H1_2004-2015", "H2_2015-2026"):
        halves[h] = line(f"{h}", [t for t in dec if t["half"] == h], rows,
                         leg="L1_half", cohort="ALL", guard="1 ty PRIMARY", cell="B",
                         family=f"S2_sos::{h}", cost="PRIMARY", decisive=0)

    print("\n  -- L2 cohorts (survivorship control) --")
    for co in ("HSX", "HNX+UPCOM", "DELISTED"):
        line(f"cohort {co}", sel(dec, cohort=co), rows, leg="L2_cohort", cohort=co,
             guard="1 ty PRIMARY", cell="B", family="S2_sos", cost="PRIMARY", decisive=0)

    print("\n  -- L3 cost bracket (same trades, re-costed) --")
    for cost, clab in ((COST_ZERO, "ZERO"), (COST_PRIMARY, "PRIMARY 15/25"),
                       (COST_BRACKET, "BRACKET 25/25"), (COST_2X, "2X 30/50")):
        line(f"cost {clab}", sel(costed(prim_all, cost), cell="B", fam="S2_sos", guard=1e9),
             rows, leg="L3_cost", cohort="ALL", guard="1 ty PRIMARY", cell="B",
             family="S2_sos", cost=clab, decisive=0)

    print("\n  -- L5 guard legs --")
    for guard, tag in GUARDS:
        line(f"guard {tag}", sel(prim, cell="B", fam="S2_sos", guard=guard), rows,
             leg="L5_guard", cohort="ALL", guard=tag, cell="B", family="S2_sos",
             cost="PRIMARY", decisive=0)

    print("\n  -- L4/L6/L9 execution legs (cell B, S2, 1 ty, PRIMARY cost) --")
    for name in ("L4_delay+1", "L6_longs_only_book", "L9_no_settle", "L9_no_limits",
                 "L9_crypto_exec"):
        t2 = costed([t for t in raw[name] if t["fam"] in ("S1_spring", "S2_sos") and t["dir"] == 1],
                    COST_PRIMARY)
        sub = sel(t2, cell="B", fam="S2_sos", guard=1e9)
        m = line(f"{name}", sub, rows, leg=name, cohort="ALL", guard="1 ty PRIMARY",
                 cell="B", family="S2_sos", cost="PRIMARY", decisive=0)
        if name in ("L4_delay+1", "L6_longs_only_book"):
            show_null(name, null_books(sub, frames_np, COST_PRIMARY))

    print("\n  -- L7 VNINDEX market-state lens (sensitivity, cannot create the verdict) --")
    for mc in ("M-FLAT", "M-LONG", "NA"):
        line(f"VNINDEX {mc}", sel(prim, cell=None, fam="S2_sos", guard=1e9, mcell=mc), rows,
             leg="L7_vnindex", cohort="ALL", guard="1 ty PRIMARY", cell="ALL",
             family=f"S2_sos::{mc}", cost="PRIMARY", decisive=0)
    for mc in ("M-FLAT", "M-LONG"):
        line(f"VNINDEX {mc} x cell B", sel(prim, cell="B", fam="S2_sos", guard=1e9, mcell=mc),
             rows, leg="L7_vnindex", cohort="ALL", guard="1 ty PRIMARY", cell="B",
             family=f"S2_sos::{mc}", cost="PRIMARY", decisive=0)

    print("\n  -- diagnostics: leave-top-name-out + era breakdown + vnindex 3-state (cell B) --")
    if dec:
        bysym: dict[str, float] = {}
        for t in dec:
            bysym[t["sym"]] = bysym.get(t["sym"], 0.0) + t["frac_net"]
        top = max(bysym, key=bysym.get)
        line(f"B/S2 minus top name ({top})", [t for t in dec if t["sym"] != top], rows,
             leg="DIAG_leave_top", cohort="ALL", guard="1 ty PRIMARY", cell="B",
             family="S2_sos", cost="PRIMARY", decisive=0)
    for era in ("2004-2009", "2010-2014", "2015-2019", "2020-2026"):
        line(f"era {era}", [t for t in dec if t["era"] == era], rows, leg="DIAG_era",
             cohort="ALL", guard="1 ty PRIMARY", cell="B", family=f"S2_sos::{era}",
             cost="PRIMARY", decisive=0)
    for st in ("up", "side", "down", "na"):
        line(f"vnindex_state {st}", [t for t in dec if t["vnstate"] == st], rows,
             leg="DIAG_vnstate", cohort="ALL", guard="1 ty PRIMARY", cell="B",
             family=f"S2_sos::{st}", cost="PRIMARY", decisive=0)

    print("\n  -- L8 benchmark context --")
    names = sorted({t["sym"] for t in dec})
    cagrs = []
    for s in names:
        d = frames[s]["d"]["close"]
        yrs = (d.index[-1] - d.index[0]).days / 365.25
        if yrs > 1 and d.iloc[0] > 0:
            cagrs.append((d.iloc[-1] / d.iloc[0]) ** (1 / yrs) - 1)
    vi_y = (vnindex.index[-1] - vnindex.index[0]).days / 365.25
    print(f"    EW buy-and-hold CAGR of the {len(cagrs)} signalling names (own full window): "
          f"median {np.median(cagrs):+.2%} · mean {np.mean(cagrs):+.2%}")
    print(f"    VNINDEX CAGR {vnindex.index[0].date()}..{vnindex.index[-1].date()} "
          f"({vi_y:.1f}y): {(float(vnindex.iloc[-1])/float(vnindex.iloc[0]))**(1/vi_y)-1:+.2%}")

    # ================= FROZEN JUDGMENT (PREREG §8) =================
    print("\n" + "=" * 110)
    print("FROZEN JUDGMENT RULE (PREREG §8)")
    print("=" * 110)
    n_ok = m_dec.get("n", 0) >= 30
    pf_ok = m_dec.get("pf_net", 0) > 1.3
    ex_ok = m_dec.get("expR_net", -9) > 0.30
    h1, h2 = halves["H1_2004-2015"], halves["H2_2015-2026"]
    half_incon = (h1.get("n", 0) < 15) or (h2.get("n", 0) < 15)
    half_ok = (not half_incon) and h1.get("expR_net", -9) > 0 and h2.get("expR_net", -9) > 0
    null_ok = bool(nb_dec.get("n")) and nb_dec.get("excess", -9) > 0 and nb_dec.get("p", 1) <= 0.10
    strip_ok = (bool(nb_dec.get("n"))
                and nb_dec.get("actual_strip", -9) > nb_dec.get("null_strip_mean", 9)
                and nb_dec.get("p_strip", 1) <= 0.10)
    crit = [("1 n>=30", n_ok, m_dec.get("n", 0)),
            ("2 PF_net>1.3", pf_ok, round(m_dec.get("pf_net", float("nan")), 3)),
            ("3 expR_net>+0.30", ex_ok, round(m_dec.get("expR_net", float("nan")), 3)),
            ("4 both halves >0", half_ok,
             f"H1 n={h1.get('n',0)} expRn={h1.get('expR_net',float('nan')):+.3f} | "
             f"H2 n={h2.get('n',0)} expRn={h2.get('expR_net',float('nan')):+.3f}"
             + (" [HALF-INCONCLUSIVE]" if half_incon else "")),
            ("5 beats drift null (p<=0.10)", null_ok,
             f"excess={nb_dec.get('excess',float('nan')):+.3f} p={nb_dec.get('p',float('nan')):.3f}"),
            ("6 crash-strip vs null (p<=0.10)", strip_ok,
             f"strip={nb_dec.get('actual_strip',float('nan')):+.3f} vs "
             f"null {nb_dec.get('null_strip_mean',float('nan')):+.3f} "
             f"p={nb_dec.get('p_strip',float('nan')):.3f}")]
    for lab, ok, val in crit:
        print(f"  [{'PASS' if ok else 'FAIL'}] {lab:34s} {val}")
    all_ok = all(c[1] for c in crit)
    kill = n_ok and (m_dec.get("expR_net", -9) <= 0 or m_dec.get("pf_gross", 0) <= 1.0)
    verdict = "PROMISING" if all_ok else ("KILL" if kill else "PARKED")
    print(f"\n  VERDICT = {verdict}")
    if verdict == "KILL":
        print("  (kill-type MUST be assigned in FINDINGS.md — ARCHITECTURE §E)")

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "results.csv", index=False)
    print(f"\n[write] {OUT/'results.csv'} rows={len(df)}")
    ev = pd.DataFrame(sel(prim, guard=0.0))
    ev.to_csv(OUT / "per_event.csv", index=False)
    print(f"[write] {OUT/'per_event.csv'} rows={len(ev)}")
    with open(OUT / "null_summary.txt", "w") as fh:
        fh.write(repr(nb_dec) + "\n")
    print(f"[write] {OUT/'null_summary.txt'}")


if __name__ == "__main__":
    main()
