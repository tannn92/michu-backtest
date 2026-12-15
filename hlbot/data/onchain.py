"""On-chain / alt-data ingestion — orthogonal (non-price) signals (PM onchain-survey).

The price-derived avenues (PA, Wyckoff, rsi2, XS-mom, TSMOM) all collapsed to
exposure-management, not alpha. The one un-touched orthogonal frontier is on-chain /
alt-data (money flow, supply, chain activity) — independent of the price series.

This module stores single-value daily series (stablecoin supply, DEX volume, …) in a
dedicated ``<root>/onchain/<metric>/<YYYYMM>.parquet`` namespace, schema ``[ts, value]``
(ts = epoch-ms, UTC, daily). It deliberately does NOT reuse the OHLCV ParquetStore
(6-column schema) — it mirrors FundingStore's lightweight per-metric layout instead.

Fetchers wrap FREE, key-less DefiLlama endpoints; the HTTP call is isolated behind a
``fetch`` callable so the transforms are unit-testable offline. Read-only network.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pandas as pd

ONCHAIN_COLUMNS = ["ts", "value"]

_STABLECOIN_URL = "https://stablecoins.llama.fi/stablecoincharts/all"
_DEX_URL = ("https://api.llama.fi/overview/dexs"
            "?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true")
_TVL_URL = "https://api.llama.fi/v2/historicalChainTvl"
_BLOCKCHAIN_COM_URL = ("https://api.blockchain.info/charts/{chart}"
                       "?timespan=all&format=json&sampled=false")


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce to ``[ts, value]``: typed int64 ts / float value, sorted, dedup keep-last."""
    if df.empty:
        return pd.DataFrame(columns=ONCHAIN_COLUMNS)
    out = df.loc[:, ONCHAIN_COLUMNS].copy()
    out["ts"] = out["ts"].astype("int64")
    out["value"] = out["value"].astype("float64")
    out = out.drop_duplicates(subset=["ts"], keep="last")
    return out.sort_values("ts", kind="mergesort").reset_index(drop=True)


def _month_key(ts_ms: int) -> str:
    return pd.Timestamp(ts_ms, unit="ms", tz="UTC").strftime("%Y%m")


# --- transforms (pure; unit-tested offline) ---------------------------------------

def defillama_stablecoin_to_frame(raw: list[dict]) -> pd.DataFrame:
    """``stablecoincharts/all`` → ``[ts, value]``. ``date`` is epoch-SECONDS; value is
    total USD-pegged circulating (``totalCirculatingUSD.peggedUSD``). Rows with a missing
    or null peggedUSD are skipped."""
    rows = []
    for r in raw:
        val = (r.get("totalCirculatingUSD") or {}).get("peggedUSD")
        if val is None:
            continue
        rows.append((int(r["date"]) * 1000, float(val)))
    return _normalize(pd.DataFrame(rows, columns=ONCHAIN_COLUMNS))


def defillama_dex_to_frame(raw: dict) -> pd.DataFrame:
    """``overview/dexs`` → ``[ts, value]`` from ``totalDataChart`` = ``[[ts_sec, vol], …]``."""
    rows = [(int(ts) * 1000, float(v)) for ts, v in raw.get("totalDataChart", [])
            if v is not None]
    return _normalize(pd.DataFrame(rows, columns=ONCHAIN_COLUMNS))


def defillama_tvl_to_frame(raw: list[dict]) -> pd.DataFrame:
    """``v2/historicalChainTvl`` → ``[ts, value]``. ``[{"date": sec, "tvl": val}, …]``."""
    rows = [(int(r["date"]) * 1000, float(r["tvl"])) for r in raw
            if r.get("tvl") is not None]
    return _normalize(pd.DataFrame(rows, columns=ONCHAIN_COLUMNS))


