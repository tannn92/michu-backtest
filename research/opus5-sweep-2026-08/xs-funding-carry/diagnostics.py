"""Skeptical diagnostics for the cross-sectional funding-carry factor.

These are CONTROLS and BIAS CHECKS, not strategy variants. None of them can rescue a
failing primary spec; they exist to explain what the P&L actually is.

  A. Control signals   : pure XS reversal (trailing return) vs funding vs orthogonalised
  B. Crash-dependence  : drop best week + best 1% of days (pre-reg criterion 6)
  C. Neutrality        : realised beta/corr to equal-weight universe and to BTC
  D. Concentration     : share of total P&L from the top-N days
  E. Leg attribution   : long leg vs short leg
  F. Survivorship      : re-run on the survivorship-FREE universe (delisted coins included)
  G. Carry-only bound  : what the funding component alone earns, net of costs

Usage:
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/xs-funding-carry/diagnostics.py train
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/xs-funding-carry/diagnostics.py test
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

from xs_carry import ANN, TEST, TRAIN, Cfg, build_panel, fmt, run, stats  # noqa: E402

DEAD = os.path.join(HERE, "_deadcache")


# --------------------------------------------------------------- survivorship-free panel
def build_panel_survivorship_free(base: dict[str, pd.DataFrame], cache: str = DEAD,
                                  replace: bool = False) -> dict[str, pd.DataFrame]:
    """Add extra Binance USDT perps to the panel, so the universe at each date is the
    universe as it actually was, not the one that survived / was selected in 2026.

    cache=DEAD      -> add the 25 fully-delisted symbols to the michu 43
    cache=_unicache -> the FULL contemporaneous Binance perp universe (replace=True)
    """
    C, V, F = base["close"].copy(), base["dvol"].copy(), base["fund"].copy()
    if replace:
        C, V, F = (C.iloc[:, :0].copy(), V.iloc[:, :0].copy(), F.iloc[:, :0].copy())
    add_c, add_v, add_f = {}, {}, {}
    for pk in sorted(glob.glob(os.path.join(cache, "*__px.parquet"))):
        sym = os.path.basename(pk).replace("__px.parquet", "")
        px = pd.read_parquet(pk)
        if len(px) < 60:
            continue
        fd = pd.read_parquet(pk.replace("__px", "__fd"))
        if len(fd) < 30:
            continue
        px["d"] = pd.to_datetime(px["ts"], unit="ms").dt.floor("D")
        px = px.drop_duplicates("d").set_index("d").sort_index()
        fd["d"] = pd.to_datetime(fd["ts"], unit="ms").dt.floor("D")
        name = f"*{sym}"
        add_c[name] = px["close"]
        add_v[name] = px["close"] * px["volume"]
        add_f[name] = fd.groupby("d")["rate"].sum()
    if not add_c:
        return base
    AC = pd.DataFrame(add_c).reindex(C.index)
    AV = pd.DataFrame(add_v).reindex(C.index)
    AF = pd.DataFrame(add_f).reindex(C.index)
    AF = AF.where(AC.notna())
    return {
        "close": pd.concat([C, AC], axis=1),
        "dvol": pd.concat([V, AV], axis=1),
        "fund": pd.concat([F, AF], axis=1),
    }


def bench(panel, start, end) -> pd.DataFrame:
    C = panel["close"]
    sub = C.loc[start:end]
    ew = sub.pct_change().mean(axis=1)
    col = "BTC" if "BTC" in sub.columns else next(c for c in sub.columns if c.endswith("BTCUSDT"))
    return pd.DataFrame({"ew": ew, "btc": sub[col].pct_change()})


def crash_test(r: pd.Series) -> tuple[dict, dict, dict]:
    """Pre-reg criterion 6: drop the best week, then also the best 1% of days."""
    per = r.index.to_period("W")
    best_wk = r.groupby(per).sum().idxmax()
    r1 = r[per != best_wk]
    thr = r1.quantile(0.99)
    r2 = r1[r1 < thr]
    return stats(r), stats(r1), stats(r2)


def concentration(r: pd.Series) -> str:
    tot = r.sum()
    s = r.sort_values(ascending=False)
    out = []
    for k in (1, 5, 10, 20):
        out.append(f"top{k}d={s.iloc[:k].sum()/tot*100:.0f}%")
    return "  P&L share: " + "  ".join(out) + f"  (total sum of daily rets={tot*100:.1f}%)"


def broad_section(broad, period, tag):
    start, end = period
    print(f"\n[I] FULL CONTEMPORANEOUS BINANCE PERP UNIVERSE (no universe-selection bias) — {tag}")
    print(f"   universe columns: {broad['close'].shape[1]}")
    for liq in (False, True):
        r = run(broad, Cfg(liq_screen=liq, label="broad"), start, end)
        d = r.daily
        nm = "broad + liq-screen" if liq else "broad (all names)"
        print("   " + fmt(nm, stats(d["r_net"]))
              + f" | fund={d['r_fd'].mean()*ANN*100:+6.2f}% px={d['r_px'].mean()*ANN*100:+7.2f}%")
        print(f"      avg eligible N={r.avg_n:.0f} avg K={r.avg_k:.0f} turnover={r.turnover:.0f}x "
              f"spread={r.spread*1e4:.1f}bps/d")
        a, b, c = crash_test(d["r_net"])
        print("      " + fmt("minus best wk + best 1% days", c))
        print("      " + concentration(d["r_net"]))
        for y, g in d.groupby(d.index.year):
            print("      " + fmt(f"  {y}", stats(g["r_net"]))
                  + f" | fund={g['r_fd'].mean()*ANN*100:+6.2f}% px={g['r_px'].mean()*ANN*100:+7.2f}%")


def section(panel, period, tag, dead_panel=None):
    start, end = period
    print(f"\n{'#'*118}\n#  DIAGNOSTICS — {tag}: {start} .. {end}\n{'#'*118}")
    base = Cfg(label="fund (hypothesis)")
    rp = run(panel, base, start, end)
    d = rp.daily

    # ---------------------------------------------------------------- A. controls
    print("\n[A] CONTROL SIGNALS — same portfolio machinery, different ranking signal (NET)")
    ctrl = {}
    for mode, name in [
        ("fund", "funding (the hypothesis)"),
        ("ret", "trailing 7d RETURN (pure XS reversal)"),
        ("fund_resid", "funding ORTHOGONAL to return"),
        ("ret_resid", "return ORTHOGONAL to funding"),
    ]:
        r = run(panel, Cfg(sigmode=mode, label=name), start, end)
        ctrl[mode] = r
        s = stats(r.daily["r_net"])
        print("   " + fmt(name, s)
              + f" | fundcomp={r.daily['r_fd'].mean()*ANN*100:+6.2f}% pxcomp={r.daily['r_px'].mean()*ANN*100:+7.2f}%")

    # ---------------------------------------------------------------- B. crash dependence
    print("\n[B] CRASH-DEPENDENCE (pre-reg criterion 6)")
    a, b, c = crash_test(d["r_net"])
    print("   " + fmt("full sample", a))
    print("   " + fmt("minus best WEEK", b))
    print("   " + fmt("minus best week + best 1% days", c))

    # ---------------------------------------------------------------- C. neutrality
    print("\n[C] REALISED NEUTRALITY")
    bm = bench(panel, start, end).reindex(d.index)
    for col in ("ew", "btc"):
        x = bm[col].dropna()
        y = d["r_net"].reindex(x.index).dropna()
        x = x.reindex(y.index)
        beta = float(np.polyfit(x, y, 1)[0])
        print(f"   vs {col:<4} beta={beta:+.3f}  corr={float(np.corrcoef(x, y)[0,1]):+.3f}"
              f"  ({col} ann ret={float((1+x).prod()**(ANN/len(x))-1)*100:+.1f}%)")

    # ---------------------------------------------------------------- D. concentration
    print("\n[D] P&L CONCENTRATION")
    print(concentration(d["r_net"]))

    # ---------------------------------------------------------------- E. by year
    print("\n[E] BY CALENDAR YEAR (NET)")
    for y, g in d.groupby(d.index.year):
        print("   " + fmt(str(y), stats(g["r_net"]))
              + f" | fund={g['r_fd'].mean()*ANN*100:+6.2f}% px={g['r_px'].mean()*ANN*100:+7.2f}%")

    # ---------------------------------------------------------------- H. timing / leak control
    print("\n[H] TIMING CONTROL — extra lag between last signal input and execution (NET)")
    print(f"   signal quality: mean funding spread short-leg minus long-leg = {rp.spread*1e4:.1f} bps/day"
          f"  |  mean XS Spearman(funding, 7d return) = {rp.rank_ic:+.3f}")
    for lg in (0, 1, 3, 7):
        r = run(panel, Cfg(lag=lg, label=f"lag={lg}d"), start, end)
        print("   " + fmt(f"lag {lg}d", stats(r.daily["r_net"]))
              + f" | fund={r.daily['r_fd'].mean()*ANN*100:+6.2f}% px={r.daily['r_px'].mean()*ANN*100:+7.2f}%")

    # ---------------------------------------------------------------- G. carry-only
    print("\n[G] CARRY-ONLY (funding component minus costs; i.e. if price were truly neutral)")
    carry_only = d["r_fd"] + d["r_cost"]
    print("   " + fmt("funding - costs", stats(carry_only)))
    print("   " + fmt("price component alone", stats(d["r_px"])))

    # ---------------------------------------------------------------- F. survivorship
    if dead_panel is not None:
        print("\n[F] SURVIVORSHIP-FREE UNIVERSE (delisted coins reinstated)")
        print(f"   universe columns: {panel['close'].shape[1]} -> {dead_panel['close'].shape[1]}")
        rs = run(dead_panel, Cfg(label="surv-free"), start, end)
        ds = rs.daily
        print("   " + fmt("surv-free NET", stats(ds["r_net"]))
              + f" | fund={ds['r_fd'].mean()*ANN*100:+6.2f}% px={ds['r_px'].mean()*ANN*100:+7.2f}%")
        print("   " + fmt("surv-free GROSS", stats(ds["r_gross"])))
        print(f"   avg eligible N={rs.avg_n:.1f} (vs {rp.avg_n:.1f})  avg K={rs.avg_k:.1f}")
        a2, b2, c2 = crash_test(ds["r_net"])
        print("   " + fmt("surv-free minus best wk + 1%", c2))
        print("   " + concentration(ds["r_net"]))
        print("   by year:")
        for y, g in ds.groupby(ds.index.year):
            print("      " + fmt(str(y), stats(g["r_net"]))
                  + f" | fund={g['r_fd'].mean()*ANN*100:+6.2f}% px={g['r_px'].mean()*ANN*100:+7.2f}%")
        # worst individual holdings
        return rp, rs
    return rp, None


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "train"
    uni = sys.argv[2] if len(sys.argv) > 2 else None
    panel = build_panel()
    dp = None
    if os.path.isdir(DEAD) and glob.glob(os.path.join(DEAD, "*__px.parquet")):
        dp = build_panel_survivorship_free(panel)
    broad = None
    if uni and os.path.isdir(uni):
        broad = build_panel_survivorship_free(panel, cache=uni, replace=True)
    for key, per, tag in (("train", TRAIN, "TRAIN"), ("test", TEST, "TEST (post-ETF)")):
        if which in (key, "both"):
            section(panel, per, tag, dp)
            if broad is not None:
                broad_section(broad, per, tag)
