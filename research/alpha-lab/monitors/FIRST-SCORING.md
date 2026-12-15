# FIRST SCORING — forward-monitor book, 2026-08-30

*Portfolio Constructor (engineer). Hạ tầng: `research/alpha-lab/monitors/score_monitors.py`.
Lần chấm ĐẦU TIÊN: mục tiêu là chứng minh đường ống chạy được và trả lời câu hỏi corr(M7,M8)
mà registry gắn cờ — KHÔNG phải để promote/kill ai.*

Chạy lại (một lệnh, panel dùng nguyên trạng, không refresh gì):

```
PYTHONPATH=. .venv/bin/python research/alpha-lab/monitors/score_monitors.py
        [--dry-run] [--force] [--no-verify]
```

Đầu ra: `monitors/SCORES.csv` (1 dòng/monitor/lần chấm, append, có khoá chống ghi trùng khi
panel chưa refresh) · `monitors/CORR.csv` · `registry/pnl/*.csv`.

> **Đồng bộ với registry ngày 2026-08-30**: file này viết SAU khi PM chốt QA G4 (commit
> `2aed9a6`: M7+M8 GỘP thành một monitor, chấm trên **sổ tranche**, luật G2(e) mới) và red-team
> (`6cad51c`: `alpha_lib.btc_state` chuyển sang **shift-1**). Đường ống đã được sửa theo cả hai.

---

## 1. Dựng lại sổ có TRUNG THỰC không? (self-check tự động mỗi lần chạy)

Đường ống không tin lời mình: mỗi lần chạy nó dựng lại sổ rồi so với con số ĐÃ ĐÓNG BĂNG của
campaign gốc. **16/16 anchor khớp** (ngưỡng |Δ| ≤ 0.03), 1 anchor lệch CÓ CHỦ Ý và được script
gắn nhãn `STALE` kèm lý do:

| Anchor | dựng lại | số đã đóng băng | Δ |
|---|---|---|---|
| M1 legacy TRAIN / TEST | +0.615 / +1.532 | +0.61 / +1.54 (ohlc FINDINGS) | +0.005 / −0.008 |
| M1 **median-offset** TEST | +1.105 | +1.11 | −0.005 |
| M2 mirror H24-36@2024 / @2020 | +2.883 / +0.795 | +2.88 / +0.80 (phase-lens) | +0.003 / −0.005 |
| M3 mirror btc_state=up | +1.915 | +1.71 | **+0.205 → STALE** ⚠️ |
| M7 offset-0 full / B | +1.210 / +1.854 | +1.205 / +1.843 (hl-xsmom) | +0.005 / +0.011 |
| M8 offset-0 TEST / median-offset | +2.120 / +1.270 | +2.137 / +1.28 (hl-universe) | −0.017 / −0.010 |
| **M7 TRANCHE** full / TEST / crash | +1.062 / +1.781 / −0.038 | +1.049 / +1.753 / −0.051 (QA) | +0.013 / +0.028 / +0.013 |
| **M8 TRANCHE** full / TEST / crash | +1.446 / +1.549 / −0.208 | +1.450 / +1.557 / −0.197 (QA) | −0.004 / −0.008 / −0.011 |

Mạnh nhất: sổ M1 dựng lại khớp **bit-exact** với `registry/pnl/ohlc-geometry__A1_clv10_wk.csv`
(max|diff| ≈ 1e-16). Sổ tranche khớp `qa-hl-xsmom/qa_tranche.py` trong 0.03 → implement đúng
`w_blend = mean(5 offset weights)` với turnover tính **trên chính w_blend**, không phải trung
bình pnl 5 offset (hai thứ này khác nhau thật: trung bình-pnl cho ρ và Sharpe khác).

**Anchor STALE (script tự báo, không phải lỗi):** `alpha_lib.btc_state` đã chuyển shift-1
(red-team `6cad51c`). ⇒ **MỌI số `btc_state` của phase-lens đã lỗi thời**, không riêng M3 —
bao gồm cả bảng 6 episode 'up' mà dòng M3 của registry đang dựa vào. Script ghi giá trị mới
(+1.915) làm anchor kể từ nay và in rõ lý do lệch.

