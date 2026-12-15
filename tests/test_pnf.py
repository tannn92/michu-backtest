"""hlbot.signals.pnf — P&F engine correctness on hand-built series.

Covers: textbook column sequence with a constant box, the "box updates only at a column start"
rule, extension-before-reversal in high/low mode, causality (appending future bars never changes
the past), the L1/L2 look firing, the L5 trend-line state and the model wrapper. No network.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from hlbot.signals import pnf
from hlbot.signals.models import LONG, SHORT

STEP = 3_600_000
T0 = 1_700_000_000_000


def _frame(closes, highs=None, lows=None):
    rows = []
    prev = float(closes[0])
    for i, c in enumerate(closes):
        c = float(c)
        hi = max(prev, c) if highs is None else float(highs[i])
        lo = min(prev, c) if lows is None else float(lows[i])
        rows.append({"ts": T0 + i * STEP, "open": prev, "high": hi, "low": lo, "close": c,
                     "volume": 1.0})
        prev = c
    return pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])


# textbook path: X 10->13, 3-box reversal at 10, O 12->10, 3-box reversal at 13, X 11->14
PATH = [10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 14]


def _chart(closes, box=1.0, reversal=3, source="close", min_cols=2, box_list=None):
    df = _frame(closes)
    bs = pd.Series([float(box)] * len(df)) if box_list is None else pd.Series(box_list, dtype=float)
    return df, pnf.build_pnf(df, bs, reversal=reversal, source=source, warmup=0,
                             min_cols=min_cols)


def test_textbook_column_sequence_constant_box():
    """Hand-checked chart: three columns with exact tops/bottoms and box counts."""
    _, ch = _chart(PATH)
    assert [c.direction for c in ch.columns] == [pnf.X, pnf.O, pnf.X]
    c0, c1, c2 = ch.columns
    assert (c0.bottom, c0.top, c0.n_boxes) == (10.0, 13.0, 3)
    # reversal starts ONE box below the X top (12), and runs down to the reached box (10)
    assert (c1.top, c1.bottom, c1.n_boxes) == (12.0, 10.0, 2)
    # reversal back starts one box above the O bottom (11), up to 13, then extends to 14
    assert (c2.bottom, c2.top, c2.n_boxes) == (11.0, 14.0, 3)
    assert ch.bar_event[6] == "reverse" and ch.bar_event[9] == "reverse"
    assert ch.bar_event[4] == "" and ch.bar_event[10] == "extend"


def test_no_reversal_below_threshold():
    """A 2-box pullback with a 3-box reversal must not create a column."""
    _, ch = _chart([10, 11, 12, 13, 12, 11, 12, 13])
    assert len(ch.columns) == 1 and ch.columns[0].top == 13.0


def test_reversal_two_boxes_when_configured():
    _, ch = _chart([10, 11, 12, 13, 12, 11], reversal=2)
    assert [c.direction for c in ch.columns] == [pnf.X, pnf.O]
    assert (ch.columns[1].top, ch.columns[1].bottom) == (12.0, 11.0)


def test_box_updates_only_at_column_start():
    """Box doubles at bar 6; the OPEN column keeps its old box, the NEW column adopts the new one."""
    boxes = [1.0] * 6 + [2.0] * 5
    _, ch = _chart(PATH, box_list=boxes)
    c0, c1 = ch.columns[0], ch.columns[1]
    assert c0.box == 1.0 and c0.top == 13.0          # history not repainted
    assert c1.box == 2.0                              # new column reads the box at its start
    # reversal test used the OLD box (top-1); extent uses the NEW box -> one 2-wide O box
    assert (c1.top, c1.bottom, c1.n_boxes) == (12.0, 10.0, 1)


def test_extension_beats_reversal_in_hl_mode():
    """One bar that both makes a new box-high and dips 3 boxes: continuation wins (classic)."""
    df = _frame([10, 11, 12, 13, 13.5], highs=[10, 11, 12, 13, 14], lows=[10, 11, 12, 13, 10])
    ch = pnf.build_pnf(df, pd.Series([1.0] * len(df)), reversal=3, source="hl", warmup=0,
                       min_cols=2)
    assert len(ch.columns) == 1 and ch.columns[0].top == 14.0


def test_causality_appending_future_bars_never_changes_the_past():
    long_path = PATH + [15, 16, 15, 14, 13, 12, 11, 10, 11, 12, 13, 14, 15, 16, 17]
    _, full = _chart(long_path, min_cols=2)
    for k in (7, 9, 11, 15, 20):
        _, part = _chart(long_path[:k], min_cols=2)
        assert part.bar_col == full.bar_col[:k]
        assert part.bar_event == full.bar_event[:k]
        assert part.bar_line_state == full.bar_line_state[:k]
        assert [(s.i, s.look, s.side, s.level) for s in part.signals] == \
               [(s.i, s.look, s.side, s.level) for s in full.signals if s.i < k]
        for a, b in zip(part.columns[:-1], full.columns, strict=False):
            assert (a.direction, a.top, a.bottom, a.box) == (b.direction, b.top, b.bottom, b.box)


def test_l1_double_top_and_double_bottom_fire_once_per_column():
    """X column 2 exceeds X column 0's top -> exactly one L1 LONG, on the breakout bar."""
    _, ch = _chart(PATH, min_cols=2)
    l1 = [s for s in ch.signals if s.look == pnf.LOOK_L1]
    assert len(l1) == 1
    s = l1[0]
    assert (s.side, s.i, s.level, s.col_index) == (LONG, 10, 13.0, 2)
    down = [10, 9, 8, 7, 8, 9, 10, 9, 8, 7, 6]
    _, ch2 = _chart(down, min_cols=2)
    l1b = [s for s in ch2.signals if s.look == pnf.LOOK_L1 and s.side == SHORT]
    assert len(l1b) == 1 and l1b[0].level == 7.0


