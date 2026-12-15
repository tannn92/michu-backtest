"""Structural contracts (typing.Protocol) the engine programs against.

These mirror the interfaces agreed in decisions.md (#012, FINAL §"Interfaces").
They exist purely for type-checking + documentation from *core*'s side — the
concrete implementers (Data's ``DataFeed``/HL broker, Risk's ``RiskManager`` and
``Guardian``, core's own ``SimBroker``) satisfy them **structurally** and need not
import this module. This keeps the dependency graph acyclic and ownership clean.
"""
from __future__ import annotations

from typing import Iterator, Protocol, runtime_checkable

from hlbot.core.types import (
    Candle,
    Fill,
    GuardianVerdict,
    Order,
    PortfolioSnapshot,
    Position,
    Signal,
)

# Forward ref only for typing; Context lives in core.strategy.
Context = "hlbot.core.strategy.Context"


@runtime_checkable
class DataFeed(Protocol):
    def stream(self) -> Iterator[Candle]: ...


@runtime_checkable
class Strategy(Protocol):
    @property
    def warmup(self) -> int: ...
    def on_bar(self, candle: Candle, ctx) -> Signal: ...


@runtime_checkable
class RiskManager(Protocol):
    def evaluate(self, signal: Signal, ctx) -> list[Order]: ...


@runtime_checkable
class Guardian(Protocol):
    @property
    def halted(self) -> bool: ...
    def evaluate(self, snapshot: PortfolioSnapshot) -> GuardianVerdict: ...


@runtime_checkable
class Broker(Protocol):
    def submit(self, order: Order) -> None: ...
    def fill_pending(self, candle: Candle) -> list[Fill]: ...
    def fill_resting(self, candle: Candle) -> list[Fill]: ...
    def process_stops(self, candle: Candle) -> list[Fill]: ...
    def mark(self, candle: Candle) -> None: ...
    def positions(self, session_id: str | None = None) -> list[Position]: ...
    def equity(self) -> float: ...
    def cancel_all(self, session_id: str | None = None) -> int: ...
    def close_all(self, candle: Candle, session_id: str | None = None) -> list[Fill]: ...
