"""hlbot.signals.confluence — the 50-detector reversal checklist.

Three things are worth testing and nothing else is: (1) CAUSALITY — appending future bars
must not change a single past detector value; (2) FIDELITY — the vectorised detectors must
equal the scalar reference implementations in `hlbot/strategies/` that the lab already
trusts; (3) the score / chain / model plumbing. No network, no files.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from hlbot.signals.confluence import (
    IDS,
    MAX_SCORE,
    SPECS,
    WEIGHTS,
    ConfluenceModel,
    _pivots_lv,
    _sw,
    compute,
    ordered_chain,
    score,
)
from hlbot.signals.levels import KIND_SWING_HIGH, KIND_SWING_LOW, LevelConfig, fractal_pivots
from hlbot.strategies import candles as cd
from hlbot.strategies import structure as st
from hlbot.strategies.indicators import rsi

H1 = 3_600_000
D1 = 86_400_000
T0 = 1_700_000_000_000 - (1_700_000_000_000 % D1)


def _walk(n: int = 1400, seed: int = 7, step: int = H1, start: int = T0) -> pd.DataFrame:
    """Deterministic OHLCV random walk with fat-ish wicks and bursty volume."""
    rng = np.random.default_rng(seed)
    close = 100.0 * np.exp(np.cumsum(rng.normal(0, 0.006, n)))
    open_ = np.r_[close[0], close[:-1]]
    wick = np.abs(rng.normal(0, 0.004, n)) * close
    high = np.maximum(open_, close) + wick
    low = np.minimum(open_, close) - np.abs(rng.normal(0, 0.004, n)) * close
    vol = np.exp(rng.normal(0, 0.7, n)) * 1000
    return pd.DataFrame({"ts": start + np.arange(n) * step, "open": open_, "high": high,
                         "low": low, "close": close, "volume": vol})


# ------------------------------------------------------------------ (1) causality

@pytest.mark.parametrize("cut", [900, 1100, 1399])
def test_no_lookahead_appending_future_bars_changes_nothing(cut):
    df = _walk()
    full = compute(df)
    part = compute(df.iloc[:cut].reset_index(drop=True))
    for det in IDS:
        for side in ("bull", "bear"):
            a = (full.bull if side == "bull" else full.bear)[det][:cut]
            b = (part.bull if side == "bull" else part.bear)[det]
            assert np.array_equal(a, b), f"{det}/{side} changed when future bars appended"


def test_score_and_chain_are_causal_too():
    df = _walk()
    cut = 1000
    full, part = compute(df), compute(df.iloc[:cut].reset_index(drop=True))
    for side in ("bull", "bear"):
        assert np.array_equal(score(full, side)[:cut], score(part, side))
        assert np.array_equal(ordered_chain(full, side)[:cut], ordered_chain(part, side))


# ------------------------------------------------------------------ (2) fidelity

def test_swings_match_structure_find_swings():
    df = _walk(600, seed=3)
    for left, right in ((3, 3), (5, 5)):
        is_h, is_l = _sw(df["high"].to_numpy(float), df["low"].to_numpy(float), left, right)
        ref = st.find_swings(df, left, right)
        assert sorted(np.flatnonzero(is_h).tolist()) == \
            sorted(s.idx for s in ref if s.kind == "high")
        assert sorted(np.flatnonzero(is_l).tolist()) == \
            sorted(s.idx for s in ref if s.kind == "low")


def test_pivots_match_levels_fractal_pivots():
    df = _walk(600, seed=11)
    is_h, is_l = _pivots_lv(df["high"].to_numpy(float), df["low"].to_numpy(float), 3)
    ref = fractal_pivots(df, 3)
    ts = df["ts"].to_numpy()
    assert sorted(int(x) for x in ts[is_h]) == \
        sorted(lv.ts for lv in ref if lv.kind == KIND_SWING_HIGH)
    assert sorted(int(x) for x in ts[is_l]) == \
        sorted(lv.ts for lv in ref if lv.kind == KIND_SWING_LOW)


@pytest.mark.parametrize("det,ref_bull,ref_bear", [
    ("B01", cd.bullish_engulfing, cd.bearish_engulfing),
    ("B02", cd.bullish_pinbar, cd.bearish_pinbar),
    ("C06", cd.morning_star, cd.evening_star),
])
def test_candle_detectors_match_hlbot_strategies_candles(det, ref_bull, ref_bear):
    df = _walk(500, seed=5)
    f = compute(df)
    for i in range(3, len(df)):
        window = df.iloc[:i + 1]
        assert bool(f.bull[det][i]) == bool(ref_bull(window)), f"{det} bull @{i}"
        assert bool(f.bear[det][i]) == bool(ref_bear(window)), f"{det} bear @{i}"


def test_liquidity_sweep_matches_structure_swept_low_high():
    df = _walk(500, seed=13)
    f = compute(df)
    for i in range(60, len(df)):
        w = df.iloc[:i + 1]
        lo_sw = st.last_swing(w.iloc[:i + 1 - 0], "low", left=3, right=3)
        hi_sw = st.last_swing(w, "high", left=3, right=3)
        exp_b = bool(lo_sw is not None and st.swept_low(w, lo_sw.price))
        exp_s = bool(hi_sw is not None and st.swept_high(w, hi_sw.price))
        assert bool(f.bull["A06"][i]) == exp_b, f"A06 bull @{i}"
        assert bool(f.bear["A06"][i]) == exp_s, f"A06 bear @{i}"


def test_rsi_divergence_matches_the_shipped_strategy_logic():
    """A07 must reproduce `hlbot/strategies/rsi_divergence.py`: fire only on the bar the
    newest pivot is freshly confirmed, RSI read at the pivot's own index, gap in [5, 60]."""
    df = _walk(700, seed=17)
    f = compute(df)
    r = rsi(df["close"], 14).to_numpy()
    for i in range(60, len(df)):
        w = df.iloc[:i + 1]
        sw = st.find_swings(w, 5, 5)
        fresh = len(w) - 1 - 5
        lows = [s for s in sw if s.kind == "low"]
        highs = [s for s in sw if s.kind == "high"]
        exp_b = exp_s = False
        if len(lows) >= 2 and lows[-1].idx == fresh:
            p1, p2 = lows[-2], lows[-1]
            gap = p2.idx - p1.idx
            exp_b = bool(5 <= gap <= 60 and p2.price < p1.price and r[p2.idx] > r[p1.idx])
        if len(highs) >= 2 and highs[-1].idx == fresh:
            p1, p2 = highs[-2], highs[-1]
            gap = p2.idx - p1.idx
            exp_s = bool(5 <= gap <= 60 and p2.price > p1.price and r[p2.idx] < r[p1.idx])
        assert bool(f.bull["A07"][i]) == exp_b, f"A07 bull @{i}"
        assert bool(f.bear["A07"][i]) == exp_s, f"A07 bear @{i}"


