"""On-chain / alt-data store + DefiLlama fetchers (PM onchain-survey).

Single-value daily series (stablecoin supply, DEX volume, …) live OUTSIDE the OHLCV
store — schema ``[ts, value]``, month-partitioned, ts-deduped (mirrors FundingStore).
Network is isolated behind a ``fetch`` callable so the transforms are unit-tested offline.
"""
from __future__ import annotations

import pandas as pd

from hlbot.data.onchain import (
    OnchainStore,
    blockchain_com_chart_to_frame,
    defillama_dex_to_frame,
    defillama_stablecoin_to_frame,
    defillama_tvl_to_frame,
)

_DAY = 86_400_000


def test_stablecoin_transform_ms_and_peggedusd():
    # DefiLlama stablecoincharts/all: date in SECONDS, value under totalCirculatingUSD.peggedUSD
    raw = [
        {"date": "1511913600", "totalCirculatingUSD": {"peggedUSD": 110105}},
        {"date": "1511913600", "totalCirculatingUSD": {"peggedUSD": 110105}},  # dup ts
        {"date": "1512000000", "totalCirculatingUSD": {"peggedUSD": 120000.5}},
    ]
    df = defillama_stablecoin_to_frame(raw)
    assert list(df.columns) == ["ts", "value"]
    assert df["ts"].tolist() == [1511913600_000, 1512000000_000]  # →ms, deduped
    assert df["value"].tolist() == [110105.0, 120000.5]
    assert df["ts"].is_monotonic_increasing


def test_dex_transform_pairs():
    # overview/dexs totalDataChart: [[ts_seconds, value], ...]
    raw = {"totalDataChart": [[1461024000, 607], [1461110400, 1234.5]]}
    df = defillama_dex_to_frame(raw)
    assert list(df.columns) == ["ts", "value"]
    assert df["ts"].tolist() == [1461024000_000, 1461110400_000]
    assert df["value"].tolist() == [607.0, 1234.5]


def test_tvl_transform_pairs():
    # DefiLlama historicalChainTvl: [{"date": sec, "tvl": val}, ...]
    raw = [{"date": 1506470400, "tvl": 0}, {"date": 1506556800, "tvl": 74684511180}]
    df = defillama_tvl_to_frame(raw)
    assert list(df.columns) == ["ts", "value"]
    assert df["ts"].tolist() == [1506470400_000, 1506556800_000]
    assert df["value"].tolist() == [0.0, 74684511180.0]


def test_blockchain_com_transform_xy():
    # Blockchain.com charts: {"values": [{"x": ts_sec, "y": val}, ...]}
    raw = {"values": [{"x": 1230940800, "y": 2.0}, {"x": 1231027200, "y": 5.0}]}
    df = blockchain_com_chart_to_frame(raw)
    assert list(df.columns) == ["ts", "value"]
    assert df["ts"].tolist() == [1230940800_000, 1231027200_000]
    assert df["value"].tolist() == [2.0, 5.0]


def test_transform_skips_null_values():
    raw = [
        {"date": "1511913600", "totalCirculatingUSD": {"peggedUSD": 100}},
        {"date": "1512000000", "totalCirculatingUSD": {}},          # missing peggedUSD
        {"date": "1512086400", "totalCirculatingUSD": {"peggedUSD": None}},  # explicit null
    ]
    df = defillama_stablecoin_to_frame(raw)
    assert df["ts"].tolist() == [1511913600_000]


def test_store_write_read_roundtrip_dedup(tmp_path):
    store = OnchainStore(str(tmp_path))
    df = pd.DataFrame({"ts": [0, _DAY, 2 * _DAY], "value": [1.0, 2.0, 3.0]})
    n = store.write("stablecoin_supply", df)
    assert n == 3
    got = store.read("stablecoin_supply")
    assert got["value"].tolist() == [1.0, 2.0, 3.0]
    assert list(got.columns) == ["ts", "value"]


def test_store_merge_is_idempotent_keep_last(tmp_path):
    store = OnchainStore(str(tmp_path))
    store.write("dex_volume", pd.DataFrame({"ts": [0, _DAY], "value": [1.0, 2.0]}))
    # re-write overlapping ts with a corrected value → keep-last, no dup growth
    store.write("dex_volume", pd.DataFrame({"ts": [_DAY, 2 * _DAY], "value": [9.0, 3.0]}))
    got = store.read("dex_volume")
    assert got["ts"].tolist() == [0, _DAY, 2 * _DAY]
    assert got["value"].tolist() == [1.0, 9.0, 3.0]      # day1 corrected to 9.0
    assert got["ts"].nunique() == 3


def test_store_read_range(tmp_path):
    store = OnchainStore(str(tmp_path))
    store.write("m", pd.DataFrame({"ts": [0, _DAY, 2 * _DAY, 3 * _DAY],
                                   "value": [1.0, 2.0, 3.0, 4.0]}))
    got = store.read("m", start=_DAY, end=2 * _DAY)
    assert got["ts"].tolist() == [_DAY, 2 * _DAY]


def test_read_missing_metric_returns_empty(tmp_path):
    store = OnchainStore(str(tmp_path))
    got = store.read("nope")
    assert got.empty and list(got.columns) == ["ts", "value"]
