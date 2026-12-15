# FINDINGS — moderator-prereg-2026-08 (F1 tier × F2 book-structure × F4 no_spot)

*Alpha Researcher (opus). PREREG đóng băng 2026-08-30 TRƯỚC mọi phép tính pnl
(`PREREG.txt`); descriptive pre-check chạy trước freeze theo đúng yêu cầu của F1
(`out_descriptive.txt`). Harness chạy **MỘT LẦN** (`out_run.txt`, 78 look), không
thêm/bớt look sau khi thấy số. Battery/control: `out_primary_diag.txt`,
`out_null_control.txt`. Kết quả thô: `results.csv` (78 LOOK + 2 CONTROL).*

**Kết quả family: 78 look · 1 G1-PASS (thực chất giả — xem §7.3) · 0 ứng viên ·
2 phát hiện cơ chế thật · 1 ô PARKED(BLOCKED-POWER).**

---

## 0. Harness validation — 6/6 TRÙNG TUYỆT ĐỐI (điều kiện tiên quyết để tin phần còn lại)

Ô đối chứng của chiến dịch (Binance PIT top-50, tercile L/S, EW, hold=5
median-qua-offset) tái hiện **chính xác đến 3 chữ số thập phân** cả 12 con số đã công
bố của H22 và H28 — sai lệch **+0.000** trên cả 6 tín hiệu, cả TRAIN lẫn TEST:

| tín hiệu | TRAIN mine/pub | TEST mine/pub | Δ |
|---|---|---|---|
| mom14 | +0.028 / +0.028 | +0.768 / +0.768 | 0.000 |
| mom7 | −0.172 / −0.172 | +0.592 / +0.592 | 0.000 |
| upfrac20 | +0.131 / +0.131 | +0.919 / +0.919 | 0.000 |
| clv10 | +0.456 / +0.456 | +0.107 / +0.107 | 0.000 |
| ivol20 | +0.001 / +0.001 | +0.802 / +0.802 | 0.000 |
| corr_btc60 | −0.037 / −0.037 | +0.949 / +0.949 | 0.000 |

Kèm 2 kiểm tra cơ học trước khi chạy: (a) tín hiệu ngẫu nhiên → sổ có gross đúng 1.0,
dollar-neutral tới 1e-16, turnover **chỉ** rơi vào ngày refresh theo offset; (b) probe
look-ahead: nếu nạp `ret.shift(-1)` làm tín hiệu thì harness cho gross TEST Sharpe
**+41.8** — tức harness *có* nhìn thấy tương lai khi bị cho ăn tương lai, và đường tiền
thật (signal đến hết t → shift 1 → ăn t+1) không có lỗ đó.

**Panel:** Binance 678 perp × 2 545 ngày (2019-09-08 → 2026-08-26), survivorship-free,
2 chu kỳ halving. members/ngày: top30 = 30.0, top50 = 50.0, mid(31-150) = 97.0 TRAIN /
120.0 TEST. |ret|>3 chỉ có **9** quan sát toàn panel (nên việc không winsorise vô hại).

---

## 1. DESCRIPTIVE PRE-CHECK ĐÃ GIẾT GIẢ THUYẾT "TIER" TRƯỚC KHI CHẠY MỘT DÒNG PNL

F1 đóng băng sẵn hai nhánh. Đo được (`out_descriptive.txt` D1): 30 coin top-ADV của
**HL** nằm ở rank ADV **Binance**:

| cửa sổ | p25 | median | p75 | p95 | ≤30 | 31-50 | 51-150 | >150 |
|---|---|---|---|---|---|---|---|---|
| 2023-05+ | 8 | **19** | 35 | 68 | 69.3% | 19.1% | 11.5% | 0.1% |
| 2024+ | 8 | **19** | 34 | 66 | 70.3% | 19.0% | 10.7% | 0.0% |
| 2025+ | 8 | **18** | 33 | 73 | 71.8% | 17.4% | 10.7% | 0.0% |

→ **Rổ HL top-30 CHÍNH LÀ rổ Binance top-30/50** (89% nằm trong top-50 Binance,
median rank 19). Nó **không phải** một tier thanh khoản thấp hơn. Theo nhánh đã đóng
băng trước, giả thuyết phải đổi tên **trước khi chạy**: "hiệu ứng universe" của M7/M8
**không thể là hiệu ứng TIER**; chỉ còn lại *clientele/venue* (người giao dịch khác,
dòng lệnh khác, funding HL) hoặc *regime 2024*. Đây là kết luận rẻ nhất của cả chiến
dịch và nó đến từ 1 phép đếm rank, không phải từ backtest.

---

## 2. CÂU TRẢ LỜI M7-OOS — NÓI THẲNG

