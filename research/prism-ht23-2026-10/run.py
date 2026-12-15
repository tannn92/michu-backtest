"""H-T2 (thinning node ladder → fade to the near edge of the next node) and H-T3 (price-level
Unaccepted → revisit), per PREREG.md (sha in PREREG.sha256). Reuses research/prism-claims-2026-09
(claims.py data/feats, harness.py run_book / draw_null / eligible / geometry / non_overlap) and
hlbot/signals/prism_claims.py (_range_matrix, c1_signals, staircase) unchanged.
Histogram = time-at-price over the 89-bar window [t−88, t] on the prism-claims bin grid."""
from __future__ import annotations

import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prism-claims-2026-09"))
import claims as C  # noqa: E402
import harness as H  # noqa: E402
from claims import DOWN, MAJORS, UP  # noqa: E402
from hlbot.signals import prism_claims as PC  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
W, NODE_MULT, CORE, BG_IN, BG_OUT, EXT_FRAC, THIN_MED, VAC = 89, 1.5, 2, 2, 8, 0.5, 0.3, 3
TOP_RATIO, DEDUPE, HOR, SL_ATR = 0.5, 10, 40, 0.35
U_EVERY, U_MIN_SINCE, U_DMIN, U_DMAX, REV_TOL = 10, 10, 1.0, 6.0, 0.5
TFS, PERIODS = ("1d", "4h"), ("FULL", "TRAIN", "TEST")
N_BOOT = 2000
_K = np.zeros(2 * BG_OUT + 1)
_K[:BG_OUT - BG_IN + 1] = 1.0
_K[BG_OUT + BG_IN:] = 1.0
_K /= _K.sum()


# --------------------------------------------------------------------------- histogram
class Hist:
    """Time-at-price over [t−W+1, t] via a cumulative range matrix (bins × bars)."""

    def __init__(self, f: PC.Feats) -> None:
        self.f = f
        self.R = PC._range_matrix(f)
        self.cs = np.cumsum(self.R, axis=1, dtype=np.int32)
        cb = np.floor(np.log(f.c) / f.step).astype(np.int64) - f.k0
        self.cb = np.clip(cb, 0, self.R.shape[0] - 1)

    def T(self, t: int) -> np.ndarray:
        return (self.cs[:, t] - (self.cs[:, t - W] if t >= W else 0)).astype(float)

    def price(self, edge_bin: float) -> float:
        return float(np.exp((self.f.k0 + edge_bin) * self.f.step))


def nodes(T: np.ndarray) -> tuple[list[tuple[int, int, int, float]], np.ndarray]:
    """[(peak, ext_lo, ext_hi, height)] sorted by price (bins of T), and the Thin mask."""
    nb = len(T)
    pad = np.concatenate([np.zeros(BG_OUT), T, np.zeros(BG_OUT)])
    bg = np.convolve(pad, _K[::-1], mode="valid")
    mx = T.copy()
    for s in range(1, CORE + 1):
        mx[s:] = np.maximum(mx[s:], T[:-s])
        mx[:-s] = np.maximum(mx[:-s], T[s:])
    pk = (T > 0) & (T >= mx) & (T >= NODE_MULT * bg)
    pk[1:] &= ~pk[:-1] | (T[1:] != T[:-1])            # equal adjacent peaks → keep the lowest
    cand = []
    for i in np.flatnonzero(pk):
        lo = hi = i
        thr = EXT_FRAC * T[i]
        while lo > 0 and T[lo - 1] >= thr:
            lo -= 1
        while hi < nb - 1 and T[hi + 1] >= thr:
            hi += 1
        cand.append((int(i), lo, hi, float(T[i])))
    acc: list[tuple[int, int, int, float]] = []
    for c in sorted(cand, key=lambda x: -x[3]):        # overlapping extents → keep the taller
        if all(c[2] < a[1] or c[1] > a[2] for a in acc):
            acc.append(c)
    nz = T[T > 0]
    thin = (T > 0) & (T <= THIN_MED * np.median(nz)) if len(nz) else np.zeros(nb, bool)
    return sorted(acc), thin | ((T == 0) & False)


