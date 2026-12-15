# FINDINGS — campaign `vn-etf-overlay-2026-09` (franchise #014 → VN spot ETF)

*Alpha Researcher (opus5), 2026-09-02. PREREG frozen before any hypothesis computation:*
*`PREREG.md`, sha256 `0e60d6bd382f3f508edbdde5e5929b58c1d3768c79531daa677a062d0e4285e9`.*
*TEST run (single execution): `out_run.txt` + `results.csv` + `current_state.csv` + `tracking.csv`.*
*Post-TEST diagnostics (downgrade-only): `g2_extra.py` → `out_g2_extra.txt`.*
*Stage: **Tier-1 / STAGE 1**. Nothing here is engine-validated. michu has **no VN venue**;*
*this authorises no config, no capital, no live change. It is information for the owner's*
*personal, manual brokerage account only.*

---

## 1. HEADLINE

**PRIMARY LOOK — E1VFVN30 (DCVFM VN30 ETF), SMA200 long/flat, signal on the ETF's own close,
decide t → fill t+1, T+2 sell constraint on, VN spot cost RT 0.50%.
Window 2016-11-14 → 2026-08-28, n = 2,431 (9.65 yr).**

| | **SMA200 overlay** | buy & hold E1VFVN30 |
|---|---|---|
| Sharpe | **0.753** | 0.709 |
| ann return | **+10.81%** | **+13.71%** |
| maxDD | **−38.03%** | −47.67% |
| ann vol | 15.16% | 21.35% |
| Sharpe halves | 0.969 / 0.490 | 0.924 / 0.471 |
| **maxDD halves** | **−38.03% / −18.68%** | −47.67% / −42.29% |
| cumulative 9.65 yr | **+169.2%** | **+245.3%** |
| 10 tr VND becomes | 26.9 tr | 34.5 tr |
| switches | 63 (6.53/yr) | 1 |
| time in market | 65.3% | 100% |
| cost paid | 1.63%/yr | one-off 0.20% |

**FROZEN PASS RULE (PREREG §6):**
- **T1** — maxDD less negative in BOTH halves: −38.03 > −47.67 ✓ and −18.68 > −42.29 ✓ → **TRUE**
- **T2** — Sharpe ≥ hold − 0.10: 0.753 ≥ 0.609 → **TRUE**
- sample gate: 9.65 yr (≥6) ✓, 63 switches (≥15) ✓, 3 hold-drawdowns ≥15% (≥2) ✓ → not INCONCLUSIVE

# ✅ VERDICT (PRIMARY): **TRANSFERS**

**But read the next line before doing anything with that word.** The claim that transfers is
**#014's claim and only #014's claim: drawdown reduction.** It costs **2.90 percentage points of
annual return** — 245% → 169% cumulative, i.e. **7.6 tr VND less per 10 tr invested over the last
9.65 years** — to cut maxDD by 9.6pp and volatility by 6.2pp. The Sharpe "improvement" of +0.044
is **inside the noise** (§3, E2: merely changing the execution lag by a few days moves Sharpe over
the range 0.64–0.80). Anyone who reads "TRANSFERS" as "this beats holding" has read it wrong.

---

## 2. WHERE THE DRAWDOWN REDUCTION ACTUALLY COMES FROM (the most important table)

Episodes defined by the **hold benchmark** (peak → trough ≥ 15% → recovery), `out_g2_extra.txt` E1:

| peak | trough | recovered | length | hold DD | overlay over the same window | **saved** |
|---|---|---|---|---|---|---|
| 2018-04-09 | 2020-03-30 | 2021-01-11 | 23.7 mo | **−47.67%** | −32.94% | **+14.7 pp** |
| 2021-11-26 | 2022-11-11 | 2025-07-08 | 11.5 mo | **−42.29%** | −10.40% | **+31.9 pp** |
| 2026-01-13 | 2026-03-23 | (not yet) | 2.3 mo | **−15.91%** | −15.87% | **+0.04 pp** |

