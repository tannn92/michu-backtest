"""Open-interest history — collect + store for order-flow alpha (PM research).

Mirrors the funding layer (:mod:`hlbot.data.funding`) so the backtest can read
OI series exactly like price/funding. Two sources:

- **Binance** ``/futures/data/openInterestHist`` — backfill (``sumOpenInterest``
  base units + ``sumOpenInterestValue`` USD); only ~30 recent days are served.
- **Hyperliquid** ``metaAndAssetCtxs.openInterest`` — current snapshot, stamped
  by the caller for a going-forward series (HL has no OI-history endpoint).

Provider contract (parallels ``funding_rate``):

    open_interest(symbol, ts) -> float   # OI (base units) effective at epoch-ms ``ts``

As-of lookup (most recent sample with ``oi_ts <= ts``); 0.0 before the first
sample so a missing/short series degrades rather than fabricating.
"""

from __future__ import annotations

import bisect
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

import pandas as pd

from .store import _month_key

OI_COLUMNS = ["ts", "oi", "oi_value"]  # ts ms UTC, oi base units, oi_value USD

_BINANCE_FUTURES_URL = "https://fapi.binance.com"
_DEFAULT_INFO_URL = "https://api.hyperliquid.xyz/info"
_DEFAULT_SOURCE = "binance"
_OI_LIMIT = 500

# Binance openInterestHist periods -> milliseconds.
PERIOD_MS: dict[str, int] = {
    "5m": 300_000, "15m": 900_000, "30m": 1_800_000, "1h": 3_600_000,
    "2h": 7_200_000, "4h": 14_400_000, "6h": 21_600_000, "12h": 43_200_000,
    "1d": 86_400_000,
}


class OIProvider(Protocol):
    def open_interest(self, symbol: str, ts: int) -> float: ...


class FlatOIProvider:
    """Constant OI (default/no-op)."""

    def __init__(self, value: float = 0.0):
        self.value = float(value)

    def open_interest(self, symbol: str, ts: int) -> float:
        return self.value


class SeriesOIProvider:
    """As-of OI lookup from a per-symbol time series (mirrors funding)."""

    def __init__(self, series: dict[str, pd.DataFrame]):
        self._ts: dict[str, list[int]] = {}
        self._oi: dict[str, list[float]] = {}
        for sym, df in series.items():
            d = normalize_oi(df)
            self._ts[sym] = d["ts"].tolist()
            self._oi[sym] = d["oi"].tolist()

    def open_interest(self, symbol: str, ts: int) -> float:
        tslist = self._ts.get(symbol)
        if not tslist:
            return 0.0
        i = bisect.bisect_right(tslist, ts) - 1
        return 0.0 if i < 0 else self._oi[symbol][i]


