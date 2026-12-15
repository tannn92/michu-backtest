"""EMA-cross + RSI-filter scalp strategy (PM/Quant-owned).

See ``research/ema-rsi-strategy.md`` for the thesis. This is a deliberately
simple, well-understood baseline to validate the whole pipeline honestly.

**Target-exposure semantics** (refinement over the research note's event framing):
``on_bar`` returns the *desired* exposure each bar, so a position is entered when
the condition first becomes true and **held while it persists**, then exited (FLAT)
when the trend flips or RSI leaves the band. This composes cleanly with Risk
(which sizes / maintains the position) and keeps the strategy pure & stateless.

- LONG  while ``ema_fast > ema_slow`` AND ``rsi_mid < rsi < rsi_overbought``
- SHORT while ``ema_fast < ema_slow`` AND ``rsi_oversold < rsi < rsi_mid``
- FLAT  otherwise (incl. warm-up)

``strength`` scales with RSI distance from the midline (conviction), clamped to
[0, 1] by ``Signal``.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import adx, ema, rsi


class EmaRsiStrategy(Strategy):
    name = "ema_rsi"

    def __init__(
        self,
        *,
        ema_fast: int = 9,
        ema_slow: int = 21,
        rsi_len: int = 14,
        rsi_mid: float = 50.0,
        rsi_overbought: float = 70.0,
        rsi_oversold: float = 30.0,
        hold: bool = False,
        adx_len: int = 14,
        adx_min: float = 0.0,
    ) -> None:
        if ema_fast >= ema_slow:
            raise ValueError("ema_fast must be < ema_slow")
        self.ema_fast = ema_fast
        self.ema_slow = ema_slow
        self.rsi_len = rsi_len
        self.rsi_mid = rsi_mid
        self.rsi_overbought = rsi_overbought
        self.rsi_oversold = rsi_oversold
        # hold=False (v0): target-exposure, exit as soon as the RSI band breaks.
        # hold=True  (v1): position-aware hysteresis — once in, hold through RSI
        # noise and only exit/flip when the EMA trend itself flips. Cuts the
        # whipsaw/fee bleed that sinks v0 (see research/results-ema-rsi-v0.md).
        self.hold = hold
        # Regime filter: when adx_min > 0, only ENTER when ADX >= adx_min (a real
        # trend exists). Exits/holds are never blocked. adx_min=0 disables it.
        self.adx_len = adx_len
        self.adx_min = adx_min

    @property
    def warmup(self) -> int:
        # need enough bars for the slow EMA + RSI (+ ADX if enabled) to be meaningful
        need = max(self.ema_slow, self.rsi_len)
        if self.adx_min > 0:
            need = max(need, self.adx_len * 2)
        return need + 1

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")

        close = df["close"]
        ef = ema(close, self.ema_fast).iloc[-1]
        es = ema(close, self.ema_slow).iloc[-1]
        r = rsi(close, self.rsi_len).iloc[-1]

        uptrend = ef > es
        downtrend = ef < es

        # regime gate: only allow ENTRIES when a real trend exists (ADX high enough)
        regime_ok = True
        if self.adx_min > 0:
            a = adx(df["high"], df["low"], close, self.adx_len).iloc[-1]
            regime_ok = (a == a) and a >= self.adx_min  # NaN-safe

        long_setup = uptrend and self.rsi_mid < r < self.rsi_overbought and regime_ok
        short_setup = downtrend and self.rsi_oversold < r < self.rsi_mid and regime_ok

        def _long() -> Signal:
            s = (r - self.rsi_mid) / (self.rsi_overbought - self.rsi_mid)
            return Signal(Side.LONG, strength=s, reason=f"up ema{self.ema_fast}>{self.ema_slow} rsi={r:.1f}")

        def _short() -> Signal:
            s = (self.rsi_mid - r) / (self.rsi_mid - self.rsi_oversold)
            return Signal(Side.SHORT, strength=s, reason=f"down ema{self.ema_fast}<{self.ema_slow} rsi={r:.1f}")

        if self.hold:
            pos = ctx.position(candle.symbol)
            side = pos.side if pos else Side.FLAT
            if side is Side.LONG:
                if downtrend:  # trend flipped against us -> exit (or flip)
                    return _short() if short_setup else Signal(Side.FLAT, reason="trend-flip exit")
                return Signal(Side.LONG, reason="hold")  # ride through RSI noise
            if side is Side.SHORT:
                if uptrend:
                    return _long() if long_setup else Signal(Side.FLAT, reason="trend-flip exit")
                return Signal(Side.SHORT, reason="hold")
            # flat -> only enter on a fresh setup
            if long_setup:
                return _long()
            if short_setup:
                return _short()
            return Signal(Side.FLAT, reason=f"no-setup rsi={r:.1f}")

        # v0 target-exposure
        if long_setup:
            return _long()
        if short_setup:
            return _short()
        return Signal(Side.FLAT, reason=f"no-setup rsi={r:.1f}")
