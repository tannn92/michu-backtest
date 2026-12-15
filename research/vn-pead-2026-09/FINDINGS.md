# FINDINGS — `vn-pead-2026-09`

**Post-earnings-announcement drift on Vietnamese equities: does a retail, long-only, spot
account get paid for buying positive-surprise names after the report is public?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. PREREG frozen BEFORE any signal→return*
*number of this campaign existed: `PREREG.md`, sha256*
*`dc003a6811e5c63453820c27e3d6ec63dcb2aba89b47322c85bfcc3d39bb8d24`, 01:44:02Z. TEST = a*
*single execution (`out_run.txt`, 76 s) plus ONE disclosed post-TEST correction of the*
*zero-line (`out_nullfix.txt`, DISCLOSURES D1 — downgrade-only: it makes the bar harder, not*
*easier). Stage: **Tier-1 / STAGE 1**. michu has no VN venue; this authorises no config, no*
*capital, no live change.*

---

## 0. HEADLINE

# ❌ VERDICT: **KILL** — kill-type **1** (zero-info out of sample) **+ 4** (what existed in TRAIN is a pure-price effect)

**Vietnamese earnings announcements barely move prices, and the drift after them does not
survive out of sample. What looked like drift in 2018-2022 is reproduced — 116% of it — by a
book that reads nothing but the last 20 sessions of price.**

Primary look, frozen before the run: **S1 = SUE (profit surprise) · H = 60 sessions · LONG ·
weekly · PIT top-100 · net 35bps round-trip · T+3→T+2 · price-limit locks on.**
TRAIN 2018-05-07 → 2022-06-30 · TEST 2022-06-30 → 2026-08-28 · 3,250 events, 688 entries,
median 18 names held.

### BAR-A — "does the signal carry information?" (scored on the corrected zero-line)

| # | criterion | value | |
|---|---|---|---|
| **A1** | excess over the entry-matched null > 0 in **both** halves | TRAIN **+7.06%**/yr → TEST **−2.31%**/yr (dead zone ±3.19%) | **✗** |
| **A2** | still > null at 70bps | TEST **−2.26%**/yr | **✗** |
| **A3** | crash-strip ≥ stripped null (7g) | −24.88% vs null-strip −22.97% (sd 4.74), **z −0.40** | **✗** |
| **A4** | pure-price control reproduces < 70% of the gap | TEST gap is **negative** (−3.98%) so A4 is unscoreable; on **TRAIN**, the only half with a gap, mom20 reproduces **116%** (+23.66% vs +20.45%) | **✗** |

**BAR-A 0/4.** (On the *frozen* null it scored 4/4 — that null is broken; see §4.)

### BAR-B — "is it a book?" (L1c index-parked, vs VN-Index +1.5%/yr)

| # | criterion | value | |
|---|---|---|---|
| **B1** | CAGR > index in both halves | TRAIN +10.89% vs +4.50% ✓ · TEST **−4.66% vs +12.54%** | **✗** |
| **B2** | maxDD ≤ index in both halves | TRAIN −38.5 vs −36.9 · TEST **−42.0 vs −29.0** | **✗ ✗** |
| **B3** | FULL excess > 0 ex-2020&21 | **−7.54%**/yr | **✗** |
| **B4** | DSR > 0.95 at n = 16 | **0.000** (n=4: 0.001 · n=23: 0.000) | **✗** |

**BAR-B 0/4.** 100 triệu VND over the full window: book **126tr**, VN-Index TR **195tr**,
E1VFVN30 **207tr**.

### Three sentences of substance

1. **The Vietnamese earnings announcement is a non-event.** The [−1,+1] market-adjusted
   reaction is **+0.47%** for the top surprise quintile and **−0.52%** for the bottom — a
   0.98pp spread, where US PEAD studies measure 2-4pp — and the day-0 session was
   **limit-up locked for only 1.0%** of the 3,035 events. The price-limit story in the
   PREREG's expected-failure list (a) is therefore *not* the mechanism: the band almost never
   binds. There is simply almost no reaction to under-react to.
