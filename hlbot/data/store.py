"""OHLCV store — abstraction + Parquet implementation (decision #010).

Layout (immutable, append-only, columnar): ::

    data_store/<source>/<symbol>/<tf>/<YYYYMM>.parquet

OHLCV is append-only and range-scanned by time, so a columnar file store wins
over a row DB; ``pyarrow`` is already a dependency and the files stay
DuckDB-queryable later (SQL option preserved without a migration).

All frames in/out use the canonical ``OHLCV_COLUMNS`` schema with ``ts`` as
epoch-ms candle OPEN-time (UTC), sorted ascending, de-duplicated on ``ts``.
"""

from __future__ import annotations

import datetime as _dt
import os
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from ._compat import OHLCV_COLUMNS


def _month_key(ts_ms: int) -> str:
    """``YYYYMM`` partition key for an epoch-ms (UTC) timestamp."""
    d = _dt.datetime.fromtimestamp(ts_ms / 1000, tz=_dt.timezone.utc)
    return f"{d.year:04d}{d.month:02d}"


def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce to the canonical schema: exact columns, typed, sorted, deduped.

    Idempotent. Drops rows with NaN ``ts``, keeps the *last* write per ``ts``
    (later fetch wins — handles a previously-unclosed candle being replaced).
    """
    missing = [c for c in OHLCV_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"frame missing OHLCV columns: {missing}")
    out = df.loc[:, OHLCV_COLUMNS].copy()
    out["ts"] = pd.to_numeric(out["ts"], errors="coerce").astype("Int64")
    for c in ("open", "high", "low", "close", "volume"):
        out[c] = pd.to_numeric(out[c], errors="coerce").astype("float64")
    out = out.dropna(subset=["ts"])
    out["ts"] = out["ts"].astype("int64")
    out = out.drop_duplicates(subset=["ts"], keep="last")
    out = out.sort_values("ts", kind="mergesort").reset_index(drop=True)
    return out


class Store(ABC):
    """Abstraction over the OHLCV persistence backend."""

    @abstractmethod
    def write(self, source: str, symbol: str, tf: str, df: pd.DataFrame) -> int:
        """Merge ``df`` into the store. Returns total rows stored for the key."""

    @abstractmethod
    def read(
        self,
        source: str,
        symbol: str,
        tf: str,
        start: int | None = None,
        end: int | None = None,
    ) -> pd.DataFrame:
        """Read ``[start, end)`` (epoch ms; inclusive start, exclusive end)."""


class ParquetStore(Store):
    """Per-month Parquet partitions under ``<root>/<source>/<symbol>/<tf>/``."""

    def __init__(self, root: str | Path = "data_store"):
        self.root = Path(root)

    def _dir(self, source: str, symbol: str, tf: str) -> Path:
        return self.root / source / symbol / tf

    def _part(self, source: str, symbol: str, tf: str, month: str) -> Path:
        return self._dir(source, symbol, tf) / f"{month}.parquet"

    def write(self, source: str, symbol: str, tf: str, df: pd.DataFrame) -> int:
        norm = normalize_ohlcv(df)
        if norm.empty:
            return self._count(source, symbol, tf)
        d = self._dir(source, symbol, tf)
        d.mkdir(parents=True, exist_ok=True)
        norm["_m"] = norm["ts"].map(_month_key)
        for month, grp in norm.groupby("_m", sort=True):
            part = self._part(source, symbol, tf, str(month))
            grp = grp.drop(columns="_m")
            if part.exists():
                existing = pd.read_parquet(part)
                grp = normalize_ohlcv(pd.concat([existing, grp], ignore_index=True))
            # Atomic publish: write a temp file then os.replace (atomic on the
            # same filesystem) so a concurrent reader — or another writer, e.g.
            # the going-forward candle collector alongside a paper runner's
            # --ingest — never observes a torn/partial parquet. A crash mid-write
            # leaves the prior file fully intact; the .tmp is cleaned up.
            tmp = part.with_name(f".{part.name}.{os.getpid()}.tmp")
            try:
                grp.to_parquet(tmp, index=False)
                os.replace(tmp, part)
            finally:
                if tmp.exists():
                    tmp.unlink()
        return self._count(source, symbol, tf)

    def _count(self, source: str, symbol: str, tf: str) -> int:
        d = self._dir(source, symbol, tf)
        if not d.exists():
            return 0
        return sum(len(pd.read_parquet(p)) for p in d.glob("*.parquet"))

    def read(
        self,
        source: str,
        symbol: str,
        tf: str,
        start: int | None = None,
        end: int | None = None,
    ) -> pd.DataFrame:
        d = self._dir(source, symbol, tf)
        if not d.exists():
            return normalize_ohlcv(pd.DataFrame(columns=OHLCV_COLUMNS))
        parts = sorted(d.glob("*.parquet"))
        if start is not None and end is not None:
            lo, hi = _month_key(start), _month_key(end)
            parts = [p for p in parts if lo <= p.stem <= hi]
        if not parts:
            return normalize_ohlcv(pd.DataFrame(columns=OHLCV_COLUMNS))
        frames = [pd.read_parquet(p) for p in parts]
        out = normalize_ohlcv(pd.concat(frames, ignore_index=True))
        if start is not None:
            out = out[out["ts"] >= start]
        if end is not None:
            out = out[out["ts"] < end]
        return out.reset_index(drop=True)
