"""Point & Figure (P&F) chart engine + signal model — campaign ``research/pnf-2026-09``.

P&F removes **time** and **small noise**: price is quantised into *boxes*, a column of X grows
while price makes new box-highs, a column of O grows while price makes new box-lows, and the
chart only turns when price retraces ``reversal`` boxes. A bar that does not move price a full
box changes nothing at all.

Everything here is **pure and causal**: every value at bar ``t`` is a function of bars ``<= t``
only (``tests/test_pnf.py`` asserts that appending future bars never changes a past column,
signal or trend-line state). No network, no wall clock, no RNG.

Frozen algorithm (``research/pnf-2026-09/PREREG.md`` §4, sha256 in ``PREREG.sha256``):

* **box size** is re-read **only when a new column starts** — history is never repainted.
  ``atr`` mode: ``box = k * ATR14`` on the same timeframe; ``pct`` mode: ``box = p * close``.
* **extension is checked before reversal** (classic rule; only matters in ``hl`` mode where one
  bar can do both).
* the **reversal test** uses the *current* column's box; the **extent** of the new column uses
  the *new* column's box. With a constant box this reduces exactly to the textbook algorithm.

Looks implemented: L1 double-top/bottom, L2 triple-top/bottom, L3 catapult, L4 signal reversal,
L5 45-degree trend line (long/flat state), L6 horizontal-count price objective.

**Lab status of this family is carried on the model itself** (``PnFModel.model_status_tag``) —
see ``CAMPAIGN_VERDICT`` below; it is the campaign's own verdict string, not a marketing label.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from hlbot.strategies.indicators import atr

from .models import LONG, SHORT, SignalModel

__all__ = [
    "CAMPAIGN_VERDICT", "X", "O", "Column", "PnFChart", "box_sizes", "build_pnf",
    "horizontal_count", "horizontal_count_prereg", "PnFModel",
]

# Verdict string written back after the campaign run (PREREG §9). Kept on the model so any
# caller reading a P&F signal also reads what the lab actually concluded about it.
CAMPAIGN_VERDICT = (
    "lab: KILL type 4 (pnf-2026-09) — P&F breakout = a Donchian breakout in disguise; "
    "the 45° trend line is dominated by SMA200 #014. Research code only, not tradeable."
)

X, O = "X", "O"          # noqa: E741 — "O" is the P&F column name, not the letter o
_EPS = 1e-9

LOOK_L1, LOOK_L2, LOOK_L3, LOOK_L4 = "L1", "L2", "L3", "L4"


@dataclass
class Column:
    """One P&F column. ``top``/``bottom`` are prices; ``box`` is fixed at column creation."""

    index: int
    direction: str            # X | O
    top: float
    bottom: float
    box: float
    n_boxes: int
    start_i: int              # bar index that created the column
    end_i: int                # bar index of its last update
    start_ts: int
    end_ts: int

    @property
    def extreme(self) -> float:
        """The price the column is 'pointing at' — top for X, bottom for O."""
        return self.top if self.direction == X else self.bottom


@dataclass
class PnFSignal:
    """A fired look. ``price`` is the level that was broken (the P&F signal price)."""

    i: int                    # bar index the look fired on
    ts: int
    look: str                 # L1 | L2 | L3 | L4
    side: str                 # LONG | SHORT
    col_index: int
    box: float
    level: float              # the broken column extreme
    price: float              # the current column extreme after the break
    objective: float          # horizontal-count objective (nan when w < 3)
    reason: str


@dataclass
class PnFChart:
    """Result of :func:`build_pnf` — columns, per-bar state, signals and the trend line."""

    columns: list[Column] = field(default_factory=list)
    signals: list[PnFSignal] = field(default_factory=list)
    bar_col: list[int] = field(default_factory=list)      # column index per bar (-1 before seed)
    bar_event: list[str] = field(default_factory=list)    # "" | seed | extend | reverse
    bar_line_state: list[str] = field(default_factory=list)   # "" | BULL | BEAR (L5)
    warmup_i: int = -1

    def signals_at(self, i: int) -> list[PnFSignal]:
        return [s for s in self.signals if s.i == i]

    def line_pos(self) -> list[float]:
        """L5 long/flat position per bar: 1.0 while BULL, 0.0 otherwise (decision at bar close)."""
        return [1.0 if s == "BULL" else 0.0 for s in self.bar_line_state]


def box_sizes(df: pd.DataFrame, *, mode: str = "atr", k: float = 1.0, pct: float = 0.01,
              atr_len: int = 14) -> pd.Series:
    """Causal per-bar box size (the box a column *would* use if it started at that bar).

    ``atr``: ``k * ATR(atr_len)`` (Wilder, bars <= t). ``pct``: ``pct * close``.
    ``fixed``: a constant box (``k``) — used by the unit tests to reproduce textbook charts.
    """
    if mode == "atr":
        return k * atr(df["high"], df["low"], df["close"], atr_len)
    if mode == "pct":
        return pct * df["close"].astype(float)
    if mode == "fixed":
        return pd.Series(float(k), index=df.index, dtype=float)
    raise ValueError(f"unknown box mode {mode!r}")


def _boxes_between(a: float, b: float, box: float) -> int:
    """Whole boxes in ``a - b`` (>= 0), epsilon-guarded against float noise."""
    return int(math.floor((a - b) / box + _EPS))


def horizontal_count_prereg(cols: list[Column], j: int, side: str, reversal: int) -> float:
    """The **literal** frozen PREREG §5-L6 rule, kept so FINDINGS can report how often it fires.

    It walks left from ``j-1`` while a column's ``[bottom, top]`` contains the *broken level*.
    Because a P&F reversal column always starts one box inside the previous extreme, a column
    can essentially never contain the level that the next same-direction column breaks — so this
    returns ``nan`` almost always. See DISCLOSURES D2.
    """
    if j < 2 or j >= len(cols):
        return float("nan")
    brk = cols[j]
    level = cols[j - 2].extreme
    w, base_lo, base_hi = 0, float("inf"), float("-inf")
    for m in range(j - 1, -1, -1):
        c = cols[m]
        if not (c.bottom - _EPS <= level <= c.top + _EPS):
            break
        w += 1
        base_lo, base_hi = min(base_lo, c.bottom), max(base_hi, c.top)
    if w < 3:
        return float("nan")
    span = w * reversal * brk.box
    return base_lo + span if side == LONG else base_hi - span


def horizontal_count(cols: list[Column], j: int, side: str, reversal: int,
                     max_width: int = 20) -> float:
    """Classic horizontal count for a breakout in column ``j`` (width x reversal x box).

    The base is measured at its **widest row**: over the last ``max_width`` columns before the
    breakout, find the box row touched by the longest *contiguous* run of columns ending at
    ``j-1``; ``w`` = that run's length (>= 3 required, else ``nan``). Objective =
    base low + ``w * reversal * box`` for a LONG (mirror for a SHORT).
    """
    if j < 1 or j >= len(cols):
        return float("nan")
    brk = cols[j]
    box = brk.box
    window = cols[max(0, j - max_width):j]
    if len(window) < 3 or not (box > 0):
        return float("nan")
    lo = min(c.bottom for c in window)
    hi = max(c.top for c in window)
    n_rows = min(int((hi - lo) / box) + 1, 300)
    best_w = 0
    for m in range(n_rows):
        r = lo + m * box
        run = 0
        for c in reversed(window):
            if c.bottom - _EPS <= r <= c.top + _EPS:
                run += 1
            else:
                break
        best_w = max(best_w, run)
    if best_w < 3:
        return float("nan")
    run_cols = window[len(window) - best_w:]
    span = best_w * reversal * box
    if side == LONG:
        return min(c.bottom for c in run_cols) + span
    return max(c.top for c in run_cols) - span


def build_pnf(df: pd.DataFrame, box: pd.Series, *, reversal: int = 3, source: str = "close",
              warmup: int = 30, min_cols: int = 6, line_scale: str = "arith") -> PnFChart:
    """Build the P&F chart and fire every look, causally, in one left-to-right pass.

    ``source``: ``close`` (primary; hi = lo = close) or ``hl`` (high/low).
    ``min_cols``: no look may fire until this many columns exist (kills any seed influence).
    ``line_scale``: L5 45-degree line geometry. ``arith`` (**frozen default**) moves one anchor
    box per column; ``geom`` moves one anchor box *as a percentage* per column — the log-scale
    line practitioners use on wide-range charts. ``geom`` is a DISCLOSED POST-HOC variant
    (DISCLOSURES D3) and never enters the frozen pass bar.
    """
    if source == "close":
        his = los = df["close"].astype(float).to_numpy()
    elif source == "hl":
        his = df["high"].astype(float).to_numpy()
        los = df["low"].astype(float).to_numpy()
    else:
        raise ValueError(f"unknown source {source!r}")
    ts = df["ts"].astype("int64").to_numpy()
    bx = pd.Series(box).astype(float).to_numpy()
    n = len(df)

    ch = PnFChart(bar_col=[-1] * n, bar_event=[""] * n, bar_line_state=[""] * n)
    cols = ch.columns
    sig_state = "NONE"                       # L4: standing P&F BUY/SELL
    l2_col: dict[str, int] = {}              # side -> column index of the last triple breakout
    fired: set[tuple[int, str, str]] = set()  # (col index, look, side) — once per column
    line_state, line_a, line_p, line_s, line_since = "", 0, 0.0, 0.0, 0

    def line_at(j: int) -> float:
        if line_scale == "geom" and line_p > 0:
            return line_p * (1.0 + line_s / line_p) ** (j - line_a)
        return line_p + line_s * (j - line_a)

    for i in range(n):
        b = bx[i]
        if not cols:
            if i < warmup or not (b > 0) or b != b:      # noqa: PLR0124 — NaN check
                continue
            cols.append(Column(0, X, los[i], los[i], float(b), 0, i, i, int(ts[i]), int(ts[i])))
            ch.warmup_i = i
            ch.bar_event[i] = "seed"
            ch.bar_col[i] = 0
            line_state, line_a = "BEAR", 0
            line_p, line_s, line_since = cols[0].top + cols[0].box, -cols[0].box, 0
            ch.bar_line_state[i] = line_state
            continue

        cur = cols[-1]
        event = ""
        hi, lo = his[i], los[i]
        if cur.direction == X:
            m = _boxes_between(hi, cur.top, cur.box)
            if m >= 1:
                cur.top += m * cur.box
                cur.n_boxes += m
                event = "extend"
            elif (cur.top - lo) >= reversal * cur.box - _EPS:
                nb = float(b) if (b > 0 and b == b) else cur.box      # noqa: PLR0124
                top2 = cur.top - cur.box
                m2 = max(1, _boxes_between(top2, lo, nb))
                cols.append(Column(cur.index + 1, O, top2, top2 - m2 * nb, nb, m2, i, i,
                                   int(ts[i]), int(ts[i])))
                event = "reverse"
        else:
            m = _boxes_between(cur.bottom, lo, cur.box)
            if m >= 1:
                cur.bottom -= m * cur.box
                cur.n_boxes += m
                event = "extend"
            elif (hi - cur.bottom) >= reversal * cur.box - _EPS:
                nb = float(b) if (b > 0 and b == b) else cur.box      # noqa: PLR0124
                bot2 = cur.bottom + cur.box
                m2 = max(1, _boxes_between(hi, bot2, nb))
                cols.append(Column(cur.index + 1, X, bot2 + m2 * nb, bot2, nb, m2, i, i,
                                   int(ts[i]), int(ts[i])))
                event = "reverse"

        cur = cols[-1]
        cur.end_i, cur.end_ts = i, int(ts[i])
        ch.bar_col[i] = cur.index
        ch.bar_event[i] = event

        # ---------------------------------------------------------------- looks
        if event and len(cols) >= min_cols:
            j = cur.index
            side = LONG if cur.direction == X else SHORT
            prev = cols[j - 2]
            broke_prev = (cur.top > prev.top + _EPS) if side == LONG \
                else (cur.bottom < prev.bottom - _EPS)
            if broke_prev and (j, LOOK_L1, side) not in fired:
                fired.add((j, LOOK_L1, side))
                obj = horizontal_count(cols, j, side, reversal)
                ch.signals.append(PnFSignal(
                    i, int(ts[i]), LOOK_L1, side, j, cur.box, prev.extreme, cur.extreme, obj,
                    f"P&F {'double-top' if side == LONG else 'double-bottom'} "
                    f"cột{j} box={cur.box:.6g} vượt {prev.extreme:.6g}"))
                if side == LONG and sig_state == "SELL":
                    fired.add((j, LOOK_L4, side))
                    ch.signals.append(PnFSignal(i, int(ts[i]), LOOK_L4, side, j, cur.box,
                                                prev.extreme, cur.extreme, obj,
                                                f"P&F bullish signal reversal cột{j}"))
                elif side == SHORT and sig_state == "BUY":
                    fired.add((j, LOOK_L4, side))
                    ch.signals.append(PnFSignal(i, int(ts[i]), LOOK_L4, side, j, cur.box,
                                                prev.extreme, cur.extreme, obj,
                                                f"P&F bearish signal reversal cột{j}"))
                sig_state = "BUY" if side == LONG else "SELL"

                # L2 triple: the two prior same-direction columns topped/bottomed level
                if j >= 4:
                    p2 = cols[j - 4]
                    tol = max(prev.box, p2.box)
                    level_eq = abs(prev.extreme - p2.extreme) <= tol + _EPS
                    beyond = (cur.top > p2.top + _EPS) if side == LONG \
                        else (cur.bottom < p2.bottom - _EPS)
                    if level_eq and beyond and (j, LOOK_L2, side) not in fired:
                        fired.add((j, LOOK_L2, side))
                        l2_col[side] = j
                        ch.signals.append(PnFSignal(
                            i, int(ts[i]), LOOK_L2, side, j, cur.box, p2.extreme, cur.extreme,
                            obj, f"P&F triple-{'top' if side == LONG else 'bottom'} cột{j}"))

                # L3 catapult: triple breakout in j-2, one pullback column, now beyond it
                src = l2_col.get(side)
                if src is not None and j == src + 2 and (j, LOOK_L3, side) not in fired:
                    ref = cols[src]
                    ok = (cur.top > ref.top + _EPS) if side == LONG \
                        else (cur.bottom < ref.bottom - _EPS)
                    if ok:
                        fired.add((j, LOOK_L3, side))
                        ch.signals.append(PnFSignal(
                            i, int(ts[i]), LOOK_L3, side, j, cur.box, ref.extreme, cur.extreme,
                            obj, f"P&F {'bullish' if side == LONG else 'bearish'} catapult "
                                 f"cột{j} trên breakout cột{src}"))

        # ---------------------------------------------------------------- L5 trend line
        if line_state == "BEAR" and cur.direction == X and cur.top > line_at(cur.index) + _EPS:
            # anchor = the low of the down-leg; if no O column exists yet (a chart that has
            # only ever risen) the leg start itself is the anchor — see DISCLOSURES D1.
            anchor = min((c for c in cols[line_since:] if c.direction == O),
                         key=lambda c: c.bottom, default=cols[line_since])
            line_state, line_a = "BULL", anchor.index
            line_p, line_s = anchor.bottom - anchor.box, anchor.box
            line_since = cur.index
        elif line_state == "BULL" and cur.direction == O \
                and cur.bottom < line_at(cur.index) - _EPS:
            anchor = max((c for c in cols[line_since:] if c.direction == X),
                         key=lambda c: c.top, default=cols[line_since])
            line_state, line_a = "BEAR", anchor.index
            line_p, line_s = anchor.top + anchor.box, -anchor.box
            line_since = cur.index
        ch.bar_line_state[i] = line_state

    return ch


class PnFModel(SignalModel):
    """Signal model emitting the P&F **L1 double-top/bottom** and **L3 catapult** breakouts.

    Carries the campaign verdict as its status tag (``CAMPAIGN_VERDICT``) — this family did not
    pass the lab's bar, and any consumer of the signal is told so by construction. With-trend
    gating and the structural SL/TP of :class:`~hlbot.signals.models.SignalModel` still apply.
    """

    name = "pnf_breakout"
    intervals = ("1h", "4h")
    warmup = 220

    def __init__(self, *, box_k: float = 1.0, reversal: int = 3, source: str = "close",
                 atr_box_len: int = 14, looks: tuple[str, ...] = (LOOK_L1, LOOK_L3),
                 **kw) -> None:
        super().__init__(**kw)
        self.box_k = box_k
        self.reversal = reversal
        self.source = source
        self.atr_box_len = atr_box_len
        self.looks = tuple(looks)

    @property
    def status_tag(self) -> str:
        return CAMPAIGN_VERDICT

    def _raw(self, symbol: str, interval: str, df: pd.DataFrame) -> tuple[str, str] | None:
        box = box_sizes(df, mode="atr", k=self.box_k, atr_len=self.atr_box_len)
        chart = build_pnf(df, box, reversal=self.reversal, source=self.source)
        last = len(df) - 1
        hits = [s for s in chart.signals_at(last) if s.look in self.looks]
        if not hits:
            return None
        s = min(hits, key=lambda x: self.looks.index(x.look))
        obj = "" if s.objective != s.objective else f", mục tiêu ngang {s.objective:.6g}"
        return s.side, f"{s.reason}{obj}"
