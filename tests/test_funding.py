"""SimBroker funding accrual — correctness, sign, parity (decision #013).

Funding is safety-relevant: it is folded into ``equity()`` so the Guardian's
$200 budget sees it (just like fees). These tests pin the sign convention (long
pays / short receives a positive HL rate), the default-OFF baseline (no provider
=> byte-identical to pre-funding behavior), and determinism.
"""
from __future__ import annotations

from hlbot.brokers.sim import SimBroker
from hlbot.core.types import Candle, Order, Side
from hlbot.data.funding import FlatFundingProvider

SID = "FUND"


def _candle(ts, price, symbol="BTC", tf="1h"):
    return Candle(symbol, ts, tf, price, price, price, price, 1.0)


def _open_long(broker, qty=1.0, price=100.0, symbol="BTC"):
    broker.submit(Order(symbol, Side.LONG, qty, session_id=SID))
    broker.fill_pending(_candle(0, price, symbol))


def test_no_provider_means_zero_funding_baseline():
    # Default (no provider) and an explicit zero-rate provider must agree exactly:
    # funding is off, equity reflects only price PnL.
    a = SimBroker(starting_equity=10_000.0)
    b = SimBroker(starting_equity=10_000.0, funding_provider=FlatFundingProvider(0.0))
    for br in (a, b):
        _open_long(br)
        for ts in (60_000, 120_000):
            br.mark(_candle(ts, 100.0))
    assert a.funding_paid == 0.0
    assert b.funding_paid == 0.0
    assert a.equity() == b.equity()


def test_long_pays_positive_funding():
    br = SimBroker(starting_equity=10_000.0, funding_provider=FlatFundingProvider(0.01))
    _open_long(br, qty=1.0, price=100.0)
    eq_before = br.equity()
    br.mark(_candle(60_000, 100.0))      # 1h bar, notional 100, rate 1% -> pay 1.0
    assert br.funding_paid > 0.0          # long pays
    assert br.equity() < eq_before        # equity reduced by funding
    assert br.funding_paid == 0.01 * 100.0 * 1.0   # rate*notional*hours(1h)


def test_short_receives_positive_funding():
    br = SimBroker(starting_equity=10_000.0, funding_provider=FlatFundingProvider(0.01))
    br.submit(Order("BTC", Side.SHORT, 1.0, session_id=SID))
    br.fill_pending(_candle(0, 100.0))
    br.mark(_candle(60_000, 100.0))
    assert br.funding_paid < 0.0          # short receives (negative paid)
    assert br.equity() > 10_000.0


def test_funding_prorates_by_timeframe():
    one_h = SimBroker(funding_provider=FlatFundingProvider(0.01))
    one_m = SimBroker(funding_provider=FlatFundingProvider(0.01))
    _open_long(one_h)
    _open_long(one_m)
    one_h.mark(_candle(60_000, 100.0, tf="1h"))
    one_m.mark(_candle(60_000, 100.0, tf="1m"))
    # 1m bar charges 1/60th of the hourly funding.
    assert one_m.funding_paid == one_h.funding_paid / 60.0


def test_funding_is_deterministic():
    def run():
        br = SimBroker(funding_provider=FlatFundingProvider(0.005))
        _open_long(br, qty=2.0, price=100.0)
        for ts in (60_000, 120_000, 180_000):
            br.mark(_candle(ts, 100.0 + ts / 60_000))
        return br.funding_paid, br.equity()
    assert run() == run()
