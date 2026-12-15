"""Golden / parity test on REAL market data (TASK-009, P1 deployment gate).

Runs EMA-RSI end-to-end over a committed fixture of **real Binance klines**
(BTC+ETH, 5m, UTC 2026-06-27 — fully closed, immutable, sha256-pinned by Data in
tests/fixtures/store/MANIFEST.md) through the real ParquetStore + feed + engine +
SimBroker + Guardian + metrics path.

Two guarantees:
- **honest-on-real-numbers**: the backtest produces a stable golden metric set on
  real prices (a regression in the engine/strategy shifts these -> test fails);
- **determinism**: the same real data + config yields a byte-identical run twice.

The fixture is real, immutable data, so the golden numbers below are reproducible.
If the fixture is absent (shallow checkout), the test skips rather than failing.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from hlbot.backtest.runner import BacktestConfig, run_and_report, run_backtest
from hlbot.data.feed import BacktestDataFeed
from hlbot.data.store import ParquetStore
from hlbot.risk.guardian import Guardian
from hlbot.risk.manager import RiskManager
from hlbot.strategies.ema_rsi import EmaRsiStrategy

_FIXTURE_ROOT = Path("tests/fixtures/store")
_SID = "golden"


def _require_fixture():
    if not (_FIXTURE_ROOT / "binance" / "BTC" / "5m").exists():
        pytest.skip("real-data fixture not present (tests/fixtures/store)")


def _feed():
    store = ParquetStore(str(_FIXTURE_ROOT))
    return BacktestDataFeed(store, "binance", ["BTC", "ETH"], "5m")


def _run():
    guardian = Guardian(200.0)
    cfg = BacktestConfig(session_id=_SID, starting_equity=10_000.0,
                         taker_bps=4.5, slippage_bps=2.0, timeframe="5m")
    return run_backtest(feed=_feed(), strategy=EmaRsiStrategy(),
                        risk=RiskManager(guardian, session_id=_SID),
                        guardian=guardian, config=cfg)


def test_fixture_loads_real_bars_no_gaps():
    _require_fixture()
    store = ParquetStore(str(_FIXTURE_ROOT))
    btc = store.read("binance", "BTC", "5m")
    eth = store.read("binance", "ETH", "5m")
    assert len(btc) == 288 and len(eth) == 288       # full UTC day of 5m bars
    assert btc["close"].iloc[0] > 1000               # real BTC price, not synthetic
    feed = _feed()
    list(feed.stream())
    assert feed.gap_report() == []                   # contiguous real data


def test_ema_rsi_golden_metrics_on_real_data():
    _require_fixture()
    out = _run()
    assert out.result.bars == 576                    # 288 BTC + 288 ETH merged
    assert len(out.result.equity_curve) == 288       # one sample per shared ts
    m = out.metrics
    # Golden snapshot — pinned to the immutable fixture. A drift here means the
    # engine/strategy math changed; re-bless only with an intended change.
    assert m.final_equity == pytest.approx(9790.520236, rel=1e-6)
    assert m.num_trades == 17
    assert m.win_rate == pytest.approx(0.117647, rel=1e-4)
    assert m.profit_factor == pytest.approx(0.129874, rel=1e-4)
    assert m.max_drawdown == pytest.approx(0.021659, rel=1e-4)
    assert m.total_return == pytest.approx(-0.020948, rel=1e-4)


def test_real_data_run_is_deterministic():
    _require_fixture()
    a, b = _run(), _run()
    assert a.result.equity_curve == b.result.equity_curve
    assert a.result.final_equity == b.result.final_equity
    assert [(f.ts, f.price, f.qty, f.fee) for f in a.result.fills] == \
           [(f.ts, f.price, f.qty, f.fee) for f in b.result.fills]


def test_real_data_writes_report(tmp_path):
    _require_fixture()
    guardian = Guardian(200.0)
    cfg = BacktestConfig(session_id=_SID, taker_bps=4.5, slippage_bps=2.0, timeframe="5m")
    out = run_and_report(feed=_feed(), strategy=EmaRsiStrategy(),
                         risk=RiskManager(guardian, session_id=_SID),
                         guardian=guardian, config=cfg, out_dir=tmp_path, name="real")
    for p in out.report_paths.values():
        assert p.exists()


# ----------------- funding_fade end-to-end via the funding seam (TASK-011, #015)
# The funding seam lets a needs_funding strategy run through the real CLI path
# (run_from_config) with a FundingProvider injected into BOTH strategy and broker.
# Previously funding_fade could not run e2e at all; this proves the seam end to end
# on the real fixture: it trades on the funding z-score AND accrues funding on the
# position, deterministically.
_STEP_5M = 300_000


class _SawtoothFunding:
    """Deterministic varying funding (sawtooth) so the z-score hits extremes."""

    def funding_rate(self, symbol, ts):
        return (int(ts) // _STEP_5M % 40) * 0.0002


def _ff_config():
    return {
        "universe": ["BTC", "ETH"], "timeframe": "5m",
        "data": {"store": {"path": str(_FIXTURE_ROOT)}},
        "execution": {"fees": {"taker_bps": 4.5}, "slippage_bps": 2.0},
        "guardian": {"session_risk_budget_usd": 200.0},
        "strategy": {"name": "funding_fade",
                     "params": {"lookback": 20, "z_entry": 1.0, "z_exit": 0.3}},
    }


def test_funding_fade_runs_e2e_via_funding_seam(tmp_path):
    _require_fixture()
    from hlbot.backtest.runner import run_from_config

    out = run_from_config(_ff_config(), out_dir=tmp_path, session_id="ff",
                          funding_provider=_SawtoothFunding(), name="ff")
    assert out.result.bars == 576
    assert len(out.result.fills) > 0            # trades on the funding signal
    assert out.broker.funding_paid != 0.0       # funding accrued on the position
    for p in out.report_paths.values():
        assert p.exists()


def test_funding_fade_e2e_is_deterministic(tmp_path):
    _require_fixture()
    from hlbot.backtest.runner import run_from_config

    a = run_from_config(_ff_config(), out_dir=tmp_path / "a", session_id="ff",
                        funding_provider=_SawtoothFunding(), name="ff")
    b = run_from_config(_ff_config(), out_dir=tmp_path / "b", session_id="ff",
                        funding_provider=_SawtoothFunding(), name="ff")
    assert a.result.equity_curve == b.result.equity_curve
    assert a.result.final_equity == b.result.final_equity


def test_funding_seam_fails_fast_without_provider_or_dates(tmp_path):
    # needs_funding strategy with no provider and no dates must raise, not run wrong.
    _require_fixture()
    from hlbot.backtest.runner import run_from_config

    with pytest.raises(ValueError):
        run_from_config(_ff_config(), out_dir=tmp_path, session_id="ff")  # no provider, no start/end
