# FINDINGS — `vn-etf-flow-2026-09`
## ETF primary-market flow (VSDC creation/redemption) as forced order flow on VN30

**HEADLINE: KILL — kill-type 1 + 3 (zero-info gross, and what little is left is tail).**
BAR-A **0/4**, BAR-B **0/4**. The frozen harness also emits a "4" through a coarser clause than the
PREREG wording; the evidence is *against* type 4 and DISCLOSURES §1 explains why — this is the
**first VN non-price variable the lab has tested that is genuinely orthogonal to price
(corr(d20, mom20) = +0.039)** and it *still* carries no out-of-sample information.

*PREREG sha256 `09f9f739c623ec2dc44e1e10f290b8be5cece8b7f9add864194c5b0f0dfe308d` (frozen before
any signal→return number). TEST run once: `out_run.txt`, 18.7 s, 2026-09-04. Grid: `results.csv`
(17 cells). Machine verdict: `verdict.json`. Honesty battery: `out_qa_extra.txt`. Deviations:
`DISCLOSURES.md`. STAGE-1 language only.*

---

## 1. What was frozen and what was run

Window **2015-01-05 → 2026-08-28** (2 908 VN30 sessions; the ETF book runs on the 2 886 that
E1VFVN30 also printed). Split **2019-10-17** (TRAIN 4.74 y / TEST 6.80 y). Flow = 3 963 parse_ok
swap notices across 12 HOSE ETFs, valued `(units_created − units_redeemed) × ETF close`, stamped
by the shipped `usable_from` helper (never `effective_date`), scaled by PIT VN30 basket ADV60 →
`d_k` in *days of basket turnover*. Book = long E1VFVN30 when `d20 > 0`, else flat; decide at
close t, fill at close t+1, earn from t+2; T+2 sell lock; buy 0.20% / sell 0.30% (RT 0.50%,
tax included) — **bit-identical frictions to `vn-etf-overlay-2026-09`**, the incumbent it had to
beat. Null = the book's own spells re-ordered (identical exposure days *and* identical switch
count, 200 seeds) per rule 7k. Data gate PASS (VSDC `done` marker, E1 last usable 2026-09-04,
VN30 last bar 2026-09-04, 31 membership snapshots, 30 names in force).

**Rule 7l was executed before the freeze and PASSED**: notices land on 64.7% of sessions with no
weekday, day-of-month or month clustering; R² of the frozen state on calendar dummies = **0.011–
0.032**. Unlike `vn-pead` and `vn-earnings-timeliness`, this variable is *not* a date — so the
zero-line is legitimately a turnover-matched random-state null rather than a same-calendar-day null.

## 2. Both bars, scored mechanically

| BAR-A (information) | number | bar | pass |
|---|---|---|---|
| A-i spread > 0 and > matched null in **both** halves (7e dead zone ±0.0074) | TRAIN **+0.0198** vs null −0.0008 (z +1.39) → TEST **−0.0165** vs null −0.0003 (z −1.10) | both halves | **FAIL** (sign flip) |
| A-ii residual after mom5+mom20+foreign20 retains ≥50% | TEST retains 56% **of a negative gap** → meaningless | ≥50% of a positive gap | **FAIL** |
| A-iii price control reproduces < 70% (G2g) | TRAIN **−17%**; TEST **not scorable** (flow gap ≤ 0, rule 7k) | <70% | **FAIL** (not scorable) |
| A-iv crash-strip ≥ stripped null (7g) | book **−13.19%**/yr vs stripped null **−7.39%** (sd 4.22) → z **−1.37** | ≥ null | **FAIL** |

| BAR-B (money) | number | bar | pass |
|---|---|---|---|
| B-i beats hold **or** the SMA200 overlay on Sharpe AND maxDD in both halves | beats hold **False**, beats overlay **False** | one of them | **FAIL** |
| B-ii survives RT 70 bps vs a null also at 70 bps | TEST **−2.76%**/yr vs null **+2.80%** | > null | **FAIL** |
| B-iii ex-2020&21 excess over hold > 0 | book **−0.95%**/yr vs hold **+8.50%** → **−9.45 pp** | > 0 | **FAIL** |
| B-iv DSR > 0.95 at n_trials = 10 (7j) | **0.0001** (n=4: 0.0003; n=17: 0.00002) | >0.95 | **FAIL** |

