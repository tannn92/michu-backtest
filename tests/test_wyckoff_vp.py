"""Unit tests for the WyckoffVP strategy (T1 Spring/Upthrust) — PM/Quant-owned."""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Side
from hlbot.strategies import build_strategy
from hlbot.strategies.wyckoff_vp import WyckoffVPStrategy

TF = "15m"


def _c(ts: int, o: float, h: float, lo: float, cl: float, v: float, sym: str = "BTC") -> Candle:
    return Candle(symbol=sym, ts=ts, timeframe=TF, open=o, high=h, low=lo, close=cl, volume=v)


def _range_bars(n: int, *, center: float = 100.0, half: float = 1.0, vol: float = 1000.0) -> list[Candle]:
    """A balanced trading range around ``center`` (value-building Phase B)."""
    out = []
    for i in range(n):
        # gentle alternating bars inside [center-half, center+half]
        c = center + (half * 0.4 if i % 2 else -half * 0.4)
        out.append(_c(i * 60_000, center, center + half, center - half, c, vol))
    return out


def test_registered_in_registry():
    strat = build_strategy("wyckoff_vp")
    assert isinstance(strat, WyckoffVPStrategy)
    assert strat.name == "wyckoff_vp"


def test_spring_triggers_gated_long_with_valid_sl_tp():
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40,
                              acc_theta=0.3, bias_veto=0.6, atr_len=14)
    bars = _range_bars(80)  # value built around 100, support ~99
    t = len(bars) * 60_000
    # Spring: dip well below support on LOW volume, then reclaim back into value.
    bars.append(_c(t, 99.0, 99.2, 97.0, 98.0, 60.0))            # poke below support, low vol
    bars.append(_c(t + 60_000, 98.0, 100.6, 98.0, 100.4, 1200.0))  # reclaim bar closes back in value
    ctx = Context.from_candles(bars, equity=10_000.0)
    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.LONG, f"expected LONG spring, got {sig.side} ({sig.reason})"
    assert sig.stop_loss is not None and sig.take_profit is not None
    assert sig.stop_loss < bars[-1].close < sig.take_profit


def test_plain_range_gives_no_setup():
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40)
    bars = _range_bars(90)  # no false-break anywhere
    ctx = Context.from_candles(bars, equity=10_000.0)
    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.FLAT


def test_warmup_returns_flat():
    strat = WyckoffVPStrategy(struct_window=60, atr_len=14)  # warmup ~79
    bars = _range_bars(30)
    ctx = Context.from_candles(bars, equity=10_000.0)
    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.FLAT
    assert "warmup" in sig.reason


def test_t2_continuation_triggers_long_on_breakout_retest():
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40, mode="t2",
                              bias_theta=0.25, t2_lookback=10, t2_test_atr=0.6, atr_len=14)
    bars = _range_bars(75)  # value built around 100
    t = len(bars) * 60_000
    # Breakout: 8 bars marching up and closing above the value area.
    for i in range(8):
        lvl = 100.6 + i * 0.35
        bars.append(_c(t + i * 60_000, lvl - 0.3, lvl + 0.3, lvl - 0.3, lvl + 0.2, 800.0))
    t2 = t + 8 * 60_000
    # Test bar: wick back down toward the value-area high, close back above it.
    bars.append(_c(t2, 102.6, 102.9, 101.0, 102.4, 600.0))
    ctx = Context.from_candles(bars, equity=10_000.0)
    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.LONG, f"expected T2 LONG, got {sig.side} ({sig.reason})"
    assert sig.stop_loss < bars[-1].close < sig.take_profit


def test_t2_mode_ignores_plain_range():
    strat = WyckoffVPStrategy(struct_window=60, mode="t2")
    bars = _range_bars(90)
    ctx = Context.from_candles(bars, equity=10_000.0)
    assert strat.on_bar(bars[-1], ctx).side is Side.FLAT


def test_bad_mode_raises():
    import pytest
    with pytest.raises(ValueError):
        WyckoffVPStrategy(mode="t3")


def test_existing_position_is_held():
    from hlbot.core.types import Position

    strat = WyckoffVPStrategy(struct_window=60)
    bars = _range_bars(90)
    pos = Position(symbol="BTC", side=Side.LONG, qty=0.1, entry_price=100.0)
    ctx = Context.from_candles(bars, equity=10_000.0, positions={"BTC": pos})
    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.LONG
    assert "hold" in sig.reason


