"""
Independent price-action backtest library — built from scratch for the
priceaction-fable verification. No team code imported.

Conventions (anti-look-ahead):
- A setup function scans bars and emits Signal objects AT bar i using only
  data up to and including bar i's close.
- Entry happens no earlier than bar i+1: either at bar i+1 open ('open')
  or via a stop order at `trigger` (Brooks-style entry stop 1 tick beyond
  the signal bar) that may fill on bar i+1 .. i+entry_valid.
- Intrabar stop+target ambiguity resolved AGAINST the trade (stop first).
"""

import glob
import numpy as np
import pandas as pd
from dataclasses import dataclass, field

DATA_ROOT = "./data_store"


# ---------------------------------------------------------------- data ----
def load_symbol(kind: str, symbol: str, tf: str) -> pd.DataFrame:
    """kind: 'binance' or 'stock'. Returns df with ts(ms), o/h/l/c/v, dt."""
    files = sorted(glob.glob(f"{DATA_ROOT}/{kind}/{symbol}/{tf}/*.parquet"))
    if not files:
        raise FileNotFoundError(f"no parquet for {kind}/{symbol}/{tf}")
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    df["dt"] = pd.to_datetime(df["ts"], unit="ms")
    return df.reset_index(drop=True)


# ---------------------------------------------------------- indicators ----
def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = df["close"].shift(1)
    tr = pd.concat(
        [df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / n, adjust=False).mean()


def bar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Per-bar anatomy used by Brooks/Volman signal-bar quality rules."""
    f = pd.DataFrame(index=df.index)
    f["rng"] = (df["high"] - df["low"]).replace(0, np.nan)
    f["body"] = (df["close"] - df["open"]).abs()
    f["bull"] = df["close"] > df["open"]
    f["bear"] = df["close"] < df["open"]
    # close position within bar range: 1 = close at high, 0 = close at low
    f["cloc"] = (df["close"] - df["low"]) / f["rng"]
    f["body_frac"] = f["body"] / f["rng"]
    return f


# ------------------------------------------------------------- engine ----
@dataclass
class Signal:
    i: int              # signal-bar index (decision made at this close)
    direction: int      # +1 long, -1 short
    entry_type: str     # 'stop' (trigger beyond signal bar) or 'open'
    trigger: float      # stop-entry price (ignored for 'open')
    stop: float         # initial protective stop
    target: float       # profit target (np.nan = none, exit on max_hold/stop)
    max_hold: int       # max bars in trade after entry
    entry_valid: int = 2  # bars the entry stop stays working
    tag: str = ""


@dataclass
class Trade:
    sig_i: int
    entry_i: int
    exit_i: int
    direction: int
    entry: float
    exit: float
    reason: str
    tag: str = ""

    def gross(self) -> float:
        return self.direction * (self.exit / self.entry - 1.0)


def run_backtest(df: pd.DataFrame, signals: list, cost_bps_side: float,
                 allow_overlap: bool = False):
    """Simulate signals on df. One position at a time (unless allow_overlap).
    Returns (trades, per-trade net return array)."""
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    n = len(df)
    trades = []
    busy_until = -1
    for s in sorted(signals, key=lambda x: x.i):
        if not allow_overlap and s.i < busy_until:
            continue
        # ---- entry
        entry_i = entry_px = None
        if s.entry_type == "open":
            j = s.i + 1
            if j >= n:
                continue
            entry_i, entry_px = j, o[j]
        else:  # stop entry beyond signal bar
            for j in range(s.i + 1, min(s.i + 1 + s.entry_valid, n)):
                if s.direction > 0 and h[j] >= s.trigger:
                    entry_i, entry_px = j, max(o[j], s.trigger)
                    break
                if s.direction < 0 and l[j] <= s.trigger:
                    entry_i, entry_px = j, min(o[j], s.trigger)
                    break
            if entry_i is None:
                continue
        # ---- manage: stop first on ambiguous bars (conservative)
        exit_i = exit_px = None
        reason = "time"
        stop, target = s.stop, s.target
        last = min(entry_i + s.max_hold, n - 1)
        for j in range(entry_i, last + 1):
            if s.direction > 0:
                if l[j] <= stop:
                    exit_i, exit_px, reason = j, min(o[j], stop), "stop"
                    break
                if not np.isnan(target) and h[j] >= target:
                    exit_i, exit_px, reason = j, max(o[j], target), "target"
                    break
            else:
                if h[j] >= stop:
                    exit_i, exit_px, reason = j, max(o[j], stop), "stop"
                    break
                if not np.isnan(target) and l[j] <= target:
                    exit_i, exit_px, reason = j, min(o[j], target), "target"
                    break
        if exit_i is None:
            exit_i, exit_px = last, c[last]
        trades.append(Trade(s.i, entry_i, exit_i, s.direction,
                            entry_px, exit_px, reason, s.tag))
        busy_until = exit_i + 1
    net = np.array([t.gross() - 2 * cost_bps_side * 1e-4 for t in trades])
    return trades, net


# ------------------------------------------------------------ metrics ----
def bars_per_year(tf: str) -> float:
    return {"5m": 105120, "15m": 35040, "1h": 8760, "4h": 2190,
            "1d": 365, "1d_stock": 252}[tf]


def metrics(trades, net, df, tf, is_stock=False) -> dict:
    if len(trades) == 0:
        return dict(n=0)
    gross = np.array([t.gross() for t in trades])
    eq = np.cumprod(1 + net)
    peak = np.maximum.accumulate(eq)
    mdd = float(np.max(1 - eq / peak)) if len(eq) else 0.0
    wins, losses = net[net > 0], net[net < 0]
    pf = float(wins.sum() / -losses.sum()) if losses.sum() < 0 else np.inf
    years = (df["ts"].iloc[-1] - df["ts"].iloc[0]) / (365.25 * 86400e3)
    tpy = len(trades) / max(years, 1e-9)
    sharpe = (float(net.mean() / net.std() * np.sqrt(tpy))
              if net.std() > 0 else 0.0)
    return dict(
        n=len(trades),
        win_rate=float((net > 0).mean()),
        gross_ret=float(np.prod(1 + gross) - 1),
        net_ret=float(eq[-1] - 1),
        avg_net_bps=float(net.mean() * 1e4),
        avg_gross_bps=float(gross.mean() * 1e4),
        sharpe=sharpe,
        max_dd=mdd,
        pf=pf,
        avg_hold=float(np.mean([t.exit_i - t.entry_i for t in trades])),
    )


# ------------------------------------------- drift-matched benchmark ----
def random_entry_percentile(df, trades, net, cost_bps_side,
                            n_draws=500, seed=0) -> dict:
    """Zero-info benchmark: for each real trade keep its direction and
    holding duration (entry->exit bars) but place the entry at a RANDOM bar
    in the same df segment; exit at close after the same number of bars.
    Same round-trip cost. Returns percentile of the strategy's mean net
    per-trade within the random distribution (and of total net return)."""
    if len(trades) == 0:
        return dict(pctile_mean=np.nan)
    rng = np.random.default_rng(seed)
    o, c = df["open"].values, df["close"].values
    n = len(df)
    durs = np.array([max(t.exit_i - t.entry_i, 1) for t in trades])
    dirs = np.array([t.direction for t in trades])
    cost = 2 * cost_bps_side * 1e-4
    means = np.empty(n_draws)
    for d in range(n_draws):
        starts = rng.integers(1, n - durs - 1)
        r = dirs * (c[starts + durs] / o[starts] - 1.0) - cost
        means[d] = r.mean()
    real = net.mean()
    return dict(
        pctile_mean=float((means < real).mean() * 100),
        rand_mean_bps=float(means.mean() * 1e4),
        rand_std_bps=float(means.std() * 1e4),
    )


# ------------------------------------------------------------- splits ----
def split_df(df, boundary_iso: str):
    ms = pd.Timestamp(boundary_iso).value // 10**6
    is_df = df[df["ts"] < ms].reset_index(drop=True)
    oos_df = df[df["ts"] >= ms].reset_index(drop=True)
    return is_df, oos_df


def buy_hold(df, cost_bps_side):
    r = df["close"].iloc[-1] / df["open"].iloc[0] - 1
    return float(r - 2 * cost_bps_side * 1e-4)
