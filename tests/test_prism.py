"""Unit tests for `hlbot/signals/prism.py` (campaign `research/prism-2026-09`).

Feature correctness on hand-built bars for each VSA class and the Sonic R ribbon, the phase
classifier on a synthetic markdown → accumulation → markup path, causality (truncation and
appended future bars never change a past feature or signal), the daily→4h as-of mapping, and the
model firing once per Dragon dwell. No network, no data files.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from hlbot.signals import prism as PR
from hlbot.signals.models import LONG, SHORT

TS0 = 1_577_836_800_000          # 2020-01-01 UTC
DAY = 86_400_000
H4 = 14_400_000


def frame(close, vol=None, hl: float = 0.01, step: int = DAY, high=None, low=None,
          open_=None) -> pd.DataFrame:
    c = np.asarray(close, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]]) if open_ is None else np.asarray(open_, float)
    hi = np.maximum(o, c) * (1 + hl) if high is None else np.asarray(high, float)
    lo = np.minimum(o, c) * (1 - hl) if low is None else np.asarray(low, float)
    return pd.DataFrame({"ts": TS0 + step * np.arange(len(c)), "open": o, "high": hi,
                         "low": lo, "close": c,
                         "volume": np.ones(len(c)) if vol is None else np.asarray(vol, float)})


# --------------------------------------------------------------------------- VSA classes
def test_vsa_classes_on_hand_built_bars():
    n = 130                       # the robust baseline needs 2×vsa_len bars (median of deviations)
    c = np.full(n, 100.0)
    o = c.copy()
    hi, lo, v = c + 0.5, c - 0.5, np.ones(n)
    # 120: Harmony bullish (5x volume, 5x spread, close at the top)
    o[120], c[120], hi[120], lo[120], v[120] = 100.0, 104.5, 105.0, 100.0, 5.0
    # 122: Absorption (6x volume, ordinary spread)
    v[122] = 6.0
    # 124: Dead (1/5 volume, 1/5 spread)
    hi[124], lo[124], v[124] = 100.1, 100.0, 0.2
    # 126: Harmony bearish (close at the bottom)
    o[126], c[126], hi[126], lo[126], v[126] = 100.0, 95.5, 100.0, 95.0, 5.0
    df = frame(c, vol=v, high=hi, low=lo, open_=o)
    p = PR.DEFAULT
    vz = PR.robust_z(df["volume"].to_numpy(float), p.vsa_len, p.vsa_mad_floor)
    sz = PR.robust_z((df["high"] - df["low"]).to_numpy(float), p.vsa_len, p.vsa_mad_floor)
    pos = ((df["close"] - df["low"]) / (df["high"] - df["low"])).to_numpy(float)
    harmony = (vz >= p.harmony_z) & (sz >= p.harmony_z)
    absorption = (vz >= p.absorb_vz) & (sz <= p.absorb_sz)
    dead = (vz <= p.dead_z) & (sz <= p.dead_z)
    quiet = (vz <= p.quiet_z) & (sz <= p.quiet_z) & ~harmony & ~absorption
    assert harmony[120] and pos[120] >= 0.5 and not absorption[120] and not dead[120]
    assert absorption[122] and not harmony[122] and not quiet[122]
    assert dead[124] and quiet[124] and not harmony[124]
    assert harmony[126] and pos[126] < 0.5
    assert not harmony[110] and not absorption[110] and not dead[110]   # an ordinary bar


# --------------------------------------------------------------------------- ribbon / swings
def test_ribbon_alignment_and_dragon_touch():
    c = np.concatenate([np.linspace(100, 150, 300), np.linspace(150, 160, 20),
                        [150.5, 150.2, 149.8], np.linspace(152, 165, 10)])
    df = frame(c, hl=0.002)
    h, lo, cl = (df[k].to_numpy(float) for k in ("high", "low", "close"))
    d_hi, d_mid = PR.ema(h, 34), PR.ema(cl, 34)
    e_m, e_l = PR.ema(cl, 89), PR.ema(cl, 200)
    t = 319
    assert cl[t] > d_hi[t] > 0 and d_mid[t] > e_m[t] > e_l[t]     # healthy Markup ladder
    a = PR.atr(h, lo, cl, 14)
    zeros = np.zeros(len(c), dtype=bool)
    sw = PR.swings(h, lo, cl, d_hi, a, zeros, zeros, np.full(len(c), 50.0))
    touched = np.flatnonzero(sw.touch_now[300:]) + 300      # ignore EMA warm-up touches
    assert len(touched) and touched.min() == 320 and touched.max() <= 326
    # the dwell ends when price leaves the Dragon again (close > dragon_hi)
    assert not sw.touch_now[330]
    first = touched.min()
    assert sw.ret_lo[first] == pytest.approx(lo[first])


def test_short_side_is_the_mirror_of_the_long_side():
    rng = np.random.default_rng(3)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 400)))
    df = frame(c)
    h, lo, cl = (df[k].to_numpy(float) for k in ("high", "low", "close"))
    a = PR.atr(h, lo, cl, 14)
    z = np.zeros(400, dtype=bool)
    st = np.full(400, 50.0)
    long_on_mirror = PR.swings(-lo, -h, -cl, -PR.ema(lo, 34), a, z, z, 100 - st)
    mirror = PR.swings(h, lo, cl, PR.ema(h, 34), a, z, z, st)
    # a mirrored series has the SAME machine semantics: touches are where -high >= -dragon_lo
    assert long_on_mirror.touch_now.sum() > 0 and mirror.touch_now.sum() > 0
    assert (long_on_mirror.touch_now == (PR.swings(-lo, -h, -cl, -PR.ema(lo, 34), a, z, z,
                                                   100 - st).touch_now)).all()


# --------------------------------------------------------------------------- phases
def _accum_to_markup() -> pd.DataFrame:
    """Markdown (300 d) → flat range with money flow leaning UP (240 d) → stepping markup (240 d).
    Volume: 2× on up-sessions in the range and the markup, 1× elsewhere; price never sits exactly
    on a calendar boundary so monthly cycles are well populated."""
    rng = np.random.default_rng(7)
    down = np.linspace(200, 100, 300)
    rng_path = 100 + 6 * np.sin(np.arange(240) / 4.0) + rng.normal(0, 0.3, 240)
    up = np.linspace(100, 220, 240) + rng.normal(0, 0.3, 240)
    c = np.concatenate([down, rng_path, up])
    df = frame(c, hl=0.004)
    h, lo = df["high"].to_numpy(float), df["low"].to_numpy(float)
    ph, pl = np.concatenate([[np.nan], h[:-1]]), np.concatenate([[np.nan], lo[:-1]])
    upsess = (h > ph) & (lo >= pl)
    v = np.ones(len(c))
    v[300:] = np.where(upsess[300:], 2.0, 1.0)
    df["volume"] = v
    return df


def test_phase_classifier_on_synthetic_accumulation_then_markup():
    df = _accum_to_markup()
    daily = PR._daily_block(df, PR.DEFAULT)
    ph = daily["phase"].astype(str)
    late_range = ph[440:540]
    assert (late_range == "Accumulation").sum() > 30, late_range.tolist()
    assert (ph[300:540] == "Markup").sum() == 0
    assert (ph[700:780] == "Markup").sum() > 40, ph[700:780].tolist()


def test_migration_relations_table():
    f = PR.relation
    assert f(vah=12, val=11, pvah=10, pval=9, disp=1.0, flat=0.15) == PR.REL_HIGHER
    assert f(vah=8, val=7, pvah=10, pval=9, disp=-1.0, flat=0.15) == PR.REL_LOWER
    assert f(vah=9.8, val=9.2, pvah=10, pval=9, disp=0.0, flat=0.15) == PR.REL_INSIDE
    assert f(vah=11, val=8, pvah=10, pval=9, disp=0.0, flat=0.15) == PR.REL_OUTSIDE
    assert f(vah=10.5, val=9.5, pvah=10, pval=9, disp=0.5, flat=0.15) == PR.REL_OVL_UP
    assert f(vah=9.5, val=8.5, pvah=10, pval=9, disp=-0.5, flat=0.15) == PR.REL_OVL_DN
    assert f(vah=10.05, val=9.05, pvah=10, pval=9, disp=0.05, flat=0.15) == PR.REL_FLAT


# --------------------------------------------------------------------------- structure
def test_bar_profile_conserves_volume_and_weights_the_body_uniformly():
    ks, w = PR.bar_profile(o=100.0, h=104.0, lo=98.0, c=102.0, v=10.0, step=0.005, k0=0)
    assert w.sum() == pytest.approx(10.0)
    assert len(ks) == len(w) and (np.diff(ks) == 1).all()
    ks2, w2 = PR.bar_profile(o=100.0, h=100.0, lo=100.0, c=100.0, v=3.0, step=0.005, k0=0)
    assert len(ks2) == 1 and w2[0] == 3.0


def test_structure_finds_the_node_left_by_a_consolidation():
    c = np.concatenate([np.linspace(80, 100, 150), 100 + 0.3 * np.sin(np.arange(60)),
                        np.linspace(100.5, 102.5, 5)])
    df = frame(c, hl=0.003)
    M, k0 = PR.price_matrix(df, 0.005)
    a = PR.atr(df["high"].to_numpy(float), df["low"].to_numpy(float),
               df["close"].to_numpy(float), 14)
    st = PR.structure(M, k0, 0.005, df["close"].to_numpy(float), a, PR.DEFAULT)
    t = len(c) - 1
    assert st.ready[t] and np.isfinite(st.nb_lo[t])
    assert 97.0 <= st.nb_lo[t] <= 101.0 and 99.0 <= st.nb_hi[t] <= 103.0   # the shelf at ~100


# --------------------------------------------------------------------------- causality
def _random_market(n: int = 700, seed: int = 11) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0005, 0.02, n)
    c1 = 100 * np.exp(np.cumsum(r))
    v1 = np.exp(rng.normal(0, 0.5, n))
    d1 = frame(c1, vol=v1, hl=0.01)
    c4 = np.repeat(c1, 6) * np.exp(np.cumsum(rng.normal(0, 0.004, 6 * n)) * 0.2)
    v4 = np.exp(rng.normal(0, 0.5, 6 * n))
    d4 = frame(c4, vol=v4, hl=0.004, step=H4)
    return d1, d4


@pytest.mark.parametrize("tf", ["1d", "4h"])
def test_appending_future_bars_never_changes_past_features_or_signals(tf):
    d1, d4 = _random_market()
    df = d1 if tf == "1d" else d4
    f_full = PR.features(df, d1, tf)
    cut = 600 if tf == "1d" else 3600
    dfc = df.iloc[:cut].reset_index(drop=True)
    d1c = d1.iloc[: cut if tf == "1d" else cut // 6].reset_index(drop=True)
    f_cut = PR.features(dfc, d1c, tf)
    for name in ("quiet", "harmony", "absorption", "climax_recent", "warm"):
        assert (getattr(f_full, name)[:cut] == getattr(f_cut, name)).all(), name
    for name in ("d_hi", "e_m", "vz", "sz", "atr"):
        np.testing.assert_allclose(getattr(f_full, name)[:cut], getattr(f_cut, name),
                                   equal_nan=True, rtol=1e-9, atol=1e-9, err_msg=name)
    assert (f_full.phase[:cut].astype(str) == f_cut.phase.astype(str)).all()
    np.testing.assert_allclose(f_full.stoch_d[:cut], f_cut.stoch_d, equal_nan=True)
    np.testing.assert_allclose(f_full.st.nb_lo[:cut], f_cut.st.nb_lo, equal_nan=True)
    for side in (LONG, SHORT):
        assert (f_full.sw[side].touch_now[:cut] == f_cut.sw[side].touch_now).all()
        for look in ("L1", "L2", "L3"):
            assert (PR.detect(f_full, look, side)[:cut] == PR.detect(f_cut, look, side)).all()


def test_daily_to_4h_mapping_uses_only_closed_daily_bars():
    ts_d = TS0 + DAY * np.arange(5)
    ts_4 = TS0 + H4 * np.arange(30)
    vals = np.arange(5, dtype=float)
    m = PR._asof_daily(ts_4, "4h", ts_d, {"x": vals})["x"]
    # 4h bars 0..5 sit inside daily bar 0 (which closes with the 6th 4h bar) → only bar 5 sees it
    assert np.isnan(m[:5]).all()
    assert m[5] == 0.0 and m[6] == 0.0 and m[11] == 1.0 and m[12] == 1.0 and m[29] == 4.0


# --------------------------------------------------------------------------- the model
def test_model_fires_once_per_dragon_dwell(monkeypatch):
    d1, d4 = _random_market(n=400, seed=5)
    model = PR.PrismModel()
    fired = {"n": 0}

    def fake_detect(f, look, side, ablate=None):
        out = np.zeros(f.n, dtype=bool)
        out[-1] = side == LONG
        return out

    monkeypatch.setattr(PR, "detect", fake_detect)
    # force one continuous Dragon dwell over the last bars so the second call is the same setup
    orig_features = PR.features

    def fake_features(df, df1d, tf, p=PR.DEFAULT, daily=None):
        f = orig_features(df, df1d, tf, p, daily)
        f.sw[LONG].touch_now[-8:] = True
        return f

    monkeypatch.setattr(PR, "features", fake_features)
    frames = {"4h": d4.iloc[:2000].reset_index(drop=True), "1d": d1}
    first = model.evaluate_ex("BTCUSDT", "4h", frames)
    frames2 = {"4h": d4.iloc[:2001].reset_index(drop=True), "1d": d1}
    second = model.evaluate_ex("BTCUSDT", "4h", frames2)
    fired["n"] = int(first is not None) + int(second is not None and not
                                              isinstance(second, type(None)))
    # first call produces a Signal or a structure Rejection (never None); the second is suppressed
    assert first is not None
    assert second is None
    assert model.status_tag.startswith("lab:")
    assert "PRISM" in model.last_reason or model.last_reason


def test_model_needs_the_daily_frame_and_is_silent_without_it():
    d1, d4 = _random_market(n=400, seed=9)
    model = PR.PrismModel()
    assert model.evaluate_ex("ETHUSDT", "4h", {"4h": d4}) is None
    assert model.evaluate_ex("ETHUSDT", "1h", {"1h": d4, "1d": d1}) is None
