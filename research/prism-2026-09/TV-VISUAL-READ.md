# TV-VISUAL-READ — đọc chart PRISM gốc trên TradingView (2026-10-18)

Làm qua Claude in Chrome, tài khoản TradingView Basic của user, layout `GK7j2VXz`. Chỉ đọc: không đặt lệnh, không tạo
alert, không đổi cài đặt tài khoản. Bar Replay thoát bằng "Leave", không lưu replay.

- Indicator: `PRISM` của **I_Cant_Trade** (`/v/vYShF5Qh/`, protected, cập nhật 24/08). Input: `1, Auto, 40, 3, Auto,
  Bottom left, small, 3000`.
- Setup theo B.1: Chart Settings → Symbol, tắt Body/Borders/Wick (chỉ còn nến PRISM tự vẽ). Có ẩn thêm nút Buy/Sell
  (Trading tab) vì nó che dashboard. Rhythm/Intensity/Profile/Legend/Dashboard giữ nguyên.
- **Cách đọc số chính xác.** Ngoài ảnh chụp, mình đọc thẳng primitive mà script vẽ ra:
  `TradingViewApi.activeChart().chartModel()` → study PRISM → `graphics()`
  (`dwglines` / `dwgboxes` / `dwgtablecells`). Cách này chỉ đọc state đang render, không đụng tới source protected.
  Màu ở dạng ABGR, ghi lại thành `rrggbb/alpha`. Đối chiếu với legend:
  Thin ▶ `7fd4e8`; rail ▬ gồm Absorption `886aff`, Unaccepted `ff4fa3`, Single print `7fd4e8`, Revisited `e8f0f7`.
- Dữ liệu thô và ảnh nằm trong `scratch/tv/` (`*_dump.txt` + `*.jpg/png`, thư mục bị gitignore).

## 1. Indicator vẽ gì: kết quả quan sát

| Thành phần | Quan sát trên TV | Port `prism.py` / `prism_claims.py` |
|---|---|---|
| Cửa sổ histogram | `Auto` (lựa chọn 34/89/200 "confirmed brackets"). Với ZEC 1D, khoảng giá của profile (442–1705) khớp low/high của **80–100 bar** gần nhất, tức Auto ≈ **89**. Nếu bật D3 thì bracket = các kỳ 3 ngày. | `profile_bars = 120`, ngoài ra có thử 250 |
| Bin giá | Khoảng **80 hàng tuyến tính** trải trên range của cửa sổ (BTC 318$, ZEC ≈15,8$). Ở D3 còn 68–75 hàng. | bin log cố định 1% |
| Delta theo hàng giá | Mỗi hàng có một **stub xanh/đỏ** ở mép histogram = dấu của delta (signed volume) tại mức giá đó. | **Không có.** C2 chỉ có delta proxy theo bar (`pos×v`, cửa sổ 5 bar) |
| Thin | Tick cyan ở mép histogram, có 2 mức đậm (alpha 59 / 8c). | `thin_mult 0.3 × background` (gần tương đương) |
| **Rail trạng thái mức giá** | Cột mark nằm cách histogram 9 bar, gắn với **mức giá** (hàng profile), không gắn với bar: **Single print** (cyan), **Unaccepted** (hồng), **Revisited** (trắng), Absorption (tím, lần đọc này không thấy). Unaccepted/Single print gần như luôn nằm trên hàng Thin. Trạng thái **đổi theo thời gian**, ví dụ ZEC 892–924 là Single print ngày 22/09 nhưng đã thành Unaccepted ngày 18/10, trong khi giá không quay lại vùng này. | C4 định nghĩa **theo bar**: UNACC = bar vol ≥4× & range ≤1 ATR; SP = bar fast/gap. **Khác khái niệm.** |
| VA theo chu kỳ | VAH/VAL nét w1, POC w2. 1D dùng **tháng**; **D3 dùng quý** (Calendar Auto). Kiểu nét: **solid = đúng 5 chu kỳ đã hoàn tất gần nhất**, **dotted = các chu kỳ cũ hơn**, **dashed = chu kỳ đang chạy** (kiểm tra ở 3 thời điểm × 2 mã; ngày 03/09 tháng 9 mới có 3 bar vẫn là dashed chứ không phải dotted). | Monthly, có rule "<15 bar = dotted/thin" (ESSENCE F1). Không có quý. |
| Độ sáng VA | Alpha `e6` / `73` thay đổi theo từng chu kỳ, và **đổi lại khi có chu kỳ mới đóng**: VA tháng 7 của BTC là 73 ngày 03/09 nhưng thành e6 ngày 18/10. Chưa suy ra được rule. | độ sáng = vol so với median 6 chu kỳ trước, chỉ báo cáo; với cách này độ sáng tháng 7 sẽ không đổi |
| Đường cyan trong VA | ZEC tháng 9 có thêm một đường cyan w1 ở **1244**, chạy suốt tháng, nằm bên trong VA 790–1466. Nghi là "saddle" (LVN tách đôi phân phối của tháng). | không có (ESSENCE §5: saddle "not built") |
| Dashboard | `drift (ATR)` có thêm `(W x)`, `rotation x (y% in)`, `vol@time x (Nx)`, `delta x (y in VA)`, `VA / range`, `time in VA x% (med y%)`. Ở D3 các dòng này tính lại. | có displacement/rotation/money-flow; **không có** delta, VA/range, time-in-VA |
| Chế độ D3 | Chỉ chạy trên 1D. Vẽ nến 3 ngày, VA theo quý, histogram theo bracket 3D. | không có |

