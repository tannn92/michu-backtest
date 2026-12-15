"""On-chain research harness. Self-contained; reuses strategy-fable/lib.py
only for the price-candle loader. All rules per PREREG.md (frozen first).
"""
import glob
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/strategy-fable")
import lib  # noqa: E402  (price loader only)

BASE = "./data_store"

TAKER_COST = 0.00045 + 0.0001   # per side, main case
MAKER_COST = 0.00015            # sensitivity

ONCHAIN_METRICS = [
    "stablecoin_supply_usd", "dex_volume_usd", "tvl_total_usd",
    "btc_active_addresses", "btc_tx_count", "btc_hash_rate",
]


# ---------------------------------------------------------------- loaders
def load_onchain(metric: str) -> pd.Series:
    files = sorted(glob.glob(f"{BASE}/onchain/{metric}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="ms", utc=True).dt.normalize()
    s = df.set_index("date")["value"].astype(float)
    return s[~s.index.duplicated(keep="last")]


def load_funding_daily(sym: str) -> pd.Series:
    files = sorted(glob.glob(f"{BASE}/funding/hyperliquid/{sym}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("ts").sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="ms", utc=True).dt.normalize()
    return df.groupby("date")["rate"].sum()


def build_frame(sym: str, lag: int = 1) -> pd.DataFrame:
    """Daily frame indexed by UTC date. Price close/ret + on-chain cols
    lagged per PREREG: value dated D usable at close of D+lag → join then
    shift(lag). Funding daily sum kept UNlagged in 'fund_day' (it is a cost
    applied contemporaneously with the held day) plus lagged 'fund_sig' for
    signal use."""
    px = lib.load_candles(sym, "1d")
    px.index = px.index.normalize()
    f = pd.DataFrame(index=px.index)
    f["close"] = px["close"]
    f["ret"] = f["close"].pct_change()
    for m in ONCHAIN_METRICS:
        f[m] = load_onchain(m).reindex(f.index).shift(lag)
    fd = load_funding_daily(sym).reindex(f.index)
    f["fund_day"] = fd.fillna(0.0)          # cost leg, same-day
    f["fund_sig"] = fd.shift(lag)           # signal leg, lagged
    return f


# ---------------------------------------------------------------- helpers
def med7(s: pd.Series) -> pd.Series:
    return s.rolling(7, min_periods=7).median()


def zscore(s: pd.Series, n: int) -> pd.Series:
    return (s - s.rolling(n).mean()) / s.rolling(n).std()


# ---------------------------------------------------------------- backtest
def bt(f: pd.DataFrame, w: pd.Series, cost: float = TAKER_COST,
       use_funding: bool = True, cheat: bool = False) -> pd.DataFrame:
    """w_t (0/1) decided at close t applied to r_{t+1}. cheat=True applies
    w_t to r_t (look-ahead probe). Returns df with net/gross daily returns."""
    w = w.reindex(f.index).fillna(0.0).astype(float)
    r_fwd = f["ret"].shift(-1) if not cheat else f["ret"]
    fund_fwd = f["fund_day"].shift(-1) if not cheat else f["fund_day"]
    gross = w * r_fwd
    turn = w.diff().abs().fillna(0.0)
    net = gross - turn * cost - (w * fund_fwd if use_funding else 0.0)
    out = pd.DataFrame({"w": w, "gross": gross, "net": net, "turn": turn})
    return out.dropna(subset=["gross"])


def seg(bt_df: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    return bt_df[(bt_df.index >= pd.Timestamp(a, tz="UTC")) &
                 (bt_df.index < pd.Timestamp(b, tz="UTC"))]


def stats(bt_df: pd.DataFrame) -> dict:
    n = bt_df["net"]
    if len(n) < 30 or n.std() == 0:
        return dict(sr=np.nan, tot=np.nan, dd=np.nan, days=len(n),
                    tim=np.nan, nsw=0)
    sr = n.mean() / n.std() * np.sqrt(365)
    eq = (1 + n).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return dict(sr=float(sr), tot=float(eq.iloc[-1] - 1), dd=float(dd),
                days=len(n), tim=float(bt_df["w"].mean()),
                nsw=int((bt_df["turn"] > 0).sum()))


# ------------------------------------------------- drift-matched benchmark
def drift_pct(bt_df: pd.DataFrame, n_draws: int = 1000, seed: int = 0) -> float:
    """Circular-shift benchmark: preserves spell structure & time-in-market
    exactly; compares strategy mean GROSS daily return vs 1000 shifted
    versions. Returns percentile of strategy among random."""
    w = bt_df["w"].values
    r = (bt_df["gross"] / bt_df["w"].replace(0, np.nan)).fillna(0.0).values
    # reconstruct raw fwd returns: gross = w*r_fwd → where w=0 we lost r; rebuild:
    # safer: recompute from gross where w==1 and fill others from diff — instead
    # caller passes full frame; keep simple: use stored _rfwd if present.
    if "_rfwd" in bt_df:
        r = bt_df["_rfwd"].values
    if w.sum() == 0 or w.sum() == len(w):
        return np.nan
    rng = np.random.default_rng(seed)
    strat = np.nanmean(np.where(w > 0, r, 0.0))
    n = len(w)
    ms = np.empty(n_draws)
    for k in range(n_draws):
        off = rng.integers(1, n)
        ws = np.roll(w, off)
        ms[k] = np.nanmean(np.where(ws > 0, r, 0.0))
    return float((strat > ms).mean() * 100)


def with_rfwd(bt_df: pd.DataFrame, f: pd.DataFrame, cheat: bool = False):
    r = (f["ret"].shift(-1) if not cheat else f["ret"]).reindex(bt_df.index)
    out = bt_df.copy()
    out["_rfwd"] = r
    return out


# ------------------------------------------------- incremental over price
def nw_alpha(y: pd.Series, x: pd.Series, lags: int = 5):
    """OLS y = a + b x with Newey-West t-stat on a. Returns (ann_alpha, t)."""
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 60:
        return np.nan, np.nan
    yy, xx = d.iloc[:, 0].values, d.iloc[:, 1].values
    X = np.column_stack([np.ones(len(xx)), xx])
    beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
    e = yy - X @ beta
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        wgt = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += wgt * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    t = beta[0] / np.sqrt(V[0, 0])
    return float(beta[0] * 365), float(t)


def blend_sr(a: pd.Series, b: pd.Series) -> float:
    d = pd.concat([a, b], axis=1).dropna()
    m = 0.5 * d.iloc[:, 0] + 0.5 * d.iloc[:, 1]
    return float(m.mean() / m.std() * np.sqrt(365)) if m.std() > 0 else np.nan


# ---------------------------------------------------------------- baselines
def baseline_w(f: pd.DataFrame, kind: str) -> pd.Series:
    if kind == "B0":
        return pd.Series(1.0, index=f.index)
    if kind == "B1":
        return (f["close"] > f["close"].rolling(200).mean()).astype(float)
    if kind == "B2":
        return (f["close"] > f["close"].shift(90)).astype(float)
    raise ValueError(kind)
