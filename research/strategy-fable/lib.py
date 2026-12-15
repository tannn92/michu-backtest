"""Strategy-fable research library. Independent — no hlbot imports.

Data loaders, indicators, honest maker fill model, trade simulator,
drift-matched random-entry benchmark, metrics.
"""
import glob
import os

import numpy as np
import pandas as pd

BASE = "./data_store"

# fees (fractions)
MAKER_FEE = 0.00015          # 1.5 bps/side crypto
MAKER_REBATE = -0.00005      # -0.5 bps variant
TAKER_FEE = 0.00045          # market-style exits
TAKER_SLIP = 0.0001          # 1 bp slippage on market exits
VN_FEE = 0.0015              # per side
VN_SELL_TAX = 0.001


# ---------------------------------------------------------------- data
def load_candles(sym: str, tf: str) -> pd.DataFrame:
    """BTC/ETH binance candles. Returns df with dt index, cols o/h/l/c/v."""
    files = sorted(glob.glob(f"{BASE}/binance/{sym}/{tf}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df.set_index("dt")[["ts", "open", "high", "low", "close", "volume"]]


def load_vn(sym: str, tf: str = "1d") -> pd.DataFrame:
    files = sorted(glob.glob(f"{BASE}/stock_vn/{sym}/{tf}/*.parquet"))
    if not files:
        return pd.DataFrame()
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    return df.set_index("dt")[["ts", "open", "high", "low", "close", "volume"]]


def load_funding(sym: str, src: str = "binance") -> pd.Series:
    """Funding rate series (fraction per event). Index=dt."""
    name = sym + "USDT" if src == "binance" else sym
    files = sorted(glob.glob(f"{BASE}/funding/{src}/{name}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts")
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df.set_index("dt")["rate"]


VN_SYMS = [s for s in os.listdir(f"{BASE}/stock_vn") if not s.startswith(".")]


# ---------------------------------------------------------------- indicators
def sma(s, n):
    return s.rolling(n).mean()


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def atr(df, n=14):
    pc = df["close"].shift()
    tr = pd.concat(
        [df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def zscore(s, n):
    return (s - s.rolling(n).mean()) / s.rolling(n).std()


def realized_vol(close, n, ann_factor):
    r = np.log(close / close.shift())
    return r.rolling(n).std() * np.sqrt(ann_factor)


# ---------------------------------------------------------------- fill model
def sim_limit_trades(
    df,
    orders,
    hold_bars,
    pen_frac_atr=0.25,
    atr_n=14,
    ttl_bars=None,
    target_atr=None,
    stop_atr=None,
    maker_fee=MAKER_FEE,
    conservative=True,
):
    """Honest maker limit simulation.

    orders: list of (bar_idx i, direction +1/-1, limit_price L).
      Order placed AFTER bar i closes; active bars i+1 .. i+ttl.
    Fill rule (buy): OPTIMISTIC low_j <= L ; CONSERVATIVE low_j <= L - pen
      where pen = pen_frac_atr * ATR(atr_n) at decision bar. Fill px = L.
    Exit: if target_atr set → maker limit target (same fill rule, symmetric);
      stop_atr → taker stop; else time exit at close of entry+hold_bars (taker).
    Returns DataFrame of trades with gross/net returns (fractions).
    """
    o = df["open"].values
    h = df["high"].values
    l = df["low"].values
    c = df["close"].values
    a = atr(df, atr_n).values
    n = len(df)
    ttl = ttl_bars if ttl_bars is not None else hold_bars
    rows = []
    for (i, d, L) in orders:
        if i + 1 >= n or not np.isfinite(a[i]) or a[i] <= 0:
            continue
        pen = pen_frac_atr * a[i] if conservative else 0.0
        fill_j = -1
        for j in range(i + 1, min(i + 1 + ttl, n)):
            if d > 0 and l[j] <= L - pen:
                fill_j = j
                break
            if d < 0 and h[j] >= L + pen:
                fill_j = j
                break
        if fill_j < 0:
            continue
        ep = L
        # exit
        tgt = ep + d * target_atr * a[i] if target_atr else None
        stp = ep - d * stop_atr * a[i] if stop_atr else None
        xj, xp, x_maker = None, None, False
        last = min(fill_j + hold_bars, n - 1)
        for j in range(fill_j, last + 1):
            # same-bar exits only after entry bar for target (conservative: skip entry bar)
            if stp is not None and j > fill_j:
                if (d > 0 and l[j] <= stp) or (d < 0 and h[j] >= stp):
                    xj, xp, x_maker = j, stp, False
                    break
            if tgt is not None and j > fill_j:
                hit = (d > 0 and h[j] >= tgt + pen) or (d < 0 and l[j] <= tgt - pen)
                if hit:
                    xj, xp, x_maker = j, tgt, True
                    break
        if xj is None:
            xj, xp, x_maker = last, c[last], False
        gross = d * (xp - ep) / ep
        fee = maker_fee + (maker_fee if x_maker else TAKER_FEE + TAKER_SLIP)
        rows.append(
            dict(i=i, fill_j=fill_j, exit_j=xj, dir=d, entry=ep, exit=xp,
                 gross=gross, net=gross - fee, dur=xj - fill_j, maker_exit=x_maker)
        )
    return pd.DataFrame(rows)


def close_to_close_trades(df, entries, hold_bars, dirs=None, fee_rt=2 * MAKER_FEE):
    """Simple close→close trades (used for signal-info tests & benchmarks).
    entries: bar indices (decision at close i, enter close i, exit close i+hold)."""
    c = df["close"].values
    n = len(df)
    rows = []
    for k, i in enumerate(entries):
        d = 1 if dirs is None else dirs[k]
        j = i + hold_bars
        if j >= n:
            continue
        gross = d * (c[j] - c[i]) / c[i]
        rows.append(dict(i=i, exit_j=j, dir=d, gross=gross, net=gross - fee_rt))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- benchmark
def drift_benchmark(df, trades, n_draws=1000, seed=0, fee_rt=0.0):
    """Random entries matched on direction & duration, same period.
    Returns (pctile of strategy mean gross among random means, random mean dist)."""
    if len(trades) == 0:
        return np.nan, np.array([])
    rng = np.random.default_rng(seed)
    c = df["close"].values
    n = len(df)
    lo = int(trades["i"].min())
    hi = int(trades["i"].max())
    durs = trades["dur"].values if "dur" in trades else (trades["exit_j"] - trades["i"]).values
    durs = np.maximum(durs, 1)
    dirs = trades["dir"].values
    strat_mean = trades["gross"].mean()
    means = []
    for _ in range(n_draws):
        tot = 0.0
        m = 0
        for d, dur in zip(dirs, durs):
            i = rng.integers(lo, hi + 1)
            j = min(i + int(dur), n - 1)
            if j <= i:
                continue
            tot += d * (c[j] - c[i]) / c[i]
            m += 1
        means.append(tot / max(m, 1))
    means = np.array(means)
    pct = float((strat_mean > means).mean() * 100)
    return pct, means


# ---------------------------------------------------------------- metrics
def summarize(trades, label="", bars_per_year=None, dur_col="dur"):
    if len(trades) == 0:
        return f"{label}: NO TRADES"
    t = trades
    wr = (t["net"] > 0).mean()
    g, nn = t["gross"], t["net"]
    sr = nn.mean() / nn.std() * np.sqrt(len(nn)) if nn.std() > 0 else np.nan
    eq = (1 + nn).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return (f"{label}: n={len(t)} gross={g.mean()*1e4:.1f}bps net={nn.mean()*1e4:.1f}bps "
            f"tot_net={(eq.iloc[-1]-1)*100:.1f}% win={wr*100:.0f}% tSR={sr:.2f} maxDD={dd*100:.1f}%")


def split_is_oos(df, ts_split="2024-07-01"):
    cut = pd.Timestamp(ts_split, tz="UTC")
    return df[df.index < cut], df[df.index >= cut]


def funding_pnl(fund: pd.Series, df: pd.DataFrame, fill_j: int, exit_j: int, d: int):
    """Sum funding paid/received while holding between bar fill_j and exit_j.
    Long pays positive funding: pnl = -d * sum(rates in window)."""
    t0 = df.index[fill_j]
    t1 = df.index[exit_j]
    w = fund[(fund.index > t0) & (fund.index <= t1)]
    return -d * w.sum()
