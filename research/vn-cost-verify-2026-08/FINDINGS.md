# FINDINGS — campaign `vn-cost-verify-2026-08`

*Researcher (opus5), 2026-08-30. Resolves the PARKED kill-type-2 verdict on **V1** of
`vn30f-suite-2026-08` (VN30F1M overnight-after-up-day) by verifying the real all-in cost.*
*PREREG frozen after Task A, before any Task B computation: `PREREG.txt`,*
*sha256 `48889be13ea807b33f809331b77ca1b6b0465faaca660e4987ea815b15255fa2`.*
*Task B run (single execution): `out_v1.txt` + `v1_results.csv` + `cost_table.csv` +
`flat_point_ladder_exclroll.csv`. Script: `v1_cost_rerun.py` (imports the parent harness's
statistical machinery rather than re-implementing it).*

**This is not a new look.** Same signal, same data, same conventions, same roll treatment as the
parent campaign. The only input that moved is the cost — the axis the parent PREREG §4 already
declared as "an ASSUMPTION, not a verified broker schedule". Multiplicity budget is unchanged
(parent n_trials = 20); this adds zero signed trials.

---

## 0. HEADLINE

| | |
|---|---|
| **Verified all-in cost, VN30F1M round trip, at today's level (~1,785)** | **0.383 pt (best) / 0.423 pt (median) / 0.602 pt (worst)** = 2.15 / 2.37 / 3.37 bps |
| Parent's assumed cost | 0.50 pt flat = 2.80 bps today, but **6.67 bps in 2017** |
| **The parent's error was structural, not a level error** | it modelled the tax (which is **proportional to notional**) as a **fixed point cost**. Average cost actually charged over the sample: parent **4.477 bps** vs verified median **2.770 bps** — the parent over-charged by **62%** on average and by **2.0×** in the early years |
| **V1 net Sharpe at verified cost** (L1, excl-roll primary, full sample) | **BEST 1.351 / MEDIAN 1.271 / WORST 0.912 / WORST+1-tick 0.507** (was 0.888) |
| **VERDICT (frozen rule R1: ≥0.70 @median AND >0 @worst)** | **PASSES → V1 moves PARKED → FORWARD-NOTE** |
| **But** | **P5 (beats-the-beta) now FAILS at best/median cost** — the cheaper cost rescues the **overnight beta**, not the conditioning. See §4. |
| **Practical blocker (unchanged)** | michu has **no VN execution infrastructure**. This is a note for the human, **not a build**. |

---

## 1. TASK A — THE VERIFIED COST TABLE

### 1a. Fee schedule as verified (2026-08-30, 15 public web requests)

