# SMC protected low → fib 0.71 trên cổ phiếu VN + Mỹ: kết quả (2026-12-11)

Pre-register: `PREREG-STOCKS.md` (sha `4f358133…`, commit `fd1bcb3` trước khi có số). Máy setup = crypto, không đổi.
Chạy lại: `.venv/bin/python research/smc-protected-low-2026-12/run_stocks.py` từ gốc repo (~15 giây sau khi panel đã
cache). Artefact: `results_stocks.csv`, `verdict_stocks.json`, `out_run_stocks.txt`.

**HEADLINE: KILL ở cả hai thị trường.** 6/6 ô verdict KILL (VN k3/k5 LONG, Mỹ 1D/1h LONG/SHORT).

| thị trường | side | n | hit TP | net R [CI mã] | entry ngẫu nhiên cùng bracket | lift [CI mã] | TEST R |
|---|---|---|---|---|---|---|---|
| **VN 1D k=3** (1.587 mã, 2006→2026, 40 bps, T+, sàn) | LONG | 2.375 | 23,2% | **−0,17** [−0,24; −0,09] | −0,01 | **−0,15** [−0,22; −0,08] | −0,16 |
| VN 1D k=5 | LONG | 1.405 | 21,6% | −0,09 | +0,01 | −0,10 [−0,17; −0,01] | −0,08 |
| Mỹ 1D (14 mega-cap, 2016→2026) | LONG | 158 | 39,9% | +0,43 | **+0,77** | **−0,38** [−0,69; −0,14] | +0,33 |
| Mỹ 1D | SHORT | 104 | 21,2% | −0,16 | −0,20 | +0,02 [−0,34; +0,46] | −0,09 |
| Mỹ 1h (2023→2026) | LONG | 176 | 26,1% | −0,06 | +0,27 | **−0,33** [−0,60; −0,10] | −0,17 |
| Mỹ 1h | SHORT | 147 | 23,8% | −0,15 | −0,13 | −0,02 [−0,23; +0,18] | +0,02 |

## Đọc
- **VN: tệ hơn ngẫu nhiên có ý nghĩa.** Mua ngẫu nhiên với cùng SL%/TP% gần hoà (−0,01R); mô hình −0,17R. Rổ VN30 còn
  tệ hơn (lift −0,38). Hit 23% thấp hơn hoà vốn hình học 29%, và SL ở VN lỗ trung bình −1,18R (gap, T+, ngày sàn).
- **Mỹ LONG có lãi (+0,43R) nhưng là beta của 14 mega-cap đã sống sót qua thập kỷ tăng mạnh nhất:** mua ngẫu nhiên
  cùng bracket được +0,77R, tức mô hình kém ngẫu nhiên −0,38R. Thiên lệch sống sót của danh sách mã đã khai báo trước.
- **Sweep → protected low lại không thêm gì:** VN bản không cần sweep +0,08R so với −0,17R (lift_sweep −0,25); Mỹ 1D
  −0,08, Mỹ 1h −0,45. Bỏ order block ở VN: −0,11R, tốt hơn có OB (−0,17R).
- Mỹ mẫu nhỏ (14 mã): CI rộng, nhưng các ô LONG đều âm chắc chắn so với ngẫu nhiên.

## Kết luận
Cùng kết quả với crypto: điều kiện "sweep → protected low → 0,71 + OB" không chọn ra lệnh tốt hơn mua ngẫu nhiên
với cùng SL/TP; trên VN và Mỹ còn chọn ra lệnh **tệ hơn**. Tổng cộng 16/16 ô verdict KILL trên 3 thị trường.
