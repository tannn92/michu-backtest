"""HL−Binance funding divergence — H1 mean-reversion, H2 predictive content,
H3 funding-cost forecasting. Per PREREG.md (frozen before this file ran)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "btc-alt-leadlag"))
from lib_leadlag import ols_hac  # noqa: E402  (reused HAC/NW OLS)

SCRATCH = HERE / "scratch"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "LINK", "LTC", "ADA", "BNB",
         "ARB", "OP", "SUI", "WLD"]
MIN_JOINT_DAYS = 365
TRAIN_FRAC = 0.70


def daily_sum(df: pd.DataFrame) -> pd.Series:
    d = pd.to_datetime(df["ts"], unit="ms").dt.floor("D")
    return df.groupby(d)["rate"].sum()


def load_coin(coin: str) -> pd.DataFrame | None:
    try:
        hl = pd.read_parquet(SCRATCH / f"{coin}_hlfund.parquet")
        bn = pd.read_parquet(SCRATCH / f"{coin}_bnfund.parquet")
        px = pd.read_parquet(SCRATCH / f"{coin}_hlpx.parquet")
    except Exception:
        return None
    f_hl, f_bn = daily_sum(hl), daily_sum(bn)
    close = pd.Series(px["close"].values,
                      index=pd.to_datetime(px["ts"], unit="ms").dt.floor("D"))
    close = close[~close.index.duplicated(keep="last")]
    df = pd.DataFrame({"f_hl": f_hl, "f_bn": f_bn, "close": close}).dropna()
    if len(df) < MIN_JOINT_DAYS:
        return None
    df["s"] = df["f_hl"] - df["f_bn"]
    df["ret1"] = df["close"].pct_change().shift(-1)                     # r(d+1)
    df["ret3"] = df["close"].pct_change(3).shift(-3)                    # r(d+1..d+3)
    roll = lambda x: (x - x.rolling(60, min_periods=30).mean()) / \
        x.rolling(60, min_periods=30).std()                             # noqa: E731
    df["z_s"], df["z_fhl"] = roll(df["s"]), roll(df["f_hl"])
    return df


def ar1(s: pd.Series) -> tuple[float, float]:
    x, y = s.shift(1).dropna(), s.dropna()
    ix = x.index.intersection(y.index)
    x, y = x.loc[ix].values, y.loc[ix].values
    X = np.column_stack([np.ones_like(x), x])
    r = ols_hac(y, X, lags=5)
    phi = float(r["beta"][1])
    hl = np.log(0.5) / np.log(abs(phi)) if 0 < phi < 1 else np.nan
    return phi, hl


def reg_h2(df: pd.DataFrame, ycol: str, lags: int):
    d = df.dropna(subset=[ycol, "z_s", "z_fhl"])
    if len(d) < 120:
        return None
    X = np.column_stack([np.ones(len(d)), d["z_s"].values, d["z_fhl"].values])
    r = ols_hac(d[ycol].values, X, lags=lags)
    # uncontrolled (spread only) for the "control absorbs it" check
    ru = ols_hac(d[ycol].values,
                 np.column_stack([np.ones(len(d)), d["z_s"].values]), lags=lags)
    return {"n": len(d), "b_s": r["beta"][1], "t_s": r["t"][1],
            "b_fhl": r["beta"][2], "t_fhl": r["t"][2],
            "b_s_unc": ru["beta"][1], "t_s_unc": ru["t"][1]}


def fama_macbeth(panel: dict[str, pd.DataFrame], ycol: str, days: pd.DatetimeIndex,
                 lags: int):
    """Daily cross-sectional slope of ycol on z_s (z_fhl controlled), NW t on slopes."""
    slopes = []
    for d in days:
        rows = []
        for coin, df in panel.items():
            if d in df.index:
                r = df.loc[d]
                if np.isfinite(r[ycol]) and np.isfinite(r["z_s"]) and np.isfinite(r["z_fhl"]):
                    rows.append((r[ycol], r["z_s"], r["z_fhl"]))
        if len(rows) < 6:
            continue
        a = np.array(rows)
        X = np.column_stack([np.ones(len(a)), a[:, 1], a[:, 2]])
        try:
            beta = np.linalg.lstsq(X, a[:, 0], rcond=None)[0]
            slopes.append(beta[1])
        except np.linalg.LinAlgError:
            continue
    s = np.array(slopes)
    if len(s) < 60:
        return None
    X1 = np.ones((len(s), 1))
    r = ols_hac(s, X1, lags=lags)
    return {"n_days": len(s), "mean_slope": r["beta"][0], "t": r["t"][0]}


def h3(df: pd.DataFrame, split: int):
    """Predict realized next-h-day HL funding: naive trail-L vs +spread."""
    out = {}
    for h in (1, 3):
        y = df["f_hl"].rolling(h).sum().shift(-h)
        for L in (3, 7):
            trail = df["f_hl"].rolling(L).mean()
            d = pd.DataFrame({"y": y, "trail": trail, "s": df["s"]}).dropna()
            tr, te = d.iloc[:split], d.iloc[split:]
            if len(te) < 60:
                continue
            for name, cols in (("naive", ["trail"]), ("aug", ["trail", "s"])):
                Xtr = np.column_stack([np.ones(len(tr))] + [tr[c].values for c in cols])
                beta = np.linalg.lstsq(Xtr, tr["y"].values, rcond=None)[0]
                Xte = np.column_stack([np.ones(len(te))] + [te[c].values for c in cols])
                pred = Xte @ beta
                mae = np.mean(np.abs(te["y"].values - pred))
                out[(h, L, name)] = mae
    return out


def main() -> None:
    panel = {}
    for c in COINS:
        df = load_coin(c)
        if df is not None:
            panel[c] = df
            print(f"{c}: {len(df)} joint days {df.index[0].date()}→{df.index[-1].date()} "
                  f"corr(f_hl,f_bn)={df['f_hl'].corr(df['f_bn']):.3f} "
                  f"mean f_hl={df['f_hl'].mean()*365*100:+.1f}%/yr "
                  f"f_bn={df['f_bn'].mean()*365*100:+.1f}%/yr")
        else:
            print(f"{c}: EXCLUDED (missing or <{MIN_JOINT_DAYS} joint days)")
    print(f"\nuniverse: {len(panel)} coins")

    print("\n=== H1: spread AR(1) / half-life (full sample) ===")
    phis = []
    for c, df in panel.items():
        phi, hlife = ar1(df["s"])
        phis.append(phi)
        print(f"{c:5s} phi={phi:+.3f} half-life={hlife:5.1f}d "
              f"spread mean={df['s'].mean()*365*100:+.2f}%/yr sd={df['s'].std()*1e4:.2f}bp/d")
    print(f"pooled mean phi={np.mean(phis):+.3f}")

    print("\n=== H2: forward HL returns ~ z_spread + z_fHL (NW) ===")
    for label in ("TRAIN", "TEST"):
        print(f"-- {label} --")
        agree = {"ret1": 0, "ret3": 0}
        tot = {"ret1": 0, "ret3": 0}
        for c, df in panel.items():
            split = int(len(df) * TRAIN_FRAC)
            part = df.iloc[:split] if label == "TRAIN" else df.iloc[split:]
            for ycol, lags in (("ret1", 2), ("ret3", 4)):
                r = reg_h2(part, ycol, lags)
                if r is None:
                    continue
                tot[ycol] += 1
                if r["b_s"] < 0:
                    agree[ycol] += 1
                print(f"{c:5s} {ycol}: b_s={r['b_s']*1e4:+7.2f}bp/z t={r['t_s']:+5.2f} "
                      f"(unc t={r['t_s_unc']:+5.2f}) b_fhl t={r['t_fhl']:+5.2f} n={r['n']}")
        for ycol in ("ret1", "ret3"):
            if tot[ycol]:
                print(f"   sign-agreement (b_s<0) {ycol}: {agree[ycol]}/{tot[ycol]}")
        # pooled Fama-MacBeth
        all_days = sorted(set().union(*[set(df.index) for df in panel.values()]))
        # split days by calendar via pooled fraction
        cut = all_days[int(len(all_days) * TRAIN_FRAC)]
        days = pd.DatetimeIndex([d for d in all_days
                                 if (d < cut) == (label == "TRAIN")])
        for ycol, lags in (("ret1", 2), ("ret3", 4)):
            fm = fama_macbeth(panel, ycol, days, lags)
            if fm:
                print(f"   POOLED-FM {ycol}: mean_slope={fm['mean_slope']*1e4:+.2f}bp/z "
                      f"t={fm['t']:+.2f} n_days={fm['n_days']}")

    print("\n=== H3: predict realized next-h-day HL funding (TEST MAE, bp) ===")
    win = 0
    tot = 0
    for c, df in panel.items():
        split = int(len(df) * TRAIN_FRAC)
        maes = h3(df, split)
        if not maes:
            continue
        best_naive = min(v for (h, L, n), v in maes.items() if n == "naive")
        best_aug = min(v for (h, L, n), v in maes.items() if n == "aug")
        impr = 1 - best_aug / best_naive
        tot += 1
        if impr >= 0.10:
            win += 1
        # h=1 detail
        n1 = min(v for (h, L, n), v in maes.items() if n == "naive" and h == 1)
        a1 = min(v for (h, L, n), v in maes.items() if n == "aug" and h == 1)
        print(f"{c:5s} h1: naive={n1*1e4:.3f} aug={a1*1e4:.3f} | "
              f"best: naive={best_naive*1e4:.3f} aug={best_aug*1e4:.3f} "
              f"improvement={impr*100:+.1f}%")
    print(f"H3 gate (≥10% MAE cut): {win}/{tot} coins "
          f"({'PASS' if tot and win / tot >= 0.6 else 'FAIL'} vs ≥60% bar)")


if __name__ == "__main__":
    main()