Luật đóng băng (PREREG §8.1): YES ⇔ TRAIN (2021-2023, **chu kỳ trước**) net Sharpe
≥ +0.5 **và** cùng dấu TEST, trên 4 ô đã chỉ định trước (mom14+/upfrac20+, tercile, EW,
hold=5 median-offset, tại T-mid và T-top30).

| ô đã chỉ định trước | TRAIN | TEST | TRAIN ≥ +0.5 | cùng dấu | **LUẬT** |
|---|---|---|---|---|---|
| mom14 + top30 | **+0.696** | +0.331 | ✓ | ✓ | **YES** |
| mom14 + mid | −0.957 | +0.634 | ✗ | ✗ | NO |
| upfrac20 + top30 | −0.068 | +1.320 | ✗ | ✗ | NO |
| upfrac20 + mid | −0.125 | +0.545 | ✗ | ✗ | NO |

### 2.1 M8 (upfrac20) — **NO ở cả hai tier ⇒ RE-LABEL "2024-REGIME BET"** (theo luật)

Bằng chứng đóng đinh, trên panel độc lập phủ 2 chu kỳ (`out_primary_diag.txt`):
per-year của ô top-30: **2021 +0.57 · 2022 −0.97 · 2023 −0.31 | 2024 +1.51 · 2025 +0.82
· 2026 +2.20**. Chính hl-universe-factors đã tự nghi ngờ điều này ("cả 2 panel âm trước
2024"); campaign này xác nhận trên panel thứ ba, dài gấp đôi, survivorship-free.

**Nhưng có một đính chính cơ chế quan trọng, tốt hơn nhãn "2024-only":** phase-breakdown
cho thấy chân TRAIN âm **dồn vào đúng MỘT band** — `H24-36@2020` (giữa 2022 → giữa
2023, đáy gấu): EW −1.31, liqw −1.70. Các band còn lại của **chu kỳ 2020** phần lớn
DƯƠNG (liqw: H00-06 +0.6, H06-18 +0.7, H18-24 +2.0, H36-48 +0.7). Vậy nhãn trung thực
nhất cho M8 không phải "chỉ sống 2024" mà là **"sống ở regime hồi phục/bull, CHẾT trong
gấu sâu kéo dài"** — một cơ chế đọc được (rổ có tỉ lệ ngày-tăng cao nhất là rổ bị bán
tháo trước trong gấu), và là một *kill-trigger* cụ thể hơn cho monitor.

### 2.2 M7 (mom14) — **YES theo đúng câu chữ của luật, nhưng là một YES MỎNG**

Ghi verdict theo luật: **mom14 có chân chu-kỳ-thứ-hai tại Binance top-30** (TRAIN
+0.696 ≥ +0.5, cùng dấu TEST +0.331) ⇒ **UPGRADE NOTE** cho M7. Tôi ghi đúng như luật
bắt, và ngay lập tức ghi kèm 6 điểm khiến nó **không** biện minh cho headline HL +1.21:

1. **Sai địa chỉ cơ chế.** YES nổ ở Binance **top-30** — mà D1 vừa chứng minh top-30
   Binance ≈ top-30 HL. Nên nếu M7 sống được, nó sống ở *tier cao nhất*, không phải nhờ
   tier. "Tier" bị loại khỏi danh sách giải thích của M7.
2. **Độ lớn không cùng hạng.** TEST +0.331 = **1/4** headline HL (+1.21 full / +1.84
   2025+). z so với baseline zero-info của chính tier đó (§6): net +2.2σ, gross +1.7σ —
   dưới trần nhiễu của một sweep 78 look (§6).
3. **Đuôi gánh hết.** crash-strip TEST **−0.977**; và cả chân TRAIN cũng vậy:
   crash-strip TRAIN **−0.514**. Bỏ 20 ngày tốt nhất là cả hai kỳ đều âm ⇒ chữ ký
   **kill-type 3**.
4. **Là momentum trá hình.** corr với mom7-h1 = **+0.49** (sát bar 0.5); resid sau khi
   trung hoà {mom7-h1, mom1-h1} = **+0.14** ⇒ ~90% biến mất ⇒ chữ ký **kill-type 4**.
5. **Hai chu kỳ KHÔNG đồng ý ở cùng phase.** H00-06: @2020 **+1.47** vs @2024 **−1.14**
   (đảo dấu); H18-24: @2020 **+2.14** vs @2024 **−0.51** (đảo dấu); H06-18: +1.10 vs
   +2.26 (đồng ý). **1/3 band khớp dấu.** Một "chân chu kỳ thứ hai" mà ở 2/3 phase
   tương ứng lại đảo dấu thì không phải bằng chứng về cơ chế bền.