def normalize_oi(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce to OI_COLUMNS: typed, ts-deduped (keep last), sorted ascending."""
    if df.empty:
        return pd.DataFrame(columns=OI_COLUMNS)
    out = df.loc[:, OI_COLUMNS].copy()
    out["ts"] = pd.to_numeric(out["ts"], errors="coerce").astype("Int64")
    out["oi"] = pd.to_numeric(out["oi"], errors="coerce").astype("float64")
    out["oi_value"] = pd.to_numeric(out["oi_value"], errors="coerce").astype("float64")
    out = out.dropna(subset=["ts"])
    out["ts"] = out["ts"].astype("int64")
    return out.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def oi_hist_to_frame(raw: list[dict]) -> pd.DataFrame:
    """Binance openInterestHist objects -> OI_COLUMNS frame."""
    if not raw:
        return pd.DataFrame(columns=OI_COLUMNS)
    rows = [(int(r["timestamp"]), float(r["sumOpenInterest"]),
             float(r.get("sumOpenInterestValue", 0) or 0)) for r in raw]
    return normalize_oi(pd.DataFrame(rows, columns=OI_COLUMNS))


def fetch_oi_history(
    symbol: str,
    period: str,
    start_ms: int | None = None,
    end_ms: int | None = None,
    *,
    base_url: str = _BINANCE_FUTURES_URL,
    fetch: Callable[[dict], list[dict]] | None = None,
) -> pd.DataFrame:
    """Page Binance OI history (~30d window) -> OI_COLUMNS frame.

    ``symbol`` is the Binance perp pair (e.g. ``BTCUSDT``). ``fetch`` overrides
    the HTTP GET (one page per call) for offline tests.
    """
    if period not in PERIOD_MS:
        raise ValueError(f"unsupported period {period!r}")
    _fetch = fetch or _http_get(base_url)
    frames: list[pd.DataFrame] = []
    cursor = start_ms
    while True:
        params: dict = {"symbol": symbol, "period": period, "limit": _OI_LIMIT}
        if cursor is not None:
            params["startTime"] = cursor
        if end_ms is not None:
            params["endTime"] = end_ms
        page = _fetch(params)
        if not page:
            break
        frames.append(oi_hist_to_frame(page))
        if len(page) < _OI_LIMIT or start_ms is None:
            break
        cursor = int(page[-1]["timestamp"]) + PERIOD_MS[period]
        if end_ms is not None and cursor > end_ms:
            break
    if not frames:
        return pd.DataFrame(columns=OI_COLUMNS)
    return normalize_oi(pd.concat(frames, ignore_index=True))


def current_oi_hl(
    coins: list[str],
    *,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list] | None = None,
) -> dict[str, float]:
    """Current OI (base units) per coin from HL ``metaAndAssetCtxs``."""
    _post = post or _http_post(info_url)
    meta, ctxs = _post({"type": "metaAndAssetCtxs"})
    names = [a["name"] for a in meta.get("universe", [])]
    by_name = {names[i]: ctxs[i] for i in range(min(len(names), len(ctxs)))}
    out: dict[str, float] = {}
    for coin in coins:
        ctx = by_name.get(coin)
        if ctx is not None:
            out[coin] = float(ctx.get("openInterest", 0) or 0)
    return out


def snapshot_oi_hl(
    coins: list[str],
    *,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list] | None = None,
) -> dict[str, tuple[float, float]]:
    """Current ``(oi, oi_value)`` per coin from HL ``metaAndAssetCtxs``.

    ``oi`` is base units; ``oi_value`` = ``oi * markPx`` (USD notional). Used by
    the going-forward snapshot collector (HL has no OI-history endpoint).
    """
    _post = post or _http_post(info_url)
    meta, ctxs = _post({"type": "metaAndAssetCtxs"})
    names = [a["name"] for a in meta.get("universe", [])]
    by_name = {names[i]: ctxs[i] for i in range(min(len(names), len(ctxs)))}
    out: dict[str, tuple[float, float]] = {}
    for coin in coins:
        ctx = by_name.get(coin)
        if ctx is None:
            continue
        oi = float(ctx.get("openInterest", 0) or 0)
        mark = float(ctx.get("markPx", ctx.get("oraclePx", 0)) or 0)
        out[coin] = (oi, oi * mark)
    return out


class OIStore:
    """Per-month Parquet OI cache: ``<root>/open_interest/<source>/<symbol>/<YYYYMM>.parquet``."""

    def __init__(self, root: str | Path = "data_store", source: str = _DEFAULT_SOURCE):
        self.root = Path(root)
        self.source = source

    def _dir(self, symbol: str) -> Path:
        return self.root / "open_interest" / self.source / symbol

    def write(self, symbol: str, df: pd.DataFrame) -> int:
        norm = normalize_oi(df)
        if norm.empty:
            return self._count(symbol)
        d = self._dir(symbol)
        d.mkdir(parents=True, exist_ok=True)
        norm["_m"] = norm["ts"].map(_month_key)
        for month, grp in norm.groupby("_m", sort=True):
            part = d / f"{month}.parquet"
            grp = grp.drop(columns="_m")
            if part.exists():
                grp = normalize_oi(pd.concat([pd.read_parquet(part), grp],
                                             ignore_index=True))
            grp.to_parquet(part, index=False)
        return self._count(symbol)

    def append_snapshot(self, symbol: str, ts: int, oi: float,
                        oi_value: float = 0.0) -> int:
        """Append one going-forward OI snapshot (e.g. from ``current_oi_hl``)."""
        return self.write(symbol, pd.DataFrame([(ts, oi, oi_value)], columns=OI_COLUMNS))

    def _count(self, symbol: str) -> int:
        d = self._dir(symbol)
        return sum(len(pd.read_parquet(p)) for p in d.glob("*.parquet")) if d.exists() else 0

    def read(self, symbol: str, start: int | None = None,
             end: int | None = None) -> pd.DataFrame:
        d = self._dir(symbol)
        if not d.exists():
            return pd.DataFrame(columns=OI_COLUMNS)
        frames = [pd.read_parquet(p) for p in sorted(d.glob("*.parquet"))]
        if not frames:
            return pd.DataFrame(columns=OI_COLUMNS)
        out = normalize_oi(pd.concat(frames, ignore_index=True))
        if start is not None:
            out = out[out["ts"] >= start]
        if end is not None:
            out = out[out["ts"] <= end]
        return out.reset_index(drop=True)


def ingest_oi_binance(
    symbol_map: dict[str, str],
    period: str,
    start_ms: int | None = None,
    end_ms: int | None = None,
    *,
    root: str | Path = "data_store",
    base_url: str = _BINANCE_FUTURES_URL,
    fetch: Callable[[dict], list[dict]] | None = None,
) -> dict[str, int]:
    """Fetch Binance OI history per coin and persist. Returns rows-per-coin.

    ``symbol_map``: canonical symbol (store key) -> Binance perp pair.
    """
    store = OIStore(root, "binance")
    counts: dict[str, int] = {}
    for canonical, pair in symbol_map.items():
        df = fetch_oi_history(pair, period, start_ms, end_ms,
                              base_url=base_url, fetch=fetch)
        counts[canonical] = store.write(canonical, df)
    return counts


def load_oi(
    coins: list[str],
    period: str,
    start_ms: int | None = None,
    end_ms: int | None = None,
    *,
    base_url: str = _BINANCE_FUTURES_URL,
    fetch: Callable[[dict], list[dict]] | None = None,
    store_root: str | Path | None = None,
    binance_pairs: dict[str, str] | None = None,
) -> SeriesOIProvider:
    """Build a SeriesOIProvider for several coins (read store first if given).

    Caveat (same as funding cache, QA-noted): with ``store_root`` set, a miss is
    an *empty* store read — a PARTIAL-range cache (store has some bars but not
    the full window) counts as a hit and is not back-filled. Safe when ingest /
    the going-forward collector cover the window before load.
    """
    pairs = binance_pairs or {c: f"{c}USDT" for c in coins}
    series: dict[str, pd.DataFrame] = {}
    if store_root is not None:
        store = OIStore(store_root, "binance")
        for coin in coins:
            cached = store.read(coin, start_ms, end_ms)
            if cached.empty:
                cached = fetch_oi_history(pairs[coin], period, start_ms, end_ms,
                                          base_url=base_url, fetch=fetch)
                store.write(coin, cached)
                cached = store.read(coin, start_ms, end_ms)
            series[coin] = cached
    else:
        for coin in coins:
            series[coin] = fetch_oi_history(pairs[coin], period, start_ms, end_ms,
                                            base_url=base_url, fetch=fetch)
    return SeriesOIProvider(series)


def _http_get(base_url: str) -> Callable[[dict], list[dict]]:
    import httpx

    def _do(params: dict) -> list[dict]:
        r = httpx.get(f"{base_url}/futures/data/openInterestHist", params=params,
                      timeout=30.0)
        r.raise_for_status()
        return r.json()

    return _do


def _http_post(info_url: str) -> Callable[[dict], list]:
    import httpx

    def _do(body: dict) -> list:
        r = httpx.post(info_url, json=body, timeout=30.0)
        r.raise_for_status()
        return r.json()

    return _do