Overlay ahead in **3/3** episodes — but the amount saved is entirely a function of **how slow the
bear is**. On the 12- and 24-month grinds it saved 15–32 pp. On the **2.3-month crash of early 2026
it saved nothing at all (0.04 pp)** — a 200-day average cannot turn inside a 2-month move. This is
the mechanism working exactly as advertised (TSMOM), and it is the honest boundary of the claim:
**it is insurance against slow bear markets, not against crashes.**

Only **two** of the three episodes are slow bears. That is the effective sample size behind the
headline. 9.65 years of VN history is **n≈2**, not n=2,431.

## 3. BATTERY (PREREG §8 + post-TEST diagnostics; downgrade-only)

| Test | Result | Read |
|---|---|---|
| **B1** halves | Sharpe 0.969/0.490, maxDD −38.03/−18.68 vs hold −47.67/−42.29 | T1 holds in both halves; H2 does the heavy lifting (2022) |
| **B2** crash-strip, **matched control** | drop top-20 pnl days from EACH book: overlay 0.753→0.199, hold 0.709→0.210; top-20 = **76.1%** of overlay pnl vs **72.5%** of hold pnl | **not an overlay-specific tail.** Equity index returns are tail-carried by construction; the overlay's concentration is barely above its own benchmark's. Flag cleared by the control (same logic as `vn30f-suite` B2b) |
| **B3** cost ×2 (RT 1.00%) | Sharpe 0.753 → **0.644**, hold 0.708; **T1 ✓ T2 ✓** | survives |
| **B4** delay +1 day (shift 3) | Sharpe **0.642**, maxDD −42.73%; T1 ✓ T2 ✓ | survives, but see E2 |
| **B5** per-year | overlay beats hold on **return 3/11 years**, on **annual maxDD 4/11**; worst year overlay **2026 −14.79%**, hold **2022 −32.91%** | it loses small, often; it wins big, rarely — the trend-following signature |
| **B6** turnover | 63 switches (6.53/yr), time-in-market 65.3%, cost **1.63%/yr**, **7 sells postponed by T+2** | T+2 constraint costs 0.016 Sharpe / 2.3 pp maxDD vs an unconstrained run — modelled, not ignored |
| **B7** GROSS (zero cost) | overlay 0.863 / −33.85% vs hold 0.710 / −47.67%; GROSS T1 ✓ T2 ✓ | the effect **exists before costs** → if it ever dies it will die of costs, not of being fake |
| **E4** cost bracket | BEST (RT 0.36%) 0.784 · MEDIAN (0.50%) 0.753 · WORST (0.90%) 0.665 · ×2 (1.00%) 0.644 — **T1 ✓ T2 ✓ at every level**. Break-even: T2 still passes at RT **0.80%**, fails at RT **1.40%** | **NOT a cost story.** Break-even is ~2–3× the realistic VN spot cost. This is the objection `vn30f-suite` raised against the cash version ("T+2.5 and 0.4% fees") and it does **not** bind |
| **E2** no-look-ahead probe | cheat shift(0) gross Sharpe **1.615** vs BASE gross 0.863 → **no leak**. But shift(1) 0.763 · shift(2) **0.753** · shift(3) 0.642 · shift(5) 0.688 · shift(10) **0.799** | **the honest limit of the Sharpe claim.** Delaying execution by two weeks *improves* Sharpe. The lag-induced spread (0.64–0.80) is **17× the +0.044 Sharpe edge**. T2 passing is therefore *not* evidence of a Sharpe improvement — it is evidence of "not degraded", which is all T2 was ever written to test. The **DD** claim is the robust one |
| **E5** 2026 forensics | overlay **−14.79%** vs hold −1.16% YTD; **8 switches in 8 months** (vs 6.5/yr baseline), ~2.0% of cost burned; state flipped 2026-01-05 L → 03-24 F → 04-03 L → 04-07 F → 04-10 L → 07-17 F → 07-20 L → 07-22 F → 08-26 L. The **index-signal** version is equally bad (−15.00%, 10 switches) | **the market is in the overlay's worst regime right now.** Not an ETF-noise artifact — VN30 itself is oscillating around its own SMA200 |

