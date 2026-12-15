"""Event study: post-listing drift on Binance USD-M perps.

Follows PREREG.md exactly. Day-0 close is the reference; event-day k return is
log(close[k]) - log(close[k-1]). Abnormal = coin - benchmark (BTC by default).
Right-censored events (delisting) are CLOSED at the last real close and KEPT.

  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/event_study.py
"""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")
KLINE_DIR = os.path.join(SCRATCH, "klines_1d")
OUT = os.path.join(HERE, "out")
DAY = 86_400_000
KMAX = 60
B = 10_000
SEED = 20260826

WINDOWS = {  # id -> (entry_day, exit_day, direction) ; direction +1 = long, -1 = short
    "W1_short_d7_d45": (7, 45, -1),
    "W2_short_d1_d30": (1, 30, -1),
    "W3_short_d14_d60": (14, 60, -1),
    "W4_long_d1_d7": (1, 7, +1),
}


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


# --------------------------------------------------------------------- loading
def load_real(sym: str):
    """Real (volume>0 & trades>0) daily bars for a symbol -> list of rows."""
    p = os.path.join(KLINE_DIR, f"{sym}.json")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        rows = json.load(f)
    return [r for r in rows if r[5] > 0 and r[7] > 0]


def build_panel():
    """Return (events, per-symbol real-bar dict, date->btc logret, date->seasoned EW logret)."""
    events = json.load(open(os.path.join(SCRATCH, "events.json")))
    # BTCUSDT is the benchmark; its own abnormal return is identically zero -> not an event.
    events = [e for e in events if e["symbol"] != "BTCUSDT"]
    bars = {}
    for e in events:
        bars[e["symbol"]] = load_real(e["symbol"])

    # BTC benchmark from the same source
    btc = {}
    b = bars.get("BTCUSDT") or load_real("BTCUSDT")
    for i in range(1, len(b)):
        btc[_date(int(b[i][0]))] = float(np.log(b[i][4] / b[i - 1][4]))

    # seasoned-alt EW index: coins already listed >= 90 real days on that date
    acc: dict[str, list[float]] = {}
    for e in events:
        rows = bars[e["symbol"]]
        for i in range(1, len(rows)):
            if i < 90:
                continue
            d = _date(int(rows[i][0]))
            acc.setdefault(d, []).append(float(np.log(rows[i][4] / rows[i - 1][4])))
    seasoned = {d: float(np.mean(v)) for d, v in acc.items() if len(v) >= 20}
    return events, bars, btc, seasoned


def car_matrix(events, bars, bench: dict, kmax: int = KMAX, data_end_ms: int | None = None):
    """(n_events, kmax+1) cumulative ABNORMAL log return from day-0 close.

    Three states per (event, k):
      observed  -> we have the bar
      CENSORED  -> the symbol DELISTED before k. CAR frozen at the last real close (the position
                   is force-settled there). valid=True: dropping these would delete exactly the
                   worst decayers.
      TRUNCATED -> the symbol is still trading but the event is too recent for day k to exist yet.
                   valid=False -> excluded from that day's statistics. Confusing this with
                   censoring is a real bug: it would freeze young 2026 listings at day ~10 and
                   silently drag every long-horizon statistic toward zero.
    `alive[i,k]` = symbol observed & trading at event-day k (used for tradeability at entry).
    """
    n = len(events)
    car = np.zeros((n, kmax + 1))
    alive = np.zeros((n, kmax + 1), dtype=bool)
    valid = np.zeros((n, kmax + 1), dtype=bool)
    if data_end_ms is None:
        data_end_ms = max(int(bars[e["symbol"]][-1][0]) for e in events if bars[e["symbol"]])
    for i, e in enumerate(events):
        rows = bars[e["symbol"]]
        era_end = e["era_end_ms"]
        rows = [r for r in rows if int(r[0]) <= era_end]
        # delisted iff the last real bar of the first era is well before the data end
        delisted = int(rows[-1][0]) < data_end_ms - 3 * DAY
        c = 0.0
        for k in range(1, kmax + 1):
            if k < len(rows):
                d = _date(int(rows[k][0]))
                r = float(np.log(rows[k][4] / rows[k - 1][4]))
                c += r - bench.get(d, 0.0)
                alive[i, k] = True
                valid[i, k] = True
            else:
                valid[i, k] = delisted  # frozen & usable only if genuinely force-closed
            car[i, k] = c
        alive[i, 0] = True
        valid[i, 0] = True
    return car, alive, valid


