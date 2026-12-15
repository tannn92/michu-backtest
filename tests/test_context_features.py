"""Tests for Context.features() — the parallel effort aux-frame accessor (aux-frame contract)."""
from __future__ import annotations

import numpy as np

from hlbot.core.strategy import Context
from hlbot.core.types import EFFORT_COLUMNS, Candle


def _c(ts, cl=100.0):
    return Candle(symbol="BTC", ts=ts, timeframe="1d", open=cl, high=cl + 1,
                  low=cl - 1, close=cl, volume=1000.0)


def _eff(cvd=1.0):
    return {c: cvd if c == "cvd" else 0.0 for c in EFFORT_COLUMNS}


def test_features_all_nan_when_no_effort_supplied():
    ctx = Context()
    for i in range(5):
        ctx.append(_c(i * 86_400_000))          # OHLCV only, no effort
    f = ctx.features("BTC")
    assert list(f.columns) == EFFORT_COLUMNS
    assert len(f) == 5 and f["cvd"].isna().all()   # degrade to all-NaN, right length


def test_features_lockstep_aligned_with_history():
    ctx = Context()
    for i in range(4):
        ctx.append(_c(i * 86_400_000, cl=100.0 + i), effort=_eff(cvd=float(i)))
    f = ctx.features("BTC")
    h = ctx.history("BTC")
    assert len(f) == len(h) == 4
    assert list(f["cvd"]) == [0.0, 1.0, 2.0, 3.0]  # aux row k ↔ candle row k


def test_features_missing_keys_degrade_to_nan_not_zero():
    ctx = Context()
    ctx.append(_c(0), effort={"cvd": 5.0})         # only cvd supplied; others absent
    f = ctx.features("BTC")
    assert f["cvd"].iloc[0] == 5.0
    assert np.isnan(f["oi"].iloc[0])               # absent -> NaN, never fabricated 0


def test_features_lookback_and_copy():
    ctx = Context()
    for i in range(6):
        ctx.append(_c(i * 86_400_000), effort=_eff(cvd=float(i)))
    f = ctx.features("BTC", lookback=2)
    assert list(f["cvd"]) == [4.0, 5.0]            # last 2, aligned with history(lookback=2)
    f.loc[0, "cvd"] = -999.0                        # mutating the copy must not corrupt the buffer
    assert list(ctx.features("BTC", lookback=2)["cvd"]) == [4.0, 5.0]


def test_features_unknown_symbol_empty():
    ctx = Context()
    f = ctx.features("ETH")
    assert list(f.columns) == EFFORT_COLUMNS and len(f) == 0


def test_features_intermittent_effort_stays_lockstep():
    # QA hardening: effort present, then a bar with NO effort, then present again — the aux
    # buffer must stay 1:1 with history (the gap bar is a NaN row, not a dropped/shifted row).
    ctx = Context()
    ctx.append(_c(0), effort=_eff(cvd=1.0))
    ctx.append(_c(86_400_000))                     # NO effort for THIS bar (mid-stream gap)
    ctx.append(_c(2 * 86_400_000), effort=_eff(cvd=3.0))
    f = ctx.features("BTC")
    assert len(f) == ctx.bar_count("BTC") == 3     # 1:1 with history, no desync
    assert f["cvd"].iloc[0] == 1.0
    assert np.isnan(f["cvd"].iloc[1])              # gap bar -> NaN, correctly attributed
    assert f["cvd"].iloc[2] == 3.0


def test_features_effort_starting_late_pads_front():
    # effort begins AFTER some OHLCV-only bars (e.g. pre-2020 no OI) -> early bars pad NaN,
    # later bars carry effort, all right-aligned 1:1 with history.
    ctx = Context()
    ctx.append(_c(0))                              # OHLCV only (no effort yet)
    ctx.append(_c(86_400_000), effort=_eff(cvd=2.0))
    f = ctx.features("BTC")
    assert len(f) == 2
    assert np.isnan(f["cvd"].iloc[0]) and f["cvd"].iloc[1] == 2.0
