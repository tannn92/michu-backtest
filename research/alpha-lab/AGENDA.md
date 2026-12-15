# ALPHA LAB — Research Agenda v1 (2026-08-29)

*PM sở hữu. Mỗi mục = HYPOTHESIS, chưa mục nào là alpha cho tới khi qua gate.
Format rút gọn: **Hn — tên** · giả thuyết · cơ chế (Foundation) · data · status.
Status: `READY` (chạy được hôm nay trên panel/store hiện có) · `BLOCKED-DATA` (chờ
forward collectors/backfill) · `FORWARD-ONLY` (chỉ chứng minh bằng dữ liệu tương lai) ·
`IN-FLIGHT` / `LOOSE-END` (alpha-factory đang dở).*

**Multiplicity budget toàn agenda v1: ~110 look Tier-1** (mỗi hypothesis ~2-6 look,
đếm cả 2 chiều). DSR gate G3 dùng số này làm nền khi một family xin promote.

---

## Nhóm 0 — HOÀN TẤT ALPHA-FACTORY 10 — ✅ ĐÓNG 2026-08-29 (H01→H07 xong; 134 look,
## 0 PASS, A1_clv10_wk FORWARD-ONLY; xem `../alpha-factory-2026-08/CAMPAIGN-SUMMARY.md`;
## H28 weekly-horizon được củng cố mạnh — mọi near-pass đều ở hold tuần)

- **H01 — ohlc-geometry adjudication** `LOOSE-END` · Hai weekly winner (A1_clv10_wk TEST
  1.54, A6_nearhigh_wk 1.43) đang treo vì cột corr_mom/beta trống → tính đủ gate G1+G2
  (đặc biệt resid_sharpe — nearhigh nghi là momentum trá hình) + DSR với n_trials = toàn
  family. **Việc giá trị nhất hiện tại của cả Lab.**
- **H02 — beta-structure** `IN-FLIGHT` · chạy harness đã viết (BAB, beta-migration,
  low-corr-BTC, corr-instability, idio-share, beta-asymmetry) · cơ chế: leverage-constraint
  premium (BAB) & crowding · panel 684 · 14 look.
- **H03 — vol-dynamics** `IN-FLIGHT` · volratio/volofvol/parkinson/voltrend/volmrd/avolcorr ·
  cơ chế: vol clustering + vol-risk-premium XS · 12+ look.
- **H04 — sign-patterns** `READY` (PREREG đóng băng, chưa có code) · upfrac/streak/entropy ·
  cơ chế: behavioral over/underreaction biểu hiện qua chuỗi dấu, trực giao độ lớn return.
- **H05 — jump-response** `READY` (PREREG frozen) · post-jump continuation vs reversal,
  jump = |ret|>2σ60 · cơ chế: liquidation-cascade overshoot → snapback, vs information jump → drift.
- **H06 — funding-dynamics** `READY` (PREREG frozen; CHỈ derivatives — level đã chết) ·
  funding delta/acceleration/dispersion/funding-vol trên proxy Binance premium hoặc HL store ·
  cơ chế: funding = giá của crowding; THAY ĐỔI crowding có thông tin, mức thì không.
- **H07 — interactions** `READY` (PREREG frozen; double-sorts đã khai báo) · funding×mom,
  OI-proxy×vol, size×mọi-thứ · kỷ luật forking-paths là sản phẩm chính.

## Nhóm A — Funding/OI trên dữ liệu HL THẬT (không proxy)

- **H08 — HL−Binance funding spread carry** ✅ ĐÓNG 2026-08-30 (0/10 KILL — carry THẬT nhưng
  PRICED: thu funding mất 2× bên giá; xem `h08-funding-spread-2026-08/`) · H1 của hl-funding-divergence là
  phenomenon THẬT (HL richer 13/14 coin, +1.4-8.9%/yr, half-life 1.4-3.4d) nhưng chưa từng
  test thành sổ XS có cost đầy đủ 2 chân · cơ chế: segmented demand giữa 2 venue ·
  funding/hyperliquid + funding-throttle scratch (Binance mới) · lưu ý kill-type-3 risk.
