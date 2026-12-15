# FINDINGS — `wyckoff-vn-panel-2026-09`

**Wyckoff S2-SOS-long (cell "flat-state") chạy DROP-IN trên toàn bộ panel cổ phiếu Việt Nam.**

*Alpha Researcher, 2026-09-03. PREREG đóng băng TRƯỚC mọi con số Wyckoff của campaign:
`PREREG.md`, sha256 `2ee883d4058c63ec954ceff3b0bf5a4bf6c4d41386dc63a07bd14b52049a15f0`
(frozen 2026-09-03T01:25:49Z; `shasum -c` OK sau khi chạy).
**Đã chạy HAI lần — bắt buộc đọc `DISCLOSURES.md` §10**: lần 1 có bug lệch-1-bar ở chỗ gán
cell so với chính PREREG §4; sửa cơ học, chạy lại; số của LẦN 2 (đúng spec) là số chính thức
dưới đây, số lần 1 lưu nguyên ở `v1_offbyone_*`. Verdict KHÔNG đổi giữa hai lần.
Detector `research/wyckoff_swing_test.py` import **ZERO edit**; panel
`research/vn-graveyard-transfer-2026-09/vn_store.py` import **ZERO edit**.
Tier-1 event-study. michu **không có sàn VN** → không verdict nào sinh ra thay đổi
config/vốn/live. Mainnet OFF.*

---

## 0. HEADLINE

> **VERDICT theo luật đóng băng (PREREG §8) = `PARKED`.** 5/6 tiêu chí đạt; tiêu chí 4
> (cùng dấu 2 nửa thời gian) TRƯỢT: nửa 2004-2015 n=15 expR_net **−3.568** vs nửa 2015-2026
> n=167 **+1.259**. *(Verdict không phụ thuộc mép dải chết 7e: n=15 là fail thật, còn n=14 sẽ
> là `HALF-INCONCLUSIVE` — luật §8 quy định cả hai đường đều trần ở `PARKED`.)*
>
> **ĐỀ XUẤT ADJUDICATION cho PM: `KILL` nhánh VN, kill-type 2 (killed-by-costs/fill) làm
> chính + 3 (killed-by-tail).** Lý do, tất cả bằng chân đã pre-declare:
> **(a)** đo bằng TIỀN thì sổ **không thắng nổi entry ngẫu nhiên**: +42,0 bps/lệnh vs null
> −40,4 bps, **p = 0.140**, t = **+0.61**; **(b)** 97% expectancy-R biến mất khi bỏ khoá thanh
> toán T+2/T+3 (**+0.861R → +0.029R**) — thứ trả tiền là *bị cấm cắt lỗ*, không phải điểm vào
> SOS+LPS; **(c)** cái fill đó là **BRACKET**: khớp ở LOW phiên được bán → **+0.033R /
> −59,8 bps**; **(d)** ở mức thanh khoản gần guard $1M crypto nhất (20 tỷ ≈ $760k) →
> **−0.089R / −57,4 bps**; **(e)** full-notional compound thật: **+5,2% trong 18,7 năm =
> +0,27%/năm**, trong khi ôm VN-Index là **+11,09%/năm**.
>
> **Và giả thuyết đang bị xét xử — "S2 chỉ ăn tiền ở ghế trống (overlay FLAT)" — KHÔNG tái
> hiện trên VN**: cell A (overlay đang long) = **+0.744R, n=2.203, +27,6 bps, t(tiền) +1.52**
> — dương, đông gấp 12 lần, và đo *chắc hơn* cell B (t 0.61). Ở crypto cell A âm **3/3**
> cohort. Cơ chế "empty seat" không sống sót khi đổi lớp tài sản.

Panel: **1.499 mã VN × 3.488.339 bar thật**, 2004-01-05 → 2026-08-28, mọi sàn
(HSX 396 · HNX 299 · UPCOM 667 · **DELISTED 137** = kiểm soát survivorship; 18% chuỗi chết
giữa chừng). 21.833 primary long event (S1+S2) trước guard; **182 event** ở ô quyết định.

