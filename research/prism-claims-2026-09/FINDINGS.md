# FINDINGS — campaign `prism-claims-2026-09` (four PRISM claims from the ZEC thread, tested as claims)

**Stage: Tier-1 / STAGE 1.** Nothing here is validated, deployable or a recommendation.
Pre-registration frozen 2026-09-23 before any signal→outcome number
(`PREREG.sha256` = `cf0249ca3fc72e6ec38789e6a27cb550bc4a762a78ddceac16bc504d69e35c2f`).
Deviations: `DISCLOSURES.md` (D1–D9; none material). Full log: `out_run.txt` (single run, 228 s
on 11 cores); cells in `results.csv`; verdicts + ZEC check in `verdict.json`.

## 0. VERDICT

**Three of the four claims do not beat the random comparison that would be true if they were
vibe; the fourth (three stacked balances → fade to the previous POC) carries a real-looking
lift on the daily chart in TRAIN that does not reach the bar in TEST, is absent on 4h and on the
majors, and is PARKED.** Every rate below is against a null that draws random bars of the same
symbol, period and SMA200 state and places a level at the same ATR distance (rule 7k/7l).

| claim | measure (1d primary) | value | null | lift [95 % CI] TRAIN / TEST | verdict |
|---|---|---|---|---|---|
| **C1 rate** — after 3 stacked balances price returns to POC(E2) within 40 bars | P(revisit), n = 234 | **45.7 %** | same-distance random 38.1 % | **+7.7 pp** [+1.7, +13.8] FULL; TRAIN +7.4 [−1.0, +15.5] / TEST +8.1 [−0.2, +16.6]; after **2** balances **−5.4 pp** [−7.4, −3.6] | DOES NOT HOLD as measured (< +10 pp, CI touches 0 in both halves); 4h −2.6 pp |
| **C1 book** — SHORT the third area (V0) to POC(E2), stop above it, 40-bar cap | expR NET, n = 238 (138 / 100) | **+0.65 R**, +300 bps/trade, hit 37 %, payoff 3.5 | geometry-matched same-state −0.02 R, hit 27 %, payoff 2.6 | **+0.68 R** [+0.42, +1.31] FULL; TRAIN **+0.98** [+0.49, +1.46] / TEST **+0.27** [−0.24, +1.33]; gross +0.66; strip +0.56; G2g 0.16 | **PARKED** (positive both halves, B1 not met; majors −0.21 R n = 12; DSR₁₂ 0.41; 4h: TEST +0.00 → KILL 4) |
| **C2** — top-quintile delta + Dead/uncoloured bars at a 20-bar high = exhaustion | P(low ≤ close − 1.5 ATR within 20), C2b n = 863 (C2a n = 52) | 53.2 % | at-the-top bars without the flag 50.8 % | C2b +2.4 pp [−0.9, +5.7]; TRAIN +3.9 / TEST +0.8; **C2a 4h −17 pp** [−24, −10] | **KILL 1** (C2a 1d n-blocked; 4h C2a = continuation, not exhaustion) |
| **C3** — breakout ≥ 1.5 ATR away from a top-decile time node → revisit within 40 | P(revisit), n = 6,456 | 65.8 % | random level at the same distance 66.0 % | **−0.2 pp** [−1.3, +0.9]; big-move null +1.3; UP +5.1 / DOWN −4.6 (both CI ≠ 0); 4h +0.9 | **KILL 1** (magnet = any 1.7-ATR excursion; a ±5 pp direction asymmetry only) |
| **C4** — unaccepted print (vol ≥ 4× median, range ≤ 1 ATR): midpoint revisited within 40 | P(touch), n = 303 | 94.4 % | 95.6 % | −1.2 pp [−3.8, +1.3] (midpoint is 0.18 ATR from the close — trivially revisited by both) | **KILL 1** |
| **C4** — single print, fast pass-through bar (range ≥ 2 ATR, body ≥ 70 %) | P(touch), n = 1,847 | 84.8 % | 82.2 % | +2.6 pp [+1.0, +4.2]; TRAIN +2.1 [−0.3, +4.3] / TEST +3.2 [+0.9, +5.5]; big-move null +2.5; majors **−6.8 pp**; 4h −0.1 | **KILL 1** (< +10 pp; not on majors) |
| **C4** — single print, gap bar (no overlap with the previous bar) | n = 1 (1d) / 16 (4h) | 16/16 revisited | 96.8 % | +3.2 pp on 16 events | PARKED (n-blocked: 24/7 perps do not gap) |