- **H09 — XS funding-Δ trên HL 174 coin** ⛔ ĐÓNG-HƯỚNG 2026-08-30 (luật research-memory: 3
  funding-kill liên tiếp — funding-dynamics 0/16, H08 0/10 gồm cả level trên HL thật; backfill
  đã XONG 176 coin nên data sẵn, nhưng chỉ mở lại với cơ chế thật sự mới) · biến thể H06 chạy thẳng trên funding HL
  (sau khi backfill resume xong thì range đủ 2023-05→) · khác H06: venue thật, coin thật sẽ trade.
- **H10 — funding-vol như risk factor XS** `READY` · coin có funding biến động cao = crowding
  bất ổn → risk premium hay avoid-list? · funding HL store.
- **H11 — funding extreme CONDITIONED trend-state** `READY` · funding-throttle chết vì
  unconditional overlay trên franchise; câu hỏi mới: XS long coin funding-âm-sâu CHỈ khi
  SMA200-flat (trả tiền vào 42% ngày franchise ngồi không — "empty seat") · graveyard-check:
  khác funding-throttle (overlay) và funding-panic (self-gating, monitor đang chờ trigger).
- **H12 — OI-shock & OI/price divergence** `BLOCKED-DATA` (ctx-foundation 2026-08-30: cần
  90d dù power nói 19d — 19d không chạy nổi crash-strip; features+outcome cùng lưới ctx;
  ⚠️ prior lab NGƯỢC vế đảo chiều — dump-continues ×4) · burst ~2-6/coin/ngày, độc lập chéo coin.
- **H13 — premium HL** `BLOCKED-DATA + ĐÃ THU HẸP BẰNG CƠ HỌC` (ctx-foundation): premium =
  hàm cơ học impact px; ngoài giờ-ghim ≡ funding level (CẤM); chỉ 2 trục còn thông tin:
  pinned-hours (58%) + quỹ đạo trong-giờ · cần 180d, trần FORWARD-WATCH, mô hình hai phần
  (68% quan sát = 0), gate pinned_h, rổ ~35 coin decile-spread thấp.

## Nhóm B — Microstructure forward (alpha của quý sau; đầu tư = BẢO TRÌ COLLECTOR)

- **H14 — taker-flow imbalance → 5-15min return** `BLOCKED-DATA` (power-analysis 2026-08-30:
  cần 45-101d @5min; horizon 1h ĐÃ BỎ — cần 1.5-3.3 năm; mở khoá ~2026-11→2027-01) · cơ chế:
  informed flow tự tương quan ngắn hạn; caveat adverse-selection rsi2; gate hit-rate phải kèm lift.
- **H15 — large-print detection** `BLOCKED-DATA` · phân phối trade-size dịch chuyển trước
  move? whale prints trên HL là public (buyer/seller addr!) — lợi thế dữ liệu độc nhất của HL.
- **H16 — repeat-address flow** `BLOCKED-DATA` · HL trades có địa chỉ 2 bên · REDESIGN
  2026-08-30 (foundation study): per-address ranking BẤT KHẢ THI (Bonferroni + churn; nhóm
  dày nhất = market maker → học ngược dấu); thiết kế đúng = PERSISTENCE m=1 + loại MM trước
  khi xếp hạng; cần ~61-136d · KHÔNG venue nào khác free cái này.
- **H17 — L2 depth imbalance** `BLOCKED-DATA` + collector đang TẮT · bid/ask depth lệch →
  return ngắn hạn; đồng thời là chìa khoá certify maker-fill (rsi2 door mở lại).
- **H18 — cross-venue lead Binance-spot-CVD → HL perp** `READY một phần` (effort store BTC
  4h/1d từ 2020) · lead-lag venue: spot dẫn perp? · graveyard-check: khác BTC→alt leadlag
  (asset-level, đã chết); đây là venue-level cùng asset.

## Nhóm C — Regime & conditioning (trên tài sản đã có)

