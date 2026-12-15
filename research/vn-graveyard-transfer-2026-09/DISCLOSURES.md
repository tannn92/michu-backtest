# DISCLOSURES LOG — `vn-graveyard-transfer-2026-09`

*Protocol artifact, not analysis. Append-only. Everything logged here must be carried into
FINDINGS §DISCLOSURES verbatim. `PREREG.md` is frozen
(sha256 `d3512c999daa68d471c825e8d19aa4c6f63701548f1851fbfa0fcb578b9557a8`, 2026-09-02T10:27:17Z)
and is NOT edited by anything below.*

---

## D-1 · 2026-09-02 · Plumbing smoke run (planned, PREREG §12-3)

`qa_smoke.py <scratch> --relax` on the then-incomplete store (443 usable STOCK symbols).
By construction it printed **no candidate performance number** — only rebalance counts,
book size, turnover, blocked legs, forced liquidations and an equity **sha256** per look,
plus the four simulator checks (NULL / ORACLE / LAG-SHIFT / COST-MONOTONIC) and the
structural gate values (overlaps and rank correlations).

Simulator QA outcome, all four PASS:
NULL random-quintile excess **−0.76%/yr, t = −0.69** (parent campaign measured −0.71%/yr —
independent parity on a different store and a different code path);
ORACLE **+551.7%** CAGR; LAG-SHIFT monotone degrading (+0/+1/+5/+21d);
COST monotone decreasing across the frozen bracket; accounting replication corr **0.9969**.

**No spec, direction, parameter, window or bar was changed as a result.**

## D-2 · 2026-09-02 · ⚠️ ACCIDENTAL PARTIAL PEEK — disclosed, spec unchanged

The end-to-end code-path validation of `harness.py` was deliberately run with **stdout
redirected to a scratch file that was not to be read**, precisely so that no result on the
incomplete store could be seen. The run's *structure* was then inspected with a `grep | cut`
that was intended to show only section headers. **The `cut` width let one column of Section
5 through**, so the following was seen: the **`cheap25` (25 bps RT) TEST excess-vs-EW-UNIV
column, 9 values, one per declared look**, computed on a store that at that moment held 630
of ~1,785 symbols and whose data gate was **FAILING on three of four checks** (symbol count,
manifest still being written, and a broken VNINDEX calendar — see D-3).

Why this is non-evidence and not a spec risk:
* `PREREG.md` was already frozen and hashed **before** the harness existed; the look list,
  the nine directions, every window, the cost bracket, the null design and the pass bars are
  cryptographically fixed and were not touched afterwards.
* the numbers seen are from a **corrupted panel** (D-3), a universe that only forms from
  2020-05, a benchmark drawn from the same partial pool, and a **non-primary** cost column.
* they were **not** recorded, not tabulated, and are not repeated here.

**Commitment carried into phase 2:** nothing in §2, §4, §5, §6, §7, §8 or §9 of the PREREG
may be altered, and no look may be added, dropped or re-signed. If any deviation is
nevertheless required for a technical reason, it is logged here first and reported in
FINDINGS as a disclosed deviation with its justification.

## D-3 · 2026-09-02 · DATA DEFECT found by the gate — escalated, not worked around

`data_store/stock_vn/VNINDEX` — the series used as the **master session calendar**, the
**market benchmark** and the **beta reference** — is currently missing 2004, 2005 and 2006
entirely, and holds 40 sessions in 2003, 1 in 2007 and 1 in 2008. The holes forge four
index "returns" above 15%, including **+499% on 2007-07-23** and **−48.1% on 2008-08-18**.
An earlier snapshot of the same path (VCI provider) held 5,638 contiguous sessions from
2004-01-05, so this is **regression during the in-flight refresh**, not a vendor limit.

Two checks were added to `harness.data_gate` in response — `calendar_integrity`
(the span from the first complete year must be contiguous) and `index_sanity`
(no index session may print |ret| > 15%). These **implement** the data gate the PREREG §3
already declared; they add no hypothesis and relax nothing. Both currently FAIL, which is
the correct outcome: **the TEST is refused.**

## D-4 · 2026-09-02 · Store state at hand-off

Data gate at hand-off (last checked 2026-09-02 ~17:45 local, store still filling at
~+150 symbols/15 min): `symbol_dirs` **FAIL** (803 of ≥1,400), `refresh_finished` **FAIL**
(manifest written seconds ago; 820 rows, 791 ok), `calendar_integrity` **FAIL** (D-3), `index_sanity`
**FAIL** (D-3). Campaign status: **READY-WAITING-DATA**. No TEST has been run; no
`results.csv` exists in this directory; nothing was written to `data_store/`; no commit.

## D-5 · 2026-09-02 · Provider change SSI ← VCI: implementation clarification, no spec change

Coordinator fact: the primary source is now **SSI iBoard**, which **omits each symbol's
non-trading sessions**, where VCI padded them as flat `vol = 0` bars (52-symbol comparison:
26,113 VCI-only rows, 98.5% at `vol = 0`). Left alone, that would give every symbol its own
calendar and would silently distort eligibility, the turnover screen and the limit bands.

