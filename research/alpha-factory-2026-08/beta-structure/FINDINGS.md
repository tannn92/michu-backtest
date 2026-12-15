# FINDINGS — beta-structure (alpha-factory 2026-08) — 2026-08-29

**Verdict family: 0/18 KILL.** (7 alpha × 2 chiều + 2 weekly × 2 chiều; results.csv đủ 18 dòng.)

- Không dòng nào qua gate. Hai tín hiệu TEST cao nhất đều **sign-inconsistent** với TRAIN:
  A4_corr_instability(−) TEST +1.02 / TRAIN −0.24; A3_corr_btc60(+) TEST +0.90 / TRAIN −0.34
  (weekly variants cùng số phận: +0.88/−0.05 và +0.89/−0.05). → kill-type **1**
  (zero-info / regime-luck, không có cấu trúc ổn định qua thời gian).
- A1 BAB thô: structurally short-beta, bị beta-gate bắt đúng như PREREG dự đoán
  (beta_mkt ±0.55). A1n beta-neutralized — phép thử thật của BAB — TRAIN −0.44/−0.80 cả
  hai chiều: **không có leverage-constraint premium đo được trên perp top-50**, hợp lý về
  cơ chế (đòn bẩy trên perp rẻ và sẵn — điều kiện tồn tại của BAB equity không có ở đây).
- Bài học cho graveyard: nhóm "cấu trúc tương quan/beta" trên crypto XS daily không cho
  tín hiệu sign-stable nào trong 6 biến thể — đóng hướng correlation-structure daily;
  chỉ mở lại nếu có cơ chế mới thật sự khác (không phải biến thể cửa sổ).
