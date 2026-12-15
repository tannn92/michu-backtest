"""R2 — halving-phase sizing prior on the SMA200 franchise. See PREREG.txt (frozen).

Books: BTC+ETH 50/50 (primary), ETH-only, majors-5 EW, BTC-only (coverage aux).
Cells: [18,24)mo -> 0.5x (primary), -> 0.0x (robustness). Everything else 1.0x.
Output: per-cycle tables base vs prior, PASS scoring, next-binding arithmetic.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore

COST = 6.5e-4
MONTH_D = 30.4375
HALVINGS = pd.to_datetime(["2012-11-28", "2016-07-09", "2020-05-11", "2024-04-19"])
CYCLES = {
    "C2016": ("2016-07-09", "2020-05-11"),
    "C2020": ("2020-05-11", "2024-04-19"),
    "C2024p": ("2024-04-19", "2026-08-25"),
}
SCRATCH = "research/opus5-sweep-2026-08/funding-throttle/scratch"


def btc_yahoo() -> pd.Series:
    d = json.load(open("research/opus5-sweep-2026-08/graveyard-regime-review/btc_yahoo.json"))
    r = d["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"],
                  index=pd.to_datetime(r["timestamp"], unit="s").normalize())
    return s[~s.index.duplicated(keep="last")].sort_index()


def binance_close(sym: str) -> pd.Series:
    df = ParquetStore("data_store").read("binance", sym, "1d")
    s = pd.Series(df["close"].values, index=pd.DatetimeIndex(pd.to_datetime(df["ts"], unit="ms")).normalize())
    return s[~s.index.duplicated(keep="last")].sort_index()


def load_close(sym: str) -> pd.Series:
    if sym == "BTC":
        y = btc_yahoo()
        b = binance_close("BTC")
        # cross-check overlap, then prefer binance where present (venue-consistent)
        both = pd.concat([y, b], axis=1, keys=["y", "b"]).dropna()
        corr = both["y"].pct_change().corr(both["b"].pct_change())
        print(f"[data] BTC yahoo-vs-binance daily-return corr on overlap: {corr:.4f} (n={len(both)})")
        s = pd.concat([y[y.index < b.index[0]], b])
        return s.sort_index()
    return binance_close(sym)


def load_funding(sym: str) -> pd.Series:
    """Daily funding rate sum (fraction). 0 where no data (disclosed)."""
    try:
        f = pd.read_parquet(f"{SCRATCH}/funding_{sym}USDT.parquet")
        idx = pd.to_datetime(f["ts"], unit="ms").dt.normalize()
        return f.groupby(idx)["rate"].sum()
    except Exception:
        return pd.Series(dtype=float)


def phase_mult(dates: pd.DatetimeIndex, band_mult: float) -> pd.Series:
    """Multiplier by months-since-last-halving; [18,24) -> band_mult, else 1.0."""
    out = np.ones(len(dates))
    for i, d in enumerate(dates):
        past = HALVINGS[HALVINGS <= d]
        if len(past) == 0:
            continue
        months = (d - past[-1]).days / MONTH_D
        if 18 <= months < 24:
            out[i] = band_mult
    return pd.Series(out, index=dates)


def book_returns(symbols: list[str], band_mult: float) -> pd.Series:
    """Daily net portfolio returns, equal weight across symbols (renormalized to
    the symbols with data on each date)."""
    legs, avail = [], []
    for sym in symbols:
        c = load_close(sym)
        sma = c.rolling(200).mean()
        sig = (c > sma).astype(float)
        mult = phase_mult(c.index, band_mult)
        pos = (sig * mult).shift(1).fillna(0.0)          # act next bar
        ret = c.pct_change().fillna(0.0)
        fund = load_funding(sym).reindex(c.index).fillna(0.0)
        flips = pos.diff().abs().fillna(0.0)
        pnl = pos * ret - pos * fund - flips * COST
        pnl[sma.shift(1).isna()] = np.nan                 # warmup = no book yet
        legs.append(pnl)
        avail.append(sma.shift(1).notna().astype(float))
    P = pd.concat(legs, axis=1)
    A = pd.concat(avail, axis=1).reindex(P.index).fillna(0.0)
    n = A.sum(axis=1)
    port = P.fillna(0.0).mul(A.values).sum(axis=1) / n.replace(0, np.nan)
    return port.dropna()


def cycle_stats(r: pd.Series, a: str, b: str) -> dict:
    x = r.loc[a:b]
    if len(x) < 30:
        return {}
    eq = (1 + x).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    yrs = len(x) / 365.0
    cagr = float(eq.iloc[-1] ** (1 / yrs) - 1)
    sh = float(x.mean() / x.std() * np.sqrt(365)) if x.std() > 0 else 0.0
    return {"n": len(x), "sharpe": sh, "maxdd": dd, "ret": float(eq.iloc[-1] - 1),
            "mar": cagr / abs(dd) if dd < 0 else np.nan}


def main() -> None:
    books = {"BTC+ETH 50/50 (PRIMARY)": ["BTC", "ETH"], "ETH-only": ["ETH"],
             "majors-5 EW": ["BTC", "ETH", "SOL", "BNB", "XRP"], "BTC-only (aux)": ["BTC"]}
    for bname, syms in books.items():
        base = book_returns(syms, 1.0)
        for cell, bm in (("prior 0.5x", 0.5), ("prior 0.0x", 0.0)):
            pri = book_returns(syms, bm)
            print(f"\n=== {bname} · {cell} ===")
            print(f"{'cycle':8s} {'base Sh':>8s} {'prior Sh':>9s} {'base DD':>8s} "
                  f"{'prior DD':>9s} {'base ret':>9s} {'prior ret':>10s} {'bMAR':>6s} {'pMAR':>6s}")
            for cname, (a, b) in CYCLES.items():
                s0, s1 = cycle_stats(base, a, b), cycle_stats(pri, a, b)
                if not s0 or not s1:
                    print(f"{cname:8s}  -- insufficient data --")
                    continue
                print(f"{cname:8s} {s0['sharpe']:8.2f} {s1['sharpe']:9.2f} "
                      f"{s0['maxdd']:8.1%} {s1['maxdd']:9.1%} {s0['ret']:9.1%} "
                      f"{s1['ret']:10.1%} {s0['mar']:6.2f} {s1['mar']:6.2f}")

    # next-binding arithmetic
    now = pd.Timestamp("2026-08-26")
    last = HALVINGS[HALVINGS <= now][-1]
    months_now = (now - last).days / MONTH_D
    print(f"\n[now] months since 2024 halving: {months_now:.1f} -> multiplier 1.0 (band already passed:"
          f" {last + pd.Timedelta(days=18 * MONTH_D):%Y-%m-%d} .. {last + pd.Timedelta(days=24 * MONTH_D):%Y-%m-%d})")
    nxt = pd.Timestamp("2028-04-15")  # ~next halving (block-time estimate)
    print(f"[next binding] ~{nxt + pd.Timedelta(days=18 * MONTH_D):%Y-%m-%d} .. "
          f"{nxt + pd.Timedelta(days=24 * MONTH_D):%Y-%m-%d} (18-24mo after ~2028-04 halving)")


if __name__ == "__main__":
    main()
