# FINDINGS — hl-universe-factors-2026-08

*Researcher: Alpha Researcher (opus). PREREG đóng băng 2026-08-30T14:06Z; harness chạy
MỘT LẦN (`out_run.txt`), không thêm/bớt look sau khi thấy số.*

**Câu hỏi:** hiệu ứng UNIVERSE của rổ HL-native (mom7 dương ở đó, ~0 trên Binance — T2)
có mở rộng sang ba tín hiệu NON-momentum mạnh nhất trong graveyard không?

**Kết quả family: 12 look · 1 FORWARD-WATCH (G3_upfrac20 h5 +) · 1 NULL-by-rule
(G1_clv10, có quan sát) · 1 KILL kill-type 1 (G2_nearhigh).**
Câu trả lời ngắn: **hiệu ứng universe CÓ, nhưng CHỌN LỌC** — nó khuếch đại tín hiệu
"grinding" (upfrac) rất mạnh, khuếch đại vừa phải bar-geometry (clv10), và KHÔNG chạm
tới nearhigh (tín hiệu giống momentum nhất trong ba — nghịch lý đáng ghi).

---

## 0. Dữ liệu & sanity

Panel HL-native 175 coin × 1.282 ngày (2023-02-26 → 2026-08-30), qvol = v×c (PROXY).
Funding HL 175 coin, 2023-05-12 → 2026-08-29: **99,6% member-day có funding**, trong đó
98,9% đủ 24 mẫu/giờ → sổ funding-aware gần như không có lỗ hổng. Funding trung bình
trong rổ member **+0,000317/ngày = +11,6%/năm do LONG trả** (p95 +0,00217, p05 −0,00096)
— rổ HL đắt hơn hẳn Binance, đúng như H08 đo.

Sanity-check chuyển giao: mom7 price-only trên CÙNG universe cho **FULL +0,59** —
trùng đúng số T2 của hl-native-panel (+0,59 full). Harness tái hiện được panel-lead.
Universe PIT top-30: members/ngày TRAIN ~26,9 (panel còn mỏng 2023), TEST 30,0.

## 1. Bảng 12 look (net, đã trừ 6,5bps/side VÀ funding HL)

| alpha | dir | hold | TRAIN net | TEST(2025+) net | FULL net | turn/yr | corr_mom | resid | fund_share | G1 |
|---|---|---|---|---|---|---|---|---|---|---|
| G1_clv10 | + | 1 | −0.061 | **+1.232** | +0.554 | 142.9 | +0.419 | +1.060 | −0.115 | FAIL (TRAIN<0) |
| G1_clv10 | − | 1 | −0.678 | −1.691 | −1.160 | 143.1 | −0.434 | −1.570 | −0.148 | FAIL |
| G1_clv10 | + | 5 | +0.033 | **+1.490** | +0.745 | 62.5 | +0.263 | +1.343 | −0.102 | **PASS** |
| G1_clv10 | − | 5 | −0.396 | −2.061 | −1.210 | 63.1 | −0.279 | −1.937 | −0.081 | FAIL |
| G2_nearhigh | + | 1 | +0.015 | −0.057 | −0.022 | 155.2 | +0.478 | −0.333 | −0.525 | FAIL |
| G2_nearhigh | − | 1 | −0.798 | −1.083 | −0.941 | 159.4 | −0.464 | −0.955 | −0.278 | FAIL |
| G2_nearhigh | + | 5 | −0.081 | +0.636 | +0.275 | 60.2 | +0.387 | +0.449 | −0.204 | FAIL |
| G2_nearhigh | − | 5 | −0.214 | −1.083 | −0.645 | 61.2 | −0.371 | −0.929 | −0.168 | FAIL |
| G3_upfrac20 | + | 1 | +0.587 | **+1.823** | +1.229 | 156.1 | +0.334 | +1.727 | −0.060 | **PASS** |
| G3_upfrac20 | − | 1 | −1.882 | −2.603 | −2.260 | 155.5 | −0.310 | −2.545 | −0.059 | FAIL |
| **G3_upfrac20** | **+** | **5** | **+0.876** | **+2.137** | **+1.519** | 59.6 | +0.232 | +2.030 | −0.057 | **PASS** |
| G3_upfrac20 | − | 5 | −1.236 | −2.130 | −1.686 | 58.7 | −0.204 | −2.003 | −0.072 | FAIL |

Gross (price-only, cost=0, bỏ funding) — để phân loại kill-type:
clv10 h1/h5 (+): TEST +1.88/+1.86, FULL +1.12/+1.03 · nearhigh h1/h5 (+): TEST
+0.55/+0.96, FULL +0.54/+0.54 · upfrac h1/h5 (+): TEST +2.42/+2.45, FULL +1.82/+1.79.

