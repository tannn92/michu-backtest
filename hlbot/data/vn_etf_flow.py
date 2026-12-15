"""VN ETF fund-flow collector -> ``data_store/stock_vn_alt/etf_flow/``.

Fund-level creation/redemption data for ETFs that hold Vietnamese stocks, so research
can split *forced* ETF creation flow from discretionary foreign flow. Every recipe below
was validated by the feasibility probe ``research/vn-etf-flow-probe-2026-09/`` (PROBE.md,
fetch_sample.py) and is reused verbatim here.

Groups (``--group``)
--------------------
vsdc        **primary**. VSDC (Vietnam Securities Depository) publishes one notice per
            creation/redemption event of every HOSE ETF ("<SYM>: Điều chỉnh số lượng
            chứng chỉ quỹ do giao dịch hoán đổi lần thứ N"). Site search
            ``POST /vi/search?text=<SYM>&type=4`` (JSON body ``{SearchKey:4,
            CurrentPage:n}``, header ``__VPToken`` scraped from the GET page; the UA must
            be non-browser, browser UAs get an empty 200) lists 20 notices/page; each
            notice page ``/vi/ad/<id>`` carries units created / redeemed / outstanding,
            the effective (swap) date and the publish timestamp. One row per notice ->
            ``etf_flow/vsdc/<SYM>.parquet``. Incremental: walk page 1.. until a notice id
            already stored is met; ``--force`` walks the whole listing (fetching only
            notices not stored yet; delete the parquet to re-download). Details are fetched
            oldest-first so an interrupted run (``--max-seconds``) resumes cleanly.
            ``--refetch-suspect`` re-downloads rows whose parse failed / units look like VND.
            Title drift: 2014-2026 "... lần thứ N"; since ~03/2026 "... do giao dịch hoán
            đổi" without the seq (seq then read from the body). Other notice kinds for the
            symbol (AGM, dividends, 'đăng ký bổ sung' registrations) are skipped or kept
            with ``parse_ok=False``.
etf_foreign SSI iboard daily foreign buy/sell on the listed ETF itself (same endpoint,
            schema and path as ``stock_vn_alt/foreign/<SYM>.parquet`` -> existing loaders
            find it). Delegates to ``vn_alt_refresh.run(group='foreign', types=['ETF'],
            window_years=2)`` (3-year windows time out for ETFs).
vaneck      VanEck Vietnam ETF (VNM, US) daily NAV / last trade / volume / premium / AUM /
            index level from the fund-history xlsx (cookie dance: overview page first).
            ``shares_outstanding = aum / nav`` -> ``etf_flow/vaneck/VNM.parquet``.
premia      Premia MSCI Vietnam (2804.HK) daily NAV in HKD/USD from the NAV export
            (NO units/AUM history: ``units_outstanding`` is all-NaN) ->
            ``etf_flow/premia/2804.parquet``.
fubon       Fubon FTSE Vietnam (00885.TW). (a) forward poller: TWSE MIS aggregate
            ``mis.twse.com.tw/stock/data/all_etf.txt`` (issuer JSON per the TWSE ETF
            spec: c = units outstanding, d = diff vs prior day, e = price, f = est NAV,
            g = premium %, h = prior-day NAV, i/j = data date/time) -> one row per day
            appended to ``etf_flow/fubon/00885.parquet`` (dedupe by date). Run daily
            after 17:00 TW. (b) NAV history (2021-04 ->) via ``Nav.aspx?stkId=00885&range=YYYYMM``
            (what the month postback redirects to; slow server, 5-35 s/month) -> ``etf_flow/fubon/00885_nav.parquet``.
            Units HISTORY does not exist freely -> PARTIAL (forward-only from first poll).
fubon_pcf   Fubon 00885 daily PCF history (``Trade/Pcf.aspx`` ASP.NET postback with
            ``hidStkId=00885`` + ``sDate=YYYY/MM/DD``, recipe from
            ``research/vn-foreign-index-probe-2026-09``). 00885 is a CASH-creation ETF, so the
            PCF has no stock basket but carries fund NAV (= AUM, TWD), **units outstanding and
            the day's unit change** (creation/redemption flow), NAV/unit, cash per creation
            unit, creation/redemption allowed flags, holders count. The query for day T returns
            the list dated the NEXT TW session (T+1) whose numbers are T's close -> one POST per
            weekday since 2021-04-15 (~1,400), deduped by ``pcf_date``; ``query_date`` kept.
            Resumable: ``00885_pcf_queries.parquet`` logs every query date tried; ``--force``
            re-queries. Output ``etf_flow/fubon/00885_pcf.parquet`` (does NOT touch the forward
            poller file ``00885.parquet``). A PCF exists for every TW session, including VN
            holidays when no NAV is struck (so pcf dates are a superset of ``00885_nav`` dates);
            pre-listing queries return a zero list and are dropped. FX step: USD/TWD (TAIFEX
            daily reference rate, 1 POST/quarter) and USD/VND (Vietcombank transfer rate,
            weekly, forward-filled) -> ``fx/usdtwd.parquet``, ``fx/usdvnd.parquet`` and
            ``aum_vnd = nav_total_twd / usd_twd * usd_vnd`` on the PCF rows. ``--no-fx`` skips it.

Provenance: ``_meta/etf_flow_<tag>.jsonl`` (one line per symbol/run: symbol, status,
rows, first, last, provider, secs) and ``_meta/manifest.jsonl`` (``event: done`` when a
full VSDC backfill of the default universe finishes). ``--verify`` writes
``_meta/verify_etf_flow_<tag>.json``.

PIT rule (``usable_from``)
--------------------------
VSDC posts the notice for swap date T either the same evening (~16:00-17:00) or the next
morning (~08:30-11:00). A notice is usable from the close of the first VN session whose
close is AFTER the post: posted before ``cutoff`` (default 14:30 VN = start of the ATC
call, stricter than the 15:00 in the brief) on day D -> close of D (D itself if a session,
else the next session); posted at/after cutoff on D -> the next session after D. So a
notice for swap T posted 16:48 on T -> usable at close of T+1; posted 08:30 on T+1 -> also
close of T+1. ``effective_date`` is the swap date (blank before ~2016) and must NEVER be
used as availability. VanEck/Premia rows are as-of foreign close of D -> VN session D+1.
Fubon poll rows are as-of TW 17:00 of D -> VN session D+1.

Re-run
------
    .venv/bin/python -m hlbot.data.vn_etf_flow --group vsdc                  # incremental
    .venv/bin/python -m hlbot.data.vn_etf_flow --group vsdc --force --max-seconds 3600
    .venv/bin/python -m hlbot.data.vn_etf_flow --group etf_foreign
    .venv/bin/python -m hlbot.data.vn_etf_flow --group vaneck|premia|fubon
    .venv/bin/python -m hlbot.data.vn_etf_flow --group vsdc --verify
"""
from __future__ import annotations

import argparse
import bisect
import datetime as _dt
import html as _html
import io
import json
import logging
import re
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from .vn_alt_refresh import _append, _read_progress, _today_tag

log = logging.getLogger("hlbot.data.vn_etf_flow")

# --------------------------------------------------------------------------- constants
SOURCE = "stock_vn_alt"
SUB = "etf_flow"
VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
TW_TZ = ZoneInfo("Asia/Taipei")
BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

VSDC = "https://vsdc.vn"
VSDC_UA = "curl/8.4"        # browser-like UAs get an EMPTY 200 body from vsdc.vn
VSDC_SLEEP = 0.8            # seconds between requests to vsdc.vn
VSDC_TIMEOUT = 40
VSDC_PAGE_SIZE = 20
VSDC_MAX_PAGES = 600
VSDC_FLUSH_EVERY = 25       # write the parquet every N parsed notices (resumable)
VSDC_SYMBOLS = ["E1VFVN30", "FUEVFVND", "FUESSVFL", "FUEVN100", "FUEKIV30", "FUEMAV30",
                "FUESSV50", "FUESSV30", "FUEDCMID", "FUEKIVFS", "FUEABVND", "FUEIP100"]
# reference for --verify (probe 2026-09-04): E1VFVN30 notice #1665 (2026-09-03) 172.4 M;
# HOSE listed volume 172.6 M
VSDC_REF = {"E1VFVN30": {"date": "2026-09-03", "units_outstanding": 172_400_000,
                         "hose_listed": 172_600_000}}

VANECK_OVERVIEW = "https://www.vaneck.com/us/en/investments/vietnam-etf-vnm/overview/"
VANECK_XLSX = "https://www.vaneck.com/us/en/investments/vietnam-etf-vnm/downloads/fundhistoprices/"
PREMIA_XLSX = "https://etfprod.premia-partners.com/etf/exportNavToExcel?fundId=MVTE"
TWSE_ALL_ETF = "https://mis.twse.com.tw/stock/data/all_etf.txt"
FUBON_NAV = "https://websys.fsit.com.tw/FubonETF/Fund/Nav.aspx?stkId=00885"
FUBON_PCF = "https://websys.fsit.com.tw/FubonETF/Trade/Pcf.aspx"
FUBON_PCF_FIRST_QUERY = _dt.date(2021, 4, 15)   # 00885 listed 2021-04-19; query 04/16 -> list dated 04/19
FUBON_PCF_SLEEP = 1.0                            # after each POST (server itself takes 3-5 s)
FUBON_PCF_FLUSH_EVERY = 25
FUBON_PCF_FORM_PREFIX = "ctl00$ctl00$mainContent$subMainContent$"
# reference for --verify: TWSE MIS poll 2026-09-04 17:05 (00885.parquet) = list dated 2026-09-04
FUBON_PCF_REF = {"pcf_date": "2026-09-04", "units_outstanding": 599_238_000, "units_change": -3_000_000}
PCF_COLUMNS = ["pcf_date", "query_date", "nav_total_twd", "units_outstanding", "units_change",
               "nav_per_unit_twd", "prepaid_cash_per_cu_twd", "creation_unit_size", "cu_market_value_twd",
               "cash_diff_per_cu_twd", "actual_cash_per_cu_twd", "ref_date", "creation_allowed",
               "redemption_allowed", "holders_prev_month", "holders_month", "fetched_ts", "provider"]
