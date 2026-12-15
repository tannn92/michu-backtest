"""Per-model demotion lifecycle — pure decider (decision #029, mocha parity).

Layered risk (#029) has FOUR distinct scopes; this module owns the **per-model**
one: a model's cumulative net loss is capped at its **capacity** (``allocation_usd``).
When the loss exceeds capacity the model is **demoted** ``live -> inactive`` exactly
like a mocha leader (``src/lifecycle.rs::check_and_inactivate``):

- a LIVE model still holding open positions is **deferred** — we do NOT force-close
  (positions keep their SL/TP and drain naturally); the flip to INACTIVE is finalized
  once the model reaches flat (``reconcile`` / next step). The intent is persisted as
  ``desired_status='inactive'`` so it survives a restart.
- a flat (or PAPER) model is inactivated immediately — closing flat positions is a
  no-op, so there is nothing to drain.

This is a **pure decider** (no I/O, deterministic) — the same separation as the
Guardian (#012): this decides, the PortfolioRunner actuates. It is deliberately
distinct from the **session** $200 budget (Guardian, scope #3) and the per-trade 1R
(RiskManager, scope #1): per-model loss-vs-capacity is its own accounting.
"""
from __future__ import annotations

from enum import Enum


class ModelStatus(str, Enum):
    """Lifecycle state of a model (mocha LeaderStatus parity)."""

    LIVE = "live"
    PAPER = "paper"
    INACTIVE = "inactive"


class DemotionAction(str, Enum):
    """What the runner should do with a model this evaluation."""

    NONE = "none"           # within capacity (or already inactive) — nothing to do
    DEMOTE_NOW = "demote_now"  # over cap and flat/paper — flip to INACTIVE immediately
    DEFER = "defer"         # over cap, LIVE and holding positions — drain first, persist desired_status


def status_from_config(
    enabled: bool = True, gated: bool = True, desired_status: str | None = None
) -> ModelStatus:
    """Derive a model's INITIAL lifecycle status from the config-store row (#028/#030).

    Precedence (most-restrictive wins, so a persisted demote survives restart):
    a persisted ``desired_status='inactive'`` OR ``enabled=False`` => INACTIVE; an
    un-gated model (not yet through backtest->paper->#014) => PAPER; otherwise LIVE.
    """
    if (desired_status or "").lower() == "inactive" or not enabled:
        return ModelStatus.INACTIVE
    if not gated:
        return ModelStatus.PAPER
    return ModelStatus.LIVE


def scope_pnl(realized_pnl: float, unrealized_pnl: float) -> float:
    """Net PnL for the model's capacity scope = realized + unrealized (mocha
    ``scope_pnl``). Negative when the model is net-losing."""
    return float(realized_pnl) + float(unrealized_pnl)


def evaluate_demotion(
    status: ModelStatus, model_scope_pnl: float, capacity_usd: float, is_flat: bool
) -> DemotionAction:
    """Pure per-model demotion decision (mirrors mocha ``check_and_inactivate``).

    The capacity is a **loss** cap: breach when the cumulative net loss
    (``-scope_pnl``) meets or exceeds ``capacity_usd``. An already-INACTIVE model is
    idempotent (NONE). A breaching LIVE model with open positions DEFERs (drain first);
    a flat or PAPER model demotes now.
    """
    if status is ModelStatus.INACTIVE:
        return DemotionAction.NONE
    loss = -scope_pnl(model_scope_pnl, 0.0)  # model_scope_pnl already = realized+unrealized
    if loss < float(capacity_usd):
        return DemotionAction.NONE
    if status is ModelStatus.LIVE and not is_flat:
        return DemotionAction.DEFER
    return DemotionAction.DEMOTE_NOW
