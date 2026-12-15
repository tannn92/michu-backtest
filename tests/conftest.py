"""Shared QA test harness — candle fixtures + deterministic builders.

Independent of the still-landing `core/types.py`: everything here is built from
plain numbers and pandas DataFrames using the consensus column contract
(decision #011/#013): ``OHLCV_COLUMNS = ["ts","open","high","low","close","volume"]``
with ``ts`` = candle OPEN time in **ms UTC**.

Once `core.types.Candle` lands, wrap these rows via a thin adapter; the price
*paths* below stay valid (they exercise warm-up, trend, and oscillation regimes
that EMA/RSI strategies and the engine must handle deterministically).
"""
from __future__ import annotations

import pandas as pd
import pytest

# Mirror the consensus contract locally so the harness does not depend on the
# core module landing first. Keep in sync with core/types.py OHLCV_COLUMNS.
OHLCV_COLUMNS = ["ts", "open", "high", "low", "close", "volume"]

# Canonical fixture clock: 2021-01-01T00:00:00Z, 1-minute bars.
_BASE_TS_MS = 1_609_459_200_000
_MINUTE_MS = 60_000


def make_ohlcv(
    closes,
    *,
    start_ts: int = _BASE_TS_MS,
    step_ms: int = _MINUTE_MS,
    symbol: str = "BTC",
    timeframe: str = "1m",
    spread: float = 0.0,
    volume: float = 1.0,
) -> pd.DataFrame:
    """Build a deterministic OHLCV DataFrame from a list of closing prices.

    Open[i] = close[i-1] (open[0] = close[0]); high/low bracket open & close by
    ``spread`` so SL/TP intrabar logic has room to trigger. No randomness — the
    same input always yields byte-identical output (parity/determinism gate).
    """
    closes = [float(c) for c in closes]
    rows = []
    prev = closes[0]
    for i, c in enumerate(closes):
        o = prev
        hi = max(o, c) + spread
        lo = min(o, c) - spread
        rows.append(
            {
                "ts": start_ts + i * step_ms,
                "open": o,
                "high": hi,
                "low": lo,
                "close": c,
                "volume": float(volume),
            }
        )
        prev = c
    df = pd.DataFrame(rows, columns=OHLCV_COLUMNS)
    df.attrs["symbol"] = symbol
    df.attrs["timeframe"] = timeframe
    return df


@pytest.fixture
def make_candles():
    """Factory fixture exposing :func:`make_ohlcv` to tests."""
    return make_ohlcv


@pytest.fixture
def flat_candles():
    """200 bars at a constant price — RSI undefined/50, EMA flat, signals FLAT."""
    return make_ohlcv([100.0] * 200, spread=0.5)


@pytest.fixture
def uptrend_candles():
    """200 bars stair-stepping up — bullish EMA cross / RSI high regime."""
    return make_ohlcv([100.0 + i * 0.5 for i in range(200)], spread=0.2)


@pytest.fixture
def downtrend_candles():
    """200 bars stepping down — bearish regime; drives MTM losses for Guardian."""
    return make_ohlcv([200.0 - i * 0.5 for i in range(200)], spread=0.2)


@pytest.fixture
def oscillating_candles():
    """200 bars sawtooth around 100 — forces repeated EMA/RSI crossovers."""
    closes = [100.0 + (5.0 if i % 20 < 10 else -5.0) for i in range(200)]
    return make_ohlcv(closes, spread=0.3)


@pytest.fixture
def short_candles():
    """10 bars — below any realistic indicator window → warm-up → FLAT."""
    return make_ohlcv([100.0 + i for i in range(10)], spread=0.1)
