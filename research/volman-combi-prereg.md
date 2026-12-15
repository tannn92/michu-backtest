# PRE-REGISTRATION — Volman "Pattern-break Combi" (v1) on BTC

> Committed BEFORE backtest #1 (git timestamp is the proof). Per `research/reading-method-books-playbook.md`
> + footprint precedent. Any parameter change AFTER backtest #1 = a NEW hypothesis needing FRESH OOS.
> QA countersign: **PENDING** (team offline at wind-down; PM self-registers, QA to gate result async).
> Essence Gate authority: `research/volman-reference.md` §0. Validate ONLY via production engine
> (`assemble_from_config` + `run_backtest`), never a bespoke sim.

## 1. HYPOTHESIS (a-priori, from the book — NOT fit to data)
Volman's **pattern-break combi** (Book1 Ch5) — a **powerbar immediately followed by an inside bar**, broken in
the powerbar's direction, taken IN LINE WITH EMA dominance, with a tight stop just outside the combi and a
fixed target = 2× the stop — produces a positive-expectancy, high-selectivity continuation edge on BTC. All
parameters below are derived a-priori from the book (25ema, R:R ~1:2, "at least ~4-bar buildup" ⇒ combi = a
one-bar squeeze), NOT tuned on the data. So the WHOLE sample is effectively OOS; we still report TRAIN/TEST
separately and DO NOT tune on TRAIN.

## 2. FROZEN PARAMETERS (v1)
Strategy `name = "volman_combi"`, params:
| param | value | source / rationale |
|-------|-------|--------------------|
| `ema_len` | 25 | Volman's 25ema dominance gauge (Book1). |
| `slope_k` | 5 | EMA slope measured over last 5 bars (sign). |
| `require_dominance` | true | Essence Gate #1: no counter-EMA entries. |
| `atr_len` | 14 | standard; matches candlestick_reversal. |
| `power_atr_k` | 1.0 | powerbar range ≥ 1.0×ATR (bar "large relative to neighbours"). |
| `power_body_frac` | 0.6 | powerbar body |close−open| ≥ 0.6×range AND close in bar's direction ("opens one end, closes strong the other"). |
| `inside_strict` | true | inside bar: high ≤ power.high AND low ≥ power.low. |
| `breakout` | close-based | current bar closes beyond the inside bar's extreme in power direction (conservative; engine has no stop-entry — see §6). |
| `rr` | 2.0 | Essence Gate #4: target = 2× stop (R:R 1:2). |
| `sl_buf_atr` | 0.1 | stop = combi_extreme ∓ 0.1×ATR (just outside the combi). |
| `combi_extreme` | min/max(power, inside) | stop below combi low (long) / above combi high (short). |
Risk/exec (config, realistic): `risk_per_trade_pct=0.5`, `max_concurrent_positions=1`, `max_leverage=5`,
taker `4.5bps` + slippage `2.0bps`, funding off, `starting_equity=10000`, guardian `200` (immutable).
Entry fill = market at next-bar open (`limit_price=None`).

## 3. UNIVERSE / FRAMES / OOS SPLIT
Two SEPARATE pre-registered runs (frames tested in parallel to see cross-frame transposition = a robustness read):
- **BTC 15m** (data 2020-01→2026-06, ~6.5y): TRAIN `2020-01-01…2022-12-31`, TEST `2023-01-01…2026-06-30`.
- **BTC 5m** (data 2025-05→2026-06, ~14mo, THIN — disclosed): TRAIN `2025-05-01…2025-12-31`,
  TEST `2026-01-01…2026-06-30`.
(ETH = held for a later run if BTC shows signal; keeps scope tight.)

## 4. METRIC SET (chosen by strategy TYPE = high-selectivity fixed-R:R break, playbook §4)
Primary: **win-rate vs the 33.3% break-even** (R:R 1:2 ⇒ break-even p = 1/(1+2)), **expectancy per trade (R)**,
**profit factor**, **num_trades**. Secondary: **total return & MAR** (=total_return/|maxDD|, computed like
`wyckoff_score_oos.py`), **max drawdown**. Benchmark: **buy-and-hold BTC** over each identical window (a
long-biased strategy must beat B&H to be alpha). NOT DSR/Sharpe-primary (not a mean-reversion method).

## 5. PASS / FAIL (decided NOW, before seeing results)
- **Signal (proceed to v2 / robustness):** on TEST, win-rate > 33.3% AND expectancy > 0 AND profit_factor > 1.1
  AND num_trades ≥ 30, on at least one frame, WITHOUT being a single lucky bull-beta artifact.
- **No-edge (honest close or re-examine faithfulness FIRST):** expectancy ≤ 0 or PF ≤ 1.0 or trades < 30.
  Per playbook §6, first hypothesis on a bad result = "my combi/powerbar detector isn't faithful / wrong
  frame", re-run the Essence Gate against the code BEFORE declaring the method weak.
- **Robustness gate (only if Signal):** param perturbation ±20% on {power_atr_k, power_body_frac, rr, sl_buf_atr,
  ema_len} must not sign-flip expectancy; rr & power_atr_k must show a PLATEAU (not a single spike); result must
  hold on BOTH frames or the cross-frame divergence is disclosed. Equal-weight N/A (no scoring weights here).

## 6. FAITHFULNESS GAPS (disclosed up front — do NOT hide)
1. **Entry lag:** no native buy-stop; we enter market at next-bar open after a close-based breakout, not "a tick
   above the signal bar" intrabar. This is CONSERVATIVE (later, worse fills) — a fail here is a real fail; a win
   is not inflated by this.
2. **v1 OMITS** several Volman context filters — round-number magnet/adverse-magnet, explicit multi-bar buildup
   context beyond the combi itself, frantic-bar skip, resistance/reversal discretionary exits. v1 = combi +
   dominance + hard bracket ONLY. Rationale: the combi IS Volman's "one-bar squeeze" (self-contained buildup),
   so a minimal combi test is defensible; the omitted filters are v2 faithfulness enhancements. The hard bracket
   (no discretionary exit) is the conservative floor — real discretionary exits would only improve live results.
3. **5m sample is thin** (14mo, one bull-ish regime) → treat 5m as a faithfulness cross-check, not a verdict.
4. Fees/slippage are modelled (4.5bps taker + 2bps slip); a small-target break method is fee-sensitive — this
   is honest, not optimistic.

## 7. EXPECTED TRADE COUNT (sanity, pre-committed)
Combi (power+inside) with a dominance gate is moderately common; expect **hundreds** of trades on 15m over 6.5y
and **~100+** on 5m/14mo. If the detector fires <30 on a multi-year TEST, suspect the detector is broken
(too strict), not that "the setup is rare" — investigate faithfulness first.
