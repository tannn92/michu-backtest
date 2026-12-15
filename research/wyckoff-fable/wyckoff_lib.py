"""
Clean-room Wyckoff methodology implementation & backtest.

Written from scratch after reading:
  - Ruben Villahermosa, "The Wyckoff Methodology in Depth" (2nd ed.)
  - Ruben Villahermosa, "Wyckoff 2.0: Structures, Volume Profile and Order Flow"

No code reused from any existing repo module. OHLCV only.

Implemented setups (the book's "primary positions"):
  ACCUMULATION (long):
    - Phase C Spring (bearish false breakout of range support + recovery),
      immediate entry if penetration volume is low ("Spring #3"),
      otherwise entry on the low-volume Spring Test.
    - Phase D breakout confirmation: SOS bar breaking the Creek, then
      Back-Up to the Edge of the Creek (BUEC) holding above it.
  DISTRIBUTION (short): exact mirror (BC, AR, UTAD (+test), SOW + LPSY).

Structural sequence enforced (no look-ahead; decisions use bars <= t,
executions at bar t+1 open):
  prior trend (>= TREND_MIN_ATR ATRs over TREND_LB bars)
  -> stopping action / climax (new trend extreme + climactic volume or range)
  -> AR (automatic rally/reaction >= AR_ATR ATRs) => range boundaries
  -> Phase B (>= PHASEB_MIN bars inside range)
  -> Phase C false breakout, or Phase D breakout+retest.
"""

import glob
import os

import numpy as np
import pandas as pd

DATA_BASE = "./data_store"


# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------

def load_symbol(kind: str, symbol: str, tf: str) -> pd.DataFrame:
    """Load and concatenate monthly parquet partitions. kind: 'binance'|'stock'."""
    files = sorted(glob.glob(os.path.join(DATA_BASE, kind, symbol, tf, "*.parquet")))
    if not files:
        raise FileNotFoundError(f"no data for {kind}/{symbol}/{tf}")
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)
    # Drop empty/fake candles (zero volume AND zero range) sometimes present
    # at the start of an instrument's history.
    fake = (df["volume"] <= 0) & (df["high"] == df["low"])
    df = df[~fake].reset_index(drop=True)
    df["dt"] = pd.to_datetime(df["ts"], unit="ms")  # UTC, tz-naive
    return df


