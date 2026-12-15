# FINDINGS — campaign `va-retest-2026-09` (the PRISM author's actual trade, mechanised)

**Stage: Tier-1 / STAGE 1.** Nothing here is validated, deployable or a recommendation.
Pre-registration frozen 2026-09-19 before any signal→return number
(`PREREG.sha256` = `97b985717fc6f75ee27e4ae9f1557a81bcff259a5dc651b0124a827c2135ed36`).
Deviations: `DISCLOSURES.md` (D1–D8; **D1, D2 material and pre-freeze**). Full log: `out_run.txt`
(single run, 72 s on 10 cores); cells in `results.csv`; verdicts + faithfulness in `verdict.json`.

## 0. VERDICT

**The author's setup — impulse → retest of the developing value-area low → acceptance bar →
POC target, weekly-close invalidation — is a faithful mechanisation of his BTC 08–09/2026 call
(it fires 28–29/08 at the 76.9k node with an 88k target and a weekly-close-below-node exit), and
it has no measurable edge: on 73 perps × 6.7 years the LONG leg is +0.00R against a random entry
in the same SMA200 state under the same exits, in both halves, gross and net.**

| cell | n (TR/TE) | expR NET | vs N1 (any bar) | vs N2 (SMA200 state) | TRAIN / TEST vs N2 [CI] | gross | payoff vs null | verdict |
|---|---|---|---|---|---|---|---|---|
| **L1 LONG 1d (primary)** | 498 (274/224) | +0.05R, **+0.5 bps/trade** | +0.01 | **−0.00** | +0.00 [−0.16, +0.20] / +0.01 [−0.11, +0.14] | +0.01 | 1.31 < 1.39 | **KILL 1** (zero-info) |
| L1 SHORT 1d (mirror) | 732 (366/366) | +0.06R, +178 bps | +0.06 | +0.09 | **+0.17 [+0.08, +0.25]** / **+0.00 [−0.07, +0.08]** | +0.09 | 1.03 > 0.83 | **KILL 1** (TRAIN lift = 2021; dead band in TEST) |
| L2 LONG 4h retest bar | 662 (356/306) | +0.06R, +63 bps | +0.04 | +0.02 | +0.09 [−0.09, +0.32] / −0.05 [−0.14, +0.05] | +0.03 | 1.49 > 1.33 | KILL 1 (zero-info) |
| L2 SHORT 4h | 914 (443/471) | +0.04R, +130 bps | +0.03 | +0.06 | +0.16 [+0.09, +0.23] / −0.03 [−0.09, +0.03] | +0.06 | 1.02 > 0.80 | KILL 1 (not reproduced) |
| L3 LONG 1d, no VSA condition | 650 (356/294) | +0.06R, −62 bps | +0.01 | +0.00 | −0.03 / +0.04 | +0.00 | 1.43 ≈ 1.40 | KILL 1 (zero-info) |
| L3 SHORT 1d, no VSA | 908 (448/460) | +0.01R, +72 bps | +0.01 | +0.03 | +0.11 [+0.04, +0.19] / −0.04 [−0.10, +0.03] | +0.03 | 1.00 > 0.83 | KILL 1 (zero-info) |

Bar (PREREG §5): B1 fails in every cell (no cell has a lift ≥ +0.25R with CI > 0 in either half,
let alone both); B5 (gross lift > 0) passes trivially at +0.00…+0.09; B7 (E2 no-target lift ≥
+0.15) passes only for the SHORT legs (+0.16 / +0.18 / +0.14) — where it is the 2021 TRAIN effect;
DSR ≈ 0.00 everywhere (n_trials 6 and 62). **0 of 6 cells** clears the bar. Expected failure mode
**F1** ("L1 ≈ N2, most likely") is what happened; F5 (short mirror), F6 (2021), F7 (majors ≈ 0),
F8 (VSA adds nothing) and F9 (fires on 28–29/08, not 01–03/09) all occurred as written.

Kill-type summary: type 1 × 6. Nothing is PARKED; there is no forward monitor to set — the LONG
cell is dead-centre zero with 498 trades.

---

## 1. WHAT WAS RUN