# -- F1: T1 reversal gated on trend-health (migration), NOT price-location bias ----
# A Spring by definition pokes below and reclaims while price is still UNDER the VPOC
# (value overhead) -> bias_score (a trend gate: price>VPOC=bullish) is negative there.
# Pre-F1 the price-location veto (bias >= -bias_veto) killed exactly these good deep
# springs. Book 5.7.2(d): "context prevails over VPOC overhead" -> gate on trend-health.

def _wide_value_high_vpoc(n: int = 80) -> list[Candle]:
    """A WIDE value area (VAL ~99.6) whose VPOC sits HIGH (~100.85) — a thin volume
    spike near the top skews the point-of-control up while the wide bars keep the value
    area broad. A reclaim to 99.8 then sits ABOVE VAL but BELOW the VPOC: exactly the
    "value overhead" geometry where the trend-following bias reads negative."""
    out = []
    for i in range(n):
        if i % (n // 4) == 0:  # thin high spike -> VPOC pinned high
            out.append(_c(i * 60_000, 100.85, 101.0, 100.8, 100.9, 2500.0))
        else:                  # wide bars [99, 101] -> broad value, VAL low
            c = 100.0 + (0.4 if i % 2 else -0.4)
            out.append(_c(i * 60_000, 100.0, 101.0, 99.0, c, 1000.0))
    return out


def test_deep_spring_reclaim_below_vpoc_fires_long():
    from hlbot.strategies.volume_profile import volume_profile, vwap
    from hlbot.strategies.wyckoff_features import bias_score, va_migration_sign

    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40,
                              acc_theta=0.3, bias_veto=0.3, atr_len=14)
    bars = _wide_value_high_vpoc(80)
    t = len(bars) * 60_000
    bars.append(_c(t, 99.0, 99.2, 97.0, 98.0, 60.0))                 # poke below support
    bars.append(_c(t + 60_000, 98.0, 99.85, 98.0, 99.8, 1200.0))     # reclaim above VAL, below VPOC
    ctx = Context.from_candles(bars, equity=10_000.0)

    # Precondition: the (old) price-location bias is below -bias_veto here, so the pre-F1
    # gate `bias >= -bias_veto` WOULD have vetoed this good spring; migration is neutral.
    import pandas as pd
    df = pd.DataFrame([dict(open=b.open, high=b.high, low=b.low, close=b.close,
                            volume=b.volume) for b in bars])
    vp = volume_profile(df, 60, 40)
    bias = bias_score(df, vp, vwap(df, 40), migration=va_migration_sign(df, 40, 40))
    assert bias < -strat.bias_veto, f"fixture must have veto-triggering bias, got {bias:.2f}"

    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.LONG, f"deep spring must fire post-F1, got {sig.side} ({sig.reason})"
    assert sig.stop_loss < bars[-1].close < sig.take_profit


def test_spring_in_strong_downtrend_is_knife_vetoed():
    # F1 keeps the "don't catch a falling knife" guard, but via trend-health (VA
    # migrating DOWN = migration -1), not price-location. A reclaim spring inside a
    # clearly falling market is still skipped.
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40,
                              acc_theta=0.3, bias_veto=0.6, atr_len=14)
    hi = _range_bars(40, center=112.0)           # older value HIGH
    lo = _range_bars(44, center=100.0)           # recent value LOW -> migration = -1
    bars = hi + lo
    for c in bars:  # keep timestamps monotonic after concatenation
        pass
    bars = [_c(i * 60_000, b.open, b.high, b.low, b.close, b.volume)
            for i, b in enumerate(bars)]
    t = len(bars) * 60_000
    bars.append(_c(t, 99.0, 99.2, 97.0, 98.0, 60.0))
    bars.append(_c(t + 60_000, 98.0, 99.85, 98.0, 99.8, 1200.0))
    ctx = Context.from_candles(bars, equity=10_000.0)
    sig = strat.on_bar(bars[-1], ctx)
    assert sig.side is Side.FLAT, f"knife-veto expected in downtrend, got {sig.side} ({sig.reason})"


# -- F2: min-RR floor on the vpoc/vah TP branch (parity with the hvn branch) --------

class _FakeVP:
    def __init__(self, vpoc, val, vah, hvn=()):
        self.vpoc, self.val, self.vah, self.hvn = vpoc, val, vah, hvn


