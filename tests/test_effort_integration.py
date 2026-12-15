"""Integration: the engine's effort lookup consumes Data's REAL BacktestDataFeed.effort()
output (shape [ts, *EFFORT_COLS]) → the runner seed is wired end-to-end across the Core/Data seam.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.core.engine import _build_effort_lut, _effort_row
from hlbot.core.types import Candle
from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.binance_effort import EFFORT_COLS, EffortStore
from hlbot.data.feed import BacktestDataFeed
from hlbot.data.store import ParquetStore

D = 86_400_000
T0 = 1_704_067_200_000  # 2024-01-01 UTC


def _effort(rows):
    df = pd.DataFrame(rows)
    for c in EFFORT_COLS:
        if c not in df.columns:
            df[c] = float("nan")
    return df[EFFORT_COLS]


def test_engine_lut_consumes_real_feed_effort(tmp_path):
    ohlcv = ParquetStore(tmp_path)
    ohlcv.write("binance", "BTCUSDT", "1d",
                pd.DataFrame([(T0 + i * D, 1.0, 2.0, 0.5, 1.5, 10.0) for i in range(3)],
                             columns=OHLCV_COLUMNS))
    EffortStore(tmp_path).write("BTCUSDT", "1d", _effort([
        {"ts": T0, "cvd": 1.0, "cvd_delta": 2.0},
        {"ts": T0 + D, "cvd": 3.0, "cvd_delta": 4.0},
        # third bar (T0+2D) intentionally has no effort row -> aligned NaN
    ]))
    feed = BacktestDataFeed(ohlcv, "binance", ["BTCUSDT"], "1d")

    lut = _build_effort_lut(feed, "BTCUSDT")
    assert lut[T0]["cvd"] == 1.0 and lut[T0]["cvd_delta"] == 2.0
    assert lut[T0 + D]["cvd"] == 3.0

    # a candle on the effort-less bar still resolves (aligned frame) with NaN — never fabricated 0
    row = _effort_row(feed, {}, Candle("BTCUSDT", T0 + 2 * D, "1d", 1.0, 2.0, 0.5, 1.5, 10.0))
    assert row is not None and np.isnan(row["cvd"])


def test_engine_lut_default_symbol_map_btc(tmp_path):
    # OHLCV keyed "BTC" but effort keyed "BTCUSDT" — feed maps internally; the engine passes "BTC".
    ohlcv = ParquetStore(tmp_path)
    ohlcv.write("binance", "BTC", "1d",
                pd.DataFrame([(T0, 1.0, 2.0, 0.5, 1.5, 10.0)], columns=OHLCV_COLUMNS))
    EffortStore(tmp_path).write("BTCUSDT", "1d", _effort([{"ts": T0, "cvd": 7.0}]))
    feed = BacktestDataFeed(ohlcv, "binance", ["BTC"], "1d")

    row = _effort_row(feed, {}, Candle("BTC", T0, "1d", 1.0, 2.0, 0.5, 1.5, 10.0))
    assert row is not None and row["cvd"] == 7.0
