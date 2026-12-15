"""score_monitors — chấm điểm định kỳ sổ forward-monitor của Alpha Lab
(registry/FORWARD-MONITORS.md): M1-M6 + M7M8 (gộp sau QA G4 2026-08-30) = 7 dòng/lần chấm.

MỘT lệnh làm ba việc, KHÔNG refresh dữ liệu (panel dùng nguyên trạng — Data lo collector):

  1. dựng lại TỪNG sổ được monitor (reconstruct, không xấp xỉ) từ đúng harness đã đóng băng;
  2. append MỘT dòng/monitor vào `SCORES.csv` (date_scored, monitor, baseline, panel_end,
     n_days_new, sharpe_since_baseline, cum_since_baseline, status vs trigger đã đóng băng);
  3. ghi pnl series đầy đủ vào `registry/pnl/<campaign>__<signal>.csv` (ts,pnl) và tính
     corr matrix giữa các monitor + franchise proxy + REF mom7 -> `CORR.csv`.

Chạy: PYTHONPATH=. .venv/bin/python research/alpha-lab/monitors/score_monitors.py
Cờ:   --dry-run (không ghi file)  ·  --force (append lại dù panel_end trùng dòng cũ)
      --no-verify (bỏ self-check anchor)  ·  --skip-hl (bỏ phần HL, debug nhanh)

────────────────────────────────────────────────────────────────────────────────────
NGỮ NGHĨA ĐÓNG BĂNG (khớp 1-1 với harness gốc; mọi lệch đều được KHAI BÁO, không lặng lẽ)

M1  A1_clv10_wk (declared, hold=7)  — panel Binance 684, sổ LEGACY của
    `alpha-factory-2026-08/ohlc-geometry/ohlc_alphas.py::run_alpha` (universe rank_adv<=50
    KHÔNG shift, tercile theo rank thô, cost trả ở ngày sau). CHÚ Ý: sổ legacy ≠
    alpha_lib canonical (canonical cho TRAIN +0.35 / TEST +0.86 thay vì +0.61 / +1.53) —
    file trong registry/pnl là sổ LEGACY, nên monitor phải dùng legacy. Reproduce
    bit-exact (max|diff| ~1e-16) so với registry/pnl/ohlc-geometry__A1_clv10_wk.csv.
    Metric chấm điểm = MEDIAN Sharpe trên 7 offset rebalance (luật promote của FINDINGS
    ghi rõ "median-phase, không phải best-phase"), KHÔNG phải offset 0.

M2  A2_post_jump_drift MIRROR (hold=1) — panel Binance, sổ alpha_lib canonical,
    trim tới ngày turnover>0 đầu tiên (đúng convention phase_lens).
    ⚠️ MIRROR = pnl × (−1) theo đúng convention phase_lens ⇒ chi phí ĐỔI DẤU (sổ mirror
    được "hoàn" 6.5bps/side thay vì trả). Sổ THẬT (cùng vị thế, chi phí đúng dấu) =
    mirror − 2·cost·turnover, in trong cột `note` của SCORES.csv mỗi lần chấm.
    Metric chấm = convention đóng băng (để so được với occurrence đã ghi 2020 +0.80 /
    2024 +2.88); số sổ-thật đi kèm như cảnh báo, PM quyết có đổi metric hay không.

M3  B2_rev5rev MIRROR (hold=1) — như M2, cửa sổ = episode btc_state='up' hiện tại.

M5  A1_clv10 (declared, hold=1) — DORMANT tới band H06-18 chu kỳ 2028.
M4, M6 — DORMANT (band H36-48@2024 mở 2027-04-19; H18-24@2028 mở ~2029-10).

M7M8 (GỘP — một bet, sau QA G4 2026-08-30) — hl-xsmom L2_mom14_h5 (+) và
    hl-universe-factors G3_upfrac20_h5 (+), panel HL-native top-30 PIT, funding-aware.
    ⚠️ LUẬT MỚI ARCHITECTURE §E G2(e): sổ hold>1 phải đo trên SỔ TRANCHE (w_blend =
    trung bình 5 offset weight-matrix, turnover tính TRÊN CHÍNH w_blend — đúng thứ live
    runner giao dịch), KHÔNG BAO GIỜ offset đơn. Implement 1-1 theo
    `research/strategy-qa/qa-hl-xsmom/qa_tranche.py`.
    Metric chính = tranche của M7 (M8 rớt KILL-by-rule ở median-offset nên registry giữ
    "chỉ như tham chiếu"); note kèm tranche M8 + sổ gộp 50/50. Đây là chỗ DUY NHẤT tôi
    phải diễn giải một dòng registry còn mơ hồ — PM phê chuẩn hoặc sửa, xem FIRST-SCORING §6.

CONVENTION HẠ TẦNG (do Portfolio Constructor đề xuất, PM phê chuẩn):
  · panel HL: BỎ ngày cuối nếu trùng ngày UTC hôm nay (candle đang chạy dở — 2026-08-30
    lúc 15:19Z mới có ~15/24h volume). Binance panel không cần (đã chốt tới 2026-08-26).
  · n_days_new < MIN_SCORE_DAYS (30) -> status BASELINE, KHÔNG chấm trigger.
  · trigger thời gian: promote cần >=365 ngày lịch kể từ baseline; kill cần >=180.
  · cum = lãi kép ((1+p).prod()-1), khớp convention alpha_lib.stats.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "alpha-lab"))

import alpha_lib as al  # noqa: E402

BN_KLINES = os.path.join(ROOT, "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d")
HL_KLINES = os.path.join(ROOT, "research/hl-native-panel-2026-08/scratch/hl_klines_1d")
HL_FUND = os.path.join(ROOT, "data_store/funding/hyperliquid")
PNL_DIR = os.path.join(ROOT, "research/alpha-lab/registry/pnl")
SCORES_CSV = os.path.join(HERE, "SCORES.csv")
CORR_CSV = os.path.join(HERE, "CORR.csv")

COST = 6.5e-4
MIN_SCORE_DAYS = 30
PROMOTE_ELAPSED = 365
KILL_ELAPSED = 180

SCORES_COLUMNS = [
    "date_scored", "monitor", "signal", "baseline", "panel_end", "n_days_new",
    "n_days_since_last", "sharpe_since_baseline", "cum_since_baseline",
    "metric", "status", "note",
]


# ══════════════════════════════════════════════════════════════════ utils
def sharpe(p: pd.Series) -> float:
    p = p.dropna()
    if len(p) < 2 or p.std() == 0:
        return float("nan")
    return float(p.mean() / p.std() * np.sqrt(365))


def cum(p: pd.Series) -> float:
    p = p.dropna()
    return float((1 + p).prod() - 1) if len(p) else float("nan")


def win(p: pd.Series, lo, hi=None) -> pd.Series:
    """Cửa sổ (lo, hi] — baseline KHÔNG tính vào (ngày đầu forward là lo+1)."""
    q = p.loc[p.index > pd.Timestamp(lo)]
    return q.loc[:pd.Timestamp(hi)] if hi is not None else q


def runs(lab: pd.Series):
    """Các đoạn nhãn liên tục -> [(label, start, end)] (verbatim phase_lens.runs)."""
    l = lab.astype(object).where(lab.notna(), "__NA__")
    grp = (l != l.shift()).cumsum()
    out = []
    for _, s in l.groupby(grp, sort=False):
        if s.iloc[0] == "__NA__":
            continue
        out.append((s.iloc[0], s.index[0], s.index[-1]))
    return out


def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


# ══════════════════════════════════════════════════════════════════ panels
def load_binance_legacy() -> dict[str, pd.DataFrame]:
    """Loader của ohlc_alphas.py (lọc vol>0, KHÔNG asfreq) — sổ M1 phải dùng cái này."""
    O, H, L, C, QV = {}, {}, {}, {}, {}
    for f in sorted(glob.glob(os.path.join(BN_KLINES, "*.json"))):
        sym = os.path.basename(f)[:-5]
        rows = json.load(open(f))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        m = a[:, 5] > 0
        if m.sum() < 60:
            continue
        a = a[m]
        idx = pd.to_datetime(a[:, 0], unit="ms")
        O[sym], H[sym], L[sym] = (pd.Series(a[:, k], index=idx) for k in (1, 2, 3))
        C[sym], QV[sym] = pd.Series(a[:, 4], index=idx), pd.Series(a[:, 6], index=idx)
    return {k: pd.DataFrame(v) for k, v in
            [("O", O), ("H", H), ("L", L), ("C", C), ("QV", QV)]}


def load_hl_panel(drop_partial: bool = True):
    """Loader của hl-universe-factors/harness.py (+ bỏ candle ngày UTC đang chạy dở)."""
    fields = {f: {} for f in ("open", "high", "low", "close", "qvol")}
    col = {"open": 1, "high": 2, "low": 3, "close": 4, "qvol": 6}
    for p in sorted(glob.glob(os.path.join(HL_KLINES, "*.json"))):
        coin = os.path.basename(p)[:-5]
        rows = json.load(open(p))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        idx = pd.to_datetime(a[:, 0], unit="ms")
        for f, c in col.items():
            fields[f][coin] = pd.Series(a[:, c], index=idx)
    panel = {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in fields.items()}
    dropped = None
    if drop_partial:
        today = pd.Timestamp(dt.datetime.now(dt.timezone.utc).date())
        last = panel["close"].index[-1]
        if last >= today:
            dropped = last
            panel = {f: d.loc[:today - pd.Timedelta(days=1)] for f, d in panel.items()}
    return panel, dropped


def load_hl_funding(cols) -> pd.DataFrame:
    """Daily HL funding = TỔNG rate trong ngày (dương = long trả). Verbatim 2 harness HL."""
    sums = {}
    for c in cols:
        parts = sorted(glob.glob(os.path.join(HL_FUND, c, "*.parquet")))
        if not parts:
            continue
        df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        df = df.drop_duplicates("ts").sort_values("ts")
        s = pd.Series(df["rate"].to_numpy(float),
                      index=pd.to_datetime(df["ts"], unit="ms"))
        sums[c] = s.groupby(s.index.floor("D")).sum()
    return pd.DataFrame(sums)


# ══════════════════════════════════════════════════════════════════ books
def legacy_book(sig: pd.DataFrame, univ: pd.DataFrame, ret: pd.DataFrame,
                weekly=False, offset=0, cost=COST, delay=1) -> pd.Series:
    """ohlc_alphas.run_alpha (+ offset/cost/delay như adjudicate_h01.run). M1 dùng cái này."""
    sig = sig.where(univ)
    r = sig.rank(axis=1)
    n = r.max(axis=1)
    top = r.ge(n * 2 / 3 + 1e-9, axis=0)
    bot = r.le(n / 3, axis=0)
    tc = top.sum(axis=1).replace(0, np.nan)
    bc = bot.sum(axis=1).replace(0, np.nan)
    w = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
    w = w.mask(top, 0.5 / tc.values[:, None] * top).mask(bot, -0.5 / bc.values[:, None] * bot)
    if weekly:
        keep = pd.Series(range(len(w)), index=w.index) % 7 == offset
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    gross = (w.shift(delay) * ret).sum(axis=1, min_count=1).fillna(0.0)
    turn = (w - w.shift(1)).abs().sum(axis=1).fillna(0.0)
    return gross - turn.shift(delay).fillna(0.0) * cost


def hl_book(alpha: pd.DataFrame, base: al.Base, fund: pd.DataFrame, hold=1,
            cost=COST, offset=0, delay=1) -> tuple[pd.Series, pd.Series]:
    """book_returns của 2 harness HL (funding-aware, có offset). -> (net, turnover)."""
    mem = base.member.reindex(columns=alpha.columns).fillna(False)
    a = alpha.where(mem)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series((np.arange(len(w)) - offset) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(delay).fillna(0.0)
    ret = base.ret.reindex(columns=alpha.columns)
    price = (pos * ret).sum(axis=1)
    f = fund.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fnd = -(pos * f).sum(axis=1)
    to = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return price + fnd - to * cost, to


def hl_tranche(alpha: pd.DataFrame, base: al.Base, fund: pd.DataFrame, hold=5,
               cost=COST) -> tuple[pd.Series, pd.Series]:
    """SỔ TRANCHE (luật G2(e) mới): 1/hold vốn rebalance MỖI ngày — không có tự do lịch.

    w_blend = trung bình `hold` ma trận trọng số offset; turnover tính TRÊN w_blend
    (không phải trung bình turnover từng offset — blend làm mượt vị thế nên rẻ hơn hẳn).
    Implement 1-1 theo research/strategy-qa/qa-hl-xsmom/qa_tranche.py.
    """
    ws = [hl_positions(alpha, base, hold=hold, offset=o, shift=False)
          for o in range(hold)]
    wb = sum(ws) / hold
    pos = wb.shift(1).fillna(0.0)
    ret = base.ret.reindex(columns=wb.columns)
    price = (pos * ret).sum(axis=1)
    f = fund.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fnd = -(pos * f).sum(axis=1)
    to = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return price + fnd - to * cost, to


def crash_strip(p: pd.Series, k: int = 20) -> float:
    """Sharpe sau khi bỏ k ngày lãi lớn nhất (điều kiện (b) của battery G2)."""
    q = p.dropna()
    if len(q) <= k + 2:
        return float("nan")
    q = q.drop(q.nlargest(k).index)
    return sharpe(q)


def hl_positions(alpha: pd.DataFrame, base: al.Base, hold=1, offset=0,
                 shift=True) -> pd.DataFrame:
    """Ma trận vị thế (đã shift-1) của hl_book — dùng để đo trùng lặp DANH MỤC, không chỉ pnl."""
    mem = base.member.reindex(columns=alpha.columns).fillna(False)
    a = alpha.where(mem)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series((np.arange(len(w)) - offset) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    return w.shift(1).fillna(0.0) if shift else w


def mean_xs_spearman(a: pd.DataFrame, b: pd.DataFrame, member: pd.DataFrame) -> float:
    """Spearman cross-sectional trung bình giữa 2 signal trong rổ (hl-universe-factors §8.1)."""
    A, B = a.where(member), b.where(member)
    both = A.notna() & B.notna()
    Ar, Br = A.where(both).rank(axis=1), B.where(both).rank(axis=1)
    ax = Ar.sub(Ar.mean(axis=1), axis=0)
    bx = Br.sub(Br.mean(axis=1), axis=0)
    den = np.sqrt((ax ** 2).sum(axis=1) * (bx ** 2).sum(axis=1)).replace(0, np.nan)
    return float(((ax * bx).sum(axis=1) / den).mean())


def weight_cosine(w1: pd.DataFrame, w2: pd.DataFrame) -> tuple[float, float]:
    """(cosine trung bình giữa 2 vector trọng số hàng ngày, % gross trùng tên+trùng chiều)."""
    cols = w1.columns.intersection(w2.columns)
    a, b = w1[cols], w2[cols].reindex(index=w1.index).fillna(0.0)
    num = (a * b).sum(axis=1)
    den = np.sqrt((a ** 2).sum(axis=1) * (b ** 2).sum(axis=1)).replace(0, np.nan)
    cos = (num / den).dropna()
    same = (np.sign(a) == np.sign(b)) & (a != 0)
    overlap = (a.abs().where(same, 0.0).sum(axis=1) /
               a.abs().sum(axis=1).replace(0, np.nan)).dropna()
    return float(cos.mean()), float(overlap.mean())


def trim_to_live(pnl: pd.Series, to: pd.Series) -> pd.Series:
    """Convention phase_lens: sổ 'sống' từ ngày turnover>0 đầu tiên."""
    nz = to[to > 1e-12]
    return pnl.loc[nz.index[0]:] if len(nz) else pnl


# ══════════════════════════════════════════════════════════════════ signal builders
def build_binance_books(verbose=True):
    """M1 (legacy) + M2/M3/M5 (canonical) + franchise proxy + REF mom7."""
    legacy = load_binance_legacy()
    O, H, L, C, QV = (legacy[k] for k in ("O", "H", "L", "C", "QV"))
    ret_l = C.pct_change(fill_method=None)
    univ = QV.rolling(30, min_periods=30).mean().rank(axis=1, ascending=False) <= 50
    rng = (H - L).where((H - L) > 0)
    clv10_l = ((C - L) / rng).rolling(10, min_periods=8).mean()
    m1 = {k: legacy_book(clv10_l, univ, ret_l, weekly=True, offset=k) for k in range(7)}

    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    base = al.build_base(panel)
    close = panel["close"]
    ret = base.ret
    if verbose:
        print(f"panel Binance(canonical): {ret.shape[1]} syms x {ret.shape[0]}d "
              f"({ret.index[0].date()}..{ret.index[-1].date()}) | "
              f"legacy {C.shape[1]} syms x {C.shape[0]}d")

    # M2 — jump-response A2_post_jump_drift (verbatim phase_lens.build_signals)
    # mirror frozen  = -(gross - c*turn) = -gross + c*turn   <- phase_lens (cost ĐẢO DẤU)
    # mirror truecost= -gross - c*turn   = frozen - 2*c*turn <- cùng vị thế, chi phí đúng
    sigma60 = al.ts_std(ret, 60).shift(1)
    jump = ret.abs() > 2.0 * sigma60
    up_j = (jump & (ret > 0)).astype(float)
    ev_up = al.ts_mean(ret, 3).where(up_j.shift(3) > 0)
    a2 = ev_up.shift(1).rolling(87, min_periods=2).mean()
    p2, to2 = al.ls_returns(a2, base, hold=1)
    m2 = -trim_to_live(p2, to2)                               # convention phase_lens
    m2_true = m2 - 2 * COST * to2.reindex(m2.index)

    # M3 — interactions B2_rev5rev (= -rev5), mirror
    b2 = -close.pct_change(5, fill_method=None)
    p3, to3 = al.ls_returns(b2, base, hold=1)
    m3 = -trim_to_live(p3, to3)
    m3_true = m3 - 2 * COST * to3.reindex(m3.index)

    # M5 — ohlc-geometry A1_clv10 daily, declared (DORMANT tới 2028; dựng để CHỨNG MINH
    # monitor thực thi được khi band mở, không phải để chấm điểm hôm nay)
    rng_c = (panel["high"] - panel["low"]).where((panel["high"] - panel["low"]) > 0)
    clv10_c = ((close - panel["low"]) / rng_c).rolling(10, min_periods=8).mean()
    p5, to5 = al.ls_returns(clv10_c, base, hold=1)
    m5 = trim_to_live(p5, to5)

    # M4 — sign-patterns A1_upfrac20, MIRROR (điều kiện theo dõi = band H36-48). Dormant.
    upfrac20_bn = per_coin(ret, lambda s: (s > 0).astype(float)
                           .rolling(20, min_periods=20).mean())
    p4, to4 = al.ls_returns(upfrac20_bn, base, hold=1)
    m4 = -trim_to_live(p4, to4)
    m4_true = m4 - 2 * COST * to4.reindex(m4.index)

    # franchise proxy: BTC SMA200 long/flat (PIT shift-1, không cost — turnover vài lần/năm)
    btc = close["BTCUSDT"]
    sma = btc.rolling(200, min_periods=200).mean()
    pos = (btc > sma).astype(float).where(sma.notna()).shift(1)
    franchise = (pos * btc.pct_change(fill_method=None)).dropna()

    return dict(
        legacy=legacy, panel=panel, base=base, close=close,
        m1=m1, m2=m2, m2_true=m2_true, m3=m3, m3_true=m3_true,
        m4=m4, m4_true=m4_true, m5=m5,
        franchise=franchise, ref_mom7=base.mom_pnl.copy(),
        turn=dict(m2=to2, m3=to3, m4=to4, m5=to5))


def build_hl_books(verbose=True):
    """M7 (mom14 h5) + M8 (upfrac20 h5, 5 offset), sổ funding-aware top-30 HL."""
    panel, dropped = load_hl_panel(drop_partial=True)
    close = panel["close"]
    base = al.build_base(panel, top_n=30)
    fund = load_hl_funding(list(close.columns)).reindex(
        index=base.ret.index, columns=close.columns)
    if verbose:
        print(f"panel HL: {close.shape[1]} coins x {close.shape[0]}d "
              f"({close.index[0].date()}..{close.index[-1].date()})"
              + (f" | BỎ candle dở {dropped.date()}" if dropped is not None else "")
              + f" | funding {int(fund.notna().any().sum())} coin"
              + f" | members/day 2025+ ~{base.member.loc['2025':].sum(axis=1).mean():.0f}")

    mom14 = close.pct_change(14, fill_method=None)
    upfrac20 = per_coin(base.ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean())

    # offset đơn: GIỮ để so với số lịch sử (harness gốc + altseason-lens trích 0.571),
    # KHÔNG dùng để chấm — luật G2(e) mới cấm offset đơn.
    m7, m7_to = hl_book(mom14, base, fund, hold=5, offset=0)
    m8 = {k: hl_book(upfrac20, base, fund, hold=5, offset=k)[0] for k in range(5)}

    # sổ TRANCHE = thứ được chấm điểm từ 2026-08-30
    m7_tr, m7_tr_to = hl_tranche(mom14, base, fund, hold=5)
    m8_tr, m8_tr_to = hl_tranche(upfrac20, base, fund, hold=5)
    blend = ((m7_tr + m8_tr) / 2.0).rename("m7m8_blend")
    return dict(panel=panel, base=base, close=close, fund=fund,
                mom14=mom14, upfrac20=upfrac20,
                m7=m7, m7_to=m7_to, m8=m8, dropped=dropped,
                m7_tr=m7_tr, m8_tr=m8_tr, blend=blend,
                m7_tr_to=m7_tr_to, m8_tr_to=m8_tr_to)


# ══════════════════════════════════════════════════════════════════ anchors (self-check)
def verify(bn, hl) -> list[tuple[str, str, float, float, str]]:
    """So số dựng lại với số ĐÃ ĐÓNG BĂNG trong FINDINGS/results.csv. Không PASS -> nói thẳng.

    Phần tử thứ 5 = lý do anchor CỐ TÌNH lệch (stale-by-design). Rỗng = phải khớp.
    """
    out = []
    TR, TE = ("2021-01-01", "2023-12-31"), ("2024-01-01", "2099-01-01")

    def s(p, lo, hi="2099-01-01"):
        return sharpe(p.loc[lo:hi])

    out.append(("M1 legacy TRAIN", "ohlc FINDINGS +0.61", s(bn["m1"][0], *TR), 0.61, ""))
    out.append(("M1 legacy TEST", "ohlc FINDINGS +1.54", s(bn["m1"][0], *TE), 1.54, ""))
    out.append(("M1 median-offset TEST", "ohlc FINDINGS +1.11",
                float(np.median([s(bn["m1"][k], *TE) for k in range(7)])), 1.11, ""))
    idx = bn["base"].ret.index
    lab = al.halving_band(idx)
    for band, ref in (("H24-36@2024", 2.88), ("H24-36@2020", 0.80)):
        m = lab == band
        out.append((f"M2 mirror {band}", "phase-lens results_phase",
                    sharpe(bn["m2"][m.reindex(bn["m2"].index).fillna(False)]), ref, ""))
    st = al.btc_state(bn["close"]["BTCUSDT"]).reindex(idx)
    m_up = (st == "up").reindex(bn["m3"].index).fillna(False)
    out.append(("M3 mirror btc_state=up", "phase-lens +1.71 (CÙNG-NGÀY)",
                sharpe(bn["m3"][m_up]), 1.71,
                "alpha_lib.btc_state đã SHIFT-1 (red-team 6cad51c) -> mọi số btc_state "
                "của phase-lens là STALE; giá trị mới là anchor kể từ nay"))
    if hl is not None:
        out.append(("M7 off0 full 2023-05+", "hl-xsmom results +1.205",
                    s(hl["m7"], "2023-05-01"), 1.205, ""))
        out.append(("M7 off0 B 2025+", "hl-xsmom results +1.843",
                    s(hl["m7"], "2025-01-01"), 1.843, ""))
        out.append(("M8 off0 TEST 2025+", "hl-universe results +2.137",
                    s(hl["m8"][0], "2025-01-01"), 2.137, ""))
        out.append(("M8 median-offset TEST", "hl-universe FINDINGS +1.28",
                    float(np.median([s(hl["m8"][k], "2025-01-01") for k in range(5)])),
                    1.28, ""))
        # sổ TRANCHE — anchor của QA G4 (qa_out_tranche.txt), luật chấm điểm hiện hành
        out.append(("M7 TRANCHE full", "QA qa_tranche +1.049",
                    s(hl["m7_tr"], "2023-05-01"), 1.049, ""))
        out.append(("M7 TRANCHE TEST", "QA qa_tranche +1.753",
                    s(hl["m7_tr"], "2025-01-01"), 1.753, ""))
        out.append(("M7 TRANCHE crash-strip", "QA qa_tranche -0.051",
                    crash_strip(hl["m7_tr"].loc["2023-05-01":]), -0.051, ""))
        out.append(("M8 TRANCHE full", "QA qa_tranche +1.450",
                    s(hl["m8_tr"], "2023-05-01"), 1.450, ""))
        out.append(("M8 TRANCHE TEST", "QA qa_tranche +1.557",
                    s(hl["m8_tr"], "2025-01-01"), 1.557, ""))
        out.append(("M8 TRANCHE crash-strip", "QA qa_tranche -0.197",
                    crash_strip(hl["m8_tr"].loc["2025-01-01":]), -0.197, ""))
    return out


# ══════════════════════════════════════════════════════════════════ monitor definitions
def monitor_specs(bn, hl):
    """Trả list dict mô tả từng monitor + closure chấm điểm. Baseline ĐÓNG BĂNG ở đây."""
    idx = bn["base"].ret.index
    lab_cycle = al.halving_band(idx)
    cur_band = lab_cycle.dropna().iloc[-1]
    band_start = lab_cycle[lab_cycle == cur_band].index[0]
    state = al.btc_state(bn["close"]["BTCUSDT"]).reindex(idx)
    st_runs = runs(state)
    cur_state, ep_start, ep_end = st_runs[-1]

    bn_end = idx[-1]
    hl_end = hl["close"].index[-1] if hl is not None else None

    def med_sh(books: dict, lo, hi):
        return float(np.median([sharpe(win(b, lo, hi)) for b in books.values()]))

    def med_cum(books: dict, lo, hi):
        return float(np.median([cum(win(b, lo, hi)) for b in books.values()]))

    S = []

    # ── M1 ────────────────────────────────────────────────────────────────
    S.append(dict(
        mid="M1", signal="ohlc-geometry/A1_clv10_wk (declared, hold7)",
        baseline=pd.Timestamp("2026-08-01"), panel_end=bn_end,
        metric="median Sharpe qua 7 offset (luật FINDINGS: median-phase)",
        kind="forward",
        sharpe=lambda lo, hi: med_sh(bn["m1"], lo, hi),
        cumf=lambda lo, hi: med_cum(bn["m1"], lo, hi),
        n=lambda lo, hi: int(win(bn["m1"][0], lo, hi).dropna().shape[0]),
        promote="12mo median-phase net Sharpe >= 0.8 -> mở G4",
        kill="dưới 0.8 sau 12 tháng -> KILL (FINDINGS ohlc-geometry)",
        promote_th=0.8, kill_th=None,
        note=("baseline 2026-08-01 theo registry; NHƯNG adjudication chạy 2026-08-29 "
              "=> 26 ngày đầu KHÔNG sạch forward (đã nằm trong per-year 2026 +1.63)")))

    # ── M2 ────────────────────────────────────────────────────────────────
    band_close = pd.Timestamp("2024-04-19") + pd.Timedelta(days=36 * 30.4375)
    S.append(dict(
        mid="M2", signal="jump-response/A2_post_jump_drift MIRROR (hold1)",
        baseline=band_start, panel_end=bn_end,
        metric=f"Sharpe trong band {cur_band} (convention phase_lens: pnl x -1)",
        kind="band",
        sharpe=lambda lo, hi: sharpe(win(bn["m2"], lo, hi)),
        cumf=lambda lo, hi: cum(win(bn["m2"], lo, hi)),
        n=lambda lo, hi: int(win(bn["m2"], lo, hi).dropna().shape[0]),
        promote=None, kill=None, promote_th=None, kill_th=None,
        band_open=(cur_band.startswith("H24-36")),
        note=(f"band đóng {band_close.date()} -> occurrence #3; ⚠️ mirror pnl x -1 "
              f"đảo dấu chi phí: sổ thật cùng cửa sổ Sharpe "
              f"{sharpe(win(bn['m2_true'], band_start, bn_end)):+.2f} "
              f"(turnover {float(bn['turn']['m2'].mean()*365):.0f}/yr)")))

    # ── M3 ────────────────────────────────────────────────────────────────
    S.append(dict(
        mid="M3", signal="interactions/B2_rev5rev MIRROR (hold1)",
        baseline=ep_start, panel_end=bn_end,
        metric=f"Sharpe trong episode btc_state='{cur_state}' (convention phase_lens)",
        kind="episode",
        sharpe=lambda lo, hi: sharpe(win(bn["m3"], lo, hi)),
        cumf=lambda lo, hi: cum(win(bn["m3"], lo, hi)),
        n=lambda lo, hi: int(win(bn["m3"], lo, hi).dropna().shape[0]),
        promote=None, kill=None, promote_th=None, kill_th=None,
        episode_state=cur_state,
        note=(f"episode {cur_state} {ep_start.date()}..{ep_end.date()}; "
              f"⚠️ mirror pnl x -1 đảo dấu chi phí: sổ thật cùng cửa sổ Sharpe "
              f"{sharpe(win(bn['m3_true'], ep_start, bn_end)):+.2f} "
              f"(turnover {float(bn['turn']['m3'].mean()*365):.0f}/yr)")))

    # ── M4 / M5 / M6 (dormant) ────────────────────────────────────────────
    # sổ M4/M5 vẫn được dựng mỗi lần chạy để CHỨNG MINH monitor thực thi được khi band mở
    # (không phải để chấm). M6 thì KHÔNG có sổ — xem note.
    ready = {
        "M4": f"sổ dựng lại được ngay (full-sample Sharpe mirror {sharpe(bn['m4']):+.2f}, "
              f"sổ-thật {sharpe(bn['m4_true']):+.2f})",
        "M5": f"sổ dựng lại được ngay (full-sample Sharpe {sharpe(bn['m5']):+.2f})",
        "M6": "⚠️ CHƯA CÓ SỔ: crash-event/event_study.py chỉ sinh median CAR theo ô, "
              "không có pnl series ngày -> cần PREREG dựng book trước khi band mở",
    }
    for mid, sig, opens, why in (
        ("M4", "sign-patterns/A1_upfrac20 cycle-clock (mirror H36-48)",
         pd.Timestamp("2027-04-19"), "chờ band H36-48@2024"),
        ("M5", "ohlc-geometry/A1_clv10 H06-18 (declared, hold1)",
         pd.Timestamp("2028-10-19"), "chờ band H06-18 chu kỳ 2028"),
        ("M6", "crash-event/post-crash bounce 3d, SYSTEMIC ∈ H18-24",
         pd.Timestamp("2029-10-19"), "chờ band H18-24 chu kỳ 2028"),
    ):
        S.append(dict(mid=mid, signal=sig, baseline=None, panel_end=bn_end,
                      metric="—", kind="dormant", sharpe=None, cumf=None, n=None,
                      promote=None, kill=None, promote_th=None, kill_th=None,
                      note=f"{why}; band hiện tại {cur_band} (mở ~{opens.date()}); "
                           f"{ready[mid]}"))

    if hl is None:
        return S, dict(cur_band=cur_band, band_start=band_start, cur_state=cur_state,
                       ep_start=ep_start, ep_end=ep_end)

    # ── M7+M8 GỘP (một bet, sau QA G4 2026-08-30) — chấm trên SỔ TRANCHE ──
    def m7m8_note(lo, hi):
        p = win(hl["m7_tr"], lo, hi).dropna()
        if len(p) == 0:
            return "chưa có ngày forward nào (baseline > panel_end) — đúng thiết kế"
        cs = (f"{crash_strip(p):+.2f}" if len(p) >= 60
              else "n<60 chưa tính (cần cho promote-bar)")
        return (f"chân tham chiếu M8 tranche Sharpe {sharpe(win(hl['m8_tr'], lo, hi)):+.2f}, "
                f"sổ gộp 50/50 {sharpe(win(hl['blend'], lo, hi)):+.2f}; "
                f"crash-strip forward trên tranche (bar promote): {cs}")

    S.append(dict(
        mid="M7M8",
        signal="hl-xsmom L2_mom14_h5 (+) [chính] + hl-universe G3_upfrac20_h5 (+) [tham chiếu]",
        baseline=pd.Timestamp("2026-08-30"), panel_end=hl_end,
        metric="net Sharpe SỔ TRANCHE (1/5 vốn/ngày) của chân M7 — luật G2(e) 2026-08-30",
        kind="forward",
        sharpe=lambda lo, hi: sharpe(win(hl["m7_tr"], lo, hi)),
        cumf=lambda lo, hi: cum(win(hl["m7_tr"], lo, hi)),
        n=lambda lo, hi: int(win(hl["m7_tr"], lo, hi).dropna().shape[0]),
        promote="12mo forward tranche net >= 0.8 VÀ forward crash-strip > 0 -> G4+Tier-2",
        kill="6mo forward < -0.5",
        promote_th=0.8, kill_th=-0.5, extra_note=m7m8_note,
        note=("GỘP một bet (QA G4): nền tranche M7 +1.05 full / +1.75 TEST, M8 +1.45/+1.56; "
              "cả hai FAIL crash-strip (-0.051 / -0.197) = tail-cluster bet, n_eff~3-4 cụm; "
              "⚠️ 'chấm trên SỔ TRANCHE' của registry không nói rõ chân nào -> tôi lấy M7 "
              "(M8 KILL-by-rule, registry giữ 'chỉ như tham chiếu'), PM phê chuẩn/sửa")))

    return S, dict(cur_band=cur_band, band_start=band_start, cur_state=cur_state,
                   ep_start=ep_start, ep_end=ep_end)


def status_of(spec, sh, n_days, elapsed) -> str:
    if spec["kind"] == "dormant":
        return "DORMANT"
    if n_days < MIN_SCORE_DAYS:
        return "BASELINE"
    if spec["kind"] == "band":
        return "LIVE-BAND" if spec.get("band_open") else "BAND-CLOSED"
    if spec["kind"] == "episode":
        return "LIVE-EPISODE" if spec.get("episode_state") == "up" else "EPISODE-CLOSED"
    if spec["kill_th"] is not None and elapsed >= KILL_ELAPSED and sh < spec["kill_th"]:
        return "KILL-TRIGGER"
    if spec["promote_th"] is not None and elapsed >= PROMOTE_ELAPSED:
        return "PROMOTE-TRIGGER" if sh >= spec["promote_th"] else "KILL-TRIGGER"
    return "WATCH"


# ══════════════════════════════════════════════════════════════════ scoring
def score(specs, prev: pd.DataFrame | None) -> pd.DataFrame:
    today = dt.date.today().isoformat()
    rows = []
    for sp in specs:
        base_d, end_d = sp["baseline"], sp["panel_end"]
        if sp["kind"] == "dormant" or base_d is None:
            rows.append(dict(
                date_scored=today, monitor=sp["mid"], signal=sp["signal"],
                baseline="", panel_end=end_d.date().isoformat(), n_days_new=0,
                n_days_since_last=0, sharpe_since_baseline="", cum_since_baseline="",
                metric=sp["metric"], status="DORMANT", note=sp["note"]))
            continue
        n = sp["n"](base_d, end_d)
        sh = sp["sharpe"](base_d, end_d) if n >= 2 else float("nan")
        cm = sp["cumf"](base_d, end_d) if n >= 1 else float("nan")
        elapsed = (end_d - base_d).days
        st = status_of(sp, sh, n, elapsed)
        prev_end = None
        if prev is not None and len(prev):
            q = prev[prev.monitor == sp["mid"]]
            if len(q):
                prev_end = pd.Timestamp(q.iloc[-1]["panel_end"])
        since_last = n if prev_end is None else max((end_d - prev_end).days, 0)
        note = sp.get("note", "")
        if "extra_note" in sp:
            extra = sp["extra_note"](base_d, end_d)
            note = f"{note}; {extra}" if note else extra
        rows.append(dict(
            date_scored=today, monitor=sp["mid"], signal=sp["signal"],
            baseline=base_d.date().isoformat(), panel_end=end_d.date().isoformat(),
            n_days_new=n, n_days_since_last=since_last,
            sharpe_since_baseline=("" if not np.isfinite(sh) else round(sh, 3)),
            cum_since_baseline=("" if not np.isfinite(cm) else round(cm, 5)),
            metric=sp["metric"], status=st, note=note))
    return pd.DataFrame(rows, columns=SCORES_COLUMNS)


# ══════════════════════════════════════════════════════════════════ correlation
def corr_block(series: dict[str, pd.Series], lo=None, hi=None):
    df = pd.DataFrame({k: v for k, v in series.items()})
    if lo is not None:
        df = df.loc[pd.Timestamp(lo):]
    if hi is not None:
        df = df.loc[:pd.Timestamp(hi)]
    df = df.dropna(how="any")
    return df.corr(), df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--skip-hl", action="store_true")
    args = ap.parse_args()

    print("=" * 84)
    print("SCORE MONITORS — Alpha Lab forward book (registry/FORWARD-MONITORS.md)")
    print(f"run {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} "
          f"| dry-run={args.dry_run}")
    print("=" * 84)

    bn = build_binance_books()
    hl = None if args.skip_hl else build_hl_books()

    # ---- self-check anchors
    if not args.no_verify:
        print("\n--- SELF-CHECK: dựng lại có khớp số đã đóng băng không? ---")
        bad = 0
        for name, src, got, ref, stale in verify(bn, hl):
            d = got - ref
            off = abs(d) > 0.03
            flag = "STALE" if (off and stale) else ("OK   " if not off else "!!   ")
            bad += off and not stale
            print(f"  {flag} {name:26s} got {got:+.3f}  ref {ref:+.3f} ({src})  Δ{d:+.3f}")
            if off and stale:
                print(f"        ^ lệch CÓ CHỦ Ý: {stale}")
        print(f"  -> {'TẤT CẢ KHỚP (trừ anchor STALE đã giải thích)' if bad == 0 else f'{bad} anchor LỆCH > 0.03 — đọc kỹ'}")

    # ---- specs + scoring
    specs, ctx = monitor_specs(bn, hl)
    print(f"\nphase hôm nay: band {ctx['cur_band']} (mở {ctx['band_start'].date()}) | "
          f"btc_state '{ctx['cur_state']}' từ {ctx['ep_start'].date()} "
          f"đến {ctx['ep_end'].date()}")

    # keep_default_na=False: giữ baseline rỗng của monitor DORMANT là '' (không thành NaN),
    # nếu không khoá chống-trùng dưới đây sẽ so '' với 'nan' và append lặp mỗi lần chạy.
    prev = (pd.read_csv(SCORES_CSV, keep_default_na=False)
            if os.path.exists(SCORES_CSV) else None)
    new = score(specs, prev)
    print("\n--- SCORES (dòng mới) ---")
    print(new[["monitor", "baseline", "panel_end", "n_days_new",
               "sharpe_since_baseline", "cum_since_baseline", "status"]].to_string(index=False))
    for _, r in new.iterrows():
        if r["note"]:
            print(f"  {r['monitor']}: {r['note']}")

    if not args.dry_run:
        dup = False
        if prev is not None and len(prev):
            key = set(zip(prev.monitor, prev.panel_end.astype(str),
                          prev.baseline.astype(str)))
            dup = all((r.monitor, str(r.panel_end), str(r.baseline)) in key
                      for _, r in new.iterrows())
        if dup and not args.force:
            print("\n[skip append] mọi dòng đã có với cùng panel_end/baseline "
                  "(panel chưa refresh). Dùng --force nếu thật sự muốn ghi lại.")
        else:
            hdr = not os.path.exists(SCORES_CSV)
            new.to_csv(SCORES_CSV, mode="a", header=hdr, index=False)
            print(f"\n-> append {len(new)} dòng vào {os.path.relpath(SCORES_CSV, ROOT)}")

    # ---- registry/pnl series
    store = {
        "jump-response__A2_post_jump_drift_mirror": bn["m2"],
        "interactions__B2_rev5rev_mirror": bn["m3"],
    }
    if hl is not None:
        # _tranche = sổ ĐƯỢC CHẤM (luật G2(e)); bản offset-0 giữ lại chỉ để đối chiếu với
        # số lịch sử của harness gốc — KHÔNG dùng cho battery/promote.
        store["hl-xsmom__L2_mom14_h5_tranche"] = hl["m7_tr"]
        store["hl-universe-factors__G3_upfrac20_h5_tranche"] = hl["m8_tr"]
        store["hl-xsmom__L2_mom14_h5"] = hl["m7"]
        store["hl-universe-factors__G3_upfrac20_h5"] = hl["m8"][0]
    if not args.dry_run:
        os.makedirs(PNL_DIR, exist_ok=True)
        for name, s in store.items():
            out = s.rename("pnl").dropna()
            out.index.name = "ts"
            out.to_csv(os.path.join(PNL_DIR, f"{name}.csv"))
        print(f"-> ghi {len(store)} pnl series vào registry/pnl/")

    # ---- correlation matrix
    series = {
        "M1_clv10_wk": bn["m1"][0],
        "M2_postjump_mirr": bn["m2"],
        "M3_rev5_mirr": bn["m3"],
        "FRANCHISE_btc_sma200": bn["franchise"],
        "REF_mom7_binance": bn["ref_mom7"],
    }
    if hl is not None:
        series["M7_mom14_tranche"] = hl["m7_tr"]
        series["M8_upfrac20_tranche"] = hl["m8_tr"]
    order = ["M1_clv10_wk", "M2_postjump_mirr", "M3_rev5_mirr", "M7_mom14_tranche",
             "M8_upfrac20_tranche", "FRANCHISE_btc_sma200", "REF_mom7_binance"]
    order = [o for o in order if o in series]

    C_all, df_all = corr_block(series, "2023-05-01")
    C_all = C_all.loc[order, order]
    print(f"\n--- CORR (overlap chung {df_all.index[0].date()}..{df_all.index[-1].date()}, "
          f"n={len(df_all)}) ---")
    print(C_all.round(3).to_string())

    hl_keys = {"M7_mom14_tranche", "M8_upfrac20_tranche"}
    long_keys = [k for k in order if k not in hl_keys]   # chuỗi Binance dài hơn panel HL
    C_long, df_long = corr_block({k: series[k] for k in long_keys}, "2021-01-01")
    print(f"\n--- CORR chuỗi dài (Binance-only, {df_long.index[0].date()}.."
          f"{df_long.index[-1].date()}, n={len(df_long)}) ---")
    print(C_long.loc[long_keys, long_keys].round(3).to_string())

    # ---- M3 vs momentum (đầu ra nổi bật của corr matrix)
    j3 = pd.DataFrame({"m3": bn["m3"], "mom": bn["ref_mom7"]}).dropna()
    r3 = float(j3.m3.corr(j3.mom))
    res3 = al.neutralize(bn["m3"], bn["ref_mom7"])
    res3t = al.neutralize(bn["m3_true"], bn["ref_mom7"])
    mom_on_m3 = bn["ref_mom7"].reindex(bn["m3"].index)
    st_bn = al.btc_state(bn["close"]["BTCUSDT"]).reindex(bn["base"].ret.index)
    up_m = (st_bn == "up").reindex(bn["m3"].index).fillna(False)
    print("\n=== CỜ ĐỎ: M3 vs REF_mom7 ===")
    print(f"  corr(M3 mirror, mom7) = {r3:+.3f} trên {len(j3)} ngày "
          f"(gate G1 của lab đòi |corr_mom| < 0.5) -> CÙNG MỘT NGUỒN RỦI RO")
    print(f"  Sharpe M3 full-sample: frozen {sharpe(bn['m3']):+.3f} / sổ-thật "
          f"{sharpe(bn['m3_true']):+.3f}; mom7 benchmark {sharpe(mom_on_m3):+.3f}")
    print(f"  sau khi trừ chiếu lên mom7 (resid): frozen {sharpe(res3):+.3f} / sổ-thật "
          f"{sharpe(res3t):+.3f}  <- alpha riêng vẫn còn, nhưng dòng pnl thì trùng")
    print(f"  trong btc_state='up': M3 frozen {sharpe(bn['m3'][up_m]):+.3f} / sổ-thật "
          f"{sharpe(bn['m3_true'][up_m]):+.3f} | mom7 {sharpe(mom_on_m3[up_m]):+.3f} "
          f"| resid sổ-thật {sharpe(res3t[up_m]):+.3f}")
    # chuỗi "6 episode up dương" của registry — tính lại dưới nhãn SHIFT-1 + chi phí đúng
    print("  chuỗi episode 'up' (>=60 ngày pnl) tính LẠI với btc_state shift-1:")
    n_up = 0
    for lab_, s0, s1 in runs(st_bn):
        if lab_ != "up":
            continue
        q = bn["m3"].loc[s0:s1].dropna()
        if len(q) < 60:
            continue
        n_up += 1
        qt = bn["m3_true"].loc[s0:s1].dropna()
        qm = mom_on_m3.loc[s0:s1].dropna()
        print(f"    up#{n_up} {s0.date()}..{s1.date()} n={len(q):4d}: frozen "
              f"{sharpe(q):+.2f} | sổ-thật {sharpe(qt):+.2f} | mom7 {sharpe(qm):+.2f}")

    # ---- chi phí ảo của convention mirror (M2, M3)
    print("\n=== MIRROR = pnl x (-1): chi phí bị ĐẢO DẤU (không phải sổ thật) ===")
    for nm, froz, true, to in (("M2", bn["m2"], bn["m2_true"], bn["turn"]["m2"]),
                               ("M3", bn["m3"], bn["m3_true"], bn["turn"]["m3"])):
        print(f"  {nm}: full-sample Sharpe frozen {sharpe(froz):+.3f} vs sổ-thật "
              f"{sharpe(true):+.3f} | turnover {float(to.mean()*365):.0f}/yr "
              f"=> doanh thu ảo {2*float(to.mean())*COST*365:.2%}/yr")

    if hl is not None:
        # ĐO CHÍNH = sổ tranche (luật G2(e)); offset-0 giữ lại vì altseason-lens đã trích 0.571
        jt = pd.DataFrame({"m7": hl["m7_tr"], "m8": hl["m8_tr"]}).dropna()
        r_tr = float(jt.m7.corr(jt.m8))
        jt25 = jt.loc["2025-01-01":]
        r_tr25 = float(jt25.m7.corr(jt25.m8))
        j0 = pd.DataFrame({"m7": hl["m7"], "m8": hl["m8"][0]}).dropna()
        r_off0 = float(j0.m7.corr(j0.m8))
        m7avg = pd.concat(
            [hl_book(hl["mom14"], hl["base"], hl["fund"], hold=5, offset=k)[0]
             for k in range(5)], axis=1).mean(axis=1)
        m8avg = pd.concat(list(hl["m8"].values()), axis=1).mean(axis=1)
        javg = pd.DataFrame({"a": m7avg, "b": m8avg}).dropna()
        r_avg = float(javg.a.corr(javg.b))

        rc = mean_xs_spearman(hl["mom14"], hl["upfrac20"], hl["base"].member)
        w7 = sum(hl_positions(hl["mom14"], hl["base"], 5, o, shift=False)
                 for o in range(5)) / 5.0
        w8 = sum(hl_positions(hl["upfrac20"], hl["base"], 5, o, shift=False)
                 for o in range(5)) / 5.0
        cos, ovl = weight_cosine(w7.shift(1).fillna(0.0), w8.shift(1).fillna(0.0))

        combo = (jt.m7 + jt.m8) / 2.0
        r8_on7 = al.neutralize(jt.m8, jt.m7)
        r7_on8 = al.neutralize(jt.m7, jt.m8)

        print("\n=== CÂU HỎI REGISTRY: corr(M7, M8) — 'nghi cùng một bet' ===")
        print(f"  [pnl · SỔ TRANCHE = phép đo đúng luật] full HL 2023-05+ (n={len(jt)}): "
              f"rho = {r_tr:+.3f}")
        print(f"  [pnl · tranche] chỉ 2025+          (n={len(jt25)}): rho = {r_tr25:+.3f}")
        print(f"  [pnl · offset-0, số altseason-lens trích] (n={len(j0)}): rho = {r_off0:+.3f}")
        print(f"  [pnl · trung bình 5 pnl offset]           (n={len(javg)}): rho = {r_avg:+.3f}")
        print(f"  [signal] mean XS Spearman(mom14, upfrac20) trong rổ = {rc:+.3f}")
        print(f"  [danh mục] cosine trọng số tranche hàng ngày = {cos:+.3f}; "
              f"{ovl:.0%} gross nằm ở tên TRÙNG + CÙNG CHIỀU")
        print(f"  [giá trị cộng thêm, tranche] M7 {sharpe(jt.m7):+.2f} · "
              f"M8 {sharpe(jt.m8):+.2f} · 50/50 {sharpe(combo):+.2f}")
        print(f"  [residual, tranche] M8 sau khi trừ M7 {sharpe(r8_on7):+.2f} | "
              f"M7 sau khi trừ M8 {sharpe(r7_on8):+.2f}")
        print(f"  [crash-strip tranche, CÙNG cửa sổ 2023-05+ (≠ cửa sổ QA: M7 FULL/M8 TEST)] "
              f"M7 {crash_strip(jt.m7):+.3f} · M8 {crash_strip(jt.m8):+.3f} · "
              f"50/50 {crash_strip(combo):+.3f}")
        verdict = ("MỘT BET — |rho| > 0.6 trên phép đo đúng luật (sổ tranche)"
                   if abs(r_tr) > 0.6 else
                   "dưới 0.6 trên sổ tranche — nhưng xem giá trị cộng thêm ở trên")
        print(f"  -> VERDICT (luật |rho|>0.6): {verdict}")

    if not args.dry_run:
        C_all.round(4).to_csv(CORR_CSV)
        print(f"-> ghi corr matrix vào {os.path.relpath(CORR_CSV, ROOT)}")
    print("\nDONE")


if __name__ == "__main__":
    main()
