# Hướng dẫn cho AI agent: backtest chiến lược của người dùng

Người dùng sẽ mô tả **một chiến lược trading họ tự nghĩ ra**, thường là vàng XAU/USD khung nhỏ. Việc của bạn là biến mô tả đó thành luật cơ học, backtest trung thực, rồi báo kết quả thẳng thắn, kể cả khi kết quả xấu. Trả lời bằng ngôn ngữ người dùng đang dùng (thường là tiếng Việt).

## Quy trình (làm theo thứ tự)

1. **Làm rõ luật trước khi code.** Viết lại chiến lược thành các luật máy chạy được: điều kiện vào lệnh, giá vào (market ở nến sau hay limit tại mức nào), SL, TP, quản lý lệnh (dời SL về hoà vốn, trailing, chốt từng phần), khi nào huỷ lệnh chờ, khung thời gian, giờ giao dịch, một hay nhiều lệnh cùng lúc.
   - Mọi từ mơ hồ ("đỉnh", "sweep", "order block", "xu hướng", "vùng cung cầu") phải có định nghĩa bằng con số.
   - Hỏi người dùng những chỗ thực sự mơ hồ. Chỗ nào có mặc định hợp lý thì tự chọn và ghi rõ ra.
   - Cho người dùng xem bản luật và để họ xác nhận trước khi chạy.
2. **Pre-register trước khi có số.** Tạo `research/<ten>-<yyyy-mm>/PREREG.md`, ghi: luật, dữ liệu, chi phí, giai đoạn train/test, tiêu chí PASS/KILL. Đã thấy kết quả rồi thì không sửa luật để kết quả đẹp hơn. Nếu buộc phải đổi, ghi lý do vào `DISCLOSURES.md` trước khi chạy lại.
3. **Code** theo một trong hai cách bên dưới.
4. **Chạy**, rồi so với baseline ngẫu nhiên. Cách làm ở phần "Thế nào là có lợi thế".
5. **Báo cáo** trong `FINDINGS.md`:
   - Số lệnh, win rate, R trung bình mỗi lệnh sau phí, kèm khoảng tin cậy.
   - Max drawdown.
   - Kết quả so với baseline ngẫu nhiên.
   - Kết quả theo từng tháng hoặc từng tuần.
   - Các giới hạn của phép test.
   - Nói rõ verdict. Nếu người dùng cần, xuất PDF (có mẫu: `research/smc-protected-low-2026-12/report/make_report_xau.py`).

## Hai cách code

**A. Engine (`hlbot/`)**: hợp với chiến lược chạy theo từng nến, lệnh market/limit, SL/TP cố định.

- Copy `hlbot/strategies/template_xau.py`, đăng ký vào `hlbot/strategies/__init__.py`, rồi tạo config từ `configs/xau_1m.yaml`.
- Lệnh chạy: `hlbot backtest --strategy <name> --config configs/<x>.yaml --start YYYY-MM-DD --end YYYY-MM-DD [--ingest] --out reports/<x>`
- Viết thêm test cho chiến lược trong `tests/`. Xem `tests/test_*` của các chiến lược có sẵn để làm theo.

**B. Harness vectorized riêng (numpy/pandas)**: hợp khi cần quét nhiều tham số, chạy nhanh, tự mô phỏng khớp lệnh hoặc quản lý lệnh phức tạp (dời SL về hoà vốn tại +1R, huỷ lệnh chờ, nhiều biến thể).

- Mẫu hoàn chỉnh cho vàng 1 phút: `research/smc-protected-low-2026-12/xau/`, gồm:
  - `fetch_xau.py`: tải nến XAUUSDT 1 phút theo tháng từ data.binance.vision
  - `run_xau.py`: tìm setup, khớp lệnh limit, thoát lệnh có dời SL về hoà vốn
  - `run_xau_month.py`: baseline ngẫu nhiên và bootstrap
  - `PREREG-XAU.md`, `FINDINGS-XAU.md`

## Dữ liệu vàng

