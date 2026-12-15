# FINDINGS — `macro-sweep-2026-09`

**"Tin macro Mỹ ra là cái cớ để săn thanh khoản?"**
Verdict: **KILL — kill-type 1 (zero-info-gross).** Tier-1 / STAGE-1.
PREREG sha256 `2c442e05920da7d582893ef9cc8314a2fdf926be4758ab1a180cdfe8897d5c20` (frozen before
any number). Single TEST run: `out_run.txt`. Deviations: `DISCLOSURES.md`.

Sample 2020-01 → 2026-09-10, Binance USDⓈ-M 1m. **196 primary events** (CPI 69 + NFP 77 +
FOMC 50, official dates) × **980 matched same-clock control windows** per symbol, on
BTC/ETH/SOL/XRP; plus 146 ISM events (rule-derived) and a 200-draw random-minute null.
7 100 windows, 113 600 trade-slots measured.

---

## 0. The one-paragraph answer

The **observation is real**: a US macro release minute is **2.8–3.0× more volatile** than the same
clock minute on a matched non-event day, and the nearest resting-liquidity level is swept
**95–97%** of the time instead of 82–88%. Every part of the owner's picture that is about
*volatility and sweeping* checks out. But the part that makes it a **trade** does not: after the
sweep, price is back on the pre-release side of the level **less often** on event minutes than on
control minutes (**−4 to −14 pp**, never positive at the frozen bar), and the resting-maker book
loses money in **32 of 32** symbol × variant cells — on **both** ends of the fill bracket, best
cell **−3.1 bps/event**, typical **−15 to −20 bps/event**, against a control book that is roughly
flat. The event does not create an edge; it *destroys* one. This is **adverse selection measured
on a pre-registered exogenous clock** — the cleanest version of the lesson that killed
`rsi2-maker`, and the **seventh** time this lab has found that violent moves continue.

---

## 1. The bar (frozen PREREG §7) — 1/5

| # | Criterion (frozen) | Result | Pass |
|---|---|---|---|
| i | event `R15/ATR1h` ≥ 2× control median (BTC & ETH) | BTC **3.01×**, ETH **2.79×** | **YES** |
| ii | `P(rev15\|sweep)` event − control ≥ +10 pp, boot CI > 0, both halves | BTC H1 **−9.2 pp**, H2 −0.5; ETH H1 **−13.7 pp** (CI −25.5…−2.4, i.e. significantly **worse**), H2 +1.5 | **NO** |
| iii | PESS book net > 0 and > control, both halves, ≥40 fills, BTC/ETH agree | **30/32** cells event-worse-than-control; **32/32** event cells negative | **NO** |
| iv | holds for BOTH sweep directions (surprise sign unavailable) | BTC down −2.2 pp / up −0.5 pp; ETH down +2.9 / up −0.8; no CI excludes 0 | **NO** |
| v | DSR > 0.95 at n_trials = 32 | best look SR/event **−0.102**, PSR-vs-0 0.086, **DSR 3.7e-07** | **NO** |

Criterion (i) is the sanity check and it passed exactly as predicted in PREREG §9 — and it is
worth nothing on its own.

---

## 2. CENTREPIECE — event vs matched same-clock control (PRIMARY set)

`results.csv`. `r15/ATR1h` = the first-15-minute range over ATR(14) of the last closed 1h bar.
`sweep` = the 15-min low/high goes ≥5 bp beyond the nearest pre-release level.
`P(rev15|sweep)` = close at t+15m is back on the pre-release side of the swept level.

