# Funding-aware throttle on the SMA200 franchise — VERDICT: KILL

*Fable fork 2026-08-26 (PM saved the report — subagent guardrail). Pre-reg `PREREG.txt`
frozen first. Evidence: `fetch_funding.py`, `throttle_test.py`, `results.csv` (102 rows),
`out_grid.txt`, `out_hl_robustness.txt`, `scratch/funding_*.parquet` (fresh Binance
funding BTC/ETH/SOL → 2026-08-26). 112 declared evaluations, 0 post-hoc selections.*

## The decision decomposition (TEST 2024→2026-08, median across V1 grid, pp of notional)

| symbol | funding saved | trend P&L lost | churn | net delta | cells improving Sharpe |
|---|---|---|---|---|---|
| BTC | +2.1 | **−8.5** | −0.5 | −7.1 | **0/8** |
| ETH | +2.6 | −3.7 | −0.4 | +0.2 | 4/8 |
| SOL | +3.7 | **−26.5** | −0.6 | −14.7 | 1/8 |

**The throttle loses ~3–10× more trend P&L than it saves in funding.** Frozen rule
required ≥60% cells improving on BOTH BTC and ETH → BTC 0% → KILL, no cherry to pick.

## The structural insight (worth remembering)

**Extreme funding occurs INSIDE the strongest trend legs** (melt-ups) — throttling on
expensive funding sells exactly the days the franchise exists to capture. Confirmed
from the opposite side by the funding-carry campaign (funding-extreme = squeeze/momentum
periods). V2 ("throttle only when funding extreme AND trend weak") fired on ~0 days —
high funding and near-SMA200 almost never coincide, proving there is NO cheap corner.
TRAIN's lone bright spot (BTC 75% improving) sign-flipped to 0% on TEST = regime luck.

## HL-native robustness (the venue actually traded)

HL funding drag ≈ 2× Binance over 2024→2026-07 (BTC 31pp vs 16pp paid) — consistent
with the carry agent's 1.3–2.5× level finding. Throttle still fails (4/8 BTC, 2/8 ETH);
the T=40%/yr corner occasionally helps (best ETH cell dSharpe +0.27) but 20% cells hurt
everywhere — single-corner effect, exactly what the plateau requirement rejects.

## Honest residual

The franchise's funding drag (~12%/yr on the HL TEST window) is REAL and NOT
recoverable by exposure timing — it is the price of the exposure. Remaining honest
levers: execution-side improvements or venue choice. Out of scope.

## Ops note for Data

`data_store/funding/binance/` ends 2026-07-03 and lacks SOL; fresh full series to
2026-08-26 sits in this campaign's `scratch/` for proper ingestion.
