"""MẪU chiến lược vàng — copy file này, đổi tên, viết luật của bạn vào ``on_bar``.

Luật ví dụ (chỉ để minh hoạ cách dùng API, KHÔNG phải chiến lược có lãi):

- LONG khi nến vừa đóng cửa vượt đỉnh cao nhất của ``lookback`` nến trước đó
  (breakout). SL = đáy thấp nhất của ``lookback`` nến đó, TP = entry + ``rr`` × R.
- SHORT đối xứng.
- Đang có lệnh thì giữ nguyên (để SL/TP tự đóng).

Cách engine chạy (quan trọng, để không "nhìn trước tương lai"):

1. Mỗi khi một nến ĐÓNG, engine gọi ``on_bar(candle, ctx)``. ``ctx.history(sym)`` chỉ chứa
   các nến đã đóng tới nến hiện tại (DataFrame: ts, open, high, low, close, volume).
2. Bạn trả về một ``Signal``: hướng mong muốn (LONG / SHORT / FLAT) + gợi ý ``stop_loss``,
   ``take_profit`` (giá tuyệt đối) và tuỳ chọn ``limit_price`` (lệnh chờ).
3. Lệnh market khớp ở giá MỞ của nến KẾ TIẾP (± slippage). Lệnh limit khớp khi giá chạm.
   SL/TP được broker kiểm tra trên từng nến sau đó; phí lấy từ ``execution.fees`` trong config.
4. Khối lượng do Risk tính: rủi ro ``risk.risk_per_trade_pct`` % vốn trên khoảng SL.

Chạy:  hlbot backtest --strategy template_xau --config configs/xau_1m.yaml \
         --start 2026-11-01 --end 2026-11-30 --ingest --out reports/xau
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal


class TemplateXau(Strategy):
    name = "template_xau"

    def __init__(self, *, lookback: int = 20, rr: float = 2.0) -> None:
        self.lookback = lookback
        self.rr = rr

    @property
    def warmup(self) -> int:
        # số nến cần có trước khi chiến lược bắt đầu ra quyết định
        return self.lookback + 2

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        sym = candle.symbol
        pos = ctx.position(sym)
        if pos is not None and pos.side is not Side.FLAT:
            # đang có lệnh: giữ, để SL/TP xử lý
            return Signal(pos.side, reason="hold")

        df = ctx.history(sym)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")

        prev = df.iloc[-(self.lookback + 1):-1]   # lookback nến TRƯỚC nến vừa đóng
        hi, lo = float(prev["high"].max()), float(prev["low"].min())
        close = float(candle.close)

        if close > hi:                     # breakout lên
            risk = close - lo
            if risk > 0:
                return Signal(Side.LONG, stop_loss=lo, take_profit=close + self.rr * risk,
                              reason=f"breakout>{hi:.2f}")
        if close < lo:                     # breakout xuống
            risk = hi - close
            if risk > 0:
                return Signal(Side.SHORT, stop_loss=hi, take_profit=close - self.rr * risk,
                              reason=f"breakdown<{lo:.2f}")
        return Signal(Side.FLAT, reason="no-setup")
