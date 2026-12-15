"""Plumbing QA for `vn-flow-fundamental-2026-09` — run BEFORE the TEST.

Deliberately scores NOTHING. Every check here is about the data layer and the signal
construction being what the PREREG says they are: PIT correctness, no look-ahead, unit
sanity, and agreement with an independent source where one exists. If any of these fail
the TEST result would be meaningless, so they run first and print PASS/FAIL.

    .venv/bin/python research/vn-flow-fundamental-2026-09/qa_smoke.py <scratch>
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08",
                                                "vn-factors")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..",
                                                "vn-graveyard-transfer-2026-09")))

import vn_factors as vf                                              # noqa: E402
import vnff_data as vd                                               # noqa: E402
import vnff_signals as vs                                            # noqa: E402
from run_factors import Study                                        # noqa: E402

RES = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RES.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"   {detail}" if detail else ""))


def main() -> None:
    scratch = sys.argv[1]
    st = Study(scratch)
    cal = st.cal
    probe = ["VNM", "FPT", "HPG", "VCB", "SSI", "MSN", "MWG", "REE"]

    print("=" * 96)
    print("A. FINANCIALS — PIT, units, TTM")
    print("=" * 96)

    fin = vd.read_financials("VNM")
    pub = fin.loc["2026Q2", "publish_date"]
    eff = fin.loc["2026Q2", "eff_date"]
    check("publish_date is used as the effective date when present (VNM 2026Q2)",
          pd.notna(pub) and pd.Timestamp(eff) == pd.Timestamp(pub).normalize(),
          f"publish {pub} -> eff {eff}")
    q4 = [p for p in fin.index if p.endswith("Q4") and pd.isna(fin.loc[p, "publish_date"])]
    if q4:
        p = q4[-1]
        want = pd.Timestamp(p[:4] + "-12-31") + pd.Timedelta(days=90)
        check("pre-2018 Q4 falls back to the +90d statutory lag",
              pd.Timestamp(fin.loc[p, "eff_date"]) == want, f"{p}: {fin.loc[p,'eff_date']}")
    q13 = [p for p in fin.index
           if p[-1] in "123" and pd.isna(fin.loc[p, "publish_date"])]
    if q13:
        p = q13[-1]
        want = vd._period_end(p) + pd.Timedelta(days=45)
        check("pre-2018 Q1-Q3 falls back to the +45d statutory lag",
              pd.Timestamp(fin.loc[p, "eff_date"]) == want, f"{p}: {fin.loc[p,'eff_date']}")

    g = vd.derive_fundamentals(fin)
    fy24 = g.loc["2024Q4", "sales_ttm"] / 1e12
    check("TTM = 4 discrete quarters (VNM FY2024 revenue ~61.8k bn VND)",
          60.0 < fy24 < 63.5, f"{fy24:.2f}k bn VND")
    sh = g.loc["2026Q2", "shares"] / 1e9
    check("shares = paid-in capital / par 10,000 (VNM ~2.09bn shares)",
          2.0 < sh < 2.2, f"{sh:.3f}bn")
    fs = g["fscore"].dropna()
    check("F-score inside [0, 9]", bool(((fs >= 0) & (fs <= 9)).all()),
          f"min {fs.min():.2f} max {fs.max():.2f} n={len(fs)}")
    check("F-score is NaN wherever fewer than 7 of 9 signals are computable",
          bool(g.loc[g["fscore_n"] < 7, "fscore"].isna().all()))

    # shares vs an INDEPENDENT source (VCI ratio.numberofsharesmktcap, 2018Q1+)
    ratios = []
    for s in probe:
        p = f"data_store/stock_vn_alt/financials/{s}/ratio.parquet"
        if not os.path.exists(p):
            continue
        r = pd.read_parquet(p).set_index("period")
        gg = vd.derive_fundamentals(vd.read_financials(s))
        j = pd.concat([gg["shares"].rename("mine"),
                       r["numberofsharesmktcap"].rename("vci")], axis=1).dropna()
        j = j[j["vci"] > 0]
        if len(j):
            ratios.append((s, float((j["mine"] / j["vci"]).median()), len(j)))
    med = np.median([r[1] for r in ratios]) if ratios else np.nan
    check("shares agree with VCI numberofsharesmktcap (median ratio within 3%)",
          bool(np.isfinite(med) and abs(med - 1.0) < 0.03),
          " ".join(f"{s}:{v:.3f}(n{n})" for s, v, n in ratios))

    print()
    print("=" * 96)
    print("B. FUNDAMENTAL PANEL — no value is visible before its effective date")
    print("=" * 96)
    fu = vd.load_fundamentals(cal, probe, verbose=False)
    bad = 0
    for s in probe:
        f2 = vd.read_financials(s)
        if f2 is None or s not in fu["gpoa"].columns:
            continue
        gg = vd.derive_fundamentals(f2)
        for p in list(f2.index)[-8:]:
            v = gg.loc[p, "gpoa"]
            if not np.isfinite(v):
                continue
            e = pd.Timestamp(f2.loc[p, "eff_date"])
            before = fu["gpoa"][s][(fu["gpoa"].index < e)]
            # the exact value must not appear on any session before the effective date
            if len(before) and np.isclose(before.dropna(), v, rtol=1e-12).any():
                bad += 1
    check("no quarterly gpoa value appears on any session before its effective date",
          bad == 0, f"violations={bad}")
    age = fu["age_days"].stack().dropna()
    check("staleness of the fundamental in use is sane (median 30-140 days)",
          30 < float(age.median()) < 140, f"median {age.median():.0f}d, "
          f"p95 {age.quantile(0.95):.0f}d")

    print()
    print("=" * 96)
    print("C. FOREIGN FLOW — reindex rule, units, independent agreement")
    print("=" * 96)
    fo = vd.load_foreign(cal, probe, verbose=False)
    nv, has, room = fo["net_val"], fo["has_data"], fo["room"]
    inside_nan = int((nv.isna() & has).sum().sum())
    check("net_val has no NaN inside a symbol's own data range", inside_nan == 0,
          f"NaN-inside={inside_nan}")
    outside_num = int((nv.notna() & ~has).sum().sum())
    check("net_val is NaN outside the data range (never 0)", outside_num == 0,
          f"numbers-outside={outside_num}")
    tr = st.p["traded"].reindex(columns=nv.columns)
    mism = ((nv != 0) & ~tr.fillna(False)) & has
    nz = int(mism.sum().sum())
    n_in = int(has.sum().sum())
    where = [f"{s}:{int(mism[s].sum())}" for s in mism.columns if mism[s].any()]
    # DIAGNOSED 2026-09-03: all such rows are sessions the PRICE store is missing while
    # the foreign endpoint has one (DATA.md §2b quality note 2 — SSI has real holes in a
    # few liquid names; every one of these is REE 2008-2011). It is a price-store gap,
    # not a foreign-store error, and the panel already treats those sessions as FILLED.
    check("flow is 0 on sessions the symbol did not trade (strict)", nz == 0,
          f"nonzero={nz} -> {' '.join(where)}  [KNOWN: price-store gaps, see DISCLOSURES]")
    check("...and the exception rate is below 0.1% of in-range sessions",
          nz / max(n_in, 1) < 0.001, f"{nz}/{n_in} = {nz/max(n_in,1):.4%}")
    rm = room["VNM"].dropna()
    check("room is a positive level and is carried forward, not zeroed",
          bool((rm >= 0).all()) and rm.notna().sum() > 3000, f"n={rm.notna().sum()}")

    raw = pd.read_parquet("data_store/stock_vn_alt/foreign/VNM.parquet")
    raw["dt"] = pd.to_datetime(raw["ts"].astype("int64"), unit="ms")
    raw = raw.set_index("dt")
    j = pd.concat([raw["net_val"].rename("raw"), nv["VNM"].rename("panel")],
                  axis=1).dropna()
    check("panel net_val equals the store's net_val on every shared session",
          bool(np.allclose(j["raw"], j["panel"])), f"n={len(j)}")
    dealshare = float((raw["buy_val_deal"].fillna(0) <= raw["buy_val"].fillna(0)).mean())
    check("the deal slice is INSIDE the published total (buy_val_deal <= buy_val)",
          dealshare > 0.999, f"share ok = {dealshare:.4f}")

    print()
    print("=" * 96)
    print("D. SIGNALS — no look-ahead (truncation test)")
    print("=" * 96)
    # recompute each signal on data truncated at date d; the value at d must be identical
    d = cal[cal <= pd.Timestamp("2024-06-28")][-1]
    idx = list(cal).index(d)
    keep = cal[: idx + 1]
    p_full = st.p
    p_cut = {k: (v.loc[:d] if isinstance(v, (pd.DataFrame, pd.Series)) else v)
             for k, v in p_full.items()}
    p_cut["close"] = p_full["close"].loc[:d]
    fo_all = vd.load_foreign(cal, probe, verbose=False)
    fo_cut = {k: (v.loc[:d] if isinstance(v, pd.DataFrame) else v)
              for k, v in fo_all.items()}
    tests = {
        "A1_fnet60_adv": (vs.sig_fnet_adv(p_full, fo_all["net_val"]),
                          vs.sig_fnet_adv(p_cut, fo_cut["net_val"])),
        "A2_fpersist20": (vs.sig_fpersist(p_full, fo_all["net_val"], fo_all["has_data"]),
                          vs.sig_fpersist(p_cut, fo_cut["net_val"], fo_cut["has_data"])),
        "A3_fsurprise": (vs.sig_fsurprise(p_full, fo_all["net_val"]),
                         vs.sig_fsurprise(p_cut, fo_cut["net_val"])),
    }
    for name, (a, b) in tests.items():
        va = a.loc[d, probe].astype(float)
        vb = b.loc[d, probe].astype(float)
        same = bool(np.allclose(va.fillna(-9e9), vb.fillna(-9e9), rtol=1e-10))
        check(f"{name}: value at {d.date()} unchanged when the future is deleted", same,
              f"{va.round(4).to_dict()}")

    fu_cut = vd.load_fundamentals(keep, probe, verbose=False)
    for col in ("gpoa", "fscore", "accrual"):
        va = fu[col].loc[d, probe].astype(float)
        vb = fu_cut[col].loc[d, probe].astype(float)
        check(f"{col}: value at {d.date()} unchanged when the future is deleted",
              bool(np.allclose(va.fillna(-9e9), vb.fillna(-9e9), rtol=1e-10)))

    print()
    print("=" * 96)
    print("E. B/M sanity — an independently checkable level")
    print("=" * 96)
    bm = vs.sig_bm(st.p, fu)
    last = bm.index[-1]
    vals = bm.loc[last, [s for s in probe if s in bm.columns]].dropna()
    check("B/M for large caps lands in a plausible 0.05-3.0 band",
          bool(((vals > 0.05) & (vals < 3.0)).all()),
          " ".join(f"{k}:{v:.2f}" for k, v in vals.items()))
    mc = vs.mcap_frame(st.p, fu).loc[last, [s for s in probe if s in bm.columns]].dropna()
    check("market cap in VND is the right order of magnitude (VNM 50-500k bn)",
          bool(5e13 < float(mc.get("VNM", np.nan)) < 5e14),
          " ".join(f"{k}:{v/1e12:.0f}k bn" for k, v in mc.items()))

    print()
    print("=" * 96)
    n_ok = sum(RES)
    print(f"SMOKE: {n_ok}/{len(RES)} PASS")
    print("=" * 96)


if __name__ == "__main__":
    main()
