"""Point-in-time event table of FOREIGN index reviews that move Vietnamese stocks.

Indices / trackers
------------------
FTSE_VIETNAM          FTSE Vietnam Index (Xtrackers FTSE Vietnam Swap UCITS ETF, XFVT)
FTSE_VIETNAM_ALLSHARE FTSE Vietnam All-Share (selection universe; reported by the press when named)
FTSE_VIETNAM_30       FTSE Vietnam 30 (Fubon FTSE Vietnam ETF 00885.TW, since 2021-04)
MV_VIETNAM            MVIS Vietnam Index (-> 2022-11) / MarketVector Vietnam Local Index (2022-11 ->), VanEck VNM
MSCI_FRONTIER         MSCI Frontier Markets Index (Vietnam slice; Premia 2804.HK tracks MSCI Vietnam)
MSCI_FRONTIER_SMALL   MSCI Frontier Markets Small Cap (when the press names Vietnamese changes)

Calendar rules (ground rules read in research/vn-foreign-index-probe-2026-09/scratch)
-------------------------------------------------------------------------------------
FTSE  (Ground Rules v4.0 §6.1): reviews Mar/Jun/Sep/Dec (Mar/Sep semi-annual, Jun/Dec quarterly check).
      Data cut-off = Monday four weeks before the effective date. Notice published on the 1st Friday of
      the review month (after the VN close; e.g. notice 2618968 dated 06 Mar 2026). Changes applied after the
      close of the 3rd Friday ("rebalance session"), effective the following Monday.
MV    (MarketVector Vietnam Local Index Guide §2.1): universe cut-off = last business day of Feb/May/Aug/Nov;
      results announced on the 2nd Friday of Mar/Jun/Sep/Dec (23:00 CET = ~05:00 VN Saturday -> the VN press
      reports on Saturday morning); implemented on the close of the 3rd Friday; effective the next dissemination
      day (Monday). MVIS Vietnam (pre-2022) followed the same 2nd/3rd-Friday schedule.
MSCI  quarterly index reviews Feb/May/Aug/Nov; announcement ~2nd week (date taken from the official press release
      PDF app2.msci.com/eqb/pressreleases/archive/MSCI_<Mon><YY>_QIRPR.pdf, evening CET = VN next morning);
      implemented as of the close of the last business day of the month, effective the next session.

PIT rule (PROBE.md): the event is public at the close of announce_date A (FTSE Friday evening VN; MV Saturday
morning VN; MSCI ~05:00 VN on A+1 -> announce_date = A+1 VN calendar). First tradable VN session = next session
after A. Tracking ETFs trade at the close of ``rebalance_session`` (3rd Friday / MSCI's official close, which is
the last business day or 1-4 days earlier around US holidays) = the session before ``effective_date``.
``announce_date`` is NEVER the effective date and never an article's edit date: for mirrors it is the article's
``datePublished`` (cafef slug / vietstock meta), for FTSE notices the printed date, for MSCI the press-release
date + 1 day.
CAVEAT FTSE_VIETNAM_30 (Fubon): FTSE does not publish the V30 change list publicly ("FTSE không công bố chính
thức"); the VN press only learns it from Fubon's post-rebalance holdings 1-2 weeks after the notice. Those rows
carry ``confidence=one-mirror-post-rebalance`` with the mirror date in ``notes`` -> for public-PIT tests use the
mirror date (or treat V30 as not PIT before the rebalance).

Curation: the automatic extractor proposes; every (index, period) was read by hand and fixed in
``foreign_index_raw/manual_overrides.json`` ({"INDEX|YYYY-MM": {"add": [...], "drop": [...], "no_change": true,
"note": "...", "announce_date": "...", "confidence": "..."}}) — edit there, never the CSVs.
``MSCI_FRONTIER_SMALL`` keeps only curated periods.

Stages (``--stage``): ``sitemaps`` (cafef monthly sitemaps 2016-> + vietstock sitemap.xml, cached under
``foreign_index_raw/``), ``articles`` (fetch + parse candidate articles, cached), ``official`` (FTSE notices by
id search 2024->, MSCI press releases 2016->), ``assemble`` (events + reviews CSV, applying
``foreign_index_raw/manual_overrides.json``), ``verify``. Every stage is resumable (skip-if-cached). Network is
polite: >= 1.2 s between requests to the same host.
"""
from __future__ import annotations

import argparse
import calendar as _cal
import datetime as dt
import json
import logging
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger("vn_foreign_index")

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "data_store" / "stock_vn" / "_meta"
RAW = META / "foreign_index_raw"
EVENTS_CSV = META / "foreign_index_events.csv"
REVIEWS_CSV = META / "foreign_index_reviews.csv"

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
MIN_GAP = 1.2

FTSE_INDICES = ("FTSE_VIETNAM", "FTSE_VIETNAM_ALLSHARE", "FTSE_VIETNAM_30")
ALL_INDICES = FTSE_INDICES + ("MV_VIETNAM", "MSCI_FRONTIER", "MSCI_FRONTIER_SMALL")
ETF_TRACKERS = {
    "FTSE_VIETNAM": "XFVT",
    "FTSE_VIETNAM_ALLSHARE": "",
    "FTSE_VIETNAM_30": "00885",
    "MV_VIETNAM": "VNM",
    "MSCI_FRONTIER": "2804 (MSCI Vietnam slice); iShares FM",
    "MSCI_FRONTIER_SMALL": "",
}
# Known FTSE notice ids (probe) used as anchors for the id -> date search.
FTSE_NOTICE_ANCHORS = {2611738: dt.date(2024, 3, 1), 2612620: dt.date(2024, 6, 6),
                       2613500: dt.date(2024, 9, 6), 2615264: dt.date(2025, 3, 7), 2618968: dt.date(2026, 3, 6)}

EVENT_COLS = ["index", "review_period", "symbol", "action", "cutoff_date", "announce_date", "announce_time_note",
              "effective_date", "rebalance_session", "source_primary_url", "source_secondary_url", "confidence",
              "notes"]
REVIEW_COLS = ["index", "review_period", "cutoff_date", "announce_date", "announce_date_rule", "announce_date_source",
               "effective_date", "rebalance_session", "n_add", "n_drop", "no_change_reported", "etf_trackers",
               "n_sources", "n_forecast_articles", "official_url", "source_primary_url", "source_secondary_url",
               "confidence", "notes"]


# =============================================================================================== calendar
def nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    """n-th ``weekday`` (Mon=0..Sun=6) of a month; n=1 is the first."""
    first = dt.date(year, month, 1)
    off = (weekday - first.weekday()) % 7
    return first + dt.timedelta(days=off + 7 * (n - 1))


def last_business_day(year: int, month: int) -> dt.date:
    d = dt.date(year, month, _cal.monthrange(year, month)[1])
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def next_business_day(d: dt.date) -> dt.date:
    d += dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def ftse_review(year: int, month: int) -> dict:
    """FTSE Vietnam Index Series review dates for a Mar/Jun/Sep/Dec month (ground rules §6.1)."""
    assert month in (3, 6, 9, 12)
    third_fri = nth_weekday(year, month, 4, 3)
    effective = third_fri + dt.timedelta(days=3)
    return {
        "review_period": f"{year}-{month:02d}",
        "cutoff_date": effective - dt.timedelta(days=28),          # Monday four weeks before effective
        "announce_date": nth_weekday(year, month, 4, 1),            # 1st Friday, notice after VN close
        "rebalance_session": third_fri,
        "effective_date": effective,
        "announce_time_note": "FTSE notice Fri (1st Fri of review month) after VN close; first tradable = Mon",
    }


def mv_review(year: int, month: int) -> dict:
    """MVIS / MarketVector Vietnam review dates (Index Guide §2.1). 3rd Friday moved back if not a business day."""
    assert month in (3, 6, 9, 12)
    second_fri = nth_weekday(year, month, 4, 2)
    third_fri = nth_weekday(year, month, 4, 3)
    prev_m = month - 1
    return {
        "review_period": f"{year}-{month:02d}",
        "cutoff_date": last_business_day(year, prev_m),
        "announce_date": second_fri,                                  # official (Fri 23:00 CET)
        "announce_date_vn": second_fri + dt.timedelta(days=1),        # public in VN on Saturday morning
        "rebalance_session": third_fri,
        "effective_date": next_business_day(third_fri),
        "announce_time_note": "MV publishes 2nd Fri 23:00 CET = Sat ~05:00 VN; first tradable = Mon",
    }


def msci_review(year: int, month: int, announce: dt.date | None = None) -> dict:
    """MSCI quarterly review; the announcement date is official only from the press release (else ~2nd Wed)."""
    assert month in (2, 5, 8, 11)
    lbd = last_business_day(year, month)
    ann = announce or nth_weekday(year, month, 2, 2)
    return {
        "review_period": f"{year}-{month:02d}",
        "cutoff_date": None,
        "announce_date": ann,                                          # press-release date (evening CET)
        "announce_date_vn": ann + dt.timedelta(days=1),               # public in VN next morning
        "rebalance_session": lbd,
        "effective_date": next_business_day(lbd),
        "announce_time_note": "MSCI press release evening CET (~05:00 VN next day); first tradable = next VN session",
    }


