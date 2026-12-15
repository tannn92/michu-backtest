# WYCKOFF-COHORTS-2026-08 — S2-SOS-long trên 2 cohort mới

**VERDICT (theo frozen judgment rule, PREREG §7): `PROMISING` — cohort-stability 2/3.**
**ADJUDICATION FLAG (bắt buộc đọc kèm): tiền đề "3 cohort độc lập" của chính luật đó ĐÃ BỊ**
**BÁC BỎ bằng check pre-declared. Cohort độc lập thật sự chỉ có 1 (C2) và nó = NO-EVIDENCE**
**với DẤU ÂM ở mức thanh khoản quyết định. PM adjudicate; đừng đọc "2/3" như 2 lần lặp lại.**

*Campaign: cohort-extension của item PARKED `research/opus5-sweep-2026-08/wyckoff-pristine/`.
Pre-reg `PREREG.txt` đóng băng TRƯỚC mọi con số. Detector `research/wyckoff_swing_test.py`
import zero-edit; định nghĩa S2-SOS-long kế thừa nguyên văn từ `research/wyckoff-swing-prereg.md`
§"Mechanical definitions" → "S2 — SOS + LPS (Phase-D long)" (code `wyckoff_swing_test.py:208-218`).
Accounting kế thừa nguyên văn: **6.5 bps/side = taker 4.5 + slippage 2.0, tính CẢ HAI chiều**
(`wyckoff_swing_test.py:108`), full-notional, 1 vị thế/symbol, R = |entry − stop|. Tier-1
event-study. Bằng chứng: `cohorts.py`, `out_run.txt`, `results.csv`, `per_event_new_cohorts.csv`.*

## 1. Kết quả decisive — S2_sos long, cell B (flat state), guard $1M, NET

| Cohort | mô tả | n | PF gross | PF net | expR net | Sharpe_ann | class (§7) |
|---|---|--:|--:|--:|--:|--:|---|
| **C0** | 682 Binance perp (cohort cũ, RE-DERIVED) | **150** | 1.90 | 1.84 | **+0.545** | +1.15 | POSITIVE |
| **C1** | Binance listing ≥2024-01-01, ≥180 bar (384 coin đủ điều kiện) | **32** | 2.08 | 2.00 | **+0.641** | +1.10 | POSITIVE |
| **C2** | HL-native panel, ≥180 bar (171 coin đủ điều kiện) | **11** | 0.43 | 0.41 | **−0.493** | −0.82 | NO-EVIDENCE (n<30) |

C0 tái tạo **KHỚP CHÍNH XÁC** số đã công bố (n=150, PFn 1.84, expRn +0.545 —
`wyckoff-pristine/out_run1.txt`). Đây là abort-check pre-declared: nếu lệch, campaign dừng.

## 2. Câu hỏi được giao: "S2-SOS chỉ ăn tiền ở nơi trend-overlay FLAT" — tái phán xử

Tách pnl theo overlay-state = SMA200 của chính coin (cell A = overlay đang long; cell B =
flat/empty seat), guard $1M, S2_sos long:

| Cohort | **cell B (FLAT)** n / expR_net / PF_g | **cell A (LONG)** n / expR_net / PF_g |
|---|---|---|
| C0 | 150 / **+0.545** / 1.90 | 293 / **−0.024** / 1.04 |
| C1 | 32 / **+0.641** / 2.08 | 29 / **−0.312** / 0.62 |
| C2 | 11 / **−0.493** / 0.43 | 38 / **−0.156** / 0.81 |

- **Nửa "chết ở chỗ overlay đã long" tái hiện 3/3 cohort** (cell A ≤ 0 ở cả ba). Kết luận
  đảo ngược của campaign cũ ("S2 = with-trend continuation redundant với overlay") tiếp tục
  bị bác bỏ — S2 KHÔNG phải bản thưa của trend-overlay.
- **Nửa "ăn tiền ở chỗ overlay flat" tái hiện 2/3**, nhưng chỉ 1 trong 2 lần đó là bằng chứng
  mới (xem §3). Trên cohort độc lập thật (C2) ở ngưỡng thanh khoản quyết định, dấu là ÂM.

## 3. Ba cảnh báo GIẾT sức nặng của "2/3" (mọi cái đều pre-declared hoặc cơ học)

**(a) C1 KHÔNG ĐỘC LẬP — nó là tập con thật sự của C0.** Check pre-declared trong PREREG §3
chạy ra `events not found verbatim in C0 event file: 0/197`. Tức 100% event của C1 đã nằm
sẵn trong 1,016 event của C0. C1 là **lát cắt theo tuổi coin của C0**, không phải replication.
Đếm replication độc lập thực tế: **1** (C2), và C2 = NO-EVIDENCE/âm. Luật §7 do PM giao giả định
3 cohort độc lập; giả định đó sai — số verdict giữ nguyên nhưng ý nghĩa của nó yếu hơn nhiều.

