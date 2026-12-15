"""macro-conditioning-2026-08 — does macro state add info to the BTC+ETH SMA200 franchise?

Implements PREREG.txt EXACTLY. Run once, after PREREG was frozen:
    PYTHONPATH=. .venv/bin/python research/macro-conditioning-2026-08/harness.py \
        > research/macro-conditioning-2026-08/out_run.txt 2>&1

Structure: franchise (SMA200 long/flat, 6.5bps/switch, shift-1) x 4 exogenous non-crypto
macro states (each binary) -> for every (state, side, coin) compare franchise Sharpe
in-state vs out-state, in both sample halves, and again on franchise-LONG days only.
The long-days-only leg is the kill-type-4 (redundancy) test.
"""
from __future__ import annotations

import os
import sys
from glob import glob

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alpha-lab"))
from alpha_lib import btc_state, halving_band, phase_stats  # noqa: E402  (research/alpha-lab)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COST = 6.5e-4                      # per switch, PREREG §5
SMA_TREND = 200
RV_WIN, RV_MED_WIN, RV_MED_MIN = 20, 504, 252
HALF1_END = "2023-12-31"
HALF2_START = "2024-01-01"
MIN_N = 60                          # PREREG §6
COINS = ["BTC", "ETH"]


# ------------------------------------------------------------------ loading
def load_daily(source: str, sym: str) -> pd.Series:
    files = sorted(glob(os.path.join(ROOT, "data_store", source, sym, "1d", "*.parquet")))
    if not files:
        raise FileNotFoundError(f"no parquet for {source}/{sym}/1d")
    df = pd.concat([pd.read_parquet(f) for f in files])
    df = df.drop_duplicates(subset=["ts"], keep="last")
    idx = pd.to_datetime(df["ts"], unit="ms")
    return pd.Series(df["close"].to_numpy(), index=idx).sort_index()


# ------------------------------------------------------------------ franchise
def franchise(close: pd.Series, cost: float = COST) -> pd.DataFrame:
    """SMA200 daily long/flat overlay. signal on close t -> position on day t+1."""
    close = close.asfreq("D").ffill() if close.index.freq is None else close
    sma = close.rolling(SMA_TREND, min_periods=SMA_TREND).mean()
    sig = (close > sma).astype(float).where(sma.notna())
    pos = sig.shift(1)
    ret = close.pct_change(fill_method=None)
    switch = (pos - pos.shift(1)).abs()
    pnl = pos * ret - cost * switch
    return pd.DataFrame({"close": close, "pos": pos, "ret": ret, "pnl": pnl,
                         "switch": switch}).dropna(subset=["pos", "pnl"])


# ------------------------------------------------------------------ macro states
def to_crypto_calendar(state: pd.Series, calendar: pd.DatetimeIndex) -> pd.Series:
    """US-session state -> crypto daily calendar with the frozen 1-full-day PIT lag.

    ffill puts the most recent US close <= d on day d; the extra shift(1) on the daily
    calendar makes it the most recent US close <= d-1 (PREREG §5).
    """
    full = pd.date_range(state.index.min(), max(state.index.max(), calendar.max()), freq="D")
    return state.reindex(full).ffill().shift(1).reindex(calendar)


def build_states(calendar: pd.DatetimeIndex) -> dict[str, pd.Series]:
    spy, qqq, xom = (load_daily("stock", s) for s in ("SPY", "QQQ", "XOM"))
    out: dict[str, pd.Series] = {}
    for name, px, on, off in (("M1_SPX_trend", spy, "risk-on", "risk-off"),
                              ("M2_NDX_trend", qqq, "tech-on", "tech-off"),
                              ("M3_ENERGY_trend", xom, "energy-up", "energy-dn")):
        sma = px.rolling(SMA_TREND, min_periods=SMA_TREND).mean()
        st = pd.Series(np.where(px > sma, on, off), index=px.index).where(sma.notna())
        out[name] = to_crypto_calendar(st, calendar)
    rv = np.log(spy).diff().rolling(RV_WIN).std()
    med = rv.rolling(RV_MED_WIN, min_periods=RV_MED_MIN).median()
    st = pd.Series(np.where(rv > med, "highvol", "lowvol"), index=rv.index).where(
        rv.notna() & med.notna())
    out["M4_EQVOL_regime"] = to_crypto_calendar(st, calendar)
    return out


