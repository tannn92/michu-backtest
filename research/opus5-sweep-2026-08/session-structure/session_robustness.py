"""Robustness / adversarial checks on the session-structure result.

Companion to session_structure.py (which runs the pre-registered primary tests).
The primary hypothesis H1 (US block carries the drift post-ETF) FAILED; the data leans the
opposite way (H1'), plus a LATE-block / hour-21-UTC bump. This script tries to kill those:

  R1  Decomposition with STABLE units (cumulative block return, not share-of-drift, which
      explodes when total drift ~ 0).
  R2  Pre-registered variant A' — DST-aware US_RTH (America/New_York 09:00-16:00).
  R3  Sign-flip diagnosis: US block pre vs post, and whether the pre-ETF result is a
      2020-21-only artifact (jackknife by year).
  R4  Outlier sensitivity of the post-ETF US block (median / 5% trimmed / winsorised).
  R5  Hour-21-UTC bump: persistence pre-ETF, per-year, correct 48-test Bonferroni.
  R6  CROSS-SECTIONAL REPLICATION of the hour-of-day profile on all 43 store coins
      (equal-weight basket + breadth). Market-wide microstructure should replicate.
  R7  LATE-block and hour-21 standalone strategies, gross vs net.
  R8  S4 overlay-hour dispersion vs the sampling noise of a Sharpe ratio.

Run: PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/session-structure/session_robustness.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore
from session_structure import (BLOCKS, FEE, POST, PRE, HOUR2BLOCK, block_daily, load_hourly,
                               metrics_hourly, nw_tstat, run_pos, slice_period,
                               stationary_bootstrap_p, _norm_ppf)


def main() -> None:
    data = {s: load_hourly(s)[0] for s in ("BTC", "ETH")}

    # ---------------- R1 stable decomposition
    print("=" * 96)
    print("R1. DECOMPOSITION IN STABLE UNITS (cumulative block return; share-of-drift is")
    print("    meaningless when total drift ~ 0 — ETH post-ETF total is ~-5%)")
    print("=" * 96)
    for sym in ("BTC", "ETH"):
        for lbl, per in (("PRE-ETF", PRE), ("POST-ETF", POST)):
            d = slice_period(data[sym], per)
            tot = float(np.expm1(d["logr"].sum()))
            parts = []
            for b in BLOCKS:
                cum = float(np.expm1(d.loc[d["block"] == b, "logr"].sum()))
                parts.append(f"{b}={cum:+8.1%}")
            print(f"  {sym:<4} {lbl:<9} TOTAL={tot:+9.1%}   " + "  ".join(parts))

    # ---------------- R2 DST-aware US_RTH (pre-registered variant A')
    print("\n" + "=" * 96)
    print("R2. PRE-REGISTERED VARIANT A' — DST-AWARE US_RTH (America/New_York 09:00-16:00)")
    print("    vs the fixed-UTC US block (13-20). If the fixed block only failed because of")
    print("    DST smearing, the DST-aware version should look different. Does it?")
    print("=" * 96)
    for sym in ("BTC", "ETH"):
        d = data[sym].copy()
        et = d.index.tz_convert("America/New_York")
        d["rth"] = (et.hour >= 9) & (et.hour < 16) & (et.dayofweek < 5)
        d["etdate"] = pd.DatetimeIndex(et).normalize()
        for lbl, per in (("PRE-ETF", PRE), ("POST-ETF", POST)):
            dd = slice_period(d, per)
            sub = dd[dd["rth"]]
            g = sub.groupby("etdate")["r"]
            x = g.apply(lambda s: float(np.prod(1 + s.to_numpy()) - 1))
            x = x[g.size() == 7].to_numpy()               # full 7-bar RTH days only
            ann = ((1 + x.mean()) ** 252 - 1) * 100        # 252 trading days
            p = stationary_bootstrap_p(x)
            fx = dd.loc[dd["block"] == "US", :]
            print(f"  {sym:<4} {lbl:<9} US_RTH(DST-aware): n={len(x):>4}d mean={x.mean()*1e4:+6.2f}bp "
                  f"ann={ann:+7.1f}% t={x.mean()/(x.std(ddof=1)/np.sqrt(len(x))):+.2f} "
                  f"t_NW={nw_tstat(x):+.2f} p_boot={p:.4f}   "
                  f"| cum(fixed US block)={np.expm1(fx['logr'].sum()):+.1%}")

    # ---------------- R3 sign-flip diagnosis: year-jackknife of the pre-ETF US result
    print("\n" + "=" * 96)
    print("R3. SIGN-FLIP DIAGNOSIS — is the PRE-ETF 'US carries the drift' result structural,")
    print("    or a 2020-21 bull-market artifact? Leave-one-year-out on the pre-ETF US block.")
    print("=" * 96)
    for sym in ("BTC", "ETH"):
        d = slice_period(data[sym], PRE)
        bd = block_daily(d)["US"].dropna()
        full_t = bd.mean() / (bd.std(ddof=1) / np.sqrt(len(bd)))
        print(f"  {sym} pre-ETF US block full-sample t={full_t:+.2f}")
        for yr in range(2020, 2024):
            keep = bd[bd.index.year != yr]
            t = keep.mean() / (keep.std(ddof=1) / np.sqrt(len(keep)))
            ann = ((1 + keep.mean()) ** 365 - 1) * 100
            print(f"      drop {yr}: n={len(keep):>4} ann={ann:+7.1f}% t={t:+.2f}")

    # ---------------- R4 outlier sensitivity of post-ETF US block
    print("\n" + "=" * 96)
    print("R4. OUTLIER SENSITIVITY — post-ETF US block (the 'negative US drift' claim)")
    print("=" * 96)
    for sym in ("BTC", "ETH"):
        x = block_daily(slice_period(data[sym], POST))["US"].dropna().to_numpy()
        lo, hi = np.percentile(x, [5, 95])
        trim = x[(x >= lo) & (x <= hi)]
        wins = np.clip(x, lo, hi)
        print(f"  {sym} n={len(x)}  mean={x.mean()*1e4:+6.2f}bp  median={np.median(x)*1e4:+6.2f}bp  "
              f"trim5%={trim.mean()*1e4:+6.2f}bp  winsor5%={wins.mean()*1e4:+6.2f}bp  "
              f"%pos={100*(x>0).mean():.1f}%  t_wins={wins.mean()/(wins.std(ddof=1)/np.sqrt(len(wins))):+.2f}")

    # ---------------- R5 hour-21 bump
    print("\n" + "=" * 96)
    print("R5. THE HOUR-21-UTC BUMP (= NYSE 16:00 EST / 17:00 EDT, the US cash close)")
    print("    Correct family size for the exploratory scan is 24 hours x 2 symbols = 48")
    print(f"    -> Bonferroni |t| threshold = {_norm_ppf(1 - 0.05/(2*48)):.2f} (not 3.08)")
    print("=" * 96)
    for sym in ("BTC", "ETH"):
        for lbl, per in (("PRE-ETF", PRE), ("POST-ETF", POST), ("FULL", ("2020-01-01", "2026-12-31"))):
            dd = slice_period(data[sym], per)
            for h in (21, 22, 23):
                x = dd.loc[dd["hour"] == h, "r"].to_numpy()
                t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
                print(f"  {sym:<4} {lbl:<9} h={h:02d}  n={len(x):>5} mean={x.mean()*1e4:+6.2f}bp "
                      f"t={t:+.2f}  p_boot={stationary_bootstrap_p(x, n_boot=5000):.4f}")
        print()
    print("  per-year hour-21 mean (bp) and t:")
    for sym in ("BTC", "ETH"):
        row = []
        for yr in range(2020, 2027):
            dy = slice_period(data[sym], (f"{yr}-01-01", f"{yr}-12-31"))
            x = dy.loc[dy["hour"] == 21, "r"].to_numpy()
            if len(x) < 100:
                continue
            t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
            row.append(f"{yr}:{x.mean()*1e4:+5.1f}bp(t{t:+.2f})")
        print(f"    {sym}: " + "  ".join(row))

    # ---------------- R6 cross-sectional replication
    print("\n" + "=" * 96)
    print("R6. CROSS-SECTIONAL REPLICATION — hour-of-day profile on ALL store coins, POST-ETF.")
    print("    A real market-wide microstructure effect must show up beyond BTC/ETH.")
    print("    CAVEAT: crypto cross-section is ~0.8 correlated -> effective N is small, NOT 43.")
    print("=" * 96)
    store = ParquetStore("data_store")
    root = store.root / "binance"
    syms = sorted(p.name for p in root.iterdir() if p.is_dir() and (p / "1h").is_dir())
    lo, hi = pd.Timestamp(POST[0], tz="UTC"), pd.Timestamp("2026-12-31", tz="UTC")
    rets = {}
    for s in syms:
        df = store.read("binance", s, "1h").drop_duplicates("ts").sort_values("ts")
        ix = pd.DatetimeIndex(pd.to_datetime(df["ts"], unit="ms", utc=True))
        ser = pd.Series(df["close"].to_numpy(), index=ix)
        ser = ser[(ser.index >= lo) & (ser.index < hi)]
        if len(ser) < 24 * 365:      # need >= 1yr post-ETF
            continue
        r = ser.pct_change()
        r = r[ser.index.to_series().diff() == pd.Timedelta("1h")].dropna()
        rets[s] = r
    print(f"    coins with >=1yr post-ETF hourly history: {len(rets)}  ({', '.join(sorted(rets))})")
    R = pd.DataFrame(rets)
    basket = R.mean(axis=1).dropna()          # equal-weight basket, better SNR
    print(f"    EW basket n={len(basket):,} hourly obs")
    print(f"    {'h':>3} {'blk':>5} {'basket_bp':>10} {'t':>7} {'%coins>0':>9} {'median_coin_t':>14}")
    thr48 = _norm_ppf(1 - 0.05 / (2 * 48))
    for h in range(24):
        b = basket[basket.index.hour == h]
        t = b.mean() / (b.std(ddof=1) / np.sqrt(len(b)))
        per_coin_t, pos = [], 0
        for s, r in rets.items():
            x = r[r.index.hour == h]
            if len(x) < 200:
                continue
            per_coin_t.append(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))
            pos += x.mean() > 0
        star = " *" if abs(t) > thr48 else ""
        print(f"    {h:>3} {HOUR2BLOCK[h]:>5} {b.mean()*1e4:>+10.2f} {t:>+7.2f} "
              f"{100*pos/len(per_coin_t):>8.0f}% {np.median(per_coin_t):>+14.2f}{star}")

    # ---------------- R7 LATE / hour-21 strategies
    print("\n" + "=" * 96)
    print(f"R7. STRATEGIES ON THE 'BEST' BLOCKS — gross vs net ({FEE*1e4:.1f}bp/crossing)")
    print("    (favours the hypothesis maximally: uses the block that WON, in-sample)")
    print("=" * 96)
    for sym in ("BTC", "ETH"):
        for lbl, per in (("PRE-ETF", PRE), ("POST-ETF", POST)):
            d = slice_period(data[sym], per)
            for name, mask in (("LONG_LATE(21-23)", d["block"] == "LATE"),
                               ("LONG_H21_ONLY", d["hour"] == 21),
                               ("LONG_EU+LATE", d["block"].isin(["EU", "LATE"]))):
                out = []
                for tag, fee in (("gross", 0.0), ("net", FEE)):
                    r, sw = run_pos(d, mask.astype(float), fee)
                    m = metrics_hourly(r)
                    out.append(f"{tag}: ret={m['ret']:+8.1%} DD={m['maxDD']:6.1%} Sh={m['Sharpe']:+.2f}")
                r, sw = run_pos(d, mask.astype(float), FEE)
                yrs = len(d) / (24 * 365)
                print(f"  {sym:<4} {lbl:<9} {name:<17} inMkt={mask.mean():>4.0%} "
                      f"sw/yr={sw/yrs:>4.0f} feedrag={sw/yrs*FEE*100:>5.1f}%/yr | " + " | ".join(out))

    # ---------------- R8 overlay dispersion vs Sharpe noise
    print("\n" + "=" * 96)
    print("R8. S4 OVERLAY-HOUR DISPERSION vs THE SAMPLING NOISE OF A SHARPE RATIO")
    print("    SE(Sharpe) ~ sqrt((1+Sh^2/2)/T_years) . If the 24-hour spread << 1 SE, the")
    print("    rebalance hour carries NO information (and the franchise is hour-robust).")
    print("=" * 96)
    from session_structure import overlay_by_hour
    for sym in ("BTC", "ETH"):
        for lbl, per in (("FULL 2020-2026", ("2020-01-01", "2026-12-31")), ("POST-ETF", POST)):
            dd = slice_period(data[sym], per)
            sh = np.array([overlay_by_hour(dd, h)["Sharpe"] for h in range(24)])
            yrs = len(dd) / (24 * 365)
            se = np.sqrt((1 + sh.mean() ** 2 / 2) / yrs)
            print(f"  {sym:<4} {lbl:<15} T={yrs:.1f}yr  Sharpe mean={sh.mean():+.3f} "
                  f"sd={sh.std(ddof=1):.3f} spread={sh.max()-sh.min():.3f}  "
                  f"SE(Sharpe)={se:.3f}  spread/SE={(sh.max()-sh.min())/se:.2f}")
    print("\n  cross-check: does the SAME hour win in both symbols / both periods?")
    best = {}
    for sym in ("BTC", "ETH"):
        for lbl, per in (("FULL", ("2020-01-01", "2026-12-31")), ("POST", POST)):
            dd = slice_period(data[sym], per)
            sh = np.array([overlay_by_hour(dd, h)["Sharpe"] for h in range(24)])
            best[(sym, lbl)] = (int(sh.argmax()), int(sh.argmin()))
    for k, v in best.items():
        print(f"    {k[0]} {k[1]:<5} best hour={v[0]:>2}  worst hour={v[1]:>2}")


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    main()
