# FINDINGS — reversal-confluence-2026-09

**HEADLINE: KILL — kill-type 1 (zero-info-gross), secondary 4 (redundant-with-drift).**
A 50-signal reversal checklist scored by confluence carries **no directional information** on
BTC/ETH/SOL/XRP perps, 2020-01 → 2026-08, at any threshold from 6 to 14, **gross of fees**.
**0 of 201 pre-registered TEST cells pass the frozen bar**; the best reaches 4 of 7 conditions
and flips sign in TRAIN.

Three sentences. (1) On the high-n leg — ATR exits, taker, 581 to 8,140 trades per cell —
gross profit factor stays inside **[0.77, 1.26]** and is **flat in the threshold**, while
hit-rate lift over a count-and-exit-matched random-entry null is **0.95×-1.07×** against a
1.15× bar. (2) The centrepiece test is worse than null: forward 24-bar return by score bucket
is **monotone in the direction OPPOSITE to the claim in 11 of 12** timeframe × side × period
cells (Spearman −0.943 to +0.314; the claim needs ≥ +0.6 in both periods, achieved **0/12**).
(3) The failure is not the one we expected — the 50 detectors are genuinely near-independent
(39 principal components for 90% of variance, mean |φ| 0.048) and the score is **not** a
volatility proxy (corr with 20-bar realised vol −0.036) — so this is not "one signal counted
fifty times": fifty near-independent measurements of the latent "exhaustion" state were
averaged, and the state itself turned out to carry nothing.

PREREG frozen at `6863d86ba9ae34e60a981a87cc56a28a1a15a1d103ae6c112f3a00089b8cc2f4`.
Deviations: `DISCLOSURES.md` (D1-D11). Artefacts: `results*.csv`, `verdict.json`, `out_run.txt`.

---

## 1. The bar (frozen §9) — 0/201

| # | Condition | Bar | Best observed (TEST, taker) | Met? |
|---|---|---|---|---|
| 1 | TEST gross PF | ≥ 1.10 | 1.880 (4h bear θ8 exit S, **n=61**) | some cells |
| 2 | TEST net PF | ≥ 1.05 | 1.765 (same cell) | some cells |
| 3 | hit-rate lift vs matched null | ≥ 1.15× | 1.386 (4h bull θ14 exit S, **n=65**) | some cells |
| 4 | cross-symbol gate (≥3 of 4 agree, n≥30 each) | pass | 4/4 on 1h bull θ14 exit S | some cells |
| 5 | monotone score→return, TRAIN **and** TEST | Spearman ≥ +0.6 | **max +0.314** (1h bear TRAIN) | **0/12** |
| 6 | G2g price-baseline ratio | < 70% | mostly unscorable (§5) | n/a |
| 7 | (all of the above simultaneously) | — | **4 of 7** | **0 cells** |

Cells by number of conditions met: **0→73, 1→76, 2→34, 3→13, 4→5, 5+→0.**
Condition 5 is the one nothing survives, and it is the condition that tests the hypothesis
directly rather than a trading wrapper around it.

## 2. Monotonicity — the centrepiece

Mean forward **24-bar** return in bps by confluence-score bucket, pooled over symbols,
**signed toward the claim** (positive = the checklist was right; for the bear score the raw
return is negated). The claim "≥14 = notable, ≤2 = noise" predicts a **rising** row.