def review_calendar(first_year: int = 2016, last: dt.date | None = None) -> pd.DataFrame:
    """All (index, review_period) rows up to ``last`` (default today) with rule-derived dates."""
    last = last or dt.date.today()
    rows = []
    for y in range(first_year, last.year + 1):
        for m in (3, 6, 9, 12):
            f = ftse_review(y, m)
            if f["announce_date"] > last:
                continue
            for idx in FTSE_INDICES:
                if idx == "FTSE_VIETNAM_30" and ((y, m) < (2021, 9) or m not in (3, 9)):
                    continue  # V30 reviewed semi-annually (Mar/Sep, ground rules 6.6); Fubon 00885 listed 2021-04
                rows.append({"index": idx, **{k: v for k, v in f.items()}})
            v = mv_review(y, m)
            if v["announce_date"] <= last:
                rows.append({"index": "MV_VIETNAM", **v})
        for m in (2, 5, 8, 11):
            s = msci_review(y, m)
            if s["announce_date"] > last:
                continue
            rows.append({"index": "MSCI_FRONTIER", **s})
    df = pd.DataFrame(rows)
    return df


# =============================================================================================== http
class Http:
    def __init__(self) -> None:
        self.s = requests.Session()
        self.s.headers.update(UA)
        self._last: dict[str, float] = {}
        self.n = 0

    def get(self, url: str, *, timeout: float = 60, **kw) -> requests.Response:
        host = re.sub(r"^https?://([^/]+).*", r"\1", url)
        gap = time.time() - self._last.get(host, 0)
        if gap < MIN_GAP:
            time.sleep(MIN_GAP - gap)
        r = self.s.get(url, timeout=timeout, **kw)
        self._last[host] = time.time()
        self.n += 1
        return r


def _cached(http: Http, url: str, path: Path, *, binary: bool = False, ok_empty: bool = False) -> bytes | None:
    if path.exists() and (ok_empty or path.stat().st_size > 0):
        return path.read_bytes()
    try:
        r = http.get(url)
    except requests.RequestException as e:  # noqa: BLE001
        log.warning("GET fail %s: %s", url, e)
        return None
    if r.status_code != 200:
        log.info("HTTP %s %s", r.status_code, url)
        path.write_bytes(b"")  # remember the miss (404 sitemaps) so the run is resumable
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    return r.content


def pdftotext(pdf: Path) -> str:
    try:
        return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                              timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


# =============================================================================================== sitemaps
KEY_RE = re.compile(r"(ftse|vnm-etf|vnm|mvis|marketvector|market-vector|van-eck|vaneck|msci|fubon|"
                    r"etf.*(review|dao-danh-muc|co-cau|them|loai)|(review|dao-danh-muc|co-cau).*etf)", re.I)
NOISE_RE = re.compile(r"(nang-hang|thi-truong-moi-noi|watch-?list|theo-doi-nang-hang|vinamilk|"
                      r"vnm-.*(loi-nhuan|doanh-thu|co-tuc|ban-hang|sua)|sua-vinamilk|hut-von|hut-rong|rut-von|"
                      r"mua-rong|ban-rong|tuan-\d)", re.I)

CAFEF_RANGES_REVIEW = ("1-5", "6-10", "11-15", "16-20")           # Mar/Jun/Sep/Dec: FTSE 1st Fri, MV 2nd Fri/Sat
CAFEF_RANGES_PRE = ("1-5", "6-10", "11-15", "16-20", "21-25", "26-31")  # Feb/May/Aug/Nov: MSCI + forecasts


def cafef_month_files(year: int, month: int) -> list[str]:
    rngs = CAFEF_RANGES_REVIEW if month in (3, 6, 9, 12) else CAFEF_RANGES_PRE
    out = []
    for r in rngs:
        if r == "26-31":
            r = f"26-{_cal.monthrange(year, month)[1]}"
        out.append(f"https://cafef.vn/sitemaps/sitemaps-{year}-{month}-{r}.xml")
    return out


def cafef_slug_datetime(url: str) -> dt.datetime | None:
    m = re.search(r"-(\d{14})\d{0,4}\.chn$", url)
    if not m:
        return None
    try:
        return dt.datetime.strptime(m.group(1), "%Y%m%d%H%M%S")
    except ValueError:
        return None


def crawl_sitemaps(http: Http, first_year: int = 2016, last: dt.date | None = None) -> pd.DataFrame:
    """Collect candidate article URLs (cafef monthly sitemaps + vietstock sitemap.xml). Cached; resumable."""
    last = last or dt.date.today()
    cand: list[dict] = []
    sm_dir = RAW / "cafef_sitemaps"
    sm_dir.mkdir(parents=True, exist_ok=True)
    for y in range(first_year, last.year + 1):
        for m in (2, 3, 5, 6, 8, 9, 11, 12):
            if (y, m) > (last.year, last.month):
                continue
            for url in cafef_month_files(y, m):
                p = sm_dir / url.rsplit("/", 1)[1]
                b = _cached(http, url, p, ok_empty=True)
                if not b:
                    continue
                for loc in re.findall(r"<loc>([^<]+)</loc>", b.decode("utf-8", "ignore")):
                    if KEY_RE.search(loc) and not NOISE_RE.search(loc):
                        ts = cafef_slug_datetime(loc)
                        cand.append({"source": "cafef", "url": loc, "slug_ts": ts.isoformat() if ts else ""})
    vs = RAW / "vietstock_sitemap.xml"
    b = _cached(http, "https://vietstock.vn/sitemap.xml", vs)
    if b:
        for loc in re.findall(r"<loc>([^<]+)</loc>", b.decode("utf-8", "ignore")):
            if KEY_RE.search(loc) and not NOISE_RE.search(loc):
                m = re.search(r"vietstock\.vn/(\d{4})/(\d{2})/", loc)
                cand.append({"source": "vietstock", "url": loc, "slug_ts": f"{m.group(1)}-{m.group(2)}" if m else ""})
    df = pd.DataFrame(cand).drop_duplicates("url") if cand else pd.DataFrame(columns=["source", "url", "slug_ts"])
    df.to_csv(RAW / "candidates.csv", index=False)
    return df


# =============================================================================================== articles
def article_path(url: str) -> Path:
    host = "cafef" if "cafef.vn" in url else "vietstock" if "vietstock.vn" in url else "other"
    key = re.sub(r"[^A-Za-z0-9]+", "_", url.rsplit("/", 1)[1])[-120:]
    return RAW / "articles" / f"{host}_{key}.html"


