# DISCLOSURES — smc-protected-low-2026-12

Sai lệch / ghi chú so với `PREREG.md` (sha 4eb9ae8d…). Không cái nào đổi verdict.

- **D1 — seed RNG.** Bản đầu dùng `hash((cfg, sym))` (bị salt theo process → không tái lập). Đổi sang
  `zlib.crc32` **trước** lần chạy đầy đủ duy nhất. Chỉ ảnh hưởng mẫu null.
- **D2 — biến thể fill "touch" suy biến.** E là số thực liên tục nên `low ≤ E` và `low < E` gần như không bao giờ khác
  nhau: touch cho đúng cùng 2.209 lệnh. Biến thể này không đo được gì; muốn đo đúng cần "chạm trong 1 tick" (dữ liệu
  tick-size theo coin, không làm).
- **D3 — thứ tự trong cùng một nến chờ:** nếu nến vừa vượt H vừa xuống dưới E thì coi là huỷ (không khớp). Bảo thủ
  theo hướng bỏ sót lệnh thắng; PREREG không nói rõ.
- **D4 — "setups" đếm theo từng cặp (P, H):** cùng một protected low cho nhiều setup khi đỉnh mới liên tục hình
  thành. Lệnh trùng thời gian bị loại bởi luật một vị thế/coin (cột `overlap_skip`).
- **D5 — kiểm tra trung thành (trước khi chạy đầy đủ):** in 4 setup BTC 4h gần nhất (03–08/2026), xác nhận fib = 0,71,
  protected low được giữ khi tạo đỉnh mới, SL/TP đúng mức. Không có ảnh chart tác giả để đối chiếu từng lệnh.
- **D6 — post-hoc (không đổi verdict):** bảng theo năm, bỏ 10 ngày tốt nhất.

## Addendum cổ phiếu (`PREREG-STOCKS.md`, sha 4f358133…)
- **S1 — VN30 "majors"** = 77 mã từng có mặt trong VN30 (`index_membership.csv`, ADD/DROP từ 2012). Mã hiện diện trước
  2012 không có trong danh sách ADD nên có thể thiếu vài mã của rổ gốc.
- **S2 — lệnh rủi ro siêu nhỏ (post-hoc, không đổi verdict).** `us_h_nosweep` SHORT có một lệnh NVDA 20/11/2025 với
  SL cách entry 0,069% → +119R; một mình lệnh này đẩy mean của ablation đó lên +0,76R. PREREG không có bộ lọc
  khoảng SL tối thiểu. Lệnh này nằm trong ablation, không nằm trong ô verdict nào.
- **S3 — VN TRAIN ít lệnh hơn TEST** (583 so với 1.792) vì bộ lọc thanh khoản ≥ 1 tỷ VND/phiên loại phần lớn mã trước
  2018. Không phải lỗi.
- **S4 — SL ở VN lỗ trung bình −1,18R** chứ không phải −1R: gap qua SL, khoá T+2/T+3 và ngày đóng sàn làm lệnh thoát
  muộn; 10,4% lệnh lỗ quá −1,2R. Đây là ma sát thật của thị trường, đã có trong PREREG.
