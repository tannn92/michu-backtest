# FINDINGS — vol-dynamics (alpha-factory 2026-08) — 2026-08-29

**Verdict family: 0/8 KILL.** (6 daily + 2 weekly; note vá kỹ thuật: spearman → pearson-of-ranks
vì .venv không có scipy — không đổi ngữ nghĩa.)

- A2_volofvol: TEST +1.15 (daily) / +1.13 (weekly) nhưng TRAIN −0.57/−0.62
  **sign-inconsistent**, VÀ rank-corr với vol-level = 0.83 → `KILL-REDUNDANT-VOL-LEVEL`
  đúng như family-boundary check trong PREREG: nó chỉ là low-vol factor đội lốt,
  và low-vol XS đã không có edge ổn định. Kill-type **4** (redundant) + **1**.
- 5 alpha còn lại: TRAIN và/hoặc TEST âm, không có gì gần bar. Kill-type **1**.
- Context: mom7 TRAIN +0.53 / TEST −0.18 trên harness này — nhất quán với bức tranh
  chung là XS momentum daily 2024+ không còn dương.
- Đóng hướng "động lực học của volatility" (ratio/trend/mrd/vol-of-vol) trên daily XS.
