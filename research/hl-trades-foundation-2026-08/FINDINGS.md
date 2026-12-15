# hl-trades-foundation-2026-08 — FINDINGS

**Loại:** DESCRIPTIVE / FOUNDATION. **KHÔNG có return-prediction claim nào trong tài liệu này.**
PREREG đóng băng trước khi tính: `PREREG.txt` sha256 `9e80e824a9bd2478e6051ce0d24b061290aade60a72c45453f130cb60db63a2c`.
Sản phẩm chính = DESIGN SPEC + yêu cầu độ sâu dữ liệu cho H14/H15/H16 (AGENDA nhóm B).

---

## 0. TL;DR

1. **Dữ liệu local KHÔNG phải "vài ngày" — nó là 60 GIÂY.** 432 trades, một cửa sổ
   2026-08-26 10:40:57→10:41:57 UTC. Đây đúng bằng run smoke-test `--seconds 45` trong
   README collectors. `data_store/` không được rsync (README bước 1), nên toàn bộ dữ liệu
   collector chạy trên box từ 2026-08-26 **chưa có ở local**. Không chạm box (đúng scope).
2. **PHÁT HIỆN GIÁ TRỊ NHẤT — schema semantics đã được CHỨNG MINH, không còn là giả định.**
   `users = [buyer, seller]` và `side` = phía AGGRESSOR (taker). Bằng chứng 62/62 sạch
   (§F2.4). Trước campaign này, tên cột `user_buyer`/`user_seller` chỉ là **giả định của
   collector** (`hl_trades_ws.py:63` gán `users[0]→user_buyer` không kiểm chứng). Cả H14,
   H15, H16 đều đứng hoặc sập trên câu hỏi này.
3. **Fill row ≠ order.** 432 fill rows = chỉ **240 sweeps** (một lệnh taker ăn nhiều lệnh
   maker). Một lệnh $701k xuất hiện thành **22 dòng**. Mọi thống kê "per print" sai tới 22×
   ở đúng vùng đuôi mà H15/H16 quan tâm. **Đơn vị quan sát bắt buộc = sweep (order), không
   phải fill row.**
4. **Zero-hash KHÔNG phải liquidation — bằng chứng mới, mạnh hơn lý lẽ cũ.** 19.7% số print
   nhưng chỉ **1.2% notional**; median $21 vs $200 (MW p=1.4e-9). Liquidation phải là lệnh
   TO; đây là lệnh BÉ NHẤT sổ. Xác nhận và củng cố verdict cũ của lab.
5. **Độ sâu cần thiết (dẫn xuất, không phải đoán): ~90 ngày ở horizon 5-15 phút mở khoá cả
   ba giả thuyết. Horizon 1h là BẤT KHẢ THI** (541-1217 ngày) → AGENDA H14 ghi "5m-1h" cần
   sửa: bỏ đầu 1h.

---

## 1. DỮ LIỆU LOCAL THỰC TẾ (kiểm kê, không chạm box)

| file | rows | span | cửa sổ UTC |
|---|---|---|---|
| `trades/BTC/20260826.parquet` | 178 | 51.9s | 10:41:03.706 → 10:41:55.577 |
| `trades/ETH/20260826.parquet` | 145 | 60.0s | 10:40:57.063 → 10:41:57.062 |
| `trades/SOL/20260826.parquet` | 109 | 45.6s | 10:41:10.356 → 10:41:55.916 |
| **TỔNG** | **432** | **~60s** | **một thời điểm, một ngày** |

Khớp chính xác README (`432 trades: BTC 178 / ETH 145 / SOL 109`) ⇒ đây là run test, không
phải dữ liệu production. `l2/` chỉ 1 snapshot/coin, `ctx/` chỉ 2 timestamp. Tổng 56 KB trades.

**Hệ quả đóng băng trong PREREG §1 (đã tuân thủ):** không có biến thiên theo giờ, theo ngày,
và **cross-day address retention là BLOCKED** (chỉ 1 ngày). Mọi số "/ngày" dưới đây là ngoại
suy có nhãn GIẢ ĐỊNH, không phải đo được.

**Schema (verified):** `tid:int64, ts:int64(ms), coin, side{A,B}, px, sz, hash, user_buyer, user_seller`.

---

## 2. F1 — VOLUME & PHÂN PHỐI SIZE

