# Wyckoff — Bản tham chiếu gọn (đọc-lại nhanh)

> Gom từ 2 quyển: **Book1** *The Wyckoff Methodology in Depth* (Villahermosa) + **Book2** *Wyckoff 2.0 — Structures,
> Volume Profile & Order Flow*. Đây là bản "đọc-lại" — súc tích, đủ để nhớ; chi tiết dẫn chứng nằm ở
> `research/wyckoff-models.md`. Kết quả backtest thực nghiệm ở `research/wyckoff-backtest-log.md`.

---

## 0. ⛔ ESSENCE GATE — đọc TRƯỚC khi code/test/kết luận bất cứ thứ gì Wyckoff
> Vi phạm 1 trong 5 điều này = **KHÔNG CÒN LÀ WYCKOFF**, dù code có "chạy". Dùng làm checklist bắt buộc; nếu một
> setup/test vi phạm, dừng lại, sửa faithfulness TRƯỚC, đừng kết luận "method sai".
1. **EFFORT (chất lượng) là bắt buộc — KHÔNG phải volume 1-cặp-1-sàn.** Entry phải xác nhận bằng EFFORT; nhưng
   effort ≠ volume BTCUSDT Binance (méo từ 2024, §10). Effort đúng cho crypto 2025 = aggregated-spot-vol + Spot CVD
   + Open Interest + funding. STRUCTURE là #1, effort là XÁC NHẬN. (Lỗi đã dính: `_t2_long` bỏ effort; + over-rely
   single-pair volume.)
2. **Vào theo Ý ĐỒ chiến dịch, không theo hình học rời.** Spring = bắt đáy tích luỹ; LPS = vào markup đã xác nhận.
   Phải hỏi "tiền đến từ đâu trong campaign" trước khi code điều kiện giá.
3. **EXIT = ride markup tới khi cấu trúc gãy** (UTAD/SOW/phân phối) hoặc cause-target. **KHÔNG chốt ở VPOC-reversion**
   (đó là exit mean-reversion, chặt đầu sóng). (Lỗi đã dính.)
4. **METRIC hợp TYPE.** Trend-rider lumpy → chấm total return/MAR/expectancy/OOS, **KHÔNG DSR/Sharpe**. (Lỗi đã dính.)
5. **VPOC-control là logic THUẬN TREND** — đừng dùng nó gate setup ĐẢO CHIỀU (Spring vào dưới VPOC là đúng). (Lỗi F1.)
> Quy trình chống-quên: kết quả xấu bất ngờ → giả thuyết ĐẦU TIÊN "code chưa faithful với 5 điều trên", KHÔNG phải
> "Wyckoff không ăn". (memory: feedback-validate-whole-campaign-not-components)

---

## 1. Ý tưởng lõi + 3 định luật
Thị trường bị điều khiển bởi **Composite Operator** (tay to): gom hàng âm thầm ở đáy (accumulation) → đẩy giá
(markup) → xả ở đỉnh (distribution) → dìm giá (markdown). Mục tiêu: **đọc dấu chân tay to qua GIÁ + VOLUME** để đi
cùng họ.

3 định luật (bản chất của mọi tín hiệu):
1. **Supply & Demand** — cung > cầu → giảm, ngược lại. Cân bằng → range.
2. **Cause & Effect** — thời gian tích luỹ (cause, bề rộng range) quyết định độ dài sóng markup (effect). Đo bằng
   **Point & Figure horizontal count** (số cột trong range × box × reversal) → chiếu target.
3. **Effort vs Result** — **Effort = VOLUME, Result = biên độ/giá đi được.** Hài hoà (vol lớn + giá đi mạnh) →
   tiếp diễn; **phân kỳ** (vol lớn mà giá không đi / vol cạn ở đáy) → đảo chiều sắp tới. **← Đây là LINH HỒN. Bỏ
   volume ra khỏi tín hiệu = không còn là Wyckoff.**

---

## 2. Chiến dịch & 5 Phase (A→E)
Accumulation (đáy). Distribution là **tấm gương lật ngược** (đỉnh).

| Phase | Accumulation (đáy) | Ý nghĩa |
|---|---|---|
| **A** | Dừng xu hướng giảm cũ: PS → SC (bán tháo cao trào) → AR (hồi kỹ thuật) → ST (test lại) | Xác lập biên range [SC low .. AR high] |
| **B** | Xây "cause": giá dập dềnh trong range, tay to gom. **Phase B phải DÀI HƠN Phase A** | Tích luỹ nguyên nhân |
| **C** | **Cú lừa cuối — Spring/Shakeout** (đâm thủng đáy rồi reclaim) để quét stop + test cung | Điểm vào tốt nhất về giá |
| **D** | Xu hướng TRONG range: **SOS (Jump Across the Creek)** phá đỉnh range + **LPS** pullback giữ | Xác nhận markup |
| **E** | Xu hướng NGOÀI range: markup thật sự | Sóng chính |

*Creek* = kháng cự đỉnh range. *Ice* = hỗ trợ đáy range (thuật ngữ short).

