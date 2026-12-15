"""forensics.py — chẩn đoán HẬU-TEST cho `vn-index-add-2026-09`.

KHÔNG thêm look, KHÔNG đổi verdict (tiền lệ `monthend-overlay-2026-09/forensics.py`).
Mọi số ở đây là MÔ TẢ, chạy SAU khi `out_run.txt` đã chốt, để viết FINDINGS cho đúng.
"""
import importlib.util, os, sys
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("H", os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"))
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
SCR = sys.argv[1]
ctx, ev = H.build_ctx(SCR)
real = pd.read_csv("events_used.csv")
m = real["ok"] & (real["action"] == "ADD")
x = H.look_metric(real, "L1a", "b2", 1.0)
cl = real["cluster"]

print("=" * 78); print("FORENSICS (mô tả, không có vai trò verdict)"); print("=" * 78)

# --- 1. mức nền: VNINDEX trên cùng span sổ ---
idx = ctx.cal
lo = ctx.cal.searchsorted(pd.Timestamp("2012-07-18")); hi = ctx.cal.searchsorted(pd.Timestamp("2026-07-31"))
r = ctx.IDXR[lo:hi+1]; r = np.where(np.isfinite(r), r, 0.0)
yrs = len(r)/252
print(f"[nền] VNINDEX mua-và-giữ 2012-07-18..2026-07-31: {np.prod(1+r)**(1/yrs)-1:+.2%}/yr "
      f"(Sharpe {r.mean()/r.std(ddof=1)*np.sqrt(252):.2f})")

# --- 2. theo năm (PREREG §12c 'theo năm, mô tả') ---
real["year"] = pd.to_datetime(real["effective_date"]).dt.year
print("\n[theo năm] L1a ADD, BHAR ròng vs B2 (trung bình cấp cụm):")
for y, g in real[m].groupby("year"):
    a = H.cluster_agg(x[g.index], cl[g.index])
    print(f"   {y}: n={a['n']:2d} cl={a['n_cl']:2d}  mean={a['mean']:+.2%}  median={a['median']:+.2%}")

# --- 3. ĐỘ DÀI CỬA SỔ: giải thích khả dĩ cho chênh H1/H2 ---
print("\n[độ dài cửa sổ] số phiên nắm giữ L1a:")
for lab, sel in (("H1 2012-2018", real["half"]=="H1"), ("H2 2019-2026", real["half"]=="H2")):
    g = real[m & sel]
    a = H.cluster_agg(x[g.index], cl[g.index])
    per = (x[g.index]/g["L1a_len"]).mean()
    print(f"   {lab}: n={len(g):2d}  median_len={g['L1a_len'].median():.0f} phiên  "
          f"mean BHAR={a['mean']:+.2%}  ~BHAR/phiên={per:+.3%}")

# --- 4. đóng góp của từng cửa sổ (bản đồ chuỗi sự kiện) ---
print("\n[bản đồ chuỗi] trung bình cấp cụm, ADD, GROSS (chưa trừ phí), vs B2:")
for k, lab in (("pre","W_pre  [A-20,A-1]"), ("ann","W_ann  [A,A+2]"), ("L1a","L1a    [A+1 -> E-1]"),
               ("eff","W_eff  [E-1,E+1]"), ("post","W_post [E+1,E+20]")):
    a = H.cluster_agg(real[f"{k}_b2"][m], cl[m])
    print(f"   {lab:24s} n={a['n']:2d}  mean={a['mean']:+.2%}  median={a['median']:+.2%}  "
          f"pos={a['pos_frac']:.0%}")

# --- 5. ai gánh: top/bottom event ---
g = real[m].assign(net=x[m]).sort_values("net")
print("\n[đuôi] 6 event XẤU nhất / 6 TỐT nhất (BHAR ròng L1a vs B2):")
for _, rr in g.head(6).iterrows():
    print(f"   {rr['net']:+7.2%}  {rr['idx']:9s} {rr['symbol']:4s} eff={rr['effective_date']}")
print("   ---")
for _, rr in g.tail(6).iterrows():
    print(f"   {rr['net']:+7.2%}  {rr['idx']:9s} {rr['symbol']:4s} eff={rr['effective_date']}")

# --- 6. volume tại E-1 theo rổ / kỷ nguyên ---
print("\n[cơ chế volume] volratio E-1 (median):")
for key in ("idx","era_etf"):
    for v, gg in real[m].groupby(key):
        print(f"   {key}={str(v):10s} n={len(gg):2d}  E-1={gg['volratio_Em1'].median():.2f}  "
              f"E={gg['volratio_E'].median():.2f}")

# --- 7. settlement / lệch thực thi ---
print(f"\n[thực thi] settlement_forced={int((real['flag_L1a']=='settlement_forced').sum())}  "
      f"UNTRADABLE_ENTRY={int((real['flag_L1a']=='UNTRADABLE_ENTRY').sum())}")
sf = real[m & (real["flag_L1a"]=="settlement_forced")]
if len(sf):
    a = H.cluster_agg(x[sf.index], cl[sf.index]); b = H.cluster_agg(x[m & (real['flag_L1a']=='ok')], cl[m & (real['flag_L1a']=='ok')])
    print(f"   nhóm bị T+2 đẩy dài hơn: n={a['n']} mean={a['mean']:+.2%} | nhóm 'ok': n={b['n']} mean={b['mean']:+.2%}")
print(f"   L1a − L1b (artifact khoá T+2): {H.cluster_agg(real['L1a_b2'][m],cl[m])['mean'] - H.cluster_agg(real['L1b_b2'][m],cl[m])['mean']:+.3%}")

# --- 8. sổ tiền: sổ trần so với index trên đúng những ngày có vị thế ---
print("\n[sổ] xem out_run.txt §13. So sánh mức nền ở mục [nền] phía trên.")
