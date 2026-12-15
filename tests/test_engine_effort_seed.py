"""Engine seeds the effort aux-frame from feed.effort() in lockstep with candles.

Proves the last footprint wiring join: a feed that carries effort populates ctx.features()
bar-by-bar (NaN where a bar has no effort), and a feed WITHOUT effort() is untouched
(OHLCV-only, backward-compatible).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import Engine, _effort_row
from hlbot.core.strategy import Strategy
from hlbot.core.types import EFFORT_COLUMNS, Candle, GuardianVerdict, Side, Signal

STEP = 60_000


def _candles(n, symbol="BTC"):
    return [Candle(symbol, i * STEP, "1m", 100.0, 101.0, 99.0, 100.0, 1000.0) for i in range(n)]


def _effort_df(n, *, nan_bar=None):
    rows = {"ts": [i * STEP for i in range(n)]}
    for col in EFFORT_COLUMNS:
        rows[col] = [float(i) for i in range(n)]
    df = pd.DataFrame(rows)
    if nan_bar is not None:
        for col in EFFORT_COLUMNS:
            df.loc[nan_bar, col] = np.nan
    return df


class _FeedEffort:
    def __init__(self, candles, eff_df):
        self._c, self._e = candles, eff_df

    def stream(self):
        return iter(self._c)

    def effort(self, symbol):
        return self._e


class _FeedPlain:
    def __init__(self, candles):
        self._c = candles

    def stream(self):
        return iter(self._c)


class _SpyStrategy(Strategy):
    name = "spy"

    def __init__(self):
        self.last_features = None

    @property
    def warmup(self):
        return 0

    def on_bar(self, candle, ctx):
        self.last_features = ctx.features(candle.symbol)   # snapshot the effort view this bar
        return Signal(Side.FLAT)


class _NullRisk:
    def evaluate(self, signal, ctx):
        return []


class _NullGuardian:
    halted = False

    def evaluate(self, snapshot):
        return GuardianVerdict(0.0, False, ())


def _engine(feed, strategy):
    return Engine(strategy=strategy, risk=_NullRisk(), broker=SimBroker(starting_equity=10_000.0),
                  guardian=_NullGuardian(), feed=feed, session_id="s", timeframe="1m")


def test_engine_seeds_effort_lockstep_with_candles():
    n = 5
    feed = _FeedEffort(_candles(n), _effort_df(n, nan_bar=2))   # bar 2 has NaN effort
    spy = _SpyStrategy()
    _engine(feed, spy).run()
    f = spy.last_features
    assert len(f) == n                                         # 1:1 with history
    assert list(f["cvd"])[:2] == [0.0, 1.0]
    assert np.isnan(f["cvd"].iloc[2])                          # NaN bar preserved, not fabricated
    assert list(f["cvd"])[3:] == [3.0, 4.0]


def test_engine_without_effort_feed_is_ohlcv_only():
    spy = _SpyStrategy()
    _engine(_FeedPlain(_candles(4)), spy).run()
    f = spy.last_features
    assert len(f) == 4 and f["cvd"].isna().all()              # degrade to all-NaN (backward-compat)


def test_effort_row_none_when_feed_has_no_effort():
    assert _effort_row(_FeedPlain(_candles(1)), {}, _candles(1)[0]) is None


class _FeedNoneEffort:
    """A feed whose effort frame carries Python ``None`` (pre-2021 OI absent), object dtype."""
    def __init__(self, candles):
        self._c = candles

    def stream(self):
        return iter(self._c)

    def effort(self, symbol):
        rows = {"ts": [c.ts for c in self._c]}
        for col in EFFORT_COLUMNS:
            rows[col] = [1.0 for _ in self._c]
        rows["oi"] = [None for _ in self._c]        # OI predates its history -> None, not NaN
        return pd.DataFrame(rows)


def test_effort_lut_coerces_none_to_nan_no_crash():
    # real 2020 case: OI column is None (absent history) -> must coerce to NaN, never crash.
    from hlbot.core.engine import _build_effort_lut
    feed = _FeedNoneEffort(_candles(3))
    lut = _build_effort_lut(feed, "BTC")
    assert np.isnan(lut[0]["oi"])                    # None -> NaN (absent term, renormalized later)
    assert lut[0]["cvd"] == 1.0


def test_engine_run_with_none_oi_effort_does_not_crash():
    spy = _SpyStrategy()
    _engine(_FeedNoneEffort(_candles(4)), spy).run()  # would TypeError on float(None) before fix
    f = spy.last_features
    assert f["oi"].isna().all() and list(f["cvd"]) == [1.0, 1.0, 1.0, 1.0]
