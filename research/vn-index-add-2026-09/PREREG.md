# PRE-REGISTRATION — `vn-index-add-2026-09`

**Hiệu ứng THÊM/LOẠI khỏi rổ chỉ số VN30 / VNDIAMOND / VNFINLEAD trên cổ phiếu Việt Nam.**

**Tác giả:** Alpha Researcher (fable), Alpha Lab.
**Viết / đóng băng:** 2026-09-03, **TRƯỚC khi tính bất kỳ return nào quanh event.**
**Stage:** Tier-1 / STAGE-1 DISCOVERY. Nghiên cứu thuần, chỉ đọc dữ liệu.
michu **không có venue VN**; văn bản này không cho phép bất kỳ config, lệnh, hay vốn nào.
Đầu ra là thông tin cho tài khoản chứng khoán cá nhân của chủ tài khoản (thủ công) + một
mục trong registry của Lab.
**Freeze artifact:** `PREREG.sha256` (sha256 của chính file này, ghi lúc đóng băng).

---

## 0. CÂU HỎI

Khi HOSE công bố mã **được thêm vào** (ADD) hoặc **bị loại khỏi** (DROP) một rổ chỉ số có
ETF bám theo, giá mã đó có chạy **bất thường** trong cửa sổ [công bố → hiệu lực] không, và
retail có **kiếm được tiền ròng sau phí** từ việc mua trước ngày ETF bị ép mua không?

Chỉ **spot long-only**: VN không có bán khống cho retail, nên vế DROP chỉ trả lời câu
"nên thoát khi nào", không phải một sổ giao dịch.

---

## 1. GRAVEYARD-CHECK (luật chống trùng lặp, ARCHITECTURE §A)

Đã đọc `research/alpha-lab/registry/GRAVEYARD.md` toàn bảng + các campaign liên quan:

| Corpse / campaign liên quan | Kết luận cũ | Campaign này khác chỗ nào |
|---|---|---|
| `second-listing-2026-08` (HL list perp cho coin đã trade Binance) | **NULL, kill-type 1**; W2 [0,+5] **ngược dấu**; cơ chế được ghi rõ: *"perp có nguồn cung co giãn (hợp đồng tạo tuỳ ý, không có float cố định như equity) nên hiệu ứng index-add Shleifer/Harris-Gurel KHÔNG chuyển sang venue-add trên perp"*. Confound anticipation áp đảo (+27.18% median 30 ngày TRƯỚC list). Graveyard ghi điều kiện hồi sinh: **"campaign mới CHỈ với control matched-momentum"** | Đây **chính là** campaign hồi sinh được graveyard cho phép, nhưng đổi tài sản: (a) **float cổ phiếu VN CỐ ĐỊNH** — đúng cái vế mà perp thiếu; (b) người mua bị ÉP là ETF **theo quy tắc công khai, ngày biết trước**, không phải một venue chọn list thứ đang pump; (c) **bắt buộc control matched-momentum + matched-size + matched-sector** (§6), đúng yêu cầu của graveyard |
| `vn-factors` momentum 12-1 long-only trên VN | **−9.9%/yr**, 9/9 biến thể âm ở TEST | Rất quan trọng cho campaign này: nếu hiệu ứng ADD **chỉ là momentum trá hình**, dấu kỳ vọng sẽ **ÂM** trên VN (momentum VN trả tiền âm), không dương. Nghĩa là một kết quả dương *sau khi* trừ control matched-momentum không thể là momentum tái xuất hiện. Ngược lại: B1 (vs VNINDEX) dương mà B2 (vs matched) bằng 0 ⇒ kill-type 4 |
| `vn-graveyard-transfer-2026-09` | Đường zero-line VN **âm sâu** (−3.3..−3.8%/yr cho rổ 20 mã vs EW-100); crash-strip làm sổ ngẫu nhiên mất −3.98%/yr | Luật 7g được áp cứng ở §12(d): crash-strip đọc **so với null đã crash-strip**, không so với 0. Đồng thời campaign này dùng **abnormal return vs control cùng ngày** nên mức nền của universe tự triệt tiêu |
| `vn-etf-overlay-2026-09` (SMA200 overlay trên ETF chỉ số VN) | TRANSFERS, chỉ claim drawdown | Khác hoàn toàn: kia là timing overlay trên chính ETF; đây là event-study cross-section trên **cổ phiếu thành phần** |
| `wyckoff-vn-panel-2026-09` | KILL; bài học: **khoá T+2 tạo artifact** (+0.861R → +0.029R khi bỏ khoá), R-metric vô nghĩa nếu không quy ra tiền | Áp cứng: §8 khai T+2 **như một ràng buộc làm hẹp cơ hội**, không phải thứ tạo ra tiền; mọi số đều báo bằng **%/lệnh và %/yr** (luật 7h) |
| `monthend-overlay-2026-09` | NOT-ADOPTED | Trùng lịch: ngày hiệu lực VN30/VNFINLEAD = **thứ Hai đầu tháng 2/8** ⇒ W_eff nằm ngay turn-of-month. Control matched **đo trên đúng những ngày lịch đó** nên hiệu ứng lịch bị triệt tiêu by construction (§6). Ghi nhận, không mở look mới |

