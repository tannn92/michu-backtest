"""Streaming daily effort backfill core — bounded RAM (discard ticks per day)."""
from __future__ import annotations

import pytest

from hlbot.data.binance_effort import (
    accumulate_day,
    effort_accumulator,
    finalize_effort,
    parse_agg_trades,
)

D = 86_400_000
H4 = 4 * 3_600_000
T0 = 1_704_067_200_000  # 2024-01-01 00:00 UTC


def _day(*rows: str) -> "object":
    return parse_agg_trades("\n".join(rows))


def test_stream_accumulate_finalize_cross_day_1d():
    acc = effort_accumulator(["1d"])
    day1 = _day(f"1,42000,0.5,1,1,{T0 + 1000},false,true",
                f"2,42000,0.2,2,2,{T0 + 2000},true,true")   # +0.5 −0.2 = +0.3
    day2 = _day(f"3,42000,1.0,3,3,{T0 + D + 1000},false,true")   # +1.0
    accumulate_day(acc, [day1], None, ["1d"])
    accumulate_day(acc, [day2], None, ["1d"])
    eff = finalize_effort(acc, "1d", [])
    assert eff["ts"].tolist() == [T0, T0 + D]
    assert eff["cvd_delta"].tolist() == pytest.approx([0.3, 1.0])
    assert eff["cvd"].tolist() == pytest.approx([0.3, 1.3])   # cumsum spans days


def test_stream_one_pass_buckets_both_1d_and_4h():
    acc = effort_accumulator(["1d", "4h"])
    day = _day(f"1,42000,1.0,1,1,{T0 + 1000},false,true",          # bar 4h #0, day #0
               f"2,42000,0.5,2,2,{T0 + H4 + 1000},false,true")     # bar 4h #1, same day
    accumulate_day(acc, [day], None, ["1d", "4h"])
    d1 = finalize_effort(acc, "1d", [])
    d4 = finalize_effort(acc, "4h", [])
    assert d1["cvd_delta"].tolist() == pytest.approx([1.5])         # whole day
    assert d4["ts"].tolist() == [T0, T0 + H4]
    assert d4["cvd_delta"].tolist() == pytest.approx([1.0, 0.5])    # split by 4h


def test_stream_combines_two_pairs_per_day():
    acc = effort_accumulator(["1d"])
    a = _day(f"1,42000,1.0,1,1,{T0 + 1000},false,true")            # BTCUSDT +1.0
    b = _day(f"9,42000,0.4,9,9,{T0 + 2000},false,true")            # BTCFDUSD +0.4
    accumulate_day(acc, [a, b], None, ["1d"])
    assert finalize_effort(acc, "1d", [])["cvd_delta"].iloc[0] == pytest.approx(1.4)