**Money (7h), 100 triệu VND over 11.5 years:** flow book **→ 104 tr** · hold E1VFVN30 **→ 379 tr**
· SMA200(VN30) overlay **→ 301 tr** · the *median* turnover-matched random book **→ 139 tr** [p10 89 · p90 226].
The book sits at the **19th percentile** of its own 200 nulls overall and the **12th** in TEST
(one-sided p = 0.88); in TRAIN it is at the 62nd percentile, and the best of 200 random books
earns **+15.93%/yr in TRAIN by luck alone** — the book's TRAIN +3.59% is deep inside that noise.

## 3. Three sentences of substance

1. **The signal changes sign between the halves at every horizon**: the h=20 quintile spread goes
   +1.98% → −1.65% and the h=5 spread +0.96% (z +2.70, the campaign's only TRAIN-significant cell)
   → −0.58%; the IC does the same (+0.087 → −0.063). Zero-info, and zero-info *even gross* — with
   costs switched off the book earns +2.41%/yr overall and **+0.35%/yr in TEST, still below a
   matched null that is paying full costs (+3.66%)**.
2. **The mechanism was dead on arrival by size, and we said so before running** (PREREG §3-D):
   E1VFVN30's entire fund is **6 096 tỷ VND** against a VN30 basket that now turns over **7 887 tỷ
   VND per session** — the largest VN30 ETF is smaller than one day of the market it is supposed to
   push — and 20 sessions of net creation are worth ~0.2 of a day's basket turnover (sd 0.21).
   No price-pressure channel is physically available at that size, and the pressure horizon (h=5)
   duly dies OOS.
3. **The two "channels" this campaign set out to separate turn out to be one channel**: the
   E1VFVN30 creation flow and the ETF's own HOSE foreign net-buy have **corr +0.944** — foreign
   money buying the listed ETF *is* what makes the AP create — so this is the same corpse as
   `khối ngoại mua ròng` reached through a different door, except that this door is orthogonal to
   price (+0.039) rather than being momentum in disguise (445%), and it is empty anyway.

## 4. CENTREPIECE — G2(g) price control and franchise redundancy

This is the section the campaign existed for, and it produced the lab's first **negative** answer
to "is your non-price variable secretly price?".

| | number |
|---|---|
| corr(d20, mom20(VN30)) | **+0.039** |
| corr(d20, mom5(VN30)) | **+0.025** |
| corr(d20, discretionary foreign flow of VN30 members, 20d) | +0.112 |
| OLS `d20 ~ mom5 + mom20 + foreign20` | **R² 0.014** |
| G2(g) spread ratio, TRAIN (the only scorable half) | price control reproduces **−17%** (mom20's own spread is −0.0034 while the flow's is +0.0198 — *opposite sign*) |
| G2(g), TEST | **not scorable** (flow gap negative) — printed as such, never as a pass (rule 7k) |
| corr(flow state, SMA200(VN30) state) | **−0.102**, agreement **0.440** |
| corr(daily net pnl, flow book vs overlay) | +0.486 (both are long-only books on the same ETF) |

So the flow is **not** momentum and **not** the franchise. It is simply empty. The book-level twin
of the same control makes the point in money: a price-only `mom20(VN30) > 0` book earns **+7.32%/yr
(TEST +6.88%)** where the flow book earns **+0.31% (TEST −1.88%)** — the *price* control the
campaign expected to be the killer is instead 7 pp/yr better than the thing it was controlling for.

**Redundancy / does the flow ADD to the incumbent?** No — it *subtracts*:

| book | CAGR | vs overlay alone | maxDD |
|---|---|---|---|
| SMA200(VN30) overlay (incumbent) | +10.09% | — | −36.6% |
| SMA200 **AND** flow>0 | +2.12% | **−7.97 pp/yr** (TEST −11.73) | −29.1% |
| SMA200 **OR** flow>0 | +8.23% | −1.86 pp/yr (TEST −3.22) | −50.9% |

The AND-book does cut the drawdown by 7.5 pp, but it pays 8 pp/yr for it and spends only 24.6% of
the time invested; the franchise's own DD claim already does that job for −2.2 pp/yr.

## 5. Full grid (every declared cell; nothing selected after the fact)

| cell | Sharpe | CAGR | TRAIN | TEST | maxDD | 100tr → | switches/yr |
|---|---|---|---|---|---|---|---|
| **B1 flow d20^E1>0 (PRIMARY)** | +0.097 | +0.31% | +3.59% | **−1.88%** | −45.5% | **104 tr** | 8.3 |
| B2 hold E1VFVN30 | +0.661 | +12.33% | +10.98% | +13.26% | −47.7% | 379 tr | 0.09 |
| B3 SMA200(VN30) overlay | +0.743 | +10.09% | +6.13% | +12.88% | −36.6% | 301 tr | 5.7 |
| B5 flow d20^ALL>0 (12 ETFs) | +0.287 | +3.45% | +3.59% | +3.35% | −45.0% | 147 tr | 8.0 |
| B6 flow d20^V30>0 (4 VN30 trackers) | +0.144 | +1.04% | +3.59% | −0.68% | −45.5% | 113 tr | 8.4 |
| B7 flow d5^E1>0 | −0.032 | −1.54% | −0.65% | −2.14% | −40.4% | 84 tr | 21.1 |
| B8b SMA200 AND flow>0 | +0.254 | +2.12% | +3.56% | +1.15% | −29.1% | 127 tr | 7.6 |
| B8c SMA200 OR flow>0 | +0.523 | +8.23% | +6.16% | +9.66% | −50.9% | 247 tr | 6.0 |
| R1 flow d20^E1<0 (H-reverse) | +0.571 | +7.14% | +3.12% | +9.97% | −25.6% | 220 tr | 8.2 |
| C1 price control mom20(VN30)>0 | +0.568 | +7.32% | +7.96% | +6.88% | −32.4% | 225 tr | 19.0 |
| P1 VNM AUM flow>0 | +0.264 | +2.86% | −4.54% | +8.24% | −37.5% | 138 tr | 17.8 |
| P2 E1's own foreign net>0 | +0.468 | +5.83% | +8.72% | +3.90% | −29.6% | 191 tr | 9.4 |
| S cost RT 70 bps | +0.044 | −0.53% | — | −2.76% | −46.3% | 94 tr | 8.3 |
| S lag FAST(shift1) | +0.268 | +2.96% | — | −0.60% | −36.6% | 140 tr | 8.4 |
| S lag SLOW(shift3)=delay+1 | +0.176 | +1.53% | — | −0.59% | −40.7% | 119 tr | 8.3 |
| S T+2 OFF | +0.119 | +0.65% | — | −1.31% | −45.5% | 108 tr | 8.3 |
| S zero cost (gross) | +0.232 | +2.41% | — | **+0.35%** | −43.2% | 131 tr | 8.3 |

Among the four flow-series/horizon variants (B1, B5, B6, B7), only **B5** (all-12-ETF aggregate)
survives into TEST with a positive number (+3.35%/yr) — and it
is still 10 pp/yr behind hold, 9.5 pp behind the overlay, and **below its OWN matched null**
(rebuilt at its own 91 switches / 51.6% exposure: TEST −1.44%/yr, z −0.32, 36th percentile; ALL
−0.65%/yr, z −0.20).
The variant grid is monotone in the wrong direction: the more faithful the flow series is to
"forced buying of the VN30 basket" (B6, the four VN30 trackers), the *worse* it gets.

## 6. H-reverse and the parallel foreign channels

**H-reverse (declared with a prior AGAINST).** `R1 = long when d20 < 0` is the strongest-looking
cell in the campaign — TEST +9.97%/yr, Sharpe 0.679, maxDD −25.6% — and it must not be promoted:
(a) it is the *mirror of a signal that flipped sign*, so its TRAIN half is flat (+3.12%/yr, Sharpe
0.361, vs hold +10.98%) and only its TEST half looks good — the identical sign-inconsistency read
backwards; (b) against **its own** matched null (94 switches, 50.5% exposure — rebuilt for it, not borrowed)
its TRAIN excess is **+0.02%/yr (z +0.00)** and its TEST excess **+5.53%/yr (z +1.31, 91st
percentile of 200)** — one 1.3σ half out of 10 declared trials, with a dead TRAIN half; (c) it
loses to plain hold in both halves. The lab's "dumps continue" prior is neither confirmed nor overturned here; it is untested,
because the underlying variable carries no information in either direction.

**P1 VanEck VNM AUM flow**: TRAIN −4.54%/yr → TEST +8.24% (sign flip the other way), and its
quintile spread is *negative in both halves* (−0.0034 / −0.0003) — the book and the signal disagree,
which is what a noise cell looks like. **P2 E1VFVN30's own foreign net-buy**: TRAIN +8.72% → TEST
+3.90%, spread +0.0262 → −0.0072 (flip). Both fail; and P2's corr **+0.944** with the primary dose
is the campaign's most useful data fact (§3.3).

## 7. Cross-section — BLOCKED-BY-SPECIFICATION (no claim made)

`F20` is the same multiplier for every name on a given day, so it cancels out of a *cross-sectional*
ranking and the frozen per-name score collapses to `ADV60_i / ADV20_i`, a volume-trend variable
(verified: rank-corr **+1.000**, `out_qa_extra.txt` Q5). X1–X4 therefore tested trigger dates plus
a volume-trend ranking, not a dose. Numbers reported for the record only: X1 (top tercile after
heavy creation) +4.93%/yr ALL, +8.13% TEST vs a turnover-matched null of **+8.70% / +10.83%**
(sd 1.25/1.30) — i.e. *below* random VN30 names; X4, the same dates ranked by plain `mom20`, earns
**+14.17% / +14.80%**; X2 (the redemption mirror) +10.71% / +16.91% but on trigger dates its own
null was not rebuilt. The correct test needs free-float basket weights × real ETF AUM — the exact
gap `vn-index-add-2026-09` already logged. See DISCLOSURES §2.

## 8. Battery, QA and honesty

* **Matched null, turnover checked (7k)**: book 95 switches / 44.8% exposure vs null 95.5 / 44.9%
  — identical by construction, and both numbers are printed side by side as the rule demands.
* **Crash-strip against a stripped null (7g)**, never against 0: book −13.19%/yr vs stripped null
  −7.39% (hold's own stripped number is −1.98%). The book fails a bar that a *random* book passes.
* **Rule 7i — a friction HELPS**: delaying the fill one more session (SLOW) *improves* the book by
  +1.23 pp/yr, so the fill bracket is mandatory and is deeply split: ADVERSE (buy the high, sell
  the low) **−4.90%/yr (TEST −9.47%)**, CLOSE +0.31%, OPEN +2.69%, FAVOURABLE +8.01%. The lower end
  is far below zero → nothing here could be certified even if it had cleared a bar.
* **Oracle ceiling and capture** (`out_qa_extra.txt` Q3): a *perfect* 21-session-ahead direction
  signal on the same vehicle at the same costs earns **+27.49%/yr** (Sharpe 1.61, 230 switches);
  h=5 oracle +60.43%, h=60 oracle +20.41%. Hold earns +12.33%. So the entire prize available to a
  20-session VN30 timing signal is ≈ **+15 pp/yr**, and the flow book delivers **−12.0 pp**, i.e. a
  capture of **−79%**. The flip-decay curve is reported but is turnover-confounded (DISCLOSURES §10).
* **Own-null rebuilds (Q6)**: the two cells this document quotes (B5, R1) were re-scored against
  nulls built at *their* switch counts and exposures, not the primary's — B5 −1.44%/yr in TEST,
  R1 +0.02%/yr in TRAIN and +5.53% in TEST.
* **Noise ceiling**: best of 200 turnover-matched random books = +15.93%/yr in TRAIN, +16.75% in
  TEST; the median random book turns 100 tr into 139 tr, the book turns it into 104 tr. Any
  TRAIN-only story in this family has to clear that ceiling, and +3.59% does not come close.
* **Data integrity**: VSDC units step-consistency on the series actually used — E1VFVN30
  1 660/1 661 (0.9994), FUEVFVND 1 156/1 158, FUESSVFL 497/497; the known breaks are excluded by
  construction because the flow is built from `created − redeemed`, not Δ`outstanding`. PIT lag
  `usable_from − effective_date` in sessions: +1 (967), +2 (67), 0 (2, posted before 14:30 on the
  swap day itself — the shipped rule, not look-ahead).
* **The TEST half was read exactly once**; all debugging ran on a TRAIN-truncated window
  (`SMOKE=1`), 5 iterations.
* **Expected-failure-mode scorecard** (written in PREREG §9 before the run): (1) "G2(g) kills it"
  — **WRONG**, the flow is orthogonal to price; (2) "the state ≈ the SMA200 state" — **WRONG**,
  corr −0.10; (3) "h=20 alive / h=5 dead would be information" — neither survives, so **no**;
  (4) "everything lives in 2020-21" — **RIGHT**, ex-2020&21 is −0.95%/yr; (5) "H-reverse pays →
  be suspicious" — **RIGHT** and handled in §6; (6) "a friction helps → bracket" — **RIGHT**,
  SLOW beats BASE and the ADVERSE end is −4.90%. Two of the three *mechanism* predictions were
  wrong in the campaign's favour and it still died on the data.

## 9. Registry / graveyard lines (for the PM to paste)

**`GRAVEYARD.md`:**

| Corpse | Kill-type | Chết vì | Hồi sinh khi | Nguồn |
|---|---|---|---|---|
| Dòng tiền SƠ CẤP ETF (tạo/huỷ CCQ, VSDC) làm tín hiệu thời điểm trên VN30 — long/flat E1VFVN30 | 1 + 3 | Đổi dấu TRAIN→TEST ở MỌI chân trọng yếu (spread h20 +1,98% → −1,65%; h5 +0,96% z 2,70 → −0,58%; IC +0,087 → −0,063); zero-info CẢ KHI KHÔNG PHÍ (TEST gross +0,35% < null có phí +3,66%); sổ 100tr → **104tr** vs hold 379tr / overlay 301tr, nằm ở phân vị 12% của 200 null khớp turnover (p 0,88); crash-strip −13,19% vs null-đã-strip −7,39% (z −1,37); ex-2020&21 −0,95% vs hold +8,50%; DSR 0,0001 @n=10. **KHÁC mọi corpse VN trước**: KHÔNG phải momentum đội lốt (corr d20-mom20 **+0,039**, G2g TRAIN −17%, corr trạng thái với SMA200 **−0,102**) — trục thật sự mới, và vẫn rỗng. Cơ chế chết vì KÍCH THƯỚC: cả quỹ E1VFVN30 = 6.096 tỷ < 1 phiên ADV rổ VN30 = 7.887 tỷ | Chỉ khi (a) AUM ETF VN lớn lên nhiều lần so với thanh khoản rổ, hoặc (b) có **trọng số rổ free-float + AUM ETF thật** để dựng dose theo từng mã (chân cross-section hiện BLOCKED-BY-SPECIFICATION) | `research/vn-etf-flow-2026-09/` |

**`ALPHA-INDEX.md`** (dòng mới, mục "Đang sống / đang treo" → chuyển thẳng xuống KILL):

| ID | Mô tả | Status | Gate | Đường dẫn |
|---|---|---|---|---|
| vn-etf-primary-flow | Dòng tạo/huỷ CCQ ETF (VSDC, 12 quỹ, 3.963 notice 2014→2026) làm tín hiệu long/flat trên E1VFVN30 | **KILL 1+3 (2026-09-04)** — BAR-A 0/4, BAR-B 0/4; nhánh H-reverse R1 (TEST +9,97%) = mirror của tín hiệu đổi dấu, vs null RIÊNG của nó: TRAIN +0,02% (z 0,00) / TEST +5,53% (z +1,31), thua hold 2 nửa → **KHÔNG** promote. Kho VSDC + `usable_from` là hạ tầng tốt, dùng lại được | G0-G2 | `research/vn-etf-flow-2026-09/FINDINGS.md` |

Also worth one line in `ALPHA-INDEX` under the existing foreign-flow row: **P2 fact** — corr
+0,944 giữa "khối ngoại mua ròng chính con ETF" và "AP tạo CCQ" ⇒ hai kênh này là MỘT; mọi
campaign tương lai coi chúng là 2 nguồn độc lập là sai.

## 10. Cho user dùng tay (tiếng Việt)

**Kết luận ngắn: dòng tiền tạo/huỷ chứng chỉ quỹ ETF KHÔNG dùng để canh mua bán được.** Chúng tôi
đã lấy trọn 3.963 thông báo hoán đổi của VSDC (12 quỹ ETF trên HOSE, từ 10/2014), quy ra tiền, chia
cho thanh khoản rổ VN30, và thử đúng một cách dùng: hễ 20 phiên gần nhất quỹ TẠO ròng thì nắm
E1VFVN30, ngược lại đứng ngoài. Kết quả 11,5 năm: **100 triệu → 104 triệu**, trong khi cứ mua rồi
giữ E1VFVN30 thành **379 triệu**, còn luật SMA200 trên VN30 (thứ vẫn đang dùng tay) thành
**301 triệu**. Nửa sau (2019-2026) sổ này còn **lỗ −1,88%/năm**.

**Vì sao — con số đáng nhớ nhất:** cả quỹ E1VFVN30 (quỹ ETF VN30 lớn nhất) hiện có
**6.096 tỷ đồng**, còn rổ VN30 mỗi phiên khớp **7.887 tỷ đồng**. Nghĩa là *toàn bộ* quỹ còn nhỏ hơn
**một phiên** giao dịch của chính rổ mà nó phải mua. Vài trăm nghìn chứng chỉ tạo/huỷ mỗi lần
không thể đẩy giá — và số liệu xác nhận đúng như vậy.

**Một điều mới, đáng ghi nhớ:** đây là biến "không phải giá" ĐẦU TIÊN trên VN mà lab kiểm chứng
được là **thật sự độc lập với giá** (tương quan với momentum 20 phiên chỉ +0,04; các trục cũ —
khối ngoại mua ròng, tin BCTC, công bố sớm — đều là momentum đội lốt 445%/116%/91%). Vậy mà nó vẫn
không có thông tin. Bài học: "tìm dữ liệu lạ" chưa đủ; phải tìm dữ liệu lạ **đủ lớn so với thanh
khoản** mới có cửa.

**Một cảnh báo cụ thể:** "khối ngoại mua ròng chính con ETF" và "quỹ tạo thêm chứng chỉ" là **cùng
một dòng tiền** (tương quan 0,94). Ai đọc hai con số này như hai tín hiệu độc lập là đang đếm một
thứ hai lần.

**Trạng thái hiện tại (phiên 04/09/2026)** — chỉ để tham khảo, KHÔNG phải khuyến nghị vì luật này
đã bị giết:
* Dòng tạo/huỷ E1VFVN30 20 phiên: **d20 = −0,0009** (huỷ ròng, nhưng gần như bằng 0) → trạng thái
  "flow" = ĐỨNG NGOÀI. Gộp cả 12 quỹ: **d20 = +0,0106** (tạo ròng nhẹ) → "flow" = NẮM.
  Hai bản mâu thuẫn nhau — đúng bản chất một tín hiệu rỗng.
* CCQ E1VFVN30 đang lưu hành: **172.400.000** (thông báo lần 1665, hiệu lực 03/09/2026).
* **Luật đang dùng tay không đổi**: VN30 vẫn nằm TRÊN SMA200 → **SMA200 = LONG** (lật LONG từ
  26/08/2026). Giữ nguyên kỷ luật cũ: đọc tín hiệu trên chỉ số VN30, thực thi bằng E1VFVN30 hoặc
  FUEVFVND, đặt ATC phiên sau. Không thêm bộ lọc dòng tiền ETF vào luật này — thử rồi, nó lấy đi
  **−7,97%/năm**.