**Phát hiện phải khai báo (M1):** sổ M1 là sổ **LEGACY** của `ohlc_alphas.py::run_alpha`
(universe `rank_adv<=50` KHÔNG shift, tercile theo rank thô, chi phí trả sang ngày sau),
**không** phải `alpha_lib.ls_returns` canonical. Cùng tín hiệu chạy qua canonical cho
TRAIN +0.35 / TEST +0.86 thay vì +0.61 / +1.53. File trong `registry/pnl/` là sổ legacy —
nếu ai "chuẩn hoá" M1 sang alpha_lib thì baseline đứt gãy.

Panel: Binance 678 sym × 2545d (2019-09-08 → **2026-08-26**) · HL-native 175 coin × 1281d
(2023-02-26 → **2026-08-29**, đã BỎ candle 2026-08-30 vì lúc chạy mới có ~15/24h volume) ·
funding HL khớp 175 coin · members/day 2025+ ≈ 30.

Phase hôm nay: band **H24-36@2024** (mở 2026-04-20, đóng 2027-04-19) · btc_state **'up'** từ
**2026-08-21** (nhãn shift-1; BTC 64.7k → 78.3k trong 3 ngày, thoát episode 'down' 85 ngày).

---

## 2. SCORES.csv — trạng thái từng monitor

| ID | baseline | panel_end | n_days_new | Sharpe since baseline | cum | status |
|---|---|---|---|---|---|---|
| M1 | 2026-08-01 | 2026-08-26 | 25 | **−4.87** (median-offset) | −8.8% | BASELINE |
| M2 | 2026-04-20 | 2026-08-26 | 128 | **+3.02** (band) | +61.4% | LIVE-BAND |
| M3 | 2026-08-21 | 2026-08-26 | 5 | +8.63 (episode) | +4.6% | BASELINE |
| M4 | — | — | 0 | — | — | DORMANT (H36-48, mở 2027-04-19) — sổ sẵn sàng |
| M5 | — | — | 0 | — | — | DORMANT (H06-18@2028, ~2028-10) — sổ sẵn sàng |
| M6 | — | — | 0 | — | — | DORMANT (H18-24@2028, ~2029-10) — **chưa có sổ**, §7 |
| **M7M8** | 2026-08-30 | 2026-08-29 | 0 | — | — | BASELINE |

Luật hạ tầng đã đóng băng trong script (đề nghị PM phê chuẩn): cửa sổ **(baseline, panel_end]**
— ngày baseline không tính; `n_days_new < 30` → BASELINE, KHÔNG chấm trigger; promote chỉ xét
khi đã trôi ≥365 ngày lịch, kill ≥180; `cum` = lãi kép.

Đọc số:

- **M1 khởi đầu xấu**: 25 ngày đầu median-offset Sharpe −4.87, cum −8.8%. Chưa scoreable
  (n<30) và chưa nói lên gì — nhưng đồng hồ 12 tháng đang chạy, ghi lại để không ai kể lại
  lịch sử theo kiểu khác vào 2027-08.
- **M2 +3.02** trong band (n=128). Anchor phase-lens +2.88 với n=129: chênh vì SCORES bỏ ngày
  baseline 2026-04-20 (ngày đó lỗ). Không phải lệch ngữ nghĩa — self-check dùng đúng mask band
  và khớp +2.883.
- **M3 n=5**: episode 'up' vừa mở 2026-08-21 nên +8.63 vô nghĩa; cả 5 ngày này phase-lens đã
  NHÌN THẤY khi chạy 2026-08-29 → không có ngày forward sạch nào.
- **M7M8 n=0** đúng thiết kế: baseline 2026-08-30 > panel_end 2026-08-29. Dòng baseline tồn tại
  để chứng minh đường ống; tháng sau mới có số.

---

## 3. CORR MATRIX

Daily pnl, overlap chung 2023-05-01 → 2026-08-26, **n = 1214 ngày** (M7/M8 = **sổ tranche**
theo luật G2(e) mới, không phải offset đơn):

