"""Tests for prep_data — config -> ready Store/DataFeed (offline)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.prep import build_store, prep_data
from hlbot.data.store import ParquetStore

MIN = 60_000
T0 = 1_704_067_200_000

REPO = Path(__file__).resolve().parents[1]


def _cfg(store_path) -> dict:
    return {
        "universe": ["BTC", "ETH"],
        "timeframe": "1m",
        "data": {
            "store": {"path": str(store_path)},
            "binance": {"symbols": {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}},
            "hyperliquid": {"info_url": "http://x/info"},
        },
    }


def _kline(open_ms: int, c: float) -> list:
    return [open_ms, "1", "2", "0", str(c), "10", open_ms + MIN - 1, "0", 0, "0", "0", "0"]


def test_build_store_reads_config_path(tmp_path):
    store = build_store(_cfg(tmp_path))
    assert isinstance(store, ParquetStore)
    assert store.root == tmp_path


def test_prep_data_returns_ready_feed_over_existing_store(tmp_path):
    # seed store directly, then prep without ingest
    seed = ParquetStore(tmp_path)
    df = pd.DataFrame(
        [(T0 + i * MIN, 1, 2, 0, 1.5, 10) for i in range(4)], columns=OHLCV_COLUMNS
    )
    seed.write("binance", "BTC", "1m", df)
    store, feed = prep_data(_cfg(tmp_path), start=T0, end=T0 + 4 * MIN)
    assert feed.symbols == ["BTC", "ETH"]
    assert feed.timeframe == "1m"
    assert len(feed.load_candles("BTC")) == 4


def test_prep_data_ingests_when_requested(tmp_path):
    pages = {"BTCUSDT": [[_kline(T0 + i * MIN, i) for i in range(3)]],
             "ETHUSDT": [[_kline(T0 + i * MIN, i) for i in range(2)]]}
    calls = {"BTCUSDT": 0, "ETHUSDT": 0}

    def fake_fetch(params):
        sym = params["symbol"]
        i = calls[sym]
        calls[sym] += 1
        return pages[sym][i] if i < len(pages[sym]) else []

    store, feed = prep_data(_cfg(tmp_path), start=T0, ingest=True,
                            binance_fetch=fake_fetch, now_ms=None)
    assert len(store.read("binance", "BTC", "1m")) == 3
    assert sum(1 for _ in feed.stream()) == 5  # 3 BTC + 2 ETH


def test_prep_data_ingest_without_start_raises(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        prep_data(_cfg(tmp_path), ingest=True)


def test_prep_data_loads_real_default_yaml_keys(tmp_path):
    # the real config must expose the keys prep_data reads
    store, feed = prep_data(REPO / "configs/default.yaml")
    assert feed.symbols == ["BTC", "ETH"]
    assert feed.timeframe == "1m"
    assert isinstance(store, ParquetStore)


def test_prep_data_records_manifest_on_ingest(tmp_path):
    from hlbot.data.manifest import read_all
    pages = {"BTCUSDT": [[_kline(T0 + i * MIN, i) for i in range(3)]],
             "ETHUSDT": [[_kline(T0 + i * MIN, i) for i in range(2)]]}
    calls = {"BTCUSDT": 0, "ETHUSDT": 0}

    def fake_fetch(params):
        sym = params["symbol"]
        i = calls[sym]
        calls[sym] += 1
        return pages[sym][i] if i < len(pages[sym]) else []

    prep_data(_cfg(tmp_path), start=T0, end=T0 + 5 * MIN, ingest=True,
              binance_fetch=fake_fetch, now_ms=T0 + 9 * MIN)
    entries = read_all(tmp_path)
    by_sym = {e["symbol"]: e for e in entries}
    assert set(by_sym) == {"BTC", "ETH"}
    assert by_sym["BTC"]["rows"] == 3 and by_sym["BTC"]["source"] == "binance"
    assert all(e["ingested_at"] == T0 + 9 * MIN and len(e["content_hash"]) == 64
               for e in entries)
