"""vn-etf-flow-2026-09 — data + simulation layer. Implements PREREG.md §4-§7.

PREREG sha256 09f9f739c623ec2dc44e1e10f290b8be5cece8b7f9add864194c5b0f0dfe308d

Frozen conventions (PREREG §5):
  BASE lag=2  decide at close t -> fill at close t+1 -> earn r(t+2)
  T+2         a sell fill is postponed until >= buy_fill_day + 2 sessions
  cost        ETF tier A MEDIAN: buy 0.20% / sell 0.30% (RT 0.50%, incl. 0.10% sell tax)
  Sharpe      per-trading-day net series (flat days = 0.0) x sqrt(252), rf = 0
  money       100 trieu VND -> X trieu
Nothing here is written outside the campaign directory.
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from hlbot.data.vn_etf_flow import usable_from                                   # noqa: E402

STORE = os.path.join(ROOT, "data_store", "stock_vn")
VSDC = os.path.join(ROOT, "data_store", "stock_vn_alt", "etf_flow", "vsdc")
FOREIGN = os.path.join(ROOT, "data_store", "stock_vn_alt", "foreign")
VANECK = os.path.join(ROOT, "data_store", "stock_vn_alt", "etf_flow", "vaneck", "VNM.parquet")
MEMB = os.path.join(STORE, "_meta", "index_membership_snapshots.csv")

ANN = 252.0
SELL_TAX = 0.0010
COST = {"MEDIAN": (0.0015 + 0.0005, 0.0015 + 0.0005 + SELL_TAX),      # buy 0.20 / sell 0.30
        "BPS70":  (0.0030, 0.0040)}                                   # RT 0.70%
VN30_TRACKERS = ["E1VFVN30", "FUEMAV30", "FUEKIV30", "FUESSV30"]
PRIMARY_ETF = "E1VFVN30"
WIN_START = pd.Timestamp("2015-01-05")
WIN_END = pd.Timestamp("2026-08-28")
SPLIT = pd.Timestamp("2019-10-17")           # TRAIN <= SPLIT < TEST
MONEY0 = 100.0                               # trieu VND


# ------------------------------------------------------------------ data layer
def load_px(sym: str, root: str = STORE) -> pd.DataFrame | None:
    fs = sorted(glob.glob(os.path.join(root, sym, "1d", "*.parquet")))
    if not fs:
        return None
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates("ts")
    d["dt"] = pd.to_datetime(d["ts"], unit="ms")
    d = d.sort_values("dt").set_index("dt")
    if "volume" in d:
        d = d[d["volume"] > 0]
    return d


def load_foreign(sym: str) -> pd.Series | None:
    p = os.path.join(FOREIGN, f"{sym}.parquet")
    if not os.path.exists(p):
        return None
    d = pd.read_parquet(p)
    d["dt"] = pd.to_datetime(d["ts"], unit="ms")
    return d.drop_duplicates("dt").set_index("dt")["net_val"].astype(float).sort_index()


def vsdc_events(sessions: list, calendar: pd.DatetimeIndex, px_cache: dict) -> pd.DataFrame:
    """All parse_ok swap notices of all 12 ETFs -> one frame with usable_from + VND flow."""
    rows = []
    for p in sorted(glob.glob(os.path.join(VSDC, "*.parquet"))):
        s = os.path.basename(p)[:-8]
        d = pd.read_parquet(p)
        d = d[d["parse_ok"] & (d["kind"] == "swap")].copy()
        d["sym"] = s
        rows.append(d)
    ev = pd.concat(rows, ignore_index=True)
    ev["uf"] = pd.to_datetime([usable_from(t, sessions) for t in ev["published_ts"]])
    ev["net_units"] = (ev["units_created"].fillna(0).astype("int64")
                       - ev["units_redeemed"].fillna(0).astype("int64"))

    def close_on(sym, day):
        d = px_cache.get(sym)
        if d is None or pd.isna(day):
            return np.nan
        sub = d.loc[:day, "close"]
        if len(sub) == 0 or (day - sub.index[-1]).days > 10:
            return np.nan
        return float(sub.iloc[-1]) * 1000.0
    ev["close_vnd"] = [close_on(s, d) for s, d in zip(ev["sym"], ev["uf"])]
    ev["flow_vnd"] = ev["net_units"] * ev["close_vnd"]
    return ev


def daily_flow(ev: pd.DataFrame, calendar: pd.DatetimeIndex, syms=None) -> pd.Series:
    sub = ev if syms is None else ev[ev["sym"].isin(syms)]
    sub = sub[sub["flow_vnd"].notna()]
    return sub.groupby("uf")["flow_vnd"].sum().reindex(calendar).fillna(0.0)


def vn30_members(calendar: pd.DatetimeIndex) -> tuple[list, dict]:
    snap = pd.read_csv(MEMB)
    snap = snap[snap["index"] == "VN30"].copy()
    snap["effective_date"] = pd.to_datetime(snap["effective_date"])
    eff = sorted(snap["effective_date"].unique())
    return eff, {d: sorted(snap.loc[snap["effective_date"] == d, "symbol"]) for d in eff}


def member_frames(calendar: pd.DatetimeIndex) -> dict:
    """Turnover (VND) and foreign net_val (VND) for every symbol that was ever in VN30."""
    eff, members = vn30_members(calendar)
    syms = sorted({s for m in members.values() for s in m})
    turn, fore, close = {}, {}, {}
    for s in syms:
        d = load_px(s)
        if d is None or len(d) < 60:
            continue
        c = d["close"].astype(float) * 1000.0
        close[s] = c.reindex(calendar)
        turn[s] = (c * d["volume"].astype(float)).reindex(calendar)
        f = load_foreign(s)
        if f is not None:
            fore[s] = f.reindex(calendar)
    return dict(eff=eff, members=members, turnover=pd.DataFrame(turn),
                foreign=pd.DataFrame(fore), close=pd.DataFrame(close), syms=syms)


def basket_series(mf: dict, calendar: pd.DatetimeIndex) -> tuple[pd.Series, pd.Series, pd.DataFrame]:
    """PIT VN30 basket: ADV60 (shift-1), foreign net_val sum, and the per-member weight."""
    eff, members = mf["eff"], mf["members"]
    T, F = mf["turnover"], mf["foreign"]
    adv = pd.Series(np.nan, index=calendar)
    fnet = pd.Series(np.nan, index=calendar)
    W = pd.DataFrame(np.nan, index=calendar, columns=T.columns)
    for i, d0 in enumerate(eff):
        d1 = eff[i + 1] if i + 1 < len(eff) else calendar[-1] + pd.Timedelta(days=1)
        m = [s for s in members[d0] if s in T.columns]
        seg = (calendar >= d0) & (calendar < d1)
        if not seg.any() or not m:
            continue
        basket = T[m].sum(axis=1, min_count=1)
        adv[seg] = basket.rolling(60, min_periods=40).mean().shift(1)[seg]
        mf_ = [s for s in m if s in F.columns]
        if mf_:
            fnet[seg] = F[mf_].sum(axis=1, min_count=1).shift(1)[seg]
        # weight proxy = share of trailing-60 turnover inside the basket, capped 10%
        t60 = T[m].rolling(60, min_periods=40).mean().shift(1)
        w = t60.div(t60.sum(axis=1), axis=0).clip(upper=0.10)
        w = w.div(w.sum(axis=1), axis=0)
        W.loc[seg, m] = w[seg].values
    return adv, fnet, W


def dose(F: pd.Series, adv: pd.Series, k: int) -> pd.Series:
    return F.rolling(k, min_periods=k).sum() / adv


# ------------------------------------------------------------------ book layer
def run_book(px: pd.DataFrame, state: pd.Series, lag: int = 2, level: str = "MEDIAN",
             t2: bool = True, fill: str = "CLOSE", zero_cost: bool = False) -> dict:
    """Stateful long/flat sim. `state` = desired position decided at the close of t.

    desired[f] = state[f-(lag-1)] is the position wanted at the FILL on day f; the position
    held during r[j] is the one after the fill on day j-1. Cost is charged on the fill day.
    `fill` in {CLOSE, OPEN, ADVERSE, FAVOURABLE} = rule-7i bracket (price slippage vs close).
    """
    c_buy, c_sell = (0.0, 0.0) if zero_cost else COST[level]
    idx = px.index
    n = len(idx)
    desired = state.reindex(idx).shift(lag - 1).values if lag > 1 else state.reindex(idx).values
    r = px["r"].values
    cl = px["close"].values
    hi = px["high"].values if "high" in px else cl
    lo = px["low"].values if "low" in px else cl
    op = px["open"].values if "open" in px else cl

    def slip(f, side):
        if fill == "CLOSE":
            return 0.0
        if fill == "OPEN":
            p = op[f]
        elif fill == "ADVERSE":
            p = hi[f] if side == "buy" else lo[f]
        elif fill == "FAVOURABLE":
            p = lo[f] if side == "buy" else hi[f]
        else:
            raise ValueError(fill)
        if not np.isfinite(p) or not np.isfinite(cl[f]) or cl[f] <= 0:
            return 0.0
        return (p / cl[f] - 1.0) if side == "buy" else (1.0 - p / cl[f])

    pos_after = np.zeros(n)
    cost = np.zeros(n)
    cur, last_buy, n_buy, n_sell, n_blocked = 0.0, -10 ** 9, 0, 0, 0
    for f in range(n):
        d = desired[f]
        if np.isfinite(d):
            if d >= 0.5 and cur == 0.0:
                cur, last_buy = 1.0, f
                cost[f] += c_buy + slip(f, "buy")
                n_buy += 1
            elif d < 0.5 and cur == 1.0:
                if (not t2) or f >= last_buy + 2:
                    cur = 0.0
                    cost[f] += c_sell + slip(f, "sell")
                    n_sell += 1
                else:
                    n_blocked += 1
        pos_after[f] = cur
    held = np.concatenate([[0.0], pos_after[:-1]])
    net = pd.Series(held * np.nan_to_num(r) - cost, index=idx)
    return dict(net=net, gross=pd.Series(held * np.nan_to_num(r), index=idx),
                pos=pd.Series(held, index=idx), n_buy=n_buy, n_sell=n_sell,
                n_blocked=n_blocked, switches=n_buy + n_sell,
                cost_total=float(cost.sum()))


def hold_book(px: pd.DataFrame, level: str = "MEDIAN") -> pd.Series:
    c_buy, _ = COST[level]
    s = px["r"].fillna(0.0).copy()
    s.iloc[0] = -c_buy                      # flat during r[0]; buys at its close
    return s


def spell_null(state: pd.Series, seed: int) -> pd.Series:
    """Rule 7k: re-order the book's OWN spells -> identical exposure days AND switch count."""
    v = state.values.astype(float)
    ok = np.isfinite(v)
    idx = state.index
    out = np.full(len(v), np.nan)
    vv = v[ok]
    spells, cur, ln = [], vv[0], 0
    for x in vv:
        if x == cur:
            ln += 1
        else:
            spells.append((cur, ln))
            cur, ln = x, 1
    spells.append((cur, ln))
    rng = np.random.default_rng(seed)
    long_ln = [l for s, l in spells if s >= 0.5]
    flat_ln = [l for s, l in spells if s < 0.5]
    rng.shuffle(long_ln)
    rng.shuffle(flat_ln)
    seq, li, fi = [], 0, 0
    for s, _ in spells:
        if s >= 0.5:
            seq.append((1.0, long_ln[li])); li += 1
        else:
            seq.append((0.0, flat_ln[fi])); fi += 1
    new = np.concatenate([np.full(l, s) for s, l in seq])
    out[ok] = new
    return pd.Series(out, index=idx)


