# DISCLOSURES — `vn-index-add-2026-09`

*Mọi thứ tôi biết là điểm yếu của campaign này, viết ra để QA (G4) khỏi phải tự tìm.
7 điểm đầu đã được nêu **trước khi chạy TEST** (báo cáo READY-WAITING-DATA); 4 điểm cuối
phát sinh sau khi thấy số. Không điểm nào được dùng để thay đổi verdict PARKED.*

---

## A. NÊU TRƯỚC KHI CHẠY TEST

### 1. `sector_relaxed` 57/169 (34%) — control nới ngành ở nửa đầu mẫu
Pool HSX thanh khoản (ADV60 ≥ 1 tỷ VND, không thuộc rổ nào) chỉ có **median 15-24 mã năm
2012-2013**, tăng dần lên 187 mã năm 2022. Khi ngành của mã event có < 3 ứng viên đủ điều
kiện, harness nới ra toàn pool (đúng luật §6 PREREG) và gắn cờ.
**Rủi ro:** ở nửa H1 control yếu hơn → hiệu ứng H1 (+0,54%) có thể bị nhiễu ngành.
**Đối trọng:** H2 (2019-2026, pool 76-192 mã) là nơi hiệu ứng mạnh (+3,04%) và control tốt
nhất — tức là hiệu ứng lớn ở nơi control **chặt hơn**, không phải lỏng hơn.

### 2. 3 event ADD bị loại vì không đủ 126 phiên lịch sử
**MSB** (VNDIAMOND 2021-05), **SSB**, **OCB** (VNFINLEAD 2021-08) — ngân hàng vừa niêm yết.
`pick_controls` trả None vì `mom126` là NaN.
**Đây là thiên lệch có hướng:** mẫu mất đúng loại *"mã mới toanh được đưa vào rổ"*, vốn là
nơi cầu ETF/độ hiếm float lớn nhất ⇒ nếu có, hiệu ứng thật có thể **lớn hơn** con số báo cáo.
Không sửa sau freeze; đã ghi vào §8 FINDINGS như một deviation cần PREREG-amend.

