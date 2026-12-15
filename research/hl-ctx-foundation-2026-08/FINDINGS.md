# FINDINGS — hl-ctx-foundation-2026-08

**Loại:** DESCRIPTIVE / DATA-SEMANTICS / DESIGN-SPEC. **KHÔNG có return-prediction claim.**
**PREREG đóng băng:** `research/hl-ctx-foundation-2026-08/PREREG.txt` (2026-08-30, trước mọi phép tính).
**Verdict campaign:** `DESCRIPTIVE-COMPLETE` cho C1/C3/C4/C5 · `BLOCKED-DATA` cho C2.3 và phần chuỗi-thời-gian của C1/C2.
**Đề xuất adjudicate (PM quyết):** thu hẹp H13 theo cơ chế (xem §C3.4 + §C5.2) — KHÔNG phải kill.

---

## 0. ĐỘ PHỦ DỮ LIỆU LOCAL (kiểm kê thật, không chạm box)

| Store | Nội dung local | Ghi chú |
|---|---|---|
| `data_store/hl_forward/ctx/all/20260826.parquet` | **352 dòng = 2 poll × 176 coin** | ts 2026-08-26T10:41:01.468Z và T10:43:05.728Z, **Δ = 124.26 s** |
| `data_store/hl_forward/l2/<COIN>/20260826.parquet` | 13 coin × **1 dòng** (top-20/side) | ts lệch ctx 1.3–6.3 s |
| `data_store/hl_forward/trades/{BTC,ETH,SOL}/20260826.parquet` | 432 print, ~60 s | (lane trades-foundation dùng) |
| `data_store/funding/hyperliquid/` | **176 coin, hourly, 2023-05-12 → 2026-08-29, 3,334,527 coin-hour** | ĐẦY ĐỦ — trụ cột của C3 |
| `data_store/open_interest/hyperliquid/` | 9 coin, **cadence 15 phút**, 2026-06/07, 572 step/coin (6.14 ngày) | PRIOR hiệu chuẩn C5, KHÔNG phải ctx |
| `research/hl-native-panel-2026-08/scratch/hl_klines_1d/` | 176 coin daily, 2023-02-26 → 2026-08-30 (1282 ngày) | dùng cho corr XS + vol ở C5 |

**Sự thật phải nói thẳng:** ctx local **KHÔNG phải** stream nhiều ngày. Nó đúng bằng smoke-test
`--once` chạy local 2026-08-26 (khớp README collectors). Stream nhiều ngày nằm trên box Tokyo và
campaign này KHÔNG chạm tới. Vì vậy mọi câu hỏi cần chuỗi ctx (rank-autocorr theo GIỜ, phân phối
ΔOI 5-phút, cross-tab OI-burst × premium-move) là **BLOCKED-DATA**, đã khai trong PREREG §1
trước khi tính. Campaign trả lời được C1/C3/C4/C5 vì ba câu đó dựa trên **định danh cơ học**
(1 snapshot là đủ) và trên **funding store 3.3 triệu coin-hour** đã có sẵn.

---

## C1 — CẤU TRÚC PREMIUM

### C1.1 IDENTITY-CONFIRMED (kết quả nền tảng của campaign)

```
premium = ( max(impact_bid − oracle_px, 0) − max(oracle_px − impact_ask, 0) ) / oracle_px
```

| | max\|err\| | median\|err\| | khớp <1e-9 |
|---|---|---|---|
| **Công thức trên** | **4.95e-11** | **0.0** | **352/352** |
| Đối chứng Q1 = (mark−oracle)/oracle | 2.97e-3 | 4.42e-4 | 21/352 |
| Đối chứng Q2 = (mid−oracle)/oracle | 3.52e-3 | 4.97e-4 | 24/352 |

Hai đối chứng lệch 7 bậc độ lớn ⇒ không phải trùng hợp. **Hệ quả trực tiếp:**

> `premium == 0.0` chính xác **⟺** oracle nằm TRONG dải `[impact_bid, impact_ask]`.
> Kiểm chứng: `n_oracle_inside_band = 240` = `n_premium_exact_zero = 240` (68.2% số dòng).

Premium **không phải** một biến liên tục: nó là **order-book pressure bị chặn ngưỡng (censored)**,
và **độ rộng vùng chết chính là impact spread** của coin đó.

### C1.2–C1.3 Zero-inflation và impact spread theo bucket
Bucket đóng băng theo `day_ntl_vlm` của poll đầu: MAJORS = {BTC,ETH,SOL}; MID = hạng 4–40; TAIL = còn lại.

| Bucket | n dòng | P(premium=0) | \|premium\| p50 (bps) | \|premium\| p95 | impact spread p50 (bps) | spread max |
|---|---|---|---|---|---|---|
| MAJORS | 6 | 0.167 | 1.10 | 2.94 | **0.27** | 1.81 |
| MID | 74 | 0.365 | 1.62 | 18.77 | **6.31** | 47.13 |
| TAIL | 272 | **0.779** | 0.00 | 8.37 | **28.49** | 153.06 |

