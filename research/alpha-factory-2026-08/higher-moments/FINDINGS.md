# FINDINGS — higher-moments (alpha-factory 2026-08) — adjudicated 2026-08-29 (PM)

**Verdict family: 0/6 KILL** (+1 control REF_mom7). Kill-type **1** (zero-info-gross) toàn bộ.

- Tốt nhất A3_ivol20: TEST +0.86 nhưng TRAIN −0.05 — sign-inconsistent, dưới bar.
- A2_max20 (lottery-demand MAX effect): TRAIN −0.36 / TEST +0.59 — hiệu ứng MAX của
  equities không tái hiện ổn định trên perp top-50.
- A1_skew20 âm cả hai kỳ; A4_kurt/A5_ac1/A6_dsemi đều nhỏ và không nhất quán.
- REF_mom7 control: TRAIN +0.33 / TEST −0.08 — baseline momentum daily tiếp tục ~0 OOS.
- Đóng hướng moment bậc cao daily-XS (skew/kurt/ivol/semi): 0/6 không có gần-đậu nào
  đáng weekly-variant theo quy tắc của family này.
