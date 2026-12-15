"""Tests for the per-model demotion lifecycle decider (decision #029)."""
from __future__ import annotations

from hlbot.core.lifecycle import (
    DemotionAction,
    ModelStatus,
    evaluate_demotion,
    scope_pnl,
    status_from_config,
)


def test_scope_pnl_is_realized_plus_unrealized():
    assert scope_pnl(-30.0, -5.0) == -35.0
    assert scope_pnl(10.0, -3.0) == 7.0


def test_within_capacity_is_none():
    # loss 50 < capacity 200 -> nothing to do
    assert evaluate_demotion(ModelStatus.LIVE, -50.0, 200.0, is_flat=False) is DemotionAction.NONE


def test_profitable_model_is_none():
    assert evaluate_demotion(ModelStatus.LIVE, +120.0, 200.0, is_flat=False) is DemotionAction.NONE


def test_live_over_cap_with_open_positions_defers():
    # loss 220 >= capacity 200, LIVE, not flat -> drain first
    assert evaluate_demotion(ModelStatus.LIVE, -220.0, 200.0, is_flat=False) is DemotionAction.DEFER


def test_live_over_cap_but_flat_demotes_now():
    assert evaluate_demotion(ModelStatus.LIVE, -220.0, 200.0, is_flat=True) is DemotionAction.DEMOTE_NOW


def test_paper_over_cap_demotes_now_even_if_not_flat():
    # paper never defers — closing paper positions is harmless
    assert evaluate_demotion(ModelStatus.PAPER, -300.0, 200.0, is_flat=False) is DemotionAction.DEMOTE_NOW


def test_exactly_at_capacity_breaches():
    assert evaluate_demotion(ModelStatus.LIVE, -200.0, 200.0, is_flat=True) is DemotionAction.DEMOTE_NOW


def test_already_inactive_is_idempotent():
    assert evaluate_demotion(ModelStatus.INACTIVE, -500.0, 200.0, is_flat=False) is DemotionAction.NONE


def test_capacity_is_per_model_not_session_200():
    # a model with a small capacity (50) demotes well before the $200 session budget
    assert evaluate_demotion(ModelStatus.LIVE, -60.0, 50.0, is_flat=True) is DemotionAction.DEMOTE_NOW
    # distinct scope: the same loss under a 200 capacity is fine
    assert evaluate_demotion(ModelStatus.LIVE, -60.0, 200.0, is_flat=True) is DemotionAction.NONE


# -- status_from_config (#030 loader-row -> initial status) --------------------

def test_status_from_config_defaults_live():
    assert status_from_config() is ModelStatus.LIVE


def test_status_from_config_disabled_is_inactive():
    assert status_from_config(enabled=False) is ModelStatus.INACTIVE


def test_status_from_config_ungated_is_paper():
    assert status_from_config(enabled=True, gated=False) is ModelStatus.PAPER


def test_status_from_config_persisted_demote_survives():
    # desired_status='inactive' wins even if enabled+gated (restart-safe)
    assert status_from_config(enabled=True, gated=True, desired_status="inactive") is ModelStatus.INACTIVE
