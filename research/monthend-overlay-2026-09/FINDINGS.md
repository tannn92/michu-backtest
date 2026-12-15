# FINDINGS — campaign `monthend-overlay-2026-09` (franchise #014, decision **clock**)

*Alpha Researcher (opus5), 2026-09-03. PREREG frozen before any signal / position / P&L*
*computation on any series: `PREREG.md`, sha256*
*`4bd9f9e932d1790e54948d77fe0a793114ad334dd22b6c62ac122eba02da226e`.*
*TEST run (single execution): `harness.py` → `out_run.txt` + `results.csv` (403 rows) +*
*`current_state.csv`. Post-TEST forensics (downgrade-only, adds no look): `forensics.py` →*
*`out_forensics.txt`. Stage: **Tier-1 / STAGE 1**. Nothing here is engine-validated, nothing*
*here changes any config, capital, paper track or live unit.*

---

## 1. HEADLINE

**Question.** `vn-etf-overlay-2026-09` closed with a disclosed post-hoc: on the VN ETF
E1VFVN30, reading the #014 SMA200 rule **once a month** instead of **every day** gave Sharpe
0.898 vs 0.753, kept essentially the whole buy-and-hold return, and cut maxDD from −38% to
−23% with 14 switches instead of 63. This campaign pre-registered that variant across five
markets, four cadences, six month-anchors and 21 calendar-free phases, with the discovery
series quarantined.

**First fact: the post-hoc reproduces.** M1 `D` reproduces `vn-etf-overlay` L1 exactly
(Sharpe **0.753**, ann **10.81%**, maxDD **−38.03%**, **63** switches) and M1 `M` gives
**0.896** against the published 0.898 — a 1-bar window-convention difference (§9-3). The
number was not a bug.

**Second fact — the frozen bar is not met.**

| mkt | series | window | S(D) | **S(M)** | ΔS | ann D | **ann M** | ann hold | DD D | **DD M** | DD hold | sw D | **sw M** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 | **E1VFVN30** *(discovery)* | 9.65 yr | 0.753 | **0.896** | **+0.143** | 10.81 | **13.56** | 13.70 | −38.03 | **−23.32** | −47.67 | 63 | **14** |
| M2 | VNINDEX | 21.57 yr | 0.665 | 0.662 | −0.003 | 9.98 | 10.06 | 10.03 | −51.39 | −45.76 | −79.88 | 131 | 38 |
| M3 | BTCUSDT | 8.51 yr | 0.786 | 0.739 | −0.047 | 27.92 | 25.36 | 25.08 | −54.19 | **−62.28** | −76.63 | 65 | 21 |
| M4 | ETHUSDT | 8.51 yr | 0.719 | 0.640 | **−0.079** | 28.02 | 22.08 | 12.67 | −75.14 | −71.79 | −90.34 | 55 | 17 |
| M5 | SPY | 32.76 yr | 0.757 | 0.795 | +0.038 | 8.81 | 9.77 | 10.87 | −23.76 | **−27.52** | −55.20 | 211 | 43 |

```
C-a  DD claim kept (T1 both halves)      4/5  need >=4   -> TRUE
C-b  Sharpe(M) >= Sharpe(D) - 0.05       4/5  need >=4, all >= D-0.15 -> TRUE
C-c  switches(M) <= 0.50 x switches(D)   5/5, median ratio 0.29      -> TRUE
C-d  ann(M) >= ann(D)                    3/5  need >=4   -> FALSE   <-- the failure
C-e  offset / calendar-luck test         q = 2/5         -> INCONCLUSIVE
C-f  non-circularity (discovery removed) 3/4  need >=3   -> TRUE
C-g  CALENDAR-SPECIFIC flag              0/5              -> not fired
     PERP funding sign check (rule 7d)                    -> holds
```

# ❌ VERDICT: **NOT-ADOPTED** — failed C-d, with C-e INCONCLUSIVE

**The daily cadence stands as franchise #014's registered rule.** Monthly checking is not a
general improvement: it fails the frozen return-gap criterion, and the offset test could not
establish that any benefit belongs to the monthly *cadence* rather than to noise.

**But the shape of the failure is the actual finding, and it is clean (§2):**
**monthly checking helps in equity indices and hurts in crypto**, because the trade it makes —
delete short whipsaws, accept a slower exit — pays only where bear markets are slow.

---

## 2. WHY IT FAILED: whipsaw saved vs exit latency paid — and the sign depends on the market

The two mechanisms in PREREG §2 both showed up, in full size, and they nearly cancel.

**The whipsaw saving is real and large (B7b, the direct measurement).** Median LONG-stint
length and the share of ≤5-bar stints, D vs M:

