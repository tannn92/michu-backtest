# PRE-REGISTRATION — `vn-flow-fundamental-2026-09`

**Hai trục dữ liệu VN chưa từng được Alpha Lab test: (A) DÒNG TIỀN KHỐI NGOẠI theo ngày
từng mã, (B) BÁO CÁO TÀI CHÍNH quý (chất lượng / giá trị).**

*Alpha Researcher (fable), Alpha Lab, 2026-09-03. Tài liệu này ĐÓNG BĂNG trước khi tồn tại
bất kỳ con số signal→return nào của campaign. Mọi thứ dưới đây — universe, công thức, phí,
benchmark, null, pass-bar, battery, ngân sách multiplicity — là hợp đồng. TEST chạy MỘT LẦN.*

**Stage: Tier-1 / STAGE-1 DISCOVERY.** Không có engine validation. michu **không có venue
VN**. Tài liệu này không cho phép bất kỳ config, vốn, hay thay đổi live nào. Long-only,
spot, tài khoản retail.

---

## 0. TÓM TẮT THỨ SẼ ĐƯỢC ĐO

| | |
|---|---|
| Look primary | **8** (A1 A2 A3 · B1 B2 B3 B4 · C) — danh sách ĐÓNG |
| Mirror (chân ngược) | 8, chạy cho MỌI look, là **chẩn đoán bắt buộc**, không phải candidate |
| Universe | top-100 thanh khoản PIT (vn-factors), giao với điều kiện dữ liệu của từng look |
| Cadence | A + C: rebalance THÁNG · B: rebalance QUÝ (phiên cuối tháng 3/6/9/12) |
| Sample | 2009-06-30 → 2026-08-28, **TRAIN → 2019-10-17, TEST sau đó** (kế thừa nguyên văn) |
| Phí primary | 35 bps RT (mua 12,5 / bán 22,5 bps), bracket 25/35/50 + ×2 = 70 |
| Zero-line | null random-quintile 50 seed **rút từ CHÍNH pool của look đó** (luật 7g) |
| Money-line | VN-Index (thứ chủ tài khoản mua được qua ETF) |

---

## 1. GRAVEYARD-CHECK (bắt buộc, ARCHITECTURE §A)

Corpse gần nhất và vì sao campaign này khác:

| Corpse | Nguồn | Vì sao đây KHÔNG phải trùng lặp |
|---|---|---|
| VN momentum / reversal / low-vol (KILL ×3) | `opus5-sweep/vn-factors` #18 | Ba cái đó là **factor thuần giá**. A dùng dữ liệu **phi giá** (dòng tiền định danh nhà đầu tư), B dùng **kế toán**. Nhưng chính vì thế cả hai phải qua control giá (§9-G2g) và neutralization momentum (§9-R2). |
| BAB / MAX / upfrac / nlimup / amihud / mom-in-lowvol trên VN | `vn-graveyard-transfer-2026-09` #53-58 | Cùng panel, cùng simulator, cùng split — nên **so sánh được trực tiếp**. Kết luận của campaign đó ("VN chỉ trả tiền cho việc TRÁNH: vol cao / vé số / xa đỉnh đều âm mạnh ở chân mirror") là **giả thuyết cạnh tranh** mà A và B phải đánh bại: nếu quintile ngoại-mua chỉ là quintile vol-thấp đội lốt thì đó là kill-type 4. Gate R1 đo overlap với low-vol. |
| ADV-rank / attention long = alpha ÂM | `alpha-factory/volume-liquidity` #21, `vn-factors` F3 | Dòng ngoại tuyệt đối tương quan mạnh với thanh khoản/attention → A1 **bắt buộc chuẩn hoá theo ADV** và phải qua control attention (§9-R3). |
| Post-limit-down bounce, dump-continues ×5 | #58 | Không liên quan cơ chế; nhắc để không đọc A3 (flow-surprise) như một câu chuyện reversal. |
| Wyckoff S2-SOS trên VN (KILL) | `wyckoff-vn-panel-2026-09` #59 | Bài học tiền: **luật 7h** — mọi expectancy phải quy ra bps/lệnh và %/yr. Áp dụng cho mọi look ở đây. |
| VN index-add/drop (**PARKED, 6/8**) | `vn-index-add-2026-09` | Bằng chứng dòng tiền CƠ HỌC ép giá ở VN (+2,21%/lệnh, volratio E−1 = 1,674). Đây là **prior thuận** cho trục A, nhưng cũng là **confound**: rổ VN30/VNDIAMOND tái cơ cấu tạo cú mua ngoại lớn có lịch. Battery §10-V6 đo look A sau khi bỏ cửa sổ ±10 phiên quanh 172 event membership. |

**Không có corpse nào của Lab dùng khối ngoại hay BCTC.** Cả hai store vừa được Data dựng
xong 2026-09-03 (DATA.md §2c). Đây là trục dữ liệu mới, không phải re-run.

