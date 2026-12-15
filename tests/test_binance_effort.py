"""Binance modern-effort features — CVD from aggTrades (offline tests)."""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.data.binance_effort import (
    EFFORT_COLS,
    agg_trades_bar_delta,
    bar_delta_to_cvd,
    binance_vision_agg_url,
    binance_vision_oi_url,
    build_effort,
    combine_bar_deltas,
    fetch_binance_funding_api,
    fetch_binance_vision_agg,
    fetch_binance_vision_oi_day,
    funding_to_bar_grid,
    oi_metrics_bar,
    parse_agg_trades,
    parse_binance_funding,
    parse_oi_metrics,
)

H1 = 3_600_000
T0 = 1_704_067_200_000  # 2024-01-01 00:00:00 UTC

# headerless aggTrades: aggId,price,qty,firstId,lastId,ts(ms),isBuyerMaker,isBestMatch
AGG = "\n".join([
    f"1,42000.0,0.5,10,11,{T0 + 1000},false,true",    # buyerMaker=false → taker BUYS → +0.5
    f"2,42010.0,0.3,12,13,{T0 + 2000},true,true",     # buyerMaker=true  → taker SELLS → -0.3
    f"3,42020.0,1.0,14,15,{T0 + H1 + 5},false,true",  # next bar → +1.0
])


def test_parse_agg_trades():
    df = parse_agg_trades(AGG)
    assert list(df.columns) == ["ts", "price", "qty", "is_buyer_maker"]
    assert len(df) == 3 and df["ts"].iloc[0] == T0 + 1000
    assert df["is_buyer_maker"].tolist() == [False, True, False]
    assert df["qty"].iloc[1] == 0.3 and df["price"].iloc[0] == 42000.0


def test_bar_delta_signs_and_buckets():
    bd = agg_trades_bar_delta(parse_agg_trades(AGG), "1h")
    assert bd["ts"].tolist() == [T0, T0 + H1]           # floored to bar-open
    assert bd["cvd_delta"].iloc[0] == pytest.approx(0.2)  # +0.5 −0.3
    assert bd["cvd_delta"].iloc[1] == pytest.approx(1.0)


def test_combine_deltas_sums_per_bar():
    a = pd.DataFrame({"ts": [T0, T0 + H1], "cvd_delta": [0.2, 1.0]})       # BTCUSDT
    b = pd.DataFrame({"ts": [T0, T0 + 2 * H1], "cvd_delta": [0.5, -0.4]})  # BTCFDUSD
    c = combine_bar_deltas([a, b])
    assert c["ts"].tolist() == [T0, T0 + H1, T0 + 2 * H1]
    assert c.set_index("ts")["cvd_delta"].to_dict() == pytest.approx(
        {T0: 0.7, T0 + H1: 1.0, T0 + 2 * H1: -0.4})


def test_bar_delta_to_cvd_cumsum_sorted():
    d = pd.DataFrame({"ts": [T0 + H1, T0, T0 + 2 * H1], "cvd_delta": [1.0, 0.2, -0.5]})
    out = bar_delta_to_cvd(d)
    assert out["ts"].tolist() == [T0, T0 + H1, T0 + 2 * H1]   # sorted
    assert out["cvd_delta"].tolist() == pytest.approx([0.2, 1.0, -0.5])
    assert out["cvd"].tolist() == pytest.approx([0.2, 1.2, 0.7])  # cumulative


def test_parse_agg_trades_normalizes_microsecond_ts():
    # Binance switched newer aggTrades dumps to MICROSECOND timestamps (16-digit);
    # they must be normalized to epoch-ms or bar-flooring explodes.
    us = (T0 + 1000) * 1000  # microseconds
    df = parse_agg_trades(f"1,42000.0,0.5,10,11,{us},false,true")
    assert df["ts"].iloc[0] == T0 + 1000
    bd = agg_trades_bar_delta(df, "1h")
    assert bd["ts"].tolist() == [T0]           # one bar, not thousands


def test_parse_empty_returns_empty():
    df = parse_agg_trades("")
    assert list(df.columns) == ["ts", "price", "qty", "is_buyer_maker"] and df.empty
    assert agg_trades_bar_delta(df, "1h").empty


# --- OI futures metrics -------------------------------------------------------
M5 = 300_000
_OI_HEADER = ("create_time,symbol,sum_open_interest,sum_open_interest_value,"
              "count_toptrader_long_short_ratio,sum_toptrader_long_short_ratio,"
              "count_long_short_ratio,sum_taker_long_short_vol_ratio")


def _dt(ms: int) -> str:
    return pd.Timestamp(ms, unit="ms", tz="UTC").strftime("%Y-%m-%d %H:%M:%S")


def _oi_row(ms, oi, oiv, ls, taker):
    return f"{_dt(ms)},BTCUSDT,{oi},{oiv},2.0,2.1,{ls},{taker}"


OI_CSV = "\n".join([
    _OI_HEADER,
    _oi_row(T0, 1000, 42_000_000, 1.5, 0.9),
    _oi_row(T0 + M5, 1010, 42_400_000, 1.6, 1.1),   # same bar T0 (last wins)
    _oi_row(T0 + H1, 1050, 44_000_000, 1.4, 0.8),   # next bar
])


def test_parse_oi_metrics():
    df = parse_oi_metrics(OI_CSV)
    assert list(df.columns) == ["ts", "oi", "oi_value", "ls_ratio", "taker_ratio"]
    assert df["ts"].tolist() == [T0, T0 + M5, T0 + H1]
    assert df["oi"].iloc[0] == 1000.0 and df["oi_value"].iloc[2] == 44_000_000.0
    assert df["ls_ratio"].iloc[1] == 1.6 and df["taker_ratio"].iloc[0] == 0.9


