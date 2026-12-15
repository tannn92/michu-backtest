"""US stock/index daily OHLCV loader — Wyckoff native-habitat data (decision: PM
us-stock-data-wyckoff).

Source: **stooq** free daily CSV (no API key): ``https://stooq.com/q/d/l/?s=<sym>.us&i=d``
returns ``Date,Open,High,Low,Close,Volume``. Stocks are a separate store source
(``source="stock"``) kept apart from crypto (binance/hyperliquid); daily bars are
enough for Wyckoff accumulation/distribution swing analysis on real institutional
volume.

Network is isolated behind an injectable ``get`` callable (url -> csv text) so the
transform (``stooq_csv_to_frame``) is unit-testable offline, mirroring
``binance_loader``/``hl_collector``. ``ts`` = bar date at UTC midnight, epoch-ms.
"""
from __future__ import annotations

import io
import logging
from collections.abc import Callable

import pandas as pd

from ._compat import OHLCV_COLUMNS

log = logging.getLogger("hlbot.data.stock_loader")

# Index proxies + high-liquidity large-caps with real institutional volume
# (Wyckoff needs genuine accumulation/distribution). Store keys = tickers.
US_STOCK_UNIVERSE: list[str] = [
    "SPY", "QQQ",                                    # index proxies
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA",
    "JPM", "XOM", "JNJ", "V", "WMT",                 # large-cap across sectors
]

_STOOQ_DAILY = "https://stooq.com/q/d/l/?s={sym}&i=d"
_DAY_MS = 86_400_000


def stooq_symbol(symbol: str) -> str:
    """Canonical ticker -> stooq symbol (US listings use the ``.us`` suffix)."""
    return f"{symbol.lower()}.us"


def stooq_daily_url(symbol: str) -> str:
    return _STOOQ_DAILY.format(sym=stooq_symbol(symbol))


