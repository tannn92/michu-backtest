"""Engine robustness across a data gap (hardening, QA P2).

A real feed can have missing candles (exchange downtime, collector gaps). The
feed layer *detects* gaps and never fabricates bars (test_data_feed); this checks
the **engine** degrades gracefully when its stream simply skips bars: it must run
without error, see only the bars that exist (no fabricated/NaN bars in Context),
and keep one equity sample per real timestamp.
"""
from __future__ import annotations

from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import Engine
from hlbot.core.strategy import Strategy
from hlbot.core.types import Candle, Order, Side, Signal
from hlbot.risk.guardian import Guardian

SID = "GAP"


class _AlwaysLong(Strategy):
    @property
    def warmup(self):
        return 3

    def on_bar(self, candle, ctx):
        # touch history so a fabricated/NaN bar would surface as an error
        h = ctx.history(candle.symbol)
        assert h["close"].notna().all()
        return Signal(Side.LONG if len(h) % 5 == 0 else Side.FLAT)


class _FixedRisk:
    def evaluate(self, signal, ctx):
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, 1.0, session_id=SID)]


def _gapped_feed():
    # bars 0..9 contiguous, then a gap (10..19 missing), then 20..29.
    ts = list(range(10)) + list(range(20, 30))
    candles = [Candle("BTC", t * 60_000, "1m", 100.0 + t, 100.0 + t + 0.5,
                      100.0 + t - 0.5, 100.0 + t, 1.0) for t in ts]

    class _F:
        def stream(self):
            return iter(candles)
    return _F(), len(candles)


def test_engine_runs_across_a_gap_without_fabricating_bars():
    feed, n = _gapped_feed()
    broker = SimBroker(starting_equity=10_000.0)
    eng = Engine(strategy=_AlwaysLong(), risk=_FixedRisk(), broker=broker,
                 guardian=Guardian(200.0), feed=feed, session_id=SID, timeframe="1m")
    res = eng.run()
    # every real bar processed; no fabricated bars added across the gap.
    assert res.bars == n
    # one equity sample per distinct timestamp (20 real bars, all distinct ts).
    assert len(res.equity_curve) == n
    # timestamps are strictly increasing with the gap preserved (no filler ts).
    times = [ts for ts, _ in res.equity_curve]
    assert times == sorted(times)
    assert (20 * 60_000) in times and (10 * 60_000) not in times


def test_engine_handles_single_bar_feed():
    # degenerate stream: a strategy warming up never trades, engine still finalizes.
    candle = Candle("BTC", 0, "1m", 100, 100, 100, 100, 1.0)

    class _F:
        def stream(self):
            return iter([candle])

    broker = SimBroker(starting_equity=10_000.0)
    eng = Engine(strategy=_AlwaysLong(), risk=_FixedRisk(), broker=broker,
                 guardian=Guardian(200.0), feed=_F(), session_id=SID, timeframe="1m")
    res = eng.run()
    assert res.bars == 1
    assert res.final_equity == broker.equity()