def run_len(mask: np.ndarray) -> int:
    best = cur = 0
    for x in mask:
        cur = cur + 1 if x else 0
        best = max(best, cur)
    return best


def ladder(hs: Hist, t: int, d: int) -> float:
    """Target price (near edge of N_b) if the ladder in direction d holds at t, else NaN."""
    T = hs.T(t)
    nz = np.flatnonzero(T > 0)
    if len(nz) < 10:
        return np.nan
    nd, thin = nodes(T)
    if len(nd) < 3:
        return np.nan
    ci = hs.cb[t]
    if d == UP:
        top, b, c = nd[-1], nd[-2], nd[-3]
        if not (top[1] <= ci <= top[2]):
            return np.nan
        gap = thin[b[2] + 1:top[1]]
        edge = b[2] + 1                                   # upper edge of N_b
    else:
        top, b, c = nd[0], nd[1], nd[2]
        if not (top[1] <= ci <= top[2]):
            return np.nan
        gap = thin[top[2] + 1:b[1]]
        edge = b[1]                                       # lower edge of N_b
    if not (c[3] > b[3] > top[3] and top[3] <= TOP_RATIO * b[3]):
        return np.nan
    if run_len(gap) < VAC:
        return np.nan
    return hs.price(edge)


# --------------------------------------------------------------------------- books
def book(f, fcum, t, side, s_atr, d_atr) -> pd.DataFrame:
    tr = H.run_book(f, fcum, np.asarray(t, int), np.asarray(side, int), np.asarray(s_atr, float),
                    np.asarray(d_atr, float))
    df = pd.DataFrame({"t": t, "side": side, "s_atr": s_atr, "d_atr": d_atr, **tr})
    return df[np.isfinite(df.gross)].sort_values("entry_ts").reset_index(drop=True)


def book_null(f, fcum, tb: pd.DataFrame) -> np.ndarray:
    """Per trade: mean net R of N_NULL same-state, same-period random bars, same geometry."""
    out = np.full(len(tb), np.nan)
    if not len(tb):
        return out
    t = tb.t.to_numpy(int)
    per, st = H.period_of(f.ts[t]), f.up[t].astype(int)
    for pd_ in ("TRAIN", "TEST"):
        for s_ in (0, 1):
            sel = np.flatnonzero((per == pd_) & (st == s_))
            if not len(sel):
                continue
            el = H.eligible(f, pd_, 1, state=s_)
            if len(el) < 5:
                continue
            rng = H.rng_for("ht2book", f.tf, pd_, s_, len(sel))
            picks = rng.choice(el, size=(len(sel), H.N_NULL)).ravel()
            rep = lambda c: np.repeat(tb[c].to_numpy(float)[sel], H.N_NULL)  # noqa: E731
            nr = H.run_book(f, fcum, picks, np.repeat(tb.side.to_numpy(int)[sel], H.N_NULL),
                            rep("s_atr"), rep("d_atr"))
            r = (nr["gross"] - 2 * H.FEE * 1e-4 - nr["fund"]) / nr["r_pct"]
            out[sel] = np.nanmean(r.reshape(len(sel), H.N_NULL), axis=1)
    return out


def r_net(df: pd.DataFrame) -> np.ndarray:
    return ((df.gross - 2 * H.FEE * 1e-4 - df.fund) / df.r_pct).to_numpy(float)