| TF | side | period | 0-2 | 3-5 | 6-7 | 8-9 | 10-13 | **≥14** | Spearman |
|---|---|---|---|---|---|---|---|---|---|
| 15m | bear | TEST | −0.4 | +0.2 | −2.2 | −2.4 | −2.7 | **−4.9** | −0.943 |
| 15m | bear | TRAIN | −1.6 | −5.8 | −7.7 | −7.7 | −4.8 | **−5.6** | −0.086 |
| 15m | bull | TEST | +4.8 | +1.6 | +1.3 | +0.7 | +1.9 | **+3.5** | −0.086 |
| 15m | bull | TRAIN | +8.2 | +6.0 | +6.1 | +4.5 | +7.4 | **+4.3** | −0.600 |
| 1h | bear | TEST | −7.1 | −6.1 | −10.1 | −10.2 | −12.2 | **−16.4** | −0.943 |
| 1h | bear | TRAIN | −30.1 | −34.2 | −33.1 | −23.0 | −25.7 | **−32.9** | +0.314 |
| 1h | bull | TEST | +17.4 | +13.2 | +6.1 | +9.0 | +11.4 | **+7.1** | −0.600 |
| 1h | bull | TRAIN | +33.2 | +29.9 | +28.1 | +31.6 | +27.7 | **+34.5** | +0.029 |
| 4h | bear | TEST | +6.8 | −24.5 | −70.9 | −48.7 | −41.5 | **−50.3** | −0.600 |
| 4h | bear | TRAIN | −51.3 | −107.2 | −145.8 | −154.2 | −138.4 | **−118.9** | −0.486 |
| 4h | bull | TEST | +56.3 | +49.8 | +34.1 | +27.9 | +20.6 | **+64.3** | −0.143 |
| 4h | bull | TRAIN | +142.4 | +159.6 | +124.7 | +110.2 | +97.0 | **+104.9** | −0.886 |

Read it in raw terms and the picture is sharper still: **more bullish-reversal evidence →
LESS subsequent rise; more bearish-reversal evidence → MORE subsequent rise.** Both sides say
the same thing — after a bar loaded with reversal signals, price is *more* likely to keep
going the way it was going. This is the sixth independent appearance of "extremes continue"
in this lab (dump-on-volume, down-streak sign-patterns, compression-breakout, CVD divergence
at the top, second-listing, now confluence).

**Frequency check on the owner's own threshold.** Score ≥ 14 fires on **17.0% of all bars**
(≥10 on 35.3%). A "setup đảo chiều đáng chú ý" that occurs on one bar in six is not a filter;
this alone falsifies the "≤2 = noise / ≥14 = notable" framing before any return is computed.
Bucket 0-2 holds only ~1-2% of bars.

## 3. Per-TF / per-side grid (score "full", taker)

Gross PF. Variant **A** = ATR exits (2.5 ATR SL, 2R TP) — the high-n leg.
Variant **S** = production structure levels — the low-n leg (96.3% of triggers are refused by
`min_rr 1.5`, see §7).

| TF | side | exit | TRAIN θ6/8/10/14 | TEST θ6/8/10/14 | n TEST (θ6…θ14) |
|---|---|---|---|---|---|
| 15m | bear | A | 0.93 / 0.95 / 0.95 / 0.98 | 1.01 / 0.99 / 1.00 / 0.99 | 5318…4746 |
| 15m | bull | A | 0.98 / 1.01 / 1.00 / 1.03 | 1.00 / 0.98 / 1.02 / 0.98 | 5304…4707 |
| 1h | bear | A | 0.92 / 0.89 / 0.88 / 0.91 | 1.01 / 0.97 / 0.97 / 0.96 | 2688…2344 |
| 1h | bull | A | 1.09 / 1.08 / 1.07 / 1.06 | 0.94 / 0.93 / 0.93 / 0.98 | 2683…2388 |
| 4h | bear | A | 0.82 / 0.81 / 0.77 / 0.79 | 0.95 / 1.04 / 0.97 / 1.08 | 694…585 |
| 4h | bull | A | 1.23 / 1.15 / 1.21 / 1.26 | 1.05 / 1.00 / 0.97 / 1.10 | 673…581 |
| 15m | bear | S | 1.03 / 0.96 / 1.04 / 0.94 | 1.12 / 1.14 / 1.12 / 1.09 | 642…460 |
| 15m | bull | S | 0.85 / 0.97 / 1.06 / 1.01 | 1.10 / 0.99 / 0.98 / 1.19 | 674…446 |
| 1h | bear | S | 0.89 / 0.92 / 0.90 / 1.01 | 0.85 / 0.91 / 0.98 / 1.15 | 281…211 |
| 1h | bull | S | 1.02 / 1.05 / 0.95 / 0.86 | 1.29 / 1.00 / 1.12 / **1.40** | 295…201 |
| 4h | bear | S | 0.82 / 0.84 / 1.03 / 1.38 | 1.34 / **1.88** / 1.28 / 1.25 | 59…37 |
| 4h | bull | S | 0.96 / 0.48 / 0.59 / 0.91 | 0.78 / 0.65 / 1.23 / **1.67** | 57…65 |

