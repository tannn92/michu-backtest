"""Unit tests for `hlbot/signals/rare_setups.py` (campaign `research/rare-setups-2026-09`).

Each detector must fire on a hand-built series that contains its setup by construction, must NOT
fire on a flat or a monotone series, and must be CAUSAL — truncating the frame at bar i cannot
change the decision at bar i. No network, no data files.
"""
from __future__ import annotations

import socket

import numpy as np
import pandas as pd
import pytest

from hlbot.signals import rare_setups as RS
from hlbot.signals.levels import LevelConfig
from hlbot.signals.models import LONG

TS0 = 1_577_836_800_000          # 2020-01-01 UTC
DAY = 86_400_000


def frame(close, vol=None, hl: float = 0.01) -> pd.DataFrame:
    """OHLCV daily frame from a close path: open = previous close, high/low = +-hl around it."""
    c = np.asarray(close, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame({
        "ts": TS0 + DAY * np.arange(len(c)),
        "open": o,
        "high": np.maximum(o, c) * (1 + hl),
        "low": np.minimum(o, c) * (1 - hl),
        "close": c,
        "volume": np.ones(len(c)) if vol is None else np.asarray(vol, dtype=float),
    })


# --------------------------------------------------------------------------- fixtures
def f_s1() -> tuple[pd.DataFrame, int]:
    """Established uptrend (+20% run), then the FIRST pullback touching the SMA200."""
    c = np.concatenate([np.linspace(80, 100, 120), np.linspace(100, 190, 180),
                        [136.0], np.full(3, 138.0)])
    return frame(c), 300


def f_s2() -> tuple[pd.DataFrame, int]:
    """400 volatile bars, then a 40-bar dead-flat range (lowest-decile width), then the break."""
    c = np.concatenate([100 + 20 * np.sin(np.arange(400) / 7.0), np.full(40, 100.0), [125.0]])
    return frame(c, hl=0.002), 440


def f_s3() -> tuple[pd.DataFrame, int]:
    """A rise, then 160 bars unable to make a new 20-week high, then one that does."""
    c = np.concatenate([np.linspace(100, 150, 200), np.full(160, 140.0), [170.0]])
    return frame(c), 360


def f_s4() -> tuple[pd.DataFrame, int]:
    """A 60-bar trading range, a spike below its support, then a close back above it and VAL."""
    c = np.concatenate([np.full(250, 100.0), 100 + 5 * np.sin(np.arange(58) / 3.0),
                        [88.0], [102.0]])
    v = np.concatenate([np.ones(308), [4.0], [2.0]])
    return frame(c, v), 309


def f_s5() -> tuple[pd.DataFrame, int]:
    """-9% on 5x volume, then a close back inside the pre-crash day's range."""
    c = np.concatenate([np.full(300, 100.0), [91.0, 99.0], np.full(5, 99.0)])
    v = np.concatenate([np.ones(300), [5.0, 1.0], np.ones(5)])
    return frame(c, v), 301


def f_s6() -> tuple[pd.DataFrame, int]:
    """100 bars below the SMA200, then a cross that holds three closes."""
    c = np.concatenate([np.full(200, 100.0), np.linspace(100, 80, 100),
                        [130.0, 132.0, 134.0]])
    return frame(c), 302


def f_s7() -> tuple[pd.DataFrame, int]:
    """Uptrend, one close below the 60-day low, reclaimed on the next bar."""
    c = np.concatenate([np.linspace(60, 150, 300), np.full(60, 150.0), [120.0, 152.0]])
    return frame(c), 361


FIXTURES = {"S1": f_s1, "S2": f_s2, "S3": f_s3, "S4": f_s4,
            "S5": f_s5, "S6": f_s6, "S7": f_s7}


# --------------------------------------------------------------------------- tests
@pytest.mark.parametrize("setup", sorted(FIXTURES))
def test_detector_fires_on_its_own_fixture_and_only_there(setup):
    df, bar = FIXTURES[setup]()
    idx = np.flatnonzero(RS.detect(setup, df, df, "1d"))
    assert list(idx) == [bar], f"{setup} fired at {list(idx)}, expected [{bar}]"


@pytest.mark.parametrize("setup", sorted(FIXTURES))
@pytest.mark.parametrize("kind", ["flat", "monotone_up", "monotone_down"])
def test_detector_silent_on_featureless_series(setup, kind):
    c = {"flat": np.full(600, 100.0),
         "monotone_up": np.linspace(50, 250, 600),
         "monotone_down": np.linspace(250, 50, 600)}[kind]
    df = frame(c)
    assert not RS.detect(setup, df, df, "1d").any()


@pytest.mark.parametrize("setup", sorted(FIXTURES))
def test_detector_is_causal(setup):
    """Truncating the frame right after bar i must not change the decision at bar i."""
    df, bar = FIXTURES[setup]()
    full = RS.detect(setup, df, df, "1d")
    for i in (bar - 1, bar, bar + 1):
        if i < 0 or i >= len(df):
            continue
        cut = df.iloc[: i + 1].reset_index(drop=True)
        assert bool(RS.detect(setup, cut, cut, "1d")[-1]) == bool(full[i]), f"{setup} bar {i}"


@pytest.mark.parametrize("setup", sorted(FIXTURES))
def test_future_bars_cannot_change_a_past_signal(setup):
    """Appending arbitrary future bars leaves every earlier decision untouched."""
    df, bar = FIXTURES[setup]()
    before = RS.detect(setup, df, df, "1d")
    tail = frame(np.full(40, float(df["close"].iloc[-1]) * 3.0))
    tail["ts"] = df["ts"].iloc[-1] + DAY * np.arange(1, 41)
    ext = pd.concat([df, tail], ignore_index=True)
    after = RS.detect(setup, ext, ext, "1d")
    assert (after[: len(df)] == before).all()


def test_every_model_is_long_only_tagged_and_has_a_stop_lookback():
    models = RS.rare_models()
    assert len(models) == 7
    for m in models:
        assert m.setup in RS.MASKS
        assert m.setup in RS.STOP_DAYS
        assert m.status_tag and m.status_tag.startswith("lab:")
        assert m.with_trend is False          # each detector carries its own regime test
        assert set(m.intervals) <= {"1d", "4h"}


def test_model_emits_a_long_signal_with_a_structural_stop_and_the_exit_plan():
    df, _ = f_s6()
    model = RS.S6RegimeFlip(cfg=LevelConfig(mode="atr"))
    sig = model.evaluate("BTC", "1d", {"1d": df}, now_ms=TS0)
    assert sig is not None
    assert sig.side == LONG
    assert sig.stop < sig.entry
    assert sig.r_price > 0
    assert "trailing 3×ATR" in sig.reason
    assert sig.model_status_tag.startswith("lab: KILLED")
    # and it must NOT fire on the bar before the setup completes
    assert model.evaluate("BTC", "1d", {"1d": df.iloc[:-1]}, now_ms=TS0) is None


def test_detectors_do_no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    for setup, fx in FIXTURES.items():
        df, _ = fx()
        RS.detect(setup, df, df, "1d")


def test_bars_per_day_conversion_matches_the_frozen_convention():
    assert RS.BARS_PER_DAY == {"1d": 1, "4h": 6}
    assert RS.STOP_DAYS == {"S1": 10, "S2": 20, "S3": 20, "S4": 10,
                            "S5": 3, "S6": 20, "S7": 3}
