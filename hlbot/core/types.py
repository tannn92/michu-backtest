"""Shared value types — the leaf module of the whole system.

This module has **no internal dependencies** so it can be imported everywhere
without risk of circular imports. The dependency direction is intentionally:

    risk.guardian  ->  core.types
    core.engine    ->  risk.guardian  ->  core.types

That is why ``GuardianVerdict`` and ``PortfolioSnapshot`` live *here* (decided in
SESSION-001 consensus, decisions.md #012): Guardian is a pure decider over a
``PortfolioSnapshot`` and returns a ``GuardianVerdict`` — both must be importable
by ``risk`` without ``risk`` importing ``core.engine``.

All money values are in quote currency (USD/USDC). All timestamps are integer
**milliseconds, UTC**, and (for candles) refer to the bar's **open** time.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

__all__ = [
    "Side",
    "OHLCV_COLUMNS",
    "EFFORT_COLUMNS",
    "Candle",
    "Signal",
    "Order",
    "Position",
    "Fill",
    "PortfolioSnapshot",
    "GuardianAction",
    "GuardianVerdict",
]


class Side(Enum):
    """Direction of a position / order.

    ``LONG`` means *buy* to open, ``SHORT`` means *sell* to open. ``FLAT`` is a
    valid **signal** (= want no exposure) but is **invalid on an ``Order``** — a
    close is expressed as an opposite-side ``reduce_only`` order.
    """

    LONG = "long"
    SHORT = "short"
    FLAT = "flat"

    @property
    def sign(self) -> int:
        """+1 for LONG, -1 for SHORT, 0 for FLAT — for PnL/exposure math."""
        return {Side.LONG: 1, Side.SHORT: -1, Side.FLAT: 0}[self]

    def opposite(self) -> "Side":
        """LONG<->SHORT; FLAT stays FLAT. Used to build closing orders."""
        if self is Side.LONG:
            return Side.SHORT
        if self is Side.SHORT:
            return Side.LONG
        return Side.FLAT


# Canonical column order for an OHLCV DataFrame (Data feed + Context.history()).
OHLCV_COLUMNS = ["ts", "open", "high", "low", "close", "volume"]

# Modern-effort columns carried in a PARALLEL aux frame (Context.features()), kept OUT of
# OHLCV_COLUMNS/Candle so the OHLCV path stays pure. Aligned bar-close, read-≤-current (see
# docs/AUX-FRAME-CONTRACT.md). Data's effort store uses the same 8 names + a leading "ts".
# ls_ratio/taker_ratio are carried but NOT scored in footprint v1 (pre-reg §1).
EFFORT_COLUMNS = ["cvd", "cvd_delta", "oi", "oi_value", "oi_delta", "funding", "ls_ratio", "taker_ratio"]


@dataclass(frozen=True)
class Candle:
    """One OHLCV bar. ``ts`` = bar OPEN time, integer ms UTC."""

    symbol: str
    ts: int
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    volume: float

    def as_row(self) -> dict:
        """Row dict keyed by ``OHLCV_COLUMNS`` (for building DataFrames)."""
        return {
            "ts": self.ts,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }


@dataclass(frozen=True)
class Signal:
    """A strategy's *decision* for a bar — never an order.

    ``strength`` is a conviction in ``[0, 1]`` (clamped on construction); Risk
    turns it into a sized order. ``side == FLAT`` means "no exposure desired".

    ``stop_loss`` / ``take_profit`` / ``limit_price`` are optional **suggestions**
    (decision #016, the SMC seam): a structure-aware strategy may propose explicit
    levels (e.g. SL beyond a liquidity sweep, a resting limit at an order block).
    They are advisory — Risk remains the authority and may clamp them to the risk
    budget or override with config. ``limit_price`` maps to ``Order.price`` (a
    resting limit); ``None`` everywhere == the original market-at-next-open path.
    """

    side: Side
    strength: float = 1.0
    reason: str = ""
    stop_loss: float | None = None
    take_profit: float | None = None
    limit_price: float | None = None
    # Trend-ride exit (PM wyckoff-trailing-exit): when ``trail_atr_k`` is set the broker
    # ratchets the stop behind the running extreme by ``trail_atr_k * trail_atr`` (the ATR
    # snapshot at entry) and ignores ``take_profit``. None => fixed-bracket exit (default).
    trail_atr_k: float | None = None
    trail_atr: float | None = None

    def __post_init__(self) -> None:
        clamped = min(1.0, max(0.0, float(self.strength)))
        # frozen dataclass -> bypass the immutability for the normalized value.
        object.__setattr__(self, "strength", clamped)
        # Levels, when given, are prices and must be positive (sign/ordering
        # relative to entry is Risk/strategy's concern, not the type's).
        for name in ("stop_loss", "take_profit", "limit_price"):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"Signal.{name} must be > 0 when set, got {value!r}")


@dataclass
class Order:
    """An instruction to the broker. ``price is None`` => market order.

    ``side`` must not be ``FLAT``. A close = opposite side + ``reduce_only=True``.
    ``session_id`` tags the order against the $200 Session Risk Budget.
    """

    symbol: str
    side: Side
    qty: float
    price: float | None = None
    reduce_only: bool = False
    stop_loss: float | None = None
    take_profit: float | None = None
    session_id: str | None = None
    id: str | None = None
    ts: int | None = None
    # Resting-limit expiry (decision #016): drop the order once a bar's ts passes
    # this. None => rests until filled or cancelled. Ignored for market orders.
    expire_ts: int | None = None
    # Trailing-stop exit (PM wyckoff-trailing-exit): when set, the broker ratchets the stop
    # behind the running extreme by ``trail_atr_k * trail_atr`` and ignores ``take_profit``.
    # None => fixed-bracket exit (default; keeps every existing order's behaviour identical).
    trail_atr_k: float | None = None
    trail_atr: float | None = None

    def __post_init__(self) -> None:
        if self.side is Side.FLAT:
            raise ValueError("Order.side cannot be FLAT (use opposite side + reduce_only to close)")
        if self.qty <= 0:
            raise ValueError(f"Order.qty must be > 0, got {self.qty!r}")

    @property
    def is_market(self) -> bool:
        return self.price is None


@dataclass
class Position:
    """An open position. ``unrealized_pnl`` is recomputed from ``mark_price``."""

    symbol: str
    side: Side
    qty: float
    entry_price: float
    mark_price: float | None = None
    entry_ts: int | None = None
    unrealized_pnl: float = 0.0
    session_id: str | None = None
    # Active protective levels (read-only view for the dashboard); the broker's
    # stop book is the source of truth, so these reflect the current SL/TP.
    stop_loss: float | None = None
    take_profit: float | None = None
    # -- per-position cost attribution (true-pnl-2026-08 DEFECT 5) -------------
    # The books used to carry costs ONLY as broker-level totals, so every paper
    # position row reached Postgres with entry_fee/exit_fee/funding_paid = 0 and the
    # dashboard rendered the paper books GROSS of every fee (live/overview.py folds
    # these three columns). The broker now attributes each fill's fee + each bar's
    # funding accrual to the position that incurred it, so the row the dashboard
    # reads is net-of-cost. Defaults keep every existing construction site valid.
    entry_fee: float = 0.0
    entry_role: str | None = None   # "maker" | "taker" (the entry fill's role)
    funding_paid: float = 0.0       # cumulative carry on THIS position; +ve = cost

    def update_mark(self, mark_price: float) -> float:
        """Set ``mark_price`` and recompute/return ``unrealized_pnl`` (quote)."""
        self.mark_price = mark_price
        self.unrealized_pnl = self.side.sign * (mark_price - self.entry_price) * self.qty
        return self.unrealized_pnl


@dataclass(frozen=True)
class Fill:
    """An executed trade. ``price`` already includes slippage; ``fee`` >= 0.

    ``realized_pnl`` is the PnL booked by *this* fill (non-zero only when the
    fill reduces/closes an existing position), net of nothing — ``fee`` is a
    separate field the Portfolio subtracts.
    """

    symbol: str
    side: Side
    qty: float
    price: float
    fee: float
    ts: int
    order_id: str | None = None
    reduce_only: bool = False
    session_id: str | None = None
    realized_pnl: float = 0.0
    # "maker" (resting-limit fill) or "taker" (market / SL-TP / emergency close). The
    # broker stamps this to match the rate it charged in ``fee`` — one SSOT role<->fee.
    role: str = "taker"

    def __post_init__(self) -> None:
        if self.fee < 0:
            raise ValueError(f"Fill.fee must be >= 0, got {self.fee!r}")


@dataclass(frozen=True)
class PortfolioSnapshot:
    """Input to the Guardian — already **filtered to one ``session_id``**.

    ``realized_pnl`` includes fees + funding for this session's closed flow.
    ``positions`` carry an up-to-date ``mark_price`` so ``unrealized_pnl`` is MTM.
    """

    session_id: str | None
    realized_pnl: float
    positions: tuple[Position, ...] = ()

    @property
    def unrealized_pnl(self) -> float:
        return sum(p.unrealized_pnl for p in self.positions)

    @property
    def net_pnl(self) -> float:
        """Realized + unrealized; negative == underwater for the session."""
        return self.realized_pnl + self.unrealized_pnl


class GuardianAction(Enum):
    """Actuation steps the engine/live-runner performs on a Guardian breach."""

    CANCEL_SESSION = "cancel_session"  # cancel all pending session orders
    CLOSE_SESSION = "close_session"    # market-close all session positions
    SAFE_HALT = "safe_halt"            # stop accepting new signals (latched)


@dataclass(frozen=True)
class GuardianVerdict:
    """Output of the pure Guardian decider over a ``PortfolioSnapshot``.

    ``net_loss`` is the session loss as a **positive magnitude** (0 when flat or
    in profit). ``breached`` is True once ``net_loss`` exceeds the budget; the
    Guardian latches it. ``actions`` is what the engine must actuate.
    """

    net_loss: float
    breached: bool
    actions: tuple[GuardianAction, ...] = field(default_factory=tuple)