- **Source**: the author's 8 posts (13/08–16/09/2026; text + charts) and the PM's
  `author_calls.json`. The rule is his BTC trade, not the book: 1d/3d/1w reading, impulse leg out
  of a downtrend (EMA89 < EMA200 on 21/08 — so "ribbon ordered" is *not* required, D2), value area
  built after the leg, "market rejected trades below 76k", target "87k, pre POC, pre neg delta",
  invalidation "weekly close below 76k".
- **Detector** (`hlbot/signals/va_retest.py`, imported by the campaign — no copy): impulse =
  close-to-close ≥ 2·k·ATR(at the start) over ≤ 10 bars, k = 1.5, close above the whole Sonic R
  ribbon, ≥ 1 bullish Harmony bar; leg end = first down close; developing profile = bars from the
  leg end to t−1 (≥ 5 bars; PRISM `price_matrix` 1% log bins, POC-anchored 70% `value_area`);
  signal = the FIRST bar of the episode whose low is in `[VA_low − 0.5 ATR, VA_low + 0.25 ATR]`,
  closes above `VA_low`, and is a quiet (no-supply) or bullish Harmony bar (L1; L3 drops the VSA
  clause; L2 takes the retest bar on 4h). One signal per episode; a failed retest (close below the
  edge) does not fire. Mirror for SHORT.
- **Levels** (identical formula for setup and every null draw): node = 5-day low incl. t (the
  retest low), hard stop = node − 1.5 ATR, weekly invalidation = ISO-week close < node → next open,
  TP1 = POC of the 365-bar prior-range profile (ending 20 bars before t) if ≥ entry + 1 ATR, else
  its highest-volume bin above; TP2 = 20-day cumulative-delta proxy < 0 after +1R printed; cap 60
  bars. Entry next open; NET = 5 bps/side + Binance funding.
- **Data**: 73 Binance USDⓈ-M perps (onboarded ≤ 2021-06, alive 09/2026; survivorship hits setup
  and null alike), 1d + 4h, 2020-01 → 2026-08, TRAIN 2020-23 / TEST 2024-26 by entry date.
  Faithfulness data (BTC/ETH/SOL/XRP through 2026-09-18) used only for §2.
- **Nulls**: 200 draws, count-matched per symbol × period, same levels / exits / costs — N1 any
  warm bar, N2 same SMA200 state. Exits E1–E5 on the same entries (payoff decomposition).
  Controls: count-matched EMA-pullback in the SMA200 state (D5: 2.4× the count), 4 parameter
  alternatives (k 1.0 / 2.0, stop 0.75 ATR, prior range 180), entry bracket, fee grid, per-year,
  halving bands, crash-strip, per-major.
- **Code**: engine unit-tested (`tests/test_va_retest.py`, 7 tests: fires on a synthetic
  accepted retest, silent on a failed one, L3 ⊇ L1, causality under truncation, short = mirror,
  ISO-week flags on 1d and 4h, model emits the reason string); ruff clean.

## 2. FAITHFULNESS — BTC 08–09/2026 (data through 2026-09-18; signal-level, outside the battery)

The author's levels: entry ≈ 77.5k (posted 04/09 02:12 UTC), **invalidation weekly close < 76k**,
hard stop ≈ 74.9k, **target 87k** ("pre POC, pre neg delta"), status OPEN on 19/09 (80,988).

| | detector (L1, 1d) | detector (L3, no VSA) | detector (L2, 4h bar) | author |
|---|---|---|---|---|
| impulse | 16/08 → 20/08 confirm (+16.1% to the confirm bar; the leg ran 63.0k → 78.3k, +24%) | same | same | "64k → 82k" |
| value-area low (tested node) | **76,880** (profile 22/08 → t−1; POC 78,827) | 76,880 | 76,880 | **"76k"** |
| signal bar | **29/08** (quiet bar, low 77,353, close 78,201) | **28/08** (low 76,853, close 77,806) | 28/08 20:00 (quiet 4h bar) | call posted after the 03/09 bar |
| entry (next open) | 78,201 | 77,806 | 77,806 | ≈ 77,500 |
| node / hard stop | 76,853 / 73,299 (1.5 ATR) · 74,860 with the 0.75-ATR alternative | 76,649 / 72,932 | 76,649 / 72,932 | 76,000 / ≈ 74,900 |
| TP1 | **87,993** (highest-volume bin above 80.7k in the 365-bar prior range; 180 bars → none above 82.5k) | 87,993 | 87,993 | **87,000** |
| invalidation | weekly close < 76,853 | weekly close < 76,649 | weekly close < 76,649 | weekly close < 76,000 |
| E1 path | **stopped out by the weekly close of Sun 13/09 = 76,805 < 76,853** (by 48 USD) → exit Mon 14/09 open 76,805, **−1.8%, −0.28R** | still OPEN on 18/09 (80,863; +3.9%, +0.63R; the 13/09 weekly close 76,805 > 76,649) | OPEN, +0.63R | OPEN (+4.5% at 80,988 on 19/09); the 76,000 line held |