Redundancy (XS Spearman trung bình ngày, pool = MEMBERS): clv10~nearhigh +0.52,
clv10~upfrac +0.37, nearhigh~upfrac +0.25 → **ba tín hiệu độc lập** (bar 0.8 không chạm).
Với mom7: clv10 +0.45, **nearhigh +0.54**, upfrac +0.32.

## 2. PRIMARY LOOK (luật đóng băng: argmax FULL net Sharpe của 12) = **G3_upfrac20 hold=5 “+”**

Công thức: `G3_upfrac20 = per_coin(ret → (ret > 0).rolling(20, min_periods=20).mean())`,
long tercile có tỉ lệ ngày-tăng cao nhất, short tercile thấp nhất, gross 1.0.

Headline: FULL +1.519 · TRAIN +0.876 · TEST(2025+) +2.137 · ann TEST +53,3% ·
maxDD −10,7% · turnover 59,6/năm (≈3,9%/năm phí).
Per-year: 2023(stub, từ 05) −0.88 · 2024 +1.75 · 2025 +2.42 · 2026 +1.69.

**Offset-dispersion (luật H28, bắt buộc vì hold>1):** TEST theo offset 0..4 =
[2.137, 1.678, 1.044, 1.226, 1.279] → **MEDIAN +1.279**; FULL = [1.519, 1.332, 1.271,
1.412, 1.201] → median +1.332. **Offset ghi trong results.csv (neo đầu panel) là MAY
NHẤT trong 5** — con số trung thực để trích dẫn là **TEST ≈ +1.28**, không phải +2.14.

### Battery 5 điều kiện (PREREG §7) — điều kiện theo điều kiện

| # | Điều kiện đóng băng | Số đo | Kết quả |
|---|---|---|---|
| (a) | TEST(2025+) ≥ 1.0 (median-offset) VÀ FULL ≥ 0 | +1.279 / +1.332 | **PASS** (sát bar) |
| (b) | crash-strip (bỏ top-20 ngày TEST) > 0 | **+0.583** | **PASS** (nhưng −73% so headline) |
| (c) | cost ×1.5 > 0.5 VÀ delay +1d > 0.5 | +2.045 / +1.484 | **PASS** (thoải mái) |
| (d) | cùng dấu top-20 / top-30 / top-50 | +1.296 / +2.137 / **+0.679** | **PASS** (nhưng phi đơn điệu) |
| (e) | bỏ coin <120 ngày tuổi: cùng dấu VÀ > 0.5 | **+1.934** (28,2 member/ngày) | **PASS** (rõ ràng) |

**→ 5/5 PASS ⇒ VERDICT (theo luật đóng băng, trần đã khai báo trước) = FORWARD-WATCH.**

Bổ trợ (không phải điều kiện): resid_sharpe (mom7-neutralized) **+2.030 ≈ test +2.137**,
corr_mom +0.232, beta_mkt −0.039 → **KHÔNG phải momentum trá hình** (không kill-type 4).
fund_pnl_share **−0.057**: funding là khoản LỖ nhỏ (−0.046 trên +0.858 price-pnl TEST),
không phải nguồn tiền → **falsification (c) của PREREG §1 KHÔNG kích hoạt** (không phải
carry đội lốt). DSR tham khảo: **0.018 (n_trials=44) / 0.000 (n_trials=312)**,
psr_vs_0 0.997, sr0 ann-equiv 3.79/4.95 — xem anomaly A4.

### Phase-breakdown (bắt buộc, |Sharpe| ≥ 0.7)
halving: H36-48@2020 **+0.86** · H00-06@2024 **−0.16** · H06-18@2024 **+2.60** ·
H18-24@2024 **+1.99** · H24-36@2024 **+1.47** → dương 4/5 band, phẳng ở band hậu-halving.
btc_state: up **+2.44** · down **+2.07** · **side −1.16** → trả tiền cả khi franchise
LONG lẫn khi franchise FLAT-vì-down (điểm cộng diversification), chỉ lỗ ở regime side.

## 3. Hai tín hiệu còn lại

**G1_clv10 — NULL-BY-RULE + quan sát (không phải corpse).** h5 “+” qua G1 cơ học
(TEST +1.490, resid +1.343, corr_mom +0.263) nhưng **TRAIN +0.033 ≈ 0** — lặp lại
CHÍNH XÁC hình dạng đã thấy trên Binance (A1_clv10 daily KILL, A1_clv10_wk FORWARD-ONLY
với TRAIN +0.61/TEST +1.54). Theo PREREG §7, look không-primary không được cấp verdict
cao hơn NULL/observation → **không đổi trạng thái A1_clv10_wk trong ALPHA-INDEX**
(vẫn FORWARD-ONLY, monitor M1). Ghi chú peek: clv10 đã bị nhìn trên panel HL qua T4
(hold=7: +0.88 full/+1.14 2024+); số ở đây (hold=5: FULL +0.745/TEST +1.490) cùng dấu,
cùng cỡ — **KHÔNG phải bằng chứng độc lập**, chỉ là consistency check.

