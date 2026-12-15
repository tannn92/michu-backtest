"""QA BLIND REPRO of hl-xsmom (monitor M7) — G4 independent implementation.

Written from research/hl-xsmom-2026-08/PREREG.txt ALONE (+ alpha_lib canonical
semantics, ARCHITECTURE.md §D, fetch_panel.py panel format, hlbot/data/funding.py).
The campaign's own harness.py / results.csv / FINDINGS.md were NOT read before this
file was written and run (Phase A blind rule, G4).

Every literal-reading choice is tagged AMBIG-n and listed in VERDICT.md.

Run: PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_harness.py
"""
from __future__ import annotations

import json
import os
from glob import glob

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
HL_KLINES = os.path.join(REPO, "research/hl-native-panel-2026-08/scratch/hl_klines_1d")
BN_KLINES = os.path.join(REPO, "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d")
FUNDING_ROOT = os.path.join(REPO, "data_store")
CACHE = os.path.join(HERE, "cache")

COST = 6.5e-4                      # PREREG: cost 6.5bps/side
TOP_N = 30                         # PREREG: PIT top-30 theo ADV30
MIN_HIST = 60                      # PREREG: min 60d lich su
ADV_WIN = 30

# PREREG: Split 2023-05..2024-12 / 2025-01..het (theo coverage funding).
P1 = ("2023-05-01", "2024-12-31")
P2 = ("2025-01-01", "2099-01-01")
FULL = ("2023-05-01", "2099-01-01")   # AMBIG-3: "full" = funding-covered sample


# ------------------------------------------------------------------ panel
def load_hl_panel() -> tuple[pd.DataFrame, pd.DataFrame]:
    """HL-native panel. Rows: [ts,o,h,l,c,v,qv] (fetch_panel.py); qv = v*c proxy.

    AMBIG-1: alpha_lib.load_panel keeps only days with vol>0 AND trades>0 and
    requires >=60 rows. The HL json has no `trades` column (n>0 already filtered
    at fetch time per fetch_panel docstring), so we apply v>0 and >=60 rows.
    """
    closes, qvols = {}, {}
    for path in sorted(glob(os.path.join(HL_KLINES, "*.json"))):
        coin = os.path.basename(path)[:-5]
        try:
            rows = json.load(open(path))
        except Exception:
            continue
        if not rows or len(rows) < MIN_HIST:
            continue
        a = np.array(rows, dtype=float)
        m = a[:, 5] > 0
        if m.sum() < MIN_HIST:
            continue
        idx = pd.to_datetime(a[m, 0], unit="ms")
        closes[coin] = pd.Series(a[m, 4], index=idx)
        qvols[coin] = pd.Series(a[m, 6], index=idx)
    close = pd.DataFrame(closes).sort_index().asfreq("D")
    qvol = pd.DataFrame(qvols).sort_index().asfreq("D")
    return close, qvol


def load_funding_daily(coins: list[str], index: pd.DatetimeIndex) -> pd.DataFrame:
    """Daily funding accrual per coin = SUM of the funding samples stamped in that
    UTC day (hlbot/data/funding.py: `rate` is the per-interval rate; HL was
    8-hourly in 2023-05..06 -> 3 samples/day, hourly after -> 24 samples/day, so
    the daily accrual is the SUM, not the mean).  AMBIG-2.

    Missing coin / missing day -> 0.0 (SeriesFundingProvider degrades to
    no-funding rather than fabricating one).  AMBIG-7.
    """
    os.makedirs(CACHE, exist_ok=True)
    cpath = os.path.join(CACHE, "funding_daily.csv")
    if os.path.exists(cpath):
        f = pd.read_csv(cpath, index_col=0, parse_dates=True)
    else:
        from hlbot.data.funding import FundingStore
        st = FundingStore(FUNDING_ROOT, "hyperliquid")
        cols = {}
        for c in coins:
            d = st.read(c)
            if d.empty:
                continue
            ts = pd.to_datetime(d["ts"], unit="ms").dt.floor("D")
            cols[c] = d.groupby(ts)["rate"].sum()
        f = pd.DataFrame(cols).sort_index()
        f.to_csv(cpath)
    return f.reindex(index=index).reindex(columns=coins).fillna(0.0)


