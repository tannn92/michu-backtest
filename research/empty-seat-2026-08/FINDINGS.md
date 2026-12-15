# EMPTY-SEAT-2026-08 — FINDINGS

*Alpha Researcher (opus), 2026-08-30. Meta-study, STAGE 1 (Tier-1 re-slice). PREREG
frozen before the first conditional number; screen run ONCE.*
Artifacts: `PREREG.txt` · `screen.py` → `out_run.txt` + `results.csv` (the frozen screen) ·
`qa_checks.py` → `out_qa.txt` (self-QA incl. a placebo test) ·
`mechanism.py` → `out_mechanism.txt` (post-screen, descriptive) ·
`episodes.py` → `out_episodes.txt` (post-hoc exploratory, non-selectable).

**Question.** The live franchise (#014 SMA200 long/flat, BTC+ETH) is FLAT on 45.7% of
days 2021+. The graveyard-regime-review mandated ranking hypotheses by "does it pay when
the franchise is FLAT?". This is that screen, run over the Lab's existing inventory:
13 already-computed pnl series × 1 mask (BTC below its own SMA200, shift-1 aligned).

**Headline answer: NO. 0/13 FLAT-PAYER, and not one series came close** — the screen's
first condition (flat-days Sharpe ≥ 1.0) is never met (best +0.94), and its third
(specialization: flat > long) is met by **0/13**. Mean flat-minus-long gap −0.65, median
−0.50, best case −0.007. On the frozen screen the Lab does not merely lack a flat-day
specialist: every signal it owns is *fair-weather*, concentrating its pnl in the days the
franchise is already long. The empty seat is not fillable from current inventory.
Kill-type **4 (redundant-with-franchise)**, applied to the *direction* "fill the empty
seat by re-slicing what we already have", not to any individual alpha (all 9 factory
series were already in the graveyard).

**Two qualifications I am putting in the headline rather than the footnotes**, because
they change how strongly the second sentence may be quoted:
(a) the 13/13 unanimity is much cheaper than it looks — the 13 series are only ~5.5
effective (§2 D3), and against a structure-preserving placebo the gap sits at
z ≈ −1.6, P ≈ 0.055 (§2.5 QA2): a real tilt, **not** an established law;
(b) the deficit is not spread over flat days — it is concentrated almost entirely in the
*brief* whipsaw dips below SMA200, while the sustained flat stretches are mildly positive
(§3). "The seat cannot be filled" is firm; "flatness is uniformly poison" is not.

---

## 1. The 13-row table (net Sharpe, window 2021-01-01..2026-08-26)

n_flat = 944 days (543 in H1 2021-23, 401 in H2 2024+), n_long = 1120, n_full = 2064.
Direction = the direction of that alpha's best TEST look in its family results.csv.
`betaF` = beta of the series to the EW PIT market **inside flat days** (F4 probe).

| id | series (dir) | FLAT | LONG | FULL | flat H1 | flat H2 | long H1 | long H2 | flat ann | betaF | screen |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | volume-liquidity/A4_divergence (+) | −0.13 | +0.51 | +0.20 | −2.00 | +1.30 | +0.45 | +0.56 | −6.5% | +0.01 | no (C1,C2,C3) |
| S02 | ohlc-geometry/A1_clv10 (+) | −0.01 | +0.59 | +0.32 | +0.23 | −0.20 | +0.65 | +0.53 | −3.1% | −0.05 | no (C1,C2,C3) |
| S03 | ohlc-geometry/A6_nearhigh (+) | −0.53 | +0.95 | +0.25 | −1.50 | +0.22 | +1.21 | +0.75 | −19.9% | −0.17 | no (C1,C2,C3) |
| S04 | sign-patterns/A1_upfrac20 (+) | +0.28 | +0.29 | +0.28 | −0.35 | +0.76 | −0.75 | +1.38 | +4.0% | −0.01 | no (C1,C2,C3) |
| S05 | jump-response/A3_post_crash_bounce (+) | **+0.58** | +1.00 | +0.81 | +0.69 | +0.55 | +0.26 | +1.73 | +14.5% | −0.02 | no (C1,C3) |
| S06 | beta-structure/A3_corr_btc60 (+) | +0.13 | +0.52 | +0.33 | +0.50 | −0.09 | −0.79 | +1.55 | −1.2% | −0.11 | no (C1,C2,C3) |
| S07 | higher-moments/A3_ivol20 (long-low) | +0.18 | +0.45 | +0.32 | +0.51 | −0.01 | −0.02 | +0.86 | +0.3% | −0.14 | no (C1,C2,C3) |
| S08 | vol-dynamics/A2_volofvol (long-low) | −0.16 | +0.73 | +0.30 | −0.12 | −0.20 | −0.46 | +1.71 | −10.2% | −0.15 | no (C1,C3) |
| S09 | interactions/I1_mom30_in_lowvol20 (+) | −0.75 | +1.01 | +0.34 | −0.36 | −1.27 | +0.57 | +1.68 | −14.3% | −0.10 | no (C1,C3) |
| S10 | REF/mom7 (+) | −0.13 | +0.36 | +0.13 | +0.22 | −0.42 | +0.11 | +0.61 | −8.2% | −0.07 | no (C1,C2,C3) |
| S11 | REF/mom1 (+) | −1.16 | −0.80 | −0.96 | −2.00 | −0.61 | −0.66 | −0.92 | −30.7% | −0.06 | no (C1,C3) |
| S12 | REF/lowvol20 (long-low) | −0.23 | +0.58 | +0.19 | −0.12 | −0.34 | −0.31 | +1.31 | −13.7% | −0.18 | no (C1,C3) |
| S13 | ohlc-geometry/A1_clv10_wk [STORED/legacy] | **+0.94** | +1.22 | +1.10 | +0.44 | +1.38 | +0.75 | +1.64 | +20.4% | −0.03 | no (C1,C3) |