VCB_RATES = "https://www.vietcombank.com.vn/api/exchangerates"
TAIFEX_FX_DOWN = "https://www.taifex.com.tw/cht/3/dailyFXRateDown"   # Big5 CSV, col 2 = USD/TWD
FUBON_SLEEP = 0.8
OTHER_SLEEP = 1.2

VSDC_COLUMNS = ["notice_id", "symbol", "seq", "published_ts", "effective_date", "units_created",
                "units_redeemed", "units_outstanding", "kind", "parse_ok", "url", "raw_title"]

NUM = re.compile(r"[\d.]+")
PUB_RX = re.compile(r"Cập nhật ngày (\d{2}/\d{2}/\d{4} - \d{2}:\d{2}:\d{2})")
# wording drifted over the years ("Số lượng CCQ ETF phát hành thêm..." 2015-2024,
# "Số lượng CCQ phát hành thêm..." 2026; "Ngày hiệu lực" / "Ngày hiệu lực điều chỉnh")
VSDC_KEYS = [
    (re.compile(r"^Số lượng (?:CCQ|chứng chỉ quỹ)(?: ETF)? phát hành thêm"), "units_created"),
    (re.compile(r"^Số lượng (?:CCQ|chứng chỉ quỹ)(?: ETF)? bị thu hồi"), "units_redeemed"),
    (re.compile(r"^Tổng số lượng (?:CCQ|chứng chỉ quỹ)(?: ETF)? đang lưu hành"), "units_outstanding"),
    (re.compile(r"^Ngày hiệu lực"), "effective_date"),
]


# --------------------------------------------------------------------------- small helpers
def _paths(root: str | Path) -> tuple[Path, Path]:
    base = Path(root) / SOURCE
    return base / SUB, base / "_meta"


def _sleep(s: float) -> None:
    time.sleep(s)


def parse_vn_timestamp(s: str) -> pd.Timestamp:
    """'dd/mm/yyyy - HH:MM:SS' (VSDC, Vietnam local time) -> tz-aware UTC Timestamp (NaT if blank)."""
    if not s:
        return pd.NaT
    t = pd.to_datetime(s, format="%d/%m/%Y - %H:%M:%S", errors="coerce")
    if pd.isna(t):
        return pd.NaT
    return t.tz_localize(VN_TZ).tz_convert("UTC")


def _to_int(v: str) -> int | None:
    m = NUM.search(v or "")
    return int(m.group(0).replace(".", "")) if m and m.group(0).replace(".", "") else None


# --------------------------------------------------------------------------- VSDC parsers
def parse_vsdc_search(html: str) -> list[dict]:
    """One search-result page -> [{notice_id, url, title, published}] in page order (newest first)."""
    rows = []
    for li in re.findall(r"<li[^>]*>(.*?)</li>", html, flags=re.S):
        u = re.findall(r'href="(/vi/ad/(\d+))"', li)
        if not u:
            continue
        txt = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", li))).strip()
        m = PUB_RX.search(txt)
        title = re.sub(r"\s+:", ":", txt.split(" Cập nhật")[0]).strip()
        rows.append({"notice_id": int(u[0][1]), "url": VSDC + u[0][0], "title": title,
                     "published": m.group(1) if m else ""})
    return rows


def parse_vsdc_notice(html: str, *, url: str = "") -> dict:
    """One notice page -> dict(title, published, units_created, units_redeemed,
    units_outstanding, effective_date, seq, kind, parse_ok). Missing fields -> None/''."""
    b = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    lines = [ln.strip() for ln in _html.unescape(re.sub(r"<[^>]+>", "\n", b)).splitlines() if ln.strip()]
    # title = first '<SYM>: Điều chỉnh ...' line (2026 titles may lack 'lần thứ'; the seq is
    # then in the body paragraph); fall back to the first line containing 'lần thứ'
    ti = next((k for k, ln in enumerate(lines) if re.match(r"^[A-Z0-9]{6,12}\s*:", ln)
               and any(key in ln.lower() for key in TITLE_KEYS)), None)
    if ti is None:
        ti = next((k for k, ln in enumerate(lines) if "lần thứ" in ln), None)
    out: dict = {"url": url, "title": lines[ti] if ti is not None else "", "published": "",
                 "units_created": None, "units_redeemed": None, "units_outstanding": None,
                 "effective_date": "", "seq": None, "kind": "other", "parse_ok": False}
    if ti is None:
        return out
    m = PUB_RX.search(" ".join(lines[ti:ti + 4]))
    out["published"] = m.group(1) if m else ""
    body: list[str] = []
    for i, ln in enumerate(lines[ti:-1], start=ti):
        if ln.startswith("Tin cùng tổ chức"):
            break
        body.append(ln)
        for rx, name in VSDC_KEYS:
            if rx.search(ln) and out.get(name) in (None, ""):
                # 2014-style notices put the value on the SAME line ("...: 21.700.000 ccq");
                # later ones put it on the next line (label / value in separate divs)
                same = ln.split(":", 1)[1].strip() if ":" in ln else ""
                v = same if re.search(r"\d", same) else lines[i + 1]
                if name == "effective_date":
                    out[name] = v if re.match(r"\d{2}/\d{2}/\d{4}", v) else ""
                else:
                    out[name] = _to_int(v)
    seq = re.search(r"lần thứ (\d+)", out["title"]) or re.search(r"lần thứ (\d+)", " ".join(body[:6]))
    out["seq"] = int(seq.group(1)) if seq else None
    if "hoán đổi" in " ".join(body[:6]).lower():
        out["kind"] = "swap"
    out["parse_ok"] = out["units_outstanding"] is not None and out["published"] != ""
    return out


def notice_to_row(d: dict, *, symbol: str, notice_id: int, raw_title: str = "") -> dict:
    eff = pd.to_datetime(d.get("effective_date") or None, format="%d/%m/%Y", errors="coerce")
    return {"notice_id": int(notice_id), "symbol": symbol, "seq": d.get("seq"),
            "published_ts": parse_vn_timestamp(d.get("published", "")),
            "effective_date": eff, "units_created": d.get("units_created"),
            "units_redeemed": d.get("units_redeemed"), "units_outstanding": d.get("units_outstanding"),
            "kind": d.get("kind", "other"), "parse_ok": bool(d.get("parse_ok")),
            "url": d.get("url", ""), "raw_title": raw_title or d.get("title", "")}


def vsdc_frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=VSDC_COLUMNS)
    if df.empty:
        return df
    for c in ("seq", "units_created", "units_redeemed", "units_outstanding"):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    df["published_ts"] = pd.to_datetime(df["published_ts"], utc=True)
    df["effective_date"] = pd.to_datetime(df["effective_date"], errors="coerce")
    df["parse_ok"] = df["parse_ok"].astype(bool)
    return (df.sort_values("notice_id").drop_duplicates("notice_id", keep="last")
              .reset_index(drop=True)[VSDC_COLUMNS])


# --------------------------------------------------------------------------- VSDC crawler
class VsdcClient:
    """requests.Session + ``__VPToken`` handling (token re-fetched when a POST misbehaves)."""

    def __init__(self, sleep: float = VSDC_SLEEP):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": VSDC_UA})
        self.s.cookies.set("lang", "vi")
        self.sleep = sleep
        self.tok = ""
        self.requests = 0

    def _get(self, url: str, **kw) -> requests.Response:
        self.requests += 1
        r = self.s.get(url, timeout=VSDC_TIMEOUT, **kw)
        _sleep(self.sleep)
        return r

    def refresh_token(self, symbol: str) -> str:
        r = self._get(f"{VSDC}/vi/search", params={"text": symbol, "type": 4, "obj": 0, "buss": 0,
                                                   "fdate": "", "tdate": ""})
        m = re.search(r'name="__VPToken" content="([^"]+)"', r.text)
        if not m:
            raise RuntimeError("no __VPToken meta on vsdc search page")
        self.tok = m.group(1)
        return self.tok

    def search(self, symbol: str, page: int) -> list[dict]:
        if not self.tok:
            self.refresh_token(symbol)
        url = f"{VSDC}/vi/search?text={symbol}&type=4&obj=0&buss=0&fdate=&tdate="
        for attempt in range(3):
            self.requests += 1
            try:
                r = self.s.post(url, json={"SearchKey": 4, "CurrentPage": page}, timeout=VSDC_TIMEOUT,
                                headers={"__VPToken": self.tok, "X-Requested-With": "XMLHttpRequest",
                                         "Content-Type": "application/json;charset=utf-8"})
            except requests.RequestException as e:
                log.warning("vsdc search %s p%d: %s (attempt %d)", symbol, page, type(e).__name__, attempt)
                _sleep(5 * (attempt + 1))
                continue
            _sleep(self.sleep)
            if r.status_code == 200 and ("list-news" in r.text or "/vi/ad/" in r.text or page > 1):
                return parse_vsdc_search(r.text)
            log.warning("vsdc search %s p%d: HTTP %s len %d -> refresh token (attempt %d)",
                        symbol, page, r.status_code, len(r.text), attempt)
            _sleep(3)
            self.refresh_token(symbol)
        return []

    def notice(self, url: str) -> str:
        for attempt in range(3):
            try:
                r = self._get(url)
                if r.status_code == 200 and r.text:
                    return r.text
                log.warning("vsdc notice %s: HTTP %s (attempt %d)", url, r.status_code, attempt)
            except requests.RequestException as e:
                log.warning("vsdc notice %s: %s (attempt %d)", url, type(e).__name__, attempt)
            _sleep(5 * (attempt + 1))
        raise RuntimeError(f"vsdc notice fetch failed: {url}")


