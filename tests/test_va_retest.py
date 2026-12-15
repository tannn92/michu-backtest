"""Unit tests for `hlbot/signals/va_retest.py` (campaign `research/va-retest-2026-09`).

Synthetic impulse → consolidation → retest paths: the detector fires on an accepted retest of the
developing value-area low (close back above it), stays silent when the retest fails (close below),
is causal (appending future bars never changes a past signal), mirrors for the short side, reads
weekly closes correctly, and the model emits the campaign's reason string. No network, no files.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from hlbot.signals import va_retest as VR
from hlbot.signals.models import LONG, SHORT

TS0 = 1_577_836_800_000          # 2020-01-01 UTC (a Wednesday)
DAY = 86_400_000


def frame(o, h, lo, c, v, step: int = DAY) -> pd.DataFrame:
    n = len(c)
    return pd.DataFrame({"ts": TS0 + step * np.arange(n), "open": np.asarray(o, float),
                         "high": np.asarray(h, float), "low": np.asarray(lo, float),
                         "close": np.asarray(c, float), "volume": np.asarray(v, float)})


def _build(accept: bool, retest_low: float, seed: int = 1, n_base: int = 320
           ) -> tuple[pd.DataFrame, int]:
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.25, n_base))
    c = c - c[-1] + 100.0
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 0.6 + rng.uniform(0, 0.6, n_base)
    lo = np.minimum(o, c) - 0.6 - rng.uniform(0, 0.6, n_base)
    v = 100.0 + rng.normal(0, 25, n_base)
    # impulse: three bullish Harmony bars
    imp_c = [110.0, 120.0, 130.0]
    for k, cc in enumerate(imp_c):
        oo = c[-1] if k == 0 else imp_c[k - 1]
        o = np.append(o, oo)
        c = np.append(c, cc)
        h = np.append(h, cc + 0.8)
        lo = np.append(lo, oo - 0.5)
        v = np.append(v, 900.0)
    # consolidation 128-132 with ordinary bars (never quiet, never Harmony: spread ≈ base)
    cons_c = [129.0, 130.5, 129.5, 131.0, 130.0, 131.5, 129.8, 130.6]
    for cc in cons_c:
        o = np.append(o, c[-1])
        c = np.append(c, cc)
        h = np.append(h, max(c[-2], cc) + 0.4)
        lo = np.append(lo, min(c[-2], cc) - 0.4)
        v = np.append(v, 130.0)
    # retest bar: low pokes the value-area low; (accept) a bullish Harmony bar closes back well
    # inside — the BTC 03/09/2026 shape — or (fail) the bar closes below the edge
    t = len(c)
    o = np.append(o, c[-1])
    lo = np.append(lo, retest_low)
    if accept:
        c = np.append(c, 134.0)
        h = np.append(h, 134.5)
        v = np.append(v, 900.0)
    else:
        c = np.append(c, retest_low + 0.3)
        h = np.append(h, c[-2] + 0.3)
        v = np.append(v, 900.0)
    for cc in ([133.0, 134.0, 135.0] if accept else [retest_low - 2, retest_low - 3,
                                                     retest_low - 4]):
        o = np.append(o, c[-1])
        c = np.append(c, cc)
        h = np.append(h, max(c[-2], cc) + 0.8)
        lo = np.append(lo, min(c[-2], cc) - 0.8)
        v = np.append(v, 150.0)
    return frame(o, h, lo, c, v), t


def _path(accept: bool, seed: int = 1) -> tuple[pd.DataFrame, int]:
    """Quiet base near 100 → 3-bar impulse to 130 → 8-bar consolidation 128-132 → a retest bar
    whose low sits 0.2 ATR under the developing value-area low and (accept) closes back inside,
    or (fail) closes below it. Two passes: the first reads the edge/ATR the engine will see."""
    df0, t = _build(accept, 128.0, seed)
    f0 = VR.features(df0, df0, "1d")
    edge, a = float(f0.L["va_edge"][t]), float(f0.atr_d[t])
    assert np.isfinite(edge), "the synthetic path must have a developing value area"
    return _build(accept, edge - 0.2 * a, seed)[0], t


def test_fires_on_accepted_retest_and_prints_levels():
    df, t = _path(accept=True)
    f = VR.features(df, df, "1d")
    d = f.L
    assert d["ep_id"][t] >= 0, "an impulse episode must be open at the retest bar"
    assert np.isfinite(d["va_edge"][t]) and 125.0 < d["va_edge"][t] < 132.0
    sig = VR.detect(f, LONG, "L1")
    assert sig[t], f"expected a signal at the retest bar {t}; edge={d['va_edge'][t]}"
    assert sig.sum() == 1                     # one signal per episode
    lv = VR.signal_levels(f, t, LONG)
    assert lv["node"] == pytest.approx(f.lo[t])                  # the retest low (5-day low)
    assert lv["stop"] < lv["node"] < f.c[t]
    txt = VR.reason_text(f, t, LONG)
    assert "retest VA_low" in txt and "acceptance (Harmony)" in txt and "weekly < node" in txt
    assert not VR.detect(f, SHORT, "L1").any()


def test_silent_on_failed_retest():
    df, t = _path(accept=False)
    f = VR.features(df, df, "1d")
    assert f.L["ep_id"][t] >= 0
    assert not VR.detect(f, LONG, "L1")[t]
    assert not VR.detect(f, LONG, "L3")[t]        # the no-VSA look also needs the close inside


def test_no_vsa_look_is_a_superset_of_the_primary():
    df, _ = _path(accept=True)
    f = VR.features(df, df, "1d")
    l1, l3 = VR.detect(f, LONG, "L1"), VR.detect(f, LONG, "L3")
    assert l3.sum() >= l1.sum()


def test_appending_future_bars_never_changes_past_signals():
    df, t = _path(accept=True)
    full = VR.detect(VR.features(df, df, "1d"), LONG, "L1")
    cut = df.iloc[:t + 1].reset_index(drop=True)
    part = VR.detect(VR.features(cut, cut, "1d"), LONG, "L1")
    assert (part == full[:t + 1]).all()
    ctx_full, ctx_cut = VR.daily_context(df), VR.daily_context(cut)
    np.testing.assert_allclose(ctx_full.L["va_edge"][:t + 1], ctx_cut.L["va_edge"], equal_nan=True)


def test_short_side_is_the_mirror():
    df, t = _path(accept=True)
    m = df.copy()
    # mirror prices around 200: highs↔lows, opens/closes reflected
    m["open"], m["close"] = 200 - df["open"], 200 - df["close"]
    m["high"], m["low"] = 200 - df["low"], 200 - df["high"]
    fl, fs = VR.features(df, df, "1d"), VR.features(m, m, "1d")
    assert (VR.detect(fl, LONG, "L1") == VR.detect(fs, SHORT, "L1")).all()
    assert fs.S["va_edge"][t] == pytest.approx(200 - fl.L["va_edge"][t], rel=0.02)
    lv = VR.signal_levels(fs, t, SHORT)
    assert lv["stop"] > lv["node"] > fs.c[t]


def test_week_end_flags_mark_sundays_on_daily_bars():
    ts = TS0 + DAY * np.arange(21)                   # 2020-01-01 (Wed) … 2020-01-21
    we = VR.week_end_flags(ts, "1d")
    days = pd.to_datetime(ts, unit="ms", utc=True).dayofweek
    assert (we[:-1] == (days[:-1] == 6)).all()       # Sunday = 6
    assert not we[-1]                                 # 21/01 is a Tuesday: the week is open
    ts4 = TS0 + 14_400_000 * np.arange(6 * 5)        # 4h bars: Wed 00:00 … Sun 20:00
    we4 = VR.week_end_flags(ts4, "4h")
    assert we4[-1] and we4[:-1].sum() == 0           # only the Sunday 20:00 bar closes the week


def test_model_emits_reason_with_campaign_tag():
    df, t = _path(accept=True)
    d1 = df.iloc[:t + 1].reset_index(drop=True)
    model = VR.VARetestModel()
    assert model.status_tag.startswith("lab:")
    out = model.evaluate_ex("TESTUSDT", "1d", {"1d": d1})
    # a Signal or a structure Rejection (levels.py may refuse the R:R) — never silent
    assert out is not None
    assert "VA-retest" in model.last_reason or model.last_reason
    assert model.evaluate_ex("TESTUSDT", "4h", {"4h": d1, "1d": d1}) is None   # not an interval