### 3. dose1 T1 lẫn 17/31 event tiền-ETF (dose = 0 đúng nghĩa)
T1 = 14 event kỷ nguyên ETF + 17 event tiền-ETF; T2 và T3 **thuần** kỷ nguyên ETF.
⇒ test dose (#5) và test kỷ nguyên (#4) **chồng nhau một phần**; **không được đọc thành hai
bằng chứng độc lập**. Cụ thể: T1 (+1,59%) bị kéo xuống bởi nhóm tiền-ETF, nên "T3 ≈ T1"
thực ra còn **tệ hơn vẻ ngoài** — trong nội bộ kỷ nguyên ETF, liều cao không hề trả thêm.

### 4. Mốc kỷ nguyên ETF neo bằng DỮ LIỆU, không bằng ngày niêm yết quỹ
Store có giá ETF từ **2016-01-07** (E1VFVN30), trong khi quỹ này niêm yết HOSE từ 2014-10
(kiến thức công khai, **không xác minh được trong repo** — nên tôi không dùng nó).
⇒ **10 event VN30 năm 2015 bị xếp nhầm vào "tiền-ETF"**. Hướng thiên lệch: làm nhóm
"tiền-ETF" **trông tốt hơn thực tế** (nó có lẫn event đã có ETF), tức là chênh lệch
kỷ-nguyên thật có thể **lớn hơn** +0,21% vs +2,68%.
Cross-check hậu-TEST ủng hộ điều này: `volratio(E−1)` của nhóm tiền-ETF là **0,92** — tức
nhóm đó thực sự không có cú cơ cấu nào, dù có lẫn 2015.

### 5. `dose1` dùng turnover thứ cấp của ETF làm proxy AUM
Không có số CCQ lưu hành (⇒ không tính được AUM), không có free-float (⇒ không có trọng số
rổ thật). `dose1 = ETFturn60(index)/ADV60(stock)` chỉ **đơn điệu thô** với "quy mô người mua
bị ép", và turnover thứ cấp có thể tăng vì đầu cơ ETF chứ không phải vì AUM tăng.
**Đây là ứng viên số 1 giải thích vì sao #5 trượt** — xem điều kiện hồi sinh §8 FINDINGS.
`dose2 = mcap/ADV60` (days-to-trade) chỉ phủ **110/172 event** (financials từ 2018Q1) và
cũng cho kết quả nhiễu (+4,00 / −0,12 / +2,12).

### 6. Ghi chú cài đặt PREREG không nói tới
Đã liệt kê đầy đủ trong `FINDINGS.md` §9 (snapshot "2021-04" coerce+drop; control toàn-NaN
⇒ 0, thực tế xảy ra 0 lần; look 03 chạy trên cùng 91 event với look 01).

### 7. Control KHÔNG match theo momentum 20 ngày
Match theo `mom126` (6 tháng — đúng tiêu chí chọn rổ) nhưng **không** theo momentum 1 tháng,
trong khi `W_pre` = +3,22%. Về nguyên tắc L1a có thể là **momentum 1 tháng nối dài**.
**Đối trọng mạnh (nhưng không phải bằng chứng quyết định):** graveyard đo trên chính panel
VN này rằng 1-week reversal = **−36,3%/yr** và momentum 12-1 = **−9,9%/yr** ⇒ "mã vừa chạy"
có kỳ vọng **ÂM** ở VN, nên một hiệu ứng **dương** khó là momentum trá hình.
**QA muốn đóng hẳn khe hở này thì cần một campaign riêng**: thêm `mom21` vào bộ đặc trưng
match và chạy lại **duy nhất** look 01. Tôi không tự làm sau khi đã thấy số.

---

## B. PHÁT SINH SAU KHI THẤY SỐ

### 8. DSR bị deflate quá nặng vì 20 "trial" không độc lập
`n_trials = 20` đã khai trong PREREG §11, nhưng 20 look đó phần lớn là **tập con lồng nhau
của cùng 91 event** (2 nửa, 3 rổ, 3 tercile, 2 kỷ nguyên…). Bailey-López de Prado giả định
trial độc lập; ở đây `var_across_trials` bị thổi phồng ⇒ `sr0 = 0,0560` cao giả tạo ⇒
`DSR = 0,240` trong khi `PSR vs 0 = 0,998`.
**Đây là lỗi thiết kế của tôi ở khâu khai ngân sách multiplicity**, không phải bằng chứng
alpha giả — nhưng **bar đóng băng vẫn là bar**, #7 = FAIL và verdict giữ PARKED.
Bài học cho PREREG-CHECKLIST: *khi look là tập con lồng nhau, phải khai n_trials hiệu dụng
(số quyết định độc lập) và nói rõ, chứ không đếm đầu look.*

### 9. Sổ tiền nằm im 93% thời gian ⇒ mọi tỷ số Sharpe/năm đều bị pha loãng
Sharpe của sổ đầy đủ ≈ `sqrt(f)` × Sharpe của những ngày có vị thế (f = 6,9%). Tôi chọn báo
Sharpe **của cả sổ** (0,72) vì đó là thứ tài khoản thật chịu; con số "chỉ những ngày có vị
thế" sẽ cao hơn ~3,8× nhưng **không** phải thứ ai đó kiếm được. Ghi ra để QA không nhầm
khi so với các alpha luôn-có-vị-thế của Lab.

### 10. Chênh H1/H2 KHÔNG phải artifact độ dài cửa sổ (đã kiểm)
Nghi ngờ hợp lý: VN30 trước 2019 công bố trước hiệu lực **7 ngày** (median 3 phiên nắm giữ),
từ 2019 là **14-21 ngày** (median 8 phiên) ⇒ H2 có nhiều ngày hơn để tích luỹ drift.
Kiểm hậu-TEST: BHAR **trên mỗi phiên** là H1 **+0,038%** vs H2 **+0,406%** — vẫn chênh ~10×.
⇒ độ dài cửa sổ **khuếch đại** nhưng **không giải thích** được chênh lệch; câu chuyện
kỷ-nguyên-ETF đứng vững. (Đây là chuẩn hoá **hậu kỳ, không có vai trò verdict**.)

### 11. n theo rổ rất lệch, và VNFINLEAD chỉ có 6 cụm
VN30 60 event / 28 cụm · VNDIAMOND 15 / 8 · VNFINLEAD 16 / **6**. Con số VNFINLEAD **+4,30%**
là lớn nhất nhưng dựa trên **6 cụm** ⇒ không đọc được như một xếp hạng giữa 3 rổ. Cả 3 rổ
cùng dấu là điều đáng tin; **thứ tự giữa chúng thì không**.

### 12. Cụm lớn nhất là 2021 (20 event ADD trong 6 cụm)
Năm 2021 đóng góp nhiều event nhất (thị trường VN bùng nổ, nhiều mã mới đủ chuẩn).
Jackknife bỏ từng cụm cho khoảng **[+1,92%, +2,42%]** — không cụm nào gánh kết quả, kể cả
các cụm 2021. Nhưng phân bố event **không đều theo thời gian** (2020: 4 event; 2021: 20) là
sự thật cần nhớ khi đọc bảng "theo năm".
