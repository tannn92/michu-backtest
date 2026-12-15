# FINDINGS — wuyx-state (TradingView "Wuyx v2") — 2026-08-30

**Verdict theo luật đóng băng: NULL/KILL cả 18 look — không REPLACE-CANDIDATE, không
HYSTERESIS-NOTE.** Số đầy đủ: `results.csv` + `out_run.txt`.

## Q1 — Wuyx L/F vs SMA200 L/F (franchise-read), daily
- BTC: Wuyx Sh 0.95 / DD −54% vs SMA200 0.98 / −64% → DD tốt hơn nhưng **Sharpe thua** → rớt luật (đòi ≥ cả hai).
- ETH: Wuyx 0.98 / −66% vs SMA200 1.14 / −58% → **thua cả hai**.

## Q2 — Hysteresis có giảm switch không?
Không ở daily: BTC 7.7 vs 8.0 sw/yr (−4%, cần −30%); ETH Wuyx còn switch NHIỀU hơn
(6.5 vs 5.0). SMA200-daily vốn đã ít switch — hysteresis không có gì để tiết kiệm.

## Q3 — Vế short (như alert stop-and-reverse gốc của indicator)
Chết toàn diện, đúng prior: SHORT/FLAT −73%..−89% (Sh −0.13..−0.42) ở MỌI coin × TF;
LONG/SHORT luôn thua LONG/FLAT (BTC daily 0.43 vs 0.95). Ai dùng indicator này đúng như
alert của nó là mang theo vế phá tiền.

## Observation ghi lại (không phải verdict, không hành động)
1. **Ở intraday cùng-TF, hysteresis của Wuyx có giá trị thật**: 1h Wuyx LF thắng SMA200-1h
   LF rõ (BTC 0.88 vs 0.65; ETH 1.19 vs 0.80) với switch ít hơn ~33%. Nhưng so với
   franchise-read chuẩn (SMA200 DAILY) thì chỉ ETH nhỉnh +0.05 Sharpe, suy mạnh 2024+
   (1h ETH: 20-23 +1.64 → 24+ +0.32), và là 1/18 look → không đủ mở gì theo luật.
2. **Phase-breakdown** (luật G2c): cả Wuyx lẫn SMA200 đều là máy "long-in-up"
   (btc_state up +2.0..+2.6 / down âm); H18-24 âm ở CẢ HAI chu kỳ cho cả hai state
   (khớp R2 halving lore); H00-06 sign-flip giữa 2 chu kỳ.
3. BTC daily Wuyx cắt DD tốt hơn SMA200 (−54% vs −64%) — nếu có ngày muốn tối ưu
   DD-reduction của franchise thì đây là data point, nhưng đổi bằng return thấp hơn
   (+691% vs +741%) và không nhất quán trên ETH (−66% vs −58%).

## Kết luận cho user
Indicator = trend-state EMA27/89 với luật flip full-body (Ichimoku chỉ trang trí).
Phần long/flat ≈ franchise đang chạy (đúng dự đoán lớp trend-filter bão hoà,
trend-confluence corr 0.62-0.78); phần stop-and-reverse là vế lỗ. Không có gì để
thay/ghép vào hệ hiện tại. Đóng campaign, 18 look ghi sổ.