| coin | n | trades/s | notional cửa sổ | EXTRAP trades/ngày | EXTRAP notional/ngày |
|---|---|---|---|---|---|
| BTC | 178 | 3.43 | $994,627 | ~296k | ~$1.66B |
| ETH | 145 | 2.42 | $200,053 | ~209k | ~$288M |
| SOL | 109 | 2.39 | $387,880 | ~207k | ~$736M |

> GIẢ ĐỊNH: arrival rate hằng số. Thực tế có diurnal + burst ⇒ **chỉ dùng như order-of-magnitude.**

**Phân phối notional/print (USD, pooled n=432):** p1 $1.16 · p5 $10.23 · p25 $14.43 ·
**p50 $157.83** · p75 $1,606 · p90 $5,479 · p95 $24,870 · p99 $65,010 · max $80,312.
Trải **5 bậc thập phân** ($1 → $80k).

**Tập trung (pooled, bootstrap 95% CI, B=10000):**
- top-1% print = **22.7%** notional [17.7, 29.7] (k=5 print — nhỏ, đọc CI)
- top-5% print = **67.6%** [59.7, 73.6]
- top-10% print = **84.3%** [79.6, 87.5]
- Gini = **0.882**

⇒ Order flow HL cực lệch đuôi: ~10% lệnh mang ~85% notional. Đây là điều kiện *thuận lợi*
cho H15 (large-print có thật, không phải hiếm), nhưng xem §3 — con số này tính trên fill row
nên còn bị thổi phồng bởi sweep fragmentation.

---

## 3. F2 — CẤU TRÚC ĐỊA CHỈ (phần độc quyền của HL)

**Đếm (pooled 60s):** 244 địa chỉ duy nhất (union), 36 địa chỉ xuất hiện ở cả hai vai,
1.77 fill/địa chỉ. Xuất hiện ≥2 lần: 145; ≥5 lần: 48; ≥10 lần: 14; max 56.

**Tập trung notional theo địa chỉ (tính cả hai vai):** top-1 = 22.2%, top-5 = 45.4%,
top-10 = **57.6%**, HHI = 0.074. Per-coin lệch hơn nữa (SOL top-10 = 88%, HHI 0.242).

### F2.4 — SEMANTICS: hai giả thuyết loại trừ nhau, đã phân định DỨT ĐIỂM

`hl_trades_ws.py:63` gán `users[0]→user_buyer, users[1]→user_seller` **không kiểm chứng**.
Hai cách đọc khả dĩ: `H_buyer: users=[buyer,seller]` vs `H_taker: users=[taker,maker]`.

**(a) Tick test (contemporaneous, không có horizon):**

| | P(side=B \| uptick) | P(side=B \| downtick) | Fisher p |
|---|---|---|---|
| BTC | 0.842 | 0.482 | 5.9e-05 |
| ETH | 0.829 | 0.122 | 9.0e-11 |
| SOL | 0.922 | 0.714 | 0.021 |
| **POOLED** | **0.866** | **0.416** | **2.7e-15** |

⇒ `side` bám chặt phía chủ động đẩy giá ⇒ **side = phía AGGRESSOR/TAKER**.

**(b) Sweep-constancy test — bằng chứng quyết định (62/62):**

Cơ chế: một sweep = 1 lệnh taker khớp N lệnh maker ⇒ địa chỉ **taker là địa chỉ HẰNG** qua
các fill của sweep. Trên sweep `side='A'` (aggressor BÁN): nếu `users=[buyer,seller]` thì slot
hằng phải là `users[1]`; nếu `users=[taker,maker]` thì phải là `users[0]`. **Loại trừ nhau.**

| sweep | n | `users[0]` hằng | `users[1]` hằng |
|---|---|---|---|
| side='A' (aggressor bán) | 32 | **1/32** | **32/32** |
| side='B' (aggressor mua) | 30 | **30/30** | **0/30** |

**VERDICT: `users = [buyer, seller]` ✅ (tên cột collector ĐÚNG) và `side` = phía taker.**
Quy tắc suy ra taker (dùng cho mọi campaign sau):

```
taker_addr = user_buyer  if side == 'B' else user_seller
maker_addr = user_seller if side == 'B' else user_buyer
```

Kiểm chứng độc lập: purity test trên 48 địa chỉ ≥5 lần — purity(H_buyer)=0.880 vs
purity(H_taker)=0.749, permutation p<0.0005 (B=2000); 39 địa chỉ "thuần vai" tuyệt đối
dưới H_buyer. Và **187/187 sweep non-zero-hash có đúng 1 taker** dưới quy tắc trên.

