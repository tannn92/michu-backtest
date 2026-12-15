"""forensics.py — chẩn đoán HẬU-TEST cho `vn-foreign-index-add-2026-09`.

KHÔNG thêm look, KHÔNG đổi verdict (tiền lệ `monthend-overlay-2026-09` /
`vn-index-add-2026-09`). Chỉ mô tả những gì look đã đóng băng đã đo:
  1. bản đồ chuỗi sự kiện (W_pre → W_ann → L1a → W_eff → W_post) theo nhóm
  2. hồ sơ AR theo PHIÊN quanh sF và quanh sR (event-time)
  3. hồ sơ volratio quanh sR
  4. tái tạo look L1a của campaign CHA trên đúng pipeline này (chỉ sự kiện NỘI)
  5. phân rã open/close của phiên vào lệnh sF
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("fx_harness", os.path.join(HERE, "harness.py"))
H = importlib.util.module_from_spec(spec)
sys.modules["fx_harness"] = H
spec.loader.exec_module(H)
pa = H.pa

SC = sys.argv[1] if len(sys.argv) > 1 else "/tmp"
lines = []


def out(s=""):
    print(s, flush=True)
    lines.append(str(s))


ctx, ev = H.build_ctx(SC, out)
sA, sE = ev["sA"].values.astype(int), ev["sE"].values.astype(int)
real, books = H.compute_all(ctx, ev, sA, sE)
real["symbol"] = ev["symbol"].values

GROUPS = [
    ("PRIM ADD (FTSE∪MV)", real["ok"] & (real["grp"] == "PRIM") & (real["action"] == "ADD")),
    ("ALLSHARE-only ADD (KHÔNG ETF)", real["ok"] & (real["grp"] == "ALLSHARE")
     & (real["action"] == "ADD") & real["allshare_only"].astype(bool)),
    ("MSCI_FRONTIER ADD", real["ok"] & (real["grp"] == "MSCI") & (real["action"] == "ADD")),
    ("DOMESTIC ADD (cha)", real["ok"] & (real["grp"] == "DOMESTIC") & (real["action"] == "ADD")),
    ("PRIM DROP", real["ok"] & (real["grp"] == "PRIM") & (real["action"] == "DROP")),
]

out("\n" + "=" * 92)
out("1. BẢN ĐỒ CHUỖI SỰ KIỆN (BHAR GROSS vs control matched, trung bình cấp cụm)")
out("=" * 92)
out(f"{'nhóm':32s} {'n':>4s} " + " ".join(f"{k:>9s}" for k in
    ("W_pre", "W_ann", "L1a", "W_eff", "W_post")))
for lab, m in GROUPS:
    cells = []
    for k in ("pre", "ann", "L1a", "eff", "post"):
        a = pa.cluster_agg(real[f"{k}_b2"][m], real["cluster"][m])
        cells.append(f"{a['mean']:+8.2%}")
    out(f"{lab:32s} {int(m.sum()):4d} " + " ".join(f"{c:>9s}" for c in cells))
out("(GROSS — chưa trừ phí 40bps; L1a ròng phí = giá trị trên − 0,40%)")

out("\n% dương và median (L1a gross):")
for lab, m in GROUPS:
    a = pa.cluster_agg(real["L1a_b2"][m], real["cluster"][m])
    out(f"  {lab:32s} mean={a['mean']:+.2%} median={a['median']:+.2%} "
        f"%dương={a['pos_frac']:.1%} cụm={a['n_cl']}")

# ---------------- 2. hồ sơ AR theo phiên ----------------
out("\n" + "=" * 92)
out("2. HỒ SƠ AR THEO PHIÊN (event-time, abnormal vs control matched, trung bình cấp cụm)")
out("=" * 92)


def ar_profile(mask, anchor_col, lo, hi):
    rows = []
    for e in np.where(mask.values)[0]:
        r = real.iloc[e]
        i = ctx.cidx.get(r["symbol"])
        if i is None:
            continue
        ctrl = [ctx.cidx[s] for s in str(r["ctrl"]).split("|") if s in ctx.cidx]
        if len(ctrl) < 1:
            continue
        a = int(r[anchor_col])
        vals = {}
        for k in range(lo, hi + 1):
            t = a + k
            if 0 <= t < ctx.T:
                ri = ctx.R[t, i]
                rc = np.nanmean(ctx.R[t, ctrl])
                if np.isfinite(ri) and np.isfinite(rc):
                    vals[k] = ri - rc
        vals["cluster"] = r["cluster"]
        rows.append(vals)
    if not rows:
        return None
    d = pd.DataFrame(rows)
    g = d.groupby("cluster").mean(numeric_only=True)
    return g.mean()


for lab, m, anchor, lo, hi in (
        ("PRIM ADD quanh sF (0 = phiên tradable đầu)", GROUPS[0][1], "sF", -3, 6),
        ("PRIM ADD quanh sR (0 = phiên cơ cấu)", GROUPS[0][1], "sR", -5, 6),
        ("ALLSHARE-only ADD quanh sF", GROUPS[1][1], "sF", -3, 6),
        ("PRIM DROP quanh sR", GROUPS[4][1], "sR", -5, 6)):
    p = ar_profile(m, anchor, lo, hi)
    if p is None:
        continue
    out(f"\n{lab}")
    out("  " + " ".join(f"{k:>7s}" for k in [f"{int(c):+d}" for c in p.index]))
    out("  " + " ".join(f"{v:+6.2%}" for v in p.values))
    out(f"  cộng dồn [0..+3] = {p.reindex([0,1,2,3]).sum():+.2%}")

# ---------------- 3. volratio quanh sR ----------------
out("\n" + "=" * 92)
out("3. HỒ SƠ KHỐI LƯỢNG quanh phiên cơ cấu sR (volume / median[s−65, s−6])")
out("=" * 92)
for lab, m in GROUPS[:4]:
    prof = []
    for k in range(-3, 4):
        vals = []
        for e in np.where(m.values)[0]:
            r = real.iloc[e]
            i = ctx.cidx.get(r["symbol"])
            if i is None:
                continue
            v = pa.volratio(ctx, i, int(r["sR"]) + k)
            if np.isfinite(v):
                vals.append(v)
        prof.append(np.median(vals) if vals else np.nan)
    out(f"  {lab:32s} " + " ".join(f"{k:+d}:{v:5.2f}" for k, v in zip(range(-3, 4), prof)))

# ---------------- 4. tái tạo look của CHA ----------------
out("\n" + "=" * 92)
out("4. TÁI TẠO LOOK L1a CỦA CAMPAIGN CHA (chỉ sự kiện NỘI, trên pipeline này)")
out("=" * 92)
md = GROUPS[3][1]
for ccol in ("cluster", "cluster_pool"):
    a = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[md], real[ccol][md])
    out(f"  cụm={ccol:13s} n={a['n']:3d} cụm={a['n_cl']:3d} mean_ròng={a['mean']:+.2%} "
        f"median={a['median']:+.2%} %dương={a['pos_frac']:.1%}")
out("  (cha công bố: +2,21%/lệnh, n=91/42 cụm — khác biệt = pool control không loại "
    "thành viên rổ nội (§17-1) + panel cắt ≥2009 + cụm khác)")
for ix in ("VN30", "VNDIAMOND", "VNFINLEAD"):
    mm = md & (real["idx"] == ix)
    a = pa.cluster_agg(pa.look_metric(real, "L1a", "b2", 1.0)[mm], real["cluster"][mm])
    out(f"    {ix:10s} n={a['n']:3d} mean={a['mean']:+.2%}")

# ---------------- 5. phân rã phiên vào lệnh ----------------
out("\n" + "=" * 92)
out("5. PHÂN RÃ PHIÊN VÀO LỆNH sF (cú nhảy công bố có bắt được không?)")
out("=" * 92)
m = GROUPS[0][1]
rows = []
for e in np.where(m.values)[0]:
    r = real.iloc[e]
    i = ctx.cidx.get(r["symbol"])
    if i is None:
        continue
    s = int(r["sF"])
    if s < 1 or s >= ctx.T:
        continue
    c0, o0, c1 = ctx.CLOSE[s - 1, i], ctx.OPEN[s, i], ctx.CLOSE[s, i]
    ctrl = [ctx.cidx[x] for x in str(r["ctrl"]).split("|") if x in ctx.cidx]
    rc = np.nanmean(ctx.R[s, ctrl])
    if not all(np.isfinite(v) and v > 0 for v in (c0, o0, c1)) or not np.isfinite(rc):
        continue
    rows.append(dict(cluster=r["cluster"], gap=o0 / c0 - 1, intraday=c1 / o0 - 1,
                     day=c1 / c0 - 1, ctrl=rc))
d = pd.DataFrame(rows).groupby("cluster").mean(numeric_only=True).mean()
out(f"  n={len(rows)}  gap qua đêm (close sF−1 → open sF) = {d['gap']:+.2%}")
out(f"           trong phiên (open sF → close sF)      = {d['intraday']:+.2%}")
out(f"           cả phiên sF (close→close)             = {d['day']:+.2%}  "
    f"(control cùng phiên {d['ctrl']:+.2%} ⇒ abnormal {d['day'] - d['ctrl']:+.2%})")
out("  ⇒ phần mà người mua tại CLOSE(sF) — luật của campaign — KHÔNG bao giờ chạm tới.")

open(os.path.join(HERE, "out_forensics.txt"), "w", encoding="utf-8").write(
    "\n".join(lines) + "\n")
print("\nwrote out_forensics.txt")
