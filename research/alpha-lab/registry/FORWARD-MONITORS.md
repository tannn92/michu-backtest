# FORWARD MONITORS — sổ theo dõi $0 (PM chấm điểm mỗi lần refresh panel, ~tháng)

*Luật chung (đóng băng 2026-08-30): monitor KHÔNG đụng config. Phase-local candidate chỉ
được cân nhắc nâng hạng khi có thêm occurrence nhất quán (n≥3, như tiền lệ R2 halving-prior)
VÀ user duyệt. Mọi lần chấm điểm ghi ngày + số vào file này, không sửa số cũ.*

| ID | Signal (chiều) | Điều kiện đang theo dõi | Cửa sổ | Tiêu chí ghi nhận |
|---|---|---|---|---|
| M1 | A1_clv10_wk (declared) | full-sample forward | 12 tháng từ 2026-08 | net Sharpe ≥ 0.8 ở MEDIAN-phase → mở G4 (đã đăng ký ở FINDINGS ohlc-geometry). Note empty-seat 2026-08-30: series DUY NHẤT trong kho còn dương rõ khi franchise flat (+0.94) — giá trị diversification cao hơn Sharpe của nó gợi ý  ⚠️ 2026-09-02 vn-graveyard-transfer: replication ngoại thị trường (VN equities) ÂM — weekly −8.00%/yr z −1.19; prior hạ, tiêu chí promote KHÔNG đổi |
| M2 | fade post-up-jump drift (A2 MIRROR) | halving band **H24-36 — ĐANG SỐNG** | nay → 2027-04-19 | ⚠️ số sửa phí đúng dấu (monitor-infra): full +0.161 (không phải +0.365) — vẫn dương, giữ; chốt sổ khi band đóng = occurrence 3 |
| ~~M3~~ | **KILL 2026-08-30** (monitor-infra): mirror phase-lens bị ĐẢO DẤU CHI PHÍ (sổ được hoàn phí — sửa đúng: +1.108→+0.130, ảo 26.3%/yr) + corr(mom7)=0.839 = momentum đội lốt, chuỗi episode thật 3/6 | — | — | — |
| M4 | A1_upfrac20 cycle-clock (declared H06-18; mirror H00-06/H36-48) | chờ H36-48 | từ 2027-04-19 | Sharpe mirror trong band; occurrence thứ 3 của mép chu kỳ |
| M5 | A1_clv10 H06-18 (phase-local lõi) | chờ H06-18 chu kỳ 2028 | ~2028-10 → 2029-10 | occurrence thứ 3; nếu +1 nữa → đề xuất prior như R2 |
| **M7+M8 (GỘP — một bet)** | HL-universe mom14_h5 + upfrac20_h5, top-30 HL, funding-aware — **chấm như MỘT monitor trên SỔ TRANCHE** (1/5 vốn/ngày, không tự do lịch) | ⚠️ HẠ CẤP sau QA G4 2026-08-30: repro M7 bit-exact 40/40 (harness SẠCH) nhưng crash-strip FAIL ở đo trung thực (M7 median-offset −0.067, tranche −0.051; M8 tranche −0.197; M8 rớt luật đóng băng ở median → KILL-by-rule, giữ trong monitor gộp chỉ như tham chiếu); top-20 ngày = 104-111% pnl, dồn 3 cụm meme-event (n_eff≈3-4); funding LÀM HẠI (long leg trả 13%/yr); trạng thái backtest = **YẾU — tail-cluster bet**. Moderator-prereg 2026-08-30 chốt cơ chế: KHÔNG phải tier (rổ HL = Binance rank~19), KHÔNG phải alt-season chung; nhãn đúng = "bet regime bull/hồi-phục, CHẾT TRONG GẤU SÂU" (M8 TRAIN âm dồn H24-36@2020); nhánh mom14 2-chu-kỳ = phần lớn momentum trá hình (resid {mom7,mom1} +0.14) | chấm THÁNG trên **BLEND 50/50 hai sổ tranche** (PM quyết 2026-08-30 — một số duy nhất, không có tự do chọn chân; corr tranche 0.611 = một-bet chính thức), baseline 2026-08-30. Note banding-speed: 41.7% turnover của nhánh upfrac là TIE-CHURN (21 giá trị rời rạc) — nếu có ngày lên Tier-2 phải phá tie/cố định cỡ chân trước | promote (bar nâng): 12mo forward tranche net ≥ 0.8 VÀ forward crash-strip > 0 → G4+Tier-2; kill: 6mo < −0.5 |
| (M8 riêng — ĐÃ GỘP vào dòng trên) | — | QA offset-debt trả xong: battery 5/5 @offset-0 → 4/5 @median, (b) dương DUY NHẤT ở offset 0 → KILL-by-frozen-rule như tag độc lập | — | — |
| M6 | Post-crash bounce 3d, CHỈ event hệ-thống trong band H18-24 | chờ H18-24 chu kỳ 2028; ⚠️ CHƯA CÓ SỔ (event_study chỉ sinh CAR theo ô) — phải PREREG dựng book TRƯỚC 2029 nếu không tới band cũng không chấm được | ~2029-10 → 2030-04 | occurrence thứ 3; caveat 1/38 ô + red-team T1 note: H18-24 short-flip cùng-sự-thật, chấm chung cửa sổ |
| **M9** | VN index-add (mua ADD close A+1 → bán close E−1; thoát DROP tại công bố) | mỗi kỳ review VN30 (1/7) + VNDIAMOND (4/10) + VNFINLEAD (1/7); kỳ đầu **VNDIAMOND 10/2026** (công bố ~2026-10-19, ETF cơ cấu T6 2026-10-30, hiệu lực 2026-11-02) | từ 2026-10 | ghi 3 số/kỳ: volratio E−1 (kỳ vọng >1,5), BHAR A+1→E−1 vs control (kỳ vọng +2%), BHAR E+1→E+20 (kỳ vọng âm); sau 4 kỳ cùng dấu + n_ADD ≥ 15 → mở lại G3 với ngân sách DSR đúng (7j); kill: 4 kỳ liên tiếp BHAR ≤ 0 |
| **M10** ($0, quan sát) | Kỳ FTSE Vietnam 09/2026 (công bố 05/09: thêm MCH/TCX/VPL; loại 21 mã) — dự đoán ĐÓNG BĂNG từ vn-foreign-index-add: volume phiên cơ cấu 18/09 spike 1,5–1,8× KÈM giá đi ngang/giảm; DROP tiếp tục âm tới 18/09 | phiên cơ cấu **18/09/2026**, hiệu lực 21/09; kế: MV 09/2026 ≈ công bố 12/09 → cơ cấu 18/09; MSCI 11/2026 ≈ 11–12/11 → cơ cấu ≈ 27/11; FTSE 12/2026 công bố 04/12 → cơ cấu 18/12 | ghi volratio + AR phiên cơ cấu cho ADD/DROP; KHÔNG có sổ, KHÔNG nâng hạng — chỉ kiểm dự đoán "cầu ép không nhích giá" |
| **M11** ($0, forward-only signal) | vn-value-financials V1: tercile B/M rẻ nhất trong rổ tài chính PIT top-150 (min pool 12), EW, rebalance quý, vs (a) null cùng rổ/cùng số lượng, (b) rổ tài chính EW, (c) VN-Index TR | từ quý 2026-09 (baseline `current_state.csv` 2026-08-28) | ghi mỗi quý: excess vs null, vs rổ, vs index; promote chỉ khi 8 quý forward (2 năm) excess-vs-null > 0 với z ≥ 2 và DD ≤ rổ → mở PREREG sổ; kill: 4 quý liên tiếp ≤ null. KHÔNG có danh sách mua cho user (BAR-A trượt) |
| (cũ) | R1 dispersion-gate xsmom · R2 halving sizing-prior · funding-panic · cross-venue carry | như đã đăng ký ở graveyard-regime-review | — | — |

