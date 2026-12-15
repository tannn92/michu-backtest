# DELISTING-ANATOMY-2026-08 — FINDINGS (2026-08-30)

**Verdict: NULL / KILL (kill-type 1 zero-info) cho FILTER; PASS cho PHENOMENON.**
Câu trả lời tách đôi, giống hệt cấu trúc của listing-drift ở đầu kia vòng đời:

| Tầng | Verdict | Số quyết định |
|---|---|---|
| Coin sắp chết có decay đo được TRƯỚC ngày delist không? | **CÓ (mô tả)** | median CAR(D−120) = **−32.4%** vs EW top-50, 74% coin âm, n=151 |
| Decay đó có biến thành AVOID-FILTER a-priori được không? | **KHÔNG** | cả 2 biến thể X đều rớt V2; **lift < 1.0x** — filter bắt coin sắp chết ÍT hơn bắt coin sống |

Frozen PREREG: `PREREG.txt` (đóng băng trước mọi phép tính). Harness `anatomy.py` chạy
ĐÚNG MỘT LẦN, log `out_run.txt`, bảng `results.csv` (70 cell frozen + 8 dòng POSTHOC).
QA triển khai + số base-rate: `verify.py` / `out_verify.txt`. Không thêm threshold, không
thêm biến thể sau khi thấy số. **Không có pnl/Sharpe/DSR** — đây là filter hygiene, không
phải strategy (PREREG §8), và ta pre-commit KHÔNG đề xuất chân short trong mọi kịch bản.

---

## 0. Mẫu — n delisting cả hai panel

**Panel Binance 684 (survivorship-free)** — `load_panel` giữ 678 symbol (6 file rớt vì
< 60 bar thật), 2545 ngày lịch, 2019-09-08 → **2026-08-26** (bar thật cuối).

| Buffer (last real bar ≤ end − buffer) | n delisted |
|---|---|
| 7d | 158 |
| **30d (PRIMARY, frozen)** | **151** |
| 60d | 148 |

- 151 delisted / 527 survivor / 678 total. Delist-date 2020-10-09 → 2026-07-02.
- Theo năm: `{2020: 1, 2021: 1, 2022: 14, 2023: 3, 2024: 30, 2025: 47, 2026: 55}` —
  **2/3 số delisting nằm ở 2024-2026**, Binance dọn đuôi dài ngày càng nhanh.
- **Đối chiếu trung thực:** listing-drift báo 146 trên panel này; ta đếm **151** ở buffer
  30d (**+5**). Không reconcile — chênh nằm ở định nghĩa buffer (ta 30d) và ở 6 symbol
  bị `load_panel` loại. Ở buffer 60d ta được 148, gần 146 nhất.

**Panel HL-native (176 coin, 2023-02-26 → 2026-08-30): n delisting = 0** ở CẢ buffer 7d
và 30d — mọi coin đều có bar trong 7 ngày gần nhất.

> ⚠️ **Đây KHÔNG phải fact về thị trường, mà là lỗ hổng survivorship của panel.** Universe
> của panel HL được liệt kê từ `data_store/funding/hyperliquid/` (176 thư mục coin), tức
> chỉ những coin ĐANG có funding history fetch được. Coin đã bị delist khỏi HL **không bao
> giờ lọt vào panel**. Kết luận đúng: *panel HL hiện tại không quan sát được delisting và
> không dùng được cho bất kỳ nghiên cứu vòng đời nào.* → **việc của Data** (mục 6).

---

## 1. PART A — GIẢI PHẪU DECAY (mô tả, 12 cell, không pass/fail)

Excess = ret_coin − ret_EW-top-50-PIT; ngày gap loại khỏi tổng (PREREG §11.4).

**A1 — CAR luỹ kế cửa sổ trailing (D−k, D], median qua 151 coin**

| Cửa sổ | n | median | mean | p25 | p75 | % âm |
|---|---|---|---|---|---|---|
| (D−120, D] | 151 | **−32.4%** | −27.2% | −76.1% | +2.5% | 74% |
| (D−60, D] | 151 | −19.1% | −18.1% | −59.8% | +6.2% | 68% |
| (D−30, D] | 151 | −16.9% | −18.8% | −56.7% | +2.3% | 70% |
| (D−10, D] | 151 | −14.2% | −16.6% | −46.0% | +3.1% | 73% |

**A2 — CAR theo đoạn KHÔNG chồng lấn (cửa sổ sớm không bị nhiễm bởi cơn hấp hối)**

| Đoạn | n | median | % âm | bps/ngày |
|---|---|---|---|---|
| (D−120, D−60] | 150 | −9.0% | 66% | −15 |
| (D−60, D−30] | 151 | −2.7% | 60% | −9 |
| (D−30, D−10] | 151 | −5.1% | 63% | −26 |
| **(D−10, D]** | 151 | **−14.2%** | 73% | **−142** |

