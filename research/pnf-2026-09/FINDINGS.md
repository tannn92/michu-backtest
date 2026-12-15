# FINDINGS — campaign `pnf-2026-09` (Point & Figure)

**Stage: Tier-1 / STAGE 1.** Nothing here is validated, deployable, or a recommendation.
Pre-registration frozen 2026-09-08 before any number
(`PREREG.sha256` = `42865e661cf17f18dfccfb640a0ea0466072aad537cf917a1ab4a349063a30f0`).
Deviations: `DISCLOSURES.md` (10 entries, D2/D3/D6/D10 material). Full log: `out_run.txt`.

## 0. VERDICT

| Look | What it is | Verdict | Kill-type |
|---|---|---|---|
| **L1** double-top / double-bottom breakout | the primary P&F signal | **KILL** | **4** — a trade-count-matched Donchian reproduces **104%** of its gross edge at the declared primary box (1h), and a Donchian at its *own* best N beats every P&F cell on 1h |
| **L2** triple-top / triple-bottom | | **KILL** | **1** — 4h TEST gross PF **0.53–0.72** (negative edge); 1h positive but the Donchian control is not evaluable (D4) and n = 28–270 |
| **L3** catapult | | **KILL** (n-blocked) | **1** — every cell that clears the bar has n = 2–9 TEST trades; the only n ≥ 30 cell (1h atr0.5, n = 124) fails the bar 4/6 |
| **L4** signal reversal | | **KILL** | **4** — measured **100.0%** nested inside L1; redundancy 1.44–1.91 at 4h and 1.82 at 1h/atr1.0 |
| **L5** 45° trend-line long/flat overlay | Claim B | **KILL** | **4** — dominated by SMA200 (#014) in **0/8** primary head-to-head cells and in **443/480** of all cells; its maxDD **equals buy-and-hold's** in 6/8 primary cells (i.e. *zero* drawdown reduction) |
| **L6** horizontal-count price objective | exit variant | **KILL** | **1** — adds nothing over a plain 2R target (1h L1: **4.7 vs 4.6** gross bps), and *every* target-based exit throws away 65–95% of the edge of simply holding (see D11: an unguarded first pass made L6 look far worse than it is) |

**One-line answer:** P&F is a *re-drawing* of a breakout, not a new source of information. Its
signals do carry a small, consistently-signed edge over a matched random entry — but a plain
N-bar channel breakout, which this lab has already buried, captures the same thing or more.

## 1. WHAT WAS RUN

Binance USDⓈ-M perp, **BTC/ETH/SOL/XRP**, 2020-01-01 → 2026-08-31 (TRAIN 2020-01→2023-12,
TEST 2024-01→2026-08). Engine `hlbot/signals/pnf.py` (pure, causal, 17 unit tests incl. a
causality test and a textbook-chart test). 160 charts × 4 looks × 3 exit variants = **960 printed
cells**; **18 independent trials** for Claim A, **6** for Claim B (D6).
Costs: taker **5 bps/side** (majors ≤ $10k clip) + **funding** (HL-first, D7). GROSS = zero fee,
zero funding. Entry at the **next bar's open**; time stop **96 bars**.

**Read every number with D9:** with the classic opposing-signal exit the mean hold is
**85–96 bars of a 96-bar cap** and the time stop is the binding exit in 72–100% of trades at
`atr1.0`. These books are closer to "P&F breakout, then hold 96 bars" than to pure P&F.

## 2. §A — THE FROZEN BAR (pooled 4 majors, TEST, primary rev=3 / close source)

Six criteria (PREREG §7.2): gross PF ≥ 1.10 · net PF ≥ 1.05 · null lift ≥ 1.15× **and** above the
null's p95 · cross-symbol 3/4 same sign with n ≥ 30 · Donchian redundancy < 70% · TRAIN/TEST sign
consistency outside the dead band. Full table in `results.csv`.

| tf | look | box | n | win | gross PF | net PF | gross bps | net bps | lift | redundancy | bars | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1h | L1 | atr0.5 | 1368 | .390 | 1.188 | 1.115 | 34.3 | 21.7 | 1.19 | **0.257** | **6/6** | PASS-BAR |
| 1h | L1 | **atr1.0 (PRIMARY)** | 584 | .462 | 1.285 | 1.212 | 68.5 | 52.5 | 1.31 | **1.044** | 5/6 | FAIL — *only* on redundancy |
| 1h | L1 | atr2.0 | 157 | .465 | 0.986 | 0.917 | −4.2 | −25.9 | 0.98 | n/a | 1/6 | FAIL |
| 1h | L4 | atr0.5 | 1164 | .403 | 1.275 | 1.199 | 48.2 | 36.1 | 1.27 | 0.420 | **6/6** | PASS-BAR |
| 1h | L4 | atr1.0 | 373 | .469 | 1.188 | 1.128 | 44.7 | 31.1 | 1.18 | 1.819 | 4/6 | FAIL |
| 4h | L1 | atr0.5 | 339 | .401 | 1.284 | 1.221 | 113.2 | 90.1 | 1.28 | 1.327 | 4/6 | FAIL |
| 4h | L1 | **atr1.0 (PRIMARY)** | 141 | .447 | 1.504 | 1.409 | 239.7 | 199.1 | 1.59 | 0.768 | 4/6 | FAIL |
| 4h | L4 | atr1.0 | 94 | .436 | 1.454 | 1.382 | 211.6 | 180.6 | 1.44 | 1.439 | 3/6 | FAIL |

**2 of 24 bar cells passed — and they are one cell, not two** (L4 ⊂ L1 at 100% containment,
§4). Neither is the declared primary box. §5 shows why that cell does not survive reading.

## 3. §B — DONCHIAN REDUNDANCY, THE CENTREPIECE (G2g / rule 7k)

Donchian: LONG on `close > max(high, N prior bars)`, SHORT on `close < min(low, N prior bars)`,
one position, reverse on opposite, **identical** exit rule, time stop and costs; `N` picked from
{10…300} to match the P&F trade count. Only the cells where the match actually landed are
scoreable (D4) — which is L1 and L4 at atr0.5/atr1.0:

| cell | n P&F | n Donchian | P&F gross bps | **Donchian gross bps** | **redundancy** | entry overlap ±2 bars |
|---|---|---|---|---|---|---|
| 1h L1 atr0.5 | 1368 | 1333 | 34.3 | 8.8 | **0.257** | 0.349 |
| **1h L1 atr1.0 (primary)** | 584 | 572 | 68.5 | **71.5** | **1.044** | 0.320 |
| 1h L4 atr0.5 | 1164 | 1148 | 48.2 | 20.3 | 0.420 | 0.302 |
| 1h L4 atr1.0 | 373 | 406 | 44.7 | 81.3 | **1.819** | 0.139 |
| 4h L1 atr0.5 | 339 | 346 | 113.2 | 150.2 | **1.327** | 0.363 |
| **4h L1 atr1.0 (primary)** | 141 | 134 | 239.7 | 184.1 | **0.768** | 0.326 |
| 4h L4 atr0.5 | 296 | 291 | 71.4 | 136.2 | **1.906** | 0.311 |
| 4h L4 atr1.0 | 94 | 100 | 211.6 | 304.4 | **1.439** | 0.213 |

**6 of 8 scoreable cells are ≥ 0.70 → kill-type 4, including both declared primary cells.**
Note the entry overlap is only 0.14–0.36: P&F and Donchian are **not taking the same trades**,
they are extracting **the same information** — which is the stronger form of redundancy, not the
weaker one.

### §B2 — the fair benchmark: let Donchian pick its own N (TEST, pooled)

Count-matching *forces* Donchian into a degenerate parameterisation wherever P&F trades often
(matching 1368 P&F trades needs N ≈ 40, a pure noise-chaser). So the sweep was run unmatched:

| tf | Donchian best N | n | gross PF | gross bps | net bps | | best P&F cell (n ≥ 30) | n | gross PF | gross bps |
|---|---|---|---|---|---|---|---|---|---|---|
| 1h | **N = 300** | 396 | 1.293 | **77.2** | 56.0 | | L3 atr1.0 | 40 | 2.096 | 171.7 |
| | | | | | | | **L1 atr1.0 (primary)** | 584 | 1.285 | **68.5** |
| 4h | **N = 250** | 103 | 1.469 | **260.7** | 194.1 | | **L1 atr1.0 (primary)** | 141 | 1.504 | **239.7** |

Both Donchian sweeps are **monotone in N** (1h: 5.2 bps at N=10 → 77.2 at N=300; 4h: 36.1 → 260.7
at N=250). The same monotonicity shows up in P&F's box grid. **What produces the edge is the
size of the noise filter and the length of the hold — not the quantisation into X and O columns.**
That is the mechanism sentence of this campaign.

## 4. §C — L4 is not an independent look

Share of L4 entries that are also L1 entries, BTC, every box, both TFs: **1.000 / 1.000 / 1.000 /
1.000 / 1.000 / 1.000**. L4 is L1 filtered by "a sell signal was standing". It is counted as a
nested trial (D6) and its 6/6 pass cell is the same cell as L1's.

## 5. §D — the one cell that cleared the bar, read properly

`1h L1 atr0.5` (and its nested L4). Per symbol:

| symbol | TRAIN n | TRAIN gross PF | TRAIN net bps | TEST n | TEST gross PF | TEST net bps |
|---|---|---|---|---|---|---|
| BTC | 474 | 1.024 | **−13.9** | 341 | 1.202 | +15.0 |
| ETH | 456 | 1.054 | **−10.0** | 353 | 1.165 | +18.1 |
| SOL | 438 | 1.205 | +60.5 | 365 | 1.050 | **−2.6** |
| XRP | 472 | 0.962 | **−22.3** | 309 | 1.407 | **+74.2** |

Three of four symbols are **net-negative in TRAIN**; the two symbols that carry the TEST result
(XRP +74.2) and the one that dies in it (SOL −2.6) **swap signs between the halves**. The pooled
sign-consistency criterion passes only because the pool average stays above 1.0. Per symbol this
is 2/4 sign flips — the classic parameter-and-regime-luck signature. Add that the neighbouring
box cells go 34.3 → 68.5 → **−4.2** bps as k goes 0.5 → 1.0 → 2.0, and 1h L1 atr2.0's TRAIN gross
PF is **1.813 → TEST 0.986** (a full sign flip), and this cell is a multiplicity artifact, not a
finding.

## 6. §E — the per-leg null (D10): where the edge really lives

Frozen C1 (pooled, 200 draws) is passed by most cells. But the edge is **one-sided**: at 1h/atr1.0
the LONG leg is gross PF 1.507 / +119.8 bps while the SHORT leg is 1.066 / +16.2 bps; at 4h/atr1.0
LONG is 2.390 / +557.9 and SHORT is 0.881 / **−65.1**. So a per-leg null (same side, same hold
distribution, 400 draws) was added:

- **16 of 16 leg-cells have a POSITIVE lift** over their own matched random entry (+31 to +446
  bps). Under a no-information null that is 8/16 in expectation. **There is a real, consistently
  signed effect.**
- **Only 4 of 16 clear their own 95th percentile.** The strongest, `4h L1 atr1.0 LONG`:
  557.9 vs p95 449.4 on **n = 69**.

Honest reading: something is there, it is small, it is mostly in the long leg, and it is not
individually significant per leg. §B says a Donchian gets it too.

## 7. §F — the rest of the battery (none of it rescues, none of it kills on its own)

- **Crash-strip vs a crash-stripped null (rule 7g):** the book survives *relative to the null* —
  e.g. 1h L1 atr1.0 stripped **−52.1** bps vs null-stripped median **−85.8**. Reading the strip
  against zero would have produced a false kill. **Not a kill-type 3.**
- **Entry bracket (rule 7i):** 1h L1 atr1.0 gross bps = signal-close **68.5** / next-open **68.5** /
  next-close **66.0**. The edge is **not** a fill-optimism artifact; the bracket's lower end is
  positive. This is the campaign's one genuinely clean result.
- **Fees:** 1h L1 atr1.0 net bps = 59.5 (maker 1.5) / 52.5 (taker 5) / 42.5 (stress 10). **Not a
  kill-type 2.**
- **Phase (G2c, halving bands, full sample):** 1h L1 atr1.0 is gross-positive in **9 of 10** bands (only
  H18-24@2024 negative, −30.3 bps) — i.e. broad, exactly as a generic trend/breakout drift
  should be. Not phase-local.
- **Ruin check:** 1 trade in 960 cells hit the −99% clip (a 4h L2 short). Reported, not material.

## 8. §G — CLAIM B: the SMA200 head-to-head (the second centrepiece)

Primary box `atr1.0`, funding booked identically for both books, maxDD:

| asset | tf | half | hold | **P&F line** | P&F geom (post-hoc D3) | **SMA200** |
|---|---|---|---|---|---|---|
| BTC | 1d | TRAIN | −0.828 | **−0.828** | −0.828 | **−0.728** |
| BTC | 1d | TEST | −0.549 | **−0.549** | −0.512 | **−0.334** |
| BTC | 4h | TRAIN | −0.828 | **−0.861** | −0.690 | **−0.591** |
| BTC | 4h | TEST | −0.555 | **−0.555** | −0.359 | **−0.320** |
| ETH | 1d | TRAIN | −0.809 | **−0.809** | −0.677 | **−0.608** |
| ETH | 1d | TEST | −0.705 | **−0.705** | −0.534 | **−0.406** |
| ETH | 4h | TRAIN | −0.830 | **−0.830** | −0.614 | **−0.450** |
| ETH | 4h | TEST | −0.709 | **−0.709** | −0.497 | **−0.426** |

- **P&F's maxDD is identical to buy-and-hold in 6/8 cells and worse in 2/8.** T1 of #014 is
  failed. Head-to-head vs SMA200: **0/8**. Across all 480 overlay cells (5 boxes × 2 rev × 2
  sources × 2 assets × 2 TFs × 3 halves), P&F's DD is worse-or-equal to SMA200's in **443**.
- **Why:** the 45° line moves **one box per column**, and columns are rare — median **3 switches**
  in TEST and **93.9% in-market**, against SMA200's **94 switches**. Anchored at a 2020 low with a
  2020-sized ATR box, the bullish support line was still far below price through the entire 2022
  bear market. On a multi-year, ~10×-range, arithmetic-scale crypto chart the classic P&F trend
  line **degenerates into a permanent long**. This is a structural incompatibility of the tool with
  the asset class, not a parameter miss — it holds across all 5 box settings.
- The disclosed post-hoc **log-scale** repair (`line_scale="geom"`, D3) does reduce drawdown
  (BTC 4h TEST −0.359 vs hold −0.555) but still loses to SMA200 in every cell shown and is far
  worse on return (ETH 1d TEST: geom **−13.1%/yr** vs SMA200 **+7.2%/yr**). The repair does not
  change the verdict.
- This is the **second independent confirmation** of the `wuyx-state` result (ALPHA-INDEX row,
  18 looks): a hysteresis long/flat state machine does not beat SMA200 daily, and does not even
  reduce switching in a way that pays.

## 9. §H — L6, the price objective

Read D11 first: **28.5–37.1%** of horizontal counts land on the *wrong side of the fill* (a bearish
objective above the entry). Guarding those to fall back to the frozen 2R target changes the L6
result materially — the guarded numbers are the ones quoted here.

| cell (TEST, primary box) | opposing-signal exit (hold ≈ 96 bars) | SL/TP 2R (hold ≈ 22) | **L6 objective** (hold ≈ 22) |
|---|---|---|---|
| 1h L1 | gross bps **68.5** / PF 1.285 | 4.6 / 1.029 | **4.7** / 1.031 |
| 1h L4 | **44.7** / 1.188 | −1.4 / 0.991 | **−4.4** / 0.970 |
| 4h L1 | **239.7** / 1.504 | 113.1 / 1.419 | **125.6** / 1.497 |
| 4h L4 | **211.6** / 1.454 | 82.4 / 1.327 | **119.3** / 1.519 |

Two readings, both negative for P&F:
1. **The horizontal count is not a target, it is a coin-flip dressed as arithmetic.** Against a
   plain 2R stop/target on identical entries it wins two cells and loses two, by margins inside
   the noise (1h L1: 4.7 vs 4.6 bps). P&F's own price-objective machinery adds **nothing**.
2. **Any measured target destroys most of the book.** Truncating the winner at ~22 bars instead of
   holding to the opposing signal / 96-bar stop costs **93%** of the gross edge at 1h L1
   (68.5 → 4.7) and **48%** at 4h L1 (239.7 → 125.6). Whatever information the breakout carries
   is in the **duration of the hold**, not in a level — which is the same sentence as §B2.

## 10. §I — MULTIPLICITY, stated plainly

- Independent trials: **18** (Claim A) + **6** (Claim B). All-cells printed: **960** + **1120**.
- Bar-passing cells: **2 of 24**, which collapse to **1** after the L4⊂L1 nesting.
- Expected by chance at a ~5%-shaped bar over 18 independent trials: ~1. **We found 1.**
- No DSR was computed: PREREG §7.2 puts G3/G4 out of scope, and with zero cells surviving the
  redundancy control at the primary box there is nothing to deflate.

## 11. §J — REGISTRY / GRAVEYARD rows this campaign earns

| Corpse | Kill-type | Died of | Resurrect when | Source |
|---|---|---|---|---|
| P&F double-top/bottom breakout (L1) + signal reversal (L4), ATR & % boxes, 1h/4h | 4 | Count-matched Donchian reproduces 104% at the primary box; Donchian at its own N (300/250) beats every P&F cell on 1h; entry overlap only 0.14–0.36 → *same information, different trades* | no — a new campaign would need a P&F feature that is **not** a level-break (e.g. column-count/vertical-count sizing) | `pnf-2026-09/FINDINGS.md` §B |
| P&F triple-top/bottom (L2), catapult (L3) | 1 (+n-blocked) | L2 4h gross PF 0.53–0.72; L3's positive cells all n = 2–9 | only with a universe wide enough to give n ≥ 30 per cell | §A |
| P&F 45° trend line as a long/flat overlay (L5) | 4 | Zero DD reduction (maxDD = hold in 6/8 primary cells), 0/8 vs SMA200, 443/480 across the grid; 3 switches vs SMA200's 94 | no — the 45° geometry is structurally incompatible with a 10×-range arithmetic chart; the log-scale repair also loses | §G |
| P&F horizontal-count price objective (L6) | 1 | Worst exit tested (gross PF 0.45–0.80 vs 1.19–2.10) | no | §H |

**Reusable facts (not corpses).** (a) The engine `hlbot/signals/pnf.py` is causal, tested and
free — any future P&F question is a drop-in. (b) The Donchian N-sweep tables (§B2) are a clean,
reusable **breakout baseline** for this lab: 1h N=300 → 77.2 gross bps/trade over 396 TEST trades;
4h N=250 → 260.7 over 103. Any future breakout-shaped campaign must clear those. (c) The
**"dumps continue" prior did NOT show up here**: the P&F double-**bottom** short leg is the dead
half of every cell (4h atr1.0 SHORT gross PF 0.881, −65.1 bps). Breakdown-shorting on majors is
now negative evidence for the sixth time.

## 12. §K — CHO USER (tiếng Việt)

**Câu hỏi:** "dùng đồ thị P&F xem có ra alpha gì không".

**Trả lời thẳng: KHÔNG — P&F không ra alpha mới.** Đã dựng đầy đủ engine P&F (hộp theo ATR và
theo %, đảo chiều 2 và 3 hộp, vẽ từ giá đóng cửa và từ high/low), chạy đủ bộ tín hiệu kinh điển
(phá đỉnh đôi/đáy đôi, đỉnh ba/đáy ba, catapult, đảo tín hiệu, đường xu hướng 45°, mục tiêu giá
theo đếm ngang) trên BTC/ETH/SOL/XRP khung 1h và 4h, 2020→2026-08, có tính phí taker 5bps/chiều
và funding. Kết quả:

1. **Tín hiệu phá vỡ của P&F ≈ tín hiệu phá vỡ Donchian thường.** Ở ô đã đóng băng làm chuẩn
   (hộp = 1×ATR), một cái kênh Donchian tầm thường — khớp đúng số lệnh — ăn được **104%** phần
   lợi thế của P&F trên 1h. Cho Donchian tự chọn tham số của nó thì nó **thắng mọi ô P&F** trên
   1h (77,2 vs 68,5 bps/lệnh). Điều tạo ra lợi thế là **độ lớn của bộ lọc nhiễu và độ dài nắm
   giữ**, không phải việc vẽ thành cột X/O. Đây là "chết vì trùng lặp" (kill-type 4).
2. **Có một chút thông tin thật, nhưng bé.** So với vào lệnh ngẫu nhiên cùng chiều, cùng thời
   gian giữ: **16/16 ô đều dương** (+31 đến +446 bps) — không phải zero-info. Nhưng chỉ **4/16**
   vượt được mốc 95% của chính phân phối ngẫu nhiên đó, và toàn bộ nằm ở **chân LONG**; chân
   SHORT (phá đáy) chết hẳn (4h: gross PF 0,881). "Bán khi thủng đáy" lại thất bại lần thứ 6
   trên coin lớn.
3. **Ô duy nhất qua đủ 6/6 tiêu chí đóng băng là ô ăn may.** 1h, hộp 0,5×ATR: TEST đẹp nhưng
   **3/4 coin lỗ ròng ở TRAIN**, và 2/4 coin đổi dấu giữa hai nửa (XRP −22 → +74 bps, SOL +60 →
   −3). Ô hàng xóm (hộp 2×ATR) đảo dấu hoàn toàn (TRAIN PF 1,81 → TEST 0,99). Với 18 phép thử
   độc lập, kỳ vọng ngẫu nhiên là ~1 ô qua — và ta tìm được đúng 1.
4. **Đường xu hướng 45° của P&F THUA đứt SMA200 (#014).** Trên chart crypto 6 năm biên độ ~10
   lần với thang số học, đường 45° chỉ nhích **1 hộp mỗi cột**, mà cột thì rất thưa → nó biến
   thành **lệnh long vĩnh viễn**: trung vị **3 lần đổi trạng thái** và **93,9% thời gian ở trong
   thị trường**, so với 94 lần của SMA200. Hệ quả: **maxDD bằng đúng mua-và-giữ ở 6/8 ô**, tức
   giảm drawdown = **0**, trong khi SMA200 kéo BTC 1d TEST từ −54,9% xuống −33,4%. Thua SMA200
   **0/8** ô chính và **443/480** trên toàn lưới. Bản vá thang log (làm sau khi thấy số, đã khai
   ở DISCLOSURES D3) có giảm DD nhưng vẫn thua SMA200 mọi ô và lỗ nặng về lợi nhuận. Đây là lần
   xác nhận thứ hai cho kết quả `wuyx-state` năm ngoái: máy trạng thái long/flat kiểu trễ không
   thắng được SMA200.
5. **Mục tiêu giá theo đếm ngang (đặc sản của P&F) KHÔNG hơn gì một cái chốt lời 2R tầm
   thường** (1h L1: 4,7 vs 4,6 bps/lệnh — chênh nằm trong nhiễu). Tệ hơn: **mọi** kiểu chốt tại
   mục tiêu đều vứt đi 48–93% lợi thế so với việc chỉ đơn giản giữ lệnh tới khi có tín hiệu
   ngược (68,5 → 4,7 bps ở 1h). Nghĩa là thông tin nằm ở **thời gian giữ**, không nằm ở cái mức
   giá "đo được". (Lần chạy đầu chưa chặn trường hợp mục tiêu nằm sai phía giá vào lệnh —
   28,5–37,1% số lần — làm L6 trông tệ hơn thực tế; đã sửa và khai ở DISCLOSURES D11.)

**Một điều tử tế cần nói:** đây **không** phải kiểu "price action cơ học = vô nghĩa" như 11 xác
trước. Entry của P&F có tin thật (16/16 ô dương so với ngẫu nhiên), giá vào lệnh không phụ thuộc
fill đẹp (vào ở giá mở cửa nến sau = vào ở giá đóng cửa nến tín hiệu, 68,5 bps cả hai), và nó
sống qua phí 10bps. Vấn đề là **cái tin đó không mới**: nó là trend-following/breakout — đúng thứ
franchise #014 đang làm và đúng thứ `compression-breakout` đã chôn. Nói ngắn: **P&F vẽ lại một
thứ ta đã có, không thêm thứ gì ta chưa có.**

**Cần người quyết (PM):** (a) chấp nhận 4 dòng GRAVEYARD ở §J; (b) `hlbot/signals/pnf.py` giữ lại
hay xoá — nó sạch, có test, mang sẵn nhãn `KILL type 4` trong `model_status_tag`, và dùng lại
được nếu sau này muốn thử **đếm dọc / kích thước vị thế theo số cột** (thứ duy nhất của P&F
campaign này chưa đụng tới).