⚠️ CAVEAT M7+M8 bổ sung (altseason-lens 2026-08-30): "cùng một bet" XÁC NHẬN ở tầng
regime — cả hai dồn premium vào mùa alt-on (M7 +2.18/+0.74, M8 +3.08/+0.88) dù corr daily
chỉ 0.571 → khi chấm forward, M7+M8 đếm là MỘT bằng chứng, không phải hai; sizing tương lai
(nếu có) coi như một sổ. Đối chứng 2 chu kỳ: mom14-h5 Binance có alt-on premium = 0
(D −0.07) → premium alt-on của M7 KHÔNG phải luật chung, thêm bằng chứng "2024-regime bet".

⚠️ CAVEAT chung M7+M8 (delisting-anatomy 2026-08-30): panel HL-native MÙ VÒNG ĐỜI
(0 coin delist trong universe) → chân long hưởng survivorship bias hệ thống; backtest
+1.21/+1.28 là CẬN TRÊN. Forward-scoring không bị bias này (panel refresh thấy coin chết
theo thời gian thực) — thêm một lý do forward là trọng tài duy nhất. Việc Data: dựng
universe HL theo thời gian từ archive meta.

Ghi chú deflation (chống tự lừa, từ phase-lens FINDINGS): 41 tag thô → chỉ ~4-6 câu chuyện
độc lập; 18/41 tag mirror là "tốt-mọi-nơi" chứ không phase-local; mọi câu chuyện `side`
chết cấu trúc (không tồn tại episode side ≥60 ngày trong 6.5 năm). Suspect đến từ ~200
look factory + 544 look lens trên cùng dữ liệu → không tag nào có giá trị thống kê
độc lập; giá trị duy nhất nằm ở occurrence TƯƠNG LAI.
