"""Campaign wrapper for `va-retest-2026-09` — the detector lives in `hlbot/signals/va_retest.py`
(single source of truth; imported, never copied). This module adds what only the campaign needs:
data loading from the parquet cache, per-symbol feature caching, the SMA200-state masks for the
nulls (PREREG §4), the count-matched EMA-pullback price control (PREREG §5 B3) and the level
arrays every entry — setup or null — is scored with (PREREG §2 "Levels").
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hlbot.signals import va_retest as VR  # noqa: E402
from hlbot.signals.va_retest import LONG, SHORT, Params, detect  # noqa: E402,F401

CACHE = HERE / "scratch" / "klines"
CACHE_EXT = HERE / "scratch" / "klines_ext"
FUND = ROOT / "research" / "rare-setups-2026-09" / "scratch" / "funding"
UNIVERSE = ROOT / "research" / "rare-setups-2026-09" / "scratch" / "universe.json"
MAJORS = ("BTC", "ETH", "SOL", "XRP")
LOOK_TF = {"L1": "1d", "L2": "4h", "L3": "1d"}
PULLBACK_EMAS = (10, 20, 34, 50)
PULLBACK_GAP_DAYS = 20


@lru_cache(maxsize=1)
def universe() -> tuple[str, ...]:
    return tuple(b for b, _ in json.loads(UNIVERSE.read_text()))


@lru_cache(maxsize=512)
def load(sym: str, tf: str, ext: bool = False) -> pd.DataFrame:
    base = CACHE_EXT if ext else CACHE
    return pd.read_parquet(base / f"{sym}_{tf}.parquet").sort_values("ts").reset_index(drop=True)


@lru_cache(maxsize=256)
def context(sym: str, ptag: str = "base", ext: bool = False) -> VR.DailyCtx:
    return VR.daily_context(load(sym, "1d", ext), params(ptag))


@lru_cache(maxsize=512)
def feats(sym: str, tf: str, ptag: str = "base", ext: bool = False) -> VR.Feats:
    return VR.features(load(sym, tf, ext), load(sym, "1d", ext), tf, params(ptag),
                       ctx=context(sym, ptag, ext))


def params(ptag: str) -> Params:
    if ptag == "base":
        return VR.DEFAULT
    return VR.with_params(VR.DEFAULT, **VR.PARAM_ALTS[ptag])


@lru_cache(maxsize=1024)
def signals(look: str, side: str, sym: str, ptag: str = "base") -> np.ndarray:
    return np.flatnonzero(detect(feats(sym, LOOK_TF[look], ptag), side, look))


@lru_cache(maxsize=512)
def funding_cum(sym: str, tf: str) -> np.ndarray:
    """Cumulative funding paid by a 1x LONG up to each bar's ts (step function, causal)."""
    ts = load(sym, tf)["ts"].to_numpy(np.int64)
    p = FUND / f"{sym}.parquet"
    if not p.exists():
        return np.zeros(len(ts))
    f = pd.read_parquet(p).sort_values("ts")
    if not len(f):
        return np.zeros(len(ts))
    cum = np.concatenate([[0.0], np.cumsum(f["rate"].to_numpy(float))])
    return cum[np.searchsorted(f["ts"].to_numpy(np.int64), ts, side="right")]


# --------------------------------------------------------------------------- state masks
def regime_mask(f: VR.Feats, side: str) -> np.ndarray:
    """N2 / #014 control: daily SMA200 state as-of the bar."""
    return (f.c > f.sma200) if side == LONG else (f.c < f.sma200)


def anchor(f: VR.Feats, side: str) -> np.ndarray:
    """PREREG §2 node for EVERY entry bar: the 5-day extreme incl. t (retest low / rally high)."""
    k = f.p.stop_days * VR.BARS_PER_DAY[f.tf]
    if side == LONG:
        return pd.Series(f.lo).rolling(k, min_periods=1).min().to_numpy(float)
    return pd.Series(f.h).rolling(k, min_periods=1).max().to_numpy(float)


# --------------------------------------------------------------------------- price control
@lru_cache(maxsize=1024)
def pullback_signals(sym: str, tf: str, n_ema: int, side: str) -> np.ndarray:
    """B3 control: in the SMA200 state, the FIRST bar in >= 20 days with low <= EMA_n <= close
    (long) / high >= EMA_n >= close (short)."""
    f = feats(sym, tf)
    e = VR.ema(f.c, n_ema)
    if side == LONG:
        raw = (f.lo <= e) & (f.c >= e)
    else:
        raw = (f.h >= e) & (f.c <= e)
    raw &= regime_mask(f, side) & f.warm & np.isfinite(e)
    gap = PULLBACK_GAP_DAYS * VR.BARS_PER_DAY[tf]
    out, last = [], -(10 ** 9)
    for t in np.flatnonzero(raw):
        if t - last >= gap:
            out.append(int(t))
            last = t
    return np.array(out, dtype=int)
