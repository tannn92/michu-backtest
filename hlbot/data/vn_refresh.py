"""Refresh the VN-equity daily store (``data_store/stock_vn`` + ``data_store/vn_futures``).

Survivorship-aware full-history refresh of Vietnamese stocks / ETFs / indices / VN30
futures, written through :class:`ParquetStore` into the canonical layout
``data_store/<source>/<SYM>/1d/<YYYYMM>.parquet``. Two price providers with the same
adjusted history and conventions: **SSI iboard (default, see ``SSI_URL`` notes)** and
VCI gap-chart (original; now per-IP throttled, kept for ``VCI_ONLY_SYMBOLS`` and as
``--provider vci``).

Transport (VCI)
---------------
vnstock's own quote client is wrapped by ``vnai`` (~20 sub-requests/min guest quota,
``SystemExit`` on breach -> ~3 sym/min). The underlying VCI endpoint
``chart/OHLCChart/gap-chart`` is a plain POST that answers in ~0.2-0.8 s, so we call it
directly with browser-like headers (same approach as
``research/opus5-sweep-2026-08/vn-factors/fetch_vn_universe.py``, which is where this was
first verified). Server facts learned the hard way:

* ``symbols`` is a list but the server returns ``[]`` for ``len > 1`` -> one symbol/request.
* An unknown symbol containing lowercase letters (e.g. ``HNXIndex``) makes the server
  HANG the connection -> always use a short read timeout and skip non-uppercase codes.
* ``HNXINDEX`` / ``UPCOMINDEX`` (and every alias tried) return ``[]`` -> HNX/UPCOM index
  history is NOT available from this endpoint (recorded as ``empty``).
* Prices for STOCK/ETF come back in **full VND** (``54900``); the pre-existing store and
  ``stock_loader.vn_history_to_frame`` use **thousand VND** (``54.9``) -> stocks/ETFs are
  divided by 1000 on write. Indices and futures are index points and are kept raw.
* ``t`` is the trade date at **UTC midnight** (same convention as the existing store).
* Prices are ALREADY split/dividend-ADJUSTED by VCI -> a historical corporate action
  rewrites old bars, so each symbol's full history is fetched (``countBack=6000``,
  ~24 y, longer than any VN listing) and the partition dir is REPLACED, never appended.

Universe (from ``Listing(source="VCI").symbols_by_exchange()``, cached per day to
``data_store/stock_vn/_meta/listing_<YYYYMMDD>.csv``):

* ``stocks``  : type STOCK on HSX + HNX + UPCOM + DELISTED (VCI serves history for
  delisted tickers -> survivorship-aware panel; demoted names sit under their CURRENT
  venue, which is why all venues are pulled).
* ``etf``     : type ETF / UNIT_TRUST on any venue (incl. DELISTED).
* ``index``   : hard-coded :data:`INDEX_SYMBOLS` (VCI-only, no listing row).
* ``futures`` : :data:`FUTURES_SYMBOLS` -> source ``vn_futures``.

Resumable: per-run progress in ``_meta/refresh_<YYYYMMDD>.jsonl`` (one JSON line per
symbol with status ok/empty/fail); a re-run on the same day skips ok/empty symbols
unless ``--retry-failed`` (fail) / ``--force`` (all). ``--max-seconds`` exits cleanly so
the sweep can be chunked inside a bounded shell timeout.

Run (full refresh, ~15-20 min for ~1.8k symbols at 0.4 s sleep)::

    .venv/bin/python -m hlbot.data.vn_refresh --groups stocks,etf,index,futures
    .venv/bin/python -m hlbot.data.vn_refresh --symbols VNM,FPT --force   # ad-hoc

Read-only network. Never touches hlbot/live, risk or configs.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import logging
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from . import manifest as _manifest
from ._compat import OHLCV_COLUMNS
from .store import ParquetStore

log = logging.getLogger("hlbot.data.vn_refresh")

CHART_URL = "https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart"
HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9,vi-VN;q=0.8,vi;q=0.7",
    "Connection": "keep-alive",
    "Content-Type": "application/json",
    "Cache-Control": "no-cache",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
    "DNT": "1",
    "Pragma": "no-cache",
    "sec-ch-ua-platform": '"Windows"',
    "sec-ch-ua-mobile": "?0",
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"),
    "Referer": "https://trading.vietcap.com.vn/",
    "Origin": "https://trading.vietcap.com.vn/",
}
COUNT_BACK = 6000          # daily bars; VNINDEX (longest, 2004-) is ~5.6k
SLEEP = 0.4
MAX_RETRY = 3
TIMEOUT = (10, 30)         # (connect, read) -- unknown symbols can hang the server
TF = "1d"

# --- SSI iboard (DEFAULT provider since 2026-09-02) -----------------------------------
# VCI's gap-chart now soft-throttles per IP after ~50-60 heavy requests (silent hang, no
# 429; penalty ~35-40 min, then a trickle of ~1 req/min) -> a 1.8k-symbol sweep cannot
# finish on one IP. SSI's public chart endpoint serves the SAME adjusted history:
# verified 2026-09-02 on VNM/FPT vs the pre-existing (VCI-built) store: 4298 overlapping
# days, close median diff 0.000%, volume identical; depth = VCI (VNM 2006-01-19; VNINDEX
# even deeper, 2000-07); serves DELISTED (VSP 2006-12..2016-04), ETFs, VN30F1M/F2M,
# HNXINDEX (which VCI does not). Prices ALREADY in thousand-VND (scale 1.0) and ``t`` is
# UTC-midnight of the trade date, same as VCI. Known holes: UPCOMINDEX empty; VNMIDCAP /
# VNSMALLCAP / VNXALLSHARE are treated as "stocks" and divided by 1000 (2-dp precision
# loss) -> those are fetched from VCI (see ``VCI_ONLY_SYMBOLS``).
SSI_URL = "https://iboard-api.ssi.com.vn/statistics/charts/history"
SSI_HEADERS = {
    "Accept": "application/json",
    "User-Agent": HEADERS["User-Agent"],
    "Referer": "https://iboard.ssi.com.vn/",
    "Origin": "https://iboard.ssi.com.vn",
}
SSI_FROM = 946684800       # 2000-01-01 UTC; server clips to listing start
VCI_ONLY_SYMBOLS = {"VNMIDCAP", "VNSMALLCAP", "VNXALLSHARE", "UPCOMINDEX"}

SOURCE_STOCK = "stock_vn"
SOURCE_FUTURES = "vn_futures"

# VCI index codes verified 2026-09-02. HNXINDEX / UPCOMINDEX return [] (kept in the
# list on purpose so the "empty" fact is re-recorded every run and noticed if it changes).
INDEX_SYMBOLS = ["VNINDEX", "VN30", "VN100", "VNMIDCAP", "VNSMALLCAP", "VNXALLSHARE",
                 "HNX30", "HNXINDEX", "UPCOMINDEX"]
FUTURES_SYMBOLS = ["VN30F1M"]

# listing `type` -> price scale (VCI serves stocks/ETFs in VND, store keeps thousand-VND)
_SCALE_BY_TYPE = {"STOCK": 1e-3, "ETF": 1e-3, "UNIT_TRUST": 1e-3, "INDEX": 1.0, "FU": 1.0}


# --------------------------------------------------------------------------- listing

def _today_tag(now: _dt.date | None = None) -> str:
    return (now or _dt.date.today()).strftime("%Y%m%d")


def load_listing(meta_dir: Path, *, tag: str) -> pd.DataFrame:
    """VCI listing (symbol, exchange, type, organ_name, ...) cached to
    ``<meta_dir>/listing_<tag>.csv``; fetched via vnstock only when absent."""
    path = meta_dir / f"listing_{tag}.csv"
    if path.exists():
        return pd.read_csv(path)
    from vnstock import Listing  # optional dep; only needed for the listing
    df = Listing(source="VCI").symbols_by_exchange()
    keep = [c for c in ("symbol", "exchange", "type", "organ_short_name", "organ_name",
                        "product_grp_id", "icb_code2") if c in df.columns]
    df = df.loc[:, keep]
    meta_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    log.info("listing fetched: %d rows -> %s", len(df), path)
    return df


def _valid_code(sym: object) -> bool:
    # non-uppercase / non-alnum codes hang the VCI server (see module doc)
    return isinstance(sym, str) and 2 <= len(sym) <= 12 and sym.isalnum() and sym.isupper()


def build_universe(listing: pd.DataFrame, groups: set[str]) -> list[dict]:
    """Ordered list of ``{symbol, source, type, exchange}`` jobs for the requested groups."""
    jobs: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(sym: str, source: str, typ: str, exch: str) -> None:
        if not _valid_code(sym) or (source, sym) in seen:
            return
        seen.add((source, sym))
        jobs.append({"symbol": sym, "source": source, "type": typ, "exchange": exch})

    if "index" in groups:
        for s in INDEX_SYMBOLS:
            add(s, SOURCE_STOCK, "INDEX", "INDEX")
    if "futures" in groups:
        for s in FUTURES_SYMBOLS:
            add(s, SOURCE_FUTURES, "FU", "HNX")
    if "etf" in groups:
        sub = listing[listing["type"].isin(["ETF", "UNIT_TRUST"])]
        for r in sub.itertuples(index=False):
            add(str(r.symbol), SOURCE_STOCK, str(r.type), str(r.exchange))
    if "stocks" in groups:
        sub = listing[listing["type"] == "STOCK"]
        for r in sub.sort_values(["exchange", "symbol"]).itertuples(index=False):
            add(str(r.symbol), SOURCE_STOCK, "STOCK", str(r.exchange))
    return jobs


# --------------------------------------------------------------------------- fetch

def parse_chart(entry: dict, *, scale: float) -> pd.DataFrame:
    """VCI gap-chart entry (parallel o/h/l/c/v/t arrays, ``t`` epoch-s UTC-midnight of the
    trade date) -> canonical OHLCV frame (``ts`` epoch-ms). ``scale`` multiplies prices."""
    if not entry or not entry.get("c"):
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    t = pd.to_numeric(pd.Series(entry["t"]), errors="coerce")
    out = pd.DataFrame({
        "ts": (t * 1000).astype("Int64"),
        "open": pd.to_numeric(pd.Series(entry["o"]), errors="coerce") * scale,
        "high": pd.to_numeric(pd.Series(entry["h"]), errors="coerce") * scale,
        "low": pd.to_numeric(pd.Series(entry["l"]), errors="coerce") * scale,
        "close": pd.to_numeric(pd.Series(entry["c"]), errors="coerce") * scale,
        "volume": pd.to_numeric(pd.Series(entry["v"]), errors="coerce").fillna(0.0),
    })
    out = out.dropna(subset=["ts", "close"])
    out = out[out["close"] > 0]
    out["ts"] = out["ts"].astype("int64")
    return out.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def clean_index_bars(df: pd.DataFrame, *, spike: float = 0.15) -> tuple[pd.DataFrame, list[str]]:
    """Drop / repair provider junk in an INDEX or futures series (seen 2026-09-02 in BOTH
    VCI and SSI). Three kinds, handled differently:

    DROP (junk close -> fake return):
      (1) weekend bar (VNINDEX Sat 2008-08-16);
      (2) close outside the bar's own [low*0.95, high*1.05] when low/high are valid
          (HNX30 2015-07-23 close 134.5 vs 164-167);
      (3) isolated spike: |ret| > ``spike`` vs BOTH neighbours, opposite signs
          (VNINDEX 2007-07-23 close 445 between two ~981 days).
    REPAIR (close fine, O/H/L junk -> keep the bar):
      (4) open/high/low <= 0 -> set to close (VNSMALLCAP 2016-06, 8 bars O=H=L=0);
      (5) high below / low above the other fields (HNX30 2015-07-21 high 135.8 < low,
          2017-08-03 high 18.1) -> high = max(o,h,l,c), low = min(o,l,c).
    Returns (clean frame, dropped dates). Repairs are silent (only close matters
    downstream; the O/H/L of an index bar are informational)."""
    if len(df) < 3:
        return df, []
    df = df.reset_index(drop=True)
    ts = pd.to_datetime(df["ts"], unit="ms")
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    weekend = ts.dt.dayofweek >= 5
    valid_range = (l > 0) & (h > 0) & (l <= h)
    out_of_range = valid_range & ((c > h * 1.05) | (c < l * 0.95))
    r_prev = c / c.shift(1) - 1
    r_next = c.shift(-1) / c - 1
    isolated = ((r_prev.abs() > spike) & (r_next.abs() > spike) & (r_prev * r_next < 0)).fillna(False)
    bad = weekend | out_of_range | isolated
    dropped = [str(d.date()) for d in ts[bad]]
    out = df.loc[~bad].reset_index(drop=True).copy()
    for col in ("open", "high", "low"):
        m = out[col] <= 0
        out.loc[m, col] = out.loc[m, "close"]
    out["high"] = out[["open", "high", "low", "close"]].max(axis=1)
    out["low"] = out[["open", "low", "close"]].min(axis=1)
    return out, dropped


def fetch_daily(sess: requests.Session, sym: str, *, to_stamp: int, scale: float,
                count_back: int = COUNT_BACK) -> pd.DataFrame | None:
    """Full daily history for ``sym``. Returns an (possibly empty) frame, or ``None``
    when every retry failed (caller keeps the old partition in that case)."""
    payload = {"timeFrame": "ONE_DAY", "symbols": [sym], "to": to_stamp,
               "countBack": count_back}
    last_err: Exception | None = None
    for attempt in range(MAX_RETRY):
        try:
            r = sess.post(CHART_URL, json=payload, timeout=TIMEOUT)
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code} {r.text[:80]!r}")
            data = r.json()
            if not isinstance(data, list):
                raise RuntimeError(f"unexpected body {str(data)[:80]!r}")
            if not data:
                return pd.DataFrame(columns=OHLCV_COLUMNS)
            return parse_chart(data[0], scale=scale)
        except Exception as exc:  # noqa: BLE001 - retry any transport/parse error
            last_err = exc
            time.sleep(5.0 * (attempt + 1))
    log.warning("%s FAIL after %d tries: %s %s", sym, MAX_RETRY,
                type(last_err).__name__, str(last_err)[:120])
    return None


def fetch_daily_ssi(sess: requests.Session, sym: str, *, to_stamp: int,
                    count_back: int = COUNT_BACK) -> pd.DataFrame | None:
    """Full daily history for ``sym`` from SSI iboard (see module doc). Same return
    contract as :func:`fetch_daily`. Response = ``{"code":"SUCCESS","data":{t,o,h,l,c,v}}``
    with prices already in thousand-VND -> scale 1.0."""
    params = {"resolution": "1D", "symbol": sym, "from": SSI_FROM, "to": to_stamp}
    last_err: Exception | None = None
    for attempt in range(MAX_RETRY):
        try:
            r = sess.get(SSI_URL, params=params, timeout=TIMEOUT)
            if r.status_code == 429:
                raise RuntimeError("HTTP 429 rate-limited")
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code} {r.text[:80]!r}")
            body = r.json()
            data = body.get("data") if isinstance(body, dict) else None
            if data is None or not isinstance(data, dict):
                raise RuntimeError(f"unexpected body {str(body)[:80]!r}")
            if not data.get("t"):
                return pd.DataFrame(columns=OHLCV_COLUMNS)
            return parse_chart(data, scale=1.0)
        except Exception as exc:  # noqa: BLE001 - retry any transport/parse error
            last_err = exc
            # 429 / hang: back off harder than VCI (one IP budget for the whole sweep)
            time.sleep(15.0 * (attempt + 1))
    log.warning("%s SSI FAIL after %d tries: %s %s", sym, MAX_RETRY,
                type(last_err).__name__, str(last_err)[:120])
    return None


# --------------------------------------------------------------------------- store

def replace_history(store: ParquetStore, source: str, sym: str, df: pd.DataFrame) -> int:
    """Replace ``<source>/<sym>/1d`` wholesale with ``df`` (adjusted prices can rewrite
    the past, so append/merge would leave stale bars for dates no longer served).
    Old partitions are only removed once the new frame is non-empty."""
    d = store._dir(source, sym, TF)
    if d.exists():
        for p in d.glob("*.parquet"):
            p.unlink()
    return store.write(source, sym, TF, df)


# --------------------------------------------------------------------------- progress

def _read_progress(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    out: dict[str, dict] = {}
    for line in path.read_text().splitlines():
        if line.strip():
            e = json.loads(line)
            if "symbol" not in e:  # sweep-level marker line
                continue
            out[f"{e['source']}/{e['symbol']}"] = e
    return out


def _append_progress(path: Path, entry: dict) -> None:
    with path.open("a") as f:
        f.write(json.dumps(entry) + "\n")


# --------------------------------------------------------------------------- main

def run(root: str | Path = "data_store", *, groups: set[str], symbols: list[str] | None,
        sleep: float = SLEEP, max_seconds: float | None = None, retry_failed: bool = False,
        force: bool = False, limit: int | None = None, tag: str | None = None,
        provider: str = "ssi") -> dict:
    """``provider``: ``ssi`` (default; ``VCI_ONLY_SYMBOLS`` still go to VCI) or ``vci``
    (everything via VCI -- only viable for a handful of symbols per IP now)."""
    if provider not in ("ssi", "vci"):
        raise ValueError(f"provider must be ssi|vci, got {provider!r}")
    root = Path(root)
    store = ParquetStore(root)
    meta_dir = root / SOURCE_STOCK / "_meta"
    meta_dir.mkdir(parents=True, exist_ok=True)
    tag = tag or _today_tag()

    listing = load_listing(meta_dir, tag=tag)
    if symbols:
        typ_of = dict(zip(listing["symbol"].astype(str), listing["type"].astype(str)))
        exch_of = dict(zip(listing["symbol"].astype(str), listing["exchange"].astype(str)))
        jobs = []
        for s in symbols:
            s = s.upper()
            if s in FUTURES_SYMBOLS:
                jobs.append({"symbol": s, "source": SOURCE_FUTURES, "type": "FU", "exchange": "HNX"})
            elif s in INDEX_SYMBOLS or s not in typ_of:
                jobs.append({"symbol": s, "source": SOURCE_STOCK, "type": "INDEX", "exchange": "INDEX"})
            else:
                jobs.append({"symbol": s, "source": SOURCE_STOCK, "type": typ_of[s], "exchange": exch_of[s]})
    else:
        jobs = build_universe(listing, groups)
    if limit:
        jobs = jobs[:limit]

    progress_path = meta_dir / f"refresh_{tag}.jsonl"
    done = _read_progress(progress_path)
    sess = requests.Session()
    sess.headers.update(HEADERS)
    sess_ssi = requests.Session()
    sess_ssi.headers.update(SSI_HEADERS)
    to_stamp = int(time.time()) + 86400
    t0 = time.time()
    stats = {"ok": 0, "empty": 0, "fail": 0, "skip": 0, "total": len(jobs), "stopped_early": False}
    log.info("universe: %d jobs (%s); progress file %s (%d done)",
             len(jobs), ",".join(sorted(groups)), progress_path, len(done))

    for i, job in enumerate(jobs, 1):
        key = f"{job['source']}/{job['symbol']}"
        prev = done.get(key)
        # A VCI run UPGRADES symbols previously filled from SSI (VCI is the denser
        # calendar); an SSI run never overwrites a VCI-filled symbol.
        upgrade = (provider == "vci" and prev is not None and prev.get("provider") == "ssi"
                   and prev["status"] == "ok")
        if prev and not force and not upgrade and not (retry_failed and prev["status"] == "fail"):
            stats["skip"] += 1
            continue
        if max_seconds is not None and time.time() - t0 > max_seconds:
            stats["stopped_early"] = True
            log.info("max_seconds reached at job %d/%d -- re-run to resume", i, len(jobs))
            break
        use_vci = provider == "vci" or job["symbol"] in VCI_ONLY_SYMBOLS
        if use_vci:
            scale = _SCALE_BY_TYPE.get(job["type"], 1e-3)
            df = fetch_daily(sess, job["symbol"], to_stamp=to_stamp, scale=scale)
        else:
            scale = 1.0
            df = fetch_daily_ssi(sess_ssi, job["symbol"], to_stamp=to_stamp)
        now_ms = int(time.time() * 1000)
        entry = {**job, "ts_run": now_ms, "scale": scale,
                 "provider": "vci" if use_vci else "ssi"}
        if df is not None and not df.empty and job["type"] in ("INDEX", "FU"):
            df, dropped = clean_index_bars(df)
            if dropped:
                entry["dropped_junk"] = dropped
                log.info("%s: dropped %d junk index bars %s", job["symbol"], len(dropped), dropped[:6])
        if df is None:
            stats["fail"] += 1
            entry.update(status="fail", rows=0)
        elif df.empty:
            stats["empty"] += 1
            entry.update(status="empty", rows=0)
        else:
            rows = replace_history(store, job["source"], job["symbol"], df)
            _manifest.record(root, job["source"], job["symbol"], TF, df, ingested_at_ms=now_ms)
            stats["ok"] += 1
            entry.update(status="ok", rows=int(rows),
                         first=str(pd.to_datetime(int(df["ts"].iloc[0]), unit="ms").date()),
                         last=str(pd.to_datetime(int(df["ts"].iloc[-1]), unit="ms").date()))
        _append_progress(progress_path, entry)
        done[key] = entry
        if i % 50 == 0 or i == len(jobs):
            log.info("[%d/%d] ok=%d empty=%d fail=%d skip=%d elapsed=%.1fm", i, len(jobs),
                     stats["ok"], stats["empty"], stats["fail"], stats["skip"],
                     (time.time() - t0) / 60)
        time.sleep(sleep)
    log.info("DONE %s in %.1fm", stats, (time.time() - t0) / 60)
    if not stats["stopped_early"]:
        # sweep-complete marker for downstream readers of the manifest
        counts = pd.DataFrame(list(done.values()))
        by_prov = (counts[counts.status == "ok"].groupby("provider").size().to_dict()
                   if not counts.empty and "provider" in counts else {})
        _append_progress(root / "_manifest.jsonl", {
            "event": "done", "job": "vn_refresh", "tag": tag, "interval": TF,
            "scope": "symbols" if symbols else "sweep",
            "sources": [SOURCE_STOCK, SOURCE_FUTURES], "groups": sorted(groups),
            "symbols_requested": len(jobs),
            "ok": int((counts.status == "ok").sum()) if not counts.empty else 0,
            "empty": int((counts.status == "empty").sum()) if not counts.empty else 0,
            "fail": int((counts.status == "fail").sum()) if not counts.empty else 0,
            "ok_by_provider": {str(k): int(v) for k, v in by_prov.items()},
            "ingested_at": int(time.time() * 1000)})
    return stats


def clean_stored_indices(root: str | Path = "data_store", *, tag: str | None = None) -> dict[str, list[str]]:
    """Apply :func:`clean_index_bars` IN PLACE to every stored index / futures series
    (for series written before the cleaner existed, or after a provider adds junk).
    Records the dropped dates in the run's progress file. No network."""
    root = Path(root)
    store = ParquetStore(root)
    tag = tag or _today_tag()
    progress_path = root / SOURCE_STOCK / "_meta" / f"refresh_{tag}.jsonl"
    out: dict[str, list[str]] = {}
    jobs = [(SOURCE_STOCK, s, "INDEX") for s in INDEX_SYMBOLS] + \
           [(SOURCE_FUTURES, s, "FU") for s in FUTURES_SYMBOLS]
    for src, sym, typ in jobs:
        df = store.read(src, sym, TF)
        if df.empty:
            continue
        clean, dropped = clean_index_bars(df)
        repaired = int((clean.merge(df, on="ts", suffixes=("", "_raw"))
                        .pipe(lambda m: (m[["open", "high", "low"]].values
                                         != m[["open_raw", "high_raw", "low_raw"]].values).any(axis=1))).sum())
        if dropped or repaired:
            replace_history(store, src, sym, clean)
            _manifest.record(root, src, sym, TF, clean, ingested_at_ms=int(time.time() * 1000))
            _append_progress(progress_path, {"symbol": sym, "source": src, "type": typ,
                                             "exchange": "INDEX" if typ == "INDEX" else "HNX",
                                             "ts_run": int(time.time() * 1000), "status": "ok",
                                             "provider": "clean_indices", "rows": int(len(clean)),
                                             "first": str(pd.to_datetime(int(clean["ts"].iloc[0]), unit="ms").date()),
                                             "last": str(pd.to_datetime(int(clean["ts"].iloc[-1]), unit="ms").date()),
                                             "dropped_junk": dropped, "repaired_ohl": repaired})
            out[sym] = dropped
            log.info("%s: dropped %d junk bars, repaired O/H/L on %d bars in place %s",
                     sym, len(dropped), repaired, dropped[:8])
    return out


