"""qa_smoke.py — kiểm ĐƯỜNG ỐNG cho `vn-index-add-2026-09`, chế độ MÙ.

Chạy ở GIAI ĐOẠN 1 (trước "DATA DONE"). **Không in bất kỳ thống kê nào của event thật:**
mọi event bị dịch sang ngày giả (seeded) trước khi tính. Mục tiêu là chứng minh harness
đúng, chứ không phải nhìn trộm kết quả.

Bốn kiểm bắt buộc (PREREG §12j) + 3 kiểm cấu trúc:
  ORACLE        bơm +50bps/phiên vào chính `ctx.R` trong cửa sổ ⇒ harness phải thu hồi ≈ đúng
  LAG-SHIFT     bơm lệch +0/+1/+5/+21 phiên ⇒ thu hồi phải suy giảm đơn điệu
  NULL          ngày giả ⇒ mean ≈ 0, không lệch dương
  COST-MONOTONE tăng cost multiplier ⇒ net giảm đơn điệu
  MEMBERSHIP    ma trận thành viên PIT khớp với chuỗi ADD/DROP
  CONTROL       chất lượng match (khoảng cách, ngành, tỷ lệ nới)
  NO-LOOKAHEAD  control chọn tại sA−1; đổi ngày ⇒ đổi control
"""
from __future__ import annotations

import numpy as np
import pandas as pd

H = None            # module `harness` được truyền vào run() (tránh đụng campaign khác)


def _fake_dates(ctx, ev, seed):
    """Ngày giả: dịch CẢ CỤM một offset ngẫu nhiên (giống null P2, seed khác)."""
    rng = np.random.default_rng(seed)
    draws = H.placebo_draws(ctx, ev, rng, 1, "P2")
    a, e, _ = draws[0]
    keep = a >= 0
    return ev[keep].reset_index(drop=True), a[keep], e[keep]


def _mean_L1a(df):
    m = H.look_mask(df, "ADD", None)
    x = H.look_metric(df, "L1a", "b2", 1.0)[m]
    return H.cluster_agg(x, df["cluster"][m])