def _strip_tags(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", html)
    html = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</div>", "\n", html)
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = (txt.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
           .replace("&lt;", "<").replace("&gt;", ">").replace("&ldquo;", '"').replace("&rdquo;", '"'))
    txt = re.sub(r"[ \t\r\f\v]+", " ", txt)
    return re.sub(r"\n\s*\n+", "\n", txt).strip()


def parse_article(html: str, url: str) -> dict:
    """Title / published datetime / sapo / body text from a cafef or vietstock article page."""
    title = ""
    m = re.search(r'property="og:title"\s+content="([^"]+)"', html) or re.search(r"<title>(.*?)</title>", html, re.S)
    if m:
        title = _strip_tags(m.group(1)).split(" | ")[0].strip()
    pub = ""
    for pat in (r'"datePublished"\s*:\s*"([^"]+)"', r'article:published_time"\s+content="([^"]+)"',
                r'itemprop="datePublished"\s+content="([^"]+)"'):
        m = re.search(pat, html)
        if m:
            pub = m.group(1)
            break
    if not pub and "cafef.vn" in url:
        ts = cafef_slug_datetime(url)
        pub = ts.isoformat() if ts else ""
    if not pub:
        m = re.search(r'class="date"[^>]*>\s*(\d{2}/\d{2}/\d{4} \d{2}:\d{2})', html)
        if m:
            pub = dt.datetime.strptime(m.group(1), "%d/%m/%Y %H:%M").isoformat()
    sapo = ""
    m = (re.search(r'(?is)<(h2|p|div)[^>]*class="[^"]*sapo[^"]*"[^>]*>(.*?)</\1>', html)
         or re.search(r'(?is)<p[^>]*class="[^"]*pHead[^"]*"[^>]*>(.*?)</p>', html)
         or re.search(r'property="og:description"\s+content="([^"]+)"', html))
    if m:
        sapo = _strip_tags(m.group(m.lastindex))
    body = ""
    for pat in (r'(?is)<div[^>]*class="[^"]*detail-content[^"]*"[^>]*>(.*?)<div[^>]*class="[^"]*(?:tinlienquan|bottom-detail|link-content-footer|VCSortableInPreviewMode|detail-bottom)',
                r'(?is)<div[^>]*id="vst_detail"[^>]*>(.*?)<div[^>]*class="[^"]*(?:pTail|tag|comment)',
                r'(?is)<div[^>]*class="[^"]*(?:detail-content|contentdetail|pBody|newscontent)[^"]*"[^>]*>(.*?)</article',
                r'(?is)itemprop="articleBody"[^>]*>(.*?)</div>'):
        m = re.search(pat, html)
        if m:
            body = _strip_tags(m.group(1))
            if len(body) > 200:
                break
    if not body:
        body = _strip_tags(html)[:20000]
    return {"url": url, "title": title, "published": pub, "sapo": sapo, "body": body}


def fetch_articles(http: Http, cands: pd.DataFrame, *, max_seconds: float | None = None,
                   out: Path | None = None) -> pd.DataFrame:
    (RAW / "articles").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rows = []
    for _, c in cands.iterrows():
        p = article_path(c["url"])
        if not p.exists():
            if max_seconds and time.time() - t0 > max_seconds:
                break
            _cached(http, c["url"], p, ok_empty=True)
        if p.exists() and p.stat().st_size > 0:
            d = parse_article(p.read_text("utf-8", "ignore"), c["url"])
            d["source"] = c["source"]
            rows.append(d)
    df = pd.DataFrame(rows)
    df.to_parquet(out or RAW / "articles.parquet", index=False)
    return df


def parse_cached_articles(cands: pd.DataFrame) -> pd.DataFrame:
    """Parse whatever article HTML is already cached (no network) -> same frame as fetch_articles."""
    rows = []
    for _, c in cands.iterrows():
        p = article_path(c["url"])
        if p.exists() and p.stat().st_size > 0:
            d = parse_article(p.read_text("utf-8", "ignore"), c["url"])
            d["source"] = c["source"]
            rows.append(d)
    return pd.DataFrame(rows)


# =============================================================================================== ticker + verb parser
def strip_accents(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


NOT_TICKERS = {"ETF", "FTSE", "MSCI", "USD", "CEO", "GDP", "IPO", "ATC", "ATO", "HSX", "HNX", "NAV", "AUM",
               "CPI", "PMI", "ROE", "ROA", "EPS", "FED", "ECB", "WTO", "IMF", "ADB", "EVN", "PVN", "HCM", "VIP",
               "TOP", "MAX", "MIN", "GTG", "KLG", "BCTC", "CTCK", "UBCK", "HOSE", "USA", "OTC", "CHN", "HKD",
               "TTM", "P/E", "GTD", "MID", "FOL", "PCF", "BBG", "MVIS", "ADR", "FDI", "CAD", "GBP", "EUR", "JPY",
               "MXN", "TWD", "KRW", "SGD", "THB", "IDR", "PHP", "MYR", "AUD", "CNY", "NAV", "COVID", "ROS"} - {"ROS"}
# brokers/houses whose names are also tickers: strip when used as a source, keep when used as a stock
BROKER_RE = re.compile(
    r"\b(?:theo|của|từ|nguồn|ctck|chứng khoán|công ty chứng khoán)\s+(?:SSI|BSC|BVS|BVSC|HSC|VCI|VND|VNDS|VNDIRECT|"
    r"VNDirect|MBS|KBSV|MAS|VDSC|FPTS|ACBS|VCSC|HCM|BSI|CTS|AGR|SHS|VIX|TVS|ORS|Yuanta|Mirae Asset|KIS|KBS)"
    r"(?:\s+(?:Research|Securities|Sercurities|Chứng khoán))?\b"
    r"|\b(?:SSI|BSC|BVS|BVSC|HSC|VCI|VND|VNDS|MBS|KBSV|MAS|VDSC|FPTS|ACBS|VCSC|HCM|BSI|CTS|AGR|SHS|VIX|TVS|ORS|KBS)"
    r"\s*(?:Research|Securities|Sercurities|Chứng khoán|dự báo|dự đoán|ước tính|nhận định|cho rằng|kỳ vọng|"
    r"dự phóng|đánh giá|tính toán|ước lượng|:)", re.I)
# "VNM ETF" / "quỹ VNM" is the VanEck fund, not Vinamilk
VNM_ETF_RE = re.compile(r"\b(?:VNM\s*ETF|quỹ VNM|VanEck Vectors Vietnam ETF|VanEck Vietnam ETF|ETF VNM|Van Eck VNM|"
                        r"VNM \(VanEck\)|VNM\s*\(V\.N\.M\)|V\.N\.M ETF|V\.N\.M)\b", re.I)

# OBJECT verbs: the ticker follows the verb ("thêm POW", "loại HNG"). SUBJECT verbs: the ticker precedes it
# ("ROS bị loại", "GEX lọt rổ", "PDR rời FTSE", "HNG vào rổ").
OBJ_ADD_RE = re.compile(r"(thêm mới|thêm vào|thêm|mua mới|bổ sung|đưa vào|gọi tên|được thêm|thêm bớt|"
                        r"cổ phiếu mới|thành viên mới|chào đón|đón|kết nạp)", re.I)
OBJ_DROP_RE = re.compile(r"(loại bỏ|loại khỏi|loại ra|loại|bán hết|bán toàn bộ|đưa ra khỏi|xoá|xóa|bỏ|chia tay)", re.I)
SUBJ_ADD_RE = re.compile(r"(góp mặt|lọt (?:vào )?(?:rổ|danh mục)|lọt|vào rổ|vào danh mục|xuất hiện trong|trở lại|"
                         r"quay lại|quay vào|quay trở lại|có tên|được chọn|được đưa vào|được bổ sung|được gọi tên|"
                         r"gia nhập|vào\s+(?:FTSE|VANECK|MSCI|ETF|quỹ|chỉ số|hai quỹ|cả hai)|lên rổ|nhập rổ)", re.I)
SUBJ_DROP_RE = re.compile(r"(bị loại|ra khỏi|rời khỏi|rời|mất suất|thoát|không còn|rớt khỏi|rơi khỏi|"
                          r"bị đưa ra|ra rổ|khỏi rổ|khỏi danh mục|bị gạch tên|out)", re.I)
ADD_RE = re.compile(OBJ_ADD_RE.pattern[:-1] + "|" + SUBJ_ADD_RE.pattern[1:], re.I)
DROP_RE = re.compile(OBJ_DROP_RE.pattern[:-1] + "|" + SUBJ_DROP_RE.pattern[1:], re.I)
SWAP_RE = re.compile(r"\b([A-Z][A-Z0-9]{2})\b[^.;]{0,40}?\b(thế chân|thay thế|thay cho|thay chỗ)\b[^.;]{0,40}?\b([A-Z][A-Z0-9]{2})\b")
NOCHANGE_RE = re.compile(r"(không (?:có )?(?:sự )?thay đổi|không thêm(?: mới)?(?: hay| và| cũng không| hoặc)? loại|"
                         r"không thêm mới hay loại|không thêm, không loại|giữ nguyên|không loại(?: bỏ)? (?:cổ phiếu|mã) nào|"
                         r"không thêm(?: mới)? (?:cổ phiếu|mã) nào|không có cổ phiếu (?:nào )?(?:mới|bị loại)|không thêm bớt|"
                         r"không thay đổi thành phần|không thêm bất kỳ|không loại bất kỳ|không có sự thêm|không có tên|"
                         r"không có (?:cổ phiếu|mã) nào|không thêm(?:,| và| hay)? (?:cũng )?không loại|không (?:có )?biến động)", re.I)
FORECAST_RE = re.compile(r"(dự báo|dự đoán|dự kiến|dự phóng|có thể|khả năng|kỳ vọng|ước tính|nhiều khả năng|liệu|"
                         r"sẽ (?:thêm|loại|gọi tên|mua|bán|cơ cấu|đảo)|\?|ứng viên|tiềm năng|có cửa|có hy vọng|"
                         r"kịch bản|nhận định|góc nhìn|đoán)", re.I)

TICKER_RE = re.compile(r"(?<![A-Z0-9])([A-Z][A-Z0-9]{2})(?![A-Z0-9])")


def map_symbol(s: str) -> str:
    """'VIC VN' / 'VIC VN Equity' / 'vic' -> 'VIC'."""
    return re.sub(r"\s+(VN|VM|VH|VNE|VU)(\s+EQUITY)?$", "", s.strip().upper()).strip()


def load_universe(meta: Path = META) -> set[str]:
    """Known VN tickers: latest listing (STOCK) + stock_vn store directories (incl. delisted) + manual extras."""
    syms: set[str] = set()
    lst = sorted(meta.glob("listing_*.csv"))
    if lst:
        df = pd.read_csv(lst[-1])
        syms |= set(df.loc[df["type"].eq("STOCK"), "symbol"].astype(str))
    store = meta.parent
    syms |= {p.name for p in store.iterdir() if p.is_dir() and re.fullmatch(r"[A-Z0-9]{3}", p.name)}
    syms |= {"FLC", "ROS", "HAI", "AMD", "ART", "KLF", "HVG", "OGC", "PVF", "GTN", "TTF", "HNG", "HQC", "DRH", "VNE",
             "SBT", "BHN", "HBC", "NVL", "PDR", "DXG", "ITA", "KBC", "VCG", "GEX", "TCH", "HHS", "PVD", "PVS", "PLX",
             "VRE", "VHM", "VJC", "HDB", "TCB", "EIB", "MSN", "VPI", "SHB", "POW", "BSR", "OIL", "VEA", "ACV", "VGI",
             "VTP", "MCH", "VNZ", "CEO", "HUT", "IDC", "MBS", "VND", "SSI", "VIX", "SHS", "PVI", "TIG", "NTP", "DTK",
             "VCS", "PLC", "PVB", "PVC", "TNG", "LAS", "DBC", "DGC", "DPM", "DCM", "HPG", "HSG", "NKG", "VIC", "VNM",
             "VCB", "BID", "CTG", "MBB", "STB", "ACB", "VPB", "TPB", "LPB", "OCB", "MSB", "VIB", "SSB", "EVF", "HCM",
             "VCI", "BVH", "BMI", "MIG", "PGI", "SAB", "MWG", "PNJ", "FPT", "REE", "GAS", "GMD", "HAG", "DIG", "NLG",
             "KDH", "HDG", "CII", "HT1", "BMP", "PPC", "NT2", "PC1", "DGW", "FRT", "VHC", "ANV", "PAN", "PET", "ASM",
             "IDI", "KSB", "NVT", "VOS", "HAH", "VSC", "VTO", "PVT", "GVR", "BCM", "SIP", "KDC", "SCR", "DLG", "LDG",
             "HDC", "DXS", "TLG", "VGC", "SZC", "EVG", "APG", "AGG", "IJC", "NBB", "TDC", "QCG", "DAG", "TSC", "HAR",
             "PVX", "PVL", "HNG", "VCF", "DHG", "TRA", "DMC", "IMP", "CTD", "HBC", "PHR", "DPR", "GEG", "BWE", "TDM",
             "VSH", "SJS", "SGT", "FIT", "VHG", "VOS", "HAP", "ATG", "HID", "KSA", "MSR"}
    return syms - {"ETF"}


def _prep(text: str) -> str:
    text = VNM_ETF_RE.sub(" VANECK-ETF ", text)
    text = BROKER_RE.sub(" ", text)
    text = re.sub(r"\b(FTSE|MSCI|MVIS|Fubon|VanEck|Van Eck|MarketVector|Market Vector)\s+Vietnam\s*(Index|All-Share|30)?",
                  r" \1-VIETNAM-INDEX ", text)
    text = re.sub(r"\bVN\s*(30|Diamond|Finlead|Index|100)\b", " VNX ", text, flags=re.I)
    text = re.sub(r"\b\d+[,.]?\d*\s*(tỷ|triệu|nghìn|ngàn)?\s*(VND|USD|đồng)\b", " ", text)  # money, not tickers
    return text


def tickers_in(text: str, universe: set[str]) -> list[str]:
    out = []
    for t in TICKER_RE.findall(text):
        if t in universe and t not in NOT_TICKERS and t not in out:
            out.append(t)
    return out


def extract_changes(text: str, universe: set[str]) -> list[tuple[str, str]]:
    """Extract (symbol, ADD|DROP) pairs from one Vietnamese sentence/headline.

    Rule: tickers *after* an add/drop verb (until the next verb) take that verb's action; a verb with no
    tickers after it takes the tickers immediately before it ("ROS bị loại", "GEX lọt rổ", "PDR rời FTSE").
    "X thế chân Y" -> ADD X, DROP Y. Returns [] when nothing is found or the sentence says "no change".
    """
    t = _prep(text)
    if NOCHANGE_RE.search(t) and not (ADD_RE.search(t) and DROP_RE.search(t) and len(tickers_in(t, universe)) >= 2):
        # "không thêm mới hay loại bớt cổ phiếu nào" -> no changes (but keep parsing if both verbs + tickers present)
        pass
    out: list[tuple[str, str]] = []
    for m in SWAP_RE.finditer(t):
        a, b = m.group(1), m.group(3)
        if a in universe and a not in NOT_TICKERS:
            out.append((a, "ADD"))
        if b in universe and b not in NOT_TICKERS:
            out.append((b, "DROP"))
    if out:
        return out
    # tokenise into (pos, kind, value) with kind V=verb ("ADD"/"DROP", subject/object flag) or T=ticker
    spans: list[tuple[int, int, str, bool]] = []
    for pat, act, subj in ((SUBJ_ADD_RE, "ADD", True), (SUBJ_DROP_RE, "DROP", True),
                           (OBJ_ADD_RE, "ADD", False), (OBJ_DROP_RE, "DROP", False)):
        for m in pat.finditer(t):
            spans.append((m.start(), m.end(), act, subj))
    # overlapping verb matches ("được thêm" vs "thêm vào", "bị loại" vs "loại"): subject-verbs win, then longest
    spans.sort(key=lambda e: (e[0], not e[3], -(e[1] - e[0])))
    kept: list[tuple[int, int, str, bool]] = []
    for e in spans:
        if any(not (e[1] <= k[0] or e[0] >= k[1]) for k in kept):
            continue
        kept.append(e)
    events: list[tuple[int, str, str, bool]] = [(e[0], "V", e[2], e[3]) for e in kept]
    for m in TICKER_RE.finditer(t):
        s = m.group(1)
        if s in universe and s not in NOT_TICKERS:
            events.append((m.start(), "T", s, False))
    events.sort(key=lambda e: e[0])
    neg_spans = [(m.start(), m.end()) for m in re.finditer(r"không\s+(?:có\s+)?(?:sự\s+)?(?:bị\s+)?", t)]

    def negated(pos: int) -> bool:
        return any(s <= pos <= e + 1 for s, e in neg_spans)

    cur: str | None = None
    pending_before: list[str] = []
    assigned: set[str] = set()
    for i, (pos, kind, val, subj) in enumerate(events):
        if kind == "V":
            if negated(pos):
                cur = None
                pending_before = []
                continue
            has_after = i + 1 < len(events) and events[i + 1][1] == "T"
            use_before = pending_before and (subj or not has_after)
            if use_before:
                for s in pending_before:
                    if s not in assigned:
                        out.append((s, val))
                        assigned.add(s)
                cur = None if subj else val
            elif subj:
                # subject-verb with no ticker before it ("...thêm vào rổ", "lọt rổ") only carries forward when the
                # clause is verb-first (no ticker assigned yet), e.g. "Lọt rổ FTSE: GEX"
                cur = val if (has_after and not assigned) else None
            else:
                cur = val
            pending_before = []
        else:
            if cur:
                if val not in assigned:
                    out.append((val, cur))
                    assigned.add(val)
            else:
                pending_before.append(val)
    return out


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?;])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


