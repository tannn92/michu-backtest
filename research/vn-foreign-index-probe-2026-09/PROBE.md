# PROBE — foreign-index review events & historical VN index weights (data feasibility, 2026-09-05)

Scope: can the lab rebuild (a) add/drop events with announce + effective dates for the FOREIGN indices that
Vietnam ETFs track (FTSE Vietnam / FTSE Vietnam 30 → XFVT, 00885; MVIS Vietnam / MarketVector Vietnam Local → VNM;
MSCI Frontier → 2804.HK) and (b) historical free-float-capped weights for VN30 / VNDIAMOND / VNFINLEAD.
~60 polite requests, public sources only; raw samples in `scratch/`, parsers in `fetch_sample.py`
(`ftse_weights ftse_notice ftse_hist fubon_pcf vaneck_xlsx msci_pr mv_reviews hsx_api hose_pdf vietstock_sitemap cafef_sitemap wayback`).

## 1. Source table

| source | index / fund | fields | first → last | requests for full history | PIT (announce vs effective) | verdict |
|---|---|---|---|---|---|---|
| FTSE Russell review **notice PDF** `research.ftserussell.com/products/index-notices/home/getnotice/?id=N` (public, no login) | FTSE Vietnam Index Series (FTSE Vietnam, Vietnam All-Share, **Vietnam 30**) | announce date, "applied after close Fri D", "effective Mon D+3"; add/drop list is an **xlsx attachment** (`Vietnam_Index_Review_Mar_2026_TN.xlsx`) → `GetAttachment` redirects to login | ids found: Mar-2024 2611738, Mar-2025 2615264, Mar-2026 2618968 (ids sequential ~3.6k/yr; older ids not discoverable without the login listing) | 1/quarter once ids known; listing + attachment need **free research-portal registration** | announce = **1st Friday** of Mar/Jun/Sep/Dec (after VN close) · implement = **3rd Friday close** · effective next Monday → lag 14 d; semi-annual reviews Mar/Sep, June/Dec = quarterly check (fast entrants) — ground rules §6.1 (`scratch/ftse_ground_rules.txt`) | **PARTIAL** (dates USABLE; names need login or news mirror) |
| FTSE public "Indicative Index Weight Data" PDF `…/DownloadConstituentsWeights/?indexdetails=FVTTT` | FTSE Vietnam Index | constituent name (no ticker), weight % as at last quarter-end | current quarter only (30 Jun 2026) | n/a | published in arrears | **NO** for history (current snapshot only); no public code for FTSE Vietnam 30 |
| Fubon 00885 PCF `websys.fsit.com.tw/FubonETF/Trade/Pcf.aspx` (ASP.NET postback: hidStkId=00885, sDate) | Fubon FTSE Vietnam ETF | PCF date, NAV, **units outstanding, Δunits vs prev day**, NAV/unit — **no stock basket** (cash-creation ETF) | **2021-04-19 → today**, daily (tested 2021-04-19, 2021-04-26, 2023-03-17, 2025-06-20) | ~1,300 POSTs (1 per trading day) | n/a — but daily creation/redemption flow of the largest foreign VN ETF is PIT-clean by construction | **USABLE for FLOW, NO for weights** |
| Fubon / CMoney / MoneyDJ holdings pages | 00885 | current holdings + weights (as-of 2026-08-28) | current only; Wayback snapshot fetch → 429 | n/a | | **NO** (history) |
| MarketVector `/data/reviews` (+ `/insights/index-updates/quarterly-and-semi-annual-index-review-results-for-qN-YYYY`) | MarketVector Vietnam Local (MVVNML, since 2022-11), MVIS Vietnam (MVVNM) | list page: Last Review, Published On; announcement page: publish date + implementation date; **review results xlsx = `/userlogin`** (free e-mail registration) | list current; results archive behind login | 1 per review after registration | announce = **2nd Friday** of Mar/Jun/Sep/Dec 23:00 CET · implement = **3rd Friday close** · effective next day → lag 7 d (Index Guide §2.1, `scratch/mv_guide.txt`); universe cut-off = last business day of Feb/May/Aug/Nov | **PARTIAL** (free login likely unlocks; MVIS pre-2022 archive unverified) |
| VanEck VNM holdings xlsx `vaneck.com/us/en/etf/equity/vnm/holdings/download/xlsx/` | VNM (MarketVector Vietnam Local) | Ticker `VIC VN`, name, FIGI, shares, MV US$, % NAV, as-of date | **current day only** (`?date=` ignored → cookie page); Wayback: no snapshots of the holdings URL | n/a | | **NO** (history), USABLE as forward daily collector (1 req/day) |
| MSCI QIR press release `app2.msci.com/eqb/pressreleases/archive/MSCI_<Mon><YY>_QIRPR.pdf` | MSCI Frontier Markets (Premia 2804 tracks MSCI Vietnam ≈ VN slice) | counts of adds/deletes + **3 largest additions** per index, effective date | tested **May-2011 → Aug-2026** (quarterly) | 1/quarter (~62) | announce ~2nd week of Feb/May/Aug/Nov (evening CET) · effective close of last business day of the month → lag ~2.5 wk | **PARTIAL** (Vietnam names only when top-3; full list client-only → news mirror) |
| Premia 2804 page `etfprod.premia-partners.com/etf/2804` | Premia MSCI Vietnam | factsheet PDF; holdings rendered by JS | current | | | **NO** |
| **vietstock sitemap** `vietstock.vn/sitemap.xml` (36 MB, one request; 192k URLs) | FTSE / VNM(MVIS) / MSCI / Fubon review articles | slug has yyyy/mm; article = announce-day list of adds/drops + broker previews (BSC/SSI/VND/KBSV/MAS) | **2019-01 → now**: FTSE 166 URLs (56 review articles / **23 quarters**), VNM 199 (59 / 23 q), MSCI 169 (23 / 12 q), Fubon 15 | ~1 article per event (~150 total) | article datetime = publication (announce-day evening) → PIT-clean | **USABLE** 2019→ |
| **cafef monthly sitemaps** `cafef.vn/sitemaps/sitemaps-YYYY-M-D1-D2.xml` (6 files/month) | same | slug ends with yyyymmddHHMMSS | **2016-01 → now** (sitemap index lists 2016…2026); 2016-03 HNG/FTSE, 2017-09 FTSE +PLX and VNM −FLC +HBC found | 3 files per review month × 4 × 11 yr ≈ 130 sitemap fetches + ~120 articles | same | **USABLE** 2016→ |
| tinnhanhchungkhoan sitemaps `news-YYYY-M.xml` | same | | 2009/2013 files exist but contain 1 URL (empty) → pre-2014 not there | | | NO for <2016 |
| Wayback (`archive.org/wayback/available` OK; CDX and `web.archive.org/web/…` → **429** every attempt) | all | | | | | **NO** (same as VN30 build) |
| **HOSE review PDF** "Danh sách thành phần HOSE-Index tháng M/YYYY" (mirrors static2.vietstock.vn, cmsv5.fiingroup.vn, staticfile.hsx.vn) | VN30, VNDIAMOND, VNFINLEAD, VN100… | per stock: **KLLH tính chỉ số, free-float % (rounded), cap factor %** → capped FF weight reconstructible with close price | lab already holds VN30 2015-01, 2017-01, 2020-01, 2022-01, 2022-07, 2024-01, 2025-04, 2025-10, 2026-01, 2026-04 + VNDIAMOND 2023-10, 2025-01, 2025-04 (`index_membership_official_snapshots.json`); the ff/cap columns were **not** extracted yet | ~1 PDF per review (VN30 ≈ 30 semi-annual + quarterly ff/cap updates from 2020) — finding mirrors is the cost | announce_date = PDF date (2–3 wk before effective) | **USABLE** (weights at each review, ≥2019 near-complete; earlier sparse) |
| hsx.vn new SPA → `api.hsx.vn/l/api/v1/securities/indicies/0` (list; VN30=5, VNDIAMOND=2, VNFINLEAD=3) | HOSE indices | list works; `/securities/indicies/5` → `data: []`, `/indicies/5/report-index` → placeholder zeros | current only, and constituents not served | | | **NO** |
| SSI iboard `iboard-query.ssi.com.vn/stock/group/VN30` | VN30 | current basket + quotes, **no weights** | current | | | NO (weights) |
| DCVFM / Dragon Capital (E1VFVN30, FUEVFVND PCF) | domestic ETFs | dcvfm.com.vn → JS redirect to dragoncapital.com.vn (Salesforce Lightning app, no crawlable links); SSIAM page has only weekly NAV / disclosure PDFs | | | | **NO** (not reachable by curl; history unknown) |