**Hệ quả với port:**
- Rule "dotted = mẫu mỏng" (F1) **không khớp** với cách indicator vẽ. Dotted ở đây chỉ có nghĩa là "nằm ngoài 5 chu
  kỳ dashboard đang đọc". Rule này chỉ là bộ lọc silence nên không làm đổi verdict cũ, nhưng là một chỗ đọc sai sách
  cần ghi vào DISCLOSURES.
- Port C4 test một khái niệm **khác** với rail của indicator. Vì vậy kết luận KILL C4 chỉ áp dụng cho định nghĩa theo
  bar, chưa áp dụng cho định nghĩa theo mức giá.

## 2. BTC — lệnh long 04/09 (Bar Replay: bar cuối 03/09, C 80.937)

![btc 1D replay](scratch/tv/btc_1d_replay_2026-09-03.jpg) ![btc D3 replay](scratch/tv/btc_d3_replay_2026-09-03.jpg)

- **Giá:** từ 21/08 đến 02/09 đi ngang 75,6–81,5k. Đáy bị đẩy lên quanh 76k ba lần: 23/08 L 75.588, 01/09 L 76.368,
  02/09 L 76.152. Ngày 03/09 bật +4,7% (O 77.300 → C 80.937). Đây chính là câu *"market rejected trades below 76k"*.
- **VA quý (D3, nguồn của chữ "profile D3"):** Q4-2025 VAH 109.815 / VAL 83.638 / **POC 87.788** · Q1-2026
  76.386 / 63.311 / 67.784 · Q2-2026 81.596 / 62.603 / **77.023** · Q3 (đang chạy) 68.378 / 57.514 / 64.224.
  - **"POC ~87k trên profile D3" = POC quý 4/2025 (87.788).** Giá cũng quanh vùng đó: POC tháng 12/2025 là 87.548,
    VAL tháng 1/2026 là 87.373.
  - TP "pre-POC 87k" đặt ngay dưới POC quý. Giá chạm 87.364 ngày 21/09, tức thiếu **424$** là tới POC. Như vậy TP này
    là "chốt trước POC cũ phía trên" đúng nghĩa.
  - Vùng vào lệnh 76–78k = **POC quý 2 (77.023)** cộng VAH quý 1 (76.386). Đáy range đúng nằm trên value cũ.
- **Histogram 1D (cửa sổ ~89 bar):** POC 64,0k (node đáy lớn 62,5–65k). Vùng 76–81k là một node mỏng mới hình thành
  (len 7–10/40), có stub delta **âm** ở 77,5–78,4k. Unaccepted ở 67,5–67,8k và 58,2k. Revisited ở 62,7–64,8k và
  77,1–79,2k.
- **Dashboard 1D tại 03/09:** drift +0,4 (W 0,6) · rotation +0,2 (23% in) · vol@time +0,5 (2x) · delta +0,09
  (+0,13 in VA) · VA/range 79% · time in VA 70% (med 76%). Ở D3: drift +0,1 (W 0,2) · delta −0,03.
- **Cách đọc của tác giả, suy luận lại:** value quý 2 (POC 77k) được giữ, phía dưới bị từ chối. Mục tiêu là POC của
  chu kỳ lớn hơn **chưa được giá quay lại kể từ khi chu kỳ đó đóng** ("naked POC" Q4-2025). Thoát trước POC và trước
  khi delta đổi âm. Không có trường nào trong port biểu diễn được chuỗi "POC chu kỳ cũ phía trên".

## 3. ZEC — "3 vùng 2sided bất tương xứng + buying vacuum" (Bar Replay: bar cuối 22/09, C 1.547)

![zec 1D replay](scratch/tv/zec_1d_replay_2026-09-22.jpg) ![zec D3 replay](scratch/tv/zec_d3_replay_2026-09-22.jpg)