IDX_PATTERNS = [
    ("FTSE_VIETNAM_30", re.compile(r"(fubon|vietnam 30|vn30 ftse|ftse vietnam 30)", re.I)),
    ("FTSE_VIETNAM_ALLSHARE", re.compile(r"(all[- ]?share)", re.I)),
    ("FTSE_VIETNAM", re.compile(r"(ftse)", re.I)),
    ("MV_VIETNAM", re.compile(r"(VANECK-ETF|vnm etf|mvis|marketvector|market vector|vaneck|van eck|quỹ vnm|v\.n\.m)", re.I)),
    ("MSCI_FRONTIER_SMALL", re.compile(r"msci[^.]{0,60}small ?cap|small ?cap[^.]{0,40}msci", re.I)),
    ("MSCI_FRONTIER", re.compile(r"(msci)", re.I)),
]


def classify_indices(text: str) -> list[str]:
    t = VNM_ETF_RE.sub(" VANECK-ETF ", text)
    found = [name for name, pat in IDX_PATTERNS if pat.search(t)]
    if "FTSE_VIETNAM_30" in found and "FTSE_VIETNAM" in found and not re.search(r"ftse[- ]?(vietnam)?\s*(index|etf|swap)|xtrackers|db x", t, re.I):
        found.remove("FTSE_VIETNAM")
    return found


TRADE_NOISE_RE = re.compile(r"(tỷ trọng|mua vào|bán ra|mua ròng|bán ròng|triệu (?:cổ phiếu|cp)|triệu USD|nghìn cổ phiếu|"
                            r"gia tăng|giảm bớt|mua thêm|bán bớt|mua mạnh|bán mạnh|khối lượng|giá trị)", re.I)
HYPO_RE = re.compile(r"(dự báo|dự đoán|có thể|kỳ vọng|trước đó|dự kiến|khả năng|nếu|ước tính|liệu|kịch bản|"
                     r"nhận định|dự phóng|đoán|ứng viên|tiềm năng|từng|trước đây|kỳ trước|đợt trước|quý trước|lần trước)", re.I)


