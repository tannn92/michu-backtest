# FINDINGS — red-team-2026-08 (ADVERSARIAL AUDIT của chính Lab)

*Auditor: red-team (opus), 2026-08-30. Ba PREREG đóng băng TRƯỚC mọi phép tính:
`PREREG-T1.txt` / `PREREG-T2.txt` / `PREREG-T3.txt`. Không tín hiệu mới, không grid,
không đụng file của campaign gốc (M7/M8 nạp qua importlib).*

**Verdict tóm tắt**

| | Quyết định bị audit | Verdict | Số quyết định |
|---|---|---|---|
| **T1** | "Vế SHORT là máy đốt tiền ở MỌI NƠI" (wuyx Q3 + trend_overlay_short_test) | **DECISION-WEAKENED** | Full-sample ĐÚNG (BTC SF Sh −0.11/CAGR −10.4%; ETH −4.1%/yr kể cả có funding) — nhưng chữ "mọi nơi" SAI: band H18-24 SF **+1.08 / +0.78** (ann +55%/+34%) trong khi LF **−1.92 / −1.90**, nhất quán 2/2 chu kỳ × 2 coin × 2 state. Và bằng chứng gốc thiên vị: bỏ funding thổi phồng vế LONG **+0.19..+0.25 Sharpe, +12..+17 điểm % CAGR** |
| **T2** | "ISOLATED crash tiếp diễn −8.6%/10d → đóng vĩnh viễn bounce" | **DECISION-STANDS** | Tái hiện BIT-CHÍNH XÁC (n=403/79/319, −0.0861). 3 mũi tấn công đo hết: benchmark tự tham chiếu **làm số YẾU đi 2%** (đúng đồng nhất thức 1−1/50 = 0.9800, đo 0.9800) → bản gốc là bảo thủ; truncation có thật nhưng chỉ 2/79 event (−8.61% → −6.73%); de-cluster chained lệch **1 event**. Kịch bản sạch nhất **−6.86%**, vẫn ~5× rào phí, âm ở cả 2 nửa mẫu |
| **T3** | Hằng số 6.5 bps/side cho ~400 look | **DECISION-STANDS** (sát rào) | 6.5 nằm TRONG khoảng bảo vệ được **[4.5 ; 9.3]** bps. Per-coin thì SAI hai chiều: quá ĐẮT cho majors (BTC 4.56 / ETH 4.70) và quá RẺ cho chính rổ top-30 (**8.41–9.30**). M7 +1.205→**+1.135** (C-B) / **+1.016** (C-E); M8 +1.519→**+1.444** / **+1.308**. Ngoài top-30 thì hằng số hỏng thật: coin trung vị HL = **16.4 bps/side** |

---

## T1 — "SHORT là máy đốt tiền ở mọi nơi"

Cửa sổ chung 2020-01-01 → 2026-07-03 (funding Binance hết ở đây), coverage funding-day **100%**.
Baseline price-only ĐƯỢC TÍNH LẠI trên đúng cửa sổ này (nên lệch nhẹ số cũ của campaign gốc).
Số đầy đủ: `t1_results.csv`, `t1_phase.csv`, `t1_bear_cells.csv`, log `t1_out.txt` / `t1_bear_out.txt`.

### (a) Mũi tấn công "phí phạt oan SHORT" — RỖNG. Đây là XÁC NHẬN cho bản gốc.

| | sw/yr | cost/yr |
|---|---|---|
| BTC sma200 LF | 8.0 | **+0.519%** |
| BTC sma200 SF | 7.8 | **+0.509%** |
| ETH sma200 LF | 4.9 | +0.320% |
| ETH sma200 SF | 4.8 | +0.310% |

Chênh lệch phí giữa hai vế ≤ **1 bps/năm**. Không cách nào giải thích được hố CAGR
−11%..−27%. Cáo buộc "charge full costs to SHORT/FLAT" là **không có thật** ở tầng daily —
vì `|Δpos|` của 0→−1 bằng đúng 0→+1, và bản gốc đã tính đúng. Ghi nhận cho campaign gốc.

### (b) Funding — cơ chế MỚI, và nó KHÔNG cứu được vế short

