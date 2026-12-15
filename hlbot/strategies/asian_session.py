"""Asian-session accumulation + EU/US fakeout strategy (PM/Quant-owned).

User spec (Strategy 3): the Asian session builds a tight range (box). Early in the
EU/US session price often *fakes out* beyond the box to trip retail breakout stops,
then reverses. We fade that sweep:

- **Bull trap → LONG**: during the killzone the bar sweeps BELOW the Asian low
  (low < asian_low) but closes back inside (close > asian_low).
- **Bear trap → SHORT**: sweeps ABOVE asian_high, closes back inside.

Times are UTC (config). Asian VN 06:00–13:30 = UTC 23:00→06:30; killzones VN
14:00–16:30 (EU) = UTC 07:00–09:30 and VN 19:30–21:30 (US) = UTC 12:30–14:30.
Entry is market on the close-back-in bar; the position is held until the broker's
SL/TP resolves it (per-trade SL/TP via the Signal seam once it lands; config %% as a
first-pass). Designed for 5m/15m.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import session_range


class AsianSessionStrategy(Strategy):
    name = "asian_session"

    def __init__(
        self,
        *,
        asian_start_utc: float = 23.0,
        asian_end_utc: float = 6.5,
        killzones_utc: tuple[tuple[float, float], ...] = ((7.0, 9.5), (12.5, 14.5)),
        warmup_bars: int = 320,
    ) -> None:
        self.asian_start_utc = asian_start_utc
        self.asian_end_utc = asian_end_utc
        self.killzones_utc = killzones_utc
        self._warmup = warmup_bars

    @property
    def warmup(self) -> int:
        return self._warmup

    def _in_killzone(self, ts: int) -> bool:
        h = (ts % 86_400_000) / 3_600_000.0
        return any(a <= h < b for a, b in self.killzones_utc)

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        # hold an open trade until the broker's SL/TP closes it
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        df = ctx.history(candle.symbol)
        if len(df) < self.warmup or not self._in_killzone(candle.ts):
            return Signal(Side.FLAT, reason="no-window")
        box = session_range(df, self.asian_start_utc, self.asian_end_utc)
        if box is None:
            return Signal(Side.FLAT, reason="no-box")
        asian_high, asian_low = box

        last = df.iloc[-1]
        # bull trap: swept below the box, closed back inside -> long.
        # Structure SL = just below the sweep low; TP = opposite side of the box (#016).
        if last["low"] < asian_low <= last["close"]:
            return Signal(Side.LONG, stop_loss=float(last["low"]), take_profit=asian_high,
                          reason=f"bull-trap sweep<{asian_low:.1f}")
        # bear trap: swept above the box, closed back inside -> short
        if last["high"] > asian_high >= last["close"]:
            return Signal(Side.SHORT, stop_loss=float(last["high"]), take_profit=asian_low,
                          reason=f"bear-trap sweep>{asian_high:.1f}")
        return Signal(Side.FLAT, reason="no-trap")