def extract_article(art: dict, universe: set[str], *, hypothetical_ok: bool = False,
                    body_always: bool = False) -> list[dict]:
    """Per-index change list from one article: headline first, then sapo, then body sentences.

    ``hypothetical_ok=False`` (result articles) skips clauses with forecast/recap wording ("dự báo cho rằng VHC
    có thể lọt rổ", "kỳ trước loại X"). Returns rows {index, symbol, action, evidence('title'|'sapo'|'body'), text}."""
    rows: list[dict] = []
    title = art.get("title") or ""
    sapo = art.get("sapo") or ""
    body = art.get("body") or ""
    global_idx = classify_indices(title + " " + sapo) or classify_indices(body[:1500])
    for evid, chunk in (("title", title), ("sapo", sapo)):
        if not chunk:
            continue
        idx_here = classify_indices(chunk) or global_idx
        # split multi-index headlines: "GEX vào FTSE ETF, SHB vào VNM ETF" -> one clause per index. Split on ; :
        # always, on "," only when the clause after the comma names an index/fund itself (so "thêm ROS, HBC, DXG và
        # loại 5 cổ phiếu" stays one clause); a clause without a verb is merged into the previous one.
        segs: list[str] = []
        for part in re.split(r"\s*[;:]\s+|\s+[-–]\s+", chunk):
            pieces = [x for x in re.split(r",\s*", part) if x.strip()]
            cur = ""
            for pc in pieces:
                if cur and classify_indices(pc):
                    segs.append(cur)
                    cur = pc
                else:
                    cur = (cur + ", " + pc) if cur else pc
            if cur:
                segs.append(cur)
        merged: list[str] = []
        for sg in segs:
            pg = _prep(sg)
            if merged and not (ADD_RE.search(pg) or DROP_RE.search(pg) or SWAP_RE.search(pg)):
                merged[-1] = merged[-1] + ", " + sg
            else:
                merged.append(sg)
        cur_i = idx_here
        for seg in merged:
            si = classify_indices(seg) or cur_i
            cur_i = si
            if not hypothetical_ok and HYPO_RE.search(seg) and not re.search(r"chính thức|không ngoài dự báo|đúng (?:như )?dự báo", seg, re.I):
                continue
            for sym, act in extract_changes(seg, universe):
                for ix in _pick_indices(si):
                    rows.append({"index": ix, "symbol": sym, "action": act, "evidence": evid, "text": seg[:200]})
        if rows and evid == "title":
            break
    if body and (not rows or body_always):
        cur_idx = global_idx
        for s in sentences(body)[:80]:
            si = classify_indices(s)
            if si:
                cur_idx = si
            if not cur_idx:
                continue
            if not re.search(r"(rổ|danh mục|review|cơ cấu|đảo|thêm|loại|ETF|index|chỉ số)", s, re.I):
                continue
            if not hypothetical_ok and HYPO_RE.search(s) and not re.search(r"chính thức|không ngoài dự báo|đúng (?:như )?dự báo", s, re.I):
                continue
            if TRADE_NOISE_RE.search(s):
                continue  # weight / trading-volume estimates, not membership
            for sym, act in extract_changes(s, universe):
                for ix in _pick_indices(cur_idx):
                    rows.append({"index": ix, "symbol": sym, "action": act, "evidence": "body" if si else "body-carry",
                                 "text": s[:200]})
    return rows


def _pick_indices(found: list[str]) -> list[str]:
    """Most specific index per family."""
    out = []
    if "FTSE_VIETNAM_30" in found:
        out.append("FTSE_VIETNAM_30")
    if "FTSE_VIETNAM_ALLSHARE" in found:
        out.append("FTSE_VIETNAM_ALLSHARE")
    if "FTSE_VIETNAM" in found and "FTSE_VIETNAM_30" not in found and "FTSE_VIETNAM_ALLSHARE" not in found:
        out.append("FTSE_VIETNAM")
    if "MV_VIETNAM" in found:
        out.append("MV_VIETNAM")
    if "MSCI_FRONTIER_SMALL" in found:
        out.append("MSCI_FRONTIER_SMALL")
    elif "MSCI_FRONTIER" in found:
        out.append("MSCI_FRONTIER")
    return out


def is_forecast(title: str, published: dt.datetime | dt.date | None, announce_vn: dt.date | None,
                *, announce_hour: int = 16) -> bool:
    """Broker preview (dự báo) vs official result.

    The publication timestamp decides when known: before the VN-public announcement (FTSE: Friday >= 16:00 VN,
    MV: Saturday, MSCI: A+1 morning) -> forecast; on/after -> result (even if the headline says "không ngoài dự báo").
    Without dates fall back to headline wording."""
    if published and announce_vn:
        pd_ = published.date() if isinstance(published, dt.datetime) else published
        if pd_ < announce_vn:
            return True
        if pd_ == announce_vn and isinstance(published, dt.datetime) and announce_hour and published.hour < announce_hour \
                and announce_vn.weekday() == 4:
            return True  # Friday morning article before the FTSE evening notice
        return False
    return bool(FORECAST_RE.search(title)) and not re.search(r"chính thức|kết quả|công bố", title, re.I)


def says_no_change(text: str) -> bool:
    return bool(NOCHANGE_RE.search(text))


# =============================================================================================== official notices
def parse_ftse_notice_text(txt: str) -> dict:
    out = {
        "title": (m := re.search(r"FTSE Vietnam Index Series\s*\n\s*(.*?)\n", txt)) and m.group(1).strip(),
        "is_vietnam": "FTSE Vietnam Index Series" in txt,
        "date": None, "applied_after_close": None, "effective": None, "attachment": None,
    }
    m = re.search(r"\n\s*(\d{1,2} [A-Z][a-z]+ \d{4})\s*\n", txt)
    if m:
        out["date"] = _parse_en_date(m.group(1))
    m = re.search(r"close of business on \w+,?\s*(\d{1,2} [A-Z][a-z]+ \d{4})", txt)
    if m:
        out["applied_after_close"] = _parse_en_date(m.group(1))
    m = re.search(r"effective (?:on|from) \w+,?\s*(\d{1,2} [A-Z][a-z]+ \d{4})", txt)
    if m:
        out["effective"] = _parse_en_date(m.group(1))
    m = re.search(r"(Vietnam_Index_Review_\w+\.xlsx)", txt)
    if m:
        out["attachment"] = m.group(1)
    return out


def _parse_en_date(s: str) -> dt.date | None:
    for fmt in ("%d %B %Y", "%d %b %Y", "%B %d, %Y"):
        try:
            return dt.datetime.strptime(s.strip(), fmt).date()
        except ValueError:
            continue
    return None


def ftse_notice(http: Http, notice_id: int) -> dict | None:
    """Fetch (cached) one FTSE notice by id -> parsed dict (or None if the id is not a PDF)."""
    p = RAW / "ftse" / f"notice_{notice_id}.pdf"
    p.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://research.ftserussell.com/products/index-notices/home/getnotice/?id={notice_id}"
    if not p.exists():
        try:
            r = http.get(url, allow_redirects=False)
        except requests.RequestException as e:  # noqa: BLE001
            log.warning("ftse notice %s: %s", notice_id, e)
            return None
        if r.status_code != 200 or not r.content.startswith(b"%PDF"):
            p.write_bytes(b"")
        else:
            p.write_bytes(r.content)
    if p.stat().st_size == 0:
        return None
    txt_p = p.with_suffix(".txt")
    if not txt_p.exists():
        txt_p.write_text(pdftotext(p))
    d = parse_ftse_notice_text(txt_p.read_text())
    d["id"] = notice_id
    d["url"] = url
    return d


def ftse_find_vietnam_notice(http: Http, target: dt.date, *, budget: int = 80) -> dict | None:
    """Locate the 'FTSE Vietnam Index Series' review notice dated ``target`` by searching sequential ids.

    Ids are global & monotone in date (~14 per business day). Start from a linear estimate between anchors,
    step by the date gap, then scan the ids of the target day. Cached ids cost nothing on re-run."""
    anchors = dict(FTSE_NOTICE_ANCHORS)
    idx_p = RAW / "ftse" / "index.json"
    idx = json.loads(idx_p.read_text()) if idx_p.exists() else {}
    for k, v in idx.items():
        if v.get("date"):
            anchors[int(k)] = dt.date.fromisoformat(v["date"])
        if v.get("is_vietnam") and v.get("date") == target.isoformat():
            return v
    ks = sorted(anchors)

    def estimate(d: dt.date) -> int:
        lo = [k for k in ks if anchors[k] <= d]
        hi = [k for k in ks if anchors[k] >= d]
        if lo and hi and lo[-1] != hi[0]:
            a, b = lo[-1], hi[0]
            f = (d - anchors[a]).days / max((anchors[b] - anchors[a]).days, 1)
            return int(a + f * (b - a))
        k = lo[-1] if lo else hi[0]
        return int(k + (d - anchors[k]).days * 3526 / 365)

    def remember(d: dict) -> None:
        idx[str(d["id"])] = {"id": d["id"], "date": d["date"].isoformat() if d["date"] else None,
                             "is_vietnam": d["is_vietnam"], "title": d.get("title"),
                             "applied_after_close": d["applied_after_close"].isoformat() if d["applied_after_close"] else None,
                             "effective": d["effective"].isoformat() if d["effective"] else None,
                             "attachment": d.get("attachment"), "url": d["url"]}
        idx_p.write_text(json.dumps(idx, indent=1, sort_keys=True))
        if d["date"]:
            anchors[d["id"]] = d["date"]

    cur = estimate(target)
    used = 0
    seen: set[int] = set()
    none_run = 0
    # phase 1: land on the target date (ids without a PDF are skipped with growing strides: id ranges have gaps)
    while used < budget:
        if cur in seen:
            cur += 1
            continue
        seen.add(cur)
        d = ftse_notice(http, cur)
        used += 1
        if d is None or not d["date"]:
            none_run += 1
            cur += min(5 ** none_run, 400)
            continue
        none_run = 0
        remember(d)
        if d["is_vietnam"] and d["date"] == target:
            return idx[str(cur)]
        gap = (target - d["date"]).days
        if gap == 0:
            break
        cur += max(1, int(gap * 3526 / 365 * 0.9)) if gap > 0 else min(-1, int(gap * 3526 / 365 * 0.9))
    # phase 2: scan the target day's block both ways
    for direction in (1, -1):
        k = cur
        misses = 0
        while used < budget and misses < 8:
            k += direction
            if k in seen:
                continue
            seen.add(k)
            d = ftse_notice(http, k)
            used += 1
            if d is None or not d["date"]:
                misses += 1
                continue
            remember(d)
            if d["date"] != target:
                if (d["date"] > target and direction == 1) or (d["date"] < target and direction == -1):
                    break
                continue
            misses = 0
            if d["is_vietnam"]:
                return idx[str(k)]
    return None