# ------------------------------------------------------------------ stats layer
def metrics(net: pd.Series, lo=None, hi=None) -> dict:
    p = net.dropna()
    if lo is not None:
        p = p[p.index >= lo]
    if hi is not None:
        p = p[p.index <= hi]
    if len(p) < 30:
        return dict(n=len(p), sharpe=np.nan, cagr=np.nan, maxdd=np.nan, vol=np.nan,
                    money=np.nan, total=np.nan)
    eq = (1.0 + p).cumprod()
    return dict(n=int(len(p)),
                sharpe=float(p.mean() / p.std() * np.sqrt(ANN)) if p.std() > 0 else np.nan,
                cagr=float(eq.iloc[-1] ** (ANN / len(p)) - 1.0),
                maxdd=float((eq / eq.cummax() - 1.0).min()),
                vol=float(p.std() * np.sqrt(ANN)),
                money=float(MONEY0 * eq.iloc[-1]),
                total=float(eq.iloc[-1] - 1.0))


def per_year(net: pd.Series) -> pd.DataFrame:
    p = net.dropna()
    g = p.groupby(p.index.year)
    return pd.DataFrame({"n": g.size(),
                         "ret_pct": g.apply(lambda s: ((1 + s).prod() - 1) * 100).round(2),
                         "maxdd_pct": g.apply(lambda s: ((1 + s).cumprod() /
                                                         (1 + s).cumprod().cummax() - 1).min() * 100).round(2)})