- **H19 — dispersion-gate xsmom (R1)** `FORWARD-ONLY` đã pre-registered · chỉ hành động
  qua forward-paper tại cửa sổ high-dispersion kế tiếp · monitor $0 đang chạy.
- **H20 — halving sizing-prior (R2)** `FORWARD-ONLY` · PASS-AS-PRIOR duy nhất của sweep;
  0.5×f tháng 18-24 post-halving; binds Oct-2029 · không đổi config.
- **H21 — vol-regime conditioning của XS mom** `READY` · mom chỉ trả tiền ở low-vol? ·
  per-regime breakdown giờ là chuẩn G2c — chạy như phân tích phụ trên mọi family, không campaign riêng.
- **H22 — horizon ladder XS mom** ✅ ĐÓNG 2026-08-30 (map 36 look: momentum không sống nhất
  quán ở horizon nào; benchmark neutralization → {mom7, mom1}; `h22-mom-structure-2026-08/`) · 1/3/7/14/30d formation × 1/5/10d hold, đếm look
  trung thực (30 look) · cơ chế: echo/reversal structure crypto khác equities ·
  graveyard-check: mom7 benchmark TRAIN 0.15/TEST 0.12 → kỳ vọng null, giá trị = map cấu trúc
  để các family khác neutralize đúng horizon.
- **H23 — coin-age <120d làm filter phổ quát** `READY` · listing-drift để lại: drift âm
  listing-specific 120d đầu · test như OVERLAY trên mọi sổ XS pass-G1 (không phải alpha riêng).
- **H24 — "trả tiền khi franchise flat"** `READY` · meta-screen: mọi alpha qua G1 tự động
  báo cáo pnl split theo SMA200-state (chuẩn G2c, cột có sẵn trong lib roadmap).

## Nhóm D — XS chưa khai thác trên panel hiện có

- **H25 — XS short-term reversal (1-3d)** ✅ TRẢ LỜI BỞI H22 2026-08-30 (F1/F3 map: reversal
  net âm mọi hold, gross ~0 — chốt chết hẳn với cost thật như dự đoán) · cơ chế: liquidity provision premium ·
  caveat nặng: turnover ~100x/yr, 6.5bps ăn hết — chạy để CHỐT là chết hẳn với cost thật,
  đóng hướng vĩnh viễn (hiện graveyard mới có XS-reversal zero-info từ fable ideas).
- **H26 — ADV-rank migration (attention)** ✅ ĐÓNG ANSWERED-BY-PROXY 2026-08-30 (A5_advrank
  chết cả 2 chiều + A3_ats_delta20 của H29 cũng chết — attention đo 2 cách đều không có
  filter-value chứng minh được khi chưa có sổ XS host) · VN cho thấy attention-screen =
  NEGATIVE alpha (đã replicate ở volume-liquidity A5 KILL cả 2 chiều) → test lần cuối như
  SHORT-side filter (loại coin đang lên hạng ADV nhanh khỏi long leg) rồi đóng.
- **H27 — range/ATR compression XS** ✅ ĐÓNG ANSWERED-BY-PROXY 2026-08-30 (họ hàng gần nhất
  đều chết: vol-dynamics A1_volratio 0/2 + ohlc A3_quiet 0/2 — XS vol-timing daily không có) · graveyard-check: compression-breakout (TS,
  timing) đã chết vì symmetric expansion; câu hỏi XS khác: coin compressed CÓ out/underperform
  coin expanded? (cross-sectional vol-timing, không phải breakout).
- **H28 — weekly-horizon re-run của các family cũ** `READY` · quan sát: mọi tín hiệu gần-pass
  đều ở hold=5 (ohlc weekly, amihud weekly đỡ chết hơn) → hypothesis: alpha crypto XS tồn tại
  ở tuần, chết ở ngày vì cost · re-run các near-miss với hold=5/10 như MỘT campaign đếm look đàng hoàng.
- **H29 — trades-count (không phải volume) như liquidity proxy** ✅ ĐÓNG 2026-08-30 (0/12 KILL
  — level = size-tilt pha loãng, ratio = tail-luck; `h29-trade-size-2026-08/`) · panel có cột
  `trades` chưa ai dùng: avg trade size = qvol/trades → retail vs whale mix XS · cơ chế:
  retail-dominated coin overpriced (lottery demand).