| series | D: stints / median bars / **≤5 bars** / median stint ret | M: stints / median bars / **≤5 bars** / median stint ret |
|---|---|---|
| E1VFVN30 | 32 / 4 / **56.2%** / −0.70% | 7 / 208 / **0.0%** / **+16.85%** |
| VNINDEX | 66 / 9.5 / **40.9%** / −0.76% | 19 / 85 / **0.0%** / −3.60% |
| SPY | 106 / 5 / **55.7%** / −0.21% | 22 / 199 / **0.0%** / **+6.76%** |
| ^GSPC | 187 / 5 / **50.8%** / −0.22% | 41 / 210 / **0.0%** / **+6.06%** |
| BTCUSDT | 33 / 6 / **48.5%** / −1.26% | 11 / 151 / 9.1% / −0.13% |
| ETHUSDT | 28 / 6 / **46.4%** / −3.59% | 9 / 122 / 11.1% / −1.10% |

Monthly sampling **deletes every ≤5-bar stint on every equity series** and flips the median
LONG stint from a small loss to a solid gain. Cost paid falls 3–5×
(E1VFVN30 1.63 → 0.36 %/yr; VNINDEX 1.52 → 0.44; SPY 0.13 → 0.03). The mechanism works
exactly as pre-registered. *(The 9–11% ≤5-bar share on crypto is one truncated final stint
per series, not a whipsaw.)*

**The exit-latency cost is equally real, and `out_forensics.txt` names the day it is paid.**
On the 22-year pre-1993 US era the month-end book's worst drawdown is **−33.24%, peak
1987-08-25 → trough 1987-10-19**. That is Black Monday, and on that day:

```
1987-10-19   month-end book pnl -20.47%  (held LONG)     daily book pnl -0.00%  (already FLAT)
1987-10-26   month-end book pnl  -8.28%  (held LONG)     daily book pnl -0.00%  (already FLAT)
```

The daily rule had exited before the crash; the monthly rule could not look until 1987-10-30
and ate the whole thing. Its −33.24% is still the *all-sample* worst drawdown of the M book on
the 56-year ^GSPC series — one 1987 remains worse than anything 2000-02, 2007-09 or 2022 did
to it.

**Which mechanism wins is a property of how fast that market's bears are.** Split by asset
class (**post-hoc grouping — labelled, no verdict role, §9-6**):

| group | ΔSharpe (M−D) median [min, max] | Δann median | ΔmaxDD median | switch ratio |
|---|---|---|---|---|
| **equity, 7 series** (E1VFVN30, VNINDEX, SPY, VN30, VN30F1M, QQQ, ^GSPC) | **+0.038** [−0.019, +0.143] | **+0.96 pp** | +0.58 pp (M shallower) | 0.22 |
| **crypto, 2 series** (BTC, ETH) | **−0.063** [−0.079, −0.047] | **−4.25 pp** | −2.37 pp (M deeper) | 0.32 |

C-d fails **only** on the two crypto markets (BTC −2.56 pp/yr, ETH −5.94 pp/yr). Crypto
drawdowns are fast: BTC's 2021-2022 bear did most of its damage in weeks-long legs, and a
21-session clock cannot turn inside them. **This is the market michu actually trades.**

**And the drawdown claim itself — #014's only claim — is a coin-flip under the cadence
change.** M's maxDD is shallower than D's on 5/9 series (E1VFVN30 +14.7 pp, VN30 +16.0 pp,
VNINDEX +5.6 pp, ETH +3.4 pp, VN30F1M +0.6 pp) and **deeper** on 4/9 (^GSPC −9.9 pp,
BTC −8.1 pp, SPY −3.8 pp, QQQ −1.7 pp). Both arms satisfy T1 against buy-and-hold on 8/9
series — but on *different* series (D fails on VN30, M fails on ETH). **Monthly checking does
not buy a better drawdown; it trades one kind of drawdown for another.**

## 3. THE THREE TESTS THAT WERE SUPPOSED TO DECIDE THIS

### 3.1 C-e — offset / calendar-luck (the pre-declared decisive test): **INCONCLUSIVE, q = 2/5**

| mkt | series | S(D) | S(month-end) | Mk01 | Mk05 | Mk10 | Mk15 | Mk20 |
|---|---|---|---|---|---|---|---|---|
| M1 | E1VFVN30 | 0.753 | 0.896 (+0.143) | 0.920 (+0.167) | 0.882 (+0.129) | 0.727 (−0.026) | 0.789 (+0.036) | 0.943 (+0.190) |
| M2 | VNINDEX | 0.665 | 0.662 (−0.003) | 0.608 (−0.057) | 0.601 (−0.064) | 0.678 (+0.013) | 0.641 (−0.024) | 0.642 (−0.023) |
| M3 | BTCUSDT | 0.786 | 0.739 (−0.047) | 0.823 (+0.037) | 0.571 (−0.215) | 0.742 (−0.044) | 0.726 (−0.060) | 0.650 (−0.136) |
| M4 | ETHUSDT | 0.719 | 0.640 (−0.079) | 0.734 (+0.015) | 0.645 (−0.074) | 0.714 (−0.005) | 0.525 (−0.194) | 0.451 (−0.268) |
| M5 | SPY | 0.757 | 0.795 (+0.038) | 0.734 (−0.023) | 0.738 (−0.019) | 0.782 (+0.025) | 0.736 (−0.021) | 0.799 (+0.042) |

