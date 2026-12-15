# SMC protected low → fib 0.71 — mở rộng sang cổ phiếu VN và Mỹ — pre-register (2026-12-11, TRƯỚC khi có số)

User hỏi 11/12, sau verdict crypto KILL (`FINDINGS.md`, commit `ca1bc96`): "với chứng khoán VN và Mỹ thì sao?".
**Máy setup giữ nguyên** theo `PREREG.md` §"Định nghĩa cơ giới" (swing, sweep, BOS, H, U > E, OB, E = 0,71, SL dưới
P 0,1%, TP = H, chờ ≤ 100 bar, huỷ khi đỉnh mới, time-stop 300 bar, một vị thế/mã). Chỉ thay data, chi phí và ma sát
thị trường như dưới đây. Null N-rand (cùng mã, năm, trạng thái SMA200, cùng SL%/TP%, 50 lần) và ablation N-nosweep,
OB off giữ nguyên định nghĩa.

## VN (primary của addendum)
- **Data:** panel `research/vn-graveyard-transfer-2026-09/vn_store.py` (không sửa), 1D, toàn bộ mã STOCK của
  `data_store/stock_vn` (HOSE/HNX/UPCOM, có mã đã huỷ niêm yết = kiểm soát survivorship), 2004-01 → 2026-08.
  TRAIN = fill ≤ 2017, TEST = fill ≥ 2018. "Majors" = mã có trong VN30 snapshot bất kỳ (nếu đọc được), không thì bỏ c4.
- **Chỉ LONG** (VN không bán khống cổ phiếu được).
- **k = 3** primary; k = 5 phụ.
- **Thanh khoản:** setup chỉ được đặt lệnh nếu median turnover 20 phiên trước ≥ 1 tỷ VND và giá ≥ 1.000 VND.
- **Phiên không giao dịch** (panel ffill, H = L = C, volume 0): không được khớp, không được thoát trên phiên đó.
- **T+ settlement:** phiên bán sớm nhất = fill + 3 phiên trước 2022-08-29, fill + 2 phiên từ ngày đó. Trước phiên bán
  được, SL/TP không thực hiện; tại phiên bán được đầu tiên áp luật gap (open dưới SL → thoát ở open). Không có luật
  "bar khớp chỉ tính SL" (không bán được trong ngày).
- **Giá sàn:** phiên đóng sàn (`lim_dn`) không bán được → SL dời sang phiên bán được kế tiếp (thoát ở open nếu open
  ≤ SL, không thì ở SL nếu chạm, …).
- **Chi phí:** mua 15 bps, bán 25 bps (= 40 bps khứ hồi, quy ước repo). Không funding.
- **Null:** entry ở close một phiên có giao dịch và đủ thanh khoản; cùng T+ và luật sàn, cùng chi phí.
- **CI:** cluster bootstrap theo mã, 2.000 lần; thêm theo ngày.

## Mỹ (phụ — mẫu nhỏ, khai báo trước là nhiều khả năng PARKED)
- **Data:** 14 mã `data_store/stock` (AAPL AMZN GOOGL JNJ JPM META MSFT NVDA QQQ SPY TSLA V WMT XOM) — danh sách mega-cap
  hiện tại = **thiên lệch sống sót** cho phía LONG.
  - **U-D:** 1D, 2016-07 → 2026-06, k = 3. TRAIN ≤ 2021, TEST ≥ 2022.
  - **U-H:** 1h (giờ RTH), 2023-08 → 2026-07, k = 5. TRAIN ≤ 2024, TEST ≥ 2025.
- LONG và SHORT (mirror). Chi phí 2 bps/side, không tính phí vay short, không funding. Không có T+ hay biên độ.
- "Majors" = SPY, QQQ (c4 chỉ xét khi n ≥ 20).

## Tiêu chí
Giống hệt `PREREG.md` (PARKED n < 100 FULL hoặc < 30 TEST · PASS 5 điều kiện · KILL-4 · KILL · INCONCLUSIVE).
Verdict chính của addendum = **VN 1D k=3 LONG**. Mỹ, k = 5 và các ablation = nhất quán/EXPLORATORY.
Sai lệch ghi tiếp vào `DISCLOSURES.md` (mục S1, S2, …).
