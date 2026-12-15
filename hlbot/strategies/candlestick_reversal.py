"""Candlestick reversal at key levels, filtered by higher-TF trend + volume (PM/Quant).

Per the user's spec + "survival rule": a reversal candlestick pattern only trades when
it appears (a) in line with the higher-timeframe trend (don't catch falling knives —
EMA on 1h), (b) AT a key level (recent swing support/resistance), and (c) with volume
confirmation. Patterns: Engulfing, Pinbar/Hammer, Morning/Evening Star.

- LONG: HTF uptrend AND a bullish pattern AND price touched recent support AND volume.
  SL below the pattern low; TP at R:R (default 1.5).
- SHORT: mirror.

Filters are individually toggleable (require_trend/level/volume) for ablation.
Structure SL/TP are carried on the Signal (#016). Designed for 5m/15m base + 1h trend.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.candles import (
    bearish_engulfing,
    bearish_pinbar,
    bullish_engulfing,
    bullish_pinbar,
    evening_star,
    htf_trend,
    morning_star,
)
from hlbot.strategies.indicators import atr
from hlbot.strategies.structure import last_swing, volume_spike


class CandlestickReversalStrategy(Strategy):
    name = "candlestick_reversal"

    def __init__(
        self,
        *,
        trend_tf_hours: float = 1.0,
        trend_ema: int = 200,
        level_atr: float = 0.5,
        rr: float = 1.5,
        atr_len: int = 14,
        swing_left: int = 3,
        swing_right: int = 3,
        require_trend: bool = True,
        require_level: bool = True,
        require_volume: bool = True,
        long_only: bool = False,
        maker_entry: bool = False,
        max_sl_pct: dict | None = None,
        warmup_bars: int = 900,
    ) -> None:
        self.trend_tf_hours = trend_tf_hours
        self.trend_ema = trend_ema
        self.level_atr = level_atr
        self.rr = rr
        self.atr_len = atr_len
        self.swing_left = swing_left
        self.swing_right = swing_right
        self.require_trend = require_trend
        self.require_level = require_level
        self.require_volume = require_volume
        # long_only: skip all SHORT (bearish-reversal) entries — for testing whether the
        # short leg adds or drags. Default off = byte-identical to the deployed strategy.
        self.long_only = long_only
        # maker_entry: rest a post-only LIMIT at the pattern close (pays maker fee, no
        # slippage) instead of a market taker entry. Fills on the next-bar pullback or is
        # cancelled (miss) — a conservative/honest maker model via the #016 resting-limit.
        self.maker_entry = maker_entry
        # max_sl_pct: optional per-symbol cap on |entry-SL|/entry (e.g. {"BTC":1.0,"ETH":1.5}).
        # Skip a setup whose stop is wider than the cap — keeps the scalp R:R math meaningful.
        self.max_sl_pct = max_sl_pct
        self._warmup = warmup_bars

    @property
    def warmup(self) -> int:
        return self._warmup

    def _sl_cap_ok(self, symbol: str, entry: float, sl: float) -> bool:
        if not self.max_sl_pct:
            return True
        cap = self.max_sl_pct.get(symbol)
        return cap is None or abs(entry - sl) / entry <= cap / 100.0

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        df = ctx.history(candle.symbol)
        if len(df) < self._warmup:
            return Signal(Side.FLAT, reason="warmup")

        a = atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1]
        if a != a or a <= 0:
            return Signal(Side.FLAT, reason="atr nan")
        vol_ok = (not self.require_volume) or volume_spike(df)
        trend = htf_trend(df, self.trend_tf_hours, self.trend_ema) if self.require_trend else 0
        last = df.iloc[-1]
        entry = float(last["close"])
        pat_low = float(df["low"].tail(3).min())
        pat_high = float(df["high"].tail(3).max())

        bull = bullish_engulfing(df) or bullish_pinbar(df) or morning_star(df)
        bear = bearish_engulfing(df) or bearish_pinbar(df) or evening_star(df)

        if bull and vol_ok and (not self.require_trend or trend == 1):
            sw = last_swing(df, "low", left=self.swing_left, right=self.swing_right)
            at_support = (not self.require_level) or (
                sw is not None and last["low"] <= sw.price + self.level_atr * a
            )
            if at_support:
                sl = pat_low - 0.1 * a
                if sl < entry and self._sl_cap_ok(candle.symbol, entry, sl):
                    tp = entry + self.rr * (entry - sl)
                    lim = entry if self.maker_entry else None
                    return Signal(Side.LONG, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason="bull reversal@support")

        if bear and vol_ok and not self.long_only and (not self.require_trend or trend == -1):
            sw = last_swing(df, "high", left=self.swing_left, right=self.swing_right)
            at_res = (not self.require_level) or (
                sw is not None and last["high"] >= sw.price - self.level_atr * a
            )
            if at_res:
                sl = pat_high + 0.1 * a
                if sl > entry and self._sl_cap_ok(candle.symbol, entry, sl):
                    tp = entry - self.rr * (sl - entry)
                    lim = entry if self.maker_entry else None
                    return Signal(Side.SHORT, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason="bear reversal@resistance")

        return Signal(Side.FLAT, reason="no-pattern")
