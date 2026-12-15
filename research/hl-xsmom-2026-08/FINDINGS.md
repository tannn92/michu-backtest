# FINDINGS — hl-xsmom (XS momentum trên universe HL-native) — 2026-08-30

**VERDICT: FORWARD-WATCH (monitor M7) — đúng trần cho phép của PREREG** (xuất xứ peeked).
Look tốt nhất: **L2_mom14_h5 declared(+)** — mom 14 ngày, hold 5, top-30 HL, sổ có funding.

## 8 look (net, funding-aware; FULL 2023-05→ / A 2023-05..2024-12 / B 2025-01→)

| Look | full | A | B | turn/yr | price_cum | fund_cum |
|---|---|---|---|---|---|---|
| L1_mom7_h1 + | +0.46 | +0.49 | +0.43 | 183 | +0.85 | −0.11 |
| L4_mom7_h5 + | +0.48 | +0.30 | +0.71 | 81 | +0.64 | −0.10 |
| **L2_mom14_h5 +** | **+1.21** | +0.61 | **+1.84** | 58 | +1.16 | −0.09 |
| L3_mom30_h5 + | +0.26 | +0.24 | +0.28 | 41 | +0.37 | −0.08 |
| (mirror −) | −0.58..−1.66 | | | | | |

Mirror âm đối xứng đẹp → tín hiệu có cấu trúc, không phải noise hai chiều cùng dương.
Funding drag ~8% của price-pnl, không đảo kết luận (long leg trả, short leg thu bù một phần).

## Luật verdict (a)-(e) — từng điều kiện

- (a) B ≥ 1.0: **+1.84 ✓**; full ≥ 0: +1.21 ✓
- (b) crash-strip top-20 ngày > 0: **+0.07 ✓ NHƯNG chỉ vừa lách** — top-20 ngày gánh gần
  toàn bộ Sharpe (1.21 → 0.07). Hương kill-type-3 rõ; luật chỉ đòi >0 nên qua, ghi to.
- (c) cost×1.5: +1.12 ✓; delay+1d: +0.87 ✓ (đều > 0.5)
- (d) top-20: +0.91 / top-50: +1.05 — cùng dấu ✓
- (e) loại coin <120d: +1.03 (B +1.63) ✓ — **KHÔNG phải listing-drift mặc áo momentum**.
  Bonus: loại 9 coin HL-only → +1.20 (không đổi) — hiệu ứng nằm ở CẤU TRÚC RỔ
  (top-30 theo volume HL ≠ top-50 theo volume Binance), không phải ở coin HL-exclusive.

## Diagnostics

- Offset-dispersion (h5): median +1.03, range [+0.69, +1.20] — median vẫn ≥1, offset 0 gần đỉnh.
- Phase: up +2.1 / down +0.6 / side +0.7; H06-18@2024 +2.4, **H24-36@2024 +3.0 (band hiện
  tại — sổ này đang trong phase đẹp của nó)**; H00-06@2024 −1.7. Chỉ có chu kỳ 2024 → n=1
  mỗi band, không kiểm chứng chéo được (panel HL 2023-02→).
- **DSR (n_trials=283) = 0.001** — về mặt thống kê KHÔNG phân biệt được với may mắn sau
  toàn bộ số look của sweep. Đây là lý do trần FORWARD-WATCH là đúng đắn: giá trị chứng
  minh duy nhất nằm ở dữ liệu TƯƠNG LAI.

## Khai báo trung thực

PREREG header ghi "14 look" nhưng danh sách đóng băng = 8 (L1-L4 × 2 chiều) — danh sách
liệt kê là chuẩn (tiền lệ phase-lens); DSR vẫn dùng n_trials=283 phía bảo thủ. Coin-age
left-censored tại 2023-02-26 (ảnh hưởng vài tháng đầu FULL). Mẫu 2.3 năm, một chu kỳ.

## M7 — dòng monitor đề xuất cho registry (PM commit)

| M7 | XS mom14 hold-5 top-30 HL-native, sổ funding-aware (L2+) | chấm hàng tháng trên panel HL refresh | từ 2026-08-30 | promote: 12 tháng forward net Sharpe ≥ 0.8 → G4 + Tier-2; kill-trigger: crash-strip forward < 0 hoặc 6 tháng đầu net < −0.5 |
