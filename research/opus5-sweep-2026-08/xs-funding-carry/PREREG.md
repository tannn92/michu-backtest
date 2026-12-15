# PRE-REGISTRATION — Cross-sectional funding-carry factor (delta-neutral)

**Written:** 2026-08-26, BEFORE any backtest was run.
**Researcher:** Opus 5 (independent skeptical quant), michu project.
**Status at write-time:** data inventory done (43 Binance perp symbols mapped, funding history not yet fetched). Zero backtests run.

---

## 1. Hypothesis

On the ~43-coin HL/Binance perp universe, perpetual funding rates differ cross-sectionally.
A dollar-neutral portfolio that is **LONG the lowest-funding quintile** and **SHORT the highest-funding
quintile** collects positive funding carry on *both* legs while carrying ~zero net market exposure.

Sign convention (Binance): `rate > 0` ⇒ longs pay shorts.
- Short a high-funding coin ⇒ **receive** funding.
- Long a negative-funding coin ⇒ **receive** funding.

So the specified portfolio is positive-carry on both legs by construction. The empirical question is
whether the **price** leg (the crowded-longs-crash / risk-premium leg) gives the carry back, net of costs.

**Distinct from the previously-killed "directional funding-fade"**: that traded *direction* on a single
asset using funding as a timing signal. This is a *cross-sectional factor portfolio* harvesting the
funding **differential**, market-neutral by construction.

## 2. Prior / skeptical stance

High funding = crowded long = elevated crash risk. If the carry is merely compensation for
short-crash exposure, this is a short-volatility trade wearing a market-neutral costume:
positive carry, negative skew, and P&L concentrated in the absence of crashes. **The pre-registered
tail tests below are the decisive ones**, not the headline Sharpe.

## 3. Data

- **Prices**: `data_store/binance/<COIN>/1d` parquet (43 coins, 2020-01→2026-08-25), OHLCV, ts ms UTC.
- **Funding**: fetched read-only from Binance public `fapi/v1/fundingRate` for all 43 perp symbols into a
  **scratch dir** (`research/opus5-sweep-2026-08/xs-funding-carry/_fundcache/`); nothing written into `data_store/`.
  Native granularity (8h for most; 4h/1h for some coins in later years) — **all events summed into calendar-day
  buckets**, so funding-interval changes are handled without assumption.
- Coin→symbol map: direct `<COIN>USDT`, except `PEPE → 1000PEPEUSDT`.
- **Cross-check**: `data_store/funding/hyperliquid/{BTC,ETH,SOL,XRP,BNB}` used to verify Binance funding is a
  usable proxy for HL funding (correlation + level), since live execution would be on HL.

## 4. Method (point-in-time, fixed before running)

Daily bucketing, all UTC:
- `f[c,d]` = **sum** of every funding event of coin `c` with timestamp in `[day d 00:00, day d+1 00:00)`
  = the funding cost of holding coin `c` through calendar day `d`.
- `r[c,d]` = `close[c,d]/close[c,d-1] − 1`.

Signal & timing (no leakage):
- Signal at rebalance day `d`: `S[c,d]` = mean of `f[c,·]` over the trailing `L` days **ending at day `d`
  inclusive** — all of which are strictly *before* the execution price, which is the **close of day `d`**.
- Position is established at the close of day `d` and earns `r[·,d+1]` and pays `f[·,d+1]` from day `d+1` on.
  ⇒ one full day of separation between last signal input and first P&L day.

Portfolio:
- Eligible universe at `d`: coins with ≥ `L` days of funding history AND ≥ `L`+1 days of price history.
  If eligible `N < 10`, hold flat.
- `K = max(2, round(N/5))` for quintile (`round(N/3)` for tercile).
- LONG the `K` lowest-`S` coins, SHORT the `K` highest-`S` coins, **equal notional** within each leg.
- Gross notional = **1.0 × capital** (0.5 long + 0.5 short), net = 0. Returns reported on capital.
- **Constant units between rebalances** (buy-and-hold; weights drift) — realistic, minimises turnover.

P&L per day `s` for coin `c` holding signed units `u[c]`:
- price: `u[c] · (close[c,s] − close[c,s−1])`
- funding: `−u[c] · close[c,s−1] · f[c,s]`   (long pays when `f>0`; short receives)

Costs:
- **6.5 bps per side per traded notional** (4.5 bps taker + 2 bps slippage), charged on
  `turnover = Σ_c |notional_new[c] − notional_old[c]|` at every rebalance, and on full liquidation at the end.

## 5. Splits

- **TRAIN**: 2021-01-01 → 2023-12-31 (all exploration, all variant-hunting).
- **TEST**: 2024-01-01 → 2026-08-25 (post-ETF regime). **Run once**, after TRAIN work is frozen.

## 6. Primary specification (locked)

quintile · weekly rebalance (every 7 calendar days) · `L = 7` days trailing · full 43-coin universe · gross 1.0x.

## 7. Robustness grid (locked list — 24 cells)

| axis | values |
|---|---|
| construction | quintile (N/5), tercile (N/3) |
| rebalance | 7 days, 3 days |
| trailing window `L` | 7d (base), 3.5→**4**d (−50%), 10.5→**11**d (+50%) |
| liquidity screen | all coins, exclude bottom-third by trailing-30d USD volume |

Every cell is reported. No cell is dropped.

## 8. Pass / kill criteria (locked)

**PASS** requires **ALL** of the following, on the **TEST** window, **NET** of costs, primary spec:

1. Annualised Sharpe (daily returns) **≥ 1.0**
2. Annualised return **≥ 8%** on capital at 1.0× gross
3. Max drawdown **≤ 20%**
4. NET Sharpe **≥ 0.5** in at least 2 of the 3 TEST calendar years (2024, 2025, 2026-partial)
5. **≥ 60%** of the 24 robustness cells have NET Sharpe **> 0.5**
6. **Crash-dependence test**: after deleting the single best week and the best 1% of days, NET Sharpe
   **≥ 0.5**. (i.e. P&L is not a handful of crash jackpots.)

Otherwise → **KILL**, with reason.

Additionally: if **TRAIN** NET Sharpe < 0.5 the hypothesis has no in-sample plausibility; TEST is still
run once for the record but the verdict is KILL regardless of what TEST shows (no post-hoc rescue).

## 9. Diagnostics reported (not selection criteria)

- Decomposition: total = **funding component** + **price component** + **costs**. (Central: is carry positive
  and price negative?)
- Leg attribution: long-leg vs short-leg contribution.
- Tails: worst day, worst week, skew, excess kurtosis, DD path.
- Market neutrality realised: beta and correlation vs equal-weight universe return and vs BTC.
- Turnover (annualised, × gross).
- HL-vs-Binance funding correlation on the 5 coins where both exist.

## 10. Forking paths

Every distinct backtest configuration executed will be counted and disclosed in FINDINGS.md, including
failed/abandoned ones. Target: primary + 24 robustness cells + diagnostics. Any variant invented after
seeing TEST results is disclosed as post-hoc and cannot support a PASS.

## 11. Hard constraints

No git ops. No edits to `hlbot/` production code. No AWS/mainnet/live. Outputs confined to
`research/opus5-sweep-2026-08/xs-funding-carry/`.