---

## 2. MECHANISM — tại sao predictability CÓ THỂ tồn tại (Foundation Analyst gate)

### 2A. Khối ngoại

VN là thị trường **retail-dominated** (~85-90% giá trị khớp lệnh là cá nhân trong nước).
Ba kênh khác nhau, tất cả đều có tiền lệ trong literature thị trường mới nổi:

1. **Thông tin / "smart money".** Nhà đầu tư tổ chức nước ngoài có bộ máy phân tích mà
   nhà đầu tư cá nhân VN không có. Froot-O'Connell-Seasholes (2001), Grinblatt-Keloharju
   (2000, Phần Lan), Choe-Kho-Stulz (2005, Hàn Quốc): foreign net buying dự báo return
   dương ở horizon tuần-tháng ở EM. → look **A1**.
2. **Dòng tiền dai dẳng (persistence / price pressure).** Quỹ ngoại giải ngân theo lịch,
   theo mandate, chia nhỏ lệnh qua nhiều phiên. Một chuỗi mua ròng ⇒ xác suất cao còn
   mua tiếp ⇒ áp lực cầu chưa hoàn tất. Đây là **cùng cơ chế** mà `vn-index-add-2026-09`
   vừa đo được ở dạng có lịch (+2,21%/lệnh, volume E−1 = 1,674× base). → look **A2**.
3. **Bất ngờ dòng tiền (flow surprise).** Nếu (1) đúng, cú *mới* mang thông tin nhiều hơn
   mức *tồn kho*; nếu (2) đúng, cú mới là điểm bắt đầu của chuỗi. → look **A3**.

**Ràng buộc ROOM (đặc thù VN, không có ở literature gốc):** trần sở hữu nước ngoài
(30% ngân hàng, 50% phần lớn ngành, 100% một số) làm cầu ngoại **bị chặn cứng** ở mã hết
room. Hệ quả kiểm chứng được: ở mã hết room, dòng ngoại KHÔNG THỂ thể hiện thông tin qua
lệnh mua → tín hiệu A phải **yếu đi hoặc biến mất**. Đây là **moderator A4**, không phải
look riêng (nó không có claim return độc lập).

**Giả thuyết cạnh tranh phải bị loại trừ trước khi tin bất kỳ số dương nào:**
(i) khối ngoại **đuổi giá** — họ mua thứ vừa tăng, nên A1 = momentum trá hình (control R2);
(ii) khối ngoại chỉ mua **blue-chip thanh khoản** — A1 = size/liquidity tilt, mà tilt đó ở
VN đã được đo là dương so rổ EW (mega-cap gánh index) → phải so với null CÙNG POOL (§8);
(iii) khối ngoại tránh **cổ phiếu vé số** — A1 = low-vol/anti-MAX trá hình, thứ
`vn-graveyard-transfer` đã chứng minh là hiệu ứng thật ở VN nhưng đã được khai thác hết
(gate R1);
(iv) thoả thuận (block/deal) là **giao dịch chiến lược, không phải dòng tiền có thông tin**,
và nó nằm TRONG net_val (đo được: `buy_vol_deal ≤ buy_vol` mọi dòng, 25-76% ở ngày có deal)
→ battery V4 chạy phiên bản **chỉ khớp lệnh**.

### 2B. Báo cáo tài chính

Cùng tiền đề retail-dominated: ít bộ phận phân tích, sở hữu nhà nước lớn, chuẩn kế toán VAS
chưa hội tụ IFRS → **mispricing chất lượng/giá trị có chỗ để tồn tại**. Bốn trục kinh điển,
mỗi trục một cơ chế riêng:

* **B1 F-score** (Piotroski 2000): 9 tín hiệu nhị phân về xu hướng lợi nhuận / đòn bẩy /
  hiệu quả. Cơ chế: nhà đầu tư phản ứng chậm với **thay đổi** nền tảng, mạnh nhất ở nhóm ít
  được phân tích.
* **B2 Gross profitability** (Novy-Marx 2013): GP/Assets là thước đo "sạch" nhất của chất
  lượng vì nằm cao nhất trên báo cáo KQKD, ít bị bóp bởi chính sách kế toán.
* **B3 Book-to-market** (Fama-French): value premium. Ở VN đây cũng là proxy cho
  "nhà nước sở hữu, ít quan tâm giá cổ phiếu".
* **B4 Accruals** (Sloan 1996): lợi nhuận kế toán vượt xa dòng tiền thật ⇒ chất lượng lợi
  nhuận kém ⇒ return tương lai thấp. Long = accrual THẤP. Đây là look có **prior mạnh nhất
  cho một thị trường hạch toán yếu**.

