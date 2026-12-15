"""Strategy grid (PREREG §4-§6, §9) + the K4 head-to-head vs own-momentum.

Usage: PYTHONPATH=. .venv/bin/python .../s02_strategy.py --block train|test|full
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/opus5-sweep-2026-08/btc-alt-leadlag")
import lib_leadlag as L  # noqa: E402
from s01_stat_facts import BLOCKS, build, logret_k, cum_k  # noqa: E402


def beta_weights(ret: pd.DataFrame, btc: pd.Series, win: int = 90) -> pd.DataFrame:
    """PIT rolling-90d beta weights (floored at 0, normalised)."""
    var = btc.rolling(win).var()
    b = ret.apply(lambda c: c.rolling(win).cov(btc) / var)
    b = b.shift(1).clip(lower=0.0)
    avail = ret.notna().shift(1, fill_value=False)
    b = b.where(avail)
    s = b.sum(axis=1).replace(0, np.nan)
    return b.div(s, axis=0).fillna(0.0)


def make_pos(sig: pd.Series, h: int, book: str, enc: str, zwin: int = 60) -> pd.Series:
    """sig = trailing k-day log return series (decision variable at close t).

    Returns pos_t = exposure HELD during day t (uses only info <= close t-1).
    """
    if enc == "sign":
        s = np.sign(sig)
        s = s.where(s != 0, 0.0)
        if book == "LF":
            s = s.clip(lower=0.0)
    elif enc == "zcont":
        z = sig / sig.rolling(zwin).std()
        s = z.clip(-1.0, 1.0)
        if book == "LF":
            s = s.clip(lower=0.0)
    else:
        raise ValueError(enc)
    # overlapping h-day holding: average the last h decisions, each lagged >=1 day
    lagged = pd.concat([s.shift(i) for i in range(1, h + 1)], axis=1)
    return lagged.mean(axis=1)


def run_cell(D, wmat, pos: pd.Series, lo, hi):
    ret = D["ret"]
    w = wmat.mul(pos.reindex(wmat.index), axis=0)
    gross, net, turn = L.apply_costs(w, ret)
    g = L.slice_dates(gross, lo, hi)
    n = L.slice_dates(net, lo, hi)
    t = L.slice_dates(turn, lo, hi)
    p = L.perf(n)
    p["gross_sharpe"] = L.sharpe(g)
    p["gross_cagr"] = L.cagr(g)
    p["turn_ann"] = float(t.mean() * 365.0)
    p["cost_ann"] = float(t.mean() * L.COST_PER_SIDE * 365.0)
    px = L.slice_dates(pos, lo, hi)
    p["exposure"] = float(px.mean())
    ch = (px.round(6).diff().abs() > 1e-9).mean()
    p["hold_days"] = float(1.0 / ch) if ch > 0 else float("inf")
    return p, g, n


def nw_t(x: pd.Series, lags: int = 5) -> float:
    x = pd.Series(x).dropna().values.astype(float)
    n = len(x)
    if n < 20:
        return float("nan")
    m = x.mean()
    e = x - m
    s = float(e @ e) / n
    for l in range(1, lags + 1):
        w = 1.0 - l / (lags + 1.0)
        s += 2.0 * w * float(e[l:] @ e[:-l]) / n
    return m / np.sqrt(max(s, 1e-300) / n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default="train")
    ap.add_argument("--eth", action="store_true")
    ap.add_argument("--nextopen", action="store_true", help="execute at next open")
    args = ap.parse_args()
    lo, hi = BLOCKS[args.block]
    D = build(include_eth=args.eth)
    if args.nextopen:
        # Open-to-open execution with one extra bar of delay.
        # ret_oo at index t spans open_{t-1} -> open_t, i.e. it is ALREADY KNOWN at
        # close_t. Our convention is w_t = book held during day t, decided at close_{t-1}.
        # A decision at close_{t-1} can only be filled at open_t and earns
        # open_{t+1}/open_t - 1  ==  ret_oo.shift(-1) at index t.
        # (Using ret_oo unshifted is a 1-bar look-ahead; it produced a fake
        #  gross Sharpe of +10.0 before this was fixed. See FINDINGS.md "positive
        #  control".)
        op = D["open"][D["alts"]]
        ret_oo = op.pct_change().where(D["ret"].notna())
        D["ret"] = ret_oo.shift(-1)
        D["w"] = L.equal_weights(D["ret"])
        D["basket"] = (D["w"] * D["ret"].fillna(0.0)).sum(axis=1)

    btc_close = D["close"]["BTC"]
    ew = L.equal_weights(D["ret"])
    bw = beta_weights(D["ret"], D["btc"])

    print(f"BLOCK={args.block} {lo}..{hi}  eth={args.eth} nextopen={args.nextopen}")
    # ---- benchmarks
    bh_g, bh_n, bh_t = L.apply_costs(ew, D["ret"])
    print("\nBENCHMARKS")
    print(f"  alt basket B&H  gross {L.fmt_perf(L.perf(L.slice_dates(bh_g, lo, hi)))}")
    print(f"  alt basket B&H  net   {L.fmt_perf(L.perf(L.slice_dates(bh_n, lo, hi)))}"
          f"  turn_ann={L.slice_dates(bh_t, lo, hi).mean()*365:.1f}")
    btc_r = L.slice_dates(btc_close.pct_change(), lo, hi)
    print(f"  BTC B&H         gross {L.fmt_perf(L.perf(btc_r))}")

    # ---- grid
    rows = []
    for k in (1, 2, 3):
        sigB = logret_k(btc_close, k)
        sigM = cum_k(D["basket"], k)  # own-momentum control signal
        for h in (1, 2, 3):
            for enc in ("sign", "zcont"):
                for book in ("LF", "LS"):
                    for wt, wmat in (("EW", ew), ("beta", bw)):
                        posB = make_pos(sigB, h, book, enc)
                        pB, gB, nB = run_cell(D, wmat, posB, lo, hi)
                        posM = make_pos(sigM, h, book, enc)
                        pM, gM, nM = run_cell(D, wmat, posM, lo, hi)
                        diff = (nB - nM).dropna()
                        rows.append(dict(
                            k=k, h=h, enc=enc, book=book, wt=wt,
                            gross_sh=pB["gross_sharpe"], net_sh=pB["sharpe"],
                            net_cagr=pB["cagr"], maxdd=pB["maxdd"],
                            turn=pB["turn_ann"], cost=pB["cost_ann"],
                            hold=pB["hold_days"], expo=pB["exposure"],
                            own_net_sh=pM["sharpe"], own_net_cagr=pM["cagr"],
                            diff_t=nw_t(diff, lags=5), diff_mean_ann=diff.mean() * 365,
                        ))
    df = pd.DataFrame(rows)
    out = (
        "./research/opus5-sweep-2026-08/btc-alt-leadlag/"
        f"grid_{args.block}{'_eth' if args.eth else ''}{'_oo' if args.nextopen else ''}.csv"
    )
    df.to_csv(out, index=False)

    prim = df[(df.k == 1) & (df.h == 1) & (df.enc == "sign") & (df.book == "LF") & (df.wt == "EW")]
    print("\nPRIMARY CELL (k=1,h=1,sign,LF,EW)")
    for _, r in prim.iterrows():
        print(f"  gross_Sharpe={r.gross_sh:+.3f}  net_Sharpe={r.net_sh:+.3f}  "
              f"net_CAGR={r.net_cagr*100:+.2f}%  MaxDD={r.maxdd*100:.2f}%")
        print(f"  turnover_ann={r.turn:.1f}x  cost_drag={r.cost*100:.2f}%/yr  "
              f"mean_hold={r.hold:.2f}d  avg_exposure={r.expo:.3f}")
        print(f"  own-mom twin net_Sharpe={r.own_net_sh:+.3f}   "
              f"BTC-minus-own diff t={r.diff_t:+.2f} (ann {r.diff_mean_ann*100:+.2f}%)")

    print("\nGRID SUMMARY (72 cells)")
    print(f"  net Sharpe: mean={df.net_sh.mean():+.3f} med={df.net_sh.median():+.3f} "
          f"min={df.net_sh.min():+.3f} max={df.net_sh.max():+.3f}  "
          f"frac>0 = {(df.net_sh > 0).mean()*100:.1f}%")
    print(f"  gross Sharpe: mean={df.gross_sh.mean():+.3f} med={df.gross_sh.median():+.3f} "
          f"frac>0 = {(df.gross_sh > 0).mean()*100:.1f}%")
    print(f"  BTC-vs-own diff t: mean={df.diff_t.mean():+.3f} "
          f"frac t>1.0 = {(df.diff_t > 1.0).mean()*100:.1f}%  "
          f"frac t>2.0 = {(df.diff_t > 2.0).mean()*100:.1f}%")
    print("\n  best 6 cells by net Sharpe:")
    print(df.sort_values("net_sh", ascending=False).head(6).to_string(index=False,
          columns=["k", "h", "enc", "book", "wt", "gross_sh", "net_sh", "net_cagr",
                   "maxdd", "turn", "own_net_sh", "diff_t"],
          float_format=lambda v: f"{v:+.3f}"))
    print("\n  worst 3 cells by net Sharpe:")
    print(df.sort_values("net_sh").head(3).to_string(index=False,
          columns=["k", "h", "enc", "book", "wt", "gross_sh", "net_sh", "net_cagr",
                   "maxdd", "turn", "own_net_sh", "diff_t"],
          float_format=lambda v: f"{v:+.3f}"))
    print(f"\n  wrote {out}")


if __name__ == "__main__":
    main()