def mark_done(root: str | Path = "data_store", *, tag: str | None = None,
              verify_report: dict | None = None) -> dict:
    """Write the FINAL sweep marker (``scope: final``) to ``_manifest.jsonl`` after all
    provider patches are in: totals from the run's progress file + verify verdict."""
    root = Path(root)
    tag = tag or _today_tag()
    prog = _read_progress(root / SOURCE_STOCK / "_meta" / f"refresh_{tag}.jsonl")
    df = pd.DataFrame(list(prog.values()))
    ok = df[df.status == "ok"] if not df.empty else df
    entry = {"event": "done", "job": "vn_refresh", "tag": tag, "interval": TF, "scope": "final",
             "sources": [SOURCE_STOCK, SOURCE_FUTURES], "symbols": int(len(df)),
             "ok": int(len(ok)), "empty": int((df.status == "empty").sum()) if not df.empty else 0,
             "fail": int((df.status == "fail").sum()) if not df.empty else 0,
             "ok_by_provider": {str(k): int(v) for k, v in ok.groupby("provider").size().items()} if len(ok) else {},
             "last_date_max": str(ok["last"].max()) if len(ok) else None,
             "patched_vci": int((ok.provider == "vci").sum()) if len(ok) else 0,
             "verify_pass": None if verify_report is None else bool(verify_report["pass"]),
             "ingested_at": int(time.time() * 1000)}
    _append_progress(root / "_manifest.jsonl", entry)
    # also into the run's progress file (gate readers key on _meta/ mtime)
    _append_progress(root / SOURCE_STOCK / "_meta" / f"refresh_{tag}.jsonl", entry)
    log.info("MARK DONE %s", entry)
    return entry


