# FINDINGS — campaign `vn30f-suite-2026-08` (VN30F1M index futures)

*Alpha Researcher (opus5), 2026-08-30. PREREG frozen before any hypothesis computation:*
*`PREREG.txt`, sha256 `3f1b04d7af2202bf26604289051f5b843b03643e014ae3ae12e23e58c7739116`.*
*TEST run: `out_run.txt` + `results.csv`. G2 battery (single G1 survivor): `out_g2.txt`.*
*Stage language: this is **Tier-1 / STAGE 1** on a market where michu has **no execution**.*
*Nothing here is engine-validated, nothing is a live change. Campaign ceiling = PROMISING.*

---

## 0. DATA COVERAGE REPORT (asked for first)

| Store | TF | Files | Rows | Range | QC |
|---|---|---|---|---|---|
| `data_store/vn_futures/VN30F1M` | **1d** | 108 | **2,207** | **2017-08-10 → 2026-07-03** | dup_ts 0, NaN 0, OHLC violations 0, zero-vol days 0 |
| `data_store/vn_futures/VN30F1M` | 1h | 35 | 3,490 | 2023-09-11 → 2026-07-03 | clean |
| `data_store/vn_futures/VN30F1M` | 15m | 35 | 12,603 | 2023-09-11 → 2026-07-03 | clean |
| `data_store/stock_vn/VNINDEX` | **1d** | 208 | **4,307** | **2009-04-01 → 2026-07-03** | clean |
| `data_store/stock_vn/VNINDEX` | 1h / 15m / 5m | 35 each | 3,163 / 12,453 / 33,483 | 2023-09-11 → 2026-07-03 | clean |
| `data_store/stock_vn/<26 tickers>` | 1d..5m | — | — | ACB/FPT/HPG/SSI/STB/VIC/VNM 2009-04 →; TCB 2018-06 →; etc. | **survivorship-biased curated VN30-ish list** |

**Answers to the coverage questions asked:**
1. **A genuine VN30 INDEX series does NOT exist in this repo.** Only `VNINDEX` (broad HOSE index,
   2009-04 → 2026-07) plus 26 curated large caps. I deliberately did **not** synthesise a VN30
   proxy from those 26 — they are a survivor-selected list and would import exactly the bias the
   Lab killed in `opus5-sweep/vn-factors`.
2. **Timestamp semantics (important, easy to get wrong):** `ts` in the VN stores encodes VN **local
   wall-clock stored as if it were UTC**. Parsed naive it is the local session; the 15m grid is
   09:00–11:30 and 13:00–14:45 local. Do **not** tz-convert. (`f11_vn_futures.py` had this right.)
3. **Daily O/C are real auction prints** — verified against the intraday bars over the 697 overlapping
   days: daily `open` == first intraday bar open 695/697 (mean abs diff 0.0013 pt), daily `close` ==
   last intraday bar close **697/697**. First bar 09:00 (6 days 08:45), last bar 14:45. So
   *close → next open* is genuinely **ATC auction → next ATO auction**: a scheduled crossing, no
   resting-limit / queue / maker-fill assumption anywhere in this campaign.
4. **Calendar integrity:** all 25 multi-day gaps are Vietnamese holidays (Tet, 30/4–1/5, 2/9, 1/1).
   No data holes. Weekday counts Mon 434 / Tue 447 / Wed 446 / Thu 446 / Fri 433, no weekend rows.
5. **ROLL (established pre-freeze, hypothesis-neutral):** median |Δ log(F/VNINDEX)| by trading-day
   offset from the 3rd Thursday = **50.9 bps at offset +1** vs a 32.7 bps baseline (mean **−15.0 bps**),
   flat at every other offset. **The continuous front-month splice switches contract at the open of
   the first trading day AFTER the monthly expiry.** 107 such switches in the sample.
6. **STALENESS:** both VN stores end **2026-07-03**; today is 2026-08-30 → **~2 months missing**.
   Non-blocking for an 8.9-year study, but the store needs a refresh (Data).

---

## 1. HEADLINE — verdicts

