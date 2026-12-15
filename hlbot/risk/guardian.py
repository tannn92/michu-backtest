"""Guardian — per-model max-drawdown (no-blow-up) enforcer.

**Owner directive 2026-07-02: the fixed $200 Session Risk Budget is REMOVED.** The
only money safety net now is a **maximum drawdown** rule: *a model must not draw
down more than ``max_drawdown_pct`` of its starting/allocated equity* (default
**1.0 = 100%**, i.e. never let equity go negative / blow up). Set a smaller pct for
a more conservative model.

The Guardian is the **outermost** money safety net, independent of per-trade
stop-losses. It is a **pure decider**: given a ``PortfolioSnapshot`` (already
filtered to one ``session_id``) it returns a ``GuardianVerdict``. It performs **no
broker calls, no I/O, and reads no clock** — the engine / live-runner is the
*actuator* that executes the verdict's actions (cancel pending → close positions →
SAFE-HALT). This split keeps the Guardian trivially unit-testable with no mocks,
which is why it is the one component with a *mandatory* QA review before live
(decision #014).

Two-layer wiring (decision #012):
- (a) **pre-trade gate** — ``RiskManager`` calls :meth:`allows_open` (= not halted)
  before emitting any opening order;
- (b) **per-bar net** — the engine calls :meth:`evaluate` every bar post-MTM and
  actuates ``verdict.actions`` on breach.

Latch semantics: once the drawdown reaches the cap, :attr:`halted` latches ``True``
for the rest of the session — even if a later snapshot recovers — so no new position
is ever opened again this session. ``actions`` are emitted on **every bar the
*current* snapshot is breached** (so a failed/partial close re-actuates), and are
empty once the snapshot is no longer underwater while ``halted`` stays latched.
"""
from __future__ import annotations

from hlbot.core.types import (
    GuardianAction,
    GuardianVerdict,
    PortfolioSnapshot,
)

# The full actuation sequence, in the order the engine must perform it
# (spec §4.2): cancel pending session orders, market-close session positions,
# then stop accepting new signals.
_BREACH_ACTIONS = (
    GuardianAction.CANCEL_SESSION,
    GuardianAction.CLOSE_SESSION,
    GuardianAction.SAFE_HALT,
)

# Default drawdown ceiling: 100% of starting equity = liquidate before equity can
# go negative (no blow-up). Owner directive 2026-07-02 replaced the old fixed
# $200 budget with this relative, per-model rule.
DEFAULT_MAX_DRAWDOWN_PCT = 1.0


class Guardian:
    """Pure decider for the per-model max-drawdown cap. See module docstring.

    Breach when the session's net loss reaches ``starting_equity * max_drawdown_pct``
    (default 100% of the model's allocation). ``budget_usd`` is kept as a read-only
    alias for that loss threshold (USD) so display/snapshot code is unchanged.
    """

    def __init__(self, budget_usd: float | None = None, *,
                 starting_equity: float | None = None,
                 max_drawdown_pct: float = DEFAULT_MAX_DRAWDOWN_PCT) -> None:
        # Legacy alias: ``budget_usd=B`` (positional or keyword) sets the loss cap
        # directly — equivalent to ``starting_equity=B`` at 100% drawdown (identical
        # breach threshold). Kept so existing call sites/tests that passed a dollar cap
        # still work after the $200-budget removal; new code should pass
        # ``starting_equity`` + ``max_drawdown_pct``.
        if budget_usd is not None and starting_equity is None:
            starting_equity = budget_usd
            max_drawdown_pct = 1.0
        if starting_equity is None:
            raise ValueError("provide starting_equity (or legacy budget_usd)")
        se = float(starting_equity)
        if se <= 0:
            raise ValueError(f"starting_equity must be > 0, got {starting_equity!r}")
        pct = float(max_drawdown_pct)
        # (0, 1]: 100% is total loss; more than 100% would mean allowing negative
        # equity, which is exactly what this guard exists to prevent.
        if not (0.0 < pct <= 1.0):
            raise ValueError(f"max_drawdown_pct must be in (0, 1], got {max_drawdown_pct!r}")
        self._starting_equity = se
        self._max_drawdown_pct = pct
        self._loss_cap = se * pct
        self._halted = False

    @property
    def budget_usd(self) -> float:
        """The loss threshold in quote currency (= starting_equity × max_drawdown_pct).

        Kept under the old name so display/snapshot code (dashboard, run summary,
        state JSON) is unchanged; it now means the max-drawdown loss cap, not a
        fixed $200 budget."""
        return self._loss_cap

    @property
    def max_drawdown_pct(self) -> float:
        """The drawdown ceiling as a fraction of starting equity (default 1.0)."""
        return self._max_drawdown_pct

    @property
    def starting_equity(self) -> float:
        """The model's starting/allocated equity the drawdown is measured against."""
        return self._starting_equity

    @property
    def halted(self) -> bool:
        """Latched SAFE-HALT flag: True once the drawdown cap was ever breached."""
        return self._halted

    def allows_open(self) -> bool:
        """Pre-trade gate consulted by RiskManager: may a new open be placed?"""
        return not self._halted

    def force_halt(self) -> None:
        """Latch SAFE-HALT explicitly, outside the per-bar ``evaluate`` breach check.

        Two callers, one invariant: restart-persistence re-asserts a halt that was
        latched before a process restart (so a model killed at its drawdown cap can
        never resume trading — #014), and the resume path fails CLOSED here when a
        persisted state file exists but can't be read (unknown state ⇒ don't trade).
        One-way by design: this can only SET the latch — there is deliberately no
        ``resume``/un-halt. Idempotent."""
        self._halted = True

    def evaluate(self, snapshot: PortfolioSnapshot) -> GuardianVerdict:
        """Decide on the current session snapshot. Pure; latches ``halted``.

        ``net_loss`` is the loss as a positive magnitude (0 when flat or in profit).
        A breach is ``net_loss >= starting_equity * max_drawdown_pct`` (inclusive).
        """
        # net_pnl < 0 means underwater; express loss as a positive magnitude.
        net_loss = max(0.0, -snapshot.net_pnl)
        current_breach = net_loss >= self._loss_cap

        # Latch: a breach this bar (or any prior bar) halts the session for good.
        self._halted = self._halted or current_breach

        actions = _BREACH_ACTIONS if current_breach else ()
        return GuardianVerdict(
            net_loss=net_loss,
            breached=self._halted,
            actions=actions,
        )
