# DISCLOSURES — `vn-flow-fundamental-2026-09`

Nhật ký giao thức. Mọi thứ lệch khỏi PREREG, mọi lần chạy lại, mọi giới hạn đã biết đều nằm
ở đây. PREREG đóng băng `sha256 78fda809067f1c92a08203d999de67f80e14a38320026374c1cd8b3cd059c115`
lúc `2026-09-03T13:03:11Z` (`PREREG.sha256`), **trước** khi tồn tại bất kỳ số signal→return nào.

---

## 1. HÀNH ĐỘNG DỮ LIỆU TRƯỚC KHI ĐÓNG BĂNG (được phép, có khai)

Trong lúc soạn PREREG, đo phủ dữ liệu (chỉ coverage, không có return) phát hiện **43/475 mã
từng vào rổ top-100 thanh khoản hoàn toàn không có file khối ngoại / BCTC** — và **toàn bộ
43 mã đó là mã ĐÃ HUỶ NIÊM YẾT** (AMD, FLC, HAI, HVG, ROS, IBC, LTG, VIS…). Nguyên nhân:
collector `vn_alt_refresh` được chạy với `--exchanges HSX,HNX,UPCOM`, chưa chạy nhóm
`DELISTED`. Để nguyên thì mọi look sẽ được tặng đúng món quà survivorship mà campaign
`vn-graveyard-transfer` đã đo là **+9,65%/yr** ở dạng khác.

**Hành động:** chạy bổ sung đúng 43 mã đó
(`vn_alt_refresh --group foreign|financials --exchanges DELISTED --symbols <43 mã>`),
xong lúc 2026-09-03 20:00 giờ VN — foreign 41 ok / 1 empty / 1 partial, financials 32 ok /
11 partial. Store sau bổ sung: 1.564 file `foreign/`, 1.422 thư mục `financials/`.
Còn **1/475** mã không có dữ liệu khối ngoại (SSI không trả).

Việc này diễn ra **trước** khi đóng băng PREREG, và số phủ dữ liệu sau bổ sung được ghi vào
PREREG §3e trước khi tính sha256. Không có phép tính return nào chạy trước mốc đóng băng.

---

## 2. GIỚI HẠN DỮ LIỆU KHÔNG VÁ ĐƯỢC (đã khai trong PREREG §3, nhắc lại để FINDINGS trích)

1. **Lịch sử khối ngoại bị cắt theo sàn hiện tại.** SSI phục vụ lịch sử theo sàn mã đang
   niêm yết; mã chuyển sàn mất phần trước khi chuyển. Kết quả: phủ dữ liệu trên top-100 chỉ
   **59-81% giai đoạn 2009-2017**, đạt **100% từ 2019**. Không nguồn miễn phí nào vá.
   ⇒ TRAIN của trục A yếu hơn TEST về chất lượng dữ liệu; mọi verdict A phải đọc kèm V12
   (breakdown kỷ nguyên phủ).
2. **`publish_date` chỉ có từ 2018Q1.** Kỳ trước dùng lag pháp định (+45/+90 ngày). Đây là
   **đổi phương pháp giữa mẫu**, nằm gần ranh TRAIN/TEST. Battery V11 chạy lag pháp định cho
   MỌI kỳ để đo xem việc đổi phương pháp có tạo ra kết quả không.
3. **Giá trị BCTC là bản restate mới nhất.** Không có lịch sử phiên bản → survivorship-of-
   restatement nhỏ, hướng lệch: nếu công ty điều chỉnh giảm lợi nhuận sau kiểm toán, ta thấy
   bản đã giảm (bi quan) — nhưng nếu điều chỉnh tăng, ta thấy bản đã tăng (lạc quan). Không
   đo được với nguồn hiện có.
4. **Báo cáo lưu chuyển tiền tệ quý xuất hiện muộn** ⇒ `accrual` (B4) phủ 3% năm 2009,
   52% năm 2012, ≥90% từ 2014. B4 trên thực tế là nghiên cứu từ ~2013-2014 ⇒ **power thấp
   hơn** ba look B kia, không phải kết quả mạnh hơn/yếu hơn.
5. **Phần thoả thuận (block/deal) nằm TRONG `net_val`** (đo: `buy_val_deal ≤ buy_val` trên
   100% dòng). Look A primary dùng tổng đã công bố; battery V4 chạy bản chỉ-khớp-lệnh.
6. **10 phiên REE 2008-2011 có dòng khối ngoại nhưng kho GIÁ không có nến** (SSI có lỗ thật
   ở vài mã thanh khoản — DATA.md §2b quality note 2). qa_smoke check dạng chặt vì thế
   **FAIL** (nonzero=10) và check dạng có ngưỡng PASS (10/khoảng 37.000 phiên = 0,027%).
   Đây là lỗ của kho giá, không phải lỗi kho khối ngoại; panel đã coi các phiên đó là FILLED.
   Không sửa, không che.
7. **Không có giá trị vốn hoá thị trường lịch sử độc lập.** `mcap` được dựng
   = `paid_in_capital/10.000 × close_t`. Đối chiếu với `ratio.numberofsharesmktcap` (VCI,
   2018Q1+) trên 8 mã lớn: tỷ lệ trung vị **1,000** (SSI 0,995). Trước 2018 không có nguồn
   độc lập để đối chiếu; cổ phiếu quỹ không bị trừ.

---

## 3. LỆCH KHỎI PREREG

*(mục này được điền khi chạy; nếu trống nghĩa là TEST chạy đúng nguyên văn PREREG)*

---

## 4. LẦN CHẠY

| # | Lệnh | Kết quả |
|---|---|---|
| smoke | `qa_smoke.py <scratch>` | 24/25 PASS (`out_smoke.txt`); FAIL duy nhất = mục 2.6 ở trên |
| gate | `harness.py <scratch> gate` | 2026-09-03T13:05Z: FAIL đúng như thiết kế (`alt-data batch idle 330s < 900s`) — collector vừa chạy xong; chờ hết cửa sổ idle rồi chạy lại |

*(bổ sung khi chạy TEST)*

---

## 5. TÍNH TÁI LẬP

Toàn bộ harness là **tất định**: null dùng `np.random.default_rng(seed)` với seed 0..49 cố
định; không có tham số ngẫu nhiên nào khác. Chạy lại cùng store cho ra bit-identical. QA
(G4) có thể tái lập bằng:

```
.venv/bin/python research/vn-graveyard-transfer-2026-09/vn_store.py <scratch>
.venv/bin/python research/vn-flow-fundamental-2026-09/qa_smoke.py <scratch>
.venv/bin/python research/vn-flow-fundamental-2026-09/harness.py <scratch>
```

Panel dùng cho TEST: 1.608 mã × 5.636 phiên, 2004-01-05 → 2026-08-28, FILLED 20,3%,
lock UP 1,51% / DOWN 1,26% — **trùng tuyệt đối** panel của `vn-graveyard-transfer-2026-09`
và `vn-index-add-2026-09`, nên ba campaign VN so sánh trực tiếp được.

---

## 6. PHẠM VI

Tier-1 / STAGE-1 DISCOVERY. Không có engine validation, không có forward paper. michu
**không có venue VN**. Campaign này không cho phép bất kỳ config, vốn, hay thay đổi live
nào. Không đụng `hlbot/live`, `hlbot/risk`, `configs/`. Chỉ đọc dữ liệu (ngoài lần bổ sung
collector ở mục 1, ghi vào `data_store/stock_vn_alt/`).