**G2_nearhigh — KILL, kill-type 1 (zero-info-gross).** Chiều declared: TRAIN
+0.015/−0.081, TEST −0.057/+0.636, FULL −0.022/+0.275; **gross FULL chỉ +0.54** ở cả hai
hold → gần như không có thông tin ngay cả trước phí. Đồng thời đây là tín hiệu **giống
momentum nhất** (rank-corr mom7 +0.54, beta_mkt −0.18) — tức phần "giống mom" của nó
cũng không cứu được. Trên Binance nó chết vì sign-inconsistent (A6_nearhigh_wk TRAIN
−0.20/TEST +1.43); trên HL nó chết vì **không có gross**. → thêm dòng GRAVEYARD.
Điều kiện hồi sinh: không (cơ chế "khoảng cách tới đỉnh 10 ngày" đã hỏng trên cả 2 rổ).

## 4. ANOMALIES / rủi ro — đọc trước khi tin con số

**A1 (nghiêm trọng nhất) — "sign-consistency" của HL có thể là ARTIFACT RANH GIỚI SPLIT.**
Binance A1_upfrac20: TRAIN(2021-2023) −0.58, rồi 2024 +0.26, 2025 +0.60, 2026 +2.32.
HL: 2023(stub) −0.88, 2024 +1.75, 2025 +2.42, 2026 +1.69. **Hai panel NÓI CÙNG MỘT
CHUYỆN về thời gian: âm trước 2024, dương từ 2024.** HL "qua được" gate sign-consistency
chỉ vì TRAIN của campaign này (2023-05..2024-12) chủ yếu là **2024** — thứ mà trên
Binance nằm ở phía TEST. Vậy cái KHÁC BIỆT thật giữa hai rổ là **ĐỘ LỚN** (2024:
+1.75 HL vs +0.26 Binance; 2025: +2.42 vs +0.60) chứ **không phải** "trên HL tín hiệu
luôn sống". Đọc trung thực: *một regime từ 2024 trở đi, mạnh hơn nhiều trên rổ HL-native*.
Hệ quả: TRAIN/TEST của campaign này **không phải hai chế độ độc lập** → bằng chứng
OOS yếu hơn bảng số gợi ý. (Không đổi verdict — luật đã đóng băng — nhưng là rủi ro #1.)

**A2 — phản ứng theo universe PHI ĐƠN ĐIỆU và ngược cơ chế đã nêu:** top-20 +1.296,
top-30 +2.137, **top-50 +0.679**. Nếu cơ chế đúng là "rổ retail/mới ít bị arbitrage",
mở rộng xuống top-50 (kém thanh khoản hơn, retail hơn) phải MẠNH LÊN — thực tế YẾU ĐI
2/3. Cơ chế "retail-dominated" do đó **chưa được số liệu ủng hộ**; nhiều khả năng là
hiệu ứng của **nhóm ~30 coin thanh khoản nhất trên HL** (tức thành phần rổ), chưa
xác định được là do meme/coin-mới hay do cấu trúc dòng lệnh HL. Điều kiện (e) cho thấy
**KHÔNG phải coin-mới** (bỏ coin <120d còn +1.934) → giả thuyết "meme/HL-only mới niêm
yết" bị loại; cơ chế thật vẫn CHƯA BIẾT. Phải ghi là chưa giải thích được.

**A3 — tập trung đuôi phải:** crash-strip bỏ 20/608 ngày (3,3%) làm Sharpe rơi
+2.137 → +0.583 (−73%). Qua bar đóng băng (>0) nhưng cùng độ lớn với tiền lệ
A1_clv10_wk (+1.54 → +0.43) vốn đã bị ghi "hương kill-type 3". Đây là rủi ro thật.

**A4 — DSR ≈ 0.** Với n_trials=44 → 0.018; n_trials=312 → 0.000. Lưu ý cơ học: bảng
trial gồm cả 6 cặp chiều đối xứng (±), làm phương sai chéo-trial phồng lên → sr0 quy
đổi năm tới 3,79/4,95, một bar không tín hiệu nào vượt nổi. Dù trừ hao artifact này,
**DSR không cứu được gì**; PREREG đã khai báo DSR chỉ là tham khảo và trần verdict đã
là FORWARD-WATCH nên verdict không đổi — nhưng bất kỳ ai muốn nâng cấp phải đối mặt số này.

**A5 — battery (b)(c)(d)(e) chạy ở offset 0** (luật đóng băng chỉ bắt median cho (a)).
Vì offset 0 là may nhất trong 5, ba điều kiện kia **có thể mỏng hơn** khi tính ở
median-offset. Đây là khiếm khuyết thiết kế của PREREG này; đề nghị QA (G4) re-check
(b)-(e) trên cả 5 offset. Không tự sửa vì đã đóng băng.

**A6 — funding KHÔNG phải nguồn tiền:** −5,7% pnl ex-cost. Với rổ HL long trả
+11,6%/năm, sổ dollar-neutral trung hoà gần hết; chân long (grinder) đắt hơn chân short
một chút. Tin tốt cho tính trung thực của tín hiệu, tin xấu cho ai kỳ vọng carry.

**A7 — nghịch lý momentum:** tín hiệu giống mom nhất (nearhigh, rank-corr 0.54) là
tín hiệu CHẾT; tín hiệu ít giống mom nhất (upfrac, 0.32) là tín hiệu sống, và sống
nguyên vẹn sau mom-neutralization (resid +2.03). Vậy "hiệu ứng universe HL" **không
phải một hiệu ứng họ-momentum lan toả** — nó chọn đúng dạng *đếm dấu / grinding*.
Điều này cũng tách bạch campaign này với hl-xsmom (không trùng lặp, không cạnh tranh
credit).

**A8 — kỳ 2023 (stub, ~230 ngày) âm cho cả ba tín hiệu ở chiều declared** (clv10 h1
−1.68, clv10 h5 −1.14, upfrac −0.88) và band H36-48@2020 là band yếu nhất (+0.86/+0.44).
Đoạn dữ liệu sớm nhất của panel không ủng hộ tín hiệu.

**A9 — survivorship của panel HL** (universe = coin ĐANG niêm yết): coin bị delist khỏi
HL không có trong panel → chân LONG (coin khoẻ, nhiều ngày tăng) được lợi một cách hệ
thống. Không khắc phục được trong campaign này; là lý do độc lập để verdict dừng ở
FORWARD-WATCH.

## 5. VERDICT & bàn giao

- **G3_upfrac20 h5 “+” → FORWARD-WATCH** (trần đã khai báo trước khi chạy; KHÔNG có cửa
  VALIDATED trong campaign này). Monitor $0, chấm hàng tháng trên panel HL refresh.
  Tiêu chí promote định trước: **12 tháng forward net Sharpe ≥ 0.8 ở MEDIAN-offset**
  (không phải best-offset, không phải best-universe) → mới mở G4 QA + Tier-2.
  Con số nền để so sánh forward: TEST median-offset **+1.28**.
- **G1_clv10 → NULL-by-rule** (không primary). Không đổi trạng thái FORWARD-ONLY của
  A1_clv10_wk; ghi thêm bằng chứng "cùng dấu trên HL ở hold=5".
- **G2_nearhigh → KILL, kill-type 1** (zero-info-gross trên rổ HL; trên Binance là
  sign-inconsistent). Dòng GRAVEYARD đề nghị:
  `| A6_nearhigh trên rổ HL-native (h1/h5, 2 chiều) | 1 | gross FULL chỉ +0.54, net ~0; tín hiệu giống mom nhất (rank-corr 0.54) mà vẫn không có edge | không | hl-universe-factors-2026-08 |`
- **Meta cho AGENDA:** hiệu ứng universe HL là THẬT và ĐO ĐƯỢC nhưng **hẹp** (1/3 tín
  hiệu), **chưa giải thích được cơ chế** (A2 bác giả thuyết retail-breadth, (e) bác giả
  thuyết coin-mới), và **trùng thời gian với regime 2024+** (A1). Hướng tiếp theo đáng
  giá nhất KHÔNG phải thêm tín hiệu bar-geometry, mà là trả lời "cái gì trong rổ ~30
  coin thanh khoản nhất của HL làm upfrac sống" — ứng viên: cấu trúc dòng lệnh HL
  (microstructure forward, đã thu từ 2026-08-26) hoặc thành phần rổ theo nhóm coin.

## 6. Tái lập
`PYTHONPATH=. .venv/bin/python research/hl-universe-factors-2026-08/harness.py`
(một lần, ~1 phút; log đầy đủ trong `out_run.txt`, bảng trong `results.csv` —
RESULTS_COLUMNS của alpha_lib + `full_sharpe` + `fund_pnl_share` + `price_pnl_share`).