Pooled: P(premium=0) = 0.682; \|premium\| p90 = 6.15 bps; max = 56.98 bps; 112 giá trị phân biệt/352 dòng.
Không có dòng nào `impact_ask < impact_bid`.

### C1.7 Censoring tăng đơn điệu theo độ rộng dải (n=35–36/decile)

| decile impact-spread | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| spread p50 (bps) | 2.26 | 5.77 | 10.20 | 15.48 | 21.26 | 26.31 | 31.43 | 36.91 | 44.00 | 61.11 |
| **P(premium = 0)** | **0.139** | 0.457 | 0.514 | 0.571 | 0.686 | 0.886 | 0.886 | 0.914 | 0.829 | **0.944** |

Spearman(spread, \|premium\|) = **−0.447**. Sổ tay một câu: **premium sống ở coin sổ chặt, chết ở coin sổ rộng.**

### C1.4 Basis (bps, p50)
| | mark−mid | mark−oracle | mid−oracle |
|---|---|---|---|
| MAJORS | −0.10 | −1.18 | −1.16 |
| MID | −1.18 | +2.72 | +3.29 |
| TAIL | 0.00 | 0.00 | 0.00 |

⇒ `mark_px`, `mid_px`, `oracle_px` KHÁC nhau tới hàng chục bps ngoài majors. Mọi return tính từ ctx
phải khai rõ dùng cột nào; khuyến nghị `mid_px` (giá giao dịch được) chứ không phải `oracle_px` (chỉ số ngoại sinh).

### C1.5 Persistence ở Δ = 124.26 s — **KHÔNG PHẢI hourly** (hourly = BLOCKED-DATA)
Spearman giữa 2 poll, n=176, CI bootstrap 95% (B=2000, seed 20260830):

| biến | rho | CI95 |
|---|---|---|
| premium | **0.779** | [0.682, 0.857] |
| \|premium\| | 0.708 | [0.580, 0.811] |
| impact spread | 0.966 | [0.948, 0.977] |
| open_interest | 0.999996 | [0.99994, 1.0] |
| mark_px | 0.99998 | [0.99989, 1.0] |

Chuyển trạng thái zero trong 124 s: zero-cả-hai 106 · nonzero-cả-hai 42 · **đổi trạng thái 28 (15.9%)**.
⇒ quá trình on/off của premium lật khá nhanh; impact spread (thanh khoản) thì rất dính.

### C1.6 Impact notional — **UNRESOLVED (không định danh được với dữ liệu local)**
Với 7/13 coin, impact price rơi **vào bên trong** best bid/ask quan sát được ⇒ không tồn tại notional nào
tái tạo được (L2 và ctx lệch 1.3–6.3 s, mỗi store chỉ có 1 snapshot).
- Chặn trên nơi impact px == best px cả 2 chiều (BTC/ETH/SOL): N ≤ **$38.6k / $29.7k / $10.5k** (notional mức 0 bên mỏng).
- 4 ô bid-side giải được cho tỉ số N/(20000/max_leverage) = 1.63–2.86 (p50 2.10) — **gợi ý, chưa xác lập**.
- **Việc cho Data (rẻ):** bắt L2 và ctx trong CÙNG chu kỳ request (lệch < 200 ms) trong vài giờ ⇒ N định danh chính xác.

---

## C2 — OI MICRO-DYNAMICS

### C2.1 ΔOI trong 124.26 s (ctx, n=176 — MỘT khoảng, KHÔNG phải "phân phối 5 phút")
13.1% đúng bằng 0 · p50 0.0 bps · p90 +4.57 · p95 +9.00 · min −56.7 · max +174.1 bps.
Tổng OI notional toàn universe (poll-1) = **$9.44B**; tổng `day_ntl_vlm` = $7.82B.

### C2.2 PRIOR HIỆU CHUẨN — **cadence 15 phút, 9 coin, 2026-06/07, KHÔNG phải ctx stream**

| coin | n | σ(Δ OI/OI) | excess kurt | \|r\| p99 | burst/ngày (\|r\|>3σ) | ac1(\|r\|) |
|---|---|---|---|---|---|---|
| AAVE | 572 | 0.197% | 10.5 | 0.90% | 3.10 | 0.22 |
| BTC | 572 | 0.492% | 11.4 | 1.71% | 1.79 | 0.17 |
| ETH | 572 | 0.494% | 27.7 | 2.09% | 2.77 | 0.17 |
| JTO | 572 | 0.901% | 81.3 | 3.88% | 1.79 | 0.25 |
| NEAR | 572 | 0.277% | 36.7 | 1.06% | 1.63 | 0.13 |
| SOL | 572 | 0.458% | 20.5 | 2.22% | 2.12 | 0.17 |
| WLD | 572 | 0.484% | 22.0 | 2.03% | 1.63 | 0.21 |
| XRP | 572 | 0.641% | 90.7 | 1.87% | 0.98 | 0.17 |
| ZEC | 572 | 0.461% | 37.8 | 2.05% | 1.96 | 0.28 |