**Trade-level structure** (`out_g2_extra.txt` context): 64 stints, **median LONG stint = 4 bars**,
mean 50 bars, max 384 bars. **35 of 64 stints are ≤ 5 bars = pure whipsaw.** Median LONG-stint
gross return **−0.70%**; only **38%** of LONG stints clear the 0.5% round trip. Mean +4.75%,
best +82.5%. **Most trades lose money; a handful of long trends pay for everything.** A manual
trader who is not prepared to take ~6 losing round trips per year in a row will abandon this
before the one trend that pays arrives.

## 4. DATA-FACT: the ETF is NOT the index (this was the open question)

**E1VFVN30 vs VN30 index, 2,631 common days:**

| horizon (non-overlapping, trading-day grid) | corr | tracking error, ann |
|---|---|---|
| 1 bar (daily) | **0.792** | **13.18%** |
| 5 bars (~week) | 0.950 | 6.37% |
| 21 bars (~month) | 0.984 | 3.90% |
| 63 bars (~quarter) | 0.994 | 2.21% |
| 126 bars (~6 months) | **0.999** | **1.35%** |

A **13%/yr daily tracking error** on an index ETF looks alarming until it is decomposed:
- residual (r_ETF − r_index) **AR(1) = −0.44** → strongly mean-reverting, i.e. microstructure
  noise, not persistent tracking failure;
- the ETF's close is **unchanged from the previous close on 7.45% of days** vs **0.11%** for the
  index → **the ETF close is a last-matched print, not NAV**;
- ETF ann vol **20.96%** vs index **19.72%** → **+1.24 pp of purely non-informative excess vol**;
- worst years are the illiquid early ones (2016 corr 0.55 with **35.9%** unchanged closes;
  2026 corr 0.86).

**Consequences, stated plainly:**
1. **The backtest is honest about this** — it earns the ETF's own traded prices, which is exactly
   what a buyer gets. The noise depresses *both* books' Sharpe; it is not a hidden cost, and it
   biases the result **conservatively**.
2. **The signal is contaminated.** The ETF-price signal fires on ~1.2 pp/yr of pure noise. That is
   precisely why the **index-signal version (L3) is better on every axis** (§5).
3. **The overlay's real holding horizon is months**, and at that horizon the ETF tracks its index
   to within 1.4–3.9%/yr. So the ETF is a fine *vehicle*; it is a poor *signal source*.

**Price-ratio drift = +0.978%/yr** (fitted; +1.15%/yr end-to-end; ratio 15.97 → 17.99 over 10.6 yr).
The ETF **gains ~1%/yr on the VN30 price index**. Since the ETF charges ~0.65%/yr of management fee,
this implies a **gross dividend contribution of ~1.6%/yr living inside the ETF series** — i.e.
**VCI's ETF series is distribution-adjusted / total-return-like, while VN30 is a price index.**
Cross-check **D3**: 85 days with (r_ETF − r_index) < −1.5% vs **70 days > +1.5%** — roughly
symmetric, so there is **no one-sided annual distribution drop** in the series. Both tests agree:
**adjusted.** (This also empirically confirms the caveat `opus5-sweep/vn-factors` flagged as an
assumption: the VN price indices understate a real holder by ~1–2%/yr.)

## 5. SECONDARY LOOKS — every one of them, including the ones that hurt

**L3 — index signal, ETF execution (VN30 SMA200 → buy E1VFVN30):** Sharpe **0.812**, ann +11.51%,
maxDD **−36.65%**, **55 switches** (vs 63), T1 ✓ T2 ✓ — **better than the primary on every axis.**
Signals disagree on only 55/2,432 warm days (2.26%), and the disagreements where the ETF says LONG
while the index says FLAT are the noisy ones. *Per PREREG §9-2 this is reported, NOT swapped into
the primary.* It is nonetheless the version a person should actually use, and the reason is
mechanical (§4), not fitted.

**Secondary ETFs (INCONCLUSIVE-BY-CONSTRUCTION — all list 2020+, one cycle):**

