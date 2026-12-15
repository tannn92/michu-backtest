# HANDOFF — đọc PRISM trên TradingView bằng Claude in Chrome (2026-10-18)

Phiên mới đọc file này trước. Trả lời user bằng tiếng Việt.

## Bối cảnh: đã xong, đã commit
- `research/prism-2026-09/TV-VISUAL-READ.md` (commit 652a8f6): đọc chart PRISM gốc của I_Cant_Trade. Gồm Bar Replay
  BTC 03/09 và ZEC 22/09, chế độ D3, trạng thái ngày 18/10, so với port, và pre-register H-T1/H-T2/H-T3.
- `research/prism-alts-2026-10/` (FINDINGS.md, run.py, fetch.py, results.csv, phase_fwd.csv): chạy lại PRISM book trên
  HYPE/SOL/XRP/DOGE/ADA/SUI/AVAX/LINK/ENA/ZEC. Kết quả: **không ô nào vượt null**, L1 1d n=0, nhãn phase không phân
  tách hướng (Markdown fwd20 +5,6% > Markup +2,6%).
- Kết luận chung: phần cơ học hoá của sách không có edge. Chưa test cách tác giả đọc tay: H-T1 (naked POC quý làm
  target) và H-T2 (bậc thang node mỏng dần).
- Trạng thái port ngày 17/10: BTC và ZEC đều **phase NA**.
  - BTC: ribbon tăng, giá trong Dragon 80,8–83k, EMA89 77,4k, money flow tháng 8→9→10 là +0,51 → +0,03 → −0,02.
  - ZEC: giá dưới Dragon 1.188–1.308, EMA89 ~1.033, money flow tháng 10 −0,49.

## Ràng buộc (user đặt)
- Chỉ đọc: không đặt lệnh, không tạo alert, không đổi cài đặt tài khoản TradingView ngoài chart layout đang dùng, không
  đăng/like/bình luận gì.
- Gặp popup trả phí hoặc giới hạn indicator của gói free thì **dừng lại hỏi**. User đã tắt ad blocker cho tradingview.
  Toast quảng cáo nhỏ có nút X thì đóng được.
- Chưa đăng nhập thì dừng lại hỏi, không tự nhập mật khẩu.
- Commit: chỉ commit file mình tạo, dùng pathspec `git commit -- <file>`, không `add -A`, không stash. Thư mục `scratch/`
  bị gitignore.

## Trạng thái TradingView (layout `GK7j2VXz`, chưa lưu)
- Chart: `https://www.tradingview.com/chart/GK7j2VXz/?symbol=BINANCE%3ABTCUSDT.P&interval=1D`. Tài khoản Basic, đã
  đăng nhập.
- Đã có PRISM của I_Cant_Trade (`/v/vYShF5Qh/`), input `1, Auto, 40, 3, Auto, Bottom left, small, 3000`. D3 hiện **tắt**.
- Đã chỉnh trong phiên cũ (layout chưa lưu, tab mới có thể đã mất các chỉnh này):
  - Setup B.1: tắt Body/Borders/Wick ở Chart Settings → Symbol.
  - Ẩn Buy/Sell ở Settings → Trading vì nó che dashboard.
  - Kiểm tra lại các chỉnh trên ở tab mới.
- Có thay đổi chưa lưu nên **navigate sẽ bị chặn bởi dialog "Leave site?"**. Đổi symbol bằng JS:
  `TradingViewApi.activeChart().setSymbol('BINANCE:ZECUSDT.P')`.
- Bar Replay: nút Replay → dropdown "Select bar" → "Date…" → gõ `YYYY-MM-DD` → Select. Nến cuối hiển thị là ngày
  **trước** ngày chọn. Thoát bằng nút X → bỏ tick "Save this replay" (kiểm tra bằng zoom vì checkbox hay bị toggle
  ngược) → Leave.
- Bật D3: legend PRISM → bánh răng → Inputs → "Enable D3" → Ok. Khi bật D3, VA chuyển sang theo quý, histogram tính
  theo bracket 3 ngày.

## Kỹ thuật đọc số chính xác (JS, chỉ đọc)
Chạy qua `javascript_tool`. Khi tab mới tải lại thì phải định nghĩa lại các hàm này.
```js
window.__hx=c=>{c=c>>>0;const a=(c>>>24)&255,b=(c>>>16)&255,g=(c>>>8)&255,r=c&255;
  return [r,g,b].map(v=>v.toString(16).padStart(2,'0')).join('')+'/'+a.toString(16)}; // màu ABGR
// study: TradingViewApi.activeChart().chartModel().dataSources().find(x=>x.metaInfo&&x.metaInfo().description==='PRISM')
// primitive: [...[...s.graphics().dwglines().values()][0].values()][0]._primitiveById.values()   (tương tự dwgboxes)
// bảng:      [...[...s.graphics().dwgtablecells().values()][0].values()]   (dashboard = table có ô 'drift')
// bar:       chartModel().mainSeries().bars(): lastIndex(), valueAt(i) = [ts,o,h,l,c,v]; x của primitive = index bar
```
Các hàm `__dump2('meta'|'prof')` và `__dash()` đầy đủ nằm trong transcript phiên cũ. Cách dựng: trục profile = đường
dọc có x lớn nhất; hàng profile = box có `right === axisX` (xám `7a6b5a`, stub delta xanh `00e073`/đỏ `ff0641`); VA =
đường ngang có `x2-x1 ≥ 5` (VAH/VAL w1, POC w2; sol/dot/dsh); mark = đường ngang ngắn tại axisX (Thin) và axisX+9
(rail).

Màu legend: Thin `7fd4e8`, Absorption `886aff`, Unaccepted `ff4fa3`, Single print `7fd4e8` (w2 trên rail), Revisited
`e8f0f7`. Kết quả extension có thể bị cắt nếu chuỗi dài hơn ~900 ký tự hoặc mảng dài hơn 100 phần tử, nên trả về mảng
ngắn hoặc chia theo slice.

## Việc mở / gợi ý tiếp
1. Test H-T1 (naked POC quý/tháng làm target) và H-T2 (lọc C1 V0 bằng điều kiện node giảm dần + vacuum) theo
   pre-register trong TV-VISUAL-READ §5. Null bắt buộc: mức ngẫu nhiên cùng khoảng cách ATR, và POC đã bị chạm.
2. Ghi phát hiện "dotted VA = ngoài 5 chu kỳ, không phải mẫu mỏng" vào `DISCLOSURES.md`, nếu user đồng ý.
3. Theo dõi forward trong `author_calls.json` (ZEC TP 1.000 vẫn mở). Có thể thêm checkpoint kịch bản BTC (giữ 77k) /
   ZEC (giữ ~1.033).
4. Ảnh và dump ở `research/prism-2026-09/scratch/tv/` (gitignore). Chỉ `git add -f` khi user yêu cầu.
