"""Unit tests for the pure Wyckoff structure gates (hlbot/strategies/wyckoff_gates.py).

These pin the REUSE CONTRACT the footprint scorer (wyckoff_score) builds on: the same
faithful geometry WyckoffVP uses, exposed as pure numpy-in / dataclass-out detectors.
Fixtures mirror tests/test_wyckoff_vp.py so the gate result and the strategy Signal agree.
"""
from __future__ import annotations

import numpy as np

from hlbot.strategies.wyckoff_gates import (
    LpsGate,
    SpringGate,
    detect_lps_long,
    detect_lps_short,
    detect_spring_long,
    detect_spring_short,
)

# LPS param bundle mirroring _lps_strat(): struct_window=60, t2_lookback=10, atr_len=14,
# the LPS defaults, and ATR a≈2 for the range fixtures.
LPS_KW = dict(struct_window=60, t2_lookback=10, pullback_max_bars=6, atr_len=14,
              vol_ma_len=20, sos_range_mult=1.2, sos_vol_mult=1.5, pullback_vol_mult=0.8,
              t2_test_atr=0.6)


def _bars_to_arrays(rows):
    """rows = list of (high, low, close, vol) -> four float64 arrays + ranges."""
    arr = np.array(rows, dtype=float)
    highs, lows, closes, vols = arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 3]
    return highs, lows, closes, vols, highs - lows


def _range_rows(n, center=100.0, half=1.0, vol=1000.0):
    rows = []
    for i in range(n):
        c = center + (half * 0.4 if i % 2 else -half * 0.4)
        rows.append((center + half, center - half, c, vol))
    return rows


def _lps_long_rows(*, sos_vol=6000.0, pb_vol=550.0, pb_close=102.0, pb_low=101.6,
                   pb_high=103.0, entry_vol=2500.0, entry_close=105.2, entry_low=101.9,
                   entry_high=105.6, pb_bars=3, base=80):
    rows = _range_rows(base)                                # creek ~101, vol 1000
    rows.append((104.8, 100.9, 103.6, sos_vol))            # SOS: wide, hi-vol
    for _ in range(pb_bars):
        rows.append((pb_high, pb_low, pb_close, pb_vol))   # drying holding pullback
    rows.append((entry_high, entry_low, entry_close, entry_vol))  # rising-vol entry trigger
    return rows


def test_detect_lps_long_clean():
    h, lo, c, v, r = _bars_to_arrays(_lps_long_rows())
    g = detect_lps_long(h, lo, c, v, r, 2.0, **LPS_KW)
    assert isinstance(g, LpsGate)
    assert g.level > 100.0 and g.pivot >= 101.6 and g.entry == 105.2
    assert g.thrust_vol == 6000.0


def test_detect_lps_long_resupply_rejects():
    # a pullback bar loud vs the SOS thrust (> 0.8×6000) -> re-supply -> None
    h, lo, c, v, r = _bars_to_arrays(_lps_long_rows(pb_vol=5200.0))
    assert detect_lps_long(h, lo, c, v, r, 2.0, **LPS_KW) is None


def test_detect_lps_long_low_vol_breakout_rejects():
    # SOS bar volume below sos_vol_mult×background -> no thrust -> None
    h, lo, c, v, r = _bars_to_arrays(_lps_long_rows(sos_vol=1050.0))
    assert detect_lps_long(h, lo, c, v, r, 2.0, **LPS_KW) is None


def test_detect_lps_long_no_lookahead():
    # appending a future bar must not change the detection at the original decision bar
    rows = _lps_long_rows()
    h, lo, c, v, r = _bars_to_arrays(rows)
    g0 = detect_lps_long(h, lo, c, v, r, 2.0, **LPS_KW)
    ext = rows + [(103.2, 96.0, 96.5, 9000.0)]             # a future bar that crashes below creek
    h2, lo2, c2, v2, r2 = _bars_to_arrays(ext[:-1])        # evaluate the ORIGINAL decision bar
    g1 = detect_lps_long(h2, lo2, c2, v2, r2, 2.0, **LPS_KW)
    assert g0 == g1


def test_detect_lps_short_clean():
    # mirror: SOW breakdown below support ~99 then drying pullback holding below, lower-third entry
    rows = _range_rows(80)
    rows.append((99.1, 95.2, 96.4, 6000.0))                # SOW: wide, hi-vol down
    for _ in range(3):
        rows.append((98.4, 97.0, 98.0, 550.0))            # drying pullback below support
    rows.append((98.1, 94.4, 94.8, 2500.0))               # lower-third rising-vol entry
    h, lo, c, v, r = _bars_to_arrays(rows)
    g = detect_lps_short(h, lo, c, v, r, 2.0, **LPS_KW)
    assert isinstance(g, LpsGate)
    assert g.level < 100.0 and g.entry == 94.8 and g.thrust_vol == 6000.0


def test_detect_spring_long_clean():
    # range support ~99; a probe bar pokes below then current bar reclaims above support & VAL
    n = 40
    lows = np.full(n, 99.0)
    closes = np.full(n, 100.0)
    lows[-2] = 97.0                                        # spring poke below support
    closes[-2] = 98.0
    closes[-1] = 100.2                                     # reclaim above support + VAL
    lows[-1] = 99.5
    g = detect_spring_long(lows, closes, 99.5, struct_window=30, probe=3)
    assert isinstance(g, SpringGate)
    assert g.support == 99.0 and g.extreme == 97.0 and g.idx == n - 2


def test_detect_spring_long_no_reclaim_rejects():
    n = 40
    lows = np.full(n, 99.0)
    closes = np.full(n, 100.0)
    lows[-2] = 97.0
    closes[-1] = 98.5                                      # closes back BELOW support -> no reclaim
    assert detect_spring_long(lows, closes, 99.5, struct_window=30, probe=3) is None


def test_detect_spring_short_clean():
    n = 40
    highs = np.full(n, 101.0)                              # resistance ~101
    closes = np.full(n, 100.0)
    highs[-2] = 103.0                                      # poke above resistance
    closes[-1] = 100.2                                     # reject back below resistance + VAH
    g = detect_spring_short(highs, closes, 100.5, struct_window=30, probe=3)
    assert isinstance(g, SpringGate)
    assert g.support == 101.0 and g.extreme == 103.0 and g.idx == n - 2