def stooq_csv_to_frame(csv_text: str) -> pd.DataFrame:
    """Parse stooq daily CSV -> canonical OHLCV frame (deduped, sorted, ts asc).

    Rows with a non-numeric field (stooq serves ``N/D`` for missing data) are
    dropped; duplicate dates keep the last occurrence. Empty / ``No data`` input
    returns an empty canonical frame.
    """
    text = (csv_text or "").strip()
    if not text or not text.lower().startswith("date"):
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    raw = pd.read_csv(io.StringIO(text))
    if raw.empty or "Date" not in raw.columns:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out = pd.DataFrame({
        "ts": pd.to_datetime(raw["Date"], utc=True, errors="coerce"),
        "open": pd.to_numeric(raw["Open"], errors="coerce"),
        "high": pd.to_numeric(raw["High"], errors="coerce"),
        "low": pd.to_numeric(raw["Low"], errors="coerce"),
        "close": pd.to_numeric(raw["Close"], errors="coerce"),
        "volume": pd.to_numeric(raw.get("Volume", 0), errors="coerce"),
    })
    out = out.dropna(subset=["ts", "open", "high", "low", "close"])
    if out.empty:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    # pandas may parse dates at us/ns resolution; force ns then -> epoch-ms.
    out["ts"] = (out["ts"].dt.as_unit("ns").astype("int64") // 1_000_000).astype("int64")
    out["volume"] = out["volume"].fillna(0.0)
    out = out.drop_duplicates(subset=["ts"], keep="last")
    out = out.sort_values("ts", kind="mergesort").reset_index(drop=True)
    return out[OHLCV_COLUMNS]


def _solve_stooq_pow(html: str) -> tuple[str, int] | None:
    """Solve stooq's JS proof-of-work anti-bot challenge.

    The gate serves a page with ``c="<token>",d=<N>`` and asks for an ``n`` such
    that ``sha256(c + str(n))`` hex-starts with ``N`` zeros. Returns ``(c, n)`` or
    ``None`` if the page isn't a challenge. Deterministic + offline-testable.
    """
    import hashlib
    import re

    mc = re.search(r'c="([^"]+)"', html)
    md = re.search(r",d=(\d+),", html)
    if not mc or not md:
        return None
    c, prefix = mc.group(1), "0" * int(md.group(1))
    n = 0
    while True:
        if hashlib.sha256(f"{c}{n}".encode()).hexdigest().startswith(prefix):
            return c, n
        n += 1


def _http_get(url: str) -> str:
    import httpx

    headers = {"User-Agent": "Mozilla/5.0 (michu-data-stock-loader)"}
    with httpx.Client(timeout=30.0, follow_redirects=True, headers=headers) as client:
        r = client.get(url)
        if "requires JavaScript" in r.text or "__verify" in r.text:
            sol = _solve_stooq_pow(r.text)
            if sol is not None:
                c, n = sol
                client.post("https://stooq.com/__verify", data={"c": c, "n": n})
                r = client.get(url)  # retry with the verification cookie set
        r.raise_for_status()
        return r.text


def fetch_stooq_daily(symbol: str, *, get: Callable[[str], str] | None = None) -> pd.DataFrame:
    """Fetch full daily history for ``symbol`` from stooq -> canonical OHLCV frame."""
    _get = get or _http_get
    return stooq_csv_to_frame(_get(stooq_daily_url(symbol)))


def yf_frame_to_ohlcv(df: "pd.DataFrame | None") -> pd.DataFrame:
    """Normalize a yfinance ``download`` frame -> canonical OHLCV (ts epoch-ms UTC).

    yfinance returns a DatetimeIndex with columns Open/High/Low/Close/Volume
    (MultiIndex ``(field, ticker)`` for a single symbol too). Deduped, sorted,
    split/div-adjusted (caller passes auto_adjust=True) for continuous history.
    """
    if df is None or getattr(df, "empty", True):
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    d = df.copy()
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = d.columns.get_level_values(0)
    idx = pd.to_datetime(d.index, utc=True).as_unit("ns")
    out = pd.DataFrame({
        "ts": (idx.asi8 // 1_000_000).astype("int64"),
        "open": pd.to_numeric(d["Open"], errors="coerce").to_numpy(),
        "high": pd.to_numeric(d["High"], errors="coerce").to_numpy(),
        "low": pd.to_numeric(d["Low"], errors="coerce").to_numpy(),
        "close": pd.to_numeric(d["Close"], errors="coerce").to_numpy(),
        "volume": pd.to_numeric(d["Volume"], errors="coerce").fillna(0.0).to_numpy(),
    })
    out = out.dropna(subset=["ts", "open", "high", "low", "close"])
    if out.empty:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out = out.drop_duplicates(subset=["ts"], keep="last")
    return out.sort_values("ts", kind="mergesort").reset_index(drop=True)[OHLCV_COLUMNS]


def _yf_download(symbol: str, *, period: str, start: str | None):  # pragma: no cover
    import yfinance as yf

    kw = dict(interval="1d", auto_adjust=True, progress=False)
    if start:
        return yf.download(symbol, start=start, **kw)
    return yf.download(symbol, period=period, **kw)


def fetch_yf_daily(symbol: str, *, period: str = "10y", start: str | None = None,
                   download: Callable[..., "pd.DataFrame"] | None = None) -> pd.DataFrame:
    """Fetch daily OHLCV for ``symbol`` from Yahoo Finance -> canonical frame.

    ``download`` (returns a yfinance-style frame) is injectable for offline tests.
    Default history window is 10y (Wyckoff swing needs multiple cycles); pass
    ``period="max"`` or an explicit ``start`` for more.
    """
    _dl = download or _yf_download
    return yf_frame_to_ohlcv(_dl(symbol, period=period, start=start))


def daily_gap_report(df: pd.DataFrame, *, max_gap_days: int = 4) -> dict:
    """Integrity summary for a daily frame: rows, dup count, and gaps larger than
    ``max_gap_days`` calendar days (a normal Fri->Mon weekend is 3 days, so the
    default only flags holes beyond a long weekend — real missing data, not
    market closures). ``max_gap_days`` in days."""
    if df.empty:
        return {"rows": 0, "dups": 0, "large_gaps": 0, "max_gap_days": 0}
    ts = df["ts"].to_numpy()
    dups = int(len(ts) - len(set(ts.tolist())))
    if len(ts) < 2:
        return {"rows": int(len(ts)), "dups": dups, "large_gaps": 0, "max_gap_days": 0}
    diffs_days = (ts[1:] - ts[:-1]) / _DAY_MS
    large = int((diffs_days > max_gap_days).sum())
    return {
        "rows": int(len(ts)), "dups": dups, "large_gaps": large,
        "max_gap_days": int(diffs_days.max()),
    }


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - CLI glue
    """CLI: fetch the US stock universe from stooq and ingest into the store."""
    import argparse

    from .ingest import ingest_stock
    from .store import ParquetStore

    p = argparse.ArgumentParser(description="Ingest US stock daily OHLCV (stooq)")
    p.add_argument("--root", default="data_store", help="store root")
    p.add_argument("--symbols", default=",".join(US_STOCK_UNIVERSE),
                   help="comma-separated tickers (default: full universe)")
    p.add_argument("--manifest", action="store_true",
                   help="record a manifest entry + print integrity per symbol")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    store = ParquetStore(args.root)
    counts = ingest_stock(store, symbols, manifest_root=args.root if args.manifest else None)
    for sym in symbols:
        df = store.read("stock", sym, "1d")
        rep = daily_gap_report(df)
        print(f"{sym}: {counts.get(sym, 0)} rows | dups={rep['dups']} "
              f"large_gaps={rep['large_gaps']} max_gap={rep['max_gap_days']}d "
              f"| range={df['ts'].iloc[0] if not df.empty else '-'}"
              f"..{df['ts'].iloc[-1] if not df.empty else '-'}")
    return 0


def vn_history_to_frame(raw: pd.DataFrame | None) -> pd.DataFrame:
    """Convert a vnstock ``quote.history()`` frame (columns time/open/high/low/close/
    volume) to the canonical OHLCV frame (ts=epoch-ms UTC, deduped, sorted asc).

    VN prices are served in thousand-VND (already split/dividend-adjusted by the
    source); kept as-is — relative TA (SMA/returns) is scale-free. The ``time`` column
    is a naive trading-date Timestamp → treated as UTC midnight (same date-keying as the
    stooq/US daily path) so the store stays uniform across markets.
    """
    if raw is None or len(raw) == 0:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    df = raw.rename(columns={"time": "ts"})
    if "ts" not in df.columns:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out = pd.DataFrame({
        "ts": pd.to_datetime(df["ts"], utc=True, errors="coerce"),
        "open": pd.to_numeric(df["open"], errors="coerce"),
        "high": pd.to_numeric(df["high"], errors="coerce"),
        "low": pd.to_numeric(df["low"], errors="coerce"),
        "close": pd.to_numeric(df["close"], errors="coerce"),
        "volume": pd.to_numeric(df.get("volume", 0), errors="coerce"),
    })
    out = out.dropna(subset=["ts", "open", "high", "low", "close"])
    if out.empty:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out["ts"] = (out["ts"].dt.as_unit("ns").astype("int64") // 1_000_000).astype("int64")
    out["volume"] = out["volume"].fillna(0.0)
    out = out.drop_duplicates(subset=["ts"], keep="last")
    out = out.sort_values("ts", kind="mergesort").reset_index(drop=True)
    return out[OHLCV_COLUMNS]


def fetch_vn_history(symbol: str, *, interval: str = "1D", start: str = "2010-01-01",
                     end: str | None = None, source: str = "VCI",
                     client: Callable[..., pd.DataFrame] | None = None) -> pd.DataFrame:
    """Fetch VN-equity OHLCV via ``vnstock`` (VCI/TCBS) -> canonical frame.

    ``interval`` ∈ {1D, 1H, 15m, 5m, 1m} (VCI intraday history reaches back ~2.8y from
    2023-09; daily reaches inception). ``client`` injects a ``(symbol, interval, start,
    end) -> raw frame`` callable for offline tests; the default path lazily imports
    ``vnstock`` (optional dep) so the module imports without it. ``end`` defaults to today.
    """
    if client is not None:
        raw = client(symbol, interval, start, end or "")
    else:  # pragma: no cover - network + optional dep
        import datetime

        from vnstock import Vnstock
        end = end or datetime.date.today().isoformat()
        raw = Vnstock().stock(symbol=symbol, source=source).quote.history(
            start=start, end=end, interval=interval)
    return vn_history_to_frame(raw)


def fetch_vn_daily(symbol: str, *, start: str = "2010-01-01", end: str | None = None,
                   source: str = "VCI",
                   client: Callable[..., pd.DataFrame] | None = None) -> pd.DataFrame:
    """Daily convenience wrapper over :func:`fetch_vn_history` (interval=1D).

    ``client`` (offline test hook) is called as ``client(symbol, start, end)`` for
    backward-compat; intraday callers use :func:`fetch_vn_history` directly.
    """
    _c = None if client is None else (lambda sym, _iv, st, en: client(sym, st, en))
    return fetch_vn_history(symbol, interval="1D", start=start, end=end,
                            source=source, client=_c)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
