# TV-INDICATOR-CHECK — đối chiếu port `prism.py` với indicator PRISM gốc trên TradingView (2026-10-18)

Nguồn: script `PRISM` của I_Cant_Trade (`/script/vYShF5Qh-PRISM/`, `PUB;d3e40e27553947418fb38445a119ff71`,
v2, đăng 19/08/2026). Script **protected** (`script_access=2`) → không có Pine source; đọc được
metaInfo công khai (pine-facade `translate/.../last`: inputs + default, tên plot, cảnh báo compiler)
và ảnh chart chính chủ (CME:BTC1! 1D, 19/08/2026). Session không có browser tool → không thao tác
UI TradingView; mọi thứ dưới đây lấy từ metadata + ảnh.

## 1. Ribbon — port ĐÚNG tham số (xác nhận số học)

Plot: `Trend`, `Scout`, `Dragon High`, `Dragon Low` (4 lời gọi `ta.ema`). Đọc pixel 4 đường ở bar
cuối của ảnh rồi khớp với EMA trên BTC=F (Yahoo, bar 19/08 dở dang ~66.000):

| đường trên ảnh | giá đọc | EMA khớp nhất | sai số |
|---|---|---|---|
| xám (Scout) | 75.631 | EMA**200**(close) = 75.682 (199 = 75.630) | <0,1% |
| cam (Trend) | 67.926 | EMA**89**(close) = 67.930 | 4$ |
| teal trên (Dragon High) | 65.447 | EMA**34**(high) = 65.456 | 9$ |
| teal dưới (Dragon Low) | 63.605 | EMA**34**(low) = 63.638 | 33$ |

→ Sách không cho số, nhưng indicator dùng đúng 34(H/L)/89/200 như `Params` đã giả định (ESSENCE §1 R).

## 2. Các input công khai (default)

- VSA: **một** ngưỡng duy nhất "strong-bar threshold (log robust-z)" = 1,0 (0,5–4). Port dùng
  robust-z **tuyến tính** (median/MAD, sàn 10%). Đo lại trên BTC/ETH/SOL 1d+4h: log-z làm
  Harmony −30%, Absorption −70%, Dead +2pp, còn **quiet (họ nến vào lệnh L1) trùng 100%** (biến đổi
  đơn điệu không đổi dấu so với median). → không đổi kết luận KILL/PARKED; không chạy lại harness.
- Profile: "Window length (brackets)" Auto/34/89/200 bar (port: 120 bar); histogram rộng 40 bar.
- "Calendar period" Auto/Day/Week/Month/Quarter — ảnh 1D cho thấy band VA **theo tháng** (= port).
- "Enable D3": chế độ nến 3 ngày, chỉ trên 1D → khớp ghi nhận tác giả giao dịch 1d/3d/1w
  (commit b1cb1cd); sách B.4 coi nến gộp là "chế độ phân tích riêng".
- Dashboard (ảnh): `drift (ATR)` (dịch VA chuẩn hoá theo ATR; port chuẩn hoá theo bề rộng band),
  `rotation` (+% in), `vol@time`, `delta (… in VA)`, `VA / range`, `time in VA (med …)`. Port có
  displacement/rotation/money-flow; **không có** delta, VA/range, time-in-VA — sách 6.4 nói các dòng
  này là bối cảnh đọc, không phải điều kiện entry ch.11, nên không phải lỗ hổng của port.
- Alert duy nhất (B.7): giá quay lại test ranh giới vùng giá sau khi nhảy qua (back-up/LPS) — là ô
  L3-LPS của campaign (1d LONG KILL 1, n=379).

## 3. Kết luận

Port tham số trung thành hơn dự kiến (ribbon khớp tới vài $, chu kỳ tháng khớp, nến vào lệnh bất biến
với log-z). Mở indicator không cho ra rule cơ học mới nào; phần "edge" nếu có nằm ở cách tác giả
**đọc tay** VA/POC/delta trên 1d/3d/1w — đúng chỗ sách nói "không phải hệ thống bấm nút". Theo dõi
tiếp bằng sổ `author_calls.json` (BTC 04/09: TP 87k chạm 21/09, sát stop ~45$; ZEC 23/09: đang mở).