Pooled: excess kurtosis **113**; mean frac \|r\|>3σ = 2.12% ⇒ **≈ 2.03 burst/coin/ngày** ở 15 phút; mean ac1(\|r\|) = 0.198.
**Đồng thời-tính chéo coin:** trong 572 mốc, số coin burst cùng lúc = {0: 477, 1: 83, 2: 10, 3: 2};
mean pairwise φ = **0.016**, overdispersion 1.13 ⇒ **burst OI gần như độc lập giữa các coin**
(≠ return, xem C5 — return thì KHÔNG độc lập).

### C2.3 Cross-tab OI-burst × premium-move — **BLOCKED-DATA**
ctx local chỉ có 1 khoảng; store OI 15 phút **không có cột premium**. Cần: ≥30 ngày ctx từ box
(một file có đủ `open_interest` + `premium` + `mid_px` trên cùng mốc thời gian là đủ để bỏ chặn).

---

## C3 — CƠ HỌC FUNDING ↔ PREMIUM (câu hỏi trung tâm)

### C3.1 SAME-UNITS — xác nhận, và ctx.funding "chốt sổ" sớm
ctx poll 10:41:01 · print hourly gần nhất là 11:00:00 (dt = 0.3163 h cho **cả 176 coin**).
median \|diff\| = **0.0** · **155/176 coin trùng khít tới 1e-12** · ratio p25/p50/p75 = 1.00/1.00/1.00 · p99 \|diff\| = 3.0e-5.
⇒ `ctx.funding` **cùng đơn vị, cùng object** với `funding/hyperliquid/*.rate`, và với 88% coin nó đã
được xác định xong **19 phút trước** khi print. (Bẫy tránh được: trộn 2 nguồn KHÔNG sai hệ số.)

Trong snapshot: **313/352 dòng (88.9%) có `ctx.funding == 1.25e-05` chính xác**; chỉ 40 giá trị funding
phân biệt so với 112 giá trị premium phân biệt.

### C3.2 SATURATION — kết quả mạnh nhất của campaign
Trên toàn bộ store: **3,334,527 coin-hour, 176 coin, 2023-05-12 → 2026-08-29**.

- Mode (đo thực nghiệm, KHÔNG giả định) = **1.25e-05 chính xác** — đúng bằng interest-rate của HL (0.01%/8h).
- **Số coin-hour nằm ĐÚNG tại mode = 1,923,832 = 57.69%.**
- Giá trị phổ biến kế tiếp: 1e-4 (265 lần), −9.375e-4 (44 lần) — không đáng kể.
- Tổng cộng 972,870 giá trị phân biệt ⇒ ngoài mode, funding là liên tục.
- Quantile: p25 = 4.02e-06 · **p50 = p75 = 1.25e-05** · p95 = 7.05e-05 · p99 = 1.72e-04.

**Theo năm** (cảnh báo regime):

| năm | n coin-hour | n coin | share pinned |
|---|---|---|---|
| 2023 (từ 05) | 203,873 | 69 | **0.186** |
| 2024 | 847,412 | 121 | 0.588 |
| 2025 | 1,280,993 | 168 | 0.606 |
| 2026 | 1,002,249 | 176 | **0.610** |

Hai giá trị "tròn" đáng ngờ chỉ tồn tại ở giai đoạn đầu: 1e-4 → 2023-05-12…2023-06-08 (19 coin);
−9.375e-4 → 2023-08-01…08-18 (6 coin). **Khuyến nghị data-quality: mọi nghiên cứu funding HL bắt đầu từ 2024-01**;
đoạn 2023 có cơ chế khác (share pinned 0.19 vs 0.59–0.61).

**Theo coin-tháng** (n = 4,547 tháng có ≥500 h): share pinned p50 = **0.610**, p95 = 0.946;
2,905 coin-tháng > 50%; 457 coin-tháng > 90%.
**Majors:** BTC 0.511 · ETH 0.482 · SOL 0.412 · XRP 0.477 · DOGE 0.427 · HYPE 0.659.
Pinned nhiều nhất: MEGA 0.877 · HMSTR 0.871 · MET 0.831 · GRAM 0.822 · PEOPLE 0.819.
Liên hệ thanh khoản: Spearman(pinned, day_ntl_vlm) = −0.144; Spearman(pinned, impact spread) = **+0.246**.

**Cấu trúc run** (đầu vào trực tiếp cho C5): run pinned mean 9.13 h (p50 2, p90 18, **max 1546 h ≈ 64 ngày**);
run active mean 6.70 h (p50 2, p90 14). Số **giờ active mỗi coin-ngày**: mean 10.15, p50 8, p10 **0**, p90 24;
**23.4% coin-ngày có 0 giờ active** (funding ghim nguyên ngày). ac1(funding) mean 0.819 / p50 0.847.

### C3.3 Bậc tự do
| | n obs | n giá trị phân biệt | tỉ lệ trên atom |
|---|---|---|---|
| premium (snapshot ctx) | 352 | 112 (31.8%) | 68.2% đúng bằng 0 |
| funding (realized, toàn store) | 3,334,527 | 972,870 (29.2%) | 57.7% đúng tại 1.25e-05 |

