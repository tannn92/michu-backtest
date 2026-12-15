# SMC protected low → fib 0.71 trên XAU 1 phút, có dời SL về hoà vốn tại +1R — pre-register (2026-12-11, TRƯỚC khi có số)

User 11/12, sau verdict KILL ở crypto/VN/Mỹ: "thử chỉnh lại, nếu R:R = 1 thì cài SL = hoà vốn đi, test chart 1p XAU".
**Máy setup giữ nguyên** `../PREREG.md` (swing fractal, sweep, BOS đóng thân, H, U > E, OB, E = 0,71, SL dưới P 0,1%,
TP = H, chờ ≤ 100 bar, huỷ khi đỉnh mới, time-stop 300 bar, một vị thế, bar khớp chỉ tính SL, cùng bar SL+TP → SL).

## Thay đổi được test: break-even (BE)
- Sau khi khớp, từ bar **sau** bar mà high ≥ entry + 1R (1R = entry − SL), SL = entry. Bar khớp không dùng để kích hoạt.
- Kích hoạt và chạm SL mới cùng một bar không xảy ra (SL mới chỉ có hiệu lực từ bar kế tiếp) — bảo thủ.
- Lệnh thoát ở BE vẫn chịu phí → R hơi âm.
- So sánh: **BE** (user) vs **NoBE** (luật gốc), cùng setup, cùng lệnh khớp.

## Data
- **D-XAU (primary):** XAUUSD spot, tick Dukascopy (`datafeed.dukascopy.com/.../{h}h_ticks.bi5`, bid/ask), gộp thành
  nến 1 phút theo **mid** = (bid+ask)/2; spread của phút = median(ask − bid) trong phút. Phút không có tick → không có
  bar. Giờ UTC. **2025-01-01 → 2026-11-30.** TRAIN = 2025, TEST = 2026.
  (Endpoint nến 1 phút của Dukascopy trả 503 ngày 11/12 nên dựng từ tick; dữ kiện trước khi đóng băng: spread
  median một giờ mẫu 06/2025 = $0,64.)
- **B-XAU (phụ):** Binance USDⓈ-M `XAUUSDT` perp, nến 1 phút `data.binance.vision`, 2025-12 → 2026-11.
- **C4 (phụ, exploratory):** crypto 4h 73 perp như `../PREREG.md` primary, chỉ thêm BE.

## Chi phí
- **D-XAU primary:** vào ở mid + nửa spread phút vào, ra ở mid − nửa spread phút ra (tức trả spread thật), cộng
  commission $0,07/oz khứ hồi (ECN ~$7/lot). Biến thể: **gross** (0 chi phí) và **spread cố định $0,20** khứ hồi.
- **B-XAU:** maker 2 bps vào / TP maker 2 bps / SL, BE, time taker 5 bps. Biến thể gross. Không tính funding.
- **C4:** như `../PREREG.md` (taker 5 bps/side + funding).

## Tham số
- k = 5 primary; k = 3, 8 exploratory. LONG primary; SHORT (mirror) phụ.
- Null N-rand: 50 bar ngẫu nhiên cùng năm, cùng trạng thái close vs SMA200 (1m), vào ở close (+ chi phí phút đó),
  **cùng % SL/TP và cùng luật BE/NoBE**. Ablation N-nosweep như cũ.
- CI: bootstrap cụm theo **ngày** (một công cụ duy nhất), 2.000 lần, 95%.

## Tiêu chí (D-XAU, k=5, LONG, BE, chi phí primary)
- **PARKED** nếu FULL n < 100 hoặc TEST n < 30.
- **PASS** khi đồng thời: FULL mean net R > 0 với CI dưới > 0; lift_rand FULL CI dưới > 0; TEST R > 0 và TEST lift > 0;
  lift_sweep > 0.
- **KILL-4** nếu đạt hết trừ lift_sweep. **KILL** nếu lift_rand CI chứa 0 hoặc ≤ 0, hoặc TEST lift ≤ 0.
  **INCONCLUSIVE** còn lại.
- Báo cáo thêm (không đổi verdict): BE − NoBE trên cùng lệnh; gross; spread tính theo R; B-XAU; C4 + BE; k = 3/8.
