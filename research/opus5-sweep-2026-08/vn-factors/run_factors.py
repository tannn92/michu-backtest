"""Run the pre-registered VN factor study (PREREG.md). Prints every table in FINDINGS.md.

Usage:
  .venv/bin/python research/opus5-sweep-2026-08/vn-factors/run_factors.py <scratch> [section]
sections: diag | ladder | primary | decay | robust | all
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import vn_factors as vf                                            # noqa: E402
from vn_panel import load_panel                                    # noqa: E402
from vn_sim import ANN, Frictions, metrics, simulate, yearly_full  # noqa: E402

# T+2 settlement regime: HOSE moved settlement to ~11:30-13:00 on T+2 on 2022-08-29,
# which made shares sellable in the T+2 AFTERNOON session. Before that they landed after
# the close of T+2 -> first sellable session was T+3. Primary model is date-dependent.
T2_RULE_DATE = pd.Timestamp("2022-08-29")

FR_NET = Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0015, cost_sell=0.0025)
FR_GROSS = Frictions.none()


def hold_array(cal: pd.DatetimeIndex) -> np.ndarray:
    return np.where(cal < T2_RULE_DATE, 3, 2).astype(int)


def _fmt(m: dict, extra: str = "") -> str:
    return (f"CAGR {m['cagr']:+7.2%}  vol {m['vol']:6.2%}  Sharpe {m['sharpe']:+5.2f}  "
            f"maxDD {m['maxdd']:7.2%}{extra}")


class Study:
    def __init__(self, scratch: str):
        self.p = load_panel(scratch)
        self.cal = self.p["close"].index
        self.avail = self.p["close"].notna()
        self.medturn = self.p["turnover"].rolling(
            vf.TURN_WIN, min_periods=int(0.6 * vf.TURN_WIN)).median()
        self.hold = hold_array(self.cal)
        self._elig_cache: dict = {}

    def elig(self, hist: int, min_turn: float = vf.MIN_TURNOVER) -> pd.DataFrame:
        key = (hist, min_turn)
        if key not in self._elig_cache:
            hist_ok = self.avail.rolling(hist, min_periods=hist).sum() >= 0.9 * hist
            self._elig_cache[key] = (self.avail & hist_ok
                                     & (self.medturn >= min_turn)
                                     & (self.p["close"] >= vf.MIN_PRICE))
        return self._elig_cache[key]

    def universe(self, freq: str, hist: int, top_n: int = vf.TOP_N,
                 min_turn: float = vf.MIN_TURNOVER) -> dict:
        dates = vf._rebal_dates(self.cal, freq)
        return vf.universe_at(self.elig(hist, min_turn), self.medturn, dates, top_n=top_n)

    def run(self, targets: dict, fr: Frictions, date_hold: bool = True) -> dict:
        mh = self.hold if (date_hold and fr.min_hold) else None
        return simulate(self.p, targets, fr, min_hold_by_date=mh)


# ---------------------------------------------------------------------------
def factor_legs(st: Study, name: str, top_n: int = vf.TOP_N, q: int = vf.QUINTILE,
                mom_lb: int = 252, mom_skip: int = 21, rev_win: int = 5,
                vol_win: int = 126, freq: str | None = None):
    if name == "MOM":
        uni = st.universe(freq or "M", vf.HIST_MOM, top_n)
        sig = vf.sig_momentum(st.p, mom_lb, mom_skip)
        long_high = True
    elif name == "REV":
        uni = st.universe(freq or "W", vf.HIST_REV, top_n)
        sig = vf.sig_reversal(st.p, rev_win)
        long_high = False        # long the LOSERS
    elif name == "LOWVOL":
        uni = st.universe(freq or "M", vf.HIST_MOM, top_n)
        sig = vf.sig_lowvol(st.p, vol_win)
        long_high = False        # long the LOWEST vol
    else:
        raise ValueError(name)
    longs, shorts = vf.quantile_legs(sig, uni, q=q, long_high=long_high)
    return uni, longs, shorts


# ---------------------------------------------------------------------------
def sec_diag(st: Study) -> None:
    print("=" * 100)
    print("SECTION 1 — panel & universe diagnostics")
    print("=" * 100)
    c = st.p["close"]
    dead = [s for s in c.columns if c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    print(f"pool: {c.shape[1]} VN equities, {c.shape[0]} sessions "
          f"{c.index[0].date()}..{c.index[-1].date()}")
    print(f"  of which series END early (delisted / suspended / demoted) = {len(dead)} "
          f"({len(dead) / c.shape[1]:.0%})  <- survivorship control")
    uni = st.universe("M", vf.HIST_MOM)
    dates = sorted(uni)
    print(f"monthly rebalances with >= {vf.MIN_NAMES} eligible names: {len(dates)} "
          f"({dates[0].date()} .. {dates[-1].date()})")
    sizes = pd.Series({d: len(v) for d, v in uni.items()})
    print("universe size by year (median):")
    print("   " + "  ".join(f"{y}:{int(v)}" for y, v in sizes.groupby(sizes.index.year).median().items()))
    # how much of the universe is made of names that later die
    deadset = set(dead)
    frac = pd.Series({d: np.mean([s in deadset for s in v]) for d, v in uni.items()})
    print(f"share of universe members that eventually stop trading: "
          f"mean {frac.mean():.1%}  (2012 {frac[frac.index.year == 2012].mean():.1%}, "
          f"2018 {frac[frac.index.year == 2018].mean():.1%})")
    start, cut, end = vf.split_dates(st.cal, dates[0])
    print(f"\nSPLIT  full {start.date()} .. {end.date()}   "
          f"TRAIN {start.date()} .. {cut.date()}   TEST {cut.date()} .. {end.date()}")
    lu, ld = st.p["lim_up"], st.p["lim_dn"]
    m = st.avail
    print(f"price-limit locks: limit-UP  {lu.sum().sum() / m.sum().sum():.2%} of stock-days, "
          f"limit-DOWN {ld.sum().sum() / m.sum().sum():.2%}")
    return start, cut, end


def _slice(eq: pd.Series, a, b) -> pd.Series:
    s = eq[(eq.index >= a) & (eq.index <= b)]
    return s / s.iloc[0]


def _excess_series(peq: pd.Series, beq: pd.Series, a, b) -> pd.Series:
    """Daily portfolio-minus-benchmark return over [a, b] (for a t-stat)."""
    pr = _slice(peq, a, b).pct_change().dropna()
    br = _slice(beq, a, b).pct_change().dropna()
    j = pd.concat([pr.rename("p"), br.rename("b")], axis=1).dropna()
    return j["p"] - j["b"]


def sec_ladder(st: Study, split) -> None:
    start, cut, end = split
    print("\n" + "=" * 100)
    print("SECTION 2 — friction ladder (FULL sample, long-only quintile, top-100 universe)")
    print("   each row adds ONE real HOSE friction; the delta is what that friction costs")
    print("=" * 100)
    steps = [
        ("A gross, same-close fill", Frictions(lag=0, min_hold=0, limits=False,
                                               cost_buy=0, cost_sell=0, retry=1), False),
        ("B + t+1 close fill      ", Frictions(lag=1, min_hold=0, limits=False,
                                               cost_buy=0, cost_sell=0, retry=1), False),
        ("C + T+2/T+3 settlement  ", Frictions(lag=1, min_hold=2, limits=False,
                                               cost_buy=0, cost_sell=0, retry=1), True),
        ("D + -+7% limit locks    ", Frictions(lag=1, min_hold=2, limits=True,
                                               cost_buy=0, cost_sell=0, retry=3), True),
        ("E + costs 15/25bp = NET ", FR_NET, True),
    ]
    for name in ("MOM", "REV", "LOWVOL"):
        uni, longs, _ = factor_legs(st, name)
        print(f"\n--- {name} (long leg) ---")
        prev = None
        for label, fr, dh in steps:
            res = st.run(longs, fr, date_hold=dh)
            m = metrics(_slice(res["equity"], start, end))
            d = "" if prev is None else f"   dCAGR {m['cagr'] - prev:+6.2%}"
            print(f"  {label}  {_fmt(m)}  turn/yr {res['turnover_ann']:5.2f}{d}")
            prev = m["cagr"]
        bres = st.run(vf.ew_universe_targets(uni), FR_NET, date_hold=True)
        bm = metrics(_slice(bres["equity"], start, end))
        print(f"  {'EW-UNIV benchmark (net) ':<24}  {_fmt(bm)}  turn/yr {bres['turnover_ann']:5.2f}")


def sec_primary(st: Study, split) -> dict:
    start, cut, end = split
    print("\n" + "=" * 100)
    print("SECTION 3 — PRIMARY spec, NET, all frictions:  long quintile vs EW-UNIV vs VN-Index")
    print("=" * 100)
    out = {}
    for name in ("MOM", "REV", "LOWVOL"):
        uni, longs, shorts = factor_legs(st, name)
        pres = st.run(longs, FR_NET)
        bres = st.run(vf.ew_universe_targets(uni), FR_NET)
        peq, beq = pres["equity"], bres["equity"]
        ieq = vf.index_equity(st.p, max(peq.index[0], start), end)
        row = {}
        split_bounds = {"TRAIN": (start, cut), "TEST": (cut, end), "FULL": (start, end)}
        for tag, a, b in (("TRAIN", start, cut), ("TEST", cut, end), ("FULL", start, end)):
            pm = metrics(_slice(peq, a, b))
            bm = metrics(_slice(beq, a, b))
            im = metrics(_slice(ieq, a, b))
            row[tag] = dict(p=pm, b=bm, i=im)
        out[name] = dict(row=row, peq=peq, beq=beq, ieq=ieq, pres=pres, bres=bres,
                         longs=longs, shorts=shorts, uni=uni)
        print(f"\n--- {name} ---   turnover/yr {pres['turnover_ann']:.2f} "
              f"(bench {bres['turnover_ann']:.2f})  forced-liquidations {pres['forced_liq']}  "
              f"blocked buys {pres['blocked_buy']} / sells {pres['blocked_sell']}")
        for tag in ("TRAIN", "TEST", "FULL"):
            r = row[tag]
            print(f"  {tag:<6} factor   {_fmt(r['p'])}")
            print(f"  {'':<6} EW-UNIV  {_fmt(r['b'])}")
            print(f"  {'':<6} VN-Index {_fmt(r['i'])}")
            print(f"  {'':<6} EXCESS vs EW-UNIV {r['p']['cagr'] - r['b']['cagr']:+7.2%}/yr   "
                  f"vs VN-Index {r['p']['cagr'] - r['i']['cagr']:+7.2%}/yr   "
                  f"dSharpe(EW) {r['p']['sharpe'] - r['b']['sharpe']:+5.2f}  "
                  f"dMaxDD(EW) {r['p']['maxdd'] - r['b']['maxdd']:+6.2%}")
            a, b_ = split_bounds[tag]
            ex = _excess_series(peq, beq, a, b_)
            ar = ex.mean() * ANN
            tt = ex.mean() / ex.std() * np.sqrt(len(ex)) if ex.std() > 0 else np.nan
            print(f"  {'':<6} arithmetic excess {ar:+7.2%}/yr  t={tt:+5.2f}  "
                  f"(geometric-minus-arithmetic gap = concentration/vol drag)")
    return out


def sec_years(st: Study, res: dict, split) -> None:
    start, cut, end = split
    print("\n" + "=" * 100)
    print("SECTION 4 — calendar-year returns, NET (factor / EW-UNIV / VN-Index / excess)")
    print("=" * 100)
    for name, d in res.items():
        py = yearly_full(d["peq"][d["peq"].index >= start])
        by = yearly_full(d["beq"][d["beq"].index >= start])
        iy = yearly_full(d["ieq"])
        tab = pd.DataFrame({"factor": py, "EWUNIV": by, "VNIndex": iy})
        tab["excess"] = tab["factor"] - tab["EWUNIV"]
        tab["split"] = np.where(tab.index <= cut.year - (1 if cut.month < 12 else 0),
                                "train", "TEST")
        tab.loc[tab.index == cut.year, "split"] = "split"
        print(f"\n--- {name} ---")
        print(tab.to_string(float_format=lambda x: f"{x:+7.1%}"))
        te = tab[tab["split"] == "TEST"]["excess"].dropna()
        print(f"  TEST years with positive excess: {(te > 0).sum()}/{len(te)} "
              f"= {(te > 0).mean():.0%}  (criterion 4 needs >= 55%)")


def sec_verdict(res: dict, split) -> None:
    print("\n" + "=" * 100)
    print("SECTION 5 — pre-registered criteria (evaluated on TEST, NET, primary spec)")
    print("=" * 100)
    for name, d in res.items():
        r = d["row"]
        tr, te = r["TRAIN"], r["TEST"]
        exc_te = te["p"]["cagr"] - te["b"]["cagr"]
        exc_tr = tr["p"]["cagr"] - tr["b"]["cagr"]
        exc_ix = te["p"]["cagr"] - te["i"]["cagr"]
        dsh = te["p"]["sharpe"] - te["b"]["sharpe"]
        ddd = te["p"]["maxdd"] - te["b"]["maxdd"]
        lowvol = name == "LOWVOL"
        c1 = (exc_te >= -0.01) if lowvol else (exc_te > 0.03 and exc_ix > 0.03)
        c2 = dsh >= (0.30 if lowvol else 0.20)
        c3 = ((te["p"]["sharpe"] - te["b"]["sharpe"] > 0) and
              (tr["p"]["sharpe"] - tr["b"]["sharpe"] > 0)) if lowvol else (exc_tr > 0)
        c5 = (ddd > 0) if lowvol else (ddd > -0.10)
        print(f"\n--- {name} ---")
        print(f"  c1 excess/return bar   : {'PASS' if c1 else 'FAIL'}  "
              f"(TEST excess vs EW-UNIV {exc_te:+.2%}/yr, vs VN-Index {exc_ix:+.2%}/yr)")
        print(f"  c2 Sharpe bar          : {'PASS' if c2 else 'FAIL'}  (dSharpe {dsh:+.2f})")
        print(f"  c3 TRAIN/TEST agreement: {'PASS' if c3 else 'FAIL'}  "
              f"(TRAIN excess {exc_tr:+.2%}/yr)")
        print(f"  c5 drawdown bar        : {'PASS' if c5 else 'FAIL'}  (dMaxDD {ddd:+.2%})")


def sec_ls(st: Study, res: dict, split) -> None:
    start, cut, end = split
    print("\n" + "=" * 100)
    print("SECTION 6 — long/short quintile paper spread (GROSS, untradeable in VN: no borrow)")
    print("=" * 100)
    for name, d in res.items():
        sp = vf.ls_spread(st.p, d["longs"], d["shorts"])
        for tag, a, b in (("TRAIN", start, cut), ("TEST", cut, end), ("FULL", start, end)):
            s = sp[(sp.index >= a) & (sp.index <= b)]
            ar, sh = vf.ann_stats(s)
            print(f"  {name:<7} {tag:<6} L-S gross {ar:+7.2%}/yr  Sharpe {sh:+5.2f}")


def sec_decay(st: Study, split) -> None:
    start, cut, end = split
    print("\n" + "=" * 100)
    print("SECTION 7 — reversal alpha by HOLDING PERIOD: how much of it T+2 makes unreachable")
    print("=" * 100)
    cal = st.cal
    elig = st.elig(vf.HIST_REV)
    sig = vf.sig_reversal(st.p, 5)
    for k in (1, 2, 3, 5, 10, 21):
        dates = list(cal[::k])
        uni = vf.universe_at(elig, st.medturn, dates)
        longs, shorts = vf.quantile_legs(sig, uni, long_high=False)
        if not longs:
            continue
        g = st.run(longs, Frictions(lag=1, min_hold=0, limits=False, cost_buy=0,
                                    cost_sell=0, retry=1), date_hold=False)
        n = st.run(longs, FR_NET)
        bg = st.run(vf.ew_universe_targets(uni),
                    Frictions(lag=1, min_hold=0, limits=False, cost_buy=0, cost_sell=0,
                              retry=1), date_hold=False)
        gm = metrics(_slice(g["equity"], start, end))
        nm = metrics(_slice(n["equity"], start, end))
        bm = metrics(_slice(bg["equity"], start, end))
        legal = "LEGAL under T+2" if k >= 2 else "ILLEGAL under T+2 (cannot sell)"
        print(f"  hold {k:>2}d  GROSS {gm['cagr']:+7.2%}/yr (excess {gm['cagr'] - bm['cagr']:+7.2%}) "
              f"| NET {nm['cagr']:+7.2%}/yr  turn/yr {n['turnover_ann']:5.1f}  -- {legal}")


def sec_robust(st: Study, split) -> None:
    start, cut, end = split
    print("\n" + "=" * 100)
    print("SECTION 8 — declared robustness grid (NET, TEST slice). Verdict stays on PRIMARY.")
    print("=" * 100)
    grid = [
        ("cut=tercile", dict(q=3)), ("cut=quintile*", dict(q=5)), ("cut=decile", dict(q=10)),
        ("uni=60", dict(top_n=60)), ("uni=100*", dict(top_n=100)), ("uni=150", dict(top_n=150)),
    ]
    per_factor = {"MOM": [("lb=6-1", dict(mom_lb=126)), ("lb=12-1*", dict(mom_lb=252)),
                          ("lb=12-0", dict(mom_skip=0))],
                  "REV": [("win=5*", dict(rev_win=5)), ("win=10", dict(rev_win=10)),
                          ("win=21", dict(rev_win=21))],
                  "LOWVOL": [("win=63", dict(vol_win=63)), ("win=126*", dict(vol_win=126)),
                             ("win=252", dict(vol_win=252))]}
    for name in ("MOM", "REV", "LOWVOL"):
        print(f"\n--- {name} ---   (TEST {cut.date()}..{end.date()}, net excess vs matched EW-UNIV)")
        for label, kw in grid + per_factor[name]:
            uni, longs, _ = factor_legs(st, name, **kw)
            if not longs:
                print(f"  {label:<14} (no data)")
                continue
            pr = st.run(longs, FR_NET)
            br = st.run(vf.ew_universe_targets(uni), FR_NET)
            pm = metrics(_slice(pr["equity"], cut, end))
            bm = metrics(_slice(br["equity"], cut, end))
            print(f"  {label:<14} CAGR {pm['cagr']:+7.2%}  bench {bm['cagr']:+7.2%}  "
                  f"EXCESS {pm['cagr'] - bm['cagr']:+7.2%}/yr  dSharpe {pm['sharpe'] - bm['sharpe']:+5.2f}")
    print("\n--- cost sensitivity (primary spec, TEST excess vs EW-UNIV) ---")
    for cb, cs in ((0.0010, 0.0020), (0.0015, 0.0025), (0.0020, 0.0030)):
        line = []
        for name in ("MOM", "REV", "LOWVOL"):
            uni, longs, _ = factor_legs(st, name)
            fr = Frictions(lag=1, min_hold=2, limits=True, cost_buy=cb, cost_sell=cs)
            pm = metrics(_slice(st.run(longs, fr)["equity"], cut, end))
            bm = metrics(_slice(st.run(vf.ew_universe_targets(uni), fr)["equity"], cut, end))
            line.append(f"{name} {pm['cagr'] - bm['cagr']:+6.2%}")
        star = " *" if (cb, cs) == (0.0015, 0.0025) else ""
        print(f"  cost {cb:.2%}/{cs:.2%}: " + "   ".join(line) + star)


def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    st = Study(scratch)
    split = sec_diag(st)
    if section in ("all", "ladder"):
        sec_ladder(st, split)
    if section in ("all", "primary", "decay", "robust"):
        res = sec_primary(st, split)
        sec_years(st, res, split)
        sec_verdict(res, split)
        sec_ls(st, res, split)
    if section in ("all", "decay"):
        sec_decay(st, split)
    if section in ("all", "robust"):
        sec_robust(st, split)


if __name__ == "__main__":
    main()