**Abort-check §6E ĐẠT:** adapter VN ở CRYPTO-PARITY MODE tái tạo `wst.simulate()`
**bit-identical** trên 300 mã / 7.695 lệnh tham chiếu, **0 mismatch** → mọi khác biệt so với
bản crypto là do LUẬT VN, không phải do port sai.

---

## 1. Ô QUYẾT ĐỊNH (S2_sos long · cell B flat · guard 1 tỷ VND · phí 15/25bps · NET)

| tiêu chí §8 | giá trị | bar | |
|---|---|---|---|
| 1. n | **182** (138 mã, 2007-10 → 2026-07) | ≥ 30 | ✓ |
| 2. PF_net (đơn vị **R**) | **1.64** | > 1.3 | ✓ |
| 3. expR_net | **+0.861** | > +0.30 | ✓ |
| 4. 2 nửa thời gian | H1 n=15 **−3.568** · H2 n=167 **+1.259** | cùng dấu dương | **✗** |
| 5. vs drift-matched null (200 draw) | +0.861 vs null **−0.677** → excess +1.538, **p=0.055** | p ≤ 0.10 | ✓ |
| 6. crash-strip top-10 vs null-strip | **−0.706** vs **−1.600**, z +1.11, **p=0.085** | p ≤ 0.10 | ✓ |

Phụ: win 28% · medR_net **−1.082** · ShA +0.22 · leave-top-name-out (DLG) +0.827 (từ +0.861).

**Đọc đúng bảng:** PF/expR là **đơn vị R** (kế thừa nguyên văn `pristine_test.agg`, và đúng
cách `wyckoff-cohorts` đã xử ambiguity này) — tức là số sau khi đã risk-size mỗi lệnh về 1R.
§2 cho thấy con số đó dịch sang tiền như thế nào.

---

## 2. HẠ CẤP #1 — cùng sổ, đo bằng TIỀN thì không tách khỏi ngẫu nhiên (`out_g2_extra.txt` G2X-1)

| | |
|---|---|
| net trung bình | **+42,0 bps/lệnh** (gross +82,2 bps; RT VN = 40 bps → **phí ăn 49% gross**) |
| trung vị | **−255,9 bps/lệnh** (77% số lệnh dừng lỗ) |
| t(frac_net) | **+0.609** (t(R_net) = +0.932) — cả hai đều không có ý nghĩa thống kê |
| Σ frac_net | +0,7639 · **compound full-notional theo thứ tự vào lệnh: +5,2% / 18,7 năm = +0,27%/năm** |
| vs **null bằng TIỀN** | actual +42,0 bps vs null **−40,4 bps** → **p = 0.140** (crash-strip p = 0.195) |

**Tiêu chí 5 chỉ ĐẠT vì được đo bằng R.** Cùng 182 lệnh, cùng null, cùng seed: p = 0.055 (R)
vs **p = 0.140 (tiền)**. Nguyên nhân cơ học: R trung vị chỉ **2,69% giá**, nên
R-normalisation **thưởng cho lệnh có stop hẹp** — một lệnh +30% giá với stop 2% thành +15R.
29 lệnh chạm target (+18,7% giá) gánh toàn bộ; 153 lệnh còn lại lỗ −2,7…−3,6%.

Bỏ dần đỉnh (tiền / R): bỏ 1 → +22,7 bps / **+0.059**; **bỏ 3 → −12,5 bps / −0.219 (đổi
dấu)**; bỏ 5 → −43,9 / −0.382; bỏ 10 → −114,0 / −0.706. Một lệnh không gánh cả sổ (lệnh lớn
nhất = 0,46× tổng), nhưng **ba lệnh thì có** → kill-type 3 ở mức "top-3", không phải "top-1".

---

