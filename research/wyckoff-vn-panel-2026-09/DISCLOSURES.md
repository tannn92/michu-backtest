# DISCLOSURES — `wyckoff-vn-panel-2026-09`

Protocol log. Everything that a QA re-runner would otherwise have to discover by reading code.
PREREG.md frozen 2026-09-03T01:25:49Z, sha256
`2ee883d4058c63ec954ceff3b0bf5a4bf6c4d41386dc63a07bd14b52049a15f0` (`shasum -c` re-verified
after the run). TEST executed **once**; stdout = `out_run.txt` verbatim.

## 1. What was inherited with ZERO edits
* `research/wyckoff_swing_test.py` — detector (`indicators`, `build_flags`, `find_setup`) and
  every frozen constant. Not opened for writing at any point in this campaign.
* `research/vn-graveyard-transfer-2026-09/vn_store.py` — the VN panel builder. Rebuilt into
  this campaign's scratch and it reproduced the parent campaign's panel exactly
  (1,608 symbols × 5,636 sessions, 18% of series ending early).

## 2. The ADAPTER — what is genuinely new code, and how it is validated
`harness.py::vn_walk()` is a port of `wst.simulate()` carrying three VN rules the crypto
simulator does not model (PREREG §6): asymmetric buy/sell costs, the T+2/T+3 settlement
lock, and price-limit BUY/SELL blocks.

**Validation (PREREG §6E abort-check):** run in CRYPTO-PARITY MODE (6.5 bps symmetric,
settlement OFF, limits OFF) the port must return a bit-identical trade list to
`wst.simulate()` on a seeded 300-symbol sample. Result printed in `out_run.txt`.
The port was NOT allowed to differ in any other respect; a mismatch aborts the campaign.

**Structural change accepted for performance (declared, behaviour-neutral):** `find_setup()`
is a PURE function of `(t, F)` — it never reads position state — so the harness precomputes
`plans[t]` for every bar once per symbol instead of calling it inside the walk. The parity
check covers exactly this: identical trades prove the precompute is behaviour-neutral.

## 3. Declared deviations from the inherited campaigns
1. **Bar universe = REAL PRINTS ONLY.** The crypto loader drops interior halt rows
   (`pristine_test.load_panel_symbol`: `df = df[df["trades"] > 0]`). The VN analog is
   `panel["traded"] == True`. Sessions the panel fills (ffilled close, vol 0, H=L=C) are
   dropped. Keeping them would manufacture fake `volume < vol_ma` LPS bars — i.e. it would
   silently redefine the detector.
2. **`sma200` and the 30-bar liquidity median are computed on the real-bar index**, so
   "200 bars" means 200 traded sessions, not 200 calendar sessions. Same convention as the
   crypto panels (which also have missing days).
3. **Phase lens.** `alpha_lib.halving_band` / `btc_state` are crypto labels and do not apply.
   Substituted a priori (PREREG §7) with a VNINDEX 200-session state and calendar eras, with
   the same shift-1 discipline (checklist 7a). `alpha_lib.phase_stats` takes a daily pnl
   series and does not apply to an event study — the same deviation `wyckoff-cohorts` declared.
4. **PF is in R units** (inherited from `pristine_test.agg`, and from the `wyckoff-cohorts`
   resolution of this exact ambiguity). `pf_frac_*` is carried in `results.csv` as a
   secondary column and never enters the judgment rule.
5. **Shorts.** VN has no practical single-name shorting, but the PRIMARY book keeps the
   inherited convention in which S3/S4 shorts compete for the single position slot (running
   S2 alone would change which setups get taken = a redesign). Their execution rules are the
   mirrored VN rules (cover blocked on limit-UP, same settlement lock). A longs-only book is
   reported as the pre-declared leg L6. Shorts never enter any reported metric.
6. **Exit under the settlement lock / limit-down block** is a new rule with no crypto
   counterpart (PREREG §6D): the trigger fires on the inherited scan, but the fill happens at
   the OPEN of the first session on which the stock can actually be sold. This is
   deliberately conservative — it charges the book the gap risk of the lock.

## 4. Known data noise, not corrected
* The panel reports 1.677% of stock-days with a return beyond the exchange band by >2%
  (provider adjustment artifacts / venue mislabels). These can fabricate wide-spread,
  high-volume bars that look like an SOS. Declared as a noise floor.
* 20.3% of panel stock-days are FILLED (no print). They are dropped, so a symbol's frame is
  its own trading history, and a multi-session absence collapses to adjacent bars.
* Positions still open at a series end are marked at the final close (inherited A8) —
  mildly optimistic for delisted names; the frequency is in the exit-reason mix.

## 5. Multiplicity
DECISIVE = **1 look** (PREREG §8). Everything else in `out_run.txt` is either the inherited
report table, a pre-declared battery leg (L1–L9), or one of the 4 pre-declared diagnostics.
No detector parameter was varied. No family was added. No entry/exit rule was invented after
seeing a number.

## 6. Scope
Tier-1 event study. michu has **no VN venue**. No config, no capital, no live change follows
from this campaign under any verdict. Mainnet OFF.

## 7. Execution log (what actually ran, in order)
1. `vn_store.py` rebuild into the campaign scratch — BEFORE the freeze. Printed panel facts
   only (symbol/session/fill/survivorship counts); no Wyckoff number existed yet.
2. Pre-freeze universe counting — BEFORE the freeze, quoted verbatim in PREREG §3/§5
   (1,499 symbols >= 250 real bars; 26.1%/13.2%/6.2% of stock-days clear 1/5/20 ty VND).
   Data facts about the panel, not results of the detector.
