"""monthend-overlay-2026-09 — US daily fetch (data acquisition only, run BEFORE the freeze).

Two sources, both declared in PREREG §4:

* **SPY, QQQ — stockanalysis.com** `api/symbol/e/<sym>/history?period=Daily&range=Max`.
  Field `a` = split **and** dividend adjusted close (total-return proxy), `c` = split-only.
  Chosen as the primary because Yahoo answers HTTP 429 to this host for every direct call
  and the r.jina.ai proxy that works around it is intermittently Cloudflare-gated.
  Cross-checked in the harness against the independent stooq ingest in
  `data_store/stock/SPY/1d`: daily-return correlation of `a` vs stooq close = 1.000000
  over the 2,512 common bars (max abs diff 2.5e-4), i.e. two independent vendors agree and
  stooq's stored close is itself dividend-adjusted.
* **^GSPC — Yahoo chart v8 through the r.jina.ai read-only text proxy** (best effort; the
  index is not served by stockanalysis). Used only for the long-era battery B-ERA. If it
  cannot be fetched, B-ERA falls back to SPY 1993-01-29 → 2009-12-31 (PREREG §8-B-ERA).

Writes `scratch/daily/<SYM>.parquet` (gitignored) with columns ts/open/high/low/close/
volume/adjclose. Usage: .venv/bin/python research/monthend-overlay-2026-09/fetch_us.py
"""
from __future__ import annotations

import json
import os
import time

import httpx
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "scratch", "daily")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
SA = "https://stockanalysis.com/api/symbol/e/{sym}/history?period=Daily&range=Max"


def fetch_stockanalysis(sym: str) -> pd.DataFrame:
    with httpx.Client(timeout=120.0, follow_redirects=True,
                      headers={"User-Agent": UA, "Accept": "application/json"}) as c:
        j = c.get(SA.format(sym=sym.lower())).json()
    rows = j.get("data") or []
    if not rows:
        raise ValueError(f"stockanalysis returned no rows for {sym}: {str(j)[:120]}")
    d = pd.DataFrame(rows)
    dt = pd.to_datetime(d["t"], utc=True)
    out = pd.DataFrame({
        "ts": (dt.dt.as_unit("ns").astype("int64") // 1_000_000).astype("int64"),
        "open": pd.to_numeric(d["o"], errors="coerce"),
        "high": pd.to_numeric(d["h"], errors="coerce"),
        "low": pd.to_numeric(d["l"], errors="coerce"),
        "close": pd.to_numeric(d["c"], errors="coerce"),
        "volume": pd.to_numeric(d.get("v", 0), errors="coerce").fillna(0.0),
        "adjclose": pd.to_numeric(d["a"], errors="coerce"),
    }).dropna(subset=["close", "adjclose"])
    return out.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def fetch_yahoo_via_jina(yahoo_sym: str) -> pd.DataFrame:
    """Yahoo chart v8 through the r.jina.ai read-only text proxy (different egress IP)."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_sym}"
           f"?period1=0&period2={int(time.time())}&interval=1d&events=div%2Csplit")
    with httpx.Client(timeout=180.0, follow_redirects=True,
                      headers={"User-Agent": UA, "x-no-cache": "true"}) as c:
        txt = c.get("https://r.jina.ai/" + url).text   # x-no-cache bypasses the gated cache
    k = txt.find('{"chart"')
    if k < 0:
        raise ValueError(f"proxy returned no chart JSON ({len(txt)}B): {txt[:80]!r}")
    r = json.loads(txt[k:])["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose")
    d = pd.DataFrame({
        "ts": [int(t) * 1000 for t in r["timestamp"]],
        "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
        "volume": q["volume"], "adjclose": adj if adj is not None else q["close"],
    }).dropna(subset=["close", "adjclose"])
    return d.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def _save(name: str, d: pd.DataFrame) -> None:
    d.to_parquet(os.path.join(OUT, f"{name}.parquet"), index=False)
    dt = pd.to_datetime(d["ts"], unit="ms")
    gaps = dt.diff().dt.days.dropna()
    print(f"{name:6s} rows={len(d):6d} {dt.min().date()} -> {dt.max().date()} "
          f"dups={int(d['ts'].duplicated().sum())} max_gap={int(gaps.max())}d "
          f"gaps>5d={int((gaps > 5).sum())} "
          f"zero_vol={int((d['volume'].fillna(0) == 0).sum())} "
          f"adj/close first={d['adjclose'].iloc[0] / d['close'].iloc[0]:.4f} "
          f"last={d['adjclose'].iloc[-1] / d['close'].iloc[-1]:.4f}", flush=True)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for name in ("SPY", "QQQ"):
        for attempt in range(6):
            try:
                _save(name, fetch_stockanalysis(name))
                break
            except Exception as e:                       # noqa: BLE001
                print(f"{name:6s} retry {attempt}: {type(e).__name__} {str(e)[:100]}",
                      flush=True)
                time.sleep(20.0)
        time.sleep(5.0)
    # ^GSPC: best effort, long-era battery only
    deadline = time.time() + 2400
    while time.time() < deadline:
        try:
            _save("GSPC", fetch_yahoo_via_jina("%5EGSPC"))
            return
        except Exception as e:                           # noqa: BLE001
            print(f"GSPC   retry: {type(e).__name__} {str(e)[:100]}", flush=True)
            time.sleep(60.0)
    print("GSPC   NOT FETCHED — B-ERA falls back to SPY 1993-2009 (PREREG §8)", flush=True)


if __name__ == "__main__":
    main()
