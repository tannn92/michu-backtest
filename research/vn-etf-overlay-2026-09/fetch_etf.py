"""Fetch VN ETF + index daily ADJUSTED history from VCI -> campaign scratch dir.

Same transport as research/opus5-sweep-2026-08/vn-factors/fetch_vn_universe.py:
POST https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart, ONE symbol per
request (server returns [] for len>1), same headers. Writes parquet into
research/vn-etf-overlay-2026-09/scratch/daily/<SYM>.parquet.

NOT written into data_store/ (another agent is refreshing that store in parallel).

Run: .venv/bin/python research/vn-etf-overlay-2026-09/fetch_etf.py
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
COUNT_BACK = 6000
SLEEP = 0.6
MAX_RETRY = 3

# ETFs (spot-buyable on HOSE) + the indices they track
SYMBOLS = [
    # ETFs
    "E1VFVN30",   # DCVFM VN30 ETF, listed 2014-10 (longest VN ETF history)
    "FUEVFVND",   # DCVFM VN Diamond, 2020-05
    "FUESSVFL",   # SSIAM VNFIN LEAD, 2020-03
    "FUEVN100",   # MAFM VN100, 2020-10
    "FUEKIV30",   # KIM Growth VN30, 2021
    "FUEMAV30",   # MAFM VN30, 2020
    "FUESSV30",   # SSIAM VN30 (extra, cheap to try)
    "FUESSV50",   # SSIAM VNX50
    "FUEIP100",   # IPAAM VN100
    "FUEDCMID",   # DCVFM VNMIDCAP
    "FUEBFVND",   # BVFAM ?
    # Indices
    "VN30", "VNINDEX", "VN100", "VNDIAMOND", "VNFINLEAD", "VNXALL", "VNX50",
    "VNINDEXTR", "VN30TR",   # total-return variants if VCI serves them
]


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
    here = os.path.dirname(os.path.abspath(__file__))
    raw_dir = os.path.join(here, "scratch", "daily")
    os.makedirs(raw_dir, exist_ok=True)
    force = "--force" in sys.argv
    to_stamp = int(time.time()) + 86400
    sess = requests.Session()
    sess.headers.update(HEADERS)
    for sym in SYMBOLS:
        path = os.path.join(raw_dir, f"{sym}.parquet")
        if os.path.exists(path) and not force:
            d = pd.read_parquet(path)
            print(f"  {sym:10s} SKIP (have {len(d)} rows)")
            continue
        df = fetch_one(sess, sym, to_stamp)
        if df is None or df.empty:
            print(f"  {sym:10s} EMPTY (VCI serves nothing)")
        else:
            df.to_parquet(path, index=False)
            print(f"  {sym:10s} n={len(df):5d}  {df.ts.min().date()} -> {df.ts.max().date()}"
                  f"  last_close={df.close.iloc[-1]:.2f}  zero_vol_days="
                  f"{int((df.volume == 0).sum())}")
        time.sleep(SLEEP)


if __name__ == "__main__":
    main()
