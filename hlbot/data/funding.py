"""Funding-rate providers for the SimBroker (decision #013 → real series).

MVP used flat/zero funding; this adds a real Hyperliquid funding series so the
backtest can charge/credit perp funding honestly. Contract requested by Core:

    funding_rate(symbol, ts) -> float   # rate effective at epoch-ms ``ts``

HL funding accrues hourly; ``fundingRate`` is the per-hour rate. The series
provider does an **as-of** lookup: the most recent funding sample with
``funding_ts <= ts`` (step function); returns 0.0 before the first sample so a
missing/short series degrades to no-funding rather than fabricating one.
"""

from __future__ import annotations

import bisect
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

import pandas as pd

from .store import _month_key

_log = logging.getLogger(__name__)

FUNDING_COLUMNS = ["ts", "rate"]  # ts = epoch ms (funding time, UTC), rate = per-hour

# Hyperliquid's ``fundingHistory`` returns at most 500 rows = ~21 days of hourly stamps.
# A multi-year request is therefore SILENTLY TRUNCATED, which used to be invisible: the
# as-of provider simply carried the last known rate forward for years, fabricating carry
# that no venue ever charged. ``funding_sum`` charges nothing outside coverage instead —
# honest, but just as silent — so ``load_funding`` now says so out loud.
_HL_FUNDING_PAGE = 500

_DEFAULT_INFO_URL = "https://api.hyperliquid.xyz/info"
_DEFAULT_SOURCE = "hyperliquid"


class FundingProvider(Protocol):
    def funding_rate(self, symbol: str, ts: int) -> float: ...

    def funding_sum(self, symbol: str, start_ms: int, end_ms: int) -> float:
        """SUM of the hourly rates STAMPED in ``(start_ms, end_ms]`` — see below."""
        ...


class FlatFundingProvider:
    """Constant funding (MVP default; ``rate=0.0`` = no funding)."""

    def __init__(self, rate: float = 0.0):
        self.rate = float(rate)

    def funding_rate(self, symbol: str, ts: int) -> float:
        return self.rate

    def funding_sum(self, symbol: str, start_ms: int, end_ms: int) -> float:
        """A flat rate integrates trivially: rate x elapsed hours."""
        return self.rate * max(0.0, (end_ms - start_ms) / 3_600_000.0)


class SeriesFundingProvider:
    """As-of funding lookup from a per-symbol time series.

    ``series`` maps symbol -> DataFrame[FUNDING_COLUMNS] (ts ascending).
    Unknown symbol or ``ts`` before the first sample -> 0.0.
    """

    def __init__(self, series: dict[str, pd.DataFrame]):
        self._ts: dict[str, list[int]] = {}
        self._rate: dict[str, list[float]] = {}
        for sym, df in series.items():
            d = df.loc[:, FUNDING_COLUMNS].copy()
            d["ts"] = pd.to_numeric(d["ts"], errors="coerce").astype("int64")
            d["rate"] = pd.to_numeric(d["rate"], errors="coerce").astype("float64")
            d = d.dropna().drop_duplicates("ts", keep="last").sort_values("ts")
            self._ts[sym] = d["ts"].tolist()
            self._rate[sym] = d["rate"].tolist()

    def funding_rate(self, symbol: str, ts: int) -> float:
        tslist = self._ts.get(symbol)
        if not tslist:
            return 0.0
        i = bisect.bisect_right(tslist, ts) - 1
        if i < 0:
            return 0.0
        return self._rate[symbol][i]

    def funding_sum(self, symbol: str, start_ms: int, end_ms: int) -> float:
        """SUM of every hourly rate STAMPED in ``(start_ms, end_ms]``.

        The exact integral the as-of lookup only approximates: HL charges one hourly
        stamp at a time, so a bar's true carry is the SUM of the stamps inside it, not
        ``as-of rate x hours`` (live-execution-audit DEFECT 4, +0.62 %/yr bias on a 1d
        bar). The ``(start, end]`` boundary matches the true-pnl reconstruction: a
        position open AT a stamp pays it, and consecutive bars tile without overlap.
        Missing coverage yields the sum of what IS stored (0.0 for an unknown symbol) —
        it never fabricates a rate.
        """
        tslist = self._ts.get(symbol)
        if not tslist or end_ms <= start_ms:
            return 0.0
        lo = bisect.bisect_right(tslist, start_ms)
        hi = bisect.bisect_right(tslist, end_ms)
        if hi <= lo:
            return 0.0
        return float(sum(self._rate[symbol][lo:hi]))


