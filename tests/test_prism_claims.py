"""Unit tests for `hlbot/signals/prism_claims.py` (campaign `research/prism-claims-2026-09`).

Hand-built series: a three-step staircase of balances (C1 recognises a 3-stack, targets the
previous POC, V1/V2 fire on the breakout / failed extension), a flat range then a breakout for the
time-node magnet (C3) with the forward-revisit helper, unaccepted / single-print bars (C4),
causality (appending future bars never changes a past signal) and the model's reason string.
No network, no files.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from hlbot.signals import prism_claims as PC
from hlbot.signals.models import LONG, SHORT

TS0 = 1_577_836_800_000          # 2020-01-01 UTC
DAY = 86_400_000


def frame(o, h, lo, c, v, step: int = DAY) -> pd.DataFrame:
    n = len(c)
    return pd.DataFrame({"ts": TS0 + step * np.arange(n), "open": np.asarray(o, float),
                         "high": np.asarray(h, float), "low": np.asarray(lo, float),
                         "close": np.asarray(c, float), "volume": np.asarray(v, float)})


def _bars(levels: list[float], lens: list[int], seed: int = 3, noise: float = 0.4,
          jump_bars: int = 2) -> pd.DataFrame:
    """Quiet balances at successive levels joined by short jumps; ranges ~1 wide, ATR ~1.2."""
    rng = np.random.default_rng(seed)
    c = []
    for i, (lv, ln) in enumerate(zip(levels, lens)):
        if i > 0:
            prev = levels[i - 1]
            c += list(np.linspace(prev, lv, jump_bars + 2)[1:-1])
        c += list(lv + rng.normal(0, noise, ln))
    c = np.asarray(c)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 0.4 + rng.uniform(0, 0.3, len(c))
    lo = np.minimum(o, c) - 0.4 - rng.uniform(0, 0.3, len(c))
    v = 100.0 + rng.normal(0, 10, len(c))
    return frame(o, h, lo, c, v)


def _staircase(direction: int = 1) -> pd.DataFrame:
    """300 warm bars at 100, then three stacked 25-bar balances at 100 → 110 → 120 → 130
    (or the mirror), then a breakout bar above the third area and a failed extension."""
    base = 100.0
    steps = [base + direction * 10 * k for k in range(1, 4)]
    df = _bars([base] + steps, [300, 25, 25, 25])
    return df


def _feats(df: pd.DataFrame, **kw) -> PC.Feats:
    p = PC.with_params(PC.DEFAULT, **kw) if kw else PC.DEFAULT
    return PC.features(df, df, "1d", p)


def test_staircase_recognised_as_three_stack_with_previous_poc_target():
    df = _staircase(+1)
    f = _feats(df)
    sig = PC.c1_signals(f)
    v0 = sig[(sig.variant == "V0") & (sig.k >= 3)]
    # the 300-bar base is itself a balance: stacks 100→110→120 and 110→120→130
    assert len(v0) == 2, sig
    r = v0.iloc[-1]
    assert r.dir == PC.UP
    # the third balance sits at 130; the target is the POC of the SECOND balance (~120)
    assert 118 <= r.target <= 122
    assert 128 <= r.poc3 <= 132 and 108 <= r.poc1 <= 112
    # recognised inside the third balance, i.e. after its window mostly holds 130-level closes
    assert df.close[int(r.t)] > 125
    # the stop sits above the top balance
    assert r.stop > df.high[int(r.e3_start):int(r.t) + 1].max()
    assert r.d_atr > 0


def test_mirror_staircase_down():
    df = _staircase(-1)
    sig = PC.c1_signals(_feats(df))
    v0 = sig[(sig.variant == "V0") & (sig.k >= 3)]
    assert len(v0) == 2
    r = v0.iloc[-1]
    assert r.dir == PC.DOWN and 78 <= r.target <= 82 and r.stop < df.low[int(r.e3_start):int(r.t) + 1].min()


def test_two_steps_only_is_a_two_stack():
    df = _bars([100.0, 110.0], [300, 25])
    sig = PC.c1_signals(_feats(df))
    assert (sig[sig.variant == "V0"].k.max()) == 2
    assert not len(sig[(sig.variant == "V0") & (sig.k >= 3)])


def test_breakout_and_failed_extension_variants():
    df = _staircase(+1)
    # append: a failed extension (high pokes above the area, close back inside) then a breakout
    rows = []
    last = df.close.iloc[-1]
    rows.append((last, 134.5, last - 0.5, 130.2, 100.0))          # V2: upthrust, closes inside
    rows.append((130.2, 136.0, 130.0, 135.5, 100.0))              # V1: closes above vah + 0.25 ATR
    ext = frame(*zip(*rows))
    ext["ts"] = df.ts.iloc[-1] + DAY * np.arange(1, 3)
    df2 = pd.concat([df, ext], ignore_index=True)
    sig = PC.c1_signals(_feats(df2))
    top = sig[(sig.k >= 3) & (sig.variant == "V0")].iloc[-1]          # the 110→120→130 stack
    k3 = sig[(sig.k >= 3) & (sig.e3_start == top.e3_start)]
    assert set(k3.variant) == {"V0", "V1", "V2"}
    # V1 = the appended close above vah + 0.25 ATR; V2 = the first wick above the area that
    # closes back inside (wicks inside a noisy balance can do that before the appended bar)
    assert int(k3[k3.variant == "V1"].t.iloc[0]) == len(df) + 1
    assert top.e3_start <= int(k3[k3.variant == "V2"].t.iloc[0]) <= len(df)
    assert (k3.target.round(0) == k3.target.round(0).iloc[0]).all()      # same POC(E2) target


def test_causality_append_does_not_change_past_signals():
    df = _staircase(+1)
    rng = np.random.default_rng(9)
    tail = _bars([131.0], [30], seed=11)
    tail["ts"] = df.ts.iloc[-1] + DAY * np.arange(1, len(tail) + 1)
    tail[["open", "high", "low", "close"]] += rng.normal(0, 0.1)
    df2 = pd.concat([df, tail], ignore_index=True)
    a = PC.c1_signals(_feats(df)).sort_values(["t", "variant"]).reset_index(drop=True)
    b = PC.c1_signals(_feats(df2))
    b = b[b.t < len(df)].sort_values(["t", "variant"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(a[["t", "variant", "dir", "k"]], b[["t", "variant", "dir", "k"]])
    np.testing.assert_allclose(a.target.to_numpy(), b.target.to_numpy())
    # features at a past bar are identical too (rolling VA, balance, nodes)
    fa, fb = _feats(df), _feats(df2)
    n = len(df)
    np.testing.assert_allclose(fa.val, fb.val[:n])
    np.testing.assert_array_equal(fa.balance, fb.balance[:n])
    na, _ = PC.time_nodes(fa)
    nb, _ = PC.time_nodes(fb)
    assert fa.k0 == fb.k0                          # grid anchored to absolute log price
    np.testing.assert_array_equal(na, nb[:na.shape[0], :n])


def test_time_node_breakout_event_and_revisit_helper():
    # 300 bars at 100 (a massive time node), then a 3-bar jump to ~106 (ATR ≈ 1.2 → > 1.5 ATR)
    df = _bars([100.0, 106.0], [300, 5], jump_bars=1)
    f = _feats(df)
    ev = PC.c3_events(f)
    up = ev[ev.dir == PC.UP]
    assert len(up) >= 1
    r = up.iloc[0]
    assert 99 <= r.level <= 101 and r.d_atr >= 1.5
    assert df.close[int(r.t)] >= r.level + 1.5 * f.atr[int(r.t)]
    assert df.close[int(r.t) - 1] < r.level + 1.5 * f.atr[int(r.t)]
    # revisit helper: append a dip back to the node → revisit within 20; otherwise not
    dip = _bars([100.5], [3], seed=5)
    dip["ts"] = df.ts.iloc[-1] + DAY * np.arange(1, 4)
    d1 = pd.concat([df, dip], ignore_index=True)
    fm = PC.fwd_extreme(d1.low.to_numpy(float), 20, "min")
    t = int(r.t)
    assert np.isnan(fm[t])                        # horizon not fully available yet
    fm8 = PC.fwd_extreme(d1.low.to_numpy(float), 8, "min")
    assert fm8[t] <= r.level + 0.25 * f.atr[t]
    stay = _bars([106.0], [8], seed=6)
    stay["ts"] = df.ts.iloc[-1] + DAY * np.arange(1, 9)
    d2 = pd.concat([df, stay], ignore_index=True)
    fm8b = PC.fwd_extreme(d2.low.to_numpy(float), 8, "min")
    assert fm8b[t] > r.level + 0.25 * f.atr[t]


def test_fwd_extreme_excludes_the_bar_itself():
    x = np.array([5.0, 1.0, 4.0, 3.0, 2.0, 9.0])
    assert PC.fwd_extreme(x, 2, "min")[0] == 1.0          # over (0, 2] = bars 1, 2
    assert PC.fwd_extreme(x, 2, "max")[2] == 3.0          # over (2, 4] = bars 3, 4
    assert np.isnan(PC.fwd_extreme(x, 2, "min")[4])       # bar 6 does not exist


def test_unaccepted_and_single_print_bars():
    df = _bars([100.0], [320])
    n = len(df)
    df.loc[n - 3, "volume"] = 100 * 10.0                      # 10× median, small range → UNACC
    df.loc[n - 1, ["open", "high", "low", "close"]] = [103.0, 104.0, 102.5, 103.8]   # gap above
    f = _feats(df)
    ev = PC.c4_events(f)
    kinds = dict(zip(ev.t, ev.kind))
    assert kinds.get(n - 3) == "UNACC"
    assert kinds.get(n - 1) == "SPGAP"
    # a fast pass-through bar: range >= 2 ATR, body >= 70 % of range
    df2 = _bars([100.0], [320])
    df2.loc[n - 1, ["open", "high", "low", "close"]] = [100.0, 104.2, 99.8, 104.0]
    ev2 = PC.c4_events(_feats(df2))
    assert "SPFAST" in set(ev2[ev2.t == n - 1].kind)


def test_c2_flags_shapes_and_top_quintile():
    df = _bars([100.0], [400])
    f = _feats(df)
    g = PC.c2_flags(f)
    assert g["top_delta"].shape == (len(df),)
    # top quintile of a causal rolling window: roughly 20 % of warm bars
    share = g["top_delta"][300:].mean()
    assert 0.05 <= share <= 0.4
    assert not (g["c2a_up"] & ~g["dead3"]).any()


def test_model_emits_short_on_the_recognition_bar():
    df = _staircase(+1)
    sig = PC.c1_signals(_feats(df))
    t0 = int(sig[(sig.variant == "V0") & (sig.k >= 3)].t.iloc[0])
    cut = df.iloc[:t0 + 1].reset_index(drop=True)
    m = PC.StackedBalanceModel()
    m._frames = {"1d": cut}
    out = m._raw("TEST", "1d", cut)
    assert out is not None
    side, reason = out
    assert side == SHORT
    assert "3 vùng cân bằng ↑ (V0)" in reason and "POC2" in reason and "C2 vacuum" in reason
    assert m.last_levels["target"] == pytest.approx(
        float(sig[(sig.variant == "V0") & (sig.k >= 3)].target.iloc[0]))
    # one bar earlier: silent
    m2 = PC.StackedBalanceModel()
    cut2 = df.iloc[:t0].reset_index(drop=True)
    m2._frames = {"1d": cut2}
    assert m2._raw("TEST", "1d", cut2) is None
    # mirror → LONG
    dfd = _staircase(-1)
    sd = PC.c1_signals(_feats(dfd))
    td = int(sd[(sd.variant == "V0") & (sd.k >= 3)].t.iloc[0])
    cutd = dfd.iloc[:td + 1].reset_index(drop=True)
    m3 = PC.StackedBalanceModel()
    m3._frames = {"1d": cutd}
    assert m3._raw("TEST", "1d", cutd)[0] == LONG