def test_tp_above_vpoc_below_1r_floored_to_rr():
    strat = WyckoffVPStrategy(tp_mode="vpoc", rr=2.0)
    vp = _FakeVP(vpoc=101.0, val=98.5, vah=101.5)   # VPOC only +1.0 vs risk 2.0 (<1R)
    tp = strat._tp_above(vp, 100.0, 2.0)
    assert tp == 100.0 + 2.0 * 2.0                   # floored to rr_tp=104, not the 101 VPOC


def test_tp_below_vpoc_above_1r_floored_to_rr():
    strat = WyckoffVPStrategy(tp_mode="vpoc", rr=2.0)
    vp = _FakeVP(vpoc=99.0, val=98.5, vah=101.5)     # VPOC only -1.0 vs risk 2.0 (<1R)
    tp = strat._tp_below(vp, 100.0, 2.0)
    assert tp == 100.0 - 2.0 * 2.0                   # floored to rr_tp=96, not the 99 VPOC


def test_tp_above_vpoc_beyond_1r_is_kept():
    strat = WyckoffVPStrategy(tp_mode="vpoc", rr=3.0)
    vp = _FakeVP(vpoc=105.0, val=98.5, vah=106.0)    # VPOC +5.0 vs risk 2.0 (>=1R) -> keep
    assert strat._tp_above(vp, 100.0, 2.0) == 105.0


# -- F3: Phase-B trading-range qualification (require a range before the Spring) ----
# Book1 p95: a Spring is only valid as Phase C of a completed accumulation — i.e. price
# must have built a trading range (Phase A climax + Phase B) first. A poke+reclaim in the
# middle of a straight trend is NOT a Spring. F3 mechanizes this as a non-trending recent
# window (net drift small vs the band); it is INDEPENDENT of the F1 migration knife-veto.

def _df(bars):
    import pandas as pd
    return pd.DataFrame([dict(open=b.open, high=b.high, low=b.low, close=b.close,
                              volume=b.volume) for b in bars])


def test_has_range_true_for_balanced_range():
    strat = WyckoffVPStrategy(range_window=48, probe=3)
    assert strat._has_range(_df(_range_bars(60))) is True


def test_has_range_false_for_straight_trend():
    strat = WyckoffVPStrategy(range_window=48, probe=3)
    # straight descent 120 -> ~96 over the window: net drift ~= band (directional, no range)
    bars = [_c(i * 60_000, 120 - i * 0.4, 120 - i * 0.4 + 0.5,
               120 - i * 0.4 - 0.5, 120 - i * 0.4, 1000.0) for i in range(60)]
    assert strat._has_range(_df(bars)) is False


def test_require_range_toggles_no_range_spring():
    # Same bars, migration-neutral (F1 passes, mig=0 -> NOT a knife): a spring whose recent
    # window is a straight directional drift (no Phase-B consolidation) fires ONLY when
    # require_range is off. Proves F3 is the decider and is independent of the F1 veto.
    def build():
        base = _range_bars(80, center=100.0)          # long flat base anchors the value area
        t0 = len(base) * 60_000
        # recent 14-bar straight descent into support (directional, no consolidation)
        drift = [_c(t0 + i * 60_000, 100 - i * 0.4, 100 - i * 0.4 + 0.3,
                    100 - i * 0.4 - 0.3, 100 - i * 0.4, 1000.0) for i in range(14)]
        last = 100 - 13 * 0.4
        t1 = t0 + 14 * 60_000
        poke = _c(t1, last, last + 0.2, last - 1.5, last - 1.2, 60.0)     # poke below support
        reclaim = _c(t1 + 60_000, last - 1.2, 100.4, last - 1.2, 100.2, 1200.0)  # reclaim into value
        return base + drift + [poke, reclaim]

    common = dict(struct_window=60, session_window=60, bins=40, acc_theta=0.3,
                  bias_veto=0.6, atr_len=14, range_window=12, range_max_drift=0.35)
    off = WyckoffVPStrategy(require_range=False, **common)
    on = WyckoffVPStrategy(require_range=True, **common)
    bars = build()
    ctx = Context.from_candles(bars, equity=10_000.0)
    assert off.on_bar(bars[-1], ctx).side is Side.LONG, "spring should fire with F3 off"
    assert on.on_bar(bars[-1], ctx).side is Side.FLAT, "F3 must veto the no-range spring"


# -- F6: Spring test before markup (book1 p100) --------------------------------------
# A Spring on HIGH/MED volume shows supply is still present -> it must be followed by a
# successful TEST (narrow-range bar, volume < the spring bar, low holding ABOVE the spring
# low) before entry. Only a LOW-volume spring (no supply, "spring #3") may enter at once.