Prior ngây thơ: short thu funding ~12-14%/năm × thời gian short (38-40%) ≈ **+4.5..+5.6%/năm**.
Đo thật: chỉ **+1.24%/năm (BTC)** và **+0.84%/năm (ETH)** = **28%** và **15%** của kỳ vọng.

**Vì sao — funding là PROCYCLICAL, và short đứng đúng chỗ không có gì để thu:**

| | funding TB toàn mẫu | khi TRÊN SMA200 | khi DƯỚI SMA200 | ngày funding ÂM (dưới / trên) |
|---|---|---|---|---|
| BTC | +11.92%/yr | **+17.51%** | **+3.29%** | 23.3% / 4.3% |
| ETH | +14.17%/yr | **+21.87%** | **+2.12%** | 27.5% / 2.3% |

⇒ "Short thu funding" là một trong những nửa-sự-thật đắt nhất của crypto: funding cao ở đúng
lúc bạn KHÔNG được short, và tắt (hoặc đảo dấu, 23-28% số ngày) ở đúng lúc bạn short.
Đây là cơ chế mới, chưa thấy ghi ở graveyard, và nó **củng cố** kết luận gốc.

Full-sample có funding: BTC SF **Sh −0.114 / CAGR −10.37%**, ETH SF **Sh +0.153 / CAGR −4.09%**
(Sharpe dương nhưng CAGR âm = vol-drag). Luật REVERSED đòi Sharpe > 0 **VÀ** CAGR > 0 trên
cả hai coin ⇒ **KHÔNG REVERSED**. "Short crypto full-sample = lỗ" đứng vững.

### (c) Nhưng "MỌI NƠI" thì sai — luật (i) TRIGGER ở ô gấu đã khai trước

Band halving H18-24, gộp 2 chu kỳ, n=366 ngày, funding ON, nhãn shift-1:

| | BTC-LF | BTC-SF | ETH-LF | ETH-SF |
|---|---|---|---|---|
| **H18-24** (sma200) | **−1.92** / −38%/yr | **+1.08** / **+55%/yr** | **−1.90** / −51%/yr | **+0.78** / **+34%/yr** |
| H18-24 (wuyx state) | −1.80 / −34% | +1.19 / +64% | −1.01 / −32% | +1.25 / +84% |
| per-cycle SF sma200 | @2020 **+1.15** · @2024 **+1.01** | | @2020 **+1.09** · @2024 **+0.46** | |

Tất cả các band khác: SF âm hoặc yếu (H06-18 −1.47/−0.43; H36-48 −0.62/−0.45).
`btc_state=down` **KHÔNG** đạt (+0.14 / +0.23 < 0.5) ⇒ **công cụ gấu KHÔNG phải là
"short khi dưới SMA200"** — thứ duy nhất sống là **lịch halving**, một biến ngoại sinh,
biết trước tuyệt đối, không có look-ahead nào.

**Điều phải nói ngay để không tự lừa:** đây là **n=2 occurrence**, và nó **KHÔNG phải bằng chứng
độc lập** — nó là ĐÚNG MỘT sự thật với R2 halving-prior (đã ở ALPHA-INDEX: "0.5×f tháng 18-24")
nhìn từ phía khác: R2 nói *giảm size*, số này nói *dấu đảo*. Theo ARCHITECTURE §E, verdict trần
là **PHASE-LOCAL (FORWARD-ONLY)** — không bao giờ nâng được bằng backtest. Occurrence kế tiếp
~2029-10 → 2030-04, **trùng đúng cửa sổ M6**.

### (d) Phát hiện đắt nhất của T1 — vế LONG (đang chạy tiền thật) bị thổi phồng

| sma200, BTC/ETH | Sharpe OFF → ON | CAGR OFF → ON | funding/yr |
|---|---|---|---|
| BTC HOLD | 0.856 → **0.660** (−0.196) | +39.4% → +23.7% | −11.93% |
| BTC LONG/FLAT | 0.950 → **0.723** (−0.226) | +36.1% → **+23.9%** | −9.43% |
| ETH HOLD | 0.904 → **0.732** (−0.172) | +49.1% → +29.5% | −14.18% |
| ETH LONG/FLAT | 1.131 → **0.938** (−0.193) | +62.8% → **+45.5%** | −11.35% |
| BTC/ETH SHORT/FLAT | −0.148 → −0.114 / +0.136 → +0.153 | +1.1pp / +0.8pp | +1.24% / +0.84% |