Only **Mk01** and **Mk10** clear C-b on ≥4/5 markets → `q = 2` → **INCONCLUSIVE** by the frozen
rule. **Crucially, the three failures are not calendar failures — they are crypto failures.**
Every anchor that misses does so on BTC or ETH (Mk05 −0.215 on BTC, Mk15 −0.194 and Mk20
−0.268 on ETH). *(Post-hoc, labelled: counted on the three equity primaries alone, all five
anchors would satisfy the same condition on ≥2/3 markets and Mk10/Mk15/Mk20 on 3/3 — the two
misses being VNINDEX at −0.057 and −0.064, barely outside a −0.05 bar. This slice is reported
because hiding it would be worse; it is **not** used and cannot change the verdict.)*

**Mk20 is the least clean anchor and must be discounted:** on equity series a month rarely has
20 sessions, so Mk20 was clipped to the month's last session in **21-79 months per series**
(E1VFVN30 28, VNINDEX 47, SPY 50, ^GSPC 79 = 12-22% of months) — i.e. Mk20 is partly the
month-end anchor wearing a different name. Mk01/Mk05/Mk10 were clipped 0-1 times and are the
clean anchors. On crypto (≈31 sessions/month) Mk20 is genuinely mid-month.

### 3.2 C-g — 21 calendar-free phases: **the benefit is CADENCE, not the month-end DATE**

For each series, 21 books that decide every 21st session from an arbitrary phase — no calendar
at all:

| mkt | series | S(M) | P21 min | median | p90 | max | M's percentile | > p90? |
|---|---|---|---|---|---|---|---|---|
| M1 | E1VFVN30 | 0.896 | 0.709 | 0.816 | 0.931 | 0.950 | 81.0% | no |
| M2 | VNINDEX | 0.662 | 0.550 | 0.624 | 0.711 | 0.786 | 81.0% | no |
| M3 | BTCUSDT | 0.739 | 0.509 | 0.664 | 0.852 | 0.941 | 66.7% | no |
| M4 | ETHUSDT | 0.640 | 0.509 | 0.600 | 0.669 | 0.704 | 76.2% | no |
| M5 | SPY | 0.795 | 0.665 | 0.758 | 0.809 | 0.840 | 81.0% | no |
| A2 | VN30F1M | 0.709 | 0.473 | 0.603 | 0.665 | 0.784 | **95.2%** | **yes** |
| A4 | ^GSPC | 0.665 | 0.522 | 0.593 | 0.626 | 0.640 | **100.0%** | **yes** |

**Flag 0/5 on the primary panel → C-g does not fire.** Month-end is a good-but-ordinary member
of its own 21-phase family everywhere it matters, which is the *right* answer for a real
mechanism and rules out the calendar-mining corpse this campaign was built to die of.

Two alternates are the exception and deserve a line: on the **56-year ^GSPC** the month-end
anchor (0.665) beats **all 21** arbitrary phases (best 0.640) and on VN30F1M it sits at the
95th percentile. That is a small, genuine month-end-specific bonus, consistent with the
documented turn-of-month effect (Ariel 1987) — **but it does not rescue anything**: on ^GSPC
the daily book still wins (0.675 vs 0.665) and the monthly book still owns the 1987 hole.

### 3.3 B-ERA — the independent era (^GSPC 1970-01-02 → 1993-01-28, 22.4 yr, overlaps **no** other evidence in this campaign)

| cadence | Sharpe | ann | maxDD | switches | T1 |
|---|---|---|---|---|---|
| **D** | **0.680** | **6.83%** | **−18.58%** | 147 | ✓ |
| W | 0.550 | 5.80% | −36.82% | 63 | ✗ |
| **M** | 0.576 | 6.30% | −33.24% | 39 | ✓ |
| MB | 0.554 | 6.15% | −33.24% | 31 | ✓ |
| Mk01 / Mk05 / Mk10 / Mk15 / Mk20 | 0.578 / 0.464 / 0.435 / 0.520 / 0.524 | | all −33.24% | | ✓ |
| buy & hold | 0.563 | 7.66% | −48.20% | 1 | — |

**In the one window that owes nothing to the discovery, the daily rule beats every slower
cadence on both axes**: Sharpe 0.680 vs 0.435-0.578, maxDD −18.58% vs −33.24%. All six
slow anchors share the identical −33.24% because they share the identical cause (1987). This
is the single strongest piece of evidence against the hypothesis and it is not close.

## 4. IS ANY OF THIS BIGGER THAN THE NOISE? (B4, the ruler)

`vn-etf-overlay` E2 established that merely changing the execution delay moves a book's Sharpe
by ±0.08. B4 re-measures that band for **both** arms on all five markets (BASE = lag 2):