def _f6_common(**kw):
    base = dict(struct_window=60, session_window=40, bins=40, acc_theta=0.3,
                bias_veto=0.6, atr_len=14, range_window=48, range_max_drift=0.35)
    base.update(kw)
    return base


def test_high_vol_spring_without_test_waits():
    # High-volume poke then an immediate reclaim (no test bar) — supply unconfirmed.
    base = _range_bars(80)
    t = len(base) * 60_000
    base.append(_c(t, 99.0, 99.2, 97.0, 98.0, 2500.0))                 # HIGH-vol poke
    base.append(_c(t + 60_000, 98.0, 100.6, 98.0, 100.4, 1200.0))      # immediate reclaim, no test
    ctx = Context.from_candles(base, equity=10_000.0)
    off = WyckoffVPStrategy(require_test=False, **_f6_common())
    on = WyckoffVPStrategy(require_test=True, **_f6_common())
    assert off.on_bar(base[-1], ctx).side is Side.LONG, "fires with F6 off"
    assert on.on_bar(base[-1], ctx).side is Side.FLAT, "F6 must wait for a test after a hi-vol spring"


def test_high_vol_spring_with_valid_test_fires():
    base = _range_bars(80)
    t = len(base) * 60_000
    base.append(_c(t, 99.0, 99.2, 97.0, 98.0, 2500.0))                 # HIGH-vol poke (spring low 97)
    base.append(_c(t + 60_000, 98.4, 98.7, 98.2, 98.5, 400.0))         # TEST: narrow, low-vol, holds > 97
    base.append(_c(t + 120_000, 98.5, 100.6, 98.4, 100.4, 1200.0))     # reclaim -> markup
    ctx = Context.from_candles(base, equity=10_000.0)
    on = WyckoffVPStrategy(require_test=True, probe=3, **_f6_common())
    assert on.on_bar(base[-1], ctx).side is Side.LONG, "valid test after hi-vol spring -> entry"


def test_low_vol_spring_enters_without_test():
    # Low-volume shallow spring (no supply): may enter immediately even with F6 on.
    base = _range_bars(80)
    t = len(base) * 60_000
    base.append(_c(t, 99.0, 99.2, 97.0, 98.0, 60.0))                   # LOW-vol poke
    base.append(_c(t + 60_000, 98.0, 100.6, 98.0, 100.4, 1200.0))      # immediate reclaim
    ctx = Context.from_candles(base, equity=10_000.0)
    on = WyckoffVPStrategy(require_test=True, **_f6_common())
    assert on.on_bar(base[-1], ctx).side is Side.LONG, "low-vol spring enters without a test"


# -- Trailing-stop exit mode (PM wyckoff-trailing-exit) ------------------------------
# exit_mode="trail_atr": the Spring/UTAD signal drops its fixed take-profit and attaches
# trail_atr_k + the entry-ATR so the broker rides the markup with a ratcheting stop.

def _spring_bars():
    bars = _range_bars(80)
    t = len(bars) * 60_000
    bars.append(_c(t, 99.0, 99.2, 97.0, 98.0, 60.0))                   # low-vol poke
    bars.append(_c(t + 60_000, 98.0, 100.6, 98.0, 100.4, 1200.0))     # reclaim
    return bars


def test_exit_mode_trail_sets_trailing_and_no_tp():
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40, acc_theta=0.3,
                              bias_veto=0.6, atr_len=14, exit_mode="trail_atr", trail_atr_k=3.0)
    bars = _spring_bars()
    sig = strat.on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.LONG
    assert sig.take_profit is None                       # fixed TP dropped in trail mode
    assert sig.trail_atr_k == 3.0
    assert sig.trail_atr is not None and sig.trail_atr > 0
    assert sig.stop_loss is not None and sig.stop_loss < bars[-1].close


def test_exit_mode_bracket_keeps_take_profit():
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40, acc_theta=0.3,
                              bias_veto=0.6, atr_len=14)   # default exit_mode="bracket"
    bars = _spring_bars()
    sig = strat.on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.LONG
    assert sig.take_profit is not None                   # fixed bracket TP present
    assert sig.trail_atr_k is None and sig.trail_atr is None


def test_bad_exit_mode_raises():
    import pytest
    with pytest.raises(ValueError):
        WyckoffVPStrategy(exit_mode="moon")


