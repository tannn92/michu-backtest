"""Historical capped free-float weights of HOSE indices (VN30 / VNDIAMOND / VNFINLEAD ...) from
the official review PDFs -> ``data_store/stock_vn/_meta/index_weights.csv``.

Source: HOSE "Danh sách / Cập nhật thông tin cổ phiếu thành phần HOSE-Index" PDFs (mirrors on
static2.vietstock.vn, cmsv5.fiingroup.vn, staticfile.hsx.vn; broker reprints "Nguồn: HOSE").
Each row gives, per constituent, the shares used for the index (KLLH tính chỉ số), the rounded
free-float % and the cap factor % (VNDIAMOND also FOL cap % and liquidity cap %). The weight at
the effective date is reconstructed as

    w_i = P_i * KLLH_i * ff_i * cap_i / sum_j(...)

with P_i the UNADJUSTED close (SSI iboard ``closePrice``; the price store is split/dividend
adjusted and must not be used) on the last session before the effective date (``price_date``),
i.e. the price the index provider itself re-bases on. A second set (``weight_announce``) uses
the close of the announcement day = the first PIT-usable weight.

Layout of the raw material: ``_meta/index_weights_src/`` holds the PDFs, ``manifest.json``
(one entry per PDF: file, source_url, review_period, announce_date, effective_date, kind) and
``raw_close_cache.parquet`` (SSI raw closes used, so a rebuild is offline).

Re-run
------
    .venv/bin/python -m hlbot.data.vn_index_weights --build            # manifest -> csv
    .venv/bin/python -m hlbot.data.vn_index_weights --parse some.pdf   # debug one PDF
"""
from __future__ import annotations

import argparse
import datetime as _dt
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

log = logging.getLogger("hlbot.data.vn_index_weights")

META = Path("data_store") / "stock_vn" / "_meta"
SRC_DIR = "index_weights_src"
OUT_CSV = "index_weights.csv"
RESERVE_CSV = "index_weights_reserve.csv"
CACHE = "raw_close_cache.parquet"