| look | ETF | tier | yr | Sharpe ov / hold | ann ov / hold | maxDD ov / hold | T1 | T2 |
|---|---|---|---|---|---|---|---|---|
| L4 | **FUEVFVND** (Diamond) | A | 5.4 | 0.641 / 0.569 | 10.08 / 11.28 | **−25.5 / −40.8** | ✓ | ✓ |
| L6 | **FUESSVFL** (FIN LEAD) | B | 5.6 | 0.751 / 0.624 | 15.31 / 14.81 | **−20.7 / −53.2** | ✓ | ✓ |
| L5 | FUEVN100 | B | 5.3 | 0.586 / 0.466 | 8.62 / 8.13 | **−17.6 / −45.6** | ✗ | ✓ |
| L7 | FUESSV30 | C | 5.2 | 0.351 / 0.337 | 5.28 / 5.62 | −27.1 / −47.8 | ✗ | ✓ |
| L8 | FUEMAV30 | C | 4.9 | 0.258 / 0.447 | 2.74 / 7.50 | −23.0 / −41.9 | ✗ | ✗ |
| L9 | FUESSV50 | C | 8.0 | 0.363 / 0.499 | 5.14 / 10.67 | −29.6 / −53.5 | ✓ | ✗ |
| L10 | FUEDCMID | C | 3.1 | 0.028 / 0.417 | −1.82 / 7.70 | −31.3 / −30.1 | ✗ | ✗ |
| L11 | FUEKIV30 | C | 3.7 | 0.180 / 0.863 | 1.61 / 19.80 | −27.8 / −17.8 | ✗ | ✗ |
| L12 | FUEIP100 | C | 3.6 | 0.204 / 0.416 | 0.16 / 8.98 | −39.2 / −33.2 | ✗ | ✗ |

Sign agreement: T1 3/9, T2 4/9, **both 2/9** — which looks damning until it is split by tier.
Among the **investable** ETFs (tier A/B, median turnover ≥ 0.5 tỷ VND/day): **T2 3/3, both 2/3**,
and FUEVN100's T1 fails only on a knife-edge (H2 overlay −17.6% vs hold −16.5%) while its
**full-sample DD is −17.6% vs −45.6%**. Among the **tier-C** ETFs (0.008–0.39 tỷ VND/day):
**0/6 pass both.** Those six are not index trackers in any meaningful sense — their index corr is
0.33–0.85 with 20–43%/yr tracking error (`tracking.csv`); their price series is dominated by their
own illiquidity, and FUEIP100 has **20.8% of days with high == low**. They were pre-declared
NOT INVESTABLE and the numbers agree. **Reporting them as 9 failed transfers would be dishonest
arithmetic; reporting only the 3 liquid ones would be cherry-picking. Both counts are above.**

**Index references (untradeable, L13-L15):**

| index | window | yr | Sharpe ov / hold | maxDD ov / hold | T1 | T2 |
|---|---|---|---|---|---|---|
| VNINDEX | 2004-10 → 2026-08 | **21.6** | 0.428 / 0.404 | **−61.9 / −79.9** | ✓ | ✓ |
| VN30 | 2012-11 → 2026-08 | 13.6 | 0.594 / **0.662** | −39.8 / −48.1 | **✗** | ✓ |
| VN100 | 2023-04 → 2026-08 | 3.4 | 0.546 / **1.047** | −19.6 / −18.1 | ✗ | ✗ |

**⚠️ The VN30 index counterexample is the strongest disconfirming evidence in this campaign and
must not be buried.** Over the *longest available VN30 sample* (2012-11 →) the overlay **fails T1**:
in H1 (2012-2019) its maxDD was **−34.96%, WORSE than hold's −28.78%**, because 2013-2016 was a
choppy sideways market that whipsawed the filter (2015 −9.65% vs hold −1.01%, 2019 −10.28% vs
+2.82%). Restricted to the ETF's own window (2016-11 →) the same VN30 index overlay **passes**
(0.696 vs 0.674, −39.84 vs −48.14). **So the PRIMARY's PASS is partly a window property: had
E1VFVN30's VCI history started in 2012 instead of 2016, this campaign would very plausibly have
returned DOES-NOT-TRANSFER on T1.** The 21.6-year VNINDEX reference passes, which pulls the other
way. Net: the transfer is **real but fragile to the sample window**, which is the expected
consequence of n≈2 bear episodes.

