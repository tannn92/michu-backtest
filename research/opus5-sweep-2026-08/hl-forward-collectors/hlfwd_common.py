"""Shared plumbing for the HL forward collectors (standalone; does NOT touch hlbot/).

Conventions (mirroring hlbot/data collectors, read-only study of their patterns):
- Parquet day files ``<root>/<stream>/<key>/YYYYMMDD.parquet`` (UTC day of ``ts``).
- Atomic writes: write tmp then ``os.replace`` — a reader never sees a torn file.
- Append = read existing day file + concat + dedup on a key column + sort + replace.
- Polite HTTP: bounded retries with backoff+jitter; never hot-loop on failure.
"""
from __future__ import annotations

import logging
import os
import random
import time
from pathlib import Path

import httpx
import pandas as pd

INFO_URL = "https://api.hyperliquid.xyz/info"
WS_URL = "wss://api.hyperliquid.xyz/ws"


def setup_logging(name: str) -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    return logging.getLogger(name)


def info_post(body: dict, *, retries: int = 5, timeout: float = 15.0) -> object:
    """POST to the HL info endpoint with bounded backoff. Raises after retries."""
    delay = 0.5
    for attempt in range(retries):
        try:
            r = httpx.post(INFO_URL, json=body, timeout=timeout)
            if r.status_code == 429:
                raise httpx.HTTPStatusError("rate limited", request=r.request, response=r)
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(delay + random.random() * delay)
            delay = min(delay * 2, 30.0)
    raise RuntimeError("unreachable")


def day_key(ts_ms: int) -> str:
    return time.strftime("%Y%m%d", time.gmtime(ts_ms / 1000))


def append_day_parquet(root: Path, key_dir: str, rows: pd.DataFrame, *,
                       dedup_col: str, ts_col: str = "ts") -> int:
    """Append rows into per-UTC-day parquet files atomically. Returns rows written.

    Idempotent: re-appending the same rows is a no-op (dedup on ``dedup_col``).
    """
    if rows.empty:
        return 0
    d = root / key_dir
    d.mkdir(parents=True, exist_ok=True)
    n = 0
    rows = rows.copy()
    rows["_day"] = rows[ts_col].map(day_key)
    for day, grp in rows.groupby("_day", sort=True):
        grp = grp.drop(columns="_day")
        part = d / f"{day}.parquet"
        if part.exists():
            grp = pd.concat([pd.read_parquet(part), grp], ignore_index=True)
        grp = (grp.drop_duplicates(dedup_col, keep="last")
                  .sort_values(ts_col).reset_index(drop=True))
        tmp = part.with_suffix(".parquet.tmp")
        grp.to_parquet(tmp, index=False)
        os.replace(tmp, part)  # atomic — mirrors ParquetStore
        n += len(grp)
    return n


def top_liquidity_coins(extra: int = 10, always: tuple[str, ...] = ("BTC", "ETH", "SOL"),
                        ) -> list[str]:
    """``always`` + the top-``extra`` HL perps by 24h notional volume (via metaAndAssetCtxs)."""
    meta, ctxs = info_post({"type": "metaAndAssetCtxs"})
    ranked = sorted(
        ((u["name"], float(c.get("dayNtlVlm", 0) or 0))
         for u, c in zip(meta["universe"], ctxs)
         if not u.get("isDelisted")),
        key=lambda x: -x[1])
    out = list(always)
    for name, _ in ranked:
        if name not in out:
            out.append(name)
        if len(out) >= len(always) + extra:
            break
    return out
