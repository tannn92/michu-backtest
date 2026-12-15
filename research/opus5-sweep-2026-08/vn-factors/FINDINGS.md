# VN (HOSE) systematic factors — VERDICT: KILL ×3 (momentum, reversal, low-vol)

*Opus5 subagent 2026-08-26 (PM saved the report — subagent guardrail). Pre-reg:
`PREREG.md` frozen first. Evidence: fetch/panel/factor/sim/QA scripts + `outputs/00..06`
raw stdout (380 lines). Data: 1,554 VN tickers ALL exchanges incl. 227 delisted +
319 mid-sample deaths (VCI serves dead tickers — survivorship handled), 2009-09→2026-08,
TRAIN 60% / TEST 40% run once. Full report text in the session transcript; this file is
the condensed record.*

## Verdicts (long-only vs VN-Index, net of VN microstructure)

| Factor | FULL excess vs index | TRAIN→TEST | Verdict |
|---|---|---|---|
| Momentum 12-1 quintile | **−9.9%/yr** (β 1.21, maxDD −71.6% vs index −46.1%) | +3.6% → −8.2% (9/9 variants negative TEST) | KILL |
| 1-week reversal | **−36.3%/yr** | wrong-signed BOTH halves | KILL (dứt khoát) |
| Low-vol quintile | −1.4%/yr, ΔmaxDD WORSE −7.1pp | −3.8% → +2.5% (sign flip = regime not edge) | KILL for the actionable claim |

Best of all 42 configs measured vs the index: LOWVOL TEST +2.52%/yr — which is −3.79%/yr
on TRAIN. Nothing survives, so no multiplicity correction is even needed.

## The load-bearing findings

1. **VN does NOT mean-revert at the weekly horizon — it CONTINUES** (rank-IC past5d→fwd5d
   = −0.008; loser-minus-winner −0.21%/wk, consistent in both halves). Retail overreaction
   shows up as limit-up chases and consecutive limit-down runs, not bounces. And weekly
   quintile rotation = 77× turnover ⇒ ~30%/yr fees kills anything at this horizon anyway.
2. **T+2.5 settlement costs ≈ 0.0%/yr** at monthly rebalance (+0.17% weekly) — and the
   blocked 1-day holding window has NO alpha either (gross excess −10.4%): nothing was
   being blocked. Price limits ±5/7% lock 4.4%/3.8% of name-days but cost only
   0.12–1.21%/yr — their bigger value is as a free data-error detector.
3. **The methodological discovery: ranking VN stocks by recent liquidity is a NEGATIVE-
   alpha attention screen.** New entrants to a turnover-ranked universe ran +25.4% in the
   prior 12M and return −6.5% over the next 12M; high-turnover quintile −7.3%/yr vs
   low-turnover −1.6%/yr (~5.8pp attention effect). EW-UNIV benchmark −1.9%/yr vs index
   +7.1%/yr — ANY factor scored vs an EW liquid-universe benchmark fakes large excess by
   merely avoiding the speculated names. That was most of low-vol's apparent +7.8%/yr.
4. **Every equal-weighted quintile basket loses to VN-Index over the full sample** —
   index returns concentrate in a few mega-caps; equal-weighting a liquidity-screened VN
   universe is the losing move almost regardless of factor.
5. Low-vol "factor" is really a ~12-name permanent defensive blue-chip basket (83%
   month-over-month membership retention; VNM 85% of periods, FPT 74%, VCB 65%...).
6. Survivorship quantified: EW buy-and-hold of TODAY's VN30-core = +15.75%/yr vs index
   +7.06%/yr → backtesting today's blue chips gifts ~+8.7pp/yr you cannot earn in real
   time (bigger than every effect measured here).

## QA machinery (why the KILLs are trustworthy)

Null (random quintiles, 20 seeds): excess −0.71%/yr (concentration drag = the TRUE zero
line, no look-ahead); oracle signal → +340%/yr (signal reaches P&L); lag-shift and cost
monotonicity behave; accounting corr 0.9983. One real look-ahead bug in an auxiliary L/S
helper caught and fixed (`vn_factors.ls_spread` slice), main simulator was always clean.

## Disclosed deviation

Pre-reg's primary benchmark (EW-UNIV) proved contaminated (§3 above); factors re-scored
vs VN-Index (what the owner can actually buy via ETF). This TIGHTENS the bar — cannot
manufacture a false PASS. Low-vol is INCONCLUSIVE by pre-reg letter, KILL for the
actionable claim; both readings documented.

## Limits (agent-disclosed)

VN-Index is price-only (TR ~+1.5-2%/yr higher → strengthens the KILLs); residual
survivorship in VCI's delisted set (optimistic direction); rf=0 in Sharpe (both sides);
value/quality/size untested (no fundamentals panel); scratch data not in data_store
(Data role would need to re-pull for durable storage).

## For the owner's MANUAL VN trading (research-only takeaways)

- Đừng đua mã đang hot thanh khoản: nhóm được chú ý nhiều nhất mang alpha ÂM ~6-7%/yr.
- Mã vừa chạy +25% và mới nổi lên bảng thanh khoản: trung vị −6.5% trong 12 tháng sau.
- Cắt lỗ kiểu "bắt dao rơi tuần" ngược thống kê: VN tiếp diễn, không hồi.
- Rổ tự xây equal-weight khó thắng index — index VN ăn nhờ vài mega-cap.
