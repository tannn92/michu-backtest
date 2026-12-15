# FINDINGS — `vn-foreign-index-add-2026-09`

**Cầu mua BỊ ÉP của ETF NƯỚC NGOÀI quanh kỳ cơ cấu FTSE Vietnam / MarketVector Vietnam /
MSCI Frontier trên cổ phiếu VN.**

*Alpha Researcher (Opus 5), Alpha Lab, 2026-09-05. `PREREG.md` đóng băng
`sha256 2ba3b0c0…4a0b68` lúc `2026-09-05T06:19:26Z`, **TRƯỚC** mọi phép tính return quanh
event; TEST chạy **MỘT LẦN** (`out_run.txt`, 100 s). Tier-1 / STAGE-1 DISCOVERY — không
tuyên "validated". `foreign_index_events.csv` đã dùng: `sha256 d6eebcde…4aed6`.*

---

## HEADLINE

> **Người mua bị ép CÓ THẬT, đo được rõ hơn bất kỳ campaign VN nào trước đây — và vẫn
> KHÔNG trả tiền.** Phiên cơ cấu của ETF ngoại có khối lượng **1,83× mức thường
> (z = +8,13)** và khối ngoại mua ròng **z = +2,37** đúng cửa sổ đó; nhưng mua mã ADD tại
> đóng cửa phiên giao dịch đầu sau công bố rồi bán tại đóng cửa phiên cơ cấu cho
> **−1,30%/lệnh ròng phí (t vs null = −1,19, n = 99 / 33 cụm)**, sổ **−4,04%/yr** trong khi
> VN-Index cùng kỳ **+12,07%/yr**. Toàn bộ phần thưởng nằm trong **một phiên duy nhất**
> (phiên đầu tiên sau công bố, abnormal **+1,88%**) mà luật mua-tại-close **không bao giờ
> chạm tới**.

## VERDICT: **KILL — kill-type 5 (self-gating) + 1 (zero-info trên chân tradable)**

2/8 điều kiện đóng băng. Trượt #1 ⇒ luật đóng băng nói KILL.

Ánh xạ về failure-mode đã khai TRƯỚC ở PREREG §15:
- **(ii) anticipation / self-gating → kill-type 5**: `W_pre` +2,24%, `W_ann` +1,96%,
  `L1a` −0,90% gross. Phần tradable **rỗng** vì tin đã vào giá trong đúng phiên công bố.
- **(v) zero-info → kill-type 1** trên chính chân tradable: gross −0,90%, ròng −1,30%,
  không phân biệt được với null (t −1,19).