TITLE_KEYS = ("lần thứ", "hoán đổi", "thay đổi", "điều chỉnh")


def _title_is_ours(title: str, symbol: str) -> bool:
    """'<SYM>: Điều chỉnh ... lần thứ N' (2014-2026) or, since ~03/2026, '<SYM>: Điều chỉnh
    số lượng chứng chỉ quỹ đăng ký do giao dịch hoán đổi' (no seq in the title)."""
    low = title.lower()
    return bool(re.match(rf"^{re.escape(symbol)}\s*:", title)) and any(k in low for k in TITLE_KEYS)


def crawl_vsdc_symbol(client: VsdcClient, symbol: str, out_path: Path, *, force: bool = False,
                      deadline: float | None = None) -> dict:
    """List + detail crawl for one ETF. Returns a progress entry (status ok/partial/empty/fail).
    ``force``: walk the WHOLE listing (no early stop at a known id) but still download only
    notices not yet stored; delete the parquet for a from-scratch re-download."""
    have = pd.read_parquet(out_path) if out_path.exists() else vsdc_frame([])
    known = set(int(x) for x in have["notice_id"]) if len(have) else set()
    listed: list[dict] = []
    stop = False
    for page in range(1, VSDC_MAX_PAGES + 1):
        rows = client.search(symbol, page)
        if not rows:
            break
        for r in rows:
            if not _title_is_ours(r["title"], symbol):
                continue
            if r["notice_id"] in known:
                if force:
                    continue
                stop = True          # incremental: everything older is already stored
                break
            listed.append(r)
        if stop or len(rows) < VSDC_PAGE_SIZE:
            break
        if deadline and time.time() > deadline:
            log.info("vsdc %s: deadline during listing at page %d", symbol, page)
            break
    log.info("vsdc %s: %d new notices to fetch (known %d, force=%s)", symbol, len(listed), len(known), force)
    new_rows: list[dict] = []
    status = "ok"
    n_fail = 0
    # oldest first so a partial run leaves a contiguous prefix -> incremental rule stays valid
    for k, r in enumerate(sorted(listed, key=lambda x: x["notice_id"])):
        if deadline and time.time() > deadline:
            status = "partial"
            log.info("vsdc %s: deadline after %d/%d notices", symbol, k, len(listed))
            break
        try:
            d = parse_vsdc_notice(client.notice(r["url"]), url=r["url"])
        except Exception as e:  # noqa: BLE001
            n_fail += 1
            log.warning("vsdc %s notice %s failed: %s", symbol, r["notice_id"], e)
            if n_fail >= 5:
                status = "partial"
                break
            continue
        if not d["published"]:
            d["published"] = r["published"]
        new_rows.append(notice_to_row(d, symbol=symbol, notice_id=r["notice_id"], raw_title=r["title"]))
        if len(new_rows) % VSDC_FLUSH_EVERY == 0:
            have = vsdc_frame(have.to_dict("records") + new_rows) if len(have) else vsdc_frame(new_rows)
            new_rows = []
            out_path.parent.mkdir(parents=True, exist_ok=True)
            have.to_parquet(out_path, index=False)
            log.info("vsdc %s: %d rows written (%d/%d this run)", symbol, len(have), k + 1, len(listed))
    if new_rows:
        have = vsdc_frame(have.to_dict("records") + new_rows) if len(have) else vsdc_frame(new_rows)
    if len(have):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        have.to_parquet(out_path, index=False)
    else:
        status = "empty"
    if status == "ok" and n_fail:
        status = "partial"
    pub = have["published_ts"].dropna() if len(have) else pd.Series(dtype="datetime64[ns, UTC]")
    return {"status": status, "rows": int(len(have)), "new": int(len(listed)), "failed": n_fail,
            "first": str(pub.min().tz_convert(VN_TZ).date()) if len(pub) else None,
            "last": str(pub.max().tz_convert(VN_TZ).date()) if len(pub) else None,
            "parse_ok": int(have["parse_ok"].sum()) if len(have) else 0, "provider": "vsdc"}


def suspect_notice_ids(df: pd.DataFrame, cap: int = 2_000_000_000) -> list[int]:
    """Rows worth re-fetching: parse failed, missing seq, or a units field > ``cap`` (VND
    value mistaken for units — the 2014 same-line layout before the parser fix)."""
    if df.empty:
        return []
    bad = ~df["parse_ok"].astype(bool) | df["seq"].isna()
    for c in ("units_created", "units_redeemed", "units_outstanding"):
        bad |= df[c].astype("float") > cap
    return [int(x) for x in df.loc[bad, "notice_id"]]


def refetch_notices(client: VsdcClient, symbol: str, out_path: Path, notice_ids: list[int]) -> int:
    """Re-download + re-parse the given notices in place (keeps raw_title). Returns count."""
    if not notice_ids or not out_path.exists():
        return 0
    rows = pd.read_parquet(out_path).to_dict("records")
    n = 0
    for r in rows:
        if int(r["notice_id"]) in notice_ids:
            d = parse_vsdc_notice(client.notice(r["url"]), url=r["url"])
            r.update(notice_to_row(d, symbol=symbol, notice_id=int(r["notice_id"]), raw_title=r["raw_title"]))
            n += 1
    vsdc_frame(rows).to_parquet(out_path, index=False)
    return n


# --------------------------------------------------------------------------- VanEck / Premia
VANECK_COLS = {"Date": "date", "NAV": "nav", "Change": "nav_change", "% Change": "nav_change_pct",
               "Last Trade": "last_trade", "Volume": "volume", "Premium/Discount": "premium",
               "% Premium/Discount": "premium_pct", "AUM": "aum", "Index Level": "index_level"}


def parse_vaneck_xlsx(content: bytes) -> pd.DataFrame:
    """VanEck fund-history xlsx (title row, header row, newest first) -> tidy ascending frame
    with ``shares_outstanding = aum / nav``."""
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = pd.read_excel(io.BytesIO(content), header=1)
    raw = raw.rename(columns={k: v for k, v in VANECK_COLS.items() if k in raw.columns})
    out = pd.DataFrame({"date": pd.to_datetime(raw["date"], format="%m/%d/%Y", errors="coerce")})
    for c in VANECK_COLS.values():
        if c == "date":
            continue
        out[c] = pd.to_numeric(raw[c].astype(str).str.replace(",", "", regex=False), errors="coerce") \
            if c in raw else float("nan")
    out["shares_outstanding"] = out["aum"] / out["nav"]
    out = out.dropna(subset=["date"]).drop_duplicates("date", keep="first")
    return out.sort_values("date").reset_index(drop=True)


def parse_premia_xlsx(content: bytes) -> pd.DataFrame:
    raw = pd.read_excel(io.BytesIO(content))
    cols = {c: str(c).strip().lower() for c in raw.columns}
    raw = raw.rename(columns=cols)
    date_col = next(c for c in raw.columns if c.startswith("date"))
    hkd = next((c for c in raw.columns if "hkd" in c), None)
    usd = next((c for c in raw.columns if "usd" in c), None)
    out = pd.DataFrame({"date": pd.to_datetime(raw[date_col], errors="coerce"),
                        "nav_hkd": pd.to_numeric(raw[hkd], errors="coerce") if hkd else float("nan"),
                        "nav_usd": pd.to_numeric(raw[usd], errors="coerce") if usd else float("nan")})
    out["units_outstanding"] = float("nan")   # NOT published historically (page shows current only)
    out = out.dropna(subset=["date"]).drop_duplicates("date", keep="last")
    return out.sort_values("date").reset_index(drop=True)


def fetch_vaneck(sess: requests.Session | None = None) -> pd.DataFrame:
    s = sess or requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    s.get(VANECK_OVERVIEW, timeout=40)           # sets ve-country cookies
    _sleep(OTHER_SLEEP)
    r = s.get(VANECK_XLSX, headers={"Referer": VANECK_OVERVIEW}, timeout=60)
    r.raise_for_status()
    return parse_vaneck_xlsx(r.content)


def fetch_premia() -> pd.DataFrame:
    r = requests.get(PREMIA_XLSX, headers={"User-Agent": BROWSER_UA}, timeout=60)
    r.raise_for_status()
    return parse_premia_xlsx(r.content)