### F2.5 — Vai trò tách sạch (48 địa chỉ ≥5 lần)

| vai | số địa chỉ | tổng notional |
|---|---|---|
| MAKER (taker_frac ≤ 0.2) | 23 | $362,612 |
| TAKER (taker_frac ≥ 0.8) | 18 | $1,180,631 |
| MIXED | 7 | $411,543 |

Ví dụ minh hoạ: `0xc47e252e` 44 lần, **luôn** ở vai maker (quote hai chiều, print ~$11) —
market maker thuần. `0xabbaca97` 22 fill, **một lệnh taker mua $701k duy nhất**.

> **Đây là lợi thế dữ liệu mà không venue nào khác cho free**: tách được flow chủ động
> (directional) khỏi flow thụ động (liquidity provision) ở mức địa chỉ. Nhưng nó chỉ dùng
> được vì §F2.4 đã chốt semantics — nếu đọc nhầm, "smart money" tìm ra sẽ chính là market
> maker, tức là học ngược dấu.

---

## 4. F3 — SWEEP: fill row KHÔNG phải đơn vị quan sát

| | |
|---|---|
| fill rows | 432 |
| **sweeps thực (order)** | **240** (187 non-zero-hash + 53 nhóm zero-hash) |
| fill/sweep trung bình | 2.23 (BTC) · 1.42 (ETH) · 1.88 (SOL) |
| fill/sweep max | **22 (BTC)** · **29 (SOL)** |
| % fill row nằm trong sweep nhiều fill | **71.9% (BTC)** · 49.7% (ETH) · 66.1% (SOL) |
| 1 taker/sweep (non-zero-hash) | **187/187 = 100%** |
| hash trải nhiều ts | 0/3 coin ⇒ `(ts,hash)` ≡ `hash` |

**Hệ quả định lượng cho H16:** đếm theo fill thổi phồng số *quyết định* của taker tới **22×**.

| | theo FILL | theo ORDER (sweep) |
|---|---|---|
| địa chỉ taker có ≥5 hoạt động trong 60s | 21 | **8** |
| bội số thổi phồng tổng thể | — | **1.69×** (max 22×) |

**CAVEAT zero-hash:** mọi print zero-hash chia sẻ cùng một hash ⇒ gộp theo `(ts,hash)` sẽ
trộn các lệnh không liên quan; chỉ 39/53 nhóm zero-hash có 1 taker. **Gom zero-hash theo
`(ts, taker_addr)` thay vì hash.**

---

## 5. F4 — ZERO-HASH: đóng đinh "KHÔNG phải liquidation"

| | share PRINT (Wilson 95%) | share NOTIONAL (boot 95%) | median $ zero vs normal | Mann-Whitney |
|---|---|---|---|---|
| BTC | 26.4% [20.5, 33.3] | **1.55%** [0.71, 3.14] | $20.5 vs $173 | p=6.8e-4 |
| ETH | 16.6% [11.4, 23.4] | **0.38%** [0.17, 0.82] | $14.0 vs $200 | p=2.6e-7 |
| SOL | 12.8% [7.8, 20.4] | **0.74%** [0.25, 1.86] | $158 vs $500 | p=0.052 |
| **POOLED** | **19.7% [16.2, 23.7]** | **1.20% [0.64, 2.05]** | **$21 vs $200** | **p=1.4e-9** |

KS trên log10-notional: D=0.317, p=1.4e-06. Jaccard tập địa chỉ zero vs normal = 0.139.

**Lập luận mới, mạnh hơn cái cũ:** lý lẽ cũ của lab là "20% thì quá nhiều để là liquidation".
Bằng chứng ở đây sắc hơn: zero-hash chiếm 19.7% *số lệnh* nhưng chỉ **1.2% notional**, và là
nhóm **NHỎ hơn** ~10× theo median. Liquidation cưỡng bức phải là lệnh **TO**. Zero-hash là
đuôi *nhỏ nhất* của sổ ⇒ **không nhất quán với giả thuyết liquidation** (nhất quán hơn với
fill không gắn tx L1: TWAP con/khớp nội bộ). **Giữ nguyên: mọi hypothesis liquidation trên HL = BLOCKED.**

---

## 6. F5 — DATA QUALITY: sạch