### C3.4 TRẢ LỜI: **PREMIUM ⊋ FUNDING — có, nhưng "phần thừa" nằm ở chỗ có thanh khoản**

Công thức HL công bố: `funding = premium + clamp(interest − premium, ±C)`, `interest = 1.25e-05/h`.
Khi clamp KHÔNG chạm biên thì `funding = premium + interest − premium = interest`, **một hằng số không phụ thuộc premium**.
Số liệu khớp chính xác: mode = 1.25e-05 và **57.7% coin-hour (61% trong 2026) nằm đúng tại đó**.

1. **Trong dải chết (đa số giờ): funding là HÀM HẰNG của premium.** Mọi quỹ đạo premium bên trong dải
   cho ra cùng một print funding. ⇒ premium mang thông tin mà funding **không thể** mang. Đây là **đồng nhất thức**,
   không phải kết luận thống kê. 23.4% coin-ngày ghim cả 24 giờ ⇒ với funding, những ngày đó là vô thông tin.
2. **Ngoài dải chết (42% giờ): premium KHÔNG mang gì mới.** Khi clamp chạm biên,
   `premium_twap = funding ± C` — một biến đổi **affine** của funding. Với vai trò tín hiệu xếp hạng, premium-khôi-phục
   ≡ funding level, mà funding level **đã chết 2 lần** (H08 0/10 và funding-dynamics 0/16). Không được đi lại đường này.
3. **Nhưng premium cũng tự bị chặn ngưỡng** (C1.1/C1.7): premium = 0 khi oracle nằm trong impact band,
   và band rộng 0.27 bps ở majors nhưng 28.5 bps ở tail. P(premium=0) chạy 0.139 → 0.944 theo decile spread.
   ⇒ **Trên đuôi, cả hai biến chết cùng nhau; không có gì ở đó.**

**Kết luận vận hành (2 trục mới duy nhất mà stream ctx thật sự mở ra):**
- **Trục A — giờ trong dải chết:** premium nhỏ (\|premium_twap − 1.25e-5\| ≤ C) — funding không quan sát được gì,
  đây là 58% coin-giờ và **không nằm trong bất kỳ store nào hiện có**.
- **Trục B — quỹ đạo trong-giờ:** ngay cả ở giờ không ghim, TWAP hourly xoá sạch dao động 5 phút
  (dwell, số lần đổi dấu, biên độ). Funding chỉ giữ lại một con số/giờ.

Ngoài hai trục đó, premium **KHÔNG** có gì ngoài funding. Đây là cách thu hẹp H13 **trước khi tốn look nào**.

> **Giả định cần kiểm chứng:** C = 5e-4 lấy từ tài liệu HL, **chưa verify bằng dữ liệu local**.
> Phép kiểm rẻ nhất khi có ctx từ box: lấy premium 5-phút của một giờ → TWAP → so với print funding giờ đó.
> Một giờ dữ liệu là đủ. **Đây là việc số 1 cần làm khi rsync ctx về.**

---

## C4 — DATA QUALITY

**Sạch tuyệt đối trên snapshot này:** 0 NULL ở cả 13 cột · tập coin giống hệt giữa 2 poll (176/176,
không coin nào vào/ra) · 0 giá ≤ 0 · 0 dòng `impact_ask < impact_bid` · 0 dòng ask == bid ·
0 OI âm/bằng 0 · 0 `_key` trùng.
`max_leverage` (số dòng): 3→172 · 5→112 · 10→60 · 20→4 · 25→2 · 40→2.

**`day_ntl_vlm`:** tổng $7.8249B (poll-1) → $7.8302B (poll-2). **0 coin giảm**, 10 coin không đổi,
median thay đổi tương đối +3.79e-4 ⇒ **đơn điệu không giảm, đúng như kỳ vọng cho biến cộng dồn**.
Top: BTC $3.952B (50.5%) · ETH $1.274B · HYPE $0.775B · ZEC $0.496B · SOL $0.427B. Top-3 = 76.7%, top-10 = 94.1%.

⚠️ **SEMANTICS CHƯA GIẢI (quan trọng):** rolling-24h hay cộng dồn từ 00:00 UTC?
Poll ở 10:41 UTC = 10.68 h vào ngày; nếu là cộng-dồn-từ-nửa-đêm thì ngoại suy tuyến tính cho BTC ≈ $8.9B/ngày
và toàn universe ≈ $17.6B/ngày. Δ=124 s không phân biệt được hai giả thuyết.
**Phép kiểm quyết định:** một ngày ctx đầy đủ từ box — `day_ntl_vlm` có reset về ~0 lúc 00:00 UTC không?
Cho tới khi giải xong: **cấm dùng `day_ntl_vlm` như "volume hôm nay"**; dùng làm biến xếp hạng thanh khoản thì an toàn.

