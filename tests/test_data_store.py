"""Tests for the OHLCV store + schema normalisation (hlbot.data.store)."""
from __future__ import annotations

import os

import pandas as pd
import pytest

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.store import ParquetStore, _month_key, normalize_ohlcv

# 2024-01-01T00:00:00Z and 2024-02-01T00:00:00Z in epoch ms.
JAN = 1_704_067_200_000
FEB = 1_706_745_600_000
MIN = 60_000


def _frame(start_ms: int, n: int) -> pd.DataFrame:
    rows = [
        (start_ms + i * MIN, 100 + i, 101 + i, 99 + i, 100.5 + i, 10 + i)
        for i in range(n)
    ]
    return pd.DataFrame(rows, columns=OHLCV_COLUMNS)


def test_month_key_utc():
    assert _month_key(JAN) == "202401"
    assert _month_key(FEB) == "202402"


def test_normalize_sorts_dedups_and_types():
    df = pd.DataFrame(
        [
            (JAN + MIN, 1, 2, 0, 1, 5),
            (JAN, 1, 2, 0, 1, 5),
            (JAN + MIN, 9, 9, 9, 9, 9),  # dup ts — last wins
        ],
        columns=OHLCV_COLUMNS,
    )
    out = normalize_ohlcv(df)
    assert list(out["ts"]) == [JAN, JAN + MIN]
    assert out.iloc[1]["open"] == 9  # keep="last"
    assert out["ts"].dtype == "int64"


def test_store_write_read_roundtrip(tmp_path):
    store = ParquetStore(tmp_path)
    n = store.write("binance", "BTC", "1m", _frame(JAN, 10))
    assert n == 10
    got = store.read("binance", "BTC", "1m")
    assert len(got) == 10
    assert list(got.columns) == OHLCV_COLUMNS
    assert got["ts"].is_monotonic_increasing


def test_store_partitions_by_month(tmp_path):
    store = ParquetStore(tmp_path)
    df = pd.concat([_frame(JAN, 3), _frame(FEB, 2)], ignore_index=True)
    store.write("binance", "BTC", "1m", df)
    parts = sorted(p.stem for p in (tmp_path / "binance/BTC/1m").glob("*.parquet"))
    assert parts == ["202401", "202402"]


def test_store_merge_is_idempotent(tmp_path):
    store = ParquetStore(tmp_path)
    store.write("binance", "BTC", "1m", _frame(JAN, 5))
    store.write("binance", "BTC", "1m", _frame(JAN, 5))  # same rows again
    assert store.read("binance", "BTC", "1m").shape[0] == 5


def test_store_range_read_is_half_open(tmp_path):
    store = ParquetStore(tmp_path)
    store.write("binance", "BTC", "1m", _frame(JAN, 10))
    got = store.read("binance", "BTC", "1m", start=JAN + 2 * MIN, end=JAN + 5 * MIN)
    assert list(got["ts"]) == [JAN + 2 * MIN, JAN + 3 * MIN, JAN + 4 * MIN]


def test_store_write_is_atomic_on_failure(tmp_path, monkeypatch):
    # A concurrent reader must never see a torn/partial file: writes publish via
    # an atomic os.replace. If the replace fails mid-write, the pre-existing
    # parquet stays fully intact (all-or-nothing), and the error propagates.
    store = ParquetStore(tmp_path)
    store.write("binance", "BTC", "1m", _frame(JAN, 5))

    def boom(src, dst):
        raise OSError("simulated crash during publish")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        store.write("binance", "BTC", "1m", _frame(JAN + 5 * MIN, 5))
    monkeypatch.undo()

    got = store.read("binance", "BTC", "1m")
    assert list(got["ts"]) == [JAN + i * MIN for i in range(5)]  # original intact


def test_store_write_leaves_no_temp_files(tmp_path):
    store = ParquetStore(tmp_path)
    store.write("binance", "BTC", "1m", _frame(JAN, 5))
    store.write("binance", "BTC", "1m", _frame(JAN + 5 * MIN, 5))  # merge path too
    names = sorted(p.name for p in (tmp_path / "binance/BTC/1m").iterdir())
    assert names == ["202401.parquet"]  # no leftover *.tmp


def test_read_missing_key_returns_empty_schema(tmp_path):
    store = ParquetStore(tmp_path)
    got = store.read("binance", "ETH", "1m")
    assert got.empty
    assert list(got.columns) == OHLCV_COLUMNS