SSI_URL = "https://iboard-api.ssi.com.vn/statistics/company/stock-price"
SSI_HEADERS = {"Referer": "https://iboard.ssi.com.vn/", "Origin": "https://iboard.ssi.com.vn",
               "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
SSI_SLEEP = 1.0
CAFEF_URL = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx"   # dates mm/dd/yyyy!
CAFEF_HEADERS = {"User-Agent": SSI_HEADERS["User-Agent"], "Referer": "https://cafef.vn/du-lieu/lich-su-giao-dich-vnm-1.chn"}

# per-name / sector caps by index (for the sanity check)
NAME_CAP = {"VN30": 0.10, "VNDIAMOND": 0.15, "VNFINLEAD": 0.15, "VN100": 0.10, "VNMIDCAP": 0.10, "VNSMALLCAP": 0.10}

# --------------------------------------------------------------------------- PDF text -> rows
INDEX_TOKENS = [
    (re.compile(r"VN\s?30\b"), "VN30"),
    (re.compile(r"VN\s?100\b"), "VN100"),
    (re.compile(r"VN\s?ALL\s?SHARE", re.I), "VNALLSHARE"),
    (re.compile(r"VN\s?MID\s?CAP|\bVNMID\b|\bVN70\b", re.I), "VNMIDCAP"),
    (re.compile(r"VN\s?SMALL\s?(?:CAP)?\b", re.I), "VNSMALLCAP"),
    (re.compile(r"VN\s?DIAMOND", re.I), "VNDIAMOND"),
    (re.compile(r"VN\s?FIN\s?LEAD", re.I), "VNFINLEAD"),
    (re.compile(r"VN\s?FIN\s?SELECT", re.I), "VNFINSELECT"),
    (re.compile(r"\bVNSI\b"), "VNSI"),
    (re.compile(r"VNX\s?50\b"), "VNX50"),
]
HEADER_HINT = re.compile(r"(?i)danh mục|danh sách|công bố|cập nhật|chỉ số|rổ\s+VN|dự phòng")
SECTOR_RX = re.compile(r"(?i)chỉ số ngành|sector indices|VNSector|ngành mới")
RESERVE_RX = re.compile(r"(?i)dự phòng")
COLUMN_HINT = re.compile(r"(?i)tính chỉ số|lưu hành")     # column-header fragments, not section titles
PERIOD_RX = re.compile(r"(?i)kỳ:?\s*(?:tháng\s*)?(\d{1,2})\s*/\s*(\d{4})")
RANGE_RX = re.compile(r"Từ (\d{2}/\d{2}/\d{4}) đến (\d{2}/\d{2}/\d{4})")
# stt symbol name KLLH pct [pct [pct [pct]]] [note]
ROW_RX = re.compile(r"^\s*(\d{1,3})\s+([A-Z][A-Z0-9]{2})\s+(.+?)\s+((?:\d{1,3}[.,]){2,}\d{3})((?:\s+\d{1,3}(?:[.,]\d+)?\s*%)+)(.*)$")
PCT_RX = re.compile(r"(\d{1,3}(?:[.,]\d+)?)\s*%")

ROW_COLUMNS = ["index", "section", "stt", "symbol", "name", "kllh_index", "free_float_pct", "cap_factor_pct",
               "fol_cap_pct", "liq_cap_pct", "status_cap_pct", "note"]


def pdf_to_text(pdf: str | Path) -> str:
    """``pdftotext -layout`` (poppler) — the only extractor that keeps the table columns."""
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout


def _num(s: str) -> float:
    """'1.454.555.098' / '1,454,555,098' -> 1454555098; '83,33' / '83.33' / '100' -> float."""
    s = s.strip()
    if re.fullmatch(r"(?:\d{1,3}[.,]){2,}\d{3}", s):
        return float(re.sub(r"[.,]", "", s))
    return float(s.replace(",", "."))


def _index_in(line: str) -> str | None:
    for rx, name in INDEX_TOKENS:
        if rx.search(line):
            return name
    return None


def parse_hose_index_text(txt: str) -> tuple[pd.DataFrame, dict]:
    """Layout text of a HOSE-Index PDF -> (rows frame, meta). Rows carry the section's index
    (VN30, VNMIDCAP, VNDIAMOND ...) and ``section`` = constituent | reserve. Percent columns:
    2 -> free_float, cap; 4 (VNDIAMOND) -> free_float, fol_cap, liq_cap, cap; 1 (reserve
    lists) -> free_float only. Sector-index sections are skipped (duplicates of VNAllshare).
    meta: first period found ('YYYY-MM'), 'valid_from'/'valid_to' when printed."""
    rows: list[dict] = []
    index: str | None = None
    section = "constituent"
    meta: dict = {"period": None, "valid_from": None, "valid_to": None, "periods": []}
    txt = unicodedata.normalize("NFC", txt)      # pdftotext emits decomposed Vietnamese diacritics
    for raw in txt.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        m = ROW_RX.match(line)
        if m and index and index != "SECTOR":
            pcts = [_num(p) for p in PCT_RX.findall(m.group(5))]
            rec = {"index": index, "section": section, "stt": int(m.group(1)), "symbol": m.group(2),
                   "name": re.sub(r"\s+", " ", m.group(3)).strip(), "kllh_index": _num(m.group(4)),
                   "free_float_pct": pcts[0], "cap_factor_pct": None, "fol_cap_pct": None, "liq_cap_pct": None,
                   "status_cap_pct": None, "note": m.group(6).strip() or None}
            if len(pcts) == 2:
                rec["cap_factor_pct"] = pcts[1]
            elif len(pcts) >= 4:      # VNDIAMOND: ff, FOL cap, liquidity cap, [status cap (v3, 2024-10->)], final cap
                rec["fol_cap_pct"], rec["liq_cap_pct"], rec["cap_factor_pct"] = pcts[1], pcts[2], pcts[-1]
                if len(pcts) >= 5:
                    rec["status_cap_pct"] = pcts[3]
            elif len(pcts) == 3:      # ff, liquidity cap, cap (no FOL column)
                rec["liq_cap_pct"], rec["cap_factor_pct"] = pcts[1], pcts[2]
            rows.append(rec)
            continue
        if m:
            continue
        # header-ish lines
        pm = PERIOD_RX.search(line)
        if pm:
            per = f"{int(pm.group(2)):04d}-{int(pm.group(1)):02d}"
            meta["periods"].append(per)
            meta["period"] = meta["period"] or per
        rm = RANGE_RX.search(line)
        if rm and not meta["valid_from"]:
            meta["valid_from"] = pd.to_datetime(rm.group(1), format="%d/%m/%Y").date().isoformat()
            meta["valid_to"] = pd.to_datetime(rm.group(2), format="%d/%m/%Y").date().isoformat()
        if not HEADER_HINT.search(line) or COLUMN_HINT.search(line):
            continue
        if SECTOR_RX.search(line):
            index, section = "SECTOR", "constituent"
            continue
        idx = _index_in(line)
        if RESERVE_RX.search(line):
            section = "reserve"
            if idx:
                index = idx
        elif idx:
            index, section = idx, "constituent"
    df = pd.DataFrame(rows, columns=ROW_COLUMNS)
    if len(df):
        # a page break repeats the header -> duplicate (index, section, symbol) never happens in
        # the data, but the same list may be printed twice (2017 layout) -> keep first
        df = df.drop_duplicates(["index", "section", "symbol"], keep="first").reset_index(drop=True)
    return df, meta


# --------------------------------------------------------------------------- sessions & raw closes
def vn_sessions(root: str | Path = "data_store") -> list[_dt.date]:
    from .vn_etf_flow import vn_sessions_from_store
    return vn_sessions_from_store(root, "VNINDEX")


def prev_session(d: _dt.date, sessions: list[_dt.date]) -> _dt.date:
    """Last session strictly before ``d`` (weekday rule beyond the calendar)."""
    import bisect
    i = bisect.bisect_left(sessions, d)
    if i:
        return sessions[i - 1]
    d -= _dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= _dt.timedelta(days=1)
    return d


def parse_ssi_prices(js: dict) -> pd.DataFrame:
    """SSI ``statistics/company/stock-price`` JSON -> frame(symbol, date, close_raw, close_adj).
    ``closePrice`` is in VND, unadjusted; ``closePriceAdjusted`` is the split/dividend-adjusted one."""
    rows = []
    for r in js.get("data", []) or []:
        rows.append({"symbol": r.get("symbol"), "date": pd.to_datetime(r["tradingDate"][:10], format="%d/%m/%Y"),
                     "close_raw": float(r["closePrice"]), "close_adj": float(r.get("closePriceAdjusted") or "nan")})
    return pd.DataFrame(rows, columns=["symbol", "date", "close_raw", "close_adj"])


def fetch_ssi_raw_closes(symbol: str, dates: list[_dt.date], sess: requests.Session | None = None) -> pd.DataFrame:
    """Raw closes for ``symbol`` on ``dates`` (one request per <=3-year window touching them)."""
    s = sess or requests.Session()
    s.headers.update(SSI_HEADERS)
    want = sorted(set(dates))
    frames = []
    i = 0
    while i < len(want):
        f = want[i] - _dt.timedelta(days=3)
        t = min(f + _dt.timedelta(days=365 * 3 - 10), want[-1] + _dt.timedelta(days=3))
        j = i
        while j < len(want) and want[j] <= t:
            j += 1
        for attempt in range(3):
            try:
                r = s.get(SSI_URL, params=dict(symbol=symbol, page=1, pageSize=1000, fromDate=f.strftime("%d/%m/%Y"),
                                               toDate=t.strftime("%d/%m/%Y")), timeout=20)
                time.sleep(SSI_SLEEP)
                if r.status_code == 200:
                    frames.append(parse_ssi_prices(r.json()))
                    break
                log.warning("ssi %s %s..%s HTTP %s", symbol, f, t, r.status_code)
            except Exception as e:  # noqa: BLE001
                log.warning("ssi %s %s..%s: %s (attempt %d)", symbol, f, t, type(e).__name__, attempt)
                time.sleep(3)
        i = j
    df = pd.concat(frames, ignore_index=True) if frames else parse_ssi_prices({})
    if len(df):
        df = df[df["date"].dt.date.isin(set(want))]
    return df.drop_duplicates(["symbol", "date"]).reset_index(drop=True)


def store_adjusted_close(symbol: str, d: _dt.date, root: str | Path = "data_store") -> float | None:
    """Fallback: adjusted close (thousand VND) from the price store, exact date only."""
    p = Path(root) / "stock_vn" / symbol / "1d" / f"{d:%Y%m}.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p, columns=["ts", "close"])
    hit = df[pd.to_datetime(df["ts"], unit="ms").dt.date == d]
    return float(hit["close"].iloc[0]) * 1000 if len(hit) else None


def parse_cafef_prices(js: dict, symbol: str) -> pd.DataFrame:
    """CafeF ``PriceHistory.ashx`` JSON -> frame(symbol, date, close_raw, close_adj) in VND
    (CafeF prints thousand VND: GiaDongCua = raw close, GiaDieuChinh = adjusted)."""
    rows = []
    for r in ((js.get("Data") or {}).get("Data") or []):
        rows.append({"symbol": symbol, "date": pd.to_datetime(r["Ngay"], format="%d/%m/%Y"),
                     "close_raw": float(r["GiaDongCua"]) * 1000, "close_adj": float(r["GiaDieuChinh"]) * 1000})
    return pd.DataFrame(rows, columns=["symbol", "date", "close_raw", "close_adj"])


def fetch_cafef_raw_closes(symbol: str, dates: list[_dt.date], sess: requests.Session | None = None) -> pd.DataFrame:
    """Fallback for symbols SSI no longer serves (delisted / moved to UPCOM): CafeF history,
    one request per <=1-year window (mm/dd/yyyy date params; dd/mm/yyyy is silently ignored)."""
    s = sess or requests.Session()
    s.headers.update(CAFEF_HEADERS)
    want = sorted(set(dates))
    frames = []
    i = 0
    while i < len(want):
        f = want[i] - _dt.timedelta(days=3)
        t = min(f + _dt.timedelta(days=360), want[-1] + _dt.timedelta(days=3))
        j = i
        while j < len(want) and want[j] <= t:
            j += 1
        try:
            r = s.get(CAFEF_URL, params={"Symbol": symbol, "StartDate": f.strftime("%m/%d/%Y"),
                                         "EndDate": t.strftime("%m/%d/%Y"), "PageIndex": 1, "PageSize": 400}, timeout=20)
            time.sleep(SSI_SLEEP)
            if r.status_code == 200:
                frames.append(parse_cafef_prices(r.json(), symbol))
        except Exception as e:  # noqa: BLE001
            log.warning("cafef %s %s..%s: %s", symbol, f, t, type(e).__name__)
        i = j
    df = pd.concat(frames, ignore_index=True) if frames else parse_cafef_prices({}, symbol)
    if len(df):
        df = df[df["date"].dt.date.isin(set(want))]
    return df.drop_duplicates(["symbol", "date"]).reset_index(drop=True)


class RawCloseCache:
    """(symbol, date) -> raw close, persisted in ``index_weights_src/raw_close_cache.parquet``."""

    def __init__(self, path: Path):
        self.path = path
        self.df = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=["symbol", "date", "close_raw", "close_adj", "provider"])
        self.df["date"] = pd.to_datetime(self.df["date"])

    def get(self, symbol: str, d: _dt.date) -> tuple[float | None, str | None]:
        hit = self.df[(self.df["symbol"] == symbol) & (self.df["date"] == pd.Timestamp(d))]
        if len(hit):
            return float(hit["close_raw"].iloc[0]), str(hit["provider"].iloc[0])
        return None, None

    def fill(self, needs: dict[str, set[_dt.date]], root: str | Path = "data_store", online: bool = True) -> None:
        """SSI raw close first; CafeF raw close for symbols SSI does not serve (delisted);
        the price store's ADJUSTED close only as a last resort (flagged ``store_adjusted``,
        re-tried online on the next run)."""
        sess = requests.Session()
        add = []
        for sym, dates in sorted(needs.items()):
            missing = [d for d in dates if self.get(sym, d)[0] is None
                       or (online and self.get(sym, d)[1] == "store_adjusted")]
            if not missing:
                continue
            got = fetch_ssi_raw_closes(sym, missing, sess) if online else parse_ssi_prices({})
            got["provider"] = "ssi_raw"
            have = set(got["date"].dt.date) if len(got) else set()
            add.append(got)
            rest = [d for d in missing if d not in have]
            if rest and online:
                cf = fetch_cafef_raw_closes(sym, rest, sess)
                if len(cf):
                    cf["provider"] = "cafef_raw"
                    add.append(cf)
                    have |= set(cf["date"].dt.date)
                    log.info("%s: %d raw closes from CafeF (SSI has none)", sym, len(cf))
            for d in missing:
                if d not in have and self.get(sym, d)[0] is None:
                    v = store_adjusted_close(sym, d, root)
                    if v is not None:
                        add.append(pd.DataFrame([{"symbol": sym, "date": pd.Timestamp(d), "close_raw": v,
                                                  "close_adj": v, "provider": "store_adjusted"}]))
                        log.warning("%s %s: no raw close (SSI/CafeF) -> store ADJUSTED close used", sym, d)
                    else:
                        log.warning("%s %s: no close at all", sym, d)
        if add:
            new = pd.concat([f for f in add if len(f)], ignore_index=True) if any(len(f) for f in add) else None
            if new is not None:
                keep = self.df[~self.df["provider"].eq("store_adjusted")]
                self.df = pd.concat([keep, new, self.df], ignore_index=True).drop_duplicates(["symbol", "date"], keep="first")
            self.df = self.df.sort_values(["symbol", "date"]).reset_index(drop=True)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.df.to_parquet(self.path, index=False)


