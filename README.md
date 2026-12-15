# michu-backtest — engine backtest trung thực (crypto, chứng khoán, vàng XAU)

Engine backtest event-driven viết bằng Python, chạy từng nến một và không nhìn trước tương lai. Phí, spread và slippage được lấy từ config. Kèm theo là hơn 100 campaign research đã chạy (`research/`), mỗi campaign có pre-register, kết quả và verdict.

> **Dành cho người muốn test chiến lược của mình:** clone repo về, mở bằng AI agent (Claude Code, Codex, Cursor…) rồi mô tả chiến lược bằng lời. Agent sẽ đọc `AGENTS.md` để biết quy trình. Phần dưới đây là để bạn tự chạy tay.

## Cài đặt

macOS / Linux:

```bash
python3 -m venv .venv && source .venv/bin/activate     # Python ≥ 3.11
pip install -e ".[dev]"
pytest -q                                              # ~970 test, vài giây
```

Windows (PowerShell). Cần Python ≥ 3.11 từ python.org, khi cài nhớ tick "Add python.exe to PATH":

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1      # nếu bị chặn: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -e ".[dev]"
pytest -q
```

## Chạy thử vàng 1 phút (ví dụ có sẵn)

```bash
hlbot backtest --strategy template_xau --config configs/xau_1m.yaml --start 2026-11-01 --end 2026-11-30 --ingest --out reports/xau
```

- `--ingest` tải nến 1 phút **XAUUSDT perp của Binance** (bám sát XAU/USD, không cần API key) vào `data_store/`. Chỉ cần thêm cờ này ở lần chạy đầu cho mỗi khoảng thời gian.
- Lệnh chạy xong sẽ in bảng metric và ghi ra `reports/xau/backtest.html` (equity curve), `backtest_trades.csv`, `backtest_equity.csv`.
- Phí trong `configs/xau_1m.yaml` mô phỏng **spread Exness ≈ $0,14/oz khứ hồi**. Quy đổi: 0,01 lot = 1 oz, 1 lot = 100 oz. Nếu dùng sàn khác hoặc tài khoản ECN có commission, sửa mục `execution.fees`.
- `template_xau` chỉ là ví dụ minh hoạ API (breakout N nến, TP 2R), **không phải chiến lược có lãi**. Lãi hay lỗ trong 1 tháng hầu như là nhiễu.

## Viết chiến lược của bạn

1. Copy `hlbot/strategies/template_xau.py` thành `hlbot/strategies/<ten_ban>.py`, đổi `name`, rồi viết luật vào `on_bar`.
2. Đăng ký class vào `REGISTRY` trong `hlbot/strategies/__init__.py`.
3. Thêm tham số vào `strategy.params` trong một file config (copy từ `configs/xau_1m.yaml`).
4. Chạy `hlbot backtest --strategy <ten_ban> --config configs/<file>.yaml --start … --end …`.

`on_bar(candle, ctx)` được gọi mỗi khi một nến đóng. Hàm trả về `Signal(side, stop_loss=…, take_profit=…, limit_price=…)`:

- Lệnh market khớp ở giá mở của nến kế tiếp.
- Lệnh limit khớp khi giá chạm mức đặt.
- Khối lượng được tính theo `risk.risk_per_trade_pct` % vốn trên khoảng cách SL.

## Cấu trúc

```
hlbot/core/        engine (tuần tự sự kiện, chống look-ahead), kiểu dữ liệu, Strategy ABC
hlbot/brokers/     SimBroker: khớp lệnh, phí, SL/TP, limit
hlbot/risk/        sizing, SL/TP, Guardian (cắt khi drawdown quá ngưỡng)
hlbot/backtest/    runner, metrics, report HTML, deflated Sharpe, multi-model portfolio
hlbot/data/        loader Binance (spot + futures), Hyperliquid, cổ phiếu Mỹ (stooq), VN; Parquet store
hlbot/strategies/  ~35 chiến lược đã viết sẵn (SMC, Wyckoff, Al Brooks, Volman, RSI, VWAP…)
hlbot/signals/     bộ dò setup dùng trong research (levels, prism, va-retest, pnf…)
configs/           mỗi chiến lược một YAML: universe, khung, phí, risk, params
research/          các campaign đã chạy: PREREG → FINDINGS → verdict
```

## Kết quả research cho tới nay

Phần lớn các ý tưởng price-action cơ học đều bị **KILL** sau khi tính phí và so với vào lệnh ngẫu nhiên có cùng SL/TP. Danh sách đầy đủ nằm trong `research/alpha-lab/registry/GRAVEYARD.md`. Một ví dụ về vàng: campaign `research/smc-protected-low-2026-12/` test mô hình SMC "sweep → fib 0,71 → order block" trên crypto, chứng khoán VN/Mỹ và XAU 1 phút, kèm report PDF.