**Timestamp semantics:** một `ts` phía client cho **toàn bộ universe** mỗi poll; **không có exchange-ts theo coin**.
⇒ mọi field ctx là "as-of poll". Không có rủi ro look-ahead nội tại trong store, nhưng lưới poll ~5 phút
phải được canh về bar-close một cách tường minh (as-of join lùi, không bao giờ tiến).

**Local-vs-box:** stream nhiều ngày nằm trên box Tokyo <server>, campaign này **không chạm**.
Local chỉ có 2 poll. Việc đầu tiên cho Data: rsync `data_store/hl_forward/ctx/` về (≈2-3 MB/ngày).

---

## C5 — SPEC + POWER ANALYSIS

### C5.0 Ba số nền dùng chung (đo tại chỗ, không mượn)

**(a) Tương quan chéo coin của RETURN** (panel HL daily, 365 ngày cuối, 163 coin):
mean pairwise raw = **0.529**; sau khi bỏ market equal-weight = **−0.002**.
⇒ design effect với 50 coin: **26.94 (raw)** vs **1.00 (market-neutral)**.
**Đây là chỗ bảng power ngây thơ sai 27 lần.** Mọi event-study/panel trong hai spec dưới **BẮT BUỘC**
đo return đã trừ market equal-weight, nếu không mẫu hiệu dụng nhỏ hơn 27×.
*(Ghi chú: corr daily là proxy BẢO THỦ cho corr 5-phút — corr nội ngày thường thấp hơn.)*

**(b) Bảng Sharpe/năm — câu trả lời CHÍNH về độ sâu dữ liệu.**
`T_năm = ((z_{1−α/2} + z_{1−β}) / SR_năm)²`, power 0.80. Đúng ở mọi tần suất rebalance, đã hấp thụ
việc gộp danh mục và tương quan chéo.

| SR gộp năm | α = 0.05 | α = 0.05/8 |
|---|---|---|
| 0.5 | 11,459 ngày | 18,670 |
| 1.0 | **2,865** | 4,668 |
| 1.5 | 1,273 | 2,074 |
| 2.0 | 716 | 1,167 |
| 3.0 | **318** | 519 |
| 5.0 | 115 | 187 |
| 8.0 | 45 | 73 |

**(c) Khả thi chi phí** (median daily vol panel HL 365 ngày = **5.233%**).
`d_hoà_vốn` = chi phí vòng / σ mỗi kỳ — hiệu ứng tối thiểu **chỉ để trả phí**:

| horizon | σ/kỳ | d cần (6.5bps/side) | d cần (taker 4.5) | d cần (maker 1.5) | chi phí năm @full turnover (6.5bps) |
|---|---|---|---|---|---|
| 5 phút | 0.308% | **0.422** | 0.292 | 0.097 | 13,666% |
| 15 phút | 0.534% | 0.243 | 0.169 | 0.056 | 4,555% |
| 1 giờ | 1.068% | 0.122 | 0.084 | 0.028 | 1,139% |
| 4 giờ | 2.137% | 0.061 | 0.042 | 0.014 | 285% |
| 1 ngày | 5.233% | **0.025** | 0.017 | 0.006 | 47% |

> **Kết luận cứng:** không có tín hiệu ctx nào dùng được như **taker 5 phút** — cần d = 0.42/quan sát,
> ngoài tầm mọi tín hiệu microstructure thực tế. Dưới ~4 giờ chỉ sống được bằng **maker**, mà bài học
> `rsi2-maker` nói rõ: **edge maker không thể chứng nhận từ lịch sử** (fill model là BRACKET, không phải bound).
> ⇒ **Cả H12 lẫn H13 phải được thiết kế ở horizon ≥ 4 giờ, hoặc ở dạng overlay/conditioning trên vị thế đã có.**

---

### C5.1 SPEC — **H12: OI-shock → returns**

**(a) Câu chữ pre-registerable**
> Trên rổ PIT top-50 perp HL theo `day_ntl_vlm` (shift-1), một **OI burst** tại mốc 5 phút t
> (`|ΔOI/OI|_t > 3·σ_{t−1}`, σ = ts_std(ΔOI/OI, 288) đã shift-1) dự báo **market-neutral CAR**
> trên horizon H ∈ {4h, 12h, 24h}, với DẤU phụ thuộc lớp dòng tiền
> `flow_class = sign(ΔOI) × sign(Δlog mid_px)`:
> `(−,−)` = long-unwind → **đảo chiều dương**; `(+,+)` = long-build → **tiếp diễn dương**.
> Vào lệnh sớm nhất tại t+1 (sau khi bar burst đóng).

