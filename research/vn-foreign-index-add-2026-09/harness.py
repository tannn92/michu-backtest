"""harness.py — `vn-foreign-index-add-2026-09`

Event study: cầu mua BỊ ÉP của ETF NƯỚC NGOÀI quanh kỳ cơ cấu FTSE Vietnam /
MarketVector Vietnam / MSCI Frontier trên cổ phiếu VN.

MỌI hằng số ở đây được ĐÓNG BĂNG bởi `PREREG.md` (sha256 trong `PREREG.sha256`).
Không sửa hằng số sau khi freeze; mọi lệch phải ghi trong `DISCLOSURES.md`.

Máy event-study được **import nguyên** từ campaign cha
`research/vn-index-add-2026-09/harness.py` (Ctx, pick_controls, bhar, volratio,
compute_events, build_book, cluster_agg, strip_top, placebo_draws).
Lệch so với cha: PREREG §17 (8 mục), trong đó có 2 monkeypatch CÓ CHỦ ĐÍCH:
  * `pa.window_for` -> `window_for_fx`   (W_pre/W_ann neo vào phiên tradable đầu sF)
  * `ctx.ELIG`                            (không loại thành viên VN30/VNDIAMOND/VNFINLEAD)

Chỉ ĐỌC dữ liệu. Không đặt lệnh, không ghi vào `data_store`, không đụng hlbot/live.

Chạy:
    python harness.py --mode smoke --scratch <dir>   # GIAI ĐOẠN 1, ngày GIẢ (mù)
    python harness.py --mode dress --scratch <dir>   # dress rehearsal, ngày GIẢ
    python harness.py --mode test  --scratch <dir>   # TEST **một lần**
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import pickle
import sys
import time
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd

REPO = "."
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "research", "vn-graveyard-transfer-2026-09"))
sys.path.insert(0, REPO)
import vn_store  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)

# --- import campaign cha như một module (không sửa file của cha) ---
_pa_spec = importlib.util.spec_from_file_location(
    "vn_index_add_parent", os.path.join(REPO, "research/vn-index-add-2026-09/harness.py"))
pa = importlib.util.module_from_spec(_pa_spec)
sys.modules["vn_index_add_parent"] = pa
_pa_spec.loader.exec_module(pa)

# ============================ HẰNG SỐ ĐÓNG BĂNG (PREREG) ============================
FX_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/foreign_index_events.csv")
REV_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/foreign_index_reviews.csv")
WEIGHTS_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/index_weights.csv")
LISTING_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/listing_20260904.csv")
VNM_PARQUET = os.path.join(REPO, "data_store/stock_vn_alt/etf_flow/vaneck/VNM.parquet")
FIN_DIR = os.path.join(REPO, "data_store/stock_vn_alt/financials")
STORE = os.path.join(REPO, "data_store/stock_vn")

PANEL_LO = pd.Timestamp("2009-01-01")        # §3a-5
PANEL_HI = pd.Timestamp("2026-08-28")        # §3a-6
PRIMARY = ("FTSE_VIETNAM", "MV_VIETNAM")     # §10
EXCLUDE_INDEX = ("FTSE_VIETNAM_30",)         # §3a-1 phi-PIT
HALF_SPLIT = pd.Timestamp("2021-07-01")      # §4-10
FX_RATE = 24000.0                            # §7 VND/USD, hằng số đóng băng
FF_DEFAULT = 0.50                            # §7 free-float mặc định
DOSE_MIN_N = 24                              # §7 / §10 #5
SEED = 20260905                              # §9
B_PLACEBO = 200                              # §9
N_TRIALS_DSR = 6                             # §11 (7j: trial độc lập)
N_TRIALS_NAIVE = 10                          # §11 (báo kèm)
CRASH_STRIP_K = 3                            # §10 #6
VOLRATIO_BAR = 1.30                          # §10 #8
MIN_CLUSTERS = 15                            # §3b / §10 POWER
MIN_ADD_POWER = 40                           # §10 POWER
GATE_MIN_ADD_PER_INDEX = 30                  # §3b
W_PRE = pa.W_PRE                             # 20
FEE_RT = pa.FEE_RT                           # 40 bps


# ============================== CỬA SỔ (monkeypatch §17-2) ==============================
def window_for_fx(ctx, kind: str, i: int, sA: int, sE: int):
    """Như cha, trừ `pre`/`ann` được neo vào phiên tradable đầu tiên sF = sA+1 (PREREG §5)."""
    if kind == "pre":                       # [sF-20, sF-1]
        return sA - W_PRE + 1, sA, "ok"
    if kind == "ann":                       # [sF, sF+2]
        return sA + 1, sA + 3, "ok"
    return _window_for_parent(ctx, kind, i, sA, sE)


_window_for_parent = pa.window_for
pa.window_for = window_for_fx               # CÓ CHỦ ĐÍCH, khai ở PREREG §17-2


# ================================== PANEL ==================================
def build_panel(scratch: str) -> dict:
    p = vn_store.build_and_cache(scratch, STORE, rebuild=False, verbose=False)
    cal = p["calendar"]
    m = (cal >= PANEL_LO) & (cal <= PANEL_HI)
    out = {}
    for k, v in p.items():
        if k == "calendar":
            out[k] = cal[m]
        elif isinstance(v, (pd.DataFrame, pd.Series)):
            out[k] = v[m]
        else:
            out[k] = v
    return out


# ==================================== SỰ KIỆN ====================================
def _sF(index_name: str, ann: pd.Timestamp, cal: pd.DatetimeIndex) -> int:
    """PREREG §4-6: phiên giao dịch ĐẦU TIÊN mà tin đã công khai."""
    if str(index_name).startswith("FTSE"):
        return int(cal.searchsorted(ann, side="right"))     # notice sau ATC ngày công bố
    return int(cal.searchsorted(ann, side="left"))          # MV = thứ Bảy; MSCI = PR+1 sáng


def load_foreign_events(cal: pd.DatetimeIndex, have: set) -> pd.DataFrame:
    """PREREG §4 — nạp foreign_index_events.csv, làm sạch, ánh xạ phiên, khử trùng."""
    raw = pd.read_csv(FX_CSV)
    n0 = len(raw)
    fc = raw[raw["confidence"].astype(str) == "forecast"].copy()          # §4-1
    df = raw[raw["confidence"].astype(str) != "forecast"].copy()
    n_forecast = len(fc)
    df = df[~df["index"].isin(EXCLUDE_INDEX)]                             # §4-2
    n_v30 = int((raw["index"].isin(EXCLUDE_INDEX) & (raw["confidence"] != "forecast")).sum())
    df["symbol"] = df["symbol"].astype(str).str.upper()
    n_b = len(df)
    df = df[df["symbol"].isin(have)]                                      # §4-3
    n_nosym = n_b - len(df)
    df = df[df["rebalance_session"].notna() & df["effective_date"].notna()]  # §4-4
    df = df.drop_duplicates(["index", "symbol", "action", "rebalance_session"])  # §4-5

    def _map(d: pd.DataFrame) -> pd.DataFrame:
        d = d.copy()
        d["ann"] = pd.to_datetime(d["announce_date"])
        d["reb"] = pd.to_datetime(d["rebalance_session"])
        d["eff"] = pd.to_datetime(d["effective_date"])
        d["sF"] = [_sF(ix, a, cal) for ix, a in zip(d["index"], d["ann"])]
        d["sR"] = [int(cal.searchsorted(r, side="right")) - 1 for r in d["reb"]]
        return d

    df = _map(df)
    n_b = len(df)
    df = df[(df["sR"] >= 0) & (df["sR"] < len(cal)) & (df["sF"] < len(cal))
            & (df["sR"] - df["sF"] + 1 >= 1)]                             # §4-7
    n_future = n_b - len(df)

    # --- §4-8 khử trùng liên chỉ số trong tập PRIMARY ---
    prim = df[df["index"].isin(PRIMARY)].copy()
    prim = prim.sort_values(["symbol", "action", "sR", "sF"])
    keep, label = [], {}
    for (sym, act, sr), g in prim.groupby(["symbol", "action", "sR"], sort=False):
        g = g.sort_values("sF")
        keep.append(g.index[0])
        label[g.index[0]] = ("FTSE+MV" if g["index"].nunique() > 1
                             else str(g["index"].iloc[0]))
    n_dedup = len(prim) - len(keep)
    prim = prim.loc[keep].copy()
    prim["idx_label"] = [label[i] for i in prim.index]
    prim["grp"] = "PRIM"

    allsh = df[df["index"] == "FTSE_VIETNAM_ALLSHARE"].copy()
    ftse_pairs = set(zip(df.loc[df["index"] == "FTSE_VIETNAM", "review_period"],
                         df.loc[df["index"] == "FTSE_VIETNAM", "symbol"],
                         df.loc[df["index"] == "FTSE_VIETNAM", "action"]))
    allsh["allshare_only"] = [
        (rp, s, a) not in ftse_pairs
        for rp, s, a in zip(allsh["review_period"], allsh["symbol"], allsh["action"])]
    allsh["idx_label"] = "FTSE_VIETNAM_ALLSHARE"
    allsh["grp"] = "ALLSHARE"

    msci = df[df["index"] == "MSCI_FRONTIER"].copy()
    msci["idx_label"] = "MSCI_FRONTIER"
    msci["grp"] = "MSCI"
    msci["allshare_only"] = False

    # --- look S7: forecast-entry (SIGNAL khác — danh sách DỰ BÁO) ---
    fc["symbol"] = fc["symbol"].astype(str).str.upper()
    fc = fc[fc["index"].isin(PRIMARY) & (fc["action"] == "ADD")]
    fc = fc[fc["symbol"].isin(have)]
    fc = fc[fc["rebalance_session"].notna() & fc["effective_date"].notna()]
    fc = fc.sort_values("announce_date").drop_duplicates(
        ["index", "review_period", "symbol", "action"], keep="first")
    fc = _map(fc)
    # bài dự báo ra trong phiên -> phiên tradable đầu = phiên KẾ TIẾP (bảo thủ)
    fc["sF"] = [int(cal.searchsorted(a, side="right")) for a in fc["ann"]]
    fc = fc[(fc["sR"] >= 0) & (fc["sR"] < len(cal)) & (fc["sF"] < len(cal))
            & (fc["sR"] - fc["sF"] + 1 >= 1)]
    fc = fc.sort_values(["symbol", "sR", "sF"]).drop_duplicates(["symbol", "sR"], keep="first")
    fc["idx_label"] = "FORECAST"
    fc["grp"] = "FORECAST"
    fc["allshare_only"] = False

    ev = pd.concat([prim, allsh, msci, fc], ignore_index=True, sort=False)
    ev["src"] = "foreign"
    ev.attrs["drops"] = dict(n_raw=n0, forecast=n_forecast, v30_excluded=n_v30,
                             no_symbol=n_nosym, future_or_bad=n_future,
                             dedup_primary=n_dedup)
    ev.attrs["n_forecast_used"] = int((ev["grp"] == "FORECAST").sum())
    return ev


def load_domestic_events(cal: pd.DatetimeIndex, have: set) -> pd.DataFrame:
    """91-event set của cha, dùng CHỈ cho look S8 (pooled)."""
    d = pa.load_events(cal, have)
    d = d.copy()
    d["sF"] = d["sA"].astype(int) + 1
    d["sR"] = d["sE"].astype(int) - 1
    d = d[(d["sR"] >= 0) & (d["sR"] < len(cal)) & (d["sF"] < len(cal))
          & (d["sR"] - d["sF"] + 1 >= 1)]
    d["idx_label"] = d["index"]
    d["grp"] = "DOMESTIC"
    d["allshare_only"] = False
    d["src"] = "domestic"
    d["reb"] = cal[d["sR"].values]
    d["confidence"] = "domestic"
    return d.reset_index(drop=True)


def finalize_events(ev: pd.DataFrame, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Cột phái sinh dùng chung + adapter sang harness cha (sA = sF-1, sE = sR+1)."""
    ev = ev.reset_index(drop=True).copy()
    ev["sA"] = ev["sF"].astype(int) - 1
    ev["sE"] = ev["sR"].astype(int) + 1
    ev["effective_date"] = [str(cal[min(int(s), len(cal) - 1)].date()) for s in ev["sE"]]
    ev["cluster"] = (ev["action"].astype(str) + "|" + ev["grp"].astype(str) + "|"
                     + ev["sR"].astype(int).astype(str))                     # §4-9
    q = pd.PeriodIndex(cal[ev["sR"].astype(int).values], freq="Q")
    ev["cluster_pool"] = ev["action"].astype(str) + "|" + q.astype(str)      # §4-9 (S8)
    ev["half"] = np.where(cal[ev["sR"].astype(int).values] >= HALF_SPLIT, "H2", "H1")
    conf = ev["confidence"].astype(str)
    ev["date_quality"] = np.where(
        conf.str.startswith("official-dates") | conf.str.startswith("two-mirrors")
        | (conf == "domestic"), "verified", "derived")                       # §3a-9
    ev["era_etf"] = "etf"
    ev["ann_imputed"] = ev["date_quality"] == "derived"
    ev["basket_derived"] = False
    ev["year"] = cal[ev["sR"].astype(int).values].year
    return ev