**Declared sensitivity grid (L16-L20, reported in full, NOT selected from):**

| look | variant | Sharpe | ann | maxDD | switches | T1 | T2 |
|---|---|---|---|---|---|---|---|
| L1 | **SMA200 (PRIMARY)** | 0.753 | 10.81 | −38.03 | 63 | ✓ | ✓ |
| L16 | SMA100 | 0.690 | 9.60 | −37.54 | 111 | ✓ | ✓ |
| L17 | SMA150 | 0.718 | 10.05 | −44.92 | 77 | ✓ | ✓ |
| L18 | SMA250 | 0.738 | 11.12 | −39.90 | 49 | ✓ | ✓ |
| L19 | SMA200 band ±2% | 0.766 | 10.90 | −32.21 | 22 | ✓ | ✓ |
| L20 | SMA200 band ±5% | 0.785 | 11.75 | −33.50 | 12 | ✓ | ✓ |

T1 and T2 hold across **all six**, so this is not a single-parameter artifact. The monotone
improvement with fewer switches (band ±5%: 12 switches, best Sharpe, DD −33.5%) is the same message
as E2 and E5: **the daily-crossing implementation is the weak part, not the regime read.**

## 6. CURRENT STATE — as of the last trading bar **2026-08-28 (Fri)**

| symbol | close | SMA200 | dist | state | since | bars | flips next bar if close crosses |
|---|---|---|---|---|---|---|---|
| **E1VFVN30** | 35,670 | 34,851 | **+2.35%** | **LONG** | 2026-08-24 | 5 | **34,865** (−2.26%) |
| FUEVFVND | 34,980 | 36,828 | −5.02% | **FLAT** | 2026-03-12 | 119 | 36,827 (+5.28%) |
| FUEVN100 | 26,150 | 26,021 | +0.50% | **LONG** | 2026-08-28 | 1 | 26,023 (−0.49%) |
| FUESSVFL | 29,600 | 29,630 | −0.10% | **FLAT** | 2026-03-12 | 119 | 29,633 (+0.11%) |
| FUESSV30 | 25,080 | 24,725 | +1.44% | LONG | 2026-08-26 | 3 | — |
| FUEMAV30 | 24,470 | 23,910 | +2.34% | LONG | 2026-08-24 | 5 | — |
| FUESSV50 | 29,300 | 29,393 | −0.32% | FLAT | 2026-08-13 | 12 | — |
| FUEDCMID | 12,360 | 13,993 | −11.67% | FLAT | 2026-04-23 | 89 | — |
| FUEKIV30 | 13,630 | 13,318 | +2.34% | LONG | 2026-08-25 | 4 | — |
| FUEIP100 | 12,570 | 12,942 | −2.88% | FLAT | 2026-08-25 | 2 | — |
| **VN30** | 1,982.96 | 1,955.66 | +1.40% | **LONG** | 2026-08-26 | 3 | **1,956.4** (−1.34%) |
| **VNINDEX** | 1,832.12 | 1,781.83 | +2.82% | **LONG** | 2026-08-24 | 5 | 1,782.8 (−2.69%) |
| VN100 | 1,891.44 | 1,865.96 | +1.37% | LONG | 2026-08-26 | 3 | 1,866.7 (−1.31%) |

**Read this state with §3-E5 in front of you:** every LONG here is **1–5 bars old**, after **eight
state flips in eight months**. This is the middle of the worst regime for the rule, not a clean
trend entry. The two Diamond/FIN-LEAD ETFs have been FLAT since 2026-03-12 and are 5%/0.1% below
their averages.

## 7. WHAT I AM NOT CLAIMING

