"""Engine event stream → optional operational sink (decision #021, TASK-019).

The engine emits typed operational events (orders / fills / position snapshots /
Guardian events / equity snapshots) to an **optional** ``EventSink``. Default is
``None`` → nothing is emitted, so a backtest stays deterministic, offline and
side-effect-free (decision #001 — the trading logic is byte-identical whether or
not a sink is attached). In live, Risk wires a ``PostgresSink`` (writes via Data's
DAL) so the dashboard + audit have durable history; the events here are the
contract that sink consumes. The engine itself stays **pure of any DB knowledge**.

These are *audit/observability* events, not control flow: the exchange remains the
source of truth for positions; Postgres is the operational log, not authoritative
state (decision #021).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from hlbot.core.types import Fill, GuardianAction, Order, Position

__all__ = [
    "OrderSubmitted",
    "OrderCancelled",
    "FillEvent",
    "PositionSnapshot",
    "GuardianEvent",
    "EquitySnapshot",
    "EventSink",
    "NullSink",
]


@dataclass(frozen=True)
class OrderSubmitted:
    ts: int
    session_id: str | None
    order: Order


@dataclass(frozen=True)
class OrderCancelled:
    """An order left the book WITHOUT filling (Guardian cancel, explicit cancel, or a
    resting limit that expired). Audit only — ``orders.status`` used to read "new"
    forever (live-execution-audit M4), so a cancelled order was indistinguishable from a
    live one in the operational log."""

    ts: int
    session_id: str | None
    order_id: str
    reason: str = "cancelled"


@dataclass(frozen=True)
class FillEvent:
    ts: int
    session_id: str | None
    fill: Fill


@dataclass(frozen=True)
class PositionSnapshot:
    ts: int
    session_id: str | None
    positions: tuple[Position, ...]


@dataclass(frozen=True)
class GuardianEvent:
    ts: int
    session_id: str | None
    net_loss: float
    breached: bool
    actions: tuple[GuardianAction, ...]


@dataclass(frozen=True)
class EquitySnapshot:
    ts: int
    session_id: str | None
    equity: float


@runtime_checkable
class EventSink(Protocol):
    """Consumer of engine events. Implementers (e.g. a live PostgresSink) persist
    them; the engine only ever calls ``emit`` and never inspects the result."""

    def emit(self, event) -> None: ...


class NullSink:
    """Explicit no-op sink (same effect as ``sink=None``)."""

    def emit(self, event) -> None:
        return None
