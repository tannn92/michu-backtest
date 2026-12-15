"""H28 WEEKLY-HORIZON harness — implements PREREG.txt (frozen 2026-08-29, commit 3376f79) EXACTLY.

12 pre-selected near-miss signals from the alpha-factory (in their FROZEN listed
direction), hold in {5, 10} days, ALL rebalance offsets per hold, reported number =
MEDIAN across offsets. Each (signal, hold) = 1 look -> 24 looks. Canonical harness
semantics = research/alpha-lab/alpha_lib.py (PIT top-50 ADV30 shift-1, tercile L/S
gross 1.0, 6.5 bps/side, TRAIN 2021-2023 / TEST 2024+). alpha_lib is NOT edited;
the offset-aware ls_returns variant lives here (keep mask: arange % hold == offset).

Signals are reimplemented faithfully from their family harnesses ON THE SHARED
canonical panel (documented deltas in FINDINGS.md):
  - mkt/universe everywhere = canonical base (alpha_lib.build_base), even where a
    family harness used a slightly different eligibility or all-coin market.
  - A3_ivol20 uses base.mkt (member-EW) for the beta regression.
  - A2_volofvol uses canonical unclipped ret.

Diagnostic (NOT looks, no selection): hold=1 net+gross reference per signal, to
decompose daily->weekly Δnet into signal-at-horizon (Δgross) vs cost relief (Δdrag).

Run: PYTHONPATH=. .venv/bin/python research/weekly-horizon-2026-08/harness.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "research/alpha-lab")

import numpy as np
import pandas as pd

import alpha_lib as al

OUT = "research/weekly-horizon-2026-08"
HOLDS = (5, 10)
PHASE_THRESH = 0.8       # median TEST >= 0.8 -> mandatory phase breakdown
N_TRIALS_TOTAL = 158     # frozen DSR reference: 134 (factory) + 24 (here)


# ------------------------------------------------------------------ portfolio

def target_weights(alpha: pd.DataFrame, base: al.Base) -> pd.DataFrame:
    """Daily tercile L/S target weights, identical math to alpha_lib.ls_returns."""
    a = alpha.where(base.member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    return (long_m.astype(float).div(nl, axis=0) * 0.5
            - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)


def ls_offset(w: pd.DataFrame, base: al.Base, hold: int, offset: int,
              cost: float = al.COST):
    """Offset-aware copy of alpha_lib.ls_returns (keep: arange % hold == offset).

    Returns (net pnl, gross pnl, turnover). gross = same portfolios, cost=0.
    """
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == offset, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    gross = (pos * base.ret).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross - turnover * cost, gross, turnover


def crash_strip(pnl: pd.Series, k: int = 20) -> float:
    """TEST Sharpe after dropping the top-k pnl days (frozen metric)."""
    p = pnl.loc[al.TEST[0]:al.TEST[1]].dropna()
    if len(p) <= k + 50 or p.std() == 0:
        return np.nan
    s = p.drop(p.nlargest(k).index)
    return float(s.mean() / s.std() * np.sqrt(365))


def offset_metrics(net: pd.Series, gross: pd.Series, to: pd.Series,
                   base: al.Base) -> dict:
    tr = al.stats(net, *al.TRAIN)["sharpe"]
    te = al.stats(net, *al.TEST)["sharpe"]
    gr = al.stats(gross, *al.TEST)["sharpe"]
    te_p = net.loc[al.TEST[0]:al.TEST[1]]
    mk = base.mkt.loc[al.TEST[0]:al.TEST[1]].fillna(0.0)
    beta_mkt = te_p.fillna(0.0).cov(mk) / mk.var() if mk.var() > 0 else 0.0
    corr_mom = te_p.corr(base.mom_pnl.loc[al.TEST[0]:al.TEST[1]])
    resid = al.neutralize(net, base.mom_pnl)
    resid_sh = al.stats(resid, *al.TEST)["sharpe"]
    return dict(train=tr, test=te, gross=gr,
                turn_yr=float(to.loc[al.TEST[0]:al.TEST[1]].mean() * 365),
                corr_mom=float(corr_mom), beta_mkt=float(beta_mkt),
                resid_sharpe=float(resid_sh), crash_strip=crash_strip(net))


# ------------------------------------------------------------------ signals

def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    """sign-patterns helper: fn on each column's compacted series, reindexed."""
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