Screen (frozen): C1 flat Sharpe ≥ 1.0 · C2 same sign both halves · C3 flat > long.
**FLAT-PAYER hits: NONE.** C1 was never met (max +0.94). C3 was never met (0/13).
C2 was met by only 6/13 (S05, S08, S09, S11, S12, S13 — of which only S05 and S13 with a
positive sign; the other four are consistently *negative* in both halves). The declared
confirmatory robustness (ETH mask / both-flat mask) was never triggered — there was
nothing to confirm.

Control (not selectable): EW PIT market — flat Sharpe +0.01 (ann −31.7%), long +0.42
(ann −2.1%), full +0.23. Going long→flat costs the *market* 0.41 Sharpe; it costs the
dollar-neutral books 0.65 on average — i.e. the books lose MORE from the regime than
outright beta does, while carrying |betaF| ≤ 0.18 everywhere. **F4 is refuted: the flat
deficit is not the franchise's own beta re-labelled.**

*Direction note for QA:* "direction of best TEST look" is read as the **highest signed**
TEST Sharpe, not the largest |TEST|. It only bites on S06 (A3_corr_btc60: "+" +0.904 vs
"−" −1.183) and on the long-low families S07/S08/S12, where the family harness published
a single row at the declared LONG-LOW orientation and that orientation is used here.

### Reproduction check (validates the reimplementation)
The three families that already ran on `alpha_lib` reproduce their published numbers to
2 decimals: S04 −0.58/+1.04 (family −0.575/+1.041), S05 +0.41/+1.17 (+0.415/+1.172),
S09 +0.21/+0.53 (+0.214/+0.530). S01 is close (−0.63/+0.91 vs −0.68/+0.95). The five
legacy-harness series come out systematically **lower** on TEST under canonical semantics
(S02 +0.19 vs +0.71; S03 +0.50 vs +0.87; S06 +0.70 vs +0.90; S07 +0.42 vs +0.86;
S08 +0.76 vs +1.15) — the strict shift-1 PIT universe plus the 60d-history gate shaves
0.2–0.4 Sharpe off dead alphas, an incidental confirmation of the Lab's
"loose universe flatters" lesson. Signs are unchanged; all were declared in PREREG §2.

---

## 2. Mechanism (why the deficit is universal) — `out_mechanism.txt`

- **D1 It is a gross-alpha loss, not a cost loss.** The gross (cost=0) flat-minus-long
  gap tracks the net gap almost exactly for all 12 reconstructable series
  (e.g. S09 gross −1.62 / net −1.76; S03 −1.54 / −1.47; S08 −0.89 / −0.88).
  **D2** turnover is essentially identical in the two states (largest cost differential
  ±1.3%/yr), so nothing is being churned away. The rankings simply stop predicting.
- **D4 The obvious explanation is REFUTED.** "In risk-off everything correlates and there
  is nothing left to rank" is false here: cross-sectional dispersion of member returns is
  *higher* on flat days (0.0553 vs 0.0497) and the single-factor co-movement share is
  *lower* (0.293 vs 0.311). There is MORE raw spread to harvest when BTC is below trend,
  and the books still lose. Idiosyncratic dispersion (ret−mkt) is likewise higher
  (0.0553 vs 0.0497).
- **D3 We are not looking at 13 independent things.** Mean pairwise corr +0.17, mean
  |corr| 0.25, participation ratio of the correlation eigenvalues = **5.5 effective
  series out of 13** (S07~S12 +0.94, S12~S08 +0.87, S07~S08 +0.84 — the vol/low-vol
  cluster is one signal wearing four hats). PC1 = 34% of variance and PC1 itself is
  flat −0.16 / long +0.70, i.e. **the deficit is essentially ONE common factor**: a
  shared "XS continuation book" that is paid in BTC-uptrend and not otherwise.
