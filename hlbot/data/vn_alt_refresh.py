"""VN alt-data refresh: daily FOREIGN-investor flows + quarterly FINANCIAL STATEMENTS
for the whole HSX/HNX(/UPCOM) universe -> ``data_store/stock_vn_alt/``.

Sources (verified 2026-09-03, all public, no auth, no order placement)
------------------------------------------------------------------------
foreign  : **SSI iboard** ``statistics/company/stock-price`` (primary). Per day:
           foreignBuy/SellVol/ValTotal, foreignCurrentRoom, matched/deal split. Foreign
           fields populated from **2008-01-02** (rows before exist with zeros -> dropped
           via ``FOREIGN_START``). Query MUST be date-windowed (``WINDOW_YEARS``): deep
           ``page`` offsets and pre-2008 windows hit a ~30 s server timeout that returns
           ``total: 0`` (indistinguishable from a real gap except by elapsed time ->
           ``_is_timeout``). Known SSI holes (same as price store): STB 2010-2020, VND
           (HSX) partial, delisted codes mostly absent.
           **VNDirect finfo** ``v4/foreigns`` (2018-08-30 -> today, incl. today's intraday
           partial row -> dropped) patches dates missing from SSI (``provider`` column).
           Cross-check HPG 2024Q1: 59/59 sessions, vol identical on most days, max diff
           1.27 M shares on a put-through day (deal inclusion differs).
financials: **VNDirect finfo** ``v4/financial_statements`` (primary) — long format
           (itemCode, modelType, fiscalDate, numericValue, createdDate). Quarterly from
           ~2001 (VNM income 2004Q4, HPG 2007Q1, VCB 2008Q2, SSI 2006Q4); one request
           (``size=50000``, ~1-3 MB, ~1.5 s) per symbol. Item dictionary from
           ``v4/financial_models`` (cached to ``_meta/vnd_items.csv``). Model families:
           NON_FINANCE 1/2/3 (TT202/2014), BANK 101/102/103, SECURITIES 89/90/91,
           INSURANCE 411/412/413 (+ legacy 11/12/13, 111/.., 201/..). Values in VND.
           ``created_date`` = VNDirect load date: a usable publish-date proxy only for
           periods loaded live (VNM: 2018Q1 -> now; older periods carry the backfill
           stamps 2015-07-18 / 2019-12-01 -> NOT point-in-time).
           **VCI iq-insight** ``v1/company/<sym>/financial-statement?section=..`` gives
           ``publicDate`` per quarter (2018Q1 -> now, true PIT) -> ``publish_date`` column
           + ``publish_dates.parquet``; ``statistics-financial`` gives the quarterly
           ratio table (pe/pb/roe/... 2018Q1 -> now) -> ``ratio.parquet``. iq host is
           NOT the throttled gap-chart host; ~0.1-0.5 s/request, still paced by
           ``VCI_SLEEP`` and backed off on errors.
Rejected : vnstock community wrapper (4-period cap), TCBS (Cloudflare challenge),
           Fireant (bearer), CafeF (HTML paging), KBS (no history).

Layout
------
``stock_vn_alt/foreign/<SYM>.parquet``: ts (ms, UTC-midnight of trade date), buy_vol,
sell_vol, net_vol, buy_val, sell_val, net_val, room (current foreign room, shares),
room_total (VND only), buy_vol_deal, sell_vol_deal, buy_val_deal, sell_val_deal (SSI
only), provider.
``stock_vn_alt/financials/<SYM>/{balance,income,cashflow}.parquet``: one row per period
(``period`` yyyyQn, ``fiscal_date``, ``model_type``, ``created_date``, ``modified_date``,
``publish_date``) + one column per item (snake_case English, ``_<code>`` suffix on
duplicates; dictionary in ``_meta/vnd_items.csv``).
``.../ratio.parquet`` (VCI, period + snake_case ratios) and ``.../publish_dates.parquet``.
``_meta/<group>_<tag>.jsonl`` per-symbol progress (resumable), ``_meta/manifest.jsonl``
provenance, ``_meta/verify_<group>_<tag>.json``.

Re-run
------
    .venv/bin/python -m hlbot.data.vn_alt_refresh --group foreign    --exchanges HSX,HNX
    .venv/bin/python -m hlbot.data.vn_alt_refresh --group financials --exchanges HSX,HNX
    .venv/bin/python -m hlbot.data.vn_alt_refresh --group foreign --verify
Resumable per (group, tag=today): symbols already ``ok`` are skipped unless ``--force``.
``--max-seconds`` stops early (rerun to continue). ``--symbols VNM,FPT`` ad-hoc.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import logging
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger("hlbot.data.vn_alt_refresh")

# --------------------------------------------------------------------------- constants
SOURCE = "stock_vn_alt"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"

SSI_URL = "https://iboard-api.ssi.com.vn/statistics/company/stock-price"
SSI_HEADERS = {"Referer": "https://iboard.ssi.com.vn/", "Origin": "https://iboard.ssi.com.vn",
               "User-Agent": UA, "Accept": "application/json"}
SSI_TIMEOUT = 12          # server-side query timeout is ~30 s -> returns total 0; healthy
                          # windows answer in 0.5-3 s, so cut the wait at 12 s and retry
SSI_TIMEOUT_ELAPSED = 8   # 0 rows AND elapsed > this  => treat as timeout, retry
WINDOW_YEARS = 3          # ~750 sessions per window < pageSize 1000
FOREIGN_FIRST_YEAR = 2006
FOREIGN_START = pd.Timestamp("2008-01-01")  # SSI foreign fields are zero before this

VND_HEADERS = {"User-Agent": UA, "Accept": "application/json"}
VND_FS_URL = "https://api-finfo.vndirect.com.vn/v4/financial_statements"
VND_MODELS_URL = "https://api-finfo.vndirect.com.vn/v4/financial_models"
VND_FOREIGN_URL = "https://api-finfo.vndirect.com.vn/v4/foreigns"
VND_TIMEOUT = 120

VCI_IQ = "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company"
VCI_HEADERS = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
               "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn"}
VCI_SLEEP = 0.25
VCI_TIMEOUT = 30
VCI_SECTIONS = ("BALANCE_SHEET", "INCOME_STATEMENT", "CASH_FLOW")

# VNDirect modelType -> statement family (all company forms)
FAMILY = {}
for _mt in (1, 11, 101, 111, 89, 201, 211, 411):
    FAMILY[_mt] = "balance"
for _mt in (2, 12, 102, 112, 90, 202, 412):
    FAMILY[_mt] = "income"
for _mt in (3, 13, 103, 113, 91, 203, 413):
    FAMILY[_mt] = "cashflow"

EXCHANGE_ORDER = ["HSX", "HNX", "UPCOM", "DELISTED"]
VERIFY_SYMBOLS = ["VNM", "FPT", "HPG", "VCB", "SSI"]


# --------------------------------------------------------------------------- helpers
def _today_tag(now: _dt.date | None = None) -> str:
    return (now or _dt.date.today()).strftime("%Y%m%d")


def _snake(s: str) -> str:
    s = re.sub(r"[^0-9A-Za-z]+", "_", str(s).strip()).strip("_").lower()
    s = re.sub(r"_+", "_", s)
    if not s:
        return "item"
    if s[0].isdigit():
        s = "n_" + s
    return s


def _to_ms(d: pd.Series) -> pd.Series:
    return (d.dt.tz_localize(None).astype("int64") // 10**6).astype("int64")


def _period(fd: pd.Series) -> pd.Series:
    fd = pd.to_datetime(fd)
    return fd.dt.year.astype(str) + "Q" + fd.dt.quarter.astype(str)


def _read_progress(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                e = json.loads(line)
                if "symbol" in e:
                    out[e["symbol"]] = e
    return out


def _append(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(entry, default=str) + "\n")


def _get_json(sess: requests.Session, url: str, *, params: dict | None, timeout: float,
              retries: int = 2, backoff: float = 15.0) -> tuple[dict | list | None, float]:
    """GET -> (json, elapsed). Retries on transport errors / non-200 / non-JSON.
    Returns (None, elapsed) after exhausting retries."""
    t0 = time.time()
    for attempt in range(retries + 1):
        try:
            r = sess.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json(), time.time() - t0
            log.warning("%s -> HTTP %s (attempt %d)", url, r.status_code, attempt)
        except (requests.RequestException, ValueError) as e:  # noqa: PERF203
            log.warning("%s -> %s (attempt %d)", url, type(e).__name__, attempt)
        if attempt < retries:
            time.sleep(backoff * (attempt + 1))
    return None, time.time() - t0


# --------------------------------------------------------------------------- universe
def load_listing(root: Path, *, tag: str) -> pd.DataFrame:
    """Reuse the price store's cached VCI listing (``stock_vn/_meta/listing_<tag>.csv``);
    falls back to the newest cached listing, then to a fresh vnstock fetch."""
    from .vn_refresh import load_listing as _ll
    meta = root / "stock_vn" / "_meta"
    if not (meta / f"listing_{tag}.csv").exists():
        cands = sorted(meta.glob("listing_*.csv"))
        if cands:
            log.info("listing: using cached %s", cands[-1].name)
            return pd.read_csv(cands[-1])
    return _ll(meta, tag=tag)


def build_universe(listing: pd.DataFrame, exchanges: list[str],
                   types: tuple[str, ...] | list[str] = ("STOCK",)) -> list[dict]:
    """Listing types: STOCK (default); ``types=("ETF",)`` for listed ETFs (vn_etf_flow)."""
    df = listing[listing["type"].isin(list(types)) & listing["exchange"].isin(exchanges)].copy()
    df = df[df["symbol"].map(lambda s: isinstance(s, str) and 2 <= len(s) <= 12
                             and s.isalnum() and s.isupper())]
    df["_o"] = df["exchange"].map({e: i for i, e in enumerate(EXCHANGE_ORDER)}).fillna(99)
    df = df.sort_values(["_o", "symbol"]).drop_duplicates("symbol")
    return [{"symbol": s, "exchange": e} for s, e in zip(df["symbol"], df["exchange"])]


# --------------------------------------------------------------------------- foreign
def _windows(first_year: int, today: _dt.date, window_years: int = WINDOW_YEARS) -> list[tuple[str, str]]:
    out = []
    y = first_year
    while y <= today.year:
        y2 = min(y + window_years - 1, today.year)
        end = today if y2 == today.year else _dt.date(y2, 12, 31)
        out.append((f"01/01/{y}", end.strftime("%d/%m/%Y")))
        y = y2 + 1
    return out


def _is_timeout(rows: int, elapsed: float) -> bool:
    return rows == 0 and elapsed > SSI_TIMEOUT_ELAPSED


_SSI_COLS = {
    "foreignBuyVolTotal": "buy_vol", "foreignSellVolTotal": "sell_vol",
    "foreignBuyValTotal": "buy_val", "foreignSellValTotal": "sell_val",
    "foreignCurrentRoom": "room", "foreignBuyVolDeal": "buy_vol_deal",
    "foreignSellVolDeal": "sell_vol_deal", "foreignBuyValDeal": "buy_val_deal",
    "foreignSellValDeal": "sell_val_deal",
}


def first_price_year(root: Path, sym: str) -> int | None:
    """Listing year from the price store (``stock_vn/<SYM>/1d/YYYYMM.parquet``); windows
    before it are empty on SSI and each empty window costs a ~30 s server timeout."""
    d = root / "stock_vn" / sym / "1d"
    if not d.is_dir():
        return None
    files = sorted(p.name for p in d.glob("??????.parquet"))
    return int(files[0][:4]) if files else None


def fetch_foreign_ssi(sess: requests.Session, sym: str, *, today: _dt.date,
                      retries: int = 2, first_year: int | None = None,
                      window_years: int = WINDOW_YEARS) -> tuple[pd.DataFrame, dict]:
    """All SSI daily rows for ``sym`` over date windows. Returns (frame, meta) with
    meta['timeouts'] = windows still empty after retries (unknown: gap or timeout)."""
    frames: list[pd.DataFrame] = []
    timeouts: list[str] = []
    for f, t in _windows(max(FOREIGN_FIRST_YEAR, first_year or 0), today, window_years):
        page, got = 1, None
        while True:
            for attempt in range(retries + 1):
                t0 = time.time()
                js, _ = _get_json(sess, SSI_URL, params=dict(symbol=sym, page=page, pageSize=1000,
                                                             fromDate=f, toDate=t),
                                  timeout=SSI_TIMEOUT, retries=0)
                data = (js or {}).get("data") or []
                if _is_timeout(len(data), time.time() - t0) or js is None:
                    log.info("ssi %s %s..%s p%d timeout (attempt %d)", sym, f, t, page, attempt)
                    time.sleep(3)
                    continue
                break
            else:
                timeouts.append(f"{f}..{t}")
                data = []
            if data:
                frames.append(pd.DataFrame(data))
            total = int(((js or {}).get("paging") or {}).get("total") or 0)
            got = (got or 0) + len(data)
            if not data or got >= total:
                break
            page += 1
    if not frames:
        return pd.DataFrame(), {"timeouts": timeouts}
    raw = pd.concat(frames, ignore_index=True)
    d = pd.to_datetime(raw["tradingDate"], format="%d/%m/%Y %H:%M:%S", errors="coerce")
    out = pd.DataFrame({"ts": _to_ms(d)})
    for src, dst in _SSI_COLS.items():
        out[dst] = pd.to_numeric(raw[src], errors="coerce") if src in raw else float("nan")
    out["net_vol"] = out["buy_vol"] - out["sell_vol"]
    out["net_val"] = out["buy_val"] - out["sell_val"]
    out["room_total"] = float("nan")
    out["provider"] = "ssi"
    out = out[d >= FOREIGN_START].dropna(subset=["ts"])
    out = out.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    return out, {"timeouts": timeouts}


def fetch_foreign_vnd(sess: requests.Session, sym: str, *, today: _dt.date) -> pd.DataFrame:
    js, _ = _get_json(sess, VND_FOREIGN_URL, params={"q": f"code:{sym}", "size": 10000,
                                                     "sort": "tradingDate:asc"}, timeout=VND_TIMEOUT)
    data = (js or {}).get("data") or []
    if not data:
        return pd.DataFrame()
    raw = pd.DataFrame(data)
    d = pd.to_datetime(raw["tradingDate"], errors="coerce")
    out = pd.DataFrame({"ts": _to_ms(d)})
    for src, dst in (("buyVol", "buy_vol"), ("sellVol", "sell_vol"), ("netVol", "net_vol"),
                     ("buyVal", "buy_val"), ("sellVal", "sell_val"), ("netVal", "net_val"),
                     ("currentRoom", "room"), ("totalRoom", "room_total")):
        out[dst] = pd.to_numeric(raw.get(src), errors="coerce")
    for c in ("buy_vol_deal", "sell_vol_deal", "buy_val_deal", "sell_val_deal"):
        out[c] = float("nan")
    out["provider"] = "vnd"
    # today's row is an intraday partial -> drop
    out = out[d.dt.date < today].dropna(subset=["ts"])
    return out.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


FOREIGN_COLUMNS = ["ts", "buy_vol", "sell_vol", "net_vol", "buy_val", "sell_val", "net_val",
                   "room", "room_total", "buy_vol_deal", "sell_vol_deal", "buy_val_deal",
                   "sell_val_deal", "provider"]


def merge_foreign(ssi: pd.DataFrame, vnd: pd.DataFrame) -> pd.DataFrame:
    parts = [p for p in (ssi, vnd) if len(p)]
    if not parts:
        return pd.DataFrame(columns=FOREIGN_COLUMNS)
    df = pd.concat(parts, ignore_index=True)
    # SSI wins on overlapping dates; VND fills SSI holes
    df["_p"] = df["provider"].map({"ssi": 0, "vnd": 1})
    df = df.sort_values(["ts", "_p"]).drop_duplicates("ts", keep="first")
    df = df.drop(columns="_p").sort_values("ts").reset_index(drop=True)
    return df[FOREIGN_COLUMNS]


# --------------------------------------------------------------------------- financials
def load_items(sess: requests.Session, meta_dir: Path) -> pd.DataFrame:
    """VNDirect item dictionary (model_type, item_code, column, en, vi, level, order),
    cached to ``_meta/vnd_items.csv``. Column names: snake_case English, ``_<code>``
    suffix when the English name repeats inside the same model."""
    path = meta_dir / "vnd_items.csv"
    if path.exists():
        return pd.read_csv(path)
    js, _ = _get_json(sess, VND_MODELS_URL, params={"size": 5000}, timeout=300, retries=3, backoff=30)
    data = (js or {}).get("data") or []
    if not data:
        raise RuntimeError("VNDirect financial_models: empty response")
    fm = pd.DataFrame(data)
    fm = fm.rename(columns={"modelType": "model_type", "modelTypeName": "model_name",
                            "companyForm": "company_form", "itemCode": "item_code",
                            "itemEnName": "en", "itemVnName": "vi", "displayLevel": "level",
                            "displayOrder": "order"})
    fm["model_type"] = fm["model_type"].astype(int)
    fm["item_code"] = fm["item_code"].astype(int)
    fm["family"] = fm["model_type"].map(FAMILY)
    fm["en"] = fm["en"].fillna("").astype(str).str.strip()
    fm["vi"] = fm["vi"].fillna("").astype(str).str.strip()
    base = fm.apply(lambda r: _snake(r["en"] or r["vi"] or f"item_{r['item_code']}"), axis=1)
    fm["column"] = base
    dup = fm.duplicated(["model_type", "column"], keep=False)
    fm.loc[dup, "column"] = fm.loc[dup, "column"] + "_" + fm.loc[dup, "item_code"].astype(str)
    fm = fm[["model_type", "model_name", "company_form", "family", "item_code", "column",
             "en", "vi", "level", "order", "note"]].sort_values(["model_type", "order"])
    meta_dir.mkdir(parents=True, exist_ok=True)
    fm.to_csv(path, index=False)
    log.info("vnd items: %d rows, %d models -> %s", len(fm), fm.model_type.nunique(), path)
    return fm


def fetch_fs_vnd(sess: requests.Session, sym: str) -> pd.DataFrame:
    js, _ = _get_json(sess, VND_FS_URL, params={"q": f"code:{sym}~reportType:QUARTER",
                                                "size": 50000}, timeout=VND_TIMEOUT)
    data = (js or {}).get("data") or []
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    total = int((js or {}).get("totalElements") or len(df))
    if total > len(df):
        log.warning("vnd fs %s: %d of %d rows (size cap)", sym, len(df), total)
    df["model_type"] = df["modelType"].astype(int)
    df["item_code"] = df["itemCode"].astype(int)
    fd = pd.to_datetime(df["fiscalDate"], errors="coerce")
    df = df[fd.notna() & fd.dt.is_quarter_end].copy()  # drops '2001-01-01' placeholders
    df["fiscal_date"] = pd.to_datetime(df["fiscalDate"])
    df["period"] = _period(df["fiscal_date"])
    df["value"] = pd.to_numeric(df["numericValue"], errors="coerce")
    df["created_date"] = pd.to_datetime(df["createdDate"], errors="coerce")
    df["modified_date"] = pd.to_datetime(df["modifiedDate"], errors="coerce")
    return df[["model_type", "item_code", "period", "fiscal_date", "value", "created_date",
               "modified_date"]]


def pivot_statement(long: pd.DataFrame, items: pd.DataFrame, family: str) -> pd.DataFrame:
    """Wide frame for one statement family: one row per period, item columns by dictionary.
    If a symbol switched model_type over time (form change), the most recent model's
    naming wins and older periods are mapped through the shared item codes."""
    sub = long[long["model_type"].map(FAMILY) == family]
    if sub.empty:
        return pd.DataFrame()
    # choose one model_type per period (max = newest template) to avoid double rows
    mt_per_period = sub.groupby("period")["model_type"].max()
    sub = sub[sub["model_type"] == sub["period"].map(mt_per_period)]
    main_mt = int(sub.loc[sub["fiscal_date"].idxmax(), "model_type"])
    names = items[items["model_type"] == main_mt].set_index("item_code")["column"].to_dict()
    # codes not in the main model's dictionary -> any model naming, else item_<code>
    other = items.drop_duplicates("item_code").set_index("item_code")["column"].to_dict()
    sub = sub.drop_duplicates(["period", "item_code"], keep="last")
    wide = sub.pivot(index="period", columns="item_code", values="value")
    wide.columns = [names.get(c) or other.get(c) or f"item_{c}" for c in wide.columns]
    # de-dup columns if two codes mapped to the same name
    seen: dict[str, int] = {}
    cols = []
    for c in wide.columns:
        if c in seen:
            seen[c] += 1
            c = f"{c}_{seen[c]}"
        else:
            seen[c] = 0
        cols.append(c)
    wide.columns = cols
    head = sub.groupby("period").agg(fiscal_date=("fiscal_date", "first"),
                                     model_type=("model_type", "first"),
                                     created_date=("created_date", "min"),
                                     modified_date=("modified_date", "max"))
    out = head.join(wide).reset_index().sort_values("fiscal_date").reset_index(drop=True)
    return out


def fetch_vci_publish_dates(sess: requests.Session, sym: str) -> pd.DataFrame:
    """VCI iq financial-statement quarters -> (period, publish_date, vci_create_date,
    vci_update_date, section). Union over the 3 sections (same dates in practice)."""
    rows = []
    for sec in VCI_SECTIONS:
        js, _ = _get_json(sess, f"{VCI_IQ}/{sym}/financial-statement", params={"section": sec},
                          timeout=VCI_TIMEOUT, retries=2, backoff=30)
        time.sleep(VCI_SLEEP)
        q = ((js or {}).get("data") or {}).get("quarters") or []
        for r in q:
            y, n = r.get("yearReport"), r.get("lengthReport")
            if y is None or n not in (1, 2, 3, 4):
                continue
            rows.append({"period": f"{int(y)}Q{int(n)}", "publish_date": r.get("publicDate"),
                         "vci_create_date": r.get("createDate"), "vci_update_date": r.get("updateDate"),
                         "section": sec})
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    for c in ("publish_date", "vci_create_date", "vci_update_date"):
        df[c] = pd.to_datetime(df[c], errors="coerce")
    # one row per period: earliest publish date seen across sections
    df = (df.sort_values(["period", "publish_date"]).groupby("period", as_index=False)
            .agg(publish_date=("publish_date", "min"), vci_create_date=("vci_create_date", "min"),
                 vci_update_date=("vci_update_date", "max"), sections=("section", "nunique")))
    return df


def fetch_vci_ratio(sess: requests.Session, sym: str) -> pd.DataFrame:
    js, _ = _get_json(sess, f"{VCI_IQ}/{sym}/statistics-financial", params=None,
                      timeout=VCI_TIMEOUT, retries=2, backoff=30)
    time.sleep(VCI_SLEEP)
    data = (js or {}).get("data") or []
    if not isinstance(data, list) or not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    if "year" not in df or "quarter" not in df:
        return pd.DataFrame()
    df = df[df["quarter"].isin([1, 2, 3, 4])].copy()  # quarter 5 = annual row
    df["period"] = df["year"].astype(int).astype(str) + "Q" + df["quarter"].astype(int).astype(str)
    drop = [c for c in ("ratioTTMId", "ratioYearId", "organCode", "yearReport") if c in df]
    df = df.drop(columns=drop)
    df.columns = [_snake(c) if c != "period" else c for c in df.columns]
    front = ["period", "year", "quarter", "ratio_type"]
    cols = [c for c in front if c in df] + [c for c in df.columns if c not in front]
    return df[cols].sort_values(["year", "quarter"]).reset_index(drop=True)


# --------------------------------------------------------------------------- run
def run(root: str | Path = "data_store", *, group: str, exchanges: list[str],
        symbols: list[str] | None = None, max_seconds: float | None = None,
        force: bool = False, tag: str | None = None, with_vci: bool = True,
        types: tuple[str, ...] | list[str] = ("STOCK",), window_years: int = WINDOW_YEARS) -> dict:
    root = Path(root)
    base = root / SOURCE
    meta = base / "_meta"
    meta.mkdir(parents=True, exist_ok=True)
    tag = tag or _today_tag()
    today = _dt.date.today()
    progress_path = meta / f"{group}_{tag}.jsonl"
    prev = _read_progress(progress_path)

    if symbols:
        listing = load_listing(root, tag=tag)
        ex = listing.set_index("symbol")["exchange"].to_dict()
        jobs = [{"symbol": s, "exchange": ex.get(s, "?")} for s in symbols]
    else:
        jobs = build_universe(load_listing(root, tag=tag), exchanges, types)

    sess_ssi = requests.Session()
    sess_ssi.headers.update(SSI_HEADERS)
    sess_vnd = requests.Session()
    sess_vnd.headers.update(VND_HEADERS)
    sess_vci = requests.Session()
    sess_vci.headers.update(VCI_HEADERS)
    items = load_items(sess_vnd, meta) if group == "financials" else None

    t_start = time.time()
    stats = {"ok": 0, "empty": 0, "fail": 0, "skipped": 0, "partial": 0}
    stopped_early = False
    for i, job in enumerate(jobs):
        sym = job["symbol"]
        p = prev.get(sym)
        if p and not force and p.get("status") in ("ok", "empty"):
            stats["skipped"] += 1
            continue
        if max_seconds is not None and time.time() - t_start > max_seconds:
            stopped_early = True
            break
        t0 = time.time()
        entry = {"symbol": sym, "exchange": job["exchange"], "group": group, "tag": tag,
                 "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
        try:
            if group == "foreign":
                ssi, m = fetch_foreign_ssi(sess_ssi, sym, today=today,
                                           first_year=first_price_year(root, sym),
                                           window_years=window_years)
                vnd = fetch_foreign_vnd(sess_vnd, sym, today=today)
                df = merge_foreign(ssi, vnd)
                entry.update(rows=int(len(df)), rows_ssi=int(len(ssi)), rows_vnd=int(len(vnd)),
                             first_price_year=first_price_year(root, sym),
                             rows_vnd_used=int((df["provider"] == "vnd").sum()) if len(df) else 0,
                             ssi_timeouts=m["timeouts"])
                if len(df):
                    out = base / "foreign" / f"{sym}.parquet"
                    out.parent.mkdir(parents=True, exist_ok=True)
                    df.to_parquet(out, index=False)
                    first = pd.to_datetime(df["ts"].iloc[0], unit="ms").date()
                    last = pd.to_datetime(df["ts"].iloc[-1], unit="ms").date()
                    entry.update(status="ok", first=str(first), last=str(last))
                    if m["timeouts"]:
                        entry["status"] = "partial"
                else:
                    entry["status"] = "fail" if m["timeouts"] else "empty"
            elif group == "financials":
                long = fetch_fs_vnd(sess_vnd, sym)
                out_dir = base / "financials" / sym
                written = {}
                if len(long):
                    out_dir.mkdir(parents=True, exist_ok=True)
                    pub = fetch_vci_publish_dates(sess_vci, sym) if with_vci else pd.DataFrame()
                    for fam in ("balance", "income", "cashflow"):
                        wide = pivot_statement(long, items, fam)
                        if wide.empty:
                            continue
                        if len(pub):
                            wide = wide.merge(pub[["period", "publish_date"]], on="period", how="left")
                        else:
                            wide["publish_date"] = pd.NaT
                        # metadata first
                        front = ["period", "fiscal_date", "model_type", "created_date",
                                 "modified_date", "publish_date"]
                        wide = wide[front + [c for c in wide.columns if c not in front]]
                        wide.to_parquet(out_dir / f"{fam}.parquet", index=False)
                        written[fam] = {"periods": int(len(wide)), "first": wide["period"].iloc[0],
                                        "last": wide["period"].iloc[-1],
                                        "pub_n": int(wide["publish_date"].notna().sum())}
                    if len(pub):
                        pub.to_parquet(out_dir / "publish_dates.parquet", index=False)
                        written["publish_dates"] = {"periods": int(len(pub)),
                                                    "first": pub["period"].min(),
                                                    "last": pub["period"].max()}
                    if with_vci:
                        ratio = fetch_vci_ratio(sess_vci, sym)
                        if len(ratio):
                            ratio.to_parquet(out_dir / "ratio.parquet", index=False)
                            written["ratio"] = {"periods": int(len(ratio)),
                                                "first": ratio["period"].iloc[0],
                                                "last": ratio["period"].iloc[-1]}
                    entry.update(status="ok", rows_long=int(len(long)),
                                 model_types=sorted(long["model_type"].unique().tolist()),
                                 files=written)
                    if with_vci and ("ratio" not in written or "publish_dates" not in written):
                        entry["status"] = "partial"  # VND ok, VCI part missing (rerun w/ --force)
                else:
                    entry.update(status="empty", rows_long=0)
            else:
                raise ValueError(f"unknown group {group!r}")
        except BaseException as e:  # vnai raises SystemExit on quota; keep going
            if isinstance(e, KeyboardInterrupt):
                raise
            log.exception("%s %s failed", group, sym)
            entry.update(status="fail", error=f"{type(e).__name__}: {e}"[:300])
        entry["secs"] = round(time.time() - t0, 2)
        _append(progress_path, entry)
        _append(meta / "manifest.jsonl", {k: entry[k] for k in entry if k != "files"} | {"files": entry.get("files")})
        stats[entry["status"]] = stats.get(entry["status"], 0) + 1
        log.info("[%d/%d] %s %s %s %.1fs", i + 1, len(jobs), sym, group, entry["status"], entry["secs"])
    summary = {"group": group, "tag": tag, "jobs": len(jobs), "stopped_early": stopped_early,
               "elapsed_s": round(time.time() - t_start, 1), **stats}
    _append(progress_path, {"event": "run", **summary})
    log.info("summary: %s", summary)
    return summary


# --------------------------------------------------------------------------- verify
def verify(root: str | Path = "data_store", *, group: str, tag: str | None = None,
           exchanges: list[str] | None = None) -> dict:
    root = Path(root)
    base = root / SOURCE
    meta = base / "_meta"
    tag = tag or _today_tag()
    listing = load_listing(root, tag=tag)
    uni = build_universe(listing, exchanges or ["HSX", "HNX"])
    want = [j["symbol"] for j in uni]
    exch = {j["symbol"]: j["exchange"] for j in uni}
    rep: dict = {"group": group, "tag": tag, "universe": len(want)}
    if group == "foreign":
        have, by_year, missing, partial = {}, {}, [], []
        prog = _read_progress(meta / f"foreign_{tag}.jsonl")
        for s in want:
            f = base / "foreign" / f"{s}.parquet"
            if not f.exists():
                missing.append(s)
                continue
            df = pd.read_parquet(f, columns=["ts", "buy_vol", "sell_vol", "provider"])
            yrs = pd.to_datetime(df["ts"], unit="ms").dt.year
            for y in yrs.unique():
                by_year[int(y)] = by_year.get(int(y), 0) + 1
            have[s] = {"rows": int(len(df)), "first": str(pd.to_datetime(df["ts"].iloc[0], unit="ms").date()),
                       "last": str(pd.to_datetime(df["ts"].iloc[-1], unit="ms").date()),
                       "vnd_rows": int((df["provider"] == "vnd").sum())}
            if prog.get(s, {}).get("ssi_timeouts"):
                partial.append(s)
        rep.update(symbols_with_data=len(have), missing=missing,
                   missing_by_exchange={e: sum(1 for s in missing if exch[s] == e) for e in set(exch.values())},
                   partial_ssi_timeouts=partial,
                   symbols_by_year=dict(sorted(by_year.items())),
                   sample={s: have.get(s) for s in VERIFY_SYMBOLS})
        # spot values for the sample (last full session)
        spot = {}
        for s in VERIFY_SYMBOLS:
            f = base / "foreign" / f"{s}.parquet"
            if f.exists():
                df = pd.read_parquet(f)
                r = df.iloc[-1]
                spot[s] = {"date": str(pd.to_datetime(r.ts, unit="ms").date()),
                           **{c: (None if pd.isna(r[c]) else float(r[c])) for c in
                              ("buy_vol", "sell_vol", "net_vol", "buy_val", "sell_val", "net_val", "room")}}
        rep["spot_last_session"] = spot
    elif group == "financials":
        have, missing, by_year, pub_year = {}, [], {}, {}
        for s in want:
            d = base / "financials" / s
            if not (d / "income.parquet").exists():
                missing.append(s)
                continue
            inc = pd.read_parquet(d / "income.parquet", columns=["period", "publish_date", "created_date"])
            for p in inc["period"]:
                by_year[int(p[:4])] = by_year.get(int(p[:4]), 0) + 1
            for p in inc.loc[inc["publish_date"].notna(), "period"]:
                pub_year[int(p[:4])] = pub_year.get(int(p[:4]), 0) + 1
            have[s] = {"periods": int(len(inc)), "first": inc["period"].iloc[0], "last": inc["period"].iloc[-1],
                       "with_publish_date": int(inc["publish_date"].notna().sum()),
                       "ratio": (d / "ratio.parquet").exists()}
        rep.update(symbols_with_data=len(have), missing=missing,
                   missing_by_exchange={e: sum(1 for s in missing if exch[s] == e) for e in set(exch.values())},
                   symbol_periods_by_year=dict(sorted(by_year.items())),
                   symbol_periods_with_publish_date_by_year=dict(sorted(pub_year.items())),
                   no_ratio=[s for s, h in have.items() if not h["ratio"]][:50],
                   sample={s: have.get(s) for s in VERIFY_SYMBOLS})
    rep["symbol_periods_by_year"] = rep.get("symbol_periods_by_year")
    out = meta / f"verify_{group}_{tag}.json"
    out.write_text(json.dumps(rep, indent=1, default=str))
    log.info("verify -> %s", out)
    return rep


# --------------------------------------------------------------------------- cli
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--group", choices=["foreign", "financials"], required=True)
    ap.add_argument("--exchanges", default="HSX,HNX", help="comma list of HSX,HNX,UPCOM,DELISTED")
    ap.add_argument("--types", default="STOCK", help="listing types, e.g. STOCK or ETF")
    ap.add_argument("--window-years", type=int, default=WINDOW_YEARS,
                    help="SSI query window (ETFs: use 2, 3-year windows time out)")
    ap.add_argument("--symbols", default=None, help="comma list (ad-hoc, ignores --exchanges)")
    ap.add_argument("--max-seconds", type=float, default=None)
    ap.add_argument("--force", action="store_true", help="redo symbols already ok/empty today")
    ap.add_argument("--tag", default=None, help="progress tag (default today YYYYMMDD)")
    ap.add_argument("--no-vci", action="store_true", help="financials: skip VCI publish dates + ratio")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ex = [e.strip().upper() for e in a.exchanges.split(",") if e.strip()]
    if a.verify:
        rep = verify(a.root, group=a.group, tag=a.tag, exchanges=ex)
        print(json.dumps({k: v for k, v in rep.items() if k not in ("missing",)}, indent=1, default=str))
        print("missing:", len(rep.get("missing", [])), rep.get("missing", [])[:40])
        return 0
    syms = [s.strip().upper() for s in a.symbols.split(",")] if a.symbols else None
    types = tuple(t.strip().upper() for t in a.types.split(",") if t.strip())
    s = run(a.root, group=a.group, exchanges=ex, symbols=syms, max_seconds=a.max_seconds,
            force=a.force, tag=a.tag, with_vci=not a.no_vci, types=types, window_years=a.window_years)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