# --------------------------------------------------------------------------- per symbol
def sym_job(args) -> dict:
    sym, tf = args
    f = C.feats(sym, tf)
    fcum = C.funding_cum(sym, tf)
    fw = H.Fwd(f, (20, HOR))
    hs = Hist(f)
    out: dict = {}
    hh10 = pd.Series(f.h).rolling(10, min_periods=10).max().to_numpy(float)
    ll10 = pd.Series(f.lo).rolling(10, min_periods=10).min().to_numpy(float)
    nxt_o = np.concatenate([f.o[1:], [np.nan]])

    # ---- H-T2 (A) standalone
    ev = []
    for d in (UP, DOWN):
        last = -10 ** 9
        for t in np.flatnonzero(f.warm & (np.arange(f.n) >= W) & (np.arange(f.n) < f.n - 2)):
            if t - last < DEDUPE:
                continue
            tgt = ladder(hs, t, d)
            if not np.isfinite(tgt):
                continue
            last = t
            ev.append((int(t), d, tgt))
    ev = pd.DataFrame(ev, columns=["t", "dir", "target"])
    if len(ev):
        t = ev.t.to_numpy(int)
        d = ev.dir.to_numpy(int)
        a = f.atr[t]
        stop = np.where(d == UP, hh10[t] + SL_ATR * a, ll10[t] - SL_ATR * a)
        ent = nxt_o[t]
        ev["s_atr"] = (stop - ent) * d / a
        ev["d_atr"] = (ent - ev.target.to_numpy()) * d / a
        ev["lvl_atr"] = (f.c[t] - ev.target.to_numpy()) * d / a
        ev["hit40"] = fw.revisit(t, ev.target.to_numpy(), d, HOR, 0.0)
        nm = H.draw_null(f, fw, t, d, ev.lvl_atr.to_numpy(), HOR, "N2", 0.0, False, "HT2")
        ev["null40"] = np.nanmean(nm, axis=1)
        ev = ev[(ev.lvl_atr > 0)].reset_index(drop=True)
        tb = book(f, fcum, ev.t.to_numpy(), -ev.dir.to_numpy(), ev.s_atr.to_numpy(),
                  ev.d_atr.to_numpy())
        tb = H.non_overlap(tb)
        tb["R"] = r_net(tb)
        tb["nullR"] = book_null(f, fcum, tb)
        out["ht2_ev"], out["ht2_book"] = ev.assign(ts=f.ts[ev.t]), tb.assign(ts=f.ts[tb.t])

    # ---- STAIR price-only books
    st = []
    for th in C.STAIR_THETAS:
        s = C.staircase_signals(f, th)
        if not len(s):
            continue
        s_atr, d_atr, side = H.geometry(f, s)
        tb = H.non_overlap(book(f, fcum, s.t.to_numpy(int), side, s_atr, d_atr))
        tb["R"], tb["theta"] = r_net(tb), th
        st.append(tb.assign(ts=f.ts[tb.t]))
    if st:
        out["stair"] = pd.concat(st, ignore_index=True)

    # ---- H-T2 (B) nested on C1 V0
    sig = PC.c1_signals(f)
    v0 = sig[(sig.variant == "V0") & (sig.k >= 3) & (sig.t < f.n)].reset_index(drop=True)
    if len(v0):
        s_atr, d_atr, side = H.geometry(f, v0)
        tb = H.non_overlap(book(f, fcum, v0.t.to_numpy(int), side, s_atr, d_atr))
        tb["R"] = r_net(tb)
        tb["ladder"] = [np.isfinite(ladder(hs, int(t), int(-s))) if t >= W else False
                        for t, s in zip(tb.t, tb.side)]
        out["c1v0"] = tb.assign(ts=f.ts[tb.t])

    # ---- H-T3 price-level Unaccepted
    rows = []
    cb = hs.cb
    for t in np.flatnonzero(f.warm & (np.arange(f.n) % U_EVERY == 0) & (np.arange(f.n) >= W)
                            & (np.arange(f.n) + HOR < f.n)):
        T = hs.T(t)
        nz = T[T > 0]
        if len(nz) < 10:
            continue
        thin = (T > 0) & (T <= THIN_MED * np.median(nz))
        closes = np.bincount(cb[t - W + 1:t + 1], minlength=len(T))[:len(T)]
        rev = hs.R[:, t - W + 1:t + 1][:, ::-1] > 0
        since = np.where(rev.any(axis=1), rev.argmax(axis=1), 10 ** 6)
        lvl = np.exp((f.k0 + np.arange(len(T)) + 0.5) * f.step)
        dist = (lvl - f.c[t]) / f.atr[t]
        unacc = thin & (closes <= 1) & (since >= U_MIN_SINCE) & (since < 10 ** 6)
        revis = (~thin) & (T > 0) & (closes >= 2)
        for sgn, dd in ((1, DOWN), (-1, UP)):              # level above → dd DOWN; below → UP
            sd = dist * sgn
            ok = unacc & (sd >= U_DMIN) & (sd <= U_DMAX)
            if not ok.any():
                continue
            i = np.flatnonzero(ok)[np.argmin(sd[ok])]
            rr = revis & (np.abs(sd - sd[i]) <= REV_TOL) & (sd > 0)
            j = np.flatnonzero(rr)[np.argmin(np.abs(sd[rr] - sd[i]))] if rr.any() else -1
            rows.append({"t": int(t), "dir": dd, "level": lvl[i], "d": float(sd[i]),
                         "rev_level": lvl[j] if j >= 0 else np.nan})
    u = pd.DataFrame(rows)
    if len(u):
        t, d = u.t.to_numpy(int), u.dir.to_numpy(int)
        for h_ in (20, HOR):
            u[f"hit{h_}"] = fw.touch(t, u.level.to_numpy(), h_)
            u[f"rev{h_}"] = np.where(np.isfinite(u.rev_level), fw.touch(
                t, np.nan_to_num(u.rev_level.to_numpy(), nan=0.0), h_), np.nan)
            nm = H.draw_null(f, fw, t, d, u.d.to_numpy(), h_, "N2", 0.0, True, f"HT3{h_}")
            u[f"null{h_}"] = np.nanmean(nm, axis=1)
        out["ht3"] = u.assign(ts=f.ts[t])
    return {k: v.assign(sym=sym, tf=tf) for k, v in out.items()}