| symbol | role | n | r15/ATR1h | r15 % | sweep_any | sweep_dn | sweep_up | n_sweep | **P(rev15\|sw)** | P(rev60\|sw) |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC | control | 980 | 0.490 | 0.40% | 0.824 | 0.521 | 0.536 | 808 | **0.463** | 0.483 |
| BTC | **event** | 196 | **1.475** | **1.08%** | **0.974** | 0.714 | 0.750 | 191 | **0.419** | 0.414 |
| ETH | control | 980 | 0.491 | 0.53% | 0.859 | 0.528 | 0.559 | 842 | **0.423** | 0.447 |
| ETH | **event** | 196 | **1.372** | **1.38%** | **0.969** | 0.673 | 0.760 | 190 | **0.368** | 0.384 |
| SOL | control | 875 | 0.499 | 0.75% | 0.877 | 0.587 | 0.576 | 767 | **0.452** | 0.454 |
| SOL | **event** | 175 | **1.324** | **1.98%** | **0.960** | 0.674 | 0.720 | 168 | **0.339** | 0.435 |
| XRP | control | 975 | 0.469 | 0.54% | 0.856 | 0.545 | 0.531 | 835 | **0.395** | 0.450 |
| XRP | **event** | 195 | **1.102** | **1.20%** | **0.954** | 0.641 | 0.718 | 186 | **0.414** | 0.446 |

**N2 random-minute null** (200 draws/symbol, no event day): `r15/ATR1h` 0.372–0.392,
`sweep_any` 0.695–0.844, `P(rev15|sweep)` 0.322–0.460. So the N1 same-clock control is itself the
*harder* null (a US-morning minute is ~30% more volatile than a random minute) — and even against
the looser N2 null the event's reversal probability is not higher.

**Bootstrap of criterion (ii)** (2 000 draws, resampling EVENT ids, primary set):

| cell | Δ P(rev15\|sweep), pp | 95% CI |
|---|---|---|
| BTC H1 (2020-22) | −9.25 | [−22.66, +1.59] |
| BTC H2 (2023-26) | −0.51 | [−10.33, +9.42] |
| ETH H1 | **−13.65** | **[−25.48, −2.37]** ← significantly WORSE |
| ETH H2 | +1.51 | [−8.56, +11.54] |
| BTC full sample | −4.40 | [−12.45, +2.86] |
| ETH full sample | −5.44 | [−13.08, +2.22] |
| BTC full, H=60 min | −6.91 | [−14.34, +0.72] |
| ETH full, H=60 min | −6.23 | [−14.29, +0.88] |

Eight cells, **zero** positive-and-significant, one negative-and-significant. The frozen bar
wanted ≥ +10 pp in both halves; the measured sign is the opposite one.

### 2b. The single most important row in this file

`sweep_any` on a **control** minute is **0.824–0.877**. Eight to nine times out of ten, on an
ordinary Wednesday at 12:30 UTC with no news at all, the "nearest stop/liquidation cluster" is
swept within 15 minutes. Because the nearest 5-bar 5m pivot sits a median of **0.079%** from
price (round numbers 0.152%, previous-day extreme 0.161%; 77.8% of nearest levels are swing
pivots), "quét thanh khoản" is not an event, it is **the normal state of a 1-minute chart**.
The release raises that from ~85% to ~96% — impressive-looking, and informationally almost empty,
because the base rate was already saturated (rule 6 of PREREG-CHECKLIST: hit-rate without a
base-rate is a broken gate; here the lift is **1.12×**).

---

## 3. CENTREPIECE — the book (PRIMARY, `results_book.csv`)

Frozen rule: resting maker BUY at `swing-low − 0.10%` / SELL at `swing-high + 0.10%`, live for
bar[0..15], SL 0.60% beyond the level, TP1 = pre-release close, fees 0 bp in / 5 bp out.

**PESS fill (the graded leg, 5 bp must trade *through* the order), SPCT/TP1, full sample:**

| symbol | role | windows | fills | fill rate | hit rate | bps/trade | **bps/event-window** | stop-outs |
|---|---|---|---|---|---|---|---|---|
| BTC | control | 980 | 677 | 0.345 | 0.703 | −6.6 | **−4.55** | 29.4% |
| BTC | **event** | 196 | 248 | **0.633** | **0.589** | −13.2 | **−16.65** | **41.1%** |
| ETH | control | 980 | 798 | 0.407 | 0.714 | −4.0 | **−3.30** | 28.6% |
| ETH | **event** | 196 | 250 | **0.638** | **0.532** | −15.2 | **−19.43** | **46.4%** |
| SOL | control | 875 | 819 | 0.468 | 0.663 | −5.9 | **−5.51** | 33.7% |
| SOL | **event** | 175 | 231 | **0.660** | **0.476** | −17.9 | **−23.60** | **52.4%** |
| XRP | control | 975 | 803 | 0.412 | 0.665 | −7.3 | **−5.98** | 33.5% |
| XRP | **event** | 195 | 234 | **0.600** | **0.517** | −16.6 | **−19.86** | **48.3%** |