6. **Offset dispersion** (luật H28): TRAIN [0.23, 0.77] — 1/5 offset **dưới bar +0.5**;
   TEST [0.22, 1.62] — offset neo-đầu-panel (+1.62) là **may nhất trong 5**, gấp 5×
   median. Đúng lý do tồn tại của luật median-offset.

**Kết luận nói thẳng cho PM:** *câu hỏi "hiệu ứng universe của M7/M8 có phải hiệu ứng
TIER không?" đã có câu trả lời DỨT KHOÁT: **KHÔNG**.* Hai đường độc lập cùng chỉ vào
đó: (a) D1 cho thấy rổ HL top-30 vốn đã là tier cao nhất của Binance; (b) khi thực sự
hạ tier trên Binance, **cả hai tín hiệu đều YẾU ĐI** (§3), tức moderator chạy **ngược**
chiều limits-of-arbitrage. Cái còn sống của M7 là một mẩu momentum ở tier cao, đuôi-gánh
và trùng momentum — không phải cơ chế mà M7 tự nhận. Cái còn sống của M8 là một cược
regime bull/hồi phục.

---

## 3. MODERATOR 1 — TIER: **BÁC BỎ**, và chạy NGƯỢC chiều dự đoán

Ma trận chính (chiều "+", hold=5 median-offset; `z_gr` = độ lệch chuẩn so với phân phối
null zero-info **gross** của đúng tier đó, §6 — dùng gross để loại hoàn toàn nhiễu do
cost drag khác nhau giữa các tier):

| tín hiệu | struct | wt | tier | TRAIN | TEST | gross | z_gr | cost×1.5 | crash-strip | corrM | resid |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mom14 | terc | ew | top30 | +0.696 | +0.331 | +0.441 | +1.7 | +0.276 | −0.977 | +0.49 | +0.14 |
| mom14 | terc | ew | top50 | +0.028 | +0.768 | +0.897 | +2.4 | +0.703 | −0.725 | +0.51 | +0.38 |
| mom14 | terc | ew | mid | −0.957 | +0.634 | +0.834 | +2.1 | +0.535 | −0.693 | +0.48 | +0.37 |
| mom14 | terc | liqw | top30 | +0.989 | +0.251 | +0.347 | +1.3 | +0.204 | −0.908 | +0.46 | −0.15 |
| mom14 | terc | liqw | top50 | +0.764 | +0.254 | +0.366 | +0.8 | +0.198 | −0.932 | +0.39 | −0.19 |
| mom14 | terc | liqw | mid | −0.687 | +0.748 | +0.949 | +2.4 | +0.648 | −0.519 | +0.44 | +0.44 |
| mom14 | lidx | ew | top30 | +0.703 | +0.093 | +0.197 | +0.7 | +0.041 | −1.588 | +0.45 | −0.06 |
| mom14 | lidx | ew | top50 | +0.280 | +0.399 | +0.515 | +1.3 | +0.341 | −1.236 | +0.47 | +0.05 |
| mom14 | lidx | ew | mid | −0.879 | +0.452 | +0.632 | +1.5 | +0.362 | −1.004 | +0.46 | +0.30 |
| **upfrac20** | terc | ew | top30 | −0.068 | **+1.320** | +1.446 | **+5.9** | +1.256 | −0.186 | +0.02 | +0.77 |
| upfrac20 | terc | ew | top50 | +0.131 | +0.919 | +1.070 | +2.9 | +0.844 | −0.521 | +0.10 | +0.60 |
| upfrac20 | terc | ew | mid | −0.125 | +0.545 | +0.798 | +2.0 | +0.419 | −0.674 | +0.26 | +0.18 |
| **upfrac20** | terc | liqw | top30 | −0.034 | **+1.573** | **+1.713** | **+7.0** | +1.502 | **+0.308** | +0.12 | +0.83 |
| upfrac20 | terc | liqw | top50 | −0.153 | +1.394 | +1.542 | +4.3 | +1.320 | +0.039 | +0.12 | +0.64 |
| upfrac20 | terc | liqw | mid | −0.214 | +0.511 | +0.726 | +1.8 | +0.404 | −0.933 | +0.24 | +0.11 |
| upfrac20 | lidx | ew | top30 | +0.031 | +1.137 | +1.249 | +5.1 | +1.081 | −0.461 | −0.06 | +0.46 |
| upfrac20 | lidx | ew | top50 | +0.514 | +0.993 | +1.119 | +3.1 | +0.930 | −0.518 | −0.00 | +0.38 |
| upfrac20 | lidx | ew | mid | +0.197 | +0.297 | +0.527 | +1.2 | +0.184 | −0.988 | +0.26 | −0.04 |

**Gradient theo tier (gross z, top30 → top50 → mid):**

