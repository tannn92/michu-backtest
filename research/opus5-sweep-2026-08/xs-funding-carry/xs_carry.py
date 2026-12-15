"""Cross-sectional funding-carry factor backtest (delta-neutral) — michu research.

Implements exactly the pre-registration in PREREG.md (same dir).

  LONG  the K lowest trailing-funding coins
  SHORT the K highest trailing-funding coins
  equal notional per leg, dollar-neutral, gross = 1.0x capital.

Point-in-time: signal at day d uses funding through day d inclusive; the position is
established at the CLOSE of day d and first earns P&L on day d+1.

Costs: 6.5 bps (4.5 taker + 2.0 slippage) on every traded notional at each rebalance.

Usage:
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/xs-funding-carry/xs_carry.py train
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/xs-funding-carry/xs_carry.py test
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "_fundcache")
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)

from hlbot.data.store import ParquetStore  # noqa: E402

COST_RATE = 6.5e-4  # per side, per traded notional
ANN = 365.0

TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")


# --------------------------------------------------------------------------- panel
def build_panel() -> dict[str, pd.DataFrame]:
    store = ParquetStore(os.path.join(ROOT, "data_store"))
    coins = sorted(c for c in os.listdir(os.path.join(ROOT, "data_store", "binance")) if not c.startswith("."))
    close, dvol, fund = {}, {}, {}
    for c in coins:
        px = store.read("binance", c, "1d")
        px = px.copy()
        px["d"] = pd.to_datetime(px["ts"], unit="ms").dt.floor("D")
        px = px.drop_duplicates("d").set_index("d").sort_index()
        close[c] = px["close"]
        dvol[c] = px["close"] * px["volume"]

        fp = os.path.join(CACHE, f"{c}.parquet")
        fr = pd.read_parquet(fp)
        fr["d"] = pd.to_datetime(fr["ts"], unit="ms").dt.floor("D")
        # sum ALL funding events inside the calendar day -> cost of holding that day.
        fund[c] = fr.groupby("d")["rate"].sum()

    C = pd.DataFrame(close).sort_index()
    V = pd.DataFrame(dvol).reindex(C.index)
    F = pd.DataFrame(fund).reindex(C.index)
    # a coin is "live" only where it has BOTH a price and funding that day
    F = F.where(C.notna())
    return {"close": C, "dvol": V, "fund": F}


# --------------------------------------------------------------------------- config
@dataclass
class Cfg:
    L: int = 7                 # trailing funding window (days)
    rebal: int = 7             # rebalance every N calendar days
    frac: int = 5              # 5 = quintile, 3 = tercile
    liq_screen: bool = False   # drop bottom-third by trailing-30d USD volume
    gross: float = 1.0
    cost_rate: float = COST_RATE
    label: str = ""
    # DIAGNOSTIC control signals (not part of the pre-registered strategy):
    #   'fund'       - trailing mean funding rate                         (the hypothesis)
    #   'ret'        - trailing L-day price return  => pure XS reversal   (control A)
    #   'fund_resid' - funding orthogonalised to trailing return          (control B)
    #   'ret_resid'  - trailing return orthogonalised to funding          (control C)
    sigmode: str = "fund"
    lag: int = 0               # extra days between last signal input and execution (leak control)
    daily_reset: bool = False  # re-set every position back to its target weight EVERY day.
                               # Bounds per-name risk: with constant units a short that rips 14x in a
                               # week compounds its own notional and can bankrupt the book. Costs are
                               # charged on the extra turnover, so this is not a free lunch.
    top_liq: int = 0           # if >0, restrict universe to the N most liquid names (trailing-30d ADV)
                               # POST-HOC axis: added after seeing the broad-universe TEST result, to
                               # separate "universe-selection bias" from "untradeable-name" effects.


@dataclass
class Result:
    daily: pd.DataFrame = field(default_factory=pd.DataFrame)
    turnover: float = 0.0
    n_rebal: int = 0
    avg_n: float = 0.0
    avg_k: float = 0.0
    picks: list = field(default_factory=list)
    spread: float = 0.0        # mean(short-leg funding) - mean(long-leg funding), per day
    rank_ic: float = 0.0       # mean cross-sectional Spearman(funding, trailing return)


def _rankz(x: np.ndarray) -> np.ndarray:
    """Rank-transform to a standardised score (robust to funding's fat tails)."""
    n = len(x)
    order = np.argsort(np.argsort(x, kind="stable"), kind="stable").astype(float)
    z = (order + 0.5) / n
    return (z - z.mean()) / (z.std() + 1e-12)


def _residual(f_sig, r_sig, ok, flip: bool):
    """Cross-sectionally orthogonalise one signal against the other (rank-space OLS)."""
    out = np.full_like(f_sig, np.nan)
    e = np.where(ok)[0]
    if len(e) < 5:
        return out
    tgt, oth = (r_sig[e], f_sig[e]) if flip else (f_sig[e], r_sig[e])
    a, b = _rankz(tgt), _rankz(oth)
    beta = float(np.dot(a, b) / (np.dot(b, b) + 1e-12))
    out[e] = a - beta * b
    return out


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) < 5:
        return np.nan
    ra = np.argsort(np.argsort(a, kind="stable"), kind="stable").astype(float)
    rb = np.argsort(np.argsort(b, kind="stable"), kind="stable").astype(float)
    ra -= ra.mean()
    rb -= rb.mean()
    d = np.sqrt(np.dot(ra, ra) * np.dot(rb, rb))
    return float(np.dot(ra, rb) / d) if d > 0 else np.nan