- **D5** momentum-tint alone does not explain it: corr to mom7 inside flat days is mixed
  (−0.05 … +0.53) and does not order the damage.

**Mechanism statement:** the inventory is 5-6 flavours of one thing — cross-sectional
*continuation of recent strength* (clv/nearhigh/upfrac/mom30/low-vol are all "rank coins
by how well-behaved they have recently been"). That factor is a levered bet on trend
persistence in the cross-section, which is the same economic exposure the franchise takes
in the time series. It therefore cannot be the franchise's diversifier by construction —
it is the franchise's own bet, run cross-sectionally.

---

## 2.5 Self-QA — three adversarial checks on the null (`qa_checks.py` → `out_qa.txt`)

A result this clean has to survive being attacked before it is written up as structural.

- **QA1 empty books.** No series has exact-zero pnl days that could fake a bucket Sharpe:
  11/12 reconstructable series have zero such days; S05 has 19 (18 of them on long days,
  which if anything works *against* S05's long-day number). Not an artifact.
- **QA2 PLACEBO (the important one).** The observed mean flat-minus-long Sharpe gap is
  −0.647. Rotating the mask circularly — same 26-episode structure, same 45.7% duty
  cycle, wrong dates — over 200 draws gives a null of mean +0.020, **sd 0.422**, so
  P(null ≤ observed) = **0.055**, z ≈ **−1.58**. Two readings, both must be carried:
  (i) the effect is on the right side of the null and roughly 5% one-tailed, so the
  screen's NULL verdict is safe (a genuine flat-payer would have had to beat a
  +0.42-sd null by a mile, and none got within 0.006 of even matching its own long-day
  Sharpe); (ii) the *big sd of the null is itself the finding* — a mask with the wrong
  dates routinely produces ±0.4 Sharpe of apparent regime effect, which is exactly how
  much "regime story" this dataset hands out for free. Anyone quoting "13/13, therefore
  structural" is over-reading; anyone quoting "therefore the seat is fillable" is
  over-reading much harder.
- **QA3 mask sanity.** Applying the same mask to the franchise's own daily pnl gives
  flat-day sum-pnl exactly +0.000 (Sharpe undefined, correct by construction) and
  long-day Sharpe +0.87 / full +0.64 over 2021+, i.e. the mask really is the #014
  decision rule and is aligned to the right day.

---

## 3. The one thing worth remembering: WHICH flat days do the damage (post-hoc, `out_episodes.txt`)

The frozen screen's verdict stands. But the per-year block forced an honest look, and the
flat bucket is **not homogeneous**. Of the 26 flat episodes in 2021+ (944 days, median
length 3 days), the damage is entirely in the SHORT ones:

| flat episode class (threshold 60d, POST-HOC) | n days | EW-13 composite Sharpe |
|---|---|---|
| SUSTAINED flat (2022 bear 381d; 2025-11→2026-08 289d; 2021 summer 80d) | 750 | **+0.67** |
| BRIEF flat (≈23 dip episodes, 1–47d) | 194 | **−4.41** |
| long days (franchise invested) | 1120 | +1.18 |

Stable across thresholds (30d: +0.51/−4.35; 90d: +0.73/−3.27). And **D6e explains it**:
on brief-flat days the market mean return is **+0.83%/day** (BTC +0.59%/day, 57% up-days)
versus −0.21%/day on sustained-flat days and +0.10%/day on long days. Brief flat episodes
are V-shaped whipsaw rebounds — the exact days the SMA200 rule is wrong. Every
continuation-ranking book gets run over on a V-bottom because the *losers* rebound
hardest. So the empty seat is doubly empty: on the franchise's worst days (the whipsaws
it is famous for), nothing in inventory hedges it; those days are where the entire
flat-day deficit lives.

**Discipline note, load-bearing:** this decomposition is post-hoc, the 60d threshold was
chosen after seeing the per-year numbers, and "sustained flat" is **3 episodes**
(+0.08, +1.30, −0.10 EW composite) — effectively n=1 for the positive claim
(2025-11→2026-08). It creates NO candidate and authorises nothing. It is written down as
a *hypothesis for a future pre-registered campaign*, not as a result.

Same caveat applies to the per-series split at 60d, reported for completeness only:
sustained-flat Sharpe exceeds long-days Sharpe in 5/13 (S02 +0.65, S04 +0.50, S07 +0.67,
S11 −0.66, **S13 +1.57 vs long +1.22**), while brief-flat is negative in 11/13.

---

## 4. Honest limits (why nothing here can be promoted)