# --------------------------------------------------------------------- stats
def boot_ci(vals: np.ndarray, groups: np.ndarray | None, stat, b: int = B, seed: int = SEED):
    """Bootstrap CI. If groups given, resample GROUPS (clustered) not rows."""
    rng = np.random.default_rng(seed)
    n = len(vals)
    out = np.empty(b)
    if groups is None:
        idx = rng.integers(0, n, size=(b, n))
        for j in range(b):
            out[j] = stat(vals[idx[j]])
    else:
        uniq, inv = np.unique(groups, return_inverse=True)
        members = [np.flatnonzero(inv == g) for g in range(len(uniq))]
        g = len(uniq)
        for j in range(b):
            pick = rng.integers(0, g, size=g)
            sel = np.concatenate([members[p] for p in pick])
            out[j] = stat(vals[sel])
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), out


def boot_p_two_sided(boot: np.ndarray) -> float:
    """Two-sided bootstrap p for H0: stat = 0."""
    p = 2 * min((boot >= 0).mean(), (boot <= 0).mean())
    return float(min(1.0, max(p, 1.0 / len(boot))))


def window_ret(car: np.ndarray, alive: np.ndarray, valid: np.ndarray, a: int, z: int):
    """Abnormal log return between event-day a and z, plus a usable mask.

    Usable requires: the symbol was trading at the ENTRY day (you can open the position) AND the
    exit day is either observed or a genuine force-close (not merely un-observed yet).
    """
    return car[:, z] - car[:, a], alive[:, a] & valid[:, z]


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    events, bars, btc, seasoned = build_panel()
    for e in events:
        e["cohort"] = cohort(e["day0"])
        e["month"] = e["day0"][:7]
    print(f"events={len(events)}  btc days={len(btc)}  seasoned days={len(seasoned)}")

    benches = {"vs_BTC": btc, "raw": {}, "vs_seasoned": seasoned}
    results = {}
    for bname, bench in benches.items():
        car, alive, valid = car_matrix(events, bars, bench)
        results[bname] = (car, alive, valid)
        np.save(os.path.join(SCRATCH, f"car_{bname}.npy"), car)
        np.save(os.path.join(SCRATCH, f"alive_{bname}.npy"), alive)
        np.save(os.path.join(SCRATCH, f"valid_{bname}.npy"), valid)

    coh = np.array([e["cohort"] for e in events])
    month = np.array([e["month"] for e in events])
    train = coh != "TEST_2026"

    report: dict = {"n_events": len(events), "curves": {}, "windows": {}}

    # ---------- curves: median/mean CAR by event day, per benchmark & cohort
    for bname, (car, alive, valid) in results.items():
        cur = {}
        for grp, mask in [("ALL_train", train)] + [(c, coh == c) for c in
                                                    ["C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]]:
            med, mean, lo, hi, nvalid, nalive = [], [], [], [], [], []
            for k in range(0, KMAX + 1):
                m = mask & valid[:, k]
                v = car[m, k]
                med.append(float(np.median(v)) if len(v) else float("nan"))
                mean.append(float(np.mean(v)) if len(v) else float("nan"))
                if k in (7, 14, 30, 45, 60) and len(v) > 10:
                    l1, h1, _ = boot_ci(v, month[m], np.median, b=2000)
                    lo.append((k, l1)); hi.append((k, h1))
                nvalid.append(int(m.sum()))
                nalive.append(int((mask & alive[:, k]).sum()))
            cur[grp] = {"n": int(mask.sum()), "median": med, "mean": mean,
                        "median_ci_pts": {str(k): [l, h] for (k, l), (_, h) in zip(lo, hi)},
                        "n_valid": nvalid, "n_alive": nalive}
        report["curves"][bname] = cur

    # ---------- declared windows
    for wid, (a, z, direction) in WINDOWS.items():
        wrep = {}
        for bname, (car, alive, valid) in results.items():
            r, ok = window_ret(car, alive, valid, a, z)
            for grp, mask in [("ALL_train", train & ok)] + \
                             [(c, (coh == c) & ok) for c in
                              ["C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]]:
                v = r[mask]
                if len(v) < 5:
                    continue
                pnl = direction * v  # strategy PnL in log terms, gross of costs
                lo_e, hi_e, be = boot_ci(v, None, np.median, b=B)
                lo_m, hi_m, bm = boot_ci(v, month[mask], np.median, b=B)
                lo_mu, hi_mu, bmu = boot_ci(v, month[mask], np.mean, b=B)
                wrep.setdefault(bname, {})[grp] = {
                    "n": int(len(v)),
                    "median_abn": float(np.median(v)),
                    "mean_abn": float(np.mean(v)),
                    "median_ci_event": [lo_e, hi_e],
                    "median_ci_month": [lo_m, hi_m],
                    "median_p_month": boot_p_two_sided(bm),
                    "mean_ci_month": [lo_mu, hi_mu],
                    "mean_p_month": boot_p_two_sided(bmu),
                    "frac_neg": float((v < 0).mean()),
                    "gross_pnl_median": float(np.median(pnl)),
                    "gross_pnl_mean": float(np.mean(pnl)),
                    "worst_single_pnl": float(pnl.min()),
                    "best_single_pnl": float(pnl.max()),
                    # simple-return percentiles: what a fixed-quantity short actually books
                    "pctile_simple": {str(p): float(np.percentile(np.expm1(v), p))
                                      for p in (5, 10, 25, 50, 75, 90, 95)},
                    "short_simple_mean": float(np.mean(-np.expm1(v))),
                    "short_simple_median": float(np.median(-np.expm1(v))),
                }
        report["windows"][wid] = {"entry": a, "exit": z, "direction": direction, "stats": wrep}

    with open(os.path.join(OUT, "event_study.json"), "w") as f:
        json.dump(report, f, indent=1)

    # ---------- console summary
    print("\n=== CAR (vs BTC), median abnormal log-return by event day ===")
    cur = report["curves"]["vs_BTC"]
    hdr = f"{'grp':<12}{'n':>5}" + "".join(f"{('d'+str(k)):>9}" for k in [1, 3, 7, 14, 30, 45, 60])
    print(hdr)
    for g in ["ALL_train", "C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]:
        c = cur[g]
        print(f"{g:<12}{c['n']:>5}" + "".join(f"{c['median'][k]*100:>8.2f}%" for k in [1, 3, 7, 14, 30, 45, 60]))
    print("mean:")
    for g in ["ALL_train", "C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]:
        c = cur[g]
        print(f"{g:<12}{c['n']:>5}" + "".join(f"{c['mean'][k]*100:>8.2f}%" for k in [1, 3, 7, 14, 30, 45, 60]))

    print("\n=== declared windows (vs BTC) ===")
    for wid, w in report["windows"].items():
        print(f"\n-- {wid} (d{w['entry']}->d{w['exit']}, dir={w['direction']:+d}) --")
        print(f"{'grp':<12}{'n':>5}{'medAbn':>9}{'meanAbn':>9}{'ciM_lo':>9}{'ciM_hi':>9}{'p_med':>8}{'fracNeg':>9}")
        for g in ["ALL_train", "C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]:
            s = w["stats"].get("vs_BTC", {}).get(g)
            if not s:
                continue
            print(f"{g:<12}{s['n']:>5}{s['median_abn']*100:>8.2f}%{s['mean_abn']*100:>8.2f}%"
                  f"{s['median_ci_month'][0]*100:>8.2f}%{s['median_ci_month'][1]*100:>8.2f}%"
                  f"{s['median_p_month']:>8.3f}{s['frac_neg']*100:>8.1f}%")
    print(f"\nwrote {os.path.join(OUT, 'event_study.json')}")


if __name__ == "__main__":
    main()
