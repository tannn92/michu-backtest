"""Two gap-fillers:

  archive : for symbols fapi refuses (fully removed, HTTP 400), rebuild daily klines from the
            data.binance.vision monthly ZIP archive so delisted coins stay in the sample.
  spot    : Binance SPOT first-trade month per base asset -> "token freshness at perp listing"
            (was the coin brand new, or seasoned, when the perp was listed?)

  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/fetch_extras.py archive
  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/fetch_extras.py spot
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")
KLINE_DIR = os.path.join(SCRATCH, "klines_1d")
VISION = "https://data.binance.vision/data/futures/um/monthly/klines"
SPOT = "https://api.binance.com/api/v3/klines"


def _get(url: str, tries: int = 3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "michu-research/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            last = e
            time.sleep(1.0 * (i + 1))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.0 * (i + 1))
    raise RuntimeError(f"GET {url}: {last}")


def archive() -> None:
    uni = json.load(open(os.path.join(SCRATCH, "universe.json")))
    missing = []
    for r in uni:
        p = os.path.join(KLINE_DIR, f"{r['symbol']}.json")
        if not os.path.exists(p):
            missing.append(r["symbol"])
            continue
        with open(p) as f:
            rows = json.load(f)
        if len([x for x in rows if x[5] > 0]) < 10:
            missing.append(r["symbol"])
    print(f"symbols needing archive rebuild: {len(missing)} -> {missing}")
    for sym in missing:
        out: list[list] = []
        for y in range(2019, 2027):
            for m in range(1, 13):
                if (y, m) < (2019, 9) or (y, m) > (2026, 8):
                    continue
                q = urllib.parse.quote(sym, safe="")
                url = f"{VISION}/{q}/1d/{q}-1d-{y}-{m:02d}.zip"
                blob = _get(url)
                if not blob:
                    continue
                try:
                    z = zipfile.ZipFile(io.BytesIO(blob))
                except Exception:  # noqa: BLE001
                    continue
                name = z.namelist()[0]
                txt = z.read(name).decode()
                for row in csv.reader(io.StringIO(txt)):
                    if not row or not row[0].strip().replace(".", "").isdigit():
                        continue  # header row in newer archives
                    ot = int(float(row[0]))
                    if ot > 10**14:  # microsecond timestamps in some archives
                        ot //= 1000
                    out.append([ot, float(row[1]), float(row[2]), float(row[3]), float(row[4]),
                                float(row[5]), float(row[7]), int(float(row[8]))])
                time.sleep(0.05)
        out.sort(key=lambda x: x[0])
        with open(os.path.join(KLINE_DIR, f"{sym}.json"), "w") as f:
            json.dump(out, f)
        print(f"  {sym}: {len(out)} bars from archive")


def spot() -> None:
    uni = json.load(open(os.path.join(SCRATCH, "universe.json")))
    outp = os.path.join(SCRATCH, "spot_first.json")
    have = json.load(open(outp)) if os.path.exists(outp) else {}
    for i, r in enumerate(uni):
        sym = r["symbol"]
        if sym in have:
            continue
        url = f"{SPOT}?symbol={sym}&interval=1M&startTime=0&limit=1"
        try:
            blob = _get(url)
        except Exception:  # noqa: BLE001
            blob = None
        if blob is None:
            have[sym] = None
        else:
            j = json.loads(blob.decode())
            have[sym] = int(j[0][0]) if j else None
        if i % 50 == 0:
            with open(outp, "w") as f:
                json.dump(have, f)
            print(f"  [{i}/{len(uni)}] {sym} -> {have[sym]}", flush=True)
        time.sleep(0.10)
    with open(outp, "w") as f:
        json.dump(have, f)
    print(f"spot first-trade: {sum(v is not None for v in have.values())}/{len(have)} resolved")


if __name__ == "__main__":
    {"archive": archive, "spot": spot}[sys.argv[1]]()
