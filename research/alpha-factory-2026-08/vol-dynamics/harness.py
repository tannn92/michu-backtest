"""Vol-dynamics alpha family — factory-standard harness (researcher #7).

Panel: survivorship-free 684 Binance perp daily klines (listing-drift scratch).
Universe: PIT top-50 by trailing-30d quote-volume ADV, recomputed daily.
Book: XS dollar-neutral tercile L/S, EW, gross 1.0 (0.5/leg), decide close t → earn t+1.
Costs: 6.5bps/side on Σ|Δw|. Splits: TRAIN 2021-2023, TEST 2024→2026-08.
Results appended to results.csv PER ALPHA (survives cutoffs).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SCRATCH = Path("research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d")
OUT = Path("research/alpha-factory-2026-08/vol-dynamics")
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")


def load_panel():
    close, high, low, qvol = {}, {}, {}, {}
    for f in sorted(SCRATCH.glob("*.json")):
        try:
            rows = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        if not rows:
            continue
        a = np.array(rows, dtype=float)
        # real trading days only (volume>0 and trades>0) — fake pre-listing bars out
        m = (a[:, 5] > 0) & (a[:, 7] > 0)
        if m.sum() < 120:
            continue
        a = a[m]
        idx = pd.to_datetime(a[:, 0], unit="ms")
        sym = f.stem
        close[sym] = pd.Series(a[:, 4], index=idx)
        high[sym] = pd.Series(a[:, 2], index=idx)
        low[sym] = pd.Series(a[:, 3], index=idx)
        qvol[sym] = pd.Series(a[:, 6], index=idx)
    C = pd.DataFrame(close).sort_index()
    H = pd.DataFrame(high).reindex(C.index)
    L = pd.DataFrame(low).reindex(C.index)
    QV = pd.DataFrame(qvol).reindex(C.index)
    # de-dup index just in case
    C = C[~C.index.duplicated()]
    H, L, QV = (X[~X.index.duplicated()] for X in (H, L, QV))
    return C, H, L, QV


def book_returns(alpha: pd.DataFrame, R: pd.DataFrame, member: pd.DataFrame,
                 rebalance_every: int = 1):
    """Tercile L/S EW book from alpha ranks (decide t, earn t+1). Returns net series
    and gross turnover series."""
    sig = alpha.where(member)
    rank = sig.rank(axis=1, pct=True)
    n_valid = sig.notna().sum(axis=1)
    long_m = (rank >= 2 / 3).astype(float)
    short_m = (rank <= 1 / 3).astype(float)
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    W = long_m.div(nl, axis=0) * 0.5 - short_m.div(ns, axis=0) * 0.5
    W = W.fillna(0.0)
    if rebalance_every > 1:
        keep = np.arange(len(W)) % rebalance_every == 0
        W = W.where(pd.Series(keep, index=W.index), np.nan).ffill().fillna(0.0)
    Wl = W.shift(1).fillna(0.0)          # positions held during day t
    pnl_gross = (Wl * R).sum(axis=1)
    turn = (W - Wl).abs().sum(axis=1)    # traded notional at close t
    pnl_net = pnl_gross - turn.shift(1).fillna(0.0) * COST
    return pnl_net.where(n_valid >= 15, 0.0), turn


def metrics(pnl: pd.Series, lo: str, hi: str):
    p = pnl.loc[lo:hi]
    sd = p.std()
    sharpe = float(p.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0
    eq = (1 + p).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    return sharpe, float(p.mean() * 365), dd


def main():
    C, H, L, QV = load_panel()
    R = C.pct_change(fill_method=None).clip(-0.95, 5.0)
    adv = QV.rolling(30, min_periods=20).mean()
    # PIT top-50 by ADV among symbols trading that day
    member = adv.rank(axis=1, ascending=False) <= 50
    mkt = R.where(member).mean(axis=1)

    vol5 = R.rolling(5).std()
    vol20 = R.rolling(20).std()
    vol60 = R.rolling(60).std()

    # 7d momentum factor (for corr gate)
    mom7 = C.pct_change(7, fill_method=None)
    mom_pnl, _ = book_returns(mom7, R, member)

    with np.errstate(divide="ignore", invalid="ignore"):
        lnhl2 = (np.log(H / L) ** 2).replace([np.inf, -np.inf], np.nan)
        park20 = np.sqrt(lnhl2.rolling(20).mean() / (4 * np.log(2)))

        alphas = {
            # declared LONG LOW → negate so "high signal = long" convention holds
            "A1_volratio_5_60": -(vol5 / vol60),
            "A2_volofvol": -vol5.rolling(30).std(),
            "A3_parkinson_ratio": -(park20 / vol20),
            "A4_voltrend": -vol5.rolling(30).apply(
                lambda x: np.polyfit(np.arange(len(x)), x, 1)[0] if np.isfinite(x).all() else np.nan,
                raw=True),
            "A5_volmrd": -(vol5 / vol5.rolling(90).median()),
            "A6_avolcorr": R.abs().rolling(30).corr(QV),
        }

    res_path = OUT / "results.csv"
    if not res_path.exists():
        res_path.write_text("alpha,variant,train_sharpe,train_ret,train_dd,"
                            "test_sharpe,test_ret,test_dd,turn_yr,corr_mom,beta_mkt,"
                            "corr_vol_level,verdict\n")

    rows = {}
    for name, sig in alphas.items():
        pnl, turn = book_returns(sig, R, member)
        tr = metrics(pnl, *TRAIN)
        te = metrics(pnl, *TEST)
        pt = pnl.loc[TEST[0]:TEST[1]]
        mt = mom_pnl.loc[TEST[0]:TEST[1]]
        kt = mkt.loc[TEST[0]:TEST[1]]
        corr_mom = float(pt.corr(mt))
        beta = float(pt.cov(kt) / kt.var()) if kt.var() > 0 else 0.0
        # family-boundary check: rank-corr of signal with plain vol20 LEVEL on TEST
        s_te = sig.loc[TEST[0]:TEST[1]].where(member)
        v_te = (-vol20).loc[TEST[0]:TEST[1]].where(member)  # long-low-vol orientation
        # spearman = pearson of ranks (scipy not installed in .venv)
        cvl = float(np.nanmean([s_te.iloc[i].rank().corr(v_te.iloc[i].rank())
                                for i in range(0, len(s_te), 21)]))
        turn_yr = float(turn.loc[TEST[0]:TEST[1]].mean() * 365)
        verdict = "PASS" if (te[0] >= 1.0 and np.sign(tr[0]) == np.sign(te[0])
                             and abs(corr_mom) < 0.5 and abs(beta) < 0.3
                             and abs(cvl) <= 0.8) else "KILL"
        if abs(cvl) > 0.8:
            verdict = "KILL-REDUNDANT-VOL-LEVEL"
        rows[name] = (te[0], pnl)
        line = (f"{name},daily,{tr[0]:.2f},{tr[1]:.3f},{tr[2]:.3f},"
                f"{te[0]:.2f},{te[1]:.3f},{te[2]:.3f},{turn_yr:.0f},"
                f"{corr_mom:.2f},{beta:.2f},{cvl:.2f},{verdict}")
        with res_path.open("a") as fh:
            fh.write(line + "\n")
        print(line, flush=True)

    # weekly variant of best 2 by TEST sharpe
    best2 = sorted(rows, key=lambda k: rows[k][0], reverse=True)[:2]
    for name in best2:
        sig = alphas[name]
        pnl, turn = book_returns(sig, R, member, rebalance_every=7)
        tr = metrics(pnl, *TRAIN)
        te = metrics(pnl, *TEST)
        pt = pnl.loc[TEST[0]:TEST[1]]
        corr_mom = float(pt.corr(mom_pnl.loc[TEST[0]:TEST[1]]))
        kt = mkt.loc[TEST[0]:TEST[1]]
        beta = float(pt.cov(kt) / kt.var()) if kt.var() > 0 else 0.0
        turn_yr = float(turn.loc[TEST[0]:TEST[1]].mean() * 365)
        verdict = "PASS" if (te[0] >= 1.0 and np.sign(tr[0]) == np.sign(te[0])
                             and abs(corr_mom) < 0.5 and abs(beta) < 0.3) else "KILL"
        line = (f"{name},weekly,{tr[0]:.2f},{tr[1]:.3f},{tr[2]:.3f},"
                f"{te[0]:.2f},{te[1]:.3f},{te[2]:.3f},{turn_yr:.0f},"
                f"{corr_mom:.2f},{beta:.2f},,{verdict}")
        with res_path.open("a") as fh:
            fh.write(line + "\n")
        print(line, flush=True)

    # context lines
    m_tr = metrics(mom_pnl, *TRAIN)
    m_te = metrics(mom_pnl, *TEST)
    print(f"CONTEXT mom7 factor: TRAIN Sh {m_tr[0]:.2f} / TEST Sh {m_te[0]:.2f}", flush=True)
    print(f"CONTEXT universe size mean: {member.sum(axis=1).loc[TRAIN[0]:].mean():.0f}", flush=True)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parents[3])
    sys.exit(main())
