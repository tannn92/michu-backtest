"""Impulse-move + Order-Block strategy (PM/Quant-owned).

User spec (Strategy 2): a big "impulse" candle (body > 2.5×ATR(20)) marks institutional
flow. The last opposite-colour candle before the impulse is the Order Block (OB). Price
tends to retrace into the OB before continuing in the impulse direction, so we enter on
that retest (continuation).

Faithful entry = a resting LIMIT at the OB edge + structure SL/TP — pending the seam (#016).
**First-pass** here uses a MARKET entry when the bar retraces into the OB zone, and config
%% SL/TP; flag the fidelity caveat. Optional volume confirmation on the impulse. TF 15m/1h.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import find_last_impulse, order_block, volume_spike


class ImpulseOrderBlockStrategy(Strategy):
    name = "impulse_ob"

    def __init__(
        self,
        *,
        lookback: int = 30,
        atr_mult: float = 2.5,
        atr_len: int = 20,
        require_volume: bool = False,
    ) -> None:
        self.lookback = lookback
        self.atr_mult = atr_mult
        self.atr_len = atr_len
        self.require_volume = require_volume

    @property
    def warmup(self) -> int:
        return self.atr_len + self.lookback + 5

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")

        imp = find_last_impulse(df, self.lookback, self.atr_mult, self.atr_len)
        if imp is None:
            return Signal(Side.FLAT, reason="no-impulse")
        idx, direction = imp
        if idx >= len(df) - 1:  # impulse must be in the past so a retest can occur
            return Signal(Side.FLAT, reason="impulse-too-fresh")
        if self.require_volume and not volume_spike(df.iloc[: idx + 1], 1.5, 20):
            return Signal(Side.FLAT, reason="no-volume")

        ob = order_block(df, idx, direction)
        if ob is None:
            return Signal(Side.FLAT, reason="no-ob")
        ob_low, ob_high = ob
        last = df.iloc[-1]

        # bullish impulse -> long continuation on retrace into OB. Structure SL beyond OB,
        # TP at R:R 2.5 toward liquidity (#016 — needs RiskManager mapping to take effect).
        if direction == 1 and last["low"] <= ob_high and last["close"] > ob_low:
            entry = float(last["close"])
            tp = entry + 2.5 * (entry - ob_low)
            return Signal(Side.LONG, stop_loss=ob_low, take_profit=tp,
                          reason=f"OB retest long [{ob_low:.1f},{ob_high:.1f}]")
        # bearish impulse -> short continuation on retrace up into OB
        if direction == -1 and last["high"] >= ob_low and last["close"] < ob_high:
            entry = float(last["close"])
            tp = entry - 2.5 * (ob_high - entry)
            return Signal(Side.SHORT, stop_loss=ob_high, take_profit=tp,
                          reason=f"OB retest short [{ob_low:.1f},{ob_high:.1f}]")
        return Signal(Side.FLAT, reason="no-retest")