# ------------------------------------------------------------------ universe
class Base:
    def __init__(self, ret, member, close, funding):
        self.ret, self.member, self.close, self.funding = ret, member, close, funding


def build_base(close, qvol, funding, top_n=TOP_N, min_age=None,
               drop_syms: set[str] | None = None) -> Base:
    """PIT top-N by ADV30 (shift-1 strict) + >=60d return history (alpha_lib canon).

    min_age: PREREG (e) 'loai coin tuoi <120d' -> keep only coins whose age
    (cumulative observed candles) is >= min_age.  NOTE the direction: DROP the
    YOUNG, keep the old.  AMBIG-6.
    """
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(ADV_WIN, min_periods=ADV_WIN).mean().shift(1)
    hist_ok = ret.notna().rolling(MIN_HIST).sum() >= MIN_HIST
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    member = (rank <= top_n) & ret.notna()
    if min_age is not None:
        age = close.notna().cumsum()
        member &= age >= min_age
    if drop_syms:
        for s in drop_syms:
            if s in member.columns:
                member[s] = False
    return Base(ret, member, close, funding)


# ------------------------------------------------------------------ book
def book_returns(alpha: pd.DataFrame, base: Base, hold: int = 1, cost: float = COST,
                 extra_delay: int = 0, with_funding: bool = True):
    """Tercile L/S EW, leg +-0.5 (gross 1.0), shift-1 earn, cost bps/side on
    sum|dw|, PLUS daily funding accrual on the held position.

    Funding sign: a LONG pays when the funding rate is positive ->
    funding_pnl_t = -(pos_t * f_t).sum().  Position pos_t (formed at the close of
    t-1) is held through day t and earns ret_t, so it accrues day-t funding.
    AMBIG-4 (same-day alignment of funding with the earned return).
    """
    a = alpha.where(base.member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1 + extra_delay).fillna(0.0)
    gross = (pos * base.ret).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    fund = pd.Series(0.0, index=gross.index)
    if with_funding:
        f = base.funding.reindex_like(pos).fillna(0.0)
        fund = -(pos * f).sum(axis=1)
    net = gross - turnover * cost + fund
    return dict(net=net, gross=gross, fee=turnover * cost, fund=fund, turn=turnover)


def stats(pnl: pd.Series, lo: str, hi: str) -> dict:
    p = pnl.loc[lo:hi].dropna()
    if len(p) < 50 or p.std() == 0:
        return dict(sharpe=np.nan, ann=np.nan, dd=np.nan, n=len(p))
    eq = (1 + p).cumprod()
    return dict(sharpe=float(p.mean() / p.std() * np.sqrt(365)),
                ann=float(eq.iloc[-1] ** (365 / len(p)) - 1),
                dd=float((eq / eq.cummax() - 1).min()), n=len(p))


def sh(pnl, lo, hi):
    return stats(pnl, lo, hi)["sharpe"]


def crash_strip(pnl: pd.Series, lo: str, hi: str, k: int = 20) -> float:
    """PREREG/G2(e): drop the top-20 pnl days, recompute Sharpe."""
    p = pnl.loc[lo:hi].dropna()
    if len(p) <= k:
        return np.nan
    drop = p.nlargest(k).index
    q = p.drop(drop)
    return float(q.mean() / q.std() * np.sqrt(365))


# ------------------------------------------------------------------ looks
LOOKS = [("L1", "mom7", 7, 1), ("L2", "mom14", 14, 5),
         ("L3", "mom30", 30, 5), ("L4", "mom7", 7, 5)]