**Hình dạng cái chết:** rỉ máu chậm ở 120→60 ngày (−15 bps/ngày, ~2× mức nền của một
coin-day bất kỳ là −7 bps/ngày, xem B5), **lặng đi ở 60→30 ngày**, rồi sụp gần như toàn
bộ trong **10 ngày cuối** (−142 bps/ngày; median đoạn cuối = 44% của median CAR120, tức
~8% thời gian gánh gần một nửa mức bleed điển hình — tỷ số của hai median, không phải
phân rã cộng tính).
Nói cách khác: phần decay có thể hành động sớm thì yếu, phần mạnh thì đến quá muộn.

**A3 — Excess gộp lãi (thứ cấp, không cấp verdict):** −42.4% / −31.0% / −24.4% / −18.2%
tại 120/60/30/10 ngày. Cùng dấu, lớn hơn CAR số học như dự kiến ở các cú giảm sâu.

**A4 — Suy giảm volume: ADV20(t) / ADV20(t−120d), median**

| Điểm đo | n | median | p25 | p75 | % dưới 0.5× |
|---|---|---|---|---|---|
| D−120 | 115 | 0.73× | 0.35× | 1.76× | 43% |
| D−60 | 129 | 0.61× | 0.34× | 1.55× | 40% |
| D−30 | 137 | 0.72× | 0.26× | 1.33× | 39% |
| D−10 | 140 | 0.67× | 0.31× | 1.43× | 41% |

**Volume đã chết từ TRƯỚC D−120 và gần như KHÔNG suy thêm** khi tiến tới D (0.73× →
0.67×, và tỷ lệ "dưới 0.5×" đứng yên 43%→41%). Đây là manh mối đầu tiên báo trước cái
chết của filter: tại thời điểm quan sát được, coin đã ở trạng thái thấp-tĩnh, không có
đường dốc để bắt.

**B7 — Filter này có liên quan gì tới sổ của michu không?** 75/151 (**50%**) coin đã
delist từng là thành viên PIT top-50; nhưng chỉ **36/151 (24%)** còn là thành viên trong
vòng 180 ngày trước khi chết. Tức đa số chết sau khi đã rơi khỏi universe giao dịch.

---

## 2. PART B — FILTER: distress_X(t) = ADV20(t) < X% × PEAK180(t)

Quy ước dấu: **UNDERPERF = median(unflagged) − median(flagged)**. Dương = bị-flag thì tệ
hơn (ủng hộ filter). **Âm = coin bị flag lại chạy TỐT hơn.**

| Cell | X = 10% | X = 20% |
|---|---|---|
| **B1 hit-rate (≥30d lead)** | 108/122 = **88.5%** | 118/122 = **96.7%** |
| B1 coverage (không tính được) | 29/151 coin (<200 bar thật trước D−30) | như trên |
| **B2 lead time** (median first-flag → D) | **400 ngày** (p25 257, p75 762) | 459 ngày (p25 283, p75 907) |
| **B3 false-positive, ALL-PANEL** | **22.36%** của 408,023 survivor coin-day | **44.16%** |
| **B4 false-positive, PIT top-50** | 3.32% của 93,721 member-day | 16.84% |
| **B5 underperf FULL (ALL-PANEL, primary)** | **−0.91pp** (flagged −1.18% vs unflagged −2.09%) | **−0.35pp** (−1.70% vs −2.05%) |
| B5 2020-2023 | −0.49pp | −0.57pp |
| B5 2024+ | −1.02pp | −0.22pp |
| B6 underperf FULL (MEMBERS, secondary) | +0.97pp (−3.46% vs −2.48%) | +0.84pp |
| B6 2020-2023 / 2024+ | +0.31pp / +1.95pp | +0.55pp / +1.19pp |

**VERDICT theo luật đóng băng §9:**
- V1 (hit-rate ≥ 60%): **PASS** cả hai X (88.5%, 96.7%).
- V2 (≥ 2pp/30d ở CẢ HAI nửa, pool primary): **FAIL** cả hai X — và fail **ngược dấu**
  (−0.49/−1.02 và −0.57/−0.22). ⇒ **NULL cho cả X=10% và X=20%.**
- Pool thứ cấp MEMBERS có đúng dấu nhưng vẫn rớt bar 2pp ở nửa 2020-2023
  (+0.31pp / +0.55pp). Theo kỷ luật lab, **không được cứu** — xem mục 5.

---

## 3. TẠI SAO NÓ CHẾT — cơ chế (số POSTHOC, `out_verify.txt`)

**V1 pass là ẢO GIÁC BASE-RATE. Đúng thống kê phải là LIFT, và lift < 1.0×:**

