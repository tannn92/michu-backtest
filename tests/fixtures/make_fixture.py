"""Regenerate the committed real-data parity fixture (TASK-009).

Fetches a small slice of REAL Binance klines for BTC/ETH and writes it to a
gitignore-exempt Parquet store under ``tests/fixtures/store/`` so CI/QA can run
parity/golden tests on real numbers, fully offline.

Deterministic by construction: a FIXED, already-closed UTC day is fetched, so
re-running reproduces the same bars (Binance history is immutable). The parquet
files are committed with ``git add -f`` (``.gitignore`` blocks ``*.parquet``).

Run:  python tests/fixtures/make_fixture.py
Then: git add -f tests/fixtures/store/**/*.parquet && git add tests/fixtures/
"""

from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

from hlbot.data.binance_loader import fetch_klines
from hlbot.data.store import ParquetStore

# Fixed, fully-closed UTC day → immutable, reproducible.
DAY = dt.datetime(2026, 6, 27, tzinfo=dt.timezone.utc)
SYMBOLS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
ROOT = Path(__file__).parent / "store"

# Two timeframes so QA can pick: 5m full day (288 bars) + 1m first 5h (300 bars).
# Both real, both deterministic (fixed closed window).
SPECS = [
    {"tf": "5m", "start": DAY, "end": DAY + dt.timedelta(days=1)},
    {"tf": "1m", "start": DAY, "end": DAY + dt.timedelta(hours=5)},
]


def _ms(d: dt.datetime) -> int:
    return int(d.timestamp() * 1000)


def main() -> None:
    store = ParquetStore(ROOT)
    lines = [
        "# Real-data parity fixture (TASK-009)",
        "",
        "- source: Binance klines | symbols: BTC, ETH",
        f"- UTC day: {DAY:%Y-%m-%d} (fully closed → immutable/reproducible)",
        "- layout: store/<source>/<symbol>/<tf>/<YYYYMM>.parquet (canonical OHLCV)",
        "- two timeframes (pick per test): 5m full day, 1m first 5h",
        "",
        "| symbol | tf | pair | bars | window UTC | sha256(parquet) |",
        "|---|---|---|---|---|---|",
    ]
    for spec in SPECS:
        tf = spec["tf"]
        start = _ms(spec["start"])
        end = _ms(spec["end"]) - 1  # inclusive last bar
        win = f"{spec['start']:%H:%M}–{spec['end']:%H:%M}"
        for sym, pair in SYMBOLS.items():
            df = fetch_klines(pair, tf, start, end)
            n = store.write("binance", sym, tf, df)
            part = next((ROOT / "binance" / sym / tf).glob("*.parquet"))
            digest = hashlib.sha256(part.read_bytes()).hexdigest()
            lines.append(f"| {sym} | {tf} | {pair} | {n} | {win} | `{digest}` |")
            print(f"{sym} {tf}: {n} bars -> {part}")
    (ROOT / "MANIFEST.md").write_text("\n".join(lines) + "\n")
    print(f"manifest -> {ROOT / 'MANIFEST.md'}")


if __name__ == "__main__":
    main()
