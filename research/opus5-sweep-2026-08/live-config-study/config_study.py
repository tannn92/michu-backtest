"""Live-config study: vol-targeting vs the $10 min-order at small equity + band robustness.

Scope note: vectorized/stateful DAILY sim on an already-VALIDATED vehicle (config
robustness, not alpha discovery) — production-engine cross-check not required per the
project rule's spirit; costs 6.5bps/side + REAL funding (Binance series). Convention
mirrors hlbot/strategies/trend_overlay.py TrendOverlayPortfolio: signal at close t
(close>SMA200), realized vol = std(last 30 closed daily returns)*sqrt(365), weight =
f * clip(tv/rv, 0, cap) with tv=0.4, cap=1.0 (certified voltarget config), applied
NEXT bar. Live book: BTC+ETH, f=0.10/leg. Band: trade only when |target−held| >
band × target (rebalance_tol_pct semantics), full-close always allowed. HL min order:
a rebalance order with notional < $10 is REJECTED → the drift PERSISTS (stateful).
"""
import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore

F = 0.10
TV, LB, CAP = 0.4, 30, 1.0
COST = 6.5e-4
MIN_ORDER = 10.0
START, END = "2021-01-01", "2026-08-25"

ps = ParquetStore("data_store")


def load(sym):
    df = ps.read("binance", sym, "1d")
    s = pd.Series(df["close"].values, index=pd.to_datetime(df["ts"], unit="ms"))
    return s[~s.index.duplicated()]


def funding_daily(pair):
    df = pd.read_parquet(
        f"research/opus5-sweep-2026-08/funding-throttle/scratch/funding_{pair}.parquet")
    s = pd.Series(df["rate"].values, index=pd.to_datetime(df["ts"], unit="ms"))
    return s.resample("1D").sum()  # long pays when positive


close = {s: load(s) for s in ("BTC", "ETH")}
fund = {"BTC": funding_daily("BTCUSDT"), "ETH": funding_daily("ETHUSDT")}

# per-coin frames: ret, signal (lagged), vol-scale (lagged)
frames = {}
for s, c in close.items():
    ret = c.pct_change()
    sig = (c > c.rolling(200).mean()).astype(float)
    rv = ret.rolling(LB).std() * np.sqrt(365)
    scale = (TV / rv).clip(upper=CAP).fillna(1.0)
    frames[s] = pd.DataFrame({
        "ret": ret,
        "sig": sig.shift(1),          # decide at close t → applied bar t+1
        "scale": scale.shift(1),
        "fund": fund[s].reindex(c.index).fillna(0.0),
    }).loc[START:END].dropna(subset=["ret", "sig"])

idx = frames["BTC"].index.intersection(frames["ETH"].index)
for s in frames:
    frames[s] = frames[s].reindex(idx)


def run(vol_target: bool, band: float, equity0: float, enforce_min: bool):
    """Stateful daily loop. Returns (metrics dict, order log df)."""
    eq = equity0
    held_w = {"BTC": 0.0, "ETH": 0.0}     # held weight per leg
    rows, orders = [], []
    for t in idx:
        # 1) mark: P&L from held weights, THEN let weights DRIFT with prices
        # (w' = w(1+r_coin)/(1+r_port) — without this the band never binds).
        day_ret = 0.0
        legret = {}
        for s in ("BTC", "ETH"):
            r = frames[s].loc[t]
            legret[s] = r["ret"] - r["fund"]  # long pays positive funding
            day_ret += held_w[s] * legret[s]
        eq *= (1 + day_ret)
        for s in ("BTC", "ETH"):
            held_w[s] = held_w[s] * (1 + legret[s]) / (1 + day_ret)
        # 2) target weights (signal & scale already lagged)
        cost_ret = 0.0
        for s in ("BTC", "ETH"):
            r = frames[s].loc[t]
            tgt = F * r["sig"] * (r["scale"] if vol_target else 1.0)
            drift = abs(tgt - held_w[s])
            # band: relative to target; a full close (tgt==0) always crosses
            trade = (tgt == 0 and held_w[s] > 0) or (tgt > 0 and drift > band * tgt)
            if not trade:
                continue
            notional = drift * eq
            blocked = enforce_min and notional < MIN_ORDER
            orders.append({"t": t, "sym": s, "notional": notional,
                           "derisk": tgt < held_w[s], "blocked": blocked})
            if blocked:
                continue  # HL rejects → drift persists
            cost_ret += notional / eq * COST
            held_w[s] = tgt
        eq *= (1 - cost_ret)
        rows.append((t, eq))
    curve = pd.Series(dict(rows))
    r = curve.pct_change().dropna()
    dd = (curve / curve.cummax() - 1).min()
    yrs = len(curve) / 365
    out = {
        "sharpe": float(r.mean() / r.std() * np.sqrt(365)) if r.std() > 0 else 0.0,
        "cagr": float((curve.iloc[-1] / equity0) ** (1 / yrs) - 1),
        "maxdd": float(dd),
        "turnover_yr": float(sum(o["notional"] for o in orders if not o["blocked"])
                             / curve.mean() / yrs),
        "n_orders": len(orders),
    }
    return out, pd.DataFrame(orders)


