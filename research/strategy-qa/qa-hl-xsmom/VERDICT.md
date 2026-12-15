# VERDICT — G4 QA: blind repro hl-xsmom (M7) + offset-debt hl-universe-factors (M8)

*S4 QA / Statistician (opus), 2026-08-30. Adversarial, blind Phase A. Không nói chuyện
với researcher trước khi ra số. Mọi số trong file này tái lập được bằng 4 script cùng thư mục.*

---

## TÓM TẮT ĐIỀU HÀNH

| | Kết luận |
|---|---|
| **Task 1 — repro M7** | **REPRODUCED-WITH-NOTES.** 40/40 ô của 8 look khớp **BIT-EXACT** (max \|Δ\| = 0.000). Crash-strip **+0.068 tái lập chính xác**. 2 phân kỳ nhỏ ở battery, đã truy ra root-cause hoàn toàn, không đổi verdict nào. |
| **Task 2 — offset-debt M8** | **TAG KHÔNG SỐNG SÓT Ở MEDIAN OFFSET.** Điều kiện (b) crash-strip: offset-0 **+0.583 PASS** → median 5 offset **−0.446 FAIL** (âm ở 4/5 offset). (a)(c)(d)(e) sống. Battery 5/5 → **4/5**. |
| **Phát hiện xuyên suốt (mới, QA tự tìm)** | **M7 mắc ĐÚNG cùng bệnh mà M8 tự thú ở §A5.** M7 crash-strip theo offset = [+0.068, −0.067, −0.014, −0.383, −0.283], median **−0.067**. Điều kiện (b) của M7 cũng chỉ pass ở offset 0. |
| **Sổ thực sự giao dịch được (tranche 1/5 mỗi ngày, không có tự do lịch)** | M7 crash-strip **−0.051** · M8 crash-strip **−0.197** → **cả hai monitor đều FAIL điều kiện (b) ở implementation duy nhất không có tự do offset.** |

**Khuyến nghị PM:** giữ cả M7 và M8 ở FORWARD-WATCH (trần đã đúng), nhưng **hạ con số nền
trích dẫn** và **đổi tiêu chí promote**: bắt buộc median-offset (hoặc tranche-book) cho
TẤT CẢ điều kiện, không riêng (a); và thêm kill-trigger "crash-strip forward < 0" phải đo
trên tranche-book. Chi tiết §5.

---

# TASK 1 — BLIND REPRO hl-xsmom (M7)

## 1.1 Quy trình (bằng chứng tính độc lập)

Phase A đọc **chỉ**: `research/hl-xsmom-2026-08/PREREG.txt`, `research/alpha-lab/alpha_lib.py`,
`research/alpha-lab/ARCHITECTURE.md` §D, `research/hl-native-panel-2026-08/fetch_panel.py`,
`hlbot/data/funding.py`. **KHÔNG** đọc `harness.py` / `results.csv` / `FINDINGS.md`.
PREREG nói "tái dùng book_returns funding-aware của H08" — H08 **không** nằm trong danh sách
được phép nên tôi **tự cài funding-accrual từ đầu** (đây là điểm test mạnh nhất của repro:
phần dễ sai nhất được viết độc lập hoàn toàn).

Viết `qa_harness.py` → chạy MỘT LẦN → `qa_results.csv` + `qa_robustness.csv` +
`qa_out_run.txt`. Sau đó `qa_diag.py` (diagnostics, vẫn blind). Rồi mới mở code của họ
(`qa_phaseb.py`).

## 1.2 Mọi lựa chọn khi PREREG mơ hồ (khai báo đầy đủ)