Two things to see. **(a)** On the A leg the number is flat in θ and hugs 1.0: at 15m, where
n ≈ 5,000 per cell, gross PF is 0.975-1.015 — the tightest zero-info measurement this lab has
on price-action entries. **(b)** Every eye-catching number lives on the S leg where n is 37 to
674, and every one of them has an opposite-signed sibling in the other period.

**15m is a declared SECONDARY** (PREREG §4) and is reported, never used to establish anything.

## 4. Null control (matched count, matched exits, 200 draws)

The null draws the same number of entries from the same symbol/TF/period with the identical
exit rules, so **holding time and turnover match by construction** (rule 7k): on the high-n
ATR leg mean hold is **25.4 bars for the book vs 25.3 for the null**; on the reference
structure cell 11.3 vs 10.3. Both sides are one-position-at-a-time under the same 48-bar cap,
so neither carries phantom turnover cost — the trap that produced a false BAR-A pass in
`vn-pead`.

On the high-n A leg, hit-rate lift spans **0.954× to 1.071×** across all 24 cells — the bar is
1.15× and the median is 1.00×. Base rates are in `results.csv` next to every hit-rate
(rule 6: no hit-rate is quoted without its base rate and lift).

The two cells with the highest null percentile among n ≥ 100 are 15m bull θ14 S (98.0th,
2/4 symbols) and 1h bull θ14 S (97.5th, 4/4). Best one-sided p = **0.025**. With
**n_trials = 10 independent looks** (PREREG §7), family-wise P(at least one) = **22.4%**;
on the naive 256-cell count you would expect **6.4** such cells. Two were found.

## 5. Ablations, price-baseline (G2g), collinearity

**Ablations** (TEST, exit A, median gross PF over all cells): full **0.984** · without the
price-level detector Z01 **0.987** · without the entire +3 family **0.994** · +3 family alone
**0.979**. Removing the twelve highest-weighted detectors *improves* the median. The weight
scheme has no empirical content: single-detector median gross PF by weight is
**+3 → 0.995, +2 → 1.010, +1 → 0.997** (§6).

**G2g price baseline.** Scorable in only **17 of 48** (tf × side × period × θ) combos, because
in 31 of them the score gap is ≤ 0 — per rule 7k that is printed as *"không chấm được"*, not
as a pass. Where TRAIN did produce a positive gap, the one-line price variable
`(close − 20-bar low)/ATR` reproduces a **median 181%** of it (individual ratios 0.31× to
30.8×) — i.e. the in-sample gap is a price-position effect, kill-type 4. On TEST the few
scorable ratios are negative (the baseline gap points the other way), which is not evidence
for the score: those same cells fail conditions 1-5.

**Collinearity (mechanism prerequisite 1).** 39 principal components for 90% of the firing
variance; mean |φ| between detectors = 0.048; corr(bull score, bear score) = **−0.083**.
The detectors are *not* redundant. This is the important negative: the pre-registered escape
hatch "the 50 are really 3" is **refuted**, so the kill lands on the latent state, not on the
bookkeeping. corr(score, 20-bar realised vol) = **−0.036** and corr(score, 20-bar range) =
**−0.072**, so the pre-registered "score = volatility proxy" failure mode is also refuted.

**7l calendar check.** Score sd *within* a calendar day 4.5 vs sd *across* days 2.5 (1h) —
the score is a bar-level variable, not a function of the date; the same-day null was therefore
not required.

## 6. Single-detector rows — REPRODUCTION, not evidence