**C — interaction đã khai trước (1 look):** "mua cái khối ngoại đang mua VÀ chất lượng cao".
Cơ chế: dòng tiền cho biết *ai đó có thông tin đang mua*, chất lượng cho biết *cái được mua
có nền tảng*. Nếu cả hai đều mang thông tin và không trùng nhau, giao của chúng phải mạnh
hơn từng cái. **Quality metric của C được ĐÓNG BĂNG ở đây là B2 (`gpoa`)** — chọn vì phủ
dữ liệu tốt nhất trong 4 look B (79-88% mọi năm) và vì nó là thước đo chất lượng một-chiều,
không phải composite. Không được đổi sang B1/B3/B4 sau khi thấy số.

---

## 3. DỮ LIỆU — store, luật PIT, và LỖ HỔNG đã đo trước khi đóng băng

### 3a. Panel giá (không đổi)
`vn_store.py` của `vn-graveyard-transfer-2026-09`, chạy nguyên bản trên
`data_store/stock_vn`: **1.608 mã × 5.636 phiên, 2004-01-05 → 2026-08-28**, 287/1608 (18%)
series kết thúc sớm (control survivorship), FILLED 20,3% stock-days, lock UP 1,51% /
DOWN 1,26%. Giá nghìn VND × 1000 = VND.

### 3b. Khối ngoại — `data_store/stock_vn_alt/foreign/<SYM>.parquet`
Cột: `ts, buy_vol, sell_vol, net_vol, buy_val, sell_val, net_val, room, room_total,
{buy,sell}_{vol,val}_deal, provider`. Giá trị VND. SSI iboard là nguồn chính, VND finfo
chỉ vá ngày thiếu.

**Luật PIT (đóng băng):** số khối ngoại của phiên t là số chốt cuối phiên t → **biết cùng
lúc với `close_t`**. Signal đọc dữ liệu đến hết t, simulator khớp tại close t+1 (`lag=1`).
Sạch. Battery §10-V5 chạy thêm delay +1 phiên.

**Luật reindex (đóng băng):** trong khoảng `[first_obs, last_obs]` của chuỗi khối ngoại của
CHÍNH mã đó, phiên không có dòng = mã không giao dịch = **flow 0** (không ffill). Ngoài
khoảng đó = **NaN = không có dữ liệu** (không bao giờ 0). `room` là mức tồn → ffill limit 10.

**⚠️ LỖ HỔNG PHỦ DỮ LIỆU — đo TRƯỚC khi đóng băng, là rủi ro số 1 của trục A:**
tỷ lệ mã trong top-100 tháng có dữ liệu khối ngoại:

```
2009:59% 2010:56% 2011:63% 2012:66% 2013:72% 2014:72% 2015:76% 2016:73%
2017:79% 2018:88% 2019:96% 2020:96% 2021:97% 2022:97% 2023:99% 2024:99% 2025:100% 2026:100%
```

Nguyên nhân đã truy: SSI phục vụ lịch sử khối ngoại **theo sàn HIỆN TẠI của mã** — mã
chuyển sàn (HNX/UPCOM → HSX) mất lịch sử trước khi chuyển; 119/438 mã thanh khoản chỉ có
dữ liệu từ **2018-08-30** (mốc sàn của VNDirect) dù niêm yết từ ~2012. Không nguồn miễn phí
nào vá được.

**Hệ quả và cách xử lý (đóng băng):**
1. Pool của look A = top-100 thanh khoản **rồi mới** giao với điều kiện dữ liệu. Universe
   không đổi định nghĩa; lỗ hổng hiện ra thành **pool nhỏ hơn**, không bị giấu.
2. Null/zero-line rút từ **chính pool đó** ⇒ test thông tin (z) **miễn nhiễm** với selection.
3. Số "vs VN-Index" thì KHÔNG miễn nhiễm ⇒ **D1 bắt buộc**: đo trực tiếp món quà chọn lọc
   = EW(pool có dữ liệu) − EW(top-100 đầy đủ), báo theo năm. Mọi claim tiền của look A phải
   trừ/đọc kèm D1.
4. **Breakdown kỷ nguyên phủ dữ liệu bắt buộc** cho mọi look A: 2009-2017 (phủ ~70%) vs
   2018-2026 (phủ ≥88%). Look chỉ sống ở kỷ nguyên phủ thấp = cờ đỏ, ghi vào verdict.
5. 43/475 mã từng vào top-100 hoàn toàn không có file (toàn bộ là mã ĐÃ HUỶ NIÊM YẾT —
   collector chạy HSX/HNX/UPCOM, chưa chạy nhóm DELISTED). **Đã cho collector chạy bổ sung
   đúng 43 mã này TRƯỚC khi đóng băng** (`--group foreign|financials --exchanges DELISTED
   --symbols …`); số phủ cuối cùng ghi ở §3e và trong `out_run.txt`. Phần nào SSI vẫn không
   trả → ghi nhận là lỗ không vá được.

