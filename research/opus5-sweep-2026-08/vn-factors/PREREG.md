# Pre-registration — Systematic factors on the Vietnam stock market (HOSE)

**Author:** Opus 5 (independent quant, michu sweep 2026-08)
**Written:** 2026-08-26, BEFORE any factor backtest was run.
**Status:** RESEARCH ONLY. No execution path exists. Owner trades VN stocks manually.

Data acquisition (universe fetch) was done before this file; **no factor return was
computed before this file was frozen.** The only numbers I had seen at freeze time were
row counts, date ranges and the exchange/type breakdown of the VCI listing.

---

## 1. Hypotheses under test

VN is an emerging, retail-dominated market (retail ≈ 85-90% of HOSE matched value).
The classic anomalies that have decayed in the US may still pay here.

| # | Factor | Signal | Long leg | Rebalance |
|---|--------|--------|----------|-----------|
| F1 | **Momentum** | cumulative return t−252 → t−21 (12-1, skip last month) | top quintile (winners) | monthly |
| F2 | **Short-term reversal** | cumulative return over trailing 5 trading days | **bottom** quintile (losers) | weekly |
| F3 | **Low volatility** | stdev of daily log returns over trailing 126 days | **bottom** quintile (lowest vol) | monthly |

## 2. The verdict rides on the LONG-ONLY form

There is no practical stock borrow for VN retail. A long-short quintile spread is a paper
number the owner cannot trade. Therefore:

- **Primary, verdict-bearing portfolio** = equal-weighted long leg only, fully invested.
- **Primary benchmark** = **equal-weighted portfolio of the same point-in-time filtered
  universe** ("EW-UNIV"). This is the right benchmark because it is built from the same
  adjusted prices, the same survivorship-treated name set and the same cost model, so it
  nets out (a) the dividend/total-return gap, (b) the small/mid-cap size tilt of an EW
  book, and (c) most of whatever survivorship bias remains.
- **Secondary benchmark** = VN-Index. Reported, but **VN-Index is a PRICE index while our
  portfolio compounds dividend-ADJUSTED prices**; VN dividend yield ≈ 1.5-2 %/yr, so any
  excess vs VN-Index is inflated by roughly that much. Excess vs VN-Index is therefore
  NOT allowed to carry a PASS on its own.
- L/S quintile spread is reported for completeness and comparison to the literature. It
  cannot produce a PASS.

## 3. Universe (point-in-time)

Candidate pool = every VN equity in VCI's listing with `type == STOCK`:
- 405 currently listed on HSX (HOSE), **plus**
- 227 in the `DELISTED` bucket (any venue).

Including the delisted names is the survivorship-bias remediation: VCI serves full price
history for dead tickers (verified — VSP: 2016-01-07 → 2022-07-28, last close 1.1).
Residual bias is disclosed in §8.

At each rebalance date *t*, a name is **eligible** iff:
1. it has ≥ 252 trading days of history ending at *t* (F1, F3); ≥ 126 days for F2;
2. trailing-60-day **median daily turnover** (adjusted close × volume) ≥ **1.0 bn VND**;
3. close at *t* ≥ 1.0 (thousand VND) — excludes sub-1000 VND names where the 10 VND tick
   is >1 % and price limits lock constantly;
4. it actually has a price on *t* (still trading — a delisted name drops out naturally).

From the eligible set, the **universe is the top 100 by trailing-60d median turnover**.
A rebalance is skipped if fewer than 50 names are eligible. Quintile = 20 names.

## 4. VN microstructure — modelled, not hand-waved

These are the reasons a VN factor backtest lies if written like a US one.

**(a) Implementation lag.** Signal uses data through the close of day *t*. The trade fills
at the **close of day t+1**. No same-close execution, no intraday round trips (VN forbids
day-trading a position bought the same day anyway).

**(b) T+2 settlement ("T+2.5").** Shares bought at the close of day *T* settle ~13:00 on
*T+2*, so the earliest sale is the close of *T+2*. Modelled as a hard **minimum holding
period of 2 trading days** on every position; a rebalance that wants to sell an unsettled
name must keep it until it settles. Sensitivity at min-hold = 3.
*Where this really bites:* F2. Weekly reversal with a 5-day hold clears the constraint,
but short-horizon reversal alpha in retail markets concentrates in days 1-2 — which are
**unreachable**. I will therefore measure the reversal alpha decay curve by holding
period (1, 2, 3, 5, 10 days) and report what fraction of the total reversal alpha lives
inside the T+2-blocked window. That number is the honest "cost of T+2.5" for F2.

