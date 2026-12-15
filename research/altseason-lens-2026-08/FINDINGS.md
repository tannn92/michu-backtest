# FINDINGS — altseason-lens-2026-08

**Campaign:** is the regime M7 (HL XS mom14 hold-5) and M8 (HL upfrac20 hold-5) load on
identifiable a-priori as ALT-SEASON?
**Nature:** DIAGNOSTIC / lens. Ceiling = PHASE-LOCAL (FORWARD-ONLY) LENS-NOTE on an
existing monitor. No new candidate, no franchise-overlay claim, no config change.
**PREREG frozen** 2026-08-30 before any conditional number; TEST run once (`out_run.txt`).

**VERDICT: NO LENS-NOTE ATTACHES (0 of 4 M7/M8 cells).**
ST1 ETHBTC-trend → **INSUFFICIENT-EPISODES** for both monitors (gate L1 PASS, L2 FAIL, L3 PASS).
ST2 ALT-BREADTH → **NULL** for both monitors (L1 FAIL) and structurally unusable as a
"season" variable at all.
**But the campaign answered its question anyway** — see §5: the regime the two monitors
load on *is* the same regime, and ETHBTC alt-on *is* a decent name for it; the evidence
base is simply 3 effective occurrences, one of them wrong-signed.

---

## 1. ECHO TEST FIRST (the macro-conditioning sequencing rule)

`agreement(state, BTC-SMA200 franchise long/flat)`, reported before anything is interpreted:

| state | agreement FULL (n=2345) | agreement HL-window (n=1214) | verdict |
|---|--:|--:|---|
| ST1 ETHBTC-trend (alt-on/alt-off) | **0.539** | **0.568** | NOT an echo (≤0.7) |
| ST2 ALT-BREADTH (alts-/btc-leading) | **0.517** | **0.471** | NOT an echo (≤0.7) |

Reference point: the macro campaign's SPX/NDX states scored **0.735–0.759** and were
killed as franchise echoes. These two states are ~0.47–0.57, i.e. barely better than a
coin flip against the franchise state — **they are genuinely different variables**, so
this campaign is allowed to keep interpreting (the grave at
`macro-conditioning` / `breadth-dispersion overlay` is not being re-dug for the *state*).

Supporting redundancy detail (the table that alone answered the macro campaign):

| state | side | n | frac-long (franchise) |
|---|---|--:|--:|
| ST1 | alt-on | 1032 | 0.638 |
| ST1 | alt-off | 1313 | 0.539 |
| ST2 | alts-leading | 843 | 0.644 |
| ST2 | btc-leading | 1482 | 0.555 |

Only a 9–10pp difference in flat-day content between sides (macro M1 was 0.698 vs 0.102).
So no cell below can be explained by "one side just contains more flat days".

`agreement(ST1, ST2) = 0.615` — the two states are related but are not one variable in
two hats. `corr(M7, M8)` daily net pnl on their 1218 common days = **+0.571**
(pays the debt registered in FORWARD-MONITORS.md M8: correlated, not identical — but see §5,
at the *regime* level they are much closer to the same bet than 0.571 suggests).

Sanity anchors: P1 reproduces hl-xsmom `L2_mom14_h5+` FULL Sharpe **+1.205** exactly;
P2 reproduces hl-universe-factors `G3_upfrac20 h5+` FULL **+1.519** exactly. Reconstruction
of both monitor books is bit-faithful.

---

## 2. THE 20 CONDITIONAL LOOKS (5 series × 2 states × 2 sides, CLOSED)

Net Sharpe, state applied with a 1-day PIT lag.

### ST1 — ETHBTC vs its SMA100

| series | alt-on (n) | alt-off (n) | D = on − off |
|---|--:|--:|--:|
| **P1 = M7** mom14 h5, HL top-30 | **+2.175** (365) | +0.741 (849) | **+1.434** |
| **P2 = M8** upfrac20 h5, HL top-30 | **+3.075** (365) | +0.876 (849) | **+2.199** |
| P3 mom14 h5, Binance top-50 (2 cycles) | +0.839 (1048) | +0.910 (1317) | −0.070 |
| P4 REF mom7 h1, Binance top-50 (2 cycles) | +1.166 (1048) | −0.480 (1317) | +1.646 |
| P5 franchise BTC SMA200 (control) | +0.544 (1032) | +1.431 (1312) | −0.886 |

### ST2 — share of PIT top-50 beating BTC over 20d, cut at 0.5

| series | alts-leading (n) | btc-leading (n) | D |
|---|--:|--:|--:|
| P1 = M7 | +0.938 (374) | +1.330 (840) | −0.392 |
| P2 = M8 | +1.486 (374) | +1.534 (840) | −0.048 |
| P3 mom14 BN50 | +0.800 (843) | +1.068 (1482) | −0.267 |
| P4 REF mom7 BN50 | +0.455 (843) | +0.278 (1482) | +0.177 |
| P5 franchise (control) | −0.050 (843) | +1.819 (1482) | −1.868 |