## 3. HẠ CẤP #2 — 97% expectancy-R là do **KHOÁ THANH TOÁN T+2/T+3**, không do Wyckoff

| leg (pre-declared L9) | n | expR_net | PF_net | tiền |
|---|--:|--:|--:|--:|
| **PRIMARY** (khoá T+2/T+3 + chặn trần/sàn) | 182 | **+0.861** | 1.64 | **+42,0 bps** |
| bỏ KHOÁ, giữ chặn trần/sàn | 205 | **+0.035** | 1.03 | — |
| **execution kiểu crypto** (bỏ cả hai) | 204 | **+0.029** | 1.03 | +28,4 bps |
| bỏ chặn trần/sàn, giữ khoá | 181 | +0.878 | 1.66 | — |

Cùng detector, cùng ô, cùng phí, chỉ đổi luật thực thi. **Bỏ khoá → expectancy-R về 0.**
Cơ chế: **52% số lệnh (94/182)** có tín hiệu thoát nổ ra trong lúc còn bị khoá, nên không bán
ở giá stop mà bán ở **mở cửa phiên đầu tiên được bán**:
`SL` (bán đúng stop) = **−1.171R**; `SL-DELAYED` (bị hoãn) = **+0.540R**.
Và null của leg crypto-exec: R p = 0.145, tiền p = 0.100 → **không thắng ngẫu nhiên**.

### 3b. Cái fill đó là **BRACKET, không phải bound** (bài học rsi2-maker lặp lại nguyên văn)

| giá khớp cho lệnh bị hoãn | expR_net | tiền | PF_R |
|---|--:|--:|--:|
| **LOW** phiên được bán (xấu nhất) | **+0.033** | **−59,8 bps** | 1.02 |
| **OPEN** phiên đó (luật đã khai §6D) | +0.861 | +42,0 bps | 1.64 |
| **CLOSE** phiên đó | +1.967 | +43,1 bps | 2.46 |

Headline nằm giữa khoảng **[+0.03 … +1.97]R** mà đầu dưới là **0 / âm tiền**. Đúng bài học đã
ghi trong memory (`michu-maker-fill-realism`): *fill model dựng từ dữ liệu ngày là một KHOẢNG,
không phải một cận* → **không certify được từ backtest ngày**; muốn chốt phải có khớp nội
phiên. Đây là lý do cơ học vì sao thêm backtest không nâng được item này.

---

## 4. HẠ CẤP #3 — thang thanh khoản đơn điệu ngược dấu, tái hiện thất bại HL/C2

Guard crypto kế thừa = **US$1M/ngày ≈ 26 tỷ VND**. Thang VN (khai trước, PREREG §5):

| guard | ≈ USD | n | expR_net | PF_gross | tiền |
|---|---|--:|--:|--:|--:|
| không guard | — | 630 | +0.275 | 1.27 | +11,2 bps |
| **1 tỷ (DECISIVE)** | ~$38k | 182 | **+0.861** | 1.97 | **+42,0 bps** |
| 5 tỷ | ~$190k | 81 | +0.655 | 2.03 | +4,6 bps |
| **20 tỷ** (gần guard crypto nhất) | ~$760k | 34 | **−0.089** | 1.11 | **−57,4 bps** |

→ **Càng vào được tiền thật, càng về 0 rồi âm.** Cùng hình dạng đã giết nhánh HL
(C2: n=11, expR −0.493 ở ≥$1M; phần dương nằm dưới $563k/ngày). **VN là venue độc lập THỨ HAI
nói cùng một câu**, lần này với mẫu 22 năm và n lớn hơn.
Bối cảnh 7c đã khai: ở 1 tỷ/ngày, lệnh thực tế 1-2% turnover = **10-20 triệu VND (~$400-800)**
— ô quyết định là phép thử THÔNG TIN, không phải một cuốn sổ có sức chứa.

---