- **3 vùng 2 chiều (theo nến):**
  - A = 789–889, từ 29/08 đến 02/09, 5 bar, vol 1,1–1,6M/bar.
  - B = 1.041–1.298, từ 06/09 đến 15/09, 10 bar, vol 0,9–2,7M.
  - C = 1.420–1.595, từ 17/09 đến 22/09, 6 bar, vol **giảm dần** 3,0 → 2,4 → 1,6 → 1,6 → 1,6 → 1,1M.
  - Từ B sang C giá đi bằng **một bar** (16/09: 1.101 → 1.388), để lại vùng mỏng 1.275–1.420 (len 1–4).
- **Histogram 1D:** node đáy 373–575 (POC 497, len 40) · node A 761–870 (đỉnh 20) · node B 1.088–1.259 (đỉnh 13) ·
  cụm C 1.430–1.554 (đỉnh **7**). **Kích thước node giảm dần khi lên cao (40 → 20 → 13 → 7).** Đây là "bất tương
  xứng" có thể đo được.
  - "Buying vacuum" = khúc mỏng 1.275–1.420 cộng với cụm C quá mỏng so với lượng giá đã đi.
  - Single print ở 614 và 909/925. Revisited ở 505 và 1.189.
  - VA tháng 9 (đang chạy) 840–1.309, POC **1.148**.
- **D3:** 3 node rõ hơn, gồm 393–567 (POC 504), 771–866 (đỉnh 16) và 1.102–1.259 (đỉnh 10); vùng trên 1.432–1.527 chỉ
  len 3–6. VA quý 3 (đang chạy) 1.043 / 392 / 507.
- **Dashboard 1D tại 22/09:** drift +0,9 (W 0,8) · rotation +0,3 (20% in) · vol@time +0,5 (2x) · delta +0,10 (+0,12 in
  VA) · **VA/range 88%** · time in VA 70% (med 73%).
- **Kết quả tới nay:** đỉnh 1.683 (26/09) rồi rơi. Đáy 1.078 (15/10) = **mép dưới node B** (1.088), sau đó bật lên.
  TP ~1.000 chưa chạm. Giá thực tế dừng ở node 2 chiều gần nhất phía dưới (B), chứ chưa xuống "vùng seller mắc bẫy
  ~1.000" (đáy các bar 10–14/09 là 1.041–1.066).

## 4. Trạng thái hiện tại (18/10)

**BTC 1D** (C 81.746). Ảnh: `btc_1d_now_overview.jpg`, `_dashboard.png`, `_profile.png`, `_va_zoom.png`.
- Dashboard: drift **+0,7 (W 0,7)** · rotation 0,0 (24% in) · vol@time +0,1 (1x) · delta +0,01 (+0,01 in VA) ·
  VA/range 70% · time in VA 74% (med 75%).
- VA: Oct (đang chạy, **dashed**) 84.837 / 80.567, POC 83.556. Các tháng 5–9/2026 **solid**: Sep 83.707 / 74.910 /
  77.322, Aug 77.797 / 62.412 / 64.299. Từ tháng 4/2026 trở về trước là **dotted**.
- Profile (62,1–87,6k): POC cửa sổ **77,2k**, node 78–79,6k. Phía trên 81,5–85,4k đa số stub **đỏ** (delta âm).
- Rail:
  - Unaccepted 67,0–67,7k và 75,0–75,3k
  - Single print 73,7–74,0k
  - Revisited 78,2–79,1k · 81,4k · 83,0–84,2k
  - Thin thêm ở 87,1k
  - Không có Absorption.
- **D3:** drift −0,1 (W 0,1) · rotation +0,2 (20% in) · vol@time +0,4 (1x) · delta +0,04 (+0,05 in VA) · VA/range 70% ·
  time in VA 72%. Q3-2026 đã đóng: 78.603 / 57.514 / 64.224. Q4 (đang chạy) 84.995 / 80.863 / 83.519. POC Q4-2025
  87.788 **vẫn chưa bị chạm** (high 87.364). Unaccepted 67,3–67,9k, 74,9k; Single print 73,5–74,2k.

**ZEC 1D** (C 1.148). Ảnh: `zec_1d_now.jpg`, `zec_d3_now.jpg`.
- Dashboard: drift **+1,8 (W 2,5)** · rotation +0,2 (21% in) · vol@time +0,4 (2x) · delta +0,05 (+0,08 in VA) ·
  VA/range 75% · time in VA 65% (med 73%).
