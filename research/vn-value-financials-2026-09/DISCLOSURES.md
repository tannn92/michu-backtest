# DISCLOSURES — `vn-value-financials-2026-09`

*Everything that deviates from, or was not visible in, the frozen `PREREG.md`*
*(sha256 `0c754c7b3a73e97c9bd32d9a3655f7d992f64c1f6a1581fa50293cafcf9623d8`).*

## 1. Pre-freeze looks (also listed in PREREG §14, repeated here so this file stands alone)

1. **The lead's headline numbers were known to me before the PREREG was written**:
   `vn-composite-bookdd-2026-09` §5 Arm B (TEST +27.45%/yr, ex-2020&21 −0.13%, crash-strip
   z +5.52, DSR 0.58 @n=20; fin-only leg TEST +36.18% / ex-2020&21 +3.65%; 3-name bank-only
   book TEST +45.27% / TRAIN +3.71%). This campaign builds a narrower object (financials-only
   pool, B/M alone, tercile), but the TEST half is **not out-of-sample in the strict sense** —
   I knew the sign I expected before freezing. This is the single largest honesty caveat.
2. **The pool-count table (PREREG §3b) was computed before the freeze.** Counts only, no
   signal→return number of any kind. It is what set `min_pool = 12` and the top-150 pool,
   and it is the only specification choice this campaign made with data in hand.
3. Panel/store shapes: 1,608 symbols × 5,636 sessions, 20.3% FILLED stock-days, VNINDEX
   2004-01-05 → 2026-09-04, FUESSVFL 2020-03-18 → 2026-08-28 (1,606 sessions), VNFINLEAD
   snapshot dates and member counts, bank/broker/insurer column names in the financials store.

## 2. Deviations from the frozen PREREG

**2a. `min_pool = 12`, not the brief's 20.** Declared *in* the PREREG (§0b-ii, §4b) and made on
the pool-count table before any return existed, so it is a frozen choice rather than a
deviation — recorded here because it is the choice a reader is most likely to challenge. With
`min_pool = 20` the frozen `>25% skipped ⇒ INCONCLUSIVE-POWER` rule fires immediately: TRAIN
keeps 3 of 27 quarters. The min-20 arm is reported in full in the grid.

**2b. Panel calendar clipped at 2026-08-28.** The price store was refreshed 2026-09-05 and
VNINDEX now runs to 2026-09-04 while every equity still ends 2026-08-28; `vn_store.build_panel`
takes the calendar from VNINDEX, so 2 index-only sessions were dropped (`vvf_data.build_panel`).
Declared in PREREG §3. Without it the panel would carry sessions on which no stock has a print.

**2c. `prov/TOI` and `ROE` are median-filled inside the pool for the residualisation.**
`prov_for_credit_risk / total_operating_income` exists only on the bank form. Left as NaN it
would drop every broker and insurer out of the rank-OLS residual, which would silently turn the
control into a bank-only test. They are filled with that date's in-pool median (the neutral
value), so the control reads "credit stress among banks, neutral elsewhere". The PREREG named
the control but not the fill rule; this is the implementation choice.

**2d. The 7i fill bracket uses mean gaps, not per-name-per-day fills.** `vn_sim.simulate` takes
scalar cost constants, so OPEN and ADVERSE are implemented as cost add-ons computed from the
book's **own** target names on its **own** fill days (mean of `high/close − 1`, `1 − low/close`,
`open/close − 1`). Declared as an approximation in PREREG §11 B-10 and §15. The benchmark BM-F
is re-run under the same bracket, so the SELECTION number is bracket-consistent.

**2e. `V3` sub-sector groups with < 4 members are merged into one `OTHER-FIN` group** and ranked
together — frozen in PREREG §5; recorded here because in practice the insurer group (1-3 names
in most quarters) is almost always the merged one, so V3 is in effect "banks ranked among banks,
everything else ranked together".

## 3. Code / run history