| kiểm tra | BTC | ETH | SOL |
|---|---|---|---|
| duplicate tid (trong file) | 0 | 0 | 0 |
| ts giảm theo thứ tự dòng file | **0** | **0** | **0** |
| gap giữa print: median / p95 / max (ms) | 0 / 1338 / 4432 | 68 / 1836 / 3965 | 0 / 1898 / 6621 |
| px≤0, sz≤0, null, địa chỉ sai format, self-trade | 0 | 0 | 0 |
| ts nằm trong đúng ngày của tên file | ✅ | ✅ | ✅ |

duplicate tid chéo coin = 0; 432 tid duy nhất toàn cục.

**Hai lưu ý vận hành:**
1. **`tid` KHÔNG tăng đơn điệu theo thời gian** — không dùng tid để sắp thứ tự/chia train-test.
   Dedup theo tid vẫn đúng; sắp xếp phải theo `ts` (ts monotonic theo thứ tự dòng file: 0 vi phạm).
2. **median gap = 0 ms** (BTC/SOL) vì nhiều fill chia sẻ đúng một timestamp — chính là sweep
   ở §4, không phải lỗi clock.
3. Chỉ có 60s nên **không kết luận được về gap mất kết nối WS**. Cần chạy F5 lại trên dữ liệu box.

---

## 7. F3/POWER — ĐỘ SÂU DỮ LIỆU CẦN THIẾT (dẫn xuất)

Công thức: `n = ((z_{1-α/2m} + z_{0.80}) / d)^2`, power 0.80, α=0.05 chia Bonferroni cho m look.

### 7.1 Vì sao con số ngây thơ ("2 ngày") bị bác bỏ

Ngoại suy số print của một địa chỉ trong 60s ra cả ngày cho ~6,600 print/ngày ⇒ "2 ngày là đủ".
**Sai, vì hai lý do đã ghi trong PREREG §1:** (i) **length-bias** — cửa sổ 60s chỉ nhìn thấy
địa chỉ đang hoạt động đúng phút đó; (ii) **burstiness** — giả định nó giao dịch với tốc độ
burst suốt 24h. Con số này chỉ giữ như **chặn dưới của số ngày**. Tương tự, H15 ngoại suy ra
3,291 lệnh ≥$250k/ngày từ **k=2 sự kiện** — Poisson 95% CI = **[399, 11,890]**, rộng 1.5 bậc.

**Ràng buộc thật không phải "đủ sự kiện" mà là "đủ TÌNH HUỐNG THỊ TRƯỜNG độc lập".** Sự kiện
trong cùng một bar horizon là *một* quan sát; sự kiện trong cùng một ngày chia chung regime.
Vì vậy mọi con số dưới đây neo vào **bar không chồng lấn**, không neo vào số print.

### 7.2 Bảng chính — số NGÀY cần, theo bar và effect size (m=5 biến thể)

| bar | IC=0.01 | IC=0.02 | IC=0.03 | IC=0.05 | IC=0.10 |
|---|---|---|---|---|---|
| 1 phút | 81 | 20 | 9 | 3 | 1 |
| **5 phút** | 406 | **101** | **45** | **16** | 4 |
| **15 phút** | 1,217 | 304 | **135** | **49** | 12 |
| 1 giờ | 4,866 | 1,217 | **541** | 195 | 49 |
| 4 giờ | 19,465 | 4,866 | 2,163 | 779 | 195 |

> Gộp 3 coin chỉ chia được n nếu residual độc lập — BTC/ETH/SOL tương quan mạnh, nên **không
> tính giảm 3×**. IC là **THAM SỐ, không phải số đo** — campaign này không có (và bị cấm có)
> ước lượng IC. Dải 0.01-0.10 được lập bảng để bao trọn vùng mà kết luận đổi chiều; researcher
> của H14/H15/H16 phải **khai IC tối thiểu đáng deploy trong PREREG của họ** rồi đọc số ngày
> tương ứng, thay vì lấy một con số ở đây làm mặc định.

### 7.3 H16 — thiết kế per-address là BẤT KHẢ THI, phải đổi thiết kế

Nếu chấm điểm & test **từng địa chỉ** (m = số địa chỉ), Bonferroni + **address churn** giết
thiết kế: với retention ngày `r`, tổng quan sát trọn đời của một địa chỉ = `rate/(1-r)`, hữu hạn.
Nếu `n_required > rate/(1-r)` thì **không độ sâu lịch nào cứu được** — địa chỉ biến mất trước.

