# DISCLOSURES — XAU (so với PREREG-XAU.md, sha trong PREREG-XAU.sha256)

Ghi TRƯỚC khi chạy bất kỳ con số verdict nào (chỉ có smoke test Binance 12 tháng chạy để kiểm tra code).

- **X1 — nguồn data.** Dukascopy tick trả 6–15 giây/request → 23 tháng ≈ 14k request ≈ 6 giờ. Dừng sau 17 ngày.
  Chart chuyển sang **Binance XAUUSDT perp 1 phút** (giá theo vàng spot). 17 ngày Dukascopy đã tải chỉ dùng để đo
  spread: median **$0,516**/oz (p25 0,46 · p75 0,58).
- **X2 — cửa sổ (chỉ thị user 11/12: "test trong 1 tháng gần đây thôi").** Verdict cell = fill trong
  **2026-11-01 → 2026-11-30**. Dữ liệu từ 12/2025 chỉ dùng làm warmup (swing, SMA200). Null lấy bar ngẫu nhiên trong
  cùng tháng 11/2026, cùng trạng thái SMA200. Không chia TRAIN/TEST được trong 1 tháng → điều kiện TEST bỏ; với
  n < 100 quy tắc PARKED áp dụng. Khai báo trước: nhiều khả năng PARKED.
- **X3 — chi phí primary** = spread median đo được $0,516 + commission $0,07 = **$0,59/oz khứ hồi**, cố định. Biến
  thể: gross; phí Binance (maker 2 bps vào/TP, taker 5 bps ra).
- **X4 — bối cảnh (không phải verdict):** cùng máy trên toàn bộ 12/2025 → 11/2026 Binance, cùng chi phí; k = 3/5/8.
- **X5 — smoke test trước X1–X4:** bin_k5 12 tháng với phí Binance đã chạy để kiểm tra code (LONG BE −0,33R, null
  −0,29R). Không đổi luật nào sau khi thấy số đó.
- **X6 — chi phí theo broker của user (chỉ thị 11/12, ảnh Exness):** 0,01 lot XAUUSD, Bid 3.658,369 / Ask 3.658,509,
  "Phí giao dịch ≈ 0,14 USD" = spread **$0,14/oz khứ hồi** (0,01 lot = 1 oz; không commission). Chạy lại cùng máy
  với COST = 0,14 → `results_xau_month_exness.csv`, `verdict_xau_month_exness.json`. Kết quả với $0,59 (X3) đã có
  trước X6 và được giữ nguyên trong `results_xau_month.csv`. Ghi chú: spread $0,14 là lúc chụp; spread gold thường
  giãn lúc ra tin/phiên Á, nên đây là kịch bản chi phí thấp.