## 5. GIẢ THUYẾT BỊ XÉT XỬ SỤP: "S2 chỉ ăn tiền ở ghế trống" KHÔNG tái hiện

| | cell B (overlay FLAT) | cell A (overlay LONG) |
|---|---|---|
| **VN (campaign này)**, 1 tỷ | n=182 · **+0.861R** · +42,0 bps · **t(tiền) +0.61** | n=**2.203** · **+0.744R** · +27,6 bps · **t(tiền) +1.52** |
| crypto C0 | n=150 · +0.545R | n=293 · **−0.024R** |
| crypto C1 | n=32 · +0.641R | n=29 · **−0.312R** |
| crypto C2 (HL) | n=11 · −0.493R | n=38 · **−0.156R** |

Ở crypto, "cell A ≤ 0" tái hiện **3/3** và là bằng chứng cấu trúc mạnh nhất của item
(cohorts FINDINGS §2 gọi là "nửa chết ở chỗ overlay đã long"). **Trên VN nó biến mất hoàn
toàn**: cell A dương, đông gấp 12 lần, và là ô có t(tiền) cao hơn. Nghĩa là hoặc bất đối xứng
A/B ở crypto là **đặc thù crypto / nhiễu mẫu**, hoặc cả hai ô đang đo **cùng một artifact
phi-Wyckoff** (ở VN: hiệu ứng khoá thanh toán §3, tác động lên cả A lẫn B).
Cả hai lối đọc đều **bác cơ chế đã khai trong PREREG §2** của item đang PARKED. Đây — chứ
không phải con số PF — là kết quả nặng nhất của campaign.

---

## 6. Phase / regime: đúng hình dạng "cược chế độ tăng" đã giết bản crypto

| lens (cell B, S2, 1 tỷ) | n | expR_net |
|---|--:|--:|
| vnindex_state **up** | 97 | **+2.087** |
| vnindex_state side | 63 | +0.547 |
| vnindex_state **down** | 22 | **−3.644** |
| era 2004-2009 | 3 | −0.344 |
| era **2010-2014** | 12 | **−4.374** |
| era 2015-2019 | 57 | +0.466 |
| era **2020-2026** | 110 | **+1.670** |
| VNINDEX **M-LONG** × cell B | 113 | **+1.712** |
| VNINDEX **M-FLAT** × cell B | 69 | **−0.532** |

Dòng cuối là dòng khó chịu nhất cho câu chuyện "ghế trống": **ngay trong ô mà overlay của
CHÍNH MÃ đó đang FLAT, tiền chỉ đến khi THỊ TRƯỜNG đang trong xu hướng tăng.** Đó là cược beta
thị trường có điều kiện — cùng hình dạng với C1 crypto (toàn bộ tiền ở `btc_state=up` /
H06-18@2024). Nó cũng giải thích luôn cú trượt tiêu chí 4: nửa H1 trùng 2008-2012 + 2010-2014
(gấu dài của VN) → −3.57R.

---

## 7. Faithfulness: cái hỏng là BẢN CƠ GIỚI HOÁ, không phải Wyckoff (playbook §D)

Tự kiểm bắt buộc trước khi nói "method yếu" — và câu trả lời trung thực: **bản build này
không còn là một "swing" khi đặt vào VN.**

* **Stop = 0,5×ATR20 dưới đáy LPS ⇒ trung vị chỉ 2,69% giá** (p10 1,10% · p90 5,73%).
  **94% số lệnh có R < 7% giá** = lọt trọn trong MỘT biên độ ngày của HOSE (HNX ±10% /
  UPCOM ±15% còn rộng hơn). **Rủi ro 1R nhỏ hơn một phiên hợp lệ.**
* **77% số lệnh dừng lỗ; holding trung vị = 3 phiên** = đúng bằng khoá thanh toán. Luận điểm
  gốc của prereg swing ("ít lệnh, target đo được lớn nên phí×tần suất không giết") **không
  đứng ở VN**: nó thoái hoá thành lệnh 3 ngày với stop nhỏ hơn biên độ ngày, gánh 40 bps RT
  (chiếm 49% lợi nhuận gộp).