*(ô = tốc độ order/ngày TỐI THIỂU để địa chỉ đạt đủ quan sát trước khi churn, quét r ∈ {0.2…0.95})*

| d (per-order Sharpe) | m=50 địa chỉ | m=500 địa chỉ |
|---|---|---|
| 0.05 | chỉ đạt khi ≥500 order/ngày | ≥500 order/ngày |
| 0.10 | ≥100 order/ngày | ≥500 order/ngày |
| 0.20 | ≥50 order/ngày | ≥50 order/ngày |

Chỉ **6/30** ô khả thi ở (d=0.05, m=50) và **5/30** ở (d=0.05, m=500) — phần lớn tổ hợp
(tốc độ, retention) **không bao giờ** đạt significance ở mức từng địa chỉ.

Mà §4 cho thấy trong 60s chỉ **8 địa chỉ taker có ≥5 order**, và nhóm hoạt động dày nhất lại
**chủ yếu là MAKER** (§F2.5) — tức không phải "smart directional money" mà H16 nhắm tới.

**⇒ Thiết kế bắt buộc cho H16 = PERSISTENCE, m=1** (một test duy nhất): xếp hạng địa chỉ ở
period-1, đóng băng danh sách, test flow của top-decile ở period-2 out-of-sample.

| bar | IC OOS=0.02 | 0.03 | 0.05 | 0.10 |
|---|---|---|---|---|
| 5 phút (TỔNG, split 50/50) | 136 | **61** | 22 | 6 |
| 15 phút (TỔNG) | 409 | 182 | 65 | 16 |
| 1 giờ (TỔNG) | 1,635 | 727 | 262 | 65 |

---

## 8. SPEC — H14 taker-flow imbalance

**Hypothesis pre-registerable:**
> Trên BTC/ETH/SOL, taker-flow imbalance `TFI` tính trên bar 5 phút không chồng lấn có
> IC dương với return 5 phút kế tiếp (`sign` declared = DƯƠNG, momentum-of-flow), sau khi
> neutralize theo return bar hiện tại và volume. Gate: IC OOS > 0 với t > 3.0 trên TEST
> chạy một lần, và sống sót cost 6.5bps ở turnover ngụ ý.

**Features (đơn vị = SWEEP, không phải fill):**
```
taker_addr = user_buyer if side=='B' else user_seller           # F2.4-verified
sweep      = groupby(coin, ts, hash)  [zero-hash: groupby(coin, ts, taker_addr)]
signed_ntl = sum(px*sz) per sweep * (+1 if side=='B' else -1)
TFI_t      = sum(signed_ntl in bar t) / sum(|signed_ntl| in bar t)      # ∈ [-1,1]
TFI_cnt_t  = (n_buy_sweeps - n_sell_sweeps) / n_sweeps                 # robust, size-free
TFI_ex_mm  = như TFI nhưng loại sweep có taker ∈ tập MAKER (F2.5)      # variant chính
mid_t      = last trade px trong bar (L2 collector đang TẮT)
ret        = log(mid_{t+1}/mid_t), KHÔNG chồng lấn
```
**Biến thể đếm vào multiplicity: m=5** (TFI, TFI_cnt, TFI_ex_mm × 2 horizon). Khai trước.

**Độ sâu tối thiểu: 45 ngày** (IC=0.03) / **101 ngày** (IC=0.02) ở bar 5 phút.
**⚠️ Sửa AGENDA:** H14 hiện ghi horizon "5m-1h". **Đầu 1h phải bỏ** — cần 541-1,217 ngày,
tức 1.5-3.3 năm collector chạy liên tục. Chỉ giữ 5m và 15m.

**Confounds bắt buộc kiểm (graveyard):** (1) rsi2-maker — nếu tín hiệu chỉ sống ở fill maker,
nó là fill artifact ⇒ bắt buộc gate dwell-fill của `sim.py`; (2) coinbase-premium — signal thô
có thể là artifact của funding/basis ⇒ neutralize theo funding từ `ctx` store; (3) TFI tương
quan cơ học với return *cùng* bar ⇒ phải test trên bar KẾ TIẾP, không chồng lấn.

---

## 9. SPEC — H15 large-print detection

