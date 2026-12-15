"""Correctness self-test for `harness.py` on SYNTHETIC bars only.

Runs before the single TEST run.  Every expected value below is hand-computed, so this
validates the measurement/book code without looking at one real market number.

    python selftest.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import harness as H  # noqa: E402

MIN = 60_000
D1 = 86_400_000
T = 1_780_000_000_000 - (1_780_000_000_000 % D1) + 12 * 3_600_000 + 30 * MIN


def frame_5m() -> pd.DataFrame:
    """Swing low 1015 (bar 40), swing high 1030 (bar 90), everything else flat 1019/1027."""
    n, start = 144, T - 144 * 5 * MIN
    rows = []
    for i in range(n):
        low = 1015.0 if i == 40 else 1019.0
        high = 1030.0 if i == 90 else 1027.0
        rows.append({"ts": start + i * 5 * MIN, "open": 1023.0, "high": high, "low": low,
                     "close": 1023.0, "volume": 1.0})
    return pd.DataFrame(rows)


def frame_1d() -> pd.DataFrame:
    d0 = (T // D1) * D1
    return pd.DataFrame([{"ts": d0 - D1, "open": 1000.0, "high": 1100.0, "low": 990.0,
                          "close": 1023.0, "volume": 1.0}])


def make_symbol(path: list[tuple[float, float, float]]) -> dict:
    """``path`` = per-minute (high, low, close) for bars -1 … 240 (242 entries)."""
    rows = []
    for k, (hi, lo, cl) in enumerate(path, start=-1):
        rows.append({"ts": T + k * MIN, "open": cl, "high": hi, "low": lo, "close": cl,
                     "volume": 1.0})
    m1 = pd.DataFrame(rows)
    h1 = pd.DataFrame([{"ts": T - (20 - i) * 3_600_000, "open": 1023.0, "high": 1033.0,
                        "low": 1013.0, "close": 1023.0, "volume": 1.0} for i in range(20)])
    return {"ts1": m1["ts"].to_numpy("int64"), "o": m1["open"].to_numpy(float),
            "h": m1["high"].to_numpy(float), "l": m1["low"].to_numpy(float),
            "c": m1["close"].to_numpy(float), "f5": frame_5m(), "f1d": frame_1d(),
            "ts1h": h1["ts"].to_numpy("int64"),
            "atr1h": np.full(len(h1), 20.0)}


FLAT = (1023.5, 1022.5, 1023.0)


def path_with(bar: int, hi: float, lo: float, cl: float, tail: float = 1023.0):
    p = [FLAT] * 242
    p[bar + 1] = (hi, lo, cl)                       # bar index k=-1 lives at position 0
    for j in range(bar + 2, 242):
        p[j] = (tail + 0.5, tail - 0.5, tail)
    return p


def check(name: str, got, want) -> None:
    ok = (abs(got - want) < 1e-6) if isinstance(want, float) else (got == want)
    print(f"  {'OK ' if ok else 'FAIL'} {name}: got={got!r} want={want!r}")
    assert ok, name


def main() -> None:
    print("A. levels / sweep / reversal")
    d = make_symbol(path_with(3, 1024.0, 1010.0, 1012.0, tail=1024.0))   # deep sweep, closes back
    m = H.measure(d, T)
    check("level_below", m["level_below"], 1015.0)
    check("level_above", m["level_above"], 1030.0)
    check("p0", m["p0"], 1023.0)
    check("sweep_down", m["sweep_down"], True)
    check("sweep_up", m["sweep_up"], False)
    check("first", m["first"], "down")
    check("rev15 (closes 1024 > 1015)", bool(m["rev15"]), True)
    check("r15_pct", round(m["r15_pct"], 6), round((1024.5 - 1010.0) / 1023.0 * 100, 6))

    d2 = make_symbol(path_with(3, 1024.0, 1010.0, 1012.0, tail=1005.0))  # sweep CONTINUES
    m2 = H.measure(d2, T)
    check("rev15 continuation", bool(m2["rev15"]), False)
    check("mr_15_60 sign (down-sweep, price falls further => negative)",
          m2["mr_15_60"] <= 0, True)

    print("B. no sweep => reversal is NaN")
    d3 = make_symbol([FLAT] * 242)
    m3 = H.measure(d3, T)
    check("sweep_any", m3["sweep_any"], False)
    check("rev15 nan", bool(np.isnan(m3["rev15"])), True)

    print("C. fill bracket OPT vs PESS")
    limit = 1015.0 * (1 - H.BUFFER)                      # 1013.985
    touch = limit                                        # exactly touches the order
    d4 = make_symbol(path_with(2, 1024.0, touch, 1023.0))
    t4 = {(x["fill"], x["stop_v"], x["tp_v"], x["side"]): x for x in H.book(H.measure(d4, T))}
    check("OPT fills on touch", t4[("OPT", "SPCT", "TP1", "BUY")]["filled"], 1)
    check("PESS does NOT fill on touch", t4[("PESS", "SPCT", "TP1", "BUY")]["filled"], 0)
    thr = limit * (1 - H.PESS_PEN)
    d5 = make_symbol(path_with(2, 1024.0, thr, 1023.0))
    t5 = {(x["fill"], x["stop_v"], x["tp_v"], x["side"]): x for x in H.book(H.measure(d5, T))}
    check("PESS fills at 5bp through", t5[("PESS", "SPCT", "TP1", "BUY")]["filled"], 1)

    print("D. exit accounting (target)")
    tr = t5[("PESS", "SPCT", "TP1", "BUY")]
    want = (1023.0 / limit - 1) * 10000 - H.EXIT_FEE_BPS
    check("exit=target", tr["exit"], "target")
    check("pnl_bps", round(tr["pnl_bps"], 6), round(want, 6))

    print("E. stop-first on a bar containing both")
    stop = 1015.0 * (1 - H.SL_PCT)                       # 1008.91
    d6 = make_symbol(path_with(2, 1030.0, stop - 0.1, 1023.0))
    t6 = {(x["fill"], x["stop_v"], x["tp_v"], x["side"]): x for x in H.book(H.measure(d6, T))}
    tr6 = t6[("OPT", "SPCT", "TP1", "BUY")]
    check("exit=stop", tr6["exit"], "stop")
    check("stop pnl", round(tr6["pnl_bps"], 4),
          round((stop / limit - 1) * 10000 - H.EXIT_FEE_BPS, 4))

    print("F. no fill inside the 16-bar window => no trade")
    d7 = make_symbol(path_with(30, 1024.0, 900.0, 1023.0))   # dip at bar 30, outside window
    t7 = {(x["fill"], x["stop_v"], x["tp_v"], x["side"]): x for x in H.book(H.measure(d7, T))}
    check("not filled", t7[("OPT", "SPCT", "TP1", "BUY")]["filled"], 0)

    print("G. SELL leg mirrors")
    slimit = 1030.0 * (1 + H.BUFFER)
    d8 = make_symbol(path_with(2, slimit * (1 + H.PESS_PEN), 1022.0, 1023.0))
    t8 = {(x["fill"], x["stop_v"], x["tp_v"], x["side"]): x for x in H.book(H.measure(d8, T))}
    tr8 = t8[("PESS", "SPCT", "TP1", "SELL")]
    check("sell filled", tr8["filled"], 1)
    check("sell pnl", round(tr8["pnl_bps"], 6),
          round((slimit / 1023.0 - 1) * 10000 - H.EXIT_FEE_BPS, 6))

    print("H. TP2 on the wrong side is skipped, not traded")
    trs = [x for x in H.book(H.measure(d5, T))
           if x["tp_v"] == "TP2" and x["side"] == "SELL"]
    check("tp2 sell skipped (mid 1022.5 < sell limit)", all(t["skipped_target"] == 0
                                                            for t in trs), True)
    print("\nALL SELFTESTS PASSED")


if __name__ == "__main__":
    main()