# --------------------------------------------------------------------------- weights
def reconstruct_weights(rows: pd.DataFrame, closes: dict[str, float], *, dia_mode: str = "product") -> pd.DataFrame:
    """Constituent rows of ONE index/period + {symbol: close} -> adds ``close``, ``adj_cap``
    (= close * KLLH * ff * cap) and ``weight`` (adj_cap / sum over rows with a close).
    ``dia_mode``: how VNDIAMOND's extra columns enter. 'product' (default) multiplies the
    FOL-room factor, the liquidity factor, the status factor (v3, 2024-10 ->) and the final
    "Giới hạn tỷ trọng vốn hóa" — the only variant under which the 15 %/name and 40 %/sector
    caps hold at the review dates (2023-10: FPT 15.1 % vs 21.2 % with 'final'; 2025-04 banks
    39.0 % vs 42.0 %). 'final' uses the printed final cap alone. VN30 rows carry only the
    final cap, so both modes coincide."""
    out = rows.copy()
    out["close"] = out["symbol"].map(closes)
    def pct(col: str) -> pd.Series:
        if col not in out:
            return pd.Series(1.0, index=out.index)
        return pd.to_numeric(out[col], errors="coerce").fillna(100.0) / 100.0
    cap = pct("cap_factor_pct")
    if dia_mode == "product":
        cap = cap * pct("fol_cap_pct") * pct("liq_cap_pct") * pct("status_cap_pct")
    out["adj_cap"] = out["close"] * out["kllh_index"] * out["free_float_pct"] / 100.0 * cap
    tot = out["adj_cap"].sum(skipna=True)
    out["weight"] = out["adj_cap"] / tot if tot else float("nan")
    return out


