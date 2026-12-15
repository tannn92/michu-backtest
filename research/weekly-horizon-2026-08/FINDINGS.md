# H28 WEEKLY-HORIZON — FINDINGS (2026-08-29)

PREREG: `PREREG.txt` (frozen trước khi chạy, commit 3376f79). Harness: `harness.py`
(canonical alpha_lib; offset-aware ls_returns bản sao cục bộ — alpha_lib KHÔNG bị sửa).
Raw log: `out_run.txt`. Số liệu: `results.csv`. Panel 678 syms × 2545 ngày, đến 2026-08-26.

## ⚠️ CAVEAT LỚN NHẤT (từ PREREG, nhắc lại to)

12 signal này được **CHỌN THEO TEST performance** của factory → TEST ở đây **không còn
là OOS**. Mọi con số dưới đây là **in-sample-by-selection**. Campaign này về nguyên tắc
KHÔNG THỂ sản xuất verdict VALIDATED; trần tối đa = FORWARD-WATCH ($0, forward-only).
DSR chỉ là mức trần tham khảo.

## (i) Câu hỏi thật: daily→weekly cải thiện do COST relief hay do SIGNAL?

Phân rã chính xác (đơn vị Sharpe TEST, identity từng-signal:
Δnet = Δgross + relief, với relief = drag_daily − drag_weekly, drag = gross − net;
daily = hold-1 replication trên CÙNG harness, diagnostic, không phải look):

| signal | net1 | net5 | Δnet5 | Δgross5 | relief5 | net10 | Δnet10 | Δgross10 | relief10 | turn1→turn5 |
|---|---|---|---|---|---|---|---|---|---|---|
| A4_divergence | +0.91 | +0.73 | −0.18 | **−0.50** | +0.32 | +0.26 | −0.65 | −1.09 | +0.44 | 251→100x |
| A6_nearhigh | +0.50 | +0.75 | +0.25 | +0.09 | +0.16 | +0.94 | +0.44 | +0.25 | +0.19 | 150→61x |
| A1_clv10 | +0.19 | +0.11 | −0.08 | −0.30 | +0.21 | +0.98 | +0.79 | +0.55 | +0.24 | 152→67x |
| A3_ivol20 | +0.42 | +0.80 | +0.39 | +0.35 | +0.03 | +1.12 | +0.70 | +0.67 | +0.03 | 49→29x |
| A1_upfrac20 | +1.04 | +0.92 | −0.12 | −0.35 | +0.23 | +0.98 | −0.06 | −0.34 | +0.28 | 166→62x |
| A3_corr_btc60 | +0.70 | +0.95 | +0.25 | +0.22 | +0.03 | +0.99 | +0.29 | +0.26 | +0.03 | 37→22x |
| A4_corr_instability− | +0.60 | +0.84 | +0.25 | +0.23 | +0.02 | +1.24 | +0.64 | +0.62 | +0.02 | 34→24x |
| A5_idio_share− | +0.42 | +0.55 | +0.13 | +0.11 | +0.03 | +0.75 | +0.33 | +0.30 | +0.03 | 39→23x |
| A2_volofvol | +0.76 | +0.84 | +0.09 | +0.07 | +0.02 | +0.94 | +0.18 | +0.15 | +0.03 | 39→27x |
| A2_post_jump_drift− | +1.02 | +0.91 | −0.11 | −0.13 | +0.03 | +0.72 | −0.30 | −0.33 | +0.04 | 47→29x |
| A3_post_crash_bounce | +1.17 | +1.15 | −0.02 | −0.05 | +0.03 | +0.86 | −0.31 | −0.34 | +0.03 | 53→36x |
| I1_mom30_in_lowvol20 | +0.53 | +0.74 | +0.21 | −0.03 | +0.24 | +0.61 | +0.08 | −0.23 | +0.30 | 131→57x |

**Kết luận, hai chế độ rõ rệt:**

1. **Nhóm turnover cao (130–250x/yr: divergence, upfrac20, clv10, nearhigh, I1):
   cải thiện weekly gần như THUẦN cost relief (+0.16..+0.44 Sharpe), còn bản thân
   signal DECAY ở horizon tuần (Δgross5 âm ở 4/5).** Cost relief cứu net nhưng
   không tạo alpha mới — với divergence, decay của signal (−0.50/−1.09 gross) nuốt
   sạch relief. "Near-pass nằm ở hold tuần" của factory với nhóm này = artifact chi phí.
2. **Nhóm turnover thấp (34–49x/yr: ivol20, corr_btc60, corr_instability−,
   idio_share−, volofvol): relief chỉ +0.02..+0.04 (không đáng kể), gần TOÀN BỘ
   cải thiện là Δgross > 0** — các signal cấu-trúc chậm này thật sự đo tốt hơn ở
   horizon 10 ngày. Đây là horizon-effect thật (trong giới hạn caveat selection).
3. Jump-signals (post_jump_drift−, post_crash_bounce): tốt nhất ở daily/h5, decay
   ở h10 — event-response có half-life ngắn, kéo dài hold làm loãng.

Median 12 signal: Δnet5 +0.11, Δnet10 +0.23 (medians của từng cột không cộng đúng
identity vì median không tuyến tính; identity đúng từng dòng).