Kill-type summary: type 1 × 5 (C2, C3, C4 ×2 … zero-info vs the matched null), type 4 × 4 (all
C1 4h books + 1d V1: the price-only "3 up-steps → fade" reproduces ≥ 70 %), PARKED × 4 (1d V0 /
V2 books; C2a 1d; SP-gap). Expected failure modes F2 (C1 rate ≈ null), F4 (C2a near-empty),
F5 (C3 = distance mean reversion), F6 (UNACC trivially revisited, SP-gap empty) and F8 (ZEC not
marked on 1d with W = 20) all occurred as written; F3 ("extremes continue" for the fade) did
**not** — the fade is the positive side on 1d and the continuation comparator is −0.13 R.

---

## 1. WHAT WAS RUN

- Data: 73 Binance USDⓈ-M perps (survivorship-biased, hits claim and null alike), 1d primary /
  4h secondary, 2020-01 → 2026-08, TRAIN 2020-23 / TEST 2024-26 by event timestamp. ZEC
  through 2026-09-22 for §3 only.
- Detectors (`hlbot/signals/prism_claims.py`, unit tests `tests/test_prism_claims.py` 10/10):
  rolling 20-bar 70 % value area (PRISM `price_matrix` / `value_area`), balance = VA width
  ≤ 3 ATR and ≥ 14/20 closes inside; episodes = runs of balance bars; stack = three
  non-overlapping, stair-stepped episodes within 30-bar gaps and 120 bars; V0 recognise / V1
  breakout / V2 failed extension; C2 = 5-bar signed-volume proxy in the rolling top quintile +
  three Dead (C2a) or three no-Harmony-no-spread (C2b) bars at a 20-bar high; C3 = top-decile
  time-at-price node over 120 bars, breakout 1.5 ATR, revisit within 0.25 ATR; C4 = UNACC /
  SP-gap / SP-fast bars, midpoint touch.
- Nulls (200 draws per event): N2 same symbol / period / SMA200 state with a pseudo-level at the
  same ATR distance (primary); N1 any bar; NM same-direction ≥ 1-ATR move bars (C3/C4);
  local-high bars without the flag (C2); geometry-matched same-state trades for the C1 book.
  CIs: event bootstrap (2,000) and symbol-cluster bootstrap (500). Costs 5 bps/side + Binance
  funding (short receives). Price-only control: 3 ascending 20-bar block means ≥ θ ATR apart,
  θ = 3.0 by count match. Continuation comparator: the same entries traded with the trend.

## 2. PER CLAIM

### C1 — "Khi xuất hiện 3 vùng 2-sided, đó là bất tương xứng, price sẽ di chuyển hướng ngược lại"
**Operationalised** as P(price returns to the POC of the second area within 20/40 bars) after the
third area is recognised, vs the same-distance revisit rate of random same-state bars; and as a
fade book to that POC. **Number:** revisit 45.7 % vs 38.1 % (+7.7 pp; TRAIN +7.4 / TEST +8.1,
each CI just touching 0); after only **two** stacked areas the revisit rate is *below* the null
(−5.4 pp, CI < 0) and after a lone balance ≈ null — so "asymmetry grows with the number of
areas" is directionally what the data show (−5 → +8 pp), but the size at three is below the
+10 pp bar and vanishes on 4h (−2.6 pp) and with 10-bar areas (−1.5 pp). Per year: 2023 +14,
2024 +12, 2026 +20 pp; 2021 −9, 2025 −4.
**Book (1d V0):** +0.65 R net / +300 bps per trade (0.6 trades / yr / symbol), lift +0.68 R vs
the geometry-matched null with hit 37 % vs 27 % and payoff 3.5 vs 2.6 — for once *both* the hit
rate and the payoff move, and the price-only staircase reproduces only 16 % (G2g passes), gross
+0.66, stripped +0.56, symbol-cluster CI [+0.47, +1.27]. What fails: TEST +0.27 [−0.24, +1.33]
(B1), the four majors together −0.21 R on 12 trades (BTC −0.37 on 7), DSR₁₂ = 0.41, the
year table (2023 +1.9 R and 2024 +1.2 R carry it; 2021 −0.33, 2025 −0.13, 2026 −0.32), and
the side split flips between halves (LONG-after-down-stack TRAIN +1.44 / TEST −0.12;
SHORT-after-up-stack TRAIN −0.23 / TEST +1.14). V1 (breakout) +0.12 R = the staircase's +0.11
(KILL 4); V2 +0.19 R with CIs covering 0 (PARKED). On **4h** every book is ≤ +0.12 R FULL and
+0.00 R in TEST, equal to the price-only staircase (KILL 4). **Verdict: PARKED** (revive only
with forward data: TEST lift ≥ +0.25 R with CI > 0 and majors ≥ 0 on ≥ 15 trades). Two
stacked areas → fade is dead on arrival.