# ==================================== DOSE (§7) ====================================
def attach_dose(ctx, ev: pd.DataFrame, out) -> pd.DataFrame:
    """dose1 = AUM_VNM x FX x w_hat / ADV60 (chỉ sự kiện có MV trong idx_label, 2018+)."""
    cal = ctx.cal
    # --- AUM VNM: giá trị as-of close Mỹ ngày D -> dùng cho phiên VN D+1 ---
    aum = pd.Series(dtype=float)
    if os.path.exists(VNM_PARQUET):
        v = pd.read_parquet(VNM_PARQUET)
        s = pd.Series(v["aum"].astype(float).values,
                      index=pd.to_datetime(v["date"])).sort_index()
        aum = s.reindex(cal.union(s.index)).ffill().reindex(cal).shift(1)
    AUM = aum.values if len(aum) else np.full(len(cal), np.nan)

    # --- free-float từ index_weights.csv (kỳ gần nhất có announce_date <= A) ---
    ffmap = defaultdict(list)
    if os.path.exists(WEIGHTS_CSV):
        w = pd.read_csv(WEIGHTS_CSV)
        w["announce_date"] = pd.to_datetime(w["announce_date"], errors="coerce")
        for _, r in w.dropna(subset=["announce_date", "free_float_pct"]).iterrows():
            ffmap[str(r["symbol"]).upper()].append(
                (r["announce_date"], float(r["free_float_pct"]) / 100.0))
    for k in ffmap:
        ffmap[k].sort()

    def ff_of(sym: str, d: pd.Timestamp) -> float:
        lst = ffmap.get(sym)
        if not lst:
            return FF_DEFAULT
        val = FF_DEFAULT
        for dt, f in lst:
            if dt <= d:
                val = f
            else:
                break
        return val

    # --- số CP lưu hành PIT (quý kết thúc <= A - 45 ngày) ---
    fin_cache: dict[str, pd.DataFrame | None] = {}

    def shares_of(sym: str, d: pd.Timestamp):
        if sym not in fin_cache:
            p = os.path.join(FIN_DIR, sym, "ratio.parquet")
            f = None
            if os.path.exists(p):
                try:
                    t = pd.read_parquet(p)
                    if "numberofsharesmktcap" in t.columns:
                        t = t[["year", "quarter", "numberofsharesmktcap"]].dropna()
                        t["pend"] = (pd.to_datetime(
                            t["year"].astype(int).astype(str) + "-"
                            + (t["quarter"].astype(int) * 3).astype(str) + "-01")
                            + pd.offsets.MonthEnd(0))
                        f = t.sort_values("pend")
                except Exception:
                    f = None
            fin_cache[sym] = f
        f = fin_cache[sym]
        if f is None:
            return np.nan
        g = f[f["pend"] <= d - pd.Timedelta(days=45)]
        return float(g["numberofsharesmktcap"].iloc[-1]) if len(g) else np.nan

    # --- ffmcap của rổ VN30 PIT (mẫu số proxy) ---
    vn30 = ctx.MEMBER_IX.get("VN30")
    d1, d0, wh = [], [], []
    denom_cache: dict[int, float] = {}
    for _, r in ev.iterrows():
        lbl = str(r.get("idx_label", ""))
        i = ctx.cidx.get(r["symbol"])
        s = int(r["sF"]) - 1
        if ("MV" not in lbl) or i is None or s < 0 or s >= ctx.T:
            d1.append(np.nan); d0.append(np.nan); wh.append(np.nan); continue
        adv = ctx.ADV[s, i]
        a_usd = AUM[s]
        if not (np.isfinite(adv) and adv > 0 and np.isfinite(a_usd)):
            d1.append(np.nan); d0.append(np.nan); wh.append(np.nan); continue
        aum_vnd = a_usd * FX_RATE
        d0.append(aum_vnd / adv)
        dt = pd.Timestamp(r["ann"])
        sh = shares_of(r["symbol"], dt)
        if not np.isfinite(sh):
            d1.append(np.nan); wh.append(np.nan); continue
        ffm_i = sh * ctx.CLOSE[s, i] * ff_of(r["symbol"], dt)
        if s not in denom_cache:
            tot = 0.0
            if vn30 is not None:
                for j in np.where(vn30[s])[0]:
                    sj = shares_of(ctx.cols[j], dt)
                    if np.isfinite(sj) and np.isfinite(ctx.CLOSE[s, j]):
                        tot += sj * ctx.CLOSE[s, j] * ff_of(ctx.cols[j], dt)
            denom_cache[s] = tot
        den = denom_cache[s]
        if den <= 0:
            d1.append(np.nan); wh.append(np.nan); continue
        w = ffm_i / den
        wh.append(w)
        d1.append(aum_vnd * w / adv)
    ev = ev.copy()
    ev["dose1"], ev["dose0"], ev["w_hat"] = d1, d0, wh
    for col, lab in (("dose1", "dose1_t"), ("dose0", "dose0_t")):
        x = ev[col]
        m = (ev["grp"] == "PRIM") & (ev["action"] == "ADD") & x.notna()
        s = pd.Series(index=ev.index, dtype="object")
        if m.sum() >= 6:
            s[m] = pd.qcut(x[m], 3, labels=["T1", "T2", "T3"], duplicates="drop")
        ev[lab] = s
    ev["dose2_t"] = None
    out(f"[dose] n có dose1 = {int(ev['dose1'].notna().sum())} "
        f"(bar {DOSE_MIN_N}) · n có dose0 = {int(ev['dose0'].notna().sum())} "
        f"· AUM VNM cuối = {AUM[-1] if np.isfinite(AUM[-1]) else float('nan'):,.0f} USD")
    return ev


