"""Binance modern-effort features for the BTC backtest feed (decision: PM
btc-modern-effort-ingestion). ALL sources FREE — no Tardis/Velo (>$200 guardrail).

Effort columns aligned to the OHLCV bar grid (tf 1h + 1d), no-lookahead
(bar-open floored; a bar's effort is complete at its close):

- **CVD** (this module's core) from spot ``aggTrades`` (data.binance.vision). The
  taker aggressor sign: ``isBuyerMaker == false`` → the taker BOUGHT (+qty);
  ``true`` → the taker SOLD (−qty). Bar delta = Σ signed qty; CVD = cumsum.
  From 2024 BTC flow migrated to the zero-fee BTCFDUSD pair (see
  docs/data-btc-volume-caveat.md), so BTCUSDT + BTCFDUSD deltas are SUMMED per bar
  to keep CVD complete.
- OI (futures metrics) and funding (fapi) land in the same store — added next.

Network stays behind injectable callables so parsing/aggregation is unit-testable
offline, mirroring binance_loader/hl_collector.
"""
from __future__ import annotations

import io
import logging
import os
from pathlib import Path

import pandas as pd

from .binance_loader import INTERVAL_MS

log = logging.getLogger("hlbot.data.binance_effort")

_AGG_COLS = ["aggId", "price", "qty", "firstId", "lastId", "ts",
             "isBuyerMaker", "isBestMatch"]
_OUT_COLS = ["ts", "price", "qty", "is_buyer_maker"]


def _to_bool(series: pd.Series) -> pd.Series:
    """Binance dumps ``true``/``false`` (sometimes ``True``/``1``) for isBuyerMaker."""
    return series.astype(str).str.strip().str.lower().isin(("true", "1"))


