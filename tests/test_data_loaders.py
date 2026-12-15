"""Tests for Binance + Hyperliquid loaders (no network — injected fetchers)."""
from __future__ import annotations

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.binance_loader import fetch_klines, klines_to_frame
from hlbot.data.hl_collector import candles_to_frame, fetch_candle_snapshot

MIN = 60_000
T0 = 1_704_067_200_000


def _kline(open_ms: int, c: float) -> list:
    # [openTime, open, high, low, close, volume, closeTime, ...ignored]
    return [open_ms, "1", "2", "0", str(c), "10", open_ms + MIN - 1, "0", 0, "0", "0", "0"]


def test_klines_to_frame_schema_and_values():
    df = klines_to_frame([_kline(T0, 100.0)])
    assert list(df.columns) == OHLCV_COLUMNS
    assert df.iloc[0]["ts"] == T0
    assert df.iloc[0]["close"] == 100.0


def test_klines_drops_unclosed_last_candle():
    # closeTime of the 2nd candle is in the future relative to now_ms -> dropped.
    raw = [_kline(T0, 1.0), _kline(T0 + MIN, 2.0)]
    now = T0 + MIN + 10  # < second candle's closeTime (T0+2*MIN-1)
    df = klines_to_frame(raw, now_ms=now)
    assert list(df["ts"]) == [T0]


def test_fetch_klines_pages_until_short_page():
    pages = [
        [_kline(T0 + i * MIN, i) for i in range(1000)],
        [_kline(T0 + (1000 + i) * MIN, i) for i in range(5)],
    ]
    calls = {"n": 0}

    def fake_fetch(params):
        i = calls["n"]
        calls["n"] += 1
        return pages[i] if i < len(pages) else []

    df = fetch_klines("BTCUSDT", "1m", T0, fetch=fake_fetch, now_ms=None)
    assert calls["n"] == 2  # stopped on the short second page
    assert len(df) == 1005
    assert df["ts"].is_monotonic_increasing


def test_fetch_klines_rejects_bad_interval():
    import pytest

    with pytest.raises(ValueError):
        fetch_klines("BTCUSDT", "7m", T0, fetch=lambda p: [])


def _hl(t: int, o, c, h, low, v):
    return {"t": t, "T": t + MIN, "s": "BTC", "i": "1m",
            "o": str(o), "c": str(c), "h": str(h), "l": str(low), "v": str(v), "n": 1}


def test_hl_candles_mapped_by_name_not_position():
    # raw object lists o,c,h,l — mapping MUST be by name.
    df = candles_to_frame([_hl(T0, o=10, c=12, h=15, low=9, v=100)])
    row = df.iloc[0]
    assert (row["open"], row["high"], row["low"], row["close"]) == (10, 15, 9, 12)
    assert list(df.columns) == OHLCV_COLUMNS


def test_fetch_candle_snapshot_uses_post():
    captured = {}

    def fake_post(body):
        captured["body"] = body
        return [_hl(T0, 1, 1, 1, 1, 1)]

    df = fetch_candle_snapshot("BTC", "1m", T0, T0 + MIN, post=fake_post)
    assert captured["body"]["type"] == "candleSnapshot"
    assert captured["body"]["req"]["coin"] == "BTC"
    assert len(df) == 1


def _hl_series(n):
    return [{"t": T0 + i * MIN, "T": T0 + (i + 1) * MIN, "s": "BTC", "i": "1m",
             "o": "1", "c": str(i), "h": "2", "l": "0", "v": "1", "n": 1} for i in range(n)]


def _hl_window_fake(full, cap):
    """Model HL candleSnapshot: return the MOST-RECENT ``cap`` candles in [st,et]."""
    def fake(body):
        st = body["req"]["startTime"]
        et = body["req"]["endTime"]
        sub = [c for c in full if st <= c["t"] <= et]
        return sub[-cap:]  # newest cap, anchored to endTime
    return fake


def test_fetch_candle_snapshot_paged_pages_backward_until_start():
    from hlbot.data.hl_collector import fetch_candle_snapshot_paged
    full = _hl_series(7)
    df = fetch_candle_snapshot_paged("BTC", "1m", T0, T0 + 6 * MIN,
                                     post=_hl_window_fake(full, 3), cap=3)
    assert len(df) == 7  # backward pages: [4,5,6]+[1,2,3]+[0], deduped
    assert df["ts"].is_monotonic_increasing
    assert list(df["ts"]) == [T0 + i * MIN for i in range(7)]


def test_fetch_candle_snapshot_paged_single_short_page():
    from hlbot.data.hl_collector import fetch_candle_snapshot_paged
    full = _hl_series(2)
    df = fetch_candle_snapshot_paged("BTC", "1m", T0, T0 + 10 * MIN,
                                     post=lambda b: full, cap=5000)
    assert len(df) == 2


def test_fetch_candle_snapshot_paged_clips_window():
    from hlbot.data.hl_collector import fetch_candle_snapshot_paged
    full = _hl_series(10)
    df = fetch_candle_snapshot_paged("BTC", "1m", T0 + 2 * MIN, T0 + 5 * MIN,
                                     post=_hl_window_fake(full, 2), cap=2)
    assert df["ts"].min() >= T0 + 2 * MIN and df["ts"].max() <= T0 + 5 * MIN
    assert list(df["ts"]) == [T0 + i * MIN for i in (2, 3, 4, 5)]


def test_ingest_hyperliquid_paginated_persists(tmp_path):
    from hlbot.data.ingest import ingest_hyperliquid
    from hlbot.data.store import ParquetStore
    store = ParquetStore(tmp_path)
    full = _hl_series(5)  # single page (< cap) -> ingest persists under source=hyperliquid
    counts = ingest_hyperliquid(store, ["BTC"], "1m", T0, T0 + 4 * MIN,
                                post=_hl_window_fake(full, 5000))
    assert counts["BTC"] == 5
    assert len(store.read("hyperliquid", "BTC", "1m")) == 5


def test_candles_to_frame_drops_backfill_n_zero():
    from hlbot.data.hl_collector import candles_to_frame
    raw = [
        {"t": T0, "o": "1", "c": "1", "h": "1", "l": "1", "v": "0", "n": 0},   # backfill
        {"t": T0 + MIN, "o": "2", "c": "2", "h": "2", "l": "2", "v": "5", "n": 7},  # real
    ]
    df = candles_to_frame(raw)
    assert list(df["ts"]) == [T0 + MIN]  # backfill dropped
    assert len(candles_to_frame(raw, drop_backfill=False)) == 2  # opt-out keeps both