def build_signals(panel: dict[str, pd.DataFrame], base: al.Base) -> dict[str, pd.DataFrame]:
    """The 12 frozen signals, ORIENTED so high value = long (listed direction)."""
    close, high, low, qvol = (panel["close"], panel["high"],
                              panel["low"], panel["qvol"])
    ret, mkt = base.ret, base.mkt
    sigs: dict[str, pd.DataFrame] = {}

    # 1. A4_divergence (vol-liq, +): sign(ret5) * volume z-score
    vol_z = (al.ts_mean(qvol, 5) - al.ts_mean(qvol, 60)) / al.ts_std(qvol, 60)
    ret5 = close.pct_change(5, fill_method=None)
    sigs["A4_divergence"] = np.sign(ret5) * vol_z

    # 2. A6_nearhigh (ohlc, +): -(max10(H) - C)/C  (long = near 10d high)
    sigs["A6_nearhigh"] = -(high.rolling(10, min_periods=8).max() - close) / close

    # 3. A1_clv10 (ohlc, +): mean10 of close-location-in-range
    rng = (high - low).where((high - low) > 0)
    clv = (close - low) / rng
    sigs["A1_clv10"] = clv.rolling(10, min_periods=8).mean()

    # 4. A3_ivol20 (moments, long-LOW ivol): -std20(resid vs beta60*mkt)
    beta60m = (ret.rolling(60, min_periods=60).cov(mkt)
               .div(mkt.rolling(60, min_periods=60).var(), axis=0))
    resid = ret.sub(beta60m.mul(mkt, axis=0))
    sigs["A3_ivol20"] = -resid.rolling(20, min_periods=20).std()

    # 5. A1_upfrac20 (sign, +): frac of up-days over 20 real trading days
    sigs["A1_upfrac20"] = per_coin(
        ret, lambda s: (s > 0).astype(float).rolling(20, min_periods=20).mean())

    # 6. A3_corr_btc60 (beta, +): rolling 60d corr with BTC
    btc = ret["BTCUSDT"]
    sigs["A3_corr_btc60"] = al.ts_corr(ret, btc, 60, min_periods=40)

    # 7. A4_corr_instability (beta, -): -std60(corr20 vs mkt)
    corr20 = al.ts_corr(ret, mkt, 20, min_periods=15)
    sigs["A4_corr_instability_neg"] = -corr20.rolling(60, min_periods=40).std()

    # 8. A5_idio_share (beta, -): -(1 - corr60(mkt)^2)
    corr60 = al.ts_corr(ret, mkt, 60, min_periods=40)
    sigs["A5_idio_share_neg"] = -(1.0 - corr60 ** 2)

    # 9. A2_volofvol (vol-dyn, oriented long-LOW): -std30(vol5)
    vol5 = al.ts_std(ret, 5)
    sigs["A2_volofvol"] = -vol5.rolling(30).std()

    # 10/11. jump-response (frozen jump def: |ret| > 2*sigma60 shifted 1d)
    sigma60 = al.ts_std(ret, 60).shift(1)
    jump = (ret.abs() > 2.0 * sigma60)
    up = (jump & (ret > 0)).astype(float)
    down = (jump & (ret < 0)).astype(float)
    r3 = al.ts_mean(ret, 3)
    ev_up = r3.where(up.shift(3) > 0)
    ev_dn = r3.where(down.shift(3) > 0)
    a2 = ev_up.shift(1).rolling(87, min_periods=2).mean()
    a3 = ev_dn.shift(1).rolling(87, min_periods=2).mean()
    sigs["A2_post_jump_drift_neg"] = -a2          # listed direction: fade drift
    sigs["A3_post_crash_bounce"] = a3             # listed direction: +

    # 12. I1_mom30_in_lowvol20 (interactions, +): mom30 masked to low-vol half
    logret = np.log1p(ret)
    mom30 = al.ts_sum(logret, 30)
    vol20 = al.ts_std(ret, 20).replace(0, np.nan)
    rk = vol20.where(base.member).rank(axis=1, pct=True)
    sigs["I1_mom30_in_lowvol20"] = mom30.where(rk <= 0.5)

    return sigs