1. **Not "beats buy-and-hold".** It lost 2.90 pp/yr and 76 pp of cumulative return over 9.65 years.
2. **Not a Sharpe improvement.** +0.044 is inside a ±0.15 lag-noise band (E2).
3. **Not crash protection.** 2026's 2.3-month crash: 0.04 pp saved.
4. **Not engine-validated.** No Tier-2. `run_from_config` has no VN instrument. No michu implication.
5. **Not window-robust.** The 13.6-yr VN30 index version fails T1 (§5). n≈2 slow bears.
6. **Not a claim about tier-C ETFs**, which are not investable at 0.008–0.39 tỷ VND/day.
7. **Not fresh to today.** Last bar 2026-08-28; 2026-08-31 and 09-01 are absent from VCI and I
   **cannot** determine from the data whether that is the 2/9 National-Day holiday block or vendor
   lag. Anyone acting on §6 must re-check the last two sessions first.

## 8. DISCLOSURES

1. **Pre-freeze looking** = data QC only, enumerated in PREREG §11. No SMA, signal, position, P&L or
   ETF/index ratio was computed before the freeze.
2. **Index data source is a fallback.** VCI's rate limiter returned **HTTP 418 for every index
   symbol** for the whole session (a parallel agent was refreshing `data_store/stock_vn` against the
   same endpoint). VN30/VNINDEX/VN100/VNMIDCAP were therefore read **read-only** from
   `data_store/stock_vn/` — same vendor, same endpoint, stored ×0.001. Declared in PREREG §4 as the
   fallback before the run. Cross-check: E1VFVN30 scratch vs `data_store` is **bit-identical up to a
   constant ×1000 scale on all 2,631 common bars**. All ten ETFs came from this campaign's own fetch.
3. **`t2_constraint` was an unused parameter** in `run_book` at TEST time — the T+2 rule was applied
   unconditionally, which *is* the frozen behaviour. It was wired to the flag after the run purely to
   measure the constraint's cost. **Proof it is a no-op: re-running `harness.py` after the edit
   reproduces `out_run.txt` bit-identically** (`diff` clean apart from the SOURCES line). Constraint
   OFF would have given Sharpe 0.7693 / maxDD −35.71% (vs the frozen 0.7534 / −38.03%).
4. **Look budget:** 24 signed looks declared in PREREG §7, verdict taken from look #1 only against a
   bar frozen in advance. DSR is not claimed and is not the operative gate for a transfer test.
5. **⚠️ ONE POST-HOC LOOK, DISCLOSED AND EXCLUDED FROM THE VERDICT.** After seeing that 35/64 stints
   are ≤5 bars, I ran a **month-end-only** variant (check the rule once, on the last trading day of
   each month; execute on the first session of the next month). It gives **Sharpe 0.898 vs hold
   0.713, ann +13.63% (vs hold 13.71%), maxDD −23.32% vs −47.67%, 14 switches in 9.65 years, T1 ✓
   T2 ✓** — i.e. it keeps essentially the whole hold return while halving the drawdown. Verified
   free of look-ahead (month-end signal forward-filled, executed on the next session).
   **This is not in the frozen look list and the verdict does not use it.** It is reported because
   (a) hiding it would be worse, (b) it is the *standard* formulation in the source literature
   (Faber 2007 TAA rebalances monthly, not daily), so it is not an arbitrary parameter, and (c) its
   mechanism is the one this campaign independently identified — monthly sampling deletes exactly
   the ≤5-bar whipsaws that E2/E5/L19-L20 all point at. **It needs its own frozen pre-registration
   across multiple markets before anyone should believe the 0.898.** Treat it as the next campaign,
   not as a result.
6. **Multiplicity honesty on the secondaries:** 9 secondary ETFs were run and reported in full;
   the tier split used to interpret them (§5) was **frozen in PREREG §5 before the run**, by a
   measured turnover rule, not chosen after seeing which ones passed.
7. `.gitignore` gained one line for `research/vn-etf-overlay-2026-09/scratch/`. Nothing was written
   to `data_store/`. No config, no `hlbot/` file, no commit.

## 9. PROPOSED REGISTRY / GRAVEYARD LINES (PM to adjudicate)