- VA: Sep (solid) 1.466 / 790 / POC 1.148, kèm đường cyan 1.244. Oct (dashed) 1.339 / 1.130 / 1.225.
- Profile: node B 1.090–1.247 đã dày lên (len 21–28) và **Revisited** suốt 1.113–1.240. Giá đang ở đúng POC tháng 9.
- Unaccepted 624 · 703 · 734/750 · 892–924. Không có Single print.
- D3: drift +1,3 (W 1,7) · VA/range 58%.

## 5. Giả thuyết pre-register (CHƯA backtest)

Cả ba giả thuyết dùng chung khung của campaign `prism-claims-2026-09`: null = mức ngẫu nhiên cùng khoảng cách ATR
(đây là null đã KILL C3/C4), chia TRAIN/TEST theo thời gian, báo cáo riêng nhóm majors, fee thật.

**H-T1 — naked POC chu kỳ lớn làm target (từ lệnh BTC).** Trạng thái tại bar t (1D, chỉ dùng dữ liệu ≤ t):
1. Có ít nhất 2 bar trong 10 bar gần nhất có low < L − 0,25 ATR nhưng close ≥ L. L = POC của quý gần nhất đã hoàn
   tất (hoặc max(POC quý, VAH quý trước)).
2. Close(t) > high của range 10 bar.
3. Tồn tại P = POC của một quý đã đóng, nằm trên giá, **chưa bị giá chạm kể từ khi quý đó đóng**, và cách giá 2–8
   ATR.

Lệnh: LONG ở close(t), stop = low range − 0,35 ATR, TP = P − 0,1 ATR, time stop 60 bar (mirror cho SHORT).
**Đo:** P(chạm P trước stop) và expR so với (a) mức ngẫu nhiên cùng khoảng cách và (b) POC **đã bị chạm** cùng khoảng
cách. Cả hai control là bắt buộc, vì C3 đã chứng minh "nam châm" thường chỉ là excursion. Biến thể monthly POC là
trial thứ hai (nested). n kỳ vọng nhỏ trên 1D → pool khoảng 40 perp.

**H-T2 — bậc thang node mỏng dần (từ lệnh ZEC).** Trên histogram cửa sổ 89 bar (1D):
1. Có ít nhất 3 node HVN không chồng nhau, xếp bậc theo hướng trend.
2. Kích thước đỉnh node giảm đơn điệu theo hướng trend, với node trên cùng ≤ 0,5 × node liền dưới.
3. Giữa hai node trên cùng có ít nhất 3 hàng Thin liên tiếp (vacuum).
4. Close(t) nằm trong node trên cùng.

Kỳ vọng: giá quay về **mép gần của node liền dưới** trong 40 bar. Mép gần chứ không phải POC/mức thấp hơn, vì ZEC thực
tế dừng ở mép node B. Đây là **bộ lọc lồng trên C1 V0** (1 trial thêm). **Đo:** lift so với C1 V0 không có bộ lọc
(+0,65R, PARKED) và so với staircase price-only (null KILL-4 của C1 4h).

**H-T3 — rail theo mức giá thay cho C4 theo bar.** Mức L là "unaccepted" khi:
1. Hàng profile chứa L là Thin (≤ 0,3 × background).
2. Chỉ có ≤ 1 bar đóng cửa trong hàng đó kể từ lần giá đi qua.
3. Đã qua ≥ 10 bar.

**Đo:** P(chạm L trong 40 bar) so với mức Thin ngẫu nhiên cùng khoảng cách, và so với mức "revisited". Đây là ưu
tiên thấp: C3/C4 đã cho thấy kiểu claim "nam châm" thường zero-info. Chỉ chạy nếu H-T1 cho tín hiệu.

**Không cơ học hoá được trung thực:** rule đổi trạng thái của rail (Single print → Unaccepted mà giá không quay lại), độ
sáng VA, đường cyan "saddle", và cách tác giả cân "delta âm trước POC" để thoát lệnh. Ngưỡng của các phần này nằm trong
source protected; giả thuyết ở trên chỉ là cách đọc gần đúng nhất từ hình.

## 6. Kết luận

- Mở indicator gốc ra **có** cho thêm thông tin so với lần đối chiếu bằng metadata. Hai lệnh công khai của tác giả đều
  là **POC/node của chu kỳ hoặc khung lớn hơn** mà port không biểu diễn:
  - BTC: TP = naked POC của **quý** trên D3.
  - ZEC: bậc thang node có kích thước giảm dần.
- Port lệch indicator ở 4 điểm: cửa sổ (120 so với ~89), delta theo mức giá, rail theo mức giá (thay vì theo bar), và
  VA theo quý/D3. Ngoài ra rule "dotted = mỏng" là đọc sai.
- Mọi điểm trên vẫn chỉ là **n = 2 lệnh**. H-T1/H-T2 là giả thuyết để test, không phải bằng chứng có edge.