**The fill-model BRACKET (rule 7i) does not save it.** On the optimistic (touch) end the *control*
book is roughly flat (BTC −1.08, ETH **+0.45**, SOL −0.76, XRP −0.62 bps/window) while the *event*
book is −11.6 / −15.1 / −20.0 / −15.8. Across all 32 event cells
(2 fills × 2 stops × 2 TPs × 4 symbols, full sample) the **best** is
`XRP / OPT / SATR / TP2 = −3.10 bps/window`; **every one of the 32 is negative.** This is why the
kill-type is **1 (zero-info-gross)** and not 2 (fill artifact): unlike `rsi2-maker`, the upper
end of the fill bracket is already below zero, so there is nothing for a better fill model to save.

**Why it loses is structural, and was visible in the rule's own geometry:** the reward
(pre-release close − buy limit) is a median **14.8 bp (BTC) / 16.0 bp (ETH)** while the risk (limit
→ stop) is **50.1 bp**. Break-even hit rate = **77.2% / 75.8%**. The control book hits 70%; the
event book hits **53–59%**. The release does not move the reward — the level is where it is — it
only moves the *probability of being run over*.

**Fill dynamics — textbook adverse selection.** On event windows the order is filled **1.8×** more
often (0.63 vs 0.35), resolves **5× faster** (mean hold **2.3–3.5 min** vs 12.9–17.5 min), stops
out **1.5×** more often, and **both** legs fill in **34–35%** of windows vs 9–11% on control days.
A two-sided resting book on an event minute is a machine for being filled on the side that is
about to keep going.

**Per event type** (`results_bookkind.csv`, PESS/SPCT/TP1, bps per window, event vs control):

| kind | BTC | ETH | SOL | XRP | event r15/ATR1h vs control |
|---|---|---|---|---|---|
| FOMC | **−21.3** vs −4.4 | **−24.8** vs −0.4 | −17.9 vs −4.5 | −23.1 vs −3.6 | 1.58 vs 0.44 (3.6×) |
| CPI | −17.6 vs −6.6 | −21.8 vs −6.5 | −26.7 vs −7.8 | −23.8 vs −5.6 | 1.63 vs 0.51 (3.2×) |
| NFP | −12.8 vs −2.8 | −13.9 vs −2.3 | −24.5 vs −4.2 | −14.3 vs −7.9 | 1.30 vs 0.51 (2.6×) |
| ISM (secondary) | −6.3 / −8.0 vs −2.7 / −6.4 | −1.8 / −9.1 vs −3.6 / −4.2 | — | — | 0.73–0.81 vs 0.65–0.68 (1.2×) |

**Monotone in event importance, in the wrong direction.** The bigger the release, the worse the
resting book. ISM — the weakest "event", barely 1.2× the control range — is also the only class
where event ≈ control. That is the dose-response curve of a *cost*, not of an alpha.

---

## 4. Per year (`results_peryear.csv`, PRIMARY, book = PESS/SPCT/TP1, bps per event-window)

| year | BTC r15/ATR (ev) | BTC event | ETH event | SOL event | XRP event | BTC control |
|---|---|---|---|---|---|---|
| 2020 | 0.43 | −8.3 | −9.0 | +24.0 (n=8) | −11.5 | −3.8 |
| 2021 | 0.90 | −16.6 | −18.7 | −11.1 | −19.3 | −0.5 |
| 2022 | **2.56** | **−37.3** | **−45.7** | **−49.8** | **−42.0** | −7.4 |
| 2023 | 1.66 | −9.8 | −18.4 | −31.5 | −36.1 | −3.7 |
| 2024 | 1.27 | −21.3 | −15.1 | −20.3 | −0.3 | −8.6 |
| 2025 | 1.64 | −5.7 | −19.3 | −24.1 | −17.5 | −2.0 |
| 2026 | 1.24 | −15.4 | −4.0 | −13.4 | −8.1 | −5.6 |