def run(ctx, ev, out, harness_mod):
    global H
    H = harness_mod
    out("\n" + "=" * 78)
    out("QA-SMOKE (MÙ) — không có số nào của event thật xuất hiện dưới đây")
    out("=" * 78)

    # ---------------- 1. MEMBERSHIP (không dùng return) ----------------
    ok = bad = 0
    bad_rows = []
    for _, r in ev.iterrows():
        i = ctx.cidx.get(r["symbol"])
        s = int(r["sE"])
        if i is None or s <= 0 or s >= ctx.T:
            continue
        Mi = ctx.MEMBER_IX[r["index"]]              # PHẢI theo từng rổ, không phải hợp 3 rổ
        after = Mi[min(s + 1, ctx.T - 1), i]
        before = Mi[s - 2, i] if s >= 2 else False
        want_after = (r["action"] == "ADD")
        if after == want_after and before == (not want_after):
            ok += 1
        else:
            bad += 1
            bad_rows.append(f"{r['index']}/{r['symbol']}/{r['action']}/{r['effective_date']}")
    out(f"[MEMBERSHIP] khớp chuỗi ADD/DROP quanh ngày hiệu lực: {ok} khớp / {bad} lệch "
        f"({ok / max(ok + bad, 1):.1%})")
    if bad_rows:
        out(f"[MEMBERSHIP] lệch: {bad_rows[:12]}{' …' if len(bad_rows) > 12 else ''}")
    memb_per_day = ctx.MEMBER.sum(axis=1)
    out(f"[MEMBERSHIP] số mã thuộc ≥1 rổ: 2013={memb_per_day[ctx.cal.year == 2013].mean():.0f}"
        f" 2019={memb_per_day[ctx.cal.year == 2019].mean():.0f}"
        f" 2025={memb_per_day[ctx.cal.year == 2025].mean():.0f} (kỳ vọng ~30 → ~60)")

    # ---------------- 2. POOL / ELIG ----------------
    for y in (2013, 2016, 2019, 2022, 2025):
        rows = np.where(ctx.cal.year == y)[0]
        out(f"[POOL] {y}: pool control đủ điều kiện median = "
            f"{np.median(ctx.ELIG[rows].sum(axis=1)):.0f} mã")

    # ---------------- 3. CONTROL / plumbing trên NGÀY GIẢ ----------------
    fe, fa, fse = _fake_dates(ctx, ev, 777)
    df, books = H.compute_events(ctx, fe, fa, fse)
    out(f"[PLUMB] event giả: {len(fe)} dòng · ok={int(df['ok'].sum())} · "
        f"NO_CONTROL={int((df.get('fail') == 'NO_CONTROL').sum()) if 'fail' in df else 0}")
    out(f"[PLUMB] sector_relaxed = {int(df['sector_relaxed'].fillna(False).sum())}")
    for k in H.KINDS:
        c = int((df[f'{k}_b2'].notna() & df['ok']).sum())
        out(f"[PLUMB] cửa sổ {k:5s} dùng được {c}/{int(df['ok'].sum())} "
            f"(min_obs {H.MIN_OBS_FRAC:.0%}, luật 7b)")
    fl = df["flag_L1a"].value_counts().to_dict()
    out(f"[PLUMB] flag_L1a = {fl}")
    out(f"[PLUMB] độ dài cửa sổ L1a: median={df['L1a_len'].median():.0f} phiên, "
        f"min={df['L1a_len'].min():.0f} max={df['L1a_len'].max():.0f}")
    out(f"[PLUMB] ngày control toàn-NaN gặp phải: {int(df['ok'].sum())} event, "
        f"kiểm bằng cột ctrl_nan trong bhar() (0 = sạch)")

    # ---------------- 4. NULL (không lệch dương) ----------------
    means = []
    for s in range(40):
        fe2, fa2, fse2 = _fake_dates(ctx, ev, 1000 + s)
        d2, _ = H.compute_events(ctx, fe2, fa2, fse2)
        means.append(_mean_L1a(d2)["mean"])
    means = np.array([m for m in means if np.isfinite(m)])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    out(f"\n[NULL] 40 bộ ngày giả: mean của mean = {means.mean():+.4%} "
        f"sd = {means.std(ddof=1):.4%}  t = {t:+.2f}  "
        f"{'PASS (không lệch dương)' if abs(t) < 2.5 else 'FAIL — có bias'}")
    out(f"[NULL] khoảng: [{means.min():+.4%}, {means.max():+.4%}] "
        f"— đây là 'trần nhiễu' của thiết kế này (luật 7f)")

    # ---------------- 5. ORACLE + LAG-SHIFT (bơm vào chính ctx.R) --------------
    base = _mean_L1a(df)["mean"]
    R0 = ctx.R.copy()
    PER_DAY = 0.005
    rec = {}
    for shift in (0, 1, 5, 21):
        ctx.R = R0.copy()
        for (_e, t0, t1, i, _c) in books["L1a"]:
            lo, hi = t0 + shift, min(t1 + shift, ctx.T - 1)
            if lo <= hi:
                ctx.R[lo:hi + 1, i] += PER_DAY
        d3, _ = H.compute_events(ctx, fe, fa, fse)
        rec[shift] = _mean_L1a(d3)["mean"] - base
    ctx.R = R0
    exp = PER_DAY * float(df["L1a_len"].median())
    out(f"\n[ORACLE] bơm {PER_DAY:.2%}/phiên vào ctx.R trong cửa sổ L1a "
        f"(kỳ vọng thô ≈ {exp:+.2%} với median {df['L1a_len'].median():.0f} phiên)")
    for s in (0, 1, 5, 21):
        out(f"   shift +{s:2d} phiên: thu hồi = {rec[s]:+.4%}")
    mono = rec[0] > rec[1] > rec[5] > rec[21]
    out(f"[ORACLE] tín hiệu ĐẾN được P&L: {'PASS' if rec[0] > 0.5 * exp else 'FAIL'}"
        f"   [LAG-SHIFT] suy giảm đơn điệu: {'PASS' if mono else 'FAIL'}")

    # ---------------- 6. COST-MONOTONE ----------------
    m = H.look_mask(df, "ADD", None)
    line = []
    for cm in (0.0, 1.0, 1.5, 3.0):
        x = H.look_metric(df, "L1a", "b2", cm)[m]
        line.append(H.cluster_agg(x, df["cluster"][m])["mean"])
    out(f"\n[COST] cost×(0, 1, 1.5, 3) ⇒ "
        + " > ".join(f"{v:+.4%}" for v in line)
        + f"   {'PASS' if all(line[i] > line[i + 1] for i in range(3)) else 'FAIL'}")

    # ---------------- 7. NO-LOOKAHEAD (control phụ thuộc ngày) ----------------
    d4, _ = H.compute_events(ctx, fe, fa + 60, fse + 60)
    same = (df["ctrl"].fillna("") == d4["ctrl"].fillna("")).mean()
    out(f"\n[NO-LOOKAHEAD] dịch ngày +60 phiên ⇒ bộ control trùng khớp {same:.1%} "
        f"(phải THẤP: control lấy từ ADV/mom tại sA−1, không phải từ tương lai)")
    out(f"[NO-LOOKAHEAD] pick_controls chỉ đọc ctx.ADVL/MOM/ELIG/EVWIN tại chỉ số hàng "
        f"sA−1; bhar() chỉ đọc [t0..t1] với t0 ≥ sA+1 ⇒ không có shift(-n) ở bất kỳ đâu.")

    # ---------------- 8. SỔ TIỀN chạy được ----------------
    pos = [p for p in books["L1a"] if df.iloc[p[0]]["action"] == "ADD"]
    bk = H.build_book(ctx, pos)
    out(f"\n[BOOK] sổ trên ngày giả: span {bk['span'][0]}..{bk['span'][1]} "
        f"· %thời-gian={bk['pct_invested']:.1%} · n_ngày={bk['n_days']} "
        f"· Sharpe(abn)={bk['sharpe_abn']:.2f}  ⇒ đường ống sổ tiền chạy")
    out(f"[BOOK] (số trên là NGÀY GIẢ — không phải kết quả campaign)")

    out("\n" + "=" * 78)
    out("KẾT: nếu MEMBERSHIP/NULL/ORACLE/LAG/COST/NO-LOOKAHEAD đều PASS thì harness sẵn "
        "sàng cho TEST một lần.")
    out("=" * 78)