Luật (ii) TRIGGER (dịch LF > 0.15 Sharpe). Claim tương đối của overlay vẫn sống
(LF − HOLD: BTC +0.094 → +0.063; ETH +0.227 → +0.206) nhưng **mọi con số tuyệt đối của
lớp overlay Tier-1 đang lạc quan 12-17 điểm % CAGR/năm.**

**Và trên venue thật thì tệ hơn** (đối chứng 2023-05-12+, không phải look):

| LONG/FLAT, 2023-05+ | funding Binance | funding HL |
|---|---|---|
| BTC | Sh +0.693 (drag −6.46%/yr) | Sh **+0.521** (drag **−12.77%/yr**) |
| ETH | Sh +0.472 (drag −6.01%/yr) | Sh **+0.340** (drag **−11.80%/yr**) |

HL đắt gấp ~2× Binance — khớp H08 ("HL richer"). Franchise chạy trên HL.

### (e) Phát hiện phụ (process): nhãn phase cùng ngày là RÒ RỈ, và nó rất lớn

`al.btc_state` đọc `close_t`; `phase_stats` gán nhãn đó cho `pnl_t` vốn ăn `ret_t` — cùng
một `close_t`. Ngày rơi mạnh vừa bị gán "down/side" vừa cho pnl âm với vị thế long:

| btc_state, funding ON | shift-1 (đúng) | cùng ngày (lab hiện tại) | leak |
|---|---|---|---|
| BTC LONG/FLAT `side` | −0.13 | **−7.07** | **−6.95** |
| BTC SHORT/FLAT `down` | +0.14 | **+1.54** | +1.40 |
| BTC SHORT/FLAT `side` | −1.61 | −6.63 | −5.02 |
| ETH LONG/FLAT `down` | +0.25 | −1.69 | −1.94 |
| M7 (XS market-neutral) `side` | −0.07 | +0.74 | +0.80 |

Sổ directional: leak tới **7 Sharpe**. Sổ XS trung tính: nhỏ hơn nhiều nhưng vẫn 0.8.
`halving_band` là biến LỊCH ⇒ không dính. Mọi bảng "phase[btc_state]" đã in trong Lab
(kể cả 544 look của phase-lens) cần đọc như **diagnostic có nhiễm**, không phải số điều kiện.

### VERDICT T1 = **DECISION-WEAKENED**
Kết luận hướng ("short lỗ") ĐÚNG và còn được củng cố bằng cơ chế funding-procyclical mới.
Cái hỏng là (1) lượng từ "mọi nơi" — có phản ví dụ lịch, nhất quán 2 chu kỳ; (2) nền bằng chứng —
bỏ funding làm lệch phép so sánh về phía LONG, đúng vế đang giữ tiền thật.

---

## T2 — "ISOLATED crash tiếp diễn −8.6%/10d"

### V0 REPLICATION GATE — **PASS bit-chính xác**
`n=403 · ISOLATED=79 · SYSTEMIC=319 · OTHER=5 · ev_ret med −15.7% · ISO car10 −0.0861`.
Campaign gốc tái hiện được 100% từ PREREG + code. Ghi nhận: đây đúng là thứ G4 muốn thấy.

### Ba mũi tấn công, đo hết

**(a) Benchmark tự tham chiếu — CÓ THẬT, nhưng ngược chiều cáo buộc.**
Đồng nhất thức dự đoán `CAR_incl = (1 − 1/n)·CAR_excl`; đo được:

| | incl | excl (leave-one-out) | ratio | dự đoán |
|---|---|---|---|---|
| ISOLATED car3 | −0.0399 | −0.0407 | 0.9801 | 0.9800 |
| ISOLATED car10 | −0.0861 | **−0.0879** | 0.9800 | 0.9800 |
| SYSTEMIC car10 | −0.0259 | −0.0265 | 0.9800 | 0.9800 |

Để coin trong rổ của chính nó làm |CAR| **NHỎ ĐI 2%** ⇒ bản gốc **bảo thủ**, không thổi phồng.
Sửa lỗi này làm kết luận **mạnh lên**.