# --------------------------------------------------------------------------- Fubon 00885
def parse_twse_etf_json(text: str, code: str = "00885") -> dict | None:
    """TWSE MIS ``all_etf.txt`` -> the issuer row for ``code`` as a tidy dict (None if absent).
    Numbers arrive either as strings with thousands separators or as floats."""
    js = json.loads(text)
    def num(v):
        try:
            return float(str(v).replace(",", "")) if str(v).strip() not in ("", "未結出") else float("nan")
        except ValueError:
            return float("nan")
    for block in js.get("a1", []):
        for m in block.get("msgArray", []):
            if str(m.get("a")) == code:
                d = pd.to_datetime(str(m.get("i")), format="%Y%m%d", errors="coerce")
                return {"date": d, "time_tw": str(m.get("j", "")), "code": code, "name": m.get("b", ""),
                        "units_outstanding": num(m.get("c")), "units_diff": num(m.get("d")),
                        "price": num(m.get("e")), "nav_est": num(m.get("f")),
                        "premium_pct": num(m.get("g")), "nav_prev": num(m.get("h")),
                        "polled_ts": pd.Timestamp.now(tz="UTC").floor("s"), "provider": "twse_mis"}
    return None


def fetch_fubon_units_today(code: str = "00885") -> dict | None:
    r = requests.get(TWSE_ALL_ETF, headers={"User-Agent": BROWSER_UA}, timeout=40)
    r.raise_for_status()
    return parse_twse_etf_json(r.text, code)


FUBON_ROW_RX = re.compile(r"<tr>\s*<td>\s*(\d{4}/\d{2}/\d{2})\s*</td>\s*<td>\s*([\d.]+)\s*</td>")


def parse_fubon_nav_page(html: str) -> pd.DataFrame:
    rows = [(pd.to_datetime(d, format="%Y/%m/%d"), float(v)) for d, v in FUBON_ROW_RX.findall(html)]
    return pd.DataFrame(rows, columns=["date", "nav"])


def parse_fubon_months(html: str) -> list[str]:
    return re.findall(r'<option value="(\d{6})">', html)


def fetch_fubon_nav_history(months: list[str] | None = None, *, sess: requests.Session | None = None,
                            code: str = "00885") -> tuple[pd.DataFrame, list[str]]:
    """Month-by-month NAV table. The ASP.NET month postback (radio 2, ddlRange=YYYYMM,
    btnSearch) just 302-redirects to ``Nav.aspx?stkId=<code>&range=YYYYMM`` -> use that GET
    directly (1 request/month; the server is slow, 5-35 s each). Returns (frame(date, nav),
    months_fetched). ``months=None`` -> every month in the dropdown (2021-03 ->)."""
    s = sess or requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    url = FUBON_NAV.replace("00885", code)
    r = s.get(url, timeout=90)
    r.raise_for_status()
    avail = parse_fubon_months(r.text)
    want = [m for m in (months or avail) if m in avail]
    frames = [parse_fubon_nav_page(r.text)]      # landing page = latest ~30 sessions
    done = []
    for m in want:
        _sleep(FUBON_SLEEP)
        try:
            r2 = s.get(url, params={"range": m}, timeout=90, headers={"Referer": url})
            r2.raise_for_status()
        except requests.RequestException as e:
            log.warning("fubon nav %s: %s", m, type(e).__name__)
            continue
        f = parse_fubon_nav_page(r2.text)
        f = f[f["date"].dt.strftime("%Y%m") == m]
        frames.append(f)
        done.append(m)
        log.debug("fubon nav %s: %d rows", m, len(f))
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["date", "nav"])
    df = df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
    return df, done


# --------------------------------------------------------------------------- Fubon 00885 PCF history
_PCF_TAGS = re.compile(r"<script.*?</script>|<style.*?</style>", re.S)


def _pcf_text(html: str) -> str:
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", _PCF_TAGS.sub("", html))))


