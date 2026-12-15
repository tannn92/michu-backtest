# ALPHA-FACTORY 2026-08 — TỔNG KẾT CAMPAIGN (đóng 2026-08-29)

**10/10 family · 134 look ghi sổ · 0 PASS · 1 FORWARD-ONLY.** Mọi PREREG đóng băng trước
khi tính, TEST chạy một lần, mọi look được đếm. 4 family cuối chạy trên harness chuẩn
`research/alpha-lab/alpha_lib.py` (schema kết quả thống nhất).

| Family | Look | Verdict | Kill-type chủ đạo |
|---|---|---|---|
| volume-liquidity | 9 | 0/9 | 4 (Amihud = regime-luck), 1 |
| path-drawdown | 6 | 0/6 | 4 (momentum trá hình) |
| higher-moments | 7 | 0/6+ctrl | 1 (sign-inconsistent) |
| ohlc-geometry | 14 | 8/9 KILL + **A1_clv10_wk FORWARD-ONLY** | 1; clv_wk rớt G3 DSR 0.577 |
| beta-structure | 18 | 0/18 | 1 (BAB neutralized âm — perp không có leverage constraint) |
| vol-dynamics | 8 | 0/8 | 1+4 (volofvol = low-vol đội lốt) |
| sign-patterns | 16 | 0/16 | 1 (sequencing zero-info) |
| jump-response | 16 | 0/16 | 1+3 (crash-bounce = event lottery, top-20 ngày = 128% pnl) |
| interactions | 24 | 0/24 | 1 (conditioning tệ hơn base 5/6) |
| funding-dynamics | 16 | 0/16 | 1+2 (gross whisper bị 200-300%/yr turnover ăn) |

## Meta-conclusions (đầu vào cho agenda kế tiếp)

1. **Không gian XS daily trên price/volume-derived features coi như BÃO HOÀ.** 10 hướng
   trực giao nhau, 134 look, không một alpha triển khai được. Đây là kết quả thật của
   campaign: một biên giới được đo và đóng, với cơ chế chết ghi rõ từng dòng.
2. **Cost là kẻ giết số 1 ở tần suất daily:** 6.5bps/side × turnover 100-300%/yr =
   drag 7-19%/yr. Mọi near-pass đều nằm ở hold tuần (clv10_wk, amihud_w đỡ hơn, I1_w5
   cải thiện). → Hypothesis H28 (weekly-horizon re-run có kỷ luật) được củng cố mạnh.
3. **mom7 baseline chính nó ~0 OOS** (TEST +0.12 / −0.18 / −0.48 tuỳ universe) —
   momentum daily XS trên crypto 2024+ không còn là factor dương.
4. **Regime 2026 = anti-continuation/"grinders"** xuất hiện đồng loạt (upfrac +2.32,
   fade-post-jump +3.72 chỉ trong 2026) — quan sát regime-local, KHÔNG phải cơ chế;
   nhất quán với xsec-2026 lore. Chỉ dùng như bối cảnh đọc kết quả.
5. **Tín hiệu sống duy nhất: A1_clv10_wk** (FORWARD-ONLY, tiêu chí promote 12mo forward
   ≥ 0.8 median-phase — xem `ohlc-geometry/FINDINGS.md`). pnl series đã lưu registry.
6. **Xoay budget nghiên cứu** (đúng ARCHITECTURE §Research-Memory): rời price/volume daily
   XS → (a) dữ liệu HL-native: funding HL 174 coin, ctx OI/premium forward, trades có địa
   chỉ (AGENDA nhóm A/B); (b) weekly-horizon prereg mới; (c) event-conditioned Tier-2
   (di sản của jump-A3) thay vì sổ XS thường trực.