### 3c. BCTC quý — `data_store/stock_vn_alt/financials/<SYM>/`
`balance` / `income` / `cashflow` / `publish_dates`, một dòng = một quý tài chính, đơn vị
**VND**, **quý RỜI RẠC** (đã kiểm: VNM 2024 net_sales 14,1+16,7+15,5+15,5 = 61,8 nghìn tỷ =
doanh thu FY24 công bố; CFO tương tự) ⇒ TTM = tổng 4 quý trượt, **không cần de-cumulate**.

**Luật PIT (đóng băng):**
* `publish_date` (VCI) = ngày công bố thật, **chỉ có từ 2018Q1**.
* Kỳ trước 2018 (và mọi kỳ thiếu `publish_date`): **lag pháp định** = quý kết thúc
  **+45 ngày** cho Q1/Q2/Q3 (hạn 30 ngày BCTC hợp nhất + 15 ngày gia hạn), **+90 ngày** cho
  Q4 (BCTC kiểm toán). `created_date` của VND là mốc nạp hàng loạt → **CẤM dùng**.
* Một kỳ chỉ được dùng từ phiên **hoàn toàn sau** `eff_date` của nó.
* `total_equity` (14400) = TỔNG CỘNG NGUỒN VỐN = tổng tài sản → **không dùng**; book equity
  là `owners_equity` (14000).
* Số lưu là **bản mới nhất (đã restate/kiểm toán)** → survivorship-of-restatement nhỏ, không
  vá được bằng nguồn miễn phí. Khai ở DISCLOSURES.
* Loại hình từ `model_type`: **1/2/3 = phi tài chính**; 89/90/91 CTCK, 101/102/103 ngân hàng,
  411/412/413 bảo hiểm. B1/B2/B4 và C chạy **chỉ trên phi tài chính** (ngân hàng không có
  `net_sales`/`gross_profit`, và F-score không định nghĩa được). B3 (B/M) chạy trên **tất cả**.
* Số cổ phiếu = `common_shares` (hoặc `paid_in_capital` nếu thiếu) **/ 10.000 VND mệnh giá**.
  Kiểm chứng: VNM 2,0900e13/1e4 = 2,0900 tỷ cp = đúng số lưu hành. QA smoke đối chiếu với
  `ratio.numberofsharesmktcap` (2018Q1+).

**Phủ dữ liệu BCTC trên top-100 tháng (đo trước khi đóng băng):**
```
gpoa    2009:86% … 2014:88% … 2020:84% … 2026:82%
fscore  2009:58% 2011:54% 2013:77% 2015:84% … 2026:82%
accrual 2009: 3% 2010: 7% 2011:19% 2012:47% 2013:69% 2014:85% … 2026:99%
equity/shares 2009:90% … 2026:100%
```
⇒ **B4 (accruals) trên thực tế là nghiên cứu từ ~2013-2014** vì báo cáo lưu chuyển tiền tệ
quý xuất hiện muộn. Ghi vào verdict; TRAIN của B4 ngắn hơn ba look B kia và điều đó phải
được đọc như **giảm power**, không phải như kết quả.

### 3d. GATE DỮ LIỆU (chạy trước, TEST từ chối chạy nếu trượt)
1. `data_store/stock_vn` ≥ 1.400 thư mục mã, panel dựng ra ≥ 1.500 mã, lịch ≥ 5.500 phiên,
   phiên cuối = 2026-08-28.
2. `foreign/` ≥ 1.500 file; `financials/` ≥ 1.350 thư mục.
3. Không có job `vn_alt_refresh` nào còn ghi vào `_meta/manifest.jsonl` trong 900 giây gần
   nhất (batch đã xong) — nếu còn, TEST dừng.
4. `filled_share` toàn panel trong [15%, 25%]; lock UP/DOWN trong [1%, 2%] (khớp panel đã
   biết ⇒ không có regression tầng dữ liệu).

### 3e. Ảnh chụp dữ liệu dùng cho TEST (SAU khi bổ sung 43 mã DELISTED, trước khi đóng băng)

Collector chạy xong 2026-09-03 20:00 UTC+7: foreign 41 ok / 1 empty / 1 partial;
financials 32 ok / 11 partial. Store: **1.564 file `foreign/`, 1.422 thư mục
`financials/`**. Chỉ còn **1/475** mã thanh khoản không có file khối ngoại.