---

## 3. 9 sự kiện (Events) — accumulation
1. **PS** Preliminary Support · 2. **SC** Selling Climax (vol cực đại, hoảng loạn) · 3. **AR** Automatic Rally ·
4. **ST** Secondary Test (test SC low, vol thấp dần) · 5. **Spring/Shakeout** (false-break đáy — Phase C) ·
6. **Test** (test Spring, vol PHẢI cạn) · 7. **SOS** Sign of Strength / JAC (phá creek, vol CAO + range RỘNG) ·
8. **LPS** Last Point of Support (pullback đầu tiên giữ creek, vol cạn) · 9. **BUEC** Back-Up to Edge of Creek
(≈LPS, xác nhận breakout). Distribution mirror: PSY/BC/AR/ST → **UTAD** → **SOW/FTI** → **LPSY**.

---

## 4. Các setup GIAO DỊCH được (kèm chữ ký VOLUME bắt buộc)
| Setup | Loại | Điều kiện | Volume signature |
|---|---|---|---|
| **Spring** (long) | Đảo chiều Phase C | Đâm thủng đáy range rồi reclaim trên VAL/support | Spring #3 vol THẤP (no-supply) = mạnh nhất; #1 vol CAO (terminal shakeout) phải có **test cạn vol** trước khi markup |
| **UTAD** (short) | Đảo chiều Phase C | Đâm phá đỉnh rồi reject về trong range | Gương của Spring |
| **LPS/BUEC** (long) | 🥇 Tiếp diễn Phase D | (1) SOS phá creek **vol CAO+range RỘNG** → (2) pullback đầu **vol CẠN+range HẸP** giữ trên creek → (3) vào trên **SOS-bar** (vol tăng, range rộng, close gần đỉnh) | **Entry ưu tiên #1, R/R tốt nhất** — effort đã nằm bên trái |
| **LPSY/FTI** (short) | Tiếp diễn Phase D | Gương của LPS (SOW phá ice + vol, pullback cạn giữ dưới ice) | |

**Vì sao LPS > Spring để giao dịch:** Spring bắt đáy chính xác (hiếm, khó); LPS vào KHI trend đã xác nhận, rủi ro
thấp nhất vì "toàn bộ nỗ lực tích luỹ đã ở bên trái bạn". Đây là điểm anh nhớ đúng.

---

## 5. Volume Profile 2.0 (Book2) — lớp levels khách quan
- **VPOC** = giá có volume lớn nhất (nam châm/kiểm soát). Giá **trên** VPOC → buyer control (thiên long);
  **dưới** → seller control. *(Đây là logic THUẬN TREND — đừng dùng nó để gate setup ĐẢO CHIỀU như Spring.)*
- **Value Area (VAL..VAH)** = 68.2% volume quanh VPOC (±1 độ lệch chuẩn).
- **HVN** (nút volume cao) = nam châm/vùng cân bằng · **LVN** (nút thấp) = vùng bị chối từ → nơi đặt SL/entry reject.
- **VWAP** = giá trung bình theo volume. **|VWAP−VPOC| nhỏ = range CÂN BẰNG** → chỉ fade ở BIÊN (VAL/VAH), không
  trade giữa. |VWAP−VPOC| lớn = có xu hướng.
- **HVN gần nhất theo THỜI GIAN** (không phải theo giá) xác định control long/short.

---

## 6. Playbook Entry / Stop / Target
- **Entry:** Spring → mua khi reclaim; LPS → mua trên SOS-bar tại pullback giữ creek.
- **Stop:** Spring → dưới đáy spring + buffer. LPS → dưới LPS-low **và** creek đã phá. (Book2 §7.4.2: SL sau
  cây nến/cấu trúc quan trọng — SOS/SOW bar.)
- **Target/Exit:**
  - **Cause→Effect (P&F count):** target = bề rộng range (số cột) × box × reversal, chiếu từ LPS.
  - **Trend-ride:** giữ tới khi cấu trúc báo hết markup — **UTAD/SOW ở đỉnh, phân phối** (đây là exit ĐÚNG cho
    trend, KHÔNG phải chốt ở VPOC-reversion).

---

## 7. ⚠️ Bẫy khi cơ-giới-hoá (mình đã dính — đừng lặp lại)
Cơ giới hoá dễ giữ đúng **hình học giá** mà đánh rơi **ý đồ Wyckoff**. 3 chỗ team này đã sai:
1. **Exit sai khung:** chốt ở VPOC-reversion (~1-3R) = exit mean-reversion → chặt đầu sóng markup. Đúng phải là
   trailing/thoát-khi-cấu-trúc-gãy.
2. **Metric sai type:** chấm trend-rider bằng DSR/Sharpe (thưởng đều đặn) → phạt oan profile lumpy. Đúng: total
   return / MAR / expectancy / OOS.
3. **Entry bỏ VOLUME:** `_t2_long` cũ chỉ dùng giá, không volume → không phải LPS, chỉ là breakout-retest chung
   chung → lỗ. Effort-vs-Result là bắt buộc.