3. **Mechanical shakedown** on 12 symbols (scratch script, not in the campaign directory):
   printed ONLY trade COUNTS and the parity flag, deliberately **no performance metric**.
   Purpose: catch a crash before the TEST run.
4. `PREREG.md` frozen + sha256 recorded (2026-09-03T01:25:49Z).
5. `harness.py` run #1 → verdict **PARKED**. **A spec-compliance bug was then found (see §10)
   and the run was repeated.**
6. `g2_extra.py` run #1 (post-TEST, downgrade-only diagnostics) on the run-#1 book.
7. Bug fixed (one line), `harness.py` run #2 → verdict **PARKED** (unchanged);
   `g2_extra.py` run #2. Run-#2 output is the official `out_run.txt` / `out_g2_extra.txt` /
   `results.csv` / `per_event.csv`; run-#1 output is preserved verbatim as `v1_offbyone_*`.

## 8. Post-TEST diagnostics — what is new versus what is a pre-declared leg
Pre-declared in PREREG and therefore part of the TEST: the liquidity ladder (§5/L5), the cost
bracket (L3), the delay leg (L4), the longs-only book (L6), the friction decomposition (L9 —
including the "no settlement lock" leg), the cohort split (L2), the halves (L1), the VNINDEX
lens (L7), the benchmark (L8).
Genuinely NEW in `g2_extra.py`, all downgrade-only: (a) the same book scored in MONEY units
with its own drift-null and crash-strip; (b) the deferred-fill BRACKET (fill at the session
LOW / OPEN / CLOSE); (c) the drift-null for the crypto-execution leg; (d) t-statistics;
(e) the stop-vs-price-band compatibility check. None can turn a FAIL into a PASS.

## 9. Three numbers a QA re-runner should check first
* Parity: `out_run.txt` line "parity sample: 300 symbols, 7695 reference trades,
  mismatching symbols = 0".
* The metric fork: the SAME 182 trades are `expR_net +0.861` (R units, p=0.055 vs the null)
  and `+42.0 bps/trade` (money, **p=0.140**, t=+0.61). A reader who quotes only the first
  number has been misled by the inherited metric.
* The friction fork: `PRIMARY +0.861R` vs `L9_crypto_exec +0.029R` — the expectancy is
  produced by the T+2/T+3 settlement lock, not by the entry.

## 10. THE RE-RUN — full disclosure (protocol-critical, read this before trusting anything)
**What was wrong.** PREREG §4 states, verbatim: *"Assigned at the DECISION bar
t = (entry bar − 1)"* — the convention inherited from `pristine_test.run_symbol`
(`i = pos[entry_date]; t = i - 1`). Run #1's `vn_walk()` used `td = t - 1` where `t` is the
setup-completion bar, i.e. **entry bar − 2**: one bar too early. It affected the CELL label
(A / B1 / B2) and the liquidity value read at the decision bar — i.e. **exactly the axis this
campaign is about**. It was causal in both versions (no look-ahead either way; the buggy
version used strictly older information), so this is a fidelity bug, not a leakage bug.

**What was done.** One line changed (`td = t - 1` → `td = e - 1`, valid for the delay leg too).
Nothing else in the file was touched; no parameter, no bar, no metric. Both runs are kept.

**What I had already seen.** I had seen run #1's full output, including its decisive cell,
before fixing. That is a forking-path exposure and it is disclosed rather than hidden. Three
things bound it: (i) the fix was forced by the frozen text of PREREG §4, not chosen after
looking at a number; (ii) the frozen judgment rule was not touched, and the **verdict is
`PARKED` in both runs, failing on the same criterion (4, sign-consistency of halves)**;
(iii) the correction moved the headline **in the direction that flatters the strategy**
(expR_net +0.817 → +0.861; money +6.6 → +42.0 bps; the 20-ty leg −0.648R → −0.089R), so it
cannot be read as a fix chosen to reach a more negative conclusion. A QA re-runner should
re-derive from `PREREG.md` and expect run #2.

**Diff of the two runs at the decisive cell** (`v1_offbyone_out_run.txt` vs `out_run.txt`):

| | run #1 (buggy, entry−2) | run #2 (spec, entry−1) |
|---|---|---|
| n | 177 | 182 |
| expR_net | +0.817 | +0.861 |
| PF_net (R) | 1.60 | 1.64 |
| money | +6.6 bps | +42.0 bps |
| t(money) | +0.09 | +0.61 |
| null p (R / money) | 0.095 / 0.245 | 0.055 / 0.140 |
| halves | H1 n=20 −2.977 / H2 +1.301 | H1 n=15 −3.568 / H2 +1.259 |
| 20-ty leg | −0.648R / PF_g 0.49 | −0.089R / PF_g 1.11 |
| crypto-exec leg | −0.068R | +0.029R |
| **verdict** | **PARKED** (fails crit. 4) | **PARKED** (fails crit. 4) |

Every qualitative claim in FINDINGS.md holds in both runs; the FINDINGS text quotes run #2
throughout, and the claims that were *stronger* in run #1 (one trade = 3.03x the profit;
20-ty PF_gross 0.49) have been **weakened to the run-#2 values**, not kept at the more
dramatic ones.

## 11. Dead-band boundary (checklist 7e), stated explicitly
The failing half has **n = 15**, exactly the boundary of the declared dead band
("a half with n < 15 is HALF-INCONCLUSIVE"). The verdict does not hinge on it: at n = 15 the
half is a genuine FAIL -> `PARKED`; at n = 14 it would be HALF-INCONCLUSIVE, which PREREG §8
also caps at `PARKED`. Both branches land on the same verdict.