Phủ dữ liệu SAU bổ sung (đây là số dùng cho TEST; số ở §3b/§3c giữ nguyên để đối chiếu):
```
foreign   2009:63% 2010:59% 2011:65% 2012:69% 2013:74% 2014:73% 2015:77% 2016:76%
          2017:81% 2018:91% 2019..2026: 100%
gpoa      2009:96% … 2014:94% … 2020:88% … 2026:82%
fscore    2009:66% 2011:61% 2013:83% 2015:89% … 2026:82%
accrual   2009: 3% 2010: 7% 2011:21% 2012:52% 2013:74% 2014:90% … 2020-2026: 96-100%
equity/shares  100% mọi năm
```
Kết luận không đổi: **TRAIN của trục A vẫn chỉ phủ ~60-80%**, TEST phủ 100%; **B4 vẫn là
nghiên cứu từ ~2013-2014**. Cả hai đi vào verdict, không được giấu.

`out_run.txt` in lại các số này khi chạy để đối chiếu.

---

## 4. UNIVERSE, CADENCE, SPLIT

### 4a. Universe cơ sở (kế thừa nguyên văn `vn_factors.py`, không sửa)
`elig(hist=252)` = có giá **và** ≥ 90% của 252 phiên gần nhất có giá **và**
`median(turnover, 60) ≥ 1e9 VND` **và** `close ≥ 1.000 VND`.
Universe = **top-100** theo `median(turnover,60)` trong nhóm eligible. Bỏ qua kỳ rebalance
có < 50 mã eligible.

### 4b. Pool từng look (giao SAU khi đã lấy top-100)
| Pool | Look | Điều kiện thêm |
|---|---|---|
| `POOL_A` | A1 A2 A3 | có dữ liệu khối ngoại tại `d` **và** tại `d − 60 phiên` (đủ cửa sổ) |
| `POOL_B_NF` | B1 B2 B4 | có fundamental hiệu lực tại `d` **và** `model_type ∈ {1,2,3}` **và** signal không NaN |
| `POOL_B_ALL` | B3 | có fundamental hiệu lực tại `d` (mọi loại hình) **và** signal không NaN |
| `POOL_C` | C | `POOL_A` ∩ phi tài chính ∩ có `gpoa` |

Mỗi pool báo **size trung vị theo năm**. Book = quintile của pool: `k = round(len(pool)/5)`,
equal-weight. Kỳ nào pool < 40 mã ⇒ **bỏ kỳ đó** (báo số kỳ bị bỏ).

### 4c. Cadence
* A1 A2 A3 C: **phiên cuối mỗi tháng dương lịch**.
* B1 B2 B3 B4: **phiên cuối mỗi quý dương lịch** (3/6/9/12).

### 4d. Split — KẾ THỪA, KHÔNG DO CAMPAIGN NÀY CHỌN
`vf.split_dates(cal, first_monthly_rebalance)` cho **start 2009-06-30 · cut 2019-10-17 ·
end 2026-08-28** (đã verify trên panel này, và trùng nguyên văn split của
`vn-graveyard-transfer-2026-09`). Harness `assert` đúng ba mốc này.
TRAIN của mỗi look = [kỳ rebalance đầu tiên của look, cut]; TEST = [cut, end]. Ngày bắt đầu
TRAIN riêng của từng look được báo.

---

## 5. TÍN HIỆU — công thức đóng băng, khớp 1-1 với code

Ký hiệu: `ts_*` = cửa sổ hậu tố (không nhìn tương lai). `turnover = close × volume` (VND).
`adv60 = ts_mean(turnover, 60, min_periods=36)`. `traded` = mã thực sự có khớp phiên đó.

| ID | Formula | Long = | Cadence / Pool |
|---|---|---|---|
| **A1** `fnet60_adv` | `ts_sum(net_val, 60, min 40) / (60 * adv60)` | CAO | M / POOL_A |
| **A2** `fpersist20` | `ts_sum(1[net_val > 0] & traded, 20) / ts_sum(traded, 20)`, đòi `ts_sum(traded,20) ≥ 10` | CAO | M / POOL_A |
| **A3** `fsurprise5_60` | `ts_sum(net_val,5,min 4)/(5*adv60) − ts_sum(net_val,60,min 40)/(60*adv60)` | CAO | M / POOL_A |
| **B1** `fscore` | Piotroski 9 tín hiệu (§5a), thang 0-9 | CAO | Q / POOL_B_NF |
| **B2** `gpoa` | `gross_profit_TTM / total_assets` | CAO | Q / POOL_B_NF |
| **B3** `bm` | `owners_equity / (shares × close_t)` | CAO | Q / POOL_B_ALL |
| **B4** `accrual` | `(npat_TTM − cfo_TTM) / avg(total_assets, total_assets[t−4q])` | **THẤP** | Q / POOL_B_NF |
| **C** `gpoa_x_flow` | nửa TRÊN của pool theo `gpoa`, rồi trong nửa đó lấy top-quintile-của-pool theo `fnet60_adv` (`gy.conditional_legs(cond_low_half=False)`, book size = `len(pool)/5`) | CAO | M / POOL_C |