| | X = 10% | X = 20% |
|---|---|---|
| Tỷ lệ coin-day bị flag: **delisted (trước D−30)** | 18.8% | 40.4% |
| Tỷ lệ coin-day bị flag: **survivor** | 22.4% | 44.2% |
| **LIFT (coin-day)** | **0.84×** | **0.92×** |
| Coin từng bị flag (≥200 bar): delisted | 88.5% (n=122) | 96.7% |
| Coin từng bị flag (≥200 bar): survivor | 95.0% (n=498) | 99.6% |
| **LIFT (coin-level)** | **0.93×** | **0.97×** |

**Filter bắt coin sắp chết ÍT hơn bắt coin đang sống.** Hit-rate 88.5% "ấn tượng" chỉ vì
filter bắt gần như TẤT CẢ MỌI THỨ: **492/527 (93%) survivor** cũng từng bị flag ở X=10%,
515/527 (98%) ở X=20%. Một coin sống điển hình dành **33.8% số ngày của chính nó** trong
trạng thái "distress" (p90 = 73.2%); độ dài một chuỗi flag median chỉ 19 ngày.

**Cơ chế của lỗi (không dự đoán được trước, nhưng giải thích trọn vẹn):** chuẩn hoá
ADV20 theo **đỉnh 180d của CHÍNH NÓ** đo *hype-decay*, không đo *cái chết*. Một coin khoẻ
có một cú spike volume rồi mean-revert 10× sẽ nằm dưới 10% đỉnh của nó suốt nhiều tháng;
một coin đã hấp hối từ lâu có ADV20 ≈ đỉnh-180d của nó (cả hai đều bé tí) nên **KHÔNG bị
flag**. Đây chính xác là những gì A4 báo trước: volume của coin sắp chết đã phẳng-và-thấp
từ trước D−120, nên self-relative ratio không còn dốc để bắt. Tự-chuẩn-hoá triệt tiêu tín
hiệu; muốn bắt cái chết phải dùng ADV **tuyệt đối** hoặc ADV **tương đối với cross-section**
— nhưng cả hai đã nằm trong nghĩa địa (Amihud kill-type 4, ADV-rank/attention kill-type 1).

**Kinh tế học zero-info (failure mode F2 đã pre-declare):** ngay cả trước khi tính lift,
forward-30d của nhóm bị flag *không hề tệ hơn*: median −1.18% vs −2.09% (X=10, ALL-PANEL).
Trạng thái "volume distress" đã được định giá đủ — coin đã ở giá xác-sống, drift tiếp theo
không lệch so với phần còn lại của đuôi dài.

**Đuôi phải lại xuất hiện (bài học listing-drift lặp lại):** median nhóm flagged là −1.18%
nhưng **mean là +3.34%** (vs unflagged mean +1.35%). Nhóm hấp hối có đuôi phải BÉO HƠN —
zombie hồi sinh/squeeze. Đây là bằng chứng độc lập nữa cho việc **không bao giờ short rổ
này**, và là lý do PREREG §3 đã pre-commit không đề xuất chân short.

---

## 4. BATTERY CONFOUND (C1-C3)

- **C1 — trùng với coin-age <120d: KHÔNG.** Chỉ **3.3%** (X=10) / 2.7% (X=20) số coin-day
  bị flag đồng thời là age<120d. Bỏ hẳn coin trẻ, kinh tế học không đổi: underperf
  −0.87pp (X=10) / −0.32pp (X=20). Hai filter **orthogonal** — nhưng vô nghĩa vì cái mới
  không có nội dung. Filter coin-age <120d **giữ nguyên hiệu lực**, không bị đụng chạm.
- **C2 — momentum-in-disguise: KHÔNG (và không cứu được).** Trong cả 3 tercile trailing-60d
  return, nhóm flagged vẫn *không* tệ hơn: X=10 → −1.03 / −0.35 / −1.54pp; X=20 → −0.31 /
  −0.02 / −0.72pp. Vậy đây **không phải** "dump-continues" đội lốt; nó đơn giản là zero-info.
- **C3 — phase (halving band): không có story phase-local.** Dấu đảo lung tung và các ô
  ủng hộ filter đều là ô n bé: X=10 cho H06-18@2020 −8.23pp (n=384) và H18-24@2020 −6.54pp
  (n=1,325) đều NGƯỢC hướng filter, trong khi H24-36@2020 +1.99pp thì thuận. Không ô nào
  đủ lớn + ổn định để mở nhánh FORWARD-ONLY.
- **C4 — HL transfer: BLOCKED-DATA.** n=0 delisting (lý do ở mục 0), CAR table không tính
  (đúng luật PREREG C4: chỉ tính nếu n ≥ 20).

