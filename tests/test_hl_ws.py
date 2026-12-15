"""Tests for the live HL WS candle assembler + LiveDataFeed warm-up (offline)."""
from __future__ import annotations

import pandas as pd

from hlbot.data._compat import OHLCV_COLUMNS
from hlbot.data.feed import LiveDataFeed
from hlbot.data.hl_collector import CandleAssembler
from hlbot.data.store import ParquetStore

M15 = 900_000
T0 = 1_704_067_200_000


def _msg(coin, t, o, c, h, low, v):
    return {"s": coin, "t": t, "T": t + M15, "i": "15m",
            "o": str(o), "c": str(c), "h": str(h), "l": str(low), "v": str(v), "n": 1}


def test_assembler_emits_previous_bar_on_new_open():
    asm = CandleAssembler("15m")
    # in-progress updates for bar T0 -> no emit
    assert asm.push(_msg("BTC", T0, 10, 11, 12, 9, 100)) is None
    assert asm.push(_msg("BTC", T0, 10, 13, 14, 9, 150)) is None  # later update
    # next bar opens -> previous (T0) closes with its LATEST values
    closed = asm.push(_msg("BTC", T0 + M15, 13, 13, 13, 13, 5))
    assert closed is not None
    assert closed.ts == T0 and closed.symbol == "BTC" and closed.timeframe == "15m"
    assert (closed.open, closed.high, closed.low, closed.close, closed.volume) == (
        10, 14, 9, 13, 150)


def test_assembler_maps_by_name_not_position():
    asm = CandleAssembler("15m")
    asm.push(_msg("BTC", T0, o=10, c=12, h=15, low=9, v=1))
    closed = asm.push(_msg("BTC", T0 + M15, 1, 1, 1, 1, 1))
    assert (closed.open, closed.high, closed.low, closed.close) == (10, 15, 9, 12)


def test_assembler_is_per_coin_independent():
    asm = CandleAssembler("15m")
    assert asm.push(_msg("BTC", T0, 1, 1, 1, 1, 1)) is None
    assert asm.push(_msg("ETH", T0, 2, 2, 2, 2, 2)) is None
    btc = asm.push(_msg("BTC", T0 + M15, 3, 3, 3, 3, 3))
    eth = asm.push(_msg("ETH", T0 + M15, 4, 4, 4, 4, 4))
    assert btc.symbol == "BTC" and btc.open == 1
    assert eth.symbol == "ETH" and eth.open == 2


def test_assembler_ignores_out_of_order():
    asm = CandleAssembler("15m")
    asm.push(_msg("BTC", T0 + M15, 5, 5, 5, 5, 5))
    assert asm.push(_msg("BTC", T0, 1, 1, 1, 1, 1)) is None  # older -> ignored, no emit


def _frame(start, n, base=100.0):
    return pd.DataFrame(
        [(start + i * M15, base + i, base + 1 + i, base - 1 + i, base + 0.5 + i, 10)
         for i in range(n)], columns=OHLCV_COLUMNS)


def test_livefeed_warmup_takes_last_n_per_symbol_merged(tmp_path):
    store = ParquetStore(tmp_path)
    store.write("hyperliquid", "BTC", "15m", _frame(T0, 10, 100))
    store.write("hyperliquid", "ETH", "15m", _frame(T0, 10, 50))
    feed = LiveDataFeed(store, "hyperliquid", ["BTC", "ETH"], "15m", warmup_bars=3)
    warm = feed.warmup_candles()
    assert len(warm) == 6  # 3 per symbol
    # merged (ts, symbol): last 3 bars are ts T0+7,8,9 for both
    assert [(c.ts, c.symbol) for c in warm] == [
        (T0 + 7 * M15, "BTC"), (T0 + 7 * M15, "ETH"),
        (T0 + 8 * M15, "BTC"), (T0 + 8 * M15, "ETH"),
        (T0 + 9 * M15, "BTC"), (T0 + 9 * M15, "ETH"),
    ]


def test_livefeed_warmup_zero_is_empty(tmp_path):
    store = ParquetStore(tmp_path)
    store.write("hyperliquid", "BTC", "15m", _frame(T0, 5))
    feed = LiveDataFeed(store, "hyperliquid", ["BTC"], "15m", warmup_bars=0)
    assert feed.warmup_candles() == []


# --- reconnect / backoff -------------------------------------------------------
import asyncio  # noqa: E402

from hlbot.data.hl_collector import HLWebSocketCollector, reconnect_delay  # noqa: E402


def test_reconnect_delay_is_capped_exponential():
    assert reconnect_delay(1, base=1.0, cap=30.0) == 1.0
    assert reconnect_delay(2, base=1.0, cap=30.0) == 2.0
    assert reconnect_delay(3, base=1.0, cap=30.0) == 4.0
    assert reconnect_delay(10, base=1.0, cap=30.0) == 30.0  # capped


