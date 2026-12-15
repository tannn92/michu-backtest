"""BacktestDataFeed.effort(symbol) — modern-effort aux frame aligned 1:1 to the
OHLCV grid for the runner seed (AUX-FRAME-CONTRACT §3/§4)."""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.binance_effort import EFFORT_COLS, EffortStore
from hlbot.data.feed import BacktestDataFeed
from hlbot.data.store import ParquetStore

D = 86_400_000
T0 = 1_704_067_200_000  # 2024-01-01 00:00 UTC


def _ohlcv(ts_list):
    return pd.DataFrame([(t, 1.0, 2.0, 0.5, 1.5, 10.0) for t in ts_list],
                        columns=OHLCV_COLUMNS)


def _effort(rows):
    # rows: list of dicts with a subset of EFFORT_COLS (must include ts)
    df = pd.DataFrame(rows)
    for c in EFFORT_COLS:
        if c not in df.columns:
            df[c] = float("nan")
    return df[EFFORT_COLS]


def test_effort_aligns_1to1_to_ohlcv_grid_nan_not_zero(tmp_path):
    ohlcv = ParquetStore(tmp_path)
    ohlcv.write("binance", "BTCUSDT", "1d", _ohlcv([T0, T0 + D, T0 + 2 * D]))
    eff = EffortStore(tmp_path)  # <root>/effort/...
    eff.write("BTCUSDT", "1d", _effort([
        {"ts": T0, "cvd": 1.0, "cvd_delta": 1.0},
        {"ts": T0 + D, "cvd": 3.0, "cvd_delta": 2.0},
    ]))

    feed = BacktestDataFeed(ohlcv, "binance", ["BTCUSDT"], "1d")
    out = feed.effort("BTCUSDT")

    assert list(out.columns) == EFFORT_COLS
    assert out["ts"].tolist() == [T0, T0 + D, T0 + 2 * D]  # 1:1 with OHLCV grid
    assert out["cvd"].iloc[0] == 1.0
    assert out["cvd"].iloc[1] == 3.0
    assert pd.isna(out["cvd"].iloc[2])  # OHLCV bar w/o effort → NaN, never 0


def test_effort_maps_canonical_symbol_to_pair(tmp_path):
    ohlcv = ParquetStore(tmp_path)
    ohlcv.write("binance", "BTC", "1d", _ohlcv([T0]))
    eff = EffortStore(tmp_path)
    eff.write("BTCUSDT", "1d", _effort([{"ts": T0, "cvd": 7.0}]))

    feed = BacktestDataFeed(ohlcv, "binance", ["BTC"], "1d")
    out = feed.effort("BTC")  # default map BTC -> BTCUSDT

    assert out["cvd"].iloc[0] == 7.0


def test_effort_none_when_no_ohlcv_grid(tmp_path):
    ohlcv = ParquetStore(tmp_path)
    eff = EffortStore(tmp_path)
    eff.write("BTCUSDT", "1d", _effort([{"ts": T0, "cvd": 1.0}]))
    feed = BacktestDataFeed(ohlcv, "binance", ["BTCUSDT"], "1d")
    assert feed.effort("BTCUSDT") is None  # no OHLCV for symbol → no grid


def test_effort_none_when_store_has_no_root(tmp_path):
    class _Rootless:
        def read(self, *a, **k):
            return _ohlcv([T0])

    feed = BacktestDataFeed(_Rootless(), "binance", ["BTCUSDT"], "1d")
    assert feed.effort("BTCUSDT") is None  # no effort store wireable


def test_effort_all_nan_when_no_effort_data_but_grid_exists(tmp_path):
    ohlcv = ParquetStore(tmp_path)
    ohlcv.write("binance", "BTCUSDT", "1d", _ohlcv([T0, T0 + D]))
    feed = BacktestDataFeed(ohlcv, "binance", ["BTCUSDT"], "1d")
    out = feed.effort("BTCUSDT")
    assert out["ts"].tolist() == [T0, T0 + D]  # still 1:1 grid
    assert out["cvd"].isna().all()  # neutral, NaN not zero


def test_explicit_effort_store_and_symbol_map_override(tmp_path):
    ohlcv = ParquetStore(tmp_path)
    ohlcv.write("binance", "XBT", "4h", _ohlcv([T0]))
    eff = EffortStore(tmp_path, source="effort")
    eff.write("MYPAIR", "4h", _effort([{"ts": T0, "cvd": 9.0}]))
    feed = BacktestDataFeed(
        ohlcv, "binance", ["XBT"], "4h",
        effort_store=eff, effort_symbols={"XBT": "MYPAIR"},
    )
    assert feed.effort("XBT")["cvd"].iloc[0] == 9.0