| # | Chỗ mơ hồ trong PREREG | Tôi chọn | Ảnh hưởng thực tế |
|---|---|---|---|
| AMBIG-1 | Panel filter: `alpha_lib.load_panel` lọc `vol>0 AND trades>0`; JSON của HL **không có cột trades** | lọc `v>0`, đòi ≥60 dòng | **Vô hiệu** — panel HL đã được lọc n>0 lúc fetch; họ không lọc gì và ra **cùng số** |
| AMBIG-2 | "funding accrual daily" — SUM hay MEAN các mẫu trong ngày? | **SUM** (2023-05..06 HL trả 8h/lần → 3 mẫu/ngày với rate lớn gấp ~50×; từ 2023-07 hourly → 24 mẫu). SUM là accrual đúng | Quyết định; họ cũng dùng SUM → khớp |
| AMBIG-3 | "full" = từ đầu panel (2023-02-26) hay từ coverage funding (2023-05)? | **2023-05-01** (PREREG: "Split … theo coverage funding") | nhỏ: 2023-02 start cho full **+1.184** vs +1.205 |
| AMBIG-4 | Funding của ngày nào gắn với position nào? | pos_t (lập cuối t−1) giữ suốt ngày t, ăn ret_t, trả funding stamp ngày t | nhỏ: shift −1/0/+1 → full = +1.213 / **+1.205** / +1.188 |
| AMBIG-5 | Số look: header ghi 14, danh sách liệt kê 8 | dùng 8 look thực; DSR tham chiếu n_trials theo dòng đã ghi | chỉ ảnh hưởng DSR (đã là "tham khảo") |
| AMBIG-6 | "(e) loại coin tuổi <120d": loại **trước** khi rank ADV (rổ tự bù về 30) hay **sau** (rổ co lại)? | tôi chọn **sau** (co lại, 25.1 coin/ngày) | **ĐÂY LÀ 1 TRONG 2 PHÂN KỲ** — xem §1.4 |
| AMBIG-7 | Coin/ngày thiếu funding | → 0.0 (đúng ngữ nghĩa `SeriesFundingProvider`) | vô hiệu: chỉ 0.33% member-day thiếu |
| AMBIG-8 | "crash-strip" = drop hay zero-out top-20 ngày? | **drop** | vô hiệu: drop +0.068, zero-out +0.068 |
| AMBIG-9 | (b)(c)(d)(e) đo trên FULL hay trên nửa sau? | báo cáo cả hai; adjudicate theo FULL | không đổi kết luận nào |
| AMBIG-10 | "coin HL-only" xác định thế nào? | map k-prefix của HL sang 1000×/1000000× của Binance | **PHÂN KỲ 2** — xem §1.5 |

⚠️ **Cảnh báo AMBIG-6 (cạm bẫy thật, cả hai chúng tôi đều né được):** `alpha_lib.build_base`
có tham số `max_age_days` làm `member &= age <= max_age_days` — tức **GIỮ coin TRẺ**, ngược
hoàn toàn với "loại coin <120d". Nếu ai đó gọi `build_base(..., max_age_days=120)` cho điều
kiện (e) thì sẽ chạy đúng phép thử ngược (tôi đo thử: **full +0.428**, chỉ 3.3 coin/ngày).
Họ tự viết `build_base` riêng, tôi viết `min_age`; **cả hai đều đúng hướng**. Nhưng đây là
mìn để lại trong `alpha_lib` cho campaign sau — đề nghị đổi tên tham số thành `keep_max_age_days`.

## 1.3 BẢNG KHỚP — 8 look × 5 metric = 40 ô

| look | full | A (2023-05..2024-12) | B (2025+) | ann_full | turn/yr |
|---|---|---|---|---|---|
| L1_mom7_h1 **+** | 0.457 / 0.457 ✅ | 0.486 / 0.486 ✅ | 0.425 / 0.425 ✅ | 0.0821 ✅ | 182.6 ✅ |
| L1_mom7_h1 **−** | −1.432 ✅ | −1.580 ✅ | −1.271 ✅ | −0.3049 ✅ | 180.9 ✅ |
| **L2_mom14_h5 +** | **1.205 / 1.205 ✅** | **0.613 ✅** | **1.843 ✅** | **0.2884 ✅** | **58.1 ✅** |
| L2_mom14_h5 − | −1.662 ✅ | −1.221 ✅ | −2.126 ✅ | −0.3459 ✅ | 57.4 ✅ |
| L3_mom30_h5 + | 0.258 ✅ | 0.241 ✅ | 0.275 ✅ | 0.0338 ✅ | 41.0 ✅ |
| L3_mom30_h5 − | −0.580 ✅ | −0.539 ✅ | −0.623 ✅ | −0.1600 ✅ | 41.2 ✅ |
| L4_mom7_h5 + | 0.484 ✅ | 0.295 ✅ | 0.707 ✅ | 0.0879 ✅ | 81.3 ✅ |
| L4_mom7_h5 − | −0.879 ✅ | −0.830 ✅ | −0.940 ✅ | −0.2051 ✅ | 80.3 ✅ |

**40/40 = MATCH; max \|Δ\| trên toàn bảng = 0.0000** (khớp tới chữ số cuối được lưu).
Best-look selection cũng khớp: cả hai độc lập chọn L2_mom14_h5 "+" theo argmax full.

### Battery