| tín hiệu | top30 | top50 | mid | hình dạng |
|---|---|---|---|---|
| upfrac20 | **+5.9** | +2.9 | +2.0 | **suy giảm mạnh** |
| ivol20 | +2.4 | +2.3 | **−0.5** | **chết hẳn** |
| corr_btc60 | +2.9 | +2.7 | **−0.3** | **chết hẳn** |
| clv10 | +1.0 | +0.5 | +0.1 | tắt dần |
| mom14 | +1.7 | +2.4 | +2.1 | phẳng |
| mom7 | +1.3 | +2.0 | +2.6 | tăng nhẹ |

**4/6 tín hiệu TỆ ĐI hoặc CHẾT ở mid-tier, 1 phẳng, 1 khá lên.** Dự đoán
limits-of-arbitrage (alpha phải TỐT hơn ở tier ít bị arbitrage) **không đúng** trên
panel này, 2 chu kỳ.

Và điểm quyết định: **không ô nào của mid-tier vượt trần nhiễu của một sweep 78 look
(+1.08 gross, §6) một cách có ý nghĩa.** Xếp hạng gross TEST ở mid: mom7 terc/liqw
**+1.083** (đúng BẰNG trần, TRAIN **−0.906**) · mom7 terc/EW +1.019 · mom14 terc/liqw
+0.949 · mom14 terc/EW +0.834 · upfrac20 terc/EW +0.798. Ô cao nhất vừa nằm y hệt trần
nhiễu vừa có TRAIN âm gần −1 ở chu kỳ trước ⇒ không có ứng viên nào ở mid-tier.

Hai điểm phụ đáng ghi:
- **Chi phí ở tier thấp là kẻ giết thầm lặng, đo được:** cost drag zero-info (Sharpe
  units) = **+0.215** ở top30, +0.280 ở top50, **+0.496** ở mid — gấp **2.3×**. Và 6.5bps
  ở ADV median **$42M** (mid) so với **$332M** (top30) chắc chắn là lạc quan ⇒ con số
  mid-tier thật còn tệ hơn bảng trên.
- **Hou-Xue-Zhang: bác bỏ theo chiều NGƯỢC LẠI.** Liquidity-weighting **cải thiện**
  upfrac20 ở tier cao (top30 +1.320 → **+1.573**; top50 +0.919 → **+1.394**) và đẩy
  crash-strip từ âm sang **dương** (+0.308 / +0.039). Vậy nó **không** phải artifact
  equal-weight/microcap — nó mạnh nhất đúng ở những tên TO nhất. (Cùng lúc, liqw làm
  mom14 **tệ đi** ở top30/top50 ⇒ hai tín hiệu không cùng một câu chuyện.)

---

## 4. MODERATOR 2 — BOOK STRUCTURE (long-tercile vs SHORT-EW-INDEX): **BÁC BỎ**, và tiền đề bị chứng minh là SAI

| tín hiệu (dir +, EW) | tier | terc TEST | lidx TEST | terc gross | lidx gross | terc crash | lidx crash | terc turn | lidx turn |
|---|---|---|---|---|---|---|---|---|---|
| mom14 | top30 | +0.331 | +0.093 | +0.441 | +0.197 | −0.977 | −1.588 | 60.5 | 48.0 |
| mom14 | top50 | +0.768 | +0.399 | +0.897 | +0.515 | −0.725 | −1.236 | 60.9 | 46.4 |
| mom14 | mid | +0.634 | +0.452 | +0.834 | +0.632 | −0.693 | −1.004 | 62.9 | 49.1 |
| upfrac20 | top30 | +1.320 | +1.137 | +1.446 | +1.249 | −0.186 | −0.461 | 63.2 | 50.6 |
| upfrac20 | top50 | +0.919 | +0.993 | +1.070 | +1.119 | −0.521 | −0.518 | 61.8 | 48.7 |
| upfrac20 | mid | +0.545 | +0.297 | +0.798 | +0.527 | −0.674 | −0.988 | 64.0 | 51.6 |

- Đổi chân short cá biệt → short INDEX: **net tệ hơn 5/6**, **gross tệ hơn 5/6** (nên
  đây là mất TÍN HIỆU, không phải hiệu ứng phí — dù turnover giảm ~22%).
- **Tiền đề của F2 sai:** giả thuyết nói bỏ chân short cá biệt sẽ bỏ được đuôi phải
  (squeeze). Thực đo: **crash-strip TỆ HƠN 5/6** ô — sổ lidx phụ thuộc đuôi *nhiều hơn*.
  Rủi ro đuôi của mấy sổ này không nằm ở squeeze tên riêng lẻ.
