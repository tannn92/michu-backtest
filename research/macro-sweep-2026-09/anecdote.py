"""APPENDIX ONLY — the owner's own 2026-09-11 12:30 UTC CPI window.

This event is the DISCOVERY observation and is excluded from every statistic in
`harness.py` (PREREG §4).  This script re-measures it with the same frozen code purely so
FINDINGS can show what the motivating candle actually did.  It enters no table, no bar, no
verdict.  Network: one small window per symbol, hard-capped.

    python anecdote.py
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from hlbot.data.binance_loader import FUTURES_BASE_URL, fetch_klines  # noqa: E402
from hlbot.signals.macro_events import CPI, all_events  # noqa: E402

import harness as H  # noqa: E402

MIN = 60_000
SYMS = ("BTCUSDT", "ETHUSDT")


def main() -> None:
    ev = [e for e in all_events(kinds=(CPI,)) if e.date == "2026-09-11"][0]
    t = ev.ts
    now = int(_dt.datetime.now(_dt.timezone.utc).timestamp() * 1000)
    out = {"event": ev.to_dict(), "measured_at": now,
           "note": "APPENDIX — discovery event, excluded from every statistic"}
    for sym in SYMS:
        m1 = fetch_klines(sym, "1m", t - 10 * MIN, t + 245 * MIN,
                          base_url=FUTURES_BASE_URL, now_ms=now)
        f5 = fetch_klines(sym, "5m", t - 13 * 3_600_000, t + 5 * MIN,
                          base_url=FUTURES_BASE_URL, now_ms=now)
        f1d = fetch_klines(sym, "1d", t - 5 * 86_400_000, t, base_url=FUTURES_BASE_URL,
                           now_ms=now)
        h1 = fetch_klines(sym, "1h", t - 40 * 3_600_000, t, base_url=FUTURES_BASE_URL,
                          now_ms=now)
        from hlbot.strategies.indicators import atr
        d = {"ts1": m1["ts"].to_numpy("int64"), "o": m1["open"].to_numpy(float),
             "h": m1["high"].to_numpy(float), "l": m1["low"].to_numpy(float),
             "c": m1["close"].to_numpy(float), "f5": f5, "f1d": f1d,
             "ts1h": h1["ts"].to_numpy("int64"),
             "atr1h": atr(h1["high"], h1["low"], h1["close"], 14).to_numpy(float)}
        m = H.measure(d, t)
        if m is None:
            out[sym] = {"status": "incomplete window (t+240m not closed yet)",
                        "bars_available": int(len(m1))}
            continue
        trades = [x for x in H.book(m) if x["stop_v"] == "SPCT" and x["tp_v"] == "TP1"]
        out[sym] = {k: (None if isinstance(v, float) and np.isnan(v) else v)
                    for k, v in m.items() if not k.startswith("_")}
        out[sym]["trades_SPCT_TP1"] = trades
        out[sym]["bars_available"] = int(len(m1))
    path = pathlib.Path(__file__).resolve().parent / "anecdote.json"
    path.write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    main()
