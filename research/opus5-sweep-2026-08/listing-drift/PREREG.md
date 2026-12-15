# PRE-REGISTRATION — New-listing drift/decay on Binance USD-M perps

**Written**: 2026-08-26, BEFORE computing any event returns.
**Researcher**: opus5 sweep (independent, skeptical).
**Status at write time**: universe enumerated (684 symbols), daily klines fetching. Zero return
statistics have been looked at.

---

## 1. Hypothesis

Newly listed perp coins have a systematic post-listing return pattern: an initial hype pump then a
multi-week DECAY (unlock/insider distribution + fading attention). If the decay is systematic, a
rules-based diversified SHORT of recently-listed coins carries edge. The competing pattern is
short-horizon momentum continuation in the first days.

**Event-study first, strategy second.** A KILL is a fine outcome.

---

## 2. Event universe (no survivorship bias)

Source: `data.binance.vision` S3 archive listing of `data/futures/um/daily/klines/` enumerates
**every symbol that ever traded** on Binance USD-M, including fully delisted ones. This is the
population, not the survivors. 1012 raw archive symbols.

Filters (declared):
- drop dated futures (symbol contains `_`, e.g. `BTCUSDT_210625`)
- keep **USDT quote only** (a USDC/BUSD twin of the same coin is not an independent listing event)
- drop `TRADIFI_PERPETUAL` (stocks/metals/commodities perps, identified from `exchangeInfo`)

→ 684 candidate symbols; 653 currently in `exchangeInfo`, 31 fully removed (delisted, e.g.
`SRMUSDT`, `COCOSUSDT`, `LUNAUSDT`, `BTCSTUSDT`).

### Day 0
**Day 0 = first UTC day whose daily kline has `volume > 0` AND `trades > 0`.**
PROJECT GOTCHA: Binance serves fake flat candles with `n=0, v=0` both *before* a listing and *after*
a delisting. The volume/trades filter is applied at both ends.

Inclusion:
- require ≥ 10 real trading days after day 0 (anything shorter is not analysable)
- **right-censoring rule (declared)**: if a symbol stops trading (delisted) before the end of an
  event window, the position is closed at the LAST real close and the event is KEPT. Dropping
  censored events would delete exactly the worst decayers → survivorship bias *inside* the window.
  This rule is the whole point of including delisted symbols.
- **re-listing**: a ≥ 30-day interior gap of zero-volume days means delist+relist. The FIRST era's
  start is the event. Count reported.
- **rename/rebase artifacts** (`MATIC`→`POL`, `RNDR`→`RENDER`, `1000X` rebases) can manufacture a
  spurious "new listing". Flagged and reported; a robustness pass excludes flagged symbols.

---

## 3. Return measurement

- Daily close-to-close **log** returns.
- **Entry convention**: event-day-`k` return = `log(close[d_k]) - log(close[d_{k-1}])`. Day-0's own
  candle is NEVER traded (you cannot model a fill at the listing minute). Everything is measured
  from the **close of day 0** onward. This is the tradeable version and it deliberately gives up the
  listing-day pop.
- **Abnormal return** (primary): `r_coin - r_BTC` on the same UTC day (beta = 1 to BTC). A fresh
  listing has no pre-event history, so a beta cannot be estimated; beta = 1 is the only
  assumption-free choice for an alt.
- Robustness benchmarks, both reported, neither used for selection:
  - **raw** (unhedged USDT return)
  - **seasoned-alt index**: equal-weighted mean daily return of all coins that were already listed
    ≥ 90 days on that date. This is the honest control for "are NEW listings worse than OLD ones",
    i.e. it strips the whole-altcoin-market factor rather than just BTC.
- `CAR(k)` = cumulative sum of abnormal log returns from d1..dk.

---

## 4. Aggregation (median-first; means are not trusted alone)

For each event day `k ∈ [1, 60]`:
- **median CAR** across events — PRIMARY. One 10× meme coin destroys a mean.
- **mean CAR** — secondary.
- **95 % bootstrap CI** for both, 10 000 resamples, **resampling EVENTS** (cluster unit = event).
- Additional CI resampling clustered by **listing month** — listings cluster in time, events sharing
  a month are not independent, so the event-level CI is optimistic and the month-clustered CI is the
  one that decides significance.