# --------------------------------------------------------------------------- engine
def run(panel: dict[str, pd.DataFrame], cfg: Cfg, start: str, end: str) -> Result:
    C, F, V = panel["close"], panel["fund"], panel["dvol"]
    idx = C.index
    s_i = int(idx.searchsorted(pd.Timestamp(start)))
    e_i = int(idx.searchsorted(pd.Timestamp(end), side="right")) - 1
    coins = list(C.columns)
    cl = C.to_numpy(float)
    fu = F.to_numpy(float)
    dv = V.to_numpy(float)
    ncol = len(coins)

    nav = 1.0
    units = np.zeros(ncol)          # signed units per coin
    rows = []
    tot_turn = 0.0
    n_rebal = 0
    ns, ks, picks, spreads, ics = [], [], [], [], []
    nav_at_trade = []
    next_rebal = s_i               # first rebalance at the close of the start day
    cur_basket = None              # (long_idx, short_idx, k) currently held

    for i in range(s_i, e_i + 1):
        pnl_px = 0.0
        pnl_fd = 0.0
        if units.any() and i > s_i:
            p0 = cl[i - 1]
            p1 = cl[i]
            f1 = np.nan_to_num(fu[i], nan=0.0)
            held = units != 0
            good = held & np.isfinite(p0) & np.isfinite(p1)
            pnl_px = float(np.sum(units[good] * (p1[good] - p0[good])))
            gf = held & np.isfinite(p0)
            pnl_fd = float(-np.sum(units[gf] * p0[gf] * f1[gf]))
        nav_prev = nav
        nav += pnl_px + pnl_fd

        cost = 0.0
        # ---- daily re-weight back to target (bounds per-name risk); costs charged
        if cfg.daily_reset and cur_basket is not None and i < next_rebal:
            longs_i, shorts_i, k_i = cur_basket
            px_i = cl[i]
            safe = np.where(np.isfinite(px_i) & (px_i > 0), px_i, np.nan)
            tgt = np.zeros(ncol)
            per = nav * cfg.gross / (2.0 * k_i)
            tgt[longs_i] = per
            tgt[shorts_i] = -per
            tgt = np.where(np.isfinite(safe), tgt, 0.0)
            old = np.nan_to_num(units * safe, nan=0.0)
            t = float(np.nansum(np.abs(tgt - old)))
            cost = t * cfg.cost_rate
            tot_turn += t / max(nav, 1e-9)
            nav -= cost
            units = np.nan_to_num(tgt / safe, nan=0.0, posinf=0.0, neginf=0.0)

        if i >= next_rebal:
            # ---- signal: trailing-L mean funding, all L days must be present
            j = i - cfg.lag                       # last day of signal data
            win = fu[j - cfg.L + 1 : j + 1]
            ok = (np.isfinite(win).all(axis=0) & np.isfinite(cl[i]) & np.isfinite(cl[i - 1])
                  & np.isfinite(cl[j]) & np.isfinite(cl[j - cfg.L]) & (cl[j - cfg.L] > 0))
            f_sig = np.where(ok, win.mean(axis=0), np.nan)
            with np.errstate(invalid="ignore", divide="ignore"):
                r_sig = np.where(ok, cl[j] / cl[j - cfg.L] - 1.0, np.nan)

            if cfg.sigmode == "fund":
                sig = f_sig
            elif cfg.sigmode == "ret":
                sig = r_sig
            else:
                sig = _residual(f_sig, r_sig, ok, flip=(cfg.sigmode == "ret_resid"))

            if cfg.liq_screen:
                lv = dv[max(0, i - 29) : i + 1]
                adv = np.nanmean(lv, axis=0)
                elig0 = np.where(ok)[0]
                if len(elig0) >= 3:
                    thr = np.nanpercentile(adv[elig0], 100.0 / 3.0)
                    ok = ok & (adv >= thr)
                    sig = np.where(ok, sig, np.nan)

            if cfg.top_liq > 0:
                lv = dv[max(0, i - 29) : i + 1]
                with np.errstate(invalid="ignore"):
                    adv = np.where(np.isfinite(lv).any(axis=0), np.nanmean(lv, axis=0), np.nan)
                cand = np.where(ok & np.isfinite(adv))[0]
                if len(cand) > cfg.top_liq:
                    keep = cand[np.argsort(-adv[cand], kind="stable")[: cfg.top_liq]]
                    mask = np.zeros(ncol, dtype=bool)
                    mask[keep] = True
                    ok = ok & mask
                    sig = np.where(ok, sig, np.nan)

            elig = np.where(ok)[0]
            new_notional = np.zeros(ncol)
            if len(elig) >= 10:
                k = max(2, int(round(len(elig) / cfg.frac)))
                order = elig[np.argsort(sig[elig], kind="stable")]
                longs, shorts = order[:k], order[-k:]
                per = nav * cfg.gross / (2.0 * k)
                new_notional[longs] = per
                new_notional[shorts] = -per
                cur_basket = (longs, shorts, k)
                ns.append(len(elig))
                ks.append(k)
                spreads.append(float(np.mean(f_sig[shorts]) - np.mean(f_sig[longs])))
                ics.append(_spearman(f_sig[elig], r_sig[elig]))
                picks.append(
                    (idx[i], [coins[j] for j in longs], [coins[j] for j in shorts],
                     float(np.mean(f_sig[longs])), float(np.mean(f_sig[shorts])))
                )

            else:
                cur_basket = None
            px_i = cl[i]
            safe_px = np.where(np.isfinite(px_i) & (px_i > 0), px_i, np.nan)
            new_notional = np.where(np.isfinite(safe_px), new_notional, 0.0)
            old_notional = np.nan_to_num(units * safe_px, nan=0.0)
            turn = float(np.nansum(np.abs(new_notional - old_notional)))
            cost += turn * cfg.cost_rate
            tot_turn += turn / max(nav, 1e-9)   # in units of CURRENT capital
            nav -= turn * cfg.cost_rate
            n_rebal += 1
            units = np.nan_to_num(new_notional / safe_px, nan=0.0, posinf=0.0, neginf=0.0)
            next_rebal = i + cfg.rebal

        rows.append(
            {
                "date": idx[i],
                "nav": nav,
                "r_px": pnl_px / nav_prev,
                "r_fd": pnl_fd / nav_prev,
                "r_cost": -cost / nav_prev,
                "r_gross": (pnl_px + pnl_fd) / nav_prev,
                "r_net": (pnl_px + pnl_fd - cost) / nav_prev,
            }
        )

    # final liquidation cost
    daily = pd.DataFrame(rows).set_index("date")
    if len(daily) and units.any():
        px_e = cl[e_i]
        liq = float(np.nansum(np.abs(np.nan_to_num(units * px_e, nan=0.0))))
        c = liq * cfg.cost_rate / daily["nav"].iloc[-1]
        daily.iloc[-1, daily.columns.get_loc("r_cost")] -= c
        daily.iloc[-1, daily.columns.get_loc("r_net")] -= c
        tot_turn += liq / daily["nav"].iloc[-1]

    years = max(len(daily) / ANN, 1e-9)
    return Result(
        daily=daily,
        turnover=tot_turn / years,     # annualised turnover, x current capital
        n_rebal=n_rebal,
        avg_n=float(np.mean(ns)) if ns else 0.0,
        avg_k=float(np.mean(ks)) if ks else 0.0,
        picks=picks,
        spread=float(np.mean(spreads)) if spreads else 0.0,
        rank_ic=float(np.nanmean(ics)) if ics else 0.0,
    )


