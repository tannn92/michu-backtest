"""US stock daily loader (stooq) — Wyckoff native-habitat data (offline tests)."""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.stock_loader import (
    US_STOCK_UNIVERSE,
    daily_gap_report,
    fetch_stooq_daily,
    fetch_yf_daily,
    stooq_csv_to_frame,
    stooq_daily_url,
    stooq_symbol,
    yf_frame_to_ohlcv,
)

SAMPLE = """Date,Open,High,Low,Close,Volume
2020-01-02,323.54,324.89,322.53,324.87,59151200
2020-01-03,321.16,323.64,321.10,322.41,77709700
2020-01-06,320.49,323.73,320.36,323.64,55653900
"""


def _ms(d: str) -> int:
    return int(pd.Timestamp(d, tz="UTC").timestamp() * 1000)


def test_stooq_symbol_and_url():
    assert stooq_symbol("SPY") == "spy.us"
    assert stooq_daily_url("AAPL") == "https://stooq.com/q/d/l/?s=aapl.us&i=d"


def test_csv_to_frame_maps_and_sorts():
    df = stooq_csv_to_frame(SAMPLE)
    assert list(df.columns) == OHLCV_COLUMNS
    assert df["ts"].tolist() == [_ms("2020-01-02"), _ms("2020-01-03"), _ms("2020-01-06")]
    assert df["open"].iloc[0] == 323.54 and df["close"].iloc[0] == 324.87
    assert df["volume"].iloc[0] == 59151200.0
    assert df["ts"].is_monotonic_increasing


def test_csv_to_frame_drops_bad_rows_and_dedups():
    csv = (
        "Date,Open,High,Low,Close,Volume\n"
        "2020-01-02,1,2,0.5,1.5,100\n"
        "2020-01-02,1,2,0.5,1.6,110\n"   # duplicate date -> keep last
        "2020-01-03,N/D,N/D,N/D,N/D,N/D\n"  # non-numeric sentinel -> dropped
    )
    df = stooq_csv_to_frame(csv)
    assert df["ts"].tolist() == [_ms("2020-01-02")]
    assert df["close"].iloc[0] == 1.6  # last row wins on dup


def test_empty_and_nodata_csv_return_empty_frame():
    empty = stooq_csv_to_frame("Date,Open,High,Low,Close,Volume\n")
    assert list(empty.columns) == OHLCV_COLUMNS and empty.empty
    assert stooq_csv_to_frame("No data\n").empty       # stooq sentinel
    assert stooq_csv_to_frame("").empty


def test_fetch_stooq_daily_injected_get():
    df = fetch_stooq_daily("SPY", get=lambda url: SAMPLE)
    assert len(df) == 3 and df["ts"].is_monotonic_increasing


def test_universe_has_index_and_largecaps():
    assert "SPY" in US_STOCK_UNIVERSE and "QQQ" in US_STOCK_UNIVERSE
    assert {"AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "JPM", "XOM"} \
        <= set(US_STOCK_UNIVERSE)
    assert len(US_STOCK_UNIVERSE) >= 14


def test_daily_gap_report_flags_only_large_gaps():
    # Fri->Mon (3d weekend) must NOT flag; a two-week hole must.
    df = pd.DataFrame({
        "ts": [_ms("2020-01-03"), _ms("2020-01-06"), _ms("2020-01-20")],
        "open": [1, 1, 1], "high": [1, 1, 1], "low": [1, 1, 1],
        "close": [1, 1, 1], "volume": [1, 1, 1]})
    rep = daily_gap_report(df, max_gap_days=4)
    assert rep["rows"] == 3 and rep["dups"] == 0
    assert rep["large_gaps"] == 1 and rep["max_gap_days"] == 14


def test_ingest_stock_writes_source_stock(tmp_path):
    from hlbot.data.ingest import ingest_stock
    from hlbot.data.store import ParquetStore

    store = ParquetStore(tmp_path)
    counts = ingest_stock(store, ["SPY", "AAPL"], get=lambda url: SAMPLE)
    assert counts == {"SPY": 3, "AAPL": 3}
    back = store.read("stock", "SPY", "1d")
    assert len(back) == 3 and list(back.columns) == OHLCV_COLUMNS
    assert back["ts"].tolist() == [_ms("2020-01-02"), _ms("2020-01-03"), _ms("2020-01-06")]


def _fake_yf(dates: list[str], closes: list[float]) -> pd.DataFrame:
    """A yfinance-style frame: DatetimeIndex + MultiIndex (field, ticker) columns."""
    idx = pd.DatetimeIndex(pd.to_datetime(dates), name="Date")
    cols = pd.MultiIndex.from_tuples(
        [("Open", "SPY"), ("High", "SPY"), ("Low", "SPY"), ("Close", "SPY"), ("Volume", "SPY")])
    data = [[c - 1, c + 1, c - 2, c, 1000] for c in closes]
    return pd.DataFrame(data, index=idx, columns=cols)


def test_yf_frame_to_ohlcv_flattens_multiindex():
    out = yf_frame_to_ohlcv(_fake_yf(["2020-01-02", "2020-01-03"], [100.0, 101.0]))
    assert list(out.columns) == OHLCV_COLUMNS
    assert out["ts"].tolist() == [_ms("2020-01-02"), _ms("2020-01-03")]
    assert out["close"].tolist() == [100.0, 101.0]
    assert out["high"].iloc[0] == 101.0 and out["low"].iloc[0] == 98.0
    assert out["volume"].iloc[0] == 1000.0


def test_yf_frame_empty_inputs():
    assert yf_frame_to_ohlcv(None).empty
    assert yf_frame_to_ohlcv(pd.DataFrame()).empty


def test_fetch_yf_daily_injected_download():
    df = fetch_yf_daily("SPY", download=lambda sym, **k: _fake_yf(
        ["2020-01-02", "2020-01-03"], [100.0, 101.0]))
    assert len(df) == 2 and df["ts"].is_monotonic_increasing


def test_ingest_stock_yf_default_path(tmp_path):
    from hlbot.data.ingest import ingest_stock
    from hlbot.data.store import ParquetStore

    store = ParquetStore(tmp_path)
    counts = ingest_stock(store, ["SPY"], download=lambda sym, **k: _fake_yf(
        ["2020-01-02", "2020-01-03"], [100.0, 101.0]))
    assert counts == {"SPY": 2}
    assert len(store.read("stock", "SPY", "1d")) == 2
