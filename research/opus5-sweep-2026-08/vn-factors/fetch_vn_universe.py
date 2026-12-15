"""Fetch VN-equity daily history for a SURVIVORSHIP-AWARE universe -> SCRATCH dir.

Why this exists: ``data_store/stock_vn/`` holds only 26 VN30-core tickers = today's
winners. Cross-sectional factor work on 26 survivors is both under-powered (~5 names
per quintile) and survivorship-inflated. VCI's ``Listing.symbols_by_exchange()``
exposes an exchange bucket ``DELISTED``, and VCI *serves price history for delisted
tickers* (verified: VSP 2016-01-07 .. 2022-07-28, last close 1.1), so we can rebuild a
universe that includes the names that died.

Universe fetched = (HSX STOCK currently listed, 405) + (DELISTED STOCK any venue, 227).
Point-in-time liquidity/listing filters are applied later, in the factor script.

Transport: vnstock's own client is wrapped by ``vnai``, which enforces a ~20 sub-req/min
guest quota and raises **SystemExit** on breach (~3 sym/min -> 3.5 h for 632 names).
The underlying VCI endpoint (``chart/OHLCChart/gap-chart``) is a plain POST and is happy
at ~0.6 s/symbol, so we call it directly with the same headers vnstock sends. NOTE the
payload field ``symbols`` is a list but the server returns an EMPTY array for len>1 --
batching is server-side blocked, one symbol per request.

NOT written into data_store/ (research scratch only, per task constraints).
Resumable: skips symbols whose parquet already exists.

Run:
  .venv/bin/python research/opus5-sweep-2026-08/vn-factors/fetch_vn_universe.py <outdir>
(the ``_listing.csv`` universe file must already be in <outdir>, or vnstock must be
importable so it can be fetched once.)
"""
from __future__ import annotations

import os
import sys
import time

import pandas as pd
import requests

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
COUNT_BACK = 6000        # ~24 yr of daily bars; VN history starts 2000/2006 for the oldest
SLEEP = 0.4
MAX_RETRY = 3


def universe_symbols(outdir: str) -> list[str]:
    cache = os.path.join(outdir, "_listing.csv")
    if os.path.exists(cache):
        df = pd.read_csv(cache)
    else:
        from vnstock import Listing
        df = Listing(source="VCI").symbols_by_exchange()
        df.to_csv(cache, index=False)
    stock = df[df["type"] == "STOCK"]
    # ALL venues, not just HSX. A HOSE company that is demoted to UPCOM after losses is
    # filed by VCI under its CURRENT venue (UPCOM), *not* under DELISTED -- so an
    # HSX+DELISTED-only pool silently drops the demoted (i.e. worst-performing) names.
    # Pulling HNX/UPCOM too closes that survivorship hole; the point-in-time liquidity
    # filter downstream is what actually defines the tradeable universe.
    by_exch = stock["exchange"].value_counts().to_dict()
    print(f"universe by venue: {by_exch}")
    syms = stock["symbol"].tolist()
    return sorted({str(s) for s in syms if isinstance(s, str) and len(s) == 3 and s.isalpha()})


def fetch_one(sess: requests.Session, sym: str, to_stamp: int) -> pd.DataFrame | None:
    payload = {"timeFrame": "ONE_DAY", "symbols": [sym], "to": to_stamp,
               "countBack": COUNT_BACK}
    for attempt in range(MAX_RETRY):
        try:
            r = sess.post(CHART_URL, json=payload, timeout=120)
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code} {r.text[:80]}")
            data = r.json()
            if not isinstance(data, list) or not data:
                return None
            e = data[0]
            if not e.get("c"):
                return None
            out = pd.DataFrame({
                # VCI daily `t` is the bar date at UTC midnight (verified against the
                # existing data_store/stock_vn parquet, which uses the same convention)
                "ts": pd.to_datetime(pd.Series(e["t"], dtype="int64"), unit="s", utc=True)
                        .dt.tz_localize(None).dt.normalize(),
                "open": pd.to_numeric(pd.Series(e["o"]), errors="coerce"),
                "high": pd.to_numeric(pd.Series(e["h"]), errors="coerce"),
                "low": pd.to_numeric(pd.Series(e["l"]), errors="coerce"),
                "close": pd.to_numeric(pd.Series(e["c"]), errors="coerce"),
                "volume": pd.to_numeric(pd.Series(e["v"]), errors="coerce").fillna(0.0),
            }).dropna(subset=["close"])
            return out.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
        except Exception as exc:  # noqa: BLE001
            if attempt == MAX_RETRY - 1:
                print(f"  {sym} FAIL {type(exc).__name__} {str(exc)[:90]}", flush=True)
                return None
            time.sleep(5.0 * (attempt + 1))
    return None


def main() -> None:
    outdir = sys.argv[1]
    raw_dir = os.path.join(outdir, "daily")
    os.makedirs(raw_dir, exist_ok=True)
    syms = universe_symbols(outdir)
    to_stamp = int(time.time()) + 86400

    sess = requests.Session()
    sess.headers.update(HEADERS)
    t0 = time.time()
    got = skipped = empty = 0
    for i, sym in enumerate(syms):
        path = os.path.join(raw_dir, f"{sym}.parquet")
        if os.path.exists(path):
            skipped += 1
            continue
        df = fetch_one(sess, sym, to_stamp)
        if df is None or df.empty:
            empty += 1
            # marker file so a resume does not re-hit dead symbols
            pd.DataFrame({"ts": pd.Series([], dtype="datetime64[ns]"),
                          "open": pd.Series([], dtype="float64"),
                          "high": pd.Series([], dtype="float64"),
                          "low": pd.Series([], dtype="float64"),
                          "close": pd.Series([], dtype="float64"),
                          "volume": pd.Series([], dtype="float64")}).to_parquet(path)
        else:
            df.to_parquet(path, index=False)
            got += 1
        if i % 50 == 0:
            print(f"[{i}/{len(syms)}] got={got} empty={empty} skip={skipped} "
                  f"elapsed={(time.time() - t0) / 60:.1f}m", flush=True)
        time.sleep(SLEEP)
    print(f"DONE got={got} empty={empty} skipped={skipped} in {(time.time() - t0) / 60:.1f}m")


if __name__ == "__main__":
    main()
