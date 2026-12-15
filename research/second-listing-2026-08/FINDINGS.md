# FINDINGS — second-listing-2026-08

**Sự kiện "thêm venue": HL list perp cho coin ĐÃ trade trên Binance (test demand-curve
Shleifer-1986 trên venue thứ hai).**

*Alpha Researcher (opus5), 2026-08-30. PREREG.txt đóng băng TRƯỚC mọi phép tính return;
TEST chạy MỘT LẦN (`out_run.txt`). Tier-1 / STAGE-1 DISCOVERY — không tuyên "validated".*

## VERDICT: **NULL** — kill-type **1 (zero-info)**, cộng confound selection áp đảo

Không cửa sổ hậu-event nào đạt pass-bar đóng băng (§9 PREREG). Chi tiết ở §4.
Ngoài verdict, campaign trả về **một fact có giá trị độc lập** (§3): HL **không** list
ngẫu nhiên — nó list thứ **vừa chạy +27% market-adjusted trong 30 ngày trước đó**.

---

## 1. MẪU SAU CENSORING — n = 53 event (38 ngày list riêng biệt)

| Bước lọc (đóng băng §4-5 PREREG) | Còn lại |
|---|---|
| Coin trong `hl-native-panel/coverage.csv` | 176 |
| − LEFT-CENSORED (`first` < 2023-03-28 = panel-start + 30d) | −11 → 165 |
| − không có perp Binance (APEX, CASHCAT, GRAM, MNT, PURR) | −5 → 160 |
| − **< 60 ngày lịch sử Binance TRƯỚC ngày HL list** | −107 → **53** |

**Giải phẫu 107 coin bị loại — đây là kết quả tự nó:**
- **74 (46% của 160): `n_prior = 0`** → HL list perp **TRƯỚC** khi Binance từng trade coin đó.
  **HL thường là venue ĐẦU TIÊN, không phải venue thứ hai.**
- 33 (21%): Binance mới list < 60d trước HL (hai venue gần như đồng thời).
- **53 (33%): mẫu event thật** — median **1.075 ngày** lịch sử Binance (~3 năm) trước HL.
  Đúng loại coin mà hypothesis cần: AAVE ADA APT BCH DOGE DOT LINK UNI XLM XMR XRP…
  (không có coin non — coin non đã bị chính rule này loại, tách sạch khỏi corpse listing-drift).

Event flow **1.58 event/tháng** trong 33.5 tháng (2023-04-03 → 2026-01-18).
Phân bố ngày event theo halving band (chỉ đếm): H36-48@2020: 39 · H06-18@2024: 5 ·
H18-24@2024: 5 · H00-06@2024: 2 · H24-36@2020: 2.

**Panel**: Binance 678 perp survivorship-free, 2019-09-08 → **2026-08-26** (calendar daily);
benchmark = EW return của PIT top-50 ADV30 shift-1 (POOL = MEMBERS), 50.0 member/ngày từ 2024.

---

## 2. BẢNG CAR + PSEUDO-EVENT CONTROL (kết quả chính)

CAR = TỔNG abnormal return ngày (`r_coin − r_EWtop50`), simple return, cửa sổ calendar-day.
**Median là thống kê chính** (mean chỉ để lộ right tail — bài học listing-drift).
Pseudo = 5 cửa sổ ngẫu nhiên CÙNG COIN, cách event ≥ 180 ngày (n=265), cùng rule coverage.
p = randomization test một phía, B=2000, giữ nguyên thành phần coin của mẫu thật.

| Cửa sổ | n | **median REAL** | mean REAL | median PSEUDO | **LIFT (pp)** | p | clears control? | de-cluster (38 ngày) |
|---|---:|---:|---:|---:|---:|---:|:--:|---:|
| **W1 [−30,−1]** (confound) | 53 | **+27.18%** | +44.36% | −1.32% | **+28.50** | 0.0000 | **YES** | +28.79% |
| **W2 [0,+5]** | 53 | −2.30% | +6.09% | −1.22% | −1.08 | 0.0785 | no | −1.19% |
| **W3 [+6,+30]** | 53 | −3.87% | +0.54% | −2.58% | −1.28 | 0.1370 | no | −2.11% |
| **W4 [+31,+90]** | 53 | +1.90% | +8.28% | −4.03% | +5.93 | 0.0130 | YES | +6.14% |

Splits đã khai báo (median CAR):

| Cửa sổ | nửa ĐẦU (n=26) | nửa SAU (n=27) | cùng dấu? | ADV-LOW (26) | ADV-HIGH (27) |
|---|---:|---:|:--:|---:|---:|
| W1 | +9.10% | +54.60% | ✓ | +15.66% | +42.83% |
| W2 | −1.64% | −8.26% | ✓ | +8.94% | −4.22% |
| W3 | −0.44% | −7.75% | ✓ | −0.75% | −4.23% |
| W4 | +8.80% | −2.81% | ✗ | +6.22% | +1.77% |

