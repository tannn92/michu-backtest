"""Tests for the Guardian — the $200 Session Risk Budget decider (spec §4.2).

The Guardian is the most safety-critical component. It is a PURE decider over a
``PortfolioSnapshot`` (decisions.md #012): no broker calls, no I/O, no clock. The
engine/live-runner actuates the verdict's actions. These tests pin:

- net_loss = positive loss magnitude (0 when flat/in profit), realized + MTM;
- breach at ``net_loss >= budget`` (spec: "net loss ≥ cap");
- the LATCH: once breached, ``halted`` stays True for the session even if the
  snapshot later recovers (no new opens ever again this session);
- actions = (CANCEL_SESSION, CLOSE_SESSION, SAFE_HALT) in that order;
- purity: evaluating a non-breach snapshot has no side effects;
- the budget cannot be mutated after construction (guardrail is sacred).
"""
from __future__ import annotations

import pytest

from hlbot.core.types import (
    GuardianAction,
    PortfolioSnapshot,
    Position,
    Side,
)
from hlbot.risk.guardian import Guardian

SID = "SESSION-TEST"
FULL_ACTIONS = (
    GuardianAction.CANCEL_SESSION,
    GuardianAction.CLOSE_SESSION,
    GuardianAction.SAFE_HALT,
)


def snap(realized=0.0, positions=()):
    return PortfolioSnapshot(session_id=SID, realized_pnl=realized, positions=tuple(positions))


def long_pos(entry, mark, qty=1.0):
    p = Position(symbol="BTC", side=Side.LONG, qty=qty, entry_price=entry, session_id=SID)
    p.update_mark(mark)
    return p


# --- fresh state -----------------------------------------------------------


def test_fresh_guardian_not_halted():
    g = Guardian(budget_usd=200.0)
    assert g.halted is False
    assert g.allows_open() is True


def test_default_budget_is_200():
    assert Guardian(budget_usd=200.0).budget_usd == 200.0


def test_no_dollar_cap_budget_honoured():
    """Owner directive 2026-07-02: the $200 immutable ceiling is REMOVED. Any loss
    cap passed (legacy budget_usd alias) is honoured as-is — no clamp."""
    assert Guardian(budget_usd=500.0).budget_usd == 500.0
    assert Guardian(budget_usd=100_000.0).budget_usd == 100_000.0
    assert Guardian(budget_usd=150.0).budget_usd == 150.0
    # non-positive still rejected
    with pytest.raises(ValueError):
        Guardian(budget_usd=0.0)


# --- no breach -------------------------------------------------------------


def test_profit_snapshot_no_loss_no_breach():
    g = Guardian(budget_usd=200.0)
    v = g.evaluate(snap(realized=150.0))
    assert v.net_loss == 0.0
    assert v.breached is False
    assert v.actions == ()
    assert g.halted is False


def test_loss_below_cap_no_breach():
    g = Guardian(budget_usd=200.0)
    v = g.evaluate(snap(realized=-199.99))
    assert v.net_loss == pytest.approx(199.99)
    assert v.breached is False
    assert v.actions == ()
    assert g.halted is False
    assert g.allows_open() is True


# --- breach ----------------------------------------------------------------


def test_loss_exactly_at_cap_breaches():
    """spec §4.2: breach at net loss >= cap (inclusive)."""
    g = Guardian(budget_usd=200.0)
    v = g.evaluate(snap(realized=-200.0))
    assert v.net_loss == 200.0
    assert v.breached is True
    assert v.actions == FULL_ACTIONS
    assert g.halted is True
    assert g.allows_open() is False


def test_loss_above_cap_breaches_with_actions_in_order():
    g = Guardian(budget_usd=200.0)
    v = g.evaluate(snap(realized=-250.0))
    assert v.breached is True
    assert v.actions == FULL_ACTIONS
    # order matters: cancel pending, then close positions, then halt
    assert [a.value for a in v.actions] == ["cancel_session", "close_session", "safe_halt"]


def test_breach_via_unrealized_mark_to_market():
    """Drawdown between signals (unrealized) must trip the cap (decision #012)."""
    g = Guardian(budget_usd=200.0)
    # long 1 BTC entry 1000, mark 760 => unrealized -240
    v = g.evaluate(snap(realized=0.0, positions=[long_pos(1000.0, 760.0)]))
    assert v.net_loss == pytest.approx(240.0)
    assert v.breached is True
    assert g.halted is True


def test_breach_via_realized_plus_unrealized_combined():
    g = Guardian(budget_usd=200.0)
    # realized -120 + unrealized -100 = -220 net
    v = g.evaluate(snap(realized=-120.0, positions=[long_pos(1000.0, 900.0)]))
    assert v.net_loss == pytest.approx(220.0)
    assert v.breached is True


# --- the latch -------------------------------------------------------------


def test_latch_stays_halted_after_recovery():
    """Once breached, halted latches True even if a later snapshot recovers."""
    g = Guardian(budget_usd=200.0)
    g.evaluate(snap(realized=-250.0))  # breach
    assert g.halted is True

    v2 = g.evaluate(snap(realized=500.0))  # fully recovered / in profit
    assert g.halted is True  # LATCHED
    assert v2.breached is True  # latched view -> engine keeps blocking opens
    assert v2.net_loss == 0.0  # current snapshot has no loss
    assert v2.actions == ()  # not currently breached -> nothing to re-actuate
    assert g.allows_open() is False


def test_still_underwater_re_emits_actions():
    """If still breached on a later bar, actions are re-emitted (safe re-actuate)."""
    g = Guardian(budget_usd=200.0)
    g.evaluate(snap(realized=-250.0))
    v2 = g.evaluate(snap(realized=-260.0))
    assert v2.breached is True
    assert v2.actions == FULL_ACTIONS


# --- purity / determinism --------------------------------------------------


def test_non_breach_evaluate_is_side_effect_free():
    g = Guardian(budget_usd=200.0)
    v1 = g.evaluate(snap(realized=-50.0))
    v2 = g.evaluate(snap(realized=-50.0))
    assert v1 == v2
    assert g.halted is False


def test_configurable_budget():
    g = Guardian(budget_usd=50.0)
    assert g.evaluate(snap(realized=-49.0)).breached is False
    assert g.evaluate(snap(realized=-50.0)).breached is True


# --- guardrail is sacred ---------------------------------------------------


def test_budget_cannot_be_mutated():
    """No code path (incl. PM) may raise the cap at runtime — read-only."""
    g = Guardian(budget_usd=200.0)
    with pytest.raises(AttributeError):
        g.budget_usd = 1000.0  # type: ignore[misc]


def test_invalid_budget_rejected():
    with pytest.raises(ValueError):
        Guardian(budget_usd=0.0)
    with pytest.raises(ValueError):
        Guardian(budget_usd=-10.0)


def test_force_halt_latches_and_blocks_opens():
    """Explicit latch (restart-persistence re-assert / kill-switch / fail-closed):
    force_halt() sets the SAFE-HALT latch outside the per-bar breach check, blocks
    new opens, and is idempotent. One-way: there is no runtime un-halt."""
    g = Guardian(budget_usd=200.0)
    assert g.halted is False and g.allows_open() is True
    g.force_halt()
    assert g.halted is True and g.allows_open() is False
    g.force_halt()  # idempotent
    assert g.halted is True


def test_force_halt_does_not_touch_budget():
    """force_halt latches halted only — the immutable cap is untouched."""
    g = Guardian(budget_usd=200.0)
    g.force_halt()
    assert g.budget_usd == 200.0
