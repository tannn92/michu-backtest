"""POWER-POOL data fetch (DISCLOSURES D1/D3): every Binance USDⓈ-M USDT perp onboarded
<= 2021-06-01 and still TRADING, plus its Binance funding history.

Data acquisition only. The frozen GATE universe stays BTC/ETH/SOL/XRP (PREREG §1); these extra
symbols exist purely to lift pooled n, because the frozen setups fire 0.4-1.1x/yr/symbol —
rarer than the 2-15 band the PREREG targeted. Survivorship: all are alive today (caveat carried
into FINDINGS); it applies identically to book and null.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hlbot.data.binance_loader import FUTURES_BASE_URL, fetch_klines  # noqa: E402

HERE = Path(__file__).resolve().parent
CACHE = HERE / "scratch" / "klines"
FUND = HERE / "scratch" / "funding"
TFS = ("4h", "1d")
START_MS = int(pd.Timestamp("2019-12-01", tz="UTC").timestamp() * 1000)
END_MS = int(pd.Timestamp("2026-09-01", tz="UTC").timestamp() * 1000) - 1
ONBOARD_CUTOFF = int(dt.datetime(2021, 6, 1).timestamp() * 1000)


def universe() -> list[tuple[str, str]]:
    d = json.loads(urllib.request.urlopen(f"{FUTURES_BASE_URL}/fapi/v1/exchangeInfo",
                                          timeout=60).read())
    out = []
    for s in d["symbols"]:
        if (s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT"
                and s.get("status") == "TRADING" and s.get("onboardDate", 0) <= ONBOARD_CUTOFF):
            out.append((s["baseAsset"], s["symbol"]))
    return sorted(out)


def fetch_funding(pair: str) -> pd.DataFrame:
    rows, start = [], START_MS
    while True:
        u = (f"{FUTURES_BASE_URL}/fapi/v1/fundingRate?symbol={pair}"
             f"&startTime={start}&endTime={END_MS}&limit=1000")
        page = json.loads(urllib.request.urlopen(u, timeout=60).read())
        if not page:
            break
        rows += [(int(r["fundingTime"]), float(r["fundingRate"])) for r in page]
        nxt = rows[-1][0] + 1
        if nxt <= start or len(page) < 1000:
            break
        start = nxt
        time.sleep(0.12)
    df = pd.DataFrame(rows, columns=["ts", "rate"]).drop_duplicates("ts")
    return df.sort_values("ts").reset_index(drop=True)


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    FUND.mkdir(parents=True, exist_ok=True)
    uni = universe()
    (HERE / "scratch" / "universe.json").write_text(json.dumps(uni, indent=1))
    print(f"universe: {len(uni)} symbols", flush=True)
    for base, pair in uni:
        for tf in TFS:
            p = CACHE / f"{base}_{tf}.parquet"
            if not p.exists():
                fetch_klines(pair, tf, START_MS, END_MS,
                             base_url=FUTURES_BASE_URL).to_parquet(p, index=False)
                time.sleep(0.1)
        fp = FUND / f"{base}.parquet"
        if not fp.exists():
            fetch_funding(pair).to_parquet(fp, index=False)
        k = pd.read_parquet(CACHE / f"{base}_1d.parquet")
        f = pd.read_parquet(fp)
        print(f"{base}: 1d rows={len(k)} from "
              f"{pd.to_datetime(k['ts'].min(), unit='ms', utc=True).date()} "
              f"funding rows={len(f)}", flush=True)


if __name__ == "__main__":
    main()
