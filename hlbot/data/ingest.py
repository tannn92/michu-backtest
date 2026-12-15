"""Ingestion helpers — fetch from a source and persist to the Store.

Thin glue the backtest CLI / data-prep step calls to populate
``data_store/`` before a run. Network stays behind the same injectable
fetch/post callables the loaders use, so ingestion is unit-testable offline.

Canonical symbols (``BTC``, ``ETH``) are the store keys; the per-source pair
mapping (e.g. ``BTC -> BTCUSDT``) comes from config and is passed in.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from .binance_loader import fetch_klines
from .hl_collector import fetch_candle_snapshot_paged
from .store import Store

log = logging.getLogger("hlbot.data.ingest")


def ingest_binance(
    store: Store,
    symbol_map: dict[str, str],
    interval: str,
    start_ms: int,
    end_ms: int | None = None,
    *,
    base_url: str = "https://api.binance.com",
    fetch: Callable[[dict], list[list]] | None = None,
    now_ms: int | None = None,
) -> dict[str, int]:
    """Fetch Binance klines for each symbol and persist. Returns rows-per-symbol.

    ``symbol_map`` maps canonical symbol (store key) -> Binance pair, e.g.
    ``{"BTC": "BTCUSDT", "ETH": "ETHUSDT"}``.
    """
    counts: dict[str, int] = {}
    for canonical, pair in symbol_map.items():
        df = fetch_klines(pair, interval, start_ms, end_ms,
                          base_url=base_url, fetch=fetch, now_ms=now_ms)
        n = store.write("binance", canonical, interval, df)
        log.info("ingested binance %s (%s) %s: %d rows -> %d stored",
                 canonical, pair, interval, len(df), n)
        counts[canonical] = n
    return counts


def ingest_hyperliquid(
    store: Store,
    coins: list[str],
    interval: str,
    start_ms: int,
    end_ms: int,
    *,
    info_url: str = "https://api.hyperliquid.xyz/info",
    post: Callable[[dict], list[dict]] | None = None,
) -> dict[str, int]:
    """Fetch HL candleSnapshot for each coin and persist. Returns rows-per-coin.

    Paginated (HL caps ~5000 candles/request) so the full [start,end] window is
    fetched — for the pre-live gate that backtests on HL's own candles (#025).
    Same parquet schema as Binance; source="hyperliquid" reads via prep_data/feed.
    """
    counts: dict[str, int] = {}
    for coin in coins:
        df = fetch_candle_snapshot_paged(coin, interval, start_ms, end_ms,
                                         info_url=info_url, post=post)
        n = store.write("hyperliquid", coin, interval, df)
        log.info("ingested hyperliquid %s %s: %d rows -> %d stored",
                 coin, interval, len(df), n)
        counts[coin] = n
    return counts


def ingest_stock(
    store: Store,
    symbols: list[str],
    *,
    get: Callable[[str], str] | None = None,
    download: Callable[..., object] | None = None,
    period: str = "10y",
    manifest_root: str | None = None,
    now_ms: int | None = None,
) -> dict[str, int]:
    """Fetch US stock daily OHLCV for each ticker and persist under
    ``source="stock"`` (separate from crypto). Returns rows-per-symbol.

    Default source is Yahoo Finance (``fetch_yf_daily``). Passing ``get`` (url ->
    csv text) uses the stooq CSV path instead; ``download`` injects a yfinance-style
    frame. Both are for offline tests / fallback. When ``manifest_root`` is set,
    records a manifest entry per symbol (Data integrity/audit standard — dedup/sort
    happen in the loader + store.write).
    """
    import time

    from . import manifest as _manifest
    from .stock_loader import fetch_stooq_daily, fetch_yf_daily

    counts: dict[str, int] = {}
    stamp = now_ms if now_ms is not None else int(time.time() * 1000)
    for sym in symbols:
        if get is not None:
            df = fetch_stooq_daily(sym, get=get)
        else:
            df = fetch_yf_daily(sym, period=period, download=download)
        n = store.write("stock", sym, "1d", df)
        if manifest_root is not None and not df.empty:
            _manifest.record(manifest_root, "stock", sym, "1d", df, ingested_at_ms=stamp)
        log.info("ingested stock %s 1d: %d rows -> %d stored", sym, len(df), n)
        counts[sym] = n
    return counts