- Nguyên nhân cơ học: chiều "−" đều mạnh (vd upfrac20 "−" top30 = −1.320), tức **tercile
  đáy thật sự kém hiệu suất** — chân short cá biệt là chân MANG THÔNG TIN. Thay nó bằng
  index là vứt tín hiệu đi.
- **Phạm vi:** kết luận này áp cho sổ XS tercile trên rổ top-30/50/mid. Nó **không** hồi
  sinh listing-drift-SHORT (rổ coin non, hồ sơ đuôi hoàn toàn khác) — corpse đó vẫn nguyên.

---

## 5. MODERATOR 3 — no_spot: **lift THẬT có control, nhưng BLOCKED-POWER ⇒ PARKED**

| ô (mid tier, terc, EW, dir +) | TRAIN | TEST | gross | cost×1.5 | crash | turn |
|---|---|---|---|---|---|---|
| mom14 · **no_spot** | **n/a** | **+1.032** | +1.114 | +0.991 | −0.368 | 54.0 |
| mom14 · has_spot | −0.939 | −0.096 | +0.146 | −0.217 | −1.468 | 64.3 |
| mom14 · **control breadth-matched** | n/a | **−0.172** | — | — | — | — |
| | | **LIFT +1.204** | | | | |
| upfrac20 · **no_spot** | **n/a** | **+0.842** | +0.930 | +0.798 | −0.605 | 54.0 |
| upfrac20 · has_spot | −0.091 | +0.117 | +0.370 | −0.009 | −1.111 | 64.0 |
| upfrac20 · **control breadth-matched** | n/a | **−0.247** | — | — | — | — |
| | | **LIFT +1.089** | | | | |

Control (bắt buộc theo PREREG-CHECKLIST luật 6): 20 lần rút ngẫu nhiên từ has_spot với
**đúng số tên mỗi ngày** như no_spot, seed 20260830, lấy median. Vậy lift **không** phải
hiệu ứng breadth. Toàn bộ phần dương của mid-tier (+0.634 / +0.545) đến từ nhóm no_spot;
nhóm has_spot ≈ 0.

**Nhưng bốn blocker khiến đây KHÔNG phải một phát hiện có thể dùng:**
1. **KHÔNG CÓ CHÂN TRAIN.** no_spot chỉ có **3.3 tên/ngày** trong TRAIN, và chỉ **36.5%**
   số ngày đạt ≥9 tên ⇒ TRAIN = n/a. Theo cấu tạo, ô này **không thể** qua sign(TRAIN)
   ==sign(TEST) và **không thể** phân biệt với chính cược regime-2024 của §2.
2. **Bản thân nhóm là hiện tượng 2024:** 3.3 → **20.5** tên/ngày. Đây là dịch chuyển
   thành phần rổ, không phải một subset ổn định được đo qua 2 chu kỳ.
3. **Confound tuổi coin — chưa gỡ được** (đúng thứ frontier-survey bắt buộc double-sort):
   no_spot ở mid-tier **trẻ hơn 3×** — tuổi median TEST **231 ngày** vs has_spot **694
   ngày**; tỉ lệ coin <120 ngày **19.0%** vs **7.3%**. ADV thì tương đương ($34.7M vs
   $43.8M — đúng thiết kế vì cùng tier). Nên lift này **chưa tách được khỏi hiệu ứng
   tuổi coin**, một cơ chế đã sống trong lab (listing-drift).
4. **Trong TEST cũng chỉ một band gánh:** mom14+ no_spot theo halving:
   H18-24@2024 **+3.2**, H06-18@2024 +0.9, còn **H24-36@2024 −0.4** (band ĐANG chạy).
   crash-strip vẫn âm (−0.37 / −0.61).

Cờ pháp lý: PREREG đã tự dự đoán failure mode #6 "breadth mỏng ⇒ NULL là BLOCKED-POWER,
không phải bằng chứng vắng mặt". Ở đây kết quả *dương* nhưng cùng một giới hạn: nó là
**BLOCKED-POWER theo chiều ngược**.

---

## 6. CONTROL PHÂN PHỐI NULL — công cụ đọc cho một sweep 78 look
*(thêm SAU khi freeze và SAU khi chạy TEST; là CONTROL, không phải look; không thể cứu
hay giết ô nào — chỉ để biết thước đo. `null_control.py` / `out_null_control.txt`)*

30 tín hiệu **zero-information** mỗi tier, qua đúng sổ đó (terc/EW/hold5/median-offset/6.5bps):

| tier | TRAIN net (mean ± sd) | TEST net (mean ± sd) | TEST gross (mean ± sd) | cost drag (Sharpe) | trần nhiễu 78 look (gross) |
|---|---|---|---|---|---|
| top30 | −0.339 ± 0.314 | −0.187 ± 0.240 | +0.028 ± 0.241 | +0.215 | ~+0.70 |
| top50 | −0.429 ± 0.254 | −0.181 ± 0.338 | +0.099 ± 0.333 | +0.280 | ~+0.97 |
| mid | −0.485 ± 0.329 | −0.425 ± 0.373 | +0.070 ± 0.372 | **+0.496** | ~**+1.08** |