def strip_years(net: pd.Series, years=(2020, 2021)) -> pd.Series:
    p = net.dropna()
    return p[~p.index.year.isin(years)]


def crash_strip(net: pd.Series, k: int = 20) -> float:
    """CAGR after removing the k best days (rule 7g: compare to a STRIPPED null, never 0)."""
    p = net.dropna()
    if len(p) <= k:
        return np.nan
    drop = p.nlargest(k).index
    q = p.drop(drop)
    return float((1 + q).prod() ** (ANN / len(q)) - 1.0)


def quintile_spread(sig: pd.Series, fwd: pd.Series, nq: int = 5) -> dict:
    """Mean forward return of the top minus the bottom quintile of `sig` (within the window)."""
    d = pd.DataFrame({"s": sig, "f": fwd}).dropna()
    if len(d) < 100:
        return dict(spread=np.nan, top=np.nan, bot=np.nan, n=len(d))
    try:
        q = pd.qcut(d["s"].rank(method="first"), nq, labels=False)
    except ValueError:
        return dict(spread=np.nan, top=np.nan, bot=np.nan, n=len(d))
    top = float(d.loc[q == nq - 1, "f"].mean())
    bot = float(d.loc[q == 0, "f"].mean())
    return dict(spread=top - bot, top=top, bot=bot, n=len(d))


def block_bootstrap(sig: pd.Series, block: int, seed: int) -> pd.Series:
    """Circular block bootstrap of the SIGNAL (PREREG §7-A1): keeps its autocorrelation,
    destroys the alignment with returns."""
    v = sig.values
    n = len(v)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / block))
    starts = rng.integers(0, n, size=nb)
    out = np.concatenate([np.take(v, np.arange(s, s + block) % n) for s in starts])[:n]
    return pd.Series(out, index=sig.index)


def rotation_null(sig: pd.Series, seed: int) -> pd.Series:
    rng = np.random.default_rng(seed)
    k = int(rng.integers(1, len(sig)))
    return pd.Series(np.roll(sig.values, k), index=sig.index)


def dsr(pnl: list, trial_sharpes: list, n_trials: int) -> float:
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    if len(pnl) < 30 or not trial_sharpes:
        return float("nan")
    return float(deflated_sharpe_ratio(pnl, trial_sharpes, n_trials=n_trials).dsr)