- **H30 — OHLC gap structure** `READY` · overnight không tồn tại ở crypto nhưng daily-close
  anchoring (UTC roll) có thể tạo pattern quanh 00:00 UTC · graveyard-check: session-structure
  hourly đã chết — đây là daily-anchor khác góc; chỉ mở nếu H07 interactions gợi ý; priority thấp.

## Nhóm E — Portfolio & meta (không phải alpha đơn lẻ)

- **H31 — corr matrix mọi pnl PROMISING+** `READY` · dựng `registry/pnl/` + báo cáo corr
  quý · điều kiện tiên quyết cho mọi quyết định "alpha thứ N có đáng thêm?".
- **H32 — ensemble rule đóng băng trước** `READY` · ensemble-prereg đã có khung; cập nhật
  khi có ≥2 component qua G3.
- **H33 — capacity study HL** `BLOCKED-DATA nhẹ` · từ ctx dayNtlVlm + L2: sổ XS top-50 chịu
  được bao nhiêu USD trước khi impact > edge? Trả lời trước khi mơ live XS.

## ĐÃ CHẾT — CẤM MỞ LẠI NẾU KHÔNG CÓ TRIGGER MỚI (grep GRAVEYARD trước khi thêm hypothesis)

funding-LEVEL ranking (carry) · mechanical PA (Brooks/Volman/Wyckoff 15m intraday) ·
BTC→alt lead-lag · session/time-of-day hourly · calendar/halving-TIMING (sizing-prior thì
FORWARD-ONLY) · F&G/sentiment overlay · breadth/dispersion overlay (trừ R1 forward) ·
MR-post-ETF · dual-momentum TS×XS · risk-parity basket construction · funding-fade
directional · Coinbase premium (ETH; BTC thin-lead future-only) · Amihud illiquidity
premium · dump-on-volume reversal · path/drawdown geometry (momentum trá hình) ·
listing-drift SHORT (right-tail) · XS funding-carry curated · residual-xsmom equity-style ·
VN momentum/reversal/low-vol · onchain DefiLlama layer · compression-breakout TS ·
funding-throttle overlay · rsi2-maker (chờ L2 mới mở) · attention/ADV-rank long-side · **TOÀN BỘ LANE CHỌN MÃ CỔ PHIẾU VN** (ĐÓNG 2026-09-05: 18 campaign, sổ 0/8; chỉ còn forward M9/M10/M11 + luật tay; xem ALPHA-INDEX) · **VN composite BCTC làm SỔ** (ĐÓNG 2026-09-04: overlay chỉ số 0/12 + kiểm soát DD trên sổ 0/8; composite giữ làm TÍN HIỆU lọc; lead còn lại `vn-value-financials` cần PREREG riêng).

---

## Trình tự thực thi đề xuất (PM phân công qua bus)

1. ✅ 2026-08-29 — **H01** adjudicated (A1_clv10_wk FORWARD-ONLY, registry đã ghi).
2. ✅ 2026-08-29 — **H02-H07** chạy xong: 10/10 family đóng, 134 look, 0 PASS
   (`CAMPAIGN-SUMMARY.md`). H04-H07 chạy trên `alpha_lib` (schema thống nhất hoạt động).
3. **KẾ TIẾP — Data lane** (giao S1): resume funding backfill HL + refresh panel klines
   + bật lại L2 cadence an toàn (mở khoá H09-H17).
4. **KẾ TIẾP — campaign mới**: ưu tiên theo meta-conclusion: (a) **H28 weekly-horizon**
   PREREG mới (được củng cố mạnh nhất — mọi near-pass đều ở hold tuần); (b) **H08**
   HL−Binance funding spread thành sổ có phí đủ; (c) H22/H29 trên panel sẵn. Mỗi campaign
   một PREREG mới, budget look khai báo trước, GRAVEYARD-check bắt buộc.