**(b) Phần dương của C2 nằm HOÀN TOÀN DƯỚI đường thanh khoản $1M** (leg no-guard, context-only,
không được tạo verdict theo PREREG §5): cell B / S2 no-guard n=56, expR_net **+0.803**, PF_g 2.37.
Bổ theo đường $1M:

| C2 cell-B S2 | n | expR_net | sum frac_net | #coin |
|---|--:|--:|--:|--:|
| liq30 ≥ $1M | 11 | **−0.493** | −0.086 | 10 |
| liq30 < $1M | 45 | **+1.120** | +2.135 | 34 |

Median liq30 của toàn bộ primary event C2 = **$563k** (chỉ 42% ≥ $1M), so với C1 **$2.62M**
(84% ≥ $1M). Đây là hiệu ứng quy mô sàn, không phải lỗi code: HL alt mỏng hơn Binance.
→ **kill-type 2 (killed-by-costs/fill) cho nhánh HL**: trên sàn ta thực sự giao dịch, edge
flat-state nằm ở vùng không đủ thanh khoản để vào lệnh; ở vùng đủ thanh khoản nó âm.

**(c) Phần dương của C1 nằm HOÀN TOÀN ở B1 (SMA200 chưa tính được), không phải B2.**
C1 @ $1M: B1 n=18 expR_net **+1.169** | B2 n=14 expR_net **−0.037**. B1 = coin dưới ~200 ngày
tuổi → đúng **failure-mode (b) đã khai trong PREREG §2** (young-coin/listing beta trá hình) và
đụng bài học coin-age H23 / listing-drift trong GRAVEYARD. Và B1 **không** tái hiện trên C2 @$1M
(n=6, expR_net −0.523). C0 thì ngược lại — dương ở CẢ HAI (B1 +0.393 n=44, B2 +0.609 n=106).
Cấu trúc bên trong của hai cohort dương KHÔNG giống nhau.

## 4. Phase-breakdown (bắt buộc cho |Sharpe| ≥ 0.7 — chạy VÔ ĐIỀU KIỆN cho cell A+B mọi cohort)

`alpha_lib.halving_band` + `alpha_lib.btc_state` gán nhãn theo ngày entry (btc_state = regime
thị trường từ BTCUSDT, khác với cell = overlay của chính coin). `alpha_lib.phase_stats` nhận
daily-pnl nên không dùng được cho event-study → dùng 2 helper nhãn + aggregate theo trade
(deviation đã khai PREREG §6). Chi tiết đầy đủ trong `out_run.txt`.

- **C0 cell B / S2 (ShA +1.15)**: dương ở **cả 5** halving band (+0.066 … +1.018) và **cả 3**
  btc_state (up +0.610 n=109, down +0.426 n=26, side +0.286 n=15). Đây là cohort broad-based nhất.
- **C1 cell B / S2 (ShA +1.10)**: tiền dồn vào **H06-18@2024** (n=16, +1.170, ShA +1.83); hai band
  còn lại gần phẳng (+0.064 n=4, +0.129 n=12). Theo btc_state: up +1.105 (n=17) gánh, side **âm**
  (−0.141 n=6). → **phase-concentration lặp lại đúng hình dạng đã giết bản cũ**, chỉ đổi nhãn từ
  "toàn bộ lợi nhuận ở 2023-24" sang "H06-18@2024 + btc up".
- **C2 cell B / S2 (ShA −0.82)**: âm ở mọi band có mặt và ở btc_state=up (n=11).

## 5. Một đính chính THẬT cho hồ sơ graveyard (kèm bằng chứng, không phải cứu vớt)

Epitaph cũ ghi "cohort-unstable 1/3". Con số 1/3 đó đo trên **pooled cell B (S1+S2)**. Đo lại
đúng đơn vị verdict hiện tại — **S2 một mình trong cell B, C0, $1M** — year-thirds là:

| C0 cell-B S2 theo năm entry | n | expR_net | PF_g |
|---|--:|--:|--:|
| 2020-2022 | 12 | −0.102 | 1.19 |
| 2023-2024 | 82 | **+0.741** | 1.90 |
| 2025-2026 | 56 | **+0.397** | 1.53 |

→ **2/3 third dương**, third âm duy nhất có n=12. "Cohort-unstable 1/3" là tính chất của POOL
(S1_spring kéo xuống: cell B / S1 = −0.060, n=471), **không phải của S2-alone**. Đây là đính chính
của hồ sơ, KHÔNG phải verdict mới — và nó vẫn không tạo ra bằng chứng độc lập nào.