# ------------------------------------------------------------------ main

def main() -> None:
    print("== H28 WEEKLY-HORIZON: loading canonical panel ==")
    panel = al.load_panel(fields=("close", "high", "low", "qvol"))
    base = al.build_base(panel)
    print(f"panel: {base.ret.shape[1]} syms x {base.ret.shape[0]} days; "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}; "
          f"last day {base.ret.index[-1].date()}")
    mom_te = al.stats(base.mom_pnl, *al.TEST)["sharpe"]
    print(f"mom7 benchmark TEST sharpe {mom_te:+.2f}")

    sigs = build_signals(panel, base)
    assert len(sigs) == 12, "PREREG mandates exactly 12 signals"

    band = al.halving_band(base.ret.index)
    state = al.btc_state(panel["close"]["BTCUSDT"])

    rows: list[dict] = []
    ref_rows: list[dict] = []
    median_pnls: dict[tuple[str, int], pd.Series] = {}

    for name, sig in sigs.items():
        w = target_weights(sig, base)

        # -- diagnostic hold=1 reference (NOT a look; replicates committed daily)
        net1, gross1, to1 = ls_offset(w, base, hold=1, offset=0)
        m1 = offset_metrics(net1, gross1, to1, base)
        ref_rows.append(dict(signal=name, **{k: round(v, 3) if isinstance(v, float) else v
                                             for k, v in m1.items()}))
        print(f"\n[REF hold=1] {name:26s} TRAIN {m1['train']:+.2f} "
              f"TEST net {m1['test']:+.2f} gross {m1['gross']:+.2f} "
              f"turn {m1['turn_yr']:.0f}x")

        # -- the 2 pre-registered looks
        for hold in HOLDS:
            per_off = []
            pnls = []
            for off in range(hold):
                net, gross, to = ls_offset(w, base, hold=hold, offset=off)
                per_off.append(offset_metrics(net, gross, to, base))
                pnls.append(net)
            po = pd.DataFrame(per_off)
            med = po.median()
            te_med = float(med["test"])
            # offset whose TEST net is closest to the median (phase/DSR series)
            i_med = int((po["test"] - te_med).abs().idxmin())
            median_pnls[(name, hold)] = pnls[i_med]

            tag = ("FORWARD-WATCH" if (
                te_med >= 1.0
                and med["train"] >= 0
                and med["resid_sharpe"] >= 0.7 * te_med
                and med["crash_strip"] > 0
                and abs(med["corr_mom"]) < 0.5
                and abs(med["beta_mkt"]) < 0.3) else "NO")

            row = dict(
                signal=name, hold=hold, n_offsets=hold,
                train_med=round(float(med["train"]), 3),
                test_med=round(te_med, 3),
                test_min=round(float(po["test"].min()), 3),
                test_max=round(float(po["test"].max()), 3),
                gross_test_med=round(float(med["gross"]), 3),
                turn_yr_med=round(float(med["turn_yr"]), 1),
                corr_mom_med=round(float(med["corr_mom"]), 3),
                beta_mkt_med=round(float(med["beta_mkt"]), 3),
                resid_sharpe_med=round(float(med["resid_sharpe"]), 3),
                crash_strip_med=round(float(med["crash_strip"]), 3),
                tag=tag)
            rows.append(row)
            print(f"  hold={hold:2d} TRAIN med {row['train_med']:+.2f} | "
                  f"TEST med {row['test_med']:+.2f} [{row['test_min']:+.2f},"
                  f"{row['test_max']:+.2f}] gross {row['gross_test_med']:+.2f} | "
                  f"turn {row['turn_yr_med']:.0f}x c_mom {row['corr_mom_med']:+.2f} "
                  f"b_mkt {row['beta_mkt_med']:+.2f} resid {row['resid_sharpe_med']:+.2f} "
                  f"strip {row['crash_strip_med']:+.2f} | {tag}")

            # mandatory phase breakdown for median TEST >= 0.8
            if te_med >= PHASE_THRESH:
                p = pnls[i_med]
                print(f"  -- phase breakdown ({name} h{hold}, offset {i_med}, "
                      f"full-sample pnl) --")
                print(al.phase_stats(p, band).to_string(index=False))
                print(al.phase_stats(p, state).to_string(index=False))

    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(OUT, "results.csv"), index=False)
    refs = pd.DataFrame(ref_rows)

    # ------------------------------------------------------------ decomposition
    # Identity in Sharpe-difference terms: net_h - net_1 = (gross_h - gross_1)
    #   + (drag_1 - drag_h), drag = gross - net. First term = signal at horizon,
    # second = pure cost relief.
    print("\n== daily->weekly decomposition (TEST Sharpe units) ==")
    print(f"{'signal':26s} {'net1':>6s} {'net5':>6s} {'Δnet':>6s} "
          f"{'Δgross':>7s} {'costRelief':>10s} | {'net10':>6s} {'Δnet10':>7s} "
          f"{'Δgross10':>8s} {'relief10':>8s}")
    decomp = []
    for name in sigs:
        r1 = refs[refs.signal == name].iloc[0]
        r5 = res[(res.signal == name) & (res.hold == 5)].iloc[0]
        r10 = res[(res.signal == name) & (res.hold == 10)].iloc[0]
        d5g = r5.gross_test_med - r1.gross
        d5c = (r1.gross - r1.test) - (r5.gross_test_med - r5.test_med)
        d10g = r10.gross_test_med - r1.gross
        d10c = (r1.gross - r1.test) - (r10.gross_test_med - r10.test_med)
        decomp.append(dict(signal=name, net1=r1.test, gross1=r1.gross,
                           net5=r5.test_med, dgross5=d5g, drelief5=d5c,
                           net10=r10.test_med, dgross10=d10g, drelief10=d10c))
        print(f"{name:26s} {r1.test:+6.2f} {r5.test_med:+6.2f} "
              f"{r5.test_med - r1.test:+6.2f} {d5g:+7.2f} {d5c:+10.2f} | "
              f"{r10.test_med:+6.2f} {r10.test_med - r1.test:+7.2f} "
              f"{d10g:+8.2f} {d10c:+8.2f}")
    dd = pd.DataFrame(decomp)
    print(f"\nmedians across 12 signals: Δnet5 {np.median(dd.net5 - dd.net1):+.2f} "
          f"= Δgross5 {np.median(dd.dgross5):+.2f} + relief5 {np.median(dd.drelief5):+.2f}; "
          f"Δnet10 {np.median(dd.net10 - dd.net1):+.2f} "
          f"= Δgross10 {np.median(dd.dgross10):+.2f} + relief10 {np.median(dd.drelief10):+.2f}")

    print("\n== hold=1 reference table (diagnostic, not looks) ==")
    print(refs.round(3).to_string(index=False))

    # ------------------------------------------------------------ DSR reference
    best = res.reindex(res.test_med.sort_values(ascending=False).index).iloc[0]
    key = (best.signal, int(best.hold))
    dsr_df = pd.DataFrame({"test_sharpe": res.test_med})
    dsr = al.family_dsr(median_pnls[key], dsr_df,
                        extra_trials=N_TRIALS_TOTAL - len(res))
    print(f"\nDSR reference (ceiling only, selection-on-TEST): best look = "
          f"{best.signal} h{int(best.hold)} TEST med {best.test_med:+.2f}, "
          f"n_trials={N_TRIALS_TOTAL} -> DSR = {dsr}")

    print(f"\nlook count: {len(res)} pre-registered looks (12 signals x 2 holds, "
          f"median-across-offsets = 1 look each) + 12 hold=1 diagnostic "
          f"replications (fixed direction, no selection).")
    print("results.csv written.")


if __name__ == "__main__":
    main()