* Buffer 0,5×ATR là lựa chọn **CƠ GIỚI HOÁ của michu** (prereg 2026-07-02), **không phải luật
  của Wyckoff**. Phát biểu trung thực: *"bản cơ giới hoá này không tương thích với vi cấu trúc
  VN"*, KHÔNG phải *"Wyckoff chết ở VN"*.
* Muốn hỏi tiếp phải là **campaign MỚI + PREREG MỚI** (stop rộng theo biên độ sàn, thoát theo
  cấu trúc thay vì stop, holding tối thiểu > khoá T+2, và fill nội phiên để đóng bracket §3b).
  Campaign này **không** được đụng vào đó — đổi stop = đổi detector = redesign.

Đối chiếu corpse gần nhất `wyckoff-fable` VN (07/2026 · 26 mã VN30 còn sống · engine khác ·
không hề có cell S2-SOS): long excess **−26 bps vs random, p = 0.65**. Campaign này, trên
1.499 mã có kiểm soát survivorship và đúng cell S2-SOS: excess **+82 bps nhưng p = 0.140**.
**Hai bản build độc lập, hai engine khác nhau, cùng một kết luận trên trục có thể giao dịch:
không tách được khỏi entry ngẫu nhiên.**

---

## 8. Phần còn lại của battery (đầy đủ trong `out_run.txt` / `results.csv`)

* **S1_spring ở cell B chết rõ**: n=2.502, expR **−0.179**, PF_gross 0.90, Σ frac_net
  **−26,41** (≈ −1,06%/lệnh). Lock #8 (báo riêng S1 và S2) tiếp tục cho thấy pool S1+S2 vô nghĩa.
* **Cost bracket** (cùng bộ lệnh): ZERO +1.166R · PRIMARY(40bps) +0.861R · BRACKET(50bps)
  +0.786R · **2×(80bps) +0.556R**. Ở đơn vị R phí không giết; ở đơn vị tiền phí ăn **49%** gross.
* **Delay +1 phiên**: +0.642R — nhưng **null p = 0.145**, tức leg trễ **KHÔNG** qua bar 5.
  Một chân robustness đã pre-declare **trượt**.
* **Sổ chỉ-long** (short không chiếm slot — đúng thực tế VN): +0.762R, n=206, null p = 0.095.
  Không đổi kết luận.
* **Cohort**: HSX n=127 +0.732 · HNX+UPCOM n=52 +1.157 · **DELISTED n=3** → *kiểm soát
  survivorship KHÔNG chạy được ở ngưỡng quyết định* (mã đã huỷ niêm yết gần như không bao giờ
  đạt 1 tỷ/ngày). Hạn chế thật, đã khai.
* **B&H context**: 138 mã phát tín hiệu có CAGR trung vị **+3,17%/năm** (mean +0,51%), trong
  khi **VNINDEX +11,09%/năm**. Sổ giữ vị thế 1.649 phiên-mã (~35% thời gian, 1 mã/lần) và
  compound ra **+0,27%/năm**. Tín hiệu chọn đúng nhóm mã thua chỉ số, rồi giao dịch nó tệ hơn.

---

## 9. VERDICT + đề xuất registry

**VERDICT (luật đóng băng PREREG §8) = `PARKED`**, tiêu chí chặn = sign-consistency 2 nửa.
Luật không cho tự KILL vì `expR_net > 0` và `PF_gross > 1` **ở đơn vị R**.

**ĐỀ XUẤT ADJUDICATION (PM chốt): `KILL` cho nhánh VN** — kill-type **2** (killed-by-costs/
fill: expectancy-R là artifact của khoá thanh toán, nằm trong bracket có đầu dưới ≤ 0; và phí
ăn 49% gross) + **3** (killed-by-tail: bỏ 3 lệnh là đổi dấu) + **1 trên trục tiền** (không
thắng entry ngẫu nhiên, p = 0.140). Tiền lệ y hệt `wyckoff-cohorts` (luật cho PROMISING,
adjudication ra STILL-PARKED).