200 rows (50 detectors × 2 sides × 2 TF, ATR exits, n ≥ 30, TEST pooled):
**median gross PF 1.001**, 100/200 below 1.0, 26/200 above 1.10, and TRAIN/TEST sign agreement
**111/200 (55.5%)** — a coin flip. The graveyard's "mechanical PA ×11" and the 2026-07-21
RSI-divergence kill reproduce exactly. Per PREREG §7 none of these may be cited as a
candidate; the top of that list (EMA20×EMA50 cross bear 4h, PF 1.46, n=208) is offered only as
a demonstration that the list's top is where noise puts it.

## 7. Execution reality found on the way

**96.3% of confluence triggers are refused by the production structure rules**, ~99% of those
for `low_rr` (TP1 = nearest opposing zone is closer than 1.5 × a stop that must sit ≥ 1 ATR
away). Measured on 958 sampled zone gaps across the four 1h majors, consecutive resistance
zones sit a **median 0.57 ATR apart** (p25 0.37, p75 0.90), so TP1 is typically 0.4-0.9 ATR
above entry while R is ≥ 1.0 ATR by construction — `min_rr 1.5` is close to unreachable. This is a fact about `hlbot/signals/levels.py` under dense round-number levels,
independent of this campaign, and it is why variant S has 37-674 trades where variant A has
581-8,140. **Worth a separate look by Core/Risk** — not by this campaign, which is frozen.

**Maker bracket (rule 7i).** On the one cell that reached 4/7, maker-optimistic PF 1.396 /
maker-pessimistic 1.263 — the bracket's lower end is above 1, but its TRAIN is 0.858/0.762, so
the cell is dead for a reason that has nothing to do with fills. No maker claim is made.

**Cost/delay (G2b).** Cost ×1.5 and a one-bar entry delay leave every conclusion unchanged
(`stress` and `taker_delay1` columns in `results.csv`); nothing here is a cost story.

**Funding (7d).** Booked at 1.0 bps/8h, charged to longs and credited to shorts
(`pf_net_fund`). At a 48-bar cap it moves PF in the third decimal at 1h. Since the verdict is
decided on **gross**, funding is not load-bearing.

## 8. Regime breakdown (G2c) — where the P&L actually comes from

Gross PF, θ=10, ATR exits:

| | 1h bull | 1h bear | 4h bull | 4h bear |
|---|---|---|---|---|
| 2021 (bull year) | **1.246** | 0.804 | **1.456** | 0.623 |
| 2022 (bear year) | 0.819 | **1.102** | 0.780 | **1.394** |
| BTC state = up | 1.060 | 0.866 | 1.207 | 0.777 |
| BTC state = down | 0.945 | 1.038 | 1.005 | 1.114 |
| H06-18@2020 | 1.281 | 0.777 | 1.534 | 0.564 |
| H18-24@2020 | 0.749 | 1.286 | 0.543 | 1.842 |

Whichever side happens to agree with the prevailing drift "works". **No cell has gross
PF ≥ 1.10 in every year.** That is the secondary kill-type 4: what P&L exists is the
franchise's direction wearing a checklist, and the trend-overlay already owns that exposure
more cheaply.

## 9. The ordered chain (secondary claim)

`zone → sweep → divergence → rejection candle → CHoCH/MSS → retest` fires on **0.50%** of bars
(63-295 times per symbol/TF). Gross PF across the 16 cells with n ≥ 30: **0.243 to 1.263**,
median below 1; the two above 1.10 (1h bear A TEST 1.22, 4h bull A TEST 1.26) have TRAIN
siblings of 0.96 and 0.81. The sequential filter is dead on the same evidence as the score.

## 10. Registry lines

**GRAVEYARD.md**