Theo năm (mô tả, chỉ dùng một chiều để GIẾT — không cứu): W2 → 2023 −2.85% (n=35),
2024 +11.75% (12), 2025 −17.07% (3), 2026 −1.16% (3). W4 → +2.21 / +1.20 / +17.22 / −5.82.
**n của 2025-2026 chỉ là 3 event — mọi con số theo năm sau 2024 là nhiễu, không đọc được.**

---

## 3. CÂU HỎI CONFOUND — TRẢ LỜI THẲNG: **CÓ, và nó áp đảo mọi thứ khác**

> *"Giá Binance có chạy TRƯỚC ngày HL list không?"*

**Có, quyết định.** 30 ngày trước khi HL list, coin đó đã **outperform EW top-50 median
+27.18%** (mean +44.36%), trong khi cùng coin đó ở một cửa sổ 30 ngày ngẫu nhiên chỉ
**−1.32%**. Lift **+28.5 điểm phần trăm**, randomization p = 0.0000, và **sống nguyên vẹn
sau de-cluster** (+28.79% ở cấp ngày-list) và **cùng dấu ở cả hai nửa** (+9.1% / +54.6%)
lẫn cả hai ADV tier (+15.7% / +42.8%). Ví dụ đuôi: kFLOKI +215%, TRB +160%,
kLUNC +138%, XLM +120%, ZEC +117% trong 30 ngày TRƯỚC ngày HL list.

**Hệ quả cho hypothesis:** đây là **endogeneity/selection thuần** (failure-mode (iv) của
F6, đoán đúng). HL không tạo ra nhu cầu cho một tài sản trung lập — HL **list thứ đang
pump**. Vì vậy:
1. Bất kỳ CAR hậu-event dương nào cũng **không thể** được đọc là demand-curve effect nếu
   chưa khử được cái pre-run +27% này; và
2. Kiểm soát pseudo-event của campaign này **không khử được nó** — pseudo lấy cửa sổ ngẫu
   nhiên của cùng coin, **không match theo pre-run**. Nên "lift" ở W4 (+5.9pp) là so
   *"cửa sổ ngay sau một cú pump 27%"* với *"cửa sổ ngẫu nhiên"*, chứ không phải so
   *có-listing* với *không-listing khi đã pump như nhau*. **Đây là giới hạn thiết kế đã
   khai báo, không phải phát hiện hậu kỳ** — và nó là lý do W4 sẽ không được cứu (§4).

---

## 4. PASS-BAR (nguyên văn §9 PREREG) — từng cửa sổ hậu-event

| Cửa sổ | (a) \|median\| ≥ 2% | (b) cùng dấu 2 nửa | (c) clears control | (d) sống sau de-cluster | KẾT |
|---|:--:|:--:|:--:|:--:|:--:|
| W2 [0,+5] | ✓ (−2.30%) | ✓ | **✗** (p=0.079, lift −1.1pp) | ✓ | **fail** |
| W3 [+6,+30] | ✓ (−3.87%) | ✓ | **✗** (p=0.137, lift −1.3pp) | ✓ | **fail** |
| W4 [+31,+90] | **✗** (+1.90%) | **✗** (+8.8 / −2.8) | ✓ | ✓ | **fail** |

⇒ **VERDICT = NULL.**

**Cái gần nhất với tín hiệu, và vì sao nó vẫn chết (ghi để QA soi, không phải để cứu):**
W4 [+31,+90] **clears the control** (p=0.013, lift +5.9pp, de-cluster +6.1%) nhưng
(a) độ lớn **+1.90% < 2.00%** — trượt sát bar đóng băng, và (b) hai nửa **đổi dấu**
(+8.80% nửa đầu → −2.81% nửa sau). Cộng thêm lý do cơ chế ở §3: "lift" của W4 chủ yếu
phản ánh việc pseudo-median của nhóm coin này ÂM (−4.03% cho một cửa sổ 60 ngày bất kỳ
= alt bleed vs top-50), chứ không phải một cú đẩy giá do listing. Không có cửa sổ nào
được diễn giải lại sau khi thấy số (PREREG §11).

**Về giả thuyết gốc (demand-curve):** ở cửa sổ sát event nhất, nơi áp lực cầu phải xuất
hiện nếu nó tồn tại — W2 [0,+5] — median là **−2.30%**, tức **ngược dấu dự đoán**, và
**không phân biệt được** với baseline của chính coin đó (pseudo −1.22%, p=0.079).
Đây chính là kết quả mà §2 PREREG nói là "có giá trị kể cả khi bằng 0": **perp có nguồn
cung co giãn** (hợp đồng tạo tuỳ ý, không có float cố định như equity), nên hiệu ứng
index-add của Shleifer/Harris-Gurel **không chuyển giao sang venue-add trên perp**.

---