**ST2 carries nothing for the XS books** (|D| ≤ 0.39 for all four L/S series) and is
structurally broken as a "season" variable: in the HL window `alts-leading` has **0
episodes ≥30 days and 75 episodes shorter than that**; over the full 2-cycle window it has
2 qualifying episodes against 129 short ones. A 20-day breadth count thresholded at 0.5
flips every few days — it measures a *week*, not a *season*. (Predicted as failure mode 5.)

---

## 3. EPISODE CONSISTENCY AND THE LENS-NOTE GATE

Gate (frozen): (L1) |D| ≥ 0.8 · (L2) every ≥30d episode of the favourable side has the
pooled sign, with ≥2 such episodes · (L3) agreement ≤ 0.7.

| series | state | D | favourable | Sh | ep≥30 | consistency | agree | L1 | L2 | L3 | verdict |
|---|---|--:|---|--:|--:|--:|--:|:-:|:-:|:-:|---|
| **M7** | ST1 | +1.434 | alt-on | +2.18 | 4 | **0.75** | 0.568 | P | **F** | P | INSUFFICIENT-EPISODES |
| **M7** | ST2 | −0.392 | btc-leading | +1.33 | 10 | 0.60 | 0.471 | F | F | P | NULL |
| **M8** | ST1 | +2.199 | alt-on | +3.08 | 4 | **0.75** | 0.568 | P | **F** | P | INSUFFICIENT-EPISODES |
| **M8** | ST2 | −0.048 | btc-leading | +1.53 | 10 | 0.60 | 0.471 | F | F | P | NULL |
| P3 | ST1 | −0.070 | alt-off | +0.91 | 13 | 0.69 | 0.539 | F | F | P | NULL |
| P3 | ST2 | −0.267 | btc-leading | +1.07 | 18 | 0.56 | 0.517 | F | F | P | NULL |
| P4 | ST1 | +1.646 | alt-on | +1.17 | 12 | 0.83 | 0.539 | P | F | P | INSUFFICIENT-EPISODES |
| P4 | ST2 | +0.177 | alts-leading | +0.46 | 2 | 1.00 | 0.517 | F | P | P | NULL |
| P5 | ST1 | −0.886 | alt-off | +1.43 | 13 | 0.46 | 0.539 | P | F | P | INSUFFICIENT-EPISODES (control) |
| P5 | ST2 | −1.868 | btc-leading | +1.82 | 18 | 0.50 | 0.517 | P | F | P | INSUFFICIENT-EPISODES (control) |

**What kills the M7/M8 note is L2, and it is worse than "0.75" looks.** The four alt-on
episodes in the HL window, dated (addendum in `out_run.txt`):

| # | dates | n | M7 Sharpe | M8 Sharpe |
|---|---|--:|--:|--:|
| 1 | 2024-05-22 → 2024-07-21 | 61 | **−2.27** | **−0.14** |
| 2 | 2025-05-11 → 2025-06-22 | 43 | +5.05 | +8.51 |
| 3 | 2025-06-24 → 2025-10-10 | 109 | +3.19 | +3.67 |
| 4 | 2026-07-14 → 2026-08-26 | 44 | +4.44 | +0.49 |

Episodes 2 and 3 are separated by **a single day** (2025-06-23, when ETHBTC dipped to its
SMA100 and back). They are one alt-on regime that the mechanical episode-splitter cut in
two. So the honest effective sample is **3 alt-on regimes: mid-2024 (negative for both),
mid-2025 (strongly positive), mid-2026 (positive)** — n_eff = 3, one of three with the
wrong sign, inside a single halving cycle. This is exactly failure modes 2+3 from the
PREREG, and it is why the frozen rule refuses the note rather than telling a story about
+2.18 vs +0.74.

---

## 4. THE 2-CYCLE CONTEXT CONTRADICTS ITSELF — the most important negative result

P3 and P4 differ **only** in signal horizon/hold (14d/hold-5 vs 7d/hold-1); same panel,
same PIT top-50, same book, same cost, same 2-cycle window, same state, identical episode
dates. Yet:

- **P4 (mom7 h1): D = +1.646**, alt-on +1.17 vs alt-off −0.48, over **25 episodes across
  both halving cycles**, 10/12 alt-on episodes positive vs 5/13 alt-off. This is by far the
  best-supported alt-season structure in the campaign — fast XS momentum earns its keep in
  alt-on and *loses money* in alt-off.
- **P3 (mom14 h5): D = −0.070.** Nothing. The state is completely uninformative for the
  configuration that is closest to M7's own (14-day signal, hold 5).

So the 2-cycle panel does **not** corroborate M7's alt-on premium; it corroborates a
*different, faster* momentum configuration. Read plainly: "XS momentum pays in alt-season"
is **not** a general law that M7 inherits — on the only data covering more than one cycle,
M7's own configuration is unconditioned by the state, and the +1.43 split seen on the HL
panel is a property of that 3.3-year window/universe, not of the horizon family.
This is evidence *against* promoting the alt-season story for M7, and it is the single
finding here that most deserves PM's attention.

