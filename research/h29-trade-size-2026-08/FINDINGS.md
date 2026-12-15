# H29 AVG-TRADE-SIZE — FINDINGS (2026-08-29)

**Verdict tổng: 0/4 — FAMILY KILL.** ats = qvol/trades không chứa alpha triển khai được.
Look duy nhất qua G1 (A4_ats_ratio +, TEST 1.04) chết ở crash-strip (toàn bộ edge
nằm trong 20 ngày tốt nhất) + TRAIN ≈ 0 + DSR ≈ 0.01.

Harness: `harness.py` (alpha_lib canonical), log đầy đủ: `out_run.txt`, bảng: `results.csv`.
PREREG frozen (commit 4559835) tuân thủ nguyên trạng; TEST chạy đúng 1 lần; không thêm
alpha/threshold sau khi thấy số.

**Ghi chú triển khai winsorize** (khai báo trong docstring harness trước khi chạy):
"winsorize_xs k=3 trước khi rank" được áp lên **ats hàng ngày ở cấp cross-section**
(ats_w = winsorize_xs(qvol/trades, 3)) rồi mới đưa vào các biểu thức A1–A4 — đây là cách
đọc duy nhất khiến mệnh đề "chống outlier" có tác dụng (winsorize signal cuối ngay trước
pct-rank là no-op vì rank bất biến với biến đổi đơn điệu; một ngày trades tí hon sẽ đầu
độc ts_mean 20 ngày nếu không chặn ở nguồn).

## 0. Data-fact: cột `trades` và phân phối ats

- **Chất lượng cột trades: SẠCH.** 678 coin sau filter chuẩn của load_panel (đã loại ngày
  vol=0/trades=0 ở tầng panel); quét constant-counts (nunique ≤ 2): **0 coin hỏng, không
  phải loại thêm coin nào**.
- **Phân phối ats trên member-days (top-50 PIT), USD/lệnh:**
  - Toàn mẫu: median **$334**, p10 $146, p90 $735 (n=112,454 coin-day).
  - TEST 2024+: median **$260**, p10 $92, p90 $558 — avg trade size *giảm* theo thời gian
    (lệnh nhỏ hơn: algo/retail chẻ lệnh).
  - Cực đại member-day: BTCUSDT ~$7.5k/lệnh (2025-07) — hợp lý, không có giá trị điên.
- Spread p10–p90 chỉ ~5× → biến này khá hẹp trong top-50; phần lớn phân tán nằm ở đuôi
  (lý do winsorize ở nguồn là đúng chỗ).

## 1. Bảng look (12 candidate + 2 control)

| look | dir | hold | TRAIN | TEST | resid | verdict |
|---|---|---|---|---|---|---|
| A1_ats_level | + | 1 | −0.50 | +0.79 | +0.81 | KILL (1) |
| A1_ats_level | − | 1 | +0.43 | −0.85 | −0.87 | KILL (1) |
| A2_ats_z60 | + | 1 | −0.60 | −0.87 | −0.93 | KILL (1) |
| A2_ats_z60 | − | 1 | −0.47 | −0.31 | −0.27 | KILL (1) |
| A3_ats_delta20 | + | 1 | −0.41 | −0.22 | −0.24 | KILL (1) |
| A3_ats_delta20 | − | 1 | −0.11 | −0.08 | −0.06 | KILL (1) |
| A4_ats_ratio | + | 1 | +0.12 | **+1.04** | +1.06 | G1-PASS → **KILL (3)** |
| A4_ats_ratio | − | 1 | −0.70 | −1.44 | −1.47 | KILL (1) |
| A1_ats_level_w5 | + | 5 | −0.73 | +0.92 | +0.93 | KILL (1) |
| A1_ats_level_w5 | − | 5 | +0.56 | −1.03 | −1.04 | KILL (1) |
| A4_ats_ratio_w5 | + | 5 | −0.39 | +0.94 | +0.94 | KILL (1) |
| A4_ats_ratio_w5 | − | 5 | −0.11 | −1.14 | −1.14 | KILL (1) |
| C1_size_control | + | 1 | −0.80 | +0.64 | +0.65 | (control) |
| C1_size_control | − | 1 | +0.76 | −0.92 | −0.92 | (control) |

Multiplicity trung thực: **12 look candidate** (4 alpha × 2 chiều + best-2 weekly hold=5
× 2 chiều; best-2 theo TRAIN = A1, A4). Control C1 = 2 row tham chiếu, không đếm.
DSR tham chiếu: n_trials = 12 + 182 = 194.

## 2. Verdict từng alpha (taxonomy kill: 1 zero-info · 2 costs · 3 tail · 4 redundant)

### A1_ats_level (prior: long-whale/short-retail) — KILL type 1 (sign-inconsistent), size-check KHÔNG trigger
- TRAIN −0.50 / TEST +0.79: **đảo dấu**, prior long-whale sai suốt 2021–23 rồi "đúng"
  2024+ → không phải edge, là regime artifact.
