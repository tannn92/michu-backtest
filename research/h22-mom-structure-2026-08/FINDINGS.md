# H22 MOMENTUM-STRUCTURE MAP — FINDINGS (2026-08-30)

PREREG: `PREREG.txt` (đóng băng trước khi chạy, commit ce17127). Harness: `harness.py`
(canonical alpha_lib; offset-aware ls_returns bản sao cục bộ — alpha_lib KHÔNG bị sửa;
tham chiếu implementation = weekly-horizon-2026-08). Raw log: `out_run.txt`.
Số liệu: `results.csv`. Panel 678 syms × 2545 ngày, đến 2026-08-26.

**Đây là campaign METHODOLOGY (vẽ bản đồ), không phải săn alpha. Mọi cell = biến thể
momentum/reversal = kill-type-4 by construction — KHÔNG cell nào có status candidate,
bất kể số.** Signal = `close.pct_change(F)`, không skip-day (khai báo). H>1 =
median-qua-mọi-offset (luật H28). Tham chiếu: mom7-hold1 của alpha_lib TRAIN +0.15 /
TEST +0.12.

## (i) Bản đồ — chiều "+" = long coin có past-return CAO (net Sharpe, median-offset)

**TRAIN (2021–2023):**

| F \ H | 1 | 5 | 10 |
|---|---|---|---|
| 1 | −1.20 | +0.06 | +0.02 |
| 3 | −0.34 | +0.05 | +0.04 |
| 7 | +0.15 | −0.17 | −0.61 |
| 14 | +0.06 | +0.03 | −0.30 |
| 30 | **+0.40** | **+0.54** | **+0.44** |
| 90 | +0.26 | +0.22 | +0.21 |

**TEST (2024+):**

| F \ H | 1 | 5 | 10 |
|---|---|---|---|
| 1 | −0.77 | +0.20 | +0.12 |
| 3 | −1.06 | −0.23 | +0.26 |
| 7 | +0.12 | +0.59 | **+0.87** |
| 14 | +0.71 | +0.77 | **+0.93** |
| 30 | +0.12 | +0.03 | +0.10 |
| 90 | −0.49 | −0.60 | −0.74 |

**Gross TEST (chiều "+", cùng portfolio, cost=0)** — để tách signal khỏi cost drag:

| F \ H | 1 | 5 | 10 |
|---|---|---|---|
| 1 | +0.21 | +0.41 | +0.25 |
| 3 | −0.49 | −0.03 | +0.37 |
| 7 | +0.48 | +0.76 | +0.98 |
| 14 | +0.97 | +0.90 | +1.03 |
| 30 | +0.30 | +0.12 | +0.17 |
| 90 | −0.37 | −0.54 | −0.69 |

Chiều "−" (long loser): về gross là mirror chính xác; về **net** = mirror TRỪ thêm
2× cost drag, nên KHÔNG đối xứng — bảng net "−" đầy đủ trong `out_run.txt` +
`results.csv`. Đáng ghi: vì drag, có cell **âm net ở CẢ HAI chiều** (F1_H1: "+" −0.77,
"−" −1.13; turnover ~480x/yr × 6.5bps ≈ nuốt mọi thứ). Turnover/yr TEST: H1 62–482x,
H5 29–99x, H10 22–51x.

## (ii) Phase-breakdown — 3 cell |TEST| lớn nhất (pnl chiều "+", offset median, full sample)

**F3_H1 (TEST −1.06, TRAIN −0.34)** — reversal 3 ngày chỉ "sống" ở TEST, và chỉ theo phase:

| phase | n | sharpe | ann |
|---|---|---|---|
| H00-06@2020 | 183 | +1.64 | +0.41 |
| H00-06@2024 | 183 | −1.38 | −0.26 |
| H06-18@2020 | 365 | +0.40 | +0.08 |
| H06-18@2024 | 365 | −1.92 | −0.49 |
| H18-24@2020 | 183 | +0.17 | +0.01 |
| H18-24@2024 | 183 | −1.31 | −0.46 |
| H24-36@2020 | 365 | −1.95 | −0.35 |
| H24-36@2024 | 129 | +2.01 | +1.03 |
| H36-48@2016 | 246 | −1.70 | −0.16 |
| H36-48@2020 | 343 | +0.03 | −0.01 |

btc_state: down −0.64 / side −2.49 / up +0.18 — mom-3d chết nặng nhất khi BTC sideway.
Cùng band khác cycle **đổi dấu** (H00-06, H06-18, H24-36 đều flip 2020↔2024) → không
phải cấu trúc halving ổn định.

**F14_H10 (TEST +0.93, TRAIN −0.30)**:

| phase | n | sharpe | ann |
|---|---|---|---|
| H00-06@2020 | 183 | +1.08 | +0.23 |
| H00-06@2024 | 183 | −1.02 | −0.19 |
| H06-18@2020 | 365 | +0.10 | −0.02 |
| H06-18@2024 | 365 | +1.79 | +0.68 |
| H18-24@2020 | 183 | −0.21 | −0.06 |
| H18-24@2024 | 183 | −0.54 | −0.23 |
| H24-36@2020 | 365 | −1.91 | −0.31 |
| H24-36@2024 | 129 | +1.95 | +0.94 |
| H36-48@2016 | 246 | −0.36 | −0.04 |
| H36-48@2020 | 343 | +0.57 | +0.10 |

