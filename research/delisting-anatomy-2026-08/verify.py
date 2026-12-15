"""Implementation QA for anatomy.py — NOT new hypothesis cells.

(a) mechanics spot-check: truncation of fwd30 at the delisting date, flag persistence,
    membership of the flagged bucket.
(b) POST-HOC DESCRIPTIVE coverage numbers (labelled as post-hoc in FINDINGS, no verdict
    weight): how many distinct coins the filter labels, and how persistent a flag is.

Run: PYTHONPATH=. .venv/bin/python research/delisting-anatomy-2026-08/verify.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alpha-lab"))
import alpha_lib as AL  # noqa: E402


def main() -> None:
    panel = AL.load_panel(fields=("close", "qvol"))
    base = AL.build_base(panel)
    close, qvol = panel["close"], panel["qvol"]
    real = close.notna()
    idx = close.index
    panel_end = idx[real.any(axis=1)][-1]
    ret, mkt = base.ret, base.mkt
    ok_day = ret.notna().mul(mkt.notna().astype(int), axis=0).astype(bool)
    excess = ret.sub(mkt, axis=0).where(ok_day)
    ex_cum = excess.fillna(0.0).cumsum()
    fwd30 = ex_cum.shift(-30) - ex_cum

    adv20 = qvol.rolling(20, min_periods=15).mean()
    peak180 = adv20.rolling(180, min_periods=90).max()
    adv20, peak180 = adv20.where(real), peak180.where(real)
    computable = adv20.notna() & peak180.notna() & real

    last_bar = pd.Series({c: close[c].last_valid_index() for c in close.columns}).dropna()
    delisted = last_bar[last_bar <= panel_end - pd.Timedelta(days=30)]
    survivors = last_bar[last_bar > panel_end - pd.Timedelta(days=30)]

    print("=" * 74)
    print("(a) MECHANICS SPOT-CHECK — fwd30 truncation at delisting")
    print("=" * 74)
    for sym in list(delisted.index)[:3] + ["LUNAUSDT"]:
        if sym not in delisted.index:
            continue
        D = delisted[sym]
        t = D - pd.Timedelta(days=5)
        manual = excess[sym].loc[t + pd.Timedelta(days=1):t + pd.Timedelta(days=30)].sum()
        auto = fwd30[sym].get(t, np.nan)
        tail = excess[sym].loc[D + pd.Timedelta(days=1):].notna().sum()
        print(f"  {sym:>14} D={D.date()}  fwd30(D-5d): auto {auto:+.4f} vs manual "
              f"{manual:+.4f}  match={np.isclose(auto, manual)}  bars_after_D={tail}")
    tail_rows = fwd30.loc[panel_end - pd.Timedelta(days=29):]
    print(f"  unobservable tail rows (set NaN in anatomy.py): {len(tail_rows)} rows from "
          f"{tail_rows.index[0].date()}")

    print("\n" + "=" * 74)
    print("(b) POST-HOC DESCRIPTIVE — what population does the filter actually label?")
    print("=" * 74)
    for X in (10, 20):
        flag = (adv20 < (X / 100.0) * peak180) & computable
        surv_flag = flag[survivors.index]
        n_coins = int(surv_flag.any(axis=0).sum())
        frac_days = surv_flag.sum(axis=0) / computable[survivors.index].sum(axis=0).replace(0, np.nan)
        runs = []
        for c in survivors.index:
            s = flag[c].dropna()
            if not s.any():
                continue
            grp = (s != s.shift()).cumsum()[s]
            runs.extend(s[s].groupby(grp).size().tolist())
        print(f"\n  X={X}%: {n_coins}/{len(survivors)} SURVIVOR coins ever flagged "
              f"({n_coins / len(survivors):.0%})")
        print(f"    per-coin share of its own computable days flagged: median "
              f"{frac_days.median():.1%}, p75 {frac_days.quantile(.75):.1%}, "
              f"p90 {frac_days.quantile(.90):.1%}")
        print(f"    flag-run length (consecutive flagged days): median "
              f"{np.median(runs):.0f}d, p75 {np.percentile(runs, 75):.0f}d, "
              f"max {max(runs)}d  -> persistence, not an event trigger")
        # how much of the panel's traded notional does the flag cover?
        qv_flag = qvol.where(flag).sum().sum()
        qv_all = qvol.where(computable).sum().sum()
        print(f"    share of computable-day QUOTE VOLUME sitting in flagged days: "
              f"{qv_flag / qv_all:.2%}  (filter excludes tiny notional)")

    print("\n" + "=" * 74)
    print("(b2) POST-HOC LIFT — apples-to-apples base rate (the number B1 was missing)")
    print("=" * 74)
    post = []
    for X in (10, 20):
        flag = (adv20 < (X / 100.0) * peak180) & computable
        # coin-DAY rate, like-for-like: delisted coins' days up to D-30 vs survivor days
        dm = pd.DataFrame(False, index=idx, columns=close.columns)
        for c, D in delisted.items():
            dm.loc[:D - pd.Timedelta(days=30), c] = True
        del_pool = computable & dm
        sur_pool = computable & pd.DataFrame(
            np.tile(np.array([c in survivors.index for c in close.columns]), (len(idx), 1)),
            index=idx, columns=close.columns)
        rd = float((flag & del_pool).values.sum()) / float(del_pool.values.sum())
        rs = float((flag & sur_pool).values.sum()) / float(sur_pool.values.sum())
        # coin-level, restricted to coins with >=200 real bars (matched computability)
        eligible_d = [c for c, D in delisted.items()
                      if int(real[c].loc[:D - pd.Timedelta(days=30)].sum()) >= 200]
        eligible_s = [c for c in survivors.index if int(real[c].sum()) >= 200]
        ed = np.mean([bool(flag[c].loc[:delisted[c] - pd.Timedelta(days=30)].any())
                      for c in eligible_d])
        es = np.mean([bool(flag[c].any()) for c in eligible_s])
        print(f"\n  X={X}%  coin-DAY flag rate: delisted-pre-D30 {rd:.1%} vs survivors "
              f"{rs:.1%}  -> LIFT {rd / rs:.2f}x")
        print(f"  X={X}%  coin-LEVEL ever-flagged (>=200 real bars): delisted "
              f"{ed:.1%} (n={len(eligible_d)}) vs survivors {es:.1%} (n={len(eligible_s)})"
              f"  -> LIFT {ed / es:.2f}x")
        post += [
            dict(section="POSTHOC", cell="flagrate_coinday_delisted_preD30", variant=f"X{X}",
                 pool="delisted", metric="fraction", value=round(rd, 4),
                 n=int(del_pool.values.sum()), note="like-for-like vs B3"),
            dict(section="POSTHOC", cell="flagrate_coinday_survivors", variant=f"X{X}",
                 pool="survivors", metric="fraction", value=round(rs, 4),
                 n=int(sur_pool.values.sum()), note=f"lift={rd / rs:.2f}x"),
            dict(section="POSTHOC", cell="everflagged_coinlevel_delisted", variant=f"X{X}",
                 pool="delisted>=200bars", metric="fraction", value=round(float(ed), 4),
                 n=len(eligible_d), note=""),
            dict(section="POSTHOC", cell="everflagged_coinlevel_survivors", variant=f"X{X}",
                 pool="survivors>=200bars", metric="fraction", value=round(float(es), 4),
                 n=len(eligible_s), note=f"lift={ed / es:.2f}x"),
        ]
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv")
    df = pd.read_csv(rp)
    df = df[df["section"] != "POSTHOC"]
    pd.concat([df, pd.DataFrame(post)], ignore_index=True).to_csv(rp, index=False)
    print(f"\n  appended {len(post)} POSTHOC rows to results.csv")

    print("\n" + "=" * 74)
    print("(c) HL PANEL universe provenance check (why C4 returned 0)")
    print("=" * 74)
    fd = "data_store/funding/hyperliquid"
    if os.path.isdir(fd):
        dirs = sorted(d for d in os.listdir(fd) if os.path.isdir(os.path.join(fd, d)))
        print(f"  HL panel universe was enumerated from {fd}: {len(dirs)} coin dirs.")
        print("  Those dirs exist only for coins with a CURRENT funding history fetch =>")
        print("  a coin already delisted from HL would never enter the panel at all.")
    else:
        print(f"  {fd} not present in this checkout.")


if __name__ == "__main__":
    main()
