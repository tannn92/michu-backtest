# H-T1 — naked POC chu kỳ lớn làm target: pre-register (2026-10-18, viết TRƯỚC khi có số)

Nguồn: `../prism-2026-09/TV-VISUAL-READ.md` §5, H-T1, rút ra từ lệnh BTC 04/09 của tác giả. File này chốt các chỗ §5 để
mở. Viết xong mới viết code, chưa nhìn số nào.

## Hai frame (cùng một rule)
| | **F-D (primary, đúng §5)** | **F-H (user yêu cầu 18/10)** |
|---|---|---|
| signal bar | 1D | 1h |
| chu kỳ POC | **quý** (UTC lịch) — nested: tháng | **ngày** UTC (giống TV PRISM ở 1h vẽ VA ngày) — nested: tuần ISO |
| profile của chu kỳ | bar 1D trong quý | bar 1h trong ngày |
| bin log-price | 0,010 | 0,0025 |
| universe | 73 perp của `prism-2026-09` (Binance, tới 31/08/2026) | 12 coin của `prism-1h-2026-10` (tới 17/10/2026) |
| majors | BTC, ETH, SOL, XRP | như bên trái |

**Profile/POC:** khối lượng mỗi bar chia đều cho các bin log nằm trong [low, high]. POC là tâm của bin lớn nhất.
Chu kỳ chỉ dùng được sau khi đã đóng hẳn.
**Naked:** P chưa bị chạm, tức không có bar nào có low ≤ P ≤ high, tính từ bar đầu sau khi chu kỳ đóng tới bar t
(gồm cả t).

## Setup tại bar t (LONG; SHORT là mirror), chỉ dùng dữ liệu ≤ t
1. L = POC của chu kỳ gần nhất đã đóng. Trong 10 bar [t−9, t] có ≥ 2 bar thoả low < L − 0,25·ATR14 và close ≥ L.
2. close(t) > max(high[t−10..t−1]), tức phá range 10 bar.
3. Có P = POC của một chu kỳ đã đóng, naked, nằm trên close(t) và cách close 2–8·ATR. Nếu có nhiều P thì lấy **P gần
   nhất**.

Lệnh: vào ở close(t). Stop = min(low[t−10..t−1]) − 0,35·ATR. TP = P − 0,1·ATR. Time stop 60 bar, thoát ở close. Nếu
một bar chạm cả stop lẫn TP thì tính là **stop** (bảo thủ). Mỗi hướng chỉ lấy event đầu tiên trong mỗi cửa sổ 10 bar.
Biến thể L = max(POC chu kỳ, VAH chu kỳ trước) **không chạy**, vì §5 coi nó là tuỳ chọn và không đủ trial budget.

## Đo
R = (exit − entry)/(entry − stop) sau khi trừ phí 5 bps/side và funding Binance. Báo cáo cùng P(TP trước stop).
- **N-dist (bắt buộc a):** 200 bar ngẫu nhiên t' cùng symbol, cùng period, cùng trạng thái SMA200(1D). Pseudo-target
  đặt cùng khoảng cách d·ATR, stop dùng cùng rule range 10 bar. Đây là null đã KILL C3/C4.
- **N-touched (bắt buộc b):** cùng setup 1+2, nhưng P là POC chu kỳ đã đóng **đã bị chạm**, cách 2–8 ATR (lấy gần
  nhất). Đây là trade thật, cùng exit. Control này tách riêng tác dụng của "naked".
- **N-setup (phụ):** cùng bar setup của book, nhưng target là mức ngẫu nhiên đều trong 2–8 ATR (200 lần rút). Control
  này hỏi: mức POC cụ thể có tốt hơn một mức bất kỳ cùng khoảng cách hay không.

## Tiêu chí (cho từng frame, cho chu kỳ primary)
**PASS** cần thoả cả bốn:
1. expR net > 0 ở cả TRAIN (2020–2023) và TEST (2024 → hết data).
2. Lift so với N-dist > 0 với bootstrap 95% CI > 0 trên FULL.
3. Lift so với N-touched > 0.
4. n_book ≥ 30 trên FULL.

**KILL** nếu lift so với N-dist ≤ 0, hoặc expR net ≤ 0 trên FULL. Còn lại là INCONCLUSIVE. Biến thể nested chỉ
dùng để đọc, không thể cứu một primary đã KILL.
Trial budget: 2 frame × 2 chu kỳ × 2 hướng = 8 ô, báo cáo đủ cả 8.
