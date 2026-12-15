"""EffortStore + assemble_effort — BTC modern-effort feed persistence (offline)."""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.data.binance_effort import (
    EFFORT_COLS,
    EffortStore,
    align_effort_to_grid,
    assemble_effort,
    read_effort,
)

H1 = 3_600_000
T0 = 1_704_067_200_000


def _cvd():
    return pd.DataFrame({"ts": [T0, T0 + H1], "cvd_delta": [0.2, 1.0], "cvd": [0.2, 1.2]})


def _oi():
    return pd.DataFrame({"ts": [T0, T0 + H1], "oi": [1010.0, 1050.0],
                         "oi_value": [1.0, 2.0], "oi_delta": [0.0, 40.0],
                         "ls_ratio": [1.6, 1.4], "taker_ratio": [1.1, 0.8]})


def _fund():
    return pd.DataFrame({"ts": [T0, T0 + H1], "funding": [0.0001, 0.0001]})


def test_assemble_effort_merges_on_ts():
    eff = assemble_effort(_cvd(), _oi(), _fund())
    assert list(eff.columns) == EFFORT_COLS
    assert eff["ts"].tolist() == [T0, T0 + H1]
    assert eff["cvd"].tolist() == pytest.approx([0.2, 1.2])
    assert eff["oi"].iloc[1] == 1050.0 and eff["funding"].iloc[0] == pytest.approx(0.0001)
    assert eff["ls_ratio"].iloc[0] == 1.6


def test_assemble_effort_outer_join_partial():
    # OI missing a bar the CVD has -> row kept, oi columns NaN (no data invented).
    cvd = pd.DataFrame({"ts": [T0, T0 + H1, T0 + 2 * H1],
                        "cvd_delta": [1, 1, 1], "cvd": [1, 2, 3]})
    eff = assemble_effort(cvd, _oi(), _fund())
    assert eff["ts"].tolist() == [T0, T0 + H1, T0 + 2 * H1]
    assert pd.isna(eff["oi"].iloc[2])


def test_effort_store_roundtrip_and_dedup(tmp_path):
    st = EffortStore(tmp_path)
    eff = assemble_effort(_cvd(), _oi(), _fund())
    n = st.write("BTCUSDT", "1h", eff)
    back = st.read("BTCUSDT", "1h")
    assert n == 2 and list(back.columns) == EFFORT_COLS
    assert back["cvd"].tolist() == pytest.approx([0.2, 1.2])
    st.write("BTCUSDT", "1h", eff)                 # idempotent on ts
    assert len(st.read("BTCUSDT", "1h")) == 2


def test_effort_store_read_window(tmp_path):
    st = EffortStore(tmp_path)
    st.write("BTCUSDT", "1h", assemble_effort(_cvd(), _oi(), _fund()))
    win = st.read("BTCUSDT", "1h", start=T0 + H1)   # half-open [start, end)
    assert win["ts"].tolist() == [T0 + H1]


def test_read_effort_convenience(tmp_path):
    EffortStore(tmp_path).write("BTCUSDT", "1h", assemble_effort(_cvd(), _oi(), _fund()))
    df = read_effort("BTCUSDT", "1h", root=tmp_path)
    assert list(df.columns) == EFFORT_COLS
    assert df["cvd"].tolist() == pytest.approx([0.2, 1.2])


def test_align_effort_to_grid_pads_nan_1to1(aux_grid=None):
    # AUX-FRAME-CONTRACT §3: 1:1 with the OHLCV ts grid, NaN where a bar is absent.
    eff = assemble_effort(_cvd(), _oi(), _fund())          # bars T0, T0+H1
    grid = [T0, T0 + H1, T0 + 2 * H1]                      # OHLCV has an extra bar
    out = align_effort_to_grid(eff, grid)
    assert out["ts"].tolist() == grid                     # exact same ts set, sorted
    assert list(out.columns) == EFFORT_COLS
    assert out["cvd"].iloc[0] == pytest.approx(0.2)
    assert pd.isna(out["cvd"].iloc[2]) and pd.isna(out["oi"].iloc[2])  # absent → NaN, not 0


def test_align_effort_to_grid_unsorted_grid(tmp_path):
    eff = assemble_effort(_cvd(), _oi(), _fund())
    out = align_effort_to_grid(eff, [T0 + H1, T0])        # unsorted input
    assert out["ts"].tolist() == [T0, T0 + H1]            # deterministic sort
