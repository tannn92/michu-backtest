"""PHASE-LENS diagnostic — implements research/alpha-lab/phase-lens/PREREG.txt (frozen
2026-08-29, commit 3376f79) EXACTLY. Hypothesis-generation only; every tag is
PHASE-LOCAL-CANDIDATE (FORWARD-ONLY), never a validation.

Suspects: the 32 signals enumerated in PREREG (the "Tổng 33" summary line is an
off-by-one in the frozen text; the enumerated list governs) + 2 reference factors.

Interpretation notes — fixed BEFORE any phase-conditional number was computed:
- Declared direction = signal as-oriented in each family's original harness
  ("as-defined / + row"); mirror = pnl * -1 (separate look).
- pnl per signal = canonical al.ls_returns (hold=7 for the two _wk variants),
  trimmed to start at the first day with turnover>0 (book exists; leading dead
  zero-pnl days would dilute early-2020 buckets).
- A1n_BAB_neutral keeps its legacy leg-scaling (1/mean-leg-beta, clip 0.2) grafted
  onto canonical tercile masks.
- occurrence = a contiguous window of the band/state with >= 60 pnl-days.
  Condition (b) requires >= 2 such occurrences, ALL with positive mean (same sign
  as the pooled Sharpe that condition (a) requires >= +1.0). With 0-1 occurrences
  cross-occurrence consistency cannot be verified => (b) fails.
- condition (d) off-band pool = all labeled days of the same scheme not in the band.
- Sharpe formula everywhere = daily mean/std * sqrt(365); buckets < 30 pnl-days are
  not scored (phase_stats convention).

Run: PYTHONPATH=. .venv/bin/python research/alpha-lab/phase-lens/phase_lens.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, "research/alpha-lab")

import numpy as np
import pandas as pd

import alpha_lib as al

OUT = "research/alpha-lab/phase-lens"
BANDS = ["H00-06", "H06-18", "H18-24", "H24-36", "H36-48"]
STATES = ["up", "down", "side"]

# Legacy anchors (declared direction rows of each family's committed results.csv).
LEGACY = {
    "A2_amihud": (0.87, -1.01), "A3_turnover_trend": (-0.79, 0.35),
    "A4_divergence": (-0.68, 0.95), "A6_hivol_reversal": (-1.60, 0.22),
    "A3_ivol20": (-0.05, 0.86),
    "A1_clv10": (0.71, 0.71), "A1_clv10_wk": (0.61, 1.54),
    "A6_nearhigh": (0.07, 0.87), "A6_nearhigh_wk": (-0.20, 1.43),
    "A3_quiet": (-0.86, -0.69), "A5_gap10": (-1.24, 0.28),
    "A1n_BAB_neutral": (-0.443, 0.241), "A2_beta_migration": (1.149, -0.472),
    "A3_corr_btc60": (-0.339, 0.904), "A4_corr_instability": (0.149, -1.10),
    "A5_idio_share": (-0.04, -0.896),
    "A1_volratio_5_60": (-0.92, -0.68), "A5_volmrd": (-0.95, -0.11),
    "A6_avolcorr": (-0.97, -1.14),
    "A1_upfrac20": (-0.575, 1.041), "A2_streak": (-0.71, -0.795),
    "A3_sign_entropy30": (0.576, -0.723), "A4_upfrac_cond": (-1.218, -0.779),
    "A1_jump_freq_30": (-0.72, 0.244), "A2_post_jump_drift": (0.357, -1.157),
    "A3_post_crash_bounce": (0.415, 1.172), "A4_jump_asym_60": (0.696, 0.59),
    "A6_jump_cluster_90": (-1.183, -0.428),
    "B2_rev5rev": (-1.217, -0.606), "B4_crashbounce": (-0.732, -0.151),
    "I1_mom30_in_lowvol20": (0.214, 0.53), "I2_mom30_in_hivolz": (0.878, -0.729),
    "REF_mom7": (0.327, -0.077), "REF_lowvol20": (np.nan, np.nan),
}


def sharpe(p: pd.Series) -> float:
    p = p.dropna()
    if len(p) < 30 or p.std() == 0:
        return np.nan
    return float(p.mean() / p.std() * np.sqrt(365))


def annret(p: pd.Series) -> float:
    p = p.dropna()
    if len(p) < 30:
        return np.nan
    return float((1 + p).prod() ** (365 / len(p)) - 1)


def runs(lab: pd.Series):
    """Contiguous runs of identical non-NA labels -> [(label, start_ts, end_ts)]."""
    l = lab.astype(object).where(lab.notna(), "__NA__")
    grp = (l != l.shift()).cumsum()
    out = []
    for _, s in l.groupby(grp, sort=False):
        if s.iloc[0] == "__NA__":
            continue
        out.append((s.iloc[0], s.index[0], s.index[-1]))
    return out


# ------------------------------------------------------------------ sign-patterns helpers
def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


def streak_series(s: pd.Series) -> pd.Series:
    sg = pd.Series(np.where(s.values > 0, 1, -1), index=s.index)
    grp = (sg != sg.shift()).cumsum()
    ln = sg.groupby(grp).cumcount() + 1
    return sg * ln


def bin_entropy(p: pd.Series) -> pd.Series:
    v = p.values.astype(float)
    q = 1.0 - v
    with np.errstate(divide="ignore", invalid="ignore"):
        h = -(v * np.log2(v) + q * np.log2(q))
    h = np.where((v <= 0) | (v >= 1), 0.0, h)
    h[np.isnan(v)] = np.nan
    return pd.Series(h, index=p.index)


# ------------------------------------------------------------------ signals
def build_signals(panel, base):
    """name -> (family, oriented alpha DataFrame, hold). Order = PREREG order."""
    close, qvol = panel["close"], panel["qvol"]
    O, H, L, C = panel["open"], panel["high"], panel["low"], panel["close"]
    ret = base.ret
    S: dict[str, tuple[str, pd.DataFrame, int]] = {}

    # ---- volume-liquidity (harness build())
    v5 = qvol.rolling(5).mean()
    v60 = qvol.rolling(60).mean()
    vol_z = (v5 - v60) / qvol.rolling(60).std()
    ret5 = close.pct_change(5, fill_method=None)
    S["A2_amihud"] = ("volume-liquidity",
                      al.ts_mean(ret.abs() / qvol.replace(0, np.nan), 20), 1)
    S["A3_turnover_trend"] = ("volume-liquidity", v5 / v60, 1)
    S["A4_divergence"] = ("volume-liquidity", np.sign(ret5) * vol_z, 1)
    hi = qvol.ge(qvol.rolling(20).quantile(0.9))
    S["A6_hivol_reversal"] = ("volume-liquidity",
                              -(ret.where(hi).rolling(20, min_periods=2).mean()), 1)

    # ---- higher-moments (moments_study; declared LONG LOW ivol => negate)
    beta_hm = (ret.rolling(60, min_periods=60).cov(base.mkt)
               .div(base.mkt.rolling(60, min_periods=60).var(), axis=0))
    resid = ret.sub(beta_hm.mul(base.mkt, axis=0))
    S["A3_ivol20"] = ("higher-moments", -resid.rolling(20, min_periods=20).std(), 1)

    # ---- ohlc-geometry (ALPHAS dict, reimplemented)
    rng = (H - L).where((H - L) > 0)
    clv10 = ((C - L) / rng).rolling(10, min_periods=8).mean()
    rangepct = (H - L) / C
    quiet = -(rangepct.rolling(5, min_periods=4).mean()
              / rangepct.rolling(60, min_periods=40).mean())
    gap10 = (O / C.shift(1) - 1).rolling(10, min_periods=8).mean()
    nearhigh = -(H.rolling(10, min_periods=8).max() - C) / C
    S["A1_clv10"] = ("ohlc-geometry", clv10, 1)
    S["A1_clv10_wk"] = ("ohlc-geometry", clv10, 7)
    S["A6_nearhigh"] = ("ohlc-geometry", nearhigh, 1)
    S["A6_nearhigh_wk"] = ("ohlc-geometry", nearhigh, 7)
    S["A3_quiet"] = ("ohlc-geometry", quiet, 1)
    S["A5_gap10"] = ("ohlc-geometry", gap10, 1)

    # ---- beta-structure (harness; declared = as-defined "+")
    W, MP = 60, 40
    mkt = base.mkt
    beta60 = ret.rolling(W, min_periods=MP).cov(mkt).div(
        mkt.rolling(W, min_periods=MP).var(), axis=0)
    beta20 = ret.rolling(20, min_periods=15).cov(mkt).div(
        mkt.rolling(20, min_periods=15).var(), axis=0)
    corr_btc = ret.rolling(W, min_periods=MP).corr(ret["BTCUSDT"])
    corr_mkt20 = ret.rolling(20, min_periods=15).corr(mkt)
    corr_inst = corr_mkt20.rolling(W, min_periods=MP).std()
    corr_mkt60 = ret.rolling(W, min_periods=MP).corr(mkt)
    S["A1n_BAB_neutral"] = ("beta-structure", beta60, 1)   # special book, see a1n_pnl
    S["A2_beta_migration"] = ("beta-structure", beta20 - beta60, 1)
    S["A3_corr_btc60"] = ("beta-structure", corr_btc, 1)
    S["A4_corr_instability"] = ("beta-structure", corr_inst, 1)
    S["A5_idio_share"] = ("beta-structure", 1.0 - corr_mkt60 ** 2, 1)

    # ---- vol-dynamics (oriented as in harness)
    vol5 = ret.rolling(5).std()
    vol60d = ret.rolling(60).std()
    S["A1_volratio_5_60"] = ("vol-dynamics", -(vol5 / vol60d), 1)
    S["A5_volmrd"] = ("vol-dynamics", -(vol5 / vol5.rolling(90).median()), 1)
    S["A6_avolcorr"] = ("vol-dynamics", ret.abs().rolling(30).corr(qvol), 1)

    # ---- sign-patterns (per-coin compacted series, oriented as in harness)
    upfrac20 = per_coin(ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean())
    streak = per_coin(ret, streak_series)
    upfrac30 = per_coin(ret, lambda s: (s > 0).astype(float)
                        .rolling(30, min_periods=30).mean())
    entropy30 = upfrac30.apply(bin_entropy)
    ret20 = per_coin(close, lambda s: s.pct_change(20))
    med = ret20.abs().where(base.member).median(axis=1)
    S["A1_upfrac20"] = ("sign-patterns", upfrac20, 1)
    S["A2_streak"] = ("sign-patterns", -streak, 1)
    S["A3_sign_entropy30"] = ("sign-patterns", -entropy30, 1)
    S["A4_upfrac_cond"] = ("sign-patterns",
                           upfrac20.where(ret20.abs().lt(med, axis=0)), 1)

    # ---- jump-response (oriented as in harness)
    sigma60 = al.ts_std(ret, 60).shift(1)
    jump = ret.abs() > 2.0 * sigma60
    jf = jump.astype(float)
    up = (jump & (ret > 0)).astype(float)
    down = (jump & (ret < 0)).astype(float)
    r3 = al.ts_mean(ret, 3)
    ev_up = r3.where(up.shift(3) > 0)
    ev_dn = r3.where(down.shift(3) > 0)
    prior = jf.shift(1).rolling(3, min_periods=1).sum() > 0
    clustered = ((jf > 0) & prior).astype(float)
    n_j = al.ts_sum(jf, 90)
    S["A1_jump_freq_30"] = ("jump-response", -al.ts_sum(jf, 30), 1)
    S["A2_post_jump_drift"] = ("jump-response",
                               ev_up.shift(1).rolling(87, min_periods=2).mean(), 1)
    S["A3_post_crash_bounce"] = ("jump-response",
                                 ev_dn.shift(1).rolling(87, min_periods=2).mean(), 1)
    S["A4_jump_asym_60"] = ("jump-response", al.ts_sum(up, 60) - al.ts_sum(down, 60), 1)
    S["A6_jump_cluster_90"] = ("jump-response",
                               -(al.ts_sum(clustered, 90) / n_j).where(n_j >= 2), 1)

    # ---- interactions (oriented as in harness)
    mom30 = al.ts_sum(np.log1p(ret), 30)
    vol20i = al.ts_std(ret, 20).replace(0, np.nan)
    volz_i = (al.ts_mean(qvol, 5) - al.ts_mean(qvol, 60)) / al.ts_std(qvol, 60)
    rev5 = close.pct_change(5, fill_method=None)
    crashz3 = al.ts_min(ret / vol20i, 3)

    def half_mask(cond, side):
        rk = cond.where(base.member).rank(axis=1, pct=True)
        return (rk <= 0.5) if side == "low" else (rk > 0.5)

    S["B2_rev5rev"] = ("interactions", -rev5, 1)
    S["B4_crashbounce"] = ("interactions", -crashz3, 1)
    S["I1_mom30_in_lowvol20"] = ("interactions",
                                 mom30.where(half_mask(vol20i, "low")), 1)
    S["I2_mom30_in_hivolz"] = ("interactions",
                               mom30.where(half_mask(volz_i, "high")), 1)

    # ---- reference factors
    S["REF_mom7"] = ("reference", close.pct_change(7, fill_method=None), 1)
    S["REF_lowvol20"] = ("reference", -al.ts_std(ret, 20), 1)
    return S


def a1n_pnl(beta60: pd.DataFrame, base: al.Base, cost: float = al.COST):
    """Legacy A1n book: canonical tercile masks + 1/mean-leg-beta scaling (clip 0.2)."""
    a = beta60.where(base.member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    mb_long = beta60.where(long_m).mean(axis=1).clip(lower=0.2)
    mb_short = beta60.where(short_m).mean(axis=1).clip(lower=0.2)
    w = ((long_m.astype(float).div(nl, axis=0) * 0.5).mul(1.0 / mb_long, axis=0)
         - (short_m.astype(float).div(ns, axis=0) * 0.5).mul(1.0 / mb_short, axis=0))
    w = w.fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    gross = (pos * base.ret).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross - turnover * cost, turnover


# ------------------------------------------------------------------ verdict machinery
def eval_bucket(p: pd.Series, in_mask: pd.Series, labeled: pd.Series, occs: list):
    """occs = [(occ_name, n, occ_sharpe)] for occurrences with >=60 pnl-days."""
    pooled = p[in_mask].dropna()
    off = p[~in_mask & labeled].dropna()
    sh = sharpe(pooled)
    off_sh = sharpe(off)
    ca = bool(np.isfinite(sh) and sh >= 1.0)
    cb = bool(len(occs) >= 2 and all(np.isfinite(o[2]) and o[2] > 0 for o in occs))
    cc = bool(len(pooled) >= 200)
    cd = bool(np.isfinite(off_sh) and off_sh >= -0.5)
    return dict(n=len(pooled), sharpe=None if not np.isfinite(sh) else round(sh, 3),
                ann=None if not np.isfinite(annret(pooled)) else round(annret(pooled), 3),
                off_sharpe=None if not np.isfinite(off_sh) else round(off_sh, 3),
                cond_a=ca, cond_b=cb, cond_c=cc, cond_d=cd, tag=ca and cb and cc and cd,
                n_occ=len(occs),
                occ_detail="; ".join(f"{o[0]}:n={o[1]},SR={o[2]:+.2f}" for o in occs))


def main():
    print("== PHASE-LENS run ==")
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    base = al.build_base(panel)
    idx = base.ret.index
    print(f"panel: {base.ret.shape[1]} syms x {base.ret.shape[0]} days "
          f"({idx[0].date()}..{idx[-1].date()}); "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")

    lab_cycle = al.halving_band(idx)                    # 'H06-18@2020'
    lab_band = lab_cycle.str.split("@").str[0]          # 'H06-18'
    btc = panel["close"]["BTCUSDT"]
    lab_state = al.btc_state(btc).reindex(idx)
    state_runs = runs(lab_state)
    print(f"btc_state today ({idx[-1].date()}): {lab_state.iloc[-1]}; "
          f"halving band today: {lab_cycle.iloc[-1]}")
    print("state runs >= 60 calendar days: "
          + "; ".join(f"{s} {a.date()}..{b.date()}" for s, a, b in state_runs
                      if (b - a).days + 1 >= 60))

    signals = build_signals(panel, base)
    print(f"signals built: {len(signals)} (32 suspects + 2 reference)")

    rows_csv: list[dict] = []
    candidates: list[dict] = []
    seductive: list[dict] = []
    look_count = 0

    for name, (family, alpha, hold) in signals.items():
        if name == "A1n_BAB_neutral":
            pnl, to = a1n_pnl(alpha, base)
        else:
            pnl, to = al.ls_returns(alpha, base, hold=hold)
        nz = to[to > 1e-12]
        if len(nz) == 0:
            print(f"[skip] {name}: book never trades")
            continue
        pnl = pnl.loc[nz.index[0]:]

        tr = al.stats(pnl, *al.TRAIN)
        te = al.stats(pnl, *al.TEST)
        ltr, lte = LEGACY.get(name, (np.nan, np.nan))
        print(f"[anchor] {name:22s} hold{hold} canonical TRAIN {tr['sharpe']:+.2f} "
              f"TEST {te['sharpe']:+.2f} | legacy TRAIN {ltr:+.2f} TEST {lte:+.2f} "
              f"| live from {pnl.index[0].date()}")
        rows_csv.append(dict(signal=name, family=family, direction="decl",
                             scheme="summary", bucket="full",
                             n=int(tr["n"] + te["n"]),
                             train_canon=round(tr["sharpe"], 3),
                             test_canon=round(te["sharpe"], 3),
                             train_legacy=ltr, test_legacy=lte))

        # per-signal episode records (state, occ-key, start, end) with >=60 pnl-days
        ep_records = []
        cnt: dict[str, int] = {}
        for st, s0, s1 in state_runs:
            cnt[st] = cnt.get(st, 0) + 1
            nd = pnl.loc[s0:s1].dropna().shape[0]
            if nd >= 60:
                ep_records.append((st, f"{st}#{cnt[st]} {s0.date()}..{s1.date()}",
                                   s0, s1))
        ep_series = pd.Series(pd.NA, index=pnl.index, dtype=object)
        for st, key, s0, s1 in ep_records:
            ep_series.loc[s0:s1] = key

        lc = lab_cycle.reindex(pnl.index)
        lb = lab_band.reindex(pnl.index)
        ls_ = lab_state.reindex(pnl.index)
        labeled_h = lb.notna()
        labeled_s = ls_.notna()
        cycles = sorted(set(lc.dropna()))

        for dname, sgn in (("decl", 1), ("mirr", -1)):
            p = pnl * sgn

            # bucket stat rows (phase_stats): cycle-level, pooled-band, state, episode
            for scheme, labs in (("halving", lc), ("halving_pooled", lb),
                                 ("btc_state", ls_), ("btc_state_episode", ep_series)):
                ps = al.phase_stats(p, labs)
                for _, r in ps.iterrows():
                    rows_csv.append(dict(signal=name, family=family, direction=dname,
                                         scheme=scheme, bucket=r["phase"],
                                         n=int(r["n"]), sharpe=r["sharpe"],
                                         ann=r["ann"]))

            # verdict scan — scheme 1 (halving bands pooled across cycles)
            for B in BANDS:
                in_mask = lb == B
                occs = []
                for cyc in cycles:
                    if not str(cyc).startswith(B + "@"):
                        continue
                    q = p[lc == cyc].dropna()
                    if len(q) >= 60:
                        occs.append((cyc, len(q), sharpe(q)))
                v = eval_bucket(p, in_mask, labeled_h, occs)
                look_count += 1
                rec = dict(signal=name, family=family, direction=dname,
                           scheme="verdict_halving", bucket=B, **v)
                rows_csv.append(rec)
                if v["tag"]:
                    candidates.append(rec)
                    print(f"*** PHASE-LOCAL-CANDIDATE {name} [{dname}] band {B}: "
                          f"SR {v['sharpe']} n {v['n']} off {v['off_sharpe']} "
                          f"occ [{v['occ_detail']}]")
                elif v["sharpe"] is not None and v["sharpe"] >= 0.8:
                    seductive.append(rec)
                    fails = [c for c in "abcd" if not v[f"cond_{c}"]]
                    print(f"  [story-FAIL] {name} [{dname}] band {B}: SR {v['sharpe']} "
                          f"n {v['n']} off {v['off_sharpe']} occ [{v['occ_detail']}] "
                          f"-> failed ({','.join(fails)})")

            # verdict scan — scheme 2 (btc_state, episodes >= 60 pnl-days)
            for St in STATES:
                in_mask = ls_ == St
                occs = []
                for st, key, s0, s1 in ep_records:
                    if st != St:
                        continue
                    q = p.loc[s0:s1].dropna()
                    occs.append((key, len(q), sharpe(q)))
                v = eval_bucket(p, in_mask, labeled_s, occs)
                look_count += 1
                rec = dict(signal=name, family=family, direction=dname,
                           scheme="verdict_state", bucket=St, **v)
                rows_csv.append(rec)
                if v["tag"]:
                    candidates.append(rec)
                    print(f"*** PHASE-LOCAL-CANDIDATE {name} [{dname}] state {St}: "
                          f"SR {v['sharpe']} n {v['n']} off {v['off_sharpe']} "
                          f"occ [{v['occ_detail']}]")
                elif v["sharpe"] is not None and v["sharpe"] >= 0.8:
                    seductive.append(rec)
                    fails = [c for c in "abcd" if not v[f"cond_{c}"]]
                    print(f"  [story-FAIL] {name} [{dname}] state {St}: SR {v['sharpe']} "
                          f"n {v['n']} off {v['off_sharpe']} occ [{v['occ_detail']}] "
                          f"-> failed ({','.join(fails)})")

    cols = ["signal", "family", "direction", "scheme", "bucket", "n", "sharpe", "ann",
            "off_sharpe", "cond_a", "cond_b", "cond_c", "cond_d", "tag", "n_occ",
            "occ_detail", "train_canon", "test_canon", "train_legacy", "test_legacy"]
    df = pd.DataFrame(rows_csv)
    df = df.reindex(columns=[c for c in cols if c in df.columns])
    df.to_csv(f"{OUT}/results_phase.csv", index=False)
    print(f"\nwrote {len(df)} rows -> {OUT}/results_phase.csv")
    print(f"conditional verdict looks burned: {look_count} "
          f"(= signals x 2 directions x 8 band/state buckets)")
    print(f"candidates tagged: {len(candidates)}")
    for c in candidates:
        print("  ", {k: c[k] for k in ('signal', 'direction', 'scheme', 'bucket',
                                       'sharpe', 'n', 'off_sharpe', 'occ_detail')})
    print(f"seductive failed stories (pooled SR >= 0.8, no tag): {len(seductive)}")


if __name__ == "__main__":
    main()
