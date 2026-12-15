"""Wyckoff/VP directional-bias features (PM/Quant-owned).

Pure, deterministic functions over an OHLCV ``DataFrame`` + a precomputed
:class:`~hlbot.strategies.volume_profile.VolumeProfile` — parity-safe (ADR #001),
no wall-clock, no RNG, no look-ahead (everything reads only closed bars passed in).

``bias_score`` is the **directional gate** from *Wyckoff 2.0* §5.7.2 ("determining
market bias") + §5.7.3 ("trend health"). It returns a scalar in ``[-1, +1]``:
``+1`` = strong long bias, ``-1`` = strong short bias, ``~0`` = balanced/no edge.
It is averaged from independent sub-signals so a single component never dominates,
and unavailable components (e.g. NaN VWAP, empty profile) are simply dropped.

The strategy stacks this on top of ``accumulation_score`` (the §book-1 Wyckoff event
score, built separately): a structural entry requires BOTH gates to agree in sign.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.strategies.volume_profile import VolumeProfile, volume_profile


def _sign(x: float, eps: float) -> float:
    if x > eps:
        return 1.0
    if x < -eps:
        return -1.0
    return 0.0


def bias_score(
    df: pd.DataFrame,
    vp: VolumeProfile,
    vwap_val: float,
    *,
    migration: float = 0.0,
    balance_eps_pct: float = 0.05,
) -> float:
    """Directional VP bias in ``[-1, +1]`` from the current close, the profile and VWAP.

    Sub-signals (each in ``[-1, +1]``, equally weighted, NaNs dropped):
    - **control** — price above/below the VPOC (§5.7.2: above ⇒ buyers control).
    - **operating levels in favour** — net of the {VPOC, VWAP, VAH, VAL} levels that sit
      below price (long-favourable) vs above (§5.7.2 "as many levels in favour as possible").
    - **imbalance** — +1 only if price is above BOTH VWAP and VPOC, -1 if below both, else 0
      (§5.7.2: a confirmed imbalance needs price on the same side of both).
    - **last-HVN side** — price above/below the HVN it is nearest to (§5.7.2 last-HVN rule).
    - **migration** — caller-supplied trend-health sign (§5.7.3 VA migration); default 0.

    ``balance_eps_pct`` is the half-width (in % of price) of the dead-band used to call a
    level "equal" to price, so a price sitting essentially on a level contributes 0.
    """
    if not vp.is_valid or df.empty:
        return 0.0
    price = float(df["close"].iloc[-1])
    if not np.isfinite(price) or price <= 0:
        return 0.0
    eps = balance_eps_pct / 100.0 * price

    signals: list[float] = []

    # control: price vs VPOC
    signals.append(_sign(price - vp.vpoc, eps))

    # operating levels in favour: net (#below - #above) over the available levels
    levels = [vp.vpoc, vp.vah, vp.val]
    if np.isfinite(vwap_val):
        levels.append(vwap_val)
    net = sum(_sign(price - lv, eps) for lv in levels)
    signals.append(float(np.clip(net / len(levels), -1.0, 1.0)))

    # imbalance: same side of BOTH vwap and vpoc
    if np.isfinite(vwap_val):
        if price > vp.vpoc + eps and price > vwap_val + eps:
            signals.append(1.0)
        elif price < vp.vpoc - eps and price < vwap_val - eps:
            signals.append(-1.0)
        else:
            signals.append(0.0)

    # last-HVN side: price vs the nearest HVN
    if vp.hvn:
        nearest = min(vp.hvn, key=lambda h: abs(price - h))
        signals.append(_sign(price - nearest, eps))

    # trend-health migration (caller-supplied)
    if np.isfinite(migration) and migration != 0.0:
        signals.append(float(np.clip(migration, -1.0, 1.0)))

    if not signals:
        return 0.0
    return float(np.clip(np.mean(signals), -1.0, 1.0))


def va_migration_sign(
    df: pd.DataFrame,
    window: int,
    bins: int = 48,
    *,
    tol_pct: float = 0.10,
) -> float:
    """Trend-health via Value-Area migration (§5.7.3): compare the current-window VPOC
    against the VPOC of the immediately-preceding window of the same length.

    Returns ``+1`` if value migrated UP (healthy uptrend / acceptance higher), ``-1`` if
    DOWN, ``0`` if overlapping within ``tol_pct`` of price (consolidation / warning).
    Needs ``2*window`` bars; returns ``0`` when there is not enough history.
    """
    if window <= 0:
        raise ValueError(f"window must be > 0, got {window}")
    if len(df) < 2 * window:
        return 0.0
    cur = volume_profile(df.iloc[-window:], window, bins)
    prev = volume_profile(df.iloc[-2 * window : -window], window, bins)
    if not (cur.is_valid and prev.is_valid):
        return 0.0
    ref = float(df["close"].iloc[-1])
    tol = tol_pct / 100.0 * ref if ref > 0 else 0.0
    return _sign(cur.vpoc - prev.vpoc, tol)


def accumulation_score(
    df: pd.DataFrame,
    vp: VolumeProfile,
    *,
    lookback: int = 40,
) -> float:
    """Objective accumulation/distribution bias in ``[-1, +1]`` (book-1 Wyckoff events).

    ``+1`` = accumulation (bullish), ``-1`` = distribution (bearish). A deliberately
    CONSERVATIVE subset of the 6-sign book-1 score — only the signs that mechanize
    cleanly, to avoid the overfit/overtrade trap (QA + selectivity lesson). Discretionary
    signs (Weis-wave balance, multi-test counting) are DEFERRED.

    Directional sub-signals over the last ``lookback`` bars (equally weighted, the Phase-C
    false-break counted double = highest weight), then scaled by a volume-slope confidence:
    - **Phase-C false-break** (highest): a Spring (bar pokes below VAL but closes back inside)
      ⇒ +; an Upthrust/UTAD (pokes above VAH but closes back inside) ⇒ -.
    - **close-location strength**: mean position of closes within their bar range (buyers
      closing in the upper third ⇒ +, lower third ⇒ -) — an effort-vs-result proxy.
    - **no-supply / no-demand test**: the bar making the lookback LOW trading on below-median
      volume (supply dried up at lows) ⇒ +; the bar making the HIGH on below-median volume
      (no demand at highs) ⇒ -.
    - **confidence ×**: declining volume across the range (absorption) keeps full weight;
      rising volume dampens the score toward 0.6× (effort without a result = less reliable).
    """
    if not vp.is_valid or len(df) < lookback:
        return 0.0
    w = df.tail(lookback)
    highs = w["high"].to_numpy(float)
    lows = w["low"].to_numpy(float)
    closes = w["close"].to_numpy(float)
    vols = w["volume"].to_numpy(float)

    signals: list[float] = []

    # (a) Phase-C false-break — Spring vs Upthrust (highest weight → counted twice).
    # Measured against the STRUCTURE extreme (prior range high/low), NOT the VA edge:
    # ~32% of the range sits outside the Value Area by construction, so a VA-edge poke is
    # normal noise; a true Spring/UTAD pokes beyond the range support/resistance and reclaims.
    probe = max(1, min(3, lookback // 8))
    spring = upthrust = False
    if len(w) > probe + 3:
        body_low = float(np.min(lows[:-probe]))
        body_high = float(np.max(highs[:-probe]))
        recent_low = float(np.min(lows[-probe:]))
        recent_high = float(np.max(highs[-probe:]))
        last_close = float(closes[-1])
        spring = recent_low < body_low and last_close > body_low
        upthrust = recent_high > body_high and last_close < body_high
    if spring and not upthrust:
        signals += [1.0, 1.0]
    elif upthrust and not spring:
        signals += [-1.0, -1.0]
    else:
        signals.append(0.0)

    # (b) close-location strength (mean CLV centred at 0).
    rng = highs - lows
    with np.errstate(divide="ignore", invalid="ignore"):
        clv = np.where(rng > 0, (closes - lows) / rng, 0.5)
    signals.append(float(np.clip((np.nanmean(clv) - 0.5) * 2.0, -1.0, 1.0)))

    # (c) no-supply / no-demand test at the extremes.
    vmed = float(np.nanmedian(vols)) if len(vols) else 0.0
    lo_i = int(np.argmin(lows))
    hi_i = int(np.argmax(highs))
    test = 0.0
    if vmed > 0:
        if vols[lo_i] < vmed:
            test += 1.0  # supply dried up at the low
        if vols[hi_i] < vmed:
            test -= 1.0  # no demand at the high
    signals.append(float(np.clip(test, -1.0, 1.0)))

    base = float(np.clip(np.mean(signals), -1.0, 1.0))

    # confidence scalar from the volume trend (declining = absorption = full weight).
    conf = 1.0
    if len(vols) >= 3 and vmed > 0:
        slope = float(np.polyfit(np.arange(len(vols)), vols, 1)[0]) * len(vols) / vmed
        conf = float(np.clip(1.0 - max(0.0, slope) * 0.4, 0.6, 1.0))

    return float(np.clip(base * conf, -1.0, 1.0))


__all__ = ["bias_score", "va_migration_sign", "accumulation_score"]
