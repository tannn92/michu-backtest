"""harness.py — `vn-index-add-2026-09`

Event study: hiệu ứng THÊM/LOẠI khỏi rổ VN30 / VNDIAMOND / VNFINLEAD trên cổ phiếu VN.

MỌI hằng số ở đây được ĐÓNG BĂNG bởi `PREREG.md` (sha256 trong `PREREG.sha256`).
Không sửa hằng số sau khi freeze; mọi lệch phải ghi trong `FINDINGS.md` mục DEVIATIONS.

Chỉ ĐỌC dữ liệu. Không đặt lệnh, không ghi vào `data_store`, không đụng hlbot/live.

Chạy:
    python harness.py --mode test   --scratch <dir>     # TEST một lần (Giai đoạn 2)
    python harness.py --mode smoke  --scratch <dir>     # plumbing MÙ (Giai đoạn 1)

`--mode smoke` KHÔNG BAO GIỜ in thống kê của event thật: nó thay toàn bộ ngày event bằng
ngày giả (seeded) rồi in chẩn đoán đường ống + QA-sim (ORACLE / NULL / LAG / COST).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pickle
import sys
import time
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd

REPO = "."
sys.path.insert(0, os.path.join(REPO, "research", "vn-graveyard-transfer-2026-09"))
sys.path.insert(0, REPO)
import vn_store  # noqa: E402  (panel builder, imported unchanged — PREREG §3)

warnings.filterwarnings("ignore", category=RuntimeWarning)

# ============================ HẰNG SỐ ĐÓNG BĂNG (PREREG) ============================
EVENTS_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/index_membership.csv")
SNAP_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/index_membership_snapshots.csv")
LISTING_CSV = os.path.join(REPO, "data_store/stock_vn/_meta/listing_20260902.csv")
STORE = os.path.join(REPO, "data_store/stock_vn")
FIN_DIR = os.path.join(REPO, "data_store/stock_vn_alt/financials")
FOREIGN_DIR = os.path.join(REPO, "data_store/stock_vn_alt/foreign")

FEE_ENTRY = 0.0015                      # PREREG §8 — 0,15% phí mua
FEE_EXIT = 0.0025                       # 0,15% phí bán + 0,10% thuế bán
FEE_RT = FEE_ENTRY + FEE_EXIT           # 40 bps round-trip
COST_STRESS = 1.5                       # §12(a)

K_CTRL = 3                              # §6 — 3 mã control gần nhất
MIN_ADV = 1e9                           # VND / phiên (median 60 phiên)
MIN_PRICE = 1000.0                      # VND
HIST_MIN = 127                          # phiên (đủ cho mom126)
MIN_OBS_FRAC = 0.80                     # §5 — luật 7b, CẤM nansum trần
EXCLUDE_EVENT_WINDOW = 60               # ±60 phiên: mã event không được làm control

LAG_IMPUTE = {                          # §4-4, ngày lịch
    ("VN30", "pre2019"): 7,
    ("VN30", "post2019"): 14,
    ("VNDIAMOND", "any"): 15,
    ("VNFINLEAD", "any"): 14,
}
VN30_ERA_SPLIT = pd.Timestamp("2019-01-01")
BASKET_DERIVED_PERIODS = {"2013-07", "2015-07", "2019-01"}   # §4-6

SETTLE_SWITCH = pd.Timestamp("2022-08-29")   # §8 — T+2 nhận buổi sáng từ ngày này
SETTLE_BEFORE, SETTLE_AFTER = 3, 2           # số phiên tối thiểu giữ
LIM_DEFER_MAX = 3                            # §8

ETF_MAP = {                                  # §7 — đóng băng
    "VN30": ["E1VFVN30", "FUESSV30", "FUEMAV30", "FUEKIV30"],
    "VNDIAMOND": ["FUEVFVND", "FUEMAVND", "FUEKIVND", "FUEBFVND", "FUEABVND", "FUETPVND"],
    "VNFINLEAD": ["FUESSVFL"],
}
ETF_ERA = pd.Timestamp("2016-01-07")         # §3 — mốc neo bằng dữ liệu
HALF_SPLIT = pd.Timestamp("2019-01-01")      # §9 — chia đôi thời gian

B_PLACEBO = 200                              # §9
SHIFT_MIN, SHIFT_MAX = 60, 750               # phiên
RESAMPLE_MAX = 20
SEED = 20260903
N_TRIALS_DSR = 20                            # §11
CRASH_STRIP_K = 3                            # §10 #6
VOLRATIO_BAR = 1.30                          # §10 #8
INDICES = ["VN30", "VNDIAMOND", "VNFINLEAD"]

W_PRE, W_ANN, W_POST = 20, 2, 20             # §5 độ dài cửa sổ


# ================================== PANEL / CONTEXT ==================================
class Ctx:
    """Mọi ma trận panel + đặc trưng, dưới dạng numpy để matching chạy nhanh."""

    def __init__(self, panel: dict, listing: pd.DataFrame, events: pd.DataFrame):
        self.cal = panel["calendar"]
        self.cols = list(panel["close"].columns)
        self.cidx = {s: i for i, s in enumerate(self.cols)}
        self.T, self.N = len(self.cal), len(self.cols)

        self.R = panel["ret"].values.astype(np.float64)
        self.TRADED = panel["traded"].values.astype(bool)
        self.LIMUP = panel["lim_up"].values.astype(bool)
        self.LIMDN = panel["lim_dn"].values.astype(bool)
        close = panel["close"]
        vol = panel["volume"]
        turn = panel["turnover"]

        adv = turn.rolling(60, min_periods=40).median()
        self.ADV = adv.values.astype(np.float64)
        self.ADVL = np.log(np.where(self.ADV > 0, self.ADV, np.nan))
        self.MOM = (close / close.shift(126) - 1.0).values.astype(np.float64)
        self.CLOSE = close.values.astype(np.float64)
        self.VOL = vol.values.astype(np.float64)
        # volratio baseline: median volume trên [s-65, s-6]  (PREREG §10 #8)
        self.VOLMED = vol.rolling(60, min_periods=40).median().shift(6).values.astype(np.float64)

        idx = panel["index"].reindex(self.cal)
        self.IDXR = idx.pct_change().values.astype(np.float64)

        # ---- sàn + ngành (từ listing) ----
        lst = listing.copy()
        lst["symbol"] = lst["symbol"].astype(str).str.upper()
        exch = dict(zip(lst["symbol"], lst["exchange"].astype(str)))
        sec = dict(zip(lst["symbol"], lst["icb_code2"]))
        self.IS_HSX = np.array([exch.get(s, "") == "HSX" for s in self.cols])
        self.SECTOR = np.array(
            [int(sec[s]) if s in sec and pd.notna(sec[s]) else -1 for s in self.cols])

        # ---- thành viên PIT của 3 rổ ----
        self.MEMBER = self._build_membership()

        # ---- mã event trong ±60 phiên (không được làm control) ----
        self.EVWIN = np.zeros((self.T, self.N), dtype=bool)
        for _, r in events.iterrows():
            i = self.cidx.get(r["symbol"])
            if i is None:
                continue
            a = int(r["sA"])
            lo, hi = max(0, a - EXCLUDE_EVENT_WINDOW), min(self.T - 1, a + EXCLUDE_EVENT_WINDOW)
            self.EVWIN[lo:hi + 1, i] = True

        # ---- pool đủ điều kiện làm control (PREREG §6) ----
        hist_ok = np.isfinite(self.MOM) & np.isfinite(self.ADVL)
        self.ELIG = (self.TRADED & (self.ADV >= MIN_ADV) & (self.CLOSE >= MIN_PRICE)
                     & self.IS_HSX[None, :] & hist_ok & ~self.MEMBER)

        # ---- turnover ETF theo rổ (dose D1) ----
        self.ETFTURN = {}
        for ix, etfs in ETF_MAP.items():
            tot = np.zeros(self.T)
            for e in etfs:
                df = vn_store.read_symbol(STORE, e)
                if df is None or df.empty:
                    continue
                d = df[df["volume"].fillna(0) > 0]
                if d.empty:
                    continue
                t = (d["close"].astype(float) * vn_store.SCALE_TO_VND
                     * d["volume"].astype(float))
                t = t.reindex(self.cal).rolling(60, min_periods=20).median().fillna(0.0)
                tot = tot + t.values
            self.ETFTURN[ix] = tot

    def _build_membership(self) -> np.ndarray:
        """MEMBER = hợp của 3 rổ (dùng loại control); MEMBER_IX[ix] = từng rổ riêng."""
        snap = pd.read_csv(SNAP_CSV)
        # 1 snapshot có effective_date = "2021-04" (VNFINLEAD VND ad-hoc, không rõ ngày)
        # -> coerce + drop; cùng dòng đã bị §4-2b loại khỏi tập event.
        snap["effective_date"] = pd.to_datetime(snap["effective_date"], errors="coerce")
        n_bad = int(snap["effective_date"].isna().sum())
        if n_bad:
            print(f"[membership] bỏ {n_bad} dòng snapshot không có ngày hợp lệ")
        snap = snap[snap["effective_date"].notna()]
        M = np.zeros((self.T, self.N), dtype=bool)
        self.MEMBER_IX = {}
        for ix, g in snap.groupby("index"):
            Mi = np.zeros((self.T, self.N), dtype=bool)
            dates = sorted(g["effective_date"].unique())
            for k, d in enumerate(dates):
                lo = int(self.cal.searchsorted(pd.Timestamp(d), side="left"))
                hi = (int(self.cal.searchsorted(pd.Timestamp(dates[k + 1]), side="left"))
                      if k + 1 < len(dates) else self.T)
                if lo >= self.T:
                    continue
                members = g[g["effective_date"] == d]["symbol"].astype(str).str.upper()
                jj = [self.cidx[s] for s in members if s in self.cidx]
                if jj:
                    M[lo:hi, jj] = True
                    Mi[lo:hi, jj] = True
            self.MEMBER_IX[ix] = Mi
        return M


# ==================================== SỰ KIỆN ====================================
def load_events(ctx_cal: pd.DatetimeIndex, have_symbols: set) -> pd.DataFrame:
    """PREREG §4 — nạp + làm sạch + quy nạp announce + ánh xạ sang phiên."""
    df = pd.read_csv(EVENTS_CSV)
    n0 = len(df)
    df = df[~df["review_period"].astype(str).str.startswith("GAP")].copy()   # §4-1
    n_gap = n0 - len(df)
    df["symbol"] = df["symbol"].astype(str).str.upper()
    n_before = len(df)
    df = df[df["symbol"].isin(have_symbols)]                                 # §4-2
    n_nosym = n_before - len(df)
    n_before = len(df)
    df = df[df["effective_date"].notna()]                                    # §4-2b
    n_noeff = n_before - len(df)
    df = df.drop_duplicates(["index", "symbol", "action", "effective_date"])  # §4-3

    df["eff"] = pd.to_datetime(df["effective_date"])
    df["ann_raw"] = pd.to_datetime(df["announce_date"], errors="coerce")
    src = (df["announce_date_source"].astype(str)
           if "announce_date_source" in df.columns else pd.Series("", index=df.index))

    def _impute(r):                                                          # §4-4
        if pd.notna(r["ann_raw"]):
            return r["ann_raw"]
        if r["index"] == "VN30":
            key = ("VN30", "pre2019" if r["eff"] < VN30_ERA_SPLIT else "post2019")
        else:
            key = (r["index"], "any")
        return r["eff"] - pd.Timedelta(days=LAG_IMPUTE[key])

    df["A"] = df.apply(_impute, axis=1)
    df["ann_imputed"] = (src != "article").values                            # §4-6
    df["basket_derived"] = df["review_period"].astype(str).isin(BASKET_DERIVED_PERIODS)
    df["date_quality"] = np.where(df["ann_imputed"] | df["basket_derived"],
                                  "derived", "verified")

    df["sA"] = [int(ctx_cal.searchsorted(d, side="right")) - 1 for d in df["A"]]   # §4-5
    df["sE"] = [int(ctx_cal.searchsorted(d, side="left")) for d in df["eff"]]
    df["cluster"] = (df["index"] + "|" + df["effective_date"].astype(str)
                     + "|" + df["action"])                                    # §4-7
    df["era_etf"] = np.where(df["eff"] >= ETF_ERA, "etf", "pre_etf")
    df["half"] = np.where(df["eff"] >= HALF_SPLIT, "H2", "H1")
    df = df.reset_index(drop=True)
    df.attrs["drops"] = dict(gap=n_gap, no_symbol=n_nosym, no_effective=n_noeff)
    return df


def attach_dose(ctx: Ctx, ev: pd.DataFrame) -> pd.DataFrame:
    """PREREG §7 — dose1 = ETFturn60(index)/ADV60(stock); dose2 = mcap/ADV60 (2018+)."""
    d1, d2 = [], []
    fin_cache: dict[str, pd.DataFrame | None] = {}
    for _, r in ev.iterrows():
        i = ctx.cidx.get(r["symbol"])
        s = int(r["sA"]) - 1
        if i is None or s < 0 or s >= ctx.T:
            d1.append(np.nan); d2.append(np.nan); continue
        adv = ctx.ADV[s, i]
        etf = ctx.ETFTURN[r["index"]][s] if r["index"] in ctx.ETFTURN else 0.0
        d1.append(etf / adv if np.isfinite(adv) and adv > 0 else np.nan)
        # dose2
        sym = r["symbol"]
        if sym not in fin_cache:
            p = os.path.join(FIN_DIR, sym, "ratio.parquet")
            try:
                f = pd.read_parquet(p) if os.path.exists(p) else None
            except Exception:
                f = None
            if f is not None and "numberofsharesmktcap" in f.columns:
                f = f[["year", "quarter", "numberofsharesmktcap"]].dropna()
                # ngày kết thúc quý
                f["pend"] = pd.to_datetime(
                    f["year"].astype(int).astype(str) + "-"
                    + (f["quarter"].astype(int) * 3).astype(str) + "-01") + pd.offsets.MonthEnd(0)
                f = f.sort_values("pend")
            else:
                f = None
            fin_cache[sym] = f
        f = fin_cache[sym]
        v = np.nan
        if f is not None:
            cut = r["A"] - pd.Timedelta(days=45)                # PIT §7
            g = f[f["pend"] <= cut]
            if len(g) and np.isfinite(ctx.CLOSE[s, i]) and np.isfinite(adv) and adv > 0:
                mcap = float(g["numberofsharesmktcap"].iloc[-1]) * ctx.CLOSE[s, i]
                v = mcap / adv
        d2.append(v)
    ev = ev.copy()
    ev["dose1"] = d1
    ev["dose2"] = d2
    for c, out in (("dose1", "dose1_t"), ("dose2", "dose2_t")):
        x = ev[c]
        lab = pd.Series(index=ev.index, dtype="object")
        for act in ("ADD", "DROP"):
            m = (ev["action"] == act) & x.notna()
            if m.sum() >= 6:
                lab[m] = pd.qcut(x[m], 3, labels=["T1", "T2", "T3"], duplicates="drop")
        ev[out] = lab
    return ev


# ================================== MATCH CONTROL ==================================
def pick_controls(ctx: Ctx, s_ref: int, i: int):
    """PREREG §6 — k=3 mã gần nhất theo (log ADV60, mom126), match cứng ngành nếu đủ."""
    if s_ref < 0 or s_ref >= ctx.T:
        return None, False
    z1, z2 = ctx.ADVL[s_ref], ctx.MOM[s_ref]
    if not (np.isfinite(z1[i]) and np.isfinite(z2[i])):
        return None, False
    valid = ctx.ELIG[s_ref] & ~ctx.EVWIN[s_ref] & np.isfinite(z1) & np.isfinite(z2)
    valid[i] = False
    relaxed = False
    pool = valid & (ctx.SECTOR == ctx.SECTOR[i]) if ctx.SECTOR[i] >= 0 else valid.copy()
    if pool.sum() < K_CTRL:
        pool, relaxed = valid, True
    if pool.sum() < K_CTRL:
        return None, relaxed
    sd1 = z1[pool].std() or 1.0
    sd2 = z2[pool].std() or 1.0
    d = ((z1 - z1[i]) / sd1) ** 2 + ((z2 - z2[i]) / sd2) ** 2
    jj = np.where(pool)[0]
    sel = jj[np.argsort(d[jj], kind="stable")[:K_CTRL]]
    return sel, relaxed


# ==================================== CỬA SỔ ====================================
def settle_sessions(ctx: Ctx, s: int) -> int:
    return SETTLE_BEFORE if ctx.cal[s] < SETTLE_SWITCH else SETTLE_AFTER


def window_for(ctx: Ctx, kind: str, i: int, sA: int, sE: int):
    """Trả (t0, t1, flag). BHAR trên [t0,t1] = mua close(t0-1), bán close(t1)."""
    T = ctx.T
    if kind == "pre":
        return sA - W_PRE, sA - 1, "ok"
    if kind == "ann":
        return sA, sA + W_ANN, "ok"
    if kind == "run":
        return sA + 2, sE - 1, "ok"
    if kind == "eff":
        return sE - 1, sE + 1, "ok"
    if kind == "post":
        return sE + 1, sE + W_POST, "ok"
    # --- các kind giao dịch thật: L1a / L1b / delay ---
    delay = 1 if kind == "delay" else 0
    e0 = sA + 1 + delay
    k = 0
    while 0 <= e0 < T and ctx.LIMUP[e0, i] and k < LIM_DEFER_MAX:
        e0 += 1; k += 1
    if not (0 <= e0 < T) or ctx.LIMUP[e0, i]:
        return None, None, "UNTRADABLE_ENTRY"
    x = sE - 1
    if kind in ("L1a", "delay"):
        x = max(x, e0 + settle_sessions(ctx, e0))
    k = 0
    while 0 <= x < T and ctx.LIMDN[x, i] and k < LIM_DEFER_MAX:
        x += 1; k += 1
    if not (0 <= x < T):
        return None, None, "OUT_OF_PANEL"
    if x <= e0:
        return None, None, "NO_HOLD"
    return e0 + 1, x, ("settlement_forced" if (kind in ("L1a", "delay") and x > sE - 1)
                       else "ok")


def bhar(ctx: Ctx, i: int, ctrl, t0: int, t1: int):
    """BHAR vs B2 (control) và B1 (VNINDEX) + CAR; None nếu trượt min_obs (luật 7b)."""
    if t0 is None or t1 is None or t0 < 0 or t1 >= ctx.T or t1 < t0:
        return None
    n = t1 - t0 + 1
    ri = ctx.R[t0:t1 + 1, i]
    ok = np.isfinite(ri) & ctx.TRADED[t0:t1 + 1, i]
    if ok.sum() < MIN_OBS_FRAC * n:
        return None
    rc = np.nanmean(ctx.R[t0:t1 + 1][:, ctrl], axis=1) if ctrl is not None else None
    if rc is None:
        return None
    n_ctrl_nan = int((~np.isfinite(rc[ok])).sum())
    rc = np.where(np.isfinite(rc), rc, 0.0)
    rb = ctx.IDXR[t0:t1 + 1]
    rb = np.where(np.isfinite(rb), rb, 0.0)
    gi = float(np.prod(1.0 + ri[ok]) - 1.0)
    gc = float(np.prod(1.0 + rc[ok]) - 1.0)
    gb = float(np.prod(1.0 + rb[ok]) - 1.0)
    return dict(bhar_b2=gi - gc, bhar_b1=gi - gb, raw=gi,
                car_b2=float(np.sum(ri[ok] - rc[ok])), n_obs=int(ok.sum()), n_win=n,
                ctrl_nan=n_ctrl_nan)


def volratio(ctx: Ctx, i: int, s: int) -> float:
    if s < 0 or s >= ctx.T:
        return np.nan
    base = ctx.VOLMED[s, i]
    if not np.isfinite(base) or base <= 0 or not ctx.TRADED[s, i]:
        return np.nan
    return float(ctx.VOL[s, i] / base)


# ============================== TÍNH TOÀN BỘ SỰ KIỆN ==============================
KINDS = ["L1a", "L1b", "delay", "run", "pre", "ann", "eff", "post"]


def compute_events(ctx: Ctx, ev: pd.DataFrame, sA: np.ndarray, sE: np.ndarray,
                   inject: dict | None = None):
    """Một lượt qua toàn bộ event -> DataFrame metric + list vị thế cho sổ tiền.

    `inject` (chỉ dùng bởi qa_smoke): {'kind':..., 'per_day': x, 'shift': k} bơm một
    abnormal return nhân tạo vào cửa sổ để kiểm ORACLE / LAG-SHIFT.
    """
    rows, books = [], defaultdict(list)
    for e in range(len(ev)):
        r = ev.iloc[e]
        i = ctx.cidx.get(r["symbol"])
        rec = dict(idx=r["index"], symbol=r["symbol"], action=r["action"],
                   cluster=r["cluster"], half=r["half"], era_etf=r["era_etf"],
                   date_quality=r["date_quality"], ann_imputed=bool(r["ann_imputed"]),
                   basket_derived=bool(r["basket_derived"]),
                   dose1_t=r.get("dose1_t"), dose2_t=r.get("dose2_t"),
                   dose1=r.get("dose1"), effective_date=r["effective_date"],
                   sA=int(sA[e]), sE=int(sE[e]), ok=False)
        if i is None:
            rows.append(rec); continue
        a, x = int(sA[e]), int(sE[e])
        ctrl, relaxed = pick_controls(ctx, a - 1, i)
        rec["sector_relaxed"] = relaxed
        if ctrl is None:
            rec["fail"] = "NO_CONTROL"; rows.append(rec); continue
        rec["ok"] = True
        rec["ctrl"] = "|".join(ctx.cols[j] for j in ctrl)
        for kind in KINDS:
            t0, t1, flag = window_for(ctx, kind, i, a, x)
            rec[f"flag_{kind}"] = flag
            res = bhar(ctx, i, ctrl, t0, t1) if t0 is not None else None
            if res is None:
                rec[f"{kind}_b2"] = np.nan; rec[f"{kind}_b1"] = np.nan
                rec[f"{kind}_n"] = 0
                continue
            b2, b1 = res["bhar_b2"], res["bhar_b1"]
            if inject is not None and kind == inject["kind"]:
                k = inject.get("shift", 0)
                nb = max(0, (t1 - t0 + 1) - k)
                b2 += inject["per_day"] * nb
                b1 += inject["per_day"] * nb
            rec[f"{kind}_b2"] = b2
            rec[f"{kind}_b1"] = b1
            rec[f"{kind}_raw"] = res["raw"]
            rec[f"{kind}_n"] = res["n_obs"]
            rec[f"{kind}_len"] = res["n_win"]
            rec[f"{kind}_ctrlnan"] = res["ctrl_nan"]
            books[kind].append((e, t0, t1, i, ctrl))
        rec["volratio_Em1"] = volratio(ctx, i, x - 1)
        rec["volratio_E"] = volratio(ctx, i, x)
        rows.append(rec)
    return pd.DataFrame(rows), books


# ==================================== SỔ TIỀN ====================================
def build_book(ctx: Ctx, positions, cost_mult: float = 1.0, inject=None,
               bench: str = "b2"):
    """EW trên các vị thế mở đồng thời; tiền mặt (0%) khi rỗng. PREREG §13."""
    raw_d, abn_d = defaultdict(list), defaultdict(list)
    for (_e, t0, t1, i, ctrl) in positions:
        ri = ctx.R[t0:t1 + 1, i]
        if bench == "b1":
            rc = ctx.IDXR[t0:t1 + 1]
        else:
            rc = np.nanmean(ctx.R[t0:t1 + 1][:, ctrl], axis=1)
        rc = np.where(np.isfinite(rc), rc, 0.0)
        ri = np.where(np.isfinite(ri), ri, 0.0)
        for k, d in enumerate(range(t0, t1 + 1)):
            c = 0.0
            if k == 0:
                c += FEE_ENTRY * cost_mult
            if d == t1:
                c += FEE_EXIT * cost_mult
            inj = inject if inject else 0.0
            raw_d[d].append(ri[k] + inj - c)
            abn_d[d].append(ri[k] - rc[k] + inj - c)
    if not raw_d:
        return None
    lo, hi = min(raw_d), max(raw_d)
    days = np.arange(lo, hi + 1)
    raw = np.array([np.mean(raw_d[d]) if d in raw_d else 0.0 for d in days])
    abn = np.array([np.mean(abn_d[d]) if d in abn_d else 0.0 for d in days])
    inv = np.array([1.0 if d in raw_d else 0.0 for d in days])
    yrs = len(days) / 252.0
    def _ann(x):
        return float(np.prod(1.0 + x) ** (1.0 / yrs) - 1.0) if yrs > 0 else np.nan
    def _sh(x):
        sd = x.std(ddof=1)
        return float(x.mean() / sd * np.sqrt(252)) if sd > 0 else np.nan
    eq = np.cumprod(1.0 + abn)
    dd = float((eq / np.maximum.accumulate(eq) - 1.0).min())
    return dict(days=days, raw=raw, abn=abn, ann_raw=_ann(raw), ann_abn=_ann(abn),
                sharpe_abn=_sh(abn), sharpe_raw=_sh(raw), maxdd_abn=dd,
                pct_invested=float(inv.mean()), n_days=len(days),
                sharpe_daily_abn=float(abn.mean() / abn.std(ddof=1)) if abn.std(ddof=1) > 0 else 0.0,
                span=(ctx.cal[lo].date(), ctx.cal[hi].date()))


# ==================================== LOOK SPEC ====================================
def _sub(**kw):
    def f(df):
        m = pd.Series(True, index=df.index)
        for k, v in kw.items():
            m &= (df[k] == v)
        return m
    return f


LOOKS = [  # (tên, action, kind, lọc, cost_mult, bench) — PREREG §11, ĐÓNG, n_trials = 20
    ("01_L1a_ADD_B2",        "ADD", "L1a",   None, 1.0, "b2"),
    ("02_L1b_ADD_B2",        "ADD", "L1b",   None, 1.0, "b2"),
    ("03_L1a_ADD_B1",        "ADD", "L1a",   None, 1.0, "b1"),
    ("04_L1a_ADD_VN30",      "ADD", "L1a",   _sub(idx="VN30"), 1.0, "b2"),
    ("05_L1a_ADD_VNDIAMOND", "ADD", "L1a",   _sub(idx="VNDIAMOND"), 1.0, "b2"),
    ("06_L1a_ADD_VNFINLEAD", "ADD", "L1a",   _sub(idx="VNFINLEAD"), 1.0, "b2"),
    ("07_L1a_ADD_preETF",    "ADD", "L1a",   _sub(era_etf="pre_etf"), 1.0, "b2"),
    ("08_L1a_ADD_ETFera",    "ADD", "L1a",   _sub(era_etf="etf"), 1.0, "b2"),
    ("09_L1a_ADD_doseT1",    "ADD", "L1a",   _sub(dose1_t="T1"), 1.0, "b2"),
    ("10_L1a_ADD_doseT2",    "ADD", "L1a",   _sub(dose1_t="T2"), 1.0, "b2"),
    ("11_L1a_ADD_doseT3",    "ADD", "L1a",   _sub(dose1_t="T3"), 1.0, "b2"),
    ("12_Wpost_ADD",         "ADD", "post",  None, 1.0, "b2"),
    ("13_Wann_ADD",          "ADD", "ann",   None, 1.0, "b2"),
    ("14_Weff_ADD",          "ADD", "eff",   None, 1.0, "b2"),
    ("15_Wpre_ADD",          "ADD", "pre",   None, 1.0, "b2"),
    ("16_Wrun_DROP",         "DROP", "run",  None, 1.0, "b2"),
    ("17_Wpost_DROP",        "DROP", "post", None, 1.0, "b2"),
    ("18_L1a_ADD_cost15",    "ADD", "L1a",   None, COST_STRESS, "b2"),
    ("19_L1a_ADD_delay",     "ADD", "delay", None, 1.0, "b2"),
    ("20_L1a_ADD_doseD2T3",  "ADD", "L1a",   _sub(dose2_t="T3"), 1.0, "b2"),
]
assert len(LOOKS) == N_TRIALS_DSR


def look_mask(df: pd.DataFrame, action: str, sub) -> pd.Series:
    m = df["ok"] & (df["action"] == action)
    if sub is not None:
        m = m & sub(df)
    return m


def look_metric(df: pd.DataFrame, kind: str, bench: str, cost_mult: float) -> pd.Series:
    col = f"{kind}_{bench}"
    return df[col] - FEE_RT * cost_mult


def cluster_agg(x: pd.Series, cl: pd.Series) -> dict:
    """De-cluster (PREREG §9): trung bình trong cụm trước, rồi mean/median qua cụm."""
    d = pd.DataFrame({"x": x, "c": cl}).dropna(subset=["x"])
    if d.empty:
        return dict(n=0, n_cl=0, mean=np.nan, median=np.nan, mean_ev=np.nan,
                    median_ev=np.nan, sd_cl=np.nan, pos_frac=np.nan)
    g = d.groupby("c")["x"].mean()
    return dict(n=len(d), n_cl=len(g), mean=float(g.mean()), median=float(g.median()),
                mean_ev=float(d["x"].mean()), median_ev=float(d["x"].median()),
                sd_cl=float(g.std(ddof=1)) if len(g) > 1 else np.nan,
                pos_frac=float((d["x"] > 0).mean()))


def strip_top(x: pd.Series, cl: pd.Series, k: int) -> dict:
    d = pd.DataFrame({"x": x, "c": cl}).dropna(subset=["x"]).sort_values("x")
    if len(d) <= k:
        return dict(mean=np.nan, n=0)
    d = d.iloc[:-k]
    g = d.groupby("c")["x"].mean()
    return dict(mean=float(g.mean()), n=len(d))


# ==================================== PLACEBO ====================================
def placebo_draws(ctx: Ctx, ev: pd.DataFrame, rng: np.random.Generator, B: int,
                  mode: str = "P2"):
    """Sinh B bộ (sA', sE') — P2 dịch CẢ CỤM cùng một offset; P1 dịch từng event."""
    sA0, sE0 = ev["sA"].values.astype(int), ev["sE"].values.astype(int)
    span = sE0 - sA0
    T = ctx.T
    lo_need = W_PRE + HIST_MIN + 2
    groups = (ev.groupby("cluster").indices if mode == "P2"
              else {k: np.array([k]) for k in range(len(ev))})
    out = []
    for _ in range(B):
        a = sA0.copy(); e = sE0.copy()
        for _key, idxs in groups.items():
            for _try in range(RESAMPLE_MAX):
                d = int(rng.integers(SHIFT_MIN, SHIFT_MAX + 1)) * (1 if rng.random() < .5 else -1)
                na, ne = sA0[idxs] + d, sE0[idxs] + d
                if (na - lo_need).min() >= 0 and (ne + W_POST + 2).max() < T:
                    a[idxs], e[idxs] = na, ne
                    break
            else:
                a[idxs], e[idxs] = -1, -1        # bỏ cụm trong draw này
        out.append((a, e, span))
    return out


# ==================================== CHẠY TEST ====================================
def foreign_diag(ctx: Ctx, real: pd.DataFrame, out):
    """PREREG §12(h) — chẩn đoán dòng tiền khối ngoại quanh W_eff (event từ 2016-11).

    z = (tổng net_val trên [sE-1, sE+1] / ADV60) so với chính thống kê đó trên nền
    [sE-250, sE-10] ∪ [sE+10, sE+250] của cùng mã. Chỉ chẩn đoán, không vào pass-bar.
    """
    cache: dict[str, np.ndarray | None] = {}
    res = {"ADD": [], "DROP": []}
    n_have = 0
    for _, r in real.iterrows():
        if not r["ok"]:
            continue
        sym = r["symbol"]
        if sym not in cache:
            fp = os.path.join(FOREIGN_DIR, f"{sym}.parquet")
            arr = None
            if os.path.exists(fp):
                try:
                    d = pd.read_parquet(fp)
                    d["dt"] = pd.to_datetime(d["ts"].astype("int64"), unit="ms")
                    ser = d.set_index("dt")["net_val"].astype(float)
                    arr = ser.reindex(ctx.cal).values
                except Exception:
                    arr = None
            cache[sym] = arr
        arr = cache[sym]
        i = ctx.cidx.get(sym)
        if arr is None or i is None:
            continue
        sE = int(r["sE"])
        adv = ctx.ADV[max(sE - 1, 0), i]
        if not np.isfinite(adv) or adv <= 0:
            continue
        win = arr[max(sE - 1, 0):sE + 2]
        if not np.isfinite(win).any():
            continue
        n_have += 1
        real_v = np.nansum(win) / adv
        lo, hi = max(sE - 250, 0), min(sE + 251, ctx.T)
        base = []
        for t in range(lo, hi - 2):
            if abs(t - sE) < 10:
                continue
            w = arr[t:t + 3]
            if np.isfinite(w).any():
                base.append(np.nansum(w) / adv)
        if len(base) < 50:
            continue
        base = np.array(base)
        sd = base.std(ddof=1)
        if sd == 0:
            continue
        res[r["action"]].append((real_v, (real_v - base.mean()) / sd))
    for act in ("ADD", "DROP"):
        v = res[act]
        if not v:
            out(f"(h-foreign) {act}: không có event nào đủ dữ liệu khối ngoại")
            continue
        raw = np.array([a for a, _ in v]); z = np.array([b for _, b in v])
        out(f"(h-foreign) {act} n={len(v)}: median(net_val W_eff / ADV60) = {np.median(raw):+.3f} "
            f"· median z vs nền ±250 phiên = {np.median(z):+.2f}")
    out(f"(h-foreign) event có dữ liệu khối ngoại: {n_have} (store bắt đầu ~2016-11)")


def run_test(ctx: Ctx, ev: pd.DataFrame, out, scratch: str, dry: bool = False):
    """dry=True: DRESS REHEARSAL trên ngày giả — ghi mọi output vào scratch, không vào
    thư mục campaign. Dùng để bảo đảm TEST-một-lần không crash."""
    outdir = scratch if dry else os.path.join(REPO, "research/vn-index-add-2026-09")
    t_start = time.time()
    sA, sE = ev["sA"].values.astype(int), ev["sE"].values.astype(int)
    real, books = compute_events(ctx, ev, sA, sE)
    real.to_csv(os.path.join(scratch, "events_real.csv"), index=False)

    out(f"[events] n_rows={len(ev)}  ok={int(real['ok'].sum())}  "
        f"no_control={int((real.get('fail') == 'NO_CONTROL').sum()) if 'fail' in real else 0}")
    out(f"[events] drops: {ev.attrs.get('drops')}")
    for kind in KINDS:
        c = real[f"{kind}_b2"].notna() & real["ok"]
        out(f"[window {kind:5s}] usable={int(c.sum())}/{int(real['ok'].sum())}  "
            f"truncated_by_min_obs={int(real['ok'].sum()) - int(c.sum())}")
    for f in ("UNTRADABLE_ENTRY", "NO_HOLD", "OUT_OF_PANEL", "settlement_forced"):
        n = int((real["flag_L1a"] == f).sum())
        if n:
            out(f"[flag L1a] {f}: {n}")
    out(f"[control] sector_relaxed = {int(real['sector_relaxed'].fillna(False).sum())}"
        f"/{int(real['ok'].sum())}")
    if "L1a_ctrlnan" in real:
        out(f"[control] ngày mà cả 3 control đều không có return (bị coi = 0): "
            f"{int(real['L1a_ctrlnan'].fillna(0).sum())} ngày trên toàn bộ cửa sổ L1a")

    # ---------- placebo ----------
    rng = np.random.default_rng(SEED)
    out(f"[placebo] P2 (cluster-shift) B={B_PLACEBO} …")
    draws2 = placebo_draws(ctx, ev, rng, B_PLACEBO, "P2")
    rng1 = np.random.default_rng(SEED + 1)
    draws1 = placebo_draws(ctx, ev, rng1, B_PLACEBO, "P1")

    null_stats = {p: defaultdict(list) for p in ("P2", "P1")}
    null_strip = defaultdict(list)
    null_book_ann = []
    null_vol = defaultdict(list)
    for tag, draws in (("P2", draws2), ("P1", draws1)):
        for b, (a, e, _span) in enumerate(draws):
            keep = a >= 0
            sub = ev[keep].reset_index(drop=True)
            df_b, books_b = compute_events(ctx, sub, a[keep], e[keep])
            for (name, action, kind, subf, cm, bench) in LOOKS:
                m = look_mask(df_b, action, subf)
                st = cluster_agg(look_metric(df_b, kind, bench, cm)[m], df_b["cluster"][m])
                null_stats[tag][name].append(st["mean"])
            if tag == "P2":
                m = look_mask(df_b, "ADD", None)
                x = look_metric(df_b, "L1a", "b2", 1.0)[m]
                null_strip["01_L1a_ADD_B2"].append(strip_top(x, df_b["cluster"][m],
                                                             CRASH_STRIP_K)["mean"])
                pos = [p for p in books_b["L1a"] if df_b.iloc[p[0]]["action"] == "ADD"]
                bk = build_book(ctx, pos)
                null_book_ann.append(bk["ann_abn"] if bk else np.nan)
                madd = df_b["action"] == "ADD"
                null_vol["Em1"].append(float(df_b.loc[madd, "volratio_Em1"].median()))
                null_vol["E"].append(float(df_b.loc[madd, "volratio_E"].median()))
            if (b + 1) % 50 == 0:
                out(f"   {tag} {b + 1}/{B_PLACEBO}  ({time.time() - t_start:.0f}s)")

    # ---------- bảng look ----------
    res_rows, trial_sharpes, book_cache = [], [], {}
    for (name, action, kind, subf, cm, bench) in LOOKS:
        m = look_mask(real, action, subf)
        x2 = look_metric(real, kind, bench, cm)[m]                 # metric CHÍNH của look
        x1 = look_metric(real, kind, "b1" if bench == "b2" else "b2", cm)[m]
        cl = real["cluster"][m]
        a2, a1 = cluster_agg(x2, cl), cluster_agg(x1, cl)
        n2 = np.array([v for v in null_stats["P2"][name] if np.isfinite(v)])
        n1 = np.array([v for v in null_stats["P1"][name] if np.isfinite(v)])
        def _t(real_v, nul):
            if len(nul) < 20 or not np.isfinite(real_v) or nul.std(ddof=1) == 0:
                return np.nan, np.nan
            return ((real_v - nul.mean()) / nul.std(ddof=1),
                    float((nul >= real_v).mean()) if real_v >= 0 else float((nul <= real_v).mean()))
        t2, p2 = _t(a2["mean"], n2)
        t1_, p1 = _t(a2["mean"], n1)
        mvals = m.values
        pos = [p for p in books[kind] if mvals[p[0]]]
        bk = build_book(ctx, pos, cost_mult=cm, bench=bench)
        book_cache[name] = bk
        if bk:
            trial_sharpes.append(bk["sharpe_daily_abn"])
        res_rows.append(dict(
            look=name, action=action, kind=kind, cost_mult=cm, bench=bench,
            n_events=a2["n"], n_clusters=a2["n_cl"],
            mean_b2=a2["mean"], median_b2=a2["median"], mean_ev_b2=a2["mean_ev"],
            mean_gross_b2=a2["mean"] + FEE_RT * cm,
            pos_frac=a2["pos_frac"], mean_other_bench=a1["mean"],
            t_null_P2=t2, p_P2=p2, t_null_P1=t1_, p_P1=p1,
            null_mean_P2=float(n2.mean()) if len(n2) else np.nan,
            null_sd_P2=float(n2.std(ddof=1)) if len(n2) > 1 else np.nan,
            book_ann_abn=bk["ann_abn"] if bk else np.nan,
            book_ann_raw=bk["ann_raw"] if bk else np.nan,
            book_sharpe_abn=bk["sharpe_abn"] if bk else np.nan,
            book_maxdd=bk["maxdd_abn"] if bk else np.nan,
            book_pct_inv=bk["pct_invested"] if bk else np.nan))
    res = pd.DataFrame(res_rows)
    res.to_csv(os.path.join(outdir, "results.csv"), index=False)

    out("\n================ BẢNG LOOK (BHAR ròng phí, de-clustered, vs B2) ================")
    out(res[["look", "bench", "n_events", "n_clusters", "mean_b2", "median_b2",
             "mean_other_bench", "t_null_P2", "p_P2", "book_ann_abn", "book_pct_inv"]]
        .to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    # ---------- battery ----------
    out("\n================ BATTERY G2 (look chính 01_L1a_ADD_B2) ================")
    m = look_mask(real, "ADD", None)
    x = look_metric(real, "L1a", "b2", 1.0)[m]
    cl = real["cluster"][m]
    base = cluster_agg(x, cl)
    out(f"(1) mean={base['mean']:+.4%}  median={base['median']:+.4%}  "
        f"n={base['n']} clusters={base['n_cl']}  pos_frac={base['pos_frac']:.3f}")
    n2 = np.array([v for v in null_stats['P2']['01_L1a_ADD_B2'] if np.isfinite(v)])
    out(f"    null P2: mean={n2.mean():+.4%} sd={n2.std(ddof=1):.4%}  "
        f"t={(base['mean'] - n2.mean()) / n2.std(ddof=1):+.2f}")

    for lab, sel in (("half H1 (2012-2018)", real["half"] == "H1"),
                     ("half H2 (2019-2026)", real["half"] == "H2"),
                     ("era pre_etf", real["era_etf"] == "pre_etf"),
                     ("era etf", real["era_etf"] == "etf"),
                     ("date_quality verified", real["date_quality"] == "verified"),
                     ("ann observed (article)", ~real["ann_imputed"].astype(bool)),
                     ("basket not derived", ~real["basket_derived"].astype(bool))):
        mm = m & sel
        a = cluster_agg(look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
        flag = " [DẢI CHẾT 7e]" if np.isfinite(a["mean"]) and abs(a["mean"]) < 0.003 else ""
        out(f"(c/e) {lab:26s} n={a['n']:3d} cl={a['n_cl']:3d}  mean={a['mean']:+.4%}{flag}")

    for lab, t in (("dose1 T1", "T1"), ("dose1 T2", "T2"), ("dose1 T3", "T3")):
        mm = m & (real["dose1_t"] == t)
        a = cluster_agg(look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
        out(f"(dose) {lab:24s} n={a['n']:3d}  mean={a['mean']:+.4%}")
    for lab, t in (("dose2 T1", "T1"), ("dose2 T2", "T2"), ("dose2 T3", "T3")):
        mm = m & (real["dose2_t"] == t)
        a = cluster_agg(look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
        out(f"(dose) {lab:24s} n={a['n']:3d}  mean={a['mean']:+.4%}")

    st = strip_top(x, cl, CRASH_STRIP_K)
    ns = np.array([v for v in null_strip["01_L1a_ADD_B2"] if np.isfinite(v)])
    z = (st["mean"] - ns.mean()) / ns.std(ddof=1) if len(ns) > 1 else np.nan
    out(f"(d) crash-strip top-{CRASH_STRIP_K}: real={st['mean']:+.4%}  "
        f"null-strip mean={ns.mean():+.4%} sd={ns.std(ddof=1):.4%}  z={z:+.2f}  [luật 7g]")

    jk = []
    for c in cl.unique():
        mm = m & (real["cluster"] != c)
        jk.append(cluster_agg(look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])["mean"])
    jk = np.array([v for v in jk if np.isfinite(v)])
    out(f"(f) jackknife theo cụm: min={jk.min():+.4%} max={jk.max():+.4%} "
        f"(n_cụm={len(jk)}) — đảo dấu? {'CÓ' if jk.min() * jk.max() < 0 else 'KHÔNG'}")

    madd = real["ok"] & (real["action"] == "ADD")
    for tag, col in (("E-1", "volratio_Em1"), ("E", "volratio_E")):
        v = real.loc[madd, col].dropna()
        nv = np.array([x for x in null_vol[col.split("_")[1]] if np.isfinite(x)])
        zz = (v.median() - nv.mean()) / nv.std(ddof=1) if len(nv) > 1 else np.nan
        out(f"(h) volratio {tag}: median={v.median():.3f} (n={len(v)})  "
            f"null median={nv.mean():.3f} sd={nv.std(ddof=1):.3f}  z={zz:+.2f}  "
            f"[bar ≥ {VOLRATIO_BAR}]")

    foreign_diag(ctx, real, out)

    bk = book_cache["01_L1a_ADD_B2"]
    nb = np.array([v for v in null_book_ann if np.isfinite(v)])
    out(f"\n(§13 SỔ TIỀN) span {bk['span'][0]}..{bk['span'][1]}  "
        f"%thời-gian-có-vị-thế={bk['pct_invested']:.1%}  n_ngày={bk['n_days']}")
    out(f"   abnormal book: {bk['ann_abn']:+.2%}/yr  Sharpe {bk['sharpe_abn']:.2f}  "
        f"maxDD {bk['maxdd_abn']:.2%}")
    out(f"   raw book (tiền thật của tài khoản): {bk['ann_raw']:+.2%}/yr  "
        f"Sharpe {bk['sharpe_raw']:.2f}")
    out(f"   NULL book (P2, zero-line luật 7g): {nb.mean():+.2%}/yr  sd {nb.std(ddof=1):.2%}"
        f"  -> z={(bk['ann_abn'] - nb.mean()) / nb.std(ddof=1):+.2f}")
    out(f"   bps/lệnh (mean BHAR ròng): {base['mean'] * 1e4:+.0f} bps  "
        f"(luật 7h: R vô nghĩa nếu không kèm tiền)")

    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    d = deflated_sharpe_ratio(list(bk["abn"]), trial_sharpes, n_trials=N_TRIALS_DSR)
    out(f"(i) DSR n_trials={N_TRIALS_DSR}: SR_hat={d.sr_hat:.4f} sr0={d.sr0:.4f} "
        f"PSR0={d.psr_vs_zero:.3f} **DSR={d.dsr:.3f}** (bar 0.95)")

    ev_out = real.copy()
    ev_out.to_csv(os.path.join(outdir, "events_used.csv"), index=False)
    out(f"\n[done] {time.time() - t_start:.0f}s")
    return res, real, book_cache


# ==================================== MAIN ====================================
def build_ctx(scratch: str, events_for_evwin: pd.DataFrame | None = None):
    panel = vn_store.build_and_cache(scratch, STORE, rebuild=False, verbose=False)
    listing = pd.read_csv(LISTING_CSV)
    have = set(panel["close"].columns)
    ev = load_events(panel["calendar"], have)
    ctx = Ctx(panel, listing, ev)
    ev = attach_dose(ctx, ev)
    return ctx, ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["test", "smoke", "dress"], required=True)
    ap.add_argument("--scratch", required=True)
    a = ap.parse_args()
    lines = []
    def out(s=""):
        print(s)
        lines.append(str(s))
    csv_sha = hashlib.sha256(open(EVENTS_CSV, "rb").read()).hexdigest()
    out(f"# vn-index-add-2026-09 · mode={a.mode} · {pd.Timestamp.utcnow():%Y-%m-%dT%H:%M:%SZ}")
    out(f"# index_membership.csv sha256 = {csv_sha}")
    prereg = os.path.join(REPO, "research/vn-index-add-2026-09/PREREG.md")
    out(f"# PREREG.md sha256 = {hashlib.sha256(open(prereg,'rb').read()).hexdigest()}")
    ctx, ev = build_ctx(a.scratch)
    out(f"# panel: {ctx.N} mã · {ctx.T} phiên · {ctx.cal[0].date()}..{ctx.cal[-1].date()}")
    if a.mode == "test":
        run_test(ctx, ev, out, a.scratch)
        p = os.path.join(REPO, "research/vn-index-add-2026-09/out_run.txt")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"\nwrote {p}")
    elif a.mode == "dress":
        # DRESS REHEARSAL: ngày GIẢ (dịch cả cụm), toàn bộ đường đi của run_test.
        rng = np.random.default_rng(4242)
        fa, fe, _ = placebo_draws(ctx, ev, rng, 1, "P2")[0]
        keep = fa >= 0
        ev2 = ev[keep].reset_index(drop=True).copy()
        ev2["sA"], ev2["sE"] = fa[keep], fe[keep]
        run_test(ctx, ev2, out, a.scratch, dry=True)
        p = os.path.join(a.scratch, "out_dress.txt")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"\nwrote {p}")
    else:
        import importlib.util
        _here = os.path.dirname(os.path.abspath(__file__))
        _spec = importlib.util.spec_from_file_location(
            "idxadd_qa_smoke", os.path.join(_here, "qa_smoke.py"))
        qa_smoke = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(qa_smoke)          # tránh đụng qa_smoke.py của campaign khác
        qa_smoke.run(ctx, ev, out, sys.modules[__name__])
        p = os.path.join(REPO, "research/vn-index-add-2026-09/out_smoke.txt")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"\nwrote {p}")


if __name__ == "__main__":
    main()