**Hypothesis pre-registerable:**
> Một sweep taker đơn lẻ có notional ≥ Q99 của phân phối sweep 30 ngày trượt (PIT) được
> theo sau bởi return 5 phút CÙNG DẤU với hướng sweep (declared: CONTINUATION, dương).
> Gate: mean signed return sau cost > 0 với t > 3.0; **LIFT so với nhóm chứng > 1.0**
> (nhóm chứng = TẤT CẢ sweep cùng bar/cùng giờ, không lọc size); và **không biến mất** khi
> loại các sweep mà taker ∈ tập MAKER.

> **Nhóm chứng là BẮT BUỘC** (PREREG-CHECKLIST mục 6, bài học delisting-anatomy 2026-08-30):
> H15 là claim *chọn lọc* — nếu mọi sweep đều được theo sau bởi continuation thì "large"
> không đóng góp gì, và một gate kiểu "hit-rate ≥ X%" sẽ pass trong khi lift < 1. Phải báo
> effect của nhóm large **cạnh** base-rate của toàn bộ sweep, cùng thang đo.

**Features:**
```
sweep_notional = sum(px*sz) trong sweep            # KHÔNG dùng notional của fill row
sweep_n_fills  = số fill (độ sâu ăn qua sổ = proxy urgency)
sweep_px_span  = max(px)-min(px) trong sweep       # slippage tự gây = proxy impact
is_large_t     = sweep_notional >= rolling_quantile(0.99, 30d, PIT)   # ngưỡng PIT, KHÔNG full-sample
```
**⚠️ Bẫy số 1 (định lượng ở §4):** dùng fill row thay vì sweep làm sai lệch **tới 22×** đúng
ở đuôi lớn — một lệnh $701k biến thành 22 "print" cỡ $32k. Toàn bộ H15 sẽ đo nhầm đối tượng.
**⚠️ Bẫy số 2:** ngưỡng "large" phải PIT trượt, không phải percentile toàn mẫu (look-ahead).

**Độ sâu tối thiểu:** nguồn cung sự kiện **không phải** ràng buộc (ngay cả chặn dưới Poisson
cho ≥$250k là ~400 lệnh/ngày trên 3 coin). Ràng buộc là **số regime độc lập** ⇒ dùng chung
chuẩn bar-level: **45-100 ngày** ở 5 phút. Thêm 30 ngày cho cửa sổ ngưỡng trượt ⇒ **~75-130
ngày tổng**.

**Confound:** mechanical-PA lesson — entry zero-info gross. Phải báo PF gross **và** net;
nếu edge chỉ tồn tại gross thì chết như các corpse trước.

---

## 10. SPEC — H16 repeat-address "smart flow"

**Hypothesis pre-registerable (thiết kế PERSISTENCE, m=1):**
> Xếp hạng địa chỉ taker theo signed forward-return trung bình per-order trên period-1
> (ranking window). **Đóng băng** danh sách top-decile. Trên period-2 (OOS, tách rời), flow
> ròng của nhóm đã đóng băng đó có IC dương với return 5 phút kế tiếp. Gate: **một test duy
> nhất**, IC OOS > 0, t > 3.0, sống sót cost; và **phải chết** khi thay top-decile bằng
> nhóm địa chỉ ngẫu nhiên cùng mức hoạt động (placebo bắt buộc).

**Features:**
```
đơn vị      = ORDER (sweep) của taker_addr, KHÔNG phải fill row       # §4: sai tới 22×
skill_p1(a) = mean over orders of a in period-1 of: dir(order) * log(mid_{t+h}/px)
             dir = +1 nếu side=='B' (taker mua), -1 nếu 'A'
eligible(a) = a có >= N_min order trong period-1  (N_min khai trước, vd 30)
elite       = top decile theo skill_p1 trong eligible, ĐÓNG BĂNG
ELITE_FLOW_t= sum(signed_ntl của order bởi elite trong bar t) / sum(|signed_ntl| bar t)
```
**Loại MAKER trước khi xếp hạng** (F2.5): nhóm hoạt động dày nhất là market maker; nếu không
loại, "elite" tìm được sẽ là MM và tín hiệu sẽ ngược dấu với ý định.

**Độ sâu tối thiểu: 61 ngày** (IC OOS=0.03) / **136 ngày** (IC OOS=0.02) ở bar 5 phút, đã gồm
split 50/50. **Khuyến nghị 90-135 ngày.**

**Ràng buộc chưa đo được (BLOCKED, phải đo lại khi có dữ liệu box):**
- **Cross-day address retention `r`** — không đo được từ 1 ngày. Đây là tham số quyết định
  `N_min` và độ dài period-1. **Việc đầu tiên phải làm khi có ≥14 ngày.**
