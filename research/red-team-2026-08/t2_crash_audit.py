"""RED-TEAM T2 — audit "ISOLATED crash tiếp diễn −8.6%/10d" (PREREG-T2.txt, frozen).

V0 replication gate → V1 leave-one-out market → V2 no-truncation → V3 chained de-cluster
→ V1+V2 (kịch bản sạch nhất, quyết định verdict).

Run: PYTHONPATH=. .venv/bin/python research/red-team-2026-08/t2_crash_audit.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
COST_RT = 0.0013
HALVES = (("2020-01-01", "2023-12-31"), ("2024-01-01", "2099-01-01"))
KS = (1, 2, 3, 5, 10)


def build():
    panel = al.load_panel(fields=("open", "high", "low", "close", "qvol"))
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    member = (rank <= 50) & ret.notna()
    n_mem = member.sum(axis=1)
    mkt = ret.where(member).mean(axis=1)

    sig60 = ret.rolling(60, min_periods=40).std().shift(1)
    adv20 = qvol.rolling(20, min_periods=20).mean().shift(1)
    ev = (ret <= -2.5 * sig60) & (qvol >= 2 * adv20) & member

    btc = ret["BTCUSDT"]
    btc_sig = btc.rolling(60, min_periods=40).std().shift(1)
    iso_day = btc.abs() < 1 * btc_sig
    sys_day = btc <= -1 * btc_sig

    adj_in = ret.sub(mkt, axis=0)                       # bản gốc: coin NẰM TRONG rổ
    # leave-one-out: mkt_ex(i,t) = (Σ ret_member − ret_i·1[i∈mem]) / (n − 1[i∈mem])
    memf = member.astype(float)
    num = (mkt * n_mem).values[:, None] - (ret.fillna(0.0) * memf).values
    den = n_mem.values[:, None] - memf.values
    with np.errstate(invalid="ignore", divide="ignore"):
        mkt_ex = pd.DataFrame(np.where(den > 0, num / den, np.nan),
                              index=ret.index, columns=ret.columns)
    adj_ex = ret - mkt_ex
    return close, ret, member, rank, ev, iso_day, sys_day, adj_in, adj_ex, n_mem


def declust_orig(ev: pd.DataFrame) -> pd.DataFrame:
    return ev & ~ev.shift(1).fillna(False).rolling(5, min_periods=1).max().astype(bool)


def declust_chain(ev: pd.DataFrame) -> pd.DataFrame:
    """Luật chained chuẩn: giữ nếu ≥6 ngày sau event ĐƯỢC GIỮ gần nhất (cùng coin)."""
    out = np.zeros(ev.shape, dtype=bool)
    V = ev.values
    for c in range(V.shape[1]):
        last = -10 ** 9
        idx = np.where(V[:, c])[0]
        for r in idx:
            if r - last >= 6:
                out[r, c] = True
                last = r
    return pd.DataFrame(out, index=ev.index, columns=ev.columns)


def events_table(ev_dc, close, ret, rank, iso_day, sys_day, adj_in, adj_ex):
    dates, syms = close.index, close.columns
    rows = []
    for r, c in zip(*np.where(ev_dc.values)):
        typ = ("ISOLATED" if bool(iso_day.iloc[r])
               else ("SYSTEMIC" if bool(sys_day.iloc[r]) else "OTHER"))
        # cửa sổ t+1..t+10 (bản gốc dùng np.nansum -> NaN coi như 0)
        end = min(r + 11, len(dates))
        win_in = adj_in.iloc[r + 1:end, c].values
        win_ex = adj_ex.iloc[r + 1:end, c].values
        raw = ret.iloc[r + 1:end, c].values
        n_avail = end - (r + 1)
        n_nan = int(np.isnan(raw).sum())
        full10 = (n_avail == 10) and (n_nan == 0)
        row = dict(date=dates[r], sym=syms[c], type=typ, n_avail=n_avail, n_nan=n_nan,
                   full10=full10, ev_ret=float(ret.iloc[r, c]))
        for k in KS:
            row[f"car{k}_in"] = float(np.nansum(win_in[:k])) if len(win_in) else np.nan
            row[f"car{k}_ex"] = float(np.nansum(win_ex[:k])) if len(win_ex) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def summarize(E: pd.DataFrame, col_suffix: str, label: str, mask=None, out=None):
    d = E if mask is None else E[mask]
    for typ in ("ISOLATED", "SYSTEMIC"):
        dd = d[d.type == typ]
        for k in KS:
            x = dd[f"car{k}_{col_suffix}"].dropna()
            if len(x) == 0:
                continue
            rec = dict(variant=label, type=typ, k=k, n=len(x),
                       median=round(float(x.median()), 5),
                       p25=round(float(x.quantile(.25)), 5),
                       p75=round(float(x.quantile(.75)), 5),
                       net=round(float(x.median()) - COST_RT, 5))
            out.append(rec)


def show(R: pd.DataFrame, variant: str):
    d = R[R.variant == variant]
    for _, r in d.iterrows():
        print(f"  {variant:22s} {r['type']:>8s} car{r['k']:<2d}: n={r['n']:4d} "
              f"med {r['median']:+.4f} [{r['p25']:+.4f},{r['p75']:+.4f}]  net {r['net']:+.4f}")


def main():
    close, ret, member, rank, ev, iso_day, sys_day, adj_in, adj_ex, n_mem = build()
    print(f"panel {close.shape[1]} syms x {close.shape[0]} rows; "
          f"members/day mean {n_mem[n_mem > 0].mean():.1f}")

    ev_o = declust_orig(ev)
    ev_c = declust_chain(ev)
    Eo = events_table(ev_o, close, ret, rank, iso_day, sys_day, adj_in, adj_ex)
    Ec = events_table(ev_c, close, ret, rank, iso_day, sys_day, adj_in, adj_ex)
    Eo.to_csv(os.path.join(OUT, "t2_events.csv"), index=False)

    # ---------------- V0 REPLICATION GATE ----------------
    n_iso = int((Eo.type == "ISOLATED").sum())
    n_sys = int((Eo.type == "SYSTEMIC").sum())
    med10 = float(Eo[Eo.type == "ISOLATED"]["car10_in"].median())
    print("\n=== V0 REPLICATION GATE (phải khớp n=403 / ISO=79 / SYS=319 / car10 −0.0861) ===")
    print(f"  n={len(Eo)}  ISOLATED={n_iso}  SYSTEMIC={n_sys}  "
          f"OTHER={int((Eo.type=='OTHER').sum())}  ISO car10 med={med10:+.4f}  "
          f"ev_ret med={Eo.ev_ret.median():.1%}")
    okrep = (len(Eo) == 403 and n_iso == 79 and n_sys == 319 and abs(med10 + 0.0861) < 5e-4)
    print(f"  -> {'REPLICATED' if okrep else 'MISMATCH — DỪNG theo PREREG'}")
    if not okrep:
        return

    rows = []
    summarize(Eo, "in", "V0_orig", out=rows)
    summarize(Eo, "ex", "V1_loo_market", out=rows)
    summarize(Eo, "in", "V2_full10_only", mask=Eo.full10, out=rows)
    summarize(Eo, "in", "V2c_truncated", mask=~Eo.full10, out=rows)
    summarize(Ec, "in", "V3_chained_dc", out=rows)
    summarize(Eo, "ex", "V1V2_clean", mask=Eo.full10, out=rows)
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, "t2_results.csv"), index=False)

    for v in ("V0_orig", "V1_loo_market", "V2_full10_only", "V2c_truncated",
              "V3_chained_dc", "V1V2_clean"):
        print(f"\n=== {v} ===")
        show(R, v)

    # ---------------- (a) đồng nhất thức benchmark ----------------
    print("\n=== (a) BENCHMARK TỰ THAM CHIẾU — kiểm đồng nhất thức CAR_in = (1−1/n)·CAR_ex ===")
    for typ in ("ISOLATED", "SYSTEMIC"):
        for k in (3, 10):
            a = R[(R.variant == "V0_orig") & (R.type == typ) & (R.k == k)]["median"].iloc[0]
            b = R[(R.variant == "V1_loo_market") & (R.type == typ) & (R.k == k)]["median"].iloc[0]
            print(f"  {typ:8s} car{k:<2d}: incl {a:+.4f}  excl {b:+.4f}  "
                  f"ratio {a/b:.4f}  (dự đoán ≈ 1−1/50 = 0.9800)")

    # ---------------- (b) truncation ----------------
    print("\n=== (b) TRUNCATION / SURVIVORSHIP ===")
    for typ in ("ISOLATED", "SYSTEMIC"):
        d = Eo[Eo.type == typ]
        t = d[~d.full10]
        print(f"  {typ:8s}: n={len(d)}  full-10={int(d.full10.sum())}  "
              f"truncated={len(t)} ({len(t)/len(d):.1%})  "
              f"trong đó panel-end={(t.n_avail<10).sum()}, NaN-giữa-cửa-sổ={(t.n_nan>0).sum()}  "
              f"ngày NaN TB (nhóm cắt) {t.n_nan.mean() if len(t) else 0:.1f}")
        if len(t) >= 5:
            print(f"           car10 med: full-10 {d[d.full10]['car10_in'].median():+.4f} "
                  f"(n{int(d.full10.sum())})  vs truncated "
                  f"{t['car10_in'].median():+.4f} (n{len(t)})  "
                  f"Δ={d[d.full10]['car10_in'].median()-t['car10_in'].median():+.4f}")

    # ---------------- (c) de-cluster ----------------
    print("\n=== (c) DE-CLUSTER ===")
    print(f"  orig-rule  n={len(Eo)} (ISO {int((Eo.type=='ISOLATED').sum())})  "
          f"chained-rule n={len(Ec)} (ISO {int((Ec.type=='ISOLATED').sum())})  "
          f"chênh {len(Ec)-len(Eo):+d} event")

    # ---------------- half-sample của kịch bản sạch ----------------
    print("\n=== HALF-SAMPLE (V1+V2 clean, ISOLATED car10) ===")
    d = Eo[(Eo.type == "ISOLATED") & Eo.full10]
    for lo, hi in HALVES:
        x = d[(d.date >= lo) & (d.date <= hi)]["car10_ex"].dropna()
        if len(x):
            print(f"  {lo[:4]}-{hi[:4]}: n={len(x)}  med {x.median():+.4f}  "
                  f"net {x.median()-COST_RT:+.4f}")
    # mean vs median (right-tail check, bài học delisting/listing-short)
    print("\n=== RIGHT-TAIL (V1+V2 clean, ISOLATED car10) ===")
    x = d["car10_ex"].dropna()
    print(f"  n={len(x)}  median {x.median():+.4f}  mean {x.mean():+.4f}  "
          f"p90 {x.quantile(.9):+.4f}  p95 {x.quantile(.95):+.4f}  max {x.max():+.4f}  "
          f"frac>0 {(x>0).mean():.1%}")
    print("\nDONE -> t2_results.csv, t2_events.csv")


if __name__ == "__main__":
    main()