| # | Line item | Amount | Unit | Evidence grade | Source |
|---|---|---|---|---|---|
| 1 | **HNX exchange fee** (giá dịch vụ giao dịch) | **2,700 VND** | per contract, **per side** | primary, and identical across all 5 brokers checked | [DNSE](https://hdsd.dnse.com.vn/san-pham-dich-vu/sp-giao-dich-chung-khoan-phai-sinh/faq-phai-sinh), [Pinetree](https://pinetree.vn/post/20240711/thue-phi-chung-khoan-phai-sinh/), [thuvienchungkhoan](https://thuvienchungkhoan.vn/chi-phi-giao-dich-hop-dong-tuong-lai-vn30/) |
| 2 | **VSDC position-management / clearing** | **2,550 VND** | per contract — **per side** *or* **per position-day**, see U1 | primary, but the **unit conflicts** between sources | [DNSE](https://hdsd.dnse.com.vn/san-pham-dich-vu/sp-giao-dich-chung-khoan-phai-sinh/faq-phai-sinh) (per side), [Pinetree](https://pinetree.vn/post/20240711/thue-phi-chung-khoan-phai-sinh/) (per contract **per day**, "charged daily for overnight holdings") |
| 3a | Broker commission — **DNSE** | **1,000 VND** | per contract per side | primary (broker's own docs) | [DNSE](https://hdsd.dnse.com.vn/san-pham-dich-vu/sp-giao-dich-chung-khoan-phai-sinh/faq-phai-sinh) |
| 3b | Broker commission — **Pinetree** | **2,000 VND** (<200 HĐ/day) / **1,000 VND** (≥200 HĐ/day) | per contract per side | primary (broker's own site) | [Pinetree](https://pinetree.vn/post/20240711/thue-phi-chung-khoan-phai-sinh/) |
| 3c | Broker commission — **VNDIRECT** | **2,000 VND** online, **negotiable to 0** with a broker agreement | per contract per side | primary (broker's own support site) | [VNDIRECT support](https://support.vndirect.com.vn/hc/vi/articles/41131353413529-FAQ-Bi%E1%BB%83u-Ph%C3%AD-t%E1%BA%A1i-VNDIRECT), [VNDIRECT derivatives](https://support.vndirect.com.vn/hc/vi/articles/14424622310937-Giao-d%E1%BB%8Bch-ch%E1%BB%A9ng-kho%C3%A1n-ph%C3%A1i-sinh-t%E1%BA%A1i-VNDIRECT) |
| 3d | Broker commission — **TCBS** | **500 – 2,500 VND** by account package; **0** on the iWealth Pro package | per contract per side | **secondary** — TCBS's own fee page returned **HTTP 403**; figure is from the search index / affiliate page | [TCBS help (403 on fetch)](https://help.tcbs.com.vn/bieu-phi-giao-dich-chung-khoan-phai-sinh/), [affiliate](https://motaikhoantcbs.com/phi-giao-dich-phai-sinh-tcbs/) |
| 3e | Broker commission — **SSI** | **3,000 – 5,000 VND** | per contract per side | **secondary** — third-party comparison page, not SSI's own schedule | [comparison page](https://motaikhoantcbs.com/phi-giao-dich-tcbs-va-ssi-ben-nao-thap-hon/) |
| 3f | Broker commission — **VPS** | **UNVERIFIED** | — | VPS's official PDF fee schedule (eff. 05/05/2025) is a **binary PDF that would not extract**; only the 2,700 VND HNX pass-through was recoverable | [VPS PDF](https://images.vps.com.vn/2025/files/bieu-phi-giao-dich-chung-khoan-phai-sinh-05052025-cd8e.pdf) |
| 4 | **Margin-asset management** (phí quản lý tài sản ký quỹ) | **0.0024% / month** of cumulative daily margin balance, **min 100,000 / max 1,600,000 VND per account per month** | account-level, monthly | primary, two independent brokers agree exactly | [DNSE](https://hdsd.dnse.com.vn/san-pham-dich-vu/sp-giao-dich-chung-khoan-phai-sinh/faq-phai-sinh), [Pinetree](https://pinetree.vn/post/20240711/thue-phi-chung-khoan-phai-sinh/) |
| 5 | **PIT on derivatives** | **0.1% per transfer**, on a base of `settlement_px × multiplier × qty × (IM ÷ 2)` | per side | primary, legal text + **4 independent numeric cross-checks** (§1b) | [Thông tư 87/2026/TT-BTC via LuatVietnam](https://luatvietnam.vn/tin-van-ban-moi/tu-01-7-2026-thue-tncn-voi-chuyen-nhuong-chung-khoan-phai-sinh-la-01-moi-lan-chuyen-nhuong-186-110281-article.html), [Thanh Niên (quotes "tỷ lệ ký quỹ ban đầu chia (:) cho 2")](https://thanhnien.vn/giao-dich-chung-khoan-phai-sinh-nop-thue-thu-nhap-ca-nhan-01-185260416113216955.htm) |
| 6 | **Initial margin (VSDC)** | **17%** of contract value (13% until 2022-12-15) | — | primary | [VSD](https://www.vsd.vn/vi/ad/164521), [Vietstock 2025](https://vietstock.vn/2025/01/ty-le-ky-quy-ban-dau-doi-voi-hdtl-chi-so-vn30-hieu-luc-tu-ngay-17-01-2025-4186-1262146.htm), [13%→17% eff. 15/12/2022](https://xaydungchinhsach.chinhphu.vn/tu-15-12-dieu-chinh-ty-le-ky-quy-chung-khoan-phai-sinh-119221212230618064.htm) |
| 7 | Margin deposit/withdrawal | 5,500 VND per transfer (11,000 per cycle) | per transfer | primary | [DNSE](https://hdsd.dnse.com.vn/san-pham-dich-vu/sp-giao-dich-chung-khoan-phai-sinh/faq-phai-sinh), [Pinetree](https://pinetree.vn/post/20240711/thue-phi-chung-khoan-phai-sinh/) — not a per-trade cost, excluded |

### 1b. The tax is the dominant term — and it was the one genuinely worth verifying

`PIT_per_side = 0.1% × P × 100,000 × (17% ÷ 2)` → **0.0085% of notional per side = 0.85 bps**;
**round trip = 1.70 bps of notional, and this is a CONSTANT in every era** (it is proportional to
the index, so it does not shrink or grow in bps terms as the index moves).

Four independent numeric cross-checks, all consistent, which is why I treat this as *verified*
rather than *assumed*:

| Source | Stated example | Implied per-side rate | Consistent with `0.1%×IM/2`, IM=17%? |
|---|---|---|---|
| [VNDIRECT knowledge base](https://www.vndirect.com.vn/kien-thuc-co-ban/chung-khoan-phai-sinh/) | `0.1% × 1000 × 100,000 × 2 × 17% / 2 = 17,000 VND` (open+close at 1,000 pts) | 8,500 / side | ✓ exact |
| [Pinetree](https://pinetree.vn/post/20240711/thue-phi-chung-khoan-phai-sinh/) | 1 contract at 1,000 pts → 17,000 VND | 8,500 / side | ✓ exact |
| [thuvienchungkhoan](https://thuvienchungkhoan.vn/chi-phi-giao-dich-hop-dong-tuong-lai-vn30/) | at 2,022 pts: 17,187 VND/side, 34,374 VND RT | 0.0085% | ✓ exact |
| [DNSE](https://hdsd.dnse.com.vn/san-pham-dich-vu/sp-giao-dich-chung-khoan-phai-sinh/faq-phai-sinh) | 1 contract at 2,000 pts, IM 18.48% → total outlay **37,006,500 VND** | margin 36,960,000 + fees 12,500 (=1,000×2 + 2,700×2 + 2,550×2) leaves **34,000 VND tax RT** | ✓ exact (0.1%×2,000×100,000×0.085×2) |

**A reported conflict, resolved by arithmetic:** DNSE's *prose* labels the tax "0.05% of transaction
value". Taken literally that is 10 bps round trip — which would kill this strategy outright (§5).
But **DNSE's own worked example implies 34,000 VND, i.e. exactly the `IM/2` formula**, so the "0.05%"
label is loose wording, not a different schedule. This is recorded because it is the single number in
the build-up that, if wrong, reverses the verdict.

**Regulatory currency:** the governing instrument as of today is **Thông tư 87/2026/TT-BTC** under
**Nghị định 253/2026/NĐ-CP**, effective **2026-07-01** — i.e. **eight weeks old**. It keeps both the
0.1% rate and the `IM ÷ 2` base. Public debate at the time
([Diễn đàn Doanh nghiệp](https://diendandoanhnghiep.vn/giao-dich-chung-khoan-phai-sinh-chiu-thue-0-1-can-nhin-ro-ban-chat-10177323.html))
was about whether a transaction tax is fair at all, not about the base.

### 1c. Cost in index points per round trip (the answer to the task's question)

Frozen build-up (PREREG §2), fixed VND per **round trip**:

| Case | broker ×2 | HNX ×2 | VSDC | margin-acct | **fixed VND RT** |
|---|---|---|---|---|---|
| BEST | 0 | 5,400 | 2,550 | 0 | **7,950** |
| MEDIAN | 4,000 | 5,400 | 2,550 | 0 | **11,950** |
| WORST | 10,000 | 5,400 | 5,100 | 9,300 | **29,800** |
| WORST+TICK | 10,000 | 5,400 | 5,100 | 9,300 + 20,000 slippage | **49,800** |

`cost_RT(points) = fixed_VND/100,000 + 0.00017 × P` (the second term is the 1.70 bps PIT).

| Index level | BEST | MEDIAN | WORST | WORST+TICK | *parent's 0.50 pt* |
|---|---|---|---|---|---|
| **1,785** (VN30F1M today) | **0.383 pt** / 2.15 bps | **0.423 pt** / **2.37 bps** | **0.602 pt** / 3.37 bps | 0.801 pt / 4.49 bps | 0.500 pt / 2.80 bps |
| 2,009 (last bar in repo, 2026-07-03) | 0.421 / 2.10 | 0.461 / 2.30 | 0.640 / 3.18 | 0.840 / 4.18 | 0.500 / 2.49 |
| 1,199.8 (sample mean) | 0.284 / 2.36 | 0.324 / 2.70 | 0.502 / 4.18 | 0.702 / 5.85 | 0.500 / 4.17 |
| 750 (2017 low) | 0.207 / 2.76 | 0.247 / 3.29 | 0.426 / 5.67 | 0.626 / 8.34 | 0.500 / **6.67** |

**The finding in one line:** at *today's* level the parent's 0.50 pt guess was **fine** (it sits between
median and worst). What was wrong is that the parent held it fixed **in points** across a sample where
the index went 750 → 2,009, so it charged **6.67 bps in 2017** for a cost that could not exceed
**3.3 bps**. The tax — the largest single component — is proportional to notional and therefore a
**flat 1.70 bps in every era**; only the ~8k–30k VND of fixed fees shrink in bps as the index rises.

### 1d. Margin (capital-efficiency context, not a P&L input)

VSDC initial margin **17%** of contract value → at 1,785 pts a contract is **178,500,000 VND ≈ $6,790**
notional against **30,345,000 VND ≈ $1,155** of initial margin. Brokers require a buffer above the
VSDC minimum (DNSE's own example uses **18.48%**). VSDC re-set the VN30/VN100 futures IM effective
[2025-12-19](https://vietstock.vn/2025/12/ty-le-ky-quy-ban-dau-doi-voi-hdtl-chi-so-vn30-va-hdtl-chi-so-vn100-hieu-luc-tu-ngay-19-12-2025-4186-1382262.htm)
— the new rate was not recoverable within the request budget, and it matters twice over, since **IM is
also the tax base multiplier**.

---

## 2. TASK B — THE V1 LADDER AT VERIFIED COST

**Machinery check first.** `v1_cost_rerun.py` imports `load_daily`, `expiry_days`, `summarise`,
`exposure_stats`, `halves`, `per_year`, `by_state` from the parent harness. Re-running the parent's own
flat-0.50-pt model through the new script reproduces the parent **exactly**:
Sharpe **0.888** (parent 0.888), net/exposure-day **3.922 bps** (parent 3.922), average cost charged
**4.477 bps** (parent 4.477). So every difference below is attributable to the cost input and nothing else.

**L1 — overnight LONG after an up-day, EXCL-ROLL (primary), full sample n=2,098, exposure 1,146:**

| Cost case | avg cost charged | net/exposure-day | t | net/calendar-day | **Sharpe** | ann | maxDD | halves | ×2 that case |
|---|---|---|---|---|---|---|---|---|---|
| **BEST** (7,950 VND) | 2.412 bps | +5.983 bps | +3.910 | +3.268 bps | **1.351** | +8.38% | −6.24% | 1.376 / 1.332 | 0.808 |
| **MEDIAN** (11,950) | 2.770 bps | +5.626 bps | +3.676 | +3.073 bps | **1.271** | +7.85% | −6.59% | 1.289 / 1.259 | 0.647 |
| **WORST** (29,800) | 4.368 bps | +4.029 bps | +2.633 | +2.201 bps | **0.912** | +5.51% | −8.12% | 0.898 / 0.934 | −0.076 |
| **WORST+TICK** (49,800) | 6.159 bps | +2.240 bps | +1.464 | +1.223 bps | **0.507** | +2.94% | −11.40% | 0.458 / 0.569 | −0.886 |
| *parent's 0.50 pt flat* | *4.477 bps* | *+3.922* | *+2.564* | *+2.142* | *0.888* | *+5.35%* | *−8.56%* | *0.815 / 0.980* | *−0.125* |

Gross is unchanged by definition: after-UP **+8.395 bps**, after-DOWN +1.723, unconditional +5.512.

**Sharpe is almost exactly linear in the fixed-VND leg** (−0.0201 Sharpe per 1,000 VND of round-trip
fixed cost, over the whole 7,950 → 49,800 range). This lets the unresolved U1 be answered without a
second run: if the 2,550 VSDC line is charged **per side** (DNSE's reading) rather than per position-day,
MEDIAN becomes 14,500 VND and **Sharpe ≈ 1.220** — still far above the 0.70 bar.

**Roll-treatment sensitivity (PREREG-frozen, ALL-DAYS):** Sharpe **0.898 / 0.830 / 0.523 / 0.178** for
BEST / MEDIAN / WORST / WORST+TICK. The verdict rule R1 (≥0.70 at median, >0 at worst) is therefore
satisfied under **both** roll treatments — though the parent's harsher P4 (which demanded the full
P1–P3 set under all-days) still fails, because all-days never reaches Sharpe 1.0.

**Per-calendar-year at MEDIAN verified cost (excl-roll)** — positive in **10 / 10 years**:

| 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| +7.52 | +2.18 | +1.45 | +4.89 | +3.33 | +0.80 | +4.24 | +0.65 | +3.27 | +7.27 |

(bps per calendar day; year Sharpes 6.04 / 0.92 / 1.01 / 1.13 / 1.95 / 0.33 / 2.31 / 0.48 / 1.81 / 1.86.)
**VNINDEX trend state:** UP 2.921 bps/day (Sharpe 1.589, n=1,389) vs DOWN 3.371 bps/day (Sharpe 1.031,
n=709) — it is not a bull-market artifact. **Legacy split:** IS 1.292 / OOS 1.255.

**Break-even cost (excl-roll):** **0.938 index points RT** on the flat-point parameterisation, or
equivalently **74,835 VND of fixed fees** on top of the verified 1.70 bps tax. Against the verified
median of 0.423 pt / 11,950 VND that is a **2.2× cost cushion** (1.9× under all-days). The parent's
kill said the edge "clears 1× cost by a factor of ~1.9 and dies at 2×" — measured against the *assumed*
cost. Measured against the *verified* cost it clears by ~2.2× and dies at ~2.2×.

**Where the improvement comes from (expected failure mode F1, partially realised).** The parent's
over-charge was 3.38 bps/trade in 2017 and only 0.20 bps/trade in 2026, so the uplift *is* skewed early:
H1 Sharpe moves 0.815 → 1.289 (+0.474) while H2 moves 0.980 → 1.259 (+0.279). But F1's damaging version
— "it only works in an era that no longer exists" — **does not hold**: the modern half clears 1.0 on its
own, 2026 YTD is the second-best year in the sample, and the OOS (≥2022) Sharpe is 1.255.

---

## 3. VERDICT

**R1 (frozen): net Sharpe ≥ 0.70 at MEDIAN verified cost AND > 0 at WORST → PASS.**
MEDIAN **1.271** ≥ 0.70 ✓ ; WORST **0.912** > 0 ✓. R2 (kill if <0.30 even at best) = False.

> ### V1 (VN30F1M overnight-after-up-day, registry idea 11b): **PARKED → FORWARD-NOTE**
> The kill-type-2 label ("killed by costs") is **withdrawn**. It was an artifact of modelling a
> proportional tax as a fixed point cost across a sample in which the index tripled. At the verified
> retail cost the book earns **+5.6 bps per exposure-day (t = 3.68), Sharpe 1.27, ann +7.9%,
> maxDD −6.6%**, positive in 10/10 years and in both trend states, with a 2.2× cost cushion.

**FORWARD-NOTE means, precisely:** a registry row + a forward monitoring trigger, monitor cost $0, **no
build, no engine work, no capital, no VN account.** It is deliberately *below* FORWARD-ONLY in
actionability, for two reasons that this campaign did nothing to remove:

1. **The venue blocker.** michu has no VN broker account, no VN order path, no VN market-data feed, and
   `run_from_config` has no VN instrument. Nothing here is executable by the running system.
2. **The peek cap.** The parent PREREG §0 capped V1 at PARKED/FORWARD-ONLY because it is a replication
   of an already-seen result (`strategy-fable` Campaigns 2–3). A cost correction cannot buy back spent
   multiplicity.

**Suggested forward trigger** (cheap, settles it): track VN30F1M's overnight return after up-days from
2026-07-04. Promote to a real campaign only if a VN venue is opened *and* ≥ 12 months of forward data
keeps net/exposure-day > +3 bps. Kill if forward net/exposure-day < 0.

---

## 4. THE CAVEAT THAT MATTERS MORE THAN THE VERDICT (expected failure mode F3, realised)

**At the verified cost, P5 — "does the conditioning beat plain overnight beta?" — now FAILS.**

| Cost | incremental of L1 over L3 (unconditional overnight), per calendar day | P5 |
|---|---|---|
| parent 0.50 pt | +2.008 (H1) / **+0.206** (H2) | pass (fading) |
| **BEST verified** | +0.805 / **−0.468** | **FAIL** |
| **MEDIAN verified** | +0.992 / **−0.329** | **FAIL** |
| WORST verified | +1.824 / +0.290 | pass |

The mechanism is arithmetic, not subtle: cutting the cost helps the unconditional book (2,098 trades)
nearly twice as much per calendar day as it helps the conditional book (1,146 trades). L3 —
"buy at every ATC, sell at every ATO, no condition at all" — goes from Sharpe **0.271** at the assumed
cost to **0.718** at the verified median.

**So the honest statement of what this campaign found is not "the up-day filter is alpha". It is:**

> **The VN30F1M overnight drift as a whole survives verified retail cost** (V3 in the parent already
> established that 100% of the instrument's 8.9-year drift lives in the close→open gap, +5.51 bps/day
> at t = 4.17, at 46% of day-session volatility). **The up-day condition is a risk filter, not a return
> adder:** it halves time-in-market, cuts maxDD from −25.1% to −6.6% and lifts Sharpe from 0.718 to
> 1.271, while in the modern half *subtracting* ~0.33 bps/calendar-day of return.

That is a real and useful property — but it is a **beta-harvesting execution rule**, which is exactly
what the parent's resurrection trigger anticipated ("re-open as an overnight-beta harvester, not as
alpha"). Anyone reading "Sharpe 1.27" as a new source of edge is reading it wrong. **L2 (the short
mirror) remains dead** at the verified cost: Sharpe **−0.674** (was −0.931).

---

## 5. WHAT WOULD REVERSE THIS, AND WHAT I COULD NOT VERIFY

| Risk | Size | Status |
|---|---|---|
| **Tax base** — if 0.1% were ever applied to **full notional** instead of `IM/2`, the proportional cost goes 1.70 → **20 bps RT** and the book dies instantly (gross is 8.4 bps). Break-even proportional cost at the median fixed leg is **7.33 bps**, i.e. an effective tax base of **73% of notional**. | **Fatal if wrong** | Verified by legal text + 4 numeric cross-checks (§1b). The governing circular is only 8 weeks old, so this is the number to re-check first if anything changes. |
| **IM ratio** — it multiplies the tax. 17% → 1.70 bps; a rise to 25% → 2.50 bps (costs ~0.06 Sharpe). VSDC re-set VN30/VN100 IM effective 2025-12-19 and I could not recover the new rate. | small | **UNVERIFIED — open item** |
| **VPS commission** | small (spanned by the 0–5,000 range) | **UNVERIFIED** — official PDF would not extract |
| **SSI / TCBS commissions** | small | **secondary sources only** (affiliate pages, not the brokers' own schedules) |
| **U1: is the 2,550 VSDC line per side or per position-day?** | ≈0.05 Sharpe | unresolved; both readings bracketed, and the per-side reading gives Sharpe ≈ 1.22 |
| **Multi-day holiday overnights** (a Tết gap could be charged several position-days). Not modelled. | bounded | WORST+TICK's extra 20,000 VND ≈ **7.8 extra position-days on *every* trade**, and it still gives Sharpe 0.507 > 0. So this cannot reverse the verdict. |
| **Auction slippage** — V1's both legs are single-price ATO/ATC auction crossings, so there is no half-spread; but a large order moves the auction. | 1 tick/side costs 0.40 Sharpe | modelled explicitly as WORST+TICK (Sharpe 0.507). |
| **Data staleness** — the VN store still ends 2026-07-03 (~2 months missing). Separately, my searched level (VN30 **1,793.18** on 2026-08-12) is **~11% below** the last futures close in the repo (2,009.0 on 2026-07-03); I could not resolve whether that is a genuine correction or a bad search datapoint within the request budget. | none on the result | The backtest computes cost from each day's actual close, so the headline level is presentational only. |

**Two conservatisms that were left in** (both push cost up, against the candidate): PIT is charged over
2017–mid-2018, before derivatives PIT existed; and IM is held at 17% for the whole sample although it was
13% before 2022-12-15.

---

## 6. PROPOSED REGISTRY / GRAVEYARD EDITS (PM to adjudicate)

- **ALPHA-INDEX `VN30F1M overnight-after-up-day (11b)`**: PARKED → **FORWARD-NOTE**. Replace the
  kill-type-2 line with: *"cost verified 2026-08-30 (`vn-cost-verify-2026-08`): real all-in RT is
  0.38–0.60 index points (2.1–3.4 bps), not the assumed 0.50 pt flat; the parent's point-cost model
  over-charged the early sample by 2×. Net Sharpe 1.27 at median verified cost, 0.91 at worst, 10/10
  positive years, break-even 0.94 pt = 2.2× cushion. **P5 now fails** — the edge is VN30 overnight beta;
  the up-day filter is a risk reducer, not a return adder. NO VN VENUE → note only, no build."*
- **GRAVEYARD**: the entry "VN30F1M overnight-after-up-day, kill-type 2" should be **removed / marked
  resurrected**, with the resurrection reason recorded, because half its stated resurrection trigger
  ("cost verified ≤ ~0.3 pt RT") is **arguably met** — verified cost is 0.42 pt at today's level, but
  **0.32 pt at the sample-mean level and 0.25 pt in 2017**; the trigger's single-number form was itself
  a victim of the fixed-point framing.
- **New reusable DATA/METHOD fact** (this is the transferable lesson, worth more than the verdict):
  *"VN30F1M costs are NOT a fixed number of index points. Round-trip cost = fixed VND fees
  (≈8k–30k → 0.08–0.30 pt) + PIT at 0.1%×(IM/2) per side = **1.70 bps of notional, constant in every
  era**. Modelling the whole cost in points over-charges the early sample by ~2× and under-charges a
  future higher index."*
- **`vn30f-suite-2026-08` FINDINGS §1 / §7 disclosure 6** should gain a pointer to this campaign.
  **V2/V3/V4 verdicts are untouched** — they were not re-run. V4's kill did not rest on cost (its
  break-even was already 3.21 pt ≈ 6.4×), so a cheaper cost cannot revive it; V2's overlay was shown
  cost-insensitive; V3 is descriptive and its L3 baseline improves to Sharpe 0.718 (recorded above).

## 7. DISCLOSURES

1. **Task A preceded the PREREG freeze**; Task B followed it. No V1 statistic was recomputed before the
   verdict rule was frozen (the rule was supplied by the assigning agent and written down verbatim).
2. **Task B ran once.** One pre-run edit to `v1_cost_rerun.py` removed a malformed, unused `gates()` call
   in the L2/L3 block before any execution; no result existed to be changed by it.
3. **No new looks, no new multiplicity.** Parent n_trials = 20 stands. No parameter was tuned; the
   signal, splits, roll treatment and statistic definitions are the parent's.
4. **The four cost cases were frozen before running**, including the deliberately padded WORST and the
   WORST+TICK execution case, so the verdict cannot be accused of a chosen cost.
5. **Web budget: exactly 15 requests**, as instructed. Two intended primary sources were lost to it
   (VPS PDF unreadable, TCBS 403); both are declared as unverified rather than filled with a guess.
6. **No engine validation exists** for any of this (Tier-1 only), and `run_from_config` has no VN
   instrument. Nothing in this campaign is a live change or a deployment candidate.
