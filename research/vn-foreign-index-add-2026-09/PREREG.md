# PRE-REGISTRATION — `vn-foreign-index-add-2026-09`

**Cầu mua BỊ ÉP của quỹ ETF NƯỚC NGOÀI quanh kỳ cơ cấu FTSE Vietnam / MarketVector
Vietnam / MSCI Frontier trên cổ phiếu Việt Nam.**

**Tác giả:** Alpha Researcher (Opus 5), Alpha Lab.
**Viết / đóng băng:** 2026-09-05, **TRƯỚC khi tính bất kỳ return nào quanh event.**
**Stage:** Tier-1 / STAGE-1 DISCOVERY. Nghiên cứu thuần, chỉ ĐỌC dữ liệu.
michu **không có venue VN**; văn bản này không cho phép bất kỳ config, lệnh, hay vốn nào.
Đầu ra = thông tin cho tài khoản chứng khoán cá nhân (thủ công) + một mục registry.
**Freeze artifact:** `PREREG.sha256` (sha256 của chính file này lúc đóng băng).

**Quan hệ với campaign cha:** đây là phần MỞ RỘNG của
`research/vn-index-add-2026-09/` (PARKED-FORWARD 6/8). Harness cha được **import
nguyên** (`Ctx`, `pick_controls`, `bhar`, `volratio`, `compute_events`, `build_book`,
`cluster_agg`, `strip_top`, `placebo_draws`, hằng số phí/T+2/match) — mọi lệch so với
cha được liệt kê ở §17 và phải giữ nguyên sau khi freeze.

---

## 0. CÂU HỎI

Ba chỉ số **nước ngoài** có ETF bám theo rổ cổ phiếu VN — FTSE Vietnam Index (Xtrackers
XFVT), MarketVector Vietnam Local Index (VanEck VNM, AUM ~400 triệu USD), MSCI Frontier
Markets (iShares FM / 2804.HK) — công bố danh sách thêm/loại **1-2 tuần trước** phiên các
quỹ này buộc phải khớp rổ (`rebalance_session`). Retail VN có kiếm được tiền ròng sau phí
bằng cách mua mã ADD tại đóng cửa phiên giao dịch đầu tiên sau công bố và bán tại đóng cửa
phiên cơ cấu không?

Chỉ **spot long-only** (VN không cho retail bán khống): vế DROP chỉ trả lời "nên thoát khi
nào", không phải một sổ giao dịch.

---

## 1. GRAVEYARD-CHECK (ARCHITECTURE §A — bắt buộc)

Đã đọc toàn bộ `registry/GRAVEYARD.md` + `registry/ALPHA-INDEX.md` (dòng VN 18-28,
corpse 53-67).

| Corpse / campaign | Kết luận cũ | Campaign này khác chỗ nào |
|---|---|---|
| **`vn-index-add-2026-09` (CHA)** | **PARKED-FORWARD 6/8**: L1a +2,21%/lệnh ròng, t +2,99, n=91/42 cụm; volume E−1 1,67× chỉ trong ETF-era; W_post −2,89%. Trượt #5 (dose) + #7 (DSR) | Cùng cơ chế, **KHÁC người mua bị ép**: quỹ NGOẠI (VNM ~400 tr USD ≈ 10.000 tỷ VND; Fubon 00885 ≈ 4× E1VFVN30) thay vì ETF nội bé. Hai mở ngỏ của cha được tấn công trực diện: (a) **dose thật** = AUM ETF × trọng số / ADV (§7), (b) **ngân sách DSR đúng luật 7j** (§11). Thêm **placebo cơ chế mới** mà cha không có: FTSE All-Share = chỉ số **không có ETF nào bám** (§10 #4) |
| `vn-etf-flow-2026-09` | **KILL 1+3** — dòng tạo/huỷ CCQ ETF nội **chết vì KÍCH THƯỚC**: cả quỹ E1VFVN30 = 6.096 tỷ < 1 phiên ADV rổ VN30 = 7.887 tỷ | Đây chính là lý do campaign này tồn tại: đổi sang người mua **lớn hơn** (VNM + XFVT + Fubon). Nếu kích thước là ràng buộc, dose-response §7 phải thấy được; nếu vẫn rỗng thì kích thước KHÔNG phải lời giải thích và trục "cầu bị ép trên VN" đóng lần thứ hai |
| `second-listing-2026-08` (HL list perp) | NULL, kill-type 1; điều kiện hồi sinh ghi rõ: *"campaign mới CHỈ với control matched-momentum"* | Control matched ngành + log ADV60 + mom126 (§6), y hệt cha |
| `vn-factors` momentum 12-1 long-only VN | −9,9%/yr, 9/9 biến thể âm TEST | Trên VN momentum trả tiền ÂM ⇒ một kết quả DƯƠNG sau khi trừ control matched-momentum không thể là momentum tái xuất hiện |
| `vn-earnings-timeliness-2026-09` | **KILL 4+1 — sổ LỊCH**: biến "sớm" là hàm của NGÀY; sổ ôm 98,9% mã cùng ngày ⇒ **luật 7l** | §14 chạy kiểm 7l **trước khi freeze** (kết quả in ở §14: sổ ôm ~1,8% ứng viên cùng ngày, không phải 98,9%) + zero-line CHÍNH = control matched cùng ngày + sổ lịch "mua cả thị trường thanh khoản trong đúng cửa sổ đó" (§13c) |
| `vn-pead-2026-09` | KILL 1+4; **luật 7k**: null phải khớp turnover sổ | Null P2 dịch **cả cụm** giữ nguyên số lệnh + độ dài nắm giữ ⇒ turnover khớp by construction; §13 báo turnover sổ cạnh turnover null |
| `monthend-overlay` / `vn-composite-bookdd` | Lịch NOT-ADOPTED 2 lần | Cửa sổ FTSE/MV rơi vào **giữa tháng** (thứ Sáu tuần 3), không phải turn-of-month; và control đo trên ĐÚNG những phiên đó ⇒ mọi hiệu ứng lịch triệt tiêu by construction |
| `wyckoff-vn-panel` | KILL; bài học khoá T+2 tạo artifact | §8: khoá T+2 khai là ràng buộc LÀM HẸP; L1a/L1b đo riêng đóng góp của khoá; **thêm bracket fill LOW/OPEN/CLOSE/HIGH (luật 7i)** mà cha không có |

**Không corpse nào của Lab đã test chỉ số NGOẠI trên equity VN.** Hướng mới.

---