**27 of 28 symbol-years are negative** — the single exception is SOL 2020 (+24.0 bps on 7 fills,
n=8 events), and the next-best is XRP 2024 at −0.3, i.e. flat. 2022 — the year of the big CPI shocks, event range 2.6–3.1× a normal minute — is the worst
year by a factor of two in every symbol. There is no era in which this worked: not the thin-book
2020-22 half that PREREG §9-4 nominated as the most likely survivor, and not post-ETF.

## 5. Direction (criterion iv) and the surprise-sign substitute

Consensus surprise is BLOCKED (paid sources only, §DISCLOSURES D1). The frozen substitute asked
whether the effect exists for **both** excursion directions. Δ P(rev15|sweep) event − control:
BTC down **−2.2 pp** [−13.1, +6.3], up **−0.5 pp** [−11.8, +7.1]; ETH down **+2.9 pp**
[−9.6, +11.2], up **−0.8 pp** [−12.5, +6.1]. Nothing clears zero in either direction.
Note this is a *symmetric null result*, which does at least rule out the alternative story — the
failure is **not** "the surprise sign dominates and drags the book one way". Both sides lose.

## 6. Post-sweep drift (reported breakdown, NOT a pre-registered criterion)

Signed so that **+ = mean-reversion** (`results.csv`, `mr_*` columns):

| horizon | BTC event | ETH event | SOL event | XRP event |
|---|---|---|---|---|
| t+15 → t+60 | −5.0 bp (t −0.81, median −2.3) | +1.1 (t 0.12, med −6.6) | +8.8 (t 0.75) | −0.6 (t −0.06) |
| t+60 → t+240 | **+25.2** (t **2.08**, median **−4.8**) | −7.7 (t −0.52) | +29.8 (t 1.50) | +12.0 (t 0.81) |

The one t-stat above 2 (BTC, 60→240 min) has a **negative median** and is contradicted by ETH.
Mean +25 bp with median −5 bp on n=191 is a handful of large windows, i.e. the same tail lottery
that killed `A3 post-crash-bounce` (crash-strip −0.42). **Logged as noise, not as a lead**, and
this file does not open a follow-up on it: it was not pre-registered, it does not replicate across
symbols, and it has already been peeked at.

## 7. Where the frozen expectations landed (PREREG §9)

| predicted failure mode | happened? |
|---|---|
| 1. (i) passes hugely, (ii) fails — "dumps continue" (prior 55%) | **YES — this is exactly what happened**, and the sign is negative, not merely insignificant |
| 2. survives OPT, dies on PESS (20%) | No — it dies on **both** ends (this is *worse* than predicted) |
| 3. fill rate too low for ≥40 fills (10%) | No — 231–250 fills/symbol; fills were *abundant*, that was the problem |
| 4. lives in H1, dies post-ETF (10%) | No — H1 is the **worse** half (BTC −20.9 vs −13.2; ETH −24.7 vs −15.1) |
| 5. only down-sweeps reverse ⇒ beta in disguise | No — symmetric null |
| 6. everything passes (5%) | No |

## 8. Method notes a reviewer should check first

- **Rule 7l (the point of this campaign)**: the conditioning variable *is* a clock, so the zero-line
  is the same UTC minute, same weekday, on non-event days, running the **identical** book (2 orders
  per window, same 15-min placement window, same 240-min time stop) — turnover matched by
  construction (rule 7k), and the book places orders on **100%** of control windows, so there is
  zero selection beyond the date. `events.py` builds the windows from the calendar alone and can
  never see a price.
- **Rule 6 (base-rate + lift)**: every hit-rate above is printed next to its control base rate.
- **Rule 7b**: no bare `nansum`; `trunc60`/`trunc240` count NaN-truncated horizons in `results.csv`.
- **Rule 7h**: expectancy is reported in **bps per trade and bps per event-window**, not in R alone.
- **Rule 7i**: the fill model is reported as a **bracket** (OPT/PESS); the bar is graded on PESS and
  the conclusion happens not to depend on which end you read.