- fraction of events with `CAR(k) < 0` (short hit rate).

---

## 5. Cohorts (declared a priori)

| cohort | day-0 range | role |
|---|---|---|
| C1 | 2019-09 … 2021-12 | TRAIN (bull + 2021 alt mania) |
| C2 | 2022-01 … 2023-12 | TRAIN (bear + recovery) |
| C3 | 2024-01 … 2025-12 | TRAIN (post-ETF, low-float/high-FDV + meme era) |
| T  | 2026-01 … present | **TEST — held out entirely** |

**Stability criterion**: the sign of median CAR over the primary holding window must agree in
**all three** train cohorts. A sign flip across cohorts ⇒ regime-dependent ⇒ **KILL**.

---

## 6. Declared holding windows (a priori — NO scanning)

Fixed list of 4, direction declared per window:

| id | window | direction | rationale |
|---|---|---|---|
| **W1** | close d7 → close d45 | **SHORT** | PRIMARY: the hypothesis's "post-hype decay" |
| W2 | close d1 → close d30 | SHORT | immediate decay variant |
| W3 | close d14 → close d60 | SHORT | slow-bleed variant |
| W4 | close d1 → close d7 | LONG | the momentum-continuation alternative |

4 declared tests ⇒ multiplicity-adjusted threshold **α = 0.05/4 = 0.0125**.

---

## 7. Costs

- Taker fee **4.5 bps** + slippage **2.0 bps** per side ⇒ **13 bps round trip** (baseline, per the
  project's standing cost convention).
- **Sensitivity (mandatory)**: 10 bps/side slippage ⇒ 29 bps RT. Fresh listings have thin books;
  2 bps is optimistic and I will not present it as the only number.
- **Funding modelled explicitly** from Binance `/fapi/v1/fundingRate` per symbol over the actual
  event window. A SHORT *receives* funding when the rate is positive and *pays* when negative.
  Real funding events are summed as published (some new symbols run 4h or 1h funding intervals, not
  3×/day — I sum actual timestamps rather than assuming a cadence).
- Perps have no stock-borrow; funding IS the carry. If funding on fresh listings is systematically
  positive (crowded longs) it *helps* the short — the prompt's "extreme borrow cost" warning is a
  spot-short intuition and must be checked, not assumed, on perps.

---

## 8. Strategy layer (run ONLY if the event study shows a stable pattern)

- **Calendar-time portfolio** (the only honest aggregation given overlapping events): on each UTC
  day, be short every eligible coin whose event-day is inside `[entry, exit]`.
- Equal weight `1/N_max` of gross; `N_max = 10` concurrent (declared). If more than `N_max` are
  eligible, take the **most recently listed** ones.
- **Liquidity filter (declared)**: require median daily quote volume over d0..d7 ≥ **$5 M**.
- Gross exposure held constant at 1.0 (unused slots sit in cash, not levered up).
- Metrics: annualised Sharpe on daily portfolio returns, total return, max drawdown, GROSS and NET.
- TRAIN = C1+C2+C3. TEST = 2026 cohort, untouched until the train result is written down.

---

## 9. Verdict criteria (declared a priori)

**PASS requires ALL of:**
1. Pooled train median CAR over W1 is negative with the **month-clustered** bootstrap 95 % CI
   excluding 0 (p < 0.0125 after the 4-test adjustment).
2. Sign agreement across all three train cohorts.
3. Strategy NET (13 bps RT + actual funding) annualised Sharpe ≥ **0.7** in train, and ≥ **0** with
   net return > 0 in the 2026 TEST cohort.
4. Survives the 10 bps/side slippage sensitivity with net return > 0.

Otherwise **KILL** (or **INCONCLUSIVE** if data-blocked, stated as such).

## 10. Known threats I commit to reporting even if they hurt the result

- delisting/right-censoring bias (handled by the rule in §2)
- event clustering in calendar time (handled by month-clustered bootstrap + calendar-time portfolio)
- the unbounded left tail of a short (a single 10× squeeze); report worst single-event loss
- day-0 liquidity reality vs the 2 bps slippage assumption
- forking-path count, stated explicitly in FINDINGS.
