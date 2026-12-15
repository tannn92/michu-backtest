# PRE-REGISTRATION — Intraday session / time-of-day structure in BTC/ETH (post-ETF)

**Written 2026-08-26, BEFORE running any analysis.** Frozen. Any deviation is logged in
FINDINGS.md under "Deviations from pre-reg".

## Hypothesis

Since US spot BTC ETFs launched (2024-01-11), price-setting flow has migrated into US market
hours. If so, the unconditional drift of BTC/ETH should *decompose unevenly by intraday
session*: the US cash block should carry a disproportionate share of the drift relative to its
share of hours (and of variance). Two tradeable consequences would follow:

- **(A) Session filter** — long only during the favourable session, flat otherwise, may beat
  always-long on a risk-adjusted basis.
- **(B) Execution overlay** — the existing SMA200 daily trend franchise (#014) rebalances at
  some hour; timing those (already-paid-for) switches to a favourable/liquid hour is free.

## What is already KILLED on this project and is NOT being retested

Daily-level calendar and seasonality: day-of-week, month-of-year, halving cycle, US
presidential cycle — all null (`research/calendar-cycle-research.md`,
`research/post-etf-research.md`). The novelty here is **hourly** session structure, never tested.

## Data

- `data_store/binance/{BTC,ETH}/1h` (Binance spot USDT), refreshed 2026-08-26.
- Coverage **2020-01-01 00:00 UTC → 2026-08-26 08:00 UTC**, 58,273 bars/symbol, 32 missing
  (0.05%, Binance outages) — bars are taken as-is, no interpolation.
- `ts` = candle **open** time, UTC. All session membership is by bar-open hour.

## Session definitions — fixed a priori from market structure, NOT scanned

**Partition A — the TradFi clock (exhaustive, disjoint, covers all 24h).** Blocks are defined
in **fixed UTC** and are deliberately padded so that each contains its anchor cash session in
*both* DST regimes; a DST-aware variant is run as a robustness check, not as a second bite.

| block | bar-open hours (UTC) | span | h | market-structure rationale |
|---|---|---|--:|---|
| `ASIA` | 00–07 | 00:00–08:00 | 8 | Tokyo/HK/SG cash 09:00–16:00 JST = 00:00–07:00 UTC (JST has no DST). Contains the 00:00 UTC funding stamp. |
| `EU` | 08–12 | 08:00–13:00 | 5 | London morning, pre-US: 08:00 GMT / 09:00 BST open through the pre-US hour. Contains the 08:00 UTC funding stamp. |
| `US` | 13–20 | 13:00–21:00 | 8 | **The hypothesis carrier.** NYSE cash is 13:30–20:00 UTC under EDT and 14:30–21:00 UTC under EST; the 13:00–21:00 window contains the full cash session year-round. Contains the 16:00 UTC funding stamp. |
| `LATE` | 21–23 | 21:00–24:00 | 3 | After the US cash close, before Asia. |

**Robustness variant A′ (DST-aware):** `US_RTH` = bars whose open falls in `America/New_York`
09:00–16:00 local. Reported alongside `US`; it is the same hypothesis, not a new one.

**Weekend / TradFi-closed.** Crypto trades 24/7, TradFi does not.
- `WKND_CME` (primary): Fri 21:00 UTC → Sun 22:00 UTC — the actual CME/equity-complex closed
  window (CME crypto futures reopen Sunday 18:00 ET).
- `WKND_CAL` (secondary): calendar Saturday + Sunday, UTC.

**Funding hours.** Perp funding stamps at 00:00 / 08:00 / 16:00 UTC. `FUNDING_HR` = the three
bars opening at those hours vs. the other 21.

## Directional hypotheses (stated in advance)

- **H1 (primary, the ETF-flow thesis):** post-ETF, `mean(US) > 0` and `mean(US)` is the largest
  of the four blocks; `US` captures a share of total drift materially above its 8/24 = 33% share
  of hours.
- **H1′ (the equity "overnight drift" analog, OPPOSITE sign):** in US equities the entire drift
  accrues overnight and the cash session is flat/negative. If crypto shows *this* pattern
  instead, it is **not** a confirmation of H1 — it is an unregistered direction found after
  looking, and is held to a strictly higher bar: it must appear in **both** symbols, in **both**
  the pre- and post-ETF periods, and with per-year sign consistency ≥ 5/7 years, before it is
  even called suggestive.
- **H2:** `WKND_CME` mean < weekday mean post-ETF (drift concentrates when TradFi is open).
- **H3:** `FUNDING_HR` returns differ from other hours (mechanical flow around funding).

## Statistical protocol

- Unit of observation = **block return per UTC day**: `prod(1+r_h) − 1` over the block's bars
  on that day. Blocks are disjoint, so observations are non-overlapping.
- Report: mean, annualised mean, std, plain t-stat, **Newey–West HAC t-stat (lag 5)**, and a
  **stationary-bootstrap p-value** (mean block length 10 days, 20,000 resamples) to handle fat
  tails and vol clustering.
- **Multiple testing.** The pre-registered primary family is
  `4 blocks × 2 symbols = 8` tests in the post-ETF period. Holm–Bonferroni at family-wise
  α = 0.05 is applied to that family. Secondary family: `(2 weekend defs + 1 funding) × 2
  symbols = 6`, corrected separately. Any 24-hour scan is **exploratory**, reported in full as
  a grid with Bonferroni-corrected thresholds, and may not be cherry-picked.

## Sample splits

- **PRE-ETF:** 2020-01-01 → 2023-12-31 (4.0 yr).
- **POST-ETF:** 2024-01-11 (first ETF trading day) → 2026-08-26 (2.6 yr).
- **Per-year** table 2020…2026 for both symbols (2026 partial).

## Strategy tests

Faithful vectorised backtest, house convention `pos_{t−1} × ret_t − fee·|Δpos|`.

**Cost model (frozen):** taker 4.5 bps + slippage 2.0 bps = **6.5 bps per crossing**.
A session filter crosses **twice per active day** (in at block open, out at block close) →
2 × 6.5 = 13 bps/day of cost when active.

- **S1 `LONG_US_ONLY`** — long during `US` block, flat otherwise, weekdays only (the flow thesis
  is about TradFi days). Reported **gross** (is there information?) and **net** (is it
  tradeable?), separately and explicitly.
- **S2 `LONG_NON_US`** — the complement (long everything except the `US` block).
- **S3 `HOLD`** — benchmark.
- **S4 execution-overlay (the cheap variant)** — the #014 SMA200 daily long/flat overlay, with
  the daily bar boundary rolled to hour *h* (i.e. "days" run h:00→h:00). Same number of
  switches as the baseline → **zero extra crossings**, only the timing changes. The full 24-hour
  grid is reported; the pre-registered read is *dispersion across h* vs. what noise implies,
  **not** the argmax.

## Decision rule (frozen)

**PASS requires ALL of:**
1. Post-ETF, the hypothesised block's mean is significant at Holm-corrected α = 0.05 in **both**
   BTC and ETH with the **same sign**.
2. Persistence: the effect is also present pre-ETF, **OR** a clean structural-break argument
   (the ETF launch) plus per-year sign consistency in ≥ 2 of the 3 post-ETF years.
3. Tradeability: **net** of 13 bps/day, S1 (or S2) has a higher Sharpe than `HOLD` over the
   post-ETF period for **both** symbols.
4. *Or* the overlay lane (S4) shows a materially better Sharpe/maxDD at a pre-registerable hour,
   consistent across **both** symbols and **both** periods, and larger than the grid's own
   noise dispersion.

**Anything short of this = KILL.** If (1)+(2) hold but (3) fails, the honest verdict is
**"information, not tradeable"** and is recorded as a KILL for deployment purposes.