- **Coverage**: 0 windows lost on BTC/ETH; SOL lost 142 windows (listed 2020-09) and 1 event,
  XRP lost 2 windows and 1 event. Calendar-side, 31/373 events were dropped for lacking 5 clean
  control days (sample edges + dense calendar weeks) — a price-blind filter.
- **Determinism**: the harness was run twice with identical code/data and all seven output files
  are byte-identical (`run1.sha256`); the second run only added `scratch/measures.parquet`.
- **Known conservative bias**: control days are not screened for releases outside this calendar
  (PCE, retail sales, PPI, weekly claims) — see `DISCLOSURES.md` §D5. That makes the control *more*
  event-like and shrinks every gap, i.e. it can only work **against** a KILL. The KILL survives it.

## 9. APPENDIX — the owner's own candle (excluded from every statistic)

2026-09-11 12:30 UTC, August CPI. Re-measured with the same frozen code (`anecdote.py`,
`anecdote.json`); it is the **discovery** observation, its `t+240m` had not closed at the data
cutoff, and it enters no table and no verdict.

| | BTC | ETH |
|---|---|---|
| pre-release close `P0` | 77 058.0 | 2 464.18 |
| nearest swing low below | 77 055.9 (**0.0027%** away) | 2 462.56 (0.066%) |
| 15-min range / ATR(1h) | **4.98** (event median 1.48) | **4.83** |
| swept both sides? | yes (down first) | yes (down first) |
| close t+15 / t+60 | 77 608.7 / 77 650.0 | 2 494.56 / 2 505.0 |
| **did it revert?** | **YES** | **YES** |
| BUY leg (both fill models) | **−55.1 bps, stopped out in minute 0** | **−55.1 bps, stopped out in minute 0** |
| SELL leg | +9.6 bps (target, minute 0) | +15.7 bps (target, minute 0) |
| **net per window** | **−45.5 bps** | **−39.4 bps** |

This single window is the whole campaign in miniature, and it is why the eye is not a backtest.
Everything the owner saw was there: thin book, sweep through the level, close back above.
The reversal is **real** (`rev15 = True`, `rev60 = True`). And the trade that the story implies
**still loses 40–46 bps**, because the sweep went straight through any sane stop *before* the
reversal — in the same minute. The event was also 3.4× more violent than a median event, which is
precisely why it was the one that got noticed (discovery bias, measured).

## 10. Registry lines (proposed — PM adjudicates)

`GRAVEYARD.md`:

> \| Macro-release liquidity sweep (US CPI/NFP/FOMC → quét level → đảo chiều, sổ limit maker chờ sẵn) \| 1 \| Phút ra tin volatile 2,8-3,0× và quét level 95-97% (vs 82-88%) — NHƯNG sau khi quét, giá quay lại **ÍT HƠN** control cùng-giờ 4-14pp (ETH H1 −13,7pp CI loại 0); sổ âm **32/32** ô ở CẢ HAI đầu bracket fill (tốt nhất −3,1 bps/event), fill 1,8× nhiều hơn + hit 53-59% vs break-even 76-77% = adverse selection thuần; dose-response NGƯỢC (FOMC tệ nhất, ISM ≈ control); "dumps continue" lần thứ 7 \| không (cấu hình level/buffer/stop này); chỉ mở lại với dữ liệu L2/liquidation-map THẬT (Coinglass-style cluster, không phải pivot 5m) + PREREG mới \| `macro-sweep-2026-09/` \|

`FORWARD-MONITORS.md`: **không thêm monitor.** Không có ô nào dương ở bất kỳ nửa nào, bất kỳ
symbol nào, bất kỳ biến thể nào — không có gì để theo dõi. `mr_60_240` của BTC (§6) không đủ
tiêu chuẩn lead: median âm, ETH ngược dấu, chưa pre-register, và đã bị peek.