| | M1 | M2 | M3 | M7 | M8 | FRANCHISE | REF_mom7 |
|---|---|---|---|---|---|---|---|
| **M1** clv10_wk | 1.000 | 0.038 | 0.051 | 0.230 | 0.178 | −0.065 | 0.080 |
| **M2** postjump mirr | 0.038 | 1.000 | −0.144 | −0.151 | −0.118 | −0.060 | −0.166 |
| **M3** rev5 mirr | 0.051 | −0.144 | 1.000 | 0.210 | 0.124 | −0.060 | **0.819** |
| **M7** mom14 tranche | 0.230 | −0.151 | 0.210 | 1.000 | **0.612** | −0.041 | 0.268 |
| **M8** upfrac20 tranche | 0.178 | −0.118 | 0.124 | **0.612** | 1.000 | −0.013 | 0.157 |
| **FRANCHISE** BTC SMA200 L/F | −0.065 | −0.060 | −0.060 | −0.041 | −0.013 | 1.000 | −0.042 |
| **REF_mom7** Binance | 0.080 | −0.166 | 0.819 | 0.268 | 0.157 | −0.042 | 1.000 |

Chuỗi dài (Binance-only, 2021-01-01 → 2026-08-26, n=2064): M1×M3 0.152 · M1×REF_mom7 0.180 ·
M2×M3 −0.072 · **M3×REF_mom7 0.836** · FRANCHISE×mọi thứ ∈ [−0.058, −0.021].

Ba điều đáng tiền:

1. **FRANCHISE gần trực giao với TẤT CẢ** (|ρ| ≤ 0.065). Đúng thứ lab đang thiếu — mọi monitor
   đều là bet XS dollar-neutral, không phải beta BTC trá hình. Điều này đúng cho CẢ 5 sổ, không
   riêng M1 (ghi chú empty-seat hiện chỉ nói về M1).
2. **M2 là monitor DUY NHẤT âm-tương-quan với momentum** (−0.166) và với M3 (−0.144). Về
   diversification, M2 là ứng viên giá trị nhất trong sổ dù Sharpe nhỏ nhất.
3. **M3 không phải bet độc lập** (§5.2).

---

## 4. corr(M7, M8) — trả lời trực tiếp câu "nghi cùng một bet"

| Phép đo | Giá trị |
|---|---|
| **ρ(pnl) trên SỔ TRANCHE** (phép đo đúng luật G2(e)), HL 2023-05+ n=1281 | **+0.611** |
| ρ(pnl) tranche, chỉ 2025+ (n=606) | **+0.629** |
| ρ(pnl) offset-0 (số altseason-lens đã trích) | +0.571 |
| ρ(pnl) trung bình 5 pnl offset | +0.611 |
| mean XS Spearman(mom14, upfrac20) trong rổ | +0.418 |
| cosine trọng số tranche hàng ngày | +0.397 |
| **% gross ở tên TRÙNG + CÙNG CHIỀU** | **65%** |
| Sharpe tranche: M7 / M8 / 50-50 | +1.04 / **+1.40** / +1.35 |
| resid Sharpe M8 sau khi trừ M7 | +0.97 |
| resid Sharpe M7 sau khi trừ M8 | **+0.23** |

### VERDICT: **MỘT BET.** ρ = **+0.611 > 0.6** — vượt ngưỡng cơ học của chính registry.

Quan trọng: **câu trả lời PHỤ THUỘC vào phép đo, và phép đo đúng luật cho kết quả ngược với
số đang lưu hành.** Trên offset đơn ρ = 0.571 (dưới ngưỡng → "hai bet"); trên **sổ tranche** —
implementation duy nhất không có tự do lịch, và là thứ luật G2(e) mới bắt buộc — ρ = **0.611**
(2025+: 0.629), **vượt ngưỡng**. `altseason-lens` đã kết luận đúng ("một bet") nhưng trích con
số offset-0 0.571 vốn *không ủng hộ* kết luận đó; con số đúng để trích là **0.611**.