`net_val` dùng **tổng đã công bố** (bao gồm thoả thuận) = đúng thứ nhà đầu tư nhìn thấy trên
bảng. Biến thể chỉ-khớp-lệnh là battery V4.

`ts_sum` bỏ qua NaN với `min_periods` như ghi; sau reindex (§3b) trong khoảng dữ liệu không
có NaN nên `min_periods` chỉ chặn cạnh đầu chuỗi.

### 5a. F-score (B1) — 9 tín hiệu, mọi so sánh là YoY = 4 quý
Sinh lời: `roa>0`; `cfo_ttm>0`; `roa > roa[t−4q]`; `cfo_ttm > npat_ttm`.
Đòn bẩy/thanh khoản: `liabilities/total_assets <` cùng chỉ số 4 quý trước;
`current_assets/current_liabilities >` cùng chỉ số 4 quý trước;
`shares ≤ shares[t−4q] × 1.0001` (không phát hành thêm).
Hiệu quả: `gp_ttm/sales_ttm >` 4 quý trước; `sales_ttm/avg_ta >` 4 quý trước.
`roa = npat_ttm / avg(total_assets, total_assets[t−4q])`.

**Deviation khai trước (2 cái, vì VAS không có khoản mục gốc):** (i) Piotroski dùng
*long-term debt*/assets; ở đây dùng **tổng nợ phải trả**/assets. (ii) Piotroski dùng
"không phát hành cổ phiếu thường"; ở đây dùng **vốn góp không tăng** (đại diện tốt vì VN
phát hành gần như luôn qua tăng vốn điều lệ).
**Luật NaN (chống bug "thiếu dữ liệu = 0 điểm"):** tín hiệu nào không tính được thì không
được tính 0. Chỉ chấm khi ≥ **7/9** tín hiệu tính được, và điểm được quy về thang 9
(`raw × 9/n_ok`); dưới 7 ⇒ NaN ⇒ mã rơi khỏi pool.

### 5b. Moderator A4 — room (KHÔNG phải look, không tính vào ngân sách primary)
`room_frac = room / (shares × ...)` không tính được ổn định cho mọi mã (room là số cp còn
lại, `shares` chỉ có theo quý). Vì vậy moderator dùng định nghĩa **tương đối, PIT**:
`room_tight = room / ts_mean(room, 252, min 150)` — mã đang ở đáy lịch sử room của chính nó.
Đo: A1 chia theo tercile của `room_tight` (chật / giữa / rộng), báo excess từng ô + số mã.
**Dự đoán khai trước:** nếu cơ chế "thông tin" đúng thì tín hiệu A1 **yếu nhất ở tercile
chật** (ngoại không mua thêm được). Đây là test cơ chế, không phải để cứu A1.

---

## 6. FRICTIONS — kế thừa bit-identical

`vn_sim.Frictions`, `Study.run` với `min_hold_by_date` (T+3 trước 2022-08-29, T+2 sau).

| key | mua | bán | RT | dùng làm |
|---|---|---|---|---|
| `cheap25` | 10 bps | 15 bps | 25 | bracket |
| **`base35`** | **12,5** | **22,5** | **35** | **PRIMARY** |
| `exp50` | 20 | 30 | 50 | bracket |
| `x2_70` | 25 | 45 | 70 | BAR-B2 |

`lag=1`, `limits=True` (trần/sàn theo sàn: HSX 5→7%, HNX 7→10%, UPCOM 10→15%, nới
2013-01-15; DELISTED dùng lịch HSX = hẹp nhất = bảo thủ cho sổ long-only), `retry=3`.
Sổ luôn được đẩy về đầu tư đủ. Không có chân short (VN không cho vay cổ phiếu) — **mọi
chân mirror là CHẨN ĐOÁN, không phải sổ giao dịch được.**

---

## 7. BENCHMARK

| | |
|---|---|
| `EWPOOL` | equal-weight **chính pool của look đó**, cùng cadence, cùng frictions. Đây là mẫu số của mọi "excess" và của z-score. |
| `EWTOP100` | equal-weight top-100 đầy đủ (mù dữ liệu alt) — chỉ để đo **món quà chọn lọc D1**. |
| `VNINDEX` | money-line: thứ chủ tài khoản mua được qua ETF. |

Luật 7g được tuân thủ theo nghĩa mạnh: **zero-line đo theo universe thực dùng**, không phải
theo pool HOSE, không phải 0.

---

## 8. NULL / ZERO-LINE

Với mỗi pool (`POOL_A`, `POOL_B_NF`, `POOL_B_ALL`, `POOL_C`) và cadence tương ứng:
**50 seed**, mỗi seed rút ngẫu nhiên không lặp `k = round(len(pool)/5)` mã tại mỗi kỳ
rebalance, chạy qua đúng simulator/frictions primary. Cho ra `μ_null, σ_null` của **excess
vs EWPOOL** riêng cho TRAIN và TEST.
`z = (excess − μ_null) / σ_null`.

