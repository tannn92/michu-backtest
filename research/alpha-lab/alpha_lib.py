"""alpha_lib — thư viện Tier-1 chuẩn của Alpha Lab (hợp nhất 6 harness alpha-factory).

Ngữ nghĩa CANONICAL (khác biệt nhỏ với từng harness cũ — xem ARCHITECTURE.md §D):
- Panel: 684 Binance USDT-perp daily, survivorship-free (klines_1d của listing-drift),
  chỉ giữ ngày có base_volume>0 AND trades>0.
- Universe PIT: top-50 theo ADV30 (trailing-30d mean quote-volume, min_periods=30,
  SHIFT 1 NGÀY — nghiêm ngặt point-in-time) + đòi hỏi 60 ngày lịch sử return.
- Sổ L/S: tercile theo pct-rank, mỗi leg EW, leg = ±0.5 → GROSS 1.0, dollar-neutral.
  Signal dùng dữ liệu đến hết ngày t, ăn return t→t+1 (shift 1).
- Chi phí: 6.5 bps/side trên turnover sum|Δw|.
- hold=N: refresh weight mỗi N ngày (index-based), giữa kỳ giữ nguyên (ffill).
- TRAIN 2021-01-01..2023-12-31 / TEST 2024-01-01..hết panel. TEST chạy MỘT LẦN
  sau khi PREREG đã đóng băng.
- Mỗi alpha đánh giá cả 2 chiều (+/−) = 2 look trong multiplicity budget.

Gate cơ học (G1, giữ nguyên factory-standard):
  TEST net Sharpe >= 1.0 AND sign(TRAIN)==sign(TEST)
  AND |corr(TEST pnl, mom7 pnl)| < 0.5 AND |beta(TEST pnl, mkt)| < 0.3
Gate bổ sung chuẩn hoá ở đây (G2, bài học path-drawdown & sweep 2026-08):
  - resid_sharpe: Sharpe TEST sau khi trừ phần chiếu lên mom7 (momentum-neutralized).
  - DSR (López de Prado) qua hlbot.backtest.deflated_sharpe với n_trials = tổng số
    look của cả family (helper family_dsr).

Chạy: PYTHONPATH=. .venv/bin/python research/alpha-lab/alpha_lib.py  (self-check)
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from glob import glob

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
KLINES = os.path.join(HERE, "../opus5-sweep-2026-08/listing-drift/scratch/klines_1d")
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2099-01-01")
TOP_N = 50

RESULTS_COLUMNS = [
    "family", "alpha", "direction", "hold", "train_sharpe", "train_ann",
    "test_sharpe", "test_ann", "test_dd", "turn_yr", "corr_mom", "beta_mkt",
    "resid_sharpe", "verdict",
]

# ---------------------------------------------------------------- operators
# Vocabulary của alpha-expression language (ARCHITECTURE.md §C). Mọi operator
# ts_* chỉ nhìn dữ liệu quá khứ (suffix window) — không look-ahead by construction.

def xs_rank(df: pd.DataFrame) -> pd.DataFrame:
    return df.rank(axis=1, pct=True)


def xs_zscore(df: pd.DataFrame) -> pd.DataFrame:
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1), axis=0)


def delay(df, n: int):
    return df.shift(n)


def delta(df, n: int):
    return df.diff(n)


def ts_mean(df, n: int, min_periods: int | None = None):
    return df.rolling(n, min_periods=min_periods or n).mean()


def ts_std(df, n: int, min_periods: int | None = None):
    return df.rolling(n, min_periods=min_periods or n).std()


def ts_sum(df, n: int, min_periods: int | None = None):
    return df.rolling(n, min_periods=min_periods or n).sum()


def ts_min(df, n: int):
    return df.rolling(n).min()


def ts_max(df, n: int):
    return df.rolling(n).max()


def ts_rank(df, n: int):
    return df.rolling(n).rank(pct=True)


def ts_zscore(df, n: int, min_periods: int | None = None):
    mp = min_periods or n
    return (df - df.rolling(n, min_periods=mp).mean()) / df.rolling(n, min_periods=mp).std()


def ts_corr(df: pd.DataFrame, other, n: int, min_periods: int | None = None):
    return df.rolling(n, min_periods=min_periods or n).corr(other)


def decay_linear(df, n: int):
    w = np.arange(1, n + 1, dtype=float)
    w /= w.sum()
    return df.rolling(n).apply(lambda x: float(np.dot(x, w)), raw=True)


def winsorize_xs(df: pd.DataFrame, k: float = 3.0) -> pd.DataFrame:
    z = xs_zscore(df)
    return z.clip(-k, k)


# ---------------------------------------------------------------- panel

def load_panel(fields=("close", "qvol")) -> dict[str, pd.DataFrame]:
    """Đọc panel 684 perp. fields ⊆ {open,high,low,close,vol,qvol,trades}.

    Trả về dict field -> DataFrame (index=daily calendar, columns=symbol).
    Chỉ giữ ngày giao dịch thật (vol>0 & trades>0), đòi hỏi >=60 ngày.
    """
    col = {"open": 1, "high": 2, "low": 3, "close": 4, "vol": 5, "qvol": 6, "trades": 7}
    out: dict[str, dict[str, pd.Series]] = {f: {} for f in fields}
    for path in sorted(glob(os.path.join(KLINES, "*.json"))):
        sym = os.path.basename(path)[:-5]
        try:
            rows = json.load(open(path))
        except Exception:
            continue
        if not rows or len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        m = (a[:, 5] > 0) & (a[:, 7] > 0)
        if m.sum() < 60:
            continue
        idx = pd.to_datetime(a[m, 0], unit="ms")
        for f in fields:
            out[f][sym] = pd.Series(a[m, col[f]], index=idx)
    panel = {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in out.items()}
    return panel


@dataclass
class Base:
    ret: pd.DataFrame       # daily close-to-close return
    member: pd.DataFrame    # bool: thuộc PIT top-50 hôm đó
    mkt: pd.Series          # EW return của universe
    mom_pnl: pd.Series      # net pnl của benchmark mom7 (cùng harness)


def build_base(panel: dict[str, pd.DataFrame], top_n: int = TOP_N,
               max_age_days: int | None = None) -> Base:
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)          # PIT strict
    hist_ok = ret.notna().rolling(60).sum() >= 60                    # 60d lịch sử
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    member = (rank <= top_n) & ret.notna()
    if max_age_days is not None:                                     # coin-age filter
        age = close.notna().cumsum()
        member &= age <= max_age_days
    mkt = ret.where(member).mean(axis=1)
    base = Base(ret=ret, member=member, mkt=mkt, mom_pnl=pd.Series(dtype=float))
    base.mom_pnl, _ = ls_returns(close.pct_change(7, fill_method=None), base)
    return base


# ---------------------------------------------------------------- portfolio

def ls_returns(alpha: pd.DataFrame, base: Base, hold: int = 1,
               cost: float = COST) -> tuple[pd.Series, pd.Series]:
    """Tercile L/S canonical: pct-rank, leg ±0.5, gross 1.0, shift-1, cost bps/side."""
    a = alpha.where(base.member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    gross = (pos * base.ret).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross - turnover * cost, turnover


def stats(pnl: pd.Series, lo: str, hi: str) -> dict:
    p = pnl.loc[lo:hi].dropna()
    if len(p) < 50 or p.std() == 0:
        return dict(sharpe=np.nan, ann=np.nan, dd=np.nan, n=len(p))
    eq = (1 + p).cumprod()
    return dict(sharpe=p.mean() / p.std() * np.sqrt(365),
                ann=eq.iloc[-1] ** (365 / len(p)) - 1,
                dd=(eq / eq.cummax() - 1).min(), n=len(p))


def neutralize(pnl: pd.Series, factor_pnl: pd.Series) -> pd.Series:
    """Trừ phần chiếu OLS của pnl lên factor_pnl (fit toàn mẫu). Trả residual."""
    x = factor_pnl.reindex(pnl.index).fillna(0.0)
    y = pnl.fillna(0.0)
    v = x.var()
    beta = y.cov(x) / v if v > 0 else 0.0
    return y - beta * x


# ---------------------------------------------------------------- evaluation

def evaluate(family: str, name: str, alpha: pd.DataFrame, base: Base,
             hold: int = 1) -> list[dict]:
    """Đánh giá cả 2 chiều; trả list row theo RESULTS_COLUMNS (2 look)."""
    rows = []
    for direction, sign in (("+", 1), ("-", -1)):
        pnl, to = ls_returns(alpha * sign, base, hold=hold)
        tr = stats(pnl, *TRAIN)
        te = stats(pnl, *TEST)
        te_p = pnl.loc[TEST[0]:TEST[1]]
        mk = base.mkt.loc[TEST[0]:TEST[1]].fillna(0.0)
        beta_mkt = te_p.fillna(0.0).cov(mk) / mk.var() if mk.var() > 0 else 0.0
        corr_mom = te_p.corr(base.mom_pnl.loc[TEST[0]:TEST[1]])
        resid = neutralize(pnl, base.mom_pnl)
        resid_sh = stats(resid, *TEST)["sharpe"]
        ok = (te["sharpe"] >= 1.0
              and np.sign(tr["sharpe"]) == np.sign(te["sharpe"])
              and abs(corr_mom) < 0.5 and abs(beta_mkt) < 0.3)
        rows.append(dict(
            family=family, alpha=name, direction=direction, hold=hold,
            train_sharpe=round(tr["sharpe"], 3), train_ann=round(tr["ann"], 4),
            test_sharpe=round(te["sharpe"], 3), test_ann=round(te["ann"], 4),
            test_dd=round(te["dd"], 4),
            turn_yr=round(to.loc[TEST[0]:TEST[1]].mean() * 365, 1),
            corr_mom=round(float(corr_mom), 3), beta_mkt=round(float(beta_mkt), 3),
            resid_sharpe=round(resid_sh, 3),
            verdict="PASS" if ok else "KILL"))
    return rows


def write_results(rows: list[dict], path: str) -> None:
    df = pd.DataFrame(rows, columns=RESULTS_COLUMNS)
    df.to_csv(path, index=False)


def family_dsr(selected_pnl: pd.Series, results_df: pd.DataFrame,
               extra_trials: int = 0):
    """DSR gate (G3) cho alpha được chọn của một family.

    trial_sharpes = Sharpe daily (non-annualized) của MỌI look trong results_df;
    n_trials = số look + extra_trials (look ngoài results, vd sub-variants đã thử).
    """
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    daily = list(selected_pnl.loc[TEST[0]:TEST[1]].dropna())
    trial_sharpes = [s / np.sqrt(365) for s in results_df["test_sharpe"].dropna()]
    return deflated_sharpe_ratio(daily, trial_sharpes,
                                 n_trials=len(trial_sharpes) + extra_trials)


# ---------------------------------------------------------------- phase lens
# Chuẩn đánh giá theo chu kỳ halving BTC (feedback user 2026-08-29): một model có thể
# chỉ sống trong một phase; kill "sign-inconsistent" TRAIN/TEST có thể là artifact của
# phase mismatch. Mọi FINDINGS phải kèm phase-breakdown cho look |Sharpe|>=0.7.
# CẢNH BÁO multiplicity: panel chỉ phủ ~1.3 chu kỳ -> mỗi band xuất hiện 1-2 lần;
# phát hiện phase-local KHÔNG BAO GIỜ validated từ backtest, chỉ FORWARD-ONLY.

HALVINGS = [pd.Timestamp("2012-11-28"), pd.Timestamp("2016-07-09"),
            pd.Timestamp("2020-05-11"), pd.Timestamp("2024-04-19")]
PHASE_BANDS = [(0, 6, "H00-06"), (6, 18, "H06-18"), (18, 24, "H18-24"),
               (24, 36, "H24-36"), (36, 48, "H36-48")]


def halving_band(index: pd.DatetimeIndex) -> pd.Series:
    """Label 'H06-18@2020' … theo tháng-kể-từ-halving gần nhất (30.4375d/tháng)."""
    out = pd.Series(pd.NA, index=index, dtype="object")
    for h in HALVINGS:
        months = (index - h).days / 30.4375
        for lo, hi, lab in PHASE_BANDS:
            m = (months >= lo) & (months < hi)
            out[m] = f"{lab}@{h.year}"
    return out


def btc_state(btc_close: pd.Series, band: float = 0.05) -> pd.Series:
    """'up'/'down'/'side' theo SMA200, SHIFT 1 NGÀY (fix red-team 2026-08-30).

    Nhãn tính từ close_t chỉ được áp cho pnl NGÀY t+1 — gán cùng-ngày là rò rỉ
    đồng thời (đo được: LONG/FLAT 'side' −7.07 cùng-ngày vs −0.13 shift-1).
    Mọi monitor phase-local (M2-M5) chấm bằng nhãn shift-1 này; số cũ cùng-ngày
    không so sánh trực tiếp được. halving_band là lịch → không cần shift.
    """
    sma = btc_close.rolling(200, min_periods=200).mean()
    out = pd.Series(pd.NA, index=btc_close.index, dtype="object")
    out[btc_close > sma * (1 + band)] = "up"
    out[btc_close < sma * (1 - band)] = "down"
    out[(btc_close <= sma * (1 + band)) & (btc_close >= sma * (1 - band))] = "side"
    return out.shift(1)


def phase_stats(pnl: pd.Series, labels: pd.Series) -> pd.DataFrame:
    """Sharpe/ann/n theo từng nhãn phase (bỏ nhãn NA và bucket < 30 ngày)."""
    df = pd.DataFrame({"pnl": pnl, "lab": labels.reindex(pnl.index)}).dropna()
    rows = []
    for lab, g in df.groupby("lab"):
        p = g["pnl"]
        if len(p) < 30 or p.std() == 0:
            continue
        rows.append(dict(phase=lab, n=len(p),
                         sharpe=round(float(p.mean() / p.std() * np.sqrt(365)), 2),
                         ann=round(float((1 + p).prod() ** (365 / len(p)) - 1), 3)))
    return pd.DataFrame(rows).sort_values("phase") if rows else pd.DataFrame(
        columns=["phase", "n", "sharpe", "ann"])


# ---------------------------------------------------------------- self-check
if __name__ == "__main__":
    panel = load_panel()
    base = build_base(panel)
    close, qvol = panel["close"], panel["qvol"]
    print(f"panel: {base.ret.shape[1]} syms, {base.ret.shape[0]} days, "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")
    # Đối chứng với volume-liquidity results.csv (ngữ nghĩa cũ hơi khác —
    # kỳ vọng CÙNG DẤU và cùng cỡ, không bit-exact): A2_amihud TRAIN +0.87 TEST −1.01
    amihud = ts_mean(base.ret.abs() / qvol.replace(0, np.nan), 20)
    for r in evaluate("selfcheck", "A2_amihud", amihud, base):
        print(r)
    mom = stats(base.mom_pnl, *TRAIN), stats(base.mom_pnl, *TEST)
    print(f"mom7 benchmark: TRAIN sharpe {mom[0]['sharpe']:+.2f}, "
          f"TEST {mom[1]['sharpe']:+.2f}")
