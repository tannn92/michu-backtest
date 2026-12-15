"""VN-equity daily loader (vnstock) → canonical OHLCV (PM stock-data-go P1).

Offline: inject a fake vnstock frame so tests never hit the network or need the optional
`vnstock` dep. Verifies the same canonical schema as crypto/US (ts epoch-ms UTC, ohlcv,
deduped/sorted) so the shared backtest loader reads VN uniformly.
"""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.stock_loader import fetch_vn_daily, fetch_vn_history, vn_history_to_frame


def _raw(times, closes):
    return pd.DataFrame({
        "time": pd.to_datetime(times),
        "open": closes, "high": [c + 1 for c in closes],
        "low": [c - 1 for c in closes], "close": closes,
        "volume": [1000 * (i + 1) for i in range(len(closes))],
    })


def test_vn_history_to_frame_canonical_schema_and_epoch_ms():
    out = vn_history_to_frame(_raw(["2020-01-02", "2020-01-03"], [55.0, 56.0]))
    assert list(out.columns) == OHLCV_COLUMNS
    assert out["ts"].tolist() == [1577923200000, 1578009600000]  # UTC midnight epoch-ms
    assert out["close"].tolist() == [55.0, 56.0]
    assert out["ts"].is_monotonic_increasing


def test_vn_history_dedup_and_sort():
    raw = _raw(["2020-01-03", "2020-01-02", "2020-01-03"], [56.0, 55.0, 56.5])
    out = vn_history_to_frame(raw)
    assert len(out) == 2                       # dup 2020-01-03 collapsed
    assert out["ts"].is_monotonic_increasing
    assert out.iloc[-1]["close"] == 56.5       # keep last for the dup date


def test_vn_history_empty_and_none():
    assert vn_history_to_frame(None).empty
    assert list(vn_history_to_frame(pd.DataFrame()).columns) == OHLCV_COLUMNS


def test_fetch_vn_daily_uses_injected_client():
    captured = {}

    def client(sym, start, end):
        captured["args"] = (sym, start, end)
        return _raw(["2021-06-01"], [80.0])

    out = fetch_vn_daily("VNM", start="2021-01-01", end="2021-12-31", client=client)
    assert captured["args"] == ("VNM", "2021-01-01", "2021-12-31")
    assert len(out) == 1 and out.iloc[0]["close"] == 80.0
    assert list(out.columns) == OHLCV_COLUMNS


def test_fetch_vn_history_passes_interval_to_client():
    captured = {}

    def client(sym, interval, start, end):
        captured["args"] = (sym, interval, start, end)
        return _raw(["2024-06-03 09:30:00", "2024-06-03 09:45:00"], [55.0, 55.5])

    out = fetch_vn_history("VNM", interval="15m", start="2024-06-01", end="2024-06-30",
                           client=client)
    assert captured["args"] == ("VNM", "15m", "2024-06-01", "2024-06-30")
    assert len(out) == 2 and list(out.columns) == OHLCV_COLUMNS
    assert out["ts"].is_monotonic_increasing  # intraday bars keep sub-day resolution