**(b) Truncation/survivorship — CÓ THẬT, nhỏ, và đây là mũi duy nhất đi ngược bản gốc.**
`np.nansum` coi NaN = 0 ⇒ event bị cắt cửa sổ vẫn vào median như "car10" đủ.

| | n | full-10 | truncated | trong đó panel-end / NaN-giữa | car10 full-10 | car10 truncated |
|---|---|---|---|---|---|---|
| ISOLATED | 79 | 77 | **2 (2.5%)** | 1 / 1 | **−0.0673** | −0.2524 |
| SYSTEMIC | 319 | 317 | 2 (0.6%) | 0 / 2 | −0.0255 | −1.1775 |

Hai event ISOLATED bị cắt: **VIDTUSDT 2025-04-12** (10 dòng nhưng **8/10 là NaN** = gap/chết dữ liệu)
và **VELVETUSDT 2026-08-24** (chỉ 2 dòng — **right-censoring ở đuôi panel**, không phải delisting).
Cả hai nằm ở nhóm ~25% tệ nhất (rank 19 và 20 trong 79, car10 −0.26 / −0.24 vs median −0.086)
⇒ giữ chúng làm headline **ÂM HƠN 1.88 điểm %**.
Luật WEAKENED (co > 1/3, tức lên trên −5.74%) **không** trigger (co 21.8%); nhánh so sánh
truncated có n=2 < 20 nên theo PREREG **không kết luận** trên nhánh đó.

**(c) De-cluster — RỖNG.** Luật chained chuẩn cho **404** event (vs 403), ISOLATED **79 = y hệt**,
mọi median ISOLATED trùng đến 4 chữ số. Khác biệt duy nhất nằm ở SYSTEMIC (+1 event, med
−0.0259 → −0.0260).

### Kịch bản sạch nhất V1+V2 (loại coin khỏi benchmark của nó **và** chỉ event đủ 10 ngày)

| ISOLATED | car1 | car2 | car3 | car5 | car10 |
|---|---|---|---|---|---|
| median | −0.0151 | −0.0383 | −0.0357 | −0.0575 | **−0.0686** |
| net (−13bps) | −0.0164 | −0.0396 | −0.0370 | −0.0588 | **−0.0699** |

n=77. Half-sample: 2020-23 **−0.1019** (n32) · 2024+ **−0.0671** (n45) — cùng dấu, cùng cỡ.
Right-tail: mean **−0.0805** (âm hơn median), p90 +0.305, p95 +0.541, **max +1.839**, frac>0 31.2%.

### VERDICT T2 = **DECISION-STANDS**
−8.61% → **−6.86%** ở kịch bản sạch nhất: cùng dấu, cùng bậc, ~5× rào phí 13bps, nhất quán
2 nửa mẫu. Không chạm rào REVERSED (−1.3%) lẫn rào WEAKENED (−5.74%). Kết luận "post-crash
bounce = chết, crash TIẾP DIỄN" giữ nguyên; dòng GRAVEYARD không cần sửa.
*Quan sát (không phải candidate, không mở gì):* chiều NGƯỢC (short rổ này) có cả median lẫn
mean âm — nhưng `max +183.9%` trên một event đúng là lý do PREREG gốc bắt "tail-analysis làm
trung tâm" trước khi mở lại vế short. Bài học listing-drift SHORT lặp lại y nguyên.

---

## T3 — Hằng số 6.5 bps/side

### Trang số học (một trang)

```
cost_side(coin) = fee_taker + 0.5 x impact_spread(coin)
fee_taker      = 4.5 bps        [live-execution-audit: 2 fill 4.49992 / 4.49983 bps, base tier]
impact_spread  = (impact_ask - impact_bid)/mid_px   [ctx local 2026-08-26, 176 coin x 2 poll]

phân phối impact_spread toàn universe HL: p10 4.72 · p25 10.21 · p50 23.84 · p75 36.71 · p90 48.19 bps
   => BTC 0.127 · ETH 0.406 · SOL 0.957     (khớp C1.3: MAJORS 0.27 / MID 6.31 / TAIL 28.49)
   => cost_side: BTC 4.56 · ETH 4.70 · SOL 4.98 · coin trung vị 16.42 bps

drag %/yr = turnover_yr x cost_side ;  dSharpe = d(drag) / vol_yr
   M7: turn 58.1/yr, vol ~23.3%/yr  -> 6.5bps = 3.78%/yr drag ; 9.30bps = 5.41%/yr
   kiểm chéo với gradient tự công bố của M7 (6.5->9.75 làm 1.205->1.124 = -0.0249/bps):
       C-B lệch +2.80 bps -> DỰ ĐOÁN dSharpe -0.070 ; ĐO ĐƯỢC -0.070   [khớp tuyệt đối]
```

