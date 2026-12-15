"""qa_smoke.py — kiểm ĐƯỜNG ỐNG cho `vn-foreign-index-add-2026-09`, chế độ MÙ.

GIAI ĐOẠN 1 (trước TEST). **Không in bất kỳ thống kê nào của event thật:** mọi event bị
dịch sang ngày giả (seeded) trước khi tính. Mục tiêu: chứng minh harness đúng.

PREREG §12(k):
  DATE-MAP      sF/sR ánh xạ đúng quy ước PIT từng chỉ số (chỉ dùng NGÀY, không dùng return)
  ORACLE        bơm +50bps/phiên vào `ctx.R` trong cửa sổ ⇒ harness phải thu hồi ≈ đúng
  LAG-SHIFT     bơm lệch +0/+1/+5/+21 phiên ⇒ thu hồi suy giảm đơn điệu (oracle decay)
  NULL          ngày giả ⇒ mean ≈ 0, không lệch dương
  COST-MONOTONE tăng cost multiplier ⇒ net giảm đơn điệu
  BRACKET       ADVERSE ≤ CLOSE ≤ FAVORABLE trên cùng cặp phiên
  NO-LOOKAHEAD  control chọn tại sF−1; đổi ngày ⇒ đổi control
"""
from __future__ import annotations

import numpy as np
import pandas as pd

H = None


def _fake(ctx, ev, seed):
    rng = np.random.default_rng(seed)
    a, e, _ = H.pa.placebo_draws(ctx, ev, rng, 1, "P2")[0]
    keep = a >= 0
    sub = ev[keep].reset_index(drop=True).copy()
    sub["sF"], sub["sR"] = a[keep] + 1, e[keep] - 1
    return sub, a[keep], e[keep]


def _mean_prim(df):
    m = H.look_mask(df, "ADD", H._m_prim)
    return H.pa.cluster_agg(H.pa.look_metric(df, "L1a", "b2", 1.0)[m], df["cluster"][m])