Ba hệ quả cần nhớ (dùng được cho MỌI campaign sau):
1. **Baseline zero-info trên sổ này là ÂM, không phải 0** (−0.18 tới −0.43 tuỳ tier), vì
   phí. Đọc "TEST +0.5" như "hơn 0 nửa đơn vị" là đọc sai.
2. **Sai số Sharpe ~0.24-0.37 ở TEST và 0.25-0.33 ở TRAIN.** Rất nhiều "khác biệt" của
   lab nằm gọn trong dải này.
3. **Trần nhiễu multiplicity:** với 78 look thuần nhiễu, kỳ vọng max |gross Sharpe| ≈
   √(2·ln 78) ≈ 2.95 sd ≈ **+0.70 (top30) / +0.97 (top50) / +1.08 (mid)**. (78 look ở
   đây tương quan mạnh nên n hiệu dụng nhỏ hơn ⇒ trần thật còn thấp hơn ⇒ con số này là
   phía **bảo thủ**, tức khó tuyên "hit" hơn.) **Chỉ upfrac20 ở top-30/top-50 vượt trần
   này. Không có gì ở mid-tier vượt.**

---

## 7. BẢNG TÍN HIỆU PHỤ + VERDICT

### 7.1 Secondary (chiều +, tercile, EW, hold=5 median-offset)

| tín hiệu | top30 TRAIN/TEST (gross, z) | top50 TRAIN/TEST (gross, z) | mid TRAIN/TEST (gross, z) | đọc |
|---|---|---|---|---|
| mom7 | +0.44 / +0.20 (+0.35, 1.3) | −0.17 / +0.59 (+0.76, 2.0) | −0.99 / +0.74 (+1.02, 2.6) | tier-gradient DƯƠNG duy nhất; TRAIN mid **−0.99** ⇒ sign-inconsistent; corrM +0.61 = chính nó |
| clv10 | +0.77 / +0.12 (+0.26, 1.0) | +0.46 / +0.11 (+0.26, 0.5) | −0.65 / −0.18 (+0.10, 0.1) | tier **không cứu** clv10; monitor M1 không được trợ giúp gì |
| ivol20 | +0.27 / +0.56 (+0.61, 2.4) | +0.00 / +0.80 (+0.85, 2.3) | −0.26 / −0.24 (−0.13, −0.5) | sống ở tier cao, **chết sạch** ở mid; turnover thấp (29-34/yr) |
| corr_btc60 | −0.07 / +0.70 (+0.73, 2.9) | −0.04 / +0.95 (+0.99, 2.7) | +0.43 / −0.11 (−0.04, −0.3) | như trên; TRAIN ≈ 0 cả hai tier cao ⇒ lại là chữ ký 2024 |

Bốn tín hiệu phụ **không** đổi số phận nhờ moderator nào. Với liq-weighting ở mid
(BLOCK D) cũng vậy: tốt nhất là mom7 +0.860 (TRAIN −0.906).

### 7.2 Đếm

78 look · **5 look có TEST ≥ 1.0** (đều là upfrac20 tier cao, + 1 ô no_spot) ·
**1 "G1 PASS"** · **9 look có TRAIN ≥ +0.5** · DSR ô tốt nhất (upfrac20+ top30
terc/liqw, TEST +1.573): **0.287** (n_trials=78) / **0.097** (n=390 sweep-wide) ⇒
**G3 FAIL** rõ ràng.

### 7.3 ⚠️ "G1 PASS" duy nhất là một PASS GIẢ — và nó lộ một lỗ hổng của chính gate G1

Ô duy nhất pass: `upfrac20 + top30 lidx EW` — TRAIN **+0.031**, TEST +1.137,
corrM −0.058, beta −0.00. Nó pass **chỉ vì** TRAIN tình cờ dương 0.031. Ô anh em của nó
(`upfrac20 + top30 terc EW`, TRAIN **−0.068**, TEST **+1.320** — mạnh hơn) **FAIL** cùng
gate. Hai ô cách nhau 0.099 điểm Sharpe TRAIN, trong khi sd nhiễu của TRAIN là **0.31**.