1. **No OOS remains.** All 13 series were computed on this data before; 9 were *selected*
   by their family's |TEST| Sharpe, i.e. selected on the same second half this screen
   re-slices. No DSR is quoted as a gate for that reason (PREREG §6).
2. **The flat/long contrast is mostly a between-year contrast** (D6d): 2022 is 100% flat
   and 2026 is 97% flat, while 2021/2023/2024/2025 are 20-29% flat. The effective sample
   is ~6 regime episodes, **not** 944 independent days. Any conditional Sharpe here has
   far fewer degrees of freedom than its n suggests.
3. **Bucket Sharpes are not tradable Sharpes** (declared in PREREG §4): they are computed
   on non-contiguous day-sets and pay no regime-switch entry/exit cost.
4. **The mask is a proxy**: BTC-only, while the live book is BTC+ETH 50/50 (masks agree
   86.8% of days). It answers "when BTC is below trend", the intended economic question,
   not "when the book holds exactly zero".
5. **S13 keeps legacy semantics** (non-shift-1 ADV universe, zero-filled gap days, weekly
   hold) and is not strictly comparable to S01–S12.
6. `phase-lens` already ran 544 conditional looks over overlapping btc_state slices of
   several of these same series; nothing here is statistically independent of that work.

---

## 5. Verdict and what PM may do with it

**Campaign verdict: NULL / KILL of the direction.** "Fill the franchise's empty seat by
re-slicing signals we already computed" is closed. Kill-type 4
(redundant-with-franchise): nothing in inventory is a flat-day specialist (0/13 on both
C1 and C3), and the reason is structural rather than statistical — D3 shows the 13 series
are ~5 copies of one XS-continuation factor, which is the franchise's own bet run
cross-sectionally. The *strength* of the flat-day deficit is priced at P≈0.055 (QA2) and
should be quoted as a tilt, not a law; the *absence of a specialist* needs no p-value —
no series even matched its own long-day Sharpe.

Ceiling respected (PREREG §6): **no new candidate, no resurrection, no config change, no
sizing change, no Tier-2 work is authorised by this campaign.** Suggested registry edits,
for PM to adjudicate (I did not touch registry files):

- **ALPHA-INDEX** — append a line to the `A1_clv10_wk` (M1) row: *"empty-seat screen
  2026-08-30: NOT a flat-day specialist (flat +0.94 vs long +1.22, C1/C3 fail), but the
  only inventory series that stays clearly positive when the franchise is flat
  (+20.4%/yr on flat days). Diversifying in time, not orthogonal in state. Post-hoc:
  sustained-flat +1.57 / brief-flat −2.43 (n=3 episodes — forward-only)."*
- **ALPHA-INDEX** — new campaign row: `empty-seat-2026-08 | 13 looks | 0/13 FLAT-PAYER
  (C1 max +0.94, C3 0/13); flat<long 13/13 but placebo-priced at z −1.58 / P 0.055;
  deficit is GROSS not cost (D1); XS dispersion HIGHER when flat (D4 refutes "nothing
  to rank"); 13 series = 5.5 effective (D3); damage concentrated in BRIEF whipsaw dips
  (composite −4.41 vs sustained-flat +0.67, post-hoc) | ĐÓNG 2026-08-30`.
- **GRAVEYARD** — one row: `"Empty-seat fill from existing inventory (13-series screen)"
  | kill-type 4 | no screened series is a flat-day specialist (0/13 on C1 and C3); the
  inventory is ~5 copies of one XS-continuation factor = the franchise's own bet run
  cross-sectionally | revive only with a signal built on data the franchise cannot see
  (microstructure/on-chain), never by re-slicing price-derived XS books |
  research/empty-seat-2026-08/FINDINGS.md`.
- **FORWARD-MONITORS** — *at most* one suggested addition, at $0, and only if PM judges
  it worth the tracking cost: **M7 (proposed) — "whipsaw-day cost"**: at each future BRIEF
  flat episode (< 60 days below SMA200), record the EW-13 composite and the S13 pnl.
  Registration criterion: 3 further occurrences with the same sign before anything may be
  proposed. Rationale: it is the only forward-testable statement this campaign produced,
  and it happens to measure the franchise's own known weak point. I am **not** proposing
  a "sustained-flat specialist" monitor — n=1 does not deserve a line in the registry.

**Steering implication for AGENDA** (PM's call): the seat cannot be filled by another
price-derived cross-sectional ranker, because D3 shows the whole inventory is ~5 copies of
one continuation factor and D1/D4 show the failure is gross and not a dispersion problem.
A genuine flat-day payer must come from information the franchise cannot see — the HL
microstructure forward data (trades with addresses, L2), funding/OI derivatives on real HL
data, or on-chain — which is exactly where the Lab's open frontier already is.
