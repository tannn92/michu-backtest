"""Pure Wyckoff structure gates — the faithful entry GEOMETRY, extracted so both the
boolean ``WyckoffVP`` strategy and the graded footprint scorer (``wyckoff_score``) share
ONE source of the structure logic (no reimplementation drift).

Each detector takes numpy arrays (suffix ending at the CURRENT closed bar) plus scalar
params and returns a small frozen result, or ``None`` when the structure is absent. Pure:
no I/O, no state, no look-ahead — every read is ``arr[... : n]`` ending at the last closed
bar, mirroring the QA-approved trailing convention.

These encode ONLY the structural gate (poke+reclaim for Spring; volume-backed thrust +
no-resupply holding pullback + strength-bar trigger for LPS/LPSY). Volume here is single-pair
OHLCV volume (Effort-vs-Result); the modern-effort footprints (CVD/OI/funding) are scored
SEPARATELY by ``wyckoff_score`` on top of the boolean gate — they never relax it.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SpringGate:
    """Spring (long) / Upthrust-UTAD (short) poke-and-reclaim geometry."""
    support: float          # broken level: structure support (long) / resistance (short)
    extreme: float          # spring_low (long) / utad_high (short) — the probe extreme
    idx: int                # absolute bar index of the probe extreme (for a test-bar confirm)


@dataclass(frozen=True)
class LpsGate:
    """LPS/BUEC (long) / LPSY/FTI (short) continuation geometry (volume-defined)."""
    level: float            # the creek (long: resistance) / ice (short: support)
    thrust_idx: int         # SOS (long) / SOW (short) breakout-bar index
    thrust_vol: float       # volume of the thrust bar (the impulse) — an effort reference
    pivot: float            # lps_low (long) / lpsy_high (short) — the pullback extreme
    entry: float            # current-bar close (the strength-bar trigger)


def detect_spring_long(lows, closes, val, *, struct_window: int, probe: int) -> SpringGate | None:
    """Spring: over the last ``probe`` bars price pokes BELOW the structure support then the
    current bar RECLAIMS back above support AND into value (> VAL). ``None`` if no reclaim."""
    body = lows[-struct_window:-probe]
    if body.size == 0:
        return None
    support = float(body.min())
    probe_lows = lows[-probe:]
    spring_low = float(probe_lows.min())
    entry = float(closes[-1])
    if not (spring_low < support and entry > support and entry > val):
        return None
    idx = len(lows) - probe + int(probe_lows.argmin())
    return SpringGate(support, spring_low, idx)


def detect_spring_short(highs, closes, vah, *, struct_window: int, probe: int) -> SpringGate | None:
    """Upthrust/UTAD mirror: poke ABOVE resistance then reject back below it AND below VAH."""
    body = highs[-struct_window:-probe]
    if body.size == 0:
        return None
    resistance = float(body.max())
    probe_highs = highs[-probe:]
    utad_high = float(probe_highs.max())
    entry = float(closes[-1])
    if not (utad_high > resistance and entry < resistance and entry < vah):
        return None
    idx = len(highs) - probe + int(probe_highs.argmax())
    return SpringGate(resistance, utad_high, idx)


def detect_lps_long(highs, lows, closes, vols, ranges, a, *, struct_window: int, t2_lookback: int,
                    pullback_max_bars: int, atr_len: int, vol_ma_len: int, sos_range_mult: float,
                    sos_vol_mult: float, pullback_vol_mult: float, t2_test_atr: float) -> LpsGate | None:
    """Faithful LPS/BUEC long geometry: (1) a volume-backed wide SOS bar breaks the creek —
    volume judged vs the PRE-breakout background (self-excluded MA); (2) a no-resupply holding
    pullback (volume drying vs the SOS thrust, ranges narrow, closes hold above the creek);
    (3) a rising-volume wide SOS entry bar closing in its upper third. ``None`` if any fails."""
    n = len(closes)
    body = highs[-struct_window:-t2_lookback]
    if body.size == 0:
        return None
    resistance = float(body.max())                       # the creek (range top)

    lo_bound = max(n - t2_lookback, n - 2 - pullback_max_bars, atr_len)
    sos = -1
    for j in range(n - 3, lo_bound - 1, -1):
        bg = vols[max(0, j - vol_ma_len):j]              # background BEFORE bar j (self-excluded)
        if bg.size == 0:
            continue
        vma = float(bg.mean())
        if (vma > 0
                and closes[j] > resistance
                and ranges[j] >= sos_range_mult * a
                and vols[j] >= sos_vol_mult * vma):
            sos = j
            break
    if sos < 0:
        return None
    sos_vol = float(vols[sos])                            # the impulse (breakout) volume

    pb = slice(sos + 1, n - 1)
    pb_vol, pb_range, pb_low, pb_close = vols[pb], ranges[pb], lows[pb], closes[pb]
    if pb_vol.size == 0:
        return None
    if float(pb_vol.max()) > pullback_vol_mult * sos_vol:        # re-supply vs the thrust → fail
        return None
    if float(pb_range.mean()) > a:                              # not a quiet backup
        return None
    if float(pb_low.min()) < resistance - t2_test_atr * a:       # wick too deep below creek
        return None
    if float(pb_close.min()) < resistance:                     # a close back below the creek
        return None

    cur = n - 1
    rng = ranges[cur]
    if not (closes[cur] > resistance and rng >= sos_range_mult * a):
        return None
    if not (closes[cur] >= lows[cur] + (2.0 / 3.0) * rng):     # close in upper third
        return None
    if not (vols[cur] > float(pb_vol.mean())):                 # effort rising vs pullback
        return None

    return LpsGate(resistance, sos, sos_vol, float(pb_low.min()), float(closes[cur]))


def detect_lps_short(highs, lows, closes, vols, ranges, a, *, struct_window: int, t2_lookback: int,
                     pullback_max_bars: int, atr_len: int, vol_ma_len: int, sos_range_mult: float,
                     sos_vol_mult: float, pullback_vol_mult: float, t2_test_atr: float) -> LpsGate | None:
    """Mirror LPSY/FTI short: a volume-backed wide SOW breaks the ice, a no-resupply pullback
    holds BELOW the broken support (drying vs the SOW thrust), then a rising-volume wide SOW bar
    closing in its lower third triggers. ``None`` if any fails."""
    n = len(closes)
    body = lows[-struct_window:-t2_lookback]
    if body.size == 0:
        return None
    support = float(body.min())                          # the ice (range bottom)

    lo_bound = max(n - t2_lookback, n - 2 - pullback_max_bars, atr_len)
    sow = -1
    for j in range(n - 3, lo_bound - 1, -1):
        bg = vols[max(0, j - vol_ma_len):j]              # background BEFORE bar j (self-excluded)
        if bg.size == 0:
            continue
        vma = float(bg.mean())
        if (vma > 0
                and closes[j] < support
                and ranges[j] >= sos_range_mult * a
                and vols[j] >= sos_vol_mult * vma):
            sow = j
            break
    if sow < 0:
        return None
    sow_vol = float(vols[sow])                            # the impulse (breakdown) volume

    pb = slice(sow + 1, n - 1)
    pb_vol, pb_range, pb_high, pb_close = vols[pb], ranges[pb], highs[pb], closes[pb]
    if pb_vol.size == 0:
        return None
    if float(pb_vol.max()) > pullback_vol_mult * sow_vol:        # re-supply vs the thrust → fail
        return None
    if float(pb_range.mean()) > a:
        return None
    if float(pb_high.max()) > support + t2_test_atr * a:
        return None
    if float(pb_close.max()) > support:                        # a close back above support
        return None

    cur = n - 1
    rng = ranges[cur]
    if not (closes[cur] < support and rng >= sos_range_mult * a):
        return None
    if not (closes[cur] <= highs[cur] - (2.0 / 3.0) * rng):    # close in lower third
        return None
    if not (vols[cur] > float(pb_vol.mean())):
        return None

    return LpsGate(support, sow, sow_vol, float(pb_high.max()), float(closes[cur]))