def funding_to_frame(raw: list[dict]) -> pd.DataFrame:
    """Convert HL fundingHistory objects to FUNDING_COLUMNS frame."""
    if not raw:
        return pd.DataFrame(columns=FUNDING_COLUMNS)
    rows = [(int(r["time"]), float(r["fundingRate"])) for r in raw]
    out = pd.DataFrame(rows, columns=FUNDING_COLUMNS)
    return out.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def fetch_funding_history(
    coin: str,
    start_ms: int,
    end_ms: int,
    *,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list[dict]] | None = None,
) -> pd.DataFrame:
    """Fetch HL funding history for ``[start_ms, end_ms]`` -> FUNDING_COLUMNS frame."""
    body = {"type": "fundingHistory", "coin": coin,
            "startTime": start_ms, "endTime": end_ms}
    _post = post or _http_post(info_url)
    return funding_to_frame(_post(body) or [])


def _normalize_funding(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce to FUNDING_COLUMNS: typed, ts-deduped (keep last), sorted asc."""
    out = df.loc[:, FUNDING_COLUMNS].copy() if not df.empty else pd.DataFrame(
        columns=FUNDING_COLUMNS)
    if out.empty:
        return out
    out["ts"] = pd.to_numeric(out["ts"], errors="coerce").astype("Int64")
    out["rate"] = pd.to_numeric(out["rate"], errors="coerce").astype("float64")
    out = out.dropna(subset=["ts"])
    out["ts"] = out["ts"].astype("int64")
    out = out.drop_duplicates("ts", keep="last").sort_values("ts")
    return out.reset_index(drop=True)


class FundingStore:
    """Per-month Parquet cache for funding series (separate from the OHLCV store).

    Layout: ``<root>/funding/<source>/<symbol>/<YYYYMM>.parquet``, schema
    ``[ts, rate]``. Does NOT reuse the OHLCV ``normalize_ohlcv`` (different
    schema). Append-only, ts-deduped, month-partitioned — mirrors ParquetStore.
    """

    def __init__(self, root: str | Path = "data_store", source: str = _DEFAULT_SOURCE):
        self.root = Path(root)
        self.source = source

    def _dir(self, symbol: str) -> Path:
        return self.root / "funding" / self.source / symbol

    def write(self, symbol: str, df: pd.DataFrame) -> int:
        norm = _normalize_funding(df)
        if norm.empty:
            return self._count(symbol)
        d = self._dir(symbol)
        d.mkdir(parents=True, exist_ok=True)
        norm["_m"] = norm["ts"].map(_month_key)
        for month, grp in norm.groupby("_m", sort=True):
            part = d / f"{month}.parquet"
            grp = grp.drop(columns="_m")
            if part.exists():
                grp = _normalize_funding(
                    pd.concat([pd.read_parquet(part), grp], ignore_index=True))
            grp.to_parquet(part, index=False)
        return self._count(symbol)

    def _count(self, symbol: str) -> int:
        d = self._dir(symbol)
        return sum(len(pd.read_parquet(p)) for p in d.glob("*.parquet")) if d.exists() else 0

    def read(self, symbol: str, start: int | None = None,
             end: int | None = None) -> pd.DataFrame:
        d = self._dir(symbol)
        if not d.exists():
            return pd.DataFrame(columns=FUNDING_COLUMNS)
        frames = [pd.read_parquet(p) for p in sorted(d.glob("*.parquet"))]
        if not frames:
            return pd.DataFrame(columns=FUNDING_COLUMNS)
        out = _normalize_funding(pd.concat(frames, ignore_index=True))
        if start is not None:
            out = out[out["ts"] >= start]
        if end is not None:
            out = out[out["ts"] <= end]
        return out.reset_index(drop=True)


def ingest_funding(
    coins: list[str],
    start_ms: int,
    end_ms: int,
    *,
    root: str | Path = "data_store",
    source: str = _DEFAULT_SOURCE,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list[dict]] | None = None,
) -> dict[str, int]:
    """Fetch HL funding for each coin and persist to the FundingStore."""
    store = FundingStore(root, source)
    return {
        coin: store.write(
            coin, fetch_funding_history(coin, start_ms, end_ms, info_url=info_url, post=post)
        )
        for coin in coins
    }


def load_funding(
    coins: list[str],
    start_ms: int,
    end_ms: int,
    *,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list[dict]] | None = None,
    store_root: str | Path | None = None,
    source: str = _DEFAULT_SOURCE,
) -> SeriesFundingProvider:
    """Build a SeriesFundingProvider for several coins (decision #015 signature).

    Default: one fetch per coin (network). With ``store_root`` set, read each
    coin from the FundingStore first; on a miss, fetch + persist + use — so
    repeat backtests run fully offline-reproducible.

    Caveat (MVP, QA-noted): miss = *empty* store read. A PARTIAL-range cache
    (store has some bars but not the full ``[start, end]`` tail) counts as a hit
    and is NOT back-filled — safe when ``ingest_funding`` covers the window
    before load (current use). For freely-varying ranges, compare coverage
    instead of emptiness.
    """
    if store_root is None:
        series = {
            coin: fetch_funding_history(coin, start_ms, end_ms, info_url=info_url, post=post)
            for coin in coins
        }
        _warn_coverage(series, start_ms, end_ms, source="network fetch")
        return SeriesFundingProvider(series)

    store = FundingStore(store_root, source)
    series: dict[str, pd.DataFrame] = {}
    for coin in coins:
        cached = store.read(coin, start_ms, end_ms)
        if cached.empty:  # miss -> fetch, persist, use
            fetched = fetch_funding_history(
                coin, start_ms, end_ms, info_url=info_url, post=post)
            store.write(coin, fetched)
            cached = store.read(coin, start_ms, end_ms)
        series[coin] = cached
    _warn_coverage(series, start_ms, end_ms, source=f"FundingStore({store_root})")
    return SeriesFundingProvider(series)


def _warn_coverage(series: dict[str, pd.DataFrame], start_ms: int, end_ms: int,
                   *, source: str) -> None:
    """Log loudly when a funding series does not span the requested window.

    A partial series is not an error — the provider charges nothing where it has no data,
    which is the only honest option — but an unflagged partial series silently under-bills
    a backtest, which is how a cost model quietly stops being a cost model. One HL fetch
    returns at most 500 hourly stamps (~21 days), so ANY multi-week backtest that does not
    read from a pre-ingested store hits this.
    """
    hour = 3_600_000
    for coin, frame in series.items():
        if frame is None or frame.empty:
            _log.warning("funding %s: EMPTY series from %s — the backtest will charge "
                         "NO funding for this coin", coin, source)
            continue
        first, last = int(frame["ts"].min()), int(frame["ts"].max())
        missing_head = max(0, (first - start_ms) // hour)
        missing_tail = max(0, (end_ms - last) // hour)
        if missing_head or missing_tail:
            _log.warning(
                "funding %s: series from %s covers only %d stamps (%d..%d); %d hour(s) "
                "before the window and %d after are UNCHARGED%s",
                coin, source, len(frame), first, last, missing_head, missing_tail,
                " — an HL fetch is capped at 500 rows, pass execution.funding.store_root "
                "to read a pre-ingested store instead"
                if len(frame) >= _HL_FUNDING_PAGE else "")


def _http_post(info_url: str) -> Callable[[dict], list[dict]]:
    import httpx

    def _do(body: dict) -> list[dict]:
        r = httpx.post(info_url, json=body, timeout=30.0)
        r.raise_for_status()
        return r.json()

    return _do