**Không có corpse nào của Lab đã test index-add trên equity.** Đây là hướng mới.

---

## 2. CƠ CHẾ (Foundation Analyst — viết bằng lời tôi, TRƯỚC khi chạy)

Giả thuyết **downward-sloping demand curve** (Shleifer 1986; Harris & Gurel 1986): nếu cổ
phiếu có nguồn cung **cố định trong ngắn hạn** và không có thứ thay thế hoàn hảo, thì một
cú sốc **cầu ngoại sinh, không mang thông tin** sẽ đẩy giá lên — vĩnh viễn nếu đường cầu
thực sự dốc (Shleifer), hoặc tạm thời rồi đảo nếu chỉ là áp lực giá (Harris-Gurel).
Chen-Noronha-Singal 2004: S&P 500 add +3-5%, đảo một phần; Petajisto 2011: index premium
**co lại** khi arbitrageur vào nhiều. Thị trường EM/Asia (Nikkei, KOSPI, TWSE, SET) có hiệu
ứng **lớn hơn và đảo mạnh hơn** vì cơ sở arb mỏng.

**Tại sao VN có thể là nơi hiệu ứng này còn sống, trong khi perp thì không:**

| Điều kiện cần của Shleifer | Perp HL/Binance (campaign đã chết) | Cổ phiếu VN |
|---|---|---|
| Nguồn cung cố định | **KHÔNG** — hợp đồng tạo tuỳ ý, OI co giãn vô hạn | **CÓ** — số cổ phiếu lưu hành cố định; free-float còn nhỏ hơn (nhiều mã Nhà nước/cổ đông lớn giữ) |
| Người mua bị ÉP, không quan tâm giá | KHÔNG có ai bị ép | **CÓ** — ETF nội replicate full: E1VFVN30 (~12 tỷ VND/phiên khớp lệnh thứ cấp), FUEVFVND (~8 tỷ), FUESSVFL (~1 tỷ), + FUESSV30/FUEMAV30/FUEKIV30/FUEMAVND/FUEKIVND… phải khớp rổ mới **đúng phiên cơ cấu** (thứ Sáu trước ngày hiệu lực hoặc chính ngày hiệu lực) |
| Ngày và danh sách biết trước, công khai | không áp dụng | **CÓ** — HOSE công bố trước 7-21 ngày lịch (README `index_membership`) |
| Thứ thay thế hoàn hảo / arb rẻ | có (mọi venue) | **KHÔNG** — retail không được bán khống, margin trần ~2:1, không có ETF ngược, phí 0,4% RT, T+2 |
| Biên độ giá | không có | **±7%** (HOSE) — chặn cú điều chỉnh trong 1 phiên, kéo dài quá trình |

⇒ **Dự đoán đóng băng, có dấu:**
1. **(a)** Mã **ADD** có abnormal return **DƯƠNG** trong [công bố → hiệu lực], và **đảo một
   phần** (âm) trong 20 phiên sau hiệu lực.
2. **(b)** Mã **DROP** ngược dấu (âm trước hiệu lực, hồi sau).
3. **(c)** Độ lớn **tỷ lệ thuận với demand-shock** = (quy mô tiền ETF bám rổ) / (thanh khoản
   của chính mã đó). Mã càng ít thanh khoản so với cú mua bị ép ⇒ đẩy giá càng mạnh.