| Q | Look | Net Sharpe (0.50 pt RT) | Halves | ×2 cost | Frozen bar | **VERDICT** |
|---|---|---|---|---|---|---|
| V1 | L1 overnight LONG after up-day (excl-roll) | **0.888** | 0.815 / 0.980 | **−0.125** | P1 ✗ P3 ✗ | **PARKED — killed-by-cost (type 2)** |
| V1 | L2 overnight SHORT after down-day (mirror) | **−0.931** | −0.799 / −1.074 | −1.597 | ✗ | **KILL (type 1, wrong-sign)** |
| V2 | L4 SMA200 long/flat overlay on VN30F1M | 0.575 (hold 0.543) | DD −28.0% vs hold −43.2% | 0.564 | T1 ✓ T2 ✓ | **TRANSFERS** (franchise property, not new alpha) → PARKED (no VN venue) |
| V3 | overnight vs intraday | overnight gross **+5.51 bps/d t=4.17**, intraday **+0.68 t=0.24** | — | — | descriptive | **ESTABLISHED FACT** (execution rule) |
| V4 | L13 best-weekday LONG (Wed) | **1.270** | 0.727 / 1.860 | **1.019** | **P1 ✓ P2 ✓ P3 ✓** | **FORWARD-ONLY (leaning KILL)** — clears the frozen bar, then **fails G3 DSR in every framing** and is **absent in the only independent period** |
| V4 | L14 worst-weekday SHORT (Mon) | 0.606 | 0.030 / 1.307 | 0.434 | P1 ✗ P3 ✗ | **KILL (type 4 — it is short-beta; 2022 alone = +66.8%)** |

**Look count, honestly:** PREREG declared 14 named looks / **20 signed** as the multiplicity budget.
That is more than the "~10" the brief suggested; the extra come from running V1 under **both** roll
treatments and from V4's five DOW cells being two-sided reads. The 20 is what I used for DSR.

---

## 2. V1 — overnight after an up-day (re-test of parked idea 11b)

Rule (frozen a priori): at the ATC of day *t*, if `close_t > close_{t-1}` **strictly** → LONG
overnight, exit at the next ATO. Mirror = SHORT after a down day. Primary roll treatment = drop the
one overnight per month that crosses the contract switch (a real trader cannot hold an expiring
contract overnight, so that spliced return is a **data artifact, not a tradeable return**).

**Numbers (excl-roll primary, cost 0.50 pt RT, n_days 2,098, n_exposure 1,146):**
- net **+3.922 bps / exposure-day, t = 2.564**; +2.142 bps / calendar-day
- Sharpe **0.888**, ann +5.35%, maxDD −8.56%; halves **0.815 / 0.980**; legacy split IS 0.819 / OOS 0.975
- ×2 cost (1.00 pt RT): Sharpe **−0.125** → **P3 FAIL**
- all-days roll treatment: Sharpe 0.503, ×2 −0.360 → **P4 FAIL**
- gross: after-up **+8.395 bps**, after-down **+1.723 bps**, unconditional +5.512;
  up-minus-down **+6.672 bps, Welch t = +2.409**
- average round-trip cost actually charged: **4.477 bps** (min 2.39 in 2026, max 8.64 in 2017)
- **P5 PASS** — the conditioning genuinely beats the unconditional overnight in **both** halves:
  incremental **+2.008 bps** (H1) and **+0.206 bps** (H2) per calendar day.

**Verdict: PARKED, kill-type 2 (killed-by-costs).** The effect is real and stable (positive in 9/10
years, both trend states, both halves, both split schemes) but its whole gross edge is ~8.4 bps per
exposure-day against a 4.5 bps round trip — it clears 1× cost by a factor of ~1.9 and dies at 2×.
It does not reach the frozen Sharpe-1.0 bar under either roll treatment.

**Three things this re-test adds over the prior art (`strategy-fable/VN30F-SURVIVOR.md`):**
1. **A bug in the prior roll handling.** `research/strategy-fable/f11_vn_futures.py:68` excluded
   `roll.shift(-1)` — the overnight *ending* on the 3rd-Thursday morning, which is **clean** — and
   left the contaminated one (the overnight *starting* at the expiry ATC) in the sample. Correcting
   it moves L1 from Sharpe **0.503 → 0.888** and net/exposure-day **2.603 → 3.922 bps** — i.e. the
   splice artifact was eating **43% of the Sharpe and 34% of the net return**, on a return a real
   trader never touches (the expiring contract has already cash-settled at that ATC).
   The prior campaign's note "excluding roll-day exits improves it" was directionally right for the
   wrong reason.
