"""Tests for the Strategy ABC + Context (hlbot.core.strategy)."""
from __future__ import annotations

import pytest

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import OHLCV_COLUMNS, Candle, Position, Side, Signal


def _candles(n: int, symbol: str = "BTC", start_ts: int = 1000, step: int = 60_000):
    return [
        Candle(symbol, start_ts + i * step, "1m", 100 + i, 101 + i, 99 + i, 100 + i, 10.0)
        for i in range(n)
    ]


def test_context_from_candles_history_shape():
    ctx = Context.from_candles(_candles(5))
    df = ctx.history("BTC")
    assert list(df.columns) == OHLCV_COLUMNS
    assert len(df) == 5
    assert ctx.now == 1000 + 4 * 60_000
    # close of last bar = 100 + 4
    assert df["close"].iloc[-1] == pytest.approx(104.0)


def test_context_history_trimmed_to_window():
    ctx = Context.from_candles(_candles(2000), history_window=1500)
    assert len(ctx.history("BTC")) == 1500
    # oldest retained row is bar index 500 (close 600)
    assert ctx.history("BTC")["close"].iloc[0] == pytest.approx(600.0)


def test_context_history_lookback():
    ctx = Context.from_candles(_candles(10))
    df = ctx.history("BTC", lookback=3)
    assert len(df) == 3
    assert df["close"].iloc[-1] == pytest.approx(109.0)


def test_context_history_unknown_symbol_is_empty_with_columns():
    ctx = Context.from_candles(_candles(3))
    df = ctx.history("DOGE")
    assert list(df.columns) == OHLCV_COLUMNS
    assert df.empty


def test_context_history_returns_copy():
    ctx = Context.from_candles(_candles(3))
    df = ctx.history("BTC")
    df.loc[0, "close"] = -999.0
    assert ctx.history("BTC")["close"].iloc[0] != -999.0


def test_context_position_and_equity():
    pos = Position("BTC", Side.LONG, 1.0, 100.0)
    ctx = Context.from_candles(_candles(3), positions={"BTC": pos}, equity=1234.5)
    assert ctx.position("BTC") is pos
    assert ctx.position("ETH") is None
    assert ctx.equity() == pytest.approx(1234.5)


def test_context_append_multi_symbol_independent():
    ctx = Context(history_window=1500)
    for c in _candles(3, "BTC"):
        ctx.append(c)
    for c in _candles(2, "ETH"):
        ctx.append(c)
    assert len(ctx.history("BTC")) == 3
    assert len(ctx.history("ETH")) == 2
    assert ctx.now == ctx.history("ETH")["ts"].iloc[-1]


def test_strategy_is_abstract():
    with pytest.raises(TypeError):
        Strategy()  # type: ignore[abstract]


def test_concrete_strategy_warmup_default_zero():
    class S(Strategy):
        def on_bar(self, candle, ctx):
            return Signal(Side.LONG)

    s = S()
    assert s.warmup == 0
    ctx = Context.from_candles(_candles(1))
    assert s.on_bar(_candles(1)[0], ctx).side is Side.LONG


def test_concrete_strategy_can_read_history():
    class MA(Strategy):
        @property
        def warmup(self):
            return 3

        def on_bar(self, candle, ctx):
            closes = ctx.history(candle.symbol, lookback=3)["close"]
            return Signal(Side.LONG if closes.iloc[-1] > closes.iloc[0] else Side.FLAT)

    ctx = Context.from_candles(_candles(5))
    sig = MA().on_bar(_candles(5)[-1], ctx)
    assert sig.side is Side.LONG
