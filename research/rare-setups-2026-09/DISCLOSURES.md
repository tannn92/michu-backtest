# DISCLOSURES — `rare-setups-2026-09`

Every departure from the frozen `PREREG.md`
(`efdbb52ebae1a430576c8091ddf4abd56d1ca68c2367d2ea6d4a169d2e13ec48`), and every judgement call
a reader needs in order to discount a number. **Material: D1, D4, D5.**

---

**D1 — POWER UNIVERSE EXPANDED FROM 8 TO 73 SYMBOLS (material).** PREREG §1 froze 8 symbols.
After the detectors were coded and **before any hypothesis number was computed**, a pure rarity
count (`scratch/count.py`) showed the frozen setups fire **0.39-1.12 times per year per symbol**
against the 2-15 design target — 20-60 pooled trades per half, i.e. no power at all. The power
pool was therefore widened to **every Binance USDⓈ-M USDT perpetual onboarded ≤ 2021-06-01 and
still TRADING (73 symbols)**, fetched by `fetch_universe.py`. **No setup definition, exit, null,
bar criterion, split or cost assumption changed.** The frozen GATE universe for B4 is still
BTC/ETH/SOL/XRP and is reported on its own (FINDINGS §K).
*Survivorship:* all 73 are alive today, so the pool is survivorship-biased upward. The bias hits
the book and its matched nulls **identically** (both draw from the same 73 symbols), so it
inflates the *level* of every expectancy and leaves the *lift* — the quantity the bar is written
on — largely protected. Levels are not quotable as tradable returns.

**D2 — B4 IS UNSCOREABLE AS FROZEN.** B4 asked for ≥3 of 4 majors with n ≥ 15 each. At 0.4-3
trades/yr/symbol the majors give **1-33 trades over 6.7 years** per setup. B4 is therefore read
as (i) the pooled-majors sub-book (FINDINGS §K), marked "unscoreable" where n < 15, and (ii) a
**cluster bootstrap over symbols** (`cboot`, 500 resamples of the symbol list) reported next to
the trade-level bootstrap everywhere. Where §K *does* pass at n ≥ 15 the result is not read as
support: S1 1d's majors sub-book posts a +2.43R lift on 20 trades while the pooled book is
−0.17R, which is a demonstration that B4 at this n is noise, not a gate.

**D3 — FUNDING BOOKED FROM BINANCE, NOT HL.** PREREG §1 specified HL-first with a Binance×2
stand-in pre-2023. Hyperliquid lists only a handful of the 73 symbols, and the klines being
backtested are Binance's, so funding is booked as **Binance's own funding rate for every symbol
over the whole window** — the cost actually matched to the venue whose prices are used. Funding
is 3-108 bps per trade (FINDINGS §F) and is applied identically to book and null. An HL book
would pay roughly **2×** (`h08-funding-spread-2026-08`); that is a noted stress, not a run.

**D4 — B3 (RARITY) READ AS TWO SEPARATE CRITERIA (material).** B3 was frozen as
`2 ≤ trades/yr/symbol ≤ 15`. Nine of ten cells come in **below 2** — they over-satisfy the
owner's requirement ("ít lệnh") and under-satisfy the statistician's power floor. B3 is therefore
split and reported as **B3a (≤ 15: the owner's requirement — 10/10 pass)** and **B3b (≥ 2: the
power floor — 1/10 passes, S4)**. A B3b failure is treated as a **power caveat**, consistent with
the frozen rule "TEST n < 15 → PARKED (n-blocked), never KILL", and never as evidence against a
setup. This is a PREREG drafting fault, disclosed rather than quietly re-read.

