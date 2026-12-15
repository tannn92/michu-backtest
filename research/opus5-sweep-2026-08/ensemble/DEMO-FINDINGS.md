# Trend-confluence demo — verdict: KILL (illustrative, as pre-declared)

Run 2026-08-26 (`trend_confluence_demo.py`, BTC+ETH 1d, costs 6.5bps/side, split 2024-01).

## Why it fails — the numbers
1. **Components are 0.62–0.78 correlated** (all trend filters by construction). Under the
   frozen ensemble pre-reg's <0.6 correlation gate, these pairs would not even be admitted.
   Confluence needs INDEPENDENT information; three thermometers don't beat one.
2. **No variant wins consistently across assets** (TEST net Sharpe):
   | variant | BTC | ETH |
   |---|---|---|
   | sma200 alone (live) | 0.75 | **0.62** |
   | 1-of-3 | 0.85 | 0.24 |
   | 2-of-3 (user's idea) | 0.63 | 0.50 |
   | 3-of-3 | **0.92** | 0.45 |
   BTC's best (3-of-3) is ETH's near-worst; 2-of-3 is worse than the single filter on BOTH.
   TRAIN and TEST also disagree on the winner → picking any variant = mining asset/period luck.
3. 2-of-3 does not even reduce drawdown (BTC −31.5% = same as single; ETH −38.5% ≈ same).

## Honest conclusion
AND-ing correlated trend signals only shifts whipsaw timing — no robust edge added over the
live SMA200 filter. The user's confluence intuition is right in general but requires
**independent** components. That is exactly what the frozen `../ensemble-prereg.md` waits
for: if any of the 5 running campaigns (funding-carry / session / lead-lag / VN / listing)
returns a PASS-or-marginal signal, it is orthogonal-by-construction to trend and the K-of-N
combination will be evaluated per the pre-registered rules. No deploy change from this demo.
