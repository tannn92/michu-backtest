"""second-listing-2026-08 — event study: HL lists a perp for a coin ALREADY trading
on Binance (Shleifer-1986 demand-curve test on a SECOND venue).

Implements PREREG.txt EXACTLY. Run once:
  PYTHONPATH=. .venv/bin/python research/second-listing-2026-08/listing_study.py

Determinism for QA repro:
  RNG_PSEUDO = np.random.default_rng(20260830) — consumed in a fixed traversal:
      for window in [W1, W2, W3, W4]:  for event in sorted(coin, day0):  draw K=5
  RNG_BOOT   = np.random.default_rng(20260830) — a SEPARATE generator, RE-SEEDED at
      the start of each window, then B=2000 replicates in order.
Split convention: events ordered by (day0, coin); HALF-1 = positions [0, n//2),
HALF-2 = [n//2, n)  (odd n -> the later half is the larger one).
ADV tier: LOW = adv30 < median(adv30 of that window's sample), HIGH = >= median.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alpha-lab"))
import alpha_lib as al  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COVERAGE = os.path.join(HERE, "..", "hl-native-panel-2026-08", "coverage.csv")
HL_PANEL_START = pd.Timestamp("2023-02-26")
CENSOR_CUTOFF = HL_PANEL_START + pd.Timedelta(days=30)   # 2023-03-28
MIN_PRIOR_DAYS = 60          # S3: Binance history strictly before the HL listing
COV_FRAC = 0.80              # S4
PSEUDO_K = 5
PSEUDO_MIN_GAP = 180         # days from the real event
B_BOOT = 2000
SEED = 20260830

WINDOWS = [("W1_pre_m30_m1", -30, -1),
           ("W2_evt_0_p5", 0, 5),
           ("W3_p6_p30", 6, 30),
           ("W4_p31_p90", 31, 90)]
POST_WINDOWS = {"W2_evt_0_p5", "W3_p6_p30", "W4_p31_p90"}


# ------------------------------------------------------------------ mapping
def map_symbol(coin: str, bn_syms: set[str]) -> str | None:
    """Frozen HL-coin -> Binance-symbol rule (PREREG §4)."""
    if f"{coin}USDT" in bn_syms:
        return f"{coin}USDT"
    if coin.startswith("k"):
        core = coin[1:]
        for cand in (f"1000{core}USDT", f"{core}USDT"):
            if cand in bn_syms:
                return cand
    return None


# ------------------------------------------------------------------ windows
def window_series(ar: pd.Series, a: int, b: int) -> tuple[pd.Series, pd.Series]:
    """(CAR_at_t, coverage_count_at_t) for window [t+a, t+b]; NaN if window
    falls outside the panel."""
    L = b - a + 1
    car = ar.rolling(L, min_periods=1).sum().shift(-b)
    cov = ar.notna().astype(float).rolling(L).sum().shift(-b)
    return car, cov


def med(v) -> float:
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else float("nan")


def summarize(vals: np.ndarray) -> tuple[int, float, float]:
    v = np.asarray(vals, dtype=float)
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return 0, float("nan"), float("nan")
    return len(v), float(np.median(v)), float(np.mean(v))


def main() -> None:
    print("=" * 78)
    print("second-listing-2026-08 — HL second-venue listing event study on Binance prices")
    print("=" * 78)

    # ---------------------------------------------------------------- panel
    panel = al.load_panel(fields=("close", "qvol"))
    base = al.build_base(panel)
    close, qvol = panel["close"], panel["qvol"]
    ret, mkt = base.ret, base.mkt
    panel_end = ret.index[-1]
    print(f"\n[panel] Binance 684-perp: {ret.shape[1]} syms, {ret.shape[0]} calendar days, "
          f"{ret.index[0].date()} -> {panel_end.date()}")
    print(f"[panel] PIT top-50 members/day (2024+): {base.member.sum(axis=1).loc['2024':].mean():.1f}")

    AR = ret.sub(mkt, axis=0)          # market-adjusted (excess vs EW top-50)

    # ---------------------------------------------------------------- events
    cov = pd.read_csv(COVERAGE)
    cov["first"] = pd.to_datetime(cov["first"])
    n_all = len(cov)
    cov_c = cov[cov["first"] >= CENSOR_CUTOFF].copy()
    n_censor = n_all - len(cov_c)
    bn_syms = set(ret.columns)
    cov_c["sym"] = [map_symbol(c, bn_syms) for c in cov_c["coin"]]
    n_nomap = int(cov_c["sym"].isna().sum())
    nomap = sorted(cov_c.loc[cov_c["sym"].isna(), "coin"])
    cov_c = cov_c[cov_c["sym"].notna()].copy()

    prior_ok, events = [], []
    for _, r in cov_c.iterrows():
        sym, d0 = r["sym"], r["first"]
        n_prior = int(close[sym].loc[close.index < d0].notna().sum())
        prior_ok.append(n_prior)
        if n_prior >= MIN_PRIOR_DAYS:
            events.append(dict(coin=r["coin"], sym=sym, day0=d0, n_prior=n_prior))
    n_shorthist = len(cov_c) - len(events)
    events = sorted(events, key=lambda e: (e["coin"], e["day0"]))

    print(f"\n[sample] HL coins in coverage.csv          : {n_all}")
    print(f"[sample] dropped LEFT-CENSORED (first < {CENSOR_CUTOFF.date()}): {n_censor}")
    print(f"[sample] dropped no Binance perp           : {n_nomap}  {nomap}")
    print(f"[sample] dropped <{MIN_PRIOR_DAYS}d Binance history before HL: {n_shorthist}")
    print(f"[sample] EVENTS surviving S1-S3            : {len(events)}")
    d0s = pd.Series([e["day0"] for e in events])
    print(f"[sample] event dates {d0s.min().date()} -> {d0s.max().date()}; "
          f"distinct listing dates: {d0s.nunique()}")
    span_m = (d0s.max() - d0s.min()).days / 30.4375
    print(f"[sample] event flow: {len(events)/span_m:.2f} events/month over {span_m:.1f} months")

    # ADV30 at D-1 (PIT) + prior-close counts, per event
    prior_cnt = {s: close[s].notna().cumsum().shift(1) for s in {e["sym"] for e in events}}
    for e in events:
        s, d0 = e["sym"], e["day0"]
        w = qvol[s].loc[d0 - pd.Timedelta(days=30): d0 - pd.Timedelta(days=1)]
        e["adv30"] = float(w.mean()) if w.notna().sum() >= 20 else float("nan")

    # ---------------------------------------------------------------- CAR series per coin/window
    car_s, cov_s = {}, {}
    for name, a, b in WINDOWS:
        for sym in {e["sym"] for e in events}:
            car_s[(name, sym)], cov_s[(name, sym)] = window_series(AR[sym], a, b)

    rng_pseudo = np.random.default_rng(SEED)
    rows, detail = [], []
    pseudo_store: dict[str, dict[str, list[float]]] = {}

    for name, a, b in WINDOWS:
        L = b - a + 1
        need = COV_FRAC * L
        real, keep = [], []
        for e in events:
            sym, d0 = e["sym"], e["day0"]
            c, cv = car_s[(name, sym)], cov_s[(name, sym)]
            if d0 not in c.index:
                continue
            if not (pd.notna(cv.loc[d0]) and cv.loc[d0] >= need):
                continue
            val = float(c.loc[d0])
            real.append(val)
            keep.append(e)
            detail.append(dict(window=name, coin=e["coin"], sym=sym,
                               day0=d0.date(), car=val, adv30=e["adv30"]))
        real = np.array(real, dtype=float)

        # ---- pseudo events (same coin, >=180d from the real event)
        pstore: dict[str, list[float]] = {}
        for e in keep:
            sym, d0 = e["sym"], e["day0"]
            c, cv = car_s[(name, sym)], cov_s[(name, sym)]
            pc = prior_cnt[sym]
            idx = c.index
            ok = (cv.values >= need) & np.isfinite(c.values)
            ok &= (pc.reindex(idx).fillna(0).values >= MIN_PRIOR_DAYS)
            ok &= np.abs((idx - d0).days.values) >= PSEUDO_MIN_GAP
            cand = c.values[ok]
            cand = cand[np.isfinite(cand)]
            if len(cand) == 0:
                pstore[f"{e['coin']}|{d0.date()}"] = []
                continue
            k = min(PSEUDO_K, len(cand))
            pick = rng_pseudo.choice(len(cand), size=k, replace=False)
            pstore[f"{e['coin']}|{d0.date()}"] = [float(cand[i]) for i in pick]
        pseudo_store[name] = pstore

        pooled = np.array([v for lst in pstore.values() for v in lst], dtype=float)
        n_r, med_r, mean_r = summarize(real)
        n_p, med_p, mean_p = summarize(pooled)
        n_coins_wo_pseudo = sum(1 for v in pstore.values() if not v)

        # ---- randomization test (coin composition preserved)
        keys = [f"{e['coin']}|{e['day0'].date()}" for e in keep]
        keys = [k for k in keys if pstore.get(k)]
        rng_boot = np.random.default_rng(SEED)
        if keys and n_r:
            mat = [np.array(pstore[k]) for k in keys]
            null = np.empty(B_BOOT)
            for i in range(B_BOOT):
                null[i] = np.median([m[rng_boot.integers(len(m))] for m in mat])
            p_one = float((null >= med_r).mean() if med_r > 0 else (null <= med_r).mean())
        else:
            null, p_one = np.array([]), float("nan")

        clears = (p_one < 0.05
                  and np.sign(med_r - med_p) == np.sign(med_r)
                  and abs(med_r - med_p) >= 0.01)

        # ---- splits
        order = sorted(keep, key=lambda e: (e["day0"], e["coin"]))
        pos = {id(e): i for i, e in enumerate(order)}
        half = len(order) // 2
        h1 = np.array([real[j] for j, e in enumerate(keep) if pos[id(e)] < half])
        h2 = np.array([real[j] for j, e in enumerate(keep) if pos[id(e)] >= half])
        adv = np.array([e["adv30"] for e in keep], dtype=float)
        med_adv = np.nanmedian(adv) if np.isfinite(adv).any() else np.nan
        lo = real[np.isfinite(adv) & (adv < med_adv)]
        hi = real[np.isfinite(adv) & (adv >= med_adv)]

        # ---- de-cluster: one observation per distinct listing DATE
        bydate: dict[pd.Timestamp, list[float]] = {}
        for j, e in enumerate(keep):
            bydate.setdefault(e["day0"], []).append(real[j])
        clustered = np.array([np.median(v) for v in bydate.values()], dtype=float)
        n_c, med_c, mean_c = summarize(clustered)

        # ---- per-year (descriptive, kill-only)
        yr: dict[int, list[float]] = {}
        for j, e in enumerate(keep):
            yr.setdefault(e["day0"].year, []).append(real[j])

        print("\n" + "-" * 78)
        print(f"[{name}]  window [{a:+d},{b:+d}]  L={L}d  coverage>= {need:.0f}/{L} days")
        print(f"  REAL      n={n_r:3d}  median {med_r*100:+7.2f}%   mean {mean_r*100:+7.2f}%")
        print(f"  PSEUDO    n={n_p:4d} (K<={PSEUDO_K}/event, {n_coins_wo_pseudo} events w/o any) "
              f" median {med_p*100:+7.2f}%   mean {mean_p*100:+7.2f}%")
        print(f"  LIFT      real-median - pseudo-median = {(med_r-med_p)*100:+7.2f} pp   "
              f"randomization p(one-sided) = {p_one:.4f}   CLEARS-CONTROL = {clears}")
        print(f"  DE-CLUSTER (median over {n_c} distinct listing dates): "
              f"{med_c*100:+7.2f}%   mean {mean_c*100:+7.2f}%")
        print(f"  HALF-1 (early) n={len(h1):3d} median {med(h1)*100:+7.2f}%   "
              f"HALF-2 (late) n={len(h2):3d} median {med(h2)*100:+7.2f}%   "
              f"same-sign = {np.sign(med(h1)) == np.sign(med(h2)) and med(h1) != 0}")
        print(f"  ADV-LOW  n={len(lo):3d} median {med(lo)*100:+7.2f}%   "
              f"ADV-HIGH n={len(hi):3d} median {med(hi)*100:+7.2f}%   "
              f"(split at ADV30 median {med_adv:,.0f} USDT)")
        print("  BY-YEAR   " + "  ".join(
            f"{y}: n={len(v)} med {med(v)*100:+.2f}%" for y, v in sorted(yr.items())))

        def _row(scope, n, med, mean, **kw):
            return dict(window=name, w_lo=a, w_hi=b, scope=scope, n=n,
                        median_car=round(med, 6) if np.isfinite(med) else np.nan,
                        mean_car=round(mean, 6) if np.isfinite(mean) else np.nan, **kw)

        rows.append(_row("real", n_r, med_r, mean_r, p_rand=round(p_one, 4),
                         lift_pp=round((med_r - med_p) * 100, 3), clears_control=clears))
        rows.append(_row("pseudo", n_p, med_p, mean_p, p_rand=np.nan,
                         lift_pp=np.nan, clears_control=""))
        rows.append(_row("declustered", n_c, med_c, mean_c, p_rand=np.nan,
                         lift_pp=np.nan, clears_control=""))
        rows.append(_row("half1_early", len(h1), *summarize(h1)[1:], p_rand=np.nan,
                         lift_pp=np.nan, clears_control=""))
        rows.append(_row("half2_late", len(h2), *summarize(h2)[1:], p_rand=np.nan,
                         lift_pp=np.nan, clears_control=""))
        rows.append(_row("adv_low", len(lo), *summarize(lo)[1:], p_rand=np.nan,
                         lift_pp=np.nan, clears_control=""))
        rows.append(_row("adv_high", len(hi), *summarize(hi)[1:], p_rand=np.nan,
                         lift_pp=np.nan, clears_control=""))
        for y, v in sorted(yr.items()):
            rows.append(_row(f"year_{y}", len(v), *summarize(np.array(v))[1:],
                             p_rand=np.nan, lift_pp=np.nan, clears_control=""))

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, "results.csv"), index=False)
    pd.DataFrame(detail).to_csv(os.path.join(HERE, "events_detail.csv"), index=False)

    # ---------------------------------------------------------------- verdict
    print("\n" + "=" * 78)
    print("VERDICT (frozen rule, PREREG §9)")
    print("=" * 78)
    passed = []
    for name, a, b in WINDOWS:
        if name not in POST_WINDOWS:
            continue
        r = df[(df.window == name) & (df.scope == "real")].iloc[0]
        h1m = df[(df.window == name) & (df.scope == "half1_early")].iloc[0].median_car
        h2m = df[(df.window == name) & (df.scope == "half2_late")].iloc[0].median_car
        dcm = df[(df.window == name) & (df.scope == "declustered")].iloc[0].median_car
        a_mag = abs(r.median_car) >= 0.02
        b_sign = (np.sign(h1m) == np.sign(h2m)) and h1m != 0 and h2m != 0
        c_ctl = bool(r.clears_control)
        d_dec = not (np.sign(dcm) != np.sign(r.median_car) or abs(dcm) < 0.01)
        ok = a_mag and b_sign and c_ctl and d_dec
        print(f"  {name}: (a)|median|>=2% {a_mag} [{r.median_car*100:+.2f}%]  "
              f"(b)both-halves-same-sign {b_sign}  (c)clears-control {c_ctl}  "
              f"(d)survives-decluster {d_dec}  => {'PASS' if ok else 'fail'}")
        if ok:
            passed.append(name)
    print(f"\n  VERDICT = {'PHENOMENON-REAL (ceiling FORWARD-ONLY)' if passed else 'NULL'}"
          f"{'  windows: ' + ','.join(passed) if passed else ''}")

    print("\n[tradability note] event flow "
          f"{len(events)/span_m:.2f}/month; taker cost 6.5bps/side => ~13bps round trip.")


if __name__ == "__main__":
    main()