2. **A harsher, instrument-correct cost model.** VN30F costs are per-contract VND, so they are a
   fixed number of **index points**, not a flat bps. At 0.50 pt that is 2.4 bps in 2026 but 8.6 bps
   in 2017 — the prior flat-2bps assumption was ~2.2× too generous on average and ~4× too generous
   in the early sample. This, not a replication failure, is why my Sharpe is below prior art's.
3. **Confirmation of the beta decomposition, with a fading edge.** P5 passes, but the incremental
   over plain overnight beta collapses from **+2.01 bps/calendar-day in H1 to +0.21 bps in H2**.
   The conditioning is losing whatever it had.

**Mirror (L2) is decisively dead:** Sharpe −0.931, negative in 9/10 years. Mechanism, stated plainly:
after a *down* day the VN30F overnight is still **positive** (+1.72 bps gross). There is no negative
overnight drift to sell. Momentum-continuation on the short side does not exist here.

---

## 3. V2 — SMA200 trend overlay on VN30F1M (franchise #014 transfer test)

`pos_t = 1 if close_t > SMA200_t else 0`, applied to `r_cc(t+1)` (decide t, earn t+1), one-way cost
0.25 pt. Evaluation window 2018-05-31 → 2026-07-03 (n = 2,007) — i.e. after the SMA200 warm-up.

| Book | Sharpe | ann | maxDD | halves (Sharpe) | halves (maxDD) |
|---|---|---|---|---|---|
| **VN30F1M overlay (L4)** | **0.575** | **+8.18%** | **−27.99%** | 0.578 / 0.573 | −27.99% / −19.69% |
| VN30F1M buy & hold (L5) | 0.543 | +10.49% | −43.21% | 0.499 / 0.594 | −43.21% / −32.97% |
| VNINDEX overlay (L6, ref) | 0.833 | +10.85% | −14.69% | 0.807 / 0.858 | — |
| VNINDEX buy & hold (ref) | 0.568 | +9.53% | −40.34% | — | — |

63 switches (7.9 / yr), time-in-market 58.7%. ×2 cost barely moves it (0.575 → 0.564) — a long/flat
index overlay is essentially cost-insensitive at futures cost.

**T1 (DD reduced in both halves) = TRUE. T2 (Sharpe ≥ hold − 0.10) = TRUE → "TRANSFERS".**

**Reading:** this is the **4th independent market** (after BTC/ETH, SPY/QQQ, VNINDEX cash) on which
#014's *drawdown-reduction* claim holds at index level. On the future it gives up 2.3 pts of annual
return to cut maxDD by 15 pts — the classic insurance premium; Sharpe is a coin-flip improvement.
Notably the **cash index version is much stronger than the futures version** (Sharpe 0.833 vs 0.575,
DD −14.7% vs −28.0%, and it *beats* hold on return). Mechanism for the gap: the continuous futures
splice injects a −15 bps step every month plus basis noise, and VN30 is materially more volatile than
VNINDEX, so the same filter is whipsawed harder on the futures series. 2026 is the overlay's worst
futures year (−15.2%) while the VNINDEX overlay was +1.9% over the same months.

**Verdict: TRANSFERS — franchise property confirmed, no new alpha, no live implication** (michu has
no VN venue). Registry status PARKED. It is worth recording because it is *another* independent
confirmation that #014's claim is an index/aggregate-level effect, and because it is the first time
the claim has been checked on a **futures** instrument (where cost is ~16× lower than VN cash, which
rules out "the cash result was a fee artifact").

---

## 4. V3 — where does VN30F1M's drift live? (descriptive)

Gross, same 2,098-day set, excl-roll, **no cost**:

| | overnight (ATC → next ATO) | intraday (ATO → ATC) |
|---|---|---|
| mean | **+5.51 bps/day** | **+0.68 bps/day** |
| std | **60.6 bps** | 132.7 bps |
| t | **+4.17** | +0.24 |
| cumulative over 8.9 yr | **+205.7%** | **−4.1%** |

