"""TDD for the FROZEN footprint sub-score math (hlbot/strategies/wyckoff_score.py).

Asserts the exact 0–100 scores from pre-reg §3.1 on constructed gates + effort arrays,
plus the CVD-required guard and the renormalize (drop-None, not zero-fill) rule.
"""
from __future__ import annotations

import numpy as np

from hlbot.strategies.wyckoff_gates import LpsGate, SpringGate
from hlbot.strategies.wyckoff_score import sos_score, spring_score

VOL_MA_LEN = 20


def _spring_clean():
    n = 100
    highs = np.full(n, 110.0)
    lows = np.full(n, 100.0)
    closes = np.full(n, 105.0)
    vols = np.full(n, 1000.0)
    cvd_cum = np.arange(n, dtype=float)           # rising -> cvd_cum@b > cvd_cum@swing-low
    cvd_delta = np.zeros(n)
    oi = np.full(n, 100.0)
    funding = np.zeros(n)
    b = 90
    lows[b] = 95.0                                # spring poke = lowest low in the window
    vols[b] = 700.0                               # low-vol break -> vr 0.7 (T1 full)
    cvd_delta[b:] = 10.0                          # break->recovery cvd_delta sum > 0
    oi[b] = 96.0                                  # OI drop -4% over [b-1..b] (T3 full)
    closes[-1] = 110.0                            # reclaim closes at the high -> cp=1 (T4 full)
    funding[-1] = -1.0                            # funding at the extreme low (T5 full)
    gate = SpringGate(support=100.0, extreme=95.0, idx=b)
    return highs, lows, closes, vols, cvd_cum, cvd_delta, oi, funding, gate


def test_spring_score_clean_is_100():
    h, lo, c, v, cc, cd, oi, f, g = _spring_clean()
    s = spring_score(h, lo, c, v, cc, cd, oi, f, g, vol_ma_len=VOL_MA_LEN)
    assert s == 100.0


def test_spring_score_cvd_absent_returns_none():
    # a NaN inside the break->recovery cvd_delta window -> window_sum None -> no scored entry
    h, lo, c, v, cc, cd, oi, f, g = _spring_clean()
    cd[95] = np.nan
    assert spring_score(h, lo, c, v, cc, cd, oi, f, g, vol_ma_len=VOL_MA_LEN) is None


def test_spring_score_negative_cvd_scores_zero_term_not_blocked():
    # cd <= 0 -> T2 scores 0 (present, not None) -> entry NOT blocked; score = 70/100
    h, lo, c, v, cc, cd, oi, f, g = _spring_clean()
    cd[90:] = -10.0
    s = spring_score(h, lo, c, v, cc, cd, oi, f, g, vol_ma_len=VOL_MA_LEN)
    assert s == 70.0                              # (20+0+20+20+10)/100


def test_spring_score_renormalize_drops_none_not_zero():
    # OI absent (NaN) -> T3 dropped from num AND denom -> full others still score 100 (not 80)
    h, lo, c, v, cc, cd, oi, f, g = _spring_clean()
    oi[:] = np.nan
    s = spring_score(h, lo, c, v, cc, cd, oi, f, g, vol_ma_len=VOL_MA_LEN)
    assert s == 100.0


def _sos_clean():
    n = 100
    vols = np.full(n, 1000.0)
    cvd_delta = np.zeros(n)
    oi = np.full(n, 100.0)
    t = 90
    cvd_delta[t - 20:t] = np.array([0.0, 1.0] * 10)   # bg mean 0.5 std 0.5
    cvd_delta[t] = 10.0                               # z = (10-0.5)/0.5 = 19 -> S1 full
    oi[t] = 104.0                                     # OI +4% over [t-1..t] (S2 full)
    gate = LpsGate(level=101.0, thrust_idx=t, thrust_vol=6000.0, pivot=101.6, entry=100.5)
    return vols, cvd_delta, oi, gate


def test_sos_score_clean_is_100():
    v, cd, oi, g = _sos_clean()
    assert sos_score(v, cd, oi, g) == 100.0          # S1 40 + S2 30 + S3 30 (drying) all full


def test_sos_score_cvd_absent_returns_none():
    # zero-variance CVD background -> zscore None -> S1 (required) absent -> no scored entry
    v, cd, oi, g = _sos_clean()
    cd[g.thrust_idx - 20:g.thrust_idx] = 0.0
    assert sos_score(v, cd, oi, g) is None


def test_sos_score_partial_s1_only_renormalizes():
    # S2 absent (OI NaN), S3 = full (drying) -> score over S1+S3; here S1 half, S3 full
    v, cd, oi, g = _sos_clean()
    oi = np.full(len(v), np.nan)                      # S2 dropped
    cd[g.thrust_idx] = 0.75                           # z = 0.5 -> S1 = 40*0.5 = 20
    s = sos_score(v, cd, oi, g)
    assert s == 100.0 * (20.0 + 30.0) / (40.0 + 30.0)   # (S1 20 + S3 30) / (40+30)


def test_sos_score_empty_pullback_degrades_s3_not_full():
    # an empty pullback window ([t+1:cur] empty when t = n-2) must DEGRADE S3 to None (dropped),
    # never fabricate a full 30 for a term with no data (pre-reg §1 'never fabricate').
    n = 100
    vols = np.full(n, 1000.0)
    cvd_delta = np.zeros(n)
    oi = np.full(n, np.nan)                           # S2 absent
    t = n - 2                                         # pullback slice [t+1:n-1] is EMPTY -> S3 None
    cvd_delta[t - 20:t] = np.array([0.0, 1.0] * 10)  # bg mean 0.5 std 0.5
    cvd_delta[t] = 0.75                               # z = 0.5 -> S1 half = 20
    gate = LpsGate(level=101.0, thrust_idx=t, thrust_vol=6000.0, pivot=101.6, entry=100.5)
    s = sos_score(vols, cvd_delta, oi, gate)
    assert s == 50.0                                 # only S1 available: 20/40*100 (S3 dropped, not fabricated 30)



# -- §5 robustness weight-override hook (default byte-identical; sweep-only) ----------
def test_sos_score_default_weights_unchanged():
    v, cd, oi, g = _sos_clean()
    assert sos_score(v, cd, oi, g) == sos_score(v, cd, oi, g, weights={"s1": 40.0, "s2": 30.0, "s3": 30.0})


def test_sos_score_equal_weight_override():
    # equal weights -> each term equal share; clean (all terms full) still 100
    v, cd, oi, g = _sos_clean()
    assert sos_score(v, cd, oi, g, weights={"s1": 1.0, "s2": 1.0, "s3": 1.0}) == 100.0


def test_sos_score_equal_weight_shifts_partial_score():
    # S2 absent (renorm over S1,S3): frozen 40/30 vs equal 1/1 give DIFFERENT partial scores
    v, cd, oi, g = _sos_clean()
    oi = np.full(len(v), np.nan)          # drop S2
    cd[g.thrust_idx] = 0.75               # z=0.5 -> S1 half
    frozen = sos_score(v, cd, oi, g)                                   # (0.5*40 + 30)/(40+30)*100
    equal = sos_score(v, cd, oi, g, weights={"s1": 1.0, "s2": 1.0, "s3": 1.0})  # (0.5 + 1)/2*100
    assert equal == 75.0 and frozen != equal
