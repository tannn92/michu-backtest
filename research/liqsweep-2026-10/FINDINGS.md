# Quét thanh khoản → đảo chiều: kết quả (2026-10-21)

Pre-register: `PREREG.md`, viết trước khi có số. Commit pre-register trước commit kết quả, sha trong `PREREG.sha256`.
Chạy lại bằng `python run.py` (khoảng 2 phút). Kết quả nằm ở `results.csv` và `verdict.json`; các event ở
`scratch/events.parquet` (bị gitignore).

Proxy: giá đâm thủng đáy (hoặc đỉnh) của N bar gần nhất, close quay lại trong biên, kèm volume spike ≥ 1,5× median.
Đo lợi nhuận net sau H bar, so với 50 bar ngẫu nhiên cùng coin, cùng năm, cùng trạng thái SMA200.

## Verdict theo pre-register (H*)
| frame | side | n | net (bps) | null (bps) | lift (bps) [CI cluster symbol] | TEST lift | verdict |
|---|---|---|---|---|---|---|---|
| **F-D 1D, N=20** | LONG (quét đáy) | 2.201 | −23 | −49 | +26 [−14, +66] | +31 | **KILL** (CI chứa 0) |
| **F-D 1D, N=20** | SHORT (quét đỉnh) | 3.221 | −39 | +20 | **−59 [−96, −25]** | −85 | **KILL** (ngược giả thuyết) |
| F-4 4h, N=30 | LONG | 11.162 | +6 | −40 | +46 [+30, +61] | +89 | INCONCLUSIVE (majors −7, alts +49: trái dấu) |
| F-4 4h, N=30 | SHORT | 12.232 | +6 | +3 | +3 [−15, +21] | −12 | KILL |
| F-H 1h, N=48 | LONG | 5.534 | −6 | −9 | +4 [−5, +12] | −7 | KILL |
| F-H 1h, N=48 | SHORT | 5.668 | −31 | −20 | −11 [−26, +1] | −15 | KILL |

Exploratory F-D:
- N=10: LONG INCONCLUSIVE (+64, majors −74), SHORT KILL.
- N=50: KILL cả hai side.

## Kiểm tra robustness (post-hoc, chỉ để làm rõ, không đổi verdict)
- **Phần lift dương của LONG đến từ vài ngày sập toàn thị trường.** Cùng một ngày có hàng chục alt quét đáy cùng lúc,
  ví dụ 23/05/2021, 13/01/2025, 04/11/2025, 10/03/2023.
  - Bootstrap theo **ngày** thay vì theo symbol thì mọi CI đều chứa 0. Ví dụ F-4 LONG +46 có CI [−33, +125], F-D LONG
    có CI [−187, +222].
  - Bỏ 10 ngày tốt nhất (khoảng 3–12% số event): F-4 LONG còn **−15 bps**, F-D LONG còn **−164 bps**.
- **Nhiều năm đổi dấu.** F-D LONG theo năm: 2021 +429, 2022 −221, 2023 +74, 2024 −25, 2025 +164, 2026 −194.
- **Majors âm ở mọi frame:** F-D LONG −143, F-4 LONG −7, F-H LONG +1.
- **Quét rồi reclaim không tốt hơn thủng luôn.** Control C-break (thủng đáy và đóng dưới) cho lift tương đương hoặc cao
  hơn (F-D +68, F-4 +8, F-H +24), và cũng tập trung vào cùng các ngày sập (10/10/2025, 12/05/2022, 05/02/2026). Cái có
  tác dụng là "ngày rơi mạnh có volume lớn" chứ không phải "quét rồi quay lại".
- **Quét đỉnh ở 1D đi ngược giả thuyết.** Sau khi chọc qua đỉnh 20 ngày rồi đóng dưới, giá thường **vẫn tiếp tục
  tăng**, nên short ngược lại bị lỗ: lift −59 bps, majors −181. Bootstrap theo ngày thì CI [−130, +14], tức không chắc
  chắn, nhưng chắc chắn không phải tín hiệu đảo chiều.

## Kết luận
- **Giả thuyết "quét hết thanh khoản thì quay đầu" không được ủng hộ** trên proxy giá + volume, ở cả 1D, 4h và 1h.
  - Phía quét đỉnh còn nghiêng về **tiếp diễn** hơn đảo chiều.
  - Phía quét đáy có bật nhẹ ở alt trên 4h, nhưng chỉ là hiệu ứng của **vài ngày flush toàn thị trường**. Nó không phụ
    thuộc vào việc reclaim, không có ở majors, và mất hẳn khi bỏ các ngày đó.
- **Giới hạn:** đây là proxy, không phải dữ liệu thanh lý thật theo mức giá. Dữ liệu đó chỉ có qua CoinGlass trả phí,
  hoặc data thanh lý on-chain của Hyperliquid (chỉ có từ khi collector chạy).
- Nếu muốn theo tiếp, ứng viên duy nhất là "ngày flush toàn thị trường (nhiều coin cùng thủng đáy kèm volume lớn) →
  long rổ alt 3–7 ngày". Đây là cơ chế hậu kiểm, n tính theo ngày rất nhỏ (khoảng vài chục), nên chỉ được
  pre-register mới và theo dõi forward.