def _pcf_num(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.replace(",", "").replace("NT$", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def parse_fubon_pcf(html: str) -> dict:
    """One ``Pcf.aspx`` response -> dict of the cash-creation PCF fields (Chinese labels).

    ``pcf_date`` is the date printed on the list (現金申購買回清單 YYYY/MM/DD) = the NEXT TW
    session after the queried day; ``units_outstanding`` / ``units_change`` are as of the
    queried day's close. ``ref_date`` is the date printed next to the cash-difference lines
    (= the queried day). Missing fields -> None; ``pcf_date`` None means no list for that day.
    """
    txt = _pcf_text(html)

    def g(pat: str) -> str | None:
        m = re.search(pat, txt)
        return m.group(1) if m else None

    holders = re.search(r"上一個月之受益人人數 \((\d{4}/\d{2})\) ([\d,]+)", txt)
    return {
        "pcf_date": g(r"現金申購買回清單 (\d{4}/\d{2}/\d{2})"),
        "prepaid_cash_per_cu_twd": _pcf_num(g(r"預收申購總價金 NT\$(-?[\d,]+)")),
        "nav_total_twd": _pcf_num(g(r"基金淨資產價值 NT\$(-?[\d,]+)")),
        "units_outstanding": _pcf_num(g(r"已發行受益權單位總數 ([\d,]+)")),
        "units_change": _pcf_num(g(r"與前日已發行單位差異數 (-?[\d,]+)")),
        "nav_per_unit_twd": _pcf_num(g(r"每受益權單位淨資產價值 NT\$([\d.,]+)")),
        "creation_unit_size": _pcf_num(g(r"每現金申購/買回基數之受益權單位數 ([\d,]+)")),
        "cu_market_value_twd": _pcf_num(g(r"每現金申購/買回基數約當市值 NT\$(-?[\d,]+)")),
        "ref_date": g(r"(\d{4}/\d{2}/\d{2}) 每現金申購基數總價金差異額"),
        "cash_diff_per_cu_twd": _pcf_num(g(r"每現金申購基數總價金差異額 NT\$(-?[\d,]+)")),
        "actual_cash_per_cu_twd": _pcf_num(g(r"每申購基數實際申購總價金 NT\$(-?[\d,]+)")),
        "creation_allowed": (v := g(r"可否申購 (可|否)")) and v == "可",
        "redemption_allowed": (v := g(r"可否贖回 (可|否)")) and v == "可",
        "holders_month": holders.group(1) if holders else None,
        "holders_prev_month": _pcf_num(holders.group(2)) if holders else None,
    }


def fubon_pcf_frame(rows: list[dict]) -> pd.DataFrame:
    """Rows (one per query) -> one row per ``pcf_date`` (earliest ``query_date`` wins), ascending."""
    df = pd.DataFrame(rows, columns=PCF_COLUMNS)
    if df.empty:
        return df
    df = df.dropna(subset=["pcf_date"]).copy()
    # queries before the listing day return a zero-filled list (2021-04-15) -> drop
    df = df[pd.to_numeric(df["units_outstanding"], errors="coerce").fillna(0) > 0]
    df["pcf_date"] = pd.to_datetime(df["pcf_date"], format="%Y/%m/%d", errors="coerce")
    df["query_date"] = pd.to_datetime(df["query_date"], errors="coerce")
    df["ref_date"] = pd.to_datetime(df["ref_date"], format="%Y/%m/%d", errors="coerce")
    df["fetched_ts"] = pd.to_datetime(df["fetched_ts"], utc=True, errors="coerce")
    for c in ("units_outstanding", "units_change", "creation_unit_size", "holders_prev_month"):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    for c in ("nav_total_twd", "nav_per_unit_twd", "prepaid_cash_per_cu_twd", "cu_market_value_twd",
              "cash_diff_per_cu_twd", "actual_cash_per_cu_twd"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["provider"] = df["provider"].fillna("fubon_pcf")
    return (df.sort_values(["pcf_date", "query_date"]).drop_duplicates("pcf_date", keep="first")
              .reset_index(drop=True)[PCF_COLUMNS])


_INPUT_RX = re.compile(r"<input\b[^>]*>", re.I)
_ATTR_RX = re.compile(r'(\w+)="([^"]*)"')


def parse_aspnet_form(html: str, form_id: str = "form1") -> dict[str, str]:
    """All named ``<input>`` values of the ASP.NET form (viewstate etc.) -> dict."""
    m = re.search(rf'<form[^>]*id="{form_id}"[^>]*>(.*?)</form>', html, flags=re.S | re.I)
    body = m.group(1) if m else html
    out: dict[str, str] = {}
    for tag in _INPUT_RX.findall(body):
        attrs = dict(_ATTR_RX.findall(tag))
        if attrs.get("name"):
            out[attrs["name"]] = attrs.get("value", "")
    return out


class FubonPcfClient:
    """Session that replays the Pcf.aspx postback for arbitrary dates (form state re-loaded
    when a response does not look like a PCF page)."""

    def __init__(self, sleep: float = FUBON_PCF_SLEEP, timeout: int = 90):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": BROWSER_UA})
        self.sleep = sleep
        self.timeout = timeout
        self.form: dict[str, str] = {}
        self.requests = 0

    def load_form(self) -> None:
        self.requests += 1
        r = self.s.get(FUBON_PCF, timeout=self.timeout)
        r.raise_for_status()
        self.form = parse_aspnet_form(r.text)
        if not any(k.endswith("hidStkId") for k in self.form):
            raise RuntimeError("Pcf.aspx form without hidStkId")
        _sleep(self.sleep)

    def fetch(self, day: _dt.date, stk: str = "00885") -> str:
        for attempt in range(3):
            if not self.form:
                self.load_form()
            data = dict(self.form)
            data[FUBON_PCF_FORM_PREFIX + "hidStkId"] = stk
            data[FUBON_PCF_FORM_PREFIX + "sDate"] = day.strftime("%Y/%m/%d")
            self.requests += 1
            try:
                r = self.s.post(FUBON_PCF, data=data, timeout=self.timeout, headers={"Referer": FUBON_PCF})
            except requests.RequestException as e:
                log.warning("fubon pcf %s: %s (attempt %d)", day, type(e).__name__, attempt)
                _sleep(5 * (attempt + 1))
                self.form = {}
                continue
            _sleep(self.sleep)
            if r.status_code == 200 and "申購買回清單" in r.text:
                return r.text
            log.warning("fubon pcf %s: HTTP %s len %d -> reload form (attempt %d)", day, r.status_code,
                        len(r.text), attempt)
            self.form = {}
            _sleep(3)
        raise RuntimeError(f"fubon pcf fetch failed for {day}")


def _weekdays(start: _dt.date, end: _dt.date) -> list[_dt.date]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += _dt.timedelta(days=1)
    return out


def crawl_fubon_pcf(client: FubonPcfClient, out_path: Path, queries_path: Path, *,
                    start: _dt.date = FUBON_PCF_FIRST_QUERY, end: _dt.date | None = None,
                    force: bool = False, deadline: float | None = None, stk: str = "00885") -> dict:
    """POST one query per weekday in [start, end] not yet in ``queries_path`` (all of them with
    ``force``), parse, and merge into ``out_path`` (one row per ``pcf_date``). Flushes every
    ``FUBON_PCF_FLUSH_EVERY`` queries so ``--max-seconds`` / a kill resumes cleanly."""
    end = end or _dt.date.today()
    have = pd.read_parquet(out_path) if out_path.exists() else fubon_pcf_frame([])
    qlog = pd.read_parquet(queries_path) if queries_path.exists() else \
        pd.DataFrame(columns=["query_date", "pcf_date", "status", "fetched_ts"])
    done = set() if force else set(pd.to_datetime(qlog["query_date"]).dt.date) if len(qlog) else set()
    todo = [d for d in _weekdays(start, end) if d not in done]
    log.info("fubon pcf: %d query dates to fetch (%d already logged, force=%s)", len(todo), len(done), force)
    rows = have.to_dict("records") if len(have) else []
    new_q: list[dict] = []
    status, n_fail, n_new = "ok", 0, 0

    def flush() -> None:
        nonlocal have, qlog, rows, new_q
        have = fubon_pcf_frame(rows)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        have.to_parquet(out_path, index=False)
        if new_q:
            qlog = pd.concat([f for f in (qlog, pd.DataFrame(new_q)) if len(f)], ignore_index=True)
            qlog["query_date"] = pd.to_datetime(qlog["query_date"])
            qlog = qlog.drop_duplicates("query_date", keep="last").sort_values("query_date").reset_index(drop=True)
            qlog.to_parquet(queries_path, index=False)
            new_q = []
        rows = have.to_dict("records")

    for k, d in enumerate(todo):
        if deadline and time.time() > deadline:
            status = "partial"
            log.info("fubon pcf: deadline after %d/%d queries", k, len(todo))
            break
        try:
            rec = parse_fubon_pcf(client.fetch(d, stk))
        except Exception as e:  # noqa: BLE001
            n_fail += 1
            log.warning("fubon pcf %s failed: %s", d, e)
            if n_fail >= 5:
                status = "partial"
                break
            continue
        now = pd.Timestamp.now(tz="UTC").floor("s")
        pcf = rec.get("pcf_date")
        st = "empty" if not pcf else "ok"
        if pcf:
            rec.update({"query_date": pd.Timestamp(d), "fetched_ts": now, "provider": "fubon_pcf"})
            rows.append(rec)
            n_new += 1
        new_q.append({"query_date": pd.Timestamp(d), "pcf_date": pd.to_datetime(pcf, format="%Y/%m/%d") if pcf else pd.NaT,
                      "status": st, "fetched_ts": now})
        if len(new_q) >= FUBON_PCF_FLUSH_EVERY:
            flush()
            log.info("fubon pcf: %d/%d queries, %d pcf rows", k + 1, len(todo), len(have))
    flush()
    if status == "ok" and n_fail:
        status = "partial"
    if not len(have):
        status = "empty"
    return {"status": status, "rows": int(len(have)), "queries": len(todo), "new": n_new, "failed": n_fail,
            "first": str(have["pcf_date"].iloc[0].date()) if len(have) else None,
            "last": str(have["pcf_date"].iloc[-1].date()) if len(have) else None, "provider": "fubon_pcf"}


def pcf_consistency(df: pd.DataFrame) -> dict:
    """``units_outstanding_t - units_outstanding_{t-1} == units_change_t`` over consecutive
    pcf rows. Returns steps / consistent / share / worst 5 breaks."""
    if len(df) < 2:
        return {"steps": 0, "consistent": 0, "share": None, "worst": []}
    d = df.sort_values("pcf_date").reset_index(drop=True)
    step = d["units_outstanding"].astype("float").diff()
    diff = (step - d["units_change"].astype("float")).iloc[1:]
    valid = diff.notna()
    ok = (diff.abs() < 0.5) & valid
    worst = []
    for i in diff[valid].abs().sort_values(ascending=False).head(5).index:
        if abs(diff[i]) < 0.5:
            break
        worst.append({"pcf_date": str(d.loc[i, "pcf_date"].date()), "prev": int(d.loc[i - 1, "units_outstanding"]),
                      "units": int(d.loc[i, "units_outstanding"]), "change_printed": int(d.loc[i, "units_change"]),
                      "diff": int(diff[i])})
    return {"steps": int(valid.sum()), "consistent": int(ok.sum()),
            "share": round(float(ok.sum()) / int(valid.sum()), 4) if valid.sum() else None, "worst": worst}


# --------------------------------------------------------------------------- FX (USD/TWD, USD/VND) for AUM in VND
def parse_vcb_rates(js: dict) -> dict | None:
    """Vietcombank ``/api/exchangerates?date=YYYY-MM-DD`` JSON -> {date, usd_vnd_transfer, usd_vnd_sell}."""
    for row in js.get("Data", []) or []:
        if row.get("currencyCode") == "USD":
            return {"date": pd.to_datetime(js.get("Date")).normalize(),
                    "usd_vnd": _pcf_num(row.get("transfer")), "usd_vnd_sell": _pcf_num(row.get("sell")),
                    "provider": "vcb"}
    return None


def fetch_usdvnd_weekly(start: _dt.date, end: _dt.date, have: pd.DataFrame | None = None,
                        sess: requests.Session | None = None, sleep: float = OTHER_SLEEP) -> pd.DataFrame:
    """Vietcombank USD transfer rate on every Monday (or the next day when Monday is blank) in
    [start, end] plus ``end`` itself; rows already in ``have`` are not re-fetched."""
    s = sess or requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    got = set(pd.to_datetime(have["date"]).dt.date) if have is not None and len(have) else set()
    rows: list[dict] = []
    d = start - _dt.timedelta(days=start.weekday())
    days = []
    while d <= end:
        days.append(d)
        d += _dt.timedelta(days=7)
    days.append(end)
    for d in days:
        if d in got or d < start:
            continue
        for shift in range(3):
            q = d + _dt.timedelta(days=shift)
            try:
                r = s.get(VCB_RATES, params={"date": q.isoformat()}, timeout=30)
                _sleep(sleep)
                rec = parse_vcb_rates(r.json()) if r.status_code == 200 else None
            except Exception as e:  # noqa: BLE001
                log.warning("vcb %s: %s", q, type(e).__name__)
                rec = None
            if rec and rec["usd_vnd"]:
                rows.append(rec)
                break
    df = pd.DataFrame(rows, columns=["date", "usd_vnd", "usd_vnd_sell", "provider"])
    if have is not None and len(have):
        df = pd.concat([have, df], ignore_index=True)
    return df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)


def parse_taifex_fx_csv(content: bytes) -> pd.DataFrame:
    """TAIFEX ``dailyFXRateDown`` CSV (Big5; columns 日期, 美元／新台幣, ...) -> frame(date, usd_twd)."""
    txt = content.decode("big5", errors="replace")
    rows = []
    for ln in txt.splitlines()[1:]:
        parts = ln.split(",")
        if len(parts) >= 2 and re.match(r"\d{4}/\d{2}/\d{2}$", parts[0].strip()):
            v = _pcf_num(parts[1])
            if v:
                rows.append({"date": pd.to_datetime(parts[0].strip(), format="%Y/%m/%d"), "usd_twd": v})
    return pd.DataFrame(rows, columns=["date", "usd_twd"])


def fetch_taifex_usdtwd(start: _dt.date, end: _dt.date, have: pd.DataFrame | None = None,
                        sess: requests.Session | None = None, sleep: float = OTHER_SLEEP) -> pd.DataFrame:
    """TAIFEX daily FX reference rates (USD/TWD), one POST per calendar quarter in [start, end]
    (quarters fully covered by ``have`` are skipped)."""
    s = sess or requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    got = set(pd.to_datetime(have["date"]).dt.date) if have is not None and len(have) else set()
    frames = [have] if have is not None and len(have) else []
    q0 = _dt.date(start.year, 3 * ((start.month - 1) // 3) + 1, 1)
    while q0 <= end:
        q1 = (q0.replace(day=28) + _dt.timedelta(days=66)).replace(day=1) - _dt.timedelta(days=1)  # quarter end
        q1 = min(q1, end)
        if not any(q0 <= d <= q1 and d.weekday() < 5 and d not in got
                   for d in (q0 + _dt.timedelta(days=k) for k in range((q1 - q0).days + 1))) or \
                sum(1 for d in got if q0 <= d <= q1) >= 55:
            q0 = q1 + _dt.timedelta(days=1)
            continue
        try:
            r = s.post(TAIFEX_FX_DOWN, data={"queryStartDate": q0.strftime("%Y/%m/%d"),
                                             "queryEndDate": q1.strftime("%Y/%m/%d")}, timeout=60)
            _sleep(sleep)
            if r.status_code == 200:
                f = parse_taifex_fx_csv(r.content)
                f["provider"] = "taifex"
                frames.append(f)
            else:
                log.warning("taifex %s..%s HTTP %s", q0, q1, r.status_code)
        except Exception as e:  # noqa: BLE001
            log.warning("taifex %s..%s: %s", q0, q1, type(e).__name__)
        q0 = q1 + _dt.timedelta(days=1)
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["date", "usd_twd", "provider"])
    return df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)


def attach_fx(pcf: pd.DataFrame, usdtwd: pd.DataFrame | None, usdvnd: pd.DataFrame | None) -> pd.DataFrame:
    """Forward-fill (as-of) USD/TWD and USD/VND onto the PCF rows and add
    ``aum_vnd = nav_total_twd / usd_twd * usd_vnd`` (NaN when a leg is missing)."""
    out = pcf.copy()
    for name, fx in (("usd_twd", usdtwd), ("usd_vnd", usdvnd)):
        if fx is None or not len(fx):
            out[name] = float("nan")
            continue
        f = fx[["date", name]].dropna().sort_values("date")
        f["date"] = pd.to_datetime(f["date"])
        out = pd.merge_asof(out.sort_values("pcf_date"), f.rename(columns={"date": "_d"}),
                            left_on="pcf_date", right_on="_d", direction="backward").drop(columns="_d")
    out["aum_vnd"] = out["nav_total_twd"] / out["usd_twd"] * out["usd_vnd"]
    return out.reset_index(drop=True)


# --------------------------------------------------------------------------- PIT helper
def vn_sessions_from_store(root: str | Path = "data_store", symbol: str = "VNINDEX") -> list[_dt.date]:
    """Sorted trading dates from the price store (``stock_vn/<symbol>/1d/YYYYMM.parquet``)."""
    d = Path(root) / "stock_vn" / symbol / "1d"
    out: set[_dt.date] = set()
    for p in sorted(d.glob("??????.parquet")) if d.is_dir() else []:
        ts = pd.read_parquet(p, columns=["ts"])["ts"]
        out.update(pd.to_datetime(ts, unit="ms").dt.date.tolist())
    return sorted(out)


def next_session(d: _dt.date, sessions: list[_dt.date] | None = None) -> _dt.date:
    """First session >= d. ``sessions=None`` -> Mon-Fri (no VN holiday calendar)."""
    if sessions:
        i = bisect.bisect_left(sessions, d)
        if i < len(sessions):
            return sessions[i]
        d = max(d, sessions[-1] + _dt.timedelta(days=1))   # beyond the calendar: weekday rule
    while d.weekday() >= 5:
        d += _dt.timedelta(days=1)
    return d


def usable_from(published_ts, sessions: list[_dt.date] | None = None,
                cutoff: _dt.time = _dt.time(14, 30)) -> _dt.date | None:
    """First VN session at whose CLOSE a notice published at ``published_ts`` is usable.

    ``published_ts``: tz-aware timestamp (naive = assumed UTC, as stored). Rule: convert to
    VN time; posted before ``cutoff`` on day D -> D (or the next session if D is not one);
    posted at/after ``cutoff`` -> the next session after D. Default cutoff 14:30 (ATC start)
    is stricter than the brief's 15:00 and gives the same answer for real VSDC posts
    (~08:30-11:00 or >=16:00). A stamp of exactly 00:00:00 (legacy 2014 notices) means the
    post time is unknown -> treated as after the cutoff. Examples: 2026-09-03 16:48 -> 2026-09-04; 2024-07-24 08:25 ->
    2024-07-24; Friday 17:00 -> Monday. Returns None for NaT.
    """
    if published_ts is None or pd.isna(published_ts):
        return None
    t = pd.Timestamp(published_ts)
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    loc = t.tz_convert(VN_TZ)
    d = loc.date()
    # exact 00:00:00 = legacy import stamp (2014 notices), true post time unknown -> treat
    # as after the cutoff (conservative)
    if loc.time() >= cutoff or loc.time() == _dt.time(0, 0, 0):
        d += _dt.timedelta(days=1)
    return next_session(d, sessions)


def usable_from_series(published_ts: pd.Series, sessions: list[_dt.date] | None = None,
                       cutoff: _dt.time = _dt.time(14, 30)) -> pd.Series:
    return pd.Series([usable_from(t, sessions, cutoff) for t in published_ts], index=published_ts.index)


# --------------------------------------------------------------------------- consistency check
def units_consistency(df: pd.DataFrame, tol: int = 0) -> dict:
    """Step check on a VSDC frame: outstanding_t == outstanding_{t-1} + created - redeemed.
    Ordered by ``seq`` (falls back to notice_id); only parse_ok rows. Returns share of
    consistent steps, worst 5 breaks and the count of steps."""
    ok = df[df["parse_ok"]].copy() if "parse_ok" in df else df.copy()
    if len(ok) < 2:
        return {"steps": 0, "consistent": 0, "share": None, "worst": []}
    order = ok["seq"].fillna(ok["notice_id"]) if "seq" in ok else ok["notice_id"]
    ok = ok.assign(_o=order.astype("float")).sort_values(["_o", "notice_id"]).reset_index(drop=True)
    prev = ok["units_outstanding"].shift(1).astype("float")
    expected = prev + ok["units_created"].fillna(0).astype("float") - ok["units_redeemed"].fillna(0).astype("float")
    diff = ok["units_outstanding"].astype("float") - expected
    steps = diff.iloc[1:]
    valid = steps.notna()
    cons = (steps.abs() <= tol) & valid
    worst_idx = steps[valid].abs().sort_values(ascending=False).head(5).index
    worst = []
    for i in worst_idx:
        if abs(steps[i]) <= tol:
            break
        r = ok.loc[i]
        worst.append({"seq": None if pd.isna(r.get("seq")) else int(r["seq"]),
                      "notice_id": int(r["notice_id"]),
                      "published": str(r["published_ts"]) if pd.notna(r["published_ts"]) else None,
                      "prev_outstanding": None if pd.isna(prev[i]) else int(prev[i]),
                      "created": None if pd.isna(r["units_created"]) else int(r["units_created"]),
                      "redeemed": None if pd.isna(r["units_redeemed"]) else int(r["units_redeemed"]),
                      "outstanding": int(r["units_outstanding"]), "diff": int(steps[i])})
    n_valid = int(valid.sum())
    return {"steps": n_valid, "consistent": int(cons.sum()),
            "share": round(float(cons.sum()) / n_valid, 4) if n_valid else None, "worst": worst}


# --------------------------------------------------------------------------- universe helpers
def etf_symbols_from_listing(root: str | Path, *, tag: str | None = None,
                             exchanges: tuple[str, ...] = ("HSX", "HNX")) -> list[str]:
    from .vn_alt_refresh import load_listing
    listing = load_listing(Path(root), tag=tag or _today_tag())
    df = listing[(listing["type"] == "ETF") & listing["exchange"].isin(exchanges)]
    return sorted(df["symbol"].astype(str).unique().tolist())


def _fubon_fx_step(root: Path, pcf_path: Path) -> dict:
    """Refresh ``stock_vn_alt/fx/usdvnd.parquet`` (Vietcombank USD transfer rate, weekly,
    forward-filled) and ``fx/usdtwd.parquet`` (TAIFEX daily reference rate), then rewrite the
    PCF parquet with ``usd_twd``, ``usd_vnd``, ``aum_vnd`` columns."""
    fxdir = root / SOURCE / "fx"
    fxdir.mkdir(parents=True, exist_ok=True)
    pcf = pd.read_parquet(pcf_path)
    base_cols = [c for c in pcf.columns if c not in ("usd_twd", "usd_vnd", "aum_vnd")]
    pcf = pcf[base_cols]
    vnd_p, twd_p = fxdir / "usdvnd.parquet", fxdir / "usdtwd.parquet"
    have = pd.read_parquet(vnd_p) if vnd_p.exists() else None
    start, end = pcf["pcf_date"].min().date(), pcf["pcf_date"].max().date()
    try:
        usdvnd = fetch_usdvnd_weekly(start, end, have)
        usdvnd.to_parquet(vnd_p, index=False)
    except Exception as e:  # noqa: BLE001
        log.warning("usdvnd refresh failed: %s", e)
        usdvnd = have
    have_twd = pd.read_parquet(twd_p) if twd_p.exists() else None
    try:
        usdtwd = fetch_taifex_usdtwd(start, end, have_twd)
        usdtwd.to_parquet(twd_p, index=False)
    except Exception as e:  # noqa: BLE001
        log.warning("usdtwd refresh failed: %s", e)
        usdtwd = have_twd
    out = attach_fx(pcf, usdtwd, usdvnd)
    out.to_parquet(pcf_path, index=False)
    return {"usdvnd_rows": int(len(usdvnd)) if usdvnd is not None else 0,
            "usdtwd_rows": int(len(usdtwd)) if usdtwd is not None else 0,
            "aum_vnd_filled": int(out["aum_vnd"].notna().sum())}


# --------------------------------------------------------------------------- run
def run(root: str | Path = "data_store", *, group: str, symbols: list[str] | None = None,
        max_seconds: float | None = None, force: bool = False, tag: str | None = None,
        refetch_suspect: bool = False, pcf_start: _dt.date | None = None, pcf_end: _dt.date | None = None,
        with_fx: bool = True) -> dict:
    root = Path(root)
    base, meta = _paths(root)
    meta.mkdir(parents=True, exist_ok=True)
    tag = tag or _today_tag()
    progress_path = meta / f"etf_flow_{tag}.jsonl"
    prev = _read_progress(progress_path)
    t_start = time.time()
    deadline = t_start + max_seconds if max_seconds else None
    stats: dict[str, int] = {}
    entries: list[dict] = []

    def record(sym: str, provider: str, res: dict, t0: float) -> None:
        e = {"symbol": sym, "group": group, "tag": tag, "provider": provider,
             "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
             "secs": round(time.time() - t0, 2), **res}
        _append(progress_path, e)
        _append(meta / "manifest.jsonl", e)
        stats[e["status"]] = stats.get(e["status"], 0) + 1
        entries.append(e)
        log.info("%s %s %s rows=%s %s..%s %.1fs", group, sym, e["status"], e.get("rows"),
                 e.get("first"), e.get("last"), e["secs"])

    if group == "vsdc" and refetch_suspect:
        client = VsdcClient()
        for sym in symbols or VSDC_SYMBOLS:
            out = base / "vsdc" / f"{sym}.parquet"
            if not out.exists():
                continue
            ids = suspect_notice_ids(pd.read_parquet(out))
            n = refetch_notices(client, sym, out, ids)
            still = suspect_notice_ids(pd.read_parquet(out))
            log.info("vsdc %s: refetched %d suspect notices, %d still suspect", sym, n, len(still))
            _append(progress_path, {"event": "refetch_suspect", "symbol": sym, "refetched": n,
                                    "still_suspect": still, "tag": tag})
            stats["refetched"] = stats.get("refetched", 0) + n
    elif group == "vsdc":
        syms = symbols or VSDC_SYMBOLS
        client = VsdcClient()
        for sym in syms:
            p = prev.get(sym)
            if p and not force and p.get("status") in ("ok", "empty") and p.get("group") == group:
                stats["skipped"] = stats.get("skipped", 0) + 1
                continue
            if deadline and time.time() > deadline:
                break
            t0 = time.time()
            out = base / "vsdc" / f"{sym}.parquet"
            try:
                res = crawl_vsdc_symbol(client, sym, out, force=force, deadline=deadline)
            except Exception as e:  # noqa: BLE001
                log.exception("vsdc %s failed", sym)
                res = {"status": "fail", "error": f"{type(e).__name__}: {e}"[:300], "provider": "vsdc"}
            record(sym, "vsdc", res, t0)
        log.info("vsdc: %d HTTP requests this run", client.requests)
        full = (symbols is None and not stats.get("partial") and not stats.get("fail")
                and all(_read_progress(progress_path).get(s, {}).get("status") in ("ok", "empty")
                        for s in syms))
        if full:
            _append(meta / "manifest.jsonl", {"event": "done", "group": group, "tag": tag,
                                              "symbols": syms, "force": force,
                                              "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")})
    elif group == "etf_foreign":
        from . import vn_alt_refresh as var
        syms = symbols or etf_symbols_from_listing(root, tag=tag)
        t0 = time.time()
        summ = var.run(root, group="foreign", exchanges=["HSX", "HNX"], symbols=syms,
                       max_seconds=max_seconds, force=force, tag=tag, window_years=2)
        prog = _read_progress(root / SOURCE / "_meta" / f"foreign_{tag}.jsonl")
        for sym in syms:
            e = prog.get(sym)
            if not e:
                continue
            record(sym, "ssi", {k: e.get(k) for k in ("status", "rows", "first", "last", "ssi_timeouts")
                                if k in e}, t0)
        stats["foreign_summary"] = summ  # type: ignore[assignment]
    elif group == "vaneck":
        t0 = time.time()
        try:
            df = fetch_vaneck()
            out = base / "vaneck" / "VNM.parquet"
            out.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(out, index=False)
            res = {"status": "ok" if len(df) else "empty", "rows": int(len(df)),
                   "first": str(df["date"].iloc[0].date()) if len(df) else None,
                   "last": str(df["date"].iloc[-1].date()) if len(df) else None}
        except Exception as e:  # noqa: BLE001
            log.exception("vaneck failed")
            res = {"status": "fail", "error": f"{type(e).__name__}: {e}"[:300]}
        record("VNM", "vaneck", res, t0)
    elif group == "premia":
        t0 = time.time()
        try:
            df = fetch_premia()
            out = base / "premia" / "2804.parquet"
            out.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(out, index=False)
            res = {"status": "ok" if len(df) else "empty", "rows": int(len(df)), "note": "NAV only, no units",
                   "first": str(df["date"].iloc[0].date()) if len(df) else None,
                   "last": str(df["date"].iloc[-1].date()) if len(df) else None}
        except Exception as e:  # noqa: BLE001
            log.exception("premia failed")
            res = {"status": "fail", "error": f"{type(e).__name__}: {e}"[:300]}
        record("2804", "premia", res, t0)
    elif group == "fubon":
        # (a) forward poll of today's units (TWSE MIS)
        t0 = time.time()
        out = base / "fubon" / "00885.parquet"
        try:
            row = fetch_fubon_units_today("00885")
            if row is None:
                res = {"status": "empty", "rows": 0}
            else:
                have = pd.read_parquet(out) if out.exists() else pd.DataFrame()
                df = pd.concat([have, pd.DataFrame([row])], ignore_index=True)
                df = df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
                out.parent.mkdir(parents=True, exist_ok=True)
                df.to_parquet(out, index=False)
                res = {"status": "ok", "rows": int(len(df)), "first": str(df["date"].iloc[0].date()),
                       "last": str(df["date"].iloc[-1].date()), "note": "forward-only units (PARTIAL)",
                       "today": {k: (None if pd.isna(v) else v) for k, v in row.items()
                                 if k in ("units_outstanding", "units_diff", "price", "nav_est", "nav_prev", "time_tw")}}
        except Exception as e:  # noqa: BLE001
            log.exception("fubon units failed")
            res = {"status": "fail", "error": f"{type(e).__name__}: {e}"[:300]}
        record("00885", "twse_mis", res, t0)
        # (b) NAV history via month postbacks (all months on first run / --force, else last 2)
        t0 = time.time()
        out_nav = base / "fubon" / "00885_nav.parquet"
        try:
            months = None
            if out_nav.exists() and not force:
                today = _dt.date.today()
                prev_m = (today.replace(day=1) - _dt.timedelta(days=1))
                months = [prev_m.strftime("%Y%m"), today.strftime("%Y%m")]
            nav, done = fetch_fubon_nav_history(months)
            if out_nav.exists():
                nav = pd.concat([pd.read_parquet(out_nav), nav], ignore_index=True)
                nav = nav.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
            out_nav.parent.mkdir(parents=True, exist_ok=True)
            nav.to_parquet(out_nav, index=False)
            res = {"status": "ok" if len(nav) else "empty", "rows": int(len(nav)), "months": len(done),
                   "first": str(nav["date"].iloc[0].date()) if len(nav) else None,
                   "last": str(nav["date"].iloc[-1].date()) if len(nav) else None, "note": "NAV history (PARTIAL: no units)"}
        except Exception as e:  # noqa: BLE001
            log.exception("fubon nav failed")
            res = {"status": "fail", "error": f"{type(e).__name__}: {e}"[:300]}
        record("00885_nav", "fubon", res, t0)
    elif group == "fubon_pcf":
        t0 = time.time()
        out = base / "fubon" / "00885_pcf.parquet"
        qp = base / "fubon" / "00885_pcf_queries.parquet"
        client = FubonPcfClient()
        try:
            res = crawl_fubon_pcf(client, out, qp, start=pcf_start or FUBON_PCF_FIRST_QUERY, end=pcf_end,
                                  force=force, deadline=deadline)
            if with_fx and out.exists():
                res["fx"] = _fubon_fx_step(root, out)
        except Exception as e:  # noqa: BLE001
            log.exception("fubon pcf failed")
            res = {"status": "fail", "error": f"{type(e).__name__}: {e}"[:300], "provider": "fubon_pcf"}
        log.info("fubon pcf: %d HTTP requests this run", client.requests)
        record("00885_pcf", "fubon_pcf", res, t0)
    else:
        raise ValueError(f"unknown group {group!r}")
    summary = {"group": group, "tag": tag, "elapsed_s": round(time.time() - t_start, 1), **stats}
    _append(progress_path, {"event": "run", **summary})
    log.info("summary: %s", summary)
    return summary


# --------------------------------------------------------------------------- verify
def _first_last(df: pd.DataFrame, col: str) -> tuple[str | None, str | None]:
    s = df[col].dropna()
    if not len(s):
        return None, None
    a, b = s.min(), s.max()
    if getattr(a, "tzinfo", None) is not None:
        a, b = a.tz_convert(VN_TZ), b.tz_convert(VN_TZ)
    return str(pd.Timestamp(a).date()), str(pd.Timestamp(b).date())


def verify(root: str | Path = "data_store", *, tag: str | None = None,
           symbols: list[str] | None = None) -> dict:
    root = Path(root)
    base, meta = _paths(root)
    tag = tag or _today_tag()
    rep: dict = {"tag": tag, "vsdc": {}, "foreign_etf": {}, "vaneck": None, "premia": None, "fubon": None}
    syms = symbols or sorted(set(VSDC_SYMBOLS) | {p.stem for p in (base / "vsdc").glob("*.parquet")})
    for sym in syms:
        f = base / "vsdc" / f"{sym}.parquet"
        if not f.exists():
            rep["vsdc"][sym] = {"status": "missing"}
            continue
        df = pd.read_parquet(f)
        by_id = df.sort_values("notice_id")
        pub = by_id["published_ts"]
        mono = bool(pub.dropna().is_monotonic_increasing)
        ok = df[df["parse_ok"]]
        loc = ok["published_ts"].dt.tz_convert(VN_TZ)
        hour = loc.dt.hour + loc.dt.minute / 60
        first, last = _first_last(df, "published_ts")
        entry = {"rows": int(len(df)), "parse_ok": int(len(ok)), "swap": int((df["kind"] == "swap").sum()),
                 "first": first, "last": last,
                 "seq_min": None if ok["seq"].isna().all() else int(ok["seq"].min()),
                 "seq_max": None if ok["seq"].isna().all() else int(ok["seq"].max()),
                 "seq_missing": int((ok["seq"].max() - ok["seq"].min() + 1) - ok["seq"].nunique())
                 if ok["seq"].notna().any() else None,
                 "published_monotonic_by_id": mono,
                 "dup_notice_id": int(df["notice_id"].duplicated().sum()),
                 "dup_seq": int(ok["seq"].dropna().duplicated().sum()),
                 "effective_date_filled": int(ok["effective_date"].notna().sum()),
                 "posted_before_1430": int((hour < 14.5).sum()),
                 "posted_1430_1500": int(((hour >= 14.5) & (hour < 15)).sum()),
                 "posted_after_1500": int((hour >= 15).sum()),
                 "consistency": units_consistency(df),
                 "last_outstanding": None if not len(ok) else int(ok.sort_values("notice_id")["units_outstanding"].iloc[-1]),
                 "usable_from_last": str(usable_from(ok.sort_values("notice_id")["published_ts"].iloc[-1])) if len(ok) else None}
        if sym in VSDC_REF and len(ok):
            r = VSDC_REF[sym]
            last_row = ok.sort_values("notice_id").iloc[-1]
            got = int(last_row["units_outstanding"])
            entry["crosscheck"] = {"ref_date": r["date"], "ref_units": r["units_outstanding"],
                                   "hose_listed": r["hose_listed"], "got_units": got,
                                   "got_effective": str(last_row["effective_date"].date()) if pd.notna(last_row["effective_date"]) else None,
                                   "match_ref": got == r["units_outstanding"],
                                   "vs_hose_pct": round((got / r["hose_listed"] - 1) * 100, 2)}
        rep["vsdc"][sym] = entry
    # ETF foreign flow (SSI) files
    try:
        etfs = etf_symbols_from_listing(root, tag=tag)
    except Exception:  # noqa: BLE001
        etfs = []
    for sym in etfs:
        f = root / SOURCE / "foreign" / f"{sym}.parquet"
        if f.exists():
            df = pd.read_parquet(f, columns=["ts", "buy_vol", "sell_vol"])
            rep["foreign_etf"][sym] = {"rows": int(len(df)),
                                      "first": str(pd.to_datetime(df["ts"].iloc[0], unit="ms").date()),
                                      "last": str(pd.to_datetime(df["ts"].iloc[-1], unit="ms").date()),
                                      "nonzero": int(((df["buy_vol"] > 0) | (df["sell_vol"] > 0)).sum())}
        else:
            rep["foreign_etf"][sym] = {"status": "missing"}
    f = base / "vaneck" / "VNM.parquet"
    if f.exists():
        df = pd.read_parquet(f)
        first, last = _first_last(df, "date")
        rep["vaneck"] = {"rows": int(len(df)), "first": first, "last": last,
                         "dup_date": int(df["date"].duplicated().sum()),
                         "last_nav": float(df["nav"].iloc[-1]), "last_aum": float(df["aum"].iloc[-1]),
                         "last_shares_outstanding": round(float(df["shares_outstanding"].iloc[-1])),
                         "shares_nan": int(df["shares_outstanding"].isna().sum())}
    f = base / "premia" / "2804.parquet"
    if f.exists():
        df = pd.read_parquet(f)
        first, last = _first_last(df, "date")
        rep["premia"] = {"rows": int(len(df)), "first": first, "last": last, "units": "none",
                         "dup_date": int(df["date"].duplicated().sum()), "last_nav_usd": float(df["nav_usd"].iloc[-1])}
    f = base / "fubon" / "00885.parquet"
    fn = base / "fubon" / "00885_nav.parquet"
    fub: dict = {}
    if f.exists():
        df = pd.read_parquet(f)
        first, last = _first_last(df, "date")
        fub["units"] = {"rows": int(len(df)), "first": first, "last": last, "dup_date": int(df["date"].duplicated().sum()),
                        "last_units_outstanding": float(df["units_outstanding"].iloc[-1]), "status": "PARTIAL forward-only"}
    if fn.exists():
        df = pd.read_parquet(fn)
        first, last = _first_last(df, "date")
        fub["nav"] = {"rows": int(len(df)), "first": first, "last": last, "dup_date": int(df["date"].duplicated().sum())}
    fp = base / "fubon" / "00885_pcf.parquet"
    if fp.exists():
        df = pd.read_parquet(fp)
        first, last = _first_last(df, "pcf_date")
        e = {"rows": int(len(df)), "first": first, "last": last, "dup_pcf_date": int(df["pcf_date"].duplicated().sum()),
             "consistency": pcf_consistency(df),
             "last_units_outstanding": int(df["units_outstanding"].iloc[-1]),
             "last_nav_total_twd": float(df["nav_total_twd"].iloc[-1]),
             "aum_vnd_filled": int(df["aum_vnd"].notna().sum()) if "aum_vnd" in df else 0}
        if fn.exists():
            nav_days = set(pd.to_datetime(pd.read_parquet(fn)["date"]).dt.date)
            pcf_days = set(pd.to_datetime(df["pcf_date"]).dt.date)
            lo = pd.Timestamp(first).date() if first else None
            missing = sorted(d for d in nav_days if lo and d > lo and d not in pcf_days)
            e["nav_days_missing_in_pcf"] = {"n": len(missing), "sample": [str(d) for d in missing[:10]]}
        ref = df[df["pcf_date"] == pd.Timestamp(FUBON_PCF_REF["pcf_date"])]
        if len(ref):
            got = int(ref["units_outstanding"].iloc[0])
            e["crosscheck"] = {"ref_date": FUBON_PCF_REF["pcf_date"], "ref_units": FUBON_PCF_REF["units_outstanding"],
                               "got_units": got, "match_ref": got == FUBON_PCF_REF["units_outstanding"]}
        fub["pcf"] = e
    rep["fubon"] = fub or None
    out = meta / f"verify_etf_flow_{tag}.json"
    meta.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=1, default=str))
    log.info("verify -> %s", out)
    return rep


