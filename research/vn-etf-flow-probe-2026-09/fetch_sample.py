"""Reproduce the sample fetches of the VN ETF fund-flow data-feasibility probe (2026-09-04).

Run:  .venv/bin/python research/vn-etf-flow-probe-2026-09/fetch_sample.py [--only ssi,vsdc,vaneck,premia,fubon,fmarket]
Writes raw samples under research/vn-etf-flow-probe-2026-09/scratch/ (never data_store/).
Polite: >=1.2 s sleep between requests to the same host, a handful of requests per source.

Sources (see PROBE.md for the verdict table):
  ssi     iboard-api.ssi.com.vn statistics/company/stock-price  -> ETF's own daily foreign buy/sell + room (2014->)
  vsdc    vsdc.vn site search (POST + __VPToken CSRF header)      -> every creation/redemption notice per ETF
          (units issued / redeemed / total outstanding; E1VFVN30 #1..#1665 since 2014-10)
  vaneck  vaneck.com fundhistoprices xlsx                          -> VNM daily NAV + AUM since 2009-08-11 (1 request)
  premia  etfprod.premia-partners.com exportNavToExcel             -> 2804.HK daily NAV since 2019-07-17 (no units)
  fubon   websys.fsit.com.tw FubonETF Nav.aspx                     -> 00885 NAV by month (ASP.NET postback), no units
  fmarket api.fmarket.vn products/filter                           -> open-end funds only (no ETF) -> NO
"""
from __future__ import annotations

import argparse
import html as _html
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
OUT = HERE / "scratch"
OUT.mkdir(exist_ok=True)
SLEEP = 1.2
BROWSER_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


def _sleep() -> None:
    time.sleep(SLEEP)


# ----------------------------------------------------------------------------- SSI (ETF's own foreign flow)
SSI_URL = "https://iboard-api.ssi.com.vn/statistics/company/stock-price"
SSI_HEADERS = {"Accept": "application/json", "User-Agent": BROWSER_UA,
               "Referer": "https://iboard.ssi.com.vn/", "Origin": "https://iboard.ssi.com.vn"}


def fetch_ssi(symbols=("E1VFVN30", "FUEVFVND"), first_year=2014) -> None:
    """Same endpoint/params as hlbot/data/vn_alt_refresh.py (foreign group). 2-year windows to
    dodge the ~20-30 s server timeout that returns total:0; retry empty windows."""
    s = requests.Session(); s.headers.update(SSI_HEADERS)
    today = pd.Timestamp.today().strftime("%d/%m/%Y")
    for sym in symbols:
        frames = []
        y = first_year
        while y <= pd.Timestamp.today().year:
            f, t = f"01/01/{y}", (f"31/12/{y + 1}" if y + 1 < pd.Timestamp.today().year else today)
            data = []
            for attempt in range(4):
                try:
                    r = s.get(SSI_URL, params=dict(symbol=sym, page=1, pageSize=1000, fromDate=f, toDate=t), timeout=20)
                    data = (r.json().get("data") or [])
                except Exception as e:  # noqa: BLE001
                    print(f"  ssi {sym} {f}..{t} err {e}")
                if data:
                    break
                time.sleep(3)
            print(f"ssi {sym} {f}..{t}: {len(data)} rows")
            frames += data
            y += 2
            _sleep()
        if frames:
            df = pd.DataFrame(frames)
            df.to_csv(OUT / f"ssi_stockprice_{sym}.csv", index=False)
            json.dump(frames[:3], open(OUT / f"ssi_stockprice_{sym}_sample.json", "w"), indent=1)


# ----------------------------------------------------------------------------- VSDC (creation/redemption notices)
VSDC = "https://vsdc.vn"
VSDC_UA = "curl/8.4"   # NOTE: browser-like User-Agents get an EMPTY 200 body from vsdc.vn; curl UA is served.
NUM = re.compile(r"[\d.]+")


def _vsdc_session() -> tuple[requests.Session, str]:
    s = requests.Session(); s.headers.update({"User-Agent": VSDC_UA}); s.cookies.set("lang", "vi")
    r = s.get(f"{VSDC}/vi/search", params={"text": "E1VFVN30", "type": 4, "obj": 0, "buss": 0, "fdate": "", "tdate": ""}, timeout=40)
    tok = re.search(r'name="__VPToken" content="([^"]+)"', r.text)
    if not tok:
        raise RuntimeError("no __VPToken meta on vsdc search page")
    return s, tok.group(1)


