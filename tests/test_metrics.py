"""Tests for hlbot.backtest.metrics — written test-first (TDD).

Metrics operate only on an equity curve (mark-to-market equity per bar) and a
list of realized per-trade PnLs, so they are independent of the final shared
type shapes still under consensus.
"""
import math

import pytest

from hlbot.backtest import metrics as M


# ---------------------------------------------------------------- max_drawdown
def test_max_drawdown_basic():
    # peak 120 then trough 90 -> (120-90)/120 = 0.25
    assert M.max_drawdown([100, 120, 90, 110]) == pytest.approx(0.25)


def test_max_drawdown_monotonic_increasing_is_zero():
    assert M.max_drawdown([100, 110, 120, 130]) == pytest.approx(0.0)


def test_max_drawdown_short_curve_is_zero():
    assert M.max_drawdown([100]) == 0.0
    assert M.max_drawdown([]) == 0.0


# -------------------------------------------------------------------- win_rate
def test_win_rate_half():
    assert M.win_rate([10, -5, 20, -3]) == pytest.approx(0.5)


def test_win_rate_empty_is_zero():
    assert M.win_rate([]) == 0.0


# --------------------------------------------------------------- profit_factor
def test_profit_factor_basic():
    # gross profit 30, gross loss 10 -> 3.0
    assert M.profit_factor([10, 20, -5, -5]) == pytest.approx(3.0)


def test_profit_factor_no_losses_is_inf():
    assert M.profit_factor([10, 20]) == math.inf


def test_profit_factor_no_trades_is_zero():
    assert M.profit_factor([]) == 0.0


# ----------------------------------------------------------------- expectancy
def test_expectancy_is_mean_pnl():
    assert M.expectancy([10, -5, 20, -3]) == pytest.approx(5.5)


def test_expectancy_empty_is_zero():
    assert M.expectancy([]) == 0.0


# --------------------------------------------------------------------- sharpe
def test_sharpe_zero_variance_is_zero():
    # constant per-bar return -> std 0 -> defined as 0.0 (no div-by-zero)
    assert M.sharpe([0.1, 0.1, 0.1], periods_per_year=1) == 0.0


def test_sharpe_known_value_unannualized():
    # returns mean=0.0125, sample std (ddof=1)=0.0170783 -> 0.73192
    r = [0.01, 0.02, -0.01, 0.03]
    assert M.sharpe(r, periods_per_year=1) == pytest.approx(0.73192, abs=1e-4)


def test_sharpe_annualization_scales_by_sqrt_periods():
    r = [0.01, 0.02, -0.01, 0.03]
    base = M.sharpe(r, periods_per_year=1)
    assert M.sharpe(r, periods_per_year=4) == pytest.approx(base * 2.0, abs=1e-6)


def test_sharpe_too_few_returns_is_zero():
    assert M.sharpe([0.01], periods_per_year=1) == 0.0
    assert M.sharpe([], periods_per_year=1) == 0.0


# ---------------------------------------------------------- returns_from_equity
def test_returns_from_equity():
    out = M.returns_from_equity([100, 110, 99])
    assert out == pytest.approx([0.1, -0.1])


def test_returns_from_equity_short():
    assert M.returns_from_equity([100]) == []


# ------------------------------------------------------------ periods_per_year
def test_periods_per_year_known_timeframes():
    assert M.periods_per_year("1m") == pytest.approx(525600)
    assert M.periods_per_year("5m") == pytest.approx(105120)
    assert M.periods_per_year("1h") == pytest.approx(8760)
    assert M.periods_per_year("1d") == pytest.approx(365)


def test_periods_per_year_bad_timeframe_raises():
    with pytest.raises(ValueError):
        M.periods_per_year("banana")


# ------------------------------------------------------------- compute_metrics
def test_compute_metrics_aggregates():
    m = M.compute_metrics(
        equity_curve=[1000, 1010, 1005, 1030],
        trade_pnls=[10, -5, 25],
        timeframe="1h",
    )
    assert m.start_equity == pytest.approx(1000)
    assert m.final_equity == pytest.approx(1030)
    assert m.total_return == pytest.approx(0.03)
    assert m.num_trades == 3
    assert m.win_rate == pytest.approx(2 / 3)
    assert m.profit_factor == pytest.approx(7.0)  # 35 / 5
    assert m.expectancy == pytest.approx(10.0)  # 30 / 3
    assert m.max_drawdown == pytest.approx(5 / 1010)  # dip 1010->1005
    assert math.isfinite(m.sharpe)


def test_compute_metrics_empty_is_safe():
    m = M.compute_metrics(equity_curve=[], trade_pnls=[], timeframe="1m")
    assert m.num_trades == 0
    assert m.total_return == 0.0
    assert m.max_drawdown == 0.0
    assert m.sharpe == 0.0
    assert m.as_dict()["num_trades"] == 0


# -- sharpe_per_period (non-annualized SR; DSR math lives in deflated_sharpe.py) --


def test_sharpe_per_period_matches_unannualized():
    rets = [0.01, 0.02, -0.005, 0.015, 0.008]
    n = len(rets)
    mean = sum(rets) / n
    var = sum((r - mean) ** 2 for r in rets) / (n - 1)
    expected = mean / math.sqrt(var)
    assert M.sharpe_per_period(rets) == pytest.approx(expected)


def test_sharpe_per_period_too_few_is_zero():
    assert M.sharpe_per_period([0.01]) == 0.0
    assert M.sharpe_per_period([]) == 0.0