def test_oi_metrics_bar_last_in_bar_and_delta():
    bar = oi_metrics_bar(parse_oi_metrics(OI_CSV), "1h")
    assert bar["ts"].tolist() == [T0, T0 + H1]
    assert bar["oi"].tolist() == pytest.approx([1010.0, 1050.0])   # last reading in bar
    assert bar["oi_value"].tolist() == pytest.approx([42_400_000.0, 44_000_000.0])
    assert bar["oi_delta"].tolist() == pytest.approx([0.0, 40.0])  # first bar delta 0
    assert bar["ls_ratio"].tolist() == pytest.approx([1.6, 1.4])
    assert bar["taker_ratio"].tolist() == pytest.approx([1.1, 0.8])


# --- Funding (fapi/v1/fundingRate, every 8h) ---------------------------------
FUND = [
    {"symbol": "BTCUSDT", "fundingTime": T0 - 1, "fundingRate": "0.00010"},
    {"symbol": "BTCUSDT", "fundingTime": T0 + 4 * H1, "fundingRate": "0.00020"},
]


def test_parse_binance_funding():
    df = parse_binance_funding(FUND)
    assert df["ts"].tolist() == [T0 - 1, T0 + 4 * H1]
    assert df["funding"].iloc[0] == pytest.approx(0.00010)
    assert list(df.columns) == ["ts", "funding"]


def test_funding_ffill_to_bars_no_lookahead():
    df = parse_binance_funding(FUND)
    bars = [T0, T0 + H1, T0 + 4 * H1, T0 + 5 * H1]
    out = funding_to_bar_grid(df, bars)
    assert out["ts"].tolist() == bars
    # each bar carries the last funding at/before its open (no-lookahead)
    assert out["funding"].tolist() == pytest.approx([0.0001, 0.0001, 0.0002, 0.0002])


def test_funding_before_first_rate_is_nan_then_empty_safe():
    df = parse_binance_funding(FUND)
    out = funding_to_bar_grid(df, [T0 - 10 * H1])   # before any funding
    assert pd.isna(out["funding"].iloc[0])
    assert funding_to_bar_grid(parse_binance_funding([]), [T0]).empty is False


# --- download plumbing + orchestration ---------------------------------------
def _zip(name: str, content: str) -> bytes:
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, content)
    return buf.getvalue()


def test_binance_vision_urls():
    assert binance_vision_agg_url("BTCUSDT", 2024, 1).endswith(
        "spot/monthly/aggTrades/BTCUSDT/BTCUSDT-aggTrades-2024-01.zip")
    assert binance_vision_oi_url("BTCUSDT", "2024-01-01").endswith(
        "futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-2024-01-01.zip")


def test_fetch_agg_month_unzips_and_parses():
    zb = _zip("BTCUSDT-aggTrades-2024-01.csv", AGG)
    df = fetch_binance_vision_agg("BTCUSDT", 2024, 1, get=lambda url: zb)
    assert len(df) == 3 and df["is_buyer_maker"].tolist() == [False, True, False]


def test_fetch_oi_day_unzips_and_parses():
    zb = _zip("BTCUSDT-metrics-2024-01-01.csv", OI_CSV)
    df = fetch_binance_vision_oi_day("BTCUSDT", "2024-01-01", get=lambda url: zb)
    assert list(df.columns) == ["ts", "oi", "oi_value", "ls_ratio", "taker_ratio"]
    assert df["oi"].iloc[0] == 1000.0


def test_build_effort_end_to_end_1h():
    eff = build_effort([parse_agg_trades(AGG)], parse_oi_metrics(OI_CSV), FUND, "1h")
    assert list(eff.columns) == EFFORT_COLS
    assert eff["ts"].tolist() == [T0, T0 + H1]
    assert eff["cvd"].tolist() == pytest.approx([0.2, 1.2])
    assert eff["oi"].tolist() == pytest.approx([1010.0, 1050.0])
    assert eff["funding"].iloc[0] == pytest.approx(0.0001)   # ffilled from T0-1


def test_build_effort_combines_two_pairs():
    # BTCUSDT + BTCFDUSD summed → cvd_delta doubles when both carry same trades.
    eff = build_effort([parse_agg_trades(AGG), parse_agg_trades(AGG)],
                       parse_oi_metrics(OI_CSV), FUND, "1h")
    assert eff["cvd_delta"].iloc[0] == pytest.approx(0.4)     # 0.2 + 0.2


def test_agg_url_daily_vs_monthly():
    assert binance_vision_agg_url("BTCUSDT", 2024, 1, day=5).endswith(
        "spot/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-2024-01-05.zip")
    assert "monthly" in binance_vision_agg_url("BTCUSDT", 2024, 1)


def test_fetch_funding_api_paginates():
    page1 = [{"symbol": "BTCUSDT", "fundingTime": T0 + i * H1, "fundingRate": "0.0001"}
             for i in range(1000)]
    page2 = [{"symbol": "BTCUSDT", "fundingTime": T0 + 1000 * H1, "fundingRate": "0.0002"}]
    calls = []

    def fake_get_json(url):
        calls.append(url)
        return page1 if len(calls) == 1 else page2

    rows = fetch_binance_funding_api("BTCUSDT", T0, T0 + 2000 * H1, get_json=fake_get_json)
    assert len(rows) == 1001 and len(calls) == 2   # paged until a short page
    assert rows[-1]["fundingRate"] == "0.0002"