# ============================== LOOK SPEC (PREREG §11) ==============================
def _m_prim(df):
    return df["grp"] == "PRIM"


LOOKS = [
    # (tên, action, kind, mask_fn, cost_mult, bench, cluster_col)
    ("P_L1a_ADD_FTSE+MV",   "ADD", "L1a", _m_prim, 1.0, "b2", "cluster"),
    ("S1_ADD_FTSE_only",    "ADD", "L1a", lambda d: _m_prim(d) & d["idx_label"].str.contains("FTSE"), 1.0, "b2", "cluster"),
    ("S2_ADD_MV_only",      "ADD", "L1a", lambda d: _m_prim(d) & d["idx_label"].str.contains("MV"), 1.0, "b2", "cluster"),
    ("S3_ADD_ALLSHARE",     "ADD", "L1a", lambda d: d["grp"] == "ALLSHARE", 1.0, "b2", "cluster"),
    ("S3b_ADD_ALLSHARE_only", "ADD", "L1a", lambda d: (d["grp"] == "ALLSHARE") & d["allshare_only"].astype(bool), 1.0, "b2", "cluster"),
    ("S4_ADD_MSCI_FRONTIER", "ADD", "L1a", lambda d: d["grp"] == "MSCI", 1.0, "b2", "cluster"),
    ("S5_DROP_FTSE+MV_run", "DROP", "L1a", _m_prim, 1.0, "b2", "cluster"),
    ("S6_Wpost_ADD",        "ADD", "post", _m_prim, 1.0, "b2", "cluster"),
    ("S7_forecast_entry",   "ADD", "L1a", lambda d: d["grp"] == "FORECAST", 1.0, "b2", "cluster"),
    ("S8_pooled_domestic",  "ADD", "L1a", lambda d: d["grp"].isin(["PRIM", "DOMESTIC"]), 1.0, "b2", "cluster_pool"),
    ("S9_dose_T1",          "ADD", "L1a", lambda d: _m_prim(d) & (d["dose1_t"] == "T1"), 1.0, "b2", "cluster"),
    ("S9_dose_T2",          "ADD", "L1a", lambda d: _m_prim(d) & (d["dose1_t"] == "T2"), 1.0, "b2", "cluster"),
    ("S9_dose_T3",          "ADD", "L1a", lambda d: _m_prim(d) & (d["dose1_t"] == "T3"), 1.0, "b2", "cluster"),
    ("D1_cost15",           "ADD", "L1a", _m_prim, 1.5, "b2", "cluster"),
    ("D2_L1b_noT2",         "ADD", "L1b", _m_prim, 1.0, "b2", "cluster"),
    ("D3_delay1",           "ADD", "delay", _m_prim, 1.0, "b2", "cluster"),
    ("D4_B1_vnindex",       "ADD", "L1a", _m_prim, 1.0, "b1", "cluster"),
    ("D5_Wpre_ADD",         "ADD", "pre", _m_prim, 1.0, "b2", "cluster"),
    ("D6_Wann_ADD",         "ADD", "ann", _m_prim, 1.0, "b2", "cluster"),
    ("D7_Weff_ADD",         "ADD", "eff", _m_prim, 1.0, "b2", "cluster"),
    ("D8_Wpost_DROP",       "DROP", "post", _m_prim, 1.0, "b2", "cluster"),
]
KINDS_USED = sorted({l[2] for l in LOOKS})


