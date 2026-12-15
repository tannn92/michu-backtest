"""QA gatekeeper tests for the 4-layer risk model (decision #029).

Pins the scope separation that matters before real money:
  1. per-trade : 1R sizing — a stop-out loses ~risk_per_trade_pct of equity, no more.
  2. per-model : loss vs capacity -> demote (defer-until-flat for LIVE+open).
  3. per-session: the $200 Guardian is SESSION-scope ONLY — independent of, and not
     conflated with, per-model capacity demotion.
  4. immutability: $200 cap (covered in test_guardian_cap_immutable.py).
"""
from __future__ import annotations

from hlbot.core.lifecycle import DemotionAction, ModelStatus, evaluate_demotion
from hlbot.core.types import PortfolioSnapshot
from hlbot.risk.guardian import Guardian
from hlbot.risk.sizing import position_size_from_stop


# ---------------------------------------------------------------- 1. per-trade 1R
def test_per_trade_stop_out_loses_about_one_R():
    # equity 10k, risk 1% -> 1R = $100. Sized so hitting the stop loses ~$100.
    equity, risk_pct, entry, stop = 10_000.0, 1.0, 100.0, 98.0  # stop_distance = 2
    qty = position_size_from_stop(equity, entry, abs(entry - stop),
                                  risk_per_trade_pct=risk_pct, max_leverage=10)
    stop_out_loss = qty * abs(entry - stop)
    assert abs(stop_out_loss - equity * risk_pct / 100.0) < 1e-6   # == 1R ($100)


def test_per_trade_leverage_caps_1R_sizing():
    # a tiny stop would size huge for 1R; leverage cap bounds notional.
    qty = position_size_from_stop(10_000, 100, 0.001,
                                  risk_per_trade_pct=1.0, max_leverage=3)
    assert qty * 100 <= 10_000 * 3 + 1e-6


# ----------------------------------------------------------- 2. per-model demote
def test_per_model_defer_until_flat_then_demote():
    cap = 50.0
    # within capacity -> NONE
    assert evaluate_demotion(ModelStatus.LIVE, -40.0, cap, is_flat=True) is DemotionAction.NONE
    # over capacity, LIVE + holding -> DEFER (drain first, don't force-close)
    assert evaluate_demotion(ModelStatus.LIVE, -60.0, cap, is_flat=False) is DemotionAction.DEFER
    # over capacity, flat -> DEMOTE_NOW
    assert evaluate_demotion(ModelStatus.LIVE, -60.0, cap, is_flat=True) is DemotionAction.DEMOTE_NOW
    # paper over capacity -> demote now (no live positions to drain)
    assert evaluate_demotion(ModelStatus.PAPER, -60.0, cap, is_flat=False) is DemotionAction.DEMOTE_NOW
    # already inactive -> idempotent NONE
    assert evaluate_demotion(ModelStatus.INACTIVE, -999.0, cap, is_flat=True) is DemotionAction.NONE


# ------------------------------------------- 3. per-session $200 is SESSION-scope
def test_session_cap_and_model_capacity_are_independent_scopes():
    # A model whose capacity is $50 demotes at -$60, but a $200 session Guardian is
    # NOT breached by -$60 — the two scopes are independent (per-model != session).
    assert evaluate_demotion(ModelStatus.LIVE, -60.0, 50.0, is_flat=True) is DemotionAction.DEMOTE_NOW
    g = Guardian(budget_usd=200.0)
    assert g.evaluate(PortfolioSnapshot("S", realized_pnl=-60.0)).breached is False  # session fine

    # Conversely a -$200 session breach is session-scope; it does not need any model
    # to be over its own (larger) capacity to trip.
    assert g.evaluate(PortfolioSnapshot("S", realized_pnl=-200.0)).breached is True
    # a model with a big capacity ($500) is NOT demoted by the same -$200 (its scope ok)
    assert evaluate_demotion(ModelStatus.LIVE, -200.0, 500.0, is_flat=True) is DemotionAction.NONE