def msci_pr(http: Http, year: int, month: int) -> dict | None:
    """Official MSCI quarterly index review press release -> announce date, effective close, Frontier paragraph."""
    mon_yy = f"{dt.date(year, month, 1):%b}{year % 100:02d}"
    b = None
    for kind in ("QIRPR", "SAIRPR"):   # quarterly vs semi-annual (May-2018 is filed as SAIRPR)
        url = f"https://app2.msci.com/eqb/pressreleases/archive/MSCI_{mon_yy}_{kind}.pdf"
        p = RAW / "msci" / f"MSCI_{mon_yy}_{kind}.pdf"
        b = _cached(http, url, p, binary=True)
        if b and b.startswith(b"%PDF"):
            break
    if not b or not b.startswith(b"%PDF"):
        return None
    txt_p = p.with_suffix(".txt")
    if not txt_p.exists():
        txt_p.write_text(pdftotext(p))
    txt = txt_p.read_text()
    return parse_msci_pr_text(txt, url)


def parse_msci_pr_text(txt: str, url: str = "") -> dict:
    flat = re.sub(r"\s+", " ", txt)
    ann = None
    m = re.search(r"(?:London|New York|Geneva)\s*[–-]\s*([A-Z][a-z]+ \d{1,2}, \d{4})", flat)
    if m:
        ann = _parse_en_date(m.group(1))
    eff = None
    m = re.search(r"as of the close of ([A-Z][a-z]+ \d{1,2}, \d{4})", flat)
    if m:
        eff = _parse_en_date(m.group(1))
    fm = re.search(r"MSCI Frontier Markets Indexes?:(.*?)(?:MSCI (?:Global|GIMI|US|China|Pan)|-Ends-|$)", flat)
    para = fm.group(1).strip() if fm else ""
    counts = re.search(r"(\w+) additions? to,? and (\w+) deletions? from,? the MSCI Frontier Markets\b", para)
    vn_names = [n.strip() for n in re.findall(r"((?:[A-Z][A-Za-z.&'’-]*\s){0,7}[A-Z][A-Za-z.&'’-]*) \(Vietnam\)", para)]
    return {"url": url, "announce": ann, "effective_close": eff, "frontier_paragraph": para,
            "fm_adds": _word_num(counts.group(1)) if counts else None,
            "fm_dels": _word_num(counts.group(2)) if counts else None,
            "vietnam_top3_adds": vn_names}


MSCI_NAME_TO_SYMBOL = {
    "petrovietnam power": "POW", "ho chi minh city dev bk": "HDB", "ho chi minh city development": "HDB",
    "vietnam rubber group": "GVR", "thaiholdings": "THD", "vietinbank": "CTG", "phat dat real estate": "PDR",
    "duc giang chemical": "DGC", "vndirect securities": "VND", "southeast asia comm": "SSB", "southeast asia commercial joint stock bank": "SSB", "southeast asia commercial": "SSB", "vietnam export import": "EIB",
    "vietnam prosperity": "VPB", "vietnam prosperity joint stock commercial bank": "VPB", "fpt securities": "FTS",
    "nam a commercial": "NAB", "dabaco": "DBC", "tien phong commercial": "TPB", "fpt corp": "FPT",
    "vietnam airlines": "HVN", "masan consumer": "MCH", "gelex electricity": "GEE", "vpbank securities": "VPX",
    "binh son refining": "BSR", "asia commercial joint stock bank": "ACB", "vinhomes": "VHM", "vincom retail": "VRE",
    "vingroup": "VIC", "vietnam dairy": "VNM", "hoa phat": "HPG", "masan group": "MSN", "saigon beer": "SAB",
    "petrovietnam gas": "GAS", "vietjet": "VJC", "novaland": "NVL", "techcombank": "TCB", "mobile world": "MWG",
    "bank for investment": "BID", "bank for foreign trade": "VCB", "military commercial": "MBB", "sacombank": "STB",
    "saigon thuong tin": "STB", "vietnam national petroleum": "PLX", "bao viet": "BVH", "becamex": "BCM",
    "ssi securities": "SSI", "saigon securities": "SSI", "kinh bac": "KBC", "vietnam maritime": "MSB",
    "lien viet post": "LPB", "orient commercial": "OCB", "vietnam international": "VIB", "dat xanh": "DXG",
    "hoang huy": "TCH", "gelex group": "GEX", "petrovietnam drilling": "PVD", "petrovietnam technical": "PVS",
    "petrovietnam fertilizer": "DPM", "ca mau": "DCM", "de heus": "", "vietnam electrical equipment": "GEX",
    "vietnam prosperity bank": "VPB", "sea bank": "SSB", "seabank": "SSB", "eximbank": "EIB", "hdbank": "HDB",
}


def msci_name_to_symbol(name: str) -> str:
    n = re.sub(r"\s+", " ", name.lower().replace("joint stock", "").replace("jsc", "").replace("company", "")
               .replace("corporation", "").replace("corp", "").replace("commercial bank", "commercial")).strip()
    for k, v in sorted(MSCI_NAME_TO_SYMBOL.items(), key=lambda kv: -len(kv[0])):
        if k in n or k in name.lower():
            return v
    return ""


_NUMS = {"no": 0, "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
         "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20}


def _word_num(w: str) -> int | None:
    w = w.lower()
    if w.isdigit():
        return int(w)
    return _NUMS.get(w)


# =============================================================================================== assemble
def _period_for(idx: str, pub: dt.date, cal: pd.DataFrame) -> tuple[str | None, dict | None]:
    """Attach an article to the review period whose announce window contains its publication date."""
    sub = cal[cal["index"] == idx]
    best = None
    for _, r in sub.iterrows():
        ann = r["announce_date"]
        lo = ann - dt.timedelta(days=35)   # forecasts up to 5 weeks before announcement
        hi = r["effective_date"] + dt.timedelta(days=3)
        if lo <= pub <= hi:
            # prefer the period whose announce is closest on/after pub, else nearest
            d = abs((pub - ann).days)
            if best is None or d < best[0]:
                best = (d, r)
    return (best[1]["review_period"], best[1].to_dict()) if best else (None, None)


def _d(x) -> dt.date | None:
    if x is None or (isinstance(x, float) and pd.isna(x)) or x == "":
        return None
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, dt.date):
        return x
    try:
        return pd.Timestamp(x).date()
    except (ValueError, TypeError):
        return None


