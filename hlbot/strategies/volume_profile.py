"""Volume Profile features for the Wyckoff/VP strategy (PM/Quant-owned).

Pure, deterministic functions over an OHLCV ``DataFrame`` — no wall-clock, no RNG,
no mutable state — so they are parity-safe (ADR #001 backtest==live) and trivially
unit-testable. Computed entirely from candle OHLCV (no L2/order-flow data; Wyckoff
2.0 Part 6 footprint is deferred — michu has no bid/ask ladder).

Vocabulary (Villahermosa, *Wyckoff 2.0*, Part 5):
- **VPOC** — Volume Point of Control: the price level with the most traded volume
  (the fairest/most-accepted price). Acts as a directional pivot and a magnet.
- **Value Area [VAL, VAH]** — the contiguous band around the VPOC holding ~68.2% of
  the profile's volume (the acceptance zone); its edges act as support/resistance.
- **HVN / LVN** — High/Low Volume Nodes: local peaks (magnets → take-profit targets)
  and valleys (rejection → entries & stop placement) of the histogram.

The volume of each bar is spread across the price range ``[low, high]`` it spans,
in proportion to each bin's overlap with that range (a standard candle→profile
approximation when only OHLCV is available). A doji (high==low) drops its whole
volume into the single bin containing that price.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Value Area fraction = first standard deviation of a normal distribution (Wyckoff 2.0
# 5.2: the VA is "exactly 68.2% of the total volume traded in that profile").
VALUE_AREA_FRACTION = 0.682


@dataclass(frozen=True)
class VolumeProfile:
    """Result of :func:`volume_profile`. Prices are in instrument units.

    ``hvn``/``lvn`` are sorted ascending by price. When the window has no traded
    volume every price field is ``nan`` and the node lists are empty — callers must
    treat that as "no profile" (return FLAT), exactly like a NaN indicator.
    """

    vpoc: float
    val: float
    vah: float
    hvn: tuple[float, ...]
    lvn: tuple[float, ...]
    poc_volume: float
    total_volume: float
    bin_edges: np.ndarray
    hist: np.ndarray

    @property
    def is_valid(self) -> bool:
        return self.total_volume > 0 and not np.isnan(self.vpoc)


def _empty_profile(bins: int) -> VolumeProfile:
    edges = np.zeros(bins + 1)
    hist = np.zeros(bins)
    return VolumeProfile(np.nan, np.nan, np.nan, (), (), 0.0, 0.0, edges, hist)


def volume_profile(
    df: pd.DataFrame,
    window: int,
    bins: int = 48,
    *,
    va_fraction: float = VALUE_AREA_FRACTION,
    node_prominence: float = 0.10,
) -> VolumeProfile:
    """Build a volume-by-price profile over the last ``window`` bars of ``df``.

    ``df`` must carry ``high``/``low``/``volume`` columns. ``node_prominence`` gates
    HVN/LVN: a peak/valley must differ from its larger neighbour by at least this
    fraction of the POC volume to count (filters histogram noise).
    """
    if window <= 0:
        raise ValueError(f"window must be > 0, got {window}")
    if bins <= 0:
        raise ValueError(f"bins must be > 0, got {bins}")
    if not 0 < va_fraction < 1:
        raise ValueError(f"va_fraction must be in (0,1), got {va_fraction}")

    w = df.tail(window)
    if w.empty:
        return _empty_profile(bins)

    lows = w["low"].to_numpy(dtype=float)
    highs = w["high"].to_numpy(dtype=float)
    vols = w["volume"].to_numpy(dtype=float)

    lo_min = float(np.min(lows))
    hi_max = float(np.max(highs))
    total_vol = float(np.nansum(np.where(vols > 0, vols, 0.0)))
    if total_vol <= 0 or hi_max <= lo_min:
        return _empty_profile(bins)

    edges = np.linspace(lo_min, hi_max, bins + 1)
    centers = (edges[:-1] + edges[1:]) / 2.0
    hist = np.zeros(bins, dtype=float)

    lower_edges = edges[:-1]
    upper_edges = edges[1:]
    for low, high, vol in zip(lows, highs, vols):
        if not vol > 0:
            continue
        if high <= low:
            # Doji / zero-range bar: whole volume into the bin containing the price.
            idx = int(np.clip(np.searchsorted(edges, low, side="right") - 1, 0, bins - 1))
            hist[idx] += vol
            continue
        # Overlap of [low, high] with each bin, volume split proportionally.
        ov = np.clip(np.minimum(upper_edges, high) - np.maximum(lower_edges, low), 0.0, None)
        span = ov.sum()
        if span <= 0:
            idx = int(np.clip(np.searchsorted(edges, low, side="right") - 1, 0, bins - 1))
            hist[idx] += vol
            continue
        hist += vol * ov / span

    poc_i = int(np.argmax(hist))
    poc_vol = float(hist[poc_i])

    # Value Area: greedy single-bin expansion outward from the POC, always taking the
    # higher-volume adjacent side, until cumulative volume reaches the VA fraction.
    target = va_fraction * total_vol
    lo_i = hi_i = poc_i
    cum = poc_vol
    while cum < target and (lo_i > 0 or hi_i < bins - 1):
        up = hist[hi_i + 1] if hi_i < bins - 1 else -1.0
        dn = hist[lo_i - 1] if lo_i > 0 else -1.0
        if up >= dn:
            hi_i += 1
            cum += hist[hi_i]
        else:
            lo_i -= 1
            cum += hist[lo_i]
    val = float(edges[lo_i])
    vah = float(edges[hi_i + 1])

    hvn, lvn = _nodes(hist, centers, poc_vol, node_prominence)

    return VolumeProfile(
        vpoc=float(centers[poc_i]),
        val=val,
        vah=vah,
        hvn=hvn,
        lvn=lvn,
        poc_volume=poc_vol,
        total_volume=total_vol,
        bin_edges=edges,
        hist=hist,
    )


def _nodes(
    hist: np.ndarray, centers: np.ndarray, poc_vol: float, prominence: float
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """High-Volume Nodes (significant local peaks) and Low-Volume Nodes (the volume
    valley between consecutive HVNs).

    HVN = a local maximum holding at least ``prominence * poc_volume`` (filters noise;
    edges count, treating the missing neighbour as ``-inf``). LVN = the lowest-volume
    bin between each adjacent pair of HVNs — the rejection zone the price slices/turns
    on (robust to flat zero-gaps, unlike a strict local-minimum test).
    """
    if poc_vol <= 0:
        return (), ()
    gate = prominence * poc_vol
    n = len(hist)
    peak_idx: list[int] = []
    for i in range(n):
        left = hist[i - 1] if i > 0 else -np.inf
        right = hist[i + 1] if i < n - 1 else -np.inf
        if hist[i] >= gate and hist[i] >= left and hist[i] >= right and hist[i] > 0:
            # Skip the right side of a flat plateau (keep one node per peak).
            if hist[i] == left and peak_idx and peak_idx[-1] == i - 1:
                continue
            peak_idx.append(i)

    hvn = tuple(float(centers[i]) for i in peak_idx)
    lvn: list[float] = []
    for a, b in zip(peak_idx, peak_idx[1:]):
        if b - a >= 2:
            seg = hist[a + 1 : b]
            lvn.append(float(centers[a + 1 + int(np.argmin(seg))]))
    return hvn, tuple(lvn)


def vwap(df: pd.DataFrame, window: int | None = None) -> float:
    """Volume-weighted average price over the last ``window`` bars (all if ``None``).

    Uses the typical price ``(high+low+close)/3`` per bar. Returns ``nan`` when there
    is no traded volume in the window.
    """
    if window is not None and window <= 0:
        raise ValueError(f"window must be > 0 or None, got {window}")
    w = df if window is None else df.tail(window)
    if w.empty:
        return float("nan")
    typical = (w["high"].to_numpy(float) + w["low"].to_numpy(float) + w["close"].to_numpy(float)) / 3.0
    vols = w["volume"].to_numpy(float)
    vsum = float(np.nansum(np.where(vols > 0, vols, 0.0)))
    if vsum <= 0:
        return float("nan")
    return float(np.nansum(typical * np.where(vols > 0, vols, 0.0)) / vsum)


__all__ = ["VolumeProfile", "volume_profile", "vwap", "VALUE_AREA_FRACTION"]
