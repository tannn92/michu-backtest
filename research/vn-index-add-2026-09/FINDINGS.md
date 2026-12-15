# FINDINGS — `vn-index-add-2026-09`

**Hiệu ứng THÊM/LOẠI khỏi rổ VN30 / VNDIAMOND / VNFINLEAD trên cổ phiếu Việt Nam.**

*Alpha Researcher (fable), Alpha Lab, 2026-09-03. `PREREG.md` đóng băng
`sha256 d70b9c32…82969b` lúc `2026-09-03T07:52:06Z`, **TRƯỚC** mọi phép tính return quanh
event; TEST chạy **MỘT LẦN** (`out_run.txt`, 27 s). Tier-1 / STAGE-1 DISCOVERY — không
tuyên "validated". `index_membership.csv` đã dùng: `sha256 b6c4e34b…09da6c` (174 dòng, 0 GAP).*

---

## VERDICT: **PARKED (FORWARD-TESTABLE)** — 6/8 điều kiện đóng băng ĐẠT, trượt #5 (dose-response) và #7 (DSR)

Không phải KILL: điều kiện #1 (dấu + t vs null) **đạt rõ ràng**, cơ chế được xác nhận bằng
bằng chứng **độc lập với giá** (khối lượng), và mọi battery chống-artifact đều sống.
Không phải PROMISING: pass-bar đòi đủ 8, và **thang liều lượng cắt ngang không tồn tại**.

> **Đây là kết quả DƯƠNG mạnh nhất Lab từng đo trên cổ phiếu VN.** Nhưng nó chưa phải một
> chiến lược: đứng một mình sổ chỉ ra **+1,78%/yr tiền thật** trong khi giữ VN-Index cùng
> kỳ ra **+10,79%/yr** — giá trị của nó là **luật xoay vòng tương đối**, không phải sổ độc lập.

---

## 1. MẪU

| Bước lọc (đóng băng §4) | còn lại |
|---|---|
| `index_membership.csv` | 174 |
| − dòng `GAP-*` | −0 → 174 |
| − symbol không có giá (**PVF**, huỷ NY 2013) | −1 → 173 |
| − thiếu `effective_date` (**VNFINLEAD VND** 2021-04) | −1 → **172** |
| − không lập được control matched (§6) | −3 → **169** |