---

## 5. ĐIỀU KHÔNG ĐƯỢC CỨU (ghi lại để không ai đào lên sai)

Trên pool MEMBERS (PIT top-50) dấu ĐÚNG hướng filter: flagged thua unflagged +0.97pp/30d
(X=10, full), +1.95pp ở 2024+, FP chỉ 3.32% member-day. Trông "gần đạt". **Vẫn là NULL**, vì:
1. Luật đóng băng §9 dùng pool PRIMARY = ALL-PANEL, nơi dấu NGƯỢC.
2. Ngay trên chính pool MEMBERS nó vẫn rớt bar 2pp ở nửa 2020-2023 (+0.31pp).
3. n danh nghĩa 3,484 member-day là **ảo**: cửa sổ 30 ngày chồng lấn + tương quan
   cross-section ⇒ số block độc lập nhỏ hơn ~30×. **Không tuyên bố significance nào.**
4. Lift coin-level < 1 vẫn áp dụng: cùng một filter, cùng một cơ chế hỏng.
Muốn mở lại: **PREREG MỚI** lấy tiểu quần thể top-50 làm trung tâm, thiết kế quanh
LIFT/base-rate ngay từ đầu, và dùng ADV tuyệt đối hay ADV-rank cross-sectional (phải đối
chất trước với xác Amihud + ADV-rank/attention).

---

## 6. TÀI SẢN TÁI SỬ DỤNG + VIỆC CHO DATA

1. **Fact vòng đời (dùng được ngay, mô tả):** coin bị delist mất median −32.4% vs
   EW-top-50 trong 120 ngày cuối, 44% trong đó dồn vào 10 ngày chót; 50% từng ở top-50
   nhưng chỉ 24% còn ở đó khi chết. Sổ long alt nào cũng nên biết con số này — nhưng nó
   là *ex post*, không phải tín hiệu.
2. **Bài học phương pháp (đắt nhất, đề nghị đưa vào PREREG-CHECKLIST):** *mọi claim
   hit-rate BẮT BUỘC phải kèm base-rate của nhóm chứng và LIFT.* Hit-rate 88.5% ở đây
   pass gate V1 đã đóng băng trong khi filter thực chất **phản tác dụng** (lift 0.84×).
   Nếu PREREG không có bước forward-return (V2) thì campaign này đã ra kết luận SAI.
3. **Việc Data (blocker thật):** panel HL hiện không có coin đã delist ⇒ mù vòng đời và
   **sẽ bơm survivorship bias vào mọi campaign HL-native tương lai**, không chỉ campaign
   này. Cần enumerate universe HL từ nguồn lịch sử (archive `meta`/universe theo thời
   gian), không phải từ thư mục funding hiện hành.
4. `anatomy.py` tái dùng được cho mọi event-study "ngày D + đo ngược": CAR nested/segment,
   truncation-at-delist đúng ngữ nghĩa force-close (QA khớp chính xác trên 4 coin, gồm
   LUNAUSDT fwd30 = −241.6% ở D−5).

---

## 7. DÒNG CHO REGISTRY

**GRAVEYARD.md:**

| Corpse | Kill-type | Chết vì | Hồi sinh khi | Nguồn |
|---|---|---|---|---|
| Pre-delisting distress AVOID-filter (ADV20 < X% đỉnh-180d, X∈{10,20}) | 1 (zero-info, **base-rate/no-lift**) | Hit-rate 88.5%/96.7% là ảo giác base-rate: 93-98% coin SỐNG cũng bị flag ⇒ **lift 0.84×/0.92× (<1) — bắt coin chết ít hơn coin sống**; forward-30d nhóm flagged KHÔNG tệ hơn (−0.91pp sai dấu ở pool primary); tự-chuẩn-hoá theo đỉnh của chính nó đo hype-decay chứ không đo cái chết | KHÔNG với dạng self-relative. Dạng ADV tuyệt đối/cross-sectional phải đối chất với xác Amihud + ADV-rank trước, bằng PREREG mới có LIFT là gate hạng nhất | `delisting-anatomy-2026-08/FINDINGS.md` |

**ALPHA-INDEX.md:**

| Campaign | Look | Kết quả | Trạng thái |
|---|---|---|---|
| delisting-anatomy | 30 cell (12 mô tả + 12 quyết định + 6 confound/hỗ trợ) | **0/2 KILL** filter (V1 pass là base-rate ảo, lift <1×); **PASS mô tả**: 151 delisting, CAR(D−120) median −32.4%, 44% dồn vào 10 ngày cuối; coin-age<120d không bị đụng (overlap 3.3%); **HL panel n=0 delisting = lỗ survivorship của panel → việc Data** | ĐÓNG 2026-08-30 |