Ba đường độc lập cùng chỉ một hướng:
- **Danh mục**: 65% gross ngồi trên đúng cùng coin, cùng chiều; cosine trọng số +0.40.
- **Tín hiệu**: mom14 ("14 ngày qua lời bao nhiêu") và upfrac20 ("20 ngày qua bao nhiêu ngày
  xanh") rank-corr +0.42 — hai cách đo cùng một thứ.
- **Giá trị cộng thêm**: trộn 50/50 cho +1.35, **thấp hơn** M8 một mình (+1.40); residual của
  M7 sau khi trừ M8 chỉ còn **+0.23** (chiều ngược lại M8 vẫn giữ +0.97).

**Đề xuất sizing (Portfolio Constructor):** nếu có ngày nào bet này được cấp vốn → **một rổ
duy nhất**, ngân sách rủi ro đếm là **1 chứ không phải 2**. Trong hai chân, **M8 là chân trội
theo mọi thước đo Sharpe** (tranche +1.45 full / +1.56 TEST vs M7 +1.05/+1.75) — điều này
mâu thuẫn với việc registry giữ M8 "chỉ như tham chiếu" (xem §6b: M8 bị KILL-by-rule vì rớt
luật đóng băng ở median-offset, không phải vì kém). PM cần chốt chân nào là sổ chấm điểm.

---

## 5. HAI CỜ ĐỎ tìm thấy khi dựng lại sổ (chưa có trong registry)

### 5.1 "MIRROR" của phase-lens ĐẢO DẤU CHI PHÍ — không phải sổ thật

phase-lens định nghĩa mirror = `pnl × (−1)`. Vì `pnl = gross − cost·turnover`, mirror thành
`−gross + cost·turnover`: sổ mirror được **HOÀN** 6.5bps/side thay vì trả. Sổ thật (đúng cùng
vị thế, chi phí đúng dấu) = `−gross − cost·turnover` = `mirror − 2·cost·turnover`:

| | Sharpe frozen (mirror) | Sharpe sổ thật | turnover | doanh thu ảo |
|---|---|---|---|---|
| **M2** post_jump_drift, full-sample | +0.365 | +0.161 | 41/yr | 5.3%/yr |
| **M3** rev5rev, full-sample | +1.108 | **+0.130** | 202/yr | **26.3%/yr** |
| **M4** upfrac20, full-sample | −0.28 | **−1.17** | | |
| M2 trong band H24-36@2024 | +3.02 | +2.88 | | |

M2 gần như không bị ảnh hưởng (turnover thấp) — câu chuyện band của nó sống sót. **M3 gần như
chỉ còn artifact** (+1.11 → +0.13). M4 còn tệ hơn. Lỗi này áp cho toàn bộ 18/41 tag mirror của
phase-lens, không riêng monitor. SCORES.csv từ nay ghi cả hai số.

### 5.2 M3 là momentum + trợ cấp chi phí, không phải bet riêng

- corr(M3 mirror, REF_mom7) = **+0.839** (n=2382; chuỗi dài +0.836) — gate G1 đòi
  |corr_mom| < 0.5, M3 vượt gấp rưỡi ngưỡng.
- Full-sample sổ-thật: M3 **+0.130**, residual sau khi trừ mom7 **−0.196** (âm).
- Trong btc_state='up': M3 sổ-thật +0.934, **mom7 ở đúng cửa sổ đó +1.034**, residual +0.131.

**Chuỗi "6 episode up dương" — tính lại (nhãn shift-1 + chi phí đúng dấu):**

| episode | n | frozen | **sổ-thật** | mom7 cùng cửa sổ |
|---|---|---|---|---|
| up#1 2020-04-30..2021-05-19 | 385 | +2.93 | +2.10 | +1.54 |
| up#2 2021-10-02..2021-12-09 | 69 | +1.46 | +0.57 | +1.09 |
| up#3 2023-03-13..2023-08-17 | 158 | +0.95 | **−0.70** | −0.92 |
| up#4 2023-10-21..2024-06-24 | 248 | +0.88 | **−0.43** | +0.38 |
| up#5 2024-10-16..2025-02-26 | 134 | +2.67 | +1.61 | +1.94 |
| up#6 2025-05-07..2025-09-25 | 142 | +0.61 | **−0.39** | +0.43 |

**Chuỗi 6/6 dương trở thành 3/6.** Phân bổ nguyên nhân cho chính xác: chuyển shift-1 KHÔNG phá
chuỗi (frozen vẫn 6/6 dương); thứ phá chuỗi là **sửa dấu chi phí**. Và ở mọi episode, sổ-thật
bám sát mom7 — đây đúng kill-type-4 (redundant-with-momentum) mà ARCHITECTURE §5 bắt loại.

*Ghi chú công bằng:* residual của M3 theo convention frozen là +1.60 (cao hơn cả raw) vì mom7
full-sample drift ~0 — nhưng con số đó đứng trên chi phí đảo dấu; với chi phí đúng, residual âm.

---

## 6. Đề xuất sửa `FORWARD-MONITORS.md` (PM áp dụng — tôi KHÔNG sửa file)

**(a) Thêm dòng hạ tầng ngay dưới "Luật chung":**

> Chấm điểm bằng `research/alpha-lab/monitors/score_monitors.py` (một lệnh, panel nguyên trạng,
> tự self-check 16 anchor trước khi chấm) → append `monitors/SCORES.csv`, ghi `monitors/CORR.csv`
> + `registry/pnl/`. Lần chấm đầu 2026-08-30: `monitors/FIRST-SCORING.md`. Luật hạ tầng: cửa sổ
> (baseline, panel_end]; n_days_new < 30 → BASELINE không chấm trigger; promote xét khi đã trôi
> ≥365 ngày lịch, kill ≥180; panel HL bỏ candle ngày đang chạy.

**(b) M7+M8 — thay caveat altseason-lens (ρ 0.571) và chốt chân chấm điểm:**

> corr(M7,M8) đo trên **SỔ TRANCHE** (phép đo đúng luật G2(e)) = **+0.611** (2025+ +0.629) —
> **VƯỢT ngưỡng cơ học 0.6**, xác nhận "một bet" bằng chính luật của registry. Con số 0.571 mà
> altseason-lens trích là offset-0, không dùng nữa. Bằng chứng danh mục: 65% gross cùng tên +
> cùng chiều, cosine trọng số +0.40, rank-corr tín hiệu +0.42; 50/50 tranche +1.35 < M8 một
> mình +1.40, resid(M7|M8) chỉ +0.23. ⇒ ngân sách rủi ro đếm là 1.
> **CẦN CHỐT:** "chấm trên sổ tranche" chưa nói rõ CHÂN NÀO. Script đang lấy **M7-tranche**
> (vì M8 là KILL-by-rule, registry ghi "chỉ như tham chiếu") — nhưng M8 tranche Sharpe CAO HƠN
> (+1.45/+1.56 vs +1.05/+1.75) nên lựa chọn này thiệt cho monitor. Ba phương án: (i) M7-tranche
> (hiện tại), (ii) M8-tranche, (iii) sổ gộp 50/50 tranche. PM chọn 1 và đóng băng.

**(c) Thêm CAVEAT chung cho mọi dòng "MIRROR" (M2, M3, M4 + 18 tag mirror phase-lens):**

> ⚠️ CAVEAT MIRROR (monitor-infra 2026-08-30): mirror của phase-lens = pnl × (−1) nên chi phí
> giao dịch bị ĐẢO DẤU (sổ mirror được hoàn 6.5bps/side thay vì trả). Sổ thật = mirror −
> 2·cost·turnover. Full-sample: M2 +0.365 → +0.161 (turnover 41/yr, ảo 5.3%/yr); M3 +1.108 →
> +0.130 (202/yr, ảo 26.3%/yr); M4 −0.28 → −1.17. Mọi occurrence đã ghi mang cùng lỗi.
> SCORES.csv ghi cả hai số từ nay.

**(d) M3 — thêm vào cột "Tiêu chí ghi nhận":**

> ⚠️ 2026-08-30: corr(M3, REF_mom7) = **+0.84** (n=2382) — vượt xa gate G1 |corr_mom|<0.5.
> Chuỗi "6 episode up dương" tính lại với chi phí đúng dấu = **3/6 dương** (up#3 −0.70,
> up#4 −0.43, up#6 −0.39); ở mọi episode sổ-thật bám sát mom7 cùng cửa sổ. Full-sample sổ-thật
> +0.13, residual vs mom7 −0.20. ⇒ PM adjudicate: hạ xuống RECORD-ONLY hoặc KILL kill-type-4,
> KHÔNG tính là bet độc lập trong corr/diversification budget. Episode 'up' hiện tại mở
> 2026-08-21 (n=5, cả 5 đã bị phase-lens nhìn thấy → 0 ngày forward sạch).

**(e) Thêm dòng cảnh báo STALE cho toàn bộ nhóm btc_state (M3 + ghi chú deflation):**

> ⚠️ `alpha_lib.btc_state` đã shift-1 (red-team `6cad51c`) ⇒ mọi số `btc_state` của phase-lens
> (pooled + 6 episode) là STALE, không so trực tiếp được. Giá trị mới: M3 mirror pooled 'up'
> = **+1.915** (cũ +1.71). Ranh giới episode cũng dịch 1 ngày (up hiện tại: 2026-08-20 →
> **2026-08-21**). Đề nghị đánh dấu STALE thay vì sửa đè số cũ (đúng luật "không sửa số cũ").

**(f) M1 — thêm:**

> Baseline chấm điểm chốt **2026-08-01** (theo "12 tháng từ 2026-08"). ĐỀ NGHỊ đổi thành
> **2026-08-29** (ngày adjudicate H01): 26 ngày đầu đã nằm trong per-year 2026 +1.63 mà FINDINGS
> đã nhìn thấy → không sạch forward. Số đầu tiên (2026-08-02..08-26, n=25, chưa scoreable):
> median-offset Sharpe **−4.87**, cum −8.8%. Metric chấm = MEDIAN 7 offset (không phải offset 0)
> và sổ dùng là sổ LEGACY ohlc_alphas, không phải alpha_lib canonical (canonical cho TRAIN
> +0.35/TEST +0.86 — baseline đứt gãy nếu ai "chuẩn hoá" về lib).
> *Lưu ý luật mới:* G2(e) cấm offset đơn cho hold>1 — M1 là hold=7 và đang chấm median-offset
> (hợp lệ), nhưng nếu PM muốn nhất quán tuyệt đối với M7M8 thì nên đổi sang **sổ tranche 1/7**.

**(g) M6 — thêm cảnh báo khả-thi:**

> ⚠️ M6 hiện KHÔNG CÓ SỔ để chấm: `crash-event/event_study.py` chỉ sinh median CAR theo ô
> (event-study), không có pnl series ngày. Trước 2029 phải có PREREG dựng book (entry/exit/
> sizing/xử lý nhiều event đồng thời) thì monitor mới thực thi được. M4/M5 thì ổn: script dựng
> lại sổ cả hai ở MỖI lần chạy để chứng minh sẵn sàng (M4 mirror −0.28 / sổ-thật −1.17;
> M5 +0.41) — số này là bằng chứng khả thi, KHÔNG phải điểm.

**(h) Ghi chú deflation — thêm:** franchise proxy (BTC SMA200 long/flat) gần trực giao với
TOÀN BỘ 5 sổ monitor (|ρ| ≤ 0.065), không riêng M1.

---

## 7. Giới hạn — nói thẳng chỗ chưa chắc

- **M6 không dựng lại được** (không phải sổ — §6g). Monitor duy nhất trong 8 cái không có
  đường ống thực thi; tôi KHÔNG xấp xỉ nó bằng bất cứ proxy nào.
- **Chân chấm điểm của M7M8 là diễn giải của tôi**, không phải luật đã đóng băng: registry viết
  "chấm trên SỔ TRANCHE" mà không nói chân nào. Tôi chọn M7-tranche và ghi rõ trong `note` của
  SCORES.csv + §6b. Nếu PM chọn khác, sửa một hằng số trong `monitor_specs()` là xong.
- M2/M3/M4 được dựng **đúng theo định nghĩa đã đóng băng** (mirror = pnl×−1) để so được với
  occurrence đã ghi — tức con số "chính thức" của chúng vẫn mang lỗi chi phí. Tôi giữ nguyên
  convention (không tự sửa baseline của PM) và báo cáo số sổ-thật song song.
- Corr matrix chỉ có **1214 ngày overlap** (panel HL bắt đầu 2023-02). Trong đó M7/M8 hoàn toàn
  in-sample. ρ(M7,M8) phải chấm lại khi có dữ liệu forward thật.
- M7/M8 còn dính survivorship-bias panel HL-native (0 coin delist) đã ghi trong registry — corr
  không sửa được chuyện đó.
- `registry/pnl/` hiện có CẢ bản `_tranche` (được chấm) và bản offset-0 (chỉ để đối chiếu số
  lịch sử). Ai dùng cho battery/promote phải lấy `_tranche` — offset đơn đã bị luật G2(e) cấm.
- SCORES.csv chống append trùng theo (monitor, panel_end, baseline). Nếu Data refresh panel giữa
  hai lần chạy cùng ngày, sẽ có 2 dòng cùng `date_scored` — đúng ý đồ (mỗi dòng gắn một
  panel_end), nhưng PM cần biết để đọc bảng.