- Chỉ thu BTC/ETH/SOL ⇒ PnL địa chỉ **quan sát thiếu** (địa chỉ có thể hedge ở coin khác);
  đây là *skill score*, không phải kế toán PnL. Ghi rõ trong PREREG, đừng gọi là "PnL".
- Funding/phí của địa chỉ không quan sát được.

---

## 11. TỔNG HỢP ĐỘ SÂU + VIỆC CHO DATA

| | thiết kế | đơn vị | độ sâu tối thiểu (5 phút) | khuyến nghị |
|---|---|---|---|---|
| **H14** | bar regression, m=5 | sweep→bar | 45d (IC.03) / 101d (IC.02) | **90d** |
| **H15** | event study, m=5 | sweep | 45-100d + 30d ngưỡng trượt | **90-130d** |
| **H16** | persistence OOS, m=1 | order per address | 61d (IC.03) / 136d (IC.02) | **90-135d** |

**⇒ ~90-135 ngày ở horizon 5-15 phút mở khoá cả ba.** Con số này giờ là **dẫn xuất** chứ không
phải quy ước — nó xác nhận (và làm chặt) ngưỡng "≥60-90 ngày" đang ghi trong `DATA.md §3`.
Mốc: collector chạy từ 2026-08-26 ⇒ đủ sâu khoảng **2026-11-24 → 2027-01-08**, với điều kiện
**không đứt chuỗi**.

**Việc phải giao cho S1 `data` (theo thứ tự):**
1. **rsync `data_store/hl_forward/` từ box về local** — đây là chặn đường lớn nhất hiện tại;
   không có nó thì mọi campaign nhóm B không thể bắt đầu dù box đã thu đủ ngày.
2. **Ghi quy tắc taker đã kiểm chứng vào `DATA.md`** (`taker = user_buyer if side=='B' else
   user_seller`) + ghi rõ `tid` KHÔNG monotonic. Hiện `DATA.md §3` không có mục nào về semantics.
3. **Monitor tính liên tục** của trades collector: đồng hồ 90 ngày reset nếu đứt chuỗi. Cần
   alert khi thiếu ngày (bài học `michu-3mo-clock-started`: clock chết vì box bị teardown).
4. Cân nhắc mở rộng danh sách coin của trades collector — 3 coin không đủ cho bất kỳ claim
   cross-sectional nào; nhưng đây là đánh đổi disk (README: ~40-80 MB/ngày cho 13 coin).
5. L2 collector vẫn TẮT ⇒ H17 vẫn BLOCKED, và mid-price của H14/H15/H16 phải lấy từ trade
   print (chấp nhận được, ghi rõ trong PREREG).

## 12. GIỚI HẠN CỦA CHÍNH CAMPAIGN NÀY

- Mọi số F1-F5 tính trên **một cửa sổ 60 giây, một thời điểm trong ngày** (10:41 UTC),
  n=432. Chúng là point-estimate của cửa sổ đó, **không phải của "một ngày điển hình"**.
  Cần chạy lại toàn bộ `scratch/*.py` trên dữ liệu box khi có (code tái sử dụng nguyên trạng).
- Đại lượng **vững** với n nhỏ và đáng tin nhất: semantics `users`/`side` (62/62, cơ chế
  xác định — không phụ thuộc cỡ mẫu), cấu trúc sweep, và data-quality.
- Đại lượng **yếu nhất**: mọi tốc độ "/ngày" và top-1% share (k=5 print). Đọc kèm CI.
- Cross-day retention: **BLOCKED**, đã khai trong PREREG trước khi tính, không cố tính bừa.
- **Không có số dự báo return nào trong tài liệu này** — đúng scope đã đóng băng.

## PHỤ LỤC — tái chạy

```
PYTHONPATH=. .venv/bin/python research/hl-trades-foundation-2026-08/scratch/measure.py
PYTHONPATH=. .venv/bin/python research/hl-trades-foundation-2026-08/scratch/semantics_and_power.py
PYTHONPATH=. .venv/bin/python research/hl-trades-foundation-2026-08/scratch/power_v2.py
PYTHONPATH=. .venv/bin/python research/hl-trades-foundation-2026-08/scratch/sweeps.py
```
Output: `scratch/results.json`, `semantics_power.json`, `power_v2.json`, `sweeps.json`.