2. **The reachable drift is in-sample only.** Event-time CAR[+2,+60] Q5−Q1 is **+4.13% in
   TRAIN and +0.29% in TEST**; the calendar-time book goes from **+7.79pp/yr over the
   announcer basket in TRAIN to −7.09pp in TEST**, and its mirror (negative surprise) leg
   *beats* the long leg out of sample (−0.79% vs −4.77%). And the cell that **destroys the
   event timing** — the statutory 45/90-day lag applied to every period, so every firm shares
   one date per quarter — does **better** out of sample (TEST +11.19% vs the publish-date
   book's −4.77%): whatever information is in the profit number, it is not arriving through
   the announcement.
3. **In the half where a gap existed, the gap was price.** A matched-count book that ranks
   the *same* events on nothing but `mom20` (20-session market-adjusted return at the
   announcement) produced a TRAIN long-minus-mirror spread of **+23.66%/yr against the
   signal's +20.45%** — **116%** — which is G2(g)'s kill trigger and the sixth time this lab
   has written down "VN continues" (after dump-on-volume, down-streak, post-crash bounce,
   post-limit-down bounce, and the foreign-flow A1 at 445%).

---

## 1. WHAT THE EVENT-TIME PICTURE ACTUALLY LOOKS LIKE

Mean market-adjusted cumulative abnormal return by SUE quintile, 3,035 events with a complete
[−5,+90] window (174 truncated, rule 7b), day 0 = the publication session:

| window | Q1 (worst) | Q2 | Q3 | Q4 | Q5 (best) | Q5−Q1 |
|---|---|---|---|---|---|---|
| CAR[−5,−1] | −0.84% | −0.58% | −0.06% | +0.03% | +0.05% | +0.89% |
| **CAR[0,+1]** (the reaction) | **−0.52%** | −0.10% | −0.08% | +0.54% | **+0.47%** | **+0.98%** |
| CAR[+2,+5] | −0.73% | −0.18% | −0.17% | −0.07% | −0.06% | +0.67% |
| CAR[+2,+21] | −0.20% | +1.12% | +1.21% | +0.31% | +1.61% | +1.81% |
| **CAR[+2,+60]** (reachable) | −1.56% | +0.98% | +0.34% | +0.06% | +0.75% | **+2.31%** (t +2.31) |
| CAR[+22,+60] | −1.37% | −0.15% | −0.87% | −0.24% | −0.87% | +0.50% |

Three things to read here. (i) The **pre-announcement** run-up already orders the quintiles
(+0.89pp over [−5,−1]) — the market knows something before the filing, which is what the
G2(g) result then confirms. (ii) The reaction itself is real but tiny, and it is **not
monotone** (Q4 +0.54% > Q5 +0.47%). (iii) The reachable drift is carried by the *bottom*
quintile falling (−1.56%), not by the top rising (+0.75%) — which is a short-side effect in a
market with **no stock borrow**, i.e. unreachable by construction for this owner.

Split in half, the drift disappears: **TRAIN CAR[+2,+60] Q5 +2.85% / Q1 −1.28% (gap +4.13%,
n 320/321) → TEST Q5 −1.59% / Q1 −1.88% (gap +0.29%, n 287/286).**

## 2. THE MONEY (rule 7h — 100 triệu VND, net 35bps)

| | TRAIN 2018-05→2022-06 | | | TEST 2022-06→2026-08 | | |
|---|---|---|---|---|---|---|
| book | CAGR | maxDD | 100tr→ | CAGR | maxDD | 100tr→ |
| **L1c PEAD long (index-parked)** | **+10.89%** | −38.5% | 153tr | **−4.66%** | −42.0% | 82tr |
| L1 PEAD long (true cash) | +10.89% | −38.5% | 153tr | −4.77% | −42.0% | 82tr |
| M1 mirror (negative surprise) | −9.56% | −55.5% | 66tr | −0.79% | −54.0% | 97tr |
| Z1 announcer basket EW | +3.10% | −48.0% | 113tr | +2.32% | −47.7% | 110tr |
| BM1 VN-Index + 1.5%/yr | +4.50% | −36.9% | 120tr | +12.54% | −29.0% | 163tr |
| BM2 E1VFVN30 actual | +5.38% | −41.6% | 124tr | +13.26% | −31.5% | 167tr |

**Decomposition of the −17.3pp TEST shortfall vs the index: −7.1pp is selection** (the book
versus the basket of the same announcers) **and −10.2pp is the universe itself** (the EW
top-100 basket versus the mega-cap index) — the zero-line fact `vn-graveyard-transfer` and
`vn-quality-value-overlay` already wrote down, now measured on a third VN book. Per year the
book is +60.3% in 2021 and **−22.9% in 2025 while the index made +43.0%**.

## 3. SENSITIVITY GRID — reported in full, selected from never

All 16 declared trials, measured against the **announcer basket Z1** (mean-daily-annualised,
the same convention the nulls are measured in; the money tables above are compound CAGR):

| trial | TRAIN | −Z1 | TEST | −Z1 | both > 0 |
|---|---|---|---|---|---|
| **S1_sue H60 long (PRIMARY)** | +14.18% | **+8.13%** | −1.47% | **−7.08%** | no |
| S1_sue H60 mirror | −6.61% | −12.66% | +2.92% | −2.69% | no |
| S1_sue H20 long | +21.69% | +5.70% | −7.49% | −0.91% | no |
| S1_sue H20 mirror | +20.99% | +5.00% | −9.21% | −2.63% | no |
| S2_rsue H60 long | +10.16% | +4.34% | +1.77% | −2.20% | no |
| S2_rsue H60 mirror | −0.85% | −6.67% | −3.93% | −7.89% | no |
| S2_rsue H20 long | +21.82% | +4.99% | −1.55% | +5.06% | YES |
| S2_rsue H20 mirror | +24.15% | +7.32% | −7.36% | −0.74% | no |
| S3_car3 H60 long | +3.39% | −1.78% | −0.69% | −6.31% | no |
| S3_car3 H60 mirror | −4.14% | −9.31% | −9.56% | −15.18% | no |
| S3_car3 H20 long | +16.49% | +2.97% | −2.49% | +4.25% | YES |
| S3_car3 H20 mirror | +29.46% | +15.94% | −11.96% | −5.22% | no |
| **S4_early H60 long** | +10.56% | **+5.39%** | +11.56% | **+5.94%** | **YES** |
| S4_early H60 mirror | −4.36% | −9.53% | −2.73% | −8.36% | no |
| **S4_early H20 long** | +24.43% | **+10.91%** | +16.52% | **+23.26%** | **YES** |
| S4_early H20 mirror | −6.77% | −20.29% | −11.37% | −4.63% | no |

Declared cells (CAGR, TEST, versus BM1): daily cadence −13.86pp · top-200 pool −10.11pp ·
ADV≥5tỷ −17.31pp · current-quarter cohort −8.51pp · `Δprofit/avg TA` scaling −15.40pp ·
exclude-Q2 −9.31pp · **statutory lag for every period −1.34pp** · non-financial only −17.17pp ·
drop-5-most-held −19.18pp · delay +1 −13.86pp. Cost ladder (TEST CAGR): 25bps −3.83% ·
35bps −4.77% · 50bps −6.16% · 70bps −7.99% (monotone ✓). Per fiscal quarter (TEST, vs BM1):
Q1 −6.03pp · Q2 −25.84pp · Q3 −5.99pp · Q4 −15.67pp.

**Rule 7i — the friction bracket, and it is the fatal one.** Two frictions could have
flattered this book, so both were bracketed. The limit-up block turns out to be worth almost
nothing (`limits=False` moves TEST from −4.77% to −4.20%). The **fill price is worth
everything**: on the 577 sessions the book actually bought, the session's open was on average
**+0.62%** above the close it filled at (high +2.30%, low −1.51%). Re-run at those
cost-equivalents, TEST CAGR is **LOW −3.59% / CLOSE −4.77% / OPEN −10.36% / HIGH −23.78%**.
The lower end of the bracket is deeply negative, so **nothing here could have been certified
even if BAR-A had passed** — the book lives on the closing auction, and a retail owner
clicking during the session is at the OPEN end far more often than the LOW end.

## 4. THE METHODOLOGICAL FINDING — a null that churns is not a zero-line (DISCLOSURES D1)

PREREG §6.5 froze the matched null as *"at each rebalance the null holds the same number of
names, drawn at random from the event-active set of that same rebalance."* Implemented
literally, **that null redraws its whole book every week**: measured turnover **85.5×/yr
against the real book's 17.8×/yr**, i.e. ~13pp/yr of pure churn cost. Its returns are
−8.31%/yr TRAIN and −11.47%/yr TEST, where the equal-weight basket of the very same
announcers returns +3.10% and +2.32%. Scored against it, this campaign's dead book passed
**BAR-A 4/4** and the harness printed `TRANSFERS-AS-SIGNAL`.

The corrected null (`null_fix.py`, 50 seeds) is matched **on entries, not on rebalances**: for
each ISO week it takes the same number of *new* entries the real book took, drawn at random
from the events announced that week, and holds them with the identical H / next-announcement
exit. Turnover **18.14×/yr** — matched. Returns +7.12% TRAIN / +0.85% TEST. Every BAR-A
criterion then fails.

> **Proposed lab rule 7k (for PM to adopt): a matched null must be matched on TURNOVER, i.e.
> drawn at the entry events, not redrawn at every rebalance. Report the null's turnover next to
> the book's in every FINDINGS.** This is the mirror image of rule 7g: 7g stops a false KILL
> from a mis-set zero-line; 7k stops a false PASS from the same mistake. Two of the four
> incumbent VN campaigns draw their null at the rebalance and get away with it because their
> books re-rank QUARTERLY, so the over-churn is at most ~4×/yr and the error is small. The bug
> becomes fatal when the rebalance is frequent but the holdings persist — a weekly cadence with
> a 60-session hold, which is exactly the shape of an event book (here: 4.8× over-churn,
> ~13pp/yr of phantom cost handed to the zero-line).

## 5. BATTERY / QA / HONESTY

- **Simulator QA passes.** Oracle(+21d) reaches P&L and decays with lag (TEST CAGR +104.0% at
  lag 1 → +102.9% at lag 2 → +83.4% at lag 5). The same-close **cheat fill** (lag 0) beats the
  honest book (−4.05% vs −4.77%) as it must. Cost is monotone in the bracket. `qa_smoke.py`
  **19/19 PASS**, including a bit-level check that `rank_in_cohort` equals
  `pandas.rank(pct=True)` on the same cohort, that the book's equity reproduces
  price × costs on a hand-computed single-name case, that day 0 of the CAR matrix is the
  anchor session, and that no `shift(-n)` touches a price anywhere in the new code.
- **Controls (C4).** S1 is orthogonal to everything the lab usually catches: rank-corr with
  mom20 **+0.097**, mom126 +0.230, car3 +0.129, vol126 −0.040, log mcap +0.138, foreign
  20-day net flow **+0.049**. Residualising S1 on each control (and on all five jointly)
  *raises* its excess over the frozen null — a number that is meaningless because that null is
  broken, and which is reported here only so nobody quotes the "170% retention" figures in
  `out_run.txt` as evidence. **So the drift is not foreign flow in disguise, and it is not
  momentum by rank-correlation — but the pure-price book still reproduces the whole TRAIN
  gap, which is the G2(g) point: two nearly-uncorrelated rankings can pick up the same
  regime.**
- **Exposure profile.** 429 of 433 weekly rebalances carried a target; 2 episodes, 9 cash
  sessions; median 18 names (p10 6, p90 26); ≥5 names on 92.5% of rebalances; turnover
  17.82×/yr (≈3.1%/yr in costs at base35); 206 blocked buys, 426 blocked sells, 0 forced
  liquidations. Concentration: FPT(164) STB(112) HDB(90) MBB(84) ACB(75) in TEST; dropping the
  five most-held makes TEST **worse** (−6.64%), so no single name is carrying anything.
  Financials are 32.0% of long-leg events vs 21.8% of the pool — a bank tilt, and banks are
  the names whose quarterly profit is smoothest, i.e. whose SUE is most easily large.
- **Restatement survivorship (PREREG §0c-1) biases this study toward a positive result**, and
  it still came out dead. That makes the KILL *more* trustworthy, not less — the direction of
  the undismissable bias is toward the conclusion we did not reach.
- **`current_state.csv` is retained but is NOT actionable**: BAR-A failed, so the 17 names it
  lists (MSN FPT POW VCB MSR BVH FRT PVT DPM VPB VIC HDB PLX ORS MBB PHR VPI, all 2026Q2
  reporters still inside a 60-session window) are a diagnostic artifact, not a list to buy.

## 6. WHAT THIS CAMPAIGN DOES **NOT** KILL — two quarantined leads

**LEAD 1 — announcement TIMELINESS (S4 `early`), the campaign's one live declared secondary.**
"Report earlier than the median firm did for this same fiscal quarter last year" is positive
over the announcer basket in **both halves and at both holds**, its mirror is negative in both
halves (so the effect is symmetric, the mechanism check the primary failed), and it is
orthogonal to everything: rank-corr with mom20 **+0.036**, with log mcap **−0.079**, with SUE
itself **+0.025**. In money: H=20 long makes **TRAIN +25.96% / TEST +15.64% CAGR, maxDD
−26.2%**, which is **+3.10pp over VN-Index TR in TEST** — the only cell in the entire grid
that beats the index out of sample. Givoly-Palmon's mechanism ("good news early, bad news
late") is exactly the kind of voluntary-disclosure signal that should be strongest where there
are no analysts.
**It cannot be promoted from here**: it is 1 of 16 declared trials, the campaign's DSR budget
was spent on the primary (no DSR was computed for S4), and it has an obvious untested
confound — early reporters are bought in mid-Jan / mid-Apr / late-Jul / mid-Oct, so a pure
**calendar-timing** book could reproduce it. A fresh PREREG must lead with that control, plus
its own G2(g), its own turnover-matched null, and a fill bracket (H=20 turnover is brutal).

**LEAD 2 — profit surprise as a QUARTERLY FACTOR rather than an event.** The statutory-lag
cell (every firm shares one date per quarter) is the *best* SUE cell out of sample (TEST CAGR
+11.19%, only −1.34pp behind the index), and the pre-2018 secondary era replicates it (SUE
long +4.75%/yr versus the announcer basket −2.86%, +7.61pp, 2009-2018, n 453). That is a
different object from PEAD — a slow fundamental-momentum factor in the same family as the
parent's B/M, GP/A and accruals — and it belongs in a composite PREREG with them, not here.

## 7. REGISTRY / GRAVEYARD LINES (for PM to paste)

**GRAVEYARD.md**

```
| PEAD (đợt lãi bất ngờ SUE) trên CỔ PHIẾU VN, sổ long-only theo lịch | 1 + 4 | Tin ra
BCTC ở VN gần như KHÔNG làm giá động: CAR[0,+1] Q5 +0,47% / Q1 −0,52% (gap 0,98pp, Mỹ 2-4pp),
day-0 chạm trần chỉ 1,0% số sự kiện → không có phản ứng để mà "dưới phản ứng". Drift lấy
được CAR[+2,+60] Q5−Q1 +4,13% TRAIN → +0,29% TEST; sổ +7,79pp/yr trên rổ người công bố ở
TRAIN → −7,09pp ở TEST, chân mirror THẮNG chân long ở TEST. G2g: sổ giá thuần mom20 tái tạo
116% khoảng cách TRAIN (+23,66 vs +20,45%) = "VN continues" lần thứ SÁU. Bản phá vỡ thời điểm
sự kiện (lag pháp định) lại TỐT HƠN (TEST +11,19%) → thông tin không đến qua công bố. Rule 7i:
bracket giá khớp LOW −3,59 / CLOSE −4,77 / OPEN −10,36 / HIGH −23,78% → không certify được
kể cả nếu qua bar | không (dạng event long-only); dạng NHÂN TỐ QUÝ (lag pháp định) + dạng
TIMELINESS (S4) cần PREREG riêng | `vn-pead-2026-09/` |
```

**ALPHA-INDEX.md** (living leads)

```
| vn-earnings-timeliness (S4 early) | Công bố BCTC SỚM hơn trung vị cùng quý năm trước;
long-only, hold 20-60 phiên | **LEAD — QUARANTINED** (1/16 trial đã khai; chưa có DSR;
confound lịch mùa công bố chưa test) | G0 (trong PREREG vn-pead) | `vn-pead-2026-09/FINDINGS.md` §6 |
| vn-sue-as-quarterly-factor | SUE lợi nhuận dùng như nhân tố quý (lag pháp định), không phải sự kiện | **LEAD** — nhập vào composite BCTC (PARKED) bằng PREREG mới | G0 | `vn-pead-2026-09/FINDINGS.md` §6 |
```

**PREREG-CHECKLIST.md** — proposed **rule 7k** (text in §4 above).

## 8. CHO USER DÙNG TAY (tiếng Việt — nghiên cứu, KHÔNG phải khuyến nghị mua bán)

**Câu trả lời ngắn: KHÔNG. Đừng mua cổ phiếu vì "quý này lãi vượt kỳ vọng".**

Ba lý do đã đo được, trên 3.250 lần công bố BCTC quý của 100 mã thanh khoản nhất, 2018→2026:

1. **Ở Việt Nam, tin BCTC ra gần như không làm giá động.** Nhóm lãi bất ngờ cao nhất chỉ
   nhích **+0,47%** so với thị trường trong 2 phiên quanh ngày công bố; nhóm tệ nhất **−0,52%**.
   Chênh chưa tới 1%. Ở Mỹ con số này là 2-4%. Và chỉ **1%** số lần công bố rơi vào phiên
   trần — nên lý do "trần biên độ chặn phản ứng" là **sai**. Lý do thật đơn giản hơn: thị
   trường đã biết trước (lãnh đạo hé lộ ở ĐHCĐ, môi giới ước tính), báo cáo ra dồn dập 3 tuần
   một mùa, và phần lớn người mua không đọc.
2. **Phần "trôi giá sau tin" mà anh có thể kịp mua thì đã biến mất.** Giai đoạn 2018-2022 mua
   nhóm lãi vượt và giữ 3 tháng còn hơn rổ **+7,8%/năm**; giai đoạn 2022-2026 **thua rổ
   −7,1%/năm**. Năm 2025 sổ này **−22,9%** trong khi VN-Index **+43%**. Và nghịch lý: nhóm
   **lãi hụt** lại chạy tốt hơn nhóm lãi vượt trong nửa sau.
3. **Cái tưởng là "tin tốt" thật ra là "giá đang tăng".** Một cái sổ chỉ nhìn giá 20 phiên
   trước ngày công bố — không đọc một dòng BCTC nào — tái tạo **116%** khoảng cách của sổ đọc
   lợi nhuận. Đây là lần thứ **sáu** phòng lab đo được luật "ở VN cái gì đang chạy thì chạy
   tiếp", chứ không phải phần thưởng cho thông tin.

**Ba điều dùng được ngay:**
- **Bảng "lãi quý vượt cùng kỳ" không phải tín hiệu mua.** Nó gần như không có thông tin sau
  khi trừ phần "mã đang tăng".
- **Nếu vẫn muốn dùng BCTC, dùng dạng MỨC chứ đừng dùng dạng TIN**: B/M cao (rẻ theo sổ sách),
  lợi nhuận có tiền mặt đi kèm (CFO ≥ lợi nhuận), lợi nhuận gộp/tổng tài sản cao — ba thứ này
  campaign trước đo là có thông tin thật (nhưng vẫn chưa phải một cuốn sổ hoàn chỉnh). Nhịp
  quý, không phải nhịp tin.
- **Cẩn thận với giá khớp.** Cái sổ thử nghiệm này sống nhờ mua đúng giá đóng cửa (ATC).
  Nếu mua trong phiên theo giá mở cửa, kết quả xấu đi thêm **5,6 điểm %/năm**; mua đuổi theo
  giá cao trong phiên thì **−19 điểm %/năm**. Quy tắc chung cho mọi thứ anh mua theo hệ thống:
  **đặt ATC, đừng đuổi giá trong phiên.**

**Một manh mối còn sống (chưa được kiểm chứng, đừng đem tiền vào):** doanh nghiệp **công bố
BCTC SỚM hơn thường lệ** có vẻ chạy tốt hơn ở cả hai nửa mẫu (+5,4 và +5,9 điểm %/năm so với
rổ; bản giữ 20 phiên hơn VN-Index +3,1 điểm % ở nửa sau), và nó không phải momentum cũng không
phải "mã lớn". Nhưng nó mới là 1 trong 16 phép thử đã khai, chưa qua kiểm định đa phép thử, và
còn một cách giải thích chưa loại được: mua sớm trong mùa công bố (giữa tháng 1 / giữa tháng 4
/ cuối tháng 7 / giữa tháng 10) tự nó có thể đã là lý do. **Cần một campaign riêng.**

---

*Số liệu cuối: phiên 2026-08-28. Đây là nghiên cứu Tier-1/STAGE-1, chưa qua engine validation,
chưa forward-paper, và michu không có kênh thực thi nào ở VN.*
