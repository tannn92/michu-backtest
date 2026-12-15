# FINDINGS — ohlc-geometry (alpha-factory 2026-08) — adjudicated 2026-08-29 (H01)

**Verdict family: 8/9 KILL · 1 FORWARD-ONLY (A1_clv10_wk).** Multiplicity: 14 look
khai báo (6 alpha + 2 weekly + 2 control, declared-sign only). Adjudication đầy đủ:
`adjudicate_h01.py` (output trong log run).

## Daily (6): KILL toàn bộ — kill-type 1 (zero-info-gross)
Không alpha nào đạt TEST ≥ 1.0. Tốt nhất A6_nearhigh +0.87 nhưng TRAIN +0.07 ≈ 0.
A5_gap10: gap magnitude median 5e-5 → gần như untestable như PREREG dự phòng (24/7 market).

## A6_nearhigh_wk: KILL — kill-type 1
TEST +1.43 nhưng TRAIN −0.20 → vi phạm pass-bar đóng băng "TRAIN > 0" (sign-inconsistent).
Không có thông tin ổn định; per-year lộn xộn (2021 −0.64, 2022 +1.10, 2023 −1.05).

## A1_clv10_wk: FORWARD-ONLY (không promote, không chôn)
TRAIN +0.61 / TEST +1.54, **qua gate cơ học G1**: corr_mom weekly +0.26 / daily +0.10,
beta_mkt −0.06. G2 battery:
- resid_sharpe (mom-neutralized) TEST **+1.05** — KHÔNG phải momentum trá hình.
- cost ×1.5 → +1.48; delay +1d → +1.43 — robust với chi phí/thực thi (tín hiệu tuần thật).
- Phase sweep (tham số tự do!): offsets 0..6 = [1.54, 1.22, 1.11, 0.87, 1.37, 0.79, 0.68],
  median +1.11 — mọi phase dương, nhưng offset ghi trong results là MAY NHẤT trong 7.
- Universe: top-30 +0.95 / top-80 +1.43 — đứng vững.
- ⚠️ crash-strip (bỏ top-20 ngày): **+0.43** — lãi tập trung đuôi phải (hương kill-type 3).
- ⚠️ per-year: 2022 +0.38, 2023 +0.06, 2024 +0.21 — ba năm liền ~flat; TEST Sharpe do
  2025 (+2.37) và 2026 (+1.63) gánh.
- **G3 DSR = 0.577 FAIL** (n_trials=14, SR0 ann-equiv 1.42): với chừng này look,
  Sharpe 1.54 không phân biệt được với may mắn ở mức tin cậy 95%.

**Quyết định:** không đủ bằng chứng promote (rớt G3 + concentration), nhưng mechanism
sạch (close-location-value = áp lực mua trong bar, tương đối, dollar-neutral, sống qua
neutralization và cost-perturbation) nên không chôn. **FORWARD-ONLY**: theo dõi $0 —
tiêu chí promote định trước: **12 tháng forward (panel refresh, không nhìn không chỉnh)
net Sharpe ≥ 0.8 ở median-phase (không phải best-phase) → mở G4 QA re-run**; dưới đó → KILL.
Ghi vào registry, không config nào thay đổi.
