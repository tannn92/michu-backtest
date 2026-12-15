"""Campaign wrapper for `prism-claims-2026-09` — the detectors live in
`hlbot/signals/prism_claims.py` (single source of truth; imported, never copied). This module adds
what only the campaign needs: data loading from the parquet cache, per-symbol feature caching,
funding, periods, the price-only staircase control (PREREG §2) and the outcome helpers.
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

from hlbot.signals import prism_claims as PC  # noqa: E402
from hlbot.signals.prism_claims import DOWN, LONG, SHORT, UP, Params  # noqa: E402,F401

CACHE = HERE / "scratch" / "klines"
CACHE_EXT = HERE / "scratch" / "klines_ext"
FUND = ROOT / "research" / "rare-setups-2026-09" / "scratch" / "funding"
UNIVERSE = ROOT / "research" / "rare-setups-2026-09" / "scratch" / "universe.json"
MAJORS = ("BTC", "ETH", "SOL", "XRP")
TFS = ("1d", "4h")
PERIODS = {"TRAIN": ("2020-01-01", "2023-12-31"), "TEST": ("2024-01-01", "2026-08-31"),
           "FULL": ("2020-01-01", "2026-08-31")}
CORE = ("TRAIN", "TEST", "FULL")
for _y in range(2020, 2027):
    PERIODS[f"Y{_y}"] = (f"{_y}-01-01", f"{_y}-12-31" if _y < 2026 else "2026-08-31")
YEARS = tuple(k for k in PERIODS if k.startswith("Y"))
STAIR_THETAS = (1.0, 1.5, 2.0, 3.0)
STAIR_BLOCK, STAIR_GAP = 20, 20


def ms(x: str, end: bool = False) -> int:
    return int(pd.Timestamp(x + (" 23:59:59" if end else ""), tz="UTC").timestamp() * 1000)


@lru_cache(maxsize=1)
def universe() -> tuple[str, ...]:
    return tuple(b for b, _ in json.loads(UNIVERSE.read_text()))


@lru_cache(maxsize=512)
def load(sym: str, tf: str, ext: bool = False) -> pd.DataFrame:
    base = CACHE_EXT if ext else CACHE
    return pd.read_parquet(base / f"{sym}_{tf}.parquet").sort_values("ts").reset_index(drop=True)


def params(ptag: str) -> Params:
    if ptag == "base":
        return PC.DEFAULT
    return PC.with_params(PC.DEFAULT, **PC.PARAM_ALTS[ptag])


@lru_cache(maxsize=64)
def feats(sym: str, tf: str, ptag: str = "base", ext: bool = False) -> PC.Feats:
    return PC.features(load(sym, tf, ext), load(sym, "1d", ext), tf, params(ptag))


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


def period_mask(ts: np.ndarray, period: str) -> np.ndarray:
    lo, hi = PERIODS[period]
    return (ts >= ms(lo)) & (ts <= ms(hi, True))


# --------------------------------------------------------------------------- price-only control
def staircase_signals(f: PC.Feats, theta: float) -> pd.DataFrame:
    """G2g "3 up-steps → fade": block means m1, m2, m3 of closes over [t−59,t−40], [t−39,t−20],
    [t−19,t]; steps ≥ θ·ATR each, close ≥ m3 (UP; mirror DOWN); dedupe 20 bars. Target = m2,
    stop = 20-bar extreme ∓ 0.35 ATR. Same row schema as `c1_signals` (variant = 'STAIR')."""
    B = STAIR_BLOCK
    s = pd.Series(f.c)
    m3 = s.rolling(B, min_periods=B).mean().to_numpy(float)
    m2 = np.concatenate([np.full(B, np.nan), m3[:-B]])
    m1 = np.concatenate([np.full(B, np.nan), m2[:-B]])
    hh = pd.Series(f.h).rolling(B, min_periods=B).max().to_numpy(float)
    ll = pd.Series(f.lo).rolling(B, min_periods=B).min().to_numpy(float)
    up = (m2 - m1 >= theta * f.atr) & (m3 - m2 >= theta * f.atr) & (f.c >= m3)
    dn = (m1 - m2 >= theta * f.atr) & (m2 - m3 >= theta * f.atr) & (f.c <= m3)
    rows = []
    for d, mask in ((UP, up), (DOWN, dn)):
        last = -(10 ** 9)
        for t in np.flatnonzero(mask & f.warm & np.isfinite(m1)):
            if t - last < STAIR_GAP:
                continue
            last = t
            stop = hh[t] + f.p.sl_buffer_atr * f.atr[t] if d == UP else \
                ll[t] - f.p.sl_buffer_atr * f.atr[t]
            rows.append({"t": int(t), "variant": "STAIR", "dir": d, "k": 3, "target": m2[t],
                         "stop": stop, "d_atr": (f.c[t] - m2[t]) / f.atr[t] * d,
                         "e3_start": t - B + 1, "e3_end": t, "val3": np.nan, "vah3": np.nan,
                         "poc3": m3[t], "poc2": m2[t], "poc1": m1[t]})
    cols = ["t", "variant", "dir", "k", "target", "stop", "d_atr", "e3_start", "e3_end", "val3",
            "vah3", "poc3", "poc2", "poc1"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)