### C2 — "buy vô cùng hung hãn với delta dương, nhưng nến lại không có màu … buying vacuum"
**Operationalised** as the rolling top quintile of the 5-bar signed-volume proxy AND three Dead
bars (C2a, as specified) or three uncoloured bars (no Harmony, spread z ≤ 0; C2b) at a 20-bar
high; outcome = a 1.5-ATR pull-back within 20 bars vs at-the-top bars without the flag.
**Number:** C2a fires 52 times on 1d in 6.7 years (n-blocked; FULL −4.6 pp) and 181 times on
4h where it is **−17 pp** [−24, −10] — big delta into Dead bars at a high is *continuation*, the
opposite of the claim. C2b: +2.4 pp [−0.9, +5.7] on 1d, −3.4 pp on 4h; forward 20-bar return
lift +2.5 % (1d) / +0.7 % (4h), TEST +0.1 / −0.3 %. As a flag on the C1 book: C2b-true trades
+0.82 R (n = 28) vs +0.63 R without — no separation the CI can see. **Verdict: KILL 1.**
*Quarantined post-hoc lead (D5, not scored):* the C2b flag on the price-only staircase fade
splits +0.45 R [+0.07, +1.25] (n = 95, TRAIN +0.47 / TEST +0.48, each CI covering 0) on 1d and
+0.50 R [+0.19, +0.80] on 4h (but TRAIN −0.00 / TEST +0.94) — a sign-consistent-on-1d,
half-dead-on-4h split that would need its own PREREG.

### C3 — "time peak/node: magnet cực mạnh, khi breakout giá sẽ quay trở lại bởi lực hút"
**Operationalised** as the revisit (within 0.25 ATR) of a top-decile time-at-price level within
20/40/60 bars after a ≥ 1.5-ATR close beyond it, vs a random level at the same distance after a
random same-state bar (and after a random ≥ 1-ATR move bar). **Number:** 6,456 events on 1d
(1.7 ATR mean distance): revisit **65.8 % vs 66.0 %** (−0.2 pp [−1.3, +0.9]); vs big-move bars
+1.3 pp; 20 / 60 bars −0.1 / −0.3 pp; 4h +0.9 pp; 1.0-ATR breakouts −0.4 pp. The only
structure is directional: UP breakouts revisit +5.1 pp more than the null and DOWN breakouts
−4.6 pp less (both CI ≠ 0, both halves) — upward excursions pull back a little more, downward
ones continue; the node itself adds nothing a same-distance level does not. Majors: BTC −7.7,
ETH −4.2, SOL +3.0, XRP +3.7 pp. **Verdict: KILL 1** — the "magnet" is the ordinary revisit
probability of any level 1.7 ATR behind the close (two thirds within 40 bars), which is also
why it feels true on every chart.

### C4 — "unaccepted … giá sẽ quay trở lại nhằm xác nhận"; "single print: GAP hiện đại"
**Operationalised** as the touch of the bar's midpoint within 20/40 bars vs the same-distance
random level. **Number:** UNACC bars (0.8 / symbol-year on 1d): midpoint 0.18 ATR from the
close, revisited 94.4 % vs 95.6 % (−1.2 pp) — both event and null are near-certain because
the level is inside the next bar's range. SP-fast (4.9 / symbol-year): 84.8 % vs 82.2 %
(+2.6 pp [+1.0, +4.2]; big-move null +2.5), TEST +3.2 but majors −6.8 pp and 4h −0.1 pp.
SP-gap: 1 event on 1d, 16 on 4h (all revisited; null 96.8 %). **Verdict: KILL 1** (UNACC,
SP-fast), PARKED n-blocked (SP-gap).