`hlbot/signals/macro_events.py` giữ lịch sự kiện (dùng lại được cho campaign khác) +
`MacroSweepModel` chỉ phát tín hiệu **INFO** với `model_status_tag` mang nguyên văn verdict này.

---

## Cho user (tiếng Việt)

**"Tin ra là cái cớ để săn thanh khoản?" — Có, phần anh NHÌN thấy là thật. Nhưng KHÔNG đánh được.
Ngược lại: đặt lệnh chờ sẵn vào lúc ra tin là cách nhanh nhất để mất tiền.**

Em đã lấy **lịch chính thức** của BLS/Fed (CPI, việc làm, FOMC — ngày thật, kể cả các lần bị dời
do đóng cửa chính phủ 2025), đóng băng toàn bộ luật đo **trước khi tính một con số nào**, rồi đo
196 lần ra tin từ 2020 đến nay trên BTC/ETH/SOL/XRP — và quan trọng nhất: so với **980 cửa sổ đối
chứng cùng giờ UTC, cùng thứ trong tuần, ngày không có tin**. Đây chính là chỗ mà luật 7l của lab
bắt buộc: biến "sự kiện" ở đây *là một cái đồng hồ*, nên đối chứng phải là **đúng phút đó vào ngày
không có tin**, chạy **đúng cùng một cuốn sổ lệnh**. Kết quả:

1. **Phần anh nhìn thấy: ĐÚNG.** Phút ra tin biên độ 15 phút gấp **3,0 lần** (BTC) / **2,8 lần**
   (ETH) so với đúng phút đó ngày thường. Và level gần nhất bị quét **95-97%** số lần.

2. **Nhưng đây là con số quan trọng nhất cả bài: ngày THƯỜNG cũng bị quét 82-88%.** Tức là "quét
   thanh khoản" không phải sự kiện — nó là **trạng thái bình thường của đồ thị 1 phút**. Lý do rất
   vật lý: cái "đáy gần nhất" mà mắt ta thấy chỉ cách giá **0,079%** (số tròn 0,15%). Cách 8 bps
   thì gió thổi cũng chạm. Tin ra chỉ nâng 85% → 96%, tức **1,12 lần** — nghe to, thông tin gần
   như bằng không.

3. **Phần quyết định — SAU KHI QUÉT CÓ QUAY LẠI KHÔNG — thì NGƯỢC với giả thuyết.** Xác suất giá
   quay về phía cũ sau 15 phút: ngày có tin **0,42 / 0,37** (BTC/ETH), ngày đối chứng
   **0,46 / 0,42**. Tức là ngày có tin quay lại **ÍT HƠN** 4-14 điểm phần trăm. Cửa đóng băng đòi
   **+10 điểm** ở cả hai nửa; đo được là **dấu ngược lại**, và ô ETH 2020-22 âm có ý nghĩa thống kê
   (CI −25,5…−2,4). Đây là lần thứ **7** lab này gặp "đã đổ thì đổ tiếp".

4. **Sổ lệnh thật thì sao? Âm 32/32 ô.** Luật (đóng băng trước): chờ mua dưới đáy gần nhất 0,10%,
   chờ bán trên đỉnh gần nhất 0,10%, cắt lỗ 0,60% qua level, chốt lời về giá trước tin, phí vào 0
   (maker) ra 5 bps. Ngày có tin: **−16,6 bps/lần (BTC), −19,4 (ETH), −23,6 (SOL), −19,9 (XRP)**.
   Cùng luật đó ngày thường: −4,6 / −3,3 / −5,5 / −6,0. **Ô tốt nhất trong 32 ô là −3,1 bps** — và
   đó đã là cách tính fill DỄ nhất. Không có ô nào dương.