btc_state: down +0.01 / side +0.75 / up +0.34.

**F7_H10 (TEST +0.87, TRAIN −0.61)**:

| phase | n | sharpe | ann |
|---|---|---|---|
| H00-06@2020 | 183 | +0.41 | +0.07 |
| H00-06@2024 | 183 | +0.08 | −0.01 |
| H06-18@2020 | 365 | −1.10 | −0.32 |
| H06-18@2024 | 365 | +1.65 | +0.48 |
| H18-24@2020 | 183 | +3.00 | +1.00 |
| H18-24@2024 | 183 | −1.05 | −0.31 |
| H24-36@2020 | 365 | −1.24 | −0.22 |
| H24-36@2024 | 129 | +3.10 | +2.32 |
| H36-48@2016 | 246 | −1.02 | −0.11 |
| H36-48@2020 | 343 | −1.17 | −0.21 |

btc_state: down −0.03 / side −0.75 / up +0.56.

Đọc chung cả 3: performance TEST của mom trung-hạn (F7/F14) tập trung ở
H06-18@2024 (+1.65/+1.79) và đặc biệt H24-36@2024 (+1.95/+3.10, mới 129 ngày) —
nhưng CHÍNH các band đó ở cycle 2020 mang dấu ngược (H24-36@2020: −1.24/−1.91).
Đây là regime-luck 2024+, không phải phase-structure lặp lại.

## (iii) QUYẾT ĐỊNH BENCHMARK (theo luật đóng băng, không đổi ngưỡng)

Luật: tập bổ sung = mọi cell có |TRAIN| ≥ 0.5 VÀ |TEST| ≥ 0.5 VÀ cùng dấu
(áp trên map chiều "+" như khai báo).

**Tập bổ sung = {F1_H1} (TRAIN −1.20, TEST −0.77)** → tập benchmark neutralization
của lab = {mom7-hold1} ∪ {F1_H1}.

⚠️ **Caveat trung thực, ghi hồ sơ (không phải đổi luật):** F1_H1 qualify bằng
**cost drag, không phải signal**. Net của nó âm ở CẢ HAI chiều ("+" −0.77 / "−" −1.13)
trong khi gross gần 0 (+0.21 / −0.15); turnover ~482x/yr × 6.5bps/side ≈ −0.63/yr
drag hằng số. Tính "nhất quán TRAIN/TEST cùng dấu" của nó là tính nhất quán của phí.
Dùng nó làm benchmark neutralization thì OLS-beta lấy từ covariance (drag hằng gần như
không đổi cov) → thực chất ≈ neutralize vs gross mom-1d, vốn yếu (±0.2). Không cell
momentum "thật" nào (F7/F14/F30/F90) đạt chuẩn: F30 có TRAIN nhưng TEST ≈ 0.1;
F7/F14 có TEST nhưng TRAIN ≤ 0 hoặc trái dấu. **Kết luận đáng giá của map: ngoài
artifact phí F1_H1, momentum KHÔNG sống nhất-quán-TRAIN+TEST ở bất kỳ horizon nào
trên panel này 2021–2026** — mom7 vẫn là proxy lịch sử hợp lệ, và việc mom7 TEST ≈ 0
là đại diện trung thực cho cả grid.

(Nếu đọc luật theo 36 hàng ×2 chiều thay vì 18 cell chiều "+": thêm F1_H5"−"
(−0.50/−0.56) và F14_H1"−" (−0.73/−1.31) — cả hai cùng cơ chế: mirror + 2×drag đẩy
qua ngưỡng; cùng caveat phí như trên. Khai báo map là chiều "+" nên đọc chính = 18 cell.)

## (iv) Structural read (mô tả, không candidate)

Continuation (gross) sống ở **F7–F14**, mạnh dần theo hold (gross TEST ~+1.0 ở H10)
nhưng CHỈ trong TEST 2024+ (TRAIN ~0 → âm) và tập trung vào 2 band phase đổi dấu so
với cycle trước → regime-dependent, không bank được. Reversal sống ở hai rìa:
F3 ngắn hạn (TEST −1.06 nhưng TRAIN −0.34 trái chiều mạnh-yếu) và **F90 dài hạn**
(long-losers TEST +0.71 net ở H10 — nhưng TRAIN ngược dấu). Sau phí, KHÔNG cell nào
vừa sống vừa nhất quán TRAIN↔TEST ngoài artifact phí F1_H1; F30 là nơi duy nhất có
TRAIN dương thật (+0.4..+0.54, đúng motivation B1_mom30) và nó chết ở TEST (~+0.1).

## (v) Honest look count

36 map-looks (18 cell × 2 chiều; H>1 = median-qua-offsets = 1 look/cell/chiều).
Không look ẩn: không thử skip-day, không thử ngưỡng khác, không thử universe khác;
grid chạy đúng một lần sau khi PREREG đóng băng. Phase-breakdown chỉ chạy cho đúng
3 cell |TEST| lớn nhất theo luật, không chọn lọc thêm.
