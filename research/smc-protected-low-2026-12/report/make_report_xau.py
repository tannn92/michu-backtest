"""PDF riêng cho vàng: XAU 1 phút, CHỈ tháng 11/2026 (theo yêu cầu user), có dời SL về hoà vốn.

Đọc số trực tiếp từ ../xau/results_xau_month*.csv và scratch/trades_xau_month_exness.parquet.
Chạy: <python có reportlab + pandas + pyarrow> make_report_xau.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer

import make_report as M
from make_report import P, ST, bullets, callout, colored, num, pct, table, thousand

HERE = Path(__file__).resolve().parent
XAU = HERE.parent / "xau"
OUT = HERE / "XAU-1m-backtest.pdf"

EX = pd.read_csv(XAU / "results_xau_month_exness.csv")       # phí Exness $0,14/oz
HI = pd.read_csv(XAU / "results_xau_month.csv")              # spread $0,59/oz
TR = pd.read_parquet(XAU / "scratch" / "trades_xau_month_exness.parquet")


def r(df, side, be, k=5, mode="sweep"):
    q = df[(df.win == "M") & (df.k == k) & (df["mode"] == mode) & (df.side == side) & (df.be == be)]
    return q.iloc[0]


def ci(lo, hi):
    return f"[{num(lo)}; {num(hi)}]"


def build():
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title="Backtest Liquidity Sweep → Fib 0.71 trên XAU 1 phút, 11/2026",
                            author="Backtest report")
    s = []
    s.append(P("Backtest mô hình “Liquidity Sweep → Protected Low → Fib 0.71” trên vàng XAU khung 1 phút", "title"))
    s.append(P("Tháng 11/2026 · có quy tắc dời SL về hoà vốn khi đạt +1R · phí theo tài khoản Exness", "sub"))

    L, S_ = r(EX, "LONG", True), r(EX, "SHORT", True)
    Ln, Sn = r(EX, "LONG", False), r(EX, "SHORT", False)
    s.append(callout(
        f"<b>Kết luận ngắn:</b> trong tháng 11/2026 mô hình vào {int(L.n)} lệnh LONG và {int(S_.n)} lệnh SHORT. "
        f"LONG lỗ <b>{num(L.R)}R mỗi lệnh</b>, SHORT lãi <b>{num(S_.R)}R mỗi lệnh</b> (đã trừ phí Exness, có dời SL). "
        "Nhưng cả hai đều <b>không khác biệt có ý nghĩa</b> so với vào lệnh ngẫu nhiên cùng SL/TP, và với chừng ấy lệnh "
        "thì khoảng tin cậy quá rộng để kết luận mô hình có lợi thế. Điều kiện “liquidity sweep” còn làm kết quả "
        "<b>tệ hơn</b> ở 5/6 phép thử. Dời SL về hoà vốn chỉ thay đổi khoảng +0,03 đến +0,04R mỗi lệnh. Phí Exness "
        "không đáng kể.", M.RED, "#fbeeee"))

    # ---------------------------------------------------------------- 1
    s.append(P("1. Luật giao dịch được test", "h1"))
    s.append(P("Sáu bước của infographic được viết thành luật cố định và khoá lại trước khi chạy số "
               "(pre-registration), để không thể chỉnh luật cho tới khi kết quả đẹp."))
    rules = [["Bước", "Luật trong backtest"],
             ["Swing", "Đỉnh/đáy fractal 5 nến mỗi bên (thử thêm 3 và 8). Chỉ dùng sau khi đủ số nến bên phải đã đóng."],
             ["Sweep", "Một swing low thấp hơn swing low liền trước (quét đáy cũ)."],
             ["Protected low (P)", "Sau sweep, một nến đóng thân trên swing high gần nhất trước đó, đáy chưa bị thủng."],
             ["High", "Swing high sau đó, cao nhất kể từ P, P vẫn chưa thủng."],
             ["Unprotected low", "Swing low giữa P và High, cao hơn P, không quét gì, nằm trên mức 0,71."],
             ["Fib 0.71 + OB", "Fib từ P (1) tới High (0); phải có order block (nến giảm + nến bứt lên) chứa mức 0,71."],
             ["Vào lệnh", "Buy limit tại 0,71, SL dưới P 0,1%, TP tại High (≈ 2,4R). Huỷ khi giá lập đỉnh mới, "
                          "P thủng hoặc sau 100 nến chờ."],
             ["<b>Dời SL</b>", "<b>Khi giá đạt +1R, SL dời về giá vào lệnh từ nến kế tiếp.</b> Đóng ở hoà vốn vẫn mất phí."]]
    rr = [x if i == 0 else [Paragraph(x[0], ST["cellb"]), Paragraph(x[1], ST["cell"])] for i, x in enumerate(rules)]
    s.append(table(rr, [34 * mm, 140 * mm]))
    s.append(Spacer(1, 3))
    s.append(P("Khớp lệnh bảo thủ: giá phải xuyên qua 0,71; cùng một nến chạm cả SL và TP thì tính là thua; mỗi lúc chỉ "
               "một lệnh. SHORT là ảnh gương của LONG (sweep đỉnh → protected high → sell limit tại 0,71).", "small"))

    # ---------------------------------------------------------------- 2
    s.append(P("2. Dữ liệu, phí và cách đo", "h1"))
    s += bullets([
        "<b>Chart:</b> nến 1 phút XAUUSDT (Binance, giá bám vàng spot), lệnh vào từ 01/11 đến 30/11/2026 "
        "(43.200 nến). Dữ liệu trước tháng 11 chỉ dùng để xác định swing và SMA200 ban đầu.",
        "<b>Phí Exness:</b> spread $0,14 giữa giá Mua và Bán, tính trên mỗi oz. 0,01 lot = 1 oz → phí ≈ $0,14; "
        "1 lot = 100 oz → phí ≈ $14. <b>Khối lượng không làm thay đổi kết quả tính theo R:</b> lãi, lỗ và phí cùng tăng "
        f"theo khối lượng. Khoảng SL trung vị ≈ ${num(L.risk_usd, 1, False)}, nên phí ≈ {num(L.cost_R, 3, False)}R "
        "mỗi lệnh.",
        "<b>R</b> = khoảng cách từ entry tới SL. Lệnh chạm TP ≈ +2,4R, chạm SL ≈ −1R, về hoà vốn ≈ 0R trừ phí.",
        "<b>Chuẩn so sánh:</b> với mỗi lệnh, lấy 50 thời điểm ngẫu nhiên trong tháng 11, cùng xu hướng (giá trên/dưới "
        "SMA200), vào lệnh với <b>đúng % SL, % TP và cùng quy tắc dời SL</b>. Chênh lệch = R mô hình − R ngẫu nhiên. "
        "Có lợi thế thật thì chênh lệch phải dương và khoảng tin cậy 95% nằm hẳn trên 0.",
    ])

    # ---------------------------------------------------------------- 3
    s.append(P("3. Kết quả tháng 11/2026 (swing 5 nến, phí Exness)", "h1"))
    xr = [["Hướng", "Quản lý SL", "Số lệnh", "Chạm TP", "Về hoà vốn", "R / lệnh [CI 95%]", "Ngẫu nhiên",
           "Chênh lệch [CI 95%]"]]
    for side in ("LONG", "SHORT"):
        for be in (True, False):
            x = r(EX, side, be)
            xr.append([Paragraph(side if be else "", ST["cellb"]), "Dời về hoà vốn" if be else "Giữ SL gốc",
                       thousand(x.n), pct(x.tp), pct(x.be_exit) if be else "–",
                       Paragraph(f"{colored(x.R)} {ci(x.R_lo, x.R_hi)}", ST["cell"]), num(x.null),
                       Paragraph(f"<b>{colored(x.lift)}</b> {ci(x.lift_lo, x.lift_hi)}", ST["cell"])])
    s.append(KeepTogether(table(xr, [17 * mm, 24 * mm, 14 * mm, 15 * mm, 16 * mm, 34 * mm, 18 * mm, 36 * mm])))
    s.append(Spacer(1, 3))
    s += bullets([
        f"<b>LONG:</b> {num(L.R)}R mỗi lệnh, tỉ lệ chạm TP {pct(L.tp)} (cần khoảng 29% mới hoà vốn). Lệnh LONG ngẫu "
        f"nhiên cùng SL/TP cũng lỗ ({num(L.null)}R): tháng 11 là tháng khó cho phía mua kiểu này.",
        f"<b>SHORT:</b> {num(S_.R)}R mỗi lệnh, tỉ lệ chạm TP {pct(S_.tp)}. Lệnh SHORT ngẫu nhiên chỉ được "
        f"{num(S_.null)}R, nên chênh lệch dương ({num(S_.lift)}R), nhưng khoảng tin cậy {ci(S_.lift_lo, S_.lift_hi)} "
        "vẫn chứa 0, chưa đủ để loại trừ may rủi.",
        f"Với {int(L.n)}–{int(S_.n)} lệnh, một vài lệnh thắng/thua thêm là đủ đổi dấu kết quả; xem mục 4.",
    ])

    # ---------------------------------------------------------------- 4 weekly
    s.append(P("4. Từng tuần trong tháng", "h1"))
    q = TR[(TR.win == "M") & (TR.k == 5) & (TR["mode"] == "sweep") & TR.be]
    q = q.assign(lift=q.R - q.null)
    bins = [(1, 7), (8, 14), (15, 21), (22, 30)]
    wk = [["Ngày", "LONG: số lệnh", "LONG: R / lệnh", "LONG: chênh lệch", "SHORT: số lệnh", "SHORT: R / lệnh",
           "SHORT: chênh lệch"]]
    for a, b in bins:
        g = q[(q.t.dt.day >= a) & (q.t.dt.day <= b)]
        row = [f"{a:02d}–{b:02d}/11"]
        for side in ("LONG", "SHORT"):
            h = g[g.side == side]
            row += [thousand(len(h)), Paragraph(colored(h.R.mean()), ST["cell"]),
                    Paragraph(colored(h.lift.mean()), ST["cell"])]
        wk.append(row)
    s.append(KeepTogether(table(wk, [24 * mm, 25 * mm, 25 * mm, 25 * mm, 25 * mm, 25 * mm, 25 * mm])))
    s.append(Spacer(1, 3))
    wl = [q[(q.t.dt.day >= a) & (q.t.dt.day <= b) & (q.side == sd)].R for a, b in bins for sd in ("LONG", "SHORT")]
    wL, wS = wl[0::2], wl[1::2]
    nmin, nmax = min(len(x) for x in wl), max(len(x) for x in wl)
    s.append(P(f"LONG lãi {sum(x.mean() > 0 for x in wL)}/4 tuần; SHORT lãi {sum(x.mean() > 0 for x in wS)}/4 tuần "
               f"nhưng mức lãi dao động từ {num(min(x.mean() for x in wS))} đến {num(max(x.mean() for x in wS))}R. "
               f"Mỗi tuần chỉ {nmin}–{nmax} lệnh mỗi chiều, nên một tuần đẹp hay xấu nói lên rất ít về mô hình."))

    # ---------------------------------------------------------------- 5 BE
    s.append(P("5. Dời SL về hoà vốn có giúp không?", "h1"))
    be_rows = [["Hướng", "Giữ SL gốc: R / lệnh", "Dời về hoà vốn: R / lệnh", "Thay đổi", "Chạm TP (gốc → dời)",
                "Lệnh về hoà vốn"]]
    for side, a, b in (("LONG", Ln, L), ("SHORT", Sn, S_)):
        be_rows.append([Paragraph(side, ST["cellb"]), Paragraph(colored(a.R), ST["cell"]),
                        Paragraph(colored(b.R), ST["cell"]), Paragraph(colored(b.R - a.R), ST["cell"]),
                        f"{pct(a.tp)} → {pct(b.tp)}", pct(b.be_exit)])
    s.append(KeepTogether(table(be_rows, [24 * mm, 32 * mm, 34 * mm, 22 * mm, 34 * mm, 28 * mm])))
    s.append(Spacer(1, 3))
    s += bullets([
        f"Cải thiện {num(L.R - Ln.R)}R (LONG) và {num(S_.R - Sn.R)}R (SHORT) mỗi lệnh: có, nhưng nhỏ, và không biến "
        "LONG từ lỗ thành lãi.",
        f"Khoảng {pct(S_.be_exit)}–{pct(L.be_exit)} lệnh được cứu thành hoà, đổi lại một phần lệnh lẽ ra đi tới TP bị "
        f"quét ra ở điểm hoà vốn (LONG chạm TP {pct(Ln.tp)} → {pct(L.tp)}). Dời stop thay đổi <i>hình dạng</i> kết quả, "
        "không tạo ra lợi thế nếu điểm vào không có lợi thế.",
    ])

    # ---------------------------------------------------------------- 6 costs
    s.append(P("6. Phí có ảnh hưởng không?", "h1"))
    cr = [["Mức phí (có dời SL)", "LONG: R / lệnh", "SHORT: R / lệnh"]]
    for lab, fL, fS in (("Không phí", L.R_gross, S_.R_gross),
                        ("Exness: spread $0,14/oz", L.R, S_.R),
                        ("Spread $0,59/oz (tài khoản spread rộng)", r(HI, "LONG", True).R, r(HI, "SHORT", True).R),
                        ("Phí sàn Binance (0,02% vào, 0,05% ra)", L.R_fee, S_.R_fee)):
        cr.append([Paragraph(lab, ST["cellb"] if "Exness" in lab else ST["cell"]), Paragraph(colored(fL), ST["cell"]),
                   Paragraph(colored(fS), ST["cell"])])
    s.append(KeepTogether(table(cr, [80 * mm, 47 * mm, 47 * mm])))
    s.append(Spacer(1, 3))
    s.append(P(f"Spread Exness chỉ lấy khoảng {num(L.cost_R, 3, False)}R mỗi lệnh. LONG âm ngay cả khi không tính phí "
               f"({num(L.R_gross)}R): vấn đề nằm ở điểm vào. Với tài khoản spread rộng hoặc sàn tính phí theo %, "
               "kết quả tệ hơn rõ rệt — ở khung 1 phút, loại tài khoản quan trọng hơn nhiều so với khung lớn."))

    # ---------------------------------------------------------------- 7 robustness
    s.append(P("7. Đổi cỡ swing và bỏ điều kiện sweep (có dời SL)", "h1"))
    kr = [["Cỡ swing", "Hướng", "Mô hình đầy đủ: số lệnh", "R / lệnh", "Chênh lệch vs ngẫu nhiên [CI]",
           "Bỏ sweep: R / lệnh"]]
    worse = 0
    for k in (3, 5, 8):
        for side in ("LONG", "SHORT"):
            a, b = r(EX, side, True, k=k), r(EX, side, True, k=k, mode="nosweep")
            worse += int(a.R < b.R)
            kr.append([f"{k} nến" if side == "LONG" else "", side, thousand(a.n), Paragraph(colored(a.R), ST["cell"]),
                       Paragraph(f"{colored(a.lift)} {ci(a.lift_lo, a.lift_hi)}", ST["cell"]),
                       Paragraph(colored(b.R), ST["cell"])])
    s.append(KeepTogether(table(kr, [20 * mm, 16 * mm, 32 * mm, 22 * mm, 50 * mm, 34 * mm])))
    s.append(Spacer(1, 3))
    s += bullets([
        "Không cỡ swing nào cho chênh lệch dương có ý nghĩa: mọi khoảng tin cậy đều chứa 0. LONG âm ở cả 3 cỡ swing, "
        "SHORT dương ở cả 3.",
        f"<b>Bỏ điều kiện sweep → protected low cho kết quả tốt hơn ở {worse}/6 trường hợp.</b> Trong tháng 11, phần "
        "“liquidity sweep” — điểm cốt lõi của infographic — không giúp mà còn làm hại. Phần dương của phía SHORT "
        "trong tháng này đến từ việc bán khi giá hồi về 0,71 trong nhịp giảm, có hay không có sweep; một tháng "
        "không đủ để coi đó là lợi thế.",
    ])

    # ---------------------------------------------------------------- 8 limits
    s.append(P("8. Giới hạn", "h1"))
    s += bullets([
        "<b>Một tháng là mẫu nhỏ</b> (vài chục lệnh mỗi chiều). Kết quả tháng 11 chưa đủ để nói mô hình có hay không có "
        "lợi thế; cần vài trăm lệnh trở lên. Tháng khác có thể cho kết quả ngược lại.",
        "Chart là XAUUSDT perp (Binance), không phải nến của chính broker; nến 1 phút giữa các nguồn có thể lệch vài "
        "cent. Spread $0,14 lấy từ ảnh chụp màn hình; spread vàng thường giãn khi ra tin hoặc phiên Á.",
        "Một trader làm tay có thể đọc chart khác và bỏ qua setup “xấu”. Backtest chỉ test được phiên bản có luật "
        "rõ ràng; đã thử 3 cỡ swing, có/không sweep, có/không dời SL và 4 mức phí.",
    ])

    s.append(P("9. Kết luận", "h1"))
    s.append(callout(
        f"Tháng 11/2026 trên vàng khung 1 phút: LONG {num(L.R)}R, SHORT {num(S_.R)}R mỗi lệnh, đều không khác biệt có ý "
        "nghĩa so với vào lệnh ngẫu nhiên cùng SL/TP. Điều kiện liquidity sweep không giúp chọn lệnh tốt hơn; dời SL "
        "về hoà vốn chỉ cải thiện nhẹ; phí Exness không đáng kể. Một tháng là quá ít để tin vào kết quả, dù tốt hay "
        "xấu. Nếu muốn giao dịch theo cách này, nên ghi nhật ký vài trăm lệnh và so với chuẩn “vào lệnh ngẫu nhiên "
        "cùng SL/TP” trước khi tăng vốn."))
    s.append(Spacer(1, 4))
    s.append(P("Phương pháp: luật và tiêu chí khoá trước khi chạy (pre-registration); khoảng tin cậy bootstrap theo ngày; "
               "chuẩn so sánh ngẫu nhiên cùng SL/TP và cùng quy tắc dời SL. Mã nguồn và số liệu có thể cung cấp khi cần.",
               "small"))

    def footer(c, d):
        c.saveState()
        c.setFont("Arial", 7.5)
        c.setFillColor(M.MUTED)
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Trang {d.page}")
        c.drawString(18 * mm, 9 * mm, "Backtest XAU 1 phút · tháng 11/2026 · Liquidity Sweep → Protected Low → Fib 0.71")
        c.restoreState()

    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    print(OUT)


if __name__ == "__main__":
    build()
