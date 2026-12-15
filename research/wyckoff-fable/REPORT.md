# Clean-Room Replication: Does the Wyckoff Methodology Have a Tradeable Edge?

**Author:** independent quant replication (no prior code or conclusions reused)
**Date:** 2026-07-03
**Sources read:** Ruben Villahermosa, *The Wyckoff Methodology in Depth* (2nd ed., read in full) and *Wyckoff 2.0: Structures, Volume Profile and Order Flow* (read; order-flow parts are not testable with OHLCV).
**Data:** OHLCV parquet, Binance crypto (BTC/ETH 2020-2026, 7 alts 2025-2026; 1d & 4h) and 14 US stocks/ETFs (2016-2026, 1d).
**Code:** `wyckoff_lib.py` (loader, detector, backtest), `run_backtest.py`, `analyze.py`, `variants.py`, all written from scratch in this directory. Results CSVs in `results/`.

---

## (a) The Wyckoff essence, as I read it

The method claims that large ("well-informed") operators cannot enter or exit at once; they build campaigns inside **trading ranges** (the *cause*), whose completion produces the trend (the *effect*). Three laws govern the reading: **supply & demand** (aggression vs. passivity), **cause & effect** (range size proportional to the subsequent move), and **effort vs. result** (volume must agree with price progress; divergence signals reversal).

A campaign follows a canonical sequence of **events** organized in **phases**:

- **Phase A** - stop of the prior trend: Preliminary Support/Supply -> **Selling/Buying Climax** (climactic volume or exhaustion) -> **Automatic Rally/Reaction** (defines the range) -> Secondary Test.
- **Phase B** - construction of the cause: repeated tests of both extremes; accumulation ranges show *declining* volume, distribution ranges stay volatile/high-volume. The book says Phase B is normally *longer* than A and C.
- **Phase C** - the test: the **false breakout** (**Spring** below support / **UTAD** above resistance). This is the method's single most important event: a liquidity grab that positions the campaign, "the most decisive action in the functioning of the market". A low-volume Spring ("Spring #3") is immediately actionable; a high-volume Spring must be re-**tested** on narrowing range and volume <= the spring's, holding above the spring low.
- **Phase D** - trend inside the range: **SOS/SOW** bar (wide range, close near extreme, high volume) breaks the **Creek/Ice**, then the confirmation retest - **BUEC/LPSY** - that must *hold outside the range on quiet volume* (Wyckoff's own favorite entry).
- **Phase E** - trend outside the range (continuation structures).

The book's primary trade locations are exactly: (1) Phase C false breakout (+ its test), (2) Phase D break-and-retest. Stops go beyond the Spring/UTAD extreme or the broken Creek; the *minimum objective* of a Spring is the opposite end of the range; larger targets are proportional to the cause (P&F counts; a measured-move proxy is used here). Book 2 adds Volume Profile / Order Flow refinements (VPOC, value areas, footprint imbalances) that require L2/tick data; with OHLCV only, I implemented the price/volume core, which Book 1 presents as sufficient and universal ("any market, any timeframe").

## (b) What I implemented

A deterministic state machine per instrument and direction (accumulation scanner mirrored for distribution), decisions only on information available at bar *t*, execution at *t+1 open*:

1. **Prior trend**: net move <= -4.0 ATR(14) over 40 bars (mirrored for shorts).
2. **Climax**: new 40-bar extreme with volume >= 1.5x its 20-bar mean *or* bar range >= 1.5x ATR (the book allows exhaustion stops too, hence the OR).
3. **AR**: recovery >= 2 ATR within 15 bars => range = [climax extreme, AR extreme].
4. **Phase B**: >= 15 bars inside the range (boundaries may widen on pokes); a decisive close 2.5 ATR beyond a boundary kills the structure; ranges expire after 150 bars.
5. **Spring/UTAD**: penetration of the boundary <= 3 ATR that recovers back inside within 3 bars. Low-volume penetration => immediate entry; high-volume => wait for a test (vol <= 0.7x spring volume, near the level, holding beyond the spring extreme, <= 15 bars). Stop beyond the spring extreme +/- 0.25 ATR. TP1 = opposite end of range; TP2 = measured move (range height beyond the far boundary).
6. **SOS/SOW + BUEC/LPSY**: close 0.25 ATR beyond the boundary on a quality bar (body >= 0.5 ATR, close in extreme 40%, vol >= 1.2x mean; or any breakout if a Spring already occurred), then a retest within 20 bars that dips <= 0.5 ATR back, holds, and turns on <= average volume. Failure = close 1 ATR back inside. Stop 1 ATR inside the Creek; TP1 = half measured move, TP2 = full measured move.
7. **Management** (the book's "active management"): 50% off at TP1, stop -> breakeven, rest to TP2/stop; 60-bar time stop. Conservative intrabar rule: stop checked before target.
8. **Costs**: 5 bps taker fee + 5 bps slippage per side (20 bps round trip). Gross also reported.

**Parameters were written once from the book's qualitative language and never tuned on results.** Pre-declared robustness variants: volume filters OFF (`novol`), simple exit at the range's opposite end (`simple`), and both. Splits: stocks IS 2016-2021 / OOS 2022-2026; BTC & ETH IS 2020-2023 / OOS 2024-2026; alts pure OOS (2025-2026). Signal frequency came out plausible without adjustment: ~1.5 trades/yr per stock on daily, ~14/yr on BTC 4h - consistent with a swing method - so no detection knobs were touched after the first run.

**Honesty control - drift-matched bootstrap.** The decisive test: for every real trade, sample random entries in the *same symbol, same period (IS/OOS), same direction, same holding duration*, 2,000 bootstrap portfolios, and ask whether Wyckoff's entry timing beats random timing. This removes the confound that long-anything-2016-2026 in mega-cap tech (or long BTC 2020-2021) made money.

## (c) Results

**Base variant, 592 trades (214 stock, 378 crypto). Pooled, per-trade returns on full notional.**

| Bucket | n | win% | gross bps/tr | net bps/tr | net PF | t (net) |
|---|---|---|---|---|---|---|
| **Everything** | 592 | 32.6 | -40 | **-60** | 0.78 | **-2.13** |
| Stocks all | 214 | 31.3 | -4 | -24 | 0.90 | -0.57 |
| Stocks long | 58 | 58.6 | +252 | +232 | 2.37 | +2.45 |
| Stocks short | 156 | 21.2 | -99 | -119 | 0.54 | -2.77 |
| Crypto all | 378 | 33.3 | -61 | -81 | 0.73 | -2.16 |
| Crypto long | 164 | 32.9 | -54 | -74 | 0.73 | -1.41 |
| Crypto short | 214 | 33.6 | -66 | -86 | 0.73 | -1.64 |

Costs are *not* the story: gross is already zero-to-negative overall; the 20 bps round trip only shaves the edges.

**Setup-level (net bps/trade, ALL period):** stocks - buec +181 (n=32), spring_test +268 (n=25), lpsy -131, utad -62, utad_test -151; crypto - buec -126 (n=73), lpsy -125 (n=89), spring -115, spring_test -14 (n=74), utad -84, utad_test -53 (n=106). ~80% of trades exit at the stop.

**Every "promising" cell flips sign out of sample (net bps/trade):**

| Cell | IS | OOS |
|---|---|---|
| stock buec | **+406** (n=16) | **-44** (n=16) |
| stock spring_test | +53 (n=10) | +412 (n=15) |
| crypto spring_test | **+409** (n=20) | **-171** (n=54) |
| crypto utad_test | **-272** (n=43) | **+97** (n=63) |

**Drift-matched bootstrap (the key table).** "Excess" = strategy mean minus mean of duration/direction/period-matched random entries; p = P(random >= actual):

| Bucket | n | actual bps | random bps | excess bps | p |
|---|---|---|---|---|---|
| stock long ALL | 58 | +232 | +172 | +60 | 0.29 |
| stock long OOS | 31 | +177 | +150 | +27 | 0.43 |
| stock short ALL | 156 | -119 | -168 | +49 | 0.25 |
| crypto all ALL | 378 | -81 | -37 | **-44** | 0.81 |
| crypto long OOS | 119 | -133 | -26 | **-106** | 0.92 |
| crypto short OOS | 142 | -36 | -58 | +21 | 0.45 |
| stock buec IS / OOS | 16/16 | +406 / -44 | +213 / +59 | +193 / -102 | 0.20 / 0.76 |
| crypto spring_test IS / OOS | 20/54 | +409 / -171 | +229 / -41 | +179 / -129 | 0.27 / 0.83 |

Not one bucket beats random entries at even p<0.15, and the best IS cells reverse OOS. The stock-long "edge" (+232 bps) is ~75% market drift (+172 random baseline); the remainder is insignificant.

**Variants.** `novol` (volume/effort layer OFF) produced 1,028 trades: stock long +140 net (t=2.4), crypto long +79 (t=1.5), shorts everywhere -70 to -129 (t up to -4.4). Drift-matched: novol crypto-long excess +45 bps (p=0.22), stock-long excess +6 bps (p=0.46). `simple` management: same picture (stock long +252, crypto long -79). **Notably, removing the book's volume filters did not degrade performance** - the volume/effort layer carried no measurable information in this test. No variant produces a drift-adjusted, out-of-sample edge.

**Strategy vs buy-and-hold (net, full period, selected):**

| Symbol/tf | Strat total | B&H total | Strat Sharpe | B&H Sharpe |
|---|---|---|---|---|
| BTC 1d | +74% | +727% | 0.52 | 0.53 |
| BTC 4h | -64% | +736% | -1.21 | 0.55 |
| ETH 4h | -82% | +1,149% | -1.44 (worse than random, p~0.99) | 0.50 |
| NVDA 1d | +54% | +17,392% | 0.46 | 1.04 |
| SPY 1d | -19% | +318% | -0.52 | 0.80 |
| JTO 4h | +55% | -74% | 0.94 | -0.74 |

Random-baseline percentiles across the 28 symbol/tf combos are spread roughly uniformly (a few high, a few low, e.g. ETH 4h at 0.014 = significantly *worse* than random) - the signature of no effect.

## (d) VERDICT

**Mechanized Wyckoff, implemented faithfully from Villahermosa's books, shows no tradeable edge on either stocks or crypto.**

- Pooled across 592 trades, both asset classes, both directions: **-60 bps/trade net (t = -2.1), -40 bps gross**. The entries carry approximately zero information even before costs.
- The only raw-positive pocket (stock longs, +232 bps/trade) is **~three-quarters market drift**: duration-matched random long entries in the same names earned +172 bps; the +60 bps residual has p ~ 0.29 and shrinks to +27 bps out of sample. Structurally this is just "buying large-cap US equities in a decade when they went up."
- Every setup-level pocket that looks good in-sample **flips sign out-of-sample** (stock BUEC +406 -> -44; crypto spring-test +409 -> -171; crypto UTAD-test -272 -> +97). That is the statistical fingerprint of noise, not of a fragile edge.
- The **short side (distribution/UTAD/LPSY) loses consistently everywhere** (-86 to -119 bps/trade, t up to -2.8), and even drift-adjusted it is at best flat. The books present accumulation and distribution as symmetric; the data does not cooperate.
- The **volume/effort layer - the method's claimed differentiator - added nothing**: removing every volume filter left results statistically indistinguishable (and slightly better on crypto longs). The Law of Effort vs Result, as codifiable from the books, did not select better trades.
- On costs: the method's failure is **not** fee erosion. Gross = net + 20 bps and gross is already ~0 or negative.
- Springs *do* exist as a price pattern - false breakdowns of ranges that recover - but knowing one occurred conferred no forecasting advantage over a coin flip with the same holding period, on these assets, at daily/4h scale.

**Where it "works" / doesn't:** nothing survives drift adjustment. The strategy's only genuine service was structural: being flat/short in alt bear markets (e.g. JTO 4h +55% vs -74% B&H) - but that is generic trend/exposure management, and it symmetrically costs you the bull markets (BTC 4h -64% vs +736% B&H).

**Caveats and failure modes of this test (read before citing):**
1. **Mechanization gap.** Wyckoff as taught is discretionary; the books repeatedly say structures never repeat exactly, labels must be re-assigned in real time, and context (higher timeframes, "who is in control") is judgment. My state machine is one faithful-but-rigid codification. This test rules out *this* codification - and, together with the failure of every variant, strongly suggests the codifiable core has no alpha - but it cannot logically exclude that a skilled discretionary practitioner extracts value the rules don't capture. (That claim, however, would be untestable as stated.)
2. **One parameterization + 3 pre-declared variants**, deliberately not grid-searched. Some other parameter set might backtest better; given the IS/OOS sign-flips observed here, such a find should be presumed curve-fit until proven otherwise.
3. **Universe/period limits.** 14 survivorship-selected mega-caps in a secular bull decade; 6.5y BTC/ETH; 1.5y alts. Wyckoff wrote about 1920s stocks with genuinely limited float; modern derivative-driven markets are a different regime (the books themselves concede this and hand-wave the transfer).
4. **OHLCV only.** Book 2's Volume Profile / Order Flow refinements (VPOC, value areas, footprint absorption) were not testable. A daily/4h bar-volume proxy for "effort" may be too coarse - though if the edge only exists in L2 microstructure, the books' core claim ("universal, any timeframe, price+volume suffice") is already falsified in spirit.
5. Conservative intrabar rule (stop before target) slightly penalizes results; it does not change any sign.

## (e) What I'd do next (if pursuing further)

1. **Intraday with real microstructure**: test Spring/UTAD on 5-15m bars with L2/footprint data for the absorption confirmation Book 2 actually prescribes - the last untested corner of the claim.
2. **Event-conditioned study instead of a strategy**: measure P(range resolves upward | spring occurred) against unconditional base rates across many more instruments - isolates the informational claim from management choices.
3. **Discretionary audit**: have a practitioner mark structures on blinded, shuffled charts; score their labels' forward returns. Tests the "it can't be mechanized" defense directly.
4. Drop the short side entirely in any follow-up; nothing in this data supports distribution trades.
5. If anything is salvageable it is the *risk-management scaffolding* (structure-based stops, being flat in downtrends), not the entry signal - that overlaps with plain trend-filtering, which should be the null model any Wyckoff refinement must beat.

---
*Reproduce: `.venv/bin/python run_backtest.py && .venv/bin/python analyze.py && .venv/bin/python variants.py` from this directory. Outputs land in `results/` (`pooled.csv`, `summary_per_symbol.csv`, `trades.csv`, `matched_bootstrap.csv`, `variants.csv`, `signal_counts.csv`).*

---

# VN Market (3rd independent test) — Vietnamese stocks, daily

**Added 2026-07-03.** Same `wyckoff_lib.py` engine, unchanged (detector, backtest, drift-matched bootstrap). Only overrides: **cost 0.25%/side** (VN brokerage ~0.15–0.2% + 0.1% sell tax = 50 bps round trip), universe `data_store/stock_vn/<SYM>/1d`, IS/OOS split at 2020-01-01. Universe: VNINDEX + 26 VN30 single names, daily history to 2009–2018 depending on listing (~4,300 bars for the core, 17y). Daily only (Wyckoff's natural structural timeframe; intraday VN starts 2023 and has a lunch gap). **583 trades** (238 long, 345 short). All honesty controls retained: no look-ahead (t→t+1 open), IS/OOS, drift-matched zero-info benchmark (must beat random same-symbol/period/side/duration entry), n≥30 gating, gross+net.

## Pooled (net, full notional)

| Bucket | n | win% | gross bps/tr | net bps/tr | net PF | t(net) | maxDD |
|---|---|---|---|---|---|---|---|
| **VN all ALL** | 583 | 38.9 | +29 | **−21** | 0.93 | −0.70 | 98% |
| VN long ALL | 238 | 39.1 | +84 | +34 | 1.12 | +0.70 | 74% |
| VN short ALL | 345 | 38.8 | −9 | −59 | 0.81 | −1.52 | 96% |
| VN all OOS | 289 | 40.1 | +55 | +5 | 1.02 | +0.11 | 84% |
| VN long OOS | 113 | 43.4 | +114 | +64 | 1.25 | +0.93 | 48% |
| VN short OOS | 176 | 38.1 | +17 | −33 | 0.89 | −0.60 | 81% |

Gross is marginally positive (+29 bps); **VN's 50 bps round-trip cost flips it net-negative** — costs bite here in a way they didn't in US/crypto. Setup-level net (ALL): spring_test +101 (n=81), spring +25 (n=35), buec −8 (n=122), utad_test −50 (n=199), lpsy −73 (n=112), utad −62 (n=34). ~75% of trades exit at the stop.

## Drift-matched bootstrap (the decisive test) — excess = actual − random, p = P(random ≥ actual)

| Bucket | n | actual bps | random bps | excess bps | p |
|---|---|---|---|---|---|
| **VN all ALL** | 583 | −21 | −80 | +59 | **0.064** |
| VN long ALL | 238 | +34 | +59 | **−26** | 0.65 |
| VN long OOS | 113 | +64 | +75 | −11 | 0.54 |
| **VN short ALL** | 345 | −59 | −176 | **+118** | **0.010** |
| VN short OOS | 176 | −33 | −168 | +135 | **0.027** |
| VN utad_test ALL | 199 | −50 | −216 | +165 | **0.010** |
| VN utad_test OOS | 96 | −6 | −201 | +195 | **0.027** |
| VN spring_test ALL | 81 | +101 | +124 | −23 | 0.56 |
| VN buec OOS | 69 | +32 | +30 | +2 | 0.49 |

## Interpretation — read carefully, this is the one non-trivial result across all three markets

There **is** a statistically real signal, but it is not a tradeable long edge, and it is the same "risk-scaffolding, not entry-alpha" phenomenon flagged in the US/crypto caveats:

1. **The SHORT side beats its random benchmark (p=0.010 ALL, 0.027 OOS; utad_test p=0.010/0.027).** This is genuine and survives out-of-sample. But it means only that Wyckoff's distribution/UTAD detector **shorts in genuine downtrends and avoids VN's strong positive drift far better than a random short would** — random shorts in a bull market lose −176 bps, Wyckoff shorts lose −59 bps. **Wyckoff shorts still LOSE money net** (−59 bps/trade). "Loses less than catastrophic" is not an edge; it is a trend/regime filter, which any SMA200 rule delivers too. It is not Wyckoff-specific alpha, and in VN single-name shorting is barely accessible to real participants (limited stock borrow, no easy short) — so this cell is largely academic.

2. **The LONG side — the actually-tradeable direction — shows NO edge.** +34 bps/trade net looks positive, but duration-matched random long entries in the same names earned **+59 bps** (excess −26 bps, p=0.65; OOS excess −11, p=0.54). Wyckoff long timing **underperforms random long timing**; the positive number is pure market drift.

3. **The pooled "VN all" p=0.064 is driven entirely by the short subset** dragging the average above the (very negative) random-short baseline — an artifact of mixing directions in a drift-heavy market, not a profitable strategy (net still −21 bps, t=−0.70).

4. **Every single VN symbol massively underperforms buy-and-hold.** VNINDEX strat +10% vs +543% B&H (Sharpe 0.15 vs 0.55); HPG −65% vs +3,175%; FPT −53% vs +2,455%. Not one name's Wyckoff equity curve beats holding it. Strategy Sharpes cluster near 0 (−0.62 to +0.53).

## VN verdict

**No tradeable edge — the prior no-edge / narrow finding is confirmed on a 3rd fully independent market.** Net −21 bps/trade pooled (t=−0.70), gross barely positive and eaten by VN's 50 bps costs, and every symbol trails buy-and-hold badly. The one statistically significant result (shorts beat random shorts, p≈0.01, holding OOS) is **not** an exploitable long edge: it is a trend-exposure effect (short-in-downtrends avoids drift), it remains unprofitable in absolute net terms, and it lives on VN's practically-unshortable single-name side. The tradeable long direction underperforms random entry. So across US stocks, crypto, and now Vietnam — three independent markets — mechanized Wyckoff produces **no profitable, drift-beating entry signal**; the only thing that consistently "works" is generic trend/exposure management, exactly as the original caveats predicted, and that is not Wyckoff.