| # | what | why |
|---|---|---|
| 1 | `qa_smoke.py` — 13 mechanical checks (no signal→return number) run before the TEST | look-ahead scan, PIT clock on 400 sampled cells, leg/null construction, `is_fin` positivity, simulator friction identities on a synthetic panel |
| 2 | **Two crash-shakedown runs** of the full harness at `VVF_SEEDS=3`, written to a scratch directory, before the single TEST execution at `VVF_SEEDS=200` | the first crashed (a broadcast bug building the SOE dummy frame); the second completed. Both ran the **same frozen specification** — the only thing a shakedown can change is a bug, and both bugs fixed after them are listed below. The published `out_run.txt` is the 200-seed run. |
| 3 | bug fixed after shakedown #1: SOE dummy built with the wrong shape (`np.tile` missing) | crash, no number produced |
| 4 | bug fixed after shakedown #2: the two universe-change DSR trials were entered as an **annualised** excess divided by a different series' volatility instead of a non-annualised daily Sharpe, which inflated `var_across_trials` and drove `sr0` to +1.21 and every DSR to 0.000 | a real correctness bug in the multiplicity budget; fixed before the TEST run. Under the frozen bar it can only make the DSR **larger**, i.e. the fix works against the campaign's own KILL. |
| 5 | `SOE_FIN` in `vvf_data.py` was written (as a placeholder) before the PREREG froze the list; it was updated to the frozen list `{VCB, CTG, BID, AGR, MBB, LPB, SGB, BVH, BIC, BMI, VNR, MIG, PGI}` before any run | the placeholder never produced a number |
| 6 | `qa_smoke.py` path order: three lineage campaigns also ship a module named `harness`, so the campaign directory is inserted last (⇒ first on `sys.path`) | import collision, not a result |

**Seeds.** N1 uses `np.random.default_rng(seed)` for `seed in range(200)` — reproducible.

## 4. Known limitations that are NOT deviations

- The financial store holds the **latest restated** statements; no free VN source has a version
  history. A small survivorship-of-restatement remains in book value.
- `shares = paid_in_capital / 10,000` (VN par). Correct for ordinary equity, wrong for any name
  with a non-standard par or unconverted convertible; inherited from the grandparent campaign.
- Sector is read from `model_type`, which is the STATEMENT FORM, not an industry classification.
  A firm that changed reporting form mid-sample changes sector in this campaign. Measured
  consequence: the pool's bank/broker/insurer split moves smoothly, no jumps.
- VNFINLEAD snapshots: one `effective_date` in the source file is `2021-04` (month only) and is
  dropped as unparseable; the basket in force is then carried from the previous snapshot.
- `k_d ≥ 4` means the TRAIN book is 4-8 names. Nothing in this campaign can fix that; it is the
  Vietnamese financial sector before 2018.

## 5. POST-TEST ADDITION (downgrade-only) — `addendum_7k.py` → `out_addendum_7k.txt`

Run **after** the single TEST execution, and reported in FINDINGS §9. Three checks, none of
which can raise a verdict:

1. **Rule 7k, properly.** The frozen null N1 redraws `k_d` names every quarter and turns over
   **5.45×/yr** against the book's **2.43×/yr**, i.e. it pays ~1pp/yr of imaginary friction —
   the exact error that let `vn-pead` print BAR-A 4/4 on a dead book. A **sticky** null with a
   retention rate calibrated on a declared grid to match the book's realised turnover
   (ρ* = 0.7 → 2.46×/yr) moves the TRAIN z from **+0.05 to −0.12** (still inside the dead zone)
   and the TEST z from **+4.68 to +5.03**. **No bar changes.** The frozen N1 remains the
   scoring null; N1b is reported alongside it.
2. **Minimum detectable effect.** TRAIN MDE at z = 2 is **+7.62%/yr** (frozen null) or
   **+8.05%/yr** (sticky), against an observed TRAIN selection of −0.04%/yr. This is the number
   that turns "TRAIN says no" into "TRAIN cannot see", and it is stated in the headline.
3. **TEST-half split**, to test whether the TEST result is itself one episode.

Adding these after seeing the TEST is a real degree of freedom and is declared as such. Two
mitigations: (a) all three were implied by numbers the frozen run already printed (the turnover
line is a frozen §11 B-11 item, the null sd is in §2 of `out_run.txt`); (b) each moves the
verdict in the killing direction or leaves it unchanged — the campaign's verdict was already
KILL before any of them ran.

## 6. The one ambiguity in the frozen verdict table (FINDINGS §10.1)

PREREG §9's verdict table has no explicit row for "BAR-A 3/4 whose sole failure is **A1**",
which is the case that occurred. The harness took the catch-all `else → KILL`. The literal
alternative reading — row 5, "TRAIN-INCONCLUSIVE with TEST positive ⇒ **capped at
FORWARD-ONLY**" — is a ceiling, not a floor, so it does not raise the outcome. This is flagged
rather than exploited: the recommendation to the PM is KILL for the BOOK (BAR-B 1/4 is not
ambiguous) and FORWARD-ONLY for the SIGNAL.

## 7. Reporting corrections to `out_run.txt`

- Section 3 prints *"VNFINLEAD snapshots used: 15 (14 with an unparseable effective_date
  dropped)"*. The 14 is a count of **rows**, not dates: the source file has 16 VNFINLEAD review
  dates and exactly **one** of them (`2021-04`, a 14-member basket) has a month-only
  `effective_date` and is dropped, so **15 of 16 review dates** are used and the 2021-02 basket
  is carried until 2021-08. Cosmetic; no number depends on it.
