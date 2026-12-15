"""Funding reality-check + calendar-time short-the-new-listings portfolio.

Per PREREG.md §7/§8. Short PnL uses SIMPLE returns at fixed entry quantity (a short's loss is
unbounded; log returns would hide that). Funding is summed from ACTUAL published funding events
(some new symbols fund every 4h/1h, not 3x/day). A short RECEIVES funding when the rate is positive.

  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/strategy.py
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")
KLINE_DIR = os.path.join(SCRATCH, "klines_1d")
FUND_DIR = os.path.join(SCRATCH, "funding")
OUT = os.path.join(HERE, "out")
DAY = 86_400_000

FEE_BPS = 4.5
SLIP_BPS = 2.0
SLIP_BPS_STRESS = 10.0
N_MAX = 10
MIN_QVOL = 5_000_000.0  # median d0..d7 quote volume
KMAX = 60


def _date(ms: int) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, dt.UTC).strftime("%Y-%m-%d")


def cohort(day0: str) -> str:
    if day0 < "2022-01-01":
        return "C1_2019-21"
    if day0 < "2024-01-01":
        return "C2_2022-23"
    if day0 < "2026-01-01":
        return "C3_2024-25"
    return "TEST_2026"


def load_real(sym: str):
    p = os.path.join(KLINE_DIR, f"{sym}.json")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        rows = json.load(f)
    return [r for r in rows if r[5] > 0 and r[7] > 0]


def btc_funding_by_day() -> dict[str, float]:
    """Sum of BTCUSDT funding rates per UTC day, from the project data_store (read-only)."""
    files = sorted(glob.glob("data_store/funding/binance/BTCUSDT/*.parquet"))
    acc: dict[str, float] = defaultdict(float)
    for f in files:
        d = pd.read_parquet(f)
        for ts, rate in zip(d["ts"].to_numpy(), d["rate"].to_numpy()):
            acc[_date(int(ts))] += float(rate)
    return dict(acc)


def sym_funding_by_day(sym: str) -> dict[str, float]:
    p = os.path.join(FUND_DIR, f"{sym}.json")
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        rows = json.load(f)
    acc: dict[str, float] = defaultdict(float)
    for ts, rate in rows:
        acc[_date(int(ts))] += float(rate)
    return dict(acc)


# ------------------------------------------------------------------ funding profile
def funding_profile(events, bars):
    """Median funding rate a SHORT RECEIVES per event-day, by cohort. Positive = short earns."""
    per_day = {c: defaultdict(list) for c in ["C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]}
    cum_window = {c: [] for c in per_day}
    for e in events:
        f = sym_funding_by_day(e["symbol"])
        if not f:
            continue
        rows = bars[e["symbol"]]
        rows = [r for r in rows if int(r[0]) <= e["era_end_ms"]]
        c = cohort(e["day0"])
        tot = 0.0
        for k in range(1, KMAX + 1):
            if k >= len(rows):
                break
            d = _date(int(rows[k][0]))
            v = f.get(d, 0.0)
            per_day[c][k].append(v)
            if 7 < k <= 45:
                tot += v
        if len(rows) > 45:
            cum_window[c].append(tot)
    prof = {}
    for c, dd in per_day.items():
        prof[c] = {
            "median_daily_bps": {str(k): float(np.median(v) * 1e4) for k, v in sorted(dd.items()) if v},
            "n_by_day": {str(k): len(v) for k, v in sorted(dd.items())},
            "w1_cum_median_pct": float(np.median(cum_window[c]) * 100) if cum_window[c] else None,
            "w1_cum_mean_pct": float(np.mean(cum_window[c]) * 100) if cum_window[c] else None,
            "w1_n": len(cum_window[c]),
        }
    return prof


# ------------------------------------------------------------------ portfolio
def seasoned_index_simple(events, bars, min_age: int = 90) -> dict[str, float]:
    """EW SIMPLE daily return of every coin already listed >= min_age days that day.

    The strictest control leg: hedging against this (rather than BTC) strips the whole
    alt-vs-BTC trend, so what is left is listing-specific and nothing else.
    """
    acc: dict[str, list[float]] = defaultdict(list)
    for e in events:
        rows = [r for r in bars[e["symbol"]] if int(r[0]) <= e["era_end_ms"]]
        for i in range(min_age, len(rows)):
            acc[_date(int(rows[i][0]))].append(rows[i][4] / rows[i - 1][4] - 1.0)
    return {d: float(np.mean(v)) for d, v in acc.items() if len(v) >= 20}


def run_portfolio(events, bars, entry_k: int, exit_k: int, direction: int,
                  hedged: bool, slip_bps: float, use_funding: bool,
                  n_max: int = N_MAX, min_qvol: float = MIN_QVOL, liq_filter: bool = True,
                  hedge_leg: str = "btc", alt_index: dict | None = None,
                  mode: str = "constant_weight", stop_loss: float | None = None):
    """Calendar-time equal-weight basket. Returns (dates, gross, net, diagnostics).

    mode:
      "constant_weight" -- PRE-REGISTERED (PREREG.md §8: "gross exposure held constant at 1.0").
          Each position is rebalanced daily back to 1/n_max of CURRENT equity. Daily loss is
          bounded by the day's move, so a 60x squeeze bleeds instead of detonating. Rebalancing
          turnover (w*|r| per position per day) IS charged.
      "fixed_qty" -- quantity fixed at entry, never rebalanced. Arithmetically honest about what
          an un-managed short does, and unbounded on the downside: one +6000% listing (COAIUSDT,
          Oct-2025) is -600% of equity at w=0.1 and ends the fund. Reported as the cautionary case.

    stop_loss: if set (e.g. 0.5), close a short when price is >= entry*(1+stop_loss).
    """
    btc_bars = load_real("BTCUSDT")
    btc_close = {_date(int(r[0])): float(r[4]) for r in btc_bars}
    btc_dates = sorted(btc_close)
    btc_ret = {}
    for i in range(1, len(btc_dates)):
        btc_ret[btc_dates[i]] = btc_close[btc_dates[i]] / btc_close[btc_dates[i - 1]] - 1.0
    btc_f = btc_funding_by_day() if use_funding else {}

    # candidate positions
    cands = []
    for e in events:
        rows = [r for r in bars[e["symbol"]] if int(r[0]) <= e["era_end_ms"]]
        if len(rows) <= entry_k:
            continue
        if liq_filter:
            qv = np.median([r[6] for r in rows[:8]])
            if qv < min_qvol:
                continue
        px = {_date(int(r[0])): float(r[4]) for r in rows}
        dates = [_date(int(r[0])) for r in rows]
        cands.append({"e": e, "dates": dates, "px": px,
                      "entry_date": dates[entry_k],
                      "exit_date": dates[min(exit_k, len(dates) - 1)],
                      "entry_px": float(rows[entry_k][4]),
                      "sym": e["symbol"]})

    cands.sort(key=lambda c: c["entry_date"])
    # daily loop
    all_dates = sorted({d for c in cands for d in c["dates"]} | set(btc_ret))
    data_end = all_dates[-1] if all_dates else ""
    active: list[dict] = []
    pending = list(cands)
    pi = 0
    daily = {}
    turnover = {}
    nactive = {}
    fund_pnl = {}
    for d in all_dates:
        # exits first (position closes at the close of exit_date -> remove after that day's pnl)
        # entries at close of entry_date -> pnl starts next day
        # ---- pnl for today from positions opened on/before yesterday
        pnl = 0.0
        fpnl = 0.0
        rebal = 0.0
        for pos in active:
            px_prev = pos["px"].get(pos["prev_date"])
            px_now = pos["px"].get(d)
            if px_now is None or px_prev is None:
                continue
            if mode == "fixed_qty":
                # quantity frozen at entry -> P&L scales off the ENTRY price, unbounded
                r = (px_now - px_prev) / pos["entry_px"]
            else:
                # notional restored to w of equity each day -> P&L scales off YESTERDAY's price
                r = px_now / px_prev - 1.0
                rebal += pos["w"] * abs(r)  # notional traded to restore the weight
            pnl += pos["w"] * direction * r
            if use_funding:
                fr = pos["fund"].get(d, 0.0)
                fpnl += pos["w"] * (-direction) * fr  # short receives positive funding
            pos["prev_date"] = d
            pos["last_px"] = px_now
        if mode != "fixed_qty":
            turnover[d] = turnover.get(d, 0.0) + rebal
        if hedged and active:
            gross = sum(p["w"] for p in active)
            hr = btc_ret.get(d, 0.0) if hedge_leg == "btc" else (alt_index or {}).get(d, 0.0)
            pnl += gross * (-direction) * hr
            if use_funding:
                # long hedge leg PAYS funding when the rate is positive. BTC's own funding is
                # used as the proxy for the alt-basket hedge leg (per-symbol funding history is
                # only fetched over event windows) -- flagged as an approximation in FINDINGS.
                pnl += gross * direction * btc_f.get(d, 0.0)
        daily[d] = pnl + fpnl
        fund_pnl[d] = fpnl
        nactive[d] = len(active)

        # ---- close positions whose exit_date == d (or that delisted / stopped out today)
        keep, closed = [], []
        for p in active:
            hit_stop = (stop_loss is not None and p.get("last_px") is not None
                        and direction < 0 and p["last_px"] >= p["entry_px"] * (1 + stop_loss))
            (closed if (p["exit_date"] == d or p["dates"][-1] == d or hit_stop) else keep).append(p)
        if closed:
            # a position still open when the BACKTEST ends is not a real trade exit -> no cost
            at_data_end = d >= data_end
            if not at_data_end:
                turnover[d] = turnover.get(d, 0.0) + sum(p["w"] for p in closed)
        active = keep

        # ---- open new positions entering at close of d
        while pi < len(pending) and pending[pi]["entry_date"] <= d:
            c = pending[pi]
            pi += 1
            if c["entry_date"] != d:
                continue
            if len(active) >= n_max:
                continue
            fund = sym_funding_by_day(c["sym"]) if use_funding else {}
            active.append({"w": 1.0 / n_max, "px": c["px"], "entry_px": c["entry_px"],
                           "exit_date": c["exit_date"], "prev_date": d, "dates": c["dates"],
                           "fund": fund, "sym": c["sym"], "e": c["e"]})
            turnover[d] = turnover.get(d, 0.0) + 1.0 / n_max

    cost_side = (FEE_BPS + slip_bps) / 1e4
    dates = sorted(daily)
    gross = np.array([daily[d] for d in dates])
    tno = np.array([turnover.get(d, 0.0) for d in dates])
    leg_mult = 2.0 if hedged else 1.0
    net = gross - tno * cost_side * leg_mult
    return dates, gross, net, {
        "n_positions": len(cands),
        "avg_active": float(np.mean([nactive[d] for d in dates])),
        "max_active": int(max(nactive.values())) if nactive else 0,
        "funding_total": float(sum(fund_pnl.values())),
        "turnover_total": float(tno.sum()),
    }


def stats(dates, r, label=""):
    r = np.asarray(r, dtype=float)
    if len(r) == 0 or r.std() == 0:
        return {"label": label, "n_days": len(r)}
    eq = np.cumprod(1 + r)
    ruined = bool((eq <= 0).any())
    if ruined:  # equity crossed zero -> compounding is meaningless past that point
        first0 = int(np.flatnonzero(eq <= 0)[0])
        eqv = eq[:first0] if first0 else eq[:1]
    else:
        eqv = eq
    dd = eqv / np.maximum.accumulate(eqv) - 1
    out = {
        "label": label,
        "n_days": int(len(r)),
        "ruined": ruined,
        "ruin_day": dates[first0] if ruined else None,
        "total_ret_pct": float((eq[-1] - 1) * 100) if not ruined else -100.0,
        "ann_vol_pct": float(r.std(ddof=1) * np.sqrt(365) * 100),
        "sharpe": float(r.mean() / r.std(ddof=1) * np.sqrt(365)),
        "max_dd_pct": float(dd.min() * 100) if len(dd) else float("nan"),
        "worst_day_pct": float(r.min() * 100),
    }
    out["ann_ret_pct"] = (float((eq[-1] ** (365 / len(r)) - 1) * 100)
                          if (not ruined and eq[-1] > 0) else float("nan"))
    return out


def split_stats(dates, r, cut="2026-01-01"):
    d = np.array(dates)
    tr = d < cut
    te = d >= cut
    return stats(d[tr], np.asarray(r)[tr], "TRAIN"), stats(d[te], np.asarray(r)[te], "TEST_2026")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    events = json.load(open(os.path.join(SCRATCH, "events.json")))
    bars = {e["symbol"]: load_real(e["symbol"]) for e in events}

    rep: dict = {}
    print("=== FUNDING PROFILE (median rate a SHORT RECEIVES, bps/day; +ve = short earns) ===")
    prof = funding_profile(events, bars)
    rep["funding_profile"] = prof
    days = [1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60]
    print(f"{'cohort':<12}" + "".join(f"{('d'+str(k)):>8}" for k in days) + f"{'W1cum%':>9}{'n':>5}")
    for c, p in prof.items():
        row = "".join(f"{p['median_daily_bps'].get(str(k), float('nan')):>8.1f}" for k in days)
        w = p["w1_cum_median_pct"]
        print(f"{c:<12}{row}{(w if w is not None else float('nan')):>9.2f}{p['w1_n']:>5}")

    print("\n=== CALENDAR-TIME PORTFOLIO ===")
    alt_idx = seasoned_index_simple(events, bars)
    runs = {}
    base = dict(entry_k=7, exit_k=45, direction=-1, hedged=True, slip_bps=SLIP_BPS, use_funding=True)
    for name, kw in {
        # --- PRE-REGISTERED: constant-weight (gross held at 1.0), BTC-hedged
        "W1_hedged_net": dict(base),
        "W1_hedged_nofund": dict(base, use_funding=False),
        "W1_naked_net": dict(base, hedged=False),
        "W1_hedged_stress": dict(base, slip_bps=SLIP_BPS_STRESS),
        "W1_althedge_net": dict(base, hedge_leg="alt", alt_index=alt_idx),
        "W1_althedge_stress": dict(base, hedge_leg="alt", alt_index=alt_idx, slip_bps=SLIP_BPS_STRESS),
        "W1_hedged_noliqfilter": dict(base, liq_filter=False),
        "W1_hedged_n20": dict(base, n_max=20),
        "W2_hedged_net": dict(base, entry_k=1, exit_k=30),
        "W3_hedged_net": dict(base, entry_k=14, exit_k=60),
        "W4_hedged_net": dict(base, entry_k=1, exit_k=7, direction=+1),
        # --- the un-managed variant: quantity frozen at entry, no stops
        "W1_FIXEDQTY_hedged": dict(base, mode="fixed_qty"),
        # --- POST-HOC risk controls (labelled: NOT pre-registered, counted as forking paths)
        "W1_stop100_hedged": dict(base, stop_loss=1.0),
        "W1_stop50_hedged": dict(base, stop_loss=0.5),
        "W1_stop50_althedge": dict(base, stop_loss=0.5, hedge_leg="alt", alt_index=alt_idx),
    }.items():
        dates, g, n, diag = run_portfolio(events, bars, **kw)
        sg = stats(dates, g, "gross")
        sn = stats(dates, n, "net")
        tr, te = split_stats(dates, n)
        runs[name] = {"diag": diag, "gross": sg, "net": sn, "train": tr, "test": te}
        print(f"\n-- {name} -- positions={diag['n_positions']} avgActive={diag['avg_active']:.1f} "
              f"maxActive={diag['max_active']} fundingTotal={diag['funding_total']*100:.1f}%")
        for s in (sg, sn, tr, te):
            if "sharpe" in s:
                flag = "  *** RUINED " + str(s["ruin_day"]) if s.get("ruined") else ""
                print(f"   {s['label']:<10} n={s['n_days']:>5} tot={s['total_ret_pct']:>9.1f}% "
                      f"ann={s['ann_ret_pct']:>8.1f}% vol={s['ann_vol_pct']:>6.1f}% "
                      f"SR={s['sharpe']:>6.2f} mdd={s['max_dd_pct']:>7.1f}% "
                      f"worstDay={s['worst_day_pct']:>7.2f}%{flag}")
        np.save(os.path.join(SCRATCH, f"eq_{name}.npy"), np.array(n))
        with open(os.path.join(SCRATCH, f"dates_{name}.json"), "w") as f:
            json.dump(dates, f)
    rep["portfolio"] = runs
    with open(os.path.join(OUT, "strategy.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(f"\nwrote {os.path.join(OUT, 'strategy.json')}")


if __name__ == "__main__":
    main()
