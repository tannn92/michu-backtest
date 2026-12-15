"""Tests for the going-forward HL candle collector (READ-ONLY, offline fake)."""
from __future__ import annotations

from hlbot.data.candle_collector import collect_once
from hlbot.data.store import ParquetStore

M15 = 900_000
T0 = 1_704_067_200_000


def _candles(start, n):
    """HL candle dicts (n>0 so they survive drop_backfill)."""
    return [{"t": start + i * M15, "o": "1", "h": "2", "l": "0.5", "c": "1.5",
             "v": "10", "n": 5} for i in range(n)]


def _fake_post(full):
    """Mimic HL candleSnapshot: return candles within [startTime, endTime]."""
    def post(body):
        req = body["req"]
        s, e = req["startTime"], req["endTime"]
        return [c for c in full if s <= int(c["t"]) <= e]
    return post


def test_collect_once_writes_merges_and_dedups(tmp_path):
    root = str(tmp_path)
    now = T0 + 10 * M15
    post = _fake_post(_candles(T0, 11))  # 11 candles T0..T0+10*15m
    written = collect_once(["BTC"], ["15m"], root, now_ms=now,
                           lookback_ms=20 * M15, post=post)
    assert written == 1
    df = ParquetStore(root).read("hyperliquid", "BTC", "15m", T0, now + M15)
    assert len(df) == 11 and list(df["ts"]) == [T0 + i * M15 for i in range(11)]

    # second poll with overlapping + newer candles -> merged, deduped, extended
    now2 = T0 + 14 * M15
    post2 = _fake_post(_candles(T0 + 8 * M15, 7))  # T0+8 .. T0+14 (overlap 8..10)
    collect_once(["BTC"], ["15m"], root, now_ms=now2, lookback_ms=20 * M15, post=post2)
    df2 = ParquetStore(root).read("hyperliquid", "BTC", "15m", T0, now2 + M15)
    assert len(df2) == 15  # 0..14, no duplicates at the 8..10 overlap
    assert list(df2["ts"]) == [T0 + i * M15 for i in range(15)]


def test_collect_once_skips_empty(tmp_path):
    written = collect_once(["BTC"], ["15m"], str(tmp_path), now_ms=T0,
                           lookback_ms=M15, post=_fake_post([]))
    assert written == 0