# --------------------------------------------------------------------------- stats
def stats(r: pd.Series) -> dict:
    r = r.dropna()
    if len(r) < 5 or r.std() == 0:
        return {"n": len(r), "ann_ret": 0.0, "vol": 0.0, "sharpe": 0.0, "maxdd": 0.0,
                "worst_d": 0.0, "worst_w": 0.0, "skew": 0.0, "kurt": 0.0, "hit": 0.0}
    eq = (1 + r).cumprod()
    dd = eq / eq.cummax() - 1
    wk = (1 + r).resample("W").prod() - 1
    n_y = len(r) / ANN
    return {
        "n": len(r),
        "ann_ret": float(eq.iloc[-1] ** (1 / n_y) - 1) if eq.iloc[-1] > 0 else -1.0,
        "vol": float(r.std() * np.sqrt(ANN)),
        "sharpe": float(r.mean() / r.std() * np.sqrt(ANN)),
        "maxdd": float(dd.min()),
        "worst_d": float(r.min()),
        "worst_w": float(wk.min()),
        "skew": float(r.skew()),
        "kurt": float(r.kurtosis()),
        "hit": float((r > 0).mean()),
    }


def fmt(name: str, s: dict) -> str:
    return (f"{name:<34} n={s['n']:>4} ret={s['ann_ret']*100:>7.2f}% vol={s['vol']*100:>6.2f}% "
            f"SR={s['sharpe']:>6.2f} DD={s['maxdd']*100:>7.2f}% wD={s['worst_d']*100:>6.2f}% "
            f"wW={s['worst_w']*100:>6.2f}% skew={s['skew']:>5.2f} kurt={s['kurt']:>6.1f} hit={s['hit']*100:>5.1f}%")