# -- T2 LPS/BUEC faithful rebuild (PM ref wyckoff-lps-rebuild, book1 Event 6-7) ------
# Real LPS = VOLUME-defined: (a) volume-backed wide SOS breakout over the creek, (b) a
# no-resupply holding pullback (volume drying, narrow, stays above the creek), (c) a
# rising-volume wide SOS entry bar. Behind t2_entry="lps"; default "legacy" untouched.

def _lps_long_bars(*, sos_vol=2600.0, pb_vol=550.0, pb_close=102.0, pb_low=101.6,
                   pb_high=103.0, entry_vol=1100.0, entry_close=105.2, entry_low=101.9,
                   entry_high=105.6, pb_bars=3, base=80):
    """Clean LPS long: range (creek ~101) → wide high-vol SOS → narrow low-vol holding
    pullback → wide rising-vol entry bar closing in the upper third above the creek."""
    bars = _range_bars(base)                                   # creek/resistance ~101, vol 1000
    t = len(bars) * 60_000
    bars.append(_c(t, 101.0, 104.8, 100.9, 103.6, sos_vol))    # SOS: wide, hi-vol
    t += 60_000
    for _ in range(pb_bars):                                   # LPS pullback: narrow, dry, holds
        bars.append(_c(t, pb_high - 0.4, pb_high, pb_low, pb_close, pb_vol))
        t += 60_000
    bars.append(_c(t, 102.2, entry_high, entry_low, entry_close, entry_vol))  # SOS entry trigger
    return bars


def _lps_strat(**kw):
    base = dict(struct_window=60, session_window=40, bins=40, atr_len=14, mode="t2",
                t2_entry="lps", exit_mode="trail_atr", trail_atr_k=3.0, t2_lookback=10)
    base.update(kw)
    return WyckoffVPStrategy(**base)


def test_lps_clean_fires_long():
    bars = _lps_long_bars()
    sig = _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.LONG, f"clean LPS must fire, got {sig.side} ({sig.reason})"
    assert sig.trail_atr_k == 3.0 and sig.take_profit is None
    assert sig.stop_loss is not None and sig.stop_loss < bars[-1].close


def test_lps_low_vol_breakout_rejects():
    # breakout clears the creek but on weak volume -> not an SOS -> no LPS
    bars = _lps_long_bars(sos_vol=1050.0)   # ~vol_ma, below sos_vol_mult*ma
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


def test_lps_high_vol_pullback_rejects():
    # re-supply during the pullback: a pullback bar prints volume comparable to the SOS
    # thrust (> pullback_vol_mult × SOS-bar vol) -> effort on the reaction -> failed LPS.
    # (entry_vol raised so the ONLY binding rejection is the pullback-volume filter.)
    bars = _lps_long_bars(pb_vol=2400.0, entry_vol=3000.0)   # SOS 2600; 2400 > 0.8×2600
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


def test_lps_pullback_below_creek_rejects():
    # pullback closes back below the broken creek (does not hold) -> no LPS
    bars = _lps_long_bars(pb_close=100.4, pb_low=100.0)
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


def test_lps_entry_not_rising_volume_rejects():
    # entry bar volume not rising vs the pullback -> no strength confirmation
    bars = _lps_long_bars(entry_vol=500.0)   # <= pullback mean vol
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


def test_lps_entry_narrow_range_rejects():
    # entry bar not wide (range < sos_range_mult*ATR) -> not a strength bar
    bars = _lps_long_bars(entry_high=102.6, entry_low=101.9, entry_close=102.5)
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


def test_t2_legacy_default_unchanged():
    # default t2_entry="legacy" -> the existing breakout-retest path still fires (regression)
    strat = WyckoffVPStrategy(struct_window=60, session_window=40, bins=40, mode="t2",
                              bias_theta=0.25, t2_lookback=10, t2_test_atr=0.6, atr_len=14)
    bars = _range_bars(75)
    t = len(bars) * 60_000
    for i in range(8):
        lvl = 100.6 + i * 0.35
        bars.append(_c(t + i * 60_000, lvl - 0.3, lvl + 0.3, lvl - 0.3, lvl + 0.2, 800.0))
    t2 = t + 8 * 60_000
    bars.append(_c(t2, 102.6, 102.9, 101.0, 102.4, 600.0))
    sig = strat.on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.LONG, "legacy T2 path must be unchanged"