4. **(d)** Hiệu ứng **mạnh hơn ở kỷ nguyên ETF** (từ khi các ETF nội đủ lớn) so với trước đó.
5. **(e) Bằng chứng cơ chế bắt buộc:** phải thấy **KHỐI LƯỢNG bất thường** đúng phiên cơ cấu
   (E−1 / E). Nếu không có cú volume spike thì **không có người mua bị ép**, và bất kỳ hiệu
   ứng return nào cũng **không phải** cơ chế này (§10 pass-bar #8).

**Confound đã biết và phải khử (bài học second-listing):** mã được ADD **vừa tăng mạnh 6
tháng** — vì tiêu chí chọn rổ *chính là* vốn hoá + thanh khoản 6/12 tháng. Nên "ADD stock
tăng" là gần như tautology nếu đo vs chỉ số. Đó là lý do **benchmark chính là control
matched-momentum + matched-size + matched-sector** (§6), không phải VNINDEX.

**Confound thứ hai:** anticipation. Số liệu chốt cuối tháng 6/12; CTCK (SSI/BSC/MAS) ra dự
báo rổ 1-3 tuần **trước** công bố. Nếu thị trường đã định giá xong từ ngày chốt số liệu,
cửa sổ tradable [A+1, E−1] có thể rỗng. W_pre được đo để **đo confound này**, và nó
**không phải một look tradable** (ta không có mô hình dự báo rổ ex-ante; dùng danh sách
thực tế = hindsight).

---

## 3. DỮ LIỆU (đóng băng nguồn + cách đọc)

| Thứ | Nguồn | Ghi chú PIT |
|---|---|---|
| Sự kiện | `data_store/stock_vn/_meta/index_membership.csv` | **build 2026-09-03 chiều: 174 dòng, GAP 2017-2021 ĐÃ LẤP, không còn dòng `GAP-*`** (ADD 94 / DROP 80, 42 kỳ review). Cột mới **`announce_date_source`**: `article` (142 dòng, ngày công bố lấy từ bài báo/PDF HOSE) · `rule` (31 dòng, suy theo luật thời kỳ) · rỗng (1 dòng). Luật §4-1 loại `GAP` **vẫn giữ nguyên** (phòng khi Data thêm lại) |
| Rổ PIT (để loại control đang ở trong rổ) | `index_membership_snapshots.csv` | mã `s` thuộc rổ tại `t` ⇔ snapshot `effective_date ≤ t` gần nhất chứa `s` |
| Giá ngày | `data_store/stock_vn/<SYM>/1d/*.parquet` qua **`research/vn-graveyard-transfer-2026-09/vn_store.py` (import nguyên, không sửa)** | panel dựng được: **1.608 mã · 5.636 phiên · 2004-01-05 → 2026-08-28**; reindex lịch VNINDEX, ffill close (limit 10), `traded` mask, `volume=0` ngày fill, `H=L=C` ngày fill; giá ×1000 = VND |
| Biên độ giá | `panel['lim_up'] / ['lim_dn']` của vn_store | HSX 5→7% (mở rộng 2013-01-15) |
| Benchmark chỉ số | `panel['index']` = VNINDEX close | |
| Turnover ETF | `data_store/stock_vn/<ETF>/1d/*.parquet` | dùng làm **proxy quy mô tiền bám rổ** (§7 D1). Store có ETF từ **2016-01-07** (E1VFVN30) |
| Số cổ phiếu lưu hành (robustness dose) | `data_store/stock_vn_alt/financials/<SYM>/ratio.parquet`, cột `numberofsharesmktcap` | **chỉ từ 2018Q1** ⇒ chỉ dùng cho dose phụ (§7 D2) |
| Khối ngoại (chẩn đoán) | `data_store/stock_vn_alt/foreign/<SYM>.parquet` | **chỉ từ 2016-11** ⇒ chẩn đoán, không vào pass-bar |

**Hạn chế dữ liệu đã biết, khai trước (README `index_membership`):**
- **GAP VN30 2017-07 → 2021-07 đã được lấp** (Data, 2026-09-03 chiều) ⇒ chuỗi VN30 liên tục
  30 kỳ 2012-07 → 2026-07. Không còn lỗ giữa mẫu.
- **31/174 dòng có `announce_date_source='rule'`** (ngày công bố suy theo luật, không có bài
  báo): VN30 2012-07, 2013-01, 2013-07, 2015-07, 2016-07 (= thứ Hai 1 tuần trước hiệu lực);
  VNDIAMOND 2023-04. Coi là `ann_imputed` (§4-6).
- **1 dòng thiếu cả `effective_date` lẫn `announce_date`** (VNFINLEAD `VND` DROP 2021-04,
  thay thế bất thường khi VND chuyển sàn) ⇒ **bị loại** (§4-2b).
- **3 kỳ có danh sách ADD/DROP là set-difference giữa hai mốc neo, không có bài HOSE riêng**
  (README §Coverage): **2013-07, 2015-07, 2019-01** ⇒ cờ `basket_derived=True`, kiểm ở §12(e).
- `effective_date` của các kỳ suy từ luật ("thứ Hai tuần 4" / "thứ Hai đầu tháng") có thể
  lệch 1 phiên; ánh xạ `sE` ở §4-5 dùng "phiên đầu tiên ≥ E" nên lệch 1 ngày lịch không
  làm hỏng cửa sổ.
- **PVF** (huỷ niêm yết 2013) không có thư mục giá ⇒ 1 event DROP bị loại. Không có mã nào
  khác thiếu giá (64/65 mã có dữ liệu).
- ETF turnover trong store bắt đầu **2016-01-07** dù E1VFVN30 niêm yết từ 2014-10 (kiến thức
  công khai, **không xác minh được trong repo**) ⇒ ranh giới "kỷ nguyên ETF" của campaign
  này là **mốc neo bằng dữ liệu 2016-01-07**, và các event VN30 2015 sẽ bị xếp nhầm vào
  "tiền-ETF". Khai trước, không sửa sau.

---

## 4. ĐỊNH NGHĨA EVENT + LÀM SẠCH (đóng băng)

Event = bộ `(symbol, index, action ∈ {ADD, DROP}, A, E)`.

1. Loại mọi dòng `review_period` bắt đầu bằng `GAP`.
2. Loại event có symbol không có trong panel (⇒ **PVF**, huỷ niêm yết 2013 — 79/80 mã có giá).
2b. Loại event thiếu `effective_date` (⇒ **VNFINLEAD VND DROP 2021-04**).
3. Khử trùng theo `(index, symbol, action, effective_date)`.
4. **Quy nạp `announce_date` khi thiếu** — hằng số ĐÓNG BĂNG (lấy từ median lag đã quan sát
   trong chính cột `announce_date`, đo trước khi freeze; đây là thống kê về **ngày**, không
   phải về return):

   | cell | lag A→E (ngày lịch) |
   |---|---|
   | VN30, `effective_date` < 2019-01-01 (chế độ "thứ Hai tuần 4") | **7** |
   | VN30, `effective_date` ≥ 2019-01-01 (chế độ "thứ Hai đầu tháng 2/8") | **14** |
   | VNDIAMOND (mọi kỳ) | **15** |
   | VNFINLEAD (mọi kỳ) | **14** |

   Với build hiện tại luật này **gần như không kích hoạt** (Data đã điền 173/174 dòng); nó là
   fallback nếu CSV được thay. Cờ `ann_imputed = (announce_date_source != 'article')`
   — hiện đúng cho 31 dòng. §12(e) bắt buộc kiểm dấu trên tập **chỉ `article`**.
5. **Ánh xạ sang phiên** trên lịch VNINDEX: `sA` = chỉ số phiên **cuối cùng ≤ A** (giả định
   bảo thủ: tin chỉ chắc chắn biết sau khi đóng cửa phiên `sA`); `sE` = phiên **đầu tiên ≥ E**.
6. `ann_imputed = (announce_date_source != 'article')`;
   `basket_derived = review_period ∈ {2013-07, 2015-07, 2019-01}` (3 kỳ danh sách là
   set-difference, README §Coverage);
   `date_quality = 'derived'` nếu `ann_imputed` **hoặc** `basket_derived`, ngược lại `'verified'`.
7. **Cluster** = `(index, effective_date, action)`. Dùng cho de-clustering và cho null P2.

Số event dự kiến sau bước 1-3 (đếm bằng NGÀY, không đụng return — build 2026-09-03 chiều):
**ADD n=94** (42 cluster, cỡ TB 2.24) · **DROP n=79** (43 cluster, cỡ TB 1.84).
Phân bố ADD: VN30 60 / VNFINLEAD 18 / VNDIAMOND 16; nửa 2012-2018 = 34, nửa 2019-2026 = 60;
trước 2016-01-07 = 17, từ 2016-01-07 = 77.
*(Nếu CSV thay đổi lần nữa, harness đọc lại và `out_run.txt` in `n` thực tế — §16.)*

---

## 5. CỬA SỔ (đóng băng, đơn vị = PHIÊN, không phải ngày lịch)

Ký hiệu `AR(t0,t1)` = abnormal return **buy-and-hold** khi mua tại **close(t0−1)** và bán tại
**close(t1)**: `BHAR = Π_{s=t0..t1}(1+r_i,s) − Π_{s=t0..t1}(1+r_bench,s)`.
`CAR(t0,t1) = Σ_{s=t0..t1}(r_i,s − r_bench,s)` báo kèm (chẩn đoán).

| Cửa sổ | phiên | vai trò |
|---|---|---|
| `W_pre` | `[sA−20, sA−1]` | **chẩn đoán confound/anticipation** — KHÔNG tradable |
| `W_ann` | `[sA, sA+2]` | phản ứng công bố (phiên `sA` ta chưa vào được) — chẩn đoán |
| `W_run` | `[sA+2, sE−1]` | **cửa sổ TRADABLE**: mua close(`sA+1`), bán close(`sE−1`) |
| `W_eff` | `[sE−1, sE+1]` | phiên cơ cấu ETF — chẩn đoán return **và bằng chứng volume** |
| `W_post` | `[sE+1, sE+20]` | đảo chiều sau hiệu lực |

`W_run` dài **median 8 phiên cho ADD** (toàn mẫu median 6, min −1, max 13; **1 event** có
hold < 1 phiên = ad-hoc 2013-09 PVT lag 1 ngày ⇒ tự rớt khỏi sổ tradable).

**min_obs (luật 7b — CẤM `np.nansum` trần):** một cửa sổ chỉ được tính nếu mã có
**≥ 80% số phiên trong cửa sổ với `traded=True` và `ret` hợp lệ**; nếu không, event bị loại
**khỏi cửa sổ đó** và đếm vào `n_truncated` (báo trong `out_run.txt`). Không có NaN nào bị
coi là 0.

---

## 6. BENCHMARK (đóng băng)

**B1 — VNINDEX, beta = 1.** Báo kèm mọi bảng. *Không* phải benchmark của pass-bar.

**B2 — CONTROL MATCHED (benchmark CHÍNH).** Lập tại phiên `sA−1`:

*Pool đủ điều kiện tại `sA−1`:* `traded=True` tại `sA−1`; `ADV60` = median 60 phiên của
`close×volume` ≥ **1e9 VND**; `close ≥ 1000 VND`; `exchange == 'HSX'` (theo
`_meta/listing_20260902.csv`; mã `DELISTED` **không** được làm control vì không biết sàn,
nhưng **được** làm event); có ≥ 127 phiên lịch sử; **KHÔNG** thuộc VN30/VNDIAMOND/VNFINLEAD
tại `sA−1` (PIT từ snapshots); **không** là symbol của bất kỳ event nào trong ±60 phiên
quanh `sA`; không phải chính mã event.

*Đặc trưng match:* `x1 = log(ADV60)`, `x2 = mom126 = close(sA−1)/close(sA−127) − 1`.
Chuẩn hoá z-score trong pool tại ngày đó. **Match cứng theo ngành** `icb_code2`; nếu ngành
đó có < 3 mã đủ điều kiện thì nới ra toàn pool và gắn cờ `sector_relaxed`.
Khoảng cách Euclid trên `(z1, z2)` → lấy **k = 3** mã gần nhất.
`r_B2,s` = **trung bình đơn** return ngày của 3 mã đó (EW, tái cân bằng hằng ngày).
Nếu pool < 3 mã ⇒ event bị loại khỏi sổ B2 (đếm và báo).

**Vì sao B2 là chính:** nó khử đồng thời (i) confound momentum 6 tháng — đúng thứ đã giết
second-listing; (ii) hiệu ứng size/thanh khoản; (iii) hiệu ứng ngành (quan trọng cho
VNFINLEAD toàn ngân hàng/chứng khoán và VNDIAMOND toàn mã hết room); (iv) **mọi hiệu ứng
lịch** (turn-of-month, mùa vụ) vì control được đo trên **đúng những phiên đó**.

---

## 7. DEMAND SHOCK / DOSE (đóng băng)

Bản đồ ETF → chỉ số (đóng băng; ETF nào ngoài bảng này không được dùng):

| index | ETF bám rổ |
|---|---|
| VN30 | `E1VFVN30`, `FUESSV30`, `FUEMAV30`, `FUEKIV30` |
| VNDIAMOND | `FUEVFVND`, `FUEMAVND`, `FUEKIVND`, `FUEBFVND`, `FUEABVND`, `FUETPVND` |
| VNFINLEAD | `FUESSVFL` |

*(`FUEKIVFS` bám VNFINSELECT — **loại**. Các ETF VN100/VNX50/VNMIDCAP/VNMITECH — **loại**.)*

**D1 (dose CHÍNH, mọi kỷ nguyên):**
`dose1 = ETFturn60(index, sA−1) / ADV60(stock, sA−1)`
với `ETFturn60` = **tổng** trên các ETF của rổ đó của median 60 phiên `close×volume` (VND);
bằng 0 nếu không ETF nào có dữ liệu tại ngày đó.
Ý nghĩa: "quy mô người mua bị ép so với thanh khoản thường ngày của mã".
Hạn chế đã khai: **turnover thứ cấp của ETF ≠ AUM**; đây là proxy đơn điệu, không phải mức.

**D2 (dose phụ, robustness, chỉ event từ 2018):**
`dose2 = mcap(sA−1) / ADV60(stock, sA−1)` = "số phiên để giao dịch hết vốn hoá"
(`mcap = numberofsharesmktcap × close×1000`, lấy quý gần nhất có `period` kết thúc
**≤ A − 45 ngày** để đảm bảo PIT).

**Tercile** chia trong chính mẫu ADD (T1 thấp → T3 cao). Dự đoán: BHAR tăng theo tercile.

---

## 8. MA SÁT & TÍNH THỰC THI (đóng băng)

- **Phí:** **40 bps round-trip** (0,15% phí mua + 0,15% phí bán + 0,10% thuế bán).
  Stress ×1,5 = 60 bps (§12a). Trừ **một lần** vào BHAR mỗi event.
  Không cộng thêm market-impact — **và điều đó làm kết quả LẠC QUAN**; chính dose-response
  là thứ đo impact, nên nếu dose-response dương mạnh thì phần impact thật sẽ ăn bớt.
- **T+2 (ràng buộc làm HẸP cơ hội, không phải nguồn tiền — bài học wyckoff-vn):**
  mua tại close(`sA+1`) ⇒ phiên bán sớm nhất `sA+1+S` với
  **S = 3 phiên trước 2022-08-29**, **S = 2 phiên từ 2022-08-29**.
  - **L1a (CHÍNH, thực thi được):** bán tại `max(sE−1, sA+1+S)`; cờ `settlement_forced`
    nếu bị đẩy quá `sE−1`, báo tỷ lệ.
  - **L1b (chẩn đoán):** bán tại `sE−1` bất kể T+2 (không thực thi được cho event lag ngắn).
    Chênh L1a − L1b **đo riêng đóng góp của khoá T+2**; nếu tiền chỉ đến từ L1a > L1b thì
    đó là artifact khoá, không phải hiệu ứng index (luật rút từ wyckoff-vn).
- **Biên độ giá:** nếu `lim_up` tại phiên vào ⇒ dời sang phiên kế tiếp không lim_up
  (tối đa 3 phiên; hết thì event = `UNTRADABLE_ENTRY`, **loại khỏi sổ tiền**, vẫn giữ trong
  bảng CAR thống kê và báo số). Nếu `lim_dn` tại phiên ra ⇒ dời tối đa 3 phiên rồi bán.
- **Fill = giá đóng cửa** (HOSE có phiên ATC ⇒ hợp lý). Luật 7i (bracket) áp cho những
  ma sát **làm tốt lên**: ở đây là khoá T+2 ⇒ bracket đã khai chính là cặp **L1a/L1b**.

---

## 9. NULL / PLACEBO (đóng băng)

**P2 — placebo GIỮ CLUSTER (null CHÍNH).** Với mỗi draw `b` và mỗi cluster, rút **một**
offset `δ` chung cho cả cluster, `|δ| ∈ [60, 750]` phiên, dấu ngẫu nhiên; dịch cả `sA` và
`sE` của mọi event trong cluster đi `δ`; **lập lại control matched tại ngày đã dịch**; tính
lại toàn bộ thống kê. Nếu cửa sổ dịch ra ngoài panel hoặc mã chưa/hết sống ⇒ rút lại tối đa
20 lần, sau đó bỏ cluster đó trong draw đó. **B = 200.**
P2 giữ nguyên: thành phần mã, độ dài cửa sổ, **và tương quan chéo trong cụm** (corr ngày
trung bình giữa các mã thanh khoản VN đo được = **0.341** ⇒ bỏ qua cụm sẽ đánh giá THẤP
phương sai null).

**P1 — placebo độc lập từng event (null phụ):** mỗi event rút ngày giả riêng, cùng ràng buộc
≥ 60 phiên cách mọi event thật của mã đó. B = 200.

**Thống kê chính:** `t_null = (giá_trị_thật − mean(null P2)) / sd(null P2)`, một phía theo
dấu đã khai ở §2. Kèm p thực nghiệm một phía.
**De-cluster:** mọi thống kê tổng hợp tính trên **trung bình cấp cluster** trước
(một quan sát / cluster), rồi mới lấy mean qua cluster. Bảng cũng báo số cấp-event (naive).

**Quy ước bắt buộc (luật G4 blind-repro):**
- Pool tính z-score / rank = **pool đủ điều kiện tại ngày đó** (không phải toàn panel).
- `sign(0) = 0` (không tính vào tỷ lệ dấu dương lẫn âm).
- Ngày mã không giao dịch (`traded=False`) ⇒ `ret` coi là **thiếu**, không phải 0; ảnh hưởng
  qua luật min_obs §5.
- "Nửa" thời gian cắt tại **2019-01-01** theo `effective_date`.

---

## 10. PASS-BAR (ĐÓNG BĂNG — không diễn giải lại sau khi thấy số)

Look CHÍNH = **L1a ADD, BHAR ròng phí, benchmark B2, de-clustered**. Tám điều kiện:

| # | điều kiện | ngưỡng |
|---|---|---|
| 1 | Dấu + độ tin cậy | mean BHAR ròng > 0 **và** `t_null(P2) ≥ 2.0` |
| 2 | **Kinh tế** (luật 7h) | mean BHAR ròng ≥ **+1,00%/lệnh** (≈ 2,5× phí 40bps) **và** báo kèm %/yr của sổ tiền |
| 3 | Nhất quán 2 nửa (dải chết 7e) | cùng dấu ở 2012-2018 và 2019-2026; nửa nào có \|mean\| < 0,30% ⇒ `INCONCLUSIVE` (không tính là fail) |
| 4 | Kỷ nguyên ETF | mean > 0 riêng trên tập `effective_date ≥ 2016-01-07` |
| 5 | Dose-response | tercile D1 đơn điệu không giảm (T1 ≤ T2 ≤ T3) **hoặc** T3 − T1 ≥ +1,0 pp |
| 6 | Crash-strip (7g) | bỏ 3 event BHAR cao nhất ⇒ vẫn `z ≥ 1.0` **so với null P2 đã bỏ 3 event cao nhất của chính nó** |
| 7 | DSR | `DSR > 0.95` trên sổ tiền, `n_trials` = §11 |
| 8 | **Cơ chế** | volume bất thường tại `sE−1`/`sE`: `volratio = volume / median(volume[s−65, s−6])` có median ≥ **1,30** và cao hơn cùng thống kê trên P2 với `z ≥ 2` |

- **Đủ 8** ⇒ `PROMISING` (chờ G3-G4). **Không có đường nào lên "VALIDATED" trong campaign này.**
- Đạt 1 + 2 nhưng trượt 5/6/8 ⇒ `PARKED` + nêu rõ điều kiện hồi sinh.
- **Trượt #1** ⇒ `KILL` + kill-type bắt buộc.
- **Trượt #8 mà #1 vẫn đạt** ⇒ **cấm gọi là hiệu ứng index-demand**; phải đổi nhãn và
  điều tra lại (khả năng cao là confound còn sót).

**Điều khoản POWER (chặn kill giả):** nếu sau lọc `n_ADD < 40` **hoặc** MDE tại t=2 vượt
**3,0%** ⇒ verdict là **`PARKED-BLOCKED-POWER`**, không phải KILL.

**L2 (DROP)** không có pass-bar giao dịch (không bán khống). Chỉ báo dấu + `t_null`, dùng
để trả lời câu thực dụng "đang cầm mã sắp bị loại thì nên thoát khi nào".

---

## 11. POWER / MDE + NGÂN SÁCH MULTIPLICITY (tính TRƯỚC khi chạy)

Đo được từ panel (thống kê cấu trúc, không phải kết quả event):
`sd` return ngày của mã thanh khoản (ADV ≥ 5 tỷ) từ 2012 = **2,82%**;
corr ngày trung bình giữa các mã thanh khoản (2018+, 200 mã) = **0,341**.

- Với control 3 mã: `var(AR) = var(r_i) + var(r_c) − 2cov ≈ σ²(1 + 0,56 − 0,68) = 0,88σ²`
  ⇒ `σ_AR ≈ 2,65%/phiên`.
- Cửa sổ ADD median **8 phiên** ⇒ `σ_event ≈ 2,65% × √8 ≈ 7,5%`.
- Cụm: n_ADD = 94, 42 cụm, cỡ TB 2,24; giả định corr trong cụm sau match ≈ 0,2
  ⇒ design effect ≈ 1,25 ⇒ `n_eff ≈ 94/1,25 ≈ 75` ⇒ `SE ≈ 7,5%/√75 ≈ 0,87%`.
- **MDE tại t = 2,0 ≈ +1,73%/event.** Literature (S&P +3-5%, EM lớn hơn) nằm **trên** ngưỡng
  này ⇒ campaign **đủ power** cho giả thuyết đã nêu; nhưng **không** đủ power cho hiệu ứng
  < 1,5% (đó là lý do có điều khoản POWER ở §10).
- *(Ước lượng này dùng σ và corr đo trên panel — thống kê cấu trúc, không phải kết quả event.
  SE thực tế sẽ được lấy từ null P2, không từ công thức này.)*

**Ngân sách look (ĐÓNG, dùng cho DSR `n_trials`):**

| # | look |
|---|---|
| 1 | L1a ADD · B2 (CHÍNH) |
| 2 | L1b ADD · B2 (bracket T+2) |
| 3 | L1a ADD · B1 |
| 4-6 | L1a ADD theo từng chỉ số (VN30 / VNDIAMOND / VNFINLEAD) |
| 7-8 | L1a ADD theo kỷ nguyên (trước / từ 2016-01-07) |
| 9-11 | L1a ADD theo tercile dose D1 |
| 12 | W_post ADD (đảo chiều) |
| 13 | W_ann ADD |
| 14 | W_eff ADD |
| 15 | W_pre ADD (chẩn đoán confound) |
| 16 | L2 DROP · W_run |
| 17 | L2 DROP · W_post |
| 18 | L1a ADD cost ×1,5 |
| 19 | L1a ADD entry delay +1 phiên |
| 20 | L1a ADD dose D2 (2018+) |

**`n_trials = 20`.** Không được thêm look sau khi thấy số; look mới = campaign mới.

---

## 12. BATTERY G2 (chạy cho look chính, bất kể verdict)

(a) **cost ×1,5** (60 bps RT) — còn sống không?
(b) **entry delay +1 phiên** (mua close `sA+2`).
(c) **sub-period:** 2 nửa; 3 chỉ số; 2 kỷ nguyên ETF; theo năm (mô tả).
(d) **crash-strip 7g:** bỏ 3 event BHAR cao nhất, đọc **so với null P2 đã strip giống hệt**.
(e) **chất lượng ngày:** bỏ mọi event `date_quality='derived'` (announce quy nạp hoặc
    effective suy từ luật) ⇒ dấu phải giữ.
(f) **rủi ro một cụm gánh hết:** bỏ cụm lớn nhất, rồi bỏ lần lượt từng cụm (jackknife cấp
    cluster) ⇒ báo min/max.
(g) **B1 vs B2** cùng dấu?
(h) **cơ chế volume** (§10 #8) + chẩn đoán khối ngoại (`net_val` chuẩn hoá theo ADV) quanh
    `W_eff` cho event từ 2016-11.
(i) **DSR** trên sổ tiền với `n_trials = 20`.
(j) **QA-sim (chạy ở GIAI ĐOẠN 1, mù kết quả thật):** ORACLE (bơm +3% nhân tạo vào cửa sổ
    ⇒ harness phải thu hồi ≈ +3%), NULL (ngày ngẫu nhiên ⇒ mean ≈ 0, t ~ N(0,1)),
    LAG-SHIFT (dịch hiệu ứng bơm +5 phiên ⇒ thu hồi phải suy giảm), COST-MONOTONE.

---

## 13. SỔ TIỀN (luật 7h — mọi claim phải quy ra tiền)

Sổ `L1a-book`: mỗi event ADD mở một vị thế long spot, **EW trên các vị thế đang mở đồng
thời**; ngày không có vị thế nào ⇒ **tiền mặt, return 0** (VN không tính lãi tiền gửi trong
sổ này). Phí 40bps trừ tại ngày vào/ra. Báo: **%/yr compound**, Sharpe, maxDD,
**% thời gian có vị thế**, số lệnh, **bps/lệnh**, và so với (i) mua-và-giữ VNINDEX,
(ii) **sổ null** dựng từ P2 (đây là zero-line đúng universe theo luật 7g).

---

## 14. ĐẦU RA

`PREREG.md` + `PREREG.sha256` · `harness.py` · `qa_smoke.py` · `out_smoke.txt` (giai đoạn 1) ·
`out_run.txt` (TEST) · `results.csv` · `events_used.csv` · `FINDINGS.md`.

`FINDINGS.md` bắt buộc có: headline → verdict (`PASS`/`PROMISING`/`PARKED`/`KILL` + kill-type)
→ cơ chế & confound → dose-response → battery → **mục tiếng Việt cho chủ tài khoản**
(nếu dùng được: mua khi nào, bán khi nào, cỡ bao nhiêu; kèm lịch kỳ review kế tiếp
2027-01 theo quy tắc ở README).

---

## 15. FAILURE MODE DỰ KIẾN & BẢN ĐỒ KILL-TYPE (khai trước)

| # | failure mode | dấu hiệu | kill-type |
|---|---|---|---|
| i | **Confound momentum** (bài học second-listing) | B1 dương mạnh nhưng B2 ≈ 0; W_pre rất dương | **4** redundant-with-momentum |
| ii | **Anticipation / self-gating** | W_pre lớn, W_run ≈ 0 ⇒ phần tradable rỗng vì thị trường đã định giá từ ngày chốt số liệu | **5** self-gating |
| iii | **Chết vì phí / biên độ** | gross > 0 nhưng < 40bps, hoặc tỷ lệ `UNTRADABLE_ENTRY` cao | **2** killed-by-costs/fill |
| iv | **Một cụm gánh hết** | jackknife cluster đảo dấu; crash-strip chết | **3** killed-by-tail |
| v | **Zero-info** | B1 ≈ B2 ≈ 0, không phân biệt được với P2 | **1** zero-info-gross |
| vi | **Cơ chế vắng mặt** | không có volume spike tại `sE−1`/`sE` ⇒ ETF không thực sự mua trên sàn (có thể khớp thoả thuận/ngoài giờ) | không kill; **đổi nhãn** + PARKED |
| vii | **Artifact khoá T+2** | L1a ≫ L1b | không phải alpha; báo và hạ verdict |

---

## 16. QUY TẮC LỆCH CHUẨN

TEST chạy **MỘT LẦN** sau khi file này được freeze (sha256 ghi ra `PREREG.sha256`).
Mọi lệch so với văn bản này phải ghi trong `FINDINGS.md` mục **DEVIATIONS** kèm lý do và
kèm ảnh hưởng. **Không** thêm cửa sổ / look / benchmark sau khi thấy số.
Nếu Data cập nhật `index_membership.csv` **sau** khi freeze: harness đọc lại CSV nên `n` sẽ
đổi; đó **không** phải deviation (luật §4 không đổi), nhưng `out_run.txt` phải in `n` thực tế,
sha256 của CSV đã dùng, và `FINDINGS` phải nêu `n` đã dùng.

GIAI ĐOẠN 1 (trước "DATA DONE") chỉ được chạy `qa_smoke.py` — chế độ **mù**: mọi event dùng
**ngày giả**, không in bất kỳ thống kê nào của event thật.