Reading. (i) The detector **does** reproduce the author's trade: same impulse, same node (76.9k vs
his 76k — the node is the lower edge of the 76.88–77.65k bin; his "76k" is the wick zone under
it), same target (88.0k vs 87k, the Nov-2025–Feb-2026 volume node), same invalidation logic.
(ii) It fires on the **first** retest (28–29/08, lows 76,853 / 77,353), not on the 01–03/09 bars
he posted about (lows 76,368 / 76,152 / 76,927); the second dip is the same episode and "one
signal per episode" is the frozen rule (F9). His entry_ref 77.5k is 0.4–0.9% below the
detector's next-open entries. (iii) The **only** divergence in outcome is the node: 76,853 (the
28/08 retest low) versus his round 76,000 — the 13/09 Sunday close of 76,805 sits between the
two, so the mechanical rule was invalidated for −0.28R while the discretionary line survived and
is +4.5%. That is a 48-USD coin flip, not evidence either way, and it is exactly the kind of
level ambiguity the matched nulls are there to average out. (iv) ETH fired the same days (29/08,
node 2,404, TP1 2,966; exited +0.3R on the delta rule 11/09), SOL on 31/08 (L3) / 11/09 (L1),
XRP only on 4h (30/08, invalidated the next day). The BTC episode table (every day 18/08 → 18/09
with VA_low / VA_high / POC / TP1 / VSA class / week-end flag / delta) is in `verdict.json` →
`faithfulness.btc_table` and `out_run.txt`.

## 3. §B — THE CENTREPIECE: SETUP vs BOTH NULLS (E1, NET, ALL 73 symbols)

| cell | period | n | hit | payoff | expR | N1 expR | N2 expR | lift N1 [CI] | lift N2 [CI] | N2 payoff | bps/trade setup / N2 | hold setup / N2 | in SMA state |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 LONG | TRAIN | 274 | .50 | 1.46 | +0.17 | +0.15 | +0.17 | +0.02 [−0.15, +0.22] | **+0.00 [−0.16, +0.20]** | 1.56 | +284 / +327 | 19.5 / 17.1 | 0.83 |
| L1 LONG | TEST | 224 | .42 | 1.07 | −0.10 | −0.08 | −0.11 | −0.02 [−0.14, +0.11] | **+0.01 [−0.11, +0.14]** | 1.04 | −346 / −330 | 12.2 / 13.7 | 0.88 |
| L1 LONG | FULL | 498 | .46 | 1.31 | +0.05 | +0.04 | +0.05 | +0.01 [−0.10, +0.13] | **−0.00 [−0.11, +0.12]** | 1.39 | **+0.5 / +42** | 16.2 / 15.3 | 0.84 |
| L1 SHORT | TRAIN | 366 | .57 | 1.07 | +0.13 | −0.04 | −0.04 | +0.17 [+0.08, +0.24] | **+0.17 [+0.08, +0.25]** | 0.88 | +370 / −138 | 16.5 / 14.4 | 0.87 |
| L1 SHORT | TEST | 366 | .50 | 0.98 | −0.02 | +0.04 | −0.02 | −0.05 [−0.13, +0.02] | **+0.00 [−0.07, +0.08]** | 0.78 | −13 / +9 | 13.2 / 13.3 | 0.91 |
| L1 SHORT | FULL | 732 | .53 | 1.03 | +0.06 | −0.00 | −0.03 | +0.06 [+0.00, +0.11] | +0.09 [+0.03, +0.14] | 0.83 | +178 / −66 | 14.8 / 13.8 | 0.89 |

