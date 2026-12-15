# PREREG-CHECKLIST — bổ sung bắt buộc khi viết pre-registration (từ QA blind-repro 2026-08-30)

Nguồn: `research/strategy-qa/qa-sign-patterns/VERDICT.md` (G4 đầu tiên của Lab —
14/16 bit-identical, 2 lệch = 1 chỗ mơ hồ). Mọi PREREG mới phải khai rõ:

1. **Pool của mọi thống kê XS**: median/mean/rank tính trên FULL PANEL hay chỉ MEMBERS
   (PIT top-50)? — chỗ đã gây lệch A4_upfrac_cond. Mặc định lab: MEMBERS.
2. **"Weekly" = số nguyên ngày cụ thể** (5 hay 7): TRAIN Sharpe lệch đáng kể giữa hai cách.
   Mặc định lab: hold=5 (trading-week convention của alpha_lib); ghi rõ nếu dùng 7.
3. **"Best-N theo TRAIN"** phải nêu pool chiều: trong-chiều-declared hay gộp cả mirror.
   Mặc định lab: theo chiều declared.
4. **Return ngày gap** (coin mất dữ liệu giữa chừng): include/exclude. Mặc định: theo
   alpha_lib (member đòi ret.notna()).
5. **Ngày return = 0** trong các thống kê dấu: quy ước sign(0) = −1 hay 0. Khai rõ.
6. **Mọi claim hit-rate/precision BẮT BUỘC kèm base-rate nhóm chứng + LIFT** (bài học
   delisting-anatomy 2026-08-30: hit-rate 88.5% pass gate đóng băng trong khi lift 0.84×
   — filter thực chất phản tác dụng; gate kiểu "hit-rate ≥ X%" mà không có control là gate hỏng).
7a. **Nhãn regime/state phải SHIFT-1** khi áp lên pnl (red-team 2026-08-30: nhãn close_t
   gán cho pnl ăn ret_t = rò rỉ đồng thời; alpha_lib.btc_state đã tự shift từ nay).
7b. **Cấm `np.nansum` trần trên cửa sổ event cố định** — bắt buộc min_obs + báo số event
   bị truncate (T2: 2/79 event NaN-truncated làm −8.6% thay vì −6.7%).
7c. **Hằng số phí phải khai KÍCH THƯỚC LỆNH**; universe vượt top-30 HL → dùng vector
   phí per-coin (coin trung vị HL = 16.4bps/side = 2.5× hằng số 6.5).
7d. **Sổ DIRECTIONAL (overlay/long-flat) ở Tier-1 PHẢI book funding, và dùng funding HL
   cho thứ sẽ chạy HL** (HL đắt 2× Binance: BTC long −12.77%/yr vs −6.46%). Sổ L/S
   dollar-neutral ít nhạy hơn nhưng vẫn phải báo funding-share.
7e. **Gate sign-consistency phải có DẢI CHẾT**: |TRAIN| < 0.3 → `TRAIN-INCONCLUSIVE`
   (không pass/fail trên knife-edge — moderator-prereg: pass giả ở TRAIN +0.031 trong khi
   ô mạnh hơn fail ở −0.068, sd nhiễu TRAIN là 0.31).
7f. **Trích null-distribution chuẩn khi kết luận**: baseline zero-info là ÂM
   (−0.18..−0.43 tuỳ tier), trần nhiễu ~+0.7..+1.1 gross ở 78 look — số nguồn:
   `moderator-prereg-2026-08/null_control.py`.
7g. **Crash-strip phải đọc so với NULL đã crash-strip, không so với 0** (vn-graveyard-transfer
   2026-09-02): bỏ top-20 ngày làm sổ long-only ngẫu nhiên mất trung bình −3.98%/yr → đọc
   "stripped > 0" giết cả look trung thực. Kèm: ZERO-LINE PHẢI ĐO THEO UNIVERSE — VN quintile
   20 mã vs rổ EW 100 mã = −3.3..−3.8%/yr (5× số −0.71% của pool HOSE); chấm 0 sinh kill giả.