**Null đã crash-strip (luật 7g):** cùng 50 seed, đo lại sau khi bỏ 20 ngày excess tốt nhất
⇒ `μ_null_strip, σ_null_strip`. Look chỉ được coi là sống sau crash-strip nếu
`z_strip = (strip_real − μ_null_strip)/σ_null_strip ≥ 0`. **Cấm** đọc "strip > 0".

---

## 9. GATE CHỐNG-ARTIFACT (chạy cho mọi look, downgrade-only)

| ID | Nội dung | Ngưỡng giết |
|---|---|---|
| **R1** overlap low-vol | `membership_overlap(long_leg, low-vol quintile của cùng pool)` | ≥ 70% ⇒ kill-type 4 (redundant với hiệu ứng VN đã biết) |
| **R2** momentum | `xs_rank_corr(signal, mom(252,21))` và `mom(21)` trên MEMBERS | \|corr\| ≥ 0,80 ⇒ kill-type 4 |
| **R3** attention/size | `xs_rank_corr(signal, log(medturn60))` và `xs_rank_corr(signal, log(mcap))` | \|corr\| ≥ 0,80 ⇒ kill-type 4 |
| **R4** trùng nhau | overlap giữa các long-leg A1/A2/A3 và B1/B2/B3/B4 | báo ma trận; > 80% ⇒ gộp làm 1 khi tính DSR |
| **G2g** control giá | Với MỌI look A: dựng sổ quintile cùng pool/cadence từ control **thuần giá** `mom126`, `mom21`, và từ `medturn60` (attention). Nếu control tái tạo **≥ 70%** excess TEST của look ⇒ **kill-type 4** | 70% |
| **NEUT** residual | Xếp hạng theo **phần dư** của hồi quy XS `signal ~ mom126 + mom21 + log(mcap)` tại từng kỳ (trong pool). Sổ residual chết ⇒ kill-type 4. **Downgrade-only: sổ residual sống mà sổ thô chết KHÔNG phải PASS** | — |
| **D1** món quà chọn lọc | `EWPOOL − EWTOP100` theo năm và toàn kỳ | báo bắt buộc; nếu ≥ excess của look thì claim tiền = artifact chọn lọc |
| **FILL** | `book_filled_share` (tỷ lệ phiên FILLED trong danh mục) cho mọi look | báo bắt buộc (luật của campaign trước) |

---

## 10. BATTERY — ô đã khai, **downgrade-only** (không ô nào được nâng một KILL)

V1 phí `cheap25` · V2 phí `exp50` · V3 phí `x2_70` · V4 **chỉ khớp lệnh**
(`net_val − (buy_val_deal − sell_val_deal)`, chỉ áp cho A/C) · V5 **delay +1 phiên** ·
V6 **bỏ cửa sổ ±10 phiên quanh 172 event membership VN30/VNDIAMOND/VNFINLEAD**
(`stock_vn/_meta/index_membership.csv`) · V7 universe **top-60** · V8 universe **top-150** ·
V9 **tercile** thay quintile · V10 **horizon 20 phiên** cho A1 (`fnet20_adv`) ·
V11 **PIT lag pháp định cho MỌI kỳ** (bỏ `publish_date`, chỉ áp cho B/C) ·
V12 **breakdown kỷ nguyên phủ dữ liệu** 2009-2017 vs 2018-2026 (A/C) ·
V13 **per-year excess** · V14 **mirror** (chân ngược) cho mọi look.

QA simulator (chạy lại, phải khớp campaign trước): oracle (+21 phiên) ⇒ excess rất dương;
lag-shift đơn điệu; cost monotone; accounting corr.

---

## 11. PASS-BAR (đóng băng, chấm cơ học)

### BAR-A — "có thông tin trong tín hiệu"
| # | Điều kiện |
|---|---|
| A1 | `z_TEST ≥ 2,0` so null cùng pool |
| A2 | `excess_TRAIN > μ_null_TRAIN` **và** `\|excess_TRAIN − μ_null_TRAIN\| ≥ σ_null_TRAIN` (**dải chết**, luật 7e) |
| A3 | excess TEST vs EWPOOL còn **dương ở `exp50`** |
| A4 | `z_strip ≥ 0` so **null đã crash-strip** (luật 7g) |

### BAR-B — "thành một cuốn sổ mua được"
| # | Điều kiện |
|---|---|
| B1 | vs **VN-Index**: TEST > **+1,0%/yr** và TRAIN > 0 |
| B2 | còn dương vs EWPOOL ở **70 bps RT** |
| B3 | còn dương ở **delay +1 phiên** |
| B4 | **DSR > 0,95** trên chuỗi excess ngày của TEST, `n_trials = 8` (báo cả n=16) |
| B5 | báo **bằng tiền**: %/yr compound **và** bps/kỳ-rebalance (luật 7h) |

