# FINDINGS — hl-native-panel (2026-08-30, fable fork)

## A. Panel (hạ tầng — deliverable chính)
**176/176 coin fetch sạch, 0 lỗi 429** (pacing 1.2s + retrying_post). 175 coin dùng được
(1 coin <60 ngày). Phạm vi: **2023-02-26 → 2026-08-30** (1.282 ngày lịch) — BTC candle
thật đầu tiên của HL là 2023-02-26, khớp docstring hl_collector; lọc n>0 loại candle giả.
Layout: `scratch/hl_klines_1d/<COIN>.json` rows `[ts,o,h,l,c,v_base,qv_proxy=v*c]`
(KHAI BÁO: HL candle không có quote-volume; qv = v×c là proxy cho ADV ranking).
Manifest: `coverage.csv`. Độ sâu: ~3.5 năm, chỉ phủ nửa sau chu kỳ 2020 + chu kỳ 2024
→ đủ cho forward-monitor + sanity check, KHÔNG đủ thay panel Binance 684 làm chuẩn TRAIN.

## B. Transfer-check (PREREG frozen, ~10 look mô tả)

**T1 — Franchise transfer: HOÀN HẢO.** SMA200 L/F kỳ chung 2023-09→2026-08, cost 6.5bps:
BTC HL Sh +1.06/DD −32%/9.8 sw-yr — **trùng Binance đến 2 chữ số thập phân**; ETH +0.75/−38%
trùng hệt. Giá 2 venue bám nhau tuyệt đối ở daily → (a) franchise đọc trend trên data nào
cũng được, (b) khai báo "Binance return làm proxy HL" của H08 được xác nhận đúng.

**T2 — mom7 XS: KHÁC kỳ vọng (điểm đáng chú ý nhất).** HL top-30: **+0.59 full, +0.81
2024+** — vượt bar khai báo |Sh|<0.5. Đối chứng cùng-kỳ cùng-top-30 trên Binance panel:
+0.22/+0.03 → **không phải hiệu ứng kỳ; là hiệu ứng UNIVERSE**: rổ HL-native (coin mới,
meme k-prefix, listing 2023+) có momentum XS dương nơi rổ Binance ≈ 0. Caveat đầy đủ:
1 look, ~2.7 năm, leg ~10 coin, chưa stress phí×1.5/crash-strip/DSR — theo PREREG **không
cấp verdict**; ghi thành **LEAD mới cho registry**: "XS-mom trên universe HL-native" cần
PREREG riêng nếu theo đuổi (giao PM quyết).

**T3 — Listing drift: CHUYỂN GIAO ĐƯỢC.** n=163 listing HL thật; CAR[0,120] excess-vs-EW:
**median −25.8%** (mean −0.9% — bị kéo bởi right-tail winner, đúng cơ chế đã giết
listing-SHORT bên Binance). Cùng dấu với Binance (−14.9%). → coin-age<120d filter (H23)
có cơ sở áp trên HL.

**T4 — clv10_wk sanity cho monitor M1: CÙNG DẤU ✓.** HL: +0.88 full / **+1.14** 2024+
(Binance TEST +1.54). Phase-breakdown lặp lại đúng hình dạng Binance: H06-18@2024 +2.3,
H18-24@2024 +2.2, up-state +1.7 (khác biệt nhỏ: down-state +1.5 trên HL vs ~0 Binance;
side −2.7). Monitor M1/M5 có thể chấm điểm trên panel HL này về sau.

## Khuyến nghị
1. **CHUYỂN panel vào data_store** (layout ParquetStore chuẩn + manifest) và giao Data cron
   refresh tháng — panel HL-native đầu tiên, cần cho mọi forward-monitor chấm điểm trên
   venue thật. Fetch script idempotent, re-run rẻ (~4 phút).
2. Đăng ký LEAD "HL-universe XS-mom" vào ALPHA-INDEX (chưa campaign — chờ PM xếp priority;
   nếu mở thì PREREG phải có: phí ×1.5, crash-strip, so top-20/top-50, DSR, và cơ chế
   giải thích vì sao universe HL khác — thành phần meme/mới hay listing-flow?).
3. Panel KHÔNG thay thế Binance 684 cho TRAIN dài hạn: thiếu 2019-2022 VÀ thiếu delisted-
   khỏi-HL (universe lấy từ funding-dir hiện tại → survivorship-risk riêng của panel này,
   ghi rõ để không dùng sai).