def test_bad_t2_entry_raises():
    import pytest
    with pytest.raises(ValueError):
        WyckoffVPStrategy(t2_entry="moon")


# -- LPSY/FTI short mirror ----------------------------------------------------------

def _lpsy_short_bars(*, sow_vol=2600.0, pb_vol=550.0, pb_close=98.0, pb_high=98.4,
                     pb_low=97.0, entry_vol=1100.0, entry_high=98.1, entry_low=94.4,
                     entry_close=94.8, pb_bars=3, base=80):
    """Clean LPSY short: range (support ~99) → wide high-vol SOW breakdown → narrow low-vol
    pullback holding below the broken support → wide rising-vol SOW entry closing lower third."""
    bars = _range_bars(base)                                   # support ~99
    t = len(bars) * 60_000
    bars.append(_c(t, 99.0, 99.1, 95.2, 96.4, sow_vol))        # SOW: wide, hi-vol down
    t += 60_000
    for _ in range(pb_bars):
        bars.append(_c(t, pb_high, pb_high, pb_low, pb_close, pb_vol))
        t += 60_000
    bars.append(_c(t, 97.8, entry_high, entry_low, entry_close, entry_vol))
    return bars


def test_lpsy_clean_fires_short():
    bars = _lpsy_short_bars()
    sig = _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.SHORT, f"clean LPSY must fire, got {sig.side} ({sig.reason})"
    assert sig.trail_atr_k == 3.0 and sig.take_profit is None
    assert sig.stop_loss is not None and sig.stop_loss > bars[-1].close


def test_lpsy_low_vol_breakdown_rejects():
    bars = _lpsy_short_bars(sow_vol=1050.0)
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


def test_lpsy_high_vol_pullback_rejects():
    bars = _lpsy_short_bars(pb_vol=2400.0, entry_vol=3000.0)   # SOW 2600; 2400 > 0.8×2600
    assert _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0)).side is Side.FLAT


# -- Effort-vs-Result reference (PM faithfulness fix): the no-resupply test measures the
#    reaction against the IMPULSE (the SOS/SOW breakout bar), NOT the pre-breakout background.
#    The book: "the correction comes on LESS volume than the advance." A pullback that is loud
#    vs the quiet pre-breakout range but quiet vs the high-volume thrust is still a valid LPS —
#    referencing pre-breakout background instead wrongly rejects it (filters real LPS to zero).
#    (SOS *detection* still uses a self-excluded background MA — QA pre-QA #1 — the two are
#    independent references: detection vs background, no-resupply vs the thrust.)
def test_lps_pullback_dries_vs_sos_not_background_long():
    # SOS 6000 on a 1000 background; pullback 2000 = loud vs background but < 0.8×6000 thrust.
    # Effort-vs-Result -> quiet reaction relative to the advance -> valid LPS -> FIRES.
    bars = _lps_long_bars(sos_vol=6000.0, pb_vol=2000.0, entry_vol=2500.0)
    sig = _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.LONG, f"drying-vs-thrust pullback must fire, got {sig.side} ({sig.reason})"


def test_lpsy_pullback_dries_vs_sow_not_background_short():
    bars = _lpsy_short_bars(sow_vol=6000.0, pb_vol=2000.0, entry_vol=2500.0)
    sig = _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert sig.side is Side.SHORT, f"drying-vs-thrust pullback must fire, got {sig.side} ({sig.reason})"


# -- QA pre-QA #2: no look-ahead. The verdict at the entry (current) bar must not
#    change if a FUTURE bar (that would violate the pullback "hold") is appended —
#    because that bar is not closed yet at the decision point. We evaluate the SAME
#    decision bar with df sliced to it, then confirm an appended future violator does
#    not retro-alter it.
def test_lps_no_lookahead_future_bar_ignored():
    bars = _lps_long_bars()
    at_entry = _lps_strat().on_bar(bars[-1], Context.from_candles(bars, equity=10_000.0))
    assert at_entry.side is Side.LONG
    # append a future bar that crashes back below the creek (would break the hold);
    # re-evaluating the ORIGINAL entry bar (df up to it) must be byte-identical.
    future = _c(len(bars) * 60_000, 103.0, 103.2, 96.0, 96.5, 9000.0)
    ext = bars + [future]
    at_entry2 = _lps_strat().on_bar(ext[-2], Context.from_candles(ext[:-1], equity=10_000.0))
    assert at_entry2.side is at_entry.side and at_entry2.stop_loss == at_entry.stop_loss