**(b) MECHANISM** — bốn tổ hợp dấu (ΔOI, Δpx) phân loại dòng tiền thành mở vị thế vs đóng vị thế.
Unwind cưỡng bức tạo price impact tạm thời mà người cấp thanh khoản được trả để hấp thụ (risk-premium
vi cấu trúc, có cơ chế thật). Position-building phản ánh dòng tiền có thông tin → tiếp diễn.
HL **không có** feed thanh lý công khai (DATA.md §3, và heuristic zero-hash ≈20% prints — không dùng được),
nên `OI giảm mạnh + giá giảm mạnh` là **proxy thanh lý duy nhất có được** và phải tự nhận là proxy.
⚠️ **Prior của lab đi ngược vế đảo chiều**: "dump CONTINUES" đã được xác nhận **3 lần độc lập**
(dump-on-volume, down-streak, crash-event 38 ô). PREREG H12 phải ghi prior này và coi vế `(−,−)`-đảo-chiều
là **giả thuyết đối kháng với sổ**, không phải mặc định.

**(c) Features (chính xác)** — mọi thứ lấy từ cùng file ctx, cùng mốc `ts`:
```
oi_ret_t   = (open_interest_t − open_interest_{t−1}) / open_interest_{t−1}
sigma_t    = ts_std(oi_ret, 288) shift 1                 # 288 = 1 ngày @5 phút
burst_t    = |oi_ret_t| > 3 * sigma_t
px_ret_t   = log(mid_px_t) − log(mid_px_{t−1})           # mid_px, KHÔNG phải oracle_px (C1.4)
flow_class = (sign(oi_ret_t), sign(px_ret_t))            # 4 ô
CAR_H      = Σ_{k=1..H} [px_ret_{t+k} − mkt_ret_{t+k}],  mkt = equal-weight universe  # C5.0(a)
controls   = impact_spread_t, premium_t, Δpremium_t, rank(day_ntl_vlm), coin-age
```
**Điểm mạnh hiếm:** ctx cho **feature và outcome trên cùng lưới thời gian** (mid_px 5 phút) ⇒ không cần join chéo store.

**(d) Độ sâu dữ liệu tối thiểu**
Từ C2.2: **2.03 burst/coin/ngày** ở 15 phút. Ở 5 phút, hai đầu bracket khai rõ:
*thấp* = số sự kiện bảo toàn (2.0/coin/ngày, coi burst là biến cố rời rạc);
*cao* = giữ nguyên tỉ lệ theo bước (2.12% × 288 = 6.1/coin/ngày). Serial deff 1.5 (ac1(\|ΔOI\|)=0.198).

| d | α | n events cần | ngày (rate thấp) | ngày (rate cao) |
|---|---|---|---|---|
| 0.05 | 0.05/8 | 7,673 | 77 | 25 |
| 0.10 | 0.05/8 | 1,918 | **19** | 6 |
| 0.20 | 0.05/8 | 480 | 5 | 2 |
*(market-neutral. Trên return THÔ nhân 26.94: d=0.10 → 512 / 162 ngày.)*

> **KHUYẾN NGHỊ (power ≠ đủ):** power nói 19 ngày; **graveyard nói 90+**.
> Mọi kill trong lab này là artifact **tail/regime**, không phải thiếu power (xs-funding-carry: top-20 ngày = 115% pnl;
> jump-response A3: top-20 ngày = 128%). Với 19 ngày không thể chạy crash-strip hay sub-period của G2.
> **Ngưỡng mở H12 = 90 ngày ctx** (≈ 2026-11-24 nếu box chạy liên tục từ 2026-08-26) cho verdict MÔ TẢ;
> **claim giao dịch được cần ≈ 519 ngày** (bảng C5.0(b), SR 3.0 @ α/8).

**(e) Pass-bar + neutralization + kill-mode dự kiến**
- Neutralization bắt buộc: {mom7-h1, mom1-h1} (luật G1 của lab) **+ px_ret_t cùng bar** (burst và return
  đồng thời xác định lẫn nhau) **+ impact_spread** (thanh khoản).
- G2 đầy đủ: cost ×1.5, delay +1 bar, sub-period, **crash-strip bỏ 20 sự kiện tốt nhất**, đổi rổ top-30/top-80/bỏ top-5.
- Chi phí: horizon ≥ 4h (C5.0(c)); ở 4h cần d ≥ 0.061 chỉ để hoà vốn.
- **Kill-mode dự đoán:** ① *type-3 tail* — toàn bộ hiệu ứng nằm trong 2-3 cascade toàn thị trường
  (khả năng cao nhất, khớp 3 tiền lệ); ② *type-1* — sau khi trung hoà px_ret cùng bar thì burst hết thông tin
  (burst chỉ là volatility proxy); ③ *type-2* — sống gross ở 5-15 phút, chết vì phí; ④ *artifact* —
  OI báo cáo bị làm tròn/trễ tạo burst giả (kiểm: phân phối `oi_ret` có atom tại 0 = 13.1% ở snapshot).

**(f) GRAVEYARD-CHECK riêng** — `crash-event-2026-08` (bounce tổng quát ĐÓNG VĨNH VIỄN, crash tiếp diễn),
`jump-response` (A3 = xổ số sự kiện), `dump-on-volume` (dump tiếp diễn), `sign-patterns` (down-streak tiếp diễn).
H12 khác ở chỗ trigger là **OI (vị thế)** chứ không phải **giá**, và phân lớp theo dấu ΔOI — thông tin mà mọi
corpse trên **không có**. Nếu H12 chết theo đúng kiểu "tiếp diễn" thì đó là lần thứ 4 ⇒ **đóng luôn hướng
event-reversal** theo luật §RESEARCH MEMORY.