- **`trend-overlay #014`** — append: **transfers to a VN spot index ETF (E1VFVN30) at real VN spot
  cost, 5th market / 1st retail-spot vehicle.** DD −47.67% → −38.03%, Sharpe 0.709 → 0.753, T1/T2
  both true, and it survives cost ×2, delay +1, and a matched crash-strip. **Attach the two
  qualifiers:** (i) the *return* cost is −2.90 pp/yr; (ii) the 13.6-yr VN30 **index** version fails
  T1 on 2012-2016 chop, so the transfer is window-fragile.
- **New DATA.md fact:** VCI's VN ETF daily series are **distribution-adjusted** (E1VFVN30/VN30 price
  ratio drifts **+0.98%/yr**, and the ±1.5% residual-day count is symmetric 85/70), and VCI serves a
  **fake flat pre-listing pad** (volume 0, e.g. FUESSV50 199 bars at 10,000 VND) — filter `volume > 0`.
- **New DATA.md fact:** **E1VFVN30's daily close is a last-matched print, not NAV** — daily corr with
  VN30 only **0.792** / TE **13.2%/yr**, residual AR(1) **−0.44**, close unchanged on 7.45% of days,
  +1.24 pp of non-informative excess vol. Tracking is fine at the horizon that matters
  (**1.35%/yr at 6 months**). **Any VN ETF signal should be computed on the index, not the ETF.**
- **New AGENDA candidate (needs its own PREREG):** *monthly-sampled* trend overlay, cross-market
  (BTC/ETH/SPY/QQQ/VNINDEX/VN30F1M/E1VFVN30). Trigger: §8-5.
- **No graveyard entry** — nothing died.

---

## 10. CHO NGƯỜI GIAO DỊCH TAY (tiếng Việt — phần dành cho chủ tài khoản)

**Kết luận một câu:** luật SMA200 (giá đóng cửa > trung bình 200 phiên thì giữ, ngược lại bán ra
ngồi tiền mặt) **có chuyển giao được sang ETF chỉ số VN mua spot**, kể cả sau khi trừ phí thật
0,5%/vòng và thuế bán 0,1% — **nhưng nó KHÔNG làm bạn giàu hơn mua-và-giữ. Nó làm bạn ít đau hơn.**

**Cái được và cái mất, số thật 9,65 năm trên E1VFVN30:**
- Được: mức sụt tối đa **−47,7% → −38,0%**, biến động 21,4% → 15,2%/năm, và **năm 2022 chỉ −9,1%
  thay vì −32,9%**.
- Mất: lợi nhuận **13,71%/năm → 10,81%/năm**. Cụ thể: **10 triệu thành 34,5 triệu nếu cứ ôm, chỉ
  còn 26,9 triệu nếu chạy luật.** Đó là **phí bảo hiểm**, không phải lỗi.
- Sự thật khó nghe: **35/64 lần vào-ra là whipsaw ≤5 phiên**, chỉ **38% lần mua** lãi đủ bù phí
  vòng. Bạn sẽ thua vặt liên tục và chỉ kiếm được ở 2-3 con sóng lớn mỗi thập kỷ.

**Nếu vẫn muốn làm, đây là luật cụ thể (đúng cái đã backtest):**
1. **Tín hiệu đọc trên CHỈ SỐ VN30, không đọc trên giá ETF.** Lý do có số: giá đóng cửa ETF là giá
   khớp lệnh cuối, không phải NAV — nó lệch chỉ số 13,2%/năm ở khung ngày (tương quan chỉ 0,79) và
   7,45% số phiên không đổi giá. Bản dùng tín hiệu VN30 tốt hơn mọi mặt: Sharpe 0,812 vs 0,753,
   sụt −36,7% vs −38,0%, **ít hơn 8 lần đảo lệnh**.
2. **Mua/bán ETF E1VFVN30** (thanh khoản 13,4 tỷ/phiên) hoặc **FUEVFVND** (9,2 tỷ/phiên). **Tuyệt
   đối tránh 6 mã tier-C** (FUESSV30, FUEMAV30, FUESSV50, FUEDCMID, FUEKIV30, FUEIP100): thanh
   khoản 0,008–0,39 tỷ/phiên, FUEIP100 có 20,8% số phiên giá không nhúc nhích — 0/6 mã này qua bài
   test, và lý do là chúng không bám chỉ số chứ không phải luật sai.
