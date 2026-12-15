"""Tests for the ingestion manifest (provenance + drift detection, offline)."""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.manifest import content_hash, latest, read_all, record, verify

MIN = 60_000
T0 = 1_704_067_200_000


def _frame(start, n, base=100.0):
    return pd.DataFrame(
        [(start + i * MIN, base + i, base + 1 + i, base - 1 + i, base + 0.5 + i, 10)
         for i in range(n)], columns=OHLCV_COLUMNS)


def test_content_hash_deterministic_and_order_independent():
    df = _frame(T0, 5)
    shuffled = df.sample(frac=1.0, random_state=1)  # rows reordered
    assert content_hash(df) == content_hash(shuffled)  # sorted by ts internally
    assert content_hash(df) != content_hash(_frame(T0, 5, base=200.0))  # diff data


def test_record_and_read_all(tmp_path):
    e = record(tmp_path, "binance", "BTC", "1m", _frame(T0, 3), ingested_at_ms=999)
    assert e["rows"] == 3 and e["first_ts"] == T0 and e["last_ts"] == T0 + 2 * MIN
    assert e["ingested_at"] == 999 and len(e["content_hash"]) == 64
    entries = read_all(tmp_path)
    assert len(entries) == 1 and entries[0]["source"] == "binance"


def test_latest_picks_most_recent_for_key(tmp_path):
    record(tmp_path, "hyperliquid", "BTC", "15m", _frame(T0, 2), ingested_at_ms=1)
    record(tmp_path, "hyperliquid", "BTC", "15m", _frame(T0, 4), ingested_at_ms=2)
    record(tmp_path, "binance", "BTC", "15m", _frame(T0, 9), ingested_at_ms=3)
    last = latest(tmp_path, "hyperliquid", "BTC", "15m")
    assert last["rows"] == 4 and last["ingested_at"] == 2


def test_verify_detects_drift(tmp_path):
    df = _frame(T0, 5)
    record(tmp_path, "binance", "ETH", "1h", df, ingested_at_ms=10)
    assert verify(tmp_path, "binance", "ETH", "1h", df) is True            # same -> ok
    assert verify(tmp_path, "binance", "ETH", "1h", _frame(T0, 5, 7)) is False  # drift
    assert verify(tmp_path, "binance", "ETH", "1h", df) and not verify(
        tmp_path, "binance", "SOL", "1h", df)  # unknown key -> False
