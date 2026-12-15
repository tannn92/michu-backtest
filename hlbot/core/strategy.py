"""Strategy ABC + Context — the contract concrete strategies are written against.

A ``Strategy`` makes a **pure decision** per bar: ``on_bar(candle, ctx) -> Signal``.
It never places orders and never mutates state — Risk turns the ``Signal`` into a
sized ``Order``, the engine routes it to a ``Broker``. This keeps backtest and
live identical (decision #001) and strategies trivially unit-testable.

``Context`` is the read-only market+account view handed to ``on_bar``:
- ``history(symbol, lookback?)`` -> a rolling OHLCV ``DataFrame`` (decision #011,
  ``history_window=1500`` bars, single base timeframe; columns = ``OHLCV_COLUMNS``).
- ``position(symbol)`` / ``equity()`` / ``now`` for account + clock.
- ``Context.from_candles(...)`` factory builds one directly from candles so a
  strategy can be tested without the engine.

Warm-up (decision #011): while ``len(history) < strategy.warmup`` the engine emits
``Signal(FLAT)`` without calling ``on_bar``; concrete strategies may also guard.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque

import numpy as np
import pandas as pd

from hlbot.core.types import EFFORT_COLUMNS, OHLCV_COLUMNS, Candle, Position, Signal


def _as_float(v) -> float:
    """Coerce an effort value to float, mapping a missing/``None`` metric (e.g. OI predating its
    history) to NaN rather than crashing or fabricating a zero."""
    return float("nan") if v is None else float(v)

__all__ = ["Context", "Strategy", "PortfolioStrategy"]

DEFAULT_HISTORY_WINDOW = 1500


class Context:
    """Rolling per-symbol OHLCV history + account snapshot for one bar.

    Internally each symbol's bars are kept in a ``deque(maxlen=history_window)``
    of row dicts (O(1) append, auto-trim); ``history()`` materializes them into a
    fresh ``DataFrame`` so callers can never mutate the engine's buffers.
    """

    def __init__(
        self,
        *,
        history_window: int = DEFAULT_HISTORY_WINDOW,
        now: int = 0,
        equity: float = 0.0,
        positions: dict[str, Position] | None = None,
    ) -> None:
        self.history_window = history_window
        self.now = now
        self._equity = equity
        self._positions: dict[str, Position] = dict(positions or {})
        self._bars: dict[str, deque] = {}
        # Parallel per-symbol EFFORT rows (CVD/OI/funding), appended in LOCKSTEP with candles so
        # aux row k ↔ candle row k. Empty unless the feed supplies effort (research/backtest only).
        self._effort: dict[str, deque] = {}
        # The candle currently being processed (Signal carries no symbol, so Risk
        # reads the target symbol from here in evaluate(signal, ctx)).
        self.last_candle: Candle | None = None

    # -- mutation (engine-only) ------------------------------------------------

    def append(self, candle: Candle, effort: dict | None = None) -> None:
        """Append a bar to its symbol's rolling buffer and advance ``now``.

        ``effort`` (optional) is a dict of ``EFFORT_COLUMNS`` values for THIS bar; when the feed
        supplies it, it is buffered in lockstep so ``features()`` stays 1:1 aligned with
        ``history()``. Missing keys / absent effort degrade to NaN (never fabricated)."""
        buf = self._bars.get(candle.symbol)
        if buf is None:
            buf = deque(maxlen=self.history_window)
            self._bars[candle.symbol] = buf
        buf.append(candle.as_row())
        # Effort buffer stays in LOCKSTEP: once a symbol has ANY effort row, every later append
        # adds exactly one row (a NaN row when effort is absent) so the aux buffer never desyncs
        # from the candle buffer under intermittent effort (e.g. OI ~2020+, funding ~2019+ gaps).
        ebuf = self._effort.get(candle.symbol)
        if effort is not None:
            if ebuf is None:
                ebuf = deque(maxlen=self.history_window)
                self._effort[candle.symbol] = ebuf
            ebuf.append({c: _as_float(effort.get(c)) for c in EFFORT_COLUMNS})
        elif ebuf is not None:
            ebuf.append({c: np.nan for c in EFFORT_COLUMNS})
        self.now = candle.ts
        self.last_candle = candle

    @property
    def last_symbol(self) -> str | None:
        return self.last_candle.symbol if self.last_candle is not None else None

    def set_equity(self, equity: float) -> None:
        self._equity = equity

    def set_positions(self, positions: dict[str, Position]) -> None:
        self._positions = dict(positions)

    # -- read-only view (strategy-facing) -------------------------------------

    def history(self, symbol: str, lookback: int | None = None) -> pd.DataFrame:
        """Rolling OHLCV ``DataFrame`` (columns = ``OHLCV_COLUMNS``), oldest first.

        Returns the most recent ``lookback`` bars (all if ``None``). Unknown
        symbols yield an empty, correctly-columned frame. The result is a copy.
        """
        buf = self._bars.get(symbol)
        if not buf:
            return pd.DataFrame(columns=OHLCV_COLUMNS)
        rows = list(buf)
        if lookback is not None:
            rows = rows[-lookback:]
        return pd.DataFrame(rows, columns=OHLCV_COLUMNS)

    def features(self, symbol: str, lookback: int | None = None) -> pd.DataFrame:
        """Rolling EFFORT ``DataFrame`` (columns = ``EFFORT_COLUMNS``), oldest first, 1:1 aligned
        with ``history(symbol, lookback)``. When the feed supplied no effort for ``symbol`` this
        returns an all-NaN frame of the matching length (features degrade to neutral — the scorer
        drops NaN terms and never fires a scored entry without its CVD term). Always a copy."""
        n = self.bar_count(symbol)
        if lookback is not None:
            n = min(n, lookback)
        ebuf = self._effort.get(symbol)
        rows = list(ebuf) if ebuf else []
        if lookback is not None:
            rows = rows[-lookback:]
        # Right-align to exactly ``n`` rows so aux row k ↔ candle row k: effort rows always
        # correspond to the MOST RECENT bars (buffers append in lockstep), so pad NaN at the
        # FRONT if effort started later than the candle history, and trim the oldest if longer.
        nan_row = {c: np.nan for c in EFFORT_COLUMNS}
        if len(rows) < n:
            rows = [dict(nan_row) for _ in range(n - len(rows))] + rows
        elif len(rows) > n:
            rows = rows[-n:]
        if not rows:
            return pd.DataFrame(columns=EFFORT_COLUMNS)
        return pd.DataFrame(rows, columns=EFFORT_COLUMNS)

    def bar_count(self, symbol: str) -> int:
        """Number of bars currently buffered for ``symbol`` (cheap warm-up check)."""
        buf = self._bars.get(symbol)
        return len(buf) if buf else 0

    def symbols(self) -> list[str]:
        """Symbols that currently have buffered history (multi-symbol strategies)."""
        return list(self._bars.keys())

    def position(self, symbol: str) -> Position | None:
        return self._positions.get(symbol)

    def equity(self) -> float:
        return self._equity

    # -- factory ---------------------------------------------------------------

    @classmethod
    def from_candles(
        cls,
        candles: list[Candle],
        *,
        positions: dict[str, Position] | None = None,
        equity: float = 0.0,
        history_window: int = DEFAULT_HISTORY_WINDOW,
    ) -> "Context":
        """Build a Context from a flat list of candles (test/backtest seeding)."""
        ctx = cls(history_window=history_window, equity=equity, positions=positions)
        for candle in candles:
            ctx.append(candle)
        return ctx


class Strategy(ABC):
    """Base class for trading strategies. Implement ``on_bar``.

    ``warmup`` is the minimum number of bars of history required before the
    strategy's signal is meaningful; the engine emits FLAT until it is reached.
    """

    name: str = "strategy"

    @property
    def warmup(self) -> int:
        return 0

    @abstractmethod
    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        """Return the desired exposure for ``candle.symbol`` this bar. Pure."""
        raise NotImplementedError


class PortfolioStrategy(ABC):
    """Multi-symbol strategy (decision #018): sees ALL symbols at a timestamp and
    emits coordinated target weights — for cross-sectional momentum (rank N coins,
    long top / short bottom) and pairs stat-arb, which a per-symbol ``Strategy``
    cannot express.

    ``decide(ctx)`` is called **once per portfolio-bar** (all of the universe's
    symbols at one timestamp), unlike ``Strategy.on_bar`` which fires per symbol. It
    returns ``dict[symbol] -> target_weight`` — a desired exposure per symbol as a
    fraction of the model's allocation (e.g. dollar-neutral: ``sum(longs) == sum(-shorts)``,
    weights in ``[-1, 1]``). It is a **pure decision**: Risk's ``PortfolioRiskManager``
    turns weights into sized, dollar-neutral orders. Reuses the same broker + Guardian
    as the per-symbol path (decision #001). Return ``{}`` while warming up.
    """

    name: str = "portfolio_strategy"

    @property
    def warmup(self) -> int:
        return 0

    @abstractmethod
    def decide(self, ctx: Context) -> dict:
        """Return ``{symbol: target_weight}`` for this portfolio-bar. Pure."""
        raise NotImplementedError
