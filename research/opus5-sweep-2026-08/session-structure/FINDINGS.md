# Session/time-of-day structure BTC-ETH (post-ETF) — VERDICT: KILL

*Researched by opus5 subagent 2026-08-26 (PM saved this report on the agent's behalf —
subagent file-write guardrail). Pre-reg frozen first: `PREREG.md`. Evidence: `out_*.txt`,
scripts `session_structure.py` / `session_robustness.py` / `session_tradeability.py`.
Data: Binance spot 1h, 2020-01→2026-08-26 (58,273 bars/symbol), refreshed via
universe_refresh.*

## Verdict summary (all four pre-registered criteria FAILED)

1. **H1 (post-ETF US hours carry the drift) refuted WITH SIGN REVERSED**: post-ETF `US`
   block (13–20 UTC) is the WORST block — BTC −7.7%/yr (t=−0.38), ETH −29.4%/yr (t=−1.14),
   while holding ~50% of the variance.
2. **0/8 pre-registered primary tests survive Holm** (best p 0.0169 vs bar 0.00625);
   0/6 secondary (weekend/funding; min p 0.583, signs contradict across BTC/ETH).
3. The pre→post sign FLIP itself is not significant (BTC p=0.194; ETH p=0.0092, fails
   Bonferroni-8) — and the pre-ETF "US drift" collapses when 2020 alone is dropped
   (BTC t 1.47→0.18): there was never a structural US-hours effect to lose.
4. The ONLY replicating pattern — a 21:00-UTC bump (95% of 43 coins positive at h21,
   0/43 positive at h23, same sign all 7 years on both symbols) — still fails
   Bonferroni-48 (ETH t=3.23 vs bar 3.28), MEAN-REVERTS 56–76% within 3 hours, and
   breaks even only at ≤2.0–3.8 bp/side vs the project's MEASURED maker fill-cost of
   11–18 bp ([[michu-maker-fill-realism]]). It is transient close/UTC-boundary
   microstructure (market-maker inventory), not a taker edge.
5. Full 24-hour scan (48 tests, Bonferroni |t|>3.28): nothing survives. Session-filter
   strategies: every variant needs ≤3.8 bp/side to break even → dead at any realistic
   execution. Net Sharpe > hold on both symbols: 1/2 (fails).

## Reusable outputs (the durable value)

- **#014 franchise is ROBUST to rebalance hour**: moving the daily boundary/fill to any
  of 24 hours moves Sharpe by ≤0.75 SE in every cell (S4/R10 grids). Choose the
  execution hour on ops criteria (liquidity/funding marks) freely.
- **Do NOT delay fills to "catch a good session"**: R10 degrades near-monotonically with
  fill delay (ETH POST +0.25 at h00 → −0.14 at h22). Late execution of a trend signal
  costs money.
- `session_structure.py` = drop-in a-priori session decomposition with HAC +
  stationary-bootstrap + Holm for any future session hypothesis.

## Forking-path accounting

≈226 formal tests (14 pre-registered confirmatory) + ≈230 strategy-variant evaluations.
Zero survived their family's correction. Best raw result in the whole study (ETH h21,
t=3.23) sits BELOW the correct Bonferroni-48 bar of 3.28 — it would have been declared
"significant" under a naive 24-test bar. That gap is the whole argument for pre-registration.

## What could flip this verdict

- A resting-order/market-making implementation of the 21:00-UTC pressure, certified on
  LIVE HL L2 (not history — bracket lesson in [[michu-maker-fill-realism]]). The shape is
  real enough for a quoting-skew input; not for a taker trade.
- ≥3 more years of post-ETF data (resolving ~10bp/day block effects on ~200bp/day noise
  needs ~10× current n; the scripts are drop-in re-runnable).
- Genuinely orthogonal session data (ETF creation/redemption timestamps, CME OI by
  session, Coinbase-vs-Binance hourly volume share). Price-derived session structure is
  exhausted.

## Deviations & caveats (disclosed by the agent)

- `share_drift_%` metric replaced by cumulative block return (degenerate when total
  drift ≈ 0); 24h-scan Bonferroni tightened from printed 3.08 (24-test) to correct 3.28
  (48-test); bootstrap 20k→5k only for 18 hour-level R5 tests; R3–R11 robustness blocks
  were not pre-registered (kill-shots on data-derived patterns, all counted).
- Source is Binance spot USDT, not HL perp — the KILL rides on break-even costs so this
  doesn't change it, but any h21 market-making lane must re-measure on HL L2.
- Ignore the `ann_%` column of the hourly scan for economics (hourly-mean^8760 is
  mathematically correct but economically meaningless); conclusions use bp/hour + t only.

Consistent with [[michu-mechanical-pa-no-edge]] and the daily calendar kills: **no free
calendar alpha in BTC/ETH at any frequency this project has tested — now including hourly.**