### Kết quả 5 kịch bản (C-A tái hiện chính xác số đã công bố ⇒ gate PASS)

| | cost̄ (bps) | M7 FULL | M7 2025+ | M8 FULL | M8 TEST 2025+ |
|---|---|---|---|---|---|
| **C-A** 6.5 phẳng (lab) | 6.50 | **+1.205** ✓ | +1.843 ✓ | **+1.519** ✓ | +2.137 ✓ |
| **C-B** fee + ½ impact (TRUNG TÂM) | 9.30 / 9.02 | **+1.135** | +1.794 | **+1.444** | +2.082 |
| **C-C** phẳng tương đương (TEST-weighted) | 8.46 / 8.41 | +1.156 | +1.794 | +1.462 | +2.083 |
| **C-D** chỉ phí 4.5 (chặn dưới) | 4.50 | +1.254 | +1.892 | +1.579 | +2.193 |
| **C-E** fee + trọn spread (chặn trên) | 14.10 / 13.54 | **+1.016** | +1.696 | **+1.308** | +1.972 |

Cấu trúc rổ (turnover-weighted, TEST): **<5bps 12.7% · 5-8bps 42.5% · 8-15bps 37.0% · ≥15bps 7.8%**
(M7; M8 gần y hệt). Top turnover: ENA 9.6 · kPEPE 7.1 · FARTCOIN 9.9 · AAVE 6.7 · SUI 6.2 · SOL 5.0 bps.

### 6.5 sai ở đâu — CẢ HAI CHIỀU

1. **Quá ĐẮT cho majors**: BTC 4.56 / ETH 4.70 bps. Mọi look BTC-only/ETH-only ở tầng Tier-1
   (gồm chính T1 ở trên, gồm lớp overlay) bị phạt ~30% chi phí thừa. Ở turnover thấp của
   overlay (8 switch/năm) thì vô hại (0.52% vs 0.36%/yr); ở tín hiệu turnover cao thì không.
2. **Quá RẺ cho chính rổ top-30 HL**: con số phẳng đáng thay là **8.41–8.46 bps** (TEST-weighted)
   hoặc **9.02–9.30** (FULL-weighted). Lệch +1.91/+1.96 (TEST) — **sát dưới** rào ±2.0 của PREREG;
   lệch +2.5/+2.8 nếu cân theo FULL — **vượt** rào. Đây là knife-edge và tôi ghi rõ thay vì
   chọn con số có lợi: verdict theo đúng chữ PREREG (C-C = TEST-weighted) là STANDS.
3. **Hỏng thật khi ra ngoài top-30**: coin trung vị HL = 16.42 bps/side = **2.5×** hằng số.
   Bất kỳ campaign nào sau này screen top-50+/small-cap HL bằng 6.5 phẳng đều **lạc quan hệ thống**.

### Nhưng 6.5 vẫn bảo vệ được — vì nó ngầm mã hoá KÍCH THƯỚC LỆNH

Đối chứng top-of-book (l2 local, 13 coin, không phải look): tỉ lệ `tob / impact` = **0.05–1.00,
trung vị ~0.27** (BTC/ETH = 1.00; SOL 0.11; HYPE 0.05; CASHCAT 0.27).
impact-spread đo tại impact-notional của HL — **lớn hơn nhiều** lệnh thật của michu
(rổ 30 coin, mỗi coin ~3.3% gross; ở equity vài nghìn USD thì notional/coin ~vài chục USD).
Ở kích thước đó chi phí thật gần chặn dưới C-D hơn C-B.

⇒ Khoảng bảo vệ được thật sự là **[4.5 ; 9.3] bps/side**, và **6.5 nằm giữa**.
6.5 không sai; nó là một hằng số **không khai kích thước**.