**Established fact: 100% of VN30F1M's 8.9-year drift is the close→open gap, at less than half the
volatility of the day session; the day session's gross contribution is statistically zero and its net
contribution is −11.1%/yr after cost.** This reproduces `strategy-fable` Idea 8 (found on VNINDEX
*cash*, where it was untradeable because of T+2.5 and 0.4% round-trip fees) on the **futures**
instrument, where both blockers are gone. It also explains why V1 exists at all: V1 is a conditioning
overlay on top of this drift, not an independent signal.

**But the unconditional overnight is not itself a strategy at these costs:** L3 = Sharpe 0.271 at
0.50 pt and −0.901 at 1.00 pt. The gap pays +5.51 bps gross against a 4.48 bps round trip. As an
*execution rule for someone who already wants VN30 exposure*, however, it is strong and free:
**hold overnight, sit out the day session** — same drift, 46% of the volatility.

---

## 5. V4 — day-of-week (the only look that cleared the frozen bar)

Gross close-to-close by weekday, VN30F1M 2017-2026 (n = 2,206):

| | Mon | Tue | **Wed** | Thu | Fri |
|---|---|---|---|---|---|
| mean bps (raw) | −20.18 | +19.25 | **+26.76** | −5.46 | +7.01 |
| t | −2.31 | +2.89 | **+4.57** | −0.79 | +1.02 |
| mean bps (roll-crossing bars removed) | −17.35 | +19.25 | **+26.21** | −5.46 | **+12.73** |
| H1 / H2 bps (raw) | −6.0 / −34.2 | +13.9 / +24.5 | **+18.6 / +34.8** | −9.5 / −1.5 | +22.0 / −8.8 |

**Roll contamination lands on Friday, not Wednesday:** 91 of the 107 roll-crossing bars are Fridays
(15 Mon, 1 Wed). Removing them lifts Friday +7.01 → +12.73 and leaves Wednesday untouched. Anyone
computing VN futures day-of-week statistics on a raw continuous series is under-reporting Friday by
~6 bps — a reusable warning.

**L13 = Wednesday LONG, net 0.50 pt RT** (enter Tue ATC, exit Wed ATC, ~52 trades/yr):
Sharpe **1.270**, ann **+11.58%**, maxDD **−14.81%**, net **+22.28 bps/trade, t = 3.802**, n = 446.
Halves **0.727 / 1.860**. ×2 cost Sharpe **1.019**. **P1 ✓ P2 ✓ P3 ✓ — it clears every pre-registered
mechanical criterion.** Positive in **9/10 calendar years** (only 2018, −3.83 bps/day) and in **both**
VNINDEX trend states (UP 1.484, DOWN 0.975).

### G2 anti-artifact battery (`out_g2.txt`) — mandated by ARCHITECTURE §E-G2, run after the frozen TEST

| Test | Result | Read |
|---|---|---|
| **B1** cost ladder | break-even RT cost = **3.21 index points ≈ 6.4× the assumed 0.50** | **NOT a cost story** — the opposite of the crypto session-structure corpse |
| **B2** crash-strip | top-20 of 446 trades = 65.3% of pnl; Sharpe 1.270 → 0.537 | flag, but see B2b |
| **B2b** crash-strip **control** (same n, same instrument) | Tue 108.6%, **Wed 65.3%**, Fri 602.7% of pnl in the top-20 | Wed is the **least** tail-concentrated of the positive books — the flag is a *frequency* artifact of a 446-observation weekly book, not a Wed-specific tail |
| **B3** holiday-gap strip | 7 gap-Wednesdays, mean **−6.13 bps**; removing them **raises** Sharpe to 1.314 | **not** a Tet/holiday artifact |
| **B4** neutralisation | vs buy&hold corr +0.379, β +0.143, **resid Sharpe 1.127**; vs SMA200 overlay **resid 1.174** | **not** beta, **not** redundant with the franchise — orthogonal, which is what the book most lacks |
| **B5** thirds | +0.453 / +1.200 / **+2.311** | positive in all three, *strengthening* (unusual for a mined effect) |
| **B6** instrument/period change | **VNINDEX 2009-04→2017-08 (a period the futures sample does NOT cover): Wed +7.47 t=1.32 — and the strongest day was FRIDAY, +15.73 t=2.68.** Same-period VNINDEX: Wed +21.93 t=4.32. 26 large caps: Wed best in 22/26, median t +2.95 | **THE KILL.** The "best weekday" **rotated** (Fri → Wed) between the two periods. The same-period index and the 26 names are *not* independent evidence — they are the same market co-moving |
| **B7** mechanism | Wed = Tue-night gap **+8.45 t=3.02** + Wed session **+18.44 t=3.21**; Monday's weakness is **intraday** (−20.23 t=−2.83), not the weekend gap; overnight drift concentrates on Tue+Wed mornings | **no single structural channel** — the cell is two unrelated sub-effects. **MECHANISM NOT ESTABLISHED**, which was a pre-registered requirement |
| **B8 / G3 DSR** | harsh framing (10 signed trials, n_trials 10/20/40): DSR **0.250 / 0.055 / 0.008**. Most generous defensible framing (5 long-side trials, n_trials 5): DSR **0.725** | **FAIL in every framing.** Observed per-trade SR 0.180 is *below* the expected-max-by-luck SR0 (0.212 at n_trials=10) |