**(c) ±7 % HOSE daily price limits.** On a limit-locked day you cannot get filled at the
close. Modelled:
- intended **BUY** is refused if the name closed limit-**up** (ret ≥ +6.9 %);
- intended **SELL** is refused if the name closed limit-**down** (ret ≤ −6.9 %);
- refused trades are retried at the next close, up to 3 sessions; then abandoned (a
  refused buy leaves cash in the remaining names; a refused sell keeps the position).
Known false-positive: a large ex-dividend adjustment can print > 7 % on an adjusted
series. Disclosed, not corrected.

**(d) Costs.** VN retail: brokerage ≈ 0.15 % per side; sell side additionally pays the
0.1 % transfer tax. **Primary cost = 0.15 % on buys + 0.25 % on sells**, charged on the
traded notional (one-way turnover × 0.40 % per full rebalance round trip). Sensitivity:
0.10/0.20 (cheap online broker) and 0.20/0.30. Costs are applied to the benchmark's own
turnover too.

**(e) Board lots (100 shares).** Not simulated; quantified arithmetically in FINDINGS.
For a 20-name EW book, lot rounding is a weight error of order (lot notional / sleeve
notional). It is a tracking-noise term, not a return killer, above ~500 m VND of capital.

**(f) Foreign ownership limits.** Irrelevant — the owner is a domestic retail investor.

## 5. Split

Full sample begins at the first date where ≥ 50 names are eligible (post-warmup) and ends
at the last available bar. **TRAIN = first 60 % of the sample by calendar time,
TEST = last 40 %.** Exact dates are a mechanical consequence of the data and are
disclosed in FINDINGS. **TEST is run once, after the TRAIN specification is frozen.**

## 6. PASS / KILL criteria (frozen before any result)

Evaluated on **TEST**, **net of costs**, **with microstructure (b)+(c)**, on the
**primary spec only**, long-only vs **EW-UNIV**.

**F1 Momentum and F2 Reversal — PASS requires ALL of:**
1. annualised excess return vs EW-UNIV > **+3 %/yr**;
2. portfolio Sharpe ≥ EW-UNIV Sharpe **+ 0.20**;
3. TRAIN excess return also positive (sign agreement across the split);
4. excess return positive in ≥ **55 %** of TEST calendar years;
5. maxDD no more than **10 pp** worse than EW-UNIV.

**F3 Low-volatility — the claim is risk-adjusted, so (declared up front) :**
1′. annualised excess return vs EW-UNIV ≥ **−1 %/yr** (return-neutrality is acceptable);
2′. portfolio Sharpe ≥ EW-UNIV Sharpe **+ 0.30**;
3. sign agreement on the *Sharpe gap* across TRAIN/TEST;
4′. Sharpe gap positive in ≥ 55 % of TEST years;
5′. maxDD **strictly shallower** than EW-UNIV.

**KILL** if the primary spec fails ≥ 2 criteria in TEST, or if net excess ≤ 0.
**INCONCLUSIVE** only if exactly one criterion is narrowly missed and all others pass.

## 7. Declared robustness grid (forking-path budget)

The verdict is taken on the **primary** spec above. The following variants are declared
now, run once, and reported as a robustness surface — not as candidates for the verdict.

| axis | primary | variants |
|---|---|---|
| portfolio cut | quintile (20 names) | tercile, decile |
| universe size | top 100 | top 60, top 150 |
| cost | 15/25 bp | 10/20 bp, 20/30 bp |
| F1 lookback | 12-1 | 6-1, 12-0 (no skip) |
| F2 window | 5 d | 10 d, 21 d |
| F2 holding | 5 d | 1, 2, 3, 10 d (1-2 are T+2-illegal; shown to size the constraint) |
| F3 window | 126 d | 63 d, 252 d |
| min-hold | 2 d | 3 d |

Declared total = 3 factors × primary + 22 declared variants. Any additional cut I run
will be logged in FINDINGS' forking-path count. No variant may promote a KILL to a PASS;
a variant that disagrees with the primary is evidence of fragility, reported as such.

## 8. Known limitations, stated before results

- **Residual survivorship.** The `DELISTED` bucket is VCI's, not a true point-in-time
  exchange membership file. Names delisted long ago, renamed, or merged away may be
  missing entirely. Direction of bias: still **optimistic** for long-only. The EW-UNIV
  benchmark absorbs most of it because it is drawn from the same pool.
- **No PIT exchange membership.** "HOSE" is today's HSX list; a name that moved HOSE↔HNX
  ↔UPCOM is treated as one series. The turnover filter keeps this mostly HOSE-shaped.
- **Adjusted prices are back-adjusted with today's factors.** Returns are correct; price
  *levels* in the past are not what was quoted, which is why the ≥1.0 price filter and
  the ±7 % detection carry the caveats noted above.
- **No borrow, no leverage, long-only, fully invested.** Cash drag from refused buys is
  modelled as staying in the remaining names.
- VN-Index is price-return; our book is total-return. See §2.