(P4 cannot earn a note — it is a declared reference series, and its own consistency is
0.83, not 1.0. It is not a candidate and no work should start on it from this campaign;
if anyone wants it, that is a new PREREG with its own multiplicity budget.)

---

## 5. WHAT THE CAMPAIGN DID ANSWER (the part that is useful even with no note)

1. **The regime M7 and M8 load on is the same regime.** Daily corr is only +0.571, but both
   books put their premium in the *same* state: M7 +2.18/+0.74 and M8 +3.08/+0.88 across
   alt-on/alt-off, and both are flat-to-negative on the ST2 split. At the regime level the
   FORWARD-MONITORS suspicion ("nghi cùng một bet") is **confirmed**: they are one bet on
   one regime, and forward-scoring them as independent evidence would double-count.
2. **That regime has a name and it is knowable one day ahead.** ETHBTC-above-SMA100 is not
   the franchise state (agreement 0.57), is not a flat-day artifact (frac-long 0.64 vs
   0.54), and is a season-scale variable (12–13 qualifying episodes over 2 cycles). A
   forward reader *can* label each month before scoring the monitors.
3. **But the state is not the "2024-regime" explanation that was hoped for.** The suspicion
   in FORWARD-MONITORS was that M7/M8 are 2024-regime bets. ST1 does not rescue them: the
   split rests on 3 occurrences in one cycle, the mid-2024 occurrence has the wrong sign,
   and the closest long-history analogue (P3) shows no split at all.
4. **Anti-alignment with the franchise (observation only, NOT a claim).** The franchise
   control does the opposite of the monitors: it prefers alt-off (+1.43 vs +0.54) and
   btc-leading (+1.82 vs −0.05). Two notes on this, both restrictive: (i) per this
   campaign's own PREREG §3, any franchise split found here is **DEAD ON ARRIVAL** — it is
   a re-confirmation of the already-buried breadth/dispersion overlay (kill-type 4), never a
   new lead, and nothing in the live config may move because of it; (ii) it fails the same
   episode test anyway (consistency 0.46/0.50, partly because a long/flat book has
   zero-variance flat stretches). The *diversification* reading — "if M7/M8 ever become
   real, they would pay in the state where the franchise pays least" — is an observation
   worth carrying into a future portfolio-construction PREREG, not a result.

---

## 6. HONEST LIMITS (must travel with any quotation of the numbers above)

- **Multiplicity.** This lens runs on data already mined by ~200 alpha-factory looks, 544
  phase-lens looks and the M7/M8 campaigns themselves, plus 20 conditional looks here. No
  cell carries independent statistical value. The only evidentiary value of anything above
  is its behaviour at **future** occurrences.
- **Survivorship.** The HL panel is lifecycle-blind (0 delistings), so P1/P2 levels are
  upper bounds; the split compares two sides of the same biased book, which is largely but
  not provably common-mode.
- **One cycle.** P1/P2 cover 2023-05 → 2026-08, inside one halving cycle. Every ST1 alt-on
  day for M7/M8 sits in the @2024 cycle by construction.
- **No sweep.** SMA100, the 0.5 breadth cut and the ±0 band are the frozen a-priori values;
  none was tuned, and no result above may be re-quoted with a different window.
- **Deviation declared:** `episode_dates.py` (post-hoc) labels dates onto episode Sharpes
  already printed by the single TEST run. It adds no look and changed no verdict.

---

## 7. PROPOSAL FOR PM

**No LENS-NOTE is proposed** — the frozen gate refused it, and inventing softer text now
would be exactly the self-deception the deflation note in FORWARD-MONITORS warns about.

What is proposed instead is a **bookkeeping correction to the M7/M8 rows**, which follows
from §5.1 and requires no statistical claim:

> M7/M8 scoring note (altseason-lens-2026-08): M7 and M8 concentrate their premium in the
> SAME regime (ETHBTC > SMA100), Sharpe +2.18/+3.08 there vs +0.74/+0.88 outside; daily
> corr(M7,M8) = +0.57. They must be scored as **one bet**, not two independent forward
> confirmations. The state itself is NOT a franchise echo (agreement 0.57) but earns no
> lens-note: 3 effective alt-on occurrences in one cycle, one wrong-signed (2024-05→07),
> and the 2-cycle Binance analogue of M7's own configuration (mom14 h5) shows **no** split
> (D = −0.07). Forward-only; nothing here changes config.

And a **forward trigger** PM may choose to register (costs nothing, resolves the question
mechanically): at each monthly scoring of M7/M8, also record the ETHBTC-vs-SMA100 side of
the scored month. If, after 12 months, the alt-on months are consistently the ones carrying
the monitors' pnl **and** the count of ≥30d alt-on episodes since 2023-05 has reached ≥5
with no wrong-signed occurrence, the L2 condition would then be met on genuinely forward
data and a lens-note could be reconsidered under a new PREREG. Until then the campaign's
answer stands: the regime is real and nameable, the evidence for it is 3 episodes deep.
