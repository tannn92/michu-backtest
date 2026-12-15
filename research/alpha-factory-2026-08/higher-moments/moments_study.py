"""Higher-moment XS alphas on crypto perps — factory-standard harness (see PREREG.txt)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
KLINES = ROOT / "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
OUT = Path(__file__).resolve().parent
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")


def load_panel() -> tuple[pd.DataFrame, pd.DataFrame]:
    closes, qvols = {}, {}
    for f in sorted(KLINES.glob("*.json")):
        rows = json.loads(f.read_text())
        if len(rows) < 90:
            continue
        a = np.array(rows, dtype=float)
        m = a[:, 5] > 0  # volume>0 = real trading (fake pre-listing rows dropped)
        if m.sum() < 90:
            continue
        idx = pd.to_datetime(a[m, 0], unit="ms")
        closes[f.stem] = pd.Series(a[m, 4], index=idx)
        qvols[f.stem] = pd.Series(a[m, 6], index=idx)
    C = pd.DataFrame(closes).sort_index()
    Q = pd.DataFrame(qvols).reindex(C.index)
    C = C[~C.index.duplicated()]
    Q = Q[~Q.index.duplicated()]
    return C, Q


def ls_book(sig: pd.DataFrame, elig: pd.DataFrame, ret: pd.DataFrame,
            long_low: bool, rebal_every: int = 1) -> pd.DataFrame:
    """Daily tercile L/S EW book. sig at t -> weights held over t+1 return."""
    s = sig.where(elig)
    W = pd.DataFrame(0.0, index=s.index, columns=s.columns)
    last_w = None
    for i, (ts, row) in enumerate(s.iterrows()):
        if last_w is not None and rebal_every > 1 and i % rebal_every:
            W.iloc[i] = last_w
            continue
        v = row.dropna()
        if len(v) < 15:
            last_w = W.iloc[i]
            continue
        q1, q2 = v.quantile(1 / 3), v.quantile(2 / 3)
        lo, hi = v[v <= q1].index, v[v >= q2].index
        w = pd.Series(0.0, index=s.columns)
        if len(lo) and len(hi):
            if long_low:
                w[lo], w[hi] = 0.5 / len(lo), -0.5 / len(hi)
            else:
                w[lo], w[hi] = -0.5 / len(lo), 0.5 / len(hi)
        W.iloc[i] = w
        last_w = w
    # pnl_t+1 = W_t . ret_t+1 ; cost on |dW|
    pnl = (W.shift(1) * ret).sum(axis=1)
    tc = W.diff().abs().sum(axis=1).shift(1).fillna(0) * COST
    return pd.DataFrame({"gross": pnl, "net": pnl - tc,
                         "turn": W.diff().abs().sum(axis=1).shift(1).fillna(0)})


def stats(x: pd.Series, lo: str, hi: str) -> dict:
    p = x.loc[lo:hi]
    sd = p.std()
    eq = (1 + p).cumprod()
    n = max(len(p), 1)
    return {"sharpe": float(p.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
            "ann_ret": float(eq.iloc[-1] ** (365 / n) - 1) if len(p) else 0.0,
            "maxdd": float((eq / eq.cummax() - 1).min()) if len(p) else 0.0}


def main() -> None:
    C, Q = load_panel()
    ret = C.pct_change(fill_method=None)
    ret = ret.where(ret.abs() < 3)  # guard vs residual data glitches (declared)
    mkt = ret.mean(axis=1)

    adv30 = Q.rolling(30, min_periods=30).mean()
    nobs = ret.notna().rolling(61, min_periods=1).sum()
    elig = (adv30.rank(axis=1, ascending=False) <= 50) & (nobs >= 61)

    # signals (through t)
    r20 = ret.rolling(20, min_periods=20)
    beta = ret.rolling(60, min_periods=60).cov(mkt).div(mkt.rolling(60, min_periods=60).var(), axis=0)
    resid = ret.sub(beta.mul(mkt, axis=0))
    sigs = {
        "A1_skew20": (r20.skew(), True),
        "A2_max20": (r20.max(), True),
        "A3_ivol20": (resid.rolling(20, min_periods=20).std(), True),
        "A4_kurt20": (r20.kurt(), True),
        "A5_ac1_30": (ret.rolling(30, min_periods=30)
                      .apply(lambda a: pd.Series(a).autocorr(1), raw=False), False),
        "A6_dsemi20": ((ret.where(ret < 0).rolling(20, min_periods=5).std()
                        / ret.rolling(20, min_periods=20).std()), True),
        "REF_mom7": (C.pct_change(7, fill_method=None), False),  # reference factor
    }

    rows, series = [], {}
    for name, (sig, long_low) in sigs.items():
        book = ls_book(sig, elig, ret, long_low)
        series[name] = book["net"]
        tr, te = stats(book["net"], *TRAIN), stats(book["net"], *TEST)
        te_slice = book.loc[TEST[0]:TEST[1]]
        b = float(np.polyfit(mkt.loc[TEST[0]:TEST[1]].fillna(0),
                             te_slice["net"].fillna(0), 1)[0])
        rows.append({"alpha": name, "train_sh": tr["sharpe"], "test_sh": te["sharpe"],
                     "train_ret": tr["ann_ret"], "test_ret": te["ann_ret"],
                     "test_dd": te["maxdd"],
                     "turn_yr": float(book["turn"].loc[TEST[0]:TEST[1]].mean() * 365),
                     "beta_mkt": b})
        print(f"{name:11s} trainSh {tr['sharpe']:+.2f}  testSh {te['sharpe']:+.2f}  "
              f"testRet {te['ann_ret']:+7.1%}  DD {te['maxdd']:6.1%}  "
              f"turn {rows[-1]['turn_yr']:5.0f}x  beta {b:+.2f}", flush=True)

    mom = series["REF_mom7"].loc[TEST[0]:TEST[1]]
    df = pd.DataFrame(rows)
    df["corr_mom_test"] = [float(series[n].loc[TEST[0]:TEST[1]].corr(mom))
                           if n != "REF_mom7" else 1.0 for n in df["alpha"]]
    df["pass"] = ((df["test_sh"] >= 1.0) & (np.sign(df["train_sh"]) == np.sign(df["test_sh"]))
                  & (df["corr_mom_test"].abs() < 0.5) & (df["beta_mkt"].abs() < 0.3)
                  & (df["alpha"] != "REF_mom7"))
    df.to_csv(OUT / "results.csv", index=False)
    print(df.round(3).to_string(index=False))

    # weekly variant for best 2 TEST performers (disclosed post-selection)
    best2 = df[df["alpha"] != "REF_mom7"].nlargest(2, "test_sh")["alpha"]
    for name in best2:
        sig, long_low = sigs[name]
        book = ls_book(sig, elig, ret, long_low, rebal_every=5)
        tr, te = stats(book["net"], *TRAIN), stats(book["net"], *TEST)
        print(f"WEEKLY {name:11s} trainSh {tr['sharpe']:+.2f} testSh {te['sharpe']:+.2f} "
              f"turn {float(book['turn'].loc[TEST[0]:TEST[1]].mean() * 365):.0f}x", flush=True)


if __name__ == "__main__":
    main()
