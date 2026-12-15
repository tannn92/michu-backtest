"""Ingestion manifest — provenance + drift detection for the parquet market store.

Implements the agreed interim market-data SoT mechanism (#025 / data-consistency
doc): *deterministic re-ingest + a documented manifest*. Each ingestion appends a
provenance record (source, symbol, interval, window, rows, first/last ts, a
deterministic content hash, ingested_at) to ``<root>/_manifest.jsonl``. Two
copies (local vs prod) are then verifiable identical via the content hash — so a
re-ingest is auditable and drift is detectable. (S3 single-SoT is the later
option; this is Data-side only and constrains no other owner.)

Pure + offline: ``ingested_at_ms`` is injected (no wall-clock in the logic).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from ._compat import OHLCV_COLUMNS

_MANIFEST_FILE = "_manifest.jsonl"


def content_hash(df: pd.DataFrame) -> str:
    """Deterministic sha256 over the canonical OHLCV rows (order-independent input,
    hashed in ts order). Same candles -> same hash on any machine."""
    if df.empty:
        return hashlib.sha256(b"").hexdigest()
    d = df.loc[:, OHLCV_COLUMNS].sort_values("ts")
    h = hashlib.sha256()
    for r in d.itertuples(index=False):
        h.update(f"{int(r.ts)},{float(r.open)!r},{float(r.high)!r},"
                 f"{float(r.low)!r},{float(r.close)!r},{float(r.volume)!r};".encode())
    return h.hexdigest()


def make_entry(source: str, symbol: str, interval: str, df: pd.DataFrame, *,
               ingested_at_ms: int) -> dict:
    """Build a manifest entry for an ingested frame (does not write)."""
    first = int(df["ts"].iloc[0]) if not df.empty else None
    last = int(df["ts"].iloc[-1]) if not df.empty else None
    return {
        "source": source, "symbol": symbol, "interval": interval,
        "rows": int(len(df)), "first_ts": first, "last_ts": last,
        "content_hash": content_hash(df), "ingested_at": int(ingested_at_ms),
    }


def record(root: str | Path, source: str, symbol: str, interval: str,
           df: pd.DataFrame, *, ingested_at_ms: int) -> dict:
    """Append a manifest entry for ``df`` to ``<root>/_manifest.jsonl``."""
    entry = make_entry(source, symbol, interval, df, ingested_at_ms=ingested_at_ms)
    path = Path(root) / _MANIFEST_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def read_all(root: str | Path) -> list[dict]:
    """All manifest entries (chronological append order)."""
    path = Path(root) / _MANIFEST_FILE
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def latest(root: str | Path, source: str, symbol: str, interval: str) -> dict | None:
    """Most recent manifest entry for a (source, symbol, interval) key."""
    # .get(): the file also carries sweep-level marker lines (``{"event": "done", ...}``
    # from vn_refresh) that have no symbol key.
    matches = [e for e in read_all(root)
               if e.get("source") == source and e.get("symbol") == symbol
               and e.get("interval") == interval]
    return matches[-1] if matches else None


def verify(root: str | Path, source: str, symbol: str, interval: str,
           df: pd.DataFrame) -> bool:
    """True if ``df``'s content hash matches the latest recorded entry (no drift).

    No recorded entry -> False (nothing to verify against).
    """
    rec = latest(root, source, symbol, interval)
    return rec is not None and rec["content_hash"] == content_hash(df)