### Verdict
* BAR-A đủ 4 **và** BAR-B đủ 5 ⇒ **PROMISING** (chờ G3/G4).
* BAR-A đủ 4, BAR-B trượt ⇒ **TRANSFERS-AS-SIGNAL** (có thông tin, không thành sổ) —
  ghi rõ trượt điều kiện nào.
* `\|excess_TRAIN − μ_null_TRAIN\| < σ_null_TRAIN` ⇒ **INCONCLUSIVE (dải chết TRAIN)**,
  KHÔNG được đọc là KILL.
* Còn lại ⇒ **KILL** + **kill-type bắt buộc**: `1 zero-info-gross` · `2 killed-by-costs/fill` ·
  `3 killed-by-tail` · `4 redundant-with-franchise/momentum/low-vol` · `5 self-gating`.

### Bar riêng cho C (bài học L8 `mom-in-lowvol`)
C chỉ được gọi là interaction thật khi vượt **cả hai** control:
(i) sổ A1 không điều kiện, **và** (ii) **conditioner một mình** = nửa trên `gpoa` của cùng
pool (EW). Thua bất kỳ cái nào ⇒ **REDUNDANT**, kill-type 4 — kể cả khi C dương tuyệt đối.

---

## 12. NGÂN SÁCH MULTIPLICITY (luật 7j — đếm TRIAL ĐỘC LẬP)

* `n_primary = 8` — số look khác nhau về **SIGNAL** (và pool/cadence). Không có look nào là
  tập con lồng nhau của look khác.
* `n_with_mirrors = 16` — thêm 8 chân ngược.
* Battery V1-V14 **không** được cộng vào `n_trials`, vì không ô nào được phép nâng verdict
  (downgrade-only). Ngược lại, chúng cũng không được dùng làm bằng chứng dương.
* DSR báo ở **cả n=8 và n=16**. Nếu R4 cho thấy hai look overlap > 80% ⇒ gộp và báo lại n.
* Bối cảnh (không đưa vào công thức, chỉ ghi): lane VN của Lab tới nay đã tiêu
  3 (`vn-factors`) + 9 (`graveyard-transfer`) + 20 (`vn-index-add`, cách đếm cũ) look.

---

## 13. CHẾ ĐỘ THẤT BẠI DỰ KIẾN (khai trước, để không bịa cơ chế sau)

1. **A = momentum trá hình.** Khối ngoại đuổi giá; R2/G2g bắt.
2. **A = size/blue-chip tilt.** Bắt bởi null cùng pool + R3.
3. **A chết vì phủ dữ liệu.** Tín hiệu chỉ sống ở kỷ nguyên phủ thấp ⇒ V12 phơi ra.
4. **A = deal artifact.** Vài thoả thuận khổng lồ chi phối `net_val`; V4 + crash-strip bắt.
5. **B chết vì thanh khoản.** Value/quality ở VN nằm ở mã nhỏ; top-100 lọc mất ⇒ V7/V8.
6. **B chết vì loại tài chính.** Bỏ ngân hàng/CTCK bỏ mất phần lớn vốn hoá VN ⇒ pool lệch
   ngành; báo phân bố ngành thô (theo `model_type`).
7. **B4 thiếu power** (dữ liệu từ ~2013) ⇒ nhiều khả năng INCONCLUSIVE chứ không KILL.
8. **Mọi rổ EW thua VN-Index** vì mega-cap gánh index (fact đã đo). BAR-B1 vì thế là bar
   RẤT cao — và đó là chủ ý: chủ tài khoản luôn có lựa chọn mua ETF.
9. **Cơ chế "tránh" thắng lần nữa**: chân mirror (ngoại BÁN ròng / chất lượng thấp /
   accrual cao) âm mạnh trong khi chân long ≈ null. Đó là kết quả có giá trị nhưng
   **VN cấm chân short** ⇒ chỉ thành **luật loại trừ**, không thành sổ.

---

## 14. QUY TẮC TRUNG THỰC

1. TEST chạy **một lần**. Mọi lần chạy lại (bug thật) ghi vào `DISCLOSURES.md` kèm lý do,
   diff, và số trước/sau.
2. Không thêm look sau khi thấy số. Ý tưởng mới ⇒ campaign mới.
3. Battery **không bao giờ** nâng verdict.
4. Mọi con số trong FINDINGS phải truy được về `out_run.txt` / `results.csv`.
5. Nếu tất cả chết: **nói thẳng**, ghi cơ chế chết, kill-type, và điều kiện hồi sinh.

---

*Đóng băng: xem `PREREG.sha256`. Mọi thay đổi sau mốc đó = deviation, phải ghi
`DISCLOSURES.md`.*
