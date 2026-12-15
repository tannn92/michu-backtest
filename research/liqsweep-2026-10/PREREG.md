# Quét thanh khoản → đảo chiều — pre-register (2026-10-21, viết TRƯỚC khi có số)

Giả thuyết của user (21/10): "khi kill hết liquidity thì chart quay đầu". Nghĩa là sau khi giá quét qua vùng
stop/thanh lý dồn ở đỉnh/đáy gần nhất rồi quay lại, giá sẽ đảo chiều.

Dữ liệu thanh lý lịch sử theo mức giá không có bản miễn phí: CoinGlass heatmap là ước tính và API phải trả phí. Vì vậy
test này dùng **proxy giá + volume**. Đây là giới hạn đã biết của test, ghi ở đây trước khi có số.

## Data
- **F-D (primary):** 1D, 73 perp Binance của `../prism-2026-09/scratch` (klines + funding), từ 2020-01-01 → 2026-08-31.
- **F-4 (phụ):** 4h, cùng universe và cùng window.
- **F-H (phụ):** 1h, 12 coin của `../prism-1h-2026-10/scratch` (BTC ETH HYPE SOL XRP DOGE ADA SUI AVAX LINK ENA ZEC),
  từ 2020-01-01 → 2026-10-17.
- TRAIN ≤ 2023, TEST ≥ 2024. Majors: BTC, ETH, SOL, XRP.

## Event (tham số theo frame: N bar lookback, H các horizon, H* là horizon primary)
| frame | N | H | H* |
|---|---|---|---|
| F-D | 20 | 1, 3, 7 | 3 |
| F-4 | 30 | 6, 18, 42 | 18 |
| F-H | 48 | 4, 24, 72 | 24 |

Gọi L = min(low[t−N .. t−1]), U = max(high[t−N .. t−1]), và spike = volume_t ≥ 1,5 × median(volume[t−20 .. t−1]).

- **SWEEP-LOW → LONG:** low_t < L, close_t > L và có spike. Giá đâm thủng đáy N bar rồi đóng nến quay lại trong biên.
- **SWEEP-HIGH → SHORT:** mirror. high_t > U, close_t < U và có spike.
- **Dedupe:** trên cùng coin và cùng side, bỏ event nếu event trước đó cách chưa tới H* bar.
- **Vào/ra lệnh:** vào ở close_t, ra ở close_{t+H}. Net = side × log-return − 10 bps (5 bps/side) − funding theo side
  (long trả funding dương, short nhận).

## Null và control
- **N-rand (null chính):** với mỗi event, lấy trung bình net của 50 bar ngẫu nhiên trên cùng coin, cùng năm, cùng
  trạng thái close so với SMA200 (trên frame đó), cùng side và cùng H. **lift = net_event − net_null** (ghép cặp theo
  event).
- **C-break (control, mô tả):** giá thủng L nhưng close vẫn < L (không reclaim), có spike, vẫn đo theo LONG. Mirror
  cho phía SHORT.
- **C-novol (control, mô tả):** sweep có reclaim nhưng không có spike.
- **CI:** cluster bootstrap theo symbol, 2.000 lần, 95%.

## Tiêu chí (theo từng side, tại H*)
- **PASS:**
  - FULL lift có CI dưới > 0, và
  - TEST lift > 0, và
  - TEST net trung bình > 0, và
  - lift cùng dấu ở majors và alts (nhóm majors chỉ xét khi n ≥ 20).
- **KILL:** FULL lift có CI chứa 0, hoặc TEST lift ≤ 0.
- **INCONCLUSIVE:** các trường hợp còn lại.

Verdict chính là **F-D**. F-4 và F-H chỉ để xem tính nhất quán; một PASS chỉ ở frame phụ không nâng verdict chính.
Biến thể N ∈ {10, 50} của F-D được báo cáo nhưng là EXPLORATORY.