3 event mất control: **MSB** (VNDIAMOND 2021-05), **SSB**, **OCB** (VNFINLEAD 2021-08) —
đều là ngân hàng vừa niêm yết, **chưa đủ 126 phiên** để tính `mom126`. Mẫu vì thế **mất đúng
loại "mã mới toanh vào rổ"** (xem `DISCLOSURES.md` #2).

**Mẫu look chính: ADD n = 91, 42 cụm.** DROP n = 78, 43 cụm.
Panel: 1.608 mã · 5.636 phiên · 2004-01-05 → 2026-08-28 (`vn_store.py` nguyên bản).
`min_obs` 80% (luật 7b) chỉ cắt **1 event** ở W_run/W_eff và **7 event** ở W_post; L1a **0**.
Không event nào bị chặn vào lệnh vì trần giá (`UNTRADABLE_ENTRY = 0`).

---

## 2. PASS-BAR (nguyên văn §10 PREREG) — chấm cơ học

| # | điều kiện đóng băng | kết quả | |
|---|---|---|:--:|
| 1 | mean BHAR ròng > 0 **và** `t_null(P2) ≥ 2.0` | **+2,21%/lệnh**, t = **+2,99**, p = 0,000 | ✅ |
| 2 | mean ≥ **+1,00%/lệnh** + báo %/yr | **+221 bps/lệnh**; sổ +5,67%/yr (abnormal) | ✅ |
| 3 | cùng dấu 2 nửa, dải chết 0,30% (7e) | H1 **+0,54%** / H2 **+3,04%** — cùng dấu, H1 ngoài dải chết | ✅ |
| 4 | mean > 0 riêng trong kỷ nguyên ETF | **+2,68%** (n=74) | ✅ |
| 5 | tercile dose D1 đơn điệu **hoặc** T3−T1 ≥ +1,0 pp | **+1,59 / +2,76 / +1,59** → T3−T1 = **+0,001 pp** | ❌ |
| 6 | crash-strip top-3 vs **null đã strip** (7g), z ≥ 1,0 | real **+1,56%** vs null-strip −0,81% (sd 0,72) → **z = +3,27** | ✅ |
| 7 | `DSR > 0.95`, n_trials = 20 | SR_hat 0,0451 · sr0 0,0560 · **DSR = 0,240** (PSR vs 0 = 0,998) | ❌ |
| 8 | volratio ≥ 1,30 **và** z ≥ 2 vs null | **E−1: 1,674 · z = +6,03** (E: 1,184 · z = +1,40) | ✅ |

**6/8.** Luật đóng băng: *"Đạt 1 + 2 nhưng trượt 5/6/8 ⇒ PARKED"*; trượt #1 mới là KILL.
⇒ **PARKED**, không có kill-type (đây không phải corpse).

---

## 3. CƠ CHẾ — xác nhận bằng BA bằng chứng độc lập với return của look chính

### 3.1 Bản đồ chuỗi sự kiện (gross, trung bình cấp cụm, vs control matched)

| cửa sổ | phiên | mean | median | % dương |
|---|---|---:|---:|---:|
| `W_pre` [A−20, A−1] | 20 | **+3,22%** | +3,64% | 65% |
| `W_ann` [A, A+2] | 3 | **+2,57%** | +1,91% | 74% |
| **`L1a` [mua close A+1 → bán close E−1]** | ~8 | **+2,61%** | +2,07% | 60% |
| `W_eff` [E−1, E+1] | 3 | −0,15% | −0,32% | 47% |
| `W_post` [E+1, E+20] | 20 | **−2,49%** | −3,79% | 41% |

Đúng hình dạng Harris-Gurel / Shleifer ở thị trường EM: chạy trước → nhảy khi công bố →
tiếp tục chạy tới ngày cơ cấu → **đứng im đúng ngày ETF mua** → **đảo ~30% trong 20 phiên
sau**. `W_post` ròng phí = **−2,89%, t = −2,30, p = 0,015** — đảo chiều **có ý nghĩa thống kê**.

### 3.2 Bằng chứng KHÔNG PHẢI GIÁ: khối lượng đúng phiên cơ cấu

`volratio(E−1) = volume / median(volume[s−65, s−6])`:

| nhóm | E−1 | E |
|---|---:|---:|
| tất cả ADD (n=91) | **1,674** (z **+6,03** vs null) | 1,184 (z +1,40) |
| VN30 (60) | 1,72 | 1,20 |
| VNDIAMOND (15) | **2,08** | 1,09 |
| VNFINLEAD (16) | 1,43 | 1,19 |
| **kỷ nguyên ETF (74)** | **1,77** | 1,18 |
| **tiền-ETF (17)** | **0,92** | 1,19 |

**Đây là số quan trọng nhất của campaign.** Phiên `E−1` = **thứ Sáu ETF cơ cấu** theo đúng
quy tắc HOSE (README `index_membership`), và khối lượng ở đó **cao hơn 67% mức thường** —
trong khi ở **kỷ nguyên tiền-ETF thì KHÔNG có cú spike nào (0,92×)**. Người mua bị ép có
thật, xuất hiện **đúng ngày dự đoán**, và **chỉ xuất hiện sau khi ETF tồn tại**.
VNDIAMOND spike mạnh nhất (2,08×) — hợp lý: rổ 13-19 mã ⇒ trọng số mỗi mã lớn nhất.

### 3.3 Thang liều theo THỜI GIAN có, theo LÁT CẮT NGANG thì KHÔNG

| | mean BHAR ròng | volratio E−1 |
|---|---:|---:|
| tiền-ETF (n=17, 8 cụm) | **+0,21%** *(trong dải chết 7e ⇒ INCONCLUSIVE, không phải "bằng 0")* | 0,92 |
| kỷ nguyên ETF (n=74, 34 cụm) | **+2,68%** | 1,77 |

Cắt ngang thì **không có thang**: dose1 (ETFturn60/ADV60) T1/T2/T3 = **+1,59 / +2,76 /
+1,59%**; dose2 (mcap/ADV60, 2018+) = **+4,00 / −0,12 / +2,12%** = nhiễu thuần.
**Đây là chỗ campaign trượt** (#5) và là lý do verdict không lên PROMISING: nếu tiền thật
sự đến từ *cầu bị ép*, độ lớn PHẢI tỉ lệ với (tiền ETF)/(thanh khoản mã). Nó không.

Hai cách đọc, cả hai đều đứng được với dữ liệu hiện có — **không chọn cách nào**:
1. **Thước đo liều bị hỏng**, không phải cơ chế: `dose1` dùng **turnover thứ cấp của ETF**
   làm proxy AUM (không có số CCQ lưu hành) và **không có trọng số rổ thật** (không có
   free-float) ⇒ proxy thô, đủ để xếp hạng sai. → điều kiện hồi sinh §8.
2. **Cơ chế thật là ANTICIPATION + đám đông theo tin**, không phải đường cầu dốc: ai cũng
   biết ngày và danh sách, dòng tiền đầu cơ vào trước, ETF chỉ là *cái đồng hồ* chứ không
   phải *lực đẩy* — khớp với `W_eff ≈ 0` (đúng ngày ETF mua thì giá đứng im).

### 3.4 Confound momentum — trả lời thẳng

Control matched theo **ngành cứng + log ADV60 + mom126**, nên momentum 6 tháng (đúng tiêu
chí chọn rổ) **đã bị khử**. Bằng chứng: vs VN-Index (B1) hiệu ứng là **+1,24%**, vs control
matched (B2) là **+2,21%** — control **mạnh hơn** chỉ số, hiệu ứng không bị control ăn mất
mà còn lộ rõ hơn.

Còn một khe hở đã khai: **control không match theo momentum 20 ngày**, và `W_pre` = +3,2%.
Nhưng graveyard ghi VN có **1-week reversal −36,3%/yr** và **momentum 12-1 −9,9%/yr**: trên
thị trường này "mã vừa chạy" có kỳ vọng **ÂM**. Một hiệu ứng **dương** sau khi trừ control
matched vì thế **không thể** là momentum ngắn hạn tái xuất hiện — nó ngược dấu với alpha
momentum đã chết trên chính panel này. (Vẫn ghi vào `DISCLOSURES.md` #7.)

---

## 4. BATTERY G2 — không artifact nào sống sót

| kiểm | kết quả | |
|---|---|:--:|
| (a) cost ×1,5 (60 bps) | **+2,01%**, t = +2,99 | sống |
| (b) entry delay +1 phiên | **+1,79%**, t = +2,50 | sống |
| (c) theo nửa | H1 +0,54% (n=34) / H2 +3,04% (n=57) | cùng dấu |
| (c) theo rổ | VN30 **+1,75%** (t=2,17) · VNDIAMOND **+2,24%** (t=1,21) · VNFINLEAD **+4,30%** (t=2,02) | cùng dấu 3/3 |
| (d) crash-strip top-3 **vs null đã strip** (7g) | +1,56% vs −0,81% ⇒ **z = +3,27** | sống |
| (e) bỏ event `date_quality='derived'` | **+2,81%** (n=72) — *mạnh hơn* bản đầy đủ | sống |
| (e) chỉ event có announce từ **bài báo** | **+2,79%** (n=76) | sống |
| (e) bỏ 3 kỳ rổ set-difference | **+2,33%** (n=82) | sống |
| (f) jackknife bỏ từng cụm (42 lần) | min **+1,92%** / max **+2,42%** — **không lần nào đảo dấu** | sống |
| (g) B1 vs B2 | +1,24% vs +2,21%, cùng dấu | sống |
| (h) volume | §3.2 | ✅ |
| (h) khối ngoại | median z = **−0,06** (ADD, n=86) — **không dấu vết dòng ngoại** quanh W_eff | trung tính |
| (i) DSR | **0,240** ❌ | trượt |
| (j) QA-sim (chạy MÙ trước TEST) | MEMBERSHIP 172/172 · NULL t=−0,77 · ORACLE +3,31% (kỳ vọng +3,00%) · LAG-SHIFT đơn điệu · COST đơn điệu · NO-LOOKAHEAD 10,5% | tất cả PASS |

**Khối ngoại:** không tín hiệu — hợp lý, vì AP của ETF nội mua rổ bằng **tiền trong nước**,
không gắn nhãn "nước ngoài". Không mâu thuẫn với §3.2.

**Về DSR 0,240 (ghi để QA soi, KHÔNG để cứu look):** `PSR vs 0 = 0,998` — sổ này **thắng số
0 chắc chắn**; nó thua **sr0 = 0,0560** = "Sharpe kỳ vọng cao nhất khi thử 20 lần". Nhưng 20
"trial" ở đây **không độc lập** — phần lớn là **tập con lồng nhau của cùng một tập event**
(chia nửa, chia rổ, chia tercile), trong khi Bailey-López de Prado giả định trial độc lập ⇒
`var_across_trials` bị thổi phồng ⇒ deflation quá nặng. Đây là **hạn chế của cách tôi khai
n_trials**, không phải bằng chứng alpha giả. **Nhưng bar đóng băng là bar đóng băng**:
#7 = FAIL, verdict giữ nguyên.

**Khoá T+2 (bài học wyckoff-vn):** `L1a − L1b = −0,141%` ⇒ khoá T+2 **LẤY ĐI** 14 bps, không
tạo ra tiền. 8 event bị T+2 đẩy quá E−1; nhóm ADD trong đó (n=3) **−2,30%** vs nhóm bình
thường **+2,44%**. Không có artifact khoá.

---

## 5. VẾ DROP (không có pass-bar giao dịch — VN không cho bán khống)

| cửa sổ | n | mean ròng | t vs P2 | p |
|---|---:|---:|---:|---:|
| `W_run` [A+2, E−1] | 78 | **−1,78%** | −1,91 | 0,025 |
| `W_post` [E+1, E+20] | 75 | −1,13% | −0,79 | 0,230 |

Mã bị loại **giảm trong cửa sổ công bố→hiệu lực** và **KHÔNG bật lại** sau đó (ngược dự đoán
đối xứng ở §2 PREREG). Kết luận thực dụng: **thoát sớm, đừng chờ hồi**.

---

## 6. TIỀN (luật 7h)

Sổ `L1a-book` (EW các vị thế mở đồng thời, tiền mặt khi rỗng), 2012-07-18 → 2026-07-31:

| | |
|---|---|
| % thời gian có vị thế | **6,9%** (241/3.504 phiên) |
| sổ **abnormal** (vs control matched) | **+5,67%/yr** · Sharpe 0,72 · maxDD −19,9% |
| sổ **raw** (tiền thật nếu chỉ chạy sổ này) | **+1,78%/yr** · Sharpe 0,22 |
| **VN-Index mua-và-giữ cùng kỳ** | **+10,79%/yr** · Sharpe 0,65 |
| sổ NULL từ P2 (zero-line luật 7g) | −0,66%/yr (sd 1,97%) ⇒ **z = +3,21** |
| bps/lệnh | **+221 bps** ròng phí 40 bps |
| số lệnh | 91 trong 14 năm ≈ **6,5 lệnh/năm**, tỷ lệ thắng **52,7%** |
| vs VN-Index (B1) = "đổi ETF chỉ số lấy mã ADD" | **+1,24%/lệnh**, sổ **+3,07%/yr**, t = +1,93 |

**Đọc đúng:** con số dùng được là **+5,67%/yr TƯƠNG ĐỐI trên phần vốn được phân bổ** (hoặc
**+3,07%/yr** nếu so với việc giữ chỉ số). Đứng một mình sổ **thua xa** mua-và-giữ chỉ số vì
93% thời gian nằm im. Đây là **luật xoay vòng**, không phải chiến lược độc lập.

---

## 7. CHO CHỦ TÀI KHOẢN (cụ thể)

**Trạng thái: CHƯA ĐƯỢC PHÉP DÙNG BẰNG TIỀN THẬT.** Verdict PARKED — mới Tier-1, chưa qua
QA độc lập (G4), chưa forward-test. Dưới đây là *luật sẽ được kiểm chứng phía trước*, viết
ra để theo dõi, **không phải khuyến nghị giao dịch**.

**Luật (nếu và chỉ nếu sau này được nâng verdict):**
1. **Khi nào mua:** HOSE công bố rổ mới (thường thứ Tư tuần 3 tháng 1/7 cho VN30+VNFINLEAD;
   thứ Hai tuần 3 tháng 4/10 cho VNDIAMOND). Mua **mã ADD** tại **giá đóng cửa phiên KẾ TIẾP
   ngày công bố** — không đuổi giá trong phiên công bố.
2. **Khi nào bán:** **giá đóng cửa phiên thứ Sáu ngay trước ngày hiệu lực** = đúng phiên ETF
   cơ cấu. **Không giữ qua ngày hiệu lực**: 20 phiên sau đó trung bình **−2,9%** (đảo chiều
   có ý nghĩa thống kê).
3. **Cỡ:** sleeve xoay vòng, không phải sổ chính. Kỳ vọng đo được **+2,2%/lệnh**, ~6-7
   lệnh/năm, tỷ lệ thắng chỉ **53%** ⇒ **phải làm đủ nhiều lần mới thấy kỳ vọng**; một lệnh
   xấu −11% là bình thường (tệ nhất: VRE 11/2023 −11,4%). **Không dùng margin.** Không quá
   1/5 danh mục vào một event.
4. **Mã DROP:** đang cầm mã bị loại → **thoát tại/ngay sau công bố**, đừng chờ hồi (−1,8%
   tới ngày hiệu lực, và **không** bật lại sau đó).
5. **Phí đã tính:** 0,4% khứ hồi (0,15% mua + 0,15% bán + 0,1% thuế). T+2 không cản (cửa sổ
   trung vị 8 phiên).

**Lịch kỳ review sắp tới** (suy từ quy tắc HOSE trong README, đã đối chiếu **khớp 4 kỳ gần
nhất** trong dữ liệu — vẫn **phải kiểm lại thông báo thật của HOSE và lịch nghỉ Tết**):

| kỳ | rổ | công bố (dự kiến) | mua (close) | **bán (close) = phiên ETF cơ cấu** | hiệu lực |
|---|---|---|---|---|---|
| 10/2026 | **VNDIAMOND** | T2 **2026-10-19** | 2026-10-20 | **2026-10-30** (T6) | 2026-11-02 |
| 1/2027 | **VN30 + VNFINLEAD** | T4 **2027-01-20** | 2027-01-21 | **2027-01-29** (T6) | 2027-02-01 |
| 4/2027 | **VNDIAMOND** | T2 **2027-04-19** | 2027-04-20 | 2027-04-30 (T6) | 2027-05-03 |

**Việc nên làm ngay ở kỳ 10/2026 — KHÔNG cần bỏ tiền:** ghi lại **khối lượng** của các mã
ADD trong phiên **2026-10-30** so với mức thường. Nếu spike ~1,7-2,1× tái hiện thì cơ chế
còn sống; nếu không thì luật này đã chết và phải rút.

---

## 8. ĐIỀU KIỆN HỒI SINH (cơ học — để PM/QA chấm sau)

| trượt | cần gì để lật |
|---|---|
| **#5 dose-response** | Thay `dose1` (proxy turnover ETF) bằng **AUM thật** (NAV × số CCQ lưu hành theo tháng, từ báo cáo quỹ VFM/SSIAM/MAFM) **và trọng số rổ thật** (free-float HOSE). Chạy **duy nhất** lại tercile dose trên đúng mẫu này, không đụng look nào khác. Nếu đơn điệu ⇒ #5 lật, verdict lên PROMISING. |
| **#7 DSR** | Không lật được bằng backtest (n_trials đã khai, không khai lại). Chỉ lật bằng **forward**: pre-register ngay từ kỳ **10/2026**, tích luỹ ≥ 12 kỳ (~6 năm, ~40 event) rồi chấm lại. |
| **3 event mất control** | Nới `HIST_MIN` cho mã mới niêm yết (mom kể từ ngày niêm yết) = **deviation có lý do**, phải viết PREREG-amend và chạy như một look riêng. |

**Monitor forward $0 (đề xuất PM ghi vào `registry/FORWARD-MONITORS.md`):** mỗi kỳ review ghi
3 số — (i) `volratio(E−1)` của mã ADD, (ii) BHAR ròng [A+1 → E−1] vs control matched,
(iii) BHAR [E+1, E+20]. Không tốn vốn, và chính là dữ liệu cần cho #7.

---

## 9. DEVIATIONS

Không có lệch nào so với `PREREG.md`. Ba ghi chú cài đặt mà PREREG không nói tới (đều quyết
định **trước** khi thấy số, trong lúc smoke):

1. **14 dòng `index_membership_snapshots.csv`** có `effective_date = "2021-04"` (rổ ad-hoc
   VNFINLEAD khi VND chuyển sàn, không rõ ngày) → `errors="coerce"` + drop. Cùng sự kiện đó
   đã bị §4-2b loại khỏi tập event. Ảnh hưởng: chuỗi thành viên VNFINLEAD giữ VND tới
   snapshot kỳ sau; VND không phải control của event nào (nó là mã event).
2. **Ngày mà cả 3 control đều không có return** ⇒ return control = 0 cho ngày đó.
   **Thực tế xảy ra 0 lần** trên toàn bộ cửa sổ L1a (đã in trong `out_run.txt`).
3. Look 03 dùng benchmark B1 (đúng như tên) trên **cùng tập 91 event** với look 01 — để B1
   và B2 so được với nhau trên cùng mẫu.

`forensics.py` / `out_forensics.txt` là chẩn đoán **hậu-TEST**: **không thêm look, không đổi
verdict** (tiền lệ `monthend-overlay-2026-09`). Số ở §3.1, §3.2 (chia nhóm), §4 (T+2), §6
(mức nền VN-Index) đến từ đó.

---

## 10. ARTIFACT

`PREREG.md` + `PREREG.sha256` · `harness.py` · `qa_smoke.py` · `out_smoke.txt` ·
`out_run.txt` (TEST một lần) · `results.csv` (20 look) · `events_used.csv` (169 event) ·
`forensics.py` + `out_forensics.txt` · `DISCLOSURES.md` · file này.

Tái tạo: `python harness.py --mode test --scratch <dir>` (panel cache `<dir>/panel.pkl`
dựng bởi `research/vn-graveyard-transfer-2026-09/vn_store.py`).
