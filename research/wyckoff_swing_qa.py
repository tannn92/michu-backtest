"""QA INDEPENDENT Wyckoff-swing runner — built from the FROZEN pre-reg mechanical spec
(research/wyckoff-swing-prereg.md §S1 Spring+Test long, §S2 SOS+LPS long), NOT from PM's
wyckoff_swing_test.py. Own structure/resample/trade-sim. PRIMARY = S1+S2 LONG only
(per arbiter lock: S5/S6 off, shorts dropped). Reports per-family n / expectancy-in-R / PF /
net-return on TRAIN(2020-2023) & TEST(2023-2026). Causal: all context via prior bars,
entry = next-bar open after confirmation, forward-sim uses only post-entry bars.

Purpose NOW: build + sanity-validate MY instrument (tool-test), ready for the formal gate
on multi-coin. BTC/ETH here are quasi-OOS (per lock) — NOT a verdict.
Run: PYTHONPATH=. .venv/bin/python <this> [SYM ...]
"""
import sys, glob
import numpy as np
import pandas as pd

RANGE_LB = 60
VOL_MA = 20
ATR_N = 20
WIDTH_MAX = 0.45
TREND_MAX = 0.20
STOP_BUF = 0.5      # * ATR20
TEST_MIN, TEST_MAX = 1, 5     # spring test window
LPS_MIN, LPS_MAX = 1, 8       # sos LPS window
TAKER = 0.00045
SLIP = 0.0002


def daily(sym):
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    df = pd.concat([pd.read_parquet(f, columns=["ts", "open", "high", "low", "close", "volume"]) for f in fs])
    df = df.drop_duplicates("ts").sort_values("ts")
    df["day"] = df["ts"] // 86_400_000
    g = df.groupby("day")
    d = pd.DataFrame({
        "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
        "close": g["close"].last(), "volume": g["volume"].sum(),
    })
    d.index = pd.to_datetime(d.index * 86_400_000, unit="ms")
    return d


def indicators(d):
    h, l, c, v = d["high"], d["low"], d["close"], d["volume"]
    # prior-window context (shift(1) => exclude current bar; causal, no self-reference)
    d["RH"] = h.rolling(RANGE_LB).max().shift(1)
    d["RL"] = l.rolling(RANGE_LB).min().shift(1)
    d["mid"] = (d["RH"] + d["RL"]) / 2
    d["width"] = (d["RH"] - d["RL"]) / d["mid"]
    d["trend"] = (c.shift(1) - c.shift(1 + RANGE_LB)).abs() / c.shift(1 + RANGE_LB)
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    d["atr20"] = tr.rolling(ATR_N).mean().shift(1)
    d["vol_ma"] = v.rolling(VOL_MA).mean().shift(1)
    return d


def simulate_trade(O, H, L, C, RH_lvl, exit_lvl, entry_i, entry, stop, tgt, exit_below):
    """Walk forward from entry_i+? bar-by-bar. SL priority, then TP, then structural close-invalidation.
    entry already taken at O[entry_i]. Return R multiple (net of round-trip taker+slip)."""
    n = len(C)
    risk = entry - stop  # >0 for long
    for j in range(entry_i, n):
        # intrabar: stop first (conservative), then target
        if L[j] <= stop:
            exit_px = stop
            break
        if H[j] >= tgt:
            exit_px = tgt
            break
        if exit_below and C[j] < exit_lvl:  # structural invalidation on close
            exit_px = C[j]
            break
    else:
        exit_px = C[-1]  # open at series end -> mark to last close
    gross = (exit_px - entry)
    cost = (entry + exit_px) * (TAKER + SLIP)  # round-trip on notional (approx per unit)
    r_mult = (gross - cost) / risk if risk > 0 else 0.0
    return r_mult