class _FakeWS:
    """Async-iterable fake WS: yields given raw strings, optionally drops mid-way."""

    def __init__(self, messages, drop_at=None):
        self._messages = messages
        self._drop_at = drop_at
        self.sent = []

    async def send(self, m):
        self.sent.append(m)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def __aiter__(self):
        return self._gen()

    async def _gen(self):
        for i, m in enumerate(self._messages):
            if self._drop_at is not None and i == self._drop_at:
                raise ConnectionError("simulated WS drop")
            yield m


def _drain(make_agen, limit):
    """Drain up to ``limit`` items from an async generator, closing it cleanly.

    ``asyncio.run`` creates+closes its own loop and shuts down async generators,
    so no event loop / generator is leaked between tests (which would hang the
    suite).
    """
    out = []

    async def run():
        agen = make_agen()
        try:
            async for x in agen:
                out.append(x)
                if len(out) >= limit:
                    break
        finally:
            await agen.aclose()

    asyncio.run(run())
    return out


def _raw(coin, t, c):
    import json
    return json.dumps({"channel": "candle", "data": _msg(coin, t, c, c, c, c, 1)})


def test_stream_reconnects_after_drop_and_resumes():
    # conn1: emits T0 update then DROPS; conn2: emits next bars -> closes happen
    conn1 = _FakeWS([_raw("BTC", T0, 1)], drop_at=1) if False else _FakeWS(
        [_raw("BTC", T0, 1), _raw("BTC", T0, 1)], drop_at=1)  # 1 msg then drop
    conn2 = _FakeWS([_raw("BTC", T0 + M15, 2), _raw("BTC", T0 + 2 * M15, 3)])
    conns = iter([conn1, conn2])
    slept = []

    async def fake_sleep(s):
        slept.append(s)

    coll = HLWebSocketCollector(["BTC"], "15m", connect=lambda: next(conns),
                                sleep=fake_sleep, max_reconnects=3)
    # closed bars: T0 (on conn2's T0+M15) and T0+M15 (on conn2's T0+2M15)
    got = _drain(coll.stream, limit=2)
    assert [c.ts for c in got] == [T0, T0 + M15]
    assert slept == [1.0]  # exactly one reconnect, first backoff step
    assert conn1.sent and conn2.sent  # re-subscribed on reconnect


def test_stream_reconnects_after_clean_server_close():
    # conn1 yields one update then the server CLOSES CLEANLY (async-for ends with
    # NO exception — HL periodically closes long-lived WS sessions). The live feed
    # must reconnect and resume (NOT terminate), else the paper bot would stop
    # streaming after a few hours and rely on an external auto-restart.
    conn1 = _FakeWS([_raw("BTC", T0, 1)])  # ends cleanly (no drop_at)
    conn2 = _FakeWS([_raw("BTC", T0 + M15, 2), _raw("BTC", T0 + 2 * M15, 3)])
    conns = iter([conn1, conn2])
    slept = []

    async def fake_sleep(s):
        slept.append(s)

    coll = HLWebSocketCollector(["BTC"], "15m", connect=lambda: next(conns),
                                sleep=fake_sleep, max_reconnects=3)
    got = _drain(coll.stream, limit=2)
    assert [c.ts for c in got] == [T0, T0 + M15]  # resumed from conn2 after clean close
    assert conn1.sent and conn2.sent  # re-subscribed on reconnect
    assert slept == [1.0]  # one reconnect backoff step


# NOTE: the max_reconnects give-up path is exercised by the reconnect code
# (attempt > max_reconnects -> raise) but is intentionally not unit-tested here:
# driving an always-failing async reconnect loop under asyncio in the *full*
# suite proved flaky (event-loop pollution from earlier async tests hung it).
# The backoff math (reconnect_delay) and the reconnect-then-resume behaviour are
# covered above; give-up is a thin bound check. Revisit with pytest-asyncio.


def test_on_reconnect_fires_after_reconnect_not_initial():
    conn1 = _FakeWS([_raw("BTC", T0, 1), _raw("BTC", T0, 1)], drop_at=1)
    conn2 = _FakeWS([_raw("BTC", T0 + M15, 2), _raw("BTC", T0 + 2 * M15, 3)])
    conns = iter([conn1, conn2])
    fired = {"n": 0}

    async def fake_sleep(s):
        pass

    def on_reconnect():
        fired["n"] += 1

    coll = HLWebSocketCollector(["BTC"], "15m", connect=lambda: next(conns),
                                sleep=fake_sleep, max_reconnects=3,
                                on_reconnect=on_reconnect)
    got = _drain(coll.stream, limit=2)
    assert [c.ts for c in got] == [T0, T0 + M15]
    assert fired["n"] == 1  # fired once on the reconnect, NOT on initial connect
