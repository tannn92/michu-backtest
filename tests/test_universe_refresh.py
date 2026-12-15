"""Binance research-universe weekly refresh (PM universe-weekly-refresh).

Offline: inject a fake klines fetch + a tmp store so tests never hit the network. Verifies
the universe is discovered from the store, latest bars append+merge (dedup on ts), a
re-run is idempotent, and one failing symbol does not abort the sweep.
"""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.store import ParquetStore
from hlbot.data.universe_refresh import discover_universe, refresh_once

_DAY = 86_400_000


def _bars(start_ts, n):
    ts = [start_ts + i * _DAY for i in range(n)]
    return pd.DataFrame({"ts": ts, "open": [1.0]*n, "high": [1.0]*n, "low": [1.0]*n,
                         "close": [float(i) for i in range(n)], "volume": [1.0]*n})


def _seed(store, sym, start_ts, n):
    store.write("binance", sym, "1d", _bars(start_ts, n))


def test_discover_universe_lists_symbols_with_tf(tmp_path):
    store = ParquetStore(str(tmp_path))
    _seed(store, "BTC", 0, 3)
    _seed(store, "ETH", 0, 3)
    # a symbol dir without the 1d tf must be ignored
    (tmp_path / "binance" / "XRP" / "1h").mkdir(parents=True)
    assert discover_universe(store, "1d") == ["BTC", "ETH"]


def test_refresh_appends_and_merges_new_bars(tmp_path):
    store = ParquetStore(str(tmp_path))
    _seed(store, "BTC", 0, 5)          # bars day0..day4
    # fetch returns raw klines [openTime, o,h,l,c, v, closeTime,...] from `startTime`
    def fetch(params):
        start = params["startTime"]
        out = []
        t = start
        while t <= 8 * _DAY:            # server has up to day8
            out.append([t, "1", "1", "1", str(t // _DAY), "1", t + _DAY - 1])
            t += _DAY
        return out
    counts = refresh_once(store, tf="1d", fetch=fetch, now_ms=9 * _DAY)
    d = store.read("binance", "BTC", "1d")
    assert d["ts"].tolist() == [i * _DAY for i in range(9)]   # day0..day8, no dup
    assert counts["BTC"] == 9
    assert d["ts"].is_monotonic_increasing and d["ts"].nunique() == 9


def test_refresh_is_idempotent(tmp_path):
    store = ParquetStore(str(tmp_path))
    _seed(store, "BTC", 0, 5)
    def fetch(params):
        start = params["startTime"]
        return [[t, "1", "1", "1", "1", "1", t + _DAY - 1]
                for t in range(start, 5 * _DAY, _DAY)]
    refresh_once(store, tf="1d", fetch=fetch, now_ms=5 * _DAY)
    n1 = len(store.read("binance", "BTC", "1d"))
    refresh_once(store, tf="1d", fetch=fetch, now_ms=5 * _DAY)
    assert len(store.read("binance", "BTC", "1d")) == n1 == 5   # no growth


def test_one_bad_symbol_does_not_abort_sweep(tmp_path):
    store = ParquetStore(str(tmp_path))
    _seed(store, "BTC", 0, 3)
    _seed(store, "ETH", 0, 3)
    def fetch(params):
        if params["symbol"] == "BTCUSDT":
            raise RuntimeError("network blip")
        return [[3 * _DAY, "1", "1", "1", "1", "1", 4 * _DAY - 1]]
    counts = refresh_once(store, tf="1d", fetch=fetch, now_ms=5 * _DAY)
    assert counts["BTC"] == 3          # kept prior rows, no crash
    assert counts["ETH"] == 4          # ETH still refreshed
    assert list(store.read("binance", "ETH", "1d").columns) == OHLCV_COLUMNS
