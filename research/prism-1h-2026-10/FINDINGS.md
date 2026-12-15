# prism-1h-2026-10 — PRISM book trên khung 1h (2026-10-18)

**Câu hỏi của user:** khung D có quá ít signal (L1 1d n=0), vậy xuống khung thấp thì sao?
**Cách làm:** dùng nguyên `research/prism-2026-09/harness.py` + `prism.py` (freeze), chỉ thêm phần bắt buộc cho
khung mới, khai báo trước khi xem kết quả:
- Thêm "1h" vào TF_MS/BARS_PER_DAY.
- Step bin profile của 1h = 0,0025, tức step 4h (0,005) × √(1h/4h). Đây cùng logic với khi chuyển 1d→4h.
- Giữ nguyên các phần còn lại: profile_bars=120 (= 5 ngày trên 1h), context phase/VA/cycle theo ngày, CAP=250 bar,
  stop/target của sách. Null: N2 = vào ngẫu nhiên trong cùng phase ngày, N3 = vào ngẫu nhiên trong cùng trạng thái
  SMA200, 200 lần rút.
- NET = 5 bps/side + funding. Có thêm cột gross (fee 0).

Universe là Binance perp đến 17/10/2026: BTC, ETH, HYPE, SOL, XRP, DOGE, ADA, SUI, AVAX, LINK, ENA, ZEC (POOL 12).
Chạy lại: `python fetch.py && python run.py`, mất khoảng 1 phút. Kết quả nằm trong `results.csv`.
Ghi chú: 1h có thể khác TradingView. Trên TV, PRISM ở 1h vẽ VA theo **ngày**, còn port giữ VA/phase theo ngày làm
context và profile 120 bar trên signal frame.

## Kết quả POOL (E1 = exit của sách, FULL 2020–10/2026)

| look | LONG | SHORT |
|---|---|---|
| L1 ch.11 | n=31, −0,24R so với N2 −0,14 / N3 +0,01 | **n=61, +0,60R so với N2 −0,04 (p 0,025) / N3 −0,07 (p 0,01)** |
| L2 | n=86, +0,21R so với N2 +0,34 / N3 +0,16 | n=161, −0,39R so với N2 −0,17 / N3 −0,04 |
| L3 | n=772, +0,25R so với N2 +0,18 / N3 +0,23 | n=691, −0,29R so với N2 −0,15 / N3 −0,06 |

- Đúng là **có nhiều signal hơn**: L3 có 1.463 lệnh, so với 380 lệnh ở 4h và 57 lệnh ở 1d. L1 vẫn hiếm (92 lệnh) vì
  entry này bị khoá theo phase ngày.
- **L3, ô có n lớn nhất, không vượt null.** LONG +0,25R chỉ là beta, vì null cùng SMA200 cũng được +0,23R. SHORT thua
  cả hai null.
- L3 LONG E2 thắng null (p 0,025/0,015) nhưng **net ≈ −0,02R**. Nghĩa là nó chỉ ít lỗ hơn vào ngẫu nhiên, không tạo
  ra tiền. OOS 2026 là −0,13R.

## Ô duy nhất qua null: L1 SHORT E1 (+0,60R, n=61). Không robust

- **Lợi nhuận đến từ đuôi xổ số.** Hit rate 34%. 5 lệnh thắng 6,8–11,2R (LINK 08/2024, ADA 11/2025, BTC 02/2022,
  ENA 12/2025, SUI 11/2025) đóng góp 42,1R, trong khi tổng là 36,6R. **Bỏ 5 lệnh đó thì 56 lệnh còn lại = −0,10R.**
  Bỏ top 3 thì còn +0,15R.
- **Theo năm:** 2022 +0,07 (n=20), 2024 +3,17 (n=7), 2025 +0,88 (n=24), **2026 −0,85 (n=9, thua cả 9)**. OOS 2026 có
  p null 0,995.
- **Lệnh trùng nhau:** nhiều lệnh vào cùng giờ trên nhiều coin (13/07/2022 có 4 coin, 10–11/04/2025 có 6 lệnh), nên
  số quan sát độc lập ít hơn n (46 ngày riêng biệt).
- **Đa so sánh:** có 12 ô primary × 2 exit. p 0,01–0,025 ở một ô không qua được Bonferroni (khoảng 0,24).
- Bản chất là short theo trend ở các chân giảm lớn (2022, Q3-2024, cuối 2025), thắng nhờ vài lần sập kéo dài. Không
  có bằng chứng là entry bắt được điểm nào đặc biệt.

## Verdict

Hạ xuống 1h thì **signal nhiều hơn nhưng edge vẫn không có**. Ô có n lớn (L3) không vượt null. Ô duy nhất qua null
(L1 SHORT) nằm trong vài lệnh thắng đuôi, gãy hoàn toàn ở 2026. Không đưa vào forward. Kết luận giống 1d/4h và giống
bài học cơ học hoá PA ở khung thấp trước đây.
H-T1/H-T2 (cách tác giả đọc tay naked POC / node bậc thang) vẫn chưa được test.