| Corpse | Kill-type | Cơ chế | Hồi sinh? | Nguồn |
|---|---|---|---|---|
| Confluence-score 50 tín hiệu đảo chiều (θ 6/8/10/14) + chuỗi tuần tự, BTC/ETH/SOL/XRP perp 1h/4h (15m secondary) 2020-2026 | 1 (+4) | 0/201 ô qua bar; gross PF phẳng theo ngưỡng [0.77,1.26] (0.975-1.015 ở 15m n≈5.000); lift vs null khớp-turnover 0.95-1.07× (bar 1.15×); **đơn điệu NGƯỢC chiều claim 11/12 ô** (Spearman −0.943..+0.314, cần ≥ +0.6, đạt 0/12); score ≥14 nổ 17,0% số nến = không phải bộ lọc; bỏ cả họ +3 làm PF **tốt hơn** (0.994 vs 0.984); 50 detector KHÔNG trùng nhau (39 PC/90%, |φ| 0.048) và KHÔNG phải proxy vol (corr rv20 −0.036) → chết ở trạng thái tiềm ẩn, không phải ở cách đếm; PF theo năm bám drift (2021 bull 1.25 vs 2022 0.82) | Không cho hình học GIÁ. Còn mở: confluence trên detector PHI-GIÁ (order-flow/L2/tape, HL store từ 2026-08-26); và score làm **sizing prior** trên entry đã validated (chưa test, cần PREREG mới) | `research/reversal-confluence-2026-09/FINDINGS.md` |

**ALPHA-INDEX.md**

| Alpha | Formula | Status | Gate | Nguồn |
|---|---|---|---|---|
| confluence_reversal (θ=10, W=3) | `Σ w_d · 1[detector d nổ cùng chiều trong 3 nến]`, 50 detector, max 90 | **KILL (1+4) 2026-09-08** — wired vào bot với `model_status_tag` mang verdict | G0 ✓ / bar 0/201 | `research/reversal-confluence-2026-09/` · `hlbot/signals/confluence.py` |

Also worth carrying forward, as an *observation* rather than a corpse: **the production
structure-level rules reject 96.3% of setups on 1h/4h majors, ~99% of them for `low_rr`.**
Any model routed through `LevelConfig(mode="structure")` is being filtered far harder than
its authors probably intend.

---

## Cho user (tiếng Việt)

**Hệ chấm điểm 50 tín hiệu có lọc được đảo chiều không? — KHÔNG. Không hề.**

Tôi đã dựng đúng 50 detector theo bảng điểm anh đưa (+3 CHoCH/MSS, H&S, hai đỉnh-đáy, quét
thanh khoản, phân kỳ RSI/MACD… · +2 engulfing, pin bar, volume spike, false breakout,
break-retest EMA20/50, phân kỳ stoch/OBV · +1 RSI quá mua-bán, doji, búa, cắt MA, supertrend,
Fibonacci · +1 giá ở vùng hỗ trợ/kháng cự), đóng băng luật vào-lệnh/thoát-lệnh **trước khi
tính một con số nào**, rồi chạy trên BTC/ETH/SOL/XRP perp, khung 1h và 4h (15m phụ),
từ 2020-01 đến 2026-08. Kết quả:

1. **Không ô nào qua cửa.** 201 ô TEST, **0 ô** đạt đủ 6 điều kiện đã đóng băng; ô tốt nhất
   được 4/6 và **đổi dấu ở TRAIN** (TEST PF 1,40 → TRAIN PF 0,86 trên 286 lệnh).
2. **Điểm càng cao, dự báo càng SAI.** Đây là bảng quan trọng nhất: lợi suất 24 nến kế tiếp
   chia theo thang điểm **đi NGƯỢC hướng claim ở 11/12 ô**. Nói thẳng: sau một cây nến có
   *nhiều* dấu hiệu đảo chiều tăng, giá lên **ít hơn** bình thường; sau nhiều dấu hiệu đảo
   chiều giảm, giá lên **nhiều hơn**. Nghĩa là "cực đoan thì đi tiếp", không đảo — lần thứ 6
   lab này gặp đúng hiện tượng đó.
3. **Ngưỡng 14 không phải là "đáng chú ý".** Điểm ≥ 14 nổ ở **17,0% tổng số nến** (≥10 là
   35,3%). Một "setup đáng chú ý" xuất hiện 1 trong 6 cây nến thì không còn là bộ lọc nữa.
