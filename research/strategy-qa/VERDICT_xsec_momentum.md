# QA VERDICT — fable Idea 14/15 MN cross-sectional momentum (43 perp)  [pm-30270 honesty-gate]

Independent runner: `research/strategy-qa/qa_xsec_repro.py` (data-path = explicit first-real-bar PIT,
own rank/MN-tercile/accrual; NOT importing fable lib). Pre-reg: `PREREG_xsec_momentum.md` (locked before run).

## Verdict: **REPRODUCES — structural-robust, but REGIME-FRAGILE (2026 reversal). Not a refute; not a clean pass.**
Edge tái hiện độc lập & chính xác. KHÔNG phải PIT-leak / universe-truncation-artifact / coin-concentration
(3 confound đều bị bác bởi chính stress QA). Điểm yếu thật là TEMPORAL: mất tiền 2026 YTD → forward conservative.

## 1. Reproduce (PASS, exact)
QA independent OOS SR **+1.27 t=+2.01** (band [0.90,1.60], t>1.7) — khớp fable từng chữ số. IS 0.54/t1.35 (~fable 0.57).
Data-path khác vẫn ra cùng số => fable không lỗi code, không PIT-leak trong reproduction.

## 2. No-look-ahead / PIT (PASS)
- Explicit first-real-bar PIT (độc lập với fable's cumulative-notna) → cùng kết quả.
- Stale-signal teeth (shift +1 bar): IS 0.54→0.19, OOS 1.27→1.01 — signal DEGRADE khi làm cũ => live, không leaked.
  (OOS degrade nhẹ hơn IS: OOS momentum ít nhạy lag hơn — slow-moving, không phải leak.)

## 3. Key-evidence (4/4 PASS)
- (a) MN OOS 1.27 > EW OOS −0.13, và EW OOS NEGATIVE ✓ (fable −0.13 khớp).
- (b) MN OOS 1.27 = pctile **98** vs 200 random L/S (random mean −0.09, p90 +0.75) ✓.
- (c) MN 1.27 >> long-only 0.21, short-only 0.35 ✓ (khớp fable legs). L/S strip beta → Sharpe cao dù mỗi leg return thấp/âm.
- (d) Taker 5.5bps/side: OOS SR **1.11** (>0.70) ✓ cost-robust.

## 4. IS-weak/OOS-strong STRESS — confound hunt
Data fact (QA verified): store truncates majors — ETH first-bar 2024-06-30; SOL/XRP/AAVE/NEAR/JTO/WLD/ZEC all 2025-01-06.
- **S1 common-universe (23 coin first-bar<=2021, cả IS+OOS): OOS SR 1.37** — KHÔNG sụp. => universe-mismatch KHÔNG phải nguyên nhân OOS>IS.
- **S2 drop late-entrants (bỏ 11 coin first-bar>=2024): OOS SR 1.17** — KHÔNG sụp. => edge không do majors-mới-vào.
- **=> Giả thuyết confound #1 của QA (data-truncation giải thích edge) BỊ BÁC bởi chính data. Trung thực: tôi nghi sai.**
- Coin-concentration: leave-one-out OOS SR ≥0.93 mọi coin (load-bearing nhất: RUNE 0.93) => không concentrated 1 coin.
- **TEMPORAL (điểm yếu thật): OOS 2024 SR +1.89 | 2025 +1.94 | 2026 −1.79 (ann −26.7%, tot −13%, n=183).**
  Edge tập trung 2024-25, ĐẢO ÂM regime gần nhất. OOS 1.27 = 2 năm tốt trộn nửa năm xấu gần nhất.

## 4b. PROACTIVE addendum (qa_xsec_robust.py) — forking-paths + 2026 drill
- **FORKING-PATHS (new, serious):** full grid lb×skip×rebal (12 cells fable searched) — ONLY (7,7,7)=OOS 1.27. Next-best 0.66. Grid mean +0.08 (~0), only **1/12 cells OOS>0.7**, lb=90 mostly NEGATIVE. Headline is the grid's BEST cell => t=2.01 undeflated for multiple-testing is meaningless. fable FINDINGS claims "robust 11/12 cells" — my INDEPENDENT grid does NOT reproduce that robustness (only headline cell strong). Flag honestly.
- **2026 decay is STEADY not outlier:** 2026 monthly mostly negative (01 −11.8%, 04 −5.6%); drop-worst-3-days 2026 SR still **−0.99** (from −1.79), winrate 45%. Systematic momentum-reversal in recent regime, not a single shock.
- => headline SR 1.27 = (best-of-grid selection) × (2 good years) with edge already reversing 2026. Both push forward expectation DOWN.

## 5. Honesty-gate conclusion → forward expectation
- Edge tái hiện chính xác, không artifact PIT/universe/coin/luck. NHƯNG headline 1.27 là (a) BEST-of-grid cell (forking-paths: 1/12 cell OOS>0.7) × (b) 2 năm tốt, với edge ĐÃ reversing đều 2026.
- **Forward expectation: near-zero-to-NEGATIVE** (điều chỉnh xuống sau addendum 4b: forking-paths + 2026 steady-decay). Con số 1.27 KHÔNG phải kỳ vọng forward; kỳ vọng thực tế gần grid-mean ~0, rủi ro âm nếu reversal regime tiếp diễn.
- Recommendation (không phải approve): OK cho bước-2 (HL execution feasibility + funding model → forward-PAPER) NHƯNG:
  (i) forward-paper phải track live như một regime-test (kỳ vọng ~0, không 1.27);
  (ii) funding P&L cho alts CHƯA model (fable flag) — bước-2 phải bổ sung, có thể ăn hết edge maker-thin;
  (iii) turnover 1.41/rebal tuần × maker-fill-realism (adverse-selection, bài học rsi2) chưa test cho basket 43-coin → execution feasibility là gate riêng.
- Mainnet OFF, no-live, no-APPROVE. Song song forward-monitoring, không vội.