---

### C5.2 SPEC — **H13: premium oscillation** (đã bị C3.4 thu hẹp mạnh)

**(a) Câu chữ pre-registerable** — CHỈ trên hai trục mới của C3.4:
> Trên tập con coin có premium **chưa bị chặn ngưỡng** (decile impact-spread 0–1, P(premium=0) = 0.139/0.457
> ⇒ ≈ 35 coin), và **giới hạn ở các giờ funding bị ghim** (`|funding − 1.25e-05| < 1e-9`, tức premium nằm trong
> dải chết), các đặc trưng **quỹ đạo trong-giờ** của premium — biên độ, dwell, số lần đổi dấu — dự báo
> market-neutral return ở horizon H ∈ {4h, 1 ngày}.

**(b) MECHANISM** — premium là **áp lực sổ lệnh bị chặn ngưỡng** (C1.1): premium > 0 nghĩa là bên impact-ask
đã bị mua xuyên qua oracle, tức cầu đòn bẩy hung hăng gặp depth mỏng. Hai cơ chế đối nghịch:
(i) tồn kho/cấp thanh khoản → áp lực hoàn nguyên khi maker nạp lại sổ (trả tiền cho người cấp thanh khoản);
(ii) dòng tiền có thông tin → áp lực tiếp diễn. Prior lab nghiêng mạnh về (ii).
**Điều kiện tồn tại của H13 (đã chứng minh ở C3.4):** trong dải chết, funding là hằng số ⇒ đây là thông tin
**không tồn tại trong bất kỳ store nào hiện có**. Ngoài dải chết, premium là biến đổi affine của funding
⇒ **CẤM** — trùng H08/funding-dynamics đã chết 0/10 và 0/16.

**(c) Features**
```
prem_t     = premium (bps của oracle)                      # deterministic, C1.1
active_t   = (prem_t != 0)                                 # trạng thái on/off; 15.9% lật mỗi 124 s
spread_t   = (impact_ask − impact_bid)/mid_px              # NGƯỠNG chặn — control BẮT BUỘC (Spearman −0.447)
# quỹ đạo trong-giờ (trục B) — gộp 12 mốc 5 phút của mỗi giờ:
prem_amp_h   = max(prem) − min(prem) trong giờ h
prem_dwell_h = số mốc liên tiếp dài nhất giữ nguyên dấu
prem_flip_h  = số lần đổi dấu trong giờ
prem_absmean_h = mean(|prem|) trong giờ
prem_active_share_h = mean(active) trong giờ
# trục A gating:
pinned_h = |funding_h − 1.25e-05| < 1e-9
outcome  = market-neutral forward return (mid_px), H ∈ {4h, 1d}
```
⚠️ **Bắt buộc về mô hình:** 68.2% quan sát premium **đúng bằng 0**. Một z-score thường sẽ bị khối zero chi phối.
Phải dùng **mô hình hai phần** (P(active) và độ lớn \| active) hoặc Tobit — khai rõ trong PREREG.
**Pool thống kê XS: MEMBERS** (PIT top-N), theo PREREG-CHECKLIST §1.

**(d) Độ sâu dữ liệu tối thiểu**
Persistence đo được: Spearman(premium, Δ=124 s) = 0.779 [0.682, 0.857] ⇒ ngoại suy AR(1) sang 5 phút
ρ = 0.548 [0.397, 0.689] ⇒ **serial deff 3.42 [2.32, 5.44]**.
Bảng đếm-quan-sát cho ra ~1-7 ngày ở d=0.02-0.05 — **con số này VÔ NGHĨA cho một claim giao dịch được**
và được ghi ở đây chỉ để bác bỏ nó: nó coi mỗi quan sát coin×5-phút là một mẫu độc lập về "alpha",
trong khi thứ ta cần là số **episode thị trường độc lập**.
**Số chi phối là bảng Sharpe/năm (C5.0b), và vì chi phí ép horizon ≥ 4h (C5.0c), H13 thực chất là tín hiệu
tần suất thấp:**

| dạng dùng | ngưỡng mở tối thiểu | ghi chú |
|---|---|---|
| Sàng mô tả Tier-1 (có TRAIN/TEST) | **180 ngày ctx** | ≈ 2027-02-22; đủ ~180 quan sát XS ngày |
| Claim giao dịch được, SR gộp 3.0, α=0.05/8 | **519 ngày** | ≈ 2028-01 |
| Claim giao dịch được, SR gộp 1.5 | 2,074 ngày | không thực tế |

> **Trần verdict trung thực:** với dữ liệu ctx tích luỹ tới hết 2027, H13 **không thể** đạt VALIDATED
> (G3 DSR trên ~1 năm dữ liệu, sau khi tính multiplicity, gần như chắc chắn fail). Trần thực tế = **FORWARD-WATCH**.
> Nói trước điều này để không ai kỳ vọng sai sau khi đốt 8 look.