Leave-top-coin-out (diagnostic kế thừa) sống ở cả hai cohort dương: C0 bỏ APEUSDT → n=148,
+0.520 (từ +0.545); C1 bỏ SYSUSDT → n=31, +0.518 (từ +0.641). C1 dùng 26 coin cho 32 trade,
C0 dùng 112 coin cho 150 trade — C1 mỏng nhưng không phải one-coin-carries.

## 6. Trả lời gọn 3 câu hỏi được giao

1. **n signals / cohort (decisive, $1M)**: C0 = 150, C1 = 32, C2 = 11.
   (raw primary long S1+S2 trước guard: C0 1,016 · C1 197 · C2 274.)
2. **flat-state vs long-state pnl / cohort**: bảng §2. Flat +0.545 / +0.641 / −0.493;
   Long −0.024 / −0.312 / −0.156.
3. **cohort-stability count = 2/3** (C0, C1) → **VERDICT = PROMISING** theo luật đóng băng.
   Không KILL vì điều kiện KILL đòi CẢ HAI cohort mới NEGATIVE; C2 chỉ đạt NO-EVIDENCE (n=11 < 30).

## 7. Trạng thái thật + việc kế tiếp (không tự quyết, đề xuất cho PM/QA)

Item **không còn** parked vì "thiếu pristine cohort" — Data đã trả đủ và câu hỏi đã được hỏi.
Nó chuyển sang một blocker mới, sắc hơn và **đo được**:

> Flat-state S2-SOS có trả tiền ở mức thanh khoản THỰC SỰ VÀO ĐƯỢC LỆNH trên sàn ta giao dịch
> (HL) không? Bằng chứng hiện có: n=11, expR_net −0.493. Toàn bộ phần dương của HL nằm dưới
> $563k median/ngày.

Đề xuất (chưa chạy, cần PREREG mới nếu làm): (a) **G4 QA repro độc lập** trước mọi thứ khác —
verdict PROMISING này đứng trên một cohort nested và một n=32; (b) nếu QA qua, đường sống duy
nhất là **forward-only trên HL** với ngưỡng thanh khoản PIT mà Risk/Execution ký được, vì
backtest HL ở mức investable đã cho dấu âm; (c) **điều kiện R1 dispersion-activation trong
epitaph cũ vẫn CHƯA được đáp ứng** — campaign này không hề pre-register PIT activation condition,
nên yêu cầu đó còn nguyên hiệu lực và phải được nhắc lại khi cập nhật registry.

**Không có thay đổi config nào theo sau campaign này. Tier-1 only, chưa engine-validate (Tier-2),
chưa forward (Tier-3). Mainnet OFF.**

## 8. Deviations / disclosures

- **Một lần re-run đã khai báo.** Lần chạy đầu ABORT tại C0 reproduction check (pre-declared):
  `metrics()` của tôi tính PF theo đơn vị frac trong khi harness kế thừa `pristine_test.agg` tính
  PF theo đơn vị **R**. PREREG §1 (kế thừa nguyên văn) thắng dấu ngoặc của §6 → sửa 1 dòng, chạy
  lại. **C1/C2 chưa hề được tính trong lần abort** (script dừng ngay sau C0), nên không có look
  quyết định nào bị nhìn hai lần. `pf_frac_*` vẫn được ghi trong `results.csv` làm cột phụ,
  không tham gia judgment rule.
- Sharpe cho event-study được ĐỊNH NGHĨA TRƯỚC trong PREREG §6 (`sharpe_ann = mean(R_net)/std(R_net)
  × sqrt(n/years_span)`) và **lạc quan**: trade của các coin khác nhau chồng lấn thời gian và tương
  quan chéo, công thức coi mỗi trade là một cược độc lập. Là số sàng lọc, không phải claim triển khai.
- C2 dùng qv proxy = base_vol × close (HL candle không có quote volume thật) → guard $1M trên C2 là
  proxy của proxy. Đã khai PREREG §3/§5.
- C2 B1 ("SMA200 chưa tính được") lẫn giữa coin còn trẻ và **lịch sử bị cắt cụt do mới list trên HL**.
  Về mặt vận hành B1 vẫn là analog đúng của empty seat (overlay thật sự không giữ được vị thế khi
  coin <200 bar trên sàn ta trade), nhưng không phải phát biểu về đời sống sơ khai của tài sản.
- Post-hoc descriptive (khai báo, không nằm trong budget looks §8): số coin riêng biệt mỗi cell,
  phân bố liq30 của C2/C1, và bổ $1M của C2 cell-B ở §3(b). Đều là mô tả tập event đã sinh ra, không
  phải look mới trên detector.
- Shorts và các family addendum S5/S6: KHÔNG chạy, KHÔNG báo cáo (lock #9 longs-only, lock #1).
  Shorts vẫn chiếm slot vị thế trong sim tuần tự đúng như convention gốc (`pristine_test.py:122`).