Rule 7h (money): the primary LONG cell earns **+0.5 bps per trade** net over 6.7 years — the
random SMA200-UP entry earns +42. Rule 7g (crash-strip, vs the stripped null): L1 LONG FULL
−0.13 vs −0.16 (+0.03); L1 SHORT +0.00 vs −0.08 (+0.08). Rule 7k: hold times of setup and null are
within 2 bars of each other in every cell (turnover matched by construction). Rule 7l: 32% of
LONG entries and 62% of SHORT entries share their date with ≥ 3 symbols — the SHORT book is a
market-day book (2021 and 2024 sell-offs), which is why its TRAIN lift is a year, not a rule.

**Exit decomposition (FULL, NET; same entries, exits swapped; null under the same exit):**

| cell | E1 author | E2 no target | E3 TP1 only | E4 3×ATR trail | E5 fixed 2R |
|---|---|---|---|---|---|
| L1 LONG expR / N2 lift | +0.05 / **−0.00** | +0.15 / +0.02 | +0.05 / −0.00 | −0.10 / −0.04 | −0.03 / +0.05 |
| L1 LONG payoff setup / N2 | 1.31 / 1.39 | 3.60 / 4.06 | 1.46 / 1.58 | 1.29 / 1.43 | 1.79 / 1.77 |
| L1 SHORT expR / N2 lift | +0.06 / +0.09 | +0.11 / +0.16 | +0.02 / +0.06 | +0.19 / +0.18 | +0.16 / +0.15 |
| L3 LONG N2 lift | +0.00 | −0.06 | −0.04 | +0.02 | +0.05 |
| L2 LONG N2 lift | +0.02 | −0.02 | +0.02 | +0.08 | +0.02 |

The author's exit package (E1) is the *worst* of the five for the LONG entry and it is
indistinguishable from what it does for a random entry: the POC target (TP1) fires on 32% of
trades, the weekly invalidation on 27%, the hard stop on 23%, the delta rule on 12%, time 6% —
for setup and null alike. Dropping the targets (E2) triples the payoff ratio **for the null too**
(4.06 vs 3.60). As in `rare-setups` and `prism`, **the payoff is the exit's; the entry contributes
nothing.**

**VSA ablation (L3 vs L1):** removing the "quiet or Harmony" clause adds 30% more signals and
moves the N2 lift by −0.03 (LONG) / −0.05 (SHORT). The acceptance-bar class carries no
information — the same result as `prism`'s `noI` ablation and `cvd-effort`.

**4h retest bar (L2):** same episode and levels, 4h trigger: LONG +0.02 vs N2 (TRAIN +0.09 /
TEST −0.05), SHORT +0.06 (TRAIN +0.16 / TEST −0.03). Nothing the daily bar did not already say.

## 4. §C — CONTROLS, SUB-PERIODS, MAJORS

**Per year and halving band (L1, lift vs N2; n):**

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| LONG | −0.08 (22) | −0.09 (106) | +0.06 (25) | +0.16 (121) | −0.03 (147) | +0.01 (68) | +0.24 (9) |
| SHORT | +0.18 (4) | **+0.71 (78)** | +0.01 (171) | +0.07 (113) | **−0.27 (133)** | +0.12 (130) | +0.24 (103) |

Halving bands: LONG is within ±0.2 in every band with n ≥ 30 (H06-18@2020 −0.09 / @2024 +0.16;
H24-36@2020 +0.00; H36-48@2020 +0.04). SHORT: H06-18@2020 **+0.81** (53) vs @2024 +0.09 (119);
H00-06@2024 **−0.38** (109). The SHORT TRAIN lift is the 2021 alt-season sell-offs — one band,
one cycle, opposite sign in the same band of the next cycle. Not phase-local; luck.

**Majors (FULL, lift vs N2; n):** L1 LONG — BTC **+0.26** (12), ETH −0.60 (15), SOL −0.74 (5),
XRP −0.34 (15); pooled majors −0.31 [−0.58, −0.00]. L1 SHORT — BTC +0.20 (11), ETH +0.34 (13),
SOL +0.19 (10), XRP +0.06 (5); pooled +0.23 [−0.05, +0.53]. B2 is unscoreable for LONG (SOL n=5,
BTC n=12) and the pooled majors LONG book is *worse* than its null. The BTC LONG sub-book that
the author trades is 12 trades, +0.26R vs its null, CI [−0.48, +1.09].

