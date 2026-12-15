"""Binance klines loader — long historical OHLCV (decision #004).

Pages ``/api/v3/klines`` (1000 rows/call), normalises to ``OHLCV_COLUMNS`` with
``ts`` = candle OPEN-time epoch-ms (UTC), and **drops the last candle if it is
still open** (closeTime in the future) to avoid look-ahead / partial bars.

Network is isolated behind a tiny ``_fetch`` callable so the transform
(``klines_to_frame``) and paging logic are unit-testable without HTTP.
"""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd

from ._compat import OHLCV_COLUMNS

# Binance kline interval -> milliseconds.
INTERVAL_MS: dict[str, int] = {
    "1m": 60_000,
    "3m": 180_000,
    "5m": 300_000,
    "15m": 900_000,
    "30m": 1_800_000,
    "1h": 3_600_000,
    "2h": 7_200_000,
    "4h": 14_400_000,
    "6h": 21_600_000,
    "12h": 43_200_000,
    "1d": 86_400_000,
}

_DEFAULT_BASE_URL = "https://api.binance.com"
FUTURES_BASE_URL = "https://fapi.binance.com"   # USDⓈ-M perps: same kline row format
_LIMIT = 1000


def api_prefix(base_url: str) -> str:
    """``/fapi/v1`` for the USDⓈ-M futures host, ``/api/v3`` for spot (same row format)."""
    return "/fapi/v1" if "fapi." in base_url else "/api/v3"


def klines_to_frame(raw: list[list], *, now_ms: int | None = None,
                    interval_ms: int | None = None) -> pd.DataFrame:
    """Convert a raw Binance klines array to the canonical OHLCV frame.

    Drops any trailing candle whose close-time (col 6) is >= ``now_ms`` — i.e.
    still open. Pass ``now_ms=None`` to keep all rows (e.g. fixed test data).
    """
    if not raw:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    rows = []
    for k in raw:
        open_time = int(k[0])
        close_time = int(k[6])
        if now_ms is not None and close_time >= now_ms:
            continue  # unclosed candle — skip
        rows.append(
            (open_time, float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5]))
        )
    return pd.DataFrame(rows, columns=OHLCV_COLUMNS)


def fetch_klines(
    symbol: str,
    interval: str,
    start_ms: int,
    end_ms: int | None = None,
    *,
    base_url: str = _DEFAULT_BASE_URL,
    fetch: Callable[[dict], list[list]] | None = None,
    now_ms: int | None = None,
) -> pd.DataFrame:
    """Page klines for ``[start_ms, end_ms]`` -> canonical OHLCV frame.

    ``symbol`` is the Binance pair (e.g. ``BTCUSDT``). ``fetch`` overrides the
    HTTP call (one page per call, given query params) for testing.
    """
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval {interval!r}")
    step = INTERVAL_MS[interval]
    _fetch = fetch or _http_fetch(base_url)
    if now_ms is None and fetch is None:
        now_ms = _server_time(base_url)

    frames: list[pd.DataFrame] = []
    cursor = start_ms
    while True:
        params = {"symbol": symbol, "interval": interval,
                  "startTime": cursor, "limit": _LIMIT}
        if end_ms is not None:
            params["endTime"] = end_ms
        page = _fetch(params)
        if not page:
            break
        frames.append(klines_to_frame(page, now_ms=now_ms, interval_ms=step))
        last_open = int(page[-1][0])
        cursor = last_open + step
        if len(page) < _LIMIT:
            break
        if end_ms is not None and cursor > end_ms:
            break

    if not frames:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    out = out.drop_duplicates(subset=["ts"], keep="last")
    out = out.sort_values("ts", kind="mergesort").reset_index(drop=True)
    if end_ms is not None:
        out = out[out["ts"] <= end_ms].reset_index(drop=True)
    return out


def _http_fetch(base_url: str) -> Callable[[dict], list[list]]:
    import httpx

    def _do(params: dict) -> list[list]:
        r = httpx.get(f"{base_url}{api_prefix(base_url)}/klines", params=params, timeout=30.0)
        r.raise_for_status()
        return r.json()

    return _do


def _server_time(base_url: str) -> int:
    import httpx

    r = httpx.get(f"{base_url}{api_prefix(base_url)}/time", timeout=10.0)
    r.raise_for_status()
    return int(r.json()["serverTime"])