## 2. CƠ CHẾ (Foundation Analyst — viết TRƯỚC khi chạy)

Giả thuyết **downward-sloping demand curve** (Shleifer 1986; Harris-Gurel 1986): nguồn cung
cổ phiếu cố định trong ngắn hạn + một cú sốc cầu **ngoại sinh, không mang thông tin** ⇒ giá
bị đẩy lên, đảo một phần nếu chỉ là áp lực giá. Petajisto 2011: index premium co lại khi
arbitrageur vào nhiều; thị trường EM/Frontier có hiệu ứng lớn hơn vì cơ sở arb mỏng.

**Vì sao vế NGOẠI có thể mạnh hơn vế nội (cha):**

| Điều kiện | ETF nội (campaign cha) | ETF ngoại (campaign này) |
|---|---|---|
| Kích thước người mua bị ép | E1VFVN30 ≈ 6.100 tỷ VND toàn quỹ | VNM ≈ 400 tr USD ≈ **10.000 tỷ VND** (median 2016-2026), XFVT + Fubon 00885 (Fubon ≈ 4× E1VFVN30) |
| Ngày biết trước | 7-21 ngày lịch | **FTSE 14 ngày lịch (10 phiên), MV 6 ngày (5 phiên), MSCI 14-20 ngày (13 phiên)** — đo được từ CSV, xem §4 |
| Người mua bị ép có deadline cứng | có | có — quỹ ngoại tracking-error-constrained, phải khớp tại close phiên `rebalance_session` |
| Arb rẻ? | không (retail VN cấm short, T+2, phí 0,4%) | không — thêm rào **room ngoại**: chính mã hết room là mã ETF ngoại khó mua nhất |

⇒ **Dự đoán ĐÓNG BĂNG, có dấu:**
1. **(a)** ADD có BHAR **DƯƠNG** trong [phiên giao dịch đầu sau công bố → phiên cơ cấu], và
   **đảo một phần (ÂM)** trong 20 phiên sau ngày hiệu lực.