def vsdc_search(s: requests.Session, tok: str, symbol: str, page: int) -> list[tuple[str, str, str]]:
    """One page (20 rows) of the site search for `symbol` (type=4 = news/announcements).
    Returns [(url, title, 'dd/mm/yyyy - HH:MM:SS')]. The fdate/tdate query filters were ignored
    in the probe (returned empty) -> page through CurrentPage instead."""
    url = f"{VSDC}/vi/search?text={symbol}&type=4&obj=0&buss=0&fdate=&tdate="
    r = s.post(url, json={"SearchKey": 4, "CurrentPage": page},
               headers={"__VPToken": tok, "X-Requested-With": "XMLHttpRequest",
                        "Content-Type": "application/json;charset=utf-8"}, timeout=40)
    r.raise_for_status()
    rows = []
    for li in re.findall(r"<li[^>]*>(.*?)</li>", r.text, flags=re.S):
        u = re.findall(r'href="(/vi/ad/\d+)"', li)
        if not u:
            continue
        txt = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", li))).strip()
        m = re.search(r"Cập nhật ngày (\d{2}/\d{2}/\d{4} - \d{2}:\d{2}:\d{2})", txt)
        rows.append((VSDC + u[0], txt.split(" Cập nhật")[0], m.group(1) if m else ""))
    return rows


def vsdc_notice(s: requests.Session, url: str) -> dict:
    """Parse one 'điều chỉnh ... do giao dịch hoán đổi' notice -> units issued / redeemed / outstanding."""
    r = s.get(url, timeout=40); r.raise_for_status()
    b = re.sub(r"<script.*?</script>|<style.*?</style>", "", r.text, flags=re.S)
    lines = [l.strip() for l in _html.unescape(re.sub(r"<[^>]+>", "\n", b)).splitlines() if l.strip()]
    ti = next((k for k, l in enumerate(lines) if "lần thứ" in l), 0)
    out = {"url": url, "title": lines[ti]}
    m = re.search(r"Cập nhật ngày (\d{2}/\d{2}/\d{4} - \d{2}:\d{2}:\d{2})", " ".join(lines[ti:ti + 3]))
    out["published"] = m.group(1) if m else ""
    # wording drifted over the years ("Số lượng CCQ ETF phát hành thêm..." 2015-2024,
    # "Số lượng CCQ phát hành thêm..." 2026; "Ngày hiệu lực" / "Ngày hiệu lực điều chỉnh") -> regex keys
    keys = [(re.compile(r"^Số lượng (?:CCQ|chứng chỉ quỹ)(?: ETF)? phát hành thêm"), "units_created"),
            (re.compile(r"^Số lượng (?:CCQ|chứng chỉ quỹ)(?: ETF)? bị thu hồi"), "units_redeemed"),
            (re.compile(r"^Tổng số lượng (?:CCQ|chứng chỉ quỹ) đang lưu hành"), "units_outstanding"),
            (re.compile(r"^Ngày hiệu lực"), "effective_date")]
    for i, l in enumerate(lines[ti:-1], start=ti):
        if l == "Tin cùng tổ chức":
            break
        for rx, name in keys:
            if rx.search(l) and name not in out:
                v = lines[i + 1]
                if name == "effective_date":
                    out[name] = v if re.match(r"\d{2}/\d{2}/\d{4}", v) else ""
                else:
                    out[name] = int(NUM.search(v).group(0).replace(".", "")) if NUM.search(v) else None
    seq = re.search(r"lần thứ (\d+)", out["title"])
    out["seq"] = int(seq.group(1)) if seq else None
    return out