def look_mask(df, action, fn):
    m = df["ok"] & (df["action"] == action)
    return m & fn(df) if fn is not None else m


# ================================== TÍNH TOÁN ==================================
def compute_all(ctx, ev, sA, sE, inject=None):
    df, books = pa.compute_events(ctx, ev, sA, sE, inject=inject)
    for c in ("grp", "idx_label", "allshare_only", "cluster_pool", "year", "sF", "sR"):
        if c in ev.columns:
            df[c] = ev[c].values
    return df, books


def bracket_returns(ctx, books, real, key="L1a"):
    """LUẬT 7i (§8): fill CLOSE / OPEN / ADVERSE(high->low) / FAVORABLE(low->high)."""
    out = {k: np.full(len(real), np.nan) for k in ("close", "open", "adverse", "favorable")}
    degen = 0
    tot = 0
    for (e, t0, t1, i, ctrl) in books[key]:
        e0, x = t0 - 1, t1
        rc = np.nanmean(ctx.R[t0:t1 + 1][:, ctrl], axis=1)
        rc = np.where(np.isfinite(rc), rc, 0.0)
        gc = float(np.prod(1.0 + rc) - 1.0)
        px = dict(c_in=ctx.CLOSE[e0, i], o_in=ctx.OPEN[e0, i], h_in=ctx.HIGH[e0, i],
                  l_in=ctx.LOW[e0, i], c_out=ctx.CLOSE[x, i], o_out=ctx.OPEN[x, i],
                  h_out=ctx.HIGH[x, i], l_out=ctx.LOW[x, i])
        if not all(np.isfinite(v) and v > 0 for v in px.values()):
            continue
        tot += 1
        if px["h_in"] == px["l_in"] or px["h_out"] == px["l_out"]:
            degen += 1
        out["close"][e] = px["c_out"] / px["c_in"] - 1 - gc - FEE_RT
        out["open"][e] = px["o_out"] / px["o_in"] - 1 - gc - FEE_RT
        out["adverse"][e] = px["l_out"] / px["h_in"] - 1 - gc - FEE_RT
        out["favorable"][e] = px["h_out"] / px["l_in"] - 1 - gc - FEE_RT
    return out, degen, tot


def price_baseline(ctx, ev_prim, out):
    """G2(g) §12(g) — thay mã ADD bằng mã mom126 CAO NHẤT trong pool cùng ngày."""
    rows = []
    for _, r in ev_prim.iterrows():
        s = int(r["sF"]) - 1
        if s < 0 or s >= ctx.T:
            continue
        pool = ctx.ELIG[s] & ~ctx.EVWIN[s] & np.isfinite(ctx.MOM[s])
        if pool.sum() < 5:
            continue
        j = int(np.where(pool)[0][np.argmax(ctx.MOM[s][pool])])
        rr = r.copy()
        rr["symbol"] = ctx.cols[j]
        rows.append(rr)
    if not rows:
        return None
    sh = pd.DataFrame(rows).reset_index(drop=True)
    df, _ = compute_all(ctx, sh, sh["sA"].values.astype(int), sh["sE"].values.astype(int))
    m = df["ok"] & (df["action"] == "ADD")
    return pa.cluster_agg((df["L1a_b2"] - FEE_RT)[m], df["cluster"][m])


def calendar_book(ctx, ev_prim, out):
    """§13c luật 7l — mua EW TOÀN BỘ pool thanh khoản trong ĐÚNG những cửa sổ đó."""
    per_win, day = [], defaultdict(list)
    for _, r in ev_prim.iterrows():
        e0, x = int(r["sF"]), int(r["sR"])
        s = e0 - 1
        if s < 0 or x >= ctx.T or x <= e0:
            continue
        pool = np.where(ctx.ELIG[s] & ~ctx.EVWIN[s])[0]
        if len(pool) < 10:
            continue
        R = ctx.R[e0 + 1:x + 1][:, pool]
        R = np.where(np.isfinite(R), R, 0.0)
        g = np.prod(1.0 + R, axis=0) - 1.0
        per_win.append(float(np.mean(g)) - FEE_RT)
        for k, d in enumerate(range(e0 + 1, x + 1)):
            c = (pa.FEE_ENTRY if k == 0 else 0.0) + (pa.FEE_EXIT if d == x else 0.0)
            day[d].append(float(np.mean(R[k])) - c)
    if not per_win:
        return None
    lo, hi = min(day), max(day)
    arr = np.array([np.mean(day[d]) if d in day else 0.0 for d in range(lo, hi + 1)])
    yrs = len(arr) / 252.0
    return dict(mean_win=float(np.mean(per_win)), n=len(per_win),
                ann=float(np.prod(1.0 + arr) ** (1.0 / yrs) - 1.0) if yrs > 0 else np.nan,
                pct_inv=float(np.mean([1.0 if d in day else 0.0
                                       for d in range(lo, hi + 1)])))


