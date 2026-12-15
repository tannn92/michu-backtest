# DISCLOSURES — `vn-foreign-index-add-2026-09`

*Mọi thứ người đọc/QA cần biết mà bảng số không nói. `PREREG.md` đóng băng
`sha256 2ba3b0c0…4a0b68` lúc `2026-09-05T06:19:26Z`; TEST chạy **một lần**
(`out_run.txt`, 100 s, `2026-09-05T06:30:20Z`).*

---

## A. DEVIATIONS so với PREREG

**Không có deviation nào.** Mọi lệch so với **harness cha** đã được khai TRƯỚC trong
`PREREG.md` §17 (8 mục) và không đổi sau khi freeze. Ba ghi chú cài đặt quyết định trong
lúc smoke (trước khi thấy số thật):

1. **`S3b_ADD_ALLSHARE_only` có mặt trong `results.csv`.** Điều kiện #4 của bar (§10) đòi
   nhóm "chỉ FTSE All-Share"; PREREG §11 chỉ liệt kê S3 (toàn bộ All-Share) trong bảng
   ngân sách. S3b là **tập con lồng nhau của S3** ⇒ theo luật 7j **không** được đếm là
   trial độc lập, và không được đếm. `n_trials` giữ nguyên 6 (báo kèm 10).
2. **Ngày mà cả 3 control đều không có return** ⇒ return control = 0 cho ngày đó (kế thừa
   `bhar()` của cha). **Thực tế xảy ra 0 lần** (in trong `out_run.txt`).
3. **`dose1` thô đếm 70 dòng** (gồm cả DROP của MV) nhưng **tercile chỉ chia trên PRIM ADD**
   ⇒ `n_dose = 50` là con số vào bar #5.

## B. Kho dữ liệu đổi trạng thái giữa hai campaign (KHÔNG phải deviation, đã khai §3a-5/6)

- `data_store/stock_vn/VNINDEX/1d/` **thiếu 2003-04 → 2008-07**. Lịch phiên của
  `vn_store` = lịch VNINDEX ⇒ panel đứt ở đó. Campaign cha dựng 2026-09-03 báo *5.636 phiên
  2004-01-05→2026-08-28*; hôm nay cùng code cho *4.847 phiên 2000-07-28→2026-09-04*. Kho đã
  bị refresh 2026-09-04 thay dữ liệu đầu chuỗi. Xử lý: **cắt panel về `[2009-01-01,
  2026-08-28]`** (mọi sự kiện của campaign ≥ 2016-03 ⇒ không mất gì; mom126 không bắc qua lỗ).
  → **Việc cho Data:** kho VNINDEX cần vá lại 2003-2008 nếu campaign nào cần chuỗi dài.
- Lịch VNINDEX có 2026-09-03 và 2026-09-04 nhưng **0/1.608 mã giao dịch** ở hai phiên đó
  (giá cổ phiếu chưa refresh) ⇒ panel cắt tại **2026-08-28**, đúng data gate.

## C. Mất mẫu

| lý do | số dòng |
|---|---|
| `confidence=forecast` tách khỏi tập chính (dùng riêng cho look S7) | 559 |
| `FTSE_VIETNAM_30` loại vì **phi-PIT** (§3a-1) | 16 |
| symbol không có giá trong panel (GTN…) | 4 |
| sự kiện tương lai / ngoài panel (kỳ FTSE 2026-09 + MSCI 2026-08 chưa đủ cửa sổ) | 24 |
| khử trùng FTSE×MV cùng phiên cơ cấu (§4-8) | 9 |
| **không lập được control matched** (`NO_CONTROL`) | **43 / 751** |
| `OUT_OF_PANEL` ở cửa sổ L1a | 2 |

**43 event mất control** = mã mới niêm yết chưa đủ 127 phiên để tính `mom126` (cùng loại
hạn chế cha gặp với MSB/SSB/OCB). Mẫu vì thế **thiếu đúng loại "mã mới toanh vào rổ"** — và
đó chính là loại mã mà cầu ETF ngoại lẽ ra tác động mạnh nhất. Khuynh hướng: làm kết quả
**bảo thủ theo hướng nào chưa biết**; ghi để QA soi.

## D. Diễn giải cảnh báo "FAIL" của QA-smoke (không phải lỗi)

