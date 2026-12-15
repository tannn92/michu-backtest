"""Objective 1b: VN30F1M intraday morning-bleed (SHORT 09:45->11:30) + session structure.
Also night-vs-day spread (isolates session anomaly from market beta) on daily.
Intraday data only 2023-09->now (2.8yr): IS<2025-01, OOS>=2025-01.
Raw ts hour = local session time (no tz conversion).
Costs: futures RT 2-3bps; sensitivity 1/2/3/5. Shortable, no settlement drag.
"""
import glob
import numpy as np
import pandas as pd

BASE = "./data_store/vn_futures/VN30F1M"


def load(tf):
    fs = sorted(glob.glob(f"{BASE}/{tf}/*.parquet"))
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    d["dt"] = pd.to_datetime(d["ts"], unit="ms")  # naive local
    d["date"] = d["dt"].dt.date
    d["hm"] = d["dt"].dt.strftime("%H:%M")
    return d


def third_thu(dt):
    return (dt.weekday() == 3) and (15 <= dt.day <= 21)


def sub_perf(r, lbl):
    r = np.asarray([x for x in r if np.isfinite(x)])
    if len(r) < 5:
        return f"{lbl}: n={len(r)} thin", r
    t = r.mean() / (r.std() / np.sqrt(len(r))) if r.std() > 0 else np.nan
    return (f"{lbl}: n={len(r)} gross={r.mean()*1e4:+.2f}bps t={t:+.2f} "
            f"win={(r>0).mean()*100:.0f}% "
            + " ".join(f"net@{c}={r.mean()*1e4-c:+.1f}" for c in [1, 2, 3, 5])), r


# ---- session slot profile (15m), split-half consistency ----
def slot_profile():
    d = load("15m")
    d["ret"] = d.groupby("date")["close"].pct_change()  # within-day 15m returns
    half = d["dt"].iloc[len(d) // 2]
    print("\n===== VN30F1M 15m intraday slot mean (local), split-half =====")
    g1 = d[d.dt < half].groupby("hm")["ret"]
    g2 = d[d.dt >= half].groupby("hm")["ret"]
    tab = pd.DataFrame({
        "H1_bps": (g1.mean() * 1e4).round(1), "H1_t": (g1.mean() / g1.sem()).round(1),
        "H2_bps": (g2.mean() * 1e4).round(1), "H2_t": (g2.mean() / g2.sem()).round(1),
        "n": g1.size()})
    print(tab.to_string())


# ---- morning-bleed SHORT: enter at 09:45 open, cover at 11:30 (last morning bar close) ----
def morning_bleed():
    d = load("15m")
    SPLIT = pd.Timestamp("2025-01-01")
    rows = []
    for dt, g in d.groupby("date"):
        g = g.sort_values("dt")
        roll = third_thu(pd.Timestamp(dt))
        # entry ref: bar starting 09:45 -> use its OPEN as entry (decided at 09:45, honest)
        e = g[g["hm"] == "09:45"]
        # cover: last bar of morning session <= 11:30 ; morning bars hour<=11
        m = g[(g["dt"].dt.hour < 11) | ((g["dt"].dt.hour == 11) & (g["dt"].dt.minute <= 30))]
        if len(e) == 0 or len(m) == 0:
            continue
        entry = e["open"].iloc[0]
        cover = m["close"].iloc[-1]
        short_ret = (entry - cover) / entry  # short: profit if price fell
        rows.append({"date": pd.Timestamp(dt), "short": short_ret, "roll": roll,
                     "long": -short_ret})
    r = pd.DataFrame(rows)
    print("\n===== VN30F1M morning-bleed SHORT (enter 09:45 open, cover 11:30) =====")
    print(f"days={len(r)} roll-days={r.roll.sum()}")
    for excl in [False, True]:
        rr = r[~r.roll] if excl else r
        tag = "excl-roll" if excl else "all"
        for lbl, sub in [("IS<2025", rr[rr.date < SPLIT]), ("OOS>=2025", rr[rr.date >= SPLIT])]:
            line, _ = sub_perf(sub["short"].values, f"  SHORT {tag} {lbl}")
            print(line)
    # drift: random same-duration intraday holds (short direction) from 15m pool
    pool = d.groupby("date")["close"].pct_change().dropna().values
    for lbl, sub in [("IS", r[r.date < SPLIT]), ("OOS", r[r.date >= SPLIT])]:
        s = sub["short"].dropna().values
        rng = np.random.default_rng(3)
        # morning bleed ~ 7 15m bars; random 7-bar short holds
        draws = np.array([-(rng.choice(pool, 7).sum()) for _ in range(2000)])
        pct = (s.mean() > draws).mean() * 100
        print(f"  drift-pctile SHORT {lbl} (vs random 7-bar short)={pct:.0f} gross={s.mean()*1e4:+.2f}bps")


# ---- night vs day spread (daily, isolates session anomaly from beta) ----
def night_day_spread():
    d = load("1d")
    d["overnight"] = d["open"].shift(-1) / d["close"] - 1
    d["intraday"] = d["close"] / d["open"] - 1
    d["spread"] = d["overnight"] - d["intraday"].shift(-1)  # night(t->t+1 open) minus that day t+1 daysession
    SPLIT = pd.Timestamp("2022-01-01")
    print("\n===== VN30F1M night-minus-day spread (market-neutral session anomaly) =====")
    for lbl, sub in [("IS<2022", d[d.dt < SPLIT]), ("OOS>=2022", d[d.dt >= SPLIT])]:
        for col in ["overnight", "intraday"]:
            line, _ = sub_perf(sub[col].values, f"  {col} {lbl}")
            print(line)


if __name__ == "__main__":
    night_day_spread()
    slot_profile()
    morning_bleed()
