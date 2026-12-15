"""Build the listing-event table from raw daily klines.

Day 0 = first UTC day with volume>0 AND trades>0 (filters Binance's fake pre-listing and
post-delisting flat candles). Flags re-listings (>=30d interior zero-volume gap) and
rename/rebase artifacts. Writes scratch/events.json.

  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/build_events.py
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")
KLINE_DIR = os.path.join(SCRATCH, "klines_1d")
DAY = 86_400_000
MIN_REAL_DAYS = 10


def base_asset(sym: str) -> str:
    b = sym[:-4]  # strip USDT
    b = re.sub(r"^\d+", "", b)  # 1000PEPE -> PEPE, 1000000BOB -> BOB
    return b


# tickers that are a rename/redenomination of an already-listed coin -> NOT a fresh listing
RENAME_ALIASES = {
    "POL": "MATIC",
    "RENDER": "RNDR",
    "BEAMX": "BEAM",
    "GALA": "GALA",
    "LUNA2": "LUNA",
    "LUNC": "LUNA",
    "USTC": "UST",
    "OCEAN": "FET",
    "AGIX": "FET",
    "BTTC": "BTT",
    "ALPINE": "ALPINE",
    "NEIROETH": "NEIRO",
    "CVC": "CVC",
    "SC": "SC",
}


def load(sym: str):
    p = os.path.join(KLINE_DIR, f"{sym}.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def main() -> None:
    uni = json.load(open(os.path.join(SCRATCH, "universe.json")))
    events = []
    skipped = collections.Counter()
    first_by_base: dict[str, int] = {}

    raw = []
    for r in uni:
        sym = r["symbol"]
        rows = load(sym)
        if not rows:
            skipped["no_klines"] += 1
            continue
        real = [x for x in rows if x[5] > 0 and x[7] > 0]
        if len(real) < MIN_REAL_DAYS:
            skipped["too_short"] += 1
            continue
        day0 = int(real[0][0])
        last_real = int(real[-1][0])
        # interior gaps -> re-listing
        ts = [int(x[0]) for x in real]
        gaps = [(ts[i], ts[i + 1]) for i in range(len(ts) - 1) if ts[i + 1] - ts[i] >= 30 * DAY]
        relisted = len(gaps) > 0
        # if a relist gap exists, the first era ends at the gap
        era_end = gaps[0][0] if relisted else last_real
        raw.append(
            {
                "symbol": sym,
                "base": base_asset(sym),
                "day0_ms": day0,
                "day0": dt.datetime.fromtimestamp(day0 / 1000, dt.UTC).strftime("%Y-%m-%d"),
                "last_real_ms": last_real,
                "era_end_ms": era_end,
                "n_real_days": len(real),
                "relisted": relisted,
                "onboard_ms": r.get("onboard_ms"),
                "listed_now": r["listed_now"],
            }
        )

    # rename/rebase flag: base asset (or its alias target) already had an earlier listing
    for e in sorted(raw, key=lambda x: x["day0_ms"]):
        b = e["base"]
        tgt = RENAME_ALIASES.get(b, b)
        prior = first_by_base.get(tgt)
        e["dup_base"] = prior is not None and prior < e["day0_ms"]
        if tgt not in first_by_base:
            first_by_base[tgt] = e["day0_ms"]
        # also register the raw base so 1000PEPE / PEPE dedupe
        if b not in first_by_base:
            first_by_base[b] = e["day0_ms"]
        events.append(e)

    events.sort(key=lambda x: x["day0_ms"])
    with open(os.path.join(SCRATCH, "events.json"), "w") as f:
        json.dump(events, f, indent=1)

    yr = collections.Counter(e["day0"][:4] for e in events)
    print(f"events: {len(events)}   skipped={dict(skipped)}")
    print(f"  relisted-flag: {sum(e['relisted'] for e in events)}   dup_base-flag: {sum(e['dup_base'] for e in events)}")
    print(f"  delisted-in-sample (last_real < 2026-07): "
          f"{sum(1 for e in events if e['last_real_ms'] < 1782000000000)}")
    for y in sorted(yr):
        print(f"  {y}: {yr[y]}")
    print("  cohorts:",
          "C1", sum(1 for e in events if e["day0"] < "2022-01-01"),
          "C2", sum(1 for e in events if "2022-01-01" <= e["day0"] < "2024-01-01"),
          "C3", sum(1 for e in events if "2024-01-01" <= e["day0"] < "2026-01-01"),
          "TEST", sum(1 for e in events if e["day0"] >= "2026-01-01"))


if __name__ == "__main__":
    main()