⇒ **Kiến nghị phương pháp cho PM (không phải kết quả nghiên cứu):** điều kiện
`sign(TRAIN)==sign(TEST)` của G1 **thoái hoá khi TRAIN ≈ 0**; nó biến một dao động
±0.1 (bằng 1/3 sd nhiễu) thành PASS/KILL. Đề nghị bổ sung một dải chết, ví dụ
`|TRAIN| ≥ 0.3` mới được tính là "có dấu", dưới ngưỡng đó ghi `TRAIN-INCONCLUSIVE`
thay vì PASS/KILL. Nếu PM đồng ý, đây là sửa gate cho tương lai — **không** áp ngược lại
để đổi verdict nào của campaign này (ô đó dù sao cũng chết ở G3, DSR 0.287).

### 7.4 VERDICT (từ vựng ARCHITECTURE §E)

| đối tượng | verdict | kill-type | lý do một dòng |
|---|---|---|---|
| **H-A: TIER là moderator** | **KILL** | **1 + 2** | 4/6 tín hiệu tệ đi/chết ở mid; gross tốt nhất ở mid (mom7 liqw **+1.083**) đúng **BẰNG trần nhiễu 78-look (+1.08)** và TRAIN của nó −0.906; cost drag mid gấp 2.3× và 6.5bps ở ADV $42M là lạc quan |
| **H-B: book long−short-INDEX (F2)** | **KILL** | **1** | gross tệ hơn 5/6 (mất tín hiệu, không phải phí); tiền đề "bỏ đuôi phải" SAI — crash-strip tệ hơn 5/6 |
| **M7 mom14 (câu hỏi OOS)** | **UPGRADE-NOTE theo luật, nhưng đọc = tail+momentum** | (3+4 signature) | YES chỉ ở top-30 (= tier cao nhất, không phải cơ chế tier); TEST +0.33; crash-strip −0.98 TEST và −0.51 TRAIN; resid +0.14; 2/3 band halving đảo dấu giữa 2 chu kỳ |
| **M8 upfrac20 (câu hỏi OOS)** | **RE-LABEL: "regime bull/hồi phục, chết trong gấu sâu"** | — | NO ở cả 2 tier; per-year 2022 −0.97 / 2023 −0.31; chân âm dồn vào band H24-36@2020 |
| **F4 no_spot** | **PARKED (BLOCKED-POWER)** | — | lift +1.20/+1.09 có control thật, nhưng 0 chân TRAIN (3.3 tên/ngày), nhóm chỉ tồn tại từ 2024, và confound tuổi coin 3× chưa gỡ |
| mom7 / clv10 / ivol20 / corr_btc60 ở mọi tier | **KILL** | **1** | 0/34 look (block C+D+F) qua G1; ở tier cao thì TRAIN ≈ 0 (chữ ký 2024), ở mid thì không ô nào vượt trần nhiễu có ý nghĩa |
| Hou-Xue-Zhang "EW artifact" cho upfrac20 | **BÁC BỎ (ngược chiều)** | — | liq-weight làm TỐT HƠN (+1.32→+1.57 top30) và đưa crash-strip lên dương |

---

## 8. DECLARED DEVIATIONS (không có cái nào bị hấp thụ im lặng)

1. **`lidx` chuẩn hoá gross về 1.0.** Sổ long-tercile trừ short-index tự nhiên có
   gross = 1 − nL/nM ≈ 0.67 (chân long nằm trong cả hai vế nên triệt tiêu một phần).
   PREREG §6 nói rõ "cả hai cấu trúc gross 1.0" nên tôi chia mỗi ngày cho Σ|w|. Đây là
   **thuần tỉ lệ**: dollar-neutral giữ nguyên, **Sharpe không đổi**, chỉ làm ann/turnover
   so sánh được giữa hai cấu trúc. Lỗi này do smoke-test cơ học bắt được **trước** khi
   chạy TEST.
2. **`primary_diag.py` chạy phase/per-year cho cả 4 ô đã chỉ định trước**, kể cả 2 ô có
   |TEST| < 0.7 (ngưỡng battery đóng băng). Là **superset** của luật, trên các ô đã cố
   định trước khi thấy số ⇒ không thể thiên vị. Lý do: verdict M7 xoay quanh đúng ô có
   TEST +0.33, để nó không có phase-breakdown thì báo cáo mù.
3. **`null_control.py` thêm SAU freeze và SAU khi chạy TEST.** Là CONTROL (30 tín hiệu
   ngẫu nhiên), không phải look, không đổi verdict nào; nó chỉ cung cấp thước đo nhiễu.
   Ghi rõ ở đây để QA đánh giá đúng bản chất.
4. **BLOCK E dùng mkt và mom7-h1 của TOÀN mid-tier** làm benchmark cho beta/corr (không
   phải của từng subset) — để hai vế no_spot/has_spot so sánh được với nhau.
5. **Không winsorise |ret|<3** (higher-moments có; alpha_lib không). Toàn panel chỉ 9
   quan sát vượt ngưỡng ⇒ vô hại, nhưng khai báo.
