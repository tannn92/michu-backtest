"""Tests for the optional EventSink emission (decision #021, TASK-019)."""
from __future__ import annotations


from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import Engine
from hlbot.core.events import (
    EquitySnapshot,
    EventSink,
    FillEvent,
    GuardianEvent,
    NullSink,
    OrderSubmitted,
    PositionSnapshot,
)
from hlbot.core.strategy import Strategy
from hlbot.core.types import (
    Candle,
    GuardianAction,
    GuardianVerdict,
    Order,
    Side,
    Signal,
)

SID = "S"


class _RecordingSink:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)

    def of(self, cls):
        return [e for e in self.events if isinstance(e, cls)]


def _feed(rows, symbol="BTC", step=60_000):
    candles = []
    for i, p in enumerate(rows):
        o, h, low, c = p if isinstance(p, tuple) else (p, p, p, p)
        candles.append(Candle(symbol, i * step, "1m", o, h, low, c, 1.0))

    class _F:
        def stream(self):
            return iter(candles)

    return _F(), candles


class GoLongOnce(Strategy):
    def __init__(self):
        self._fired = False

    def on_bar(self, candle, ctx):
        if not self._fired:
            self._fired = True
            return Signal(Side.LONG)
        return Signal(Side.FLAT)


class FixedRisk:
    def evaluate(self, signal, ctx):
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, 1.0, session_id=SID)]


class NullGuardian:
    halted = False

    def evaluate(self, snapshot):
        return GuardianVerdict(0.0, False, ())


class LimitGuardian:
    def __init__(self, limit=200.0):
        self.limit = limit
        self._halted = False

    @property
    def halted(self):
        return self._halted

    def evaluate(self, snapshot):
        loss = -snapshot.net_pnl
        if loss >= self.limit:
            self._halted = True
        if self._halted:
            return GuardianVerdict(max(loss, 0.0), True,
                                   (GuardianAction.CANCEL_SESSION, GuardianAction.CLOSE_SESSION,
                                    GuardianAction.SAFE_HALT))
        return GuardianVerdict(max(loss, 0.0), False, ())


def _engine(broker, guardian, feed, sink=None, risk=None):
    return Engine(strategy=GoLongOnce(), risk=risk or FixedRisk(), broker=broker,
                  guardian=guardian, feed=feed, session_id=SID, timeframe="1m", sink=sink)


def test_null_sink_is_noop():
    NullSink().emit(object())  # must not raise


def test_recording_sink_object_is_an_event_sink():
    assert isinstance(_RecordingSink(), EventSink)


def test_emits_order_fill_equity_position_events():
    feed, candles = _feed([100.0, 110.0, 110.0])
    sink = _RecordingSink()
    _engine(SimBroker(starting_equity=10_000.0), NullGuardian(), feed, sink=sink).run()
    # one order submitted on bar0, filled on bar1
    assert len(sink.of(OrderSubmitted)) == 1
    assert len(sink.of(FillEvent)) == 1
    # equity + position snapshots once per bar
    assert len(sink.of(EquitySnapshot)) == len(candles)
    assert len(sink.of(PositionSnapshot)) == len(candles)
    # the fill event carries the actual Fill
    assert sink.of(FillEvent)[0].fill.symbol == "BTC"


def test_emits_guardian_event_on_breach():
    feed, _ = _feed([
        100.0,
        (100, 100, 100, 100),
        (100, 100, 50, 50),   # MTM loss breaches the cap
        (50, 50, 50, 50),
    ])
    sink = _RecordingSink()
    eng = _engine(SimBroker(starting_equity=10_000.0), LimitGuardian(200.0), feed,
                  sink=sink, risk=FixedRiskQty(5.0))
    eng.run()
    gev = sink.of(GuardianEvent)
    assert gev and gev[0].breached is True
    assert GuardianAction.CLOSE_SESSION in gev[0].actions


class FixedRiskQty:
    def __init__(self, qty):
        self.qty = qty

    def evaluate(self, signal, ctx):
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, self.qty, session_id=SID)]


def test_default_no_sink_changes_nothing():
    """No sink => identical result to before (deterministic, #001)."""
    feed1, _ = _feed([100.0, 110.0, 120.0])
    feed2, _ = _feed([100.0, 110.0, 120.0])
    a = _engine(SimBroker(starting_equity=10_000.0), NullGuardian(), feed1).run()
    b = _engine(SimBroker(starting_equity=10_000.0), NullGuardian(), feed2, sink=_RecordingSink()).run()
    # attaching a sink must not change the trading outcome
    assert a.equity_curve == b.equity_curve
    assert a.final_equity == b.final_equity
    assert [f.price for f in a.fills] == [f.price for f in b.fills]