def parse_agg_trades(csv_text: str) -> pd.DataFrame:
    """Parse a headerless Binance ``aggTrades`` CSV -> [ts, price, qty, is_buyer_maker].

    Columns: aggId,price,qty,firstId,lastId,ts(ms),isBuyerMaker,isBestMatch.
    """
    text = (csv_text or "").strip()
    if not text:
        return pd.DataFrame(columns=_OUT_COLS)
    raw = pd.read_csv(io.StringIO(text), header=None, names=_AGG_COLS)
    if raw.empty:
        return pd.DataFrame(columns=_OUT_COLS)
    ts = raw["ts"].astype("int64")
    # Newer binance.vision dumps use MICROSECOND timestamps (16-digit); ms is
    # ~1.7e12 (13-digit), µs ~1.7e15. Normalize anything ≥1e14 down to ms.
    ts = ts.where(ts < 10**14, ts // 1000)
    out = pd.DataFrame({
        "ts": ts,
        "price": pd.to_numeric(raw["price"], errors="coerce"),
        "qty": pd.to_numeric(raw["qty"], errors="coerce"),
        "is_buyer_maker": _to_bool(raw["isBuyerMaker"]),
    })
    return out.dropna(subset=["price", "qty"]).reset_index(drop=True)


def agg_trades_bar_delta(df: pd.DataFrame, interval: str) -> pd.DataFrame:
    """Signed taker volume summed per bar -> [ts, cvd_delta] (ts = bar-open).

    signed = +qty when the taker bought (is_buyer_maker False), −qty when the
    taker sold (is_buyer_maker True). Trades are bucketed into the bar whose open
    is ``ts − (ts mod interval_ms)`` (no-lookahead: a trade only affects its own bar).
    """
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval {interval!r}")
    if df.empty:
        return pd.DataFrame(columns=["ts", "cvd_delta"])
    step = INTERVAL_MS[interval]
    signed = df["qty"].where(~df["is_buyer_maker"], -df["qty"])
    bar = (df["ts"] // step) * step
    out = (pd.DataFrame({"ts": bar, "cvd_delta": signed})
           .groupby("ts", as_index=False)["cvd_delta"].sum())
    return out.sort_values("ts", kind="mergesort").reset_index(drop=True)


def combine_bar_deltas(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Sum per-bar deltas across pairs (BTCUSDT + BTCFDUSD fee-migration fix)."""
    frames = [f for f in frames if f is not None and not f.empty]
    if not frames:
        return pd.DataFrame(columns=["ts", "cvd_delta"])
    out = (pd.concat(frames, ignore_index=True)
           .groupby("ts", as_index=False)["cvd_delta"].sum())
    return out.sort_values("ts", kind="mergesort").reset_index(drop=True)


def bar_delta_to_cvd(df: pd.DataFrame) -> pd.DataFrame:
    """Cumulative CVD from per-bar deltas -> [ts, cvd_delta, cvd] (sorted ts asc)."""
    if df.empty:
        return pd.DataFrame(columns=["ts", "cvd_delta", "cvd"])
    out = df.sort_values("ts", kind="mergesort").reset_index(drop=True).copy()
    out["cvd"] = out["cvd_delta"].cumsum()
    return out[["ts", "cvd_delta", "cvd"]]


# --- Open Interest (futures metrics, data.binance.vision) --------------------
_OI_OUT = ["ts", "oi", "oi_value", "ls_ratio", "taker_ratio"]


def parse_oi_metrics(csv_text: str) -> pd.DataFrame:
    """Parse a Binance futures ``metrics`` CSV (5-min) -> [ts, oi, oi_value,
    ls_ratio, taker_ratio].

    Source columns (header row present): create_time, symbol, sum_open_interest,
    sum_open_interest_value, count_toptrader_long_short_ratio,
    sum_toptrader_long_short_ratio, count_long_short_ratio,
    sum_taker_long_short_vol_ratio. ``ls_ratio`` = the global accounts long/short
    ratio (count_long_short_ratio); ``taker_ratio`` = taker buy/sell vol ratio.
    """
    text = (csv_text or "").strip()
    if not text:
        return pd.DataFrame(columns=_OI_OUT)
    raw = pd.read_csv(io.StringIO(text))
    if raw.empty or "create_time" not in raw.columns:
        return pd.DataFrame(columns=_OI_OUT)
    ts = pd.to_datetime(raw["create_time"], utc=True).dt.as_unit("ns").astype("int64")
    out = pd.DataFrame({
        "ts": (ts // 1_000_000).astype("int64"),
        "oi": pd.to_numeric(raw["sum_open_interest"], errors="coerce"),
        "oi_value": pd.to_numeric(raw["sum_open_interest_value"], errors="coerce"),
        "ls_ratio": pd.to_numeric(raw.get("count_long_short_ratio"), errors="coerce"),
        "taker_ratio": pd.to_numeric(
            raw.get("sum_taker_long_short_vol_ratio"), errors="coerce"),
    })
    return out.dropna(subset=["oi"]).sort_values("ts").reset_index(drop=True)


_OI_BAR = ["ts", "oi", "oi_value", "ls_ratio", "taker_ratio"]


def _oi_last_in_bar(df: pd.DataFrame, interval: str) -> pd.DataFrame:
    """Last 5-min OI reading within each bar (no delta) -> [ts, oi, oi_value,
    ls_ratio, taker_ratio]. The delta is cross-bar so it's added by the caller
    (keeps the streaming accumulator's per-day slices delta-free)."""
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval {interval!r}")
    if df is None or df.empty:
        return pd.DataFrame(columns=_OI_BAR)
    step = INTERVAL_MS[interval]
    d = df.sort_values("ts", kind="mergesort").copy()
    d["bar"] = (d["ts"] // step) * step
    last = d.groupby("bar", as_index=False).last()
    return pd.DataFrame({
        "ts": last["bar"].astype("int64"),
        "oi": last["oi"], "oi_value": last["oi_value"],
        "ls_ratio": last["ls_ratio"], "taker_ratio": last["taker_ratio"],
    }).sort_values("ts").reset_index(drop=True)


def oi_metrics_bar(df: pd.DataFrame, interval: str) -> pd.DataFrame:
    """Resample 5-min OI metrics to the bar grid -> [ts, oi, oi_value, oi_delta,
    ls_ratio, taker_ratio] (last reading per bar + bar-over-bar oi_delta, first=0)."""
    out = _oi_last_in_bar(df, interval)
    if out.empty:
        return pd.DataFrame(columns=["ts", "oi", "oi_value", "oi_delta",
                                     "ls_ratio", "taker_ratio"])
    out["oi_delta"] = out["oi"].diff().fillna(0.0)
    return out[["ts", "oi", "oi_value", "oi_delta", "ls_ratio", "taker_ratio"]]


# --- Funding (fapi/v1/fundingRate, settled every 8h) -------------------------
_FUND_OUT = ["ts", "funding"]


def parse_binance_funding(raw: list[dict]) -> pd.DataFrame:
    """Parse fapi ``fundingRate`` rows -> [ts, funding] (ts = fundingTime ms)."""
    if not raw:
        return pd.DataFrame(columns=_FUND_OUT)
    df = pd.DataFrame(raw)
    out = pd.DataFrame({
        "ts": pd.to_numeric(df["fundingTime"], errors="coerce"),
        "funding": pd.to_numeric(df["fundingRate"], errors="coerce"),
    }).dropna(subset=["ts"])
    out["ts"] = out["ts"].astype("int64")
    return out.sort_values("ts").reset_index(drop=True)[_FUND_OUT]


def funding_to_bar_grid(funding_df: pd.DataFrame, bar_ts) -> pd.DataFrame:
    """Forward-fill the 8h funding rate onto a bar grid -> [ts, funding].

    Each bar carries the last funding settled at/before its open (no-lookahead);
    bars before the first funding are NaN.
    """
    bars = pd.DataFrame({"ts": pd.Series(list(bar_ts), dtype="int64")})
    bars = bars.sort_values("ts").reset_index(drop=True)
    if funding_df is None or funding_df.empty:
        bars["funding"] = float("nan")
        return bars[_FUND_OUT]
    f = funding_df.sort_values("ts").reset_index(drop=True)
    out = pd.merge_asof(bars, f, on="ts", direction="backward")
    return out[_FUND_OUT]


# --- Assembly + store --------------------------------------------------------
EFFORT_COLS = ["ts", "cvd", "cvd_delta", "oi", "oi_value", "oi_delta",
               "funding", "ls_ratio", "taker_ratio"]


def _month_key(ts_ms: int) -> str:
    d = pd.Timestamp(int(ts_ms), unit="ms", tz="UTC")
    return f"{d.year:04d}{d.month:02d}"


def assemble_effort(cvd_df: pd.DataFrame, oi_df: pd.DataFrame,
                    funding_df: pd.DataFrame) -> pd.DataFrame:
    """Outer-merge CVD + OI + funding on the bar ``ts`` -> the 9-col effort frame.

    Outer join so a bar present in any source is kept; missing fields stay NaN
    (no data is invented). ``ts`` is bar-open, sorted ascending.
    """
    frames = {
        "cvd": (cvd_df, ["cvd", "cvd_delta"]),
        "oi": (oi_df, ["oi", "oi_value", "oi_delta", "ls_ratio", "taker_ratio"]),
        "funding": (funding_df, ["funding"]),
    }
    merged: pd.DataFrame | None = None
    for df, cols in frames.values():
        part = (df[["ts", *cols]] if df is not None and not df.empty
                else pd.DataFrame(columns=["ts", *cols]))
        merged = part if merged is None else merged.merge(part, on="ts", how="outer")
    merged = merged.sort_values("ts").reset_index(drop=True)
    for c in EFFORT_COLS:
        if c not in merged.columns:
            merged[c] = float("nan")
    merged["ts"] = merged["ts"].astype("int64")
    return merged[EFFORT_COLS]


class EffortStore:
    """Persist the BTC modern-effort feed beside OHLCV, month-partitioned parquet.

    Layout ``<root>/<source>/<symbol>/<tf>/<YYYYMM>.parquet``; keyed + deduped on
    ``ts`` (bar-open epoch-ms). Atomic writes (tmp + os.replace) like ParquetStore.
    """

    def __init__(self, root: str | Path = "data_store", source: str = "effort"):
        self.root = Path(root)
        self.source = source

    def _dir(self, symbol: str, tf: str) -> Path:
        return self.root / self.source / symbol / tf

    @staticmethod
    def _norm(df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame(columns=EFFORT_COLS)
        out = df.copy()
        for c in EFFORT_COLS:
            if c not in out.columns:
                out[c] = float("nan")
        out = out[EFFORT_COLS].dropna(subset=["ts"])
        out["ts"] = out["ts"].astype("int64")
        out = out.drop_duplicates(subset=["ts"], keep="last")
        return out.sort_values("ts", kind="mergesort").reset_index(drop=True)

    def write(self, symbol: str, tf: str, df: pd.DataFrame) -> int:
        norm = self._norm(df)
        if norm.empty:
            return self._count(symbol, tf)
        d = self._dir(symbol, tf)
        d.mkdir(parents=True, exist_ok=True)
        norm["_m"] = norm["ts"].map(_month_key)
        for month, grp in norm.groupby("_m", sort=True):
            part = d / f"{month}.parquet"
            grp = grp.drop(columns="_m")
            if part.exists():
                grp = self._norm(pd.concat([pd.read_parquet(part), grp], ignore_index=True))
            tmp = part.with_name(f".{part.name}.{os.getpid()}.tmp")
            try:
                grp.to_parquet(tmp, index=False)
                os.replace(tmp, part)
            finally:
                if tmp.exists():
                    tmp.unlink()
        return self._count(symbol, tf)

    def _count(self, symbol: str, tf: str) -> int:
        d = self._dir(symbol, tf)
        if not d.exists():
            return 0
        return sum(len(pd.read_parquet(p)) for p in d.glob("*.parquet"))

    def read(self, symbol: str, tf: str, start: int | None = None,
             end: int | None = None) -> pd.DataFrame:
        d = self._dir(symbol, tf)
        if not d.exists():
            return pd.DataFrame(columns=EFFORT_COLS)
        parts = sorted(d.glob("*.parquet"))
        if not parts:
            return pd.DataFrame(columns=EFFORT_COLS)
        out = self._norm(pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True))
        if start is not None:
            out = out[out["ts"] >= start]
        if end is not None:
            out = out[out["ts"] < end]
        return out.reset_index(drop=True)


# --- download plumbing (data.binance.vision zips; injectable for offline tests) --
_BV = "https://data.binance.vision/data"


def binance_vision_agg_url(symbol: str, year: int, month: int,
                           day: int | None = None) -> str:
    """Monthly archive by default; pass ``day`` for the smaller daily archive."""
    if day is not None:
        return (f"{_BV}/spot/daily/aggTrades/{symbol}/"
                f"{symbol}-aggTrades-{year:04d}-{month:02d}-{day:02d}.zip")
    return (f"{_BV}/spot/monthly/aggTrades/{symbol}/"
            f"{symbol}-aggTrades-{year:04d}-{month:02d}.zip")


def binance_vision_oi_url(symbol: str, date_str: str) -> str:
    return (f"{_BV}/futures/um/daily/metrics/{symbol}/"
            f"{symbol}-metrics-{date_str}.zip")


def _unzip_single(blob: bytes) -> str:
    import zipfile
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        if not names:
            return ""
        return z.read(names[0]).decode()


def _http_get_bytes(url: str) -> bytes:  # pragma: no cover - network
    import httpx
    r = httpx.get(url, timeout=120.0, follow_redirects=True)
    r.raise_for_status()
    return r.content


def _http_get_json(url: str):  # pragma: no cover - network
    import httpx
    r = httpx.get(url, timeout=30.0, follow_redirects=True)
    r.raise_for_status()
    return r.json()


_FAPI_FUNDING = "https://fapi.binance.com/fapi/v1/fundingRate"


def fetch_binance_funding_api(symbol: str, start_ms: int, end_ms: int, *,
                              get_json=None) -> list[dict]:
    """Page fapi ``fundingRate`` over [start_ms, end_ms] (1000/call, every 8h)."""
    g = get_json or _http_get_json
    out: list[dict] = []
    cur = start_ms
    while cur < end_ms:
        url = (f"{_FAPI_FUNDING}?symbol={symbol}&startTime={cur}"
               f"&endTime={end_ms}&limit=1000")
        rows = g(url)
        if not rows:
            break
        out.extend(rows)
        last = int(rows[-1]["fundingTime"])
        if len(rows) < 1000 or last <= cur:
            break
        cur = last + 1
    return out


def fetch_binance_vision_agg(symbol, year, month, *, get=None) -> pd.DataFrame:
    """Download + unzip a monthly aggTrades archive -> parsed trades frame."""
    g = get or _http_get_bytes
    return parse_agg_trades(_unzip_single(g(binance_vision_agg_url(symbol, year, month))))


def fetch_binance_vision_oi_day(symbol, date_str, *, get=None) -> pd.DataFrame:
    """Download + unzip a daily futures-metrics archive -> parsed OI frame."""
    g = get or _http_get_bytes
    return parse_oi_metrics(_unzip_single(g(binance_vision_oi_url(symbol, date_str))))


def build_effort(agg_frames: list[pd.DataFrame], oi_df: pd.DataFrame | None,
                 funding_raw: list[dict] | None, interval: str) -> pd.DataFrame:
    """Assemble the effort frame for one interval from raw sources.

    ``agg_frames`` = parsed aggTrades per pair (BTCUSDT [+ BTCFDUSD]); their
    per-bar deltas are combined then cumsum'd to CVD. ``oi_df`` = parsed metrics;
    ``funding_raw`` = fapi rows, forward-filled onto the union bar grid.
    """
    deltas = [agg_trades_bar_delta(f, interval) for f in agg_frames
              if f is not None and not f.empty]
    cvd = bar_delta_to_cvd(combine_bar_deltas(deltas))
    oi = (oi_metrics_bar(oi_df, interval) if oi_df is not None and not oi_df.empty
          else pd.DataFrame(columns=["ts", "oi", "oi_value", "oi_delta",
                                     "ls_ratio", "taker_ratio"]))
    bars = sorted(set(cvd["ts"].tolist()) | set(oi["ts"].tolist()))
    funding = funding_to_bar_grid(parse_binance_funding(funding_raw or []), bars)
    return assemble_effort(cvd, oi, funding)


def read_effort(symbol: str, tf: str, start: int | None = None, end: int | None = None,
                *, root: str | Path = "data_store", source: str = "effort") -> pd.DataFrame:
    """Convenience reader (AUX-FRAME-CONTRACT §3): effort frame [ts, *EFFORT_COLUMNS]
    for (symbol, tf), sorted/deduped on ts. Wraps EffortStore."""
    return EffortStore(root, source).read(symbol, tf, start, end)


def align_effort_to_grid(effort_df: pd.DataFrame, ohlcv_ts) -> pd.DataFrame:
    """Reindex the effort frame onto an OHLCV ``ts`` grid -> 1:1 rows with the grid
    (AUX-FRAME-CONTRACT §3): one row per bar ts (sorted, deduped), NaN where a
    metric/bar is absent — never zero. Deterministic (pure, no I/O/clock, #001).
    """
    grid = (pd.DataFrame({"ts": pd.Series(list(ohlcv_ts), dtype="int64")})
            .drop_duplicates(subset=["ts"]).sort_values("ts").reset_index(drop=True))
    src = effort_df if effort_df is not None and not effort_df.empty else \
        pd.DataFrame(columns=EFFORT_COLS)
    out = grid.merge(src, on="ts", how="left")
    for c in EFFORT_COLS:
        if c not in out.columns:
            out[c] = float("nan")
    return out[EFFORT_COLS].reset_index(drop=True)


# --- streaming daily backfill (bounded RAM: discard raw ticks per day) -------
def effort_accumulator(tf_list) -> dict:
    """State for a streaming backfill: per-tf {bar_ts -> Σ cvd_delta} + per-tf list
    of per-day bar-resampled OI slices. Holds only BAR-level aggregates, never a
    month of ticks — memory stays tiny across a multi-year backfill."""
    return {"delta": {tf: {} for tf in tf_list}, "oi": {tf: [] for tf in tf_list}}


def accumulate_day(acc: dict, agg_frames, oi_df, tf_list) -> None:
    """Fold one day's ticks (all pairs) + OI into the accumulator, then the caller
    discards the raw ticks. One pass buckets the SAME ticks into every tf."""
    for tf in tf_list:
        dacc = acc["delta"][tf]
        for f in agg_frames:
            if f is None or f.empty:
                continue
            bd = agg_trades_bar_delta(f, tf)
            for ts, dv in zip(bd["ts"].tolist(), bd["cvd_delta"].tolist()):
                dacc[int(ts)] = dacc.get(int(ts), 0.0) + float(dv)
        if oi_df is not None and not oi_df.empty:
            acc["oi"][tf].append(_oi_last_in_bar(oi_df, tf))


def finalize_effort(acc: dict, tf: str, funding_raw) -> pd.DataFrame:
    """Build the effort frame for ``tf`` from the accumulator: cumsum CVD across
    the whole range, concat OI bars + cross-bar oi_delta, ffill funding, assemble."""
    items = sorted(acc["delta"][tf].items())
    cvd = bar_delta_to_cvd(pd.DataFrame({
        "ts": [t for t, _ in items], "cvd_delta": [v for _, v in items]}))
    oi_parts = acc["oi"][tf]
    if oi_parts:
        oi_bars = (pd.concat(oi_parts, ignore_index=True)
                   .drop_duplicates(subset=["ts"], keep="last")
                   .sort_values("ts").reset_index(drop=True))
        oi_bars["oi_delta"] = oi_bars["oi"].diff().fillna(0.0)
        oi = oi_bars[["ts", "oi", "oi_value", "oi_delta", "ls_ratio", "taker_ratio"]]
    else:
        oi = pd.DataFrame(columns=["ts", "oi", "oi_value", "oi_delta",
                                   "ls_ratio", "taker_ratio"])
    bars = sorted(set(cvd["ts"].tolist()) | set(oi["ts"].tolist()))
    funding = funding_to_bar_grid(parse_binance_funding(funding_raw or []), bars)
    return assemble_effort(cvd, oi, funding)


# CVD pairs to SUM (BTCFDUSD from 2024 fee migration; see docs/data-btc-volume-caveat.md).
DEFAULT_CVD_PAIRS = ("BTCUSDT", "BTCFDUSD")


def ingest_effort_month(store: EffortStore, symbol: str, year: int, month: int,
                        tf_list=("1h", "1d"), *, pairs=DEFAULT_CVD_PAIRS,
                        get_bytes=None, get_json=None) -> dict:  # pragma: no cover - network
    """Ingest one month of effort for ``symbol`` (CVD from ``pairs``, OI+funding
    from ``symbol``) into ``store`` for each tf. Missing pair/day archives are
    logged and skipped (BTCFDUSD only exists from ~2023). Returns rows-per-tf."""
    import calendar

    agg_frames = []
    for p in pairs:
        try:
            agg_frames.append(fetch_binance_vision_agg(p, year, month, get=get_bytes))
        except Exception as exc:
            log.warning("agg %s %d-%02d skipped: %s", p, year, month, exc)
    ndays = calendar.monthrange(year, month)[1]
    oi_parts = []
    for d in range(1, ndays + 1):
        ds = f"{year:04d}-{month:02d}-{d:02d}"
        try:
            oi_parts.append(fetch_binance_vision_oi_day(symbol, ds, get=get_bytes))
        except Exception as exc:
            log.debug("oi %s skipped: %s", ds, exc)
    oi = pd.concat(oi_parts, ignore_index=True) if oi_parts else None
    start = int(pd.Timestamp(f"{year:04d}-{month:02d}-01", tz="UTC").timestamp() * 1000)
    end = start + ndays * 86_400_000
    try:
        funding = fetch_binance_funding_api(symbol, start, end, get_json=get_json)
    except Exception as exc:
        log.warning("funding %d-%02d skipped: %s", year, month, exc)
        funding = []
    counts = {}
    for tf in tf_list:
        eff = build_effort(agg_frames, oi, funding, tf)
        counts[tf] = store.write(symbol, tf, eff)
        log.info("effort %s %s %d-%02d: %d rows stored", symbol, tf, year, month, counts[tf])
    return counts


def run_daily_backfill(store: EffortStore, symbol: str, start_date: str, end_date: str,
                       tf_list=("1d", "4h"), *, fdusd_from=(2024, 1, 1),
                       get_bytes=None, get_json=None,
                       flush_every: int = 60) -> dict:  # pragma: no cover - network
    """Stream day-by-day daily aggTrades → per-day bar deltas → DISCARD ticks; one
    pass buckets every tf. BTCFDUSD added from ``fdusd_from`` (fee migration). OI
    daily metrics + funding (fetched once) merge on the same grid. Flushes to the
    store every ``flush_every`` days so partial 1d data is usable immediately.
    Bounded RAM (only bar-level aggregates held). Returns rows-per-tf."""
    import datetime as _dt

    acc = effort_accumulator(tf_list)
    start_ms = int(pd.Timestamp(start_date, tz="UTC").timestamp() * 1000)
    end_ms = int((pd.Timestamp(end_date, tz="UTC") + pd.Timedelta(days=1)).timestamp() * 1000)
    try:
        funding = fetch_binance_funding_api(symbol, start_ms, end_ms, get_json=get_json)
    except Exception as exc:
        log.warning("funding fetch failed: %s", exc)
        funding = []
    getb = get_bytes or _http_get_bytes
    fd_start = _dt.date(*fdusd_from)
    d = pd.Timestamp(start_date).date()
    end = pd.Timestamp(end_date).date()
    n = 0
    while d <= end:
        ds = d.isoformat()
        pairs = ["BTCUSDT"] + (["BTCFDUSD"] if d >= fd_start else [])
        aggs = []
        for p in pairs:
            try:
                url = binance_vision_agg_url(p, d.year, d.month, day=d.day)
                aggs.append(parse_agg_trades(_unzip_single(getb(url))))
            except Exception as exc:
                log.debug("agg %s %s skipped: %s", p, ds, exc)
        try:
            oi = fetch_binance_vision_oi_day(symbol, ds, get=get_bytes)
        except Exception as exc:
            log.debug("oi %s skipped: %s", ds, exc)
            oi = None
        accumulate_day(acc, aggs, oi, tf_list)   # raw ticks dropped after this
        n += 1
        if n % flush_every == 0:
            for tf in tf_list:
                store.write(symbol, tf, finalize_effort(acc, tf, funding))
            log.info("backfill %s: %d days done (through %s) | 1d rows=%d",
                     symbol, n, ds, store._count(symbol, tf_list[0]))
        d += _dt.timedelta(days=1)
    for tf in tf_list:
        store.write(symbol, tf, finalize_effort(acc, tf, funding))
    counts = {tf: store._count(symbol, tf) for tf in tf_list}
    log.info("backfill %s DONE: %d days, rows=%s", symbol, n, counts)
    return counts


def main(argv=None) -> int:  # pragma: no cover - CLI glue
    """CLI: backfill BTC modern-effort (CVD+OI+funding) into the EffortStore.

    Example: ``python -m hlbot.data.binance_effort --from 2024-01 --to 2024-03``
    """
    import argparse

    p = argparse.ArgumentParser(description="Ingest BTC modern-effort feed (all free)")
    p.add_argument("--root", default="data_store")
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--from", dest="frm", required=True, help="YYYY-MM (inclusive)")
    p.add_argument("--to", dest="to", required=True, help="YYYY-MM (inclusive)")
    p.add_argument("--tfs", default="1h,1d")
    p.add_argument("--pairs", default=",".join(DEFAULT_CVD_PAIRS))
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    fy, fm = (int(x) for x in args.frm.split("-"))
    ty, tm = (int(x) for x in args.to.split("-"))
    tfs = [t.strip() for t in args.tfs.split(",") if t.strip()]
    pairs = tuple(x.strip() for x in args.pairs.split(",") if x.strip())
    store = EffortStore(args.root)
    y, m = fy, fm
    while (y, m) <= (ty, tm):
        counts = ingest_effort_month(store, args.symbol, y, m, tfs, pairs=pairs)
        print(f"{y:04d}-{m:02d}: {counts}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