# ==================================== CHẠY TEST ====================================
def run_test(ctx, ev, out, scratch: str, dry: bool = False):
    outdir = scratch if dry else HERE
    t0s = time.time()
    sA = ev["sA"].values.astype(int)
    sE = ev["sE"].values.astype(int)
    real, books = compute_all(ctx, ev, sA, sE)
    real["symbol"] = ev["symbol"].values

    out(f"[events] n_rows={len(ev)} ok={int(real['ok'].sum())} "
        f"no_control={int((real.get('fail') == 'NO_CONTROL').sum()) if 'fail' in real else 0}")
    out(f"[events] drops: {ev.attrs.get('drops')}")
    out("[events] theo nhóm: " + ", ".join(
        f"{g}={int(((real['grp'] == g) & real['ok']).sum())}" for g in
        ["PRIM", "ALLSHARE", "MSCI", "FORECAST", "DOMESTIC"]))
    for kind in KINDS_USED:
        c = real[f"{kind}_b2"].notna() & real["ok"]
        out(f"[window {kind:5s}] usable={int(c.sum())}/{int(real['ok'].sum())} "
            f"truncated_min_obs={int(real['ok'].sum()) - int(c.sum())}")
    for f in ("UNTRADABLE_ENTRY", "NO_HOLD", "OUT_OF_PANEL", "settlement_forced"):
        n = int((real["flag_L1a"] == f).sum())
        if n:
            out(f"[flag L1a] {f}: {n}")
    out(f"[control] sector_relaxed={int(real['sector_relaxed'].fillna(False).sum())}"
        f"/{int(real['ok'].sum())}")
    if "L1a_ctrlnan" in real:
        out(f"[control] ngày cả 3 control không có return (coi = 0): "
            f"{int(real['L1a_ctrlnan'].fillna(0).sum())}")

    mP = look_mask(real, "ADD", _m_prim)
    n_add = int(mP.sum())
    n_cl = int(real.loc[mP, "cluster"].nunique())
    out(f"[POWER] look chính: n_ADD={n_add} n_clusters={n_cl} "
        f"(bar clusters ≥ {MIN_CLUSTERS}, n_ADD ≥ {MIN_ADD_POWER})")

    # ---------------- placebo ----------------
    rng = np.random.default_rng(SEED)
    out(f"[placebo] P2 cluster-shift B={B_PLACEBO} …")
    draws2 = pa.placebo_draws(ctx, ev, rng, B_PLACEBO, "P2")
    draws1 = pa.placebo_draws(ctx, ev, np.random.default_rng(SEED + 1), B_PLACEBO, "P1")

    null_stats = {p: defaultdict(list) for p in ("P2", "P1")}
    null_strip, null_vol, null_book = defaultdict(list), defaultdict(list), []
    null_turn = []
    for tag, draws in (("P2", draws2), ("P1", draws1)):
        for b, (a, e, _sp) in enumerate(draws):
            keep = a >= 0
            sub = ev[keep].reset_index(drop=True)
            df_b, books_b = compute_all(ctx, sub, a[keep], e[keep])
            for (name, action, kind, fn, cm, bench, ccol) in LOOKS:
                m = look_mask(df_b, action, fn)
                st = pa.cluster_agg(pa.look_metric(df_b, kind, bench, cm)[m], df_b[ccol][m])
                null_stats[tag][name].append(st["mean"])
            if tag == "P2":
                m = look_mask(df_b, "ADD", _m_prim)
                x = pa.look_metric(df_b, "L1a", "b2", 1.0)[m]
                null_strip["P"].append(pa.strip_top(x, df_b["cluster"][m], CRASH_STRIP_K)["mean"])
                pos = [p for p in books_b["L1a"] if m.values[p[0]]]
                bk = pa.build_book(ctx, pos)
                null_book.append(bk["ann_abn"] if bk else np.nan)
                null_turn.append(len(pos) / (bk["n_days"] / 252.0) if bk and bk["n_days"] else np.nan)
                null_vol["R"].append(float(df_b.loc[m, "volratio_Em1"].median()))
            if (b + 1) % 50 == 0:
                out(f"   {tag} {b + 1}/{B_PLACEBO} ({time.time() - t0s:.0f}s)")

    # ---------------- bảng look ----------------
    rows, trial_sh, bookc = [], [], {}
    for (name, action, kind, fn, cm, bench, ccol) in LOOKS:
        m = look_mask(real, action, fn)
        x = pa.look_metric(real, kind, bench, cm)[m]
        xo = pa.look_metric(real, kind, "b1" if bench == "b2" else "b2", cm)[m]
        cl = real[ccol][m]
        a2, a1 = pa.cluster_agg(x, cl), pa.cluster_agg(xo, cl)
        n2 = np.array([v for v in null_stats["P2"][name] if np.isfinite(v)])
        n1 = np.array([v for v in null_stats["P1"][name] if np.isfinite(v)])

        def _t(rv, nul):
            if len(nul) < 20 or not np.isfinite(rv) or nul.std(ddof=1) == 0:
                return np.nan, np.nan
            return ((rv - nul.mean()) / nul.std(ddof=1),
                    float((nul >= rv).mean()) if rv >= 0 else float((nul <= rv).mean()))
        t2, p2 = _t(a2["mean"], n2)
        t1, p1 = _t(a2["mean"], n1)
        pos = [p for p in books[kind] if m.values[p[0]]]
        bk = pa.build_book(ctx, pos, cost_mult=cm, bench=bench)
        bookc[name] = bk
        if bk:
            trial_sh.append(bk["sharpe_daily_abn"])
        rows.append(dict(
            look=name, action=action, kind=kind, bench=bench, cost_mult=cm,
            n_events=a2["n"], n_clusters=a2["n_cl"], mean=a2["mean"], median=a2["median"],
            mean_ev=a2["mean_ev"], mean_gross=a2["mean"] + FEE_RT * cm,
            pos_frac=a2["pos_frac"], mean_other_bench=a1["mean"],
            t_null_P2=t2, p_P2=p2, t_null_P1=t1, p_P1=p1,
            null_mean_P2=float(n2.mean()) if len(n2) else np.nan,
            null_sd_P2=float(n2.std(ddof=1)) if len(n2) > 1 else np.nan,
            book_ann_abn=bk["ann_abn"] if bk else np.nan,
            book_ann_raw=bk["ann_raw"] if bk else np.nan,
            book_sharpe_abn=bk["sharpe_abn"] if bk else np.nan,
            book_maxdd=bk["maxdd_abn"] if bk else np.nan,
            book_pct_inv=bk["pct_invested"] if bk else np.nan,
            n_trades=len(pos)))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(outdir, "results.csv"), index=False)
    out("\n================ BẢNG LOOK (BHAR ròng phí, de-clustered) ================")
    out(res[["look", "n_events", "n_clusters", "mean", "median", "mean_other_bench",
             "t_null_P2", "p_P2", "book_ann_abn", "book_pct_inv"]]
        .to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    # ---------------- battery ----------------
    out("\n================ BATTERY G2 (look chính P_L1a_ADD_FTSE+MV) ================")
    x = pa.look_metric(real, "L1a", "b2", 1.0)[mP]
    cl = real["cluster"][mP]
    base = pa.cluster_agg(x, cl)
    n2 = np.array([v for v in null_stats["P2"]["P_L1a_ADD_FTSE+MV"] if np.isfinite(v)])
    tP = (base["mean"] - n2.mean()) / n2.std(ddof=1)
    out(f"(1) mean={base['mean']:+.4%} median={base['median']:+.4%} n={base['n']} "
        f"cl={base['n_cl']} pos_frac={base['pos_frac']:.3f}")
    out(f"    null P2 mean={n2.mean():+.4%} sd={n2.std(ddof=1):.4%} t={tP:+.2f}")

    subs = [("half H1 (<2021-07)", real["half"] == "H1"),
            ("half H2 (>=2021-07)", real["half"] == "H2"),
            ("idx FTSE_VIETNAM", real["idx_label"] == "FTSE_VIETNAM"),
            ("idx MV_VIETNAM", real["idx_label"] == "MV_VIETNAM"),
            ("idx FTSE+MV (cả hai)", real["idx_label"] == "FTSE+MV"),
            ("date_quality verified", real["date_quality"] == "verified")]
    for lab, sel in subs:
        mm = mP & sel
        a = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
        fl = " [DẢI CHẾT 7e]" if np.isfinite(a["mean"]) and abs(a["mean"]) < 0.003 else ""
        out(f"(c/e) {lab:24s} n={a['n']:3d} cl={a['n_cl']:3d} mean={a['mean']:+.4%}{fl}")
    out("(c) theo năm: " + " ".join(
        f"{y}:{pa.cluster_agg(pa.look_metric(real,'L1a','b2',1.0)[mP & (real['year']==y)], real['cluster'][mP & (real['year']==y)])['mean']:+.2%}"
        for y in sorted(real.loc[mP, "year"].unique())))

    for lab, t in (("dose1 T1", "T1"), ("dose1 T2", "T2"), ("dose1 T3", "T3")):
        mm = mP & (real.index.isin(ev.index[ev["dose1_t"] == t]))
        a = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
        out(f"(dose) {lab:12s} n={a['n']:3d} mean={a['mean']:+.4%}")
    for lab, t in (("dose0 T1", "T1"), ("dose0 T2", "T2"), ("dose0 T3", "T3")):
        mm = mP & (real.index.isin(ev.index[ev["dose0_t"] == t]))
        a = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
        out(f"(dose) {lab:12s} n={a['n']:3d} mean={a['mean']:+.4%}")

    st = pa.strip_top(x, cl, CRASH_STRIP_K)
    ns = np.array([v for v in null_strip["P"] if np.isfinite(v)])
    z_strip = (st["mean"] - ns.mean()) / ns.std(ddof=1) if len(ns) > 1 else np.nan
    out(f"(d) crash-strip top-{CRASH_STRIP_K}: real={st['mean']:+.4%} "
        f"null-strip={ns.mean():+.4%} sd={ns.std(ddof=1):.4%} z={z_strip:+.2f} [7g]")

    jk = []
    for c in cl.unique():
        mm = mP & (real["cluster"] != c)
        jk.append(pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mm],
                                 real["cluster"][mm])["mean"])
    jk = np.array([v for v in jk if np.isfinite(v)])
    out(f"(f) jackknife cụm: min={jk.min():+.4%} max={jk.max():+.4%} (n={len(jk)}) "
        f"đảo dấu? {'CÓ' if jk.min() * jk.max() < 0 else 'KHÔNG'}")

    pb = price_baseline(ctx, ev[(ev["grp"] == "PRIM") & (ev["action"] == "ADD")], out)
    ratio_g = (pb["mean"] / base["mean"] if pb and np.isfinite(pb["mean"])
               and base["mean"] > 0 else np.nan)
    if pb:
        out(f"(g) PRICE-BASELINE (mom126 cao nhất cùng ngày): mean={pb['mean']:+.4%} "
            f"n={pb['n']} → tỷ số/thật = "
            f"{'%.0f%%' % (ratio_g * 100) if np.isfinite(ratio_g) else 'không chấm được (gap ≤ 0)'}"
            f"  [bar kill-type 4 ở ≥ 70%]")

    v = real.loc[mP, "volratio_Em1"].dropna()
    nv = np.array([q for q in null_vol["R"] if np.isfinite(q)])
    z_vol = (v.median() - nv.mean()) / nv.std(ddof=1) if len(nv) > 1 else np.nan
    out(f"(h) volratio(rebalance_session): median={v.median():.3f} (n={len(v)}) "
        f"null={nv.mean():.3f} sd={nv.std(ddof=1):.3f} z={z_vol:+.2f} [bar ≥ {VOLRATIO_BAR}]")
    for lab, sel in subs[:5]:
        vv = real.loc[mP & sel, "volratio_Em1"].dropna()
        if len(vv):
            out(f"    volratio {lab:24s} n={len(vv):3d} median={vv.median():.3f}")
    ve = real.loc[mP, "volratio_E"].dropna()
    out(f"    volratio(hiệu lực E)      n={len(ve):3d} median={ve.median():.3f}")
    for g in ("ALLSHARE", "MSCI", "FORECAST", "DOMESTIC"):
        vv = real.loc[real["ok"] & (real["action"] == "ADD") & (real["grp"] == g),
                      "volratio_Em1"].dropna()
        if len(vv):
            out(f"    volratio {g:24s} n={len(vv):3d} median={vv.median():.3f}")

    br, degen, ntot = bracket_returns(ctx, books, real)
    out("(j) BRACKET FILL 7i (cùng cặp phiên vào/ra của L1a):")
    brm = {}
    for k in ("close", "open", "adverse", "favorable"):
        s = pd.Series(br[k], index=real.index)[mP]
        a = pa.cluster_agg(s, real["cluster"][mP])
        brm[k] = a["mean"]
        out(f"    {k:10s} mean={a['mean']:+.4%} n={a['n']}")
    out(f"    phiên bracket suy biến (H=L, phiên lấp): {degen}/{ntot}")

    fdiag = pa.foreign_diag(ctx, real[real["grp"] == "PRIM"], out)

    # ---------------- tiền ----------------
    bk = bookc["P_L1a_ADD_FTSE+MV"]
    nb = np.array([q for q in null_book if np.isfinite(q)])
    nt = np.array([q for q in null_turn if np.isfinite(q)])
    yrs = bk["n_days"] / 252.0
    real_turn = int(mP.sum()) / yrs
    z_book = (bk["ann_abn"] - nb.mean()) / nb.std(ddof=1) if len(nb) > 1 else np.nan
    out(f"\n(§13a SỔ TIỀN) span {bk['span'][0]}..{bk['span'][1]} "
        f"%có-vị-thế={bk['pct_invested']:.1%} n_ngày={bk['n_days']}")
    out(f"   abnormal: {bk['ann_abn']:+.2%}/yr Sharpe {bk['sharpe_abn']:.2f} "
        f"maxDD {bk['maxdd_abn']:.2%}")
    out(f"   raw (tiền thật): {bk['ann_raw']:+.2%}/yr Sharpe {bk['sharpe_raw']:.2f}")
    out(f"   NULL book P2 (zero-line 7g): {nb.mean():+.2%}/yr sd {nb.std(ddof=1):.2%} "
        f"→ z={z_book:+.2f}")
    out(f"   TURNOVER (luật 7k): sổ {real_turn:.1f} lệnh/yr · null {nt.mean():.1f} lệnh/yr")
    out(f"   bps/lệnh: {base['mean'] * 1e4:+.0f} bps ròng phí {FEE_RT * 1e4:.0f} bps")
    bkb1 = bookc["D4_B1_vnindex"]
    out(f"(§13b XOAY VÒNG vs chỉ số B1): {bkb1['ann_abn']:+.2%}/yr · "
        f"bps/lệnh {res.loc[res.look == 'D4_B1_vnindex', 'mean'].iloc[0] * 1e4:+.0f}")
    cb = calendar_book(ctx, ev[(ev["grp"] == "PRIM") & (ev["action"] == "ADD")], out)
    if cb:
        out(f"(§13c SỔ LỊCH 7l — mua CẢ pool thanh khoản trong đúng cửa sổ đó): "
            f"mean/lệnh={cb['mean_win']:+.4%} n_cửa_sổ={cb['n']} "
            f"ann={cb['ann']:+.2%}/yr %có-vị-thế={cb['pct_inv']:.1%}")

    # VNINDEX buy&hold cùng kỳ
    lo, hi = int(bk["days"][0]), int(bk["days"][-1])
    ir = ctx.IDXR[lo:hi + 1]
    ir = np.where(np.isfinite(ir), ir, 0.0)
    idx_ann = float(np.prod(1.0 + ir) ** (252.0 / len(ir)) - 1.0)
    out(f"   VN-Index mua-và-giữ cùng kỳ: {idx_ann:+.2%}/yr")

    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    d6 = deflated_sharpe_ratio(list(bk["abn"]), trial_sh, n_trials=N_TRIALS_DSR)
    d10 = deflated_sharpe_ratio(list(bk["abn"]), trial_sh, n_trials=N_TRIALS_NAIVE)
    out(f"(i) DSR n_trials={N_TRIALS_DSR} (7j độc lập): SR_hat={d6.sr_hat:.4f} "
        f"sr0={d6.sr0:.4f} PSR0={d6.psr_vs_zero:.3f} **DSR={d6.dsr:.3f}** (bar 0.95)")
    out(f"    DSR n_trials={N_TRIALS_NAIVE} (naive): DSR={d10.dsr:.3f}")

    # ---------------- chấm bar cơ học ----------------
    as_only = res.loc[res.look == "S3b_ADD_ALLSHARE_only", "mean"]
    as_only = float(as_only.iloc[0]) if len(as_only) else np.nan
    h1 = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mP & (real["half"] == "H1")],
                        real["cluster"][mP & (real["half"] == "H1")])["mean"]
    h2 = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mP & (real["half"] == "H2")],
                        real["cluster"][mP & (real["half"] == "H2")])["mean"]
    dose_t = [float(res.loc[res.look == f"S9_dose_T{k}", "mean"].iloc[0]) for k in (1, 2, 3)]
    n_dose = int(res.loc[res.look == "S9_dose_T1", "n_events"].iloc[0]
                 + res.loc[res.look == "S9_dose_T2", "n_events"].iloc[0]
                 + res.loc[res.look == "S9_dose_T3", "n_events"].iloc[0])

    def _half_ok(a, b):
        if not (np.isfinite(a) and np.isfinite(b)):
            return False, "NaN"
        if abs(a) < 0.003 or abs(b) < 0.003:
            return True, "INCONCLUSIVE (dải chết 7e)"
        return (a > 0) == (b > 0), "cùng dấu" if (a > 0) == (b > 0) else "ĐẢO DẤU"
    c3, c3n = _half_ok(h1, h2)
    if n_dose >= DOSE_MIN_N:
        c5 = (dose_t[0] <= dose_t[1] <= dose_t[2]) or (dose_t[2] - dose_t[0] >= 0.01)
        c5n = f"T1..T3 = {dose_t[0]:+.2%}/{dose_t[1]:+.2%}/{dose_t[2]:+.2%}, n={n_dose}"
    else:
        c5, c5n = False, f"INCONCLUSIVE-DOSE (n={n_dose} < {DOSE_MIN_N})"
    conds = {
        "1_sign_t": dict(ok=bool(base["mean"] > 0 and np.isfinite(tP) and tP >= 2.0),
                         val=f"mean={base['mean']:+.4%}, t_null={tP:+.2f}"),
        "2_economic": dict(ok=bool(base["mean"] >= 0.01),
                           val=f"{base['mean'] * 1e4:+.0f} bps/lệnh; sổ {bk['ann_abn']:+.2%}/yr"),
        "3_halves": dict(ok=bool(c3), val=f"H1={h1:+.4%} H2={h2:+.4%} → {c3n}"),
        "4_mechanism_placebo": dict(
            ok=bool(np.isfinite(as_only) and base["mean"] > as_only),
            val=f"chính={base['mean']:+.4%} vs All-Share-only={as_only:+.4%}"),
        "5_dose": dict(ok=bool(c5), val=c5n),
        "6_crash_strip": dict(ok=bool(np.isfinite(z_strip) and z_strip >= 1.0),
                              val=f"real={st['mean']:+.4%} vs null-strip {ns.mean():+.4%}, z={z_strip:+.2f}"),
        "7_dsr": dict(ok=bool(d6.dsr > 0.95),
                      val=f"DSR(n=6)={d6.dsr:.3f}; DSR(n=10)={d10.dsr:.3f}; PSR0={d6.psr_vs_zero:.3f}"),
        "8_volume": dict(ok=bool(np.isfinite(z_vol) and v.median() >= VOLRATIO_BAR and z_vol >= 2.0),
                         val=f"volratio(sR)={v.median():.3f}, z={z_vol:+.2f}"),
    }
    n_ok = sum(1 for c in conds.values() if c["ok"])
    power = "OK"
    if n_cl < MIN_CLUSTERS:
        power = "INCONCLUSIVE-POWER"
    elif n_add < MIN_ADD_POWER:
        power = "PARKED-BLOCKED-POWER"
    if not conds["1_sign_t"]["ok"]:
        verdict = "KILL"
    elif n_ok == 8:
        verdict = "PROMISING"
    elif conds["1_sign_t"]["ok"] and conds["2_economic"]["ok"]:
        verdict = "PARKED"
    else:
        verdict = "KILL"
    if power != "OK":
        verdict = power
    if verdict == "PROMISING" and np.isfinite(brm["adverse"]) and brm["adverse"] <= 0:
        verdict = "PARKED"          # §10: trần verdict khi bracket 7i đầu dưới ≤ 0

    out("\n================ PASS-BAR §10 (chấm cơ học) ================")
    for k, c in conds.items():
        out(f"  {'✅' if c['ok'] else '❌'} {k:22s} {c['val']}")
    out(f"  → {n_ok}/8 · POWER={power} · VERDICT (cơ học) = {verdict}")

    vj = dict(campaign="vn-foreign-index-add-2026-09",
              prereg_sha256=hashlib.sha256(open(os.path.join(HERE, "PREREG.md"), "rb")
                                           .read()).hexdigest(),
              events_csv_sha256=hashlib.sha256(open(FX_CSV, "rb").read()).hexdigest(),
              run_utc=pd.Timestamp.utcnow().isoformat(),
              n_add=n_add, n_clusters=n_cl, conditions=conds, n_conditions_met=n_ok,
              power=power, verdict=verdict,
              bracket_7i={k: (None if not np.isfinite(vv) else float(vv))
                          for k, vv in brm.items()},
              price_baseline_ratio=(None if not np.isfinite(ratio_g) else float(ratio_g)),
              book=dict(ann_abn=float(bk["ann_abn"]), ann_raw=float(bk["ann_raw"]),
                        sharpe_abn=float(bk["sharpe_abn"]), maxdd=float(bk["maxdd_abn"]),
                        pct_invested=float(bk["pct_invested"]),
                        trades_per_year=float(real_turn),
                        null_trades_per_year=float(nt.mean()),
                        null_ann=float(nb.mean()), z_vs_null=float(z_book),
                        vnindex_ann=float(idx_ann)),
              calendar_book=cb, dsr_n_trials_independent=N_TRIALS_DSR,
              dsr_n_trials_naive=N_TRIALS_NAIVE)
    with open(os.path.join(outdir, "verdict.json"), "w", encoding="utf-8") as f:
        json.dump(vj, f, ensure_ascii=False, indent=2, default=str)

    cols = [c for c in real.columns if not c.startswith("flag_")]
    real[cols].to_csv(os.path.join(outdir, "events_used.csv"), index=False)
    out(f"\n[done] {time.time() - t0s:.0f}s")
    return res, real, bookc