def assemble(arts: pd.DataFrame, cal: pd.DataFrame, universe: set[str], *, overrides: dict | None = None,
             ftse_index: dict | None = None, msci: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Article-level extraction -> (events, reviews, article_log)."""
    overrides = overrides or {}
    cal = cal.copy()
    for c in ("announce_date", "effective_date", "rebalance_session", "cutoff_date"):
        cal[c] = cal[c].map(_d)
    cal["announce_vn"] = cal.apply(lambda r: r["announce_date_vn"] if isinstance(r.get("announce_date_vn"), dt.date)
                                   else r["announce_date"], axis=1)
    # MSCI official announce dates override the rule guess
    if msci:
        for per, d in msci.items():
            if d and d.get("announce"):
                m = (cal["index"] == "MSCI_FRONTIER") & (cal["review_period"] == per)
                cal.loc[m, "announce_date"] = d["announce"]
                cal.loc[m, "announce_vn"] = d["announce"] + dt.timedelta(days=1)
                if d.get("effective_close"):
                    cal.loc[m, "rebalance_session"] = d["effective_close"]
                    cal.loc[m, "effective_date"] = next_business_day(d["effective_close"])
    # MSCI small cap rows mirror MSCI_FRONTIER dates
    small = cal[cal["index"] == "MSCI_FRONTIER"].copy()
    small["index"] = "MSCI_FRONTIER_SMALL"
    cal = pd.concat([cal, small], ignore_index=True)

    logs: list[dict] = []
    votes: dict[tuple, list[dict]] = {}   # (index, period, symbol, action) -> [article rows]
    nochange: dict[tuple, list[dict]] = {}
    forecasts: dict[tuple, list[dict]] = {}
    for _, a in arts.iterrows():
        pub = _d(a.get("published"))
        if not pub:
            continue
        title = a.get("title") or ""
        text_head = title + " " + (a.get("sapo") or "")
        idxs = _pick_indices(classify_indices(text_head)) or _pick_indices(classify_indices((a.get("body") or "")[:1500]))
        if not idxs:
            continue
        rows = extract_article(a.to_dict(), universe, body_always=True)
        art_idx_rows: dict[str, list] = {}
        for r in rows:
            art_idx_rows.setdefault(r["index"], []).append(r)
        for ix in set(idxs) | set(art_idx_rows):
            per, prow = _period_for(ix, pub, cal)
            if not per:
                continue
            fc = is_forecast(title, pub, prow["announce_vn"])
            key = (ix, per)
            entry = {"url": a["url"], "title": title, "published": pub.isoformat(), "source": a.get("source"),
                     "forecast": fc, "n_changes": len(art_idx_rows.get(ix, [])),
                     "no_change": says_no_change(text_head) or (not art_idx_rows.get(ix) and says_no_change((a.get("body") or "")[:1500]))}
            logs.append({"index": ix, "review_period": per, **entry})
            if fc:
                forecasts.setdefault(key, []).append(entry)
                continue
            if (pub - prow["announce_vn"]).days > 5:
                # rebalance-week coverage ("ETF sẽ mua bán ra sao", market wraps) is not announcement evidence
                logs[-1]["late"] = True
                continue
            if entry["no_change"] and not art_idx_rows.get(ix):
                nochange.setdefault(key, []).append(entry)
            for r in art_idx_rows.get(ix, []):
                if r["evidence"].startswith("body") and (pub - prow["announce_vn"]).days > 1:
                    continue  # body text of later articles mixes in trading estimates / other indices
                if r["evidence"] == "body-carry" and not art_idx_rows.get(ix) == rows:
                    pass
                votes.setdefault((ix, per, r["symbol"], r["action"]), []).append({**entry, "evidence": r["evidence"], "text": r["text"]})

    late_logs: dict[tuple, list[dict]] = {}
    for lg in logs:
        if not lg["forecast"]:
            late_logs.setdefault((lg["index"], lg["review_period"]), []).append(lg)
    # ---- overrides: {"INDEX|PERIOD": {"add": [...], "drop": [...], "no_change": true, "note": "...", "url": "...", "url2": "..."}}
    ev_rows: list[dict] = []
    rv_rows: list[dict] = []
    for _, c in cal.iterrows():
        ix, per = c["index"], c["review_period"]
        key = f"{ix}|{per}"
        ov = overrides.get(key, {})
        if ov.get("skip"):
            continue
        # collect candidate changes for this (index, period)
        cands = {(s, act): v for (i2, p2, s, act), v in votes.items() if i2 == ix and p2 == per}
        # resolve symbol conflicts (same symbol both ADD and DROP): keep the better-evidenced one
        by_sym: dict[str, dict] = {}
        for (s, act), v in cands.items():
            score = sum(3 if x["evidence"] == "title" else 2 if x["evidence"] in ("sapo", "body") else 1 for x in v)
            if s not in by_sym or score > by_sym[s]["score"]:
                by_sym[s] = {"action": act, "score": score, "votes": v}
        changes: dict[str, dict] = {}
        if "add" in ov or "drop" in ov:
            for s in ov.get("add", []):
                changes[s] = {"action": "ADD", "score": 99, "votes": by_sym.get(s, {}).get("votes", [])}
            for s in ov.get("drop", []):
                changes[s] = {"action": "DROP", "score": 99, "votes": by_sym.get(s, {}).get("votes", [])}
        elif ix == "MSCI_FRONTIER_SMALL":
            pass  # small-cap slice: keep only curated (override) rows, auto-extraction mixes it with the standard index
        elif not ov.get("no_change"):
            for s, d in by_sym.items():
                # headline/sapo evidence, or body evidence from >= 2 different articles; single body mention only
                # when the override says accept_body
                n_art = len({v["url"] for v in d["votes"]})
                strong = any(v["evidence"] in ("title", "sapo", "body") for v in d["votes"])  # body = sentence names the index
                if strong or n_art >= 2 or ov.get("accept_body"):
                    changes[s] = d
        nc = ov.get("no_change", False) or (not changes and bool(nochange.get((ix, per))))
        srcs: list[str] = []
        for d in changes.values():
            for v in d["votes"]:
                if v["url"] not in srcs:
                    srcs.append(v["url"])
        for v in nochange.get((ix, per), []):
            if v["url"] not in srcs:
                srcs.append(v["url"])
        if not srcs:
            # curated period whose result articles were outside the vote window (e.g. Fubon post-rebalance mirrors),
            # or a sub-index (All-Share / FM Small Cap) named only inside the parent index's result article
            fam = {"FTSE_VIETNAM_ALLSHARE": "FTSE_VIETNAM", "FTSE_VIETNAM_30": "FTSE_VIETNAM",
                   "MSCI_FRONTIER_SMALL": "MSCI_FRONTIER"}.get(ix)
            pool = late_logs.get((ix, per), []) or (late_logs.get((fam, per), []) if fam else [])
            srcs = [lg["url"] for lg in sorted(pool, key=lambda lg: (bool(FORECAST_RE.search(lg["title"] or "")),
                                                                  abs((dt.date.fromisoformat(lg["published"]) - c["announce_vn"]).days), lg["published"]))]
        if ov.get("url"):
            srcs = [ov["url"]] + [u for u in srcs if u != ov["url"]]
        if ov.get("url2"):
            srcs = [srcs[0]] + [ov["url2"]] + [u for u in srcs[1:] if u != ov["url2"]] if srcs else [ov["url2"]]
        official = ""
        if ix in FTSE_INDICES and ftse_index:
            for v in ftse_index.values():
                if v.get("is_vietnam") and v.get("date") and v["date"][:7] == per:
                    official = v["url"]
        if ix.startswith("MSCI") and msci and msci.get(per):
            official = msci[per]["url"]
        # announce date: article date of the earliest non-forecast mirror on/after announcement; else rule
        mirror_dates = sorted({v["published"] for d in changes.values() for v in d["votes"]}
                              | {v["published"] for v in nochange.get((ix, per), [])})
        ann_rule = c["announce_vn"]
        ann_src = "rule"
        ann = ann_rule
        if ov.get("announce_date"):
            ann = dt.date.fromisoformat(ov["announce_date"])
            ann_src = ov.get("announce_date_source", "override(rule; mirror off-calendar)")
        elif official and ix in FTSE_INDICES:
            for v in ftse_index.values():
                if v["url"] == official:
                    ann = dt.date.fromisoformat(v["date"])
                    ann_src = "official_notice"
        elif official and ix.startswith("MSCI"):
            ann = msci[per]["announce"] + dt.timedelta(days=1)
            ann_src = "official_pr(+1d VN)"
        elif mirror_dates:
            first = dt.date.fromisoformat(mirror_dates[0])
            if abs((first - ann_rule).days) <= 3:
                ann = first
                ann_src = "article"
            else:
                ann_src = "rule(article %s off-calendar)" % mirror_dates[0]
        eff = c["effective_date"]
        reb = c["rebalance_session"]
        if official and ix in FTSE_INDICES:
            for v in ftse_index.values():
                if v["url"] == official and v.get("effective"):
                    eff = dt.date.fromisoformat(v["effective"])
                    reb = dt.date.fromisoformat(v["applied_after_close"]) if v.get("applied_after_close") else reb
        n_src = len(srcs) + (1 if official else 0)
        if ov.get("add") or ov.get("drop") or ov.get("no_change"):
            conf = ov.get("confidence", "two-mirrors" if n_src >= 2 else "one-mirror")
        elif official and (changes or nc):
            conf = "official-dates+mirror" if n_src >= 2 else "official-dates"
        elif n_src >= 2:
            conf = "two-mirrors"
        elif n_src == 1:
            conf = "one-mirror"
        else:
            conf = "no-source"
        n_add = sum(1 for d in changes.values() if d["action"] == "ADD")
        n_drop = sum(1 for d in changes.values() if d["action"] == "DROP")
        note = ov.get("note", "")
        if not changes and not nc and not srcs and not official:
            note = (note + "; " if note else "") + "GAP: no dated source found (rule dates only)"
        if ix == "MSCI_FRONTIER_SMALL" and not ov:
            continue
        rv_rows.append({
            "index": ix, "review_period": per, "cutoff_date": c["cutoff_date"], "announce_date": ann,
            "announce_date_rule": ann_rule, "announce_date_source": ann_src, "effective_date": eff,
            "rebalance_session": reb, "n_add": n_add, "n_drop": n_drop, "no_change_reported": bool(nc),
            "etf_trackers": ETF_TRACKERS.get(ix, ""), "n_sources": n_src,
            "n_forecast_articles": len(forecasts.get((ix, per), [])), "official_url": official,
            "source_primary_url": srcs[0] if srcs else "", "source_secondary_url": srcs[1] if len(srcs) > 1 else "",
            "confidence": conf, "notes": note,
        })
        for s, d in sorted(changes.items()):
            urls = []
            for v in d["votes"]:
                if v["url"] not in urls:
                    urls.append(v["url"])
            if ov.get("url") and ov["url"] not in urls:
                urls.insert(0, ov["url"])
            if ov.get("url2") and ov["url2"] not in urls:
                urls.insert(1, ov["url2"])
            if not urls:
                urls = srcs[:2]  # curated name (e.g. "Vinhomes") with no ticker vote -> the period's result articles
            evid = ",".join(sorted({v["evidence"] for v in d["votes"]})) or "curated"
            ev_conf = ov.get("confidence") or (("official-dates+" if official else "") + (
                "two-mirrors" if len(urls) >= 2 else "one-mirror" if urls else "curated-no-url"))
            ev_rows.append({
                "index": ix, "review_period": per, "symbol": s, "action": d["action"], "cutoff_date": c["cutoff_date"],
                "announce_date": ann, "announce_time_note": c["announce_time_note"], "effective_date": eff,
                "rebalance_session": reb, "source_primary_url": urls[0] if urls else "",
                "source_secondary_url": urls[1] if len(urls) > 1 else "", "confidence": ev_conf,
                "notes": "; ".join(x for x in (f"evidence={evid}", d["votes"][0]["text"] if d["votes"] else "", note) if x),
            })
        # forecast rows (kept separate: confidence=forecast)
        for f in forecasts.get((ix, per), []):
            pass
    events = pd.DataFrame(ev_rows, columns=EVENT_COLS)
    reviews = pd.DataFrame(rv_rows, columns=REVIEW_COLS)
    # forecast rows appended to events with confidence=forecast (one row per forecast article x symbol x action)
    fc_rows = []
    for (ix, per), lst in forecasts.items():
        c = cal[(cal["index"] == ix) & (cal["review_period"] == per)].iloc[0]
        for f in lst:
            art = arts[arts["url"] == f["url"]].iloc[0].to_dict()
            for r in extract_article(art, universe, hypothetical_ok=True):
                if r["index"] != ix:
                    continue
                fc_rows.append({
                    "index": ix, "review_period": per, "symbol": r["symbol"], "action": r["action"],
                    "cutoff_date": c["cutoff_date"], "announce_date": f["published"], "announce_time_note": "broker forecast article date (NOT the announcement)",
                    "effective_date": c["effective_date"], "rebalance_session": c["rebalance_session"],
                    "source_primary_url": f["url"], "source_secondary_url": "", "confidence": "forecast",
                    "notes": f"forecast; evidence={r['evidence']}; {r['text']}",
                })
    if fc_rows:
        fc = pd.DataFrame(fc_rows, columns=EVENT_COLS).drop_duplicates(["index", "review_period", "symbol", "action", "source_primary_url"])
        events = pd.concat([events, fc], ignore_index=True)
    events["_fc"] = (events["confidence"] == "forecast").astype(int)
    events = (events.sort_values(["index", "review_period", "_fc", "action", "symbol", "announce_date"])
              .drop(columns="_fc").reset_index(drop=True))
    return events, reviews, pd.DataFrame(logs)


# =============================================================================================== verify
def verify(events: pd.DataFrame, reviews: pd.DataFrame) -> dict:
    """Check dates against the calendar rules + coverage per index per year."""
    problems: list[str] = []
    for _, r in reviews.iterrows():
        ix, per = r["index"], r["review_period"]
        y, m = int(per[:4]), int(per[5:7])
        ann, eff, reb = _d(r["announce_date"]), _d(r["effective_date"]), _d(r["rebalance_session"])
        if not (ann and eff and reb):
            problems.append(f"{ix} {per}: missing dates")
            continue
        if ann >= eff:
            problems.append(f"{ix} {per}: announce {ann} not before effective {eff}")
        if reb >= eff:
            problems.append(f"{ix} {per}: rebalance {reb} not before effective {eff}")
        if ix in FTSE_INDICES:
            rule = ftse_review(y, m)
            if abs((ann - rule["announce_date"]).days) > 1:
                problems.append(f"{ix} {per}: announce {ann} vs rule 1st Fri {rule['announce_date']}")
            if reb.weekday() != 4:
                problems.append(f"{ix} {per}: rebalance {reb} not a Friday")
            if eff != next_business_day(reb):
                problems.append(f"{ix} {per}: effective {eff} != next business day after {reb}")
        elif ix == "MV_VIETNAM":
            rule = mv_review(y, m)
            if not (0 <= (ann - rule["announce_date"]).days <= 2):
                problems.append(f"{ix} {per}: announce {ann} vs rule 2nd Fri {rule['announce_date']} (+Sat)")
            if reb != rule["rebalance_session"]:
                problems.append(f"{ix} {per}: rebalance {reb} != 3rd Fri {rule['rebalance_session']}")
        elif ix.startswith("MSCI"):
            if not (5 <= ann.day <= 16):
                problems.append(f"{ix} {per}: announce {ann} outside 2nd-week window")
            lbd = last_business_day(y, m)
            if not (0 <= (lbd - reb).days <= 7):
                problems.append(f"{ix} {per}: rebalance {reb} not within the last week of the month (lbd {lbd})")
    ev = events[events["confidence"] != "forecast"]
    for _, e in ev.iterrows():
        if _d(e["announce_date"]) >= _d(e["effective_date"]):
            problems.append(f"event {e['index']} {e['review_period']} {e['symbol']}: announce >= effective")
    dup = ev.duplicated(["index", "review_period", "symbol"], keep=False)
    for _, e in ev[dup].iterrows():
        problems.append(f"event {e['index']} {e['review_period']} {e['symbol']}: ADD and DROP both present")
    cov = []
    for (ix, y), g in reviews.assign(year=reviews["review_period"].str[:4]).groupby(["index", "year"]):
        dated = int((g["n_sources"] > 0).sum())
        listed = int(((g["n_add"] + g["n_drop"] > 0) | g["no_change_reported"]).sum())
        fc_only = int(((g["n_sources"] == 0) & (g["n_forecast_articles"] > 0)).sum())
        cov.append({"index": ix, "year": y, "n_reviews": len(g), "n_dated": dated, "n_with_list": listed,
                    "n_forecast_only": fc_only, "n_official": int((g["official_url"] != "").sum())})
    return {"problems": problems, "coverage": pd.DataFrame(cov)}


# =============================================================================================== cli
def _load_json(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", default="all", choices=["sitemaps", "articles", "official", "assemble", "verify", "all"])
    ap.add_argument("--first-year", type=int, default=2016)
    ap.add_argument("--max-seconds", type=float, default=None)
    ap.add_argument("--ftse-from", type=int, default=2024, help="first year for FTSE notice id search")
    ap.add_argument("--ftse-budget", type=int, default=60, help="max notice fetches per quarter")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO if a.verbose else logging.WARNING, format="%(levelname)s %(message)s")
    RAW.mkdir(parents=True, exist_ok=True)
    http = Http()
    t0 = time.time()
    stage = a.stage
    if a.verify and stage == "all":
        stage = "verify"
    cal = review_calendar(a.first_year)
    if stage in ("sitemaps", "all"):
        c = crawl_sitemaps(http, a.first_year)
        print(f"[sitemaps] {len(c)} candidate urls (cafef {int((c['source']=='cafef').sum())}, vietstock {int((c['source']=='vietstock').sum())}) {time.time()-t0:.0f}s")
    if stage in ("articles", "all"):
        c = pd.read_csv(RAW / "candidates.csv")
        arts = fetch_articles(http, c, max_seconds=a.max_seconds)
        print(f"[articles] {len(arts)} parsed, {http.n} requests, {time.time()-t0:.0f}s")
    if stage in ("official", "all"):
        found = 0
        for y in range(a.ftse_from, dt.date.today().year + 1):
            for m in (3, 6, 9, 12):
                f = ftse_review(y, m)
                if f["announce_date"] > dt.date.today():
                    continue
                d = ftse_find_vietnam_notice(http, f["announce_date"], budget=a.ftse_budget)
                found += bool(d)
                print(f"[ftse] {f['review_period']} -> {d and d['id']} {d and d['effective']}")
        msci_out = {}
        for y in range(a.first_year, dt.date.today().year + 1):
            for m in (2, 5, 8, 11):
                if dt.date(y, m, 1) > dt.date.today():
                    continue
                d = msci_pr(http, y, m)
                if d:
                    msci_out[f"{y}-{m:02d}"] = {**d, "announce": d["announce"] and d["announce"].isoformat(),
                                                "effective_close": d["effective_close"] and d["effective_close"].isoformat()}
        (RAW / "msci" / "index.json").write_text(json.dumps(msci_out, indent=1))
        print(f"[official] ftse notices found {found}; msci press releases {len(msci_out)}; {http.n} requests {time.time()-t0:.0f}s")
    if stage in ("assemble", "all", "verify"):
        arts = pd.read_parquet(RAW / "articles.parquet")
        uni = load_universe()
        ftse_idx = _load_json(RAW / "ftse" / "index.json")
        msci_raw = _load_json(RAW / "msci" / "index.json")
        msci = {k: {**v, "announce": _d(v["announce"]), "effective_close": _d(v["effective_close"])} for k, v in msci_raw.items()}
        ov = _load_json(RAW / "manual_overrides.json")
        events, reviews, logs = assemble(arts, cal, uni, overrides=ov, ftse_index=ftse_idx, msci=msci)
        if stage != "verify":
            events.to_csv(EVENTS_CSV, index=False)
            reviews.to_csv(REVIEWS_CSV, index=False)
            logs.to_csv(RAW / "article_log.csv", index=False)
            print(f"[assemble] events {len(events)} (forecast {int((events['confidence']=='forecast').sum())}), reviews {len(reviews)}")
        res = verify(events, reviews)
        print("[verify] problems:", len(res["problems"]))
        for p in res["problems"][:40]:
            print("  -", p)
        cov = res["coverage"]
        piv = cov.pivot_table(index="index", columns="year", values="n_dated", aggfunc="sum").fillna(0).astype(int)
        tot = cov.pivot_table(index="index", columns="year", values="n_reviews", aggfunc="sum").fillna(0).astype(int)
        print("[verify] coverage n_dated/n_reviews per index-year:")
        print((piv.astype(str) + "/" + tot.astype(str)).to_string())
        (RAW / "verify.json").write_text(json.dumps({"problems": res["problems"], "coverage": cov.to_dict("records"),
                                                     "ts": dt.datetime.now().isoformat()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