6. **Sổ price-only, KHÔNG funding** (PREREG §4) trong khi sổ HL của M7/M8 là
   funding-aware. Hướng lệch đã khai trước: rổ HL bị LONG trả funding +11.6%/năm, nên
   con số HL không được funding ưu ái ⇒ so sánh này không thiên vị Binance.
7. **Không áp bộ lọc tuổi coin H23** (sẽ làm đổi chính universe đang được test) — và đó
   chính là lý do §5 không gỡ được confound tuổi.

---

## 9. ĐỀ NGHỊ CHO PM (adjudicate)

1. **Cập nhật FORWARD-MONITORS M7:** thêm dòng "OOS Binance 2 chu kỳ (moderator-prereg
   2026-08-30): universe-effect **KHÔNG phải tier-effect** (HL top-30 = Binance rank
   median 19); mom14 top-30 Binance TRAIN +0.70 / TEST +0.33 = qua luật YES nhưng
   crash-strip −0.98/−0.51, resid +0.14, 2/3 band halving đảo dấu giữa 2 chu kỳ. Chỉ
   còn cơ chế **clientele/venue** hoặc regime."
2. **Cập nhật M8:** đổi nhãn từ "nghi bet 2024-regime" sang **"regime bull/hồi phục;
   kill-trigger cụ thể = gấu sâu kéo dài (tiền lệ H24-36@2020: −1.3 EW / −1.7 liqw)"**.
   Thêm ghi chú tích cực: **không** phải EW/microcap artifact — liquidity-weighted còn
   mạnh hơn (+1.57 top30) và crash-strip dương (+0.31).
3. **GRAVEYARD 2 dòng mới:** "Liquidity-tier như moderator phổ quát (F1)" kill-type 1+2;
   "Book long−short-INDEX thay tercile (F2)" kill-type 1 (tiền đề đuôi phải bị bác bỏ).
   Cả hai đều là *đóng hướng*, tiết kiệm budget cho quý sau.
4. **F4 no_spot → giữ PARKED với trigger rõ:** chỉ mở lại khi có (a) panel cho phép nhóm
   no_spot có ≥9 tên/ngày trong một cửa sổ TRƯỚC 2024 (nghĩa là cần venue/nguồn khác),
   **và** (b) double-sort **tuổi coin** (đây là confound số 1, chưa gỡ). Không mở lại
   bằng cách hạ ngưỡng breadth.
5. **Cân nhắc sửa G1** theo §7.3 (dải chết |TRAIN| ≥ 0.3 → `TRAIN-INCONCLUSIVE`).
6. **Nhận thước đo nhiễu của §6 làm tài sản chung** — nó nên được trích trong mọi
   FINDINGS sau này: baseline zero-info ÂM, sd 0.24-0.37, trần nhiễu multiplicity theo
   số look. Rất nhiều tranh luận "0.5 có phải alpha không" biến mất khi có bảng này.

## 10. ĐIỀU TÔI KHÔNG CHẮC (để QA soi)

- **z-score dùng null từ tín hiệu i.i.d.**, turnover của chúng (~101/yr) cao hơn tín hiệu
  thật (60-85/yr) ⇒ cost drag của null lớn hơn ⇒ **z tính trên NET là ưu ái tín hiệu
  thật**. Tôi đã dùng **z trên GROSS** cho mọi kết luận vì lý do đó; z-net chỉ để tham
  khảo. QA nên kiểm lại lựa chọn này.
- **30 draw cho null** ⇒ sd của chính sd ~13%. Đủ để đọc thứ hạng, chưa đủ để làm p-value.
- **Trần nhiễu √(2 ln n)** là xấp xỉ cho n look **độc lập**; 78 look ở đây tương quan
  mạnh (mirror + tier chồng nhau). Tôi lập luận rằng điều đó làm trần thật THẤP hơn (bảo
  thủ), nhưng chưa đo n hiệu dụng.
- **mom14 "YES"** phụ thuộc median-qua-5-offset của TRAIN (+0.696) trong khi 1/5 offset
  chỉ +0.23. Luật H28 nói median là chuẩn; tôi theo luật, nhưng nếu PM muốn một bar chặt
  hơn ("mọi offset ≥ +0.5") thì YES này đổ.
- **Flag no_spot là tĩnh** (exchangeInfo hôm nay), không PIT. Chiều lệch đã đo (tập
  no_spot của exchangeInfo là tập con chặt của spot_first) và nó đẩy hai nhóm **lại gần
  nhau** ⇒ chống lại việc tìm ra hiệu ứng, nên lift +1.2 không do lỗi này. Nhưng bản
  PIT (dùng ngày spot-list trong `spot_first.json`) chưa chạy.