def resample_ohlcv(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Resample e.g. 1h -> 4h."""
    g = df.set_index("dt").resample(rule, label="left", closed="left")
    out = pd.DataFrame({
        "open": g["open"].first(),
        "high": g["high"].max(),
        "low": g["low"].min(),
        "close": g["close"].last(),
        "volume": g["volume"].sum(),
    }).dropna().reset_index()
    out["ts"] = out["dt"].astype("int64") // 10**6
    return out


# ----------------------------------------------------------------------------
# Indicators
# ----------------------------------------------------------------------------

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    prev_close = df["close"].shift(1)
    tr = np.maximum(df["high"] - df["low"],
                    np.maximum((df["high"] - prev_close).abs(),
                               (df["low"] - prev_close).abs()))
    df["atr"] = tr.rolling(14, min_periods=14).mean()
    df["vol_ma"] = df["volume"].rolling(20, min_periods=20).mean()
    return df


# ----------------------------------------------------------------------------
# Parameters (fixed a priori from the book's qualitative descriptions;
# NOT optimised on results)
# ----------------------------------------------------------------------------

P = dict(
    TREND_LB=40,          # bars to measure the prior trend ("prolonged move")
    TREND_MIN_ATR=4.0,    # net move in ATR units to qualify as a trend
    CLIMAX_VOL=1.5,       # climax bar volume >= 1.5 x vol_ma  (or ...)
    CLIMAX_RANGE=1.5,     # ... bar range >= 1.5 x ATR, at a new trend extreme
    AR_ATR=2.0,           # automatic rally/reaction size (ATR units)
    AR_WIN=15,            # bars allowed for the AR to appear after climax
    PHASEB_MIN=15,        # min bars of cause before Phase C is admissible
    RANGE_MAX_AGE=150,    # stale range abandoned
    PEN_MAX_ATR=3.0,      # max false-breakout penetration (terminal shakeout)
    REC_WIN=3,            # bars allowed to recover back inside the range
    TEST_WIN=15,          # bars allowed for the Spring/UTAD test
    TEST_VOL=0.7,         # test volume must be <= 0.7 x spring volume
    TEST_NEAR_ATR=1.0,    # test must come back within 1 ATR of the level
    BREAK_ATR=0.25,       # close beyond boundary by 0.25 ATR = breakout event
    SOS_BODY=0.5,         # SOS/SOW bar body >= 0.5 ATR
    SOS_VOL=1.2,          # SOS/SOW bar volume >= 1.2 x vol_ma
    BUEC_WIN=20,          # bars allowed for the back-up/retest
    BUEC_HOLD_ATR=0.5,    # retest may dip up to 0.5 ATR back inside
    BUEC_FAIL_ATR=1.0,    # close 1 ATR back inside the range = failed breakout
    RUNAWAY_ATR=2.5,      # price escaping without retest -> opportunity missed
    FAIL_ATR=2.5,         # close beyond opposite boundary = structure failed
    STOP_PAD_ATR=0.25,    # stop buffer beyond the Spring/UTAD extreme
    MAX_HOLD=60,          # time stop (bars)
    MAX_SPRINGS=2,        # false-breakout attempts allowed per range
    USE_VOL=True,         # apply the book's volume/effort filters
)


# ----------------------------------------------------------------------------
# Signal objects
# ----------------------------------------------------------------------------

class Signal:
    __slots__ = ("i", "side", "setup", "stop", "tp1", "tp2", "info")

    def __init__(self, i, side, setup, stop, tp1, tp2, info=None):
        self.i = i          # index of the signal bar (entry at i+1 open)
        self.side = side    # +1 long, -1 short
        self.setup = setup  # 'spring', 'spring_test', 'buec', 'utad', 'utad_test', 'lpsy'
        self.stop = stop
        self.tp1 = tp1
        self.tp2 = tp2
        self.info = info or {}


# ----------------------------------------------------------------------------
# Wyckoff structure detector (state machine, one direction at a time
# but accumulation and distribution scanners run in parallel)
# ----------------------------------------------------------------------------

def detect_signals(df: pd.DataFrame, p=P) -> list:
    """Run both accumulation (long) and distribution (short) scanners."""
    sigs = []
    sigs += _scan(df, +1, p)
    sigs += _scan(df, -1, p)
    sigs.sort(key=lambda s: s.i)
    return sigs


def _scan(df: pd.DataFrame, direction: int, p) -> list:
    """direction=+1: look for accumulation after downtrends (longs).
       direction=-1: look for distribution after uptrends (shorts).

    Implementation is written for the long case; the short case mirrors by
    sign-flipping prices via helper lambdas.
    """
    o = df["open"].values
    h = df["high"].values
    l = df["low"].values
    c = df["close"].values
    v = df["volume"].values
    atr = df["atr"].values
    vma = df["vol_ma"].values
    n = len(df)

    # For direction=-1 mirror: "low" of the mirrored world is -high, etc.
    if direction == +1:
        lo, hi = l, h
    else:
        lo, hi = -h, -l
    cc = c * direction
    oo = o * direction

    sigs = []
    state = "SCAN"
    sc_i = sc_ext = None          # climax bar / extreme price (mirrored units)
    support = resistance = None   # mirrored units: support < resistance
    range_start = None
    springs_used = 0
    spring_low = spring_vol = spring_rec_i = None
    pen_i = None
    creek = None
    jac_i = None
    had_spring = False
    range_vol0 = None             # volume level at range start (effort law)

    def emit(i, setup, stop_m, tp1_m, tp2_m, info=None):
        # convert mirrored levels back to real prices
        if direction == +1:
            sigs.append(Signal(i, +1, setup, stop_m, tp1_m, tp2_m, info))
        else:
            sigs.append(Signal(i, -1, setup, -stop_m, -tp1_m, -tp2_m, info))

    i = p["TREND_LB"] + 20
    while i < n - 1:
        a = atr[i]
        if not np.isfinite(a) or a <= 0 or not np.isfinite(vma[i]):
            i += 1
            continue

        if state == "SCAN":
            # prior downtrend (mirrored) of sufficient extent
            trend = (cc[i] - cc[i - p["TREND_LB"]]) / a
            new_ext = lo[i] <= np.min(lo[i - p["TREND_LB"]:i + 1])
            climactic = (v[i] >= p["CLIMAX_VOL"] * vma[i]) or \
                        ((h[i] - l[i]) >= p["CLIMAX_RANGE"] * a)
            if not p["USE_VOL"]:
                climactic = new_ext
            if trend <= -p["TREND_MIN_ATR"] and new_ext and climactic:
                state = "STOPPING"
                sc_i, sc_ext = i, lo[i]

        elif state == "STOPPING":
            # update climax on new extremes; wait for the Automatic Rally
            if lo[i] < sc_ext:
                sc_i, sc_ext = i, lo[i]
            if cc[i] >= sc_ext + p["AR_ATR"] * a:
                support = sc_ext
                resistance = np.max(hi[sc_i:i + 1])
                range_start = sc_i
                springs_used = 0
                had_spring = False
                range_vol0 = vma[i]
                state = "RANGE"
            elif i - sc_i > p["AR_WIN"]:
                state = "SCAN"

        elif state == "RANGE":
            age = i - range_start
            if age > p["RANGE_MAX_AGE"]:
                state = "SCAN"
                i += 1
                continue
            # structure failure: decisive close below support
            if cc[i] < support - p["FAIL_ATR"] * a:
                state = "SCAN"
                i += 1
                continue
            # ---- Phase D: breakout through the Creek (before widening res) --
            if cc[i] > resistance + p["BREAK_ATR"] * a and age >= p["PHASEB_MIN"]:
                body = (cc[i] - oo[i])
                rng = hi[i] - lo[i]
                closes_high = (cc[i] - lo[i]) >= 0.6 * rng if rng > 0 else False
                sos_quality = (body >= p["SOS_BODY"] * a and closes_high and
                               (v[i] >= p["SOS_VOL"] * vma[i] or
                                not p["USE_VOL"]))
                if sos_quality or had_spring:
                    creek = resistance
                    jac_i = i
                    state = "BUEC_WATCH"
                    i += 1
                    continue
                # weak poke above: treat as UA/UT -> extend resistance
                resistance = max(resistance, hi[i])
                i += 1
                continue
            # expand boundaries on non-breakout pokes
            if hi[i] > resistance:
                resistance = hi[i]
            # ---- Phase C: Spring (false breakout of support) ---------------
            if lo[i] < support - 0.02 * a and age >= p["PHASEB_MIN"] and \
               springs_used < p["MAX_SPRINGS"]:
                pen = support - lo[i]
                if pen <= p["PEN_MAX_ATR"] * a:
                    pen_i = i
                    spring_low = lo[i]
                    spring_vol = v[i]
                    if cc[i] > support:
                        # same-bar recovery (hammer spring): resolve now
                        springs_used += 1
                        had_spring = True
                        height = resistance - support
                        stop = spring_low - p["STOP_PAD_ATR"] * a
                        if spring_vol <= vma[i] or not p["USE_VOL"]:
                            emit(i, "spring", stop, resistance,
                                 resistance + height, dict())
                            state = "RANGE"
                        else:
                            spring_rec_i = i
                            state = "SPRING_TEST"
                    else:
                        state = "SPRING_PEND"
                else:
                    state = "SCAN"   # too-deep break: treat as breakdown
                i += 1
                continue

        elif state == "SPRING_PEND":
            # waiting for recovery back above support
            spring_low = min(spring_low, lo[i])
            spring_vol = max(spring_vol, v[i])
            if cc[i] > support:
                rec_i = i
                springs_used += 1
                had_spring = True
                height = resistance - support
                stop = spring_low - p["STOP_PAD_ATR"] * atr[rec_i]
                if spring_vol <= vma[rec_i] or not p["USE_VOL"]:
                    # Spring #3: shortage of supply -> immediate entry
                    emit(rec_i, "spring", stop, resistance,
                         resistance + height, dict())
                    state = "RANGE"
                else:
                    spring_rec_i = rec_i
                    state = "SPRING_TEST"
            elif i - pen_i >= p["REC_WIN"]:
                # no recovery: genuine breakdown developing
                if cc[i] < support - p["FAIL_ATR"] * atr[i]:
                    state = "SCAN"
                else:
                    state = "RANGE_BELOW"   # limbo: give it a few more bars
                    pen_i = i
            # else keep waiting

        elif state == "RANGE_BELOW":
            spring_low = min(spring_low, lo[i])
            spring_vol = max(spring_vol, v[i])
            if cc[i] > support:
                # late recovery -> treat like high-volume spring needing test
                springs_used += 1
                had_spring = True
                spring_rec_i = i
                state = "SPRING_TEST"
            elif cc[i] < support - p["FAIL_ATR"] * atr[i] or i - pen_i > 5:
                state = "SCAN"

        elif state == "SPRING_TEST":
            # look for a low-volume test holding above the spring low
            a_e = atr[i]
            if lo[i] <= spring_low:                 # test failed
                state = "SCAN"
            elif cc[i] > resistance + p["BREAK_ATR"] * a_e:
                # ran away before testing -> handle as breakout (SOS)
                creek = resistance
                jac_i = i
                state = "BUEC_WATCH"
            elif (lo[i] <= support + p["TEST_NEAR_ATR"] * a_e and
                  v[i] <= p["TEST_VOL"] * spring_vol and cc[i] > support):
                height = resistance - support
                stop = spring_low - p["STOP_PAD_ATR"] * a_e
                emit(i, "spring_test", stop, resistance, resistance + height,
                     dict())
                state = "RANGE"
            elif i - spring_rec_i > p["TEST_WIN"]:
                state = "RANGE"

        elif state == "BUEC_WATCH":
            a_e = atr[i]
            height = resistance - support
            if cc[i] < creek - p["BUEC_FAIL_ATR"] * a_e:
                # failed breakout: price re-entered the range decisively
                state = "RANGE"
                resistance = max(resistance, float(np.max(hi[jac_i:i + 1])))
            elif cc[i] > creek + p["RUNAWAY_ATR"] * a_e:
                state = "SCAN"      # Phase E without us (book: let it go)
            elif (lo[i] <= creek + p["BUEC_HOLD_ATR"] * a_e and
                  cc[i] >= creek - p["BUEC_HOLD_ATR"] * a_e and
                  (v[i] <= vma[i] or not p["USE_VOL"]) and cc[i] > oo[i]):
                # back-up holding the creek on quiet volume + bullish close
                stop = creek - p["BUEC_FAIL_ATR"] * a_e
                emit(i, "buec", stop, creek + 0.5 * height, creek + height,
                     dict())
                state = "SCAN"
            elif i - jac_i > p["BUEC_WIN"]:
                state = "SCAN"

        i += 1

    # rename setups for the short side for clarity
    if direction == -1:
        ren = {"spring": "utad", "spring_test": "utad_test", "buec": "lpsy"}
        for s in sigs:
            s.setup = ren[s.setup]
    return sigs


# ----------------------------------------------------------------------------
# Backtest engine
# ----------------------------------------------------------------------------

FEE_SIDE = 0.0005      # 5 bps taker fee per side
SLIP_SIDE = 0.0005     # 5 bps slippage per side
COST_SIDE = FEE_SIDE + SLIP_SIDE


def run_backtest(df: pd.DataFrame, sigs: list, p=P, mgmt="book") -> pd.DataFrame:
    """Sequential, one position at a time. Entry at signal bar +1 open.
    mgmt="book":   50% off at TP1 then stop -> breakeven; remainder to TP2 /
                   stop / time stop (the book's active management).
    mgmt="simple": 100% exit at TP1 (the opposite end of the range /
                   minimum objective) or stop or time stop.
    Conservative intrabar rule: stop checked before target.
    Returns a trades DataFrame with gross/net returns on full notional.
    """
    o = df["open"].values
    h = df["high"].values
    l = df["low"].values
    c = df["close"].values
    dt = df["dt"].values
    n = len(df)

    trades = []
    busy_until = -1
    for s in sigs:
        ei = s.i + 1
        if ei >= n or ei <= busy_until:
            continue
        side = s.side
        epx = o[ei]
        # sanity: skip if stop already violated at entry
        if side * (epx - s.stop) <= 0:
            continue
        half_closed = False
        stop = s.stop
        legs = []  # (frac, exit_px, exit_i, reason)
        exit_done = False
        for j in range(ei, min(ei + p["MAX_HOLD"], n)):
            lo_j, hi_j = l[j], h[j]
            # stop first (conservative)
            hit_stop = lo_j <= stop if side == +1 else hi_j >= stop
            hit_tp1 = (hi_j >= s.tp1 if side == +1 else lo_j <= s.tp1)
            hit_tp2 = (hi_j >= s.tp2 if side == +1 else lo_j <= s.tp2)
            if hit_stop:
                frac = 1.0 if not half_closed else 0.5
                legs.append((frac, stop, j, "stop"))
                exit_done = True
                break
            if mgmt == "simple":
                if hit_tp1:
                    legs.append((1.0, s.tp1, j, "tp1"))
                    exit_done = True
                    break
                continue
            if not half_closed and hit_tp1:
                legs.append((0.5, s.tp1, j, "tp1"))
                half_closed = True
                stop = epx  # breakeven for the remainder
                # tp2 may hit in the same bar
            if half_closed and hit_tp2:
                legs.append((0.5, s.tp2, j, "tp2"))
                exit_done = True
                break
        if not exit_done:
            j = min(ei + p["MAX_HOLD"], n) - 1
            frac = 1.0 if not half_closed else 0.5
            legs.append((frac, c[j], j, "time"))
        last_j = legs[-1][2]
        busy_until = last_j
        gross = sum(f * side * (px / epx - 1.0) for f, px, _, _ in legs)
        net = gross - 2 * COST_SIDE      # round trip on full notional
        trades.append(dict(
            entry_i=ei, exit_i=last_j,
            entry_dt=pd.Timestamp(dt[ei]), exit_dt=pd.Timestamp(dt[last_j]),
            side=side, setup=s.setup, entry=epx, stop0=s.stop,
            tp1=s.tp1, tp2=s.tp2,
            bars_held=last_j - ei,
            reason=legs[-1][3],
            gross_ret=gross, net_ret=net,
        ))
    t = pd.DataFrame(trades)
    if len(t):
        risk = (t["entry"] - t["stop0"]).abs() / t["entry"]
        t["r_mult"] = t["gross_ret"] / risk
    return t


# ----------------------------------------------------------------------------
# Metrics
# ----------------------------------------------------------------------------

def bars_per_year(tf: str) -> float:
    return {"1d": 365.0, "1d_stock": 252.0, "4h": 6 * 365.0}[tf]


def summarize(trades: pd.DataFrame, df: pd.DataFrame, tf_key: str,
              ret_col="net_ret") -> dict:
    if trades is None or len(trades) == 0:
        return dict(n=0)
    r = trades[ret_col].values
    wins = r[r > 0]
    losses = r[r <= 0]
    pf = wins.sum() / abs(losses.sum()) if len(losses) and losses.sum() != 0 \
        else np.inf
    # equity curve: compounded sequentially, flat between trades
    eq = np.cumprod(1 + r)
    peak = np.maximum.accumulate(eq)
    mdd = float(np.max(1 - eq / peak)) if len(eq) else 0.0
    # annualized figures based on the elapsed calendar time
    t0, t1 = df["dt"].iloc[0], df["dt"].iloc[-1]
    years = max((t1 - t0).total_seconds() / (365.25 * 24 * 3600), 1e-9)
    total = float(eq[-1] - 1)
    cagr = (1 + total) ** (1 / years) - 1 if total > -1 else -1.0
    # per-trade sharpe annualized by trade frequency
    tpy = len(r) / years
    shp = float(np.mean(r) / np.std(r) * np.sqrt(tpy)) if np.std(r) > 0 else np.nan
    return dict(
        n=len(r), win_rate=float((r > 0).mean()),
        avg_ret_bps=float(np.mean(r) * 1e4),
        med_ret_bps=float(np.median(r) * 1e4),
        profit_factor=float(pf),
        expectancy_bps=float(np.mean(r) * 1e4),
        avg_R=float(trades["r_mult"].mean()),
        total_return=total, cagr=float(cagr), sharpe=shp,
        max_dd=mdd,
        avg_bars=float(trades["bars_held"].mean()),
        trades_per_year=float(tpy),
    )


def buy_hold(df: pd.DataFrame) -> dict:
    c = df["close"].values
    t0, t1 = df["dt"].iloc[0], df["dt"].iloc[-1]
    years = max((t1 - t0).total_seconds() / (365.25 * 24 * 3600), 1e-9)
    total = c[-1] / c[0] - 1
    eq = c / c[0]
    peak = np.maximum.accumulate(eq)
    mdd = float(np.max(1 - eq / peak))
    lr = np.diff(np.log(c))
    ppy = len(c) / years
    shp = float(np.mean(lr) / np.std(lr) * np.sqrt(ppy)) if np.std(lr) > 0 else np.nan
    return dict(total_return=float(total),
                cagr=float((1 + total) ** (1 / years) - 1),
                sharpe=shp, max_dd=mdd)


def random_baseline(df: pd.DataFrame, trades: pd.DataFrame, n_boot=1000,
                    seed=7) -> dict:
    """Zero-skill benchmark: for each bootstrap, sample len(trades) random
    (entry bar, duration, side) combos matching the real trades' durations
    and sides; compute mean net return. Returns the percentile of the real
    strategy mean within the bootstrap distribution."""
    if trades is None or len(trades) == 0:
        return dict()
    rng = np.random.default_rng(seed)
    o = df["open"].values
    c = df["close"].values
    n = len(df)
    durs = trades["bars_held"].values
    sides = trades["side"].values
    means = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(30, n - int(durs.max()) - 2, size=len(durs))
        rets = sides * (c[idx + durs.astype(int)] / o[idx] - 1) - 2 * COST_SIDE
        means[b] = rets.mean()
    actual = trades["net_ret"].mean()
    pct = float((means < actual).mean())
    return dict(boot_mean_bps=float(means.mean() * 1e4),
                boot_std_bps=float(means.std() * 1e4),
                actual_mean_bps=float(actual * 1e4),
                percentile=pct)
