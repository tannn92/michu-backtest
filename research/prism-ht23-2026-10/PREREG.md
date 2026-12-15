# H-T2 + H-T3 — pre-register (2026-10-18, viết TRƯỚC khi có số)

Nguồn: `../prism-2026-09/TV-VISUAL-READ.md` §5. Ngày 18/10 user yêu cầu "test nốt". H-T3 vốn chỉ chạy khi H-T1 có tín
hiệu POC (H-T1 không có, xem `../prism-ht1-2026-10/FINDINGS.md`); lần này chạy **theo yêu cầu của user** và được ghi
rõ như vậy. File này chốt các chỗ §5 còn để mở.

## Chung
- **Data:** 73 perp Binance của `prism-claims-2026-09` (`hlbot/signals/prism_claims.py`, klines rare-setups).
  - 1D là frame primary, đúng frame của tác giả. 4h là frame phụ, giữ nguyên mọi tham số tính theo số bar.
  - Window 2020-01-01 → 2026-08-31. TRAIN ≤ 2023, TEST ≥ 2024. Majors: BTC, ETH, SOL, XRP.
  - Phí 5 bps/side + funding.
- **Histogram:** dùng **time-at-price**, vì legend của TV ghi "Time node / Time peak". Tính bằng `PC._range_matrix`:
  bin log 1% (1D) hoặc 0,5% (4h), đếm số bar có [low, high] phủ bin, trên cửa sổ **89 bar [t−88, t]** (Auto ≈ 89,
  theo TV-VISUAL-READ §1).
- **Node:** bin i là đỉnh node khi T_i > 0, T_i = max của ±2 bin, và T_i ≥ 1,5 × bg_i. bg_i = trung bình T trên các
  bin [i−8, i−2] ∪ [i+2, i+8].
  - **Extent** của node là dải bin liền nhau quanh đỉnh có T ≥ 0,5 × T_đỉnh. Nếu extent của hai node chồng nhau thì
    gộp lại, giữ đỉnh cao hơn.
  - **Thin:** T_i ≤ 0,3 × median(T của các bin khác 0 trong cửa sổ).

## H-T2 — bậc thang node mỏng dần → fade về mép gần của node liền dưới
**Ladder UP tại bar t:**
1. close(t) nằm trong extent của node cao nhất N_top, và không có node nào phía trên N_top.
2. Gọi N_b là node liền dưới N_top, N_c là node liền dưới N_b. Kích thước đỉnh thoả T(N_c) > T(N_b) > T(N_top), và
   T(N_top) ≤ 0,5 × T(N_b).
3. Trong khoảng giữa mép trên của N_b và mép dưới của N_top có ≥ 3 bin Thin liên tiếp.

DOWN là mirror: N_top là node thấp nhất, kích thước giảm dần theo chiều xuống.

**Target** = mép gần của N_b: mép trên với UP, mép dưới với DOWN. Mỗi hướng chỉ lấy event đầu tiên trong cửa sổ 10 bar.

**(A) Standalone book:**
- Fade (UP → SHORT). Vào lệnh ở open của bar kế tiếp.
- Stop = max(high[t−9..t]) + 0,35 ATR (mirror cho DOWN). Time stop 40 bar.
- Engine là `run_book` của prism-claims: stop xét trước target, gap thì khớp ở open. Không cho chồng lệnh trên cùng
  symbol.

Đo:
- **Rate:** tỉ lệ chạm target trong 40 bar, so với N-dist (bar ngẫu nhiên cùng trạng thái SMA200, cùng period, mức
  giả cùng khoảng cách ATR, 200 lần rút; dùng `draw_null` "N2").
- **Book:** expR so với book-null cùng geometry (bar ngẫu nhiên cùng trạng thái, cùng s_atr/d_atr). So thêm với
  STAIR price-only: chọn θ ∈ {1; 1,5; 2; 3} có số lệnh gần nhất trên FULL.

**(B) Nested trên C1 V0** (đây là trial theo §5): lấy các signal V0 (k ≥ 3), giữ geometry C1 (target POC(E2), stop
trên E3). Chia hai nhóm: ladder cùng hướng là true hoặc false tại t. Đo lift = expR(true) − expR(false) và expR(true) −
expR(toàn bộ V0).

**Tiêu chí (1D, cho từng phần A và B):**
- **A PASS:** expR net > 0 ở cả TRAIN và TEST, lift so với book-null có CI > 0 trên FULL, expR > STAIR, n ≥ 30.
- **A KILL:** lift so với book-null ≤ 0 hoặc expR ≤ 0 trên FULL.
- **B PASS:** lift(true − false) > 0 với CI > 0 trên FULL, và lift > 0 ở cả TRAIN lẫn TEST.
- **B KILL:** lift ≤ 0 trên FULL. Nếu n(true) < 15 thì B là **N-BLOCKED**.
- Các trường hợp còn lại là INCONCLUSIVE. Frame 4h chỉ dùng để đọc.

## H-T3 — mức Unaccepted theo MỨC GIÁ → giá quay lại?
**Mức Unaccepted tại t:** bin i trong cửa sổ 89 bar thoả cả bốn điều kiện:
- bin là Thin;
- có ít nhất 1 bar phủ bin trong cửa sổ;
- số close nằm trong bin ≤ 1;
- bar gần nhất phủ bin cách t ≥ 10 bar.

**Event:** lấy mẫu t mỗi 10 bar (t mod 10 = 0) để giảm phụ thuộc. Mỗi phía (trên và dưới close) lấy mức Unaccepted
gần nhất có khoảng cách 1–6 ATR. Level = tâm bin.

**Outcome:** chạm level (low ≤ L ≤ high) trong **40 bar**. Báo cáo thêm 20 bar.

**Control:**
- **N-dist (primary):** `draw_null` "N2" với touch=True, cùng khoảng cách có dấu.
- **Revisited (phụ):** bin cùng phía, không Thin, có ≥ 2 close trong cửa sổ, khoảng cách cách d của event không quá
  0,5 ATR (lấy bin gần d nhất). Nếu không có bin nào như vậy thì event không có control này.

**Tiêu chí (1D), giống C3/C4:**
- **PASS:** lift so với N-dist ≥ +10 pp, với CI > 0 ở cả TRAIN và TEST.
- **KILL:** lift trên FULL < +3 pp hoặc CI chứa 0.
- Còn lại là INCONCLUSIVE.

**CI:** bootstrap theo cụm symbol, 2.000 lần.