def main() -> None:
    close, qvol = load_hl_panel()
    coins = list(close.columns)
    funding = load_funding_daily(coins, close.index)
    base = build_base(close, qvol, funding, TOP_N)

    print(f"panel: {close.shape[1]} coins, {close.shape[0]} days "
          f"{close.index[0].date()}..{close.index[-1].date()}")
    print(f"members/day (funding era): {base.member.loc[FULL[0]:].sum(axis=1).mean():.1f}")
    print(f"funding matrix: {funding.shape}, nonzero cols {int((funding != 0).any().sum())}")

    rows, pnls = [], {}
    for lid, name, n, hold in LOOKS:
        mom = close.pct_change(n, fill_method=None)
        for direction, sign in (("+", 1), ("-", -1)):
            b = book_returns(mom * sign, base, hold=hold)
            key = f"{lid}_{name}_h{hold}{direction}"
            pnls[key] = b
            g = book_returns(mom * sign, base, hold=hold, with_funding=False)
            rows.append(dict(
                look=lid, alpha=name, direction=direction, hold=hold,
                p1_sharpe=round(sh(b["net"], *P1), 3),
                p2_sharpe=round(sh(b["net"], *P2), 3),
                full_sharpe=round(sh(b["net"], *FULL), 3),
                full_ann=round(stats(b["net"], *FULL)["ann"], 4),
                full_dd=round(stats(b["net"], *FULL)["dd"], 4),
                p2_ann=round(stats(b["net"], *P2)["ann"], 4),
                turn_yr=round(b["turn"].loc[FULL[0]:].mean() * 365, 1),
                gross_sharpe_nofund=round(sh(g["net"], *FULL), 3),
                fund_ann_full=round(b["fund"].loc[FULL[0]:].mean() * 365, 4),
                fee_ann_full=round(-b["fee"].loc[FULL[0]:].mean() * 365, 4),
            ))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(HERE, "qa_results.csv"), index=False)
    print("\n=== LOOKS (net, funding-aware) ===")
    print(res.to_string(index=False))

    # ---- best look by FULL sample (PREREG: robustness runs on the declared
    # direction of the best look theo full-sample)
    best = res.loc[res["full_sharpe"].idxmax()]
    lid, name, direction, hold = best["look"], best["alpha"], best["direction"], int(best["hold"])
    n = {"mom7": 7, "mom14": 14, "mom30": 30}[name]
    sign = 1 if direction == "+" else -1
    key = f"{lid}_{name}_h{hold}{direction}"
    print(f"\nBEST (full): {key}  full={best['full_sharpe']} p1={best['p1_sharpe']} "
          f"p2={best['p2_sharpe']}")

    mom = close.pct_change(n, fill_method=None)
    bb = pnls[key]
    rob = []

    def add(label, pnl, note=""):
        rob.append(dict(condition=label,
                        p1=round(sh(pnl, *P1), 3), p2=round(sh(pnl, *P2), 3),
                        full=round(sh(pnl, *FULL), 3),
                        full_ann=round(stats(pnl, *FULL)["ann"], 4), note=note))

    add("BASE top30", bb["net"])
    # (b) crash-strip
    rob.append(dict(condition="(b) crash-strip top20 days", p1=np.nan,
                    p2=round(crash_strip(bb["net"], *P2), 3),
                    full=round(crash_strip(bb["net"], *FULL), 3),
                    full_ann=np.nan, note="drop 20 largest pnl days"))
    # (c) cost x1.5 / delay +1d
    add("(c) cost x1.5", book_returns(mom * sign, base, hold=hold, cost=COST * 1.5)["net"])
    add("(c) delay +1d", book_returns(mom * sign, base, hold=hold, extra_delay=1)["net"])
    add("(c) cost x1.5 + delay +1d",
        book_returns(mom * sign, base, hold=hold, cost=COST * 1.5, extra_delay=1)["net"])
    # (d) universe top-20 / top-50
    for tn in (20, 50):
        b20 = build_base(close, qvol, funding, tn)
        add(f"(d) universe top-{tn}", book_returns(mom * sign, b20, hold=hold)["net"])
    # (e) drop coins < 120d old
    b120 = build_base(close, qvol, funding, TOP_N, min_age=120)
    add("(e) drop age<120d", book_returns(mom * sign, b120, hold=hold)["net"])
    # (e') drop HL-only coins
    bn = {os.path.basename(p)[:-5] for p in glob(os.path.join(BN_KLINES, "*.json"))}

    def on_binance(c: str) -> bool:
        cands = [c + "USDT"]
        if c.startswith("k"):
            cands += ["1000" + c[1:] + "USDT", "1000000" + c[1:] + "USDT"]
        return any(x in bn for x in cands)

    hl_only = {c for c in coins if not on_binance(c)}
    bno = build_base(close, qvol, funding, TOP_N, drop_syms=hl_only)
    add("(e') drop HL-only coins", book_returns(mom * sign, bno, hold=hold)["net"],
        note=f"{len(hl_only)} HL-only dropped")
    # no-funding sensitivity
    add("sens: funding OFF", book_returns(mom * sign, base, hold=hold, with_funding=False)["net"])
    # start-date sensitivity (panel start instead of funding start)
    p = bb["net"]
    rob.append(dict(condition="sens: full from panel start 2023-02", p1=np.nan, p2=np.nan,
                    full=round(sh(p, "2023-02-01", "2099-01-01"), 3), full_ann=np.nan,
                    note="AMBIG-3 alternative"))

    rdf = pd.DataFrame(rob)
    rdf.to_csv(os.path.join(HERE, "qa_robustness.csv"), index=False)
    print("\n=== ROBUSTNESS (best look) ===")
    print(rdf.to_string(index=False))

    # funding decomposition of the best look
    print("\n=== BOOK DECOMPOSITION (best look, annualized, full) ===")
    for k in ("gross", "fee", "fund", "net"):
        s = bb[k].loc[FULL[0]:]
        s = -s if k == "fee" else s
        print(f"  {k:6s} mean*365 = {s.mean() * 365:+.4f}   "
              f"sharpe = {sh(s if k != 'fee' else bb['net'], *FULL):.3f}" if k == "net"
              else f"  {k:6s} mean*365 = {s.mean() * 365:+.4f}")
    print(f"  funding share of net = "
          f"{bb['fund'].loc[FULL[0]:].mean() / bb['net'].loc[FULL[0]:].mean():.2%}")

    # verdict rule check
    print("\n=== PREREG VERDICT RULE (best look) ===")
    a = (sh(bb["net"], *P2) >= 1.0) and (sh(bb["net"], *FULL) >= 0)
    b = crash_strip(bb["net"], *FULL) > 0
    c_full = min(sh(book_returns(mom * sign, base, hold=hold, cost=COST * 1.5)["net"], *FULL),
                 sh(book_returns(mom * sign, base, hold=hold, extra_delay=1)["net"], *FULL))
    c_p2 = min(sh(book_returns(mom * sign, base, hold=hold, cost=COST * 1.5)["net"], *P2),
               sh(book_returns(mom * sign, base, hold=hold, extra_delay=1)["net"], *P2))
    b20 = build_base(close, qvol, funding, 20)
    b50 = build_base(close, qvol, funding, 50)
    s20 = sh(book_returns(mom * sign, b20, hold=hold)["net"], *FULL)
    s50 = sh(book_returns(mom * sign, b50, hold=hold)["net"], *FULL)
    d = np.sign(s20) == np.sign(s50)
    e = sh(book_returns(mom * sign, b120, hold=hold)["net"], *FULL)
    print(f"  (a) p2>=1.0 & full>=0 : {a}  (p2={sh(bb['net'], *P2):.3f}, "
          f"full={sh(bb['net'], *FULL):.3f})")
    print(f"  (b) crash-strip>0     : {b}  (full={crash_strip(bb['net'], *FULL):.3f}, "
          f"p2={crash_strip(bb['net'], *P2):.3f})")
    print(f"  (c) cost/delay>0.5    : full min={c_full:.3f}  p2 min={c_p2:.3f}")
    print(f"  (d) same sign 20/50   : {d}  (top20={s20:.3f}, top50={s50:.3f})")
    print(f"  (e) drop<120d full    : {e:.3f}  (base full={sh(bb['net'], *FULL):.3f})")

    # DSR reference (n_trials as declared in PREREG)
    try:
        from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
        daily = list(bb["net"].loc[FULL[0]:].dropna())
        trials = [s / np.sqrt(365) for s in res["full_sharpe"].dropna()]
        for nt in (14 + 1, 14 + 1 + 268):
            print(f"  DSR n_trials={nt}: {deflated_sharpe_ratio(daily, trials, n_trials=nt)}")
    except Exception as exc:  # noqa: BLE001
        print(f"  DSR unavailable: {type(exc).__name__} {exc}")


if __name__ == "__main__":
    main()