### V4 verdict

**FORWARD-ONLY, leaning KILL.** It passed the bar I froze, it is orthogonal to the book, it is not a
cost story and not a holiday or roll artifact — but (a) it fails G3 DSR even under the most generous
trial count, (b) it is **absent in the only independent period available**, where a *different*
weekday was the standout, and (c) no mechanism was established. Selecting "the best of five weekdays"
in a market where the best weekday demonstrably rotates is the textbook definition of the corpse that
`GRAVEYARD.md` already contains for crypto ("calendar/seasonality — KILL type 4").

I record FORWARD-ONLY rather than KILL only because the mechanical bar was **pre-registered** and was
cleared, and because the disconfirming evidence is exactly the kind a cheap forward test settles.
**Pre-registered promotion/kill trigger:** track Wednesday's VN30F1M close-to-close mean forward from
2026-07-04. **PROMOTE to a real campaign** if, after ≥ 12 months (≈ 52 observations), the forward mean
is > +10 bps with t > 1.5 **and** Wednesday is still the top weekday. **KILL** if the forward mean is
< 0 or a different weekday takes the top slot. On the base rate implied by B6 and B8, expect the KILL.

**L14 (Monday SHORT)** fails P1 and P3 (Sharpe 0.606, ×2 0.434, H1 0.030). Its per-year table shows
**2022 alone = +66.8% cumulative** and its trend-state split is UP 0.081 / DOWN 1.388. It is a short
beta position that got paid in one bear year. **KILL, type 4 (redundant with beta).**

---

## 6. KILL-TYPES + proposed registry / graveyard lines (PM to adjudicate)

| Corpse / entry | Type | Died of | Resurrect when | Source |
|---|---|---|---|---|
| VN30F1M overnight-after-up-day (11b) | **2** | gross 8.4 bps/exposure-day vs 4.5 bps RT cost; Sharpe 0.888 < 1.0 bar, −0.125 at ×2 cost; incremental over beta fading +2.01 → +0.21 bps | VN venue exists **and** cost is verified ≤ ~0.3 pt RT; then re-open as an overnight-beta harvester, not as alpha | `vn30f-suite-2026-08/` |
| VN30F1M overnight SHORT after down-day | **1** | no negative overnight drift exists to sell (after-down gross is still **+1.72 bps**) | never | same |
| VN30F1M day-of-week / Wednesday-long | (pending) | G3 DSR fail all framings; best weekday **rotated** Fri(2009-17) → Wed(2017-26); no mechanism | forward trigger above | same |
| VN30F1M Monday-short | **4** | short beta; 2022 = +66.8% of everything; UP-state Sharpe 0.081 | never | same |

**ALPHA-INDEX updates proposed:**
- `VN30F1M overnight-after-up-day (11b)` — PARKED → keep PARKED, **add kill-type 2 and the corrected
  numbers**; note the prior-art roll bug is fixed.
