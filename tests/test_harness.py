"""Self-tests for the QA candle harness (tests/conftest.py).

Guards the test infrastructure itself: column contract, no-lookahead open
chaining, high/low bracketing, and byte-level determinism (the property the
backtest↔live parity gate ultimately rests on).
"""
from __future__ import annotations

import pandas as pd

from tests.conftest import OHLCV_COLUMNS, make_ohlcv


def test_columns_match_consensus_contract(flat_candles):
    assert list(flat_candles.columns) == OHLCV_COLUMNS
    assert OHLCV_COLUMNS == ["ts", "open", "high", "low", "close", "volume"]


def test_ts_is_monotonic_ms_open_time(uptrend_candles):
    ts = uptrend_candles["ts"]
    assert ts.is_monotonic_increasing
    # 1-minute spacing in ms
    assert (ts.diff().dropna() == 60_000).all()


def test_open_chains_to_prev_close_no_gaps(uptrend_candles):
    df = uptrend_candles
    # open[i] == close[i-1]; open[0] == close[0]
    assert df.loc[0, "open"] == df.loc[0, "close"]
    assert (df["open"].iloc[1:].values == df["close"].iloc[:-1].values).all()


def test_high_low_bracket_open_and_close(oscillating_candles):
    df = oscillating_candles
    assert (df["high"] >= df[["open", "close"]].max(axis=1)).all()
    assert (df["low"] <= df[["open", "close"]].min(axis=1)).all()
    assert (df["high"] >= df["low"]).all()


def test_builder_is_deterministic():
    a = make_ohlcv([1, 2, 3, 2, 1], spread=0.5)
    b = make_ohlcv([1, 2, 3, 2, 1], spread=0.5)
    pd.testing.assert_frame_equal(a, b)


def test_fixture_lengths(flat_candles, short_candles):
    assert len(flat_candles) == 200
    assert len(short_candles) == 10
