# Trend-overlay #014 — VN generalization test (2026-07-03, PM/Quant)

**Question:** Does the QA-validated SMA200 long/flat overlay (drawdown-reduction claim) generalize to
Vietnamese stocks — a market fully independent of US/crypto (strongest available OOS test)?

**Method:** identical validated methodology (`research/trend_overlay_vn_test.py`), reused exactly:
`pos = (close>SMA200).shift(1)` (no look-ahead), `ret = pos*r − |pos.diff|*FEE`, Sharpe ann=√252.
Data: `data_store/stock_vn/<SYM>/1d` (27 syms incl VNINDEX, ~2009→2026, dups=0/nan=0, gaps=Tet/holiday).
Fee = **0.25%/side** primary (VN brokerage ~0.15-0.2% + 0.1% sell tax); sensitivity 0.15/0.35%.

## Result — DOES NOT generalize to single names; DOES hold on the index
- **VNINDEX (cleanest test):** hold +274%/DD−45%/Sh0.53 → overlay +141%/**DD−32%**/Sh0.47. DD reduced
  −45→−32, return lags (insurance premium), Sharpe ~flat. **Consistent with the crypto-majors finding.**
- **26 tradeable stocks, aggregate — the DD-reduction claim FAILS:**
  - DD-reduced (overlay shallower): **14/26** (≈ coinflip), median dDD +2.0% (≈0).
  - Sharpe-improved: **5/26**, median dSharpe **−0.14** (worse).
  - Return-beats-hold: 3/26 (expected minority = premium).
  - Fee sensitivity (DD-reduced count): 16/14/13 of 26 at 0.15/0.25/0.35%/side → **NOT a fee artifact; it's whipsaw.**
  - Whipsaw casualties: VCB +805%→−20% (179 switches), BID +607%→−14%, STB DD −61%→−80%, VPB/VRE DD worse.

## Interpretation (honest)
The original crypto validation was on **BTC/ETH = the de-facto market index of crypto**, not single alt-coins.
The correct VN analog is **VNINDEX**, which DOES reduce drawdown (−45→−32), consistent. On **individual VN
stocks** (higher idiosyncratic noise + more SMA200 crosses + higher VN costs) the SMA200 filter gets whipsawed,
so DD-reduction collapses to ~coinflip and Sharpe degrades.

**Verdict:** #014's drawdown-reduction edge is an **INDEX / aggregate-level trend-following effect**, not a
property that transfers to arbitrary single instruments. This BOUNDS the claim — it does not refute #014
(michu trades BTC/ETH = majors, the index-analog where it holds) but warns: do NOT assume the overlay helps
any single noisy name. A diversified basket / index is where the DD-reduction is reliable.

## US cross-check (2026-07-03) — CONFIRMS the index-vs-single-name split across a 3rd market
Same overlay on `data_store/stock/<SYM>/1d` (14 US syms, ~2016→2026 incl COVID+2022 bear, fee 0.05%/side):
- **INDEX (SPY/QQQ): DD-reduced BOTH + Sharpe-improved BOTH** — SPY −34%→−21%/Sh+0.08, QQQ −35%→−23%/Sh+0.07.
- **12 single names: DD-reduced 8/12, Sharpe-improved only 4/12** (Sharpe usually degrades; META/NVDA/XOM the
  DD-reduction stars, but JNJ/V/WMT/MSFT worse). US fee is **5× lower than VN** yet single names STILL degrade
  Sharpe → confirms the failure is **whipsaw / idiosyncratic noise, not transaction cost.**

**Cross-market synthesis (crypto majors + SPY/QQQ + VNINDEX all reduce DD; VN & US single names ≈ coinflip):**
the overlay's drawdown-reduction is an **INDEX / aggregate-level trend-following effect**, robust across 3
independent markets on the DIVERSIFIED aggregate, and NOT reliable on arbitrary single instruments. This
strengthens #014 (michu trades BTC/ETH = the crypto index-analog = the regime where it holds) and sharply
bounds it (single-name application would need a basket).

**Status:** research generalization probe (PM, single run per market; the 3-market concordance is the robustness
check). If leaned on for a live decision, QA should independently reproduce (as done for the crypto validation).
Not a live change. Mainnet OFF.