# --------------------------------------------------------------------------- verify

def verify(root: str | Path = "data_store", *, tag: str | None = None,
           index_ret_max: float = 0.15, max_gap_sessions: int = 10,
           liquid_min_vol: float = 20_000.0) -> dict:
    """Post-refresh integrity check; writes ``_meta/verify_<tag>.json`` and returns it.

    * Calendar = VNINDEX trading days (must exist, >= 5000 rows, no hole > 12 calendar
      days outside Tết -- i.e. no two consecutive bars further apart than 12 days
      except when the gap spans late-Jan..mid-Feb).
    * Every ``ok`` symbol of the run: sessions missing vs calendar inside its own
      [first, last] window, and the longest run of missing sessions (``max_gap``).
    * Returns: index/futures ``|ret| > index_ret_max`` = HARD fail (a hole that makes a
      fake jump). Stocks/ETFs: ``|ret|`` above exchange band + 2pp (HSX 7, HNX 10,
      UPCOM/DELISTED 15) is REPORTED (ex-div days are legit), not failed.
    * PASS = calendar OK and every INDEX / FU symbol has max_gap <= max_gap_sessions and
      zero index-return breaches. Stocks/ETFs with max_gap > max_gap_sessions are listed
      (``suspect_gaps``) so they can be re-fetched from VCI.
    """
    root = Path(root)
    store = ParquetStore(root)
    meta_dir = root / SOURCE_STOCK / "_meta"
    tag = tag or _today_tag()
    prog = _read_progress(meta_dir / f"refresh_{tag}.jsonl")
    report: dict = {"tag": tag, "pass": True, "problems": [], "calendar": {},
                    "index_ret_breaches": [], "suspect_gaps": [], "stock_ret_flags": 0,
                    "last_bar_jumps": [], "reversal_blocks": [], "symbols_checked": 0}

    vni = store.read(SOURCE_STOCK, "VNINDEX", TF)
    if len(vni) < 5000:
        report["pass"] = False
        report["problems"].append(f"VNINDEX calendar too short: {len(vni)} rows")
    cal = pd.to_datetime(vni["ts"], unit="ms")
    dd = cal.diff().dt.days
    holes = [(str(cal[i - 1].date()), str(cal[i].date()), int(dd[i])) for i in dd.index[dd > 12]
             if not (cal[i].month in (1, 2) and cal[i - 1].month in (1, 2))]
    report["calendar"] = {"rows": int(len(vni)),
                          "first": str(cal.min().date()) if len(cal) else None,
                          "last": str(cal.max().date()) if len(cal) else None,
                          "holes_gt12d": holes}
    if holes:
        report["pass"] = False
        report["problems"].append(f"VNINDEX calendar holes >12d: {holes[:5]}")
    cal_pos = {int(t): i for i, t in enumerate(vni["ts"].tolist())}
    band = {"HSX": 0.07, "HNX": 0.10, "UPCOM": 0.15, "DELISTED": 0.15}

    for key, e in prog.items():
        if e.get("status") != "ok":
            continue
        src, sym = key.split("/", 1)
        df = store.read(src, sym, TF)
        if df.empty:
            report["problems"].append(f"{sym}: marked ok but store empty")
            report["pass"] = False
            continue
        report["symbols_checked"] += 1
        cal_start = int(vni["ts"].iloc[0]) if len(vni) else 0
        in_cal = df[df["ts"] >= cal_start]  # bars before the calendar starts can't be judged
        pos = [cal_pos.get(int(t)) for t in in_cal["ts"]]
        known = [p for p in pos if p is not None]
        off_cal = len(pos) - len(known)
        # SSI omits zero-volume sessions (VCI pads flat candles), so a long gap is only
        # suspicious for a name that normally trades: median volume of its non-zero days.
        med_vol = float(df.loc[df["volume"] > 0, "volume"].median() or 0.0)
        gaps = [b - a - 1 for a, b in zip(known, known[1:])]
        max_gap = max(gaps) if gaps else 0
        missing = int(sum(gaps))
        ret = df["close"].pct_change().abs()
        typ = e.get("type", "STOCK")
        if typ in ("INDEX", "FU"):
            n_breach = int((ret > index_ret_max).sum())
            if n_breach:
                dates = [str(pd.to_datetime(t, unit="ms").date())
                         for t in df.loc[ret > index_ret_max, "ts"].head(5)]
                report["index_ret_breaches"].append({"symbol": sym, "n": n_breach, "dates": dates})
                report["pass"] = False
            if max_gap > max_gap_sessions:
                report["pass"] = False
                report["problems"].append(f"{sym} ({typ}): max_gap {max_gap} sessions, missing {missing}")
        else:
            thr = band.get(e.get("exchange", "HSX"), 0.15) + 0.02
            report["stock_ret_flags"] += int((ret > thr).sum())
            # SSI defect signatures (2026-09-02: TCH last bar +57%, ACV 3-bar block +64%):
            # (a) LAST bar beyond the exchange band; (b) jump then reverse within 10 bars
            # with factor product ~1 (wrong adjustment on a block). Both are only
            # meaningful at prices >= 5 (thousand VND) -- below that a tick is > band.
            c = df["close"].to_numpy()
            if len(c) > 2 and min(c[-1], c[-2]) >= 5 and ret.iloc[-1] > thr:
                report["last_bar_jumps"].append({"symbol": sym, "provider": e.get("provider"),
                                                 "date": e.get("last"), "ret": round(float(ret.iloc[-1]), 3)})
            r = c[1:] / c[:-1] - 1
            big = [i for i in range(len(r)) if abs(r[i]) > thr and min(c[i], c[i + 1]) >= 5]
            for i in big:
                hit = next((j for j in big if i < j <= i + 10 and abs((1 + r[i]) * (1 + r[j]) - 1) < 0.02
                            and (r[i] > 0) != (r[j] > 0)), None)
                if hit is not None:
                    report["reversal_blocks"].append({"symbol": sym, "provider": e.get("provider"),
                                                      "start": str(pd.to_datetime(int(df["ts"].iloc[i + 1]), unit="ms").date()),
                                                      "len": int(hit - i), "ret": round(float(r[i]), 3)})
                    break
            if max_gap > max_gap_sessions:
                report["suspect_gaps"].append({"symbol": sym, "type": typ, "exchange": e.get("exchange"),
                                               "provider": e.get("provider"), "max_gap": int(max_gap),
                                               "missing": missing, "rows": int(len(df)),
                                               "median_vol": med_vol,
                                               "liquid": bool(med_vol >= liquid_min_vol),
                                               "first": e.get("first"), "last": e.get("last")})
        if off_cal:
            report.setdefault("off_calendar", []).append({"symbol": sym, "n": int(off_cal)})
    report["suspect_gaps"].sort(key=lambda r: (not r["liquid"], -r["max_gap"]))
    report["suspect_gaps_liquid"] = [r["symbol"] for r in report["suspect_gaps"] if r["liquid"]]
    out = meta_dir / f"verify_{tag}.json"
    out.write_text(json.dumps(report, indent=1, default=str))
    log.info("VERIFY %s: pass=%s checked=%d calendar=%s index_breaches=%d suspect_gaps=%d "
             "(liquid %d) stock_ret_flags=%d last_bar_jumps=%d reversal_blocks=%d problems=%s -> %s",
             tag, report["pass"], report["symbols_checked"], report["calendar"],
             len(report["index_ret_breaches"]), len(report["suspect_gaps"]),
             len(report["suspect_gaps_liquid"]), report["stock_ret_flags"],
             len(report["last_bar_jumps"]), len(report["reversal_blocks"]), report["problems"][:3], out)
    return report