**D5 — THE RUN WAS EXECUTED TWICE; RUN 1 WAS SEEN (material).** Run 1 completed the whole result
set. Two defects were then found, neither touching the hypothesis:
(i) the frozen Donchian grid topped out at **400 bars**, so the trade-count match for these rare
setups never landed (S1 4h: 266 book trades vs 1026 control trades) — the grid was re-expressed
in **days** and extended to 700 days;
(ii) the §E entry-bracket table in `report.py` aggregated across pools *and* all five fee levels,
printing numbers that were not the bracket at all.
Run 2 additionally (iii) made every random draw deterministic in `(cell, exit, period, null,
symbol)` via `harness.rng_for`, so adding or removing a control can no longer shift any other
number, and (iv) added two diagnostics: the book-vs-null **stop width** (`rpct`/`N2_rpct`) and
the majors-only table.
**Nothing about the setups, exits, nulls, bar, split, costs or universe changed between runs.**
The book's own numbers are deterministic and identical across both runs; null means moved in the
third decimal (200-draw Monte-Carlo). **No verdict flipped**: the nearest thing to a flip is
S2 1d's TRAIN lift CI lower bound moving −0.046 → −0.042, still below zero. Run 1's full log is
kept at `scratch/out_run1_peek.txt` and `scratch/results_run1.csv` so the peek is auditable.

**D6 — S4 USES THE CAMPAIGN'S GENERIC STOP, NOT WYCKOFF'S.** Declared in advance in PREREG §2 and
repeated because it matters: the literature stop for a Spring is the spring low; this campaign
uses `min(low, 10 days) − 0.35×ATR` for S4 so that the null can carry the **same R units**. On
daily bars the two nearly coincide (the spring low usually *is* the 10-day low).

**D7 — A TRADE BELONGS TO THE HALF ITS ENTRY FALLS IN.** A trade entered 2023-12-20 and exited in
March 2024 is a TRAIN trade using TEST-window prices for its exit. Standard for trade books, no
look-ahead, but it means the halves are not disjoint on the exit leg.

**D8 — NULL DRAWS MAY OVERLAP IN TIME; BOOK TRADES MAY NOT.** The book holds one position at a
time per symbol and drops signals that arrive while a trade is open (`dropped_overlap` in
`results.csv`). A null draw's n entries are independent and may overlap. Across 200 draws this
affects the variance of the null, not its mean.

**D9 — HARD CAP 250 BARS (E1/E2) AND END-OF-SERIES TRUNCATION.** Both are reported per cell
(`exit_time`, `exit_eos`). End-of-series truncation runs 0-14% of trades (worst: S2, whose holds
are the longest at 110 bars on 4h).

**D10 — REDUNDANCY RATIO HAS A DEAD BAND (rule 7k).** The G2g ratio is only printed where the
book's own gap is positive **and** the count match landed within 50%; everything else prints
`no: gap<=0 (7k)` or `no: count unmatched`. One surviving cell is still degenerate and is *not*
read as redundancy: S6 TRAIN shows a ratio of 27.2 because the book's gap there is +0.005R — a
gap inside the dead band, i.e. nothing to score.

**D11 — S5f COVERS THE WHOLE WINDOW, NOT JUST 2023+.** PREREG §2 expected the funding z-score to
exist only from 2023-05 (HL). With Binance funding it exists from each symbol's listing, so the
funding-gated capitulation cell is computed over the full sample (n = 103 at z ≤ −1, n = 58 at
z ≤ −2). A strengthening of the declared test, not a weakening.

**D12 — THE SHIPPED MODULE IS VERIFIED AGAINST THE RESEARCH DETECTORS.**
`scratch/verify_shim.py` compares `hlbot/signals/rare_setups.py` against `setups.py` on the full
cached dataset: **730 (symbol × timeframe × setup) comparisons, 0 mismatches.** The two are the
same detector.

**D13 — WHAT WAS NOT RUN.** No Tier-2 engine run, no config, no maker/limit fill study beyond the
frozen 7i bracket, no L2/dwell fill model, no G4 independent repro. The ceiling for anything in
this campaign is **PARKED**; nothing here is `PROMISING`, `VALIDATED` or deployable.