**B3 price control** (first EMA50 pullback in the SMA200 state, D5: 2.4× the count): LONG lift vs
N2 −0.05 (setup −0.00 → ratio not scoreable, both ≈ 0); SHORT +0.05 vs setup +0.09 (ratio 0.56).
Neither the setup nor the plain pullback beats a random entry in the same state.

**Parameter alternatives (L1, E1, ALL; N2 lift TRAIN / TEST / FULL):** k = 1.0 LONG −0.17 / +0.04
/ −0.08 (n 591) · k = 2.0 LONG +0.04 / +0.11 / +0.05 (387) · stop 0.75 ATR LONG −0.13 / +0.05 /
−0.07 · prior range 180 LONG +0.15 / +0.03 / +0.09 · SHORT: k = 1.0 +0.14 / +0.01, k = 2.0 +0.04
/ +0.09, stop 0.75 +0.14 / −0.05, range 180 +0.15 / −0.00. No reading moves any cell out of the
dead band in both halves; the tightest stop (0.75 ATR, R = 17% vs 24% of price) does not help.

**Entry bracket (7i):** signal-close / next-open / next-close within ±0.05R in every cell (LONG
FULL +0.05 / +0.05 / +0.03) — the entry price convention is not where anything hides.
**Fee grid:** the lift vs N2 is invariant to fee (0 → 16.4 bps) because null and setup pay the
same and hold the same; the LONG cell's own expR goes +0.05 → +0.04. **Funding:** LONG pays
87 bps/trade of funding on average (TRAIN 141) — the setup's whole gross edge (+0.09R) is funding.

**Overlay redundancy:** 84% of LONG signals and 89% of SHORT signals sit in the corresponding
SMA200 state; N2 − N1 = +0.01 (LONG) / −0.03 (SHORT): the state adds nothing to the exits either
way, so the impulse gate is neither better nor worse than the #014 state — it is the same set.

## 5. FAITHFULNESS AUDIT (playbook: what could have been built differently)

| # | the author says / shows | built as | could it hide an edge? |
|---|---|---|---|
| 1 | "market rejected trades below 76k" — a discretionary read of *which* dip is the retest | first accepted retest of the value-area low per episode | the 01–03/09 second dip is not a second signal; allowing re-entry after a flat exit would add trades of the same kind, not information |
| 2 | 1d / 3d / 1w charts | 1d episode + 1d or 4h trigger; weekly close from daily bars | a 3d trigger was not run; the 1d ↔ 4h comparison moved nothing |
| 3 | "pre POC" target 87k on a ~1-year profile | 365-bar prior-range node (88.0k on BTC) | 180-bar alternative run: same verdict |
| 4 | "pre neg delta" | 20-day signed-volume proxy (no trade-level delta in klines) | the TP2 rule fires on 12% of trades and is worth −0.00R vs the null under E3 (TP1 only) |
| 5 | weekly close below 76k = invalidation | weekly close < 5-day low at signal | the 48-USD BTC divergence (§2); nulls use the same rule |
| 6 | "double outside bars", "thin liquidity below = bullish", "absorption" (posts 09–10/09) | not built — context reads, not entry conditions | declared; they are the author's reasons *not* to exit, i.e. exit management |
| 7 | position sizing / scaling | single entry, single size | out of scope |

Faithfulness-first check on the bad result: the detector fires on the author's own trade with his
levels (§2); both halves, gross and net, both nulls, five exits, four parameter readings, two
trigger frames and the no-VSA ablation were run; the one BTC outcome divergence is a level
rounding, not a rule. What cannot be excluded: the author's *selection* of which impulses to
trade (he posts one; the detector trades 1.3/yr/symbol) — that is precisely the part a mechanical
rule cannot test and a matched null is designed to price.

## 6. WHAT THE BOT SENDS