**(e) Pass-bar + kill-mode dự kiến**
- Neutralization: {mom7-h1, mom1-h1} **+ spread_t** (ngưỡng chặn) **+ rank(day_ntl_vlm)** **+ funding_h**
  (t gia tăng so với funding là **điều kiện sống còn** — H08 đã chết đúng chỗ này).
- Rổ chỉ ~35 coin ⇒ tercile L/S rất mỏng; phải báo cả bản top-20 và top-50 (kiểm robustness rổ, G2d).
- **Kill-mode dự đoán:** ① *type-4 redundant* — premium chỉ là impact-spread (thanh khoản) đội lốt;
  Spearman(spread, \|prem\|) = −0.447 đã cảnh báo; ② *censoring artifact* — "premium ≠ 0" tương quan với
  volatility, tạo quan hệ giả; ③ *type-2 cost* — sống ở 5 phút, chết ở mọi horizon trả được phí;
  ④ *trùng funding* — nếu quên gate `pinned_h`, H13 trở thành H08 lần 3.

**(f) GRAVEYARD-CHECK riêng** — `H08 funding-spread HL-only` (0/10: carry thật nhưng ĐÃ ĐỊNH GIÁ),
`funding-dynamics ×6` (0/16: derivative của funding cũng chết, turnover ăn sạch gross whisper),
`XS funding-carry level` (type-3), `Coinbase premium ETH` (raw signal = artifact USDT-basis — **object khác hẳn**:
đó là premium giá giao ngay giữa HAI sàn, còn đây là premium impact-vs-oracle **trong cùng một sàn**).
**Điểm khác biệt sống còn của H13 so với 3 corpse funding:** gate `pinned_h` — nó cắt bỏ đúng cái phần
mà 3 corpse kia đã test và đã chết, chỉ giữ lại phần funding **về mặt toán học không quan sát được**.
Nếu PREREG H13 không có gate này thì nó **không được phép chạy**.

---

## TỔNG KẾT — 6 sự thật mang đi

1. **`premium` là hàm định danh của (oracle, impact_bid, impact_ask)** — sai số 4.9e-11 trên 352/352 dòng.
   Nó là order-book pressure **bị chặn ngưỡng**, và ngưỡng chính là impact spread.
2. **57.7% coin-giờ (61% năm 2026) có funding ĐÚNG bằng hằng số 1.25e-05.** Trên vùng đó funding là hàm hằng
   của premium ⇒ premium có bậc tự do mà funding không thể có. 23.4% coin-ngày ghim cả 24 giờ.
3. **Nhưng ngoài dải chết, premium chỉ là biến đổi affine của funding** ⇒ trùng hoàn toàn với 2 corpse đã chết.
   H13 hợp lệ **chỉ khi** gate vào các giờ ghim + quỹ đạo trong-giờ.
4. **Premium sống ở coin thanh khoản, chết ở đuôi**: P(premium=0) từ 0.139 (decile spread chặt nhất)
   lên 0.944 (rộng nhất). Rổ dùng được của H13 ≈ 35 coin, không phải 176.
5. **Chi phí đóng cửa mọi thứ dưới 4 giờ**: taker 5 phút cần d = 0.42/quan sát chỉ để hoà vốn.
   Maker thì bài học rsi2 cấm chứng nhận bằng lịch sử.
6. **Ngưỡng mở: H12 = 90 ngày ctx, H13 = 180 ngày** (power nói ít hơn nhiều, nhưng graveyard của lab
   toàn kill kiểu tail/regime — 19 ngày không chạy nổi crash-strip). Claim giao dịch được: ≈ 519 ngày ở SR 3.0.

## VIỆC BÀN GIAO (đề xuất, PM/Data quyết)

| # | Việc | Chi phí | Vì sao |
|---|---|---|---|
| 1 | **rsync `data_store/hl_forward/ctx/` từ box về local** | ~2-3 MB/ngày | bỏ chặn C1.5-hourly, C2.2-thật, C2.3 |
| 2 | Verify hằng số clamp C: premium 5-phút một giờ → TWAP → so print funding | 1 giờ dữ liệu | C3.4 đang dựa trên C=5e-4 lấy từ tài liệu |
| 3 | Giải semantics `day_ntl_vlm` (reset 00:00 UTC?) | 1 ngày dữ liệu | đang cấm dùng như "volume hôm nay" |
| 4 | Bắt L2 + ctx **cùng chu kỳ request** vài giờ | nhỏ | định danh impact notional (C1.6 UNRESOLVED) |
| 5 | Ghi vào `DATA.md`: funding HL **bắt đầu từ 2024-01** | 1 dòng | 2023 share-pinned 0.19 vs 0.59-0.61 = cơ chế khác |
| 6 | Ghi vào `DATA.md`: ctx dùng `mid_px` cho return, KHÔNG dùng `oracle_px` | 1 dòng | C1.4: lệch tới hàng chục bps ngoài majors |