# --------------------------------------------------------------------------- report
def pmask(ts: pd.Series, per: str) -> pd.Series:
    return pd.Series(C.period_mask(ts.to_numpy(np.int64), per), index=ts.index)


def cboot(vals: np.ndarray, syms: np.ndarray, seed: int) -> tuple[float, float]:
    ok = np.isfinite(vals)
    vals, syms = vals[ok], syms[ok]
    if len(vals) < 5:
        return np.nan, np.nan
    us = np.unique(syms)
    groups = [vals[syms == s] for s in us]
    sums = np.array([g.sum() for g in groups])
    cnts = np.array([len(g) for g in groups])
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(us), (N_BOOT, len(us)))
    m = sums[pick].sum(1) / cnts[pick].sum(1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def ladder_summary(A: dict) -> pd.DataFrame:
    rows = []
    for tf in TFS:
        for pool in ("ALL", "MAJORS"):
            for per in PERIODS:
                def sel(df):
                    if df is None or not len(df):
                        return df
                    m = (df.tf == tf) & pmask(df.ts, per)
                    if pool == "MAJORS":
                        m &= df.sym.isin(MAJORS)
                    return df[m]
                ev, tb, v0, st = (sel(A.get(k)) for k in ("ht2_ev", "ht2_book", "c1v0", "stair"))
                r = {"tf": tf, "pool": pool, "period": per}
                if ev is not None and len(ev):
                    lift = (ev.hit40 - ev.null40).to_numpy()
                    r.update(n_ev=len(ev), hit40=ev.hit40.mean(), null40=ev.null40.mean(),
                             rate_lift=np.nanmean(lift))
                    r["rate_lo"], r["rate_hi"] = cboot(lift, ev.sym.to_numpy(), 1)
                if tb is not None and len(tb):
                    lift = (tb.R - tb.nullR).to_numpy()
                    r.update(n_book=len(tb), expR=tb.R.mean(), nullR=tb.nullR.mean(),
                             book_lift=np.nanmean(lift), hit=(tb.reason == 1).mean(),
                             n_days=tb.ts.floordiv(86_400_000).nunique())
                    r["book_lo"], r["book_hi"] = cboot(lift, tb.sym.to_numpy(), 2)
                    if st is not None and len(st):
                        ns = st.groupby("theta").size()
                        full = A["stair"][(A["stair"].tf == tf)]
                        th = (full.groupby("theta").size() - len(tb)).abs().idxmin()
                        r.update(stair_theta=th, stair_n=int(ns.get(th, 0)),
                                 stair_R=st[st.theta == th].R.mean())
                if v0 is not None and len(v0):
                    yes, no = v0[v0.ladder], v0[~v0.ladder]
                    r.update(v0_n=len(v0), v0_R=v0.R.mean(), v0_ladder_n=len(yes),
                             v0_ladder_R=yes.R.mean() if len(yes) else np.nan,
                             v0_noladder_R=no.R.mean() if len(no) else np.nan)
                    if len(yes) >= 5 and len(no) >= 5:
                        rng = np.random.default_rng(3)
                        a_, b_ = yes.R.to_numpy(), no.R.to_numpy()
                        m = rng.choice(a_, (N_BOOT, len(a_))).mean(1) - \
                            rng.choice(b_, (N_BOOT, len(b_))).mean(1)
                        r["v0_lift_lo"], r["v0_lift_hi"] = np.quantile(m, [0.025, 0.975])
                rows.append(r)
    return pd.DataFrame(rows)


def ht3_summary(U: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for tf in TFS:
        for pool in ("ALL", "MAJORS"):
            for per in PERIODS:
                m = (U.tf == tf) & pmask(U.ts, per)
                if pool == "MAJORS":
                    m &= U.sym.isin(MAJORS)
                g = U[m]
                if not len(g):
                    continue
                r = {"tf": tf, "pool": pool, "period": per, "n": len(g), "d_med": g.d.median()}
                for h_ in (20, HOR):
                    lift = (g[f"hit{h_}"] - g[f"null{h_}"]).to_numpy()
                    gr = g[g[f"rev{h_}"].notna()]
                    r.update({f"hit{h_}": g[f"hit{h_}"].mean(), f"null{h_}": g[f"null{h_}"].mean(),
                              f"lift{h_}": np.nanmean(lift), f"n_rev": len(gr),
                              f"unacc_on_rev{h_}": gr[f"hit{h_}"].mean(),
                              f"rev{h_}": gr[f"rev{h_}"].mean()})
                    r[f"lift{h_}_lo"], r[f"lift{h_}_hi"] = cboot(lift, g.sym.to_numpy(), 4 + h_)
                rows.append(r)
    return pd.DataFrame(rows)


def verdicts(L: pd.DataFrame, S: pd.DataFrame) -> dict:
    q = lambda df, **kw: df[np.logical_and.reduce([df[k] == v for k, v in kw.items()])].iloc[0]  # noqa: E731
    f, tr, te = (q(L, tf="1d", pool="ALL", period=p) for p in PERIODS)
    A = "KILL" if not (f.book_lift > 0 and f.expR > 0) else (
        "PASS" if (tr.expR > 0 and te.expR > 0 and f.book_lo > 0 and f.expR > f.stair_R
                   and f.n_book >= 30) else "INCONCLUSIVE")
    if not f.v0_ladder_n >= 15:
        B = "N-BLOCKED"
    else:
        lift = f.v0_ladder_R - f.v0_noladder_R
        B = "KILL" if not lift > 0 else (
            "PASS" if (f.v0_lift_lo > 0 and tr.v0_ladder_R - tr.v0_noladder_R > 0
                       and te.v0_ladder_R - te.v0_noladder_R > 0) else "INCONCLUSIVE")
    sf, st_, ss = (q(S, tf="1d", pool="ALL", period=p) for p in PERIODS)
    T3 = "PASS" if (sf.lift40 >= 0.10 and st_.lift40_lo > 0 and ss.lift40_lo > 0) else (
        "KILL" if (sf.lift40 < 0.03 or sf.lift40_lo <= 0) else "INCONCLUSIVE")
    return {"H-T2 A standalone": A, "H-T2 B nested C1 V0": B, "H-T3": T3}


def main() -> None:
    jobs = [(s, tf) for tf in TFS for s in C.universe()]
    A: dict[str, list] = {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for res in pool.map(sym_job, jobs):
            for k, v in res.items():
                A.setdefault(k, []).append(v)
    A = {k: pd.concat(v, ignore_index=True) for k, v in A.items()}
    (HERE / "scratch").mkdir(exist_ok=True)
    for k, v in A.items():
        v.to_parquet(HERE / "scratch" / f"{k}.parquet", index=False)
    L = ladder_summary(A)
    S = ht3_summary(A["ht3"])
    L.to_csv(HERE / "results_ht2.csv", index=False)
    S.to_csv(HERE / "results_ht3.csv", index=False)
    v = verdicts(L, S)
    pd.Series(v).to_json(HERE / "verdict.json", indent=1, force_ascii=False)
    print(v)


if __name__ == "__main__":
    main()