Đề xuất cập nhật registry:
1. **Dòng `Wyckoff daily S2-SOS (flat-state)`**: nay đã có **2 venue độc lập thật** (HL C2 và
   VN), **cả hai âm/≈0 ở mức thanh khoản vào được lệnh**; và **cơ chế "empty seat" bị bác trực
   tiếp** (cell A dương mạnh ở VN vs âm 3/3 ở crypto). Sợi sống duy nhất còn lại vẫn là
   forward-only trên HL với ngưỡng thanh khoản Risk ký — campaign này không đụng tới.
2. **GRAVEYARD dòng mới**: `Wyckoff S2-SOS-long trên cổ phiếu VN (1.499 mã, 2004-2026)` →
   KILL type 2+3(+1). **Điều kiện hồi sinh: chỉ bằng PREREG MỚI có stop VN-native (rộng hơn
   biên độ sàn) + dữ liệu khớp nội phiên để đóng bracket §3b** — KHÔNG phải bằng "thêm dữ liệu".
3. **Luật checklist đề xuất `7h`**: *"Event-study báo ở đơn vị R PHẢI báo kèm đơn vị TIỀN và
   t-stat của nó; hai đơn vị lệch ý nghĩa thì đọc theo TIỀN."* Bằng chứng: cùng 182 lệnh,
   p = 0.055 (R) vs **p = 0.140 (tiền)**; expR +0.861 vs +42 bps với t = 0.61.
4. **Luật checklist đề xuất `7i`**: *"Khi một friction (khoá thanh toán / biên độ / halt) LÀM
   TỐT LÊN kết quả, bắt buộc chạy bracket giá khớp LOW/OPEN/CLOSE; edge nằm trong bracket có
   đầu dưới ≤ 0 thì trần verdict là PARKED."* Bằng chứng: +0.033R (LOW) … +1.967R (CLOSE).

---

## 10. CHO CHỦ TÀI KHOẢN (tiếng Việt, không thuật ngữ)

**Câu hỏi:** mẫu Wyckoff "phá đỉnh vùng tích luỹ rồi lùi về giữ đỉnh cũ" (SOS + LPS) — thứ duy
nhất còn sống sót sau nhiều vòng thử trên crypto — có kiếm được tiền trên **cổ phiếu Việt Nam**
không?

**Trả lời thẳng: KHÔNG. Không có luật vào lệnh nào từ campaign này đáng để anh giao dịch.**

1. Chạy trên **toàn bộ 1.499 mã** (kể cả 137 mã đã huỷ niêm yết — để không tự lừa mình bằng
   những mã còn sống), **22 năm dữ liệu**: bộ lọc bắn ra **182 lệnh** đạt chuẩn thanh khoản.
   Nếu giao dịch đủ 182 lệnh đó bằng toàn bộ vốn, sau **18,7 năm** anh có **+5,2%** —
   tức **+0,27%/năm**. Chỉ cần **ôm VN-Index** đã là **+11%/năm**.
2. **Lệnh điển hình LỖ 2,6%**, **77% số lệnh bị quét dừng lỗ**, giữ trung bình **3 phiên**.
   Toàn bộ lãi đến từ **29 lệnh trúng đậm**; **bỏ đúng 3 lệnh tốt nhất là cả hệ thống lỗ.**
3. **Nguyên nhân gốc rất VN:** mức dừng lỗ của mô hình chỉ cách giá vào **2,7%**, trong khi
   biên độ dao động hợp lệ MỘT phiên của HOSE là **±7%** (HNX 10%, UPCOM 15%).
   **Dừng lỗ nhỏ hơn một phiên biến động bình thường → gần như chắc chắn bị quét.**