print("=" * 76)
print("Q1 — vol-target ON: blocked-order fraction by starting equity (band 20%)")
print(f"{'equity':>8} {'orders':>7} {'<$10':>6} {'%blocked':>9} {'%derisk-blocked':>16} "
      f"{'Sharpe':>7} {'maxDD':>7}")
q1 = []
for e0 in (200, 300, 500, 1000, 2000):
    m, olog = run(vol_target=True, band=0.20, equity0=e0, enforce_min=True)
    b = olog["blocked"]
    db = olog[olog["derisk"]]["blocked"]
    q1.append({"equity": e0, "orders": len(olog), "blocked": int(b.sum()),
               "pct_blocked": 100 * b.mean(), "pct_derisk_blocked": 100 * db.mean(),
               **m})
    print(f"{e0:>8} {len(olog):>7} {int(b.sum()):>6} {100*b.mean():>8.1f}% "
          f"{100*db.mean():>15.1f}% {m['sharpe']:>7.2f} {m['maxdd']:>7.1%}")
pd.DataFrame(q1).to_csv("research/opus5-sweep-2026-08/live-config-study/q1_blocked.csv",
                        index=False)

print()
print("Q1b — vol-target value vs fixed-f (no min-order friction, equity $10k):")
mv, _ = run(vol_target=True, band=0.20, equity0=10_000, enforce_min=False)
mf, _ = run(vol_target=False, band=0.20, equity0=10_000, enforce_min=False)
print(f"{'book':>12} {'Sharpe':>7} {'CAGR':>7} {'maxDD':>7} {'turn/yr':>8}")
print(f"{'vol-target':>12} {mv['sharpe']:>7.2f} {mv['cagr']:>7.1%} {mv['maxdd']:>7.1%} "
      f"{mv['turnover_yr']:>8.1f}")
print(f"{'fixed-f':>12} {mf['sharpe']:>7.2f} {mf['cagr']:>7.1%} {mf['maxdd']:>7.1%} "
      f"{mf['turnover_yr']:>8.1f}")

print()
print("Q2 — band robustness (fixed-f live book, equity $10k, no min friction):")
print(f"{'band':>6} {'Sharpe':>7} {'CAGR':>7} {'maxDD':>7} {'turn/yr':>8} {'orders':>7}")
q2 = []
for band in (0.10, 0.20, 0.30):
    m, _ = run(vol_target=False, band=band, equity0=10_000, enforce_min=False)
    q2.append({"band": band, **m})
    print(f"{band:>6.0%} {m['sharpe']:>7.2f} {m['cagr']:>7.1%} {m['maxdd']:>7.1%} "
          f"{m['turnover_yr']:>8.1f} {m['n_orders']:>7}")
pd.DataFrame(q2).to_csv("research/opus5-sweep-2026-08/live-config-study/q2_band.csv",
                        index=False)

print()
print("Q1-refine — threshold precision at $1500:")
m, olog = run(vol_target=True, band=0.20, equity0=1500, enforce_min=True)
b = olog["blocked"]; db = olog[olog["derisk"]]["blocked"]
print(f"    1500 {len(olog):>7} {int(b.sum()):>6} {100*b.mean():>8.1f}% "
      f"{100*db.mean():>15.1f}% {m['sharpe']:>7.2f} {m['maxdd']:>7.1%}")