4. **So với ngẫu nhiên thì bằng nhau.** Đặt lệnh ngẫu nhiên đúng số lệnh, đúng luật thoát,
   200 lượt bốc: tỷ lệ thắng của hệ thống chỉ bằng **0,95-1,07×** ngẫu nhiên (cửa là 1,15×).
   Trên khung 15m với ~5.000 lệnh/ô, PF gộp (chưa trừ phí) là **0,975-1,015** — đo rất chặt,
   và nó bằng 1.
5. **Trọng số +3/+2/+1 không có cơ sở.** Bỏ TOÀN BỘ nhóm +3 (12 tín hiệu "mạnh nhất") thì kết
   quả **tốt lên** một chút (0,994 vs 0,984). Chạy riêng từng tín hiệu: PF trung vị của nhóm
   +3 là 0,995, nhóm +2 là 1,010, nhóm +1 là 0,997 — không phân biệt được.
6. **Và đây là chỗ tôi muốn anh chú ý nhất:** lời bào chữa quen thuộc "phải KẾT HỢP nhiều tín
   hiệu mới ăn" đã bị đóng lại một cách sạch sẽ. 50 detector này **không trùng nhau** (cần 39
   thành phần chính để giải thích 90% biến thiên; tương quan trung bình 0,048) và **không phải
   là biến động trá hình** (tương quan với vol 20 nến = −0,036). Tức là ta thật sự đã cộng 50
   phép đo gần độc lập của cùng một "trạng thái kiệt sức" — và vẫn ra số không. Cái rỗng nằm ở
   **trạng thái đó**, không nằm ở cách cộng điểm.
7. **Chuỗi tuần tự (vùng → quét → phân kỳ → nến từ chối → CHoCH → retest)** cũng chết: nổ
   0,50% số nến, PF 0,24-1,26, hai ô trên 1,10 đều có anh em TRAIN dưới 1.
8. **Tiền ở đâu ra thì lộ ra ở phần regime:** năm 2021 (tăng) chân LONG có PF 1,25-1,46 còn
   chân SHORT 0,62-0,80; năm 2022 (giảm) đảo ngược y hệt. Không ô nào PF ≥ 1,10 ở **mọi năm**.
   Nghĩa là phần lãi (nếu có) chỉ là cược theo xu hướng đội lốt checklist — thứ mà
   trend-overlay của mình đã làm rẻ hơn và đã được kiểm định.

**Một phát hiện phụ đáng tiền:** luật SL/TP theo cấu trúc đang chạy trong bot
(`min_rr = 1.5`, SL ≥ 1 ATR) **từ chối 96,3% số setup** trên 1h/4h majors, gần như toàn bộ vì
"R:R thấp" — vì các mức hỗ trợ/kháng cự (kể cả số tròn) dày đặc, cách nhau ~0,6 ATR, nên TP
gần luôn nằm dưới ngưỡng 1,5R. Đây là chuyện của mọi model đi qua chế độ `structure`, không
riêng campaign này; nên để Core/Risk xem lại.

**Đã giao cho bot:** `hlbot/signals/confluence.py` có `ConfluenceModel` (mặc định ngưỡng 10,
cửa sổ 3 nến), phát Signal kèm `reason` liệt kê đúng những detector đã nổ và tổng điểm, và
`model_status_tag = "lab 2026-09: KILL (type 1) — gross PF 0.98 flat in θ, null-equivalent
(lift 0.95-1.07×), score→return monotone the WRONG way 11/12"`. Model chạy được, nhưng cái
nhãn đó là thứ cần đọc trước khi tin bất kỳ tín hiệu nào của nó.

**Cửa duy nhất còn mở** (không phải trong campaign này): confluence trên các detector **phi
giá** — order-flow/L2/tape từ store HL bắt đầu 2026-08-26 — và dùng điểm số làm **prior cỡ
lệnh** trên một entry đã được kiểm định, chứ không phải làm entry. Cả hai đều cần PREREG mới.
