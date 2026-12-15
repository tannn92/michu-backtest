# prism-alts-2026-10 — PRISM book chạy lại trên bộ alt mới (2026-10-18)

**Câu hỏi của user:** PRISM có "đúng" trên HYPE, SOL, XRP… không?
**Cách làm:** dùng nguyên máy của `research/prism-2026-09/harness.py` (rule đã freeze trong PREREG sha `83738bc9…`), không
chỉnh tham số. Gồm L1/L2/L3 × LONG/SHORT × 1d/4h; exit E1 (stop + invalidation của sách) và E2 (target node/VA). NET =
5 bps/side + funding. Null: **N2** = vào ngẫu nhiên trong cùng phase ngày, **N3** = vào ngẫu nhiên trong cùng trạng
thái SMA200, 200 lần rút.
Data là Binance perp đến 17/10/2026: HYPE (từ 30/05/2025), SOL, XRP, DOGE, ADA, SUI, AVAX, LINK, ENA, ZEC. HYPE chạy
thêm một bản từ Hyperliquid (từ 05/12/2024, cột `HYPEHL`, không gộp vào POOL).
Phần mới so với campaign cũ: HYPE, SUI, ENA chưa từng test, và có thêm dữ liệu 09–10/2026.
Chạy lại: `python fetch.py && python run.py`. Kết quả nằm trong `results.csv` và `phase_fwd.csv`.

## Kết quả (POOL 10 coin, E1, FULL)

| look | 1d LONG | 1d SHORT | 4h LONG | 4h SHORT |
|---|---|---|---|---|
| L1 ch.11 (entry chính của sách) | n=0 | n=0 | n=3, +3,82R (1 lệnh thắng lớn) | n=16, +0,21R so với N2 +0,14 (p 0,34) |
| L2 Re-acc/Re-dist | n=5, −0,47R so với N2 +1,51 | n=5, +0,15R so với N2 −0,34 | n=35, +0,24R so với N2 +0,51 / N3 +0,80 | n=38, −0,32R so với N2 −0,40 |
| L3 Spring/LPS / UT/LPSY | n=40, **−0,82R** so với N2 +1,12 | n=17, −0,17R so với N2 −0,55 | n=222, +0,15R so với N2 +0,45 / N3 +0,94 | n=158, −0,29R so với N2 −0,43 |

- Không ô nào vượt null với n đủ lớn. Ô có n lớn nhất (L3 4h, 222 và 158 lệnh) **thua cả null cùng phase lẫn null
  cùng SMA200**. Exit E2 cho kết quả tương tự (−0,13 … −0,32R ở 4h).
- Theo từng coin (L3 LONG 4h): chỉ SOL (+1,29R so với N3, n=19), AVAX và ENA (n=4) dương. XRP, DOGE, ADA, ZEC âm.
  **HYPE:** Binance n=6, +0,15R; Hyperliquid n=4, −1,07R. Mẫu quá nhỏ, không kết luận được.
- **Entry chính L1 gần như không bao giờ bắn trên 1d** (0 lệnh / 10 coin). Đây đúng là chỗ đã PARKED (n-blocked) ở
  campaign cũ.

## Phase ngày có dự báo hướng không?

Lợi nhuận trung bình 20 ngày tới, theo phase của bar hiện tại (gộp 10 coin, ngày chồng nhau nên chỉ mang tính chỉ báo):

| phase | fwd20 | số ngày |
|---|---|---|
| Accumulation | −1,8% | 1.529 |
| Markup | +2,6% | 721 |
| **Markdown** | **+5,6%** | 2.068 |
| Re-accumulation | +12,4% | 1.883 |
| Distribution / Re-distribution | +2,1% / +2,7% | 465 / 2.426 |
| SMA200 UP / DOWN | +6,9% / +2,7% | 7.157 / 9.416 |
| tất cả | +4,5% | 16.573 |

**Markdown có kết quả 20 ngày tốt hơn Markup.** Nhãn phase không phân tách được hướng, còn kém hơn một bộ lọc SMA200 đơn
giản. Re-accumulation +12,4% là điểm duy nhất nổi bật, nhưng trung bình bị đuôi lớn chi phối (ADA, SOL 2020–21), và
L2-LONG (entry dựng trên phase này) không thắng null.

## Verdict

Không đổi so với `prism-2026-09`: phần **cơ học hoá** của sách không có edge trên alt, kể cả HYPE/SUI/ENA và dữ liệu mới.
Bài test này **không** đo cách tác giả đọc tay VA quý / naked POC / bậc thang node (`../prism-2026-09/TV-VISUAL-READ.md`
H-T1/H-T2). Những giả thuyết đó vẫn chưa được test.
