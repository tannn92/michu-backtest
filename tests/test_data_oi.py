"""Tests for the open-interest layer (offline — injected fetch/post)."""
from __future__ import annotations

import pandas as pd

from hlbot.data.open_interest import (
    OI_COLUMNS,
    FlatOIProvider,
    OIStore,
    SeriesOIProvider,
    current_oi_hl,
    fetch_oi_history,
    ingest_oi_binance,
    load_oi,
    normalize_oi,
    oi_hist_to_frame,
)

H1 = 3_600_000
JAN = 1_704_067_200_000
FEB = 1_706_745_600_000


def _binance_oi(ts, oi, val):
    return {"symbol": "BTCUSDT", "sumOpenInterest": str(oi),
            "sumOpenInterestValue": str(val), "timestamp": ts}


def test_oi_hist_to_frame_maps_fields():
    df = oi_hist_to_frame([_binance_oi(JAN, 1000.5, 6e7)])
    assert list(df.columns) == OI_COLUMNS
    assert df.iloc[0]["ts"] == JAN
    assert df.iloc[0]["oi"] == 1000.5
    assert df.iloc[0]["oi_value"] == 6e7


def test_flat_provider():
    assert FlatOIProvider(0.0).open_interest("BTC", JAN) == 0.0
    assert FlatOIProvider(123.0).open_interest("ETH", JAN) == 123.0


def test_series_provider_as_of():
    df = pd.DataFrame([(JAN, 100, 0), (JAN + H1, 200, 0), (JAN + 2 * H1, 150, 0)],
                      columns=OI_COLUMNS)
    p = SeriesOIProvider({"BTC": df})
    assert p.open_interest("BTC", JAN - 1) == 0.0       # before first
    assert p.open_interest("BTC", JAN) == 100           # exact
    assert p.open_interest("BTC", JAN + H1 + 60_000) == 200  # between -> prev
    assert p.open_interest("BTC", JAN + 99 * H1) == 150      # after last -> last
    assert p.open_interest("ETH", JAN) == 0.0           # unknown symbol


def test_fetch_oi_history_pages():
    pages = [[_binance_oi(JAN + i * H1, i, 0) for i in range(500)],
             [_binance_oi(JAN + (500 + i) * H1, i, 0) for i in range(3)]]
    calls = {"n": 0}

    def fake(params):
        i = calls["n"]
        calls["n"] += 1
        return pages[i] if i < len(pages) else []

    df = fetch_oi_history("BTCUSDT", "1h", JAN, fetch=fake)
    assert calls["n"] == 2 and len(df) == 503
    assert df["ts"].is_monotonic_increasing


def test_fetch_oi_history_rejects_bad_period():
    import pytest
    with pytest.raises(ValueError):
        fetch_oi_history("BTCUSDT", "7m", JAN, fetch=lambda p: [])


def test_store_roundtrip_and_month_partition(tmp_path):
    store = OIStore(tmp_path)
    df = pd.concat([
        pd.DataFrame([(JAN + i * H1, 100 + i, 0) for i in range(3)], columns=OI_COLUMNS),
        pd.DataFrame([(FEB + i * H1, 200 + i, 0) for i in range(2)], columns=OI_COLUMNS),
    ], ignore_index=True)
    assert store.write("BTC", df) == 5
    parts = sorted(p.stem for p in (tmp_path / "open_interest/binance/BTC").glob("*.parquet"))
    assert parts == ["202401", "202402"]
    assert len(store.read("BTC", JAN, JAN + 3 * H1)) == 3


def test_append_snapshot_going_forward(tmp_path):
    store = OIStore(tmp_path, source="hyperliquid")
    store.append_snapshot("BTC", JAN, 500.0, 3e7)
    store.append_snapshot("BTC", JAN + H1, 510.0, 3.1e7)
    got = store.read("BTC")
    assert list(got["oi"]) == [500.0, 510.0]


def test_current_oi_hl_maps_by_universe_order():
    meta = {"universe": [{"name": "BTC"}, {"name": "ETH"}]}
    ctxs = [{"openInterest": "1234.5"}, {"openInterest": "678.9"}]
    out = current_oi_hl(["BTC", "ETH"], post=lambda b: [meta, ctxs])
    assert out == {"BTC": 1234.5, "ETH": 678.9}


def test_ingest_and_load_oi_store_first(tmp_path):
    counts = ingest_oi_binance({"BTC": "BTCUSDT"}, "1h", JAN, root=tmp_path,
                               fetch=lambda p: [_binance_oi(JAN, 100, 0)])
    assert counts == {"BTC": 1}

    def boom(params):
        raise AssertionError("should not fetch on store hit")

    prov = load_oi(["BTC"], "1h", JAN, JAN + H1, store_root=tmp_path, fetch=boom)
    assert prov.open_interest("BTC", JAN) == 100


def test_normalize_oi_empty():
    assert normalize_oi(pd.DataFrame(columns=OI_COLUMNS)).empty


def test_snapshot_oi_hl_computes_value_via_markpx():
    from hlbot.data.open_interest import snapshot_oi_hl
    meta = {"universe": [{"name": "BTC"}, {"name": "ETH"}]}
    ctxs = [{"openInterest": "100", "markPx": "60000"},
            {"openInterest": "200", "oraclePx": "3000"}]  # ETH falls back to oraclePx
    out = snapshot_oi_hl(["BTC", "ETH"], post=lambda b: [meta, ctxs])
    assert out["BTC"] == (100.0, 100.0 * 60000)
    assert out["ETH"] == (200.0, 200.0 * 3000)


def test_collector_collect_once_appends(tmp_path):
    from hlbot.data.oi_collector import collect_once
    from hlbot.data.open_interest import OIStore
    meta = {"universe": [{"name": "BTC"}, {"name": "SOL"}]}
    ctxs = [{"openInterest": "10", "markPx": "60000"},
            {"openInterest": "20", "markPx": "150"}]
    n = collect_once(["BTC", "SOL"], str(tmp_path), now_ms=JAN,
                     post=lambda b: [meta, ctxs])
    assert n == 2
    store = OIStore(tmp_path, source="hyperliquid")
    btc = store.read("BTC")
    assert btc.iloc[0]["ts"] == JAN and btc.iloc[0]["oi"] == 10.0
    assert btc.iloc[0]["oi_value"] == 10.0 * 60000
