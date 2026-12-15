"""Data-feasibility probe: sample fetchers + parsers for foreign-index / VN-weight sources.

Run:  .venv/bin/python research/vn-foreign-index-probe-2026-09/fetch_sample.py [source ...]
Sources: ftse_weights ftse_notice ftse_hist fubon_pcf vaneck_xlsx msci_pr mv_reviews hsx_api hose_pdf
         vietstock_sitemap cafef_sitemap wayback
Everything lands in scratch/ (gitignored).  Polite: >= 1 s between requests per host.  No writes to data_store/.
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
SCRATCH = HERE / "scratch"
SCRATCH.mkdir(exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
S = requests.Session()
S.headers.update(UA)
_last: dict[str, float] = {}


def get(url: str, **kw) -> requests.Response:
    """Polite GET: >=1 s between requests to the same host."""
    host = re.sub(r"^https?://([^/]+).*", r"\1", url)
    dt = time.time() - _last.get(host, 0)
    if dt < 1.2:
        time.sleep(1.2 - dt)
    r = S.get(url, timeout=kw.pop("timeout", 60), **kw)
    _last[host] = time.time()
    return r


def pdftotext(pdf: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


# ---------------------------------------------------------------- 1. FTSE Vietnam Index Series
def ftse_weights(code: str = "FVTTT") -> pd.DataFrame:
    """Public 'Indicative Index Weight Data' PDF for FTSE Vietnam (quarter-end, CURRENT quarter only).
    FVTTT = FTSE Vietnam Index (USD TR). No public code found for FTSE Vietnam 30 (issueName guesses -> ErrorPage).
    Returns constituent name -> weight (%) as at the quarter-end printed in the PDF.
    NB: the PDF is a 3-column layout; multi-line names get split (name fragments leak into other cells) —
    good enough for a probe, use the login xlsx for production."""
    url = f"https://research.ftserussell.com/analytics/factsheets/Home/DownloadConstituentsWeights/?indexdetails={code}"
    p = SCRATCH / f"ftse_weights_{code}.pdf"
    p.write_bytes(get(url).content)
    txt = pdftotext(p)
    asof = re.search(r"as at Closing on (\d+ \w+ \d{4})", txt)
    rows = re.findall(r"([A-Z][A-Za-z0-9&,.' -]+?)\s{2,}(\d+\.\d+|<0\.005)\s+VIETNAM", txt)
    df = pd.DataFrame(rows, columns=["constituent", "weight_pct"])
    df["asof"] = asof.group(1) if asof else None
    return df


def ftse_notice(notice_id: int = 2618968) -> dict:
    """Quarterly review NOTICE (public PDF): announcement date + implementation/effective dates.
    The add/drop xlsx attachment (Vietnam_Index_Review_<Mon>_<YYYY>_TN.xlsx) needs a FREE research-portal login
    (GetAttachment redirects to loggedOut). Notice ids are sequential ints (~3.6k/yr): Mar-2024 2611738,
    Mar-2025 2615264, Mar-2026 2618968 — listing (GetNotices) also needs login; ids so far found via web search."""
    url = f"https://research.ftserussell.com/products/index-notices/home/getnotice/?id={notice_id}"
    p = SCRATCH / f"ftse_notice_{notice_id}.pdf"
    raw = get(url).content
    p.write_bytes(raw)
    txt = pdftotext(p)
    out = {
        "id": notice_id,
        "title": re.search(r"FTSE Vietnam Index Series\s+(.*?)\n", txt).group(1).strip() if "Vietnam" in txt else None,
        "announce": (m := re.search(r"\n\s*(\d{2} \w+ \d{4})\s*\n", txt)) and m.group(1),
        "applied_after_close": (m := re.search(r"close of business on \w+, (\d+ \w+ \d{4})", txt)) and m.group(1),
        "effective": (m := re.search(r"effective on \w+, (\d+ \w+ \d{4})", txt)) and m.group(1),
        "attachment": re.findall(rb"GetAttachment\?id=([0-9a-f-]+)&title=([^)]+)", raw),
    }
    return out


def ftse_hist(code: str = "ESMA_IndexReturn_FVTTT_USD_QUARTERLY") -> pd.DataFrame:
    """Public monthly index-value history xlsx (FTSE Vietnam USD, ~2 years shown)."""
    url = f"https://research.ftserussell.com/analytics/factsheets/Home/DownloadHistoricIndex/?indexdetails={code}"
    b = get(url).content
    (SCRATCH / "ftse_hist.xlsx").write_bytes(b)
    return pd.read_excel(io.BytesIO(b), header=None)


# ---------------------------------------------------------------- Fubon FTSE Vietnam ETF 00885 (PCF, ASP.NET postback)
def fubon_pcf(date: str = "2025/06/20", stk: str = "00885") -> dict:
    """Historical daily PCF for any date since launch (2021/04/19 tested OK). 00885 is a CASH-creation ETF ->
    the PCF has NO stock basket: only NAV, units outstanding, daily unit change (=creation/redemption flow),
    cash per basket.  Fields returned in Chinese; parsed to numbers."""
    url = "https://websys.fsit.com.tw/FubonETF/Trade/Pcf.aspx"
    soup = BeautifulSoup(get(url).text, "html.parser")
    form = soup.find("form", id="form1")
    data = {i.get("name"): i.get("value", "") for i in form.find_all("input") if i.get("name")}
    data["ctl00$ctl00$mainContent$subMainContent$hidStkId"] = stk
    data["ctl00$ctl00$mainContent$subMainContent$sDate"] = date
    time.sleep(1.2)
    r = S.post(url, data=data, timeout=60)
    (SCRATCH / f"fubon_pcf_{stk}_{date.replace('/', '')}.html").write_text(r.text)
    txt = re.sub(r"\s+", " ", BeautifulSoup(r.text, "html.parser").get_text(" "))
    g = lambda pat: (m := re.search(pat, txt)) and m.group(1)
    return {
        "pcf_date": g(r"現金申購買回清單 (\d{4}/\d{2}/\d{2})"),
        "nav_total_twd": g(r"基金淨資產價值 NT\$([\d,]+)"),
        "units_outstanding": g(r"已發行受益權單位總數 ([\d,]+)"),
        "units_change_vs_prev": g(r"與前日已發行單位差異數 (-?[\d,]+)"),
        "nav_per_unit_twd": g(r"每受益權單位淨資產價值 NT\$([\d.]+)"),
        "has_stock_basket": bool(re.search(r"(股票代號|成分股明細)", txt)),  # False for 00885 (cash-creation ETF)
    }


# ---------------------------------------------------------------- 2. VanEck VNM daily holdings (current only)
def vaneck_xlsx() -> pd.DataFrame:
    """Daily holdings xlsx — CURRENT day only (no date parameter; ?date=... just bounces to cookie page).
    Columns: Number, Ticker ('VIC VN'), Holding Name, FIGI, Shares, Asset Class, Market Value (US$), Notional, % of Net Assets."""
    url = "https://www.vaneck.com/us/en/etf/equity/vnm/holdings/download/xlsx/"
    b = get(url).content
    (SCRATCH / "vaneck_vnm_holdings.xlsx").write_bytes(b)
    raw = pd.read_excel(io.BytesIO(b), header=None)
    asof = str(raw.iloc[0, 1])
    df = raw.iloc[3:].copy()
    df.columns = raw.iloc[2].tolist()
    df = df[df["Ticker"].astype(str).str.endswith(" VN")].copy()
    df["asof"] = asof  # e.g. '09/03/2026' (US format)
    return df


# ---------------------------------------------------------------- MarketVector review list (login-gated files)
def mv_reviews() -> pd.DataFrame:
    """/data/reviews lists every index review (Last Review, Published On) — file download needs FREE registration
    (/register, email only).  Returns the Vietnam rows (MVVNML quarterly since 2022-11; MVIS Vietnam MVVNM)."""
    html = get("https://www.marketvector.com/data/reviews").text
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) >= 4 and "Vietnam" in tds[0].get_text():
            rows.append({"index": re.sub(r"\s+", " ", tds[0].get_text()).strip(), "freq": tds[1].get_text(strip=True),
                         "last_review": tds[2].get_text(strip=True), "published": tds[3].get_text(strip=True),
                         "file": tds[4].find("a")["href"] if len(tds) > 4 and tds[4].find("a") else None})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 3. MSCI quarterly index review press release
def msci_pr(mon_yy: str = "Aug26") -> dict:
    """Public archive: https://app2.msci.com/eqb/pressreleases/archive/MSCI_<Mon><YY>_QIRPR.pdf (tested May11..Aug26).
    Contains ONLY counts + the 3 largest additions per index (Frontier Markets paragraph) — full add/drop list is
    client-only; Vietnamese broker/news mirrors carry the Vietnam names."""
    url = f"https://app2.msci.com/eqb/pressreleases/archive/MSCI_{mon_yy}_QIRPR.pdf"
    p = SCRATCH / f"msci_{mon_yy}.pdf"
    p.write_bytes(get(url).content)
    txt = pdftotext(p)
    fm = re.search(r"MSCI Frontier Markets Indexes?:(.*?)(?:\n\s*\n)", txt, re.S)
    return {"url": url, "frontier_paragraph": re.sub(r"\s+", " ", fm.group(1)) if fm else None,
            "effective": (m := re.search(r"as of the close of (\w+ \d+, \d{4})", txt)) and m.group(1)}


# ---------------------------------------------------------------- 4. HOSE indices (current API) + official review PDFs
def hsx_api() -> dict:
    """New hsx.vn (JS SPA) backs onto https://api.hsx.vn/l/api/v1 (public, no auth):
    /securities/indicies/0 -> list of HOSE indices (id: VN30=5, VNDIAMOND=2, VNFINLEAD=3, VN100=8 ...);
    /securities/indicies/{id}, /indicies/{id}/report-index -> see scratch samples (current data only)."""
    base = "https://api.hsx.vn/l/api/v1"
    lst = get(f"{base}/securities/indicies/0").json()["data"]
    out = {"indices": {i["name"]: i["id"] for i in lst}}
    for path in ("securities/indicies/5", "indicies/5/report-index"):
        r = get(f"{base}/{path}")
        (SCRATCH / ("hsx_" + path.replace("/", "_") + ".json")).write_text(r.text)
        out[path] = (r.status_code, r.text[:300])
    return out


def hose_pdf(url: str = "http://static2.vietstock.vn/vietstock/2022/1/17/20220117_20220117%20CBTT%20-%20Danh%20sach%20thanh%20phan%20HOSE-Index%20thang%201%202022.pdf") -> pd.DataFrame:
    """HOSE periodic 'Danh sách thành phần HOSE-Index' PDF (mirrored on vietstock/fiingroup): per stock
    shares-for-index (KLLH tính chỉ số), free-float % (rounded), cap factor % -> capped FF weight is
    reconstructible with a close price:  w_i = P_i * KLLH_i * ff_i * cap_i / sum(...)."""
    p = SCRATCH / "hose_pdf_sample.pdf"
    p.write_bytes(get(url).content)
    txt = pdftotext(p)
    rows = re.findall(r"^\s*(\d+)\s+([A-Z0-9]{3})\s+(.+?)\s+([\d,]{6,})\s+(\d+)%\s+([\d.]+)%", txt, re.M)
    return pd.DataFrame(rows, columns=["stt", "symbol", "name", "shares_index", "ff_pct", "cap_pct"])


# ---------------------------------------------------------------- news mirrors (announcement dates + add/drop names)
def vietstock_sitemap() -> pd.DataFrame:
    """https://vietstock.vn/sitemap.xml (36 MB, ONE request) — 192k URLs 2019→now; slug carries yyyy/mm.
    Filter FTSE / VNM(MVIS) / MSCI / Fubon review articles (announce-day articles list adds/drops)."""
    t = get("https://vietstock.vn/sitemap.xml").text
    (SCRATCH / "vietstock_sitemap.xml").write_text(t)
    locs = re.findall(r"<loc>([^<]+)</loc>", t)
    pat = re.compile(r"(ftse|vnm-etf|mvis|marketvector|market-vector|van-eck|msci|fubon)", re.I)
    rows = [{"url": l, "ym": (m := re.search(r"vietstock\.vn/(\d{4})/(\d{2})/", l)) and f"{m.group(1)}-{m.group(2)}"} for l in locs if pat.search(l)]
    return pd.DataFrame(rows)


def cafef_sitemap(year: int = 2017, month: int = 9) -> list[str]:
    """CafeF monthly sitemaps https://cafef.vn/sitemaps/sitemaps-YYYY-M-D1-D2.xml (D ranges 1-5,6-10,...), 2016→now.
    FTSE announces 1st Friday of Mar/Jun/Sep/Dec, MVIS/MV 2nd Friday -> fetch the 1-5, 6-10 and 11-15 files.
    URL slug ends with yyyymmddHHMMSS -> announcement-day PIT stamp."""
    hits = []
    for rng in ("1-5", "6-10", "11-15"):
        t = get(f"https://cafef.vn/sitemaps/sitemaps-{year}-{month}-{rng}.xml").text
        hits += [l for l in re.findall(r"<loc>([^<]+)</loc>", t) if re.search(r"(ftse|vnm|msci|market-vector|fubon)", l, re.I)]
    return hits


def wayback(url: str = "websys.fsit.com.tw/FubonETF/Trade/Pcf.aspx", ts: str = "20230615") -> dict:
    """CDX API returned HTTP 429 on every attempt (as in the VN30 build); the 'available' endpoint works,
    but actual snapshot fetches (web.archive.org/web/...) also 429 -> Wayback is NOT a usable history source here."""
    return get(f"https://archive.org/wayback/available?url={url}&timestamp={ts}").json()


if __name__ == "__main__":
    want = sys.argv[1:] or ["ftse_weights", "ftse_notice", "fubon_pcf", "vaneck_xlsx", "msci_pr", "mv_reviews", "hsx_api", "hose_pdf"]
    for name in want:
        print(f"\n=== {name} ===")
        try:
            res = globals()[name]()
            print(res if not isinstance(res, pd.DataFrame) else res.head(12).to_string())
        except Exception as e:  # noqa: BLE001
            print("ERR", type(e).__name__, e)