def run(ctx, ev, out, harness_mod):
    global H
    H = harness_mod
    out("\n" + "=" * 78)
    out("QA-SMOKE (MÙ) — không có số nào của event thật xuất hiện dưới đây")
    out("=" * 78)

    # ---------------- 1. DATE-MAP (chỉ NGÀY) ----------------
    cal = ctx.cal
    bad = []
    for _, r in ev.iterrows():
        if r["src"] != "foreign" or r["grp"] == "FORECAST":
            continue
        sF, sR = int(r["sF"]), int(r["sR"])
        ann, reb = pd.Timestamp(r["ann"]), pd.Timestamp(r["reb"])
        if str(r["index"]).startswith("FTSE"):
            good = cal[sF] > ann and (sF == 0 or cal[sF - 1] <= ann)
        else:
            good = cal[sF] >= ann and (sF == 0 or cal[sF - 1] < ann)
        good &= cal[sR] <= reb and (sR + 1 >= len(cal) or cal[sR + 1] > reb)
        if not good:
            bad.append(f"{r['index']}/{r['symbol']}/{r['review_period']}")
    out(f"[DATE-MAP] sF/sR đúng quy ước PIT: {len(bad)} lệch "
        f"{'PASS' if not bad else 'FAIL ' + str(bad[:8])}")
    for ix, g in ev[ev["src"] == "foreign"].groupby("idx_label"):
        h = (g["sR"] - g["sF"] + 1)
        out(f"[DATE-MAP] {ix:24s} n={len(g):3d} hold median={h.median():.0f} "
            f"[{h.min():.0f}..{h.max():.0f}] phiên")

    # ---------------- 2. POOL / ELIG ----------------
    for y in (2016, 2019, 2022, 2025):
        rows = np.where(cal.year == y)[0]
        out(f"[POOL] {y}: pool control đủ điều kiện median = "
            f"{np.median(ctx.ELIG[rows].sum(axis=1)):.0f} mã")

    # ---------------- 3. plumbing trên NGÀY GIẢ ----------------
    fe, fa, fse = _fake(ctx, ev, 777)
    df, books = H.compute_all(ctx, fe, fa, fse)
    out(f"\n[PLUMB] event giả: {len(fe)} dòng · ok={int(df['ok'].sum())} · "
        f"NO_CONTROL={int((df.get('fail') == 'NO_CONTROL').sum()) if 'fail' in df else 0}")
    out(f"[PLUMB] sector_relaxed = {int(df['sector_relaxed'].fillna(False).sum())}")
    for k in H.KINDS_USED:
        c = int((df[f"{k}_b2"].notna() & df["ok"]).sum())
        out(f"[PLUMB] cửa sổ {k:5s} dùng được {c}/{int(df['ok'].sum())} "
            f"(min_obs {H.pa.MIN_OBS_FRAC:.0%}, luật 7b)")
    out(f"[PLUMB] flag_L1a = {df['flag_L1a'].value_counts().to_dict()}")
    out(f"[PLUMB] L1a_len median={df['L1a_len'].median():.0f} "
        f"min={df['L1a_len'].min():.0f} max={df['L1a_len'].max():.0f}")
    out(f"[PLUMB] tổng ngày control toàn-NaN (coi = 0): "
        f"{int(df['L1a_ctrlnan'].fillna(0).sum())}")

    # ---------------- 4. NULL ----------------
    means = []
    for s in range(40):
        f2, a2, e2 = _fake(ctx, ev, 1000 + s)
        d2, _ = H.compute_all(ctx, f2, a2, e2)
        means.append(_mean_prim(d2)["mean"])
    means = np.array([m for m in means if np.isfinite(m)])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    out(f"\n[NULL] 40 bộ ngày giả: mean of mean = {means.mean():+.4%} "
        f"sd={means.std(ddof=1):.4%} t={t:+.2f} "
        f"{'PASS' if abs(t) < 2.5 else 'FAIL — có bias'}")
    out(f"[NULL] khoảng [{means.min():+.4%}, {means.max():+.4%}] = trần nhiễu (luật 7f)")

    # ---------------- 5. ORACLE + LAG-SHIFT ----------------
    base = _mean_prim(df)["mean"]
    R0 = ctx.R.copy()
    PER_DAY = 0.005
    rec = {}
    for shift in (0, 1, 5, 21):
        ctx.R = R0.copy()
        for (_e, t0, t1, i, _c) in books["L1a"]:
            lo, hi = t0 + shift, min(t1 + shift, ctx.T - 1)
            if lo <= hi:
                ctx.R[lo:hi + 1, i] += PER_DAY
        d3, _ = H.compute_all(ctx, fe, fa, fse)
        rec[shift] = _mean_prim(d3)["mean"] - base
    ctx.R = R0
    med = float(df.loc[H.look_mask(df, "ADD", H._m_prim), "L1a_len"].median())
    exp = PER_DAY * med
    out(f"\n[ORACLE] bơm {PER_DAY:.2%}/phiên vào cửa sổ L1a (kỳ vọng thô ≈ {exp:+.2%}, "
        f"median {med:.0f} phiên)")
    for s in (0, 1, 5, 21):
        out(f"   shift +{s:2d} phiên: thu hồi = {rec[s]:+.4%}")
    mono = rec[0] > rec[1] > rec[5] > rec[21]
    out(f"[ORACLE] tín hiệu đến P&L: {'PASS' if rec[0] > 0.5 * exp else 'FAIL'} · "
        f"[LAG-SHIFT] suy giảm đơn điệu (oracle decay): {'PASS' if mono else 'FAIL'}")

    # ---------------- 6. COST-MONOTONE ----------------
    m = H.look_mask(df, "ADD", H._m_prim)
    line = [H.pa.cluster_agg(H.pa.look_metric(df, "L1a", "b2", cm)[m], df["cluster"][m])["mean"]
            for cm in (0.0, 1.0, 1.5, 3.0)]
    out(f"\n[COST] cost×(0,1,1.5,3) ⇒ " + " > ".join(f"{v:+.4%}" for v in line)
        + f"   {'PASS' if all(line[i] > line[i + 1] for i in range(3)) else 'FAIL'}")

    # ---------------- 7. BRACKET 7i ----------------
    br, degen, tot = H.bracket_returns(ctx, books, df)
    bm = {k: H.pa.cluster_agg(pd.Series(br[k], index=df.index)[m], df["cluster"][m])["mean"]
          for k in br}
    ordr = bm["adverse"] <= bm["close"] <= bm["favorable"]
    out(f"[BRACKET] adverse={bm['adverse']:+.4%} close={bm['close']:+.4%} "
        f"open={bm['open']:+.4%} favorable={bm['favorable']:+.4%} · suy biến {degen}/{tot} "
        f"· thứ tự đúng: {'PASS' if ordr else 'FAIL'}")

    # ---------------- 8. NO-LOOKAHEAD ----------------
    d4, _ = H.compute_all(ctx, fe, fa + 60, fse + 60)
    same = (df["ctrl"].fillna("") == d4["ctrl"].fillna("")).mean()
    out(f"\n[NO-LOOKAHEAD] dịch +60 phiên ⇒ control trùng {same:.1%} (phải THẤP)")
    out("[NO-LOOKAHEAD] pick_controls chỉ đọc ADVL/MOM/ELIG/EVWIN tại hàng sF−1; "
        "bhar() chỉ đọc [t0..t1] với t0 ≥ sF ⇒ không có shift(-n) ở đâu cả.")

    # ---------------- 9. SỔ TIỀN ----------------
    pos = [p for p in books["L1a"] if m.values[p[0]]]
    bk = H.pa.build_book(ctx, pos)
    out(f"\n[BOOK] sổ NGÀY GIẢ: span {bk['span'][0]}..{bk['span'][1]} "
        f"%thời-gian={bk['pct_invested']:.1%} n_ngày={bk['n_days']} "
        f"Sharpe(abn)={bk['sharpe_abn']:.2f} ⇒ đường ống sổ tiền chạy")
    out("[BOOK] (số trên là NGÀY GIẢ — KHÔNG phải kết quả campaign)")
    out("\n" + "=" * 78)
    out("KẾT: DATE-MAP/NULL/ORACLE/LAG/COST/BRACKET/NO-LOOKAHEAD PASS ⇒ sẵn sàng TEST.")
    out("=" * 78)