SIDES = {"M1_SPX_trend": ("risk-on", "risk-off"), "M2_NDX_trend": ("tech-on", "tech-off"),
         "M3_ENERGY_trend": ("energy-up", "energy-dn"),
         "M4_EQVOL_regime": ("highvol", "lowvol")}


# ------------------------------------------------------------------ stats
def sharpe(p: pd.Series) -> float:
    p = p.dropna()
    if len(p) < MIN_N or p.std() == 0:
        return np.nan
    return float(p.mean() / p.std() * np.sqrt(365))


def ann(p: pd.Series) -> float:
    """Annualised return earned ON THE CONDITIONED DAYS (365-day convention).

    Non-contiguous day set: compound the realised daily pnl of those days and scale to
    a 365-day year, i.e. 'what this state pays per year of days like this'.
    """
    p = p.dropna()
    if len(p) < MIN_N:
        return np.nan
    return float((1 + p).prod() ** (365 / len(p)) - 1)


def n_runs(mask: pd.Series) -> int:
    """Number of distinct contiguous episodes where mask is True (effective-n honesty)."""
    m = mask.fillna(False).to_numpy()
    return int(((m) & (~np.r_[False, m[:-1]])).sum())


# ------------------------------------------------------------------ main
def main() -> None:
    fr = {c: franchise(load_daily("binance", c)) for c in COINS}
    cal_start = max(fr[c].index.min() for c in COINS)
    cal = pd.date_range(cal_start, max(fr[c].index.max() for c in COINS), freq="D")
    states = build_states(cal)

    ok = pd.Series(True, index=cal)
    for s in states.values():
        ok &= s.notna()
    for c in COINS:
        ok &= fr[c]["pnl"].reindex(cal).notna()
    spy_end = load_daily("stock", "SPY").index.max()
    ok &= pd.Series(cal <= spy_end, index=cal)
    idx = cal[ok]
    start, end = idx.min(), idx.max()

    print("=" * 78)
    print("macro-conditioning-2026-08 — TEST RUN (single, post-PREREG-freeze)")
    print("=" * 78)
    print("\n[1] DATA COVERAGE")
    for c in COINS:
        f = fr[c]
        print(f"  {c:4s} daily close {f.index.min().date()}..{f.index.max().date()} "
              f"n={len(f)}  franchise valid from {f.index.min().date()}")
    for s in ("SPY", "QQQ", "XOM"):
        px = load_daily("stock", s)
        print(f"  {s:4s} daily close {px.index.min().date()}..{px.index.max().date()} "
              f"n={len(px)} (US sessions)")
    print("  BLOCKED-DATA: UUP(DXY) / GLD(gold) / TLT-IEF(rates) — absent locally, "
          "16 fetch attempts all blocked (see PREREG §4)")
    print(f"\n  SAMPLE (frozen rule): {start.date()} .. {end.date()}  n={len(idx)} days")
    print(f"    HALF-1 {start.date()}..{HALF1_END}: "
          f"n={(idx <= HALF1_END).sum()}")
    print(f"    HALF-2 {HALF2_START}..{end.date()}: "
          f"n={(idx >= HALF2_START).sum()}")

    print("\n[2] BASE FRANCHISE (SMA200 long/flat, 6.5bps/switch) over the sample")
    base_rows = []
    for c in COINS:
        p = fr[c]["pnl"].reindex(idx)
        pos = fr[c]["pos"].reindex(idx)
        sw = fr[c]["switch"].reindex(idx).sum()
        print(f"  {c}: Sharpe {sharpe(p):+.3f}  ann {ann(p):+.2%}  "
              f"long-day frac {pos.mean():.3f}  switches {sw:.0f}  n={len(p)}")
        base_rows.append((c, sharpe(p), ann(p)))
    blend = (fr["BTC"]["pnl"].reindex(idx) + fr["ETH"]["pnl"].reindex(idx)) / 2
    print(f"  BLEND 50/50 (descriptive only): Sharpe {sharpe(blend):+.3f} ann {ann(blend):+.2%}")

    print("\n[3] REDUNDANCY DIAGNOSTIC — how much does each macro state already know "
          "about the franchise's own state?")
    print(f"  {'state':18s} {'side':10s} {'n':>5s} {'BTC frac-long':>14s} {'ETH frac-long':>14s}"
          f" {'episodes':>9s}")
    for st, (sa, sb) in SIDES.items():
        s = states[st].reindex(idx)
        for side in (sa, sb):
            m = s == side
            print(f"  {st:18s} {side:10s} {int(m.sum()):5d} "
                  f"{fr['BTC']['pos'].reindex(idx)[m].mean():14.3f} "
                  f"{fr['ETH']['pos'].reindex(idx)[m].mean():14.3f} {n_runs(m):9d}")
    for st in SIDES:
        s = states[st].reindex(idx)
        for c in COINS:
            agree = (((s == SIDES[st][0]) & (fr[c]['pos'].reindex(idx) == 1))
                     | ((s == SIDES[st][1]) & (fr[c]['pos'].reindex(idx) == 0))).mean()
            print(f"  agreement({st}, {c}-franchise-state) = {agree:.3f}")

    print("\n[4] THE 16 LOOKS — Sharpe in-state vs out-state (frozen test a/b/c)")
    rows = []
    for st, (sa, sb) in SIDES.items():
        s = states[st].reindex(idx)
        for coin in COINS:
            p = fr[coin]["pnl"].reindex(idx)
            pos = fr[coin]["pos"].reindex(idx)
            for side in (sa, sb):
                m_in = s == side
                m_out = s == (sb if side == sa else sa)
                sh_in, sh_out = sharpe(p[m_in]), sharpe(p[m_out])
                d_full = sh_in - sh_out
                halves = {}
                for hname, hmask in (("h1", idx <= HALF1_END), ("h2", idx >= HALF2_START)):
                    hm = pd.Series(hmask, index=idx)
                    a, b = p[m_in & hm], p[m_out & hm]
                    halves[hname] = (np.nan if min(len(a.dropna()), len(b.dropna())) < MIN_N
                                     else sharpe(a) - sharpe(b))
                    halves[hname + "_n"] = (int(m_in.__and__(hm).sum()),
                                            int(m_out.__and__(hm).sum()))
                lm = pos == 1
                sh_in_l, sh_out_l = sharpe(p[m_in & lm]), sharpe(p[m_out & lm])
                d_long = sh_in_l - sh_out_l
                a_ok = abs(d_full) >= 0.5 if np.isfinite(d_full) else False
                if not (np.isfinite(halves["h1"]) and np.isfinite(halves["h2"])):
                    b_ok, b_note = False, "INSUFFICIENT-N"
                else:
                    b_ok = np.sign(halves["h1"]) == np.sign(halves["h2"])
                    b_note = "same-sign" if b_ok else "sign-flip"
                c_ok = (np.isfinite(d_long) and np.sign(d_long) == np.sign(d_full)
                        and abs(d_long) >= 0.5)
                if a_ok and b_ok and c_ok:
                    verdict = "PROMISING-CONDITIONING"
                elif a_ok and not c_ok:
                    verdict = "KILL-REDUNDANT(type4)"
                elif not a_ok:
                    # token deliberately NOT the bare string "NULL": pandas.read_csv's
                    # default na_values turns "NULL" into NaN and silently eats the verdict.
                    verdict = "NULL-NO-SPLIT"
                else:
                    verdict = "KILL-REDUNDANT(type4)"
                rows.append(dict(
                    state=st, side=side, coin=coin,
                    n_in=int(m_in.sum()), n_out=int(m_out.sum()),
                    sharpe_in=round(sh_in, 3), sharpe_out=round(sh_out, 3),
                    ann_in=round(ann(p[m_in]), 4), ann_out=round(ann(p[m_out]), 4),
                    d_full=round(d_full, 3),
                    d_half1=round(halves["h1"], 3) if np.isfinite(halves["h1"]) else np.nan,
                    d_half2=round(halves["h2"], 3) if np.isfinite(halves["h2"]) else np.nan,
                    n_in_h1=halves["h1_n"][0], n_in_h2=halves["h2_n"][0],
                    fraclong_in=round(float(pos[m_in].mean()), 3),
                    fraclong_out=round(float(pos[m_out].mean()), 3),
                    n_long_in=int((m_in & lm).sum()), n_long_out=int((m_out & lm).sum()),
                    sharpe_long_in=round(sh_in_l, 3), sharpe_long_out=round(sh_out_l, 3),
                    d_long=round(d_long, 3),
                    a_pass=a_ok, b_pass=b_ok, b_note=b_note, c_pass=c_ok,
                    verdict=verdict))

    hdr = (f"  {'state':16s} {'side':10s} {'coin':4s} {'n_in':>5s} {'Sh_in':>7s} "
           f"{'Sh_out':>7s} {'D_full':>7s} {'D_h1':>7s} {'D_h2':>7s} {'D_long':>7s} "
           f"{'a':>1s} {'b':>1s} {'c':>1s}  verdict")
    print(hdr)
    for r in rows:
        print(f"  {r['state']:16s} {r['side']:10s} {r['coin']:4s} {r['n_in']:5d} "
              f"{r['sharpe_in']:+7.3f} {r['sharpe_out']:+7.3f} {r['d_full']:+7.3f} "
              f"{r['d_half1']:+7.3f} {r['d_half2']:+7.3f} {r['d_long']:+7.3f} "
              f"{int(r['a_pass']):1d} {int(r['b_pass']):1d} {int(r['c_pass']):1d}  "
              f"{r['verdict']}")

    print("\n[5] LONG-DAYS-ONLY DETAIL (the kill-type-4 test): Sharpe among franchise-LONG days")
    print(f"  {'state':16s} {'side':10s} {'coin':4s} {'nL_in':>6s} {'nL_out':>6s} "
          f"{'ShL_in':>7s} {'ShL_out':>7s} {'D_long':>7s} {'D_full':>7s} {'shrink':>7s}")
    for r in rows:
        shrink = (abs(r["d_long"]) / abs(r["d_full"])) if abs(r["d_full"]) > 1e-9 else np.nan
        print(f"  {r['state']:16s} {r['side']:10s} {r['coin']:4s} {r['n_long_in']:6d} "
              f"{r['n_long_out']:6d} {r['sharpe_long_in']:+7.3f} {r['sharpe_long_out']:+7.3f} "
              f"{r['d_long']:+7.3f} {r['d_full']:+7.3f} {shrink:7.2f}")

    print("\n[6] PHASE BREAKDOWN (lab rule |Sharpe|>=0.7) — base franchise")
    for c in COINS:
        p = fr[c]["pnl"].reindex(idx)
        band = halving_band(pd.DatetimeIndex(idx))
        st = btc_state(fr["BTC"]["close"].reindex(idx))
        lab = pd.Series([f"{b}|btc-{s}" for b, s in zip(band, st)], index=idx)
        print(f"  --- {c} franchise, halving_band x btc_state ---")
        ps = phase_stats(p, lab)
        print("    " + ps.to_string(index=False).replace("\n", "\n    ") if len(ps)
              else "    (no bucket >= 30 days)")

    print("\n[7] PHASE BREAKDOWN by macro side (conditions with |Sh_in|>=0.7 or |D_full|>=0.5)")
    band = halving_band(pd.DatetimeIndex(idx))
    for st_name, (sa, sb) in SIDES.items():
        s = states[st_name].reindex(idx)
        for coin in COINS:
            p = fr[coin]["pnl"].reindex(idx)
            sel = [r for r in rows if r["state"] == st_name and r["coin"] == coin
                   and (abs(r["sharpe_in"]) >= 0.7 or abs(r["d_full"]) >= 0.5)]
            if not sel:
                continue
            lab = pd.Series([f"{b}|{v}" for b, v in zip(band, s)], index=idx)
            print(f"  --- {st_name} x {coin} ---")
            ps = phase_stats(p, lab)
            print("    " + ps.to_string(index=False).replace("\n", "\n    ") if len(ps)
                  else "    (no bucket >= 30 days)")

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(HERE, "results.csv"), index=False)
    print(f"\n[8] results.csv written: {len(out)} looks")
    print("  verdict counts:", out["verdict"].value_counts().to_dict())
    print("  passing (a):", int(out["a_pass"].sum()), "/ passing (b):", int(out["b_pass"].sum()),
          "/ passing (c):", int(out["c_pass"].sum()))


if __name__ == "__main__":
    main()
