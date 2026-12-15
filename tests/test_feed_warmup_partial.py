"""LiveDataFeed warm-up must replay only CLOSED candles (#014 overlay warm-up gate).

Bug (founder/PM overlay-warmup-coverage): the store's newest 1d bar is the CURRENT,
in-progress day (the going-forward candle_collector persists a partial bar that updates
until the day closes). ``warmup_candles`` did ``df.tail(warmup_bars)`` INCLUDING that
partial bar, so:
  1. an sma_len=200 overlay primed with warmup=200 got only 199 CLOSED bars →
     SMA200 is NaN on the latest closed bar → the strategy can never DECIDE → stuck FLAT;
  2. the partial bar is replayed with ts = today, so when the WS later delivers today's
     bar CLOSED (same ts), the stream's overlap-guard skips it — the strategy never sees
     the corrected closed bar. The off-by-one is STRUCTURAL (a partial tail bar exists
     every day), so waiting never fixes it.

Fix: exclude any in-progress trailing bar (ts >= current period start), THEN tail —
so warm-up yields ``warmup_bars`` CLOSED candles and the WS supplies today's bar closed.
"""
from __future__ import annotations

import pandas as pd

from hlbot.data.feed import LiveDataFeed

_DAY = 86_400_000


class _FakeStore:
    def __init__(self, df):
        self._df = df

    def read(self, source, symbol, tf, start=None, end=None):
        return self._df.copy()


def _daily(n, *, start_ts=0):
    ts = [start_ts + i * _DAY for i in range(n)]
    return pd.DataFrame({
        "ts": ts, "open": [100.0] * n, "high": [101.0] * n,
        "low": [99.0] * n, "close": [100.0 + i for i in range(n)], "volume": [10.0] * n,
    })


def test_warmup_excludes_in_progress_trailing_bar():
    # 5 daily bars day0..day4; "now" is midway through day4 → day4 is in-progress.
    df = _daily(5)
    now = 4 * _DAY + _DAY // 3          # inside day4's period
    feed = LiveDataFeed(_FakeStore(df), source="hyperliquid", symbols=["ETH"],
                        timeframe="1d", warmup_bars=3, now_ms=now)
    candles = feed.warmup_candles()
    tss = [c.ts for c in candles]
    # 3 CLOSED bars (day1,day2,day3); the in-progress day4 is NOT replayed
    assert tss == [1 * _DAY, 2 * _DAY, 3 * _DAY]
    assert 4 * _DAY not in tss


def test_warmup_keeps_all_when_no_in_progress_bar():
    # newest bar (day3) already closed relative to now (in day4) → keep normal tail
    df = _daily(4)
    now = 4 * _DAY + 10                 # day3 is fully closed
    feed = LiveDataFeed(_FakeStore(df), source="hyperliquid", symbols=["ETH"],
                        timeframe="1d", warmup_bars=2, now_ms=now)
    tss = [c.ts for c in feed.warmup_candles()]
    assert tss == [2 * _DAY, 3 * _DAY]
