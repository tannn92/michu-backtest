"""Tests for funding providers (offline — injected post)."""
from __future__ import annotations

import pandas as pd

from hlbot.data.funding import (
    FUNDING_COLUMNS,
    FlatFundingProvider,
    FundingStore,
    SeriesFundingProvider,
    fetch_funding_history,
    funding_to_frame,
    ingest_funding,
    load_funding,
)

HOUR = 3_600_000
T0 = 1_704_067_200_000


def test_flat_provider_constant():
    p = FlatFundingProvider(0.0)
    assert p.funding_rate("BTC", T0) == 0.0
    p2 = FlatFundingProvider(1.25e-5)
    assert p2.funding_rate("ETH", T0 + 5 * HOUR) == 1.25e-5


def test_funding_to_frame_maps_fields():
    raw = [{"coin": "BTC", "fundingRate": "0.0000125", "premium": "0", "time": T0}]
    df = funding_to_frame(raw)
    assert list(df.columns) == FUNDING_COLUMNS
    assert df.iloc[0]["ts"] == T0
    assert df.iloc[0]["rate"] == 0.0000125


def test_series_provider_as_of_lookup():
    df = pd.DataFrame(
        [(T0, 0.001), (T0 + HOUR, 0.002), (T0 + 2 * HOUR, -0.003)],
        columns=FUNDING_COLUMNS,
    )
    p = SeriesFundingProvider({"BTC": df})
    assert p.funding_rate("BTC", T0 - 1) == 0.0          # before first sample
    assert p.funding_rate("BTC", T0) == 0.001            # exact
    assert p.funding_rate("BTC", T0 + HOUR + 60_000) == 0.002  # between -> prev
    assert p.funding_rate("BTC", T0 + 10 * HOUR) == -0.003     # after last -> last
    assert p.funding_rate("ETH", T0) == 0.0              # unknown symbol


def test_fetch_and_load_funding_use_post():
    captured = {}

    def fake_post(body):
        captured["body"] = body
        return [{"coin": "BTC", "fundingRate": "0.0001", "time": T0}]

    df = fetch_funding_history("BTC", T0, T0 + HOUR, post=fake_post)
    assert captured["body"]["type"] == "fundingHistory"
    assert captured["body"]["coin"] == "BTC"
    assert len(df) == 1

    prov = load_funding(["BTC", "ETH"], T0, T0 + HOUR, post=lambda b: (
        [{"coin": b["coin"], "fundingRate": "0.0001", "time": T0}]
        if b["coin"] == "BTC" else []
    ))
    assert prov.funding_rate("BTC", T0) == 0.0001
    assert prov.funding_rate("ETH", T0) == 0.0  # empty series degrades to zero


# 2024-01-01T00:00:00Z and 2024-02-01T00:00:00Z (epoch ms) for partition tests.
JAN = 1_704_067_200_000
FEB = 1_706_745_600_000


def _frame(start_ms: int, n: int):
    return pd.DataFrame(
        [(start_ms + i * HOUR, 1e-5 * (i + 1)) for i in range(n)], columns=FUNDING_COLUMNS
    )


def test_funding_store_roundtrip(tmp_path):
    store = FundingStore(tmp_path)
    assert store.write("BTC", _frame(JAN, 5)) == 5
    got = store.read("BTC")
    assert list(got.columns) == FUNDING_COLUMNS
    assert len(got) == 5 and got["ts"].is_monotonic_increasing


def test_funding_store_month_partition_and_dedup(tmp_path):
    store = FundingStore(tmp_path)
    df = pd.concat([_frame(JAN, 3), _frame(FEB, 2)], ignore_index=True)
    store.write("BTC", df)
    parts = sorted(p.stem for p in (tmp_path / "funding/hyperliquid/BTC").glob("*.parquet"))
    assert parts == ["202401", "202402"]
    store.write("BTC", _frame(JAN, 3))  # rewrite same -> idempotent
    assert len(store.read("BTC", JAN, JAN + 3 * HOUR)) == 3


def test_ingest_funding_persists_per_coin(tmp_path):
    counts = ingest_funding(["BTC", "ETH"], JAN, JAN + 2 * HOUR, root=tmp_path,
                            post=lambda b: [{"coin": b["coin"], "fundingRate": "0.0001",
                                             "time": JAN}])
    assert counts == {"BTC": 1, "ETH": 1}
    assert len(FundingStore(tmp_path).read("BTC")) == 1


def test_load_funding_store_root_reads_first_no_fetch(tmp_path):
    FundingStore(tmp_path).write("BTC", _frame(JAN, 3))

    def boom(body):  # must NOT be called on a cache hit
        raise AssertionError("should not fetch on store hit")

    prov = load_funding(["BTC"], JAN, JAN + 3 * HOUR, store_root=tmp_path, post=boom)
    assert prov.funding_rate("BTC", JAN) == 1e-5


def test_load_funding_store_root_fetches_on_miss_then_caches(tmp_path):
    calls = {"n": 0}

    def post(body):
        calls["n"] += 1
        return [{"coin": body["coin"], "fundingRate": "0.0002", "time": JAN}]

    p1 = load_funding(["BTC"], JAN, JAN + HOUR, store_root=tmp_path, post=post)
    assert p1.funding_rate("BTC", JAN) == 0.0002
    assert calls["n"] == 1  # fetched on miss
    p2 = load_funding(["BTC"], JAN, JAN + HOUR, store_root=tmp_path, post=post)
    assert p2.funding_rate("BTC", JAN) == 0.0002
    assert calls["n"] == 1  # second call served from store, no extra fetch
