"""Tải dữ liệu XAU cho PREREG-XAU.md (chỉ thu thập data, không tính kết quả).

* Dukascopy XAUUSD tick (bid/ask) → nến 1 phút theo mid + spread median của phút.
  Ghi scratch/duka_1m/YYYY-MM-DD.parquet (resume: bỏ qua ngày đã có).
* Binance USDⓈ-M XAUUSDT 1m monthly zips → scratch/binance_1m/*.csv.

Usage: .venv/bin/python -I research/smc-protected-low-2026-12/xau/fetch_xau.py [duka|binance|all]
"""
from __future__ import annotations

import io
import lzma
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT_D = HERE / "scratch" / "duka_1m"
OUT_B = HERE / "scratch" / "binance_1m"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
DUKA = "https://datafeed.dukascopy.com/datafeed/XAUUSD/{y}/{m:02d}/{d:02d}/{h:02d}h_ticks.bi5"
TICK = np.dtype([("ms", ">i4"), ("ask", ">i4"), ("bid", ">i4"), ("av", ">f4"), ("bv", ">f4")])
START, END = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-11-30")


def get(c: httpx.Client, url: str) -> bytes | None:
    for k in range(8):
        try:
            r = c.get(url)
        except httpx.HTTPError:
            time.sleep(2 + 2 * k)
            continue
        if r.status_code == 200:
            return r.content
        if r.status_code == 404:
            return None
        time.sleep(2 + 2 * k)
    raise RuntimeError(f"failed {url}")


def day(dt: pd.Timestamp) -> str:
    f = OUT_D / f"{dt.date()}.parquet"
    if f.exists():
        return "skip"
    frames = []
    with httpx.Client(timeout=60, headers={"User-Agent": UA}) as c:
        for h in range(24):
            b = get(c, DUKA.format(y=dt.year, m=dt.month - 1, d=dt.day, h=h))
            if not b:
                continue
            a = np.frombuffer(lzma.decompress(b), dtype=TICK)
            if len(a) == 0:
                continue
            ts = dt + pd.Timedelta(hours=h) + pd.to_timedelta(a["ms"].astype(np.int64), unit="ms")
            frames.append(pd.DataFrame({"ts": ts, "ask": a["ask"] / 1000.0, "bid": a["bid"] / 1000.0}))
            time.sleep(0.05)
    if not frames:
        pd.DataFrame(columns=["open", "high", "low", "close", "spread", "ticks"]).to_parquet(f)
        return "empty"
    t = pd.concat(frames)
    t["mid"] = (t.ask + t.bid) / 2
    t["spr"] = t.ask - t.bid
    g = t.set_index("ts").groupby(pd.Grouper(freq="1min"))
    bars = pd.DataFrame({"open": g.mid.first(), "high": g.mid.max(), "low": g.mid.min(), "close": g.mid.last(),
                         "spread": g.spr.median(), "ticks": g.mid.size()}).dropna(subset=["open"])
    bars.to_parquet(f)
    return f"{len(bars)}"


def duka() -> None:
    OUT_D.mkdir(parents=True, exist_ok=True)
    days = [d for d in pd.date_range(START, END, freq="D") if d.dayofweek != 5]  # thứ Bảy đóng cửa
    done = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for dt, r in zip(days, ex.map(day, days)):
            done += 1
            if done % 25 == 0 or r == "empty":
                print(f"{done}/{len(days)} {dt.date()} {r}", flush=True)
    print("duka done", flush=True)


def binance() -> None:
    OUT_B.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=120) as c:
        for m in pd.period_range("2025-12", "2026-11", freq="M"):
            name = f"XAUUSDT-1m-{m}"
            if (OUT_B / f"{name}.csv").exists():
                continue
            b = get(c, f"https://data.binance.vision/data/futures/um/monthly/klines/XAUUSDT/1m/{name}.zip")
            if b is None:
                print("missing", name)
                continue
            zipfile.ZipFile(io.BytesIO(b)).extractall(OUT_B)
            print("ok", name, flush=True)


if __name__ == "__main__":
    w = sys.argv[1] if len(sys.argv) > 1 else "all"
    if w in ("binance", "all"):
        binance()
    if w in ("duka", "all"):
        duka()