> Bài học: khi build model từ 1 phương pháp, map **cả lifecycle (entry→hold→exit→sizing→metric) vs Ý ĐỒ** TRƯỚC khi
> soi đúng-sai từng hàm. (memory: feedback-validate-whole-campaign-not-components)

---

## 8. Kết quả thực nghiệm (tính tới 2026-07-01, xem log chi tiết)
- **Spring/UTAD (T1)** đã fix 4/5 lỗi + trailing + OOS: profile trend-rider THẬT & robust (payoff 3.6:1) nhưng quá
  hiếm (~1 lệnh/năm/mã) → **thua buy-and-hold** trên cổ US. Không auto-edge; hợp làm **chỉ báo alert mua tay**.
- **LPS/BUEC (T2)** bản cũ **lỗ** vì KHÔNG phải LPS thật (bỏ volume). Đang build lại cho đúng (spec:
  `docs/superpowers/specs/2026-07-01-wyckoff-lps-rebuild-spec.md`) rồi test lại → **câu trả lời thật cho "setup #1
  của Wyckoff có ăn không" còn ở phía trước.**

---

## 9. ⚠️ DATA-QUALITY: volume là linh hồn → volume rác = tín hiệu rác
- **BTCUSDT volume gãy cấu trúc từ 2024** (Binance free-fee cặp BTCFDUSD → volume di cư khỏi BTCUSDT). Data thực:
  BTC 1h avg vol 2022≈6100 → 2023≈4180 → **2024≈1470 → 2025≈880** (−79%). KHÔNG phải giảm interest — là artifact phí.
  ⇒ mọi tín hiệu volume Wyckoff trên BTC 2024+ (spring-test, accumulation, LPS SOS/no-resupply) KHÔNG đáng tin;
  rolling baseline vắt qua 2024 bị méo. Crypto Wyckoff backtest 6.5yr bị confound phần 2024-26.
- **Bài học:** trước khi chạy volume-method trên 1 series, kiểm gãy cấu trúc volume (đổi venue/pair/fee/listing).
  Validate volume-method trên **STOCK** (volume sạch, genuine) an toàn hơn crypto. Nếu buộc dùng crypto: volume gộp
  (BTCUSDT+BTCFDUSD), hoặc pre-2024, hoặc coin không dính free-fee migration. (User caught 2026-07-01.)

---

## 10. Rubén Villahermosa cho crypto 2025-2026 — bộ EFFORT hiện đại (user briefing, primary source)
Crypto sau 2023-24 khác Wyckoff cổ điển: spot volume KHÔNG còn thống trị; ETF/futures/perpetual mới tạo phần lớn
thanh khoản; nhiều markup/markdown do FUTURES dẫn. Chỉ nhìn volume BTCUSDT Binance ⇒ dễ ĐỌC SAI effort. Rubén nhấn:
**quan trọng là CHẤT LƯỢNG effort, không phải volume của một sàn/cặp.**

**Nguyên tắc:** Structure là #1 (đọc Phase A-E / SOS-SOW / Creek-Ice / Spring-UTAD trên chart giá). **Volume/effort
chỉ là XÁC NHẬN**, và phải lấy đúng nguồn:
1. **Aggregated Spot Volume** (gộp nhiều sàn) thay cho volume 1-cặp → Spring/Test vol-thấp & SOS vol-mở-rộng đáng tin hơn.
2. **Spot CVD** (Cumulative Volume Delta): Spring + vol không lớn + Spot CVD vẫn giảm ⇒ ABSORPTION; breakout + Spot CVD
   tăng mạnh ⇒ SOS đẹp. (Phân biệt effort thật/giả mà volume trần không thấy.)
3. **Open Interest** (Rubén dùng nhiều, Wyckoff cổ điển không có): giá↑OI↑ = tiền mới vào; giá↑OI↓ = short-covering;
   giá↓OI↑ = markdown thật; giá↓OI↓ = long-liquidation. → tách effort thật vs giả.
4. **Funding Rate** — bối cảnh vị thế đám đông.

**Thứ tự ưu tiên (Rubén-style 2025-26):** Market Structure (Wyckoff Phase) > Effort-vs-Result > **Spot CVD** >
**Open Interest** > **Aggregated Spot Volume** > Funding Rate.

**Map vào michu (bot Hyperliquid perps — hợp bộ futures-led này):** ĐÃ CÓ Open Interest (`hlbot/data/open_interest.py`,
HL metaAndAssetCtxs + Binance futures) + Funding (`hlbot/data/funding.py`) + Volume Profile. CHƯA CÓ: Spot CVD
(cần trade-level/aggressor data), Aggregated-spot-volume (cần Data gộp đa sàn). ⇒ nếu build Wyckoff-crypto: STRUCTURE
gate trước, dùng **OI+funding (native, khó fake hơn spot volume)** làm effort-confirm ngay được; CVD/agg-vol là Data-build.