def blockchain_com_chart_to_frame(raw: dict) -> pd.DataFrame:
    """Blockchain.com ``charts/<name>`` → ``[ts, value]`` from ``values`` = ``[{x: sec, y}]``."""
    rows = [(int(p["x"]) * 1000, float(p["y"])) for p in raw.get("values", [])
            if p.get("y") is not None]
    return _normalize(pd.DataFrame(rows, columns=ONCHAIN_COLUMNS))


# --- fetchers (network isolated behind ``fetch``) ---------------------------------

def _http_get(url: str):
    import httpx

    r = httpx.get(url, timeout=30.0)
    r.raise_for_status()
    return r.json()


def fetch_defillama_stablecoin_supply(
    *, fetch: Callable[[str], object] | None = None) -> pd.DataFrame:
    """Daily total stablecoin USD supply (proxy for crypto money-supply / risk appetite)."""
    _fetch = fetch or _http_get
    return defillama_stablecoin_to_frame(_fetch(_STABLECOIN_URL))


def fetch_defillama_dex_volume(
    *, fetch: Callable[[str], object] | None = None) -> pd.DataFrame:
    """Daily aggregate DEX volume across all chains (proxy for on-chain trading activity)."""
    _fetch = fetch or _http_get
    return defillama_dex_to_frame(_fetch(_DEX_URL))


def fetch_defillama_tvl(
    *, fetch: Callable[[str], object] | None = None) -> pd.DataFrame:
    """Daily total DeFi TVL across all chains (DeFi-capital / risk-on proxy)."""
    _fetch = fetch or _http_get
    return defillama_tvl_to_frame(_fetch(_TVL_URL))


def fetch_blockchain_com_chart(
    chart: str, *, fetch: Callable[[str], object] | None = None) -> pd.DataFrame:
    """A Blockchain.com BTC chart series (e.g. ``n-unique-addresses``, ``n-transactions``,
    ``hash-rate``) → ``[ts, value]`` daily. Network-fundamentals, orthogonal to price."""
    _fetch = fetch or _http_get
    return blockchain_com_chart_to_frame(_fetch(_BLOCKCHAIN_COM_URL.format(chart=chart)))


# --- store ------------------------------------------------------------------------

class OnchainStore:
    """Per-month Parquet cache for single-value on-chain series.

    Layout ``<root>/onchain/<metric>/<YYYYMM>.parquet``, schema ``[ts, value]``.
    Append-only, ts-deduped keep-last, month-partitioned — mirrors FundingStore.
    """

    def __init__(self, root: str | Path = "data_store"):
        self.root = Path(root)

    def _dir(self, metric: str) -> Path:
        return self.root / "onchain" / metric

    def write(self, metric: str, df: pd.DataFrame) -> int:
        norm = _normalize(df)
        if norm.empty:
            return self._count(metric)
        d = self._dir(metric)
        d.mkdir(parents=True, exist_ok=True)
        norm["_m"] = norm["ts"].map(_month_key)
        for month, grp in norm.groupby("_m", sort=True):
            part = d / f"{month}.parquet"
            grp = grp.drop(columns="_m")
            if part.exists():
                grp = _normalize(pd.concat([pd.read_parquet(part), grp], ignore_index=True))
            grp.to_parquet(part, index=False)
        return self._count(metric)

    def _count(self, metric: str) -> int:
        d = self._dir(metric)
        return sum(len(pd.read_parquet(p)) for p in d.glob("*.parquet")) if d.exists() else 0

    def read(self, metric: str, start: int | None = None,
             end: int | None = None) -> pd.DataFrame:
        d = self._dir(metric)
        if not d.exists():
            return pd.DataFrame(columns=ONCHAIN_COLUMNS)
        frames = [pd.read_parquet(p) for p in sorted(d.glob("*.parquet"))]
        if not frames:
            return pd.DataFrame(columns=ONCHAIN_COLUMNS)
        out = _normalize(pd.concat(frames, ignore_index=True))
        if start is not None:
            out = out[out["ts"] >= start]
        if end is not None:
            out = out[out["ts"] <= end]
        return out.reset_index(drop=True)
