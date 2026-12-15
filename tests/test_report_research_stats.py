"""Tests for research stats (PSR/DSR) surfaced in the backtest report (SESSION-005,
PM req). PSR(P[true SR>0]) is computed for every run (sample-quality); the Deflated
Sharpe is added only when trial_sharpes are supplied (n_trials = QA's per-strategy
multiple-testing budget, never hardcoded). Wires the canonical
hlbot.backtest.deflated_sharpe into report extras — additive, default PSR-only."""
from __future__ import annotations

from hlbot.backtest.report import research_stats


def test_psr_only_when_no_trials():
    pnls = [12.0, 15.0, -4.0, 9.0, 11.0, 7.0, -2.0, 8.0]
    stats = research_stats(pnls)
    assert "PSR (P[true SR>0])" in stats
    assert any("Sharpe (per-trade" in k for k in stats)
    # no trial data -> no Deflated Sharpe rows
    assert not any("DSR" in k for k in stats)
    assert not any("research-clear" in k for k in stats)


def test_psr_above_half_for_positive_edge():
    pnls = [10.0, 12.0, 9.0, 11.0, 13.0, 8.0, 10.0]  # consistently positive
    psr = float(research_stats(pnls)["PSR (P[true SR>0])"])
    assert psr > 0.5


def test_dsr_added_with_trial_sharpes_and_deflates():
    # noisy series (moderate Sharpe) so PSR isn't saturated at 1.0 and deflation shows
    pnls = [10.0, -8.0, 12.0, -5.0, 9.0, -7.0, 11.0, 4.0, -3.0, 6.0]
    trials = [0.05, 0.12, 0.18, 0.09, 0.22, 0.15, 0.03, 0.20]
    stats = research_stats(pnls, trial_sharpes=trials, n_trials=70)
    assert any("DSR" in k for k in stats)
    assert stats["n_trials"] == "70"
    assert "research-clear (DSR>0.95)" in stats
    # deflating by SR0>0 (70 trials) lowers DSR below the naive PSR>0
    psr = float(stats["PSR (P[true SR>0])"])
    dsr = float(next(v for k, v in stats.items() if k.startswith("DSR")))
    assert dsr < psr


def test_too_few_trades_is_empty():
    assert research_stats([5.0]) == {}
    assert research_stats([]) == {}


def test_build_report_extras_auto_includes_psr():
    # integration: every run's report extras carries PSR (default, no trials)
    from hlbot.backtest.runner import build_report_extras

    class _Broker:
        starting_equity = 10_000.0
        fees_paid = 0.0
        funding_paid = 0.0
        def equity(self):
            return 10_050.0

    class _Result:
        halted = False
        fills = []
        trade_pnls = [10.0, 12.0, 9.0, 11.0, 13.0]

    class _Out:
        broker = _Broker()
        result = _Result()

    extras = build_report_extras(_Out())
    assert "PSR (P[true SR>0])" in extras
    assert "DSR (P[SR>SR0], multiple-testing)" not in extras  # default off
