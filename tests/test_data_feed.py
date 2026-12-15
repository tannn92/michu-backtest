"""Tests for the backtest DataFeed: merge order, gaps, warm-up."""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.feed import BacktestDataFeed, detect_gaps
from hlbot.data.store import ParquetStore

MIN = 60_000
T0 = 1_704_067_200_000


def _frame(start_ms: int, n: int, base: float = 100.0) -> pd.DataFrame:
    rows = [
        (start_ms + i * MIN, base + i, base + 1 + i, base - 1 + i, base + 0.5 + i, 10)
        for i in range(n)
    ]
    return pd.DataFrame(rows, columns=OHLCV_COLUMNS)


def _seed(tmp_path, btc_n=5, eth_n=5) -> ParquetStore:
    store = ParquetStore(tmp_path)
    store.write("binance", "BTC", "1m", _frame(T0, btc_n, 100))
    store.write("binance", "ETH", "1m", _frame(T0, eth_n, 50))
    return store


def test_detect_gaps_counts_missing():
    df = pd.concat([_frame(T0, 2), _frame(T0 + 5 * MIN, 2)], ignore_index=True)
    gaps = detect_gaps(df, "BTC", MIN)
    assert len(gaps) == 1
    assert gaps[0].missing == 3  # ts T0+2m,3m,4m absent
    assert gaps[0].prev_ts == T0 + MIN
    assert gaps[0].next_ts == T0 + 5 * MIN


def test_stream_merges_in_ts_then_symbol_order(tmp_path):
    feed = BacktestDataFeed(_seed(tmp_path, 2, 2), "binance", ["ETH", "BTC"], "1m")
    seq = [(c.ts, c.symbol) for c in feed.stream()]
    assert seq == [
        (T0, "BTC"), (T0, "ETH"),
        (T0 + MIN, "BTC"), (T0 + MIN, "ETH"),
    ]


def test_stream_yields_canonical_candle_fields(tmp_path):
    feed = BacktestDataFeed(_seed(tmp_path, 1, 0), "binance", ["BTC"], "1m")
    candles = list(feed.stream())
    assert len(candles) == 1
    c = candles[0]
    assert c.symbol == "BTC" and c.timeframe == "1m" and c.ts == T0
    assert c.open == 100 and c.close == 100.5


def test_stream_reports_gaps_without_fabricating(tmp_path):
    store = ParquetStore(tmp_path)
    df = pd.concat([_frame(T0, 2), _frame(T0 + 5 * MIN, 2)], ignore_index=True)
    store.write("binance", "BTC", "1m", df)
    feed = BacktestDataFeed(store, "binance", ["BTC"], "1m")
    candles = list(feed.stream())
    assert len(candles) == 4  # NOT fabricated to fill the 3-candle gap
    rep = feed.gap_report()
    assert len(rep) == 1 and rep[0].missing == 3


def test_effective_start_includes_warmup(tmp_path):
    feed = BacktestDataFeed(_seed(tmp_path), "binance", ["BTC"], "1m",
                            start=T0 + 100 * MIN, warmup_bars=10)
    assert feed.effective_start == T0 + 90 * MIN


def test_load_candles_returns_schema(tmp_path):
    feed = BacktestDataFeed(_seed(tmp_path), "binance", ["BTC"], "1m")
    df = feed.load_candles("BTC")
    assert list(df.columns) == OHLCV_COLUMNS
    assert len(df) == 5