def test_volume_spike_matches_structure_volume_spike():
    df = _walk(300, seed=23)
    f = compute(df)
    green = (df["close"] > df["open"]).to_numpy()
    for i in range(30, len(df)):
        exp = st.volume_spike(df.iloc[:i + 1], 1.5, 20) and bool(green[i])
        assert bool(f.bull["B03"][i]) == exp, f"B03 @{i}"


# ------------------------------------------------------------------ (3) score / chain

def test_spec_table_is_the_frozen_50():
    assert len(SPECS) == 50
    assert [s.weight for s in SPECS].count(3) == 12
    assert [s.weight for s in SPECS].count(2) == 16
    assert [s.weight for s in SPECS].count(1) == 22        # 21 family-C + Z01
    assert MAX_SCORE == 90 == int(WEIGHTS.sum())


def test_score_is_the_weighted_or_over_the_window():
    df = _walk(400, seed=29)
    f = compute(df)
    m = f.matrix("bull")
    sc = score(f, "bull", 3)
    for t in (50, 123, 399):
        win = m[max(0, t - 2):t + 1].any(axis=0)
        assert sc[t] == int((win * WEIGHTS).sum())
    assert score(f, "bull", 1).max() <= sc.max()


def test_ordered_chain_matches_a_brute_force_reference():
    """Non-decreasing stage indices inside the K-bar window, final stage on bar t."""
    from hlbot.signals.confluence import CHAIN_STAGES, Fired

    rng = np.random.default_rng(3)
    n, k = 120, 20
    d = {s.id: rng.random(n) < 0.25 for s in SPECS}
    fired = Fired(bull=d, bear=d)
    got = ordered_chain(fired, "bull", k)
    stages = [np.logical_or.reduce([d[i] for i in grp]) for grp in CHAIN_STAGES]

    def brute(t: int) -> bool:
        """Greedy from the end: the LATEST feasible index for each earlier stage maximises
        i0, so the chain fits the K-window iff this i0 does."""
        if not stages[-1][t]:
            return False
        cur = t
        for arr in reversed(stages[:-1]):
            prev = next((u for u in range(cur, -1, -1) if arr[u]), None)
            if prev is None:
                return False
            cur = prev
        return cur >= t - k + 1

    assert [bool(x) for x in got] == [brute(t) for t in range(n)]


# ------------------------------------------------------------------ model plumbing

def _frames(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    d1 = df.iloc[::24].reset_index(drop=True).copy()
    d1["ts"] = (d1["ts"] // D1) * D1
    return {"1h": df, "1d": d1}


def test_model_emits_a_signal_with_the_score_and_the_status_tag():
    df = _walk(1400, seed=41)
    m = ConfluenceModel(threshold=6, cfg=LevelConfig(mode="atr"))
    fired = compute(df)
    sc = score(fired, "bull", 3)
    ss = score(fired, "bear", 3)
    hits = [i for i in range(320, len(df))
            if (sc[i] >= 6 > sc[i - 1]) != (ss[i] >= 6 > ss[i - 1])]
    assert hits, "fixture produced no threshold crossing"
    got = None
    for i in hits:
        got = m.evaluate("BTCUSDC", "1h", _frames(df.iloc[:i + 1].reset_index(drop=True)))
        if got is not None:
            break
    assert got is not None
    assert got.model == "confluence_reversal"
    assert got.model_status_tag == m.status_tag and "lab 2026-09" in got.model_status_tag
    assert got.reason.startswith("confluence ") and "/90" in got.reason
    assert any(s.id in got.reason for s in SPECS)
    assert got.side in ("LONG", "SHORT")
    assert m.params["threshold"] == 6 and m.params["w_bars"] == 3


def test_model_is_silent_below_the_threshold_and_during_warmup():
    df = _walk(1400, seed=41)
    assert ConfluenceModel(threshold=91, cfg=LevelConfig(mode="atr")).evaluate(
        "BTCUSDC", "1h", _frames(df)) is None
    assert ConfluenceModel(threshold=1, cfg=LevelConfig(mode="atr")).evaluate(
        "BTCUSDC", "1h", _frames(df.iloc[:100].reset_index(drop=True))) is None


def test_model_does_not_apply_the_with_trend_gate():
    assert ConfluenceModel().with_trend is False