# --------------------------------------------------------------------------- cli
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--group", choices=["vsdc", "etf_foreign", "vaneck", "premia", "fubon", "fubon_pcf"],
                    required=True)
    ap.add_argument("--start", default=None, help="fubon_pcf: first query date YYYY-MM-DD (default 2021-04-15)")
    ap.add_argument("--end", default=None, help="fubon_pcf: last query date (default today)")
    ap.add_argument("--no-fx", action="store_true", help="fubon_pcf: skip the USD/VND + AUM-in-VND step")
    ap.add_argument("--symbols", default=None, help="comma list (vsdc / etf_foreign)")
    ap.add_argument("--max-seconds", type=float, default=None)
    ap.add_argument("--force", action="store_true", help="full recrawl / redo symbols already ok today")
    ap.add_argument("--tag", default=None, help="progress tag (default today YYYYMMDD)")
    ap.add_argument("--refetch-suspect", action="store_true",
                    help="vsdc: re-download rows with failed parse / missing seq / units > 2e9")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    syms = [s.strip().upper() for s in a.symbols.split(",") if s.strip()] if a.symbols else None
    if a.verify:
        rep = verify(a.root, tag=a.tag, symbols=syms)
        for sym, e in rep["vsdc"].items():
            c = e.get("consistency") or {}
            print(f"vsdc {sym:9s} rows={e.get('rows')} ok={e.get('parse_ok')} {e.get('first')}..{e.get('last')} "
                  f"mono={e.get('published_monotonic_by_id')} dup={e.get('dup_notice_id')} "
                  f"consist={c.get('share')} ({c.get('consistent')}/{c.get('steps')}) last_out={e.get('last_outstanding')}")
            for w in c.get("worst", []):
                print("    break", w)
            if "crosscheck" in e:
                print("    crosscheck", e["crosscheck"])
        for k in ("vaneck", "premia", "fubon"):
            print(k, json.dumps(rep[k], default=str, indent=1))
        print("foreign_etf", json.dumps(rep["foreign_etf"], default=str))
        return 0
    s = run(a.root, group=a.group, symbols=syms, max_seconds=a.max_seconds, force=a.force, tag=a.tag,
            refetch_suspect=a.refetch_suspect,
            pcf_start=_dt.date.fromisoformat(a.start) if a.start else None,
            pcf_end=_dt.date.fromisoformat(a.end) if a.end else None, with_fx=not a.no_fx)
    print(json.dumps(s, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
