"""CLI/runner-friendly data preparation from config.

One call turns the loaded ``configs/default.yaml`` (or any equivalent dict)
into a ready-to-use ``Store`` + ``BacktestDataFeed`` — so the backtest runner
and CLI don't repeat store/feed wiring. Optionally ingests history first.

Reads: ``universe`` (store-key symbols), ``timeframe`` (base TF),
``data.store.path``, ``data.binance.symbols`` (canonical->pair),
``data.hyperliquid.info_url``.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .feed import BacktestDataFeed
from .ingest import ingest_binance, ingest_hyperliquid
from .store import ParquetStore


def _load_config(config: dict | str | Path) -> dict:
    if isinstance(config, dict):
        return config
    import yaml

    return yaml.safe_load(Path(config).read_text())


def _store_path(config: dict) -> str:
    return config.get("data", {}).get("store", {}).get("path", "data_store")


def build_store(config: dict | str | Path) -> ParquetStore:
    """Construct the configured store backend (Parquet, decision #010)."""
    return ParquetStore(_store_path(_load_config(config)))


def _binance_symbol_map(config: dict, symbols: list[str]) -> dict[str, str]:
    cfg_map = config.get("data", {}).get("binance", {}).get("symbols", {})
    out: dict[str, str] = {}
    for s in symbols:
        out[s] = cfg_map.get(s, f"{s}USDT")  # sensible default pair
    return out


def prep_data(
    config: dict | str | Path,
    *,
    start: int | None = None,
    end: int | None = None,
    source: str = "binance",
    warmup_bars: int = 0,
    ingest: bool = False,
    binance_fetch: Callable[[dict], list[list]] | None = None,
    hl_post: Callable[[dict], list[dict]] | None = None,
    now_ms: int | None = None,
) -> tuple[ParquetStore, BacktestDataFeed]:
    """Return a ready ``(store, feed)`` for the configured universe/timeframe.

    With ``ingest=True`` (and a ``start``), first fetches history for ``source``
    into the store. ``binance_fetch`` / ``hl_post`` override the network call
    (offline tests). The feed reads the same store and replays merged candles.
    """
    cfg = _load_config(config)
    symbols: list[str] = list(cfg.get("universe", []))
    timeframe: str = cfg.get("timeframe", "1m")
    store = ParquetStore(_store_path(cfg))

    if ingest:
        if start is None:
            raise ValueError("ingest=True requires a start timestamp (epoch ms)")
        if source == "binance":
            # data.binance.base_url: https://fapi.binance.com for USDⓈ-M perps (e.g. XAUUSDT gold)
            base_url = cfg.get("data", {}).get("binance", {}).get("base_url", "https://api.binance.com")
            ingest_binance(store, _binance_symbol_map(cfg, symbols), timeframe,
                           start, end, base_url=base_url, fetch=binance_fetch, now_ms=now_ms)
        elif source == "hyperliquid":
            if end is None:
                raise ValueError("hyperliquid ingest requires an end timestamp")
            info_url = cfg.get("data", {}).get("hyperliquid", {}).get(
                "info_url", "https://api.hyperliquid.xyz/info")
            ingest_hyperliquid(store, symbols, timeframe, start, end,
                               info_url=info_url, post=hl_post)
        else:
            raise ValueError(f"unknown source {source!r}")
        _record_manifests(store, source, symbols, timeframe, start, end, now_ms)

    feed = BacktestDataFeed(store, source, symbols, timeframe,
                            start=start, end=end, warmup_bars=warmup_bars)
    return store, feed


def _record_manifests(store, source, symbols, timeframe, start, end, now_ms) -> None:
    """Append an ingestion-manifest entry per symbol (#025 re-ingest provenance)."""
    import time

    from . import manifest as _manifest
    ts = now_ms if now_ms is not None else int(time.time() * 1000)
    for sym in symbols:
        df = store.read(source, sym, timeframe, start, end)
        _manifest.record(store.root, source, sym, timeframe, df, ingested_at_ms=ts)