| mkt | series | D across lag 2…7 | M across lag 2…7 | verdict |
|---|---|---|---|---|
| M1 | E1VFVN30 | 0.642 – 0.753 | **0.808 – 0.936** | **M > D at every lag — the only market where the difference clears its own noise** |
| M2 | VNINDEX | 0.573 – 0.665 | 0.620 – 0.662 | fully overlapping |
| M3 | BTCUSDT | 0.667 – 0.861 | 0.699 – 0.750 | overlapping; D's band is wider and mostly higher |
| M4 | ETHUSDT | 0.596 – 0.719 | 0.619 – 0.701 | fully overlapping |
| M5 | SPY | 0.699 – 0.824 | 0.727 – 0.812 | overlapping (M higher at 5 of 6 lags) |

**On four of five markets the M−D difference is smaller than the band you get by moving the
fill by a few days.** Only the discovery series produces a separation, which is precisely the
pattern a window-specific effect produces. Any reader who takes +0.038 on SPY or −0.047 on BTC
as a fact has over-read the data; the honest statements are "indistinguishable" and
"indistinguishable".

## 5. FULL BATTERY (PREREG §8 — downgrade only; nothing upgraded anything)

| test | result | read |
|---|---|---|
| **B1 halves** | M keeps T1 in both halves on 4/5; it fails on **ETH**, whose H2 maxDD **−71.79%** is *deeper than buy-and-hold's own* −67.55% in that half (half boundary 2022-06-03). D keeps T1 on 5/5 | C-a passes on the letter, and ETH is the same crypto story |
| **B2 crash-strip, matched control (rule 7g)** | strip top-20 days from EACH book: E1VFVN30 D 0.753→0.198, M 0.896→0.343, hold 0.709→0.210; top-20 share of pnl M **65.4%** vs hold **72.5%**. SPY M 0.795→0.623 vs hold 0.645→0.433. **Crypto is the exception**: BTC M top-20 share **81.2%** vs hold 73.6%, ETH M **92.6%** vs hold 90.4% | read against the *stripped* control, never zero. On equities M is **less** tail-carried than its own benchmark. On crypto M is **more** tail-carried than both hold and D — a second, independent crypto warning |
| **B3 cost ×2** | ΔS: M1 +0.229, M2 +0.065, M3 −0.039, M4 −0.074, M5 +0.047; T1 unchanged | doubling cost *helps* M relative to D (it trades 3-5× less) — the M-vs-D gap is **not** a cost artifact, and the equity result is cost-robust |
| **B8 GROSS (zero cost)** | ΔS: M1 +0.057, M2 −0.072, M3 −0.054, M4 −0.084, M5 +0.029 | **the key control.** With costs off, M's advantage on the discovery series shrinks from +0.143 to +0.057 and VNINDEX flips negative → **roughly 60% of M's edge on M1 is saved cost, not better timing**. Nothing here is killed by costs (not kill-type 2); the effect is simply small |
| **FAST lag (fill at the decision close, #014's own convention)** | ΔS: M1 +0.153, M2 −0.051, M3 +0.000, M4 −0.108, M5 +0.088 | same picture, same split |
| **B5 SMA 150/200/250** | M1 M: 0.956 / 0.896 / 0.834 — M > D at all three. M4 ETH M: 0.625 / 0.640 / 0.513 — M < D at all three. M5 SPY M: 0.797 / 0.795 / 0.803 — M ≥ D at all three | the split is not an SMA200 artifact; it holds across the parameter band on both sides |
| **B6 per-year** | M beats D in 5/11 years (E1VFVN30), 12/23 (VNINDEX), 4/9 (BTC), 4/9 (ETH), **16/34 (SPY)**. Neither arm beats hold often: D 6/34 and M 6/34 years on SPY | M vs D is a **coin flip year by year** on every market. That is what "inside the noise" looks like in the time domain |
| **B7 turnover** | switches/yr D→M: 6.53→1.45 (E1VFVN30), 6.07→1.76 (VNINDEX), 7.64→2.47 (BTC), 6.47→2.00 (ETH), 6.44→1.31 (SPY); T+2 blocked 7 (M1) and 14 (M2) sells on the daily book, **0 on the monthly book** | the operational case for M is unambiguous and is the one thing this campaign proves: **4–5× fewer decisions, 3–5× less cost, and the VN T+2 constraint stops binding entirely** |
| **B9 phase-conditioning (crypto, `alpha_lib` shift-1 labels)** | BTC D by `btc_state`: up 1.28 / down 0.22 / side −0.77. BTC M: up 1.13 / down 0.08 / side **+0.02**. By halving band the picture is phase-split: M **better** in H06-18@2024 (0.95 vs D 0.79) and H18-24@2020 (−1.82 vs −2.36), M **much worse** in H24-36@2024 (−2.21 vs D +1.14) and H06-18@2020 (1.71 vs 1.93) | M's only structural win on crypto is the *sideways* regime (it stops churning) — exactly the mechanism — but it gives back more in the down-legs it exits late. Phase-local, n≈1-2 cycles → **forward-only, never validated from backtest** |
| **B10 PERP book (rule 7d)** | HL funding 12.8%/yr on every long day and on the perp hold: BTC D 0.786→0.632, M 0.739→0.588 (Δ −0.044, sign kept); ETH D 0.719→0.613, M 0.640→0.533 (Δ −0.080, sign kept); perp hold 0.470 / 0.412 | the frozen PERP sign check **holds**. Funding costs both overlay arms ~0.11-0.15 Sharpe and hold ~0.20 — it does not change the M-vs-D conclusion |
| **B11 DSR** (n_trials = 270 cells actually run = the declared 9 × 30 budget) | M books: E1VFVN30 **0.958**, SPY **0.996**, VNINDEX 0.937, BTC 0.843, ETH 0.759 (SR0 = 0.0207) | DSR here asks "does this book have *any* edge after 270 trials", **not** "is M better than D". Two clear, two marginal, one fails — consistent with the overlay being real and the cadence choice being second-order |

## 6. ALTERNATE SERIES (same market as a primary; reported in full, no verdict role)

| id | series | window | S(D) | S(M) | ann D → M | DD D → M | sw D → M | T1 D | T1 M |
|---|---|---|---|---|---|---|---|---|---|
| A1 | **VN30 index** | 13.63 yr | 0.581 | **0.631** | 7.43 → 8.48 | **−39.75 → −23.75** | 83 → 24 | **✗** | **✓** |
| A2 | VN30F1M futures | 8.13 yr | 0.631 | **0.709** | 8.85 → 10.47 | −19.99 → −19.41 | 65 → 12 | ✓ | ✓ |
| A3 | QQQ | 26.64 yr | 0.607 | 0.588 | 9.32 → 9.39 | −42.02 → −43.69 | 193 → 45 | ✓ | ✓ |
| A4 | ^GSPC | 55.91 yr | 0.675 | 0.665 | 7.15 → 7.57 | **−23.37 → −33.24** | 373 → 81 | ✓ | ✓ |

**A1 is the most interesting line in the campaign.** `vn-etf-overlay` §5 called the 13.6-year
VN30 **index** overlay "the strongest disconfirming evidence in this campaign" because the
daily book **fails T1** there (H1 maxDD **−34.87%** against buy-and-hold's **−28.78%** in the same
half — measured here, and identical to the number that campaign quoted — the 2013-2016 chop). The
month-end cadence **repairs it**: T1 ✓, H1 maxDD −23.75%, full-sample maxDD −39.75% → −23.75%,
Sharpe 0.581 → 0.631, 83 → 24 switches. `out_forensics.txt` shows why: the daily book's worst
drawdown is a **2.4-year grind, 2018-04-09 → 2020-08-26**, i.e. it kept bleeding by whipsaw
long after the market bottomed, while the month-end book took **one clean 7-week hit
(2018-04-09 → 2018-05-28)** and was done. The same pattern holds on E1VFVN30 (D −38.03% over
2018-04→2020-08 vs M −23.32% over 2018-04→2018-05).

**A4 is the counterweight**, and it is bigger: 56 years, and M's all-time worst drawdown is
1987 at −33.24% against D's 2022 at −23.37%.

## 7. WHAT I AM NOT CLAIMING

1. **Not "monthly is better".** The pre-registered rule says NOT-ADOPTED; C-d fails and C-e is
   inconclusive. #014 keeps its daily cadence.
2. **Not "monthly is worse".** C-a, C-b, C-c and C-f all passed. On five of nine series M is
   ≥ D on Sharpe *and* on return with 3-5× less trading. The claim that fails is narrow.
3. **Not a Sharpe result anywhere except M1.** On 4/5 primary markets the M−D difference is
   inside the delay band of the same book (§4). Read those cells as "no difference".
4. **The equity-vs-crypto split is POST-HOC.** It was not in the frozen design; it is reported
   because it is the honest description of where C-d failed, and because it has a stated
   mechanism (bear-market speed) and a matching independent-era counterexample (1987). It has
   effective n ≈ 2 asset families and must be re-registered before it is believed.
5. **Not five independent draws.** M1 and A1/A2 are the same underlying; M1 and M2 are one
   country; M3 and M4 are two correlated crypto majors; M5/A3/A4 are one market. Effective
   n ≈ **3**.
6. **Not a claim about the ±2% band variant.** `MB` produced the single best number in the
   campaign (E1VFVN30 0.975, SPY 0.832, QQQ maxDD −38.23%) and is **excluded from every
   criterion by PREREG §6**. Price hysteresis stacking on time hysteresis is the obvious next
   pre-registration, not a result of this one.
7. **Not applicable to michu's live venue.** Nothing here touches config, capital, the paper
   track or the live unit, and the crypto evidence points the *wrong* way for HL.

## 8. PROPOSED REGISTRY / GRAVEYARD LINES (PM to adjudicate)

- **`trend-overlay #014`** — append: *the DAILY decision cadence is confirmed as the registered
  one. A month-end cadence was pre-registered across 5 markets / 9 series and returned
  **NOT-ADOPTED** (C-d), C-e inconclusive. Independent-era test (^GSPC 1970-1993, 22.4 yr,
  no overlap): daily 0.680 / −18.58% beats month-end 0.576 / −33.24%; the monthly clock held
  through Black Monday (1987-10-19, −20.47% in one day) while the daily clock was already
  flat.*
- **New mechanism fact (both directions measured):** *monthly sampling removes 100% of ≤5-bar
  whipsaw stints on equity indices and cuts cost 3-5×, and pays for it with up-to-21-session
  exit latency. The trade is roughly a wash and its sign follows bear-market SPEED: equity
  ΔSharpe median +0.038 / Δann +0.96 pp; crypto −0.063 / −4.25 pp. Do not slow the clock on
  crypto.*
- **Amend the `vn-etf-overlay` line:** *its flagged VN30-index T1 failure is cadence-specific —
  the month-end book passes T1 on the same 13.63-year window (maxDD −39.75% → −23.75%). The
  daily book's failure there is a 2.4-year whipsaw grind (2018-04 → 2020-08), not a bear
  market.*
- **Graveyard:** no new corpse. `calendar/seasonality (KILL type 4)` is **not** extended by
  this campaign: C-g explicitly cleared the month-end date on 5/5 primaries (0/5 above the
  90th percentile of a 21-phase calendar-free control). What failed is a cadence, not a
  calendar bet.
- **New AGENDA candidate (needs its own PREREG):** `MB` — ±2% price band **on top of** a slow
  clock, cross-market, with the same offset and phase controls. Trigger: §7-6.

## 9. DISCLOSURES

1. **The PREREG was amended five times, all BEFORE any signal / position / P&L computation on
   any series**, and all disclosed here: (a) added the US fetch fallback; (b) replaced the US
   transport after Yahoo returned HTTP 429 to this host on every direct call and stooq answered
   `Access denied` behind its proof-of-work gate; (c) renamed the band cadence `M2` → `MB` so it
   could not be confused with market **M2** = VNINDEX; (d) froze the common evaluation window
   rule in §5.3; (e) added the LONG-stint diagnostic to B7 and the B-ERA fallback window. The
   final file (sha above) is the one `harness.py` implements and the one the run was read
   against. Only §11's disclosed prior knowledge (the `vn-etf-overlay` post-hoc numbers) was
   known in advance; **no SMA, signal, cadence, position or P&L was computed on any series
   before the freeze.**
2. **Data sources.** SPY/QQQ from stockanalysis.com adjusted close, **cross-checked in the run**
   against the completely independent stooq ingest in `data_store/stock/`: daily-return
   correlation **1.000000** (SPY, 2,511 common bars, max diff 2.5e-4) and **0.999998** (QQQ).
   BTC/ETH fetched from Binance spot back to 2017-08-17 (the local store starts 2020-01-01 and
   contains none of the 2018 bear) and are **bit-identical to `data_store/binance/` on all
   2,429 / 3,296 overlapping bars** (max relative difference 0.000e+00). ^GSPC came from Yahoo
   chart v8 through the `r.jina.ai` proxy, which failed 7 consecutive times before succeeding
   with an `x-no-cache` header; that header is now in `fetch_us.py`. VN series read-only from
   `data_store/stock_vn` + `vn_futures` (snapshot refreshed 2026-09-02; a future refresh
   overwrites history, so these numbers are a snapshot).
3. **Reproduction of the previous campaign.** M1 `D` = Sharpe 0.753 / ann 10.81% / maxDD
   −38.03% / 63 switches — identical to `vn-etf-overlay` L1 to every published digit; hold ann
   13.70% vs its 13.71%. The 1-bar difference (n = 2,432 here vs 2,431 there) comes from this
   campaign's common-window rule (PREREG §5.3) starting at `warm0` instead of `warm0+1`, and is
   worth < 0.001 Sharpe. The disclosed post-hoc reproduces at **0.896 vs 0.898**.
4. **Zero-volume bars dropped** before any computation: E1VFVN30 24, VNINDEX 2, VN30 2,
   ^GSPC 1; zero elsewhere.
5. **Known display bug in `out_run.txt`, no effect on any number:** the B7 table's last column
   is headed `flat before 1st` and prints 0 for every row because it reads a key renamed before
   the run. The real values are in `results.csv` — `bars_to_first_decision` is 0 for D/W and
   1-27 for M (E1VFVN30 10, VNINDEX 5, SPY 11, BTC/ETH 27, ^GSPC 12), i.e. the slow cadences sit
   flat for at most 27 of 2,432-14,089 bars at the very start. No criterion reads that column.
6. **Post-hoc slices, both labelled in place and excluded from the verdict:** the equity-vs-
   crypto grouping (§2) and the equity-only recount of C-e (§3.1).
7. **`Mk20` clipping**, declared in PREREG §5.2 and measured in the run: 28 (E1VFVN30), 47
   (VNINDEX), 50 (SPY), 79 (^GSPC), 30 (VN30), 21 (VN30F1M), 41 (QQQ), 2 (BTC/ETH) months had
   fewer than 20 sessions and were clipped to the month's last session. Mk01/Mk05/Mk10 were
   clipped 0-1 times and are the clean anchors.
8. **Declared biases, unchanged from PREREG §4 and repeated here because they touch every
   return number:** cash pays **0%** while flat (over 1970-2026 US that is a large penalty on
   both overlay arms — identical for M and D, so the M−D read is unaffected); ^GSPC, VNINDEX and
   VN30 are **price** indices whose hold benchmark omits dividends (biases *in the overlay's
   favour* on those three); SPY/QQQ/E1VFVN30 are total-return-adjusted series.
9. **`forensics.py` is a post-TEST diagnostic** that adds no look and changes no verdict; it
   rebuilds books with the frozen harness code and reproduces `results.csv` exactly (B-ERA
   D 0.680 / M 0.576, M1 D 0.753 / M 0.896, etc.) before locating drawdowns in calendar time.
10. **Files written:** only inside `research/monthend-overlay-2026-09/`, plus one line appended
    to `.gitignore` for this campaign's scratch. Nothing written to `data_store/`, `hlbot/`,
    `configs/`. No commit, no order, no deploy.

---

## 10. CHO NGƯỜI GIAO DỊCH TAY (tiếng Việt — phần dành cho chủ tài khoản)

**Kết luận một câu:** biến thể "chỉ xem tín hiệu vào phiên cuối tháng" mà campaign trước tình cờ
tìm thấy trên E1VFVN30 **KHÔNG được duyệt** — nó không vượt qua bài kiểm tra đóng băng khi chạy
trên 5 thị trường. **Luật gốc (xem mỗi phiên) vẫn là luật chính thức.**

**Nhưng số liệu không hề vô nghĩa — nó chia làm hai nửa rất rõ:**

- **Trên chứng khoán (VN và Mỹ): xem cuối tháng ngang bằng hoặc tốt hơn xem hằng ngày, với số
  lần mua-bán ít hơn 4-5 lần.**
  - E1VFVN30 (9,65 năm): Sharpe **0,896 vs 0,753**, lợi nhuận **13,56%/năm vs 10,81%** (mua-giữ
    13,70%), sụt tối đa **−23,3% vs −38,0%**, **14 lần đảo lệnh thay vì 63**. Quy ra tiền:
    10 triệu thành **34,1 triệu** (cuối tháng) vs **26,9 triệu** (hằng ngày) vs 34,5 triệu (cứ ôm).
    Nghĩa là nhịp tháng **lấy lại gần hết khoản "phí bảo hiểm" 2,9pp/năm** mà campaign trước phải trả.
  - **VN30 (13,63 năm) — điểm đáng chú ý nhất:** campaign trước ghi nhận đây là bằng chứng phản
    bác mạnh nhất, vì luật hằng ngày **trượt** bài kiểm tra sụt-giảm ở nửa đầu (giai đoạn đi ngang
    2013-2016 vằm nát nó). Nhịp tháng **sửa được lỗi đó**: đạt T1, sụt tối đa **−39,8% → −23,8%**,
    83 → 24 lần đảo lệnh. Lý do rất cụ thể: cú sụt tệ nhất của bản hằng ngày là một **cuộc bào mòn
    kéo dài 2,4 năm (04/2018 → 08/2020)** vì cưa qua cưa lại, trong khi bản cuối tháng chỉ ăn
    **một cú 7 tuần (04/2018 → 05/2018)** rồi thôi.
  - VN30F1M (phái sinh): 0,709 vs 0,631, 12 vs 65 lần đảo lệnh. SPY (32,8 năm Mỹ): 0,795 vs 0,757.
  - **T+2 hết làm phiền:** bản hằng ngày bị chặn bán 7 lần (E1VFVN30) và 14 lần (VNINDEX) vì chưa
    đủ T+2; bản cuối tháng bị chặn **0 lần**.

- **Trên tiền mã hoá: xem cuối tháng THUA rõ.** BTC mất **2,6 điểm %/năm** và sụt sâu hơn
  (−62,3% vs −54,2%); ETH mất **5,9 điểm %/năm**. Lý do: gấu crypto đi rất nhanh, đồng hồ 1 tháng
  không kịp quay đầu. **Đừng áp nhịp tháng cho crypto.**

**Vì sao vẫn là "không duyệt", dù phần chứng khoán đẹp?** Ba lý do thật, không phải thủ tục:
1. **Bài kiểm tra thời kỳ độc lập nói ngược.** Chạy trên S&P 500 giai đoạn **1970-1993** (22,4 năm,
   không dính bất kỳ dữ liệu nào khác của campaign): xem hằng ngày **Sharpe 0,680, sụt −18,6%**;
   xem cuối tháng **0,576, sụt −33,2%**. Cụ thể hơn: **ngày Thứ Hai Đen 19/10/1987, bản cuối tháng
   đang ôm hàng và mất −20,5% trong một phiên, còn bản hằng ngày đã đứng ngoài từ trước.**
2. **Ở 4/5 thị trường, chênh lệch giữa hai bản nhỏ hơn nhiễu.** Chỉ cần dời ngày khớp lệnh 1-5
   phiên là Sharpe đã dao động rộng hơn cả khoảng cách giữa hai bản. Chỉ trên đúng E1VFVN30 —
   thị trường mà biến thể này được *phát hiện* — chênh lệch mới vượt được nhiễu. Đó chính là dấu
   hiệu điển hình của một hiệu ứng gắn với một cửa sổ dữ liệu.
3. **Khoảng 60% lợi thế trên E1VFVN30 là tiền phí tiết kiệm được, không phải canh đúng hơn.** Khi
   tắt hết phí, chênh lệch tụt từ +0,143 xuống +0,057.

**Vậy thực tế nên làm gì (ý kiến trung thực, không phải khuyến nghị đầu tư):**
- **Giữ luật đã đăng ký: xem VN30 mỗi phiên sau 14:45, đóng cửa trên/dưới SMA200.** Đó là bản duy
  nhất đã qua đủ cửa.
- Nếu bạn **không đủ thời gian/kiên nhẫn để theo hằng ngày**, chuyển sang **xem một lần vào phiên
  cuối tháng, khớp phiên đầu tháng sau** là một **đơn giản hoá hợp lý và có bằng chứng ủng hộ trên
  lịch sử VN** — nhưng phải biết rõ cái giá: **bạn sẽ ngồi trọn một cú sập nhanh kiểu 1987 hoặc
  kiểu tháng 1-3/2026.** Campaign này **không chứng minh được** nó tốt hơn nói chung.
- **Tuyệt đối không dùng nhịp tháng cho BTC/ETH.**

**⚠️ Trạng thái hiện tại — đọc kỹ, vì hai luật đang lệch pha nhau (bar cuối VN 2026-08-28):**

| mã | giá 28/08 | SMA200 | luật HẰNG NGÀY | quyết định cuối T7 (31/07) | quyết định cuối T8 (28/08) |
|---|---|---|---|---|---|
| **VN30** | 1.982,96 | 1.955,66 | **LONG** (+1,40%, từ 26/08) | 1.872,07 < 1.956,61 → **FLAT** | 1.982,96 > 1.955,66 → **LONG** |
| **E1VFVN30** | 35.670 | 34.851 | **LONG** (+2,35%, từ 24/08) | 33.700 < 34.824 → **FLAT** | 35.670 > 34.851 → **LONG** |
| VNINDEX | 1.832,12 | 1.781,83 | LONG (+2,82%) | 1.735,78 < 1.772,75 → FLAT | 1.832,12 > 1.781,83 → LONG |
| VN30F1M | 1.981,50 | 1.956,01 | LONG (+1,30%) | 1.875,00 < 1.956,72 → FLAT | 1.981,50 > 1.956,01 → LONG |
| BTC / ETH / SPY / QQQ / S&P500 | — | — | LONG | (31/08) LONG | LONG |

Đọc bảng này như sau: **suốt tháng 8, bản-cuối-tháng đứng ngoài** (vì cuối tháng 7 thị trường VN
còn dưới SMA200) trong khi **bản hằng ngày đã vào lệnh từ 24-26/08**. Đến phiên cuối tháng 8 —
**là 28/08, vì 31/8-2/9 nghỉ lễ 2/9** — bản-cuối-tháng mới đọc tín hiệu và **cũng thành LONG**,
tức là **sẽ mua ở phiên đầu tháng 9**. Đây đúng là loại chênh lệch tối đa-một-tháng mà nhịp
tháng phải chấp nhận, và cũng là lý do bảng `current_state.csv` do harness sinh ra vẫn ghi
`state_monthly = FLAT`: nó cố tình chỉ lấy phiên cuối tháng **đã chắc chắn hoàn tất** (31/07) và
bỏ qua tháng cuối cùng có thể còn dang dở.

**Nếu 31/8 hoá ra vẫn là phiên giao dịch** (dữ liệu không phân biệt được nghỉ lễ với nhà cung cấp
trễ) thì quyết định cuối tháng 8 phải đọc lại bằng giá đóng cửa 31/8 — **hãy tự kiểm tra bảng giá
trước khi làm gì.**

**⚠️ Hai chỗ cần tự kiểm tra:**
- **Dữ liệu VN dừng ở 2026-08-28**; các phiên 31/8-2/9 không có trong kho (nghỉ lễ 2/9 hoặc nhà
  cung cấp trễ — không phân biệt được từ dữ liệu). Phải mở bảng giá kiểm tra lại trước khi dùng
  bất kỳ con số nào ở trên.
- **Mọi con số ở đây tính với lãi tiền mặt = 0%.** Nếu bạn để tiền chờ trong tài khoản có lãi,
  cả hai bản đều tốt hơn số ghi ở đây, và bản nào ngồi ngoài nhiều hơn sẽ được lợi hơn.