- new row: `VN30F1M Wed-long (DOW)` — **FORWARD-ONLY**, monitor $0, trigger as above,
  pnl series at `research/vn30f-suite-2026-08/pnl_L13_vn30f_wed_long.csv` (resid-vs-franchise
  Sharpe 1.13 — the Portfolio Constructor may want the corr even while the verdict is negative).
- `trend-overlay #014` — append: **transfers to VN30F1M futures** (4th market, 1st futures
  instrument), DD −43.2% → −28.0%, Sharpe 0.543 → 0.575, T1/T2 both true.
- new fact row for DATA.md: **VN futures continuous splice rolls at the open of the first trading day
  after the 3rd Thursday; mean step −15 bps; 91 of 107 roll bars fall on a Friday.**

---

## 7. DISCLOSURES (required by PREREG §11 and §0)

1. **Peeking, V1.** V1 is a **replication of a previously seen result** (`strategy-fable` Campaigns
   2–3, 2026-07-03). Its verdict was capped at PARKED/FORWARD-ONLY *in the PREREG, before running*.
   The replication is consistent once the cost model and roll handling are aligned: prior art's
   per-calendar-day Sharpe was 0.98 IS / 1.00 OOS at a flat 2 bps; mine is 0.819 / 0.975 at a
   point-based cost averaging 4.48 bps.
2. **Bug fix, V2, disclosed with before/after.** In the first TEST run (`out_run_TEST1_prebugfix.txt`,
   `results_TEST1_prebugfix.csv`) the SMA200 warm-up was silently coerced to `pos = 0` ("flat")
   instead of being excluded, because `close > NaN` is `False`. That handicapped the overlay for
   ~200 days while the hold benchmark and the VNINDEX reference (SMA200 warm from 2009) were fully
   invested — an unfair comparison. Fixed at `harness.py` (V2 block) and re-run.
   **Before → after:** L4 Sharpe 0.549 → **0.575**, ann 7.41% → **8.18%**, window n 2,206 → **2,007**;
   L5 hold Sharpe 0.597 → **0.543**, maxDD −50.89% → **−43.21%**; L6 VNINDEX overlay Sharpe 0.910 →
   **0.833**. `diff out_run_TEST1_prebugfix.txt out_run.txt` confirms **V1, V3 and V4 are
   bit-identical** — no hypothesis result changed. T1/T2 were true before and after.
3. **Pre-freeze looking.** Only data QC (coverage, dup/NaN/OHLC, timezone, O/C-vs-auction-print,
   calendar gaps, and the roll-location test using |Δ log(F/VNINDEX)| by offset). No signed return,
   conditional statistic or P&L on any of V1–V4 was computed before the PREREG was written.
4. **G2/G3 were run after the TEST run** on the single G1 survivor only (`g2_battery.py`). They can
   only downgrade. No parameter was tuned, no new candidate introduced. Both DSR framings are
   reported so the harsh one cannot be accused of being cherry-picked — both fail.
5. **Look budget** was 20 signed, above the "~10" the brief suggested; the overage is declared and
   was used as the DSR trial count.
6. **Cost model is an assumption, not a verified broker schedule** (PREREG §4 shows the build-up:
   VSDC/HNX fee, broker commission, position-management fee, and derivatives PIT at 0.1% of an assumed
   10%-of-notional taxable base). Every candidate was run at ×1 and ×2, and the survivor also on a
   full 0 → 4.0 point ladder.

## 8. WHAT I AM NOT CLAIMING / open items for QA & PM

- No engine validation (Tier-2) exists for any of this; `run_from_config` has no VN instrument.
- **BLOCKED-DATA:** per-contract VN30F1M/F2M series are not in the repo, so the roll can only be
  handled by exclusion, never by proper back-adjustment. A back-adjusted series would tighten V2 and
  the Friday DOW cell. This is the single highest-value VN data item if VN is ever pursued.
- The VN stores are **~2 months stale** (end 2026-07-03).
- **G4 (independent QA repro) has not happened.** The number most worth an adversarial re-run is
  L13's `+26.76 bps Wednesday, t = 4.57`, and the specific thing to attack is B6 — whether the
  2009-2017 VNINDEX rotation really is the correct falsifier or whether the cash index of a
  pre-derivatives market is too different an instrument to falsify a futures result.