2. **(b)** DROP ngược dấu (âm trước hiệu lực).
3. **(c)** Độ lớn **tỉ lệ thuận** với `AUM_tracker × trọng số / ADV60` (§7).
4. **(d) BẰNG CHỨNG CƠ CHẾ BẮT BUỘC:** KHỐI LƯỢNG bất thường **đúng phiên
   `rebalance_session`**. Không có spike ⇒ không có người mua bị ép ⇒ cấm gọi là hiệu ứng
   index-demand (§10 #8).
5. **(e) PLACEBO CƠ CHẾ:** **FTSE Vietnam All-Share KHÔNG có ETF nào bám** (DATA.md §2e:
   `etf_trackers` của All-Share = rỗng; XFVT bám FTSE Vietnam Index, Fubon bám V30). Mã chỉ
   vào All-Share mà KHÔNG vào FTSE Vietnam Index là **cùng loại tin, không có người mua bị
   ép**. Nếu nhóm này chạy mạnh bằng nhóm có ETF ⇒ động cơ là TIN/CHÚ Ý, không phải cầu bị
   ép ⇒ đổi nhãn (§10 #4).

**Confound đã biết, phải khử:**
- **(i) Momentum**: tiêu chí vào rổ FTSE/MV *chính là* vốn hoá + thanh khoản 3-12 tháng ⇒
  "ADD stock vừa tăng" gần như tautology nếu đo vs VNINDEX ⇒ benchmark CHÍNH là control
  matched ngành + ADV + mom126 (§6).
- **(ii) Front-running bằng dự báo CTCK**: SSI/BSC/MAS đăng dự báo rổ **1-3 tuần trước**
  công bố (559 dòng `confidence=forecast` trong CSV). Nếu thị trường đã định giá xong từ
  ngày dự báo, cửa sổ [công bố → cơ cấu] có thể rỗng. Điều này được **khai thành một look
  PIT riêng, đóng băng trước** (§11 S6): vào lệnh tại đóng cửa phiên sau **ngày bài dự
  báo**, bán tại `rebalance_session` — đây là look tradable thật (lúc đó ta chỉ biết dự
  báo, không biết kết quả).
- **(iii) Trùng sự kiện**: một mã có thể vào FTSE và MV cùng quý, hoặc vào VN30 tháng trước
  ⇒ khử trùng ở §4-3 và cụm ở §4-7.
- **(iv) 2020-21**: nửa mẫu rơi vào regime bong bóng ⇒ chia nửa bắt buộc (§10 #3).

---

## 3. DỮ LIỆU (đóng băng nguồn + cách đọc)

| Thứ | Nguồn | Ghi chú PIT |
|---|---|---|
| Sự kiện ngoại | `data_store/stock_vn/_meta/foreign_index_events.csv` (build 2026-09-05, DATA.md §2e) | **1.136 dòng = 577 sự kiện thật + 559 dòng `confidence=forecast`**. Quy ước PIT: FTSE notice thứ Sáu **sau ATC VN** ⇒ phiên tradable đầu = thứ Hai; MV đăng thứ Sáu 23:00 CET = **thứ Bảy VN** ⇒ thứ Hai; MSCI `announce_date` đã = ngày PR **+1** (sáng VN) ⇒ **chính phiên đó** tradable |
| Kỳ review (kể cả "không đổi") | `foreign_index_reviews.csv` (198 kỳ) | dùng cho §16 lịch kỳ tới, không vào pass-bar |
| Sự kiện nội (look pooled) | `data_store/stock_vn/_meta/index_membership.csv` | 174 dòng, đúng tập cha dùng |
| Giá ngày | `research/vn-graveyard-transfer-2026-09/vn_store.py` (import nguyên) | panel `data_store/stock_vn/<SYM>/1d/*.parquet`; giá ×1000 = VND |
| Sàn + ngành | `_meta/listing_20260904.csv` | `exchange`, `icb_code2` |
| AUM tracker (dose) | `data_store/stock_vn_alt/etf_flow/vaneck/VNM.parquet` cột `aum` (USD, 4.638 phiên 2009-08→2026-09) | NAV/AUM as-of close Mỹ ngày D ⇒ dùng cho phiên VN **D+1**; harness lấy giá trị tại phiên VN ≤ `sF−1` |
| Free-float (dose) | `_meta/index_weights.csv` cột `free_float_pct` (367 dòng, 68 mã, 14 index-kỳ) | dùng làm **hiệu chuẩn** proxy: mã → `free_float_pct` của kỳ gần nhất có `announce_date ≤ A`; mã không có ⇒ **median 50%** (đo trên chính bảng, thống kê về NGÀY không phải return) |
| Số CP lưu hành (dose) | `data_store/stock_vn_alt/financials/<SYM>/ratio.parquet` cột `numberofsharesmktcap` | **chỉ từ 2018Q1** ⇒ dose chỉ đo được cho sự kiện từ 2018; quý gần nhất kết thúc ≤ `A − 45 ngày` |
| Khối ngoại (chẩn đoán) | `data_store/stock_vn_alt/foreign/<SYM>.parquet` | chỉ chẩn đoán, không vào pass-bar |

### 3a. HẠN CHẾ DỮ LIỆU — khai TRƯỚC, không sửa sau

1. **⚠️ FTSE_VIETNAM_30 (rổ Fubon 00885) BỊ LOẠI KHỎI MỌI LOOK PIT.** DATA.md §2e:
   FTSE không công bố danh sách V30 công khai; báo VN chỉ biết qua PCF của Fubon **SAU
   phiên cơ cấu** ⇒ `confidence=one-mirror-post-rebalance` cho cả 16 sự kiện. Dùng nó =
   look-ahead. Chỉ được nhắc như **curiosity phi-PIT** trong FINDINGS, **không** vào bảng
   nào có tiền.
2. **AUM XFVT (Xtrackers, bám FTSE Vietnam Index) KHÔNG CÓ NGUỒN** (DATA.md §2d: "Xtrackers
   XFVT, KIM 245710.KS: chưa có nguồn"). ⇒ **dose chỉ đo được cho sự kiện MV_VIETNAM**
   (AUM VNM thật). Với FTSE, dose = **BLOCKED-DATA**; harness ghi `dose=NaN`, FINDINGS phải
   nói rõ phần trăm mẫu không có dose. **CẤM** bịa AUM XFVT bằng hằng số rồi gọi là dose.
3. **Fubon 00885 PCF đang được Data crawl** (`etf_flow/fubon/00885_pcf.parquet`, tại thời
   điểm freeze: 491 dòng 2021-04→2023-04, PARTIAL). Vì V30 đã bị loại (điểm 1) nên file này
   **không được dùng** trong campaign này. Harness không đọc nó.
4. **Trọng số rổ FTSE/MV KHÔNG CÓ** (`index_weights.csv` chỉ có VN30/VNDIAMOND/VNFINLEAD).
   ⇒ trọng số là **PROXY được khai rõ** (§7), không phải trọng số thật.
5. **Lỗ hổng kho VNINDEX**: `data_store/stock_vn/VNINDEX/1d/` thiếu 2003-04 → 2008-07 (247
   file, chỉ 1 file trong khoảng đó). Lịch phiên = lịch VNINDEX ⇒ panel bị đứt ở đó.
   **Xử lý đóng băng: cắt panel về các phiên ≥ 2009-01-01** để không có cửa sổ mom126 nào
   bắc qua lỗ. Mọi sự kiện của campaign ≥ 2016-03 ⇒ không mất gì.
   *(Ghi chú: panel của campaign CHA dựng 2026-09-03 báo 5.636 phiên 2004-01-05→2026-08-28;
   kho đã đổi sau lần refresh 2026-09-04. Đây là DISCLOSURE, không phải deviation.)*
6. **Bar cuối cùng có dữ liệu cổ phiếu = 2026-08-28.** Lịch VNINDEX có thêm 2026-09-03 và
   2026-09-04 nhưng **0/1.608 mã có giao dịch** ở hai phiên đó (kho chưa refresh giá cổ
   phiếu). **Xử lý đóng băng: cắt panel về ≤ 2026-08-28.**
7. **Sự kiện tương lai bị loại tự động**: kỳ FTSE 2026-09 (công bố 2026-09-05, cơ cấu
   2026-09-18) nằm ngoài panel ⇒ rơi khỏi mẫu. Nó là **vé forward** (§16), không phải dữ
   liệu.
8. **Sàn**: 171 mã sự kiện = 140 HSX / 21 HNX / 5 DELISTED / 4 UPCOM / 1 không có trong
   listing (GTN, không có thư mục giá ⇒ bị loại ở §4-2). Pool control giữ **HSX-only** như
   cha ⇒ sự kiện HNX/UPCOM được ghép với control HSX. Khai trước; báo số ở FINDINGS.
9. Chất lượng nguồn của sự kiện: `confidence ∈ {official-dates+two-mirrors 117,
   official-dates+one-mirror 136, two-mirrors 114, one-mirror 194}` (sau khi bỏ V30 và
   forecast). Cờ `date_quality = 'verified'` nếu `confidence` bắt đầu bằng `official-dates`
   **hoặc** `two-mirrors`, ngược lại `'derived'`. §12(e) bắt buộc kiểm dấu trên tập
   `verified`.

### 3b. DATA GATE (phải PASS trước khi chạy TEST; harness in ra và abort nếu trượt)

| gate | ngưỡng |
|---|---|
| `foreign_index_events.csv` tồn tại + đọc được | bắt buộc |
| ADD PIT của FTSE_VIETNAM sau lọc §4 | **≥ 30** |
| ADD PIT của MV_VIETNAM sau lọc §4 | **≥ 30** |
| Bar cuối panel | **≥ 2026-08-28** |
| Số cụm của look CHÍNH | **≥ 15** (nếu < 15 ⇒ `INCONCLUSIVE-POWER`, không phải KILL) |

---

## 4. ĐỊNH NGHĨA EVENT + LÀM SẠCH (đóng băng)

Event = `(symbol, index, action ∈ {ADD, DROP}, sF, sR)`.

1. **Bỏ mọi dòng `confidence == 'forecast'`** khỏi tập sự kiện chính (chúng chỉ dùng cho
   look S6, §11).
2. **Bỏ mọi dòng `index == 'FTSE_VIETNAM_30'`** (§3a-1, phi-PIT).
3. Bỏ event có `symbol` không có trong panel (⇒ GTN).
4. Bỏ event thiếu `rebalance_session` hoặc `effective_date`.
5. `symbol` viết hoa; khử trùng theo `(index, symbol, action, rebalance_session)`.
6. **Ánh xạ sang phiên** trên lịch panel (đã cắt theo §3a-5/6):
   - `sR` = chỉ số phiên **cuối cùng ≤ `rebalance_session`** (nếu ngày cơ cấu rơi vào ngày
     nghỉ thì phiên cơ cấu thật là phiên liền trước — đúng hành vi quỹ).
   - `sF` = **phiên giao dịch đầu tiên mà tin đã công khai**:
     - `index` bắt đầu bằng `FTSE` ⇒ `sF` = phiên đầu tiên **> `announce_date`** (notice ra
       sau ATC ngày công bố);
     - `MV_VIETNAM` ⇒ `sF` = phiên đầu tiên **≥ `announce_date`** (announce = thứ Bảy);
     - `MSCI_*` ⇒ `sF` = phiên đầu tiên **≥ `announce_date`** (announce đã là PR+1, sáng VN).
   - **Adapter sang harness cha:** `sA := sF − 1` và `sE := sR + 1`. (Kiểm chứng cấu trúc
     đã chạy trước freeze: `sE_thật − sR = 1` cho **553/553** sự kiện nằm trong panel ⇒
     adapter khớp định nghĩa của cha.)
7. Bỏ event có `sR − sF + 1 < 1` (không có phiên nắm giữ nào) hoặc `sR` ngoài panel.
8. **Khử trùng liên chỉ số (luật §2-iii):** trong tập **look CHÍNH** (FTSE_VIETNAM ∪
   MV_VIETNAM), nếu cùng `(symbol, action, sR)` xuất hiện ở cả hai chỉ số ⇒ giữ **một** dòng
   với `sF` NHỎ NHẤT (vào lệnh ở tin sớm nhất), `index` ghi `FTSE+MV`. (Đo trước freeze: 121
   dòng → **114** cặp `(kỳ, mã)` duy nhất, tức 7 trùng.)
9. **Cụm** (dùng cho de-cluster và null P2):
   `cluster = (action, rebalance_session)` cho mọi look chỉ có sự kiện ngoại;
   `cluster = (action, quý-năm của phiên bán)` cho look POOLED với sự kiện nội (S7).
   *Lý do:* FTSE và MV cơ cấu **cùng phiên** (thứ Sáu tuần 3 của tháng 3/6/9/12) ⇒ cụm theo
   phiên cơ cấu bắt trọn cả tương quan chéo trong kỳ lẫn trùng mã FTSE×MV.
10. Cờ phái sinh: `half = 'H1' if sR < 2021-07-01 else 'H2'`;
    `date_quality` như §3a-9; `era_etf = 'etf'` cho mọi sự kiện (đều ≥ 2016, mọi tracker đã
    tồn tại) — cột này chỉ để tương thích với code cha, **không** dùng làm điều kiện.

**Số event dự kiến sau §4 (đếm bằng NGÀY, không đụng return — đo trước freeze):**
FTSE_VIETNAM ADD 60 · MV_VIETNAM ADD 61 · union sau khử trùng **114**, **37 phiên cơ cấu**
(cụm), trong đó kỳ 2026-09 (3 mã) sẽ rơi vì ngoài panel ⇒ **~111 event / ~36 cụm**.
FTSE_VIETNAM_ALLSHARE ADD 94 (73 mã "chỉ All-Share") · MSCI_FRONTIER ADD 66 ·
DROP union FTSE+MV 93. *(Harness in `n` thực tế; CSV đổi ⇒ `n` đổi, không phải deviation.)*

---

## 5. CỬA SỔ (đóng băng, đơn vị = PHIÊN)

`BHAR(t0,t1)` = mua tại **close(t0−1)**, bán tại **close(t1)**:
`Π(1+r_i) − Π(1+r_bench)` trên các phiên `t0..t1`. `CAR` báo kèm (chẩn đoán).

| Cửa sổ | phiên | vai trò |
|---|---|---|
| `W_pre` | `[sF−20, sF−1]` | chẩn đoán anticipation — **KHÔNG tradable** |
| `W_ann` | `[sF, sF+2]` | phản ứng công bố (đã bao gồm phiên vào lệnh) — chẩn đoán |
| **`L1a` (CHÍNH)** | mua close(`sF`), bán close(`max(sR, sF+S)`) | **cửa sổ TRADABLE** |
| `L1b` | mua close(`sF`), bán close(`sR`) bất kể T+2 | bracket khoá T+2 |
| `W_eff` | `[sR, sR+2]` | phiên cơ cấu + hiệu lực — chẩn đoán return **và volume** |
| `W_post` | `[sR+2, sR+21]` = `[sE+1, sE+20]` | đảo chiều sau hiệu lực |

Độ dài `L1b` (đo trước freeze, phiên): FTSE median **10** (min 9), MV median **5**,
MSCI median **13**.

**min_obs (luật 7b — CẤM `np.nansum` trần):** một cửa sổ chỉ được tính nếu mã có **≥ 80%**
số phiên trong cửa sổ với `traded=True` và `ret` hợp lệ; nếu không, event bị loại **khỏi cửa
sổ đó** và đếm vào `n_truncated` (in ra `out_run.txt`). Không NaN nào bị coi là 0.

---

## 6. BENCHMARK (đóng băng)

**B1 — VNINDEX, beta = 1.** Báo kèm; *không* phải benchmark pass-bar.

**B2 — CONTROL MATCHED (benchmark CHÍNH; đây LÀ null cùng-ngày của luật 7l).**
Lập tại phiên `sF−1`, hàm `pick_controls` của cha, **không sửa**:

*Pool đủ điều kiện tại `sF−1`:* `traded=True`; `ADV60` (median 60 phiên `close×volume`)
**≥ 1e9 VND**; `close ≥ 1000 VND`; `exchange == 'HSX'`; ≥ 127 phiên lịch sử (đủ mom126);
**không** là symbol của bất kỳ event nào (ngoại ∪ nội) trong **±60 phiên** quanh `sF`;
không phải chính mã event.

*Đặc trưng match:* `x1 = log(ADV60)`, `x2 = mom126 = close(sF−1)/close(sF−127) − 1`,
z-score trong pool ngày đó. **Match cứng theo ngành** `icb_code2`; ngành < 3 mã ⇒ nới ra
toàn pool + cờ `sector_relaxed`. Euclid trên `(z1,z2)` ⇒ **k = 3** mã gần nhất, return
control = trung bình đơn (EW, tái cân bằng hằng ngày). Pool < 3 ⇒ event bị loại khỏi sổ B2.

**LỆCH SO VỚI CHA (khai trước, §17-1):** cha loại khỏi pool control mọi mã đang là thành
viên VN30/VNDIAMOND/VNFINLEAD. Campaign này **KHÔNG loại** vì (i) sự kiện ngoại chủ yếu là
large-cap, loại hết large-cap nội khỏi pool sẽ ép ghép với mã nhỏ hơn hẳn về ADV — hỏng
chính cái đang muốn khử; (ii) thành viên VN30 **không** chịu cầu bị ép của FTSE/MV trong
cửa sổ này (lịch cơ cấu khác nhau: VN30 hiệu lực thứ Hai đầu tháng 2/8, FTSE/MV thứ Sáu
tuần 3 tháng 3/6/9/12); (iii) mã đang trong ±60 phiên của **bất kỳ** event nội hay ngoại
vẫn bị loại — đó mới là nguồn nhiễm thật.

---

## 7. DEMAND SHOCK / DOSE (đóng băng — đây là mở ngỏ #1 của cha)

**dose1 (CHÍNH, chỉ đo được cho sự kiện `MV_VIETNAM`):**

```
dose1_i = AUM_VNM(phiên VN ≤ sF−1, USD) × FX × w_hat_i / ADV60_i(sF−1)
w_hat_i = ffmcap_i / Σ_{j ∈ VN30 PIT tại sF−1} ffmcap_j
ffmcap_i = shares_out_i(quý kết thúc ≤ A−45 ngày) × close_i(sF−1) × ff_i
```
- `FX = 24.000 VND/USD` **hằng số đóng băng** (dose chỉ dùng để XẾP HẠNG; FX trôi
  22k→26k trong 10 năm = nhiễu bậc hai so với dải cross-section).
- `ff_i` = `free_float_pct/100` từ `index_weights.csv` (kỳ gần nhất có `announce_date ≤ A`),
  mã không có ⇒ **0,50** (median của bảng).
- **Mẫu số dùng rổ VN30 PIT làm proxy cho tổng ff-mcap của rổ MV Vietnam Local** (~25-30
  large-cap VN). **Đây là PROXY, khai rõ**: MV không công bố rổ/trọng số ở kho này.
- `w_hat` **không cap**. Bản cap 15% + chuẩn hoá lại chỉ báo như **sensitivity** trong cùng
  look S8, không phải look mới.
- Đơn vị: **"bao nhiêu phiên ADV mà quỹ phải mua"**.

**dose0 (thô, sensitivity trong cùng look):** `AUM_VNM × FX / ADV60_i` (bỏ trọng số).

**Coverage phải báo trung thực:** dose chỉ có cho `MV_VIETNAM` **và** sự kiện từ 2018
(số CP lưu hành). Sự kiện FTSE ⇒ `dose = NaN` (BLOCKED-DATA, §3a-2).
**Nếu `n_dose < 24` event ⇒ điều kiện #5 = `INCONCLUSIVE-DOSE` và tính là KHÔNG ĐẠT**
(bảo thủ), FINDINGS phải nói rõ đó là thiếu dữ liệu chứ không phải bằng chứng chống.

**Tercile** T1 thấp → T3 cao, chia trong chính mẫu có dose. Dự đoán: BHAR tăng theo tercile.

---

## 8. MA SÁT & TÍNH THỰC THI (đóng băng)

- **Phí: 40 bps round-trip** (0,15% mua + 0,15% bán + 0,10% thuế bán), trừ **một lần** vào
  BHAR mỗi event. Stress ×1,5 = 60 bps (§12a).
- **T+2:** mua close(`sF`) ⇒ phiên bán sớm nhất `sF + S`, **S = 3 phiên trước 2022-08-29**,
  **S = 2 từ 2022-08-29**. `L1a` bán tại `max(sR, sF+S)`, cờ `settlement_forced` nếu bị đẩy
  quá `sR`. `L1b` bán tại `sR` bất kể T+2. **`L1a − L1b` đo riêng đóng góp của khoá T+2**;
  nếu tiền chỉ đến từ `L1a > L1b` thì đó là artifact khoá (bài học wyckoff-vn).
- **Biên độ giá:** `lim_up` tại phiên vào ⇒ dời tối đa 3 phiên; hết ⇒ `UNTRADABLE_ENTRY`,
  loại khỏi sổ tiền (vẫn giữ trong bảng thống kê, báo số). `lim_dn` tại phiên ra ⇒ dời tối
  đa 3 phiên.
- **Fill = giá đóng cửa** (HOSE có ATC) — bản CHÍNH.
- **LUẬT 7i — BRACKET FILL (bắt buộc, cha không có):** khoá T+2, dời trần/sàn và giả định
  "khớp đúng ATC" đều là ma sát **có thể làm tốt lên**. Look chính phải được báo kèm bốn
  mức fill trên **cùng cặp phiên vào/ra của `L1a`**:

  | nhãn | giá vào | giá ra |
  |---|---|---|
  | `CLOSE` (đóng băng, chính) | close(e0) | close(x) |
  | `OPEN` | open(e0) | open(x) |
  | `ADVERSE` (đầu dưới) | **high(e0)** | **low(x)** |
  | `FAVORABLE` (đầu trên) | low(e0) | high(x) |

  Return sự kiện của bracket = `(P_ra/P_vào − 1) − (BH return của control close-to-close
  trên `[e0+1, x]`) − phí`. **Nếu `ADVERSE ≤ 0` thì look KHÔNG certify được** — verdict
  không được cao hơn `PARKED`, đúng tiền lệ rsi2-maker / vn-pead.
  *(Phiên "được lấp" của panel có H=L=C ⇒ bracket suy biến về CLOSE ở đúng những phiên
  không giao dịch — báo tỷ lệ.)*

---

## 9. NULL / PLACEBO (đóng băng)

**P2 — placebo GIỮ CỤM (null CHÍNH), B = 200.** Mỗi draw: mỗi cụm rút **một** offset chung
`δ`, `|δ| ∈ [60, 750]` phiên, dấu ngẫu nhiên; dịch cả `sF` và `sR` của mọi event trong cụm;
**lập lại control matched tại ngày đã dịch**; tính lại toàn bộ thống kê. Cửa sổ dịch ra
ngoài panel ⇒ rút lại tối đa 20 lần, sau đó bỏ cụm đó trong draw đó. Hàm `placebo_draws`
của cha, không sửa. Seed `20260905`.

P2 giữ nguyên: thành phần mã, độ dài cửa sổ, **số lệnh**, **thời gian nắm giữ**, và tương
quan chéo trong cụm (corr ngày trung bình giữa mã thanh khoản VN 2016+ đo được = **0,305**).
⇒ **luật 7k (turnover-matched) thoả mãn by construction**; §13 vẫn báo turnover sổ thật
cạnh turnover sổ null bằng số.

**P1 — placebo độc lập từng event, B = 200** (null phụ).

**Thống kê chính:** `t_null = (thật − mean(P2)) / sd(P2)`, một phía theo dấu đã khai ở §2;
kèm p thực nghiệm một phía.
**De-cluster:** mọi thống kê tổng hợp tính trên **trung bình cấp cụm** trước, rồi mean qua
cụm. Bảng cũng báo số cấp-event (naive).

**Quy ước bắt buộc (luật G4 blind-repro):** pool z-score = pool đủ điều kiện ngày đó;
`sign(0) = 0`; `traded=False` ⇒ `ret` thiếu (không phải 0); "nửa" cắt tại **2021-07-01**
theo `rebalance_session`.

---

## 10. PASS-BAR (ĐÓNG BĂNG — không diễn giải lại sau khi thấy số)

Look CHÍNH = **`L1a`, ADD, index ∈ {FTSE_VIETNAM, MV_VIETNAM}, BHAR ròng phí, benchmark B2,
de-clustered, fill CLOSE.** Tám điều kiện — **nguyên văn bar của cha**, chỉ #4 đổi nội dung
(cha: kỷ nguyên ETF; ở đây mọi sự kiện đều trong kỷ nguyên ETF ⇒ thay bằng placebo cơ chế
mạnh hơn), phần còn lại giữ y nguyên để **so sánh được với cha**:

| # | điều kiện | ngưỡng |
|---|---|---|
| 1 | Dấu + độ tin cậy | mean BHAR ròng > 0 **và** `t_null(P2) ≥ 2.0` |
| 2 | **Kinh tế** (7h) | mean BHAR ròng ≥ **+1,00%/lệnh** **và** báo kèm %/yr của sổ tiền |
| 3 | Nhất quán 2 nửa (dải chết 7e) | cùng dấu ở H1 (< 2021-07) và H2 (≥ 2021-07); nửa nào \|mean\| < 0,30% ⇒ `INCONCLUSIVE`, không tính fail |
| 4 | **PLACEBO CƠ CHẾ** | mean(look chính) **> ** mean(nhóm "chỉ FTSE All-Share", tức có tin vào rổ nhưng **KHÔNG có ETF nào bám**) |
| 5 | Dose-response | tercile `dose1` đơn điệu không giảm (T1 ≤ T2 ≤ T3) **hoặc** T3 − T1 ≥ +1,0 pp; `n_dose < 24` ⇒ `INCONCLUSIVE-DOSE` = KHÔNG ĐẠT |
| 6 | Crash-strip (7g) | bỏ 3 event BHAR cao nhất ⇒ `z ≥ 1,0` **so với null P2 đã bỏ 3 event cao nhất của chính nó** |
| 7 | DSR | `DSR > 0,95`, `n_trials` theo §11 (luật 7j) |
| 8 | **CƠ CHẾ (volume)** | `volratio(sR) = volume(sR)/median(volume[sR−65, sR−6])` có **median ≥ 1,30** và `z ≥ 2` so với cùng thống kê trên P2 |

**Chấm cơ học:**
- **Đủ 8** ⇒ `PROMISING` (chờ G3-G4). Không có đường lên `VALIDATED` trong campaign này.
- Đạt **1 + 2** nhưng trượt 4/5/6/8 ⇒ `PARKED` (hoặc `PARKED-FORWARD` nếu điều kiện hồi
  sinh chỉ có thể giải bằng dữ liệu tương lai) + nêu rõ điều kiện hồi sinh.
- **Trượt #1** ⇒ `KILL` + kill-type bắt buộc (1-5).
- **Trượt #8 mà #1 vẫn đạt** ⇒ **CẤM gọi là hiệu ứng index-demand**; đổi nhãn + điều tra.
- **Trượt #4** (All-Share chạy bằng hoặc hơn) ⇒ cơ chế là TIN/CHÚ Ý, không phải cầu bị ép ⇒
  đổi nhãn sang `TRANSFERS-AS-SIGNAL` cao nhất, không được gọi là forced-flow.
- **Bracket 7i `ADVERSE ≤ 0`** ⇒ trần verdict = `PARKED` bất kể 8/8.

**Điều khoản POWER (chặn kill giả):** `n_clusters < 15` ⇒ **`INCONCLUSIVE-POWER`**;
`n_ADD < 40` **hoặc** MDE tại t=2 > **3,0%** ⇒ **`PARKED-BLOCKED-POWER`**, không phải KILL.

**Vế DROP** không có pass-bar giao dịch (VN không cho bán khống): chỉ báo dấu + `t_null`,
trả lời "đang cầm mã sắp bị loại thì nên thoát khi nào".

**Từ vựng verdict** (không thêm bớt): `KILL` (kill-type 1-5) / `PARKED` / `PARKED-FORWARD` /
`FORWARD-ONLY` / `PROMISING` / `TRANSFERS-AS-SIGNAL`. Ngôn ngữ **STAGE-1**: kết quả chỉ nói
"đáng nghiên cứu tiếp / giết", không bao giờ nói "validated".

---

## 11. POWER / MDE + NGÂN SÁCH MULTIPLICITY (tính TRƯỚC khi chạy)

**Thống kê cấu trúc đo trên panel (không phải kết quả event), 2016+:**
`sd` return ngày của mã thanh khoản (ADV ≥ 5 tỷ) = **2,45%**; corr ngày trung bình giữa
chúng = **0,305**; pool control đủ điều kiện median = **184 mã/phiên**.

- Control 3 mã: `var(r_c) = σ²(1/3 + 2/3·0,305) = 0,536σ²`; `cov(r_i,r_c) = 0,305σ²`
  ⇒ `var(AR) = σ²(1 + 0,536 − 0,610) = 0,926σ²` ⇒ `σ_AR ≈ 2,36%/phiên`.
- Cửa sổ trộn FTSE(10)+MV(5) ⇒ độ dài hiệu dụng ≈ 8 phiên ⇒ `σ_event ≈ 2,36%·√8 ≈ 6,67%`.
- Cụm: n ≈ 111, 36 cụm, cỡ TB 3,1; corr trong cụm sau match giả định 0,2 ⇒ design effect
  ≈ 1,42 ⇒ `n_eff ≈ 78` ⇒ `SE ≈ 6,67%/√78 ≈ 0,76%`.
- **MDE tại t = 2,0 ≈ +1,51%/event.** Hiệu ứng của campaign CHA (+2,21%) và literature
  (S&P +3-5%, EM lớn hơn) nằm **trên** ngưỡng ⇒ đủ power cho giả thuyết đã nêu; **không**
  đủ power cho hiệu ứng < 1,5% (⇒ điều khoản POWER §10).
- *(SE thực tế lấy từ null P2, không từ công thức này.)*

**NGÂN SÁCH LOOK (ĐÓNG — luật 7j: đếm TRIAL ĐỘC LẬP, không đếm tập con lồng nhau):**

| # | look | độc lập? |
|---|---|---|
| **P** | **`L1a` ADD · FTSE_VIETNAM ∪ MV_VIETNAM · B2 (CHÍNH)** | **✔ (1)** |
| S1 | `L1a` ADD · chỉ FTSE_VIETNAM | ✘ tập con của P |
| S2 | `L1a` ADD · chỉ MV_VIETNAM | ✘ tập con của P |
| S3 | `L1a` ADD · FTSE_VIETNAM_ALLSHARE (universe KHÁC) | **✔ (2)** |
| S4 | `L1a` ADD · MSCI_FRONTIER (universe KHÁC) | **✔ (3)** |
| S5 | `L1a` DROP · FTSE ∪ MV (SIGNAL khác — chiều ngược) | **✔ (4)** |
| S6 | `W_post` ADD · FTSE ∪ MV (cửa sổ/SIGNAL khác) | **✔ (5)** |
| S7 | **Forecast-entry**: mua close phiên sau **bài dự báo CTCK** → bán `sR` (SIGNAL khác: danh sách dự báo, không phải danh sách thật) | **✔ (6)** |
| S8 | POOLED: P ∪ 91 event nội của cha (cụm theo `(action, quý)`) | ✘ tập cha/con của P |
| S9 | Dose tercile `dose1` (T1/T2/T3 = MỘT phép thử đơn điệu) | ✘ tập con của P |
| D1 | `L1a` ADD cost ×1,5 | ✘ cùng signal |
| D2 | `L1b` (bracket T+2) | ✘ cùng signal |
| D3 | Bracket fill OPEN / ADVERSE / FAVORABLE | ✘ cùng signal |
| D4 | `W_pre`, `W_ann`, `W_eff` (chẩn đoán) | ✘ không tradable |

**`n_trials` cho DSR = 6** (P, S3, S4, S5, S6, S7 — khác nhau về SIGNAL **hoặc** UNIVERSE
và không lồng nhau). **Báo cả hai cách** (luật 7j): `n_trials_naive = 10` (P + S1..S9).
Không được thêm look sau khi thấy số; look mới = campaign mới.

---

## 12. BATTERY G2 (chạy cho look chính, bất kể verdict)

(a) **cost ×1,5** (60 bps RT).
(b) **entry delay +1 phiên** (mua close `sF+1`).
(c) **sub-period**: 2 nửa (cắt 2021-07-01); từng chỉ số; theo năm (mô tả).
(d) **crash-strip 7g**: bỏ 3 event BHAR cao nhất, đọc **so với null P2 đã strip giống hệt**.
(e) **chất lượng nguồn**: chỉ event `date_quality='verified'` ⇒ dấu phải giữ.
(f) **jackknife cấp cụm**: bỏ lần lượt từng cụm ⇒ báo min/max, có đảo dấu không.
(g) **G2(g) PRICE-BASELINE CONTROL (bắt buộc, luật thường trực):** một biến **thuần giá**
    matched-count cùng cửa sổ có tái tạo ≥ 70% khoảng cách không? Bản đóng băng: với mỗi
    event, thay mã ADD bằng mã **có `mom126` cao nhất** trong pool đủ điều kiện cùng ngày
    (cùng số lượng, cùng cửa sổ, cùng control matched) ⇒ tỷ số `gap_giá / gap_thật`.
    ≥ 70% ⇒ **kill-type 4**. (Chỉ chấm khi `gap_thật > 0`; gap âm ⇒ ghi "không chấm được".)
(h) **cơ chế volume** (§10 #8) theo chỉ số và theo nửa + chẩn đoán khối ngoại quanh `W_eff`.
(i) **DSR** trên sổ tiền, `n_trials = 6` (báo kèm bản `n_trials = 10`).
(j) **7i bracket fill** LOW/OPEN/CLOSE/HIGH (§8).
(k) **QA-sim chạy MÙ ở GIAI ĐOẠN 1** (`qa_smoke.py`, ngày giả): ORACLE (bơm +3%/cửa sổ ⇒
    thu hồi ≈ +3%), NULL (ngày ngẫu nhiên ⇒ mean ≈ 0, t ~ N(0,1)), LAG-SHIFT (dịch hiệu ứng
    +5 phiên ⇒ thu hồi suy giảm đơn điệu = **oracle decay**), COST-MONOTONE, NO-LOOKAHEAD.

---

## 13. SỔ TIỀN (luật 7h — mọi claim phải quy ra tiền)

**(a) Sổ tiền mặt `L1a-book`:** mỗi event ADD mở một vị thế long spot, **EW trên các vị thế
mở đồng thời**; ngày không có vị thế ⇒ tiền mặt, return 0. Phí 40 bps trừ tại ngày vào/ra.
Báo: **%/yr compound**, Sharpe, maxDD, **% thời gian có vị thế**, số lệnh, **bps/lệnh**,
turnover (lệnh/năm) — và so với (i) mua-giữ VNINDEX, (ii) **sổ null dựng từ P2**
(zero-line đúng universe, luật 7g/7k; báo turnover của null cạnh turnover của sổ).

**(b) Luật XOAY VÒNG trên sleeve ETF (khung của cha):** mặc định giữ chỉ số (B1); trong cửa
sổ `[sF, sR]` đổi phần sleeve sang mã ADD. Số cần báo = `book_ann` với benchmark **B1**
(= "đổi ETF chỉ số lấy mã ADD"), và bps/lệnh vs B1.

**(c) SỔ LỊCH (luật 7l — cho người đọc thấy bao nhiêu là THỊ TRƯỜNG, bao nhiêu là CHỌN
LỌC):** mua **EW toàn bộ mã thanh khoản đủ điều kiện** (pool §6) trong **đúng những cửa sổ
`[sF, sR]` đó**, cùng phí ⇒ %/yr và bps/lệnh. Nếu sổ lịch tái tạo phần lớn kết quả thì biến
"được thêm vào rổ" là NGÀY chứ không phải CHỌN LỌC (đúng cách vn-earnings-timeliness chết).

---

## 14. KIỂM 7l TRƯỚC KHI ĐÓNG BĂNG (đã chạy, 5 phút, chỉ dùng thống kê về NGÀY)

Luật 7l đòi chứng minh biến sự kiện **không phải là NGÀY** trước khi chạy tiền:

- Trong một ô `(phiên tín hiệu × kỳ review)`, số mã ADD trung bình = **3,27** (min 1, max
  11 trên 37 phiên cơ cấu của union FTSE∪MV), trong khi pool ứng viên đủ điều kiện cùng ngày
  = **median 184 mã** (67 mã năm 2016 → 214 mã năm 2022).
- ⇒ **sổ ôm ~1,8% ứng viên cùng ngày** (so với **98,9%** của corpse
  `vn-earnings-timeliness`). Biến ADD có phương sai thật TRONG ô ⇒ **7l PASS**.
- Dù vậy zero-line **vẫn** là null cùng ngày: (i) control matched B2 đo trên **đúng những
  phiên đó**, (ii) sổ lịch §13c mua **cả** pool cùng cửa sổ. Cả hai đều báo trong FINDINGS.

---

## 15. FAILURE MODE DỰ KIẾN & BẢN ĐỒ KILL-TYPE (khai trước)

| # | failure mode | dấu hiệu | kill-type |
|---|---|---|---|
| i | Confound momentum | B1 dương mạnh nhưng B2 ≈ 0; G2(g) tái tạo ≥ 70% | **4** |
| ii | Anticipation / self-gating (dự báo CTCK đã ăn hết) | `W_pre` lớn, `L1a` ≈ 0, S7 forecast-entry ≫ P | **5** |
| iii | Chết vì phí / biên độ / bracket 7i | gross > 0 nhưng < 40 bps, hoặc `ADVERSE` âm sâu | **2** |
| iv | Một cụm gánh hết | jackknife đảo dấu; crash-strip chết | **3** |
| v | Zero-info | B1 ≈ B2 ≈ 0, không phân biệt được với P2 | **1** |
| vi | Cơ chế vắng mặt | không có volume spike tại `sR` ⇒ quỹ ngoại khớp thoả thuận/ngoài sàn | không kill; **đổi nhãn** + PARKED |
| vii | Artifact khoá T+2 | `L1a ≫ L1b` | không phải alpha; hạ verdict |
| viii | Tin chứ không phải cầu | All-Share (không ETF) chạy bằng hoặc hơn ⇒ trượt #4 | đổi nhãn, không gọi forced-flow |
| ix | Kích thước vẫn không đủ | dose phẳng **và** volume spike vắng ⇒ trục "cầu bị ép trên VN" đóng lần 2 | **1** (cùng `vn-etf-flow`) |

---

## 16. ĐẦU RA + LỊCH KỲ TỚI

`PREREG.md` + `PREREG.sha256` · `harness.py` · `qa_smoke.py` · `out_smoke.txt` (giai đoạn 1)
· `out_run.txt` (TEST **một lần**) · `results.csv` · `verdict.json` (harness ghi) ·
`events_used.csv` · `DISCLOSURES.md` · `FINDINGS.md`.

`FINDINGS.md` bắt buộc: HEADLINE + verdict (+kill-type/park-reason) → bar 8 điều kiện chấm
cơ học → ba câu nội dung → bảng theo chỉ số → volume fingerprint → look forecast → dose
(coverage trung thực) → full grid → battery/QA (kèm oracle decay) → dòng registry →
**mục tiếng Việt "Cho user dùng tay"** kèm **lịch kỳ review ngoại kế tiếp**.

**Lịch (suy từ ground rules trong DATA.md §2e + `foreign_index_reviews.csv`, phải kiểm lại
thông báo thật):** FTSE Vietnam kỳ **2026-09 ĐÃ CÔNG BỐ 2026-09-05** (3 ADD / 21 DROP), cơ
cấu **2026-09-18**, hiệu lực 2026-09-21 — đây là **vé forward $0** của campaign.
MV Vietnam kỳ 2026-09: công bố thứ Sáu tuần 2 (≈ 2026-09-11 tối CET = 2026-09-12 VN), cơ
cấu 2026-09-18. MSCI kỳ 2026-11: PR ≈ 2026-11-10/11, cơ cấu tuần cuối tháng 11.

---

## 17. LỆCH SO VỚI HARNESS CHA (khai trước — không được thêm sau)

1. **Pool control không loại thành viên VN30/VNDIAMOND/VNFINLEAD** (§6, có lý do).
2. **`window_for` được thay** (monkeypatch có chủ đích, ghi trong code) để: `W_ann` =
   `[sF, sF+2]` thay vì `[sA, sA+2]`, và thêm các kind bracket fill (§8). Mọi kind khác giữ
   nguyên công thức của cha qua adapter `sA = sF−1`, `sE = sR+1`.
3. **Panel bị cắt** về `[2009-01-01, 2026-08-28]` (§3a-5/6).
4. **Cụm = `(action, rebalance_session)`** thay vì `(index, effective_date, action)` —
   để bắt trùng FTSE×MV cùng phiên cơ cấu.
5. **Dose khác hoàn toàn** (AUM thật × trọng số proxy thay cho turnover ETF).
6. **Điều kiện #4 của bar** đổi từ "kỷ nguyên ETF" sang **placebo All-Share** (§10).
7. **Thêm bracket fill 7i** (cha không có) và **thêm `verdict.json`**.
8. **Seed** `20260905` (cha: `20260903`).

---

## 18. QUY TẮC LỆCH CHUẨN

TEST chạy **MỘT LẦN** sau khi file này freeze (`shasum -a 256 PREREG.md > PREREG.sha256`).
Mọi lệch so với văn bản này phải ghi trong `DISCLOSURES.md` + mục DEVIATIONS của
`FINDINGS.md`, kèm lý do và ảnh hưởng. **Không** thêm cửa sổ / look / benchmark sau khi thấy
số. Nếu CSV sự kiện được Data cập nhật **sau** freeze: harness đọc lại nên `n` sẽ đổi — đó
**không** phải deviation (luật §4 không đổi), nhưng `out_run.txt` phải in `n` thực tế +
sha256 của CSV đã dùng.

GIAI ĐOẠN 1 (trước TEST) chỉ được chạy `qa_smoke.py` ở chế độ **MÙ**: mọi event dùng **ngày
giả**, không in bất kỳ thống kê nào của event thật.