def find_trades(d):
    O, H, L, C, V = (d[x].to_numpy() for x in ("open", "high", "low", "close", "volume"))
    RH, RL, WID, TR, ATR, VMA = (d[x].to_numpy() for x in ("RH", "RL", "width", "trend", "atr20", "vol_ma"))
    idx = d.index
    n = len(C)
    trades = []  # (fam, entry_date, r_mult)
    i = RANGE_LB + ATR_N + 2
    while i < n - 1:
        ctx_ok = (not np.isnan(RH[i])) and (not np.isnan(ATR[i])) and (not np.isnan(VMA[i])) \
            and WID[i] <= WIDTH_MAX and TR[i] <= TREND_MAX
        if not ctx_ok:
            i += 1
            continue
        # --- S1 Spring at bar s=i: low<RL, close>RL (false breakdown), close upper-half ---
        spring = (L[i] < RL[i]) and (C[i] > RL[i]) and ((C[i] - L[i]) / max(H[i] - L[i], 1e-12) >= 0.5)
        if spring:
            s = i
            for k in range(TEST_MIN, TEST_MAX + 1):
                t = s + k
                if t >= n - 1:
                    break
                # Test: higher low holding above spring low, on lower volume
                if L[t] > L[s] and V[t] < V[s]:
                    entry = O[t + 1]
                    stop = L[s] - STOP_BUF * ATR[s]
                    tgt = entry + (RH[s] - L[s])
                    if entry > stop:
                        r = simulate_trade(O, H, L, C, RH[s], RL[s], t + 1, entry, stop, tgt, True)
                        trades.append(("S1_spring", idx[t + 1], r))
                    break
        # --- S2 SOS at bar i: close>RH, wide spread, high vol; then LPS pullback holds>RH low vol ---
        sos = (C[i] > RH[i]) and ((H[i] - L[i]) >= 1.5 * ATR[i]) and (V[i] >= 1.5 * VMA[i])
        if sos:
            s = i
            for k in range(LPS_MIN, LPS_MAX + 1):
                t = s + k
                if t >= n - 1:
                    break
                if L[t] > RH[s] and V[t] < VMA[s]:  # LPS holds above old resistance, low vol
                    entry = O[t + 1]
                    stop = L[t] - STOP_BUF * ATR[s]
                    tgt = entry + (RH[s] - RL[s])
                    if entry > stop:
                        r = simulate_trade(O, H, L, C, RH[s], RH[s], t + 1, entry, stop, tgt, True)
                        trades.append(("S2_sos", idx[t + 1], r))
                    break
        i += 1
    return trades


def report(sym, trades):
    tr = pd.DataFrame(trades, columns=["fam", "date", "R"])
    splits = {"TRAIN": ("2020-01-01", "2023-01-01"), "TEST": ("2023-01-01", "2026-07-03")}
    print(f"\n===== {sym} Wyckoff-swing PRIMARY (S1+S2 long) — QA independent (spec-built) =====")
    for fam in ["S1_spring", "S2_sos", "POOL"]:
        sub = tr if fam == "POOL" else tr[tr.fam == fam]
        for sp, (lo, hi) in splits.items():
            m = sub[(sub.date >= lo) & (sub.date < hi)]
            n = len(m)
            if n == 0:
                print(f"  {fam:10} {sp:5} n=0")
                continue
            exp = m.R.mean()
            wins = m.R[m.R > 0].sum(); losses = -m.R[m.R < 0].sum()
            pf = wins / losses if losses > 0 else float("inf")
            wr = (m.R > 0).mean()
            print(f"  {fam:10} {sp:5} n={n:3d} expR={exp:+.3f} PF={pf:.2f} win%={wr*100:.0f} netR_sum={m.R.sum():+.1f}")


if __name__ == "__main__":
    syms = sys.argv[1:] or ["BTC", "ETH"]
    for sym in syms:
        d = indicators(daily(sym))
        report(sym, find_trades(d))
    print("\n[tool-test — BTC/ETH quasi-OOS per arbiter lock, NOT a verdict; awaiting multi-coin gate]")
