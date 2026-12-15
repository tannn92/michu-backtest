# Trend-overlay (context-as-filter) — pre-registration (a-priori, frozen 2026-07-02)

> Origin: after ~11 mechanized price-action entry models (Al Brooks×4, Volman×3, Wyckoff×2, candlestick,
> rsi2) all failed as **entries** (zero-info or maker-fill-artifact), we tested the books' **context/regime
> read as a FILTER** instead of an entry. First probe is strongly positive + execution-robust. This pre-reg
> freezes the design BEFORE the honesty-gate. Mainnet OFF; this is research validation, not deploy.

## Hypothesis (the ONE claim)
A mechanical trend/regime filter (SMA-N on daily close) used as a **holding overlay** — long the asset when
`close > SMA-N`, else flat (cash) — improves the **risk-adjusted** return of buy-and-hold on BTC/ETH,
**primarily by cutting drawdown**, and is **execution-robust** (infrequent monthly switches, market orders on
liquid trend moves → no maker-fill / adverse-selection dependence that killed rsi2). SMA-N is a crude mechanical
proxy for the books' "always-in-long vs broken-trend/distribution" regime read. H0: the improvement is a
look-ahead bug, a single-parameter artifact, a period/regime artifact, or erased by realistic costs.

## Frozen design (a-priori)
- **Assets:** BTC, ETH. Daily bars resampled from binance 1m (2020-01→2026-07; ETH 1d parquet only covers 2024+,
  so 1m→1d is required for full coverage — a data-provenance point QA must verify).
- **PRIMARY rule (FROZEN):** `pos_t = 1 (100% long) if close_{t-1} > SMA200(close)_{t-1} else 0 (flat/cash)`.
  Decide on close t-1, apply to return t — **no look-ahead**. Long/flat only (no short in the primary).
- **Cost model:** taker **0.045%/switch** baseline; robustness **stress at 0.1%/switch**. Spot implementation
  (no funding). If ever implemented as a perp, funding-while-long must be added — out of scope for this claim.
- **Benchmark:** buy-and-hold the same asset (the correct benchmark for an overlay).

## PRIMARY metric + what we DO / DON'T claim (anti-overclaim)
- **CLAIM (reliable):** (1) maxDD materially reduced vs hold; (2) Sharpe ≥ hold.
- **DO NOT CLAIM:** "beats hold on total return." The return-boost above hold is partly crypto-bear-specific
  (prolonged 2022 downtrend the filter sits out); report it but it is NOT a pass criterion.

## Robustness (pre-declared — reporting, NOT re-optimization)
- **Param band** SMA-N, N ∈ {100,125,150,175,200,225,250}: improvement must hold across a BROAD band, not one N.
- **OOS split** 2020→2023 / 2023→2026 (and/or walk-forward): the DD-reduction must persist out-of-sample.
- **Slippage stress:** PRIMARY must survive 0.1%/switch (it will — switches are ~monthly).

## Pre-committed PASS / KILL
- **PASS (finding validated as a real, deployable risk-managed overlay)** iff ALL: (a) QA independent
  reproduction (own runner) matches; (b) no look-ahead confirmed; (c) maxDD reduced in BOTH assets AND both OOS
  halves; (d) Sharpe ≥ hold in a MAJORITY of asset×OOS cells; (e) improvement holds across the param band (not a
  single N); (f) survives the 0.1%/switch stress. PASS earns deeper live-readiness review (#014), never auto-live.
- **KILL / DOWNGRADE** if: a look-ahead bug is found, OR the improvement is a single-parameter artifact, OR it
  vanishes in an OOS half, OR realistic costs make it net-worse than hold on Sharpe.

## Preliminary numbers (PM probe — to be independently reproduced by QA)
6.5yr, PRIMARY SMA200: BTC hold Sharpe0.85/maxDD−77% → overlay Sharpe0.95/−64% (ret +651% vs +752%, inMkt54%,
52 switches). ETH hold Sharpe0.89/−79% → overlay Sharpe1.13/−58% (ret +2302% vs +1172%). Param band N=100-200
(BTC) / 100-250 (ETH) all improve Sharpe+DD. OOS: maxDD better in all 4 asset×half cells; Sharpe better 3/4, tied
1/4 (BTC-H2). Script: `research/trend_overlay_test.py`.

## Honest caveats (state in any report)
1. This is **trend-following / time-series momentum** — a decades-documented anomaly (Faber TAA, AQR TSMOM), NOT
   novel secret alpha. Known ≠ fake; it is robust precisely because it is a real risk premium.
2. The **reliable** benefit is **drawdown reduction**; the return-boost is partly crypto-regime-specific.
3. Only ~6yr of crypto history (few independent cycles); prior strengthened by cross-asset TSMOM evidence.
4. BTC/ETH are survivors (survivorship). Extending to more assets (if data) would harden the claim.
5. **Engine-only lesson ([[michu-xsmomentum-sim-artifact]]):** the PM number is from a pandas script — QA MUST
   reproduce independently; if the production engine can cleanly represent a daily long/flat overlay, cross-check
   there too. A bespoke sim that flatters is exactly the xs_momentum trap.

Mainnet OFF throughout. No auto-live. A KILL is a valid, informative outcome.

---

## QA HONESTY-GATE VERDICT (2026-07-02): PASS 6/6 — research-validated, NOT live
QA independent reproduction (`scratchpad/qa_trend_overlay.py`, different data-path groupby ts//86.4M) matched EXACTLY
(every number incl. switches/inMkt) → two independent implementations agree = anti-pandas-bug safeguard met. No-look-ahead
confirmed via shift0(cheat)/shift1(real)/shift2(late) probe (cheat vastly outperforms → no leak; shift2 robust). Criteria:
(a) reproduce ✓ (b) no-look-ahead ✓ (c) DD reduced 2 assets × 2 OOS = 4/4 ✓ (d) Sharpe≥hold 3/4 OOS (BTC-H2 misses 0.02) ✓
(e) band-robust: DD across all 7 N ✓, Sharpe broad (BTC weak N≥225) ✓ (f) survives 0.1%/switch ✓.
**Mandatory caveats:** DD reduced NOT eliminated (−58..−64% still large); BTC overlay LAGS hold on return (+651 vs +752 =
insurance premium — return-boost is NOT claimed); TSMOM is known (Faber/AQR), robust because real not secret; survivorship
FAVORS the DD-claim (understates benefit). **PASS = validated risk-managed overlay, NOT live.** Next = #014 live-readiness
(execution-path, funding-if-perp, close→fill timing, engine cross-check). Then user-online + full re-gate before any mainnet.
Mainnet OFF, no auto-live, no APPROVE.
