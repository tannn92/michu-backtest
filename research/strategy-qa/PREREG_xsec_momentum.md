# QA PRE-REGISTRATION — fable Idea 14/15 market-neutral cross-sectional momentum (43 perp)

Locked BEFORE running QA independent runner. Ref: pm-30270 honesty-gate.
fable CLAIM (from FINDINGS.md): lb7 skip7 rebal7, MN L/S tercile, maker 1.5bps/side.
  IS(<2024-01-01) SR 0.57 t=1.41 ; **OOS(>=2024-01-01) SR 1.27 t=2.01** ; annNet +18/+22%.
  Evidence: beats EW (EW OOS NEGATIVE); beats random-portfolio pctile 93/100; MN>>legs (long 0.21/short 0.35); taker-robust SR~1.15.

## Independence (data-path DIFFERENT from fable)
- fable eligibility = cumulative `notna().sum() >= min_hist+lb+skip`. QA = **explicit first-real-bar index** (first bar volume>0) then eligible when `t - first_bar >= min_hist+lb+skip`. Same intent, different code.
- QA writes own rank (rank-based & raw-return both), own MN tercile weights, own return accrual. NOT importing fable lib.

## Reproduce gate (lock the band NOW)
- **Reproduces** if QA independent OOS SR in [0.90, 1.60] AND t>1.7. Report exact deviation vs 1.27.
- **Fails to reproduce** if OOS SR < 0.70 OR t < 1.5.

## No-look-ahead (must all hold)
- rank uses only close <= t ; weights applied to returns t+1.. ; teeth: shift signal +1 bar must DEGRADE (proves signal is live, not leaked).

## Key-evidence sub-claims (each PASS/FAIL)
- (a) MN OOS SR > EW OOS SR  AND  EW OOS SR < 0 (negative).
- (b) MN OOS SR > 90th pctile of N random equal-count L/S portfolios.
- (c) MN OOS SR > max(long-only leg SR, short-only leg SR).
- (d) cost-robust: with taker (4.5bps+1 slip/side) OOS SR still > 0.70.

## STRESS — the crux (IS-weak/OOS-strong inversion). Data-truncation confound is PRIMARY.
Established fact (QA verified): store TRUNCATES majors. ETH first-bar 2024-06-30; SOL/XRP/AAVE/NEAR/JTO/WLD/ZEC all 2025-01-06 (data-pull artifact). Universe 11(2020)->27(2023)->43(2026). IS lacks majors; OOS gains them.
- **S1 common-universe**: restrict BOTH IS+OOS to coins with first-bar <= 2021-12-31 (present in both). If OOS SR collapses (<0.70) => OOS>IS is universe-mismatch artifact, NOT robustness.
- **S2 drop-late-entrants**: exclude every coin first-bar >= 2024-01-01 from whole run. OOS SR still >0.70?
- **S3 sub-period**: OOS split into 2024 / 2025 / 2026 calendar. Robust across all, or concentrated in one (esp. when majors enter)?
- **S4 leave-one-coin-out** on OOS: does dropping any single coin drop OOS SR below 0.70? (concentration risk).

## VERDICT rule (lock now)
- **REPRODUCES-ROBUST**: OOS SR reproduces in band AND survives S1 (common-universe) OR S2 (drop-late) with SR>0.70 AND passes >=3/4 key-evidence AND S3 not single-period-concentrated.
- **REPRODUCES-FRAGILE**: reproduces headline but evaporates under S1 AND S2 (SR<0.70 both) => edge is IS/OOS universe-mismatch + regime artifact; forward expectation ~ conservative near-zero.
- **FAILS-TO-REPRODUCE**: headline OOS SR not in band independently.
- Report deviation honestly regardless. No-APPROVE, Mainnet OFF, parallel to forward-monitoring, not urgent.