`hlbot/signals/va_retest.py::VARetestModel` (`name = "va_retest"`, 1d closes, needs the 1d frame;
`look="L2"` + `intervals=("4h",)` for the 4h trigger) emits LONG/SHORT with `reason` =
`"VA-retest · impulse +16.1% · retest VA_low 7.688e+04 · acceptance (no-supply) · POC 8.799e+04 ·
invalidation weekly < node 7.685e+04 | <exit plan>"` and `status_tag` = the KILL string above.
Stop anchor for `levels.py` = the 5-day extreme. Expected frequency ≈ 1.3 LONG + 1.9 SHORT
signals per year per symbol. It is not wired into `default_models()`.

---

## 7. CHO USER

**Cách vào lệnh thật của tác giả PRISM có edge không?** Không. Chúng ta lấy đúng lệnh BTC tháng
8–9/2026 của anh ấy (nhịp đẩy 64k→82k, xây value area mới, "thị trường từ chối giao dịch dưới
76k", target 87k "trước POC, trước khi delta âm", vô hiệu khi đóng tuần dưới 76k) và cơ giới hoá
thành luật: nhịp đẩy ≥ 3 ATR trong ≤ 10 phiên vượt cả dải Sonic R → value area 70% của profile
sau nhịp đẩy → **lần retest đầu tiên** của mép dưới VA mà đóng cửa lại bên trong (nến yên lặng
hoặc nến Harmony tăng) → vào lệnh; stop = node − 1,5 ATR; vô hiệu = đóng tuần dưới node; TP1 =
node khối lượng lớn của vùng cũ phía trên; TP2 = delta 20 phiên âm sau khi đã +1R.

- **Kiểm tra trung thực trên BTC**: luật bắn đúng lệnh của tác giả — nến 29/08 (L1) / 28/08 (L3),
  mép VA = **76.880** (anh ấy: 76k), target = **87.993** (anh ấy: 87k), vô hiệu = đóng tuần dưới
  node. Khác biệt duy nhất: node của máy là đáy retest 76.853, của anh ấy là số tròn 76.000 —
  nến tuần 13/09 đóng 76.805, nằm **giữa hai mức** (cách 48 USD), nên phiên bản máy bị vô hiệu
  −0,28R còn phiên bản người vẫn mở +4,5%. Đó là đồng xu, không phải bằng chứng.
- **Trên 73 coin × 6,7 năm (498 lệnh LONG)**: expectancy **+0,00R so với vào lệnh ngẫu nhiên
  trong cùng trạng thái SMA200-UP với cùng stop/target/vô hiệu** — TRAIN +0,00, TEST +0,01, gross
  cũng +0,01, khoảng tin cậy phủ 0 cả hai nửa. Tiền: **+0,5 bps/lệnh** ròng; entry ngẫu nhiên
  +42 bps. Payoff của setup (1,31) **thấp hơn** của null (1,39) — lặp lại đúng bài học
  rare-setups: tỉ lệ lời/lỗ là của cách THOÁT, không phải của cách VÀO. Đổi 5 kiểu thoát, setup và
  null dịch chuyển y như nhau.
- **Điều kiện VSA** (nến no-supply / Harmony) không thêm gì (bỏ đi: −0,03R). **Nến 4h** thay nến
  ngày: không khác. **Chân SHORT** (gương): TRAIN +0,17R nhưng toàn bộ nằm ở 2021 (+0,71R), TEST
  +0,00 — lần thứ 8 chân short không sống qua nửa sau. **4 coin lớn** LONG: gộp lại **kém null
  −0,31R** (BTC +0,26R trên 12 lệnh, ETH −0,60, XRP −0,34).
- **Kết luận**: KILL loại 1 (zero-info) cho cả 6 ô. Không có gì để theo dõi forward: ô chính
  nằm chính giữa số 0 với 498 lệnh. Cái tác giả có mà máy không có là **việc chọn nhịp đẩy nào
  đáng trade** — phần đó không cơ giới hoá được, và giá của nó đúng bằng khoảng cách giữa 76.853
  và 76.000.

**Bot gửi gì?** `VARetestModel` phát tín hiệu LONG/SHORT trên nến ngày với `reason` ghi nhịp đẩy
%, mép VA, loại nến chấp nhận, POC target, mức vô hiệu tuần; `status_tag` ghi rõ KILL. Khoảng
1,3 LONG + 1,9 SHORT tín hiệu/năm/coin. Không giao dịch theo nó; nó tồn tại để lệnh tiếp theo của
tác giả được đối chiếu từng dòng với máy.