# ==================================== MAIN ====================================
def build_ctx(scratch: str, out):
    panel = build_panel(scratch)
    cal = panel["calendar"]
    listing = pd.read_csv(LISTING_CSV)
    have = set(panel["close"].columns)
    fx = load_foreign_events(cal, have)
    dom = load_domestic_events(cal, have)
    ev = pd.concat([fx, dom], ignore_index=True, sort=False)
    ev.attrs["drops"] = fx.attrs["drops"]
    ev = finalize_events(ev, cal)
    ctx = pa.Ctx(panel, listing, ev)
    # --- §17-1: KHÔNG loại thành viên VN30/VNDIAMOND/VNFINLEAD khỏi pool control ---
    hist_ok = np.isfinite(ctx.MOM) & np.isfinite(ctx.ADVL)
    ctx.ELIG = (ctx.TRADED & (ctx.ADV >= pa.MIN_ADV) & (ctx.CLOSE >= pa.MIN_PRICE)
                & ctx.IS_HSX[None, :] & hist_ok)
    ctx.OPEN = panel["open"].values.astype(np.float64)
    ctx.HIGH = panel["high"].values.astype(np.float64)
    ctx.LOW = panel["low"].values.astype(np.float64)
    ev = attach_dose(ctx, ev, out)
    return ctx, ev