3. **Kiểm tra sau giờ đóng cửa**, đặt lệnh **ATC phiên hôm sau** (đúng độ trễ đã mô phỏng). Không
   cần vội: kéo dài độ trễ 2 tuần vẫn cho kết quả tương đương (Sharpe 0,799) — **đây không phải
   luật cần nhanh tay.**
4. **Nhớ T+2:** mua hôm nay thì sớm nhất phiên T+2 mới bán được. Đã mô phỏng (7 lần bị chặn/63 lần
   đảo, tốn 0,016 Sharpe). Nếu tín hiệu lật ngay sau khi vừa mua thì **cứ chờ đủ T+2 rồi bán**,
   đừng chế biến gì thêm.
5. **Chỉ dùng cho phần tiền chỉ số (ETF), không dùng để canh cổ phiếu riêng lẻ.** Nghiên cứu cũ của
   lab (`opus5-sweep/vn-factors`) đã giết momentum/reversal/low-vol trên cổ phiếu VN.

**Khi nào KIỂM TRA:** một lần mỗi phiên, sau 14:45, chỉ cần 1 con số: VN30 đóng cửa so với trung
bình 200 phiên. Hôm nay (bar cuối **2026-08-28**): VN30 **1.982,96** vs SMA200 **1.955,66** →
**+1,40%, trạng thái LONG**, mới lật LONG từ **2026-08-26** (3 phiên). Sẽ lật lại FLAT nếu phiên kế
đóng cửa dưới **~1.956,4** (giảm ~1,34%).

**⚠️ Cảnh báo về thời điểm hiện tại:** 2026 đang là **năm tệ nhất của luật này** — 8 lần đảo lệnh
trong 8 tháng, luật **−14,8%** trong khi cứ ôm chỉ **−1,2%**. Trạng thái LONG hiện tại mới 3-5
phiên tuổi. Bắt đầu chạy luật ngay bây giờ là bắt đầu **đúng giữa vùng răng cưa**, không phải đầu
một con sóng. Nếu bắt đầu, hãy bắt đầu với ý thức đó.

**⚠️ Hai chỗ tôi không chắc, để chủ tài khoản tự kiểm:**
- **Dữ liệu dừng ở 2026-08-28.** Hai phiên 31/8 và 1/9 không có trong VCI. Tôi **không phân biệt
  được** đó là nghỉ lễ 2/9 hay nhà cung cấp trễ. **Phải mở bảng giá kiểm tra 2 phiên gần nhất
  trước khi dùng bất kỳ con số nào ở trên.**
- **Phí thật của bạn.** Tôi giả định hoa hồng 0,15%/chiều. Nếu môi giới của bạn lấy 0,25% thì
  Sharpe còn 0,665 (vẫn qua bài test). Luật chỉ thực sự hỏng khi tổng phí vòng vượt **~1,4%** —
  xa mức thực tế, nên **phí không phải là thứ giết luật này.**

**Một hướng đáng theo dõi nhưng CHƯA được kiểm chứng đúng quy trình:** biến thể **chỉ kiểm tra cuối
tháng** (xem 1 lần vào phiên cuối tháng, khớp phiên đầu tháng sau) cho **Sharpe 0,898, lợi nhuận
13,63%/năm ≈ bằng mua-và-giữ, sụt tối đa chỉ −23,3%, 14 lần đảo lệnh trong 9,65 năm**. Nghe hấp dẫn
đúng như nó nghe — và **chính vì thế tôi không được phép khuyên dùng nó**: nó không nằm trong danh
sách đóng băng trước khi chạy, tôi tìm ra nó *sau khi* đã thấy kết quả. Nó cần một campaign riêng,
đăng ký trước, chạy trên nhiều thị trường. Ghi lại ở đây để không ai giấu nó, chứ **chưa phải là
khuyến nghị.**
