"""Tạo PDF report cho người ngoài (bạn của user) từ results.csv / results_stocks.csv / trades*.parquet.

Chạy: <python có reportlab + pandas + pyarrow> make_report.py
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

HERE = Path(__file__).resolve().parent
RES = HERE.parent
OUT = HERE / "SMC-protected-low-backtest.pdf"

def _font(*names):
    """Tìm Arial trên macOS / Windows; Linux dùng DejaVuSans (đủ dấu tiếng Việt)."""
    dirs = ["/System/Library/Fonts/Supplemental/", "/Library/Fonts/",
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts") + os.sep,
            "/usr/share/fonts/truetype/dejavu/"]
    for d in dirs:
        for n in names:
            if os.path.exists(d + n):
                return d + n
    raise FileNotFoundError(f"không thấy font {names}")


pdfmetrics.registerFont(TTFont("Arial", _font("Arial.ttf", "arial.ttf", "Arial Unicode.ttf", "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", _font("Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", _font("Arial Italic.ttf", "ariali.ttf", "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic",
                              boldItalic="Arial-Bold")

INK, MUTED, ACCENT, RED, GREEN, RULE = (colors.HexColor(x) for x in
                                         ("#1a1a1a", "#5f6368", "#1f4e79", "#b3261e", "#1e6b3a", "#d0d4d9"))
ST = {
    "title": ParagraphStyle("t", fontName="Arial-Bold", fontSize=19, leading=24, textColor=INK, spaceAfter=4),
    "sub": ParagraphStyle("s", fontName="Arial", fontSize=10.5, leading=14, textColor=MUTED, spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName="Arial-Bold", fontSize=13.5, leading=18, textColor=ACCENT,
                         spaceBefore=12, spaceAfter=5, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=11, leading=15, textColor=INK, spaceBefore=8, keepWithNext=1,
                         spaceAfter=3),
    "p": ParagraphStyle("p", fontName="Arial", fontSize=9.8, leading=14, textColor=INK, spaceAfter=5),
    "b": ParagraphStyle("b", fontName="Arial", fontSize=9.8, leading=14, textColor=INK, leftIndent=12,
                        bulletIndent=2, spaceAfter=2.5),
    "small": ParagraphStyle("sm", fontName="Arial", fontSize=8.2, leading=11, textColor=MUTED, spaceAfter=4),
    "cell": ParagraphStyle("c", fontName="Arial", fontSize=8.4, leading=10.5, textColor=INK),
    "cellb": ParagraphStyle("cb", fontName="Arial-Bold", fontSize=8.4, leading=10.5, textColor=INK),
    "head": ParagraphStyle("hd", fontName="Arial-Bold", fontSize=8.2, leading=10.2, textColor=colors.white),
    "box": ParagraphStyle("bx", fontName="Arial", fontSize=10, leading=14.5, textColor=INK),
}


def P(t, s="p"):
    return Paragraph(t, ST[s])


def bullets(items):
    return [Paragraph(t, ST["b"], bulletText="•") for t in items]


def num(x, d=2, sign=True):
    if pd.isna(x):
        return "–"
    x = round(float(x), d) + 0.0
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.replace("-", "−").replace(".", ",")


def pct(x):
    return f"{x * 100:.1f}%".replace(".", ",")


def thousand(n):
    return f"{int(n):,}".replace(",", ".")


def colored(x, d=2):
    if pd.isna(x):
        return "–"
    c = "#b3261e" if x < 0 else "#1e6b3a"
    return f'<font color="{c}">{num(x, d)}</font>'


def table(rows, widths, head_rows=1, zebra=True):
    data = [[c if isinstance(c, Paragraph) else Paragraph(str(c), ST["head"] if i < head_rows else ST["cell"])
             for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=head_rows)
    style = [("BACKGROUND", (0, 0), (-1, head_rows - 1), ACCENT),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("LINEBELOW", (0, head_rows), (-1, -1), 0.4, RULE),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if zebra:
        for i in range(head_rows, len(rows)):
            if (i - head_rows) % 2:
                style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f4f6f8")))
    t.setStyle(TableStyle(style))
    return t


def callout(text, color=ACCENT, bg="#eef3f8"):
    t = Table([[Paragraph(text, ST["box"])]], colWidths=[174 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg)),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


# ----------------------------------------------------------------------------- data
S = pd.read_csv(RES / "results.csv")
SS = pd.read_csv(RES / "results_stocks.csv")
T = pd.read_parquet(RES / "scratch" / "trades.parquet")
XS = pd.read_csv(RES / "xau" / "results_xau_month_exness.csv")


def row(df, cfg, side, period="FULL", grp="ALL"):
    q = df[(df.cfg == cfg) & (df.side == side) & (df.period == period) & (df.grp == grp)]
    return q.iloc[0] if len(q) else None


def main_row(label, side_label, r, test):
    ci = f"[{num(r.lift_lo)}; {num(r.lift_hi)}]"
    return [Paragraph(label, ST["cellb"]), side_label, thousand(r.n), pct(r.hit), Paragraph(colored(r.R), ST["cell"]),
            num(r.null), Paragraph(f"<b>{colored(r.lift)}</b> {ci}", ST["cell"]),
            Paragraph(colored(test.R), ST["cell"])]


def build():
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title="Kiểm định mô hình Liquidity Sweep → Protected Low → Fib 0.71",
                            author="Backtest report")
    s = []
    s.append(P("Kiểm định mô hình “Liquidity Sweep → Protected Low → Fib 0.71”", "title"))
    s.append(P("Backtest trên crypto, chứng khoán Việt Nam, Mỹ và vàng (XAU 1 phút) · 11/12/2026", "sub"))

    c4L, c4S = row(S, "primary", "LONG"), row(S, "primary", "SHORT")
    vn = row(SS, "vn", "LONG")
    s.append(callout(
        "<b>Kết luận ngắn:</b> mô hình được cơ giới hoá đúng 6 bước trong infographic và chạy trên "
        f"<b>{thousand(c4L.n + c4S.n + vn.n)}+ lệnh</b> ở 3 thị trường. "
        "Nó <b>không chọn được lệnh tốt hơn so với vào lệnh ngẫu nhiên có cùng SL và TP</b>. "
        "Trên chứng khoán VN và Mỹ, lệnh của mô hình còn <b>tệ hơn</b> lệnh ngẫu nhiên một cách có ý nghĩa thống kê. "
        "Ở crypto và VN, tỉ lệ thắng thực tế (23–29%) nằm ở hoặc dưới mức hoà vốn mà R:R 2,5 đòi hỏi (khoảng 29%). "
        "Cả 16/16 phép thử chính đều cho kết luận: <b>không có lợi thế</b>. Bản chỉnh sửa (dời SL về hoà vốn khi đạt +1R) chạy trên vàng XAU khung 1 phút với phí Exness cũng không thay đổi kết luận.", RED, "#fbeeee"))

    # ---------------------------------------------------------------- 1. Mô hình
    s.append(P("1. Mô hình được test như thế nào", "h1"))
    s.append(P("Infographic mô tả 6 bước. Để máy tính kiểm tra được trên hàng nghìn chart, mỗi bước phải có định "
               "nghĩa cố định, không phụ thuộc mắt người. Các định nghĩa dưới đây được viết ra và khoá lại "
               "<b>trước khi</b> chạy bất kỳ con số nào (pre-registration), để tránh việc chỉnh luật cho đến khi "
               "kết quả đẹp."))
    rules = [
        ["Bước trong infographic", "Định nghĩa trong backtest"],
        ["Swing high / low", "Đỉnh/đáy fractal: cao (thấp) nhất trong k nến mỗi bên. Chỉ được dùng sau khi đủ k "
                             "nến bên phải đã đóng (không nhìn trước tương lai)."],
        ["2. Liquidity sweep", "Một swing low thấp hơn swing low liền trước nó (giá quét qua đáy cũ)."],
        ["3. Break = Protected low", "Sau sweep, một nến <b>đóng thân</b> trên swing high gần nhất trước sweep, "
                                     "trong khi đáy vừa quét chưa bị thủng. Đáy đó thành protected low (P)."],
        ["High", "Swing high sau BOS, cao nhất kể từ P, P vẫn chưa thủng."],
        ["4. Unprotected low", "Swing low giữa P và High, cao hơn P và không quét đáy nào trước nó. Phải nằm trên "
                               "mức 0,71 (giá lấy nó trên đường về entry)."],
        ["5. Fib 0.71 + Order block", "Fib từ P (1) tới High (0). Phải có một nến giảm nằm giữa P và High mà thân/râu "
                                      "chứa mức 0,71, và một trong 3 nến sau đóng trên đỉnh nến đó (order block)."],
        ["6. Buy limit, 2.5R", "Lệnh limit mua tại 0,71 đặt ngay khi High được xác nhận. SL dưới P 0,1%, TP tại High. "
                               "Huỷ nếu giá lập đỉnh mới trước khi khớp (setup mới với đỉnh mới), P thủng, "
                               "hoặc sau 100 nến."],
    ]
    rr = [[r[0], r[1]] if i == 0 else [Paragraph(r[0], ST["cellb"]), Paragraph(r[1], ST["cell"])]
          for i, r in enumerate(rules)]
    s.append(table(rr, [40 * mm, 134 * mm]))
    s.append(Spacer(1, 4))
    s.append(P("Khớp lệnh được tính bảo thủ: giá phải <b>xuyên qua</b> mức 0,71 (chạm sát không tính). Nếu trong "
               "cùng một nến cả SL và TP đều bị chạm thì tính là thua. Mỗi mã chỉ giữ một lệnh tại một thời điểm. "
               "Phiên bản SHORT là ảnh gương của LONG (dùng cho crypto và Mỹ; VN không bán khống được).", "small"))

    # ---------------------------------------------------------------- 2. Đo thế nào
    s.append(P("2. Đo bằng gì: so với vào lệnh ngẫu nhiên có cùng SL/TP", "h1"))
    s.append(P("Kết quả tính theo <b>R</b> (1R = khoảng cách từ entry tới SL), đã trừ phí và funding. Một lệnh thắng "
               "đủ TP được khoảng +2,4R, một lệnh dính SL mất khoảng −1R."))
    s.append(P("Lãi dương thôi là chưa đủ. Trong thị trường tăng, gần như cách mua nào cũng có lãi. Câu hỏi đúng là: "
               "<b>các điều kiện sweep → protected low → 0,71 → OB có chọn ra lệnh tốt hơn một lệnh mua bất kỳ không?</b> "
               "Vì vậy với mỗi lệnh của mô hình, backtest lấy 50 thời điểm ngẫu nhiên trên <b>cùng mã, cùng năm, cùng "
               "trạng thái xu hướng</b> (giá trên/dưới SMA200), vào lệnh với <b>đúng % SL và % TP</b> như lệnh thật, "
               "rồi so sánh."))
    s.append(P("<b>Chênh lệch</b> = R của mô hình − R trung bình của lệnh ngẫu nhiên. Có lợi thế thật thì chênh lệch phải "
               "dương và khoảng tin cậy 95% (trong ngoặc vuông) phải nằm hẳn trên 0. Dữ liệu được chia thành giai "
               "đoạn đầu (TRAIN) và giai đoạn sau (TEST); lợi thế thật phải còn ở giai đoạn sau."))

    # ---------------------------------------------------------------- 3. Kết quả
    s.append(PageBreak())
    s.append(P("3. Kết quả chính", "h1"))
    hdr = ["Thị trường", "Hướng", "Số lệnh", "Chạm TP", "R / lệnh", "Ngẫu nhiên", "Chênh lệch [CI 95%]", "R giai đoạn sau"]
    rows = [hdr]
    rows.append(main_row("Crypto 4h<br/>73 coin, 2020–2026", "LONG", c4L, row(S, "primary", "LONG", "TEST")))
    rows.append(main_row("", "SHORT", c4S, row(S, "primary", "SHORT", "TEST")))
    for cfg, lab in (("F-D", "Crypto 1D"), ("F-H", "Crypto 1h<br/>12 coin")):
        rows.append(main_row(lab, "LONG", row(S, cfg, "LONG"), row(S, cfg, "LONG", "TEST")))
        rows.append(main_row("", "SHORT", row(S, cfg, "SHORT"), row(S, cfg, "SHORT", "TEST")))
    rows.append(main_row("Chứng khoán VN 1D<br/>1.587 mã, 2006–2026", "LONG", vn, row(SS, "vn", "LONG", "TEST")))
    for cfg, lab in (("us_d", "Mỹ 1D<br/>14 mã lớn, 2016–2026"), ("us_h", "Mỹ 1h<br/>14 mã, 2023–2026")):
        rows.append(main_row(lab, "LONG", row(SS, cfg, "LONG"), row(SS, cfg, "LONG", "TEST")))
        rows.append(main_row("", "SHORT", row(SS, cfg, "SHORT"), row(SS, cfg, "SHORT", "TEST")))
    s.append(table(rows, [33 * mm, 14 * mm, 15 * mm, 15 * mm, 16 * mm, 18 * mm, 40 * mm, 23 * mm]))
    s.append(P("Phí: crypto 0,05%/chiều + funding; VN mua 0,15% / bán 0,25%, có khoá T+2 (T+3 trước 08/2022) và không bán "
               "được ngày đóng sàn, chỉ mã thanh khoản ≥ 1 tỷ đồng/phiên; Mỹ 0,02%/chiều. Giai đoạn sau: crypto từ 2024, "
               "VN từ 2018, Mỹ 1D từ 2022, Mỹ 1h từ 2025.", "small"))

    s.append(P("Đọc bảng", "h2"))
    s += bullets([
        f"<b>Crypto LONG 4h:</b> tỉ lệ chạm TP {pct(c4L.hit)}, gần đúng mức hoà vốn của R:R 2,4 (≈ 29%). "
        f"Lãi {num(c4L.R)}R/lệnh nhưng lệnh ngẫu nhiên cùng SL/TP cũng được {num(c4L.null)}R; chênh lệch "
        f"{num(c4L.lift)}R với khoảng tin cậy chứa 0. Giai đoạn 2024–2026 lỗ "
        f"{num(row(S, 'primary', 'LONG', 'TEST').R)}R/lệnh.",
        f"<b>Crypto SHORT:</b> tệ hơn ngẫu nhiên rõ ràng ({num(c4S.lift)}R). Lệnh bán chờ ở 0,71 của nhịp hồi bị "
        "khớp đúng những lúc giá đang tăng tiếp, tức lệnh limit tự chọn ra các tình huống xấu.",
        f"<b>Chứng khoán VN:</b> mô hình lỗ {num(vn.R)}R/lệnh, trong khi mua ngẫu nhiên cùng SL/TP gần hoà vốn "
        f"({num(vn.null)}R). Rổ VN30 còn kém ngẫu nhiên hơn ({num(row(SS, 'vn', 'LONG', grp='MAJ').lift)}R). "
        "Ở VN, lệnh dính SL thường mất hơn 1R vì gap, khoá T+ và ngày sàn.",
        f"<b>Mỹ:</b> LONG khung ngày có lãi ({num(row(SS, 'us_d', 'LONG').R)}R) nhưng chỉ vì 14 mã này "
        f"(AAPL, NVDA, MSFT…) tăng rất mạnh trong 10 năm: mua ngẫu nhiên cùng SL/TP được tới "
        f"{num(row(SS, 'us_d', 'LONG').null)}R. Mô hình kém ngẫu nhiên "
        f"{num(row(SS, 'us_d', 'LONG').lift)}R. Mẫu Mỹ nhỏ, nhưng các ô LONG đều âm chắc chắn so với ngẫu nhiên.",
    ])

    # ---------------------------------------------------------------- 4. Lãi đến từ đâu
    s.append(P("4. Phần lãi của crypto LONG đến từ đâu: các năm thị trường tăng", "h1"))
    q = T[(T.cfg == "primary") & (T.side == "LONG")].assign(lift=lambda d: d.R - d.null)
    g = q.groupby("year").agg(n=("R", "size"), hit=("why", lambda x: (x == "tp").mean()), R=("R", "mean"),
                              lift=("lift", "mean"))
    yrs = list(g.index)
    yr_rows = [["", *[str(y) for y in yrs]],
               [Paragraph("Số lệnh", ST["cellb"]), *[thousand(v) for v in g.n]],
               [Paragraph("Chạm TP", ST["cellb"]), *[pct(v) for v in g.hit]],
               [Paragraph("R / lệnh", ST["cellb"]), *[Paragraph(colored(v), ST["cell"]) for v in g.R]],
               [Paragraph("Chênh lệch vs ngẫu nhiên", ST["cellb"]), *[Paragraph(colored(v), ST["cell"]) for v in g.lift]]]
    s.append(KeepTogether([table(yr_rows, [38 * mm] + [136 * mm / len(yrs)] * len(yrs))]))
    s.append(Spacer(1, 4))
    s.append(P("Năm bull (2021, 2023) mô hình lãi, năm giảm hoặc đi ngang (2022, 2025, 2026) thì lỗ. Đó là đặc điểm "
               "của việc <i>mua trong xu hướng tăng</i>, không phải của sweep hay order block: mua ngẫu nhiên trong "
               "cùng điều kiện cũng cho kết quả tương tự. Bỏ đi 10 ngày giao dịch tốt nhất, kết quả crypto LONG "
               "chuyển sang âm (−0,08R/lệnh)."))

    # ---------------------------------------------------------------- 5. Thành phần
    s.append(P("5. Từng thành phần của mô hình có giúp gì không?", "h1"))
    s.append(P("Chạy lại với từng điều kiện bị bỏ hoặc thay đổi. Nếu một thành phần thật sự quan trọng thì bỏ nó đi "
               "kết quả phải xấu đi."))
    abl = [["Biến thể", "Crypto 4h LONG: số lệnh", "R / lệnh", "VN 1D LONG: số lệnh", "R / lệnh"]]
    pairs = [("Mô hình đầy đủ", "primary", "vn"), ("Bỏ điều kiện sweep (chỉ cần higher low)", "nosweep", "vn_nosweep"),
             ("Bỏ order block", "ob_off", "vn_ob_off"), ("Bỏ unprotected low", "U_off", None),
             ("Fib 0,5 thay 0,71", "fib0.5", None), ("Fib 0,618 thay 0,71", "fib0.618", None),
             ("Fib 0,79 thay 0,71", "fib0.79", None)]
    for lab, a, b in pairs:
        ra = row(S, a, "LONG")
        rb = row(SS, b, "LONG") if b else None
        abl.append([Paragraph(lab, ST["cellb"] if a == "primary" else ST["cell"]), thousand(ra.n),
                    Paragraph(colored(ra.R), ST["cell"]), thousand(rb.n) if rb is not None else "–",
                    Paragraph(colored(rb.R), ST["cell"]) if rb is not None else "–"])
    s.append(table(abl, [64 * mm, 30 * mm, 25 * mm, 30 * mm, 25 * mm]))
    s.append(Spacer(1, 4))
    s += bullets([
        "<b>Sweep → protected low không tạo khác biệt:</b> bỏ điều kiện sweep, kết quả crypto gần như y hệt; ở VN "
        "còn tốt hơn (+0,08R so với −0,17R).",
        "<b>Order block làm kết quả tệ đi</b> ở cả crypto lẫn VN: bỏ OB thì R/lệnh cao hơn.",
        "<b>0,71 không phải mức đặc biệt:</b> 0,5 / 0,618 / 0,79 cho kết quả cùng một vùng quanh 0. Đổi mức fib chỉ "
        "đổi tỉ lệ thắng và R:R theo nhau (0,5 thắng 45% với R:R 1; 0,79 thắng 21% với R:R 3,7), kỳ vọng không đổi.",
    ])


    # ---------------------------------------------------------------- 6. XAU + BE
    s.append(P("6. Thử chỉnh: dời SL về hoà vốn khi đạt +1R, trên vàng XAU khung 1 phút", "h1"))
    s.append(P("Giữ nguyên toàn bộ luật ở mục 1, chỉ thêm một quy tắc: khi giá đi được +1R (lãi bằng khoảng cách SL), "
               "SL được dời về đúng giá vào lệnh, có hiệu lực từ nến kế tiếp. Lệnh đóng ở hoà vốn vẫn chịu phí. "
               "So sánh với luật gốc trên cùng các setup, và so với lệnh ngẫu nhiên cùng SL/TP <b>cùng quy tắc dời SL</b>."))
    s.append(P("Dữ liệu: nến 1 phút XAUUSDT (Binance, bám giá vàng spot), 12/2025 → 11/2026. Swing 5 nến mỗi bên. "
               "Phí theo tài khoản Exness: lệnh 0,01 lot (1 oz) có spread ≈ 0,14 USD, tức <b>$0,14/oz cho cả vào và ra</b>. "
               "SL trung vị khoảng $8, nên phí chỉ chiếm khoảng 0,015R mỗi lệnh."))

    def xrow(win, side, be):
        q = XS[(XS.win == win) & (XS.k == 5) & (XS["mode"] == "sweep") & (XS.side == side) & (XS.be == be)]
        return q.iloc[0]

    xr = [["Giai đoạn", "Hướng", "Quản lý SL", "Số lệnh", "Chạm TP", "Về hoà vốn", "R / lệnh [CI 95%]",
           "Ngẫu nhiên", "Chênh lệch [CI 95%]"]]
    for win, lab in (("M", "Tháng 11/2026"), ("Y", "12 tháng")):
        for side in ("LONG", "SHORT"):
            for be in (True, False):
                r = xrow(win, side, be)
                xr.append([Paragraph(lab if (side == "LONG" and be) else "", ST["cellb"]),
                           side if be else "", "Dời về hoà vốn" if be else "Giữ SL gốc", thousand(r.n), pct(r.tp),
                           pct(r.be_exit) if be else "–",
                           Paragraph(f"{colored(r.R)} [{num(r.R_lo)}; {num(r.R_hi)}]", ST["cell"]), num(r.null),
                           Paragraph(f"<b>{colored(r.lift)}</b> [{num(r.lift_lo)}; {num(r.lift_hi)}]", ST["cell"])])
    s.append(KeepTogether(table(xr, [20 * mm, 15 * mm, 22 * mm, 12 * mm, 14 * mm, 14 * mm, 31 * mm, 15 * mm, 31 * mm])))
    s.append(Spacer(1, 4))
    mL, mLn = xrow("M", "LONG", True), xrow("M", "LONG", False)
    yL, yLn = xrow("Y", "LONG", True), xrow("Y", "LONG", False)
    yS = xrow("Y", "SHORT", True)
    s.append(P("Đọc bảng", "h2"))
    s += bullets([
        f"<b>Một tháng là quá ít để kết luận:</b> tháng 11/2026 chỉ có {int(mL.n)} lệnh LONG và "
        f"{int(xrow('M', 'SHORT', True).n)} lệnh SHORT; mọi khoảng tin cậy đều chứa 0. Kết quả một tháng (tốt hay "
        "xấu) chủ yếu là may rủi.",
        f"<b>12 tháng:</b> LONG lỗ {num(yL.R)}R/lệnh, khoảng tin cậy nằm hẳn dưới 0; SHORT {num(yS.R)}R, ngang "
        "lệnh ngẫu nhiên. Ở cả hai, chênh lệch so với ngẫu nhiên có khoảng tin cậy chứa 0.",
        f"<b>Dời SL về hoà vốn gần như không đổi kết quả:</b> LONG 12 tháng {num(yLn.R)}R → {num(yL.R)}R, tháng 11 "
        f"{num(mLn.R)}R → {num(mL.R)}R. Khoảng 10–14% lệnh thành hoà, nhưng một phần lệnh lẽ ra chạm TP cũng bị "
        f"cắt (LONG 12 tháng chạm TP {pct(yLn.tp)} → {pct(yL.tp)}). Dời stop đổi hình dạng kết quả, không tạo lợi thế.",
        f"<b>Phí không phải vấn đề:</b> trước phí, LONG 12 tháng vẫn {num(yL.R_gross)}R/lệnh. Mô hình thua ngay ở phần "
        "chọn điểm vào, không phải vì chi phí.",
    ])

    # ---------------------------------------------------------------- 7. 2.5R
    s.append(P("7. Vì sao “2.5R, no guessing” không có nghĩa là có lợi thế", "h1"))
    s.append(P("Khi entry ở 0,71, SL ở mức 1 và TP ở mức 0 thì lời = 0,71 phần, lỗ = 0,29 phần, nên R:R ≈ 2,45. "
               "Con số này là <b>hình học của cách vẽ fib</b>, đúng với mọi lệnh đặt theo cách này dù setup tốt hay "
               "xấu. Để hoà vốn cần thắng 1 / (1 + 2,45) ≈ 29% (cộng phí thì khoảng 31%). Kết quả thực tế: "
               f"crypto {pct(c4L.hit)}, VN {pct(vn.hit)}. Mô hình đổi tỉ lệ thắng lấy R:R chứ không tạo thêm kỳ vọng."))
    s.append(P("Ngoài ra lệnh limit chịu <b>adverse selection</b>: lệnh thua luôn khớp (giá xuyên qua 0,71 rồi đi xuống "
               "SL), còn những lần giá quay đầu đẹp ngay trên 0,71 thì lệnh không khớp. Khoảng 84% setup crypto "
               "không bao giờ khớp. Ví dụ trong infographic là một chart được chọn sau khi đã biết kết quả."))

    # ---------------------------------------------------------------- 7. Giới hạn
    s.append(P("8. Giới hạn của phép thử", "h1"))
    s += bullets([
        "Một trader làm tay có thể đọc chart khác (chọn swing, vẽ OB, bỏ qua setup “xấu”). Backtest chỉ test được "
        "phiên bản có luật rõ ràng. Tuy vậy đã thử 3 cỡ swing (3/5/8 nến), 3 khung thời gian và nhiều biến thể; "
        "không biến thể nào có lợi thế ở giai đoạn sau.",
        "Dữ liệu là nến OHLC. Không có dữ liệu stop-loss/thanh lý thật theo mức giá, nên “thanh khoản” được hiểu theo "
        "cấu trúc giá, đúng như cách infographic mô tả.",
        "Mẫu Mỹ nhỏ (14 mã lớn hiện tại) và có thiên lệch sống sót cho phía LONG; kết quả Mỹ nên xem là tham khảo.",
        "XAU dùng nến của hợp đồng XAUUSDT perp (Binance) thay cho giá spot của broker; hai giá bám sát nhau, "
        "nhưng nến 1 phút của từng broker có thể lệch vài cent. Spread $0,14 là lúc chụp màn hình; spread vàng "
        "thường giãn khi ra tin, nên chi phí thực tế có thể cao hơn.",
        "Chứng khoán VN dùng giá điều chỉnh, có cả mã đã huỷ niêm yết; phí 0,4% khứ hồi là mức phổ biến, tài khoản "
        "phí thấp hơn 0,1% chỉ cải thiện chưa tới +0,01R/lệnh, không đổi kết luận.",
    ])

    s.append(P("9. Kết luận", "h1"))
    s.append(callout(
        "Mô hình này, khi làm đúng theo luật trong infographic, <b>không có lợi thế thống kê</b> trên crypto, chứng "
        "khoán VN, Mỹ hay vàng khung 1 phút. Dời SL về hoà vốn tại +1R không sửa được điều đó. Phần lãi xuất hiện trong một số giai đoạn là lãi của việc mua trong thị trường tăng; mua "
        "ngẫu nhiên với cùng SL/TP cũng đạt được, thậm chí tốt hơn. Các yếu tố đặc trưng (sweep → protected low, "
        "order block, mức 0,71) không cải thiện kết quả. Nếu vẫn muốn giao dịch theo cách này, nên ghi nhật ký từng "
        "lệnh làm tay và so với chuẩn “mua ngẫu nhiên cùng SL/TP” trước khi tăng vốn."))
    s.append(Spacer(1, 6))
    s.append(P("Phương pháp: pre-registration (luật và tiêu chí đạt/trượt được khoá trước khi chạy), khoảng tin cậy "
               "bootstrap theo mã, kiểm tra thêm theo ngày, chia TRAIN/TEST theo thời gian. Mã nguồn và số liệu chi "
               "tiết có thể cung cấp khi cần.", "small"))

    def footer(c, d):
        c.saveState()
        c.setFont("Arial", 7.5)
        c.setFillColor(MUTED)
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Trang {d.page}")
        c.drawString(18 * mm, 9 * mm, "Backtest mô hình Liquidity Sweep → Protected Low → Fib 0.71")
        c.restoreState()

    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    print(OUT)


if __name__ == "__main__":
    build()