def sanity(weights: pd.DataFrame, index: str) -> dict:
    w = weights["weight"].dropna()
    cap = NAME_CAP.get(index)
    return {"n": int(len(weights)), "n_priced": int(len(w)), "sum": round(float(w.sum()), 6) if len(w) else None,
            "max": round(float(w.max()), 4) if len(w) else None,
            "max_symbol": weights.loc[w.idxmax(), "symbol"] if len(w) else None,
            "over_cap": int((w > cap + 0.005).sum()) if cap and len(w) else None}


# --------------------------------------------------------------------------- build from manifest
def load_manifest(src: Path) -> list[dict]:
    return json.loads((src / "manifest.json").read_text())


def build(root: str | Path = "data_store", *, online: bool = True, indices: tuple[str, ...] | None = None) -> pd.DataFrame:
    """manifest.json -> index_weights.csv (+ reserve csv). Returns the weights frame."""
    root = Path(root)
    meta = root / "stock_vn" / "_meta"
    src = meta / SRC_DIR
    manifest = load_manifest(src)
    sessions = vn_sessions(root)
    cache = RawCloseCache(src / CACHE)
    parsed: list[tuple[dict, pd.DataFrame, dict]] = []
    needs: dict[str, set[_dt.date]] = {}
    for ent in manifest:
        txt = pdf_to_text(src / ent["file"])
        rows, pm = parse_hose_index_text(txt)
        if ent.get("only_index"):
            rows = rows[rows["index"] == ent["only_index"]]
        if indices:
            rows = rows[rows["index"].isin(indices)]
        eff = _dt.date.fromisoformat(ent["effective_date"])
        ent = dict(ent, price_date=prev_session(eff, sessions).isoformat(), pdf_period=pm["period"])
        if pm["period"] and pm["period"] != ent["review_period"]:
            log.warning("%s: manifest period %s != pdf period %s", ent["file"], ent["review_period"], pm["period"])
        parsed.append((ent, rows, pm))
        cons = rows[rows["section"] == "constituent"]
        for sym in cons["symbol"]:
            needs.setdefault(sym, set()).add(_dt.date.fromisoformat(ent["price_date"]))
            if ent.get("announce_date"):
                needs[sym].add(_dt.date.fromisoformat(ent["announce_date"]))
    cache.fill(needs, root, online=online)
    out_frames, res_frames, report = [], [], []
    for ent, rows, pm in parsed:
        pd_ = _dt.date.fromisoformat(ent["price_date"])
        ad = _dt.date.fromisoformat(ent["announce_date"]) if ent.get("announce_date") else None
        for idx, grp in rows.groupby("index", sort=False):
            cons = grp[grp["section"] == "constituent"].copy()
            if not len(cons):
                continue
            closes = {s: cache.get(s, pd_)[0] for s in cons["symbol"]}
            kinds = {s: cache.get(s, pd_)[1] for s in cons["symbol"]}
            w = reconstruct_weights(cons, {k: v for k, v in closes.items() if v is not None})
            w["price_kind"] = w["symbol"].map(kinds)
            if ad:
                ca = {s: cache.get(s, ad)[0] for s in cons["symbol"]}
                wa = reconstruct_weights(cons, {k: v for k, v in ca.items() if v is not None})
                w["close_announce"], w["weight_announce"] = wa["close"].values, wa["weight"].values
            else:
                w["close_announce"], w["weight_announce"] = float("nan"), float("nan")
            w["review_period"] = ent["review_period"]
            w["effective_date"] = ent["effective_date"]
            w["announce_date"] = ent.get("announce_date")
            w["price_date"] = ent["price_date"]
            w["kind"] = ent.get("kind", "review")
            w["source_url"] = ent["source_url"]
            w["source_file"] = ent["file"]
            out_frames.append(w)
            report.append({"index": idx, "review_period": ent["review_period"], "effective_date": ent["effective_date"],
                           "price_date": ent["price_date"], **sanity(w, idx)})
            res = grp[grp["section"] == "reserve"].copy()
            if len(res):
                res["review_period"] = ent["review_period"]
                res["effective_date"] = ent["effective_date"]
                res["source_url"] = ent["source_url"]
                res_frames.append(res)
    cols = ["index", "review_period", "effective_date", "announce_date", "symbol", "name", "kllh_index",
            "free_float_pct", "cap_factor_pct", "fol_cap_pct", "liq_cap_pct", "status_cap_pct", "price_date", "close", "price_kind",
            "adj_cap", "weight", "close_announce", "weight_announce", "kind", "source_url", "source_file", "note"]
    out = pd.concat(out_frames, ignore_index=True)[cols] if out_frames else pd.DataFrame(columns=cols)
    out = out.sort_values(["index", "effective_date", "weight"], ascending=[True, True, False]).reset_index(drop=True)
    out.to_csv(meta / OUT_CSV, index=False)
    if res_frames:
        pd.concat(res_frames, ignore_index=True)[["index", "review_period", "effective_date", "stt", "symbol", "name",
                                                  "kllh_index", "free_float_pct", "source_url"]].to_csv(meta / RESERVE_CSV, index=False)
    rep = pd.DataFrame(report)
    (src / "build_report.csv").write_text(rep.to_csv(index=False))
    log.info("index_weights: %d rows, %d index-periods -> %s", len(out), len(rep), meta / OUT_CSV)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default="data_store")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--offline", action="store_true", help="no SSI calls (cache / store fallback only)")
    ap.add_argument("--indices", default=None, help="comma list to keep (default all parsed)")
    ap.add_argument("--parse", default=None, help="print the rows parsed from one PDF")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if a.parse:
        rows, meta = parse_hose_index_text(pdf_to_text(a.parse))
        print(meta)
        print(rows.groupby(["index", "section"]).size().to_string())
        print(rows.to_string())
        return 0
    if a.build:
        idx = tuple(s.strip().upper() for s in a.indices.split(",")) if a.indices else None
        out = build(a.root, online=not a.offline, indices=idx)
        rep = pd.read_csv(Path(a.root) / "stock_vn" / "_meta" / SRC_DIR / "build_report.csv")
        print(rep.to_string())
        print(len(out), "rows")
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