## 2. Feasibility verdict

**(a) ≥ 15 foreign-index review events with announce + effective + add/drop tickers — YES.**
FTSE Vietnam (+ Vietnam 30 since 2021) and MVIS/MarketVector Vietnam both have a hard calendar (FTSE 1st→3rd Friday,
MV 2nd→3rd Friday of Mar/Jun/Sep/Dec) and a news mirror that names the adds/drops on announcement evening:
cafef 2016→ (≈43 quarterly reviews per index) and vietstock 2019→ (23 quarters each, cross-check). Expect ~50 %
of reviews to carry ≥1 change → **~40–60 FTSE events + ~40–60 MVIS/MV events + Fubon (FTSE Vietnam 30, since 2021)**,
comfortably > 15. From 2024 the FTSE notice PDF gives official dates; a free research-portal and MarketVector
registration would unlock the official xlsx lists (not tested — human sign-up). MSCI Frontier: dates official
(2011→), Vietnam names only via news (12 quarters on vietstock) → secondary.
Not feasible for free: 2008–2015 FTSE history (no sitemap coverage; Wayback 429), MVIS 2009–2015 lists.

**(b) historical weights — PARTIAL-YES.** No ETF-holdings archive exists (VanEck/Fubon current-only, Fubon PCF has
no basket, DCVFM unreachable, Wayback blocked). But the HOSE review PDFs carry KLLH × free-float × cap factor per
stock, so **capped free-float weights at each review date are reconstructible** (weight_i ∝ P_i·KLLH_i·ff_i·cap_i)
for every period whose PDF the lab already holds (10 VN30 + 3 VNDIAMOND) and for the rest by locating mirrors
(fiingroup crawler URLs from 2019, vietstock static from 2015). Foreign dose proxy: Fubon daily units × NAV
(TWD) since 2021-04 and VanEck AUM give ETF size; per-stock foreign dose = ETF AUM × index weight (weights from the
login xlsx or, for FTSE Vietnam, the quarter-end public PDF going forward).

**Collector effort (est.):** FTSE + MV events from cafef/vietstock sitemaps + article parsing + manual cross-check
≈ **8–12 h**; HOSE PDF ff/cap extraction on existing PDFs ≈ 2 h, + mirror hunting for missing periods ≈ 4–6 h;
Fubon daily flow loop ≈ 1 h (1,300 POSTs ≈ 30 min at 1.2 s); VanEck/FTSE forward daily snapshots ≈ 1 h.
**PIT rule:** event is known at the close of announcement day A (FTSE/MV publish Friday evening VN time, after the
ATC) → first tradable session = A+1 (Monday); implementation trades hit the **3rd-Friday ATC** (foreign ETFs
rebalance at that close, effective the next session) → hand rule = buy close A+1, sell at the 3rd-Friday close
(= E−1 of the effective Monday). Broker previews appear 1–3 weeks before A (cafef/vietstock "dự báo") and the
universe cut-off is public (FTSE: Monday 4 weeks before E; MV: last business day of the prior month) → also test
t0 = cut-off for pre-announcement drift, as in the VN30 campaign.