`vn_store.build_panel` already reindexed to the VNINDEX calendar and forward-filled close
with `volume = 0` — this is the behaviour **PREREG §3-4 declared**, so no spec moved. One
implementation point is clarified and logged because it changes L6's values against a naive
implementation: **on a FILLED (non-traded) session, high = low = close.** Carrying the
previous bar's H/L forward instead would make `clv10` (PREREG §2-L6) average one stale bar's
shape up to ten times, and would hand `nearhigh252` a high the tape never printed that day.
Setting `H = L = C` routes a filled day into the **already-declared** `H == L → 0.5`
convention, i.e. neutral — the faithful reading of "you could not trade and the price did not
move for you". The panel now also carries a `traded` mask, and the harness reports the filled
share by year and **per look** (`filled_share` in `results.csv`).

**Confound this creates, to be carried into FINDINGS:** a filled session has `ret = 0`, which
**dampens `vol126` and `beta126` for illiquid names**, so L1's low-beta leg and L8's low-vol
half can tilt toward ILLIQUID rather than DEFENSIVE. Measured (per-look `filled_share`) and
probed by the ≥1bn VND turnover screen, gate R1 and the top-60/top-150 variants. On the
near-complete store, **23.9% of all stock-days are filled** — this is not a small term.

## D-6 · 2026-09-02 · Gate hardened, and the one gate that was mis-specified

Added to `harness.data_gate` (all of these IMPLEMENT the PREREG §3 gate; none adds a
hypothesis or relaxes a bar): `refresh_finished` now looks for the writer's
`{"event": "done"}` marker (idle-clock kept only as a fallback); manifests are chosen by
**mtime, not name** (an abandoned `*.vci-partial.jsonl` sorts after the live one);
`calendar_weekday` fails on any weekend bar in the master calendar (a junk Saturday bar
would reindex every symbol onto a session that never existed and then ffill it — silent);
and informational lines for filled share, last session and extreme returns.

**Mis-specification corrected, disclosed:** D-3's trip-wire was written as "no stock session
may move more than 50%", on the reasoning that VN price limits forbid it. Run against the
near-complete store it flagged 91 cells — and inspection showed **none of them is a
scale/splice error**. They are (i) sub-1,000 VND names where one 100-VND tick is a real
+100% return (PSG 300→500, V11 100→200), and (ii) incomplete back-adjustment on the
2007-2010 bonus-issue wave. The threshold was therefore doing a different job than the one it
was written for. It is now split: **`stock_scale_sanity` gates at |ret| > 500% *within the
eligible universe*** (a ×1000 unit error prints ≈ +99,900%; a cell in a name the book can
never hold cannot poison a result) — currently **0 eligible, 2 panel-wide, PASS** — and the
50% count moves to `INFO_extreme_returns`, which is the PREREG §11-6 caveat being measured
rather than assumed: **91 panel-wide, 13 inside the eligible universe, 0 above 100%.**
The 13 are listed in the gate output; all are 2007-2010 bonus-issue adjustment artifacts
except `ACV 2020-01-10 +64%` and **`TCH 2026-08-28 +57%`, which sits on the LAST bar of the
sample and has been reported to the coordinator for a source check.**

## D-7 · 2026-09-02 · Second plumbing smoke on the near-complete store

`qa_smoke.py --relax` re-run after D-5/D-6. Panel: **1,606 usable STOCK symbols ×
5,636 sessions, 2004-01-05 .. 2026-08-28**; 197 monthly rebalances 2009-06-30 .. 2026-08-28,
median universe 100 names. (Note: `--relax` does not in fact reach `Study.universe` /
`Study.elig`, whose thresholds are bound as function defaults at import — so this ran the
**real** PREREG §5 universe spec. A plumbing fact, recorded for accuracy.)

All nine looks and their mirrors build legs and simulate. Simulator QA **4/4 PASS**:
NULL random-quintile excess **−0.75%/yr (sd 2.03%, t = −1.66)** — independent parity with the
parent campaign's −0.71%/yr on a different store and a different code path; ORACLE **+357%**;
LAG-SHIFT monotone degrading; COST monotone decreasing; accounting replication corr
**0.9987** (parent: 0.9983). **No candidate performance number was printed or seen.**
No spec, direction, parameter, window or bar was changed.

## D-8 · 2026-09-02 · TEST executed once, gate 7/7

Coordinator confirmed DATA DONE (1,767/1,785 OK, 0 fail, `{"event":"done","scope":"final",
"patched_vci":324,"verify_pass":true}`). Gate re-run with `--rebuild`: **7/7 PASS**
(`symbol_dirs` 1,770 · done-marker YES · calendar contiguous 2004-2026 · 0 index |ret|>15% ·
0 weekend bars · 0 eligible |ret|>500%). `harness.py all --rebuild` run **once** →
`out_run.txt`, `results.csv` (20 series). Post-TEST diagnostics `g2_extra.py` →
`out_g2_extra.txt` (downgrade-only). `FINDINGS.md` written. PREREG hash re-verified: OK.

Two implementation facts carried into FINDINGS §11: (a) `verdict_for()` auto-checks only
BAR-A's A1+A2 — A3 and A4 were adjudicated by hand from the printed grid and E1, so the
"BAR-A-PASS" strings in `out_run.txt` are A1+A2 verdicts, not full ones; (b) the frozen A4
text compares a stripped daily-excess statistic to a CAGR-difference null — resolved by
measuring the stripped statistic across the same 50 null seeds (E1), which is the
conservative choice against the naive "vs 0" reading.

One post-write correction to FINDINGS (no number changed): the headline first said "5 of 9
looks" show the declared≈null / mirror-negative shape; the clean count is **3** (L2, L5, L7),
with the volatility half-split showing the same shape. Corrected in §0 and §3.
