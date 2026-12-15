# DISCLOSURES — `vn-etf-flow-2026-09`

*Every departure from `PREREG.md` (sha256 `09f9f739…`), with its direction of effect.
Nothing here changes the verdict (KILL); items 1 and 2 change how it must be **labelled**.*

### 1. The kill-type clause was implemented more coarsely than the PREREG wording — MATERIAL
PREREG §8 says kill-type **4** fires when *"A-iii fails (a price-only control reproduces ≥70%)
OR B-i fails **only** against the overlay"*. The harness implemented `if (not A_iii) or (not B_i)`.
Neither literal trigger actually fired:
* A-iii failed as **NOT SCORABLE** (rule 7k: the TEST flow gap is negative, so the control ratio
  has no meaning) — *not* because a price control reproduced ≥70%. In the half where the ratio
  *is* scorable (TRAIN) the price control reproduces **−17%**, i.e. essentially none of it.
* B-i failed against **both** benchmarks, not "only against the overlay".

`verdict.json` therefore records `kill_type [1, 3, 4]`; the **PREREG-literal reading is 1+3**, and
the direct evidence is against 4 (corr(d20, mom20) = **+0.039**; corr(flow state, SMA200 state) =
**−0.102**, agreement 0.44). FINDINGS leads with **KILL 1+3** and prints the machine's 1+3+4 next
to it. Direction: makes the kill *narrower and more precise*, never broader. **PM adjudicates.**

### 2. The cross-section (X1–X4) did not test the hypothesis — BLOCKED-BY-SPECIFICATION
PREREG §7-X1 froze a per-name dose `F20 × w_i / ADV20_i` with `w_i` = the member's share of
trailing-60-session basket turnover (itself a declared substitute for the brief's
mcap-proportional-capped-10% weight, because shares-outstanding is not in the store). `F20` is
the **same multiplier for every name on a given day**, so it cancels out of a *cross-sectional*
ranking, leaving `score_i ∝ ADV60_i / ADV20_i` — a volume-trend variable. Verified in
`out_qa_extra.txt` Q5: rank-corr(score, ADV60/ADV20) = **+1.000**. X1–X4 therefore tested the
*trigger dates* plus a volume-trend ranking, not a per-name dose. They are reported in full and
**no claim is made from them** (the brief's mcap weight has the same defect: `mcap_i/ADV_i` is an
inverse-turnover tilt). A real test needs free-float basket weights × real ETF AUM — the identical
gap `vn-index-add-2026-09` recorded ("cần free-float + trọng số rổ + AUM ETF thật").

### 3. The X-trigger quintile was made point-in-time
PREREG §7-X1 said "top quintile of `d5^ALL`" without naming the pool. An in-sample quintile is
look-ahead, so the harness used a **trailing-250-session 80th percentile**. Direction: strictly
more conservative.

### 4. Seed counts
PREREG froze 200 seeds for the matched null (the brief said ≥50) — 200 used. The cross-section
null uses **60** seeds (compute cost); reported next to its number.

### 5. One control added after the smoke, before any TEST number
`C1 = price control mom20(VN30)>0 book` — the book-level twin of G2(g). Added while the harness
had only ever been run on TRAIN-truncated data (`SMOKE=1`, see item 8), i.e. before a single TEST
number existed. It is a **control**, not a declared trial; it enters the "all cells" DSR pool
(n=17) but not the declared independent count (n=10). It can only make the verdict harsher.

### 6. Data is fresher than the gate; the evaluation end is not
The price store was refreshed to **2026-09-04** during the campaign (the gate asked for
≥2026-08-28). The evaluation window still ends at the frozen **2026-08-28**, the last session on
which the *whole* stack exists (stock-level ADV and stock-level foreign flow both end 2026-08-28).
§9 of `out_run.txt` reports the current flow state through 2026-09-04 for the by-hand section only.

### 7. Calendar intersection
The ETF book runs on `VN30 sessions ∩ E1VFVN30 sessions` = **2 886 of 2 908** (22 sessions in 2016
have no E1VFVN30 print). No price was fabricated on those days; candidate, hold, overlay and every
null share the identical index.

### 8. Smoke runs were TRAIN-only
`SMOKE=1` truncates the window at the frozen split and installs a fake earlier split *inside*
TRAIN, so the harness could be debugged (5 iterations) without reading the TEST half. The TEST
half was computed exactly **once** (`out_run.txt`, 18.7 s, 2026-09-04).

### 9. Spearman without scipy
`scipy` is not installed in `.venv`; the IC is computed as rank-Pearson, which is Spearman by
definition. No effect.

### 10. Oracle decay curve is turnover-confounded
In `out_qa_extra.txt` Q3 the decay is produced by randomly flipping a share `q` of the oracle's
days, which multiplies the switch count — so the curve mixes lost accuracy with added churn cost.
The oracle **levels** (+27.49%/yr at h=21) are the usable ceiling; the slope is not.

### 11. PIT note recorded, not a deviation
2 of the 1 036 E1VFVN30 notices that carry an `effective_date` have `usable_from ==
effective_date` (posted before 14:30 VN on the swap day itself). That is the shipped
`usable_from` rule, not look-ahead. All other 1 034: +1 session (967) or +2 (67).

### 12. Post-run own-null rebuild (Q6), made the reported numbers WORSE for the campaign
The frozen harness scores every cell against the **PRIMARY's** matched null. Two cells that the
FINDINGS quotes (B5, R1) have different exposures and switch counts, so `qa_extra.py` Q6 rebuilds
a null for each at *its own* turnover. Effect: R1's TEST excess falls from +6.31%/yr (borrowed
null) to **+5.53%** and its TRAIN excess from +1.09% to **+0.02%**; B5 moves from "below the
primary's null" to "below its own null by −1.44%/yr in TEST". Both directions are against the
campaign; the frozen bar items are unchanged (they only ever concerned the PRIMARY, which has its
own null by construction).
