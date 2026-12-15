# FINDINGS — funding-stamp F11 (PM tự chạy sau khi opus-agent treo step-0) — 2026-08-31

**Verdict: NULL** (luật đóng băng: cần PRE signed-drift ≥ +2bps vs baseline cùng dấu 2 nửa
— thực đo NGƯỢC DẤU mạnh, và cửa sổ POST ≈ 0).

## Số chính (signed = ret × −sign(rate); dương = thuận cơ chế "long-trả bán trước stamp")

| | PRE excess (bps/15m) | t | POST excess | n FULL |
|---|---|---|---|---|
| BTC | **−4.41** (H1 −4.33 / H2 −4.40) | −4.3 | +0.04 (H1 −1.4 / H2 +1.3 đảo dấu) | 336 |
| ETH | **−8.76** (−6.90 / −10.35) | −6.9 | −0.08 | 380 |
| SOL | −9.25 | −2.4 | +0.18 | 29 → BLOCKED-N (2024 ghim gần hết) |

## Diễn giải (quan trọng hơn verdict)

1. **PRE âm mạnh = ĐỒNG NHẤT THỨC, không phải tín hiệu.** Funding print tại stamp H =
   TWAP premium của giờ [H−1h, H) — trùng gần hết cửa sổ PRE. Funding dương cực đoan
   ⟺ giá vừa TĂNG mạnh trong giờ đó. "Drift trước stamp" đo chính nguyên-nhân của print
   (echo identity C1 của ctx-foundation). Thiết kế event trên |rate| ≥ p95 không thể
   tách positioning khỏi cause bằng dữ liệu 15m — cần premium 5-phút intra-hour (ctx,
   BLOCKED-DATA ~180d) để pre-dict print rồi đo drift TRƯỚC cửa sổ TWAP.
2. **POST ≈ 0 mọi coin**: sau stamp cực đoan không có continuation/reversal khai thác
   được (max 1.3bps, đảo dấu 2 nửa, < bar 2bps). Hệ quả execution: KHÔNG cần né/căn
   giờ stamp khi vào lệnh franchise/monitor — một câu trả lời âm hữu ích.
3. SOL: 2024 ghim gần như toàn bộ (0 event H1) — khớp ctx-foundation 58% pinned.

Look: 6 cell chính như khai báo (SOL BLOCKED-N). GRAVEYARD: thêm dòng "funding-stamp
drift 15m — NULL + PRE = identity-artifact"; phiên bản đúng của F11 (predicted-funding
từ premium intra-hour) chờ ctx đủ 180d, trần FORWARD-WATCH.

Ops note: opus-agent gốc treo >12h ở step-0 WebFetch (docs HL), kill 11:06 chưa nhìn số;
step-0 giải bằng evidence nội bộ (true-pnl §B3: stamp rời rạc 57ms sau giờ tròn).