4. Chỗ nó *có vẻ* lãi chỉ vì **luật T+2 cấm anh bán trong 2-3 phiên đầu**: bị cấm cắt lỗ hoá
   ra tốt hơn cắt lỗ. Cho phép cắt lỗ đúng giá (như sàn crypto) thì lợi thế **về 0**. Và nếu
   phiên được bán đó anh khớp ở giá thấp trong ngày thay vì giá mở cửa thì hệ thống **lỗ**.
   Nói cách khác, cái "lãi" này là **may rủi giờ khớp lệnh**, không phải kỹ năng đọc đồ thị.
5. **Càng chọn mã đủ thanh khoản để vào tiền thật thì càng lỗ**: ở mức ~760 nghìn USD giao
   dịch/ngày, hệ thống **−0,57%/lệnh**. Cái "lãi" chỉ tồn tại ở nhóm mã khớp ~1 tỷ đồng/ngày —
   nghĩa là mỗi lệnh của anh chỉ được phép **10-20 triệu đồng**.
6. So sánh với đo lường trung thực nhất: nếu vào lệnh **ngẫu nhiên** cùng mã, cùng thời gian
   nắm giữ, thì kết quả **không khác biệt về mặt thống kê** với mô hình (p = 0.14). Tức bộ lọc
   Wyckoff **không chứng minh được là biết chọn thời điểm**.

**Nếu giữ lại đúng MỘT điều từ campaign này**, hãy giữ một luật **PHÒNG THỦ**, không phải luật
kiếm tiền:

> **Trên cổ phiếu VN, đừng đặt dừng lỗ hẹp hơn biên độ một phiên của sàn đó (7% HOSE /
> 10% HNX / 15% UPCOM).** 94% lệnh của mô hình này có dừng lỗ hẹp hơn thế và 77% bị quét; cộng
> thêm T+2 khiến anh không thể thoát ở giá mình muốn. Luật này áp cho **mọi** hệ thống có
> dừng lỗ chạy ở VN, không riêng Wyckoff.

**Sổ Wyckoff-VN: ĐÓNG.** Không có bước tiếp theo, không "chờ thêm dữ liệu". Muốn mở lại phải
là thiết kế khác hẳn (dừng lỗ rộng theo biên độ sàn + dữ liệu khớp trong phiên) — đó là một dự
án mới, không phải sửa dự án này.

---

## 11. Hạn chế / disclosure (đầy đủ trong `DISCLOSURES.md`)

* **Đã chạy 2 lần** (bug lệch-1-bar ở gán cell, sửa cơ học theo đúng PREREG §4). Verdict
  `PARKED` giống nhau ở cả hai; số v1 lưu ở `v1_offbyone_*`. Chi tiết + việc tôi đã thấy số
  v1 trước khi sửa: `DISCLOSURES.md` §10.
* Tier-1 event-study; **không** engine-validate (Tier-2), **không** forward (Tier-3).
  michu **không có sàn VN** → campaign này không authorise bất cứ thứ gì.
* `sharpe_ann` là thống kê sàng lọc lạc quan (coi mỗi lệnh là một cược độc lập); ô quyết định
  ShA chỉ +0.22, t thật là +0.93 (R) / **+0.61 (tiền)**.
* Kiểm soát survivorship chạy ở tầng panel (18% chuỗi chết giữa chừng) nhưng **không chạy được
  ở ô quyết định** (DELISTED n=3 ở guard 1 tỷ) — hạn chế thật, đã khai.
* Panel có 1,677% stock-day lệch biên độ > 2% (artifact điều chỉnh giá của provider) — có thể
  tạo bar "SOS" giả. Đã khai là sàn nhiễu, không sửa.
* Multiplicity: **1 look quyết định**. Mọi thứ khác là bảng kế thừa, chân battery L1-L9 đã khai
  trước, hoặc chẩn đoán hậu-TEST chỉ-hạ-cấp.