- **Size-redundancy control (frozen rule):** mean daily xs-rank-corr(A1, C1_size) trên
  TEST = **+0.521** → |corr| < 0.8, **KILL-REDUNDANT-SIZE KHÔNG trigger**. A1 không phải
  size-factor thuần đội lốt.
- Nhưng đọc kèm control thì rõ cơ chế: C1_size cũng đảo dấu y hệt (TRAIN −0.80 / TEST
  +0.64) — TEST 2024+ có large-cap tilt; A1 chia ~27% variance thứ hạng với size và ăn
  cùng cái tilt đó. Nửa còn lại của A1 không thêm gì (weekly A1_w5 + TEST 0.92 vẫn
  TRAIN −0.73). → zero-info có mùi size, nhưng theo rule đóng băng là kill-type 1.

### A2_ats_z60 (thay đổi cấu trúc người chơi) — KILL type 1 (zero-info) + type 2
- Cả 2 chiều âm cả TRAIN lẫn TEST (tốt nhất −0.31). Turnover 236×/năm — kể cả có tín
  hiệu mờ cũng chết phí. Không có gì để cứu.

### A3_ats_delta20 (coin đang retail-hoá) — KILL type 1 (zero-info)
- 4 số Sharpe đều âm, biên độ nhỏ (−0.08…−0.41). Prior "short đang retail-hoá" không có
  thông tin; khác với A5_advrank (attention qua tổng volume) — cấu trúc lệnh không thêm gì.

### A4_ats_ratio (5d/60d) — G1-PASS duy nhất → KILL type 3 (tail)
Look duy nhất qua gate cơ học: TEST net **+1.04**, sign-consistent (TRAIN +0.12), corr_mom
−0.15, beta_mkt −0.03. Deep-dive giết nó:
- **Crash-strip (bắt buộc): +1.04 → −0.145** khi bỏ top-20 ngày pnl TEST. Toàn bộ
  edge của 2 năm rưỡi nằm trong 20 ngày; skew −1.77, kurt 24.6. Định nghĩa
  giáo khoa của kill-type-3.
- **Per-year:** 2024 +0.67, 2025 +0.59, 2026 **+2.05** — dồn vào 2026 (129 ngày).
- **resid_sharpe +1.06 ≈ raw:** không phải momentum đội lốt (mom7 TEST chỉ +0.12,
  corr −0.15) — phần "edge" không được giải thích bởi factor đã biết, và crash-strip
  cho biết nó là **tail-luck**, không phải alpha ổn định.
- **Cost ×1.5:** +0.93 — qua, nhưng vô nghĩa khi tail-test đã fail.
- **Phase halving_band (full pnl):** dương ở mọi band @2024 (H00-06 +2.19, H06-18 +0.92,
  H18-24 +0.67, H24-36 +2.50) nhưng band tương ứng @2020 lẫn lộn (+0.71/+0.50/+0.70/
  **−0.86**) và H36-48@2016/2020 âm (−0.49/−1.37) → không phải hiệu ứng phase lặp lại,
  là hiệu ứng "cycle 2024 tốt".
- **Phase btc_state:** up +0.87 / down +0.02 / side −0.93 → long-beta-condition flavor,
  sống nhờ chuỗi up-market 2024+.
- **DSR (n_trials=194): 0.012** (PSR-vs-0 0.94 trước deflation) — không sống sót
  multiplicity của sweep.
- TRAIN +0.12 ≈ 0: 3 năm đầu không có bằng chứng. Kill.

### Weekly (hold=5) — cả hai KILL type 1
- A1_w5 +: TRAIN −0.73 / TEST +0.92, đảo dấu; crash-strip −0.11; side −0.95. Cùng
  câu chuyện A1 daily.
- A4_w5 +: TRAIN −0.39 / TEST +0.94, **đảo dấu** (daily TRAIN +0.12 — hold=5 lật dấu
  TRAIN = fragility); crash-strip −0.29; H00-06@2024 +3.61 vs H24-36@2020 −0.86. Cùng
  tail/regime artifact.

## 3. Kết luận & bài học

1. **`trades` là cột sạch, đáng tin** (không coin nào hỏng) — dùng được cho nghiên cứu
   sau, nhưng **ats không mang alpha XS**: mức (A1) là size-tilt loãng + regime flip,
   thay đổi (A2/A3) là noise, ratio (A4) là tail-luck 20-ngày.
2. Control C1_size tự nó đảo dấu TRAIN/TEST — nhắc lại bài học sweep 2026-08: TEST 2024+
   có large-cap tilt; alpha nào tương quan dương với size sẽ "trông đẹp" trên TEST.
   Rule redundancy 0.8 không trigger nhưng cơ chế giải thích được A1.
3. Không có candidate nào đề xuất forward-track. Không có follow-up từ family này.