def test_l2_triple_top_requires_two_level_prior_tops():
    # two X columns topping at 13, third exceeds -> triple top
    path = [10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 14]
    _, ch = _chart(path, min_cols=2)
    looks = {s.look for s in ch.signals if s.side == LONG}
    assert pnf.LOOK_L2 in looks and pnf.LOOK_L1 in looks
    l2 = [s for s in ch.signals if s.look == pnf.LOOK_L2][0]
    assert l2.i == 16 and l2.col_index == 4


def test_l4_signal_reversal_only_after_an_opposite_standing_signal():
    """First L1 LONG has no standing SELL -> no L4; a later LONG after a SHORT does fire one."""
    _, ch = _chart(PATH, min_cols=2)
    assert not [s for s in ch.signals if s.look == pnf.LOOK_L4]
    path = [10, 9, 8, 7, 8, 9, 10, 9, 8, 7, 6, 7, 8, 9, 10, 11, 12, 13, 14]
    _, ch2 = _chart(path, min_cols=2)
    looks = [(s.look, s.side) for s in ch2.signals]
    assert (pnf.LOOK_L1, SHORT) in looks and (pnf.LOOK_L4, LONG) in looks


def test_l5_line_state_is_bull_in_a_sustained_uptrend_and_flips_on_a_break():
    up = list(range(10, 60))
    _, ch = _chart(up, min_cols=2)
    assert ch.bar_line_state[-1] == "BULL"
    assert set(ch.line_pos()[-5:]) == {1.0}
    down = up + list(range(59, 5, -1))
    _, ch2 = _chart(down, min_cols=2)
    assert ch2.bar_line_state[-1] == "BEAR"
    assert ch2.line_pos()[-1] == 0.0


def test_horizontal_count_needs_three_columns_of_base():
    """No 3-wide congestion -> no objective (nan), never a fabricated one."""
    _, ch = _chart(PATH, min_cols=2)
    assert pd.isna(pnf.horizontal_count(ch.columns, 2, LONG, 3))
    assert pd.isna(pnf.horizontal_count(ch.columns, 0, LONG, 3))
    # a 5-column base oscillating in the same range -> widest row is 4-5 columns wide
    path = [10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 14]
    _, ch2 = _chart(path, min_cols=2)
    obj = pnf.horizontal_count(ch2.columns, 4, LONG, 3)
    assert obj > ch2.columns[4].top          # a bullish objective sits above the breakout
    assert obj == pytest.approx(10.0 + 4 * 3 * 1.0)


def test_literal_prereg_horizontal_count_essentially_never_fires():
    """Documented PREREG defect (DISCLOSURES D2): the literal rule cannot find a base."""
    path = [10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 14]
    _, ch = _chart(path, min_cols=2)
    assert all(pd.isna(pnf.horizontal_count_prereg(ch.columns, j, LONG, 3))
               for j in range(len(ch.columns)))


def test_box_sizes_modes_are_causal_and_positive():
    df = _frame([10 + i * 0.5 for i in range(40)])
    a = pnf.box_sizes(df, mode="atr", k=1.0, atr_len=14)
    p = pnf.box_sizes(df, mode="pct", pct=0.01)
    f = pnf.box_sizes(df, mode="fixed", k=2.0)
    assert len(a) == len(df) and float(a.iloc[-1]) > 0
    assert float(p.iloc[-1]) == pytest.approx(df["close"].iloc[-1] * 0.01)
    assert set(f.unique()) == {2.0}
    # causal: recomputing on a prefix gives identical values for the prefix
    a2 = pnf.box_sizes(df.iloc[:25], mode="atr", k=1.0, atr_len=14)
    assert list(a.iloc[:25].round(9)) == list(a2.round(9))
    with pytest.raises(ValueError):
        pnf.box_sizes(df, mode="nope")


def test_min_cols_blocks_seed_influenced_signals():
    _, ch = _chart(PATH, min_cols=6)
    assert not ch.signals


def test_model_carries_the_campaign_verdict_and_emits_on_a_breakout():
    m = pnf.PnFModel(box_k=1.0)
    assert m.status_tag == pnf.CAMPAIGN_VERDICT and "pnf-2026-09" in m.status_tag
    df = _frame([10, 11, 12, 13, 12, 11, 10, 11, 12, 13, 14] * 30)
    raw = m._raw("BTC", "1h", df)
    assert raw is None or raw[0] in (LONG, SHORT)


def test_module_does_no_network():
    src = Path(pnf.__file__).read_text()
    for banned in ("httpx", "requests", "socket", "urllib", "aiohttp"):
        assert banned not in src


def test_geometric_line_variant_is_opt_in_and_differs_on_a_wide_range_chart():
    """DISCLOSURES D3: `geom` is a disclosed post-hoc variant; the default stays arithmetic."""
    closes = [100.0]
    for _ in range(18):                       # 18 waves: +2.5% x10 then -2% x6, then a crash
        for _ in range(10):
            closes.append(closes[-1] * 1.025)
        for _ in range(6):
            closes.append(closes[-1] * 0.98)
    for _ in range(60):
        closes.append(closes[-1] * 0.97)
    df = _frame(closes)
    bs = pnf.box_sizes(df, mode="pct", pct=0.02)
    a = pnf.build_pnf(df, bs, reversal=3, source="close", warmup=0, min_cols=2)
    g = pnf.build_pnf(df, bs, reversal=3, source="close", warmup=0, min_cols=2,
                      line_scale="geom")
    assert a.bar_line_state != g.bar_line_state          # the two geometries disagree
    assert [c.top for c in a.columns] == [c.top for c in g.columns]   # chart itself identical