Lưu ý baseline: hold-1 replication trên harness canonical cho số THẤP hơn số family
đã commit ở các signal có harness family khác ngữ nghĩa (nearhigh 0.50 vs 0.87, clv10
0.19 vs 0.71, ivol20 0.42 vs 0.86, corr_instability− 0.60 vs 1.02, volofvol 0.76 vs
1.15, corr_btc60 0.70 vs 0.90) — một phần "near-miss" của factory là harness-variance.
Các signal vốn chạy trên alpha_lib replicate bit-exact (upfrac20 1.041, bounce 1.172,
jump_drift− 1.019, I1 0.530).

## (ii) Tags theo luật đóng băng: **0/24 FORWARD-WATCH**

Ba look chạm (a) median TEST ≥ 1.0, mỗi cái fail ≥1 điều kiện đóng băng:

| look | test_med | fail điều kiện |
|---|---|---|
| A4_corr_instability− h10 | **+1.24** [0.83,1.46] | (b) TRAIN −0.27 < 0 |
| A3_post_crash_bounce h5 | **+1.15** [0.96,1.31] | (d) crash-strip −0.46 ≤ 0 (TRAIN +0.22 pass) |
| A3_ivol20 h10 | **+1.12** [0.85,1.32] | (b) TRAIN −0.13 < 0; (d) crash-strip −0.01 |

Hai pattern giết toàn bảng:
- **Crash-strip**: 23/24 look có crash-strip TEST ≤ 0 (duy nhất corr_instability− h10
  = +0.12). Toàn bộ Sharpe TEST của mọi candidate nằm trong ~top-20 ngày pnl — đây là
  tail-harvest, không phải edge đều.
- **TRAIN âm**: 17/24 look có median TRAIN < 0 — sign-inconsistency y như bản daily.

Offset-spread cũng rộng (bài học H01 tái xác nhận): ví dụ A4_divergence h10
[−0.66, +1.18], A1_clv10 h10 [+0.24, +1.90], A1_upfrac20 h10 [+0.30, +1.36] —
một offset đơn lẻ có thể "PASS 1.9" hoàn toàn do phase-luck.

### Phase-breakdown (bắt buộc cho median TEST ≥ 0.8; đầy đủ trong out_run.txt)

15 look đạt ngưỡng 0.8. Pattern chung, nhất quán đến mức đáng ngờ:
- **Gần như toàn bộ pnl TEST tập trung ở H06-18@2024 và/hoặc H18-24@2024** (ví dụ
  corr_instability− h10: H06-18@2024 +1.97, H18-24@2024 +2.13, nhưng H06-18@2020
  **−2.72** — cùng band, chu kỳ trước, dấu NGƯỢC); ivol20 h10: H06-18@2024 +2.72
  vs H06-18@2020 −0.44; volofvol h10: H06-18@2024 +1.98 vs H18-24@2020 −1.36.
- **btc_state**: dương ở "up" (0.5–1.6), **âm đồng loạt ở "side"** (−0.5..−2.7);
  ngoại lệ duy nhất post_jump_drift− (down +1.51, up −0.59 — fade-drift là
  bear-market model). H00-06@2024 âm ở hầu hết look.
- Diễn giải: các "weekly winner" 2024+ phần lớn là cùng MỘT bet chu-kỳ-2024-up-market
  mặc đồ khác nhau; panel chỉ phủ ~1.3 chu kỳ nên không thể phân biệt edge vs phase từ
  backtest — đúng cảnh báo trong alpha_lib.

## (iii) Nhắc lại caveat

Mọi số TEST ở trên là **selection-biased** (signal được chọn vì TEST daily ≥ +0.5).
Verdict trần của campaign = FORWARD-WATCH, và **không look nào đạt cả trần đó** theo
luật đóng băng. Không có config change, không có G4, không có tuning thêm.

## (iv) DSR tham khảo (n_trials = 158 = 134 factory + 24 ở đây)

Best look = A4_corr_instability− h10 (median-offset pnl, offset 8):
**DSR = 0.787** (psr_vs_zero 0.966, sr0_daily 0.0358, skew −2.18, kurt 34.3, n=969).
Dưới ngưỡng 0.95 — kể cả ở mức trần in-sample-by-selection, look tốt nhất không
deflate qua nổi 158 trials. Con số này chỉ để tham khảo trần, không phải gate.

## (v) Honest look count

- **24 look pre-registered** (12 signal × 2 hold; mỗi look = median qua đủ offsets —
  5 hoặc 10 offset/look, 180 offset-evaluations tổng, gộp median theo luật đóng băng
  TRƯỚC khi chạy nên đếm 1 look/cặp).
- +12 hold-1 diagnostic replications (hướng cố định theo PREREG, không selection nào
  thực hiện trên chúng; dùng duy nhất cho phân rã cost ở mục (i)).
- Không hold thêm, không signal thêm, không direction-flip, không tuning.
- n_trials DSR cộng dồn chương trình: 158 (như pre-registered).

## Verdict

**ĐÓNG.** 0/24 FORWARD-WATCH. Fact chính đem về: (1) với signal turnover cao, hold
tuần chỉ mua được cost relief trong khi signal decay — không có alpha tuần ẩn ở đó;
(2) với structural signal chậm (ivol/corr/volofvol) có horizon-effect gross thật
+0.15..+0.67 nhưng TRAIN âm + crash-strip âm + tập trung phase 2024-up → không
watchable theo luật; (3) crash-strip là kill-switch hiệu quả nhất của lab: 23/24
candidate sống bằng top-20 ngày.