def data_gate(ev: pd.DataFrame, ctx, out) -> bool:
    ok = True
    for ix in PRIMARY:
        n = int(((ev["grp"] == "PRIM") & (ev["action"] == "ADD")
                 & ev["idx_label"].str.contains(ix.split("_")[0] if ix.startswith("FTSE") else "MV")).sum())
        good = n >= GATE_MIN_ADD_PER_INDEX
        ok &= good
        out(f"[GATE] ADD PIT {ix}: {n} (bar ≥ {GATE_MIN_ADD_PER_INDEX}) {'OK' if good else 'FAIL'}")
    last = ctx.cal[-1]
    good = last >= pd.Timestamp("2026-08-28")
    ok &= good
    out(f"[GATE] bar cuối panel = {last.date()} (bar ≥ 2026-08-28) {'OK' if good else 'FAIL'}")
    ncl = int(ev.loc[(ev["grp"] == "PRIM") & (ev["action"] == "ADD"), "cluster"].nunique())
    out(f"[GATE] cụm look chính = {ncl} (bar ≥ {MIN_CLUSTERS}) "
        f"{'OK' if ncl >= MIN_CLUSTERS else 'INCONCLUSIVE-POWER'}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["test", "smoke", "dress"], required=True)
    ap.add_argument("--scratch", required=True)
    a = ap.parse_args()
    lines = []

    def out(s=""):
        print(s, flush=True)
        lines.append(str(s))

    out(f"# vn-foreign-index-add-2026-09 · mode={a.mode} · "
        f"{pd.Timestamp.utcnow():%Y-%m-%dT%H:%M:%SZ}")
    out(f"# foreign_index_events.csv sha256 = "
        f"{hashlib.sha256(open(FX_CSV, 'rb').read()).hexdigest()}")
    out(f"# PREREG.md sha256 = "
        f"{hashlib.sha256(open(os.path.join(HERE, 'PREREG.md'), 'rb').read()).hexdigest()}")
    ctx, ev = build_ctx(a.scratch, out)
    out(f"# panel: {ctx.N} mã · {ctx.T} phiên · {ctx.cal[0].date()}..{ctx.cal[-1].date()}")
    gate_ok = data_gate(ev, ctx, out)
    if a.mode == "test":
        if not gate_ok:
            out("[ABORT] DATA GATE FAIL — không chạy TEST")
            open(os.path.join(HERE, "out_run.txt"), "w", encoding="utf-8").write(
                "\n".join(lines) + "\n")
            return
        run_test(ctx, ev, out, a.scratch)
        p = os.path.join(HERE, "out_run.txt")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"\nwrote {p}")
    elif a.mode == "dress":
        rng = np.random.default_rng(4242)
        fa, fe, _ = pa.placebo_draws(ctx, ev, rng, 1, "P2")[0]
        keep = fa >= 0
        ev2 = ev[keep].reset_index(drop=True).copy()
        ev2["sA"], ev2["sE"] = fa[keep], fe[keep]
        ev2["sF"], ev2["sR"] = ev2["sA"] + 1, ev2["sE"] - 1
        run_test(ctx, ev2, out, a.scratch, dry=True)
        open(os.path.join(a.scratch, "out_dress.txt"), "w", encoding="utf-8").write(
            "\n".join(lines) + "\n")
    else:
        spec = importlib.util.spec_from_file_location(
            "fx_qa_smoke", os.path.join(HERE, "qa_smoke.py"))
        qs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qs)
        qs.run(ctx, ev, out, sys.modules[__name__])
        p = os.path.join(HERE, "out_smoke.txt")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"\nwrote {p}")


if __name__ == "__main__":
    main()