`out_smoke.txt` in `[NULL] … t=-2.52 FAIL — có bias`. **Không phải bias.** Mean của 40 bộ
ngày giả = **−0,3255%**, trong khi **phí round-trip = 0,40%** ⇒ **gross ≈ +0,07% ≈ 0**.
Thiết kế không lệch ở mức gross; con số âm chính là phí. Mọi t-stat của campaign đo **so
với phân phối null P2** (mean null thật = −0,328%, sd 0,816%) nên phí đã bị triệt tiêu ở cả
hai vế. Đây đúng là "zero-line phải đo theo universe" của luật 7g.

## E. Post-hoc (chạy SAU khi thấy TEST — không thêm look, không đổi verdict)

`forensics.py` / `out_forensics.txt`, theo đúng tiền lệ `vn-index-add-2026-09`:
bản đồ chuỗi sự kiện; hồ sơ AR theo phiên quanh `sF`/`sR`; hồ sơ volratio; **tái tạo look
L1a của campaign CHA trên chính pipeline này**; phân rã gap/intraday của phiên vào lệnh.
Thêm hai lát cắt hậu-TEST tính trực tiếp từ `events_used.csv`:
- **DOMESTIC ADD giới hạn 2016+** (để so cùng kỷ nguyên với mẫu ngoại): **+2,27%/lệnh,
  n=74/30 cụm** (toàn kỳ +1,81%, trước 2016 −0,18%).
- Khoảng tin cậy 95% của look chính: **[−2,90%, +0,30%]** (dùng sd null P2 = 0,816%).

Cả hai **làm KILL mạnh hơn**, không cứu look nào; không có look mới nào được thêm vào
`results.csv` sau TEST.

## F. Điểm còn mở / chỗ QA nên soi

1. **`dose1` là PROXY.** Không có trọng số rổ FTSE/MV thật; mẫu số dùng ff-mcap rổ VN30 PIT,
   free-float lấy từ `index_weights.csv` (68 mã) và mặc định 50% cho phần còn lại; FX cố
   định 24.000. Với **kết quả âm ở mọi tercile** (−0,37/−0,12/−0,53%), chất lượng proxy
   không phải là thứ quyết định verdict — nhưng nếu ai đó muốn lật #5 thì phải có trọng số
   thật, không phải proxy này.
2. **AUM XFVT (FTSE Vietnam) = BLOCKED-DATA.** 44/99 event của look chính không có dose. Đã
   khai trước, không bịa.
3. **Pool control HSX-only** trong khi 21/171 mã sự kiện là HNX và 4 là UPCOM. Ghép chéo sàn.
4. **Cụm = phiên cơ cấu.** 33 cụm cho 99 event (cỡ TB 3,0). Đây là cách de-cluster **bảo
   thủ nhất** có thể (FTSE và MV cơ cấu cùng phiên nên bị gộp). Nếu tách theo chỉ số thì
   n_cụm tăng, sd null giảm, |t| tăng — theo hướng **âm**, không cứu được gì.
5. **`price_baseline_ratio = null`** trong `verdict.json`: G2(g) chỉ chấm được khi gap > 0
   (luật 7k). Ở đây gap thật **âm** (−1,30%) trong khi sổ giá thuần (mom126 cao nhất cùng
   ngày) **+0,72%** ⇒ ghi "không chấm được", đúng luật; không được in PASS.
6. **Verdict khi #1 đạt mà #2 trượt** không có trong văn bản đóng băng; harness map sang
   `KILL`. Nhánh này **không kích hoạt** lần chạy này (#1 trượt trước).
7. **`00885_pcf.parquet` của Fubon** có trong kho (Data đang crawl) nhưng harness **không
   đọc** — V30 đã bị loại vì phi-PIT (§3a-1/3).

## G. Tái tạo

```
.venv/bin/python research/vn-foreign-index-add-2026-09/harness.py --mode smoke --scratch <dir>
.venv/bin/python research/vn-foreign-index-add-2026-09/harness.py --mode test  --scratch <dir>
.venv/bin/python research/vn-foreign-index-add-2026-09/forensics.py <dir>
```
`<dir>/panel.pkl` = cache panel dựng bởi `research/vn-graveyard-transfer-2026-09/vn_store.py`
(≈ 2 phút lần đầu, 522 MB). `foreign_index_events.csv` đã dùng:
`sha256 d6eebcde…4aed6`.