### VERDICT T3 = **DECISION-STANDS** (sát rào, không thoải mái)
Cả M7 và M8 giữ FULL ≥ 1.0 ở C-B **và** C-E (M7 C-E = **+1.016**, hơn rào đúng 0.016 — mỏng),
C-C lệch 1.91/1.96 < 2.0. Không đảo được kết luận nào của M7/M8. Nhưng hằng số này chỉ đúng
"tình cờ" cho rổ top-30 và sẽ sai rõ ở universe rộng hơn.

---

## KHUYẾN NGHỊ QUY TRÌNH (4, xếp theo mức thiệt hại nếu bỏ qua)

1. **Sửa `phase_stats` / `btc_state`: shift nhãn 1 ngày.** Rò rỉ đo được tới **7 Sharpe** trên
   sổ directional, 0.8 trên sổ XS. Đề xuất: `phase_stats(pnl, labels, shift=1)` mặc định shift=1
   cho nhãn dẫn xuất từ giá (`btc_state`), shift=0 cho nhãn lịch (`halving_band`); và ghi
   một dòng caveat vào FORWARD-MONITORS rằng các số phase `btc_state` cũ là diagnostic có nhiễm.
   *Ảnh hưởng ngược:* M2/M3/M4/M5 đều là monitor phase-local → nên chấm lại bằng nhãn shift-1
   ở lần refresh tới, trước khi so với baseline cũ.
2. **Tier-1 directional PHẢI book funding** (không chỉ Tier-2). ARCHITECTURE §D đã bắt
   `funding.enabled: true` cho Tier-2; nhưng lớp overlay/wuyx/trend_overlay_* chạy ở Tier-1 và
   bỏ funding — mất **0.19-0.25 Sharpe và 12-17 điểm % CAGR ở vế LONG**, đúng vế đang giữ tiền
   thật. Sổ XS L/S gần dollar-neutral nên ít nhạy hơn (M7 fund_cum −0.095 trên 3.3 năm) —
   vấn đề nằm ở sổ directional. Thêm: dùng **funding HL** (không phải Binance) cho mọi thứ
   sẽ chạy trên HL — chênh 2× (12.8% vs 6.5%/yr trên vế long 2023-05+).
3. **Cấm `np.nansum` trần trên cửa sổ event cố định.** Bắt buộc `min_obs` + báo cáo số event
   bị cắt trong mọi event-study. Ở T2 chỉ 2/79 (vô hại), nhưng cùng mẫu code trên panel nhiều
   delisting hoặc horizon dài sẽ lệch lớn. (Đã kiểm: `delisting-anatomy` dùng CAR *trailing*
   nên không dính lỗi này.)
4. **Hằng số phí phải khai KÍCH THƯỚC LỆNH.** Thêm vào PREREG-CHECKLIST một mục: "chi phí
   giả định ở regime size nào (touch / impact-notional)?" và dùng cost per-coin theo tier khi
   universe vượt top-30 HL. Con số sẵn dùng: `4.5 + 0.5×impact_spread`, vector per-coin đã tính
   trong `t3_cost_audit.py`.

**Ghi nhận tích cực (red-team chỉ tìm lỗi cũng là một loại thiên vị):**
crash-event tái hiện **bit-chính xác** từ PREREG+code — chuẩn G4 hoạt động; wuyx-state đã
**tự khai** việc bỏ funding trong PREREG (defect là của CHUẨN Tier-1, không phải của researcher);
M7/M8 tái hiện đúng đến 3 chữ số thập phân qua importlib mà không cần sửa một dòng nào của họ;
và cả ba campaign đều có PREREG đóng băng trước khi tính — không campaign nào phải sửa
verdict vì lỗi quy trình.

## Đầu ra
`t1_results.csv` · `t1_phase.csv` · `t1_bear_cells.csv` · `t2_results.csv` · `t2_events.csv` ·
`t3_results.csv` · log: `t1_out.txt` `t1_bear_out.txt` `t2_out.txt` `t3_out.txt` ·
code: `t1_short_funding.py` `t1_bear_cells.py` `t2_crash_audit.py` `t3_cost_audit.py`