## 3. ZEC FAITHFULNESS CHECK (discovery observation; in no statistic)

Author: ZECUSDT.P 1d, 450 → 1,680 in six weeks, three stacked 2-sided areas, "vùng mà seller
mắc bẫy lần gần nhất" ≈ 1,000.
- **1d, W = 20 (frozen primary):** the last balance episode ends **2026-08-21** (POC 490); from
  08-22 the 20-bar VA is 3–7 ATR wide on every bar, so the detector sees *no* balance and *no*
  stack in September — nothing is marked on 09-22/23 (F8 as predicted: with 20-bar areas a
  6-week, 3.7× run is one imbalance, not three balances).
- **1d, W = 10 (declared alternative):** areas 490 (06-25 → 08-16) → 833 (08-27 → 09-07) → 1,147
  (09-11 → 09-13); **3-stack recognised 2026-09-13 at close 1,062, target POC(E2) = 833**, V1 on
  09-16 at 1,337; stop 1,252 / 1,429 — the fade was stopped out on 09-16 / 09-17 (price 1,680
  on 09-22). Prior-balance POC = 833, not ~1,000.
- **4h, W = 20:** 3-stack recognised **2026-09-08 16:00** (852 → 1,015 → 1,185), close 1,148,
  **target 1,014.9 ≈ the author's ~1,000**; V1 09-09 at 1,238; stop 1,230 / 1,283 → stopped on
  09-16. On **09-20 → 09-22** the detector holds a 2-stack (1,138 → 1,477; the 1,091–1,268 and
  1,097–1,268 episodes overlap and break the chain) with target 1,138.5, V1 09-21 08:00 at
  1,564, V2 09-21 00:00.
- **C2 on the last 1d bars (09-18 → 09-22):** delta proxy in the top quintile on 09-18/19/20 and
  "at the top" — but the bars are not Dead (vz 0.1–0.2) and their spreads are wide (sz 0.9–2.8;
  09-18 is a Harmony bar), so neither C2a nor C2b is true: by the engine's classes ZEC's top has
  result, i.e. colour.
- **C3 / C4 in 08–09/2026 (1d):** node breakouts 08-19 (node 510) and 08-21 (553) — neither
  revisited; no top-decile node forms near 1,000 (too little time there). SP-fast bars 08-19,
  09-03, 09-10, 09-16 — 1 of 4 midpoints revisited so far.
Read: the *shape* the author describes exists in the machine's terms on 4h (three areas, target
≈ 1,000, recognised two weeks before his post) and on 1d only with 10-bar areas; both versions
of the fade were stopped out by the run he posted at the top of. The 1d W = 20 detector — the
frozen primary — does not mark the chart at all.

## 4. WHAT THE BOT SENDS

`hlbot/signals/prism_claims.py::StackedBalanceModel` (`name = "prism_claims"`, 1d closes,
`variant = "V0"`) emits SHORT after three ascending balances / LONG after three descending, with
`reason` = `"3 vùng cân bằng ↑ (V0) · VA3 <val>-<vah> · POC2 <target> (<d> ATR) · stop <s> · C2
vacuum a✗b✓ | <exit plan>"` and `status_tag` = the PARKED string. ≈ 0.6 signals / yr / symbol.
Not wired into `default_models()`; it exists so the next such call can be checked line by line.

## 5. CHO USER — học được gì từ PRISM?

Tác giả PRISM viết 4 mệnh đề về hành vi giá trong thread ZEC. Chúng tôi biến từng mệnh đề
thành luật đo được và so với **ngẫu nhiên cùng điều kiện** (cùng coin, cùng thời kỳ, cùng trạng
thái SMA200, mức giá đặt cùng khoảng cách ATR) trên 73 coin × 6,7 năm, nến ngày (chính) và 4h.