def fetch_vsdc(symbols=("E1VFVN30", "FUEVFVND", "FUESSVFL"), pages=(1,), detail=2) -> None:
    s, tok = _vsdc_session(); _sleep()
    for sym in symbols:
        allrows = []
        for p in pages:
            rows = vsdc_search(s, tok, sym, p); _sleep()
            print(f"vsdc {sym} page {p}: {len(rows)} rows; first={rows[0][1][:70] if rows else None}")
            allrows += rows
        pd.DataFrame(allrows, columns=["url", "title", "published"]).to_csv(OUT / f"vsdc_search_{sym}.csv", index=False)
        for url, title, _ in [r for r in allrows if "hoán đổi" in r[1].lower()][:detail]:
            d = vsdc_notice(s, url); _sleep()
            print("  ", json.dumps(d, ensure_ascii=False))
            (OUT / f"vsdc_notice_{sym}_{d['seq']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))


# ----------------------------------------------------------------------------- VanEck VNM (NAV + AUM daily)
def fetch_vaneck() -> None:
    s = requests.Session(); s.headers.update({"User-Agent": BROWSER_UA})
    s.get("https://www.vaneck.com/us/en/investments/vietnam-etf-vnm/overview/", timeout=40)  # sets ve-country cookies
    _sleep()
    r = s.get("https://www.vaneck.com/us/en/investments/vietnam-etf-vnm/downloads/fundhistoprices/",
              headers={"Referer": "https://www.vaneck.com/us/en/investments/vietnam-etf-vnm/overview/"}, timeout=60)
    p = OUT / "vaneck_vnm_histo.xlsx"; p.write_bytes(r.content)
    df = pd.read_excel(p, header=1)
    df["Date"] = pd.to_datetime(df["Date"], format="%m/%d/%Y", errors="coerce")
    print(f"vaneck VNM: {len(df)} rows {df.Date.min().date()} -> {df.Date.max().date()} cols={list(df.columns)}")
    print("  shares_out = AUM/NAV (last):", float(str(df.AUM.iloc[0]).replace(",", "")) / float(df.NAV.iloc[0]))


# ----------------------------------------------------------------------------- Premia 2804.HK (NAV only)
def fetch_premia() -> None:
    r = requests.get("https://etfprod.premia-partners.com/etf/exportNavToExcel?fundId=MVTE",
                     headers={"User-Agent": BROWSER_UA}, timeout=60)
    p = OUT / "premia_2804_nav.xlsx"; p.write_bytes(r.content)
    df = pd.read_excel(p)
    print(f"premia 2804: {len(df)} rows {df.iloc[0, 0]} -> {df.iloc[-1, 0]} cols={list(df.columns)}")


# ----------------------------------------------------------------------------- Fubon 00885 (NAV page, no units)
def fetch_fubon() -> None:
    r = requests.get("https://websys.fsit.com.tw/FubonETF/Fund/Nav.aspx?stkId=00885", headers={"User-Agent": BROWSER_UA}, timeout=40)
    (OUT / "fubon_nav.html").write_text(r.text)
    months = re.findall(r'<option value="(\d{6})">', r.text)
    print(f"fubon 00885 Nav.aspx: {len(months)} month options {months[-1]}..{months[0]}; fields: 日期/淨值 only (no units)")


# ----------------------------------------------------------------------------- fmarket (open-end funds only)
def fetch_fmarket() -> None:
    body = {"types": ["NEW_FUND", "TRADING_FUND"], "issuerIds": [], "sortOrder": "DESC", "sortField": "navTo6Months",
            "page": 1, "pageSize": 500, "isIpo": False, "fundAssetTypes": [], "bondRemainPeriods": [], "searchField": "",
            "isBuyByReward": False, "thirdAppIds": []}
    r = requests.post("https://api.fmarket.vn/res/products/filter", json=body, headers={"User-Agent": BROWSER_UA}, timeout=40)
    rows = r.json().get("data", {}).get("rows", [])
    (OUT / "fmarket_products.json").write_text(json.dumps(r.json()))
    etf = [x["shortName"] for x in rows if "ETF" in (x.get("shortName", "") + x.get("name", "")).upper()]
    print(f"fmarket: {len(rows)} funds, ETF-like: {etf} (none expected)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default="ssi,vsdc,vaneck,premia,fubon,fmarket")
    a = ap.parse_args()
    fns = {"ssi": fetch_ssi, "vsdc": fetch_vsdc, "vaneck": fetch_vaneck, "premia": fetch_premia, "fubon": fetch_fubon, "fmarket": fetch_fmarket}
    for k in a.only.split(","):
        print(f"=== {k}")
        try:
            fns[k]()
        except Exception as e:  # noqa: BLE001
            print(f"{k} FAILED: {e!r}", file=sys.stderr)