## 5. TRADABILITY (CHỈ LÀ GHI CHÚ — không cấp verdict giao dịch)

- **Tần suất**: 1.58 event/tháng (53 event / 33.5 tháng) — và đó là *trước* khi loại
  event trùng ngày (38 ngày riêng biệt ⇒ ~1.1 ngày-giao-dịch/tháng). Một sổ dựa trên
  event này ngồi im gần như toàn bộ thời gian.
- **Chi phí**: 6.5 bps/side ⇒ ~13 bps khứ hồi (chưa kể funding cho hold 60-90 ngày ở W4,
  thứ đã ăn 18%/yr của voltarget). Cỡ hiệu ứng lớn nhất còn sống (W4 lift +5.9pp) **về
  danh nghĩa** vượt chi phí rất xa — **nhưng nó không qua pass-bar**, và §3 giải thích vì
  sao lift đó không phải bằng chứng nhân quả. Không có đề xuất giao dịch nào từ campaign này.
- **Capacity**: mẫu là coin top-ADV Binance (median ADV30 ~$103M) ⇒ capacity không phải
  ràng buộc; ràng buộc là **không có edge**.

---

## 6. GIỚI HẠN / CAVEAT (khai báo trước, nhắc lại để không bị trích dẫn sai)

1. **Survivorship trên danh sách event** (PREREG-CHECKLIST mục 7): universe HL lấy từ coin
   ĐANG SỐNG trên HL ⇒ coin đã bị HL delist không có trong mẫu ⇒ mọi số hậu-event là
   **TRẦN TRÊN**. Kết quả NULL vì thế còn *mạnh hơn* (bias thiên dương mà vẫn không ra gì).
2. **Pseudo control không match pre-run** (§3) — giới hạn thiết kế lớn nhất. Muốn khử,
   phải là campaign MỚI với control matched theo momentum 30d (không được thêm vào đây).
3. **n = 53, 38 ngày list riêng biệt, 39/53 event nằm trong MỘT band (H36-48@2020)** ⇒
   power thấp và phase-concentration; các con số 2025-2026 (n=3) không đọc được.
4. **Phase-breakdown |Sharpe| ≥ 0.7**: campaign này **không sinh ra chuỗi pnl/Sharpe** nào
   (event-study CAR, không phải sổ XS) ⇒ trigger không kích hoạt. Chiều thời gian được
   phủ bằng split nửa-nửa đã đóng băng + bảng theo năm + phân bố halving band ở §1.
5. **kNEIRO → NEIROUSDT** (Binance còn có NEIROETHUSDT): coin này KHÔNG vào mẫu cuối
   (bị loại bởi rule <60d), nên rủi ro map = 0 trong kết quả.
6. `qv` của panel HL là proxy `v×c` — **không dùng** trong campaign này (ADV tier tính
   trên qvol Binance thật).

---

## 7. ĐỀ XUẤT CHO REGISTRY / GRAVEYARD

**Corpse**: `Venue-add demand curve (HL list coin đã trade trên Binance)` · kill-type **1**
· chết vì: **W2 [0,+5] median −2.30% vs pseudo −1.22% (p=0.079) — không có cú đẩy giá;
perp có cung co giãn nên hiệu ứng index-add không chuyển giao**; W4 clears control nhưng
+1.90% dưới bar và đổi dấu giữa hai nửa · hồi sinh khi: **chỉ bằng campaign MỚI có control
matched theo pre-run 30d** (vì §3 cho thấy mọi so sánh không-matched đều bị nhiễm selection)
· nguồn: `research/second-listing-2026-08/`.

**Fact cần vào ALPHA-INDEX (độc lập với verdict, dùng lại được):**
1. **"HL list thứ đang pump"** — median +27.2% market-adjusted trong 30d trước listing,
   lift +28.5pp vs pseudo, p=0.0000, ổn định qua cả hai nửa/ADV tier/de-cluster.
   ⇒ Mọi campaign tương lai dùng **ngày HL listing làm event hay làm feature** BẮT BUỘC
   coi đây là confound bậc nhất (giống cách coin-age<120d thành filter chuẩn sau listing-drift).
2. **HL là venue ĐẦU TIÊN cho 46% coin của nó** (74/160) — panel HL-native lệch mạnh về
   coin non/HL-first; điều này giải thích một phần "hiệu ứng UNIVERSE" mà hl-native-panel T2
   quan sát được ở mom7 (+0.59/+0.81) và nên được ghi vào PREREG của bất kỳ campaign
   HL-universe nào.

## 8. FILE

`PREREG.txt` (đóng băng) · `listing_study.py` (chạy 1 lần) · `out_run.txt` (stdout đầy đủ +
khối verification) · `results.csv` (schema event-study: window, w_lo, w_hi, scope, n,
median_car, mean_car, p_rand, lift_pp, clears_control) · `events_detail.csv` (CAR từng
event × cửa sổ, cho QA repro).