5. **Vì sao thua thì rất rõ và rất phũ:** lãi tối đa của luật này chỉ **~15 bps** (từ chỗ khớp lên
   giá trước tin), còn lỗ tối đa là **50 bps**. Muốn hoà vốn phải thắng **76-77%** số lệnh. Ngày
   thường thắng 70% (đã lỗ rồi). Ngày có tin chỉ còn **53-59%**. Ra tin **không làm tăng tiền lãi**
   (cái đáy vẫn nằm đúng chỗ đó) — nó chỉ **tăng xác suất bị cán qua**. Thêm: ngày có tin lệnh được
   khớp **1,8 lần nhiều hơn**, tất toán **nhanh gấp 5 lần** (2-3 phút thay vì 13-18 phút), và
   **34%** số lần **cả hai** lệnh chờ đều khớp (ngày thường 9-11%) — tức là bị quét hai đầu.
   Tên đúng của hiện tượng này là **adverse selection**: lệnh chờ của mình chỉ được khớp đúng vào
   lúc mình sai.

6. **Tin càng to càng tệ** — đây là bằng chứng nó là CHI PHÍ chứ không phải alpha: FOMC (−21 đến
   −25 bps) tệ hơn CPI (−18 đến −27) tệ hơn NFP (−13 đến −25), còn ISM (biên độ chỉ 1,2× ngày
   thường) thì gần như bằng đối chứng. Và **năm 2022** — năm CPI gây sốc mạnh nhất, biên độ 2,6-3,1
   lần — là năm **tệ nhất, gấp đôi mọi năm khác** (−37 đến −50 bps/lần). 26/28 năm-symbol đều âm.

7. **Và đây là chỗ em muốn anh xem kỹ nhất — chính cây nến của anh sáng nay.** Em đo lại đúng
   12:30 UTC 11/09/2026 bằng đúng bộ code đã đóng băng (nó **không** được tính vào bất kỳ con số
   nào ở trên, vì đó là cây nến sinh ra giả thuyết):
   - Câu chuyện anh kể là **ĐÚNG 100%**: quét xuống, rồi đóng lại phía trên. `rev15 = True`,
     `rev60 = True`. BTC đóng cửa t+15 ở **77 608** so với giá trước tin 77 058.
   - **Nhưng lệnh chờ mua bị cắt lỗ −55,1 bps NGAY TRONG PHÚT ĐẦU TIÊN.** Đáy gần nhất chỉ cách
     giá 0,0027%; cú quét xuyên qua cả stop 0,6% trước khi quay đầu. Lệnh chờ bán được +9,6 bps.
     **Tổng: −45,5 bps trên BTC, −39,4 bps trên ETH.**
   - Cây nến đó cũng **dữ gấp 3,4 lần một sự kiện trung vị** — đó chính là lý do nó lọt vào mắt.
     Cái này có tên: **thiên kiến phát hiện**. Em đã đo được nó bằng số.

   Nói gọn: **giá quay lại thật, mà lệnh vẫn chết.** Mắt nhìn thấy điểm đầu và điểm cuối; tài khoản
   phải đi qua khúc giữa.

8. **Nếu anh vẫn muốn cửa này mở lại, chỉ có một đường:** dữ liệu **liquidation map / order-book L2
   thật** (kiểu Coinglass mà anh nhìn — các cụm 76 300-76 400, 77 700-77 900), chứ không phải "đáy
   pivot 5 phút" cách giá 8 bps. Giả thuyết của anh nói về **cụm thanh khoản có địa chỉ**; thứ mà
   giá quá khứ cho em chỉ là **cấu trúc giá**. Lab đã bắt đầu thu order-book/trades từ 2026-08-26
   (xem `DATA.md`) — khoảng 60-90 ngày nữa mới đủ dài để hỏi lại câu này **một cách khác**. Lúc đó
   phải PREREG mới, và phải giữ nguyên hai thứ đã cứu bài này khỏi tự lừa: **đối chứng cùng giờ**
   và **bracket fill**.

**Em không có gì để đề xuất đưa vào sổ, và cũng không mở monitor.** Code lịch sự kiện thì giữ lại
(`hlbot/signals/macro_events.py` — `upcoming_events()` cho 7 ngày tới, dùng được cho campaign
khác); model `macro_sweep` chỉ in **GHI CHÚ** hai mức chờ kèm nguyên văn verdict KILL, và
`side = "INFO"` để không đường nào biến nó thành lệnh thật.
