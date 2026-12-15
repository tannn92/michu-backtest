# XAU 1 phút + dời SL về hoà vốn tại +1R: kết quả (2026-12-11)

Pre-register `PREREG-XAU.md` (commit `65dd668`), sai lệch `DISCLOSURES-XAU.md` X1–X6 (đều ghi trước khi chạy số tương
ứng). Chart: Binance XAUUSDT perp 1 phút. Chi phí: Exness $0,14/oz (X6) và $0,59/oz (X3).
Chạy lại: `XAU_COST=0.14 XAU_TAG=_exness ../../../.venv/bin/python run_xau_month.py` (~3 phút).

## Cửa sổ user yêu cầu: 11/2026 (k=5) — **PARKED (n < 100)**, không kết luận được
| side | luật | n | chạm TP | về BE | R/lệnh (Exness) [CI ngày] | ngẫu nhiên | lift [CI] |
|---|---|---|---|---|---|---|---|
| LONG | **BE** | 56 | 32% | 14% | −0,19 [−0,40; +0,08] | −0,12 | −0,07 [−0,28; +0,20] |
| LONG | NoBE | 55 | 36% | – | −0,23 [−0,47; +0,05] | −0,09 | −0,14 [−0,38; +0,14] |
| SHORT | **BE** | 75 | 41% | 8% | +0,18 [−0,05; +0,41] | +0,03 | +0,15 [−0,08; +0,39] |
| SHORT | NoBE | 74 | 42% | – | +0,15 [−0,08; +0,39] | +0,03 | +0,12 [−0,12; +0,35] |

Một tháng = 56–75 lệnh; mọi CI chứa 0. Bỏ điều kiện sweep: LONG −0,12R, SHORT **+0,35R** → ở tháng này phần SHORT
dương không đến từ sweep/protected low (lift_sweep −0,17).

## Bối cảnh 12 tháng (12/2025 → 11/2026, Exness, k=5)
| side | luật | n | R/lệnh [CI] | ngẫu nhiên | lift [CI] |
|---|---|---|---|---|---|
| LONG | BE | 730 | **−0,08 [−0,15; −0,01]** | −0,04 | −0,04 [−0,11; +0,04] |
| LONG | NoBE | 710 | −0,09 [−0,17; −0,01] | −0,04 | −0,05 [−0,12; +0,03] |
| SHORT | BE | 787 | +0,06 [−0,01; +0,14] | +0,02 | +0,04 [−0,03; +0,12] |
| SHORT | NoBE | 775 | +0,06 [−0,02; +0,14] | +0,03 | +0,03 [−0,05; +0,12] |

k=3 và k=8 cùng bức tranh (LONG ≤ 0, SHORT quanh 0, lift CI qua 0).

## Đọc
- **Dời SL về hoà vốn gần như không đổi kỳ vọng:** +0,01R (12 tháng) đến +0,04R (11/2026). Nó biến ~10–14% lệnh
  thành hoà (−phí) nhưng cũng cắt mất một phần lệnh lẽ ra chạm TP (LONG chạm TP 33% → 31%). Đúng như lý thuyết: dời
  stop đổi phân phối kết quả, không tạo edge.
- **Phí không phải vấn đề ở XAU 1m:** spread Exness $0,14 chỉ ≈ 0,015R (SL median ~$8–10). Vấn đề là **gross**: LONG
  gross −0,07R/lệnh trong 12 tháng.
- **Không hơn ngẫu nhiên:** mọi lift của mô hình đầy đủ có CI chứa 0, ở cả 1 tháng và 12 tháng.
- Ablation đáng ghi nhưng không phải verdict: bản **không sweep** SHORT 12 tháng +0,09R, lift +0,08 [+0,01; +0,15] — một
  ô trong ~48, ngược với claim của mô hình (sweep lại làm tệ đi), cần pre-register riêng nếu muốn theo.

## Kết luận
Mô hình gốc không có lợi thế trên XAU 1m; dời SL về hoà vốn tại +1R không sửa được điều đó. 1 tháng là quá ít để
kết luận theo bất kỳ hướng nào (PARKED); 12 tháng cho LONG âm có ý nghĩa và SHORT ngang ngẫu nhiên.