7h. **Mọi expectancy tính theo R PHẢI kèm đơn vị TIỀN (bps/lệnh, %/yr compound)** (wyckoff-vn-panel
   2026-09-03: +0.861R nhưng +42bps/lệnh, +0.27%/yr — R nhỏ hơn biên độ 1 phiên làm R-metric vô nghĩa).
7i. **Friction làm strategy TỐT LÊN (khoá T+2, hoãn stop, fill trễ) phải chạy BRACKET fill LOW/OPEN/CLOSE**;
   đầu dưới ≤ 0 → không certify được (lặp bài học rsi2-maker: fill model = bracket, không phải bound).
7j. **Ngân sách DSR phải đếm TRIAL ĐỘC LẬP, không đếm tập con lồng nhau của cùng event-set**
   (vn-index-add 2026-09-03: 20 'trial' = subset của 91 event → var_across_trials phồng, sr0 giả cao,
   DSR 0,24 dù PSR 0,998). Khai n_trials = số look khác nhau về SIGNAL/UNIVERSE, và báo cả 2 cách.
7k. **Null/zero-line PHẢI KHỚP TURNOVER của sổ** (vn-pead 2026-09-04): null "bốc ngẫu nhiên rồi vẽ lại mỗi rebalance"
   quay 85,5×/yr trong khi sổ event chỉ 17,8×/yr → null gánh ~13pp/yr phí ảo, sổ CHẾT (TEST −2,3%/yr vs null sửa) vẫn in
   BAR-A 4/4. Null đúng = bốc TẠI THỜI ĐIỂM VÀO LỆNH của sổ, giữ cùng thời gian nắm giữ; FINDINGS phải báo turnover
   của null cạnh turnover của sổ. 7g chặn KILL giả; 7k chặn PASS giả. Kèm: tỷ số control giá thuần (G2g) chỉ có nghĩa
   khi gap > 0 — gap âm thì ghi "không chấm được", không được in pass.
7l. **Biến "sự kiện" phải chứng minh nó KHÔNG phải là NGÀY trước khi chạy tiền** (vn-earnings-timeliness 2026-09-04):
   đo sd của biến TRONG ô (phiên tín hiệu × kỳ sự kiện) — nếu ~0 thì biến là hàm của ngày và zero-line BẮT BUỘC là null
   CÙNG NGÀY khớp turnover (không phải rổ, không phải cùng tuần). Kèm báo "sổ ôm bao nhiêu % ứng viên cùng ngày"
   (98,9% = không có chọn lọc). Chạy được trước khi đóng băng PREREG, tốn 5 phút, và đã tiên đoán đúng verdict.
   (7g chặn KILL giả · 7k chặn PASS giả do turnover · 7l chặn PASS giả do LỊCH.)
7. **Panel HL-native hiện MÙ VÒNG ĐỜI** (universe từ funding store coin-sống, n delisting = 0)
   → mọi PREREG dùng nó phải khai survivorship-caveat cho chân LONG, cho tới khi Data dựng
   universe theo thời gian từ archive meta.

Ghi chú alpha_lib từ cùng audit (đã biết, nhắc để khỏi trích dẫn sai):
- `resid_sharpe`: beta fit toàn mẫu → diagnostic có nhiễm in-sample nhẹ; dùng làm
  kill-gate OK, KHÔNG trích dẫn như số OOS.
- `ls_returns` hold>1 neo offset tại đầu panel → số weekly đơn lẻ có phase-luck;
  survivor phải báo median-qua-offsets (luật H28, đã chuẩn hoá).
- Không phát hiện look-ahead trong money path (signal-t → shift-1 → earn t+1,
  ADV shift-1, cost tính ngày earn) — verify từng dòng 2026-08-30.