- **Binance USDⓈ-M `XAUUSDT` perp, nến 1 phút**: bám sát XAU/USD spot, có từ khoảng 12/2025, miễn phí, không cần API key.
  - Cách A: `--ingest` trong config `xau_1m.yaml` (đã trỏ sẵn `fapi.binance.com`).
  - Cách B: `fetch_xau.py binance`.
- **Dukascopy XAUUSD tick (bid/ask)**: dài hơn và có spread thật, nhưng tải rất chậm (khoảng 10 giây mỗi giờ dữ liệu). Code tải có trong `fetch_xau.py duka`.
- Khung lớn hơn 1 phút: resample từ 1 phút. Không bao giờ dùng nến chưa đóng.

## Chi phí: luôn tính, luôn báo

- **Exness Standard**: spread khoảng $0,14/oz khứ hồi; 0,01 lot = 1 oz; 1 lot = 100 oz.
  - Phí tính theo R = spread / khoảng SL tính bằng $/oz, **không phụ thuộc số lot**.
  - Ví dụ: SL $8 → khoảng 0,018R mỗi lệnh. SL $1 → 0,14R mỗi lệnh. Scalp SL ngắn bị phí ăn rất nặng.
- Sàn ECN: thêm commission (ví dụ $7/lot khứ hồi = $0,07/oz).
- Luôn báo cả kết quả gross (0 phí) lẫn net, để người dùng thấy phí ảnh hưởng bao nhiêu.
- Swap qua đêm của CFD không được mô phỏng. Nếu chiến lược giữ lệnh qua đêm, phải nói rõ điều này.

## Thế nào là có lợi thế (đừng tự lừa mình)

- **Baseline ngẫu nhiên:** cùng khoảng thời gian, cùng điều kiện xu hướng nếu chiến lược có lọc xu hướng, cùng % SL và % TP, cùng luật quản lý lệnh, nhưng điểm vào ngẫu nhiên. Lợi thế = R của chiến lược − R của baseline.
  - Với SL/TP 1:2.5, chỉ cần thắng khoảng 29% là đã hoà vốn. Win rate cao hay thấp tự nó không nói lên gì.
- **Khoảng tin cậy:** bootstrap theo cụm ngày. Nếu khoảng tin cậy của lợi thế chứa 0 thì chưa có lợi thế.
- **Số lệnh:** dưới 100 lệnh thì chưa kết luận được. Cứ báo là "PARKED, cần thêm dữ liệu", đừng gọi là có lãi.
- **Ngoài mẫu:** chọn tham số trên giai đoạn train, rồi chạy một lần duy nhất trên giai đoạn test. Đã chạy test thì không được quay lại chỉnh tham số.
- **Khớp lệnh bảo thủ:**
  - Limit chỉ tính khớp khi giá **xuyên qua** mức đặt, không tính khi chỉ chạm.
  - Ở nến khớp, nếu cùng chạm SL và TP thì tính SL.
  - Không dùng high/low của nến hiện tại để ra quyết định cho chính nến đó.
- Báo cả mặt xấu: tháng lỗ, drawdown, số lần thua liên tiếp dài nhất.

## Windows

Repo chạy được trên Windows.
- Tạo venv: `py -m venv .venv`, rồi kích hoạt bằng `.venv\Scripts\Activate.ps1`.
- Dùng PowerShell thì đường dẫn viết bằng `\`, còn trong code Python thì luôn dùng `pathlib`.
- Windows không có `fork`, nên harness mẫu sẽ tự chạy tuần tự. Nếu muốn chạy song song, dùng `ProcessPoolExecutor` và để code dưới `if __name__ == "__main__":`; worker phải tự nạp dữ liệu, không được dựa vào biến global.
- Font cho PDF: `C:\Windows\Fonts\arial.ttf` (bold: `arialbd.ttf`, italic: `ariali.ttf`). Hàm `_font()` trong `make_report.py` tự tìm các file này.

## Lệnh hữu ích

```bash
pip install -e ".[dev]" && pytest -q
hlbot backtest --help
hlbot portfolio --config configs/portfolio.yaml --start ... --end ...   # nhiều chiến lược cùng lúc
```

Đừng commit `data_store/`, `*.parquet` hay thư mục `scratch/`, vì `.gitignore` đã chặn các thứ này.