- **(viii) tin chứ không phải cầu → đổi nhãn**: nhóm **KHÔNG có ETF nào bám**
  (FTSE All-Share) lại **+1,62%** so với nhóm có ETF **−1,30%** ⇒ cấm gọi đây là hiệu ứng
  forced-flow (điều kiện #4 không những trượt mà còn **đảo dấu**).

**Không phải PARKED**: #1 và #2 đều trượt, và không có điều kiện hồi sinh nào giải được
bằng dữ liệu tốt hơn — dose tốt hơn cũng không cứu được một dấu ÂM ở mọi tercile.

---

## 1. MẪU

| Bước lọc (PREREG §4) | còn lại |
|---|---|
| `foreign_index_events.csv` | 1.136 dòng |
| − `confidence=forecast` (tách ra cho look S7) | −559 → 577 |
| − `FTSE_VIETNAM_30` (phi-PIT, §3a-1) | −16 → 561 |
| − symbol không có giá / thiếu ngày | −4 |
| − sự kiện tương lai hoặc ngoài panel | −24 |
| − khử trùng FTSE×MV cùng phiên cơ cấu (§4-8) | −9 |
| + 168 event nội của cha (chỉ cho look S8) + 148 dòng forecast | |
| **tổng dòng vào harness** | **751** · `ok` = 708 · `NO_CONTROL` = 43 |

**Mẫu look CHÍNH: ADD của FTSE_VIETNAM ∪ MV_VIETNAM, n = 99, 33 cụm** (FTSE 44 · MV 50 ·
cả hai 5). Panel: 1.608 mã · 4.351 phiên · 2009-01-02 → **2026-08-28**.
Cửa sổ nắm giữ: FTSE median **10 phiên**, MV **5 phiên**, MSCI **13 phiên**.
Data gate: ADD PIT FTSE 56 ✅ · MV 61 ✅ · bar cuối 2026-08-28 ✅ · 33 cụm ≥ 15 ✅.

**POWER:** MDE tại t=2 tính trước = +1,51%/lệnh; sd null P2 thực tế = 0,816% ⇒ **CI 95% của
ước lượng = [−2,90%, +0,30%]**. Hiệu ứng của campaign cha (+2,21%) và hiệu ứng nội đo lại
trên chính pipeline này (+2,27% giai đoạn 2016+) **nằm ngoài khoảng tin cậy** ⇒ đây **không
phải** kill vì thiếu power; mẫu đủ sức loại một hiệu ứng cỡ đó.

---

## 2. PASS-BAR (nguyên văn §10 PREREG) — chấm cơ học (`verdict.json`)

| # | điều kiện đóng băng | kết quả | |
|---|---|---|:--:|
| 1 | mean BHAR ròng > 0 **và** `t_null(P2) ≥ 2,0` | **−1,30%/lệnh**, t = **−1,19**, p = 0,105 | ❌ |
| 2 | mean ≥ +1,00%/lệnh + báo %/yr | **−130 bps/lệnh**; sổ **−4,04%/yr** | ❌ |
| 3 | cùng dấu 2 nửa (dải chết 0,30%) | H1 −1,80% / H2 −0,88% — cùng dấu (cùng **ÂM**) | ✅ |
| 4 | **placebo cơ chế**: chính > "All-Share-only" (không ETF) | chính **−1,30%** vs All-Share-only **+1,62%** → **ĐẢO** | ❌ |
| 5 | dose-response đơn điệu hoặc T3−T1 ≥ +1,0 pp | T1/T2/T3 = **−0,37 / −0,12 / −0,53%** (n=50) | ❌ |
| 6 | crash-strip top-3 vs **null đã strip** (7g), z ≥ 1,0 | real −1,80% vs null-strip −0,90% → **z = −1,18** | ❌ |
| 7 | `DSR > 0,95` | **DSR = 0,001** (n=6, luật 7j) · 0,000 (n=10) · PSR vs 0 = 0,114 | ❌ |
| 8 | volratio(phiên cơ cấu) ≥ 1,30 **và** z ≥ 2 | **1,829 · z = +8,13** | ✅ |

**2/8 · POWER = OK · VERDICT = KILL.**
Hai điều kiện ĐẠT nói đúng câu chuyện: hiệu ứng **nhất quán ÂM** ở cả hai nửa (#3), và
**cơ chế vật lý có thật** (#8). Cái chết nằm ở chỗ hai thứ đó không gặp nhau.

---

## 3. BA CÂU NỘI DUNG

**Câu 1 — Cơ chế có, tiền không.** Đây là lần đầu Lab đo được cầu bị ép trên VN một cách
không thể chối cãi: khối lượng phiên cơ cấu = **1,83× nền 60 phiên** (z +8,13 so với null
cluster-preserving), **chỉ** ở hai chỉ số có ETF bám (All-Share không ETF: 0,95×;
MSCI_FRONTIER: 0,96×), và khối ngoại mua ròng đúng cửa sổ đó (median z **+2,37** so với nền
±250 phiên của chính mã). Giá trong phiên đó **−0,45%** và phiên kế **−1,04%**. Nói cách
khác: **quỹ ngoại mua thật, ở ATC, và bên bán VN nuốt trọn cú mua mà không đòi thêm giá** —
đường cung ở phiên ATC của HOSE **co giãn**, đúng ngược với điều kiện cần của Shleifer.
Điều này **bác bỏ lời giải thích "kích thước"** mà `vn-etf-flow` để lại: quỹ đủ lớn để làm
gấp rưỡi khối lượng cả phiên vẫn không đẩy được giá.

**Câu 2 — Toàn bộ phần thưởng nằm trong một phiên không mua được.** Hồ sơ AR theo phiên
(`out_forensics.txt` §2): quanh phiên tradable đầu `sF`, abnormal = **+1,88% đúng ngày 0**,
rồi +0,13 / −0,04 / −0,25 / +0,04 / −0,08 / −0,25% các phiên sau. Phân rã phiên đó: **gap
qua đêm +1,14%** + **trong phiên +0,52%**. Luật của campaign (mua tại **close** của `sF`,
đúng như cha) đứng **sau** cả +1,88% đó. Không có bàn tay nhanh nào cứu được: bracket 7i
"mua OPEN(sF) → bán OPEN(sR)" cũng **−0,41%**, và đầu dưới ADVERSE **−4,31%**. Với FTSE tin
ra tối thứ Sáu (sau ATC) và MV rạng sáng thứ Bảy, **không ai** mua được trước cú gap.

**Câu 3 — Không phải lỗi pipeline: chính pipeline này tái tạo kết quả DƯƠNG của cha.**
Chạy đúng harness/control/phí/cụm này trên **168 event NỘI** (VN30/VNDIAMOND/VNFINLEAD của
campaign cha): **+1,81%/lệnh ròng, n=90/37 cụm** (cha công bố +2,21%; chênh do §17-1 pool
control + panel cắt + cụm khác), và **+2,27%/lệnh nếu giới hạn 2016+ = đúng kỷ nguyên của
mẫu ngoại** (n=74/30). **Cùng máy, cùng năm, cùng phí: chỉ số NỘI +2,27%, chỉ số NGOẠI
−1,30%.** Khác biệt 3,6 pp và ngược dấu ⇒ hiệu ứng index-add **không chuyển giao** từ rổ
nội sang rổ ngoại. Giả thuyết khác biệt hợp lý nhất (chưa test, để lại làm lead): rổ nội
công bố **danh sách + trọng số** cùng lúc và ETF nội replicate **full**, còn FTSE/MV thay
đổi trên rổ mà **XFVT/VNM đã nắm phần lớn large-cap** nên "mã mới" chỉ nhận một lát nhỏ; và
mã vào rổ ngoại là large-cap thanh khoản, cú mua so với ADV nhỏ hơn nhiều so với mid-cap
VN30/VNDIAMOND.

---

## 4. BẢNG THEO CHỈ SỐ (BHAR ròng phí, de-clustered, vs control matched)

| look | n | cụm | mean ròng | median | t vs null P2 | p | sổ %/yr |
|---|---:|---:|---:|---:|---:|---:|---:|
| **P — ADD FTSE_VIETNAM ∪ MV_VIETNAM (CHÍNH)** | 99 | 33 | **−1,30%** | +0,17% | **−1,19** | 0,105 | −4,04% |
| S1 — ADD chỉ FTSE_VIETNAM | 49 | 28 | −0,35% *(dải chết)* | +0,24% | −0,08 | 0,485 | −1,68% |
| S2 — ADD chỉ MV_VIETNAM | 55 | 25 | −1,48% | −0,50% | −1,34 | 0,095 | −3,87% |
| S3 — ADD FTSE_VIETNAM_ALLSHARE | 79 | 31 | +0,65% | −0,67% | +0,79 | 0,220 | +1,71% |
| **S3b — ADD "chỉ All-Share" (KHÔNG có ETF)** | 66 | 29 | **+1,62%** | −0,02% | +1,71 | 0,045 | +4,44% |
| S4 — ADD MSCI_FRONTIER | 63 | 20 | +1,27% | +1,21% | +0,95 | 0,160 | +3,12% |
| **S5 — DROP FTSE ∪ MV, cửa sổ công bố→cơ cấu** | 69 | 28 | **−3,07%** | −2,54% | **−2,64** | 0,000 | −8,53% |
| S6 — W_post ADD [E+1, E+20] | 99 | 33 | −1,62% | −1,85% | −1,40 | 0,080 | −6,76% |
| S7 — forecast-entry (mua theo **dự báo CTCK**) | 146 | 40 | −0,91% | −1,26% | −1,02 | 0,130 | −5,70% |
| S8 — pooled với 168 event nội của cha | 189 | 44 | −0,25% | +0,66% | −0,04 | 0,485 | +1,41% |
| D5 — W_pre [sF−20, sF−1] *(chẩn đoán)* | 99 | 33 | +1,84% | +2,58% | +1,25 | 0,075 | — |
| D6 — W_ann [sF, sF+2] *(KHÔNG mua được)* | 99 | 33 | **+1,56%** | +1,36% | **+3,95** | 0,000 | — |
| D7 — W_eff [sR, sR+2] *(chẩn đoán)* | 99 | 33 | **−1,92%** | −1,29% | **−2,89** | 0,000 | — |
| D8 — W_post DROP | 69 | 28 | −3,54% | −3,05% | −1,73 | 0,050 | — |

**Đọc bảng:** look duy nhất có `|t| ≥ 2` **và** dấu đúng theo dự đoán đóng băng là **D6**
(phản ứng công bố — không mua được) và **D7** (giá **giảm** quanh phiên cơ cấu — ngược
Shleifer). Chân giao dịch được thì âm ở mọi cách cắt.

### Bản đồ chuỗi sự kiện (GROSS, `out_forensics.txt` §1)

| nhóm | n | W_pre | W_ann | L1a | W_eff | W_post |
|---|---:|---:|---:|---:|---:|---:|
| **ADD FTSE∪MV** | 99 | **+2,24%** | **+1,96%** | **−0,90%** | −1,52% | −1,22% |
| ADD "chỉ All-Share" (không ETF) | 66 | +0,24% | +0,35% | **+2,02%** | −0,21% | +0,08% |
| ADD MSCI_FRONTIER | 63 | −2,44% | +1,84% | +1,67% | −0,72% | −3,88% |
| **ADD NỘI (mẫu của cha, cùng pipeline)** | 90 | +2,18% | +2,34% | **+2,21%** | −0,72% | −4,18% |
| DROP FTSE∪MV | 69 | −2,13% | −3,35% | **−2,67%** | −0,34% | −3,14% |

Hai dòng in đậm cạnh nhau là toàn bộ câu chuyện: **cùng hình dạng trước công bố
(+2,2%), cùng cú nhảy công bố (+2,0 vs +2,3%), nhưng phần SAU công bố thì nội +2,21% còn
ngoại −0,90%.**

---

## 5. VOLUME FINGERPRINT (bằng chứng cơ chế, độc lập với giá)

`volratio(s) = volume(s) / median(volume[s−65, s−6])`, median cấp event:

| nhóm | −3 | −2 | −1 | **phiên cơ cấu (0)** | +1 | +2 |
|---|---:|---:|---:|---:|---:|---:|
| **ADD FTSE∪MV** | 1,18 | 1,05 | 0,91 | **1,83** (z **+8,13**) | 1,17 | 0,99 |
| ADD "chỉ All-Share" (không ETF) | 0,93 | 0,99 | 0,91 | **0,95** | 1,01 | 0,95 |
| ADD MSCI_FRONTIER | 0,82 | 1,01 | 0,82 | **0,96** | 0,93 | 1,04 |
| ADD NỘI (cha, cùng pipeline) | 1,10 | 0,93 | 1,19 | **1,68** | 1,18 | 0,97 |

Theo nửa: H1 (<2021-07) **2,04×**, H2 **1,75×** — có ở cả hai. Theo chỉ số: FTSE 1,56×,
MV 1,84×, mã vào **cả hai** cùng kỳ **3,15×** (đúng liều gấp đôi). Phiên hiệu lực (E) chỉ
1,17× ⇒ tiền vào đúng phiên `rebalance_session`, y như quy tắc quỹ.
Khối ngoại (§12h): ADD median `net_val(W_eff)/ADV60` = **+0,678** với **z = +2,37**;
DROP **−1,952**, z −1,92.

**Đây là bằng chứng cơ chế mạnh nhất Lab từng đo trên VN** — và nó **không đi kèm tiền**.
So sánh trực tiếp: MSCI_FRONTIER **không** có spike (0,96×) nhưng L1a **+1,27%**;
FTSE∪MV có spike 1,83× nhưng L1a **−1,30%**. Tương quan giữa "có người mua bị ép" và "kiếm
được tiền" trong mẫu này là **âm**.

---

## 6. LOOK FORECAST (chân front-running, S7)

Danh sách **dự báo của CTCK** (SSI/BSC/MAS…, 559 dòng `confidence=forecast`, khử trùng còn
148 dùng được) đăng trung bình 2-3 tuần trước công bố. Luật PIT: mua đóng cửa phiên **sau
bài dự báo**, bán đóng cửa phiên cơ cấu (nắm median **17 phiên**).

**Kết quả: −0,91%/lệnh ròng, n=146/40 cụm, t = −1,02.** Volratio phiên cơ cấu của nhóm này
1,41× (vẫn thấy cầu ép, vì phần lớn dự báo đúng).
⇒ **Chạy trước đám đông cũng không cứu được.** Cửa sổ dài hơn chỉ mang thêm rủi ro thị
trường, không mang thêm alpha. Chân "anticipation" — thứ duy nhất còn có thể biện hộ cho
verdict tốt hơn — cũng âm.

Ghi thêm cho người dùng tay: kỳ FTSE 2026-09 là ví dụ sống — hàng loạt mã chứng khoán được
CTCK dự báo vào rổ (BSI/CTS/DSE/FTS/MBS/ORS/SHS/TVS/VDS/VFS…), FTSE thực tế thêm **MCH,
TCX, VPL**. Dự báo và kết quả gần như **không giao nhau**.

---

## 7. DOSE (mở ngỏ #1 của cha — trả lời được một nửa)

`dose1 = AUM_VNM × FX × w_hat / ADV60`, `w_hat` = ff-mcap của mã / ff-mcap rổ VN30 PIT
(proxy đã khai §7). AUM VNM thật, ngày cuối **522,2 triệu USD**.

| | T1 (liều thấp) | T2 | T3 (liều cao) |
|---|---:|---:|---:|
| `dose1` (AUM × trọng số / ADV) | −0,37% (n=17) | −0,12% (n=17) | **−0,53%** (n=16) |
| `dose0` (AUM / ADV, bỏ trọng số) | −2,81% (n=19) | +0,40% (n=18) | −1,00% (n=18) |

**Coverage trung thực:** dose chỉ đo được cho **50/99** event của look chính — chỉ sự kiện
có MV trong nhãn (AUM VNM thật) **và** từ 2018 (số CP lưu hành `financials` bắt đầu 2018Q1).
**44 event FTSE không có dose**: AUM XFVT (Xtrackers) **không có nguồn trong kho** → khai
`BLOCKED-DATA`, **không bịa hằng số**. `FTSE_VIETNAM_30` (rổ Fubon 00885, quỹ lớn nhất) bị
**loại khỏi mọi look PIT** vì danh sách V30 chỉ lộ **sau** phiên cơ cấu.

Khác với cha (trượt #5 vì "thước đo hỏng"), ở đây **dose âm ở cả ba tercile** ⇒ thước đo tốt
hơn cũng không lật được dấu. Đây là lý do #5 không để lại điều kiện hồi sinh.

---

## 8. TIỀN (luật 7h) + NULL KHỚP TURNOVER (luật 7k) + SỔ LỊCH (luật 7l)

Sổ `L1a-book` (EW các vị thế mở đồng thời, tiền mặt khi rỗng), 2016-03-08 → 2026-06-19:

| | |
|---|---|
| % thời gian có vị thế | **10,7%** (272/2.549 phiên) |
| sổ **abnormal** (vs control matched) | **−4,04%/yr** · Sharpe −0,38 · maxDD −49,6% |
| sổ **raw** (tiền thật nếu chỉ chạy sổ này) | **−4,01%/yr** · Sharpe −0,30 |
| **VN-Index mua-và-giữ cùng kỳ** | **+12,07%/yr** |
| sổ NULL từ P2 (zero-line 7g) | −1,22%/yr (sd 2,60%) ⇒ **z = −1,09** |
| **turnover (7k)**: sổ **9,8 lệnh/yr** · null **8,5 lệnh/yr** | khớp (chênh 15%) |
| bps/lệnh | **−130 bps** ròng phí 40 bps |
| luật XOAY VÒNG vs chỉ số (B1) | **−5,28%/yr**, −118 bps/lệnh |

**Sổ lịch (7l — "bao nhiêu là THỊ TRƯỜNG, bao nhiêu là CHỌN LỌC"):** mua **EW toàn bộ mã
thanh khoản đủ điều kiện** trong **đúng 110 cửa sổ đó** cho **+0,88%/cửa sổ** (ròng phí),
+1,56%/yr. Cùng thước đo raw, mã ADD cho **−0,71%/lệnh**.
⇒ **Cửa sổ thì lành; CHỌN LỌC mới là thứ mất tiền (~1,6 pp/lệnh).** Ngược hẳn corpse
`vn-earnings-timeliness` (ở đó sổ lịch giải thích 100% phần hơn); ở đây sổ lịch **tốt hơn**
sổ sự kiện. Kiểm 7l trước freeze cũng sạch: sổ ôm **3,27/184 ≈ 1,8%** ứng viên cùng ngày.

---

## 9. BATTERY G2 — không có artifact nào cứu được look

| kiểm | kết quả | |
|---|---|:--:|
| (a) cost ×1,5 (60 bps) | −1,50% | vẫn âm |
| (b) entry delay +1 phiên | −1,33% | vẫn âm |
| (c) 2 nửa | H1 −1,80% (n=34) / H2 −0,88% (n=65) | cùng âm |
| (c) theo chỉ số | FTSE −0,55% · MV −1,49% · cả hai +0,77% (n=5) | cùng âm |
| (c) theo năm | 2016 +1,3 · 2017 −2,0 · 2018 −5,6 · 2019 −0,9 · 2020 −9,5 · 2021 +2,0 · 2022 +3,3 · 2023 −3,4 · 2024 −2,0 · 2025 +0,6 · 2026 −4,6% | 7/11 năm âm |
| (e) chỉ event `date_quality=verified` | **+0,36%** (n=63) — nằm trong **dải chết 7e** | không cứu |
| (d) crash-strip top-3 vs null-strip (7g) | −1,80% vs null-strip −0,90% ⇒ **z = −1,18** | vẫn âm |
| (f) jackknife 33 cụm | min −1,57% / max −1,00% — **không lần nào đảo dấu** | ổn định âm |
| (g) price-baseline (mom126 cao nhất cùng ngày) | sổ giá thuần **+0,72%** vs thật **−1,30%** ⇒ **không chấm được (gap ≤ 0)**, đúng luật 7k | — |
| (j) **bracket fill 7i** | ADVERSE **−4,31%** · OPEN −0,41% · CLOSE −1,30% · FAVORABLE +2,53% (suy biến 9/706) | đầu dưới âm sâu |
| (h) volume + khối ngoại | §5 | ✅ cơ chế |
| (i) DSR | 0,001 (n=6) / 0,000 (n=10); PSR vs 0 = **0,114** | trượt |

**QA-sim chạy MÙ trước TEST** (`out_smoke.txt`): DATE-MAP 0 lệch · NULL 40 bộ ngày giả mean
−0,33% (= đúng phí 40 bps, gross ≈ +0,07% ⇒ **không lệch**, xem `DISCLOSURES.md` §D) ·
**ORACLE** bơm 0,50%/phiên ⇒ thu hồi **+3,55%** (kỳ vọng thô +4,00%) · **LAG-SHIFT oracle
decay đơn điệu +3,55 → +3,04 → +1,18 → +0,45%** ở shift 0/1/5/21 phiên · COST đơn điệu ·
BRACKET đúng thứ tự · NO-LOOKAHEAD control trùng chỉ 7,9% khi dịch 60 phiên. **Tất cả PASS.**

---

## 10. FULL GRID

`results.csv` (21 dòng: P + S1..S9 + D1..D8) · `events_used.csv` (708 event có control) ·
`verdict.json` (chấm bar cơ học) · `out_run.txt` (TEST một lần) · `out_smoke.txt` (QA mù) ·
`out_forensics.txt` (hậu-TEST, không thêm look).
Ngân sách multiplicity: **n_trials = 6 trial độc lập** (P, S3, S4, S5, S6, S7 — khác
SIGNAL/UNIVERSE, không lồng nhau), báo kèm **n_trials naive = 10** (luật 7j). S1/S2/S3b/S8/S9
và D1-D8 là **tập con lồng nhau hoặc chẩn đoán** ⇒ không đếm.

---

## 11. DÒNG REGISTRY (đề xuất cho PM)

**`GRAVEYARD.md`:**

| corpse | kill-type | vì sao chết | hồi sinh? | nguồn |
|---|---|---|---|---|
| Index-add của **chỉ số NGOẠI** (FTSE Vietnam, MarketVector Vietnam, MSCI Frontier) trên cổ phiếu VN, sổ long-only spot | **5 + 1** | Người mua bị ép **CÓ THẬT và đo được**: volratio phiên cơ cấu **1,83× (z +8,13)** chỉ ở chỉ số có ETF (All-Share không ETF 0,95×, MSCI 0,96×), khối ngoại mua ròng z **+2,37** — **và giá vẫn không lên**: L1a −1,30%/lệnh ròng (t −1,19, n=99/33 cụm), sổ −4,04%/yr vs VN-Index +12,07%/yr, DSR 0,001, bar 2/8. Toàn bộ phần thưởng nằm trong **một phiên** (AR +1,88% tại phiên tradable đầu = gap +1,14% + intraday +0,52%) mà luật mua-tại-close không chạm tới; bracket 7i OPEN −0,41%, ADVERSE −4,31%. Placebo cơ chế **ĐẢO DẤU**: nhóm **không có ETF nào bám** +1,62% > nhóm có ETF −1,30% ⇒ cấm gọi là forced-flow. Dose (AUM VNM thật × trọng số proxy) âm cả 3 tercile. Front-running theo dự báo CTCK −0,91%. **Không phải lỗi pipeline**: cùng máy tái tạo mẫu NỘI của cha **+1,81%** toàn kỳ / **+2,27%** giai đoạn 2016+. Giá quanh phiên cơ cấu **giảm** (W_eff −1,92%, t −2,89) ⇒ đường cung ATC của HOSE **co giãn**, bác điều kiện Shleifer. **Bác luôn lời giải thích "kích thước"** mà `vn-etf-flow` để lại | Không, ở dạng sổ long-only. Chỉ mở lại nếu (a) có **giá khớp ATC/ATO thực** để test chân "mua ngay trong phiên công bố", hoặc (b) chế độ công bố đổi sang **trong giờ giao dịch VN** | `vn-foreign-index-add-2026-09/` |

**`ALPHA-INDEX.md`** (cập nhật dòng #22 VN index-add + thêm 2 dòng):

- **VN index-add (dòng #22)**: thêm ghi chú ⚠️ 2026-09-05 — hiệu ứng **không chuyển giao**
  sang chỉ số ngoại (FTSE/MV: −1,30% vs nội cùng pipeline cùng kỷ nguyên +2,27%). Monitor
  **M9** (VNDIAMOND 10/2026) **giữ nguyên**; ranh giới của claim thu hẹp lại thành
  *"rổ NỘI, ETF nội replicate full"*, không phải *"index-add ở VN"*.
- **`vn-foreign-drop-exit` (LEAD/luật tay, không phải sổ)**: mã bị **LOẠI** khỏi FTSE/MV
  giảm **−3,07%/lệnh (t −2,64, n=69/28 cụm)** từ công bố tới phiên cơ cấu, và **−3,54%**
  thêm 20 phiên sau hiệu lực (không hồi). **Venue thứ hai xác nhận** kết luận DROP của cha
  (nội: −1,78% / −1,13%). VN cấm short ⇒ chỉ dùng làm **luật thoát**.
- **`vn-allshare-add` (QUARANTINED OBSERVATION, prior thấp)**: mã vào FTSE All-Share mà
  **không** vào rổ có ETF: +1,62%/lệnh (t +1,71, p 0,045, n=66/29 cụm), volratio 0,95× (không
  có cầu ép) ⇒ nếu có gì thì là **hiệu ứng chú ý/size**, KHÔNG phải forced-flow; sinh ra
  trong ngân sách 6 trial ⇒ chưa vượt nhiễu. Chỉ mở lại bằng PREREG riêng có cơ chế khác.

---

## 12. CHO USER DÙNG TAY (tiếng Việt, cụ thể)

**Kết luận ngắn: ĐỪNG mua cổ phiếu vì nó "được thêm vào rổ FTSE Vietnam / VanEck VNM /
MSCI Frontier".** Đo trên 99 lần trong 10 năm: mua đóng cửa phiên đầu sau công bố, bán đóng
cửa phiên quỹ cơ cấu ⇒ **lỗ trung bình 1,3%/lệnh sau phí**, sổ **−4%/năm** trong khi chỉ
cầm VN-Index là **+12%/năm**. Tin **đã nằm trong giá ngay phiên đầu tiên** (+1,9% ngay
phiên đó, phần lớn là **gap mở cửa** — không ai vào kịp).

**Ba luật dùng được rút ra:**

1. **Mã bị LOẠI khỏi rổ ngoại → thoát sớm.** Từ công bố tới phiên cơ cấu: **−3,1%**; 20
   phiên sau ngày hiệu lực: **−3,5% nữa, không hồi**. Đây là kết quả có ý nghĩa thống kê
   (t −2,6) và là venue **thứ hai** xác nhận (rổ nội cũng vậy). Đang cầm mã trong danh sách
   loại thì bán, đừng chờ "ETF bán xong sẽ hồi".
2. **Đừng chạy theo dự báo rổ của CTCK.** Mua theo danh sách dự báo cũng **−0,9%/lệnh**. Và
   kỳ FTSE 09/2026 là ví dụ: CTCK dự báo hàng loạt mã chứng khoán (BSI, CTS, DSE, FTS, MBS,
   ORS, SHS, TVS, VDS, VFS…) — FTSE thực tế thêm **MCH, TCX, VPL**. Gần như trượt hết.
3. **Rổ NỘI thì khác — luật cũ của campaign cha vẫn đứng.** VN30/VNDIAMOND/VNFINLEAD vẫn
   cho **+2,3%/lệnh** trong cùng giai đoạn 2016+ trên đúng máy đo này. Luật rổ nội (mua ADD
   phiên sau công bố, bán phiên thứ Sáu ETF cơ cấu) **chưa bị bác**; luật rổ ngoại thì **đã
   bị bác**. Đừng lẫn hai cái.

**Lịch kỳ cơ cấu ngoại sắp tới** (suy từ ground rules + `foreign_index_reviews.csv`;
**phải kiểm lại thông báo thật của FTSE/MV/MSCI và lịch nghỉ lễ**):

| kỳ | chỉ số / quỹ bám | công bố | phiên quỹ cơ cấu | hiệu lực |
|---|---|---|---|---|
| **09/2026 — ĐÃ CÔNG BỐ** | **FTSE Vietnam / XFVT** | **T7 05/09/2026** (notice T6 04/09) | **T6 18/09/2026** | T2 21/09/2026 |
| 09/2026 | MarketVector Vietnam / VNM | ≈ T7 12/09/2026 (MV đăng T6 11/09 tối CET) | T6 18/09/2026 | T2 21/09/2026 |
| 11/2026 | MSCI Frontier / iShares FM, 2804 | ≈ 11-12/11/2026 (PR tối CET, tin VN sáng hôm sau) | ≈ T6 27/11/2026 | T2 30/11/2026 |
| 12/2026 | FTSE Vietnam / XFVT | T6 04/12/2026 (tin VN 05/12) | T6 18/12/2026 | T2 21/12/2026 |

**Kỳ FTSE 09/2026 (đang diễn ra) — luật theo kết quả campaign này:**
- **THÊM: MCH, TCX, VPL** → theo số liệu 10 năm, **không có lý do mua vì lý do này**.
- **LOẠI (21 mã): DPM, DXG, EIB, GEX, KBC, KDH, NVL, PDR, POW, PVD, SHB, SSI, TCH, VCG,
  VCI, VCK, VIX, VJC, VND, VPI, VRE** → nếu đang cầm mã nào trong danh sách này **vì lý do
  ngắn hạn**, luật đo được nói: thoát sớm, đừng chờ tới 18/09. *(Đây là luật thống kê trên
  69 sự kiện, không phải khuyến nghị cho từng mã; mã tốt vẫn có thể là mã tốt.)*
- **Vé quan sát $0 (nên làm):** ghi lại khối lượng của MCH/TCX/VPL phiên **18/09/2026** so
  với mức thường. Dự đoán đóng băng của campaign này: spike **~1,5-1,8×** (cầu ép có thật)
  **kèm giá đi ngang hoặc giảm** (không có phần thưởng). Nếu lần này giá **tăng mạnh** đúng
  phiên đó thì chế độ đã đổi và phải mở lại hồ sơ.

**Trạng thái: KHÔNG ĐƯỢC PHÉP DÙNG BẰNG TIỀN THẬT ở chiều mua.** Verdict KILL — không có
đường lên live. Hai luật còn dùng được (thoát DROP, giữ luật rổ nội) là **luật tay**, chưa
qua QA độc lập (G4), chưa forward-test.

---

## 13. DEVIATIONS

Không có deviation nào so với `PREREG.md`. Chi tiết + mọi ghi chú cài đặt, mất mẫu, hạn chế
proxy và phần post-hoc: `DISCLOSURES.md`.

---

## 14. ARTIFACT

`PREREG.md` + `PREREG.sha256` · `harness.py` · `qa_smoke.py` · `out_smoke.txt` ·
`out_run.txt` (TEST một lần) · `results.csv` (21 look) · `verdict.json` ·
`events_used.csv` (708 event) · `forensics.py` + `out_forensics.txt` · `DISCLOSURES.md` ·
file này.

Tái tạo: xem `DISCLOSURES.md` §G.