- **"3 vùng 2-sided chồng nhau → giá quay về vùng dưới" — đúng một nửa, chưa đủ thành luật.**
  Sau 3 vùng, giá về POC vùng 2 trong 40 nến **45,7 %** so với **38,1 %** của mức ngẫu nhiên
  cùng khoảng cách (+7,7 điểm, chưa qua ngưỡng +10 và khoảng tin cậy chạm 0 ở cả hai nửa). Điểm
  đáng nhớ: sau **2 vùng** giá về vùng dưới *ít hơn* ngẫu nhiên (−5,4 điểm) — hai bậc là xu
  hướng tiếp diễn, ba bậc mới bắt đầu có "bất tương xứng". Sổ fade vùng 3 về POC vùng 2 trên
  nến ngày: **+0,65 R, +300 bps/lệnh ròng**, hơn ngẫu nhiên +0,68 R, cả tỉ lệ thắng (37 vs 27 %)
  lẫn payoff (3,5 vs 2,6) đều hơn, control giá thuần chỉ tái tạo 16 % — nhưng TRAIN +0,98 /
  TEST +0,27 (CI phủ 0), **4 coin lớn âm** (12 lệnh), 2023–24 gánh gần hết, 4h chết hẳn ở TEST
  (+0,00). → **PARKED**: chỉ hồi sinh bằng dữ liệu tương lai. Bot có `StackedBalanceModel` để
  đối chiếu từng lệnh sau này.
- **"Buying vacuum" (delta dương mạnh nhưng nến không màu) — không đo được như tác giả nói.**
  Định nghĩa đúng chữ (delta top 20 % + 3 nến Dead) gần như không xảy ra trên nến ngày (52 lần /
  6,7 năm) và trên 4h cho kết quả **ngược**: −17 điểm — tức là *tiếp diễn*, không phải kiệt
  sức. Bản nới ("không Harmony, biên độ hẹp") ≈ 0. Ngay trên ZEC, 3 nến cuối 18–20/09 có delta
  top nhưng biên độ rộng (sz 0,9–2,8), nến 18/09 là Harmony — máy thấy "có màu". KILL.
- **"Time node là nam châm" — đúng nhưng vô dụng.** Sau khi thoát node ≥ 1,5 ATR, giá quay lại
  trong 40 nến **65,8 %** — và một mức *bất kỳ* cách giá đúng bấy nhiêu cũng được quay lại
  **66,0 %**. Lực hút là của khoảng cách, không phải của node. Chỉ có bất đối xứng hướng: thoát
  lên quay lại nhiều hơn +5 điểm, thoát xuống ít hơn −5 điểm (xuống thì đi luôn). **Không dùng
  được làm TP/exit**: nó không cho thêm xác suất nào so với "đặt TP cách 1,7 ATR".
- **"Unaccepted / single print sẽ được quay lại" — đúng tầm thường.** Nến volume lớn biên độ nhỏ
  có điểm giữa cách close 0,18 ATR → 94 % được chạm lại, ngẫu nhiên 96 %. Nến xuyên nhanh:
  84,8 % vs 82,2 % (+2,6 điểm), nhưng 4 coin lớn −6,8 điểm, 4h 0. Gap thật hầu như không tồn tại
  trên perp 24/7 (1 nến/6,7 năm). KILL.
- **Faithfulness trên ZEC:** với vùng 20 nến ngày (định nghĩa chính) máy **không thấy** 3 vùng
  nào trong tháng 9 — cú chạy 450 → 1.680 là *một* imbalance. Với vùng 10 nến ngày hoặc trên 4h,
  máy thấy 3 vùng và target ≈ 833 (1d) / **1.015 (4h, ≈ 1.000 của tác giả)**, nhận diện
  08–13/09, và cả hai fade đều **bị stop** bởi chính cú chạy tác giả đăng ở đỉnh. Chỗ tác giả
  đọc đúng "hình", máy chưa thấy "tiền".

**Thành luật được gì?** Một mệnh đề duy nhất còn sống trên giấy: *ba* vùng cân bằng chồng nhau
trên nến ngày → fade về POC vùng thứ hai, +0,65 R, nhưng chỉ ở mức PARKED (TEST chưa đủ, coin
lớn âm). "Time node = nam châm" **không** là luật TP; "unaccepted/single print" **không** là
luật; "buying vacuum" như định nghĩa **không** xảy ra. Bài học lặp lại lần thứ N của lab:
"giá sẽ quay lại X" đúng với hầu hết X cách giá 1–2 ATR — phải hỏi *so với mức ngẫu nhiên cùng
khoảng cách* thì còn lại bao nhiêu; ở đây còn lại ≈ 0.