| điều kiện | họ | tôi (blind) | Δ | tag |
|---|---|---|---|---|
| (b) crash_strip_top20 | **+0.068** | **+0.068** | 0.000 | **MATCH — con số +0.07 TÁI LẬP CHÍNH XÁC** |
| (c) cost ×1.5 | +1.124 | +1.124 | 0.000 | MATCH |
| (c) delay +1d | +0.874 | +0.874 | 0.000 | MATCH |
| (d) univ top-20 | +0.914 | +0.914 | 0.000 | MATCH |
| (d) univ top-50 | +1.053 | +1.053 | 0.000 | MATCH |
| (e) excl age<120d | +1.031 (B +1.63) | +0.988 (B +1.417) | 0.043 / **0.21** | **MATCH trên full, MISMATCH trên B** → §1.4 |
| (e') excl HL-only | +1.202 (9 coin) | +1.178 (4 coin) | 0.024 | MATCH (nhưng nhãn sai) → §1.5 |
| DSR n=283 | 0.001 | 0.00065 → 0.001 | 0.000 | MATCH |
| offset median (h5) | +1.034, range [+0.69,+1.20] | +1.034, range [+0.691,+1.205] | 0.000 | MATCH |

## 1.4 PHÂN KỲ 1 — điều kiện (e), TRUY RA GỐC HOÀN TOÀN

Không phải bug ở bên nào. Hai cách đọc hợp lệ của "loại coin tuổi <120d":

| cách đọc | full | A | B | member/ngày |
|---|---|---|---|---|
| loại **TRƯỚC** khi rank ADV → rổ **tự bù** lại đủ 30 (họ) | **+1.031** | +0.457 | **+1.626** | 27.0 |
| loại **SAU** khi rank → rổ **co** còn ~25 (tôi) | **+0.988** | +0.593 | **+1.417** | 25.1 |

`qa_phaseb.py` cài lại cách đọc của họ và ra **+1.031 / B +1.626** — **khớp chính xác**
con số `+1.031 (B: +1.63)` trong `results.csv`. Phân kỳ **100% giải thích được**.

Ai đúng hơn? **Cách của họ đúng hơn** (giữ N cố định → điều kiện (e) không lẫn hiệu ứng
"rổ nhỏ hơn"). Verdict (e) không đổi ở cả hai cách đọc: 1.205 → 1.03/0.99 là **giảm ~15-18%,
không phải sụp** → PREREG kết luận "KHÔNG phải listing-drift mặc áo momentum" **đứng vững**.

⚠️ Nhưng: `min_age` **không đơn điệu** — 60d: +1.205 · 90d: **+0.834** · 120d: +0.988 ·
180d: **+1.315** · 240d: +1.034 · 365d: +1.040. Ngưỡng 120 không có gì đặc biệt; dao động
±0.24 quanh nó là **nhiễu**, không phải cấu trúc. Đừng đọc "+1.03" như một khẳng định mạnh.

## 1.5 PHÂN KỲ 2 — điều kiện (e'), lỗi NHÃN (không đổi kết luận)

`harness.py:70-72` map tên Binance bằng `basename.replace("USDT","")`, nên `1000PEPEUSDT`
→ `1000PEPE`, không bao giờ khớp `kPEPE` của HL. Hệ quả: 5/9 coin bị gán nhãn "HL-only"
**thực ra CÓ trên Binance**:

- họ gọi HL-only (9): APEX, MNT, PURR, **kBONK, kFLOKI, kLUNC, kNEIRO, kPEPE, kSHIB**
- kiểm chứng: `1000BONKUSDT`, `1000FLOKIUSDT`, `1000LUNCUSDT`, `1000PEPEUSDT`, `1000SHIBUSDT`
  **đều có** trong panel Binance; `NEIROUSDT` có (HL dùng kNEIRO = 1000×) → **HL-only thật ≈ 3-4 coin**
- HL-only thật (tôi): APEX, MNT, PURR (+kNEIRO nếu tính theo multiplier)

**Không đổi kết luận, thậm chí có lợi cho họ:** họ vô tình chạy một phép thử MẠNH HƠN
(bỏ luôn cả nhóm meme k-prefix) và kết quả vẫn **+1.202**. Với mapping của tôi: **+1.205**
(loại trước rank) / +1.178 (loại sau rank). Kết luận "hiệu ứng nằm ở CẤU TRÚC RỔ, không ở
coin HL-exclusive" **được củng cố**, chỉ là câu "9 coin HL-only" trong FINDINGS **sai nhãn**
→ đề nghị sửa thành "3-4 coin HL-exclusive + 5 coin meme k-prefix".

## 1.6 KIỂM CHỨNG RIÊNG THEO YÊU CẦU

### (i) Dấu và độ lớn funding trong sổ — ĐÚNG

- **Dấu:** `fund = −(pos × f)`. Rate dương = long trả (chuẩn HL). Đối chiếu với engine thật
  của repo `hlbot/brokers/sim.py:387` `funding_paid += pos.side.sign * rate * notional * hours`
  và `equity()` **trừ** `funding_paid` → đóng góp pnl = `−side×rate×notional`. **Cùng convention.** ✅
- **Độ lớn:** fund_cum (họ, L2+) = **−0.0947** trên FULL; tôi = mean×365 **−0.0284**/năm ×
  (1218/365 năm) = **−0.0948**. Khớp tới chữ số thứ 4. ✅
- **Cơ chế đúng như FINDINGS mô tả** ("long leg trả, short leg thu bù một phần"): tôi đo
  rate trung bình chân **long (winners) = +13.11%/năm** (longs **trả**), chân **short
  (losers) = +5.64%/năm** (sổ **thu**) → net kỳ vọng −0.5×(13.11−5.64) = **−3.73%/năm**
  vs thực đo −2.84%/năm (chênh do trọng số/membership). Cùng dấu, cùng cỡ. ✅
- **Ghi chú NGƯỢC VỚI PREREG (họ đã thừa nhận, tôi xác nhận):** PREREG kỳ vọng
  "rổ meme funding cực đoan, **short leg thu funding đáng kể**" — hàm ý funding sẽ **giúp**.
  Thực tế funding là **KHOẢN LỖ** −2.84%/năm; tắt funding thì Sharpe **TĂNG** 1.205 → **1.323**.
  Momentum long đúng chân đắt nhất. Đây là điểm **cộng cho tính trung thực** của campaign
  (họ đã tự trả giá 0.12 Sharpe cho việc làm đúng), nhưng cơ chế trong PREREG §MECHANISM
  cần sửa lại: funding **không** là nguồn tiền ở rổ này.

### (ii) Cài đặt điều kiện (e) "drop coins <120d" — ĐÚNG HƯỚNG (không dính bẫy `max_age_days`)

`harness.py:173-176`: `age = close.notna().cumsum()`; `build_base(panel, 30, excl=(age < 120))`
→ loại coin **trẻ hơn** 120 ngày. **Đúng ý định PREREG.** (Bẫy đảo hướng của
`alpha_lib.max_age_days` mô tả ở §1.2 — họ né được vì tự viết `build_base`.)
Cảnh báo họ đã tự khai: age **left-censored** tại 2023-02-26 (panel mở), nên với coin niêm
yết trước đó "tuổi" bị đo thiếu; chỉ ảnh hưởng vài tháng đầu FULL. **Tôi xác nhận và đo được:**
3 coin có mặt ngày đầu panel đều vượt ngưỡng 120d đúng **2023-06-25** — tức tác động của
left-censor chỉ nằm ở ~2 tháng đầu kỳ A (2023-05-01..2023-06-25), ngoài FULL-relevant window
của kỳ B. Khai báo của họ **chính xác và đã đủ**.

### (iii) Crash-strip +0.07 — TÁI LẬP CHÍNH XÁC (**+0.068**), nhưng xem §3

## 1.7 CHẨN ĐOÁN QA THÊM (blind, họ không báo cáo)

- **Tập trung đuôi cực đoan.** top-20/1218 ngày (**1.6%** số ngày) = **95.1%** tổng pnl.
  Bậc thang: strip 5 → +0.862 · 10 → +0.568 · 20 → **+0.068** · 30 → **−0.349** · 50 → −1.120.
  Chỉ cần strip **21** ngày là âm.
- **Top-20 ngày không độc lập — chúng là 3-4 SỰ KIỆN.** **7/20** ngày nằm trong cửa sổ
  **2024-02-28 → 2024-03-17** (đợt meme-mania blow-off; 6 trong đó thuộc tháng 3/2024),
  **4/20** trong **2025-01-18 → 2025-01-28** (cụm quanh TRUMP-coin launch 2025-01-17),
  **3/20** trong **12/2024**. Tức **14/20 ngày = 3 cụm**. Bar "bỏ 20 ngày" của PREREG do đó
  **quá lạc quan về n**: n hiệu dụng ≈ **3-4 sự kiện regime**, không phải 20 quan sát độc lập.
- **Phase:** btc_state up **+2.08** / side +0.74 / down +0.55 → sổ này **không** trả tiền khi
  franchise flat (đúng cái ARCHITECTURE §A yêu cầu Regime Detector phải hỏi). halving:
  H00-06@2024 **−1.70**, H06-18@2024 +2.38, H24-36@2024 +2.97.
- **Per-year:** 2023 −0.66 · 2024 +1.27 · 2025 +2.09 · 2026 +1.43 → cùng hình dạng "âm
  trước 2024, dương từ 2024" mà M8 tự chỉ ra ở §A1. **Hai campaign chia chung một rủi ro
  regime-2024+, KHÔNG phải hai bằng chứng độc lập.**

## 1.8 G4 VERDICT — TASK 1

> ## **REPRODUCED-WITH-NOTES**

- Repro **bit-exact** ở 40/40 ô số chính + 8/8 hàng battery ngoài (e)/(e').
- 2 phân kỳ **đều truy ra gốc 100%**, đều là ambiguity của PREREG chứ không phải lỗi tính,
  và **không** cái nào lật điều kiện verdict nào.
- **Không có mismatch không giải thích được** → không có finding chống lại tính trung thực
  hay tay nghề của researcher. `harness.py` sạch: không look-ahead, PIT đúng, shift-1 đúng,
  funding đúng dấu đúng cỡ, khai báo trung thực (họ tự ghi "14 look nhưng liệt kê 8",
  "left-censor age", "crash-strip chỉ vừa lách", "DSR=0.001").
- "WITH-NOTES" vì: (1) nhãn HL-only sai (§1.5); (2) **điều kiện (b) không sống ở median
  offset** (§3) — đây là note **chống lại con số headline của M7**, không phải chống lại repro.

---

# TASK 2 — M8 OFFSET DEBT (hl-universe-factors, G3_upfrac20 h5 "+")

Chạy **bằng chính harness của họ** (`qa_m8_offset_debt.py` import
`research/hl-universe-factors-2026-08/harness.py`, chỉ đổi tham số `offset`).
Bối cảnh: §A5 của họ tự khai (b)-(e) chỉ chạy ở offset 0, và §2 của họ đã đo offset-0 là
**may nhất trong 5** (TEST 2.137 vs median 1.279).

## 2.1 Bảng đầy đủ 5 offset (TEST = 2025-01-01→, ngữ nghĩa của họ)

| offset | (a) TEST | (a) FULL | **(b) crash-strip** | (c) cost×1.5 | (c) delay+1d | (d) top-20 | (d) top-30 | (d) top-50 | (e) age≥120d |
|---|---|---|---|---|---|---|---|---|---|
| **0** (đã publish) | 2.137 | 1.519 | **+0.583** | 2.045 | 1.484 | 1.296 | 2.137 | 0.679 | 1.934 |
| 1 | 1.678 | 1.332 | **−0.179** | 1.588 | 1.557 | 1.372 | 1.678 | 0.196 | 1.256 |
| 2 | 1.044 | 1.271 | **−0.809** | 0.960 | 1.418 | 1.446 | 1.044 | 0.131 | 1.039 |
| 3 | 1.226 | 1.412 | **−0.480** | 1.140 | 1.003 | 1.668 | 1.226 | 0.164 | 1.512 |
| 4 | 1.279 | 1.201 | **−0.446** | 1.194 | 1.267 | 1.228 | 1.279 | 0.579 | 1.481 |
| **MEDIAN** | **1.279** | **1.332** | **−0.446** | **1.194** | **1.418** | **1.372** | **1.279** | **0.196** | **1.481** |
| WORST | 1.044 | 1.201 | −0.809 | 0.960 | 1.003 | 1.228 | 1.044 | 0.131 | 1.039 |

*(offset 0 tái lập chính xác toàn bộ số đã publish trong FINDINGS §2: 2.137/1.519/+0.583/
2.045/1.484/1.296/0.679/1.934 — harness của họ deterministic, tôi chỉ thêm 4 offset.)*

## 2.2 Verdict từng điều kiện: offset-0 (đã publish) vs MEDIAN (số trung thực)

| # | Bar đóng băng | offset-0 | | MEDIAN | |
|---|---|---|---|---|---|
| (a) | TEST ≥ 1.0 **và** FULL ≥ 0 | +2.137 / +1.519 | PASS | +1.279 / +1.332 | **PASS** |
| **(b)** | **crash-strip TEST > 0** | **+0.583** | **PASS** | **−0.446** | **FAIL** |
| (c) | cost×1.5 > 0.5 **và** delay+1d > 0.5 | +2.045 / +1.484 | PASS | +1.194 / +1.418 | **PASS** |
| (d) | cùng dấu top-20/30/50 | +1.296/+2.137/+0.679 | PASS | +1.372/+1.279/+0.196 | **PASS** (mong manh) |
| (e) | age≥120d: cùng dấu **và** > 0.5 | +1.934 | PASS | +1.481 | **PASS** |

> ### **TAG "FORWARD-WATCH" CỦA M8 KHÔNG SỐNG SÓT Ở MEDIAN OFFSET.**
> Battery **5/5 PASS ở offset 0** → **4/5 ở median**. Điều kiện gãy là **(b) crash-strip**,
> và nó gãy **rất mạnh**: dương **duy nhất** ở offset 0 (+0.583), âm ở **4/5** offset còn lại,
> median −0.446, xấu nhất −0.809. Theo luật đóng băng "FORWARD-WATCH khi và chỉ khi đạt
> TẤT CẢ", đo trung thực thì kết quả là **KILL/NULL**, không phải FORWARD-WATCH.

Hai điểm phụ đáng ghi:
- **(d) mong manh hơn nhiều so với bản publish.** top-50 ở offset 0 là +0.679; ở 3 offset
  khác chỉ **+0.13…+0.20** (median +0.196, gần zero). Anomaly A2 của họ ("phi đơn điệu,
  ngược cơ chế retail-breadth") **nặng hơn** họ tưởng: mở rộng xuống top-50 làm tín hiệu
  gần như **biến mất**, không phải chỉ "yếu đi 2/3".
- **(a) và (c) và (e) thì thật sự bền** qua cả 5 offset (min TEST +1.044, min cost×1.5
  +0.960, min age120 +1.039). Phần "tín hiệu có tồn tại" của M8 **không** bị offset giết;
  chỉ phần "không phải kill-type-3 (tail)" bị giết.

---

# 3. PHÁT HIỆN XUYÊN SUỐT (QA tự tìm) — M7 MẮC ĐÚNG BỆNH CỦA M8

PREREG của M7 **không hề nhắc offset**, nên xét theo mặt chữ, offset-0 là hợp lệ và
`FINDINGS.md` của họ không vi phạm gì. Nhưng tôi đã chạy đúng phép thử của Task 2 lên M7:

| offset | full | B (2025+) | **crash-strip (FULL)** | cost×1.5 | delay+1d | top-20 | top-50 | age≥120d |
|---|---|---|---|---|---|---|---|---|
| **0** (đã publish) | 1.205 | 1.843 | **+0.068** | 1.124 | 0.874 | 0.914 | 1.053 | 1.031 |
| 1 | 1.064 | 1.766 | **−0.067** | 0.984 | 1.018 | 0.807 | 1.149 | 0.829 |
| 2 | 1.034 | 1.668 | **−0.014** | 0.956 | 0.831 | 1.131 | 1.060 | 1.050 |
| 3 | 0.691 | 1.262 | **−0.383** | 0.609 | 0.700 | 0.455 | 0.601 | 0.681 |
| 4 | 0.800 | 1.396 | **−0.283** | 0.718 | 0.695 | 0.566 | 0.841 | 0.895 |
| **MEDIAN** | **1.034** | **1.668** | **−0.067** | **0.956** | **0.831** | 1.131* | 1.053* | **0.895** |

*(cột top-20/top-50 median lấy theo từng cột. (a)(c)(d)(e) của M7 **sống** ở median:
B_med 1.668 ≥ 1.0 ✓, cost/delay 0.956/0.831 > 0.5 ✓, cùng dấu ✓, age 0.895 không sụp ✓.)*

> ### **Điều kiện (b) của M7 cũng CHỈ PASS Ở OFFSET 0.** median −0.067, âm 4/5 offset.
> M7 pass battery **5/5 ở offset 0** → **4/5 ở median**, y hệt M8, cùng một điều kiện gãy.

## 3.1 Con số duy nhất không có tự do lịch: SỔ TRANCHE (1/5 vốn rebalance mỗi ngày)

Một sổ hold-5 neo vào một offset **không phải một chiến lược** — nó là 1 trong 5 chiến lược
được chọn bởi chỗ panel tình cờ bắt đầu. Implementation chuẩn không có tự do đó là
**overlapping tranches**: w_blend = trung bình 5 offset, turnover tính **trên chính w_blend**
(tức đúng cái một live runner sẽ giao dịch). `qa_tranche.py`:

| | FULL | TEST/B | **crash-strip** | turn/yr |
|---|---|---|---|---|
| **M7** L2_mom14 h5 + | **+1.049** | +1.753 | **−0.051** (FULL) | 57.2 |
| **M8** G3_upfrac20 h5 + | **+1.450** | +1.557 | **−0.197** (TEST) | 60.9 |

Bậc thang strip trên sổ tranche (số ngày bỏ → Sharpe):

- **M7**: 0 → +1.049 · 5 → +0.716 · 10 → +0.417 · **20 → −0.051** · 30 → −0.471. top-20 ngày = **104%** tổng pnl.
- **M8**: 0 → +1.557 · 5 → +1.010 · 10 → +0.595 · **20 → −0.197** · 30 → −0.895. top-20 ngày = **111%** tổng pnl.

> ### **Ở implementation duy nhất không có tự do offset, CẢ HAI monitor đều FAIL điều kiện (b).**
> Đây không phải "M7/M8 sai" — headline Sharpe của cả hai vẫn dương và bền (M7 +1.05,
> M8 +1.45 trên sổ tranche). Đây là: **cả hai đều là chiến lược tail-driven**, và điều kiện
> (b) — thứ được thiết kế riêng để bắt kill-type-3 — **đã được vượt qua bằng may mắn lịch,
> không phải bằng cấu trúc**. Kết luận "không phải kill-type-3" ở CẢ HAI campaign đều
> **không được số liệu ủng hộ**.

---

# 4. NHẬN ĐỊNH ĐỘC LẬP VỀ CHẤT LƯỢNG HAI CAMPAIGN

Điều tôi **không** tìm thấy (đã tìm kỹ): look-ahead, PIT vi phạm, sai dấu funding, curated
universe, cherry-pick chiều/horizon sau khi thấy số, chênh lệch số không giải thích được,
hay bất kỳ dấu hiệu bịa số nào. Cả hai harness đều deterministic và tái lập được từ repo sạch.

Điều **đáng khen** (ghi để cân bằng): M8 **tự thú §A5** đúng lỗ hổng mà Task 2 khai thác, và
tự hạ con số trích dẫn từ +2.14 xuống +1.28 trước khi ai bắt; M7 tự ghi "(b) chỉ vừa lách,
hương kill-type-3 rõ" và tự in DSR = 0.001. Đây là hành vi research đúng chuẩn — QA chỉ
hoàn tất phép đo họ đã chỉ chỗ.

Điều **cần sửa ở tầng LAB, không phải tầng campaign** (nguyên nhân gốc chung):

1. **PREREG template thiếu luật median-offset cho TOÀN BỘ battery.** M8 có luật đó cho (a);
   M7 không có luật nào. Kết quả: hai campaign độc lập cùng công bố một điều kiện (b) là
   artifact offset-0. → **Đề nghị: đưa "mọi điều kiện với hold>1 phải đo ở median-offset
   HOẶC trên sổ tranche" vào `ARCHITECTURE.md` §E G2 làm luật cứng.** Ưu tiên **sổ tranche**
   vì nó vừa loại tự do lịch vừa là thứ thật sự giao dịch được.
2. **Crash-strip k=20 quá thô cho mẫu 600-1200 ngày.** Ở cả hai sổ, top-20 ngày ≈ 100% pnl →
   test này thực chất là "Sharpe của phần thân phân phối", và nó **luôn** quanh 0 với alpha
   tail-driven. Đề nghị bổ sung **đường cong strip-depth** (k = 0/5/10/20/30) vào chuẩn
   FINDINGS thay vì một con số nhị phân — đường cong cho biết *mức độ*, con số chỉ cho biết
   *dấu*, và dấu thì lật được bằng offset.
3. **Bẫy `alpha_lib.max_age_days`** (ngữ nghĩa GIỮ-coin-trẻ) sẽ khiến campaign sau chạy
   ngược điều kiện (e) mà không hay. Đề nghị đổi tên / thêm docstring cảnh báo.
4. **M7 và M8 KHÔNG độc lập.** Cùng panel HL, cùng universe top-30, cùng split, cùng cửa sổ
   ~2.3 năm, cùng hình dạng per-year (âm 2023, dương 2024+), cùng phase-dependence
   (M7 btc up +2.08 / M8 up +2.44). Nếu regime-2024+ đảo, **cả hai monitor cùng chết một lúc**.
   Đừng đếm chúng là 2 bằng chứng cho "hiệu ứng universe HL"; chúng là ~1.3.

---

# 5. KHUYẾN NGHỊ CỤ THỂ CHO PM (quyết định thuộc PM, không thuộc QA)

**M7 (hl-xsmom L2_mom14 h5 +):**
- Verdict repro: **REPRODUCED-WITH-NOTES** — số liệu đáng tin, tay nghề tốt.
- Nhưng **FORWARD-WATCH phải kèm đính chính**: con số nền trích dẫn nên là **sổ tranche
  FULL +1.05 / B +1.75** (không phải +1.21/+1.84 của offset-0), và **điều kiện (b) phải ghi
  là FAIL ở median/tranche** (−0.067 / −0.051), không phải PASS +0.07.
- Sửa nhãn "9 coin HL-only" → 3-4 coin (§1.5). Sửa mô tả cơ chế funding trong PREREG
  (funding là **chi phí** −2.84%/năm, không phải nguồn tiền) (§1.6.i).

**M8 (upfrac20 h5 +):**
- **Tag FORWARD-WATCH không sống ở median offset** (4/5 điều kiện). Theo luật đóng băng đọc
  nghiêm ngặt → KILL/NULL. Theo luật đọc theo mặt chữ (chỉ (a) bị bắt median) → giữ
  FORWARD-WATCH nhưng **bắt buộc ghi (b) = FAIL-at-median** vào registry.
  **PM adjudicate** — QA không có quyền đổi verdict, chỉ báo số.
- Con số nền forward: **tranche TEST +1.56 / FULL +1.45** (họ đang dùng median-offset +1.28;
  tranche là con số đúng hơn và cao hơn — điểm này **có lợi** cho M8).
- (d) top-50 median chỉ +0.196 → anomaly A2 nặng hơn bản publish.

**Chung cho cả hai — đề nghị đổi tiêu chí promote** (hiện là "12 tháng forward net Sharpe
≥ 0.8"): thêm **"đo trên sổ tranche"** + **"crash-strip forward (k=20) ≥ 0 trên sổ tranche"**.
Nếu không, 12 tháng forward tới sẽ lại rơi vào đúng cái bẫy offset này lần nữa.

---

# 6. PHÁT BIỂU ĐỘ TIN CẬY

- **Tính đúng đắn của repro M7: RẤT CAO (~99%).** 40/40 ô bit-exact với một implementation
  viết độc lập (kể cả phần funding tự cài từ đầu). Xác suất hai lỗi độc lập trùng nhau tới
  chữ số thứ 4 trên 40 ô là không đáng kể.
- **Số liệu offset của M8: RẤT CAO (~99%).** Dùng chính code của họ, chỉ đổi 1 tham số đã
  có sẵn; offset 0 tái lập đúng mọi con số đã publish.
- **Kết luận "cả hai monitor là tail-driven và (b) là artifact offset-0": CAO (~90%).**
  Ba đường độc lập cùng chỉ một hướng: per-offset (4/5 âm ở cả hai), sổ tranche (âm ở cả
  hai), và đường cong strip-depth (cắt 0 ở k≈18-20 ở cả hai). Rủi ro còn lại: crash-strip
  k=20 là một bar tuỳ tiện — với k=10 cả hai đều dương (+0.42 / +0.60).
- **Giá trị của M7/M8 như MONITOR: TRUNG BÌNH-THẤP.** Lý do: (1) chỉ ~2.3 năm, 1 chu kỳ,
  panel HL **có survivorship** (coin delist không có trong panel — M8 tự ghi ở A9, áp dụng
  y hệt cho M7 và M7 **không** ghi); (2) DSR ≈ 0.001/0.000 ở cả hai; (3) edge tập trung vào
  ~3-4 sự kiện regime chứ không phải 20 ngày độc lập; (4) hai monitor tương quan cao về
  regime nên không cho diversification cho nhau. **Là monitor $0 thì hợp lý — chi phí bằng 0,
  và chỉ dữ liệu tương lai mới trả lời được.** Nhưng **không** nên coi chúng là "2 ứng viên
  gần Tier-2"; đúng hơn là **1 giả thuyết regime-2024+-trên-rổ-HL, đo bằng 2 tín hiệu**.
- **Điều tôi KHÔNG kiểm được (giới hạn khai báo):** (a) survivorship của panel HL — không có
  danh sách coin đã delist khỏi HL, nên không đo được bias chân LONG; (b) executability —
  turnover 57-61/năm trên rổ top-30 HL với $10-min và maker/taker thật chưa được Tier-2
  kiểm; (c) qvol là **proxy v×c**, không phải quote-volume thật → universe PIT có thể lệch
  so với thanh khoản thật.

---

## 7. TÁI LẬP

```
PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_harness.py      # Phase A blind
PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_diag.py         # diagnostics
PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_phaseb.py       # Phase B root-cause + M7 offsets
PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_m8_offset_debt.py  # Task 2
PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_tranche.py      # sổ tranche, cả 2 monitor
```

Outputs: `qa_results.csv` · `qa_robustness.csv` · `qa_m7_offsets.csv` · `qa_m8_offsets.csv`
· logs `qa_out_run.txt` / `qa_out_diag.txt` / `qa_out_phaseb.txt` / `qa_out_m8.txt` /
`qa_out_tranche.txt`. Không sửa bất kỳ file nào ngoài thư mục này. Không git.