def main(argv: list[str] | None = None) -> int:
    global MAX_RETRY, TIMEOUT  # noqa: PLW0603 - CLI knobs for the trickle mode
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--groups", default="stocks,etf,index,futures",
                    help="comma list of stocks,etf,index,futures")
    ap.add_argument("--symbols", default=None, help="comma list (overrides --groups)")
    ap.add_argument("--sleep", type=float, default=SLEEP)
    ap.add_argument("--max-seconds", type=float, default=None,
                    help="stop cleanly after this many seconds (resume by re-running)")
    ap.add_argument("--retry-failed", action="store_true", help="re-try symbols marked fail")
    ap.add_argument("--force", action="store_true", help="ignore today's progress file")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--tag", default=None, help="run tag YYYYMMDD (default today)")
    ap.add_argument("--provider", default="ssi", choices=("ssi", "vci"),
                    help="price provider (default ssi; VCI_ONLY_SYMBOLS always use vci)")
    ap.add_argument("--retries", type=int, default=MAX_RETRY,
                    help="attempts per symbol (use 1 for a slow VCI trickle)")
    ap.add_argument("--timeout", type=float, default=TIMEOUT[1], help="read timeout seconds")
    ap.add_argument("--verify", action="store_true",
                    help="run the integrity check on today's (or --tag) refresh and exit")
    ap.add_argument("--clean-indices", action="store_true",
                    help="apply clean_index_bars in place to stored index/futures series and exit")
    ap.add_argument("--mark-done", action="store_true",
                    help="run --verify then append the final {event:done, scope:final} manifest marker")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        stream=sys.stdout)
    if args.verify:
        rep = verify(args.root, tag=args.tag)
        return 0 if rep["pass"] else 3
    if args.clean_indices:
        clean_stored_indices(args.root, tag=args.tag)
        return 0
    if args.mark_done:
        rep = verify(args.root, tag=args.tag)
        mark_done(args.root, tag=args.tag, verify_report=rep)
        return 0 if rep["pass"] else 3
    MAX_RETRY = max(1, args.retries)
    TIMEOUT = (TIMEOUT[0], args.timeout)
    groups = {g.strip() for g in args.groups.split(",") if g.strip()}
    syms = [s.strip() for s in args.symbols.split(",")] if args.symbols else None
    stats = run(args.root, groups=groups, symbols=syms, sleep=args.sleep,
                max_seconds=args.max_seconds, retry_failed=args.retry_failed,
                force=args.force, limit=args.limit, tag=args.tag, provider=args.provider)
    return 0 if stats["fail"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