GRID = [
    Cfg(L=L, rebal=rb, frac=fr, liq_screen=liq,
        label=f"{'quint' if fr==5 else 'terc'}/reb{rb}d/L{L}/{'liq' if liq else 'all'}")
    for fr in (5, 3)
    for rb in (7, 3)
    for L in (7, 4, 11)
    for liq in (False, True)
]


def report(panel, period, tag):
    start, end = period
    print(f"\n{'='*118}\n{tag}: {start} .. {end}\n{'='*118}")
    prim = Cfg(label="PRIMARY quint/reb7d/L7/all")
    rp = run(panel, prim, start, end)
    d = rp.daily
    print(fmt("PRIMARY  GROSS", stats(d["r_gross"])))
    print(fmt("PRIMARY  NET", stats(d["r_net"])))
    print(f"  decomposition (ann, on capital): funding={d['r_fd'].mean()*ANN*100:+.2f}%  "
          f"price={d['r_px'].mean()*ANN*100:+.2f}%  cost={d['r_cost'].mean()*ANN*100:+.2f}%")
    print(f"  rebalances={rp.n_rebal}  avg eligible N={rp.avg_n:.1f}  avg K={rp.avg_k:.1f}  "
          f"annual turnover={rp.turnover:.1f}x capital")
    print(f"  mean funding spread (short-leg minus long-leg) = {rp.spread*1e4:.1f} bps/day "
          f"=> theoretical carry at 1.0x gross = {rp.spread*ANN*100/2:.2f}%/yr")
    print(f"  mean cross-sectional Spearman(funding, trailing {prim.L}d return) = {rp.rank_ic:+.3f}")

    print(f"\n  -- robustness grid (NET) --")
    grid = []
    for cfg in GRID:
        r = run(panel, cfg, start, end)
        s = stats(r.daily["r_net"])
        sg = stats(r.daily["r_gross"])
        grid.append((cfg.label, s, sg, r.turnover))
        print("   " + fmt(cfg.label, s) + f" | grossSR={sg['sharpe']:>5.2f}")
    pos = sum(1 for _, s, _, _ in grid if s["sharpe"] > 0.5)
    print(f"  cells with NET SR > 0.5: {pos}/{len(grid)} ({pos/len(grid)*100:.0f}%)")
    return rp, grid


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "train"
    panel = build_panel()
    C = panel["close"]
    print(f"panel: {C.shape[1]} coins, {C.index.min().date()} .. {C.index.max().date()}, {len(C)} days")
    live = C.notna().sum(axis=1)
    for y in range(2021, 2027):
        sub = live[live.index.year == y]
        if len(sub):
            print(f"  {y}: coins with price  min={sub.min()} max={sub.max()}")
    if which in ("train", "both"):
        report(panel, TRAIN, "TRAIN")
    if which in ("test", "both"):
        report(panel, TEST, "TEST (post-ETF)")
